"""Expose the shared application services over the official MCP transport."""

import os
from contextlib import contextmanager
from typing import Annotated, Any
from urllib.parse import urlsplit

from fastapi import HTTPException
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from mcp_types import ToolAnnotations
from pydantic import Field
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.types import ASGIApp, Receive, Scope, Send

from app import db, services
from app.schemas import RequestCreate


Identifier = Annotated[str, Field(min_length=1, max_length=80)]
READ = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
SUBMIT = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)


def _authenticate(raw_token: str) -> None:
    with db.SessionLocal.begin() as session:
        services.authenticate_connector(session, raw_token, "read")


def _extract_token(headers: Headers) -> str | None:
    api_keys = headers.getlist("x-api-key")
    auth_headers = headers.getlist("authorization")
    if len(api_keys) > 1 or len(auth_headers) > 1:
        return None
    api_key = api_keys[0] if api_keys else None
    bearer = None
    if auth_headers:
        parts = auth_headers[0].split(None, 1)
        if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
            return None
        bearer = parts[1].strip()
    if api_key and bearer and api_key != bearer:
        return None
    token = api_key or bearer
    if not token or not (1 <= len(token) <= 512):
        return None
    return token


class ConnectorEndpoint:
    """Guard discovery and every transport request, including notifications."""

    def __init__(self, transport: ASGIApp):
        self.transport = transport

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        token = _extract_token(Headers(scope=scope))
        if not token:
            response = JSONResponse({"error": "A connector credential is required."}, status_code=401)
            await response(scope, receive, send)
            return
        try:
            await run_in_threadpool(_authenticate, token)
        except HTTPException as error:
            response = JSONResponse({"error": "Connector access denied."}, status_code=error.status_code)
            await response(scope, receive, send)
            return
        await self.transport(scope, receive, send)


@contextmanager
def _tool_transaction(ctx: Context, scope: str = "read"):
    # Recheck the required capability in the same transaction as the operation.
    token = _extract_token(ctx.request_context.request.headers)
    if not token:
        raise ToolError("A connector credential is required.")
    try:
        with db.SessionLocal.begin() as session:
            actor = services.authenticate_connector(session, token, scope)
            yield session, actor
    except HTTPException as error:
        detail = error.detail
        message = detail.get("message", "Request could not be completed.") if isinstance(detail, dict) else str(detail)
        raise ToolError(message) from error


def build_connector():
    origin = db.app_origin()
    url = urlsplit(origin)
    if url.scheme not in {"http", "https"} or not url.hostname or url.username or url.password or url.path or url.query or url.fragment:
        raise ValueError("APP_BASE_URL must be the application origin.")
    if url.scheme != "https" and url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Public MCP endpoints require HTTPS.")

    server = MCPServer("TrustGate", instructions=(
        "Retrieve a vendor's current Trust Passport before proposing a change. "
        "Omitted scope fields inherit the selected base version. Explicit null means unknown. "
        "An explicit collection replaces that entire collection. Annual spend uses integer minor currency units. "
        "Use a fresh idempotency key per proposal and preserve it on retry. "
        "Human reviewers decide approval in TrustGate."
    ))

    @server.tool(annotations=READ)
    def list_vendors(
        ctx: Context, search: Annotated[str, Field(max_length=120)] = "",
        limit: Annotated[int, Field(ge=1, le=100)] = 50,
        offset: Annotated[int, Field(ge=0, le=100000)] = 0,
    ) -> dict[str, Any]:
        """Find vendors and their current authorization in the connector workspace."""
        with _tool_transaction(ctx) as (session, actor):
            return {"items": services.list_vendors(session, actor, search, limit, offset)}

    @server.tool(annotations=READ)
    def get_trust_passport(ctx: Context, vendor_id: Identifier) -> dict[str, Any]:
        """Read the latest version, approved scope, expiry and evidence requirements for a vendor."""
        with _tool_transaction(ctx) as (session, actor):
            return services.get_passport(session, actor, vendor_id)

    @server.tool(annotations=SUBMIT)
    def submit_change_request(ctx: Context, request: RequestCreate) -> dict[str, Any]:
        """Save a proposal for human review. Omitted fields inherit from the base passport.

        Supplying a list replaces the entire list. Null records unknown information.
        Use integer minor units for annual_spend_minor (INR 600,000 equals 60,000,000 paise).
        Reuse the same idempotency_key on retries. This tool cannot authorize a change.
        """
        with _tool_transaction(ctx, "submit") as (session, actor):
            result = services.submit_request(session, actor, request)
            return {**result, "url": f"{origin}/requests/{result['id']}"}

    @server.tool(annotations=READ)
    def get_request_evaluation(ctx: Context, request_id: Identifier) -> dict[str, Any]:
        """Read the saved request's scope diff, policy findings, evidence issues and clearance."""
        with _tool_transaction(ctx) as (session, actor):
            return services.get_request(session, actor, request_id)

    @server.tool(annotations=READ)
    def get_clearance_status(
        ctx: Context, vendor_id: Identifier | None = None, request_id: Identifier | None = None,
    ) -> dict[str, Any]:
        """Get current clearance for exactly one vendor or request, including outstanding findings."""
        if (vendor_id is None) == (request_id is None):
            raise ToolError("Supply exactly one vendor_id or request_id.")
        with _tool_transaction(ctx) as (session, actor):
            if vendor_id:
                return services.vendor_clearance(session, actor, vendor_id)
            return services.get_request(session, actor, request_id)

    allowed_origins = [origin, "https://claude.ai", "https://claude.com"] if url.scheme == "https" else [origin]
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True, allowed_hosts=[url.netloc], allowed_origins=allowed_origins,
    )
    transport = server.streamable_http_app(
        streamable_http_path="/mcp", json_response=True, stateless_http=True,
        transport_security=security, max_request_body_size=64 * 1024,
    )
    routes = [Route("/mcp", ConnectorEndpoint(transport), methods=["GET", "POST", "DELETE"])]
    return Starlette(routes=routes), server.session_manager.run

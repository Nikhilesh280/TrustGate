"""Verify discovery over HTTPS. Use --submit to create an evaluator proposal."""

import argparse
import asyncio
import getpass
import json
import os
import secrets
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client


TOOLS = {
    "list_vendors", "get_trust_passport", "submit_change_request",
    "get_request_evaluation", "get_clearance_status",
}


@asynccontextmanager
async def connect(endpoint, credential, mode="auto"):
    parsed = urlsplit(endpoint)
    loopback = parsed.hostname in {"127.0.0.1", "localhost", "::1"}
    async with httpx2.AsyncClient(headers={"x-api-key": credential}, timeout=30, trust_env=not loopback) as http:
        transport = streamable_http_client(endpoint, http_client=http)
        async with Client(transport, mode=mode) as client:
            yield client


async def call(client, name, arguments):
    result = await client.call_tool(name, arguments)
    if result.is_error:
        raise ValueError(result.content[0].text)
    return result.structured_content


async def verify(endpoint, credential, submit, title, idempotency_key):
    async with connect(endpoint, credential) as client:
        listed = {tool.name for tool in (await client.list_tools()).tools}
        if listed != TOOLS:
            raise RuntimeError(f"Unexpected tool catalog: {sorted(listed)}")
        vendors = await call(client, "list_vendors", {"search": "NovaDesk AI"})
        vendor = next(item for item in vendors["items"] if item["name"] == "NovaDesk AI")
        passport = await call(client, "get_trust_passport", {"vendor_id": vendor["id"]})
        report = {"tools": sorted(listed), "vendor_id": vendor["id"], "passport_version": passport["version"]}
        if submit:
            created = await call(client, "submit_change_request", {"request": {
                "vendor_id": vendor["id"], "base_version": passport["version"],
                "title": title, "description": "Request a 365-day retention period for procurement review.",
                "proposed_scope": {"retention_days": 365}, "idempotency_key": idempotency_key,
            }})
            saved = await call(client, "get_request_evaluation", {"request_id": created["id"]})
            report.update(request_id=saved["id"], request_code=saved["request_code"],
                          clearance=saved["evaluation"]["clearance"], url=created["url"])
        return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("endpoint", help="Public HTTPS MCP URL ending in /mcp")
    parser.add_argument("--submit", action="store_true", help="Persist a new proposal in the synthetic workspace")
    parser.add_argument("--title", default="Connector verification")
    parser.add_argument("--idempotency-key", default=None, help="Reuse a key to retry one identical submission")
    args = parser.parse_args()
    url = urlsplit(args.endpoint)
    loopback = url.hostname in {"127.0.0.1", "localhost", "::1"} and url.scheme == "http"
    if ((url.scheme != "https" and not loopback) or not url.netloc or url.username or url.password or url.path != "/mcp"
            or url.query or url.fragment):
        parser.error("Supply the HTTPS connector URL ending in /mcp, or a local loopback URL.")
    credential = os.getenv("MCP_CONNECTOR_TOKEN") or getpass.getpass("Private connector credential: ")
    report = asyncio.run(verify(args.endpoint, credential, args.submit, args.title,
                                args.idempotency_key or secrets.token_urlsafe(18)))
    print(json.dumps(report))

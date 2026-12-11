"""Exercise actual Streamable HTTP traffic, SDK negotiation and committed records."""

import asyncio
import secrets
import socket
import threading
import time
from contextlib import asynccontextmanager

import httpx
import pytest
import uvicorn
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import db
from app.mcp.server import build_connector
from app.mcp.verify import TOOLS, call, connect
from app.models import ChangeRequest, Connector, Workspace
from app.seed import seed


@pytest.fixture
def endpoint(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{(tmp_path / 'connector.sqlite').as_posix()}")
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db.Base.metadata.create_all(engine)
    monkeypatch.setattr(db, "SessionLocal", sessions)
    credential = secrets.token_urlsafe(40)
    monkeypatch.setenv("DEMO_REVIEWER_EMAIL", "review@example.invalid")
    monkeypatch.setenv("DEMO_REVIEWER_PASSWORD", secrets.token_urlsafe(24))
    monkeypatch.setenv("MCP_CONNECTOR_TOKEN", credential)
    with sessions.begin() as session:
        seed(session)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        origin = f"http://127.0.0.1:{sock.getsockname()[1]}"
        monkeypatch.setenv("APP_BASE_URL", origin)
        app, run_transport = build_connector()

        @asynccontextmanager
        async def lifespan(_app):
            async with run_transport():
                yield

        app.router.lifespan_context = lifespan
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started and thread.is_alive() and time.monotonic() < deadline:
                time.sleep(0.02)
            assert server.started, "The local MCP transport failed to start"
            yield origin + "/mcp", credential, sessions
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            engine.dispose()


@pytest.mark.parametrize("mode", ["legacy", "auto"])
def test_protocol_workflow(endpoint, mode):
    url, token, sessions = endpoint

    async def workflow():
        async with connect(url, token, mode=mode) as client:
            tools = (await client.list_tools()).tools
            assert {tool.name for tool in tools} == TOOLS
            assert all(tool.annotations.read_only_hint == (tool.name != "submit_change_request") for tool in tools)
            vendors = await call(client, "list_vendors", {"search": "NovaDesk AI"})
            vendor = vendors["items"][0]
            passport = await call(client, "get_trust_passport", {"vendor_id": vendor["id"]})
            arguments = {"request": {
                "vendor_id": vendor["id"], "base_version": passport["version"], "title": "Longer retention",
                "description": "Retain records for one year.", "proposed_scope": {"retention_days": 365},
                "idempotency_key": "retention-evaluation",
            }}
            saved = await call(client, "submit_change_request", arguments)
            assert saved["url"] == url.removesuffix("/mcp") + "/requests/" + saved["id"]
            assert (await call(client, "submit_change_request", arguments))["id"] == saved["id"]
            evaluation = await call(client, "get_request_evaluation", {"request_id": saved["id"]})
            assert evaluation["evaluation"]["clearance"] == "HOLD"
            assert (await call(client, "get_clearance_status", {"request_id": saved["id"]}))["evaluation"]["blocking_count"]
            assert await call(client, "get_clearance_status", {"vendor_id": vendor["id"]})
            with sessions() as session:
                row = session.get(ChangeRequest, saved["id"])
                assert row.source == "CLAUDE_MCP"
                assert row.proposed_scope["permission"] == passport["approved_scope"]["permission"]
                assert row.proposed_scope["retention_days"] == 365
            arguments["request"]["proposed_scope"]["retention_days"] = 30
            assert (await client.call_tool("submit_change_request", arguments)).is_error
            arguments["request"]["proposed_scope"]["unsupported_field"] = True
            assert (await client.call_tool("submit_change_request", arguments)).is_error

    asyncio.run(workflow())


def test_transport_permissions(endpoint):
    url, token, sessions = endpoint
    with httpx.Client(trust_env=False, timeout=5) as http:
        assert http.post(url, json={}).status_code == 401
        assert http.post(url, headers={"x-api-key": "incorrect"}, json={}).status_code == 401
        headers = {"x-api-key": token, "Accept": "application/json, text/event-stream"}
        assert http.post(url, headers={**headers, "Origin": "https://untrusted.invalid"}, json={}).status_code == 403
        assert http.post(url, headers=headers, json={"text": "x" * 65536}).status_code == 413
        assert http.post(url, headers={**headers, "Authorization": "Bearer mismatched-token"}, json={}).status_code == 401
        bearer_headers = {"Authorization": f"Bearer {token}", "Accept": "application/json, text/event-stream"}
        init_payload = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "check", "version": "1"},
        }}
        assert http.post(url, headers=bearer_headers, json=init_payload).status_code == 200
        with sessions.begin() as session:
            other = Workspace(name="Isolated Workspace")
            session.add(other)
            session.flush()
            other_token = secrets.token_urlsafe(36)
            from app.services import digest
            session.add(Connector(workspace_id=other.id, token_hash=digest(other_token), scopes=["read", "submit"]))
        other_init = http.post(url, headers={"x-api-key": other_token, "Accept": "application/json, text/event-stream"},
                               json={"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                     "params": {"name": "list_vendors", "arguments": {}}}).json()
        assert other_init["result"]["structuredContent"]["items"] == []
        with sessions.begin() as session:
            session.scalar(select(Connector)).is_active = False
        assert http.post(url, headers=headers, json={}).status_code == 401


def test_render_origin_fallback_and_claude_https_origin(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    engine = create_engine(f"sqlite:///{(tmp_path / 'https_origin.sqlite').as_posix()}")
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    db.Base.metadata.create_all(engine)
    monkeypatch.setattr(db, "SessionLocal", sessions)
    credential = secrets.token_urlsafe(40)
    monkeypatch.setenv("DEMO_REVIEWER_EMAIL", "review@example.invalid")
    monkeypatch.setenv("DEMO_REVIEWER_PASSWORD", secrets.token_urlsafe(24))
    monkeypatch.setenv("MCP_CONNECTOR_TOKEN", credential)
    with sessions.begin() as session:
        seed(session)
    monkeypatch.delenv("APP_BASE_URL", raising=False)
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://trustgate-demo.onrender.com")
    assert db.app_origin() == "https://trustgate-demo.onrender.com"

    app, run_transport = build_connector()

    @asynccontextmanager
    async def lifespan(_app):
        async with run_transport():
            yield

    app.router.lifespan_context = lifespan
    init_payload = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "claude", "version": "1"},
    }}
    with TestClient(app, base_url="https://trustgate-demo.onrender.com") as client:
        ok = client.post(
            "/mcp",
            headers={"x-api-key": credential, "Origin": "https://claude.ai",
                     "Accept": "application/json, text/event-stream"},
            json=init_payload,
        )
        assert ok.status_code == 200
        blocked = client.post(
            "/mcp",
            headers={"x-api-key": credential, "Origin": "https://untrusted.invalid",
                     "Accept": "application/json, text/event-stream"},
            json=init_payload,
        )
        assert blocked.status_code == 403
    engine.dispose()

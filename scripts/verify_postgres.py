"""Run inside the local Compose web container, with backend as the working directory.

PowerShell: Get-Content -Raw scripts/verify_postgres.py | docker compose exec -T web python -
POSIX: docker compose exec -T web python - < scripts/verify_postgres.py
"""

import asyncio
import os
import secrets
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from uuid import uuid4

import httpx2
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool


@contextmanager
def running_server(env, port):
    child = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
         "--port", str(port), "--log-level", "warning", "--no-access-log"], env=env,
    )
    try:
        with httpx2.Client(base_url=env["APP_BASE_URL"], timeout=3, trust_env=False,
                           headers={"X-Requested-With": "TrustGate"}) as client:
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and child.poll() is None:
                try:
                    if client.get("/readyz").status_code == 200:
                        break
                except httpx2.TransportError:
                    pass
                time.sleep(0.1)
            else:
                raise RuntimeError("The isolated application failed readiness.")
            yield client
    finally:
        child.terminate()
        child.wait(timeout=10)


def login(client, env):
    client.post("/api/v1/auth/login", json={"email":env["DEMO_REVIEWER_EMAIL"],
                "password":env["DEMO_REVIEWER_PASSWORD"]}).raise_for_status()


def exercise(env, port):
    from app.mcp.verify import verify

    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], env=env, check=True)
    subprocess.run([sys.executable, "-m", "app.seed"], env=env, check=True)
    with running_server(env, port) as client:
        report = asyncio.run(verify(env["APP_BASE_URL"]+"/mcp", env["MCP_CONNECTOR_TOKEN"],
                                    True, "PostgreSQL verification", uuid4().hex))
        assert report["clearance"] == "HOLD" and len(report["tools"]) == 5
        login(client, env)
        path = "/api/v1/requests/" + report["request_id"]
        vendor_path = "/api/v1/vendors/" + report["vendor_id"]
        original = client.get(vendor_path+"/passport").raise_for_status().json()
        assert original["version"] == 1
        created = client.get(path).raise_for_status().json()
        assert created["source"] == "CLAUDE_MCP"
        decision = {"revision":created["revision"], "reason":"Reviewed the proposed internal access."}
        assert client.post(path+"/approve", json=decision).status_code == 409
        edited = client.patch(path, json={"revision":created["revision"], "proposed_scope":{
            "retention_days":30, "integrations":["internal_knowledge_base"]}}).raise_for_status().json()
        assert edited["evaluation"]["clearance"] == "ELIGIBLE_FOR_APPROVAL"
        decision["revision"] = edited["revision"]
        approved = client.post(path+"/approve", json=decision).raise_for_status().json()
        assert approved["evaluation"]["clearance"] == "CLEARED"

    subprocess.run([sys.executable, "-m", "app.seed"], env=env, check=True)
    with running_server(env, port) as client:
        login(client, env)
        persisted = client.get(path).raise_for_status().json()
        assert persisted["workflow_status"] == "APPROVED"
        assert persisted["decision"]["reason"] == decision["reason"]
        history = client.get(vendor_path+"/passports").raise_for_status().json()
        assert [item["version"] for item in history] == [2,1]
        assert history[1] == original
        assert history[0]["approved_scope"]["integrations"] == ["internal_knowledge_base"]
        records = client.get("/api/v1/audit", params={"entity_id":created["id"]}).raise_for_status().json()
        actions = {r["action"] for r in records if r["entity_id"] == created["id"]}
        assert {"Change requested","Request revised","Request approved"} <= actions, sorted(actions)
    print("PASS: migrated PostgreSQL, seeded, discovered five MCP tools, submitted and held proposal, "
          "edited and approved over REST, repeated seed, restarted server, verified both passports and audit.")


def main():
    url = make_url(os.environ["DATABASE_URL"])
    if url.host != "db" or url.get_backend_name() != "postgresql":
        raise RuntimeError("This verification targets only the local Compose db service.")
    temporary_name = "tg_check_" + uuid4().hex
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT", poolclass=NullPool)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    env = {**os.environ, "DATABASE_URL":url.set(database=temporary_name).render_as_string(hide_password=False),
           "APP_BASE_URL":f"http://127.0.0.1:{port}", "APP_ENV":"test", "SESSION_COOKIE_SECURE":"false",
           "DEMO_WORKSPACE":"Disposable PostgreSQL check", "DEMO_REVIEWER_EMAIL":"reviewer@example.invalid",
           "DEMO_REVIEWER_PASSWORD":secrets.token_urlsafe(24), "MCP_CONNECTOR_TOKEN":secrets.token_urlsafe(40)}
    with admin.connect() as connection:
        connection.exec_driver_sql(f'CREATE DATABASE "{temporary_name}"')
        try:
            exercise(env, port)
        finally:
            connection.exec_driver_sql(f'DROP DATABASE "{temporary_name}"')
    admin.dispose()


if __name__ == "__main__":
    main()


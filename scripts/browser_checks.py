"""Run Playwright against a local app server and an isolated, seeded database."""
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory(prefix="trustgate-browser-") as directory:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        database = os.getenv("E2E_DATABASE_URL") or f"sqlite:///{Path(directory).as_posix()}/e2e.db"
        no_proxy = ",".join(filter(None, [os.getenv("NO_PROXY", ""), "127.0.0.1,localhost,::1"]))
        env = dict(os.environ, APP_BASE_URL=origin, PYTHONPATH=str(ROOT / "backend"),
                   APP_ENV="test", DATABASE_URL=database, DEMO_WORKSPACE="Meridian Demo",
                   DEMO_REVIEWER_EMAIL="browser@trustgate.example", SESSION_COOKIE_SECURE="false",
                   DEMO_REVIEWER_PASSWORD=secrets.token_urlsafe(32), SESSION_SECRET=secrets.token_urlsafe(32),
                   MCP_CONNECTOR_TOKEN=secrets.token_urlsafe(32), TRUSTGATE_TEST_PYTHON=sys.executable,
                   NO_PROXY=no_proxy, no_proxy=no_proxy)
        def run(*args):
            subprocess.run([sys.executable, *args], env=env, cwd=ROOT / "backend", check=True)
        if os.getenv("E2E_DATABASE_URL"):
            run("-c", "from app.db import engine; from sqlalchemy import inspect;"
                "assert not inspect(engine).get_table_names(), 'E2E_DATABASE_URL must target an empty disposable database'")
        run("-m", "alembic", "upgrade", "head")
        run("-m", "app.seed")
        os.environ.update(env)
        sys.path.insert(0, str(ROOT / "backend"))
        import uvicorn
        from app.db import engine
        config = uvicorn.Config("app.main:app", host="127.0.0.1", port=port, access_log=False)
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        direct = build_opener(ProxyHandler({}))
        try:
            for _ in range(100):
                if not thread.is_alive():
                    raise RuntimeError("Test server failed to start")
                try:
                    with direct.open(Request(origin + "/readyz"), timeout=1) as response:
                        if response.status == 200:
                            break
                except (URLError, TimeoutError):
                    time.sleep(0.2)
            else:
                raise RuntimeError("Timed out waiting for test server readiness")
            npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
            subprocess.run([npm, "test"], env=env, cwd=ROOT / "e2e", check=True)
        finally:
            server.should_exit = True
            thread.join(timeout=15)
            engine.dispose()


if __name__ == "__main__":
    main()

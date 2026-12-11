import os
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm.exc import StaleDataError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Receive, Scope, Send
from starlette.datastructures import Headers

from . import db, models
from .api import router
from .mcp.server import build_connector

ORIGIN = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
DIST = Path(os.getenv("FRONTEND_DIST", db.ROOT / "frontend" / "dist"))
MAX_BODY = 128 * 1024


def error_response(status, message, correlation, details=None):
    payload = {"code": f"HTTP_{status}", "message": message, "correlation_id": correlation}
    if details:
        payload["fields"] = details
    return JSONResponse({"error": payload}, status_code=status)


class BrowserBoundary:
    """Bound REST bodies before parsing and require same-origin browser mutations."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        correlation = uuid4().hex
        scope.setdefault("state", {})["correlation"] = correlation
        headers = Headers(scope=scope)
        api = scope["path"].startswith("/api/")

        async def secure_send(event):
            if event["type"] == "http.response.start":
                fields = event.setdefault("headers", [])
                fields.extend([(b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY"),
                               (b"referrer-policy", b"same-origin"), (b"x-request-id", correlation.encode())])
                if db.PRODUCTION:
                    fields.append((b"strict-transport-security", b"max-age=31536000"))
                if api or scope["path"] == "/mcp":
                    fields.append((b"cache-control", b"no-store"))
                else:
                    fields.append((b"content-security-policy", b"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"))
            await send(event)

        if api and scope["method"] not in {"GET", "HEAD", "OPTIONS"}:
            if headers.get("x-requested-with") != "TrustGate" or headers.get("origin", ORIGIN) != ORIGIN:
                return await error_response(403, "This operation requires a same-origin workspace request.", correlation)(scope, receive, secure_send)
            body = bytearray()
            while True:
                chunk = await receive()
                if chunk["type"] == "http.disconnect":
                    return
                body.extend(chunk.get("body", b""))
                if len(body) > MAX_BODY:
                    return await error_response(413, "The submitted request is too large.", correlation)(scope, receive, secure_send)
                if not chunk.get("more_body"):
                    break

            async def replay():
                nonlocal body
                if body is None:
                    return await receive()
                data, body = body, None
                return {"type": "http.request", "body": bytes(data), "more_body": False}

            return await self.app(scope, replay, secure_send)
        return await self.app(scope, receive, secure_send)


connector, connector_lifespan = build_connector()


@asynccontextmanager
async def lifespan(application):
    async with connector_lifespan():
        yield


app = FastAPI(title="TrustGate", version="1.0", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(BrowserBoundary)
app.include_router(router)
app.router.routes.extend(connector.routes)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, err):
    return error_response(err.status_code, str(err.detail), request.state.correlation)


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, err):
    fields = [{"field": ".".join(map(str, item["loc"][1:])), "message": item["msg"]} for item in err.errors()]
    first = fields[0]
    return error_response(422, f"{first['field']}: {first['message']}", request.state.correlation, fields)


@app.exception_handler(IntegrityError)
@app.exception_handler(StaleDataError)
async def conflict(request: Request, err):
    return error_response(409, "This record already exists or has changed. Refresh and review the current version.", request.state.correlation)


@app.exception_handler(SQLAlchemyError)
async def unavailable(request: Request, err):
    return error_response(503, "The database is temporarily unavailable.", request.state.correlation)


@app.get("/healthz")
def health():
    return {"status": "alive"}


@app.get("/readyz")
def readiness():
    with db.SessionLocal() as session:
        session.execute(select(models.Workspace.id).limit(1))
    return {"status": "ready"}


app.mount("/assets", StaticFiles(directory=DIST / "assets", check_dir=False), name="assets")


@app.get("/gate.svg")
def brand_mark():
    return FileResponse(DIST / "gate.svg")


@app.get("/{path:path}")
def frontend(path: str):
    section = path.split("/", 1)[0]
    if section not in {"", "login", "vendors", "requests", "evidence", "audit", "connect", "team"}:
        raise HTTPException(404, "Resource not found.")
    index = DIST / "index.html"
    if not index.is_file():
        raise HTTPException(503, "The frontend build is unavailable.")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})

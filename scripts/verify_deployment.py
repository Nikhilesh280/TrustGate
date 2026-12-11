"""Read-only smoke check against a deployed origin. The connector CLI verifies MCP."""
import argparse
import json
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener, urlopen


def check(origin, path, status, content_type, opener=None):
    try:
        response = (opener.open if opener else urlopen)(Request(origin + path), timeout=45)
    except HTTPError as error:
        response = error
    with response:
        if response.status != status or content_type not in response.headers.get("Content-Type", ""):
            raise RuntimeError(f"{path} returned unexpected HTTP status or content type ({response.status})")
        if content_type == "application/json":
            json.load(response)
        print(f"{response.status} {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin")
    origin = parser.parse_args().origin.rstrip("/")
    url = urlsplit(origin)
    if not url.hostname or url.username or url.password or url.path or url.query or url.fragment:
        parser.error("Supply a bare origin without credentials, parameters or a path.")
    if url.scheme != "https" and not (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1"}):
        parser.error("Use HTTPS for public origins.")
    opener = build_opener(ProxyHandler({})) if url.hostname in {"localhost", "127.0.0.1"} else None
    for path in ("/", "/vendors", "/requests"):
        check(origin, path, 200, "text/html", opener)
    for path in ("/healthz", "/readyz"):
        check(origin, path, 200, "application/json", opener)
    check(origin, "/mcp", 401, "application/json", opener)

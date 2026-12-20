"""Framework-agnostic request/response plumbing shared by every API endpoint.

Endpoints are plain functions ``fn(Request) -> Response``. ``make_handler`` adapts one to the
``BaseHTTPRequestHandler`` subclass that Vercel's Python runtime expects, and the tests call the
functions directly, so no web framework is needed.
"""
import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

MAX_BODY = 64 * 1024


class Request:
    def __init__(self, method="GET", path="/", headers=None, body=b"", remote_addr=""):
        self.method = method.upper()
        parts = urlsplit(path)
        self.path = parts.path
        self.query = {k: v[-1] for k, v in parse_qs(parts.query).items()}
        self.headers = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
        self.body = body or b""
        self.remote_addr = remote_addr

    def json(self):
        """Parsed JSON object body; raises ValueError if it is not a JSON object."""
        data = json.loads(self.body.decode("utf-8") or "{}")
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object")
        return data


class Response:
    def __init__(self, status=200, body=b"", headers=None):
        self.status = status
        self.headers = list(headers or [])
        self.body = body.encode("utf-8") if isinstance(body, str) else body

    def header(self, name, value):
        self.headers.append((name, value))
        return self

    def get(self, name):
        name = name.lower()
        return next((v for k, v in self.headers if k.lower() == name), None)

    def json_body(self):
        return json.loads(self.body.decode("utf-8"))


def json_response(status, payload, headers=None):
    body = json.dumps(payload, ensure_ascii=False, default=str, separators=(",", ":"))
    out = Response(status, body, [("Content-Type", "application/json; charset=utf-8"), ("Cache-Control", "no-store")])
    for k, v in headers or []:
        out.header(k, v)
    return out


def text_response(status, text, content_type="text/plain; charset=utf-8", headers=None):
    out = Response(status, text, [("Content-Type", content_type), ("Cache-Control", "no-store")])
    for k, v in headers or []:
        out.header(k, v)
    return out


def make_handler(fn):
    """Build the ``handler`` class Vercel looks for from an endpoint function."""

    class handler(BaseHTTPRequestHandler):  # noqa: N801 - name required by the runtime
        def _run(self):
            try:
                length = min(int(self.headers.get("content-length") or 0), MAX_BODY + 1)
            except ValueError:
                length = 0
            body = self.rfile.read(length) if length else b""
            if len(body) > MAX_BODY:
                resp = json_response(413, {"ok": False, "error": "Bad request"})
            else:
                req = Request(self.command, self.path, dict(self.headers.items()), body, self.client_address[0])
                try:
                    resp = fn(req)
                except Exception as exc:  # last-resort guard: never leak a traceback to the client
                    print("unhandled error:", type(exc).__name__, exc)
                    resp = json_response(500, {"ok": False, "error": "Server error"})
            self.send_response(resp.status)
            seen = False
            for k, v in resp.headers:
                self.send_header(k, v)
                seen = seen or k.lower() == "content-length"
            if not seen:
                self.send_header("Content-Length", str(len(resp.body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(resp.body)

        do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = do_HEAD = do_OPTIONS = _run

        def log_message(self, *args):  # Vercel captures stdout; keep it quiet
            pass

    return handler

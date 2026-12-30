"""Framework-agnostic request/response plumbing shared by every API endpoint.

Endpoints are plain functions ``fn(Request) -> Response``. ``make_handler`` adapts one to the
``BaseHTTPRequestHandler`` subclass that Vercel's Python runtime expects, and the tests call the
functions directly, so no web framework is needed.
"""
import json
from urllib.parse import parse_qs, urlsplit

MAX_BODY = 64 * 1024
MAX_ADMIN_BODY = 768 * 1024  # a course picture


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


def serve(h, fn):
    """Run endpoint ``fn`` for the BaseHTTPRequestHandler instance ``h`` and write the response."""
    limit = MAX_ADMIN_BODY if h.path.startswith("/api/admin/") else MAX_BODY
    try:
        length = min(int(h.headers.get("content-length") or 0), limit + 1)
    except ValueError:
        length = 0
    body = h.rfile.read(length) if length > 0 else b""
    if len(body) > limit:
        resp = json_response(413, {"ok": False, "error": "Bad request"})
    else:
        req = Request(h.command, h.path, dict(h.headers.items()), body, h.client_address[0])
        try:
            resp = fn(req)
        except Exception as exc:  # last-resort guard: never leak a traceback to the client
            print("unhandled error:", type(exc).__name__, exc)
            resp = json_response(500, {"ok": False, "error": "Server error"})
    h.send_response(resp.status)
    seen = False
    for k, v in resp.headers:
        h.send_header(k, v)
        seen = seen or k.lower() == "content-length"
    if not seen:
        h.send_header("Content-Length", str(len(resp.body)))
    h.end_headers()
    if h.command != "HEAD":
        h.wfile.write(resp.body)


def quiet(self, *args):  # Vercel captures stdout; keep request logging out of it
    pass

"""API behaviour tests (port of the old scripts/test-api.mjs). Uses the in-memory store, no network."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("INQUIRY_STORE", "memory")
os.environ["SESSION_SECRET"] = "test-secret-test-secret-test-secret"
os.environ["ADMIN_EMAIL"] = "Admin@Example.com"
os.environ["ADMIN_PASSWORD"] = "correct horse battery"
os.environ.pop("RESEND_API_KEY", None)

from api._lib import admin, auth, db, inquiry  # noqa: E402
from api._lib.core import Request  # noqa: E402

HOST = "zebracode.test"
JSON_H = {"content-type": "application/json", "host": HOST}


def post(fn, body, headers=None, ip="1.1.1.1", raw=None, method="POST"):
    h = {**JSON_H, "x-forwarded-for": ip, **(headers or {})}
    data = raw if raw is not None else json.dumps(body).encode()
    return fn(Request(method, "/", h, data))


VALID = {"source": "contact", "name": "Ada Lovelace", "email": "Ada@Example.com",
         "message": "I would like a website for my company."}


class InquiryTests(unittest.TestCase):
    def setUp(self):
        db.reset_memory()

    def test_valid_save(self):
        r = post(inquiry.handle, VALID)
        self.assertEqual(r.status, 201)
        self.assertTrue(r.json_body()["ok"])
        self.assertEqual(db.list_inquiries()[0]["email"], "ada@example.com")

    def test_validation(self):
        self.assertEqual(post(inquiry.handle, {**VALID, "email": "nope"}).status, 422)
        self.assertEqual(post(inquiry.handle, {**VALID, "name": " "}).status, 422)
        self.assertEqual(post(inquiry.handle, {**VALID, "message": "short"}).status, 422)
        r = post(inquiry.handle, {**VALID, "source": "quote", "message": ""})
        self.assertEqual(r.status, 422)
        self.assertIn("project_type", r.json_body()["errors"])
        ok = post(inquiry.handle, {**VALID, "source": "quote", "message": "", "project_type": "website"})
        self.assertEqual(ok.status, 201)

    def test_error_messages_come_from_catalog(self):
        from api._lib import messages
        r = post(inquiry.handle, {**VALID, "email": ""})
        self.assertEqual(r.json_body()["errors"]["email"], messages.EMAIL_REQUIRED)

    def test_method_and_origin(self):
        r = inquiry.handle(Request("GET", "/", {"host": HOST}))
        self.assertEqual((r.status, r.get("allow")), (405, "POST"))
        self.assertEqual(post(inquiry.handle, VALID, {"origin": "https://evil.example"}).status, 400)
        self.assertEqual(post(inquiry.handle, VALID, {"content-type": "text/plain"}).status, 400)
        self.assertEqual(post(inquiry.handle, VALID, {"origin": f"https://{HOST}"}).status, 201)
        self.assertEqual(post(inquiry.handle, None, raw=b"{not json").status, 400)

    def test_honeypot(self):
        r = post(inquiry.handle, {**VALID, "website": "http://spam"})
        self.assertEqual((r.status, r.json_body()), (200, {"ok": True}))
        self.assertEqual(db.list_inquiries(), [])

    def test_rate_limit(self):
        codes = [post(inquiry.handle, VALID, ip="9.9.9.9").status for _ in range(6)]
        self.assertEqual(codes, [201] * 5 + [429])
        self.assertEqual(post(inquiry.handle, VALID, ip="8.8.8.8").status, 201)

    def test_cleaning(self):
        post(inquiry.handle, {**VALID, "name": "  Bob\x00\x07  ", "estimate_low": "abc", "estimate_high": 1234.6})
        row = db.list_inquiries()[0]
        self.assertEqual(row["name"], "Bob")
        self.assertIsNone(row["estimate_low"])
        self.assertEqual(row["estimate_high"], 1235)


class AdminTests(unittest.TestCase):
    def setUp(self):
        db.reset_memory()
        post(inquiry.handle, VALID)
        post(inquiry.handle, {**VALID, "name": "=cmd|' /C calc'!A0", "email": "b@example.com"}, ip="2.2.2.2")

    def cookie(self):
        r = post(admin.login, {"email": "admin@example.com", "password": "correct horse battery"})
        self.assertEqual(r.status, 200)
        c = r.get("set-cookie")
        self.assertIn("HttpOnly", c)
        self.assertIn("SameSite=Strict", c)
        return {"cookie": c.split(";")[0]}

    def get(self, fn, path="/", cookie=None):
        return fn(Request("GET", path, {"host": HOST, **(cookie or {})}))

    def test_requires_login(self):
        self.assertEqual(self.get(admin.inquiries).status, 401)
        self.assertEqual(self.get(admin.export).status, 401)

    def test_bad_password(self):
        self.assertEqual(post(admin.login, {"email": "admin@example.com", "password": "nope"}).status, 401)

    def test_list_hides_ip_hash(self):
        r = self.get(admin.inquiries, "/?status=new", self.cookie())
        body = r.json_body()
        self.assertEqual(r.status, 200)
        self.assertEqual(len(body["items"]), 2)
        self.assertEqual(body["counts"], {"new": 2})
        self.assertTrue(all("ip_hash" not in i for i in body["items"]))
        self.assertEqual(len(self.get(admin.inquiries, "/?q=lovelace", self.cookie()).json_body()["items"]), 1)

    def test_patch(self):
        c = self.cookie()
        item = self.get(admin.inquiries, "/", c).json_body()["items"][0]
        r = post(admin.inquiries, {"id": item["id"], "status": "won", "notes": "call back"}, c, method="PATCH")
        self.assertEqual((r.status, r.json_body()["item"]["status"]), (200, "won"))
        self.assertEqual(post(admin.inquiries, {"id": item["id"], "status": "bogus"}, c, method="PATCH").status, 422)
        self.assertEqual(post(admin.inquiries, {"id": 999, "status": "won"}, c, method="PATCH").status, 404)
        self.assertEqual(post(admin.inquiries, {"id": item["id"]}, c, method="PATCH").status, 422)
        self.assertEqual(post(admin.inquiries, {"id": item["id"], "status": "won"},
                              {**c, "origin": "https://evil.example"}, method="PATCH").status, 400)

    def test_tampered_and_expired_cookie(self):
        c = self.cookie()
        value = c["cookie"]
        tampered = {"cookie": value[:-3] + ("AAA" if not value.endswith("AAA") else "BBB")}
        self.assertEqual(self.get(admin.inquiries, "/", tampered).status, 401)
        old = auth.create_session_cookie(now=1_000_000).split(";")[0]
        self.assertEqual(self.get(admin.inquiries, "/", {"cookie": old}).status, 401)

    def test_logout_clears_cookie(self):
        r = admin.logout(Request("POST", "/", JSON_H, b"{}"))
        self.assertIn("Max-Age=0", r.get("set-cookie"))

    def test_csv_export_neutralises_formulas(self):
        r = self.get(admin.export, "/", self.cookie())
        self.assertEqual(r.status, 200)
        self.assertIn("text/csv", r.get("content-type"))
        text = r.body.decode("utf-8")
        self.assertTrue(text.startswith("\ufeff"))
        self.assertIn("\"'=cmd|", text)
        self.assertNotIn("ip_hash", text.split("\r\n")[0])

    def test_node_compatible_cookie_format(self):
        # payload.signature, both base64url without padding, HMAC-SHA256 - same as the old Node code
        token = auth.create_session_cookie().split(";")[0].split("=", 1)[1]
        payload, sig = token.split(".")
        self.assertNotIn("=", payload + sig)
        self.assertEqual(sig, auth._hmac(payload))


class HealthTests(unittest.TestCase):
    def test_health_memory(self):
        r = admin.health(Request("GET", "/api/health"))
        self.assertEqual(r.status, 200)
        self.assertEqual(r.json_body()["database"], "ok")


class HttpEntrypointTests(unittest.TestCase):
    """Boot the real Vercel entry files on a local HTTP server and talk to them over a socket."""

    def request(self, module, method, path, body=None, headers=None):
        import http.client
        import importlib
        import threading
        from http.server import HTTPServer
        mod = importlib.import_module(module)
        self.assertTrue(issubclass(mod.handler, __import__("http.server").server.BaseHTTPRequestHandler))
        srv = HTTPServer(("127.0.0.1", 0), mod.handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=5)
            c.request(method, path, body=body, headers=headers or {})
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            srv.shutdown()
            srv.server_close()

    def test_health_over_http(self):
        status, headers, body = self.request("api.health", "GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["database"], "ok")
        self.assertEqual(headers["Cache-Control"], "no-store")

    def test_inquiry_over_http(self):
        db.reset_memory()
        payload = json.dumps(VALID).encode()
        status, _, body = self.request("api.inquiries", "POST", "/api/inquiries", payload,
                                       {"Content-Type": "application/json"})
        self.assertEqual((status, json.loads(body)["ok"]), (201, True))
        status, headers, _ = self.request("api.inquiries", "GET", "/api/inquiries")
        self.assertEqual((status, headers["Allow"]), (405, "POST"))

    def test_entry_files_declare_literal_handler_class(self):
        import glob
        import re
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        files = glob.glob(os.path.join(root, "api", "*.py")) + glob.glob(os.path.join(root, "api", "admin", "*.py"))
        self.assertEqual(len(files), 6)
        for f in files:  # Vercel's entrypoint detection needs this exact shape
            self.assertRegex(open(f).read(), r"(?m)^class handler\(BaseHTTPRequestHandler\):")


if __name__ == "__main__":
    unittest.main()

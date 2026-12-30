"""Newsletter signup, confirm / unsubscribe links and the dashboard list. In-memory store, no network."""
import json
import os
import re
import unittest
from unittest import mock

from tests.test_api import HOST, post  # also sets the test environment

from api._lib import admin, auth, db, newsletter, newsletter_text, subscribers, ticket_emails
from api._lib.core import Request

ENV = {"RESEND_API_KEY": "re_test", "NOTIFY_FROM": "Zebra Code <no-reply@zebracode.app>"}


class NewsletterTests(unittest.TestCase):
    def setUp(self):
        db.reset_memory()
        subscribers.reset_memory()
        self.sent, self.error = [], None

        def urlopen(req, timeout=None):
            if self.error:
                raise self.error
            self.sent.append(json.loads(req.data))
            return mock.MagicMock()
        for p in (mock.patch.dict(os.environ, ENV), mock.patch.object(ticket_emails.urllib.request, "urlopen", urlopen)):
            p.start()
            self.addCleanup(p.stop)
        self.cookie = {"cookie": auth.create_session_cookie().split(";")[0]}

    def signup(self, email="Ada@Example.com", ip="1.1.1.1", **more):
        return post(newsletter.handle, {"email": email, "lang": "en", "page": "/", **more}, ip=ip)

    def follow(self, method, action, token):
        r = newsletter.handle(Request(method, f"/api/newsletter?{action}={token}", {"host": HOST}))
        return r.status, r.body.decode()

    def token(self):
        return re.search(r"confirm=([\w-]+)", self.sent[-1]["text"]).group(1)

    def statuses(self):
        return {r["email"]: r["status"] for r in subscribers.everyone()}

    def test_signup_confirm_unsubscribe(self):
        self.assertEqual(self.signup().status, 200)
        self.assertEqual(self.sent[0]["to"], ["ada@example.com"])
        self.assertIn(f"https://zebracode.app/api/newsletter?confirm={self.token()}", self.sent[0]["html"])
        t = self.token()
        self.assertIn("<form", self.follow("GET", "confirm", t)[1])
        self.assertEqual(self.statuses(), {"ada@example.com": "pending"})  # opening the link changes nothing
        status, page = self.follow("POST", "confirm", t)
        self.assertEqual((status, "You are subscribed" in page), (200, True))
        self.assertEqual(self.statuses(), {"ada@example.com": "confirmed"})
        self.follow("GET", "unsubscribe", t)
        self.assertEqual(self.statuses(), {"ada@example.com": "confirmed"})
        self.assertIn("You are unsubscribed", self.follow("POST", "unsubscribe", t)[1])
        self.assertEqual(self.statuses(), {"ada@example.com": "unsubscribed"})
        self.assertEqual(self.follow("POST", "confirm", t)[0], 404)  # the old link cannot add them again
        self.signup()
        self.follow("POST", "confirm", t)
        self.assertEqual(self.statuses(), {"ada@example.com": "confirmed"})

    def test_bad_input(self):
        self.assertEqual(self.signup("").status, 422)
        self.assertEqual(self.signup("nope").json_body()["errors"]["email"], "Please enter a valid email address.")
        self.assertEqual(self.signup(website="http://spam").status, 200)
        self.assertEqual(post(newsletter.handle, {"email": "a@b.co"}, {"origin": "https://evil.example"}).status, 400)
        self.assertEqual(newsletter.handle(Request("GET", "/api/newsletter", {"host": HOST})).status, 405)
        self.assertEqual((self.sent, subscribers.everyone()), ([], []))
        for bad in ("x", "%3Cscript%3E"):
            self.assertEqual(self.follow("GET", "confirm", bad)[0], 404)
            self.assertEqual(self.follow("POST", "unsubscribe", bad)[0], 404)

    def test_known_address_gets_the_same_answer_and_no_email(self):
        first = self.signup()
        self.follow("POST", "confirm", self.token())
        again = self.signup()
        self.assertEqual((again.status, again.body, len(self.sent)), (first.status, first.body, 1))

    def test_limits(self):
        for i in range(5):
            self.assertEqual(self.signup(ip=f"2.2.2.{i}").status, 200)
        self.assertEqual(len(self.sent), 3)  # per address
        self.assertEqual([self.signup(f"p{i}@example.com").status for i in range(6)], [200] * 5 + [429])
        with mock.patch.object(newsletter, "MAX_PER_DAY", len(self.sent)):
            self.assertEqual(self.signup("late@example.com", ip="3.3.3.3").status, 503)

    def test_failed_email_is_reported_and_can_be_retried(self):
        self.error = OSError("down")
        for i in range(4):
            r = self.signup(ip=f"4.4.4.{i}")
            self.assertEqual((r.status, r.json_body()["ok"]), (503, False))
        self.error = None
        self.assertEqual(self.signup().status, 200)
        self.assertEqual(len(self.sent), 1)

    def test_languages(self):
        keys = set(newsletter_text.TEXT["en"])
        for lang, text in newsletter_text.TEXT.items():
            self.assertEqual(set(text), keys)
            self.signup(f"{lang}@example.com", ip=lang, lang=lang)
            self.assertEqual(self.sent[-1]["subject"], text["subject"])
            self.assertIn(f'<html lang="{lang}"', self.follow("GET", "confirm", self.token())[1])
        self.signup("x@example.com", lang="xx")
        self.assertEqual(self.sent[-1]["subject"], newsletter_text.TEXT["en"]["subject"])

    def test_address_is_escaped(self):
        self.signup('"<script>"@example.com')
        self.assertNotIn("<script", self.follow("GET", "confirm", self.token())[1])

    def test_dashboard(self):
        def call(method, path="/", body=b"", headers=None):
            return admin.subscriber_list(Request(method, path, {"host": HOST, **(headers or {})}, body))
        self.signup("=cmd@example.com")
        self.follow("POST", "confirm", self.token())
        self.signup("waiting@example.com")
        self.assertEqual(call("GET").status, 401)
        self.assertEqual(call("GET", "/?format=csv").status, 401)
        r = call("GET", headers=self.cookie)
        self.assertEqual(len(r.json_body()["items"]), 2)
        self.assertNotIn("token", r.json_body()["items"][0])
        self.assertNotIn("ip_hash", r.json_body()["items"][0])
        csv = call("GET", "/?format=csv", headers=self.cookie).body.decode()
        self.assertIn("\"'=cmd@example.com\"", csv)
        self.assertIn("/api/newsletter?unsubscribe=", csv)
        self.assertNotIn("waiting@", csv)
        write = {**self.cookie, "content-type": "application/json"}
        self.assertEqual(call("DELETE", body=b'{"id":1}', headers={"content-type": "application/json"}).status, 401)
        self.assertEqual(call("DELETE", body=b'{"id":1}', headers=write).status, 200)
        self.assertEqual(call("DELETE", body=b'{"id":1}', headers=write).status, 404)
        self.assertEqual(self.statuses(), {"waiting@example.com": "pending"})


if __name__ == "__main__":
    unittest.main()

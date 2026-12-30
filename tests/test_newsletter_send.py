"""Writing and sending newsletters. Uses the in-memory store and a fake Resend, no network."""
import io
import json
import os
import unittest
import urllib.error
from unittest import mock

from tests.test_api import HOST, post
from api._lib import admin, auth, newsletter, newsletter_send as ns, newsletter_store as store, subscribers
from api._lib.core import Request


class Resend:
    """Fake api.resend.com: keeps accepted emails, refuses chosen addresses, honours idempotency keys."""

    def __init__(self):
        self.mails, self.keys, self.bad, self.fail, self.used = [], set(), set(), [], None

    def __call__(self, req, timeout=None):
        data = json.loads(req.data)
        if self.fail:
            code, name = self.fail.pop(0)
            if code == "lost":  # accepted, but the answer never arrives
                self._accept(req, data)
                raise OSError("timeout")
            raise self._error(code, name)
        if any(m["to"][0] in self.bad for m in (data if isinstance(data, list) else [data])):
            raise self._error(422, "validation_error")
        self._accept(req, data)
        r = mock.MagicMock(status=200, headers={"x-resend-daily-quota": str(self.used)} if self.used is not None else {})
        r.__enter__.return_value = r
        return r

    def _accept(self, req, data):
        key = req.get_header("Idempotency-key")
        if key not in self.keys:
            self.keys.add(key)
            self.mails += data if isinstance(data, list) else [data]

    def _error(self, code, name):
        return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(json.dumps({"name": name}).encode()))

    @property
    def to(self):
        return [m["to"][0] for m in self.mails]


class SendTests(unittest.TestCase):
    def setUp(self):
        subscribers.reset_memory()
        store.reset_memory()
        self.resend = Resend()
        os.environ.pop("NEWSLETTER_PER_DAY", None)  # the tests also run in the Vercel build, with its settings
        for p in (mock.patch.dict(os.environ, {"RESEND_API_KEY": "k", "NOTIFY_FROM": "Z <n@zebracode.test>", "VERCEL_ENV": "production"}),
                  mock.patch.object(ns.urllib.request, "urlopen", self.resend), mock.patch.object(ns.time, "sleep"), mock.patch("builtins.print")):
            p.start()
            self.addCleanup(p.stop)
        self.cookie = {"cookie": auth.create_session_cookie().split(";")[0]}

    def people(self, n, lang="en", start=0):
        for i in range(start, start + n):
            subscribers.confirm(subscribers.request(f"p{i}@b.co", lang, "/", "h")["token"])
        for r in subscribers._memory:
            r["sends"] = 0  # confirmation emails of an earlier day

    def call(self, body=None, headers=None):
        h = {"host": HOST, "content-type": "application/json", **(self.cookie if headers is None else headers)}
        r = admin.subscriber_list(Request("POST" if body else "GET", "/api/admin/subscribers?do=newsletters", h, json.dumps(body or {}).encode()))
        return r.status, r.json_body()

    def draft(self, **k):
        return self.call({"action": "save", "subject": "News", "body": "Hello **you**", **k})[1]["item"]["id"]

    def test_login_needed(self):
        self.assertEqual(self.call(headers={})[0], 401)
        self.assertEqual(self.call({"action": "send", "id": 1}, headers={})[0], 401)

    def test_drafts(self):
        status, d = self.call({"action": "save", "subject": " ", "body": ""})
        self.assertEqual((status, set(d["errors"])), (422, {"subject", "body"}))
        i = self.draft()
        self.assertEqual(self.draft(id=i, subject="Better\nnews"), i)
        d = self.call()[1]
        self.assertEqual([(x["subject"], x["status"]) for x in d["items"]], [("Better news", "draft")])
        self.assertEqual((d["per_day"], d["left_today"], d["not_ready"]), (40, 40, ""))
        self.assertTrue(self.call({"action": "delete", "id": i})[1]["ok"])
        self.assertEqual(self.call({"action": "delete", "id": i})[0], 404)

    def test_marks_are_safe(self):
        out = ns.body_html("# Big <b>\n- one\n- two\nline\nnext **bold** [site](https://a.co/?a=1&b=2) https://b.co.\n[x](javascript:alert) <script>")
        self.assertIn("Big &lt;b&gt;</h2>", out)
        self.assertIn("<li>one</li><li>two</li></ul>", out)
        self.assertIn("line<br>next <strong>bold</strong>", out)
        self.assertIn('href="https://a.co/?a=1&amp;b=2"', out)
        self.assertIn(">https://b.co</a>.", out)
        self.assertNotIn("<script>", out)
        self.assertNotIn('href="javascript', out)
        self.assertIn('href="https://a.co/&quot;onclick=x"', ns.body_html('[x](https://a.co/"onclick=x)'))

    def test_send_and_unsubscribe(self):
        self.people(2)
        self.people(1, "fr", 2)
        d = self.call({"action": "send", "id": self.draft()})[1]
        self.assertEqual((d["why"], d["item"]["status"], d["item"]["sent"]), ("done", "sent", 3))
        self.assertEqual(self.resend.to, ["p0@b.co", "p1@b.co", "p2@b.co"])
        self.assertEqual(len({m["headers"]["List-Unsubscribe"] for m in self.resend.mails}), 3)
        self.assertIn("Se désabonner", self.resend.mails[2]["text"])
        url = self.resend.mails[0]["headers"]["List-Unsubscribe"].strip("<>")
        self.assertIn(url.split("?")[1], self.resend.mails[0]["html"])
        r = newsletter.handle(Request("POST", url.replace(newsletter.SITE_URL, ""), {"host": HOST, "content-type": "application/x-www-form-urlencoded"}, b"List-Unsubscribe=One-Click"))
        self.assertEqual(r.status, 200)
        self.assertEqual([r["email"] for r in subscribers.everyone() if r["status"] == "unsubscribed"], ["p0@b.co"])
        self.call({"action": "send", "id": self.draft()})
        self.assertEqual(self.resend.to[3:], ["p1@b.co", "p2@b.co"])

    def test_one_language(self):
        self.people(2)
        self.people(1, "fr", 2)
        self.call({"action": "send", "id": self.draft(audience="fr")})
        self.assertEqual(self.resend.to, ["p2@b.co"])

    def test_daily_limit_and_next_day(self):
        self.people(45)
        i = self.draft()
        d = self.call({"action": "send", "id": i})[1]
        self.assertEqual((d["why"], d["item"]["sent"], d["item"]["waiting"]), ("limit", 40, 5))
        self.assertEqual(ns.daily(), "limit")
        self.assertEqual(len(self.resend.mails), 40)
        self.assertEqual(self.call({"action": "send", "id": self.draft()})[0], 409)  # one at a time
        for v in store._sends.values():
            v["at"] -= ns.store.timedelta(days=1)
        self.assertEqual(ns.daily(), "done")
        self.assertEqual((len(self.resend.to), len(set(self.resend.to))), (45, 45))
        self.assertEqual(ns.daily(), "nothing")

    def test_previews_send_nothing_by_themselves(self):
        self.people(45)
        self.call({"action": "send", "id": self.draft()})
        with mock.patch.dict(os.environ, {"VERCEL_ENV": "preview"}):
            self.assertEqual(ns.daily(), "nothing")

    def test_confirmations_share_the_limit(self):
        self.people(45)
        subscribers._memory[0]["sends"] = 25
        self.assertEqual(self.call({"action": "send", "id": self.draft()})[1]["item"]["sent"], 25)

    def test_other_emails_have_priority(self):
        self.people(30)
        self.resend.used = 70  # Resend's own count: tickets were busy today
        i = self.draft()
        self.assertEqual(self.call({"action": "send", "id": i})[1]["why"], "limit")
        self.assertEqual((ns.daily(), len(self.resend.mails)), ("limit", 10))  # stays stopped until tomorrow

    def test_paid_plan(self):
        self.people(45)
        self.resend.used = 90
        with mock.patch.dict(os.environ, {"NEWSLETTER_PER_DAY": "1000"}):
            self.assertEqual(self.call({"action": "send", "id": self.draft()})[1]["item"]["sent"], 45)

    def test_bad_address_does_not_stop_the_rest(self):
        self.people(12)
        self.resend.bad = {"p3@b.co"}
        item = self.call({"action": "send", "id": self.draft()})[1]["item"]
        self.assertEqual((item["status"], item["sent"], item["failed"]), ("sent", 11, 1))
        self.assertEqual(len(set(self.resend.to)), 11)

    def test_lost_answer_sends_nobody_twice(self):
        self.people(12)
        self.resend.fail = [("lost", "")]
        i = self.draft()
        d = self.call({"action": "send", "id": i})[1]
        self.assertEqual((d["why"], d["item"]["sent"], d["item"]["waiting"]), ("problem", 0, 12))
        self.assertIn("could not be reached", d["item"]["problem"])
        d = self.call({"action": "send", "id": i})[1]
        self.assertEqual((d["item"]["status"], d["item"]["sent"], d["item"]["problem"]), ("sent", 12, ""))
        self.assertEqual((len(self.resend.to), len(set(self.resend.to))), (12, 12))

    def test_resend_limit(self):
        self.people(1)
        self.resend.fail = [(429, "daily_quota_exceeded")]
        self.assertIn("daily email limit", self.call({"action": "send", "id": self.draft()})[1]["item"]["problem"])

    def test_stop_and_continue(self):
        self.people(45)
        i = self.draft()
        self.call({"action": "send", "id": i})
        self.assertEqual(self.call({"action": "stop", "id": i})[1]["item"]["status"], "stopped")
        self.assertEqual(ns.daily(), "nothing")
        self.assertEqual(self.call({"action": "send", "id": i})[1]["item"]["status"], "sending")

    def test_test_email(self):
        body = {"action": "test", "subject": "News", "body": "Hi", "to": "me@b.co"}
        self.assertEqual(self.call({**body, "to": "nope"})[0], 422)
        self.assertEqual([self.call(body)[0], self.call(body)[0]], [200, 200])
        self.assertEqual([m["subject"] for m in self.resend.mails], ["[Test] News"] * 2)
        self.assertEqual(store.everything(), [])

    def test_not_set_up_or_nobody(self):
        i = self.draft()
        self.assertEqual(self.call({"action": "send", "id": i})[0], 422)
        with mock.patch.dict(os.environ, {"NOTIFY_FROM": ""}):
            self.assertEqual(self.call({"action": "send", "id": i})[0], 503)
            self.assertIn("RESEND_API_KEY", self.call()[1]["not_ready"])
        self.assertEqual(self.call()[1]["items"][0]["status"], "draft")

    def test_preview(self):
        self.assertIn("<strong>x</strong>", self.call({"action": "preview", "subject": "", "body": "**x**"})[1]["html"])


if __name__ == "__main__":
    unittest.main()

"""API behaviour tests (port of the old scripts/test-api.mjs). Uses the in-memory store, no network."""
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("INQUIRY_STORE", "memory")
os.environ["SESSION_SECRET"] = "test-secret-test-secret-test-secret"
os.environ["ADMIN_EMAIL"] = "Admin@Example.com"
os.environ["ADMIN_PASSWORD"] = "correct horse battery"
for _k in ("RESEND_API_KEY", "NOTIFY_FROM", "NOTIFY_EMAIL", "TICKET_TEAM",
           "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
    os.environ.pop(_k, None)

from api._lib import admin, auth, calls, care_plans, db, inquiry, messages, ticket_emails, tickets  # noqa: E402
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

    def test_bell_lists_new_tickets_and_calls(self):
        base = {"email": "a@b.co", "status": "new", "message": "hi"}
        for name, source, status in (("Ann", "contact", "new"), ("Bob", "call", "new"), ("Eve", "contact", "spam"), ("Stu", "academy", "new")):
            row = db.insert_inquiry({**base, "name": name, "source": source})
            db.update_inquiry(row["id"] if isinstance(row, dict) else row, status=status)
        r = self.get(admin.inquiries, "/?view=notices", self.cookie())
        self.assertEqual([n["title"] for n in r.json_body()["items"]][:2], ["Bob booked a free call", "New request from Ann"])
        self.assertNotRegex(json.dumps(r.json_body()), "Eve|Stu")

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

    def test_archive_restore_delete(self):
        cookie = self.cookie()

        def call(method, body=None, query="", **headers):
            r = admin.inquiries(Request(method, "/" + query, {**JSON_H, **cookie, **headers},
                                        json.dumps(body).encode() if body is not None else b""))
            return r.status, r.json_body()

        def names(query=""):
            return [i["name"] for i in call("GET", query=query)[1]["items"]]

        db.reset_memory()
        post(inquiry.handle, VALID)
        post(inquiry.handle, {**VALID, "name": "Bob"})
        status, body = call("PATCH", {"id": 1, "archived": True, "notes": "kept"})
        self.assertEqual((status, body["item"]["notes"], bool(body["item"]["archived_at"])), (200, "kept", True))
        self.assertEqual((names(), names("?archived=1")), (["Bob"], ["Ada Lovelace"]))
        listing = call("GET")[1]
        self.assertEqual((listing["counts"], listing["archived"]), ({"new": 1}, 1))
        csv = admin.export(Request("GET", "/", {"host": HOST, **cookie})).body.decode()
        self.assertIn("Ada Lovelace", csv)  # the export still holds everything
        self.assertEqual(call("PATCH", {"id": 1, "archived": "no"})[0], 422)
        self.assertEqual(call("PATCH", {"id": 9, "archived": True})[0], 404)
        self.assertIsNone(call("PATCH", {"id": 1, "archived": False})[1]["item"]["archived_at"])
        self.assertEqual(names(), ["Bob", "Ada Lovelace"])

        self.assertEqual(post(admin.inquiries, {"id": 1}, method="DELETE").status, 401)
        self.assertEqual(call("DELETE", {"id": 1}, origin="https://evil.example")[0], 400)
        self.assertEqual(call("DELETE", {})[0], 404)
        self.assertEqual(len(names()), 2)
        self.assertEqual(call("DELETE", {"id": 1})[0], 200)
        self.assertEqual(call("DELETE", {"id": 1})[0], 404)
        self.assertEqual(names(), ["Bob"])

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


class TicketEmailTests(unittest.TestCase):
    """Emails are captured at the HTTP call to Resend, so nothing leaves the machine."""
    ENV = {"RESEND_API_KEY": "re_test", "NOTIFY_FROM": "Zebra Code <no-reply@zebracode.app>",
           "NOTIFY_EMAIL": "team@example.com",
           "TICKET_TEAM": "Muhire Gilbert <one@example.com>, Muheto Hodal <two@example.com>"}

    def setUp(self):
        db.reset_memory()
        self.sent, self.error = [], None

        def urlopen(req, timeout=None):
            if self.error:
                raise self.error
            self.sent.append(json.loads(req.data))
            return mock.MagicMock()
        for p in (mock.patch.dict(os.environ, self.ENV), mock.patch.object(ticket_emails.urllib.request, "urlopen", urlopen)):
            p.start()
            self.addCleanup(p.stop)
        self.cookie = {"cookie": auth.create_session_cookie().split(";")[0]}

    def to(self, address):
        return [m for m in self.sent if m["to"] == [address]]

    def patch(self, **body):
        r = post(admin.inquiries, {"id": 1, **body}, self.cookie, method="PATCH")
        return r.status, r.json_body()

    def test_submitting_sends_everything_automatically(self):
        r = post(inquiry.handle, VALID)
        self.assertEqual(r.json_body()["ticket"], "ZC00000001")
        self.assertEqual(db.list_inquiries()[0]["assigned_to"], "Muhire Gilbert")
        created, assigned = self.to("ada@example.com")  # in this order
        self.assertEqual(created["subject"], "Ticket created #ZC00000001")
        self.assertEqual((created["from"], created["reply_to"]), (self.ENV["NOTIFY_FROM"], "info@zebracode.app"))
        self.assertIn("Dear Ada Lovelace,", created["text"])
        self.assertIn(VALID["message"], created["text"])
        self.assertEqual(assigned["subject"], "Your ticket #ZC00000001 has been assigned")
        self.assertIn("Your ticket #ZC00000001 has now been assigned to Muhire Gilbert.", assigned["text"])
        self.assertNotIn("one@example.com", json.dumps([created, assigned]))  # staff addresses stay private
        (member,) = self.to("one@example.com")
        self.assertEqual(member["subject"], "Ticket #ZC00000001 has been assigned to you")
        self.assertEqual(member["reply_to"], "ada@example.com")
        self.assertIn(VALID["message"], member["text"])
        self.assertEqual(len(self.to("team@example.com")), 1)
        self.assertEqual(len(self.sent), 4)

    def test_team_takes_turns(self):
        for i in range(3):
            post(inquiry.handle, {**VALID, "email": f"c{i}@example.com"})
        self.assertEqual([r["assigned_to"] for r in reversed(db.list_inquiries())],
                         ["Muhire Gilbert", "Muheto Hodal", "Muhire Gilbert"])

    def test_visitor_text_is_escaped(self):
        post(inquiry.handle, {**VALID, "name": "Ada\n<b>L</b>", "message": "Hello <script>\nsecond line"})
        for m in self.sent:
            self.assertNotIn("<script>", m["html"])
            self.assertNotIn("<b>L</b>", m["html"])
            self.assertNotIn("\n", m["subject"])
        self.assertIn("Dear Ada <b>L</b>,", self.to("ada@example.com")[0]["text"])

    def test_reassign_emails_customer_and_new_member_once(self):
        post(inquiry.handle, VALID)
        self.sent.clear()
        status, body = self.patch(assigned_to="Muheto Hodal", status="in_progress")
        self.assertEqual((status, body["item"]["assigned_to"], body["item"]["status"]), (200, "Muheto Hodal", "in_progress"))
        self.assertTrue(body["emails"]["customer"]["sent"] and body["emails"]["member"]["sent"])
        self.assertEqual((len(self.to("ada@example.com")), len(self.to("two@example.com"))), (1, 1))
        self.assertIsNone(self.patch(assigned_to="Muheto Hodal")[1]["emails"])  # unchanged
        self.assertIsNone(self.patch(assigned_to="")[1]["emails"])  # unassigned
        self.assertIsNone(self.patch(notes="x")[1]["emails"])
        self.assertEqual(len(self.sent), 2)

    def test_assign_rejects_unknown_and_skips_spam(self):
        post(inquiry.handle, VALID)
        self.sent.clear()
        self.assertEqual(self.patch(assigned_to="Mallory")[0], 422)
        self.assertEqual(self.patch(assigned_to=["x"])[0], 422)
        self.assertIsNone(self.patch(assigned_to="Muheto Hodal", status="spam")[1]["emails"])
        self.assertEqual(self.sent, [])

    def test_customer_limit_per_address(self):
        for i in range(5):
            self.assertEqual(post(inquiry.handle, VALID, ip=f"3.3.3.{i}").status, 201)
        self.assertEqual(len(self.to("ada@example.com")), 3 * 2)
        self.assertEqual(len(self.to("team@example.com")), 5)  # the team still hears about every ticket

    def test_email_failure_never_blocks(self):
        self.error = OSError("down")
        self.assertEqual(post(inquiry.handle, VALID).status, 201)
        status, body = self.patch(assigned_to="Muheto Hodal")
        self.assertEqual((status, body["item"]["assigned_to"]), (200, "Muheto Hodal"))
        self.assertFalse(body["emails"]["customer"]["sent"])

    def test_assign_failure_still_saves(self):
        with mock.patch.object(db, "assign_inquiry", side_effect=RuntimeError("db")):
            self.assertEqual(post(inquiry.handle, VALID).status, 201)
        self.assertEqual([m["subject"] for m in self.to("ada@example.com")], ["Ticket created #ZC00000001"])

    def test_unverified_sender_only_alerts_team(self):
        os.environ["NOTIFY_FROM"] = ""
        post(inquiry.handle, VALID)
        self.assertEqual([m["to"] for m in self.sent], [["team@example.com"]])

    def test_without_team_addresses_nobody_is_promised(self):
        from zebracode.site import SITE
        os.environ["TICKET_TEAM"] = ""
        self.assertEqual(list(tickets.team()), [m["name"] for m in SITE["team"]])
        post(inquiry.handle, VALID)
        self.assertEqual(db.list_inquiries()[0]["assigned_to"], "")
        self.assertEqual(len(self.to("ada@example.com")), 1)
        self.assertIn("TICKET_TEAM", self.patch(assigned_to="Muheto Hodal")[1]["emails"]["member"]["reason"])

    def test_search_by_ticket_and_export(self):
        post(inquiry.handle, VALID)
        post(inquiry.handle, {**VALID, "name": "Bob"})
        for q in ("%23ZC00000002", "zc2"):
            r = admin.inquiries(Request("GET", "/?q=" + q, {"host": HOST, **self.cookie})).json_body()
            self.assertEqual([i["name"] for i in r["items"]], ["Bob"])
        self.assertEqual(r["team"], ["Muhire Gilbert", "Muheto Hodal"])
        csv = admin.export(Request("GET", "/", {"host": HOST, **self.cookie})).body.decode()
        self.assertIn('"ZC00000002"', csv)


class CallTests(unittest.TestCase):
    """Booking a free call. The clock is fixed: Wednesday 30 December 2026, 15:22 in Kigali."""
    NOW = datetime(2026, 12, 30, 13, 22, tzinfo=timezone.utc)

    def setUp(self):
        db.reset_memory()
        real, now = calls.open_times, self.NOW
        p = mock.patch.object(calls, "open_times", lambda at=None: real(at or now))
        p.start()
        self.addCleanup(p.stop)

    def book(self, call_at="2027-01-05T09:00", ip="1.1.1.1", **extra):
        return post(inquiry.handle, {"source": "call", "name": "Ada", "email": "ada@example.com",
                                     "phone": "+250 780 000 000", "call_at": call_at, **extra}, ip=ip)

    def days(self):
        return calls.handle(Request("GET", "/", {"host": HOST})).json_body()["days"]

    def test_times_on_offer(self):
        days = self.days()
        self.assertEqual(list(days)[:3], ["2026-12-31", "2027-01-05", "2027-01-06"])  # New Year, weekend, day in lieu
        self.assertEqual((days["2027-01-05"][0], days["2027-01-05"][-1], len(days["2027-01-05"])), ("09:00", "16:30", 16))
        early = calls.open_times(datetime(2026, 12, 30, 7, 10, tzinfo=timezone.utc))
        self.assertEqual(calls.spoken(early[0]), "Wednesday 30 December 2026 at 12:30 (Kigali time)")  # three hours' notice
        self.assertEqual(calls.handle(Request("POST", "/", {"host": HOST})).status, 405)

    def test_booking_takes_the_time(self):
        self.assertEqual(self.book().status, 201)
        row = db.list_inquiries()[0]
        self.assertEqual((row["source"], row["call_at"].isoformat()), ("call", "2027-01-05T07:00:00+00:00"))
        self.assertNotIn("09:00", self.days()["2027-01-05"])
        again = self.book(ip="2.2.2.2")
        self.assertEqual((again.status, again.json_body()["errors"]), (422, {"call_at": messages.TIME_TAKEN}))

    def test_lost_call_frees_the_time(self):
        self.book()
        db.update_inquiry(1, status="lost")
        self.assertIn("09:00", self.days()["2027-01-05"])
        self.assertEqual(self.book().status, 201)
        cookie = {"cookie": auth.create_session_cookie().split(";")[0]}
        r = post(admin.inquiries, {"id": 1, "status": "new"}, cookie, method="PATCH")
        self.assertEqual(r.status, 409)
        self.assertEqual(db.list_inquiries(status="lost")[0]["id"], 1)

    def test_rejects_other_times_and_missing_details(self):
        for bad in ("2027-01-02T09:00", "2027-01-05T09:10", "2027-01-05T17:00", "2026-12-30T16:00", "2027-06-01T09:00", "soon"):
            self.assertEqual(self.book(bad).json_body()["errors"], {"call_at": messages.TIME_TAKEN}, bad)
        self.assertEqual(self.book("", phone="12").json_body()["errors"],
                         {"call_at": messages.TIME_REQUIRED, "phone": messages.PHONE_REQUIRED})
        self.assertEqual(db.list_inquiries(), [])

    def test_emails_and_alert_say_when(self):
        sent = []

        def urlopen(req, timeout=None):
            sent.append((req.full_url, json.loads(req.data)))
            return mock.MagicMock()
        env = {"RESEND_API_KEY": "k", "NOTIFY_FROM": "Z <no-reply@example.com>", "TICKET_TEAM": "Muhire Gilbert <one@example.com>",
               "TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "-1"}
        with mock.patch.dict(os.environ, env), mock.patch.object(ticket_emails.urllib.request, "urlopen", urlopen):
            self.assertEqual(self.book().status, 201)
        when = "Tuesday 5 January 2027 at 09:00 (Kigali time)"
        customer = [m for u, m in sent if m.get("to") == ["ada@example.com"]]
        self.assertEqual(customer[0]["subject"], "Your free call is booked #ZC00000001")
        self.assertIn(when, customer[0]["text"])
        self.assertIn(when, next(m for u, m in sent if m.get("to") == ["one@example.com"])["text"])
        telegram = next(m for u, m in sent if "telegram" in u)["text"]
        self.assertIn("Free call booked", telegram)
        self.assertIn(when, telegram)


class TelegramTests(unittest.TestCase):
    """Telegram is captured at the HTTP call, so nothing leaves the machine."""

    def setUp(self):
        db.reset_memory()
        self.calls, self.errors = [], []

        def urlopen(req, timeout=None):
            self.calls.append((req.full_url, json.loads(req.data)))
            if self.errors:
                raise self.errors.pop(0)
            return mock.MagicMock()
        env = {"TELEGRAM_BOT_TOKEN": "123:secret", "TELEGRAM_CHAT_ID": "-100", "TICKET_TEAM": "Muhire Gilbert <one@example.com>"}
        for p in (mock.patch.dict(os.environ, env), mock.patch.object(ticket_emails.urllib.request, "urlopen", urlopen)):
            p.start()
            self.addCleanup(p.stop)

    def http_error(self, code, body):
        import io
        return ticket_emails.urllib.error.HTTPError("https://x/bot123:secret/", code, "bad", {}, io.BytesIO(json.dumps(body).encode()))

    def test_new_ticket_alert_without_email(self):
        post(inquiry.handle, {**VALID, "name": "Ada\nL", "service": "Website Development"})
        ((url, m),) = self.calls
        self.assertEqual(url, "https://api.telegram.org/bot123:secret/sendMessage")
        self.assertEqual(m["chat_id"], "-100")
        for part in ("New ticket #ZC00000001", "Assigned to: Muhire Gilbert", "Customer: Ada L", "Service: Website Development"):
            self.assertIn(part, m["text"])
        self.assertNotIn("ada@example.com", m["text"])  # contact details and the message stay out of Telegram
        self.assertNotIn(VALID["message"], m["text"])

    def test_sent_alongside_emails_and_on_reassign(self):
        os.environ.update(RESEND_API_KEY="k", NOTIFY_FROM="Zebra Code <no-reply@zebracode.app>", NOTIFY_EMAIL="team@example.com",
                          TICKET_TEAM="A B <a@example.com>, C D <c@example.com>")
        post(inquiry.handle, VALID)
        tg = [m for u, m in self.calls if "telegram" in u]
        self.assertEqual((len(tg), len(self.calls)), (1, 5))
        self.calls.clear()
        cookie = {"cookie": auth.create_session_cookie().split(";")[0]}
        r = post(admin.inquiries, {"id": 1, "assigned_to": "C D"}, cookie, method="PATCH").json_body()
        self.assertTrue(r["emails"]["customer"]["sent"] and r["emails"]["member"]["sent"])
        self.assertIn("Ticket reassigned #ZC00000001\nAssigned to: C D", [m["text"] for u, m in self.calls if "telegram" in u][0])

    def test_off_when_not_set(self):
        os.environ["TELEGRAM_CHAT_ID"] = ""
        self.assertEqual(post(inquiry.handle, VALID).status, 201)
        self.assertEqual(self.calls, [])

    def test_failure_never_blocks_or_logs_the_token(self):
        for error in (OSError("bot123:secret"), self.http_error(401, {"ok": False})):
            self.errors = [error]
            with mock.patch("builtins.print") as out:
                self.assertEqual(post(inquiry.handle, VALID).status, 201)
            self.assertTrue(out.called)
            self.assertNotIn("secret", str(out.call_args_list))

    def test_follows_group_to_its_new_id(self):
        self.errors = [self.http_error(400, {"ok": False, "parameters": {"migrate_to_chat_id": -200}})]
        post(inquiry.handle, VALID)
        self.assertEqual([m["chat_id"] for _, m in self.calls], ["-100", -200])


class CarePlanTests(unittest.TestCase):
    PLAN = {"name": "Standard", "summary": "For shops", "price": 25000, "popular": True, "visible": True, "items": ["Hosting", " ", "Backups"]}

    def setUp(self):
        care_plans.reset_memory()
        r = post(admin.login, {"email": "admin@example.com", "password": "correct horse battery"})
        self.cookie = {"cookie": r.get("set-cookie").split(";")[0]}

    def get(self, query="", cookie=None):
        return care_plans.handle(Request("GET", "/api/plans" + query, {"host": HOST, **(cookie or {})}))

    def put(self, *plans, **extra):
        return post(care_plans.handle, {"currency": "RWF", "plans": list(plans), **extra}, self.cookie, method="PUT")

    def test_drafts_are_never_public(self):
        self.assertEqual(self.get().json_body()["plans"], [])
        body = self.get("?all=1", self.cookie).json_body()
        self.assertFalse(body["saved"])
        self.assertEqual(len(body["plans"]), 3)
        self.assertTrue(all(p["price"] is None and not p["visible"] for p in body["plans"]))
        care_plans.validate(body)  # the drafts can be saved as they are

    def test_save_and_publish(self):
        r = self.put(self.PLAN, {**self.PLAN, "name": "Hidden", "visible": False, "price": None})
        self.assertEqual(r.status, 200)
        body = self.get().json_body()
        self.assertEqual(body, {"ok": True, "currency": "RWF", "plans": [
            {"name": "Standard", "summary": "For shops", "price": 25000, "popular": True, "items": ["Hosting", "Backups"]}]})
        self.assertEqual([p["name"] for p in self.get("?all=1", self.cookie).json_body()["plans"]], ["Standard", "Hidden"])
        self.assertEqual(self.put().status, 200)  # removing every plan does not bring the drafts back
        self.assertEqual(self.get("?all=1", self.cookie).json_body()["plans"], [])

    def test_admin_only(self):
        self.assertEqual(self.get("?all=1").status, 401)
        self.assertEqual(post(care_plans.handle, {"currency": "RWF", "plans": []}, method="PUT").status, 401)
        self.assertEqual(post(care_plans.handle, {"currency": "RWF", "plans": []}, {**self.cookie, "origin": "https://evil.example"}, method="PUT").status, 400)
        self.assertEqual(post(care_plans.handle, {}, self.cookie).status, 405)

    def test_rejects_bad_plans_and_keeps_the_old_ones(self):
        self.put(self.PLAN)
        bad = [{"name": ""}, {"name": "x" * 31}, {"price": 0}, {"price": -5}, {"price": 9.5}, {"price": "25000"}, {"price": True}, {"items": []}, {"items": ["y" * 121]}]
        for change in bad:
            self.assertEqual(self.put({**self.PLAN, **change}).status, 422, change)
        self.assertEqual(self.put(self.PLAN, {**self.PLAN, "name": "standard"}).status, 422)
        self.assertEqual(self.put(*[{**self.PLAN, "name": str(i)} for i in range(5)]).status, 422)
        self.assertEqual(self.put(self.PLAN, currency="EUR").status, 422)
        self.assertEqual(self.get().json_body()["plans"][0]["price"], 25000)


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
        self.assertEqual(len(files), 12)  # the most a Vercel Hobby deployment may have
        for f in files:  # Vercel's entrypoint detection needs this exact shape
            self.assertRegex(open(f).read(), r"(?m)^class handler\(BaseHTTPRequestHandler\):")


if __name__ == "__main__":
    unittest.main()

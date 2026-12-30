"""Dashboard reports: months, income and which page gets the credit."""
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

os.environ["INQUIRY_STORE"] = "memory"
os.environ.setdefault("SESSION_SECRET", "test-secret-test-secret-test-secret")

from api._lib import academy_store as store, auth, db, inquiry, reports  # noqa: E402
from api._lib.core import Request  # noqa: E402

HOST = "zebracode.app"
NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)


class ReportTests(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ, {"INQUIRY_STORE": "memory", "SESSION_SECRET": "test-secret-test-secret-test-secret"})
        p.start()
        self.addCleanup(p.stop)
        for reset in (db.reset_memory, store.reset_memory):
            reset()
            self.addCleanup(reset)

    def ticket(self, at=NOW, status="new", page="/contact/", came_from=""):
        row = db.insert_inquiry({"source": "contact", "name": "A", "email": "a@b.co", "page": page, "came_from": came_from, "ip_hash": "h"})
        next(r for r in db._memory if r["id"] == row["id"]).update(created_at=at, status=status)
        return row["id"]

    def student(self, at=NOW, status="unpaid", paid_at=None, amount=50000, test=False, ticket="new"):
        tid = self.ticket(at, ticket, "/academy/courses/ai/")
        store.add_registration({"tx_ref": f"ZCA-{tid}", "inquiry_id": tid, "course_slug": "ai", "course_name": "AI", "name": "A",
                                "email": "a@b.co", "phone": "", "amount": amount, "status": status, "test": test, "lang": "en"})
        store._regs[0].update(created_at=at, paid_at=paid_at)

    def report(self):
        out = reports.monthly(NOW)
        return {m["month"]: m for m in out["months"]}, {(p["month"], p["page"]): p for p in out["pages"]}

    def test_months(self):
        self.ticket()
        self.ticket(status="won")
        self.ticket(status="spam")
        self.ticket(datetime(2026, 11, 30, 22, 30, tzinfo=timezone.utc))  # already 1 December in Kigali
        self.ticket(datetime(2025, 12, 31, 21, 0, tzinfo=timezone.utc))  # before the 12 months
        self.ticket(datetime(2025, 12, 31, 22, 0, tzinfo=timezone.utc))  # the first hour of January
        months, _ = self.report()
        self.assertEqual((len(months), min(months), max(months)), (12, "2026-01", "2026-12"))
        self.assertEqual((months["2026-12"]["requests"], months["2026-12"]["won"], months["2026-01"]["requests"]), (3, 1, 1))

    def test_income_is_what_was_paid_in_that_month(self):
        nov = NOW - timedelta(days=40)
        self.student(nov, "paid", NOW)
        self.student(status="paid", paid_at=NOW, amount=None)
        self.student(status="refunded", paid_at=NOW)
        self.student(status="reported")
        self.student(status="cancelled")
        self.student(status="paid", paid_at=NOW, test=True)
        self.student(ticket="spam")
        self.student(nov - timedelta(days=400), "paid", NOW)  # enrolled long ago, paid now
        months, pages = self.report()
        dec = months["2026-12"]
        self.assertEqual((dec["enrolments"], dec["paid"], dec["income"], dec["requests"]), (3, 3, 100000, 0))
        self.assertEqual((months["2026-11"]["enrolments"], months["2026-11"]["income"]), (1, 0))
        self.assertEqual(pages["2026-12", "/academy/courses/ai/"]["income"], 100000)

    def test_credited_page(self):
        for page, before, want in (
                ("/contact/", "/services/web/", "/services/web/"), ("/contact/", "/fr/services/web", "/services/web/"),
                ("/contact/", "", "/contact/"), ("/book-a-call/", "/rw/", "/"), ("/start-a-project/", "/fr", "/"),
                ("/services/web/", "/", "/services/web/"), ("/contact/", "/admin/", "/contact/"),
                ("/contact/", "//evil.example", "/contact/"), ("javascript:alert(1)", "", ""), (None, None, "")):
            self.assertEqual(reports.credited_page({"page": page, "came_from": before}), want, (page, before))

    def post(self, came_from):
        body = {"source": "contact", "name": "A", "email": "a@b.co", "message": "Hello, a website please", "page": "/contact/", "came_from": came_from}
        r = inquiry.handle(Request("POST", "/api/inquiries", {"host": HOST, "origin": "https://" + HOST, "content-type": "application/json"},
                                   json.dumps(body).encode()))
        self.assertEqual(r.status, 201)
        return db._memory[0]["came_from"]

    def test_form_keeps_only_a_plain_path_of_ours(self):
        self.assertEqual([self.post(v) for v in ("/pricing/", "https://x.co/", "/a?email=a@b.co", None)], ["/pricing/", "", "", ""])

    def test_endpoint(self):
        get = lambda q, **h: reports.handle(Request("GET", "/api/admin/export" + q, {"host": HOST, **h}))  # noqa: E731
        cookie = {"cookie": auth.create_session_cookie().split(";")[0]}
        self.assertEqual(get("?view=reports").status, 401)
        self.assertEqual(get("").status, 401)
        self.assertEqual(len(get("?view=reports", **cookie).json_body()["months"]), 12)
        self.assertIn("text/csv", dict(get("", **cookie).headers)["Content-Type"])


if __name__ == "__main__":
    unittest.main()

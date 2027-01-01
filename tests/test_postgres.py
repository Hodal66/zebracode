"""Integration test against a real Postgres. Skipped unless TEST_DATABASE_URL is set."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

URL = os.environ.get("TEST_DATABASE_URL")


@unittest.skipUnless(URL, "set TEST_DATABASE_URL to run the Postgres integration test")
class PostgresTests(unittest.TestCase):
    def setUp(self):
        os.environ.pop("INQUIRY_STORE", None)
        os.environ["DATABASE_URL"] = URL
        os.environ["SESSION_SECRET"] = "test-secret-test-secret-test-secret"
        from api._lib import db
        self.db = db
        db._ready = False
        db.init()
        db._query("TRUNCATE inquiries RESTART IDENTITY", fetch="none")

    def test_roundtrip(self):
        db = self.db
        base = dict(source="contact", name="Ada", email="a@b.co", phone="", company="", country="", service="",
                    message="hello world 123", project_type="", complexity="", timeline="", estimate_low=None,
                    estimate_high=None, ip_hash="h1", user_agent="ua", budget="", page="/")
        row = db.insert_inquiry(base)
        self.assertEqual(row["id"], 1)
        self.assertEqual(row["status"], "new")
        self.assertEqual(db.recent_count_by_ip("h1", 10), 1)
        self.assertEqual(db.recent_count_by_ip("other", 10), 0)
        db.insert_inquiry({**base, "name": "100%_sure", "email": "c@d.co"})
        self.assertEqual(len(db.list_inquiries(q="100%_")), 1)  # LIKE wildcards are escaped
        self.assertEqual(len(db.list_inquiries(q="ada")), 1)
        self.assertEqual(db.status_counts(), {"new": 2})
        upd = db.update_inquiry(1, status="won", notes="n")
        self.assertEqual((upd["status"], upd["notes"]), ("won", "n"))
        self.assertIsNone(db.update_inquiry(99, status="won"))
        self.assertEqual(len(db.list_inquiries(status="won")), 1)
        self.assertEqual(db.recent_count_by_address("a@b.co"), 1)
        self.assertEqual([r["id"] for r in db.list_inquiries(q="#ZC00000002")], [2])
        self.assertEqual(db.assign_inquiry(1, "Ada B")["assigned_to"], "Ada B")
        self.assertIsNone(db.assign_inquiry(1, "Ada B"))  # unchanged
        first = db.archive_inquiry(1, True)["archived_at"]
        self.assertEqual(db.archive_inquiry(1, True)["archived_at"], first)  # archiving twice keeps the date
        self.assertIsNone(db.archive_inquiry(99, True))
        self.assertEqual([[r["id"] for r in db.list_inquiries(archived=a)] for a in (False, True, None)], [[2], [1], [2, 1]])
        self.assertEqual((db.status_counts(), db.archived_count()), ({"new": 1}, 1))
        self.assertIsNone(db.archive_inquiry(1, False)["archived_at"])
        self.assertTrue(db.delete_inquiry(1))
        self.assertFalse(db.delete_inquiry(1))
        self.assertEqual([r["id"] for r in db.list_inquiries(archived=None)], [2])
        self.assertTrue(db.ping().startswith("PostgreSQL"))

    def test_reports(self):
        from api._lib import academy_store as store, reports
        store._ready = False
        store.init()
        self.db._query("TRUNCATE academy_registrations RESTART IDENTITY", fetch="none")
        ticket = dict(source="contact", name="A", email="a@b.co", phone="", company="", country="", service="", message="m",
                      project_type="", complexity="", timeline="", ip_hash="h", user_agent="", page="/contact/")
        self.db.insert_inquiry({**ticket, "came_from": "/pricing/"})
        tid = self.db.insert_inquiry(ticket)["id"]
        reg = store.add_registration({"tx_ref": "ZCA-r", "inquiry_id": tid, "course_slug": "ai", "course_name": "AI", "name": "A",
                                      "email": "a@b.co", "phone": "", "amount": 5000, "status": "unpaid", "test": False, "lang": "en"})
        store.set_status(reg["id"], "paid")
        out = reports.monthly()
        last = out["months"][-1]
        self.assertEqual([last[k] for k in reports.COUNTS], [1, 0, 1, 1, 5000])
        self.assertEqual([p["page"] for p in out["pages"]], ["/academy/courses/ai/", "/pricing/"])

    def test_whether_the_phone_code_is_on(self):
        """The academy makes these two tables in the same database (app/db.py there)."""
        from api._lib import second
        run = lambda sql: self.db._query(sql, fetch="none")  # noqa: E731
        run("DROP TABLE IF EXISTS portal_seconds, portal_settings")
        self.assertFalse(second.on())  # the academy was never opened
        self.addCleanup(run, "DROP TABLE IF EXISTS portal_seconds, portal_settings")
        run("CREATE TABLE portal_seconds (who TEXT PRIMARY KEY)")
        run("CREATE TABLE portal_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        run("INSERT INTO portal_seconds VALUES ('iris@example.com')")
        run("INSERT INTO portal_settings VALUES ('second_must', '0')")
        self.assertFalse(second.on())  # somebody else on the team has it
        run("UPDATE portal_settings SET value = '1'")
        self.assertTrue(second.on())
        run("DELETE FROM portal_settings")
        run("INSERT INTO portal_seconds VALUES ('')")
        self.assertTrue(second.on())

    def test_subscribers(self):
        from api._lib import subscribers as subs
        subs._ready = False
        subs.init()
        self.db._query("TRUNCATE subscribers RESTART IDENTITY", fetch="none")
        rows = [subs.request("a@b.co", "fr", "/fr/", "h1") for _ in range(4)]
        self.assertEqual([r and r["sends"] for r in rows], [1, 2, 3, None])  # at most 3 emails a day
        token = rows[0]["token"]
        self.assertEqual({r["token"] for r in rows[:3]}, {token})  # earlier links keep working
        self.assertEqual((subs.recent_count_by_ip("h1"), subs.sends_today()), (1, 3))
        subs.send_failed(1)
        self.assertEqual(subs.sends_today(), 2)
        first = subs.confirm(token)
        self.assertEqual((first["status"], subs.confirm(token)["confirmed_at"]), ("confirmed", first["confirmed_at"]))
        self.assertIsNone(subs.request("a@b.co", "en", "/", "h2"))
        left = subs.unsubscribe(token)
        self.assertEqual((left["status"], subs.unsubscribe(token)["unsubscribed_at"]), ("unsubscribed", left["unsubscribed_at"]))
        self.assertIsNone(subs.confirm(token))
        self.assertIsNone(subs.unsubscribe("nope"))
        self.assertEqual(subs.request("a@b.co", "en", "/", "h2")["status"], "pending")  # may come back
        self.assertIsNone(subs.confirm(token)["unsubscribed_at"])
        subs.request("old@b.co", "en", "/", "h3")
        self.assertTrue(all(r["status"] == "confirmed" for r in subs.newest()))
        self.db._query("UPDATE subscribers SET requested_at = now() - interval '31 days'", fetch="none")
        self.assertEqual([r["email"] for r in subs.everyone()], ["a@b.co"])  # only the unconfirmed one is purged
        self.assertTrue(subs.delete(1))
        self.assertFalse(subs.delete(1))

    def test_newsletter_sending(self):
        from api._lib import newsletter_store as store, subscribers as subs
        subs._ready = store._ready = False
        store.init()
        self.db._query("TRUNCATE subscribers, newsletters RESTART IDENTITY CASCADE", fetch="none")
        people = [subs.confirm(subs.request(f"p{i}@b.co", "fr" if i == 0 else "en", "/", "h")["token"]) for i in range(5)]
        subs.request("pending@b.co", "en", "/", "h")
        one = store.save(0, "One", "Hi", "")
        self.assertEqual(store.save(one["id"], "One!", "Hi", "")["subject"], "One!")
        french = store.save(0, "Deux", "Salut", "fr")
        self.assertEqual((store.waiting(one["id"]), store.waiting(french["id"])), (5, 1))
        self.assertEqual(store.move(one["id"], ["draft"], "sending")["status"], "sending")
        self.assertIsNone(store.move(one["id"], ["draft"], "sending"))
        with self.assertRaises(Exception):  # one at a time
            store.move(french["id"], ["draft"], "sending")
        self.assertIsNone(store.save(one["id"], "x", "x", ""))
        self.assertFalse(store.delete_draft(one["id"]))
        self.assertTrue(store.take(one["id"]))
        self.assertFalse(store.take(one["id"]))
        late = subs.confirm(subs.request("late@b.co", "en", "/", "h")["token"])
        first = store.next_people(one["id"], 2)
        self.assertEqual([p["id"] for p in first], [1, 2])
        self.assertEqual([p["id"] for p in store.next_people(one["id"], 2)], [1, 2])  # an unfinished part comes first
        store.mark(one["id"], [1], "sent")
        subs.unsubscribe(people[1]["token"])
        self.assertEqual([p["id"] for p in store.next_people(one["id"], 9)], [3, 4, 5])
        store.mark(one["id"], [3, 4], "sent")
        store.mark(one["id"], [3], "sent")  # counted once
        store.mark(one["id"], [5], "failed")
        self.assertEqual(store.next_people(one["id"], 9), [])
        self.assertNotIn(late["id"], [r["subscriber_id"] for r in self.db._query("SELECT subscriber_id FROM newsletter_sends")])
        store.hold(one["id"])
        store.release(one["id"], "why")
        row = store.current()
        self.assertEqual((row["sent"], row["failed"], row["problem"], store.on_hold(row), store.sent_today()), (3, 1, "why", True, 3))
        self.assertIsNotNone(store.move(one["id"], ["sending"], "sent")["finished_at"])
        self.assertIsNone(store.current())
        self.assertEqual([r["id"] for r in store.everything()], [french["id"], one["id"]])
        self.db._query("UPDATE newsletters SET finished_at = now() - interval '4 days'", fetch="none")
        store.everything()
        self.assertEqual(self.db._query("SELECT * FROM newsletter_sends"), [])
        self.assertTrue(store.delete_draft(french["id"]))

    def test_integrations(self):
        from api._lib import integrations
        integrations._ready = False
        integrations.save("x", {"key": "one"})
        integrations.save("x", {"key": "two"})
        self.assertEqual(integrations.load("x"), ({"key": "two"}, True))
        integrations.remove("x")
        self.assertEqual(integrations.load("x"), (None, False))

    def test_reminders(self):
        from datetime import datetime, timedelta, timezone
        from api._lib import academy_store, reminders
        reminders._ready = academy_store._ready = False
        self.db._query("DROP TABLE IF EXISTS reminders", fetch="none")
        now = datetime.now(timezone.utc).replace(microsecond=0)
        self.assertIsNone(reminders._checked())
        self.assertTrue(reminders._claim("a", "calls", now))
        self.assertFalse(reminders._claim("a", "calls", now))
        for _ in range(reminders.MAX_TRIES - 1):
            reminders._finish("a", "failed")
            self.assertTrue(reminders._claim("a", "calls", now))
        reminders._finish("a", "failed")
        self.assertFalse(reminders._claim("a", "calls", now))
        reminders._finish("a", "failed", refund=True)
        self.assertTrue(reminders._claim("a", "calls", now))
        reminders._finish("a", "sent")
        day = now - timedelta(days=1)
        self.assertEqual([reminders._sent_since(day, k) for k in (None, "calls", "courses")], [1, 1, 0])
        self.assertEqual((reminders._checked(now), reminders._checked()), (now, now))
        reminders._checked(now + timedelta(days=200))  # old records are forgotten
        self.assertEqual(reminders._sent_since(day), 0)
        academy_store.init()
        self.db._query("TRUNCATE academy_registrations RESTART IDENTITY", fetch="none")
        for i, slug in enumerate(("one", "two", "one")):
            academy_store.add_registration({"tx_ref": f"R-{i}", "inquiry_id": 1, "course_slug": slug, "course_name": "x", "name": "Ada", "email": "a@b.co",
                                            "phone": "", "amount": None, "status": "unpaid", "test": False, "lang": "en"})
        self.assertEqual([r["id"] for r in academy_store.registrations_for(["one"])], [1, 3])

    def test_one_call_per_time(self):
        from datetime import datetime, timedelta, timezone
        db = self.db
        at = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=2)
        call = {**{c: "" for c in db.COLS}, "source": "call", "name": "Ada", "email": "a@b.co", "estimate_low": None, "estimate_high": None, "call_at": at}
        db.insert_inquiry(call)
        self.assertEqual(db.booked_calls(), {at})
        db.set_call(1, at, "uid1")
        self.assertEqual([r["cal_uid"] for r in db.calls_between(at, at + timedelta(minutes=1))], ["uid1"])
        self.assertEqual(db.calls_between(at - timedelta(days=1), at), [])
        self.assertEqual((db.get_inquiry(1)["cal_uid"], db.get_inquiry(99)), ("uid1", None))
        with self.assertRaises(db.TimeTaken):
            db.insert_inquiry(call)
        db.update_inquiry(1, status="lost")
        self.assertEqual(db.booked_calls(), set())
        db.insert_inquiry(call)
        with self.assertRaises(db.TimeTaken):
            db.update_inquiry(1, status="new")

    def test_care_plans(self):
        from api._lib import care_plans
        care_plans._ready = False
        self.db._query("DROP TABLE IF EXISTS care_plans", fetch="none")
        self.assertEqual(care_plans.load(), (care_plans.DEFAULTS, False))
        for name in ("Écoles", "Second"):  # insert, then update
            doc = {"currency": "USD", "plans": [{"name": name, "price": 20}]}
            care_plans.save(doc)
            self.assertEqual(care_plans.load(), (doc, True))

    def test_full_endpoint(self):
        from api._lib import inquiry
        from api._lib.core import Request
        import json
        r = inquiry.handle(Request("POST", "/", {"content-type": "application/json", "host": "x"},
                                   json.dumps({"name": "Z", "email": "z@z.co", "message": "long enough message"}).encode()))
        self.assertEqual(r.status, 201)
        self.assertEqual(r.json_body()["id"], 1)

    def test_academy_and_payments(self):
        from api._lib import academy_store as store
        from api._lib import payments
        store._ready = payments._ready = False
        store.init()
        payments.init()
        self.db._query("TRUNCATE academy_courses, academy_registrations, payment_gateway, payment_methods RESTART IDENTITY", fetch="none")
        course = {"slug": "apps", "name": "Apps", "level": "", "short": "s", "intro": "i", "learn": ["a", "é"], "audience": [],
                  "requirements": [], "price": 90000, "start_date": "2027-02-01", "duration": "", "schedule": "", "format": "",
                  "status": "open", "needs_assignments": True}
        self.assertTrue(store.save_course(course, new=True))
        self.assertFalse(store.save_course(course, new=True))
        self.assertTrue(store.save_course({**course, "price": None}))
        self.assertEqual(store.courses(), {"apps": {**course, "price": None}})
        reg = store.add_registration({"tx_ref": "ZCA-1", "inquiry_id": 1, "course_slug": "apps", "course_name": "Apps", "name": "Ada",
                                      "email": "a@b.co", "phone": "", "amount": 90000, "status": "pending", "test": False, "lang": "en"})
        self.assertIsNone(store.set_status(reg["id"], "paid", only_from=("review",)))
        self.assertEqual(store.to_confirm(), [])
        store.set_status(reg["id"], "reported")
        self.assertIsNotNone(store.to_confirm()[0]["reported_at"])
        store.set_status(reg["id"], "pending")
        paid = store.set_status(reg["id"], "paid", "card", "7", only_from=("pending",))
        self.assertEqual((paid["status"], paid["method"], paid["flw_id"], bool(paid["paid_at"])), ("paid", "card", "7", True))
        self.assertIsNone(store.set_status(reg["id"], "paid"))
        self.assertEqual(store.set_status(reg["id"], "refunded")["method"], "card")
        self.assertEqual(store.registration(tx_ref="ZCA-1")["id"], store.registrations()[0]["id"])
        self.assertIsNone(store.registration(reg_id=99))
        method = {"kind": "bank", "name": "Bank", "account_name": "Z", "account_number": "1", "instructions": "", "visible": False}
        self.assertEqual(payments._save_method(method)["id"], 1)
        self.assertEqual((len(payments.methods()), payments.methods(visible_only=True)), (1, []))
        self.assertTrue(payments._save_method({**method, "visible": True}, 1)["visible"])
        self.assertIsNone(payments._save_method(method, 9))
        self.assertTrue(payments._delete_method(1))
        self.assertIsNone(payments.gateway())
        payments._save_gateway("FLWSECK_TEST-one", "hash-one")
        payments._switch(False, True)
        payments._save_gateway("FLWSECK-two", "hash-two")  # a new key keeps the switches
        self.assertEqual(payments.gateway(), {"key": "FLWSECK-two", "hash": "hash-two", "test": False, "card": False, "momo": True})
        payments._disconnect()
        self.assertIsNone(payments.gateway())

    def test_visits(self):
        from datetime import datetime, timedelta, timezone
        from unittest import mock
        from api._lib import visits
        from tests.test_visits import ask  # importing it turns the memory store on
        os.environ.pop("INQUIRY_STORE", None)
        now = datetime.now(timezone.utc)
        visits._ready = False
        visits.init()
        self.db._query("TRUNCATE site_visits", fetch="none")
        self.db._query("DROP TABLE IF EXISTS portal_visits", fetch="none")

        def add(path, at=now, **kw):
            req = ask(path, **kw)
            return visits.record(req, req.json(), at)
        self.assertTrue(add("/"))
        self.assertTrue(add("/services/"))
        self.assertTrue(add("/", now - timedelta(days=91)))
        with mock.patch.object(visits, "MAX_VISITOR", 2):
            self.assertFalse(add("/"))
            self.assertTrue(add("/", ip="5.5.5.5"))
        with mock.patch.object(visits, "MAX_DAY", 3):
            self.assertFalse(add("/", ip="6.6.6.6"))
        out = visits.report(7)
        self.assertEqual((out["academy_counts"], out["totals"]["visitors"], out["totals"]["views"]), (False, 2, 3))
        self.assertEqual(visits.report(7, "academy")["totals"]["visitors"], 0)
        # as the academy makes it: app/db.py there
        self.db._query("""CREATE TABLE portal_visits (id BIGSERIAL PRIMARY KEY, at TIMESTAMPTZ NOT NULL DEFAULT now(), visitor TEXT NOT NULL, student BOOLEAN NOT NULL,
            path TEXT NOT NULL, source TEXT NOT NULL, country TEXT NOT NULL, city TEXT NOT NULL, device TEXT NOT NULL, browser TEXT NOT NULL)""", fetch="none")
        self.db._query("INSERT INTO portal_visits (visitor, student, path, source, country, city, device, browser) VALUES ('a', true, '/courses/…', '', 'RW', '', 'phone', 'Chrome')", fetch="none")
        out = visits.report(7)
        self.assertEqual((out["academy_counts"], out["totals"]["visitors"], out["recent"][0]["student"]), (True, 3, True))
        self.assertEqual(visits.report(7, "website")["totals"]["visitors"], 2)
        visits.clean_up()
        self.assertEqual(self.db._query("SELECT count(*)::int AS n FROM site_visits", fetch="one")["n"], 3)


if __name__ == "__main__":
    unittest.main()

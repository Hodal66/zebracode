"""Automatic reminders. In-memory store; emails are caught before they leave, no network."""
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from tests.test_api import HOST  # also sets the test environment
from api._lib import academy_store, admin, auth, calls, db, integrations, reminders
from api._lib.core import Request

try:
    import cryptography  # noqa: F401
    HAS_CRYPTO = True
except ImportError:  # Vercel runs the tests before it installs requirements.txt
    HAS_CRYPTO = False

ENV = {"RESEND_API_KEY": "re_test", "NOTIFY_FROM": "Zebra Code <no-reply@example.com>", "NOTIFY_EMAIL": "office@example.com",
       "TICKET_TEAM": "Ann One <ann@example.com>, Bob Two <bob@example.com>", "VERCEL_ENV": "production"}


def kigali(day, hour, minute=0):
    """A time in March 2027, when the 1st is a Monday."""
    return datetime(2027, 3, day, hour, minute, tzinfo=calls.KIGALI).astimezone(timezone.utc)


class ReminderTests(unittest.TestCase):
    def setUp(self):
        for reset in (db.reset_memory, academy_store.reset_memory, integrations.reset_memory, reminders.reset_memory):
            reset()
            self.addCleanup(reset)
        self.mails, self.answer = [], {"sent": True, "reason": ""}
        for p in (mock.patch.dict(os.environ, ENV), mock.patch.object(reminders, "_send", self.send), mock.patch.object(reminders, "PAUSE", 0)):
            p.start()
            self.addCleanup(p.stop)

    def send(self, kind, to, subject, paragraphs, message=None, reply_to="", **_):
        self.mails.append((to, subject, "\n".join(paragraphs) + "\n" + (message or "")))
        return self.answer

    def ticket(self, created, source="contact", who="Ann One", status="new", **more):
        row = db.insert_inquiry({"source": source, "name": "Grace", "email": "grace@example.com", "phone": "0788000111",
                                 "service": "Website", "message": "Hello", **more})
        stored = next(r for r in db._memory if r["id"] == row["id"])
        stored.update(created_at=created, assigned_to=who, status=status)
        return stored

    def course(self, start, status="open"):
        academy_store.save_course({"slug": "excel", "name": "Excel", "level": "", "short": "", "intro": "x", "learn": [], "audience": [],
                                   "requirements": [], "price": 50000, "start_date": start, "duration": "4 weeks", "schedule": "Evenings",
                                   "format": "Online", "status": status})

    def student(self, email, status="unpaid", created=kigali(1, 9), ticket_status="new"):
        t = self.ticket(created, "academy", status=ticket_status)
        r = academy_store.add_registration({"tx_ref": f"ZCA-{t['id']}", "inquiry_id": t["id"], "course_slug": "excel", "course_name": "Excel",
                                            "name": "Grace", "email": email, "phone": "", "amount": 50000, "status": status, "test": False, "lang": "fr"})
        next(x for x in academy_store._regs if x["id"] == r["id"])["created_at"] = created

    def to(self):
        return [m[0] for m in self.mails]

    def test_call_reminders_go_out_once_each(self):
        self.ticket(kigali(1, 9), "call", call_at=kigali(4, 10))
        reminders.run(kigali(3, 9, 30))
        self.assertEqual(self.mails, [])  # more than a day ahead
        for _ in range(2):
            reminders.run(kigali(3, 10, 30))
        self.assertEqual(self.to(), ["grace@example.com"])
        self.assertIn("Thursday 4 March 2027 at 10:00", self.mails[0][2])
        reminders.run(kigali(4, 8))
        self.assertEqual(len(self.mails), 1)  # two hours before is too early for the second one
        for minute in (30, 59):
            reminders.run(kigali(4, 8, minute))
        self.assertEqual(self.to()[1:], ["grace@example.com", "ann@example.com"])
        self.assertIn("0788000111", self.mails[2][2])

    def test_every_call_time_gets_the_hour_reminder(self):
        """Runs start every half hour, up to 15 minutes late."""
        for late in (0, 15):
            for t in range(9 * 60, 17 * 60, 30):
                at = kigali(4, t // 60, t % 60)
                runs = [kigali(4, h, m) + timedelta(minutes=late) for h in range(7, 18) for m in (0, 30)]
                self.assertTrue([r for r in runs if timedelta(minutes=50) < at - r <= reminders.HOUR_BEFORE], (late, t))

    def test_late_moved_and_cancelled_calls(self):
        late = self.ticket(kigali(3, 9), "call", call_at=kigali(4, 10))
        reminders.run(kigali(3, 10, 30))
        self.assertEqual(self.mails, [])  # booked this morning: the confirmation is enough
        late.update(created_at=kigali(1, 9))
        reminders.run(kigali(3, 10, 30))
        late.update(call_at=kigali(4, 14))
        reminders.run(kigali(3, 14, 30))
        self.assertEqual(len(self.mails), 2)  # a new time gets its own reminder
        late.update(status="lost")
        reminders.run(kigali(4, 13))
        self.assertEqual(len(self.mails), 2)

    def test_course_reminder(self):
        self.course("2027-03-10")
        self.student("grace@example.com")
        self.student("grace@example.com", "paid")
        self.student("ada@example.com")
        self.student("gone@example.com", "cancelled")
        self.student("spam@example.com", ticket_status="spam")
        self.student("new@example.com", created=kigali(7, 8))
        reminders.run(kigali(6, 10))
        self.assertEqual(self.mails, [])
        reminders.run(kigali(7, 7))
        self.assertEqual(self.mails, [])  # not that early in the morning
        for _ in range(2):
            reminders.run(kigali(7, 10))
        self.assertEqual(sorted(self.to()), ["ada@example.com", "grace@example.com"])
        texts = {m[0]: m[2] for m in self.mails}
        self.assertIn("Wednesday 10 March 2027", texts["ada@example.com"])
        self.assertIn("RWF 50,000", texts["ada@example.com"])
        self.assertNotIn("RWF", texts["grace@example.com"])  # registered twice, paid once
        reminders.run(kigali(8, 10))
        self.assertEqual(self.to()[2:], ["new@example.com"])
        self.course("2027-03-20")
        reminders.run(kigali(17, 10))
        self.assertEqual(len(self.mails), 6)

    def test_no_reminder_for_archived_or_started_courses(self):
        self.student("grace@example.com")
        self.course("2027-03-10", "hidden")
        reminders.run(kigali(9, 10))
        self.course("2027-03-10")
        reminders.run(kigali(10, 10))
        self.assertEqual(self.mails, [])

    def test_course_limit_carries_over(self):
        self.course("2027-03-10")
        for i in range(5):
            self.student(f"s{i}@example.com")
        with mock.patch.object(reminders, "MAX_COURSE_EMAILS", 3):
            for hour in (9, 10, 11):
                reminders.run(kigali(8, hour))
            self.assertEqual(len(self.mails), 3)
            reminders.run(kigali(9, 12))
        self.assertEqual(len(set(self.to())), 5)

    def test_unanswered_tickets(self):
        self.ticket(kigali(1, 8), name="Old One")
        self.ticket(kigali(2, 8), name="Second")
        self.ticket(kigali(2, 8), name="Answered", status="in_progress")
        self.ticket(kigali(2, 8), "academy", name="Student")
        self.ticket(kigali(2, 8), "call", name="Caller", call_at=kigali(2, 15))
        self.ticket(kigali(2, 8), name="Nobody", who="")
        self.ticket(kigali(3, 8), name="Fresh", who="Bob Two")
        self.ticket(kigali(1, 8) - timedelta(days=30), name="Ancient")
        for hour in (8, 9, 10):
            reminders.run(kigali(3, hour, 30))
        self.assertEqual(sorted(self.to()), ["ann@example.com", "office@example.com"])
        ann = next(m for m in self.mails if m[0] == "ann@example.com")
        self.assertTrue(ann[1].startswith("2 requests"))
        self.assertLess(ann[2].index("Old One"), ann[2].index("Second"))
        self.assertIn("1 older request marked New", ann[2])
        for name in ("Answered", "Student", "Caller", "Nobody", "Fresh", "Ancient"):
            self.assertNotIn(name, ann[2])
        reminders.run(kigali(4, 9))
        self.assertEqual(len(self.mails), 5)  # the next day again, and now Bob too
        reminders.run(kigali(6, 9))
        self.assertEqual(len(self.mails), 5)  # Saturday

    def test_failures_are_retried_but_not_forever(self):
        self.ticket(kigali(1, 9), "call", call_at=kigali(4, 10))
        self.answer = {"sent": False, "reason": "the email service answered 429"}
        for _ in range(8):
            reminders.run(kigali(3, 10, 30))
        self.assertEqual(len(self.mails), 8)  # over the limit is not this email's fault
        self.answer = {"sent": False, "reason": "the email service answered 422"}
        for _ in range(8):
            reminders.run(kigali(3, 11))
        self.assertEqual(len(self.mails), 8 + reminders.MAX_TRIES)

    def test_one_kind_failing_leaves_the_others(self):
        self.ticket(kigali(1, 8))
        with mock.patch.object(reminders, "remind_calls", side_effect=RuntimeError):
            self.assertEqual(reminders.run(kigali(3, 10)), {"tickets": 1, "courses": 0})

    def test_nothing_goes_out_from_a_preview_or_without_email(self):
        self.ticket(kigali(1, 8))
        for change in ({"VERCEL_ENV": "preview"}, {"NOTIFY_FROM": ""}, {"RESEND_API_KEY": ""}):
            with mock.patch.dict(os.environ, change):
                self.assertEqual(reminders.run(kigali(3, 10)), {})
        self.assertEqual((self.mails, reminders._memory), ([], {}))

    def test_the_office_hears_once_a_day_that_the_academy_does_not_open(self):
        for opens, told in (([True], 0), ([False, True], 0), ([False, False], 1), ([False, False], 1)):
            with mock.patch.object(reminders, "_academy_opens", side_effect=opens):
                reminders.watch_academy(kigali(3, 10))
            self.assertEqual(self.to(), ["office@example.com"] * told)
        with mock.patch.object(reminders, "_academy_opens", return_value=False):
            reminders.watch_academy(kigali(4, 10))
            self.assertEqual(len(self.mails), 2)
            for change in ({"VERCEL_ENV": "preview"}, {"NOTIFY_EMAIL": ""}):
                with mock.patch.dict(os.environ, change):
                    self.assertFalse(reminders.watch_academy(kigali(5, 10)))
        self.assertEqual(len(self.mails), 2)

    def test_opening_the_academy(self):
        with mock.patch.object(reminders.urllib.request, "urlopen", side_effect=OSError) as ask:
            self.assertFalse(reminders._academy_opens())
            self.assertEqual(ask.call_args[0][0].full_url, "https://academy.zebracode.app/signin")
            with mock.patch.dict(os.environ, ACADEMY_URL=""):
                self.assertTrue(reminders._academy_opens())

    def test_only_the_scheduler_starts_it(self):
        with mock.patch.object(reminders, "run", return_value={}) as run, mock.patch.object(reminders, "watch_academy", side_effect=RuntimeError):
            self.assertEqual(reminders.scheduled(Request("GET", "/api/reminders")).status, 404)
            self.assertEqual(reminders.scheduled(Request("POST", "/api/reminders")).status, 404)
            run.assert_not_called()
            self.assertEqual(reminders.scheduled(Request("POST", "/", {"ce-type": "com.vercel.schedule.v1beta"})).status, 200)
            run.assert_called_once()

    def test_vercel_config_matches(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "vercel.json")) as f:
            conf = json.load(f)
        name = conf["schedules"]["reminders"]["function"]
        self.assertTrue(os.path.exists(os.path.join(root, name + ".py")))
        self.assertEqual(conf["functions"][name + ".py"]["experimentalTriggers"], [{"type": "schedule/v1beta"}])

    def api(self, method, body=None, cookie=True):
        head = {"host": HOST, "content-type": "application/json", "origin": f"https://{HOST}"}
        if cookie:
            head["cookie"] = auth.create_session_cookie().split(";")[0]
        return admin.inquiries(Request(method, "/api/admin/inquiries?do=reminders", head, json.dumps(body or {}).encode()))

    def test_logout_shares_the_login_function(self):
        for path in ("/api/admin/login?do=logout", "/api/admin/logout"):
            self.assertIn("Max-Age=0", admin.login(Request("POST", path)).get("Set-Cookie"))

    @unittest.skipUnless(HAS_CRYPTO, "needs cryptography")
    def test_dashboard_switches(self):
        self.assertEqual(self.api("GET", cookie=False).status, 401)
        self.assertEqual(self.api("PATCH", {"calls": "no"}).status, 422)
        self.assertEqual(self.api("PATCH", {"other": True}).status, 422)
        self.assertEqual(self.api("PATCH", {"tickets": False}).json_body()["on"], {"calls": True, "courses": True, "tickets": False})
        self.ticket(kigali(1, 8))
        reminders.run(kigali(3, 10))
        self.assertEqual(self.mails, [])
        self.api("PATCH", {"tickets": True})
        reminders.run(kigali(3, 11))
        self.assertEqual(len(self.mails), 1)
        self.assertTrue(self.api("GET").json_body()["checked"])


if __name__ == "__main__":
    unittest.main()

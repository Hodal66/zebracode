"""Cal.com and the bookings calendar. In-memory store; Cal.com is replaced by a stand-in, no network."""
import io
import json
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from unittest import mock
from urllib.parse import parse_qs, urlsplit

from tests.test_api import HOST, post  # also sets the test environment
from api._lib import admin, auth, calcom, calls, db, inquiry, integrations, messages
from api._lib.core import Request

try:
    import cryptography  # noqa: F401
    HAS_CRYPTO = True
except ImportError:  # Vercel runs the tests before it installs requirements.txt
    HAS_CRYPTO = False

KEY = "cal_live_" + "a1" * 12
TYPES = [{"id": 5, "title": "Long meeting", "lengthInMinutes": 60}, {"id": 7, "title": "Free call", "lengthInMinutes": 30}]


class FakeCal:
    def __init__(self):
        self.bookings, self.sent, self.fail, self.needs_phone = [], [], 0, False

    def add(self, uid, start, minutes=30, status="accepted", name="Grace", **extra):
        self.bookings.append({"uid": uid, "start": start.isoformat().replace("+00:00", "Z"), "status": status,
                              "end": (start + timedelta(minutes=minutes)).isoformat().replace("+00:00", "Z"),
                              "attendees": [{"name": name}], "eventType": {"slug": "free-call"}, "metadata": {}, **extra})
        return self.bookings[-1]

    def __call__(self, key, method, path, version, payload=None):
        def fail(code):
            raise urllib.error.HTTPError(path, code, "", {}, io.BytesIO(b"{}"))
        if self.fail:
            fail(self.fail)
        if path == "/me":
            return {"status": "success", "data": {"username": "zebra"}}
        if path.startswith("/event-types"):
            return {"status": "success", "data": TYPES}
        if method == "GET":
            q = parse_qs(urlsplit(path).query)
            n = int(q.get("cursor", ["0"])[0])  # one booking per page, to exercise paging
            return {"status": "success", "data": self.bookings[n:n + 1],
                    "pagination": {"nextCursor": str(n + 1) if n + 1 < len(self.bookings) else None}}
        self.sent.append((path, payload))
        if path.endswith("/cancel"):
            next(b for b in self.bookings if b["uid"] == path.split("/")[2])["status"] = "cancelled"
            return {"status": "success", "data": {}}
        if self.needs_phone and "location" not in payload:
            fail(400)
        start = datetime.fromisoformat(payload["start"].replace("Z", "+00:00"))
        return {"status": "success", "data": self.add(f"new{len(self.bookings)}", start, name=payload["attendee"]["name"], metadata=payload["metadata"])}


@unittest.skipUnless(HAS_CRYPTO, "needs cryptography")
class CalTests(unittest.TestCase):
    def setUp(self):
        db.reset_memory()
        integrations.reset_memory()
        calcom.forget()
        self.cal = FakeCal()
        p = mock.patch.object(calcom, "_http", self.cal)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(calcom.forget)
        self.addCleanup(integrations.reset_memory)
        self.cookie = {"cookie": auth.create_session_cookie().split(";")[0]}
        self.slots = [t for t in calls.open_times() if t > datetime.now(timezone.utc) + timedelta(days=2)]

    def api(self, method, body=None, path="/api/admin/calcom"):
        return admin.inquiries(Request(method, path, {**self.cookie, "host": HOST, "content-type": "application/json"}, json.dumps(body or {}).encode()))

    def connect(self):
        r = self.api("POST", {"key": KEY})
        self.assertEqual(r.status, 200, r.body)
        return r.json_body()

    def book(self, t, ip="1.1.1.1"):
        return post(inquiry.handle, {"source": "call", "name": "Ada", "email": "ada@example.com", "phone": "0780 000 000",
                                     "call_at": f"{t.astimezone(calls.KIGALI):%Y-%m-%dT%H:%M}"}, ip=ip)

    def free(self, t):
        local = t.astimezone(calls.KIGALI)
        return f"{local:%H:%M}" in calls.handle(Request("GET", "/", {"host": HOST})).json_body()["days"].get(f"{local:%Y-%m-%d}", [])

    def calendar(self, t):
        return self.api("GET", path=f"/api/admin/inquiries?view=calendar&month={t.astimezone(calls.KIGALI):%Y-%m}").json_body()

    def patch(self, body):
        return self.api("PATCH", {"id": 1, **body}, "/api/admin/inquiries")

    def test_connection(self):
        self.assertEqual(admin.inquiries(Request("GET", "/api/admin/calcom", {"host": HOST})).status, 401)
        self.assertIn("key", self.api("POST", {"key": "sk_nope"}).json_body()["errors"])
        self.cal.fail = 401
        self.assertIn("does not accept", self.api("POST", {"key": KEY}).json_body()["errors"]["key"])
        self.cal.fail = 0
        s = self.connect()
        self.assertEqual((s["connected"], s["username"], s["event_type"]), (True, "zebra", 7))  # picks the 30 minute one
        self.assertNotIn(KEY, json.dumps(s) + str(integrations._memory))
        self.assertEqual(self.api("PATCH", {"event_type": 99}).status, 422)
        self.assertEqual(self.api("PATCH", {"event_type": 5}).json_body()["event_type"], 5)
        self.assertEqual(self.connect()["event_type"], 5)  # a new key keeps the choice
        self.cal.fail = 401
        self.assertIn("expired", self.api("GET").json_body()["problem"])
        self.assertFalse(self.api("DELETE").json_body()["connected"])

    def test_other_secret_makes_it_unreadable(self):
        self.connect()
        with mock.patch.dict("os.environ", {"SESSION_SECRET": "x" * 40}):
            self.assertEqual(integrations.load("calcom"), (None, True))

    def test_website_call_goes_to_cal(self):
        self.connect()
        t = self.slots[0]
        self.assertEqual(self.book(t).status, 201)
        ((path, sent),) = self.cal.sent
        self.assertEqual((path, sent["eventTypeId"], sent["start"], sent["attendee"]["phoneNumber"]), ("/bookings", 7, f"{t:%Y-%m-%dT%H:%M:%SZ}", "+250780000000"))
        items = self.calendar(t)["items"]
        self.assertEqual([(i["source"], i["name"], i["missing"]) for i in items], [("site", "Ada", False)])  # listed once

    def test_event_type_that_wants_a_phone_number(self):
        self.connect()
        self.cal.needs_phone = True
        self.book(self.slots[0])
        self.assertEqual(self.cal.sent[-1][1]["location"], {"type": "attendeePhone", "phone": "+250780000000"})
        self.assertTrue(db.get_inquiry(1)["cal_uid"])

    def test_cal_booking_takes_the_time(self):
        self.connect()
        t = self.slots[0]
        self.assertTrue(self.free(t))
        self.cal.add("c1", t + timedelta(minutes=10), 10)
        self.cal.add("c2", self.slots[1], status="cancelled")
        r = self.book(t)  # reads Cal.com again although the list of times is a minute old
        self.assertEqual((r.status, r.json_body()["errors"]), (422, {"call_at": messages.TIME_TAKEN}))
        self.assertFalse(self.free(t))
        self.assertTrue(self.free(self.slots[1]))
        got = self.calendar(t)
        self.assertEqual([(i["source"], i["name"]) for i in got["items"]], [("cal", "Grace")])
        self.assertEqual(got["next"][0]["url"], "https://app.cal.com/booking/c1")

    def test_giving_up_a_call_cancels_it(self):
        self.connect()
        t = self.slots[0]
        self.book(t)
        self.assertEqual(self.patch({"notes": "x"}).json_body()["warning"], "")
        self.assertEqual(len(self.cal.sent), 1)
        self.patch({"status": "lost"})
        self.assertTrue(self.cal.sent[-1][0].endswith("/cancel"))
        self.assertTrue(self.free(t))
        self.patch({"status": "new"})  # taken back
        self.assertEqual((len(self.cal.sent), bool(db.get_inquiry(1)["cal_uid"])), (3, True))
        self.cal.fail = 500
        r = self.api("DELETE", {"id": 1}, "/api/admin/inquiries").json_body()
        self.assertIn("please cancel it there", r["warning"])
        self.assertIsNone(db.get_inquiry(1))

    def test_cannot_take_back_a_time_cal_gave_away(self):
        self.connect()
        self.book(self.slots[0])
        self.patch({"status": "lost"})
        self.cal.add("c1", self.slots[0])
        self.assertEqual(self.patch({"status": "new"}).status, 409)

    def test_changes_on_cal_reach_the_ticket(self):
        self.connect()
        t, later = self.slots[0], self.slots[5]
        self.book(t)
        uid = db.get_inquiry(1)["cal_uid"]
        self.cal.bookings[0].update(status="cancelled", rescheduledToUid="moved")
        self.cal.add("moved", later, name="Ada", rescheduledFromUid=uid)
        calcom.forget()
        self.assertTrue(self.free(t))
        self.assertEqual((db.get_inquiry(1)["call_at"], db.get_inquiry(1)["cal_uid"]), (later, "moved"))
        self.cal.bookings[1]["status"] = "cancelled"
        calcom.forget()
        self.assertTrue(self.free(later))
        self.assertEqual((db.get_inquiry(1)["status"], db.get_inquiry(1)["notes"]), ("lost", "Cancelled on Cal.com."))

    def test_cal_down(self):
        self.connect()
        t = self.slots[0]
        self.cal.fail = 401
        self.assertEqual(self.book(t).status, 201)
        got = self.calendar(t)
        self.assertIn("expired", got["problem"])
        self.assertEqual([i["missing"] for i in got["items"]], [True])
        add = lambda: self.api("POST", {"id": 1, "add_to_cal": True}, "/api/admin/inquiries")  # noqa: E731
        self.assertEqual(add().status, 502)
        self.cal.fail = 0
        self.assertEqual((add().status, add().status, len(self.cal.sent)), (200, 200, 1))  # never added twice
        self.assertFalse(self.calendar(t)["items"][0]["missing"])

    def test_calendar_without_cal(self):
        self.book(self.slots[0])
        got = self.calendar(self.slots[0])
        self.assertEqual((got["connected"], got["problem"], [i["missing"] for i in got["items"]]), (False, "", [False]))
        self.assertEqual(len(self.api("GET", path="/api/admin/inquiries?view=calendar&month=x").json_body()["month"]), 7)


if __name__ == "__main__":
    unittest.main()

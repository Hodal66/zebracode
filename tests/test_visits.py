"""Counting visitors: what is kept, who is left out, and what the dashboard shows."""
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

os.environ["INQUIRY_STORE"] = "memory"
os.environ.setdefault("SESSION_SECRET", "test-secret-test-secret-test-secret")

from api._lib import auth, newsletter, reports, visits  # noqa: E402
from api._lib.core import Request  # noqa: E402

HOST = "zebracode.app"
NOW = datetime(2027, 1, 5, 12, tzinfo=timezone.utc)
PHONE = "Mozilla/5.0 (Linux; Android 14; SM-A145F) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Mobile Safari/537.36"
LAPTOP = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36 Edg/140.0"


def ask(path="/", ua=PHONE, ip="1.2.3.4", body=None, **headers):
    h = {"Host": HOST, "Origin": "https://" + HOST, "Content-Type": "application/json", "User-Agent": ua, "X-Forwarded-For": ip,
         "x-vercel-ip-country": "RW", "x-vercel-ip-city": "Kigali%20City", **{k.replace("_", "-"): v for k, v in headers.items()}}
    return Request("POST", "/api/newsletter?do=visit", h, json.dumps({"path": path, "lang": "en", "source": "", **(body or {})}).encode())


class VisitTests(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ, {"INQUIRY_STORE": "memory", "SESSION_SECRET": "test-secret-test-secret-test-secret"})
        p.start()
        self.addCleanup(p.stop)
        visits.reset_memory()
        self.addCleanup(visits.reset_memory)

    def visit(self, path="/", at=NOW, **kw):
        req = ask(path, **kw)
        return visits.record(req, req.json(), at)

    def test_keeps_only_what_the_privacy_page_says(self):
        self.assertEqual(newsletter.handle(ask("/fr/services/", body={"lang": "fr", "source": "l.facebook.com"})).status, 204)
        row = visits._site[0]
        self.assertEqual(set(row), set(visits.COLS))
        self.assertEqual([row[k] for k in ("path", "lang", "source", "country", "city", "device", "browser")],
                         ["/fr/services/", "fr", "l.facebook.com", "RW", "Kigali City", "phone", "Chrome"])
        self.assertNotIn("1.2.3.4", str(row))

    def test_the_code_of_a_visitor_changes_each_day_in_kigali(self):
        late = datetime(2027, 1, 5, 21, 59, tzinfo=timezone.utc)  # 23:59 in Kigali
        for at, ip in ((NOW, "1.2.3.4"), (late, "1.2.3.4"), (late + timedelta(minutes=2), "1.2.3.4"), (NOW, "5.6.7.8")):
            self.visit(at=at, ip=ip)
        a, b, c, d = (r["visitor"] for r in visits._site)
        self.assertEqual(a, b)
        self.assertEqual(len({a, c, d}), 3)

    def test_who_is_not_counted(self):
        for ua in ("Googlebot/2.1", "Mozilla/5.0 HeadlessChrome/1", "facebookexternalhit/1.1", "curl/8", ""):
            self.assertFalse(self.visit(ua=ua), ua)
        self.assertFalse(self.visit(sec_gpc="1"))
        for path in ("/admin/", "/api/health", "//evil.com", "https://evil.com/", "/a?secret=1", ""):
            self.assertFalse(self.visit(path), path)
        self.assertFalse(self.visit(Cookie=auth.create_session_cookie().split(";")[0]))  # the team
        self.assertTrue(self.visit(ua=PHONE.replace("SM-A145F", "CUBOT KINGKONG")))  # a phone, not a robot

    def test_other_websites_can_not_add_visits(self):
        self.assertEqual(newsletter.handle(ask(Origin="https://evil.com")).status, 400)
        self.assertEqual(newsletter.handle(Request("GET", "/api/newsletter?do=visit")).status, 405)
        self.assertEqual(visits._site, [])

    def test_limits(self):
        with mock.patch.object(visits, "MAX_VISITOR", 2), mock.patch.object(visits, "MAX_DAY", 3):
            self.assertEqual([self.visit(ip=ip) for ip in "1112234"], [True, True, False, True, False, False, False])

    def test_a_broken_database_does_not_show(self):
        with mock.patch.object(visits, "init", side_effect=RuntimeError):
            self.assertEqual(newsletter.handle(ask()).status, 204)

    def test_report(self):
        self.visit("/", body={"source": "www.google.com"})
        self.visit("/fr/services/", NOW + timedelta(minutes=3), body={"lang": "fr"})
        self.visit("/services/", NOW - timedelta(days=1), ua=LAPTOP, ip="9.9.9.9")
        self.visit("/", NOW - timedelta(days=8), ip="7.7.7.7")
        visits._academy.append({**visits._site[0], "path": "/courses/…", "student": True, "source": "zebracode.app"})
        out = visits.report(7, now=NOW + timedelta(minutes=6))
        self.assertEqual(out["totals"], {"visitors": 3, "views": 4, "live": 1})
        self.assertEqual(out["before"], {"visitors": 1, "views": 1})
        self.assertEqual([(s["website"], s["academy"], s["views"]) for s in out["series"][-2:]], [(1, 0, 1), (1, 1, 3)])
        self.assertEqual(len(out["series"]), 7)
        top = out["pages"][0]
        self.assertEqual((top["page"], top["visitors"], top["views"]), ("/services/", 2, 2))  # French and English together
        self.assertEqual({s["name"]: s["visitors"] for s in out["sources"]}, {"Google": 1, "": 1, "Our website": 1})
        self.assertEqual({d["name"]: d["visitors"] for d in out["devices"]}, {"phone": 2, "computer": 1})
        first = out["recent"][0]
        self.assertEqual((first["live"], [p["page"] for p in first["pages"]]), (True, ["/", "/fr/services/"]))
        self.assertEqual(visits.report(7, "academy", NOW + timedelta(minutes=6))["totals"]["visitors"], 1)
        self.assertEqual(visits.report(7, "website", NOW + timedelta(minutes=6))["totals"]["visitors"], 2)
        today = visits.report(1, now=NOW + timedelta(minutes=6))
        self.assertEqual((len(today["series"]), today["series"][14]["views"], today["before"]["visitors"]), (24, 3, 1))  # 12:00 is 14:00 in Kigali
        self.assertIsNone(visits.report(90, now=NOW)["before"])

    def test_names_of_sources(self):
        for host, name in (("www.google.co.rw", "Google"), ("m.facebook.com", "Facebook"), ("t.co", "X"), ("l.instagram.com", "Instagram"),
                           ("www.linkedin.com", "LinkedIn"), ("whatsapp", "WhatsApp"), ("www.igihe.com", "igihe.com"), ("netflix.com", "netflix.com"), ("", "")):
            self.assertEqual(visits._source_name(host), name)

    def test_only_the_team_sees_it(self):
        get = lambda q="", **h: reports.handle(Request("GET", "/api/admin/export?view=visitors" + q, h))  # noqa: E731
        self.assertEqual(get().status, 401)
        cookie = auth.create_session_cookie().split(";")[0]
        self.visit(at=datetime.now(timezone.utc))
        r = get("&days=30&site=website", Cookie=cookie)
        self.assertEqual((r.status, r.json_body()["days"]), (200, 30))
        self.assertNotIn('"visitor":', r.body.decode())  # the codes stay here
        self.assertEqual(get("&days=5000", Cookie=cookie).status, 422)

    def test_old_visits_are_deleted(self):
        self.visit(at=NOW - timedelta(days=91))
        self.visit(at=NOW - timedelta(days=89))
        visits.clean_up(NOW)
        self.assertEqual(len(visits._site), 1)


if __name__ == "__main__":
    unittest.main()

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


if __name__ == "__main__":
    unittest.main()

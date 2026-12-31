"""The academy (its own repository and Vercel project) reads these tables from the same database. If this fails, change the academy first."""
import re
import unittest

from tests import test_api  # noqa: F401 - sets the test environment
from api._lib import academy_store

READ = {
    "academy_courses": {"slug": "TEXT", "name": "TEXT", "level": "TEXT", "learn": "TEXT", "requirements": "TEXT", "price": "INTEGER", "start_date": "DATE",
                        "duration": "TEXT", "schedule": "TEXT", "format": "TEXT", "status": "TEXT", "needs_assignments": "BOOLEAN"},
    "academy_registrations": {"id": "SERIAL", "created_at": "TIMESTAMPTZ", "tx_ref": "TEXT", "course_slug": "TEXT", "course_name": "TEXT", "name": "TEXT",
                              "email": "TEXT", "phone": "TEXT", "amount": "INTEGER", "status": "TEXT", "test": "BOOLEAN", "paid_at": "TIMESTAMPTZ"},
    "academy_course_images": {"slug": "TEXT", "data": "BYTEA", "updated_at": "TIMESTAMPTZ"},
}


class AcademyTables(unittest.TestCase):
    def test_what_the_academy_reads_is_there(self):
        made = {}
        for line in academy_store.SCHEMA:
            table = re.search(r"CREATE TABLE IF NOT EXISTS (\w+) \((.*)\)", line, re.S)
            if table:
                made[table[1]] = dict(re.findall(r"^\s+(\w+)\s+([A-Z]+)", table[2], re.M))
            added = re.search(r"ALTER TABLE (\w+) ADD COLUMN IF NOT EXISTS (\w+) (\w+)", line)
            if added:
                made[added[1]][added[2]] = added[3]
        for table, columns in READ.items():
            self.assertEqual({c: made.get(table, {}).get(c) for c in columns}, columns, table)

    def test_changes_only_add(self):
        for line in academy_store.SCHEMA:
            self.assertNotRegex(line, r"(?i)\b(DROP|RENAME|TRUNCATE|DELETE|ALTER COLUMN)\b")

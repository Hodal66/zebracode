"""A preview on Vercel carries the live DATABASE_URL. It must never use it."""
import os
import unittest
from unittest import mock

from api._lib import academy_store, db


class Preview(unittest.TestCase):
    def env(self, where):
        keep = {k: v for k, v in os.environ.items() if k != "INQUIRY_STORE"}
        return mock.patch.dict(os.environ, {**keep, "VERCEL_ENV": where, "DATABASE_URL": "postgresql://live"}, clear=True)

    def test_a_preview_stays_in_memory(self):
        with self.env("preview"), mock.patch.dict("sys.modules", {"psycopg": mock.MagicMock(), "psycopg.rows": mock.MagicMock()}) as mods:
            self.assertTrue(db.configured())
            self.assertRaises(RuntimeError, db._connect)
            academy_store.courses()
            mods["psycopg"].connect.assert_not_called()

    def test_the_live_site_opens_the_database(self):
        for where in ("production", ""):
            with self.env(where):
                self.assertFalse(db.use_memory())


if __name__ == "__main__":
    unittest.main()

"""The phone code of the dashboard. The academy checks it; here its answers are made up."""
import io
import json
import unittest
import urllib.error
from unittest import mock
from urllib.parse import parse_qsl

from tests.test_api import HOST, post
from api._lib import admin, auth, second
from api._lib.core import Request

RIGHT = {"email": "admin@example.com", "password": "correct horse battery"}


class SecondStep(unittest.TestCase):
    def setUp(self):
        self.asked, self.says = [], (200, {"needs": ""})
        self.on = mock.patch.object(second, "on", return_value=True).start()
        mock.patch("urllib.request.urlopen", self.academy).start()
        self.addCleanup(mock.patch.stopall)

    def academy(self, ask, timeout=None):
        self.asked.append((ask.full_url, dict(parse_qsl(ask.data.decode())), ask.headers))
        if isinstance(self.says, Exception):
            raise self.says
        status, said = self.says
        body = io.BytesIO(said if isinstance(said, bytes) else json.dumps(said).encode())
        if status != 200:
            raise urllib.error.HTTPError(ask.full_url, status, "", {}, body)
        return body

    def refused(self, r, needs):
        self.assertEqual((r.status, r.json_body()["ok"], r.json_body()["needs"]), (401, False, needs))
        self.assertIsNone(r.get("Set-Cookie"))
        return r.json_body()["error"]

    def test_off(self):
        self.on.return_value = False
        self.assertEqual(post(admin.login, RIGHT).status, 200)
        self.assertEqual(self.asked, [])

    def test_a_wrong_password_is_never_sent_on(self):
        r = post(admin.login, {**RIGHT, "password": "nope", "code": "123456"})
        self.assertEqual((r.status, self.asked), (401, []))
        self.assertNotIn("needs", r.json_body())

    def test_the_code(self):
        self.says = 403, {"needs": "code", "error": ""}
        self.assertEqual(self.refused(post(admin.login, RIGHT), "code"), "")
        self.says = 403, {"needs": "code", "error": "That code isn't right."}
        self.assertIn("isn't right", self.refused(post(admin.login, {**RIGHT, "code": "000000"}), "code"))
        self.says = 200, {"needs": "", "known": ""}
        r = post(admin.login, {**RIGHT, "code": "123 456"})
        self.assertEqual([k for k, _ in r.headers].count("Set-Cookie"), 1)
        self.assertTrue(auth.is_authed(Request("GET", "/", {"cookie": r.get("Set-Cookie").split(";")[0]})))
        url, sent, headers = self.asked[-1]
        self.assertEqual(url, "https://academy.zebracode.app/team/signin/dashboard")
        self.assertEqual(sent, {**RIGHT, "code": "123 456"})
        self.assertEqual(headers["Origin"], "https://academy.zebracode.app")

    def test_a_known_device(self):
        self.says = 200, {"needs": "", "known": "abc_-9.def"}
        r = post(admin.login, {**RIGHT, "code": "123456", "remember": True})
        self.assertEqual(self.asked[-1][1]["remember"], "1")
        cookie = [v for k, v in r.headers if k == "Set-Cookie"][1]
        self.assertTrue(cookie.startswith("zc_known=abc_-9.def; HttpOnly; SameSite=Strict"))
        post(admin.login, RIGHT, {"cookie": "other=1; " + cookie.split(";")[0]})
        self.assertEqual(self.asked[-1][1]["known"], "abc_-9.def")
        self.says = 200, {"needs": "", "known": "x; Domain=evil\r\nA: b"}
        self.assertEqual([k for k, _ in post(admin.login, RIGHT).headers].count("Set-Cookie"), 1)

    def test_nobody_gets_in_when_the_academy_gives_no_clear_yes(self):
        for says in (OSError("no route"), TimeoutError(), (500, b"<h1>"), (404, b"<h1>"), (403, b"[]"), (403, {"needs": ""}), (403, {}), (200, b"<h1>Sign in"), (200, {}), (200, b"[]"), (200, b"")):
            self.says = says
            self.assertIn("does not answer", self.refused(post(admin.login, {**RIGHT, "code": "123456"}), "down"), says)

    def test_it_says_what_to_do(self):
        for status, needs, words in ((401, "password", "same in both Vercel projects"), (403, "setup", "turn it on there"), (429, "wait", "Wait 15")):
            self.says = status, {"needs": needs, "error": "Wait 15 minutes" if needs == "wait" else ""}
            self.assertIn(words, self.refused(post(admin.login, RIGHT), needs))

    def test_the_database_does_not_answer(self):
        self.on.side_effect = RuntimeError("down")
        with self.assertRaises(RuntimeError):  # core.serve makes this a 500
            admin.login(Request("POST", "/", {"content-type": "application/json", "host": HOST}, json.dumps(RIGHT).encode()))


if __name__ == "__main__":
    unittest.main()

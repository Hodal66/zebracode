"""The phone code after the password. The academy (academy.zebracode.app) has the same admin password and looks after the code: turning it on,
recovery codes, a lost phone. This asks its server whether the code is right (app/second.py there). A code works once on either site.

Off until the admin turns it on at the academy, and then nobody gets in here while the academy does not answer."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

from . import auth, db

KNOWN = "zc_known"  # a device that is not asked for 30 days. The academy signs the value and checks it
DAYS = 30
ERRORS = {
    "password": "The academy has a different admin email or password. ADMIN_EMAIL and ADMIN_PASSWORD must be the same in both Vercel projects.",
    "setup": "Every admin needs a phone code. Sign in to the academy first and turn it on there, then come back.",
    "down": "The academy, which checks the phone code, does not answer. Try again in a few minutes.",
}


def on():
    """Whether the admin turned it on. Previews and tests have no database, and no code."""
    if db.use_memory():
        return False
    if not db._query("SELECT to_regclass('portal_seconds') IS NOT NULL AND to_regclass('portal_settings') IS NOT NULL AS ok", fetch="one")["ok"]:
        return False
    return db._query("""SELECT EXISTS (SELECT 1 FROM portal_seconds WHERE who = '')
        OR EXISTS (SELECT 1 FROM portal_settings WHERE key = 'second_must' AND value = '1') AS yes""", fetch="one")["yes"]


def _ask(fields):
    site = (os.environ.get("ACADEMY_URL", "").strip() or "https://academy.zebracode.app").rstrip("/")
    ask = urllib.request.Request(site + "/team/signin/dashboard", data=urllib.parse.urlencode(fields).encode(),
                                 headers={"Origin": site, "User-Agent": "zebracode-dashboard/1.0", "Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(ask, timeout=15) as r:
            said = json.loads(r.read(5000))
            return said if said.get("needs") == "" else {"needs": "down"}
    except urllib.error.HTTPError as exc:
        try:
            said = json.loads(exc.read(5000))
            return said if said["needs"] in ("code", "wait", "password", "setup") else {"needs": "down"}
        except (ValueError, KeyError, TypeError):
            print("phone code: the academy answered", exc.code)
    except (OSError, ValueError, AttributeError) as exc:
        print("phone code: the academy did not answer:", type(exc).__name__)
    return {"needs": "down"}


def check(req, body):
    """After a right password: (cookies to add, None) to let them in, or (None, what the page has to say)."""
    if not on():
        return [], None
    said = _ask({"email": str(body.get("email") or "")[:200], "password": str(body.get("password") or "")[:200], "code": str(body.get("code") or "")[:40],
                 "remember": "1" if body.get("remember") is True else "", "known": auth.cookie_value(req, KNOWN)[:2000]})
    if said["needs"]:
        return None, {"needs": said["needs"], "error": said.get("error") or ERRORS.get(said["needs"], "")}
    known = str(said.get("known") or "")
    return [("Set-Cookie", auth.cookie(KNOWN, known, DAYS * 86400))] if known and all(c.isalnum() or c in "-_." for c in known) else [], None

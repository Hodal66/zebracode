"""The dashboard's reports: requests, enrolments and income per month, and which pages bring in customers.

GET /api/admin/export?view=reports. It shares that function because Vercel's Hobby plan limits how many there are.
"""
import re
from collections import Counter
from datetime import datetime, timezone

from . import academy_store as store
from . import admin, db, flutterwave
from .calls import KIGALI
from .core import json_response
from .inquiry import PATH_RE

MONTHS = 12
FORM_PAGES = ("/contact/", "/start-a-project/", "/book-a-call/")  # people come here from the page that convinced them
COUNTS = ("requests", "won", "enrolments", "paid", "income")
LANG_RE = re.compile(r"^/(?:fr|sw|rw)(?=/|$)")


def _month(at):
    return f"{at.astimezone(KIGALI):%Y-%m}"


def _first_day(now):
    """The start of the oldest month in the report."""
    now = now.astimezone(KIGALI)
    n = now.year * 12 + now.month - MONTHS
    return datetime(n // 12, n % 12 + 1, 1, tzinfo=KIGALI)


def _path(value):
    """One address for a page in all its languages, or '' if it is not an address of ours."""
    path = LANG_RE.sub("", value or "") if PATH_RE.match(value or "") else ""
    path = path or ("/" if value and PATH_RE.match(value) else "")
    return path if not path or path.endswith("/") else path + "/"


def credited_page(row):
    page, before = _path(row.get("page")), _path(row.get("came_from"))
    if page in FORM_PAGES and before and not before.startswith(("/admin/", "/api/")):
        return before
    return page


def _rows(since):
    db.init()
    store.init()
    if db.use_memory():
        return ([r for r in db._memory if r["created_at"] >= since],
                [r for r in store._regs if r["created_at"] >= since or (r["paid_at"] and r["paid_at"] >= since)])
    return (db._query("SELECT id, created_at, status, page, came_from FROM inquiries WHERE created_at >= %s", (since,)),
            db._query("SELECT inquiry_id, created_at, course_slug, amount, status, test, paid_at FROM academy_registrations "
                      "WHERE created_at >= %s OR paid_at >= %s", (since, since)))


def monthly(now=None):
    now = now or datetime.now(timezone.utc)
    since = _first_day(now)
    tickets, students = _rows(since)
    first = since.year * 12 + since.month - 1
    months = [f"{n // 12}-{n % 12 + 1:02d}" for n in range(first, first + MONTHS)]
    totals, pages = {m: Counter() for m in months}, {}

    def add(at, page, what, n=1):
        month = _month(at)
        if month in totals:
            totals[month][what] += n
            pages.setdefault((month, page), Counter())[what] += n

    enrolled = {s["inquiry_id"] for s in students}  # a registration is also a ticket: count it once
    spam = {t["id"] for t in tickets if t["status"] == "spam"}
    for t in tickets:
        if t["id"] in enrolled or t["id"] in spam:
            continue
        page = credited_page(t)
        add(t["created_at"], page, "requests")
        if t["status"] == "won":
            add(t["created_at"], page, "won")
    for s in students:
        if s["test"]:
            continue
        page, paid = f"/academy/courses/{s['course_slug']}/", s["status"] == "paid" and s["paid_at"]
        if paid or (s["status"] != "cancelled" and s["inquiry_id"] not in spam):
            add(s["created_at"], page, "enrolments")
        if paid:
            add(s["paid_at"], page, "paid")
            add(s["paid_at"], page, "income", s["amount"] or 0)
    return {"currency": flutterwave.CURRENCY,
            "months": [{"month": m, **{c: totals[m][c] for c in COUNTS}} for m in months],
            "pages": [{"month": m, "page": p, **{c: n[c] for c in COUNTS}} for (m, p), n in sorted(pages.items())]}


def handle(req):
    if req.query.get("view") == "visitors":
        from . import visits
        return visits.dashboard(req)
    if req.query.get("view") != "reports":
        return admin.export(req)
    ok, err = admin._authed(req)
    if not ok:
        return err
    if req.method != "GET":
        return json_response(405, {"ok": False}, [("Allow", "GET")])
    try:
        return json_response(200, {"ok": True, **monthly()})
    except Exception as exc:  # noqa: BLE001
        print("reports failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": "Database error. Is Neon connected?"})

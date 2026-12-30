"""The bookings calendar on the dashboard: calls booked on the website and on Cal.com, together."""
import re
from datetime import datetime, timedelta, timezone

from . import calcom, calls, db
from .core import json_response
from .tickets import ticket_id

NEXT = 3  # how many upcoming bookings are listed


def _site(row, connected):
    return {"source": "site", "at": row["call_at"], "end": row["call_at"] + timedelta(minutes=calls.MINUTES), "name": row["name"],
            "text": "Free call", "id": row["id"], "ticket": ticket_id(row["id"]),
            # Offered for upcoming calls only: Cal.com emails the customer when a booking is added.
            "missing": connected and not row.get("cal_uid") and row["call_at"] > datetime.now(timezone.utc)}


def _cal(b):
    return {"source": "cal", "at": b["start"], "end": b["end"], "name": b["name"] + (f" and {b['others']} more" if b["others"] else ""),
            "text": b["title"], "url": f"https://app.cal.com/booking/{b['uid']}", "pending": b["status"] != "accepted"}


def _between(start, end, connected, read=True):
    """(bookings, problem). Our own calls are always listed, also when Cal.com cannot be read."""
    problem, theirs = "", []
    if connected and read:
        try:
            theirs = calcom.bookings(start, end)  # first, because it also updates our own calls
        except calcom.CalError as exc:
            problem = str(exc)
    rows = db.calls_between(start, end)
    known, tickets = {r.get("cal_uid") for r in rows}, {ticket_id(r["id"]) for r in rows}
    items = [_site(r, connected) for r in rows] + [_cal(b) for b in theirs if b["uid"] not in known and b["ticket"] not in tickets]
    return sorted(items, key=lambda i: i["at"]), problem


def calendar(req):
    """GET /api/admin/inquiries?view=calendar&month=2027-01. The caller has checked the session."""
    now = datetime.now(timezone.utc)
    month = req.query.get("month", "")
    if not re.match(r"^20\d\d-(0[1-9]|1[0-2])$", month):
        month = f"{now.astimezone(calls.KIGALI):%Y-%m}"
    y, m = int(month[:4]), int(month[5:])
    start = datetime(y, m, 1, tzinfo=calls.KIGALI)
    end = datetime(y + m // 12, m % 12 + 1, 1, tzinfo=calls.KIGALI)
    connected = bool(calcom.connection())
    items, problem = _between(start, end, connected)
    coming, other = _between(now, now + timedelta(days=60), connected, read=not problem)
    return json_response(200, {"ok": True, "month": month, "today": f"{now.astimezone(calls.KIGALI):%Y-%m-%d}", "items": items,
                               "next": coming[:NEXT], "connected": connected, "problem": problem or other})


def add_to_cal(inquiry_id):
    """Put a website call on Cal.com by hand, for calls booked before it was connected or while it was down."""
    row = db.get_inquiry(inquiry_id)
    if not row or not row.get("call_at") or row["status"] in db.CALL_FREED or row["call_at"] < datetime.now(timezone.utc):
        return json_response(404, {"ok": False, "error": "This call is no longer coming up."})
    problem = "" if row.get("cal_uid") else calcom.add_call(row, calls.MINUTES)
    return json_response(502, {"ok": False, "error": f"Not added. {problem}."}) if problem else json_response(200, {"ok": True})

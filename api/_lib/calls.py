"""Free calls: which times visitors can book. Change the opening hours here.

A booked call is an ordinary ticket (source "call") with a ``call_at`` time, so it gets the same
emails, assignment, Telegram alert and dashboard as every other request. One call per time.
"""
from datetime import datetime, timedelta, timezone

from . import calcom, db
from .core import json_response
from .messages import METHOD_NOT_ALLOWED

KIGALI = timezone(timedelta(hours=2))  # Rwanda has no daylight saving time

WEEKDAYS = (0, 1, 2, 3, 4)  # 0 is Monday
OPEN_HOUR, CLOSE_HOUR = 9, 17
MINUTES = 30
NOTICE = timedelta(hours=3)  # so nobody is surprised by a call that starts right now
DAYS_AHEAD = 30
# Rwanda's public holidays. The first list repeats every year (month, day). The second holds single dates:
# holidays that move, and the working day off when a holiday falls on a weekend. Add your own days off here,
# and add Eid once it is announced.
HOLIDAYS = {(1, 1), (1, 2), (2, 1), (4, 7), (5, 1), (7, 1), (7, 4), (8, 15), (12, 25), (12, 26)}
CLOSED_DATES = {"2027-01-04", "2027-03-26", "2027-03-29", "2027-05-03", "2027-07-05", "2027-08-06", "2027-08-16", "2027-12-27"}


def closed(day):
    return day.weekday() not in WEEKDAYS or (day.month, day.day) in HOLIDAYS or day.isoformat() in CLOSED_DATES


def open_times(now=None):
    """Every time that could be booked from now on, as UTC datetimes, whether or not it is taken."""
    now = now or datetime.now(timezone.utc)
    today = now.astimezone(KIGALI).date()
    out = []
    for n in range(DAYS_AHEAD + 1):
        day = today + timedelta(days=n)
        if closed(day):
            continue
        t = datetime(day.year, day.month, day.day, OPEN_HOUR, tzinfo=KIGALI)
        end = t.replace(hour=CLOSE_HOUR)
        while t < end:
            if t >= now + NOTICE:
                out.append(t.astimezone(timezone.utc))
            t += timedelta(minutes=MINUTES)
    return out


def clashes(t, busy):
    """Does a call at this time overlap one of the busy periods?"""
    return any(start < t + timedelta(minutes=MINUTES) and end > t for start, end in busy)


def parse_time(text, now=None):
    """The UTC time for "2027-01-04T09:00" (Kigali time), or None if it is not a time we offer."""
    try:
        t = datetime.strptime(str(text or ""), "%Y-%m-%dT%H:%M").replace(tzinfo=KIGALI).astimezone(timezone.utc)
    except ValueError:
        return None
    return t if t in open_times(now) else None


def spoken(call_at):
    """'Monday 4 January 2027 at 09:00 (Kigali time)' for emails and alerts, or ''."""
    if not call_at:
        return ""
    t = call_at.astimezone(KIGALI)
    return f"{t:%A} {t.day} {t:%B %Y} at {t:%H:%M} (Kigali time)"


def handle(req):
    """GET /api/calls - the free times, grouped by day, in Kigali time."""
    if req.method != "GET":
        return json_response(405, {"ok": False, "error": METHOD_NOT_ALLOWED}, [("Allow", "GET")])
    busy = calcom.busy()  # first: it also updates calls that were moved or cancelled on Cal.com
    try:
        taken = db.booked_calls()
    except Exception as exc:  # noqa: BLE001
        print("call times failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False})
    days = {}
    for t in open_times():
        if t not in taken and not clashes(t, busy):
            local = t.astimezone(KIGALI)
            days.setdefault(local.date().isoformat(), []).append(f"{local:%H:%M}")
    return json_response(200, {"ok": True, "days": days})

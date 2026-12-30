"""Cal.com: free calls booked on the website and bookings made on Cal.com share one calendar.

- A call booked on the website is also created on Cal.com, under the event type chosen in the dashboard.
- A live Cal.com booking takes its time off the website.
- Marking a call Lost or Spam, or deleting it, cancels it on Cal.com. Cancelling or moving it on Cal.com is
  copied to the ticket the next time bookings are read (see _reconcile).

Docs: https://cal.com/docs/api-reference/v2/introduction. Each endpoint has its own API version.
"""
import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlencode

from . import auth, db, integrations
from .core import json_response
from .tickets import ticket_id

NAME = "calcom"
API = "https://api.cal.com/v2"
LIST_V, WRITE_V, TYPES_V = "2026-05-01", "2026-02-25", "2026-06-12"
LIVE = ("accepted", "pending", "awaiting_host")
WINDOW = timedelta(days=120)  # how far ahead bookings are read
CACHE_SECONDS = 60  # Cal.com allows 120 requests a minute
MAX_PAGES = 10
KEY_RE = re.compile(r"^cal_[A-Za-z0-9_-]{8,200}$")
TICKET_KEY = "zebracode_ticket"  # in the metadata of bookings this site made

_cache = {}


class CalError(RuntimeError):
    """The message is safe to show and log: it never holds the key or customer details."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def forget():
    _cache.clear()


# ---------- HTTP
def _http(key, method, path, version, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": f"Bearer {key}", "cal-api-version": version, "Content-Type": "application/json",
        "Accept": "application/json", "User-Agent": "website-bookings/1.0"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


def _call(key, method, path, version, payload=None):
    try:
        out = _http(key, method, path, version, payload)
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            raise CalError("Cal.com does not accept the saved key. It may have expired", exc.code) from None
        raise CalError(f"Cal.com answered with error {exc.code}", exc.code) from None
    except Exception as exc:  # noqa: BLE001
        raise CalError(f"Cal.com could not be reached ({type(exc).__name__})") from None
    if not isinstance(out, dict) or out.get("status") == "error":
        raise CalError("Cal.com could not do this")
    return out


def _time(text):
    return datetime.fromisoformat(str(text).replace("Z", "+00:00")).astimezone(timezone.utc)


def _booking(b):
    people = [str(a.get("name") or a.get("email") or "") for a in b.get("attendees") or []]
    return {"uid": b["uid"], "start": _time(b["start"]), "end": _time(b["end"]), "status": b.get("status"),
            "name": (people[0] if people else "") or "Cal.com booking", "others": max(0, len(people) - 1),
            "title": str((b.get("eventType") or {}).get("slug") or b.get("title") or ""),
            "ticket": (b.get("metadata") or {}).get(TICKET_KEY),
            "from": b.get("rescheduledFromUid"), "to": b.get("rescheduledToUid")}


def _list(key, start, end):
    """Every booking in the period, cancelled ones too."""
    query = {"afterStart": f"{start:%Y-%m-%dT%H:%M:%S.000Z}", "beforeEnd": f"{end:%Y-%m-%dT%H:%M:%S.000Z}", "limit": 100}
    out = []
    for _ in range(MAX_PAGES):
        got = _call(key, "GET", "/bookings?" + urlencode(query), LIST_V)
        out += [_booking(b) for b in got.get("data") or [] if b.get("uid") and b.get("start") and b.get("end")]
        cursor = (got.get("pagination") or {}).get("nextCursor")
        if not cursor:
            break
        query["cursor"] = cursor
    return out


def _event_types(key):
    who = _call(key, "GET", "/me", WRITE_V).get("data") or {}
    name = str(who.get("username") or "")
    got = _call(key, "GET", "/event-types" + (f"?username={quote(name, safe='')}" if name else ""), TYPES_V).get("data")
    types = [{"id": t["id"], "title": str(t.get("title") or t.get("slug") or t["id"]), "minutes": t.get("lengthInMinutes"),
              "options": t.get("lengthInMinutesOptions") or [], "url": t.get("bookingUrl") or ""}
             for t in got or [] if isinstance(t, dict) and isinstance(t.get("id"), int)]
    return name, types


# ---------- reading bookings
def connection():
    return integrations.load(NAME)[0]


def _reconcile(bookings, now):
    """Copy what happened on Cal.com to our own upcoming calls: moved, cancelled, or created without us noticing."""
    by_uid = {b["uid"]: b for b in bookings}
    after = {b["from"]: b for b in bookings if b["from"]}
    ours = {b["ticket"]: b for b in bookings if b["ticket"] and b["status"] in LIVE}
    for row in db.calls_between(now, now + WINDOW):
        uid = row.get("cal_uid")
        if not uid:
            if ticket_id(row["id"]) in ours:  # created, but the reply never reached us
                db.set_call(row["id"], row["call_at"], ours[ticket_id(row["id"])]["uid"])
            continue
        b, moved = by_uid.get(uid), False
        while b and b["status"] not in LIVE and b["uid"] in after:
            b, moved = after[b["uid"]], True
        if not b:
            continue
        try:
            if b["status"] in LIVE:
                if moved or b["start"] != row["call_at"]:
                    db.set_call(row["id"], b["start"], b["uid"])
            elif not b["to"] and row["status"] in ("new", "in_progress"):
                notes = (row["notes"] + "\n" if row["notes"] else "") + "Cancelled on Cal.com."
                db.update_inquiry(row["id"], status="lost", notes=notes)
        except db.TimeTaken:
            print("cal.com moved a call to a time that is taken:", ticket_id(row["id"]))


def bookings(start=None, end=None, fresh=False):
    """Live Cal.com bookings, [] when not connected. Raises CalError. Without a period: from this month on."""
    conn = connection()
    if not conn:
        return []
    now = datetime.now(timezone.utc)
    first = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    if start and (start < first or end > now + WINDOW):
        return [b for b in _list(conn["key"], start - timedelta(days=1), end + timedelta(days=1))
                if b["status"] in LIVE and b["end"] > start and b["start"] < end]
    if fresh or not _cache or time.monotonic() - _cache["at"] > CACHE_SECONDS:
        found = _list(conn["key"], first, now + WINDOW)
        _reconcile(found, now)
        _cache.update(at=time.monotonic(), items=found)
    return [b for b in _cache["items"] if b["status"] in LIVE and (not start or (b["end"] > start and b["start"] < end))]


def busy(fresh=False):
    """[(start, end)] taken on Cal.com. If Cal.com is down, visitors can still book: a customer matters more."""
    try:
        return [(b["start"], b["end"]) for b in bookings(fresh=fresh)]
    except Exception as exc:  # noqa: BLE001
        print("cal.com bookings not read:", exc if isinstance(exc, CalError) else type(exc).__name__)
        return []


# ---------- writing bookings
def _phone(text):
    """International format, or '' if we cannot be sure. Local Rwandan numbers get +250."""
    digits = re.sub(r"\D", "", text or "")
    if str(text or "").strip().startswith("+"):
        return "+" + digits
    if digits.startswith("00"):
        return "+" + digits[2:]
    if len(digits) == 10 and digits.startswith("07"):
        return "+25" + digits
    return "+" + digits if len(digits) == 12 and digits.startswith("250") else ""


def add_call(row, minutes):
    """Put a call booked on the website on Cal.com. Returns '' or, in words, why it is not there."""
    conn = connection()
    if not conn or not row.get("call_at"):
        return "Cal.com is not connected"
    if not conn.get("event_type"):
        return "No Cal.com event type is chosen"
    phone = _phone(row["phone"])
    body = {"eventTypeId": conn["event_type"], "start": f"{row['call_at'].astimezone(timezone.utc):%Y-%m-%dT%H:%M:%SZ}",
            "attendee": {"name": row["name"], "email": row["email"], "timeZone": "Africa/Kigali", "language": "en",
                         **({"phoneNumber": phone} if phone else {})},
            "metadata": {TICKET_KEY: ticket_id(row["id"])},
            # The website has already promised this time to the customer, so it must land on Cal.com as well.
            "allowConflicts": True, "allowBookingOutOfBounds": True, "skipBookingLimits": True}
    if minutes in (conn.get("options") or []):
        body["lengthInMinutes"] = minutes
    try:
        try:
            made = _call(conn["key"], "POST", "/bookings", WRITE_V, body)
        except CalError as exc:
            if exc.status != 400 or not phone:
                raise
            # Event types where Cal.com asks the customer for a number want it as the location too.
            made = _call(conn["key"], "POST", "/bookings", WRITE_V, {**body, "location": {"type": "attendeePhone", "phone": phone}})
        db.set_call(row["id"], row["call_at"], made["data"]["uid"])
        return ""
    except CalError as exc:
        print("call not added to cal.com:", exc)
        return str(exc)
    except Exception as exc:  # noqa: BLE001
        print("call not added to cal.com:", type(exc).__name__)
        return "Cal.com sent an unexpected answer"
    finally:
        forget()


def cancel_call(row):
    """Cancel an upcoming call on Cal.com. Returns '' or, in words, why it is still there."""
    if not row.get("cal_uid") or not row.get("call_at") or row["call_at"] < datetime.now(timezone.utc):
        return ""
    conn = connection()
    if not conn:
        return "Cal.com is not connected"
    try:
        _call(conn["key"], "POST", f"/bookings/{quote(row['cal_uid'], safe='')}/cancel", WRITE_V,
              {"cancellationReason": "Cancelled by ZEBRACODE"})
        db.set_call(row["id"], row["call_at"], "")
        return ""
    except CalError as exc:
        print("call not cancelled on cal.com:", exc)
        return str(exc)
    finally:
        forget()


# ---------- dashboard
def _state():
    conn, saved = integrations.load(NAME)
    out = {"ok": True, "connected": bool(conn), "unreadable": saved and not conn}
    if conn:
        out.update(username=conn.get("username"), key_end=conn["key"][-4:], event_type=conn.get("event_type"), event_types=[], problem="")
        try:
            out["event_types"] = _event_types(conn["key"])[1]
        except CalError as exc:
            out["problem"] = str(exc)
    return out


def _choose(conn, types, wanted, minutes):
    """Remember the event type; without a wish, keep the old one or take the first of the right length."""
    ids = {t["id"]: t for t in types}
    fits = [t["id"] for t in types if t["minutes"] == minutes or minutes in t["options"]]
    pick = ids.get(wanted) or ids.get(conn.get("event_type")) or ids.get(fits[0] if fits else None)
    return {**conn, "event_type": pick and pick["id"], "options": pick["options"] if pick else []}


def admin(req, minutes):
    """GET the connection; POST {key} connects; PATCH {event_type}; DELETE disconnects. The caller checked the session."""
    if req.method == "GET":
        return json_response(200, _state())
    if req.method not in ("POST", "PATCH", "DELETE"):
        return json_response(405, {"ok": False}, [("Allow", "GET, POST, PATCH, DELETE")])
    if not auth.same_origin_json(req):
        return json_response(400, {"ok": False, "error": "Bad request"})
    try:
        b = req.json()
    except ValueError:
        return json_response(400, {"ok": False, "error": "Bad request"})
    forget()
    if req.method == "DELETE":
        integrations.remove(NAME)
        return json_response(200, _state())
    conn = connection() or {}
    if req.method == "POST":
        key = str(b.get("key") or "").strip()
        if not KEY_RE.match(key):
            return _bad_key("Paste the API key from Cal.com. It starts with cal_.")
        conn = {**conn, "key": key}
    elif not conn:
        return json_response(409, {"ok": False, "error": "Cal.com is not connected."})
    try:
        username, types = _event_types(conn["key"])
    except CalError as exc:
        if req.method == "POST" and exc.status in (401, 403):
            return _bad_key("Cal.com does not accept this key. Create a new one and copy it again.")
        return json_response(502, {"ok": False, "error": f"Nothing was saved. {exc}."})
    wanted = b.get("event_type") if req.method == "PATCH" else None
    if req.method == "PATCH" and wanted not in [t["id"] for t in types]:
        return json_response(422, {"ok": False, "error": "This event type no longer exists on Cal.com."})
    integrations.save(NAME, {**_choose(conn, types, wanted, minutes), "username": username})
    return json_response(200, _state())


def _bad_key(text):
    return json_response(422, {"ok": False, "error": "Please fix the highlighted fields.", "errors": {"key": text}})

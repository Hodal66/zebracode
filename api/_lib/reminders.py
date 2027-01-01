"""Automatic reminder emails. Vercel runs ``run()`` every half hour from 07:00 to 18:00 Kigali time
(api/reminders.py, "schedules" in vercel.json).

- Calls: the customer the day before, and the customer and the assigned team member about an hour before.
- Courses: every student once, in the last 3 days before the start date.
- Tickets: every working morning each team member gets one list of their requests that are still New after a day.

Each email has a key in the ``reminders`` table that is taken before sending, so two runs at the same moment, or
a run that Vercel repeats, never send it twice. The team switches each kind on or off in the dashboard.
"""
import hashlib
import os
import threading
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone

from . import academy, academy_store, auth, calcom, calls, db, integrations, payments
from .core import json_response
from .ticket_emails import ADMIN_URL, KEEP_ID, SIGNATURE, _one_line, _send
from .tickets import team, ticket_id

KINDS = ("calls", "courses", "tickets")  # each can be switched off in the dashboard
NAME = "reminders"  # where the switches are kept, see integrations.py

DAY_BEFORE = timedelta(hours=24)
LATE_BOOKING = timedelta(hours=36)  # booked this close to the call: the confirmation is reminder enough
HOUR_BEFORE = timedelta(minutes=100)  # runs are up to 45 minutes apart, so this arrives 55 to 100 minutes ahead
COURSE_DAYS = 3
TICKET_WAIT = timedelta(hours=24)
TICKET_DAYS = 14  # older ones are only counted, so a forgotten ticket does not stay on the list forever
DAY_STARTS, DAY_ENDS = 9, 18  # Kigali time, for everything except calls
MAX_COURSE_EMAILS = 30  # in 24 hours: Resend's free plan allows 100 a day, shared with tickets and the newsletter
MAX_TRIES = 5
PAUSE = 0.5  # seconds between emails, for Resend's limit per second
KEEP_DAYS = 120  # how long the record of a sent reminder is kept

SCHEMA = """CREATE TABLE IF NOT EXISTS reminders (
    key   TEXT PRIMARY KEY,
    kind  TEXT NOT NULL,
    state TEXT NOT NULL,
    tries INTEGER NOT NULL DEFAULT 1,
    at    TIMESTAMPTZ NOT NULL
)"""

_memory = {}
_lock = threading.Lock()
_ready = False


class Stop(Exception):
    """The email service has had enough for now; the next run goes on."""


# ---------- storage
def reset_memory():
    """Test helper."""
    _memory.clear()


def init():
    global _ready
    if db.use_memory() or _ready:
        return
    db._query(SCHEMA, fetch="none")
    _ready = True


def _claim(key, kind, now):
    """Take a reminder. False if it was sent, is being sent, or failed too often."""
    init()
    if db.use_memory():
        with _lock:
            row = _memory.get(key)
            if row and (row["state"] != "failed" or row["tries"] >= MAX_TRIES):
                return False
            _memory[key] = {"kind": kind, "state": "sending", "tries": row["tries"] + 1 if row else 1, "at": now}
            return True
    return db._query("""INSERT INTO reminders AS r (key, kind, state, at) VALUES (%s, %s, 'sending', %s)
                        ON CONFLICT (key) DO UPDATE SET state = 'sending', tries = r.tries + 1, at = EXCLUDED.at
                        WHERE r.state = 'failed' AND r.tries < %s RETURNING key""", (key, kind, now, MAX_TRIES), fetch="one") is not None


def _finish(key, state, refund=False):
    """``refund``: it was not this email's fault, so the try does not count."""
    if db.use_memory():
        with _lock:
            _memory[key].update(state=state, tries=_memory[key]["tries"] - refund)
        return
    db._query("UPDATE reminders SET state = %s, tries = tries - %s WHERE key = %s", (state, int(refund), key), fetch="none")


def _sent_since(when, kind=None):
    init()
    if db.use_memory():
        return sum(1 for r in _memory.values() if r["state"] == "sent" and r["at"] > when and kind in (None, r["kind"]))
    return db._query("SELECT count(*)::int AS n FROM reminders WHERE state = 'sent' AND at > %s AND (%s::text IS NULL OR kind = %s)",
                     (when, kind, kind), fetch="one")["n"]


def _checked(now=None):
    """When the reminders last ran, or None. With a time: remember it, and forget old records."""
    init()
    if db.use_memory():
        if now:
            _memory["last-run"] = {"kind": "run", "state": "run", "tries": 1, "at": now}
        return _memory.get("last-run", {}).get("at")
    if now:
        db._query("""INSERT INTO reminders (key, kind, state, at) VALUES ('last-run', 'run', 'run', %s)
                     ON CONFLICT (key) DO UPDATE SET at = EXCLUDED.at""", (now,), fetch="none")
        db._query("DELETE FROM reminders WHERE at < %s", (now - timedelta(days=KEEP_DAYS),), fetch="none")
        return now
    row = db._query("SELECT at FROM reminders WHERE key = 'last-run'", fetch="one")
    return row and row["at"]


def switches():
    """{kind: on}. Everything is on until someone switches it off."""
    saved = integrations.load(NAME)[0] or {}
    return {k: saved.get(k) is not False for k in KINDS}


# ---------- sending
def ready():
    """Can emails to customers go out from here? Previews share the live database but must never write to customers."""
    sender = os.environ.get("NOTIFY_FROM") or ""
    return (bool(os.environ.get("RESEND_API_KEY")) and bool(sender) and "@resend.dev" not in sender.lower()
            and os.environ.get("VERCEL_ENV", "production") == "production")


def _deliver(now, key, kind, *args, **kwargs):
    """Send one email once. Returns whether it went out now."""
    if not _claim(key, kind, now):
        return False
    result = _send(f"{kind} reminder", *args, **kwargs)
    busy = "429" in result["reason"]
    _finish(key, "sent" if result["sent"] else "failed", refund=busy)
    if busy:
        raise Stop
    time.sleep(PAUSE)
    return result["sent"]


def _call_day(row, now):
    tid = ticket_id(row["id"])
    return _deliver(now, f"call-day-{row['id']}-{row['call_at']:%Y%m%d%H%M}", "calls", row["email"], f"Reminder: your free call with us #{tid}", [
        f"Dear {_one_line(row['name'])},",
        f"This is a reminder of your free call with us on {calls.spoken(row['call_at'])}. "
        f"We will call you on {_one_line(row['phone'])}, by phone or WhatsApp.",
        "If you need to change or cancel it, reply to this email.", KEEP_ID, SIGNATURE])


def _call_hour(row, now):
    tid, at = ticket_id(row["id"]), f"{row['call_at']:%Y%m%d%H%M}"
    sent = _deliver(now, f"call-hour-{row['id']}-{at}", "calls", row["email"], f"Your free call is coming up #{tid}", [
        f"Dear {_one_line(row['name'])},",
        f"Your free call with us is on {calls.spoken(row['call_at'])}. We will call you on {_one_line(row['phone'])}, by phone or WhatsApp.",
        "If you can no longer make it, reply to this email.", SIGNATURE])
    member = team().get(row.get("assigned_to") or "")
    if member:
        facts = [("Name", row["name"]), ("Phone", row["phone"]), ("Email", row["email"]), ("Company", row.get("company")), ("Subject", row.get("service"))]
        sent += _deliver(now, f"call-team-{row['id']}-{at}", "calls", member, f"You have a call soon: ticket #{tid}", [
            f"Hello {row['assigned_to']},", f"You have a free call with a customer on {calls.spoken(row['call_at'])}.",
            "\n".join(f"{k}: {_one_line(v)}" for k, v in facts if v), f"Open the dashboard: {ADMIN_URL}#{tid}",
        ], str(row.get("message") or "").strip(), reply_to=row["email"])
    return sent


def remind_calls(now):
    calcom.busy(fresh=True)  # first: it also updates calls that were moved or cancelled on Cal.com
    n = 0
    for row in db.calls_between(now, now + DAY_BEFORE):
        if row["call_at"] - now <= HOUR_BEFORE:
            n += _call_hour(row, now)
        elif row["call_at"] - row["created_at"] > LATE_BOOKING:
            n += _call_day(row, now)
    return n


def _spoken_date(d):
    return f"{d:%A} {d.day} {d:%B %Y}"


def _course_email(reg, course, start, direct):
    """(subject, paragraphs) for one student."""
    tid, name = ticket_id(reg["inquiry_id"]), _one_line(reg["course_name"])
    facts = [("Start", _spoken_date(start)), ("Schedule", course["schedule"]), ("Duration", course["duration"]), ("Format", course["format"])]
    body = [f"Dear {_one_line(reg['name'])},", f"This is a reminder that the {name} course starts on {_spoken_date(start)}.",
            "\n".join(f"{k}: {_one_line(v)}" for k, v in facts if v)]
    if reg["amount"] and reg["status"] in ("unpaid", "pending", "failed"):
        path = f"{'' if reg['lang'] == 'en' else '/' + reg['lang']}/academy/courses/{reg['course_slug']}/?tx_ref={reg['tx_ref']}"
        how = f" You can see how to pay, and tell us when you have paid, here:\nhttps://zebracode.app{path}" if direct else " Reply to this email and we will help you pay."
        body.append(f"We have not received your fee of {academy._money(reg['amount'])} yet.{how}")
    return f"Reminder: {name} starts on {_spoken_date(start)} #{tid}", body + [
        "If you have a question or can no longer come, reply to this email.", KEEP_ID, SIGNATURE]


def remind_courses(now):
    today = now.astimezone(calls.KIGALI).date()
    starting = {}
    for c in academy.all_courses():
        start = c["start_date"] and date.fromisoformat(c["start_date"])
        if start and c["status"] not in academy.GONE and 0 < (start - today).days <= COURSE_DAYS:
            starting[c["slug"]] = (c, start)
    if not starting:
        return 0
    students = {}
    for reg in academy_store.registrations_for(list(starting)):
        if reg["status"] in ("cancelled", "refunded") or now - reg["created_at"] < TICKET_WAIT:  # just registered: they know
            continue
        ticket = db.get_inquiry(reg["inquiry_id"])
        if ticket and ticket["status"] in ("lost", "spam"):
            continue
        who = (reg["course_slug"], reg["email"])  # someone who registered twice gets one email, about the paid one if any
        if who not in students or (reg["status"] == "paid" and students[who]["status"] != "paid"):
            students[who] = reg
    direct = bool(payments.methods(visible_only=True))
    room, n = MAX_COURSE_EMAILS - _sent_since(now - timedelta(days=1), "courses"), 0
    for (slug, email), reg in sorted(students.items(), key=lambda s: starting[s[0][0]][1]):  # the first to start go first
        if n >= room:
            print("course reminders: daily limit reached, the rest follow later")
            break
        course, start = starting[slug]
        who = hashlib.sha256(email.encode()).hexdigest()[:16]
        subject, body = _course_email(reg, course, start, direct)
        n += _deliver(now, f"course-{slug}-{start.isoformat()}-{who}", "courses", email, subject, body)
    return n


def _age(row, now):
    days = (now - row["created_at"]).days
    return "1 day ago" if days == 1 else f"{days} days ago"


def remind_tickets(now):
    today = now.astimezone(calls.KIGALI).date()
    if calls.closed(today):
        return 0
    people, lists = team(), {}
    for row in db.list_inquiries(status="new", limit=1000):
        # Calls and enrolments have their own follow-up, and stay New without anybody waiting for an answer.
        if row["source"] not in ("call", "academy") and now - row["created_at"] >= TICKET_WAIT:
            name = row.get("assigned_to") or ""
            lists.setdefault(name if people.get(name) else "", []).append(row)
    n = 0
    for name, rows in sorted(lists.items()):
        to = people.get(name) or os.environ.get("NOTIFY_EMAIL")
        waiting = sorted((r for r in rows if now - r["created_at"] < timedelta(days=TICKET_DAYS)), key=lambda r: r["created_at"])
        if not to or not waiting:
            continue
        one, older = len(waiting) == 1, len(rows) - len(waiting)
        items = [f"#{ticket_id(r['id'])} from {_one_line(r['name'])}, {_age(r, now)}\n"
                 f"{_one_line(r.get('service') or r.get('project_type') or r.get('message'))[:100]}\n{ADMIN_URL}#{ticket_id(r['id'])}" for r in waiting[:20]]
        more = [f"And {len(waiting) - 20} more in the dashboard."] if len(waiting) > 20 else []
        more += [f"The dashboard also has {older} older request{'' if older == 1 else 's'} marked New."] if older else []
        n += _deliver(now, f"tickets-{today.isoformat()}-{hashlib.sha256(name.encode()).hexdigest()[:16]}", "tickets", to,
                      "1 request is waiting for an answer" if one else f"{len(waiting)} requests are waiting for an answer", [
                          f"Hello {name}," if name else "Hello,",
                          ("This request is" if one else "These requests are") + " still marked New" + (":" if name else ", and nobody is assigned:"),
                          *items, *more,
                          "Have you already answered? Change the status to In progress in the dashboard and it leaves this list."])
    return n


def run(now=None):
    """Send what is due. Returns {kind: how many}. One kind failing must not hold up the others."""
    if not db.configured() or not ready():
        print("reminders: email is not set up here, nothing sent")
        return {}
    now = now or datetime.now(timezone.utc)
    on, hour, out = switches(), now.astimezone(calls.KIGALI).hour, {}
    for kind, fn in (("calls", remind_calls), ("tickets", remind_tickets), ("courses", remind_courses)):
        if not on[kind] or (kind != "calls" and not DAY_STARTS <= hour < DAY_ENDS):
            continue
        try:
            out[kind] = int(fn(now))
        except Stop:
            print("reminders: the email service is at its limit, going on next time")
            break
        except Exception as exc:  # noqa: BLE001
            print(f"{kind} reminders failed:", type(exc).__name__)
    _checked(now)
    return out


def _academy_opens():
    address = academy.portal_url()
    if not address.startswith("https://"):
        return True  # nothing to watch
    try:
        ask = urllib.request.Request(address + "/signin", headers={"User-Agent": "zebracode-watch/1.0"})
        with urllib.request.urlopen(ask, timeout=20) as r:
            return r.status == 200
    except (OSError, ValueError):
        return False


def watch_academy(now=None):
    """Tell the office once a day when students can't open the academy. It can't tell anybody itself when it does not start."""
    now = now or datetime.now(timezone.utc)
    if not db.configured() or not ready() or not os.environ.get("NOTIFY_EMAIL") or _academy_opens():
        return False
    time.sleep(PAUSE * 20)
    if _academy_opens():  # it was only a moment
        return False
    print("the academy does not open")
    address = academy.portal_url()
    try:
        return _deliver(now, f"academy-{now.astimezone(calls.KIGALI).date().isoformat()}", "academy", os.environ["NOTIFY_EMAIL"], "The academy does not open", [
            "Hello,", f"The website tried to open {address}/signin twice, and it did not work. Students can't study at the moment.",
            "Open the address yourself. If it does not open, go to the academy's project in Vercel, choose Deployments, and press Instant Rollback on the last version that worked.",
            "You get this email at most once a day.", SIGNATURE])
    except Stop:
        return False


def scheduled(req):
    """What Vercel's scheduler calls. The function has no public address; the header check is a second lock."""
    if req.method != "POST" or req.headers.get("ce-type") != "com.vercel.schedule.v1beta":
        return json_response(404, {"ok": False})
    sent = run()
    print("reminders sent:", sent)
    try:
        watch_academy()
    except Exception as exc:  # noqa: BLE001 - it must not hold up the newsletter
        print("watching the academy failed:", type(exc).__name__)
    try:
        from . import visits
        visits.clean_up()
    except Exception as exc:  # noqa: BLE001 - the same
        print("deleting old visits failed:", type(exc).__name__)
    try:
        from . import newsletter_send  # the rest of a long newsletter, after the reminders
    except ImportError:
        newsletter_send = None
    if newsletter_send:
        newsletter_send.daily()
    return json_response(200, {"ok": True, "sent": sent})


# ---------- dashboard
def admin(req):
    """GET the switches; PATCH {kind: bool} changes them. The caller has checked the session."""
    if req.method == "PATCH":
        if not auth.same_origin_json(req):
            return json_response(400, {"ok": False, "error": "Bad request"})
        try:
            b = req.json()
        except ValueError:
            b = {}
        if not b or any(k not in KINDS or not isinstance(v, bool) for k, v in b.items()):
            return json_response(422, {"ok": False, "error": "Nothing to update"})
        integrations.save(NAME, {**switches(), **b})
    elif req.method != "GET":
        return json_response(405, {"ok": False}, [("Allow", "GET, PATCH")])
    month = datetime.now(timezone.utc) - timedelta(days=30)
    return json_response(200, {"ok": True, "on": switches(), "sent": {k: _sent_since(month, k) for k in KINDS},
                               "checked": _checked(), "ready": ready()})

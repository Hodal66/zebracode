"""Newsletters written in the dashboard, and who has been sent each one.

``newsletters.status``: draft -> sending -> sent, or stopped (which can go on again). One at a time may be sending.
``newsletter_sends`` holds one row per person, so nobody gets an issue twice: ``sending`` is claimed but not
known to have gone out, then ``sent`` or ``failed``. The rows are deleted a few days after an issue is finished.
"""
import threading
from datetime import datetime, timedelta, timezone

from . import db, subscribers

LEASE_SECONDS = 120
SCHEMA = [
    """CREATE TABLE IF NOT EXISTS newsletters (
        id          SERIAL PRIMARY KEY,
        subject     TEXT NOT NULL,
        body        TEXT NOT NULL,
        audience    TEXT NOT NULL DEFAULT '',
        status      TEXT NOT NULL DEFAULT 'draft',
        sent        INTEGER NOT NULL DEFAULT 0,
        failed      INTEGER NOT NULL DEFAULT 0,
        problem     TEXT NOT NULL DEFAULT '',
        updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
        started_at  TIMESTAMPTZ,
        finished_at TIMESTAMPTZ,
        busy_until  TIMESTAMPTZ,
        hold_until  TIMESTAMPTZ
    )""",
    "CREATE UNIQUE INDEX IF NOT EXISTS newsletters_one_sending ON newsletters ((status)) WHERE status = 'sending'",
    """CREATE TABLE IF NOT EXISTS newsletter_sends (
        newsletter_id INTEGER NOT NULL REFERENCES newsletters(id) ON DELETE CASCADE,
        subscriber_id INTEGER NOT NULL,
        state         TEXT NOT NULL DEFAULT 'sending',
        at            TIMESTAMPTZ NOT NULL DEFAULT now(),
        PRIMARY KEY (newsletter_id, subscriber_id)
    )""",
]
# Who still has to get issue n: confirmed before it was started, in its language if it has one, and not claimed yet.
WAITING = """FROM subscribers s, newsletters n WHERE n.id = %s AND s.status = 'confirmed' AND (n.audience = '' OR s.lang = n.audience)
             AND s.confirmed_at <= coalesce(n.started_at, now())
             AND NOT EXISTS (SELECT 1 FROM newsletter_sends x WHERE x.newsletter_id = n.id AND x.subscriber_id = s.id)"""

_items, _sends = [], {}   # test-only memory store: newsletters, and {(newsletter, subscriber): {state, at}}
_lock = threading.RLock()
_ready = False


def _now():
    return datetime.now(timezone.utc)


def reset_memory():
    """Test helper."""
    _items.clear()
    _sends.clear()


def init():
    global _ready
    subscribers.init()
    if db.use_memory() or _ready:
        return
    for stmt in SCHEMA:
        db._query(stmt, fetch="none")
    _ready = True


def _find(newsletter_id):
    return next((r for r in _items if r["id"] == newsletter_id), None)


def get(newsletter_id):
    init()
    if db.use_memory():
        row = _find(newsletter_id)
        return dict(row) if row else None
    return db._query("SELECT * FROM newsletters WHERE id = %s", (newsletter_id,), fetch="one")


def everything():
    """Newest first."""
    init()
    if db.use_memory():
        return [dict(r) for r in reversed(_items)]
    db._query("""DELETE FROM newsletter_sends x USING newsletters n
                 WHERE n.id = x.newsletter_id AND n.status = 'sent' AND n.finished_at < now() - interval '3 days'""", fetch="none")
    return db._query("SELECT * FROM newsletters ORDER BY id DESC LIMIT 200")


def save(newsletter_id, subject, body, audience):
    """Create a draft (id 0) or change one. Returns None if it is not a draft any more."""
    init()
    if db.use_memory():
        with _lock:
            row = _find(newsletter_id)
            if not newsletter_id:
                row = {"id": len(_items) + 1, "status": "draft", "sent": 0, "failed": 0, "problem": "", "started_at": None,
                       "finished_at": None, "busy_until": None, "hold_until": None}
                _items.append(row)
            if row is None or row["status"] != "draft":
                return None
            row.update(subject=subject, body=body, audience=audience, updated_at=_now())
            return dict(row)
    if not newsletter_id:
        return db._query("INSERT INTO newsletters (subject, body, audience) VALUES (%s, %s, %s) RETURNING *",
                         (subject, body, audience), fetch="one")
    return db._query("""UPDATE newsletters SET subject = %s, body = %s, audience = %s, updated_at = now()
                        WHERE id = %s AND status = 'draft' RETURNING *""", (subject, body, audience, newsletter_id), fetch="one")


def delete_draft(newsletter_id):
    init()
    if db.use_memory():
        row = _find(newsletter_id)
        if row is None or row["status"] != "draft":
            return False
        _items.remove(row)
        return True
    return db._query("DELETE FROM newsletters WHERE id = %s AND status = 'draft' RETURNING id", (newsletter_id,), fetch="one") is not None


def current():
    """The issue being sent now, or None."""
    init()
    if db.use_memory():
        return next((dict(r) for r in _items if r["status"] == "sending"), None)
    return db._query("SELECT * FROM newsletters WHERE status = 'sending'", fetch="one")


def move(newsletter_id, was, status):
    """Change the status if it is still one of ``was``. Returns the row, or None."""
    init()
    if db.use_memory():
        with _lock:
            row = _find(newsletter_id)
            if row is None or row["status"] not in was:
                return None
            row.update(status=status, started_at=row["started_at"] or _now(), finished_at=_now() if status == "sent" else None)
            return dict(row)
    return db._query("""UPDATE newsletters SET status = %s, started_at = coalesce(started_at, now()),
                          finished_at = CASE WHEN %s THEN now() END WHERE id = %s AND status = ANY(%s) RETURNING *""",
                     (status, status == "sent", newsletter_id, list(was)), fetch="one")


def take(newsletter_id):
    """Become the only one sending this issue for a while. False if another request is already doing it."""
    init()
    if db.use_memory():
        with _lock:
            row = _find(newsletter_id)
            if row is None or row["status"] != "sending" or (row["busy_until"] and row["busy_until"] > _now()):
                return False
            row["busy_until"] = _now() + timedelta(seconds=LEASE_SECONDS)
            return True
    return db._query("""UPDATE newsletters SET busy_until = now() + make_interval(secs => %s)
                        WHERE id = %s AND status = 'sending' AND (busy_until IS NULL OR busy_until < now()) RETURNING id""",
                     (LEASE_SECONDS, newsletter_id), fetch="one") is not None


def release(newsletter_id, problem=""):
    if db.use_memory():
        _find(newsletter_id).update(busy_until=None, problem=problem)
        return
    db._query("UPDATE newsletters SET busy_until = NULL, problem = %s WHERE id = %s", (problem, newsletter_id), fetch="none")


def hold(newsletter_id):
    """Send no more of it today (UTC): Resend's own count says other emails need the rest."""
    if db.use_memory():
        _find(newsletter_id)["hold_until"] = _now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
        return
    db._query("""UPDATE newsletters SET hold_until = (date_trunc('day', now() AT TIME ZONE 'UTC') + interval '1 day') AT TIME ZONE 'UTC'
                 WHERE id = %s""", (newsletter_id,), fetch="none")


def on_hold(row):
    return bool(row["hold_until"] and row["hold_until"] > _now())


def _waiting_in_memory(n):
    before = n["started_at"] or _now()
    return sorted((r for r in subscribers._memory if r["status"] == "confirmed" and n["audience"] in ("", r["lang"])
                   and r["confirmed_at"] <= before and (n["id"], r["id"]) not in _sends), key=lambda r: r["id"])


def waiting(newsletter_id):
    """How many people still have to get it, with those whose email is not known to have gone out."""
    init()
    if db.use_memory():
        return len(_waiting_in_memory(_find(newsletter_id))) + sum(
            1 for k, v in _sends.items() if k[0] == newsletter_id and v["state"] == "sending")
    return db._query(f"""SELECT (SELECT count(*) {WAITING})::int
                         + (SELECT count(*) FROM newsletter_sends WHERE newsletter_id = %s AND state = 'sending')::int AS n""",
                     (newsletter_id, newsletter_id), fetch="one")["n"]


def next_people(newsletter_id, limit):
    """The next subscribers to write to. First those of an unfinished attempt, exactly as they were, so Resend can
    recognise the repeated request. People who left in the meantime are dropped."""
    init()
    if db.use_memory():
        with _lock:
            for k in [k for k, v in _sends.items() if k[0] == newsletter_id and v["state"] == "sending"]:
                if not any(r["id"] == k[1] and r["status"] == "confirmed" for r in subscribers._memory):
                    del _sends[k]
            ids = [k[1] for k, v in _sends.items() if k[0] == newsletter_id and v["state"] == "sending"]
            if not ids:
                ids = [r["id"] for r in _waiting_in_memory(_find(newsletter_id))[:limit]]
                _sends.update({(newsletter_id, i): {"state": "sending", "at": _now()} for i in ids})
            return sorted((dict(r) for r in subscribers._memory if r["id"] in ids), key=lambda r: r["id"])
    db._query("""DELETE FROM newsletter_sends x WHERE x.newsletter_id = %s AND x.state = 'sending'
                 AND NOT EXISTS (SELECT 1 FROM subscribers s WHERE s.id = x.subscriber_id AND s.status = 'confirmed')""",
              (newsletter_id,), fetch="none")
    claimed = """SELECT s.* FROM newsletter_sends x JOIN subscribers s ON s.id = x.subscriber_id
                 WHERE x.newsletter_id = %s AND x.state = 'sending' ORDER BY s.id"""
    rows = db._query(claimed, (newsletter_id,))
    if not rows:
        db._query(f"""INSERT INTO newsletter_sends (newsletter_id, subscriber_id) SELECT n.id, s.id {WAITING}
                      ORDER BY s.id LIMIT %s ON CONFLICT DO NOTHING""", (newsletter_id, limit), fetch="none")
        rows = db._query(claimed, (newsletter_id,))
    return rows


def mark(newsletter_id, subscriber_ids, state):
    """state: sent or failed."""
    if db.use_memory():
        with _lock:
            for i in subscriber_ids:
                _sends[(newsletter_id, i)] = {"state": state, "at": _now()}
            _find(newsletter_id)[state] += len(subscriber_ids)
        return
    col = {"sent": "sent", "failed": "failed"}[state]
    db._query(f"""WITH done AS (UPDATE newsletter_sends SET state = %s, at = now()
                                WHERE newsletter_id = %s AND subscriber_id = ANY(%s) AND state = 'sending' RETURNING 1)
                  UPDATE newsletters SET {col} = {col} + (SELECT count(*) FROM done) WHERE id = %s""",
              (state, newsletter_id, list(subscriber_ids), newsletter_id), fetch="none")


def sent_today():
    """Newsletter emails since midnight UTC, when Resend's daily limit starts again."""
    init()
    if db.use_memory():
        start = _now().replace(hour=0, minute=0, second=0, microsecond=0)
        return sum(1 for v in _sends.values() if v["state"] == "sent" and v["at"] >= start)
    return db._query("""SELECT count(*)::int AS n FROM newsletter_sends
                        WHERE state = 'sent' AND at >= date_trunc('day', now() AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'""", fetch="one")["n"]

"""Newsletter subscriber storage, in the same database (and test-only memory store) as inquiries.

A row is ``pending`` until the person clicks the link in the confirmation email, then ``confirmed``.
``unsubscribed`` rows stay, so nobody who left is added again by mistake. ``token`` is the secret in
that person's confirm and unsubscribe links.
"""
import secrets
import threading
from datetime import datetime, timedelta, timezone

from . import db

MAX_SENDS_PER_ADDRESS = 3   # confirmation emails to one address in 24 hours
PENDING_DAYS = 30           # addresses that never confirm are deleted after this

_memory = []
_mem_id = 0
_lock = threading.Lock()
_ready = False

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS subscribers (
        id              SERIAL PRIMARY KEY,
        email           TEXT NOT NULL UNIQUE,
        lang            TEXT NOT NULL DEFAULT 'en',
        status          TEXT NOT NULL DEFAULT 'pending',
        token           TEXT NOT NULL UNIQUE,
        page            TEXT NOT NULL DEFAULT '',
        ip_hash         TEXT NOT NULL DEFAULT '',
        created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
        requested_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
        sends           INTEGER NOT NULL DEFAULT 0,
        confirmed_at    TIMESTAMPTZ,
        unsubscribed_at TIMESTAMPTZ
    )""",
]


def _now():
    return datetime.now(timezone.utc)


def reset_memory():
    """Test helper."""
    global _mem_id
    with _lock:
        _memory.clear()
        _mem_id = 0


def init():
    global _ready
    if db.use_memory() or _ready:
        return
    for stmt in SCHEMA:
        db._query(stmt, fetch="none")
    _ready = True


def recent_count_by_ip(ip_hash, minutes=10):
    init()
    if db.use_memory():
        since = _now() - timedelta(minutes=minutes)
        return sum(1 for r in _memory if r["ip_hash"] == ip_hash and r["requested_at"] > since)
    return db._query("SELECT count(*)::int AS n FROM subscribers WHERE ip_hash = %s AND requested_at > now() - make_interval(mins => %s)",
                     (ip_hash, minutes), fetch="one")["n"]


def sends_today():
    """Confirmation emails of the last 24 hours, for all addresses together."""
    init()
    if db.use_memory():
        since = _now() - timedelta(days=1)
        return sum(r["sends"] for r in _memory if r["requested_at"] > since)
    return db._query("SELECT coalesce(sum(sends), 0)::int AS n FROM subscribers WHERE requested_at > now() - interval '1 day'",
                     fetch="one")["n"]


def purge():
    """Delete signups that nobody confirmed."""
    init()
    if db.use_memory():
        with _lock:
            since = _now() - timedelta(days=PENDING_DAYS)
            _memory[:] = [r for r in _memory if r["status"] != "pending" or r["requested_at"] > since]
        return
    db._query("DELETE FROM subscribers WHERE status = 'pending' AND requested_at < now() - make_interval(days => %s)", (PENDING_DAYS,), fetch="none")


def request(email, lang, page, ip_hash):
    """Record a signup. Returns the row if a confirmation email is due, or None if the address is
    already confirmed or was sent enough of them today."""
    global _mem_id
    purge()
    token = secrets.token_urlsafe(24)
    if db.use_memory():
        with _lock:
            now = _now()
            row = next((r for r in _memory if r["email"] == email), None)
            if row is None:
                _mem_id += 1
                row = {"id": _mem_id, "email": email, "token": token, "created_at": now, "requested_at": now, "sends": 0,
                       "confirmed_at": None, "unsubscribed_at": None, "status": "pending"}
                _memory.insert(0, row)
            fresh = row["requested_at"] > now - timedelta(days=1)
            if row["status"] == "confirmed" or (fresh and row["sends"] >= MAX_SENDS_PER_ADDRESS):
                return None
            row.update(status="pending", lang=lang, page=page, ip_hash=ip_hash, sends=row["sends"] + 1 if fresh else 1, requested_at=now)
            return dict(row)
    return db._query(
        """INSERT INTO subscribers AS s (email, lang, page, ip_hash, token, sends) VALUES (%s, %s, %s, %s, %s, 1)
           ON CONFLICT (email) DO UPDATE SET status = 'pending', lang = EXCLUDED.lang, page = EXCLUDED.page, ip_hash = EXCLUDED.ip_hash,
             sends = CASE WHEN s.requested_at > now() - interval '1 day' THEN s.sends + 1 ELSE 1 END, requested_at = now()
           WHERE s.status <> 'confirmed' AND (s.sends < %s OR s.requested_at <= now() - interval '1 day')
           RETURNING *""", (email, lang, page, ip_hash, token, MAX_SENDS_PER_ADDRESS), fetch="one")


def send_failed(subscriber_id):
    """The confirmation email did not go out, so it does not count towards the limits."""
    init()
    if db.use_memory():
        with _lock:
            for r in _memory:
                if r["id"] == subscriber_id:
                    r["sends"] = max(r["sends"] - 1, 0)
        return
    db._query("UPDATE subscribers SET sends = greatest(sends - 1, 0) WHERE id = %s", (subscriber_id,), fetch="none")


def by_token(token):
    init()
    if db.use_memory():
        return next((dict(r) for r in _memory if r["token"] == token), None)
    return db._query("SELECT * FROM subscribers WHERE token = %s", (token,), fetch="one")


def confirm(token):
    """pending -> confirmed. Returns the row, also if it was confirmed before; None for an old or unknown link."""
    init()
    if db.use_memory():
        with _lock:
            row = next((r for r in _memory if r["token"] == token and r["status"] != "unsubscribed"), None)
            if row is None:
                return None
            if row["status"] == "pending":
                row.update(status="confirmed", confirmed_at=_now(), unsubscribed_at=None)
            return dict(row)
    return db._query("""UPDATE subscribers SET unsubscribed_at = NULL, status = 'confirmed',
                          confirmed_at = CASE WHEN status = 'pending' THEN now() ELSE confirmed_at END
                        WHERE token = %s AND status <> 'unsubscribed' RETURNING *""", (token,), fetch="one")


def unsubscribe(token):
    init()
    if db.use_memory():
        with _lock:
            row = next((r for r in _memory if r["token"] == token), None)
            if row is None:
                return None
            row.update(status="unsubscribed", unsubscribed_at=row["unsubscribed_at"] or _now())
            return dict(row)
    return db._query("UPDATE subscribers SET status = 'unsubscribed', unsubscribed_at = coalesce(unsubscribed_at, now()) "
                     "WHERE token = %s RETURNING *", (token,), fetch="one")


def everyone():
    """Newest first."""
    purge()
    if db.use_memory():
        return [dict(r) for r in _memory]
    return db._query("SELECT * FROM subscribers ORDER BY created_at DESC, id DESC")


def newest(limit=20):
    """The latest confirmed subscribers."""
    init()
    if db.use_memory():
        rows = [dict(r) for r in _memory if r["status"] == "confirmed"]
        return sorted(rows, key=lambda r: r["confirmed_at"], reverse=True)[:limit]
    return db._query("SELECT * FROM subscribers WHERE status = 'confirmed' ORDER BY confirmed_at DESC LIMIT %s", (limit,))


def delete(subscriber_id):
    """Delete for good. Returns False if there is no such subscriber."""
    init()
    if db.use_memory():
        with _lock:
            before = len(_memory)
            _memory[:] = [r for r in _memory if r["id"] != subscriber_id]
            return len(_memory) < before
    return db._query("DELETE FROM subscribers WHERE id = %s RETURNING id", (subscriber_id,), fetch="one") is not None

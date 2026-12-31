"""Inquiry storage on Neon Postgres (DATABASE_URL, set by the Vercel <-> Neon integration).

INQUIRY_STORE=memory is an explicit, test-only in-memory store; never set it in production.
Vercel's previews use it too, so what is entered there is gone after a short while.
A fresh connection per call is the right model for serverless; ``prepare_threshold=None`` keeps
it compatible with Neon's pooled (pgbouncer) endpoints.
"""
import os
import threading
from datetime import datetime, timezone

from .tickets import parse_ticket

class TimeTaken(Exception):
    """Another call is already booked at that time."""


STATUSES = ["new", "in_progress", "won", "lost", "spam"]
CALL_FREED = ("lost", "spam")  # a call with one of these statuses gives its time back

_memory = []
_mem_id = 0
_lock = threading.Lock()
_ready = False

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS inquiries (
        id            SERIAL PRIMARY KEY,
        created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
        source        TEXT NOT NULL,
        name          TEXT NOT NULL,
        email         TEXT NOT NULL,
        phone         TEXT NOT NULL DEFAULT '',
        company       TEXT NOT NULL DEFAULT '',
        country       TEXT NOT NULL DEFAULT '',
        service       TEXT NOT NULL DEFAULT '',
        message       TEXT NOT NULL DEFAULT '',
        project_type  TEXT NOT NULL DEFAULT '',
        complexity    TEXT NOT NULL DEFAULT '',
        timeline      TEXT NOT NULL DEFAULT '',
        estimate_low  INTEGER,
        estimate_high INTEGER,
        status        TEXT NOT NULL DEFAULT 'new',
        notes         TEXT NOT NULL DEFAULT '',
        ip_hash       TEXT NOT NULL DEFAULT '',
        user_agent    TEXT NOT NULL DEFAULT ''
    )""",
    "ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS budget TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS page TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS came_from TEXT NOT NULL DEFAULT ''",  # the page of ours that led to the form
    "ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS assigned_to TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS archived_at TIMESTAMPTZ",
    "ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS call_at TIMESTAMPTZ",
    "ALTER TABLE inquiries ADD COLUMN IF NOT EXISTS cal_uid TEXT NOT NULL DEFAULT ''",  # the same call on Cal.com
    "CREATE UNIQUE INDEX IF NOT EXISTS inquiries_call_idx ON inquiries (call_at) WHERE status NOT IN ('lost', 'spam')",
    "CREATE INDEX IF NOT EXISTS inquiries_created_idx ON inquiries (created_at DESC)",
]


def use_memory():
    """Also on Vercel's previews: they carry the live DATABASE_URL, and trying out a change must never touch real people's data."""
    return os.environ.get("INQUIRY_STORE") == "memory" or os.environ.get("VERCEL_ENV") == "preview"


def configured():
    return use_memory() or bool(os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL"))


def reset_memory():
    """Test helper."""
    global _mem_id
    with _lock:
        _memory.clear()
        _mem_id = 0


def _connect():
    import psycopg  # imported lazily so the memory store (and the page build) need no dependency
    from psycopg.rows import dict_row

    if use_memory():
        raise RuntimeError("This copy must not open the database")
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg.connect(url, prepare_threshold=None, row_factory=dict_row, connect_timeout=10)


def _query(sql, params=(), fetch="all"):
    """Run one statement on a fresh connection (commits on success, then closes)."""
    import psycopg

    try:
        return _run(sql, params, fetch)
    except psycopg.errors.UniqueViolation as exc:
        if exc.diag.constraint_name == "inquiries_call_idx":
            raise TimeTaken from None
        raise


def _run(sql, params, fetch):
    with _connect() as conn:
        cur = conn.execute(sql, params)
        if fetch == "none" or cur.description is None:
            return None
        return cur.fetchall() if fetch == "all" else cur.fetchone()


def init():
    global _ready
    if use_memory() or _ready:
        return
    with _connect() as conn:
        for stmt in SCHEMA:
            conn.execute(stmt)
    _ready = True


def ping():
    """For /api/health: returns the Postgres server version string."""
    init()
    if use_memory():
        return "memory"
    return _query("SELECT version() AS v", fetch="one")["v"].split(" on ")[0]


def recent_count_by_ip(ip_hash, minutes=10):
    init()
    if use_memory():
        now = datetime.now(timezone.utc)
        return sum(1 for r in _memory if r["ip_hash"] == ip_hash and (now - r["created_at"]).total_seconds() < minutes * 60)
    row = _query("SELECT count(*)::int AS n FROM inquiries WHERE ip_hash = %s AND created_at > now() - make_interval(mins => %s)",
                 (ip_hash, minutes), fetch="one")
    return row["n"]


def recent_count_by_address(address, minutes=60):
    init()
    if use_memory():
        now = datetime.now(timezone.utc)
        return sum(1 for r in _memory if r["email"] == address and (now - r["created_at"]).total_seconds() < minutes * 60)
    row = _query("SELECT count(*)::int AS n FROM inquiries WHERE email = %s AND created_at > now() - make_interval(mins => %s)",
                 (address, minutes), fetch="one")
    return row["n"]


COLS = ("source", "name", "email", "phone", "company", "country", "service", "message", "project_type",
        "complexity", "timeline", "estimate_low", "estimate_high", "ip_hash", "user_agent", "budget", "page", "came_from", "call_at")


def _memory_call_check(call_at, status, inquiry_id=None):
    """What the unique index does in Postgres."""
    if call_at and status not in CALL_FREED and any(
            r["call_at"] == call_at and r["status"] not in CALL_FREED and r["id"] != inquiry_id for r in _memory):
        raise TimeTaken


def booked_calls():
    """The times of all upcoming calls."""
    init()
    now = datetime.now(timezone.utc)
    if use_memory():
        return {r["call_at"] for r in _memory if r["call_at"] and r["call_at"] > now and r["status"] not in CALL_FREED}
    return {r["call_at"] for r in _query("SELECT call_at FROM inquiries WHERE call_at > now() AND status NOT IN ('lost', 'spam')")}


def calls_between(start, end):
    """Calls that still stand and start in this period, soonest first."""
    init()
    if use_memory():
        return sorted((dict(r) for r in _memory if r["call_at"] and start <= r["call_at"] < end and r["status"] not in CALL_FREED),
                      key=lambda r: r["call_at"])
    return _query("SELECT * FROM inquiries WHERE call_at >= %s AND call_at < %s AND status NOT IN ('lost', 'spam') ORDER BY call_at",
                  (start, end))


def set_call(inquiry_id, call_at, cal_uid):
    """The time of a call and its booking on Cal.com ('' for none). Raises TimeTaken."""
    init()
    if use_memory():
        with _lock:
            for r in _memory:
                if r["id"] == inquiry_id:
                    _memory_call_check(call_at, r["status"], inquiry_id)
                    r.update(call_at=call_at, cal_uid=cal_uid)
        return
    _query("UPDATE inquiries SET call_at = %s, cal_uid = %s WHERE id = %s", (call_at, cal_uid, inquiry_id), fetch="none")


def get_inquiry(inquiry_id):
    init()
    if use_memory():
        return next((dict(r) for r in _memory if r["id"] == inquiry_id), None)
    return _query("SELECT * FROM inquiries WHERE id = %s", (inquiry_id,), fetch="one")


def insert_inquiry(d):
    global _mem_id
    init()
    values = {c: d.get(c) for c in COLS}
    values["budget"] = values["budget"] or ""
    values["page"] = values["page"] or ""
    values["came_from"] = values["came_from"] or ""
    if use_memory():
        with _lock:
            _memory_call_check(values["call_at"], "new")
            _mem_id += 1
            row = {"id": _mem_id, "created_at": datetime.now(timezone.utc), "status": "new", "notes": "", "assigned_to": "",
                   "archived_at": None, "cal_uid": "", **values}
            _memory.insert(0, row)
        return dict(row)
    sql = f"INSERT INTO inquiries ({','.join(COLS)}) VALUES ({','.join(['%s'] * len(COLS))}) RETURNING *"
    return _query(sql, tuple(values[c] for c in COLS), fetch="one")


def list_inquiries(status="", q="", limit=200, archived=False):
    """Newest first. archived=False is the inbox, True only the archive, None both."""
    init()
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 200
    limit = min(max(limit or 200, 1), 1000)
    ticket = parse_ticket(q)  # a ticket ID such as #ZC00000042 finds that ticket
    if use_memory():
        needle = q.lower()
        fields = ("name", "email", "company", "message", "service", "project_type")
        out = [dict(r) for r in _memory
               if (not status or r["status"] == status)
               and (archived is None or bool(r["archived_at"]) == archived)
               and (not needle or r["id"] == ticket or needle in " ".join(str(r.get(f) or "") for f in fields).lower())]
        return out[:limit]
    where, params = [], []
    if archived is not None:
        where.append("archived_at IS NOT NULL" if archived else "archived_at IS NULL")
    if status:
        where.append("status = %s")
        params.append(status)
    if q:
        like = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        cols = ("name", "email", "company", "message", "service", "project_type", "page")
        where.append("(id = %s OR " + " OR ".join(f"{c} ILIKE %s" for c in cols) + ")")
        params.extend([ticket or 0] + [like] * len(cols))
    params.append(limit)
    sql = f"SELECT * FROM inquiries {'WHERE ' + ' AND '.join(where) if where else ''} ORDER BY created_at DESC LIMIT %s"
    return _query(sql, tuple(params))


def status_counts():
    """Per status, for the inbox only. See archived_count for the rest."""
    init()
    if use_memory():
        out = {}
        for r in _memory:
            if r["archived_at"]:
                continue
            out[r["status"]] = out.get(r["status"], 0) + 1
        return out
    return {r["status"]: r["n"] for r in _query("SELECT status, count(*)::int AS n FROM inquiries "
                                                "WHERE archived_at IS NULL GROUP BY status")}


def archived_count():
    init()
    if use_memory():
        return sum(1 for r in _memory if r["archived_at"])
    return _query("SELECT count(*)::int AS n FROM inquiries WHERE archived_at IS NOT NULL", fetch="one")["n"]


def update_inquiry(inquiry_id, status=None, notes=None):
    init()
    if use_memory():
        with _lock:
            row = next((r for r in _memory if r["id"] == inquiry_id), None)
            if row is None:
                return None
            if status is not None:
                _memory_call_check(row["call_at"], status, inquiry_id)
                row["status"] = status
            if notes is not None:
                row["notes"] = notes
            return dict(row)
    return _query("UPDATE inquiries SET status = COALESCE(%s, status), notes = COALESCE(%s, notes) WHERE id = %s RETURNING *",
                  (status, notes, inquiry_id), fetch="one")


def archive_inquiry(inquiry_id, archived):
    """Move to the archive, or back to the inbox. Returns the row, or None if there is no such inquiry."""
    init()
    if use_memory():
        with _lock:
            row = next((r for r in _memory if r["id"] == inquiry_id), None)
            if row is None:
                return None
            row["archived_at"] = (row["archived_at"] or datetime.now(timezone.utc)) if archived else None
            return dict(row)
    value = "COALESCE(archived_at, now())" if archived else "NULL"
    return _query(f"UPDATE inquiries SET archived_at = {value} WHERE id = %s RETURNING *", (inquiry_id,), fetch="one")


def delete_inquiry(inquiry_id):
    """Delete for good. Returns False if there is no such inquiry."""
    init()
    if use_memory():
        with _lock:
            row = next((r for r in _memory if r["id"] == inquiry_id), None)
            if row is not None:
                _memory.remove(row)
            return row is not None
    return _query("DELETE FROM inquiries WHERE id = %s RETURNING id", (inquiry_id,), fetch="one") is not None


def assign_inquiry(inquiry_id, name):
    """Set who handles a ticket. Returns the row only if the assignee changed, so saving twice emails once."""
    init()
    if use_memory():
        with _lock:
            row = next((r for r in _memory if r["id"] == inquiry_id and r["assigned_to"] != name), None)
            if row is None:
                return None
            row["assigned_to"] = name
            return dict(row)
    return _query("UPDATE inquiries SET assigned_to = %s WHERE id = %s AND assigned_to <> %s RETURNING *",
                  (name, inquiry_id, name), fetch="one")

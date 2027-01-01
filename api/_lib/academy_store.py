"""Storage for Academy courses and registrations. Same rules as db.py: Neon Postgres,
or the test-only in-memory store when INQUIRY_STORE=memory.

The courses in content/courses.json have fixed, translated pages. A row in academy_courses adds the fee and
dates to one of those, or is a whole new course made in the dashboard.
"""
import json
import threading
from datetime import date, datetime, timezone

from . import db

COURSE_COLS = ("slug", "name", "level", "short", "intro", "learn", "audience", "requirements",
               "price", "start_date", "duration", "schedule", "format", "status", "needs_assignments")
LISTS = ("learn", "audience", "requirements")
ENROL_COLS = ("tx_ref", "inquiry_id", "course_slug", "course_name", "name", "email", "phone", "amount", "status", "test", "lang")

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS academy_courses (
        slug         TEXT PRIMARY KEY,
        created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
        name         TEXT NOT NULL DEFAULT '',
        level        TEXT NOT NULL DEFAULT '',
        short        TEXT NOT NULL DEFAULT '',
        intro        TEXT NOT NULL DEFAULT '',
        learn        TEXT NOT NULL DEFAULT '[]',
        audience     TEXT NOT NULL DEFAULT '[]',
        requirements TEXT NOT NULL DEFAULT '[]',
        price        INTEGER,
        start_date   DATE,
        duration     TEXT NOT NULL DEFAULT '',
        schedule     TEXT NOT NULL DEFAULT '',
        format       TEXT NOT NULL DEFAULT '',
        status       TEXT NOT NULL DEFAULT 'open'
    )""",
    """CREATE TABLE IF NOT EXISTS academy_registrations (
        id          SERIAL PRIMARY KEY,
        created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
        tx_ref      TEXT NOT NULL UNIQUE,
        inquiry_id  INTEGER NOT NULL,
        course_slug TEXT NOT NULL,
        course_name TEXT NOT NULL,
        name        TEXT NOT NULL,
        email       TEXT NOT NULL,
        phone       TEXT NOT NULL DEFAULT '',
        amount      INTEGER,
        status      TEXT NOT NULL,
        method      TEXT NOT NULL DEFAULT '',
        flw_id      TEXT NOT NULL DEFAULT '',
        test        BOOLEAN NOT NULL DEFAULT false,
        lang        TEXT NOT NULL DEFAULT 'en',
        report      TEXT NOT NULL DEFAULT '',
        paid_at     TIMESTAMPTZ
    )""",
    "ALTER TABLE academy_registrations ADD COLUMN IF NOT EXISTS reported_at TIMESTAMPTZ",
    # read by the academy: whether the certificate waits until every assignment is marked
    "ALTER TABLE academy_courses ADD COLUMN IF NOT EXISTS needs_assignments BOOLEAN NOT NULL DEFAULT false",
    "CREATE INDEX IF NOT EXISTS academy_registrations_created_idx ON academy_registrations (created_at DESC)",
    """CREATE TABLE IF NOT EXISTS academy_course_images (
        slug       TEXT PRIMARY KEY,
        data       BYTEA NOT NULL,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )""",
]

_courses, _regs, _images = {}, [], {}
_lock = threading.Lock()
_ready = False


def reset_memory():
    """Test helper."""
    with _lock:
        _courses.clear()
        _regs.clear()
        _images.clear()


def init():
    global _ready
    if db.use_memory() or _ready:
        return
    with db._connect() as conn:
        for stmt in SCHEMA:
            conn.execute(stmt)
    _ready = True


# ---------- courses
def _course(row):
    out = {c: row[c] for c in COURSE_COLS}
    for c in LISTS:
        out[c] = json.loads(out[c] or "[]")
    if isinstance(out["start_date"], date):
        out["start_date"] = out["start_date"].isoformat()
    return out


def courses():
    """{slug: course}, oldest first."""
    init()
    rows = list(_courses.values()) if db.use_memory() else \
        db._query("SELECT * FROM academy_courses ORDER BY created_at, slug")
    return {r["slug"]: _course(r) for r in rows}


def save_course(course, new=False):
    """Insert or replace. With new=True returns False, changing nothing, if the address is taken."""
    init()
    row = {"needs_assignments": False, **course, **{c: json.dumps(course[c], ensure_ascii=False) for c in LISTS}}
    if db.use_memory():
        with _lock:
            if new and row["slug"] in _courses:
                return False
            _courses[row["slug"]] = row
        return True
    rest = ", ".join(f"{c} = EXCLUDED.{c}" for c in COURSE_COLS if c != "slug")
    sql = (f"INSERT INTO academy_courses ({', '.join(COURSE_COLS)}) VALUES ({', '.join(['%s'] * len(COURSE_COLS))}) "
           f"ON CONFLICT (slug) DO {'NOTHING' if new else 'UPDATE SET ' + rest} RETURNING slug")
    return db._query(sql, tuple(row[c] for c in COURSE_COLS), fetch="one") is not None


# ---------- course pictures (JPEG). A table of their own, so reading the courses never loads them.
def image_versions():
    """{slug: a number that changes with the picture}"""
    init()
    if db.use_memory():
        return {k: v[1] for k, v in _images.items()}
    return {r["slug"]: r["v"] for r in db._query("SELECT slug, (extract(epoch FROM updated_at) * 1000)::bigint AS v FROM academy_course_images")}


def image(slug):
    init()
    if db.use_memory():
        return _images.get(slug, (None,))[0]
    row = db._query("SELECT data FROM academy_course_images WHERE slug = %s", (slug,), fetch="one")
    return bytes(row["data"]) if row else None


def save_image(slug, data):
    """None removes it."""
    init()
    if db.use_memory():
        with _lock:
            if data:
                _images[slug] = (data, _images.get(slug, (None, 0))[1] + 1)
            else:
                _images.pop(slug, None)
    elif data:
        db._query("INSERT INTO academy_course_images (slug, data) VALUES (%s, %s) ON CONFLICT (slug) DO UPDATE SET data = EXCLUDED.data, updated_at = now()",
                  (slug, data), fetch="none")
    else:
        db._query("DELETE FROM academy_course_images WHERE slug = %s", (slug,), fetch="none")


def opened_online(slug):
    """Whether the academy's team lets students study a course online that is taught in person. The academy owns this table."""
    if db.use_memory():
        return False
    try:
        row = db._query("SELECT online FROM portal_courses WHERE slug = %s", (slug,), fetch="one")
        return bool(row and row["online"])
    except Exception as exc:  # noqa: BLE001 - a database without the academy
        print("academy course not read:", type(exc).__name__)
        return False


# ---------- registrations
def add_registration(d):
    init()
    if db.use_memory():
        with _lock:
            row = {"id": len(_regs) + 1, "created_at": datetime.now(timezone.utc), "method": "", "flw_id": "", "report": "",
                   "paid_at": None, **{c: d[c] for c in ENROL_COLS}}
            _regs.insert(0, row)
            return dict(row)
    sql = f"INSERT INTO academy_registrations ({', '.join(ENROL_COLS)}) VALUES ({', '.join(['%s'] * len(ENROL_COLS))}) RETURNING *"
    return db._query(sql, tuple(d[c] for c in ENROL_COLS), fetch="one")


def registrations(limit=500):
    init()
    if db.use_memory():
        return [dict(r) for r in _regs[:limit]]
    return db._query("SELECT * FROM academy_registrations ORDER BY created_at DESC, id DESC LIMIT %s", (limit,))


def registrations_for(slugs):
    """Every registration for these courses, oldest first."""
    init()
    if db.use_memory():
        return [dict(r) for r in reversed(_regs) if r["course_slug"] in slugs]
    return db._query("SELECT * FROM academy_registrations WHERE course_slug = ANY(%s) ORDER BY id", (slugs,))


def to_confirm():
    """Registrations whose payment waits for someone on the team, newest first."""
    init()
    if db.use_memory():
        return [dict(r) for r in _regs if r["status"] in ("reported", "review")]
    return db._query("SELECT * FROM academy_registrations WHERE status IN ('reported', 'review') ORDER BY created_at DESC, id DESC")


def registration(tx_ref=None, reg_id=None):
    init()
    if db.use_memory():
        return next((dict(r) for r in _regs if r["tx_ref"] == tx_ref or r["id"] == reg_id), None)
    if reg_id is not None:
        return db._query("SELECT * FROM academy_registrations WHERE id = %s", (reg_id,), fetch="one")
    return db._query("SELECT * FROM academy_registrations WHERE tx_ref = %s", (tx_ref,), fetch="one")


def set_status(reg_id, status, method="", flw_id="", report="", only_from=None):
    """Returns the row only if the status changed, so a payment is announced once even if Flutterwave and the
    customer's browser report it at the same moment. only_from limits which statuses may be replaced."""
    init()
    if db.use_memory():
        with _lock:
            row = next((r for r in _regs if r["id"] == reg_id), None)
            if row is None or row["status"] == status or (only_from and row["status"] not in only_from):
                return None
            row.update(status=status, method=method or row["method"], flw_id=flw_id or row["flw_id"],
                       report=report or row["report"])
            if status == "paid":
                row["paid_at"] = datetime.now(timezone.utc)
            if status in ("reported", "review"):
                row["reported_at"] = datetime.now(timezone.utc)
            return dict(row)
    sql = """UPDATE academy_registrations SET status = %s, method = COALESCE(NULLIF(%s, ''), method),
             flw_id = COALESCE(NULLIF(%s, ''), flw_id), report = COALESCE(NULLIF(%s, ''), report), paid_at = CASE WHEN %s THEN now() ELSE paid_at END,
             reported_at = CASE WHEN %s THEN now() ELSE reported_at END
             WHERE id = %s AND status <> %s"""
    params = [status, method, flw_id, report, status == "paid", status in ("reported", "review"), reg_id, status]
    if only_from:
        sql += " AND status = ANY(%s)"
        params.append(list(only_from))
    return db._query(sql + " RETURNING *", tuple(params), fetch="one")

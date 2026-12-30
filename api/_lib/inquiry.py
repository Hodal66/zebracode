"""POST /api/inquiries - contact form, quote wizard and free call booking."""
import math
import re

from . import calcom, calls, db
from .auth import client_ip_hash, same_origin_json
from .core import json_response
from .messages import (BAD_REQUEST, EMAIL_INVALID, EMAIL_REQUIRED, MESSAGE_SHORT, METHOD_NOT_ALLOWED,
                       NAME_REQUIRED, PHONE_REQUIRED, PROJECT_TYPE_REQUIRED, RATE_LIMITED, SAVE_FAILED,
                       TIME_REQUIRED, TIME_TAKEN, VALIDATION_FAILED)
from .ticket_emails import ticket_opened
from .tickets import next_assignee, ticket_id

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
PATH_RE = re.compile(r"^/(?!/)[A-Za-z0-9/_-]{0,199}$")
SOURCES = ("contact", "quote", "service", "academy", "call")


def clean(value, limit):
    s = "" if value is None else str(value)
    return CONTROL_RE.sub("", s).strip()[:limit]


def our_path(value):
    """An address on our own website without anything after it (?, #), or ''."""
    path = clean(value, 201)
    return path if PATH_RE.match(path) else ""


def num(value):
    try:
        n = float(value)
    except (TypeError, ValueError):
        return None
    if isinstance(value, bool) or not math.isfinite(n) or n < 0 or n >= 10_000_000:
        return None
    return int(math.floor(n + 0.5))


def auto_assign(row):
    """Give a new ticket to the next team member. The inquiry is already saved, so failing here is harmless."""
    try:
        name = next_assignee(row["id"])
        return (db.assign_inquiry(row["id"], name) if name else None) or row
    except Exception as exc:  # noqa: BLE001
        print("auto-assign failed:", type(exc).__name__, exc)
        return row


def handle(req):
    if req.method != "POST":
        return json_response(405, {"ok": False, "error": METHOD_NOT_ALLOWED}, [("Allow", "POST")])
    if not same_origin_json(req):
        return json_response(400, {"ok": False, "error": BAD_REQUEST})
    try:
        b = req.json()
    except ValueError:
        return json_response(400, {"ok": False, "error": BAD_REQUEST})

    # Honeypot: real visitors never see or fill this field. Pretend success so bots learn nothing.
    if clean(b.get("website"), 200):
        return json_response(200, {"ok": True})

    source = b.get("source")
    data = {
        "source": source if source in SOURCES else "contact",
        "name": clean(b.get("name"), 120),
        "email": clean(b.get("email"), 200).lower(),
        "phone": clean(b.get("phone"), 40),
        "company": clean(b.get("company"), 120),
        "country": clean(b.get("country"), 80),
        "service": clean(b.get("service"), 80),
        "message": clean(b.get("message"), 4000),
        "project_type": clean(b.get("project_type"), 80),
        "complexity": clean(b.get("complexity"), 40),
        "timeline": clean(b.get("timeline"), 40),
        "budget": clean(b.get("budget"), 40),
        "page": clean(b.get("page"), 200),
        "came_from": our_path(b.get("came_from")),
        "estimate_low": num(b.get("estimate_low")),
        "estimate_high": num(b.get("estimate_high")),
        "user_agent": clean(req.headers.get("user-agent"), 300),
    }

    errors = {}
    if not data["name"]:
        errors["name"] = NAME_REQUIRED
    if not data["email"]:
        errors["email"] = EMAIL_REQUIRED
    elif not EMAIL_RE.match(data["email"]):
        errors["email"] = EMAIL_INVALID
    if data["source"] == "call":
        data["service"] = data["service"] or "Free call"
        if sum(c.isdigit() for c in data["phone"]) < 8:
            errors["phone"] = PHONE_REQUIRED
        if not b.get("call_at"):
            errors["call_at"] = TIME_REQUIRED
        else:
            data["call_at"] = calls.parse_time(b["call_at"])
            if not data["call_at"]:
                errors["call_at"] = TIME_TAKEN
    elif data["source"] != "quote" and len(data["message"]) < 10:
        errors["message"] = MESSAGE_SHORT
    if data["source"] == "quote" and not data["project_type"]:
        errors["project_type"] = PROJECT_TYPE_REQUIRED
    if errors:
        return json_response(422, {"ok": False, "error": VALIDATION_FAILED, "errors": errors})

    try:
        data["ip_hash"] = client_ip_hash(req)
        if db.recent_count_by_ip(data["ip_hash"], 10) >= 5:
            return json_response(429, {"ok": False, "error": RATE_LIMITED})
        if data.get("call_at") and calls.clashes(data["call_at"], calcom.busy(fresh=True)):
            raise db.TimeTaken
        row = auto_assign(db.insert_inquiry(data))
        ticket_opened(row)  # never blocks success: failures are swallowed inside
        if row.get("call_at"):
            calcom.add_call(row, calls.MINUTES)  # the same goes for this: the dashboard shows calls that are not there
        return json_response(201, {"ok": True, "id": row["id"], "ticket": ticket_id(row["id"])})
    except db.TimeTaken:  # somebody else booked it a moment ago
        return json_response(422, {"ok": False, "error": VALIDATION_FAILED, "errors": {"call_at": TIME_TAKEN}})
    except Exception as exc:  # noqa: BLE001
        print("inquiry failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": SAVE_FAILED})

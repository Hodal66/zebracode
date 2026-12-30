"""Admin endpoints: login, logout, list/update inquiries, CSV export."""
import csv
import io
import re
import time
from datetime import date, datetime, timezone

from . import auth, db
from .core import json_response, text_response
from .ticket_emails import ticket_reassigned
from .tickets import team, ticket_id

FORMULA_RE = re.compile(r"^[=+\-@\t\r]")
EXPORT_COLS = ["ticket", "id", "created_at", "status", "assigned_to", "source", "name", "email", "phone", "company", "country", "service",
               "project_type", "complexity", "timeline", "budget", "page", "estimate_low", "estimate_high",
               "message", "notes"]


def public(row):
    out = {k: v for k, v in row.items() if k != "ip_hash"}  # never expose the hashed IP
    return {**out, "ticket": ticket_id(row["id"])}


def _authed(req):
    """Return (ok, error_response)."""
    try:
        if auth.is_authed(req):
            return True, None
    except auth.ConfigError:
        return False, json_response(500, {"ok": False, "error": "Admin is not configured."})
    return False, json_response(401, {"ok": False, "error": "Not signed in"})


def login(req):
    if req.method != "POST":
        return json_response(405, {"ok": False}, [("Allow", "POST")])
    if not auth.same_origin_json(req):
        return json_response(400, {"ok": False, "error": "Bad request"})
    try:
        body = req.json()
    except ValueError:
        body = {}
    try:
        ok = auth.check_credentials(body.get("email"), body.get("password"))
        if not ok:
            time.sleep(0.7)  # slow down password guessing
            return json_response(401, {"ok": False, "error": "Incorrect email or password."})
        return json_response(200, {"ok": True}, [("Set-Cookie", auth.create_session_cookie())])
    except auth.ConfigError as exc:
        print("login misconfigured:", exc)
        return json_response(500, {"ok": False, "error": "Admin login is not configured yet."})


def logout(req):
    return json_response(200, {"ok": True}, [("Set-Cookie", auth.clear_session_cookie())])


def inquiries(req):
    ok, err = _authed(req)
    if not ok:
        return err
    try:
        if req.method == "GET":
            status = req.query.get("status", "")
            status = status if status in db.STATUSES else ""
            q = req.query.get("q", "")[:100]
            items = db.list_inquiries(status=status, q=q)
            return json_response(200, {"ok": True, "items": [public(r) for r in items], "counts": db.status_counts(),
                                       "team": list(team())})
        if req.method == "PATCH":
            if not auth.same_origin_json(req):
                return json_response(400, {"ok": False, "error": "Bad request"})
            try:
                body = req.json()
            except ValueError:
                body = {}
            try:
                inquiry_id = int(body.get("id"))
            except (TypeError, ValueError):
                inquiry_id = 0
            patch = {}
            if body.get("status") is not None:
                if body["status"] not in db.STATUSES:
                    return json_response(422, {"ok": False, "error": "Invalid status"})
                patch["status"] = body["status"]
            if body.get("notes") is not None:
                patch["notes"] = str(body["notes"])[:5000]
            assignee = body.get("assigned_to")
            if assignee is not None and assignee not in ["", *team()]:
                return json_response(422, {"ok": False, "error": "Unknown team member"})
            if not inquiry_id or (not patch and assignee is None):
                return json_response(422, {"ok": False, "error": "Nothing to update"})
            row = db.update_inquiry(inquiry_id, **patch)
            if not row:
                return json_response(404, {"ok": False, "error": "Not found"})
            emails = None
            changed = db.assign_inquiry(inquiry_id, assignee) if assignee is not None else None
            if changed:
                row = changed
                if assignee and row["status"] != "spam":  # never write to a spammer
                    emails = ticket_reassigned(row)
            return json_response(200, {"ok": True, "item": public(row), "emails": emails})
        return json_response(405, {"ok": False}, [("Allow", "GET, PATCH")])
    except Exception as exc:  # noqa: BLE001
        print("admin inquiries failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": "Database error. Is Neon connected?"})


def _cell(value):
    if isinstance(value, datetime):
        s = value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    else:
        s = "" if value is None else str(value)
    if FORMULA_RE.match(s):
        s = "'" + s  # neutralise spreadsheet formula injection
    return '"' + s.replace('"', '""') + '"'


def export(req):
    ok, err = _authed(req)
    if not ok:
        return err
    try:
        rows = db.list_inquiries(limit=1000)
        lines = [",".join(EXPORT_COLS)] + [",".join(_cell(r.get(c)) for c in EXPORT_COLS) for r in map(public, rows)]
        text = "\ufeff" + "\r\n".join(lines)
        name = f'attachment; filename="zebracode-inquiries-{date.today().isoformat()}.csv"'
        return text_response(200, text, "text/csv; charset=utf-8", [("Content-Disposition", name)])
    except Exception as exc:  # noqa: BLE001
        print("export failed:", type(exc).__name__, exc)
        return text_response(500, "Database error")


def health(req):
    """GET /api/health - is the API up and the database reachable? Reveals no secrets."""
    import platform
    out = {"ok": True, "python": platform.python_version(), "database": "not configured"}
    if db.configured():
        try:
            out["database"] = "ok"
            out["server"] = db.ping()
        except Exception as exc:  # noqa: BLE001
            out["ok"] = False
            out["database"] = "error: " + type(exc).__name__
    return json_response(200 if out["ok"] else 503, out)

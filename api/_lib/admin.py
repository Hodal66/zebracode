"""Admin endpoints: login, logout, list/update/archive/delete inquiries, newsletter subscribers, CSV export."""
import csv
import io
import re
import time
from datetime import date, datetime, timezone

from . import academy_store, auth, bookings, calcom, calls, db, second, subscribers
from .core import json_response, text_response
from .newsletter import link
from .ticket_emails import ticket_reassigned
from .tickets import team, ticket_id

FORMULA_RE = re.compile(r"^[=+\-@\t\r]")
EXPORT_COLS = ["ticket", "id", "created_at", "status", "assigned_to", "source", "name", "email", "phone", "company", "country", "service",
               "project_type", "complexity", "timeline", "budget", "page", "estimate_low", "estimate_high",
               "message", "notes", "archived_at", "call_at"]

NOTICES = 30  # how many the bell lists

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
    if req.query.get("do") == "logout" or req.path.endswith("/admin/logout"):  # one function file for both
        return logout(req)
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
        cookies, wrong = second.check(req, body)
        if wrong:
            return json_response(401, {"ok": False, **wrong})
        return json_response(200, {"ok": True}, [("Set-Cookie", auth.create_session_cookie()), *cookies])
    except auth.ConfigError as exc:
        print("login misconfigured:", exc)
        return json_response(500, {"ok": False, "error": "Admin login is not configured yet."})


def logout(req):
    return json_response(200, {"ok": True}, [("Set-Cookie", auth.clear_session_cookie())])


def _body_with_id(req):
    """(body, inquiry id or 0) of a JSON write from our own pages, or (None, 0) if it is not one."""
    if not auth.same_origin_json(req):
        return None, 0
    try:
        body = req.json()
    except ValueError:
        body = {}
    try:
        return body, int(body.get("id"))
    except (TypeError, ValueError):
        return body, 0


def _notice(kind, key, title, text, at, href, todo=False):
    return {"kind": kind, "key": f"{kind}-{key}", "title": title, "text": text, "at": at, "href": href, "todo": todo}


def _enrolments():
    """New students and their payments. Payments that wait for the team are always included, however old."""
    out, waiting = [], academy_store.to_confirm()
    for r in waiting:
        href = f"/admin/academy/#{ticket_id(r['inquiry_id'])}"
        title = f"{r['name']} says they paid" if r["status"] == "reported" else f"Check the amount {r['name']} paid"
        out.append(_notice("payment", r["id"], title, r["course_name"], r.get("reported_at") or r["created_at"], href, todo=True))
    for r in academy_store.registrations(limit=NOTICES):
        href = f"/admin/academy/#{ticket_id(r['inquiry_id'])}"
        out.append(_notice("student", r["id"], f"{r['name']} enrolled", r["course_name"], r["created_at"], href))
        if r["status"] == "paid" and r["flw_id"]:  # paid online; the team confirmed the others itself
            out.append(_notice("paid", r["id"], f"{r['name']} paid online", r["course_name"], r["paid_at"], href))
    return out


def _tickets():
    out = []
    for r in db.list_inquiries(limit=NOTICES):
        if r["status"] == "spam" or r["source"] == "academy":  # enrolments have their own notice
            continue
        title = f"{r['name']} booked a free call" if r["source"] == "call" else f"New request from {r['name']}"
        out.append(_notice("call" if r["source"] == "call" else "ticket", r["id"], title,
                           r.get("service") or r.get("project_type") or f"#{ticket_id(r['id'])}", r["created_at"], f"/admin/#{ticket_id(r['id'])}"))
    return out


def _signups():
    return [_notice("newsletter", r["id"], "New newsletter subscriber", r["email"], r["confirmed_at"], "/admin/#newsletter")
            for r in subscribers.newest(NOTICES)]


def notices():
    """What the bell on every dashboard page shows. One failing source must not hide the others."""
    out = []
    for source in (_enrolments, _tickets, _signups):
        try:
            out += source()
        except Exception as exc:  # noqa: BLE001
            print("notices failed:", source.__name__, type(exc).__name__)
    out.sort(key=lambda n: n["at"], reverse=True)
    out.sort(key=lambda n: not n["todo"])
    todo = sum(n["todo"] for n in out)
    return json_response(200, {"ok": True, "items": out[:max(NOTICES, todo)], "to_confirm": todo})


def _call_changed(before, after):
    """Keep Cal.com in step when a call is given up or taken back. Returns '' or what the team should know."""
    freed = after is None or after["status"] in db.CALL_FREED
    if not before.get("call_at") or freed == (before["status"] in db.CALL_FREED):
        return ""
    if freed:
        problem = calcom.cancel_call(before)
        return f"It could not be cancelled on Cal.com, please cancel it there. {problem}." if problem else ""
    if after["call_at"] > datetime.now(timezone.utc) and not after.get("cal_uid") and calcom.connection():
        problem = calcom.add_call(after, calls.MINUTES)
        return f"It is not on Cal.com. {problem}." if problem else ""
    return ""


def inquiries(req):
    ok, err = _authed(req)
    if not ok:
        return err
    try:
        if req.query.get("do") == "calcom" or req.path.endswith("/admin/calcom"):
            return calcom.admin(req, calls.MINUTES)
        if req.query.get("do") == "reminders":
            from . import reminders  # here, because it needs the Academy, which needs this module
            return reminders.admin(req)
        if req.method == "POST":
            body, inquiry_id = _body_with_id(req)
            if body is None or body.get("add_to_cal") is not True:
                return json_response(400, {"ok": False, "error": "Bad request"})
            return bookings.add_to_cal(inquiry_id)
        if req.method == "GET":
            if req.query.get("view") == "notices":
                return notices()
            if req.query.get("view") == "calendar":
                return bookings.calendar(req)
            status = req.query.get("status", "")
            status = status if status in db.STATUSES else ""
            q = req.query.get("q", "")[:100]
            items = db.list_inquiries(status=status, q=q, archived=req.query.get("archived") == "1")
            return json_response(200, {"ok": True, "items": [public(r) for r in items], "counts": db.status_counts(),
                                       "archived": db.archived_count(), "team": list(team())})
        if req.method == "PATCH":
            body, inquiry_id = _body_with_id(req)
            if body is None:
                return json_response(400, {"ok": False, "error": "Bad request"})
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
            archived = body.get("archived")
            if archived is not None and not isinstance(archived, bool):
                return json_response(422, {"ok": False, "error": "Invalid archived value"})
            if not inquiry_id or (not patch and assignee is None and archived is None):
                return json_response(422, {"ok": False, "error": "Nothing to update"})
            before = db.get_inquiry(inquiry_id)
            if (before and before.get("call_at") and not before.get("cal_uid") and before["status"] in db.CALL_FREED
                    and patch.get("status", "lost") not in db.CALL_FREED and calls.clashes(before["call_at"], calcom.busy(fresh=True))):
                raise db.TimeTaken
            row = db.update_inquiry(inquiry_id, **patch)
            if not before or not row:
                return json_response(404, {"ok": False, "error": "Not found"})
            warning = _call_changed(before, row)
            if archived is not None:
                row = db.archive_inquiry(inquiry_id, archived) or row
            emails = None
            changed = db.assign_inquiry(inquiry_id, assignee) if assignee is not None else None
            if changed:
                row = changed
                if assignee and row["status"] != "spam":  # never write to a spammer
                    emails = ticket_reassigned(row)
            return json_response(200, {"ok": True, "item": public(row), "emails": emails, "warning": warning})
        if req.method == "DELETE":
            body, inquiry_id = _body_with_id(req)
            if body is None:
                return json_response(400, {"ok": False, "error": "Bad request"})
            before = db.get_inquiry(inquiry_id) if inquiry_id else None
            if not before or not db.delete_inquiry(inquiry_id):
                return json_response(404, {"ok": False, "error": "Not found"})
            return json_response(200, {"ok": True, "warning": _call_changed(before, None)})
        return json_response(405, {"ok": False}, [("Allow", "GET, POST, PATCH, DELETE")])
    except db.TimeTaken:
        return json_response(409, {"ok": False, "error": "Another call is now booked at that time, so this one stays closed."})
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
        rows = db.list_inquiries(limit=1000, archived=None)
        lines = [",".join(EXPORT_COLS)] + [",".join(_cell(r.get(c)) for c in EXPORT_COLS) for r in map(public, rows)]
        text = "\ufeff" + "\r\n".join(lines)
        name = f'attachment; filename="zebracode-inquiries-{date.today().isoformat()}.csv"'
        return text_response(200, text, "text/csv; charset=utf-8", [("Content-Disposition", name)])
    except Exception as exc:  # noqa: BLE001
        print("export failed:", type(exc).__name__, exc)
        return text_response(500, "Database error")


SUBSCRIBER_COLS = ["email", "language", "confirmed_at", "unsubscribe_link"]


def subscriber_list(req):
    """Newsletter subscribers. ?format=csv downloads the confirmed ones, each with their unsubscribe link."""
    ok, err = _authed(req)
    if not ok:
        return err
    try:
        if req.query.get("do") == "newsletters":
            from .newsletter_send import dashboard  # writing and sending
            return dashboard(req)
        if req.method == "GET":
            rows = subscribers.everyone()
            if req.query.get("format") == "csv":
                out = [{**r, "language": r["lang"], "unsubscribe_link": link("unsubscribe", r["token"])}
                       for r in rows if r["status"] == "confirmed"]
                lines = [",".join(SUBSCRIBER_COLS)] + [",".join(_cell(r[c]) for c in SUBSCRIBER_COLS) for r in out]
                name = f'attachment; filename="zebracode-newsletter-{date.today().isoformat()}.csv"'
                return text_response(200, "\ufeff" + "\r\n".join(lines), "text/csv; charset=utf-8", [("Content-Disposition", name)])
            shown = ("id", "email", "lang", "status", "page", "created_at", "confirmed_at", "unsubscribed_at")
            return json_response(200, {"ok": True, "items": [{k: r[k] for k in shown} for r in rows]})
        if req.method == "DELETE":
            body, subscriber_id = _body_with_id(req)
            if body is None:
                return json_response(400, {"ok": False, "error": "Bad request"})
            if not subscriber_id or not subscribers.delete(subscriber_id):
                return json_response(404, {"ok": False, "error": "Not found"})
            return json_response(200, {"ok": True})
        return json_response(405, {"ok": False}, [("Allow", "GET, DELETE")])
    except Exception as exc:  # noqa: BLE001
        print("admin subscribers failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": "Database error. Is Neon connected?"})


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

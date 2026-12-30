"""Write a newsletter in the dashboard and send it to the confirmed subscribers through Resend.

Resend's free plan allows 100 emails a day for everything the site sends, so an issue goes out in daily parts:
``daily()`` (called by the scheduled job) or the dashboard sends the next part. The text may use a few marks:
``# heading``, ``- list item``, ``**bold**``, ``[text](https://link)``. Everything else is shown as typed.
"""
import hashlib
import html
import importlib.util
import json
import os
import re
import time
import urllib.error
import urllib.request

from . import newsletter_store as store
from . import subscribers
from .auth import same_origin_json
from .core import json_response
from .inquiry import EMAIL_RE, clean
from .newsletter import SITE_URL, link
from .newsletter_text import TEXT
from .ticket_emails import SUPPORT_ADDRESS

API = "https://api.resend.com"
PER_DAY = 40            # newsletter emails a day; NEWSLETTER_PER_DAY in Vercel changes it, for a paid Resend plan
WITH_CONFIRMATIONS = 50  # newsletters and signup confirmations together, on the free plan
STOP_AT_USED = 60       # stop once this many emails of any kind went out today, as counted by Resend
BATCH = 10
SECONDS = 20            # one request sends for at most about this long
MAX_BODY = 20000
ADDRESS = "ZEBRACODE, Kigali, Kicukiro, Giporoso, KK18, Rwanda"
_INLINE = re.compile(r"\[([^\]\n]+)\]\(((?:https?://|mailto:)[^\s)]+)\)|(https?://[^\s<>]*[^\s<>.,;:!?)\]'\"])|\*\*(.+?)\*\*")


# ---------- the email
def _inline(text):
    out, at = [], 0
    for m in _INLINE.finditer(text):
        out.append(html.escape(text[at:m.start()]))
        label, url, bare, bold = m.groups()
        if bold:
            out.append(f"<strong>{_inline(bold)}</strong>")
        else:
            out.append(f'<a href="{html.escape(url or bare)}" style="color:#2459c9">{html.escape(label or bare)}</a>')
        at = m.end()
    return "".join(out) + html.escape(text[at:])


def body_html(body):
    out, para, items = [], [], []

    def flush():
        if para:
            out.append('<p style="margin:0 0 16px">' + "<br>".join(map(_inline, para)) + "</p>")
        if items:
            out.append('<ul style="margin:0 0 16px;padding-left:22px">' + "".join(f"<li>{_inline(i)}</li>" for i in items) + "</ul>")
        para.clear()
        items.clear()
    for raw in body.splitlines():
        line = raw.strip()
        if line.startswith("# "):
            flush()
            out.append(f'<h2 style="font-size:20px;line-height:1.3;margin:24px 0 10px;color:#0f141c">{_inline(line[2:])}</h2>')
        elif line.startswith("- "):
            if para:
                flush()
            items.append(line[2:])
        elif line:
            if items:
                flush()
            para.append(line)
        else:
            flush()
    flush()
    return "".join(out)


def _plain(body):
    return _INLINE.sub(lambda m: f"{m[1]} ({m[2]})" if m[1] else m[3] or m[4], body)


def compose(subject, body, lang, leave_url):
    """The html and text of one person's email."""
    t = TEXT[lang]
    page = (f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width">'
            f'<title>{html.escape(subject)}</title></head><body style="margin:0;background:#ffffff">'
            '<div style="font-family:Arial,Helvetica,sans-serif;font-size:16px;line-height:1.6;color:#1b2430;max-width:600px;margin:0 auto;padding:24px 20px">'
            f'<p style="margin:0 0 24px;font-weight:bold;letter-spacing:1px"><a href="{SITE_URL}" style="color:#2459c9;text-decoration:none">ZEBRACODE</a></p>'
            f'{body_html(body)}'
            '<div style="border-top:1px solid #d9dee7;margin-top:28px;padding-top:16px;font-size:13px;color:#5d636e">'
            f'<p style="margin:0 0 6px">{html.escape(t["why"])} <a href="{html.escape(leave_url)}" style="color:#5d636e">{html.escape(t["leave_q"])}</a></p>'
            f'<p style="margin:0">{ADDRESS}</p></div></div></body></html>')
    return page, f'{_plain(body)}\n\n----------\n{t["why"]}\n{t["leave_q"]}: {leave_url}\n{ADDRESS}'


def _email(issue, person):
    url = link("unsubscribe", person["token"])
    page, text = compose(issue["subject"], issue["body"], person["lang"], url)
    return {"from": os.environ["NOTIFY_FROM"], "to": [person["email"]], "reply_to": SUPPORT_ADDRESS, "subject": issue["subject"],
            "html": page, "text": text,
            "headers": {"List-Unsubscribe": f"<{url}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}}


# ---------- Resend
def not_ready():
    """Why nothing can be sent, or an empty string."""
    sender = os.environ.get("NOTIFY_FROM") or ""
    if not os.environ.get("RESEND_API_KEY") or not sender or "@resend.dev" in sender.lower():
        return "Email is not set up: RESEND_API_KEY and NOTIFY_FROM are needed in Vercel."
    return ""


def _post(path, payload):
    """(HTTP status or 0 when unreachable, Resend's error name, emails used today or None). Never raises.
    The same payload has the same idempotency key, so repeating a request within a day sends nothing twice."""
    data = json.dumps(payload).encode()
    req = urllib.request.Request(API + path, data=data, method="POST", headers={
        "Authorization": f"Bearer {os.environ['RESEND_API_KEY']}", "Content-Type": "application/json",
        "User-Agent": "newsletter/1.0", "Idempotency-Key": "newsletter-" + hashlib.sha256(data).hexdigest()})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            r.read()
            status, name, headers = r.status, "", r.headers
    except urllib.error.HTTPError as exc:
        status, headers = exc.code, exc.headers or {}
        try:
            name = str(json.loads(exc.read().decode()).get("name", ""))
        except Exception:  # noqa: BLE001
            name = ""
    except Exception as exc:  # noqa: BLE001
        print("newsletter: Resend could not be reached:", type(exc).__name__)
        return 0, "", None
    used = str(headers.get("x-resend-daily-quota") or "")
    return status, name, int(used) if used.isdigit() else None


def _problem(status, name):
    if name in ("daily_quota_exceeded", "monthly_quota_exceeded"):
        return f"Resend's {name.split('_')[0]} email limit is reached."
    if status in (401, 403):
        return "Resend refused the API key or the sender address."
    return f"The email service answered {status}." if status else "The email service could not be reached."


# ---------- sending
def _limit():
    """(newsletter emails a day, whether that is the owner's own setting)."""
    own = os.environ.get("NEWSLETTER_PER_DAY", "")
    return (int(own), True) if own.isdigit() and int(own) else (PER_DAY, False)


def left_today():
    limit, own = _limit()
    sent = store.sent_today()
    return max(0, limit - sent if own else min(limit - sent, WITH_CONFIRMATIONS - sent - subscribers.sends_today()))


def send_part(newsletter_id):
    """Send the next part of an issue. Returns why it stopped: done, limit, problem, more or busy."""
    if not store.take(newsletter_id):
        return "busy"
    until, problem, why = time.monotonic() + SECONDS, "", "more"
    try:
        while time.monotonic() < until:
            issue = store.get(newsletter_id)
            if issue["status"] != "sending":  # stopped from the dashboard
                why = "done"
                break
            left = 0 if store.on_hold(issue) else left_today()
            if not left and store.waiting(newsletter_id):
                why = "limit"
                break
            people = store.next_people(newsletter_id, min(BATCH, left or 1))
            if not people:
                store.move(newsletter_id, ["sending"], "sent")
                why = "done"
                break
            status, name, used = _post("/emails/batch", [_email(issue, p) for p in people])
            if status in (400, 422):  # one bad address makes Resend refuse all of them, so try each alone
                for p in people:
                    status, name, used = _post("/emails", _email(issue, p))
                    if status and (status < 300 or status in (400, 422)):
                        store.mark(newsletter_id, [p["id"]], "sent" if status < 300 else "failed")
                        status = 200
                    else:
                        break
                    time.sleep(0.15)  # Resend takes 10 requests a second
            elif 200 <= status < 300:
                store.mark(newsletter_id, [p["id"] for p in people], "sent")
            if not 200 <= status < 300:  # these people stay claimed and are tried again next time
                problem, why = _problem(status, name), "problem"
                print("newsletter paused:", status, name)
                break
            if used is not None and used >= STOP_AT_USED and not _limit()[1]:
                store.hold(newsletter_id)  # the next round stops, or finishes if that was the last part
        return why
    finally:
        store.release(newsletter_id, problem)


def daily():
    """For the scheduled job: go on with an issue that is not finished. Safe to call often; never raises."""
    if os.environ.get("VERCEL_ENV", "production") != "production":  # previews share the live database
        return "nothing"
    try:
        issue = store.current()
        if not issue or not_ready():
            return "nothing"
        return send_part(issue["id"])
    except Exception as exc:  # noqa: BLE001
        print("newsletter daily failed:", type(exc).__name__, exc)
        return "problem"


# ---------- dashboard: /api/admin/subscribers?do=newsletters (admin.py checks the session)
def _automatic():
    """Is the scheduled job that calls daily() part of this deployment?"""
    return importlib.util.find_spec("api._lib.reminders") is not None


def _view(row):
    out = {k: row[k] for k in ("id", "subject", "body", "audience", "status", "sent", "failed", "problem", "updated_at", "started_at", "finished_at")}
    return {**out, "waiting": store.waiting(row["id"]) if row["status"] in ("sending", "stopped") else 0}


def _error(status, text, errors=None):
    return json_response(status, {"ok": False, "error": text, "errors": errors or {}})


def _fields(b):
    subject = " ".join(clean(b.get("subject"), 150).split())
    body = clean(str(b.get("body") or "").replace("\r\n", "\n"), MAX_BODY)
    return subject, body, b.get("audience") if b.get("audience") in TEXT else ""


def dashboard(req):
    if req.method == "GET":
        limit, _ = _limit()
        return json_response(200, {"ok": True, "items": [_view(r) for r in store.everything()], "per_day": limit, "left_today": left_today(),
                                   "automatic": _automatic(), "not_ready": not_ready(),
                                   "test_to": os.environ.get("NOTIFY_EMAIL") or os.environ.get("ADMIN_EMAIL") or ""})
    if req.method != "POST":
        return json_response(405, {"ok": False}, [("Allow", "GET, POST")])
    if not same_origin_json(req):
        return _error(400, "Bad request")
    try:
        b = req.json()
        newsletter_id = int(b.get("id") or 0)
    except (TypeError, ValueError):
        return _error(400, "Bad request")
    action = b.get("action")
    if action in ("preview", "save", "test"):
        subject, body, audience = _fields(b)
        if action == "preview":
            return json_response(200, {"ok": True, "html": compose(subject, body, audience or "en", "#")[0]})
        errors = {k: v for k, v in (("subject", "" if subject else "Write a subject."), ("body", "" if body else "Write the newsletter.")) if v}
        if errors:
            return _error(422, "Please fill in the marked fields.", errors)
        if action == "save":
            row = store.save(newsletter_id, subject, body, audience)
            return json_response(200, {"ok": True, "item": _view(row)}) if row else _error(409, "This newsletter was already sent or deleted.")
        to = clean(b.get("to"), 200)
        if not EMAIL_RE.match(to):
            return _error(422, "Enter a valid address for the test.", {"to": "Enter a valid email address."})
        if not_ready():
            return _error(503, not_ready())
        person = {"email": to, "lang": audience or "en", "token": "test"}
        payload = _email({"subject": "[Test] " + subject, "body": body}, person)
        payload["headers"]["X-Entity-Ref-ID"] = str(time.time())  # a repeated test is a new email
        status, name, _ = _post("/emails", payload)
        return json_response(200, {"ok": True}) if 200 <= status < 300 else _error(502, "Not sent. " + _problem(status, name))
    row = store.get(newsletter_id)
    if not row:
        return _error(404, "Not found")
    if action == "delete":
        return json_response(200, {"ok": True}) if store.delete_draft(newsletter_id) else _error(409, "Only drafts can be deleted.")
    if action == "stop":
        store.move(newsletter_id, ["sending"], "stopped")
        return json_response(200, {"ok": True, "item": _view(store.get(newsletter_id))})
    if action == "send":  # start, go on after a stop, or send the next part
        if not_ready():
            return _error(503, not_ready())
        if row["status"] == "sent":
            return _error(409, "This newsletter was already sent.")
        if row["status"] != "sending":
            if store.current():
                return _error(409, "Another newsletter is still being sent. Wait until it is finished, or stop it first.")
            if not store.waiting(newsletter_id):
                return _error(422, "There is nobody to send this to yet.")
            store.move(newsletter_id, ["draft", "stopped"], "sending")
        why = send_part(newsletter_id)
        return json_response(200, {"ok": True, "why": why, "item": _view(store.get(newsletter_id))})
    return _error(400, "Bad request")

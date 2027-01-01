"""/api/newsletter: signup from the website footer, and the confirm / unsubscribe links in emails.

Opening a link only shows a button (mail scanners open links too); pressing it sends the POST that
changes something. A POST to an unsubscribe link also is what mail apps send for one-click unsubscribe.
"""
import html

from . import subscribers
from .auth import client_ip_hash, same_origin_json
from .core import json_response, text_response
from .inquiry import EMAIL_RE, clean
from .messages import (BAD_REQUEST, CONFIRMATION_FAILED, EMAIL_INVALID, EMAIL_REQUIRED, METHOD_NOT_ALLOWED,
                       RATE_LIMITED, VALIDATION_FAILED)
from .newsletter_text import TEXT
from .ticket_emails import _send

SITE_URL = "https://zebracode.app"
MAX_PER_DAY = 40  # confirmation emails in 24 hours: Resend's free plan allows 100 a day, and tickets need the rest


def link(action, token):
    return f"{SITE_URL}/api/newsletter?{action}={token}"


def _send_confirmation(row):
    t = TEXT[row["lang"]]
    return _send("newsletter confirmation", row["email"], t["subject"], [t["hello"], t["ask"]],
                 link=(t["confirm_b"], link("confirm", row["token"])), closing=[t["ignore"], t["sign"]])


def subscribe(req):
    if not same_origin_json(req):
        return json_response(400, {"ok": False, "error": BAD_REQUEST})
    try:
        b = req.json()
    except ValueError:
        return json_response(400, {"ok": False, "error": BAD_REQUEST})
    if clean(b.get("website"), 200):  # honeypot, as in inquiry.py
        return json_response(200, {"ok": True})
    email = clean(b.get("email"), 200).lower()
    error = EMAIL_REQUIRED if not email else "" if EMAIL_RE.match(email) else EMAIL_INVALID
    if error:
        return json_response(422, {"ok": False, "error": VALIDATION_FAILED, "errors": {"email": error}})
    lang = b.get("lang") if b.get("lang") in ("en", "fr", "sw", "rw") else "en"
    try:
        ip_hash = client_ip_hash(req)
        if subscribers.recent_count_by_ip(ip_hash) >= 5:
            return json_response(429, {"ok": False, "error": RATE_LIMITED})
        if subscribers.sends_today() >= MAX_PER_DAY:
            print("newsletter: daily confirmation limit reached")
            return json_response(503, {"ok": False, "error": CONFIRMATION_FAILED})
        row = subscribers.request(email, lang, clean(b.get("page"), 200), ip_hash)
        if row and not _send_confirmation(row)["sent"]:
            subscribers.send_failed(row["id"])
            return json_response(503, {"ok": False, "error": CONFIRMATION_FAILED})
        return json_response(200, {"ok": True})  # the same answer for a known address: never reveal who subscribes
    except Exception as exc:  # noqa: BLE001
        print("newsletter signup failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": CONFIRMATION_FAILED})


def _page(status, lang, key, row=None, button=None):
    t = TEXT[lang]
    text = html.escape(t[key[1]].format(email=row["email"] if row else ""))
    home = "/" if lang == "en" else f"/{lang}/"
    # The form has no action, so it posts back to this same link.
    action = (f'<form method="post"><button class="btn btn-solid" type="submit">{html.escape(t[button])}</button></form>' if button
              else f'<a class="btn btn-solid" href="{home}">{html.escape(t["home"])}</a>')
    title = html.escape(t[key[0]])
    # no-referrer: the secret in this address must not reach other pages or analytics
    return text_response(status, f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex, nofollow"><meta name="referrer" content="no-referrer">
<title>{title} | ZEBRACODE</title><link rel="stylesheet" href="/assets/site.css"></head>
<body><main class="nl-page"><p class="nl-brand">ZEBRACODE</p><h1>{title}</h1><p>{text}</p>{action}</main></body></html>""",
                         "text/html; charset=utf-8")


def _from_link(req, action, token):
    lang = "en"
    try:
        row = subscribers.by_token(token) if token else None
        lang = row["lang"] if row else "en"
        if action == "confirm":
            if req.method == "POST" and row:
                row = subscribers.confirm(token)
            if not row or row["status"] == "unsubscribed":
                return _page(404, lang, ("invalid", "invalid_p"))
            if row["status"] == "confirmed":
                return _page(200, lang, ("confirmed", "confirmed_p"), row)
            return _page(200, lang, ("confirm_q", "confirm_p"), row, "confirm_b")
        if req.method == "POST" and row:
            row = subscribers.unsubscribe(token)
        if not row:
            return _page(404, lang, ("invalid", "invalid_p"))
        if row["status"] == "unsubscribed":
            return _page(200, lang, ("left", "left_p"), row)
        return _page(200, lang, ("leave_q", "leave_p"), row, "leave_b")
    except Exception as exc:  # noqa: BLE001
        print("newsletter link failed:", type(exc).__name__, exc)
        return _page(500, lang, ("error", "error_p"))


def handle(req):
    if req.query.get("do") == "visit":  # one function file for both, see visits.py
        from . import visits
        return visits.handle(req)
    action = next((a for a in ("confirm", "unsubscribe") if a in req.query), None)
    if action and req.method in ("GET", "HEAD", "POST"):
        return _from_link(req, action, req.query[action])
    if req.method != "POST":
        return json_response(405, {"ok": False, "error": METHOD_NOT_ALLOWED}, [("Allow", "POST")])
    return subscribe(req)

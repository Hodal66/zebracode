"""Ticket emails to the customer and the assigned team member, sent through Resend.

Sending functions return {"sent": bool, "reason": str} and never raise: an email problem must not
lose an inquiry or block an update in the dashboard. The team alert lives in notify.py.
"""
import html
import json
import os
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from . import db
from .calls import spoken
from .notify import notify_new_inquiry
from .telegram import alert_opened, alert_reassigned
from .tickets import team, ticket_id

SUPPORT_ADDRESS = "info@zebracode.app"
ADMIN_URL = "https://zebracode.app/admin/"
MAX_CUSTOMER_TICKETS_PER_HOUR = 3  # per address, so the form cannot be used to flood somebody's inbox
SIGNATURE = "Sincerely,\nZebra Code Service Desk"
KEEP_ID = "Please include this ticket ID in all your communications with us, by mentioning it in the subject."


def _send(kind, to, subject, paragraphs, message=None, reply_to=SUPPORT_ADDRESS, link=None, closing=()):
    """A plain, letter-style email. All text is plain and escaped here. ``link`` is (label, url), then ``closing`` paragraphs."""
    key, sender = os.environ.get("RESEND_API_KEY"), os.environ.get("NOTIFY_FROM") or ""
    if not key:
        return {"sent": False, "reason": "email is not configured"}
    if not sender or "@resend.dev" in sender.lower():  # Resend's test sender only reaches the account owner
        return {"sent": False, "reason": "NOTIFY_FROM is not set to a verified sender"}
    def as_html(items):
        return "".join(f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>" for p in items)

    text = "\n\n".join([*paragraphs, *([link[1]] if link else []), *closing])
    body = as_html(paragraphs)
    if link:
        body += (f'<p><a href="{html.escape(link[1])}" style="display:inline-block;padding:12px 22px;border-radius:6px;'
                 f'background:#2f6fed;color:#ffffff;font-weight:bold;text-decoration:none">{html.escape(link[0])}</a></p>')
    body += as_html(closing)
    if message:
        text += "\n\n----------\nTicket message:\n" + message
        body += ('<hr style="border:0;border-top:1px solid #d9dee7;margin:24px 0"><p><b>Ticket message:</b></p>'
                 f'<p style="white-space:pre-wrap">{html.escape(message)}</p>')
    page = ('<div style="font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.6;color:#1b2430;'
            f'max-width:600px">{body}</div>')
    payload = {"from": sender, "to": [to], "reply_to": reply_to, "subject": subject, "html": page, "text": text}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(payload).encode(), method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "contact-form/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:  # never blocks success for long
            r.read()
        return {"sent": True, "reason": ""}
    except urllib.error.HTTPError as exc:
        reason = f"the email service answered {exc.code}"
    except Exception as exc:  # noqa: BLE001 - an email must never break the inquiry
        reason = f"the email service could not be reached ({type(exc).__name__})"
    print(f"{kind} email failed: {reason}")  # no addresses in the logs
    return {"sent": False, "reason": reason}


def _one_line(value):
    return " ".join(str(value or "").split())


def ticket_message(row):
    """What the customer submitted, as plain text."""
    estimate = f"${row['estimate_low']} – ${row['estimate_high']}" if row.get("estimate_low") else ""
    lines = [("Call", spoken(row.get("call_at"))), ("Service", row.get("service")), ("Project type", row.get("project_type")),
             ("Complexity", row.get("complexity")), ("Timeline", row.get("timeline")),
             ("Budget", row.get("budget")), ("Estimate", estimate)]
    details = "\n".join(f"{k}: {_one_line(v)}" for k, v in lines if v)
    return "\n\n".join(p for p in (details, str(row.get("message") or "").strip()) if p)


def _alert_team(row):
    return notify_new_inquiry({**row, "id": ticket_id(row["id"]), "name": _one_line(row["name"])})


def _created_to_customer(row):
    tid = ticket_id(row["id"])
    if row.get("call_at"):
        return _send("call booked", row["email"], f"Your free call is booked #{tid}", [
            f"Dear {_one_line(row['name'])},",
            f"Your free call with us is booked for {spoken(row['call_at'])}. We will call you on {_one_line(row['phone'])}, by phone or WhatsApp.",
            "If you need to change or cancel it, reply to this email.",
            f"Your ticket ID is #{tid} and a copy of your booking is included below.",
            KEEP_ID, SIGNATURE,
        ], ticket_message(row))
    return _send("ticket created", row["email"], f"Ticket created #{tid}", [
        f"Dear {_one_line(row['name'])},",
        f"Your ticket ID is #{tid} and a copy of your original message is included below.",
        KEEP_ID, SIGNATURE,
    ], ticket_message(row))


def _assigned_to_customer(row):
    tid = ticket_id(row["id"])
    return _send("ticket assigned", row["email"], f"Your ticket #{tid} has been assigned", [
        f"Dear {_one_line(row['name'])},",
        f"Your ticket #{tid} has now been assigned to {row['assigned_to']}.",
        KEEP_ID, SIGNATURE,
    ])


def _assigned_to_member(row):
    to = team().get(row["assigned_to"])
    if not to:
        return {"sent": False, "reason": f"no address for {row['assigned_to']} in TICKET_TEAM"}
    tid = ticket_id(row["id"])
    contact = [("Name", row.get("name")), ("Email", row.get("email")), ("Phone", row.get("phone")),
               ("Company", row.get("company")), ("Country", row.get("country"))]
    return _send("assignee", to, f"Ticket #{tid} has been assigned to you", [
        f"Hello {row['assigned_to']},",
        f"Ticket #{tid} has been assigned to you. Reply to this email to answer the customer directly.",
        "\n".join(f"{k}: {_one_line(v)}" for k, v in contact if v),
        f"Open the dashboard: {ADMIN_URL}",
    ], ticket_message(row), reply_to=row["email"])


def _together(row, *senders):
    """Send several emails at the same time, so the visitor does not wait for each one in turn."""
    with ThreadPoolExecutor(max_workers=len(senders)) as pool:
        return [f.result() for f in [pool.submit(fn, row) for fn in senders]]


def _may_email_customer(row):
    try:
        return db.recent_count_by_address(row["email"], 60) <= MAX_CUSTOMER_TICKETS_PER_HOUR
    except Exception as exc:  # noqa: BLE001 - the inquiry is already saved; only the emails are at stake
        print("customer emails skipped:", type(exc).__name__)
        return False


def ticket_opened(row):
    """Everything that goes out when a form is sent: "created" first, then "assigned"."""
    if not os.environ.get("RESEND_API_KEY"):
        alert_opened(row)  # Telegram works on its own too
        return
    customer = _may_email_customer(row)
    _together(row, _alert_team, alert_opened, *([_created_to_customer] if customer else []))
    if row.get("assigned_to"):
        _together(row, _assigned_to_member, *([_assigned_to_customer] if customer else []))


def ticket_reassigned(row):
    """Tell the customer and the team member after a change in the dashboard. Returns both results."""
    customer, member, _ = _together(row, _assigned_to_customer, _assigned_to_member, alert_reassigned)
    return {"customer": customer, "member": member}

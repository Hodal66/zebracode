"""Ticket alerts in the team's Telegram group. Off until TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set.

Only the ticket ID, who has it, the customer's name, the service and the time of a booked call go to Telegram. Contact details
and the message stay in the email and the dashboard.
"""
import json
import os
import urllib.error
import urllib.request

from .calls import spoken
from .tickets import ticket_id

ADMIN_URL = "https://zebracode.app/admin/"


def _post(token, chat_id, text):
    payload = {"chat_id": chat_id, "text": text, "link_preview_options": {"is_disabled": True}}  # plain text: no markup
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=json.dumps(payload).encode(),
                                 method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=8) as r:
        r.read()


def _new_chat_id(exc):
    """Telegram gives a group a new ID when it becomes a supergroup, and names it in the error."""
    try:
        return json.loads(exc.read())["parameters"]["migrate_to_chat_id"]
    except Exception:  # noqa: BLE001 - any other error has no new ID
        return None


def send(text):
    """Returns True if the group got the message. Never raises, and never logs the token (it is in the URL)."""
    token, chat_id = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False
    try:
        try:
            _post(token, chat_id, text)
        except urllib.error.HTTPError as exc:
            moved = _new_chat_id(exc) if exc.code == 400 else None
            if not moved:
                raise
            print(f"telegram: the group has a new ID, set TELEGRAM_CHAT_ID to {moved}")
            _post(token, moved, text)
        return True
    except urllib.error.HTTPError as exc:
        print(f"telegram alert failed: Telegram answered {exc.code}")
    except Exception as exc:  # noqa: BLE001 - an alert must never break the inquiry
        print(f"telegram alert failed: {type(exc).__name__}")
    return False


def _alert(title, row):
    lines = [("Assigned to", row.get("assigned_to") or "nobody yet"), ("Customer", row.get("name")),
             ("Service", row.get("service") or row.get("project_type")),
             ("Call", spoken(row.get("call_at")))]
    details = "\n".join(f"{k}: {' '.join(str(v).split())}" for k, v in lines if v)
    return send(f"{title} #{ticket_id(row['id'])}\n{details}\n\nOpen the dashboard: {ADMIN_URL}")


def alert_opened(row):
    return _alert("Free call booked" if row.get("call_at") else "New ticket", row)


def alert_reassigned(row):
    return _alert("Ticket reassigned", row)

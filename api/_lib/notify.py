"""Optional email alert through Resend. Silently skipped if RESEND_API_KEY is not set."""
import html
import json
import os
import urllib.request

from .calls import spoken


def notify_new_inquiry(row):
    key = os.environ.get("RESEND_API_KEY")
    if not key:
        return {"sent": False, "reason": "not configured"}
    to = os.environ.get("NOTIFY_EMAIL") or "zebracode25@gmail.com"
    sender = os.environ.get("NOTIFY_FROM") or "ZEBRACODE <onboarding@resend.dev>"
    est = f"${row.get('estimate_low')} – ${row.get('estimate_high')}" if row.get("estimate_low") else ""
    lines = [
        ("Source", row.get("source")), ("Name", row.get("name")), ("Email", row.get("email")),
        ("Phone", row.get("phone")), ("Company", row.get("company")), ("Country", row.get("country")),
        ("Service", row.get("service")), ("Project type", row.get("project_type")),
        ("Complexity", row.get("complexity")), ("Timeline", row.get("timeline")),
        ("Budget", row.get("budget")), ("Call", spoken(row.get("call_at"))), ("Page", row.get("page")), ("Estimate", est),
    ]
    rows = "".join(f"<tr><td><b>{k}</b></td><td>{html.escape(str(v))}</td></tr>" for k, v in lines if v)
    body = (f"<h2>New ZEBRACODE inquiry #{row.get('id')}</h2><table cellpadding=\"6\">{rows}</table>"
            f"<p style=\"white-space:pre-wrap\">{html.escape(str(row.get('message') or ''))}</p>")
    payload = json.dumps({"from": sender, "to": [to], "reply_to": row.get("email"),
                          "subject": f"New inquiry from {row.get('name')}", "html": body}).encode()
    req = urllib.request.Request("https://api.resend.com/emails", data=payload, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "zebracode-site/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:  # never blocks success for long
            return {"sent": 200 <= r.status < 300, "status": r.status}
    except Exception as exc:  # noqa: BLE001 - notification must never break the inquiry
        return {"sent": False, "reason": str(exc)}

"""Ticket IDs and the team members tickets are assigned to."""
import os
import re
from email.utils import getaddresses

PREFIX = "ZC"
TICKET_RE = re.compile(r"^#?" + PREFIX + r"0*([1-9]\d{0,8})$", re.I)
# Used until TICKET_TEAM is set. Keep in step with the team in zebracode/site.py (a test checks it).
DEFAULT_TEAM = ("Muheto Hodal", "Muhire Gilbert", "Hakizimana Pascal")


def ticket_id(inquiry_id):
    return f"{PREFIX}{int(inquiry_id):08d}"


def parse_ticket(text):
    """'#ZC00000042' -> 42, or None. Lets the dashboard search find a ticket by its ID."""
    m = TICKET_RE.match(str(text or "").strip())
    return int(m.group(1)) if m else None


def team():
    """{name: address} from TICKET_TEAM="Name <address>, Name <address>". The address is '' when unknown.

    Addresses live in an environment variable because this repository is public.
    """
    raw = os.environ.get("TICKET_TEAM", "").strip()
    out = {}
    for name, address in getaddresses([raw]) if raw else []:
        if name.strip() and "@" in address:
            out[name.strip()] = address.strip()
    return out or {name: "" for name in DEFAULT_TEAM}


def next_assignee(inquiry_id):
    """Take turns through the team, or None while nobody can be emailed.

    A customer must not be told that somebody has their ticket when that person was never told.
    """
    names = [name for name, address in team().items() if address]
    return names[(int(inquiry_id) - 1) % len(names)] if names else None

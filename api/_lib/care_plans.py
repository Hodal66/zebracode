"""Monthly website care plans: edited in the dashboard, shown on /care-plans/.

All plans are saved together as one JSON document (there are at most MAX_PLANS), so a save is atomic
and the order on the page is the order in the list. Until the first save the page gets DEFAULTS, which
are drafts: hidden, and without prices, so nothing is promised to visitors before the team decides.
"""
import copy
import json

from . import auth, db
from .core import json_response

CURRENCIES = ("RWF", "USD")
MAX_PLANS = 4
MAX_ITEMS = 12
MAX_PRICE = 100_000_000

DEFAULTS = {
    "currency": "RWF",
    "plans": [
        {"name": "Essential", "summary": "For a small website that rarely changes.", "price": None, "popular": False, "visible": False,
         "items": ["Hosting and SSL certificate", "Security and software updates", "Monthly backup", "Checks that your website is online", "Email support"]},
        {"name": "Standard", "summary": "For a business website that changes every month.", "price": None, "popular": True, "visible": False,
         "items": ["Everything in Essential", "Weekly backup", "Up to 2 hours of content changes a month", "Short monthly report", "WhatsApp support"]},
        {"name": "Plus", "summary": "For online stores and busy websites.", "price": None, "popular": False, "visible": False,
         "items": ["Everything in Standard", "Daily backup", "Up to 5 hours of changes a month", "Priority support", "Improvement review every 3 months"]},
    ],
}

SCHEMA = """CREATE TABLE IF NOT EXISTS care_plans (
    id         INTEGER PRIMARY KEY CHECK (id = 1),
    data       TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
)"""

_memory = None
_ready = False


class Invalid(ValueError):
    """The message is shown to the admin."""


def default_strings():
    """Draft texts, for the translation catalog. Text typed in the dashboard is shown as typed."""
    out = []
    for p in DEFAULTS["plans"]:
        out += [p["name"], p["summary"], *p["items"]]
    return out


def reset_memory():
    """Test helper."""
    global _memory
    _memory = None


def _init():
    global _ready
    if not _ready:
        db._query(SCHEMA, fetch="none")
        _ready = True


def load():
    """(document, saved). saved is False while the drafts have never been edited."""
    if db.use_memory():
        raw = _memory
    else:
        _init()
        row = db._query("SELECT data FROM care_plans WHERE id = 1", fetch="one")
        raw = row["data"] if row else None
    return (json.loads(raw), True) if raw else (copy.deepcopy(DEFAULTS), False)


def save(doc):
    global _memory
    raw = json.dumps(doc, ensure_ascii=False)
    if db.use_memory():
        _memory = raw
        return
    _init()
    db._query("INSERT INTO care_plans (id, data) VALUES (1, %s) "
              "ON CONFLICT (id) DO UPDATE SET data = EXCLUDED.data, updated_at = now()", (raw,), fetch="none")


def _text(value, limit, label):
    s = " ".join(value.split()) if isinstance(value, str) else ""
    if len(s) > limit:
        raise Invalid(f"{label} is too long (at most {limit} characters).")
    return s


def validate(body):
    """The clean document, or raises Invalid."""
    if body.get("currency") not in CURRENCIES:
        raise Invalid("Choose a currency.")
    plans = body.get("plans")
    if not isinstance(plans, list) or len(plans) > MAX_PLANS or not all(isinstance(p, dict) for p in plans):
        raise Invalid(f"You can have at most {MAX_PLANS} plans.")
    out, names = [], set()
    for n, p in enumerate(plans, 1):
        name = _text(p.get("name"), 30, f"The name of plan {n}")
        if not name:
            raise Invalid(f"Plan {n} needs a name.")
        if name.lower() in names:
            raise Invalid(f"Two plans are called {name}.")
        names.add(name.lower())
        price = p.get("price")
        if price is not None and (isinstance(price, bool) or not isinstance(price, int) or not 1 <= price <= MAX_PRICE):
            raise Invalid(f"The price of {name} must be a whole number, or empty.")
        items = p.get("items")
        if not isinstance(items, list):
            items = []
        items = [t for t in (_text(i, 120, f"A line in {name}") for i in items) if t]
        if len(items) > MAX_ITEMS:
            raise Invalid(f"{name} can list at most {MAX_ITEMS} things.")
        visible = p.get("visible") is True
        if visible and not items:
            raise Invalid(f"Add what {name} includes before you show it on the website.")
        out.append({"name": name, "summary": _text(p.get("summary"), 160, f"The description of {name}"), "price": price,
                    "popular": p.get("popular") is True, "visible": visible, "items": items})
    return {"currency": body["currency"], "plans": out}


def handle(req):
    """GET /api/plans: the published plans. GET ?all=1 and PUT: every plan, signed-in admin only."""
    from .admin import _authed  # admin login is only needed for these two

    admin = req.method == "PUT" or req.query.get("all") == "1"
    if req.method not in ("GET", "PUT"):
        return json_response(405, {"ok": False}, [("Allow", "GET, PUT")])
    if admin:
        ok, err = _authed(req)
        if not ok:
            return err
    try:
        if req.method == "PUT":
            if not auth.same_origin_json(req):
                return json_response(400, {"ok": False, "error": "Bad request"})
            try:
                doc = validate(req.json())
            except Invalid as exc:
                return json_response(422, {"ok": False, "error": str(exc)})
            except ValueError:
                return json_response(400, {"ok": False, "error": "Bad request"})
            save(doc)
            return json_response(200, {"ok": True, "saved": True, **doc})
        doc, saved = load()
        if admin:
            return json_response(200, {"ok": True, "saved": saved, **doc})
        plans = [{k: v for k, v in p.items() if k != "visible"} for p in doc["plans"] if p["visible"]]
        return json_response(200, {"ok": True, "currency": doc["currency"], "plans": plans})
    except Exception as exc:  # noqa: BLE001
        print("care plans failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": "Database error. Nothing was changed."})

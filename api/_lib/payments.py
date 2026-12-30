"""How customers can pay: the Flutterwave connection, and "other ways to pay" (accounts they pay into directly).

Both are managed in the dashboard at /admin/payments/ and are not tied to one product. The Flutterwave secret key
and hash are stored encrypted (Fernet, key derived from SESSION_SECRET), and are never sent back to a browser.
If SESSION_SECRET changes they can no longer be read, and Flutterwave has to be connected again.
"""
import base64
import hashlib
import hmac
import re
import threading

from . import auth, db, flutterwave
from .core import json_response
from .inquiry import clean

KINDS = ("mobile_money", "bank", "other")
OPTIONS = {"card": "card", "momo": "mobilemoneyrwanda"}  # our switch -> Flutterwave's name
KEY_RE = re.compile(r"^FLWSECK(_TEST)?-[A-Za-z0-9_-]{8,200}$")
WEBHOOK_URL = "https://zebracode.app/api/payments/flutterwave"
METHOD_COLS = ("kind", "name", "account_name", "account_number", "instructions", "visible")

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS payment_gateway (
        id          INTEGER PRIMARY KEY CHECK (id = 1),
        updated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
        secret_key  TEXT NOT NULL,
        secret_hash TEXT NOT NULL,
        test        BOOLEAN NOT NULL,
        card        BOOLEAN NOT NULL DEFAULT true,
        momo        BOOLEAN NOT NULL DEFAULT true
    )""",
    """CREATE TABLE IF NOT EXISTS payment_methods (
        id             SERIAL PRIMARY KEY,
        kind           TEXT NOT NULL,
        name           TEXT NOT NULL,
        account_name   TEXT NOT NULL DEFAULT '',
        account_number TEXT NOT NULL DEFAULT '',
        instructions   TEXT NOT NULL DEFAULT '',
        visible        BOOLEAN NOT NULL DEFAULT true
    )""",
]

_gateway, _methods = {}, []
_lock = threading.Lock()
_ready = False
_next_id = 0


def reset_memory():
    """Test helper."""
    global _next_id
    with _lock:
        _gateway.clear()
        _methods.clear()
        _next_id = 0


def init():
    global _ready
    if db.use_memory() or _ready:
        return
    with db._connect() as conn:
        for stmt in SCHEMA:
            conn.execute(stmt)
    _ready = True


# ---------- encryption
def _box():
    from cryptography.fernet import Fernet  # loaded only when a key is read or saved
    key = hmac.new(auth._secret(), b"zebracode payment gateway v1", hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def _seal(text):
    return _box().encrypt(text.encode()).decode()


def _open(token):
    return _box().decrypt(token.encode()).decode()


# ---------- the Flutterwave connection
def _row():
    init()
    if db.use_memory():
        return dict(_gateway) or None
    return db._query("SELECT * FROM payment_gateway WHERE id = 1", fetch="one")


def gateway():
    """{key, hash, test, card, momo}, or None when Flutterwave is not connected."""
    row = _row()
    if not row:
        return None
    try:
        return {"key": _open(row["secret_key"]), "hash": _open(row["secret_hash"]),
                **{k: row[k] for k in ("test", "card", "momo")}}
    except Exception as exc:  # noqa: BLE001 - SESSION_SECRET changed since the key was saved
        print("saved Flutterwave key cannot be read:", type(exc).__name__)
        return None


def ways_to_pay(gate, req):
    """["card", "momo"], as switched on. With a test key only a signed-in admin sees them: a customer could
    otherwise "pay" with a test card."""
    if not gate:
        return []
    if gate["test"]:
        try:
            if not auth.is_authed(req):
                return []
        except auth.ConfigError:
            return []
    return [k for k in OPTIONS if gate[k]]


def _save_gateway(key, secret_hash):
    values = (_seal(key), _seal(secret_hash), key.startswith("FLWSECK_TEST"))
    if db.use_memory():
        _gateway.update({"card": True, "momo": True, **_gateway, **dict(zip(("secret_key", "secret_hash", "test"), values))})
        return
    db._query("""INSERT INTO payment_gateway (id, secret_key, secret_hash, test) VALUES (1, %s, %s, %s)
                 ON CONFLICT (id) DO UPDATE SET secret_key = EXCLUDED.secret_key, secret_hash = EXCLUDED.secret_hash,
                 test = EXCLUDED.test, updated_at = now()""", values, fetch="none")


def _switch(card, momo):
    if db.use_memory():
        _gateway.update(card=card, momo=momo)
    else:
        db._query("UPDATE payment_gateway SET card = %s, momo = %s, updated_at = now() WHERE id = 1", (card, momo), fetch="none")


def _disconnect():
    if db.use_memory():
        _gateway.clear()
    else:
        db._query("DELETE FROM payment_gateway WHERE id = 1", fetch="none")


# ---------- other ways to pay
def methods(visible_only=False):
    init()
    rows = [dict(m) for m in _methods] if db.use_memory() else db._query("SELECT * FROM payment_methods ORDER BY id")
    return [m for m in rows if m["visible"] or not visible_only]


def _save_method(m, method_id=None):
    """Returns the row, or None if there is no method with this id."""
    global _next_id
    init()
    if db.use_memory():
        with _lock:
            if method_id is None:
                _next_id += 1
                _methods.append({"id": _next_id, **m})
                return dict(_methods[-1])
            row = next((x for x in _methods if x["id"] == method_id), None)
            if row:
                row.update(m)
            return dict(row) if row else None
    values = tuple(m[c] for c in METHOD_COLS)
    if method_id is None:
        return db._query(f"INSERT INTO payment_methods ({', '.join(METHOD_COLS)}) VALUES ({', '.join(['%s'] * len(METHOD_COLS))}) RETURNING *",
                         values, fetch="one")
    return db._query(f"UPDATE payment_methods SET {', '.join(c + ' = %s' for c in METHOD_COLS)} WHERE id = %s RETURNING *",
                     (*values, method_id), fetch="one")


def _delete_method(method_id):
    init()
    if db.use_memory():
        with _lock:
            row = next((x for x in _methods if x["id"] == method_id), None)
            if row:
                _methods.remove(row)
            return row is not None
    return db._query("DELETE FROM payment_methods WHERE id = %s RETURNING id", (method_id,), fetch="one") is not None


# ---------- dashboard
def _state():
    row, gate = _row(), gateway()
    online = {"connected": bool(gate), "unreadable": bool(row and not gate), "webhook_url": WEBHOOK_URL}
    if gate:
        online.update(test=gate["test"], card=gate["card"], momo=gate["momo"], key_end=gate["key"][-4:])
    return {"ok": True, "online": online, "methods": methods()}


def _invalid(errors):
    return json_response(422, {"ok": False, "error": "Please fix the highlighted fields.", "errors": errors})


def _connect(b):
    old, errors = gateway(), {}
    key, secret_hash = clean(b.get("secret_key"), 300), clean(b.get("secret_hash"), 300)
    key = key or (old["key"] if old else "")
    secret_hash = secret_hash or (old["hash"] if old else "")
    if not KEY_RE.match(key):
        errors["secret_key"] = ("This is the public key. Paste the secret key, which starts with FLWSECK." if key.startswith("FLWPUBK")
                                else "Paste the secret key from Flutterwave. It starts with FLWSECK.")
    if len(secret_hash) < 16:
        errors["secret_hash"] = "Use at least 16 characters, or press Generate."
    if errors:
        return _invalid(errors)
    try:
        if not flutterwave.key_works(key):
            return _invalid({"secret_key": "Flutterwave does not accept this key. Copy it again from Settings, API keys."})
    except flutterwave.PaymentError as exc:
        return json_response(502, {"ok": False, "error": f"The key could not be checked, so nothing was saved. {exc}."})
    _save_gateway(key, secret_hash)
    return json_response(200, _state())


def _method(b):
    errors, kind = {}, b.get("kind")
    m = {"kind": kind, "name": clean(b.get("name"), 60), "account_name": clean(b.get("account_name"), 120),
         "account_number": clean(b.get("account_number"), 80), "instructions": clean(b.get("instructions"), 1000),
         "visible": b.get("visible") is not False}
    if kind not in KINDS:
        errors["kind"] = "Choose a kind."
    if not m["name"]:
        errors["name"] = "Enter the name customers will see."
    if kind != "other":
        if not m["account_name"]:
            errors["account_name"] = "Enter the name on the account, so customers can check it."
        if not m["account_number"]:
            errors["account_number"] = "Enter the number customers pay to."
    elif not (m["account_number"] or m["instructions"]):
        errors["instructions"] = "Explain how to pay."
    if errors:
        return _invalid(errors)
    method_id = b.get("id")
    if not _save_method(m, method_id if isinstance(method_id, int) else None):
        return json_response(404, {"ok": False, "error": "This payment method no longer exists."})
    return json_response(200, _state())


def admin(req):
    """GET everything; POST {connect} or {method}; PATCH {card, momo}; DELETE {gateway: true} or {method: id}.
    The caller has checked the session."""
    if req.method == "GET":
        return json_response(200, _state())
    if req.method not in ("POST", "PATCH", "DELETE"):
        return json_response(405, {"ok": False}, [("Allow", "GET, POST, PATCH, DELETE")])
    if not auth.same_origin_json(req):
        return json_response(400, {"ok": False, "error": "Bad request"})
    try:
        b = req.json()
    except ValueError:
        return json_response(400, {"ok": False, "error": "Bad request"})
    if req.method == "POST":
        for name, save in (("connect", _connect), ("method", _method)):
            if isinstance(b.get(name), dict):
                return save(b[name])
    elif req.method == "PATCH":
        if isinstance(b.get("card"), bool) and isinstance(b.get("momo"), bool):
            _switch(b["card"], b["momo"])
            return json_response(200, _state())
    elif b.get("gateway") is True:
        _disconnect()
        return json_response(200, _state())
    elif isinstance(b.get("method"), int):
        _delete_method(b["method"])
        return json_response(200, _state())
    return json_response(422, {"ok": False, "error": "Nothing to update"})

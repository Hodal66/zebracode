"""Saved connections to outside services, managed in the dashboard at /admin/integrations/.

Each service has one row of settings, encrypted as a whole (Fernet, key derived from SESSION_SECRET), so keys are
never readable in the database. If SESSION_SECRET changes they can no longer be read and the service has to be
connected again. To add a service, write a module like calcom.py. Flutterwave has its own table (see payments.py).
"""
import base64
import hashlib
import hmac
import json

from . import auth, db

SCHEMA = """CREATE TABLE IF NOT EXISTS integrations (
    name       TEXT PRIMARY KEY,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    data       TEXT NOT NULL
)"""

_memory = {}
_ready = False


def reset_memory():
    """Test helper."""
    _memory.clear()


def init():
    global _ready
    if db.use_memory() or _ready:
        return
    db._query(SCHEMA, fetch="none")
    _ready = True


def _box():
    from cryptography.fernet import Fernet  # loaded only when a key is read or saved
    # The label names the first service that used it. Changing it would make every saved key unreadable.
    key = hmac.new(auth._secret(), b"zebracode payment gateway v1", hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def seal(text):
    return _box().encrypt(text.encode()).decode()


def unseal(token):
    return _box().decrypt(token.encode()).decode()


def load(name):
    """(settings, True) when connected, (None, False) when not, (None, True) when the saved row cannot be read."""
    init()
    if db.use_memory():
        token = _memory.get(name)
    else:
        row = db._query("SELECT data FROM integrations WHERE name = %s", (name,), fetch="one")
        token = row and row["data"]
    if not token:
        return None, False
    try:
        return json.loads(unseal(token)), True
    except Exception as exc:  # noqa: BLE001 - SESSION_SECRET changed since it was saved
        print(f"saved {name} connection cannot be read:", type(exc).__name__)
        return None, True


def save(name, settings):
    init()
    token = seal(json.dumps(settings))
    if db.use_memory():
        _memory[name] = token
        return
    db._query("""INSERT INTO integrations (name, data) VALUES (%s, %s)
                 ON CONFLICT (name) DO UPDATE SET data = EXCLUDED.data, updated_at = now()""", (name, token), fetch="none")


def remove(name):
    init()
    if db.use_memory():
        _memory.pop(name, None)
    else:
        db._query("DELETE FROM integrations WHERE name = %s", (name,), fetch="none")

"""Stateless admin auth: HMAC-signed HttpOnly session cookie (format identical to the old Node code,
so sessions issued before the migration stay valid)."""
import base64
import hashlib
import hmac
import json
import os
import time
from urllib.parse import urlsplit

COOKIE = "zc_session"
MAX_AGE = 60 * 60 * 12  # 12 hours


class ConfigError(RuntimeError):
    pass


def _b64u(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _unb64u(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _secret():
    s = os.environ.get("SESSION_SECRET", "")
    if len(s) < 24:
        raise ConfigError("SESSION_SECRET must be set (24+ chars)")
    return s.encode("utf-8")


def _hmac(data, digest="b64"):
    mac = hmac.new(_secret(), data if isinstance(data, bytes) else data.encode("utf-8"), hashlib.sha256)
    return _b64u(mac.digest()) if digest == "b64" else mac.hexdigest()


def safe_equal(a, b):
    ha = hashlib.sha256(str(a).encode("utf-8")).digest()
    hb = hashlib.sha256(str(b).encode("utf-8")).digest()
    return hmac.compare_digest(ha, hb)


def check_credentials(email, password):
    e, p = os.environ.get("ADMIN_EMAIL"), os.environ.get("ADMIN_PASSWORD")
    if not e or not p:
        raise ConfigError("ADMIN_EMAIL / ADMIN_PASSWORD are not configured")
    ok_email = safe_equal(str(email or "").strip().lower(), e.strip().lower())  # evaluate both: constant-ish time
    ok_pass = safe_equal(password or "", p)
    return ok_email and ok_pass


def _insecure_cookie():
    return os.environ.get("INQUIRY_STORE") == "memory"


def create_session_cookie(now=None):
    payload = _b64u(json.dumps({"exp": int((now or time.time())) + MAX_AGE}, separators=(",", ":")).encode())
    return cookie(COOKIE, payload + "." + _hmac(payload), MAX_AGE)


def cookie(name, value, age):
    secure = "" if _insecure_cookie() else "; Secure"
    return f"{name}={value}; HttpOnly; SameSite=Strict; Path=/; Max-Age={age}{secure}"


def cookie_value(req, name):
    return next((c.strip()[len(name) + 1:] for c in req.headers.get("cookie", "").split(";") if c.strip().startswith(name + "=")), "")


def clear_session_cookie():
    return f"{COOKIE}=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0"


def is_authed(req, now=None):
    parts = cookie_value(req, COOKIE).split(".")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return False
    payload, sig = parts
    expected = _hmac(payload)  # may raise ConfigError -> caller returns 500
    if not safe_equal(sig, expected):
        return False
    try:
        exp = json.loads(_unb64u(payload).decode("utf-8")).get("exp")
    except (ValueError, UnicodeDecodeError, AttributeError):
        return False
    return isinstance(exp, (int, float)) and not isinstance(exp, bool) and exp > (now or time.time())


def same_origin_json(req):
    """Block cross-site writes: JSON content type, and Origin (when sent) must match Host."""
    if "application/json" not in req.headers.get("content-type", ""):
        return False
    origin = req.headers.get("origin")
    if not origin:
        return True
    try:
        return urlsplit(origin).netloc == req.headers.get("host")
    except ValueError:
        return False


def client_ip_hash(req):
    ip = (req.headers.get("x-forwarded-for") or req.remote_addr or "").split(",")[0].strip()
    return _hmac(ip, "hex")[:32]

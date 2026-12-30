"""Flutterwave v3 hosted checkout: create a payment link, and ask Flutterwave what became of a payment.

The customer types card or MoMo details on Flutterwave's page, never here. The secret key comes from payments.py.
Docs: https://developer.flutterwave.com/docs/collections-inflow/flutterwave-standard
"""
import json
import urllib.error
import urllib.request
from urllib.parse import quote

from .auth import safe_equal

API = "https://api.flutterwave.com/v3"
CURRENCY = "RWF"


class PaymentError(RuntimeError):
    """The message is safe to show and log: it never holds the key or customer details."""

    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


def _http(key, method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "Accept": "application/json",
        "User-Agent": "website-payments/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())


def _call(key, method, path, payload=None):
    try:
        return _http(key, method, path, payload) or {}
    except urllib.error.HTTPError as exc:
        raise PaymentError(f"Flutterwave answered with error {exc.code}", exc.code) from None
    except Exception as exc:  # noqa: BLE001
        raise PaymentError(f"Flutterwave could not be reached ({type(exc).__name__})") from None


def create_link(key, tx_ref, amount, options, redirect_url, customer, title):
    """The address of Flutterwave's payment page."""
    data = _call(key, "POST", "/payments", {
        "tx_ref": tx_ref, "amount": amount, "currency": CURRENCY, "redirect_url": redirect_url,
        "payment_options": ", ".join(options), "customer": customer,
        "customizations": {"title": "ZEBRACODE", "description": title}}).get("data")
    link = data.get("link") if isinstance(data, dict) else None
    if not str(link or "").startswith("https://"):
        raise PaymentError("Flutterwave sent no payment link")
    return link


def lookup(key, tx_ref):
    """The transaction as Flutterwave has it, or None if nobody has tried to pay yet."""
    try:
        data = _call(key, "GET", "/transactions/verify_by_reference?tx_ref=" + quote(tx_ref, safe="")).get("data")
    except PaymentError as exc:
        if exc.status in (400, 404):  # "No transaction was found"
            return None
        raise
    return data if isinstance(data, dict) and data.get("tx_ref") == tx_ref else None


def key_works(key):
    """Uses the same call that later confirms payments, with a reference that cannot exist."""
    try:
        lookup(key, "connection-check")
        return True
    except PaymentError as exc:
        if exc.status in (401, 403):
            return False
        raise


def outcome(tx, amount):
    """paid / failed / review / pending. Paid only if the currency and the full amount are right."""
    status = str((tx or {}).get("status") or "").lower()
    if status == "successful":
        try:
            enough = float(tx.get("amount")) >= amount
        except (TypeError, ValueError):
            enough = False
        return "paid" if enough and tx.get("currency") == CURRENCY else "review"
    return "failed" if status == "failed" else "pending"


def signed(req, secret_hash):
    """Is this webhook call really from Flutterwave?"""
    sent = req.headers.get("verif-hash", "")
    return bool(secret_hash and sent) and safe_equal(sent, secret_hash)

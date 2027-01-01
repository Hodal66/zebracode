"""Academy endpoints.

Public, /api/academy:
  GET                      courses with fees and dates, and which ways to pay are on
  GET  ?do=page&slug=      the page of a course made in the dashboard (vercel.json sends its address here)
  GET  ?do=image&slug=     the picture of a course
  GET  ?do=payment&ref=    where a customer's payment stands, and how to pay directly
  POST                     register for a course; answers with Flutterwave's payment page when paying online
  POST ?do=report          the customer says they paid directly; the team then confirms it in the dashboard
  POST ?do=webhook         Flutterwave reports a payment (public address: /api/payments/flutterwave)

Admin, /api/admin/academy: courses and registrations. /api/admin/payments is served from here too (see payments.py):
these rewrites keep the number of Vercel functions down, which the Hobby plan limits.

An online payment only counts as paid after asking Flutterwave directly. What the browser or a webhook says is a hint.
"""
import base64
import os
import re
import secrets
from datetime import date

from . import academy_store as store
from . import db, flutterwave, payments, telegram
from .admin import _authed
from .auth import client_ip_hash, same_origin_json
from .core import Response, json_response, text_response
from .course_choices import CHOICES
from .inquiry import EMAIL_RE, auto_assign, clean
from .messages import (BAD_REQUEST, COURSE_CLOSED, EMAIL_INVALID, EMAIL_REQUIRED, METHOD_NOT_ALLOWED, NAME_REQUIRED,
                       RATE_LIMITED, REPORT_NEEDED, SAVE_FAILED, VALIDATION_FAILED)
from .ticket_emails import ADMIN_URL, SIGNATURE, _may_email_customer, _one_line, _send, ticket_opened
from .tickets import team, ticket_id

COURSE_STATUSES = ("open", "closed")  # what the course form may set
GONE = ("hidden", "deleted")  # archived or deleted. A deleted course keeps its row: people may still have to pay for it,
# and a course that is part of the website would otherwise come back.
MANUAL_STATUSES = ("unpaid", "paid", "refunded", "cancelled")  # what the dashboard may set by hand
UNSETTLED = ("pending", "failed", "review", "reported")  # Flutterwave may still change these
OWING = ("unpaid", "pending", "failed", "reported")  # may be paid directly, or reported again with a corrected ID
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PAGE_RE = re.compile(r"^(?:/(fr|sw|rw))?/academy/courses/([^/]+)/?$")
IN_PERSON_RE = re.compile(r" *in.?person", re.I)
LANGS = ("fr", "sw", "rw")
MAX_PRICE = 100_000_000
MAX_IMAGE = 500_000
JPEG = "data:image/jpeg;base64,"
OUR_HOST = re.compile(r"^(www\.)?zebracode\.app$|^zebracode-[a-z0-9-]+\.vercel\.app$")
DETAILS = ("price", "start_date", "duration", "schedule", "format", "status", "needs_assignments")
BLANK = {"price": None, "start_date": None, "duration": "", "schedule": "", "format": "", "status": "open", "needs_assignments": False}


def _site():
    from zebracode.data import COURSES  # the website's own content; loaded on first use
    return COURSES


def _every_course():
    """Website courses first, then the ones made in the dashboard. Deleted ones too."""
    saved, images = store.courses(), store.image_versions()
    out = []
    for c in _site():
        row = saved.pop(c["slug"], BLANK)
        out.append({**c, **{k: row[k] for k in DETAILS}, "custom": False})
    out += [{**c, "icon": "cap", "custom": True} for c in saved.values()]
    return [{**c, "image": f"/api/academy?do=image&slug={c['slug']}&v={images[c['slug']]}" if c["slug"] in images else None} for c in out]


def all_courses():
    return [c for c in _every_course() if c["status"] != "deleted"]


def find_course(slug, deleted=False):
    return next((c for c in (_every_course() if deleted else all_courses()) if c["slug"] == slug), None)


def _cached(resp, seconds):
    resp.headers = [(k, v) for k, v in resp.headers if k != "Cache-Control"]
    return resp.header("Cache-Control", f"public, max-age=0, s-maxage={seconds}")


# ---------- public
def public(req):
    do = req.query.get("do", "")
    if req.method == "POST":
        if do == "webhook" or req.path.endswith("/payments/flutterwave"):
            return webhook(req)
        return report(req) if do == "report" else register(req)
    if req.method not in ("GET", "HEAD"):
        return json_response(405, {"ok": False, "error": METHOD_NOT_ALLOWED}, [("Allow", "GET, POST")])
    if do == "page" or PAGE_RE.match(req.path):
        return course_page(req)
    if do == "payment":
        return payment(req)
    if do == "image":
        return image(req)
    try:
        keys = ("slug", "name", "short", "level", "custom", "image", *DETAILS)
        courses = _every_course()
        items = [{k: c[k] for k in keys} for c in courses if c["status"] not in GONE]
        gate = payments.gateway()
        resp = json_response(200, {"ok": True, "courses": items, "pay": payments.ways_to_pay(gate, req),
                                   "direct": [m["name"] for m in payments.methods(visible_only=True)],
                                   "hidden": [c["slug"] for c in courses if c["status"] in GONE]})
        return resp if gate and gate["test"] else _cached(resp, 30)  # in test mode the answer depends on who asks
    except Exception as exc:  # noqa: BLE001 - the pages keep their standard text
        print("academy catalog failed:", type(exc).__name__, exc)
        return json_response(503, {"ok": False})


def image(req):
    slug = req.query.get("slug", "")
    data = store.image(slug) if SLUG_RE.match(slug) else None
    if not data:
        return json_response(404, {"ok": False})
    return Response(200, data, [("Content-Type", "image/jpeg"), ("X-Content-Type-Options", "nosniff"),
                                ("Cache-Control", "public, max-age=31536000, immutable")])  # a new picture gets a new address


def portal_url():
    """The address of the learning platform, which has its own Vercel project. Empty when ACADEMY_URL is set to nothing."""
    return os.environ.get("ACADEMY_URL", "https://academy.zebracode.app").strip().rstrip("/")


def start_url(row):
    """Where a student who paid studies: the learning platform, which lets them in by itself.
    Empty for test payments, and for courses taught only in person. This is the academy's own rule (IN_CLASS in its app/records.py):
    a course without a format counts as online, and its team can open a course in person there too."""
    url = portal_url()
    if not url or row["status"] != "paid" or row["test"]:
        return ""
    course = find_course(row["course_slug"], deleted=True)
    if not course or (IN_PERSON_RE.match(course["format"]) and "online" not in course["format"].lower() and not store.opened_online(course["slug"])):
        return ""
    return url + "/signin"


def course_page(req):
    """Pages for dashboard-made courses, built with the same templates as the rest of the website."""
    from zebracode import dynamic
    m = PAGE_RE.match(req.path)
    lang = req.query.get("lang") or (m.group(1) if m else "") or "en"
    slug = req.query.get("slug") or (m.group(2) if m else "")
    lang = lang if lang in LANGS else "en"
    course = find_course(slug, deleted=True) if SLUG_RE.match(slug) else None
    if course and course["status"] in GONE:  # only for people who registered and come back to pay
        row = store.registration(tx_ref=req.query.get("tx_ref", "")[:60] or "-")
        course = course if row and row["course_slug"] == slug else None
    if not course or not course["custom"]:
        return text_response(404, dynamic.not_found(lang), "text/html; charset=utf-8")
    return _cached(text_response(200, dynamic.course(course, lang), "text/html; charset=utf-8"), 30)


def _money(amount):
    return f"RWF {amount:,}"


def _return_url(req, lang, slug):
    host = req.headers.get("host", "")
    host = host if OUR_HOST.match(host) else "zebracode.app"
    return f"https://{host}{'' if lang == 'en' else '/' + lang}/academy/courses/{slug}/"


def register(req):
    if not same_origin_json(req):
        return json_response(400, {"ok": False, "error": BAD_REQUEST})
    try:
        b = req.json()
    except ValueError:
        return json_response(400, {"ok": False, "error": BAD_REQUEST})
    if clean(b.get("website"), 200):  # honeypot, as in inquiry.py
        return json_response(200, {"ok": True})
    name, email = clean(b.get("name"), 120), clean(b.get("email"), 200).lower()
    phone, note = clean(b.get("phone"), 40), clean(b.get("message"), 3000)
    errors = {}
    if not name:
        errors["name"] = NAME_REQUIRED
    if not email:
        errors["email"] = EMAIL_REQUIRED
    elif not EMAIL_RE.match(email):
        errors["email"] = EMAIL_INVALID
    if errors:
        return json_response(422, {"ok": False, "error": VALIDATION_FAILED, "errors": errors})
    lang = b.get("lang") if b.get("lang") in LANGS else "en"
    try:
        course = find_course(clean(b.get("course"), 80))
        if not course or course["status"] != "open":
            return json_response(409, {"ok": False, "error": COURSE_CLOSED})
        ip = client_ip_hash(req)
        if db.recent_count_by_ip(ip, 10) >= 5:
            return json_response(429, {"ok": False, "error": RATE_LIMITED})
        gate, price = payments.gateway(), course["price"]
        ways = payments.ways_to_pay(gate, req)
        online = b.get("pay") == "online" and bool(ways) and bool(price)
        facts = [f"Course registration: {course['name']}"]
        if price:
            facts += [f"Fee: {_money(price)}", "Payment: " + ("chose to pay online" if online else "to be arranged")]
        path = f"{'' if lang == 'en' else '/' + lang}/academy/courses/{course['slug']}/"
        ticket = auto_assign(db.insert_inquiry({
            "source": "academy", "name": name, "email": email, "phone": phone, "company": "", "country": "",
            "service": course["name"][:80], "message": "\n".join(facts) + (f"\n\n{note}" if note else ""), "project_type": "",
            "complexity": "", "timeline": "", "page": path, "ip_hash": ip,
            "user_agent": clean(req.headers.get("user-agent"), 300)}))
        row = store.add_registration({
            "tx_ref": "ZCA-" + secrets.token_hex(12), "inquiry_id": ticket["id"], "course_slug": course["slug"],
            "course_name": course["name"], "name": name, "email": email, "phone": phone, "amount": price,
            "status": "pending" if online else "unpaid", "test": online and gate["test"], "lang": lang})
        link, failed = None, False
        if online:
            customer = {"email": email, "name": name, **({"phonenumber": phone} if phone else {})}
            try:
                link = flutterwave.create_link(gate["key"], row["tx_ref"], price, [payments.OPTIONS[w] for w in ways],
                                               _return_url(req, lang, course["slug"]), customer, course["name"])
            except flutterwave.PaymentError as exc:  # they are registered all the same
                print("payment link failed:", exc)
                store.set_status(row["id"], "unpaid")
                failed = True
        ticket_opened(ticket)
        direct = payments.methods(visible_only=True) if price and not link else []
        if direct:
            email_how_to_pay(row, direct, _return_url(req, lang, course["slug"]))
        return json_response(201, {"ok": True, "ticket": ticket_id(ticket["id"]), "pay_url": link, "pay_failed": failed,
                                   "ref": row["tx_ref"] if direct else None})
    except Exception as exc:  # noqa: BLE001
        print("registration failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": SAVE_FAILED})


def email_how_to_pay(row, direct, page):
    if not _may_email_customer(row):
        return
    tid = ticket_id(row["inquiry_id"])
    ways = ["\n".join(x for x in (m["name"], m["account_name"] and "Name: " + m["account_name"],
                                  m["account_number"] and "Number: " + m["account_number"], m["instructions"]) if x) for m in direct]
    _send("how to pay", row["email"], f"How to pay for {_one_line(row['course_name'])} #{tid}", [
        f"Dear {_one_line(row['name'])},",
        f"You are registered for the {_one_line(row['course_name'])} course. The fee is {_money(row['amount'])}. You can pay in "
        f"{'one of these ways' if len(ways) > 1 else 'this way'}. Please give #{tid} as the reason for the payment.",
        *ways, f"When you have paid, tell us here so we can confirm it:\n{page}?tx_ref={row['tx_ref']}", SIGNATURE])


def settle(row, gate):
    """Ask Flutterwave about an unfinished payment and save the answer. Returns the current row. Raises PaymentError."""
    if row["status"] not in UNSETTLED or not gate:
        return row
    tx = flutterwave.lookup(gate["key"], row["tx_ref"])
    if not tx:
        return row
    result = flutterwave.outcome(tx, row["amount"])
    if row["status"] == "reported" and result not in ("paid", "review"):
        return row  # an abandoned online attempt says nothing about the direct payment they reported
    changed = store.set_status(row["id"], result, clean(tx.get("payment_type"), 40), clean(tx.get("id"), 40), only_from=UNSETTLED)
    if changed and changed["status"] == "paid":
        announce_paid(changed)
    return changed or store.registration(reg_id=row["id"])


def _tell_team(row, title, lines):
    """Email the person who has the ticket, and post in the Telegram group."""
    tid = ticket_id(row["inquiry_id"])
    ticket = next((t for t in db.list_inquiries(q=tid, limit=5, archived=None) if t["id"] == row["inquiry_id"]), {})
    member = team().get(ticket.get("assigned_to") or "")
    if member:
        _send("payment alert", member, f"{title}: ticket #{tid}",
              [f"Hello {ticket['assigned_to']},", "\n".join(lines), f"Open the dashboard: {ADMIN_URL}academy/#{tid}"], reply_to=row["email"])
    telegram.send("\n".join([f"{title}: ticket #{tid}", f"Customer: {_one_line(row['name'])}",
                             f"Course: {_one_line(row['course_name'])}", f"Amount: {_money(row['amount'])}", "", f"{ADMIN_URL}academy/#{tid}"]))


def announce_paid(row, by_hand=False):
    """Tell the customer, and the team unless they confirmed it themselves. Neither may undo a saved payment.
    Returns whether the email to the customer went out."""
    sent = False
    try:
        tid, paid = ticket_id(row["inquiry_id"]), _money(row["amount"])
        test = "TEST payment, no real money. " if row["test"] else ""
        start = start_url(row)
        what_next = (f"You can start now. Sign in to the academy with this email address, {_one_line(row['email'])}. The first time, we email you a link "
                     "to choose your password." if start else "We will write to you with the practical details before the course starts.")
        subject = f"Payment confirmed: start {_one_line(row['course_name'])}" if start else f"Payment received for {_one_line(row['course_name'])}"
        result = _send("payment received", row["email"], f"{subject} #{tid}", [
            f"Dear {_one_line(row['name'])},",
            f"{test}We received your payment of {paid} for the {_one_line(row['course_name'])} course. Your place is confirmed.",
            what_next, *([] if start else [SIGNATURE])],
            **({"link": ("Sign in and start learning", start), "closing": [SIGNATURE]} if start else {}))
        sent = result["sent"]
        if not by_hand:
            _tell_team(row, f"{test}Course fee paid online",
                       [f"{_one_line(row['name'])} paid {paid} for {_one_line(row['course_name'])}.", f"Payment reference: {row['tx_ref']}"])
    except Exception as exc:  # noqa: BLE001
        print("payment announcement failed:", type(exc).__name__)
    return sent


def _payment_view(row):
    """What the customer's own page shows. The reference is a secret only they have, but personal details stay out."""
    keys = ("id", "kind", "name", "account_name", "account_number", "instructions")
    direct = payments.methods(visible_only=True) if row["status"] in OWING and row["amount"] else []
    return {"ok": True, "status": row["status"], "amount": row["amount"], "ticket": ticket_id(row["inquiry_id"]),
            "direct": [{k: m[k] for k in keys} for m in direct], "start": start_url(row)}


def payment(req):
    ref = req.query.get("ref", "")[:60]
    try:
        row = store.registration(tx_ref=ref) if ref else None
        if not row:
            return json_response(404, {"ok": False})
        try:
            row = settle(row, payments.gateway())
        except flutterwave.PaymentError as exc:
            print("payment check failed:", exc)
        return json_response(200, _payment_view(row))
    except Exception as exc:  # noqa: BLE001
        print("payment check failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False})


def report(req):
    if not same_origin_json(req):
        return json_response(400, {"ok": False, "error": BAD_REQUEST})
    try:
        b = req.json()
    except ValueError:
        return json_response(400, {"ok": False, "error": BAD_REQUEST})
    try:
        row = store.registration(tx_ref=clean(b.get("ref"), 60) or "-")
        method = next((m for m in payments.methods(visible_only=True) if m["id"] == b.get("method")), None)
        if not row or not method:
            return json_response(404, {"ok": False, "error": SAVE_FAILED})
        proof = _one_line(clean(b.get("proof"), 120))
        if not proof:
            return json_response(422, {"ok": False, "error": REPORT_NEEDED})
        if row["status"] not in OWING or not row["amount"]:
            return json_response(200, _payment_view(row))
        changed = store.set_status(row["id"], "reported", method["name"], report=proof, only_from=OWING)
        if changed:
            try:
                _tell_team(changed, "Payment to confirm", [
                    f"{_one_line(row['name'])} says they paid {_money(row['amount'])} for {_one_line(row['course_name'])} by {method['name']}.",
                    f"Transaction ID or payer: {proof}", "Check your account, then confirm it in the dashboard."])
            except Exception as exc:  # noqa: BLE001 - the report is saved
                print("report alert failed:", type(exc).__name__)
        return json_response(200, _payment_view(changed or store.registration(reg_id=row["id"])))
    except Exception as exc:  # noqa: BLE001
        print("payment report failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": SAVE_FAILED})


def webhook(req):
    try:
        gate = payments.gateway()
        if not gate or not flutterwave.signed(req, gate["hash"]):
            return json_response(401, {"ok": False})
        try:
            data = req.json().get("data")
        except ValueError:
            return json_response(400, {"ok": False})
        ref = str(data.get("tx_ref") or "")[:60] if isinstance(data, dict) else ""
        row = store.registration(tx_ref=ref) if ref.startswith("ZCA-") else None
        if row:
            settle(row, gate)
        return json_response(200, {"ok": True})  # also for payments that are not ours, or Flutterwave keeps retrying
    except Exception as exc:  # noqa: BLE001 - anything but 200 makes Flutterwave try again later
        print("webhook failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False})


# ---------- admin
def _lines(value, limit=20):
    rows = value if isinstance(value, list) else str(value or "").split("\n")
    return [x for x in (clean(r, 200) for r in rows) if x][:limit]


def _slug(name):
    import unicodedata
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", plain).strip("-")[:60].strip("-")


def _details(b, errors):
    out = {k: clean(b.get(k), 120) for k in ("duration", "schedule", "format")}
    out["status"] = b.get("status") or "open"
    if out["status"] not in COURSE_STATUSES:
        errors["status"] = "Choose open or closed."
    price = b.get("price")
    if price in (None, ""):
        out["price"] = None
    elif isinstance(price, int) and not isinstance(price, bool) and 0 < price <= MAX_PRICE:
        out["price"] = price
    else:
        errors["price"] = "Enter the fee as a whole number of francs, or leave it empty."
    out["start_date"] = None
    if b.get("start_date"):
        try:
            out["start_date"] = date.fromisoformat(str(b["start_date"])).isoformat()
        except ValueError:
            errors["start_date"] = "Enter a valid date."
    return out


def _picture(value, errors):
    """The dashboard sends a JPEG that it has already made smaller."""
    try:
        data = base64.b64decode(value[len(JPEG):], validate=True) if isinstance(value, str) and value.startswith(JPEG) else b""
    except ValueError:
        data = b""
    if not data.startswith(b"\xff\xd8\xff") or len(data) > MAX_IMAGE:
        errors["image"] = "This picture could not be used. Try another one."
    return data


def _first_sentence(text):
    first = re.split(r"(?<=[.!?])\s", " ".join(text.split()), maxsplit=1)[0]
    return first if len(first) <= 200 else first[:199].rsplit(" ", 1)[0] + "…"


def _set_course_status(b):
    """Archive, restore or delete. Registrations and payments are separate records and always stay."""
    course = find_course(str(b.get("course") or b.get("slug") or ""))
    if not course:
        return json_response(404, {"ok": False, "error": "This course no longer exists."})
    status = "deleted" if "course" not in b else "hidden" if b["archived"] else "open" if course["status"] == "hidden" else course["status"]
    text = {} if course["custom"] else {k: "" for k in ("name", "level", "short", "intro")} | {k: [] for k in store.LISTS}
    store.save_course({**course, **text, "status": status})
    return json_response(200, {"ok": True})


def _save_course(b):
    errors, slug = {}, clean(b.get("slug"), 80)
    old = find_course(slug) if slug else None
    if slug and not old:
        return json_response(404, {"ok": False, "error": "This course no longer exists."})
    details = _details(b, errors)
    details["needs_assignments"] = b.get("needs_assignments", (old or BLANK)["needs_assignments"]) is True
    picture = _picture(b["image"], errors) if b.get("image") else None
    if old and old["status"] == "hidden":
        details["status"] = "hidden"  # saving an archived course does not put it back on the website
    replace = bool(old)
    if old and not old["custom"]:  # its name and text live, translated, in the website files
        text = {k: "" for k in ("name", "level", "short", "intro")} | {k: [] for k in store.LISTS}
    else:
        text = {"name": clean(b.get("name"), 60), "level": clean(b.get("level"), 60) or CHOICES["level"][0],
                "short": clean(b.get("short"), 200) or _first_sentence(clean(b.get("intro"), 1500)), "intro": clean(b.get("intro"), 1500),
                **{k: _lines(b.get(k)) for k in store.LISTS}}
        for k, message in (("name", "Enter the course name."), ("intro", "Describe the course in a few words.")):
            if not text[k]:
                errors[k] = message
        if not old and text["name"]:
            slug = _slug(text["name"])
            if not slug:
                errors["name"] = "Use at least one letter from A to Z, so the course can have a web address."
            else:
                same = find_course(slug, deleted=True)
                replace = bool(same and same["custom"] and same["status"] == "deleted")
                if same and not replace:
                    errors["name"] = "This name is already used by another course" + (
                        ", which is archived." if same["status"] == "hidden" else " on the website." if same["status"] == "deleted" else ".")
    if errors:
        return json_response(422, {"ok": False, "error": "Please fix the highlighted fields.", "errors": errors})
    if not store.save_course({"slug": slug, **text, **details}, new=not replace):
        return json_response(422, {"ok": False, "error": "There is already a course with this name."})
    if picture or not old or "image" in b:  # an address that is used again must not show the picture of the deleted course
        store.save_image(slug, picture)
    return json_response(200, {"ok": True, "course": find_course(slug)})


def _admin_reg(row):
    return {**{k: v for k, v in row.items() if k != "lang"}, "ticket": ticket_id(row["inquiry_id"]),
            "checkable": row["status"] in ("pending", "failed", "review")}


def _change_registration(b):
    row = store.registration(reg_id=b["registration"]) if isinstance(b["registration"], int) else None
    if not row:
        return json_response(404, {"ok": False, "error": "Not found"})
    if b.get("check"):
        gate = payments.gateway()
        if not gate:
            return json_response(409, {"ok": False, "error": "Flutterwave is not connected."})
        try:
            return json_response(200, {"ok": True, "registration": _admin_reg(settle(row, gate))})
        except flutterwave.PaymentError as exc:
            return json_response(502, {"ok": False, "error": f"{exc}. Try again in a moment."})
    if b.get("status") not in MANUAL_STATUSES:
        return json_response(422, {"ok": False, "error": "Invalid status"})
    changed = store.set_status(row["id"], b["status"], method="" if row["method"] or b["status"] != "paid" else "Recorded by hand")
    told = {"emailed": announce_paid(changed, by_hand=True)} if changed and b["status"] == "paid" and row["amount"] else {}
    row = changed or row
    return json_response(200, {"ok": True, "registration": _admin_reg(row), **told})


def admin(req):
    ok, err = _authed(req)
    if not ok:
        return err
    try:
        if req.query.get("do") == "payments" or req.path.endswith("/admin/payments"):
            return payments.admin(req)
        if req.method == "GET":
            gate = payments.gateway()
            return json_response(200, {
                "ok": True, "courses": all_courses(), "registrations": [_admin_reg(r) for r in store.registrations()],
                "choices": CHOICES, "online": bool(gate), "test": bool(gate and gate["test"]), "direct": len(payments.methods(visible_only=True))})
        if req.method not in ("POST", "PATCH", "DELETE"):
            return json_response(405, {"ok": False}, [("Allow", "GET, POST, PATCH, DELETE")])
        if not same_origin_json(req):
            return json_response(400, {"ok": False, "error": "Bad request"})
        try:
            b = req.json()
        except ValueError:
            return json_response(400, {"ok": False, "error": "Bad request"})
        if req.method == "POST":
            return _save_course(b)
        if req.method == "DELETE":
            return _set_course_status({"slug": b.get("slug")})
        if "registration" in b:
            return _change_registration(b)
        if "course" in b and isinstance(b.get("archived"), bool):
            return _set_course_status(b)
        return json_response(422, {"ok": False, "error": "Nothing to update"})
    except Exception as exc:  # noqa: BLE001
        print("admin academy failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": "Database error. Is Neon connected?"})

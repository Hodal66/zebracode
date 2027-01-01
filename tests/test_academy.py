"""Academy courses, registration and payments. In-memory store; Flutterwave is replaced by a stand-in, no network."""
import io
import json
import unittest
import urllib.error
from unittest import mock

from tests.test_api import HOST, post  # also sets the test environment
from api._lib import academy, academy_store, admin, db, flutterwave, payments
from api._lib.core import Request

try:
    import cryptography  # noqa: F401
    HAS_CRYPTO = True
except ImportError:  # Vercel runs the tests before it installs requirements.txt
    HAS_CRYPTO = False

KEY, TEST_KEY = "FLWSECK-" + "a1" * 16 + "-X", "FLWSECK_TEST-" + "b2" * 16 + "-X"
HASH = "a-long-random-text-123"
COURSE = "ai-for-business"
METHOD = {"kind": "mobile_money", "name": "MTN MoMo", "account_name": "Zebra Ltd", "account_number": "123456",
          "instructions": "", "visible": True}
CUSTOM = {"name": "Mobile Apps & <Games>", "short": "Build a phone app.", "intro": "You build <b>one</b> app.",
          "learn": "Screens\nData", "price": 90000, "start_date": "2027-02-01", "duration": "6 weeks",
          "schedule": "Evenings", "format": "Online"}


class FakeFlutterwave:
    def __init__(self):
        self.tx, self.sent, self.down, self.bad_key = {}, [], False, False

    def __call__(self, key, method, path, payload=None):
        def fail(code):
            raise urllib.error.HTTPError(path, code, "", {}, io.BytesIO(b"{}"))
        if self.down:
            raise OSError("no route")
        if self.bad_key:
            fail(401)
        if method == "POST":
            self.sent.append(payload)
            return {"status": "success", "data": {"link": "https://checkout.example/pay/1"}}
        ref = path.split("tx_ref=")[1]
        return {"data": {"tx_ref": ref, "id": 77, "payment_type": "card", **self.tx[ref]}} if ref in self.tx else fail(404)


class Base(unittest.TestCase):
    def setUp(self):
        for m in (db, academy_store, payments):
            m.reset_memory()
        self.flw = FakeFlutterwave()
        self.mail, self.alerts, self.mail_works = [], [], True
        for target, name, fake in ((flutterwave, "_http", self.flw),
                                   (academy, "_send", lambda what, to, subject, paras, **k: self.mail.append((what, to, "\n".join([*paras, *(k.get("link") or ()), *k.get("closing", ())]))) or {"sent": self.mail_works, "reason": ""}),
                                   (academy.telegram, "send", self.alerts.append)):
            p = mock.patch.object(target, name, fake)
            p.start()
            self.addCleanup(p.stop)
        r = post(admin.login, {"email": "admin@example.com", "password": "correct horse battery"})
        self.cookie = {"cookie": r.get("set-cookie").split(";")[0]}

    def get(self, path, headers=None, fn=academy.public):
        return fn(Request("GET", path, {"host": HOST, **(headers or {})}))

    def catalog(self, headers=None):
        return self.get("/api/academy", headers).json_body()

    def admin(self, body, method="POST", path="/api/admin/academy", cookie=True):
        return academy.admin(Request(method, path, {"content-type": "application/json", "host": HOST,
                                                    **(self.cookie if cookie else {})}, json.dumps(body).encode()))

    def pay_admin(self, body, method="POST"):
        return self.admin(body, method, "/api/admin/payments")

    def archive(self, slug, yes=True):
        return self.admin({"course": slug, "archived": yes}, "PATCH")

    def price(self, slug=COURSE, **details):
        r = self.admin({"slug": slug, "price": 50000, **details})
        self.assertEqual(r.status, 200, r.json_body())

    def register(self, headers=None, ip="1.1.1.1", **over):
        return post(academy.public, {"course": COURSE, "name": "Ada", "email": "ada@example.com", "phone": "0780000000",
                                     **over}, headers, ip=ip)

    def do(self, do, body, headers=None):
        return academy.public(Request("POST", "/api/academy?do=" + do, {"content-type": "application/json", "host": HOST,
                                                                        **(headers or {})}, json.dumps(body).encode()))

    def payment_alerts(self):
        return len([a for a in self.alerts if a.startswith(("Payment to confirm", "Course fee paid"))])

    def last(self):
        return academy_store.registrations()[0]


class CourseTests(Base):
    def test_admin_needs_login(self):
        for path in ("/api/admin/academy", "/api/admin/payments"):
            for method in ("GET", "POST", "PATCH", "DELETE"):
                self.assertEqual(self.admin({}, method, path, cookie=False).status, 401)

    def test_details_show_on_the_site(self):
        self.price(start_date="2027-03-01", duration="8 weeks")
        c = next(c for c in self.catalog()["courses"] if c["slug"] == COURSE)
        self.assertEqual((c["price"], c["start_date"], c["duration"], c["custom"]), (50000, "2027-03-01", "8 weeks", False))
        self.assertTrue(c["name"])  # still the website's own name

    def test_bad_details(self):
        for bad in ({"price": -1}, {"price": 0}, {"price": "5"}, {"price": 1.5}, {"price": True}, {"start_date": "soon"}, {"status": "x"}):
            self.assertEqual(self.admin({"slug": COURSE, **bad}).status, 422, bad)
        self.assertEqual(self.admin({"slug": "nope"}).status, 404)

    def test_hidden_and_closed(self):
        self.price(status="closed")
        self.assertEqual(self.archive(COURSE).status, 200)
        cat = self.catalog()
        self.assertNotIn(COURSE, [c["slug"] for c in cat["courses"]])
        self.assertEqual(cat["hidden"], [COURSE])
        self.assertEqual(self.register().status, 409)
        self.price(duration="8 weeks")  # editing an archived course keeps it archived
        self.assertEqual(self.catalog()["hidden"], [COURSE])
        self.archive(COURSE, False)
        self.assertEqual(self.catalog()["courses"][-1]["duration"], "8 weeks")
        self.price(status="closed")
        self.assertEqual(self.register().status, 409)
        self.assertEqual(self.admin({"slug": COURSE, "status": "hidden"}).status, 422)
        self.assertEqual(db.list_inquiries(), [])

    def test_custom_course(self):
        r = self.admin(CUSTOM)
        slug = r.json_body()["course"]["slug"]
        self.assertEqual(slug, "mobile-apps-games")
        self.assertEqual(self.admin(CUSTOM).status, 422)  # same name twice
        for lang in ("en", "fr", "sw", "rw"):
            page = self.get(f"/api/academy?do=page&slug={slug}&lang={lang}")
            html = page.text() if hasattr(page, "text") else page.body.decode()
            self.assertEqual(page.status, 200)
            self.assertIn(f'<html lang="{lang}"', html)
            self.assertIn("Mobile Apps &amp; &lt;Games&gt;", html)
            self.assertNotIn("<Games>", html)
            self.assertNotIn("<b>one</b>", html)
        self.assertEqual(self.register(course=slug).status, 201)
        self.assertEqual(self.admin({"slug": slug}, "DELETE").status, 200)
        self.assertEqual(self.get(f"/api/academy?do=page&slug={slug}").status, 404)
        self.assertEqual(self.last()["course_name"], CUSTOM["name"])  # registrations outlive the course

    def test_assignments_for_the_certificate(self):
        """The academy reads this tick. A page opened before it existed must not take it away."""
        c = self.admin({"name": "Excel", "intro": "Learn Excel."}).json_body()["course"]
        self.assertIs(c["needs_assignments"], False)
        same = {"slug": "excel", "name": "Excel", "intro": "Learn Excel."}
        self.assertIs(self.admin({**same, "needs_assignments": True}).json_body()["course"]["needs_assignments"], True)
        self.assertIs(self.admin(same).json_body()["course"]["needs_assignments"], True)
        self.assertEqual(self.admin({"course": "excel", "archived": True}, "PATCH").status, 200)
        self.assertEqual(self.admin({"course": "excel", "archived": False}, "PATCH").status, 200)
        self.assertIs(self.admin({**same, "needs_assignments": "no"}).json_body()["course"]["needs_assignments"], False)
        web = {"slug": COURSE, "needs_assignments": True}  # a course from the website's own files
        self.assertIs(self.admin(web).json_body()["course"]["needs_assignments"], True)

    def test_few_fields_are_enough(self):
        self.assertEqual(sorted(self.admin({"name": ""}).json_body()["errors"]), ["intro", "name"])
        c = self.admin({"name": "Excel", "intro": "Learn Excel. Then more."}).json_body()["course"]
        self.assertEqual((c["short"], c["level"], c["learn"]), ("Learn Excel.", "Beginner friendly", []))
        self.assertEqual(self.get("/api/academy?do=page&slug=excel").status, 200)

    def test_choices_are_translated(self):
        from api._lib.course_choices import strings
        for lang in ("fr", "sw", "rw"):
            with open(f"content/i18n/{lang}.json", encoding="utf-8") as f:
                self.assertEqual(set(strings()) - set(json.load(f)), set())

    def test_archived_and_deleted_pages(self):
        """The page closes for visitors, but someone who registered can still come back to pay."""
        slug = self.admin(CUSTOM).json_body()["course"]["slug"]
        self.register(course=slug)
        ref, page = self.last()["tx_ref"], f"/api/academy?do=page&slug={slug}"
        for close in (lambda: self.archive(slug), lambda: self.admin({"slug": slug}, "DELETE")):
            self.assertEqual(close().status, 200)
            self.assertEqual((self.get(page).status, self.get(page + "&tx_ref=ZCA-x").status, self.get(page + "&tx_ref=" + ref).status),
                             (404, 404, 200))
            self.assertEqual(self.register(course=slug).status, 409)
        self.assertEqual(self.archive(slug, False).status, 404)  # deleted is final
        self.assertEqual(self.last()["amount"], 90000)
        self.assertEqual(self.admin(CUSTOM).status, 200)  # and the name is free again
        self.assertEqual(self.get(page).status, 200)

    def test_delete_website_course(self):
        self.assertEqual(self.admin({"slug": COURSE}, "DELETE").status, 200)
        self.assertEqual(self.admin({"slug": COURSE}, "DELETE").status, 404)
        self.assertEqual(self.catalog()["hidden"], [COURSE])
        listed = self.get("/api/admin/academy", self.cookie, academy.admin).json_body()["courses"]
        self.assertNotIn(COURSE, [c["slug"] for c in listed])
        self.assertEqual(self.admin({"name": COURSE.replace("-", " "), "intro": "x"}).status, 422)  # its address still belongs to the website

    def test_unknown_pages(self):
        for slug in ("nope", "..%2F..", COURSE):  # the last one is a static file, never served from here
            self.assertEqual(self.get(f"/api/academy?do=page&slug={slug}").status, 404)


class PictureTests(Base):
    JPG = "data:image/jpeg;base64,/9j/4AAQ"

    def pic(self, slug=COURSE):
        return next(c for c in self.catalog()["courses"] if c["slug"] == slug)["image"]

    def test_picture(self):
        self.price(image=self.JPG)
        url = self.pic()
        r = self.get(url)
        self.assertEqual((r.status, r.get("content-type"), r.body[:3]), (200, "image/jpeg", b"\xff\xd8\xff"))
        self.price()  # saving something else keeps it
        self.assertEqual(self.pic(), url)
        self.price(image=self.JPG)
        self.assertNotEqual(self.pic(), url)
        self.price(image="")
        self.assertIsNone(self.pic())
        self.assertEqual(self.get(url).status, 404)

    def test_only_small_jpegs(self):
        big = "data:image/jpeg;base64," + "/9j/" + "AAAA" * 170_000
        for bad in ("data:image/svg+xml;base64,PHN2Zz4=", "data:image/jpeg;base64,PHN2Zz4=", "data:image/jpeg;base64,%%", 5, big):
            r = self.admin({"slug": COURSE, "image": bad})
            self.assertEqual((r.status, list(r.json_body()["errors"])), (422, ["image"]))
        self.assertIsNone(self.pic())

    def test_a_reused_name_does_not_show_the_old_picture(self):
        slug = self.admin({**CUSTOM, "image": self.JPG}).json_body()["course"]["slug"]
        self.assertTrue(self.pic(slug))
        self.admin({"slug": slug}, "DELETE")
        self.admin(CUSTOM)
        self.assertIsNone(self.pic(slug))


class StartOnlineTests(Base):
    def pay(self, form):
        self.price(format=form)
        self.register()
        row = self.last()
        self.admin({"registration": row["id"], "status": "paid"}, "PATCH")
        return self.get("/api/academy?do=payment&ref=" + row["tx_ref"]).json_body()["start"], self.mail[-1][2]

    def test_only_online_courses_get_the_link(self):
        with mock.patch.dict("os.environ", ACADEMY_URL="https://academy.zebracode.app/"):
            start, text = self.pay("Online, at your own pace")
            self.assertEqual(start, "https://academy.zebracode.app/signin")
            self.assertIn(start, text)
            start, text = self.pay("In person, Kigali")
            self.assertEqual(start, "")
            self.assertIn("practical details", text)
            for form in ("", "Partly in person, partly online"):  # the academy opens these too
                start, text = self.pay(form)
                self.assertEqual(start, "https://academy.zebracode.app/signin", form)
                self.assertIn("with this email address, ada@example.com", text)
            with mock.patch.object(academy_store, "opened_online", return_value=True):  # its team opened a course in person there
                self.assertTrue(self.pay("In person, Kigali")[0])

    def test_the_team_hears_when_the_email_fails(self):
        self.price()
        self.register()
        pay = lambda status: self.admin({"registration": 1, "status": status}, "PATCH").json_body()
        self.assertIs(pay("paid")["emailed"], True)
        self.assertNotIn("emailed", pay("paid"))  # nothing changed
        self.assertNotIn("emailed", pay("refunded"))
        self.mail_works = False
        said = pay("paid")
        self.assertEqual((said["emailed"], said["registration"]["status"]), (False, "paid"))

    def test_goes_to_the_academy_unless_the_address_is_changed(self):
        self.assertEqual(self.pay("Online, live classes")[0], "https://academy.zebracode.app/signin")


class RegistrationTests(Base):
    def test_makes_a_ticket(self):
        self.price()
        r = self.register(message="Evenings please")
        self.assertEqual(r.status, 201)
        body, ticket = r.json_body(), db.list_inquiries()[0]
        self.assertEqual((body["pay_url"], body["pay_failed"], body["ref"]), (None, False, None))
        self.assertEqual(ticket["source"], "academy")
        self.assertIn("RWF 50,000", ticket["message"])
        self.assertIn("Evenings please", ticket["message"])
        self.assertEqual(self.last()["status"], "unpaid")

    def test_refuses_bad_input(self):
        self.assertEqual(self.register(email="x").status, 422)
        self.assertEqual(self.register(name="").status, 422)
        self.assertEqual(self.register(course="nope").status, 409)
        self.assertEqual(self.register({"origin": "https://evil.example"}).status, 400)
        self.assertEqual(self.register(website="spam").json_body(), {"ok": True})
        self.assertEqual(academy_store.registrations(), [])

    def test_rate_limit(self):
        self.assertEqual([self.register(ip="9.9.9.9").status for _ in range(6)], [201] * 5 + [429])

    def test_price_comes_from_the_server(self):
        self.price()
        self.register(amount=1, price=1)
        self.assertEqual(self.last()["amount"], 50000)


class DirectPaymentTests(Base):
    def setUp(self):
        super().setUp()
        self.price()
        self.assertEqual(self.pay_admin({"method": METHOD}).status, 200)

    def view(self, ref):
        return self.get("/api/academy?do=payment&ref=" + ref).json_body()

    def test_report_and_confirm(self):
        said = self.register().json_body()
        ref, ticket = said["ref"], said["ticket"]
        self.assertEqual([m[0] for m in self.mail], ["how to pay"])
        self.assertIn("123456", self.mail[0][2])
        shown = self.view(ref)
        self.assertEqual((shown["status"], shown["direct"][0]["account_number"]), ("unpaid", "123456"))
        self.assertNotIn("ada@example.com", json.dumps(shown))
        mid = shown["direct"][0]["id"]
        self.assertEqual(self.do("report", {"ref": ref, "method": mid, "proof": " "}).status, 422)
        self.assertEqual(self.do("report", {"ref": ref, "method": 99, "proof": "TX1"}).status, 404)
        self.assertEqual(self.do("report", {"ref": "ZCA-x", "method": mid, "proof": "TX1"}).status, 404)
        self.assertEqual(self.do("report", {"ref": ref, "method": mid, "proof": "TX1"}).json_body()["status"], "reported")
        self.assertEqual((self.last()["report"], self.last()["method"], self.payment_alerts()), ("TX1", "MTN MoMo", 1))
        self.assertIn("/admin/academy/#" + ticket, [x for x in self.alerts if "to confirm" in x][0])
        bell = lambda: self.get("/api/admin/inquiries?view=notices", self.cookie, admin.inquiries).json_body()
        waiting = lambda: bell()["to_confirm"]
        self.assertEqual([(n["kind"], n["todo"], n["href"]) for n in bell()["items"]],
                         [("payment", True, "/admin/academy/#" + ticket), ("student", False, "/admin/academy/#" + ticket)])
        with mock.patch.object(academy_store, "to_confirm", side_effect=RuntimeError):  # one source never breaks the bell
            self.assertEqual(bell(), {"ok": True, "items": [], "to_confirm": 0})
        self.assertEqual(self.get("/api/admin/inquiries?view=notices", fn=admin.inquiries).status, 401)
        reg = self.last()["id"]
        for _ in range(2):  # pressing twice must not send a second receipt
            self.assertEqual(self.admin({"registration": reg, "status": "paid"}, "PATCH").json_body()["registration"]["status"], "paid")
        self.assertEqual(waiting(), 0)
        self.assertEqual([m[0] for m in self.mail], ["how to pay", "payment received"])
        self.assertEqual(self.view(ref)["direct"], [])
        self.do("report", {"ref": ref, "method": mid, "proof": "again"})
        self.assertEqual(self.last()["status"], "paid")

    def test_hidden_method_is_not_shown(self):
        ref = self.register().json_body()["ref"]
        mid = self.view(ref)["direct"][0]["id"]
        self.pay_admin({"method": {**METHOD, "id": mid, "visible": False}})
        self.assertEqual((self.view(ref)["direct"], self.catalog()["direct"]), ([], []))
        self.assertEqual(self.do("report", {"ref": ref, "method": mid, "proof": "TX"}).status, 404)

    def test_method_rules(self):
        self.assertEqual(self.pay_admin({"method": {**METHOD, "kind": "bank", "name": "Bank"}}).status, 200)
        self.assertEqual(self.pay_admin({"method": {"kind": "other", "name": "Cash", "instructions": "At our office"}}).status, 200)
        for bad in ({"kind": "x"}, {"name": ""}, {"account_name": ""}, {"account_number": ""}, {"kind": "other", "account_number": ""}):
            self.assertEqual(self.pay_admin({"method": {**METHOD, **bad}}).status, 422, bad)
        self.assertEqual(self.pay_admin({"method": {**METHOD, "id": 99}}).status, 404)
        self.assertEqual(len(self.pay_admin({"method": 1}, "DELETE").json_body()["methods"]), 2)

    def test_status_by_hand_is_limited(self):
        self.register()
        self.assertEqual(self.admin({"registration": 1, "status": "review"}, "PATCH").status, 422)
        self.assertEqual(self.admin({"registration": 9, "status": "paid"}, "PATCH").status, 404)


@unittest.skipUnless(HAS_CRYPTO, "needs the cryptography package")
class OnlinePaymentTests(Base):
    def setUp(self):
        super().setUp()
        self.price()

    def connect(self, key=KEY, secret_hash=HASH):
        return self.pay_admin({"connect": {"secret_key": key, "secret_hash": secret_hash}})

    def start(self, **over):
        self.assertEqual(self.connect().status, 200)
        r = self.register(pay="online", **over)
        self.assertEqual(r.json_body()["pay_url"], "https://checkout.example/pay/1")
        return self.last()["tx_ref"]

    def hook(self, ref, sent=HASH):
        return self.do("webhook", {"event": "charge.completed", "data": {"tx_ref": ref, "status": "successful"}}, {"verif-hash": sent})

    def paid(self, ref, **over):
        self.flw.tx[ref] = {"status": "successful", "amount": 50000, "currency": "RWF", **over}

    def test_connect_checks_and_hides_the_key(self):
        self.assertEqual(self.connect("FLWPUBK-" + "a" * 32 + "-X").status, 422)
        self.assertEqual(self.connect(secret_hash="short").status, 422)
        self.flw.bad_key = True
        self.assertEqual(self.connect().status, 422)
        self.flw.bad_key, self.flw.down = False, True
        self.assertEqual(self.connect().status, 502)
        self.assertEqual(payments._gateway, {})
        self.flw.down = False
        said = self.connect()
        self.assertEqual(said.json_body()["online"]["key_end"], KEY[-4:])
        listed = self.get("/api/admin/payments", self.cookie, academy.admin)
        for text in (str(payments._gateway), json.dumps(said.json_body()), json.dumps(listed.json_body()), json.dumps(self.catalog())):
            self.assertNotIn(KEY, text)
            self.assertNotIn(HASH, text)
        self.assertEqual(listed.json_body()["online"]["webhook_url"], "https://zebracode.app/api/payments/flutterwave")

    def test_changed_session_secret(self):
        self.connect()
        with mock.patch.dict("os.environ", SESSION_SECRET="another-secret-another-secret-123456"):
            self.assertIsNone(payments.gateway())
            self.assertTrue(payments._state()["online"]["unreadable"])

    def test_test_key_is_for_admins_only(self):
        self.connect(TEST_KEY)
        self.assertEqual(self.catalog()["pay"], [])
        self.assertEqual(self.catalog(self.cookie)["pay"], ["card", "momo"])
        self.assertIsNone(self.register(pay="online").json_body()["pay_url"])
        self.assertTrue(self.register(self.cookie, pay="online").json_body()["pay_url"])
        self.assertTrue(self.last()["test"])

    def test_checkout_request(self):
        ref = self.start(lang="fr")
        sent = self.flw.sent[0]
        self.assertEqual((sent["tx_ref"], sent["amount"], sent["currency"]), (ref, 50000, "RWF"))
        self.assertEqual(sent["payment_options"], "card, mobilemoneyrwanda")
        self.assertEqual(sent["redirect_url"], f"https://zebracode.app/fr/academy/courses/{COURSE}/")  # never a made-up host

    def test_switches(self):
        self.connect()
        self.pay_admin({"card": False, "momo": True}, "PATCH")
        self.register(pay="online")
        self.assertEqual(self.flw.sent[0]["payment_options"], "mobilemoneyrwanda")
        self.pay_admin({"gateway": True}, "DELETE")
        self.assertEqual(self.catalog()["pay"], [])

    def test_paid_once(self):
        ref = self.start()
        self.assertEqual(self.get("/api/academy?do=payment&ref=" + ref).json_body()["status"], "pending")
        self.paid(ref)
        for _ in range(2):
            self.assertEqual(self.hook(ref).status, 200)
        self.assertEqual(self.get("/api/academy?do=payment&ref=" + ref).json_body()["status"], "paid")
        self.assertEqual(([m[0] for m in self.mail], self.payment_alerts()), (["payment received"], 1))
        self.assertEqual((self.last()["method"], self.last()["flw_id"]), ("card", "77"))

    def test_webhook_is_only_a_hint(self):
        ref = self.start()
        self.assertEqual(self.hook(ref, "wrong").status, 401)
        self.assertEqual(self.do("webhook", {"data": {"tx_ref": ref}}).status, 401)
        self.assertEqual(self.hook(ref).status, 200)  # says "successful", but Flutterwave itself knows no payment
        self.assertEqual(self.last()["status"], "pending")
        self.assertEqual(self.hook("someone-else").status, 200)
        self.flw.down = True
        self.assertEqual(self.hook(ref).status, 500)  # so that Flutterwave tries again

    def test_wrong_amount_or_currency_needs_review(self):
        for over in ({"amount": 100}, {"currency": "NGN"}, {"amount": None}):
            self.setUp()
            ref = self.start()
            self.paid(ref, **over)
            self.hook(ref)
            self.assertEqual((self.last()["status"], self.mail), ("review", []))

    def test_failed_then_paid(self):
        ref = self.start()
        self.paid(ref, status="failed")
        self.hook(ref)
        self.assertEqual(self.last()["status"], "failed")
        self.paid(ref)
        self.hook(ref)
        self.assertEqual(self.last()["status"], "paid")

    def test_link_failure_still_registers(self):
        self.connect()
        self.flw.down = True
        r = self.register(pay="online")
        self.assertEqual((r.status, r.json_body()["pay_failed"], self.last()["status"]), (201, True, "unpaid"))

    def test_admin_check_and_refund(self):
        ref = self.start()
        self.paid(ref)
        self.assertEqual(self.admin({"registration": 1, "check": True}, "PATCH").json_body()["registration"]["status"], "paid")
        self.admin({"registration": 1, "status": "refunded"}, "PATCH")
        self.hook(ref)  # a late webhook must not undo it
        self.assertEqual(self.last()["status"], "refunded")


if __name__ == "__main__":
    unittest.main()

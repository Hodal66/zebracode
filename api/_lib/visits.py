"""Who visits zebracode.app and the academy: one row per opened page, without cookies and without IP addresses.

POST /api/visits (a rewrite to /api/newsletter?do=visit, because Vercel's Hobby plan limits the function files) comes from assets/site.js.
GET /api/admin/export?view=visitors is the dashboard's page. The academy counts its own visits in portal_visits (app/visits.py there);
this module only reads that table. What is kept, and for how long, is promised on the privacy page: change both together.
"""
import hashlib
import hmac
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

from . import admin, auth, db
from .calls import KIGALI
from .core import Response, json_response
from .inquiry import clean, our_path

KEEP_DAYS = 90
MAX_DAY = 3000  # rows a day, so that a flood can't fill the small database
MAX_VISITOR = 300  # rows a day for one visitor
MAX_ROWS = 60_000  # the most the dashboard adds up at once
PERIODS = (1, 7, 30, 90)
RECENT = 40  # visits listed one by one
TRAIL = 40  # pages listed for each of them
LIVE = timedelta(minutes=5)

COLS = ("at", "visitor", "path", "lang", "source", "country", "city", "device", "browser")
SCHEMA = [
    """CREATE TABLE IF NOT EXISTS site_visits (
        id      BIGSERIAL PRIMARY KEY,
        at      TIMESTAMPTZ NOT NULL DEFAULT now(),
        visitor TEXT NOT NULL,
        path    TEXT NOT NULL,
        lang    TEXT NOT NULL DEFAULT '',
        source  TEXT NOT NULL DEFAULT '',
        country TEXT NOT NULL DEFAULT '',
        city    TEXT NOT NULL DEFAULT '',
        device  TEXT NOT NULL DEFAULT '',
        browser TEXT NOT NULL DEFAULT ''
    )""",
    "CREATE INDEX IF NOT EXISTS site_visits_idx ON site_visits (at)",
]
_ready = False
_site, _academy = [], []  # the in-memory copies for tests and previews

BOT_RE = re.compile(r"(?<!cu)bot|crawl|spider|slurp|preview|headless|lighthouse|facebookexternalhit|whatsapp/|monitor|watch|curl|wget|python|java/|go-http|axios|node", re.I)
HOST_RE = re.compile(r"^[a-z0-9.-]{1,80}$")
BROWSERS = (("Instagram", r"Instagram"), ("Facebook", r"FBAN|FBAV"), ("Edge", r"Edg"), ("Opera", r"OPR/|Opera"), ("Samsung Internet", r"SamsungBrowser"),
            ("Firefox", r"Firefox|FxiOS"), ("Chrome", r"Chrome|CriOS"), ("Safari", r"Safari"))
SOURCES = (("Google", r"(^|\.)google\."), ("Bing", r"(^|\.)bing\.com$"), ("Facebook", r"(^|\.)(facebook|fb)(\.com|\.me)?$"), ("Instagram", r"(^|\.)instagram(\.com)?$"),
           ("X", r"^(t\.co|x|twitter)$|(^|\.)(x|twitter)\.com$"), ("LinkedIn", r"(^|\.)(linkedin(\.com)?|lnkd\.in)$"), ("YouTube", r"(^|\.)youtube(\.com)?$"),
           ("TikTok", r"(^|\.)tiktok(\.com)?$"), ("WhatsApp", r"(^|\.)(whatsapp(\.com)?|wa\.me)$"), ("ChatGPT", r"(^|\.)(chatgpt|openai)(\.com)?$"),
           ("Our website", r"^(www\.)?zebracode\.app$"), ("The academy", r"^academy\.zebracode\.app$"))


def reset_memory():
    """Test helper."""
    _site.clear()
    _academy.clear()


def init():
    global _ready
    if db.use_memory() or _ready:
        return
    with db._connect() as conn:
        for stmt in SCHEMA:
            conn.execute(stmt)
    _ready = True


def _midnight(now):
    return now.astimezone(KIGALI).replace(hour=0, minute=0, second=0, microsecond=0)


def _visitor(req, now):
    """A code for one browser on one day. Tomorrow the same browser gets another one, so days can't be linked."""
    ip = (req.headers.get("x-forwarded-for") or req.remote_addr or "").split(",")[0].strip()
    about = f"visit|{_midnight(now).date()}|{ip}|{req.headers.get('user-agent', '')}"
    return hmac.new(auth._secret(), about.encode("utf-8", "replace"), hashlib.sha256).hexdigest()[:20]


def _device(ua):
    if re.search(r"iPad|Tablet|Android(?!.*Mobi)", ua):
        return "tablet"
    return "phone" if re.search(r"Mobi|iPhone|Opera Mini", ua) else "computer"


def _browser(ua):
    return next((name for name, pattern in BROWSERS if re.search(pattern, ua)), "Other")


def _came_from(value):
    """The name of the website that led here, or what our own link says with utm_source. Never the whole address."""
    value = clean(value, 80).lower()
    return value if HOST_RE.match(value) else ""


def record(req, body, now=None):
    """Keep one opened page. Returns whether it was counted."""
    now = now or datetime.now(timezone.utc)
    ua, path = req.headers.get("user-agent", ""), our_path(body.get("path"))
    if not path or path.startswith(("/admin", "/api")) or not ua or BOT_RE.search(ua) or req.headers.get("sec-gpc") == "1" or auth.is_authed(req):
        return False
    country = req.headers.get("x-vercel-ip-country", "")
    row = {"at": now, "visitor": _visitor(req, now), "path": path, "lang": body["lang"] if body.get("lang") in ("fr", "sw", "rw") else "en",
           "source": _came_from(body.get("source")), "country": country if re.fullmatch("[A-Z]{2}", country) else "",
           "city": clean(unquote(req.headers.get("x-vercel-ip-city", "")), 80), "device": _device(ua), "browser": _browser(ua)}
    init()
    today = _midnight(now)
    if db.use_memory():
        rows = [r for r in _site if r["at"] >= today]
        if len(rows) >= MAX_DAY or sum(r["visitor"] == row["visitor"] for r in rows) >= MAX_VISITOR:
            return False
        _site.append(row)
        return True
    return bool(db._query(
        f"""INSERT INTO site_visits ({', '.join(COLS)}) SELECT {', '.join(['%s'] * len(COLS))}
            WHERE (SELECT count(*) < %s AND count(*) FILTER (WHERE visitor = %s) < %s FROM site_visits WHERE at >= %s) RETURNING id""",
        (*(row[c] for c in COLS), MAX_DAY, row["visitor"], MAX_VISITOR, today)))


def handle(req):
    """The browser does not wait for the answer, so it never says more than "done"."""
    if req.method != "POST":
        return json_response(405, {"ok": False}, [("Allow", "POST")])
    if not auth.same_origin_json(req):
        return json_response(400, {"ok": False})
    try:
        record(req, req.json())
    except ValueError:
        return json_response(400, {"ok": False})
    except Exception as exc:  # noqa: BLE001 - counting must never disturb anybody
        print("visit not counted:", type(exc).__name__)
    return Response(204, b"", [("Cache-Control", "no-store")])


def clean_up(now=None):
    """Forget old visits. The scheduled job calls this."""
    before = (now or datetime.now(timezone.utc)) - timedelta(days=KEEP_DAYS)
    if db.use_memory():
        _site[:] = [r for r in _site if r["at"] >= before]
    elif db.configured():
        init()
        db._query("DELETE FROM site_visits WHERE at < %s", (before,), fetch="none")


# ---------- dashboard
def _rows(since, site):
    """(rows, oldest first; whether the academy counts yet)"""
    init()
    if db.use_memory():
        out = [{**r, "site": "website", "student": False} for r in _site if site != "academy" and r["at"] >= since]
        out += [{**r, "site": "academy"} for r in _academy if site != "website" and r["at"] >= since]
        return sorted(out, key=lambda r: r["at"]), True
    counts = db._query("SELECT to_regclass('portal_visits') IS NOT NULL AS ok", fetch="one")["ok"]
    parts = []
    if site != "academy":
        parts.append("SELECT 'website' AS site, false AS student, at, visitor, path, lang, source, country, city, device, browser FROM site_visits WHERE at >= %s")
    if site != "website" and counts:
        parts.append("SELECT 'academy' AS site, student, at, visitor, path, '' AS lang, source, country, city, device, browser FROM portal_visits WHERE at >= %s")
    if not parts:
        return [], counts
    rows = db._query(" UNION ALL ".join(parts) + " ORDER BY at DESC LIMIT %s", (*[since] * len(parts), MAX_ROWS))
    return rows[::-1], counts


def _source_name(value):
    return next((name for name, pattern in SOURCES if re.search(pattern, value)), value.removeprefix("www."))


def _page(row):
    """One address for a page in all its languages."""
    from .reports import _path
    return _path(row["path"]) if row["site"] == "website" else row["path"]


def _top(counter, n=10):
    return [{"name": k, "visitors": v} for k, v in sorted(counter.items(), key=lambda x: (-x[1], str(x[0])))[:n]]


def report(days=7, site="all", now=None):
    """Everything the page shows. A visitor is one browser on one day, counted once on each of our two addresses."""
    now = now or datetime.now(timezone.utc)
    start = _midnight(now) - timedelta(days=days - 1)
    before = start - timedelta(days=days)
    compare = days * 2 <= KEEP_DAYS
    rows, academy = _rows(before if compare else start, site)
    cut = len(rows) >= MAX_ROWS
    rows = [r for r in rows if r["at"] <= now]  # one that came in meanwhile may belong to the next day
    if compare:
        until = now - timedelta(days=days)  # the same part of the day, so that a morning is not compared with a whole day
        earlier = [r for r in rows if r["at"] < until]
        rows = [r for r in rows if r["at"] >= start]
    visits = {}
    for r in rows:
        visits.setdefault((r["site"], r["visitor"]), []).append(r)

    fmt = "%H" if days == 1 else "%Y-%m-%d"
    names = [f"{h:02d}" for h in range(24)] if days == 1 else [f"{start + timedelta(days=n):%Y-%m-%d}" for n in range(days)]
    series = {n: {"name": n, "website": set(), "academy": set(), "views": 0} for n in names}
    pages, sources, countries, devices, browsers, langs = {}, Counter(), Counter(), Counter(), Counter(), Counter()
    for r in rows:
        spot = series[r["at"].astimezone(KIGALI).strftime(fmt)]
        spot[r["site"]].add(r["visitor"])
        spot["views"] += 1
        page = pages.setdefault((r["site"], _page(r)), {"views": 0, "who": set()})
        page["views"] += 1
        page["who"].add(r["visitor"])
    listed = []
    for (where, _), opened in visits.items():
        first = opened[0]
        source = _source_name(next((r["source"] for r in opened if r["source"]), ""))
        for counter, value in ((sources, source), (countries, first["country"]), (devices, first["device"]), (browsers, first["browser"])):
            counter[value] += 1
        if where == "website":
            langs[first["lang"]] += 1
        listed.append({"site": where, "first": first["at"], "last": opened[-1]["at"], "live": now - opened[-1]["at"] <= LIVE, "student": any(r["student"] for r in opened),
                       "source": source, "country": first["country"], "city": first["city"], "device": first["device"], "browser": first["browser"],
                       "views": len(opened), "pages": [{"at": r["at"], "page": r["path"]} for r in opened[-TRAIL:]]})
    listed.sort(key=lambda v: v["last"], reverse=True)
    return {"days": days, "site": site, "academy_counts": academy, "cut": cut,
            "totals": {"visitors": len(visits), "views": len(rows), "live": sum(v["live"] for v in listed)},
            "before": {"visitors": len({(r["site"], r["visitor"]) for r in earlier}), "views": len(earlier)} if compare and earlier else None,
            "series": [{"name": s["name"], "website": len(s["website"]), "academy": len(s["academy"]), "views": s["views"]} for s in series.values()],
            "pages": sorted(({"site": k[0], "page": k[1], "visitors": len(p["who"]), "views": p["views"]} for k, p in pages.items()),
                            key=lambda p: (-p["visitors"], -p["views"], p["page"]))[:12],
            "sources": _top(sources), "countries": _top(countries), "devices": _top(devices), "browsers": _top(browsers), "langs": _top(langs),
            "recent": listed[:RECENT]}


def dashboard(req):
    ok, err = admin._authed(req)
    if not ok:
        return err
    if req.method != "GET":
        return json_response(405, {"ok": False}, [("Allow", "GET")])
    days, site = req.query.get("days", "7"), req.query.get("site", "all")
    if days not in map(str, PERIODS) or site not in ("all", "website", "academy"):
        return json_response(422, {"ok": False, "error": "Unknown period or website"})
    try:
        return json_response(200, {"ok": True, **report(int(days), site)})
    except Exception as exc:  # noqa: BLE001
        print("visitors failed:", type(exc).__name__, exc)
        return json_response(500, {"ok": False, "error": "Database error. Is Neon connected?"})

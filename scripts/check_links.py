#!/usr/bin/env python3
"""Audits the generated site: python3 scripts/check_links.py

Verifies every internal link, fragment, image and script resolves; flags dead/empty links, unsafe
external links, and structural/SEO problems. Exits 1 if anything is wrong.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIMARY = "https://zebracode.app"


def read(rel):
    with open(os.path.join(ROOT, rel.lstrip("/")), encoding="utf-8", newline="") as f:
        return f.read()


def file_for(u):
    return u + "index.html" if u.endswith("/") else u


def main():
    pages = json.loads(read("scripts/pages.json"))
    html = {u: read(file_for(u)) for u in pages}
    html["/404.html"] = read("404.html")
    ids = lambda s: set(re.findall(r'\bid="([^"]+)"', s))  # noqa: E731
    problems = []
    checked = external = mail = wa = 0

    for page, src in html.items():
        for m in re.finditer(r"<a\b([^>]*)>", src):
            attrs = m.group(1)
            hm = re.search(r'\bhref="([^"]*)"', attrs)
            href = hm.group(1) if hm else None
            checked += 1
            if href in (None, "", "#"):
                problems.append(f"{page}: anchor with empty href → {attrs[:80]}")
                continue
            if href.startswith("mailto:"):
                mail += 1
                if not re.match(r"^mailto:[^@\s]+@[^@\s]+\.[^@\s]+", href):
                    problems.append(f"{page}: bad mailto {href}")
                continue
            if href.startswith("tel:"):
                if not re.match(r"^tel:\+\d{8,15}$", href):
                    problems.append(f"{page}: bad tel {href}")
                continue
            if re.match(r"^https?://", href):
                external += 1
                if href.startswith("https://wa.me/"):
                    wa += 1
                    if not href.startswith("https://wa.me/250782439775"):
                        problems.append(f"{page}: wrong WhatsApp number {href}")
                    if "text=" not in href:
                        problems.append(f"{page}: WhatsApp link without prefilled text")
                if 'target="_blank"' not in attrs or 'rel="noopener' not in attrs:
                    problems.append(f"{page}: external link missing target/rel → {href}")
                continue
            p0, _, frag = href.partition("#")
            pp = p0.split("?")[0]
            target = page if pp == "" else pp
            if not target.startswith("/"):
                problems.append(f"{page}: relative link {href}")
                continue
            key = target if target.endswith("/") or target.endswith(".html") else target + "/"
            if key not in html and not os.path.exists(os.path.join(ROOT, file_for(target).lstrip("/"))):
                problems.append(f"{page}: broken internal link {href}")
                continue
            if frag and key in html and frag not in ids(html[key]):
                problems.append(f"{page}: missing anchor #{frag} on {key}")

        for m in re.finditer(r'\b(?:src|href)="(/assets/[^"?#]+)"', src):
            checked += 1
            if not os.path.exists(os.path.join(ROOT, m.group(1).lstrip("/"))):
                problems.append(f"{page}: missing asset {m.group(1)}")
        for m in re.finditer(r"<img\b([^>]*)>", src):
            if not re.search(r'\balt="[^"]+"', m.group(1)):
                problems.append(f"{page}: image without alt")
            if not re.search(r"\bwidth=", m.group(1)):
                problems.append(f"{page}: image without width/height")

        h1 = len(re.findall(r"<h1\b", src))
        if h1 != 1:
            problems.append(f"{page}: {h1} <h1> elements")
        if not re.search(r"<title>[^<]{10,}", src):
            problems.append(f"{page}: weak/missing <title>")
        tm = re.search(r"<title>([^<]*)", src)
        title = re.sub(r"&(#\d+|#x[0-9a-f]+|\w+);", "&", tm.group(1) if tm else "", flags=re.I)
        if len(title) > 70:
            problems.append(f"{page}: <title> is {len(title)} characters (max 70)")
        dm = re.search(r'<meta name="description" content="([^"]*)"', src)
        d = dm.group(1) if dm else None
        max_d = 220 if re.match(r"^/(fr|sw|rw)/", page) else 175  # translations run longer than English
        if not d or len(d) < 50 or len(d) > max_d:
            problems.append(f"{page}: meta description length {len(d) if d else 0}")
        if 'rel="canonical"' not in src:
            problems.append(f"{page}: no canonical")
        for m in re.finditer(r"<button\b([^>]*)>", src):
            if not re.search(r"\btype=", m.group(1)):
                problems.append(f"{page}: <button> without type → {m.group(1)[:60]}")

    # primary domain: every absolute self-reference must use zebracode.app (never the old *.vercel.app address)
    for p, s in html.items():
        if "zebracode.vercel.app" in s:
            problems.append(f"{p}: mentions zebracode.vercel.app (use {PRIMARY})")
        cm = re.search(r'rel="canonical" href="([^"]*)"', s)
        if cm and not cm.group(1).startswith(PRIMARY + "/"):
            problems.append(f"{p}: canonical not on {PRIMARY} → {cm.group(1)}")
        om = re.search(r'property="og:url" content="([^"]*)"', s)
        if om and not om.group(1).startswith(PRIMARY + "/"):
            problems.append(f"{p}: og:url not on {PRIMARY} → {om.group(1)}")
        im = re.search(r'property="og:image" content="([^"]*)"', s)
        if im and not os.path.exists(os.path.join(ROOT, im.group(1).replace(PRIMARY, "").lstrip("/"))):
            problems.append(f"{p}: og:image file missing → {im.group(1)}")

    robots = read("robots.txt")
    if f"Sitemap: {PRIMARY}/sitemap.xml" not in robots:
        problems.append(f'robots.txt: Sitemap line must be "Sitemap: {PRIMARY}/sitemap.xml"')
    if "Disallow: /admin/" not in robots or "Disallow: /api/" not in robots:
        problems.append("robots.txt: must block /admin/ and /api/")
    locs = re.findall(r"<loc>([^<]*)</loc>", read("sitemap.xml"))
    if len(locs) != len(pages):
        problems.append(f"sitemap.xml: {len(locs)} URLs but {len(pages)} pages")
    for loc in locs:
        if not loc.startswith(PRIMARY + "/"):
            problems.append(f"sitemap.xml: URL not on {PRIMARY} → {loc}")

    seen = {}
    for p, s in html.items():
        tm = re.search(r"<title>([^<]*)", s)
        seen.setdefault(tm.group(1) if tm else None, []).append(p)
    for t, ps in seen.items():
        if len(ps) > 1:
            problems.append(f'duplicate <title> "{t}" on {", ".join(ps)}')

    print(f"pages: {len(html)} | links checked: {checked} | external: {external} (WhatsApp {wa}) | mailto: {mail}")
    if problems:
        print(f"\n{len(problems)} PROBLEM(S):")
        for p in problems:
            print(" - " + p)
        return 1
    print("No broken links, dead anchors, missing assets, empty hrefs or structural problems found.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

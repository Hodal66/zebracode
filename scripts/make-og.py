"""Generate a 1200x630 social sharing image for every page into assets/og/.

Run after `python3 scripts/build.py` (it reads the built pages), then build again so pages pick up the images:
    pip install fonttools brotli cairocffi
    python3 scripts/make-og.py && python3 scripts/build.py
Only images whose title/description changed are redrawn.
"""
import hashlib, html, json, math, os, re, tempfile
import cairocffi as cairo
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "og")
W, H = 1200, 630
BLUE = (0x2F / 255, 0x6F / 255, 0xED / 255)
EYEBROW = {"services": "Service", "work": "Our work", "academy": "ZEBRACODE Academy", "insights": "Insights",
           "swiftmarket": "SwiftMarket", "pricing": "Pricing", "about": "About", "contact": "Contact",
           "start-a-project": "Start a project", "privacy": "Policy", "terms": "Policy"}


# section labels for the translated pages (the page title and description come from the translated page itself)
EYEBROW_I18N = {
    "fr": {"Service": "Service", "Our work": "Nos réalisations", "Insights": "Articles", "Pricing": "Tarifs", "About": "À propos",
           "Contact": "Contact", "Start a project": "Démarrer un projet", "Policy": "Politique",
           "Digital products · Design · Technology": "Produits numériques · Design · Technologie"},
    "sw": {"Service": "Huduma", "Our work": "Kazi zetu", "Insights": "Makala", "Pricing": "Bei", "About": "Kuhusu",
           "Contact": "Mawasiliano", "Start a project": "Anzisha mradi", "Policy": "Sera",
           "Digital products · Design · Technology": "Bidhaa za kidijitali · Usanifu · Teknolojia"},
    "rw": {"Service": "Serivisi", "Our work": "Ibyo twakoze", "Insights": "Inyandiko", "Pricing": "Ibiciro", "About": "Abo turi bo",
           "Contact": "Twandikire", "Start a project": "Tangira umushinga", "Policy": "Politiki",
           "Digital products · Design · Technology": "Ibicuruzwa by’ikoranabuhanga · Igishushanyo · Ikoranabuhanga"},
}


def static_font(woff2, weight, name):
    f = TTFont(os.path.join(ROOT, "assets", "fonts", woff2))
    f.flavor = None
    inst = instancer.instantiateVariableFont(f, {"wght": weight})
    path = os.path.join(tempfile.gettempdir(), f"{name}-{weight}.ttf")
    inst.save(path)
    return path


def slug_for(url):
    s = url.strip("/").replace("/", "-")
    return s or "home"


def wrap(ctx, text, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if ctx.text_extents(t)[4] <= max_w or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def draw(url, title, desc, out):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, W * 0.6, H)
    g.add_color_stop_rgb(0, 0x1C / 255, 0x2A / 255, 0x45 / 255)
    g.add_color_stop_rgb(1, 0x0F / 255, 0x14 / 255, 0x1C / 255)
    c.set_source(g); c.paint()
    # soft blue glow, right
    r = cairo.RadialGradient(1010, 250, 10, 1010, 250, 330)
    r.add_color_stop_rgba(0, *BLUE, 0.35); r.add_color_stop_rgba(1, *BLUE, 0)
    c.set_source(r); c.paint()
    # faint grid
    c.set_source_rgba(1, 1, 1, 0.035); c.set_line_width(1)
    for x in range(0, W, 64): c.move_to(x + .5, 0); c.line_to(x + .5, H)
    for y in range(0, H, 64): c.move_to(0, y + .5); c.line_to(W, y + .5)
    c.stroke()
    # ring mark, right
    c.set_source_rgba(*BLUE, 0.9); c.set_line_width(14)
    c.arc(1010, 250, 120, 0, 2 * math.pi); c.stroke()
    c.set_source_rgba(*BLUE, 0.35); c.set_line_width(6)
    c.arc(1010, 250, 165, -0.6, 2.2); c.stroke()

    parts = url.strip("/").split("/")
    lang = parts[0] if parts and parts[0] in EYEBROW_I18N else None
    seg = (parts[1] if lang and len(parts) > 1 else ("" if lang else parts[0])) if url != "/" else ""
    eyebrow = EYEBROW.get(seg, "Digital products · Design · Technology")
    if lang: eyebrow = EYEBROW_I18N[lang].get(eyebrow, eyebrow)
    eyebrow = eyebrow.upper()
    c.set_source_rgb(*BLUE); c.rectangle(70, 77, 34, 3); c.fill()
    c.select_font_face("ZC Body Bold"); c.set_font_size(19)
    c.set_source_rgba(0.72, 0.78, 0.9, 1); c.move_to(118, 86); c.show_text(eyebrow)

    max_w = 760 if seg else 1060
    size = 64
    c.select_font_face("ZC Head")
    while True:
        c.set_font_size(size); lines = wrap(c, title, max_w)
        if len(lines) <= 3 or size <= 44: break
        size -= 4
    lines = lines[:4]
    y = 150 + size
    c.set_source_rgb(1, 1, 1)
    for ln in lines:
        c.move_to(70, y); c.show_text(ln); y += size * 1.12

    c.select_font_face("ZC Body"); c.set_font_size(24); c.set_source_rgba(0.62, 0.67, 0.75, 1)
    dl = wrap(c, desc, max_w)
    if len(dl) > 2:
        dl = dl[:2]; dl[1] = dl[1].rstrip(".,;: ") + "…"
    y += 18
    for ln in dl:
        c.move_to(70, y); c.show_text(ln); y += 34

    # wordmark + domain
    c.select_font_face("ZC Head"); c.set_font_size(30); c.set_source_rgb(1, 1, 1)
    c.move_to(70, 570); c.show_text("ZEBRA")
    x = 70 + c.text_extents("ZEBRA")[4] + 6
    c.set_source_rgb(*BLUE); c.arc(x + 12, 559, 12, 0, 2 * math.pi); c.fill()
    c.set_source_rgb(1, 1, 1); c.move_to(x + 30, 570); c.show_text("CODE")
    c.select_font_face("ZC Body Bold"); c.set_font_size(20); c.set_source_rgba(0.72, 0.78, 0.9, 1)
    t = "zebracode.app"; c.move_to(W - 70 - c.text_extents(t)[4], 568); c.show_text(t)
    import io
    from PIL import Image
    buf = io.BytesIO(); surf.write_to_png(buf); buf.seek(0)
    Image.open(buf).convert("RGB").save(out, "JPEG", quality=86, optimize=True, progressive=True)


def main():
    # make the brand fonts visible to cairo's toy API through fontconfig
    fdir = os.path.join(tempfile.gettempdir(), "zc-og-fonts"); os.makedirs(fdir, exist_ok=True)
    fonts = {"ZC Head": static_font("space-grotesk.woff2", 600, "sg"),
             "ZC Body": static_font("manrope.woff2", 500, "mr"),
             "ZC Body Bold": static_font("manrope.woff2", 700, "mrb")}
    for fam, p in fonts.items():
        t = TTFont(p)
        for rec in t["name"].names:
            if rec.nameID in (1, 4, 16):
                rec.string = fam
        t.save(os.path.join(fdir, fam.replace(" ", "") + ".ttf"))
    conf = os.path.join(fdir, "fonts.conf")
    open(conf, "w").write(f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>{fdir}</dir>'
                          f'<include ignore_missing="yes">/etc/fonts/fonts.conf</include><cachedir>{fdir}/cache</cachedir></fontconfig>')
    os.environ["FONTCONFIG_FILE"] = conf

    os.makedirs(OUT, exist_ok=True)
    pages = json.load(open(os.path.join(ROOT, "scripts", "pages.json")))
    idx_path = os.path.join(OUT, "index.json")
    idx = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    made = 0
    for url in pages:
        if url == "/": continue  # the home page keeps the hand-made assets/og.png
        doc = open(os.path.join(ROOT, url.strip("/"), "index.html"), encoding="utf-8").read()
        title = html.unescape(re.search(r"<title>(.*?)</title>", doc).group(1)).replace(" | ZEBRACODE", "")
        desc = html.unescape(re.search(r'<meta name="description" content="(.*?)">', doc).group(1))
        key = hashlib.sha256(f"v2|{title}|{desc}".encode()).hexdigest()[:16]
        slug = slug_for(url); out = os.path.join(OUT, slug + ".jpg")
        if idx.get(url) == key and os.path.exists(out): continue
        draw(url, title, desc, out); idx[url] = key; made += 1
    json.dump(idx, open(idx_path, "w"), indent=2)
    print(f"og images: {made} drawn, {len(pages) - 1 - made} unchanged")


if __name__ == "__main__":
    main()

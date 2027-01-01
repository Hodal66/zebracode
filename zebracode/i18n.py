"""Multilingual output. Runs at the end of the build.

English pages are the source. For every other language this module writes a translated copy under
/<lang>/ (e.g. /fr/services/), using content/i18n/<lang>.json: { "English text": "Translation" }.
It also: writes content/i18n/catalog.json (every translatable English string, so nothing is missed),
adds hreflang links and a language switcher to every page, rewrites internal links, canonical URLs
and structured data for each language, generates /assets/i18n/<lang>.js for the form and wizard text,
and rebuilds sitemap.xml and scripts/pages.json with all languages.
Missing translations fall back to English and are listed in the build output.
"""
import hashlib
import html as _html
import json
import os
import re
import unicodedata
from urllib.parse import quote, unquote

from .data import ROOT
from .site import SITE
from .util import dumps, read_text, write_text

I18N_DIR = os.path.join(ROOT, 'content', 'i18n')
LANGS = [
    {'code': 'en', 'name': 'English', 'short': 'EN'},
    {'code': 'fr', 'name': 'Français', 'short': 'FR'},
    {'code': 'sw', 'name': 'Kiswahili', 'short': 'SW'},
    {'code': 'rw', 'name': 'Ikinyarwanda', 'short': 'RW'},
]
LOCALES = {'en': 'en_US', 'fr': 'fr_FR', 'sw': 'sw_KE', 'rw': 'rw_RW'}  # og:locale, for link previews
EXTRA = [  # strings the build inserts itself
    'Language', 'Choose language',
    'This page is a translation for convenience. If anything differs, the English version applies.',
]
KEEP = {'ZEBRACODE', 'SwiftMarket', 'ZEBRACODE Academy', 'WhatsApp', 'AI', 'UI/UX', 'MoMo', 'Kigali', 'Rwanda', 'iOS', 'Android'}
TEXT_ATTRS = ['alt', 'title', 'aria-label', 'placeholder']
META_KEYS = re.compile(r'^(description|og:title|og:description|twitter:title|twitter:description)$')
SKIP_TAGS = re.compile(r'^(script|style|svg|code|pre)$')
SKIP_JSON_KEYS = {'@context', '@type', '@id', 'url', 'item', 'email', 'telephone', 'image', 'mainEntityOfPage', 'hasMap', 'datePublished', 'dateModified',
                  'inLanguage', 'addressCountry', 'priceCurrency', 'price'}
_WS = re.compile(r'\s+')
_ENTITY = re.compile(r'&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos|nbsp);', re.I)
_NAMED = {'amp': '&', 'lt': '<', 'gt': '>', 'quot': '"', 'apos': "'", 'nbsp': '\u00a0'}


# ---------- helpers
def decode(s):
    def rep(m):
        e = m.group(1).lower()
        if e in _NAMED:
            return _NAMED[e]
        return chr(int(e[2:], 16) if e[1] == 'x' else int(e[1:], 10))
    return _ENTITY.sub(rep, s)


def esc_text(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def esc_attr(s):
    return esc_text(s).replace('"', '&quot;')


def norm(s):
    return _WS.sub(' ', s).strip()


def _has_two_letters(s):
    run = 0
    for ch in s:
        if unicodedata.category(ch).startswith('L'):
            run += 1
            if run >= 2:
                return True
        else:
            run = 0
    return False


_URLISH = re.compile(r'^(https?:|mailto:|tel:|www\.)')
_EMAILISH = re.compile(r'^[\w.+-]+@[\w-]+\.[\w.]+$', re.A)


def translatable(s):
    return _has_two_letters(s) and not _URLISH.search(s) and not _EMAILISH.search(s) and s not in KEEP


def is_internal(href):
    if not href.startswith('/') or href.startswith('//') or re.match(r'^/(assets|api|admin)/', href):
        return False
    bare = href.split('?')[0].split('#')[0]
    return not re.search(r'\.[a-z0-9]{2,5}($|[?#])', bare, re.I)


def prefix(lang, href):
    return href if lang == 'en' or not is_internal(href) else '/%s%s' % (lang, href)


def prefix_abs(lang, url):
    if lang == 'en' or not url.startswith(SITE['url'] + '/'):
        return url
    rest = url[len(SITE['url']):]
    return SITE['url'] + prefix(lang, rest) if is_internal(rest) else url


_TOKENS = re.compile(r'(<!--[\s\S]*?-->|<[^>]+>)')
_TAGNAME = re.compile(r'^</?([a-zA-Z][\w-]*)', re.A)


def walk(html, text=None, tag=None, json_cb=None):
    """Walk HTML as alternating text and tag tokens (the same tokenisation the Node build used)."""
    parts = _TOKENS.split(html)
    out = []
    skip = None
    ld = False
    for i, p in enumerate(parts):
        if i % 2 == 1:
            m = _TAGNAME.match(p)
            name = m.group(1).lower() if m else ''
            if skip:
                if p.startswith('</') and name == skip:
                    skip = None
                out.append(p)
                continue
            if not p.startswith('</') and SKIP_TAGS.match(name) and not p.endswith('/>'):
                skip = name
                ld = name == 'script' and 'application/ld+json' in p
            out.append(tag(p, name) if tag else p)
            continue
        if skip:
            out.append(json_cb(p) if (ld and skip == 'script' and json_cb) else p)
            continue
        out.append(text(p) if text else p)
    return ''.join(out)


_WA = re.compile(r'^https://wa\.me/[^?]*\?text=(.*)$')


def wa_text(href):
    m = _WA.match(decode(href))
    if not m:
        return None
    try:
        return norm(unquote(m.group(1), errors='strict'))
    except UnicodeDecodeError:
        return None


def wa_swap(href, fn):
    t = wa_text(href)
    if t is None:
        return href
    base = decode(href).split('?')[0]
    return esc_attr('%s?text=%s' % (base, quote(fn(t), safe="-_.!~*'()")))


_ATTR = re.compile(r'\s([\w:-]+)="([^"]*)"', re.A)


def attrs_of(tag):
    return {m.group(1): m.group(2) for m in _ATTR.finditer(tag)}


def json_strings(v, fn, key=None):
    if isinstance(v, str):
        return v if key in SKIP_JSON_KEYS else fn(v)
    if isinstance(v, list):
        return [json_strings(x, fn, key) for x in v]
    if isinstance(v, dict):
        return {k: json_strings(x, fn, k) for k, x in v.items()}
    return v


def collect(html, found):
    def on_text(t):
        n = norm(decode(t))
        if translatable(n):
            found.append(n)
        return t

    def on_tag(t, name):
        a = attrs_of(t)
        for k in TEXT_ATTRS:
            if a.get(k):
                n = norm(decode(a[k]))
                if translatable(n):
                    found.append(n)
        if a.get('href'):
            w = wa_text(a['href'])
            if w and translatable(w):
                found.append(w)
        if name == 'meta' and (META_KEYS.match(a.get('name', '')) or META_KEYS.match(a.get('property', ''))) and a.get('content'):
            n = norm(decode(a['content']))
            if translatable(n):
                found.append(n)
        return t

    def on_json(j):
        try:
            def grab(s):
                n = norm(s)
                if translatable(n):
                    found.append(n)
                return s
            json_strings(json.loads(j), grab)
        except ValueError:
            pass
        return j

    walk(html, on_text, on_tag, on_json)


# ---------- translate one page
def translate_page(html, lang, dic, missing, url_path):
    def tr(s):
        n = norm(s)
        if not translatable(n):
            return s
        t = dic.get(n)
        if t:
            return t
        missing.add(n)
        return s

    def on_text(t):
        dec = decode(t)
        n = norm(dec)
        if not translatable(n):
            return t
        lead = re.match(r'^\s*', dec).group(0)
        trail = re.search(r'\s*$', dec).group(0)
        return lead + esc_text(tr(n)) + trail

    def on_tag(t, name):
        tag = t

        def href_sub(m):
            v = m.group(2)
            return ' %s="%s"' % (m.group(1), wa_swap(v, tr) if wa_text(v) is not None else prefix(lang, v))
        tag = re.sub(r'\s(href)="([^"]*)"', href_sub, tag)
        for k in TEXT_ATTRS:
            tag = re.sub(r'\s%s="([^"]*)"' % k, lambda m, k=k: ' %s="%s"' % (k, esc_attr(tr(decode(m.group(1))))), tag, count=1)
        if name == 'meta':
            a = attrs_of(tag)
            if (META_KEYS.match(a.get('name', '')) or META_KEYS.match(a.get('property', ''))) and a.get('content'):
                tag = re.sub(r'\scontent="([^"]*)"', lambda m: ' content="%s"' % esc_attr(tr(decode(m.group(1)))), tag, count=1)
            if (a.get('property') == 'og:image' or a.get('name') == 'twitter:image') and url_path != '/404.html':
                slug = re.sub(r'/', '-', re.sub(r'^/|/$', '', '%s%s' % (lang, url_path)))
                if os.path.exists(os.path.join(ROOT, 'assets', 'og', slug + '.jpg')):
                    new = ' content="%s/assets/og/%s.jpg"' % (SITE['url'], slug)
                    tag = re.sub(r'\scontent="([^"]*)"', lambda m: new, tag, count=1)
            if a.get('property') == 'og:url':
                tag = re.sub(r'\scontent="([^"]*)"', lambda m: ' content="%s"' % prefix_abs(lang, m.group(1)), tag, count=1)
        if name == 'link' and 'rel="canonical"' in tag:
            tag = re.sub(r'href="([^"]*)"', lambda m: 'href="%s"' % prefix_abs(lang, re.sub(r'^/[a-z]{2}(?=/)', '', m.group(1), count=1)), tag, count=1)
        if name == 'html':
            tag = re.sub(r'lang="[^"]*"', 'lang="%s"' % lang, tag, count=1)
        return tag

    def fix_urls(v, key=None):
        if isinstance(v, str):
            return prefix_abs(lang, v) if key in ('url', 'item', 'mainEntityOfPage') else v
        if isinstance(v, list):
            return [fix_urls(x, key) for x in v]
        if isinstance(v, dict):
            return {k: fix_urls(x, k) for k, x in v.items()}
        return v

    def on_json(j):
        try:
            data = json.loads(j)
        except ValueError:
            return j
        t2 = json_strings(data, lambda s: prefix_abs(lang, s) if s.startswith(SITE['url']) else tr(s))
        done = fix_urls(t2)
        if isinstance(done, dict) and done.get('@type') in ('BlogPosting', 'Blog', 'Course', 'Service', 'WebSite', 'FAQPage'):
            done['inLanguage'] = lang
        return dumps(done).replace('<', '\\u003c')

    out = walk(html, on_text, on_tag, on_json)
    if lang != 'en':
        out = out.replace('<script src="/assets/site.js" defer></script>', '<script src="/assets/i18n/%s.js" defer></script><script src="/assets/site.js" defer></script>' % lang, 1)
        if re.match(r'^/(privacy|terms)/$', url_path):
            note = tr(EXTRA[2])
            out = re.sub(r'(<p class="small draft">[\s\S]*?</p>)', lambda m: m.group(1) + '<p class="small draft">%s</p>' % esc_text(note), out, count=1)
    return out


def decorate(html, lang, url_path, dic):
    def t(s):
        return s if lang == 'en' else dic.get(s, s)

    def lang_url(code):
        return url_path if code == 'en' else '/%s%s' % (code, url_path)

    alts = ''.join('<link rel="alternate" hreflang="%s" href="%s%s">' % (l['code'], SITE['url'], lang_url(l['code'])) for l in LANGS) + \
        '<link rel="alternate" hreflang="x-default" href="%s%s">' % (SITE['url'], url_path)
    locales = '<meta property="og:locale" content="%s">' % LOCALES[lang] + ''.join('<meta property="og:locale:alternate" content="%s">' % v for k, v in LOCALES.items() if k != lang)
    html = html.replace('</head>', alts + '\n' + locales + '\n</head>', 1)
    cur = next(l for l in LANGS if l['code'] == lang)
    links = ''.join('<a href="%s" hreflang="%s" lang="%s"%s>%s</a>' % (lang_url(l['code']), l['code'], l['code'], ' aria-current="true"' if l['code'] == lang else '', l['name']) for l in LANGS)
    sw = ('<details class="lang-switch"><summary aria-label="%s"><span>%s</span><svg class="ic chev" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="m6 9 6 6 6-6"/></svg></summary><div class="lang-menu" role="group" aria-label="%s">%s</div></details>'
          % (esc_attr(t('Choose language')), cur['short'], esc_attr(t('Language')), links))
    html = html.replace('<div class="nav-right">', '<div class="nav-right">' + sw, 1)
    mm = '<div class="mm-langs" role="group" aria-label="%s">%s</div>' % (esc_attr(t('Language')), links)
    html = html.replace('<div class="mm-foot">', mm + '<div class="mm-foot">', 1)
    return html


# ---------- strings used by the browser scripts and the API (translated through the same dictionaries)
def _js_strings():
    found = []
    for fname in ('site.js', 'crossing.js', 'wizard.js', 'booking.js', 'care-plans.js', 'academy.js'):
        src = read_text(os.path.join(ROOT, 'assets', fname))
        for m in re.finditer(r"\bT\(\s*'((?:[^'\\]|\\.)*)'", src):
            found.append(m.group(1).replace("\\'", "'"))
        for m in re.finditer(r"\bT\(\w+ === '[^']*' \? '((?:[^'\\]|\\.)*)' : '((?:[^'\\]|\\.)*)'", src):
            found += [m.group(1), m.group(2)]
        for m in re.finditer(r"\bT\(step === 4 \? '([^']*)' : \(step === 5 \? '([^']*)' : '([^']*)'\)\)", src):
            found += [m.group(1), m.group(2), m.group(3)]
        for m in re.finditer(r"\bT\(step === 5 \? '([^']*)' : '([^']*)'\)", src):
            found += [m.group(1), m.group(2)]
    wiz = read_text(os.path.join(ROOT, 'assets', 'wizard.js'))
    for m in re.finditer(r"var (?:typeOptions|complexityOptions|timelineOptions) = (\[.*?\]);", wiz):
        found += re.findall(r"'([^']+)'", m.group(1))
    for m in re.finditer(r"\[\['Project type'[^\n]*", wiz):
        found += re.findall(r"\['([^']+)'", m.group(0))
    for m in re.finditer(r"tf\('[\w-]+', '([^']+)'(?:[^)]*ph: '([^']+)')?", wiz):
        found.append(m.group(1))
        if m.group(2) and m.group(2) != 'you@company.com':
            found.append(m.group(2))
    from api._lib.messages import CLIENT_MESSAGES  # the API's visitor-facing messages live in one place
    found += list(CLIENT_MESSAGES)
    from api._lib.care_plans import default_strings  # draft plans; edited text is shown as typed
    found += default_strings()
    from api._lib.course_choices import strings
    found += strings()
    seen = []
    for s in found:
        if s not in seen:
            seen.append(s)
    return seen


def _lang_url(u, code):
    return u if code == 'en' else '/%s%s' % (code, u)


def _strip_lang(u):
    return re.sub(r'^/(fr|sw|rw)(?=/)', '', u)


def run_i18n(pages, today, lm):
    """pages: list of (url, html) already written to disk. `lm` is the lastmod table (url -> {hash, date}) with the
    English pages stamped; translated pages are stamped here and the table is written once. Returns every generated URL."""
    urls = [u for u, _ in pages]

    def read(u):
        return read_text(os.path.join(ROOT, u.strip('/'), 'index.html'))

    english = {u: read(u) for u in urls}

    # catalog of every translatable English string (pages + JS + extras)
    found = list(EXTRA)
    for u in urls:
        collect(english[u], found)
    not_found_html = read_text(os.path.join(ROOT, '404.html'))
    collect(not_found_html, found)
    js_strings = _js_strings()
    found += js_strings
    os.makedirs(I18N_DIR, exist_ok=True)
    catalog = sorted(set(found), key=lambda s: (s.casefold(), s))
    write_text(os.path.join(I18N_DIR, 'catalog.json'), json.dumps(catalog, ensure_ascii=False, indent=1) + '\n')

    # lastmod tracking for every language page: a date only moves when that page's HTML actually changes
    lm_file = os.path.join(ROOT, 'scripts', 'lastmod.json')

    def stamp(u, html):
        h = hashlib.sha256(html.encode('utf-8')).hexdigest()[:16]
        lm[u] = lm[u] if (u in lm and lm[u]['hash'] == h) else {'hash': h, 'date': today}

    all_urls = []
    report = []
    for L in LANGS:
        code = L['code']
        dic = {} if code == 'en' else json.loads(read_text(os.path.join(I18N_DIR, code + '.json')))
        missing = set()
        for u in urls:
            html = english[u] if code == 'en' else translate_page(english[u], code, dic, missing, u)
            html = decorate(html, code, u, dic)
            out_url = _lang_url(u, code)
            os.makedirs(os.path.join(ROOT, out_url.strip('/')) if out_url != '/' else ROOT, exist_ok=True)
            write_text(os.path.join(ROOT, out_url.strip('/'), 'index.html') if out_url != '/' else os.path.join(ROOT, 'index.html'), html)
            if code != 'en':
                stamp(out_url, html)
            all_urls.append(out_url)
        if code != 'en':
            # translated 404, swapped in by site.js when a /fr/, /sw/ or /rw/ address does not exist
            write_text(os.path.join(ROOT, code, '404.html'), translate_page(not_found_html, code, dic, missing, '/404.html'))
            js = {}
            for s in js_strings:
                if dic.get(s):
                    js[s] = dic[s]
                else:
                    missing.add(s)
            for s in EXTRA:
                if not dic.get(s):
                    missing.add(s)
            os.makedirs(os.path.join(ROOT, 'assets', 'i18n'), exist_ok=True)
            write_text(os.path.join(ROOT, 'assets', 'i18n', code + '.js'), 'window.ZC_I18N=%s;\n' % dumps(js))
            report.append('%s: %d/%d strings translated%s' % (code, len(catalog) - len(missing), len(catalog), (' (%d missing, shown in English)' % len(missing)) if missing else ''))
            write_text(os.path.join(I18N_DIR, code + '.missing.json'), json.dumps(sorted(missing), ensure_ascii=False, indent=1) + '\n')
    lm = {u: lm[u] for u in all_urls}  # drop entries for pages that no longer exist
    write_text(lm_file, json.dumps(lm, ensure_ascii=False, indent=2) + '\n')

    # sitemap with every language and its alternates
    def prio(u):
        b = _strip_lang(u)
        return '1.0' if b == '/' else ('0.8' if len([x for x in b.split('/') if x]) == 1 else '0.6')

    def xl(u):
        b = _strip_lang(u)
        return ''.join('<xhtml:link rel="alternate" hreflang="%s" href="%s%s"/>' % (l['code'], SITE['url'], _lang_url(b, l['code'])) for l in LANGS) + \
            '<xhtml:link rel="alternate" hreflang="x-default" href="%s%s"/>' % (SITE['url'], b)

    rows = '\n'.join('  <url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority>%s</url>' % (SITE['url'], u, lm[u]['date'], prio(u), xl(u)) for u in all_urls)
    write_text(os.path.join(ROOT, 'sitemap.xml'),
               '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n%s\n</urlset>\n' % rows)
    write_text(os.path.join(ROOT, 'scripts', 'pages.json'), dumps(all_urls))
    for r in report:
        print('  ' + r)
    return all_urls

// Multilingual output. Runs at the end of scripts/build.mjs.
//
// English pages are the source. For every other language this script writes a translated copy under
// /<lang>/ (e.g. /fr/services/), using src/i18n/<lang>.json: { "English text": "Translation" }.
// It also: writes src/i18n/catalog.json (every translatable English string, so nothing is missed),
// adds hreflang links and a language switcher to every page, rewrites internal links, canonical URLs
// and structured data for each language, generates /assets/i18n/<lang>.js for the form and wizard text,
// and rebuilds sitemap.xml and scripts/pages.json with all languages.
// Missing translations fall back to English and are listed in the build output.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { SITE } from '../src/site.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const I18N = path.join(ROOT, 'src', 'i18n');
export const LANGS = [
  { code: 'en', name: 'English', short: 'EN', locale: 'en' },
  { code: 'fr', name: 'Français', short: 'FR', locale: 'fr' },
  { code: 'sw', name: 'Kiswahili', short: 'SW', locale: 'sw' },
  { code: 'rw', name: 'Ikinyarwanda', short: 'RW', locale: 'rw' },
];
const EXTRA = [ // strings the build inserts itself
  'Language', 'Choose language',
  'This page is a translation for convenience. If anything differs, the English version applies.',
];
const KEEP = new Set(['ZEBRACODE', 'SwiftMarket', 'ZEBRACODE Academy', 'WhatsApp', 'AI', 'UI/UX', 'MoMo', 'Kigali', 'Rwanda', 'iOS', 'Android']);

// ---------- helpers
const decode = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|amp|lt|gt|quot|apos|nbsp);/gi, (m, e) => {
  const l = e.toLowerCase();
  if (l === 'amp') return '&'; if (l === 'lt') return '<'; if (l === 'gt') return '>'; if (l === 'quot') return '"'; if (l === 'apos') return "'"; if (l === 'nbsp') return ' ';
  return String.fromCodePoint(l[1] === 'x' ? parseInt(l.slice(2), 16) : parseInt(l.slice(1), 10));
});
const escText = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const escAttr = (s) => escText(s).replace(/"/g, '&quot;');
const norm = (s) => s.replace(/\s+/g, ' ').trim();
const translatable = (s) => /\p{L}{2,}/u.test(s) && !/^(https?:|mailto:|tel:|www\.)/.test(s) && !/^[\w.+-]+@[\w-]+\.[\w.]+$/.test(s) && !KEEP.has(s);
const TEXT_ATTRS = ['alt', 'title', 'aria-label', 'placeholder'];
const META_KEYS = /^(description|og:title|og:description|twitter:title|twitter:description)$/;
const SKIP_TAGS = /^(script|style|svg|code|pre)$/;

function isInternal(href) {
  return href.startsWith('/') && !href.startsWith('//') && !/^\/(assets|api|admin)\//.test(href) && !/\.[a-z0-9]{2,5}($|[?#])/i.test(href.split('?')[0].split('#')[0]);
}
const prefix = (lang, href) => (lang === 'en' || !isInternal(href) ? href : `/${lang}${href}`);
const prefixAbs = (lang, url) => {
  if (lang === 'en' || !url.startsWith(SITE.url + '/')) return url;
  const rest = url.slice(SITE.url.length);
  return isInternal(rest) ? SITE.url + prefix(lang, rest) : url;
};

// Walk HTML as alternating text and tag tokens. cb.text(str) -> str, cb.tag(str) -> str, cb.json(str) -> str
function walk(html, cb) {
  const parts = html.split(/(<!--[\s\S]*?-->|<[^>]+>)/);
  const out = []; let skip = null, ld = false;
  for (let i = 0; i < parts.length; i++) {
    const p = parts[i];
    if (i % 2 === 1) {
      const m = p.match(/^<\/?([a-zA-Z][\w-]*)/); const name = m ? m[1].toLowerCase() : '';
      if (skip) { if (p.startsWith('</') && name === skip) skip = null; out.push(p); continue; }
      if (!p.startsWith('</') && SKIP_TAGS.test(name) && !p.endsWith('/>')) { skip = name; ld = name === 'script' && /application\/ld\+json/.test(p); }
      out.push(cb.tag ? cb.tag(p, name) : p); continue;
    }
    if (skip) { out.push(ld && skip === 'script' && cb.json ? cb.json(p) : p); continue; }
    out.push(cb.text ? cb.text(p) : p);
  }
  return out.join('');
}

// Ready-made WhatsApp messages live in the link itself (wa.me/...?text=...), so they are translated too.
const waText = (href) => { const m = decode(href).match(/^https:\/\/wa\.me\/[^?]*\?text=(.*)$/); if (!m) return null; try { return norm(decodeURIComponent(m[1])); } catch { return null; } };
const waSwap = (href, fn) => { const t = waText(href); if (t === null) return href; const base = decode(href).split('?')[0]; return escAttr(`${base}?text=${encodeURIComponent(fn(t))}`); };
function attrsOf(tag) { const a = {}; tag.replace(/\s([\w:-]+)="([^"]*)"/g, (m, k, v) => { a[k] = v; return m; }); return a; }

function collect(html, set) {
  walk(html, {
    text(t) { const n = norm(decode(t)); if (translatable(n)) set.add(n); return t; },
    tag(t, name) {
      const a = attrsOf(t);
      for (const k of TEXT_ATTRS) if (a[k]) { const n = norm(decode(a[k])); if (translatable(n)) set.add(n); }
      if (a.href) { const w = waText(a.href); if (w && translatable(w)) set.add(w); }
      if (name === 'meta' && (META_KEYS.test(a.name || '') || META_KEYS.test(a.property || '')) && a.content) { const n = norm(decode(a.content)); if (translatable(n)) set.add(n); }
      return t;
    },
    json(j) { try { jsonStrings(JSON.parse(j), (s) => { const n = norm(s); if (translatable(n)) set.add(n); return s; }); } catch {} return j; },
  });
}
const SKIP_JSON_KEYS = new Set(['@context', '@type', '@id', 'url', 'item', 'email', 'telephone', 'image', 'mainEntityOfPage', 'hasMap', 'datePublished', 'dateModified', 'inLanguage', 'addressCountry', 'priceCurrency', 'price']);
function jsonStrings(v, fn, key) {
  if (typeof v === 'string') return SKIP_JSON_KEYS.has(key) ? v : fn(v);
  if (Array.isArray(v)) return v.map((x) => jsonStrings(x, fn, key));
  if (v && typeof v === 'object') { const o = {}; for (const k of Object.keys(v)) o[k] = jsonStrings(v[k], fn, k); return o; }
  return v;
}

// ---------- translate one page
function translatePage(html, lang, dict, missing, urlPath) {
  const tr = (s) => { const n = norm(s); if (!translatable(n)) return s; const t = dict[n]; if (t) return t; missing.add(n); return s; };
  let out = walk(html, {
    text(t) {
      const dec = decode(t); const n = norm(dec); if (!translatable(n)) return t;
      const lead = dec.match(/^\s*/)[0], trail = dec.match(/\s*$/)[0];
      return lead + escText(tr(n)) + trail;
    },
    tag(t, name) {
      let tag = t;
      tag = tag.replace(/\s(href)="([^"]*)"/g, (m, k, v) => ` ${k}="${waText(v) !== null ? waSwap(v, tr) : prefix(lang, v)}"`);
      for (const k of TEXT_ATTRS) tag = tag.replace(new RegExp(`\\s${k}="([^"]*)"`), (m, v) => ` ${k}="${escAttr(tr(decode(v)))}"`);
      if (name === 'meta') {
        const a = attrsOf(tag);
        if ((META_KEYS.test(a.name || '') || META_KEYS.test(a.property || '')) && a.content) tag = tag.replace(/\scontent="([^"]*)"/, (m, v) => ` content="${escAttr(tr(decode(v)))}"`);
        if ((a.property === 'og:image' || a.name === 'twitter:image') && urlPath !== '/404.html') {
          const slug = `${lang}${urlPath}`.replace(/^\/|\/$/g, '').replace(/\//g, '-');
          if (fs.existsSync(path.join(ROOT, 'assets', 'og', `${slug}.jpg`))) tag = tag.replace(/\scontent="([^"]*)"/, ` content="${SITE.url}/assets/og/${slug}.jpg"`);
        }
        if (a.property === 'og:url') tag = tag.replace(/\scontent="([^"]*)"/, (m, v) => ` content="${prefixAbs(lang, v)}"`);
      }
      if (name === 'link' && /rel="canonical"/.test(tag)) tag = tag.replace(/href="([^"]*)"/, (m, v) => `href="${prefixAbs(lang, v.replace(/^\/[a-z]{2}(?=\/)/, ''))}"`);
      if (name === 'html') tag = tag.replace(/lang="[^"]*"/, `lang="${lang}"`);
      return tag;
    },
    json(j) {
      try {
        const data = JSON.parse(j);
        const t2 = jsonStrings(data, (s) => (s.startsWith(SITE.url) ? prefixAbs(lang, s) : tr(s)));
        const fixUrls = (v, key) => {
          if (typeof v === 'string') return (key === 'url' || key === 'item' || key === 'mainEntityOfPage') ? prefixAbs(lang, v) : v;
          if (Array.isArray(v)) return v.map((x) => fixUrls(x, key));
          if (v && typeof v === 'object') { const o = {}; for (const k of Object.keys(v)) o[k] = fixUrls(v[k], k); return o; }
          return v;
        };
        const done = fixUrls(t2);
        if (done && typeof done === 'object' && !Array.isArray(done) && ['BlogPosting', 'Blog', 'Course', 'Service', 'WebSite', 'FAQPage'].includes(done['@type'])) done.inLanguage = lang;
        return JSON.stringify(done).replace(/</g, '\\u003c');
      } catch { return j; }
    },
  });
  if (lang !== 'en') {
    out = out.replace('<script src="/assets/site.js" defer></script>', `<script src="/assets/i18n/${lang}.js" defer></script><script src="/assets/site.js" defer></script>`);
    if (/^\/(privacy|terms)\/$/.test(urlPath)) {
      const note = tr(EXTRA[2]);
      out = out.replace(/(<p class="small draft">[\s\S]*?<\/p>)/, `$1<p class="small draft">${escText(note)}</p>`);
    }
  }
  return out;
}

function decorate(html, lang, urlPath, dict) {
  const t = (s) => (lang === 'en' ? s : dict[s] || s);
  const alts = LANGS.map((l) => `<link rel="alternate" hreflang="${l.code}" href="${SITE.url}${l.code === 'en' ? urlPath : `/${l.code}${urlPath}`}">`).join('') +
    `<link rel="alternate" hreflang="x-default" href="${SITE.url}${urlPath}">`;
  html = html.replace('</head>', `${alts}\n</head>`);
  const cur = LANGS.find((l) => l.code === lang);
  const links = LANGS.map((l) => `<a href="${l.code === 'en' ? urlPath : `/${l.code}${urlPath}`}" hreflang="${l.code}" lang="${l.code}"${l.code === lang ? ' aria-current="true"' : ''}>${l.name}</a>`).join('');
  const sw = `<details class="lang-switch"><summary aria-label="${escAttr(t('Choose language'))}"><span>${cur.short}</span><svg class="ic chev" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="m6 9 6 6 6-6"/></svg></summary><div class="lang-menu" role="group" aria-label="${escAttr(t('Language'))}">${links}</div></details>`;
  html = html.replace('<div class="nav-right">', `<div class="nav-right">${sw}`);
  const mm = `<div class="mm-langs" role="group" aria-label="${escAttr(t('Language'))}">${links}</div>`;
  html = html.replace('<div class="mm-foot">', `${mm}<div class="mm-foot">`);
  return html;
}

// ---------- main
export function runI18n({ pages, today, withSymbol }) {
  const urls = pages.map(([u]) => u);
  const read = (u) => fs.readFileSync(path.join(ROOT, u, 'index.html'), 'utf8');
  const english = Object.fromEntries(urls.map((u) => [u, read(u)]));

  // catalog of every translatable English string (pages + JS + extras)
  const set = new Set(EXTRA);
  for (const u of urls) collect(english[u], set);
  const notFoundHtml = fs.readFileSync(path.join(ROOT, '404.html'), 'utf8');
  collect(notFoundHtml, set);
  const jsStrings = new Set();
  for (const f of ['site.js', 'wizard.js']) {
    const src = fs.readFileSync(path.join(ROOT, 'assets', f), 'utf8');
    for (const m of src.matchAll(/\bT\(\s*'((?:[^'\\]|\\.)*)'/g)) jsStrings.add(m[1].replace(/\\'/g, "'"));
    for (const m of src.matchAll(/\bT\(\w+ === '[^']*' \? '((?:[^'\\]|\\.)*)' : '((?:[^'\\]|\\.)*)'/g)) { jsStrings.add(m[1]); jsStrings.add(m[2]); }
    for (const m of src.matchAll(/\bT\(step === 4 \? '([^']*)' : \(step === 5 \? '([^']*)' : '([^']*)'\)\)/g)) { jsStrings.add(m[1]); jsStrings.add(m[2]); jsStrings.add(m[3]); }
    for (const m of src.matchAll(/\bT\(step === 5 \? '([^']*)' : '([^']*)'\)/g)) { jsStrings.add(m[1]); jsStrings.add(m[2]); }
  }
  // option labels and API messages shown through T(variable)
  const wiz = fs.readFileSync(path.join(ROOT, 'assets', 'wizard.js'), 'utf8');
  for (const m of wiz.matchAll(/var (?:typeOptions|complexityOptions|timelineOptions) = (\[.*?\]);/g)) for (const x of m[1].matchAll(/'([^']+)'/g)) jsStrings.add(x[1]);
  for (const m of wiz.matchAll(/\[\['Project type'[^\n]*/g)) for (const x of m[0].matchAll(/\['([^']+)'/g)) jsStrings.add(x[1]);
  for (const m of wiz.matchAll(/tf\('[\w-]+', '([^']+)'(?:[^)]*ph: '([^']+)')?/g)) { jsStrings.add(m[1]); if (m[2] && m[2] !== 'you@company.com') jsStrings.add(m[2]); }
  const api = fs.readFileSync(path.join(ROOT, 'api', 'inquiries.js'), 'utf8');
  for (const m of api.matchAll(/errors\.\w+ = '([^']+)'/g)) jsStrings.add(m[1]);
  for (const m of api.matchAll(/error: '([^']+)'/g)) jsStrings.add(m[1]);
  for (const s of jsStrings) set.add(s);
  fs.mkdirSync(I18N, { recursive: true });
  const catalog = [...set].sort((a, b) => a.localeCompare(b));
  fs.writeFileSync(path.join(I18N, 'catalog.json'), JSON.stringify(catalog, null, 1) + '\n');

  // lastmod tracking for every language page
  const LM_FILE = path.join(ROOT, 'scripts/lastmod.json');
  const lm = JSON.parse(fs.readFileSync(LM_FILE, 'utf8'));
  const stamp = (u, html) => { const hash = crypto.createHash('sha256').update(html).digest('hex').slice(0, 16); lm[u] = lm[u] && lm[u].hash === hash ? lm[u] : { hash, date: today }; };

  const allUrls = [];
  const report = [];
  for (const L of LANGS) {
    const dict = L.code === 'en' ? {} : JSON.parse(fs.readFileSync(path.join(I18N, `${L.code}.json`), 'utf8'));
    const missing = new Set();
    for (const u of urls) {
      let html = L.code === 'en' ? english[u] : translatePage(english[u], L.code, dict, missing, u);
      html = decorate(html, L.code, u, dict);
      const outUrl = L.code === 'en' ? u : `/${L.code}${u}`;
      fs.mkdirSync(path.join(ROOT, outUrl), { recursive: true });
      fs.writeFileSync(path.join(ROOT, outUrl, 'index.html'), html);
      if (L.code !== 'en') stamp(outUrl, html);
      allUrls.push(outUrl);
    }
    if (L.code !== 'en') {
      // translated 404, swapped in by site.js when a /fr/, /sw/ or /rw/ address does not exist
      fs.writeFileSync(path.join(ROOT, L.code, '404.html'), translatePage(notFoundHtml, L.code, dict, missing, '/404.html'));
      const js = {}; for (const s of jsStrings) { if (dict[s]) js[s] = dict[s]; else missing.add(s); }
      for (const s of EXTRA) if (!dict[s]) missing.add(s);
      fs.mkdirSync(path.join(ROOT, 'assets', 'i18n'), { recursive: true });
      fs.writeFileSync(path.join(ROOT, 'assets', 'i18n', `${L.code}.js`), `window.ZC_I18N=${JSON.stringify(js)};\n`);
      report.push(`${L.code}: ${catalog.length - missing.size}/${catalog.length} strings translated` + (missing.size ? ` (${missing.size} missing, shown in English)` : ''));
      fs.writeFileSync(path.join(I18N, `${L.code}.missing.json`), JSON.stringify([...missing].sort(), null, 1) + '\n');
    }
  }
  fs.writeFileSync(LM_FILE, JSON.stringify(lm, null, 2) + '\n');

  // sitemap with every language and its alternates
  const prio = (u) => { const base = u.replace(/^\/(fr|sw|rw)(?=\/)/, ''); return base === '/' ? '1.0' : base.split('/').filter(Boolean).length === 1 ? '0.8' : '0.6'; };
  const base = (u) => u.replace(/^\/(fr|sw|rw)(?=\/)/, '');
  const xl = (u) => LANGS.map((l) => `<xhtml:link rel="alternate" hreflang="${l.code}" href="${SITE.url}${l.code === 'en' ? base(u) : `/${l.code}${base(u)}`}"/>`).join('');
  fs.writeFileSync(path.join(ROOT, 'sitemap.xml'),
    `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n${allUrls.map((u) => `  <url><loc>${SITE.url}${u}</loc><lastmod>${lm[u].date}</lastmod><priority>${prio(u)}</priority>${xl(u)}</url>`).join('\n')}\n</urlset>\n`);
  fs.writeFileSync(path.join(ROOT, 'scripts/pages.json'), JSON.stringify(allUrls));
  for (const r of report) console.log('  ' + r);
  return allUrls;
}

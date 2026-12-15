// Audits the generated site: node scripts/check-links.mjs
// Verifies every internal link, fragment, image and script resolves; flags dead/empty links and unsafe external links.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const pages = JSON.parse(fs.readFileSync(path.join(ROOT, 'scripts/pages.json'), 'utf8'));
const fileFor = (u) => path.join(ROOT, u.endsWith('/') ? u + 'index.html' : u);
const html = {}; for (const u of pages) html[u] = fs.readFileSync(fileFor(u), 'utf8');
html['/404.html'] = fs.readFileSync(path.join(ROOT, '404.html'), 'utf8');
const ids = (s) => new Set([...s.matchAll(/\bid="([^"]+)"/g)].map((m) => m[1]));
const problems = []; let checked = 0, external = 0, mail = 0, wa = 0;

for (const [page, src] of Object.entries(html)) {
  // anchors
  for (const m of src.matchAll(/<a\b([^>]*)>/g)) {
    const attrs = m[1]; const href = (attrs.match(/\bhref="([^"]*)"/) || [])[1];
    checked++;
    if (href === undefined || href === '' || href === '#') { problems.push(`${page}: anchor with empty href → ${attrs.slice(0, 80)}`); continue; }
    if (href.startsWith('mailto:')) { mail++; if (!/^mailto:[^@\s]+@[^@\s]+\.[^@\s]+/.test(href)) problems.push(`${page}: bad mailto ${href}`); continue; }
    if (href.startsWith('tel:')) { if (!/^tel:\+\d{8,15}$/.test(href)) problems.push(`${page}: bad tel ${href}`); continue; }
    if (/^https?:\/\//.test(href)) {
      external++;
      if (href.startsWith('https://wa.me/')) { wa++; if (!href.startsWith('https://wa.me/250782439775')) problems.push(`${page}: wrong WhatsApp number ${href}`); if (!/text=/.test(href)) problems.push(`${page}: WhatsApp link without prefilled text`); }
      if (!/target="_blank"/.test(attrs) || !/rel="noopener/.test(attrs)) problems.push(`${page}: external link missing target/rel → ${href}`);
      continue;
    }
    const [p0, frag] = href.split('#'); const [pp] = p0.split('?');
    const target = pp === '' ? page : pp;
    if (!target.startsWith('/')) { problems.push(`${page}: relative link ${href}`); continue; }
    const key = target.endsWith('/') || target.endsWith('.html') ? target : target + '/';
    if (!html[key] && !fs.existsSync(fileFor(target))) { problems.push(`${page}: broken internal link ${href}`); continue; }
    if (frag && html[key] && !ids(html[key]).has(frag)) problems.push(`${page}: missing anchor #${frag} on ${key}`);
  }
  // images / scripts / css
  for (const m of src.matchAll(/\b(?:src|href)="(\/assets\/[^"?#]+)"/g)) { checked++; if (!fs.existsSync(path.join(ROOT, m[1]))) problems.push(`${page}: missing asset ${m[1]}`); }
  for (const m of src.matchAll(/<img\b([^>]*)>/g)) { if (!/\balt="[^"]+"/.test(m[1])) problems.push(`${page}: image without alt`); if (!/\bwidth=/.test(m[1])) problems.push(`${page}: image without width/height`); }
  // structure
  const h1 = (src.match(/<h1\b/g) || []).length; if (h1 !== 1) problems.push(`${page}: ${h1} <h1> elements`);
  if (!/<title>[^<]{10,}/.test(src)) problems.push(`${page}: weak/missing <title>`);
  const tl = [...((src.match(/<title>([^<]*)/) || [])[1] || '').replace(/&(#\d+|#x[0-9a-f]+|\w+);/gi, '&')].length; if (tl > 70) problems.push(`${page}: <title> is ${tl} characters (max 70)`);
  const d = (src.match(/<meta name="description" content="([^"]*)"/) || [])[1]; const maxD = /^\/(fr|sw|rw)\//.test(page) ? 220 : 175; // translations run longer than English
  if (!d || d.length < 50 || d.length > maxD) problems.push(`${page}: meta description length ${d ? d.length : 0}`);
  if (!/rel="canonical"/.test(src)) problems.push(`${page}: no canonical`);
  for (const m of src.matchAll(/<button\b([^>]*)>/g)) { if (!/\btype=/.test(m[1])) problems.push(`${page}: <button> without type → ${m[1].slice(0, 60)}`); }
}

// primary domain: every absolute self-reference must use zebracode.app (never the old *.vercel.app address)
const PRIMARY = 'https://zebracode.app';
for (const [p, s] of Object.entries(html)) {
  if (/zebracode\.vercel\.app/.test(s)) problems.push(`${p}: mentions zebracode.vercel.app (use ${PRIMARY})`);
  const canon = (s.match(/rel="canonical" href="([^"]*)"/) || [])[1];
  if (canon && !canon.startsWith(PRIMARY + '/')) problems.push(`${p}: canonical not on ${PRIMARY} → ${canon}`);
  const og = (s.match(/property="og:url" content="([^"]*)"/) || [])[1];
  if (og && !og.startsWith(PRIMARY + '/')) problems.push(`${p}: og:url not on ${PRIMARY} → ${og}`);
}
for (const [p, s] of Object.entries(html)) {
  const ogi = (s.match(/property="og:image" content="([^"]*)"/) || [])[1];
  if (ogi && !fs.existsSync(path.join(ROOT, ogi.replace(PRIMARY, '')))) problems.push(`${p}: og:image file missing → ${ogi}`);
}
const robots = fs.readFileSync(path.join(ROOT, 'robots.txt'), 'utf8');
if (!robots.includes(`Sitemap: ${PRIMARY}/sitemap.xml`)) problems.push(`robots.txt: Sitemap line must be "Sitemap: ${PRIMARY}/sitemap.xml"`);
if (!/Disallow: \/admin\//.test(robots) || !/Disallow: \/api\//.test(robots)) problems.push('robots.txt: must block /admin/ and /api/');
const sitemap = fs.readFileSync(path.join(ROOT, 'sitemap.xml'), 'utf8');
const locs = [...sitemap.matchAll(/<loc>([^<]*)<\/loc>/g)].map((m) => m[1]);
if (locs.length !== pages.length) problems.push(`sitemap.xml: ${locs.length} URLs but ${pages.length} pages`);
for (const l of locs) if (!l.startsWith(PRIMARY + '/')) problems.push(`sitemap.xml: URL not on ${PRIMARY} → ${l}`);

// unique titles/descriptions
const seen = {}; for (const [p, s] of Object.entries(html)) { const t = (s.match(/<title>([^<]*)/) || [])[1]; (seen[t] ||= []).push(p); }
for (const [t, ps] of Object.entries(seen)) if (ps.length > 1) problems.push(`duplicate <title> "${t}" on ${ps.join(', ')}`);

console.log(`pages: ${Object.keys(html).length} | links checked: ${checked} | external: ${external} (WhatsApp ${wa}) | mailto: ${mail}`);
if (problems.length) { console.log(`\n${problems.length} PROBLEM(S):`); problems.forEach((p) => console.log(' - ' + p)); process.exit(1); }
console.log('No broken links, dead anchors, missing assets, empty hrefs or structural problems found.');

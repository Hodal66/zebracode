// Static site generator: node scripts/build.mjs
// Reads src/ (data + templates) and writes plain HTML pages into the repo root, which Vercel serves as-is.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SITE } from '../src/site.mjs';
import { SERVICES } from '../src/data/services.mjs';
import { PROJECTS } from '../src/data/projects.mjs';
import { COURSES } from '../src/data/courses.mjs';
import * as P from '../src/pages.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const symbol = fs.readFileSync(path.join(ROOT, 'src/logo-symbol.html'), 'utf8');

const pages = [
  ['/', P.home()], ['/services/', P.servicesIndex()],
  ...SERVICES.map((s) => [`/services/${s.slug}/`, P.servicePage(s)]),
  ['/work/', P.workIndex()], ...PROJECTS.map((p) => [`/work/${p.slug}/`, P.projectPage(p)]),
  ['/academy/', P.academyHome()], ['/academy/courses/', P.coursesIndex()], ...COURSES.map((c) => [`/academy/courses/${c.slug}/`, P.coursePage(c)]),
  ['/swiftmarket/', P.swiftmarketPage()], ['/pricing/', P.pricingPage()], ['/about/', P.aboutPage()],
  ['/contact/', P.contactPage()], ['/start-a-project/', P.startPage()], ['/privacy/', P.privacyPage()], ['/terms/', P.termsPage()],
];

const withSymbol = (html) => html.replace('__LOGO_SYMBOL__', symbol);
for (const [url, html] of pages) {
  const dir = path.join(ROOT, url);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'index.html'), withSymbol(html));
}
fs.writeFileSync(path.join(ROOT, '404.html'), withSymbol(P.notFound()));

const today = new Date().toISOString().slice(0, 10);
const prio = (u) => (u === '/' ? '1.0' : u.split('/').filter(Boolean).length === 1 ? '0.8' : '0.6');
fs.writeFileSync(path.join(ROOT, 'sitemap.xml'),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${pages.map(([u]) => `  <url><loc>${SITE.url}${u}</loc><lastmod>${today}</lastmod><priority>${prio(u)}</priority></url>`).join('\n')}\n</urlset>\n`);
fs.writeFileSync(path.join(ROOT, 'robots.txt'), `User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /api/\n\nSitemap: ${SITE.url}/sitemap.xml\n`);
fs.writeFileSync(path.join(ROOT, 'scripts/pages.json'), JSON.stringify(pages.map(([u]) => u)));
console.log(`built ${pages.length} pages + 404 + sitemap + robots`);

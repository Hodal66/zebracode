import crypto from 'node:crypto';
// Static site generator: node scripts/build.mjs
// Reads src/ (data + templates) and writes plain HTML pages into the repo root, which Vercel serves as-is.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SITE, LAUNCHED } from '../src/site.mjs';
import { SERVICES } from '../src/data/services.mjs';
import { PROJECTS } from '../src/data/projects.mjs';
import { COURSES } from '../src/data/courses.mjs';
import { POSTS } from '../src/data/posts.mjs';
import * as P from '../src/pages.mjs';
import { LOCAL } from '../src/data/local.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const symbol = fs.readFileSync(path.join(ROOT, 'src/logo-symbol.html'), 'utf8');

const pages = [
  ['/', P.home()], ['/services/', P.servicesIndex()],
  ...SERVICES.map((s) => [`/services/${s.slug}/`, P.servicePage(s)]),
  ['/work/', P.workIndex()], ...PROJECTS.map((p) => [`/work/${p.slug}/`, P.projectPage(p)]),
  ['/academy/', P.academyHome()], ['/academy/courses/', P.coursesIndex()], ...COURSES.map((c) => [`/academy/courses/${c.slug}/`, P.coursePage(c)]),
  ['/insights/', P.insightsIndex()], ...POSTS.map((p) => [`/insights/${p.slug}/`, P.postPage(p)]),
  ...LOCAL.map((l) => [`/${l.slug}/`, P.localPage(l)]),
  ...(LAUNCHED.swiftmarket ? [['/swiftmarket/', P.swiftmarketPage()]] : []), ['/pricing/', P.pricingPage()], ['/about/', P.aboutPage()],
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
// lastmod: only moves when a page's HTML actually changes (content hash kept in scripts/lastmod.json).
const LM_FILE = path.join(ROOT, 'scripts/lastmod.json');
const prevLm = fs.existsSync(LM_FILE) ? JSON.parse(fs.readFileSync(LM_FILE, 'utf8')) : {};
const lastmod = {};
for (const [u, html] of pages) {
  const hash = crypto.createHash('sha256').update(withSymbol(html)).digest('hex').slice(0, 16);
  lastmod[u] = prevLm[u] && prevLm[u].hash === hash ? prevLm[u] : { hash, date: today };
}
fs.writeFileSync(LM_FILE, JSON.stringify(lastmod, null, 2) + '\n');
const prio = (u) => (u === '/' ? '1.0' : u.split('/').filter(Boolean).length === 1 ? '0.8' : '0.6');
fs.writeFileSync(path.join(ROOT, 'sitemap.xml'),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${pages.map(([u]) => `  <url><loc>${SITE.url}${u}</loc><lastmod>${lastmod[u].date}</lastmod><priority>${prio(u)}</priority></url>`).join('\n')}\n</urlset>\n`);
fs.writeFileSync(path.join(ROOT, 'robots.txt'), `User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /api/\n\nSitemap: ${SITE.url}/sitemap.xml\n`);
// llms.txt: a plain-language summary for AI assistants and answer engines (https://llmstxt.org), built from the same data as the pages.
const team = SITE.team.map((t) => `${t.name} (${t.role})`).join(', ');
fs.writeFileSync(path.join(ROOT, 'llms.txt'), `# ${SITE.name}

> ${SITE.name} is a technology and digital solutions company based in ${SITE.address}. It designs and builds websites, mobile and web applications and software${LAUNCHED.swiftmarket ? ', runs ZEBRACODE Academy technology courses, and offers SwiftMarket, a hosted online store platform' : ' and runs ZEBRACODE Academy technology courses'}. It works with clients in Rwanda and worldwide.

- Website: ${SITE.url}/
- Languages: English (${SITE.url}/), French (${SITE.url}/fr/), Kiswahili (${SITE.url}/sw/), Kinyarwanda (${SITE.url}/rw/)
- Email: ${SITE.email}
- Phone and WhatsApp: ${SITE.phone}
- Address: ${SITE.address}
- Team: ${team}
- Typical reply time: ${SITE.reply}

## Services

${SERVICES.map((s) => `- [${s.name}](${SITE.url}/services/${s.slug}/): ${s.short}`).join('\n')}

## Work

${PROJECTS.map((p) => `- [${p.name}](${SITE.url}/work/${p.slug}/): ${p.short}${p.kind === 'concept' ? ' (concept design, not client work)' : ''}`).join('\n')}

## ZEBRACODE Academy

${COURSES.map((c) => `- [${c.name}](${SITE.url}/academy/courses/${c.slug}/): ${c.short}`).join('\n')}

## Insights

${POSTS.map((p) => `- [${p.title}](${SITE.url}/insights/${p.slug}/): ${p.desc}`).join('\n')}

## Guides for Rwanda

${LOCAL.map((l) => `- [${l.title}](${SITE.url}/${l.slug}/): ${l.desc}`).join('\n')}

## Company

- [About](${SITE.url}/about/): Who ZEBRACODE is, mission and team
- [Pricing](${SITE.url}/pricing/): ${LAUNCHED.swiftmarket ? 'SwiftMarket plans' : 'How quotes work'}
- [Contact](${SITE.url}/contact/): Ways to reach the team
- [Start a project](${SITE.url}/start-a-project/): Request a quote
`);
fs.writeFileSync(path.join(ROOT, 'scripts/pages.json'), JSON.stringify(pages.map(([u]) => u)));
const { runI18n } = await import('./i18n.mjs');
const allUrls = runI18n({ pages, today });
console.log(`built ${pages.length} pages x 4 languages (${allUrls.length}) + 404 + sitemap + robots + llms.txt`);

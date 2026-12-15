import { LOCAL } from './data/local.mjs';
import fs from 'node:fs';
import { SITE, wa, waService } from './site.mjs';
import { SERVICES } from './data/services.mjs';
import { COURSES } from './data/courses.mjs';
import { icon, waIcon } from './ui.mjs';

export const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
export const jsonLd = (o) => `<script type="application/ld+json">${JSON.stringify(o).replace(/</g, '\\u003c')}</script>`;

const LOGO_SYMBOL = '__LOGO_SYMBOL__'; // replaced in build with the real symbol from the brand logo
export const logoSvg = (cls = 'logo-img') => `<svg class="${cls}" viewBox="0 0 865 135" role="img" aria-label="ZEBRACODE"><use href="#zbLogo"></use></svg>`;

export const NAV = [
  { href: '/', label: 'Home' },
  { href: '/services/', label: 'Services', menu: true },
  { href: '/work/', label: 'Work' },
  { href: '/academy/', label: 'Academy' },
  { href: '/swiftmarket/', label: 'SwiftMarket' },
  { href: '/pricing/', label: 'Pricing' },
  { href: '/about/', label: 'About' },
  { href: '/contact/', label: 'Contact' },
];

function header(path) {
  const active = (h) => (h === '/' ? path === '/' : path.startsWith(h));
  const links = NAV.map((n) => {
    const cur = active(n.href) ? ' aria-current="page"' : '';
    if (!n.menu) return `<a class="nav-link" href="${n.href}"${cur}>${n.label}</a>`;
    return `<div class="has-menu"><a class="nav-link" href="${n.href}"${cur} aria-haspopup="true">${n.label}${icon('chev', 'chev')}</a>
      <div class="menu" role="group" aria-label="All services"><div class="menu-grid">${SERVICES.map((s) => `<a href="/services/${s.slug}/">${icon(s.icon)}<span>${s.name}</span></a>`).join('')}</div><a class="menu-all" href="/services/">View all services ${icon('arrow')}</a></div></div>`;
  }).join('');
  const mobile = NAV.map((n) => `<a href="${n.href}">${n.label}</a>`).join('');
  return `<header id="siteHeader" class="site-header"><div class="nav-inner">
    <a href="/" class="brand" aria-label="ZEBRACODE home">${logoSvg()}</a>
    <nav class="primary" aria-label="Main">${links}</nav>
    <div class="nav-right"><a class="btn btn-solid btn-sm" href="/start-a-project/">Start a Project</a>
      <button type="button" class="hamburger" id="menuBtn" aria-label="Open menu" aria-expanded="false" aria-controls="mobileMenu">${icon('menu')}</button></div>
  </div></header>
  <div id="mobileMenu" class="mobile-menu" role="dialog" aria-modal="true" aria-label="Menu" aria-hidden="true" inert>
    <div class="mm-head"><a href="/" class="brand">${logoSvg()}</a><button type="button" id="menuClose" class="hamburger" aria-label="Close menu">${icon('x')}</button></div>
    <nav class="mm-links" aria-label="Mobile">${mobile}
      <details class="mm-services"><summary>All services ${icon('chev', 'chev')}</summary>${SERVICES.map((s) => `<a href="/services/${s.slug}/">${s.name}</a>`).join('')}</details></nav>
    <div class="mm-foot"><a class="btn btn-solid" href="/start-a-project/">Start a Project</a>
      <a class="btn btn-wa" href="${wa('Hello ZEBRACODE, I would like to know more about your services.')}" target="_blank" rel="noopener">${waIcon} WhatsApp us</a></div>
  </div>`;
}

function footer() {
  const list = (items) => items.map(([h, l, ext]) => `<a href="${h}"${ext ? ' target="_blank" rel="noopener"' : ''}>${l}</a>`).join('');
  return `<footer class="site-footer"><div class="wrap">
    <div class="foot-grid">
      <div class="foot-brand">${logoSvg()}<p>A Kigali-based technology and digital solutions company: websites, apps, software, training and more.</p>
        <ul class="foot-contact">
          <li>${icon('mail')}<a href="mailto:${SITE.email}">${SITE.email}</a></li>
          <li>${icon('call')}<a href="tel:+${SITE.waNumber}">${SITE.phone}</a></li>
          <li>${waIcon}<a href="${wa('Hello ZEBRACODE, I would like to know more about your services.')}" target="_blank" rel="noopener">WhatsApp us</a></li>
          <li>${icon('pin')}<a href="${SITE.mapsUrl}" target="_blank" rel="noopener">${SITE.address}</a></li>
        </ul>
        <p class="foot-social">${SITE.social.map(([n, u]) => `<a href="${u}" target="_blank" rel="noopener me">${n}</a>`).join('')}</p></div>
      <div><h2>Services</h2>${list(SERVICES.slice(0, 6).map((s) => [`/services/${s.slug}/`, s.name]).concat([['/services/', `All ${SERVICES.length} services →`]]))}</div>
      <div><h2>More services</h2>${list(SERVICES.slice(6).map((s) => [`/services/${s.slug}/`, s.name]))}</div>
      <div><h2>Company</h2>${list([['/about/', 'About'], ['/work/', 'Our work'], ['/insights/', 'Insights'], ['/pricing/', 'Pricing'], ['/contact/', 'Contact'], ['/start-a-project/', 'Start a project']])}
        <h2 class="sp">Learn &amp; products</h2>${list([['/academy/', 'ZEBRACODE Academy'], ['/academy/courses/', 'All courses'], ['/swiftmarket/', 'SwiftMarket']])}
        <h2 class="sp">In Rwanda</h2>${list(LOCAL.map((l) => [`/${l.slug}/`, l.title]))}</div>
    </div>
    <div class="foot-bottom"><span>© <span id="yr">${new Date().getFullYear()}</span> ZEBRACODE. All rights reserved.</span>
      <span class="legal"><a href="/privacy/">Privacy Policy</a><a href="/terms/">Terms of Service</a><button type="button" class="linklike" data-consent-reset>Cookie settings</button></span></div>
  </div></footer>
  <aside aria-label="WhatsApp"><a class="wa-float" href="${wa('Hello ZEBRACODE, I would like to know more about your services.')}" target="_blank" rel="noopener" aria-label="Chat with ZEBRACODE on WhatsApp (opens in a new tab)">${waIcon}<span>WhatsApp</span></a></aside>`;
}

/** Full HTML document. `schema` is an array of JSON-LD objects. */
const ogFor = (p) => {
  const slug = String(p || '/').replace(/^\/|\/$/g, '').replace(/\//g, '-');
  return slug && fs.existsSync(new URL(`../assets/og/${slug}.jpg`, import.meta.url)) ? `/assets/og/${slug}.jpg` : '/assets/og.png';
};

export function page({ title, desc, path, body, schema = [], ogImage = ogFor(path), noindex = false, extraJs = '' }) {
  const url = SITE.url + path;
  const fullTitle = path === '/' ? title : `${title} | ZEBRACODE`;
  return `<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${esc(fullTitle)}</title>
<meta name="description" content="${esc(desc)}">
<link rel="canonical" href="${url}">${noindex ? '\n<meta name="robots" content="noindex, nofollow">' : ''}
<meta name="theme-color" content="#0f141c">
<meta name="msvalidate.01" content="ABB4547507CB781AEF939D0A51545947">
<meta name="p:domain_verify" content="f1bb937709b64bc98868f5c9ec34e21a"/>
<meta property="og:type" content="website"><meta property="og:site_name" content="ZEBRACODE"><meta property="og:title" content="${esc(fullTitle)}"><meta property="og:description" content="${esc(desc)}"><meta property="og:url" content="${url}"><meta property="og:image" content="${SITE.url}${ogImage}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="${esc(fullTitle)}"><meta name="twitter:description" content="${esc(desc)}"><meta name="twitter:image" content="${SITE.url}${ogImage}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230f141c'/%3E%3Ctext x='32' y='44' font-family='Arial,sans-serif' font-weight='700' font-size='34' text-anchor='middle' fill='%232f6fed'%3EZ%3C/text%3E%3C/svg%3E">
<link rel="preload" href="/assets/fonts/manrope.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/assets/fonts/space-grotesk.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css">
<script>document.documentElement.classList.add('js')</script>
${schema.map(jsonLd).join('\n')}
</head><body>
<a class="skip-link" href="#main">Skip to content</a><div id="scrollBar" aria-hidden="true"></div>
${LOGO_SYMBOL}
${header(path)}
<main id="main">
${body}
</main>
${footer()}
<script src="/assets/site.js" defer></script>${extraJs}
</body></html>`;
}

// ------------------------------------------------------------------ components
export const crumbs = (items) => `<nav class="crumbs" aria-label="Breadcrumb"><ol>${items.map(([h, l], i) => (i === items.length - 1 ? `<li aria-current="page">${esc(l)}</li>` : `<li><a href="${h}">${esc(l)}</a></li>`)).join('')}</ol></nav>`;
export const crumbSchema = (items) => ({ '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: items.map(([h, l], i) => ({ '@type': 'ListItem', position: i + 1, name: l, item: SITE.url + h })) });

export const head = (tag, h2, sub = '', center = false) => `<div class="sec-head${center ? ' center' : ''}"><p class="tag">${esc(tag)}</p><h2>${h2}</h2>${sub ? `<p class="sub">${sub}</p>` : ''}</div>`;

export const serviceCard = (s) => `<a class="svc-card" href="/services/${s.slug}/" data-reveal><span class="svc-ic">${icon(s.icon)}</span><h3>${s.name}</h3><p>${s.short}</p><span class="more">Learn more ${icon('arrow')}</span></a>`;
export const courseCard = (c) => `<a class="svc-card" href="/academy/courses/${c.slug}/" data-reveal><span class="svc-ic">${icon(c.icon)}</span><h3>${c.name}</h3><p>${c.short}</p><span class="meta">${c.level}</span><span class="more">View course ${icon('arrow')}</span></a>`;

export const KIND_LABEL = { product: 'Internal product', concept: 'Concept design', client: 'Client project' };
export const projectCard = (p) => `<a class="proj-card" href="/work/${p.slug}/" data-cats="${p.cats.join(' ')}" data-reveal>
  <span class="proj-img"><img src="/assets/previews/${p.visual}.webp" alt="${esc(p.alt)}" width="1076" height="808" loading="lazy" decoding="async"><span class="badge badge-${p.kind}">${KIND_LABEL[p.kind]}</span></span>
  <span class="proj-body"><span class="cat">${esc(p.category)}</span><h3>${esc(p.name)}</h3><p>${esc(p.short)}</p><span class="more">View project ${icon('arrow')}</span></span></a>`;

export const steps = (items, startAt = 1) => `<ol class="steps steps-${items.length}">${items.map((s, i) => `<li data-reveal><span class="n">${String(i + startAt).padStart(2, '0')}</span><h3>${esc(s.t)}</h3><p>${esc(s.d)}</p></li>`).join('')}</ol>`;

export const faq = (items) => `<div class="faq">${items.map((f, i) => `<details${i === 0 ? ' open' : ''}><summary><span>${esc(f.q)}</span>${icon('plus', 'pl')}</summary><div class="ans"><p>${esc(f.a)}</p></div></details>`).join('')}</div>`;
export const faqSchema = (items) => ({ '@context': 'https://schema.org', '@type': 'FAQPage', mainEntity: items.map((f) => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })) });

export const ctaBand = ({ title, text, primary, secondary, waMsg }) => `<section class="cta-band"><div class="wrap"><div><h2>${title}</h2><p>${text}</p></div>
  <div class="cta-btns"><a class="btn btn-solid" href="${primary[0]}">${primary[1]}</a>${secondary ? `<a class="btn btn-ghost-light" href="${secondary[0]}">${secondary[1]}</a>` : ''}
  ${waMsg ? `<a class="btn btn-wa" href="${wa(waMsg)}" target="_blank" rel="noopener">${waIcon} WhatsApp</a>` : ''}</div></div></section>`;

const BUDGETS = ['Not sure yet', 'Under $500', '$500 – $1,500', '$1,500 – $5,000', '$5,000 or more'];
const TIMELINES = ['As soon as possible', 'Within 1 month', '1 – 3 months', 'Flexible'];
export const SERVICE_OPTIONS = [...SERVICES.map((s) => s.name), 'SwiftMarket', 'New project (not sure which service)', 'Something else'];
export const COURSE_OPTIONS = COURSES.map((c) => c.name);

/**
 * Reusable inquiry form. Posts to /api/inquiries (handled by site.js). `source` = contact | service | academy | product.
 * The selected option is pre-filled from `selected` or from ?service= in the URL.
 */
export function inquiryForm({ id, source, options, selected = '', selectLabel = 'Service required', msgLabel = 'Project description', msgPlaceholder = 'Tell us what you need…', optional = true, submit = 'Send request', page: pageName = '', note = '' }) {
  return `<form class="form" id="${id}" data-clarity-mask="true" data-inquiry data-source="${source}" data-page="${esc(pageName)}" novalidate>
    <div class="hp" aria-hidden="true"><label>Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
    <div class="row2">
      <div class="field"><label for="${id}-name">Full name</label><input id="${id}-name" name="name" type="text" autocomplete="name" required aria-describedby="${id}-name-e"><span class="err" id="${id}-name-e" role="alert"></span></div>
      <div class="field"><label for="${id}-email">Email address</label><input id="${id}-email" name="email" type="email" autocomplete="email" required aria-describedby="${id}-email-e"><span class="err" id="${id}-email-e" role="alert"></span></div>
    </div>
    <div class="row2">
      <div class="field"><label for="${id}-phone">Phone / WhatsApp <em>(optional)</em></label><input id="${id}-phone" name="phone" type="tel" autocomplete="tel" placeholder="+250 …"></div>
      ${source === 'academy' ? '' : `<div class="field"><label for="${id}-company">Company name <em>(optional)</em></label><input id="${id}-company" name="company" type="text" autocomplete="organization"></div>`}
    </div>
    <div class="field"><label for="${id}-service">${selectLabel}</label>
      <select id="${id}-service" name="service" data-default="${esc(selected)}"><option value="">Select…</option>${options.map((o) => `<option value="${esc(o)}"${o === selected ? ' selected' : ''}>${esc(o)}</option>`).join('')}</select></div>
    <div class="field"><label for="${id}-message">${msgLabel}</label><textarea id="${id}-message" name="message" rows="5" placeholder="${esc(msgPlaceholder)}" required aria-describedby="${id}-message-e"></textarea><span class="err" id="${id}-message-e" role="alert"></span></div>
    ${optional && source !== 'academy' ? `<div class="row2">
      <div class="field"><label for="${id}-budget">Budget range <em>(optional)</em></label><select id="${id}-budget" name="budget"><option value="">Select…</option>${BUDGETS.map((b) => `<option value="${esc(b)}">${b}</option>`).join('')}</select></div>
      <div class="field"><label for="${id}-timeline">Expected completion time <em>(optional)</em></label><select id="${id}-timeline" name="timeline"><option value="">Select…</option>${TIMELINES.map((b) => `<option value="${esc(b)}">${b}</option>`).join('')}</select></div></div>` : ''}
    <button class="btn btn-solid" type="submit">${submit}</button>
    <p class="form-note">${note || `We reply ${SITE.reply}. Your details are used only to answer your request.`} See our <a href="/privacy/">Privacy Policy</a>.</p>
    <div class="status" role="status" aria-live="polite"></div>
  </form>`;
}

export const contactAside = (waMsg) => `<aside class="contact-aside"><h3>Prefer to talk?</h3>
  <a class="c-item" href="${wa(waMsg)}" target="_blank" rel="noopener">${waIcon}<span><small>WhatsApp</small>${SITE.phone}</span></a>
  <a class="c-item" href="mailto:${SITE.email}">${icon('mail')}<span><small>Email</small>${SITE.email}</span></a>
  <a class="c-item" href="tel:+${SITE.waNumber}">${icon('call')}<span><small>Phone</small>${SITE.phone}</span></a>
  <a class="c-item" href="${SITE.mapsUrl}" target="_blank" rel="noopener">${icon('pin')}<span><small>Location</small>${SITE.address}</span></a>
  <p class="note">${icon('clock')} We usually reply ${SITE.reply}.</p></aside>`;

export const orgSchema = () => ({
  '@context': 'https://schema.org', '@type': ['Organization', 'ProfessionalService'], '@id': `${SITE.url}/#organization`,
  name: 'ZEBRACODE', legalName: 'ZEBRACODE LTD', url: SITE.url, logo: `${SITE.url}/assets/og.png`, email: SITE.email, telephone: SITE.phone, image: `${SITE.url}/assets/og.png`,
  address: { '@type': 'PostalAddress', streetAddress: 'Giporoso, KK18', addressLocality: 'Kicukiro, Kigali', addressCountry: 'RW' },
  hasMap: SITE.mapsUrl, areaServed: [{ '@type': 'Country', name: 'Rwanda' }, 'Worldwide'],
  description: 'Technology and digital solutions company in Kigali, Rwanda.',
  foundingDate: '2026', founder: { '@type': 'Person', name: 'Hodal Muheto' },
  sameAs: SITE.social.map(([, url]) => url),
});

export const websiteSchema = () => ({
  '@context': 'https://schema.org', '@type': 'WebSite', '@id': `${SITE.url}/#website`, name: 'ZEBRACODE', url: `${SITE.url}/`,
  publisher: { '@id': `${SITE.url}/#organization` }, inLanguage: 'en',
});

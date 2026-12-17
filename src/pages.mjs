import { SITE, LAUNCHED, wa, waService } from './site.mjs';
import { SERVICES, serviceBySlug } from './data/services.mjs';
import { PROJECTS, CATEGORIES, KINDS, projectBySlug } from './data/projects.mjs';
import { COURSES } from './data/courses.mjs';
import { POSTS } from './data/posts.mjs';
import { LOCAL } from './data/local.mjs';
import { icon, waIcon, visual } from './ui.mjs';
import { page, esc, crumbs, crumbSchema, head, serviceCard, courseCard, projectCard, steps, faq, faqSchema, websiteSchema, ctaBand, inquiryForm, contactAside, orgSchema, SERVICE_OPTIONS, COURSE_OPTIONS, KIND_LABEL } from './templates.mjs';

const SM = LAUNCHED.swiftmarket; // false: every SwiftMarket section, link and mention is left out
const NUM = { 12: 'Twelve', 13: 'Thirteen', 14: 'Fourteen', 15: 'Fifteen' };
const GENERAL_WA = 'Hello ZEBRACODE, I would like to know more about your services.';
const phero = ({ tag, title, lead, actions = '', vis = '', crumb = '' }) => `<section class="phero"><div class="hero-grain" aria-hidden="true"></div><div class="wrap phero-grid"><div class="phero-copy">${crumb}${tag ? `<p class="eyebrow"><span class="stripe"></span>${esc(tag)}</p>` : ''}<h1>${title}</h1><p class="lede">${lead}</p>${actions ? `<div class="hero-ctas">${actions}</div>` : ''}</div>${vis ? `<div class="phero-vis">${vis}</div>` : ''}</div></section>`;
const sec = (inner, cls = '') => `<section class="sec ${cls}"><div class="wrap">${inner}</div></section>`;
const btn = (href, label, cls = 'btn-solid', ext = false) => `<a class="btn ${cls}" href="${href}"${ext ? ' target="_blank" rel="noopener"' : ''}>${label}</a>`;
const waBtn = (msg, label = 'WhatsApp us') => `<a class="btn btn-wa" href="${wa(msg)}" target="_blank" rel="noopener">${waIcon} ${label}</a>`;
const li = (arr, ic = 'check') => `<ul class="ticks">${arr.map((x) => `<li>${icon(ic)}<span>${esc(x)}</span></li>`).join('')}</ul>`;

const GENERAL_FAQS = [
  { q: 'How much does a website or app cost?', a: 'It depends on scope, features and design complexity. Describe your project in the request form and we confirm a quote after reviewing your requirements.' },
  { q: 'How long does development take?', a: 'Simple sites can ship in one to two weeks; larger applications typically take one to two months or more, depending on features. We confirm a timeline once we know the scope.' },
  { q: 'Do you offer website maintenance?', a: 'Yes. Ongoing support and maintenance plans are available after launch.' },
  { q: 'Do you work with international clients?', a: 'Yes. We work with clients in Rwanda and internationally, remotely by default.' },
  ...(SM ? [
    { q: 'How does SwiftMarket work?', a: 'SwiftMarket is a hosted store platform: sign up, set up your store, and start managing products and orders without separate hosting.' },
    { q: 'Do you offer free trials?', a: 'SwiftMarket has a Free plan, and paid plans include a trial period before you are billed.' },
  ] : []),
];

const PROCESS6 = [
  { t: 'Discover', d: 'We listen first: your goals, your users and the problem to solve.' },
  { t: 'Plan', d: 'We agree scope, priorities and a realistic timeline.' },
  { t: 'Design', d: 'You review layouts and prototypes before anything is built.' },
  { t: 'Develop', d: 'We build in stages so you see working progress early.' },
  { t: 'Test', d: 'We test on real devices and fix what feels wrong.' },
  { t: 'Launch & support', d: 'We go live, then stay available for improvements and help.' },
];

// ============================================================ HOME
export function home() {
  const t = SITE.testimonials;
  const testimonials = t.length
    ? `<div class="quotes">${t.map((q) => `<figure class="quote" data-reveal><blockquote>“${esc(q.quote)}”</blockquote><figcaption><b>${esc(q.name)}</b>${q.role || q.company ? `<span>${esc([q.role, q.company].filter(Boolean).join(', '))}</span>` : ''}</figcaption></figure>`).join('')}</div>`
    : `<div class="quote-empty" data-reveal>${icon('heart')}<div><h3>Client stories are coming</h3><p>We only publish feedback from real clients, with their permission. As projects complete, verified testimonials will appear here. Want to be one of the first? Start a project with us.</p></div>${btn('/start-a-project/', 'Start a Project')}</div>`;
  const body = `
<section class="hero"><div class="hero-grain" aria-hidden="true"></div><div class="orb" aria-hidden="true"></div>
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="eyebrow"><span class="stripe"></span>Digital products · Design · Technology</p>
      <h1 class="display">We build digital experiences people remember.</h1>
      <p class="lede">ZEBRACODE designs and builds websites, apps and software products for businesses, and helps people grow their digital skills, adopt AI and reach opportunities abroad.</p>
      <div class="hero-ctas">${btn('/services/', `Explore Our Services ${icon('arrow')}`)}${btn('/start-a-project/', 'Start a Project', 'btn-ghost-light')}</div>
      <ul class="hero-points"><li>${icon('pin')}Kigali, Rwanda</li><li>${icon('globe')}Working with clients worldwide</li><li>${icon('chat')}Reply ${SITE.reply}</li></ul>
    </div>
    <div class="hero-visual">
      <div class="video-card"><span class="vc-badge"><i></i>ZEBRACODE · Logo animation</span>
        <iframe src="${SITE.videoSrc}" title="ZEBRACODE logo animation" width="640" height="360" allow="autoplay; fullscreen; encrypted-media; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" frameborder="0"></iframe></div>
      <div class="chip-float a"><small>Based in</small><b>Kigali, Rwanda</b></div>
      ${SM ? '<div class="chip-float b"><small>Flagship product</small><b>SwiftMarket</b></div>' : ''}
    </div>
  </div>
</section>

<section class="stats" aria-label="ZEBRACODE at a glance"><div class="wrap stats-grid">
  <div class="stat"><div class="n"><span data-count="${SERVICES.length}">${SERVICES.length}</span></div><div class="l">Services, one team</div></div>
  <div class="stat"><div class="n"><span data-count="6">6</span></div><div class="l">Academy courses</div></div>
  <div class="stat"><div class="n"><span data-count="3">3</span></div><div class="l">Founders on the team</div></div>
  <div class="stat"><div class="n"><span data-count="1">1</span><sup>day</sup></div><div class="l">Typical reply time</div></div>
</div></section>

${sec(`${head('What we do', `${NUM[SERVICES.length]} services, one team`, 'From a first website to AI training for your staff. Choose a service to see exactly what it covers and how to request it.')}
<div class="svc-grid">${SERVICES.map(serviceCard).join('')}</div>`)}

${sec(`${head('Why ZEBRACODE', 'A partner that cares how it works, not just how it looks', 'Technology is powerful. Design makes it human. We handle both so nothing gets lost between the idea and the build.')}
<div class="why-grid">${[
    ['pen', 'Creative thinking', 'We look for the idea that makes your product feel different, not the template that makes it look the same.'],
    ['code', 'Practical technology', 'We choose tools that are reliable and maintainable, so what we build keeps working.'],
    ['users', 'User-focused design', 'We design around real people and what they are trying to do.'],
    ['chat', 'Reliable communication', `Clear updates and replies ${SITE.reply}, so you always know where things stand.`],
    ['flow', 'Flexible project support', 'Start small, grow later. We scope work in stages that fit your budget and pace.'],
    ['cap', 'Training and long-term help', 'Through ZEBRACODE Academy and ongoing support, we help your team keep going after launch.'],
  ].map(([ic, t2, d]) => `<div class="why" data-reveal><span class="svc-ic">${icon(ic)}</span><h3>${t2}</h3><p>${d}</p></div>`).join('')}</div>`, 'sec-soft')}

${sec(`${head('How we work', 'Six steps from idea to launch and beyond')}${steps(PROCESS6)}`)}

${sec(`${SM ? head('Selected work', 'Products and design concepts', 'Our own product and design demonstrations. Each is labelled so you always know what you are looking at.') : head('Selected work', 'Design concepts', 'Design demonstrations for websites, apps and dashboards. Each is labelled so you always know what you are looking at.')}
<div class="proj-grid">${PROJECTS.map(projectCard).join('')}</div>
<p class="center-cta">${btn('/work/', 'See all work', 'btn-ghost')}</p>`, 'sec-soft')}

${sec(`<div class="split"><div>${head('Learn with us', 'ZEBRACODE Academy', 'Practical courses in web and mobile development, UI/UX, programming, digital marketing and AI for business.')}<div class="hero-ctas">${btn('/academy/', 'Explore the Academy')}${btn('/academy/courses/', 'See all courses', 'btn-ghost')}</div></div>
<div class="mini-list">${COURSES.map((c) => `<a href="/academy/courses/${c.slug}/">${icon(c.icon)}<span>${c.name}</span>${icon('arrow', 'go')}</a>`).join('')}</div></div>`)}

${SM ? sec(`${head('Product', 'SwiftMarket: launch your online store without starting from zero', 'Our flagship platform for store management, products, orders, payments and analytics. Start on the Free plan.', false)}
<div class="hero-ctas">${btn('/swiftmarket/', 'Explore SwiftMarket')}${btn('/pricing/#swiftmarket-plans', 'See plans', 'btn-ghost')}</div>`, 'sec-dark') : ''}

${sec(`${head('Testimonials', 'What clients say', '', true)}${testimonials}`)}

${sec(`${head('FAQ', 'Questions we often hear', '', true)}${faq(GENERAL_FAQS)}`, 'sec-soft narrow')}

${ctaBand({ title: 'Have an idea? Let’s turn it into something meaningful.', text: 'Tell us what you want to build. We’ll come back to you with honest next steps.', primary: ['/start-a-project/', 'Start a Project'], secondary: ['/contact/', 'Contact Our Team'], waMsg: GENERAL_WA })}`;
  return page({
    title: 'ZEBRACODE: Digital Products, Design & Technology, Kigali', path: '/',
    desc: 'ZEBRACODE is a Kigali-based technology company building websites, apps and software, with AI training, Academy courses, study-abroad and scholarship support.',
    body, schema: [orgSchema(), websiteSchema(), faqSchema(GENERAL_FAQS)],
  });
}

// ============================================================ SERVICES
export function servicesIndex() {
  const c = [['/', 'Home'], ['/services/', 'Services']];
  return page({
    title: 'Our Services', path: '/services/',
    desc: `All ${SERVICES.length} ZEBRACODE services: web, app and software, UI/UX, marketing, training, flights, study abroad and scholarships, visas and more.`,
    schema: [crumbSchema(c)],
    body: `${phero({ crumb: crumbs(c), tag: 'What we offer', title: 'Our services', lead: `${NUM[SERVICES.length]} services under one roof. Pick one to see what it covers, how we work and how to request it.`, actions: btn('/start-a-project/', 'Start a Project') + waBtn(GENERAL_WA, 'Ask on WhatsApp') })}
${sec(`<h2 class="sr-only">All services</h2><div class="svc-grid">${SERVICES.map(serviceCard).join('')}</div>`)}
${sec(`${head('In Rwanda', 'Popular with Rwandan businesses', 'Guides to the projects businesses in Kigali and across Rwanda ask us about most.')}<div class="svc-grid">${LOCAL.map(localCard).join('')}</div>`, 'sec-soft')}
${ctaBand({ title: 'Not sure which service you need?', text: 'Describe your goal and we will point you to the right starting point.', primary: ['/contact/', 'Talk to us'], waMsg: GENERAL_WA })}`,
  });
}

export function servicePage(s) {
  const c = [['/', 'Home'], ['/services/', 'Services'], [`/services/${s.slug}/`, s.name]];
  const related = SERVICES.filter((x) => x.slug !== s.slug);
  const idx = SERVICES.indexOf(s);
  const near = [SERVICES[(idx + 1) % SERVICES.length], SERVICES[(idx + 2) % SERVICES.length], SERVICES[(idx + 3) % SERVICES.length]];
  const examples = s.examples.map((slug) => projectBySlug[slug]).filter(Boolean);
  const reqLabel = `Request ${s.name}`;
  return page({
    title: s.name, path: `/services/${s.slug}/`,
    desc: `${s.short} ${s.lead}`.slice(0, 158).replace(/\s+\S*$/, '…'),
    schema: [crumbSchema(c), faqSchema(s.faqs), { '@context': 'https://schema.org', '@type': 'Service', name: s.name, description: s.short, provider: { '@type': 'Organization', name: 'ZEBRACODE', url: SITE.url }, areaServed: ['RW', 'Worldwide'] }],
    body: `${phero({ crumb: crumbs(c), tag: 'Service', title: s.name, lead: s.lead, actions: btn('#request', `${reqLabel} ${icon('arrow')}`) + waBtn(`Hello ZEBRACODE, I am interested in your ${s.name} service. I would like to know more about your services and pricing.`), vis: visual(s.visual) })}
${sec(`<div class="split"><div>${head('The service', `What ${s.name.toLowerCase()} means`)}${s.meaning.map((p) => `<p>${esc(p)}</p>`).join('')}</div>
<div class="callout">${icon(s.icon)}<h3>Good to know</h3>${li(s.benefits)}</div></div>`)}
${sec(`${head('The problems', 'What we help you solve')}<div class="why-grid four">${s.problems.map((p) => `<div class="why" data-reveal><h3>${esc(p.t)}</h3><p>${esc(p.d)}</p></div>`).join('')}</div>`, 'sec-soft')}
${sec(`${head('What we offer', 'What is included')}<div class="feat-grid">${s.offers.map((o) => `<div class="feat" data-reveal><span class="svc-ic">${icon('check')}</span><div><h3>${esc(o.t)}</h3><p>${esc(o.d)}</p></div></div>`).join('')}</div>`)}
${sec(`${head('How we work', `Our ${s.name.toLowerCase()} process`)}${steps(s.process)}`, 'sec-soft')}
${sec(`${head('Examples', 'Relevant work')}${examples.length ? `<div class="proj-grid">${examples.map(projectCard).join('')}</div>` : `<div class="quote-empty">${icon('spark')}<div><h3>Published examples are on the way</h3><p>We have not published a case study for this service yet. Send your requirements and we will explain how we would approach your project.</p></div>${btn('#request', 'Describe your project')}</div>`}`)}
${sec(`${head('FAQ', `${s.name}: common questions`)}${faq(s.faqs)}`, 'sec-soft narrow')}
<section class="sec sec-dark" id="request"><div class="wrap"><div class="req-grid"><div>${head('Get started', reqLabel, `Fill in the short form and we will reply ${SITE.reply}. Pricing depends on your requirements, so describe what you need and we will confirm a quote.`)}
${inquiryForm({ id: 'svcForm', source: 'service', options: SERVICE_OPTIONS, selected: s.name, page: `/services/${s.slug}/`, submit: reqLabel })}</div>${contactAside(`Hello ZEBRACODE, I am interested in your ${s.name} service. I would like to know more about your services and pricing.`)}</div></div></section>
${sec(`${head('Related', 'You may also need')}<div class="svc-grid three">${near.map(serviceCard).join('')}</div>`)}`,
  });
}

// ============================================================ WORK
export function workIndex() {
  const c = [['/', 'Home'], ['/work/', 'Work']];
  return page({
    title: 'Our Work', path: '/work/',
    desc: SM ? 'ZEBRACODE projects: our SwiftMarket product and design concepts for websites, mobile apps and dashboards. Each item is labelled so you know what it is.'
      : 'ZEBRACODE projects: design concepts for websites, mobile apps and dashboards. Each item is labelled so you know what it is.',
    schema: [crumbSchema(c)],
    body: `${phero({ crumb: crumbs(c), tag: 'Portfolio', title: 'Our work', lead: 'Our own products and design concepts. We label every item honestly, and add real client projects here as they are approved for publishing.', actions: btn('/start-a-project/', 'Start a Project') })}
${sec(`<h2 class="sr-only">All projects</h2><div class="filter" role="group" aria-label="Filter projects">${CATEGORIES.map((k, i) => `<button type="button" class="chipbtn${i === 0 ? ' on' : ''}" data-filter="${k.id}" aria-pressed="${i === 0}">${k.label}</button>`).join('')}</div>
<div class="legend">${Object.entries(KINDS).filter(([k]) => k !== 'client').map(([k, v]) => `<span><i class="badge badge-${k}">${v.label}</i> ${v.note}</span>`).join('')}</div>
<div class="proj-grid" id="projGrid">${PROJECTS.map(projectCard).join('')}</div><p class="empty-msg" id="emptyMsg" hidden>No projects in this category yet.</p>`)}
${ctaBand({ title: 'Want your project here next?', text: 'Tell us what you are building and we will help you plan it.', primary: ['/start-a-project/', 'Start a Project'], secondary: ['/contact/', 'Contact us'], waMsg: GENERAL_WA })}`,
  });
}

export function projectPage(p) {
  const c = [['/', 'Home'], ['/work/', 'Work'], [`/work/${p.slug}/`, p.name]];
  const rel = p.serviceSlugs.map((s) => serviceBySlug[s]);
  return page({
    title: `${p.name}: ${KIND_LABEL[p.kind]}`, path: `/work/${p.slug}/`, desc: p.short, ogImage: `/assets/previews/${p.visual}.png`,
    schema: [crumbSchema(c)],
    body: `${phero({ crumb: crumbs(c), tag: p.category, title: esc(p.name), lead: esc(p.short), actions: (p.link ? btn(p.link.href, `${p.link.label} ${icon('arrow')}`) : '') + btn('/start-a-project/', 'Start a similar project', 'btn-ghost-light'), vis: `<img class="proj-hero-img" src="/assets/previews/${p.visual}.webp" alt="${esc(p.alt)}" width="1076" height="808" decoding="async">` })}
${sec(`<div class="kind-note"><span class="badge badge-${p.kind}">${KIND_LABEL[p.kind]}</span> ${KINDS[p.kind].note}${p.kind === 'concept' ? ' Interface shown is an illustrative design, not a live product.' : ''}</div>
<div class="split"><div>${head('Overview', 'About this project')}<p>${esc(p.overview)}</p></div><div>${head('The problem', 'What it is solving')}<p>${esc(p.problem)}</p></div></div>
<div class="split"><div>${head('Our solution', 'How it works')}<p>${esc(p.solution)}</p></div><div class="callout"><h3>Key features</h3>${li(p.features)}</div></div>`)}
${sec(`${head('Design preview', 'Interface preview')}<figure class="shot"><img src="/assets/previews/${p.visual}.webp" alt="${esc(p.alt)}" width="1076" height="808" loading="lazy" decoding="async"><figcaption>Illustrative interface preview created by ZEBRACODE${p.kind === 'product' ? '. Real product screenshots will be added.' : '.'}</figcaption></figure>`, 'sec-soft')}
${p.tech ? sec(`${head('Technology', 'Built with')}<div class="tech">${p.tech.map((t2) => `<span>${esc(t2)}</span>`).join('')}</div><p class="small">${esc(p.techNote)}</p>`) : ''}
${p.outcomes ? sec(`${head('Outcomes', 'Results')}${li(p.outcomes)}`) : ''}
${sec(`${head('Related services', 'Services behind this work')}<div class="svc-grid three">${rel.map(serviceCard).join('')}</div>`, p.tech ? 'sec-soft' : '')}
${ctaBand({ title: 'Like what you see?', text: 'Tell us about your project and we will reply with honest next steps.', primary: ['/start-a-project/', 'Start a Project'], secondary: ['/work/', 'Back to all work'], waMsg: `Hello ZEBRACODE, I saw your ${p.name} project and I would like to discuss something similar.` })}`,
  });
}

// ============================================================ ACADEMY
const COURSE_FAQS = [
  { q: 'When do courses start and how long are they?', a: 'Schedules and durations are confirmed for each intake. Register your interest and we will send the current details.' },
  { q: 'How much do courses cost?', a: 'Fees are confirmed when you register your interest. Ask us on WhatsApp or through the form.' },
  { q: 'Do I need experience?', a: 'Each course page lists its requirements. Several courses start from the basics.' },
  { q: 'Can my company send a team?', a: 'Yes. Tell us your goals and we will discuss training for your team.' },
];
export function academyHome() {
  const c = [['/', 'Home'], ['/academy/', 'Academy']];
  return page({
    title: 'ZEBRACODE Academy: Technology Courses in Kigali', path: '/academy/',
    desc: 'Practical technology courses from ZEBRACODE Academy: web development, mobile apps, UI/UX design, programming, digital marketing and AI for business.',
    schema: [crumbSchema(c), faqSchema(COURSE_FAQS)],
    body: `${phero({ crumb: crumbs(c), tag: 'ZEBRACODE Academy', title: 'Learn technology skills by building real things', lead: 'Practical courses for people building a career in tech and for teams that want to work smarter, taught by the team that builds websites and apps.', actions: btn('#register', 'Register your interest') + btn('/academy/courses/', 'Browse courses', 'btn-ghost-light'), vis: visual('learn') })}
${sec(`${head('Why the Academy', 'Learning that leads to something you can show')}<div class="why-grid">${[
      ['code', 'Practical, not just theory', 'Lessons centre on building working projects.'],
      ['users', 'Guidance from practitioners', 'Learn from people who design and build for clients.'],
      ['spark', 'Beginner friendly paths', 'Several courses start from the basics.'],
      ['chat', 'Someone to ask', 'Questions are welcome before, during and after a course.'],
    ].map(([ic, t2, d]) => `<div class="why" data-reveal><span class="svc-ic">${icon(ic)}</span><h3>${t2}</h3><p>${d}</p></div>`).join('')}</div>`)}
${sec(`${head('Courses', 'Choose your course')}<div class="svc-grid">${COURSES.map(courseCard).join('')}</div>`, 'sec-soft')}
${sec(`${head('How it works', 'From interest to first lesson')}${steps([{ t: 'Pick a course', d: 'Read the course page and see what you will learn.' }, { t: 'Register interest', d: 'Send the short form or message us on WhatsApp.' }, { t: 'Confirm details', d: 'We reply with the schedule, format and fees.' }, { t: 'Start learning', d: 'Join the course and build as you learn.' }])}`)}
${sec(`${head('FAQ', 'Academy questions', '', true)}${faq(COURSE_FAQS)}`, 'sec-soft narrow')}
<section class="sec sec-dark" id="register"><div class="wrap"><div class="req-grid"><div>${head('Register', 'Register your interest', `Tell us which course you want and any questions. We reply ${SITE.reply}.`)}
${inquiryForm({ id: 'acForm', source: 'academy', options: COURSE_OPTIONS, selectLabel: 'Course', msgLabel: 'Your message or questions', msgPlaceholder: 'Tell us about your background and what you want to learn…', page: '/academy/', submit: 'Register interest', optional: false })}</div>${contactAside('Hello ZEBRACODE, I am interested in ZEBRACODE Academy. Please send me course details.')}</div></div></section>`,
  });
}
export function coursesIndex() {
  const c = [['/', 'Home'], ['/academy/', 'Academy'], ['/academy/courses/', 'Courses']];
  return page({
    title: 'Academy Courses', path: '/academy/courses/', desc: 'All ZEBRACODE Academy courses: Web Development, Mobile App Development, UI/UX Design, Programming, Digital Marketing and AI for Business.',
    schema: [crumbSchema(c)],
    body: `${phero({ crumb: crumbs(c), tag: 'ZEBRACODE Academy', title: 'All courses', lead: 'Six practical courses. Open one to see what you will learn, who it is for and how to register.', actions: btn('/academy/#register', 'Register your interest') })}
${sec(`<h2 class="sr-only">All courses</h2><div class="svc-grid">${COURSES.map(courseCard).join('')}</div>`)}
${ctaBand({ title: 'Not sure which course to pick?', text: 'Tell us your goal and we will suggest a starting point.', primary: ['/academy/#register', 'Ask us'], waMsg: 'Hello ZEBRACODE, I am interested in ZEBRACODE Academy. Please help me choose a course.' })}`,
  });
}
export function coursePage(k) {
  const c = [['/', 'Home'], ['/academy/', 'Academy'], ['/academy/courses/', 'Courses'], [`/academy/courses/${k.slug}/`, k.name]];
  return page({
    title: `${k.name} Course`, path: `/academy/courses/${k.slug}/`, desc: `${k.short} ${k.intro}`.slice(0, 158).replace(/\s+\S*$/, '…'),
    schema: [crumbSchema(c), { '@context': 'https://schema.org', '@type': 'Course', name: k.name, description: k.intro, provider: { '@type': 'Organization', name: 'ZEBRACODE', url: SITE.url } }],
    body: `${phero({ crumb: crumbs(c), tag: `Academy · ${k.level}`, title: esc(k.name), lead: esc(k.intro), actions: btn('#register', 'Register your interest') + waBtn(`Hello ZEBRACODE, I am interested in the ${k.name} course at ZEBRACODE Academy. Please send me details.`, 'Ask on WhatsApp'), vis: visual('learn') })}
${sec(`<div class="split"><div>${head('What you will learn', 'Course content')}${li(k.learn)}</div>
<div class="callout"><h3>Course details</h3><dl class="dl"><dt>Level</dt><dd>${esc(k.level)}</dd><dt>Duration</dt><dd>To be confirmed per intake</dd><dt>Format &amp; schedule</dt><dd>Confirmed on registration</dd><dt>Fees</dt><dd>Confirmed on registration</dd></dl></div></div>`)}
${sec(`<div class="split"><div>${head('Who it is for', 'This course suits')}${li(k.audience, 'users')}</div><div>${head('Requirements', 'What you need')}${li(k.requirements)}</div></div>`, 'sec-soft')}
<section class="sec sec-dark" id="register"><div class="wrap"><div class="req-grid"><div>${head('Register', `Register for ${k.name}`, `Send your details and we reply ${SITE.reply} with the schedule, format and fees.`)}
${inquiryForm({ id: 'acForm', source: 'academy', options: COURSE_OPTIONS, selected: k.name, selectLabel: 'Course', msgLabel: 'Your message or questions', msgPlaceholder: 'Tell us about your background and any questions…', page: `/academy/courses/${k.slug}/`, submit: 'Register interest', optional: false })}</div>${contactAside(`Hello ZEBRACODE, I am interested in the ${k.name} course at ZEBRACODE Academy. Please send me details.`)}</div></div></section>
${sec(`${head('More courses', 'Keep exploring')}<div class="svc-grid three">${COURSES.filter((x) => x.slug !== k.slug).slice(0, 3).map(courseCard).join('')}</div>`)}`,
  });
}

// ============================================================ SWIFTMARKET + PRICING
const PLANS = [
  { name: 'Free', monthly: '$0', annual: '$0', per: 'forever', items: ['Store setup', 'Up to 10 products', 'Basic order management', 'Community support'], cta: 'Start Free', ghost: true },
  { name: 'Basic', monthly: '$19', annual: '$16', per: 'per month', items: ['Unlimited products', 'Customer & order management', 'Payment integration', 'Email support'], cta: 'Start Free Trial', hi: true },
  { name: 'Pro', monthly: '$49', annual: '$42', per: 'per month', items: ['Everything in Basic', 'Analytics & reporting', 'Marketing tools', 'Priority support'], cta: 'Start Free Trial', ghost: true },
];
const plansHtml = () => `<div class="toggle" role="group" aria-label="Billing period"><button type="button" class="on" data-billing="monthly" aria-pressed="true">Monthly</button><button type="button" data-billing="annual" aria-pressed="false">Annual · save 15%</button></div>
<div class="plan-grid">${PLANS.map((p) => `<div class="plan${p.hi ? ' hi' : ''}" data-reveal><h3>${p.name}</h3><div class="price"><span class="pm">${p.monthly}</span><span class="pa" hidden>${p.annual}</span></div><p class="per">${p.per}${p.name !== 'Free' ? '<span class="pa" hidden> · billed annually</span>' : ''}</p>${li(p.items)}<a class="btn ${p.hi ? 'btn-solid' : 'btn-ghost'}" href="/contact/?service=SwiftMarket&plan=${encodeURIComponent(p.name)}">${p.cta}</a></div>`).join('')}</div>
<p class="small center">Annual billing is shown at the discounted monthly equivalent. Paid plans include a trial period before you are billed.</p>`;
const SM_FAQS = [
  { q: 'How does SwiftMarket work?', a: 'SwiftMarket is a hosted platform. Sign up, set up your store, and start managing products and orders without separate hosting.' },
  { q: 'Do you offer free trials?', a: 'Yes. SwiftMarket has a Free plan, and paid plans include a trial period before you are billed.' },
  { q: 'What is the difference between monthly and annual billing?', a: 'Monthly billing is charged every month. Annual billing saves 15% compared with paying monthly.' },
  { q: 'Can I switch plans later?', a: 'Yes. You can switch as your store grows.' },
  { q: 'How do I get started?', a: 'Use Start Free or Start Free Trial and send the short form. We will help you get set up.' },
];
export function swiftmarketPage() {
  const c = [['/', 'Home'], ['/swiftmarket/', 'SwiftMarket']];
  return page({
    title: 'SwiftMarket: Launch Your Online Store', path: '/swiftmarket/',
    desc: 'SwiftMarket by ZEBRACODE: a hosted platform for store management, products, orders, payments and analytics. Free, Basic and Pro plans.',
    schema: [crumbSchema(c), faqSchema(SM_FAQS), { '@context': 'https://schema.org', '@type': 'SoftwareApplication', name: 'SwiftMarket', applicationCategory: 'BusinessApplication', publisher: { '@type': 'Organization', name: 'ZEBRACODE' }, offers: [{ '@type': 'Offer', name: 'Free', price: '0', priceCurrency: 'USD' }, { '@type': 'Offer', name: 'Basic', price: '19', priceCurrency: 'USD' }, { '@type': 'Offer', name: 'Pro', price: '49', priceCurrency: 'USD' }] }],
    body: `${phero({ crumb: crumbs(c), tag: 'Flagship product', title: 'SwiftMarket', lead: 'Launch your online store without starting from zero. Manage your store, products, orders and payments from one place.', actions: btn('/contact/?service=SwiftMarket&plan=Free', `Start Free ${icon('arrow')}`) + btn('#swiftmarket-plans', 'See plans', 'btn-ghost-light'), vis: `<img class="proj-hero-img" src="/assets/previews/swiftmarket-dashboard.webp" alt="Illustrative preview of the SwiftMarket merchant dashboard" width="1076" height="808" decoding="async">` })}
${sec(`${head('What it does', 'Everything you need to run an online store')}<div class="feat-grid">${[
      ['Store management', 'Set up and run your store from one dashboard.'], ['Products', 'Add and organise what you sell.'], ['Orders', 'Track orders from placement to completion.'],
      ['Payments', 'Take payments from your customers.'], ['Analytics', 'See how your store is performing.'], ['Customer storefront', 'A storefront your shoppers use to browse and buy.'],
    ].map(([t2, d]) => `<div class="feat" data-reveal><span class="svc-ic">${icon('check')}</span><div><h3>${t2}</h3><p>${d}</p></div></div>`).join('')}</div>`)}
${sec(`${head('Getting started', 'Three steps')}${steps([{ t: 'Sign up', d: 'Choose a plan, or start free.' }, { t: 'Set up your store', d: 'Add your details and products.' }, { t: 'Start selling', d: 'Manage products and orders without separate hosting.' }])}`, 'sec-soft')}
${sec(`<div id="swiftmarket-plans" class="anchor"></div>${head('Plans', 'Simple plans that grow with your store', 'Switch anytime.')}${plansHtml()}`)}
${sec(`${head('FAQ', 'SwiftMarket questions', '', true)}${faq(SM_FAQS)}`, 'sec-soft narrow')}
${ctaBand({ title: 'Ready to open your store?', text: 'Tell us you want to get started and we will help you set up.', primary: ['/contact/?service=SwiftMarket&plan=Free', 'Start Free'], secondary: ['/contact/?service=SwiftMarket&plan=Basic', 'Start a Free Trial'], waMsg: 'Hello ZEBRACODE, I am interested in SwiftMarket. I would like to know more about the plans.' })}`,
  });
}
const PRICING_FAQS = [
  { q: 'Why don’t you list prices for services?', a: 'Every project is different. Cost depends on scope, features, design complexity and timeline, so we confirm a quote after reviewing your requirements.' },
  { q: 'How do I get a quote?', a: 'Describe your project through the request form or WhatsApp. We reply with questions or a confirmed quote.' },
  ...(SM ? [{ q: 'What do SwiftMarket plans cost?', a: 'Free is $0, Basic is $19 per month and Pro is $49 per month. Annual billing saves 15%.' }] : []),
  { q: 'Is the estimate in the Start a Project wizard a quote?', a: 'No. It is an automatic estimate based on your answers. The final price is confirmed after our team reviews your requirements.' },
];
export function pricingPage() {
  const c = [['/', 'Home'], ['/pricing/', 'Pricing']];
  return page({
    title: 'Pricing', path: '/pricing/', desc: SM ? 'ZEBRACODE service pricing depends on your requirements: request a quote. SwiftMarket plans: Free, Basic $19/month and Pro $49/month, with annual billing.'
      : 'ZEBRACODE service pricing depends on your requirements. Request a quote and we confirm a clear price and timeline after reviewing your project.',
    schema: [crumbSchema(c), faqSchema(PRICING_FAQS)],
    body: `${phero({ crumb: crumbs(c), tag: 'Pricing', title: 'Clear pricing, honest quotes', lead: SM ? 'Services are priced to your project. Our SwiftMarket product has fixed plans.' : 'Services are priced to your project.', actions: btn('/start-a-project/', 'Request a Quote') + waBtn('Hello ZEBRACODE, I would like a quotation for my project.', 'Ask on WhatsApp') })}
${sec(`${head('Services', 'How quotes work', 'We do not guess a price from a headline. We listen, then quote.')}${steps([{ t: 'Tell us what you need', d: 'Use the request form or WhatsApp.' }, { t: 'We review', d: 'We read your requirements and ask any questions.' }, { t: 'You get a quote', d: 'A confirmed price and timeline, in writing.' }])}
<div class="svc-grid three tight">${SERVICES.slice(0, 6).map((s) => `<a class="svc-card" href="/services/${s.slug}/#request"><span class="svc-ic">${icon(s.icon)}</span><h3>${s.name}</h3><span class="more">Request a quote ${icon('arrow')}</span></a>`).join('')}</div>
<p class="center-cta">${btn('/services/', 'All services')}</p>`)}
${SM ? sec(`<div id="swiftmarket-plans" class="anchor"></div>${head('Product', 'SwiftMarket plans', 'Free, Basic and Pro. Switch anytime.')}${plansHtml()}`, 'sec-soft') : ''}
${sec(`${head('FAQ', 'Pricing questions', '', true)}${faq(PRICING_FAQS)}`, 'narrow')}
${ctaBand({ title: 'Ready for a quote?', text: 'Tell us about your project and we will come back with a clear price.', primary: ['/start-a-project/', 'Request a Quote'], waMsg: 'Hello ZEBRACODE, I would like a quotation for my project.' })}`,
  });
}

// ============================================================ ABOUT / CONTACT / START
export function aboutPage() {
  const c = [['/', 'Home'], ['/about/', 'About']];
  return page({
    title: 'About ZEBRACODE', path: '/about/', desc: 'ZEBRACODE is a Kigali-based company combining technology, creativity, education and digital business solutions. Meet the team and our approach.',
    schema: [crumbSchema(c), orgSchema()],
    body: `${phero({ crumb: crumbs(c), tag: 'About us', title: 'Technology, creativity and learning in one team', lead: 'ZEBRACODE is a technology and digital solutions company based in Kigali, Rwanda, building for clients in Rwanda and around the world.', actions: btn('/start-a-project/', 'Start a Project') + btn('/contact/', 'Contact us', 'btn-ghost-light') })}
${sec(`<div class="split"><div>${head('Who we are', 'Our story')}<p>ZEBRACODE designs and builds websites, mobile and web applications and software products. Alongside client work we run ZEBRACODE Academy, help organisations adopt AI, and help students find schools and scholarships worldwide, and support people with visa applications and flight bookings.</p><p>We believe technology is powerful, and design makes it human. Keeping both under one roof means nothing gets lost between the idea and the build.</p></div>
<div class="callout"><h3>At a glance</h3><dl class="dl"><dt>Based in</dt><dd>${SITE.address}</dd><dt>Works with</dt><dd>Clients in Rwanda and worldwide, remotely by default</dd><dt>Services</dt><dd>${SERVICES.length}, from development and design to training, travel and visas</dd><dt>Reply time</dt><dd>${SITE.reply}</dd></dl></div></div>`)}
${sec(`<div class="split"><div class="vm" data-reveal><span class="svc-ic">${icon('spark')}</span><h3>Our mission</h3><p>To help businesses and individuals use technology with confidence by building digital products that work, and sharing the skills to grow with them.</p></div>
<div class="vm" data-reveal><span class="svc-ic">${icon('globe')}</span><h3>Our vision</h3><p>To be a trusted technology partner from Kigali that clients and learners can rely on, wherever they are.</p></div></div>`, 'sec-soft')}
${sec(`${head('Core values', 'What guides our work')}<div class="why-grid">${[
      ['pen', 'Creativity with purpose', 'Ideas that make the product better, not just different.'], ['shield', 'Reliability', 'We say what we will do, and do it.'], ['users', 'People first', 'We build for the people who will use the product.'],
      ['chat', 'Honest communication', 'Clear updates, realistic promises, no jargon walls.'], ['cap', 'Always learning', 'We teach what we know and keep improving.'], ['heart', 'Care', 'We treat your project as if it were our own.'],
    ].map(([ic, t2, d]) => `<div class="why" data-reveal><span class="svc-ic">${icon(ic)}</span><h3>${t2}</h3><p>${d}</p></div>`).join('')}</div>`)}
${sec(`${head('What makes us different', 'One team, from idea to training')}${li(['Design, development, training and support under one roof', 'Honest scoping and quotes confirmed after we understand your needs', ...(SM ? ['A product of our own (SwiftMarket) that we build and maintain'] : []), 'Training through ZEBRACODE Academy so your team can keep going', 'Clear, regular communication'])}`, 'sec-soft')}
${sec(`${head('Capabilities', 'What we can do for you')}<div class="svc-grid">${SERVICES.map(serviceCard).join('')}</div>`)}
${sec(`${head('How we work', 'Our approach')}${steps(PROCESS6)}`, 'sec-soft')}
${sec(`${head('The team', 'Meet the people behind ZEBRACODE')}<div class="team">${SITE.team.map((m) => `<div class="member" data-reveal><span class="avatar">${m.initials}</span><h3>${m.url ? `<a href="${m.url}" target="_blank" rel="noopener me">${m.name} <span aria-hidden="true">↗</span></a>` : m.name}</h3><p>${m.role}</p></div>`).join('')}</div>`)}
${ctaBand({ title: 'Let’s work together', text: 'Tell us what you are planning. We would like to hear about it.', primary: ['/start-a-project/', 'Start a Project'], secondary: ['/contact/', 'Contact us'], waMsg: GENERAL_WA })}`,
  });
}
export function contactPage() {
  const c = [['/', 'Home'], ['/contact/', 'Contact']];
  return page({
    title: 'Contact', path: '/contact/', desc: 'Contact ZEBRACODE in Kigali, Rwanda by form, email, phone or WhatsApp. We reply within one business day.',
    schema: [crumbSchema(c)],
    body: `${phero({ crumb: crumbs(c), tag: 'Get in touch', title: 'Let’s talk', lead: `Send a message, email us or chat on WhatsApp. We usually reply ${SITE.reply}.` })}
<section class="sec sec-contact"><div class="wrap"><div class="req-grid light"><div>${head('Message us', 'Send us a message')}${inquiryForm({ id: 'ctForm', source: 'contact', options: SERVICE_OPTIONS, selectLabel: 'What are you interested in?', msgLabel: 'Message', msgPlaceholder: 'Tell us a bit about what you need…', page: '/contact/', submit: 'Send message' })}</div>${contactAside(GENERAL_WA)}</div></div></section>`,
  });
}
export function startPage() {
  const c = [['/', 'Home'], ['/start-a-project/', 'Start a Project']];
  return page({
    title: 'Start a Project', path: '/start-a-project/', desc: 'Start a project with ZEBRACODE: send a short request or try the guided estimate. We reply within one business day.',
    schema: [crumbSchema(c)], extraJs: '\n<script src="/assets/wizard.js" defer></script>',
    body: `${phero({ crumb: crumbs(c), tag: 'Start a project', title: 'Tell us what you want to build', lead: `Send a short request, or try the guided estimate for a starting point. Either way we reply ${SITE.reply}.` })}
<section class="sec"><div class="wrap"><div class="req-grid light"><div>${head('Quick request', 'Send a project request')}${inquiryForm({ id: 'spForm', source: 'service', options: SERVICE_OPTIONS, selected: 'New project (not sure which service)', page: '/start-a-project/', submit: 'Send project request' })}</div>${contactAside('Hello ZEBRACODE, I would like to start a project.')}</div></div></section>
<section class="sec sec-soft" id="estimate"><div class="wrap">${head('Optional', 'Want a starting estimate first?', 'Answer four quick questions. The result is an automatic estimate, not a quote. We confirm your final price after reviewing the details.')}
<div class="quote-panel"><div class="qtop"><strong id="stepLabel" aria-live="polite">Step 1 of 4</strong><div class="qsteps"><span class="active" data-s="1"></span><span data-s="2"></span><span data-s="3"></span><span data-s="4"></span></div></div>
<div class="qbody" id="quoteBody" data-clarity-mask="true"></div><div class="qbottom"><button class="btn btn-ghost btn-sm" id="backBtn" type="button" style="visibility:hidden">Back</button><button class="btn btn-solid btn-sm" id="nextBtn" type="button">Continue</button></div></div></div></section>`,
  });
}

// ============================================================ LEGAL (drafts: needs review by a qualified lawyer)
const legal = (title, path, intro, sections, updated) => {
  const c = [['/', 'Home'], [path, title]];
  return page({
    title, path, desc: `${title} for the ZEBRACODE website. ${intro}`.slice(0, 165), schema: [crumbSchema(c)],
    body: `${phero({ crumb: crumbs(c), tag: 'Legal', title, lead: intro })}
<section class="sec"><div class="wrap narrow prose"><p class="small draft">Last updated: ${updated}. This document is a plain-language draft and should be reviewed by a qualified legal adviser before being relied on.</p>${sections.map(([h2, ps]) => `<h2>${h2}</h2>${ps.map((p) => (p.startsWith('<') ? p : `<p>${p}</p>`)).join('')}`).join('')}</div></section>`,
  });
};
export const privacyPage = () => legal('Privacy Policy', '/privacy/', 'How ZEBRACODE collects, uses and protects personal information on this website.', [
  ['Who we are', [`ZEBRACODE is a technology and digital solutions company based at ${SITE.address}. Contact: <a href="mailto:${SITE.email}">${SITE.email}</a>.`]],
  ['Information we collect', ['When you use a form on this site we collect what you type: your name, email address, phone or WhatsApp number, company, the service or course you are interested in, your message, and optional budget and timeline.', 'To protect the forms from abuse we also keep a one-way hashed version of your IP address (not the address itself) and your browser type.', 'If you message us on WhatsApp or email, that communication happens on those services under their own policies.']],
  ['How we use it', ['To reply to your request, prepare quotes, provide services or course information, and keep a record of enquiries. We do not sell your personal information.']],
  ['Where it is stored and who processes it', ['Enquiries are stored in a database hosted by our infrastructure providers (including Vercel and Neon). The site uses a video player from Cloudinary, which may receive your IP address when that resource loads.', 'If you accept analytics, Microsoft Clarity records how you use the site (pages viewed, clicks, scrolling and the type of device) so we can improve it. Text you type into our forms is hidden from these recordings. Microsoft processes this data under its own privacy statement.']],
  ['How long we keep it', ['We keep enquiries for as long as needed to respond and manage the relationship, then delete or anonymise them. You can ask us to delete your data at any time.']],
  ['Your rights', [`You may ask to see, correct or delete the personal information we hold about you by emailing <a href="mailto:${SITE.email}">${SITE.email}</a>. We handle personal data in line with applicable Rwandan data protection law.`]],
  ['Cookies', ['We use analytics cookies from Microsoft Clarity only if you click Accept on the cookie banner. If you decline, Clarity does not load. You can change your choice at any time with the Cookie settings link at the bottom of every page.', 'We do not use advertising cookies. Third-party content such as the video player may set its own technical cookies.']],
  ['Changes', ['We may update this policy and will change the date above when we do.']],
], '2026-12-12');
export const termsPage = () => legal('Terms of Service', '/terms/', 'The terms that apply when you use the ZEBRACODE website and request our services.', [
  ['Using this website', ['You may use this website for lawful purposes. Content, branding and design belong to ZEBRACODE unless stated otherwise. Do not copy or misuse it.']],
  ['Quotes and services', ['Information on this website is general. Prices, timelines and deliverables for services are confirmed in a written quote or agreement. Automatic estimates on this site are not quotes.']],
  ['Study abroad, scholarship, visa and travel services', ['We assist with school and scholarship searches, applications, documents, visa guidance and flight bookings. We are not a government agency or an embassy. We do not guarantee admission, scholarships, visas or particular fares; decisions belong to schools, scholarship providers, immigration authorities and airlines, and their rules apply.']],
  ['Academy', ['Course dates, fees and formats are confirmed on registration and may change between intakes.']],
  ...(SM ? [['SwiftMarket', ['SwiftMarket plans, features and pricing are as shown on the SwiftMarket and Pricing pages and may change. Paid plan terms, including trial and billing, are confirmed when you sign up.']]] : []),
  ['Intellectual property', ['Ownership of work we create for you is agreed in writing before work starts. We may refer to completed work in our portfolio only with your permission.']],
  ['Liability', ['We take care to keep this website accurate, but provide it as-is. To the extent permitted by law, ZEBRACODE is not liable for losses arising from using the website. Nothing limits liability that cannot lawfully be limited.']],
  ['Governing law', ['These terms are governed by the laws of the Republic of Rwanda.']],
  ['Contact', [`Questions: <a href="mailto:${SITE.email}">${SITE.email}</a>.`]],
], '2026-12-06');

export function notFound() {
  return page({ title: 'Page not found', path: '/404.html', desc: 'The page you are looking for does not exist on the ZEBRACODE website. Use the links to get back to our services, work or contact page.', noindex: true,
    body: `<section class="phero notfound"><div class="hero-grain" aria-hidden="true"></div><div class="wrap"><p class="eyebrow"><span class="stripe"></span>Error 404</p><h1>That page doesn’t exist</h1><p class="lede">It may have moved. Try one of these instead.</p><div class="hero-ctas">${btn('/', 'Go home')}${btn('/services/', 'Our services', 'btn-ghost-light')}${btn('/contact/', 'Contact us', 'btn-ghost-light')}</div></div></section>` });
}

// ============================================================ INSIGHTS (blog)
const fmtDate = (d) => new Date(`${d}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const postCard = (p) => `<a class="svc-card" href="/insights/${p.slug}/" data-reveal><span class="svc-ic">${icon('doc')}</span><h3>${esc(p.title)}</h3><p>${esc(p.desc)}</p><span class="more">Read article · ${p.readMins} min</span></a>`;

export function insightsIndex() {
  const c = [['/', 'Home'], ['/insights/', 'Insights']];
  return page({
    title: 'Insights: Websites, Apps and Digital Growth', path: '/insights/',
    desc: 'Practical guides from ZEBRACODE in Kigali for business owners in Rwanda: websites, apps, design and getting found online.',
    schema: [crumbSchema(c), { '@context': 'https://schema.org', '@type': 'Blog', name: 'ZEBRACODE Insights', url: `${SITE.url}/insights/`, publisher: { '@id': `${SITE.url}/#organization` } }],
    body: `${phero({ crumb: crumbs(c), tag: 'Insights', title: 'Guides for growing your business online', lead: 'Plain-language advice on websites, apps, design and getting found on Google, written for business owners in Rwanda.', actions: btn('/start-a-project/', 'Start a Project') + waBtn(GENERAL_WA, 'Ask on WhatsApp') })}
${sec(`<h2 class="sr-only">All articles</h2><div class="svc-grid">${POSTS.map(postCard).join('')}</div>`)}
${ctaBand({ title: 'Have a question we have not answered?', text: 'Tell us what you are working on and we will point you in the right direction.', primary: ['/contact/', 'Talk to us'], waMsg: GENERAL_WA })}`,
  });
}

export function postPage(p) {
  const c = [['/', 'Home'], ['/insights/', 'Insights'], [`/insights/${p.slug}/`, p.title]];
  const rel = p.related.map((s) => serviceBySlug[s]).filter(Boolean);
  const body = p.sections.map((s) => `<h2>${esc(s.h)}</h2>${s.p.map((t) => `<p>${esc(t)}</p>`).join('')}${s.list ? `<ul>${s.list.map((li) => `<li>${esc(li)}</li>`).join('')}</ul>` : ''}`).join('');
  return page({
    title: p.seoTitle || p.title, path: `/insights/${p.slug}/`, desc: p.desc,
    schema: [crumbSchema(c), { '@context': 'https://schema.org', '@type': 'BlogPosting', headline: p.title, description: p.desc, datePublished: p.date, dateModified: p.date, mainEntityOfPage: `${SITE.url}/insights/${p.slug}/`, image: `${SITE.url}/assets/og.png`, author: { '@id': `${SITE.url}/#organization` }, publisher: { '@id': `${SITE.url}/#organization` }, inLanguage: 'en' }],
    body: `${phero({ crumb: crumbs(c), tag: 'Insights', title: esc(p.title), lead: `${esc(p.intro)}` })}
<section class="sec"><div class="wrap narrow prose"><p class="small">Published ${fmtDate(p.date)} · ${p.readMins} min read · ZEBRACODE team</p>${body}${p.sources ? `<h2>Sources</h2><ul>${p.sources.map(([t, u]) => `<li><a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a></li>`).join('')}</ul>` : ''}</div></section>
${rel.length ? sec(`${head('Related services', 'How we can help')}<div class="svc-grid three">${rel.map(serviceCard).join('')}</div>`, 'sec-soft') : ''}
${ctaBand({ title: 'Ready to start your project?', text: 'Tell us about your business and we will reply within one business day.', primary: ['/start-a-project/', 'Start a Project'], waMsg: GENERAL_WA })}`,
  });
}

// ============================================================ RWANDA SEARCH PAGES
const localCard = (l) => `<a class="svc-card" href="/${l.slug}/" data-reveal><span class="svc-ic">${icon(l.icon)}</span><h3>${esc(l.title)}</h3><p>${esc(l.desc)}</p><span class="more">Read the guide ${icon('arrow')}</span></a>`;

export function localPage(l) {
  const c = [['/', 'Home'], [`/${l.slug}/`, l.title]];
  const svc = serviceBySlug[l.service];
  const alt = l.alt === 'swiftmarket' ? null : serviceBySlug[l.alt];
  const msg = `Hello ZEBRACODE, I found your ${l.title} page and I would like to discuss my project.`;
  const others = LOCAL.filter((x) => x.slug !== l.slug);
  return page({
    title: l.title, path: `/${l.slug}/`, desc: l.desc,
    schema: [crumbSchema(c), faqSchema(l.faqs), { '@context': 'https://schema.org', '@type': 'Service', name: l.title, description: l.desc, serviceType: svc.name, provider: { '@id': `${SITE.url}/#organization` }, areaServed: { '@type': 'Country', name: 'Rwanda' } }],
    body: `${phero({ crumb: crumbs(c), tag: 'Kigali, Rwanda', title: esc(l.h1), lead: esc(l.lead), actions: btn('#request', `Get a quote ${icon('arrow')}`) + waBtn(msg), vis: visual(l.visual) })}
${sec(`<div class="split"><div>${head('What you get', 'What is included')}${li(l.gets)}</div>
<div class="callout">${icon('pin')}<h3>Based in Kigali</h3><p>${esc(SITE.address)}</p><p>We reply ${esc(SITE.reply)}.</p><p><a href="/services/${svc.slug}/">${esc(svc.name)} →</a>${l.alt === 'swiftmarket' ? '<br><a href="/swiftmarket/">SwiftMarket →</a>' : alt ? `<br><a href="/services/${alt.slug}/">${esc(alt.name)} →</a>` : ''}</p></div></div>`)}
${sec(`${head('Local know-how', 'Built for how Rwanda does business')}<div class="why-grid four">${l.local.map((p) => `<div class="why" data-reveal><h3>${esc(p.t)}</h3><p>${esc(p.d)}</p></div>`).join('')}</div>`, 'sec-soft')}
${sec(`${head('How we work', 'From first message to launch')}${steps(svc.process)}`)}
${sec(`${head('FAQ', 'Common questions')}${faq(l.faqs)}`, 'sec-soft narrow')}
<section class="sec sec-dark" id="request"><div class="wrap"><div class="req-grid"><div>${head('Get started', 'Tell us about your project', `Fill in the short form and we will reply ${SITE.reply} with questions and a clear written quote.`)}
${inquiryForm({ id: 'localForm', source: 'service', options: SERVICE_OPTIONS, selected: l.alt === 'swiftmarket' ? '' : svc.name, page: `/${l.slug}/`, submit: 'Send request' })}</div>${contactAside(msg)}</div></div></section>
${sec(`${head('More guides', 'Other projects in Rwanda')}<div class="svc-grid three">${others.map(localCard).join('')}</div>`)}`,
  });
}

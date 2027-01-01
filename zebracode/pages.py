"""Page builders. Each function returns the full English HTML for one page; i18n.py derives the
French, Kiswahili and Kinyarwanda versions from it."""
import datetime

from .data import CATEGORIES, COURSES, KINDS, LOCAL, POSTS, PROJECTS, SERVICES, project_by_slug, service_by_slug
from .site import LAUNCHED, SITE, wa
from .templates import (GENERAL_WA, KIND_LABEL, SERVICE_OPTIONS, booking_form, contact_aside, course_card, course_form, crumb_schema, crumbs, cta_band,
                        faq, faq_schema, head, inquiry_form, og_for, org_schema, page, project_card, service_card, steps, website_schema)
from .ui import WA_ICON, icon, visual
from .util import enc, esc, trim_desc

ORG_REF = {'@type': 'Organization', '@id': SITE['url'] + '/#organization', 'name': SITE['name'], 'url': SITE['url']}  # points at the full details on the home page
SM = LAUNCHED['swiftmarket']  # False: SwiftMarket plans, sign-up and sections are left out; its project page in content/projects.json stays
HAS_PRODUCTS = any(p['kind'] == 'product' for p in PROJECTS)
NUM = {12: 'Twelve', 13: 'Thirteen', 14: 'Fourteen', 15: 'Fifteen'}


def phero(tag='', title='', lead='', actions='', vis='', crumb=''):
    eyebrow = '<p class="eyebrow"><span class="stripe"></span>%s</p>' % esc(tag) if tag else ''
    acts = '<div class="hero-ctas">%s</div>' % actions if actions else ''
    visual_html = '<div class="phero-vis">%s</div>' % vis if vis else ''
    return ('<section class="phero"><div class="hero-grain" aria-hidden="true"></div><div class="wrap phero-grid"><div class="phero-copy">%s%s<h1>%s</h1><p class="lede">%s</p>%s</div>%s</div></section>'
            % (crumb, eyebrow, title, lead, acts, visual_html))


def sec(inner, cls=''):
    return '<section class="sec %s"><div class="wrap">%s</div></section>' % (cls, inner)


def btn(href, label, cls='btn-solid', ext=False):
    return '<a class="btn %s" href="%s"%s>%s</a>' % (cls, href, ' target="_blank" rel="noopener"' if ext else '', label)


def wa_btn(msg, label='WhatsApp us'):
    return '<a class="btn btn-wa" href="%s" target="_blank" rel="noopener">%s %s</a>' % (wa(msg), WA_ICON, label)


def li(arr, ic='check'):
    return '<ul class="ticks">%s</ul>' % ''.join('<li>%s<span>%s</span></li>' % (icon(ic), esc(x)) for x in arr)


def why_cards(rows):
    return ''.join('<div class="why" data-reveal><span class="svc-ic">%s</span><h3>%s</h3><p>%s</p></div>' % (icon(ic), t, d) for ic, t, d in rows)


def feat_cards(rows):
    return ''.join('<div class="feat" data-reveal><span class="svc-ic">%s</span><div><h3>%s</h3><p>%s</p></div></div>' % (icon('check'), t, d) for t, d in rows)


GENERAL_FAQS = [
    {'q': 'How much does a website or app cost?', 'a': 'It depends on scope, features and design complexity. Describe your project in the request form and we confirm a quote after reviewing your requirements.'},
    {'q': 'How long does development take?', 'a': 'Simple sites can ship in one to two weeks; larger applications typically take one to two months or more, depending on features. We confirm a timeline once we know the scope.'},
    {'q': 'Do you offer website maintenance?', 'a': 'Yes. Ongoing support and maintenance plans are available after launch.'},
    {'q': 'Do you work with international clients?', 'a': 'Yes. We work with clients in Rwanda and internationally, remotely by default.'},
] + ([
    {'q': 'How does SwiftMarket work?', 'a': 'SwiftMarket is a hosted store platform: sign up, set up your store, and start managing products and orders without separate hosting.'},
    {'q': 'Do you offer free trials?', 'a': 'SwiftMarket has a Free plan, and paid plans include a trial period before you are billed.'},
] if SM else [])

PROCESS6 = [
    {'t': 'Discover', 'd': 'We listen first: your goals, your users and the problem to solve.'},
    {'t': 'Plan', 'd': 'We agree scope, priorities and a realistic timeline.'},
    {'t': 'Design', 'd': 'You review layouts and prototypes before anything is built.'},
    {'t': 'Develop', 'd': 'We build in stages so you see working progress early.'},
    {'t': 'Test', 'd': 'We test on real devices and fix what feels wrong.'},
    {'t': 'Launch & support', 'd': 'We go live, then stay available for improvements and help.'},
]


# ============================================================ HOME
def home():
    t = SITE['testimonials']
    testimonials = ''  # no section at all until there is a real, approved quote
    if t:
        quotes = ''.join(
            '<figure class="quote" data-reveal><blockquote>“%s”</blockquote><figcaption><b>%s</b>%s</figcaption></figure>'
            % (esc(q['quote']), esc(q['name']), '<span>%s</span>' % esc(', '.join(x for x in [q.get('role'), q.get('company')] if x)) if (q.get('role') or q.get('company')) else '')
            for q in t)
        testimonials = sec(head('Testimonials', 'What clients say', '', True) + '<div class="quotes">%s</div>' % quotes) + '\n\n'
    chip_b = '<div class="chip-float b"><small>Flagship product</small><b>SwiftMarket</b></div>' if SM else ''
    n = len(SERVICES)
    why = why_cards([
        ('pen', 'Creative thinking', 'We look for the idea that makes your product feel different, not the template that makes it look the same.'),
        ('code', 'Practical technology', 'We choose tools that are reliable and maintainable, so what we build keeps working.'),
        ('users', 'User-focused design', 'We design around real people and what they are trying to do.'),
        ('chat', 'Reliable communication', 'Clear updates and replies %s, so you always know where things stand.' % SITE['reply']),
        ('flow', 'Flexible project support', 'Start small, grow later. We scope work in stages that fit your budget and pace.'),
        ('cap', 'Training and long-term help', 'Through ZEBRACODE Academy and ongoing support, we help your team keep going after launch.'),
    ])
    if HAS_PRODUCTS:
        work_head = head('Selected work', 'Products and design concepts', 'Our own products and design demonstrations. Each is labelled so you always know what you are looking at.')
    else:
        work_head = head('Selected work', 'Design concepts', 'Design demonstrations for websites, apps and dashboards. Each is labelled so you always know what you are looking at.')
    sm_section = sec(head('Product', 'SwiftMarket: launch your online store without starting from zero', 'Our flagship platform for store management, products, orders, payments and analytics. Start on the Free plan.', False)
                     + '\n<div class="hero-ctas">%s%s</div>' % (btn('/swiftmarket/', 'Explore SwiftMarket'), btn('/pricing/#swiftmarket-plans', 'See plans', 'btn-ghost')), 'sec-dark') if SM else ''
    body = (
        '\n'
        '<section class="hero"><div class="hero-grain" aria-hidden="true"></div><div class="orb" aria-hidden="true"></div>\n'
        '  <div class="wrap hero-grid">\n'
        '    <div class="hero-copy">\n'
        '      <p class="eyebrow"><span class="stripe"></span>Digital products · Design · Technology</p>\n'
        '      <h1 class="display">We build digital experiences people remember.</h1>\n'
        '      <p class="lede">ZEBRACODE designs and builds websites, apps and software products for businesses, and helps people grow their digital skills, adopt AI and reach opportunities abroad.</p>\n'
        '      <div class="hero-ctas">' + btn('/services/', 'Explore Our Services ' + icon('arrow')) + btn('/start-a-project/', 'Start a Project', 'btn-ghost-light') + '</div>\n'
        '      <ul class="hero-points"><li>' + icon('pin') + 'Kigali, Rwanda</li><li>' + icon('globe') + 'Working with clients worldwide</li><li>' + icon('chat') + 'Reply ' + SITE['reply'] + '</li></ul>\n'
        '    </div>\n'
        '    <div class="hero-visual">\n'
        '      <div class="video-card"><span class="vc-badge"><i></i>ZEBRACODE · Logo animation</span>\n'
        '        <iframe src="' + SITE['videoSrc'] + '" title="ZEBRACODE logo animation" width="640" height="360" allow="autoplay; fullscreen; encrypted-media; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" frameborder="0"></iframe></div>\n'
        '      <div class="chip-float a"><small>Based in</small><b>Kigali, Rwanda</b></div>\n'
        '      ' + chip_b + '\n'
        '    </div>\n'
        '  </div>\n'
        '</section>\n'
        '\n'
        '<section class="stats" aria-label="ZEBRACODE at a glance"><div class="wrap stats-grid">\n'
        '  <div class="stat"><div class="n"><span data-count="%(n)d">%(n)d</span></div><div class="l">Services, one team</div></div>\n'
        '  <div class="stat"><div class="n"><span data-count="6">6</span></div><div class="l">Academy courses</div></div>\n'
        '  <div class="stat"><div class="n"><span data-count="3">3</span></div><div class="l">Founders on the team</div></div>\n'
        '  <div class="stat"><div class="n"><span data-count="1">1</span><sup>day</sup></div><div class="l">Typical reply time</div></div>\n'
        '</div></section>\n'
        '\n' % {'n': n}
        + sec(head('What we do', '%s services, one team' % NUM[n], 'From a first website to AI training for your staff. Choose a service to see exactly what it covers and how to request it.')
              + '\n<div class="svc-grid">' + ''.join(service_card(s) for s in SERVICES) + '</div>')
        + '\n\n'
        + sec(head('Why ZEBRACODE', 'A partner that cares how it works, not just how it looks', 'Technology is powerful. Design makes it human. We handle both so nothing gets lost between the idea and the build.')
              + '\n<div class="why-grid">' + why + '</div>', 'sec-soft')
        + '\n\n'
        + sec(head('How we work', 'Six steps from idea to launch and beyond') + steps(PROCESS6))
        + '\n\n'
        + sec(work_head + '\n<div class="proj-grid">' + ''.join(project_card(p) for p in PROJECTS) + '</div>\n<p class="center-cta">' + btn('/work/', 'See all work', 'btn-ghost') + '</p>', 'sec-soft')
        + '\n\n'
        + sec('<div class="split"><div>' + head('Learn with us', 'ZEBRACODE Academy', 'Practical courses in web and mobile development, UI/UX, programming, digital marketing and AI for business.')
              + '<div class="hero-ctas">' + btn('/academy/', 'Explore the Academy') + btn('/academy/courses/', 'See all courses', 'btn-ghost') + '</div></div>\n'
              + '<div class="mini-list">' + ''.join('<a href="/academy/courses/%s/">%s<span>%s</span>%s</a>' % (c['slug'], icon(c['icon']), c['name'], icon('arrow', 'go')) for c in COURSES) + '</div></div>')
        + '\n\n' + sm_section + '\n\n'
        + testimonials
        + sec(head('FAQ', 'Questions we often hear', '', True) + faq(GENERAL_FAQS), 'sec-soft narrow')
        + '\n\n'
        + cta_band('Have an idea? Let’s turn it into something meaningful.', 'Tell us what you want to build. We’ll come back to you with honest next steps.',
                   ['/start-a-project/', 'Start a Project'], ['/contact/', 'Contact Our Team'], GENERAL_WA)
    )
    return page('Websites, Apps & Software in Kigali, Rwanda | ZEBRACODE', 'ZEBRACODE is a Kigali-based technology company building websites, apps and software, with AI training, Academy courses, study-abroad and scholarship support.',
                '/', body, [org_schema(), website_schema(), faq_schema(GENERAL_FAQS)])


# ============================================================ SERVICES
def local_card(l):
    return ('<a class="svc-card" href="/%s/" data-reveal><span class="svc-ic">%s</span><h3>%s</h3><p>%s</p><span class="more">Read the guide %s</span></a>'
            % (l['slug'], icon(l['icon']), esc(l['title']), esc(l['desc']), icon('arrow')))


def services_index():
    c = [['/', 'Home'], ['/services/', 'Services']]
    body = (
        phero(crumb=crumbs(c), tag='What we offer', title='Our services', lead='%s services under one roof. Pick one to see what it covers, how we work and how to request it.' % NUM[len(SERVICES)],
              actions=btn('/start-a-project/', 'Start a Project') + wa_btn(GENERAL_WA, 'Ask on WhatsApp')) + '\n'
        + sec('<h2 class="sr-only">All services</h2><div class="svc-grid">' + ''.join(service_card(s) for s in SERVICES) + '</div>') + '\n'
        + sec(head('In Rwanda', 'Popular with Rwandan businesses', 'Guides to the projects businesses in Kigali and across Rwanda ask us about most.')
              + '<div class="svc-grid">' + ''.join(local_card(l) for l in LOCAL) + '</div>', 'sec-soft') + '\n'
        + cta_band('Not sure which service you need?', 'Describe your goal and we will point you to the right starting point.', ['/contact/', 'Talk to us'], None, GENERAL_WA))
    return page('Web, App & Software Services in Rwanda', 'All %d ZEBRACODE services: web, app and software, UI/UX, marketing, training, flights, study abroad and scholarships, visas and more.' % len(SERVICES),
                '/services/', body, [crumb_schema(c)])


def service_page(s):
    c = [['/', 'Home'], ['/services/', 'Services'], ['/services/%s/' % s['slug'], s['name']]]
    idx = SERVICES.index(s)
    count = len(SERVICES)
    near = [SERVICES[(idx + 1) % count], SERVICES[(idx + 2) % count], SERVICES[(idx + 3) % count]]
    examples = [project_by_slug[slug] for slug in s['examples'] if slug in project_by_slug]
    req_label = 'Request %s' % s['name']
    lname = s['name'].lower()
    wa_msg = 'Hello ZEBRACODE, I am interested in your %s service. I would like to know more about your services and pricing.' % s['name']
    if examples:
        examples_html = '<div class="proj-grid">%s</div>' % ''.join(project_card(p) for p in examples)
    else:
        examples_html = ('<div class="quote-empty">%s<div><h3>Published examples are on the way</h3><p>We have not published a case study for this service yet. '
                         'Send your requirements and we will explain how we would approach your project.</p></div>%s</div>' % (icon('spark'), btn('#request', 'Describe your project')))
    schema = [crumb_schema(c), faq_schema(s['faqs']),
              {'@context': 'https://schema.org', '@type': 'Service', 'name': s['name'], 'description': s['short'], 'url': '%s/services/%s/' % (SITE['url'], s['slug']),
               'provider': ORG_REF, 'areaServed': ['RW', 'Worldwide']}]
    body = (
        phero(crumb=crumbs(c), tag='Service', title=s['name'], lead=s['lead'], actions=btn('#request', '%s %s' % (req_label, icon('arrow'))) + wa_btn(wa_msg), vis=visual(s['visual'])) + '\n'
        + sec('<div class="split"><div>' + head('The service', 'What %s means' % lname) + ''.join('<p>%s</p>' % esc(p) for p in s['meaning']) + '</div>\n'
              + '<div class="callout">' + icon(s['icon']) + '<h3>Good to know</h3>' + li(s['benefits']) + '</div></div>') + '\n'
        + sec(head('The problems', 'What we help you solve') + '<div class="why-grid four">'
              + ''.join('<div class="why" data-reveal><h3>%s</h3><p>%s</p></div>' % (esc(p['t']), esc(p['d'])) for p in s['problems']) + '</div>', 'sec-soft') + '\n'
        + sec(head('What we offer', 'What is included') + '<div class="feat-grid">'
              + ''.join('<div class="feat" data-reveal><span class="svc-ic">%s</span><div><h3>%s</h3><p>%s</p></div></div>' % (icon('check'), esc(o['t']), esc(o['d'])) for o in s['offers']) + '</div>') + '\n'
        + sec(head('How we work', 'Our %s process' % lname) + steps(s['process']), 'sec-soft') + '\n'
        + sec(head('Examples', 'Relevant work') + examples_html) + '\n'
        + sec(head('FAQ', '%s: common questions' % s['name']) + faq(s['faqs']), 'sec-soft narrow') + '\n'
        + '<section class="sec sec-dark" id="request"><div class="wrap"><div class="req-grid"><div>'
        + head('Get started', req_label, 'Fill in the short form and we will reply %s. Pricing depends on your requirements, so describe what you need and we will confirm a quote.' % SITE['reply']) + '\n'
        + inquiry_form('svcForm', 'service', SERVICE_OPTIONS, s['name'], page_name='/services/%s/' % s['slug'], submit=req_label) + '</div>' + contact_aside(wa_msg) + '</div></div></section>\n'
        + sec(head('Related', 'You may also need') + '<div class="svc-grid three">' + ''.join(service_card(x) for x in near) + '</div>'))
    return page(s.get('seoTitle') or s['name'], s.get('seoDesc') or trim_desc('%s %s' % (s['short'], s['lead'])), '/services/%s/' % s['slug'], body, schema)


# ============================================================ WORK
def work_index():
    c = [['/', 'Home'], ['/work/', 'Work']]
    filters = ''.join('<button type="button" class="chipbtn%s" data-filter="%s" aria-pressed="%s">%s</button>'
                      % (' on' if i == 0 else '', k['id'], 'true' if i == 0 else 'false', k['label']) for i, k in enumerate(CATEGORIES))
    legend = ''.join('<span><i class="badge badge-%s">%s</i> %s</span>' % (k, v['label'], v['note']) for k, v in KINDS.items() if k != 'client')
    if HAS_PRODUCTS:
        desc = 'ZEBRACODE projects: our own products and design concepts for websites, mobile apps and dashboards. Each item is labelled so you know what it is.'
    else:
        desc = 'ZEBRACODE projects: design concepts for websites, mobile apps and dashboards. Each item is labelled so you know what it is.'
    body = (
        phero(crumb=crumbs(c), tag='Portfolio', title='Our work', lead='Our own products and design concepts. We label every item honestly, and add real client projects here as they are approved for publishing.',
              actions=btn('/start-a-project/', 'Start a Project')) + '\n'
        + sec('<h2 class="sr-only">All projects</h2><div class="filter" role="group" aria-label="Filter projects">' + filters + '</div>\n'
              '<div class="legend">' + legend + '</div>\n'
              '<div class="proj-grid" id="projGrid">' + ''.join(project_card(p) for p in PROJECTS) + '</div><p class="empty-msg" id="emptyMsg" hidden>No projects in this category yet.</p>') + '\n'
        + cta_band('Want your project here next?', 'Tell us what you are building and we will help you plan it.', ['/start-a-project/', 'Start a Project'], ['/contact/', 'Contact us'], GENERAL_WA))
    return page('Our Work: Products & Design Concepts', desc, '/work/', body, [crumb_schema(c)])


def project_page(p):
    c = [['/', 'Home'], ['/work/', 'Work'], ['/work/%s/' % p['slug'], p['name']]]
    rel = [service_by_slug[s] for s in p['serviceSlugs'] if s in service_by_slug]  # a hidden service is left out
    link_btn = btn(p['link']['href'], '%s %s' % (p['link']['label'], icon('arrow')), ext=p['link']['href'].startswith('http')) if p.get('link') else ''
    hero_img = '<img class="proj-hero-img" src="/assets/previews/%s.webp" alt="%s" width="1076" height="808" decoding="async">' % (p['visual'], esc(p['alt']))
    concept_note = ' Interface shown is an illustrative design, not a live product.' if p['kind'] == 'concept' else ''
    if p.get('shot'):  # a real screenshot, not an illustration
        shot_head, caption = head('Screenshot', 'See it live'), 'Screenshot of the public website, December 2026.'
    else:
        shot_head = head('Design preview', 'Interface preview')
        caption = 'Illustrative interface preview created by ZEBRACODE%s' % ('. Real product screenshots will be added.' if p['kind'] == 'product' else '.')
    tech = (sec(head('Technology', 'Built with') + '<div class="tech">' + ''.join('<span>%s</span>' % esc(t) for t in p['tech']) + '</div><p class="small">%s</p>' % esc(p.get('techNote')))
            if p.get('tech') else '')
    outcomes = sec(head('Outcomes', 'Results') + li(p['outcomes'])) if p.get('outcomes') else ''
    body = (
        phero(crumb=crumbs(c), tag=p['category'], title=esc(p['name']), lead=esc(p['short']),
              actions=link_btn + btn('/start-a-project/', 'Start a similar project', 'btn-ghost-light'), vis=hero_img) + '\n'
        + sec('<div class="kind-note"><span class="badge badge-%s">%s</span> %s%s</div>\n' % (p['kind'], KIND_LABEL[p['kind']], KINDS[p['kind']]['note'], concept_note)
              + '<div class="split"><div>' + head('Overview', 'About this project') + '<p>%s</p></div><div>' % esc(p['overview']) + head('The problem', 'What it is solving') + '<p>%s</p></div></div>\n' % esc(p['problem'])
              + '<div class="split"><div>' + head('Our solution', 'How it works') + '<p>%s</p></div><div class="callout"><h3>Key features</h3>%s</div></div>' % (esc(p['solution']), li(p['features']))) + '\n'
        + sec(shot_head + '<figure class="shot"><img src="/assets/previews/%s.webp" alt="%s" width="1076" height="808" loading="lazy" decoding="async"><figcaption>%s</figcaption></figure>' % (p['visual'], esc(p['alt']), caption), 'sec-soft') + '\n'
        + tech + '\n' + outcomes + '\n'
        + sec(head('Related services', 'Services behind this work') + '<div class="svc-grid three">' + ''.join(service_card(x) for x in rel) + '</div>', 'sec-soft' if p.get('tech') else '') + '\n'
        + cta_band('Like what you see?', 'Tell us about your project and we will reply with honest next steps.', ['/start-a-project/', 'Start a Project'], ['/work/', 'Back to all work'],
                   'Hello ZEBRACODE, I saw your %s project and I would like to discuss something similar.' % p['name']))
    return page('%s: %s' % (p['name'], KIND_LABEL[p['kind']]), p['short'], '/work/%s/' % p['slug'], body, [crumb_schema(c)], og_image='/assets/previews/%s.png' % p['visual'])


# ============================================================ ACADEMY
ACADEMY_JS = '<script src="/assets/academy.js" defer></script>'  # fees, dates and added courses, from the dashboard
COURSE_FAQS = [
    {'q': 'When do courses start and how long are they?', 'a': 'Each course page shows its start date, duration and schedule once they are set for the next intake. Register and we will send you the details.'},
    {'q': 'How much do courses cost?', 'a': 'The fee is on each course page once it is set for the next intake. If you do not see one yet, ask us on WhatsApp or through the form.'},
    {'q': 'Do I need experience?', 'a': 'Each course page lists its requirements. Several courses start from the basics.'},
    {'q': 'Can my company send a team?', 'a': 'Yes. Tell us your goals and we will discuss training for your team.'},
]


def academy_home():
    c = [['/', 'Home'], ['/academy/', 'Academy']]
    why = why_cards([
        ('code', 'Practical, not just theory', 'Lessons centre on building working projects.'),
        ('users', 'Guidance from practitioners', 'Learn from people who design and build for clients.'),
        ('spark', 'Beginner friendly paths', 'Several courses start from the basics.'),
        ('chat', 'Someone to ask', 'Questions are welcome before, during and after a course.'),
    ])
    how = steps([{'t': 'Pick a course', 'd': 'Read the course page and see what you will learn.'}, {'t': 'Register', 'd': 'Fill in the form here or on the course page. It is the same one.'},
                 {'t': 'Pay the fee', 'd': 'Pay online or directly to our account. We confirm your place by email.'}, {'t': 'Start learning', 'd': 'Join the course and build as you learn.'}])
    body = (
        phero(crumb=crumbs(c), tag='ZEBRACODE Academy', title='Learn technology skills by building real things',
              lead='Practical courses for people building a career in tech and for teams that want to work smarter, taught by the team that builds websites and apps.',
              actions=btn('#register', 'Register for a course') + btn('/academy/courses/', 'Browse courses', 'btn-ghost-light'), vis=visual('learn')) + '\n'
        + sec(head('Why the Academy', 'Learning that leads to something you can show') + '<div class="why-grid">' + why + '</div>') + '\n'
        + sec(head('Courses', 'Choose your course') + '<div class="svc-grid" data-courses>' + ''.join(course_card(k) for k in COURSES) + '</div>', 'sec-soft') + '\n'
        + sec(head('How it works', 'From interest to first lesson') + how) + '\n'
        + sec(head('FAQ', 'Academy questions', '', True) + faq(COURSE_FAQS), 'sec-soft narrow') + '\n'
        + '<section class="sec sec-dark" id="register"><div class="wrap"><div class="req-grid"><div>'
        + head('Register', 'Register for a course', 'Choose your course and send your details to reserve your place. Not sure yet? Ask us in the same form.') + '\n'
        + course_form()
        + '</div>' + contact_aside('Hello ZEBRACODE, I am interested in ZEBRACODE Academy. Please send me course details.') + '</div></div></section>')
    return page('ZEBRACODE Academy: Technology Courses in Kigali', 'Practical technology courses from ZEBRACODE Academy: web development, mobile apps, UI/UX design, programming, digital marketing and AI for business.',
                '/academy/', body, [crumb_schema(c), faq_schema(COURSE_FAQS)], extra_js=ACADEMY_JS)


def courses_index():
    c = [['/', 'Home'], ['/academy/', 'Academy'], ['/academy/courses/', 'Courses']]
    body = (
        phero(crumb=crumbs(c), tag='ZEBRACODE Academy', title='All courses', lead='Practical courses. Open one to see what you will learn, who it is for and how to register.',
              actions=btn('/academy/#register', 'Register for a course')) + '\n'
        + sec('<h2 class="sr-only">All courses</h2><div class="svc-grid" data-courses>' + ''.join(course_card(k) for k in COURSES) + '</div>') + '\n'
        + cta_band('Not sure which course to pick?', 'Tell us your goal and we will suggest a starting point.', ['/academy/?course=help#register', 'Ask us'], None,
                   'Hello ZEBRACODE, I am interested in ZEBRACODE Academy. Please help me choose a course.'))
    return page('Technology Courses at Our Rwanda Academy', 'All ZEBRACODE Academy courses: Web Development, Mobile App Development, UI/UX Design, Programming, Digital Marketing and AI for Business.',
                '/academy/courses/', body, [crumb_schema(c)], extra_js=ACADEMY_JS)


def course_page(k):
    c = [['/', 'Home'], ['/academy/', 'Academy'], ['/academy/courses/', 'Courses'], ['/academy/courses/%s/' % k['slug'], k['name']]]
    wa_msg = 'Hello ZEBRACODE, I am interested in the %s course at ZEBRACODE Academy. Please send me details.' % k['name']
    others = [x for x in COURSES if x['slug'] != k['slug']][:3]
    suits = ([head('Who it is for', 'This course suits') + li(k['audience'], 'users')] if k['audience'] else []) + \
        ([head('Requirements', 'What you need') + li(k['requirements'])] if k['requirements'] else [])  # a dashboard course may have neither
    schema = [crumb_schema(c), {'@context': 'https://schema.org', '@type': 'Course', 'name': k['name'], 'description': k['intro'], 'url': '%s/academy/courses/%s/' % (SITE['url'], k['slug']),
                                'provider': ORG_REF}]
    body = (
        phero(crumb=crumbs(c), tag='Academy · %s' % k['level'], title=esc(k['name']), lead=esc(k['intro']),
              actions=btn('#register', 'Register') + wa_btn(wa_msg, 'Ask on WhatsApp'), vis=visual(k.get('visual', 'learn'))) + '\n'
        + sec('<div class="split">' + ('<div>' + head('What you will learn', 'Course content') + li(k['learn']) + '</div>' if k['learn'] else '') + '\n'
              '<div class="callout"><h3>Course details</h3><dl class="dl"><dt>Level</dt><dd>%s</dd><dt>Fee</dt><dd data-cf="price">Confirmed on registration</dd><dt>Starts</dt><dd data-cf="start_date">To be confirmed</dd><dt>Duration</dt><dd data-cf="duration">To be confirmed per intake</dd><dt>Schedule</dt><dd data-cf="schedule">Confirmed on registration</dd><dt>Format</dt><dd data-cf="format">Confirmed on registration</dd></dl></div></div>' % esc(k['level'])) + '\n'
        + (sec('<div class="split">' + ''.join('<div>' + x + '</div>' for x in suits) + '</div>', 'sec-soft') + '\n' if suits else '')
        + '<section class="sec sec-dark" id="register"><div class="wrap"><div class="req-grid"><div>'
        + head('Register', 'Register' if k.get('custom') else 'Register for %s' % esc(k['name']), 'Send your details to reserve your place.') + '\n'
        + course_form(k)
        + '</div>' + contact_aside(wa_msg) + '</div></div></section>\n'
        + sec(head('More courses', 'Keep exploring') + '<div class="svc-grid three">' + ''.join(course_card(x) for x in others) + '</div>'))
    return page(k.get('seoTitle') or '%s Course' % k['name'], k.get('seoDesc') or trim_desc('%s %s' % (k['short'], k['intro'])), '/academy/courses/%s/' % k['slug'], body, schema, extra_js=ACADEMY_JS)


# ============================================================ SWIFTMARKET + PRICING
PLANS = [
    {'name': 'Free', 'monthly': '$0', 'annual': '$0', 'per': 'forever', 'items': ['Store setup', 'Up to 10 products', 'Basic order management', 'Community support'], 'cta': 'Start Free', 'ghost': True},
    {'name': 'Basic', 'monthly': '$19', 'annual': '$16', 'per': 'per month', 'items': ['Unlimited products', 'Customer & order management', 'Payment integration', 'Email support'], 'cta': 'Start Free Trial', 'hi': True},
    {'name': 'Pro', 'monthly': '$49', 'annual': '$42', 'per': 'per month', 'items': ['Everything in Basic', 'Analytics & reporting', 'Marketing tools', 'Priority support'], 'cta': 'Start Free Trial', 'ghost': True},
]


def plans_html():
    cards = []
    for p in PLANS:
        billed = '<span class="pa" hidden> · billed annually</span>' if p['name'] != 'Free' else ''
        cards.append('<div class="plan%s" data-reveal><h3>%s</h3><div class="price"><span class="pm">%s</span><span class="pa" hidden>%s</span></div><p class="per">%s%s</p>%s<a class="btn %s" href="/contact/?service=SwiftMarket&plan=%s">%s</a></div>'
                     % (' hi' if p.get('hi') else '', p['name'], p['monthly'], p['annual'], p['per'], billed, li(p['items']), 'btn-solid' if p.get('hi') else 'btn-ghost', enc(p['name']), p['cta']))
    return ('<div class="toggle" role="group" aria-label="Billing period"><button type="button" class="on" data-billing="monthly" aria-pressed="true">Monthly</button><button type="button" data-billing="annual" aria-pressed="false">Annual · save 15%</button></div>\n'
            '<div class="plan-grid">' + ''.join(cards) + '</div>\n'
            '<p class="small center">Annual billing is shown at the discounted monthly equivalent. Paid plans include a trial period before you are billed.</p>')


SM_FAQS = [
    {'q': 'How does SwiftMarket work?', 'a': 'SwiftMarket is a hosted platform. Sign up, set up your store, and start managing products and orders without separate hosting.'},
    {'q': 'Do you offer free trials?', 'a': 'Yes. SwiftMarket has a Free plan, and paid plans include a trial period before you are billed.'},
    {'q': 'What is the difference between monthly and annual billing?', 'a': 'Monthly billing is charged every month. Annual billing saves 15% compared with paying monthly.'},
    {'q': 'Can I switch plans later?', 'a': 'Yes. You can switch as your store grows.'},
    {'q': 'How do I get started?', 'a': 'Use Start Free or Start Free Trial and send the short form. We will help you get set up.'},
]


def swiftmarket_page():
    c = [['/', 'Home'], ['/swiftmarket/', 'SwiftMarket']]
    feats = feat_cards([('Store management', 'Set up and run your store from one dashboard.'), ('Products', 'Add and organise what you sell.'), ('Orders', 'Track orders from placement to completion.'),
                        ('Payments', 'Take payments from your customers.'), ('Analytics', 'See how your store is performing.'), ('Customer storefront', 'A storefront your shoppers use to browse and buy.')])
    schema = [crumb_schema(c), faq_schema(SM_FAQS),
              {'@context': 'https://schema.org', '@type': 'SoftwareApplication', 'name': 'SwiftMarket', 'applicationCategory': 'BusinessApplication', 'publisher': {'@type': 'Organization', 'name': 'ZEBRACODE'},
               'offers': [{'@type': 'Offer', 'name': 'Free', 'price': '0', 'priceCurrency': 'USD'}, {'@type': 'Offer', 'name': 'Basic', 'price': '19', 'priceCurrency': 'USD'}, {'@type': 'Offer', 'name': 'Pro', 'price': '49', 'priceCurrency': 'USD'}]}]
    body = (
        phero(crumb=crumbs(c), tag='Flagship product', title='SwiftMarket', lead='Launch your online store without starting from zero. Manage your store, products, orders and payments from one place.',
              actions=btn('/contact/?service=SwiftMarket&plan=Free', 'Start Free %s' % icon('arrow')) + btn('#swiftmarket-plans', 'See plans', 'btn-ghost-light'),
              vis='<img class="proj-hero-img" src="/assets/previews/swiftmarket-dashboard.webp" alt="Illustrative preview of the SwiftMarket merchant dashboard" width="1076" height="808" decoding="async">') + '\n'
        + sec(head('What it does', 'Everything you need to run an online store') + '<div class="feat-grid">' + feats + '</div>') + '\n'
        + sec(head('Getting started', 'Three steps') + steps([{'t': 'Sign up', 'd': 'Choose a plan, or start free.'}, {'t': 'Set up your store', 'd': 'Add your details and products.'},
                                                              {'t': 'Start selling', 'd': 'Manage products and orders without separate hosting.'}]), 'sec-soft') + '\n'
        + sec('<div id="swiftmarket-plans" class="anchor"></div>' + head('Plans', 'Simple plans that grow with your store', 'Switch anytime.') + plans_html()) + '\n'
        + sec(head('FAQ', 'SwiftMarket questions', '', True) + faq(SM_FAQS), 'sec-soft narrow') + '\n'
        + cta_band('Ready to open your store?', 'Tell us you want to get started and we will help you set up.', ['/contact/?service=SwiftMarket&plan=Free', 'Start Free'],
                   ['/contact/?service=SwiftMarket&plan=Basic', 'Start a Free Trial'], 'Hello ZEBRACODE, I am interested in SwiftMarket. I would like to know more about the plans.'))
    return page('SwiftMarket: Launch Your Online Store', 'SwiftMarket by ZEBRACODE: a hosted platform for store management, products, orders, payments and analytics. Free, Basic and Pro plans.',
                '/swiftmarket/', body, schema)


PRICING_FAQS = [
    {'q': 'Why don’t you list prices for services?', 'a': 'Every project is different. Cost depends on scope, features, design complexity and timeline, so we confirm a quote after reviewing your requirements.'},
    {'q': 'How do I get a quote?', 'a': 'Describe your project through the request form or WhatsApp. We reply with questions or a confirmed quote.'},
] + ([{'q': 'What do SwiftMarket plans cost?', 'a': 'Free is $0, Basic is $19 per month and Pro is $49 per month. Annual billing saves 15%.'}] if SM else []) + [
    {'q': 'Is the estimate in the Start a Project wizard a quote?', 'a': 'No. It is an automatic estimate based on your answers. The final price is confirmed after our team reviews your requirements.'},
]


def pricing_page():
    c = [['/', 'Home'], ['/pricing/', 'Pricing']]
    if SM:
        desc = 'ZEBRACODE service pricing depends on your requirements: request a quote. SwiftMarket plans: Free, Basic $19/month and Pro $49/month, with annual billing.'
        lead = 'Services are priced to your project. Our SwiftMarket product has fixed plans.'
    else:
        desc = 'ZEBRACODE service pricing depends on your requirements. Request a quote and we confirm a clear price and timeline after reviewing your project.'
        lead = 'Services are priced to your project.'
    cards = ''.join('<a class="svc-card" href="/services/%s/#request"><span class="svc-ic">%s</span><h3>%s</h3><span class="more">Request a quote %s</span></a>' % (s['slug'], icon(s['icon']), s['name'], icon('arrow')) for s in SERVICES[:6])
    sm = sec('<div id="swiftmarket-plans" class="anchor"></div>' + head('Product', 'SwiftMarket plans', 'Free, Basic and Pro. Switch anytime.') + plans_html(), 'sec-soft') if SM else ''
    body = (
        phero(crumb=crumbs(c), tag='Pricing', title='Clear pricing, honest quotes', lead=lead, actions=btn('/start-a-project/', 'Request a Quote') + wa_btn('Hello ZEBRACODE, I would like a quotation for my project.', 'Ask on WhatsApp')) + '\n'
        + sec(head('Services', 'How quotes work', 'We do not guess a price from a headline. We listen, then quote.')
              + steps([{'t': 'Tell us what you need', 'd': 'Use the request form or WhatsApp.'}, {'t': 'We review', 'd': 'We read your requirements and ask any questions.'}, {'t': 'You get a quote', 'd': 'A confirmed price and timeline, in writing.'}])
              + '\n<div class="svc-grid three tight">' + cards + '</div>\n<p class="center-cta">' + btn('/services/', 'All services') + '</p>') + '\n'
        + sec(head('After launch', 'Monthly website care', 'Hosting, updates, backups and support for your website, for one monthly price.')
              + '<p>' + btn('/care-plans/', 'See care plans') + '</p>', '' if SM else 'sec-soft') + '\n'
        + sm + '\n'
        + sec(head('FAQ', 'Pricing questions', '', True) + faq(PRICING_FAQS), 'narrow') + '\n'
        + cta_band('Ready for a quote?', 'Tell us about your project and we will come back with a clear price.', ['/start-a-project/', 'Request a Quote'], None, 'Hello ZEBRACODE, I would like a quotation for my project.'))
    return page('Website, App & Software Pricing in Rwanda', desc, '/pricing/', body, [crumb_schema(c), faq_schema(PRICING_FAQS)])


# ============================================================ CARE PLANS
CARE_FAQS = [
    {'q': 'Can you look after a website you did not build?', 'a': 'Often, yes. Send us the address of your website and we check how it is built before we agree on a plan.'},
    {'q': 'What if I need more than my plan covers?', 'a': 'Tell us what you need. Larger changes, such as new features, get their own quote before we start.'},
    {'q': 'How do I start?', 'a': 'Send the form on this page. We reply with questions or a written confirmation of your plan and its monthly price. You do not pay anything on this page.'},
]


def care_plans_page():
    """The plans themselves are edited in the dashboard and added by assets/care-plans.js."""
    c = [['/', 'Home'], ['/care-plans/', 'Care Plans']]
    wa_msg = 'Hello ZEBRACODE, I would like a monthly care plan for my website.'
    covers = why_cards([('globe', 'Hosting', 'A home for your website, set up and watched by us.'), ('shield', 'Updates and security', 'Software kept up to date, so known problems get fixed.'),
                        ('flow', 'Backups', 'Copies of your website, so it can be restored if something goes wrong.'), ('pen', 'Content changes', 'New prices, photos or text, without touching any code.'),
                        ('chat', 'Support', 'People in Kigali who know your website and answer you.'), ('clock', 'Monitoring', 'We check that your website is online.')])
    schema = [crumb_schema(c), faq_schema(CARE_FAQS),
              {'@context': 'https://schema.org', '@type': 'Service', 'name': 'Website care plans', 'serviceType': 'Website maintenance', 'description': 'Monthly plans for website hosting, updates, backups and support.',
               'provider': {'@id': SITE['url'] + '/#organization'}, 'areaServed': ['RW', 'Worldwide']}]
    body = (
        phero(crumb=crumbs(c), tag='Care plans', title='Monthly website care plans', lead='We look after your website every month, so you can look after your business.',
              actions=btn('#plans', 'See the plans') + wa_btn(wa_msg, 'Ask on WhatsApp')) + '\n'
        + '<section class="sec" id="plans"><div class="wrap">' + head('Plans', 'Choose your plan', 'Each plan has one monthly price.')
        + '<div id="carePlans" data-loading aria-live="polite"><template>' + icon('check') + '</template><div class="quote-empty">' + icon('spark')
        + '<div><h3>Tell us about your website</h3><p>We will suggest the right care plan and confirm its monthly price in writing.</p></div>' + btn('#request', 'Ask for a plan') + '</div></div></div></section>\n'
        + sec(head('What care means', 'What a care plan can cover', 'How much of each you get depends on the plan.') + '<div class="why-grid">' + covers + '</div>', 'sec-soft') + '\n'
        + sec(head('FAQ', 'Care plan questions', '', True) + faq(CARE_FAQS), 'narrow') + '\n'
        + '<section class="sec sec-dark" id="request"><div class="wrap"><div class="req-grid"><div>'
        + head('Get started', 'Ask for a care plan', 'Fill in the short form and we will reply %s.' % SITE['reply']) + '\n'
        + inquiry_form('careForm', 'service', ['Website care plan'], 'Website care plan', select_label='Plan', msg_label='About your website',
                       msg_placeholder='Your website address and what you need help with…', optional=False, page_name='/care-plans/', submit='Send request')
        + '</div>' + contact_aside(wa_msg) + '</div></div></section>')
    return page('Website Maintenance & Care Plans in Rwanda', 'Monthly website care plans from ZEBRACODE in Kigali: hosting, security updates, backups, content changes and support for your website.',
                '/care-plans/', body, schema, extra_js='\n<script src="/assets/care-plans.js" defer></script>')


# ============================================================ ABOUT / CONTACT / START
def about_page():
    c = [['/', 'Home'], ['/about/', 'About']]
    values = why_cards([('pen', 'Creativity with purpose', 'Ideas that make the product better, not just different.'), ('shield', 'Reliability', 'We say what we will do, and do it.'),
                        ('users', 'People first', 'We build for the people who will use the product.'), ('chat', 'Honest communication', 'Clear updates, realistic promises, no jargon walls.'),
                        ('cap', 'Always learning', 'We teach what we know and keep improving.'), ('heart', 'Care', 'We treat your project as if it were our own.')])
    different = ['Design, development, training and support under one roof', 'Honest scoping and quotes confirmed after we understand your needs'] \
        + (['A product of our own (SwiftMarket) that we build and maintain'] if SM else []) + ['Training through ZEBRACODE Academy so your team can keep going', 'Clear, regular communication']
    team = ''.join('<div class="member" data-reveal><span class="avatar">%s</span><h3>%s</h3><p>%s</p></div>'
                   % (m['initials'], ('<a href="%s" target="_blank" rel="noopener me">%s <span aria-hidden="true">↗</span></a>' % (m['url'], m['name'])) if m.get('url') else m['name'], m['role']) for m in SITE['team'])
    body = (
        phero(crumb=crumbs(c), tag='About us', title='Technology, creativity and learning in one team',
              lead='ZEBRACODE is a technology and digital solutions company based in Kigali, Rwanda, building for clients in Rwanda and around the world.',
              actions=btn('/start-a-project/', 'Start a Project') + btn('/contact/', 'Contact us', 'btn-ghost-light')) + '\n'
        + sec('<div class="split"><div>' + head('Who we are', 'Our story')
              + '<p>ZEBRACODE designs and builds websites, mobile and web applications and software products. Alongside client work we run ZEBRACODE Academy, help organisations adopt AI, and help students find schools and scholarships worldwide, and support people with visa applications and flight bookings.</p>'
              '<p>We believe technology is powerful, and design makes it human. Keeping both under one roof means nothing gets lost between the idea and the build.</p></div>\n'
              '<div class="callout"><h3>At a glance</h3><dl class="dl"><dt>Based in</dt><dd>%s</dd><dt>Works with</dt><dd>Clients in Rwanda and worldwide, remotely by default</dd><dt>Services</dt><dd>%d, from development and design to training, travel and visas</dd><dt>Reply time</dt><dd>%s</dd></dl></div></div>'
              % (SITE['address'], len(SERVICES), SITE['reply'])) + '\n'
        + sec('<div class="split"><div class="vm" data-reveal><span class="svc-ic">' + icon('spark') + '</span><h3>Our mission</h3><p>To help businesses and individuals use technology with confidence by building digital products that work, and sharing the skills to grow with them.</p></div>\n'
              '<div class="vm" data-reveal><span class="svc-ic">' + icon('globe') + '</span><h3>Our vision</h3><p>To be a trusted technology partner from Kigali that clients and learners can rely on, wherever they are.</p></div></div>', 'sec-soft') + '\n'
        + sec(head('Core values', 'What guides our work') + '<div class="why-grid">' + values + '</div>') + '\n'
        + sec(head('What makes us different', 'One team, from idea to training') + li(different), 'sec-soft') + '\n'
        + sec(head('Capabilities', 'What we can do for you') + '<div class="svc-grid">' + ''.join(service_card(s) for s in SERVICES) + '</div>') + '\n'
        + sec(head('How we work', 'Our approach') + steps(PROCESS6), 'sec-soft') + '\n'
        + sec(head('The team', 'Meet the people behind ZEBRACODE') + '<div class="team">' + team + '</div>') + '\n'
        + cta_band('Let’s work together', 'Tell us what you are planning. We would like to hear about it.', ['/start-a-project/', 'Start a Project'], ['/contact/', 'Contact us'], GENERAL_WA))
    return page('About Us: Technology Company in Kigali', 'ZEBRACODE is a Kigali-based company combining technology, creativity, education and digital business solutions. Meet the team and our approach.',
                '/about/', body, [crumb_schema(c), org_schema()])


def contact_page():
    c = [['/', 'Home'], ['/contact/', 'Contact']]
    body = (
        phero(crumb=crumbs(c), tag='Get in touch', title='Let’s talk', lead='Send a message, email us or chat on WhatsApp. We usually reply %s.' % SITE['reply']) + '\n'
        '<section class="sec sec-contact"><div class="wrap"><div class="req-grid light"><div>' + head('Message us', 'Send us a message')
        + inquiry_form('ctForm', 'contact', SERVICE_OPTIONS, select_label='What are you interested in?', msg_label='Message', msg_placeholder='Tell us a bit about what you need…', page_name='/contact/', submit='Send message')
        + '</div>' + contact_aside(GENERAL_WA) + '</div></div></section>')
    return page('Contact Us in Kigali, Rwanda', 'Contact ZEBRACODE in Kigali, Rwanda by form, email, phone or WhatsApp. We reply within one business day.', '/contact/', body, [crumb_schema(c)])


def call_page():
    c = [['/', 'Home'], ['/book-a-call/', 'Book a free call']]
    body = (
        phero(crumb=crumbs(c), tag='Free call', title='Book a free call with our team', lead='Choose a day and time that suits you. We call you for up to 30 minutes to hear what you need and suggest next steps.') + '\n'
        '<section class="sec sec-contact"><div class="wrap"><div class="req-grid light"><div>' + head('Free call', 'Choose a day and time') + booking_form()
        + '</div>' + contact_aside('Hello ZEBRACODE, I would like to book a free call.', call=False) + '</div></div></section>')
    return page('Book a Free Call About Your Project', 'Book a free call with ZEBRACODE in Kigali. Pick a day and time in the calendar and we call you by phone or WhatsApp to talk about your project.',
                '/book-a-call/', body, [crumb_schema(c)], extra_js='\n<script src="/assets/booking.js" defer></script>')


def start_page():
    c = [['/', 'Home'], ['/start-a-project/', 'Start a Project']]
    body = (
        phero(crumb=crumbs(c), tag='Start a project', title='Tell us what you want to build', lead='Send a short request, or try the guided estimate for a starting point. Either way we reply %s.' % SITE['reply']) + '\n'
        '<section class="sec"><div class="wrap"><div class="req-grid light"><div>' + head('Quick request', 'Send a project request')
        + inquiry_form('spForm', 'service', SERVICE_OPTIONS, 'New project (not sure which service)', page_name='/start-a-project/', submit='Send project request')
        + '</div>' + contact_aside('Hello ZEBRACODE, I would like to start a project.') + '</div></div></section>\n'
        '<section class="sec sec-soft" id="estimate"><div class="wrap">'
        + head('Optional', 'Want a starting estimate first?', 'Answer four quick questions. The result is an automatic estimate, not a quote. We confirm your final price after reviewing the details.') + '\n'
        '<div class="quote-panel"><div class="qtop"><strong id="stepLabel" aria-live="polite">Step 1 of 4</strong><div class="qsteps"><span class="active" data-s="1"></span><span data-s="2"></span><span data-s="3"></span><span data-s="4"></span></div></div>\n'
        '<div class="qbody" id="quoteBody" data-clarity-mask="true"></div><div class="qbottom"><button class="btn btn-ghost btn-sm" id="backBtn" type="button" style="visibility:hidden">Back</button><button class="btn btn-solid btn-sm" id="nextBtn" type="button">Continue</button></div></div></div></section>')
    return page('Start a Project & Request a Quote', 'Start a project with ZEBRACODE: send a short request or try the guided estimate. We reply within one business day.', '/start-a-project/', body, [crumb_schema(c)],
                extra_js='\n<script src="/assets/wizard.js" defer></script>')


# ============================================================ LEGAL (the terms are still a draft: needs review by a qualified lawyer)
def _legal(title, path, intro, sections, updated, draft=False):
    c = [['/', 'Home'], [path, title]]
    parts = []
    for h2, paras in sections:
        parts.append('<h2>%s</h2>%s' % (h2, ''.join(p if p.startswith('<') else '<p>%s</p>' % p for p in paras)))
    body = (phero(crumb=crumbs(c), tag='Legal', title=title, lead=intro) + '\n'
            '<section class="sec"><div class="wrap narrow prose"><p class="small draft">Last updated: %s.%s</p>%s</div></section>'
            % (updated, ' This document is a plain-language draft and should be reviewed by a qualified legal adviser before being relied on.' if draft else '', ''.join(parts)))
    return page(title, ('%s for the ZEBRACODE website. %s' % (title, intro))[:165], path, body, [crumb_schema(c)])


# Keep this in step with what the site really does: api/_lib/inquiry.py (what is stored), notify.py, ticket_emails.py and telegram.py
# (who receives it), assets/site.js (what loads after Accept) and the tags published in Google Tag Manager.
def privacy_page():
    mail = '<a href="mailto:%s">%s</a>' % (SITE['email'], SITE['email'])
    return _legal('Privacy Policy', '/privacy/', 'How ZEBRACODE collects, uses and protects personal information on this website.', [
        ['Who we are', ['ZEBRACODE is a technology and digital solutions company based at %s. Contact: %s.' % (SITE['address'], mail)]],
        ['Information we collect', ['When you use a form on this site we collect what you type: your name, email address, phone or WhatsApp number, company, the service or course you are interested in, your message, and optional budget and timeline.',
                                    'The project estimate form also sends us your country if you give it, the type, size and timeline of your project, and the estimate you were shown.',
                                    'When you book a free call we also keep the day and time you choose, so that we can call you.',
                                    'We also note the page you sent the form from and the page of our website that led you to it, so that we know which pages are useful. This uses no cookies.',
                                    'To protect the forms from abuse we also keep a one-way hashed version of your IP address (not the address itself) and your browser type.',
                                    'If you sign up for our newsletter we keep your email address, your language, the page you signed up on and the dates you signed up, confirmed or unsubscribed.',
                                    'If you message us on WhatsApp or email, that communication happens on those services under their own policies.']],
        ['How we use it', ['To reply to your request, prepare quotes, provide services or course information, and keep a record of enquiries. We do not sell your personal information.',
                           'We send the newsletter only after you confirm your address by email. Every newsletter has an unsubscribe link, and you can also ask us to remove you.']],
        ['Where it is stored and who processes it', ['Enquiries are stored in a database hosted by our infrastructure providers (including Vercel and Neon). The site uses a video player from Cloudinary, which may receive your IP address when that resource loads.',
                                                     'Emails about your request, including a copy of your message, are sent through our email provider, Resend.',
                                                     'Newsletter addresses are kept in the same database. The confirmation email and the newsletters are sent through Resend.',
                                                     'Our team is alerted about new requests through Telegram, which receives your name, the service you asked about and, if you book a call, its day and time.',
                                                     'If you book a free call, your name, email address, phone number and the time of the call may also be kept in Cal.com, the scheduling service we use, which may email you about the booking.',
                                                     'If you pay for a course online, we keep a record of the course, the fee and the payment status. Your name, email address, phone number and the amount go to our payment provider, Flutterwave, which collects your card or mobile money details on its own page. We never see or store your card number.',
                                                     'These providers may store or process data on servers outside Rwanda.']],
        ['Analytics', ['If you accept analytics, we load Microsoft Clarity and Google Tag Manager. Google Tag Manager is a tool that loads other tools, and we use it to load Google Analytics.',
                       'Microsoft Clarity records how you use the site (pages viewed, clicks, scrolling and the type of device) so we can improve it. Text you type into our forms is hidden from these recordings.',
                       'Google Analytics measures visits: the pages you view, how you reached us, scrolling, downloads, clicks on links to other sites, use of our forms, your type of device and your approximate location.',
                       'Google’s tag may also detect an email address, phone number, name or postal address on our pages, including one you enter in a form. It turns these details into a hashed code before sending them, and Google can match that code with other data it holds.',
                       '<p>Microsoft and Google handle this data under their own policies: <a href="https://www.microsoft.com/privacy/privacystatement" target="_blank" rel="noopener">Microsoft Privacy Statement</a> · <a href="https://policies.google.com/privacy" target="_blank" rel="noopener">Google Privacy Policy</a></p>',
                       'We also count visits ourselves, without cookies and without storing anything on your device. For each page you open we keep the page, the time, the website that led you to us, your country and city (estimated from your IP address), your type of device and your browser.',
                       'We do not keep your IP address for this count. It is turned into a code that changes every day, so we cannot follow you from one day to the next.',
                       'We do the same on our learning platform, academy.zebracode.app, where we also note whether a student is signed in, but not which student.',
                       'This website does not count you if you click Decline on the cookie banner. Neither website counts you if your browser sends the Global Privacy Control signal.']],
        ['How long we keep it', ['We keep enquiries for as long as needed to respond and manage the relationship, then delete or anonymise them. You can ask us to delete your data at any time.',
                               'We keep newsletter addresses until you unsubscribe, and then only to make sure we do not write to you again. Addresses that are never confirmed are deleted after about 30 days.',
                               'We delete our own records of visits after 90 days. Backup copies can hold them for up to 30 days more.']],
        ['Your rights', ['You may ask to see, correct or delete the personal information we hold about you by emailing %s. We handle personal data in line with applicable Rwandan data protection law.' % mail]],
        ['Cookies', ['We use analytics cookies only if you click Accept on the cookie banner. If you decline, Microsoft Clarity, Google Tag Manager and Google Analytics do not load.',
                     'Google Analytics sets _ga and a second cookie that starts with _ga_. They tell visitors apart and last up to two years.',
                     'Microsoft Clarity sets _clck and _clsk to recognise your browser and link the pages of one visit. Microsoft may also set its own cookies, such as MUID, which it uses across its sites for purposes that include advertising.',
                     'You can change your choice at any time with the Cookie settings link at the bottom of every page. Cookies that are already set stay until they expire or you clear them in your browser. Your browser also stores your choice so we do not ask again.',
                     'When you register for a course, your browser keeps the reference of your payment, so that the course page can take you to our learning platform instead of asking you to register again. If you are signed in there, the course page also asks it which courses you have.',
                     'We do not show adverts on this site. Third-party content such as the video player may set its own technical cookies.']],
        ['Changes', ['We may update this policy and will change the date above when we do.']],
    ], '2027-01-01')


def terms_page():
    mail = '<a href="mailto:%s">%s</a>' % (SITE['email'], SITE['email'])
    sections = [
        ['Using this website', ['You may use this website for lawful purposes. Content, branding and design belong to ZEBRACODE unless stated otherwise. Do not copy or misuse it.']],
        ['Quotes and services', ['Information on this website is general. Prices, timelines and deliverables for services are confirmed in a written quote or agreement. Automatic estimates on this site are not quotes.']],
        ['Study abroad, scholarship, visa and travel services', ['We assist with school and scholarship searches, applications, documents, visa guidance and flight bookings. We are not a government agency or an embassy. We do not guarantee admission, scholarships, visas or particular fares; decisions belong to schools, scholarship providers, immigration authorities and airlines, and their rules apply.']],
        ['Academy', ['Course dates, fees and formats are confirmed on registration and may change between intakes.']],
    ]
    if SM:
        sections.append(['SwiftMarket', ['SwiftMarket plans, features and pricing are as shown on the SwiftMarket and Pricing pages and may change. Paid plan terms, including trial and billing, are confirmed when you sign up.']])
    sections += [
        ['Intellectual property', ['Ownership of work we create for you is agreed in writing before work starts. We may refer to completed work in our portfolio only with your permission.']],
        ['Liability', ['We take care to keep this website accurate, but provide it as-is. To the extent permitted by law, ZEBRACODE is not liable for losses arising from using the website. Nothing limits liability that cannot lawfully be limited.']],
        ['Governing law', ['These terms are governed by the laws of the Republic of Rwanda.']],
        ['Contact', ['Questions: %s.' % mail]],
    ]
    return _legal('Terms of Service', '/terms/', 'The terms that apply when you use the ZEBRACODE website and request our services.', sections, '2026-12-06', draft=True)


def not_found():
    body = ('<section class="phero notfound"><div class="hero-grain" aria-hidden="true"></div><div class="wrap"><p class="eyebrow"><span class="stripe"></span>Error 404</p><h1>That page doesn’t exist</h1>'
            '<p class="lede">It may have moved. Try one of these instead.</p><div class="hero-ctas">' + btn('/', 'Go home') + btn('/services/', 'Our services', 'btn-ghost-light') + btn('/contact/', 'Contact us', 'btn-ghost-light') + '</div></div></section>')
    return page('Page not found', 'The page you are looking for does not exist on the ZEBRACODE website. Use the links to get back to our services, work or contact page.', '/404.html', body, noindex=True)


# ============================================================ INSIGHTS (blog)
_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def fmt_date(d):
    dt = datetime.date.fromisoformat(d)
    return '%d %s %d' % (dt.day, _MONTHS[dt.month - 1], dt.year)


def post_card(p):
    return ('<a class="svc-card" href="/insights/%s/" data-reveal><span class="svc-ic">%s</span><h3>%s</h3><p>%s</p><span class="more">Read article · %s min</span></a>'
            % (p['slug'], icon('doc'), esc(p['title']), esc(p['desc']), p['readMins']))


def insights_index():
    c = [['/', 'Home'], ['/insights/', 'Insights']]
    schema = [crumb_schema(c), {'@context': 'https://schema.org', '@type': 'Blog', 'name': 'ZEBRACODE Insights', 'url': SITE['url'] + '/insights/', 'publisher': {'@id': SITE['url'] + '/#organization'}}]
    body = (
        phero(crumb=crumbs(c), tag='Insights', title='Guides for growing your business online', lead='Plain-language advice on websites, apps, design and getting found on Google, written for business owners in Rwanda.',
              actions=btn('/start-a-project/', 'Start a Project') + wa_btn(GENERAL_WA, 'Ask on WhatsApp')) + '\n'
        + sec('<h2 class="sr-only">All articles</h2><div class="svc-grid">' + ''.join(post_card(p) for p in POSTS) + '</div>') + '\n'
        + cta_band('Have a question we have not answered?', 'Tell us what you are working on and we will point you in the right direction.', ['/contact/', 'Talk to us'], None, GENERAL_WA))
    return page('Insights: Websites, Apps and Digital Growth', 'Practical guides from ZEBRACODE in Kigali for business owners in Rwanda: websites, apps, design and getting found online.', '/insights/', body, schema)


def post_page(p):
    c = [['/', 'Home'], ['/insights/', 'Insights'], ['/insights/%s/' % p['slug'], p['title']]]
    rel = [service_by_slug[s] for s in p['related'] if s in service_by_slug]
    parts = []
    for s in p['sections']:
        lst = '<ul>%s</ul>' % ''.join('<li>%s</li>' % esc(x) for x in s['list']) if s.get('list') else ''
        parts.append('<h2>%s</h2>%s%s' % (esc(s['h']), ''.join('<p>%s</p>' % esc(t) for t in s['p']), lst))
    sources = ('<h2>Sources</h2><ul>%s</ul>' % ''.join('<li><a href="%s" target="_blank" rel="noopener">%s</a></li>' % (esc(u), esc(t)) for t, u in p['sources'])) if p.get('sources') else ''
    schema = [crumb_schema(c), {'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': p['title'], 'description': p['desc'], 'datePublished': p['date'], 'dateModified': p['date'],
                                'mainEntityOfPage': '%s/insights/%s/' % (SITE['url'], p['slug']), 'image': SITE['url'] + og_for('/insights/%s/' % p['slug']), 'author': ORG_REF,
                                'publisher': ORG_REF, 'inLanguage': 'en'}]
    related = sec(head('Related services', 'How we can help') + '<div class="svc-grid three">' + ''.join(service_card(x) for x in rel) + '</div>', 'sec-soft') if rel else ''
    body = (
        phero(crumb=crumbs(c), tag='Insights', title=esc(p['title']), lead=esc(p['intro'])) + '\n'
        '<section class="sec"><div class="wrap narrow prose"><p class="small">Published %s · %s min read · ZEBRACODE team</p>%s%s</div></section>\n' % (fmt_date(p['date']), p['readMins'], ''.join(parts), sources)
        + related + '\n'
        + cta_band('Ready to start your project?', 'Tell us about your business and we will reply within one business day.', ['/start-a-project/', 'Start a Project'], None, GENERAL_WA))
    return page(p.get('seoTitle') or p['title'], p['desc'], '/insights/%s/' % p['slug'], body, schema, published=p['date'])


# ============================================================ RWANDA SEARCH PAGES
def local_page(l):
    c = [['/', 'Home'], ['/%s/' % l['slug'], l['title']]]
    svc = service_by_slug[l['service']]
    alt = None if l.get('alt') == 'swiftmarket' else service_by_slug.get(l.get('alt'))
    msg = 'Hello ZEBRACODE, I found your %s page and I would like to discuss my project.' % l['title']
    others = [x for x in LOCAL if x['slug'] != l['slug']]
    if l.get('alt') == 'swiftmarket':
        extra = '<br><a href="/swiftmarket/">SwiftMarket →</a>'
    elif alt:
        extra = '<br><a href="/services/%s/">%s →</a>' % (alt['slug'], esc(alt['name']))
    else:
        extra = ''
    schema = [crumb_schema(c), faq_schema(l['faqs']),
              {'@context': 'https://schema.org', '@type': 'Service', 'name': l['title'], 'description': l['desc'], 'serviceType': svc['name'], 'url': '%s/%s/' % (SITE['url'], l['slug']), 'provider': ORG_REF,
               'areaServed': {'@type': 'Country', 'name': 'Rwanda'}}]
    body = (
        phero(crumb=crumbs(c), tag='Kigali, Rwanda', title=esc(l['h1']), lead=esc(l['lead']), actions=btn('#request', 'Get a quote %s' % icon('arrow')) + wa_btn(msg), vis=visual(l['visual'])) + '\n'
        + sec('<div class="split"><div>' + head('What you get', 'What is included') + li(l['gets']) + '</div>\n'
              '<div class="callout">' + icon('pin') + '<h3>Based in Kigali</h3><p>%s</p><p>We reply %s.</p><p><a href="/services/%s/">%s →</a>%s</p></div></div>' % (esc(SITE['address']), esc(SITE['reply']), svc['slug'], esc(svc['name']), extra)) + '\n'
        + sec(head('Local know-how', 'Built for how Rwanda does business') + '<div class="why-grid four">'
              + ''.join('<div class="why" data-reveal><h3>%s</h3><p>%s</p></div>' % (esc(p['t']), esc(p['d'])) for p in l['local']) + '</div>', 'sec-soft') + '\n'
        + sec(head('How we work', 'From first message to launch') + steps(svc['process'])) + '\n'
        + sec(head('FAQ', 'Common questions') + faq(l['faqs']), 'sec-soft narrow') + '\n'
        + '<section class="sec sec-dark" id="request"><div class="wrap"><div class="req-grid"><div>'
        + head('Get started', 'Tell us about your project', 'Fill in the short form and we will reply %s with questions and a clear written quote.' % SITE['reply']) + '\n'
        + inquiry_form('localForm', 'service', SERVICE_OPTIONS, '' if l.get('alt') == 'swiftmarket' else svc['name'], page_name='/%s/' % l['slug'], submit='Send request')
        + '</div>' + contact_aside(msg) + '</div></div></section>\n'
        + sec(head('More guides', 'Other projects in Rwanda') + '<div class="svc-grid three">' + ''.join(local_card(x) for x in others) + '</div>'))
    return page(l['title'], l['desc'], '/%s/' % l['slug'], body, schema)

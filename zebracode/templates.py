"""Page shell (head, header, footer) and reusable components."""
import os
import re

from .data import COURSES, LOCAL, SERVICES
from .site import LAUNCHED, SITE, current_year, wa
from .ui import WA_ICON, icon
from .util import esc, json_ld, pad2
from .data import ROOT

LOGO_SYMBOL = '__LOGO_SYMBOL__'  # replaced at build time with the real symbol from the brand logo


def logo_svg(cls='logo-img'):
    return '<svg class="%s" viewBox="0 0 865 135" role="img" aria-label="ZEBRACODE"><use href="#zbLogo"></use></svg>' % cls


NAV = [
    {'href': '/', 'label': 'Home'},
    {'href': '/services/', 'label': 'Services', 'menu': True},
    {'href': '/work/', 'label': 'Work'},
    {'href': '/academy/', 'label': 'Academy'},
] + ([{'href': '/swiftmarket/', 'label': 'SwiftMarket'}] if LAUNCHED['swiftmarket'] else []) + [
    {'href': '/pricing/', 'label': 'Pricing'},
    {'href': '/insights/', 'label': 'Insights'},
    {'href': '/about/', 'label': 'About'},
    {'href': '/contact/', 'label': 'Contact'},
]

GENERAL_WA = 'Hello ZEBRACODE, I would like to know more about your services.'


def header(path):
    def active(h):
        return path == '/' if h == '/' else path.startswith(h)

    links = []
    for n in NAV:
        cur = ' aria-current="page"' if active(n['href']) else ''
        if not n.get('menu'):
            links.append('<a class="nav-link" href="%s"%s>%s</a>' % (n['href'], cur, n['label']))
            continue
        items = ''.join('<a href="/services/%s/">%s<span>%s</span></a>' % (s['slug'], icon(s['icon']), s['name']) for s in SERVICES)
        links.append(
            '<div class="has-menu"><a class="nav-link" href="%s"%s aria-haspopup="true">%s%s</a>\n'
            '      <div class="menu" role="group" aria-label="All services"><div class="menu-grid">%s</div><a class="menu-all" href="/services/">View all services %s</a></div></div>'
            % (n['href'], cur, n['label'], icon('chev', 'chev'), items, icon('arrow')))
    links = ''.join(links)
    mobile = ''.join('<a href="%s">%s</a>' % (n['href'], n['label']) for n in NAV)
    mm_services = ''.join('<a href="/services/%s/">%s</a>' % (s['slug'], s['name']) for s in SERVICES)
    return (
        '<header id="siteHeader" class="site-header"><div class="nav-inner">\n'
        '    <a href="/" class="brand" aria-label="ZEBRACODE home">%(logo)s</a>\n'
        '    <nav class="primary" aria-label="Main">%(links)s</nav>\n'
        '    <div class="nav-right"><a class="btn btn-solid btn-sm" href="/start-a-project/">Start a Project</a>\n'
        '      <button type="button" class="hamburger" id="menuBtn" aria-label="Open menu" aria-expanded="false" aria-controls="mobileMenu">%(menu)s</button></div>\n'
        '  </div></header>\n'
        '  <div id="mobileMenu" class="mobile-menu" role="dialog" aria-modal="true" aria-label="Menu" aria-hidden="true" inert>\n'
        '    <div class="mm-head"><a href="/" class="brand">%(logo)s</a><button type="button" id="menuClose" class="hamburger" aria-label="Close menu">%(x)s</button></div>\n'
        '    <nav class="mm-links" aria-label="Mobile">%(mobile)s\n'
        '      <details class="mm-services"><summary>All services %(chev)s</summary>%(mm_services)s</details></nav>\n'
        '    <div class="mm-foot"><a class="btn btn-solid" href="/start-a-project/">Start a Project</a>\n'
        '      <a class="btn btn-wa" href="%(wa)s" target="_blank" rel="noopener">%(waicon)s WhatsApp us</a></div>\n'
        '  </div>'
    ) % {'logo': logo_svg(), 'links': links, 'menu': icon('menu'), 'x': icon('x'), 'mobile': mobile, 'chev': icon('chev', 'chev'),
         'mm_services': mm_services, 'wa': wa(GENERAL_WA), 'waicon': WA_ICON}


def newsletter_form():
    """Signup in the footer of every page. Posts to /api/newsletter (handled by site.js)."""
    return (
        '<form class="foot-news" id="newsletter" data-newsletter data-clarity-mask="true" method="post" novalidate>\n'
        '      <div class="foot-news-text"><h2>Newsletter</h2><p id="nl-about">Practical tips on websites, software and digital skills, by email. Unsubscribe at any time.</p></div>\n'
        '      <div class="foot-news-main">\n'
        '        <div class="hp" aria-hidden="true"><label>Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>\n'
        '        <div class="foot-news-row"><input id="nl-email" name="email" type="email" autocomplete="email" required aria-label="Email address" placeholder="Email address" aria-describedby="nl-status nl-about"><button class="btn btn-solid" type="submit">Subscribe</button></div>\n'
        '        <p class="foot-news-note">We will send only the newsletter to this address. See our <a href="/privacy/">Privacy Policy</a>.</p>\n'
        '        <div class="status" id="nl-status" role="status" aria-live="polite"></div>\n'
        '      </div></form>'
    )


def footer():
    def lst(items):
        out = []
        for it in items:
            href, label = it[0], it[1]
            ext = it[2] if len(it) > 2 else False
            out.append('<a href="%s"%s>%s</a>' % (href, ' target="_blank" rel="noopener"' if ext else '', label))
        return ''.join(out)

    services_a = lst([['/services/%s/' % s['slug'], s['name']] for s in SERVICES[:6]] + [['/services/', 'All %d services →' % len(SERVICES)]])
    services_b = lst([['/services/%s/' % s['slug'], s['name']] for s in SERVICES[6:]])
    company = lst([['/about/', 'About'], ['/work/', 'Our work'], ['/insights/', 'Insights'], ['/pricing/', 'Pricing'], ['/contact/', 'Contact'], ['/start-a-project/', 'Start a project']])
    learn = lst([['/academy/', 'ZEBRACODE Academy'], ['/academy/courses/', 'All courses']] + ([['/swiftmarket/', 'SwiftMarket']] if LAUNCHED['swiftmarket'] else []))
    local = lst([['/%s/' % l['slug'], l['title']] for l in LOCAL])
    return (
        '<footer class="site-footer"><div class="wrap">\n'
        '    %(newsletter)s\n'
        '    <div class="foot-grid">\n'
        '      <div class="foot-brand">%(logo)s<p>A Kigali-based technology and digital solutions company: websites, apps, software, training and more.</p>\n'
        '        <ul class="foot-contact">\n'
        '          <li>%(i_mail)s<a href="mailto:%(email)s">%(email)s</a></li>\n'
        '          <li>%(i_call)s<a href="tel:+%(wanum)s">%(phone)s</a></li>\n'
        '          <li>%(waicon)s<a href="%(wa)s" target="_blank" rel="noopener">WhatsApp us</a></li>\n'
        '          <li>%(i_pin)s<a href="%(maps)s" target="_blank" rel="noopener">%(address)s</a></li>\n'
        '        </ul>%(social)s</div>\n'
        '      <div><h2>Services</h2>%(services_a)s</div>\n'
        '      <div><h2>More services</h2>%(services_b)s</div>\n'
        '      <div><h2>Company</h2>%(company)s\n'
        '        <h2 class="sp">Learn &amp; products</h2>%(learn)s\n'
        '        <h2 class="sp">In Rwanda</h2>%(local)s</div>\n'
        '    </div>\n'
        '    <div class="foot-bottom"><span>© <span id="yr">%(year)s</span> ZEBRACODE. All rights reserved.</span>\n'
        '      <span class="legal"><a href="/privacy/">Privacy Policy</a><a href="/terms/">Terms of Service</a><button type="button" class="linklike" data-consent-reset>Cookie settings</button></span></div>\n'
        '  </div></footer>\n'
        '  <aside aria-label="WhatsApp"><a class="wa-float" href="%(wa)s" target="_blank" rel="noopener" aria-label="Chat with ZEBRACODE on WhatsApp (opens in a new tab)">%(waicon)s<span>WhatsApp</span></a></aside>'
    ) % {'newsletter': newsletter_form(), 'logo': logo_svg(), 'i_mail': icon('mail'), 'email': SITE['email'], 'i_call': icon('call'), 'wanum': SITE['waNumber'], 'phone': SITE['phone'],
         'waicon': WA_ICON, 'wa': wa(GENERAL_WA), 'i_pin': icon('pin'), 'maps': SITE['mapsUrl'], 'address': SITE['address'], 'social': '\n        <p class="foot-social">%s</p>' % ''.join('<a href="%s" target="_blank" rel="noopener me">%s</a>' % (u, n) for n, u in SITE['social']),
         'services_a': services_a, 'services_b': services_b, 'company': company, 'learn': learn, 'local': local, 'year': current_year()}


def og_for(path):
    slug = re.sub(r'/', '-', re.sub(r'^/|/$', '', path or '/'))
    return '/assets/og/%s.jpg' % slug if slug and os.path.exists(os.path.join(ROOT, 'assets', 'og', slug + '.jpg')) else '/assets/og.png'


def page(title, desc, path, body, schema=None, og_image=None, noindex=False, extra_js='', published=None):
    """Full HTML document. `schema` is a list of JSON-LD objects."""
    schema = schema or []
    og_image = og_image or og_for(path)
    url = SITE['url'] + path
    full_title = title if path == '/' else '%s | ZEBRACODE' % title
    robots = '\n<meta name="robots" content="%s">' % ('noindex, nofollow' if noindex else 'max-image-preview:large')
    og_type = ('<meta property="og:type" content="article"><meta property="article:published_time" content="%s">' % published) if published else '<meta property="og:type" content="website">'
    return '\n'.join([
        '<!DOCTYPE html>',
        '<html lang="en"><head>',
        '<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
        '<title>%s</title>' % esc(full_title),
        '<meta name="description" content="%s">' % esc(desc),
        '<link rel="canonical" href="%s">%s' % (url, robots),
        '<meta name="theme-color" content="#0f141c">',
        '<meta name="google-site-verification" content="M_IM5uffjgMgrqXKoi0KQrX3ksAGNDHcESJNI9i-YGY">',
        '<meta name="msvalidate.01" content="ABB4547507CB781AEF939D0A51545947">',
        '<meta name="p:domain_verify" content="f1bb937709b64bc98868f5c9ec34e21a"/>',
        og_type + '<meta property="og:site_name" content="ZEBRACODE"><meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s"><meta property="og:image" content="%s%s">'
        % (esc(full_title), esc(desc), url, SITE['url'], og_image),
        '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="%s"><meta name="twitter:description" content="%s"><meta name="twitter:image" content="%s%s">'
        % (esc(full_title), esc(desc), SITE['url'], og_image),
        '<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png"><link rel="icon" type="image/png" sizes="32x32" href="/favicon-32x32.png"><link rel="icon" type="image/png" sizes="16x16" href="/favicon-16x16.png"><link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png"><link rel="manifest" href="/site.webmanifest">',
        '<link rel="preload" href="/assets/fonts/manrope.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/assets/fonts/space-grotesk.woff2" as="font" type="font/woff2" crossorigin>',
        '<link rel="stylesheet" href="/assets/site.css">',
        "<script>document.documentElement.classList.add('js')</script>",
        '\n'.join(json_ld(s) for s in schema),
        '</head><body>',
        '<a class="skip-link" href="#main">Skip to content</a><div id="scrollBar" aria-hidden="true"></div>',
        LOGO_SYMBOL,
        header(path),
        '<main id="main">',
        body,
        '</main>',
        footer(),
        '<script src="/assets/site.js" defer></script>%s' % extra_js,
        '</body></html>',
    ])


# ------------------------------------------------------------------ components
def crumbs(items):
    last = len(items) - 1
    li = ''.join('<li aria-current="page">%s</li>' % esc(l) if i == last else '<li><a href="%s">%s</a></li>' % (h, esc(l)) for i, (h, l) in enumerate(items))
    return '<nav class="crumbs" aria-label="Breadcrumb"><ol>%s</ol></nav>' % li


def crumb_schema(items):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': l, 'item': SITE['url'] + h} for i, (h, l) in enumerate(items)]}


def head(tag, h2, sub='', center=False):
    return '<div class="sec-head%s"><p class="tag">%s</p><h2>%s</h2>%s</div>' % (' center' if center else '', esc(tag), h2, '<p class="sub">%s</p>' % sub if sub else '')


def service_card(s):
    return ('<a class="svc-card" href="/services/%s/" data-reveal><span class="svc-ic">%s</span><h3>%s</h3><p>%s</p><span class="more">Learn more %s</span></a>'
            % (s['slug'], icon(s['icon']), s['name'], s['short'], icon('arrow')))


def course_card(c):
    return ('<a class="svc-card" href="/academy/courses/%s/" data-course="%s" data-reveal><span class="svc-ic">%s</span><h3>%s</h3><p>%s</p><span class="meta">%s</span><span class="more">View course %s</span></a>'
            % (c['slug'], c['slug'], icon(c['icon']), c['name'], c['short'], c['level'], icon('arrow')))


KIND_LABEL = {'product': 'Internal product', 'concept': 'Concept design', 'client': 'Client project'}


def project_card(p):
    return ('<a class="proj-card" href="/work/%(slug)s/" data-cats="%(cats)s" data-reveal>\n'
            '  <span class="proj-img"><img src="/assets/previews/%(visual)s.webp" alt="%(alt)s" width="1076" height="808" loading="lazy" decoding="async"><span class="badge badge-%(kind)s">%(label)s</span></span>\n'
            '  <span class="proj-body"><span class="cat">%(category)s</span><h3>%(name)s</h3><p>%(short)s</p><span class="more">View project %(arrow)s</span></span></a>'
            % {'slug': p['slug'], 'cats': ' '.join(p['cats']), 'visual': p['visual'], 'alt': esc(p['alt']), 'kind': p['kind'], 'label': KIND_LABEL[p['kind']],
               'category': esc(p['category']), 'name': esc(p['name']), 'short': esc(p['short']), 'arrow': icon('arrow')})


def steps(items, start_at=1):
    li = ''.join('<li data-reveal><span class="n">%s</span><h3>%s</h3><p>%s</p></li>' % (pad2(i + start_at), esc(s['t']), esc(s['d'])) for i, s in enumerate(items))
    return '<ol class="steps steps-%d">%s</ol>' % (len(items), li)


def faq(items):
    out = ''.join('<details%s><summary><span>%s</span>%s</summary><div class="ans"><p>%s</p></div></details>'
                  % (' open' if i == 0 else '', esc(f['q']), icon('plus', 'pl'), esc(f['a'])) for i, f in enumerate(items))
    return '<div class="faq">%s</div>' % out


def faq_schema(items):
    return {'@context': 'https://schema.org', '@type': 'FAQPage',
            'mainEntity': [{'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in items]}


def cta_band(title, text, primary, secondary=None, wa_msg=None):
    sec_btn = '<a class="btn btn-ghost-light" href="%s">%s</a>' % (secondary[0], secondary[1]) if secondary else ''
    wa_btn = '<a class="btn btn-wa" href="%s" target="_blank" rel="noopener">%s WhatsApp</a>' % (wa(wa_msg), WA_ICON) if wa_msg else ''
    return ('<section class="cta-band"><div class="wrap"><div><h2>%s</h2><p>%s</p></div>\n'
            '  <div class="cta-btns"><a class="btn btn-solid" href="%s">%s</a>%s\n'
            '  %s</div></div></section>' % (title, text, primary[0], primary[1], sec_btn, wa_btn))


BUDGETS = ['Not sure yet', 'Under $500', '$500 – $1,500', '$1,500 – $5,000', '$5,000 or more']
TIMELINES = ['As soon as possible', 'Within 1 month', '1 – 3 months', 'Flexible']
SERVICE_OPTIONS = [s['name'] for s in SERVICES] + (['SwiftMarket'] if LAUNCHED['swiftmarket'] else []) + ['New project (not sure which service)', 'Something else']


def inquiry_form(id, source, options, selected='', select_label='Service required', msg_label='Project description',
                 msg_placeholder='Tell us what you need…', optional=True, submit='Send request', page_name='', note=''):
    """Reusable inquiry form. Posts to /api/inquiries (handled by site.js). `source` = contact | service | academy | quote.
    The selected option is pre-filled from `selected` or from ?service= in the URL."""
    company = '' if source == 'academy' else (
        '<div class="field"><label for="%(id)s-company">Company name <em>(optional)</em></label><input id="%(id)s-company" name="company" type="text" autocomplete="organization"></div>' % {'id': id})
    opts = ''.join('<option value="%s"%s>%s</option>' % (esc(o), ' selected' if o == selected else '', esc(o)) for o in options)
    extra = ''
    if optional and source != 'academy':
        extra = ('<div class="row2">\n'
                 '      <div class="field"><label for="%(id)s-budget">Budget range <em>(optional)</em></label><select id="%(id)s-budget" name="budget"><option value="">Select…</option>%(b)s</select></div>\n'
                 '      <div class="field"><label for="%(id)s-timeline">Expected completion time <em>(optional)</em></label><select id="%(id)s-timeline" name="timeline"><option value="">Select…</option>%(t)s</select></div></div>'
                 % {'id': id, 'b': ''.join('<option value="%s">%s</option>' % (esc(b), b) for b in BUDGETS), 't': ''.join('<option value="%s">%s</option>' % (esc(b), b) for b in TIMELINES)})
    note_html = note or 'We reply %s. Your details are used only to answer your request.' % SITE['reply']
    return (
        '<form class="form" id="%(id)s" data-clarity-mask="true" data-inquiry data-source="%(source)s" data-page="%(page)s" novalidate>\n'
        '    <div class="hp" aria-hidden="true"><label>Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>\n'
        '    <div class="row2">\n'
        '      <div class="field"><label for="%(id)s-name">Full name</label><input id="%(id)s-name" name="name" type="text" autocomplete="name" required aria-describedby="%(id)s-name-e"><span class="err" id="%(id)s-name-e" role="alert"></span></div>\n'
        '      <div class="field"><label for="%(id)s-email">Email address</label><input id="%(id)s-email" name="email" type="email" autocomplete="email" required aria-describedby="%(id)s-email-e"><span class="err" id="%(id)s-email-e" role="alert"></span></div>\n'
        '    </div>\n'
        '    <div class="row2">\n'
        '      <div class="field"><label for="%(id)s-phone">Phone / WhatsApp <em>(optional)</em></label><input id="%(id)s-phone" name="phone" type="tel" autocomplete="tel" placeholder="+250 …"></div>\n'
        '      %(company)s\n'
        '    </div>\n'
        '    <div class="field"><label for="%(id)s-service">%(select_label)s</label>\n'
        '      <select id="%(id)s-service" name="service" data-default="%(selected)s"><option value="">Select…</option>%(opts)s</select></div>\n'
        '    <div class="field"><label for="%(id)s-message">%(msg_label)s</label><textarea id="%(id)s-message" name="message" rows="5" placeholder="%(ph)s" required aria-describedby="%(id)s-message-e"></textarea><span class="err" id="%(id)s-message-e" role="alert"></span></div>\n'
        '    %(extra)s\n'
        '    <button class="btn btn-solid" type="submit">%(submit)s</button>\n'
        '    <p class="form-note">%(note)s See our <a href="/privacy/">Privacy Policy</a>.</p>\n'
        '    <div class="status" role="status" aria-live="polite"></div>\n'
        '  </form>'
    ) % {'id': id, 'source': source, 'page': esc(page_name), 'company': company, 'select_label': select_label, 'selected': esc(selected), 'opts': opts,
         'msg_label': msg_label, 'ph': esc(msg_placeholder), 'extra': extra, 'submit': submit, 'note': note_html}


def course_form(k=None):
    """Registration for one course, or for the one people choose when k is left out. Posts to /api/academy; academy.js shows the ways to pay once it knows the fee.
    Someone who is not sure which course to choose sends a question instead, to /api/inquiries."""
    choose = '' if k else (
        '    <div class="field"><label for="cf-course">Course</label><select id="cf-course" name="course" required aria-describedby="cf-course-e cf-course-n"><option value="">Choose a course…</option>'
        + ''.join('<option value="%s">%s</option>' % (esc(c['slug']), esc(c['name'])) for c in COURSES)
        + '<option value="help">I am not sure yet, help me choose</option></select><span class="err" id="cf-course-e" role="alert"></span><p class="course-facts" id="cf-course-n" data-course-note role="status"></p></div>\n')
    return (
        '<form class="form" id="courseForm" data-clarity-mask="true" data-course-form="%(slug)s" novalidate>\n'
        '    <div class="hp" aria-hidden="true"><label>Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>\n'
        '%(choose)s'
        '    <div class="row2">\n'
        '      <div class="field"><label for="cf-name">Full name</label><input id="cf-name" name="name" type="text" autocomplete="name" maxlength="120" required aria-describedby="cf-name-e"><span class="err" id="cf-name-e" role="alert"></span></div>\n'
        '      <div class="field"><label for="cf-email">Email address</label><input id="cf-email" name="email" type="email" autocomplete="email" maxlength="200" required aria-describedby="cf-email-e"><span class="err" id="cf-email-e" role="alert"></span></div>\n'
        '    </div>\n'
        '    <div class="field"><label for="cf-phone">Phone / WhatsApp <em>(optional)</em></label><input id="cf-phone" name="phone" type="tel" autocomplete="tel" maxlength="40" placeholder="+250 …"></div>\n'
        '    <div class="field"><label for="cf-message">Your message or questions <em>(optional)</em></label><textarea id="cf-message" name="message" rows="4" maxlength="3000" placeholder="Tell us about your background and any questions…" aria-describedby="cf-message-e"></textarea><span class="err" id="cf-message-e" role="alert"></span></div>\n'
        '    <fieldset class="pay-opts" data-pay hidden><legend>Payment</legend>\n'
        '      <label class="pay-opt"><input type="radio" name="pay" value="online" checked><span><b data-pay-label>Pay now</b><small>You pay on Flutterwave’s secure page. We never see your card or MoMo details.</small></span></label>\n'
        '      <label class="pay-opt"><input type="radio" name="pay" value="later"><span><b data-later-label>Pay later</b><small data-later-note>Register now and we will contact you about payment.</small></span></label>\n'
        '    </fieldset>\n'
        '    <button class="btn btn-solid" type="submit">Register</button>\n'
        '    <p class="form-note">We reply %(reply)s. See our <a href="/privacy/">Privacy Policy</a>.</p>\n'
        '    <p class="form-note">Already paid for a course? <a href="https://academy.zebracode.app/signin" target="_blank" rel="noopener">Sign in to the academy</a></p>\n'
        '    <div class="status" role="status" aria-live="polite"></div>\n'
        '  </form>'
    ) % {'slug': esc(k['slug']) if k else '', 'choose': choose, 'reply': SITE['reply']}


def booking_form(id='callForm'):
    """Free call booking: pick a day and time, then leave your details. Run by assets/booking.js."""
    def field(name, label, type_, auto, extra=''):
        return ('<div class="field"><label for="%(id)s-%(n)s">%(l)s</label><input id="%(id)s-%(n)s" name="%(n)s" type="%(t)s" autocomplete="%(a)s"%(x)s required aria-describedby="%(id)s-%(n)s-e">'
                '<span class="err" id="%(id)s-%(n)s-e" role="alert"></span></div>' % {'id': id, 'n': name, 'l': label, 't': type_, 'a': auto, 'x': extra})
    return (
        '<form class="form" id="%(id)s" data-clarity-mask="true" novalidate>\n'
        '    <div class="hp" aria-hidden="true"><label>Website <input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>\n'
        '    <div class="cal" id="cal"><p class="cal-msg" role="status">Loading available times…</p></div>\n'
        '    <span class="err" id="%(id)s-call_at-e" role="alert"></span>\n'
        '    <div class="row2">%(name)s%(email)s</div>\n'
        '    %(phone)s\n'
        '    <div class="field"><label for="%(id)s-message">What would you like to talk about? <em>(optional)</em></label><textarea id="%(id)s-message" name="message" rows="4"></textarea></div>\n'
        '    <button class="btn btn-solid" type="submit">Book my free call</button>\n'
        '    <p class="form-note">We call you at the time you choose, by phone or WhatsApp. See our <a href="/privacy/">Privacy Policy</a>.</p>\n'
        '    <div class="status" role="status" aria-live="polite"></div>\n'
        '  </form>'
    ) % {'id': id, 'name': field('name', 'Full name', 'text', 'name'), 'email': field('email', 'Email address', 'email', 'email'),
         'phone': field('phone', 'Phone / WhatsApp', 'tel', 'tel', ' placeholder="+250 …"')}


def contact_aside(wa_msg, call=True):
    call_item = '  <a class="c-item" href="/book-a-call/">%s<span><small>Free call</small>Choose a day and time</span></a>\n' % icon('cal') if call else ''
    return (
        '<aside class="contact-aside"><h3>Prefer to talk?</h3>\n%(call)s'
        '  <a class="c-item" href="%(wa)s" target="_blank" rel="noopener">%(waicon)s<span><small>WhatsApp</small>%(phone)s</span></a>\n'
        '  <a class="c-item" href="mailto:%(email)s">%(i_mail)s<span><small>Email</small>%(email)s</span></a>\n'
        '  <a class="c-item" href="tel:+%(wanum)s">%(i_call)s<span><small>Phone</small>%(phone)s</span></a>\n'
        '  <a class="c-item" href="%(maps)s" target="_blank" rel="noopener">%(i_pin)s<span><small>Location</small>%(address)s</span></a>\n'
        '  <p class="note">%(i_clock)s We usually reply %(reply)s.</p></aside>'
    ) % {'call': call_item, 'wa': wa(wa_msg), 'waicon': WA_ICON, 'phone': SITE['phone'], 'email': SITE['email'], 'i_mail': icon('mail'), 'wanum': SITE['waNumber'], 'i_call': icon('call'),
         'maps': SITE['mapsUrl'], 'i_pin': icon('pin'), 'address': SITE['address'], 'i_clock': icon('clock'), 'reply': SITE['reply']}


def org_schema():
    founders = []
    for m in SITE['team']:
        person = {'@type': 'Person', 'name': m['name'], 'jobTitle': m['role']}
        if m.get('url'):
            person['@id'] = m['url'] + '#person'
            person['url'] = m['url']
            person['sameAs'] = m.get('sameAs') or []
        founders.append(person)
    return {
        '@context': 'https://schema.org', '@type': ['Organization', 'ProfessionalService'], '@id': SITE['url'] + '/#organization',
        'name': 'ZEBRACODE', 'url': SITE['url'], 'email': SITE['email'], 'telephone': SITE['phone'], 'image': SITE['url'] + '/assets/og.png',
        'logo': {'@type': 'ImageObject', 'url': SITE['url'] + '/logo.png', 'width': 512, 'height': 512},
        'address': {'@type': 'PostalAddress', 'streetAddress': 'Giporoso, KK18', 'addressLocality': 'Kicukiro, Kigali', 'addressCountry': 'RW'},
        'hasMap': SITE['mapsUrl'], 'areaServed': [{'@type': 'Country', 'name': 'Rwanda'}, 'Worldwide'],
        'description': 'Technology and digital solutions company in Kigali, Rwanda.',
        'sameAs': [u for _, u in SITE['social']],
        'founder': founders,
    }


def website_schema():
    return {'@context': 'https://schema.org', '@type': 'WebSite', '@id': SITE['url'] + '/#website', 'name': 'ZEBRACODE', 'url': SITE['url'] + '/',
            'publisher': {'@id': SITE['url'] + '/#organization'}, 'inLanguage': 'en'}

"""Site build: `python3 scripts/build.py`.

Reads content/ (data + translations) and writes plain HTML pages into the repository root, which Vercel serves as-is.
Standard library only."""
import datetime
import hashlib
import json
import os
import sys

from . import pages as P
from .data import COURSES, LOCAL, POSTS, PROJECTS, ROOT, SERVICES
from .i18n import run_i18n
from .site import LAUNCHED, SITE
from .util import dumps, read_text, write_text


def page_list():
    out = [('/', P.home()), ('/services/', P.services_index())]
    out += [('/services/%s/' % s['slug'], P.service_page(s)) for s in SERVICES]
    out += [('/work/', P.work_index())] + [('/work/%s/' % p['slug'], P.project_page(p)) for p in PROJECTS]
    out += [('/academy/', P.academy_home()), ('/academy/courses/', P.courses_index())] + [('/academy/courses/%s/' % c['slug'], P.course_page(c)) for c in COURSES]
    out += [('/insights/', P.insights_index())] + [('/insights/%s/' % p['slug'], P.post_page(p)) for p in POSTS]
    out += [('/%s/' % l['slug'], P.local_page(l)) for l in LOCAL]
    if LAUNCHED['swiftmarket']:
        out.append(('/swiftmarket/', P.swiftmarket_page()))
    out += [('/pricing/', P.pricing_page()), ('/care-plans/', P.care_plans_page()), ('/about/', P.about_page()), ('/contact/', P.contact_page()), ('/book-a-call/', P.call_page()), ('/start-a-project/', P.start_page()),
            ('/privacy/', P.privacy_page()), ('/terms/', P.terms_page())]
    return out


def llms_txt():
    team = ', '.join('%s (%s)' % (t['name'], t['role']) for t in SITE['team'])
    u = SITE['url']
    if LAUNCHED['swiftmarket']:
        what = ', runs ZEBRACODE Academy technology courses, and offers SwiftMarket, a hosted online store platform'
    else:
        what = ' and runs ZEBRACODE Academy technology courses'
    lines = [
        '# %s' % SITE['name'],
        '',
        '> %s is a technology and digital solutions company based in %s. It designs and builds websites, mobile and web applications and software%s. It works with clients in Rwanda and worldwide.' % (SITE['name'], SITE['address'], what),
        '',
        '- Website: %s/' % u,
        '- Languages: English (%s/), French (%s/fr/), Kiswahili (%s/sw/), Kinyarwanda (%s/rw/)' % (u, u, u, u),
        '- Email: %s' % SITE['email'],
        '- Phone and WhatsApp: %s' % SITE['phone'],
        '- Address: %s' % SITE['address'],
        '- Team: %s' % team,
        '- Typical reply time: %s' % SITE['reply'],
        '',
        '## Services',
        '',
        '\n'.join('- [%s](%s/services/%s/): %s' % (s['name'], u, s['slug'], s['short']) for s in SERVICES),
        '',
        '## Work',
        '',
        '\n'.join('- [%s](%s/work/%s/): %s%s' % (p['name'], u, p['slug'], p['short'], ' (concept design, not client work)' if p['kind'] == 'concept' else '') for p in PROJECTS),
        '',
        '## ZEBRACODE Academy',
        '',
        '\n'.join('- [%s](%s/academy/courses/%s/): %s' % (c['name'], u, c['slug'], c['short']) for c in COURSES),
        '',
        '## Insights',
        '',
        '\n'.join('- [%s](%s/insights/%s/): %s' % (p['title'], u, p['slug'], p['desc']) for p in POSTS),
        '',
        '## Guides for Rwanda',
        '',
        '\n'.join('- [%s](%s/%s/): %s' % (l['title'], u, l['slug'], l['desc']) for l in LOCAL),
        '',
        '## Company',
        '',
        '- [About](%s/about/): Who ZEBRACODE is, mission and team' % u,
        '- [Pricing](%s/pricing/): %s' % (u, 'SwiftMarket plans' if LAUNCHED['swiftmarket'] else 'How quotes work'),
        '- [Website care plans](%s/care-plans/): Monthly plans for hosting, updates, backups and support' % u,
        '- [Contact](%s/contact/): Ways to reach the team' % u,
        '- [Book a free call](%s/book-a-call/): Choose a day and time for a free call' % u,
        '- [Start a project](%s/start-a-project/): Request a quote' % u,
    ]
    return '\n'.join(lines) + '\n'


def build(today=None, quiet=False):
    today = today or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    symbol = read_text(os.path.join(ROOT, 'zebracode', 'logo-symbol.html'))

    def with_symbol(html):
        return html.replace('__LOGO_SYMBOL__', symbol, 1)

    pages = [(u, with_symbol(h)) for u, h in page_list()]
    for u, html in pages:
        d = os.path.join(ROOT, u.strip('/'))
        os.makedirs(d, exist_ok=True)
        write_text(os.path.join(d, 'index.html'), html)
    write_text(os.path.join(ROOT, '404.html'), with_symbol(P.not_found()))

    lm_file = os.path.join(ROOT, 'scripts', 'lastmod.json')
    prev = json.loads(read_text(lm_file)) if os.path.exists(lm_file) else {}
    lm = dict(prev)
    for u, html in pages:  # English pages: the date only moves when the page's HTML actually changes
        h = hashlib.sha256(html.encode('utf-8')).hexdigest()[:16]
        lm[u] = prev[u] if (u in prev and prev[u]['hash'] == h) else {'hash': h, 'date': today}

    write_text(os.path.join(ROOT, 'robots.txt'), 'User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /api/\n\nSitemap: %s/sitemap.xml\n' % SITE['url'])
    write_text(os.path.join(ROOT, 'llms.txt'), llms_txt())
    all_urls = run_i18n(pages, today, lm)
    msg = 'built %d pages x 4 languages (%d) + 404 + sitemap + robots + llms.txt' % (len(pages), len(all_urls))
    if not quiet:
        print(msg)
    return all_urls


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    today = None
    if '--today' in argv:
        today = argv[argv.index('--today') + 1]
    build(today)
    return 0

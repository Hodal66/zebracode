"""Single source of truth for company facts. Only verified details live here."""
import datetime

from .util import enc

SITE = {
    'name': 'ZEBRACODE',
    'url': 'https://zebracode.app',
    'email': 'info@zebracode.app',
    'phone': '+250 782 439 775',
    'waNumber': '250782439775',
    'address': 'Kigali, Kicukiro, Giporoso, KK18, Rwanda',
    'addressShort': 'Kigali, Rwanda',
    'mapsUrl': 'https://www.google.com/maps/search/?api=1&query=Giporoso%2C+Kicukiro%2C+Kigali%2C+Rwanda',
    'reply': 'within one business day',
    'videoSrc': 'https://player.cloudinary.com/embed/?cloud_name=drup6zubq&public_id=image-to-video%2Fi2v_71ffa3bcbd084a5d95999e121ebbd0da&player%5Bautoplay%5D=true&player%5Bmuted%5D=true&player%5Bloop%5D=true&player%5Bcontrols%5D=false',
    # url / sameAs: personal site and profiles, linked from the team card and the founder schema.
    'team': [
        {'name': 'Muheto Hodal', 'role': 'System Manager', 'initials': 'MH', 'url': 'https://hodalmuheto.zebracode.app/'},
        {'name': 'Muhire Gilbert', 'role': 'Software Design Engineer', 'initials': 'MG', 'url': 'https://gilbertmuhire.zebracode.app/',
         'sameAs': ['https://github.com/dev-gilbert', 'https://www.linkedin.com/in/gilbert-muhire']},
        {'name': 'Hakizimana Pascal', 'role': 'UI/UX Designer', 'initials': 'HP', 'url': 'https://pascalhakizimana.zebracode.app/'},
    ],
    # Official ZEBRACODE profiles (from the company's Platform Registration Tracker). Used in the footer and as schema.org sameAs.
    'social': [
        ['Facebook', 'https://www.facebook.com/profile.php?id=61596414667793'],
        ['Instagram', 'https://www.instagram.com/zebracode250/'],
        ['TikTok', 'https://www.tiktok.com/@zebracode250'],
        ['X', 'https://x.com/Zebracoderw'],
        ['YouTube', 'https://www.youtube.com/channel/UC_UVQjKcG6pscfUXqegvxxQ'],
        ['Threads', 'https://www.threads.com/@zebracode250'],
        ['Pinterest', 'https://www.pinterest.com/zebracode25/'],
        ['Behance', 'https://www.behance.net/zebracode6'],
        ['Dribbble', 'https://dribbble.com/zebra-code'],
        ['GitHub', 'https://github.com/Zebra-Code-250'],
    ],
    # Real client feedback ONLY. Leave empty until a client has approved a quote. Each entry: {quote, name, role, company}
    'testimonials': [],
}

# Products that are switched off until they launch. While a flag is False the product's pages are not
# built and every link, card, plan, FAQ and mention of it is left out of the site. Set it to True and
# rebuild (python3 scripts/build.py) to put everything back.
LAUNCHED = {'swiftmarket': False}


def wa(message):
    """WhatsApp click-to-chat link with a prefilled message."""
    return 'https://wa.me/%s?text=%s' % (SITE['waNumber'], enc(message))


def current_year():
    return datetime.date.today().year

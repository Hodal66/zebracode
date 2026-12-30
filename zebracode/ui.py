"""Icons and illustrative visuals. Pure HTML/SVG strings (no dependencies, no network)."""
from .util import esc

_PATHS = {
    'globe': '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18 14 14 0 0 1 0-18"/>',
    'phone': '<rect x="7" y="2" width="10" height="20" rx="2"/><path d="M11 18h2"/>',
    'layout': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M9 9v11"/>',
    'pen': '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    'code': '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
    'megaphone': '<path d="M3 11v2a1 1 0 0 0 1 1h2l5 4V6L6 10H4a1 1 0 0 0-1 1Z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M18.5 5.5a9 9 0 0 1 0 13"/>',
    'cpu': '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v2M15 2v2M9 20v2M15 20v2M2 9h2M2 15h2M20 9h2M20 15h2"/>',
    'cap': '<path d="M22 10 12 5 2 10l10 5Z"/><path d="M6 12v5c3 2 9 2 12 0v-5"/>',
    'plane': '<path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2Z"/>',
    'book': '<path d="M2 4h6a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H2Z"/><path d="M22 4h-6a4 4 0 0 0-4 4v12a3 3 0 0 1 3-3h7Z"/>',
    'box': '<path d="M21 8 12 3 3 8v8l9 5 9-5Z"/><path d="m3.3 7.5 8.7 5 8.7-5M12 22V12"/>',
    'flow': '<path d="M21 12a9 9 0 0 0-15-6.7L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 15 6.7L21 16"/><path d="M16 16h5v5"/>',
    'doc': '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8Z"/><path d="M14 3v5h5"/><path d="m9 14 2 2 4-4"/>',
    'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
    'check': '<path d="m5 12 5 5L20 7"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    'pin': '<path d="M12 21s7-6.2 7-11a7 7 0 0 0-14 0c0 4.8 7 11 7 11Z"/><circle cx="12" cy="10" r="2.5"/>',
    'call': '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2Z"/>',
    'heart': '<path d="M12 21s-8-5.2-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 10c0 5.8-8 11-8 11Z"/>',
    'users': '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18.5 14a6 6 0 0 1 3 6"/>',
    'spark': '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M18 6l-2.5 2.5M8.5 15.5 6 18"/>',
    'cal': '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'shield': '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6Z"/><path d="m9 12 2 2 4-4"/>',
    'chat': '<path d="M4 5h16v11H9l-5 4Z"/>',
    'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
    'x': '<path d="M6 6l12 12M18 6 6 18"/>',
    'chev': '<path d="m6 9 6 6 6-6"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
}


def icon(name, cls=''):
    return ('<svg class="ic %s" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.7" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">%s</svg>') % (cls, _PATHS.get(name, ''))


WA_ICON = ('<svg class="ic" viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true" focusable="false"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm5.2 14.1c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.3-.7-2.8-1.1-4.5-4-4.7-4.2-.1-.2-1.1-1.5-1.1-2.8 0-1.4.7-2 1-2.3.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.8 1.9c.1.2.1.4 0 .5l-.4.6c-.1.2-.3.3-.1.6.2.3.8 1.3 1.7 2.1 1.2 1 2.2 1.4 2.5 1.5.3.1.4.1.6-.1l.8-1c.2-.3.4-.2.6-.1l1.8.9c.3.1.5.2.5.3.1.2.1.8-.1 1.4Z"/></svg>')


def _bars(n, cls=''):
    return ''.join('<i class="%s" style="--i:%d"></i>' % (cls, i) for i in range(n))


def _bf(url, body):
    return ('<div class="mk bf"><div class="bf-bar"><i></i><i></i><i></i><span>%s</span></div><div class="bf-body">%s</div></div>' % (url, body))


def _code_lines():
    parts = []
    for i, w in enumerate([60, 82, 44, 70, 90, 38, 66, 52]):
        cls = 'k' if i % 3 == 0 else ('b' if i % 3 == 1 else '')
        parts.append('<p style="--w:%d%%;--i:%d" class="%s"></p>' % (w, i, cls))
    return ''.join(parts)


_AREA = 'M0 70 C30 62 45 40 75 46 S120 72 150 50 S200 18 230 30 S275 22 300 10'
_GROWTH = 'M0 130 C40 120 60 100 100 104 S160 70 200 62 S270 30 300 14'
_CK = ('<div class="ck"><p><span>' + icon('check') + '</span><i></i></p><p><span>' + icon('check') + '</span><i></i></p><p><span></span><i></i></p></div>')

# Each visual is decorative (aria-hidden) and uses only generic UI shapes, no fake data or claims.
VISUALS = {
    'browser': _bf('yourbusiness.com', '<div class="v-hero"><b></b><b class="s"></b><u></u></div><div class="v-cards">' + _bars(3, 'v-card') + '</div>'),
    'phone': ('<div class="mk phone-wrap"><div class="phone"><div class="ph-top"></div><div class="ph-list">' + _bars(4, 'ph-row') +
              '</div><div class="ph-btn"></div></div><div class="ph-float a"><b></b><i></i></div><div class="ph-float b"><b></b><i></i></div></div>'),
    'dashboard': _bf('app.yourbusiness.com', '<div class="v-side">' + _bars(4) + '</div><div class="v-main"><div class="v-kpis">' + _bars(3, 'v-kpi') +
                     '</div><svg viewBox="0 0 300 90" preserveAspectRatio="none"><path class="area" d="' + _AREA + ' V90 H0Z"/><path class="line" d="' + _AREA + '"/></svg></div>'),
    'design': ('<div class="mk canvas"><div class="fr f1"><b></b><i></i><i class="s"></i></div><div class="fr f2"><b></b><span></span></div><div class="fr f3">' + _bars(3, 'sw') +
               '</div><svg class="cur" viewBox="0 0 24 24" width="30" height="30"><path d="m4 3 15 8-6.5 1.8L9 19Z" fill="#fff" stroke="#0f141c" stroke-width="1.4" stroke-linejoin="round"/></svg></div>'),
    'code': ('<div class="mk term"><div class="bf-bar"><i></i><i></i><i></i><span>~/project</span></div><div class="lines">' + _code_lines() + '</div></div>'),
    'growth': ('<div class="mk chart"><svg viewBox="0 0 300 160" preserveAspectRatio="none" aria-hidden="true"><path class="area" d="' + _GROWTH + ' V160 H0Z"/><path class="line" d="' + _GROWTH +
               '"/></svg><div class="bars">' + _bars(6, 'gb') + '</div><div class="ph-float a">' + icon('megaphone') + '</div></div>'),
    'ai': ('<div class="mk net"><svg viewBox="0 0 300 200" aria-hidden="true"><g class="edges"><path d="M40 40 130 60M40 100 130 60M40 100 130 130M40 160 130 130M130 60 220 100M130 130 220 100M220 100 270 100"/></g>'
           '<g class="nodes"><circle cx="40" cy="40" r="9"/><circle cx="40" cy="100" r="9"/><circle cx="40" cy="160" r="9"/><circle cx="130" cy="60" r="11"/><circle cx="130" cy="130" r="11"/>'
           '<circle cx="220" cy="100" r="13" class="hot"/><circle cx="270" cy="100" r="7"/></g></svg></div>'),
    'learn': ('<div class="mk learn"><div class="lc"><b></b><i></i><i class="s"></i><em><u style="width:72%"></u></em></div><div class="lc"><b></b><i></i><i class="s"></i><em><u style="width:40%"></u></em></div>'
              '<div class="lc"><b></b><i></i><i class="s"></i><em><u style="width:18%"></u></em></div></div>'),
    'travel': ('<div class="mk pass"><div class="pass-top"><span>FROM</span><div class="route"><i></i><hr><span class="pl">' + icon('plane') + '</span><hr><i></i></div><span>TO</span></div>'
               '<div class="pass-body"><div><small>Date</small><b></b></div><div><small>Travellers</small><b></b></div><div><small>Option</small><b></b></div></div><div class="pass-bar">' + _bars(18, 'pb') + '</div></div>'),
    'abroad': ('<div class="mk globe"><svg viewBox="0 0 200 200" aria-hidden="true"><circle cx="100" cy="100" r="80"/><ellipse cx="100" cy="100" rx="36" ry="80"/><path d="M20 100h160M30 64h140M30 136h140"/>'
               '<circle class="pin" cx="62" cy="70" r="5"/><circle class="pin" cx="132" cy="112" r="5"/></svg>' + _CK + '</div>'),
    'visa': ('<div class="mk visa"><div class="ppt"><div class="ppt-top"><span></span><i></i></div><div class="ppt-lines"><i></i><i class="s"></i><i></i><i class="s"></i></div><div class="stamp">' + icon('check') + '</div></div>' + _CK + '</div>'),
    'product': ('<div class="mk pkgs"><div class="pk a">' + icon('box') + '<i></i></div><div class="pk b">' + icon('layout') + '<i></i></div><div class="pk c">' + icon('shield') + '<i></i></div></div>'),
    'flow': ('<div class="mk flow"><div class="fcol"><small>Today</small>' + _bars(3, 'fp') + '</div><div class="farrow">' + icon('arrow') + '</div><div class="fcol on"><small>Digital</small>' + _bars(3, 'fd') + '</div></div>'),
}


# Real screenshots for the top of a page: kind -> (file in assets/previews/, width, height, alt text, caption).
# People, addresses and requests shown in the dashboard and booking screens are invented.
SHOTS = {
    'shot-vuga': ('vuga-tablet', 960, 720, 'Vuga Live Interpreter home page with English speech beside its French translation', 'Vuga, our live translation app for interpreters'),
    'shot-swiftmarket': ('swiftmarket-home', 1076, 808, 'SwiftMarket home page with the headline Run your business. Sell everywhere. Grow faster.', 'SwiftMarket, our own commerce platform, in development'),
    'shot-booking': ('site-booking', 1040, 780, 'Booking calendar with a day and a time selected', 'The calendar we built to book free calls on this website'),
    'shot-inbox': ('dashboard-inbox', 1040, 780, 'Dashboard with request totals, a chart of the last 14 days and a list of requests', 'The dashboard we built to run our own business, with sample data'),
    'shot-request': ('dashboard-request', 1040, 780, 'A customer request open in the dashboard, with its status, the person responsible and the message', 'One customer request in our own dashboard, with sample data'),
    'shot-code': ('code-booking', 1040, 780, 'Python code in a code editor', 'Real code from this website: the rules for booking a call'),
    'shot-phones': ('phones-vuga-booking', 1040, 780, 'Two phone screens: the Vuga home page and the booking calendar', 'Two web apps we built, at phone size: Vuga and our booking page'),
    'shot-phones-form': ('phones-booking-vuga', 1040, 780, 'Two phone screens: the booking form and the Vuga home page', 'Two web apps we built, at phone size: our booking page and Vuga'),
    'shot-web-development': ('course-web-development', 1040, 780, 'Browser developer tools showing the HTML and CSS of a page beside its phone view', 'Browser developer tools, open on a page of this website'),
    'shot-mobile-app': ('course-mobile-app', 1040, 780, 'React Native code in a code editor, with the task list app it makes', 'A small React Native app: its code and its screen'),
    'shot-ui-ux': ('course-ui-ux', 1040, 780, 'Wireframes of three booking screens joined by arrows', 'Wireframes for a booking page, drawn in Excalidraw'),
    'shot-programming': ('course-programming', 1040, 780, 'A short Python program in a code editor, with its result below', 'A short Python program and its result'),
    'shot-digital-marketing': ('course-digital-marketing', 1040, 780, 'Lighthouse report with a search engine score of 100 and a list of passed checks', 'A Lighthouse search check, run on a copy of this website'),
    'shot-ai': ('course-ai', 760, 570, 'Vuga showing English sentences beside their French translation', 'AI at work: live translation in Vuga, our own app'),
}


def visual(kind):
    if kind in SHOTS:
        name, w, h, alt, caption = SHOTS[kind]
        return ('<figure class="hero-shot"><img src="/assets/previews/%s.webp" alt="%s" width="%d" height="%d" decoding="async"><figcaption>%s</figcaption></figure>'
                % (name, esc(alt), w, h, esc(caption)))
    return '<div class="visual" aria-hidden="true">' + VISUALS.get(kind, VISUALS['browser']) + '</div>'

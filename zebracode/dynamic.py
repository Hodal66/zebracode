"""Pages made on request instead of by the build: courses added in the dashboard, and their 404.

They use the same templates and translations. Text typed in the dashboard has no translation, so it is
shown as written; everything around it follows the page's language."""
import json
import os

from . import pages as P
from .data import ROOT
from .i18n import I18N_DIR, decorate, translate_page
from .util import read_text


def _finish(html, lang, url_path):
    html = html.replace('__LOGO_SYMBOL__', read_text(os.path.join(ROOT, 'zebracode', 'logo-symbol.html')), 1)
    dic = {} if lang == 'en' else json.loads(read_text(os.path.join(I18N_DIR, lang + '.json')))
    if lang != 'en':
        html = translate_page(html, lang, dic, set(), url_path)
    return decorate(html, lang, url_path, dic) if url_path != '/404.html' else html


def course(c, lang='en'):
    return _finish(P.course_page(c), lang, '/academy/courses/%s/' % c['slug'])


def not_found(lang='en'):
    return _finish(P.not_found(), lang, '/404.html')

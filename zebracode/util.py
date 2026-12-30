"""Small helpers shared by the generator. They reproduce the exact behaviour of the old Node
implementation (HTML escaping, encodeURIComponent, compact JSON) so generated pages stay byte-identical."""
import json
import re
from urllib.parse import quote

_ESC = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}


def esc(value):
    """Escape text for HTML. None becomes an empty string."""
    s = '' if value is None else str(value)
    return re.sub(r'[&<>"]', lambda m: _ESC[m.group(0)], s)


def dumps(obj):
    """Compact JSON with non-ASCII characters kept as-is (same output as JSON.stringify)."""
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def json_ld(obj):
    """A <script type="application/ld+json"> block; '<' is escaped so the data cannot close the tag."""
    return '<script type="application/ld+json">' + dumps(obj).replace('<', '\\u003c') + '</script>'


def enc(value):
    """encodeURIComponent."""
    return quote(str(value), safe="!*'()")


def pad2(n):
    return str(n).zfill(2)


def trim_desc(text, limit=158):
    """First `limit` characters, cut back to a word boundary and closed with an ellipsis."""
    if len(text) <= limit:
        return text
    return re.sub(r'\s+\S*\Z', '…', text[:limit], count=1)


def read_text(path):
    with open(path, 'r', encoding='utf-8', newline='') as fh:
        return fh.read()


def write_text(path, text):
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        fh.write(text)

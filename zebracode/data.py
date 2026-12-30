"""Loads the language-neutral site content from content/*.json.

Content that depends on a product launch is stored as {"$swiftmarket": {"on": ..., "off": ...}};
`resolve` picks the branch that matches the LAUNCHED flags in site.py."""
import json
import os

from .site import LAUNCHED

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'content')


def resolve(value):
    if isinstance(value, dict):
        if set(value.keys()) == {'$swiftmarket'}:
            branch = 'on' if LAUNCHED['swiftmarket'] else 'off'
            return resolve(value['$swiftmarket'][branch])
        return {k: resolve(v) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve(v) for v in value]
    return value


def _load(name):
    with open(os.path.join(CONTENT, name), 'r', encoding='utf-8') as fh:
        return resolve(json.load(fh))


SERVICES = [s for s in _load('services.json')['services'] if not s.get('hidden')]  # hidden services stay off the site everywhere
COURSES = _load('courses.json')['courses']
POSTS = _load('posts.json')['posts']
LOCAL = _load('local.json')['local']
_projects = _load('projects.json')
KINDS = _projects['kinds']
CATEGORIES = _projects['categories']
PROJECTS = [p for p in _projects['projects'] if not p.get('hidden')]  # hidden entries stay off the site everywhere

service_by_slug = {s['slug']: s for s in SERVICES}
project_by_slug = {p['slug']: p for p in PROJECTS}

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from http.server import BaseHTTPRequestHandler

from api._lib.core import quiet, serve
from api._lib.admin import subscriber_list


# Vercel's Python runtime looks for a literal ``class handler(BaseHTTPRequestHandler)``.
class handler(BaseHTTPRequestHandler):
    def _run(self):
        serve(self, subscriber_list)

    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = do_HEAD = do_OPTIONS = _run
    log_message = quiet

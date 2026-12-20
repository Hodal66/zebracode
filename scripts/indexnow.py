#!/usr/bin/env python3
"""Tell Bing (and other IndexNow search engines) about every page on the site.

Run after a deploy:  python3 scripts/indexnow.py
Or for specific paths: python3 scripts/indexnow.py /insights/new-post/
"""
import json
import os
import re
import sys
import urllib.request
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from zebracode.site import SITE  # noqa: E402


def main(argv):
    key = next((m.group(1) for f in os.listdir(ROOT) if (m := re.match(r"^([0-9a-f]{32})\.txt$", f))), None)
    if not key:
        raise SystemExit("IndexNow key file (32 hex chars + .txt) missing in the site root")
    if argv:
        paths = argv
    else:
        with open(os.path.join(ROOT, "scripts", "pages.json"), encoding="utf-8") as f:
            paths = json.load(f)
    url_list = [SITE["url"] + p for p in paths]
    payload = json.dumps({"host": urlsplit(SITE["url"]).netloc, "key": key,
                          "keyLocation": f"{SITE['url']}/{key}.txt", "urlList": url_list}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            status, reason, text = r.status, r.reason, ""
    except urllib.error.HTTPError as e:
        status, reason, text = e.code, e.reason, e.read().decode("utf-8", "replace")
    print(f"IndexNow: submitted {len(url_list)} URLs -> HTTP {status} {reason}")
    if status >= 300:
        print(text)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

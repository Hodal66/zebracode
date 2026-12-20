#!/usr/bin/env python3
"""Regenerate the whole website: python3 scripts/build.py   (add --today YYYY-MM-DD to pin the sitemap date)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from zebracode.build import main  # noqa: E402

if __name__ == '__main__':
    sys.exit(main())

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api._lib.core import make_handler
from api._lib.inquiry import handle

handler = make_handler(handle)

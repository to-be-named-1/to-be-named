"""Names that node.py imports, bound here under a condition or by means of one."""

import sys
from typing import Literal

if sys.platform == "win32":
    type Mode = Literal["fast"]
else:
    type Mode = Literal["full"]

if sys.platform == "win32":
    from datetime import date

type Day = date

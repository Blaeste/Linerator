"""Kit file, the same in Pushterator, Linerator and Printerator: change it in Pushterator, then run tools/sync_kit.py.

The terminal front-end: the text report, the full screen, and the tool of
the tester (tester.py: a visualizer, a comparator).

Unlike the core, this package prints, and it uses rich and textual, copied
into vendor/ so that nothing has to be installed. Importing it puts vendor/
first in Python's path, so its libraries come before any other ones.
"""

import sys
from pathlib import Path

VENDOR_DIR = Path(__file__).resolve().parent.parent.parent / "vendor"

if str(VENDOR_DIR) not in sys.path:
	sys.path.insert(0, str(VENDOR_DIR))

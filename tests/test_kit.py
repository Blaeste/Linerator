"""Kit file, the same in Pushterator, Linerator and Printerator: change it in Pushterator, then run tools/sync_kit.py.

The kit is untouched: each file KIT.sha256 lists is there, with that hash.
KIT.sha256 is written by Pushterator's tools/sync_kit.py: in Pushterator
(--self) after a change of a kit file, in the other testers when the kit is
copied there. A kit file changed anywhere else makes this test fail.
"""

import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "KIT.sha256"
HOW = ("change it in Pushterator, run tools/sync_kit.py --self there, then tools/sync_kit.py on each other tester "
	"(KIT.sha256 says from which commit)")

def entries(text):
	"""[(hash, path)] of a manifest in the format of sha256sum; a line starting with # is a comment."""
	found = []
	for line in text.splitlines():
		if line.strip() and not line.startswith("#"):
			value, _, path = line.partition("  ")
			found.append((value, path))
	return found

class TestTheKit(unittest.TestCase):

	def setUp(self):
		self.text = MANIFEST.read_text(encoding="utf-8")

	def test_the_manifest_says_where_the_kit_comes_from(self):
		self.assertTrue(self.text.startswith("# kit of pushterator"), self.text[:80])
		self.assertIn("tests/test_kit.py", [path for _, path in entries(self.text)])

	def test_each_kit_file_has_its_hash(self):
		wrong = [path for value, path in entries(self.text) if not (ROOT / path).is_file()
			or hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != value]
		self.assertEqual(wrong, [], f"kit files changed or missing: {', '.join(wrong)}. A kit file is the same in the "
			f"three testers: {HOW}.")

if __name__ == "__main__":
	unittest.main()

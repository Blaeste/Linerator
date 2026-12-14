"""Kit file, the same in Pushterator, Linerator and Printerator: change it in Pushterator, then run tools/sync_kit.py.

The kit is untouched: each file KIT.sha256 lists is there, with that hash.
KIT.sha256 is written by Pushterator's tools/sync_kit.py: in Pushterator
(--self) after a change of a kit file, in the other testers when the kit is
copied there, with libfterator's engine in its last section (--engine). A
kit file changed anywhere else makes this test fail, and says where it is
changed: in Pushterator, or in libfterator for the engine.
"""

import hashlib
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "KIT.sha256"
KIT_HOW = ("change it in Pushterator, run tools/sync_kit.py --self there, then tools/sync_kit.py on each other tester "
	"(KIT.sha256 says from which commit)")
ENGINE_HOW = ("change it in libfterator, then run Pushterator's tools/sync_kit.py with --engine on each tester that has "
	"it (KIT.sha256 says from which commit)")

def entries(text):
	"""[(section, hash, path)] of a manifest in the format of sha256sum: the section is "kit", or "engine" after
	the line # engine of libfterator; any other line starting with # is a comment."""
	found, section = [], "kit"
	for line in text.splitlines():
		if line.startswith("# engine of libfterator"):
			section = "engine"
		elif line.strip() and not line.startswith("#"):
			value, _, path = line.partition("  ")
			found.append((section, value, path))
	return found

def problems(text, root):
	"""What the manifest `text` finds wrong in the folder `root`: a sentence for the kit files missing or changed,
	one for the engine files, each saying where they are changed; [] when every file has its hash."""
	wrong = {"kit": [], "engine": []}
	for section, value, path in entries(text):
		file = Path(root) / path
		if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != value:
			wrong[section].append(path)
	found = []
	if wrong["kit"]:
		found.append(f"kit files changed or missing: {', '.join(wrong['kit'])}. A kit file is the same in the three "
			f"testers: {KIT_HOW}.")
	if wrong["engine"]:
		found.append(f"engine files changed or missing: {', '.join(wrong['engine'])}. The engine is libfterator's: "
			f"{ENGINE_HOW}.")
	return found

class TestTheKit(unittest.TestCase):

	def setUp(self):
		self.text = MANIFEST.read_text(encoding="utf-8")

	def test_the_manifest_says_where_the_kit_comes_from(self):
		self.assertTrue(self.text.startswith("# kit of pushterator"), self.text[:80])
		self.assertIn(("kit", "tests/test_kit.py"), [(section, path) for section, _, path in entries(self.text)])

	def test_each_kit_file_has_its_hash(self):
		found = problems(self.text, ROOT)
		self.assertEqual(found, [], "\n".join(found))

class TestTheMessages(unittest.TestCase):
	"""A file changed by hand: the message names it, and says where to change it, by section."""

	def test_a_kit_file_in_pushterator_an_engine_file_in_libfterator(self):
		with tempfile.TemporaryDirectory() as folder:
			root = Path(folder)
			(root / "engine").mkdir()
			for path in ("a.py", "b.py", "engine/alloc.c", "engine/guard.c"):
				(root / path).write_text(path, encoding="utf-8")

			def line(path, text=None):
				return f"{hashlib.sha256((text or path).encode()).hexdigest()}  {path}"

			text = "\n".join(["# kit of pushterator 1234", line("a.py"), line("b.py", "changed"), line("c.py"),
				"# engine of libfterator 5678 (v9.9.9)", line("engine/alloc.c"), line("engine/guard.c", "changed")])
			self.assertEqual(problems(text, root), [
				f"kit files changed or missing: b.py, c.py. A kit file is the same in the three testers: {KIT_HOW}.",
				f"engine files changed or missing: engine/guard.c. The engine is libfterator's: {ENGINE_HOW}.",
			])
			self.assertIn("change it in Pushterator, run tools/sync_kit.py --self", KIT_HOW)
			self.assertIn("change it in libfterator, then run Pushterator's tools/sync_kit.py with --engine", ENGINE_HOW)
			# Only the section that is wrong speaks.
			self.assertEqual(problems("\n".join(["# kit of pushterator 1234", line("a.py"),
				"# engine of libfterator 5678", line("engine/guard.c", "changed")]), root),
				[f"engine files changed or missing: engine/guard.c. The engine is libfterator's: {ENGINE_HOW}."])
			self.assertEqual(problems("\n".join(["# kit of pushterator 1234", line("a.py"),
				"# engine of libfterator 5678", line("engine/alloc.c")]), root), [])

if __name__ == "__main__":
	unittest.main()

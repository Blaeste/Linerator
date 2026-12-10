"""Kit file, renamed for each tester: change it where KIT.sha256 says the kit comes from, then run tools/sync_kit.py.

The French of Linerator: every text of t() and N_() translated, with the
same {fields}. The texts of the kit (its modules are those KIT.sha256
lists) are translated in liner/locales/kit/fr.json, the same in every
tester; those of the other modules in liner/locales/fr.json, which may also
give its own French for a text of the kit.
"""

import ast
import json
import string
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "liner"

def kit_modules():
	"""The modules of the package that are kit files (KIT.sha256)."""
	lines = (ROOT / "KIT.sha256").read_text(encoding="utf-8").splitlines()
	paths = [line.partition("  ")[2] for line in lines if line.strip() and not line.startswith("#")]
	return {ROOT / path for path in paths if path.startswith("liner/") and path.endswith(".py")}

def texts(paths):
	"""The first argument of each t() and N_() written as a string in the files `paths`."""
	found = set()
	for path in paths:
		for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
			if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("t", "N_")
					and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
				found.add(node.args[0].value)
	return found

def fields(text):
	return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name)

class TestFrench(unittest.TestCase):

	def setUp(self):
		modules = kit_modules()
		self.kit_texts = texts(modules)
		self.own_texts = texts(set(PACKAGE.rglob("*.py")) - modules) - self.kit_texts
		self.kit = json.loads((PACKAGE / "locales" / "kit" / "fr.json").read_text(encoding="utf-8"))
		self.catalog = json.loads((PACKAGE / "locales" / "fr.json").read_text(encoding="utf-8"))

	def test_the_kit_has_modules(self):
		self.assertIn(PACKAGE / "i18n.py", kit_modules())

	def test_every_text_of_the_kit_is_translated_in_its_catalog(self):
		self.assertEqual(sorted(text for text in self.kit_texts if not self.kit.get(text)), [])

	def test_every_other_text_is_translated(self):
		self.assertEqual(sorted(text for text in self.own_texts if not self.catalog.get(text)), [])

	def test_the_same_fields(self):
		wrong = [text for catalog in (self.kit, self.catalog) for text, value in catalog.items()
			if not text.startswith("_") and fields(value) != fields(text)]
		self.assertEqual(wrong, [])

	def test_no_translation_left_over(self):
		self.assertEqual(sorted(key for key in self.kit if not key.startswith("_") and key not in self.kit_texts), [])
		self.assertEqual(sorted(key for key in self.catalog if not key.startswith("_") and key not in self.own_texts
			and key not in self.kit_texts), [])

	def test_a_text_of_the_kit_given_again_is_said_otherwise(self):
		"""The catalog of the tester may give its own French for a text of the kit, never the same as the kit's."""
		self.assertEqual(sorted(key for key in self.catalog if key in self.kit and self.catalog[key] == self.kit[key]), [])

	def test_no_field_named_text(self):
		"""t(text, **fields): a field called text would clash with it."""
		self.assertEqual([text for text in self.kit_texts | self.own_texts if "text" in fields(text)], [])

	def test_the_catalog_of_the_tester_comes_first(self):
		from liner import i18n
		self.addCleanup(i18n.set_language, "en")
		i18n.set_language("fr")
		for text in self.kit_texts:
			self.assertEqual(i18n.t(text), self.catalog.get(text, self.kit[text]), text)
		for text in self.own_texts:
			self.assertEqual(i18n.t(text), self.catalog[text], text)

	def test_the_kit_is_not_a_language(self):
		from liner import i18n
		self.assertNotIn("kit", i18n.languages())

if __name__ == "__main__":
	unittest.main()

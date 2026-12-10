"""What the kit needs to know about Linerator: the project it tests, its texts, its steps, its options, its tool.

The kit is the set of files that are the same in Pushterator, Linerator and
Printerator: each one says so on its first line. Whatever differs between
the testers, they read here, in the tester's own tester.py. The contract,
so that nothing imports in a circle:
- like the rest of the core, the standard library only;
- at its top, this module imports only i18n, and modules of the tester that
  import no kit module other than i18n (here: names); anything else is
  imported inside the function that needs it;
- a kit module imports it at its top (`from . import tester`, or
  `from .. import tester` in cli/) and reads `tester.X` when it runs;
- the kit may also import the tester's names (suite_name, suite_rows) and
  engine (test_project): every tester has them, with that API.
"""

from .i18n import t

# The project of the subject, as the student names it.
PROJECT = "get_next_line"
# The line under the usage of --help.
DESCRIPTION = "A tester of get_next_line."

# What make builds at the root of the project: never copied (checks.Workspace). get_next_line has no Makefile.
BUILT = ()
# The file names that make a folder worth asking looks_like_project (find.iter_projects).
MARKERS = ("get_next_line.c",)

def looks_like_project(folder):
	"""True when `folder` has get_next_line.c."""
	from pathlib import Path
	return (Path(folder) / "get_next_line.c").is_file()

def failing_sizes(results):
	"""The BUFFER_SIZE of the tests of the lines that fail, in order: ["1", "10000000"]."""
	sizes = []
	for result in results:
		if result.bad and result.suite.startswith("buffer_"):
			size = result.suite[len("buffer_"):]
			if size not in sizes:
				sizes.append(size)
	return sizes

def notes(report):
	"""What the report says besides the tests, in the JSON and at the end of the report: the BUFFER_SIZE that fail."""
	sizes = failing_sizes(report.results)
	if not sizes:
		return []
	names = [t("by default") if size == "default" else size for size in sizes]
	return [t("The lines fail with BUFFER_SIZE: {sizes}", sizes=", ".join(names))]

def json_extra(report):
	"""What the JSON adds after "tests": nothing here."""
	return {}

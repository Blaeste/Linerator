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

# The project of the subject, as the student names it.
PROJECT = "get_next_line"
# The line under the usage of --help.
DESCRIPTION = "A tester of get_next_line."

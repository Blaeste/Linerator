"""Kit file, renamed for each tester: change it where KIT.sha256 says the kit comes from, then run tools/sync_kit.py.

The checks of the kit on the Makefile: the second make builds nothing, and reading what make would do changes
nothing in the copy.
"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from liner import checks

# FLAGS: more flags; DEPENDS: what a .o depends on, after its .c; FIRST: what comes first, for all and for program.
MAKEFILE = """CFLAGS = -Wall -Wextra -Werror FLAGS
OBJS = main.o

all: FIRST program

program: FIRST $(OBJS)
	cc $(CFLAGS) $(OBJS) -o $@

%.o: %.c DEPENDS
	cc $(CFLAGS) -c $< -o $@

clean:
	rm -f $(OBJS) $(OBJS:.o=.d)

fclean: clean
	rm -f program

re: fclean all

.PHONY: all clean fclean re

"""
INCLUDE = "-include $(OBJS:.o=.d)\n"
DEPENDENCIES = "%.d: %.c\n\tcc -MM $< -o $@\n\n" + INCLUDE

class TestTheMakefile(unittest.TestCase):

	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.project = Path(folder.name) / "project"
		self.project.mkdir()
		(self.project / "main.c").write_text("int\tmain(void)\n{\n\treturn (0);\n}\n")

	def workspace(self, extra="", flags="", depends="", first=("", "")):
		"""A workspace with the project built; `extra` is the end of its Makefile."""
		makefile = MAKEFILE.replace("FLAGS\n", f"{flags}\n", 1).replace("DEPENDS", depends)
		for name in first:
			makefile = makefile.replace("FIRST", name, 1)
		(self.project / "Makefile").write_text(makefile + extra)
		workspace = checks.Workspace(self.project)
		self.addCleanup(workspace.cleanup)
		status, output = workspace.make()
		self.assertEqual(status, 0, output)
		return workspace

	def files(self, workspace):
		"""Each file of the copy, and of the folder around it, with its date and what it holds."""
		return {path.relative_to(workspace.root).as_posix(): (path.lstat().st_mtime_ns, path.is_file() and path.read_bytes())
			for path in workspace.root.rglob("*")}

	def relink(self, workspace):
		"""The status of each check of the Makefile, as a tester asks them."""
		result = checks.ProjectResult()
		checks.compile_lines(workspace, result, "Makefile")
		checks.relink(workspace, result, "Makefile", "program")
		return {check.key: check.status for check in result.checks}

	def test_no_relink_with_dependency_files(self):
		for name, options in (("none", {}), ("-MMD", {"extra": INCLUDE, "flags": "-MMD -MP"}),
			("a rule", {"extra": DEPENDENCIES}),
			("a rule, and the .o depends on the .d", {"extra": DEPENDENCIES, "depends": "%.d"})):
			with self.subTest(name):
				self.assertEqual(self.relink(self.workspace(**options)),
					{"make.cc": "OK", "make.flags": "OK", "make.relink": "OK"})

	def test_a_relink_is_still_found(self):
		for name, options in (("the program", {"extra": "program: force\nforce:\n"}),
			("the .o", {"extra": "main.o: force\nforce:\n"}),
			("with a .d", {"extra": DEPENDENCIES + "main.o: force\nforce:\n", "depends": "%.d"})):
			with self.subTest(name):
				self.assertEqual(self.relink(self.workspace(**options))["make.relink"], "KO")

	def test_a_library_built_by_a_rule_of_another_name(self):
		"""No rule says how to make libft.a: what make would do can be read only where it is already built."""
		(self.project / "libft").mkdir()
		(self.project / "libft" / "Makefile").write_text("libft.a:\n\techo > libft.a\n")
		workspace = self.workspace("library:\n\tmake -C libft\n", first=("library", "libft/libft.a"))
		self.assertEqual(self.relink(workspace), {"make.cc": "OK", "make.flags": "OK", "make.relink": "OK"})

	def test_a_dry_run_changes_nothing_in_the_copy(self):
		"""Even with -n, make writes the .d again, and runs $(shell) and the lines with a +."""
		workspace = self.workspace("X := $(shell date +%N > shell.txt)\nplus:\n\t+date +%N > plus.txt\nall: plus\n" + DEPENDENCIES,
			depends="%.d")
		before = self.files(workspace)
		self.assertIn("project/plus.txt", before)
		status, output = workspace.dry_run("all")
		self.assertEqual(status, 0)
		self.assertIn("-c main.c -o main.o", output)
		self.assertEqual(self.files(workspace), before)

	def test_a_dry_run_is_asked_once(self):
		workspace = self.workspace()
		with mock.patch.object(checks.Workspace, "make", return_value=(0, "cc")) as make:
			self.assertEqual([workspace.dry_run("all"), workspace.dry_run("all"), workspace.dry_run("-C", "libft")], [(0, "cc")] * 3)
		self.assertEqual([call.args for call in make.call_args_list], [("-n", "-B", "all"), ("-n", "-B", "-C", "libft")])

	def test_the_scratch_copy_is_always_removed(self):
		workspace = self.workspace()
		before = self.files(workspace)
		project = {name: file for name, file in before.items() if name.startswith("project")}
		with workspace.scratch() as scratch:
			self.assertEqual(self.files(scratch), project)
			self.assertEqual(scratch.make("re")[0], 0)
		self.assertEqual(self.files(workspace), before)
		with workspace.scratch(clean=True) as scratch:
			self.assertEqual(sorted(path.name for path in scratch.path.iterdir()), ["Makefile", "main.c", "program"])
			self.assertEqual(scratch.make()[0], 0)
		self.assertEqual(self.files(workspace), before)
		for error in (KeyboardInterrupt, ValueError):
			with self.assertRaises(error), mock.patch.object(checks.Workspace, "make", side_effect=error):
				workspace.dry_run("all")
			self.assertEqual(self.files(workspace), before)
			with self.assertRaises(error), mock.patch("shutil.copystat", side_effect=error):
				workspace.dry_run("all")
			self.assertEqual(self.files(workspace), before)

	def read_only(self, folder):
		"""A folder with a file inside, where nothing can be written, made as it was when the test ends."""
		folder.mkdir()
		(folder / "file").write_text("a")
		folder.chmod(0o555)
		self.addCleanup(folder.chmod, 0o755)

	def test_read_only_folders_are_removed_too(self):
		"""One of the project, with another inside, and one that make leaves so."""
		self.read_only(self.project / "docs")
		(self.project / "docs").chmod(0o755)
		self.read_only(self.project / "docs" / "inside")
		(self.project / "docs").chmod(0o555)
		workspace = self.workspace("cache:\n\tmkdir cache && touch cache/file && chmod 555 cache\n", first=("cache", ""))
		before = self.files(workspace)
		for clean in (False, True):
			with workspace.scratch(clean) as scratch:
				self.assertEqual([oct((scratch.path / name).stat().st_mode & 0o777) for name in ("docs", "docs/inside", "cache")],
					["0o555"] * 3)
				self.assertTrue((scratch.path / "cache" / "file").is_file())
			self.assertEqual(self.files(workspace), before)
		self.assertEqual(self.relink(workspace), {"make.cc": "OK", "make.flags": "OK", "make.relink": "OK"})
		workspace.cleanup()
		self.assertFalse(workspace.root.exists())

	def test_what_a_link_points_to_is_never_changed(self):
		"""It may be a real folder of the student, read-only or not."""
		outside = self.project.parent / "outside"
		self.read_only(outside)
		(self.project / "docs").symlink_to(outside)
		(self.project / "file").symlink_to(outside / "file")
		workspace = self.workspace("cache:\n\tmkdir cache && ln -s $(shell cd docs && pwd -P) cache/link && chmod 555 cache\n",
			first=("cache", ""))
		with workspace.scratch() as scratch:
			self.assertEqual([(scratch.path / link).resolve() for link in ("docs", "cache/link")], [outside.resolve()] * 2)
		workspace.cleanup()
		self.assertFalse(workspace.root.exists())
		self.assertEqual(oct(outside.stat().st_mode & 0o777), "0o555")
		self.assertEqual((outside / "file").read_text(), "a")

	def test_make_is_read_in_the_copy_itself_when_something_there_cannot_be_copied(self):
		"""Never in a scratch copy without it: make would stop there, before the commands that come after."""
		for name, leaves in (("pipe", "mkfifo pipe"), ("secret", "touch secret && chmod 000 secret"),
			("closed", "mkdir closed && chmod 000 closed")):
			for flags, status in (("-Wall -Wextra -Werror", "OK"), ("", "KO")):
				with self.subTest(name, flags=flags):
					if name != "pipe" and os.geteuid() == 0:
						self.skipTest("nothing is forbidden to root")
					workspace = self.workspace(f"{name}:\n\t{leaves}\nlast.o: main.c\n\tcc {flags} -c main.c -o last.o\n",
						first=(name, f"{name} last.o"))
					for clean in (False, True):
						with self.assertRaises(OSError), workspace.scratch(clean):
							pass
					self.assertEqual(self.relink(workspace), {"make.cc": "OK", "make.flags": status, "make.relink": "OK"})
					self.assertEqual([path.name for path in workspace.root.iterdir()], ["project"])
					workspace.cleanup()
					self.assertFalse(workspace.root.exists())

	def test_make_is_read_in_the_copy_itself_when_there_is_no_room_for_another(self):
		workspace = self.workspace()
		with mock.patch("shutil.copytree", side_effect=OSError("No space left on device")):
			self.assertEqual(self.relink(workspace), {"make.cc": "OK", "make.flags": "OK", "make.relink": "OK"})

	def test_a_dry_run_names_the_folders_of_the_copy(self):
		"""Not those of the scratch copy, that is no longer there."""
		workspace = self.workspace("library:\n\t@echo $(CURDIR)/libft\n")
		status, output = workspace.dry_run("library")
		self.assertEqual(status, 0)
		self.assertIn(f"echo {workspace.path.resolve()}/libft\n", output)
		self.assertNotIn("scratch", output)

if __name__ == "__main__":
	unittest.main()

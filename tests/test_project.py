"""The project: its files at the root, the header, the build with and without BUFFER_SIZE, what is forbidden."""

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from liner.project import Workspace, check_project
from tests.fakes import make_project

GOOD_README = """*This project has been created as part of the 42 curriculum by alice.*

## Description
Reads a file one line at a time.

## Instructions
cc -Wall -Wextra -Werror -D BUFFER_SIZE=42 get_next_line.c get_next_line_utils.c main.c

## Resources
man 2 read. AI was used to review the README.

## Algorithm
A static buffer keeps what was read after the newline, for the next call.
"""

def fake_norminette(folder, output, code):
	path = Path(folder) / "norminette"
	path.write_text(f"#!/bin/sh\necho '{output}'\nexit {code}\n")
	path.chmod(path.stat().st_mode | stat.S_IXUSR)
	return path

class ProjectTestCase(unittest.TestCase):

	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.folder = Path(folder.name)

	def project(self, mode="good", bonus=False):
		project = make_project(self.folder / "p", mode, bonus=bonus)
		(project / "README.md").write_text(GOOD_README)
		return project

	def checks(self, project, norminette=None):
		workspace = Workspace(project)
		self.addCleanup(workspace.cleanup)
		result = check_project(workspace, norminette=norminette or str(self.folder / "none"))
		return {check.key: check for check in result.checks}

class TestTheFiles(ProjectTestCase):

	def test_a_project_that_follows_the_subject(self):
		checks = self.checks(self.project())
		for key in ("files.mandatory", "header.prototype", "build.with_buffer_size", "build.without_buffer_size",
				"code.libft", "code.globals"):
			self.assertEqual(checks[key].status, "OK", (key, checks[key].detail))
		self.assertEqual(checks["files.bonus"].status, "SKIP")
		self.assertEqual(checks["norm"].status, "SKIP")

	def test_a_missing_file(self):
		project = self.project()
		(project / "get_next_line_utils.c").unlink()
		checks = self.checks(project)
		self.assertEqual(checks["files.mandatory"].status, "KO")
		self.assertIn("get_next_line_utils.c", checks["files.mandatory"].detail)

	def test_no_prototype_in_the_header(self):
		project = self.project()
		(project / "get_next_line.h").write_text("#ifndef GET_NEXT_LINE_H\n# define GET_NEXT_LINE_H\n#endif\n")
		self.assertEqual(self.checks(project)["header.prototype"].status, "KO")

	def test_the_libft_used(self):
		project = self.project()
		(project / "libft").mkdir()
		self.assertEqual(self.checks(project)["code.libft"].status, "KO")

	def test_the_bonus_files_and_their_statics(self):
		checks = self.checks(self.project(bonus=True))
		self.assertEqual(checks["files.bonus"].status, "OK")
		self.assertEqual(checks["bonus.static"].status, "OK", checks["bonus.static"].detail)
		checks = self.checks(make_project(self.folder / "two", "two_statics", bonus=True))
		self.assertEqual(checks["bonus.static"].status, "KO")

	def test_functions_of_the_libc_that_are_not_allowed(self):
		"""The fake reads with stdio: fdopen, getc... are not read, malloc and free."""
		checks = self.checks(self.project())
		self.assertEqual(checks["code.externals"].status, "KO")
		self.assertIn("fdopen", checks["code.externals"].detail)
		checks = self.checks(make_project(self.folder / "lseek", "reads_all"))
		self.assertIn("lseek", checks["code.externals"].detail)

	def test_the_norm(self):
		checks = self.checks(self.project(), norminette=str(fake_norminette(self.folder, "Error!", 1)))
		self.assertEqual(checks["norm"].status, "KO")

class TestTheBuild(ProjectTestCase):

	def test_a_warning_breaks_the_build(self):
		project = self.project()
		with (project / "get_next_line_utils.c").open("a") as utils:
			utils.write("int\tunused(void)\n{\n\tint\tx;\n\treturn (0);\n}\n")
		checks = self.checks(project)
		self.assertEqual(checks["build.with_buffer_size"].status, "KO")
		self.assertIn("unused", checks["build.with_buffer_size"].detail)

	def test_buffer_size_needed(self):
		project = self.project()
		source = (project / "get_next_line.c").read_text().replace("#ifndef BUFFER_SIZE\n# define BUFFER_SIZE 42\n#endif\n", "")
		(project / "get_next_line.c").write_text(source + "\nint\tsize(void)\n{\n\treturn (BUFFER_SIZE);\n}\n")
		checks = self.checks(project)
		self.assertEqual(checks["build.with_buffer_size"].status, "OK")
		self.assertEqual(checks["build.without_buffer_size"].status, "KO")

class TestTheReadme(ProjectTestCase):

	def checks_with(self, readme):
		project = self.project()
		if readme is None:
			(project / "README.md").unlink()
		else:
			(project / "README.md").write_text(readme)
		return self.checks(project)

	def test_a_good_readme(self):
		checks = self.checks_with(GOOD_README)
		for key in ("readme.exists", "readme.first_line", "readme.sections", "readme.ai", "readme.algorithm"):
			self.assertEqual(checks[key].status, "OK", (key, checks[key].detail))

	def test_no_readme(self):
		self.assertEqual(self.checks_with(None)["readme.exists"].status, "KO")

	def test_the_first_line_not_in_italics(self):
		checks = self.checks_with(GOOD_README.replace("*This project", "This project", 1))
		self.assertEqual(checks["readme.first_line"].status, "KO")

	def test_a_section_missing(self):
		checks = self.checks_with(GOOD_README.replace("## Instructions", "## How"))
		self.assertEqual(checks["readme.sections"].status, "KO")
		self.assertIn("Instructions", checks["readme.sections"].detail)

	def test_no_ai_and_no_algorithm(self):
		readme = GOOD_README.replace("AI was used to review the README.", "").split("## Algorithm")[0]
		checks = self.checks_with(readme)
		self.assertEqual(checks["readme.ai"].status, "WARN")
		self.assertEqual(checks["readme.algorithm"].status, "WARN")

GOOD = "int\tmain(void)\n{\n\treturn (0);\n}\n"
BAD = "/* BAD_NORM */\n" + GOOD
# A fake norminette: Error! for each file that holds BAD_NORM, OK! for the others; the files given, in a log.
JUDGE = """#!/bin/sh
code=0
for file in "$@"; do
	echo "$file" >> "LOG"
	if grep -q BAD_NORM "$file"; then echo "$file: Error!"; code=1; else echo "$file: OK!"; fi
done
exit $code
"""
GIT_LABEL = "Norminette on the .c and .h files git would push"
ALL_LABEL = "Norminette on all the .c and .h files"

@unittest.skipUnless(shutil.which("git"), "git is not installed")
class TestTheNormOfWhatGitWouldPush(ProjectTestCase):
	"""In a git repository, the norm of the files git would push only; without git, of every .c and .h."""
	name = "get_next_line"

	def setUp(self):
		super().setUp()
		self.folder = self.folder.resolve()
		# git reads neither the config of the user nor a repository above the folder of the test.
		patcher = mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
			"XDG_CONFIG_HOME": str(self.folder), "GIT_CEILING_DIRECTORIES": str(self.folder)})
		patcher.start()
		self.addCleanup(patcher.stop)
		for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
			os.environ.pop(name, None)

	def tree(self, files, inside=""):
		"""A project with `files` ({path: text}), in self.folder/<inside>/<name>."""
		project = self.folder / inside / self.name
		for name, text in files.items():
			(project / name).parent.mkdir(parents=True, exist_ok=True)
			(project / name).write_text(text)
		return project

	def git(self, folder, *args):
		subprocess.run(["git", "-C", str(folder), "-c", "user.name=test", "-c", "user.email=test@example.com",
			"-c", "protocol.file.allow=always", *args], check=True, capture_output=True)

	def norm(self, project):
		"""The norm check, and the files the norminette was given, relative to the copy."""
		log = self.folder / "checked"
		norminette = self.folder / "norminette"
		norminette.write_text(JUDGE.replace("LOG", str(log)))
		norminette.chmod(norminette.stat().st_mode | stat.S_IXUSR)
		workspace = Workspace(project)
		self.addCleanup(workspace.cleanup)
		check = {item.key: item for item in check_project(workspace, norminette=str(norminette)).checks}["norm"]
		lines = log.read_text().splitlines() if log.exists() else []
		return check, sorted(Path(line).relative_to(workspace.path).as_posix() for line in lines)

	def test_an_ignored_file_is_not_checked(self):
		project = self.tree({"main.c": GOOD, "header.h": GOOD, ".gitignore": "test_main.c\nscratch/\n",
			"test_main.c": BAD, "scratch/try.c": BAD, "scratch/try.h": BAD})
		self.git(project, "init")
		self.git(project, "add", "main.c", ".gitignore")
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("OK", GIT_LABEL), check.detail)
		self.assertEqual(checked, ["header.h", "main.c"])

	def test_an_untracked_file_not_ignored_is_checked(self):
		project = self.tree({"main.c": GOOD, "test_main.c": BAD})
		self.git(project, "init")
		self.git(project, "add", "main.c")
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("KO", GIT_LABEL))
		self.assertIn("test_main.c: Error!", check.detail)
		self.assertEqual(checked, ["main.c", "test_main.c"])

	def test_a_tracked_file_is_checked_even_if_ignored(self):
		project = self.tree({"main.c": GOOD, ".gitignore": "*_test.c\ngone.c\n", "main_test.c": BAD, "gone.c": GOOD})
		self.git(project, "init")
		self.git(project, "add", "-f", "main.c", "main_test.c", "gone.c")
		# Tracked, but no longer there: never given to the norminette.
		(project / "gone.c").unlink()
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("KO", GIT_LABEL))
		self.assertIn("main_test.c: Error!", check.detail)
		self.assertEqual(checked, ["main.c", "main_test.c"])

	def test_a_project_in_a_folder_of_a_repository(self):
		project = self.tree({"main.c": GOOD, "tests/test.c": BAD}, inside="cursus")
		(self.folder / "cursus" / ".gitignore").write_text(f"{self.name}/tests/\n")
		(self.folder / "cursus" / "other").mkdir()
		(self.folder / "cursus" / "other" / "other.c").write_text(BAD)
		self.git(self.folder / "cursus", "init")
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("OK", GIT_LABEL), check.detail)
		self.assertEqual(checked, ["main.c"])

	def test_a_repository_cloned_inside_is_not_checked(self):
		project = self.tree({"main.c": GOOD, "some_tester/tester.c": BAD})
		self.git(project / "some_tester", "init")
		self.git(project / "some_tester", "add", "tester.c")
		self.git(project, "init")
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("OK", GIT_LABEL), check.detail)
		self.assertEqual(checked, ["main.c"])

	def test_the_files_of_a_submodule_are_checked(self):
		library = self.folder / "library"
		library.mkdir()
		(library / "ft_lib.c").write_text(BAD)
		self.git(library, "init")
		self.git(library, "add", "ft_lib.c")
		self.git(library, "commit", "-m", "library")
		project = self.tree({"main.c": GOOD})
		self.git(project, "init")
		self.git(project, "submodule", "add", str(library), "lib")
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("KO", GIT_LABEL))
		self.assertIn("lib/ft_lib.c: Error!", check.detail)
		self.assertEqual(checked, ["lib/ft_lib.c", "main.c"])

	def test_without_git_every_file_is_checked(self):
		project = self.tree({"main.c": GOOD, ".gitignore": "test_main.c\n", "test_main.c": BAD,
			"scratch/try.c": BAD, ".hidden/hidden.c": BAD})
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("KO", ALL_LABEL))
		self.assertIn("test_main.c: Error!", check.detail)
		self.assertEqual(checked, ["main.c", "scratch/try.c", "test_main.c"])

	def test_when_git_fails_every_file_is_checked(self):
		project = self.tree({"main.c": GOOD, ".gitignore": "test_main.c\n", "test_main.c": BAD})
		self.git(project, "init")
		bin_folder = self.folder / "bin"
		bin_folder.mkdir()
		(bin_folder / "git").write_text("#!/bin/sh\necho 'fatal: detected dubious ownership' >&2\nexit 128\n")
		(bin_folder / "git").chmod(0o755)
		os.environ["PATH"] = f"{bin_folder}{os.pathsep}{os.environ['PATH']}"
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("KO", ALL_LABEL))
		self.assertEqual(checked, ["main.c", "test_main.c"])

	def test_a_project_the_repository_ignores_whole_is_checked_whole(self):
		project = self.tree({"main.c": GOOD, "test_main.c": BAD}, inside="home")
		(self.folder / "home" / ".gitignore").write_text(f"{self.name}/\n")
		self.git(self.folder / "home", "init")
		check, checked = self.norm(project)
		self.assertEqual((check.status, check.label), ("KO", ALL_LABEL))
		self.assertEqual(checked, ["main.c", "test_main.c"])

if __name__ == "__main__":
	unittest.main()

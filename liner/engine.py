"""The whole run of Linerator: the project, then the tests.

test_project gives a Report. on_event(kind, data), when given, is called
as things happen, with the events of --stream: start, step (subject: the
project; tests), check, plan (the number of runs to come and the rows of
the panel; it may come again, smaller), phase (lines, limits... : what the
tests are doing), test, error.
"""

from pathlib import Path

from liner import NAME, __version__
from liner.build import Builder
from liner.i18n import language, t
from liner.judge import Result
from liner.names import suite_rows
from liner.project import Workspace, check_project
from liner.report import Report, check_dict, fail, plan_dict, test_dict
from liner.suite import plan, run_suite

def test_project(source, seed=42, timeout=10, norminette="norminette", steps=None, on_event=None, keep=False,
		workers=None):
	"""Test the get_next_line of the folder `source`."""
	emit = on_event or (lambda kind, data: None)
	source = Path(source).expanduser()
	report = Report(project=source, seed=seed)
	emit("start", {"tester": NAME, "version": __version__, "lang": language()})
	if not source.is_dir():
		return fail(report, emit, t("Folder not found: {path}", path=source), "")
	workspace = Workspace(source)
	try:
		emit("step", {"step": "subject"})
		project = check_project(workspace, norminette, on_check=lambda check: emit("check", check_dict(check)))
		report.checks = project.checks
		files = next(check for check in project.checks if check.key == "files.mandatory")
		if files.status != "OK":
			return fail(report, emit, t("The files of get_next_line are not at the root: the tests cannot run."),
				files.detail)
		build = next(check for check in project.checks if check.key == "build.with_buffer_size")
		if build.status != "OK":
			return fail(report, emit, t("get_next_line does not compile: the tests cannot run."), build.detail)
		builder = Builder(workspace.path, workspace.root / "build")
		bonus = Builder(workspace.path, workspace.root / "build", bonus=True) if project.bonus else None
		suites = plan(steps, bonus is not None)
		report.suites = suite_rows(suites)
		emit("plan", plan_dict(suites, report.suites))
		emit("step", {"step": "tests"})
		for event in run_suite(builder, workspace.root / "run", bonus, seed=seed, timeout=timeout, steps=steps,
				workers=workers):
			if isinstance(event, Result):
				report.results.append(event)
				emit("test", test_dict(event))
			elif event[0] == "fewer":
				suites = [(key, count - event[2] if key == event[1] else count) for key, count in suites]
				report.suites = suite_rows(suites)
				emit("plan", plan_dict(suites, report.suites))
			else:
				emit("phase", {"phase": event[1]})
		return report
	finally:
		if keep:
			report.workspace = workspace
		else:
			workspace.cleanup()

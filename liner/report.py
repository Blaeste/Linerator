"""Kit file, the same in Pushterator, Linerator and Printerator: change it in Pushterator, then run tools/sync_kit.py.

What a run found (Report), and the results for other tools (42pal): the JSON of --json (format 1, like
libfterator) and --stream.

The JSON is written even when nothing could run. Its fields are those of
libfterator, plus the operations and the level of a test when it has them,
what tester.json_extra adds (the benchmarks of a tester that has some), and
"suites": the name of each suite and the rows of the panel
(names.suite_rows), so that 42pal shows them like the tester does. The
notes are what tester.notes says besides the tests.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import NAME, __version__, tester

JSON_FORMAT = 1

@dataclass
class Report:
	"""What a run found: the checks of the subject and the results of the tests, or why the tests could not run."""
	checks: list = field(default_factory=list)
	results: list = field(default_factory=list)
	# (title, detail) when the tests could not run.
	error: tuple = None
	project: Path = None
	seed: int = 42
	# The copy where the project was built, kept for the tool of the tester (keep=True).
	workspace: object = None
	# The rows of the panel: a row a suite (names.suite_rows).
	suites: list = field(default_factory=list)
	# What the report says besides the tests (no bonus rule...).
	notes: list = field(default_factory=list)

	@property
	def conformity_score(self):
		counted = [check for check in self.checks if check.status in ("OK", "KO")]
		return sum(check.status == "OK" for check in counted), len(counted)

	@property
	def test_score(self):
		"""The tests passed out of those counted: an undefined case (INFO) is not; a warning passes."""
		counted = [result for result in self.results if result.status != "INFO"]
		return sum(not result.bad for result in counted), len(counted)

	@property
	def passed(self):
		return (self.error is None and all(check.status != "KO" for check in self.checks)
			and not any(result.bad for result in self.results))

def fail(report, emit, title, detail):
	"""The tests cannot run: why, in the report and as an error event."""
	report.error = (title, detail)
	emit("error", {"title": title, "detail": detail})
	return report

def check_dict(check):
	return {"key": check.key, "group": check.group, "label": check.label, "status": check.status,
		"detail": check.detail}

def test_dict(result):
	"""A test for the JSON: its operations and its level only when it has them (a run of a benchmark)."""
	data = {"name": result.name, "status": result.status, "detail": result.detail, "ms": result.ms}
	for key in ("ops", "level"):
		if getattr(result, key, None) is not None:
			data[key] = getattr(result, key)
	return data

def plan_dict(suites, rows):
	"""The plan event: the number of tests to come ([(suite, tests)]), and the rows of the panel."""
	return {"tests": sum(count for _, count in suites), "suites": rows}

def to_dict(report, lang="en"):
	error = {"title": report.error[0], "detail": report.error[1]} if report.error else None
	return {
		"format": JSON_FORMAT,
		"tester": NAME,
		"version": __version__,
		"lang": lang,
		"seed": report.seed,
		"log": None,
		"error": error,
		"notes": tester.notes(report),
		"conformity": [check_dict(check) for check in report.checks],
		"tests": [test_dict(result) for result in report.results],
		**tester.json_extra(report),
		"suites": report.suites,
	}

def to_json(report, path, lang="en"):
	Path(path).write_text(json.dumps(to_dict(report, lang), ensure_ascii=False, indent=1), encoding="utf-8")

class Stream:
	"""--stream: each event on a line of JSON, as it comes."""

	def __init__(self, out):
		self.out = out

	def __call__(self, kind, data):
		self.out.write(json.dumps({"event": kind, **data}, ensure_ascii=False) + "\n")
		self.out.flush()

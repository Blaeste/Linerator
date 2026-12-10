"""Kit file, the same in Pushterator, Linerator and Printerator: change it in Pushterator, then run tools/sync_kit.py.

How the tester looks: the report and the progress, as rich Texts, for the terminal and the full screen.

The style is the one of 42pal: green for what passes, red for what fails,
violet for what matters. What the tests are doing (tester.PHASES) and the
suites of benchmarks (tester.BENCHMARKS, drawn as bars) come from tester.py.
"""

from pathlib import Path

from rich.panel import Panel
from rich.text import Text

from .. import NAME, tester
from ..i18n import N_, t
from ..names import suite_name

# The style of each status; any other one (FAIL, CRASH, LEAK...) is a failure.
STYLES = {"OK": "green", "PASS": "green", "KO": "red", "WARN": "yellow", "SKIP": "dim", "INFO": "cyan"}

ACCENT = "bold #a5b4fc"

# Said at the bottom of the home screen and at the end of the report.
DISCLAIMER = N_("A helper tool, not an oracle: it does not cover every test of the evaluation. Test your project yourself too.")

def short_path(path):
	"""`path` with ~ for the home folder."""
	path = Path(path)
	home = Path.home()
	if path == home:
		return "~"
	if home in path.parents:
		return "~/" + path.relative_to(home).as_posix()
	return path.as_posix()

def status(word):
	return Text(f"{word:8}", style=STYLES.get(word, "red"))

def leader(name, width=30):
	"""`name` then dots up to `width`."""
	text = Text("  " + name + " ")
	text.append("." * max(2, width - len(name)), style="dim")
	return text

def score(passed, total):
	return Text(f" {passed}/{total}", style="green" if passed == total else "red")

def details(text, indent=12, lines=4):
	return [Text(" " * indent + line, style="dim") for line in text.splitlines()[:lines]]

# The color of each level of the benchmarks, and of not validated (None), in the visualizer.
LEVEL_STYLES = {"excellent": "bold green", "good": "bold #a3e635", "pass": "bold yellow", None: "bold red"}

def suites(results):
	"""[(suite, [results])] in the order of the results, the benchmarks and the undefined cases apart."""
	grouped = []
	for result in results:
		if result.suite in tester.BENCHMARKS or result.suite == "info":
			continue
		if not grouped or grouped[-1][0] != result.suite:
			grouped.append((result.suite, []))
		grouped[-1][1].append(result)
	return grouped

def check_lines(checks):
	lines, group = [], None
	for check in checks:
		if check.group != group:
			group = check.group
			lines.append(Text("  " + group, style="bold"))
		line = Text("    ")
		line.append_text(status(check.status))
		line.append(check.label)
		lines.append(line)
		if check.status != "OK" and check.detail:
			lines += details(check.detail, indent=14, lines=6)
	return lines

def result_line(result):
	line = Text("    ")
	line.append_text(status(result.status))
	line.append(result.name.split("/", 1)[-1])
	return [line] + details(result.detail, lines=3)

# The colors of the cells of the panel, and of the levels of the benchmarks (the best first).
CELL_GOOD, CELL_BAD, CELL_WAITING = "#4ade80", "#f87171", "#2a2f3a"
LEVEL_COLORS = ("#4ade80", "#a3e635", "#fbbf24")
BARS = "▁▂▃▄▅▆▇█"

def row_level(row, count):
	"""The level of `count` in a row of benchmarks: the best one it is under, or None (not validated)."""
	return next((level for level in row["levels"] if count < level["under"]), None)

def level_color(row, level):
	if level is None:
		return CELL_BAD
	index = [other["key"] for other in row["levels"]].index(level["key"])
	return LEVEL_COLORS[min(index, len(LEVEL_COLORS) - 1)]

def _cells(text, row, results, width, label_room):
	"""A row of cells: its label, a cell a test (green, red, or waiting), its score."""
	label = row["label"] if len(row["label"]) <= label_room else row["label"][:label_room - 1] + "…"
	text.append("\n " + label.ljust(label_room) + " ", style="#d1d5db")
	passed = [result[0] for result in results]
	tests = max(row["tests"], len(passed), 1)
	cells = min(tests, max(4, width - label_room - 10))
	for cell in range(cells):
		part = passed[cell * tests // cells:(cell + 1) * tests // cells]
		covered = (cell + 1) * tests // cells - cell * tests // cells
		if False in part:
			style = CELL_BAD
		elif part and len(part) == covered:
			style = CELL_GOOD
		else:
			style = CELL_WAITING
		text.append("■", style=style)
	if passed:
		bad = passed.count(False)
		finished = len(passed) >= row["tests"]
		text.append(f" {len(passed) - bad}/{len(passed)}", style=CELL_BAD if bad else CELL_GOOD if finished else "#9ca3af")

def _bars(text, row, results, width):
	"""A row of benchmarks: its label and the level of its worst run, a bar a run, the counts, the levels."""
	counts = [ops for _, ops in results if ops is not None]
	limits = " · ".join(f"{level['name']} <{level['under']}" for level in row["levels"])
	text.append("\n " + row["label"], style="bold")
	if not counts:
		text.append("\n " + t("waiting…"), style="dim")
		text.append("\n " + limits, style="#4b5563")
		return
	level = row_level(row, max(counts))
	text.append("   " + (level["name"] if level else t("not validated")), style=f"bold {level_color(row, level)}")
	limit = row["levels"][-1]["under"]
	text.append("\n ")
	for count in counts[-(width - 2):]:
		text.append(BARS[min(len(BARS) - 1, count * len(BARS) // limit)], style=level_color(row, row_level(row, count)))
	text.append("\n " + t("best {best} · average {average} · worst {worst}", best=min(counts),
		average=round(sum(counts) / len(counts)), worst=max(counts)), style="#9ca3af")
	text.append("\n " + limits, style="#4b5563")

def suites_panel(rows, done, width=44, label_width=22):
	"""The panel of the suites: groups of rows, drawn as they come.

	rows: names.suite_rows (or the "suites" of the JSON); done: {suite:
	[(passed, operations), ...]}. A row of cells has a cell a test: green
	when it passed, red when it failed, dim while waiting; with more tests
	than room, a cell stands for several (red when one failed). A row of
	benchmarks has a bar a run, as high as its operations, in the color of
	its level. 42pal draws the same from the JSON.
	"""
	text, group = Text(), None
	for row in rows:
		first = row["group"] != group
		if first:
			group = row["group"]
			if text:
				text.append("\n\n")
			text.append(group, style="bold")
			label_room = min(label_width, max(len(other["label"]) for other in rows if other["group"] == group))
		results = done.get(row["key"], [])
		if row.get("levels"):
			if not first:
				text.append("\n")
			_bars(text, row, results, width)
		else:
			_cells(text, row, results, width, label_room)
	return text

def bars_lines(rows, results):
	"""The benchmarks in the report: each row, its level and its counts, a bar to the lowest level and the next one."""
	lines, group = [], None
	for row in rows:
		if not row.get("levels"):
			continue
		if row["group"] != group:
			group = row["group"]
			lines.append(Text("\n" + group, style="bold"))
		runs = [result for result in results if result.suite == row["key"]]
		counts = [result.ops for result in runs if result.ops is not None]
		if counts:
			worst = max(counts)
			level = row_level(row, worst)
			line = Text(f"  {row['label']:14}")
			name = Text(level["name"] if level else t("not validated"), style=f"bold {level_color(row, level)}")
			line.append_text(name)
			line.append(" " * max(1, 11 - len(name.plain)))
			line.append(t("best {best} · average {average} · worst {worst}", best=min(counts),
				average=round(sum(counts) / len(counts)), worst=worst))
			lines.append(line)
			target = Text(" " * 16)
			filled = min(12, round(12 * worst / row["levels"][-1]["under"]))
			target.append("━" * filled, style=level_color(row, level))
			target.append("─" * (12 - filled), style="dim")
			better = row["levels"][:row["levels"].index(level)] if level else row["levels"]
			if better:
				target.append(" " + t("{level} under {count} {unit}", level=better[-1]["name"], count=better[-1]["under"],
					unit=row.get("unit", "")).rstrip(), style="dim")
			lines.append(target)
		for result in runs:
			if result.bad and result.ops is None:
				lines += result_line(result)
	return lines

def suite_lines(suite, results):
	"""A suite: its score, then its failures and its warnings; one line when they all fail the same way."""
	counted = [result for result in results if result.status != "INFO"]
	bad = [result for result in counted if result.bad]
	line = leader(suite_name(suite))
	if not counted:
		line.append(" " + t("not measured"), style="dim")
		return [line] + details(results[0].detail, indent=4, lines=1)
	line.append_text(score(len(counted) - len(bad), len(counted)))
	lines = [line]
	if len(bad) > 2 and len(bad) == len(counted) and len({result.detail for result in bad}) == 1:
		same = Text("    ")
		same.append_text(status(bad[0].status))
		same.append(t("all {count}", count=len(bad)))
		return lines + [same] + details(bad[0].detail, lines=2)
	# The failures, then the warnings (not counted, but to look at).
	shown = bad + [result for result in results if result.status == "WARN"]
	for result in shown[:10]:
		lines += result_line(result)
	if len(shown) > 10:
		lines.append(Text("    " + t("… and {count} more", count=len(shown) - 10), style="dim"))
	return lines

def report_lines(report, name=NAME):
	"""The whole report: the project, the tests by suite, the benchmarks, the undefined cases, the notes, the verdict."""
	head = Text(name, style=ACCENT)
	if report.project is not None:
		head.append(f" · {short_path(report.project)}", style="dim")
	lines = [head]
	if report.checks:
		passed, counted = report.conformity_score
		section = Text("\n" + t("The subject"), style="bold")
		section.append_text(score(passed, counted))
		lines.append(section)
		lines += check_lines(report.checks)
	if report.error is not None:
		title, detail = report.error
		lines.append(Text("\n✗ " + title, style="bold red"))
		if detail:
			lines.append(Panel(Text(detail), border_style="red"))
	grouped = suites(report.results)
	if grouped:
		passed, total = report.test_score
		section = Text("\n" + t("The tests"), style="bold")
		section.append_text(score(passed, total))
		lines.append(section)
		for suite, results in grouped:
			lines += suite_lines(suite, results)
	lines += bars_lines(report.suites, report.results)
	info = [result for result in report.results if result.suite == "info"]
	if info:
		lines.append(Text("\n" + t("Undefined cases, not counted"), style="bold"))
		for result in info:
			line = leader(result.name.split("/", 1)[-1])
			line.append(" " + result.detail, style="cyan")
			lines.append(line)
	lines += [Text("! " + note, style="yellow") for note in tester.notes(report)]
	lines.append(Text())
	lines.append(verdict(report))
	lines.append(Text("\n" + t(DISCLAIMER), style="dim italic"))
	return lines

def verdict(report):
	"""✓ OK or ✗ KO, with the scores, and the level of each benchmark."""
	text = Text("✓ OK" if report.passed else "✗ KO", style="bold green" if report.passed else "bold red")
	scores = []
	if report.checks:
		scores.append(t("subject {passed}/{total}", passed=report.conformity_score[0], total=report.conformity_score[1]))
	if report.results:
		scores.append(t("tests {passed}/{total}", passed=report.test_score[0], total=report.test_score[1]))
	for row in report.suites:
		if not row.get("levels"):
			continue
		counts = [result.ops for result in report.results if result.suite == row["key"] and result.ops is not None]
		if counts:
			level = row_level(row, max(counts))
			scores.append(f"{row['short']}: {level['name'] if level else t('not validated')}")
	if scores:
		text.append("  " + " · ".join(scores))
	return text

class Progress:
	"""What the run has done so far, from its events: for a spinner or a header."""

	def __init__(self):
		self.step = ""
		self.phase = ""
		self.checks = 0
		self.total = 0
		self.done = 0
		self.bad = 0

	def update(self, kind, data):
		if kind == "step":
			self.step = data["step"]
		elif kind == "phase":
			self.phase = data["phase"]
		elif kind == "check":
			self.checks += 1
		elif kind == "plan":
			self.total = data["tests"]
		elif kind == "test":
			self.done += 1
			self.bad += data["status"] not in ("PASS", "INFO", "WARN")

	def text(self, name=NAME):
		if self.step == "subject":
			return t("{name} · the subject: {count} checks", name=name, count=self.checks)
		if self.step == "tests":
			filled = round(24 * self.done / self.total) if self.total else 0
			bar = "━" * filled + "─" * (24 - filled)
			return t("{name} · {phase} · tests {done}/{total} {bar} {bad} KO", name=name,
				phase=t(tester.PHASES.get(self.phase, self.phase)), done=self.done, total=self.total, bar=bar, bad=self.bad)
		return t("{name} is starting…", name=name)

"""Kit file, the same in Pushterator, Linerator and Printerator: change it in Pushterator, then run tools/sync_kit.py.

./<tester> [folder] [options]: the command line.

In a terminal, the tester opens full screen; --plain (or a pipe) prints
the report line by line instead. --json writes the results for other
tools, --stream prints each event as it comes (both for 42pal). The exit
code is 0 when everything passes, 1 when something fails, 2 for a wrong
use. The options of the run and of the tool are the tester's (tester.py).
"""

import argparse
import json
import os
import sys
from pathlib import Path

from .. import NAME, __version__, i18n, tester

# Where 42pal keeps its settings: the tester speaks the language chosen there.
PAL42_SETTINGS = Path.home() / ".42pal" / "settings.json"

def parse_args(argv):
	parser = argparse.ArgumentParser(prog=NAME, description=tester.DESCRIPTION)
	parser.add_argument("folder", nargs="?", help=f"the folder of the {tester.PROJECT} project (asked when not given)")
	parser.add_argument("--version", action="version", version=f"{NAME} {__version__}")
	parser.add_argument("--plain", action="store_true", help="the report line by line, instead of the full screen")
	parser.add_argument("--no-color", action="store_true", help="no colors")
	parser.add_argument("--json", metavar="FILE", help="write the results in JSON")
	parser.add_argument("--stream", action="store_true", help="each event on a line of JSON, as it comes")
	parser.add_argument("--lang", choices=sorted(i18n.languages()), help="the language (default: the one of 42pal, else English)")
	tester.add_run_arguments(parser)
	parser.add_argument("--no-norm", action="store_true", help="no norminette")
	parser.add_argument("--only", metavar="STEPS", help="only these steps, comma separated: " + ",".join(tester.STEPS))
	tester.add_tool_arguments(parser)
	args = parser.parse_args(argv)
	tester.check_arguments(parser, args)
	if args.only:
		args.only = tuple(step.strip() for step in args.only.split(",") if step.strip())
		unknown = [step for step in args.only if step not in tester.STEPS]
		if unknown:
			parser.error(f"unknown step: {', '.join(unknown)}")
	return args

def choose_language(args, settings=PAL42_SETTINGS, environ=None):
	"""--lang, else PAL42_LANG, else the language of 42pal, else English."""
	environ = os.environ if environ is None else environ
	code = args.lang or environ.get("PAL42_LANG")
	if not code:
		try:
			code = json.loads(Path(settings).read_text(encoding="utf-8")).get("language")
		except (OSError, ValueError, AttributeError):
			code = None
	return i18n.set_language(code or i18n.DEFAULT)

def options(args):
	"""What engine.test_project needs, from the command line (tester.options)."""
	return tester.options(args)

def main(argv=None):
	args = parse_args(sys.argv[1:] if argv is None else argv)
	choose_language(args)
	# vendor/ is in Python's path already: importing this module ran cli/__init__.py.
	if args.visualize:
		return tester.run_tool(args)
	headless = args.plain or args.json or args.stream or not sys.stdout.isatty()
	if not headless:
		from .tui import run_app
		return run_app(args)
	return run_plain(args)

def run_plain(args):
	"""The report line by line (or the events, with --stream); return the exit code."""
	from rich.console import Console

	from ..engine import test_project
	from ..i18n import t
	from ..report import Stream, to_json
	from .display import Progress, report_lines

	console = Console(no_color=args.no_color, highlight=False)
	errors = Console(stderr=True, no_color=args.no_color, highlight=False)
	folder = Path(args.folder).expanduser() if args.folder else Path.cwd()
	if not folder.is_dir():
		message = t("Folder not found: {path}", path=folder)
		errors.print(message, markup=False)
		if args.json:
			Path(args.json).write_text(json.dumps({"format": 1, "tester": NAME, "version": __version__,
				"lang": i18n.language(), "error": {"title": message, "detail": ""}, "notes": [], "conformity": [],
				"tests": [], **tester.json_extra(None)}), encoding="utf-8")
		return 2
	if args.stream:
		report = test_project(folder.resolve(), on_event=Stream(sys.stdout), **options(args))
	else:
		progress = Progress()
		with console.status(progress.text(), spinner="dots") as spinner:
			def on_event(kind, data):
				progress.update(kind, data)
				spinner.update(progress.text())
			report = test_project(folder.resolve(), on_event=on_event, **options(args))
		for line in report_lines(report):
			console.print(line)
	if args.json:
		to_json(report, args.json, lang=i18n.language())
	return 0 if report.passed else 1

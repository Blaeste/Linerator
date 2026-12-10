"""Kit file, the same in Pushterator, Linerator and Printerator: change it in Pushterator, then run tools/sync_kit.py.

The projects of the student: found in the home folder, the last one tested kept.

A project is a folder that tester.looks_like_project accepts; only the
folders holding one of tester.MARKERS are asked. The last folder tested is
kept in the settings of 42pal (~/.42pal/settings.json, under
testers.<name>), where 42pal keeps it too.
"""

import json
import os
from pathlib import Path

from . import NAME, tester

SETTINGS = Path.home() / ".42pal" / "settings.json"
# Folders never looked into: besides the hidden ones, those of tools.
SKIPPED = {"node_modules", "__pycache__", "venv", "snap", "Library", "go", "miniconda3", "anaconda3"}

def looks_like_project(folder):
	"""True when `folder` is a project of the tester (tester.looks_like_project)."""
	return tester.looks_like_project(folder)

def makefile_mentions(folder, word):
	"""True when `folder` has a Makefile that speaks of `word` (in its first 20000 characters)."""
	for name in ("Makefile", "makefile"):
		try:
			with open(Path(folder) / name, encoding="utf-8", errors="replace") as makefile:
				if word in makefile.read(20000):
					return True
		except OSError:
			continue
	return False

def iter_projects(root=None, depth=4, limit=5000):
	"""The projects under `root` (the home folder), the nearest first, each as soon as it is found."""
	level = [Path(root or Path.home())]
	read = 0
	for _ in range(depth + 1):
		below = []
		for folder in level:
			try:
				entries = sorted(os.scandir(folder), key=lambda entry: entry.name)
			except OSError:
				continue
			read += 1
			if any(entry.name in tester.MARKERS for entry in entries) and looks_like_project(folder):
				yield folder
			below += [Path(entry.path) for entry in entries if not entry.name.startswith(".")
				and entry.name not in SKIPPED and _is_folder(entry)]
			if read >= limit:
				return
		level = below

def _is_folder(entry):
	try:
		return entry.is_dir(follow_symlinks=False)
	except OSError:
		return False

def _load(path):
	try:
		data = json.loads(Path(path).read_text(encoding="utf-8"))
	except (OSError, ValueError):
		return {}
	return data if isinstance(data, dict) else {}

def last_project(path=None):
	value = ((_load(path or SETTINGS).get("testers") or {}).get(NAME) or {})
	return value.get("project") if isinstance(value, dict) else None

def remember_project(project, path=None):
	path = Path(path or SETTINGS)
	data = _load(path)
	testers = data.get("testers") if isinstance(data.get("testers"), dict) else {}
	testers[NAME] = {**(testers.get(NAME) or {}), "project": str(project)}
	data["testers"] = testers
	path.parent.mkdir(parents=True, exist_ok=True)
	path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

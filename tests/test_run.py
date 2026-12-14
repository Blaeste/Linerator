"""Running the test program: its output as bytes, its errors, a crash, a timeout, too much output."""

import os
import signal
import stat
import tempfile
import time
import unittest
from pathlib import Path

from liner.run import run_program, too_long_text

def script(folder, name, body):
	path = Path(folder) / name
	path.write_text("#!/usr/bin/env python3\nimport os, sys, time\n" + body)
	path.chmod(path.stat().st_mode | stat.S_IXUSR)
	return path

def record(folder):
	"""A line of program that writes its pid in folder/pids."""
	return f"open({str(Path(folder) / 'pids')!r}, 'a').write(f'{{os.getpid()}}\\n')\n"

def alive(pid):
	"""Whether the process `pid` still runs (a zombie has ended)."""
	try:
		os.kill(pid, 0)
	except ProcessLookupError:
		return False
	try:
		return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
	except (OSError, IndexError):
		return True

def ended(pid, seconds=5):
	"""Whether the process `pid` ends within `seconds`."""
	limit = time.monotonic() + seconds
	while alive(pid):
		if time.monotonic() > limit:
			return False
		time.sleep(0.02)
	return True

# A tiny limit: a test never keeps more than this of what a program prints.
LIMIT = 1 << 16

class TestRunProgram(unittest.TestCase):

	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.folder = folder.name

	def test_the_output_the_errors_and_the_code(self):
		program = script(self.folder, "p", "print(' '.join(sys.argv[1:]))\nsys.stderr.write('oops\\n')\nsys.exit(3)\n")
		run = run_program(program, ["2", "1"])
		self.assertEqual((run.stdout, run.stderr, run.code), (b"2 1\n", b"oops\n", 3))
		self.assertIsNone(run.signal)
		self.assertFalse(run.timed_out)

	def test_the_arguments_are_given_as_they_are(self):
		program = script(self.folder, "p", "print(repr(sys.argv[1:]))\n")
		self.assertEqual(run_program(program, ["3 2 1", "", "-0"]).stdout, b"['3 2 1', '', '-0']\n")

	def test_the_input(self):
		program = script(self.folder, "p", "sys.stdout.buffer.write(sys.stdin.buffer.read().upper())\n")
		self.assertEqual(run_program(program, [], stdin=b"a\n\xffb\n").stdout, b"A\n\xffB\n")

	def test_a_crash_gives_its_signal(self):
		program = script(self.folder, "p", "os.kill(os.getpid(), 11)\n")
		self.assertEqual(run_program(program, []).signal, "SIGSEGV")

	def test_a_timeout(self):
		program = script(self.folder, "p", "time.sleep(10)\n")
		run = run_program(program, [], timeout=0.5)
		self.assertTrue(run.timed_out)

	def test_a_program_that_cannot_start(self):
		run = run_program(Path(self.folder) / "nothing", [])
		self.assertIsNotNone(run.failed)

	def test_a_big_input(self):
		program = script(self.folder, "p", "print(len(sys.stdin.read()))\n")
		self.assertEqual(run_program(program, [], stdin=b"ra\n" * 100000).stdout, b"300000\n")

	def test_an_input_never_read(self):
		program = script(self.folder, "p", "print('done')\n")
		run = run_program(program, [], stdin=b"ra\n" * 100000)
		self.assertEqual((run.stdout, run.code), (b"done\n", 0))

	def test_outputs_closed_then_a_loop_is_a_timeout(self):
		program = script(self.folder, "p", "os.close(1)\nos.close(2)\ntime.sleep(10)\n")
		run = run_program(program, [], timeout=0.5)
		self.assertTrue(run.timed_out)

	def pids(self, name, count):
		"""The pids a program wrote in `name`, one a line, once there are `count` of them."""
		path = Path(self.folder) / name
		limit = time.monotonic() + 5
		while time.monotonic() < limit:
			pids = [int(line) for line in path.read_text().split()] if path.exists() else []
			if len(pids) >= count:
				for pid in pids:
					self.addCleanup(self.kill, pid)
				return pids
			time.sleep(0.02)
		self.fail(f"the program never wrote {count} pids")

	def kill(self, pid):
		try:
			os.kill(pid, signal.SIGKILL)
		except ProcessLookupError:
			pass

	def test_too_much_output_is_stopped_at_once(self):
		program = script(self.folder, "p", record(self.folder) + "while True:\n\tos.write(1, b'ra\\n' * 1024)\n")
		start = time.monotonic()
		run = run_program(program, [], timeout=10, max_output=LIMIT)
		self.assertLess(time.monotonic() - start, 5)
		self.assertEqual(run.too_long, LIMIT)
		self.assertFalse(run.timed_out)
		self.assertIsNone(run.signal)
		# And what was already in the pipe: 1 MB at most.
		self.assertLessEqual(len(run.stdout), LIMIT + 1 + (1 << 20))
		self.assertTrue(run.stdout.startswith(b"ra\nra\n"))
		(pid,) = self.pids("pids", 1)
		self.assertFalse(alive(pid))

	def test_the_errors_count_too(self):
		program = script(self.folder, "p", "while True:\n\tos.write(2, b'debug\\n' * 1024)\n")
		run = run_program(program, [], timeout=10, max_output=LIMIT)
		self.assertEqual(run.too_long, LIMIT)

	def test_a_child_that_writes_too_ends(self):
		"""A program and the process it started both write forever: both end."""
		program = script(self.folder, "p", "os.fork()\n" + record(self.folder) + "while True:\n\tos.write(1, b'ra\\n' * 1024)\n")
		start = time.monotonic()
		run = run_program(program, [], timeout=10, max_output=LIMIT)
		self.assertLess(time.monotonic() - start, 5)
		self.assertEqual(run.too_long, LIMIT)
		for pid in self.pids("pids", 2):
			self.assertTrue(ended(pid), f"process {pid} still runs")

	def silent_child(self, then):
		"""A program that starts a process holding its outputs without a word, then does `then`."""
		return script(self.folder, "p", "if os.fork() == 0:\n\t" + record(self.folder) + "\ttime.sleep(30)\n\tos._exit(0)\n"
			+ then)

	def test_a_silent_child_holds_nothing_past_the_limit(self):
		program = self.silent_child("while True:\n\tos.write(1, b'ra\\n' * 1024)\n")
		start = time.monotonic()
		run = run_program(program, [], timeout=10, max_output=LIMIT)
		self.assertLess(time.monotonic() - start, 5)
		self.assertEqual(run.too_long, LIMIT)
		self.pids("pids", 1)

	def test_a_silent_child_holds_nothing_past_the_timeout(self):
		program = self.silent_child("time.sleep(30)\n")
		start = time.monotonic()
		run = run_program(program, [], timeout=0.5)
		self.assertLess(time.monotonic() - start, 5)
		self.assertTrue(run.timed_out)
		self.pids("pids", 1)

	def test_a_silent_child_of_a_program_that_ended(self):
		"""The program ends, the process it started keeps its outputs: a timeout, as before, never a hang."""
		program = self.silent_child("print('ra')\n")
		start = time.monotonic()
		run = run_program(program, [], timeout=0.5)
		self.assertLess(time.monotonic() - start, 5)
		self.assertTrue(run.timed_out)
		self.pids("pids", 1)

	def test_the_text_of_too_much_output(self):
		self.assertEqual(too_long_text(4 << 20), "output over 4 MB, stopped")
		self.assertEqual(too_long_text(LIMIT), "output over 65536 bytes, stopped")

if __name__ == "__main__":
	unittest.main()

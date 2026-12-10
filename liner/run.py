"""Kit file, the same in Pushterator, Linerator and Printerator: change it in Pushterator, then run tools/sync_kit.py.

Running a program of the tester: its output, its errors, a crash, a timeout, or too much output.

The outputs are bytes (a line may hold any byte), or text with text=True.
"""

import array
import fcntl
import os
import selectors
import signal
import subprocess
import termios
import time
from dataclasses import dataclass

from .i18n import t

# The most a run may print by default, its output and its errors together, in bytes: past it, the program is
# killed. The suites print at most about 140 KB a run (a selection sort of 500 numbers, the 2000 lines of a
# file, a chunk of formats); a wrong program that still ends, about 1 MB. Reading what was printed takes up to
# 20 times its size: 80 MB at most a run, 8 runs at once. A run that needs more gives its own max_output.
MAX_OUTPUT = 4 << 20
# The most read or written at once.
CHUNK = 32768

@dataclass
class Run:
	"""What a run gave. stdout and stderr: bytes, or str with text=True. signal: SIGSEGV... when it was killed;
	failed: why it could not start; too_long: when it printed more than its limit, that limit in bytes (it was
	killed there), else 0."""
	stdout: bytes = b""
	stderr: bytes = b""
	code: int = None
	signal: str = None
	timed_out: bool = False
	ms: int = 0
	failed: str = None
	too_long: int = 0

def run_program(program, args, stdin=b"", timeout=10, prefix=(), max_output=None, keep_errors=True, text=False):
	"""Run `program` with `args` (given as they are, no shell), `stdin` on its standard input (bytes or str).

	`prefix` goes before the program (valgrind). text=True: its outputs are read as UTF-8, a wrong byte
	replaced.

	What it prints is read as it comes. Past `max_output` bytes (MAX_OUTPUT by default), its output and its
	errors together, or past `timeout` s, it is killed and its pipes are closed at once: a process it started
	that keeps them open cannot hold the tester, and one that keeps writing ends on SIGPIPE. It stays in the
	process group of the tester: what stops the tester (Ctrl-C, 42pal) stops it too. keep_errors=False: its
	errors count toward the limit, but are not kept (stderr stays empty).
	"""
	max_output = MAX_OUTPUT if max_output is None else max_output
	output = _text if text else bytes
	data = stdin.encode() if isinstance(stdin, str) else stdin
	start = time.monotonic()
	deadline = start + timeout
	try:
		process = subprocess.Popen([*prefix, str(program), *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
			stderr=subprocess.PIPE)
	except OSError as error:
		return Run(output(b""), output(b""), failed=str(error))
	try:
		stdout, stderr, stop = _exchange(process, data, deadline, max_output, keep_errors)
		if stop is None:
			try:
				process.wait(max(0, deadline - time.monotonic()))
			except subprocess.TimeoutExpired:
				stop = "timeout"
	finally:
		if process.poll() is None:
			process.kill()
			process.wait()
		for pipe in (process.stdin, process.stdout, process.stderr):
			pipe.close()
	ms = int((time.monotonic() - start) * 1000)
	if stop == "too_long":
		return Run(output(stdout), output(stderr), too_long=max_output, ms=ms)
	if stop == "timeout":
		return Run(output(stdout), output(stderr), timed_out=True, ms=int(timeout * 1000))
	name = None
	if process.returncode < 0:
		try:
			name = signal.Signals(-process.returncode).name
		except ValueError:
			name = f"signal {-process.returncode}"
	return Run(output(stdout), output(stderr), process.returncode, name, ms=ms)

def _exchange(process, data, deadline, limit, keep_errors=True):
	"""Give `data` to the program, and read what it prints until both its outputs close: (stdout, stderr, stop).

	stop is None, or "timeout" past `deadline`, or "too_long" past `limit` bytes printed: then the program
	still runs. keep_errors=False: what it prints on stderr is counted, then dropped.
	"""
	outputs = {process.stdout.fileno(): bytearray(), process.stderr.fileno(): bytearray()}
	dropped = None if keep_errors else process.stderr.fileno()
	printed, sent, data = 0, 0, memoryview(data)
	writing = process.stdin.fileno()
	with selectors.DefaultSelector() as selector:
		for fd in outputs:
			selector.register(fd, selectors.EVENT_READ)
		if data:
			os.set_blocking(writing, False)
			selector.register(writing, selectors.EVENT_WRITE)
		else:
			process.stdin.close()
		while selector.get_map():
			left = deadline - time.monotonic()
			if left <= 0:
				return (*outputs.values(), "timeout")
			for key, _ in selector.select(left):
				if key.fd == writing:
					try:
						sent += os.write(writing, data[sent:sent + CHUNK])
					except BlockingIOError:
						pass
					except BrokenPipeError:
						# It ended, or closed its input, before reading all of it.
						sent = len(data)
					if sent >= len(data):
						selector.unregister(writing)
						process.stdin.close()
					continue
				chunk = os.read(key.fd, min(CHUNK, limit - printed + 1))
				if not chunk:
					selector.unregister(key.fd)
					continue
				if key.fd != dropped:
					outputs[key.fd] += chunk
				printed += len(chunk)
				if printed > limit:
					_drain({fd: output for fd, output in outputs.items() if fd != dropped})
					return (*outputs.values(), "too_long")
	return (*outputs.values(), None)

def _drain(outputs):
	"""Read what is already in the pipes (a pipe holds 64 KB, 1 MB at most), never what comes after.

	A run may hold many cases (a test program that runs them one after the other): what the cases before the
	one that printed too much said is never lost (a leak is said after the counts of its case).
	"""
	for fd, output in outputs.items():
		waiting = array.array("i", [0])
		fcntl.ioctl(fd, termios.FIONREAD, waiting, True)
		os.set_blocking(fd, False)
		left = waiting[0]
		while left > 0:
			try:
				chunk = os.read(fd, min(CHUNK, left))
			except BlockingIOError:
				break
			if not chunk:
				break
			output += chunk
			left -= len(chunk)

def size_text(size):
	"""A size in bytes, to read: 4 MB, 65536 bytes."""
	if size >= 1 << 20:
		return t("{count} MB", count=f"{size / (1 << 20):g}")
	return t("{count} bytes", count=size)

def too_long_text(limit):
	"""Why a run that printed more than `limit` bytes was stopped."""
	return t("output over {size}, stopped", size=size_text(limit))

def _text(data):
	return bytes(data).decode("utf-8", "replace")

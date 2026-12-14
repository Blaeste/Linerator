"""Linerator: a tester of get_next_line, with the interface of 42pal.

The core (this package, outside cli/) uses the standard library only and
never prints: it builds the test program with the files of the student,
runs it, and says what it found. liner/cli/ shows it, in the terminal or
full screen. Many of its files are the same in Pushterator and Printerator
(the kit): what they need to know about Linerator is in tester.py.
"""

__version__ = "1.1.5"
# The command, the key in the JSON and in the settings of 42pal; the name in a sentence.
NAME = "linerator"
TITLE = "Linerator"

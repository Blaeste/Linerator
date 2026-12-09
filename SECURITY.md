# Security policy

## Supported versions

Only the latest tag of Linerator is supported: it is the version the Testers menu of
[42pal](https://github.com/Blaeste/42pal) installs. If you use an older version, update first and check that
the problem is still there.

## Reporting a vulnerability

Report it privately, with GitHub's private vulnerability reporting:
<https://github.com/Blaeste/Linerator/security/advisories/new>. Never in a public issue. English and French
are both fine.

## Scope

Linerator builds and runs the code of the project you give it, on your machine and with your rights: that is
what a tester does. A project that does harm when it runs is not a vulnerability of Linerator, so only test
code you trust.

In scope: anything Linerator itself writes, changes or deletes outside its own files. Those are its temporary
folder (`linerator-…` in the system's temporary folder, with the copy of the project, removed at the end),
`~/.42pal/settings.json` (the last project tested) and the file given to `--json`. The project you test is
only read, never changed.

## What to include

- the version (`./linerator --version`), the system and the Python version;
- the steps to reproduce, with the command you ran;
- what happened, what you expected, and the impact.

## Response

Linerator is a personal project, maintained on spare time. Reports are handled on a best-effort basis, and no
delay is promised.

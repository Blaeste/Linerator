## What and why

<!-- What this changes, and why. Fixes #… -->

## How it was tested

<!-- The commands you ran, and their result. -->

## Checklist

- [ ] `python3 -W error::ResourceWarning -m unittest` passes on Python 3.10 and on a recent 3.x
- [ ] No working get_next_line and no subject PDF in the commits
- [ ] If `--json` or `--stream` changed: the matching change in 42pal
- [ ] If the panel of the suites changed: 42pal, Pushterator and Printerator too
- [ ] If a text the user sees changed: its French in `liner/locales/fr.json`
- [ ] Small commits in Conventional Commits, each a sentence that says the behavior; one topic in this
  pull request

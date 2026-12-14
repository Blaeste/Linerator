# Contributing to Linerator

Thanks for your help. Linerator, a tester for the get_next_line project of 42, is a personal project: fixes and
ideas are welcome as issues or pull requests, and the maintainer decides what goes in. Issues and pull requests
may be written in English or French.

## Before you start

- For anything bigger than a small fix (a new check, a change in what passes or fails, a new option), open an
  issue first, so we agree on it before you write code.
- A wrong verdict: open an issue with the command you ran, what Linerator said, what you expected and what
  `./linerator --version` prints.
- A security problem: never in a public issue. See [SECURITY.md](SECURITY.md).

## Set up

```sh
git clone https://github.com/Blaeste/Linerator.git linerator
cd linerator
./linerator --help
```

- You need Python 3.10 or newer and `cc`. It runs on Linux and WSL. With norminette installed, the norm is
  checked too (it is skipped without it).
- Nothing to install: the core (`liner/` outside `liner/cli/`) uses the standard library only, and the display
  libraries are bundled in `vendor/`. `vendor/` is updated by the maintainer only, as
  [vendor/README.md](vendor/README.md) describes: if something there needs a change, open an issue.

## Check your change

Run the tests from the root of the repository, on Python 3.10 and on a recent Python 3:

```sh
python3 -W error::ResourceWarning -m unittest
```

To run one module only:

```sh
python3 -W error::ResourceWarning -m unittest tests.test_project
```

If you changed a text Linerator prints, check that it has its translation:

```sh
python3 -m unittest tests.test_locales
```

There is no CI in this repository: the tests are run by hand, so say in the pull request what you ran.

## Rules of the code base

- **English output.** Everything Linerator prints is written in English in the code, through `t()`
  (`liner/i18n.py`), and translated in `liner/locales/fr.json`, or in `liner/locales/kit/fr.json` for the
  texts of the kit. A new or changed text needs its French translation: `tests/test_locales.py` fails until
  every text has one.
- **The kit is shared, and changed in Pushterator.** The files `KIT.sha256` lists are the same in
  [Pushterator](https://github.com/Blaeste/Pushterator), Linerator and
  [Printerator](https://github.com/Blaeste/Printerator) (each Python one says so on its first line), apart
  from the launcher, its test, `tests/test_checks.py`, `tests/test_locales.py` and `SECURITY.md`, renamed
  for each. What differs between the testers is in each one's `tester.py`. Never change a kit file here:
  `tests/test_kit.py` fails. Change it in Pushterator, as its CONTRIBUTING.md says, then copy the kit here
  with Pushterator's `tools/sync_kit.py`. The memory engine (`engine/alloc.c`, `engine/guard.c`,
  `engine/lft_internal.h`) is part of it too: it is changed in
  [libfterator](https://github.com/Blaeste/Libfterator), then copied with `tools/sync_kit.py --engine`.
- **No working get_next_line.** Never commit one: the tests use a fake get_next_line that reads with stdio,
  which the subject forbids (`tests/fakes/stdio_gnl.c`). A complete reference get_next_line stays on your
  machine, in `selftest/`, which git ignores.
- **No subject PDF.** Never commit the subject of 42.
- **42pal reads the output.** `--json` and `--stream` are read by [42pal](https://github.com/Blaeste/42pal)
  (`"format": 1`, the contract of [libfterator](https://github.com/Blaeste/Libfterator)): a change there needs
  a matching change in 42pal.
- **The panel of the suites is shared.** `suites_panel` in `liner/cli/display.py`, a file of the kit, is drawn
  the same way by 42pal (`tester_panel` in `pal42/cli/display.py`): change both together.
- **Small, focused commits** in the [Conventional Commits](https://www.conventionalcommits.org/) format
  (`feat`, `fix`, `docs`, `test`...), in English, whose subject is a full sentence that says the behavior. For
  example: `fix(engine): a read() made to fail keeps failing, and a failed malloc reads on up to NULL`.
- **One topic per pull request.**

## Code of conduct and license

Everyone taking part follows the [code of conduct](CODE_OF_CONDUCT.md).

By sending a pull request, you agree that your contribution is released under the MIT license of this
repository, in [LICENSE](LICENSE).

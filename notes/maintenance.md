# Monthly maintenance (numpy-flint)

numpy-flint gets monthly maintenance only (decided 2026-12-14): once a
month, check for new numpy and Python releases and update as needed to keep
it working. New features go to jef-flint, not here. Record each pass as a
dated `changelog.md` entry, even when nothing changed.

## 1. Look for new releases

- **numpy**: the newest release, and whether it still has wheels for every
  supported Python:
  `curl -s https://pypi.org/pypi/numpy/json | python -c "import json,sys; print(json.load(sys.stdin)['info']['version'])"`.
  Read the release notes for C API changes and deprecations.
- **Python**: new feature releases (each October) and end-of-life dates, at
  https://devguide.python.org/versions/. `uv python list` shows what uv can
  install.
- **cibuildwheel**: the newest release. A new Python usually needs a newer
  cibuildwheel. Moving to a new major version is a decision for jef.

## 2. Run the matrix

The pytest recipe in `AGENTS.md`, each in its own venv under a tmpdir:

| Python | numpy |
|--------|-------|
| each supported Python (now 3.11–3.14) | newest numpy 2 with a wheel for it |
| 3.12 | 2.0.0 (the floor, `--only-binary numpy "numpy==2.0.0"`) |

Every run: all tests passing, no compiler or pytest warnings. Record the
versions in the changelog entry.

## 3. When a new Python comes out

`requires-python = ">=3.11"` already admits it, so pip will try to build
from the sdist until there are wheels. Once numpy ships wheels for it:

- **[agent]** Run the matrix on the new Python.
- **[agent]** Add its classifier in `pyproject.toml`, and add `cpXYZ-*` to
  `build` in `[tool.cibuildwheel]`. Check with
  `cibuildwheel --print-build-identifiers` (linux, macos, windows).
- **[agent]** Update `AGENTS.md` (Build and test) and the counts in
  `notes/release.md` step 7.
- **[jef, host]** Add the Python to `Dockerfile.local` and rebuild the
  container, and bump cibuildwheel in `build_wheels.yml` if it needs it.

When a Python reaches end of life, or numpy drops it, raise dropping it with
jef; that changes `requires-python` and is never done silently.

## 4. When to cut a patch release

By `notes/release.md`, when:

- wheels for a new Python are ready (§3);
- a new numpy breaks flint and the fix is in; or
- a bug fix has landed on `dev`.

Test-only, docs-only or notes-only changes wait for the next release.

## Open now (2026-12-15)

- Python 3.15 is out, and cibuildwheel 4.x and numpy 2.5.5 support it
  (numpy 2.5.5 also has no cp311 wheels; 3.11 gets 2.4.6). The first pass
  should start with §3 for 3.15 and the cibuildwheel 4 question.

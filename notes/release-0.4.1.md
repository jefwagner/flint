# numpy-flint 0.4.1 release (2026-12-26)

Released from `dev` at `e0c7522` (PR #26), merged to `main` by PR #27
(`52a5fe6`), tagged `v0.4.1` on `52a5fe6`.
Brief: brief-2026-12-26-release-0.4.1.md.

## jef, on the host (steps 7–10)

All green: the dry run on `dev`, the docs deploy (the site has the new
"What is guaranteed" section and asks for `numpy-flint>=0.4.1`), and the
tag build with its upload to PyPI. In the tag build each of the 24 wheels
passed the tests: 663 passed, 10 xfailed. So the `xfail` tests behave the
same on Linux, macOS and Windows, x86 and ARM.

Warnings, none affecting 0.4.1:

- Node.js 20 and cibuildwheel's `pp*` selector, as for 0.4.0
  (`backlog.md`).
- On macOS only, pytest reports a RuntimeWarning, "invalid value
  encountered in sqrt", from `test_sqrt` in `tests/test_flint.py`, which
  takes the square root of a negative number.

## What PyPI serves

`pypi.org/pypi/numpy-flint/0.4.1/json`: `requires_python >=3.11`,
`requires_dist numpy>=2.0`, 25 files: 24 wheels (cp311–cp314 × Linux
x86_64 and aarch64, macOS x86_64 and arm64, Windows win_amd64 and win32)
and `numpy_flint-0.4.1.tar.gz`.

## Installed from PyPI (step 11)

Each in a fresh uv venv in a tmpdir outside the repo, tests from
`git archive v0.4.1 tests`, run without `PYTHONPATH`; `flint` imported
from site-packages.

| Python  | From                              | numpy | `__version__` | Tests                              |
|---------|-----------------------------------|-------|---------------|------------------------------------|
| 3.11.18 | wheel                             | 2.4.6 | 0.4.1         | 663 passed, 10 xfailed, 0 warnings |
| 3.14.10 | wheel                             | 2.5.5 | 0.4.1         | 663 passed, 10 xfailed, 0 warnings |
| 3.12.16 | sdist (`--no-binary numpy-flint`) | 2.5.5 | 0.4.1         | 663 passed, 10 xfailed, 0 warnings |

The bugs that prompted the release, the same on all three installs:

| Expression | 0.4.0 | 0.4.1 |
|---|---|---|
| `1.0/(flint(1.0)-1.0)` | about ±3e15 | `[-inf, inf]` |
| `flint(10**400)` | `SystemError` | `OverflowError` |
| `flint(1) == "1"` | `True` | `False` |

## The new container

Rendered without the `rust` extra (PR #28). The extension builds from
`dev` at `3fb7732` without warnings from flint's sources, and the same
tests pass on Python 3.12.16 with numpy 2.5.5. The Rust nightly is gone.
A stable Rust toolchain is still installed; flint's own container files
don't add it, so it seems to come from the base image.

# numpy-flint 0.5.0 release (2026-12-26)

Released from `dev` at `8f4efb1` (PRs #35 and #36), merged to `main` by
PR #37 (`842f9aa`), tagged `v0.5.0` on `842f9aa`. Every math function is now
guaranteed to contain the exact result, with CORE-MATH
(`notes/core-math.md`).

## The builds (steps 7–10)

- **The dry run on `dev`, the docs deploy and the tag build were green.**
  Each of the 20 wheels passed its tests in the tag build (run 52019310022):
  863, or on Windows 862 and 1 skipped.
- **Time:** the dry run took 28 minutes and the tag build 21, against 12 and
  16 for 0.4.2. ARM Linux, under emulation, takes most of it.
- **Warnings, none affecting 0.5.0:** the same as for 0.4.2, Node.js 20 and
  cibuildwheel's `pp*` selector (`backlog.md`), and "invalid value
  encountered in sqrt" from `test_sqrt` on the 8 macOS wheels.

## What PyPI serves

`pypi.org/pypi/numpy-flint/0.5.0/json`: `requires_python >=3.11`,
`requires_dist numpy>=2.0`, license expression `MIT`, 21 files: 20 wheels
(cp311–cp314 × Linux x86_64 and aarch64, macOS x86_64 and arm64, Windows
win_amd64) and `numpy_flint-0.5.0.tar.gz`. The x86-64 Linux wheels are
1.2 MB, the others 0.2 to 0.7 MB.

## Installed from PyPI (step 11)

Each in a fresh uv venv in a tmpdir outside the repo, tests from
`git archive v0.5.0 tests`, run without `PYTHONPATH`. All are on x86-64
Linux and report "core-math, fma".

| Python  | From                              | numpy | `__version__` | Tests                  |
|---------|-----------------------------------|-------|---------------|------------------------|
| 3.11.18 | wheel                             | 2.4.6 | 0.5.0         | 863 passed, 0 warnings |
| 3.12.16 | wheel                             | 2.5.5 | 0.5.0         | 863 passed, 0 warnings |
| 3.13.18 | wheel                             | 2.5.5 | 0.5.0         | 863 passed, 0 warnings |
| 3.14.10 | wheel                             | 2.5.5 | 0.5.0         | 863 passed, 0 warnings |
| 3.12.16 | sdist (`--no-binary numpy-flint`) | 2.5.5 | 0.5.0         | 863 passed, 0 warnings |

The first 3.11 install failed with "no version of numpy-flint==0.5.0", while
the other four, started with it, found it. It worked a few minutes later:
probably PyPI's index was still updating.

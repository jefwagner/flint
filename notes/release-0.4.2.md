# numpy-flint 0.4.2 release (2026-12-26)

Released from `dev` at `c1c00f0` (PRs #30, #31 and #32), merged to `main` by
PR #33 (`aca3a77`), tagged `v0.4.2` on `aca3a77`.

## The builds (steps 7–10)

- **The first dry run failed** on Linux and macOS, in the `sin` and `cos`
  tests. Compilers merge `sin(x)` and `cos(x)` into one `sincos(x)` call,
  and some math libraries round that differently from `sin(x)`, by 1 ULP.
  flint's bounds were right, but the tests expected one exact result. PR #32
  changed the tests. A fake `sincos` in `LD_PRELOAD` showed the same
  failures here.
- **The second dry run, the docs deploy and the tag build were green.** Each
  of the 24 wheels passed the 792 tests in the tag build.
- **Warnings, none affecting 0.4.2:** Node.js 20 and cibuildwheel's `pp*`
  selector (`backlog.md`). The 8 macOS wheels report the known
  "invalid value encountered in sqrt" from `test_sqrt`.

## What PyPI serves

`pypi.org/pypi/numpy-flint/0.4.2/json`: `requires_python >=3.11`,
`requires_dist numpy>=2.0`, license expression `MIT`, 25 files: 24 wheels
(cp311–cp314 × Linux x86_64 and aarch64, macOS x86_64 and arm64, Windows
win_amd64 and win32) and `numpy_flint-0.4.2.tar.gz`.

## Installed from PyPI (step 11)

Each in a fresh uv venv in a tmpdir outside the repo, tests from
`git archive v0.4.2 tests`, run without `PYTHONPATH`.

| Python  | From                              | numpy | `__version__` | Tests                  |
|---------|-----------------------------------|-------|---------------|------------------------|
| 3.11.18 | wheel                             | 2.4.6 | 0.4.2         | 792 passed, 0 warnings |
| 3.14.10 | wheel                             | 2.5.5 | 0.4.2         | 792 passed, 0 warnings |
| 3.12.16 | sdist (`--no-binary numpy-flint`) | 2.5.5 | 0.4.2         | 792 passed, 0 warnings |

The bugs that prompted the release, the same on all three installs:

| Expression | 0.4.1 | 0.4.2 |
|---|---|---|
| `sin` of [0, 5] | `[-0.959, 1]` | `[-1, 1]` |
| `flint(-2)**2` | NaN | 4 |

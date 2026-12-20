# numpy-flint 0.4.0 release (2026-12-20)

Released from `dev` at `3e1026f` (PR #22: changelog entry), merged to
`main` by PR #23 (`c151f60`), tagged `v0.4.0` on `c151f60` (tag message
"Release version 0.4.0"). Brief: brief-2026-12-20-release-0.4.0.md.
No code changes since `fa3e44b`.

## jef, on the host (steps 7–10)

All green: the dry run on `dev` built 24 wheels and the sdist with every
wheel test passing; #23 redeployed the docs; the tag push built and
uploaded to PyPI. Two warnings, neither affecting 0.4.0:

- **"Node.js 20 is deprecated"**: the workflows use action majors that run
  on Node 20 (`checkout@v4`, `setup-python@v5`, `upload-artifact@v4`,
  `download-artifact@v4`, `setup-qemu-action@v3`, `configure-pages@v5`,
  `upload-pages-artifact@v3`, `deploy-pages@v4`). Bump to their Node 24
  majors; workflows are jef's, on the host.
- **cibuildwheel "Invalid skip selector: 'pp*'"**: `pyproject.toml`'s
  `skip = "pp*"` and linux `skip = ["pp* *musllinux*"]`. cibuildwheel 3.x
  builds no PyPy by default, so `pp*` matches nothing. Drop it (linux:
  `skip = "*musllinux*"`).

## What PyPI serves

`pypi.org/pypi/numpy-flint/0.4.0/json`: `requires_python >=3.11`,
`requires_dist numpy>=2.0`, 25 files: 24 wheels (cp311–cp314 × Linux
x86_64 manylinux_2_28 and aarch64 manylinux_2_28, macOS x86_64 and arm64,
Windows win_amd64 and win32) and `numpy_flint-0.4.0.tar.gz`.

## Installed from PyPI (step 11)

Each in a fresh uv venv in a tmpdir outside the repo, tests from
`git archive v0.4.0 tests`, run without `PYTHONPATH`; `flint` imported
from site-packages.

| Python  | From                         | numpy | `__version__` | Tests                  |
|---------|------------------------------|-------|---------------|------------------------|
| 3.11.18 | wheel, manylinux_2_28_x86_64 | 2.4.6 | 0.4.0         | 472 passed, 0 warnings |
| 3.14.10 | wheel, manylinux_2_28_x86_64 | 2.5.5 | 0.4.0         | 472 passed, 0 warnings |
| 3.12.16 | sdist (`--no-binary numpy-flint`), built to linux_x86_64 | 2.5.5 | 0.4.0 | 472 passed, 0 warnings |

## Found

- `docs/c_ext.rst:15` still tells downstream C projects to build with
  `oldest-supported-numpy` and `numpy-flint>=0.3.3`; for 0.4.0 it should
  be `numpy>=2.0` and `numpy-flint>=0.4.0`. Reported at Part A, not fixed
  (docs change; jef's call).

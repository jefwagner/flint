# Unsupervised run: numpy 2 port of the C extension, 2026-12-12

**Status: done.** Branch `agent/numpy2-port` (from `dev` at `da6bc9e`),
pushed, not merged. Goal: `notes/goal-2026-12-12-numpy2-port.md`. Agent:
Claude Code (Opus 5.5) on jef's plan; no spend tracking, per the goal.

**This drops numpy 1.x.** The extension now builds only against numpy 2 and
requires numpy ≥ 2.0 at runtime. The version in `src/flint/__init__.py`
(0.3.4) was **not** bumped: releases are jef's.

## What was done

1. `src/flint/numpy_flint.c` ported to the numpy 2 C API, still on the
   legacy user-dtype API (details by error class in `notes/numpy2-port.md`):
   - `NPY_TARGET_VERSION` set to `NPY_2_0_API_VERSION`;
   - dtype registered from a static `PyArray_DescrProto`, and the real
     descriptor fetched afterwards with `PyArray_DescrFromType(NPY_FLINT)`;
   - `descr->f->copyswapn` → `PyDataType_GetArrFuncs(descr)->copyswapn`;
   - complex `.real` → `npy_crealf` / `npy_creal` / `npy_creall`;
   - **flint → builtin casts rewritten** (see "What was learned").
   `numpy_flint.h` and `flint.h` are unchanged.
2. `tests/test_flint.py`: `np.alltrue` → `np.all` (12 calls). **That is the
   only test change.** numpy 2's Python API forced nothing else. 56 tests,
   none removed, skipped or loosened.
3. `pyproject.toml`: build requires `oldest-supported-numpy` → `numpy>=2.0`;
   runtime `dependencies` `numpy>=1.14.5` → `numpy>=2.0`. `setup.py`
   unchanged (it declares no numpy dependency). **`requires-python` is
   unchanged at `">=3.7"`.** In practice numpy ≥ 2.0 needs Python ≥ 3.9, so
   that value now overstates support; jef's call whether to raise it.
4. `AGENTS.md`: summary, Status (next: the Rust crate, long term), the C
   extension's Python/numpy note and recipe (3.11–3.14, numpy 2, "56 passed,
   0 warnings"), the end-of-run check, and the notes listing.
5. `notes/numpy2-port.md` (new), with a pointer to it from
   `notes/container-check.md`.
6. `backlog.md`: the port item is reduced to its host-only remainder
   (`docs.yml`); the `oldest-supported-numpy` half of the second item is
   gone (the `requirements.txt` half stays); the workflow item and the Rust
   item are unchanged.
7. `.gitignore`: added `worktree/` (first commit), as the run skill requires.
8. `close-chunk`: a changelog entry naming the goal, and `todo.md` cleared to
   its stub.

## What was learned

- **numpy 2 leaves the legacy cast table of builtin dtypes empty.**
  `PyDataType_GetArrFuncs(PyArray_DescrFromType(NPY_DOUBLE))->cast[x]` is
  NULL. The old flint → builtin casts went through it, so with only the
  mechanical `->f` swap the extension compiled and passed all 56 tests, but
  `astype()` from flint segfaulted. **The test suite does not cover
  flint → builtin casts.** The casts now convert `v` directly: a C cast for
  real types, `v != 0` for bool, real part `v` with imaginary 0 for complex.
  That is what numpy's own double casts do.
- The old casts also called the double cast once per element with count `n`,
  overrunning the destination. On numpy 1.26 that gave correct values with
  silent heap corruption: several casts in one process segfaulted on the
  unported code. The rewrite removes it.
- A probe of 42 operations, each in its own process, gave identical results
  on the unported numpy 1.26 build and on the port with numpy 2.5.5 and
  2.0.0. The only difference was numpy 2's NEP 51 scalar repr for
  longdouble. The probe covered casts both ways for 15 dtypes, strided copy,
  sort, argmax, dot, nonzero, fill, arange, assignment, sum and the equality
  check.
- Two bugs predate the port and are unchanged, not fixed (out of scope):
  `byteswap()` on a flint array segfaults, and flints don't pickle
  (`attribute lookup flint on builtins failed`).
- `uv pip wheel` is not a uv command; `uv build --wheel` does the isolated
  build.

## Test results (Definition of done)

Container: Ubuntu 24.04, gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04), uv
0.13.13, uv-managed CPython. Each row is a fresh `git archive` copy under
`/tmp`, with a fresh venv.

| Check | Result |
|---|---|
| Python 3.11.18, numpy 2.4.6 (newest with a cp311 wheel) | build ok, 0 compiler warnings; 56 passed, 0 warnings |
| Python 3.12.16, numpy 2.5.5 | build ok, 0 compiler warnings; 56 passed, 0 warnings |
| Python 3.13.18, numpy 2.5.5 | build ok, 0 compiler warnings; 56 passed, 0 warnings |
| Python 3.14.10, numpy 2.5.5 | build ok, 0 compiler warnings; 56 passed, 0 warnings |
| Python 3.12.16, numpy 2.0.0 (oldest 2.0 patch release) | build ok, 0 compiler warnings; 56 passed, 0 warnings |
| Wheel: `uv build --wheel` on 3.12, installed into a fresh venv | `flint.flint(0.2)*3 == flint.flint(0.6)` → `True` (numpy 2.5.5; also `True` with numpy 2.0.0) |
| Test count | 56; none removed, skipped or loosened |
| `cargo test` in `rust/` | 232 passed (nothing under `rust/` changed) |

The 3.12 / numpy 2.5.5 row and `cargo test` were run again at the final code
state: same results. The setuptools build prints packaging deprecation
warnings (`tool.setuptools.license-files`, license classifiers). These are
not compiler warnings, and fixing them is out of scope.

Not checked: Windows and macOS builds, and the docs build.

## Host-only edits for jef

- **`.github/workflows/docs.yml`, line 33:**
  `python -m pip install "numpy<2" setuptools sphinx furo sphinx-prompt hawkmoth libclang`
  → drop `"numpy<2"` (or use `"numpy>=2"`), and remove the comment on lines
  29–30 about numpy<2.
- **`.github/workflows/build_wheels.yml`** (note only; already stale per
  `backlog.md`). For numpy 2 it would need:
  - cibuildwheel ≥ 3.x instead of 2.12.1, which predates numpy 2 and
    cp313/cp314;
  - current runners (`ubuntu-latest`, `windows-latest`, `macos-latest`);
  - `actions/checkout@v4` and `upload-artifact@v4`;
  - restrict the builds to what numpy 2 has wheels for, e.g.
    `[tool.cibuildwheel] build = "cp311-* cp312-* cp313-* cp314-*"`.
    Otherwise `requires-python = ">=3.7"` makes cibuildwheel try cp37–cp310,
    where `numpy>=2.0` can't be installed (cp37/cp38) or only old 2.x exists.
  Build isolation already pulls `numpy>=2.0` from `pyproject.toml`, so the
  wheels will target the numpy 2.0 ABI and run on any numpy ≥ 2.0.

## Current state and next steps

- The branch is ready for review and a PR to `dev`.
- Next, jef's calls: the `docs.yml` line above (docs on `main` keep building
  against numpy<2 until then; after this merges they can't, because the
  extension no longer compiles against numpy 1); whether to raise
  `requires-python` to `>=3.9` or `>=3.11`; a version bump and release.
- Worth a backlog item: tests for flint → builtin casts (they would have
  caught the NULL cast table), and fixes for the `byteswap` segfault and
  pickling.

## Spend

No spend tracking (Claude Code on jef's plan; `spend.py` doesn't apply, per
the goal).

## For the catalog

- flint's C extension is ported to numpy 2 (legacy user-dtype API), numpy
  1.x dropped, and checked on Python 3.11–3.14. Its numpy floor is 2.0.0.
  The next step is the Rust crate, long term.
- A general numpy 2 porting gotcha for legacy user dtypes: builtin dtypes'
  `PyArray_ArrFuncs.cast[]` slots are NULL in numpy 2. Code that casts by
  calling `PyDataType_GetArrFuncs(builtin)->cast[...]` compiles and then
  segfaults at runtime. Write the conversion directly, or go through
  `PyArray_CastToType` or similar.
- A `NPY_TARGET_VERSION NPY_2_0_API_VERSION` build made with numpy 2.5.5
  headers imports and works on numpy 2.0.0.
- `uv pip wheel` does not exist; use `uv build --wheel`.

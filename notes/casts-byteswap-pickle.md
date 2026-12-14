# Casts, byteswap and pickle, 2026-12-14

Unsupervised run on `agent/2026-12-14-casts-byteswap-pickle` (goal
`notes/goal-2026-12-14-casts-byteswap-pickle.md`). The numpy 2 port
(`notes/numpy2-port.md`) found three gaps the 56-test suite didn't cover.
This run added tests for all three and fixed the two bugs. Still the legacy
user-dtype API (no NEP 42). The test suite is now 222 tests: the 56 in
`tests/test_flint.py` (unchanged) plus 166 in three new files.

## flint → builtin casts (tests only)

`tests/test_casts.py` (76 tests) pins what the port wrote: `(type) v` for
real types, `v != 0` for bool, real part `v` and imaginary 0 for complex.
Expected values come from each flint's tracked value via numpy's own scalar
conversion (`np.float64(v).astype(dtype)`), and the test flints have bounds
away from `v` (`v ∓ 1`), so a cast that read `a` or `b` fails.

Covered: bool, the ten C integer types (`bhilqBHILQ`), float32, float64,
longdouble, complex64/128/clongdouble; contiguous, strided, reversed, 2-D
and transposed sources; ±0.0 (sign checked), ±inf, NaN for float/complex/
bool; assignment into float64 arrays (strided on either side); many casts in
one process, and in a subprocess that must exit cleanly (the old overrun
corrupted the heap only after several casts, and could surface at exit).

All passed first time: no cast bug. Findings, recorded in `backlog.md`:

- **No flint → float16 cast.** `FLINT_TO_TYPE(NPY_HALF, ...)` and its
  registration are commented out in `numpy_flint.c`, so `a.astype(np.float16)`
  raises `TypeError: Cannot cast array data from dtype(flint) to
  dtype('float16') according to the rule 'unsafe'`.
  `test_astype_float16_has_no_cast` pins that. The goal listed float16 among
  the dtypes; the other 15 are tested.
- **Out-of-range float → integer casts are undefined behaviour in C.** The
  tests only check values every target can hold. On this platform (x86-64,
  gcc 13.3) the flint casts gave exactly numpy's own float64 results for
  300, 1e20, -2.7 (to unsigned), NaN and inf into every integer type,
  including numpy's "invalid value encountered in cast" RuntimeWarning, but
  that is not pinned.

## byteswap (bug fixed)

**What it was.** numpy's in-place byteswap calls the dtype's `copyswapn`
with `src = NULL, sstride = -1`, meaning "swap `dst` in place"
(`a.byteswap()` copies, then swaps the copy in place, so both paths hit it).
Confirmed with a probe build printing the arguments:
`dst=0x… dstride=24 src=(nil) sstride=-1 n=2 swap=1`. `npyflint_copyswapn`
saw a source stride other than `sizeof(flint)`, took its per-field path, and
passed `&(_src->a)`, `&(_src->b)`, `&(_src->v)` to the double `copyswapn`.
With `src` NULL those are addresses 0, 8 and 16: the first is NULL and swaps
in place, the second makes the double `copyswapn` copy from address 8, and it
segfaults.

**Fix** (`npyflint_copyswapn`): pass NULL on for every field when `src` is
NULL, and let an in-place swap of a contiguous array take the single-call
path (`3n` doubles in one call). `npyflint_copyswap` already passed `src`
through unchanged.

**Tests** (`tests/test_byteswap.py`, 5): the bytes of each double reversed
(checked against numpy's float64 byteswap of the same bytes), source
unchanged, swapping twice bit-identical, and `inplace=True` returning the
same array, on contiguous, strided (`[::2]`, `[1::3]`), reversed, 2-D
strided and transposed arrays, with ±0, ±inf and NaN in the data; in-place
on a strided view leaves the other elements untouched. Before the fix they
ran each check in a subprocess (all five exited 139); now in-process.

## pickle (bug fixed)

**What it was: two causes.** The hypothesis held, and there was a second.

1. `tp_name` was `"flint"`. With no dot Python sets `__module__` to
   `builtins`, so pickle looked `flint` up in `builtins` and failed.
2. Behind it, `__reduce__` returns `(type, (a, b, v))`, which unpickling
   calls as `flint(a, b, v)`; the constructor takes one argument
   (`TypeError: flint constructor one numeric argument`).

**Fix.**

1. `tp_name` → `"flint.flint"`, the public import path (`flint/__init__.py`
   re-exports the type from `flint.numpy_flint`). **This changes the type's
   name:** `repr(type(flint(1.5)))` was `<class 'flint'>` and is now
   `<class 'flint.flint'>`; `flint.flint.__module__` is `'flint'`. The dtype
   repr is unchanged (`dtype(flint)`), as is an array's repr
   (`array([1.5], dtype=flint)`).
2. A new `__reduce_ex__` returning `(type, (v,), (a, b, v))`: pickle rebuilds
   with the one-argument constructor from `v`, then `__setstate__` restores
   all three members bit for bit. Pickle (and `copy`) prefer `__reduce_ex__`.
   `__reduce__` is unchanged: the existing `test_reduce` pins its shape, and
   the goal kept the existing tests as they are. Its recipe still doesn't
   rebuild a flint on its own (backlog). A three-argument constructor was the
   alternative, rejected as an API change.

Arrays needed nothing more: numpy reduces the dtype to
`(np.dtype, (<class 'flint.flint'>, False, True), …)` and pickles the raw
bytes, so they work once the type can be found.

**Tests** (`tests/test_pickle.py`, 85): flint scalars (including ±0.0 both
ways, ±inf, NaN with either sign, a subnormal) alone and in containers, and
arrays (1-D, 2-D, Fortran-ordered, strided, reversed, one element, empty)
round-trip to bit-identical `a`, `b`, `v` under protocols 2 to the highest
(5); `copy.copy` / `copy.deepcopy` (which already worked, through numpy
generic's `__copy__` / `__deepcopy__`).

## Other findings (backlog, not fixed: out of scope)

- `pyflint_hash` hashes the bytes of the pointer `&f` (a `flint*`), not the
  flint, so equal flints hash differently: `hash(flint(1.5)) ==
  hash(flint(1.5))` is `False`.
- `__getstate__` and `__reduce__` leak their three floats
  (`Py_BuildValue("O…", PyFloat_FromDouble(…))` adds a reference to each new
  float): about 70 bytes per call by tracemalloc.

## requirements.txt

Deleted: nothing read it (`rg requirements` found only `backlog.md`,
`AGENTS.md` and old notes; nothing in `setup.py`, `pyproject.toml`,
`MANIFEST.in`, `docs/` or `.github/workflows/`).

## Matrix

Container: Ubuntu 24.04, gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04),
uv 0.13.13, uv-managed CPython. Each row is a fresh `git archive` of the
branch (at the code state, `ee85aa5`) in its own `/tmp` directory, a fresh
`uv venv --managed-python -p <py>`, `uv pip install --only-binary numpy
"<numpy spec>" setuptools pytest`, `python setup.py build_ext --inplace`,
`PYTHONPATH=src python -m pytest tests -q`. Newest numpy 2 per Python as
resolved by uv on 2026-12-14.

| Python | numpy | Build | Tests |
|---|---|---|---|
| 3.11.18 | 2.4.6 (newest with a cp311 wheel) | ok, 0 compiler warnings | 222 passed, 0 warnings |
| 3.12.16 | 2.5.5 | ok, 0 compiler warnings | 222 passed, 0 warnings |
| 3.13.18 | 2.5.5 | ok, 0 compiler warnings | 222 passed, 0 warnings |
| 3.14.10 | 2.5.5 | ok, 0 compiler warnings | 222 passed, 0 warnings |
| 3.12.16 | 2.0.0 (floor) | ok, 0 compiler warnings | 222 passed, 0 warnings |

`cargo test` in `rust/`: 232 passed (nothing under `rust/` changed).
setuptools still prints its packaging deprecation warnings during the build
(license metadata), as before; they are not compiler warnings.

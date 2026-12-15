# numpy 2 port of the C extension, 2026-12-12

Unsupervised run on `agent/numpy2-port` (goal approved by jef 2026-12-12).
The C extension in `src/flint/` now builds against the numpy 2 C API only.
**numpy 1.x support is dropped**: no `#if` paths for numpy 1, no compat
shims. It still uses the legacy user-dtype API (`PyArray_RegisterDataType`,
`PyArray_ArrFuncs`, `PyUFunc_RegisterLoopForType`), not the NEP 42 DType API.

Starting point: the 35 compile errors against numpy 2.5.5 listed in
`notes/container-check.md`, plus one runtime crash found during the port.

## What changed, by error class

All changes are in `src/flint/numpy_flint.c`. `numpy_flint.h` and `flint.h`
are unchanged.

1. **API target.** `#define NPY_TARGET_VERSION NPY_2_0_API_VERSION` next to
   `NPY_NO_DEPRECATED_API`. A build against any numpy 2 header set then
   runs on numpy ≥ 2.0 (checked: a wheel built with numpy 2.5.5 imports and
   works with numpy 2.0.0), and the numpy 2 accessors are all available.

2. **Hidden `PyArray_Descr` fields, dtype registration** (8 errors:
   `alignment`, `c_metadata`, `elsize`, `fields`, `flags`, `metadata`,
   `names`, `subarray`; plus the `f` at the old line 1374). numpy 2 no longer
   lets a user build a `PyArray_Descr` by hand. The descriptor is now a
   `static PyArray_DescrProto npyflint_descr_proto`, filled with the same
   values as before (type set at runtime with `Py_SET_TYPE`, since
   `PyArrayDescr_Type` is not a compile-time constant), and passed to
   `PyArray_RegisterDataType`. numpy registers a copy, so the real descriptor
   is fetched afterwards with `PyArray_DescrFromType(NPY_FLINT)` and used for
   the cast registrations. The unused global `npyflint_descr` (shadowed by a
   local in `PyInit_numpy_flint`) is gone.

3. **`descr->f` for the builtin double** (5 errors, copyswap/copyswapn).
   `descr->f->copyswapn` → `PyDataType_GetArrFuncs(descr)->copyswapn`.

4. **Complex `.real`** (3 errors). numpy 2 complex types are C99 complex
   (`npy_cdouble` is `double _Complex` on gcc), not structs. Complex → flint
   casts read the real part with `npy_crealf` / `npy_creal` / `npy_creall`;
   `COMPLEX_TO_FLINT` takes the accessor as a third argument.

5. **flint → builtin casts (17 errors at the old line 1159, and a runtime
   segfault).** The old casts went through the double dtype's legacy cast
   table: `PyDataType_GetArrFuncs(double)->cast[type]`. Swapping in the
   accessor compiles, but **numpy 2 leaves the legacy cast table of its
   builtin dtypes empty** (the pointer is NULL; checked with a probe build),
   so every `astype()` from flint, or assignment of a flint array into a
   float array, segfaulted. The test suite does not cover these casts, so it
   passed regardless. The casts are now written directly:
   `(type) v` for real types (what numpy's own double casts do),
   `v != 0` for bool, and `npy_csetreal*` / `npy_csetimag*` for complex
   (real part `v`, imaginary 0). The old code also called the double cast
   once per element with count `n`, so it read and wrote `n` elements at
   each position, overrunning the destination buffer. On numpy 1.26 that
   gave the right values with silent heap corruption (a run of several casts
   in one process segfaulted on the unported code). Writing the casts
   per element removes that.

Tests (`tests/test_flint.py`): `np.alltrue` → `np.all` (12 calls), the only
change; numpy 2's Python API forced nothing else.

Build config (`pyproject.toml`): build requires `oldest-supported-numpy` →
`numpy>=2.0`; runtime dependency `numpy>=1.14.5` → `numpy>=2.0`.
`requires-python` stays `>=3.7` as decided in control, but numpy ≥ 2.0
itself needs Python ≥ 3.9, so 3.9 is the real floor. `setup.py` is unchanged
(it declares no numpy dependency, only `np.get_include()`).

## Matrix

Container: Ubuntu 24.04, gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04),
uv 0.13.13, uv-managed CPython. Each row is a fresh `git archive` of the
branch in its own `/tmp` directory, a fresh `uv venv --managed-python -p
<py>`, `uv pip install --only-binary numpy "numpy==<v>" setuptools pytest`,
`python setup.py build_ext --inplace`, `PYTHONPATH=src python -m pytest
tests -q`. Newest numpy 2 per Python as resolved by uv on 2026-12-12.

| Python | numpy | Build | Tests |
|---|---|---|---|
| 3.11.18 | 2.4.6 (newest with a cp311 wheel) | ok, 0 compiler warnings | 56 passed, 0 warnings |
| 3.12.16 | 2.5.5 | ok, 0 compiler warnings | 56 passed, 0 warnings |
| 3.13.18 | 2.5.5 | ok, 0 compiler warnings | 56 passed, 0 warnings |
| 3.14.10 | 2.5.5 | ok, 0 compiler warnings | 56 passed, 0 warnings |
| 3.12.16 | 2.0.0 (floor) | ok, 0 compiler warnings | 56 passed, 0 warnings |

Wheel: `uv build --wheel --python 3.12` (isolated PEP 517 build; there is no
`uv pip wheel` command) → `numpy_flint-0.3.4-cp312-cp312-linux_x86_64.whl`,
metadata `Requires-Dist: numpy>=2.0`. Installed into a fresh 3.12 venv:
`flint.flint(0.2)*3 == flint.flint(0.6)` is `True` with numpy 2.5.5, and also
with numpy 2.0.0.

setuptools prints deprecation warnings during the build
(`tool.setuptools.license-files`, license classifiers); those are packaging
metadata warnings, not compiler warnings, and out of this port's scope.

## Behaviour check beyond the tests

A probe script ran each of 42 operations in its own process, against the
unported code on numpy 1.26.4 and the port on numpy 2.5.5 (3.12 and 3.14)
and 2.0.0: flint → each of 15 builtin dtypes and back, strided copy,
byteswap, sort, argmax/argmin, dot, nonzero, fill, arange, pickle, assignment
into a float64 array, sum, the `0.2*3 == 0.6` check. Results are identical,
except that numpy 2 prints longdouble scalars as `np.longdouble('1.5')`
(NEP 51 repr; same values).

Two failures predate the port and are unchanged by it (not fixed: out of
scope):

- `a.byteswap()` on a flint array segfaults (numpy 1.26 and 2).
- flint scalars don't pickle (`attribute lookup flint on builtins failed`),
  so neither do flint arrays.

Not checked: Windows and macOS builds (MSVC's numpy 2 complex types are
structs, which the `npy_creal*` / `npy_csetreal*` accessors are there to
handle), and the docs build.

# Bug fixes before 0.4.0 (2026-12-15)

Unsupervised run `agent/2026-12-15-bug-fixes`, goal
`notes/goal-2026-12-15-bug-fixes.md`. The four backlog bugs, each with its
tests committed first (strict xfail where a failing test was possible) and
the fix next. 222 tests before, 472 after. Run summary:
`notes/unsupervised-2026-12-15-bug-fixes.md`.

## 1. `__hash__` (tests `75adabe`, fix `fe93ef9`)

**Bug.** `pyflint_hash` ran a one-at-a-time hash over `sizeof(flint)` (24)
bytes starting at `&f`, the address of a local *pointer*: the pointer's
8 bytes plus 16 bytes of stack. Not even stable for one object
(`{x: 1}[x]` with a NaN `x` raised `KeyError` about nine runs in ten).

**Fix.** `return _Py_HashDouble(self, v);`, Python's own float hash, so
`hash(f) == hash(float(f.v))`, ±0.0 and ±inf included, and integral values
hash like ints. A NaN `v` hashes by identity, like a NaN float since 3.10
(`_Py_HashDouble(inst, NaN)` is `_Py_HashPointer(inst)`, i.e.
`object.__hash__(self)`; the tests pin that). `_Py_HashDouble(PyObject*,
double)` is declared in `pyhash.h` on 3.11–3.12 and `cpython/pyhash.h` on
3.13–3.14 (checked in the uv Pythons' headers).

**NaN and ==, checked.** `flint_eq` is false whenever any of `a`, `b`, `v`
is NaN, so a NaN-`v` flint is never `==` anything, itself included
(`test_nan_flint_is_never_equal`): the identity hash is consistent. A flint
with a NaN bound but a non-NaN `v` hashes as `v` and is also never `==`:
still consistent.

**Not consistent with overlap equality, by decision.** Two overlapping
flints with different `v` are `==` but may hash differently; a dict or set
keys flints by `v`. Documented in the C doc comment on `pyflint_hash` and a
paragraph in `docs/index.rst` (after the equality intro). Python's
`flint.__hash__.__doc__` is the slot wrapper's generic "Return hash(self).";
a type slot has no docstring of its own, so the C doc comment is the
`__hash__` docstring.

## 2. Leaks and `__reduce__` (tests `a83ef77`, fix `0cc9370`)

**Bug.** `__getstate__` and `__reduce__` passed `PyFloat_FromDouble(...)`
to `Py_BuildValue` with `"O"`, which takes a new reference: three floats
leaked per call, 72 bytes by tracemalloc. `__reduce__` returned `(type,
(a, b, v))`, which calls the one-argument constructor with three arguments.

**Fix.** Both build with `"d"`. `__reduce__` returns `(type, (v,), (a, b,
v))`, the recipe `__reduce_ex__` already returned, and `__reduce_ex__` now
calls `__reduce__`. `TestState.test_reduce` changed to the new shape
(decision 2).

**Tests** (`tests/test_state.py`): growth under tracemalloc over 20000
calls (< 32 KiB; was ~1.4 MB) for `__getstate__`, `__reduce__`,
`__reduce_ex__` (each protocol) and a pickle round trip; both recipes
rebuild bit for bit (±0.0 both ways, ±inf, NaN, subnormals).

## 3. float16 casts (tests `7fa3b8e`, fix `6e99e9d`)

**Bug.** No flint ↔ float16 cast was registered (lines commented out).

**Which member.** The float32 cast (`FLINT_TO_TYPE(NPY_FLOAT, npy_float)`)
converts `v`, so flint → float16 does too.

**Fix, flint → float16.** numpy's double → half rounding
(`npy_double_to_half`) lives in the static `npymath` library, which the
extension doesn't link; linking it would change `setup.py` for every
cibuildwheel platform, none checkable here. Instead a new helper,
`npycast_flint_via_double`, copies `v` into a float64 buffer, wraps it and
the destination as 1-D arrays (`PyArray_SimpleNewFromData`), and calls
`PyArray_CopyInto`, i.e. numpy's own float64 → float16 cast (unsafe
casting). Results, warnings and `np.errstate` errors are numpy's by
construction. Checked by probe:

- numpy holds the GIL for legacy cast loops (the helper's Python calls
  work, and an error from the inner cast propagates out of `astype`, both
  for `np.errstate(over="raise")` → `FloatingPointError` and for warnings
  as errors);
- the inner cast leaves the FP exception flags set, and the outer legacy
  cast checks them too, so without care an overflow warned twice. The
  helper saves the flags (`fegetexceptflag`) before and restores them
  after: one warning, as numpy's own cast gives.

**Fix, float16 → flint** (was missing): same pattern as float32 → flint
(`float_to_flint`): `v` is the half, the bounds are the neighbouring halves.
`npy_half_to_double`/`npy_half_nextafter` are npymath too, so two small
static helpers do it on the bits (`half_bits_to_double`, exact, NaN keeps
sign and payload like `npy_halfbits_to_doublebits`; `half_bits_next`, C
`nextafter` rules). float16 also registered as coercible to flint, like
float32.

**Tests** (`tests/test_float16.py`, and `test_astype_float16` replacing
`test_astype_float16_has_no_cast`): bitwise against
`np.asarray(v, np.float64).astype(np.float16)` with the same warning list,
for ordinary values, ties and near-ties (which would expose a double
rounding through float32), ±0, ±inf, NaN, subnormals, values rounding to a
subnormal or to 0, ±65504, 65519/65520 and beyond; strided, reversed,
assignment; float16 → flint against `np.nextafter` on float16; round trip;
coercion.

## 4. Out-of-range integer casts (tests `170a416`, fix `d626537`)

**Bug.** `(type) v`: C undefined behaviour for NaN, ±inf and out-of-range
values.

**Fix.** Delegation was possible through the numpy 2.0 C API: the ten
integer casts call the same `npycast_flint_via_double`, so values and
warnings are numpy's float64 → integer cast of `v`. In-range values are
unchanged (truncation either way; `test_casts.py` passes unchanged).
`PyArray_GetCastFunc` is gone in numpy 2 and the builtin legacy cast
table is empty, hence the array-level call.

**No failing test was possible on this platform.** On x86-64 with gcc
13.3, the old C cast gave numpy's results for every test value and for a
random fuzz (10 types × 20 arrays of NaN/inf/huge/±3e9/±300 values), so
the tests passed before the fix and were committed unmarked. The UB shows
under UBSan instead: a build with `CFLAGS=LDFLAGS=-fsanitize=
float-cast-overflow`, run with `LD_PRELOAD=$(gcc
-print-file-name=libubsan.so)`:

| Code | UBSan reports | tests under the sanitizer |
|---|---|---|
| before (`170a416`) | `numpy_flint.c:1288: nan is outside the range of representable values of type 'unsigned int'` | test_int_casts: 6 failed, 84 passed |
| after (`d626537`) | none | whole suite: 472 passed |

**numpy itself is layout-dependent here.** numpy's own float64 → uint32
cast of out-of-range values gives different results for a strided source
than for a contiguous one (its SIMD and scalar loops differ). The flint
cast always sees contiguous buffered chunks, so it matches numpy's
*contiguous* cast, which is decision 5's reference
(`np.asarray(v, np.float64).astype(t)`); the strided test compares with
that.

## Matrix

Container: Ubuntu 24.04, gcc 13.3.0, uv-managed CPython. Each row a fresh
`git archive` of `d626537` (the code state; later commits are docs) in its
own `/tmp` directory, a fresh `uv venv --managed-python -p <py>`, `uv pip
install --only-binary numpy "numpy<spec>" setuptools pytest`, `python
setup.py build_ext --inplace`, `PYTHONPATH=src python -m pytest tests -q`.

| Python | numpy | Build | Tests |
|---|---|---|---|
| 3.11.18 | 2.4.6 (newest with a cp311 wheel) | ok, 0 compiler warnings | 472 passed, 0 warnings |
| 3.12.16 | 2.5.5 | ok, 0 compiler warnings | 472 passed, 0 warnings |
| 3.13.18 | 2.5.5 | ok, 0 compiler warnings | 472 passed, 0 warnings |
| 3.14.10 | 2.5.5 | ok, 0 compiler warnings | 472 passed, 0 warnings |
| 3.12.16 | 2.0.0 (floor) | ok, 0 compiler warnings | 472 passed, 0 warnings |

472 = 222 + 250 new (hash 27, state 81, float16 52, integer casts 90), with
`test_astype_float16` replacing the old float16 test. No xfail marks left.
`git diff 5bc4a54 -- tests/`: `TestState.test_reduce`, the float16 test in
`test_casts.py`, and four new files. `cargo test` in `rust/`: 232 passed;
nothing under `rust/` changed.

## Found on the way (backlog)

- float64 → flint and float32 → flint casts warn "overflow encountered in
  cast" at the type's maximum: `nextafter(max, inf)` sets the FP overflow
  flag, which numpy reports. The scalar `flint(1.797e308)` and float16 →
  flint (bit arithmetic) don't warn. Pre-existing.
- The module comment at `tests/test_casts.py:29` still says float16 has no
  cast from flint; decision 6 allowed no other change in that file.
- flint → float32 is still `(float) v`: out-of-range double → float is
  undefined in plain C (defined as ±inf under IEEE/Annex F, which gcc,
  clang and MSVC follow). Not observed to differ; not in this goal.

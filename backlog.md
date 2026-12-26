# backlog

- Support Python 3.15 (monthly maintenance, `notes/maintenance.md` §3): it
  is out, and numpy 2.5.5 has cp315 wheels. Needs the test matrix on 3.15,
  its classifier, `cp315-*` in cibuildwheel's `build`, 3.15 in
  `Dockerfile.local` (jef, host), and perhaps cibuildwheel 4.x (4.4 builds
  cp315; whether 3.4.1 does is unchecked). Moving to 4.x is jef's call.
- Drop the `pp*` skip selector from `pyproject.toml` (monthly
  maintenance): cibuildwheel 3.x warns "Invalid skip selector: 'pp*'"
  because it builds no PyPy by default. Remove the top-level
  `skip = "pp*"` and make linux `skip = "*musllinux*"`
  (`notes/release-0.4.0.md`).
- Bump the workflows' actions off Node 20 (monthly maintenance; jef,
  host): every run warns "Node.js 20 is deprecated". `checkout@v4`,
  `setup-python@v5`, `upload-artifact@v4`, `download-artifact@v4`,
  `setup-qemu-action@v3`, `configure-pages@v5`, `upload-pages-artifact@v3`
  and `deploy-pages@v4` go to their Node 24 majors (check each action's
  releases first).
- `docs/c_ext.rst:15` shows downstream C projects building with
  `oldest-supported-numpy` and `numpy-flint>=0.3.3`; for numpy 2 it should
  be `numpy>=2.0` and `numpy-flint>=0.4.0` (found at the 0.4.0 release).
- float64 → flint and float32 → flint casts warn "overflow encountered in
  cast" at the type's maximum (`nextafter(max, inf)` sets the overflow
  flag); `flint(1.797e308)` and float16 → flint don't
  (`notes/bug-fixes.md`, found 2026-12-15).
- The module comment at `tests/test_casts.py:29` still says float16 has no
  cast from flint (the 2026-12-15 goal allowed no other edit there).
- flint → float32 is still a C cast `(float) v`; out of float's range that
  is undefined in plain C, though defined (±inf) under IEEE/Annex F, which
  gcc, clang and MSVC follow. Delegate to numpy like the integers if it
  ever matters.
- `*` and `/` mishandle infinite operand bounds: `0 * inf` and `inf / inf`
  are NaN, and `min4`/`max4` in `flint.h` drop or keep a NaN depending on
  its position. [0, 1] * [1, inf] gives [0.9999..., inf], which leaves out
  0 (swapped, it is right), and [0, 0] * [-inf, inf] gives NaN bounds
  (found 2026-12-26; left out of 0.4.1 by jef).
- In-place operators change the flint object itself, so after `b = a;
  a += 1`, `b` changes too. Flints are hashable, so this can also break
  dict and set keys. Python's numbers rebind instead (found 2026-12-26).
- Complex numbers lose their imaginary part: `flint(1) ==
  np.complex128(1+5j)` is True, with only numpy's ComplexWarning, because
  `np.complex128` has a `__float__`. A Python `1+5j` is rejected (found
  2026-12-26; left out of 0.4.1 by jef).
- `sin` misses a minimum that follows a maximum in the same interval:
  `sin` of [0, 5] gives [-0.959, 1]. Fix this one first: it fails on
  ordinary inputs. This and the next five entries were found 2026-12-26;
  details in `notes/elementary-functions.md`, `xfail` tests in
  `tests/test_elementary.py`.
- `sin` and `cos` miss extrema below about -1.35e10, and with an infinite
  bound: the number of periods overflows an `int`.
- `tan` misses a pole when the width exceeds pi by less than its rounding.
- `power` misses the minimum or pole inside a base that spans zero, for
  even or negative exponents: [-1, 1]**2 gives [1, 1].
- `atan2` gives inverted or too narrow bounds when y's upper bound is 0.
- The C math library's error can exceed the 2 ULP (1 for logarithms) that
  flint allows: here for `cbrt`, `log10`, `erfc` and `tanh`, elsewhere for
  others (`pow` 91 ULP on Windows). Needs a decision on wider margins or a
  correctly rounded library.
- `flint(-2)**2` is NaN, because the plain `2` is widened first;
  `flint(-2)**flint(2)` works. And `np.array([flint(-2)])**2` raises
  TypeError on numpy 2.5.5, because `np.square` isn't registered (found
  2026-12-26).

## Closed

- 2026-12-15, `agent/2026-12-15-bug-fixes` (`notes/bug-fixes.md`):
  - `__hash__` hashed a pointer: now Python's float hash of `v`
    (`fe93ef9`).
  - `__getstate__`/`__reduce__` leaked three floats per call, and
    `__reduce__` wasn't a working recipe: fixed (`0cc9370`).
  - No flint ↔ float16 cast: both added (`6e99e9d`).
  - Out-of-range flint → integer casts were C undefined behaviour: now
    numpy's own float64 cast (`d626537`).

# backlog

- **Next, for 0.5.0: CORE-MATH for every math function** (decided by jef
  2026-12-26). The C math library's error can exceed the 2 ULP (1 for
  logarithms) that flint allows: here for `cbrt`, `log10`, `erfc` and
  `tanh`, and for `sin` with huge arguments; elsewhere for others (`pow`
  91 ULP on Windows). The trial of the correctly rounded CORE-MATH library
  for `pow`, `sin`, `cos` and `cbrt` works on Linux and Windows, at up to
  twice the time on CPUs with FMA (branch `agent/core-math-trial`, its
  `trial/core-math/README.md`). Open: the other 19 functions with a Python
  binding, macOS, the 32-bit Windows wheels, a current CORE-MATH, and its
  `exit(1)` calls. The items below come after it.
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
- `**` with integers in arrays: `np.array([flint(-2)])**3` is NaN, because
  numpy's integer to flint cast widens (`tests/test_flint.py`'s
  `test_array` expects that), and `**2` raises TypeError on numpy 2.5.5,
  because `np.square` isn't registered. `flint(2)` as the exponent works.
  An exact cast would change every array operation with integers (found
  2026-12-26; left out of the elementary-logic goal by jef).
- `arctan2` across the negative x axis picks its branch by y's tracked
  value; if that is exactly 0, the bounds go on below -pi while the tracked
  value is +pi, outside them (`notes/elementary-functions.md`).

## Closed

- 2026-12-26, `agent/2026-12-26-elementary-logic`
  (`notes/unsupervised-2026-12-26-elementary-logic.md`): the logic bugs of
  `sin`, `cos`, `tan`, `**` and `arctan2`, and `flint(-2)**2`.
- 2026-12-15, `agent/2026-12-15-bug-fixes` (`notes/bug-fixes.md`):
  - `__hash__` hashed a pointer: now Python's float hash of `v`
    (`fe93ef9`).
  - `__getstate__`/`__reduce__` leaked three floats per call, and
    `__reduce__` wasn't a working recipe: fixed (`0cc9370`).
  - No flint ↔ float16 cast: both added (`6e99e9d`).
  - Out-of-range flint → integer casts were C undefined behaviour: now
    numpy's own float64 cast (`d626537`).

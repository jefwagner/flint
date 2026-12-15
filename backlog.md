# backlog

- Drop `numpy<2` from `.github/workflows/docs.yml` (host-only change): the C
  extension is ported to numpy 2 (`notes/numpy2-port.md`). Draft ready to
  copy over it: `notes/workflows/docs.yml`.
- Update `.github/workflows/build_wheels.yml` (host-only): runners
  ubuntu-20.04/windows-2019/macos-11 are retired, `upload-artifact@v3` is
  deprecated, cibuildwheel 2.12.1 is old. Draft ready to copy over it:
  `notes/workflows/build_wheels.yml` (cibuildwheel 3.4.1, cp311–cp314,
  sdist, PyPI trusted publishing on a `v*` tag); steps in `notes/release.md`.
- Add a flint → float16 cast: none is registered (the `NPY_HALF` lines are
  commented out in `numpy_flint.c`), so `astype(np.float16)` raises
  `TypeError`; `test_astype_float16_has_no_cast` pins that today
  (`notes/casts-byteswap-pickle.md`).
- Decide what flint → integer casts should do out of range: today `(type) v`,
  undefined behaviour in C (on x86-64/gcc it matches numpy's own float64
  casts). The tests check only in-range values.
- Fix `__hash__`: `pyflint_hash` hashes the bytes of the pointer `&f`, not the
  flint, so `hash(flint(1.5)) == hash(flint(1.5))` is `False`.
- Fix the reference leaks in `__getstate__` and `__reduce__`
  (`Py_BuildValue("O...", PyFloat_FromDouble(...))`, ~70 B per call), and
  make `__reduce__` a recipe that rebuilds a flint (it returns
  `(flint, (a, b, v))`, but the constructor takes one argument; pickle uses
  `__reduce_ex__` instead). Changing `__reduce__`'s shape means changing
  `TestState.test_reduce`.
- Support Python 3.15 (monthly maintenance, `notes/maintenance.md` §3): it
  is out, and numpy 2.5.5 has cp315 wheels. Needs the test matrix on 3.15,
  its classifier, `cp315-*` in cibuildwheel's `build`, 3.15 in
  `Dockerfile.local` (jef, host), and perhaps cibuildwheel 4.x (4.4 builds
  cp315; whether 3.4.1 does is unchecked). Moving to 4.x is jef's call.
- `rust/` moves to jef-flint (planned in control).

# backlog

- Support Python 3.15 (monthly maintenance, `notes/maintenance.md` §3): it
  is out, and numpy 2.5.5 has cp315 wheels. Needs the test matrix on 3.15,
  its classifier, `cp315-*` in cibuildwheel's `build`, 3.15 in
  `Dockerfile.local` (jef, host), and perhaps cibuildwheel 4.x (4.4 builds
  cp315; whether 3.4.1 does is unchecked). Moving to 4.x is jef's call.
- `rust/` moves to jef-flint (planned in control).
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

## Closed

- 2026-12-15, `agent/2026-12-15-bug-fixes` (`notes/bug-fixes.md`):
  - `__hash__` hashed a pointer: now Python's float hash of `v`
    (`fe93ef9`).
  - `__getstate__`/`__reduce__` leaked three floats per call, and
    `__reduce__` wasn't a working recipe: fixed (`0cc9370`).
  - No flint ↔ float16 cast: both added (`6e99e9d`).
  - Out-of-range flint → integer casts were C undefined behaviour: now
    numpy's own float64 cast (`d626537`).

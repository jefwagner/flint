# backlog

- Drop `numpy<2` from `.github/workflows/docs.yml` (host-only change): the C
  extension is ported to numpy 2 (`notes/numpy2-port.md`).
- Refresh or remove the 2023-pinned `requirements.txt`.
- Update `.github/workflows/build_wheels.yml` (host-only): runners
  ubuntu-20.04/windows-2019/macos-11 are retired, `upload-artifact@v3` is
  deprecated, cibuildwheel 2.12.1 is old.
- Add tests for flint → builtin casts (`astype` to each numpy type,
  assigning a flint array into a float array). None exist: the numpy 2 port
  found them segfaulting only by probing (`notes/numpy2-port.md`).
- Fix `byteswap()` on a flint array: it segfaults (numpy 1.26 and 2, before
  and after the port).
- Make flints picklable: `pickle.dumps(flint(1.5))` fails with "attribute
  lookup flint on builtins failed", so flint arrays don't pickle either.
- Long term: replace the C extension with the Rust crate `rust/flint-simd`.

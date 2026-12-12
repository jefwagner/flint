# backlog

- Drop `numpy<2` from `.github/workflows/docs.yml` (host-only change): the C
  extension is ported to numpy 2 (`notes/numpy2-port.md`).
- Refresh or remove the 2023-pinned `requirements.txt`.
- Update `.github/workflows/build_wheels.yml` (host-only): runners
  ubuntu-20.04/windows-2019/macos-11 are retired, `upload-artifact@v3` is
  deprecated, cibuildwheel 2.12.1 is old.
- Long term: replace the C extension with the Rust crate `rust/flint-simd`.

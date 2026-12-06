# backlog

- Port `src/flint/numpy_flint.c` to the numpy 2 C API, then drop `numpy<2`
  from `.github/workflows/docs.yml` (host-only change). Also replace
  `np.alltrue` in the tests. Start from the error list in
  `notes/container-check.md`.
- Replace `oldest-supported-numpy` in `pyproject.toml` (deprecated) and
  refresh or remove the 2023-pinned `requirements.txt`.
- Update `.github/workflows/build_wheels.yml` (host-only): runners
  ubuntu-20.04/windows-2019/macos-11 are retired, `upload-artifact@v3` is
  deprecated, cibuildwheel 2.12.1 is old.
- Long term: replace the C extension with the Rust crate `rust/flint-simd`.

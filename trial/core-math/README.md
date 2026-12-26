# Trial: CORE-MATH instead of the system math library

Can flint use a vendored, correctly rounded math library, so that `sin`,
`**` and the others are guaranteed to contain the exact result? This tries
the four functions `pow`, `sin`, `cos` and `cbrt`, without Python. `cos` is
here because flint's `sin` calls it.

**Give up if** array math takes more than 4 times as long as now, or if it
can't be built cleanly on Windows (jef, 2026-12-26).

**Accepted:** x86-64 CPUs without FMA instructions, mostly from before about
2013, may be slower than that (jef, 2026-12-26).

## Run it

In PowerShell, start the `.ps1` files with
`powershell -ExecutionPolicy Bypass -File`. Windows needs the Clang component
of the Visual Studio Build Tools; the package scripts need uv.

| | Linux | Windows |
|---|---|---|
| The functions alone | `run.sh` | `run.ps1` |
| The Python package | `run_package.sh` | `run_package.ps1` |

- **The functions alone:** accuracy, a checksum that has to be the same on
  every platform, and the time per flint, without and with FMA.
- **The Python package:** builds a wheel with the system's library and one
  with CORE-MATH, runs the test suite on both, and compares their speed in
  numpy arrays.

## Results

2026-12-26, x86-64. Linux: Ryzen 5 2600, gcc 13, glibc 2.39. Windows: jef's
PC, clang 16.0.5. Times are nanoseconds per flint.

**The functions alone**

| Function | Linux | no FMA | FMA | Windows | no FMA | FMA |
|---|---|---|---|---|---|---|
| `pow` | 108 | 339 (3.1x) | 143 (1.3x) | 192 | 754 (3.9x) | 167 (0.9x) |
| `sin` | 94 | 346 (3.7x) | 170 (1.8x) | 96 | 662 (6.9x) | 183 (1.9x) |
| `cos` | 94 | 343 (3.6x) | 168 (1.7x) | 95 | 663 (7.0x) | 179 (1.8x) |
| `cbrt` | 76 | 81 (1.1x) | 71 (0.95x) | 170 | 115 (0.7x) | 89 (0.5x) |

- **Accuracy:** CORE-MATH was correctly rounded in all 8000 cases of
  `tests/core_math_cases.txt` on both, and on Linux in 400,000 other random
  ones compared with mpmath. The checksums are the same on both.
- **glibc's `sin`** was off by up to 3800 ULP for huge arguments (above
  about 1e37 here) next to a multiple of pi. flint allows for 2.

**The Python package, in numpy arrays**, with Python 3.12:

| | Linux | FMA | no FMA | Windows | FMA | no FMA |
|---|---|---|---|---|---|---|
| `sin` | 83 | 173 (2.1x) | 363 (4.4x) | 98 | 194 (2.0x) | 695 (7.1x) |
| `cos` | 82 | 167 (2.0x) | 360 (4.4x) | 101 | 185 (1.8x) | 684 (6.8x) |
| `cbrt` | 76 | 73 (0.96x) | 86 (1.1x) | 172 | 97 (0.6x) | 120 (0.7x) |
| `x**y` | 108 | 143 (1.3x) | 359 (3.3x) | 184 | 165 (0.9x) | 780 (4.2x) |
| `sin` of one flint | 117 | 187 (1.6x) | 335 (2.9x) | 162 | 219 (1.4x) | 719 (4.5x) |

The full test suite passes on Linux with Python 3.11 to 3.14 (797 tests) and
from the sdist on 3.12, and on Windows with 3.12. With the system's library,
792 pass and the 5 for CORE-MATH are skipped, on both.

**Conclusion: it works.** With FMA it stays within the limit on both, and on
Windows `**` and `cbrt` get faster.

## How it's in the package

- `flint.h` takes `pow`, `sin`, `cos` and `cbrt` from macros (`FLINT_SIN`).
  By default they are the system's, so C programs that include it don't
  change, and don't get the better accuracy either.
- The numpy extension defines them in `vendor/core-math/flint_core_math.h`.
  On x86-64 it holds each function twice, with and without FMA, and picks
  one when it is imported. `FLINT_NO_FMA=1` forces the slower ones.
- `flint.numpy_flint._math_library` says which are in use.
- On Windows, `setup.py` compiles CORE-MATH with clang-cl and the rest with
  MSVC. Without Clang it stops with an explanation.
- `FLINT_SYSTEM_MATH=1` builds without CORE-MATH. 32-bit builds always do:
  there are no 128-bit integers. So the win32 wheels stay approximate.

## The vendored files

`vendor/core-math/` comes from CORE-MATH, MIT license, commit
`c421893` (2024-04-08), by way of <https://github.com/mockingbirdnest/core-math>:
the project's own server wasn't reachable. That is an old version; take the
current one before using this for real. Changed for flint:

- 64-bit integers no longer rely on `long`, which has 32 bits on Windows:
  `__builtin_clzl`, literals such as `1ul`, and `(long)`.
- `pow` uses a small `flint_roundeven`, because `__builtin_roundeven` can
  need a C library function that Windows doesn't have.

The files that start with `fma_` or `flint_`, or end with `_fma.c`, are
flint's own.

Still to solve: `pow`, `sin` and `cos` print a message and call `exit(1)` if
their last fallback fails, which would kill Python. And the macOS wheels
haven't been tried.

The Windows build warns about `printf` formats in `print_dint` and
`print_qint`. They are for debugging and nothing calls them: remove them.

`core_math_cases.txt` is made by `gen_cases.py`, which needs mpmath and a CORE-MATH
checkout.

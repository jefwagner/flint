# Trial: CORE-MATH instead of the system math library

Can flint use a vendored, correctly rounded math library, so that `sin`,
`**` and the others are guaranteed to contain the exact result? This tries
the four functions `pow`, `sin`, `cos` and `cbrt`, without Python. `cos` is
here because flint's `sin` calls it.

**Give up if** array math takes more than 4 times as long as now, or if it
can't be built cleanly on Windows (jef, 2026-12-26).

## Run it

- Linux: `trial/core-math/run.sh`
- Windows, in PowerShell:
  `powershell -ExecutionPolicy Bypass -File trial\core-math\run.ps1`
  (needs the Clang component of the Visual Studio Build Tools)

Each builds twice, without and with `-mfma` (FMA instructions, in x86-64
CPUs since about 2013), and checks the accuracy, a checksum that has to be
the same on every platform, and the time per flint.

## Results

Linux, x86-64 (Ryzen 5 2600), gcc 13, glibc 2.39, 2026-12-26. Times are
nanoseconds per flint in flint's own C functions, without numpy.

| Function | System | CORE-MATH | With FMA |
|---|---|---|---|
| `pow` | 108 | 339 (3.1x) | 143 (1.3x) |
| `sin` | 94 | 346 (3.7x) | 170 (1.8x) |
| `cos` | 94 | 343 (3.6x) | 168 (1.7x) |
| `cbrt` | 76 | 81 (1.1x) | 71 (0.95x) |

- **Accuracy:** CORE-MATH was correctly rounded in all 8000 cases of
  `cases.txt`, and in 400,000 other random ones compared with mpmath.
- **glibc's `sin`** was off by up to 3800 ULP for huge arguments (above
  about 1e37 here) next to a multiple of pi. flint allows for 2.

Windows: not run yet. The script hasn't been tried either.

## The vendored files

`vendor/` comes from CORE-MATH, MIT license (in each `.c` file), commit
`c421893` (2024-04-08), by way of <https://github.com/mockingbirdnest/core-math>:
the project's own server wasn't reachable. That is an old version; take the
current one before using this for real. Changed for flint:

- 64-bit integers no longer rely on `long`, which has 32 bits on Windows:
  `__builtin_clzl`, literals such as `1ul`, and `(long)`.
- `pow` uses a small `flint_roundeven`, because `__builtin_roundeven` can
  need a C library function that Windows doesn't have.

Still to solve: `pow`, `sin` and `cos` print a message and call `exit(1)` if
their last fallback fails, which would kill Python.

`cases.txt` is made by `gen_cases.py`, which needs mpmath and a CORE-MATH
checkout.

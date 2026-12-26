# CORE-MATH in flint

Since 0.5.0, flint's math functions come from
[CORE-MATH](https://core-math.gitlabpages.inria.fr/), so that every one of
them is guaranteed to contain the exact result. The C math libraries promise
no accuracy, and some are off by more than flint's margin
(`notes/elementary-functions.md`). The files, where they come from and what
was changed: `vendor/core-math/README.md`.

## How it works

- **Functions:** `pow hypot atan2 cbrt exp exp2 expm1 log log2 log10 log1p
  sin cos tan asin acos atan sinh cosh tanh asinh acosh atanh`. `sqrt` is
  exact enough everywhere (IEEE-754). `erf` and `erfc` have no Python
  binding, and stay with the C library in `flint.h`.
- **Margin:** 1 ULP. A correctly rounded result is less than 1 ULP from the
  exact one. For `pow` and `atan2`, CORE-MATH has a last rounding test that
  could fail for arguments nobody has found; then the result is within 1
  ULP, so the bounds hold too. Where `atan2` shifts an angle by 2 pi it
  keeps 2 ULP, for the rounding of 2 pi and of the sum.
- **Choice of library:** `flint.h` calls `FLINT_MATH(sin)` and goes
  `FLINT_MATH_ULP` outward. By default that is the C library and 2 ULP, so C
  programs that include it don't change. The numpy extension defines both,
  in `flint_core_math.h`.
- **FMA:** x86-64 CPUs since about 2013 have instructions that make these
  functions up to twice as fast. Each function is compiled with and without
  them, and one is picked at import. The results are the same.
- **Windows:** `setup.py` compiles CORE-MATH with clang-cl, because MSVC has
  no 128-bit integers, and the rest with MSVC. Without Clang it stops and
  says what to install.
- **32-bit:** no 128-bit integers either, so those builds use the C library.
  There are no 32-bit Windows wheels any more.

For tests and bug reports:

- `flint.numpy_flint._math_library`: "core-math, fma", "core-math" or
  "system".
- `FLINT_NO_FMA=1`, when importing: use the functions without FMA.
- `FLINT_SYSTEM_MATH=1`, when building: use the C library.

## Speed

Nanoseconds per flint in numpy arrays, 2026-12-26, Ryzen 5 2600, gcc 13,
glibc 2.39, Python 3.12. jef's limit is 4 times the system's time with FMA;
without it, slower is allowed.

| Function | System | FMA | No FMA |
|---|---|---|---|
| `x + y` | 15 | 15 (1.04x) | 16 (1.06x) |
| `x**y` | 106 | 141 (1.33x) | 329 (3.10x) |
| `hypot` | 60 | 51 (0.86x) | 67 (1.13x) |
| `arctan2` | 91 | 71 (0.78x) | 79 (0.88x) |
| `cbrt` | 74 | 64 (0.87x) | 78 (1.05x) |
| `exp` | 34 | 26 (0.77x) | 42 (1.23x) |
| `exp2` | 33 | 27 (0.82x) | 42 (1.28x) |
| `expm1` | 61 | 37 (0.62x) | 51 (0.84x) |
| `sin` | 85 | 115 (1.35x) | 207 (2.44x) |
| `cos` | 87 | 125 (1.44x) | 246 (2.82x) |
| `tan` | 80 | 101 (1.26x) | 243 (3.03x) |
| `arctan` | 52 | 55 (1.05x) | 61 (1.18x) |
| `sinh` | 93 | 50 (0.54x) | 66 (0.71x) |
| `cosh` | 48 | 47 (0.98x) | 64 (1.34x) |
| `tanh` | 90 | 78 (0.86x) | 74 (0.82x) |
| `arcsinh` | 73 | 81 (1.11x) | 81 (1.11x) |
| `log` | 25 | 32 (1.27x) | 66 (2.66x) |
| `log2` | 26 | 36 (1.42x) | 44 (1.72x) |
| `log10` | 39 | 36 (0.92x) | 82 (2.10x) |
| `log1p` | 68 | 37 (0.54x) | 47 (0.69x) |
| `arccosh` | 53 | 54 (1.02x) | 69 (1.31x) |
| `arcsin` | 55 | 59 (1.08x) | 75 (1.36x) |
| `arccos` | 54 | 48 (0.89x) | 64 (1.18x) |
| `arctanh` | 91 | 65 (0.72x) | 80 (0.88x) |
| `sin` of one flint | 116 | 139 (1.20x) | 212 (1.83x) |

The wheel grows from 0.18 to 1.1 MB (Linux, x86-64).

On jef's Windows PC (Python 3.12, Clang 16; PR #35 has the full table), FMA
takes 0.19 to 1.38 times the system's time, `cos` being the slowest. Without
FMA, five functions take more than 4 times: `tan` 5.34, `log10` 5.15, `cos`
4.66, `log` 4.14 and `x**y` 4.09. jef accepted that.

To measure this elsewhere, and run the tests with both libraries:

```sh
vendor/core-math/tools/run_package.sh
```

```powershell
powershell -ExecutionPolicy Bypass -File vendor\core-math\tools\run_package.ps1
```

## Checks

2026-12-26, on x86-64 Linux unless it says otherwise.

- **Test suite, 863 passed, no warnings:** wheels built from the sdist on
  Python 3.11 (numpy 2.4.6), 3.13 and 3.14 (2.5.5), and on 3.12 with numpy
  2.0.0; on 3.12 with numpy 2.5.5 also a wheel from the source tree. With
  the system's library, 793 pass and the 70 for CORE-MATH are skipped.
- **Clang 16** (the version on jef's PC), on Linux: all tests pass there
  too, with the same checksums as gcc's.
- **mpmath:** 7,196,292 random points, at least 125,245 per function, compared
  with FMA: all correctly rounded, and all exact values inside the bounds.
  Four random intervals around each point contained the exact value too. This
  was a scratch script, with the functions of `gen_cases.py`.
- **The tests notice the difference:** with the system's library they find
  wrongly rounded results in all 23 functions, and missed exact values in 2.
- **Windows,** on jef's PC, with clang-cl and Microsoft's headers: 862
  passed, 1 skipped; 792 passed, 71 skipped with the system's library.
- **Build workflow,** run 52011177577 on `b0f3c7e`: all 20 wheels pass their
  tests, on x86-64 and ARM Linux, Intel and ARM macOS, and Windows. The wheel
  tests compare checksums of 20,000 results per function, so all platforms
  give the same bits.

ARM Linux wheels are compiled and tested under emulation, and there is much
more to compile now: the workflow took 25 minutes, up from 12 to 16.

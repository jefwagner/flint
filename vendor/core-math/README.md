# CORE-MATH for flint

Correctly rounded math functions, for the numpy extension. How flint uses
them, their speed and how they were checked: `notes/core-math.md`.

**Source:** <https://core-math.gitlabpages.inria.fr/>, MIT license, commit
`74fcd1094a316164c94481f40f5c9658439bee63` (2026-10-08), `src/binary64/`.
It was taken from an unofficial mirror,
<https://github.com/Cactus-proj/core-math>, because the project's own server
was down. An older commit from another mirror, `c421893` (2024-04-08), is in
its history.

**Don't edit the function folders.** `tools/vendor.py` writes them:

```sh
python vendor/core-math/tools/vendor.py <core-math checkout>
```

It stops if an update contains something the changes below don't catch.
After an update, change the commit above, run `tools/gen_cases.py` (needs
mpmath) and the tests. The checksums in `tests/test_core_math.py` mustn't
change: a correctly rounded result has only one value.

## Changes to CORE-MATH

- **No 32-bit `long`,** which is what Windows has: literals such as `1ul`,
  `(long)`, `long` variables, and `__builtin_expect` of 64-bit values.
- **`roundeven`** comes from `flint_roundeven.h`. The compilers' own can
  become a call to a C library function that not every system has.
- **No `exit`:** where the last rounding test of `pow` or `atan2` fails,
  CORE-MATH prints a message and ends the program. Nobody has found such
  arguments. Here the function returns its result, which is within 1 ULP,
  and flint's bounds allow for that.
- **No output:** the functions that print numbers for debugging are gone.
- **`unsigned __int128`** always, instead of `_BitInt(128)` where there is
  one.

## Flint's own files

- `flint_core_math.h`: connects the functions to `flint.h`, and picks the
  ones with or without FMA instructions when the module is imported.
- `fma_begin.h`, `fma_end.h` and `*/*_fma.c`: compile each function a second
  time, with FMA, for x86-64.
- `flint_roundeven.h`, see above.
- `tools/`: `vendor.py`, `gen_cases.py` (writes `tests/core_math_cases.txt`),
  and `run_package.sh` and `run_package.ps1` (test the package with the
  system's library and with CORE-MATH, and compare the speed with
  `bench_numpy.py`).

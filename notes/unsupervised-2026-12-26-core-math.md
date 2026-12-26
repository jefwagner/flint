# Unsupervised run: CORE-MATH for every math function

2026-12-26, Claude Code, branch `agent/2026-12-26-core-math` from `dev`.
Goal: `notes/goal-2026-12-26-core-math.md`. **Status: done.**

**All 23 math functions with a Python binding now contain the exact result**,
with a margin of 1 ULP. They come from CORE-MATH, a correctly rounded
library, instead of the system's.

## Before merging (jef)

1. **On the Windows PC:** the 19 functions that weren't in the trial haven't
   been compiled with clang-cl yet.
   ```powershell
   powershell -ExecutionPolicy Bypass -File vendor\core-math\tools\run_package.ps1
   ```
   Expect 792 passed and 71 skipped for `system`, 862 passed and 1 skipped
   for `core-math` (the skipped one compiles a C program with `cc`).
2. **On GitHub:** run the Build workflow on this branch. It is the first run
   on ARM and on a Mac. Expect 20 wheels. The ARM Linux ones will take
   longer than before: they are compiled under emulation.

## What was done

- **Merged the trial branch,** and replaced its four functions by the
  current CORE-MATH (commit `74fcd109`, 2026-10-08), plus the other 19.
- **`vendor/core-math/tools/vendor.py` makes the copy and every change to
  it,** so an update is one command. It stops when something is left that
  could break on Windows or end the program.
- **Made it safe:** no `exit`, no output, nothing that depends on the size
  of `long`, no `roundeven` call. Only `pow` and `atan2` could still call
  `exit`; the goal also named `hypot`, but there only its test program does.
- **Bounds:** 1 ULP instead of 2, except where `atan2` shifts by 2 pi.
- **`flint.h` by itself** still uses the C library and 2 ULP.
- **No 32-bit Windows wheels.** cibuildwheel lists the 20 others.
- **The CPU check** for FMA now asks the CPU itself. The compiler's helper
  for it failed to link with one of the Clangs tried.
- **Docs, readme, notes, changelog** (0.5.0, unreleased). `__version__` is
  unchanged.

## Test results

Details in `notes/core-math.md`.

- **863 passed, no failures or warnings,** on Python 3.11 to 3.14, on 3.12
  with numpy 2.0.0, and from the sdist. With `FLINT_SYSTEM_MATH=1`: 793
  passed, 70 skipped.
- **mpmath:** 7.2 million random points, at least 125,000 per function. All
  results were correctly rounded and inside the bounds.
- **Speed with FMA:** 0.54 to 1.44 times the system's time; the limit was 4.
  About half of the functions got faster. Without FMA: up to 3.1 times.
- **No existing test was changed** outside `tests/test_core_math.py`, which
  was the trial's. Its 2000 cases for each of 4 functions are now 500 for
  each of 23.

## What was learned

- The current CORE-MATH gives the same bits as the 2024 version for the four
  functions of the trial, and is faster.
- With the system's library, the new tests find wrongly rounded results in
  all 23 functions on this Linux.

## Current state and next steps

- Not checked: clang-cl with Microsoft's headers for the new functions, and
  running on ARM or a Mac.
- CORE-MATH came from an unofficial mirror. What was vendored was scanned
  for system calls, file access and unexpected includes or assembly, and
  its results were checked, but it wasn't compared with the official server.
- After the merge: release 0.5.0 (`notes/release.md`), and
  `agent/core-math-trial` can be deleted; its history is in this branch.

## Spend

Unmetered: Claude Code on jef's plan (`spend.py` has no session file here).

## For the catalog

- numpy-flint's guarantee now covers all its math functions, on the branch
  for 0.5.0 (unreleased), by vendoring CORE-MATH.
- CORE-MATH works in a Python extension on Linux, and on Windows through
  clang-cl. The recipe (a copy script, FMA chosen at import, checksums in
  the tests) is reusable, for example for jef-flint's functions.

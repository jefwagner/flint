# Goal: guaranteed math functions with CORE-MATH, for 0.5.0

**Approved by jef on 2026-12-26.** Run with `/unsupervised-run`.

## Goal

Every math function of the Python package contains the exact result, on every platform we ship a wheel for. The system's math library is replaced by CORE-MATH, which is correctly rounded. The next release becomes **0.5.0**, and the docs say what is now guaranteed.

The trial on `agent/core-math-trial` did this for `pow`, `sin`, `cos` and `cbrt` on Linux and Windows. Read its `trial/core-math/README.md` first: the build, the FMA choice and the speed are explained there.

0.4.2 is closed, and the roadmap on `dev` already says 0.5.0 is next.

## Work, in this order

1. **Merge `agent/core-math-trial`** into the run's branch. Expect conflicts in `pyproject.toml` (keep `dev`'s license settings, and add CORE-MATH's license file) and `tests/test_elementary.py` (keep `dev`'s version).
2. **Vendor the current CORE-MATH** from `worktree/core-math-upstream`, commit `74fcd109` (2026-10-08), and replace the trial's 2024 copies of `pow`, `sin`, `cos` and `cbrt`.
   - Read it there, never change it, and take only the files the functions need: not the MPFR, OpenMP, test or table-generating ones.
   - It comes from an unofficial mirror, <https://github.com/Cactus-proj/core-math>, because the official server was down. Its history contains the trial's 2024 commit, so it is verified up to there. Read what gets vendored for anything that isn't math, and record the source and commit in the README.
   - Already checked on Linux: the four functions give the same bits as the 2024 copies, and are faster (with FMA `sin` takes 1.3 times the system's time, it was 1.8).
3. **Add the other 19 functions:** `exp exp2 expm1 log log2 log10 log1p tan asin acos atan atan2 sinh cosh tanh asinh acosh atanh hypot`. `erf` and `erfc` have no Python binding, so they stay as they are.
4. **Make the vendored code safe,** the four trial functions included:
   - No `exit` and no `printf`. Only `pow`, `atan2` and `hypot` still give up with `exit`: return their best result there, which must be within 1 ULP, so that the 1 ULP margin still contains the exact value.
   - No 32-bit `long` traps: `1ul`, `(long)`, `long` variables, `clzl`, `ctzl`. No call to `roundeven`, which Windows lacks; the Clang on jef's PC is version 16. Check the inline assembly with clang-cl in mind.
   - They may set `errno`: fine, but flint must not depend on it.
   - List every change in a README in `vendor/core-math/`.
5. **Narrow the margin** from 2 ULP to 1 where the function is CORE-MATH's. Keep 2 where `atan2` adds or subtracts 2 pi, because that sum has rounding errors of its own.
6. **Keep `flint.h` working by itself.** A C program that includes it still gets the system's functions and the 2 ULP margin (1 for the logarithms, as now). The docs say the guarantee is for the Python package.
7. **Drop the 32-bit Windows wheels** with a `*-win32` skip in `pyproject.toml`, so the workflow needs no change. A 32-bit source build still works, with the system's library.
8. **Tidy up.** Move the useful trial scripts and results to `vendor/core-math/` and `notes/core-math.md`, and remove `trial/`.

## Constraints

- Base branch `dev`. Work test-first, with small commits. Commit messages follow the repo's style from the start: no WIP commits.
- Don't change `.github/workflows/`, `legacy/` or `.devcontainer/`. If a workflow change turns out to be needed, describe it for jef.
- No new runtime dependency. mpmath only in a scratch environment.
- Don't change `__version__`: that belongs to the release branch.
- **Speed limit:** at most 4 times the system library's time in numpy arrays, on a CPU with FMA. A function that is slower keeps the system's library and its margin, and the docs list it as approximate.
- If one function can't be made to work, do the same with it, finish the others, and report it.
- Out of scope: `*` and `/` with infinite bounds, integers with `**` in arrays, new functions, SIMD.

## Tests

- For each function: about 500 cases, half of them CORE-MATH's known worst cases, compared bit for bit with correctly rounded results from mpmath. Run them with and without FMA.
- For each function: random intervals must contain the exact result, checked against mpmath's values with **no slack**. Include domain edges, huge and tiny arguments, and `atan2` across the negative x axis.
- A checksum over many results per function, so that every platform's wheel tests show whether it gives the same bits as Linux.
- As a scratch check, 100,000 random points per function against mpmath. Record the result.
- Don't weaken existing tests. Any test whose expected value has to change is listed in the summary, with the reason.

## Definition of done

- The full suite passes from wheels on Python 3.11-3.14, on 3.12 with numpy 2.0.0, and from the sdist, with no failures or warnings. A build with `FLINT_SYSTEM_MATH=1` passes too.
- `notes/core-math.md` has a speed table for all functions, with and without FMA, and the size of the wheel.
- `run_package.ps1` and `run_package.sh` cover all functions, so that jef can check Windows with one command.
- Updated: `docs/`, `readme.md`, the caution in `flint.h`, `notes/elementary-functions.md`, `notes/release.md` (20 wheels instead of 24, Clang on Windows), `backlog.md`, `AGENTS.md`, and an unreleased 0.5.0 changelog entry.
- Branch `agent/<date>-core-math` pushed, PR to `dev` opened and not merged, summary written, jef notified once.

## After the run, for jef

- Run `run_package.ps1` on Windows, **before merging**: the 19 new functions will never have been compiled there.
- Run the Build workflow on the branch. It is the first test on macOS and ARM. GitHub's Windows image lists the Clang component that `setup.py` looks for, so it should need no change.

## Spend cap

$10 (agreed by jef), checked with `spend.py` under pi. Claude Code runs on jef's plan, which has no meter: record the spend as unmetered.

## Decided by jef, 2026-12-26

- CORE-MATH comes from the mirror above.
- The 32-bit Windows wheels are dropped.
- A Windows source build without Clang stops with an error that explains what to install, as in the trial.

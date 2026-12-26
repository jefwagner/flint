# Goal: fix the logic bugs in sin, cos, tan, power and atan2, and integer operands of `**`

**Approved by jef on 2026-12-26.** Run with `/unsupervised-run`.

## Goal

`flint_sin`, `flint_cos`, `flint_tan`, `flint_power` and `flint_atan2` in `src/flint/flint.h` never miss an extremum, pole or branch inside the input interval. The only error left is the C math library's own. Read `notes/elementary-functions.md` first: it lists each bug with an example.

Also, an integer operand of `**` on a single flint is converted exactly, as `flint(n)` does, so `flint(-2)**2` equals `flint(-2)**flint(2)` instead of being NaN.

## Required behaviour

- **sin, cos:** correct for every finite interval, including starts below -1.35e10 and up to about 1e300. No float-to-`int` casts, and no reduction by a rounded 2 pi, which drifts for large arguments. Suggested: a width of 2 pi or more gives `[-1, 1]`; otherwise the signs of the derivative at both ends, plus whether the width exceeds pi, say which extrema are inside.
- **tan:** a rounded width at or above the double just below pi counts as containing a pole. Slightly too wide is fine; missing a pole is not.
- **sin, cos, tan with infinite bounds:** one infinite bound, or both with opposite signs, gives `[-1, 1]` (tan: `[-inf, inf]`). Both bounds the same infinity, or any NaN, gives NaN.
- **power, exact integer exponent, base spanning or touching 0:** even positive has lower bound 0; odd positive keeps its corners; 0 gives 1; negative even has upper bound `inf`; negative odd gives `[-inf, inf]` if the base spans 0. `[-1, 0]**-1` must reach `-inf`, not `+inf`.
- **power, otherwise:** unchanged. A negative base with a non-integer or non-zero-width exponent stays NaN. `flint_inplace_power` calls `flint_power`, so they can't diverge.
- **atan2:** when y's upper bound is 0 (either sign of zero), use the branch near -pi for negative x, and cover -pi to 0 when x spans 0. Bounds are never inverted, never more than 2 pi apart (plus rounding), and contain every angle modulo 2 pi. Results may still pass +-pi to stay in one piece.

## Integer operands of `**`

- **Cause:** `pyflint_from_number` in `src/flint/numpy_flint.c` turns every operand into a float and widens it by 1 ULP, so `2` becomes an interval around 2.
- **Fix:** for `**` and `**=` only, convert Python ints (including `bool`) and numpy integer scalars exactly as the `flint(n)` constructor does. Share that code with `pyflint_init` instead of copying it. This applies to either operand, so `(-2)**flint(2)` gets an exact base too.
- **Must hold:** `flint(-2)**n` has the same three members as `flint(-2)**flint(n)`, for `**`, `**=` and `np.int64(n)`. The same goes for `n**flint(2)` with a Python int `n`.
- **Unchanged:** ints too big for a float still raise `OverflowError`, and non-numbers still raise `TypeError`. Floats are still widened, so `flint(-2)**2.0` stays NaN: flint's casting rules treat a float as inexact.
- **Unchanged:** `+ - * /` and comparisons still widen plain ints. Making them exact would narrow results and could change what `==` returns.

## Constraints

- Base branch `dev`. Work test-first, one commit per function, and one for the integer operands.
- Keep the 2 ULP margins and the tracked value `v` as they are. Don't change the other functions, the public API or the version number.
- Out of scope: math library accuracy, `*` and `/` with infinite bounds, and arrays: `np.array([flint(-2)])**3` stays NaN and `**2` still raises `TypeError`. The array cast from int widens too, and `test_flint.py:945` asserts that it does. Keep both in `backlog.md`.
- Don't touch `legacy/`, `.github/workflows/` or `.devcontainer/`. No new dependencies; mpmath only in a scratch venv.
- New bugs found outside this scope go in `backlog.md`, not in the code.

## Tests

- Remove all 10 `xfail` markers in `tests/test_elementary.py`; those tests must pass. Don't weaken any existing test.
- For sin and cos, test every start region against none, one and both extrema. The missing "start before the maximum, reach both" case is how the sin bug got through.
- Add fixed-seed random-interval containment tests for all five functions, with wide, narrow, large-argument and zero-touching cases. Allow about 1000 ULP of slack: wheel builds run these on every platform's math library.
- In `tests/test_operands.py`, test integer operands of `**`: even, odd, zero and negative exponents, `bool`, `np.int64`, both operand orders, `**=`, `OverflowError`, and `flint(-2)**2.0` still NaN.
- Confirm the new random `sin` test fails on the old code.
- Repeat the mpmath logic check from the notes' Method section as a scratch script, and record the result.

## Definition of done

- The full suite from `AGENTS.md` passes on Python 3.11-3.14 with numpy 2: 0 failed, 0 xfailed, 0 warnings. Build inside the worktree and check that its `.so` is the one imported.
- `flint(-2)**2` contains 4 and isn't NaN.
- The mpmath check finds no miss over 1000 ULP in the five functions.
- Updated: the caution in `flint.h`, `docs/index.rst` (around line 149), `notes/elementary-functions.md`, `backlog.md`, an unreleased `changelog.md` entry saying C users must rebuild, and the test count in `AGENTS.md`. The docs still call these functions approximate, because of library accuracy.
- Branch `agent/<date>-elementary-logic` pushed, PR to `dev` opened and not merged, summary written, jef notified once.

## Spend cap

$10 (agreed by jef), checked with `spend.py` under pi. Claude Code runs on jef's plan, which has no meter: record the spend as unmetered. If one function blocks, finish the others and report it.

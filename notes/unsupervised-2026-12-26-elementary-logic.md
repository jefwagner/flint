# Unsupervised run: logic bugs in sin, cos, tan, ** and arctan2

2026-12-26, Claude Code, branch `agent/2026-12-26-elementary-logic` from
`dev`. Goal: `notes/goal-2026-12-26-elementary-logic.md`. **Status: done.**

## What was done

- **`sin`, `cos`:** the slopes at both ends and the width say which extrema
  are inside. No period count and no reduction by a rounded 2 pi, so it
  holds up to 1e300. `sin` of [0, 5] is now [-1, 1].
- **`tan`:** finds the pole in an interval barely wider than pi.
- **`**`:** finds the minimum or the pole at a base of zero. `**=` uses the
  same code.
- **`arctan2`:** right when y ends at zero, whatever the zero's sign.
- **`flint(-2)**2` is 4:** integer operands of `**` are exact, on either
  side and in `**=`.
- All 10 `xfail` markers are gone, and there are 119 more tests.
- Docs, readme, notes, backlog and an unreleased changelog entry updated.

## Please look at in review

- **One existing test changed.** `test_numeric_operands` said that an
  integer gives the same bits as its float under every operator. For `**`
  it now expects the bits of `flint(n)`; the other operators are as before.
- **Objects with `__index__` but no `__float__`** also count as integers in
  `**`. The goal named only Python ints and numpy integers, but the same
  test expects such an object to behave like the int.
- **A negative base with an exponent like [2, 3]** is now NaN. It gave
  numbers, because both ends are integers; the goal says NaN for any
  exponent of nonzero width.
- **`[0, 0]` to a negative odd power** gives [-inf, inf], as division by
  zero does.
- **`arctan2` with the origin in the box** includes the angle 0, which C
  defines there. So y around zero with x = [-1, 0] gives [-pi, pi], wider
  than before.
- **y exactly 0 with a negative x** stays near +pi (the goal's text, read
  literally, would move it to -pi, away from the tracked value).
- **Three commits are titled `WIP-tan`, `WIP-power` and `WIP-atan2`**, with
  no body: a slip, not amended because this repo doesn't rewrite history.
  The commit after them, "Finish the tan, power and arctan2 fixes",
  describes all three.

## What was learned

- `sin`'s missing check had full line coverage: a coverage report can't
  show code that isn't there. The new tests compare with exactly located
  extrema instead.
- `cos` could also miss an extremum at a large positive argument, because
  multiples of a rounded 2 pi drift, but only one right at the end of the
  interval, and by very little: near 9e8 an upper bound came out 6e-16
  below 1.

## Test results

- Full suite: 792 passed, no failures, xfails or warnings, on Python 3.11
  (numpy 2.4.6) and 3.12, 3.13 and 3.14 (numpy 2.5.5).
- The new random `sin` test fails on the old code, as do tests for each of
  the other bugs.
- mpmath at 200 bits: 12,000 random intervals each for `sin`, `cos`, `tan`
  and `**`, 6000 boxes for `arctan2`: no point outside the bounds. The same
  script finds the old `sin` and `arctan2` bugs.
- Only run here, on x86-64 glibc. macOS and Windows get their first run in
  the wheel builds.
- The docs build, except that hawkmoth can't parse the C pages here: the
  container has no clang headers.

## Next steps

- Review and merge the PR to `dev`. C users must rebuild when it's released.
- Decide on the accuracy of the math library (`backlog.md`).
- Integers in arrays with `**` (`backlog.md`): `np.array([flint(-2)])**3`
  is still NaN and `**2` still raises TypeError.

## Spend

Unmetered: Claude Code on jef's plan. `spend.py` only reads pi sessions.

## For the catalog

- numpy-flint: the elementary functions' logic bugs are fixed on `dev` once
  this merges, unreleased. What keeps them approximate is only the C math
  library's accuracy.
- For jef-flint: if its Rust `sin` was ported from this C code, it may have
  the same missing case (not checked).

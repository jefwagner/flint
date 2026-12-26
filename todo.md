# todo

Goal: numpy-flint 0.4.1, Part A of brief-2026-12-26-release-0.4.1.md.
Branch `agent/2026-12-26-release-0.4.1` from `dev`. Never commit
`notes/from-control/`.

- [x] 1. Delete `rust/` so that the crate lives only in jefwagner/jef-flint.
  - `AGENTS.md` and `backlog.md` no longer describe a crate here;
    `agentkit.toml`, `.devcontainer/`, `legacy/` and `.gitignore` (whose
    `**/target` still serves `legacy/flint-rs/`) are untouched.
  - The 472 tests still pass.
- [x] 2. Make `/`, `/=` and `*=` contain the exact result.
  - A divisor containing zero (inside, as a bound, or [0, 0]) gives bounds
    [-inf, inf]; `v` stays the float quotient; NaN behaves as before.
  - Scalar `*=` and `/=` give the same bounds as `*` and `/`; 0.4.0 never
    rounds them outward (jef, 2026-12-26: fix it here, beyond the brief).
  - Covers scalars, plain numbers on either side, in-place, and contiguous
    and strided arrays.
  - Fixed-seed containment tests against `Fraction` for `+ - * /`, plain
    and in-place, with random floats and exact 53-bit integers.
  - Plain `/` by a divisor without zero is bit-identical to 0.4.0.
- [x] 3. Convert Python operands correctly, so that huge ints and
      non-numbers behave as they do for floats.
  - `flint(2**70)` works; `flint(10**400)` and `flint(-10**400)` raise
    OverflowError.
  - Huge ints raise OverflowError in arithmetic, ordering and array
    assignment; `==` is False and `!=` is True (jef, 2026-12-26).
  - Non-numbers (str, None, ...): `==` False, `!=` True, `<` TypeError.
  - Strings are rejected with TypeError in arithmetic and array assignment
    too; 0.4.0 parses them (jef, 2026-12-26).
  - Comparison with numbers, numpy scalars and arrays is unchanged.
- [x] 4. Check the elementary functions, without changing them.
  - Each logic bug gets a strict xfail test and a backlog entry.
  - ULP errors against mpmath go in `notes/elementary-functions.md` only,
    not in the test suite.
  - The readme and docs say which functions the guarantee covers, and that
    for `*` and `/` it needs finite operand bounds (`backlog.md`).

Close: release commit (version, `docs/c_ext.rst` and its backlog entry,
changelog), full matrix, 24 wheel identifiers, push, PR to `dev`.

# Goal: flint's cast tests, byteswap and pickle

## Approval

Approved by jef, 2026-12-14, in a control session
(`dispatch/flint/goal-2026-12-14-casts-byteswap-pickle.md`). Approval
covers this exact text.

**Base branch:** `dev` at or after `59df136` (PR #14, the numpy 2 port).
Work on `agent/2026-12-14-casts-byteswap-pickle`, branched from `dev`, and
push it there. Never merge, and never push to `dev` or `main`. If
`notes/numpy2-port.md` is missing, or `pyproject.toml` doesn't require
`numpy>=2.0`, stop at once and report `blocked`: the base is wrong.

**Agent: Claude Code (jef's plan). No spend tracking:** `spend.py` doesn't
measure it and doesn't apply. Omit `--spend` from `notify-jef`. The
countable limits are:

- **Steps:** the Goal's steps, in order. Each ends green (the checks
  below) and committed.
- **At most 15 commits** on the branch.
- **Wall clock: 5 hours** from the first commit. When the time is up,
  finish the commit in hand and close.
- **Stall rule:** two failed attempts at one sub-problem means record it
  in `notes/` and move on. If it blocks everything left, stop.
- If a usage-limit message appears, stop new work, commit, and close.

## Context

Read `AGENTS.md`, `notes/numpy2-port.md` (especially "flint → builtin
casts" and "Behaviour check beyond the tests"),
`notes/unsupervised-2026-12-12-numpy2-port.md` and `backlog.md` first,
then `src/flint/numpy_flint.c`.

The numpy 2 port found three gaps that the 56-test suite doesn't cover:

- **flint → builtin casts have no tests.** With numpy 2's empty legacy
  cast tables they segfaulted, and the suite still passed. The port
  rewrote them as direct per-element conversions and fixed an old buffer
  overrun. Only a throwaway probe checked them.
- **`a.byteswap()` on a flint array segfaults,** on numpy 1.26 and 2,
  before and after the port.
- **flints don't pickle:** `pickle.dumps(flint(1.5))` fails with
  "attribute lookup flint on builtins failed", so flint arrays don't
  either. The message suggests the type's `tp_name` has no module path,
  so pickle looks the class up in `builtins`. That's a hypothesis:
  confirm or replace it before fixing.

Baseline at `59df136`: 56 passed, 0 warnings, on Python 3.11 (numpy
2.4.6), 3.12–3.14 (numpy 2.5.5) and 3.12 with numpy 2.0.0; `cargo test`
in `rust/` 232 passed.

## Decisions made in control (jef, 2026-12-14; don't reopen)

1. **Tests first, then fixes.** Each bug gets a test that fails (or is
   marked `xfail(strict=True)`) in one commit, and the fix that makes it
   pass in the next, with the mark removed. A segfaulting test must not
   take down the session: run it in a subprocess (for example a helper
   that runs a snippet with `sys.executable -c` and checks the return
   code and output) until it's fixed.
2. **The existing 56 tests don't change.** New tests go in new files
   under `tests/`, or appended to `tests/test_flint.py` without touching
   the existing tests.
3. **Cast semantics are what the port wrote:** `(type) v` for real
   types, `v != 0` for bool, real part `v` and imaginary 0 for complex.
   The tests pin that behaviour; they don't change it. If a test shows
   a cast that looks wrong (an overflow to an integer type, say), record
   it in the summary and `backlog.md`, and don't change it.
4. **Pickling round-trips exactly.** A flint scalar and a flint array
   (1-D, 2-D, non-contiguous) unpickle to bit-identical bounds and
   tracked value under every pickle protocol from 2 to the highest,
   including ±0.0, ±inf and NaN bounds. The fix keeps the legacy
   user-dtype API (no NEP 42). If the fix changes the type's name (a
   module-qualified `tp_name`), the summary says so and shows the new
   `repr(type(flint(1.5)))`.
5. **`byteswap` is correct, not only crash-free.** `a.byteswap()`
   reverses the bytes of each double in the flint struct instead of
   crashing; `a.byteswap().byteswap()` equals `a` bit for bit; and
   `byteswap(inplace=True)` behaves the same. Checked on contiguous and
   strided arrays.
6. **`requirements.txt`:** delete
   it if nothing in the repo reads it (`rg requirements.txt`, including
   `.github/workflows/`, `docs/` and `setup.py`). If something does,
   leave it and record what reads it in the summary and `backlog.md`.
   Its 2023 pins are not refreshed.

## Goal

### Step 1: flint → builtin cast tests

Tests for `astype` from a flint array to each of numpy's 15 builtin
numeric dtypes (bool, the signed and unsigned integers, float16/32/64,
longdouble, complex64/128/clongdouble), and for assigning a flint array
into a float64 array. Cover contiguous and strided sources, and several
casts in one process (the old overrun corrupted the heap only after
more than one). Expected values come from decision 3, computed
independently of the cast (from each flint's tracked value with numpy's
own scalar conversions). No fix is expected; if a test fails, it's a
finding (decision 3).

### Step 2: byteswap

The test, then the fix (decision 1, 5). Find where the swap path goes
wrong (likely `copyswap`/`copyswapn` with `swap` set, in
`numpy_flint.c`) and say in the commit body what it was.

### Step 3: pickle

The test, then the fix (decision 1, 4).

### Step 4: housekeeping and docs

- `requirements.txt` per decision 6.
- `backlog.md`: remove the three items done, and the `requirements.txt`
  item if decision 6 deleted the file. Add any finding from step 1.
- `notes/casts-byteswap-pickle.md`: what each bug was, how it was fixed,
  and the matrix below with exact versions.
- `AGENTS.md`: the test count in the C extension recipe, and the Status.

## Definition of done

Each matrix row is a fresh `git archive` of the branch in its own `/tmp`
directory and a fresh `uv venv --managed-python -p <python>`, as in
`notes/numpy2-port.md`.

| Check | Expect |
|---|---|
| Python 3.11, newest numpy 2 with a cp311 wheel | builds, 0 compiler warnings; all tests pass, 0 warnings |
| Python 3.12, 3.13, 3.14, newest numpy 2 | same |
| Python 3.12, numpy 2.0.0 | same |
| test count | 56 plus the new ones; no existing test changed, skipped or loosened |
| strict xfail marks | none left from steps 2–3 |
| `git diff 59df136 -- tests/test_flint.py` | only appended tests |
| `cargo test` in `rust/` | 232 passed (nothing under `rust/` changes) |
| `notes/casts-byteswap-pickle.md` | the bugs, the fixes, the matrix |

If step 2 or 3 stalls, the run is `partial`: the test stays as a strict
xfail with a reason, and the summary and `backlog.md` say where it
stopped. Step 1 and step 4 are still required.

Also required:

- The end of the run follows `unsupervised-run`: a run summary in
  `notes/unsupervised-<date>-casts-byteswap-pickle.md` with a "For the
  catalog" section, then `close-chunk` (its changelog entry names this
  goal), then `notify-jef`.
- The summary says the version in `src/flint/__init__.py` was not bumped
  (releases are jef's).

## Constraints

- **Don't touch `.github/workflows/`** (host-only), **`rust/`, `legacy/`,
  `.devcontainer/`, `agentkit.toml`, `test.ipynb`.**
- **Don't build against the system Python** (`/usr/bin/python3`); use uv
  venvs. Build products stay in gitignored paths or `/tmp`.
- **Out of scope:** the NEP 42 DType API; new features or API changes
  beyond what pickling needs; other bugs found on the way (to
  `backlog.md`); docs content and the docs build; the workflows;
  `requires-python`; version bumps, tags, releases, PyPI.
- No bulk reformatting of the C sources: the diff should be the fixes.
- Don't change an expectation in the table above to make it pass:
  changing one counts as not done.

## Hand-off (jef, on the host)

```sh
cp ~/tools/control/dispatch/flint/goal-2026-12-14-casts-byteswap-pickle.md ~/projects/flint/goal.md
agentkit up ~/projects/flint
tmux new-window -n flint -c ~/projects/flint "agentkit shell ~/projects/flint -- claude"
```

Then run `/unsupervised-run`. After the run, review
`agent/2026-12-14-casts-byteswap-pickle` in `~/src/flint` and merge it
into `dev` by PR.

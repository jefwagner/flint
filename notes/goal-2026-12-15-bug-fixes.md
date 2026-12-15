# Goal: numpy-flint's bug fixes before 0.4.0

## Approval

Approved by jef, 2026-12-15, in a control session
(`dispatch/flint/goal-2026-12-15-bug-fixes.md`). Approval covers this
exact text.

**Base branch:** `dev` at or after `5bc4a54` (PR #20, after the release
prep). Work on `agent/2026-12-15-bug-fixes`, branched from `dev`, and push
it there. Never merge, and never push to `dev` or `main`. If
`notes/release.md` is missing, or `pyproject.toml` doesn't say
`requires-python = ">=3.11"`, stop at once and report `blocked`: the base
is wrong.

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

Read `AGENTS.md`, `backlog.md`, `notes/casts-byteswap-pickle.md`
("Findings", the pickle section and "Other findings"), `notes/release.md`
and `notes/numpy2-port.md` (the test matrix) first, then
`src/flint/numpy_flint.c`.

numpy-flint 0.4.0 is in preparation (`notes/release.md`); these four
backlog bugs come before the release:

1. **`__hash__` hashes a pointer.** `pyflint_hash` hashes the bytes of
   `&f`, not the flint, so `hash(flint(1.5)) == hash(flint(1.5))` is
   `False`.
2. **`__getstate__` and `__reduce__` leak,** about 70 bytes per call
   (`Py_BuildValue("O…", PyFloat_FromDouble(…))` keeps an extra reference
   to each new float). And `__reduce__` returns `(flint, (a, b, v))`,
   which can't rebuild a flint (the constructor takes one argument);
   pickle works only because it prefers `__reduce_ex__`, which returns
   `(type, (v,), (a, b, v))`.
3. **No flint → float16 cast:** the `NPY_HALF` lines are commented out,
   so `a.astype(np.float16)` raises `TypeError`;
   `test_astype_float16_has_no_cast` pins that.
4. **Out-of-range flint → integer casts are undefined behaviour:** a plain
   C cast. On x86-64 with gcc they happen to match numpy's own float64
   casts, warning included, but nothing defines or pins that.

Baseline at `5bc4a54`: 222 tests pass on Python 3.11 (numpy 2.4.6) and
3.12 (numpy 2.5.5), per the release-prep session; 3.13, 3.14 and the
numpy 2.0.0 floor as in `notes/numpy2-port.md`.

## Decisions made in control (jef, 2026-12-15; don't reopen)

1. **`__hash__` hashes the tracked value `v` with Python's float hash**
   (`hash(f) == hash(float(v))` for every flint with a non-NaN `v`, ±0.0
   and ±inf included). A NaN `v` hashes the way Python hashes a NaN
   float: by object identity since Python 3.10 (`_Py_HashDouble(self,
   v)`). That's consistent only if a NaN flint is never `==` anything:
   check it and record the result. The hash does not try to agree with
   overlap equality: two flints that are `==` by overlap but have
   different `v` may hash differently, so a dict or set keys flints by
   `v`, not by overlap. Document this in the `__hash__` docstring and in
   the docs page that describes equality (a short paragraph; no other docs
   content).
2. **The leaks are fixed, and `__reduce__` returns the same recipe as
   `__reduce_ex__`:** `(type, (v,), (a, b, v))`, so `__reduce__` alone
   rebuilds a flint bit for bit. This changes `TestState.test_reduce`:
   allowed, and only that test (decision 6).
3. **The float16 cast is registered like the float32 cast,** converting
   the same member the float32 cast converts (check which; record it),
   with numpy's own double → half rounding. Check the reverse cast,
   float16 → flint, and add it if missing, by the same pattern as
   float32 → flint. `test_astype_float16_has_no_cast` becomes a test that
   the cast works (decision 6).
4. **Out-of-range integer casts do exactly what numpy's float64 cast of
   `v` does,** values and warnings, by construction: delegate to numpy's
   own float64 → integer cast (for example convert to float64 then call
   numpy's cast loop for the target type), rather than re-implementing
   its rules in C. In-range results must not change. If delegation isn't
   possible through the C API numpy 2.0 provides, record why and
   implement the behaviour numpy documents, with the C undefined
   behaviour removed, and say so in the summary.
5. **Tests first, then fixes.** Each bug gets a failing test (or a
   `xfail(strict=True)`) in one commit and the fix that makes it pass in
   the next, with the mark removed. The tests:
   - hash: equal for flints with the same `v` (including built by
     different arithmetic paths), equal to `hash(float(v))`, ±0.0 and
     ±inf; a NaN flint hashes without error; a flint works as a dict key
     and in a set;
   - leaks: `tracemalloc` (or `sys.getrefcount` on the returned floats)
     shows no growth over many calls of `__getstate__`, `__reduce__` and
     `__reduce_ex__`; `__reduce__`'s recipe rebuilds a flint bit for bit;
   - float16: arrays of ordinary values, ±0.0, ±inf, NaN, subnormals and
     values beyond float16's range, against
     `np.asarray(<the same member>, np.float64).astype(np.float16)`;
   - integers: NaN, ±inf, values just outside and far outside each
     integer type's range, and negatives into unsigned types, against
     `np.asarray(v, np.float64).astype(<type>)`, with the same
     RuntimeWarning (or none) as numpy.
6. **`tests/` is the contract.** Changes allowed to existing tests:
   `TestState.test_reduce` (decision 2) and
   `test_astype_float16_has_no_cast` (decision 3), and nothing else. New
   tests are appended or go in new files.

## Goal

### Step 1: `__hash__`

Decision 1. Tests, then the fix, then the docstring and the docs
paragraph.

### Step 2: the leaks and `__reduce__`

Decision 2.

### Step 3: the float16 cast

Decision 3.

### Step 4: out-of-range integer casts

Decision 4.

### Step 5: docs

- `notes/bug-fixes.md`: each bug, its fix, the test matrix results.
- `backlog.md`: the four entries closed, each with its commit; anything
  found on the way added.
- `AGENTS.md` Status: the bug fixes done; next the 0.4.0 release
  (`notes/release.md`, jef's).
- `changelog.md` through `close-chunk`.

## Definition of done

Each matrix row is a fresh `git archive` of the branch in its own `/tmp`
directory and a fresh `uv venv --managed-python -p <python>`, as in
`notes/numpy2-port.md`.

| Check | Expect |
|---|---|
| Python 3.11, newest numpy 2 with a cp311 wheel | builds, 0 compiler warnings; all tests pass, 0 warnings |
| Python 3.12, 3.13, 3.14, newest numpy 2 | same |
| Python 3.12, numpy 2.0.0 | same |
| test count | 222 plus the new ones |
| strict xfail marks | none left |
| `git diff 5bc4a54 -- tests/` | only decision 6's two changed tests, plus appended or new tests |
| `cargo test` in `rust/` | unchanged (nothing under `rust/` changes) |
| `notes/bug-fixes.md` | the bugs, the fixes, the matrix |

If a step stalls, the run is `partial`: its test stays a strict xfail with
a reason, and the summary and `backlog.md` say where it stopped. Step 5 is
still required.

Also required:

- The end of the run follows `unsupervised-run`: a run summary in
  `notes/unsupervised-<date>-bug-fixes.md` with a "For the catalog"
  section, then `close-chunk` (its changelog entry names this goal), then
  `notify-jef`.
- The summary says the version in `src/flint/__init__.py` was not changed
  (releases are jef's).

## Constraints

- **Don't touch `.github/workflows/`** (host-only), **`rust/`, `legacy/`,
  `.devcontainer/`, `agentkit.toml`, `test.ipynb`, `pyproject.toml`.**
- **Don't build against the system Python** (`/usr/bin/python3`); use uv
  venvs. Build products stay in gitignored paths or `/tmp`.
- **Out of scope:** the NEP 42 DType API; a hash that agrees with overlap
  equality; new casts beyond float16; other bugs found on the way (to
  `backlog.md`); docs beyond decision 1's paragraph; Python 3.15;
  cibuildwheel; version bumps, tags, releases, PyPI.
- No bulk reformatting of the C sources: the diff should be the fixes.
- Don't change an expectation in the table above to make it pass:
  changing one counts as not done.

## Hand-off (jef, on the host)

```sh
cp ~/tools/control/dispatch/flint/goal-2026-12-15-bug-fixes.md ~/projects/flint/goal.md
agentkit up ~/projects/flint
tmux new-window -n flint -c ~/projects/flint "agentkit shell ~/projects/flint -- claude"
```

Then run `/unsupervised-run`. After the run, review
`agent/2026-12-15-bug-fixes` in `~/src/flint` and merge it into `dev` by
PR.

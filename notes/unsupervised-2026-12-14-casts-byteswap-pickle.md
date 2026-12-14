# Unsupervised run: cast tests, byteswap and pickle, 2026-12-14

**Status: done.** All four steps are complete, with no stalls. Branch
`agent/2026-12-14-casts-byteswap-pickle`, from `dev` at `59df136`. It is
pushed and not merged. Goal: `notes/goal-2026-12-14-casts-byteswap-pickle.md`.
Agent: Claude Code (Opus 5.5) on jef's plan. There was no spend tracking, as
the goal says. 10 commits: 9 through this summary, plus one correcting
this count.

**The version in `src/flint/__init__.py` (0.3.4) was not bumped.** Releases
are jef's.

**Visible change: the type is renamed.** `repr(type(flint(1.5)))` was
`<class 'flint'>` and is now `<class 'flint.flint'>`, and
`flint.flint.__module__` is `'flint'`. Reprs of the dtype (`dtype(flint)`) and
of arrays (`array([1.5], dtype=flint)`) are unchanged.

## What was done

1. **Step 1: cast tests** (`tests/test_casts.py`, 76 tests, commit `266eb71`).
   They pin the cast semantics from decision 3 for bool, the ten C integer
   types, float32/64, longdouble and the three complex types. Sources are
   contiguous, strided, reversed, 2-D and transposed. They also cover
   assignment into float64 arrays and many casts in one process and in a
   subprocess. Expected values come from each flint's tracked value through
   `np.float64(v).astype(dtype)`. The bounds are set away from `v`, so a cast
   that read `a` or `b` would fail. Every test passed on the first run, so
   the casts have no bug.
2. **Step 2: byteswap.** Test `7e852c7` (strict xfail, in a subprocess, with
   all five checks exiting 139), then fix `3a330ae`. Cause: numpy's in-place
   swap calls `copyswapn(dst, stride, NULL, -1, n, 1, arr)`.
   `npyflint_copyswapn` took its per-field path and passed `&(_src->b)` (that
   is, address 8) to the double `copyswapn`, which then copied from address 8.
   The fix passes NULL on for each field. A probe build confirmed the
   arguments.
3. **Step 3: pickle.** Test `56766f8` (strict xfail), then fix `ad9c866`.
   The hypothesis was confirmed, and there was a second cause behind it:
   - `tp_name` `"flint"` gave `__module__ == "builtins"`. It is now
     `"flint.flint"`.
   - `__reduce__` returns `(flint, (a, b, v))`. Unpickling calls that as
     `flint(a, b, v)`, and the one-argument constructor rejects it.

   I added a `__reduce_ex__` returning `(type, (v,), (a, b, v))`, which
   pickle prefers. `__reduce__` is unchanged because the existing
   `test_reduce` pins its shape. Arrays needed nothing more. 85 tests:
   - scalars, alone and in containers, and 1-D, 2-D, Fortran-ordered,
     strided, reversed, one-element and empty arrays;
   - protocols 2–5, bit-identical, with ±0.0, ±inf, NaN of either sign and
     a subnormal;
   - copy and deepcopy.
4. **Step 4: housekeeping.**
   - Deleted `requirements.txt` (`ee85aa5`). `rg` found no reader: only
     `backlog.md`, `AGENTS.md` and old notes mention it.
   - Added `notes/casts-byteswap-pickle.md`, with the bugs, the fixes and
     the matrix.
   - `backlog.md`: removed the three items done and the `requirements.txt`
     item, and added the findings.
   - `AGENTS.md`: the test count (222), the `tests/` layout, the Status and
     the notes listing (`a09ba4c`).
   - `close-chunk`: wrote the changelog entry naming this goal and reset
     `todo.md` to its stub.

## Choices made without asking (within the goal)

- **`tp_name = "flint.flint"`, not `"flint.numpy_flint.flint"`.** It is the
  public import path, and it gives the shorter repr. Pickles record it, so
  it should stay stable if the Rust crate later replaces the extension
  behind `from flint import flint`. This does depend on `flint/__init__.py`
  re-exporting the type.
- **A `__reduce_ex__` instead of a three-argument constructor.** Making
  pickle use the existing `(type, (a, b, v))` recipe would mean
  `flint(a, b, v)` builds an interval, which is a public API change. The
  goal keeps API changes to what pickling needs, so I left the constructor
  alone. As a result, `__reduce__` alone is still not a working recipe
  (backlog item).
- **float16.** The goal lists float16 among the cast targets, but there is
  no flint → float16 cast: it is commented out in the C source.
  `test_astype_float16_has_no_cast` pins the `TypeError`. Per decision 3 it
  is recorded as a finding and not changed. The other 15 dtypes are tested,
  plus `long`/`longlong` and their unsigned forms as separate C types.
- **Out-of-range integer casts** are undefined behaviour in C, so the tests
  only check in-range values. On x86-64 with gcc they matched numpy's own
  float64 casts exactly, but that is not pinned.

## What was learned

- numpy's `byteswap` (in place, and the copying form, which swaps its copy in
  place) signals "no source" to `copyswapn` with `src = NULL,
  sstride = -1`. A user `copyswapn` must not do pointer arithmetic on `src`
  in that case.
- A legacy user dtype pickles as `(np.dtype, (<type object>, False, True),
  state)` plus the raw bytes. So array pickling depends only on the scalar
  type being importable by its `__module__` and `__name__`.
- Python sets `__module__` to `builtins` for a static type whose `tp_name`
  has no dot.
- `copy.copy` and `copy.deepcopy` of a flint already worked through numpy
  generic's `__copy__` and `__deepcopy__`, even while pickle was broken.
- Two more pre-existing bugs, both in `backlog.md` and not fixed (out of
  scope):
  - `pyflint_hash` hashes the pointer `&f`, so `hash(flint(1.5)) ==
    hash(flint(1.5))` is `False`.
  - `__getstate__` and `__reduce__` leak their three floats, about 70 B per
    call by tracemalloc. The new `__reduce_ex__` doesn't leak.

## Test results (Definition of done)

Container: Ubuntu 24.04, gcc 13.3.0, uv 0.13.13, uv-managed CPython. Each
row is a fresh `git archive` copy under `/tmp` with a fresh
`uv venv --managed-python`.

| Check | Result |
|---|---|
| Python 3.11.18, numpy 2.4.6 (newest with a cp311 wheel) | builds, 0 compiler warnings; 222 passed, 0 warnings |
| Python 3.12.16, numpy 2.5.5 | same |
| Python 3.13.18, numpy 2.5.5 | same |
| Python 3.14.10, numpy 2.5.5 | same |
| Python 3.12.16, numpy 2.0.0 | same |
| Test count | 222 = 56 + 166 (76 casts, 5 byteswap, 85 pickle); no existing test changed, skipped or loosened |
| Strict xfail marks | none left (`grep xfail tests/` finds nothing) |
| `git diff 59df136 -- tests/test_flint.py` | empty: no change at all |
| `cargo test` in `rust/` | 232 passed (nothing under `rust/` changed) |
| `notes/casts-byteswap-pickle.md` | the bugs, the fixes, the matrix |

I ran the matrix at the code state `ee85aa5`. After that only docs changed,
and the 3.12 / numpy 2.5.5 row was run again at the close: 222 passed, 0
compiler warnings. `git diff 59df136` shows no changes to `.github/`,
`rust/`, `legacy/`, `.devcontainer/`, `agentkit.toml` or `test.ipynb`.

## Current state and next steps

- The branch is ready for review and a PR to `dev`.
- For jef to decide:
  - a version bump and release. The type rename to `flint.flint` is
    user-visible, and pickling is new;
  - which of the new backlog items to take on: the float16 cast, the
    out-of-range cast policy, `__hash__`, and the leaks plus the
    `__reduce__` recipe. `__hash__` is the most serious, because flints in
    sets and dicts misbehave.
- Still open from before, host-only: `docs.yml` `numpy<2` and
  `build_wheels.yml`.

## For the catalog

- flint (C extension): flint arrays now byteswap, and flints and flint
  arrays pickle. The scalar type is now named `flint.flint`. The suite has
  222 tests, covering the flint → builtin casts. Matrix: Python 3.11–3.14,
  numpy 2.0.0–2.5.5, all green.
- General lesson for numpy legacy user dtypes: `copyswapn` gets
  `src = NULL` for an in-place swap. A static type's `tp_name` needs a
  module path (`"pkg.name"`) for pickle to find it, and the reduce recipe
  must match what the constructor accepts.
- Known open bugs: `__hash__` hashes a pointer, so equal flints hash
  differently. There is no float16 cast.

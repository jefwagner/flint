# Unsupervised run: numpy-flint's bug fixes before 0.4.0 (2026-12-15)

**Status: done.** Branch `agent/2026-12-15-bug-fixes` from `dev` at
`5bc4a54`, Claude Code on jef's plan (no spend meter). 10 commits (limit 15),
well inside the 5-hour clock. Goal: `notes/goal-2026-12-15-bug-fixes.md`.
Full detail: `notes/bug-fixes.md`.

## What was done

Each step was a tests commit followed by a fix commit, green at each step.

| Step | Tests | Fix | What |
|---|---|---|---|
| 1 `__hash__` | `75adabe` | `fe93ef9` | `_Py_HashDouble(self, v)`: Python's float hash of `v`, NaN by identity. Doc comment and a paragraph in `docs/index.rst` |
| 2 leaks, `__reduce__` | `a83ef77` | `0cc9370` | `"d"` instead of `"O"` + `PyFloat_FromDouble` (72 B/call leaked); `__reduce__` = `(type, (v,), (a, b, v))` = `__reduce_ex__` |
| 3 float16 | `7fa3b8e` | `6e99e9d` | flint → float16 of `v` through numpy's own float64 → float16 cast; float16 → flint added (bounds = neighbouring halves); float16 coerces like float32 |
| 4 integer casts | `170a416` | `d626537` | the ten integer casts delegate to numpy's float64 → integer cast |
| 5 docs | | `bf38f3e` | `notes/bug-fixes.md`, backlog, AGENTS.md status, changelog (close-chunk), todo cleared |

**Version not changed:** `src/flint/__init__.py` still says `0.4.0`, as on
`dev`. Releases are jef's.

## What was learned

- **Delegating to numpy works through the numpy 2.0 C API.** The helper
  `npycast_flint_via_double` copies `v` into a float64 buffer, wraps it and
  the destination with `PyArray_SimpleNewFromData`, and calls
  `PyArray_CopyInto` (unsafe casting). numpy holds the GIL for legacy cast
  loops, and errors from the inner cast propagate out of `astype`
  (`np.errstate(...="raise")` and warnings-as-errors both work). One snag:
  the inner cast leaves the FP exception flags set, and the outer legacy
  cast checks them too, so a warning came out twice. Saving and restoring
  the flags (`fegetexceptflag`/`fesetexceptflag`) fixes it, leaving one
  warning, as numpy's own cast gives.
- **Why delegate for float16 rather than link npymath:**
  `npy_double_to_half` and the other `npy_half_*` functions live in the
  static `libnpymath.a`. Linking it would change `setup.py` for every
  cibuildwheel platform, which can't be checked here. float16 → flint needs
  only exact bit operations, written as two small static helpers.
- **The integer UB was invisible here.** On x86-64/gcc 13.3 the old
  `(type) v` matched numpy for every test value and a random fuzz, so step
  4 couldn't have a strict xfail: its tests went in unmarked and passing.
  UBSan (`-fsanitize=float-cast-overflow`, `LD_PRELOAD` libubsan) showed
  the UB before the fix (a report, and 6 failing tests) and none after (472
  pass under the sanitizer).
- **numpy's own float64 → uint32 cast is layout-dependent** for
  out-of-range values (strided ≠ contiguous). The flint cast matches
  numpy's contiguous cast, which is the goal's reference, and the strided
  test compares against that.
- **NaN and `==`:** a flint with any NaN member is never `==` anything,
  itself included, so the identity hash for a NaN `v` is consistent
  (checked by test).
- The old pointer hash wasn't even stable per object, so a test that
  relied on it failed only about nine runs in ten under the old code. It
  was made deterministic by pinning `hash(nan_flint) ==
  object.__hash__(nan_flint)`.

## Current state and tests

Definition of done, all met:

| Check | Result |
|---|---|
| 3.11.18, numpy 2.4.6 | build ok, 0 compiler warnings; 472 passed, 0 warnings |
| 3.12.16 / 3.13.18 / 3.14.10, numpy 2.5.5 | same, each |
| 3.12.16, numpy 2.0.0 | same |
| test count | 472 = 222 + 250 new |
| strict xfail marks | none |
| `git diff 5bc4a54 -- tests/` | `TestState.test_reduce`, `test_astype_float16_has_no_cast` → `test_astype_float16`, and four new files (`test_hash.py`, `test_state.py`, `test_float16.py`, `test_int_casts.py`) |
| `cargo test` in `rust/` | 232 passed; nothing under `rust/` changed |
| `notes/bug-fixes.md` | written |

Each matrix row was a fresh `git archive` of `d626537` (the last code
commit) in its own `/tmp` directory with a fresh `uv venv --managed-python`.
The end-of-run check at the docs HEAD (3.12, numpy 2.5.5): 472 passed.

Nothing under `.github/`, `rust/`, `legacy/`, `.devcontainer/`,
`agentkit.toml`, `test.ipynb` or `pyproject.toml` changed.

## Next steps

- jef: review and merge `agent/2026-12-15-bug-fixes` into `dev` by PR, then
  the 0.4.0 release (`notes/release.md`).
- Backlog additions (small, pre-existing): float32/float64 → flint warn
  "overflow" at the type's maximum; a stale comment at
  `tests/test_casts.py:29`; flint → float32 is still a C cast.
- For review: the helper calls numpy's array machinery from inside a cast
  loop. That's a few allocations per buffered chunk (8192 elements by
  default): slower than a C cast for the integer and float16 casts, but
  they aren't hot paths.

## Spend

Not tracked: Claude Code on jef's plan (the goal says `spend.py` doesn't
apply).

## For the catalog

- numpy-flint: the four pre-0.4.0 bugs are fixed (hash, state leaks and
  `__reduce__`, float16 casts, out-of-range integer casts); 472 tests on
  Python 3.11–3.14, numpy 2.0.0–2.5.5. Next: the 0.4.0 release (jef).
- Technique: a legacy user-dtype cast can delegate to numpy's own builtin
  cast by wrapping the buffers as arrays and calling `PyArray_CopyInto`.
  numpy 2 has no `PyArray_GetCastFunc` and an empty builtin legacy cast
  table. Restore the FP exception flags afterwards, or the warning is
  doubled.
- Technique: UBSan's `-fsanitize=float-cast-overflow` (with
  `LD_PRELOAD=$(gcc -print-file-name=libubsan.so)` for a Python extension)
  exposes float → integer UB that x86-64 hides.
- Fact: numpy's float64 → uint32 cast gives different out-of-range values
  for strided and contiguous sources (numpy 2.5.5).

# changelog

## 2026-12-26 (0.5.0)

An unsupervised run (`agent/2026-12-26-core-math`), then pair; Claude Code.

- Vendored CORE-MATH for all 23 math functions with a Python binding, so
  that every one of them is guaranteed
  (`notes/unsupervised-2026-12-26-core-math.md`). It passes on Linux,
  Windows and macOS, x86-64 and ARM, with the same bits everywhere
  (`notes/core-math.md`).
- Released numpy-flint 0.5.0 (entry below) and checked it from PyPI: wheels
  on 3.11 to 3.14, the sdist on 3.12, 863 tests passing on each
  (`notes/release-0.5.0.md`).
- Next is monthly maintenance, starting with Python 3.15.

## 0.5.0 (2026-12-26)

**Every math function is now guaranteed to contain the exact result**, not
only `+ - * /`, `sqrt` and `abs`.

- The math functions and `**` come from CORE-MATH, a correctly rounded math
  library that is part of the package, instead of the system's. The bounds
  are 1 ULP from the rounded result; most functions had 2. Results are the
  same on every platform.
- This fixes intervals that left out the exact value, such as those of
  `cbrt`, `log10` and `tanh` on Linux, `**` on Windows, and `sin` of huge
  arguments.
- Speed, on CPUs with FMA instructions: about half of the functions are
  faster, the slowest take 1.4 times as long. On older CPUs most take up to
  3 times as long; on Windows, `tan`, `log10`, `cos`, `log` and `**` take 4
  to 5.3 times.
- **No wheels for 32-bit Windows any more.** A 32-bit build from source
  works, with the system's math library, and is approximate as before.
- Building from source on Windows needs Clang.
- C programs that include `flint.h` don't change: they use the C library.

## 2026-12-26 (0.4.2)

An unsupervised run (`agent/2026-12-26-elementary-logic`), then pair; Claude
Code.

- Fixed the logic bugs in `sin`, `cos`, `tan`, `**` and `arctan2`. The one
  in `sin` had been there since 2023: the tests covered every line, but the
  missing case had no line to cover
  (`notes/unsupervised-2026-12-26-elementary-logic.md`).
- Released numpy-flint 0.4.2 (entry below) and checked it from PyPI: wheels
  on 3.11 and 3.14, the sdist on 3.12, 792 tests passing on each
  (`notes/release-0.4.2.md`).
- Tried CORE-MATH, a correctly rounded math library, for `**`, `sin`, `cos`
  and `cbrt` (branch `agent/core-math-trial`, not merged). It works on Linux
  and Windows, gives the same bits on both, and takes at most about twice
  the time on CPUs with FMA instructions.
- Decided by jef: the next release is 0.5.0, a minor bump, with CORE-MATH
  for all the math functions, so that they can be guaranteed.

## 0.4.2 (2026-12-26)

Bug fixes. **C projects that include `flint.h` must be rebuilt against
0.4.2** to get the fixes to `sin`, `cos`, `tan`, `power` and `atan2`, which
are in that header.

- `sin` finds a minimum that follows a maximum: `sin` of the interval from
  0 to 5 left out -1. This went wrong for many intervals wider than pi.
- `sin` and `cos` find every extremum for large arguments. Below about
  -1.35e10 they missed some.
- `sin`, `cos` and `tan` of an interval with an infinite bound give the
  whole range, and of a single infinity NaN.
- `tan` finds the pole in an interval barely wider than pi.
- `**` finds the minimum or the pole at zero: [-1, 1] squared was [1, 1].
- A negative base with an interval of exponents is always NaN. It wasn't if
  both ends were integers.
- `arctan2` is right when y ends at zero. The bounds could be the wrong way
  round.
- `flint(-2)**2` is 4, not NaN: `**` takes integers as exact, on either
  side. `flint(-2)**2.0`, and integers with arrays, are still NaN.
- Results of `**` with a plain integer can be narrower than before.
- Building from source needs setuptools 77.0.3 or newer, which pip installs
  by itself. The old license setting would stop working with newer versions
  of setuptools, after 2027-02-18.

**Known limits**

- Only `+`, `-`, `*`, `/`, `sqrt` and `abs` are guaranteed to contain the
  exact result. The other functions no longer miss an extremum or a pole,
  but rely on the system's math library, whose error can exceed what flint
  allows for.

## 2026-12-26

Brief: brief-2026-12-26-release-0.4.1.md (TDD session, then pair; Claude
Code, `agent/2026-12-26-release-0.4.1` and
`agent/2026-12-26-release-0.4.1-check`)

- Released numpy-flint 0.4.1 (entry below) and checked it from PyPI:
  wheels on 3.11 and 3.14, the sdist on 3.12, 663 tests passing on each
  (`notes/release-0.4.1.md`).
- Deleted `rust/`: the crate lives in `jefwagner/jef-flint`. The container
  no longer has the Rust nightly.
- Beyond the brief, by jef's decision: scalar `*=` and `/=` round outward,
  huge ints raise `OverflowError` everywhere but in `==` and `!=`, and
  strings aren't parsed as numbers.
- Checked the elementary functions without changing them
  (`notes/elementary-functions.md`): logic bugs in `sin`, `cos`, `tan`,
  `**` and `arctan2`, and C library errors larger than flint allows for.
  jef-flint has the same open question.
- Also left in `backlog.md`: `*` and `/` with infinite bounds, in-place
  operators changing aliased flints, and complex numpy scalars.

## 0.4.1 (2026-12-26)

Bug fixes. **C projects that include `flint.h` must be rebuilt against
0.4.1** to get the fixes to `/`, `*=` and `/=`, which are in that header.

**Results that left out the exact value**

- Dividing by a flint that contains zero now gives the bounds
  `[-inf, inf]`. `1.0/(flint(1.0)-1.0)` gave about ±3e15.
- `*=` and `/=` on a single flint now round outward, as `*` and `/` do.
  After `x = flint(1); x /= flint(3)`, `x` didn't contain 1/3. Arrays were
  not affected.

**Numbers and other operands**

- `flint(n)` works for ints beyond 64 bits, and raises `OverflowError` for
  an int too big for a float, such as `10**400`. Both raised `SystemError`.
- Arithmetic, ordering and array assignment with such an int raise
  `OverflowError` (they raised `TypeError`); `==` is `False` and `!=` is
  `True`.
- Comparing a flint with something that isn't a number works as for floats:
  `==` is `False`, `!=` is `True`, and `<` raises `TypeError`. `flint(1) ==
  "1"` was `True`, and `flint(1) == None` could raise.
- Strings are no longer parsed as numbers in arithmetic, array assignment
  or `f.interval = ...`: `flint(1) + "1"` raises `TypeError`.
- `flint + array`, and the other operators with an array on the right, no
  longer raise `TypeError` now and then.
- An exception raised by an operand's own `__float__` is passed on, instead
  of becoming a `TypeError`.
- Setting `f.interval` to a bad value raises `ValueError` or
  `OverflowError`, and leaves the flint as it was. It could crash Python.
- `f.hypot(x)` and `f.arctan2(x)` raise `TypeError` or `OverflowError` for
  a bad argument, not `SystemError`.
- Operators and comparisons between a flint and a Python number no longer
  leak memory.

**Known limits**

- Only `+`, `-`, `*`, `/`, `sqrt` and `abs` are guaranteed to contain the
  exact result, and `*` and `/` only for operands with finite bounds. The
  documentation promised it for every function.
- The other functions are approximate for now. Their error can exceed what
  flint allows for on some platforms, and `sin`, `cos`, `tan`, `**` and
  `arctan2` can miss an extremum or a pole inside the interval: `sin` of
  the interval from 0 to 5 leaves out -1. None of this is new in 0.4.1.

## 2026-12-20

Brief: brief-2026-12-20-release-0.4.0.md (pair session, Claude Code,
`agent/2026-12-20-release-0.4.0` and `agent/2026-12-20-release-0.4.0-check`)

- Released numpy-flint 0.4.0 (entry below): the changelog entry went in by
  PR #22, jef dry-ran the wheels, merged `dev` → `main` (#23), tagged
  `v0.4.0` and PyPI published it by trusted publishing.
- Checked what PyPI serves (24 wheels for cp311–cp314 and the sdist) and
  installed it in fresh venvs: wheels on 3.11 and 3.14, the sdist on 3.12,
  472 tests passing on each against the tag's tests. Details in
  `notes/release-0.4.0.md`.
- Found for the first maintenance pass (`backlog.md`): cibuildwheel's
  `pp*` skip selector warns, the workflows' actions run on deprecated
  Node 20, and `docs/c_ext.rst` still shows numpy 1-era build
  requirements. `notes/release.md` step 11 now says where the tests come
  from and checks the oldest and newest Python.
- The container gained the `gh` extra (a wrapper that supplies the repo
  PAT per call), and the agents now open their own PRs.

## 0.4.0 (2026-12-20)

First release of numpy-flint since 0.3.4, ported to numpy 2.

**Breaking**

- numpy 1.x is no longer supported: numpy ≥ 2.0 is required to build and
  to run.
- Python ≥ 3.11 is required; 3.11, 3.12, 3.13 and 3.14 are supported, with
  wheels for each.

**Visible changes**

- The type is now `flint.flint` (`repr(type(flint(1.5)))` is
  `<class 'flint.flint'>`), and that is the name pickles record.
- `hash()` of a flint is Python's float hash of its tracked value (NaN
  hashes by identity). It is not consistent with `==`, which means the
  intervals overlap; this is documented.

**Fixes**

- Casting flint arrays (`astype`, assignment into other dtypes) no longer
  segfaults.
- `byteswap()` on flint arrays no longer segfaults.
- Flints and flint arrays pickle, with protocols 2–5, bit-identically.
- `__getstate__` and `__reduce__` no longer leak memory.
- Casts between flint and float16 now exist.
- Out-of-range flint → integer casts give the same values and warnings as
  numpy's float64 casts.

**Distribution**

- Wheels for CPython 3.11–3.14 on Linux x86_64 and aarch64, macOS x86_64
  and arm64, and Windows AMD64 and x86, plus an sdist.

## 2026-12-15

Goal: goal-2026-12-15-bug-fixes.md (unsupervised run, Claude Code,
`agent/2026-12-15-bug-fixes`; copy in `notes/goal-2026-12-15-bug-fixes.md`)

- Fixed the four bugs the backlog held for 0.4.0, each test-first:
  `__hash__` hashed a pointer and is now Python's float hash of the
  tracked value (NaN by identity; not consistent with overlap equality, as
  decided, and documented); `__getstate__`/`__reduce__` no longer leak, and
  `__reduce__` returns the same working recipe as `__reduce_ex__`; flint ↔
  float16 casts exist; out-of-range flint → integer casts are numpy's own
  float64 casts instead of C undefined behaviour.
- float16 and the integer casts delegate to numpy's float64 cast through
  an array, since numpy's half rounding is in npymath (not linked) and
  `PyArray_GetCastFunc` is gone in numpy 2. The integer UB was invisible on
  x86-64/gcc; a UBSan build showed it before the fix and not after.
- 472 tests (222 before) pass on Python 3.11–3.14 with the newest numpy 2
  and on numpy 2.0.0, 0 warnings. Details in `notes/bug-fixes.md`. Version
  unchanged (0.4.0 is jef's to release).

## 2026-12-15

Finishes brief-2026-12-14-release-prep.md (pair session,
`agent/2026-12-15-workflows-applied`)

- jef applied the workflow drafts on the host (PR #17), created the `pypi`
  environment and registered numpy-flint's trusted publisher on PyPI, so
  `notes/release.md`'s one-time steps are done. A `v*` tag now builds the
  wheels and sdist and uploads them to PyPI.
- Deleted `notes/workflows/` (identical to `.github/workflows/` once
  applied), dropped the two workflow items from `backlog.md`, and brought
  `AGENTS.md` and `notes/release.md` up to date.

## 2026-12-15

Brief: brief-2026-12-14-release-prep.md (pair session,
`agent/2026-12-14-release-prep`)

- Recorded the split decided in control on 2026-12-14: this repo is
  numpy-flint, a numpy dtype that gets monthly maintenance only, and the Rust
  crate in `rust/` moves to a new package, jef-flint (planned in control).
  `AGENTS.md` and `backlog.md` say so.
- `requires-python` raised from `>=3.7` to `>=3.11`, with classifiers for
  3.11–3.14 and cibuildwheel's `build` limited to cp311–cp314. 222 tests pass
  on 3.11 (numpy 2.4.6) and 3.12 (numpy 2.5.5).
- Drafts of `docs.yml` and `build_wheels.yml` in `notes/workflows/`, for jef
  to copy over `.github/workflows/` on the host. The wheel build uses
  cibuildwheel 3.4.1 (the brief's 3.x; 4.4 exists), current runners,
  `upload-artifact@v4`, an sdist job, and PyPI trusted publishing on a `v*`
  tag. Checked in the container: both parse, and
  `--print-build-identifiers` lists 24 wheels, all cp311–cp314.
- New checklists: `notes/release.md` (0.4.x releases; each step marked
  jef's or an agent's) and `notes/maintenance.md` (monthly).
- Found on the way: Python 3.15 is out, and numpy 2.5.5 has no cp311 wheels.
  Both are in `notes/maintenance.md` for the first maintenance pass.

## 2026-12-14

Goal: goal-2026-12-14-casts-byteswap-pickle.md (unsupervised run,
`agent/2026-12-14-casts-byteswap-pickle`)

- Added tests for casting flint arrays to numpy's builtin numeric types
  (`astype`, assignment into float arrays), which the numpy 2 port had found
  crashing with no test to catch it. All pass. There is no float16 cast; a
  test pins the `TypeError`, and adding one is on the backlog.
- Fixed `byteswap()` on flint arrays, which segfaulted: the swap function
  mishandled numpy's "swap in place" call and read from address 8.
- Made flints and flint arrays picklable (protocols 2–5, bit-identical,
  including ±0, ±inf and NaN). The type is now named `flint.flint` instead
  of `flint`, and gained a `__reduce_ex__`.
- Deleted the unused 2023-pinned `requirements.txt`.
- Suite: 56 → 222 tests, all passing with no compiler or pytest warnings on
  Python 3.11–3.14 (newest numpy 2) and numpy 2.0.0.
  Two older bugs found on the way (equal flints hash differently; small
  reference leaks in `__getstate__`/`__reduce__`) are on the backlog.
  Details in notes/casts-byteswap-pickle.md.
- Version 0.3.4 → 0.4.0 (jef's decision, after the run) for the numpy 2
  port, which drops numpy 1.x, and this run's fixes.

## 2026-12-12

Goal: goal-2026-12-12-numpy2-port.md (unsupervised run, `agent/numpy2-port`)

- Ported the C extension to the numpy 2 C API and **dropped numpy 1.x**.
  It still uses the legacy user-dtype API. It builds with no compiler
  warnings and passes all 56 tests, with no pytest warnings, on Python
  3.11–3.14 (newest numpy 2 for each) and on numpy 2.0.0, the new floor.
  numpy 1.x had no wheels for 3.13+, so this also unblocks those Pythons.
- Found and fixed a crash the tests didn't cover: numpy 2 leaves its builtin
  dtypes' legacy cast tables empty, so every cast from a flint array
  (`astype`, assigning into a float array) segfaulted. The casts are now
  written directly, which also ends an old buffer overrun in them.
- `pyproject.toml` requires `numpy>=2.0` to build and run (no more
  `oldest-supported-numpy`). The tests use `np.all` instead of the removed
  `np.alltrue`. Version not bumped.
- Left for jef on the host: drop `numpy<2` from `docs.yml`, and the stale
  `build_wheels.yml`. Two older bugs are recorded but not fixed: `byteswap`
  segfaults, and flints don't pickle. Details in notes/numpy2-port.md.

## 2026-12-12

Brief: brief-2026-12-12-migrate-agentkit.md

- Moved the container to agent-kit: `.devcontainer/` is now rendered from
  `agentkit.toml` (project profile, pi and Claude, unsupervised, rust extra)
  on the shared `agent-base` image, with flint's toolchains (the pinned
  nightly, uv Pythons 3.11–3.14) in `Dockerfile.local`. It was the last
  hand-written container in the estate; `agentkit audit` can now check it.
- The kit's instructions and skills now come from the installed kit, not
  agent-kit's working tree, and the outbox mount names flint. git-askpass.sh
  moved into the rendered `.devcontainer/`. The container starts with
  `agentkit up` and is entered with `agentkit shell`.
- Checked from inside the new container: containment holds, push works over
  HTTPS, Rust (232 tests, 6 clippy warnings) and the C extension (56 tests on
  3.11/3.12 with numpy 1.26) are unchanged. Details and the render review in
  notes/agentkit-migration.md.

## 2026-12-06

Brief: brief-2026-11-28-top-level-agents-md.md

- Added a devcontainer (pi + Claude Code) on the blog/termcanvas pattern:
  no SSH, one repo-scoped PAT over HTTPS, read-only wiki/instructions/skills,
  outbox for notify-jef. Checked from inside: containment holds.
- Pinned the Rust toolchain to nightly-2026-06-26; flint-simd's 232 tests
  pass on it in the container.
- Found the C extension's limits: builds and passes on Python 3.11/3.12 with
  numpy 1.26 only; numpy 2 fails to compile (35 errors) and Python 3.13+ has
  no numpy 1.x wheels. Details in notes/container-check.md.
- Added a top-level AGENTS.md with a Project summary, and folded the crate
  AGENTS.md into it. Agreed branches: main = release, dev = working, both
  protected; agent/* and jef/* feature branches off dev, merged by PR. All
  three modes are allowed inside the container.

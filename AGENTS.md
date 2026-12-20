# AGENTS.md — flint

## Project summary

**flint** is a rounded floating-point interval type for Python and NumPy,
published on PyPI as `numpy-flint`. A flint holds a lower and upper bound
that are guaranteed to contain the exact result of a computation; every
operation rounds the bounds outward by one ULP. It began as part of jefscad,
which decided against it as it developed, so flint now stands alone.

It exists to make floating-point equality meaningful: `flint(0.2)*3 ==
flint(0.6)` is true because equality means the intervals overlap ("could be
equal"), and ordering means they don't.

flint is a C extension (`src/flint/`) that registers a NumPy dtype through
numpy 2's C API (the legacy user-dtype API, not NEP 42). Since 2026-12-14
the project is split in two. This repo is **numpy-flint**, which stays a
numpy dtype and is no longer heading for replacement. The nightly-Rust crate
`rust/flint-simd`, which stores arrays as separate lower- and upper-bound
arrays so the arithmetic vectorises with `std::simd`, becomes **jef-flint**:
a new package in its own repo (`jefwagner/jef-flint`; `jef-flint` on PyPI
and crates.io, imported as `jef_flint`). Its own array type is not a drop-in
replacement for a numpy dtype, and an API change that large justifies a new
project rather than numpy-flint 2.0.

**Status:** low priority, no deadlines. numpy-flint runs on numpy 2 only
(≥ 2.0) and Python 3.11–3.14 (`notes/numpy2-port.md`,
`notes/casts-byteswap-pickle.md`). **0.4.0 was released on 2026-12-20**
(PyPI: 24 wheels for cp311–cp314 and an sdist; `notes/release-0.4.0.md`),
with the backlog's four pre-release bugs fixed (`notes/bug-fixes.md`, 472
tests). Next: monthly maintenance only (`notes/maintenance.md`); the first
pass takes Python 3.15, then the cibuildwheel `pp*` selector, the workflows'
Node 20 actions and `docs/c_ext.rst` (`backlog.md`).

## System layout

- `src/flint/` — the Python package `flint`: `numpy_flint.c` (the extension
  module and NumPy dtype), `numpy_flint.h`, `flint.h` (the interval arithmetic
  in C, header-only), `__init__.py` (version, `get_include()`).
- `tests/` — pytest suite for the extension: `test_flint.py` (the original
  56), `test_casts.py` (flint → builtin casts), `test_byteswap.py`,
  `test_pickle.py`, `test_hash.py`, `test_state.py` (leaks, reduce
  recipes), `test_float16.py`, `test_int_casts.py` (out of range).
- `setup.py`, `pyproject.toml` — setuptools build of the extension;
  `pyproject.toml` also holds the cibuildwheel config. `MANIFEST.in`.
- `docs/` — Sphinx sources (furo theme, hawkmoth for the C API pages);
  `conf.py` imports `flint` from `../src`, so the extension must be built in
  place first.
- `rust/` — Cargo workspace (`members = ["flint-simd"]`).
  `rust/rust-toolchain.toml` pins `nightly-2026-06-26`.
  - `rust/flint-simd/` — the Rust crate (package name `flint`); see Rust
    crate conventions below. `notes.md` holds its design notes and TODO list.
  `rust/` is to move to jef-flint, with its history; how, and whether flint
  keeps a copy, is planned in control. Until then, leave it in place.
- `legacy/flint-rs/` — superseded PyO3 prototype. Not in the workspace;
  **do not modify it, and don't add it to the workspace.**
- `.github/workflows/` — `docs.yml` (build docs, deploy to GitHub Pages on
  push to `main`) and `build_wheels.yml` (cibuildwheel 3.4.1: wheels for
  cp311–cp314 and an sdist on manual dispatch; on a `v*` tag, also uploads
  to PyPI by trusted publishing; see `notes/release.md`). **Changed by jef
  on the host only** (see Credentials).
- `agentkit.toml` — the container's specification; agent-kit renders
  `.devcontainer/` from it (see Containment).
- `.devcontainer/` — the agent container, with pi and Claude Code. Generated
  by `agentkit render`: **never edit it by hand**, except `Dockerfile.local`.
  Rendered: `Dockerfile` (`FROM agent-base:<tag>`), `devcontainer.json`,
  `git-askpass.sh`, which supplies the repo PAT inside it, and
  `gh-wrapper.sh`, baked in as `/usr/local/bin/gh` (the `gh` extra). `Dockerfile.local`
  is flint's own, appended verbatim to the rendered `Dockerfile`: it bakes in
  the pinned nightly and uv Pythons 3.11–3.14.
- `.pi-sessions/` — pi's sessions (gitignored).
- `notes/` — working notes; `notes/numpy2-port.md` holds the numpy 2 port
  and its Python/numpy matrix (2026-12-12);
  `notes/container-check.md` the first container check and the old numpy 1
  matrix (2026-12-06); `notes/agentkit-migration.md` the agent-kit render
  review and the latest container check; `notes/casts-byteswap-pickle.md`
  the cast tests, the byteswap and pickle fixes, and the latest
  Python/numpy matrix (2026-12-14);
  `notes/bug-fixes.md` the four pre-0.4.0 bug fixes and the latest matrix
  (2026-12-15);
  `notes/release.md` the release checklist (0.4.x and later);
  `notes/release-0.4.0.md` the 0.4.0 release and its check from PyPI;
  `notes/maintenance.md` the monthly maintenance checklist.
- `test.ipynb` — jef's scratch notebook.
- `CLAUDE.md` — imports this file for Claude Code.
- `todo.md`, `backlog.md`, `changelog.md` — planning and history.

## Build and test

Free to run without asking (read-only checks). All checked in the container
on 2026-12-06 (`notes/container-check.md`) and again in the rendered
container on 2026-12-12 (`notes/agentkit-migration.md`), unless marked
otherwise.

### C extension (Python)

**Python 3.11–3.14 with numpy 2 (≥ 2.0) only.** numpy 1.x is not
supported: the extension targets the numpy 2.0 C API (`NPY_TARGET_VERSION`),
and `pyproject.toml` requires `numpy>=2.0` to build and run.
`pyproject.toml` has `requires-python = ">=3.11"` (raised from `>=3.7` on
2026-12-15), classifiers for 3.11–3.14, and cibuildwheel's `build` limited
to cp311–cp314. Checked on 2026-12-12 with the newest numpy 2 per Python (2.4.6 for 3.11, 2.5.5 for
3.12–3.14) and with the floor, 2.0.0 (`notes/numpy2-port.md`); again on
2026-12-14, same versions, 222 tests (`notes/casts-byteswap-pickle.md`), and
on 2026-12-15, 472 tests (`notes/bug-fixes.md`). The image
has uv Pythons 3.11–3.14 (from `Dockerfile.local`). The base image also has a
system Python 3.12 (`/usr/bin/python3`): don't build against it; use
`uv venv -p`.
`/workspace/.venv/bin` is first on `PATH`, so once `.venv` exists its
`python` is the default even without activating it.

```sh
uv venv -p 3.12 .venv && . .venv/bin/activate          # .venv is gitignored; any of 3.11-3.14
uv pip install --only-binary numpy "numpy>=2" setuptools pytest
python setup.py build_ext --inplace                      # .so lands in src/flint/, gitignored
PYTHONPATH=src python -m pytest tests -q                 # 472 passed, 0 warnings
```

Built `.so` files carry the Python tag (`cpython-312`), so builds for two
Pythons don't overwrite each other; `build/` is gitignored.

### Rust (`rust/`)

Everything under `rust/` uses the pinned nightly through
`rust-toolchain.toml`; no `+nightly` is needed. The crate uses
`#![feature(portable_simd)]` and `#![feature(macro_metavar_expr)]` and **will
not compile on stable**. A toolchain bump changes `rust-toolchain.toml` and
`ARG RUST_NIGHTLY` in `.devcontainer/Dockerfile.local` together; jef then
re-renders and rebuilds on the host.

```sh
cargo test                 # 232 passed
cargo test cmp::           # a subset, by test-path substring
cargo clippy               # baseline: 6 warnings
cargo fmt --check          # baseline: not fmt-clean
cargo build / cargo check / cargo doc
```

Don't mix bulk reformatting or lint cleanups into unrelated changes.

### Docs

As `docs.yml` runs them (not checked in the container): build the extension
in place as above, then

```sh
uv pip install sphinx furo sphinx-prompt hawkmoth libclang
sphinx-build -b html docs <tmpdir>                       # never into the repo
```

Pages deploy only from CI, on push to `main`.

## Rust crate conventions (`rust/flint-simd`)

**Types.** `Flint<T>` is a lower/upper bound pair (`lb`, `ub`) for `f32`/`f64`.
Arrays use a struct-of-arrays layout (separate `lb` and `ub` arrays) so the
arithmetic vectorises:

| Type | Kind |
|------|------|
| `Flint<T>` | Owned scalar (`Copy`) |
| `FlintRef<'a, T>` / `FlintMut<'a, T>` | Borrowed scalar (shared / mutable) |
| `FlintArray<T, N>` | Owned fixed-size array; `N` encodes shape (e.g. 16 for 4×4) |
| `FlintVec<T>` | Owned heap-allocated array |
| `FlintView<'a, T>` / `FlintViewMut<'a, T>` | Borrowed slice of an array or vec |

`FlintSoA` / `FlintSoAMut` are the shared traits over the array-like types. No
type carries shape or stride metadata; multi-dimensional meaning comes from
`N` and the methods built on it. Rationale and TODO list: `notes.md`.

**Layout.** `src/lib.rs` (feature flags, type definitions, SoA traits),
`next_up_down.rs` (`NextUpDown`: scalar, SIMD, array, Vec), `fmt.rs`
(Display/Debug: shortest number inside the interval), `conv.rs` (From/Into,
creation macros), `cmp.rs` (PartialEq/PartialOrd), `arith.rs` (operators,
scalar/array broadcasting), `linalg.rs` (4×4 linear algebra, `IDENTITY_4X4`),
`math.rs` (elementary functions). Deps: `num-traits`, `ryu`; edition 2024.

**Style.**
- `rustfmt` defaults (no `rustfmt.toml`), 4-space indentation, trailing commas
  in multi-line literals, arguments and match arms; `where` clauses on their
  own line when bounds are complex.
- `///` doc comments on all public items; `//` for inline notes, no `/* */`;
  separate sections of large `impl` blocks with `// ----` lines.
- Imports: `std`/core, then external crates, then `crate::`.
  `use std::simd::prelude::*;` plus other SIMD items one by one (e.g.
  `use std::simd::Select;`). Test modules use `use super::*;`. External
  crates imported directly, without aliases. `#[allow(unused_imports)]` only
  for items needed solely by a macro expansion.
- Naming: `PascalCase` types and traits, `snake_case` functions and macros
  (`flint32!`), `SCREAMING_SNAKE_CASE` constants, single-letter type
  parameters (`T` float type, `N` lane/element count), private `snake_case`
  fields. `lb`/`ub` are canonical: don't spell out lower/upper bound.

**Errors.** A pure numeric library: the public API never fails and panics
only on programmer error.
- `.expect("descriptive message")` in internal helpers where failure means a
  bug; never bare `unwrap()` in library code.
- `unsafe { std::str::from_utf8_unchecked(...) }` only for buffers known to be
  ASCII, with a comment saying why.
- `partial_cmp` returns `None` whenever either operand has a `NaN` bound;
  never silently drop NaN information.
- No `Result` types yet. For future fallible operations: `Option<T>` when a
  value can't be represented, `Result<T, E>` for parsing or I/O.

**Tests.** Inline `#[cfg(test)] mod test { ... }` at the bottom of each file
(`lib.rs` and `fmt.rs` use `mod tests`; prefer `mod test` in new files). Plain
`assert_eq!` / `assert!` / `assert_ne!`, no test framework. One behaviour per
test, named `test_<what_is_being_tested>`.

**Patterns.**
- Generic floats: `T: num_traits::Float + Copy + ...`, only the bounds the
  body uses.
- SIMD: `std::simd` with lane counts as `const` generics; local aliases such as
  `SIMDf32xN = Simd<f32, N>` for readability.
- Prefer `macro_rules!` over proc macros for repetitive `impl`s, with
  `${count(...)}` / `${index()}` instead of manual indexing.
- Keep the checkbox list in `notes.md` current (`[x]` done, `[_]` pending).

**Avoid.**
- `unwrap()`, `std::process::exit`, or panics reachable from the public API.
- New dependencies without checking `no_std` support (`no_std` may become a
  goal; see `notes.md`).

## Modes of work

The modes and their rules come from the global instructions
(`~/.pi/agent/AGENTS.md`, and `~/.claude/CLAUDE.md` for Claude Code) and the
skills: `pair`, `tdd-plan` then `tdd-implement`, `unsupervised-goal` then
`unsupervised-run` (`/skill:<name>` in pi, `/<name>` in Claude Code). The
default is **pair**. All three modes are allowed in this repo, for both pi
and Claude Code, **inside the devcontainer only**; switching is jef's call.

What this repo adds:

- **Read-only checks** pair mode may run freely: the commands under Build and
  test, with builds and venvs kept to gitignored paths or a tmpdir.
- **Unsupervised base branch:** `dev`. A run never pushes to `dev` or `main`:
  it pushes its `agent/<slug>` branch and jef opens and merges the PR. The
  end-of-run checks are `cargo test` in `rust/` and the pytest recipe above on
  Python 3.12 with numpy 2.
- **Spend.** pi uses the lab-bot's spend-capped OpenRouter key; check it with
  `spend.py` as the unsupervised skills say. Claude Code runs on jef's plan,
  which is usage-capped rather than metered, so it has no `spend.py` meter.

## Planning and progress files

`todo.md` (current session, 1–4 commit-sized items), `backlog.md` (persistent
ideas, triaged in planning), `changelog.md` (dated history, written by
`close-chunk`). Lasting knowledge goes in `notes/`.

## Containment

**Work inside the devcontainer.** The container is generated from
`agentkit.toml` by agent-kit and is never hand-edited. jef starts it on the
host with `agentkit up ~/projects/flint` and enters it with `agentkit shell
~/projects/flint -- claude` (or `-- pi`); the first Claude session asks jef
to sign in once. The rendered `initializeCommand` refuses a plain
`devcontainer up`. The properties below are enforced
by the container, not promised by this file: a session on the host has the
personal SSH key and defeats all of it. If a session is running outside the
container, say so before doing anything else.

### What the container enforces

- **No personal SSH key**, and no `ssh`, `scp`, `sftp`, `ssh-agent` or
  `rsync` binary. Git has no SSH transport.
- **One GitHub credential**: the repo-scoped PAT, mounted read-only. No other
  repo's PAT, no lab-bot GitHub credential.
- **One API key**: the lab-bot's spend-capped OpenRouter key at
  `~/.pi/agent/auth.json`, for pi.
- **One Claude login**: jef's usage-capped Claude plan, signed in once and
  kept in the `flint-claude-config` Docker volume at `~/.claude`. This is a
  personal credential, an accepted exception (agent-kit spec); the host's
  `~/.claude` is not mounted. `docker volume rm flint-claude-config` revokes
  it from the container.
- **No `~/.aws`, `~/.azure`, `~/.config/lab-bot`, or host tool directory.**
- **`~/wiki/` is read-only.** The instructions, skills and
  `~/tools/spend.py` are read-only too; the instructions and skills are
  mounted from the installed kit (`~/.local/share/agent-kit` on the host),
  not agent-kit's working tree.
- **No mail credentials.** The one writable path outside the workspace is
  `~/outbox`, where `notify-jef` drops a message for agentd on the host to
  check and send. The container can't choose the recipient.
- `--cap-drop=ALL`, `--security-opt=no-new-privileges:true`, no published
  ports, no docker socket.

Consequence: **the worst realistic outcome of a bad unattended run is commits
and `agent/*` branches in this repo, plus one notification to jef.** It can't
publish anything: docs deploy only from `main`, and `main` and `dev` take
changes only through PRs jef merges.

### Credentials

Agent sessions push as `jefwagner` with a fine-grained PAT scoped to
`jefwagner/flint` only (Contents and Pull requests read/write; see the
`pat-setup` skill). It
lives at `~/.config/jef/flint-pat` (mode 600, outside the repo) and is mounted
at the same path. The rendered `.devcontainer/git-askpass.sh` reads it at
call time; `devcontainer.json`
sets `GIT_ASKPASS`, `GIT_TERMINAL_PROMPT=0` and `GIT_SSH_COMMAND=/bin/false`.
The remote is HTTPS.

`gh` is installed (the `gh` extra) behind a rendered wrapper,
`/usr/local/bin/gh`, which runs `/usr/bin/gh` with the same PAT as
`GH_TOKEN` for that call only. It refuses `gh auth` (it can print the
token) and `gh pr merge` (agents open PRs; jef merges). Hygiene, not a
boundary: the real `gh` is reachable by path, which the global rules
forbid.

The PAT has **no Workflows permission**, so a push that changes
`.github/workflows/` is refused. CI, docs-deploy and wheel-build changes are
made by jef on the host. If a git command prompts interactively, something is
misconfigured: stop and say so.

### Branches

- **`main` is the release branch.** Every push to it rebuilds and deploys the
  docs (jefwagner.github.io/flint). It takes changes only by PR from `dev`.
- **`dev` is the working branch.** It takes changes only by PR from feature
  branches.
- Both are protected: no force-pushes, PRs required, no bypassing.
- Feature branches start from `dev`: `agent/<meaningful-name>` for agent
  work, `jef/<meaningful-name>` for jef's. They merge to `dev` through a PR
  when finished. Never commit to `main` or `dev` directly, and never push or
  merge to them.
- Unattended work always runs in a worktree (the `unsupervised-run` skill).

### Residual risk

- **Damage within this repo.** `reset --hard`, `rm` and force-pushes to
  unprotected (feature) branches are still possible, hence worktrees and
  branches.
- **Spend.** `spend.py` reports and refuses; nothing else interrupts. Treat a
  non-zero `spend.py` exit as a stop signal.
- **Publishing.** A release PR from `dev` to `main` deploys the docs; jef's
  review of that PR is the only gate. Wheels are built only by manual
  dispatch, and PyPI upload is not automated.

## Git

- Remote: jef's own **public** repo, `https://github.com/jefwagner/flint`,
  over HTTPS.
- Commit identity comes from the repo-local git config. Style: short
  imperative summary line (≤72 chars), blank line, then a body saying what
  changed and why.
- Never commit unless asked in that same turn. No history rewriting: merges
  and new commits only, never force-push.

## Wiki

`~/wiki/` is **mounted read-only**. Read it freely, but **never write to it,
and don't write wiki proposals.** The wiki is a project catalog that the
orchestrator maintains. Things worth keeping go in `notes/` and
`changelog.md` (the `close-chunk` skill); unsupervised runs put them in the
summary's "For the catalog" section.

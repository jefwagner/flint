# AGENTS.md — flint

## Project summary

**flint** is a rounded floating-point interval type for Python and NumPy,
published on PyPI as `numpy-flint`. A flint holds a lower and upper bound
that are guaranteed to contain the exact result of the arithmetic and of
every math function, by rounding the bounds outward by one ULP. For the math
functions that takes a correctly rounded library, CORE-MATH, which is
vendored (`notes/core-math.md`). It began as part of
jefscad, which decided against it as it developed, so flint now stands
alone.

It exists to make floating-point equality meaningful: `flint(0.2)*3 ==
flint(0.6)` is true because equality means the intervals overlap ("could be
equal"), and ordering means they don't.

flint is a C extension (`src/flint/`) that registers a NumPy dtype through
numpy 2's C API (the legacy user-dtype API, not NEP 42), and it stays one.
The Rust crate that used to live in `rust/` is now **jef-flint**, a separate
package in its own repo (`jefwagner/jef-flint`), with its own array type
instead of a numpy dtype. All work on the crate happens there; its history
up to 2026-12-26 is in this repo's git log.

**Status:** low priority, no deadlines. numpy-flint runs on numpy 2 only
(≥ 2.0) and Python 3.11–3.14 (`notes/numpy2-port.md`,
`notes/casts-byteswap-pickle.md`). **0.4.2 was released on 2026-12-26**
(PyPI: 24 wheels for cp311–cp314 and an sdist; `notes/release-0.4.2.md`):
it fixes the logic bugs in `sin`, `cos`, `tan`, `**` and `arctan2`. **0.5.0
is ready to release** (`notes/release.md`, from step 7): it extends the
guarantee to every math function with CORE-MATH, and passes its tests on
Linux, Windows and macOS (`notes/core-math.md`). After that,
monthly maintenance (`notes/maintenance.md`): Python 3.15, then the
cibuildwheel `pp*` selector and the workflows' Node 20 actions.

## System layout

- `src/flint/` — the Python package `flint`: `numpy_flint.c` (the extension
  module and NumPy dtype), `numpy_flint.h`, `flint.h` (the interval arithmetic
  in C, header-only), `__init__.py` (version, `get_include()`).
- `tests/` — pytest suite for the extension: `test_flint.py` (the original
  56), `test_casts.py` (flint → builtin casts), `test_byteswap.py`,
  `test_pickle.py`, `test_hash.py`, `test_state.py` (leaks, reduce
  recipes), `test_float16.py`, `test_int_casts.py` (out of range),
  `test_arithmetic.py` (containment of `+ - * /`), `test_operands.py`
  (numbers, huge ints and non-numbers), `test_elementary.py` (`sqrt`,
  `abs`, and the extrema, poles and branches of `sin`, `cos`, `tan`, `**`
  and `arctan2`), `test_core_math.py` (exact results from mpmath in
  `core_math_cases.txt`, and checksums), `test_header.py` (`flint.h` in a C
  program).
- `vendor/core-math/` — the math functions, from CORE-MATH. **Don't edit the
  function folders by hand:** `tools/vendor.py` writes them (its README).
- `setup.py`, `pyproject.toml` — setuptools build of the extension;
  `pyproject.toml` also holds the cibuildwheel config. `MANIFEST.in`.
- `docs/` — Sphinx sources (furo theme, hawkmoth for the C API pages);
  `conf.py` imports `flint` from `../src`, so the extension must be built in
  place first.
- `legacy/flint-rs/` — superseded PyO3 prototype. **Do not modify it.**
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
  uv Pythons 3.11–3.14.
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
  `notes/release-0.4.1.md` and `notes/release-0.4.2.md` the same for 0.4.1
  and 0.4.2;
  `notes/elementary-functions.md` how the elementary functions find their
  bounds, the bugs they had, and the C math libraries' errors (2026-12-26);
  `notes/core-math.md` CORE-MATH in flint: how it works, speed, checks;
  `notes/unsupervised-2026-12-26-elementary-logic.md` the run that fixed
  those bugs, and `notes/goal-2026-12-26-elementary-logic.md` its goal;
  `notes/unsupervised-2026-12-26-core-math.md` and
  `notes/goal-2026-12-26-core-math.md` the same for the CORE-MATH run;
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
2026-12-14, same versions, 222 tests (`notes/casts-byteswap-pickle.md`), on
2026-12-15, 472 tests (`notes/bug-fixes.md`), and on 2026-12-26, 663 tests
(`notes/release-0.4.1.md`), then 792 (`notes/release-0.4.2.md`) and
863 (`notes/core-math.md`). The image
has uv Pythons 3.11–3.14 (from `Dockerfile.local`). The base image also has a
system Python 3.12 (`/usr/bin/python3`): don't build against it; use
`uv venv -p`.
`/workspace/.venv/bin` is first on `PATH`, so once `.venv` exists its
`python` is the default even without activating it.

```sh
uv venv -p 3.12 .venv && . .venv/bin/activate          # .venv is gitignored; any of 3.11-3.14
uv pip install --only-binary numpy "numpy>=2" setuptools pytest
python setup.py build_ext --inplace                      # .so lands in src/flint/, gitignored
PYTHONPATH=src python -m pytest tests -q                 # 863 passed, 0 warnings
```

Built `.so` files carry the Python tag (`cpython-312`), so builds for two
Pythons don't overwrite each other; `build/` is gitignored.

### Docs

As `docs.yml` runs them (not checked in the container): build the extension
in place as above, then

```sh
uv pip install sphinx furo sphinx-prompt hawkmoth libclang
sphinx-build -b html docs <tmpdir>                       # never into the repo
```

Pages deploy only from CI, on push to `main`.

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
  end-of-run check is the pytest recipe above on Python 3.12 with numpy 2.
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
  review of that PR is the only gate. Wheels are built by
  manual dispatch, and a `v*` tag, which jef pushes, also uploads them to
  PyPI.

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

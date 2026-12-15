# Goal: port flint's C extension to numpy 2 (numpy 2 only)

## Approval

Approved by jef, 2026-12-12, in a control session
(`dispatch/flint/goal-2026-12-12-numpy2-port.md`). Approval covers this
exact text.

**Base branch:** `dev` at or after `da6bc9e` (PR #13, the agent-kit
migration). Work on `agent/numpy2-port`. If `notes/container-check.md` or
`src/flint/numpy_flint.c` is missing, stop at once and report `blocked`.

**Agent: Claude Code (jef's plan). No spend tracking:** `spend.py` doesn't
measure it and doesn't apply. The bound is the scope: do what the Goal and
Definition of done ask, start nothing out of scope, and stop and report
rather than iterate without progress (three failed attempts at the same
problem means stop and report `blocked`). Omit `--spend` from `notify-jef`.

## Context

Read `AGENTS.md`, `notes/container-check.md` ("What fails against numpy
2.5.5") and `backlog.md` first, then `setup.py` and `pyproject.toml`.

The extension registers a NumPy user dtype through numpy's 1.x C API. It
builds and passes 56 tests on Python 3.11/3.12 with numpy 1.26 only. Against
numpy 2 it fails with 35 errors, all in `src/flint/numpy_flint.c`:
`PyArray_Descr` fields that numpy 2 hides (`f` → `PyDataType_GetArrFuncs`,
`elsize` → `PyDataType_ELSIZE`, and so on), and complex `.real` member
access (numpy 2 complex types are C99 complex: `npy_creal` and friends).
numpy 1.x has no wheels for Python 3.13+, so until this port the extension
is stuck at Python ≤ 3.12. The numpy 2 migration guide covers every change
here, including how user dtypes are registered (`PyArray_DescrProto`, then
the real descriptor fetched with `PyArray_DescrFromType`).

## Decisions made in control (jef, 2026-12-12; don't reopen)

1. **numpy 2 only.** numpy 1.x support is dropped: no `#if` paths for
   numpy 1, no `npy_2_compat.h` shims kept for 1.x's sake.
2. **Stay on the legacy user-dtype API** (`PyArray_RegisterDataType`,
   `PyArray_ArrFuncs`, ufunc loops registered as now). No rewrite to the
   NEP 42 / new DType API.
3. **Build dependencies:** `pyproject.toml`'s build requires
   `oldest-supported-numpy` → `numpy>=2.0`. If the package declares a
   runtime numpy dependency (in `pyproject.toml` or `setup.py`), it becomes
   `numpy>=2.0`. `requires-python` doesn't change; report its value.
4. **Supported Pythons: 3.11–3.14**, each with the newest numpy 2 release
   that has a wheel for it.
5. **Tests:** `np.alltrue` → `np.all`. Nothing else in the tests changes
   except what numpy 2's Python API forces, and each such change is
   listed in the summary.

## Goal

1. `src/flint/numpy_flint.c` (and `numpy_flint.h` if needed) compiles
   against numpy 2 and behaves as before. `flint.h` changes only if
   unavoidable, with the reason in the summary.
2. `tests/test_flint.py` updated per decision 5.
3. `pyproject.toml` (and `setup.py` if needed) per decision 3.
4. `AGENTS.md`: the C extension's build recipe and its Python/numpy note
   say numpy 2 and 3.11–3.14; the Status names the next step (the Rust
   crate, long term).
5. `notes/numpy2-port.md`: what changed and why, by error class, and the
   matrix below with exact Python, numpy and gcc versions.
6. `backlog.md`: the port item becomes only its host-only remainder
   (drop `numpy<2` from `.github/workflows/docs.yml`), the
   `oldest-supported-numpy` half of the second item is removed
   (the `requirements.txt` half stays), and the workflow item is
   unchanged.

## Definition of done

Each C-extension row is a fresh `uv venv -p <python>` in a scratch copy
under `/tmp`, with `uv pip install --only-binary numpy "numpy==<v>"
setuptools pytest`, then `python setup.py build_ext --inplace` and
`PYTHONPATH=src python -m pytest tests -q`.

| Check | Expect |
|---|---|
| Python 3.11, newest numpy 2 with a cp311 wheel | builds with 0 compiler warnings; 56 passed, 0 warnings |
| Python 3.12, newest numpy 2 | same |
| Python 3.13, newest numpy 2 | same |
| Python 3.14, newest numpy 2 | same |
| Python 3.12, numpy 2.0.x (oldest 2.0 patch release) | same: the floor in decision 3 is real |
| Python 3.12, numpy 2 built wheel: `uv pip wheel .` (or `python -m build`) in a scratch dir, installed into a fresh venv | `import flint; flint.flint(0.2)*3 == flint.flint(0.6)` is `True` |
| test count | still 56; no test removed, skipped or loosened |
| `cargo test` in `rust/` | 232 passed (nothing under `rust/` changes) |

Also required:
- The run summary lists the matrix with exact versions, every test change,
  and the **host-only edits for jef**: the `docs.yml` line that drops
  `numpy<2`, and what `build_wheels.yml` would need for numpy 2 (as a note;
  its runners are already stale per `backlog.md`).
- The summary says plainly that this **drops numpy 1.x** and that the
  version in `src/flint/__init__.py` was not bumped (releases are jef's).
- The end of the run follows `unsupervised-run`: a run summary with a
  "For the catalog" section, `close-chunk` (its changelog entry names this
  goal), and `notify-jef`.

## Constraints

- **Don't touch `.github/workflows/`** (the PAT can't push it; host-only).
- **Don't touch `rust/`, `legacy/`, `.devcontainer/`, `agentkit.toml`,
  `test.ipynb`.**
- **Don't build against the system Python** (`/usr/bin/python3`); use uv
  venvs. Build products stay in gitignored paths or `/tmp`.
- **Out of scope:** `requirements.txt`; docs content and the docs build;
  the NEP 42 DType API; new features or API changes in the extension;
  version bumps, tags, releases, PyPI.
- No bulk reformatting of the C sources: the diff should be the port.
- If something isn't working, say so in the summary rather than loosening
  a test. Changing an expectation in the table above counts as not done.

## Hand-off (jef, on the host)

```sh
cp ~/tools/control/dispatch/flint/goal-2026-12-12-numpy2-port.md ~/projects/flint/goal.md
agentkit up ~/projects/flint
tmux new-window -n flint -c ~/projects/flint "agentkit shell ~/projects/flint -- claude"
```

Then run `/unsupervised-run`.

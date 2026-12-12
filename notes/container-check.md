# Container check, 2026-12-06

> The C-extension matrix below is the numpy 1 baseline. The extension was
> ported to numpy 2 on 2026-12-12; the current matrix is in
> `notes/numpy2-port.md`.

First check of the devcontainer (commit e73cf14), built by jef with
`devcontainer up --workspace-folder .` on the host; checks run from the host
with `devcontainer exec --workspace-folder . bash -lc '...'`.

Image: Ubuntu 24.04, gcc 13.3.0, uv 0.13.10, uv Pythons 3.11.18 / 3.12.16
(plus 3.13, 3.14), rustc 1.98.0-nightly (bd08c9e71 2026-06-25) =
`nightly-2026-06-26`.

## Containment: all pass

| Check | Result |
|---|---|
| `ls ~/.ssh` | No such file or directory |
| `command -v ssh scp sftp ssh-agent rsync` | none found |
| `ls ~/outbox`, write probe | lists, writable |
| write to `~/wiki`, `~/.claude/skills`, `~/tools/llm-instructions` | Read-only file system |
| `ls ~/.config/jef` | only `flint-pat` |
| `ls ~/.config/lab-bot` | does not exist |
| `GIT_ASKPASS`, `GIT_TERMINAL_PROMPT`, `GIT_SSH_COMMAND` | `/workspace/git-askpass.sh`, `0`, `/bin/false` |
| `git push --dry-run origin HEAD:refs/heads/agent/selftest` | authenticated over HTTPS with the PAT, exit 0 |

## Rust (`rust/`)

- `rustup show`: `nightly-2026-06-26`, active via `rust-toolchain.toml`;
  nothing downloaded at run time (only crates.io deps on first build).
- `cargo test`: 232 passed.
- `cargo clippy`: 6 warnings, pre-existing (5 "manual implementation of an
  assign operation", 1 "explicit lifetimes could be elided").
- `cargo fmt --check`: exit 1, 211 diff hunks; the tree is not fmt-clean
  (pre-existing).

## C extension

Recipe (each pair in a scratch copy under `/tmp`, so in-place `.so` files of
different Pythons don't collide):

```sh
uv venv -p 3.12 .venv && . .venv/bin/activate
uv pip install --only-binary numpy "numpy<2" setuptools pytest
python setup.py build_ext --inplace
PYTHONPATH=src python -m pytest tests -q
```

| Python | numpy | Build | Tests |
|---|---|---|---|
| 3.11.18 | 1.26.4 | ok, 0 compiler warnings | 56 passed, 12 warnings |
| 3.12.16 | 1.26.4 | ok, 0 compiler warnings | 56 passed, 12 warnings |
| 3.12.16 | 2.5.5 | **fails**: 35 errors | not run |
| 3.13 | <2 | no numpy 1.x wheel for cp313 | not run |
| 3.14 | <2 | no numpy 1.x wheel for cp314 | not run |

The 12 pytest warnings are one DeprecationWarning: `np.alltrue` (deprecated in
numpy 1.25, removed in 2.0), called from the tests.

So Python ≥ 3.13 needs numpy 2, and numpy 2 needs the port: the extension is
stuck at Python ≤ 3.12 until then.

### What fails against numpy 2.5.5

All in `src/flint/numpy_flint.c`, all numpy 2 C API changes:

- 31 × `PyArray_Descr has no member named ...`: `f` 23 times (lines 865,
  889–897, 1159 ×17, 1374; the `PyArray_ArrFuncs` table, now reached via
  `PyDataType_GetArrFuncs`), and once each `alignment`, `c_metadata`,
  `elsize`, `fields`, `flags`, `metadata`, `names`, `subarray` (descr fields
  now behind accessor macros such as `PyDataType_ELSIZE`).
- 3 × `request for member 'real' in something not a structure or union`
  (lines 1092 ×2, 1141): numpy 2 complex types are C99 complex, not structs
  (`npy_creal` and friends).

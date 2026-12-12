# agent-kit migration (2026-12-12)

Brief: control, 2026-12-12, "migrate the container to agent-kit". flint's
hand-written `.devcontainer/` (2026-12-06) is now rendered by agentkit 0.1.0
(kit e6c0317) from `agentkit.toml`, `FROM agent-base:2026-12-05`, with
flint's toolchains in `.devcontainer/Dockerfile.local`.

## Render review (`git diff .devcontainer/`, with jef)

**Unchanged:** the same ten mounts (targets and read-only flags), the
`flint-claude-config` volume, `runArgs` (8g, 4 CPUs, cap-drop ALL,
no-new-privileges, no ports), `SHELL=/bin/bash`, `GIT_TERMINAL_PROMPT=0`,
`GIT_SSH_COMMAND=/bin/false`, `CLAUDE_CONFIG_DIR`, `DISABLE_AUTOUPDATER`.

**Expected (brief, decision 4):** instructions and worker skills mounted from
the installed kit (`~/.local/share/agent-kit`), not agent-kit's working tree;
the outbox mount and dirs name `flint`; `GIT_ASKPASS` is
`.devcontainer/git-askpass.sh` (rendered; the root one deleted);
`PI_CODING_AGENT_SESSION_DIR=/workspace/.pi-sessions`; the
`initializeCommand` guard; the generated header and `FROM agent-base`.

**Beyond decision 4, none a new mount, credential or runArg:**
- `remoteEnv` drops `UV_LINK_MODE`, `UV_COMPILE_BYTECODE`, `RUSTUP_HOME`,
  `CARGO_HOME` and `.cargo/bin` on `PATH`: the base image sets them as `ENV`.
  It also puts `/workspace/.venv/bin` first on `PATH`.
- The PAT placeholder is made with `touch` + `chmod 600` (was `umask 077;
  touch`), after `mkdir -p ~/.config/jef`. Same end state.
- `git-askpass.sh` drops the `FLINT_PAT` path override: the PAT path is fixed.
- The `rust` extra adds `vadimcn.vscode-lldb` and carries the `[rust]`
  format-on-save setting (VS Code only).
- `postStartCommand` also creates `~/.claude`.
- `UV_PYTHON_DOWNLOADS=automatic` is gone (uv's default).
- uv 0.13.10 → 0.13.13; stable Rust is now the default toolchain (was none);
  `rust/rust-toolchain.toml` still selects the nightly there.

## In-container checks

(step 6, in the new container)

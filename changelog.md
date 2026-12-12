# changelog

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

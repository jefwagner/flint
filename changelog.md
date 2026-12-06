# changelog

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

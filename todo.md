# todo: devcontainer and top-level AGENTS.md

Goal: give flint a contained devcontainer (pi + Claude Code) and a top-level
AGENTS.md, per notes/from-control/brief-2026-11-28-top-level-agents-md.md.
Branch: agent/devcontainer-agents-md off dev, merged to dev by PR.

- [x] Add `.devcontainer/` (Dockerfile, devcontainer.json) and `git-askpass.sh`
      modelled on blog, so agents can work in flint without host access; pin
      the nightly in `rust/rust-toolchain.toml` to a dated toolchain.
      Done when: pi + Claude Code (named volume `flint-claude-config`, manual
      first login), rustup with the pinned nightly + rustfmt/clippy, gcc and
      Python headers, uv; openssh/rsync purged; mounts as blog's, each in
      `//mounts-why`; flint-pat placeholder in initializeCommand;
      `cargo test` still passes on the pinned nightly (host).
- [x] Check the container from inside and record the results in
      `notes/container-check.md`, so AGENTS.md documents commands that actually work.
      Done when: jef has built it; the C extension builds and pytest passes on
      ≥1 Python/numpy pair (expected: 3.12 + numpy 1.26), and numpy 2.x
      failures are recorded exactly; `cargo test`/`clippy`/`fmt --check` run
      in `rust/`; no `~/.ssh`, `ssh` not found, `ls ~/outbox` works,
      `git push --dry-run` authenticates with the PAT.
- [ ] Write the top-level `AGENTS.md` (+ `CLAUDE.md` importing it) and fold in
      `rust/flint-simd/AGENTS.md`, deleting it, so flint has one current set
      of instructions and a Project summary for the catalog.
      Done when: all sections from brief outcome 3; branches as agreed
      (main = release, dev = working, both protected, feature branches
      agent/* or jef/* off dev, PR to dev); all three modes allowed;
      Workflows/CI is host-only; crate style rules preserved; commands as
      checked in item 2.

After item 3: `close-chunk` (changelog.md entry naming the brief, delete
notes/from-control/ in the same commit, clear todo.md).

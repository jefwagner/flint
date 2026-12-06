# syntax=docker/dockerfile:1
FROM mcr.microsoft.com/devcontainers/base:1-ubuntu-24.04

# The single most important line in this file is the openssh purge below.
#
# openssh-client is deliberately REMOVED. Without an ssh binary on PATH, git has
# no SSH transport at all: it cannot fall back to ~/.ssh/id_ed25519 even if the
# key were somehow present, and even if GIT_SSH_COMMAND were unset. This repo
# gets containment from having exactly one credential, the repo-scoped PAT
# mounted in by devcontainer.json, and no other transport by which to use any
# credential.
#
# This has to be an explicit purge, not an omission: the devcontainers/base
# image ships openssh-client, so leaving it out of the apt list below leaves
# /usr/bin/ssh in place. Do not "fix" a git problem by reinstalling it.

ENV DEBIAN_FRONTEND=noninteractive

# build-essential: the C compiler for the numpy extension (src/flint/) and the
# linker for cargo. No python3-dev: the Pythons uv installs below ship their
# own headers, and the extension builds against those.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    pkg-config \
    ca-certificates \
    curl \
    git \
    ripgrep \
    ddgr \
    && rm -rf /var/lib/apt/lists/*

RUN apt-get purge -y 'openssh-*' rsync && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/* \
    && rm -f /usr/bin/ssh /usr/bin/scp /usr/bin/sftp /usr/bin/ssh-agent /usr/bin/ssh-add /usr/bin/rsync

# uv, for the Python versions the C extension is built and tested against, and
# for spend.py. No system Python on purpose. Pinned, so a rebuild doesn't
# silently change the toolchain.
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/
ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_DOWNLOADS=automatic

# Node.js LTS: pi and Claude Code (same install as blog, agent-kit, agentd and
# control).
RUN curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g @earendil-works/pi-coding-agent @anthropic-ai/claude-code

# pi's config dir: auth.json is mounted in; pi writes sessions beside it.
RUN mkdir -p /home/vscode/.pi/agent && chown -R vscode:vscode /home/vscode/.pi

# Claude Code's config dir: target of a named Docker volume (NOT the host
# ~/.claude). Pre-created so the volume is seeded vscode-owned.
RUN mkdir -p /home/vscode/.claude && chown -R vscode:vscode /home/vscode/.claude

RUN mkdir -p /workspace /home/vscode/.rustup /home/vscode/.cargo \
    && chown vscode:vscode /workspace /home/vscode/.rustup /home/vscode/.cargo

USER vscode

# Python versions for the C extension's test matrix, fetched at build time so
# a session needs no download for them. Others are fetched on demand.
RUN uv python install 3.11 3.12 3.13 3.14

# Rust: rustup with no default toolchain, then exactly the nightly that
# rust/rust-toolchain.toml pins (flint-simd needs portable_simd and
# macro_metavar_expr). The date is written in both places because the build
# context (.devcontainer/) can't see rust/; a bump has to change both.
ENV RUSTUP_HOME=/home/vscode/.rustup \
    CARGO_HOME=/home/vscode/.cargo
ARG RUST_NIGHTLY=nightly-2026-06-26
RUN curl https://sh.rustup.rs -sSf | sh -s -- -y --default-toolchain none --profile minimal \
    && /home/vscode/.cargo/bin/rustup toolchain install "${RUST_NIGHTLY}" --profile minimal -c rustfmt -c clippy
ENV PATH=/home/vscode/.cargo/bin:$PATH

WORKDIR /workspace

# No msmtp and no ~/.msmtprc. The one outbound message per unsupervised run
# goes through notify-jef (mounted from ~/tools/bin-container), which only
# drops a file in ~/outbox; agentd on the host holds the mail config and the
# recipient. Do not add msmtp back here.

CMD ["sleep", "infinity"]

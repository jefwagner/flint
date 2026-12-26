# Releasing numpy-flint (0.4.x and later)

The release checklist, in order. Each step says who does it: **[jef, host]**
for steps that need the host (workflows, merges to `main`, tags, PyPI), or
**[agent]** for steps an agent session can do on an `agent/*` branch.
Patch releases follow the same list; skip the one-time steps.

## One time, before the first release by this list

All three done 2026-12-15. Kept for reference, should they ever need
redoing.

1. **[jef, host] Apply the workflow drafts.** Done in PR #17: the drafts
   (then in `notes/workflows/`, since deleted) replaced `docs.yml` and
   `build_wheels.yml` in `.github/workflows/`. Workflow changes are always
   jef's, on the host: the agent PAT has no Workflows permission.
2. **[jef, host] Create the `pypi` environment** in the GitHub repo
   (Settings → Environments). Optionally add jef as a required reviewer, so
   every upload waits for a click.
3. **[jef, host] Register the trusted publisher on PyPI** for
   `numpy-flint` (Manage → Publishing): owner `jefwagner`, repository
   `flint`, workflow `build_wheels.yml`, environment `pypi`. After this, no
   PyPI token is needed anywhere.

## Each release

4. **[agent] Version.** On an `agent/*` branch from `dev`, set
   `__version__` in `src/flint/__init__.py` (`pyproject.toml` reads it from
   there).
5. **[agent] Checks.** The pytest recipe in `AGENTS.md` on every supported
   Python with the newest numpy 2, and on numpy 2.0.0
   (`notes/maintenance.md` has the matrix). `cibuildwheel
   --print-build-identifiers` for linux, macos and windows lists only the
   supported Pythons.
6. **[agent] Changelog.** A dated entry in `changelog.md` naming the
   version and what changed since the last release. jef merges the branch
   into `dev` by PR.
7. **[jef, host] Dry-run the wheels.** Run the Build workflow by hand
   (Actions → Build → Run workflow) on `dev`. Check the artifacts: 20 wheels
   (cp311–cp314 × Linux x86_64/aarch64, macOS x86_64/arm64, Windows
   AMD64; 24 up to 0.4.2, with Windows x86) and one sdist, with all wheel tests green. Nothing is uploaded.
   It takes 20 to 30 minutes, most of it ARM Linux under emulation.
   Windows compiles CORE-MATH with the Clang of the runner's Visual Studio
   (`notes/core-math.md`); without it, the build stops with an error.
8. **[jef, host] `dev` → `main` PR.** Merging it redeploys the docs
   (jefwagner.github.io/flint); check that the site updated.
9. **[jef, host] Tag** the merge commit on `main` and push the tag:
   `git tag -a v<version> -m "numpy-flint <version>"`, then
   `git push origin v<version>`. Tags are `v<version>`.
10. **[jef, host] Wheels, sdist and PyPI.** The tag push runs the Build
    workflow: the builds, then `upload_pypi`, which publishes by trusted
    publishing (approve it if the `pypi` environment needs a reviewer).
    Note any warnings from the runs in the release's note.
11. **[agent] Check the release from PyPI**, in fresh venvs in a tmpdir
    outside the repo. First, what PyPI serves (20 wheels and the sdist,
    `requires_python`, `requires_dist`):
    ```sh
    curl -s https://pypi.org/pypi/numpy-flint/<version>/json | python -c \
      "import json,sys; d=json.load(sys.stdin); print(d['info']['requires_python'], d['info']['requires_dist']); [print(u['filename']) for u in d['urls']]"
    ```
    Then the tests from the release's own tag, on the oldest and newest
    supported Python from wheels, and once on 3.12 from the sdist:
    ```sh
    git archive v<version> tests | tar -x -C $TMP      # the repo's tests/, not on sys.path otherwise
    uv venv -p 3.11 $TMP/rel-3.11
    uv pip install --python $TMP/rel-3.11/bin/python --refresh-package numpy-flint "numpy-flint==<version>" pytest
    cd $TMP && rel-3.11/bin/python -c "import flint; print(flint.__version__)"   # <version>
    rel-3.11/bin/python -m pytest tests -q                # no PYTHONPATH: tests the installed wheel
    ```
    Repeat for the newest Python, and on 3.12 with `--no-binary numpy-flint`
    (the sdist builds). If an install can't find the version just after the
    upload, try again a few minutes later. Record it all in `notes/release-<version>.md`.

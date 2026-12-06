# Contributing to faceframe

Thanks for helping. The goal is that your first pull request takes minutes, not hours.

## Set up in one command

```bash
git clone https://github.com/manish-9245/faceframe.git && cd faceframe
make setup     # creates .venv and installs everything, including dev tools
make test      # unit tests, no models needed, about a second
make run       # app at http://localhost:8000
```

Fork first if you plan to open a PR: `gh repo fork manish-9245/faceframe --clone`.

## Layout

```
faceframe/            Python package
  server.py           FastAPI app: jobs, galleries, zips, export
  pipeline.py         the job: fetch, extract faces, cluster, finalize
  cluster.py          grouping logic and its thresholds (the part most worth testing)
  sources.py          local folders and Google Drive
  web/                the UI: plain HTML, CSS and JS. No build step
tests/                pytest; synthetic embeddings, no models
scripts/              install.sh, smoke.py (end-to-end)
landing/              the website at faceframe.buildwithmanish.com
docs/
```

## Before you open a PR

- `make lint test` passes. CI runs the same.
- If you changed clustering, add or adjust a test in `tests/test_cluster.py` that fails without your change.
- If you changed the pipeline or server, run the end-to-end check on a small folder: `make smoke DIR=/path/to/30-photos` (start `make run` first).
- If you changed the UI, try it in a browser, including a narrow window, and with the reduced-motion setting on.
- Update `docs/` and `CHANGELOG.md` (under *Unreleased*) when behaviour changes.

## Good first issues

Look for the [`good first issue`](https://github.com/manish-9245/faceframe/labels/good%20first%20issue) label. Ideas that are always welcome: more tests, more Drive edge cases, accessibility fixes, translations, Windows and Linux testing.

## Ground rules

- Keep it local-first. No feature may send photos, faces or embeddings off the machine without an explicit, opt-in setting.
- No test fixtures with real people's faces. Use synthetic data.
- Prefer small PRs with one idea. Explain *why* in the description.
- Be kind. See the [Code of Conduct](CODE_OF_CONDUCT.md).

## Reporting bugs and asking questions

Open an [issue](https://github.com/manish-9245/faceframe/issues/new/choose). For a bug, include your OS, Python version, and the job's log export (**Export** in the log viewer). Remove anything private first. Security issues: see [SECURITY.md](SECURITY.md).

## Releasing (maintainer)

Update `CHANGELOG.md` and `faceframe/__init__.py`, tag `vX.Y.Z`, push the tag, and create a GitHub release.

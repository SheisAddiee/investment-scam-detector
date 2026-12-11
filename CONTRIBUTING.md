# Contributing

This is currently a solo research project, but it follows a real collaboration workflow so it stays
maintainable and is ready if collaborators join later.

## Branching strategy

Trunk-based development, single repository:

- `main` — always working, always deployable. Only receives squash-merged PRs.
- `exp/<short-name>` — experimental branches for anything uncertain (new model, new preprocessing idea).
  Free to be messy here; commit as often as you like.
- `feat/<short-name>` — a scoped, planned feature (e.g., `feat/lime-explainability`).
- `fix/<short-name>` — bug fixes.

When an experiment on an `exp/` branch succeeds, open a PR into `main` and **squash merge** — the messy
history stays on the branch, `main` gets one clean commit.

## Commit message convention

[Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add LIME explanation wrapper for classifier output
fix: correct label mapping in preprocessing
data: add SEC Nigeria scam-alert scraper
exp: try AfroXLMR-large for domain adaptation
docs: update roadmap with week 10 status
test: add unit tests for preprocessing pipeline
chore: bump transformers to 4.4x
```

## Pull requests

- Every PR into `main` must pass CI (lint, tests and the data/secrets guard; the required check is
  **CI passed**) before merge. See `docs/CI_CD.md` to run the same checks locally.
- Use the PR template — it asks what changed, why, and how it was verified.
- Link the related issue.

## Issues

Use the issue templates (`bug_report`, `feature_request`, `research_task`). Research tasks should state
a clear hypothesis or acceptance criterion up front — this is what keeps scope honest (e.g., deciding
whether the 7-category fraud taxonomy is in scope for a given milestone or deferred).

## Code style

- Format with `black`, imports sorted with `isort`, linted with `flake8` — all run automatically via
  pre-commit hooks (see `.pre-commit-config.yaml`).
- Install hooks once: `pre-commit install`.

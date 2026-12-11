# CI/CD

What runs automatically on GitHub, how to run the same checks on your own machine, and the
one-time settings to switch on.

## What runs and when

| Workflow | Runs on | What it does |
| --- | --- | --- |
| **CI** (`ci.yml`) | every push to `main` and every pull request | `lint` (flake8, black, isort), `test` (pytest with coverage, Python 3.11 and 3.12), `hygiene` (data and secrets guard). A final job, **CI passed**, is green only if all three are. |
| **Dependency health** (`dependency-health.yml`) | weekly, and when `requirements.txt` changes | Installs the full `requirements.txt` with CPU torch, runs `pip check`, imports the main libraries and builds the Gradio app. Catches version conflicts early. |
| **Security** (`security.yml`) | weekly, and when requirements change | `pip-audit` report in the run summary. Report only: it does not fail the run. |
| **CodeQL** (`codeql.yml`) | push and pull request to `main`, weekly | GitHub's code scanning for Python. Results appear under the Security tab. |
| **Release** (`release.yml`) | when you push a tag starting with `v` | Runs CI, then creates a GitHub Release with the notes from `CHANGELOG.md`. |
| **Dependabot** (`dependabot.yml`) | weekly / monthly | Opens pull requests to update pinned packages and GitHub Actions. |

### The data and secrets guard

The corpus is scraped text with phone numbers, accounts and usernames in it, so `hygiene` fails the
build if a tracked file is any of these:

- raw, interim or processed data (`data/raw/*`, `data/interim/*`, `data/processed/*.csv|parquet`),
  annotation spreadsheets (`*.xlsx`), Telegram session files, `.env`, a virtual environment or model weights;
- a text file containing something that looks like a phone number or e-mail address (it uses the same
  patterns as the masking in `src/data/preprocess.py`; `tests/` and the masking module are exempt);
- a Hugging Face, GitHub or AWS token, or a private key;
- a notebook with saved outputs, or one that is not valid JSON (clear outputs before committing).

If it flags something that is genuinely fine, change the allow-lists at the top of
`scripts/check_repo_hygiene.py` in the same pull request, so the exception is visible in review.

## Run the checks on your own machine

From the project folder, with the virtual environment active (PowerShell):

```powershell
pip install -r requirements-ci.txt
flake8 src app scripts tests
black --check src app scripts tests
isort --check-only src app scripts tests
pytest --cov
python scripts/check_repo_hygiene.py
```

To fix formatting automatically: `isort src app scripts tests` then `black src app scripts tests`.
`pre-commit install` runs the formatters before every commit.

## One-time GitHub settings

1. **Branch protection.** Settings > Branches > Add branch protection rule for `main`:
   tick *Require a pull request before merging*, tick *Require status checks to pass before merging*,
   and search for and select **CI passed**. Tick *Require branches to be up to date*. Do not allow force pushes.
2. **Security.** Settings > Code security: turn on *Dependabot alerts*, *Dependabot security updates*,
   *Secret scanning* and *Push protection*. These are free for public repositories.
3. **Merge method.** Settings > General > Pull Requests: allow squash merging only, matching `CONTRIBUTING.md`.

## Making a release

1. Add a section to `CHANGELOG.md`, for example `## [0.1-baseline]`, listing what changed.
2. Tag and push:

   ```powershell
   git tag v0.1-baseline
   git push origin v0.1-baseline
   ```

3. The Release workflow runs CI and publishes the release. Tags beginning with `v0` are marked as
   pre-releases. If the changelog has no section for the tag, the `[Unreleased]` notes are used.

## What is deliberately not automated

- **Deploying the demo.** `app/gradio_app.py` is still a stub that returns fixed example scores, so
  publishing it would show made-up predictions. Add a deploy job (for example to a Hugging Face Space)
  once the app loads a real saved model.
- **Model training.** It runs in Colab on a GPU. CI never trains or downloads models.
- **Data.** CI cannot see the private data files, so it only checks that none are committed.

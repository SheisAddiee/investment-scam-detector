# Changelog

All notable changes to this project are documented here. Tag milestones as they're reached
(`v0.1-baseline`, `v0.2-dapt`, `v0.3-explainability`, `v1.0-defense`).

## [Unreleased]
- Initial repository scaffold: structure, CI, issue/PR templates, configs, docs.
- Added `mask_pii` masking of phone numbers, accounts, links, e-mails and usernames, with tests.
- Added a 5-fold cross-validation notebook for Chapter 4.
- CI/CD: lint, tests on Python 3.11 and 3.12 with coverage, a data and secrets guard, weekly
  dependency-health and security checks, CodeQL, Dependabot, and tag-based GitHub Releases
  (see `docs/CI_CD.md`).
- Fixed lint and formatting failures so CI passes.

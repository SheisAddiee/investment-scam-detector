"""Tests for the CI helper scripts in scripts/."""

import json

from scripts import check_repo_hygiene as hygiene
from scripts import extract_changelog as changelog

# ---------- hygiene: forbidden files ----------


def test_forbidden_paths_flagged():
    paths = [
        "data/raw/nairaland.jsonl",
        "data/interim/cleaned.jsonl",
        "data/processed/train.csv",
        "annotations/master_annotated.xlsx",
        "my_account.session",
        ".env",
        "finpro/Scripts/python.exe",
        "model.safetensors",
    ]
    assert len(hygiene.check_forbidden(paths)) == len(paths)


def test_allowed_paths_not_flagged():
    paths = [
        "data/raw/.gitkeep",
        "data/processed/.gitkeep",
        "data/processed/sample_train.csv",
        ".env.example",
        "src/data/preprocess.py",
    ]
    assert hygiene.check_forbidden(paths) == []


# ---------- hygiene: personal data and secrets ----------


def test_scan_flags_phone_numbers_in_several_formats():
    for text in (
        "call 08012345678 now",
        "call 0801 234 5678",
        "+234 901 234 5678",
        "0 8 1 3 0 2 9 7 4 8 7",
    ):
        assert hygiene.scan_text("docs/x.md", text), text


def test_scan_flags_email():
    assert hygiene.scan_text("docs/x.md", "write to someone@example.com")


def test_scan_ignores_masked_text_and_plain_numbers():
    text = "Contact [PHONE] or [EMAIL]. Returns of 50% in 7 days, 1,000,000 naira."
    assert hygiene.scan_text("docs/x.md", text) == []


def test_scan_flags_secrets():
    token = "hf_" + "a" * 34
    assert hygiene.scan_text("x.py", f'TOKEN = "{token}"', check_pii=False)
    # Built at runtime so this file does not contain a literal key header.
    header = "-----BEGIN " + "RSA PRIVATE KEY-----"
    assert hygiene.scan_text("x.pem", header, check_pii=False)


def test_pii_scan_can_be_skipped_for_exempt_files():
    assert hygiene.scan_text("tests/t.py", "08012345678", check_pii=False) == []


# ---------- hygiene: notebooks ----------


def _nb(outputs):
    return json.dumps(
        {
            "nbformat": 4,
            "cells": [{"cell_type": "code", "source": ["1"], "outputs": outputs}],
        }
    )


def test_notebook_without_outputs_passes():
    assert hygiene.check_notebook("n.ipynb", _nb([])) == []


def test_notebook_with_outputs_fails():
    problems = hygiene.check_notebook("n.ipynb", _nb([{"output_type": "stream"}]))
    assert problems and "saved output" in problems[0]


def test_notebook_invalid_json_fails():
    assert hygiene.check_notebook("n.ipynb", "{not json")


def test_notebook_missing_keys_fails():
    assert hygiene.check_notebook("n.ipynb", "{}")


def test_repository_itself_is_clean():
    """The checked-in repository must pass its own hygiene check."""
    assert hygiene.main() == 0


# ---------- changelog extraction ----------

SAMPLE = """# Changelog

## [Unreleased]
- work in progress

## [0.2-dapt]
- added domain-adaptive pretraining

## [0.1-baseline]
- baseline model
"""


def test_changelog_finds_section_with_or_without_v_prefix():
    for tag in ("v0.2-dapt", "0.2-dapt"):
        notes, found = changelog.notes_for(tag, SAMPLE)
        assert found and "domain-adaptive" in notes


def test_changelog_falls_back_to_unreleased():
    notes, found = changelog.notes_for("v9.9", SAMPLE)
    assert not found and "work in progress" in notes


def test_changelog_real_file_has_unreleased_section():
    text = changelog.CHANGELOG.read_text(encoding="utf-8")
    assert "Unreleased" in changelog.sections(text)

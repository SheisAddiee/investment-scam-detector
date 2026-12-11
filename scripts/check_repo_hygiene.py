"""Repository hygiene checks that CI runs on every push and pull request.

This project handles scraped text that contains personal details (phone numbers,
bank accounts, usernames), so besides the usual lint and tests it guards against
the specific mistakes that would leak them:

1. Files that must never be tracked by git (raw or intermediate data, annotation
   spreadsheets, credentials, virtual environments, model weights).
2. Phone numbers or e-mail addresses inside tracked text files, found with the
   same patterns that ``src.data.preprocess`` uses for masking. ``tests/`` and
   the masking module itself are exempt because they contain example numbers.
3. Credentials (Hugging Face, GitHub, AWS tokens, private keys) in tracked files.
4. Jupyter notebooks that are not valid JSON, or that carry saved outputs.
   Outputs can hold printed data rows and tokens, so they are not committed.

Run locally with ``python scripts/check_repo_hygiene.py``. Exit code 1 means a
problem was found; every problem is printed with the file and line.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data.preprocess import EMAIL_PATTERN, PHONE_PATTERNS  # noqa: E402

# Glob patterns (matched against the repo-relative path) that must not be tracked.
FORBIDDEN_PATHS = [
    "data/raw/*",
    "data/interim/*",
    "data/processed/*.csv",
    "data/processed/*.parquet",
    "*.xlsx",
    "*.xls",
    "*.session",
    "*.session-journal",
    ".env",
    "*.env",
    "finpro/*",
    ".venv/*",
    "venv/*",
    "*backup_before_history_rewrite*",
    "*.bin",
    "*.pt",
    "*.pth",
    "*.safetensors",
]
# Exceptions to the list above.
ALLOWED_PATHS = [
    "data/raw/.gitkeep",
    "data/interim/.gitkeep",
    "data/processed/.gitkeep",
    "data/processed/sample_*.csv",
    ".env.example",
]
# Paths whose text may contain phone-like numbers on purpose.
PII_SCAN_EXEMPT = ["tests/*", "scripts/check_repo_hygiene.py", "src/data/preprocess.py"]

TEXT_SUFFIXES = {
    ".py", ".md", ".txt", ".yaml", ".yml", ".json", ".csv", ".cff", ".toml",
    ".cfg", ".ini", ".ipynb", ".example", ".html", ".sh", ".ps1",
}  # fmt: skip
MAX_SCAN_BYTES = 2_000_000

SECRET_PATTERNS = {
    "Hugging Face token": re.compile(r"\bhf_[A-Za-z0-9]{30,}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private key": re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    "Telegram API hash": re.compile(r"api_hash\s*[=:]\s*['\"][0-9a-f]{32}['\"]", re.I),
}


def tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
    ).stdout.decode("utf-8")
    return [p for p in out.split("\0") if p]


def matches(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, pat) for pat in patterns)


def check_forbidden(paths: list[str]) -> list[str]:
    return [
        f"{p}: this kind of file must not be tracked (see .gitignore)"
        for p in paths
        if matches(p, FORBIDDEN_PATHS) and not matches(p, ALLOWED_PATHS)
    ]


def scan_text(path: str, text: str, check_pii: bool = True) -> list[str]:
    problems = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if check_pii:
            if any(p.search(line) for p in PHONE_PATTERNS):
                problems.append(f"{path}:{lineno}: looks like a phone number")
            if EMAIL_PATTERN.search(line):
                problems.append(f"{path}:{lineno}: looks like an e-mail address")
        for name, pattern in SECRET_PATTERNS.items():
            if pattern.search(line):
                problems.append(f"{path}:{lineno}: looks like a {name}")
    return problems


def check_text_files(paths: list[str]) -> list[str]:
    problems = []
    for p in paths:
        full = ROOT / p
        if full.suffix.lower() not in TEXT_SUFFIXES or not full.is_file():
            continue
        if full.stat().st_size > MAX_SCAN_BYTES:
            continue
        try:
            text = full.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        problems += scan_text(p, text, check_pii=not matches(p, PII_SCAN_EXEMPT))
    return problems


def check_notebook(path: str, raw: str) -> list[str]:
    try:
        nb = json.loads(raw)
    except json.JSONDecodeError as exc:
        return [f"{path}: not valid JSON ({exc})"]
    if "cells" not in nb or "nbformat" not in nb:
        return [f"{path}: not a Jupyter notebook (missing 'cells' or 'nbformat')"]
    problems = []
    for i, cell in enumerate(nb["cells"]):
        if cell.get("cell_type") == "code" and cell.get("outputs"):
            problems.append(
                f"{path}: code cell {i} has saved output; clear outputs before committing"
            )
    return problems


def check_notebooks(paths: list[str]) -> list[str]:
    problems = []
    for p in paths:
        if p.endswith(".ipynb") and (ROOT / p).is_file():
            problems += check_notebook(p, (ROOT / p).read_text(encoding="utf-8"))
    return problems


def main() -> int:
    paths = tracked_files()
    problems = check_forbidden(paths) + check_text_files(paths) + check_notebooks(paths)
    if problems:
        print(f"Repository hygiene check found {len(problems)} problem(s):\n")
        print("\n".join(problems))
        return 1
    print(f"Repository hygiene check passed ({len(paths)} tracked files).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

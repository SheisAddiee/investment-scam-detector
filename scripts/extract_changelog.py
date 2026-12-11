"""Print the release notes for one version from CHANGELOG.md.

Used by the release workflow: ``python scripts/extract_changelog.py v0.1-baseline``.

The changelog has one ``## [<version>]`` heading per release. A leading ``v`` on the
tag is ignored, so tag ``v0.1-baseline`` finds ``## [0.1-baseline]``. If the version
has no section yet, the ``[Unreleased]`` section is used and a warning is printed
to stderr, so a tag never ends up with empty release notes.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parents[1] / "CHANGELOG.md"
HEADING = re.compile(r"^##\s+\[(?P<name>[^\]]+)\].*$")


def sections(text: str) -> dict[str, str]:
    """Map each ``## [name]`` heading to the text beneath it."""
    out: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        m = HEADING.match(line)
        if m:
            current = m.group("name").strip()
            out[current] = []
        elif current is not None:
            out[current].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def notes_for(version: str, text: str) -> tuple[str, bool]:
    """Return (notes, found). ``found`` is False when the Unreleased fallback was used."""
    secs = sections(text)
    wanted = version.strip().lstrip("v").lower()
    for name, body in secs.items():
        if name.lstrip("v").lower() == wanted and body:
            return body, True
    return secs.get("Unreleased", "").strip() or "No release notes.", False


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: extract_changelog.py <version-or-tag>", file=sys.stderr)
        return 2
    notes, found = notes_for(argv[1], CHANGELOG.read_text(encoding="utf-8"))
    if not found:
        print(
            f"warning: no CHANGELOG section for {argv[1]}; using [Unreleased]",
            file=sys.stderr,
        )
    print(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

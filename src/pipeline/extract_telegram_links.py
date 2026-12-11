"""
Mines data/raw/*.jsonl for Telegram channel/group links already found inside
real scam pitches - a much better channel-discovery method than generic web
search, since these are confirmed to be links Nigerian scam operators
actually posted, not generic global trading-signal listicles.
"""

import json
import re
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"

TG_PATTERN = re.compile(
    r"(?:t\s*\.\s*me|telegram\.me)/(\+?[A-Za-z0-9_]+)", re.IGNORECASE
)
JOINCHAT_PATTERN = re.compile(r"joinchat/([A-Za-z0-9]+)")

found = set()
for jsonl_file in RAW_DIR.glob("*.jsonl"):
    with jsonl_file.open(encoding="utf-8") as f:
        for line in f:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            text = rec.get("text", "")
            for m in TG_PATTERN.finditer(text):
                found.add(("channel", m.group(1)))
            for m in JOINCHAT_PATTERN.finditer(text):
                found.add(("joinchat", m.group(1)))

print(f"Found {len(found)} unique Telegram references in your scraped data:\n")
for kind, handle in sorted(found):
    if kind == "channel":
        print(f"  Public channel: @{handle}  (https://t.me/{handle})")
    else:
        print(
            f"  Private invite link (cannot join without being added - skip): joinchat/{handle}"
        )

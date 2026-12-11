"""
Consolidates all data/raw/*.jsonl files into one CSV ready for manual
annotation in Excel/Google Sheets.

Pre-fills a SUGGESTED label based on source, to cut down manual work where
the source itself is a strong signal - but every suggestion should still be
reviewed, not blindly trusted:

  - sec_nigeria  -> "scam" (this IS the regulator's scam list, by definition)
  - cbn_nigeria  -> "legitimate" (official educational content)
  - legitimate_fintech -> "legitimate" (licensed platforms' own content -
    but spot-check; some stray junk may have slipped through cleaning)
  - nairaland    -> BLANK (genuinely mixed - scam pitches AND warnings AND
    off-topic chatter, all in the same source. Read every one.)
  - dubawa       -> BLANK (mixed - article body vs. victim-comment content
    read very differently. Read every one.)

Output: data/interim/to_annotate.csv
Columns: id, source, suggested_label, label, text, url
  - "label" is the column YOU fill in (leave suggested_label as a hint only)
  - Valid values per the rubric: scam, legitimate, exclude
    ("exclude" = not about investment at all, duplicate, or unreadable -
    see docs/ANNOTATION_GUIDE.md's "explicitly out of scope" section)
"""

import csv
import json
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
OUT_DIR = Path(__file__).resolve().parents[2] / "data" / "interim"
OUT_PATH = OUT_DIR / "to_annotate.csv"

SUGGESTED_LABELS = {
    "sec_nigeria": "scam",
    "cbn_nigeria": "legitimate",
    "legitimate_fintech": "legitimate",
    "nairaland": "",
    "dubawa": "",
}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    rows = []
    record_id = 1
    for jsonl_file in sorted(RAW_DIR.glob("*.jsonl")):
        source = jsonl_file.stem
        with jsonl_file.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                rows.append(
                    {
                        "id": record_id,
                        "source": source,
                        "suggested_label": SUGGESTED_LABELS.get(source, ""),
                        "label": "",  # YOU fill this in
                        "text": rec["text"],
                        "url": rec["url"],
                    }
                )
                record_id += 1

    with OUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["id", "source", "suggested_label", "label", "text", "url"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {len(rows)} records -> {OUT_PATH}")

    by_source = {}
    for r in rows:
        by_source[r["source"]] = by_source.get(r["source"], 0) + 1
    print("\nBreakdown by source:")
    for src, count in sorted(by_source.items()):
        needs_review = (
            "needs full manual read"
            if not SUGGESTED_LABELS.get(src)
            else "has suggestion, spot-check"
        )
        print(f"  {src}: {count} records ({needs_review})")


if __name__ == "__main__":
    main()

"""
Builds the unlabeled text corpus for DAPT (domain-adaptive pretraining).
Combines all scraped raw text (data/raw/*.jsonl, labels ignored) with
NaijaSenti's Nigerian Pidgin corpus. Personal/contact details are masked
with the same placeholder tokens as the classification splits.
Output: data/external/dapt_corpus.txt
"""

import json
import sys
from pathlib import Path

# Allow running as a plain script: `python src/pipeline/prepare_dapt_corpus.py`
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.preprocess import mask_pii  # noqa: E402

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
EXTERNAL_DIR = Path(__file__).resolve().parents[2] / "data" / "external"
NAIJASENTI_PATH = EXTERNAL_DIR / "naijasenti_pcm_text.txt"
OUT_PATH = EXTERNAL_DIR / "dapt_corpus.txt"


def main():
    lines = []
    scraped_count = 0
    for jsonl_file in RAW_DIR.glob("*.jsonl"):
        with jsonl_file.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                text = str(rec.get("text", "")).strip()
                if len(text) < 20:
                    continue
                lines.append(text)
                scraped_count += 1

    naijasenti_count = 0
    if NAIJASENTI_PATH.exists():
        with NAIJASENTI_PATH.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if len(line) < 10:
                    continue
                lines.append(line)
                naijasenti_count += 1
    else:
        print(f"NOTE: {NAIJASENTI_PATH} not found - run prepare_naijasenti.py first if wanted.")

    EXTERNAL_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        for line in lines:
            f.write(mask_pii(line).replace("\n", " ").strip() + "\n")

    print(f"Scraped records: {scraped_count}")
    print(f"NaijaSenti lines: {naijasenti_count}")
    print(f"Total DAPT corpus lines: {len(lines)}")
    print(f"Wrote -> {OUT_PATH}")


if __name__ == "__main__":
    main()
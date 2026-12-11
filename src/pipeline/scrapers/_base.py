"""
Shared utilities for all source scrapers.

Every scraper in this package outputs records in the SAME schema, saved as
one JSONL file per source under data/raw/<source_name>.jsonl. Keeping the
schema identical across sources is what lets everything downstream
(cleaning, annotation, dataset building) stay source-agnostic.

Schema per record:
    text        - str, the scraped text content
    source      - str, short source identifier, e.g. "sec_nigeria"
    url         - str, the exact page/thread the text came from
    scraped_at  - str, ISO-8601 UTC timestamp
    label       - always None at scrape time; filled in during annotation
    meta        - dict, source-specific extra fields (optional)
"""

import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import ftfy

# A realistic browser User-Agent. Some sites (Nairaland, in testing, returned
# a bot-detection block on a bare/non-browser request) are sensitive to this.
# If you still get blocked, that's a signal to slow down further or fall
# back to manual/Selenium collection for that source - do not try to defeat
# bot detection aggressively, that crosses from "scraping" into "evading
# access controls," which is a different and riskier thing.
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

DATA_RAW_DIR = Path(__file__).resolve().parents[3] / "data" / "raw"


def make_record(text: str, source: str, url: str, meta: dict | None = None) -> dict:
    """Build one record in the shared schema. Call this from every scraper."""
    return {
        "text": ftfy.fix_text(text.strip()),
        "source": source,
        "url": url,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "label": None,
        "meta": meta or {},
    }


def save_records(records: list[dict], source_name: str) -> Path:
    """
    Append records to data/raw/<source_name>.jsonl (JSON Lines - one record
    per line, easy to append to incrementally across multiple scrape runs
    without re-parsing the whole file).
    """
    DATA_RAW_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DATA_RAW_DIR / f"{source_name}.jsonl"
    with out_path.open("a", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"[{source_name}] wrote {len(records)} records -> {out_path}")
    return out_path


def polite_delay(min_seconds: float = 2.0, max_seconds: float = 5.0) -> None:
    """
    Sleep a random amount between requests. Always call this between page
    fetches in a loop - this is not optional politeness, it's what keeps
    a scraper from looking like a denial-of-service attempt and getting
    your IP blocked outright.
    """
    time.sleep(random.uniform(min_seconds, max_seconds))

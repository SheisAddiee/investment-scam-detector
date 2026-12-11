"""
Builds the unlabeled text corpus for DAPT (domain-adaptive pretraining).
Combines all scraped raw text (data/raw/*.jsonl, labels ignored) with
NaijaSenti's Nigerian Pidgin corpus. Personal/contact details are masked
with the same placeholder tokens as the classification splits.

To keep evaluation clean, any post that appears in the validation or test
split (data/processed/val.parquet, test.parquet) is left out, so the model
never sees evaluation texts during pretraining. Exact matching is not enough:
the annotation spreadsheets and the raw scrape sometimes differ by encoding
(e.g. "â‚¦" for "₦"), so any line with TF-IDF cosine similarity >= 0.80 to a
val/test text is also dropped (the same threshold the cross-validation
notebook uses). Duplicate lines are removed.
Run build_corpus.py first so the splits exist.

Output: data/external/dapt_corpus.txt
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

# Allow running as a plain script: `python src/pipeline/prepare_dapt_corpus.py`
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.data.preprocess import mask_pii  # noqa: E402

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
EXTERNAL_DIR = ROOT / "data" / "external"
NAIJASENTI_PATH = EXTERNAL_DIR / "naijasenti_pcm_text.txt"
OUT_PATH = EXTERNAL_DIR / "dapt_corpus.txt"
HELD_OUT_SPLITS = ["val", "test"]
NEAR_DUP_THRESHOLD = 0.80


def normalize(text: str) -> str:
    """Mask personal details and collapse whitespace to one line."""
    return re.sub(r"\s+", " ", mask_pii(text)).strip()


def load_held_out_texts() -> set:
    """Normalized texts of the validation and test splits."""
    held_out = set()
    for split in HELD_OUT_SPLITS:
        path = PROCESSED_DIR / f"{split}.parquet"
        if not path.exists():
            sys.exit(f"ERROR: {path} not found - run build_corpus.py first.")
        texts = pd.read_parquet(path)["text"].dropna()
        held_out.update(normalize(str(t)) for t in texts)
    return held_out


def near_held_out_mask(lines: list, held_out, threshold: float = NEAR_DUP_THRESHOLD):
    """Boolean list: True where a line is TF-IDF-similar (>= threshold) to a held-out text."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity

    held_out = list(held_out)
    if not lines or not held_out:
        return [False] * len(lines)
    vec = TfidfVectorizer(sublinear_tf=True).fit(lines + held_out)
    sims = cosine_similarity(vec.transform(lines), vec.transform(held_out))
    return [bool(x) for x in sims.max(axis=1) >= threshold]


def main():
    held_out = load_held_out_texts()
    seen = set()
    lines = []
    sources = []
    stats = {
        "scraped": 0,
        "naijasenti": 0,
        "held_out_skipped": 0,
        "near_held_out_skipped": 0,
        "duplicates_skipped": 0,
    }

    def add(text: str, source: str):
        text = normalize(text)
        if text in held_out:
            stats["held_out_skipped"] += 1
            return
        if text in seen:
            stats["duplicates_skipped"] += 1
            return
        seen.add(text)
        lines.append(text)
        sources.append(source)

    for jsonl_file in sorted(RAW_DIR.glob("*.jsonl")):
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
                add(text, "scraped")

    if NAIJASENTI_PATH.exists():
        with NAIJASENTI_PATH.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if len(line) < 10:
                    continue
                add(line, "naijasenti")
    else:
        print(
            f"NOTE: {NAIJASENTI_PATH} not found - run prepare_naijasenti.py first if wanted."
        )

    near = near_held_out_mask(lines, held_out)
    stats["near_held_out_skipped"] = sum(near)
    lines = [t for t, n in zip(lines, near) if not n]
    sources = [s for s, n in zip(sources, near) if not n]
    for source in sources:
        stats[source] += 1

    EXTERNAL_DIR.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")

    print(f"Scraped records kept: {stats['scraped']}")
    print(f"NaijaSenti lines kept: {stats['naijasenti']}")
    print(f"Skipped (in val/test split): {stats['held_out_skipped']}")
    print(
        f"Skipped (similarity >= {NEAR_DUP_THRESHOLD} to a val/test text): "
        f"{stats['near_held_out_skipped']}"
    )
    print(f"Skipped (duplicate): {stats['duplicates_skipped']}")
    print(f"Total DAPT corpus lines: {len(lines)}")
    print(f"Wrote -> {OUT_PATH}")


if __name__ == "__main__":
    main()

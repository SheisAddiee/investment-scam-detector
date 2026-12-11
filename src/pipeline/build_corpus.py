"""
Builds the cleaned, masked corpus used in the dissertation (Chapter 4) and
writes the train/val/test files that every later step reads.

Input: the annotated spreadsheets (raw, unmasked text; keep them private and
out of git). Each needs the columns id, source, text and final_label
(scam / legitimate / exclude). If a sheet has no final_label column but has
corrected_label, that column is used instead.

Cleaning steps, in order:
  1. drop records labelled "exclude" (out of scope) or with another label;
  2. drop empty text and anything under 20 characters;
  3. exact duplicates (ignoring case and spacing): if the copies carry
     different labels, every copy is dropped; otherwise the first is kept;
  4. near-duplicates (TF-IDF cosine similarity >= 0.95): a pair with
     different labels is a label conflict and both records are dropped;
     otherwise the first is kept;
  5. mask phone numbers, bank accounts, links, e-mails and @handles with
     src.data.preprocess.mask_pii;
  6. stratified 70/15/15 split on the label (seed 42).

Steps 3 and 4 decide WHICH messages survive using the original, simpler
masking rules (`legacy_mask`). Those are the rules behind every number in the
dissertation (1,297 annotated, 846 usable, 778 after cleaning: 715 legitimate
and 63 scam, split 544/117/117). The text that is WRITTEN OUT is always masked
with the stronger mask_pii. Pass --membership-mask current to decide survival
on text masked with mask_pii instead; that gives a slightly different corpus
(779 messages, 64 scams) and the dissertation numbers would no longer match.

Outputs go to data/processed/ (git-ignored): train/val/test as .csv (for the
Colab notebooks) and .parquet (for the pipeline), plus counts.json.

Usage:
  python src/pipeline/build_corpus.py --annotated data/interim/master_annotated_FINAL.xlsx \\
      data/interim/new_records_to_label.xlsx --out data/processed
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Allow running as a plain script: `python src/pipeline/build_corpus.py ...`
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.preprocess import mask_pii  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
MIN_CHARS = 20
NEAR_DUP_THRESHOLD = 0.95
KEEP_LABELS = ["scam", "legitimate"]
OUTPUT_COLUMNS = ["id", "source", "text", "label"]
PLACEHOLDERS = ["[URL]", "[EMAIL]", "[USER]", "[PHONE]", "[ACCOUNT]"]


def legacy_mask(text: str) -> str:
    """The simpler masking rules used when the dissertation corpus was built.

    Kept only so the same messages survive de-duplication. Never write its
    output to a released file: use mask_pii for that.
    """
    text = re.sub(r"https?://\S+|www\.\S+", "[URL]", text)
    text = re.sub(r"[\w\.-]+@[\w\.-]+\.\w+", "[EMAIL]", text)
    text = re.sub(r"(?<!\w)@\w{3,}", "[USER]", text)
    text = re.sub(
        r"(\+?234|0)[\s-]?[789][01][\s-]?\d{3,4}[\s-]?\d{3,4}", "[PHONE]", text
    )
    text = re.sub(r"(?<!\d)\d{10}(?!\d)", "[ACCOUNT]", text)
    return text.strip()


def _membership_masker(name: str):
    if name == "legacy":
        return legacy_mask
    if name == "current":
        return lambda text: mask_pii(text).strip()
    raise ValueError(f"membership mask must be 'legacy' or 'current', not {name!r}")


def load_annotated(paths) -> pd.DataFrame:
    """Read and stack annotated spreadsheets into id/source/text/final_label."""
    frames = []
    for path in paths:
        df = pd.read_excel(path)
        if "final_label" not in df.columns and "corrected_label" in df.columns:
            df["final_label"] = df["corrected_label"]
        missing = {"id", "source", "text", "final_label"} - set(df.columns)
        if missing:
            raise ValueError(f"{path} is missing columns: {sorted(missing)}")
        frames.append(df[["id", "source", "text", "final_label"]])
    return pd.concat(frames, ignore_index=True)


def _near_duplicate_pairs(texts: pd.Series, threshold: float):
    """(i, j) index pairs, i < j, with TF-IDF cosine similarity >= threshold.

    Returned in row-major order so that "keep the first copy" is deterministic.
    """
    from scipy import sparse
    from sklearn.feature_extraction.text import TfidfVectorizer

    if len(texts) < 2:
        return []
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1).fit_transform(texts.str.lower())
    upper = sparse.triu(vec @ vec.T, k=1).tocoo()
    pairs = [
        (int(i), int(j))
        for i, j, s in zip(upper.row, upper.col, upper.data)
        if s >= threshold
    ]
    return sorted(pairs)


def clean(
    records: pd.DataFrame,
    threshold: float = NEAR_DUP_THRESHOLD,
    membership_mask: str = "legacy",
):
    """Return (cleaned frame with a 0/1 `label` column, counts dict).

    `records` needs id, source, text and final_label. Text in the result is
    masked with mask_pii.
    """
    decide = _membership_masker(membership_mask)
    counts = {
        "records_annotated": len(records),
        "excluded": int((records["final_label"] == "exclude").sum()),
    }
    d = records[records["final_label"].isin(KEEP_LABELS)].copy()
    counts["used_before_cleaning"] = len(d)
    counts["used_before_scam"] = int((d["final_label"] == "scam").sum())

    d["text"] = d["text"].fillna("").astype(str)
    stripped = d["text"].str.strip()
    short = stripped.isin(["", "nan"]) | (stripped.str.len() < MIN_CHARS)
    counts["dropped_empty_or_under_20_chars"] = int(short.sum())
    d = d[~short].copy()

    # `key` is the text used only to decide which records survive.
    d["key"] = d["text"].map(decide)
    norm = d["key"].str.lower().str.replace(r"\s+", " ", regex=True).str.strip()

    # Exact copies with different labels are label conflicts: drop all copies.
    n_labels = d.groupby(norm)["final_label"].transform("nunique")
    counts["exact_label_conflict_records_removed"] = int((n_labels > 1).sum())
    d, norm = d[n_labels <= 1].copy(), norm[n_labels <= 1]
    dup = norm.duplicated(keep="first")
    counts["exact_duplicates_removed"] = int(dup.sum())
    d = d[~dup].reset_index(drop=True)

    # Near-duplicates. Different labels = conflict (drop both); else keep first.
    pairs = _near_duplicate_pairs(d["key"], threshold)
    is_scam = (d["final_label"] == "scam").to_numpy()
    keep = np.ones(len(d), dtype=bool)
    conflict = {k for i, j in pairs if is_scam[i] != is_scam[j] for k in (i, j)}
    for i in conflict:
        keep[i] = False
    counts["label_conflict_records_removed"] = len(conflict)
    for i, j in pairs:
        if keep[i] and keep[j]:
            keep[j] = False
    counts["near_duplicates_removed_threshold_0.95"] = int((~keep).sum()) - len(
        conflict
    )
    d = d[keep].reset_index(drop=True)

    # Written-out text always gets the stronger masking.
    before = d["text"].copy()
    d["text"] = d["text"].map(mask_pii).str.strip()
    counts["texts_with_identifier_replaced"] = int((before != d["text"]).sum())
    for token in PLACEHOLDERS:
        counts["placeholder_" + token.strip("[]")] = int(
            d["text"].str.contains(re.escape(token), regex=True).sum()
        )

    d["label"] = (d["final_label"] == "scam").astype(int)
    counts["used_after_cleaning"] = len(d)
    counts["scam_after_cleaning"] = int(d["label"].sum())
    counts["legit_after_cleaning"] = int((d["label"] == 0).sum())
    return d.drop(columns=["key"]), counts


def split(d: pd.DataFrame, seed: int = SEED):
    """Stratified 70/15/15 split on the label."""
    from sklearn.model_selection import train_test_split

    train, rest = train_test_split(
        d, test_size=0.30, stratify=d["label"], random_state=seed
    )
    val, test = train_test_split(
        rest, test_size=0.50, stratify=rest["label"], random_state=seed
    )
    return train, val, test


def write_outputs(train, val, test, counts: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, part in [("train", train), ("val", val), ("test", test)]:
        part = part[OUTPUT_COLUMNS].reset_index(drop=True)
        part.to_csv(out_dir / f"{name}.csv", index=False)
        part.to_parquet(out_dir / f"{name}.parquet", index=False)
        counts[f"{name}_n"] = len(part)
        counts[f"{name}_scam"] = int(part["label"].sum())
    (out_dir / "counts.json").write_text(
        json.dumps(counts, indent=1, default=int), encoding="utf-8"
    )


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--annotated", nargs="+", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "processed")
    parser.add_argument(
        "--membership-mask", choices=["legacy", "current"], default="legacy"
    )
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)

    records = load_annotated(args.annotated)
    cleaned, counts = clean(records, membership_mask=args.membership_mask)
    train, val, test = split(cleaned, seed=args.seed)
    write_outputs(train, val, test, counts, args.out)

    print(json.dumps(counts, indent=1, default=int))
    print(f"\nWrote train/val/test (.csv and .parquet) and counts.json -> {args.out}")


if __name__ == "__main__":
    sys.exit(main())

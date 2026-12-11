"""
Builds a blind sample for a second annotator, to measure inter-annotator
agreement (Cohen's kappa) against the existing labels.

It reads the cleaned corpus written by src/pipeline/build_corpus.py (the 778
messages, 63 scams, that the dissertation reports on), so run that first.

The sample holds every scam message plus a random set of legitimate ones
(default 100, spread across sources in proportion), shuffled together.
Two files are written to data/interim/annotation/ (git-ignored):

  annotation_sample.xlsx   give this to the second annotator, with
                           docs/ANNOTATION_GUIDE.md. It contains only a
                           sample id and the (masked) text: no labels, no
                           source, no original id.
  annotation_key.csv       keep this private. It maps each sample id back
                           to the record id, source, split and the
                           original label. compute_kappa.py needs it.

Usage:
  python src/pipeline/build_annotation_sample.py [--n-legit 100] [--seed 42]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT / "data" / "processed"
OUT_DIR = ROOT / "data" / "interim" / "annotation"
SPLITS = ["train", "val", "test"]
LABEL_CHOICES = ["scam", "legitimate", "exclude"]

INSTRUCTIONS = [
    "Second-annotator task: label each message on the 'Messages' sheet.",
    "",
    "1. Read docs/ANNOTATION_GUIDE.md first and apply its rules.",
    "2. In the 'label' column choose one of: scam, legitimate, exclude.",
    "   - exclude = not about investment at all (out of scope in the guide).",
    "3. Judge each message on its own text only. Do not search for it online.",
    "4. [PHONE], [URL], [EMAIL], [ACCOUNT] and [USER] replace personal details",
    "   that were removed for privacy. Treat them as 'a phone number was here', etc.",
    "5. Use 'notes' for anything you were unsure about (optional).",
    "6. Do not discuss the messages with the first annotator until you are done.",
    "",
    "Save the file and send it back without renaming the columns.",
]


def load_labelled(processed_dir: Path = PROCESSED_DIR) -> pd.DataFrame:
    """All labelled messages with non-empty text, one row per distinct text."""
    frames = []
    for split in SPLITS:
        df = pd.read_parquet(processed_dir / f"{split}.parquet")
        frames.append(df.assign(split=split))
    df = pd.concat(frames, ignore_index=True)
    df = df[df["text"].notna() & (df["text"].astype(str).str.strip() != "")]
    # The same text should be judged once, not twice.
    df = df.drop_duplicates(subset="text", keep="first")
    return df.reset_index(drop=True)


def corpus_size_warning(processed_dir: Path, n_texts: int):
    """Message if counts.json says the corpus has a different size, else None.

    counts.json is written by build_corpus.py. A mismatch means data/processed
    holds some other dataset (for example the older 846-record split).
    """
    counts_path = processed_dir / "counts.json"
    if not counts_path.exists():
        return (
            "counts.json not found in "
            f"{processed_dir}: cannot confirm this is the cleaned corpus. "
            "Run src/pipeline/build_corpus.py first."
        )
    expected = json.loads(counts_path.read_text(encoding="utf-8")).get(
        "used_after_cleaning"
    )
    if expected is not None and expected != n_texts:
        return (
            f"counts.json says {expected} messages but {n_texts} distinct texts "
            "were loaded. Rebuild with src/pipeline/build_corpus.py."
        )
    return None


def proportional_allocation(counts: pd.Series, total: int) -> dict:
    """Split `total` across groups in proportion to `counts` (largest remainder)."""
    total = min(total, int(counts.sum()))
    exact = counts / counts.sum() * total
    alloc = exact.astype(int)
    remainder = total - int(alloc.sum())
    for key in (exact - alloc).sort_values(ascending=False).index[:remainder]:
        alloc[key] += 1
    return {k: min(int(v), int(counts[k])) for k, v in alloc.items()}


def build_sample(df: pd.DataFrame, n_legit: int = 100, seed: int = 42):
    """Return (annotator_sheet, key) for all scams plus n_legit legitimate texts."""
    scams = df[df["label"] == 1]
    legit = df[df["label"] == 0]
    alloc = proportional_allocation(legit["source"].value_counts(), n_legit)
    legit_sample = pd.concat(
        [
            legit[legit["source"] == src].sample(n=n, random_state=seed)
            for src, n in sorted(alloc.items())
            if n > 0
        ]
    )
    sample = pd.concat([scams, legit_sample]).sample(frac=1, random_state=seed)
    sample = sample.reset_index(drop=True)
    sample["sample_id"] = [f"S{i:03d}" for i in range(1, len(sample) + 1)]

    sheet = sample[["sample_id", "text"]].copy()
    sheet["label"] = ""
    sheet["notes"] = ""
    key = sample[["sample_id", "id", "source", "split"]].copy()
    key["gold_label"] = sample["label"].map({1: "scam", 0: "legitimate"})
    return sheet, key


def write_annotator_workbook(sheet: pd.DataFrame, path: Path) -> None:
    """Excel file with a label drop-down, wrapped text and an instructions tab."""
    from openpyxl.styles import Alignment, Font
    from openpyxl.worksheet.datavalidation import DataValidation

    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        sheet.to_excel(writer, sheet_name="Messages", index=False)
        pd.DataFrame({"Instructions": INSTRUCTIONS}).to_excel(
            writer, sheet_name="Instructions", index=False
        )
        ws = writer.sheets["Messages"]
        widths = {"A": 11, "B": 100, "C": 14, "D": 30}
        for col, width in widths.items():
            ws.column_dimensions[col].width = width
        for row in ws.iter_rows(min_row=2, max_col=4):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        for cell in ws[1]:
            cell.font = Font(bold=True)
        ws.freeze_panes = "A2"
        dv = DataValidation(
            type="list",
            formula1='"' + ",".join(LABEL_CHOICES) + '"',
            allow_blank=True,
            showErrorMessage=True,
            errorTitle="Invalid label",
            error="Choose scam, legitimate or exclude.",
        )
        ws.add_data_validation(dv)
        dv.add(f"C2:C{len(sheet) + 1}")
        writer.sheets["Instructions"].column_dimensions["A"].width = 90


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--n-legit", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--processed-dir", type=Path, default=PROCESSED_DIR)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args(argv)

    df = load_labelled(args.processed_dir)
    warning = corpus_size_warning(args.processed_dir, len(df))
    if warning:
        print(f"WARNING: {warning}\n")
    sheet, key = build_sample(df, n_legit=args.n_legit, seed=args.seed)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    sheet_path = args.out_dir / "annotation_sample.xlsx"
    key_path = args.out_dir / "annotation_key.csv"
    write_annotator_workbook(sheet, sheet_path)
    key.to_csv(key_path, index=False)

    print(f"Distinct labelled texts: {len(df)}")
    print(f"Sample: {len(key)} messages")
    print(key["gold_label"].value_counts().to_string())
    print("Legitimate messages by source:")
    print(key[key["gold_label"] == "legitimate"]["source"].value_counts().to_string())
    print(f"\nGive to the annotator: {sheet_path}  (with docs/ANNOTATION_GUIDE.md)")
    print(f"Keep private:          {key_path}")


if __name__ == "__main__":
    sys.exit(main())

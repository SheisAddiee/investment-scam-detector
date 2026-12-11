"""
Two-stage final assembly:

STAGE A (run first): identifies records collected AFTER the master
annotation file was built (new Telegram data, new Nairaland batch) and
exports them to a small CSV for a final quick annotation pass - same
process as before (fill in 'final_label' column, scam/legitimate/exclude).

NOTE: the dissertation corpus (778 cleaned messages, 63 scams) is built by
src/pipeline/build_corpus.py, which adds the length filter and the duplicate
and label-conflict removal that Stage B below does not do. Use build_corpus.py
for anything that has to match the reported results.

STAGE B (run after Stage A's output is labeled): merges everything -
the original 903 annotated records + the newly labeled ones - into one
final dataset, masks personal/contact details in the text (see
src.data.preprocess.mask_pii), then produces a stratified train/val/test split per
params.yaml's ratios, saved as parquet files ready for Colab.
"""

import json
import sys
from pathlib import Path

import pandas as pd

# Allow running as a plain script: `python src/pipeline/finalize_dataset.py ...`
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.data.preprocess import mask_pii  # noqa: E402


def stage_a_find_new_records(master_path: str, raw_dir: str, out_path: str):
    master = pd.read_excel(master_path)
    known_texts = set(master["text"].astype(str).str.strip())

    new_records = []
    record_id = int(master["id"].max()) + 1
    for jsonl_file in Path(raw_dir).glob("*.jsonl"):
        with jsonl_file.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                text = str(rec["text"]).strip()
                if text in known_texts:
                    continue
                new_records.append(
                    {
                        "id": record_id,
                        "source": rec["source"],
                        "suggested_label": "",
                        "final_label": "",
                        "text": text,
                        "url": rec["url"],
                    }
                )
                record_id += 1

    out_df = pd.DataFrame(new_records)
    out_df.to_excel(out_path, index=False)
    print(f"Found {len(out_df)} new, unannotated records -> {out_path}")
    print("Fill in 'final_label' (scam/legitimate/exclude) for each, then run Stage B.")


def stage_b_build_final_split(
    master_path: str,
    new_labeled_path: str,
    out_dir: str,
    train_ratio=0.7,
    val_ratio=0.15,
    seed=42,
):
    master = pd.read_excel(master_path)
    new_labeled = pd.read_excel(new_labeled_path)

    if "final_label" not in master.columns and "corrected_label" in master.columns:
        master["final_label"] = master["corrected_label"]

    combined = pd.concat(
        [
            master[["id", "source", "text", "url", "final_label"]],
            new_labeled[["id", "source", "text", "url", "final_label"]],
        ],
        ignore_index=True,
    )

    # Replace phone numbers, bank accounts, URLs, emails and @handles with
    # placeholder tokens ([PHONE], [ACCOUNT], [URL], [EMAIL], [USER]) so the
    # released splits hold no personal contact details and the model cannot
    # shortcut on specific numbers/links. The 'url' column is the record's
    # source link (provenance only, not a model input) and is kept as-is.
    combined["text"] = combined["text"].map(mask_pii)

    usable = combined[combined["final_label"].isin(["scam", "legitimate"])].copy()
    usable["label"] = (usable["final_label"] == "scam").astype(int)

    print(f"Total combined records: {len(combined)}")
    print(f"Usable for training (scam+legitimate): {len(usable)}")
    print(usable["final_label"].value_counts())

    from sklearn.model_selection import train_test_split

    def safe_stratified_split(df, train_size, seed):
        try:
            a, b = train_test_split(
                df, train_size=train_size, stratify=df["label"], random_state=seed
            )
        except ValueError:
            print(
                "  (too few minority-class examples to stratify this split - "
                "falling back to random split)"
            )
            a, b = train_test_split(df, train_size=train_size, random_state=seed)
        return a, b

    train_df, temp_df = safe_stratified_split(usable, train_ratio, seed)
    val_size_adjusted = val_ratio / (1 - train_ratio)
    val_df, test_df = safe_stratified_split(temp_df, val_size_adjusted, seed)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    train_df.to_parquet(out_dir / "train.parquet", index=False)
    val_df.to_parquet(out_dir / "val.parquet", index=False)
    test_df.to_parquet(out_dir / "test.parquet", index=False)

    print(
        f"\nSplit sizes: train={len(train_df)}, val={len(val_df)}, test={len(test_df)}"
    )
    print(f"Wrote train.parquet, val.parquet, test.parquet -> {out_dir}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print(
            "  Stage A: python finalize_dataset.py stage_a MASTER.xlsx RAW_DIR OUT.xlsx"
        )
        print(
            "  Stage B: python finalize_dataset.py stage_b MASTER.xlsx NEW_LABELED.xlsx OUT_DIR"
        )
        sys.exit(1)

    stage = sys.argv[1]
    if stage == "stage_a":
        stage_a_find_new_records(sys.argv[2], sys.argv[3], sys.argv[4])
    elif stage == "stage_b":
        stage_b_build_final_split(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        print("Unknown stage:", stage)

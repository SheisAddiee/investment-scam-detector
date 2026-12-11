"""
Downloads NaijaSenti-Twitter (Nigerian Pidgin split) and exports just the
raw tweet text as a plain .txt file - ready to feed into DAPT continued
pretraining alongside your own scraped unlabeled corpus.
"""

from pathlib import Path
from datasets import load_dataset

OUT_DIR = Path(__file__).resolve().parent
OUT_PATH = OUT_DIR / "naijasenti_pcm_text.txt"


def main():
    print("Downloading NaijaSenti-Twitter (Nigerian Pidgin split)...")
    # The dataset's loading script is no longer supported by `datasets` >= 4,
    # so read the Hub's auto-converted Parquet files for the "pcm" config.
    ds = load_dataset(
        "HausaNLP/NaijaSenti-Twitter",
        revision="refs/convert/parquet",
        data_dir="pcm",
    )

    count = 0
    with OUT_PATH.open("w", encoding="utf-8") as f:
        for split_name in ds.keys():
            for row in ds[split_name]:
                text = row.get("tweet") or row.get("text") or ""
                text = text.strip()
                if len(text) < 10:
                    continue
                f.write(text + "\n")
                count += 1

    print(f"Wrote {count} lines -> {OUT_PATH}")


if __name__ == "__main__":
    main()
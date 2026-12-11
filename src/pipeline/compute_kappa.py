"""
Computes inter-annotator agreement between the original labels and a second
annotator's labels on the blind sample from build_annotation_sample.py.

Reports, for the dissertation:
  - Cohen's kappa on the messages both annotators labelled scam/legitimate,
    with a 95% bootstrap interval and the Landis & Koch reading
  - raw percent agreement and the confusion table
  - kappa with 'exclude' kept as a third category (a stricter check)
  - agreement by source
and writes the disagreements to a CSV for adjudication.

Usage:
  python src/pipeline/compute_kappa.py ANNOTATED.xlsx
      [--key data/interim/annotation/annotation_key.csv]
      [--out-dir data/interim/annotation]

Note: the sample is enriched with scams (about 4 in 10, against about 1 in 11
in the full dataset). Kappa depends on prevalence, so report it as agreement
on this sample.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ANNOTATION_DIR = ROOT / "data" / "interim" / "annotation"
VALID = {"scam", "legitimate", "exclude"}
ALIASES = {"legit": "legitimate", "not scam": "legitimate", "excluded": "exclude"}


def cohen_kappa(a, b) -> float:
    """Cohen's kappa for two equal-length sequences of category labels."""
    a = np.asarray(a, dtype=object)
    b = np.asarray(b, dtype=object)
    if len(a) != len(b) or len(a) == 0:
        raise ValueError("need two non-empty sequences of equal length")
    cats = sorted(set(a) | set(b))
    p_obs = float(np.mean(a == b))
    p_exp = sum(float(np.mean(a == c)) * float(np.mean(b == c)) for c in cats)
    if p_exp == 1.0:
        return 1.0 if p_obs == 1.0 else 0.0
    return (p_obs - p_exp) / (1.0 - p_exp)


def bootstrap_kappa_ci(a, b, n_boot: int = 2000, seed: int = 0) -> tuple:
    """95% percentile interval for kappa, resampling messages."""
    a = np.asarray(a, dtype=object)
    b = np.asarray(b, dtype=object)
    rng = np.random.default_rng(seed)
    stats = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(a), len(a))
        stats.append(cohen_kappa(a[idx], b[idx]))
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return float(lo), float(hi)


def landis_koch(kappa: float) -> str:
    """Verbal strength of agreement (Landis & Koch, 1977)."""
    if kappa < 0:
        return "poor"
    for upper, word in [
        (0.20, "slight"),
        (0.40, "fair"),
        (0.60, "moderate"),
        (0.80, "substantial"),
    ]:
        if kappa <= upper:
            return word
    return "almost perfect"


def normalise_labels(series: pd.Series) -> pd.Series:
    s = series.fillna("").astype(str).str.strip().str.lower()
    return s.replace(ALIASES)


def load_annotations(annotated_path: Path, key_path: Path) -> pd.DataFrame:
    """Join the annotator's sheet to the private key; reject blank/invalid labels."""
    if annotated_path.suffix.lower() in {".xlsx", ".xls"}:
        ann = pd.read_excel(annotated_path, sheet_name="Messages")
    else:
        ann = pd.read_csv(annotated_path)
    key = pd.read_csv(key_path)
    missing_cols = {"sample_id", "label"} - set(ann.columns)
    if missing_cols:
        raise ValueError(f"annotated file is missing columns: {sorted(missing_cols)}")

    ann = ann.assign(annotator_label=normalise_labels(ann["label"]))
    keep = ["sample_id", "annotator_label"] + [c for c in ("notes", "text") if c in ann]
    df = key.merge(ann[keep], on="sample_id", how="left", validate="one_to_one")
    blank = df["annotator_label"].isna() | (df["annotator_label"] == "")
    invalid = ~blank & ~df["annotator_label"].isin(VALID)
    problems = []
    if blank.any():
        problems.append(
            f"{int(blank.sum())} unlabelled: {df.loc[blank, 'sample_id'].tolist()}"
        )
    if invalid.any():
        bad = df.loc[invalid, ["sample_id", "annotator_label"]].values.tolist()
        problems.append(f"{int(invalid.sum())} invalid labels: {bad}")
    if problems:
        raise ValueError("fix the annotated file first: " + "; ".join(problems))
    return df


def agreement_report(df: pd.DataFrame, n_boot: int = 2000) -> dict:
    gold = df["gold_label"].to_numpy(dtype=object)
    ann = df["annotator_label"].to_numpy(dtype=object)
    binary = df["annotator_label"] != "exclude"
    g2, a2 = gold[binary.to_numpy()], ann[binary.to_numpy()]

    kappa = cohen_kappa(g2, a2)
    lo, hi = bootstrap_kappa_ci(g2, a2, n_boot=n_boot)
    confusion = pd.crosstab(
        df["gold_label"],
        df["annotator_label"],
        rownames=["original"],
        colnames=["annotator"],
    )
    by_source = {
        src: {
            "n": int(len(g)),
            "percent_agreement": round(
                float((g.gold_label == g.annotator_label).mean()), 3
            ),
        }
        for src, g in df[binary].groupby("source")
    }
    return {
        "sample_size": int(len(df)),
        "sample_scams_original": int((gold == "scam").sum()),
        "annotator_excluded": int((~binary).sum()),
        "binary": {
            "n": int(binary.sum()),
            "cohen_kappa": round(kappa, 3),
            "kappa_ci95": [round(lo, 3), round(hi, 3)],
            "strength": landis_koch(kappa),
            "percent_agreement": round(float(np.mean(g2 == a2)), 3),
            "disagreements": int((g2 != a2).sum()),
        },
        "with_exclude_as_category": {
            "n": int(len(df)),
            "cohen_kappa": round(cohen_kappa(gold, ann), 3),
            "percent_agreement": round(float(np.mean(gold == ann)), 3),
        },
        "confusion": {
            str(r): {str(c): int(v) for c, v in row.items()}
            for r, row in confusion.iterrows()
        },
        "agreement_by_source": by_source,
        "note": "Sample enriched with scams; kappa depends on prevalence.",
    }


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(
        description="Cohen's kappa for the second annotation."
    )
    parser.add_argument("annotated", type=Path, help="the annotator's returned file")
    parser.add_argument(
        "--key", type=Path, default=ANNOTATION_DIR / "annotation_key.csv"
    )
    parser.add_argument("--out-dir", type=Path, default=ANNOTATION_DIR)
    args = parser.parse_args(argv)

    df = load_annotations(args.annotated, args.key)
    report = agreement_report(df)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "kappa_results.json").write_text(json.dumps(report, indent=1))
    cols = ["sample_id", "id", "source", "gold_label", "annotator_label"]
    cols += [c for c in ("notes", "text") if c in df]
    df[df["gold_label"] != df["annotator_label"]][cols].to_csv(
        args.out_dir / "disagreements.csv", index=False
    )

    b = report["binary"]
    print(
        f"Messages: {report['sample_size']}  (annotator excluded {report['annotator_excluded']})"
    )
    print(
        f"Cohen's kappa: {b['cohen_kappa']:.3f}  95% CI {b['kappa_ci95'][0]:.3f} to "
        f"{b['kappa_ci95'][1]:.3f}  ({b['strength']} agreement)"
    )
    print(
        f"Percent agreement: {b['percent_agreement']:.1%}  ({b['disagreements']} disagreements)"
    )
    print("Confusion (rows = original, columns = second annotator):")
    print(pd.DataFrame(report["confusion"]).T.fillna(0).astype(int).to_string())
    print(f"\nWrote {args.out_dir / 'kappa_results.json'} and disagreements.csv")


if __name__ == "__main__":
    sys.exit(main())

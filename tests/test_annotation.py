import json

import pandas as pd
import pytest

from src.pipeline.build_annotation_sample import (
    build_sample,
    proportional_allocation,
    write_annotator_workbook,
)
from src.pipeline.compute_kappa import (
    agreement_report,
    cohen_kappa,
    landis_koch,
    load_annotations,
)
from src.pipeline.compute_kappa import main as kappa_main


def make_dataset(n_scam=20, n_legit=80):
    sources = ["legitimate_fintech", "telegram", "nairaland", "dubawa"]
    rows = [
        {"id": i, "source": sources[i % 4], "text": f"scam message {i}", "label": 1}
        for i in range(n_scam)
    ]
    rows += [
        {
            "id": 1000 + i,
            "source": sources[i % 4],
            "text": f"normal message {i}",
            "label": 0,
        }
        for i in range(n_legit)
    ]
    return pd.DataFrame(rows).assign(split="train")


# ---------- Cohen's kappa ----------


def test_kappa_perfect_agreement():
    assert cohen_kappa(["a", "b", "a"], ["a", "b", "a"]) == 1.0


def test_kappa_textbook_example():
    # 2x2 table: both yes 20, A yes/B no 5, A no/B yes 10, both no 15 -> kappa 0.4
    a = ["y"] * 20 + ["y"] * 5 + ["n"] * 10 + ["n"] * 15
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    assert cohen_kappa(a, b) == pytest.approx(0.4)


def test_kappa_chance_level_is_zero():
    a = ["y", "y", "n", "n"]
    b = ["y", "n", "y", "n"]
    assert cohen_kappa(a, b) == pytest.approx(0.0)


def test_kappa_rejects_bad_input():
    with pytest.raises(ValueError):
        cohen_kappa(["a"], ["a", "b"])


@pytest.mark.parametrize(
    "k, word",
    [
        (-0.1, "poor"),
        (0.1, "slight"),
        (0.5, "moderate"),
        (0.7, "substantial"),
        (0.9, "almost perfect"),
    ],
)
def test_landis_koch(k, word):
    assert landis_koch(k) == word


# ---------- blind sample ----------


def test_proportional_allocation_sums_to_total():
    counts = pd.Series({"a": 50, "b": 30, "c": 20})
    alloc = proportional_allocation(counts, 10)
    assert sum(alloc.values()) == 10
    assert alloc == {"a": 5, "b": 3, "c": 2}


def test_sample_has_all_scams_and_is_blind():
    df = make_dataset()
    sheet, key = build_sample(df, n_legit=40, seed=1)
    assert len(sheet) == len(key) == 60
    assert (key.gold_label == "scam").sum() == 20
    assert set(sheet.columns) == {"sample_id", "text", "label", "notes"}
    assert (sheet.label == "").all()
    assert (
        sheet.sample_id.is_unique and key.sample_id.tolist() == sheet.sample_id.tolist()
    )
    # shuffled: scams are not all at the top
    assert key.gold_label.head(20).tolist() != ["scam"] * 20


def test_sample_is_reproducible():
    df = make_dataset()
    k1 = build_sample(df, n_legit=40, seed=7)[1]
    k2 = build_sample(df, n_legit=40, seed=7)[1]
    pd.testing.assert_frame_equal(k1, k2)


# ---------- end to end ----------


def test_round_trip_through_excel(tmp_path):
    sheet, key = build_sample(make_dataset(), n_legit=40, seed=3)
    # the second annotator agrees except on two messages and excludes one
    labels = key.gold_label.tolist()
    labels[0] = "legitimate" if labels[0] == "scam" else "scam"
    labels[1] = "legitimate" if labels[1] == "scam" else "scam"
    labels[2] = "exclude"
    sheet["label"] = labels
    sheet.loc[3, "label"] = "  Legit "  # alias and stray spaces are accepted
    labels[3] = "legitimate"

    xlsx, key_csv = tmp_path / "returned.xlsx", tmp_path / "key.csv"
    write_annotator_workbook(sheet, xlsx)
    key.to_csv(key_csv, index=False)

    df = load_annotations(xlsx, key_csv)
    report = agreement_report(df, n_boot=200)
    assert report["sample_size"] == 60
    assert report["annotator_excluded"] == 1
    assert report["binary"]["n"] == 59
    expected_disagree = sum(
        g != a for g, a in zip(key.gold_label, labels) if a != "exclude"
    )
    assert report["binary"]["disagreements"] == expected_disagree
    lo, hi = report["binary"]["kappa_ci95"]
    assert lo <= report["binary"]["cohen_kappa"] <= hi

    kappa_main([str(xlsx), "--key", str(key_csv), "--out-dir", str(tmp_path)])
    saved = json.loads((tmp_path / "kappa_results.json").read_text())
    assert saved["binary"]["cohen_kappa"] == report["binary"]["cohen_kappa"]
    assert (tmp_path / "disagreements.csv").exists()


def test_blank_labels_are_rejected(tmp_path):
    sheet, key = build_sample(make_dataset(), n_legit=40, seed=3)
    sheet["label"] = key.gold_label.tolist()
    sheet.loc[5, "label"] = ""
    sheet.loc[6, "label"] = "maybe"
    sheet.to_csv(tmp_path / "returned.csv", index=False)
    key.to_csv(tmp_path / "key.csv", index=False)
    with pytest.raises(ValueError, match="1 unlabelled.*1 invalid"):
        load_annotations(tmp_path / "returned.csv", tmp_path / "key.csv")

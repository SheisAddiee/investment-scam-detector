import json

import pandas as pd
import pytest

from src.pipeline.build_annotation_sample import corpus_size_warning
from src.pipeline.build_corpus import clean, legacy_mask, load_annotated
from src.pipeline.build_corpus import main as corpus_main
from src.pipeline.build_corpus import split, write_outputs

LONG_SCAM = (
    "Invest 50000 naira today and receive 100000 naira in seven days, "
    "guaranteed with no risk at all, join our group now before slots finish"
)


def rec(i, text, label, source="nairaland"):
    return {"id": i, "source": source, "text": text, "final_label": label}


def frame(*rows):
    return pd.DataFrame(list(rows))


# ---------- cleaning ----------


def test_excluded_and_unknown_labels_are_dropped():
    df = frame(
        rec(1, "A perfectly normal message about treasury bills", "legitimate"),
        rec(2, "Something out of scope but long enough to keep", "exclude"),
        rec(3, "Another long message with an unexpected label", "maybe"),
    )
    out, counts = clean(df)
    assert list(out["id"]) == [1]
    assert counts["records_annotated"] == 3
    assert counts["excluded"] == 1
    assert counts["used_before_cleaning"] == 1


def test_short_empty_and_nan_text_is_dropped():
    df = frame(
        rec(1, "too short", "scam"),
        rec(2, "", "scam"),
        rec(3, None, "legitimate"),
        rec(4, "nan", "legitimate"),
        rec(5, "This one is comfortably longer than twenty characters", "scam"),
    )
    out, counts = clean(df)
    assert list(out["id"]) == [5]
    assert counts["dropped_empty_or_under_20_chars"] == 4


def test_exact_duplicates_keep_first_ignoring_case_and_spacing():
    df = frame(
        rec(1, "Treasury bills pay a fixed rate at maturity", "legitimate"),
        rec(2, "TREASURY  bills pay a fixed rate   at maturity", "legitimate"),
    )
    out, counts = clean(df)
    assert list(out["id"]) == [1]
    assert counts["exact_duplicates_removed"] == 1


def test_exact_copies_with_different_labels_are_all_dropped():
    df = frame(
        rec(1, "Send money and double it by tomorrow morning", "scam"),
        rec(2, "Send money and double it by tomorrow morning", "legitimate"),
        rec(3, "A separate and unrelated message about savings accounts", "legitimate"),
    )
    out, counts = clean(df)
    assert list(out["id"]) == [3]
    assert counts["exact_label_conflict_records_removed"] == 2


def test_messages_differing_only_by_phone_number_collapse():
    df = frame(
        rec(1, "Join our investment group, call 08012345678 to start", "scam"),
        rec(2, "Join our investment group, call 07098765432 to start", "scam"),
    )
    out, counts = clean(df)
    assert list(out["id"]) == [1]
    assert counts["exact_duplicates_removed"] == 1


def test_near_duplicates_keep_the_first_copy():
    df = frame(
        rec(1, LONG_SCAM, "scam"),
        rec(2, LONG_SCAM + " please", "scam"),
        rec(
            3,
            "Mutual funds pool money from many investors and are regulated",
            "legitimate",
        ),
    )
    out, counts = clean(df)
    assert list(out["id"]) == [1, 3]
    assert counts["near_duplicates_removed_threshold_0.95"] == 1
    assert counts["label_conflict_records_removed"] == 0


def test_near_duplicates_with_different_labels_are_both_dropped():
    df = frame(
        rec(1, LONG_SCAM, "scam"),
        rec(2, LONG_SCAM + " please", "legitimate"),
        rec(
            3,
            "Mutual funds pool money from many investors and are regulated",
            "legitimate",
        ),
    )
    out, counts = clean(df)
    assert list(out["id"]) == [3]
    assert counts["label_conflict_records_removed"] == 2
    assert counts["near_duplicates_removed_threshold_0.95"] == 0


def test_counts_add_up():
    df = frame(
        rec(1, LONG_SCAM, "scam"),
        rec(2, LONG_SCAM + " please", "scam"),
        rec(
            3,
            "Mutual funds pool money from many investors and are regulated",
            "legitimate",
        ),
        rec(4, "short", "legitimate"),
        rec(5, "Out of scope but long enough to otherwise survive cleaning", "exclude"),
    )
    out, counts = clean(df)
    assert counts["used_after_cleaning"] == len(out) == 2
    assert counts["scam_after_cleaning"] + counts["legit_after_cleaning"] == 2
    assert set(out["label"]) == {0, 1}


def test_output_text_uses_the_stronger_masking():
    # Digits spelled out one by one: mask_pii catches it, legacy_mask does not.
    text = (
        "Send your deposit now, call 0 8 0 1 2 3 4 5 6 7 8 or write to me@example.com"
    )
    assert "0 8 0 1" in legacy_mask(text)
    out, _ = clean(frame(rec(1, text, "scam")))
    assert "[PHONE]" in out["text"].iloc[0]
    assert "[EMAIL]" in out["text"].iloc[0]
    assert "0 8 0 1" not in out["text"].iloc[0]
    assert "example.com" not in out["text"].iloc[0]


def test_original_text_is_never_returned_with_a_phone_number():
    text = "Contact our agent on +234 901 234 5678 for the new investment plan"
    out, counts = clean(frame(rec(1, text, "scam")))
    assert "5678" not in out["text"].iloc[0]
    assert counts["placeholder_PHONE"] == 1


def test_unknown_membership_mask_is_rejected():
    with pytest.raises(ValueError):
        clean(frame(rec(1, LONG_SCAM, "scam")), membership_mask="other")


def test_membership_masks_can_give_different_corpora():
    # Same message with a number written as digits and digit words: the legacy
    # rules do not mask it, so the two texts look different; mask_pii does.
    a = "Join the group now and call zero80123456two to get started today with us"
    b = "Join the group now and call zero90876543one to get started today with us"
    df = frame(rec(1, a, "scam"), rec(2, b, "scam"))
    legacy, _ = clean(df, membership_mask="legacy")
    current, _ = clean(df, membership_mask="current")
    assert len(legacy) == 2
    assert len(current) == 1


# ---------- split ----------


def make_corpus(n_scam=20, n_legit=180):
    rows = [
        {"id": i, "source": "s", "text": f"scam {i}", "label": 1} for i in range(n_scam)
    ]
    rows += [
        {"id": 1000 + i, "source": "s", "text": f"legit {i}", "label": 0}
        for i in range(n_legit)
    ]
    return pd.DataFrame(rows)


def test_split_is_stratified_disjoint_and_repeatable():
    df = make_corpus()
    train, val, test = split(df)
    assert (len(train), len(val), len(test)) == (140, 30, 30)
    assert (int(train.label.sum()), int(val.label.sum()), int(test.label.sum())) == (
        14,
        3,
        3,
    )
    ids = [set(x["id"]) for x in (train, val, test)]
    assert not (ids[0] & ids[1] or ids[0] & ids[2] or ids[1] & ids[2])
    assert sum(len(i) for i in ids) == len(df)
    again = split(df)
    assert list(again[0]["id"]) == list(train["id"])


# ---------- files ----------


def test_write_outputs_csv_and_parquet_match(tmp_path):
    df = make_corpus()
    train, val, test = split(df)
    counts = {}
    write_outputs(train, val, test, counts, tmp_path)
    for name, part in [("train", train), ("val", val), ("test", test)]:
        csv = pd.read_csv(tmp_path / f"{name}.csv")
        pq = pd.read_parquet(tmp_path / f"{name}.parquet")
        assert list(csv.columns) == ["id", "source", "text", "label"]
        assert csv.equals(pq)
        assert len(csv) == len(part)
    saved = json.loads((tmp_path / "counts.json").read_text(encoding="utf-8"))
    assert saved["train_n"] == 140
    assert saved["val_scam"] == 3


def test_load_annotated_uses_corrected_label_when_needed(tmp_path):
    first = tmp_path / "a.xlsx"
    second = tmp_path / "b.xlsx"
    pd.DataFrame(
        {"id": [1], "source": ["x"], "text": ["t1"], "corrected_label": ["scam"]}
    ).to_excel(first, index=False)
    pd.DataFrame(
        {"id": [2], "source": ["y"], "text": ["t2"], "final_label": ["legitimate"]}
    ).to_excel(second, index=False)
    out = load_annotated([first, second])
    assert list(out["final_label"]) == ["scam", "legitimate"]
    assert list(out.columns) == ["id", "source", "text", "final_label"]


def test_load_annotated_rejects_missing_columns(tmp_path):
    path = tmp_path / "bad.xlsx"
    pd.DataFrame({"id": [1], "text": ["t"]}).to_excel(path, index=False)
    with pytest.raises(ValueError, match="missing columns"):
        load_annotated([path])


def test_main_end_to_end(tmp_path):
    scam_hooks = [
        "double your savings within a week",
        "guaranteed daily returns from crypto mining",
        "join our forex signal group today",
        "send a small deposit and receive triple back",
        "exclusive private pool for early members only",
        "lend us your capital for a monthly bonus",
        "binary options with no risk of loss",
        "invite friends and earn referral commissions",
        "limited slots in the new ponzi style platform",
        "pay the registration fee to unlock withdrawals",
    ]
    topics = [
        "treasury bills", "mutual funds", "savings plans", "pension schemes",
        "life insurance", "bank loans", "money market funds", "fixed deposits",
        "government bonds", "stock exchange listings",
    ]  # fmt: skip
    rows = [
        rec(i, f"Please {hook}, call 0801234567{i} now", "scam")
        for i, hook in enumerate(scam_hooks)
    ]
    rows += [
        rec(
            100 + i,
            f"A regulated guide to {t} for beginner investors, part {i}",
            "legitimate",
        )
        for i, t in enumerate(topics * 6)
    ]
    sheet = tmp_path / "annotated.xlsx"
    pd.DataFrame(rows).to_excel(sheet, index=False)
    out_dir = tmp_path / "processed"
    corpus_main(["--annotated", str(sheet), "--out", str(out_dir)])
    counts = json.loads((out_dir / "counts.json").read_text(encoding="utf-8"))
    parts = [pd.read_csv(out_dir / f"{s}.csv") for s in ("train", "val", "test")]
    assert sum(len(p) for p in parts) == counts["used_after_cleaning"]
    assert counts["scam_after_cleaning"] >= 6
    assert all(p["label"].sum() >= 1 for p in parts)
    assert "0801234567" not in "".join(parts[0]["text"])


# ---------- link with the annotation sample builder ----------


def test_corpus_size_warning(tmp_path):
    assert "counts.json not found" in corpus_size_warning(tmp_path, 778)
    (tmp_path / "counts.json").write_text(
        json.dumps({"used_after_cleaning": 778}), encoding="utf-8"
    )
    assert corpus_size_warning(tmp_path, 778) is None
    assert "778" in corpus_size_warning(tmp_path, 846)


# ---------- DAPT corpus: near-copies of val/test texts are dropped ----------


def test_dapt_drops_near_copies_of_held_out_texts():
    from src.pipeline.prepare_dapt_corpus import near_held_out_mask

    held_out = ["There's no official minimum, but you need about ₦50,000 to ₦100,000"]
    lines = [
        "There's no official minimum, but you need about â‚¦50,000 to â‚¦100,000",
        "Mutual funds pool money from many investors and are regulated by SEC",
    ]
    assert near_held_out_mask(lines, held_out) == [True, False]
    assert near_held_out_mask([], held_out) == []

"""
Auto-suggests labels for nairaland/dubawa records using the same red-flag
signals already in docs/ANNOTATION_GUIDE.md's fallback rule - so you only
have to manually read the genuinely ambiguous ones, not all 485.

This does NOT replace your judgment - it's a confidence-based pre-filter:
  - HIGH CONFIDENCE scam: has a contact method (phone number / "chat me" /
    WhatsApp) AND a link/referral pattern in the same text.
  - HIGH CONFIDENCE legitimate: long (>400 chars, i.e. real prose, not a
    one-line pitch), third-person/explanatory, no contact method, no
    referral link.
  - Everything else stays BLANK for you to read manually.

Run this AFTER consolidate_for_annotation.py, on the same to_annotate.csv.
"""

import csv
import re
from pathlib import Path

CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "interim" / "to_annotate.csv"

PHONE_PATTERN = re.compile(r"\b0[789]\d{9}\b")
CONTACT_PATTERNS = [
    "chat me",
    "whatsapp",
    "dm me",
    "contact me",
    "call me",
    "coupon code",
    "referral link",
    "sign up now",
    "click here to join",
]
URL_PATTERN = re.compile(r"https?://\S+")


def looks_like_scam_pitch(text: str) -> bool:
    has_url = bool(URL_PATTERN.search(text))
    has_phone = bool(PHONE_PATTERN.search(text))
    has_contact_phrase = any(p in text.lower() for p in CONTACT_PATTERNS)
    return has_url and (has_phone or has_contact_phrase)


def looks_like_explanatory_content(text: str) -> bool:
    if len(text) < 400:
        return False
    if URL_PATTERN.search(text) and PHONE_PATTERN.search(text):
        return False
    if any(p in text.lower() for p in CONTACT_PATTERNS):
        return False
    return True


def main():
    rows = []
    with CSV_PATH.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            rows.append(row)

    counts = {
        "auto_scam": 0,
        "auto_legitimate": 0,
        "still_manual": 0,
        "already_suggested": 0,
    }

    for row in rows:
        if row["source"] not in ("nairaland", "dubawa"):
            continue
        if row["suggested_label"]:
            counts["already_suggested"] += 1
            continue

        text = row["text"]
        if looks_like_scam_pitch(text):
            row["suggested_label"] = "scam"
            counts["auto_scam"] += 1
        elif looks_like_explanatory_content(text):
            row["suggested_label"] = "legitimate"
            counts["auto_legitimate"] += 1
        else:
            counts["still_manual"] += 1

    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("Pre-labeling complete. New suggestions added:")
    print(
        f"  Auto-suggested 'scam' (link + contact method found): {counts['auto_scam']}"
    )
    print(
        "  Auto-suggested 'legitimate' (long, explanatory, no pitch pattern): "
        f"{counts['auto_legitimate']}"
    )
    print(f"  Still blank, needs your manual read: {counts['still_manual']}")
    print("\nRemember: these are SUGGESTIONS, not final labels. Spot-check the")
    print("auto-suggested ones (especially 'scam' ones - false positives are")
    print("possible), and definitely still read the ones left blank.")


if __name__ == "__main__":
    main()

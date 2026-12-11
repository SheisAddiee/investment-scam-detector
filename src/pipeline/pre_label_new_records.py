"""
Applies the same red-flag heuristics from earlier to the 394 new unlabeled
records, filling in 'final_label' where confident and leaving genuinely
ambiguous ones blank for manual review.
"""

import re

import pandas as pd

PHONE_PATTERN = re.compile(r"\b0[789]\d{9}\b|\+234\d{10}")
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
    "academy",
    "guide you",
    "mentor",
    "guarantee",
    "financial freedom",
    "trust me",
    "service charge",
]
URL_PATTERN = re.compile(r"https?://\S+|t\s*\.\s*me\S*")

BOILERPLATE_PHRASES = [
    "leave a reply",
    "cancel reply",
    "save my name, email",
    "your email address will not be published",
]


def looks_like_scam_pitch(text: str) -> bool:
    text_l = str(text).lower()
    has_url = bool(URL_PATTERN.search(text))
    has_phone = bool(PHONE_PATTERN.search(text))
    has_contact_phrase = any(p in text_l for p in CONTACT_PATTERNS)
    return has_url and (has_phone or has_contact_phrase)


def looks_like_boilerplate_or_offtopic(text: str) -> bool:
    text_l = str(text).lower()
    if len(str(text)) < 25:
        return True
    if any(p in text_l for p in BOILERPLATE_PHRASES):
        return True
    return False


def looks_like_explanatory_content(text: str) -> bool:
    if len(str(text)) < 300:
        return False
    if URL_PATTERN.search(text) and PHONE_PATTERN.search(text):
        return False
    if any(p in str(text).lower() for p in CONTACT_PATTERNS):
        return False
    return True


def main(in_path: str):
    df = pd.read_excel(in_path)
    counts = {
        "auto_scam": 0,
        "auto_exclude": 0,
        "auto_legitimate": 0,
        "still_manual": 0,
    }

    for idx, row in df.iterrows():
        text = row["text"]
        if looks_like_boilerplate_or_offtopic(text):
            df.at[idx, "final_label"] = "exclude"
            counts["auto_exclude"] += 1
        elif looks_like_scam_pitch(text):
            df.at[idx, "final_label"] = "scam"
            counts["auto_scam"] += 1
        elif looks_like_explanatory_content(text):
            df.at[idx, "final_label"] = "legitimate"
            counts["auto_legitimate"] += 1
        else:
            counts["still_manual"] += 1

    df.to_excel(in_path, index=False)
    print("Pre-labeling complete:")
    print(f"  Auto-labeled scam:       {counts['auto_scam']}")
    print(f"  Auto-labeled legitimate: {counts['auto_legitimate']}")
    print(f"  Auto-labeled exclude:    {counts['auto_exclude']}")
    print(f"  Still blank (manual review needed): {counts['still_manual']}")
    print(f"\nSaved back to: {in_path}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print(
            "Usage: python pre_label_new_records.py path/to/new_records_to_label.xlsx"
        )
        sys.exit(1)
    main(sys.argv[1])

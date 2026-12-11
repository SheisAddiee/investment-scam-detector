"""Text cleaning and dataset construction for the investment-scam classifier."""

import re

# Placeholder tokens that replace personal / contact information.
EMAIL_TOKEN = "[EMAIL]"
URL_TOKEN = "[URL]"
PHONE_TOKEN = "[PHONE]"
ACCOUNT_TOKEN = "[ACCOUNT]"
USER_TOKEN = "[USER]"

EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# Full URLs (incl. scraped Telegram links such as "https:///SomeBot?start=1"),
# www-links and bare domains with a common TLD ("zarfund.com", "t.me/xyz").
# A URL body; must not end in sentence punctuation ("see bit.ly/x." keeps the ".").
_URL_BODY = r"(?:[^\s<>\"'()\[\]]*[^\s<>\"'()\[\].,;:!?*])?"
URL_PATTERN = re.compile(
    r"(?:https?://|www\.)"
    + _URL_BODY
    + r"|\b(?:[a-z0-9-]+\.)+(?:com|ng|org|net|io|xyz|biz|info|me|ly|co|africa|news|app|finance|con)"
    r"\b(?:/" + _URL_BODY + r")?",
    re.IGNORECASE,
)

# Boundaries: no digit (or "digit." for decimals) directly before/after,
# but a sentence-ending full stop after a number is fine.
PHONE_PATTERNS = [
    # Digits spelled out one by one to dodge filters: "0 8 0 1 2 3 4 5 6 7 8",
    # "+1 5 5 5 0 1 0 0 1 2 3", "2 3 4  8 1 3 ..."
    re.compile(r"\+?(?<!\d)(?<!\d\.)\d(?:\s{1,2}\d){9,13}(?!\.?\d)"),
    # International: "+234 901 234 5678", "+234.08012345678", "+44 7700 900123"
    re.compile(r"\+\d{1,3}(?:[\s.\-]?\(?\d\)?){7,12}(?!\d)"),
    # Nigerian 234 prefix without "+": "2348012345678"
    re.compile(r"(?<!\d)(?<!\d\.)234[\s\-]?[789][01]\d(?:[\s\-]?\d){7}(?!\.?\d)"),
    # Nigerian local: "08012345678", "0801 234 5678", "0809-876-5432"
    re.compile(r"(?<!\d)(?<!\d\.)0[789][01]\d(?:[\s\-]?\d){7}(?!\.?\d)"),
]

# Phone numbers partly spelled in words to dodge filters: "zero801234567two".
# A run of digits and digit words; masked only if it holds 10+ digit
# positions, at least one digit word and at least 7 numerals (so ordinary
# prose like "one or two" is untouched).
_DIGIT_WORDS = "zero|oh|one|two|three|four|five|six|seven|eight|nine"
_MIXED_PHONE_CANDIDATE = re.compile(
    r"(?i)(?<![\w.])(?:(?:" + _DIGIT_WORDS + r"|\d)[\s\-]?){10,15}(?![\w.]*\d)"
)


def _mask_mixed_phone(match):
    s = match.group(0)
    if re.search("(?i)" + _DIGIT_WORDS, s) and len(re.findall(r"\d", s)) >= 7:
        trailing = s[len(s.rstrip()) :]
        return PHONE_TOKEN + trailing
    return s


# Nigerian bank account numbers (NUBAN) are exactly 10 digits.
ACCOUNT_PATTERN = re.compile(r"(?<!\d)(?<!\d[.,])\d{10}(?![.,]?\d)")

# Social-media handles: "@EFCC", "@some_user"
USER_PATTERN = re.compile(r"(?<![\w@])@\w+")


def mask_pii(text):
    """Replace emails, URLs, phone numbers, bank account numbers and @handles
    with placeholder tokens. Non-string values (e.g. NaN) are returned as-is.

    Order matters: emails before URLs/handles (so "a@b.com" becomes one
    [EMAIL]), and URLs before numbers (so IDs inside links are not
    mistaken for phone or account numbers).
    """
    if not isinstance(text, str):
        return text
    text = EMAIL_PATTERN.sub(EMAIL_TOKEN, text)
    text = URL_PATTERN.sub(URL_TOKEN, text)
    for pattern in PHONE_PATTERNS:
        text = pattern.sub(PHONE_TOKEN, text)
    text = _MIXED_PHONE_CANDIDATE.sub(_mask_mixed_phone, text)
    text = ACCOUNT_PATTERN.sub(ACCOUNT_TOKEN, text)
    text = USER_PATTERN.sub(USER_TOKEN, text)
    return text


def clean_text(text: str) -> str:
    """Basic normalization — expand as real preprocessing requirements emerge."""
    return text.strip()

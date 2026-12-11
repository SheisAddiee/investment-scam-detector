import math

import pytest

from src.data.preprocess import clean_text, mask_pii


def test_clean_text_strips_whitespace():
    assert clean_text("  hello  ") == "hello"


@pytest.mark.parametrize(
    "text, expected",
    [
        # Nigerian local numbers, plain and grouped
        ("call 08012345678 now", "call [PHONE] now"),
        ("call 0801 234 5678 (whatsapp)", "call [PHONE] (whatsapp)"),
        ("call 0809-876-5432", "call [PHONE]"),
        # International formats
        ("+234 901 234 5678 or +44 7700 900123", "[PHONE] or [PHONE]"),
        ("+234.08012345678", "[PHONE]"),
        ("+2348012345678", "[PHONE]"),
        ("2348012345678", "[PHONE]"),
        # Digits spaced out to dodge filters
        ("0 8 0 1 2 3 4 5 6 7 8", "[PHONE]"),
        ("WHAT'S APP  +1 5 5 5 0 1 0 0 1 2 3 )", "WHAT'S APP  [PHONE] )"),
        ("2 3 4  8 0 1 2 3 4 5 6 7 8", "[PHONE]"),
        # Partly spelled in words
        ("WhatsApp via zero801234567two", "WhatsApp via [PHONE]"),
        ("call zero eight zero 1234 5678 now", "call [PHONE] now"),
        # Number at the end of a sentence keeps its full stop
        ("(whatsapp), 08098765432. Bank", "(whatsapp), [PHONE]. Bank"),
    ],
)
def test_mask_phone_numbers(text, expected):
    assert mask_pii(text) == expected


def test_mask_bank_account_number():
    assert (
        mask_pii("account number:0123456789 First bank")
        == "account number:[ACCOUNT] First bank"
    )
    assert (
        mask_pii("Account number 1234567890(first bank)")
        == "Account number [ACCOUNT](first bank)"
    )
    assert mask_pii("paid to 9876543210.") == "paid to [ACCOUNT]."


def test_mask_urls():
    assert mask_pii("see https://bit.ly/abc123.") == "see [URL]."
    assert (
        mask_pii("[Exchange](https://example-exchange.com/ref/abc)")
        == "[Exchange]([URL])"
    )
    assert mask_pii("visit www.resell.biz today") == "visit [URL] today"
    assert mask_pii("(zarfund.com): a ponzi") == "([URL]): a ponzi"
    assert mask_pii("https:///Example_bot?start=123456789 Hi") == "[URL] Hi"


def test_mask_emails_and_handles():
    assert mask_pii("mail someone@example.com") == "mail [EMAIL]"
    assert mask_pii("cc @EFCC, @some_user") == "cc [USER], [USER]"


@pytest.mark.parametrize(
    "text",
    [
        "price 0.0000029 ETH",
        "0.0000000000029",
        "on 2026-08-18",
        "1000naira for 1000000000000",
        "sum of #150,000",
        "1647721.478487",
        "one or two people, maybe three",
        "I have one 2 3 four tokens",
    ],
)
def test_does_not_mask_ordinary_numbers(text):
    assert mask_pii(text) == text


def test_non_string_passthrough():
    assert math.isnan(mask_pii(float("nan")))
    assert mask_pii(None) is None

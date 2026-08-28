from src.data.preprocess import clean_text


def test_clean_text_strips_whitespace():
    assert clean_text("  hello  ") == "hello"

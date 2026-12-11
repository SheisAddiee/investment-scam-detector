"""
CBN - Fraud and Scam Awareness
https://www.cbn.gov.ng/supervision/cpdfraudandscam.html

Verified against the live page content. This is a single static educational
page, NOT a table or list of named entities like SEC's page - it describes
5 categories of scam/fraud (Phishing, Online Shopping, Investment, Identity
Theft, Social Engineering), each with a description and "How to Protect
Yourself" tips.
"""

from urllib.request import Request, urlopen

try:
    from bs4 import BeautifulSoup  # pyright: ignore[reportMissingImports]
except ImportError as e:
    raise ImportError(
        "bs4 library is required. Install it with: pip install beautifulsoup4"
    ) from e

from _base import DEFAULT_HEADERS, make_record, save_records

URL = "https://www.cbn.gov.ng/supervision/cpdfraudandscam.html"
SOURCE_NAME = "cbn_nigeria"

KNOWN_CATEGORIES = [
    "Phishing Scams",
    "Online Shopping Scams",
    "Investment Scams",
    "Identity Theft",
    "Social Engineering Scams",
]


def scrape() -> list[dict]:
    req = Request(URL, headers=DEFAULT_HEADERS)
    with urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", errors="replace")
    soup = BeautifulSoup(html, "html.parser")

    records = []
    full_text = soup.get_text(separator="\n", strip=True)
    lines = [ln for ln in full_text.split("\n") if ln.strip()]

    for i, line in enumerate(lines):
        matched_category = next((c for c in KNOWN_CATEGORIES if c in line), None)
        if not matched_category:
            continue
        collected = []
        for follow_line in lines[i + 1 : i + 8]:
            if any(c in follow_line for c in KNOWN_CATEGORIES):
                break
            collected.append(follow_line)
        text = f"{matched_category}: " + " ".join(collected)
        records.append(
            make_record(
                text=text,
                source=SOURCE_NAME,
                url=URL,
                meta={"category": matched_category},
            )
        )

    if not records:
        print(
            "[cbn_nigeria] WARNING: no known categories matched - CBN may "
            "have restructured the page. Open the URL in a browser and "
            "check KNOWN_CATEGORIES against the current text."
        )

    return records


if __name__ == "__main__":
    recs = scrape()
    save_records(recs, SOURCE_NAME)

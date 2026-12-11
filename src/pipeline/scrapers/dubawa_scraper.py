"""
Dubawa (dubawa.org) - Nigerian fact-checking organization.
Server-rendered WordPress site.

IMPORTANT DIFFERENCE from legitimate_content_scraper.py: comments are KEPT,
not stripped. Dubawa's comment sections contain genuine victim testimony
quoting exact scam scripts - valuable raw scam-language data.

ANNOTATION NOTE: this source produces MIXED content requiring careful
per-record labeling, similar to Nairaland - the main fact-check article
body is authoritative/neutral register, while comments often contain
quoted scam pitches and victim accounts. Do NOT bulk-label this whole
source one way; review per the annotation guide's fallback rubric.
"""

import sys

import requests  # type: ignore
from _base import DEFAULT_HEADERS, make_record, polite_delay, save_records
from bs4 import BeautifulSoup  # type: ignore

SOURCE_NAME = "dubawa"

BOILERPLATE_PHRASES = [
    "leave a reply",
    "cancel reply",
    "your email address will not be published",
    "required fields are marked",
    "all rights reserved",
    "got a claim for us to fact-check",
    "we cannot investigate every claim",
    "is there a claim that you would like us to investigate",
    "has a politician, a business or union leader",
]


def scrape_page(url: str) -> list[dict]:
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "html.parser")

    for tag in soup(["nav", "footer", "script", "style", "header"]):
        tag.decompose()

    paragraphs = soup.find_all("p")
    records = []
    for p in paragraphs:
        text = p.get_text(separator=" ", strip=True)
        if len(text) < 40:
            continue
        if any(phrase in text.lower() for phrase in BOILERPLATE_PHRASES):
            continue

        links = p.find_all("a")
        if len(links) == 1 and links[0].get_text(strip=True) == text:
            continue

        records.append(make_record(text=text, source=SOURCE_NAME, url=url))
    return records


def scrape_many(urls: list[str]) -> list[dict]:
    all_records = []
    for i, url in enumerate(urls):
        print(f"[{SOURCE_NAME}] ({i+1}/{len(urls)}) fetching {url}")
        try:
            recs = scrape_page(url)
            print(f"  -> {len(recs)} paragraphs extracted")
            all_records.extend(recs)
        except requests.HTTPError as e:
            print(f"  -> HTTP error, skipping: {e}")
        except Exception as e:
            print(f"  -> unexpected error, skipping: {e}")
        polite_delay()
    return all_records


if __name__ == "__main__":
    urls = sys.argv[1:]
    if not urls:
        print("Usage: python dubawa_scraper.py URL [URL ...]")
        sys.exit(1)
    records = scrape_many(urls)
    save_records(records, SOURCE_NAME)

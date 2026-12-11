"""
Legitimate-class content: licensed Nigerian fintech blogs and financial
news/education sites. Confirmed working sources: Cowrywise, Nairametrics,
Proshare - all server-rendered WordPress/CMS sites. PiggyVest and Risevest
were tried and dropped (rate-limited / JavaScript-rendered respectively).
"""

import sys

import requests  # type: ignore
from _base import DEFAULT_HEADERS, make_record, polite_delay, save_records
from bs4 import BeautifulSoup  # type: ignore

SOURCE_NAME = "legitimate_fintech"

BOILERPLATE_PHRASES = [
    "save my name, email, and website",
    "leave a reply",
    "your email address will not be published",
    "required fields are marked",
    "all rights reserved",
    "subscribe to our newsletter",
]


def scrape_page(url: str) -> list[dict]:
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "html.parser")

    for tag in soup(["nav", "footer", "script", "style", "header"]):
        tag.decompose()
    comments_section = soup.find(id="comments")
    if comments_section:
        comments_section.decompose()  # remove comments section if present
    paragraphs = soup.find_all("p")
    records = []
    for p in paragraphs:
        text = p.get_text(separator=" ", strip=True)
        if len(text) < 60:  # skip short fragments (captions, labels, etc.)
            continue
        if any(phrase in text.lower() for phrase in BOILERPLATE_PHRASES):
            continue  # skip common WordPress/CMS boilerplate

        # Skip paragraphs that are just a single link (e.g. "Also Read" /
        # "Related Stories" headline links) - real article prose isn't
        # ENTIRELY made of one clickable link.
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
        print("Usage: python legitimate_content_scraper.py URL [URL ...]")
        sys.exit(1)
    records = scrape_many(urls)
    save_records(records, SOURCE_NAME)

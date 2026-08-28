"""
Nairaland Forum - Investment section threads.
https://www.nairaland.com

IMPORTANT: a test fetch against a live Nairaland thread during development
of this scraper was blocked by bot detection on a bare/non-browser request.
This script uses a realistic browser User-Agent and a persistent session to
reduce that risk, but you should NOT assume this "just works" - test it
yourself first on one thread before running it over a full list of URLs.

If you still get blocked after this:
  - Slow the delay down further (10-15s between requests instead of 2-5s).
  - Try browsing the thread manually in a normal browser first (sometimes
    sites flag IPs/sessions that have never made a normal browser request).
  - As a last resort, fall back to Selenium/Playwright (a real browser
    engine) for this source specifically, or manually copy a smaller seed
    set of threads. Do NOT try to spoof/rotate through countermeasures
    aggressively to force access - if a site is actively and consistently
    blocking automated access, that's a signal to use a different
    collection method for this source, not to fight harder.

Usage:
    python nairaland_scraper.py THREAD_URL [THREAD_URL ...]

Each thread URL should be a Nairaland topic page, e.g.:
    https://www.nairaland.com/3863296/scam-alert-ponzi-scheme-donation

This scrapes only the FIRST page of a thread by default (post_max controls
how many posts to pull). Nairaland threads paginate as /3863296/topic/2,
/3863296/topic/3, etc. - extend PAGE_SUFFIXES if you want to follow
pagination for long threads.
"""

import sys

import requests
from bs4 import BeautifulSoup

from _base import DEFAULT_HEADERS, make_record, save_records, polite_delay

SOURCE_NAME = "nairaland"


def scrape_thread(thread_url: str, post_max: int = 50) -> list[dict]:
    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)

    resp = session.get(thread_url, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "html.parser")

    # Nairaland post bodies typically sit in <div> elements identified by a
    # 'narrow' class historically, but forum templates change over time -
    # VERIFY this selector yourself against the live page's HTML (browser
    # dev tools -> inspect a post -> find the enclosing div's class) before
    # relying on this. This is written defensively: it looks for the most
    # plausible container and falls back to a broader search if not found.
    post_divs = soup.select("div.narrow") or soup.select("td.pd") or []

    records = []
    for div in post_divs[:post_max]:
        text = div.get_text(separator=" ", strip=True)
        if len(text) < 20:  # skip near-empty / signature-only posts
            continue
        records.append(
            make_record(text=text, source=SOURCE_NAME, url=thread_url)
        )
    return records


def scrape_many(thread_urls: list[str]) -> list[dict]:
    all_records = []
    for i, url in enumerate(thread_urls):
        print(f"[{SOURCE_NAME}] ({i+1}/{len(thread_urls)}) fetching {url}")
        try:
            recs = scrape_thread(url)
            print(f"  -> {len(recs)} posts extracted")
            all_records.extend(recs)
        except requests.HTTPError as e:
            print(f"  -> HTTP error, skipping: {e}")
        except Exception as e:
            print(f"  -> unexpected error, skipping: {e}")
        polite_delay(3.0, 6.0)  # slower pacing given the bot-detection risk
    return all_records


if __name__ == "__main__":
    urls = sys.argv[1:]
    if not urls:
        print("Usage: python nairaland_scraper.py THREAD_URL [THREAD_URL ...]")
        sys.exit(1)
    records = scrape_many(urls)
    save_records(records, SOURCE_NAME)

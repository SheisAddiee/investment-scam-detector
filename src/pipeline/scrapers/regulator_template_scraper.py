"""
TEMPLATE scraper for CBN / EFCC / Scamwatch Nigeria (and similar static
regulator/watchdog pages).

UNLIKE sec_scraper.py, the exact HTML structure of these three sources was
NOT verified against the live pages while building this template - only
their existence and general content were confirmed via search. You need to:

  1. Open the target URL in a real browser.
  2. Use "Inspect Element" on the content you want (an alert title, an
     article body, a press-release list) to find the actual tag/class.
  3. Replace the SELECTOR placeholders below.
  4. Test on ONE page before running over a list of pages.

Target pages to adapt this for:
    CBN:       https://www.cbn.gov.ng/supervision/cpdfraudandscam.html
    EFCC:      https://efcc.gov.ng  (find the press-release/news listing page)
    Scamwatch: https://scamwatch.ng  (scrape their published alerts, not
               user-submitted reports)

Check robots.txt for each of these yourself before scraping.
"""

import sys

import requests
from _base import DEFAULT_HEADERS, make_record, polite_delay, save_records
from bs4 import BeautifulSoup


def scrape_page(url: str, source_name: str) -> list[dict]:
    resp = requests.get(url, headers=DEFAULT_HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # --- REPLACE THIS SELECTOR ---
    # Placeholder: grabs all <article> and <p> tags as a starting point.
    # Inspect the real page and narrow this to the actual content container
    # (e.g. soup.select("div.press-release-item"), soup.select("article"),
    # etc.) so you're not pulling nav menus / footers / unrelated text.
    content_blocks = soup.select("article") or soup.find_all("p")

    records = []
    for block in content_blocks:
        text = block.get_text(separator=" ", strip=True)
        if len(text) < 40:
            continue
        records.append(make_record(text=text, source=source_name, url=url))
    return records


def scrape_many(urls: list[str], source_name: str) -> list[dict]:
    all_records = []
    for i, url in enumerate(urls):
        print(f"[{source_name}] ({i+1}/{len(urls)}) fetching {url}")
        try:
            recs = scrape_page(url, source_name)
            print(f"  -> {len(recs)} blocks extracted")
            all_records.extend(recs)
        except requests.HTTPError as e:
            print(f"  -> HTTP error, skipping: {e}")
        except Exception as e:
            print(f"  -> unexpected error, skipping: {e}")
        polite_delay()
    return all_records


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python regulator_template_scraper.py SOURCE_NAME URL [URL ...]")
        print(
            "Example: python regulator_template_scraper.py cbn "
            "https://www.cbn.gov.ng/supervision/cpdfraudandscam.html"
        )
        sys.exit(1)
    source_name = sys.argv[1]
    urls = sys.argv[2:]
    records = scrape_many(urls, source_name)
    save_records(records, source_name)

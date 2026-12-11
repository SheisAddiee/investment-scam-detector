"""
SEC Nigeria - Known Investment Scams
https://sec.gov.ng/for-investors/known-investment-scams/

Verified against the live page: a single HTML table titled "SCHEDULE OF
ILLEGAL OPERATORS SEALED UP" with columns:
    S/N | NAME OF COMPANY | AREA/S OF OPERATION | YEAR OF SEALING UP

This is a small, static, regulator-published table (~38 rows at time of
writing) - low volume, but this is your highest-confidence source of
verified scam labels. Use these company names to:
  1. seed your "known scam entity" label list, and
  2. search Nairaland/news/Telegram for actual solicitation text
     mentioning these names, which is where your real training text
     will come from.

Before running: check https://sec.gov.ng/robots.txt yourself in a browser
to confirm this page isn't disallowed (it was not checked programmatically
here).
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # help static analyzers recognize the requests types
    import requests

try:
    import requests  # noqa: F811
except Exception:  # pragma: no cover - fallback when requests not available
    # Minimal fallback implementing the parts of requests used in this file.
    import urllib.error
    import urllib.request

    class _Response:
        def __init__(self, content, status_code):
            self.content = content
            self.status_code = status_code

        def raise_for_status(self):
            if not (200 <= self.status_code < 300):
                raise urllib.error.HTTPError(
                    None, self.status_code, "HTTP error", None, None
                )

    class requests:  # type: ignore
        @staticmethod
        def get(url, headers=None, timeout=None):
            req = urllib.request.Request(url, headers=(headers or {}))
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    content = resp.read()
                    status = resp.getcode()
            except urllib.error.HTTPError as e:
                content = e.read() if hasattr(e, "read") else b""
                status = e.code if hasattr(e, "code") else 500
            return _Response(content, status)


from _base import DEFAULT_HEADERS, make_record, save_records
from bs4 import BeautifulSoup

URL = "https://sec.gov.ng/for-investors/known-investment-scams/"
SOURCE_NAME = "sec_nigeria"


def scrape() -> list[dict]:
    resp = requests.get(URL, headers=DEFAULT_HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.content, "html.parser")

    table = soup.find("table")
    if table is None:
        raise RuntimeError(
            "No <table> found on the page - SEC may have restructured the "
            "page. Open it in a browser and re-check the HTML before "
            "editing the selector below."
        )

    records = []
    rows = table.find_all("tr")
    for row in rows[1:]:  # skip header row
        cells = [c.get_text(strip=True) for c in row.find_all(["td", "th"])]
        if len(cells) < 4:
            continue
        _, company, area, year = cells[:4]
        if not company:
            continue
        text = f"{company} — illegal/unregistered investment operator"
        if area:
            text += f", operating in {area}"
        if year:
            text += f", sealed by SEC Nigeria in {year}"
        records.append(
            make_record(
                text=text,
                source=SOURCE_NAME,
                url=URL,
                meta={"company": company, "area": area, "year_sealed": year},
            )
        )
    return records


if __name__ == "__main__":
    recs = scrape()
    save_records(recs, SOURCE_NAME)

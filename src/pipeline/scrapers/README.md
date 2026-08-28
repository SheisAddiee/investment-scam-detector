# Scrapers

Status of each scraper, honestly, as of when this was written:

| Scraper | Structure verified against live page? | Ready to run? |
|---|---|---|
| `sec_scraper.py` | Yes - fetched and inspected the real page/table | Yes, as-is |
| `nairaland_scraper.py` | Partially - confirmed real thread URLs exist and are relevant; post-container CSS selector is a best guess, NOT confirmed (site blocked an automated fetch attempt during development) | Test on ONE thread first |
| `regulator_template_scraper.py` (CBN/EFCC/Scamwatch) | No - only confirmed the sites/pages exist via search, not their HTML structure | No - adapt the selector first, per the instructions in the file |

## Setup

```bash
cd src/pipeline/scrapers
pip install -r requirements.txt
```

## Running

**SEC Nigeria** (verified, run directly):
```bash
python sec_scraper.py
```

**Nairaland** (test first, on one URL):
```bash
python nairaland_scraper.py https://www.nairaland.com/3863296/scam-alert-ponzi-scheme-donation
```
Check `data/raw/nairaland.jsonl` afterward - if it's empty or the text looks
wrong (nav menus, ads, etc. instead of post content), open the thread in a
browser, inspect a post's HTML, and fix the `post_divs` selector in the
script before running it over the full seed list:
```bash
python nairaland_scraper.py $(grep -v '^#' nairaland_seed_urls.txt)
```

**CBN / EFCC / Scamwatch** (template - adapt before running):
1. Open the target URL in a browser, inspect the content you want.
2. Edit the `content_blocks` selector in `regulator_template_scraper.py`.
3. Test on one URL:
```bash
python regulator_template_scraper.py cbn https://www.cbn.gov.ng/supervision/cpdfraudandscam.html
```

## Output

All scrapers append to `data/raw/<source_name>.jsonl` (one JSON object per
line) via the shared `_base.py` helpers. This keeps every source in the
same schema (`text`, `source`, `url`, `scraped_at`, `label`, `meta`) so the
cleaning/annotation pipeline downstream doesn't need to know which scraper
produced which record.

## If a site blocks you

Don't escalate into evasion (rotating proxies, spoofing beyond a normal
browser User-Agent, headless-browser stealth plugins, etc.) to force
access — that crosses from scraping into deliberately circumventing access
controls, which is a different and riskier thing than what this project
needs. If a source is actively and consistently blocking automated access:
slow down further, try manual collection for a smaller seed set, or drop
the source and lean more heavily on the ones that do work (SEC is
confirmed reliable; Nairaland and the regulator template need your
verification pass).

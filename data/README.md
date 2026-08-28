# Data

Raw and bulk processed data are gitignored — never committed. This file documents sources and how to
regenerate the data locally.

## Sources (verify each before use — see project chat log / supervisor notes)

- SEC Nigeria public list of illegal operators/known investment scams (sec.gov.ng)
- CBN fraud and scam awareness alerts (cbn.gov.ng)
- News coverage of publicized scheme collapses (e.g., CBEX, MMM) — used for context/labeling, not
  scraped verbatim beyond fair-use excerpts
- Publicly posted content from open social platforms/forums, collected in compliance with each
  platform's terms of use
- Legitimate-class examples: verified bank/licensed fintech product copy, regulated investment
  platform text

**Do not** commit a "Kaggle Financial Scam Meta-Dataset" or similarly named dataset without first
manually verifying it exists, is text-based (not transaction/numeric), and is genuinely Nigeria-relevant.
Most Kaggle "fraud detection" datasets are numeric transaction data and do not fit this project's task.

## Structure

```
data/raw/          untouched sourced data (gitignored)
data/processed/    cleaned, labeled data ready for training (gitignored except small samples)
```

## Regenerating

See `src/data/scraper.py` and `src/data/preprocess.py`. Document exact steps here once finalized.

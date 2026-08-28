# External Data Sources

Data here is NOT scraped by this project's own pipeline - it's external,
publicly available data used for a documented, specific purpose. Never
merged into the labeled scam/legitimate training set; kept separate and
used only where noted below.

## NaijaSenti-Twitter (DAPT pretraining corpus)

**Source:** https://huggingface.co/datasets/HausaNLP/NaijaSenti-Twitter
**Paper:** Muhammad et al., 2022, "NaijaSenti: A Nigerian Twitter Sentiment
Corpus for Multilingual Sentiment Analysis" (LREC 2022)
**What it is:** ~30,000 human-annotated tweets per language across Hausa,
Igbo, Nigerian Pidgin, and Yoruba, including significant code-mixed content.
**What it is NOT:** not scam-labeled, not investment-related content.

**How this project uses it:** as an UNLABELED corpus for domain-adaptive
pretraining (DAPT) only - the sentiment labels are discarded, only raw
tweet text is used.

**Why it does NOT fix the scam/legitimate class imbalance:** no
scam-relevant labels, not investment-related. Strengthens general Pidgin
language understanding before fine-tuning on the labeled dataset.

### Download

```python
from datasets import load_dataset
ds = load_dataset("HausaNLP/NaijaSenti-Twitter", "pcm")
```

Run `prepare_naijasenti.py` in this folder to download and export raw text.
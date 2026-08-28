# Explainable Domain Adaptation of Transformer-Based Language Models for Detecting Investment Scams in Nigerian Online Text

[![CI](https://github.com/<your-username>/investment-scam-detector/actions/workflows/ci.yml/badge.svg)](https://github.com/<your-username>/investment-scam-detector/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> BSc final-year research project — Department of Computer Science, Nile University of Nigeria.
> This system doesn't just classify — it shows domain adaptation working, live, side by side.

## Problem

Investment fraud (Ponzi schemes, fake forex/crypto platforms) circulates heavily on Nigerian social
media in Nigerian Pidgin and code-switched text. General-purpose fraud classifiers trained on Western,
Standard-English corpora underperform on this content, and existing tools give no explanation for their
predictions — which limits trust and usefulness for non-technical users and regulators.

## What this project does

1. Fine-tunes a multilingual transformer on Nigerian investment-scam text (**baseline**).
2. Domain-adapts a comparable model via continued pretraining + task fine-tuning (**adapted**).
3. Compares both, side by side, against a classical ML floor (TF-IDF + Logistic Regression/SVM).
4. Explains every prediction with LIME/SHAP — highlighting the exact phrases that drove the classification.
5. Serves everything through a Gradio demo with a live baseline-vs-adapted comparison view.

## Architecture

```
Raw text ─▶ Preprocessing ─▶ [Baseline model] ─┐
                           └▶ [DAPT + TAPT adapted model] ─┤─▶ Explainability (LIME/SHAP) ─▶ Gradio app
                           └▶ [TF-IDF + LR/SVM floor] ─────┘
```

## Repository structure

```
data/           raw (gitignored) and processed data + data sourcing docs
notebooks/      exploratory and experimental notebooks (messy is OK here)
src/            reusable, tested pipeline code
  data/         scraping, cleaning, dataset construction
  models/       training, DAPT/TAPT, evaluation
  explainability/  LIME/SHAP wrappers
  utils/        shared helpers
app/            Gradio demo application
configs/        one YAML per experiment (model, hyperparameters)
results/        metrics, confusion matrices, plots
docs/           proposal, roadmap, research notes
tests/          unit tests
```

## Setup

```bash
git clone https://github.com/<your-username>/investment-scam-detector.git
cd investment-scam-detector
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your own tokens locally — never commit .env
```

## Running the demo

```bash
python app/gradio_app.py
```

## Project status

See [docs/ROADMAP.md](docs/ROADMAP.md) for the current phase and [docs/PROPOSAL.md](docs/PROPOSAL.md)
for the full research proposal.

## Model card

See [docs/MODEL_CARD.md](docs/MODEL_CARD.md) once training is complete — training data scope, known
limitations, and evaluation results will be documented there.

## License

MIT — see [LICENSE](LICENSE).

## Citation

If referencing this work, see [CITATION.cff](CITATION.cff).

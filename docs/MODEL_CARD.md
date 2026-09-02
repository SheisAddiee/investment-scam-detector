# Model Card — Investment Scam Detector

*Fill in as training completes. A model card documents what the model was and wasn't trained on, so
results are honestly scoped rather than overclaimed.*

## Model details
- Base model(s): distilbert-base-multilingual-cased (non-adapted baseline)
- Fine-tuning method:  direct fine-tune with class-weighted loss (4 epochs)
- Training date: 1st Sept, 2026

## Intended use
- Classifying Nigerian investment-related text as scam or legitimate, for research/demonstration.
- Not intended for automated moderation or legal/financial decisions without human review.

## Training data
- Sources: SEC Nigeria, CBN, Nairaland, Dubawa, licensed fintech blogs (Cowrywise/Nairametrics/Proshare/NGX Pulse/Trove), Telegram (moneypads, Crypto_Pulse_Nigeria)
- Size: 846 labeled records (769 legitimate, 77 scam), split 592/126/128 (train/val/test)
- Known gaps: severe class imbalance (~10:1 legitimate:scam); scam-class examples concentrated among a small number of repeat operators identified during annotation

## Evaluation results
| Model | Precision | Recall | F1 | F1 (Pidgin/code-switched subset) |
|---|---|---|---|---|
| Classical ML (TF-IDF + LR) | | | | |
| Baseline transformer | | | | |
| Domain-adapted transformer | | | | |

## Known limitations
- Scam language evolves; model reflects the training data's time window.
- (add others as discovered during evaluation)

## Explainability notes
- Method used:
- Validation approach:

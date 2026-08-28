# Model Card — Investment Scam Detector

*Fill in as training completes. A model card documents what the model was and wasn't trained on, so
results are honestly scoped rather than overclaimed.*

## Model details
- Base model(s):
- Fine-tuning method: DAPT + TAPT / direct fine-tune (baseline)
- Training date:

## Intended use
- Classifying Nigerian investment-related text as scam or legitimate, for research/demonstration.
- Not intended for automated moderation or legal/financial decisions without human review.

## Training data
- Sources:
- Size (labeled / unlabeled):
- Known gaps (languages, dialects, scam types underrepresented):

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

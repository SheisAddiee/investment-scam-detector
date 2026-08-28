# Roadmap

Tracks the project against the proposal's 18-week timeline. Update the status column as each
milestone completes — this is the project's single source of truth for "what phase are we in."

| Phase | Weeks | Status | Notes |
|---|---|---|---|
| Literature review consolidation; finalize scope | 1–2 | Not started | |
| Data collection (scam, legitimate, unlabeled corpora) | 3–5 | Not started | |
| Annotation, cleaning, inter-annotator agreement | 6–7 | Not started | |
| Baseline models (transformer + classical ML) | 8–9 | Not started | |
| DAPT + TAPT domain adaptation | 10–12 | Not started | |
| Evaluation, error analysis, ablation | 13–14 | Not started | |
| Explainability integration (LIME/SHAP) | 15–16 | Not started | |
| Demo app + write-up + defense prep | 17–18 | Not started | |

## Explicitly in scope (current milestone target)

- Binary classification: scam vs. legitimate
- Baseline vs. domain-adapted vs. classical ML comparison
- LIME/SHAP explainability
- Gradio demo with side-by-side baseline/adapted comparison

## Explicitly postponed (future work, not current scope)

- 7-category fraud taxonomy (Ponzi/forex/crypto/etc.) — stretch goal only, promote to scope only if
  ahead of schedule after week 12
- WhatsApp bot / browser extension integration
- Continual/active learning pipeline
- Multimodal input (OCR, voice transcription)
- Multi-country expansion

## MSc-direction research threads (not part of this BSc's scope)

See `docs/FUTURE_RESEARCH.md`.

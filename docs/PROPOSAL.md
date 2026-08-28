# Research Proposal

The full proposal document ("Explainable Domain Adaptation of Transformer-Based Language Models for
Detecting Investment Scams in Nigerian Online Text") is maintained as `docs/BSc_Research_Proposal.docx`.

Summary:

- **Aim**: design, build, and evaluate a domain-adapted, explainable transformer model that classifies
  Nigerian investment-related text as scam or legitimate, quantifying the gain from domain adaptation
  over a non-adapted baseline.
- **Scope**: binary classification, single primary explainability method (LIME/SHAP), Gradio demo.
  Multi-class fraud taxonomy is a stretch goal — see `ROADMAP.md`.
- **Methodology**: DAPT (continued pretraining) + TAPT (task fine-tuning) vs. a non-adapted baseline
  and a classical ML floor (TF-IDF + LR/SVM).

See the full docx for background, research questions, ethics, and the detailed methodology.

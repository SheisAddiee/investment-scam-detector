"""
Gradio demo: classifies input text as scam / legitimate using both the baseline
and domain-adapted models side by side, with LIME/SHAP explanations.

This is a stub — wire in real model loading once training (configs/baseline.yaml,
configs/tapt_adapted.yaml) has produced checkpoints.
"""

import gradio as gr

EXAMPLES = [
    "Invest 50k today and get 200k in 7 days guaranteed, no risk at all!",
    "Our licensed mutual fund offers a projected annual return of 8-10%, subject to market risk.",
]


def classify(text: str):
    """
    Placeholder — replace with real baseline + adapted model inference
    (src/models/evaluate.py) and LIME/SHAP explanation (src/explainability/explain.py).
    """
    if not text.strip():
        return "—", "—", "Enter some text above.", "Enter some text above."

    baseline_label, baseline_score = "SCAM", 0.62
    adapted_label, adapted_score = "SCAM", 0.91
    baseline_explanation = "(explanation placeholder — wire in LIME/SHAP output)"
    adapted_explanation = "(explanation placeholder — wire in LIME/SHAP output)"

    return (
        f"{baseline_label} ({baseline_score:.0%} risk)",
        f"{adapted_label} ({adapted_score:.0%} risk)",
        baseline_explanation,
        adapted_explanation,
    )


with gr.Blocks(title="Nigerian Investment Scam Detector") as demo:
    gr.Markdown("# Investment Scam Detector — Baseline vs. Domain-Adapted")
    gr.Markdown(
        "Paste a message below to see how the non-adapted baseline and the "
        "domain-adapted model classify it, side by side, with an explanation "
        "for each prediction."
    )

    input_text = gr.Textbox(
        label="Message to check", lines=4, placeholder="Paste text here..."
    )
    gr.Examples(examples=EXAMPLES, inputs=input_text)
    submit = gr.Button("Check", variant="primary")

    with gr.Row():
        with gr.Column():
            gr.Markdown("### Baseline model")
            baseline_output = gr.Textbox(label="Prediction")
            baseline_explain = gr.Textbox(label="Explanation", lines=3)
        with gr.Column():
            gr.Markdown("### Domain-adapted model")
            adapted_output = gr.Textbox(label="Prediction")
            adapted_explain = gr.Textbox(label="Explanation", lines=3)

    submit.click(
        fn=classify,
        inputs=input_text,
        outputs=[baseline_output, adapted_output, baseline_explain, adapted_explain],
    )

if __name__ == "__main__":
    demo.launch()

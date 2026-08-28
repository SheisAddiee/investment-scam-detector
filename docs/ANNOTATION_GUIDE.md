# Annotation Guide — Scam vs. Legitimate

Written before annotation begins, on purpose: deciding the rules up front is
what makes inter-annotator agreement (Cohen's kappa) meaningful. If the
rubric gets invented thread-by-thread while labeling, agreement will be low
not because the annotators disagree in judgment, but because the rules kept
shifting — that's a methodology weakness worth avoiding.

## Primary rule (apply this first, always)

**Label SCAM if** the text promotes, defends, or solicits investment in an
entity that appears on a regulator list:
- SEC Nigeria's Known Investment Scams table (`data/raw/sec_nigeria.jsonl`)
- CBN fraud/scam alerts
- EFCC press releases naming a busted scheme

**Label LEGITIMATE if** the text is from a licensed bank, a SEC-registered
operator, or describes investment products in a way consistent with
regulated financial communication (risk disclosures present, no guaranteed
returns, no urgency pressure).

## Fallback rule (only when the primary rule doesn't apply)

Not every scam post names a regulator-listed entity directly (e.g., a new
scheme not yet caught, or a post warning about a scheme generically without
naming it). For these, label SCAM if **two or more** of the following are
present:
1. Guaranteed or fixed high returns ("200% in 7 days", "double your money")
2. Urgency / scarcity pressure ("only 24 hours left", "limited slots")
3. Vague or absent business model (no explanation of how returns are generated)
4. Requests for referral/recruitment to keep the scheme running
5. No mention of regulatory registration or license

Label LEGITIMATE if the text is investment-related but shows none of the
above and instead includes realistic, risk-qualified return expectations.

## Explicitly out of scope for this study (exclude, don't label)

- Content that is not about investment at all (romance scams, job scams,
  phishing unrelated to investment) — exclude from the dataset entirely,
  even if scam-adjacent.
- Content in a language other than English/Pidgin/code-switched Nigerian
  languages that you (or your second annotator) cannot confidently read.
- Duplicate or near-duplicate posts (copy-pasted scam pitches reposted many
  times) — keep one representative copy, drop the rest, to avoid the
  dataset being dominated by a single repeated message.

## Genuinely ambiguous cases (the gray zone)

MLM-adjacent businesses, aggressive-but-licensed forex platforms, and
"high-risk but technically legal" schemes are the hardest cases. When the
primary rule doesn't resolve it and the fallback rule count is borderline
(exactly 2 signals, mixed strength):
- Flag the example for discussion with your second annotator rather than
  guessing alone.
- Keep a running log of these flagged cases in
  `docs/ANNOTATION_DISAGREEMENTS.md` (create this once you start labeling)
  — this becomes useful material for your limitations/discussion section,
  showing you handled ambiguity deliberately rather than ignoring it.

## Process

1. Annotator 1 (you) labels the full batch.
2. Annotator 2 independently labels a **random 15–20% sample** of the same
   batch, without seeing your labels first.
3. Compute Cohen's kappa on the overlapping sample.
4. Discuss and resolve disagreements; update this guide if a genuine gap in
   the rules caused the disagreement (not just annotator error).
5. Document the final kappa score and any rubric changes in the model card.

## What NOT to do

- Don't let confidence in the model's own predictions influence labeling —
  label independently of what you expect the model to say.
- Don't silently skip hard examples — excluding only the easy cases biases
  the dataset toward examples that are trivially easy to classify.

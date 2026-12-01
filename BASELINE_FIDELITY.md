# BASELINE FIDELITY

Sections Reported, Ours and Tolerance were written on 2026-12-01 before any model labeled any item. Verdict is filled after the development-slice run.

## Reported

All from arXiv 2410.13006v2, stance task (SemEval-2016, 4,163 tweets), macro F1 in points.

- Table I (page 5), mean over the 120 ordered chains of length 4: average single LLM 69.35 (sd 7.89), forward chain 71.74 (sd 3.62), chain ensemble 72.46 (sd 3.90). Forward chain minus average single: 2.39. Ensemble minus forward chain: 0.72.
- Figure 3 (page 6, read from the plot): random forwarding at the same retention sizes stays within about 1 point across chain lengths 1 to 4; forward chain and rank ensemble rise with length, and the ensemble sits above the forward chain at lengths 2, 3 and 4.
- Table II and Figure 2 (pages 4 and 5): with three links on 4,163 items the links keep 1,387, 1,388 and 1,388 items, and incorrect labels concentrate at low confidence.
- Table III (page 7): Production Chain 1, 78.20, against 76.75 for the best single LLM and 73.93 for random forwarding.

## Ours

- Mode: R2 reimplementation plus R4 scaled down. Code in `src/chainerr/` written from the paper and a private read of the unlicensed repo; nothing copied.
- Models: five small open models in MLX format, pinned by commit and sha256 in `environment/inputs.lock.json`: Qwen2.5-1.5B-Instruct (4-bit), Qwen2.5-0.5B-Instruct (4-bit), Qwen3-1.7B (4-bit, thinking disabled), Granite-3.3-2B-Instruct (4-bit), SmolLM2-360M-Instruct (6-bit). The paper used Llama 3.1 8B, Flan-UL2, Mistral-7B, Phi-3-medium and GPT-4o, so absolute F1 is not comparable.
- Prompt: the paper's structure (statement, stance question toward the target, lettered options for, against, neutral, one-word constraint) in fresh wording, because the exact prompt lives only in unlicensed code. Chat templates are rendered once and frozen in `environment/chat_templates.json`.
- Scoring as in the paper's open-model path: one forward pass, log-softmax over the full vocabulary at the first answer position, the first sub-token of each lowercase label word, argmax for the label, top-1 minus top-2 for confidence.
- Data: the official NRC zip (sha256 3e5d6696...b78427), trial, training and test A files, 4,163 tweets as in the paper. The training file is not valid UTF-8 and is decoded line by line with a cp1252 fallback.
- Slice: this baseline uses only the development slice, 416 tweets chosen by a hash rule on the item key (`src/chainerr/data.py`); the other 3,747 tweets form the evaluation cohort and are not labeled before the seal.
- Random forwarding: 20 trials per chain with a fixed seed; the paper does not state its trial count.

## Tolerance

Stated before running. On the development slice (416 tweets), over all 120 ordered chains of length 4:

1. Mean forward-chain F1 is above mean average-single-link F1 (paper: plus 2.39).
2. Mean rank-ensemble F1 is no more than 1.0 point below mean forward-chain F1 (paper: plus 0.72; a 416-item slice cannot resolve gaps under about 1 point).
3. Mean forward-chain F1 is above mean random-forwarding F1.
4. For every model, accuracy on the items it would keep as the first of three links (its top third by confidence) is above its accuracy on the rest (Figure 2 direction).

Within tolerance means all four hold. Magnitudes and absolute F1 are reported, not gated. If any check fails, the discrepancy is investigated and the design changes before the seal (for example, a model at chance level is dropped), and the change is recorded below.

## Verdict

Run 2026-12-01, development slice only (416 tweets), label passes in `results/dev/dev-1/` (progress.jsonl, five gzip receipts), per-item outputs in `private/runs/dev/dev-1/`, analysis in `results/dev/dev-1/analysis.json` (five models) and `results/dev/dev-1-k4/analysis.json` (four models). Evidence label: actual local execution, development slice.

Single links, macro F1 and accuracy (top-third accuracy against the rest for check 4):

| Model | Macro F1 | Accuracy | Top third | Rest | Check 4 |
|---|---|---|---|---|---|
| Granite-3.3-2B | 55.6 | 55.8 | 63.0 | 52.2 | pass |
| Qwen2.5-0.5B | 27.9 | 31.7 | 38.8 | 28.2 | pass |
| Qwen2.5-1.5B | 41.4 | 57.0 | 75.7 | 47.5 | pass |
| Qwen3-1.7B | 60.8 | 62.3 | 68.8 | 59.0 | pass |
| SmolLM2-360M | 14.7 | 28.4 | 23.2 | 30.9 | fail |

With all five models (120 length-4 chains): average single 40.08, forward chain 49.32, rank ensemble 49.42, random forwarding 45.11. Checks 1 to 3 hold; check 4 fails for SmolLM2-360M, which labels all 416 tweets "for" and whose confidence ranks its correct items lower than its errors.

Decision, per the rule stated above: SmolLM2-360M is dropped before the seal. With the four remaining models (24 length-4 chains): average single 46.42, forward chain 55.70, rank ensemble 55.80, random forwarding 49.85, best single link 60.76. All four checks hold, so the baseline is within tolerance at this scale.

- Check 1: forward minus average single is plus 9.28 (paper plus 2.39).
- Check 2: ensemble minus forward is plus 0.10 (paper plus 0.72); the item-bootstrap 95% interval on the slice is minus 1.06 to plus 1.37, so the slice cannot separate the two.
- Check 3: forward minus random forwarding is plus 5.85.
- Check 4: holds for all four kept models.
- Magnitudes differ from the paper, as expected with smaller models: only 1 of the 24 length-4 chains has a rank-ensemble F1 above its best single link (Qwen3-1.7B, Granite, Qwen2.5-1.5B, Qwen2.5-0.5B: 61.85 against 60.76), while the paper's Production Chain 1 beat its best single LLM by 1.45.
- Label words: the label-token argmax is the label even when the free first token is not a label word; that free token was not a label word for 100% of Granite items (416 of 416 were an option letter: B 252, A 137, C 27), 59.6% of Qwen3 items, 22.1% of Qwen2.5-0.5B items and 1.9% of Qwen2.5-1.5B items. This answers open question 10 of `READ_COVERAGE.json` for these models: label-word scoring follows the paper but does not read the option letter some models prefer.

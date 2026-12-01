# PROTOCOL: forwarding penalty in an LLM chain ensemble

## Status at registration

UNRUN; locally frozen. The sha256 of this file, the runners, the tests and the lockfiles are in `results/freeze.json`. This is a local freeze, not a public pre-registration. Before the seal only the development slice (416 tweets) was labeled, by five models; one (SmolLM2-360M) was then dropped (`BASELINE_FIDELITY.md`, `results/dev/discriminating-power.md`). See `results/exposure-ledger.md`.

## Question

In the chain ensemble of Farr, Manzonelli, Cruickshank, Starbird and West (arXiv 2410.13006v2), each link forwards the items it is least sure about. Does the next link fail more often on the items a link forwards than on the items it keeps, that is, are the links' errors correlated where the chain depends on them, and how much of the chain's gain over random forwarding does that cost?

Contribution: a measurement with intervals, and a split of the chain's gain into a selection term and a transfer term. It is not a new method, not a claim about the paper's models (Llama 3.1 8B, Flan-UL2, Mistral-7B, Phi-3-medium, GPT-4o), and not a claim about the ideology or misinformation tasks.

## Hypothesis

For a two-link chain A then B where A keeps its most confident half (ties kept) and B labels the rest, let the penalty be B's error rate on the items A forwards minus B's error rate on the items A keeps. If B's errors were independent of A's confidence the penalty would be zero, as it is in expectation under random forwarding with the same sizes.

Outcome rules, applied in this order to the pooled penalty over the 12 ordered pairs and its 95% interval (`analysis.verdict`):

1. Interval wider than 6 points: inconclusive (precision floor).
2. Interval inside plus or minus 3 points: not correlated, a tie within the margin (his hope). This holds even if the interval excludes 0.
3. Interval above 0 and penalty at least 5 points: correlated, meeting the target (his worry).
4. Interval above 0 and penalty under 5 points: correlated, below the target.
5. Interval below 0: anti-correlated (the next link does better on forwarded items).
6. Otherwise inconclusive.

The gain of the two-link chain over random forwarding is exactly selection plus transfer, where selection = (kept share) x (A's accuracy on kept items minus A's accuracy) and transfer = (forwarded share) x (B's accuracy on forwarded items minus B's accuracy) = minus (kept share) x (forwarded share) x penalty. A positive penalty therefore lowers the chain's gain by a stated amount.

## Data

- SemEval-2016 Task 6 stance, official NRC zip `stance-data-all-annotations.zip`, sha256 3e5d6696699beff30167e9692d30965d3d044862b3c10a278e9fb7d5adb78427, fetched 2026-12-01 from https://www.saifmohammad.com/WebDocs/stance-data-all-annotations.zip. Terms: research use, no redistribution.
- Items: the trial, training and test A files, 100 + 2,814 + 1,249 = 4,163 tweets, the same count as the paper. Gold labels FAVOR, AGAINST, NONE map to for, against, neutral. Target strings are used as given in the files.
- Decoding: UTF-8 per line, cp1252 fallback for lines that are not valid UTF-8 (the training file has some).
- Leakage boundary: models are used zero-shot; no item's gold label enters any prompt or any choice in the chain. The tweets have been public since 2016 and may be in the pretraining data of all four models; that exposure cannot be ruled out and applies to every method and control equally.

## Evaluation cohort

- Rule, fixed at the seal: an item is in the development slice if the first 8 hex digits of sha256("chainerr-dev:" + split + ":" + NRC ID), read as an integer, are 0 modulo 10. That gives 416 development items and 3,747 evaluation items.
- The development slice served the baseline fidelity check, the preflight timings and the discriminating-power check. The evaluation cohort is all 3,747 other items, with no exclusions.
- Exposure: `results/exposure-ledger.md`. No model output on any evaluation item exists before the seal.

## Methods

- Links: four models in MLX format, pinned in `environment/inputs.lock.json`: Granite-3.3-2B-Instruct (4-bit), Qwen2.5-0.5B-Instruct (4-bit), Qwen2.5-1.5B-Instruct (4-bit), Qwen3-1.7B (4-bit, thinking disabled). All Apache-2.0, none gated. SmolLM2-360M-Instruct (6-bit) is pinned too but was dropped before the seal because it failed fidelity check 4 on the development slice.
- Prompt (`src/chainerr/prompts.py`): statement, stance question toward the target, options A: for, B: against, C: neutral, and "Answer with one word: for, against, or neutral." Chat templates frozen in `environment/chat_templates.json`.
- Scoring (`src/chainerr/label.py`): one forward pass per item; log-softmax over the full vocabulary at the first answer position; the first sub-token of each label word; label = argmax over the three; confidence = top-1 minus top-2 label log probability.
- Forwarding (`src/chainerr/chain.py`): at 0-based link i of m, keep the top len(items reaching link i) // (m - i) items by confidence, keeping ties at the cutoff; the last link keeps the rest.
- Forward chain: each item takes the label of the link that kept it. Rank ensemble: each link's confidence is ranked (method max) over the items that reached it and divided by that count; each item takes the label of the link with the highest normalized rank, ties to the earlier link.
- Chains: all ordered chains of length 2, 3 and 4 over the four models (12, 24 and 24). Primary analysis: the 12 ordered two-link pairs.
- Fixed parameters: random forwarding 20 trials per chain; bootstrap 2,000 resamples; seed 20261201 for both.
- Commands (after the seal, each through the heavy-job queue):
  - `cd toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_labels.py --slice eval --run run-1`
  - `cd toolkit && python3 -m prt heavy -- <pkg>/environment/.venv/bin/python <pkg>/scripts/run_analysis.py <pkg>/private/runs/extension/run-1 <pkg>/results/extension/run-1 --chain qwen3_17b,granite33_2b,qwen25_15b,qwen25_05b`

## Control

- Random forwarding with the same retention sizes, the paper's own baseline: same links, same labels and no gold labels, so it is equally informed. Under it the penalty is zero in expectation and the transfer term is zero.
- For chain gains, the better single link of the pair (and the best single link of a chain). This uses hindsight knowledge of which link is better, so it is a strict control.

## Primary endpoint

Pooled forwarding penalty on the evaluation cohort: the mean over the 12 ordered pairs (A, B) of B's error rate on A's forwarded half minus B's error rate on A's kept half, in percentage points, with a 95% interval. Numerical target for "correlated": at least 5 points with the interval above 0; the full outcome rules are under Hypothesis.

## Analysis plan

- Independent unit: the tweet.
- Clustering: tweets fall in 5 targets. Five clusters are too few for a cluster bootstrap, so the bootstrap is stratified by target and per-target penalties are reported descriptively. The 12 pairs share items and models; every bootstrap resample recomputes all 12 pairs, which keeps that dependence.
- Method: stratified item bootstrap, 2,000 resamples, percentile interval. Forwarding sets are fixed on the full cohort, so the estimand is conditional on the cohort's thresholds.
- Minimum detectable effect and sample size: on the development slice the pooled penalty's bootstrap standard deviation was 1.46 points at 416 items; scaled to 3,747 items that is 0.48 points, a projected 95% half-width of 0.95 points and a minimum detectable penalty of about 1.4 points at 80% power and two-sided 5% (`results/dev/discriminating-power.md`). The cohort size is fixed by the data (all non-development tweets), not chosen for power.
- Precision floor: an interval wider than 6 points makes the primary result inconclusive, never favourable.
- Equivalence margin for a tie: plus or minus 3 points.
- Discordant-pair floor: for the paired secondary comparisons (chain against its better single link, ensemble against forward chain), fewer than 30 discordant items makes that comparison inconclusive.
- Seeds: 20261201.

## Secondary measures

Descriptive unless stated; the three paired tests in item 2 are Holm-adjusted (exact McNemar).

1. Paper ordering on the evaluation cohort: mean macro F1 over chains of each length for average single link, forward chain, rank ensemble and random forwarding, and the share of the 24 length-4 chains where the ensemble beats its best single link.
2. Paired tests on the length-4 chain with the best development-slice ensemble F1, fixed now as Qwen3-1.7B, Granite-3.3-2B, Qwen2.5-1.5B, Qwen2.5-0.5B: ensemble against its best single link, ensemble against forward chain, forward chain against random forwarding (one fixed random draw).
3. Selection and transfer terms for each of the 12 pairs, and their means.
4. Per-pair penalty, phi correlation of error indicators, and the Spearman correlation between penalty and the two-link chain's accuracy gain over its better link (H2; 12 dependent pairs, no significance claim).
5. Same-series pairs (Qwen2.5-1.5B with Qwen2.5-0.5B, both orders), same-vendor pairs of different series (Qwen2.5 with Qwen3, 4 pairs) and different-vendor pairs (Granite with a Qwen model, 6 pairs): median penalty per group.
6. Per-target penalty and per-gold-class penalty (the second checks whether the penalty is only class composition: a forwarded half rich in one class that the next link also handles badly); Favg (mean F1 of for and against) for ensembles; share of items whose unconstrained first token is not a label word, per model.

## Costs

- Compute: 4 model passes over 3,747 items, one forward pass per item, no decoding. Development-slice timings per item on Metal: Granite 0.238 s, Qwen2.5-1.5B 0.107 s, Qwen3-1.7B 0.098 s, Qwen2.5-0.5B 0.041 s, so about 0.48 s per item for all four and about 30 minutes for the cohort (estimate from the slice, not a measurement of the cohort run). No paid API; no tokens bought.
- Disk: 3,733 MB of model files in the shared cache (all five pinned models), a 536 MB virtual environment, a few MB of outputs.

## Rerun tolerance

- Analysis from identical label files is deterministic: exact match of `analysis.json` numbers.
- Model passes on Metal may vary in low-order bits between runs. Tolerance per model: the same label on at least 99.5% of items and confidence within 0.001 on at least 99% of items; primary endpoint within 0.5 points; the same verdict category.

## Failure handling

- A model pass that fails or times out stops the run; its receipt (`results/extension/<run>/receipts/`) and progress line are kept, and the rerun goes to a new run directory with a dated `AMENDMENT-<n>.md`. Partial runs are never analyzed. Runners refuse to start on a seal mismatch or an existing run directory.
- If Metal is unavailable, the MLX CPU backend may be used under an amendment; the rerun tolerance then applies across backends.
- If label first tokens collide for a tokenizer, the labeler stops; no silent fallback.

## Validation scope

- A separately implemented validator (stage 10, a different agent) reads only the per-item label files, this protocol and the paper's definitions, imports nothing from `src/chainerr`, recomputes the forwarding sets, per-pair penalties, the pooled penalty and the ordering means, and must reject planted corruptions (label flips, item order shuffles, confidence perturbations, membership changes).
- Application and publication boundary: tweets, item keys and gold labels stay private (`private/runs/`); public files carry aggregate numbers only. Results apply to four small open models on one English stance task.

## Unrun

At registration: the evaluation-cohort model passes and analysis (commands in Methods), the separate validation, the clean rerun, and everything after them. No result on the evaluation cohort exists.

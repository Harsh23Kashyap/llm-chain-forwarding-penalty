# CLAIMS

Every sentence and number the site or the email may state about this study, written 2026-12-01 (stage 13) and rewritten the same day after the evaluation run. `claims.json` holds the same claims with evidence pointers and display values. A sentence that is not here does not go on the site or into the email.

Rules for the site and email stages:

- Use the text as written. A shortened version must keep every number and the qualifier that goes with it (development slice, exploratory, projected, estimate, descriptive).
- Show each number as it appears in `display_values` (55.70, not 55.7). Spell signs as words (minus 1.06), and avoid number compounds with hyphens, such as "416-tweet", which the claims scan reads as stray numbers.
- C17 and C18 always appear with C19, and any development-slice number always says it comes from the slice.
- The evaluation-cohort claims (C11, C12, C20, C50 to C57) come from `results/extension/run-1/analysis.json`, checked by the separate validation (C55), a second validation by a fresh agent (C58) and the clean rerun (C56). C11 states the primary result with its interval and the missed 5-point target; a shortened version keeps all three.

## Claims

### C1 (locally frozen; site, email)

This study builds on LLM Chain Ensembles for Scalable and Accurate Data Annotation by Farr, Manzonelli, Cruickshank, Starbird and West (IEEE BigData 2024; arXiv 2410.13006v2).

- Evidence: `PROTOCOL.md#Question`, `SOURCES.md#Chosen paper and its artifacts`
- Display values: 2024, 2410.13006v2
- Note: Venue from SOURCES.md; the arXiv v2 text is the version read.

### C2 (locally frozen; site, email)

In a chain ensemble, each link keeps the items it is most confident about and forwards the rest to the next link.

- Evidence: `PROTOCOL.md#Question`, `PROTOCOL.md#Methods`
- Display values: none

### C3 (locally frozen; site, email)

This study asks whether the next link fails more often on the items a link forwards than on the items it keeps, which would mean the links' errors are correlated where the chain relies on them.

- Evidence: `PROTOCOL.md#Question`
- Display values: none

### C4 (locally frozen; site)

For a two-link chain A then B, the forwarding penalty is B's error rate on the items A forwards minus B's error rate on the items A keeps; under random forwarding with the same sizes it is zero in expectation.

- Evidence: `PROTOCOL.md#Hypothesis`, `PROTOCOL.md#Control`
- Display values: none

### C5 (locally frozen; site)

For a two-link chain, the accuracy gain over random forwarding with the same sizes is exactly a selection term plus a transfer term, and the transfer term equals minus the kept share times the forwarded share times the penalty.

- Evidence: `PROTOCOL.md#Hypothesis`
- Display values: none
- Note: Accuracy, not macro F1. Checked in all 12 pairs by the separate validator, on the development slice (C17) and on the evaluation cohort (C55).

### C6 (locally frozen; site, email)

The data are the 4,163 tweets of SemEval-2016 Task 6 (stance) from the official NRC files, split by a fixed hash rule into a development slice of 416 tweets and an evaluation cohort of 3,747 tweets.

- Evidence: `PROTOCOL.md#Data`, `PROTOCOL.md#Evaluation cohort`, `results/dev-1-k4-validation.json#/checks`
- Display values: 4,163, 2016, 6, 416, 3,747
- Note: The validator re-derived the 416 and 3,747 split from the NRC zip.

### C7 (locally frozen; site, email)

The links are four small open models under Apache-2.0 licenses, run locally in 4-bit MLX form: Granite-3.3-2B-Instruct, Qwen2.5-0.5B-Instruct, Qwen2.5-1.5B-Instruct and Qwen3-1.7B.

- Evidence: `PROTOCOL.md#Methods`, `environment/inputs.lock.json`
- Display values: none
- Note: Qwen3-1.7B runs with thinking disabled.

### C8 (actual local execution; site)

A fifth model, SmolLM2-360M-Instruct, was screened on the development slice and dropped before the seal because it labeled all 416 tweets as "for".

- Evidence: `BASELINE_FIDELITY.md#Verdict`, `results/dev/dev-1/analysis.json`
- Display values: 416
- Note: The five-model analysis was not separately validated or rerun.

### C9 (locally frozen; site)

The primary measure is the penalty averaged over the 12 ordered pairs of the four models, with a 95% interval: an interval wider than 6 points is inconclusive, an interval inside plus or minus 3 points is a tie, and a penalty of at least 5 points with the interval above zero counts as correlated.

- Evidence: `PROTOCOL.md#Primary endpoint`, `PROTOCOL.md#Hypothesis`, `PROTOCOL.md#Analysis plan`
- Display values: 12, 95, 6, 3, 5
- Note: Abridged from outcome rules 1 to 3; the site links the full six rules in PROTOCOL.md.

### C10 (locally frozen; site)

The protocol, code, tests and lockfiles were sealed by sha256 on 1 December 2026, before any model labeled an evaluation tweet; this is a local freeze, not a public preregistration.

- Evidence: `results/freeze.json`, `results/exposure-ledger.md`, `PROTOCOL.md#Status at registration`
- Display values: 1, 2026

### C11 (clean rerun; site, email)

On the 3,747 evaluation tweets, the pooled forwarding penalty over the 12 ordered pairs was plus 2.37 points (95% interval plus 1.41 to plus 3.34): the next link failed more often on the tweets a link forwarded, so the links' errors are correlated, but the penalty fell short of the 5-point target.

- Evidence: `results/extension/run-1/analysis.json#/penalty/pooled_penalty`, `results/extension/run-1/analysis.json#/penalty/ci95`, `results/extension/run-1/analysis.json#/verdict`, `results/extension-run-1-validation.json#/passed`, `results/rerun-extension-run-1.json#/matched`, `PROTOCOL.md#Hypothesis`
- Display values: 3,747, 12, 2.37, 95, 1.41, 3.34, 5
- Note: Outcome rule 4 of PROTOCOL.md Hypothesis: interval above 0, penalty under 5 points. Values in points, two decimals.

### C12 (actual local execution; site, email)

The four model passes over those tweets took 29 minutes on an Apple Silicon Mac, 0.47 seconds per tweet for the four models together, against the 30 minutes estimated from the development slice.

- Evidence: `results/extension/run-1/progress.jsonl`, `results/extension-run.json#/model_passes`, `PROTOCOL.md#Costs`
- Display values: 29, 0.47, 30
- Note: 1,755.6 seconds summed over the four model passes in results/extension-run.json (851.5, 138.7, 387.3 and 378.1); 0.4658 seconds per tweet summed over the four labelers' own timings. The pointer to results/extension/run-1/receipts was replaced by the public execute record, because the public build leaves the receipts out.

### C13 (clean rerun; site, email)

On the development slice the reimplementation showed the paper's ordering at this scale: over the 24 chains of length 4, mean macro F1 was 55.70 for the forward chain, 49.85 for random forwarding and 46.42 for the average single link.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_means/4/forward_f1`, `results/dev/dev-1-k4/analysis.json#/baseline_means/4/random_f1`, `results/dev/dev-1-k4/analysis.json#/baseline_means/4/avg_single_f1`, `results/rerun.json#/matched`, `BASELINE_FIDELITY.md#Verdict`
- Display values: 24, 4, 55.70, 49.85, 46.42
- Note: Also recomputed by the separate validator. Show two decimals as written.

### C14 (clean rerun; site)

On the same slice the rank ensemble beat the forward chain by 0.10 points, against 0.72 in the paper, and the slice's 95% interval of minus 1.06 to 1.37 points cannot separate the two.

- Evidence: `results/dev/dev-1-k4/analysis.json#/ordering_bootstrap/ensemble_minus_forward/ci95`, `results/dev/dev-1-k4/analysis.json#/baseline_means/4/ensemble_f1`, `BASELINE_FIDELITY.md#Reported`
- Display values: 0.10, 0.72, 95, 1.06, 1.37
- Note: Paper value from Table I.

### C15 (clean rerun; site)

Only 1 of those 24 chains had a rank-ensemble F1 above its best single link (61.85 against 60.76), while the paper's best stance chain beat its best single model by 1.45 points; our single links are smaller and more uneven, from 27.89 to 60.76 macro F1.

- Evidence: `results/dev/dev-1-k4/analysis.json#/share_len4_ensemble_beats_best_single`, `results/dev/dev-1-k4/analysis.json#/baseline_rows/4`, `results/dev/dev-1-k4/analysis.json#/singles`, `GAP.md#Demonstrated`
- Display values: 1, 24, 61.85, 60.76, 1.45, 27.89
- Note: Paper value from Table III. A difference in setup observed on the slice, not a test.

### C16 (clean rerun; site)

On the slice, random forwarding scored 49.16, 49.69 and 49.85 at chain lengths 2, 3 and 4, against 46.42 for the average single link; the paper's Figure 3 shows random forwarding within about 1 point across chain lengths 1 to 4.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_means`, `BASELINE_FIDELITY.md#Reported`
- Display values: 49.16, 49.69, 49.85, 2, 3, 4, 46.42, 1
- Note: Paper value read from the Figure 3 plot. Slice observation.

### C17 (separately implemented local validation; site, email)

A validator written separately from the analysis code recomputed the development-slice analysis from the raw label files: 119 of 119 gating checks passed, 15 of 15 planted corruptions were rejected, and both gain identities held in all 12 pairs.

- Evidence: `results/dev-1-k4-validation.json#/passed`, `results/dev-1-k4-validation.json#/n_gating_failed`, `results/dev-1-k4-validation.json#/corruption_tests`, `results/dev-1-k4-validation.json#/checks/90`, `results/dev-1-k4-validation.json#/checks/91`
- Display values: 119, 15, 12
- Note: 122 checks in all; the 3 non-gating ones are informational.

### C18 (clean rerun; site, email)

A clean rerun in a fresh environment with the network blocked reproduced the slice exactly: 4 of 4 label files were byte-identical and 1,098 of 1,098 analysis values were equal.

- Evidence: `results/rerun.json#/matched`, `results/rerun.json#/details/model_passes`, `results/rerun.json#/details/analysis_identical_labels/leaves`
- Display values: 4, 1,098

### C19 (separately implemented local validation; site)

These checks cover the development slice only: they show that the pipeline computes what the protocol states and reproduces on this machine; the evaluation run was validated and rerun on its own (C55, C56).

- Evidence: `results/dev-1-k4-validation.json#/scope`, `results/rerun.json#/scope`, `results/extension-run-1-validation.json#/scope`, `results/rerun-extension-run-1.json#/scope`
- Display values: none
- Note: Must sit next to C17 and C18 wherever they appear. results/rerun.json#/scope was written at 02:18 IST, before the evaluation run; its second sentence, that the evaluation run is unrun and was not rerun, is out of date, and rerun records are not rewritten. The evaluation rerun is results/rerun-extension-run-1.json (C56). results/dev-1-k4-validation.json#/scope, written in stage 10 before the evaluation run, likewise still says the evaluation run is unrun; the evaluation validations are C55 and C58.

### C20 (actual local execution; site)

Scaled to 3,747 tweets, the slice's bootstrap spread projected a 95% interval of about plus or minus 0.95 points on the pooled penalty and a minimum detectable penalty of about 1.4 points at 80% power; the evaluation run's interval came out at plus or minus 0.97 points.

- Evidence: `results/dev/dev-1-k4/analysis.json#/projected_at_eval_n/penalty_ci95_halfwidth`, `results/dev/discriminating-power.md`, `results/extension/run-1/analysis.json#/penalty/ci95`
- Display values: 3,747, 95, 0.95, 1.4, 80, 0.97
- Note: The projection was made before the seal; 0.97 is half the width of the measured interval.

### C21 (locally frozen; site, email)

The result applies to four small open models on one English stance task, not to the paper's models (Llama 3.1 8B, Flan-UL2, Mistral-7B, Phi-3-medium and GPT-4o) or to its ideology and misinformation tasks.

- Evidence: `PROTOCOL.md#Question`, `PROTOCOL.md#Validation scope`
- Display values: 3.1

### C22 (locally frozen; site)

Tweets, item keys and gold labels stay private under the dataset's research-use terms; public files carry aggregate numbers only.

- Evidence: `PROTOCOL.md#Data`, `PROTOCOL.md#Validation scope`
- Display values: none

### C23 (locally frozen; site)

The chain code here is a reimplementation written for this study; the paper's repository has no license, so none of its code is used or redistributed.

- Evidence: `BASELINE_FIDELITY.md#Ours`, `GAP.md#Reproducible here`, `results/freeze.json`
- Display values: none

### C24 (unrun; site)

Four checks were not run: a separate validation of the five-model development analysis that includes the dropped model, a spoken screen-reader session, a usability test with people, and hosted page-speed checks.

- Evidence: `FINDINGS.md#Unrun`, `qa/qa-report.json#/unverified`
- Display values: none

### C50 (clean rerun; site, email)

Under the control, random forwarding with the same counts, the 24 chains of length 4 averaged 47.56 macro F1 on the evaluation tweets, against 52.82 for the forward chain and 43.74 for the average single link.

- Evidence: `results/extension/run-1/analysis.json#/baseline_means/4/random_f1`, `results/extension/run-1/analysis.json#/baseline_means/4/forward_f1`, `results/extension/run-1/analysis.json#/baseline_means/4/avg_single_f1`, `results/extension-run-1-validation.json#/passed`, `results/rerun-extension-run-1.json#/matched`
- Display values: 24, 4, 47.56, 52.82, 43.74
- Note: Random forwarding: 20 trials per chain, the paper's own baseline. Under it the penalty is zero in expectation.

### C51 (clean rerun; site)

Averaged over the 12 two-link chains, the accuracy gain over random forwarding was plus 2.79 points: plus 3.39 points from keeping the confident tweets (the selection term) and minus 0.59 points from the correlated errors (the transfer term).

- Evidence: `results/extension/run-1/analysis.json#/mean_selection`, `results/extension/run-1/analysis.json#/mean_transfer`, `results/extension/run-1/analysis.json#/penalty/pairs`, `results/extension-run-1-validation.json#/passed`, `results/rerun-extension-run-1.json#/matched`
- Display values: 12, 2.79, 3.39, 0.59
- Note: Accuracy in points. 2.79 is the sum of the unrounded means, plus 3.385 and minus 0.592, so the rounded terms add to 2.80 (C5).

### C52 (clean rerun; site)

Per pair the penalty ranged from minus 12.65 to plus 12.79 points and was positive in 8 of the 12 pairs; its median was plus 6.36 points over the 6 pairs that join Granite-3.3-2B with a Qwen model, plus 0.84 over the 4 pairs that join a Qwen2.5 model with Qwen3-1.7B, and minus 8.64 over the 2 pairs of Qwen2.5-1.5B with Qwen2.5-0.5B.

- Evidence: `results/extension/run-1/analysis.json#/penalty/pairs`, `results/extension/run-1/analysis.json#/pair_groups`, `results/extension-run-1-validation.json#/passed`, `results/rerun-extension-run-1.json#/matched`
- Display values: 12.65, 12.79, 8, 12, 6.36, 6, 0.84, 4, 8.64, 2
- Note: Descriptive (PROTOCOL.md Secondary measures items 4 and 5); no interval per pair or group.

### C53 (clean rerun; site)

Within each gold class the penalty stayed above zero: plus 7.25 points among the 1,915 tweets labeled against, plus 1.05 among the 939 labeled for and plus 1.07 among the 893 labeled neutral.

- Evidence: `results/extension/run-1/analysis.json#/per_gold_class_penalty`, `results/extension-run-1-validation.json#/passed`, `results/rerun-extension-run-1.json#/matched`
- Display values: 7.25, 1,915, 1.05, 939, 1.07, 893
- Note: Descriptive. Checks that the pooled penalty is not only class composition (PROTOCOL.md Secondary measures item 6).

### C54 (clean rerun; site)

On the chain fixed for the paired tests (Qwen3-1.7B, Granite-3.3-2B, Qwen2.5-1.5B, Qwen2.5-0.5B), the rank ensemble did not differ from its best single link, Qwen3-1.7B (409 against 390 discordant tweets, Holm-adjusted p 0.52), beat its forward chain (183 against 97, p below 0.001), and the forward chain beat random forwarding (737 against 525, p below 0.001).

- Evidence: `results/extension/run-1/analysis.json#/chain_tests`, `results/extension-run-1-validation.json#/passed`, `results/rerun-extension-run-1.json#/matched`, `PROTOCOL.md#Secondary measures`
- Display values: 409, 390, 0.52, 183, 97, 0.001, 737, 525
- Note: Exact McNemar, Holm-adjusted over the three tests; all three clear the 30-pair discordance floor. The third test uses one random draw.

### C55 (separately implemented local validation; site, email)

A validator written separately from the analysis code recomputed the evaluation analysis from the raw label files: 132 of 132 gating checks passed, among them both gain identities in all 12 pairs and the three paired tests, and 19 of 19 planted corruptions were rejected.

- Evidence: `results/extension-run-1-validation.json#/passed`, `results/extension-run-1-validation.json#/n_gating_failed`, `results/extension-run-1-validation.json#/corruption_tests`, `results/extension-run-1-validation.json#/recomputed`
- Display values: 132, 12, 19
- Note: 133 checks in all; the non-gating ones are informational. Written by website/build/eval_check_claims.py.

### C56 (clean rerun; site, email)

A clean rerun of the evaluation run in a fresh environment with the network blocked reproduced it exactly: 4 of 4 label files were byte-identical and 1,108 of 1,108 analysis values were equal.

- Evidence: `results/rerun-extension-run-1.json#/matched`, `results/rerun-extension-run-1.json#/details/model_passes`, `results/rerun-extension-run-1.json#/details/analysis_identical_labels/leaves`
- Display values: 4, 1,108
- Note: Byte identity from the sha256 of the label files in private/runs/. Written by website/build/eval_check_claims.py.

### C57 (clean rerun; site)

On the evaluation tweets the rank ensemble beat the forward chain by 0.66 points of macro F1 on average over the 24 chains of length 4, against 0.72 in the paper, and 5 of those 24 chains had a rank-ensemble F1 above their best single link.

- Evidence: `results/extension/run-1/analysis.json#/baseline_means/4/ensemble_f1`, `results/extension/run-1/analysis.json#/baseline_means/4/forward_f1`, `results/extension/run-1/analysis.json#/share_len4_ensemble_beats_best_single`, `BASELINE_FIDELITY.md#Reported`, `results/extension-run-1-validation.json#/passed`, `results/rerun-extension-run-1.json#/matched`
- Display values: 0.66, 24, 4, 0.72, 5
- Note: Paper value from Table I. 0.66 is the difference of the two means; no interval on the cohort (the ordering bootstrap ran on the slice only).

### C58 (separately implemented local validation; site)

A second validator, written by a fresh agent without reading the analysis code or the first validator, recomputed the evaluation analysis from the raw label files: 807 of 807 gating checks passed, and 17 of 17 planted corruptions were rejected, none by a file hash.

- Evidence: `results/extension-run-1-crosscheck-validation.json#/passed`, `results/extension-run-1-crosscheck-validation.json#/summary`, `results/extension-run-1-crosscheck-validation.json#/independence`, `results/extension-run-1-crosscheck-validation.json#/corruption_note`
- Display values: 807, 17
- Note: 813 checks in all; the 6 non-gating ones are informational, among them the token-id reading of free_token_not_label. Added in the writer pass after the second validation; on the site since the stage 14 to 16 rebuild.

## Not claimed

- The development-slice penalty: pooled plus 1.64 points (95% interval minus 1.27 to plus 4.46), its per-pair values, pair-group medians, per-target and per-class penalties and the Spearman value. These were seen before the seal and are exploratory. `FINDINGS.md` reports them with that label; the site and the email do not use them.
- That any single pair, pair group, target or class differs from another. Those penalties are descriptive and have no intervals (C52, C53).
- Whether the correlated errors come from difficulty that every model shares or from similarity between particular models. The measure cannot separate the two.
- That the chain beats its best single link at this scale. On the fixed chain the rank ensemble did not differ from Qwen3-1.7B (C54), and only 5 of 24 length-4 chains had a higher F1 than their best single link (C57).
- Anything about the paper's models or its ideology and misinformation tasks (C21), and that our results confirm or refute the paper. The paper reports no error-correlation measure.
- Anything about the professor beyond his authorship of the paper. No claim quotes or refers to private correspondence.

## Claims added for the application (stage 14)

Written by `website/build/order_claims.py` from `results/dev/dev-1-k4/analysis.json`, so each value matches the analysis to two decimals. They are development-slice numbers (label `clean rerun`, site only) and carry no penalty values.

### C25 (clean rerun; site)

On the development slice of 416 tweets, the four links alone scored macro F1 60.76 (Qwen3-1.7B), 55.60 (Granite-3.3-2B), 41.42 (Qwen2.5-1.5B) and 27.89 (Qwen2.5-0.5B).

- Evidence: `results/dev/dev-1-k4/analysis.json#/singles/qwen3_17b/macro_f1`, `results/dev/dev-1-k4/analysis.json#/singles/granite33_2b/macro_f1`, `results/dev/dev-1-k4/analysis.json#/singles/qwen25_15b/macro_f1`, `results/dev/dev-1-k4/analysis.json#/singles/qwen25_05b/macro_f1`, `results/rerun.json#/matched`
- Display values: 416, 60.76, 55.60, 41.42, 27.89

### C26 (clean rerun; site)

On the development slice, the order Granite-3.3-2B, Qwen2.5-0.5B, Qwen2.5-1.5B, Qwen3-1.7B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 54.94 for the forward chain, 52.26 for the rank ensemble and 50.33 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/0`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 54.94, 52.26, 50.33

### C27 (clean rerun; site)

On the development slice, the order Granite-3.3-2B, Qwen2.5-0.5B, Qwen3-1.7B, Qwen2.5-1.5B gave its four links 416, 312, 208 and 103 tweets, of which they kept 104, 104, 105 and 103; macro F1 was 52.65 for the forward chain, 51.91 for the rank ensemble and 50.08 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/1`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 103, 104, 105, 52.65, 51.91, 50.08

### C28 (clean rerun; site)

On the development slice, the order Granite-3.3-2B, Qwen2.5-1.5B, Qwen2.5-0.5B, Qwen3-1.7B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 57.07 for the forward chain, 56.84 for the rank ensemble and 50.23 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/2`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 57.07, 56.84, 50.23

### C29 (clean rerun; site)

On the development slice, the order Granite-3.3-2B, Qwen2.5-1.5B, Qwen3-1.7B, Qwen2.5-0.5B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 57.21 for the forward chain, 60.26 for the rank ensemble and 50.01 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/3`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 57.21, 60.26, 50.01

### C30 (clean rerun; site)

On the development slice, the order Granite-3.3-2B, Qwen3-1.7B, Qwen2.5-0.5B, Qwen2.5-1.5B gave its four links 416, 312, 207 and 103 tweets, of which they kept 104, 105, 104 and 103; macro F1 was 53.68 for the forward chain, 55.66 for the rank ensemble and 49.32 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/4`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 207, 103, 104, 105, 53.68, 55.66, 49.32

### C31 (clean rerun; site)

On the development slice, the order Granite-3.3-2B, Qwen3-1.7B, Qwen2.5-1.5B, Qwen2.5-0.5B gave its four links 416, 312, 207 and 104 tweets, of which they kept 104, 105, 103 and 104; macro F1 was 57.38 for the forward chain, 60.55 for the rank ensemble and 50.76 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/5`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 207, 104, 105, 103, 57.38, 60.55, 50.76

### C32 (clean rerun; site)

On the development slice, the order Qwen2.5-0.5B, Granite-3.3-2B, Qwen2.5-1.5B, Qwen3-1.7B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 56.57 for the forward chain, 52.53 for the rank ensemble and 50.14 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/6`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 56.57, 52.53, 50.14

### C33 (clean rerun; site)

On the development slice, the order Qwen2.5-0.5B, Granite-3.3-2B, Qwen3-1.7B, Qwen2.5-1.5B gave its four links 416, 312, 208 and 103 tweets, of which they kept 104, 104, 105 and 103; macro F1 was 54.39 for the forward chain, 51.01 for the rank ensemble and 50.04 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/7`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 103, 104, 105, 54.39, 51.01, 50.04

### C34 (clean rerun; site)

On the development slice, the order Qwen2.5-0.5B, Qwen2.5-1.5B, Granite-3.3-2B, Qwen3-1.7B gave its four links 416, 312, 207 and 104 tweets, of which they kept 104, 105, 103 and 104; macro F1 was 55.86 for the forward chain, 52.72 for the rank ensemble and 49.34 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/8`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 207, 104, 105, 103, 55.86, 52.72, 49.34

### C35 (clean rerun; site)

On the development slice, the order Qwen2.5-0.5B, Qwen2.5-1.5B, Qwen3-1.7B, Granite-3.3-2B gave its four links 416, 312, 207 and 103 tweets, of which they kept 104, 105, 104 and 103; macro F1 was 57.91 for the forward chain, 55.20 for the rank ensemble and 50.03 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/9`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 207, 103, 104, 105, 57.91, 55.20, 50.03

### C36 (clean rerun; site)

On the development slice, the order Qwen2.5-0.5B, Qwen3-1.7B, Granite-3.3-2B, Qwen2.5-1.5B gave its four links 416, 312, 206 and 103 tweets, of which they kept 104, 106, 103 and 103; macro F1 was 54.88 for the forward chain, 52.97 for the rank ensemble and 49.37 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/10`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 206, 103, 104, 106, 54.88, 52.97, 49.37

### C37 (clean rerun; site)

On the development slice, the order Qwen2.5-0.5B, Qwen3-1.7B, Qwen2.5-1.5B, Granite-3.3-2B gave its four links 416, 312, 206 and 103 tweets, of which they kept 104, 106, 103 and 103; macro F1 was 55.32 for the forward chain, 52.33 for the rank ensemble and 49.94 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/11`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 206, 103, 104, 106, 55.32, 52.33, 49.94

### C38 (clean rerun; site)

On the development slice, the order Qwen2.5-1.5B, Granite-3.3-2B, Qwen2.5-0.5B, Qwen3-1.7B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 55.87 for the forward chain, 55.13 for the rank ensemble and 50.49 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/12`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 55.87, 55.13, 50.49

### C39 (clean rerun; site)

On the development slice, the order Qwen2.5-1.5B, Granite-3.3-2B, Qwen3-1.7B, Qwen2.5-0.5B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 56.81 for the forward chain, 59.25 for the rank ensemble and 48.85 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/13`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 56.81, 59.25, 48.85

### C40 (clean rerun; site)

On the development slice, the order Qwen2.5-1.5B, Qwen2.5-0.5B, Granite-3.3-2B, Qwen3-1.7B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 54.73 for the forward chain, 53.99 for the rank ensemble and 49.73 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/14`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 54.73, 53.99, 49.73

### C41 (clean rerun; site)

On the development slice, the order Qwen2.5-1.5B, Qwen2.5-0.5B, Qwen3-1.7B, Granite-3.3-2B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 57.10 for the forward chain, 55.60 for the rank ensemble and 50.38 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/15`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 57.10, 55.60, 50.38

### C42 (clean rerun; site)

On the development slice, the order Qwen2.5-1.5B, Qwen3-1.7B, Granite-3.3-2B, Qwen2.5-0.5B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 55.14 for the forward chain, 59.84 for the rank ensemble and 49.56 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/16`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 55.14, 59.84, 49.56

### C43 (clean rerun; site)

On the development slice, the order Qwen2.5-1.5B, Qwen3-1.7B, Qwen2.5-0.5B, Granite-3.3-2B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 54.97 for the forward chain, 57.12 for the rank ensemble and 50.16 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/17`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 54.97, 57.12, 50.16

### C44 (clean rerun; site)

On the development slice, the order Qwen3-1.7B, Granite-3.3-2B, Qwen2.5-0.5B, Qwen2.5-1.5B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 53.70 for the forward chain, 55.89 for the rank ensemble and 48.95 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/18`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 53.70, 55.89, 48.95

### C45 (clean rerun; site)

On the development slice, the order Qwen3-1.7B, Granite-3.3-2B, Qwen2.5-1.5B, Qwen2.5-0.5B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 57.69 for the forward chain, 61.85 for the rank ensemble and 49.42 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/19`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 57.69, 61.85, 49.42

### C46 (clean rerun; site)

On the development slice, the order Qwen3-1.7B, Qwen2.5-0.5B, Granite-3.3-2B, Qwen2.5-1.5B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 54.38 for the forward chain, 53.92 for the rank ensemble and 49.48 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/20`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 54.38, 53.92, 49.48

### C47 (clean rerun; site)

On the development slice, the order Qwen3-1.7B, Qwen2.5-0.5B, Qwen2.5-1.5B, Granite-3.3-2B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 54.91 for the forward chain, 54.06 for the rank ensemble and 49.67 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/21`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 54.91, 54.06, 49.67

### C48 (clean rerun; site)

On the development slice, the order Qwen3-1.7B, Qwen2.5-1.5B, Granite-3.3-2B, Qwen2.5-0.5B gave its four links 416, 312, 208 and 104 tweets, of which they kept 104, 104, 104 and 104; macro F1 was 57.20 for the forward chain, 60.70 for the rank ensemble and 50.00 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/22`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 104, 57.20, 60.70, 50.00

### C49 (clean rerun; site)

On the development slice, the order Qwen3-1.7B, Qwen2.5-1.5B, Qwen2.5-0.5B, Granite-3.3-2B gave its four links 416, 312, 208 and 103 tweets, of which they kept 104, 104, 105 and 103; macro F1 was 56.45 for the forward chain, 57.67 for the rank ensemble and 50.01 for random forwarding with the same sizes.

- Evidence: `results/dev/dev-1-k4/analysis.json#/baseline_rows/4/23`, `results/rerun.json#/matched`, `results/dev-1-k4-validation.json#/passed`
- Display values: 416, 312, 208, 103, 104, 105, 56.45, 57.67, 50.01

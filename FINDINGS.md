# FINDINGS: forwarding penalty in an LLM chain ensemble

Written 2026-12-01 (stage 12), rewritten the same day after the evaluation run and updated after its second validation. Paper: LLM Chain Ensembles for Scalable and Accurate Data Annotation, by Farr, Manzonelli, Cruickshank, Starbird and West (arXiv 2410.13006v2). Protocol: `PROTOCOL.md`, sealed 2026-12-01T01:32:47+0530 (`results/freeze.json`). Run: `run-1`, the two `PROTOCOL.md` Methods commands in one heavy-job slot (`scripts/extension_run.sh`, log `results/logs/extension_run-1.attempt2.log`): model passes 03:52:55 to 04:22:11 IST, analysis 04:22:11 to 04:22:15 IST, both exit 0. Outputs: `results/extension/run-1/analysis.json`, progress and one receipt per model pass in `results/extension/run-1/`; per-item labels in `private/runs/extension/run-1/`.

## Primary result

On the 3,747 evaluation tweets, the pooled forwarding penalty over the 12 ordered pairs was plus 2.37 points, with a 95% interval of plus 1.41 to plus 3.34 points (stratified bootstrap, 2,000 resamples, SD 0.48 points). The next link's error rate on the tweets a link forwarded was 2.37 points higher than on the tweets that link kept. Label: `clean rerun` (C11). Two validators written separately from the analysis code recomputed it from the raw labels (C55, C58), and the clean rerun reproduced it exactly (C56).

Under the outcome rules in `PROTOCOL.md` Hypothesis, rule 4 applies: the interval is above 0 and the penalty is under 5 points, so the links' errors are correlated, below the target. The interval is 1.93 points wide, inside the 6-point precision floor. Its upper end, plus 3.34, lies outside the plus or minus 3 tie margin, so the result is not a tie. The 5-point target is missed: the whole interval lies below 5.

For the two-link chains, the accuracy gain over random forwarding with the same sizes averaged plus 2.79 points over the 12 pairs: a selection term of plus 3.39 points and a transfer term of minus 0.59 points (C51; unrounded plus 3.385 and minus 0.592, so the rounded terms add to 2.80). The transfer term is minus the kept share times the forwarded share times the penalty (C5), so the correlated errors cost 0.59 of the 3.39 points that keeping the confident items gained.

## Control

- Random forwarding with the same retention sizes, 20 trials per chain, the paper's own baseline. Under it the penalty is zero in expectation and the transfer term is zero. Over the 24 length-4 chains, mean macro F1 was 47.56 for random forwarding against 52.82 for the forward chain, 53.48 for the rank ensemble and 43.74 for the average single link (C50, C57).
- The better single link, for chain gains. Six of the 12 two-link chains beat the more accurate of their two links (gain from minus 12.73 to plus 3.76 points; the six losses all include Qwen2.5-0.5B). On the chain fixed for the paired tests, the rank ensemble did not differ from its best single link, Qwen3-1.7B: 409 against 390 discordant tweets, Holm-adjusted p 0.52 (C54).

## Secondary measures (evaluation cohort)

Descriptive unless stated, as `PROTOCOL.md` Secondary measures fixes them.

1. Paper ordering, mean macro F1 over all chains of each length (12, 24 and 24 chains):

   | Length | Average single link | Random forwarding | Forward chain | Rank ensemble | Best single link |
   |---|---|---|---|---|---|
   | 2 | 43.74 | 46.73 | 50.08 | 50.59 | 51.96 |
   | 3 | 43.74 | 47.34 | 52.05 | 52.74 | 55.30 |
   | 4 | 43.74 | 47.56 | 52.82 | 53.48 | 55.60 |

   The rank ensemble beat the forward chain by 0.66 points at length 4 (paper 0.72). The ensemble beat its best single link in 5 of the 24 length-4 chains, all five with Qwen2.5-0.5B as the last link (best: Granite-3.3-2B, Qwen2.5-1.5B, Qwen3-1.7B, Qwen2.5-0.5B at 57.18 against 55.60).
2. Paired tests on the fixed chain Qwen3-1.7B, Granite-3.3-2B, Qwen2.5-1.5B, Qwen2.5-0.5B (exact McNemar, Holm-adjusted over the three; every test clears the 30-pair discordance floor):
   - rank ensemble against its best single link, Qwen3-1.7B: 409 tweets only the ensemble got right, 390 only Qwen3-1.7B got right, p 0.52 after adjustment; no difference.
   - rank ensemble against the forward chain: 183 against 97, adjusted p 6.2 x 10^-7; the ensemble is better (58.69% against 56.39% accuracy).
   - forward chain against one fixed random-forwarding draw: 737 against 525, adjusted p 7.9 x 10^-9; the forward chain is better.
3. Selection and transfer: means over the 12 pairs plus 3.39 and minus 0.59 points (above). Per pair, transfer equals minus the kept share times the forwarded share times the penalty; kept and forwarded halves hold 1,866 to 1,881 tweets each.
4. Per pair, the penalty ran from minus 12.65 to plus 12.79 points and was positive in 8 of the 12 pairs; the phi correlation of the two links' error indicators ran from minus 0.35 to plus 0.36. The Spearman correlation between penalty and the two-link chain's accuracy gain over its better link is 0.3007; on the cohort the 12 pairs have no tied penalties or gains in exact arithmetic, so the tie rule that mattered on the slice changes nothing here (the validator's tie-merged value is the same). Twelve dependent pairs, so no significance claim (H2).
5. Pair groups, median penalty: plus 6.36 points over the 6 pairs that join Granite-3.3-2B with a Qwen model, plus 0.84 over the 4 pairs of a Qwen2.5 model with Qwen3-1.7B, minus 8.64 over the 2 pairs of Qwen2.5-1.5B with Qwen2.5-0.5B (C52).
6. Per target (tweets, pooled penalty in points): Atheism 652, plus 1.07; Climate Change is a Real Concern 497, plus 5.09; Feminist Movement 860, plus 4.14; Hillary Clinton 882, plus 4.40; Legalization of Abortion 856, plus 0.61. Per gold class: against 1,915, plus 7.25; for 939, plus 1.05; neutral 893, plus 1.07 (C53). The penalty stays positive within every class, so it is not only class composition. Ensemble Favg (mean F1 of for and against) on the fixed chain: 59.12. Share of tweets whose unconstrained first token is not a label word, counting a token as a label word when it matches one with case and spaces ignored ("For" and "Against" count): Granite-3.3-2B 100%, Qwen3-1.7B 55.51%, Qwen2.5-0.5B 19.35%, Qwen2.5-1.5B 1.39%. Counted by the three label token ids instead, Qwen2.5-0.5B would be at 45.10% and Qwen2.5-1.5B at 31.28%, with Granite and Qwen3 unchanged (second validation). `PROTOCOL.md` says "label word", so the word reading is the reported one.

## Checks that passed

- Separate validation of the evaluation run (label `separately implemented local validation`; `results/extension-run-1-validation.json`, C55). The standard-library validator, which imports nothing from `src/chainerr`, recomputed the analysis from the four raw label files: 132 of 132 gating checks pass (133 checks in all), and 19 of 19 planted corruptions were rejected, each by at least one check that is not a hash. Exact to 1e-9: the pooled penalty, all 12 pairs with their kept and forwarded sizes, selection, transfer, accuracies, gains and phi, all 60 chain rows, the pair-group medians, the per-target and per-class penalties, both gain identities in all 12 pairs, and the paired tests (discordant counts, exact McNemar p, the Holm adjustment and the 30-pair floor). With its own 2,000 bootstrap draws its interval was plus 1.44 to plus 3.29 points against the reported plus 1.41 to plus 3.34, its SD 0.47 against 0.48 points, and its verdict the same. The forward-against-random test uses the producer's single random draw; its discordant count (1,262) and the draw's correct count (1,901) lie 1.74 and 0.37 SD from the means of the validator's 200 draws.
- Second validation by a fresh agent (label `separately implemented local validation`; `results/extension-run-1-crosscheck-validation.json`, C58). `validate/crosscheck_eval.py` was written from `PROTOCOL.md`, the NRC zip, the label files, `progress.jsonl` and the field names of `analysis.json`, without reading `src/chainerr`, `scripts/` or the first validator, and imports nothing from the package. 807 of 807 gating checks pass (813 in all), and 17 of 17 planted corruptions were rejected (8 on the label files, 9 on the analysis), none by a file hash. Exact to 1e-9 from the raw labels: the pooled penalty, all 12 pairs, the 4 single links, all 60 chain rows except random forwarding, the Spearman value, the per-target and per-class penalties, and the discordant counts, exact McNemar p and Holm values of the three paired tests. With its own 2,000 bootstrap draws (seed 4417) its interval was plus 1.47 to plus 3.28 points and its SD 0.46 points, with the same rule 4. Random forwarding was within 5 standard errors of its 200 draws for 60 of 60 chains (worst z 2.99). It also found the clean rerun's 4 label files byte-identical to `run-1` and both rerun analyses equal to `run-1` in 1,108 of 1,108 values.
- Clean rerun of the evaluation run (label `clean rerun`; `results/rerun-extension-run-1.json`, C56). One heavy job (`tools/eval_checks_and_qa.sh`, rerun 06:34:03 to 07:05:03 IST) built a fresh venv from `environment/uv.lock` with the uv cache off (its 50-line freeze equals the original venv's), checked the inputs offline, and ran the four model passes in a no-network sandbox with an empty environment, `python -B` and empty bytecode, Hugging Face and XDG cache directories (0 files in each afterwards). The 4 label files are byte-identical to `run-1` (3,747 of 3,747 rows each), and the analysis equals `results/extension/run-1/analysis.json` in 1,108 of 1,108 values, from the original labels and from the rerun labels alike: pooled-penalty difference 0.0, same interval, same verdict. Model passes took 868, 149, 407 and 375 seconds. The 531 MB fresh venv was deleted after the comparison.
- The same two checks on the development slice still stand: 119 of 119 gating checks and 15 of 15 corruptions (C17), and 4 of 4 byte-identical label files with 1,098 of 1,098 equal values (C18). `results/rerun.json`, the record the rerun gate reads, is that slice rerun. Its scope line was written at 02:18 IST, before the evaluation run, and still says the evaluation run is unrun; rerun records are not rewritten, so it stays. The evaluation rerun is `results/rerun-extension-run-1.json`.

Together they show that the analysis computes what the protocol states, independently of the producer's code, and that the run reproduces bit for bit on this laptop. They do not show that it reproduces on other hardware.

## Development slice (416 tweets, exploratory)

The slice served the baseline check and the precision projection before the seal. Its numbers were seen before the seal and are not results.

- Baseline fidelity: all four checks stated before the run hold for the four kept models (`BASELINE_FIDELITY.md`). The forward chain beat the average single link by 9.28 points (95% interval 6.47 to 11.80; paper 2.39) and random forwarding by 5.85. The rank ensemble beat the forward chain by 0.10 points (interval minus 1.06 to plus 1.37; paper 0.72), which the slice could not separate from zero. On the cohort the same difference is 0.66 points.
- Pooled forwarding penalty on the slice: plus 1.64 points, 95% interval minus 1.27 to plus 4.46, inconclusive under rule 6. It lies inside the cohort's interval of plus 1.41 to plus 3.34.
- Precision: the slice projected a 95% half-width of 0.95 points at 3,747 tweets and a minimum detectable penalty of about 1.4 points (80% power, two-sided 5%). The measured half-width is 0.97 points (C20).

## What failed

- The 5-point target. The penalty is above zero at this scale but smaller than the target the protocol set for "correlated, meeting the target".
- SmolLM2-360M-Instruct failed fidelity check 4 on the slice. It labeled all 416 tweets "for", and its accuracy on its most confident third (23.2%) was below its accuracy on the rest (30.9%). It was dropped before the seal under the rule written before the run.
- The first stage 9 attempt never started: the labels job was queued at 01:37:31 IST and cancelled at 01:48:31 IST while it waited for a heavy-job slot, with the laptop on battery at 6% (`results/logs/extension_run-1_labels.log`, exit 143). No runner started and no run directory existed, so `run-1` was still unused and no amendment was needed; the second attempt ran under the same name.
- On the slice, `spearman_penalty_vs_gain` ordered exactly tied values by floating-point rounding (0.2797, or 0.2729 with ties merged). The protocol fixes no tie rule; on the cohort there are no ties, so the reported 0.3007 needs no second value.

## Differences from the paper

- Scale: four 4-bit models of 0.5B to 2B parameters, with single-link macro F1 on the cohort from 28.80 (Qwen2.5-0.5B) to 55.60 (Qwen3-1.7B), in place of Llama 3.1 8B, Flan-UL2, Mistral-7B, Phi-3-medium and GPT-4o. Absolute F1 values are not comparable.
- Chain against best single link: 5 of the 24 length-4 chains had a rank-ensemble F1 above their best single link on the cohort (1 of 24 on the slice), and on the fixed chain the ensemble did not differ from Qwen3-1.7B. The paper's Production Chain 1 beat its best single LLM on stance by 1.45 points. Our links are smaller and more uneven, so we treat this as a difference in setup.
- Random forwarding scored 46.73, 47.34 and 47.56 at chain lengths 2, 3 and 4 on the cohort, against 43.74 for the average single link. The paper's Figure 3 shows random forwarding within about 1 point across chain lengths 1 to 4.
- The forward chain beat the average single link by 9.09 points at length 4 (paper 2.39), and the rank ensemble beat the forward chain by 0.66 points (paper 0.72).
- The paper reports no error-correlation measure, so no number here contradicts it. `sensitive_finding` is false in `LOCAL_STATUS.json`.

## Limits

- One task (stance, SemEval-2016 Task 6, English tweets) and four small open models. The result does not carry over to the paper's models or to its ideology and misinformation tasks.
- A positive penalty cannot by itself tell difficulty that every model shares from similarity between particular models. The pair groups and the per-class and per-target penalties bear on that only descriptively, with no interval.
- The tweets have been public since 2016 and may be in the pretraining data of all four models. That applies to every method and control equally.
- Five targets are too few for a cluster bootstrap. The bootstrap is stratified by target, and per-target penalties are descriptive.
- Forwarding sets are fixed on the full cohort, so the interval is conditional on the cohort's thresholds.
- One run on one machine. The clean rerun repeats it in a fresh environment on the same laptop, not on other hardware.
- The freeze is local (sha256 of 19 files); nothing was preregistered publicly. The slice numbers above were seen before the seal (`results/exposure-ledger.md`).
- Label-word scoring follows the paper's open-model path but ignores the option letter some models prefer: Granite's unconstrained first token was not a label word on 3,747 of 3,747 cohort tweets.
- arXiv v2 was read, not the IEEE version. The novelty check rests on abstracts of the 21 citing works and of the prior work, not their full texts.
- Peak memory of the model passes was not measured.

## Unrun

1. Validation of the five-model slice analysis `results/dev/dev-1/analysis.json`, which includes the dropped SmolLM2-360M.
2. On the site: a spoken screen-reader session (VoiceOver or NVDA), a usability test with people, and hosted PageSpeed reports (the Lighthouse numbers are a localhost lab run).
3. A second clean rerun of the evaluation cohort on this laptop, about 30 minutes of model passes: `cd toolkit && python3 -m prt heavy -- python3 <pkg>/validate/rerun_clean_eval.py --name rerun-2 --original run-1`, then `cd <pkg> && python3 validate/compare_rerun_eval.py --name rerun-2 --original run-1 --out results/rerun-extension-run-1.recheck.json`.
4. The rerun on other hardware; a match there would support the label `fresh reproduced`: `codex-tasks.json` steps 15 to 17 (optional), starting with `python3 validate/rerun_clean_eval.py --name codex-1 --original run-1`.
5. A site rebuild and QA run that carry the C12 evidence pointer change and the new claim C58 into `website/dist/data.json`.

# SUBSTANCE

## What an expert learns

In a two-link confidence-forwarding chain the accuracy gain over random forwarding is exactly a selection term plus a transfer term equal to minus the kept share times the forwarded share times the forwarding penalty, and for four small open models on 3,747 stance tweets the penalty was plus 2.37 points (95% interval plus 1.41 to plus 3.34), so the correlated errors cost the two-link chains 0.59 of the 3.39 accuracy points that keeping the confident tweets gained.

## Strongest objection

Four 4-bit models of 0.5B to 2B parameters on one stance task stand in poorly for the paper's links. On the evaluation cohort only 5 of the 24 length-4 chains had a rank-ensemble F1 above their best single link (C57), and on the fixed chain the rank ensemble did not differ from Qwen3-1.7B (409 against 390 discordant tweets, Holm-adjusted p 0.52). A penalty measured here may describe weak models that fail on the same hard tweets rather than the chains the paper recommends.

The penalty also cannot tell difficulty that every model shares apart from similarity between particular models. The pair groups differ in sign (median plus 6.36 points over the six pairs that join Granite-3.3-2B with a Qwen model, minus 8.64 over the two pairs of Qwen2.5-1.5B with Qwen2.5-0.5B), so the penalty depends on which two models are paired. This design cannot say whether that comes from model similarity or from how each model's confidence tracks difficulty: each group holds 2 to 6 dependent pairs and has no interval.

## Auditor verdict

Accept: not thin. Checked 2026-12-01 from 11:05 IST by a fresh auditor who did not build the package (stages 17 and 20, fourth pass, after the site stage added the font license texts). The two sections above are unchanged since the 10:21 verdict; I checked every number in them against the evidence again.

- The first sentence matches the sealed run: penalty 0.023690 with interval 0.014064 to 0.033396 (`results/extension/run-1/analysis.json`, C11), mean selection term 0.033852 and mean transfer term minus 0.005923 over the 12 pairs (C51), so the transfer term takes 0.59 of the 3.39 points. Rule 4 of PROTOCOL.md Hypothesis follows from the two numbers in the fixed order: the interval is 1.93 points wide (rule 1 no), its upper end 3.34 lies outside plus or minus 3 (rule 2 no), the penalty is under 5 (rule 3 no), and the interval lies above 0 (rule 4 yes).
- The number does not rest on one implementation: two validators recomputed it from the raw label files (132 of 132 and 807 of 807 gating checks, 19 of 19 and 17 of 17 planted corruptions rejected; C55, C58), and the clean rerun gave 1,108 of 1,108 equal analysis values (C56).
- What an expert gets that the paper does not give: one signed number, with an interval, for how much the next link's errors pile up on the items a link forwards, and the share of the chain's gain that this costs. The answer is a small penalty whose whole interval lies above zero, not a tie and not 5 points.
- The objection is the right one and stays open: weak links (5 of 24 length-4 rank ensembles above their best single link, C57; on the fixed chain the ensemble did not differ from Qwen3-1.7B, 409 against 390, C54), one task, and no way in this design to tell shared difficulty from similarity between particular models, while the pair-group medians differ in sign (plus 6.36 over 6 pairs, minus 8.64 over 2; C52).
- This verdict covers substance only; it does not clear the package for external sharing, which needs Harsh's approval.

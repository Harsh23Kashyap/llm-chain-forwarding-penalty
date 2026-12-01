# IDEAS

Every candidate keeps the paper's chain (confidence gap, n/m forwarding, rank ensemble) as the baseline and runs on SemEval-2016 stance with the same small open models (five were screened on the development slice; four were kept, see `BASELINE_FIDELITY.md`).

## Candidates

1. Forwarding penalty (chosen). For each ordered pair of links (A, B), compare B's error rate on the items A forwards with B's error rate on the items A keeps. Under independent errors the two rates are equal; a positive difference is the cost of correlated errors. Split the chain's gain over random forwarding into a selection term (A keeps items it gets right) and a transfer term (B's accuracy on A's forwarded items against its overall accuracy). Direct test of whether the links' errors are correlated; no extra model calls.
2. Agreement forwarding as a control. Forward an item when two cheap links disagree instead of when one link is unsure, at the same forwarding budget. Agreement-based cascading (https://arxiv.org/abs/2407.02348) already proposes this for cascades, so here it would be a control, and it costs a second pass per item at the first stage.
3. Calibrated ranks for the backward pass. Replace rank normalization with per-link isotonic calibration fitted on a labeled development slice, testing the paper's stated limitation that later-link ranks compare poorly. Needs gold labels the method otherwise does not use, so the strongest equally informed control is choosing the chain by development-slice F1.
4. Streaming thresholds. Fix each link's forwarding threshold on the first 10% of items and apply it to the rest, measuring the F1 lost against batch percentiles (the paper's first stated limitation). Useful, but it does not address the question of correlated errors.
5. Correlation-aware link order. Order links by low error overlap on a small labeled slice instead of by accuracy. Likely dominated by its equally informed control (choose the order with the best slice F1), so a null result would say little.
6. Family manipulation. Pair a first link with a second link from the same series (Qwen2.5-1.5B then Qwen2.5-0.5B) or another vendor (Granite), as a manipulation of error correlation. Kept as a secondary contrast inside idea 1, because family also changes accuracy.
7. Label-token scoring check. Measure how often the argmax over the three label tokens differs from the model's unconstrained first token (`READ_COVERAGE.json` open question 10). A fidelity diagnostic, not an extension.

## Novelty check

Searched 2026-12-01 for about 10 minutes: OpenAlex works citing the paper (21 found for OpenAlex id `W4406459039`), the authors' later arXiv papers, and the closest work on correlated LLM errors and cascade deferral. The arXiv abstracts of seven close papers were read (2506.07962, 2502.04313, 2307.02764, 2305.05176, 2407.02348, 2404.10136 and the citing paper 2501.08413); full texts were not.

| Work | What it does | Overlap with idea 1 |
|---|---|---|
| Kim et al. 2025, https://arxiv.org/abs/2506.07962 | Error correlation across over 350 LLMs; 60% agreement when both err on one leaderboard | Shows errors correlate; no chains, no forwarding |
| Goel et al. 2025, https://arxiv.org/abs/2502.04313 | CAPA error-overlap similarity; correlated failures in AI oversight | Similarity metric; no chains |
| Jitkrittum et al. 2023, https://arxiv.org/abs/2307.02764 | When confidence-based deferral fails in classifier cascades (specialist downstream models, label noise, shift) | Theory of deferral; no measurement on LLM annotation chains or rank ensembles |
| Chen et al. 2023 (FrugalGPT), https://arxiv.org/abs/2305.05176 | LLM cascade that learns which models to query per item, to cut cost | No error dependence measure in the abstract |
| Kolawole et al. 2024, https://arxiv.org/abs/2407.02348 | Routes on agreement between ensembles at each cascade level | Uses agreement as the signal; abstract reports no deferred-item error rate |
| Farr, Cruickshank et al. 2024, https://arxiv.org/abs/2410.13047 | Confidence measures for one LLM at a time | Same authors; single model |
| 21 works citing the paper (OpenAlex) | Titles and the 18 available abstracts screened | No abstract mentions error correlation; three mention agreement or disagreement; full texts not read |

Result: no work found that measures, inside an LLM chain ensemble, the next link's error rate on forwarded against kept items. The idea is a measurement and decomposition, not a new method; prior work on correlated LLM errors (Kim et al.) predicts a positive penalty, so the contribution is its size inside this method and how much of the chain's gain it removes.

## Chosen hypothesis

Mechanism: a link forwards the items it is least sure about. If the next link's errors are correlated with the first link's uncertainty, the next link fails more often on exactly those items, and the chain's gain over random forwarding is smaller than what selection alone would give.

- H1 (penalty). On the evaluation cohort, pooled over all 12 ordered pairs of the four kept models, B's error rate on the half of items A forwards exceeds B's error rate on the half A keeps. Under random forwarding with the same sizes the difference is zero in expectation.
- Outcomes that can be told apart:
  - Correlated: pooled penalty of at least 5 percentage points with the 95% interval above zero; the transfer term is then negative and the chain's gain over random forwarding is smaller than the selection term.
  - Not correlated: the 95% interval of the pooled penalty lies inside plus or minus 3 points (the equivalence margin), and the transfer term ties with zero.
  - A penalty above zero but under 5 points is "correlated, below the target"; a penalty below zero means the next link does better on forwarded items; an interval wider than 6 points, or any other case, is inconclusive. The order of these rules is fixed in `PROTOCOL.md`.
- H2 (secondary, descriptive across the 12 pairs). Pairs with a larger penalty have a smaller 2-link chain gain over their better single link (Spearman correlation below zero), and same-series pairs (Qwen2.5-1.5B with Qwen2.5-0.5B) have a larger penalty than different-vendor pairs. Twelve pairs that share models are not independent, so H2 is reported without a significance claim.

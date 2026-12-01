# GAP: LLM Chain Ensembles (arXiv 2410.13006v2)

Written 2026-12-01 from the full read recorded in `READ_COVERAGE.json` (9 of 9 pages, 3 of 3 figures, Tables I to V) and the private code read at commit 37d946b.

## Demonstrated

- Method. A chain of m LLM links labels every item zero-shot. Each link scores its label by the gap between the two highest label-token log probabilities (Eq. 1), keeps its most confident share of the items that reach it and forwards the rest. The released code keeps `len(items reaching link i) // (m - i)` items at 0-based link i, so every link keeps n/m items; the page-3 text states a different fraction. The rank ensemble (Eqs. 2 and 3) then gives each item the label of the link with the highest normalized confidence rank among the links that saw it.
- Data. Three tasks: stance on SemEval-2016 Task 6 (4,163 tweets; the counts match trial, training and test files together: 100 + 2,814 + 1,249), ideology on IBC (4,326 sentences) and misinformation on Misinfo Reaction Frames (the paper says 25k headlines; the repo copy has 19,897 rows).
- Models. Llama 3.1 8B Instruct, Flan-UL2, Mistral-7B Instruct, Phi-3-medium and GPT-4o, one prompt per task shared by all models, simple zero-shot prompting.
- Results. Table I, mean macro F1 over the 120 ordered chains of length 4, stance: 69.35 for the average single LLM, 71.74 for the forward chain, 72.46 for the chain ensemble. Ideology: 54.31, 57.10, 57.67. Misinformation: 71.30, 74.29, 75.04. Figure 3: random forwarding at the same retention sizes stays within about 1 F1 point across chain lengths, while the forward chain and the rank ensemble rise with length. Production Chain 1 on stance (Table III): 78.20 against 76.75 for the best single LLM (GPT-4o), a gap of 1.45 points, and 73.93 for random forwarding.
- Assumptions. Every link labels the whole batch before thresholds exist (batch percentiles). Confidence ranks are treated as comparable across models after rank normalization. Item difficulty is not modelled: the method assumes the next link can be right where the previous link was unsure.

## Reproducible here

- R2 reimplementation of the confidence score, the n/m forwarding rule, the forward chain, the rank ensemble and random forwarding, written from the paper and the code read, with no code copied (the repo has no license).
- R4 scaled down: four small open instruct models (Qwen2.5-0.5B, Qwen2.5-1.5B, Qwen3-1.7B and Granite-3.3-2B; Apache-2.0, 4-bit MLX safetensors; SmolLM2-360M was screened on the development slice and dropped) in place of the paper's five, one forward pass per item, label-token logits read from the full vocabulary as in the paper's open-model path. Stance only, on the official NRC files (all 4,163 tweets as in the paper), because the IBC copy has unverified terms and three tasks do not fit the budget.
- Not reproducible here: GPT-4o and Flan-UL2 arms (paid API; 20B weights), the ideology and misinformation tasks, the paper's absolute F1 values (different models), and the token-price cost table.

## Weakness

- The chain gains only where the next link is right on the items the previous link forwards. The paper never measures this. If the links fail on the same tweets, forwarding sends a hard item to a model that is also likely to fail on it, and the chain's gain over random forwarding shrinks to what confidence selection alone buys.
- The reported spread is across chain permutations, not across resamples of items, so no reported gain has a confidence interval. The best-single-LLM gaps are 1.45, 1.71 and 1.89 F1 points.
- Smaller points: thresholds need the whole batch; ranks may not be comparable across links; the prompt, quantization and Mistral version are not fully stated (`READ_COVERAGE.json` open questions 3 and 4).

## Prior work

- Kim, Garg, Peng and Garg, "Correlated Errors in Large Language Models" (ICML 2025, https://arxiv.org/abs/2506.07962): over 350 LLMs agree on 60% of items where both err on one leaderboard; shared provider and architecture raise correlation. They do not study confidence chains or forwarding.
- Goel et al., "Great Models Think Alike and this Undermines AI Oversight" (https://arxiv.org/abs/2502.04313): CAPA, an error-overlap similarity metric; complementary knowledge drives weak-to-strong gains. No chains.
- Jitkrittum et al., "When Does Confidence-Based Cascade Deferral Suffice?" (NeurIPS 2023, https://arxiv.org/abs/2307.02764): characterizes when confidence deferral is suboptimal, for example when downstream models are specialists. Their analysis covers classifier cascades, not label-token confidence in LLM annotation chains with a rank ensemble.
- Cascades that route by confidence or agreement: FrugalGPT (https://arxiv.org/abs/2305.05176), token-level uncertainty for LM cascades (https://arxiv.org/abs/2404.10136), agreement-based cascading (https://arxiv.org/abs/2407.02348). These choose when to defer; their abstracts report no comparison of the next model's error rate on deferred items with its error rate on kept items (full texts not read).
- Works citing the chain paper: OpenAlex lists 21 (queried 2026-12-01). Of the 18 with abstracts, none mentions error correlation; three mention agreement or disagreement among labelers. Full texts were not read, so a measurement inside one of them cannot be ruled out.
- The authors' later work on this line, the confidence-measures paper (https://arxiv.org/abs/2410.13047), compares confidence measures for one model at a time, not across links.

## Outcomes

- Useful: a measured forwarding penalty with a 95% interval on the evaluation cohort, its split into a selection term and a transfer term of the chain's gain over random forwarding, and the reproduction verdict for the paper's ordering at our scale. Either sign of the penalty answers the question.
- Tie: the next link's error rate on forwarded and kept items differs by less than the equivalence margin fixed in `PROTOCOL.md` (the errors are not correlated at this scale, within the margin).
- Failure: the baseline ordering does not appear at our scale (then the extension is not interpretable), or intervals are too wide to separate a penalty from a tie (inconclusive, never favourable).

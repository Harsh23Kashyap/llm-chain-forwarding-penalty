# Forwarding penalty in LLM chain ensembles

An independent study of LLM Chain Ensembles for Scalable and Accurate Data Annotation by Farr, Manzonelli, Cruickshank, Starbird and West (IEEE BigData 2024; arXiv 2410.13006v2).

## Result

On the 3,747 evaluation tweets, the pooled forwarding penalty over the 12 ordered pairs was plus 2.37 points (95% interval plus 1.41 to plus 3.34): the next link failed more often on the tweets a link forwarded, so the links' errors are correlated, but the penalty fell short of the 5-point target (claim C11, label `clean rerun`). Under the control, random forwarding with the same counts, the 24 chains of length 4 averaged 47.56 macro F1 on the evaluation tweets, against 52.82 for the forward chain and 43.74 for the average single link (C50). Averaged over the 12 two-link chains, the accuracy gain over random forwarding was plus 2.79 points: a selection term of plus 3.39 points and a transfer term of minus 0.59 points, which is what the correlated errors cost (C51). The four model passes over those tweets took 29 minutes on an Apple Silicon Mac (C12).

## The question

In a chain ensemble, each link keeps the items it is most confident about and forwards the rest to the next link (C2). This study asks whether the next link fails more often on the items a link forwards than on the items it keeps, which would mean the links' errors are correlated where the chain relies on them (C3).

For a two-link chain A then B, the forwarding penalty is B's error rate on the items A forwards minus B's error rate on the items A keeps; under random forwarding with the same sizes it is zero in expectation (C4). The chain's gain over random forwarding is exactly a selection term plus a transfer term, and the transfer term equals minus the kept share times the forwarded share times the penalty (C5).

## What exists

- Reproduced: on the development slice (label `clean rerun`), over the 24 chains of length 4, mean macro F1 was 55.70 for the forward chain, 49.85 for random forwarding and 46.42 for the average single link (C13). On the evaluation tweets the rank ensemble beat the forward chain by 0.66 points of macro F1 on average over the 24 chains of length 4, against 0.72 in the paper, and 5 of those 24 chains had a rank-ensemble F1 above their best single link (C57).
- Extended and measured: the primary measure is the penalty averaged over the 12 ordered pairs of the four models, with a 95% interval; an interval wider than 6 points is inconclusive, an interval inside plus or minus 3 points is a tie, and a penalty of at least 5 points with the interval above zero counts as correlated (C9). The protocol, code, tests and lockfiles were sealed by sha256 on 1 December 2026, before any model labeled an evaluation tweet; this is a local freeze, not a public preregistration (C10). The result is above; the per-pair, per-group and per-class penalties and the paired tests on the fixed chain are in `FINDINGS.md` (C52 to C54).
- Checked: the evaluation run was recomputed by a separately written validator, 132 of 132 gating checks and 19 of 19 planted corruptions rejected (C55), recomputed again by a second validator written without reading the analysis code or the first validator, 807 of 807 gating checks and 17 of 17 corruptions rejected (C58), and repeated in a clean environment with 4 of 4 label files byte-identical and 1,108 of 1,108 analysis values equal (C56). The same two checks on the development slice: 119 of 119 gating checks passed and 15 of 15 planted corruptions were rejected (C17), and 4 of 4 label files were byte-identical with 1,098 of 1,098 analysis values equal (C18). These checks cover the development slice only: they show that the pipeline computes what the protocol states and reproduces on this machine; the evaluation run was validated and rerun on its own (C19).
- Built: a static site with an order comparison tool. A visitor picks two of the 24 length-4 orders, inspects each order's claim and evidence pointers, compares them, and downloads `order-comparison.json`, which `tools/check_export.py` checks.

## Data and models

The data are the 4,163 tweets of SemEval-2016 Task 6 (stance) from the official NRC files, split by a fixed hash rule into a development slice of 416 tweets and an evaluation cohort of 3,747 tweets (C6). The links are four small open models under Apache-2.0 licenses, run locally in 4-bit MLX form: Granite-3.3-2B-Instruct, Qwen2.5-0.5B-Instruct, Qwen2.5-1.5B-Instruct and Qwen3-1.7B (C7). Tweets, item keys and gold labels stay private under the dataset's research-use terms; public files carry aggregate numbers only (C22). See `DATA_AND_LICENSES.md`.

## Install and run

Needs an Apple Silicon Mac, Python 3.13, uv and Node.js with npm. No Docker, no paid service, no account.

```sh
cd environment && uv sync --frozen --no-build --python 3.13 && cd ..
environment/.venv/bin/python scripts/fetch_inputs.py    # downloads and checks every pinned model file and the NRC zip
environment/.venv/bin/python -m pytest -q tests          # 17 tests
```

The models and the dataset go to a shared cache outside the package (`STUDY_CACHE`, default `../../cache`).

Evaluation run, exactly as `PROTOCOL.md` Methods gives it (it ran as `run-1`; the runners refuse an existing run directory, so a repeat needs a new run name):

```sh
environment/.venv/bin/python scripts/run_labels.py --slice eval --run run-1
environment/.venv/bin/python scripts/run_analysis.py private/runs/extension/run-1 results/extension/run-1 --chain qwen3_17b,granite33_2b,qwen25_15b,qwen25_05b
```

The per-item label files stay private (`private/runs/`), so a public copy of this repository can rebuild the analysis only after running the labels pass itself.

Validators and clean rerun of the evaluation run (outputs must not exist yet, so each command writes a new name; the development-slice versions are in `validate/README.md`):

```sh
python3 validate/validate_chain.py --labels private/runs/extension/run-1 --analysis results/extension/run-1/analysis.json --progress results/extension/run-1/progress.jsonl --slice eval --out results/extension-run-1-validation.recheck.json --scope "Evaluation cohort, run-1"
environment/.venv/bin/python -B validate/crosscheck_eval.py --out results/extension-run-1-crosscheck-validation.recheck.json
python3 validate/rerun_clean_eval.py --name rerun-2 --original run-1        # about 30 minutes of model passes in a fresh venv
python3 validate/compare_rerun_eval.py --name rerun-2 --original run-1 --out results/rerun-extension-run-1.recheck.json
```

`validate_chain.py` uses the standard library only; `crosscheck_eval.py` needs numpy from the package venv. Both read the NRC zip from `STUDY_CACHE`, so run `scripts/fetch_inputs.py` first.

## Site

```sh
cd website
npm ci
SITE_PUBLIC_BUILD=1 npm run build    # writes website/dist/
npm run check                        # every data.json field against claims.json and results/
npm run preview                      # serves dist/ on 127.0.0.1
```

`SITE_BASE` sets the path the site is served under (default `./`).

## Evidence labels

Each claim in `CLAIMS.md` and `claims.json` carries one label: `locally frozen` (fixed by the seal), `actual local execution`, `separately implemented local validation`, `clean rerun` or `unrun`.

## Limits

- The result applies to four small open models on one English stance task, not to the paper's models (Llama 3.1 8B, Flan-UL2, Mistral-7B, Phi-3-medium and GPT-4o) or to its ideology and misinformation tasks (C21).
- On the chain fixed for the paired tests the rank ensemble did not differ from its best single link, Qwen3-1.7B (C54), while the paper's best stance chain beat its best single model by 1.45 points (C15).
- The tweets have been public since 2016 and may be in every model's pretraining data. Five targets are too few for a cluster bootstrap. A positive penalty cannot by itself tell difficulty that all models share from similarity between particular models. More in `FINDINGS.md`, Limits.

## Licenses and credits

- Our code: MIT (`LICENSE`).
- The chain code here is a reimplementation written for this study; the paper's repository has no license, so none of its code is used or redistributed (C23).
- Fonts, design method and build tools: `THIRD_PARTY_NOTICES.md`. Data and model terms: `DATA_AND_LICENSES.md`.

Built by Harsh Kashyap.

An independent study of LLM Chain Ensembles for Scalable and Accurate Data Annotation; not affiliated with or endorsed by its authors.

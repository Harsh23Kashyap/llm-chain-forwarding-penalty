# src/chainerr

The study's own chain code, written fresh for this study (the paper's repository has no license, so none of its code is used).

- `data.py`: reads SemEval-2016 Task 6 from the official NRC zip (trial, training and test A files; 4,163 tweets) and applies the fixed hash rule (`DEV_RULE`) that splits them into 416 development and 3,747 evaluation tweets.
- `prompts.py`: the zero-shot stance prompt (statement, question, lettered options, one-word constraint).
- `label.py`: labels one slice with one model, one forward pass per item, with label-token log probabilities from the full vocabulary.
- `chain.py`: simulates forwarding chains and the rank ensemble from saved per-link labels and confidence scores.
- `metrics.py`: macro F1.
- `analysis.py`: chain baselines, the random-forwarding control, the pooled forwarding penalty with its stratified bootstrap and verdict, and the secondary measures (pair groups, per-target penalties, McNemar with Holm).

These files are sealed in `results/freeze.json`; do not edit them. The runners in `scripts/` call this code; `tests/` covers it. Run the tests with `environment/.venv/bin/python -m pytest -q tests` from the package root.

# validate

Checks written separately from the analysis code. Nothing here imports `src/chainerr` or `scripts/`.

- `validate_chain.py`: standard library only. Recomputes the analysis from the raw label files, checks splits, hashes and the gain identities, recomputes the three paired tests on the fixed length-4 chain (`chain_tests`: discordant counts, exact McNemar p, Holm adjustment, the 30-pair floor) when the analysis has them, and plants corruptions that it must reject. Development-slice result: `results/dev-1-k4-validation.json` (119 of 119 gating checks, 15 of 15 corruptions rejected). Evaluation result: `results/extension-run-1-validation.json` (132 of 132 gating checks, 19 of 19 corruptions rejected).
- `crosscheck_eval.py`: a second validator of the evaluation run, written by a later agent that read neither `src/chainerr`, `scripts/` nor the other files here. It recomputes every count and value in `results/extension/run-1/analysis.json` from the label files and the NRC zip, checks the cohort rule, file order, gold labels, scoring consistency, hashes and the seal, draws its own bootstrap and random-forwarding trials (numpy, seed 4417) for the Monte Carlo fields, checks that the clean rerun `rerun-1` is byte-identical, and plants 17 corruptions. Result: `results/extension-run-1-crosscheck-validation.json` (807 of 807 gating checks, 17 of 17 corruptions rejected). It needs the package venv for numpy.
- `rerun_clean.py`: the clean rerun of the development slice (fresh venv from `environment/uv.lock` with the uv cache off, network blocked, empty caches), as one heavy job.
- `compare_rerun.py`: compares that rerun with the original run under `PROTOCOL.md` Rerun tolerance and writes `results/rerun.json` (matched).
- `rerun_clean_eval.py` and `compare_rerun_eval.py`: the same for the evaluation cohort. The rerun labels the 3,747 tweets again with the four models, runs the analysis with the protocol's `--chain` flag on the new labels and on the original `run-1` labels, under an `extension` parent so the seal is checked; the comparison writes `results/rerun-extension-run-1.json` (matched: 4 of 4 label files byte-identical, 1,108 of 1,108 analysis values equal).

Commands, from the package root (outputs must not exist yet; pick new names):

```sh
python3 validate/validate_chain.py --labels private/runs/dev/dev-1 --analysis results/dev/dev-1-k4/analysis.json --progress results/dev/dev-1/progress.jsonl --slice dev --out results/dev-1-k4-validation.recheck.json
python3 validate/validate_chain.py --labels private/runs/extension/run-1 --analysis results/extension/run-1/analysis.json --progress results/extension/run-1/progress.jsonl --slice eval --out results/extension-run-1-validation.recheck.json --scope "Evaluation cohort, run-1"
environment/.venv/bin/python -B validate/crosscheck_eval.py --out results/extension-run-1-crosscheck-validation.recheck.json
python3 validate/rerun_clean.py --name rerun-2
python3 validate/compare_rerun.py --name rerun-2 --out results/rerun-2.json
python3 validate/rerun_clean_eval.py --name rerun-2 --original run-1
python3 validate/compare_rerun_eval.py --name rerun-2 --original run-1 --out results/rerun-extension-run-1.recheck.json
```

On this laptop each of them ran through the heavy-job queue (`cd toolkit && python3 -m prt heavy -- python3 <pkg>/validate/<script> ...`); the evaluation validation and rerun ran in one slot through `tools/eval_checks_and_qa.sh`. The evaluation validation is pure Python over 3,747 items and the evaluation rerun repeats about 30 minutes of model passes. The validator needs the NRC zip in the shared cache (run `scripts/fetch_inputs.py` first).

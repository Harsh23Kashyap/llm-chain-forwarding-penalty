# scripts

Runners for the sealed protocol. Run them from the package root with the venv built from `environment/uv.lock`.

- `fetch_inputs.py`: downloads the pinned model files and the SemEval-2016 zip into the shared cache (`STUDY_CACHE`) and checks every sha256 against `environment/inputs.lock.json`. With the inputs already present it only verifies them.
- `render_templates.py`: froze each model's chat template once into `environment/chat_templates.json` (already done; sealed).
- `run_labels.py`: labels a slice with every kept model, one gzip receipt per model pass. `--slice eval` refuses to run if the seal does not match. Per-item labels go to `private/runs/`, receipts and progress to `results/`.
- `run_analysis.py`: computes the chain baselines, the control and the forwarding penalty from a labels directory and writes `analysis.json`; it refuses to overwrite and checks the seal for extension runs.
- `dev_pipeline.sh`: the pre-seal development job (inputs, templates, development-slice labels).
- `extension_run.sh`: the two evaluation commands below, in order, inside one heavy-job slot; the analysis starts only if every model pass exited 0. Not sealed: it calls the sealed runners unchanged.

Evaluation run (ran 2026-12-01 as `run-1`, exit 0, outputs in `results/extension/run-1/` and `private/runs/extension/run-1/`):

```sh
environment/.venv/bin/python scripts/run_labels.py --slice eval --run run-1
environment/.venv/bin/python scripts/run_analysis.py private/runs/extension/run-1 results/extension/run-1 --chain qwen3_17b,granite33_2b,qwen25_15b,qwen25_05b
```

Both refuse an existing run directory, so a repeat needs a new run name, for example `--run run-2`, and an `AMENDMENT-<n>.md` saying why.

The seal check uses the toolkit (`PRT_TOOLKIT`, default `../../toolkit`). Every file here except `extension_run.sh` and this README is sealed; corrections go to `AMENDMENT-<n>.md` and a new run name.

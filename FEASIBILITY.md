# FEASIBILITY

Checked 2026-12-01 on the machine that will run the study.

## Machine and tools

- Apple M4 Pro, 14 cores, 48 GB RAM, macOS (Darwin 25.6.0). Free disk at the start of this stage: 21 GiB.
- uv 0.11.31 (Homebrew); Python 3.13.14 managed by uv.
- Resolved and locked (`environment/uv.lock`, 53 packages): mlx 0.32.5, mlx-lm 0.32.2, mlx-metal 0.32.5, transformers 5.24.1, tokenizers 0.23.3, safetensors 0.8.0, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.9.1, scipy 1.18.1, pytest 9.2.0.
- Ollama 0.32.1 is installed but not used: its API returns only the top log probabilities, so a label word outside them would need the paper's GPT-4o workaround (smallest returned value minus 1). MLX gives the full-vocabulary logits that the paper's open-model path uses.

## Install commands used

```sh
cd environment
export UV_CACHE_DIR=<shared cache>/uv     # the laptop's shared research cache
uv lock --python 3.13                       # resolved 53 packages in 2.04 s
uv sync --frozen --no-build --python 3.13   # wheels only; 18.4 s; .venv is 536 MB
```

## Pinned inputs

- SemEval-2016 Task 6 zip from the NRC page, 305,002 bytes, sha256 3e5d6696699beff30167e9692d30965d3d044862b3c10a278e9fb7d5adb78427. Contents: trial 100, training 2,814 and test A 1,249 tweets (4,163), 0 duplicate IDs and 0 duplicate target and tweet pairs. The training file is not valid UTF-8.
- Models (Hugging Face commit pinned; per-file sha256 in `environment/inputs.lock.json`, written by `scripts/fetch_inputs.py --init`):

| Key | Repository | Commit | License | Size listed |
|---|---|---|---|---|
| granite33_2b | mlx-community/granite-3.3-2b-instruct-4bit | 58246c5498495c14599525c852cfadb66c9f3084 | apache-2.0 | 1.43 GB |
| qwen25_05b | mlx-community/Qwen2.5-0.5B-Instruct-4bit | a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3 | apache-2.0 | 0.29 GB |
| qwen25_15b | mlx-community/Qwen2.5-1.5B-Instruct-4bit | 8b403126fc14f14cfc99bb4cfa72ecbc129ea677 | apache-2.0 | 0.88 GB |
| qwen3_17b | mlx-community/Qwen3-1.7B-4bit | 3b1b1768f8f8cf8351c712464f906e86c2b8269e | apache-2.0 | 0.98 GB |
| smollm2_360m | mlx-community/SmolLM2-360M-Instruct-6bit | 642affd1f9e387d1b56c745894afc83795aebe1d | apache-2.0 | 0.30 GB |

Sizes are the Hugging Face listing for the whole repository on 2026-12-01; none is gated. Considered and not used: Phi-3.5-mini-instruct 4-bit (MIT, 2.15 GB; with the other four it would exceed the 7 GB shared-cache cap), Falcon3 models (TII license, not checked in this stage), Llama 3.2 and Gemma models (gated upstream).

## Isolation

- Wheels only (`--no-build`); no `trust_remote_code`; weights are safetensors; repository `*.py` files are not downloaded.
- Model passes run under `sandbox-exec` with all network access denied and `env -i` (no credentials), writing only to the run directories.
- Heavy work (downloads, model passes) goes through `python3 -m prt heavy`; an exclusive job from the shared queue held the machine at the start of this stage, so this stage's heavy job waited for it.

## Preflight

- Unit tests: `environment/.venv/bin/python -m pytest -q tests` passed 17 of 17 before any model ran (retention sizes 1,387, 1,388 and 1,388 for three links on 4,163 items; tie handling; rank ensemble; penalty zero under independence; the selection plus transfer identity; macro F1; McNemar and Holm; runner refusal paths).
- Download: `scripts/fetch_inputs.py --init` fetched 3,733 MB for the five models in about 12 minutes (about 5 MB/s) and wrote `environment/inputs.lock.json`; every safetensors file matched the sha256 that Hugging Face lists for it. The first attempt was queued through `prt heavy` and cancelled before it started (empty log `results/logs/fetch_inputs_init.log`); the download then ran directly, since it is network-bound rather than compute-heavy, and only the model passes went through the heavy queue.
- `scripts/dev_pipeline.sh dev-1` (through `prt heavy`) re-verified every pinned file ("inputs verified"), rendered `environment/chat_templates.json` and labeled the development slice. Label first tokens are distinct for every tokenizer; for Granite, "against" is two tokens and only its first is scored, as in the paper.
- Seconds per item on Metal, development slice of 416 (from the receipts): Granite-3.3-2B 0.238, Qwen2.5-1.5B 0.107, Qwen3-1.7B 0.098, Qwen2.5-0.5B 0.041, SmolLM2-360M 0.034. Granite's frozen template carries a default system message, so its prompts are longer.
- Projection for the evaluation cohort (3,747 items, four kept models): about 0.48 s per item for all four, about 30 minutes; an estimate from the slice, not a measurement.
- Fit: under the per-package limits (8 CPU or GPU hours for an LLM package, 3 GB working disk); peak memory was not measured.

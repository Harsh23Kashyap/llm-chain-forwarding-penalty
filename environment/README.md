# Environment

Apple Silicon Mac (MLX needs Metal or the MLX CPU backend), Python 3.13, uv. No Docker, no paid service, no account.

## Fresh machine setup

```sh
cd environment
export UV_CACHE_DIR=<shared cache>/uv            # optional; any cache directory works
uv sync --frozen --no-build --python 3.13         # wheels only, versions from uv.lock
cd ..
environment/.venv/bin/python scripts/fetch_inputs.py   # downloads and verifies every pinned file
environment/.venv/bin/python -m pytest -q tests
```

- `pyproject.toml` pins the direct dependencies; `uv.lock` pins all 53 resolved packages with hashes.
- `inputs.lock.json` pins five MLX model repositories by Hugging Face commit and every downloaded file by sha256, plus the SemEval-2016 zip from the NRC page. Only weights, configs and tokenizer files are fetched; repository code files (`*.py`) are not.
- `chat_templates.json` freezes each model's rendered chat template around the user message. It is written once by `scripts/render_templates.py` and sealed, so a run on another date sends the same tokens (the Granite template otherwise inserts the current date).
- Models and data live in a shared cache outside the package (`STUDY_CACHE`, default `../../cache` from the package root): `models/<repo>/<commit>/` and `semeval2016/`.
- Model passes run under `sandbox-exec` with network access denied and an empty environment (`scripts/run_labels.py`).

## Data terms

SemEval-2016 Task 6 (NRC): "available free for research purposes"; "Do not redistribute the resource/data." Tweets, item keys and gold labels stay out of public files: per-item outputs are written under `private/runs/`, and only aggregate numbers go to `results/`.

# Data and licenses

Checked 2026-12-01. Nothing below is redistributed by this package unless the row says so; `scripts/fetch_inputs.py` downloads the data and models from their sources and checks every sha256 against `environment/inputs.lock.json`.

## Our code and text

MIT (`LICENSE`), for `src/`, `scripts/`, `tests/`, `validate/`, `tools/`, the site source in `website/` and the documents. The MIT terms do not cover the data, models, fonts or tools listed below.

## Data

| Item | Source | Version | Terms | In this package |
|---|---|---|---|---|
| SemEval-2016 Task 6 stance data (NRC), 4,163 tweets | https://www.saifmohammad.com/WebDocs/stance-data-all-annotations.zip | sha256 3e5d6696699beff30167e9692d30965d3d044862b3c10a278e9fb7d5adb78427 | "available free for research purposes"; "Do not redistribute the resource/data." | Not included. Tweets, item keys and gold labels stay in `private/runs/` (never public); public files carry aggregate numbers only (claim C22). |

## Models (downloaded, not redistributed)

License tags as listed on each Hugging Face repository, recorded in `environment/inputs.lock.json`. None is gated. Only weights, configs and tokenizer files are fetched; repository code is not, and nothing runs with `trust_remote_code`.

| Key | Repository | Commit | License tag | Status |
|---|---|---|---|---|
| granite33_2b | mlx-community/granite-3.3-2b-instruct-4bit | 58246c5498495c14599525c852cfadb66c9f3084 | apache-2.0 | used |
| qwen25_05b | mlx-community/Qwen2.5-0.5B-Instruct-4bit | a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3 | apache-2.0 | used |
| qwen25_15b | mlx-community/Qwen2.5-1.5B-Instruct-4bit | 8b403126fc14f14cfc99bb4cfa72ecbc129ea677 | apache-2.0 | used |
| qwen3_17b | mlx-community/Qwen3-1.7B-4bit | 3b1b1768f8f8cf8351c712464f906e86c2b8269e | apache-2.0 | used |
| smollm2_360m | mlx-community/SmolLM2-360M-Instruct-6bit | 642affd1f9e387d1b56c745894afc83795aebe1d | apache-2.0 | screened on the development slice, dropped before the seal |

## Python packages (installed from `environment/uv.lock`, not redistributed)

License fields read from the installed package metadata for the seven direct dependencies. The other 46 locked packages were not checked one by one.

| Package | Version | License |
|---|---|---|
| mlx | 0.32.5 | MIT |
| mlx-lm | 0.32.2 | MIT |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| pandas | 3.1.2 | BSD-3-Clause |
| scikit-learn | 1.9.1 | BSD-3-Clause |
| scipy | 1.18.1 | BSD License (classifier) |
| pytest | 9.2.0 | MIT |

## Site packages

| Package | Version | License | Shipped in `website/dist/` |
|---|---|---|---|
| @fontsource/atkinson-hyperlegible-next | 5.3.0 | OFL-1.1 | yes (latin subset font files) |
| @fontsource/atkinson-hyperlegible-mono | 5.3.0 | OFL-1.1 | yes (latin subset font files) |
| vite | 7.3.8 | MIT | no (build tool) |
| typescript | 5.9.3 | Apache-2.0 | no (build tool) |

## Paper and paper code

- The paper (arXiv 2410.13006v2) was read from arXiv. The PDF stays in `private/` and is not redistributed.
- The paper's code (https://github.com/davidthfarr/ChainEnsembles, commit 37d946b) has no license. It was read privately; none of it is used or redistributed (claim C23).

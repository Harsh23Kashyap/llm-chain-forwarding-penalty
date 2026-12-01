"""Label a slice with every model, one gzip receipt per model pass.

python scripts/run_labels.py --slice dev --run dev-1          (before the seal; development slice only)
python scripts/run_labels.py --slice eval --run run-1         (after the seal; refuses on a seal mismatch)
Per-item labels (keys and gold labels derived from the NRC data, which may not be redistributed) go to
private/runs/<dev|extension>/<run>; receipts and progress go to results/<dev|extension>/<run>.
An existing run directory is never reused.
"""
import argparse
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = os.environ.get("PRT_TOOLKIT") or os.path.normpath(os.path.join(PKG, "..", "..", "toolkit"))
sys.path.insert(0, TOOLKIT)
from prt import integrity  # noqa: E402

# SmolLM2-360M was labeled on the development slice only and dropped before the seal (BASELINE_FIDELITY.md).
MODELS = ["granite33_2b", "qwen25_05b", "qwen25_15b", "qwen3_17b"]
NO_NETWORK = "(version 1)(allow default)(deny network*)"


def run_dirs(slice_name, run):
    sub = "dev" if slice_name == "dev" else "extension"
    return os.path.join(PKG, "results", sub, run), os.path.join(PKG, "private", "runs", sub, run)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--slice", choices=["dev", "eval"], required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--timeout", type=int, default=4 * 3600)
    a = ap.parse_args(argv)

    if a.slice == "eval":
        if not os.path.exists(os.path.join(PKG, "results", "freeze.json")):
            sys.exit("refusing: no seal at results/freeze.json")
        problems = integrity.check_seal(PKG)
        if problems:
            sys.exit(f"refusing: seal mismatch {problems}")
    out_dir, label_dir = run_dirs(a.slice, a.run)
    os.makedirs(out_dir)  # raises if the run directory exists, so first results are never overwritten
    os.makedirs(label_dir)
    cache = os.environ.get("STUDY_CACHE") or os.path.normpath(os.path.join(PKG, "..", "..", "cache"))
    py = os.path.join(PKG, "environment", ".venv", "bin", "python")
    inputs = [os.path.join(PKG, "environment", f) for f in ("inputs.lock.json", "chat_templates.json", "uv.lock")]
    inputs.append(os.path.join(cache, "semeval2016", "stance-data-all-annotations.zip"))
    progress = os.path.join(out_dir, "progress.jsonl")
    for key in a.models.split(","):
        out = os.path.join(label_dir, f"labels-{key}.jsonl")
        cmd = ["/usr/bin/sandbox-exec", "-p", NO_NETWORK, "/usr/bin/env", "-i", "HOME=/tmp", "PATH=/usr/bin:/bin",
               f"PYTHONPATH={os.path.join(PKG, 'src')}", f"STUDY_CACHE={cache}", "HF_HUB_OFFLINE=1", "TRANSFORMERS_OFFLINE=1",
               "PYTHONDONTWRITEBYTECODE=1", py, "-m", "chainerr.label", "--model", key, "--slice", a.slice, "--out", out]
        if a.limit:
            cmd += ["--limit", str(a.limit)]
        rec = integrity.run_with_receipt(cmd, os.path.join(out_dir, "receipts", f"label-{key}.json.gz"), cwd=PKG,
                                         timeout=a.timeout, inputs=inputs)
        row = {"model": key, "returncode": rec["returncode"], "timed_out": rec["timed_out"], "seconds": rec["seconds"],
               "stdout_tail": rec["stdout"][-400:]}
        if os.path.exists(out):
            row["output_sha256"] = integrity.sha256_file(out)
        integrity.append_progress(progress, row)
        print(json.dumps(row), flush=True)
        if rec["returncode"] != 0:
            sys.exit(f"model {key} failed; attempt kept in {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

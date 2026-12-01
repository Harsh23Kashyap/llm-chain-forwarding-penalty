"""Clean rerun of the evaluation-cohort run for the four kept models, as one heavy job.

  cd toolkit && python3 -m prt heavy -- python3 <pkg>/validate/rerun_clean_eval.py --name rerun-1

The same steps as validate/rerun_clean.py, on the 3,747-item evaluation cohort: a fresh venv built
from environment/uv.lock with the uv cache disabled; the offline input check; the four model passes
into a new run directory; the analysis with the protocol's --chain flag on the rerun labels and, for
the exact-match rule, on the original labels of the run under test (--original, default run-1).
Outputs sit under an "extension" parent, so scripts/run_analysis.py checks the seal before it reads
anything. Every directory must be new. Comparison is a separate step (validate/compare_rerun_eval.py).
"""
import argparse
import json
import os
import shutil
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.normpath(os.path.join(PKG, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "toolkit"))
from prt import integrity  # noqa: E402

MODELS = ["granite33_2b", "qwen25_05b", "qwen25_15b", "qwen3_17b"]
CHAIN = "qwen3_17b,granite33_2b,qwen25_15b,qwen25_05b"
NO_NETWORK = "(version 1)(allow default)(deny network*)"
CACHE = os.path.join(ROOT, "cache")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--original", default="run-1")
    a = ap.parse_args(argv)
    original = os.path.join(PKG, "private", "runs", "extension", a.original)
    if not all(os.path.exists(os.path.join(original, f"labels-{m}.jsonl")) for m in MODELS):
        sys.exit(f"refusing: the original run {original} lacks a label file")
    clean = os.path.join(PKG, "environment", "clean", "extension-" + a.name)
    out = os.path.join(PKG, "results", "rerun", "extension", a.name)
    out_orig = os.path.join(PKG, "results", "rerun", "extension", a.name + "-original-labels")
    labels = os.path.join(PKG, "private", "runs", "rerun", "extension", a.name)
    for d in (clean, out, out_orig, labels):
        if os.path.exists(d):
            sys.exit(f"refusing: {d} exists")
    for d in (clean, out, out_orig, labels, os.path.join(clean, "no-pycache"), os.path.join(clean, "hf-home"),
              os.path.join(clean, "xdg-cache")):
        os.makedirs(d)
    progress = os.path.join(out, "progress.jsonl")
    inputs = [os.path.join(PKG, "environment", f) for f in ("inputs.lock.json", "chat_templates.json", "uv.lock")]
    inputs.append(os.path.join(CACHE, "semeval2016", "stance-data-all-annotations.zip"))

    def step(name, cmd, cwd=PKG, env=None, timeout=3600, output=None):
        rec = integrity.run_with_receipt(cmd, os.path.join(out, "receipts", f"{name}.json.gz"), cwd=cwd,
                                         timeout=timeout, env=env, inputs=inputs)
        row = {"step": name, "returncode": rec["returncode"], "timed_out": rec["timed_out"], "seconds": rec["seconds"],
               "stdout_tail": rec["stdout"][-400:], "stderr_tail": rec["stderr"][-300:]}
        if output and os.path.exists(output):
            row["output_sha256"] = integrity.sha256_file(output)
        integrity.append_progress(progress, row)
        print(json.dumps(row), flush=True)
        if rec["returncode"] != 0:
            sys.exit(f"step {name} failed; receipts kept in {out}")
        return rec

    for f in ("pyproject.toml", "uv.lock"):
        shutil.copyfile(os.path.join(PKG, "environment", f), os.path.join(clean, f))
    uv = shutil.which("uv") or "/opt/homebrew/bin/uv"
    venv = os.path.join(clean, ".venv")
    uv_env = {"PATH": "/opt/homebrew/bin:/usr/bin:/bin", "HOME": os.environ.get("HOME", "/tmp"), "UV_NO_CACHE": "1",
              "UV_PROJECT_ENVIRONMENT": venv, "UV_PYTHON_DOWNLOADS": "never"}
    step("uv-sync", [uv, "sync", "--frozen", "--no-build", "--python", "3.13"], cwd=clean, env=uv_env)
    py = os.path.join(venv, "bin", "python")
    freeze = step("uv-pip-freeze", [uv, "pip", "freeze", "--python", py], cwd=clean, env=uv_env)
    with integrity.open_new(os.path.join(out, "environment-freeze.txt")) as f:
        f.write(freeze["stdout"])

    sandbox = ["/usr/bin/sandbox-exec", "-p", NO_NETWORK, "/usr/bin/env", "-i", "HOME=/tmp", "PATH=/usr/bin:/bin",
               f"PYTHONPATH={os.path.join(PKG, 'src')}", f"STUDY_CACHE={CACHE}", "HF_HUB_OFFLINE=1", "TRANSFORMERS_OFFLINE=1",
               "PYTHONDONTWRITEBYTECODE=1", f"PYTHONPYCACHEPREFIX={os.path.join(clean, 'no-pycache')}",
               f"HF_HOME={os.path.join(clean, 'hf-home')}", f"XDG_CACHE_HOME={os.path.join(clean, 'xdg-cache')}", py, "-B"]
    rec = step("verify-inputs", sandbox + [os.path.join(PKG, "scripts", "fetch_inputs.py")])
    if "inputs verified" not in rec["stdout"]:
        sys.exit("input check did not print 'inputs verified'")
    for key in MODELS:
        dest = os.path.join(labels, f"labels-{key}.jsonl")
        step(f"label-{key}", sandbox + ["-m", "chainerr.label", "--model", key, "--slice", "eval", "--out", dest],
             timeout=4 * 3600, output=dest)
    step("analysis-rerun-labels", sandbox + [os.path.join(PKG, "scripts", "run_analysis.py"), labels, out, "--chain", CHAIN],
         output=os.path.join(out, "analysis.json"))
    step("analysis-original-labels", sandbox + [os.path.join(PKG, "scripts", "run_analysis.py"), original, out_orig, "--chain", CHAIN],
         output=os.path.join(out_orig, "analysis.json"))
    print("rerun complete", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

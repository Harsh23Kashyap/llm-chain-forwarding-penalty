"""Clean rerun of the development-slice pipeline for the four kept models, as one heavy job.

  cd toolkit && python3 -m prt heavy -- python3 <pkg>/validate/rerun_clean.py --name rerun-1

Steps: a fresh venv built from environment/uv.lock with the uv cache disabled; the offline input
check; the four model passes into a new run directory; the analysis on the rerun labels and, for
the protocol's exact-match rule, on the original dev-1 labels. Every directory must be new.
Bytecode, Hugging Face and XDG caches point at empty directories inside the fresh environment.
Comparison is a separate step (validate/compare_rerun.py).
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
NO_NETWORK = "(version 1)(allow default)(deny network*)"
CACHE = os.path.join(ROOT, "cache")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    a = ap.parse_args(argv)
    clean = os.path.join(PKG, "environment", "clean", a.name)
    out = os.path.join(PKG, "results", "rerun", "dev", a.name)
    out_orig = os.path.join(PKG, "results", "rerun", "dev", a.name + "-original-labels")
    labels = os.path.join(PKG, "private", "runs", "rerun", "dev", a.name)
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
        step(f"label-{key}", sandbox + ["-m", "chainerr.label", "--model", key, "--slice", "dev", "--out", dest],
             timeout=4 * 3600, output=dest)
    step("analysis-rerun-labels", sandbox + [os.path.join(PKG, "scripts", "run_analysis.py"), labels, out],
         output=os.path.join(out, "analysis.json"))
    step("analysis-original-labels",
         sandbox + [os.path.join(PKG, "scripts", "run_analysis.py"), os.path.join(PKG, "private", "runs", "dev", "dev-1"), out_orig],
         output=os.path.join(out_orig, "analysis.json"))
    print("rerun complete", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

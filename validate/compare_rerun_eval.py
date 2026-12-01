"""Compare the clean rerun of the evaluation-cohort run (validate/rerun_clean_eval.py) with the run under test.

  python3 validate/compare_rerun_eval.py --name rerun-1 --original run-1 --out results/rerun-extension-run-1.json

The rules of PROTOCOL.md Rerun tolerance, as in validate/compare_rerun.py: analysis from identical label
files must match exactly (every number in analysis.json, chain_tests included); model passes must give
the same label on at least 99.5% of items and a confidence within 0.001 on at least 99% of items, per
model; the primary endpoint must agree within 0.5 points with the same verdict category. Standard
library only; nothing from src/chainerr is imported.
"""
import argparse
import gzip
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = ["granite33_2b", "qwen25_05b", "qwen25_15b", "qwen3_17b"]


def leaves(obj, path=""):
    if isinstance(obj, dict):
        for k in sorted(obj):
            yield from leaves(obj[k], f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, obj


def load_rows(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--original", default="run-1")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    p = lambda *parts: os.path.join(PKG, *parts)
    orig_labels, new_labels = p("private", "runs", "extension", a.original), p("private", "runs", "rerun", "extension", a.name)
    orig_an = json.load(open(p("results", "extension", a.original, "analysis.json")))
    new_an = json.load(open(p("results", "rerun", "extension", a.name, "analysis.json")))
    same_an = json.load(open(p("results", "rerun", "extension", a.name + "-original-labels", "analysis.json")))
    steps = load_rows(p("results", "rerun", "extension", a.name, "progress.jsonl"))
    differences, compared, details = [], [], {}

    bad_steps = [s["step"] for s in steps if s["returncode"] != 0 or s["timed_out"]]
    expected = ["uv-sync", "uv-pip-freeze", "verify-inputs"] + [f"label-{m}" for m in MODELS] + ["analysis-rerun-labels", "analysis-original-labels"]
    if bad_steps or [s["step"] for s in steps] != expected:
        differences.append(f"rerun steps incomplete or failed: {bad_steps or [s['step'] for s in steps]}")
    receipt = json.loads(gzip.open(p("results", "rerun", "extension", a.name, "receipts", "verify-inputs.json.gz")).read())
    details["inputs_verified"] = "inputs verified" in receipt["stdout"]

    la, lb = dict(leaves(orig_an)), dict(leaves(same_an))
    exact_diff = [k for k in sorted(set(la) | set(lb)) if la.get(k, "<missing>") != lb.get(k, "<missing>")]
    compared.append(f"analysis.json from the original {a.original} labels in the fresh environment: all {len(la)} leaf values, exact")
    details["analysis_identical_labels"] = {"leaves": len(la), "differing": len(exact_diff), "first_differences": exact_diff[:10]}
    if exact_diff:
        differences.append(f"analysis from identical labels differs in {len(exact_diff)} of {len(la)} values: {exact_diff[:5]}")

    per_model = {}
    for m in MODELS:
        ra, rb = load_rows(os.path.join(orig_labels, f"labels-{m}.jsonl")), load_rows(os.path.join(new_labels, f"labels-{m}.jsonl"))
        if [r["key"] for r in ra] != [r["key"] for r in rb]:
            differences.append(f"{m}: item keys or order differ")
            continue
        n = len(ra)
        same_label = sum(x["pred"] == y["pred"] for x, y in zip(ra, rb))
        conf_close = sum(abs(x["conf"] - y["conf"]) <= 0.001 for x, y in zip(ra, rb))
        max_conf = max(abs(x["conf"] - y["conf"]) for x, y in zip(ra, rb))
        bit_identical = sum(x == y for x, y in zip(ra, rb))
        per_model[m] = {"items": n, "same_label": same_label, "conf_within_0.001": conf_close, "max_abs_conf_difference": max_conf,
                        "rows_identical": bit_identical}
        compared.append(f"labels-{m}.jsonl: pred and conf per item ({n} items)")
        if same_label < 0.995 * n:
            differences.append(f"{m}: same label on {same_label} of {n} items, below 99.5%")
        if conf_close < 0.99 * n:
            differences.append(f"{m}: confidence within 0.001 on {conf_close} of {n} items, below 99%")
    details["model_passes"] = per_model

    pa, pb = orig_an["penalty"]["pooled_penalty"], new_an["penalty"]["pooled_penalty"]
    compared.append("penalty.pooled_penalty (rerun labels) within 0.005")
    compared.append("verdict (rerun labels), same category")
    details["primary_endpoint"] = {"original": pa, "rerun": pb, "abs_difference": abs(pa - pb),
                                   "original_ci95": orig_an["penalty"].get("ci95"), "rerun_ci95": new_an["penalty"].get("ci95")}
    if abs(pa - pb) > 0.005:
        differences.append(f"pooled penalty differs by {abs(pa - pb):.5f}, above 0.005")
    if orig_an["verdict"] != new_an["verdict"]:
        differences.append(f"verdict {orig_an['verdict']!r} against {new_an['verdict']!r}")
    lc, ld = dict(leaves(orig_an)), dict(leaves(new_an))
    details["analysis_rerun_labels_leaves_differing"] = sum(lc.get(k) != ld.get(k) for k in set(lc) | set(ld))

    result = {
        "label": "clean rerun",
        "scope": f"Evaluation cohort (3,747 items), run {a.original}, the four kept models, compared with "
                 f"results/extension/{a.original}/analysis.json. The development-slice rerun is results/rerun.json.",
        "environment": "fresh venv built by uv sync --frozen --no-build from environment/uv.lock with UV_NO_CACHE=1; "
                       "model passes and analyses under sandbox-exec with network denied and an empty environment; "
                       "PYTHONDONTWRITEBYTECODE=1 and python -B, with PYTHONPYCACHEPREFIX, HF_HOME and XDG_CACHE_HOME set to new "
                       "empty directories; pinned model files and the NRC zip read from the shared cache after the sha256 check",
        "commands": [f"cd toolkit && python3 -m prt heavy -- python3 <pkg>/validate/rerun_clean_eval.py --name {a.name} --original {a.original}",
                     f"python3 validate/compare_rerun_eval.py --name {a.name} --original {a.original} --out {os.path.relpath(os.path.abspath(a.out), PKG)}"],
        "new_directories": [f"environment/clean/extension-{a.name}", f"private/runs/rerun/extension/{a.name}",
                            f"results/rerun/extension/{a.name}", f"results/rerun/extension/{a.name}-original-labels"],
        "compared": compared,
        "excluded_fields": ["seconds and other timings in progress.jsonl and receipts", "receipt stdout and stderr",
                            "absolute paths in receipts"],
        "tolerances": {"analysis from identical labels": "exact", "same label per model": ">= 99.5% of items",
                       "confidence per model": "within 0.001 on >= 99% of items", "primary endpoint": "within 0.5 points",
                       "verdict": "same category"},
        "matched": not differences,
        "differences": differences,
        "details": details,
    }
    with open(a.out, "x") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(json.dumps({"matched": result["matched"], "differences": differences, "details": details}, indent=1))
    return 0 if result["matched"] else 1


if __name__ == "__main__":
    sys.exit(main())

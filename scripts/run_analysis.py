"""Chain baselines, the paper's ordering and the forwarding-penalty endpoint from a labels directory.

python scripts/run_analysis.py private/runs/dev/dev-1 results/dev/dev-1
python scripts/run_analysis.py private/runs/extension/run-1 results/extension/run-1     (checks the seal first)
Reads the per-item label files from the first directory and writes aggregate numbers only to
<second directory>/analysis.json, refusing to overwrite it.
"""
import argparse
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = os.environ.get("PRT_TOOLKIT") or os.path.normpath(os.path.join(PKG, "..", "..", "toolkit"))
sys.path.insert(0, TOOLKIT)
sys.path.insert(0, os.path.join(PKG, "src"))
from prt import integrity  # noqa: E402
from chainerr import analysis, data  # noqa: E402

MODELS = ["granite33_2b", "qwen25_05b", "qwen25_15b", "qwen3_17b"]


def load_outputs(run_dir, models):
    outputs, meta = {}, None
    for name in sorted(os.listdir(run_dir)):
        if name.startswith("labels-") and name.endswith(".jsonl") and name[len("labels-"):-len(".jsonl")] in models:
            rows = [json.loads(line) for line in open(os.path.join(run_dir, name))]
            key = name[len("labels-"):-len(".jsonl")]
            outputs[key] = {"conf": [r["conf"] for r in rows], "pred": [r["pred"] for r in rows], "keys": [r["key"] for r in rows],
                            "free": [r["free_token"] for r in rows]}
            if meta is None:
                meta = {"keys": [r["key"] for r in rows], "gold": [r["gold"] for r in rows], "target": [r["target"] for r in rows]}
    for key, o in outputs.items():
        if o["keys"] != meta["keys"]:
            sys.exit(f"item order differs for {key}")
    return outputs, meta


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("labels_dir")
    ap.add_argument("out_dir")
    ap.add_argument("--n-boot", type=int, default=analysis.BOOTSTRAP)
    ap.add_argument("--chain", default="", help="comma-separated length-4 order for the paired secondary tests")
    ap.add_argument("--models", default=",".join(MODELS), help="links to analyze (the protocol's four by default)")
    a = ap.parse_args(argv)
    run_dir = os.path.abspath(a.labels_dir)
    out_dir = os.path.abspath(a.out_dir)
    if "extension" in (os.path.basename(os.path.dirname(out_dir)), os.path.basename(os.path.dirname(run_dir))):
        problems = integrity.check_seal(PKG)
        if problems:
            sys.exit(f"refusing: seal mismatch {problems}")
    outputs, meta = load_outputs(run_dir, a.models.split(","))
    missing = set(a.models.split(",")) - set(outputs)
    if missing:
        sys.exit(f"missing label files for {sorted(missing)}")
    gold, strata = meta["gold"], meta["target"]
    singles = {k: {"macro_f1": analysis.macro_f1(gold, o["pred"]), "accuracy": analysis.accuracy(gold, o["pred"]),
                   "free_token_not_label": sum(1 for f in o["free"] if f.strip().lower() not in ("for", "against", "neutral")) / len(gold),
                   **analysis.top_third_accuracy(gold, o)}
               for k, o in outputs.items()}
    table = analysis.baseline_table(outputs, gold)
    pooled = analysis.pooled_penalty(outputs, gold, strata, n_boot=a.n_boot)
    result = {"n_items": len(gold), "models": sorted(outputs), "singles": singles,
              "baseline_means": {m: t["mean"] for m, t in table.items()},
              "baseline_rows": {m: t["rows"] for m, t in table.items()},
              "penalty": pooled, "verdict": analysis.verdict(pooled),
              "pair_groups": analysis.pair_groups(pooled["pairs"]),
              "spearman_penalty_vs_gain": analysis.spearman_penalty_gain(pooled["pairs"]),
              "per_target_penalty": analysis.per_target_penalty(outputs, gold, strata),
              "per_gold_class_penalty": analysis.per_target_penalty(outputs, gold, gold),
              "mean_selection": float(sum(p["selection"] for p in pooled["pairs"]) / len(pooled["pairs"])),
              "mean_transfer": float(sum(p["transfer"] for p in pooled["pairs"]) / len(pooled["pairs"]))}
    if "4" in table:
        rows4 = table["4"]["rows"]
        result["share_len4_ensemble_beats_best_single"] = sum(r["ensemble_f1"] > r["best_single_f1"] for r in rows4) / max(1, len(rows4))
    if a.chain:
        result["chain_tests"] = analysis.chain_tests(outputs, gold, a.chain.split(","))
    if os.path.basename(os.path.dirname(out_dir)) == "dev":
        eval_n = len(data.select(data.load(data.default_zip()), "eval"))
        scale = (len(gold) / eval_n) ** 0.5
        order = analysis.ordering_bootstrap(outputs, gold, strata)
        result["ordering_bootstrap"] = order
        result["projected_at_eval_n"] = {
            "eval_n": eval_n,
            "penalty_ci95_halfwidth": 1.96 * pooled["boot_sd"] * scale,
            "ensemble_minus_forward_ci95_halfwidth": 1.96 * order["ensemble_minus_forward"]["sd"] * scale,
            "forward_minus_avg_single_ci95_halfwidth": 1.96 * order["forward_minus_avg_single"]["sd"] * scale}
    with integrity.open_new(os.path.join(out_dir, "analysis.json")) as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(json.dumps({k: result[k] for k in ("n_items", "singles", "baseline_means", "verdict")}, indent=1))
    print(json.dumps({"pooled_penalty": pooled["pooled_penalty"], "ci95": pooled["ci95"]}))
    if "projected_at_eval_n" in result:
        print(json.dumps(result["projected_at_eval_n"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

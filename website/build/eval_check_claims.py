"""Write claims C55 (separate validation of the evaluation run) and C56 (its clean rerun) into claims.json.

The sentences are filled from results/extension-run-1-validation.json, results/rerun-extension-run-1.json and the
sha256 of the original and rerun label files, so they state what those files say whether the checks passed or not.
Rerunning replaces the two claims this script wrote earlier.
"""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
VAL = "results/extension-run-1-validation.json"
RER = "results/rerun-extension-run-1.json"
MARK = "website/build/eval_check_claims.py"
MODELS = ["granite33_2b", "qwen25_05b", "qwen25_15b", "qwen3_17b"]


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def n(x):
    return f"{x:,}"


def validation_claim():
    v = json.load(open(os.path.join(PKG, VAL)))
    gating = [c for c in v["checks"] if c["gating"]]
    ok = sum(c["ok"] for c in gating)
    tests = v["corruption_tests"]
    rejected = sum(t["rejected"] and t["rejected_without_hash_checks"] for t in tests)
    if v["passed"]:
        text = (f"A validator written separately from the analysis code recomputed the evaluation analysis from the raw label files: "
                f"{n(ok)} of {n(len(gating))} gating checks passed, among them both gain identities in all 12 pairs and the three "
                f"paired tests, and {n(rejected)} of {n(len(tests))} planted corruptions were rejected.")
        values = [n(ok), n(len(gating)), "12", n(rejected), n(len(tests))]
    else:
        text = (f"A validator written separately from the analysis code recomputed the evaluation analysis from the raw label files: "
                f"{n(ok)} of {n(len(gating))} gating checks passed and {n(rejected)} of {n(len(tests))} planted corruptions were "
                f"rejected; the failed checks are listed in the validation file.")
        values = [n(ok), n(len(gating)), n(rejected), n(len(tests))]
    return {"id": "C55", "text": text, "label": "separately implemented local validation",
            "evidence": [f"{VAL}#/passed", f"{VAL}#/n_gating_failed", f"{VAL}#/corruption_tests", f"{VAL}#/recomputed"],
            "display_values": list(dict.fromkeys(values)), "use": ["site", "email"],
            "note": f"{len(v['checks'])} checks in all; the non-gating ones are informational. Written by {MARK}."}


def rerun_claim():
    r = json.load(open(os.path.join(PKG, RER)))
    same = sum(sha256(os.path.join(PKG, "private", "runs", "extension", "run-1", f"labels-{m}.jsonl")) ==
               sha256(os.path.join(PKG, "private", "runs", "rerun", "extension", "rerun-1", f"labels-{m}.jsonl")) for m in MODELS)
    leaves = r["details"]["analysis_identical_labels"]["leaves"]
    equal = leaves - r["details"]["analysis_identical_labels"]["differing"]
    exact = same == 4 and equal == leaves and r["details"]["analysis_rerun_labels_leaves_differing"] == 0
    if exact:
        text = (f"A clean rerun of the evaluation run in a fresh environment with the network blocked reproduced it exactly: "
                f"4 of 4 label files were byte-identical and {n(equal)} of {n(leaves)} analysis values were equal.")
        values = ["4", n(equal), n(leaves)]
    else:
        diff = r["details"]["primary_endpoint"]["abs_difference"] * 100
        where = "within" if diff <= 0.5 else "outside"
        text = (f"A clean rerun of the evaluation run in a fresh environment with the network blocked gave {same} of 4 byte-identical "
                f"label files; from the original labels {n(equal)} of {n(leaves)} analysis values were equal, and the pooled penalty "
                f"from the rerun labels differed from the first run by {diff:.2f} points, {where} the 0.5-point tolerance.")
        values = [str(same), "4", n(equal), n(leaves), f"{diff:.2f}", "0.5"]
    return {"id": "C56", "text": text, "label": "clean rerun",
            "evidence": [f"{RER}#/matched", f"{RER}#/details/model_passes", f"{RER}#/details/analysis_identical_labels/leaves"],
            "display_values": list(dict.fromkeys(values)), "use": ["site", "email"],
            "note": f"Byte identity from the sha256 of the label files in private/runs/. Written by {MARK}."}


def main():
    path = os.path.join(PKG, "claims.json")
    doc = json.load(open(path))
    claims = [c for c in doc["claims"] if MARK not in c.get("note", "")]
    new = [validation_claim(), rerun_claim()]
    at = next((i for i, c in enumerate(claims) if c["id"] == "C57"), len(claims))
    doc["claims"] = claims[:at] + new + claims[at:]
    with open(path, "w") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    for c in new:
        print(c["id"], c["text"])


if __name__ == "__main__":
    main()

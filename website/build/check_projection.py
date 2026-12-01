"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
ANALYSIS = "results/dev/dev-1-k4/analysis.json"
EVAL = "results/extension/run-1/analysis.json"


def main():
    data = json.load(open(DIST))
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    analysis = json.load(open(os.path.join(PKG, ANALYSIS)))
    problems = []

    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the data")
    if [c["id"] for c in data["claims"]] != list(claims):
        problems.append("claim ids or their order differ from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            continue
        for key in ("text", "label", "display_values", "evidence"):
            if src[key] != c[key]:
                problems.append(f"claim {c['id']} {key} differs from claims.json")

    rows = analysis["baseline_rows"]["4"]
    if len(data["orders"]) != len(rows):
        problems.append(f"{len(data['orders'])} orders, analysis has {len(rows)}")
    for i, (o, row) in enumerate(zip(data["orders"], rows)):
        claim = claims.get(o["claim"], {})
        if o["links"] != row["order"] or claim.get("order") != row["order"] or o["key"] != ",".join(row["order"]):
            problems.append(f"order {i}: links differ")
        expect = {"forward": row["forward_f1"], "ensemble": row["ensemble_f1"], "random": row["random_f1"]}
        for key, x in expect.items():
            if o[key] != f"{x * 100:.2f}":
                problems.append(f"order {i} {key} {o[key]} != analysis {x * 100:.4f}")
        if o["kept"] != [str(k) for k in row["kept_sizes"]]:
            problems.append(f"order {i}: kept sizes differ")
        left = analysis["n_items"]
        for j, k in enumerate(row["kept_sizes"]):
            if o["received"][j] != str(left):
                problems.append(f"order {i}: received count {j} differs")
            left -= k
        for s in o["received"] + o["kept"] + [o["forward"], o["ensemble"], o["random"]]:
            if s not in claim.get("display_values", []):
                problems.append(f"order {i}: {s} not in {o['claim']} display_values")
        if o["pointer"] != f"{ANALYSIS}#/baseline_rows/4/{i}" or o["pointer"] not in claim.get("evidence", []):
            problems.append(f"order {i}: pointer differs")

    for s in data["singles"]:
        x = analysis["singles"][s["key"]]["macro_f1"]
        if s["f1"] != f"{x * 100:.2f}" or s["f1"] not in claims["C25"]["display_values"]:
            problems.append(f"single {s['key']} differs")
    means = analysis["baseline_means"]["4"]
    for key, field, cid in (("avg_single", "avg_single_f1", "C13"), ("random", "random_f1", "C13"),
                            ("forward", "forward_f1", "C13"), ("best_single", "best_single_f1", "C15")):
        if data["means"][key] != f"{means[field] * 100:.2f}" or data["means"][key] not in claims[cid]["display_values"]:
            problems.append(f"mean {key} differs")
    if data["n_slice"] != str(analysis["n_items"]):
        problems.append("slice size differs")
    if data["fixed_order"] not in {o["key"] for o in data["orders"]}:
        problems.append("fixed order is not one of the orders")
    ev = json.load(open(os.path.join(PKG, EVAL)))
    prim = data.get("primary", {})
    lo, hi = ev["penalty"]["ci95"]
    for key, x in (("estimate", ev["penalty"]["pooled_penalty"]), ("lo", lo), ("hi", hi)):
        got = prim.get(key, {})
        if got.get("value") != f"{abs(x) * 100:.2f}" or got.get("sign") != (-1 if x < 0 else 1):
            problems.append(f"primary {key} differs from {EVAL}")
        if got.get("value") not in claims["C11"]["display_values"]:
            problems.append(f"primary {key} is not a C11 display value")
    if prim.get("verdict") != ev["verdict"] or prim.get("claim") != "C11" or prim.get("pointer") != f"{EVAL}#/penalty":
        problems.append("primary verdict, claim or pointer differs")
    for name in data["validations"]:
        if json.load(open(os.path.join(PKG, "results", name))).get("passed") is not True:
            problems.append(f"{name} did not pass")

    for p in problems:
        print("FAIL", p)
    print(f"projection check {'FAIL' if problems else 'PASS'}: {len(data['claims'])} claims, {len(data['orders'])} orders, {len(data['singles'])} single links")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()

"""Write public/data.json from validated results only. Fails if a validation did not pass or one of its inputs changed.

The application reads the development-slice analysis (orders and single links); the outcome-rules figure reads the
primary result from the evaluation analysis.

Every value string in data.json is copied from a claim's display_values; build/check_projection.py compares each one back.
Set SITE_PUBLIC_BUILD=1 to build from a public release, where the private label files and the shared dataset cache are
absent: those inputs are then reported as not checked instead of failing the build.

A hash list (*.sha256) among a validation's inputs may gain lines at its end after the validation, as
results/RESULT_HASHES.sha256 did when later result files were added. It still counts as unchanged when its first lines
hash to the recorded digest; the build prints the lines added since. Any other change stops the build.
"""
import hashlib
import json
import os
import shutil

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
ANALYSIS = "results/dev/dev-1-k4/analysis.json"
EVAL = "results/extension/run-1/analysis.json"
FIXED_ORDER = ["qwen3_17b", "granite33_2b", "qwen25_15b", "qwen25_05b"]
NAMES = {"qwen3_17b": "Qwen3-1.7B", "granite33_2b": "Granite-3.3-2B", "qwen25_15b": "Qwen2.5-1.5B", "qwen25_05b": "Qwen2.5-0.5B"}
SHARED = " (shared cache)"


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def input_path(rel):
    # The shared dataset cache sits beside the packages; validators name it with a suffix or by its cache/ path.
    if rel.endswith(SHARED):
        return os.path.join(ROOT, rel[: -len(SHARED)]), True
    if rel.startswith("cache/"):
        return os.path.join(ROOT, rel), True
    return os.path.join(PKG, rel), rel.startswith("private/")


def lines_added_since(path, digest):
    """None if the file differs from the recorded digest; otherwise the lines a hash list gained at its end since."""
    if sha256(path) == digest:
        return []
    if not path.endswith(".sha256"):
        return None
    with open(path, "rb") as fh:
        lines = fh.read().splitlines(keepends=True)
    for k in range(len(lines) - 1, 0, -1):
        if hashlib.sha256(b"".join(lines[:k])).hexdigest() == digest:
            return [line.decode().strip() for line in lines[k:]]
    return None


def check_validations():
    public_build = os.environ.get("SITE_PUBLIC_BUILD") == "1"
    names = sorted(f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json"))
    assert names, "no validation results"
    for name in names:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            path, private = input_path(rel)
            if not os.path.exists(path) and private and public_build:
                print(f"not checked in a public build: {rel}")
                continue
            added = lines_added_since(path, digest)
            assert added is not None, f"{rel} changed after {name}"
            for line in added:
                print(f"{rel}: line added after {name}: {line}")
    return names


def main():
    validations = check_validations()
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    by_id = {c["id"]: c for c in claims}
    analysis = json.load(open(os.path.join(PKG, ANALYSIS)))

    def value(claim_id, s):
        assert s in by_id[claim_id]["display_values"], f"{s} not in {claim_id} display_values"
        return s

    orders = []
    for i, row in enumerate(analysis["baseline_rows"]["4"]):
        match = [c for c in claims if c.get("order") == row["order"]]
        assert len(match) == 1, f"order {row['order']} needs exactly one claim"
        cid = match[0]["id"]
        received, left = [], analysis["n_items"]
        for k in row["kept_sizes"]:
            received.append(value(cid, str(left)))
            left -= k
        orders.append({
            "key": ",".join(row["order"]), "claim": cid, "links": row["order"],
            "received": received, "kept": [value(cid, str(k)) for k in row["kept_sizes"]],
            "forward": value(cid, f"{row['forward_f1'] * 100:.2f}"),
            "ensemble": value(cid, f"{row['ensemble_f1'] * 100:.2f}"),
            "random": value(cid, f"{row['random_f1'] * 100:.2f}"),
            "pointer": f"{ANALYSIS}#/baseline_rows/4/{i}",
        })
    # The primary result for the outcome-rules figure: unsigned display strings plus a sign, as C11 spells signs in words.
    ev = json.load(open(os.path.join(PKG, EVAL)))

    def signed(x):
        return {"value": value("C11", f"{abs(x) * 100:.2f}"), "sign": -1 if x < 0 else 1}
    lo, hi = ev["penalty"]["ci95"]
    primary = {"claim": "C11", "estimate": signed(ev["penalty"]["pooled_penalty"]), "lo": signed(lo), "hi": signed(hi),
               "verdict": ev["verdict"], "pointer": f"{EVAL}#/penalty"}
    singles = [{"key": k, "name": NAMES[k], "f1": value("C25", f"{v['macro_f1'] * 100:.2f}")}
               for k, v in sorted(analysis["singles"].items(), key=lambda kv: -kv[1]["macro_f1"])]
    means = analysis["baseline_means"]["4"]
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "label", "display_values", "evidence")} for c in claims],
        "models": [{"key": k, "name": NAMES[k]} for k in analysis["models"]],
        "singles": singles,
        "orders": orders,
        "fixed_order": ",".join(FIXED_ORDER),
        "means": {
            "avg_single": value("C13", f"{means['avg_single_f1'] * 100:.2f}"),
            "random": value("C13", f"{means['random_f1'] * 100:.2f}"),
            "forward": value("C13", f"{means['forward_f1'] * 100:.2f}"),
            "best_single": value("C15", f"{means['best_single_f1'] * 100:.2f}"),
        },
        "n_slice": value("C6", str(analysis["n_items"])),
        "primary": primary,
        "validations": validations,
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump(data, fh, indent=1)
    shutil.copyfile(os.path.join(PKG, "tools", "check_export.py"), os.path.join(os.path.dirname(OUT), "check_export.py"))
    print("wrote", os.path.relpath(OUT, PKG), "data_sha256", data["data_sha256"][:12], "and public/check_export.py")


if __name__ == "__main__":
    main()

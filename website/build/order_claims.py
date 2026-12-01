"""Add the application's claims (C25 single links, C26 to C49 one per length-4 order) to claims.json and CLAIMS.md.

Every value is formatted from results/dev/dev-1-k4/analysis.json. Rerunning replaces the claims this script wrote earlier.
"""
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ANALYSIS = "results/dev/dev-1-k4/analysis.json"
MARK = "website/build/order_claims.py"
NAMES = {"qwen3_17b": "Qwen3-1.7B", "granite33_2b": "Granite-3.3-2B", "qwen25_15b": "Qwen2.5-1.5B", "qwen25_05b": "Qwen2.5-0.5B"}
MD_START = "## Claims added for the application (stage 14)"


def pts(x):
    return f"{x * 100:.2f}"


def words(items):
    return ", ".join(items[:-1]) + " and " + items[-1]


def build():
    a = json.load(open(os.path.join(PKG, ANALYSIS)))
    n = a["n_items"]
    singles = sorted(a["singles"].items(), key=lambda kv: -kv[1]["macro_f1"])
    claims = [{
        "id": "C25",
        "text": f"On the development slice of {n} tweets, the four links alone scored macro F1 "
                + words([f"{pts(v['macro_f1'])} ({NAMES[k]})" for k, v in singles]) + ".",
        "label": "clean rerun",
        "evidence": [f"{ANALYSIS}#/singles/{k}/macro_f1" for k, _ in singles] + ["results/rerun.json#/matched"],
        "display_values": [str(n)] + [pts(v["macro_f1"]) for _, v in singles],
        "use": ["site"],
        "note": f"Development-slice values, exploratory. Written by {MARK} for the application.",
    }]
    for i, row in enumerate(a["baseline_rows"]["4"]):
        kept = [str(k) for k in row["kept_sizes"]]
        received, left = [], n
        for k in row["kept_sizes"]:
            received.append(str(left))
            left -= k
        assert left == 0, row
        f, e, r = pts(row["forward_f1"]), pts(row["ensemble_f1"]), pts(row["random_f1"])
        text = (f"On the development slice, the order {', '.join(NAMES[m] for m in row['order'])} gave its four links "
                f"{words(received)} tweets, of which they kept {words(kept)}; macro F1 was {f} for the forward chain, "
                f"{e} for the rank ensemble and {r} for random forwarding with the same sizes.")
        values = []
        for v in received + kept + [f, e, r]:
            if v not in values:
                values.append(v)
        claims.append({
            "id": f"C{26 + i}",
            "text": text,
            "label": "clean rerun",
            "evidence": [f"{ANALYSIS}#/baseline_rows/4/{i}", "results/rerun.json#/matched", "results/dev-1-k4-validation.json#/passed"],
            "display_values": values,
            "use": ["site"],
            "order": row["order"],
            "note": f"Development-slice row, exploratory; recomputed by the separate validator (C17) and reproduced by the clean rerun (C18). Written by {MARK} for the application.",
        })
    return claims


def main():
    path = os.path.join(PKG, "claims.json")
    doc = json.load(open(path))
    kept = [c for c in doc["claims"] if MARK not in c.get("note", "")]
    doc["claims"] = kept + build()
    with open(path, "w") as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    md_path = os.path.join(PKG, "CLAIMS.md")
    md = open(md_path, encoding="utf-8").read().split("\n" + MD_START)[0].rstrip() + "\n"
    lines = ["", MD_START, "",
             f"Written by `{MARK}` from `{ANALYSIS}`, so each value matches the analysis to two decimals. "
             "They are development-slice numbers (label `clean rerun`, site only) and carry no penalty values.", ""]
    for c in doc["claims"]:
        if MARK in c.get("note", ""):
            lines += [f"### {c['id']} ({c['label']}; site)", "", c["text"], "",
                      "- Evidence: " + ", ".join(f"`{e}`" for e in c["evidence"]),
                      "- Display values: " + ", ".join(c["display_values"]), ""]
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(md + "\n".join(lines))
    print(f"claims.json: {len(doc['claims'])} claims ({len(doc['claims']) - len(kept)} from {MARK})")


if __name__ == "__main__":
    main()

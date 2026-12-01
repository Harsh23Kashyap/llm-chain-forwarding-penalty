"""Check an order-comparison export from the study site against the site's data.json.

Usage: python3 check_export.py <export.json> [--data <data.json>]
Without --data it looks for website/dist/data.json under the working directory, then data.json beside the export,
then beside this script. Inside the package it also compares the values with claims.json and the analysis file.
Exit 0 and "export check PASS" when the export matches; otherwise each problem is printed and the exit code is 1.
"""
import hashlib
import json
import os
import sys

FIELDS = ("key", "links", "received", "kept", "forward", "ensemble", "random", "claim", "pointer")


def find_data(export_path, argv):
    if "--data" in argv:
        return argv[argv.index("--data") + 1]
    here = os.path.dirname(os.path.abspath(__file__))
    for path in (os.path.join("website", "dist", "data.json"), os.path.join(os.path.dirname(os.path.abspath(export_path)), "data.json"),
                 os.path.join(here, "data.json"), os.path.join(here, "..", "website", "dist", "data.json")):
        if os.path.exists(path):
            return path
    raise SystemExit("data.json not found; pass --data <path to the site's data.json>")


def package_checks(order, problems, label):
    """Extra checks when the package sources are present (claims.json and the analysis file)."""
    here = os.path.dirname(os.path.abspath(__file__))
    pkg = os.path.abspath(os.path.join(here, ".."))
    claims_path = os.path.join(pkg, "claims.json")
    if not os.path.exists(claims_path):
        return False
    claims = {c["id"]: c for c in json.load(open(claims_path))["claims"]}
    claim = claims.get(order.get("claim"))
    if not claim or claim.get("order") != order.get("links"):
        problems.append(f"{label}: claim {order.get('claim')} in claims.json does not describe this order")
        return True
    rel, pointer = order["pointer"].split("#")
    node = json.load(open(os.path.join(pkg, rel)))
    for part in pointer.strip("/").split("/"):
        node = node[int(part)] if isinstance(node, list) else node[part]
    for key, field in (("forward", "forward_f1"), ("ensemble", "ensemble_f1"), ("random", "random_f1")):
        if order[key] != f"{node[field] * 100:.2f}":
            problems.append(f"{label}: {key} {order[key]} does not match {rel}")
    if order["kept"] != [str(k) for k in node["kept_sizes"]]:
        problems.append(f"{label}: kept counts do not match {rel}")
    return True


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    export_path = argv[1]
    exp = json.load(open(export_path))
    data_path = find_data(export_path, argv)
    data = json.load(open(data_path))
    problems = []

    for key in ("schema", "package_version", "data_sha256", "claim_ids", "exported_at", "kind", "orders"):
        if key not in exp:
            problems.append(f"missing field {key}")
    if problems:
        return report(problems, export_path)
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    if digest != data.get("data_sha256"):
        problems.append("data.json does not match its own data_sha256")
    if exp["data_sha256"] != data.get("data_sha256"):
        problems.append("export data_sha256 differs from this data.json")
    if exp["schema"] != 1 or exp["kind"] != "order-comparison":
        problems.append("unexpected schema or kind")
    if exp["package_version"] != data.get("package_version"):
        problems.append("package_version differs")

    claims = {c["id"]: c for c in data["claims"]}
    for cid in exp["claim_ids"]:
        if cid not in claims:
            problems.append(f"claim {cid} is not in data.json")
    orders = {o["key"]: o for o in data["orders"]}
    in_package = False
    for label in ("a", "b"):
        o = exp["orders"].get(label)
        if not o:
            problems.append(f"order {label} missing")
            continue
        src = orders.get(o.get("key"))
        if not src:
            problems.append(f"order {label}: {o.get('key')} is not one of the site's orders")
            continue
        for field in FIELDS:
            if o.get(field) != src[field]:
                problems.append(f"order {label}: {field} differs from data.json")
        if o.get("claim") not in exp["claim_ids"]:
            problems.append(f"order {label}: its claim {o.get('claim')} is not listed in claim_ids")
        if o.get("claim_text") != claims.get(src["claim"], {}).get("text"):
            problems.append(f"order {label}: claim_text differs from claim {src['claim']}")
        values = claims.get(src["claim"], {}).get("display_values", [])
        for s in o["received"] + o["kept"] + [o["forward"], o["ensemble"], o["random"]]:
            if s not in values:
                problems.append(f"order {label}: {s} is not a display value of {src['claim']}")
        in_package = package_checks(o, problems, f"order {label}") or in_package
    return report(problems, export_path, data_path, in_package, exp)


def report(problems, export_path, data_path=None, in_package=False, exp=None):
    for p in problems:
        print("FAIL", p)
    if problems:
        print(f"export check FAIL: {len(problems)} problems in {os.path.basename(export_path)}")
        return 1
    scope = "data.json, claims.json and the analysis file" if in_package else "data.json"
    print(f"export check PASS: orders {exp['orders']['a']['claim']} and {exp['orders']['b']['claim']}, "
          f"{len(exp['claim_ids'])} claim ids, data sha256 {exp['data_sha256'][:12]}, checked against {scope}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

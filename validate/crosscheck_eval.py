"""Second independent validation of the evaluation run and its clean rerun.

Written by a stage 10 agent that read neither src/chainerr, scripts/ nor the other
validators in this folder. Sources: PROTOCOL.md (Hypothesis, Data, Evaluation cohort,
Methods, Control, Primary endpoint, Analysis plan, Secondary measures, Rerun
tolerance), the NRC zip, the per-item label files, progress.jsonl and the field
names of analysis.json. numpy is used only for the Monte Carlo parts (bootstrap and
random forwarding), with a seed of its own, so those parts are checked within a
tolerance and never exactly.

Usage:
  environment/.venv/bin/python -B validate/crosscheck_eval.py --out results/<name>-validation.json
"""
import argparse
import copy
import hashlib
import itertools
import json
import math
import os
import re
import statistics
import sys
import zipfile
from bisect import bisect_right
from fractions import Fraction

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_ZIP = os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache", "semeval2016", "stance-data-all-annotations.zip")
LABELS = ("for", "against", "neutral")
GOLD_MAP = {"FAVOR": "for", "AGAINST": "against", "NONE": "neutral"}
NRC_FILES = (
    ("trial", "data-all-annotations/trialdata-all-annotations.txt", 100),
    ("train", "data-all-annotations/trainingdata-all-annotations.txt", 2814),
    ("test", "data-all-annotations/testdata-taskA-all-annotations.txt", 1249),
)
MODELS = ("granite33_2b", "qwen25_05b", "qwen25_15b", "qwen3_17b")
# PROTOCOL.md Secondary measures item 2 and the --chain flag of the Methods command.
FIXED_ORDER = ("qwen3_17b", "granite33_2b", "qwen25_15b", "qwen25_05b")
GROUPS = {
    "same_series": lambda a, b: {a, b} == {"qwen25_15b", "qwen25_05b"},
    "same_vendor_other_series": lambda a, b: "qwen3_17b" in (a, b) and "granite33_2b" not in (a, b),
    "different_vendor": lambda a, b: "granite33_2b" in (a, b),
}
EXACT = 1e-9
SEED = 4417
BOOT = 2000
RANDOM_TRIALS = 200
REPORTED_RANDOM_TRIALS = 20


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def rel(path):
    return os.path.relpath(path, PKG)


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail="", gating=True):
        self.items.append({"name": name, "ok": bool(ok), "gating": gating, "detail": detail})

    def close(self, name, got, want, tol=EXACT):
        ok = got is not None and want is not None and abs(got - want) <= tol
        self.add(name, ok, f"recomputed {got!r}, reported {want!r}, tolerance {tol}")

    def equal(self, name, got, want):
        self.add(name, got == want, f"recomputed {got!r}, reported {want!r}")

    def failed(self):
        return [c["name"] for c in self.items if c["gating"] and not c["ok"]]



def decode_line(raw):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def read_nrc(zip_path):
    out = {}
    with zipfile.ZipFile(zip_path) as z:
        for split, name, _ in NRC_FILES:
            rows = []
            lines = z.read(name).split(b"\n")
            header = decode_line(lines[0]).rstrip("\r").split("\t")
            i_id, i_target, i_stance = header.index("ID"), header.index("Target"), header.index("Stance")
            for raw in lines[1:]:
                line = decode_line(raw).rstrip("\r")
                if not line.strip():
                    continue
                f = line.split("\t")
                rows.append({"key": f"{split}:{f[i_id]}", "id": f[i_id], "target": f[i_target], "gold": GOLD_MAP[f[i_stance]]})
            out[split] = rows
    return out


def is_dev(split, nrc_id):
    digest = hashlib.sha256(f"chainerr-dev:{split}:{nrc_id}".encode()).hexdigest()
    return int(digest[:8], 16) % 10 == 0


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]



def class_f1(gold, pred, cls):
    tp = sum(1 for g, p in zip(gold, pred) if g == cls and p == cls)
    fp = sum(1 for g, p in zip(gold, pred) if g != cls and p == cls)
    fn = sum(1 for g, p in zip(gold, pred) if g == cls and p != cls)
    return 0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn)


def macro_f1(gold, pred):
    return sum(class_f1(gold, pred, c) for c in LABELS) / len(LABELS)


def favg(gold, pred):
    return (class_f1(gold, pred, "for") + class_f1(gold, pred, "against")) / 2


def accuracy(gold, pred):
    return sum(1 for g, p in zip(gold, pred) if g == p) / len(gold)


def keep_top(conf, reaching, k):
    """Top k of `reaching` by confidence with ties at the cutoff kept (PROTOCOL.md Methods)."""
    if k <= 0:
        return [], list(reaching)
    thr = sorted((conf[j] for j in reaching), reverse=True)[k - 1]
    return [j for j in reaching if conf[j] >= thr], [j for j in reaching if conf[j] < thr]


def forward_sets(data, order):
    reaching = list(range(data["n"]))
    kept = []
    m = len(order)
    for i, model in enumerate(order):
        if i == m - 1:
            kept.append(reaching)
            break
        keep, reaching = keep_top(data["conf"][model], reaching, len(reaching) // (m - i))
        kept.append(keep)
    return kept


def chain_outputs(data, order):
    kept = forward_sets(data, order)
    n = data["n"]
    fwd_pred = [None] * n
    stop = [None] * n
    for i, idx in enumerate(kept):
        for j in idx:
            fwd_pred[j] = data["pred"][order[i]][j]
            stop[j] = i
    best_rank = [-1.0] * n
    ens_pred = [None] * n
    for i, model in enumerate(order):
        reached = [j for k in kept[i:] for j in k]
        conf = data["conf"][model]
        ordered = sorted(conf[j] for j in reached)
        size = len(reached)
        for j in reached:
            r = bisect_right(ordered, conf[j]) / size
            if r > best_rank[j]:
                best_rank[j] = r
                ens_pred[j] = data["pred"][model][j]
    return kept, fwd_pred, ens_pred, stop


def pair_stats(data, a, b):
    n = data["n"]
    keep, fwd = keep_top(data["conf"][a], list(range(n)), n // 2)
    gold = data["gold"]
    err_b = [data["pred"][b][j] != gold[j] for j in range(n)]
    err_a = [data["pred"][a][j] != gold[j] for j in range(n)]
    acc_a = 1 - sum(err_a) / n
    acc_b = 1 - sum(err_b) / n
    eb_fwd = sum(err_b[j] for j in fwd) / len(fwd)
    eb_keep = sum(err_b[j] for j in keep) / len(keep)
    acc_a_keep = 1 - sum(err_a[j] for j in keep) / len(keep)
    acc_b_fwd = 1 - eb_fwd
    ks, fs = len(keep) / n, len(fwd) / n
    chain_correct = sum(1 - err_a[j] for j in keep) + sum(1 - err_b[j] for j in fwd)
    ma, mb = sum(err_a) / n, sum(err_b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(err_a, err_b)) / n
    phi = cov / math.sqrt(ma * (1 - ma) * mb * (1 - mb))
    return {
        "a": a, "b": b, "n_keep": len(keep), "n_fwd": len(fwd), "penalty": eb_fwd - eb_keep,
        "selection": ks * (acc_a_keep - acc_a), "transfer": fs * (acc_b_fwd - acc_b),
        "chain_acc": chain_correct / n, "acc_a": acc_a, "acc_b": acc_b,
        "gain_over_better": chain_correct / n - max(acc_a, acc_b), "phi_errors": phi,
        "_keep": keep, "_fwd": fwd,
    }


def subset_pooled(data, pairs, subset):
    vals = []
    for p in pairs:
        err_b = [data["pred"][p["b"]][j] != data["gold"][j] for j in range(data["n"])]
        fwd = [j for j in p["_fwd"] if j in subset]
        keep = [j for j in p["_keep"] if j in subset]
        vals.append(sum(err_b[j] for j in fwd) / len(fwd) - sum(err_b[j] for j in keep) / len(keep))
    return sum(vals) / len(vals)


def average_ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(x, y):
    rx, ry = average_ranks(x), average_ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    return num / math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))


def mcnemar_exact(x_only, y_only):
    n, k = x_only + y_only, min(x_only, y_only)
    if n == 0:
        return 1.0
    tail = Fraction(sum(math.comb(n, i) for i in range(k + 1)), 2 ** n)
    return float(min(Fraction(1), 2 * tail))


def holm(ps):
    order = sorted(ps, key=lambda name: ps[name])
    out, running = {}, 0.0
    for i, name in enumerate(order):
        running = max(running, min(1.0, (len(order) - i) * ps[name]))
        out[name] = running
    return out


def outcome_rule(pooled, ci):
    lo, hi = ci
    if hi - lo > 0.06:
        return 1
    if lo >= -0.03 and hi <= 0.03:
        return 2
    if lo > 0 and pooled >= 0.05:
        return 3
    if lo > 0:
        return 4
    if hi < 0:
        return 5
    return 6


def verdict_matches(rule, text):
    t = text.lower()
    return {
        1: t.startswith("inconclusive"), 6: t.startswith("inconclusive"),
        2: t.startswith("not correlated"), 5: t.startswith("anti-correlated"),
        3: t.startswith("correlated") and "below" not in t,
        4: t.startswith("correlated") and "below" in t,
    }[rule]



def prepare(rows, nrc):
    keys = [r["key"] for r in rows[MODELS[0]]]
    data = {"n": len(keys), "keys": keys, "gold": [r["gold"] for r in rows[MODELS[0]]],
            "target": [r["target"] for r in rows[MODELS[0]]], "pred": {}, "conf": {}}
    for m in MODELS:
        data["pred"][m] = [r["pred"] for r in rows[m]]
        data["conf"][m] = [r["conf"] for r in rows[m]]
    return data


def deterministic_suite(rows, analysis, nrc, token_ids):
    """Every check that needs no random draws; it is rerun on each planted corruption."""
    c = Checks()
    nrc_all = [r for split, _, _ in NRC_FILES for r in nrc[split]]
    for split, _, count in NRC_FILES:
        c.equal(f"split: NRC {split} file holds {count} items", len(nrc[split]), count)
    c.equal("split: NRC items in all three files", len(nrc_all), 4163)
    dev = [r for r in nrc_all if is_dev(r["key"].split(":")[0], r["id"])]
    evals = [r for r in nrc_all if not is_dev(r["key"].split(":")[0], r["id"])]
    c.equal("split: cohort rule gives 416 development items", len(dev), 416)
    c.equal("split: cohort rule gives 3,747 evaluation items", len(evals), 3747)
    eval_keys = [r["key"] for r in evals]
    by_key = {r["key"]: r for r in nrc_all}
    for m in MODELS:
        keys = [r["key"] for r in rows[m]]
        c.add(f"cohort: {m} holds exactly the evaluation keys in NRC file order", keys == eval_keys,
              f"{len(keys)} rows, {len(set(keys))} distinct keys, {sum(1 for k in keys if k in by_key and is_dev(k.split(':')[0], by_key[k]['id']))} development keys")
        bad_gold = sum(1 for r in rows[m] if r["key"] not in by_key or r["gold"] != by_key[r["key"]]["gold"])
        bad_target = sum(1 for r in rows[m] if r["key"] not in by_key or r["target"] != by_key[r["key"]]["target"])
        c.add(f"cohort: {m} gold labels equal the NRC zip", bad_gold == 0, f"{bad_gold} of {len(rows[m])} differ")
        c.add(f"cohort: {m} targets equal the NRC zip", bad_target == 0, f"{bad_target} of {len(rows[m])} differ")
        bad_pred = bad_conf = 0
        for r in rows[m]:
            lp = r["label_logprobs"]
            top = sorted(range(3), key=lambda i: lp[i], reverse=True)
            bad_pred += r["pred"] != LABELS[top[0]]
            bad_conf += abs(r["conf"] - (lp[top[0]] - lp[top[1]])) > 1e-6
        c.add(f"scoring: {m} label is the argmax of the three label log probabilities", bad_pred == 0, f"{bad_pred} of {len(rows[m])} differ")
        c.add(f"scoring: {m} confidence is top-1 minus top-2 label log probability", bad_conf == 0, f"{bad_conf} of {len(rows[m])} differ by more than 1e-6")
    aligned = all([r["key"] for r in rows[m]] == [r["key"] for r in rows[MODELS[0]]] for m in MODELS)
    c.add("cohort: the four label files list the same keys in the same order", aligned)
    if not aligned or any(len(rows[m]) != len(rows[MODELS[0]]) for m in MODELS):
        return c, None

    data = prepare(rows, nrc)
    n = data["n"]
    gold = data["gold"]
    c.equal("analysis: n_items", n, analysis.get("n_items"))
    c.equal("analysis: models", sorted(MODELS), sorted(analysis.get("models", [])))
    rec = {"singles": {}, "pairs": [], "rows": {}}

    for m in MODELS:
        pred, conf = data["pred"][m], data["conf"][m]
        top, rest = keep_top(conf, list(range(n)), n // 3)
        s = {"macro_f1": macro_f1(gold, pred), "accuracy": accuracy(gold, pred),
             "free_token_not_label": sum(1 for r in rows[m] if r["free_token"].strip().lower() not in LABELS) / n,
             "acc_top_third": accuracy([gold[j] for j in top], [pred[j] for j in top]),
             "acc_rest": accuracy([gold[j] for j in rest], [pred[j] for j in rest]), "n_top_third": len(top)}
        rec["singles"][m] = s
        by_id = sum(1 for r in rows[m] if r["free_token_id"] not in token_ids[m]) / n
        c.add(f"singles: {m} free_token_not_label read as token ids instead of words", True,
              f"{by_id!r} when a free token counts only if its id is one of the three label token ids; the word reading (case and spaces ignored) is the gating one", gating=False)
        rep = analysis.get("singles", {}).get(m, {})
        for k, v in s.items():
            if k == "n_top_third":
                c.equal(f"singles: {m} {k}", v, rep.get(k))
            else:
                c.close(f"singles: {m} {k}", v, rep.get(k))

    pen = analysis.get("penalty", {})
    rep_pairs = {(p.get("a"), p.get("b")): p for p in pen.get("pairs", [])}
    c.equal("pairs: 12 distinct ordered pairs reported", (len(pen.get("pairs", [])), sorted(rep_pairs)), (12, sorted(itertools.permutations(MODELS, 2))))
    c.equal("pairs: penalty.n_pairs", 12, pen.get("n_pairs"))
    c.equal("pairs: penalty.n_items", n, pen.get("n_items"))
    for a, b in itertools.permutations(MODELS, 2):
        s = pair_stats(data, a, b)
        rec["pairs"].append(s)
        rp = rep_pairs.get((a, b), {})
        for k in ("n_keep", "n_fwd"):
            c.equal(f"pair {a}>{b}: {k}", s[k], rp.get(k))
        for k in ("penalty", "selection", "transfer", "chain_acc", "acc_a", "acc_b", "gain_over_better", "phi_errors"):
            c.close(f"pair {a}>{b}: {k}", s[k], rp.get(k))
        if rp:
            ks, fs = rp["n_keep"] / n, rp["n_fwd"] / n
            c.close(f"identity {a}>{b}: transfer = -(kept share)(forwarded share)(penalty)", rp["transfer"], -ks * fs * rp["penalty"], 1e-12)
            c.close(f"identity {a}>{b}: gain over random forwarding = selection + transfer",
                    rp["chain_acc"] - (ks * rp["acc_a"] + fs * rp["acc_b"]), rp["selection"] + rp["transfer"], 1e-12)
            c.equal(f"identity {a}>{b}: kept + forwarded = cohort", rp["n_keep"] + rp["n_fwd"], n)
    pooled = sum(p["penalty"] for p in rec["pairs"]) / 12
    rec["pooled_penalty"] = pooled
    c.close("primary endpoint: pooled penalty over the 12 pairs", pooled, pen.get("pooled_penalty"))
    if len(rep_pairs) == 12:
        c.close("primary endpoint: reported pooled penalty is the mean of the reported pair penalties",
                sum(p["penalty"] for p in rep_pairs.values()) / 12, pen.get("pooled_penalty"), 1e-12)
    ci = pen.get("ci95")
    if isinstance(ci, list) and len(ci) == 2 and isinstance(pen.get("pooled_penalty"), float):
        rule = outcome_rule(pen["pooled_penalty"], ci)
        rec["rule_from_reported_interval"] = rule
        c.add("verdict: outcome rules applied to the reported penalty and interval", verdict_matches(rule, analysis.get("verdict", "")),
              f"rule {rule}, reported verdict {analysis.get('verdict')!r}")
        c.add("verdict: reported interval contains the reported penalty", ci[0] <= pen["pooled_penalty"] <= ci[1], f"{ci}")
    else:
        c.add("verdict: reported interval present", False, f"{ci!r}")

    rep_groups = analysis.get("pair_groups", {})
    for g, member in GROUPS.items():
        vals = [p["penalty"] for p in rec["pairs"] if member(p["a"], p["b"])]
        c.equal(f"groups: {g} n_pairs", len(vals), rep_groups.get(g, {}).get("n_pairs"))
        c.close(f"groups: {g} median penalty", statistics.median(vals), rep_groups.get(g, {}).get("median_penalty"))
    pens = [p["penalty"] for p in rec["pairs"]]
    gains = [p["gain_over_better"] for p in rec["pairs"]]
    rho = spearman(pens, gains)
    rec["spearman_average_ranks"] = rho
    c.close("H2: Spearman of penalty and gain over the better link (average ranks)", rho, analysis.get("spearman_penalty_vs_gain"))
    c.add("H2: no tied penalties or gains among the 12 pairs (rounded to 1e-12)",
          len({round(x, 12) for x in pens}) == 12 and len({round(x, 12) for x in gains}) == 12,
          f"{len({round(x, 12) for x in pens})} distinct penalties, {len({round(x, 12) for x in gains})} distinct gains", gating=False)
    c.close("secondary: mean selection", sum(p["selection"] for p in rec["pairs"]) / 12, analysis.get("mean_selection"))
    c.close("secondary: mean transfer", sum(p["transfer"] for p in rec["pairs"]) / 12, analysis.get("mean_transfer"))

    for field, values in (("per_target_penalty", data["target"]), ("per_gold_class_penalty", gold)):
        rep = analysis.get(field, {})
        c.equal(f"{field}: groups", sorted(set(values)), sorted(rep))
        for v in sorted(set(values)):
            subset = {j for j in range(n) if values[j] == v}
            c.equal(f"{field}: {v} n_items", len(subset), rep.get(v, {}).get("n_items"))
            c.close(f"{field}: {v} pooled penalty", subset_pooled(data, rec["pairs"], subset), rep.get(v, {}).get("pooled_penalty"))

    rep_rows = analysis.get("baseline_rows", {})
    for length in (2, 3, 4):
        rows_l = rep_rows.get(str(length), [])
        orders = [tuple(r["order"]) for r in rows_l]
        c.equal(f"chains: length {length} lists every ordered chain once", sorted(orders), sorted(itertools.permutations(MODELS, length)))
        mine = []
        for r in rows_l:
            order = tuple(r["order"])
            kept, fp, ep, _ = chain_outputs(data, order)
            f1s = [rec["singles"][m]["macro_f1"] for m in order]
            row = {"order": order, "forward_f1": macro_f1(gold, fp), "ensemble_f1": macro_f1(gold, ep),
                   "avg_single_f1": sum(f1s) / len(f1s), "best_single_f1": max(f1s), "forward_acc": accuracy(gold, fp),
                   "ensemble_acc": accuracy(gold, ep), "ensemble_favg": favg(gold, ep), "kept_sizes": [len(k) for k in kept]}
            mine.append(row)
            tag = f"chain {'>'.join(order)}"
            c.equal(f"{tag}: kept_sizes", row["kept_sizes"], r.get("kept_sizes"))
            for k in ("forward_f1", "ensemble_f1", "avg_single_f1", "best_single_f1", "forward_acc", "ensemble_acc", "ensemble_favg"):
                c.close(f"{tag}: {k}", row[k], r.get(k))
        rec["rows"][length] = mine
        means = analysis.get("baseline_means", {}).get(str(length), {})
        for k in ("avg_single_f1", "forward_f1", "ensemble_f1", "best_single_f1"):
            if mine:
                c.close(f"means: length {length} {k}", sum(r[k] for r in mine) / len(mine), means.get(k))
        if rows_l:
            c.close(f"means: length {length} random_f1 is the mean of the reported rows",
                    sum(r["random_f1"] for r in rows_l) / len(rows_l), means.get("random_f1"), 1e-12)
    if rec["rows"].get(4):
        share = sum(1 for r in rec["rows"][4] if r["ensemble_f1"] > r["best_single_f1"]) / len(rec["rows"][4])
        c.close("secondary: share of length-4 chains where the ensemble beats its best single link", share,
                analysis.get("share_len4_ensemble_beats_best_single"))

    ct = analysis.get("chain_tests", {})
    c.equal("chain tests: fixed order", list(FIXED_ORDER), ct.get("order"))
    best = max(FIXED_ORDER, key=lambda m: rec["singles"][m]["macro_f1"])
    c.equal("chain tests: best single link by macro F1", best, ct.get("best_single"))
    c.add("chain tests: the same link is best by accuracy", best == max(FIXED_ORDER, key=lambda m: rec["singles"][m]["accuracy"]), best, gating=False)
    _, fp, ep, _ = chain_outputs(data, FIXED_ORDER)
    correct = {"ensemble": [ep[j] == gold[j] for j in range(n)], "forward": [fp[j] == gold[j] for j in range(n)],
               "best": [data["pred"][best][j] == gold[j] for j in range(n)]}
    tests = ct.get("tests", {})
    ps = {}
    for name, x, y in (("ensemble_vs_best_single", "ensemble", "best"), ("ensemble_vs_forward", "ensemble", "forward")):
        xo = sum(1 for u, v in zip(correct[x], correct[y]) if u and not v)
        yo = sum(1 for u, v in zip(correct[x], correct[y]) if v and not u)
        t = tests.get(name, {})
        c.equal(f"chain tests: {name} x_only_correct", xo, t.get("x_only_correct"))
        c.equal(f"chain tests: {name} y_only_correct", yo, t.get("y_only_correct"))
        c.equal(f"chain tests: {name} discordant", xo + yo, t.get("discordant"))
    rec["forward_correct_fixed_chain"] = sum(correct["forward"])
    for name, t in tests.items():
        xo, yo = t.get("x_only_correct", 0), t.get("y_only_correct", 0)
        ps[name] = mcnemar_exact(xo, yo)
        c.close(f"chain tests: {name} exact McNemar p", ps[name], t.get("p"), max(1e-12, 1e-6 * ps[name]))
        c.equal(f"chain tests: {name} discordant = x_only + y_only", xo + yo, t.get("discordant"))
        c.equal(f"chain tests: {name} 30-pair floor", xo + yo >= 30, t.get("floor_met"))
    adj = holm(ps) if ps else {}
    for name, v in adj.items():
        c.close(f"chain tests: {name} Holm-adjusted p", v, tests[name].get("p_holm"), max(1e-12, 1e-6 * v))
    c.equal("chain tests: three tests reported", sorted(tests), ["ensemble_vs_best_single", "ensemble_vs_forward", "forward_vs_random"])
    return c, (data, rec)



def monte_carlo(c, data, rec, analysis, rng):
    n = data["n"]
    gold_idx = np.array([LABELS.index(g) for g in data["gold"]])
    pairs = rec["pairs"]
    feats = np.zeros((n, 4 * len(pairs)))
    for p_i, p in enumerate(pairs):
        err_b = np.array([data["pred"][p["b"]][j] != data["gold"][j] for j in range(n)], dtype=float)
        fwd = np.zeros(n)
        fwd[p["_fwd"]] = 1.0
        keep = 1.0 - fwd
        feats[:, 4 * p_i:4 * p_i + 4] = np.stack([fwd, keep, err_b * fwd, err_b * keep], axis=1)
    targets = sorted(set(data["target"]))
    strata = [np.array([j for j in range(n) if data["target"][j] == t]) for t in targets]
    pooled = np.empty(BOOT)
    chunk = 250
    for start in range(0, BOOT, chunk):
        size = min(chunk, BOOT - start)
        draws = np.concatenate([s[rng.integers(0, len(s), size=(size, len(s)))] for s in strata], axis=1)
        flat = (np.arange(size)[:, None] * n + draws).ravel()
        counts = np.bincount(flat, minlength=size * n).reshape(size, n).astype(float)
        sums = counts @ feats
        pen = sums[:, 2::4] / sums[:, 0::4] - sums[:, 3::4] / sums[:, 1::4]
        pooled[start:start + size] = pen.mean(axis=1)
    lo, hi = np.percentile(pooled, [2.5, 97.5])
    sd = float(pooled.std(ddof=1))
    pen = analysis["penalty"]
    tol = 0.4 * pen["boot_sd"]
    mc = {"bootstrap_resamples": BOOT, "seed": SEED, "ci95": [float(lo), float(hi)], "boot_sd": sd, "interval_tolerance": tol}
    c.add("bootstrap: lower bound within 0.4 bootstrap SD of the reported bound", abs(lo - pen["ci95"][0]) <= tol, f"validator {lo:.6f}, reported {pen['ci95'][0]:.6f}, tolerance {tol:.6f}")
    c.add("bootstrap: upper bound within 0.4 bootstrap SD of the reported bound", abs(hi - pen["ci95"][1]) <= tol, f"validator {hi:.6f}, reported {pen['ci95'][1]:.6f}, tolerance {tol:.6f}")
    c.add("bootstrap: SD within 10% of the reported SD", abs(sd - pen["boot_sd"]) <= 0.1 * pen["boot_sd"], f"validator {sd:.6f}, reported {pen['boot_sd']:.6f}")
    rule = outcome_rule(rec["pooled_penalty"], [float(lo), float(hi)])
    mc["rule_from_validator_interval"] = rule
    c.add("verdict: the validator's own interval gives the same outcome rule", rule == rec.get("rule_from_reported_interval"), f"rule {rule}")

    worst = 0.0
    rand_sim = {}
    for length in (2, 3, 4):
        for row, rep in zip(rec["rows"][length], analysis["baseline_rows"][str(length)]):
            order, sizes = row["order"], row["kept_sizes"]
            preds = np.array([[LABELS.index(x) for x in data["pred"][m]] for m in order])
            link = np.repeat(np.arange(len(order)), sizes)
            f1s, corr = [], []
            keep_corr = order == FIXED_ORDER
            for _ in range(RANDOM_TRIALS):
                assign = np.empty(n, dtype=int)
                assign[rng.permutation(n)] = link
                lab = preds[assign, np.arange(n)]
                cm = np.bincount(gold_idx * 3 + lab, minlength=9).reshape(3, 3)
                tp = np.diag(cm)
                denom = cm.sum(axis=0) + cm.sum(axis=1)
                f1s.append(float(np.where(tp > 0, 2 * tp / np.maximum(denom, 1), 0.0).mean()))
                if keep_corr:
                    corr.append(lab == gold_idx)
            mean, sd_t = float(np.mean(f1s)), float(np.std(f1s, ddof=1))
            se = sd_t * math.sqrt(1 / REPORTED_RANDOM_TRIALS + 1 / RANDOM_TRIALS)
            z = abs(rep["random_f1"] - mean) / se if se > 0 else float("inf")
            worst = max(worst, z)
            if order == FIXED_ORDER:
                rand_sim = {"correct": [int(x.sum()) for x in corr], "corr": corr}
    c.add(f"random forwarding: all 60 reported random_f1 within 5 standard errors of {RANDOM_TRIALS} validator trials", worst <= 5, f"worst z {worst:.2f}")
    mc["random_forwarding_worst_z"] = worst

    t = analysis["chain_tests"]["tests"]["forward_vs_random"]
    implied = rec["forward_correct_fixed_chain"] - (t["x_only_correct"] - t["y_only_correct"])
    _, fp, _, _ = chain_outputs(data, FIXED_ORDER)
    fwd_ok = np.array([fp[j] == data["gold"][j] for j in range(n)])
    disc = [int((fwd_ok & ~r).sum() + (r & ~fwd_ok).sum()) for r in rand_sim["corr"]]
    zc = abs(implied - np.mean(rand_sim["correct"])) / np.std(rand_sim["correct"], ddof=1)
    zd = abs(t["discordant"] - np.mean(disc)) / np.std(disc, ddof=1)
    c.add("chain tests: forward_vs_random implied random-draw correct count within 5 SD of validator draws", zc <= 5,
          f"implied {implied}, validator mean {np.mean(rand_sim['correct']):.1f}, z {zc:.2f}")
    c.add("chain tests: forward_vs_random discordant count within 5 SD of validator draws", zd <= 5,
          f"reported {t['discordant']}, validator mean {np.mean(disc):.1f}, z {zd:.2f}")
    mc["forward_vs_random_z"] = {"random_correct": float(zc), "discordant": float(zd)}
    return mc



def leaves(o, path=""):
    if isinstance(o, dict):
        for k in sorted(o):
            yield from leaves(o[k], f"{path}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, f"{path}/{i}")
    else:
        yield path, o


def rerun_crosscheck(c, original_analysis, rec):
    base = os.path.join(PKG, "results", "rerun", "extension")
    record_path = os.path.join(PKG, "results", "rerun-extension-run-1.json")
    out = {}
    for m in MODELS:
        a = sha256_file(os.path.join(PKG, "private", "runs", "extension", "run-1", f"labels-{m}.jsonl"))
        b = sha256_file(os.path.join(PKG, "private", "runs", "rerun", "extension", "rerun-1", f"labels-{m}.jsonl"))
        c.add(f"rerun: {m} clean-rerun label file is byte-identical to run-1", a == b, f"{a[:12]} against {b[:12]}")
    want = dict(leaves(original_analysis))
    for sub in ("rerun-1", "rerun-1-original-labels"):
        with open(os.path.join(base, sub, "analysis.json")) as f:
            got = dict(leaves(json.load(f)))
        diff = [k for k in set(want) | set(got) if want.get(k) != got.get(k)]
        out[sub] = {"leaves": len(want), "differing": len(diff)}
        c.add(f"rerun: results/rerun/extension/{sub}/analysis.json equals run-1 in every leaf", not diff, f"{len(want)} leaves, {len(diff)} differ")
    with open(record_path) as f:
        record = json.load(f)
    c.add("rerun: the rerun record says matched with no differences", record.get("matched") is True and record.get("differences") == [], "")
    c.close("rerun: the rerun record's primary endpoint equals the validator's", record["details"]["primary_endpoint"]["rerun"], rec["pooled_penalty"])
    with open(os.path.join(base, "rerun-1", "progress.jsonl")) as f:
        prog = [json.loads(line) for line in f if line.strip()]
    passes = {p["step"][len("label-"):]: p for p in prog if p.get("step", "").startswith("label-")}
    c.add("rerun: every rerun step exited 0", all(p.get("returncode") == 0 and not p.get("timed_out") for p in prog), f"{len(prog)} steps: {[p.get('step') for p in prog]}")
    c.equal("rerun: one rerun model pass per model", sorted(passes), sorted(MODELS))
    for m, p in sorted(passes.items()):
        c.equal(f"rerun: {m} rerun pass output_sha256 equals the run-1 label file", p.get("output_sha256"),
                sha256_file(os.path.join(PKG, "private", "runs", "extension", "run-1", f"labels-{m}.jsonl")))
    return out



def corruptions(rows, analysis, data, rec):
    pair0 = next(p for p in rec["pairs"] if p["a"] == "qwen3_17b" and p["b"] == "granite33_2b")
    conf_a = data["conf"]["qwen3_17b"]
    thr = min(conf_a[j] for j in pair0["_keep"])
    j_up = max(pair0["_fwd"], key=lambda j: conf_a[j])
    j_flip = next(j for j in pair0["_keep"] if data["pred"]["qwen3_17b"][j] == data["gold"][j])
    out = []

    def swap_rows(r, models, i, j):
        for m in models:
            r[m][i], r[m][j] = r[m][j], r[m][i]

    def raise_conf(r):
        row = r["qwen3_17b"][j_up]
        new_conf = thr + 0.5
        lp = row["label_logprobs"]
        top = LABELS.index(row["pred"])
        for i in range(3):
            if i != top:
                lp[i] = lp[top] - new_conf
        row["conf"] = new_conf

    def flip_pred(r):
        row = r["qwen3_17b"][j_flip]
        lp = row["label_logprobs"]
        order = sorted(range(3), key=lambda i: lp[i], reverse=True)
        lp[order[0]], lp[order[1]] = lp[order[1]], lp[order[0]]
        row["pred"] = LABELS[order[1]]

    def drop_item(r):
        for m in MODELS:
            del r[m][17]

    def replace_with_dev(r):
        for m in MODELS:
            row = r[m][100]
            row["key"], row["target"], row["gold"] = DEV_EXAMPLE["key"], DEV_EXAMPLE["target"], DEV_EXAMPLE["gold"]

    def flip_gold(r, models):
        for m in models:
            row = r[m][42]
            row["gold"] = next(x for x in LABELS if x != row["gold"])

    def set_field(obj, key, value):
        obj[key] = value

    def swap_pair_penalties(a):
        p = a["penalty"]["pairs"]
        p[0]["penalty"], p[5]["penalty"] = p[5]["penalty"], p[0]["penalty"]

    def move_one(a):
        p = a["penalty"]["pairs"][2]
        p["n_keep"] -= 1
        p["n_fwd"] += 1

    def shift_sizes(a):
        k = a["baseline_rows"]["3"][5]["kept_sizes"]
        k[0] += 1
        k[-1] -= 1

    def bump_discordant(a):
        t = a["chain_tests"]["tests"]["ensemble_vs_best_single"]
        t["x_only_correct"] += 1
        t["discordant"] += 1

    def label_case(name, mutate):
        r = copy.deepcopy(rows)
        mutate(r)
        out.append((name, r, analysis))

    def analysis_case(name, mutate):
        a = copy.deepcopy(analysis)
        mutate(a)
        out.append((name, rows, a))

    label_case("reorder: two rows swapped in one label file (qwen25_15b)", lambda r: swap_rows(r, ["qwen25_15b"], 10, 2000))
    label_case("reorder: the same two rows swapped in all four label files", lambda r: swap_rows(r, MODELS, 10, 2000))
    label_case("score change: one confidence raised across the two-link cutoff, log probabilities kept consistent", raise_conf)
    label_case("membership change: one evaluation item dropped from all four label files", drop_item)
    label_case("membership change: one evaluation item replaced by a development item in all four files", replace_with_dev)
    label_case("label flip: one prediction changed by swapping its top two log probabilities (qwen3_17b)", flip_pred)
    label_case("label flip: one gold label changed in one label file", lambda r: flip_gold(r, ["granite33_2b"]))
    label_case("label flip: one gold label changed in all four label files", lambda r: flip_gold(r, MODELS))
    analysis_case("score change: pooled penalty raised by 0.001", lambda a: set_field(a["penalty"], "pooled_penalty", a["penalty"]["pooled_penalty"] + 0.001))
    analysis_case("score change: one pair penalty raised by 0.0005", lambda a: set_field(a["penalty"]["pairs"][3], "penalty", a["penalty"]["pairs"][3]["penalty"] + 0.0005))
    analysis_case("score change: one length-4 ensemble F1 raised by 0.0001", lambda a: set_field(a["baseline_rows"]["4"][7], "ensemble_f1", a["baseline_rows"]["4"][7]["ensemble_f1"] + 0.0001))
    analysis_case("reorder: two pair penalties swapped in the analysis", swap_pair_penalties)
    analysis_case("membership change: one item moved from kept to forwarded in one pair's counts", move_one)
    analysis_case("membership change: one length-3 chain's kept sizes shifted by one item", shift_sizes)
    analysis_case("label flip: verdict replaced by the rule 3 text", lambda a: set_field(a, "verdict", "correlated, meeting the 5-point target"))
    analysis_case("score change: one discordant count in the paired tests raised by one", bump_discordant)
    analysis_case("score change: one Holm-adjusted p halved", lambda a: set_field(a["chain_tests"]["tests"]["ensemble_vs_forward"], "p_holm", a["chain_tests"]["tests"]["ensemble_vs_forward"]["p_holm"] / 2))
    return out


DEV_EXAMPLE = {}


def main():
    global BOOT, RANDOM_TRIALS
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="run-1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--boot", type=int, default=BOOT, help="bootstrap resamples (smoke tests only; the record uses 2000)")
    ap.add_argument("--trials", type=int, default=RANDOM_TRIALS, help="random-forwarding trials per chain")
    args = ap.parse_args()
    BOOT, RANDOM_TRIALS = args.boot, args.trials
    labels_dir = os.path.join(PKG, "private", "runs", "extension", args.run)
    res_dir = os.path.join(PKG, "results", "extension", args.run)
    paths = {
        "analysis": os.path.join(res_dir, "analysis.json"),
        "progress": os.path.join(res_dir, "progress.jsonl"),
        "run_record": os.path.join(PKG, "results", "extension-run.json"),
        "hashes": os.path.join(PKG, "results", "RESULT_HASHES.sha256"),
        "protocol": os.path.join(PKG, "PROTOCOL.md"),
        "freeze": os.path.join(PKG, "results", "freeze.json"),
    }
    label_paths = {m: os.path.join(labels_dir, f"labels-{m}.jsonl") for m in MODELS}
    inputs = {rel(p): sha256_file(p) for p in list(paths.values()) + list(label_paths.values())}
    inputs["cache/semeval2016/stance-data-all-annotations.zip"] = sha256_file(CACHE_ZIP)
    inputs[rel(os.path.abspath(__file__))] = sha256_file(os.path.abspath(__file__))

    with open(paths["analysis"]) as f:
        analysis = json.load(f)
    progress = read_jsonl(paths["progress"])
    with open(paths["run_record"]) as f:
        run_record = json.load(f)
    with open(paths["protocol"], encoding="utf-8") as f:
        protocol = f.read()
    with open(paths["freeze"]) as f:
        freeze = json.load(f)
    rows = {m: read_jsonl(p) for m, p in label_paths.items()}
    nrc = read_nrc(CACHE_ZIP)
    dev = next(r for split, _, _ in NRC_FILES for r in nrc[split] if is_dev(split, r["id"]))
    DEV_EXAMPLE.update(dev)

    pre = Checks()
    want_zip = re.search(r"stance-data-all-annotations\.zip`, sha256 ([0-9a-f]{64})", protocol)
    pre.add("hash: NRC zip sha256 equals PROTOCOL.md Data", want_zip is not None and want_zip.group(1) == inputs["cache/semeval2016/stance-data-all-annotations.zip"],
            inputs["cache/semeval2016/stance-data-all-annotations.zip"])
    seal_bad = [p for p, h in freeze["files"].items() if not os.path.exists(os.path.join(PKG, p)) or sha256_file(os.path.join(PKG, p)) != h]
    pre.add(f"hash: {len(freeze['files'])} sealed files unchanged since the seal", not seal_bad, f"{len(seal_bad)} changed: {seal_bad}")
    prog = {p["model"]: p for p in progress}
    token_ids = {}
    pre.equal("progress: one line per model", sorted(prog), sorted(MODELS))
    passes = {p["model"]: p for p in run_record.get("model_passes", [])}
    for m in MODELS:
        p = prog.get(m, {})
        tail = json.loads(p.get("stdout_tail", "{}").strip().splitlines()[-1]) if p.get("stdout_tail") else {}
        token_ids[m] = set(tail.get("label_token_ids", []))
        pre.add(f"progress: {m} pass exited 0 on the eval slice with 3,747 items",
                p.get("returncode") == 0 and not p.get("timed_out") and tail.get("slice") == "eval" and tail.get("items") == 3747, json.dumps(tail)[:160])
        pre.equal(f"hash: {m} label file equals progress.jsonl output_sha256", inputs[rel(label_paths[m])], p.get("output_sha256"))
        pre.equal(f"hash: {m} label file equals results/extension-run.json", inputs[rel(label_paths[m])], passes.get(m, {}).get("output_sha256"))
        pre.equal(f"progress: {m} three distinct label token ids", len(token_ids[m]), 3)
    listed = {}
    with open(paths["hashes"]) as f:
        for line in f:
            if line.strip():
                h, p = line.split()
                listed[p] = h
    for key in ("analysis", "progress"):
        r = rel(paths[key])
        pre.equal(f"hash: {r} equals results/RESULT_HASHES.sha256", inputs[r], listed.get(r))
        pre.equal(f"hash: {r} equals results/extension-run.json", inputs[r], run_record.get("output_sha256", {}).get(r))

    suite, state = deterministic_suite(rows, analysis, nrc, token_ids)
    checks = Checks()
    checks.items = pre.items + suite.items
    recomputed = {}
    mc = {}
    rerun = {}
    if state:
        data, rec = state
        rng = np.random.default_rng(SEED)
        mc = monte_carlo(checks, data, rec, analysis, rng)
        rerun = rerun_crosscheck(checks, analysis, rec)
        recomputed = {
            "primary_endpoint": rec["pooled_penalty"],
            "primary_endpoint_points": round(100 * rec["pooled_penalty"], 4),
            "pair_penalties": {f"{p['a']}>{p['b']}": p["penalty"] for p in rec["pairs"]},
            "kept_and_forwarded": {f"{p['a']}>{p['b']}": [p["n_keep"], p["n_fwd"]] for p in rec["pairs"]},
            "outcome_rule_from_reported_interval": rec.get("rule_from_reported_interval"),
            "spearman_average_ranks": rec["spearman_average_ranks"],
            "length4_means": {k: sum(r[k] for r in rec["rows"][4]) / 24 for k in ("forward_f1", "ensemble_f1", "avg_single_f1", "best_single_f1")},
            "monte_carlo": mc,
        }

    corruption_tests = []
    if state:
        clean_failed = set(suite.failed())
        for name, r, a in corruptions(rows, analysis, data, rec):
            res, _ = deterministic_suite(r, a, nrc, token_ids)
            new = [x for x in res.failed() if x not in clean_failed]
            corruption_tests.append({"name": name, "rejected": bool(new), "new_failed_checks": len(new), "first_failed": new[:4],
                                     "rejected_by_non_hash_check": bool(new)})

    gating = [c for c in checks.items if c["gating"]]
    passed = all(c["ok"] for c in gating) and bool(corruption_tests) and all(t["rejected"] for t in corruption_tests)
    out = {
        "validator": rel(os.path.abspath(__file__)),
        "scope": f"Evaluation cohort, {args.run} (3,747 items, four models) and its clean rerun rerun-1. A second validation by a fresh agent; results/extension-run-1-validation.json is the first.",
        "independence": "Imports nothing from src/chainerr, scripts/ or the other files in validate/; none of them was read. Definitions from PROTOCOL.md; field names from analysis.json.",
        "inputs": inputs,
        "passed": passed,
        "summary": {"checks": len(checks.items), "gating": len(gating), "gating_passed": sum(c["ok"] for c in gating),
                    "corruptions": len(corruption_tests), "corruptions_rejected": sum(t["rejected"] for t in corruption_tests)},
        "tolerances": {"exact": f"{EXACT} absolute for recomputed values; 1e-12 for identities; 1e-6 relative for p values",
                       "bootstrap": "interval bounds within 0.4 reported bootstrap SD, SD within 10%, same outcome rule (own draws, seed 4417)",
                       "random forwarding": f"reported 20-trial means within 5 standard errors of {RANDOM_TRIALS} validator trials"},
        "checks": checks.items,
        "corruption_tests": corruption_tests,
        "corruption_note": "Each corruption is applied to an in-memory copy and the whole deterministic suite is rerun on it. A corruption counts as rejected only if a gating check that passed on the clean data fails. The suite holds no file-hash checks, so every rejection comes from recomputation, cohort or consistency checks.",
        "rerun_crosscheck": rerun,
        "recomputed": recomputed,
    }
    with open(args.out, "x") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    s = out["summary"]
    print(f"passed={passed} gating {s['gating_passed']}/{s['gating']} corruptions rejected {s['corruptions_rejected']}/{s['corruptions']}")
    for c in gating:
        if not c["ok"]:
            print("FAIL", c["name"], c["detail"])
    for t in corruption_tests:
        if not t["rejected"]:
            print("NOT REJECTED", t["name"])
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

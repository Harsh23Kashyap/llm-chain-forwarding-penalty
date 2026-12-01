"""Separately implemented validator for the forwarding-penalty analysis of an LLM chain ensemble.

  python3 validate/validate_chain.py --labels private/runs/dev/dev-1 \
      --analysis results/dev/dev-1-k4/analysis.json --progress results/dev/dev-1/progress.jsonl \
      --slice dev --out results/dev-1-validation.json
  python3 validate/validate_chain.py --labels private/runs/extension/run-1 \
      --analysis results/extension/run-1/analysis.json --progress results/extension/run-1/progress.jsonl \
      --slice eval --out results/extension-run-1-validation.json --scope "Evaluation cohort, run-1"

Built from PROTOCOL.md (cohort rule, forwarding with ties kept, rank ensemble, penalty, selection and
transfer, outcome rules, stratified bootstrap, and the three Holm-adjusted exact McNemar tests on the
fixed length-4 chain with the 30-pair discordance floor) and the paper's metric (macro F1 over for,
against, neutral). Reads the per-item label files, the NRC zip, PROTOCOL.md, results/freeze.json and the
analysis under test. Standard library only; nothing from src/chainerr is imported.

Exact checks compare to 1e-9. Quantities that depend on the producer's random draws (random
forwarding, bootstrap intervals) are recomputed with this validator's own draws and compared under
stated Monte Carlo tolerances. Planted corruptions are re-validated without the stochastic parts.
"""
import argparse
import bisect
import copy
import fractions
import hashlib
import itertools
import json
import math
import os
import random
import re
import statistics
import sys
import zipfile

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.normpath(os.path.join(PKG, "..", ".."))
ZIP = os.path.join(ROOT, "cache", "semeval2016", "stance-data-all-annotations.zip")
LABELS = ("for", "against", "neutral")
STANCE = {"FAVOR": "for", "AGAINST": "against", "NONE": "neutral"}
SPLITS = (("trial", "data-all-annotations/trialdata-all-annotations.txt"),
          ("train", "data-all-annotations/trainingdata-all-annotations.txt"),
          ("test", "data-all-annotations/testdata-taskA-all-annotations.txt"))
SPLIT_COUNTS = {"trial": 100, "train": 2814, "test": 1249}
SEED = 20261201
N_BOOT = 2000
EXACT = 1e-9
MODELS = ["granite33_2b", "qwen25_05b", "qwen25_15b", "qwen3_17b"]
SERIES = {"granite33_2b": ("ibm", "granite3.3"), "qwen25_05b": ("qwen", "qwen2.5"), "qwen25_15b": ("qwen", "qwen2.5"),
          "qwen3_17b": ("qwen", "qwen3")}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_path(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def is_dev(key):
    return int(hashlib.sha256(("chainerr-dev:" + key).encode()).hexdigest()[:8], 16) % 10 == 0


def read_nrc(path):
    items, counts = [], {}
    with zipfile.ZipFile(path) as z:
        for split, member in SPLITS:
            n = 0
            for raw in z.read(member).split(b"\n")[1:]:
                raw = raw.rstrip(b"\r")
                if not raw.strip():
                    continue
                try:
                    line = raw.decode("utf-8")
                except UnicodeDecodeError:
                    line = raw.decode("cp1252", errors="replace")
                parts = line.split("\t")
                items.append((f"{split}:{parts[0]}", parts[1], STANCE.get(parts[-3], "?" + parts[-3])))
                n += 1
            counts[split] = n
    return items, counts


# Metrics -------------------------------------------------------------------------------------------

def f1_class(gold, pred, c, w=None):
    tp = fp = fn = 0
    for i, (g, p) in enumerate(zip(gold, pred)):
        k = 1 if w is None else w[i]
        if not k:
            continue
        if p == c and g == c:
            tp += k
        elif p == c:
            fp += k
        elif g == c:
            fn += k
    d = 2 * tp + fp + fn
    return 2 * tp / d if d else 0.0


def macro_f1(gold, pred, w=None):
    return sum(f1_class(gold, pred, c, w) for c in LABELS) / 3


def favg(gold, pred):
    return (f1_class(gold, pred, "for") + f1_class(gold, pred, "against")) / 2


def acc(gold, pred, idx=None):
    idx = range(len(gold)) if idx is None else idx
    idx = list(idx)
    return sum(gold[i] == pred[i] for i in idx) / len(idx) if idx else float("nan")


def forward(order, conf, n):
    """Owner link per item: link i keeps the top len(reach) // (m - i) by confidence, ties at the cutoff kept."""
    owner, reach, sizes, reaches = [None] * n, list(range(n)), [], []
    m = len(order)
    for i, mod in enumerate(order):
        reaches.append(list(reach))
        if i == m - 1 or not reach:
            keep = list(reach)
        else:
            k = len(reach) // (m - i)
            if k == 0:
                keep = []
            else:
                cutoff = sorted((conf[mod][j] for j in reach), reverse=True)[k - 1]
                keep = [j for j in reach if conf[mod][j] >= cutoff]
        for j in keep:
            owner[j] = i
        sizes.append(len(keep))
        reach = [j for j in reach if owner[j] is None]
    return owner, sizes, reaches


def rank_ensemble(order, conf, pred, reaches, n):
    best = [(-1.0, None)] * n
    for i, mod in enumerate(order):
        r = reaches[i]
        if not r:
            continue
        srt = sorted(conf[mod][j] for j in r)
        for j in r:
            score = bisect.bisect_right(srt, conf[mod][j]) / len(r)
            if score > best[j][0]:
                best[j] = (score, i)
    return [pred[order[best[j][1]]][j] for j in range(n)]


def spearman(x, y):
    def ranks(v):
        idx = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[idx[j + 1]] == v[idx[i]]:
                j += 1
            for k in range(i, j + 1):
                r[idx[k]] = (i + j) / 2 + 1
            i = j + 1
        return r
    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else float("nan")


def spearman_positional(x, y):
    def ordinal(v):
        r = [0] * len(v)
        for k, i in enumerate(sorted(range(len(v)), key=lambda i: v[i])):
            r[i] = k + 1
        return r
    rx, ry = ordinal(x), ordinal(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((p - mx) * (q - my) for p, q in zip(rx, ry))
    return num / math.sqrt(sum((p - mx) ** 2 for p in rx) * sum((q - my) ** 2 for q in ry))


def phi(e1, e2):
    n11 = sum(a and b for a, b in zip(e1, e2))
    n10 = sum(a and not b for a, b in zip(e1, e2))
    n01 = sum(b and not a for a, b in zip(e1, e2))
    n00 = len(e1) - n11 - n10 - n01
    den = math.sqrt((n11 + n10) * (n01 + n00) * (n11 + n01) * (n10 + n00))
    return (n11 * n00 - n10 * n01) / den if den else float("nan")


def quantile(sorted_x, p):
    h = (len(sorted_x) - 1) * p
    lo = math.floor(h)
    hi = min(lo + 1, len(sorted_x) - 1)
    return sorted_x[lo] + (h - lo) * (sorted_x[hi] - sorted_x[lo])


def verdict(pooled, ci):
    lo, hi = ci
    if hi - lo > 0.06:
        return "inconclusive"
    if lo >= -0.03 and hi <= 0.03:
        return "not correlated"
    if lo > 0 and pooled >= 0.05:
        return "correlated, meets target"
    if lo > 0:
        return "correlated, below target"
    if hi < 0:
        return "anti-correlated"
    return "inconclusive"


def verdict_category(v):
    v = str(v).lower()
    for cat in ("anti-correlated", "not correlated", "inconclusive"):
        if v.startswith(cat):
            return cat
    if v.startswith("correlated"):
        return "correlated, meets target" if ("meet" in v or "target" in v and "below" not in v) else "correlated, below target"
    return v


# Recomputation -------------------------------------------------------------------------------------

def recompute(models, recs, stochastic=True, eval_n=None):
    n = len(recs[models[0]])
    gold = [r["gold"] for r in recs[models[0]]]
    target = [r["target"] for r in recs[models[0]]]
    conf = {m: [r["conf"] for r in recs[m]] for m in models}
    pred = {m: [r["pred"] for r in recs[m]] for m in models}
    out = {"n_items": n, "models": sorted(models), "singles": {}, "baseline_rows": {}, "baseline_means": {}}
    single_f1 = {m: macro_f1(gold, pred[m]) for m in models}
    for m in models:
        owner, sizes, _ = forward([m, m, m], {m: conf[m]}, n)
        top = [j for j in range(n) if owner[j] == 0]
        rest = [j for j in range(n) if owner[j] != 0]
        out["singles"][m] = {"macro_f1": single_f1[m], "accuracy": acc(gold, pred[m]),
                             "free_token_not_label": sum(r["free_token"].strip().lower() not in LABELS for r in recs[m]) / n,
                             "acc_top_third": acc(gold, pred[m], top), "acc_rest": acc(gold, pred[m], rest),
                             "n_top_third": len(top)}
    rng = random.Random(SEED)
    for length in (2, 3, 4):
        if length > len(models):
            continue
        rows = []
        for order in itertools.permutations(models, length):
            owner, sizes, reaches = forward(order, conf, n)
            fwd_labels = [pred[order[owner[j]]][j] for j in range(n)]
            ens = rank_ensemble(order, conf, pred, reaches, n)
            row = {"order": list(order), "forward_f1": macro_f1(gold, fwd_labels), "ensemble_f1": macro_f1(gold, ens),
                   "avg_single_f1": statistics.fmean(single_f1[m] for m in order),
                   "best_single_f1": max(single_f1[m] for m in order), "forward_acc": acc(gold, fwd_labels),
                   "ensemble_acc": acc(gold, ens), "ensemble_favg": favg(gold, ens), "kept_sizes": sizes}
            if stochastic:
                trials = []
                for _ in range(200):
                    perm = list(range(n))
                    rng.shuffle(perm)
                    lab, pos = [None] * n, 0
                    for i, size in enumerate(sizes):
                        for j in perm[pos:pos + size]:
                            lab[j] = pred[order[i]][j]
                        pos += size
                    trials.append(macro_f1(gold, lab))
                row["random_f1"] = statistics.fmean(trials)
                row["random_f1_trial_sd"] = statistics.stdev(trials)
            rows.append(row)
        out["baseline_rows"][str(length)] = rows
        keys = ["avg_single_f1", "forward_f1", "ensemble_f1", "best_single_f1"] + (["random_f1"] if stochastic else [])
        out["baseline_means"][str(length)] = {k: statistics.fmean(r[k] for r in rows) for k in keys}

    pairs, kept_sets = [], {}
    for a, b in itertools.permutations(models, 2):
        owner, _, _ = forward([a, b], conf, n)
        kept = [j for j in range(n) if owner[j] == 0]
        fwd = [j for j in range(n) if owner[j] == 1]
        kept_sets[(a, b)] = owner
        err_b = [pred[b][j] != gold[j] for j in range(n)]
        pen = sum(err_b[j] for j in fwd) / len(fwd) - sum(err_b[j] for j in kept) / len(kept)
        acc_a, acc_b = acc(gold, pred[a]), acc(gold, pred[b])
        ks, fs = len(kept) / n, len(fwd) / n
        chain_acc = (sum(pred[a][j] == gold[j] for j in kept) + sum(pred[b][j] == gold[j] for j in fwd)) / n
        exact_pen = fractions.Fraction(sum(err_b[j] for j in fwd), len(fwd)) - fractions.Fraction(sum(err_b[j] for j in kept), len(kept))
        correct = sum(pred[a][j] == gold[j] for j in kept) + sum(pred[b][j] == gold[j] for j in fwd)
        exact_gain = fractions.Fraction(correct - max(sum(x == g for x, g in zip(pred[a], gold)), sum(x == g for x, g in zip(pred[b], gold))), n)
        pairs.append({"a": a, "b": b, "n_keep": len(kept), "n_fwd": len(fwd), "penalty": pen,
                      "penalty_exact": exact_pen, "gain_exact": exact_gain,
                      "selection": ks * (acc(gold, pred[a], kept) - acc_a), "transfer": fs * (acc(gold, pred[b], fwd) - acc_b),
                      "chain_acc": chain_acc, "acc_a": acc_a, "acc_b": acc_b,
                      "gain_over_better": chain_acc - max(acc_a, acc_b),
                      "phi_errors": phi([pred[a][j] != gold[j] for j in range(n)], err_b)})
    pooled = statistics.fmean(p["penalty"] for p in pairs)
    out["penalty"] = {"pooled_penalty": pooled, "n_items": n, "n_pairs": len(pairs), "pairs": pairs}

    def restricted(strata):
        res = {}
        for s in sorted(set(strata)):
            idx = [j for j in range(n) if strata[j] == s]
            pens = []
            for p in pairs:
                owner = kept_sets[(p["a"], p["b"])]
                f = [j for j in idx if owner[j] == 1]
                k = [j for j in idx if owner[j] == 0]
                if f and k:
                    pens.append(sum(pred[p["b"]][j] != gold[j] for j in f) / len(f) - sum(pred[p["b"]][j] != gold[j] for j in k) / len(k))
            res[s] = {"n_items": len(idx), "pooled_penalty": statistics.fmean(pens) if pens else float("nan"), "n_pairs_defined": len(pens)}
        return res
    out["per_target_penalty"] = restricted(target)
    out["per_gold_class_penalty"] = restricted(gold)
    groups = {"same_series": [], "same_vendor_other_series": [], "different_vendor": []}
    for p in pairs:
        (va, sa), (vb, sb) = SERIES[p["a"]], SERIES[p["b"]]
        g = "same_series" if sa == sb else ("same_vendor_other_series" if va == vb else "different_vendor")
        groups[g].append(p["penalty"])
    out["pair_groups"] = {g: {"n_pairs": len(v), "median_penalty": statistics.median(v)} for g, v in groups.items() if v}
    out["spearman_penalty_vs_gain"] = spearman([p["penalty_exact"] for p in pairs], [p["gain_exact"] for p in pairs])
    out["exact_ties"] = {"penalty": len(pairs) - len({p["penalty_exact"] for p in pairs}),
                         "gain_over_better": len(pairs) - len({p["gain_exact"] for p in pairs})}
    out["mean_selection"] = statistics.fmean(p["selection"] for p in pairs)
    out["mean_transfer"] = statistics.fmean(p["transfer"] for p in pairs)
    if "4" in out["baseline_rows"]:
        rows4 = out["baseline_rows"]["4"]
        out["share_len4_ensemble_beats_best_single"] = sum(r["ensemble_f1"] > r["best_single_f1"] for r in rows4) / len(rows4)

    if stochastic:
        strata_idx = {}
        for j, t in enumerate(target):
            strata_idx.setdefault(t, []).append(j)
        codes = []
        for p in pairs:
            owner = kept_sets[(p["a"], p["b"])]
            codes.append([(owner[j], pred[p["b"]][j] != gold[j]) for j in range(n)])
        brng = random.Random(SEED)
        boots = []
        for _ in range(N_BOOT):
            draw = [j for idx in strata_idx.values() for j in brng.choices(idx, k=len(idx))]
            vals = []
            for c in codes:
                fe = fn_ = ke = kn = 0
                for j in draw:
                    o, e = c[j]
                    if o == 1:
                        fn_ += 1
                        fe += e
                    else:
                        kn += 1
                        ke += e
                vals.append(fe / fn_ - ke / kn)
            boots.append(statistics.fmean(vals))
        boots.sort()
        out["penalty"]["ci95"] = [quantile(boots, 0.025), quantile(boots, 0.975)]
        out["penalty"]["boot_sd"] = statistics.pstdev(boots)
        out["verdict"] = verdict(pooled, out["penalty"]["ci95"])
        if "4" in out["baseline_rows"]:
            orng = random.Random(SEED)
            chains = []
            for order in itertools.permutations(models, 4):
                owner, _, reaches = forward(order, conf, n)
                chains.append(([pred[order[owner[j]]][j] for j in range(n)], rank_ensemble(order, conf, pred, reaches, n), order))
            emf, fma = [], []
            for _ in range(200):
                w = [0] * n
                for idx in strata_idx.values():
                    for j in orng.choices(idx, k=len(idx)):
                        w[j] += 1
                sf = {m: macro_f1(gold, pred[m], w) for m in models}
                e_minus_f, f_minus_a = [], []
                for fl, el, order in chains:
                    ff = macro_f1(gold, fl, w)
                    e_minus_f.append(macro_f1(gold, el, w) - ff)
                    f_minus_a.append(ff - statistics.fmean(sf[m] for m in order))
                emf.append(statistics.fmean(e_minus_f))
                fma.append(statistics.fmean(f_minus_a))
            out["ordering_bootstrap_sd"] = {"ensemble_minus_forward": statistics.pstdev(emf),
                                            "forward_minus_avg_single": statistics.pstdev(fma)}
    if eval_n:
        out["eval_n"] = eval_n
    return out


# Paired tests (PROTOCOL.md Secondary measures item 2) -----------------------------------------------

FIXED_CHAIN = ["qwen3_17b", "granite33_2b", "qwen25_15b", "qwen25_05b"]
PAIRED_TESTS = ("ensemble_vs_best_single", "ensemble_vs_forward", "forward_vs_random")
FLOOR = 30


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p: twice the binomial(b + c, 1/2) tail at min(b, c), capped at 1."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(b, c) + 1))
    return float(min(fractions.Fraction(1), fractions.Fraction(2 * tail, 2 ** n)))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def rel_close(got, want, rel=1e-9):
    try:
        return got is not None and want is not None and abs(float(got) - float(want)) <= rel * max(abs(float(want)), 1e-300)
    except (TypeError, ValueError):
        return False


def check_chain_tests(c, ct, models, recs, stochastic):
    """Recompute the paired tests on the fixed length-4 chain. The forward-versus-random test uses the producer's
    single random draw, so only its internal consistency and its fit to this validator's own draws are checked."""
    n = len(recs[models[0]])
    gold = [r["gold"] for r in recs[models[0]]]
    conf = {m: [r["conf"] for r in recs[m]] for m in models}
    pred = {m: [r["pred"] for r in recs[m]] for m in models}
    chain = FIXED_CHAIN
    c.add("chain_tests: order is the chain fixed in PROTOCOL.md Secondary measures item 2", ct.get("order") == chain,
          json.dumps(ct.get("order")))
    owner, sizes, reaches = forward(chain, conf, n)
    fwd = [pred[chain[owner[j]]][j] for j in range(n)]
    ens = rank_ensemble(chain, conf, pred, reaches, n)
    f1 = {m: macro_f1(gold, pred[m]) for m in chain}
    best = max(chain, key=lambda m: f1[m])
    best_acc = max(chain, key=lambda m: acc(gold, pred[m]))
    c.add("chain_tests: best single link is the chain's link with the highest macro F1", ct.get("best_single") == best,
          f"validator {best} (highest accuracy: {best_acc}), reported {ct.get('best_single')}")
    right = lambda labels: [labels[j] == gold[j] for j in range(n)]
    ok_e, ok_f, ok_b = right(ens), right(fwd), right(pred[best])
    tests = ct.get("tests", {})
    c.add("chain_tests: the three protocol tests are reported", sorted(tests) == sorted(PAIRED_TESTS), ", ".join(sorted(tests)))
    out = {"best_single": best, "tests": {}}
    for name, (x, y) in (("ensemble_vs_best_single", (ok_e, ok_b)), ("ensemble_vs_forward", (ok_e, ok_f))):
        t = tests.get(name, {})
        b = sum(p and not q for p, q in zip(x, y))
        d = sum(q and not p for p, q in zip(x, y))
        out["tests"][name] = {"x_only_correct": b, "y_only_correct": d, "p": mcnemar_exact(b, d)}
        c.add(f"count: chain_tests.{name} discordant counts",
              (t.get("x_only_correct"), t.get("y_only_correct"), t.get("discordant")) == (b, d, b + d),
              f"validator {b} and {d}, reported {t.get('x_only_correct')} and {t.get('y_only_correct')}")
    reported_p = []
    for name in PAIRED_TESTS:
        t = tests.get(name, {})
        b, d = t.get("x_only_correct"), t.get("y_only_correct")
        counts_ok = isinstance(b, int) and isinstance(d, int)
        p = mcnemar_exact(b, d) if counts_ok else None
        reported_p.append(t.get("p"))
        c.add(f"chain_tests.{name}: exact McNemar p from the reported counts", counts_ok and rel_close(p, t.get("p")),
              f"validator {p!r}, reported {t.get('p')!r}, relative tolerance 1e-9")
        c.add(f"chain_tests.{name}: discordant-pair floor of {FLOOR}",
              counts_ok and t.get("discordant") == b + d and t.get("floor_met") == (b + d >= FLOOR),
              f"{t.get('discordant')} discordant, floor_met {t.get('floor_met')}")
    if all(isinstance(x, (int, float)) for x in reported_p):
        for name, got in zip(PAIRED_TESTS, holm(reported_p)):
            out["tests"].setdefault(name, {})["p_holm_from_reported_p"] = got
            c.add(f"chain_tests.{name}: Holm-adjusted p over the three tests", rel_close(got, tests[name].get("p_holm")),
                  f"validator {got!r}, reported {tests[name].get('p_holm')!r}")
    else:
        c.add("chain_tests: Holm-adjusted p over the three tests", False, "a reported p is missing")
    t = tests.get("forward_vs_random", {})
    b, d = t.get("x_only_correct"), t.get("y_only_correct")
    if isinstance(b, int) and isinstance(d, int):
        nf = sum(ok_f)
        c.add("count: chain_tests.forward_vs_random counts fit the forward chain (x at most its correct items, y at most its errors)",
              b <= nf and d <= n - nf, f"forward chain correct on {nf} of {n}; reported {b} and {d}")
        if stochastic:
            rng = random.Random(SEED + 4)
            disc, rcorrect = [], []
            for _ in range(200):
                perm = list(range(n))
                rng.shuffle(perm)
                lab, pos = [None] * n, 0
                for i, size in enumerate(sizes):
                    for j in perm[pos:pos + size]:
                        lab[j] = pred[chain[i]][j]
                    pos += size
                ok_r = right(lab)
                disc.append(sum(p != q for p, q in zip(ok_f, ok_r)))
                rcorrect.append(sum(ok_r))
            out["forward_vs_random_validator_draws"] = {"draws": 200, "discordant_mean": statistics.fmean(disc),
                                                        "discordant_sd": statistics.pstdev(disc),
                                                        "random_correct_mean": statistics.fmean(rcorrect),
                                                        "random_correct_sd": statistics.pstdev(rcorrect)}
            for label, value, draws in (("discordant count", b + d, disc), ("random-forwarding correct count", nf - b + d, rcorrect)):
                mu, sd = statistics.fmean(draws), statistics.pstdev(draws) or 1.0
                z = abs(value - mu) / sd
                c.add(f"chain_tests.forward_vs_random: {label} within 5 SD of the validator's 200 random draws", z <= 5,
                      f"reported {value}, validator mean {mu:.1f}, SD {sd:.1f}, z {z:.2f}", kind="tolerance")
    else:
        c.add("count: chain_tests.forward_vs_random counts present", False, "x_only_correct or y_only_correct missing")
    return out


# Checks --------------------------------------------------------------------------------------------

class Checks:
    def __init__(self):
        self.rows = []

    def add(self, name, ok, detail="", kind="exact", gating=True):
        self.rows.append({"name": name, "ok": bool(ok), "kind": kind, "gating": gating, "detail": detail})

    def close(self, name, got, want, tol=EXACT, kind="exact", gating=True):
        try:
            ok = got is not None and want is not None and abs(float(got) - float(want)) <= tol
        except (TypeError, ValueError):
            ok = False
        self.add(name, ok, f"validator {got!r}, reported {want!r}, tolerance {tol:g}", kind, gating)

    def failed(self):
        return [r["name"] for r in self.rows if r["gating"] and not r["ok"]]


def parse_files(raw):
    recs, problems = {}, []
    for m, text in raw.items():
        rows = []
        for i, line in enumerate(text.splitlines()):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                problems.append(f"{m} line {i + 1} is not JSON")
        recs[m] = rows
    return recs, problems


def run_checks(models, raw, analysis, progress, nrc, slice_name, stochastic=True):
    c = Checks()
    recs, problems = parse_files(raw)
    c.add("label files parse as JSON lines", not problems, "; ".join(problems[:3]) or f"{len(models)} files")
    for m in models:
        want = progress.get(m)
        c.add(f"hash: labels-{m}.jsonl matches progress output_sha256", want == sha256_bytes(raw[m].encode()),
              f"progress {str(want)[:16]}...", kind="hash")

    items, counts = nrc
    c.add("split counts in the NRC zip are 100, 2814, 1249", counts == SPLIT_COUNTS, json.dumps(counts))
    c.add("NRC stance values map to for, against, neutral", all(g in LABELS for _, _, g in items), f"{len(items)} items")
    zkeys = [k for k, _, _ in items]
    c.add("NRC keys are unique", len(set(zkeys)) == len(zkeys), f"{len(zkeys)} keys")
    dev = [k for k in zkeys if is_dev(k)]
    ev = [k for k in zkeys if not is_dev(k)]
    c.add("cohort rule gives 416 development and 3747 evaluation items", (len(dev), len(ev)) == (416, 3747),
          f"{len(dev)} development, {len(ev)} evaluation of {len(zkeys)}")
    expected = dev if slice_name == "dev" else ev
    zmap = {k: (t, g) for k, t, g in items}

    base = recs[models[0]]
    keys0 = [r.get("key") for r in base]
    for m in models:
        keys = [r.get("key") for r in recs[m]]
        c.add(f"membership: {m} keys equal the {slice_name} cohort", sorted(keys) == sorted(expected) and len(set(keys)) == len(keys),
              f"{len(keys)} rows, {len(set(keys) - set(expected))} outside the cohort, {len(set(expected) - set(keys))} missing")
        c.add(f"order: {m} item order equals the NRC file order", keys == expected, "trial, train, test file order")
        c.add(f"order: {m} item order equals {models[0]}", keys == keys0)
        gold_ok = all(zmap.get(r.get("key"), (None, None)) == (r.get("target"), r.get("gold")) for r in recs[m])
        c.add(f"gold and target: {m} rows match the NRC zip", gold_ok)
        bad_pred = sum(1 for r in recs[m] if r.get("pred") != LABELS[max(range(3), key=lambda i: (r["label_logprobs"][i], -i))])
        c.add(f"identity: {m} pred is the argmax of label_logprobs", bad_pred == 0, f"{bad_pred} rows differ")
        diffs = []
        for r in recs[m]:
            lp = sorted(r["label_logprobs"], reverse=True)
            diffs.append(abs(r["conf"] - (lp[0] - lp[1])))
        c.add(f"identity: {m} conf is top-1 minus top-2 label log probability", max(diffs) <= 1e-4,
              f"max abs difference {max(diffs):.3g}, tolerance 1e-4")
    if problems or any(len(recs[m]) != len(base) for m in models) or any(
            [r.get("key") for r in recs[m]] != keys0 for m in models):
        c.add("recomputation possible (aligned files)", False, "files not aligned; recomputation skipped")
        return c, None

    rec = recompute(models, recs, stochastic=stochastic, eval_n=len(ev))
    a = analysis
    c.add("count: n_items", rec["n_items"] == a.get("n_items") == a.get("penalty", {}).get("n_items"), f"{rec['n_items']}")
    c.add("models list", rec["models"] == a.get("models"), json.dumps(a.get("models")))
    for m in models:
        s, t = rec["singles"][m], a.get("singles", {}).get(m, {})
        for k in ("macro_f1", "accuracy", "free_token_not_label", "acc_top_third", "acc_rest"):
            c.close(f"singles.{m}.{k}", s[k], t.get(k))
        c.add(f"count: singles.{m}.n_top_third", s["n_top_third"] == t.get("n_top_third"), f"{s['n_top_third']} vs {t.get('n_top_third')}")
    for length, rows in rec["baseline_rows"].items():
        rep_rows = a.get("baseline_rows", {}).get(length, [])
        rep = {tuple(r["order"]): r for r in rep_rows}
        c.add(f"chains of length {length}: every ordered chain once", sorted(rep) == sorted(tuple(r["order"]) for r in rows) and len(rep) == len(rep_rows),
              f"{len(rows)} expected, {len(rep_rows)} reported")
        worst, sizes_bad, rnd_worst_z = 0.0, 0, 0.0
        for r in rows:
            t = rep.get(tuple(r["order"]), {})
            for k in ("forward_f1", "ensemble_f1", "avg_single_f1", "best_single_f1", "forward_acc", "ensemble_acc", "ensemble_favg"):
                worst = max(worst, abs(r[k] - t.get(k, float("inf"))))
            sizes_bad += r["kept_sizes"] != t.get("kept_sizes")
            if stochastic:
                se = math.sqrt(r["random_f1_trial_sd"] ** 2 / 20 + r["random_f1_trial_sd"] ** 2 / 200) or 1e-12
                rnd_worst_z = max(rnd_worst_z, abs(r["random_f1"] - t.get("random_f1", float("inf"))) / se)
        c.add(f"chains of length {length}: forward, ensemble, single, accuracy and Favg values", worst <= EXACT,
              f"max abs difference {worst:.3g} over {len(rows)} chains")
        c.add(f"count: chains of length {length}: kept sizes per link", sizes_bad == 0, f"{sizes_bad} chains differ")
        means = a.get("baseline_means", {}).get(length, {})
        for k in ("avg_single_f1", "forward_f1", "ensemble_f1", "best_single_f1"):
            c.close(f"baseline_means.{length}.{k}", rec["baseline_means"][length][k], means.get(k))
        if stochastic:
            c.add(f"chains of length {length}: random forwarding F1 within 5 Monte Carlo standard errors", rnd_worst_z <= 5,
                  f"worst z {rnd_worst_z:.2f}; validator 200 trials against the reported 20", kind="tolerance")
            c.close(f"baseline_means.{length}.random_f1 within 0.01", rec["baseline_means"][length]["random_f1"],
                    means.get("random_f1"), tol=0.01, kind="tolerance")
    pen, rpen = rec["penalty"], a.get("penalty", {})
    c.close("primary endpoint: pooled penalty", pen["pooled_penalty"], rpen.get("pooled_penalty"))
    c.add("count: n_pairs is 12 ordered pairs", pen["n_pairs"] == rpen.get("n_pairs") == len(rpen.get("pairs", [])) == 12,
          f"{rpen.get('n_pairs')}")
    rp = {(p["a"], p["b"]): p for p in rpen.get("pairs", [])}
    worst, counts_bad = 0.0, 0
    for p in pen["pairs"]:
        t = rp.get((p["a"], p["b"]), {})
        counts_bad += (p["n_keep"], p["n_fwd"]) != (t.get("n_keep"), t.get("n_fwd"))
        for k in ("penalty", "selection", "transfer", "chain_acc", "acc_a", "acc_b", "gain_over_better", "phi_errors"):
            worst = max(worst, abs(p[k] - t.get(k, float("inf"))))
    c.add("pairs: penalty, selection, transfer, accuracies, gain and phi", worst <= EXACT, f"max abs difference {worst:.3g} over 12 pairs")
    c.add("count: pairs: kept and forwarded sizes", counts_bad == 0, f"{counts_bad} pairs differ")
    n = rec["n_items"]
    worst_t = worst_g = 0.0
    for t in rpen.get("pairs", []):
        ks, fs = t["n_keep"] / n, t["n_fwd"] / n
        worst_t = max(worst_t, abs(t["transfer"] + ks * fs * t["penalty"]))
        worst_g = max(worst_g, abs(t["chain_acc"] - (ks * t["acc_a"] + fs * t["acc_b"]) - (t["selection"] + t["transfer"])))
        worst_g = max(worst_g, abs(t["n_keep"] + t["n_fwd"] - n))
    c.add("identity (reported): transfer = minus kept share x forwarded share x penalty", worst_t <= EXACT, f"max {worst_t:.3g}")
    c.add("identity (reported): chain gain over random forwarding = selection + transfer, kept + forwarded = n",
          worst_g <= EXACT, f"max {worst_g:.3g}")
    c.close("mean_selection", rec["mean_selection"], a.get("mean_selection"))
    c.close("mean_transfer", rec["mean_transfer"], a.get("mean_transfer"))
    rpairs = rpen.get("pairs", [])
    c.close("spearman_penalty_vs_gain equals the rank correlation of the reported pair values, ties not merged",
            spearman_positional([p["penalty"] for p in rpairs], [p["gain_over_better"] for p in rpairs]) if rpairs else None,
            a.get("spearman_penalty_vs_gain"))
    ties = rec["exact_ties"]
    c.close(f"finding: spearman_penalty_vs_gain with exact ties merged (average ranks; {ties['penalty']} tied penalties, "
            f"{ties['gain_over_better']} tied gains in exact arithmetic)", rec["spearman_penalty_vs_gain"],
            a.get("spearman_penalty_vs_gain"), kind="definition", gating=False)
    if "share_len4_ensemble_beats_best_single" in rec:
        c.close("share_len4_ensemble_beats_best_single", rec["share_len4_ensemble_beats_best_single"],
                a.get("share_len4_ensemble_beats_best_single"))
    for g, v in rec["pair_groups"].items():
        t = a.get("pair_groups", {}).get(g, {})
        c.add(f"count: pair_groups.{g}.n_pairs", v["n_pairs"] == t.get("n_pairs"), f"{v['n_pairs']}")
        c.close(f"pair_groups.{g}.median_penalty", v["median_penalty"], t.get("median_penalty"))
    for field in ("per_target_penalty", "per_gold_class_penalty"):
        rep = a.get(field, {})
        c.add(f"{field}: same strata", sorted(rec[field]) == sorted(rep), ", ".join(sorted(rep)))
        worst, nbad = 0.0, 0
        for s, v in rec[field].items():
            t = rep.get(s, {})
            nbad += v["n_items"] != t.get("n_items")
            worst = max(worst, abs(v["pooled_penalty"] - t.get("pooled_penalty", float("inf"))))
        c.add(f"{field}: pooled penalty per stratum", worst <= EXACT, f"max abs difference {worst:.3g}")
        c.add(f"count: {field}: items per stratum", nbad == 0, f"{nbad} strata differ")
    ci = rpen.get("ci95")
    c.add("verdict follows the outcome rules from the reported penalty and interval",
          bool(ci) and verdict_category(a.get("verdict")) == verdict(rpen.get("pooled_penalty", 0), ci), f"reported {a.get('verdict')!r}")
    proj = a.get("projected_at_eval_n")
    if proj:
        c.add("count: projected_at_eval_n.eval_n is the evaluation cohort size", proj.get("eval_n") == rec["eval_n"], f"{proj.get('eval_n')}")
        c.close("identity: projected penalty half-width = 1.96 x boot_sd x sqrt(n / eval_n)", proj.get("penalty_ci95_halfwidth"),
                1.96 * rpen.get("boot_sd", float("nan")) * math.sqrt(n / rec["eval_n"]))
        ob = a.get("ordering_bootstrap", {})
        for k in ("ensemble_minus_forward", "forward_minus_avg_single"):
            c.close(f"identity: projected {k} half-width", proj.get(f"{k}_ci95_halfwidth"),
                    1.96 * ob.get(k, {}).get("sd", float("nan")) * math.sqrt(n / rec["eval_n"]))
    if stochastic:
        lo, hi = pen["ci95"]
        c.close("bootstrap: interval lower bound within 0.005", lo, ci[0] if ci else None, tol=0.005, kind="tolerance")
        c.close("bootstrap: interval upper bound within 0.005", hi, ci[1] if ci else None, tol=0.005, kind="tolerance")
        rsd = rpen.get("boot_sd") or float("nan")
        c.add("bootstrap: standard deviation within 10 percent", abs(pen["boot_sd"] - rsd) <= 0.1 * rsd,
              f"validator {pen['boot_sd']:.5f}, reported {rsd:.5f}", kind="tolerance")
        c.add("verdict from the validator's own interval equals the reported verdict",
              verdict_category(a.get("verdict")) == rec["verdict"], f"validator {rec['verdict']!r}", kind="tolerance")
        if "ordering_bootstrap_sd" in rec and a.get("ordering_bootstrap"):
            for k, v in rec["ordering_bootstrap_sd"].items():
                t = a["ordering_bootstrap"].get(k, {}).get("sd")
                c.add(f"ordering bootstrap: {k} sd within 25 percent (informational)", t and abs(v - t) <= 0.25 * t,
                      f"validator {v:.5f}, reported {t}", kind="tolerance", gating=False)
    if a.get("chain_tests") is not None:
        rec["chain_tests"] = check_chain_tests(c, a["chain_tests"], models, recs, stochastic)
    return c, rec


# Corruptions ---------------------------------------------------------------------------------------

def dumps_rows(rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


def swap_pair_penalties(a):
    p = a["penalty"]["pairs"]
    p[0]["penalty"], p[1]["penalty"] = p[1]["penalty"], p[0]["penalty"]


def corruptions(models, raw, analysis, nrc, slice_name="dev"):
    recs, _ = parse_files(raw)
    m0, m1 = models[0], models[-1]
    out = []

    def raw_with(m, rows):
        r = dict(raw)
        r[m] = dumps_rows(rows)
        return r, analysis

    rows = copy.deepcopy(recs[m1])
    rows[0], rows[1] = rows[1], rows[0]
    out.append(("reorder: swap two items in one label file", *raw_with(m1, rows)))
    r = dict(raw)
    perm = list(range(len(recs[m0])))
    random.Random(1).shuffle(perm)
    for m in models:
        r[m] = dumps_rows([recs[m][i] for i in perm])
    out.append(("reorder: shuffle item order in every label file the same way", r, analysis))
    rows = copy.deepcopy(recs[m1])
    rows[5]["conf"] += 0.5
    out.append(("score change: perturb one confidence by 0.5", *raw_with(m1, rows)))
    rows = copy.deepcopy(recs[m0])
    owner, _, _ = forward([m0, m1], {m0: [x["conf"] for x in rows]}, len(rows))
    j = next(i for i in range(len(rows)) if owner[i] == 1)
    top = max(range(3), key=lambda i: rows[j]["label_logprobs"][i])
    lp = list(rows[j]["label_logprobs"])
    second = sorted(lp, reverse=True)[1]
    lp[top] = second + 1000.0
    rows[j]["label_logprobs"], rows[j]["conf"] = lp, 1000.0
    out.append(("score change: raise one forwarded item's confidence above the cutoff, consistent with its log probabilities",
                *raw_with(m0, rows)))
    rows = copy.deepcopy(recs[m1])
    rows[7]["pred"] = next(x for x in LABELS if x != rows[7]["pred"])
    out.append(("label flip: change one predicted label", *raw_with(m1, rows)))
    rows = copy.deepcopy(recs[m1])
    lp = list(rows[9]["label_logprobs"])
    i_top = max(range(3), key=lambda i: lp[i])
    i_new = next(i for i in range(3) if i != i_top)
    lp[i_top], lp[i_new] = lp[i_new], lp[i_top]
    rows[9]["label_logprobs"], rows[9]["pred"] = lp, LABELS[i_new]
    out.append(("label flip: change one predicted label together with its log probabilities", *raw_with(m1, rows)))
    r = dict(raw)
    for m in models:
        rows = copy.deepcopy(recs[m])
        rows[11]["gold"] = next(x for x in LABELS if x != rows[11]["gold"])
        r[m] = dumps_rows(rows)
    out.append(("label flip: change one gold label in every label file", r, analysis))
    rows = copy.deepcopy(recs[m1])
    rows[13]["key"] = rows[13]["key"].split(":")[0] + ":999999"
    out.append(("membership change: replace one item key with a key outside the cohort", *raw_with(m1, rows)))
    r = dict(raw)
    for m in models:
        r[m] = dumps_rows(recs[m][:-1])
    out.append(("membership change: drop the last item from every label file", r, analysis))
    # A real item from the other side of the cohort rule, with its own target and gold label.
    other_is_dev = slice_name == "eval"
    k_other, t_other, g_other = next(x for x in nrc[0] if is_dev(x[0]) == other_is_dev)
    r = dict(raw)
    for m in models:
        rows = copy.deepcopy(recs[m])
        rows[15].update({"key": k_other, "target": t_other, "gold": g_other})
        r[m] = dumps_rows(rows)
    mine, other = ("evaluation", "development") if other_is_dev else ("development", "evaluation")
    out.append((f"membership change: swap one {mine} item for a real {other} item (key, target, gold) in every file",
                r, analysis))
    for name, mutate in (
            ("score change: pooled penalty in the analysis +0.001", lambda x: x["penalty"].__setitem__("pooled_penalty", x["penalty"]["pooled_penalty"] + 0.001)),
            ("reorder: swap the penalties of two pairs in the analysis", swap_pair_penalties),
            ("membership change: kept size of one pair +1 in the analysis", lambda x: x["penalty"]["pairs"][2].__setitem__("n_keep", x["penalty"]["pairs"][2]["n_keep"] + 1)),
            ("score change: one length-4 ensemble F1 in the analysis +0.01", lambda x: x["baseline_rows"]["4"][0].__setitem__("ensemble_f1", x["baseline_rows"]["4"][0]["ensemble_f1"] + 0.01)),
            ("label flip: verdict replaced with 'not correlated'", lambda x: x.__setitem__("verdict", "not correlated"))):
        a2 = copy.deepcopy(analysis)
        mutate(a2)
        out.append((name, raw, a2))
    if analysis.get("chain_tests"):
        def bump(x):
            x["chain_tests"]["tests"]["ensemble_vs_forward"]["x_only_correct"] += 1

        def double_p(x):
            x["chain_tests"]["tests"]["ensemble_vs_best_single"]["p"] *= 2

        def swap_holm(x):
            t = x["chain_tests"]["tests"]
            t["ensemble_vs_forward"]["p_holm"], t["forward_vs_random"]["p_holm"] = t["forward_vs_random"]["p_holm"], t["ensemble_vs_forward"]["p_holm"]

        def other_best(x):
            x["chain_tests"]["best_single"] = next(m for m in FIXED_CHAIN if m != x["chain_tests"]["best_single"])
        for name, mutate in (("score change: one discordant count of a paired test in the analysis +1", bump),
                             ("score change: one McNemar p in the analysis doubled", double_p),
                             ("reorder: swap the Holm-adjusted p of two paired tests in the analysis", swap_holm),
                             ("label flip: best single link of the fixed chain replaced", other_best)):
            a2 = copy.deepcopy(analysis)
            mutate(a2)
            out.append((name, raw, a2))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", required=True)
    ap.add_argument("--analysis", required=True)
    ap.add_argument("--progress", required=True)
    ap.add_argument("--slice", choices=["dev", "eval"], required=True)
    ap.add_argument("--models", default=",".join(MODELS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--scope", default="")
    a = ap.parse_args(argv)
    models = a.models.split(",")
    rel = lambda p: os.path.relpath(os.path.abspath(p), PKG)
    raw = {}
    for m in models:
        with open(os.path.join(a.labels, f"labels-{m}.jsonl"), encoding="utf-8") as f:
            raw[m] = f.read()
    with open(a.analysis) as f:
        analysis = json.load(f)
    progress = {}
    with open(a.progress) as f:
        for line in f:
            row = json.loads(line)
            if "model" in row and "output_sha256" in row:
                progress[row["model"]] = row["output_sha256"]
    nrc = read_nrc(ZIP)

    checks, rec = run_checks(models, raw, analysis, progress, nrc, a.slice, stochastic=True)
    protocol_text = open(os.path.join(PKG, "PROTOCOL.md")).read()
    zip_sha = sha256_path(ZIP)
    checks.add("hash: NRC zip sha256 equals the value in PROTOCOL.md Data", zip_sha in re.findall(r"sha256 ([0-9a-f]{64})", protocol_text),
               zip_sha[:16] + "...", kind="hash")
    with open(os.path.join(PKG, "results", "freeze.json")) as f:
        seal = json.load(f)
    bad = [p for p, d in seal["files"].items() if sha256_path(os.path.join(PKG, p)) != d]
    checks.add("hash: the 19 sealed files match results/freeze.json", not bad and len(seal["files"]) == 19,
               f"{len(seal['files'])} files, {len(bad)} changed", kind="hash")

    tests = []
    for name, raw2, an2 in corruptions(models, raw, analysis, nrc, a.slice):
        c2, _ = run_checks(models, raw2, an2, progress, nrc, a.slice, stochastic=False)
        failed = c2.failed()
        non_hash = [f for f in failed if not f.startswith("hash:")]
        tests.append({"name": name, "rejected": bool(failed), "rejected_without_hash_checks": bool(non_hash),
                      "caught_by": non_hash[:4] + [f for f in failed if f.startswith("hash:")][:1]})
    passed = not checks.failed() and all(t["rejected"] and t["rejected_without_hash_checks"] for t in tests)
    inputs = {rel(os.path.join(a.labels, f"labels-{m}.jsonl")): sha256_bytes(raw[m].encode()) for m in models}
    for p in (a.analysis, a.progress, os.path.join(PKG, "PROTOCOL.md"), os.path.join(PKG, "results", "freeze.json")):
        inputs[rel(p)] = sha256_path(p)
    inputs["cache/semeval2016/stance-data-all-annotations.zip (shared cache)"] = zip_sha
    result = {
        "validator": rel(__file__), "label": "separately implemented local validation", "scope": a.scope,
        "inputs": inputs, "passed": passed,
        "n_checks": len(checks.rows), "n_gating_failed": len(checks.failed()),
        "checks": checks.rows, "corruption_tests": tests,
        "recomputed": {
            "primary_endpoint": rec["penalty"]["pooled_penalty"] if rec else None,
            "primary_endpoint_ci95_validator_bootstrap": rec["penalty"].get("ci95") if rec else None,
            "boot_sd_validator": rec["penalty"].get("boot_sd") if rec else None,
            "verdict_validator": rec.get("verdict") if rec else None,
            "n_items": rec["n_items"] if rec else None,
            "baseline_means": rec["baseline_means"] if rec else None,
            "mean_selection": rec["mean_selection"] if rec else None,
            "mean_transfer": rec["mean_transfer"] if rec else None,
            "chain_tests": rec.get("chain_tests") if rec else None},
        "independence": "Standard library only; imports nothing from src/chainerr or scripts/. Written from PROTOCOL.md, "
                        "the paper's macro F1 and the raw label files. The validator author read scripts/run_labels.py and "
                        "scripts/run_analysis.py (runner command lines and output field names, needed for the clean rerun) "
                        "but not the metric code in src/chainerr.",
    }
    with open(a.out, "x") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    print(json.dumps({"passed": passed, "checks": len(checks.rows), "gating_failed": checks.failed(),
                      "corruptions_rejected": f"{sum(t['rejected_without_hash_checks'] for t in tests)} of {len(tests)}",
                      "pooled_penalty": result["recomputed"]["primary_endpoint"]}, indent=1))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

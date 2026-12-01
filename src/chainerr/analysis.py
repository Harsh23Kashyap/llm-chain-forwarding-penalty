"""Chain baselines (paper ordering) and the forwarding-penalty endpoint, from saved link outputs."""
import itertools

import numpy as np

from .chain import forward_labels, random_plan, rank_ensemble_labels, retention_plan
from .metrics import accuracy, favg, macro_f1

RANDOM_TRIALS = 20
BOOTSTRAP = 2000
SEED = 20261201


def stack(outputs, order):
    conf = np.array([outputs[k]["conf"] for k in order], dtype=float)
    pred = np.array([outputs[k]["pred"] for k in order], dtype=object)
    return conf, pred


def chain_scores(outputs, gold, order, rng):
    conf, pred = stack(outputs, order)
    kept_by = retention_plan(conf)
    fwd = forward_labels(pred, kept_by)
    ens, _ = rank_ensemble_labels(conf, pred, kept_by)
    rnd = [macro_f1(gold, forward_labels(pred, random_plan(len(order), len(gold), rng))) for _ in range(RANDOM_TRIALS)]
    singles = [macro_f1(gold, pred[i]) for i in range(len(order))]
    return {"order": list(order), "forward_f1": macro_f1(gold, fwd), "ensemble_f1": macro_f1(gold, ens),
            "random_f1": float(np.mean(rnd)), "avg_single_f1": float(np.mean(singles)), "best_single_f1": float(max(singles)),
            "forward_acc": accuracy(gold, fwd), "ensemble_acc": accuracy(gold, ens), "ensemble_favg": favg(gold, ens),
            "kept_sizes": [int(np.sum(kept_by == i)) for i in range(len(order))]}


def baseline_table(outputs, gold, lengths=(2, 3, 4)):
    rng = np.random.default_rng(SEED)
    keys = sorted(outputs)
    table = {}
    for m in lengths:
        rows = [chain_scores(outputs, gold, order, rng) for order in itertools.permutations(keys, m)]
        table[str(m)] = {"n_chains": len(rows), "rows": rows,
                         "mean": {f: float(np.mean([r[f] for r in rows])) for f in ("avg_single_f1", "forward_f1", "ensemble_f1", "random_f1", "best_single_f1")}}
    return table


def top_third_accuracy(gold, output):
    """Accuracy on the items a model would keep as the first of three links, against the rest (Figure 2 direction)."""
    gold = np.asarray(gold)
    conf = np.array([output["conf"], np.zeros(len(gold)), np.zeros(len(gold))])
    keep = retention_plan(conf) == 0
    correct = np.asarray(output["pred"]) == gold
    return {"acc_top_third": float(correct[keep].mean()), "acc_rest": float(correct[~keep].mean()), "n_top_third": int(keep.sum())}


def pair_terms(outputs, gold, a, b):
    """Two-link chain A then B. A keeps the top half by confidence (ties kept); B labels the rest."""
    gold = np.asarray(gold)
    conf, pred = stack(outputs, [a, b])
    kept_by = retention_plan(conf)
    keep, fwd = kept_by == 0, kept_by == 1
    err_b = pred[1] != gold
    err_a = pred[0] != gold
    n = len(gold)
    acc_a, acc_b = 1 - err_a.mean(), 1 - err_b.mean()
    acc_a_keep = 1 - err_a[keep].mean()
    acc_b_fwd = 1 - err_b[fwd].mean()
    chain_acc = (keep.sum() * acc_a_keep + fwd.sum() * acc_b_fwd) / n
    return {"a": a, "b": b, "n_keep": int(keep.sum()), "n_fwd": int(fwd.sum()),
            "penalty": float(err_b[fwd].mean() - err_b[keep].mean()),
            "selection": float(keep.sum() / n * (acc_a_keep - acc_a)),
            "transfer": float(fwd.sum() / n * (acc_b_fwd - acc_b)),
            "chain_acc": float(chain_acc), "acc_a": float(acc_a), "acc_b": float(acc_b),
            "gain_over_better": float(chain_acc - max(acc_a, acc_b)),
            "phi_errors": float(np.corrcoef(err_a, err_b)[0, 1]) if err_a.std() > 0 and err_b.std() > 0 else float("nan")}


def pooled_penalty(outputs, gold, strata, n_boot=BOOTSTRAP, seed=SEED):
    """Pooled penalty over all ordered pairs, with a stratified item bootstrap. Forwarding sets are fixed on the
    full cohort; resampling is over items."""
    gold = np.asarray(gold); strata = np.asarray(strata)
    keys = sorted(outputs)
    pairs = list(itertools.permutations(keys, 2))
    terms = [pair_terms(outputs, gold, a, b) for a, b in pairs]
    fwd_masks, err_b = [], []
    for a, b in pairs:
        conf, pred = stack(outputs, [a, b])
        fwd_masks.append(retention_plan(conf) == 1)
        err_b.append(pred[1] != gold)
    fwd_masks = np.array(fwd_masks); err_b = np.array(err_b, dtype=float)

    def stat(idx):
        f = fwd_masks[:, idx]; e = err_b[:, idx]
        pen = (e * f).sum(1) / np.maximum(f.sum(1), 1) - (e * ~f).sum(1) / np.maximum((~f).sum(1), 1)
        return float(pen.mean())

    rng = np.random.default_rng(seed)
    groups = [np.flatnonzero(strata == s) for s in sorted(set(strata))]
    boots = [stat(np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])) for _ in range(n_boot)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"pooled_penalty": stat(np.arange(len(gold))), "ci95": [float(lo), float(hi)], "boot_sd": float(np.std(boots)),
            "n_items": int(len(gold)), "n_pairs": len(pairs), "pairs": terms}


def verdict(pooled, target=0.05, margin=0.03):
    """Outcome rules fixed in PROTOCOL.md; the tie rule is checked before the correlated rules."""
    lo, hi = pooled["ci95"]
    if hi - lo > 2 * margin:
        return "inconclusive: interval wider than the precision floor"
    if lo > -margin and hi < margin:
        return "not correlated (tie within margin)"
    if lo > 0 and pooled["pooled_penalty"] >= target:
        return "correlated"
    if lo > 0:
        return "correlated, below the 5-point target"
    if hi < 0:
        return "anti-correlated"
    return "inconclusive"


def ordering_bootstrap(outputs, gold, strata, m=4, n_boot=200, seed=SEED):
    """Item bootstrap of the paper's ordering over all length-m chains (retention fixed on the full slice):
    mean ensemble minus forward F1 and mean forward minus average single-link F1."""
    gold = np.asarray(gold); strata = np.asarray(strata)
    keys = sorted(outputs)
    plans = []
    for order in itertools.permutations(keys, m):
        conf, pred = stack(outputs, order)
        kept_by = retention_plan(conf)
        plans.append((forward_labels(pred, kept_by), rank_ensemble_labels(conf, pred, kept_by)[0], pred))
    rng = np.random.default_rng(seed)
    groups = [np.flatnonzero(strata == s) for s in sorted(set(strata))]
    ens_fwd, fwd_single = [], []
    for _ in range(n_boot):
        idx = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])
        g = gold[idx]
        d1 = [macro_f1(g, e[idx]) - macro_f1(g, f[idx]) for f, e, _ in plans]
        d2 = [macro_f1(g, f[idx]) - np.mean([macro_f1(g, p[idx]) for p in pr]) for f, _, pr in plans]
        ens_fwd.append(np.mean(d1)); fwd_single.append(np.mean(d2))
    return {"m": m, "n_chains": len(plans), "n_boot": n_boot,
            "ensemble_minus_forward": {"sd": float(np.std(ens_fwd)), "ci95": [float(x) for x in np.percentile(ens_fwd, [2.5, 97.5])]},
            "forward_minus_avg_single": {"sd": float(np.std(fwd_single)), "ci95": [float(x) for x in np.percentile(fwd_single, [2.5, 97.5])]}}


SERIES = {"granite33_2b": ("ibm", "granite3.3"), "qwen25_05b": ("alibaba", "qwen2.5"), "qwen25_15b": ("alibaba", "qwen2.5"),
          "qwen3_17b": ("alibaba", "qwen3"), "smollm2_360m": ("huggingface", "smollm2")}


def pair_groups(terms):
    """Median penalty for same-series pairs, same-vendor other-series pairs and different-vendor pairs."""
    groups = {"same_series": [], "same_vendor_other_series": [], "different_vendor": []}
    for t in terms:
        va, sa = SERIES.get(t["a"], (t["a"], t["a"])); vb, sb = SERIES.get(t["b"], (t["b"], t["b"]))
        g = "same_series" if sa == sb else ("same_vendor_other_series" if va == vb else "different_vendor")
        groups[g].append(t["penalty"])
    return {g: {"n_pairs": len(v), "median_penalty": float(np.median(v)) if v else None} for g, v in groups.items()}


def spearman_penalty_gain(terms):
    from scipy.stats import spearmanr
    pen = [t["penalty"] for t in terms]; gain = [t["gain_over_better"] for t in terms]
    if len(terms) < 3:
        return None
    rho = spearmanr(pen, gain).statistic
    return float(rho)


def per_target_penalty(outputs, gold, strata):
    gold = np.asarray(gold); strata = np.asarray(strata)
    keys = sorted(outputs)
    out = {}
    masks = {}
    for a, b in itertools.permutations(keys, 2):
        conf, pred = stack(outputs, [a, b])
        masks[(a, b)] = (retention_plan(conf) == 1, pred[1] != gold)
    for s in sorted(set(strata)):
        sel = strata == s
        pens = []
        for f, e in masks.values():
            f_s, e_s = f[sel], e[sel]
            if f_s.sum() and (~f_s).sum():
                pens.append(e_s[f_s].mean() - e_s[~f_s].mean())
        out[s] = {"n_items": int(sel.sum()), "pooled_penalty": float(np.mean(pens)) if pens else None}
    return out


def mcnemar(gold, pred_x, pred_y):
    """Exact McNemar test of x against y on paired items."""
    from scipy.stats import binomtest
    gold = np.asarray(gold)
    cx = np.asarray(pred_x) == gold; cy = np.asarray(pred_y) == gold
    b, c = int(np.sum(cx & ~cy)), int(np.sum(~cx & cy))
    p = binomtest(b, b + c, 0.5).pvalue if b + c else 1.0
    return {"x_only_correct": b, "y_only_correct": c, "discordant": b + c, "p": float(p),
            "floor_met": b + c >= 30}


def holm(pvalues):
    order = np.argsort(pvalues)
    adj = np.empty(len(pvalues)); running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adj[i] = running
    return [float(x) for x in adj]


def chain_tests(outputs, gold, order, seed=SEED):
    """Secondary paired tests for one fixed chain: ensemble vs best single link, ensemble vs forward, forward vs random."""
    conf, pred = stack(outputs, order)
    kept_by = retention_plan(conf)
    fwd = forward_labels(pred, kept_by)
    ens, _ = rank_ensemble_labels(conf, pred, kept_by)
    rnd = forward_labels(pred, random_plan(len(order), len(gold), np.random.default_rng(seed)))
    best = int(np.argmax([accuracy(gold, pred[i]) for i in range(len(order))]))
    tests = {"ensemble_vs_best_single": mcnemar(gold, ens, pred[best]), "ensemble_vs_forward": mcnemar(gold, ens, fwd),
             "forward_vs_random": mcnemar(gold, fwd, rnd)}
    adj = holm([t["p"] for t in tests.values()])
    for t, p in zip(tests.values(), adj):
        t["p_holm"] = p
    return {"order": list(order), "best_single": order[best], "tests": tests}

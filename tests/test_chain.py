import os
import sys

import numpy as np
import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
from chainerr import analysis, data  # noqa: E402
from chainerr.chain import forward_labels, random_plan, rank_ensemble_labels, retention_plan  # noqa: E402
from chainerr.metrics import macro_f1  # noqa: E402


def test_retention_sizes_match_paper_table2():
    rng = np.random.default_rng(0)
    conf = rng.random((3, 4163))
    kept_by = retention_plan(conf)
    assert [int(np.sum(kept_by == i)) for i in range(3)] == [1387, 1388, 1388]


def test_ties_at_cutoff_are_kept():
    conf = np.array([[5, 5, 5, 1], [1, 1, 1, 1]], dtype=float)
    kept_by = retention_plan(conf)
    assert list(kept_by) == [0, 0, 0, 1]


def test_random_plan_sizes_and_cover():
    kept_by = random_plan(4, 1001, np.random.default_rng(1))
    assert sorted(np.bincount(kept_by).tolist()) == sorted([250, 250, 250, 251])
    assert (kept_by >= 0).all()


def test_rank_ensemble_prefers_higher_normalized_rank():
    conf = np.array([[3.0, 2.0, 1.0, 0.5], [0.0, 0.0, 9.0, 1.0]])
    pred = np.array([["for", "for", "for", "for"], ["against"] * 4], dtype=object)
    kept_by = retention_plan(conf)
    assert list(kept_by) == [0, 0, 1, 1]
    labels, src = rank_ensemble_labels(conf, pred, kept_by)
    # link 1 saw items 2 and 3: item 2 has rank 1.0 there against 0.5 at link 0; item 3 has 0.5 against 0.25
    assert list(src) == [0, 0, 1, 1]
    assert list(labels) == ["for", "for", "against", "against"]


def test_forward_labels_take_retaining_link():
    pred = np.array([["a", "a"], ["b", "b"]], dtype=object)
    assert list(forward_labels(pred, np.array([1, 0]))) == ["b", "a"]


def _outputs(err_a, err_b, conf_a, gold):
    flip = {"for": "against", "against": "neutral", "neutral": "for"}
    pa = [flip[g] if e else g for g, e in zip(gold, err_a)]
    pb = [flip[g] if e else g for g, e in zip(gold, err_b)]
    return {"a": {"conf": list(conf_a), "pred": pa}, "b": {"conf": list(np.zeros(len(gold))), "pred": pb}}


def test_penalty_zero_when_errors_independent_of_confidence():
    gold = ["for", "against", "neutral", "for"] * 50
    conf_a = np.arange(200, dtype=float)
    err_a = conf_a < 100
    err_b = np.tile([True, False], 100)
    t = analysis.pair_terms(_outputs(err_a, err_b, conf_a, gold), gold, "a", "b")
    assert t["penalty"] == pytest.approx(0.0)
    assert t["transfer"] == pytest.approx(0.0)


def test_penalty_positive_when_b_fails_on_forwarded_items():
    gold = ["for", "against", "neutral", "for"] * 50
    conf_a = np.arange(200, dtype=float)
    err_a = conf_a < 100
    t = analysis.pair_terms(_outputs(err_a, err_a.copy(), conf_a, gold), gold, "a", "b")
    assert t["penalty"] == pytest.approx(1.0)


def test_gain_over_random_decomposes_into_selection_and_transfer():
    rng = np.random.default_rng(3)
    gold = list(rng.choice(data.LABELS, 300))
    conf_a = rng.random(300)
    err_a = rng.random(300) < 0.4
    err_b = rng.random(300) < 0.3
    t = analysis.pair_terms(_outputs(err_a, err_b, conf_a, gold), gold, "a", "b")
    expected_random = (t["n_keep"] * t["acc_a"] + t["n_fwd"] * t["acc_b"]) / 300
    assert t["chain_acc"] - expected_random == pytest.approx(t["selection"] + t["transfer"])
    assert t["transfer"] == pytest.approx(-t["n_fwd"] * t["n_keep"] / 300 ** 2 * t["penalty"])


def test_macro_f1_matches_hand_count():
    gold = ["for", "for", "against", "neutral"]
    pred = ["for", "against", "against", "neutral"]
    assert macro_f1(gold, pred) == pytest.approx((2 / 3 + 2 / 3 + 1.0) / 3)


def test_verdict_rules():
    assert analysis.verdict({"pooled_penalty": 0.08, "ci95": [0.06, 0.10]}) == "correlated"
    assert analysis.verdict({"pooled_penalty": 0.04, "ci95": [0.02, 0.06]}) == "correlated, below the 5-point target"
    assert analysis.verdict({"pooled_penalty": 0.0, "ci95": [-0.02, 0.02]}).startswith("not correlated")
    assert analysis.verdict({"pooled_penalty": 0.015, "ci95": [0.005, 0.025]}).startswith("not correlated")
    assert analysis.verdict({"pooled_penalty": -0.05, "ci95": [-0.07, -0.03]}) == "anti-correlated"
    assert analysis.verdict({"pooled_penalty": 0.0, "ci95": [-0.05, 0.05]}).startswith("inconclusive")


@pytest.mark.skipif(not os.path.exists(data.default_zip()), reason="SemEval-2016 zip not fetched")
def test_data_counts_and_slice_rule():
    items = data.load(data.default_zip())
    assert len(items) == 4163
    targets = {}
    for it in items:
        targets[it["target"]] = targets.get(it["target"], 0) + 1
    assert sorted(targets.values()) == [564, 733, 933, 949, 984]
    dev, ev = data.select(items, "dev"), data.select(items, "eval")
    assert len(dev) == 416 and len(ev) == 3747
    assert not {i["key"] for i in dev} & {i["key"] for i in ev}


def test_holm_adjustment():
    assert analysis.holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_mcnemar_counts_and_floor():
    gold = ["for"] * 40
    x = ["for"] * 35 + ["against"] * 5
    y = ["against"] * 30 + ["for"] * 10
    r = analysis.mcnemar(gold, x, y)
    assert (r["x_only_correct"], r["y_only_correct"], r["discordant"]) == (30, 5, 35)
    assert r["floor_met"] and r["p"] < 0.001


def test_pair_groups_split_by_series_and_vendor():
    terms = [{"a": "qwen25_15b", "b": "qwen25_05b", "penalty": 0.2}, {"a": "qwen25_15b", "b": "qwen3_17b", "penalty": 0.1},
             {"a": "granite33_2b", "b": "smollm2_360m", "penalty": 0.0}]
    g = analysis.pair_groups(terms)
    assert g["same_series"]["median_penalty"] == pytest.approx(0.2)
    assert g["same_vendor_other_series"]["n_pairs"] == 1 and g["different_vendor"]["n_pairs"] == 1

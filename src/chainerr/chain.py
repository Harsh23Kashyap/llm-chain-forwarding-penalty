"""Chain simulation from saved per-link labels and confidence scores (numpy only).

conf and pred are arrays of shape (m, n): row i holds link i's score and label for every item, in chain order.
"""
import numpy as np


def retention_plan(conf):
    """Confidence forwarding as in the released code: at 0-based link i keep the top len(alive) // (m - i)
    items by confidence, keeping ties at the cutoff. Returns link index that kept each item."""
    m, n = conf.shape
    kept_by = np.full(n, -1)
    alive = np.arange(n)
    for i in range(m):
        k = len(alive) // (m - i)
        if k == 0 or len(alive) == 0:
            continue
        scores = conf[i, alive]
        threshold = np.sort(scores)[-k]
        keep = alive[scores >= threshold]
        kept_by[keep] = i
        alive = alive[scores < threshold]
    return kept_by


def random_plan(m, n, rng):
    """Random forwarding with the same retention sizes as the confidence rule (no ties)."""
    kept_by = np.full(n, -1)
    alive = rng.permutation(n)
    for i in range(m):
        k = len(alive) // (m - i)
        kept_by[alive[:k]] = i
        alive = alive[k:]
    return kept_by


def forward_labels(pred, kept_by):
    return pred[kept_by, np.arange(pred.shape[1])]


def _rank_max(values):
    s = np.sort(values)
    return np.searchsorted(s, values, side="right") / len(values)


def rank_ensemble_labels(conf, pred, kept_by):
    """Backward pass: each link's scores are ranked (method 'max') over the items that reached it and divided by that
    count; each item takes the label of the link with the highest normalized rank (ties go to the earlier link)."""
    m, n = conf.shape
    norm = np.full((m, n), -np.inf)
    for i in range(m):
        reached = kept_by >= i
        if reached.any():
            norm[i, reached] = _rank_max(conf[i, reached])
    src = np.argmax(norm, axis=0)
    return pred[src, np.arange(n)], src

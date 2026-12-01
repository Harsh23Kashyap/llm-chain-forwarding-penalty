import numpy as np

from .data import LABELS


def macro_f1(gold, pred, labels=LABELS):
    gold = np.asarray(gold); pred = np.asarray(pred)
    f1s = []
    for lab in labels:
        tp = np.sum((pred == lab) & (gold == lab)); fp = np.sum((pred == lab) & (gold != lab)); fn = np.sum((pred != lab) & (gold == lab))
        f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return float(np.mean(f1s))


def favg(gold, pred):
    """SemEval-2016 metric: mean F1 of the for and against classes, pooled over targets."""
    return macro_f1(gold, pred, labels=["for", "against"])


def accuracy(gold, pred):
    return float(np.mean(np.asarray(gold) == np.asarray(pred)))

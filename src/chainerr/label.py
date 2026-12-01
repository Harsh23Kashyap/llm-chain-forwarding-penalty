"""Label one slice with one model: one forward pass per item, label-token log probabilities from the full vocabulary.

python -m chainerr.label --model KEY --slice dev|eval --out FILE.jsonl
"""
import argparse
import json
import os
import sys
import time

from .data import LABELS, default_zip, load, select
from .prompts import stance_prompt

PKG = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def model_dir(key, lock, cache):
    entry = lock["models"][key]
    return os.path.join(cache, "models", entry["repo"], entry["commit"])


def label_token_ids(tokenizer):
    ids = [tokenizer.encode(lab, add_special_tokens=False)[0] for lab in LABELS]
    if len(set(ids)) != len(ids):
        raise SystemExit(f"label first tokens collide: {ids}")
    return ids


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--slice", choices=["dev", "eval"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)

    import mlx.core as mx
    from mlx_lm import load as mlx_load

    cache = os.environ.get("STUDY_CACHE") or os.path.normpath(os.path.join(PKG, "..", "..", "cache"))
    lock = json.load(open(os.path.join(PKG, "environment", "inputs.lock.json")))
    templates = json.load(open(os.path.join(PKG, "environment", "chat_templates.json")))
    prefix, suffix = templates[a.model]["prefix"], templates[a.model]["suffix"]
    items = select(load(default_zip()), a.slice)
    if a.limit:
        items = items[: a.limit]
    model, tokenizer = mlx_load(model_dir(a.model, lock, cache))
    lab_ids = label_token_ids(tokenizer)
    lab_idx = mx.array(lab_ids)
    started = time.time()
    with open(a.out, "x") as out:
        for it in items:
            ids = tokenizer.encode(prefix + stance_prompt(it["text"], it["target"]) + suffix, add_special_tokens=False)
            logits = model(mx.array(ids)[None])[0, -1].astype(mx.float32)
            logprobs = logits - mx.logsumexp(logits)
            lp = mx.take(logprobs, lab_idx)
            top = mx.argmax(logits)
            mx.eval(lp, top)
            lp = [float(x) for x in lp.tolist()]
            order = sorted(range(len(LABELS)), key=lambda j: -lp[j])
            rec = {"key": it["key"], "target": it["target"], "gold": it["gold"], "pred": LABELS[order[0]],
                   "conf": lp[order[0]] - lp[order[1]], "label_logprobs": lp, "free_token_id": int(top.item()),
                   "free_token": tokenizer.decode([int(top.item())]), "n_tokens": len(ids)}
            out.write(json.dumps(rec) + "\n")
    secs = time.time() - started
    print(json.dumps({"model": a.model, "slice": a.slice, "items": len(items), "seconds": round(secs, 2),
                      "seconds_per_item": round(secs / max(1, len(items)), 4), "label_token_ids": lab_ids}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

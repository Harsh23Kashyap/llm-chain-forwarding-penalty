"""Download the pinned model files and the SemEval-2016 zip, and verify every sha256.

Usage:
  python scripts/fetch_inputs.py --init   # query Hugging Face at the pinned commits and write environment/inputs.lock.json
  python scripts/fetch_inputs.py          # download anything missing and verify against the lock
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get("STUDY_CACHE", os.path.join(os.path.dirname(os.path.dirname(PKG)), "cache"))
LOCK = os.path.join(PKG, "environment", "inputs.lock.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

MODELS = {
    "qwen25_15b": ("mlx-community/Qwen2.5-1.5B-Instruct-4bit", "8b403126fc14f14cfc99bb4cfa72ecbc129ea677"),
    "qwen25_05b": ("mlx-community/Qwen2.5-0.5B-Instruct-4bit", "a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3"),
    "qwen3_17b": ("mlx-community/Qwen3-1.7B-4bit", "3b1b1768f8f8cf8351c712464f906e86c2b8269e"),
    "granite33_2b": ("mlx-community/granite-3.3-2b-instruct-4bit", "58246c5498495c14599525c852cfadb66c9f3084"),
    "smollm2_360m": ("mlx-community/SmolLM2-360M-Instruct-6bit", "642affd1f9e387d1b56c745894afc83795aebe1d"),
}
# Weights, configs and tokenizer files only; repository code files (*.py) are never fetched.
KEEP = {"config.json", "model.safetensors", "model.safetensors.index.json", "tokenizer.json", "tokenizer_config.json",
        "special_tokens_map.json", "added_tokens.json", "vocab.json", "merges.txt", "tokenizer.model", "generation_config.json",
        "chat_template.jinja", "chat_template.json"}
SEMEVAL = {"url": "https://www.saifmohammad.com/WebDocs/stance-data-all-annotations.zip",
           "path": "semeval2016/stance-data-all-annotations.zip",
           "sha256": "3e5d6696699beff30167e9692d30965d3d044862b3c10a278e9fb7d5adb78427"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def get(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    tmp = dest + ".part"
    with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as f:
        while block := r.read(1 << 20):
            f.write(block)
    os.replace(tmp, dest)


def init():
    lock = {"cache_layout": "models/<repo>/<commit>/<file>", "models": {}, "data": {"semeval2016": SEMEVAL}}
    for key, (repo, commit) in MODELS.items():
        with urllib.request.urlopen(f"https://huggingface.co/api/models/{repo}/revision/{commit}?blobs=true", timeout=60) as r:
            meta = json.load(r)
        files = {}
        for s in meta["siblings"]:
            if s["rfilename"] in KEEP:
                files[s["rfilename"]] = {"size": s.get("size"), "sha256": (s.get("lfs") or {}).get("sha256")}
        lock["models"][key] = {"repo": repo, "commit": commit, "license": next((t for t in meta.get("tags", []) if t.startswith("license:")), None),
                               "gated": meta.get("gated"), "files": files}
    for key, entry in lock["models"].items():
        for name, rec in entry["files"].items():
            dest = os.path.join(CACHE, "models", entry["repo"], entry["commit"], name)
            if not os.path.exists(dest):
                get(f"https://huggingface.co/{entry['repo']}/resolve/{entry['commit']}/{name}", dest)
            digest = sha256(dest)
            if rec["sha256"] and rec["sha256"] != digest:
                sys.exit(f"sha256 mismatch for {entry['repo']}/{name}")
            rec["sha256"] = digest
            rec["size"] = os.path.getsize(dest)
    with open(LOCK, "w") as f:
        json.dump(lock, f, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote", LOCK)


def verify():
    with open(LOCK) as f:
        lock = json.load(f)
    bad = 0
    for key, entry in lock["models"].items():
        for name, rec in entry["files"].items():
            dest = os.path.join(CACHE, "models", entry["repo"], entry["commit"], name)
            if not os.path.exists(dest):
                get(f"https://huggingface.co/{entry['repo']}/resolve/{entry['commit']}/{name}", dest)
            if sha256(dest) != rec["sha256"]:
                print("MISMATCH", entry["repo"], name); bad += 1
    d = lock["data"]["semeval2016"]
    dest = os.path.join(CACHE, d["path"])
    if not os.path.exists(dest):
        get(d["url"], dest)
    if sha256(dest) != d["sha256"]:
        print("MISMATCH semeval2016"); bad += 1
    print("inputs verified" if not bad else f"{bad} mismatches")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--init", action="store_true")
    a = ap.parse_args()
    sys.exit(init() if a.init else verify())

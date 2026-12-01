"""Render each model's chat template once around a sentinel user message and freeze prefix and suffix.

Freezing avoids run-date drift: the Granite 3.3 template inserts today's date into its default system message.
"""
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
SENTINEL = "<<<USER_MESSAGE>>>"


def main():
    from transformers import AutoTokenizer

    cache = os.environ.get("STUDY_CACHE") or os.path.normpath(os.path.join(PKG, "..", "..", "cache"))
    lock = json.load(open(os.path.join(PKG, "environment", "inputs.lock.json")))
    out = {}
    for key, entry in sorted(lock["models"].items()):
        tok = AutoTokenizer.from_pretrained(os.path.join(cache, "models", entry["repo"], entry["commit"]))
        kwargs = {"enable_thinking": False} if key.startswith("qwen3") else {}
        text = tok.apply_chat_template([{"role": "user", "content": SENTINEL}], add_generation_prompt=True, tokenize=False, **kwargs)
        prefix, suffix = text.split(SENTINEL)
        ids = [tok.encode(lab, add_special_tokens=False) for lab in ("for", "against", "neutral")]
        out[key] = {"prefix": prefix, "suffix": suffix, "label_first_tokens": [i[0] for i in ids],
                    "label_token_counts": [len(i) for i in ids], "chat_template_kwargs": kwargs}
    path = os.path.join(PKG, "environment", "chat_templates.json")
    with open(path, "x") as f:
        json.dump(out, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps({k: {"label_first_tokens": v["label_first_tokens"], "label_token_counts": v["label_token_counts"]} for k, v in out.items()}))


if __name__ == "__main__":
    main()

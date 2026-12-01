"""SemEval-2016 Task 6 stance data from the official NRC zip (trial, training and test A files; 4,163 tweets)."""
import csv
import hashlib
import os
import zipfile

FILES = [("trial", "data-all-annotations/trialdata-all-annotations.txt"),
         ("train", "data-all-annotations/trainingdata-all-annotations.txt"),
         ("test", "data-all-annotations/testdata-taskA-all-annotations.txt")]
GOLD = {"FAVOR": "for", "AGAINST": "against", "NONE": "neutral"}
LABELS = ["for", "against", "neutral"]
DEV_RULE = "sha256('chainerr-dev:' + split + ':' + ID) first 8 hex digits as an integer, modulo 10, equals 0"


def _decode(raw):
    # The training file is not valid UTF-8; fall back per line so one bad byte does not change other tweets.
    out = []
    for line in raw.split(b"\n"):
        try:
            out.append(line.decode("utf-8"))
        except UnicodeDecodeError:
            out.append(line.decode("cp1252", errors="replace"))
    return "\n".join(out)


def load(zip_path):
    items = []
    with zipfile.ZipFile(zip_path) as zf:
        for split, name in FILES:
            rows = list(csv.reader(_decode(zf.read(name)).splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE))
            header = rows[0]
            col = {h: i for i, h in enumerate(header)}
            for r in rows[1:]:
                if not r:
                    continue
                items.append({"key": f"{split}:{r[col['ID']]}", "split": split, "target": r[col["Target"]],
                              "text": r[col["Tweet"]], "gold": GOLD[r[col["Stance"]]]})
    return items


def is_dev(item):
    digest = hashlib.sha256(f"chainerr-dev:{item['key']}".encode()).hexdigest()
    return int(digest[:8], 16) % 10 == 0


def select(items, which):
    if which == "dev":
        return [it for it in items if is_dev(it)]
    if which == "eval":
        return [it for it in items if not is_dev(it)]
    raise ValueError(which)


def default_zip():
    root = os.environ.get("STUDY_CACHE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "cache")
    return os.path.normpath(os.path.join(root, "semeval2016", "stance-data-all-annotations.zip"))

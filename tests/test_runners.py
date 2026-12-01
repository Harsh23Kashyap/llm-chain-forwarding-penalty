import json
import os
import subprocess
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def run(*args):
    return subprocess.run([PY, *args], cwd=PKG, capture_output=True, text=True)


def test_eval_labels_refuse_without_matching_seal(tmp_path):
    seal = os.path.join(PKG, "results", "freeze.json")
    if not os.path.exists(seal):
        proc = run("scripts/run_labels.py", "--slice", "eval", "--run", f"pytest-{tmp_path.name}", "--models", "none")
        assert proc.returncode != 0 and "no seal" in proc.stderr
    else:
        # With a valid seal the runner would start a real run, so only the mismatch check is exercised here.
        sys.path.insert(0, os.path.join(PKG, "..", "..", "toolkit"))
        from prt import integrity
        rec = json.load(open(seal))
        fake = tmp_path / "freeze.json"
        rec["files"] = {k: "0" * 64 for k in rec["files"]}
        fake.write_text(json.dumps(rec))
        assert integrity.check_seal(PKG, str(fake))


def test_labels_runner_refuses_existing_run_dir():
    existing = os.path.join(PKG, "results", "dev", "pytest-existing")
    os.makedirs(existing)
    try:
        proc = run("scripts/run_labels.py", "--slice", "dev", "--run", "pytest-existing", "--models", "none")
        assert proc.returncode != 0 and "FileExistsError" in proc.stderr
        assert not os.path.exists(os.path.join(PKG, "private", "runs", "dev", "pytest-existing"))
    finally:
        os.rmdir(existing)


def test_analysis_refuses_to_overwrite(tmp_path):
    run_dir = tmp_path / "dev" / "toy"
    run_dir.mkdir(parents=True)
    gold = ["for", "against", "neutral", "for"] * 25
    for key, shift in (("m1", 0), ("m2", 1), ("m3", 2)):
        with open(run_dir / f"labels-{key}.jsonl", "w") as f:
            for i, g in enumerate(gold):
                pred = g if (i + shift) % 3 else "neutral"
                f.write(json.dumps({"key": f"x:{i}", "target": "T" + str(i % 2), "gold": g, "pred": pred,
                                    "conf": float((i * 7 + shift) % 11), "free_token": pred}) + "\n")
    out_dir = tmp_path / "out" / "toy"
    out_dir.mkdir(parents=True)
    proc = run("scripts/run_analysis.py", str(run_dir), str(out_dir), "--n-boot", "10", "--models", "m1,m2,m3")
    assert proc.returncode == 0, proc.stderr
    assert json.load(open(out_dir / "analysis.json"))["n_items"] == 100
    proc = run("scripts/run_analysis.py", str(run_dir), str(out_dir), "--n-boot", "10", "--models", "m1,m2,m3")
    assert proc.returncode != 0 and "FileExistsError" in proc.stderr

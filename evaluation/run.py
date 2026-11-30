"""Replay frozen commands in child processes and retain the actual JSON outputs."""
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent


def fixture():
    data = (HERE / "scenarios.json").read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != (HERE / "scenarios.sha256").read_text().strip():
        raise ValueError("scenario digest mismatch")
    return json.loads(data), digest


def invoke(db, op, profile, **args):
    cmd = [sys.executable, "-m", "prefagent", "--db", str(db), op, "--profile", profile]
    for key, value in args.items():
        cmd.extend(["--" + key, value])
    proc = subprocess.run(cmd, cwd=HERE.parent, capture_output=True, text=True, timeout=15)
    if proc.stderr:
        raise RuntimeError("unexpected CLI stderr: " + proc.stderr)
    return {"exit": proc.returncode, "out": json.loads(proc.stdout)}


def run(destination):
    from .score import score
    spec, digest = fixture()
    destination.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(dir=destination, prefix=".eval-") as folder:
        db = Path(folder) / "demo.sqlite3"
        for case in spec["actions"]:
            op, profile = case["op"], case["p"]
            row = {"id": case["id"], "fixture_sha256": digest}
            if op == "respond":
                for mode in ("on", "off"):
                    row[mode] = invoke(db, op, profile, memory=mode, **spec["facts"])
            else:
                args = {"key": case["k"]}
                if "v" in case:
                    args["value"] = case["v"]
                row["command"] = invoke(db, op, profile, **args)
                row["inspect"] = invoke(db, "inspect", profile, key=case["k"])
            rows.append(row)
    cases = destination / "cases.jsonl"
    cases.write_text("".join(json.dumps(row, sort_keys=True) + "\n" for row in rows), encoding="utf-8")
    summary = score(cases)
    (destination / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return int(bool(summary["failed"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("run-evidence"))
    raise SystemExit(run(parser.parse_args().out))

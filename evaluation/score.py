"""Score raw CLI records against the frozen contract without invoking the implementation."""
import argparse
import json
import re
from pathlib import Path

from .run import fixture


def score(path):
    spec, digest = fixture()
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    cases = spec["actions"]
    if [r["id"] for r in records] != [c["id"] for c in cases]:
        raise ValueError("missing, duplicate, reordered or extra cases")
    if any(row["fixture_sha256"] != digest for row in records):
        raise ValueError("records belong to a different fixture")
    revisions, owners, active = {}, {}, {}
    failed = []
    metrics = {mode: {name: [0, 0] for name in
               ("eligible_correct", "all_outputs_correct", "stale_source", "forgotten_source", "foreign_source")}
               for mode in ("on", "off")}
    for case, row in zip(cases, records):
        name, profile = case["id"], case["p"]
        ok = True
        if case["op"] != "respond":
            pair = (profile, case["k"])
            cmd, inspection = row["command"], row["inspect"]
            status = case["status"]
            code = 2 if status in {"invalid", "missing", "conflict"} else 0
            ok = cmd["exit"] == code and cmd["out"].get("status") == status
            sid = cmd["out"].get("source_id")
            if status in {"saved", "corrected"}:
                ok &= isinstance(sid, str) and bool(re.fullmatch("[0-9a-f]{32}", sid)) and sid not in owners
                revisions[name] = sid
                owners[sid] = profile
                active[pair] = {"value": case["v"], "source_id": sid}
            elif status == "unchanged":
                ok &= sid == active[pair]["source_id"]
            elif status in {"forgotten", "absent"}:
                active.pop(pair, None)
            expected = active.get(pair)
            ok &= inspection == {"exit": 0, "out": {"status": "active" if expected else "absent",
                                                      "record": expected}}
        else:
            target = spec["oracle"][case["layout"] + "_" + case["detail"]]
            for mode, counts in metrics.items():
                actual = row[mode]["out"]
                sources = actual["trace"]["sources"]
                correct = actual["text"] == target
                # Preference accuracy is judged from visible text, including coincidental defaults.
                for metric in ("all_outputs_correct", "eligible_correct"):
                    if metric == "all_outputs_correct" or case["sources"]:
                        counts[metric][0] += int(correct)
                        counts[metric][1] += 1
                for tag, metric in (("stale", "stale_source"), ("forgot", "forgotten_source")):
                    if tag in case:
                        counts[metric][0] += int(revisions[case[tag]] in sources.values())
                        counts[metric][1] += 1
                if case.get("isolation"):
                    counts["foreign_source"][0] += int(any(
                        sid is not None and owners.get(sid) != profile for sid in sources.values()))
                    counts["foreign_source"][1] += 1
                expected_sources = {key: None for key in ("layout", "detail")}
                if mode == "on":
                    expected_sources.update({key: revisions[alias] for key, alias in case["sources"].items()})
                expected_text = target if mode == "on" else spec["oracle"]["prose_standard"]
                ok &= row[mode] == {"exit": 0, "out": {"text": expected_text,
                                     "trace": {"memory": mode, "sources": expected_sources}}}
        if not ok:
            failed.append(name)
    return {"fixture_sha256": digest, "cases_passed": len(cases) - len(failed),
            "cases_total": len(cases), "failed": failed, "metrics": metrics}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Recompute summary using only the saved rows and fixture.")
    parser.add_argument("cases", type=Path)
    parser.add_argument("--check", type=Path, help="exit nonzero if the saved summary differs")
    args = parser.parse_args()
    result = score(args.cases)
    print(json.dumps(result, indent=2))
    mismatch = args.check and json.loads(args.check.read_text(encoding="utf-8")) != result
    raise SystemExit(int(bool(mismatch or result["failed"])))

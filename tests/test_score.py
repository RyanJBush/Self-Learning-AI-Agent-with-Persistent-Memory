"""Negative controls for scoring independently of the agent."""
import json
from pathlib import Path
import tempfile
import unittest

from evaluation.score import score

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"


class ScoringTest(unittest.TestCase):
    def setUp(self):
        self.rows = [json.loads(s) for s in (EVIDENCE / "cases.jsonl").read_text().splitlines()]
        tmp = tempfile.TemporaryDirectory(dir=".")
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "cases.jsonl"

    def run_score(self):
        self.path.write_text("\n".join(map(json.dumps, self.rows)))
        return score(self.path)

    def test_shipped_summary_recomputes(self):
        self.assertEqual(self.run_score(), json.loads((EVIDENCE / "summary.json").read_text()))

    def test_missing_case_rejected(self):
        self.rows.pop()
        with self.assertRaises(ValueError):
            self.run_score()

    def test_wrong_text_and_foreign_source_fail_separately(self):
        by_id = {row["id"]: row for row in self.rows}
        target = by_id["iris-fresh"]["on"]["out"]
        target["text"] = "wrong"
        target["trace"]["sources"]["detail"] = by_id["m-detail"]["command"]["out"]["source_id"]
        result = self.run_score()
        self.assertEqual(result["failed"], ["iris-fresh"])
        self.assertEqual(result["metrics"]["on"]["eligible_correct"], [7, 8])
        self.assertEqual(result["metrics"]["on"]["foreign_source"], [1, 9])

    def test_same_rendering_cannot_hide_a_stale_or_forgotten_revision(self):
        by_id = {row["id"]: row for row in self.rows}
        for case, old in (("corrected", "i-layout"), ("after-forget", "i-correct")):
            by_id[case]["on"]["out"]["trace"]["sources"]["layout"] = by_id[old]["command"]["out"]["source_id"]
        result = self.run_score()
        self.assertEqual(result["failed"], ["corrected", "after-forget"])
        self.assertEqual(result["metrics"]["on"]["eligible_correct"], [8, 8])
        self.assertEqual(result["metrics"]["on"]["stale_source"], [1, 2])
        self.assertEqual(result["metrics"]["on"]["forgotten_source"], [1, 2])

#!/usr/bin/env python3
"""End-to-end tests on the shipped synthetic case; no formal test data used."""
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "minimal_case"
DISCOVER = ROOT / "scripts" / "discover.py"
CLEAN = ROOT / "scripts" / "clean.py"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest_tree(root):
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()}


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.input = self.root / "input"
        self.input.mkdir()
        for source in EXAMPLE.iterdir():
            if source.is_file():
                (self.input / source.name).write_bytes(source.read_bytes())
        self.work = self.root / "work"
        discovery = subprocess.run(
            [sys.executable, "-B", str(DISCOVER), "--input", str(self.input), "--work", str(self.work)],
            check=False, capture_output=True, text=True)
        self.assertEqual(discovery.returncode, 0, discovery.stdout + discovery.stderr)
        self.profile = load(self.work / "case_profile.json")

    def tearDown(self):
        self.temporary.cleanup()

    def run_clean(self, name):
        output = self.root / name
        completed = subprocess.run(
            [sys.executable, "-B", str(CLEAN), "--input", str(self.input), "--work", str(self.work),
             "--output", str(output), "--plan", str(self.input / "cleaning_workorder.json")],
            check=False, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        return output

    def test_discovery_contract_and_inventory(self):
        self.assertEqual(self.profile["case_id"], "synthetic-revision2-demo")
        self.assertEqual(self.profile["output_contract_path"], "/output_contract")
        self.assertIn("cleaned_csv", self.profile["output_contract_fields"])
        table = next(item for item in self.profile["files"] if item["path"] == "data.csv")
        self.assertEqual(table["row_count"], 11)
        self.assertEqual(len(table["sha256"]), 64)
        template = load(self.work / "cleaning_plan.template.json")
        self.assertEqual(template["sources"][0]["role"], "REVIEW_REQUIRED_remove_dictionary_or_rule_tables")
        rejected = subprocess.run(
            [sys.executable, "-B", str(CLEAN), "--input", str(self.input), "--work", str(self.work),
             "--output", str(self.root / "rejected_output"), "--plan", str(self.work / "cleaning_plan.template.json")],
            check=False, capture_output=True, text=True)
        self.assertEqual(rejected.returncode, 1, rejected.stdout + rejected.stderr)
        failure = load(self.root / "rejected_output" / "result.json")
        self.assertEqual(failure["status"], "error")
        self.assertIn("REVIEW_REQUIRED", failure["errors"][0])
        for field in load(self.input / "case.json")["output_contract"]:
            self.assertIn(field, failure)

    def test_cleaning_evidence_and_no_imputation(self):
        output = self.run_clean("output")
        result = load(output / "result.json")
        self.assertEqual(result["case_id"], "synthetic-revision2-demo")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["unresolved_output_contract_fields"], [])
        self.assertTrue(result["qa"]["passed"])
        for field in load(self.input / "case.json")["output_contract"]:
            self.assertIn(field, result)
            self.assertIsNotNone(result[field])
        with (output / "cleaned" / "aggregate.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 10)
        by_id = {}
        for row in rows:
            by_id.setdefault(row["sample_id"].casefold(), []).append(row)
        self.assertEqual(by_id["s-02"][0]["value"], "")
        self.assertEqual(by_id["s-03"][0]["value"], "")
        self.assertEqual(by_id["s-04"][0]["value"], "21.6")
        self.assertEqual(by_id["s-05"][0]["value"], "")
        self.assertEqual(by_id["s-06"][0]["value"], "")
        self.assertEqual(by_id["s-07"][0]["value"], "0")
        self.assertEqual([row["value"] for row in by_id["s-08"]], ["5", "6"])
        self.assertEqual(by_id["s-09"][0]["unit"], "mg/dL")
        ledger = load(output / "change_ledger.json")["events"]
        actions = [event["action"] for event in ledger]
        self.assertIn("sentinel_to_missing", actions)
        self.assertIn("qc_invalid_to_missing", actions)
        self.assertIn("unknown_unit_to_missing", actions)
        self.assertIn("drop_duplicate", actions)
        self.assertIn("duplicate_conflict", actions)
        self.assertFalse(any("impute" in action or "interpolat" in action for action in actions))
        review = load(output / "manual_review.json")
        self.assertEqual({item["code"] for item in review},
                         {"qc_violation", "unknown_unit", "invalid_numeric", "duplicate_conflict"})
        quality = load(output / "quality_report.json")
        self.assertEqual(quality["totals"]["input_rows"], 11)
        self.assertEqual(quality["totals"]["output_rows"], 10)
        self.assertEqual(quality["sources"][0]["row_reconciliation"], 1)
        self.assertEqual(quality["sources"][0]["dropped_rows_recomputed"], 1)
        self.assertFalse(quality["policy"]["missing_or_invalid_values_imputed"])
        self.assertTrue(load(output / "qa.json")["passed"])
        self.assertTrue((self.work / "original_snapshot" / "data.csv").is_file())

    def test_repeated_run_is_byte_deterministic(self):
        first = self.run_clean("output_a")
        second = self.run_clean("output_b")
        self.assertEqual(digest_tree(first), digest_tree(second))


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Positive/negative tests for the additive, record-only delivery audit."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V1 = ROOT.parents[1] / "submission"
EXAMPLE = ROOT / "examples" / "minimal_case"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest_tree(root):
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()}


class DeliveryAuditTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.input = self.root / "input"
        self.input.mkdir()
        for source in EXAMPLE.iterdir():
            if source.is_file():
                (self.input / source.name).write_bytes(source.read_bytes())

    def tearDown(self):
        self.temporary.cleanup()

    def run_clean(self, skill, name):
        work = self.root / (name + "_work")
        discovery = subprocess.run(
            [sys.executable, "-B", str(skill / "scripts" / "discover.py"),
             "--input", str(self.input), "--work", str(work)],
            check=False, capture_output=True, text=True)
        self.assertEqual(discovery.returncode, 0, discovery.stdout + discovery.stderr)
        output = self.root / name
        completed = subprocess.run(
            [sys.executable, "-B", str(skill / "scripts" / "clean.py"),
             "--input", str(self.input), "--work", str(work), "--output", str(output),
             "--plan", str(self.input / "cleaning_workorder.json")],
            check=False, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        return completed, output

    def test_positive_audit_is_complete_and_all_v1_outputs_are_byte_identical(self):
        _, v1_output = self.run_clean(V1, "v1_output")
        v3_completed, v3_output = self.run_clean(ROOT, "v3_output")
        v1_digests = digest_tree(v1_output)
        v3_digests = digest_tree(v3_output)
        self.assertEqual(set(v3_digests) - set(v1_digests), {"delivery_audit.json"})
        self.assertEqual(set(v1_digests) - set(v3_digests), set())
        allowed = {"delivery_audit.json", "quality_report.json"}
        self.assertEqual({name: digest for name, digest in v1_digests.items() if name not in allowed},
                         {name: digest for name, digest in v3_digests.items() if name not in allowed})
        self.assertEqual({name for name in v1_digests if v1_digests[name] != v3_digests[name]},
                         {"quality_report.json"})
        self.assertEqual(json.loads(v3_completed.stdout)["status"], "partial")

        audit = load(v3_output / "delivery_audit.json")
        self.assertTrue(audit["delivery_complete"])
        self.assertTrue(audit["record_only"])
        self.assertTrue(audit["contract_discovered"])
        self.assertTrue(audit["policy"]["changes_result_or_exit_status"] is False)
        self.assertTrue(audit["policy"]["repairs_or_imputes_values"] is False)
        self.assertEqual(audit["unresolved_contract_fields"], [])
        self.assertEqual(audit["missing_artifacts"], [])
        self.assertEqual(audit["errors"], [])
        self.assertEqual(len(audit["contract_fields"]), 8)
        self.assertTrue(all(row["present"] and row["resolved"] for row in audit["contract_fields"]))
        self.assertTrue(all(row["exists"] and len(row["sha256"]) == 64
                            for row in audit["artifacts"]))
        self.assertEqual(load(v3_output / "result.json")["status"], "partial")
        self.assertTrue(load(v3_output / "qa.json")["passed"])

    def test_missing_artifact_is_recorded_without_blocking_or_mutating_delivery(self):
        _, output = self.run_clean(ROOT, "negative_output")
        result_path = output / "result.json"
        qa_path = output / "qa.json"
        cleaned_path = output / "cleaned" / "aggregate.csv"
        before = {path: path.read_bytes() for path in (result_path, qa_path, cleaned_path)}
        (output / "quality_report.json").unlink()

        completed = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "delivery_audit.py"),
             "--input", str(self.input), "--output", str(output)],
            check=False, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        summary = json.loads(completed.stdout)
        self.assertFalse(summary["delivery_complete"])
        self.assertEqual(summary["missing_artifacts"], ["quality_report.json"])
        self.assertTrue(summary["record_only"])
        audit = load(output / "delivery_audit.json")
        self.assertFalse(audit["delivery_complete"])
        self.assertEqual(audit["missing_artifacts"], ["quality_report.json"])
        quality = next(row for row in audit["artifacts"] if row["path"] == "quality_report.json")
        self.assertFalse(quality["exists"])
        self.assertEqual(quality["error"], "missing_or_not_regular_file")
        for path, original in before.items():
            self.assertEqual(path.read_bytes(), original)
        self.assertFalse((output / "quality_report.json").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Positive/negative tests for contract-preserving runner-level failures."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT.parents[1] / "v3" / "submission"
EXAMPLE = ROOT / "examples" / "minimal_case"
REQUIRED_RESULT_KEYS = {
    "case_id", "status", "sources", "cleaned_data", "artifacts",
    "pending_human", "uncertainties", "errors", "unresolved_output_contract_fields",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest_tree(root):
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()}


class EarlyFailureContractTest(unittest.TestCase):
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

    def run_clean(self, skill, name, plan=None):
        output = self.root / name
        completed = subprocess.run(
            [sys.executable, "-B", str(skill / "scripts" / "clean.py"),
             "--input", str(self.input), "--work", str(self.root / (name + "_work")),
             "--output", str(output), "--plan", str(plan or self.root / "absent-plan.json")],
            check=False, capture_output=True, text=True)
        return completed, output

    def test_positive_early_failure_preserves_status_structure_and_audit_agreement(self):
        v3_completed, v3_output = self.run_clean(V3, "v3_early_failure")
        completed, output = self.run_clean(ROOT, "v4_early_failure")
        self.assertEqual(v3_completed.returncode, 1, v3_completed.stdout + v3_completed.stderr)
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        v3_result = load(v3_output / "result.json")
        result = load(output / "result.json")
        # Reproduce the v3 defect: its final null-fill loop overwrote contract status.
        self.assertIsNone(v3_result["status"])
        self.assertEqual(result["case_id"], "synthetic-revision2-demo")
        self.assertEqual(result["status"], "error")
        self.assertTrue(REQUIRED_RESULT_KEYS.issubset(result))
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["cleaned_data"], {})
        self.assertEqual(result["pending_human"], [])
        self.assertEqual(result["uncertainties"], ["Runner failed before completion."])
        self.assertIn("FileNotFoundError", result["errors"][0])
        contract = load(self.input / "case.json")["output_contract"]
        for field in contract:
            self.assertIn(field, result)
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["unresolved_output_contract_fields"], ["manual_review", "summary"])
        self.assertFalse((output / "cleaned").exists())

        audit = load(output / "delivery_audit.json")
        self.assertEqual(audit["run_status_observed"], "error")
        self.assertTrue(audit["record_only"])
        self.assertFalse(audit["delivery_complete"])
        self.assertEqual(audit["unresolved_contract_fields"],
                         result["unresolved_output_contract_fields"])
        status_row = next(row for row in audit["contract_fields"] if row["name"] == "status")
        self.assertTrue(status_row["present"] and status_row["resolved"])
        self.assertIn("quality_report.json", audit["missing_artifacts"])
        self.assertFalse((output / "quality_report.json").exists())

    def test_negative_early_failure_does_not_fabricate_unknown_values_and_is_deterministic(self):
        case_path = self.input / "case.json"
        case = load(case_path)
        case["output_contract"]["case_id"] = {"type": "string", "required": True}
        case["output_contract"]["mechanistic_conclusion"] = {"type": "string", "required": True}
        case_path.write_text(json.dumps(case, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        first_completed, first = self.run_clean(ROOT, "negative_a")
        second_completed, second = self.run_clean(ROOT, "negative_b")
        self.assertEqual(first_completed.returncode, 1, first_completed.stdout + first_completed.stderr)
        self.assertEqual(second_completed.returncode, 1, second_completed.stdout + second_completed.stderr)
        result = load(first / "result.json")
        self.assertEqual(result["case_id"], "synthetic-revision2-demo")
        self.assertEqual(result["status"], "error")
        self.assertIsNone(result["mechanistic_conclusion"])
        self.assertIn("mechanistic_conclusion", result["unresolved_output_contract_fields"])
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["cleaned_data"], {})
        self.assertFalse((first / "cleaned").exists())
        self.assertFalse((first / "quality_report.json").exists())
        audit = load(first / "delivery_audit.json")
        self.assertEqual(audit["unresolved_contract_fields"],
                         result["unresolved_output_contract_fields"])
        self.assertEqual(audit["run_status_observed"], "error")
        for name in ("result.json", "delivery_audit.json"):
            self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())

    def test_legal_run_is_byte_identical_to_v3(self):
        plan = self.input / "cleaning_workorder.json"
        v3_completed, v3_output = self.run_clean(V3, "legal_v3", plan)
        v4_completed, v4_output = self.run_clean(ROOT, "legal_v4", plan)
        self.assertEqual(v3_completed.returncode, 0, v3_completed.stdout + v3_completed.stderr)
        self.assertEqual(v4_completed.returncode, 0, v4_completed.stdout + v4_completed.stderr)
        self.assertEqual(v3_completed.stdout, v4_completed.stdout)
        v3_digests = digest_tree(v3_output)
        v4_digests = digest_tree(v4_output)
        allowed = {"quality_report.json", "delivery_audit.json"}
        self.assertEqual({name for name in v3_digests if v3_digests[name] != v4_digests[name]},
                         allowed)
        self.assertEqual({name: digest for name, digest in v3_digests.items() if name not in allowed},
                         {name: digest for name, digest in v4_digests.items() if name not in allowed})


if __name__ == "__main__":
    unittest.main(verbosity=2)

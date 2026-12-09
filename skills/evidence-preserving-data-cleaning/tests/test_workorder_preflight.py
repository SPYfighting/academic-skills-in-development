#!/usr/bin/env python3
"""Positive/negative tests for explicit workorder adaptation and preflight only."""
import copy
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
PREPARE = ROOT / "scripts" / "prepare_plan.py"
CLEAN = ROOT / "scripts" / "clean.py"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest_tree(root):
    return {path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()}


def explicit_from_native(native, technical_defaults=True):
    explicit = {
        "schema_version": "evidence-preserving-workorder/v1",
        "case_id": native["case_id"],
        "tables": [],
        "contract_values": copy.deepcopy(native.get("contract_values", {})),
        "artifacts": copy.deepcopy(native.get("artifacts", {})),
        "uncertainties": copy.deepcopy(native.get("uncertainties", [])),
    }
    for original in native["sources"]:
        source = copy.deepcopy(original)
        source["columns"] = source.pop("fields")
        source["duplicate_rules"] = source.pop("duplicates")
        if technical_defaults:
            for key in ("format", "encoding", "delimiter"):
                source.pop(key, None)
        explicit["tables"].append(source)
    return explicit


class WorkorderPreflightTest(unittest.TestCase):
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
        self.native = load(self.input / "cleaning_workorder.json")
        self.source_hash = hashlib.sha256((self.input / "data.csv").read_bytes()).hexdigest()

    def tearDown(self):
        self.temporary.cleanup()

    def run_command(self, script, *arguments):
        return subprocess.run([sys.executable, "-B", str(script), *map(str, arguments)],
                              check=False, capture_output=True, text=True)

    def prepare(self, workorder_name, output_name="adapter_error_output"):
        return self.run_command(
            PREPARE, "--input", self.input, "--workorder", self.input / workorder_name,
            "--work", self.work, "--output", self.root / output_name)

    def clean(self, plan, output_name):
        return self.run_command(
            CLEAN, "--input", self.input, "--work", self.work,
            "--output", self.root / output_name, "--plan", plan)

    def assert_contract_keys(self, result):
        for field in load(self.input / "case.json")["output_contract"]:
            self.assertIn(field, result)

    def test_explicit_adapter_is_equivalent_and_preserves_scientific_guards(self):
        explicit = explicit_from_native(self.native)
        write(self.input / "explicit.json", explicit)
        prepared = self.prepare("explicit.json")
        self.assertEqual(prepared.returncode, 0, prepared.stdout + prepared.stderr)
        plan = load(self.work / "cleaning_plan.json")
        report = load(self.work / "workorder_preflight.json")
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["mode"], "explicit-workorder")
        self.assertTrue(all(check["passed"] for check in report["checks"]))
        inventory = report["source_inventory"][0]
        self.assertEqual(
            {key: inventory[key] for key in
             ("fields", "sentinel_fields", "unit_fields", "qc_fields", "duplicate_rules")},
            {"fields": 5, "sentinel_fields": 1, "unit_fields": 1, "qc_fields": 1, "duplicate_rules": 1})
        self.assertEqual(plan["sources"][0]["fields"], self.native["sources"][0]["fields"])
        self.assertEqual(plan["sources"][0]["duplicates"], self.native["sources"][0]["duplicates"])
        self.assertEqual(plan["sources"][0]["encoding"], "utf-8-sig")
        self.assertEqual(plan["sources"][0]["delimiter"], ",")
        self.assertFalse(report["policy"]["scientific_defaults_inferred"])
        self.assertEqual(hashlib.sha256((self.input / "data.csv").read_bytes()).hexdigest(), self.source_hash)

        native_run = self.clean(self.input / "cleaning_workorder.json", "native_output")
        adapted_run = self.clean(self.work / "cleaning_plan.json", "adapted_output")
        self.assertEqual(native_run.returncode, 0, native_run.stdout + native_run.stderr)
        self.assertEqual(adapted_run.returncode, 0, adapted_run.stdout + adapted_run.stderr)
        native_digests = digest_tree(self.root / "native_output")
        adapted_digests = digest_tree(self.root / "adapted_output")
        self.assertEqual(native_digests, adapted_digests,
                         [name for name in native_digests if native_digests[name] != adapted_digests.get(name)])
        result = load(self.root / "adapted_output" / "result.json")
        self.assert_contract_keys(result)
        self.assertEqual(result["unresolved_output_contract_fields"], [])
        self.assertTrue(result["qa"]["passed"])
        with (self.root / "adapted_output" / "cleaned" / "aggregate.csv").open(
                encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([row["value"] for row in rows if row["sample_id"].casefold() == "s-08"], ["5", "6"])
        by_id = {row["sample_id"]: row for row in rows}
        self.assertEqual(by_id["S-02"]["value"], "")
        self.assertEqual(by_id["S-05"]["value"], "")
        self.assertEqual(by_id["S-07"]["value"], "0")
        actions = [event["action"] for event in load(self.root / "adapted_output" / "change_ledger.json")["events"]]
        self.assertIn("duplicate_conflict", actions)
        self.assertIn("unknown_unit_to_missing", actions)
        self.assertFalse(any("impute" in action or "interpolat" in action for action in actions))

    def test_misspelled_rule_key_blocks_before_any_cleaned_output(self):
        broken = copy.deepcopy(self.native)
        value = broken["sources"][0]["fields"]["value"]
        value["sentinel"] = value.pop("sentinels")
        write(self.input / "broken.json", broken)
        completed = self.clean(self.input / "broken.json", "blocked_output")
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        report = load(self.work / "execution_preflight.json")
        self.assertEqual(report["status"], "error")
        self.assertTrue(any("unknown key: sentinel" in error for error in report["errors"]))
        self.assertFalse((self.root / "blocked_output" / "cleaned").exists())
        result = load(self.root / "blocked_output" / "result.json")
        self.assertEqual(result["status"], "error")
        self.assert_contract_keys(result)
        self.assertEqual(hashlib.sha256((self.input / "data.csv").read_bytes()).hexdigest(), self.source_hash)

    def test_incomplete_unit_and_unknown_duplicate_key_are_negative_preflights(self):
        for label, mutate, expected in (
            ("unit", lambda plan: plan["sources"][0]["fields"]["value"]["unit"].pop("factors"),
             "factors must be a non-empty explicit object"),
            ("duplicate", lambda plan: plan["sources"][0]["duplicates"][0].__setitem__("keys", ["not_declared"]),
             "key is not an output field"),
            ("source_id", lambda plan: plan["sources"][0].__setitem__("id", ["not", "a", "string"]),
             "id and path must be nonblank strings"),
        ):
            with self.subTest(label=label):
                broken = copy.deepcopy(self.native)
                mutate(broken)
                path = self.input / (label + "_broken.json")
                write(path, broken)
                completed = self.clean(path, label + "_blocked")
                self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
                report = load(self.work / "execution_preflight.json")
                self.assertTrue(any(expected in error for error in report["errors"]), report["errors"])
                self.assertFalse((self.root / (label + "_blocked") / "cleaned").exists())

    def test_adapter_never_invents_omitted_scientific_rules(self):
        reduced = copy.deepcopy(self.native)
        source = reduced["sources"][0]
        value = source["fields"]["value"]
        for key in ("sentinels", "unit", "qc_by_key"):
            value.pop(key)
        source["fields"].pop("unit")
        source["duplicates"] = []
        explicit = explicit_from_native(reduced)
        write(self.input / "reduced.json", explicit)
        prepared = self.prepare("reduced.json")
        self.assertEqual(prepared.returncode, 0, prepared.stdout + prepared.stderr)
        plan = load(self.work / "cleaning_plan.json")
        adapted_value = plan["sources"][0]["fields"]["value"]
        self.assertNotIn("sentinels", adapted_value)
        self.assertNotIn("unit", adapted_value)
        self.assertNotIn("qc", adapted_value)
        self.assertNotIn("qc_by_key", adapted_value)
        self.assertEqual(plan["sources"][0]["duplicates"], [])
        inventory = load(self.work / "workorder_preflight.json")["source_inventory"][0]
        self.assertEqual(inventory["sentinel_fields"], 0)
        self.assertEqual(inventory["unit_fields"], 0)
        self.assertEqual(inventory["qc_fields"], 0)
        self.assertEqual(inventory["duplicate_rules"], 0)

    def test_unknown_contract_mapping_and_schema_are_rejected_with_contract_result(self):
        for label, workorder, expected in (
            ("contract", {**copy.deepcopy(self.native), "contract_values": {"cleaned_csv_typo": "x"}},
             "absent from original contract"),
            ("schema", {"schema_version": "unknown/v9"}, "unsupported workorder schema_version"),
        ):
            with self.subTest(label=label):
                write(self.input / (label + ".json"), workorder)
                output_name = label + "_adapter_error"
                prepared = self.prepare(label + ".json", output_name)
                self.assertEqual(prepared.returncode, 1, prepared.stdout + prepared.stderr)
                self.assertTrue(any(expected in error for error in load(self.work / "workorder_preflight.json")["errors"]))
                result = load(self.root / output_name / "result.json")
                self.assertEqual(result["status"], "error")
                self.assert_contract_keys(result)
                blocked_plan = load(self.work / "cleaning_plan.json")
                self.assertEqual(blocked_plan["sources"], [])
                blocked_run = self.clean(self.work / "cleaning_plan.json", label + "_stale_blocked")
                self.assertEqual(blocked_run.returncode, 1, blocked_run.stdout + blocked_run.stderr)
                self.assertFalse((self.root / (label + "_stale_blocked") / "cleaned").exists())

    def test_adaptation_and_adapted_execution_are_byte_deterministic(self):
        write(self.input / "explicit.json", explicit_from_native(self.native))
        first = self.prepare("explicit.json")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        first_plan = (self.work / "cleaning_plan.json").read_bytes()
        first_report = (self.work / "workorder_preflight.json").read_bytes()
        second = self.prepare("explicit.json")
        self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
        self.assertEqual(first_plan, (self.work / "cleaning_plan.json").read_bytes())
        self.assertEqual(first_report, (self.work / "workorder_preflight.json").read_bytes())
        for name in ("deterministic_a", "deterministic_b"):
            completed = self.clean(self.work / "cleaning_plan.json", name)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertEqual(digest_tree(self.root / "deterministic_a"), digest_tree(self.root / "deterministic_b"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

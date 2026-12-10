#!/usr/bin/env python3
"""Field-level issue summary, duplicate groups, and consistency self-check tests."""
import copy
import csv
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
sys.path.insert(0, str(ROOT / "scripts"))

from clean import Cleaner  # noqa: E402
from discover import find_contract  # noqa: E402

CATEGORIES = ("missing", "anomaly", "format_conversion", "duplicate_key_participation")
REQUIRED = {"event_count", "cell_count", "affected_rows", "event_ids",
            "actions", "reasons", "rules", "review_codes"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class FieldIssueTest(unittest.TestCase):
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

    def run_pipeline(self, name):
        work = self.root / (name + "_work")
        output = self.root / name
        discovery = subprocess.run(
            [sys.executable, "-B", str(DISCOVER), "--input", str(self.input), "--work", str(work)],
            check=False, capture_output=True, text=True)
        self.assertEqual(discovery.returncode, 0, discovery.stdout + discovery.stderr)
        completed = subprocess.run(
            [sys.executable, "-B", str(CLEAN), "--input", str(self.input), "--work", str(work),
             "--output", str(output), "--plan", str(self.input / "cleaning_workorder.json")],
            check=False, capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        return output

    def make_cleaner(self, name):
        plan = load(self.input / "cleaning_workorder.json")
        case = load(self.input / "case.json")
        found = find_contract(case)
        return Cleaner(self.input, self.root / (name + "_work"), self.root / name,
                       plan, case, found[0] if found else None)

    def test_issue_categories_are_complete_and_zero_filled(self):
        report = load(self.run_pipeline("output") / "quality_report.json")
        for source in report["sources"]:
            for column, field in source["fields"].items():
                summary = field["issue_summary"]
                self.assertTrue(set(CATEGORIES).issubset(summary), column)
                for category in CATEGORIES:
                    item = summary[category]
                    self.assertTrue(REQUIRED.issubset(item), column + "/" + category)
                    self.assertEqual(item["event_count"], len(item["event_ids"]))
                    self.assertEqual(item["event_ids"], sorted(item["event_ids"]))
                    self.assertEqual(item["affected_rows"], sorted(set(item["affected_rows"])))
                    self.assertEqual(item["actions"], sorted(item["actions"]))
        untouched = report["sources"][0]["fields"]["batch"]
        for category in CATEGORIES:
            self.assertEqual(untouched["issue_summary"][category]["event_count"], 0)
            self.assertEqual(untouched["issue_summary"][category]["cell_count"], 0)
            self.assertEqual(untouched["issue_summary"][category]["event_ids"], [])
            self.assertFalse(untouched["issue_summary"][category]["affected_rows"])
        groups = report["sources"][0]["duplicate_groups"]
        self.assertEqual(groups["group_count"], 2)
        by_key = {tuple(group["key"]): group for group in groups["groups"]}
        self.assertEqual(by_key[("s-01", "glucose")]["rows"], [2, 3])
        self.assertEqual(by_key[("s-01", "glucose")]["kept"], [2])
        self.assertEqual(by_key[("s-01", "glucose")]["dropped"], [3])
        self.assertFalse(by_key[("s-01", "glucose")]["conflict"])
        self.assertEqual(by_key[("s-08", "glucose")]["rows"], [10, 11])
        self.assertTrue(by_key[("s-08", "glucose")]["conflict"])
        self.assertEqual(report["consistency"]["status"], "ok")
        self.assertFalse(report["consistency"]["blocking"])

    def test_composite_action_is_split_and_counted_once(self):
        data = self.root / "composite_input"
        data.mkdir()
        with (data / "data.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["sample", "value_raw", "unit_raw"])
            writer.writerow(["C1", "1,2", "mmol\u202f/L"])
        plan = {
            "case_id": "composite-demo",
            "sources": [{
                "id": "t", "path": "data.csv", "format": "csv", "delimiter": ",",
                "fields": {
                    "sample": {"source_column": "sample", "type": "string", "semantic": "id"},
                    "value": {
                        "source_column": "value_raw", "type": "decimal", "semantic": "value",
                        "encoding_map": {"1,2": "1.2"},
                        "unit": {"source_column": "unit_raw", "output_column": "unit",
                                 "target": "mg/dL", "factors": {"mmol/L": "18"},
                                 "aliases": {"mmol\u202f/L": "mmol/L"}},
                    },
                    "unit": {"source_column": "unit_raw", "type": "unit", "semantic": "unit"},
                },
            }],
        }
        cleaner = Cleaner(data, self.root / "composite_work", self.root / "composite_out",
                          plan, {}, None)
        cleaner.process_source(plan["sources"][0])
        report = cleaner.compute_quality()
        value_field = report["sources"][0]["fields"]["value"]
        composite = value_field["issue_summary"]["format_conversion"]
        self.assertEqual(composite["event_count"], 1)
        self.assertEqual(composite["cell_count"], 1)
        self.assertEqual(composite["actions"], ["encoding_normalized", "unit_converted"])
        self.assertEqual(len(composite["event_ids"]), 1)
        unit_field = report["sources"][0]["fields"]["unit"]
        self.assertEqual(unit_field["issue_summary"]["format_conversion"]["event_count"], 0)
        self.assertEqual(unit_field["issue_summary"]["format_conversion"]["consequence_event_count"], 2)
        ledger = cleaner.ledger
        self.assertEqual(sorted(event["action"] for event in ledger),
                         ["encoding_normalized+unit_converted", "unit_converted",
                          "unit_encoding_normalized"])
        primary = sum(item["event_count"] for field in report["sources"][0]["fields"].values()
                      for category, item in field["issue_summary"].items()
                      if category == "format_conversion")
        consequence = sum(item["consequence_event_count"]
                          for field in report["sources"][0]["fields"].values()
                          for category, item in field["issue_summary"].items()
                          if category == "format_conversion")
        self.assertEqual(primary, 1)
        self.assertEqual(primary + consequence, 3)

    def test_missing_companions_do_not_double_count(self):
        report = load(self.run_pipeline("output") / "quality_report.json")
        value = report["sources"][0]["fields"]["value"]
        missing = value["issue_summary"]["missing"]
        self.assertEqual(missing["event_count"], 4)
        self.assertEqual(missing["cell_count"], 4)
        self.assertEqual(missing["affected_rows"], [4, 5, 7, 8])
        self.assertEqual(missing["consequence_event_count"], 0)
        self.assertEqual(value["blank_fraction"], "0.4")
        self.assertFalse(value["blank_fraction_is_missingness_rate"])
        self.assertIn("not_detected", missing["reasons"])
        unit = report["sources"][0]["fields"]["unit"]
        self.assertEqual(unit["issue_summary"]["missing"]["event_count"], 0)
        self.assertEqual(unit["issue_summary"]["missing"]["consequence_event_count"], 4)
        primary_missing = sum(field["issue_summary"]["missing"]["event_count"]
                              for field in report["sources"][0]["fields"].values())
        consequence_missing = sum(field["issue_summary"]["missing"]["consequence_event_count"]
                                  for field in report["sources"][0]["fields"].values())
        self.assertEqual(primary_missing, 4)
        self.assertEqual(consequence_missing, 4)

    def test_affected_rows_match_the_ledger(self):
        output = self.run_pipeline("output")
        report = load(output / "quality_report.json")
        ledger = {event["event_id"]: event for event in load(output / "change_ledger.json")["events"]}
        for source in report["sources"]:
            for column, field in source["fields"].items():
                for category, item in field["issue_summary"].items():
                    events = [ledger[event_id] for event_id in item["event_ids"]]
                    self.assertEqual(len(events), item["event_count"], column + "/" + category)
                    self.assertEqual(sorted({event["row_number"] for event in events}),
                                     item["affected_rows"], column + "/" + category)
                    self.assertEqual(len({(event["row_number"], event["column"])
                                          for event in events}), item["cell_count"])

    def test_report_table_mismatch_is_detected_without_blocking(self):
        cleaner = self.make_cleaner("mismatch")
        plan = load(self.input / "cleaning_workorder.json")
        cleaner.process_source(plan["sources"][0])
        report = cleaner.compute_quality()
        self.assertEqual(report["consistency"]["status"], "ok")
        tampered = copy.deepcopy(report)
        field = tampered["sources"][0]["fields"]["value"]
        self.assertGreater(field["output_blank"], 0)
        field["output_blank"] -= 1
        checked = cleaner.quality_consistency_verifier(tampered)
        self.assertEqual(checked["status"], "warning")
        self.assertFalse(checked["blocking"])
        self.assertTrue(any("output_blank" in warning for warning in checked["warnings"]))

    def test_consistency_exception_degrades_to_warning_without_changing_status(self):
        normal = self.make_cleaner("normal")
        normal_result = normal.execute()
        failing = self.make_cleaner("failing")
        failing.quality_consistency_verifier = lambda report: (_ for _ in ()).throw(
            RuntimeError("synthetic self-check failure"))
        result = failing.execute()
        self.assertEqual(normal_result["status"], "partial")
        self.assertEqual(result["status"], normal_result["status"])
        self.assertTrue(result["qa"]["passed"])
        report = load(self.root / "failing" / "quality_report.json")
        self.assertEqual(report["consistency"]["status"], "warning")
        self.assertFalse(report["consistency"]["blocking"])
        self.assertTrue(any("synthetic self-check failure" in warning
                            for warning in report["consistency"]["warnings"]))
        self.assertEqual(load(self.root / "failing" / "result.json")["status"], "partial")

    def test_unknown_action_goes_to_uncategorized_with_warning(self):
        cleaner = self.make_cleaner("unknown")
        plan = load(self.input / "cleaning_workorder.json")
        cleaner.process_source(plan["sources"][0])
        cleaner.event("aggregate", 2, "value", "5.0", "mystery_transform", "5.0",
                      "test.unknown", "synthetic unknown action")
        report = cleaner.compute_quality()
        item = report["sources"][0]["fields"]["value"]["issue_summary"]["uncategorized"]
        self.assertEqual(item["event_count"], 1)
        self.assertEqual(item["actions"], ["mystery_transform"])
        self.assertEqual(report["consistency"]["status"], "warning")
        self.assertFalse(report["consistency"]["blocking"])
        failed = [check["name"] for check in report["consistency"]["checks"]
                  if not check["passed"]]
        self.assertIn("actions_recognized", failed)

    def test_quality_report_is_byte_deterministic(self):
        first = self.run_pipeline("output_a") / "quality_report.json"
        second = self.run_pipeline("output_b") / "quality_report.json"
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_no_source_value_is_imputed(self):
        output = self.run_pipeline("output")
        with (output / "cleaned" / "aggregate.csv").open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        by_id = {row["sample_id"].casefold(): row for row in rows}
        for sample in ("s-02", "s-05", "s-06"):
            self.assertEqual(by_id[sample]["value"], "")
        actions = [event["action"] for event in load(output / "change_ledger.json")["events"]]
        self.assertFalse(any("impute" in action or "interpolat" in action for action in actions))
        report = load(output / "quality_report.json")
        self.assertFalse(report["policy"]["missing_or_invalid_values_imputed"])
        self.assertEqual(report["totals"]["ledger_events"], len(actions))


if __name__ == "__main__":
    unittest.main(verbosity=2)

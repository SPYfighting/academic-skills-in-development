#!/usr/bin/env python3
import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "clean.py"
SPEC = importlib.util.spec_from_file_location("traceable_cleaner", MODULE_PATH)
cleaner = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = cleaner
SPEC.loader.exec_module(cleaner)


class NumericAndUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = cleaner.load_rules([ROOT / "rules" / "default.v1.json"])

    def test_magnitude_interval_and_precision(self):
        magnitude = cleaner.parse_number("1.20×10^3", set())
        self.assertEqual(cleaner.fmt(magnitude.value), "1200")
        self.assertEqual(magnitude.precision["value_significant_figures"], 3)
        interval = cleaner.parse_number("2.10–2.30", set())
        self.assertEqual((cleaner.fmt(interval.lower), cleaner.fmt(interval.upper)), ("2.1", "2.3"))
        self.assertEqual(interval.precision["lower_significant_figures"], 3)
        ambiguous = cleaner.parse_number("1,23", set())
        self.assertEqual(ambiguous.kind, "invalid")

    def test_compound_units_and_affine_temperature(self):
        source = cleaner.parse_unit("mg mL^-1", self.rules["units"])
        target = cleaner.parse_unit("g/L", self.rules["units"])
        number = cleaner.parse_number("1.20", set())
        converted, formula, factor = cleaner.convert_number(number, source, target)
        self.assertEqual(cleaner.fmt(converted["value"]), "1.2")
        self.assertEqual(cleaner.fmt(factor), "1")
        self.assertIn("target = raw", formula)
        celsius = cleaner.parse_unit("°C", self.rules["units"])
        kelvin = cleaner.parse_unit("K", self.rules["units"])
        converted, _, _ = cleaner.convert_number(cleaner.parse_number("25", set()), celsius, kelvin)
        self.assertEqual(cleaner.fmt(converted["value"]), "298.15")

    def test_unknown_and_incompatible_units_never_produce_values(self):
        with self.assertRaises(cleaner.CleanError):
            cleaner.parse_unit("flurble", self.rules["units"])
        length = cleaner.parse_unit("m", self.rules["units"])
        mass = cleaner.parse_unit("g", self.rules["units"])
        with self.assertRaises(cleaner.CleanError):
            cleaner.convert_number(cleaner.parse_number("1", set()), length, mass)


class EndToEndTests(unittest.TestCase):
    def run_synthetic(self, output):
        command = [sys.executable, str(MODULE_PATH), "--case-dir", str(ROOT / "examples" / "synthetic_case"),
                   "--rules", str(ROOT / "examples" / "synthetic_case" / "case_rules.json"), "--output", str(output)]
        completed = subprocess.run(command, text=True, capture_output=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        return json.loads((output / "result.json").read_text(encoding="utf-8"))

    def test_representative_case_and_duplicate_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_synthetic(Path(tmp))
            self.assertTrue(result["contract_validation"]["valid"])
            self.assertEqual(result["status"], "partial")
            self.assertEqual(result["statistics"]["input_rows"], 11)
            self.assertEqual(result["statistics"]["converted_rows"], 9)
            self.assertEqual(result["statistics"]["unknown_unit_rows"], 1)
            self.assertEqual(result["statistics"]["confirmed_duplicate_rows_excluded"], 1)
            self.assertEqual(result["statistics"]["conflict_rows"], 2)
            rows = {row["input_row_id"]: row for row in result["records"]}
            self.assertEqual(rows["s01"]["value"], "1.2")
            self.assertEqual(rows["s01"]["display"]["value"], "1.20")
            self.assertEqual(rows["s02"]["value"], "1.2")
            self.assertEqual((rows["s03"]["lower"], rows["s03"]["upper"]), ("0.0021", "0.0023"))
            self.assertEqual((rows["s03"]["display"]["lower"], rows["s03"]["display"]["upper"]), ("0.00210", "0.00230"))
            self.assertEqual(rows["s05"]["duplicate_status"], "confirmed_duplicate")
            self.assertFalse(rows["s05"]["analysis_ready"])
            self.assertTrue(rows["s06"]["analysis_ready"])
            self.assertTrue(rows["s07"]["analysis_ready"])
            self.assertEqual(rows["s06"]["duplicate_group"], "")
            self.assertEqual(rows["s07"]["duplicate_group"], "")
            self.assertEqual(rows["s08"]["value"], "")
            self.assertEqual(rows["s08"]["issues"][0]["code"], "unknown_unit")
            self.assertTrue(rows["s09"]["conflict_group"])
            self.assertTrue(rows["s10"]["conflict_group"])
            self.assertEqual(rows["s11"]["value"], "")
            self.assertEqual(rows["s11"]["conversion_formula"], "")
            self.assertEqual(rows["s04"]["raw_value"], "0.500 g/L")
            self.assertEqual(rows["s04"]["precision"]["value_significant_figures"], 3)
            self.assertTrue(all(change["source"]["json_path"] for change in result["change_records"]))

    def test_byte_determinism(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.run_synthetic(Path(a))
            self.run_synthetic(Path(b))
            names = ["cleaned.csv", "analysis_ready.csv", "changes.csv", "review.csv", "unmapped_fields.csv", "result.json"]
            for name in names:
                self.assertEqual((Path(a) / name).read_bytes(), (Path(b) / name).read_bytes(), name)

    def test_discovers_case_task_schema_and_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "case.json").write_text(json.dumps({"case_id": "csv-discovery", "records_file": "records.csv"}), encoding="utf-8")
            (root / "task.md").write_text("Normalize the explicitly supplied value column.", encoding="utf-8")
            (root / "schema.json").write_text(json.dumps({"type": "object", "required": ["case_id", "records"],
                "properties": {"case_id": {"type": "string"}, "records": {"type": "array"}}}), encoding="utf-8")
            (root / "records.csv").write_text("row_id,record_id,material,property,value,unit,target_unit,evidence\nc1,rec1,NaCl,density,2.165,g/cm^3,g/cm^3,\"line one\nline two\"\n", encoding="utf-8")
            completed = subprocess.run([sys.executable, str(MODULE_PATH), "--case-dir", str(root), "--output", str(root / "out")], text=True, capture_output=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            result = json.loads((root / "out" / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["case_id"], "csv-discovery")
            self.assertEqual(result["records"][0]["value"], "2.165")
            self.assertEqual(result["records"][0]["raw"]["evidence"], "line one\nline two")
            self.assertEqual(result["records"][0]["source"]["row_number"], 3)
            self.assertTrue(result["input_provenance"]["task_sha256"])
            self.assertTrue(result["input_provenance"]["schema_sha256"])

    def test_empty_input_is_honest_partial_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "case.json").write_text('{"case_id":"empty"}', encoding="utf-8")
            completed = subprocess.run([sys.executable, str(MODULE_PATH), "--case-dir", str(root), "--output", str(root / "out")], text=True, capture_output=True, check=False)
            self.assertEqual(completed.returncode, 2)
            result = json.loads((root / "out" / "result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "unable_to_determine")
            self.assertEqual(result["records"], [])
            self.assertEqual(result["statistics"]["input_rows"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

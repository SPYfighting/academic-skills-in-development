import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PipelineSmokeTest(unittest.TestCase):
    def test_example_end_to_end(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            inp = tmp / "input"
            shutil.copytree(ROOT / "examples" / "minimal_case", inp)
            work, out = tmp / "work", tmp / "output"
            commands = [
                [sys.executable, "-B", str(ROOT / "scripts" / "discover.py"), "--input", str(inp), "--work", str(work)],
                [sys.executable, "-B", str(ROOT / "scripts" / "run.py"), "--input", str(inp), "--work", str(work),
                 "--output", str(out), "--plan", str(inp / "analysis_plan.json")],
                [sys.executable, "-B", str(ROOT / "scripts" / "validate.py"), "--input", str(inp), "--work", str(work),
                 "--output", str(out), "--plan", str(inp / "analysis_plan.json")],
            ]
            for cmd in commands:
                proc = subprocess.run(cmd, text=True, capture_output=True)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            result = json.loads((out / "result.json").read_text())
            qa = json.loads((out / "qa.json").read_text())
            self.assertEqual(result["status"], "completed")
            self.assertEqual(result["contract_gaps"], [])
            self.assertEqual(qa["status"], "passed")
            self.assertTrue((out / "cleaned" / "main.csv").is_file())
            self.assertTrue((out / "figures" / "measurement_by_condition.png").is_file())
            self.assertTrue((out / "figures" / "measurement_by_condition.svg").is_file())
            self.assertTrue((out / "report.md").is_file())


if __name__ == "__main__":
    unittest.main()

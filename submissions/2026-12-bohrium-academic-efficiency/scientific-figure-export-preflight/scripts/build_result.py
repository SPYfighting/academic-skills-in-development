#!/usr/bin/env python3
"""Merge the real preflight into a case-compliant result.json."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from contract import field_value, get_case_id, get_output_contract, load_json, required_result_fields, write_json


def parse_overrides(items):
    out = {}
    for item in items:
        key, separator, raw = item.partition("=")
        if not separator or not key:
            raise ValueError("--field must be KEY=JSON_VALUE")
        try:
            out[key] = json.loads(raw)
        except json.JSONDecodeError:
            out[key] = raw
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--field", action="append", default=[])
    parser.add_argument("--limitation", action="append", default=[])
    args = parser.parse_args(argv)
    case = load_json(args.case)
    output_dir = Path(args.output_dir)
    preflight_path = output_dir / "preflight.json"
    preflight = load_json(preflight_path) if preflight_path.is_file() else {"all_pass": False, "metrics": [], "limitations": ["preflight.json missing"]}
    overrides = parse_overrides(args.field)
    limitations = list(args.limitation) + list(preflight.get("limitations", []))
    status = "success" if preflight.get("all_pass") and not limitations else "partial"
    result = {
        "case_id": get_case_id(case), "status": status,
        "output_file": preflight.get("file"), "outputs": [preflight.get("file"), "preflight.json", "result.json"],
        "preflight": "preflight.json", "all_pass": bool(preflight.get("all_pass")),
        "limitations": limitations,
    }
    missing = []
    for field in required_result_fields(get_output_contract(case)):
        _, present = field_value(result, field)
        if not present:
            if field in overrides:
                result[field] = overrides[field]
            else:
                missing.append(field)
    if missing:
        limitations.append("Unrecognized mandatory result fields require --field values: " + ", ".join(missing))
        result["limitations"] = limitations
        result["status"] = "partial"
    result.update(overrides)
    write_json(output_dir / "result.json", result)
    print(json.dumps({"ok": True, "status": result["status"], "all_pass": result["all_pass"],
                      "missing_fields": missing, "result": str(output_dir / "result.json")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

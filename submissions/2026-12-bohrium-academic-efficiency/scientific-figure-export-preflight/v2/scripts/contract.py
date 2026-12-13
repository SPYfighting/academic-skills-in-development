#!/usr/bin/env python3
"""Small dependency-free helpers for case ids and dynamic output contracts."""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_key(value, names, depth=0):
    if depth > 12:
        return None
    if isinstance(value, dict):
        for key, item in value.items():
            if key in names and item not in (None, "", [], {}):
                return item
        for item in value.values():
            found = find_key(item, names, depth + 1)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = find_key(item, names, depth + 1)
            if found is not None:
                return found
    return None


def get_case_id(case):
    found = find_key(case, {"case_id", "caseId"})
    return str(found) if isinstance(found, (str, int)) and str(found) else "unknown-case"


def get_output_contract(case):
    found = find_key(case, {"output_contract", "outputContract"})
    return found if found is not None else {}


def _collect_fields(value, out):
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, list):
        for item in value:
            _collect_fields(item, out)
    elif isinstance(value, dict):
        if "name" in value and value.get("required", True) is not False:
            _collect_fields(value["name"], out)
        else:
            for key, required in value.items():
                if isinstance(required, bool) and required:
                    out.append(key)
                elif isinstance(required, dict) and required.get("required", True) is not False:
                    out.append(key)


def required_result_fields(contract):
    out = ["case_id"]
    if not isinstance(contract, dict):
        return out
    for key in ("required_result_fields", "result_fields", "required_fields"):
        if key in contract:
            _collect_fields(contract[key], out)
    for key in ("result", "result_json"):
        nested = contract.get(key)
        if isinstance(nested, dict):
            for field_key in ("required_fields", "fields"):
                if field_key in nested:
                    _collect_fields(nested[field_key], out)
    return list(dict.fromkeys(out))


def field_value(data, dotted):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None, False
        value = value[part]
    return value, True

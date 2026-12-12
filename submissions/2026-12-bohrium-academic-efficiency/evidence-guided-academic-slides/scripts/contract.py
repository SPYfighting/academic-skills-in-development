#!/usr/bin/env python3
"""Dependency-free case and output-contract helpers for the PPT Skill."""
from __future__ import annotations

import json
from pathlib import Path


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


def _schema_specs(schema, prefix="", parent_required=True):
    """Traverse JSON Schema object properties without flattening away requiredness."""
    properties = schema.get("properties", {})
    required_value = schema.get("required", [])
    required_names = set(required_value) if isinstance(required_value, list) else set()
    for key, value in properties.items():
        path = (prefix + "." + str(key)).strip(".")
        required = parent_required and key in required_names
        if isinstance(value, dict) and isinstance(value.get("properties"), dict) and value["properties"]:
            yield from _schema_specs(value, path, required)
        else:
            spec = value if isinstance(value, dict) else {}
            yield path, {"required": required, "default": spec.get("default"), "type": spec.get("type")}


def _collect_specs(value, out):
    if isinstance(value, str):
        out[value] = {"required": True}
    elif isinstance(value, list):
        for item in value:
            _collect_specs(item, out)
    elif isinstance(value, dict):
        if isinstance(value.get("properties"), dict):
            for path, spec in _schema_specs(value):
                out[path] = spec
        elif "name" in value:
            if value.get("required", True) is not False:
                out[str(value["name"])] = {"required": True, "default": value.get("default"), "type": value.get("type")}
        else:
            for key, spec in value.items():
                if isinstance(spec, bool):
                    if spec:
                        out[str(key)] = {"required": True}
                elif isinstance(spec, dict):
                    out[str(key)] = {"required": spec.get("required", True) is not False,
                                     "default": spec.get("default"), "type": spec.get("type")}


def result_field_specs(contract):
    specs = {"case_id": {"required": True, "default": None, "type": None}}
    if isinstance(contract, list):
        _collect_specs(contract, specs)
        return specs
    if not isinstance(contract, dict):
        return specs
    if isinstance(contract.get("properties"), dict):
        _collect_specs(contract, specs)
        return specs
    wrapper_keys = ("required_result_fields", "result_fields", "required_fields", "fields", "result", "result_json")
    for key in ("required_result_fields", "result_fields", "required_fields", "fields"):
        if key in contract:
            _collect_specs(contract[key], specs)
    for key in ("result", "result_json"):
        nested = contract.get(key)
        if isinstance(nested, dict):
            if isinstance(nested.get("properties"), dict):
                _collect_specs(nested, specs)
            for field_key in ("required_fields", "fields"):
                if field_key in nested:
                    _collect_specs(nested[field_key], specs)
    for key, value in contract.items():
        if key in wrapper_keys:
            continue
        if isinstance(value, dict) and any(item in value for item in ("required", "default", "type")):
            specs[str(key)] = {"required": value.get("required", True) is not False,
                               "default": value.get("default"), "type": value.get("type")}
    return specs


def required_result_fields(contract):
    specs = result_field_specs(contract)
    return [name for name, spec in specs.items() if spec.get("required", True)]


def field_value(data, dotted):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None, False
        value = value[part]
    return value, True

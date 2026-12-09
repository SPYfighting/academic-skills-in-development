#!/usr/bin/env python3
"""Shared, dependency-free case-contract helpers."""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath


class ContractError(ValueError):
    pass


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_key(value, names, depth=0):
    """Find a named field breadth-first enough for ordinary case wrappers."""
    if depth > 10:
        return None
    if isinstance(value, dict):
        for key, item in value.items():
            if key in names and item not in (None, ""):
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
    if isinstance(case, dict):
        for key in ("case_id", "caseId"):
            value = case.get(key)
            if isinstance(value, (str, int)) and str(value):
                return str(value)
        found = find_key(case, {"case_id", "caseId"})
        if isinstance(found, (str, int)):
            return str(found)
    return "unknown-case"


def get_output_contract(case):
    found = find_key(case, {"output_contract", "outputContract"}) if isinstance(case, dict) else None
    return found if found is not None else {}


def _path_string(value):
    if not isinstance(value, str) or not value.strip():
        return None
    value = value.strip().replace("\\", "/")
    if value.startswith("/app/output/"):
        value = value[len("/app/output/"):]
    elif value == "/app/output":
        return None
    elif value.startswith("/"):
        raise ContractError("artifact path must be under /app/output: " + value)
    pure = PurePosixPath(value)
    if ".." in pure.parts or not pure.parts:
        raise ContractError("unsafe artifact path: " + value)
    return str(pure)


def _collect_artifacts(value, out):
    if isinstance(value, str):
        path = _path_string(value)
        if path:
            out.append(path)
    elif isinstance(value, list):
        for item in value:
            _collect_artifacts(item, out)
    elif isinstance(value, dict):
        if value.get("required") is False:
            return
        found = False
        for key in ("path", "file", "filename", "svg", "png"):
            if key in value:
                found = True
                _collect_artifacts(value[key], out)
        if found:
            return
        # Also accept {"figure.svg": {"type": "image/svg+xml"}} maps.
        for key, item in value.items():
            if isinstance(key, str) and ("/" in key or "." in PurePosixPath(key).name):
                _collect_artifacts(key, out)
            elif isinstance(item, (dict, list)):
                _collect_artifacts(item, out)


def required_artifacts(contract):
    out = []
    if isinstance(contract, list):
        _collect_artifacts(contract, out)
    elif isinstance(contract, dict):
        for key in ("required_files", "artifacts", "files", "outputs"):
            if key in contract:
                _collect_artifacts(contract[key], out)
        # Common figure-centric spelling: {"figures":[{"svg":...,"png":...}]}.
        if "figures" in contract:
            _collect_artifacts(contract["figures"], out)
    return sorted(dict.fromkeys(out))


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
                if isinstance(required, bool):
                    if required:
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


def output_path(output_dir, relative):
    relative = _path_string(relative)
    if relative is None:
        raise ContractError("empty output path")
    root = Path(output_dir).resolve()
    path = (root / relative).resolve()
    if path != root and root not in path.parents:
        raise ContractError("path escapes output directory: " + relative)
    return path


def field_value(data, dotted):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None, False
        value = value[part]
    return value, True

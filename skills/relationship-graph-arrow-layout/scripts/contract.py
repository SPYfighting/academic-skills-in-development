#!/usr/bin/env python3
"""Dependency-free helpers for case discovery and output-contract handling."""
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
    found = find_key(case, {"case_id", "caseId", "id"})
    if isinstance(found, (str, int)) and str(found):
        return str(found)
    return "unknown-case"


def get_output_contract(case):
    found = find_key(case, {"output_contract", "outputContract"})
    return found if found is not None else {}


def _safe_relative(value):
    if not isinstance(value, str) or not value.strip():
        raise ContractError("artifact path must be a non-empty string")
    value = value.strip().replace("\\", "/")
    if value.startswith("/app/output/"):
        value = value[len("/app/output/"):]
    elif value == "/app/output":
        raise ContractError("artifact path names the output directory, not a file")
    elif value.startswith("/"):
        raise ContractError("artifact path must be under /app/output: " + value)
    pure = PurePosixPath(value)
    if ".." in pure.parts or not pure.parts:
        raise ContractError("unsafe artifact path: " + value)
    return str(pure)


def _looks_like_path(value):
    if not isinstance(value, str) or not value.strip():
        return False
    value = value.strip().replace("\\", "/")
    return "/" in value or bool(PurePosixPath(value).suffix) or value == "LICENSE"


def _collect_artifacts(value, out, allow_bare=False):
    if isinstance(value, str):
        if allow_bare or _looks_like_path(value):
            out.append(_safe_relative(value))
    elif isinstance(value, list):
        for item in value:
            _collect_artifacts(item, out, allow_bare)
    elif isinstance(value, dict):
        if value.get("required") is False:
            return
        found = False
        for key in ("path", "file", "filename", "image", "png", "svg"):
            if key in value:
                found = True
                _collect_artifacts(value[key], out, True)
        if found:
            return
        for key, item in value.items():
            if isinstance(key, str) and _looks_like_path(key):
                _collect_artifacts(key, out, True)
            elif isinstance(item, (dict, list)):
                _collect_artifacts(item, out, allow_bare)


def required_artifacts(contract):
    out = []
    if isinstance(contract, list):
        _collect_artifacts(contract, out)
    elif isinstance(contract, dict):
        for key in ("required_files", "artifacts", "files"):
            if key in contract:
                _collect_artifacts(contract[key], out, allow_bare=(key == "required_files"))
        if "outputs" in contract:
            _collect_artifacts(contract["outputs"], out, allow_bare=False)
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
    if "outputs" in contract:
        def collect_non_paths(value):
            if isinstance(value, str):
                if not _looks_like_path(value):
                    out.append(value)
            elif isinstance(value, list):
                for item in value:
                    collect_non_paths(item)
            elif isinstance(value, dict):
                for item in value.values():
                    collect_non_paths(item)
        collect_non_paths(contract["outputs"])
    return list(dict.fromkeys(out))


def output_path(output_dir, relative):
    relative = _safe_relative(relative)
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

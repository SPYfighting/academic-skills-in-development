#!/usr/bin/env python3
"""Standard-library helpers for case contracts and safe output paths."""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath


class ContractError(ValueError):
    """The case contract or a requested override is unsafe or malformed."""


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_key(value, names, depth=0):
    """Find the first non-empty named value without assuming one case wrapper."""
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


def case_id(case):
    value = find_key(case, {"case_id", "caseId", "id"})
    return str(value) if isinstance(value, (str, int)) and str(value) else "unknown-case"


def output_contract(case):
    value = find_key(case, {"output_contract", "outputContract"})
    return value if value is not None else {}


def safe_relative(value):
    if not isinstance(value, str) or not value.strip():
        raise ContractError("artifact path must be a non-empty string")
    value = value.strip().replace("\\", "/")
    if value.startswith("/app/output/"):
        value = value[len("/app/output/"):]
    elif value == "/app/output" or value.startswith("/"):
        raise ContractError("artifact path must be a file below /app/output")
    pure = PurePosixPath(value)
    if not pure.parts or ".." in pure.parts:
        raise ContractError("unsafe artifact path")
    return str(pure)


def output_path(output_dir, relative):
    relative = safe_relative(relative)
    root = Path(output_dir).resolve()
    path = (root / relative).resolve()
    if path != root and root not in path.parents:
        raise ContractError("path escapes output directory")
    return path


def looks_like_path(value):
    if not isinstance(value, str) or not value.strip():
        return False
    value = value.strip().replace("\\", "/")
    return "/" in value or bool(PurePosixPath(value).suffix) or value == "LICENSE"


def _collect_artifacts(value, out, allow_bare=False):
    if isinstance(value, str):
        if allow_bare or looks_like_path(value):
            out.append(safe_relative(value))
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
            if isinstance(key, str) and looks_like_path(key):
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
        for key in ("outputs", "figures"):
            if key in contract:
                _collect_artifacts(contract[key], out)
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
            if isinstance(value, str) and not looks_like_path(value):
                out.append(value)
            elif isinstance(value, list):
                for item in value:
                    collect_non_paths(item)
            elif isinstance(value, dict):
                for item in value.values():
                    collect_non_paths(item)
        collect_non_paths(contract["outputs"])
    return list(dict.fromkeys(out))


def get_field(data, dotted):
    value = data
    for part in dotted.split("."):
        if not part or not isinstance(value, dict) or part not in value:
            return None, False
        value = value[part]
    return value, True


def set_field(data, dotted, value, protected_roots=()):
    parts = dotted.split(".")
    if not all(parts) or parts[0] in protected_roots:
        raise ContractError("field is empty, malformed, or authoritative: " + dotted)
    cursor = data
    for part in parts[:-1]:
        if part not in cursor:
            cursor[part] = {}
        if not isinstance(cursor[part], dict):
            raise ContractError("field conflicts with a scalar: " + dotted)
        cursor = cursor[part]
    if parts[-1] in cursor and isinstance(cursor[parts[-1]], dict) and not isinstance(value, dict):
        raise ContractError("field conflicts with an object: " + dotted)
    cursor[parts[-1]] = value


def parse_override(text):
    if "=" not in text:
        raise ContractError("field override must be name=JSON")
    name, raw = text.split("=", 1)
    if not name.strip():
        raise ContractError("field override has an empty name")
    try:
        return name.strip(), json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ContractError("field override is not valid JSON: " + name.strip()) from exc

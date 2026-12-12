#!/usr/bin/env python3
"""Dependency-free, fail-closed case/output-contract helpers."""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath


class ContractError(ValueError):
    pass


def load_json(path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ContractError("JSON root must be an object: " + str(path))
    return value


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def deep_find(value, names, depth=0):
    if depth > 12:
        return None
    if isinstance(value, dict):
        for key, item in value.items():
            if key in names and item not in (None, "", [], {}):
                return item
        for item in value.values():
            found = deep_find(item, names, depth + 1)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = deep_find(item, names, depth + 1)
            if found is not None:
                return found
    return None


def case_id(case):
    value = deep_find(case, {"case_id", "caseId"})
    if not isinstance(value, (str, int)) or not str(value):
        raise ContractError("case_id is required")
    return str(value)


def output_contract(case):
    value = deep_find(case, {"output_contract", "outputContract"})
    return value if isinstance(value, (dict, list)) else {}


def safe_relative(value):
    if not isinstance(value, str) or not value.strip():
        raise ContractError("artifact path must be a non-empty string")
    value = value.strip().replace("\\", "/")
    if value.startswith("/app/output/"):
        value = value[12:]
    if value.startswith("/") or value == "/app/output":
        raise ContractError("artifact path must be relative to /app/output")
    pure = PurePosixPath(value)
    if not pure.parts or ".." in pure.parts or "." in pure.parts:
        raise ContractError("unsafe artifact path: " + value)
    return str(pure)


def output_path(root, relative):
    root = Path(root).resolve()
    path = (root / safe_relative(relative)).resolve()
    if root != path and root not in path.parents:
        raise ContractError("artifact escapes output directory")
    return path


def _looks_path(value):
    return isinstance(value, str) and ("/" in value or bool(PurePosixPath(value).suffix))


def _artifacts(value, out, bare=False):
    if isinstance(value, str):
        if bare or _looks_path(value):
            out.append(safe_relative(value))
    elif isinstance(value, list):
        for item in value:
            _artifacts(item, out, bare)
    elif isinstance(value, dict):
        if value.get("required") is False:
            return
        used = False
        for key in ("path", "file", "filename", "image", "png", "svg"):
            if key in value:
                used = True
                _artifacts(value[key], out, True)
        if not used:
            for key, item in value.items():
                if _looks_path(key):
                    _artifacts(key, out, True)
                elif isinstance(item, (dict, list)):
                    _artifacts(item, out, bare)


def required_artifacts(contract):
    out = []
    if isinstance(contract, list):
        _artifacts(contract, out)
    elif isinstance(contract, dict):
        for key in ("required_files", "artifacts", "files", "outputs", "figures"):
            if key in contract:
                _artifacts(contract[key], out, key == "required_files")
    return sorted(dict.fromkeys(out))


def _fields(value, out):
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, list):
        for item in value:
            _fields(item, out)
    elif isinstance(value, dict):
        if "name" in value and value.get("required", True) is not False:
            _fields(value["name"], out)
        else:
            for key, rule in value.items():
                if rule is True or (isinstance(rule, dict) and rule.get("required", True) is not False):
                    out.append(key)


def required_fields(contract):
    out = ["case_id"]
    if isinstance(contract, dict):
        for key in ("required_result_fields", "result_fields", "required_fields"):
            if key in contract:
                _fields(contract[key], out)
        for key in ("result", "result_json"):
            nested = contract.get(key)
            if isinstance(nested, dict):
                for field_key in ("required_fields", "fields"):
                    if field_key in nested:
                        _fields(nested[field_key], out)
    return list(dict.fromkeys(out))


def get_dotted(data, field):
    value = data
    for part in field.split("."):
        if not part or not isinstance(value, dict) or part not in value:
            return None, False
        value = value[part]
    return value, True


def set_dotted(data, field, value):
    parts = field.split(".")
    if not all(parts):
        raise ContractError("invalid empty part in field: " + field)
    current = data
    for part in parts[:-1]:
        if part not in current:
            current[part] = {}
        if not isinstance(current[part], dict):
            raise ContractError("scalar/object field conflict: " + field)
        current = current[part]
    if isinstance(current.get(parts[-1]), dict) != isinstance(value, dict) and parts[-1] in current:
        raise ContractError("scalar/object field conflict: " + field)
    current[parts[-1]] = value


def parse_overrides(items):
    out = {}
    for item in items:
        key, separator, raw = item.partition("=")
        if not separator or not key:
            raise ContractError("--field must be KEY=JSON_VALUE")
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            value = raw
        out[key] = value
    return out


def sha256(path):
    import hashlib
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

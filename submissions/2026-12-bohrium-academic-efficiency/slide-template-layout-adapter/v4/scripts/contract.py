#!/usr/bin/env python3
"""Dependency-free JSON, case, and dynamic output-contract helpers."""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def find_key(value, names, depth=0):
    if depth > 16:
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


META = {"type", "required", "description", "format", "items", "enum", "example", "default", "nullable"}


def _spec(value, required=True):
    if isinstance(value, dict):
        return {"required": value.get("required", required) is not False,
                "default": value.get("default"), "type": value.get("type")}
    return {"required": required, "default": None, "type": None}


def _walk(contract, prefix="", required=True):
    """Yield every declared field, including optional fields, without guessing official keys."""
    if isinstance(contract, dict) and isinstance(contract.get("properties"), dict):
        required_names = set(contract.get("required") or [])
        for key, value in contract["properties"].items():
            path = (prefix + "." + key).strip(".")
            if isinstance(value, dict) and isinstance(value.get("properties"), dict):
                yield from _walk(value, path, key in required_names or required)
            else:
                yield path, _spec(value, key in required_names or not contract.get("required"))
        return
    if isinstance(contract, dict) and set(contract) == {"fields"}:
        yield from _walk(contract["fields"], prefix, required)
        return
    if isinstance(contract, dict) and "name" in contract:
        yield prefix or str(contract["name"]), _spec(contract, required)
        return
    if isinstance(contract, dict) and META.intersection(contract):
        if prefix:
            yield prefix, _spec(contract, required)
        return
    if isinstance(contract, dict):
        for key, value in contract.items():
            if key in {"required_result_fields", "result_fields", "required_fields", "result", "result_json"}:
                yield from _walk(value, prefix, True)
            else:
                yield from _walk(value, (prefix + "." + str(key)).strip("."), required)
        return
    if isinstance(contract, list):
        for item in contract:
            if isinstance(item, str):
                yield (prefix + "." + item).strip("."), _spec({}, True)
            elif isinstance(item, dict) and any(k in item for k in ("name", "key", "field")):
                name = str(item.get("name") or item.get("key") or item.get("field"))
                yield (prefix + "." + name).strip("."), _spec(item, item.get("required", True) is not False)
            else:
                yield from _walk(item, prefix, required)
        return
    if isinstance(contract, str):
        yield (prefix + "." + contract).strip("."), _spec({}, required)


def result_field_specs(contract):
    specs = {"case_id": {"required": True, "default": None, "type": None}}
    for path, spec in _walk(contract):
        path = re.sub(r"\.+", ".", path).strip(".")
        if path:
            specs[path] = spec
    return specs


def field_value(data, dotted):
    value = data
    for part in dotted.split("."):
        if not isinstance(value, dict) or part not in value:
            return None, False
        value = value[part]
    return value, True


def set_dotted(data, dotted, value):
    parts = dotted.split(".")
    if any(not part for part in parts):
        return False, "empty dotted path component"
    current = data
    for part in parts[:-1]:
        if part in current and not isinstance(current[part], dict):
            return False, "conflict at non-dict path " + part
        current = current.setdefault(part, {})
    leaf = parts[-1]
    if leaf in current and current[leaf] != value:
        return False, "conflict at existing field " + dotted
    current[leaf] = value
    return True, None

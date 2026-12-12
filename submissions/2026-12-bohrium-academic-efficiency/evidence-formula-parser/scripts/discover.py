"""Read-only case, material and output-contract discovery."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def contract_fields(contract):
    if isinstance(contract, dict):
        for alias in ("fields", "required_fields", "result_fields", "required_result_fields"):
            if alias in contract:
                value = contract[alias]
                if isinstance(value, dict):
                    value = list(value.keys())
                if not isinstance(value, list):
                    continue
                fields = []
                for item in value:
                    if isinstance(item, str):
                        fields.append(item)
                    elif isinstance(item, dict):
                        name = item.get("name") or item.get("key") or item.get("field")
                        if name:
                            fields.append(name)
                return fields
        return list(contract.keys())
    if isinstance(contract, list):
        fields = []
        for item in contract:
            if isinstance(item, str):
                fields.append(item)
            elif isinstance(item, dict):
                name = item.get("name") or item.get("key") or item.get("field")
                if name:
                    fields.append(name)
        return fields
    return []


def discover_case(input_dir):
    input_dir = Path(input_dir)
    if not input_dir.exists():
        raise ValueError("input directory does not exist")
    case_path = input_dir / "case.json"
    case = json.loads(case_path.read_text(encoding="utf-8")) if case_path.exists() else {}
    files = []
    xml_files = []
    for path in sorted(input_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(input_dir).as_posix()
        item = {"path": rel, "bytes": path.stat().st_size, "sha256": sha256_file(path)}
        files.append(item)
        if path.suffix.lower() == ".xml":
            xml_files.append(item)
    task_path = input_dir / "task.md"
    return {
        "case_id": case.get("case_id") or case.get("id") or input_dir.name,
        "case_keys": sorted(case.keys()),
        "output_contract": case.get("output_contract", {}),
        "output_contract_fields": contract_fields(case.get("output_contract", {})),
        "task_present": task_path.exists(),
        "resources_yaml_present": (input_dir / "environment" / "resources.yaml").exists(),
        "files": files,
        "xml_files": xml_files,
        "notes": [
            "Read actual XML and text; do not infer formulas from labels.",
            "The case-specific output_contract is authoritative.",
        ],
    }

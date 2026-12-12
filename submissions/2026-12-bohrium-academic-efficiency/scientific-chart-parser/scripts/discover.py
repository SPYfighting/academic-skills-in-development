"""Read-only case and material discovery for the chart parsing Skill."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
TABLE_SUFFIXES = {".csv", ".tsv", ".json", ".md"}


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_case(input_dir):
    input_dir = Path(input_dir)
    case_path = input_dir / "case.json"
    if case_path.exists():
        return json.loads(case_path.read_text(encoding="utf-8"))
    return {}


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
        raise ValueError("input directory does not exist: %s" % input_dir)
    case = load_case(input_dir)
    files = []
    images = []
    tables = []
    for path in sorted(input_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(input_dir).as_posix()
        suffix = path.suffix.lower()
        item = {"path": rel, "bytes": path.stat().st_size, "sha256": sha256_file(path)}
        files.append(item)
        if suffix in IMAGE_SUFFIXES:
            images.append(item)
        is_metadata = rel in ("case.json", "task.md") or rel.startswith("environment/")
        if suffix in TABLE_SUFFIXES and not is_metadata:
            tables.append(item)
    task_path = input_dir / "task.md"
    task_text = task_path.read_text(encoding="utf-8") if task_path.exists() else ""
    resources_path = input_dir / "environment" / "resources.yaml"
    return {
        "case_id": case.get("case_id") or case.get("id") or input_dir.name,
        "case_keys": sorted(case.keys()),
        "output_contract": case.get("output_contract", {}),
        "output_contract_fields": contract_fields(case.get("output_contract", {})),
        "task_present": task_path.exists(),
        "task_chars": len(task_text),
        "resources_yaml_present": resources_path.exists(),
        "files": files,
        "images": images,
        "tables": tables,
        "notes": [
            "File names and labels are not scientific evidence; read the actual materials.",
            "The case-specific output_contract is authoritative for result.json fields.",
        ],
    }

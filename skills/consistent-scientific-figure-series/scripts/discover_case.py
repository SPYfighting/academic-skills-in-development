#!/usr/bin/env python3
"""Discover case.json, task.md, source assets, and the actual output contract."""
from __future__ import annotations

import argparse
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from contract import get_case_id, get_output_contract, required_artifacts, required_result_fields, write_json


def walk_files(root):
    root = Path(root)
    files = []
    for directory, dirnames, filenames in os.walk(str(root)):
        dirnames[:] = sorted(name for name in dirnames if not name.startswith("."))
        for name in sorted(filenames):
            if not name.startswith("."):
                files.append(Path(directory) / name)
    return files


def svg_preview(path):
    try:
        root = ET.parse(str(path)).getroot()
        texts = []
        for element in root.iter():
            if element.tag.split("}")[-1] == "text":
                text = " ".join("".join(element.itertext()).split())
                if text:
                    texts.append(text)
        nodes = [e.get("data-node-id") for e in root.iter() if e.get("data-node-id")]
        return {"viewBox": root.get("viewBox"), "texts": texts[:100], "node_ids": nodes[:100]}
    except Exception as exc:
        return {"parse_error": str(exc)}


def discover(input_dir):
    input_dir = Path(input_dir)
    case_path = input_dir / "case.json"
    if not case_path.is_file():
        matches = [p for p in walk_files(input_dir) if p.name == "case.json"]
        case_path = matches[0] if matches else None
    case = {}
    errors = []
    if case_path:
        try:
            case = json.loads(case_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append("case.json parse failed: " + str(exc))
    else:
        errors.append("case.json not found; read task.md and record a partial result")
    task_path = input_dir / "task.md"
    task_text = task_path.read_text(encoding="utf-8") if task_path.is_file() else ""
    if not task_text:
        errors.append("task.md not found or empty")
    contract = get_output_contract(case)
    files = []
    for path in walk_files(input_dir):
        item = {
            "path": str(path.relative_to(input_dir)),
            "suffix": path.suffix.lower(),
            "bytes": path.stat().st_size,
        }
        if path.suffix.lower() == ".svg":
            item["svg"] = svg_preview(path)
        files.append(item)
    return {
        "case_id": get_case_id(case),
        "case_json": str(case_path) if case_path else None,
        "task_md": str(task_path) if task_path.is_file() else None,
        "task_md_text": task_text,
        "case_top_level_keys": sorted(case.keys()) if isinstance(case, dict) else [],
        "output_contract": contract,
        "required_result_fields": required_result_fields(contract),
        "required_artifacts": required_artifacts(contract),
        "files": files,
        "warnings": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", default="/input")
    parser.add_argument("--work", default="/app/work")
    args = parser.parse_args(argv)
    profile = discover(args.input)
    destination = Path(args.work) / "case_profile.json"
    write_json(destination, profile)
    print(json.dumps({"ok": not profile["warnings"], "profile": str(destination), "case_id": profile["case_id"],
                      "required_artifacts": profile["required_artifacts"],
                      "required_result_fields": profile["required_result_fields"],
                      "warnings": profile["warnings"]}, ensure_ascii=False, indent=2))
    return 0 if profile["case_json"] else 1


if __name__ == "__main__":
    sys.exit(main())

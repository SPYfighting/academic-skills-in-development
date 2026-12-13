#!/usr/bin/env python3
"""Hash real inputs/outputs and describe the data-to-artwork derivation chain."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def file_record(path, role, output_dir=None):
    path = Path(path)
    record = {
        "path": str(path),
        "role": role,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }
    if output_dir is not None:
        record["path"] = path.resolve().relative_to(Path(output_dir).resolve()).as_posix()
    return record


def input_record(path, role):
    path = Path(path).resolve()
    return file_record(path, role)


def resolve_input_file(requirements_path, value):
    if value in (None, ""):
        return None
    if not isinstance(value, str):
        raise ValueError("data_file must be a path string")
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = Path(requirements_path).resolve().parent / path
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError("source data file not found: " + str(path))
    return path


def write_run_manifest(output_dir, requirements_path, plotting_script, raw_data,
                       raw_snapshot, editable_source, derived_statistics, target):
    manifest = {
        "schema": "scientific-artwork-lineage/v1",
        "inputs": [
            input_record(requirements_path, "requirements"),
            input_record(plotting_script, "plotting_script"),
        ],
        "raw_data": None,
        "raw_data_snapshot": None,
        "editable_source": editable_source,
        "derived_statistics": derived_statistics,
        "target": target,
    }
    if raw_data is not None:
        record = input_record(raw_data, "raw_data")
        manifest["inputs"].append(record)
        manifest["raw_data"] = record
        manifest["raw_data_snapshot"] = raw_snapshot
    path = Path(output_dir) / "run_manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def load_run_manifest(output_dir):
    path = Path(output_dir) / "run_manifest.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _artifact_role(relative, manifest):
    if manifest:
        if relative == manifest.get("target"):
            return "requested_export"
        if relative == manifest.get("editable_source"):
            return "editable_vector_source"
        if relative == manifest.get("raw_data_snapshot"):
            return "raw_data_snapshot"
        if relative == manifest.get("derived_statistics"):
            return "derived_statistics"
    if relative == "preflight.json":
        return "preflight"
    if relative == "run_manifest.json":
        return "run_manifest"
    if relative.endswith("_preview.png"):
        return "rendered_preview"
    return "supporting_output"


def collect_artifacts(output_dir):
    """Hash current output bytes; result.json is excluded to avoid self-hashing."""
    root = Path(output_dir).resolve()
    manifest = load_run_manifest(root)
    artifacts = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name == "result.json":
            continue
        relative = path.relative_to(root).as_posix()
        artifacts.append(file_record(path, _artifact_role(relative, manifest), root))
    return artifacts


def verify_manifest_inputs(manifest):
    verified, problems = [], []
    for declared in (manifest or {}).get("inputs", []):
        path = Path(declared["path"])
        if not path.is_file():
            problems.append("input missing: " + str(path))
            continue
        actual = input_record(path, declared.get("role", "input"))
        actual["declared_sha256"] = declared["sha256"]
        actual["unchanged"] = actual["sha256"] == declared["sha256"]
        if not actual["unchanged"]:
            problems.append("input hash changed after export: " + str(path))
        verified.append(actual)
    return verified, problems


def result_payload(case_id, output_dir, preflight, extra_limitations=None):
    output_dir = Path(output_dir)
    manifest = load_run_manifest(output_dir)
    limitations = list(preflight.get("limitations", [])) + list(extra_limitations or [])
    inputs, input_problems = verify_manifest_inputs(manifest)
    limitations.extend(input_problems)
    artifacts = collect_artifacts(output_dir)
    by_role = {item["role"]: item for item in artifacts}
    target = (manifest or {}).get("target") or preflight.get("file")
    target_record = by_role.get("requested_export")
    chain = []
    if manifest and manifest.get("raw_data"):
        chain.append({"stage": "raw_data", "sha256": manifest["raw_data"]["sha256"],
                      "snapshot": manifest.get("raw_data_snapshot")})
    for item in (manifest or {}).get("inputs", []):
        if item.get("role") == "plotting_script":
            chain.append({"stage": "figure_generation", "path": item["path"], "sha256": item["sha256"]})
    for stage, role in (("statistics", "derived_statistics"),
                        ("editable_source", "editable_vector_source"),
                        ("requested_export", "requested_export"),
                        ("preflight", "preflight")):
        if role in by_role:
            chain.append({"stage": stage, "path": by_role[role]["path"],
                          "sha256": by_role[role]["sha256"]})
    all_pass = bool(preflight.get("all_pass")) and not input_problems
    status = "success" if all_pass and not limitations else ("failed" if not target_record else "partial")
    outputs = [item["path"] for item in artifacts] + ["result.json"]
    if "result.json" not in outputs:
        outputs.append("result.json")
    return {
        "case_id": str(case_id),
        "status": status,
        "output_file": target,
        "outputs": outputs,
        "artifacts": artifacts,
        "inputs": inputs,
        "lineage": {"schema": "raw-data-to-artwork/v1", "chain": chain},
        "preflight": "preflight.json",
        "all_pass": all_pass,
        "limitations": list(dict.fromkeys(limitations)),
    }

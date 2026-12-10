#!/usr/bin/env python3
"""Record-only post-run delivery audit; never changes results or exit status."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from discover import contract_fields, find_contract, read_json

AUDIT_NAME = "delivery_audit.json"
CORE_ARTIFACTS = (
    "result.json", "change_ledger.json", "change_ledger.csv", "row_lineage.csv",
    "manual_review.json", "quality_report.json", "report.md", "qa.json", "run.log",
)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(str(temporary), str(path))


def resolved(value):
    return value is not None and value != "" and value != []


def build_audit(output, result, contract=None):
    """Inspect actual files and contract values without interpreting science."""
    output = Path(output).resolve()
    if not isinstance(result, dict):
        raise ValueError("result.json root must be an object")
    references = {}

    def add(reference, value):
        if isinstance(value, str) and value:
            references.setdefault(value, set()).add(reference)

    for name in CORE_ARTIFACTS:
        add("core", name)
    artifacts = result.get("artifacts") or {}
    if isinstance(artifacts, dict):
        for name, value in artifacts.items():
            add("artifacts." + str(name), value)
    cleaned = result.get("cleaned_data") or {}
    if isinstance(cleaned, str):
        add("cleaned_data", cleaned)
    elif isinstance(cleaned, dict):
        for name, value in cleaned.items():
            add("cleaned_data." + str(name), value)

    fields = contract_fields(contract)
    if isinstance(contract, dict):
        for name in fields:
            descriptor = contract.get(name)
            if isinstance(descriptor, dict) and str(descriptor.get("type", "")).lower() in {
                    "file", "path", "artifact", "output_file"}:
                add("output_contract." + name, result.get(name))

    artifact_rows = []
    missing = []
    errors = []
    for relative in sorted(references):
        labels = sorted(references[relative])
        row = {"path": relative, "references": labels, "exists": False,
               "bytes": None, "sha256": None, "error": None}
        candidate = Path(relative)
        try:
            if candidate.is_absolute() or ".." in candidate.parts:
                raise ValueError("artifact path must be relative and remain inside output")
            path = (output / candidate).resolve()
            if path != output and output not in path.parents:
                raise ValueError("artifact path escapes output")
            if path.is_symlink() or not path.is_file():
                row["error"] = "missing_or_not_regular_file"
                missing.append(relative)
            else:
                row["exists"] = True
                row["bytes"] = path.stat().st_size
                row["sha256"] = sha256(path)
        except Exception as exc:
            row["error"] = type(exc).__name__ + ": " + str(exc)[:300]
            errors.append(relative + ": " + row["error"])
        artifact_rows.append(row)

    contract_rows = [{"name": name, "present": name in result,
                      "resolved": name in result and resolved(result.get(name))}
                     for name in fields]
    unresolved = [row["name"] for row in contract_rows if not row["resolved"]]
    if not fields:
        unresolved.append("__no_output_contract_discovered__")
    return {
        "schema_version": "evidence-preserving-delivery-audit/v1",
        "case_id": str(result.get("case_id") or "unknown_case"),
        "run_status_observed": result.get("status"),
        "delivery_complete": not missing and not errors and not unresolved,
        "record_only": True,
        "contract_discovered": bool(fields),
        "contract_fields": contract_rows,
        "unresolved_contract_fields": unresolved,
        "artifacts": artifact_rows,
        "missing_artifacts": sorted(set(missing)),
        "errors": errors,
        "policy": {
            "changes_result_or_exit_status": False,
            "repairs_or_imputes_values": False,
            "certifies_scientific_correctness": False,
        },
    }


def write_delivery_audit(output, result=None, contract=None):
    """Best-effort writer: audit failures are returned, never raised to cleaning."""
    output = Path(output).resolve()
    try:
        if result is None:
            result = read_json(output / "result.json")
        report = build_audit(output, result, contract)
    except Exception as exc:
        report = {
            "schema_version": "evidence-preserving-delivery-audit/v1",
            "case_id": str(result.get("case_id") or "unknown_case") if isinstance(result, dict) else "unknown_case",
            "run_status_observed": result.get("status") if isinstance(result, dict) else None,
            "delivery_complete": False,
            "record_only": True,
            "contract_discovered": bool(contract_fields(contract)),
            "contract_fields": [], "unresolved_contract_fields": [], "artifacts": [],
            "missing_artifacts": [],
            "errors": ["audit_construction: " + type(exc).__name__ + ": " + str(exc)[:300]],
            "policy": {"changes_result_or_exit_status": False,
                       "repairs_or_imputes_values": False,
                       "certifies_scientific_correctness": False},
        }
    try:
        output.mkdir(parents=True, exist_ok=True)
        write_json(output / AUDIT_NAME, report)
    except Exception as exc:
        report = dict(report)
        report["delivery_complete"] = False
        report["errors"] = list(report.get("errors") or []) + [
            "audit_write: " + type(exc).__name__ + ": " + str(exc)[:300]]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--input", help="optional case input root for file-type contract descriptors")
    args = parser.parse_args()
    contract = None
    if args.input:
        try:
            case = read_json(Path(args.input).resolve() / "case.json")
            found = find_contract(case)
            contract = found[0] if found else None
        except Exception:
            # The audit still inventories core/result artifact references.
            contract = None
    report = write_delivery_audit(Path(args.output).resolve(), contract=contract)
    print(json.dumps({"delivery_complete": report["delivery_complete"],
                      "missing_artifacts": report["missing_artifacts"],
                      "unresolved_contract_fields": report["unresolved_contract_fields"],
                      "errors": report["errors"], "record_only": True}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

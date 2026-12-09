#!/usr/bin/env python3
"""Compile exact task/contract requirements and gate an explicitly reviewed plan.

This tool never infers scientific design, units, pairing, endpoints, or statistical
methods. It checks traceability and references only; a passed gate is not proof
that the Agent's scientific interpretation is correct.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

META_KEYS = {"type", "required", "description", "format", "items", "enum", "example",
             "default", "nullable", "path", "filename", "file", "output", "artifact_path"}
DEFAULT_CONTRACT_KEYS = {
    "case_id", "status", "analyses", "analysis_results", "statistical_results",
    "summary_statistics", "descriptive_statistics", "effect_sizes",
    "confidence_intervals", "interpretations", "sources", "quality", "changes",
    "cleaning_ledger", "cleaned_data", "report", "figures", "uncertainties",
    "pending_human",
}
DISPOSITIONS = {"planned", "not_applicable", "pending_human"}
TEMPLATE_PENDING = "Confirm field semantics, units, independent/paired design, group counts, methods requested by task.md, and every contract mapping."


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True,
                                   allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def contract_leaves(contract, prefix=""):
    """Return the same leaf paths that analyze.py materializes."""
    if isinstance(contract, dict) and set(contract) == {"fields"} and isinstance(contract["fields"], list):
        contract = contract["fields"]
        prefix = ""
    if isinstance(contract, dict) and "properties" in contract and isinstance(contract["properties"], dict):
        required = set(contract.get("required") or [])
        properties = contract["properties"]
        contract = {key: dict(value, required=key in required) if isinstance(value, dict) else value
                    for key, value in properties.items()}
    if isinstance(contract, dict):
        if META_KEYS.intersection(contract):
            return [(prefix, contract)]
        leaves = []
        for key, value in contract.items():
            leaves.extend(contract_leaves(value, (prefix + "." + str(key)).strip(".")))
        return leaves
    if isinstance(contract, list):
        if prefix:
            return [(prefix, contract)]
        leaves = []
        for item in contract:
            if isinstance(item, str):
                leaves.append((item, {}))
            elif isinstance(item, dict) and (item.get("name") or item.get("key") or item.get("field")):
                leaves.append((str(item.get("name") or item.get("key") or item.get("field")), item))
        return leaves
    return [(prefix, contract)] if prefix else []


def required(spec):
    return spec.get("required", True) is not False if isinstance(spec, dict) else True


def get_path(mapping, path):
    if path in mapping:
        return mapping[path]
    current = mapping
    for part in re.split(r"[./]", path):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def compile_requirements(task_text, task_path):
    """Compile visible non-heading task lines without semantic rewriting."""
    requirements = []
    for line_number, raw in enumerate(task_text.splitlines(), 1):
        text = raw.strip()
        if not text or text.startswith("#"):
            continue
        requirements.append({
            "id": f"REQ-L{line_number:03d}",
            "source": f"{task_path}:L{line_number}",
            "text": text,
        })
    return requirements


def check(checks, code, passed, actual=None, expected=None, severity="error"):
    checks.append({"code": code, "passed": bool(passed), "severity": severity,
                   "actual": actual, "expected": expected})


def has_default(path, analyses):
    if path in DEFAULT_CONTRACT_KEYS or path in analyses:
        return True
    leaf = path.split(".")[-1]
    normalized = re.sub(r"[^a-z0-9]+", "_", leaf.lower()).strip("_")
    return normalized in DEFAULT_CONTRACT_KEYS


def validate_reference(value, analysis_ids, figure_ids):
    if not isinstance(value, str) or not value.startswith("$"):
        return True  # Literal values remain subject to scientific/contract review.
    parts = value[1:].split(".")
    if parts[0] == "analysis":
        return len(parts) >= 2 and parts[1] in analysis_ids
    if parts[0] == "artifact":
        return len(parts) >= 2 and (parts[1] in {"report", "cleaned_data", "analysis_tables", "figures"}
                                    or (parts[1] == "figures" and len(parts) > 2 and parts[2] in figure_ids))
    return False


def validate_plan(plan, profile, requirements, fields):
    checks = []
    case_id = str(profile.get("case_id"))
    check(checks, "case_id_matches", str(plan.get("case_id")) == case_id,
          plan.get("case_id"), case_id)
    check(checks, "title_reviewed", plan.get("title") not in (None, "", "REVIEW_REQUIRED"),
          plan.get("title"), "task-specific title, not template placeholder")
    pending = plan.get("pending_human") or []
    check(checks, "template_pending_removed", TEMPLATE_PENDING not in pending,
          pending, "template review placeholder resolved or replaced")

    analyses = plan.get("analyses") or []
    figures = plan.get("figures") or []
    analysis_ids = {str(item.get("id")) for item in analyses if isinstance(item, dict)}
    figure_ids = {str(item.get("id")) for item in figures if isinstance(item, dict)}
    source_ids = {str(item.get("id")) for item in (plan.get("sources") or []) if isinstance(item, dict)}
    check(checks, "analysis_ids_declared", all(isinstance(item, dict) and item.get("id") not in (None, "") for item in analyses),
          [item.get("id") if isinstance(item, dict) else None for item in analyses], "nonempty unique IDs")
    check(checks, "analysis_ids_unique", len(analysis_ids) == len(analyses), sorted(analysis_ids))
    check(checks, "figure_ids_declared", all(isinstance(item, dict) and item.get("id") not in (None, "") for item in figures),
          [item.get("id") if isinstance(item, dict) else None for item in figures], "nonempty unique IDs")
    check(checks, "figure_ids_unique", len(figure_ids) == len(figures), sorted(figure_ids))
    check(checks, "sources_present_for_analyses", not analyses or bool(source_ids), sorted(source_ids))

    for item in analyses:
        if not isinstance(item, dict):
            check(checks, "analysis_object", False, item, "JSON object")
            continue
        analysis_id = str(item.get("id"))
        check(checks, f"analysis_dataset:{analysis_id}", item.get("dataset") in source_ids,
              item.get("dataset"), "declared source id")
        if item.get("type") == "group_comparison":
            design = item.get("design")
            check(checks, f"explicit_design:{analysis_id}",
                  design in {"independent", "paired_wide", "paired_long"}, design,
                  "explicit independent/paired_wide/paired_long; never inferred")
        if item.get("type") != "descriptive":
            check(checks, f"method_declared:{analysis_id}", isinstance(item.get("method"), str) and bool(item.get("method")),
                  item.get("method"), "explicit task method or reviewed auto")
        for column in [item.get("outcome"), item.get("x"), item.get("y")]:
            if column and column not in (plan.get("units") or {}):
                check(checks, f"unit_mapping_missing:{analysis_id}:{column}", False, column,
                      "declare a sourced unit or null plus human review", severity="warning")
    for item in figures:
        if isinstance(item, dict):
            check(checks, f"figure_dataset:{item.get('id')}", item.get("dataset") in source_ids,
                  item.get("dataset"), "declared source id")

    bindings = plan.get("requirement_bindings")
    check(checks, "requirement_bindings_object", isinstance(bindings, dict), type(bindings).__name__, "object")
    if not isinstance(bindings, dict):
        bindings = {}
    requirement_ids = {item["id"] for item in requirements}
    for requirement in requirements:
        requirement_id = requirement["id"]
        binding = bindings.get(requirement_id)
        check(checks, f"requirement_bound:{requirement_id}", isinstance(binding, dict),
              binding, "reviewed binding for exact task source")
        if not isinstance(binding, dict):
            continue
        disposition = binding.get("disposition")
        check(checks, f"binding_disposition:{requirement_id}", disposition in DISPOSITIONS,
              disposition, sorted(DISPOSITIONS))
        reason = binding.get("note") if disposition == "planned" else binding.get("reason")
        check(checks, f"binding_rationale:{requirement_id}", isinstance(reason, str) and bool(reason.strip()),
              reason, "nonempty evidence-based note/reason")
        if disposition == "planned":
            references = {key: binding.get(key) or [] for key in
                          ("analyses", "figures", "artifacts", "contract_fields")}
            check(checks, f"binding_has_target:{requirement_id}", any(references.values()), references,
                  "at least one planned analysis/figure/artifact/contract field")
            for analysis_id in references["analyses"]:
                check(checks, f"binding_analysis:{requirement_id}:{analysis_id}", analysis_id in analysis_ids,
                      analysis_id, "declared analysis id")
            for figure_id in references["figures"]:
                check(checks, f"binding_figure:{requirement_id}:{figure_id}", figure_id in figure_ids,
                      figure_id, "declared figure id")
            for field in references["contract_fields"]:
                check(checks, f"binding_contract:{requirement_id}:{field}", field in {x[0] for x in fields},
                      field, "actual output_contract leaf")
            for artifact in references["artifacts"]:
                check(checks, f"binding_artifact:{requirement_id}:{artifact}", isinstance(artifact, str) and bool(artifact.strip()),
                      artifact, "nonempty planned artifact path/field")
        elif disposition == "pending_human":
            check(checks, f"binding_pending_listed:{requirement_id}", bool(pending), pending,
                  "specific pending_human entry")
    for binding_id in sorted(set(bindings) - requirement_ids):
        check(checks, f"unknown_requirement_binding:{binding_id}", False, binding_id,
              "only IDs compiled from the current task.md")

    explicit = plan.get("contract_values") or {}
    for path, spec in fields:
        value = get_path(explicit, path)
        resolved = value is not None or has_default(path, analysis_ids)
        if required(spec):
            check(checks, f"required_contract_resolvable:{path}", resolved, path,
                  "computed reference or supported runtime default")
        elif not resolved:
            check(checks, f"optional_contract_unmapped:{path}", False, path,
                  "map or leave unresolved intentionally", severity="warning")
        if value is not None:
            check(checks, f"contract_reference_valid:{path}",
                  validate_reference(value, analysis_ids, figure_ids), value,
                  "existing $analysis.ID or supported $artifact reference")
    return checks


def review_markdown(task_contract, plan, checks, status):
    lines = ["# Task/contract plan preflight", "",
             "This is a traceability gate, not a scientific-design validator. "
             "It does not infer design, units, pairing, endpoints, or methods.", "",
             f"Status: **{status}**", "", "## Exact task requirements", ""]
    bindings = (plan or {}).get("requirement_bindings") or {}
    for item in task_contract["requirements"]:
        binding = bindings.get(item["id"], {})
        disposition = binding.get("disposition", "UNBOUND")
        lines += [f"### {item['id']} — {disposition}", "",
                  f"Source: `{item['source']}`", "", item["text"], ""]
    lines += ["## Output contract leaves", "",
              "| Field | Required | Preflight |", "|---|---|---|"]
    by_code = {row["code"]: row for row in checks}
    for field in task_contract["output_contract_fields"]:
        code = f"required_contract_resolvable:{field['path']}" if field["required"] else f"optional_contract_unmapped:{field['path']}"
        row = by_code.get(code)
        outcome = ("pass" if row and row["passed"] else "fail" if row else "awaiting plan")
        lines.append(f"| `{field['path']}` | {field['required']} | {outcome} |")
    failures = [row for row in checks if not row["passed"]]
    lines += ["", "## Checks requiring attention", ""]
    if failures:
        lines += [f"- **{row['severity']}** `{row['code']}`: actual=`{json.dumps(row['actual'], ensure_ascii=False)}`; expected={row['expected']}"
                  for row in failures]
    else:
        lines.append("None. Passing these checks does not validate the chosen scientific design.")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--plan", help="Reviewed plan; omit for compile-only mode")
    args = parser.parse_args()
    input_root, work = Path(args.input).resolve(), Path(args.work).resolve()
    profile_path = work / "case_profile.json"
    if not profile_path.is_file():
        print(json.dumps({"status": "failed", "error": "Run discover.py first: case_profile.json not found"}))
        return 2
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    task_path = input_root / (profile.get("task_path") or "task.md")
    if not task_path.is_file():
        print(json.dumps({"status": "failed", "error": "Actual task.md not found"}))
        return 2
    task_text = task_path.read_text(encoding="utf-8-sig")
    relative_task = task_path.relative_to(input_root).as_posix()
    requirements = compile_requirements(task_text, relative_task)
    fields = [{"path": path, "required": required(spec), "spec": spec}
              for path, spec in contract_leaves(profile.get("output_contract"))]
    task_contract = {
        "schema_version": "design-aware-task-contract/v1",
        "case_id": profile.get("case_id"),
        "task_path": relative_task,
        "task_sha256": sha256(task_path),
        "requirements": requirements,
        "output_contract_fields": fields,
        "compile_rule": "Each visible non-heading task.md line becomes one exact requirement; no semantic inference.",
        "binding_dispositions": sorted(DISPOSITIONS),
        "limitation": "Bindings and references are checked structurally; an Agent must still justify scientific semantics.",
    }
    write_json(work / "task_contract.json", task_contract)

    plan = None
    checks = []
    status = "compiled"
    return_code = 0
    if args.plan:
        plan_path = Path(args.plan).resolve()
        try:
            plan = json.loads(plan_path.read_text(encoding="utf-8-sig"))
            if not isinstance(plan, dict):
                raise ValueError("plan root must be a JSON object")
        except Exception as exc:
            plan = {}
            check(checks, "plan_readable", False, type(exc).__name__ + ": " + str(exc), "valid UTF-8 JSON object")
        if plan:
            checks = validate_plan(plan, profile, requirements, [(x["path"], x["spec"]) for x in fields])
        errors = [row for row in checks if not row["passed"] and row["severity"] == "error"]
        warnings = [row for row in checks if not row["passed"] and row["severity"] == "warning"]
        status = "failed" if errors else "passed"
        return_code = 2 if errors else 0
    else:
        errors, warnings = [], []
    (work / "plan_review.md").write_text(review_markdown(task_contract, plan, checks, status), encoding="utf-8")
    report = {
        "schema_version": "design-aware-preflight/v1",
        "status": status,
        "case_id": profile.get("case_id"),
        "plan_path": str(Path(args.plan).resolve()) if args.plan else None,
        "plan_sha256": sha256(args.plan) if args.plan and Path(args.plan).is_file() else None,
        "case_profile_sha256": sha256(profile_path),
        "task_sha256": sha256(task_path),
        "requirement_count": len(requirements),
        "bound_requirement_count": len((plan or {}).get("requirement_bindings") or {}),
        "required_contract_field_count": sum(x["required"] for x in fields),
        "checks": checks,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "limitation": "Passed preflight proves current-file traceability and resolvable references only, not design or numerical validity.",
    }
    write_json(work / "preflight.json", report)
    print(json.dumps({"status": status, "requirements": len(requirements),
                      "required_contract_fields": report["required_contract_field_count"],
                      "errors": len(errors), "warnings": len(warnings)}, ensure_ascii=False))
    return return_code


if __name__ == "__main__":
    sys.exit(main())

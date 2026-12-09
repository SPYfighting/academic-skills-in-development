#!/usr/bin/env python3
"""Mechanically adapt an explicit JSON workorder and preflight a native plan.

Scientific rules are copied only when explicitly present. Discovery supplies only
technical CSV/TSV encoding and delimiter defaults. Unknown keys are errors, not
rules to ignore or infer. No source value is modified by this module.
"""
import argparse
import copy
import csv
import io
import json
import os
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from discover import contract_fields, decode, find_contract, read_json

NATIVE_SCHEMA = "evidence-preserving-cleaning-plan/v1"
EXPLICIT_SCHEMA = "evidence-preserving-workorder/v1"
ROOT_KEYS = {"schema_version", "case_id", "sources", "contract_values", "artifacts", "uncertainties"}
EXPLICIT_ROOT_KEYS = {"schema_version", "case_id", "tables", "contract_values", "artifacts", "uncertainties"}
SOURCE_KEYS = {"id", "path", "format", "encoding", "delimiter", "role", "header_map", "fields", "duplicates"}
EXPLICIT_SOURCE_KEYS = {"id", "path", "format", "encoding", "delimiter", "role", "header_map", "columns", "duplicate_rules"}
FIELD_KEYS = {
    "source_column", "type", "semantic", "transforms", "encoding_map", "value_map",
    "sentinels", "allowed_values", "on_violation", "unit", "qc", "qc_by_key",
    "decimal_places", "rounding",
}
NUMERIC_TYPES = {"decimal", "integer", "number", "numeric"}
FIELD_TYPES = {"string", "text", "unit", *NUMERIC_TYPES}
NUMERIC_ONLY_KEYS = {"unit", "qc", "qc_by_key", "decimal_places", "rounding"}
UNIT_KEYS = {"source_column", "source_unit", "output_column", "target", "aliases", "factors"}
QC_KEYS = {"min", "max", "min_inclusive", "max_inclusive", "allowed", "on_violation"}
QC_BY_KEY_KEYS = {"source_column", "rules"}
DUPLICATE_KEYS = {"keys", "normalize", "action", "keep", "conflicts"}
TRANSFORMS = {"trim", "casefold", "unicode_nfkc"}
ROUNDING_MODES = {
    "ROUND_CEILING", "ROUND_DOWN", "ROUND_FLOOR", "ROUND_HALF_DOWN", "ROUND_HALF_EVEN",
    "ROUND_HALF_UP", "ROUND_UP", "ROUND_05UP",
}


def write_json(path, value, sort_keys=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    sort_keys=sort_keys, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(str(temporary), str(path))


def unknown_keys(value, allowed):
    return sorted(set(value) - allowed) if isinstance(value, dict) else []



def adapt_workorder(workorder, profile):
    """Adapt only the documented explicit schema; never fill scientific rules."""
    if not isinstance(workorder, dict):
        raise ValueError("workorder root must be an object")
    schema = workorder.get("schema_version")
    if schema == NATIVE_SCHEMA:
        unknown = unknown_keys(workorder, ROOT_KEYS)
        if unknown:
            raise ValueError("unknown native plan keys: " + ", ".join(unknown))
        return copy.deepcopy(workorder), "native-plan"
    if schema != EXPLICIT_SCHEMA:
        raise ValueError("unsupported workorder schema_version; use " + EXPLICIT_SCHEMA + " or " + NATIVE_SCHEMA)
    unknown = unknown_keys(workorder, EXPLICIT_ROOT_KEYS)
    if unknown:
        raise ValueError("unknown explicit workorder keys: " + ", ".join(unknown))
    tables = workorder.get("tables")
    if not isinstance(tables, list) or not tables:
        raise ValueError("explicit workorder tables must be a non-empty array")
    inventory = {item.get("path"): item for item in profile.get("files", []) if isinstance(item, dict)}
    sources = []
    for index, table in enumerate(tables):
        label = "tables[" + str(index) + "]"
        if not isinstance(table, dict):
            raise ValueError(label + " must be an object")
        unknown = unknown_keys(table, EXPLICIT_SOURCE_KEYS)
        if unknown:
            raise ValueError(label + " has unknown keys: " + ", ".join(unknown))
        if not table.get("id") or not table.get("path"):
            raise ValueError(label + " requires explicit id and path")
        if not isinstance(table.get("columns"), dict) or not table["columns"]:
            raise ValueError(label + ".columns must explicitly define a non-empty field object")
        discovered = inventory.get(table["path"], {})
        source = {
            "id": table["id"],
            "path": table["path"],
            "format": table.get("format", discovered.get("format", "tsv" if str(table["path"]).lower().endswith(".tsv") else "csv")),
            "encoding": table.get("encoding", discovered.get("encoding")),
            "delimiter": table.get("delimiter", discovered.get("delimiter")),
            "role": table.get("role", "reviewed_explicit_workorder"),
            "header_map": copy.deepcopy(table.get("header_map", {})),
            "fields": copy.deepcopy(table["columns"]),
            "duplicates": copy.deepcopy(table.get("duplicate_rules", [])),
        }
        if source["encoding"] is None:
            source.pop("encoding")
        if source["delimiter"] is None:
            source.pop("delimiter")
        sources.append(source)
    return {
        "schema_version": NATIVE_SCHEMA,
        "case_id": workorder.get("case_id"),
        "sources": sources,
        "contract_values": copy.deepcopy(workorder.get("contract_values", {})),
        "artifacts": copy.deepcopy(workorder.get("artifacts", {})),
        "uncertainties": copy.deepcopy(workorder.get("uncertainties", [])),
    }, "explicit-workorder"


def finite_decimal(value):
    number = Decimal(str(value))
    if not number.is_finite():
        raise InvalidOperation("non-finite decimal")
    return number


def source_headers(input_root, spec):
    """Read only enough source structure to validate exact mappings."""
    relative = Path(spec["path"])
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("source path must be relative and remain inside input")
    path = (input_root / relative).resolve()
    if path != input_root and input_root not in path.parents:
        raise ValueError("source path escapes input root")
    if path.is_symlink() or not path.is_file():
        raise ValueError("source is absent or is a symlink")
    raw = path.read_bytes()
    encoding = spec.get("encoding")
    if encoding:
        text = raw.decode(encoding)
    else:
        text, encoding = decode(raw)
    delimiter = spec.get("delimiter")
    if delimiter is None:
        if str(spec.get("format", "")).lower() == "tsv" or path.suffix.lower() == ".tsv":
            delimiter = "\t"
        else:
            try:
                delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",\t;|").delimiter
            except csv.Error:
                delimiter = ","
    if not isinstance(delimiter, str) or len(delimiter) != 1:
        raise ValueError("delimiter must be exactly one character")
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    if not rows:
        raise ValueError("empty source has no header")
    raw_headers = rows[0]
    header_map = spec.get("header_map", {})
    if not isinstance(header_map, dict):
        raise ValueError("header_map must be an object")
    headers = [header_map.get(name, name) for name in raw_headers]
    if any(not isinstance(name, str) or not name for name in headers):
        raise ValueError("mapped headers must be nonblank strings")
    if len(set(headers)) != len(headers):
        raise ValueError("duplicate mapped headers")
    missing_mappings = sorted(set(header_map) - set(raw_headers))
    if missing_mappings:
        raise ValueError("header_map source does not exist: " + ", ".join(missing_mappings))
    return set(headers), len(rows) - 1


def validate_qc(rule, label, errors):
    if not isinstance(rule, dict):
        errors.append(label + " must be an object")
        return
    for key in unknown_keys(rule, QC_KEYS):
        errors.append(label + " has unknown key: " + key)
    for bound in ("min", "max"):
        if bound in rule:
            try:
                finite_decimal(rule[bound])
            except (InvalidOperation, ValueError):
                errors.append(label + "." + bound + " must be a finite decimal")
    for inclusive in ("min_inclusive", "max_inclusive"):
        if inclusive in rule and not isinstance(rule[inclusive], bool):
            errors.append(label + "." + inclusive + " must be boolean")
    if "allowed" in rule and not isinstance(rule["allowed"], list):
        errors.append(label + ".allowed must be an array")
    if rule.get("on_violation", "null") not in {"null", "flag"}:
        errors.append(label + ".on_violation must be null or flag")


def validate_field(name, field, headers, fields, errors, required):
    label = "field " + name
    if not isinstance(field, dict):
        errors.append(label + " must be an object")
        return
    for key in unknown_keys(field, FIELD_KEYS):
        errors.append(label + " has unknown key: " + key)
    field_type = field.get("type")
    if field_type not in FIELD_TYPES:
        errors.append(label + " requires an explicit supported type")
    semantic = field.get("semantic")
    if not isinstance(semantic, str) or not semantic.strip() or "REVIEW_REQUIRED" in semantic:
        errors.append(label + " requires reviewed semantic text")
    source_column = field.get("source_column", name)
    if not isinstance(source_column, str) or not source_column:
        errors.append(label + ".source_column must be a nonblank string")
    elif field_type != "unit":
        required.add(source_column)
    for map_name in ("encoding_map", "value_map", "sentinels"):
        if map_name in field and not isinstance(field[map_name], dict):
            errors.append(label + "." + map_name + " must be an object")
    if "transforms" in field:
        transforms = field["transforms"]
        if not isinstance(transforms, list) or any(item not in TRANSFORMS for item in transforms):
            errors.append(label + ".transforms contains an unsupported operation")
    if "allowed_values" in field and not isinstance(field["allowed_values"], list):
        errors.append(label + ".allowed_values must be an array")
    if field.get("on_violation", "null") not in {"null", "flag"}:
        errors.append(label + ".on_violation must be null or flag")
    if field_type not in NUMERIC_TYPES:
        for key in sorted(NUMERIC_ONLY_KEYS & set(field)):
            errors.append(label + " is nonnumeric but contains " + key)
        return
    if "decimal_places" in field:
        places = field["decimal_places"]
        if isinstance(places, bool) or not isinstance(places, int) or places < 0:
            errors.append(label + ".decimal_places must be a nonnegative integer")
    if "rounding" in field and field["rounding"] not in ROUNDING_MODES:
        errors.append(label + ".rounding is unsupported")
    if "qc" in field:
        validate_qc(field["qc"], label + ".qc", errors)
    if "qc_by_key" in field:
        per_key = field["qc_by_key"]
        label_qc = label + ".qc_by_key"
        if not isinstance(per_key, dict):
            errors.append(label_qc + " must be an object")
        else:
            for key in unknown_keys(per_key, QC_BY_KEY_KEYS):
                errors.append(label_qc + " has unknown key: " + key)
            key_column = per_key.get("source_column")
            if not isinstance(key_column, str) or not key_column:
                errors.append(label_qc + " requires source_column")
            else:
                required.add(key_column)
            rules = per_key.get("rules")
            if not isinstance(rules, dict) or not rules:
                errors.append(label_qc + ".rules must be a non-empty explicit object")
            else:
                for key, rule in rules.items():
                    validate_qc(rule, label_qc + ".rules[" + str(key) + "]", errors)
    if "unit" not in field:
        return
    unit = field["unit"]
    label_unit = label + ".unit"
    if not isinstance(unit, dict) or not unit:
        errors.append(label_unit + " must be a non-empty object")
        return
    for key in unknown_keys(unit, UNIT_KEYS):
        errors.append(label_unit + " has unknown key: " + key)
    if not isinstance(unit.get("target"), str) or not unit.get("target"):
        errors.append(label_unit + " requires an explicit target")
    selectors = int("source_column" in unit) + int("source_unit" in unit)
    if selectors != 1:
        errors.append(label_unit + " requires exactly one of source_column or source_unit")
    if "source_column" in unit:
        if not isinstance(unit["source_column"], str) or not unit["source_column"]:
            errors.append(label_unit + ".source_column must be nonblank")
        else:
            required.add(unit["source_column"])
    if "source_unit" in unit and (not isinstance(unit["source_unit"], str) or not unit["source_unit"]):
        errors.append(label_unit + ".source_unit must be nonblank")
    if "aliases" in unit and not isinstance(unit["aliases"], dict):
        errors.append(label_unit + ".aliases must be an object")
    factors = unit.get("factors")
    if not isinstance(factors, dict) or not factors:
        errors.append(label_unit + ".factors must be a non-empty explicit object")
    else:
        for unit_name, factor in factors.items():
            try:
                finite_decimal(factor)
            except (InvalidOperation, ValueError):
                errors.append(label_unit + ".factors[" + str(unit_name) + "] must be finite decimal")
    if "output_column" in unit:
        output_column = unit["output_column"]
        if not isinstance(output_column, str) or not output_column:
            errors.append(label_unit + ".output_column must be a nonblank string")
        else:
            target = fields.get(output_column) if isinstance(fields, dict) else None
            if not isinstance(target, dict) or target.get("type") != "unit":
                errors.append(label_unit + ".output_column must reference a declared unit field")


def preflight_plan(plan, input_root, case, contract, mode="native-plan"):
    """Return a deterministic report; an error report blocks all cleaning."""
    errors = []
    expected_contract = contract_fields(contract)
    if not isinstance(plan, dict):
        plan = {}
        errors.append("schema: plan root must be an object")
    for key in unknown_keys(plan, ROOT_KEYS):
        errors.append("schema: unknown plan key: " + key)
    if plan.get("schema_version") != NATIVE_SCHEMA:
        errors.append("schema: native plan schema_version is missing or unsupported")
    actual_case_id = str(case.get("case_id") or case.get("caseId") or case.get("id") or "unknown_case")
    if str(plan.get("case_id") or "") != actual_case_id:
        errors.append("schema: plan case_id does not match case.json")
    if contract is None or not expected_contract:
        errors.append("contract: no original output_contract fields discovered")
    for mapping_name in ("contract_values", "artifacts"):
        mapping = plan.get(mapping_name, {})
        if not isinstance(mapping, dict):
            errors.append("contract: " + mapping_name + " must be an object")
        else:
            for key in sorted(set(mapping) - set(expected_contract)):
                errors.append("contract: " + mapping_name + " key is absent from original contract: " + key)
    if not isinstance(plan.get("uncertainties", []), list):
        errors.append("schema: uncertainties must be an array")
    sources = plan.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("source: sources must be a non-empty array")
        sources = []
    seen = set()
    inventories = []
    for index, spec in enumerate(sources):
        label = "source[" + str(index) + "]"
        if not isinstance(spec, dict):
            errors.append(label + ": must be an object")
            continue
        source_id = str(spec.get("id") or label)
        label = "source " + source_id
        for key in unknown_keys(spec, SOURCE_KEYS):
            errors.append(label + ": unknown key: " + key)
        if not isinstance(spec.get("id"), str) or not spec.get("id") or not isinstance(spec.get("path"), str) or not spec.get("path"):
            errors.append(label + ": id and path must be nonblank strings")
            continue
        if spec["id"] in seen:
            errors.append(label + ": duplicate source id")
        seen.add(spec["id"])
        if str(spec.get("role", "")).startswith("REVIEW_REQUIRED"):
            errors.append(label + ": REVIEW_REQUIRED candidate cannot execute")
        source_format = spec.get("format", "csv")
        if not isinstance(source_format, str) or source_format not in {"csv", "tsv"}:
            errors.append(label + ": format must be csv or tsv")
        fields = spec.get("fields")
        if not isinstance(fields, dict) or not fields:
            errors.append(label + ": fields must be a non-empty object")
            fields = {}
        try:
            headers, input_rows = source_headers(input_root, spec)
        except Exception as exc:
            errors.append(label + ": " + type(exc).__name__ + ": " + str(exc))
            headers, input_rows = set(), None
        required = set()
        unit_fields = {name for name, field in fields.items()
                       if isinstance(field, dict) and field.get("type") == "unit"}
        controlled_units = set()
        for name, field in fields.items():
            validate_field(name, field, headers, fields, errors, required)
            if isinstance(field, dict) and isinstance(field.get("unit"), dict):
                output_column = field["unit"].get("output_column")
                if output_column:
                    controlled_units.add(output_column)
        for name in sorted(unit_fields - controlled_units):
            errors.append(label + ": unit field has no numeric controller: " + name)
        for name in sorted(required - headers):
            errors.append(label + ": mapped source column absent: " + name)
        duplicates = spec.get("duplicates", [])
        if not isinstance(duplicates, list):
            errors.append(label + ": duplicates must be an array")
            duplicates = []
        for rule_index, rule in enumerate(duplicates):
            duplicate_label = label + ".duplicates[" + str(rule_index) + "]"
            if not isinstance(rule, dict):
                errors.append(duplicate_label + ": must be an object")
                continue
            for key in unknown_keys(rule, DUPLICATE_KEYS):
                errors.append(duplicate_label + ": unknown key: " + key)
            keys = rule.get("keys")
            if not isinstance(keys, list) or not keys:
                errors.append(duplicate_label + ": keys must be a non-empty explicit array")
            else:
                for key in keys:
                    if not isinstance(key, str) or key not in fields:
                        errors.append(duplicate_label + ": key is not an output field: " + str(key))
            normalize = rule.get("normalize", [])
            if not isinstance(normalize, list) or any(item not in TRANSFORMS for item in normalize):
                errors.append(duplicate_label + ": unsupported normalization")
            if rule.get("action", "flag") not in {"flag", "drop"}:
                errors.append(duplicate_label + ": action must be flag or drop")
            if rule.get("keep", "first") not in {"first", "last"}:
                errors.append(duplicate_label + ": keep must be first or last")
            if rule.get("conflicts", "review") not in {"review", "drop"}:
                errors.append(duplicate_label + ": conflicts must be review or drop")
        inventories.append({
            "id": source_id,
            "path": spec.get("path"),
            "input_rows": input_rows,
            "fields": len(fields),
            "header_mappings": len(spec.get("header_map", {})) if isinstance(spec.get("header_map", {}), dict) else 0,
            "sentinel_fields": sum(isinstance(field, dict) and "sentinels" in field for field in fields.values()),
            "unit_fields": sum(isinstance(field, dict) and "unit" in field for field in fields.values()),
            "qc_fields": sum(isinstance(field, dict) and ("qc" in field or "qc_by_key" in field)
                             for field in fields.values()),
            "duplicate_rules": len(duplicates),
        })
    failed_areas = {error.split(":", 1)[0] for error in errors}
    checks = [
        {"name": "schema_and_case_id", "passed": "schema" not in failed_areas},
        {"name": "source_schema_headers_and_rules", "passed": "source" not in failed_areas},
        {"name": "original_output_contract_mappings", "passed": "contract" not in failed_areas},
    ]
    return {
        "schema_version": "evidence-preserving-preflight/v1",
        "case_id": actual_case_id,
        "status": "error" if errors else "ok",
        "mode": mode,
        "checks": checks,
        "source_inventory": inventories,
        "output_contract_fields": expected_contract,
        "explicit_contract_values": sorted(key for key, value in (plan.get("contract_values", {}) or {}).items()
                                           if value is not None) if isinstance(plan.get("contract_values", {}), dict) else [],
        "artifact_mappings": sorted((plan.get("artifacts", {}) or {})) if isinstance(plan.get("artifacts", {}), dict) else [],
        "policy": {
            "unknown_keys_rejected": True,
            "scientific_defaults_inferred": False,
            "units_missing_qc_or_keys_guessed": False,
            "source_values_changed_by_preflight": False,
        },
        "errors": errors,
    }


def failure_result(case, contract, errors):
    result = {
        "case_id": str(case.get("case_id") or case.get("caseId") or case.get("id") or "unknown_case"),
        "status": "error",
        "errors": errors,
        "sources": [],
        "pending_human": [],
        "uncertainties": ["Execution blocked by preflight; no source value was changed."],
        "unresolved_output_contract_fields": contract_fields(contract),
    }
    for name in contract_fields(contract):
        result[name] = "error" if name == "status" else None
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--workorder", required=True, help="explicit JSON workorder or reviewed native plan")
    parser.add_argument("--work", required=True)
    parser.add_argument("--output", help="optional runtime output root for a contract-preserving error result")
    args = parser.parse_args()
    input_root = Path(args.input).resolve()
    work = Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    workorder_path = Path(args.workorder)
    if not workorder_path.is_absolute():
        workorder_path = input_root / workorder_path
    case, contract = {}, None
    try:
        case = read_json(input_root / "case.json")
        found = find_contract(case)
        contract = found[0] if found else None
        profile = read_json(work / "case_profile.json")
        workorder = read_json(workorder_path)
        plan, mode = adapt_workorder(workorder, profile)
        report = preflight_plan(plan, input_root, case, contract, mode)
    except Exception as exc:
        plan, mode = None, "adaptation-error"
        report = {
            "schema_version": "evidence-preserving-preflight/v1",
            "case_id": str(case.get("case_id") or case.get("caseId") or case.get("id") or "unknown_case"),
            "status": "error", "mode": mode, "checks": [], "source_inventory": [],
            "output_contract_fields": contract_fields(contract), "explicit_contract_values": [],
            "artifact_mappings": [],
            "policy": {"unknown_keys_rejected": True, "scientific_defaults_inferred": False,
                       "units_missing_qc_or_keys_guessed": False, "source_values_changed_by_preflight": False},
            "errors": [type(exc).__name__ + ": " + str(exc)],
        }
    write_json(work / "workorder_preflight.json", report)
    if report["status"] == "ok":
        # Field object order is the declared cleaned-column order; do not sort it away.
        write_json(work / "cleaning_plan.json", plan, sort_keys=False)
    else:
        # Never leave a previous valid plan available for accidental stale execution.
        blocked_plan = {"schema_version": NATIVE_SCHEMA, "case_id": report["case_id"], "sources": [],
                        "contract_values": {}, "artifacts": {},
                        "uncertainties": ["Blocked by workorder adaptation/preflight; no cleaning is authorized."]}
        write_json(work / "cleaning_plan.json", blocked_plan, sort_keys=False)
    if args.output and report["status"] != "ok":
        write_json(Path(args.output).resolve() / "result.json", failure_result(case, contract, report["errors"]))
    print(json.dumps({"status": report["status"], "case_id": report["case_id"], "mode": mode,
                      "sources": len(report["source_inventory"]),
                      "output_contract_fields": len(report["output_contract_fields"]),
                      "errors": report["errors"]}, ensure_ascii=False))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())

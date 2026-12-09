#!/usr/bin/env python3
"""Preflight an analysis plan against the discovered case profile."""
import argparse
import json
import os
import sys
from pathlib import Path

SUPPORTED_SOURCES = {"csv", "tsv", "json", "sqlite"}
SUPPORTED_ANALYSES = {"descriptive", "group_compare", "correlation", "regression", "sql"}
SUPPORTED_FIGURES = {"bar", "box", "scatter", "line", "histogram", "heatmap"}
CLEANING_OPS = {"rename", "drop_duplicates", "drop_na", "filter", "to_numeric", "to_datetime",
                "strip_strings", "fill_na", "flag_outliers"}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--plan", required=True)
    args = ap.parse_args()
    inp, work = Path(args.input).resolve(), Path(args.work).resolve()
    profile = read_json(work / "case_profile.json")
    plan = read_json(args.plan)
    errors, warnings = [], []

    def error(code, message, **fields):
        errors.append({"code": code, "message": message, **fields})

    def warn(code, message, **fields):
        warnings.append({"code": code, "message": message, **fields})

    if str(plan.get("case_id")) != str(profile.get("case_id")):
        error("case_id_mismatch", "plan case_id does not match case_profile.json",
              plan=plan.get("case_id"), expected=profile.get("case_id"))

    file_map = {f["path"]: f for f in profile.get("files", [])}
    sources = plan.get("sources") or []
    source_ids, dataset_columns = [], {}
    for src in sources:
        sid = str(src.get("id"))
        source_ids.append(sid)
        rel = str(src.get("path"))
        typ = str(src.get("type", Path(rel).suffix.lstrip("."))).lower()
        if not sid:
            error("source_id_missing", "source id is empty", source=src)
        if typ not in SUPPORTED_SOURCES:
            error("source_type", "unsupported source type", source=sid, type=typ)
        f = file_map.get(rel)
        if not f:
            error("source_path", "source path not found in discovered files", source=sid, path=rel)
            continue
        if typ in ("csv", "tsv"):
            cols = [c.get("name") for c in f.get("columns", [])]
        elif typ == "sqlite":
            table = next((t for t in f.get("tables", []) if t.get("name") == src.get("table")), None)
            if not table:
                error("sqlite_table", "SQLite table not found", source=sid, table=src.get("table"))
                cols = []
            else:
                cols = [c.get("name") for c in table.get("columns", [])]
        else:
            cols = []
        dataset_columns[sid] = set(cols)
    if len(source_ids) != len(set(source_ids)):
        error("duplicate_source_id", "source ids must be unique", source_ids=source_ids)

    # Cleaning can rename columns and add outlier flags.
    for sid, steps in (plan.get("cleaning") or {}).items():
        if sid not in dataset_columns:
            error("cleaning_dataset", "cleaning references unknown source", dataset=sid)
            continue
        cols = set(dataset_columns[sid])
        for i, step in enumerate(steps or []):
            op = step.get("op")
            if op not in CLEANING_OPS:
                error("cleaning_op", "unsupported cleaning operation", dataset=sid, step=i, op=op)
                continue
            if op == "rename":
                mapping = step.get("mapping") or {}
                missing = [c for c in mapping if c not in cols]
                if missing:
                    error("cleaning_column", "rename source column missing", dataset=sid, step=i, columns=missing)
                cols = (cols - set(mapping)) | set(mapping.values())
            elif op in ("to_numeric", "to_datetime", "strip_strings", "flag_outliers"):
                requested = step.get("columns") or []
                missing = [c for c in requested if c not in cols]
                if missing:
                    error("cleaning_column", "cleaning column missing", dataset=sid, step=i, columns=missing)
                if op == "flag_outliers":
                    cols |= {c + "__outlier" for c in requested}
            elif op in ("drop_duplicates", "drop_na"):
                missing = [c for c in (step.get("subset") or []) if c not in cols]
                if missing:
                    error("cleaning_column", "subset column missing", dataset=sid, step=i, columns=missing)
            elif op in ("filter", "fill_na"):
                if step.get("column") not in cols:
                    error("cleaning_column", "cleaning column missing", dataset=sid, step=i, column=step.get("column"))
        dataset_columns[sid] = cols

    analyses = plan.get("analyses") or []
    analysis_ids = [str(a.get("id")) for a in analyses]
    if len(analysis_ids) != len(set(analysis_ids)):
        error("duplicate_analysis_id", "analysis ids must be unique", analysis_ids=analysis_ids)
    for spec in analyses:
        aid = str(spec.get("id"))
        typ = spec.get("type")
        if typ not in SUPPORTED_ANALYSES:
            error("analysis_type", "unsupported analysis type", analysis=aid, type=typ)
            continue
        if typ == "sql":
            if not (inp / str(spec.get("path", ""))).is_file():
                error("sql_path", "SQL source path missing", analysis=aid, path=spec.get("path"))
            continue
        sid = str(spec.get("dataset"))
        if sid not in dataset_columns:
            error("analysis_dataset", "analysis references unknown dataset", analysis=aid, dataset=sid)
            continue
        cols = dataset_columns[sid]
        if typ == "descriptive":
            missing = [c for c in (spec.get("columns") or []) if c not in cols]
            if missing:
                error("analysis_column", "descriptive column missing", analysis=aid, columns=missing)
            if spec.get("group_by") and spec.get("group_by") not in cols:
                error("analysis_column", "group_by column missing", analysis=aid, column=spec.get("group_by"))
        elif typ == "group_compare":
            for key in ("numeric", "group"):
                if spec.get(key) not in cols:
                    error("analysis_column", "group comparison column missing", analysis=aid, field=key, column=spec.get(key))
        elif typ == "correlation":
            missing = [c for c in (spec.get("columns") or []) if c not in cols]
            if missing:
                error("analysis_column", "correlation column missing", analysis=aid, columns=missing)
        elif typ == "regression":
            if not spec.get("formula") and (spec.get("x") not in cols or spec.get("y") not in cols):
                error("analysis_column", "regression x/y column missing", analysis=aid, x=spec.get("x"), y=spec.get("y"))

    figure_ids = [str(f.get("id")) for f in (plan.get("figures") or [])]
    if len(figure_ids) != len(set(figure_ids)):
        error("duplicate_figure_id", "figure ids must be unique", figure_ids=figure_ids)
    for spec in plan.get("figures") or []:
        fid = str(spec.get("id"))
        typ = spec.get("type")
        if typ not in SUPPORTED_FIGURES:
            error("figure_type", "unsupported figure type", figure=fid, type=typ)
            continue
        sid = str(spec.get("dataset"))
        if sid not in dataset_columns:
            error("figure_dataset", "figure references unknown dataset", figure=fid, dataset=sid)
            continue
        cols = dataset_columns[sid]
        missing = [c for c in (spec.get("columns") or []) if c not in cols]
        for key in ("x", "y"):
            if spec.get(key) and spec.get(key) not in cols:
                missing.append(spec[key])
        if missing:
            error("figure_column", "figure column missing", figure=fid, columns=sorted(set(missing)))

    answer = str((plan.get("report") or {}).get("answer") or "").strip()
    if not answer or "WRITE_A_DIRECT" in answer:
        warn("answer_missing", "write a direct 2-5 sentence task answer before finalizing")

    contract = profile.get("output_contract")
    if isinstance(contract, dict):
        contract_keys = set(contract.keys())
    elif isinstance(contract, list):
        contract_keys = {x if isinstance(x, str) else (x.get("name") or x.get("key") or x.get("field")) for x in contract}
    else:
        contract_keys = set()
    for key in set((plan.get("contract_values") or {}).keys()) | set((plan.get("artifacts") or {}).keys()):
        if contract_keys and key not in contract_keys:
            warn("contract_key_unknown", "contract mapping key is not a top-level contract field", key=key)

    for req in plan.get("requirements") or []:
        for evidence in req.get("evidence") or []:
            evidence = str(evidence)
            if evidence in analysis_ids:
                continue
            if (inp / evidence).is_file():
                continue
            if evidence in contract_keys:
                continue
            warn("requirement_evidence_unresolved", "evidence will be checked after execution", requirement=req.get("id"), evidence=evidence)

    report = {"schema_version": "analysis-plan-lint/v1", "status": "passed" if not errors else "failed",
              "case_id": profile.get("case_id"), "errors": errors, "warnings": warnings}
    write_json(work / "plan_lint.json", report)
    print(json.dumps(report, ensure_ascii=False))
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())

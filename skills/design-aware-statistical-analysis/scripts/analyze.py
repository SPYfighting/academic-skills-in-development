#!/usr/bin/env python3
"""Execute an explicit design-aware analysis plan and materialize result.json."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import statsmodels

from interpretation import build_interpretation_record
from stats_methods import categorical, correlation, describe, independent_groups, paired, number


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def jsonable(value):
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if not math.isfinite(value) else float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if value is pd.NA or value is pd.NaT:
        return None
    return value


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(jsonable(value), ensure_ascii=False, indent=2,
                                   sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def md_table(value, max_rows=40):
    if isinstance(value, pd.DataFrame):
        frame = value
    else:
        frame = pd.DataFrame(value)
    if frame.empty:
        return "_No rows._"
    frame = frame.head(max_rows)
    lines = ["| " + " | ".join(map(str, frame.columns)) + " |",
             "| " + " | ".join("---" for _ in frame.columns) + " |"]
    for row in frame.itertuples(index=False, name=None):
        cells = []
        for item in row:
            if pd.isna(item):
                cells.append("")
            elif isinstance(item, float):
                cells.append(f"{item:.7g}")
            else:
                cells.append(str(item).replace("|", "\\|"))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


META_KEYS = {"type", "required", "description", "format", "items", "enum", "example",
             "default", "nullable", "path", "filename", "file", "output", "artifact_path"}


def contract_leaves(contract, prefix=""):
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


def set_path(mapping, path, value):
    parts = re.split(r"[./]", path)
    current = mapping
    for part in parts[:-1]:
        current = current.setdefault(part, {})
    current[parts[-1]] = value


class AnalysisRun:
    def __init__(self, input_dir, work_dir, output_dir, plan_path):
        self.input = Path(input_dir).resolve()
        self.work = Path(work_dir).resolve()
        self.output = Path(output_dir).resolve()
        self.plan_path = Path(plan_path).resolve()
        self.plan = json.loads(self.plan_path.read_text(encoding="utf-8-sig"))
        self.profile_path = self.work / "case_profile.json"
        if not self.profile_path.is_file():
            subprocess.run([sys.executable, str(Path(__file__).with_name("discover.py")),
                            "--input", str(self.input), "--work", str(self.work)], check=True)
        self.profile = json.loads(self.profile_path.read_text(encoding="utf-8"))
        self.case_id = str(self.profile.get("case_id"))
        if str(self.plan.get("case_id")) != self.case_id:
            raise ValueError("Plan case_id does not match discovered case_id")
        self.contract = self.profile.get("output_contract")
        self.datasets, self.sources, self.quality, self.changes = {}, [], [], []
        self.analyses, self.figures = {}, []
        self.errors, self.warnings = [], []
        self.pending_human = list(self.plan.get("pending_human") or [])
        self.confidence = float(self.plan.get("confidence", .95))
        self.seed = int(self.plan.get("seed", 20261209))
        self.bootstrap_samples = int(self.plan.get("bootstrap_samples", 1000))
        self.output.mkdir(parents=True, exist_ok=True)
        self.work.mkdir(parents=True, exist_ok=True)
        (self.work / "snapshots").mkdir(exist_ok=True)
        (self.output / "analysis").mkdir(exist_ok=True)
        (self.output / "cleaned").mkdir(exist_ok=True)
        (self.output / "figures").mkdir(exist_ok=True)
        self.result = {}
        self.preflight = None
        self.planning = {"preflight_status": "not_passed", "task_requirements": None,
                         "bound_requirements": None}

    def check_preflight(self):
        """Fail closed unless the current plan and discovered inputs passed preflight."""
        path = self.work / "preflight.json"
        if not path.is_file():
            raise ValueError("Run scripts/preflight.py with the reviewed --plan before analyze.py")
        report = json.loads(path.read_text(encoding="utf-8"))
        if report.get("status") != "passed":
            raise ValueError("Plan preflight did not pass; inspect work/plan_review.md")
        expected_hashes = {
            "plan_sha256": sha256(self.plan_path),
            "case_profile_sha256": sha256(self.profile_path),
        }
        task_relative = self.profile.get("task_path")
        if task_relative:
            expected_hashes["task_sha256"] = sha256(self.resolve_input(task_relative))
        for key, actual in expected_hashes.items():
            if report.get(key) != actual:
                raise ValueError(f"Stale preflight: {key} does not match; rerun preflight.py")
        for source, destination in ((self.work / "task_contract.json", self.output / "analysis" / "task_contract.json"),
                                    (self.work / "plan_review.md", self.output / "plan_review.md")):
            if not source.is_file():
                raise ValueError("Missing preflight evidence: " + str(source))
            shutil.copy2(source, destination)
        self.preflight = report
        self.planning = {"preflight_status": "passed",
                         "task_requirements": report.get("requirement_count"),
                         "bound_requirements": report.get("bound_requirement_count"),
                         "required_contract_fields": report.get("required_contract_field_count"),
                         "preflight_checks": len(report.get("checks") or []),
                         "limitation": "Traceability and reference checks only; not proof of scientific-design validity."}

    def log(self, stage, message, **fields):
        row = {"time": now(), "stage": stage, "message": message, **fields}
        with (self.output / "run.log").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(jsonable(row), ensure_ascii=False) + "\n")

    def resolve_input(self, relative):
        path = (self.input / relative).resolve()
        try:
            path.relative_to(self.input)
        except ValueError:
            raise ValueError("Source path escapes input directory: " + relative)
        if not path.is_file():
            raise FileNotFoundError(relative)
        return path

    def checkpoint(self, status="running"):
        values, gaps = self.materialize_contract()
        descriptive = [a for a in self.analyses.values() if a.get("type") == "descriptive"]
        defaults_status = "partial" if self.errors or self.pending_human or gaps or any(
            a.get("status") in ("failed", "limited") for a in self.analyses.values()) else status
        if status != "running":
            status = defaults_status
        self.result = {"schema_version": "design-aware-statistical-result/v1",
                       "case_id": self.case_id, "status": status,
                       "title": self.plan.get("title"),
                       "sources": self.sources, "quality": self.quality, "changes": self.changes,
                       "analyses": self.analyses, "figures": self.figures,
                       "planning": self.planning,
                       "artifacts": {"cleaned_data": ["cleaned/" + s["id"] + ".csv" for s in self.sources],
                                     "report": "report.md" if (self.output / "report.md").is_file() else None,
                                     "plan_review": "plan_review.md" if self.preflight else None,
                                     "task_contract": "analysis/task_contract.json" if self.preflight else None,
                                     "interpretation_index": "analysis/interpretation_index.json" if (self.output / "analysis" / "interpretation_index.json").is_file() else None,
                                     "figures": self.figures,
                                     "analysis_tables": [a.get("table") for a in self.analyses.values() if a.get("table")]},
                       "errors": self.errors, "warnings": self.warnings,
                       "uncertainties": self.warnings + [a.get("warnings", []) for a in self.analyses.values()],
                       "pending_human": self.pending_human, "contract_gaps": gaps,
                       "output_contract": values,
                       "runtime": {"python": platform.python_version(), "numpy": np.__version__,
                                   "pandas": pd.__version__, "scipy": scipy.__version__,
                                   "statsmodels": statsmodels.__version__,
                                   "platform": platform.platform(), "plan_sha256": sha256(self.plan_path),
                                   "seed": self.seed, "bootstrap_samples": self.bootstrap_samples,
                                   "updated_at": now()},
                       **values}
        # These cannot be overridden by contract aliases.
        self.result["case_id"] = self.case_id
        self.result["status"] = status
        write_json(self.output / "result.json", self.result)

    def load(self):
        for source in self.plan.get("sources", []):
            source_id = str(source["id"])
            path = self.resolve_input(source["path"])
            kind = source.get("type", path.suffix.lstrip(".")).lower()
            snapshot = self.work / "snapshots" / (source_id + path.suffix)
            shutil.copy2(path, snapshot)
            query = None
            if kind in ("csv", "tsv"):
                frame = pd.read_csv(path, encoding=source.get("encoding", "utf-8-sig"),
                                    sep="\t" if kind == "tsv" else source.get("delimiter", ","))
            elif kind == "json":
                frame = pd.read_json(path)
            elif kind == "sqlite":
                uri = "file:" + str(path).replace("?", "%3f").replace("#", "%23") + "?mode=ro"
                connection = sqlite3.connect(uri, uri=True)
                try:
                    if source.get("query"):
                        query = str(source["query"])
                        if not re.match(r"^\s*(select|with)\b", query, re.I):
                            raise ValueError("Only SELECT/WITH queries are accepted")
                    else:
                        table = str(source["table"]).replace('"', '""')
                        query = 'SELECT * FROM "' + table + '"'
                    frame = pd.read_sql_query(query, connection)
                finally:
                    connection.close()
                (self.output / "analysis" / (source_id + ".sql")).write_text(query + "\n", encoding="utf-8")
            else:
                raise ValueError("Unsupported source type: " + str(kind))
            raw = frame.copy()
            full_duplicates = frame.duplicated(keep="first")
            key_columns = source.get("key_columns") or []
            key_duplicates = frame.duplicated(subset=key_columns, keep=False) if key_columns else pd.Series(False, index=frame.index)
            quality = {"source_id": source_id, "raw_rows": len(frame), "raw_columns": list(frame.columns),
                       "missing_cells": {str(c): int(frame[c].isna().sum()) for c in frame.columns},
                       "exact_duplicate_rows_beyond_first": int(full_duplicates.sum()),
                       "exact_duplicate_row_indices": frame.index[full_duplicates].tolist()[:1000],
                       "key_columns": key_columns,
                       "rows_with_duplicate_keys": int(key_duplicates.sum()),
                       "outliers": {}, "duplicate_policy": source.get("duplicate_policy", "report")}
            policy = source.get("duplicate_policy", "report")
            if policy == "drop_exact_first":
                affected = frame.index[full_duplicates].tolist()
                frame = frame.loc[~full_duplicates].copy()
                self.changes.append({"source_id": source_id, "operation": "drop_exact_duplicate_rows",
                                     "rows_before": len(raw), "rows_after": len(frame),
                                     "affected_row_indices": affected,
                                     "authorization": "explicit source duplicate_policy"})
            elif policy != "report":
                raise ValueError("duplicate_policy must be 'report' or 'drop_exact_first'")
            if policy == "report" and full_duplicates.any():
                quality["warning"] = "Exact duplicates retained; no silent deduplication. Exclude them only with task authorization."
            for column in frame.columns:
                if pd.api.types.is_numeric_dtype(frame[column]):
                    values = frame[column].dropna()
                    if len(values) >= 4:
                        q1, q3 = values.quantile([.25, .75])
                        iqr = q3 - q1
                        mask = (frame[column] < q1 - 1.5 * iqr) | (frame[column] > q3 + 1.5 * iqr)
                        quality["outliers"][str(column)] = {"rule": "outside [Q1-1.5 IQR, Q3+1.5 IQR]",
                            "count": int(mask.fillna(False).sum()),
                            "row_indices": frame.index[mask.fillna(False)].tolist()[:1000],
                            "action": "flagged_only_not_removed"}
            frame.to_csv(self.output / "cleaned" / (source_id + ".csv"), index=False, encoding="utf-8")
            self.datasets[source_id] = frame
            self.sources.append({"id": source_id, "path": source["path"], "type": kind,
                                 "sha256": sha256(path), "snapshot": str(snapshot),
                                 "rows_raw": len(raw), "rows_after_duplicate_policy": len(frame),
                                 "query": query})
            self.quality.append(quality)
            self.log("load", "source loaded", source=source_id, rows=len(frame), duplicates=int(full_duplicates.sum()))

    def unit(self, column):
        value = (self.plan.get("units") or {}).get(column)
        return str(value) if value not in (None, "") else None

    def analysis_frame(self, spec, columns):
        frame = self.datasets[spec["dataset"]]
        missing = {column: int(frame[column].isna().sum()) for column in columns}
        clean = frame[columns].dropna().copy()
        handling = {"policy": "analysis-specific available/complete cases; missing never converted to zero",
                    "rows_before": len(frame), "rows_after": len(clean),
                    "rows_excluded": len(frame) - len(clean), "missing_by_column_before": missing,
                    "required_columns": columns}
        if len(frame) != len(clean):
            handling["warning"] = "Rows with missing required fields were excluded from this analysis only and counted here."
        return clean, handling

    def numeric(self, frame, column):
        converted = pd.to_numeric(frame[column], errors="coerce")
        invalid = int((converted.isna() & frame[column].notna()).sum())
        if invalid:
            self.warnings.append(f"{column}: {invalid} nonmissing value(s) could not be parsed as numeric and were excluded from numeric analysis.")
        return converted

    def run_descriptive(self, spec):
        frame = self.datasets[spec["dataset"]]
        columns = spec.get("columns") or [c for c in frame.columns if pd.api.types.is_numeric_dtype(frame[c])]
        group = spec.get("group_by")
        required = list(columns) + ([group] if group else [])
        subset = frame[required]
        rows = []
        for column in columns:
            converted = self.numeric(frame, column)
            work = frame[[group]].copy() if group else pd.DataFrame(index=frame.index)
            work["value"] = converted
            groups = work.groupby(group, dropna=False, sort=False) if group else [(None, work)]
            for label, part in groups:
                values = part["value"].dropna().to_numpy(float)
                rows.append({"group": label, "column": column, "unit": self.unit(column),
                             "missing_in_group": int(part["value"].isna().sum()),
                             "missing_in_source": int(frame[column].isna().sum()), **describe(values, self.confidence)})
        return {"type": "descriptive", "status": "completed", "columns": columns,
                "group_by": group, "units": {c: self.unit(c) for c in columns},
                "rows": rows, "missing_handling": {
                    "source_rows": len(frame), "missing_by_column": {c: int(subset[c].isna().sum()) for c in columns},
                    "policy": "per-variable available cases; no zero filling or silent listwise deletion"},
                "warnings": ["IQR outliers are flagged in source quality, not automatically removed."]}, pd.DataFrame(rows)

    def run_independent(self, spec):
        outcome, group = spec["outcome"], spec["group"]
        clean, handling = self.analysis_frame(spec, [outcome, group])
        clean[outcome] = self.numeric(clean, outcome)
        clean = clean.dropna(subset=[outcome])
        order = spec.get("group_order") or list(pd.unique(clean[group]))
        arrays = [clean.loc[clean[group] == label, outcome].to_numpy(float) for label in order]
        if any(len(a) == 0 for a in arrays):
            raise ValueError("group_order includes an empty group")
        unit = self.unit(outcome)
        result = independent_groups(arrays, order, spec.get("method", "auto"),
            spec.get("measurement_level", "continuous"), self.confidence, self.seed,
            self.bootstrap_samples, spec.get("pairwise", True), unit)
        result.update({"dataset": spec["dataset"], "outcome": outcome, "group": group,
                       "design": "independent", "missing_handling": handling})
        if unit is None:
            result["warnings"].append("Outcome unit is not confirmed; numerical inference is shown but domain interpretation is limited.")
            self.pending_human.append(f"Confirm unit for {outcome}.")
        table = pd.DataFrame(result["descriptives"])
        return result, table

    def run_paired(self, spec):
        outcome = spec.get("outcome")
        if spec.get("design") == "paired_wide":
            before_col, after_col = spec["before"], spec["after"]
            clean, handling = self.analysis_frame(spec, [before_col, after_col])
            before = self.numeric(clean, before_col)
            after = self.numeric(clean, after_col)
            valid = before.notna() & after.notna()
            before, after = before[valid].to_numpy(float), after[valid].to_numpy(float)
            handling["rows_after_numeric_parse"] = len(before)
            outcome = outcome or after_col
            unit = self.unit(outcome) or self.unit(after_col)
        elif spec.get("design") == "paired_long":
            outcome, group, subject = spec["outcome"], spec["group"], spec["subject_id"]
            before_label, after_label = spec["condition_before"], spec["condition_after"]
            clean, handling = self.analysis_frame(spec, [outcome, group, subject])
            clean[outcome] = self.numeric(clean, outcome)
            clean = clean.dropna(subset=[outcome])
            pair_counts = clean.groupby([subject, group], dropna=False).size()
            if (pair_counts > 1).any():
                raise ValueError("Duplicate subject-condition rows found; paired mapping is ambiguous and was not collapsed silently")
            wide = clean.pivot(index=subject, columns=group, values=outcome)
            if before_label not in wide or after_label not in wide:
                raise ValueError("Both condition_before and condition_after must be observed")
            wide = wide[[before_label, after_label]].dropna()
            before, after = wide[before_label].to_numpy(float), wide[after_label].to_numpy(float)
            handling["complete_matched_pairs"] = len(wide)
            unit = self.unit(outcome)
        else:
            raise ValueError("Paired analysis requires design='paired_wide' or 'paired_long'")
        result = paired(before, after, spec.get("method", "auto"),
                        spec.get("measurement_level", "continuous"), self.confidence,
                        self.seed, self.bootstrap_samples, unit)
        result.update({"dataset": spec["dataset"], "outcome": outcome,
                       "design": spec.get("design"), "missing_handling": handling})
        if unit is None:
            result["warnings"].append("Outcome unit is not confirmed; numerical inference is shown but domain interpretation is limited.")
            self.pending_human.append(f"Confirm unit for {outcome}.")
        rows = []
        for label, summary in result["descriptives"].items():
            rows.append({"variable": label, **summary})
        return result, pd.DataFrame(rows)

    def run_categorical(self, spec):
        row, column = spec["row"], spec["column"]
        clean, handling = self.analysis_frame(spec, [row, column])
        row_order = spec.get("row_order") or list(pd.unique(clean[row]))
        col_order = spec.get("column_order") or list(pd.unique(clean[column]))
        table = pd.crosstab(clean[row], clean[column]).reindex(index=row_order, columns=col_order, fill_value=0)
        result = categorical(table.to_numpy(), spec.get("method", "auto"), self.confidence,
                             self.seed, self.bootstrap_samples)
        result.update({"dataset": spec["dataset"], "row": row, "column": column,
                       "row_levels": row_order, "column_levels": col_order,
                       "missing_handling": handling})
        export = table.reset_index()
        return result, export

    def run_correlation(self, spec):
        x, y = spec["x"], spec["y"]
        clean, handling = self.analysis_frame(spec, [x, y])
        clean[x], clean[y] = self.numeric(clean, x), self.numeric(clean, y)
        clean = clean.dropna(subset=[x, y])
        result = correlation(clean[x].to_numpy(float), clean[y].to_numpy(float),
            spec.get("method", "auto"), spec.get("measurement_level", "continuous"),
            self.confidence, self.seed, self.bootstrap_samples, self.unit(x), self.unit(y))
        result.update({"dataset": spec["dataset"], "x": x, "y": y, "missing_handling": handling})
        table = pd.DataFrame([{"x": x, "y": y, "n": result.get("n"),
                               "method": result.get("method"), "estimate": (result.get("effect_size") or {}).get("value"),
                               "p_value": result.get("p_value")}])
        return result, table

    def run_analyses(self):
        for spec in self.plan.get("analyses", []):
            analysis_id = str(spec["id"])
            try:
                kind = spec.get("type")
                if kind == "descriptive":
                    result, table = self.run_descriptive(spec)
                elif kind == "group_comparison" and spec.get("design") == "independent":
                    result, table = self.run_independent(spec)
                elif kind == "group_comparison" and str(spec.get("design", "")).startswith("paired"):
                    result, table = self.run_paired(spec)
                elif kind == "categorical_association":
                    result, table = self.run_categorical(spec)
                elif kind == "correlation":
                    result, table = self.run_correlation(spec)
                else:
                    raise ValueError("Unknown analysis type or missing explicit design: " + str(kind))
                relative_json = "analysis/" + analysis_id + ".json"
                relative_csv = "analysis/" + analysis_id + ".csv"
                table.to_csv(self.output / relative_csv, index=False, encoding="utf-8")
                result["table"] = relative_csv
                result["interpretation_record"] = build_interpretation_record(analysis_id, result)
                write_json(self.output / relative_json, result)
                self.analyses[analysis_id] = result
                self.log("analysis", "completed", id=analysis_id, status=result.get("status"), method=result.get("method"))
            except Exception as exc:
                message = type(exc).__name__ + ": " + str(exc)
                self.errors.append({"stage": "analysis", "id": analysis_id, "error": message})
                failed = {"type": spec.get("type"), "status": "failed", "error": message}
                failed["interpretation_record"] = build_interpretation_record(analysis_id, failed)
                write_json(self.output / "analysis" / (analysis_id + ".json"), failed)
                self.analyses[analysis_id] = failed
                self.log("analysis", "failed", id=analysis_id, error=message, traceback=traceback.format_exc())
            self.checkpoint("running")

    def write_interpretation_index(self):
        records = {analysis_id: result.get("interpretation_record")
                   for analysis_id, result in self.analyses.items()}
        write_json(self.output / "analysis" / "interpretation_index.json", records)

    def render_figures(self):
        specs = self.plan.get("figures") or []
        if not specs:
            return
        os.environ.setdefault("MPLCONFIGDIR", str(self.work / "matplotlib"))
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        for spec in specs:
            try:
                frame = self.datasets[spec["dataset"]]
                fig, ax = plt.subplots(figsize=(7, 4.8), dpi=150)
                kind = spec.get("type")
                if kind == "group":
                    outcome, group = spec["outcome"], spec["group"]
                    order = spec.get("group_order") or list(pd.unique(frame[group].dropna()))
                    arrays = [pd.to_numeric(frame.loc[frame[group] == g, outcome], errors="coerce").dropna().to_numpy() for g in order]
                    ax.boxplot(arrays, tick_labels=[str(g) for g in order])
                    rng = np.random.default_rng(self.seed)
                    for index, values in enumerate(arrays, 1):
                        jitter = rng.uniform(-.08, .08, len(values))
                        ax.scatter(np.full(len(values), index) + jitter, values, s=16, alpha=.65)
                    ax.set_ylabel(outcome + (" (" + self.unit(outcome) + ")" if self.unit(outcome) else " [unit unconfirmed]"))
                    ax.set_xlabel(group)
                elif kind == "paired":
                    before, after = spec["before"], spec["after"]
                    clean = frame[[before, after]].dropna()
                    for row in clean.itertuples(index=False):
                        ax.plot([0, 1], [row[0], row[1]], color="#777777", alpha=.45, marker="o")
                    ax.set_xticks([0, 1], [before, after])
                    unit = self.unit(after)
                    ax.set_ylabel("Value" + (" (" + unit + ")" if unit else " [unit unconfirmed]"))
                elif kind == "categorical":
                    row, column = spec["row"], spec["column"]
                    table = pd.crosstab(frame[row], frame[column], normalize="index")
                    bottom = np.zeros(len(table))
                    for level in table.columns:
                        ax.bar(table.index.astype(str), table[level], bottom=bottom, label=str(level))
                        bottom += table[level].to_numpy()
                    ax.set_ylabel("Within-row proportion")
                    ax.set_xlabel(row)
                    ax.legend(title=column)
                elif kind == "histogram":
                    values = pd.to_numeric(frame[spec["column"]], errors="coerce").dropna()
                    ax.hist(values, bins=int(spec.get("bins", 20)))
                    ax.set_xlabel(spec["column"])
                    ax.set_ylabel("Count")
                else:
                    raise ValueError("Unsupported figure type: " + str(kind))
                ax.set_title(spec.get("title") or spec["id"])
                fig.tight_layout()
                relative = "figures/" + spec["id"] + ".png"
                editable = "figures/" + spec["id"] + ".svg"
                fig.savefig(self.output / relative, dpi=180)
                fig.savefig(self.output / editable)
                plt.close(fig)
                self.figures.append({"id": spec["id"], "type": kind, "path": relative,
                                     "editable": editable, "source": spec["dataset"]})
            except Exception as exc:
                self.errors.append({"stage": "figure", "id": spec.get("id"),
                                    "error": type(exc).__name__ + ": " + str(exc)})
                self.log("figure", "failed", id=spec.get("id"), traceback=traceback.format_exc())

    def resolve_reference(self, value):
        if not isinstance(value, str) or not value.startswith("$"):
            if isinstance(value, dict):
                return {k: self.resolve_reference(v) for k, v in value.items()}
            if isinstance(value, list):
                return [self.resolve_reference(v) for v in value]
            return value
        parts = value[1:].split(".")
        if parts[0] == "analysis" and len(parts) >= 2:
            current = self.analyses.get(parts[1])
            for part in parts[2:]:
                current = current.get(part) if isinstance(current, dict) else None
            return current
        if parts[0] == "artifact":
            return get_path(self.result.get("artifacts", {}), ".".join(parts[1:]))
        return None

    def materialize_contract(self):
        if not self.contract:
            return {}, []
        explicit = self.resolve_reference(self.plan.get("contract_values") or {})
        defaults = {"case_id": self.case_id, "status": self.result.get("status", "running"),
                    "analyses": self.analyses, "analysis_results": self.analyses,
                    "statistical_results": self.analyses, "summary_statistics": [a for a in self.analyses.values() if a.get("type") == "descriptive"],
                    "descriptive_statistics": [a for a in self.analyses.values() if a.get("type") == "descriptive"],
                    "effect_sizes": {k: v.get("effect_size") for k, v in self.analyses.items()},
                    "confidence_intervals": {k: {"estimate": v.get("estimate"), "effect_size": v.get("effect_size")} for k, v in self.analyses.items()},
                    "interpretations": {k: v.get("interpretation") for k, v in self.analyses.items()},
                    "sources": self.sources, "quality": self.quality, "changes": self.changes,
                    "cleaning_ledger": self.changes, "cleaned_data": ["cleaned/" + s["id"] + ".csv" for s in self.sources],
                    "report": "report.md" if (self.output / "report.md").is_file() else None,
                    "figures": self.figures, "uncertainties": self.warnings,
                    "pending_human": self.pending_human}
        materialized, gaps = {}, []
        for path, spec in contract_leaves(self.contract):
            value = get_path(explicit, path)
            if value is None:
                value = get_path(defaults, path)
            if value is None and path in self.analyses:
                value = self.analyses[path]
            if value is None:
                leaf = path.split(".")[-1]
                normalized = re.sub(r"[^a-z0-9]+", "_", leaf.lower()).strip("_")
                for key, candidate in defaults.items():
                    if normalized == key:
                        value = candidate
                        break
            set_path(materialized, path, value)
            if required(spec) and value is None:
                gaps.append(path)
        if isinstance(self.contract, dict) and not (set(self.contract) == {"fields"} or "properties" in self.contract):
            for key, spec in self.contract.items():
                if key not in materialized:
                    value = get_path(explicit, key)
                    if value is None:
                        value = defaults.get(key)
                    materialized[key] = value
                    if required(spec) and value is None:
                        gaps.append(key)
        return materialized, sorted(set(gaps))

    def write_report(self):
        lines = ["# " + str(self.plan.get("title") or "Statistical analysis"), "",
                 "This report is generated from the current inputs and saved plan; it is not a prepared case answer.", "",
                 "## Task/contract traceability", "",
                 f"Preflight: `{self.planning.get('preflight_status')}`; exact task requirements bound: "
                 f"{self.planning.get('bound_requirements')}/{self.planning.get('task_requirements')}. "
                 "See `plan_review.md` and `analysis/task_contract.json`. These checks do not validate scientific design.", "",
                 "## Inputs and units", ""]
        for source in self.sources:
            lines.append(f"- `{source['id']}`: `{source['path']}`, SHA-256 `{source['sha256']}`, {source['rows_raw']} raw rows.")
        lines += ["", "Declared units: `" + json.dumps(self.plan.get("units") or {}, ensure_ascii=False) + "`.", "",
                  "## Data quality and changes", ""]
        lines.append(md_table([{k: q.get(k) for k in ("source_id", "raw_rows", "exact_duplicate_rows_beyond_first", "rows_with_duplicate_keys", "duplicate_policy")} for q in self.quality]))
        lines += ["", "Missingness, numeric coercion and IQR flags are retained in `result.json`; outliers are not removed automatically.", "",
                  "## Statistical results", ""]
        for analysis_id, result in self.analyses.items():
            lines += ["### " + analysis_id, ""]
            record = result.get("interpretation_record")
            if record:
                lines += ["#### Interpretation card", "", record["narrative"], "",
                          "Arithmetic directions: `" + json.dumps(record["direction"], ensure_ascii=False) + "`.",
                          "Units: `" + json.dumps(record["units"], ensure_ascii=False) + "`.", ""]
            else:
                lines += ["Interpretation card missing; QA must reject this output.", ""]
            if result.get("status") == "failed":
                lines += ["Failed: " + result.get("error", "unknown error"), ""]
                continue
            lines.append(f"Status: `{result.get('status')}`. Design: `{result.get('design', result.get('type'))}`. Method: `{result.get('method', 'descriptive')}`.")
            if result.get("selection_reason"):
                lines.append("Selection: " + result["selection_reason"])
            if result.get("p_value") is not None:
                lines.append(f"Test statistic={result.get('statistic')}; df={result.get('df')}; p={result['p_value']:.7g}.")
            lines += ["", "Missing handling: `" + json.dumps(jsonable(result.get("missing_handling")), ensure_ascii=False) + "`", ""]
            table_path = self.output / result["table"] if result.get("table") else None
            if table_path and table_path.is_file():
                lines.append(md_table(pd.read_csv(table_path)))
            if result.get("pairwise"):
                lines += ["", "Pairwise results (adjusted p-values and intervals):", ""]
                compact = [{k: row.get(k) for k in ("contrast", "method", "estimate", "p_raw", "p_adjusted", "adjustment")} for row in result["pairwise"]]
                lines.append(md_table(compact))
            if result.get("warnings"):
                lines += ["", "Warnings:"] + ["- " + str(w) for w in result["warnings"]]
            lines.append("")
        if self.figures:
            lines += ["## Figures", ""]
            for figure in self.figures:
                lines += ["### " + figure["id"], "", "![" + figure["id"] + "](" + figure["path"] + ")", ""]
        lines += ["## Limitations and pending human review", ""]
        limitations = self.warnings + self.pending_human + [w for a in self.analyses.values() for w in a.get("warnings", [])]
        lines += ["- " + str(x) for x in limitations] if limitations else ["No additional limitations recorded; this does not prove assumptions or causality."]
        lines += ["", "## Reproduction", "",
                  "Run `discover.py`, review the generated plan, execute `analyze.py`, then run `verify.py`. Input hashes, package versions, seed, cleaning changes, analysis tables and SQL are retained.", ""]
        (self.output / "report.md").write_text("\n".join(lines), encoding="utf-8")

    def run(self):
        self.checkpoint("running")
        try:
            self.check_preflight()
            self.checkpoint("running")
            self.load()
            self.checkpoint("running")
            self.run_analyses()
            self.write_interpretation_index()
            self.render_figures()
            self.write_report()
            _, gaps = self.materialize_contract()
            for gap in gaps:
                self.pending_human.append("Required output_contract field unresolved: " + gap)
            status = "partial" if self.errors or self.pending_human or gaps or any(
                a.get("status") in ("failed", "limited") for a in self.analyses.values()) else "completed"
            self.checkpoint(status)
            self.log("finalize", "finished", status=status, gaps=gaps)
            print(json.dumps({"status": status, "case_id": self.case_id, "analyses": len(self.analyses),
                              "contract_gaps": gaps, "errors": self.errors}, ensure_ascii=False))
            return 0 if status == "completed" else 2
        except Exception as exc:
            message = type(exc).__name__ + ": " + str(exc)
            stage = "runner" if self.preflight else "preflight"
            self.errors.append({"stage": stage, "error": message})
            self.log(stage, "failed", error=message, traceback=traceback.format_exc())
            self.checkpoint("partial")
            print(json.dumps({"status": "partial", "case_id": self.case_id, "errors": self.errors}, ensure_ascii=False))
            return 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--plan", required=True)
    args = parser.parse_args()
    runner = AnalysisRun(args.input, args.work, args.output, args.plan)
    return runner.run()


if __name__ == "__main__":
    sys.exit(main())

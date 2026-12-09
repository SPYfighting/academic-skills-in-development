#!/usr/bin/env python3
"""Execute an explicit, replayable scientific analysis plan."""
import argparse
import hashlib
import itertools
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

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
from scipy import stats
import statsmodels
import statsmodels.api as sm
from statsmodels.formula.api import ols
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.stattools import jarque_bera

plt.rcParams["svg.fonttype"] = "none"


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def jsonable(obj):
    if isinstance(obj, dict):
        return {str(k): jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return None if not np.isfinite(obj) else float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, float):
        return None if not math.isfinite(obj) else obj
    if isinstance(obj, (pd.Timestamp, datetime)):
        return obj.isoformat()
    if obj is pd.NA or obj is pd.NaT:
        return None
    return obj


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(jsonable(obj), ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def md_table(rows, columns=None):
    if isinstance(rows, pd.DataFrame):
        df = rows
    else:
        if not rows:
            return "_No rows._"
        df = pd.DataFrame(rows)
    if columns:
        df = df[[c for c in columns if c in df.columns]]
    if df.empty:
        return "_Empty table._"
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |",
             "| " + " | ".join("---" for _ in cols) + " |"]
    for _, row in df.iterrows():
        vals = []
        for v in row.tolist():
            if pd.isna(v):
                vals.append("")
            elif isinstance(v, float):
                vals.append(f"{v:.6g}")
            else:
                vals.append(str(v).replace("|", "\\|"))
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


CONTRACT_META_KEYS = {"type", "required", "description", "format", "items", "enum",
                      "example", "value", "default", "nullable", "path", "filename", "file", "output", "artifact_path"}


def _contract_name(item):
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        return item.get("name") or item.get("key") or item.get("field")
    return None


def contract_leaves(contract, prefix=""):
    """Conservatively flatten only clear nested result objects."""
    if isinstance(contract, dict):
        if CONTRACT_META_KEYS.intersection(contract.keys()):
            return [(prefix.strip("."), contract)]
        leaves = []
        for key, value in contract.items():
            leaves.extend(contract_leaves(value, (prefix + "." + str(key)).strip(".")))
        return leaves
    if isinstance(contract, list):
        if prefix:
            return [(prefix.strip("."), contract)]
        return [(_contract_name(x), x) for x in contract if _contract_name(x)]
    return [(prefix.strip("."), contract)]


def lookup_path(mapping, path):
    if not isinstance(mapping, dict):
        return None
    if path in mapping:
        return mapping[path]
    cur = mapping
    for part in re.split(r"[./]", path):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def set_path(mapping, path, value):
    parts = re.split(r"[./]", path)
    cur = mapping
    for part in parts[:-1]:
        nxt = cur.get(part)
        if not isinstance(nxt, dict):
            nxt = {}
            cur[part] = nxt
        cur = nxt
    cur[parts[-1]] = value


def is_required(spec):
    return spec.get("required", True) is not False if isinstance(spec, dict) else True


def alias_default(key, defaults):
    norm = re.sub(r"[^a-z0-9]+", "_", str(key).lower()).strip("_")
    if "report" in norm or "markdown" in norm:
        return defaults.get("report")
    if "figure" in norm or "plot" in norm or "chart" in norm:
        return defaults.get("figures")
    if "clean" in norm:
        return defaults.get("cleaned_data")
    if "group" in norm or "compare" in norm:
        return defaults.get("group_comparison")
    if "correl" in norm:
        return defaults.get("correlation")
    if "regress" in norm or "model" in norm:
        return defaults.get("regression")
    if "query" in norm or "sql" in norm:
        return defaults.get("query_result")
    if "quality" in norm or norm.startswith("qa") or "valid" in norm:
        return defaults.get("quality")
    if "change" in norm or "ledger" in norm:
        return defaults.get("changes")
    if "source" in norm or "input" in norm:
        return defaults.get("sources")
    if "stat" in norm or "summar" in norm or "result" in norm or "analysis" in norm:
        return defaults.get("analysis_results")
    return None


def materialize_contract(contract, values, artifacts, defaults):
    materialized, gaps = {}, []
    for path, spec in contract_leaves(contract):
        if not path:
            continue
        value = lookup_path(values, path)
        if value is None:
            value = lookup_path(artifacts, path)
        if value is None:
            leaf = path.split(".")[-1]
            value = defaults.get(leaf)
            if value is None:
                value = alias_default(leaf, defaults)
        set_path(materialized, path, value)
        if is_required(spec) and value is None:
            gaps.append(path)
    # Top-level keys are authoritative even when the contract is nested.
    if isinstance(contract, dict):
        for key, spec in contract.items():
            if key not in materialized:
                value = lookup_path(values, key)
                if value is None:
                    value = lookup_path(artifacts, key)
                if value is None:
                    value = defaults.get(key)
                if value is None:
                    value = alias_default(key, defaults)
                materialized[key] = value
                if is_required(spec) and value is None:
                    gaps.append(str(key))
    return materialized, gaps


def required_top_level_gaps(contract, materialized):
    if isinstance(contract, dict):
        return [str(k) for k, spec in contract.items() if is_required(spec) and materialized.get(k) is None]
    if isinstance(contract, list):
        return [str(_contract_name(x)) for x in contract if _contract_name(x) and materialized.get(_contract_name(x)) is None]
    return []


class Runner:
    def __init__(self, input_dir, work_dir, output_dir, plan_path):
        self.inp = Path(input_dir).resolve()
        self.work = Path(work_dir).resolve()
        self.out = Path(output_dir).resolve()
        self.plan_path = Path(plan_path).resolve()
        self.plan = read_json(self.plan_path)
        self.profile_path = self.work / "case_profile.json"
        if not self.profile_path.is_file():
            subprocess.run([sys.executable, str(Path(__file__).with_name("discover.py")),
                            "--input", str(self.inp), "--work", str(self.work)], check=True)
        self.profile = read_json(self.profile_path)
        self.case_id = str(self.profile.get("case_id"))
        if str(self.plan.get("case_id")) != self.case_id:
            raise ValueError("plan case_id does not match discovered case_id")
        self.contract = self.profile.get("output_contract")
        self.datasets = {}
        self.artifacts = {"cleaned": [], "analyses": [], "figures": [], "reports": [], "qa": []}
        self.cleaning_ledger = []
        self.analysis_results = {}
        self.figure_results = []
        self.errors = []
        self.uncertainties = list(self.plan.get("uncertainties") or [])
        self.pending_human = list(self.plan.get("pending_human") or [])
        self.log_lines = []
        self.result = {}
        self.contract_gaps = []
        self.required_contract_gaps = []
        self.requirements_matrix = []
        self.auto_conclusions = []
        self.answer = None
        self.answer_source = None
        self.contract_path_copies = []
        self.out.mkdir(parents=True, exist_ok=True)
        self.work.mkdir(parents=True, exist_ok=True)
        (self.out / "cleaned").mkdir(exist_ok=True)
        (self.out / "analysis").mkdir(exist_ok=True)
        (self.out / "figures").mkdir(exist_ok=True)
        (self.work / "raw").mkdir(exist_ok=True)

    def log(self, stage, message, **fields):
        row = {"time": utc_now(), "stage": stage, "message": str(message), **fields}
        self.log_lines.append(row)
        with (self.out / "run.log").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(jsonable(row), ensure_ascii=False) + "\n")

    def evaluate_requirements(self):
        matrix = []
        analysis_ids = set(self.analysis_results)
        for req in self.plan.get("requirements") or []:
            evidence = []
            for item in req.get("evidence") or []:
                item = str(item)
                if item in analysis_ids:
                    evidence.append({"reference": item, "kind": "analysis", "resolved": True})
                elif (self.out / item).is_file():
                    evidence.append({"reference": item, "kind": "artifact", "resolved": True})
                elif (self.inp / item).is_file():
                    evidence.append({"reference": item, "kind": "source", "resolved": True})
                else:
                    evidence.append({"reference": item, "kind": "pending", "resolved": False})
            matrix.append({"id": str(req.get("id") or len(matrix) + 1),
                           "requirement": req.get("requirement") or req.get("description"),
                           "evidence": evidence,
                           "advisory": True})
        return matrix

    def checkpoint(self, status="running"):
        descriptive = next((v for v in self.analysis_results.values() if v.get("type") == "descriptive"), None)
        comparison = next((v for v in self.analysis_results.values() if v.get("type") == "group_compare"), None)
        correlation = next((v for v in self.analysis_results.values() if v.get("type") == "correlation"), None)
        regression = next((v for v in self.analysis_results.values() if v.get("type") == "regression"), None)
        query_result = next((v for v in self.analysis_results.values() if v.get("type") == "sql"), None)
        defaults = {
            "cleaned_data": [x["path"] for x in self.artifacts["cleaned"]],
            "analysis_results": self.analysis_results,
            "statistical_results": self.analysis_results,
            "summary_statistics": descriptive,
            "group_comparison": comparison,
            "correlation": correlation,
            "regression": regression,
            "query_result": query_result,
            "cleaning_report": self.cleaning_ledger,
            "figures": [x["path"] for x in self.artifacts["figures"]],
            "report": "report.md" if (self.out / "report.md").is_file() else None,
            "sources": self.profile.get("files", []),
            "quality": {"status": status, "errors": self.errors},
            "changes": self.cleaning_ledger,
        }
        values, gaps = materialize_contract(
            self.contract,
            self.plan.get("contract_values", {}),
            self.plan.get("artifacts", {}),
            defaults,
        )
        self.contract_gaps = gaps
        self.required_contract_gaps = required_top_level_gaps(self.contract, values)
        self.requirements_matrix = self.evaluate_requirements()
        self.result = {
            "schema_version": "scientific-analysis-result/v1",
            "case_id": self.case_id,
            "status": status,
            "title": self.plan.get("title"),
            "output_contract": values,
            "summary": {
                "sources": len(self.plan.get("sources", [])),
                "cleaned_datasets": len(self.artifacts["cleaned"]),
                "analyses": len(self.artifacts["analyses"]),
                "figures": len(self.artifacts["figures"]),
            },
            "sources": self.profile.get("files", []),
            "cleaning": self.cleaning_ledger,
            "analyses": self.analysis_results,
            "figures": self.figure_results,
            "artifacts": self.artifacts,
            "errors": self.errors,
            "uncertainties": self.uncertainties,
            "pending_human": self.pending_human,
            "source_inventory": self.profile.get("files", []),
            "cleaning_ledger": self.cleaning_ledger,
            "analysis_details": self.analysis_results,
            "figure_details": self.figure_results,
            "artifact_inventory": self.artifacts,
            "error_details": self.errors,
            "uncertainty_details": self.uncertainties,
            "change_details": self.cleaning_ledger,
            "contract_gaps": self.contract_gaps,
            "required_contract_gaps": self.required_contract_gaps,
            "requirements_matrix": self.requirements_matrix,
            "auto_conclusions": self.auto_conclusions,
            "answer": self.answer,
            "answer_source": self.answer_source,
            "contract_path_copies": self.contract_path_copies,
            "runtime": {
                "python": platform.python_version(),
                "pandas": pd.__version__,
                "numpy": np.__version__,
                "scipy": scipy.__version__,
                "statsmodels": statsmodels.__version__,
                "matplotlib": matplotlib.__version__,
                "plan_sha256": sha256(self.plan_path),
                "updated_at": utc_now(),
            },
            **values,
        }
        write_json(self.out / "result.json", self.result)

    def resolve_source_path(self, rel):
        p = (self.inp / rel).resolve()
        try:
            p.relative_to(self.inp)
        except ValueError:
            raise ValueError("source path escapes input directory: " + rel)
        if not p.is_file():
            raise FileNotFoundError(rel)
        return p

    def load_sources(self):
        for src in self.plan.get("sources", []):
            sid = str(src["id"])
            path = self.resolve_source_path(src["path"])
            raw_dir = self.work / "raw"
            raw_dir.mkdir(exist_ok=True)
            snapshot = raw_dir / (sid + Path(path).suffix)
            shutil.copy2(path, snapshot)
            typ = str(src.get("type", path.suffix.lstrip("."))).lower()
            self.log("load", "loading source", source=sid, path=src["path"], type=typ,
                     sha256=sha256(path))
            if typ in ("csv", "tsv"):
                kwargs = {"encoding": src.get("encoding", "utf-8-sig")}
                if typ == "tsv":
                    kwargs["sep"] = "\t"
                elif src.get("delimiter"):
                    kwargs["sep"] = src["delimiter"]
                df = pd.read_csv(path, **kwargs)
            elif typ == "json":
                df = pd.read_json(path)
            elif typ == "sqlite":
                uri = "file:" + str(path).replace("?", "%3f").replace("#", "%23") + "?mode=ro"
                conn = sqlite3.connect(uri, uri=True)
                try:
                    if src.get("query"):
                        query = str(src["query"])
                    else:
                        table = str(src["table"]).replace('"', '""')
                        query = 'SELECT * FROM "' + table + '"'
                    df = pd.read_sql_query(query, conn)
                finally:
                    conn.close()
                (raw_dir / (sid + ".sql")).write_text(query + "\n", encoding="utf-8")
            else:
                raise ValueError("unsupported source type: " + typ)
            self.datasets[sid] = {"df": df, "source": src, "snapshot": str(snapshot),
                                  "input_sha256": sha256(path)}
            self.log("load", "source loaded", source=sid, rows=len(df), columns=list(df.columns))

    def clean(self):
        for sid, steps in (self.plan.get("cleaning") or {}).items():
            if sid not in self.datasets:
                raise KeyError("cleaning references unknown dataset: " + sid)
            df = self.datasets[sid]["df"].copy()
            for idx, step in enumerate(steps):
                op = step.get("op")
                before = len(df)
                affected = []
                cells_changed = 0
                details = {}
                self.log("clean", "starting operation", dataset=sid, step=idx, op=op)
                if op == "rename":
                    mapping = step.get("mapping") or {}
                    old_cols = set(df.columns)
                    df = df.rename(columns=mapping)
                    cells_changed = sum(1 for c in df.columns if c in mapping.values())
                    details["mapping"] = mapping
                elif op == "drop_duplicates":
                    subset = step.get("subset")
                    dup = df.duplicated(subset=subset, keep=step.get("keep", "first"))
                    affected = df.index[dup].tolist()
                    df = df.loc[~dup].copy()
                    details.update({"subset": subset, "keep": step.get("keep", "first")})
                elif op == "drop_na":
                    subset = step.get("subset")
                    mask = df.isna().any(axis=1) if step.get("how", "any") == "any" else df.isna().all(axis=1)
                    if subset:
                        mask = df[subset].isna().any(axis=1) if step.get("how", "any") == "any" else df[subset].isna().all(axis=1)
                    affected = df.index[mask].tolist()
                    df = df.loc[~mask].copy()
                    details.update({"subset": subset, "how": step.get("how", "any")})
                elif op == "filter":
                    col = step["column"]
                    op_name = step.get("op", "eq")
                    val = step.get("value")
                    if op_name == "eq": mask = df[col] == val
                    elif op_name == "ne": mask = df[col] != val
                    elif op_name == "gt": mask = df[col] > val
                    elif op_name == "gte": mask = df[col] >= val
                    elif op_name == "lt": mask = df[col] < val
                    elif op_name == "lte": mask = df[col] <= val
                    elif op_name == "in": mask = df[col].isin(val)
                    elif op_name == "not_in": mask = ~df[col].isin(val)
                    elif op_name == "contains": mask = df[col].astype(str).str.contains(str(val), regex=False, na=False)
                    else: raise ValueError("unsupported filter op: " + op_name)
                    affected = df.index[~mask].tolist()
                    df = df.loc[mask].copy()
                    details.update({"column": col, "op": op_name, "value": val})
                elif op == "to_numeric":
                    cols = step.get("columns", [])
                    old = df[cols].copy()
                    df[cols] = df[cols].apply(pd.to_numeric, errors=step.get("errors", "coerce"))
                    cells_changed = int((old.astype(str) != df[cols].astype(str)).sum().sum())
                    details["columns"] = cols
                elif op == "to_datetime":
                    cols = step.get("columns", [])
                    old = df[cols].copy()
                    df[cols] = df[cols].apply(pd.to_datetime, errors=step.get("errors", "coerce"))
                    cells_changed = int((old.astype(str) != df[cols].astype(str)).sum().sum())
                    details["columns"] = cols
                elif op == "strip_strings":
                    cols = step.get("columns", [])
                    for c in cols:
                        old = df[c].astype(str)
                        df[c] = old.str.strip()
                        cells_changed += int((old != df[c]).sum())
                    details["columns"] = cols
                elif op == "fill_na":
                    col = step["column"]
                    missing_mask = df[col].isna()
                    missing = int(missing_mask.sum())
                    if "value" in step:
                        fill = step["value"]
                    else:
                        strategy = step.get("strategy", "median")
                        if strategy == "mean": fill = df[col].mean()
                        elif strategy == "median": fill = df[col].median()
                        elif strategy == "mode": fill = df[col].mode(dropna=True).iloc[0]
                        else: raise ValueError("unsupported fill strategy: " + strategy)
                    df[col] = df[col].fillna(fill)
                    affected = df.index[missing_mask].tolist()
                    cells_changed = missing
                    details.update({"column": col, "fill_value": jsonable(fill), "strategy": step.get("strategy")})
                elif op == "flag_outliers":
                    cols = step.get("columns", [])
                    method = step.get("method", "iqr")
                    threshold = float(step.get("threshold", 1.5 if method == "iqr" else 3.0))
                    flags = {}
                    for c in cols:
                        s = pd.to_numeric(df[c], errors="coerce")
                        if method == "iqr":
                            q1, q3 = s.quantile([0.25, 0.75])
                            iqr = q3 - q1
                            mask = (s < q1 - threshold * iqr) | (s > q3 + threshold * iqr)
                        elif method == "zscore":
                            sd = s.std(ddof=0)
                            mask = ((s - s.mean()).abs() > threshold * sd) if sd and not pd.isna(sd) else pd.Series(False, index=df.index)
                        else:
                            raise ValueError("unsupported outlier method: " + method)
                        df[c + "__outlier"] = mask.fillna(False).astype(bool)
                        flags[c] = {"flagged": int(mask.sum()), "method": method, "threshold": threshold}
                    details["flags"] = flags
                else:
                    raise ValueError("unsupported cleaning op: " + str(op))
                row = {"dataset": sid, "step": idx, "op": op, "rows_before": before,
                       "rows_after": len(df), "rows_changed": before - len(df),
                       "cells_changed": cells_changed, "affected_rows": affected[:1000],
                       "affected_rows_truncated": len(affected) > 1000, "details": details,
                       "status": "completed"}
                self.cleaning_ledger.append(row)
                self.datasets[sid]["df"] = df
                self.log("clean", "operation completed", **row)
            rel = "cleaned/" + sid + ".csv"
            df.to_csv(self.out / rel, index=False, encoding="utf-8")
            self.artifacts["cleaned"].append({"id": sid, "path": rel, "rows": len(df),
                                               "columns": list(df.columns), "sha256": sha256(self.out / rel)})
            self.log("clean", "cleaned dataset saved", dataset=sid, path=rel, rows=len(df))
        write_json(self.out / "cleaning_ledger.json", self.cleaning_ledger)

    def describe(self, spec):
        df = self.datasets[spec["dataset"]]["df"]
        cols = spec.get("columns")
        if not cols:
            cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        group = spec.get("group_by")
        records = []
        groups = [(None, df)] if not group else df.groupby(group, dropna=False, sort=False)
        for g, sub in groups:
            for c in cols:
                s = pd.to_numeric(sub[c], errors="coerce").dropna()
                records.append({"group": g, "column": c, "n": len(s), "missing": int(sub[c].isna().sum()),
                                "mean": s.mean(), "sd": s.std(ddof=1), "median": s.median(),
                                "q1": s.quantile(.25), "q3": s.quantile(.75), "min": s.min(), "max": s.max()})
        return pd.DataFrame(records)

    def group_compare(self, spec):
        df = self.datasets[spec["dataset"]]["df"]
        numeric = spec["numeric"]
        group = spec["group"]
        sub = df[[numeric, group]].dropna().copy()
        sub[numeric] = pd.to_numeric(sub[numeric], errors="coerce")
        sub = sub.dropna()
        names = list(pd.unique(sub[group]))
        arrays = [sub.loc[sub[group] == g, numeric].to_numpy(dtype=float) for g in names]
        summaries = []
        for g, arr in zip(names, arrays):
            summaries.append({"group": g, "n": len(arr), "mean": np.mean(arr), "sd": np.std(arr, ddof=1) if len(arr) > 1 else None,
                              "median": np.median(arr), "q1": np.quantile(arr, .25), "q3": np.quantile(arr, .75)})
        assumptions = {"shapiro": [], "levene": None, "group_sizes": [len(a) for a in arrays]}
        for g, arr in zip(names, arrays):
            if len(arr) >= 3:
                try:
                    w, p = stats.shapiro(arr)
                    assumptions["shapiro"].append({"group": g, "W": w, "p": p})
                except Exception as exc:
                    assumptions["shapiro"].append({"group": g, "error": str(exc)})
        if len(arrays) >= 2:
            try:
                assumptions["levene"] = dict(zip(["statistic", "p"], stats.levene(*arrays, center="median")))
            except Exception as exc:
                assumptions["levene"] = {"error": str(exc)}
        requested = spec.get("test", "auto")
        normal_ok = all((x.get("p", 0) >= 0.05) for x in assumptions["shapiro"] if "p" in x)
        if requested == "auto":
            if len(arrays) == 2:
                method = "welch_ttest" if normal_ok else "mannwhitneyu"
            else:
                method = "anova" if normal_ok else "kruskal"
        else:
            method = {"ttest": "welch_ttest", "anova": "anova", "mannwhitney": "mannwhitneyu", "kruskal": "kruskal"}.get(requested, requested)
        result = {"type": "group_compare", "dataset": spec["dataset"], "numeric": numeric, "group": group, "groups": names,
                  "group_summaries": summaries, "assumptions": assumptions, "requested_test": requested,
                  "method": method, "n": int(len(sub))}
        if len(arrays) < 2:
            raise ValueError("group_compare needs at least two non-empty groups")
        if method == "welch_ttest":
            t, p = stats.ttest_ind(arrays[0], arrays[1], equal_var=False)
            diff = float(np.mean(arrays[0]) - np.mean(arrays[1]))
            se = math.sqrt(np.var(arrays[0], ddof=1) / len(arrays[0]) + np.var(arrays[1], ddof=1) / len(arrays[1]))
            df_w = se ** 4 / ((np.var(arrays[0], ddof=1) / len(arrays[0])) ** 2 / (len(arrays[0]) - 1) +
                              (np.var(arrays[1], ddof=1) / len(arrays[1])) ** 2 / (len(arrays[1]) - 1))
            ci = stats.t.interval(.95, df_w, loc=diff, scale=se)
            pooled = math.sqrt(((len(arrays[0]) - 1) * np.var(arrays[0], ddof=1) +
                                (len(arrays[1]) - 1) * np.var(arrays[1], ddof=1)) / (len(arrays[0]) + len(arrays[1]) - 2))
            d = diff / pooled if pooled else None
            result.update({"statistic": t, "p_value": p, "mean_difference": diff, "ci95": list(ci),
                           "effect_size": {"name": "cohen_d", "value": d}})
        elif method == "mannwhitneyu":
            u, p = stats.mannwhitneyu(arrays[0], arrays[1], alternative="two-sided")
            auc = u / (len(arrays[0]) * len(arrays[1]))
            result.update({"statistic": u, "p_value": p,
                           "effect_size": {"name": "rank_biserial", "value": 2 * auc - 1}})
        elif method == "anova":
            f, p = stats.f_oneway(*arrays)
            grand = np.mean(np.concatenate(arrays))
            ssb = sum(len(a) * (np.mean(a) - grand) ** 2 for a in arrays)
            sst = sum(((np.concatenate(arrays) - grand) ** 2))
            result.update({"statistic": f, "p_value": p,
                           "effect_size": {"name": "eta_squared", "value": ssb / sst if sst else None}})
            if spec.get("pairwise"):
                try:
                    tuk = pairwise_tukeyhsd(sub[numeric], sub[group])
                    result["pairwise_tukey"] = tuk._results_table.data
                except Exception as exc:
                    result["pairwise_error"] = str(exc)
        elif method == "kruskal":
            h, p = stats.kruskal(*arrays)
            k = len(arrays)
            result.update({"statistic": h, "p_value": p,
                           "effect_size": {"name": "epsilon_squared", "value": (h - k + 1) / (len(sub) - k) if len(sub) > k else None}})
        else:
            raise ValueError("unsupported group test: " + method)
        if spec.get("pairwise") and "pairwise_tukey" not in result:
            pairs, raw_p = [], []
            for i, j in itertools.combinations(range(len(arrays)), 2):
                if method in ("welch_ttest", "anova"):
                    stat, pv = stats.ttest_ind(arrays[i], arrays[j], equal_var=False)
                    test_name = "welch_ttest"
                else:
                    stat, pv = stats.mannwhitneyu(arrays[i], arrays[j], alternative="two-sided")
                    test_name = "mannwhitneyu"
                pairs.append({"group_a": names[i], "group_b": names[j], "test": test_name,
                              "statistic": stat, "p_raw": pv})
                raw_p.append(pv)
            if raw_p:
                adjusted = multipletests(raw_p, method="holm")[1]
                for row, padj in zip(pairs, adjusted):
                    row["p_holm"] = padj
            result["pairwise"] = pairs
        return pd.DataFrame(summaries), result

    def correlation(self, spec):
        df = self.datasets[spec["dataset"]]["df"]
        cols = spec.get("columns") or [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        method = "spearman" if str(spec.get("method", "pearson")).lower().startswith("sp") else "pearson"
        corr = df[cols].corr(method=method)
        pvals = pd.DataFrame(np.ones((len(cols), len(cols))), index=cols, columns=cols)
        ns = pd.DataFrame(np.zeros((len(cols), len(cols))), index=cols, columns=cols)
        for i, a in enumerate(cols):
            for j, b in enumerate(cols):
                pair = df[[a, b]].dropna()
                ns.loc[a, b] = len(pair)
                if i != j and len(pair) >= 3:
                    if method == "pearson": pvals.loc[a, b] = stats.pearsonr(pair[a], pair[b])[1]
                    else: pvals.loc[a, b] = stats.spearmanr(pair[a], pair[b])[1]
        return corr, {"method": method, "p_values": pvals.to_dict(), "pairwise_n": ns.to_dict()}

    def regression(self, spec):
        df = self.datasets[spec["dataset"]]["df"].copy()
        formula = spec.get("formula")
        if not formula:
            formula = "Q(" + json.dumps(spec["y"]) + ") ~ Q(" + json.dumps(spec["x"]) + ")"
        model = ols(formula, data=df).fit()
        ci = model.conf_int()
        rows = []
        for term in model.params.index:
            rows.append({"term": term, "coefficient": model.params[term], "std_error": model.bse[term],
                         "t": model.tvalues[term], "p_value": model.pvalues[term],
                         "ci95_low": ci.loc[term, 0], "ci95_high": ci.loc[term, 1]})
        diagnostics = {"n": int(model.nobs), "r_squared": model.rsquared, "adj_r_squared": model.rsquared_adj,
                       "f_p_value": model.f_pvalue, "aic": model.aic, "bic": model.bic}
        try:
            bp = het_breuschpagan(model.resid, model.model.exog)
            diagnostics["breusch_pagan"] = {"lm_stat": bp[0], "lm_p": bp[1], "f_stat": bp[2], "f_p": bp[3]}
        except Exception as exc:
            diagnostics["breusch_pagan_error"] = str(exc)
        try:
            jb = jarque_bera(model.resid)
            diagnostics["jarque_bera"] = {"stat": jb[0], "p": jb[1], "skew": jb[2], "kurtosis": jb[3]}
        except Exception as exc:
            diagnostics["jarque_bera_error"] = str(exc)
        return pd.DataFrame(rows), {"type": "regression", "formula": formula, "diagnostics": diagnostics}

    def run_analyses(self):
        for spec in self.plan.get("analyses", []):
            aid = str(spec["id"])
            typ = spec.get("type")
            self.log("analysis", "starting", analysis=aid, type=typ)
            try:
                if typ == "descriptive":
                    table, payload = self.describe(spec), {"type": typ, "dataset": spec["dataset"]}
                elif typ == "group_compare":
                    table, payload = self.group_compare(spec)
                elif typ == "correlation":
                    table, extra = self.correlation(spec)
                    payload = {"type": typ, "dataset": spec["dataset"], **extra}
                elif typ == "regression":
                    table, payload = self.regression(spec)
                elif typ == "sql":
                    path = self.resolve_source_path(spec["path"])
                    uri = "file:" + str(path).replace("?", "%3f").replace("#", "%23") + "?mode=ro"
                    conn = sqlite3.connect(uri, uri=True)
                    try:
                        table = pd.read_sql_query(spec["query"], conn)
                    finally:
                        conn.close()
                    payload = {"type": typ, "path": spec["path"], "query": spec["query"], "rows": len(table)}
                else:
                    raise ValueError("unsupported analysis type: " + str(typ))
                rel_json = "analysis/" + aid + ".json"
                rel_csv = "analysis/" + aid + ".csv"
                write_json(self.out / rel_json, payload)
                if isinstance(table, pd.DataFrame):
                    export_table = table if isinstance(table.index, pd.RangeIndex) else table.reset_index()
                    export_table.to_csv(self.out / rel_csv, index=False, encoding="utf-8")
                else:
                    table.to_csv(self.out / rel_csv, index=False, encoding="utf-8")
                self.analysis_results[aid] = {**payload, "json": rel_json, "csv": rel_csv,
                                               "sha256": sha256(self.out / rel_json)}
                self.artifacts["analyses"].append({"id": aid, "type": typ, "path": rel_json, "table": rel_csv})
                self.log("analysis", "completed", analysis=aid, rows=len(table))
            except Exception as exc:
                msg = type(exc).__name__ + ": " + str(exc)
                self.errors.append({"stage": "analysis", "id": aid, "error": msg})
                self.analysis_results[aid] = {"type": typ, "status": "failed", "error": msg}
                self.log("analysis", "failed", analysis=aid, error=msg, traceback=traceback.format_exc())
            self.checkpoint("partial" if self.errors else "running")

    def get_dataset(self, spec):
        if spec.get("analysis"):
            table = pd.read_csv(self.out / self.analysis_results[spec["analysis"]]["csv"])
            return table
        return self.datasets[spec["dataset"]]["df"].copy()

    def render_figures(self):
        for spec in self.plan.get("figures", []):
            fid = str(spec["id"])
            self.log("figure", "starting", figure=fid, type=spec.get("type"))
            try:
                df = self.get_dataset(spec)
                typ = spec.get("type")
                fig, ax = plt.subplots(figsize=tuple(spec.get("figsize", [7.2, 4.8])), dpi=150)
                if typ == "bar":
                    group = spec.get("x")
                    y = spec.get("y")
                    agg = spec.get("agg", "mean")
                    grouped = df.groupby(group, dropna=False)[y].agg(agg)
                    grouped.plot(kind="bar", ax=ax, color=spec.get("color", "#4C78A8"))
                    ax.set_ylabel(y)
                    ax.set_xlabel(group)
                elif typ == "box":
                    df.boxplot(column=spec["y"], by=spec["x"], ax=ax)
                    ax.set_ylabel(spec["y"])
                    ax.set_xlabel(spec["x"])
                    fig.suptitle("")
                elif typ == "scatter":
                    ax.scatter(df[spec["x"]], df[spec["y"]], alpha=float(spec.get("alpha", .7)),
                               c=spec.get("color", "#4C78A8"))
                    ax.set_xlabel(spec["x"]); ax.set_ylabel(spec["y"])
                elif typ == "line":
                    data = df.sort_values(spec["x"])
                    ax.plot(data[spec["x"]], data[spec["y"]], marker=spec.get("marker", "o"))
                    ax.set_xlabel(spec["x"]); ax.set_ylabel(spec["y"])
                elif typ == "histogram":
                    ax.hist(pd.to_numeric(df[spec["y"]], errors="coerce").dropna(), bins=int(spec.get("bins", 20)),
                            color=spec.get("color", "#4C78A8"))
                    ax.set_xlabel(spec["y"]); ax.set_ylabel("count")
                elif typ == "heatmap":
                    cols = spec.get("columns") or [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
                    method = "spearman" if str(spec.get("method", "pearson")).startswith("sp") else "pearson"
                    mat = df[cols].corr(method=method)
                    im = ax.imshow(mat, vmin=-1, vmax=1, cmap="coolwarm")
                    for i in range(len(cols)):
                        for j in range(len(cols)):
                            value = mat.iloc[i, j]
                            ax.text(j, i, f"{value:.2f}", ha="center", va="center",
                                    color="white" if abs(value) > 0.6 else "black", fontsize=8)
                    ax.set_xticks(range(len(cols))); ax.set_xticklabels(cols, rotation=45, ha="right")
                    ax.set_yticks(range(len(cols))); ax.set_yticklabels(cols)
                    fig.colorbar(im, ax=ax)
                else:
                    raise ValueError("unsupported figure type: " + str(typ))
                if spec.get("title"):
                    ax.set_title(spec["title"])
                fig.tight_layout()
                base = "figures/" + fid
                png = base + ".png"; svg = base + ".svg"
                fig.savefig(self.out / png, dpi=180, bbox_inches="tight")
                fig.savefig(self.out / svg, bbox_inches="tight")
                plt.close(fig)
                row = {"id": fid, "type": typ, "path": png, "editable": svg,
                       "png_sha256": sha256(self.out / png), "svg_sha256": sha256(self.out / svg)}
                self.figure_results.append(row)
                self.artifacts["figures"].append({"id": fid, "path": png, "editable": svg})
                self.log("figure", "completed", figure=fid, path=png)
            except Exception as exc:
                msg = type(exc).__name__ + ": " + str(exc)
                self.errors.append({"stage": "figure", "id": fid, "error": msg})
                self.log("figure", "failed", figure=fid, error=msg, traceback=traceback.format_exc())
            self.checkpoint("partial" if self.errors else "running")

    def build_auto_conclusions(self):
        conclusions = []
        for aid, payload in self.analysis_results.items():
            if payload.get("status") == "failed":
                continue
            typ = payload.get("type")
            if typ == "group_compare":
                p = payload.get("p_value")
                effect = payload.get("effect_size") or {}
                p_text = f"{p:.6g}" if p is not None else "NA"
                effect_value = effect.get("value")
                effect_text = f"{effect_value:.6g}" if effect_value is not None else "NA"
                conclusions.append(
                    f"{aid}: {payload.get('method')} compared {payload.get('numeric')} across {payload.get('group')} "
                    f"using {payload.get('n')} complete observations (p={p_text}; "
                    f"effect size {effect.get('name')}={effect_text})."
                )
            elif typ == "regression":
                diag = payload.get("diagnostics") or {}
                r2 = diag.get("r_squared")
                r2_text = f"{r2:.6g}" if r2 is not None else "NA"
                conclusions.append(
                    f"{aid}: the model `{payload.get('formula')}` used {diag.get('n')} observations "
                    f"and reached R²={r2_text}; coefficient-level evidence is in the analysis table."
                )
            elif typ == "correlation":
                conclusions.append(
                    f"{aid}: a {payload.get('method')} correlation matrix was computed; pairwise sample sizes are retained in the JSON result."
                )
            elif typ == "sql":
                conclusions.append(f"{aid}: the recorded read-only SQL query returned {payload.get('rows')} rows.")
        return conclusions

    def build_answer(self, rep):
        candidate = str(rep.get("answer") or "").strip()
        if candidate and "WRITE_A_DIRECT" not in candidate:
            return candidate, "agent"
        if self.auto_conclusions:
            return " ".join(self.auto_conclusions), "computed"
        return "No computed answer is available; inspect the analysis tables and limitations.", "computed"

    def materialize_contract_paths(self):
        for path, spec in contract_leaves(self.contract):
            if not path or not isinstance(spec, dict):
                continue
            expected = next((spec.get(k) for k in ("path", "filename", "file", "output", "artifact_path")
                             if spec.get(k)), None)
            if not expected:
                continue
            expected = str(expected)
            ep = Path(expected)
            if ep.is_absolute() or ".." in ep.parts:
                self.errors.append({"stage": "contract_path", "path": path, "error": "unsafe expected path", "value": expected})
                continue
            value = lookup_path(self.result.get("output_contract", {}), path)
            candidates = value if isinstance(value, list) else [value]
            source = next((self.out / str(v) for v in candidates if isinstance(v, str) and (self.out / v).is_file()), None)
            if not source:
                continue
            target = self.out / expected
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.resolve() != target.resolve():
                shutil.copy2(source, target)
            self.plan.setdefault("artifacts", {})[path] = expected
            self.contract_path_copies.append({"contract_field": path, "source": str(source.relative_to(self.out)),
                                               "target": expected, "sha256": sha256(target)})
            self.log("contract_path", "materialized", field=path, source=str(source.relative_to(self.out)), target=expected)

    def write_report(self):
        rep = self.plan.get("report") or {}
        self.auto_conclusions = self.build_auto_conclusions()
        self.answer, self.answer_source = self.build_answer(rep)
        lines = ["# " + str(rep.get("title") or self.plan.get("title") or "Scientific analysis report"), ""]
        if rep.get("summary"):
            lines += [str(rep["summary"]), ""]
        lines += ["## Task answer", "", self.answer, ""]
        lines += ["## Data sources", ""]
        for src in self.plan.get("sources", []):
            ds = self.datasets.get(src["id"])
            lines.append(f"- `{src['id']}`: `{src['path']}`" + (f"; {len(ds['df'])} rows loaded" if ds else ""))
        lines += ["", "## Requirement coverage", ""]
        if self.requirements_matrix:
            lines.append(md_table([{k: r.get(k) for k in ("id", "requirement", "advisory")} for r in self.requirements_matrix]))
        else:
            lines.append("No explicit requirement matrix was supplied; this matrix is advisory.")
        lines += ["", "## Cleaning and row accounting", ""]
        if self.cleaning_ledger:
            lines.append(md_table([{k: r.get(k) for k in ("dataset", "step", "op", "rows_before", "rows_after", "rows_changed", "cells_changed", "status")}
                                   for r in self.cleaning_ledger]))
        else:
            lines.append("No cleaning operations were applied.")
        lines += ["", "## Analysis results", ""]
        for aid, payload in self.analysis_results.items():
            lines.append(f"### {aid}")
            lines.append("")
            if payload.get("status") == "failed":
                lines.append("Failed: " + payload.get("error", ""))
            else:
                lines.append("Type: `" + str(payload.get("type")) + "`.")
                if payload.get("method"): lines.append(" Method: `" + str(payload["method"]) + "`.")
                if payload.get("p_value") is not None: lines.append(f" p-value: {payload['p_value']:.6g}.")
                if payload.get("effect_size"): lines.append(" Effect size: " + json.dumps(jsonable(payload["effect_size"]), ensure_ascii=False) + ".")
                if payload.get("type") == "group_compare":
                    lines.append(f" The analysis used {payload.get('n')} complete observations; group sizes and assumption checks are retained in the JSON result.")
                elif payload.get("type") == "regression":
                    diag = payload.get("diagnostics") or {}
                    lines.append(f" The model used {diag.get('n')} observations and R²={diag.get('r_squared')}; coefficients and diagnostics are retained.")
                elif payload.get("type") == "correlation":
                    lines.append(f" Correlation method: {payload.get('method')}; pairwise sample sizes are retained.")
                lines.append("")
                csv_path = self.out / payload["csv"]
                if csv_path.is_file():
                    table = pd.read_csv(csv_path)
                    lines.append(md_table(table.head(30)))
            lines.append("")
        lines += ["## Figures", ""]
        for fig in self.figure_results:
            title = next((f.get("title") for f in self.plan.get("figures", []) if f.get("id") == fig["id"]), fig["id"])
            lines += [f"### {title}", "", f"![{title}]({fig['path']})", ""]
        lines += ["## Conclusions", ""]
        conclusions = rep.get("conclusions") or []
        if conclusions:
            lines += ["### Task-specific conclusions", ""] + ["- " + str(x) for x in conclusions] + [""]
        if self.auto_conclusions:
            lines += ["### Computed summaries", ""] + ["- " + str(x) for x in self.auto_conclusions] + [""]
        if not conclusions and not self.auto_conclusions:
            lines.append("No task-specific or computed conclusions were available.")
        lines += ["", "## Limitations and uncertainties", ""]
        limits = list(rep.get("limitations") or []) + self.uncertainties
        lines += ["- " + str(x) for x in limits] if limits else ["No additional limitations were recorded."]
        if self.errors:
            lines += ["", "## Errors", ""] + ["- " + json.dumps(e, ensure_ascii=False) for e in self.errors]
        lines += ["", "## Reproduction", "", "Run `scripts/run.py` with the saved `analysis_plan.json`, then run `scripts/validate.py`. "
                  "All numbers above are generated from the saved cleaned and analysis tables.", ""]
        (self.out / "report.md").write_text("\n".join(lines), encoding="utf-8")
        self.artifacts["reports"].append({"path": "report.md", "sha256": sha256(self.out / "report.md")})
        self.log("report", "written", path="report.md")

    def finalize(self):
        missing = list(self.required_contract_gaps)
        status = "completed" if not self.errors and not missing else "partial"
        self.checkpoint(status)
        self.log("finalize", "finished", status=status, contract_gaps=missing, errors=len(self.errors))
        return status

    def run(self):
        self.checkpoint("running")
        try:
            lint = subprocess.run([sys.executable, str(Path(__file__).with_name("planlint.py")),
                                   "--input", str(self.inp), "--work", str(self.work),
                                   "--plan", str(self.plan_path)], text=True, capture_output=True)
            if lint.returncode != 0:
                lint_path = self.work / "plan_lint.json"
                lint_report = read_json(lint_path) if lint_path.is_file() else {"errors": [{"error": lint.stderr or lint.stdout}]}
                self.errors.extend({"stage": "planlint", **e} for e in lint_report.get("errors", []))
                self.log("planlint", "failed", report=lint_report)
                self.checkpoint("partial")
                print(json.dumps({"status": "partial", "case_id": self.case_id, "errors": self.errors}, ensure_ascii=False))
                return 2
            self.log("planlint", "passed")
            self.load_sources()
            self.checkpoint("running")
            self.clean()
            self.checkpoint("running")
            self.run_analyses()
            self.render_figures()
            self.write_report()
            self.checkpoint("running")
            self.materialize_contract_paths()
            self.checkpoint("running")
            status = self.finalize()
        except Exception as exc:
            msg = type(exc).__name__ + ": " + str(exc)
            self.errors.append({"stage": "runner", "error": msg})
            self.log("runner", "failed", error=msg, traceback=traceback.format_exc())
            self.checkpoint("partial")
            status = "partial"
        print(json.dumps({"status": status, "case_id": self.case_id, "errors": self.errors,
                          "artifacts": self.artifacts}, ensure_ascii=False))
        return 0 if status == "completed" else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--plan", required=True)
    args = ap.parse_args()
    runner = Runner(args.input, args.work, args.output, args.plan)
    return runner.run()


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Independent structural and numerical checks for a scientific analysis run."""
import argparse
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


def utc_now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _contract_name(item):
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        return item.get("name") or item.get("key") or item.get("field")
    return None


def contract_leaves(contract, prefix=""):
    if isinstance(contract, dict):
        meta = {"type", "required", "description", "format", "items", "enum"}
        if meta.intersection(contract.keys()) and not any(k not in meta for k in contract):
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


def has_path(obj, path):
    cur = obj
    for part in re.split(r"[./]", path):
        if not isinstance(cur, dict) or part not in cur:
            return False
        cur = cur[part]
    return True


def lookup_path(obj, path):
    if not has_path(obj, path):
        return None
    cur = obj
    for part in re.split(r"[./]", path):
        cur = cur[part]
    return cur


def is_required(spec):
    return spec.get("required", True) is not False if isinstance(spec, dict) else True


def close(a, b, tol=1e-8):
    if a is None or b is None:
        return a is None and b is None
    try:
        return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)
    except Exception:
        return a == b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--plan", required=True)
    args = ap.parse_args()
    inp, work, out = Path(args.input).resolve(), Path(args.work).resolve(), Path(args.output).resolve()
    profile = read_json(work / "case_profile.json")
    plan = read_json(args.plan)
    result = read_json(out / "result.json")
    checks, errors = [], []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            errors.append({"name": name, "detail": detail})

    check("case_id", str(result.get("case_id")) == str(profile.get("case_id")),
          f"result={result.get('case_id')} profile={profile.get('case_id')}")
    check("plan_case_id", str(plan.get("case_id")) == str(profile.get("case_id")),
          f"plan={plan.get('case_id')} profile={profile.get('case_id')}")

    contract = profile.get("output_contract")
    mirror = result.get("output_contract") if isinstance(result.get("output_contract"), dict) else {}
    for path, spec in contract_leaves(contract):
        if not path:
            continue
        top = path.split(".")[0]
        present = top in result and has_path(mirror, path)
        nonnull = lookup_path(result, path) is not None and lookup_path(mirror, path) is not None
        required = is_required(spec)
        check("contract_field:" + path, present and (nonnull or not required),
              f"present={present} nonnull={nonnull} required={required}")
    check("contract_gaps", not result.get("contract_gaps"), str(result.get("contract_gaps")))
    check("requirement_gaps", not result.get("requirement_gaps"), str(result.get("requirement_gaps")))
    for row in result.get("requirements_matrix") or []:
        check("requirement:" + str(row.get("id")), bool(row.get("covered")), str(row.get("missing")))

    for f in profile.get("files", []):
        p = inp / f["path"]
        check("input_hash:" + f["path"], p.is_file() and sha256(p) == f.get("sha256"),
              "input changed or missing")

    artifacts = result.get("artifact_inventory") or result.get("artifacts") or {}
    for group in ("cleaned", "analyses", "figures", "reports"):
        for art in artifacts.get(group, []):
            for key in ("path", "editable", "table"):
                rel = art.get(key)
                if rel:
                    check(f"artifact:{group}:{art.get('id', rel)}:{key}", (out / rel).is_file(), rel)

    ledger_path = out / "cleaning_ledger.json"
    ledger = read_json(ledger_path) if ledger_path.is_file() else []
    for art in artifacts.get("cleaned", []):
        sid = art.get("id")
        steps = [x for x in ledger if x.get("dataset") == sid]
        expected_rows = None
        source = next((s for s in plan.get("sources", []) if s.get("id") == sid), None)
        if source:
            # The first ledger row carries the post-load count; later rows chain from it.
            if steps:
                expected_rows = steps[-1].get("rows_after")
        actual_rows = len(pd.read_csv(out / art["path"])) if (out / art["path"]).is_file() else None
        check("cleaned_rows:" + str(sid), expected_rows is None or expected_rows == actual_rows,
              f"ledger={expected_rows} csv={actual_rows}")
        for i, step in enumerate(steps):
            if i == 0:
                check("ledger_start:" + str(sid), step.get("rows_before") is not None, "missing rows_before")
            else:
                check("ledger_chain:" + str(sid) + ":" + str(i),
                      step.get("rows_before") == steps[i - 1].get("rows_after"),
                      f"{step.get('rows_before')} != {steps[i-1].get('rows_after')}")

    # Recompute descriptive analyses independently from cleaned CSVs.
    cleaned = {a.get("id"): out / a["path"] for a in artifacts.get("cleaned", []) if (out / a["path"]).is_file()}
    for spec in plan.get("analyses", []):
        if spec.get("type") != "descriptive":
            continue
        aid = spec.get("id")
        payload = (result.get("analysis_details") or result.get("analyses") or {}).get(aid) or {}
        csv_path = out / payload.get("csv", "")
        if spec.get("dataset") not in cleaned or not csv_path.is_file():
            check("descriptive_recompute:" + str(aid), False, "missing cleaned data or analysis CSV")
            continue
        df = pd.read_csv(cleaned[spec["dataset"]])
        reported = pd.read_csv(csv_path)
        group = spec.get("group_by")
        groups = [(None, df)] if not group else df.groupby(group, dropna=False, sort=False)
        expected = []
        cols = spec.get("columns") or [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        for g, sub in groups:
            for c in cols:
                s = pd.to_numeric(sub[c], errors="coerce").dropna()
                expected.append({"group": g, "column": c, "n": len(s), "mean": s.mean(),
                                 "sd": s.std(ddof=1), "median": s.median()})
        exp = pd.DataFrame(expected)
        ok = len(exp) == len(reported)
        if ok:
            for _, row in exp.iterrows():
                match = reported[(reported.get("column") == row["column"]) &
                                 ((reported.get("group").isna()) if row["group"] is None else (reported.get("group") == row["group"]))]
                if len(match) != 1:
                    ok = False; break
                got = match.iloc[0]
                for col in ("n", "mean", "sd", "median"):
                    if not close(row[col], got.get(col)):
                        ok = False; break
                if not ok: break
        check("descriptive_recompute:" + str(aid), ok, "reported statistics differ from cleaned data")

    # Recompute the remaining analysis types from cleaned data.
    for spec in plan.get("analyses", []):
        typ = spec.get("type")
        if typ == "descriptive":
            continue
        aid = str(spec.get("id"))
        payload = (result.get("analysis_details") or result.get("analyses") or {}).get(aid) or {}
        if payload.get("status") == "failed":
            check("analysis_recompute:" + aid, False, payload.get("error"))
            continue
        csv_path = out / payload.get("csv", "")
        if not csv_path.is_file():
            check("analysis_recompute:" + aid, False, "missing analysis CSV")
            continue
        try:
            if typ == "group_compare":
                df = pd.read_csv(cleaned[spec["dataset"]])
                sub = df[[spec["numeric"], spec["group"]]].dropna().copy()
                sub[spec["numeric"]] = pd.to_numeric(sub[spec["numeric"]], errors="coerce")
                sub = sub.dropna()
                names = list(pd.unique(sub[spec["group"]]))
                arrays = [sub.loc[sub[spec["group"]] == g, spec["numeric"]].to_numpy(dtype=float) for g in names]
                method = payload.get("method")
                if method == "welch_ttest":
                    stat, pv = stats.ttest_ind(arrays[0], arrays[1], equal_var=False)
                elif method == "mannwhitneyu":
                    stat, pv = stats.mannwhitneyu(arrays[0], arrays[1], alternative="two-sided")
                elif method == "anova":
                    stat, pv = stats.f_oneway(*arrays)
                elif method == "kruskal":
                    stat, pv = stats.kruskal(*arrays)
                else:
                    raise ValueError("unknown method " + str(method))
                ok = close(stat, payload.get("statistic")) and close(pv, payload.get("p_value"))
                check("analysis_recompute:" + aid, ok, "test statistic or p-value differs")
            elif typ == "correlation":
                df = pd.read_csv(cleaned[spec["dataset"]])
                cols = spec.get("columns") or [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
                method = "spearman" if str(spec.get("method", "pearson")).lower().startswith("sp") else "pearson"
                expected = df[cols].corr(method=method)
                reported = pd.read_csv(csv_path, index_col=0)
                ok = list(reported.index) == list(expected.index) and list(reported.columns) == list(expected.columns)
                if ok:
                    ok = np.allclose(reported.to_numpy(dtype=float), expected.to_numpy(dtype=float), equal_nan=True)
                check("analysis_recompute:" + aid, ok, "correlation matrix differs")
            elif typ == "regression":
                from statsmodels.formula.api import ols
                df = pd.read_csv(cleaned[spec["dataset"]])
                model = ols(payload["formula"], data=df).fit()
                reported = pd.read_csv(csv_path).set_index("term")
                ok = list(reported.index) == list(model.params.index)
                if ok:
                    ok = np.allclose(reported["coefficient"].to_numpy(dtype=float), model.params.to_numpy(dtype=float), equal_nan=True)
                check("analysis_recompute:" + aid, ok, "regression coefficients differ")
            elif typ == "sql":
                path = inp / spec["path"]
                uri = "file:" + str(path.resolve()).replace("?", "%3f").replace("#", "%23") + "?mode=ro"
                conn = sqlite3.connect(uri, uri=True)
                try:
                    expected = pd.read_sql_query(spec["query"], conn)
                finally:
                    conn.close()
                reported = pd.read_csv(csv_path)
                ok = list(expected.columns) == list(reported.columns) and len(expected) == len(reported)
                if ok:
                    for col in expected.columns:
                        if pd.api.types.is_numeric_dtype(expected[col]):
                            ok = ok and np.allclose(pd.to_numeric(reported[col], errors="coerce").to_numpy(dtype=float),
                                                    expected[col].to_numpy(dtype=float), equal_nan=True)
                        else:
                            ok = ok and list(expected[col].astype(str)) == list(reported[col].astype(str))
                check("analysis_recompute:" + aid, ok, "SQL result differs")
            elif typ == "classification":
                from sklearn.metrics import accuracy_score, confusion_matrix
                from sklearn.model_selection import train_test_split
                from sklearn.pipeline import make_pipeline
                from sklearn.preprocessing import StandardScaler
                from sklearn.linear_model import LogisticRegression
                df = pd.read_csv(cleaned[spec["dataset"]])
                target = spec["target"]
                features = spec.get("features") or [c for c in df.columns if c != target]
                data = df[features + [target]].dropna().copy()
                X = data[features].apply(pd.to_numeric, errors="coerce")
                y = data[target]
                keep = X.notna().all(axis=1)
                X, y = X.loc[keep], y.loc[keep]
                X_train, X_test, y_train, y_test = train_test_split(
                    X, y, test_size=float(spec.get("test_size", 0.25)),
                    random_state=int(spec.get("random_state", 42)), stratify=y)
                model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=int(spec.get("max_iter", 2000))))
                model.fit(X_train, y_train)
                pred = model.predict(X_test)
                labels = sorted(list(pd.unique(y)))
                acc = accuracy_score(y_test, pred)
                cm = confusion_matrix(y_test, pred, labels=labels).tolist()
                ok = close(acc, payload.get("accuracy")) and cm == payload.get("confusion_matrix")
                check("analysis_recompute:" + aid, ok, "classification metrics differ")
        except Exception as exc:
            check("analysis_recompute:" + aid, False, type(exc).__name__ + ": " + str(exc))

    for fig in result.get("figure_details") or result.get("figures") or []:
        if not isinstance(fig, dict):
            continue
        svg = out / fig.get("editable", "")
        if svg.is_file():
            text = svg.read_text(encoding="utf-8", errors="replace")
            check("svg_editable_text:" + str(fig.get("id")), "<text" in text, "SVG has no live text elements")
        png = out / fig.get("path", "")
        check("png_exists:" + str(fig.get("id")), png.is_file() and png.stat().st_size > 1000, "PNG missing or too small")

    report = out / "report.md"
    check("report_exists", report.is_file() and report.stat().st_size > 200, "report missing or empty")
    if report.is_file():
        text = report.read_text(encoding="utf-8", errors="replace")
        check("report_has_sections", all(x in text for x in ("## Data sources", "## Requirement coverage", "## Cleaning", "## Analysis", "## Limitations")),
              "report is missing required sections")

    qa = {"schema_version": "scientific-analysis-qa/v1", "generated_at": utc_now(),
          "case_id": result.get("case_id"), "status": "passed" if not errors else "failed",
          "checks": checks, "errors": errors,
          "limits": ["Structural and numerical recomputation checks; scientific validity still requires task-specific review."]}
    write_json(out / "qa.json", qa)
    print(json.dumps({"status": qa["status"], "checks": len(checks), "errors": errors}, ensure_ascii=False))
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())

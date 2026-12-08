#!/usr/bin/env python3
"""Generate a conservative, review-required analysis plan draft."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

GROUP_WORDS = ("compare", "difference", "group", "between", "anova", "t-test", "mann", "kruskal",
               "比较", "差异", "组间", "分组", "显著")
CORRELATION_WORDS = ("correl", "association", "相关", "关联", "关系")
REGRESSION_WORDS = ("regress", "predict", "model", "回归", "预测", "模型")
SUMMARY_WORDS = ("describe", "summary", "mean", "median", "描述", "汇总", "统计", "平均", "中位数")
SQL_WORDS = ("sql", "query", "查询")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def has_any(text, words):
    low = text.lower()
    return any(w.lower() in low for w in words)


def quoted(name):
    return 'Q("' + str(name).replace('"', '\\"') + '")'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--work", required=True)
    args = ap.parse_args()
    work = Path(args.work).resolve()
    profile = read_json(work / "case_profile.json")
    template = read_json(work / "analysis_plan.template.json")
    task = str(profile.get("task_text") or "")
    sources = template.get("sources") or []
    profiles = template.get("source_profiles") or {}
    if not sources:
        write_json(work / "analysis_plan.draft.json", {**template, "draft_metadata": {
            "generated_by": "draft_plan.py", "review_required": True, "reason": "no sources discovered"}})
        print(json.dumps({"status": "partial", "reason": "no sources discovered"}, ensure_ascii=False))
        return 2

    # Choose the largest discovered table as the draft primary source.
    file_rows = {}
    for f in profile.get("files", []):
        if f.get("kind") == "delimited":
            file_rows[f["path"]] = f.get("row_count", 0)
        elif f.get("kind") == "sqlite":
            for t in f.get("tables", []):
                file_rows[f["path"] + "::" + t.get("name", "")] = t.get("row_count", 0)
    def source_size(src):
        if src.get("type") == "sqlite":
            return file_rows.get(str(src.get("path")) + "::" + str(src.get("table")), 0)
        return file_rows.get(str(src.get("path")), 0)
    primary = max(sources, key=source_size)
    sid = str(primary["id"])
    sp = profiles.get(sid) or {}
    numeric = [c for c in sp.get("numeric_columns", []) if not re.search(r"(^id$|_id$|id_)", str(c), re.I)]
    categorical = list(sp.get("categorical_columns") or [])
    if not numeric and sp.get("all_columns"):
        numeric = [c for c in sp["all_columns"] if c not in categorical]

    def mentioned(cols):
        for c in cols:
            if str(c).lower() in task.lower():
                return c
        return None

    def choose_group():
        preferred = mentioned(categorical)
        if preferred:
            return preferred
        for c in categorical:
            if re.search(r"(group|condition|treatment|class|species|category|组|条件)", str(c), re.I):
                return c
        return categorical[0] if categorical else None

    def choose_numeric():
        return mentioned(numeric) or (numeric[0] if numeric else None)

    analyses, figures, reasons = [], [], []
    if has_any(task, GROUP_WORDS) and numeric and categorical:
        group, value = choose_group(), choose_numeric()
        analyses.append({"id": "compare_groups", "type": "group_compare", "dataset": sid,
                         "numeric": value, "group": group, "test": "auto"})
        figures.append({"id": "group_comparison", "type": "box", "dataset": sid,
                        "x": group, "y": value, "title": f"{value} by {group}"})
        reasons.append("task keywords suggest a group comparison")
    if has_any(task, CORRELATION_WORDS) and len(numeric) >= 2:
        cols = numeric[:12]
        analyses.append({"id": "correlations", "type": "correlation", "dataset": sid,
                         "columns": cols, "method": "pearson"})
        figures.append({"id": "correlation_heatmap", "type": "heatmap", "dataset": sid,
                        "columns": cols, "title": "Correlation matrix"})
        reasons.append("task keywords suggest correlation analysis")
    if has_any(task, REGRESSION_WORDS) and len(numeric) >= 2:
        target = mentioned(numeric)
        if not target:
            target = next((c for c in numeric if re.search(r"(target|outcome|response|strength|result|因变量)", str(c), re.I)), numeric[-1])
        predictors = [c for c in numeric if c != target][:8]
        formula = quoted(target) + " ~ " + " + ".join(quoted(c) for c in predictors)
        analyses.append({"id": "regression_model", "type": "regression", "dataset": sid, "formula": formula})
        if predictors:
            figures.append({"id": "regression_scatter", "type": "scatter", "dataset": sid,
                            "x": predictors[0], "y": target, "title": f"{target} versus {predictors[0]}"})
        reasons.append("task keywords suggest regression; confirm target and predictors")
    if has_any(task, SUMMARY_WORDS) or not analyses:
        cols = numeric[:12]
        if cols:
            analyses.append({"id": "describe_data", "type": "descriptive", "dataset": sid, "columns": cols})
            reasons.append("descriptive statistics provide a baseline summary")
    if has_any(task, SQL_WORDS):
        reasons.append("SQL task detected; write the exact read-only query after inspecting the schema")

    requirements = [{"id": f"R{i+1}", "requirement": text, "evidence": []}
                    for i, text in enumerate(template.get("suggested_requirements") or [])]
    summary = next((line.strip() for line in task.splitlines() if line.strip() and not line.strip().startswith("#")), "Read task.md and confirm the draft.")
    draft = {
        **template,
        "title": template.get("title") or "Draft scientific analysis",
        "cleaning": {s["id"]: [] for s in sources},
        "requirements": requirements,
        "analyses": analyses,
        "figures": figures,
        "report": {"title": "Analysis report", "summary": summary, "conclusions": [], "limitations": []},
        "draft_metadata": {"generated_by": "draft_plan.py", "review_required": True,
                           "primary_source": sid, "reasons": reasons,
                           "warning": "Confirm task intent, endpoints, cleaning rules, and contract mappings before execution."},
    }
    write_json(work / "analysis_plan.draft.json", draft)
    print(json.dumps({"status": "draft", "primary_source": sid, "analyses": [a["id"] for a in analyses],
                      "figures": [f["id"] for f in figures], "review_required": True}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

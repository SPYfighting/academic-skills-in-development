"""Compile task/case/schema requirements into a validated chart plan."""
from __future__ import annotations

import re
from typing import Any

from charting import _base_label, _normalized_name, _unit_from_name, auto_plan, normalize_plan

CHART_KEYWORDS = {
    "scatter": ("散点", "scatter", "scatterplot", "relationship plot"),
    "line": ("折线", "趋势图", "line chart", "line plot", "time series", "时间序列"),
    "bar": ("柱状图", "条形图", "bar chart", "bar plot", "vertical bar", "horizontal bar"),
    "box": ("箱线图", "箱型图", "boxplot", "box plot"),
    "hist": ("直方图", "histogram"),
    "heatmap": ("热图", "热力图", "heatmap", "correlation matrix", "相关矩阵"),
    "count": ("计数图", "频数图", "count chart", "frequency chart"),
}
UNIT_RE = re.compile(
    r"(?:kg\s*/\s*m\^?3|g\s*/\s*l|mg\s*/\s*dl|mg\s*/\s*l|u?g\s*/\s*ml|mmol\s*/\s*l|µ?mol\s*/\s*l|n?m|pa|kpa|mpa|gpa|"
    r"mmol|µ?mol|nmol|mol|kg|mg|µg|ng|g|ml|l|cm|mm|km|ms|min|hour|day|%|°c|℃|units?|"
    r"米|千克|克|升|毫升|厘米|毫米|秒|分钟|小时|天|单位)",
    re.I,
)
ERROR_KEYWORDS = {
    "sem": ("标准误", "standard error", "sem"),
    "ci95": ("95% ci", "95%置信", "95% 置信", "confidence interval", "置信区间"),
    "sd": ("标准差", "standard deviation", "sd"),
}
SIGNIFICANCE_KEYWORDS = {
    "anova": ("anova", "方差分析"),
    "kruskal": ("kruskal", "kruskal-wallis"),
    "mannwhitney": ("mann-whitney", "mann whitney", "wilcoxon"),
    "ttest_welch": ("t-test", "t test", "welch", "t检验", "t 检验"),
}


def _canonical_unit(value: str) -> str:
    mapping = {
        "mg/l": "mg/L", "g/l": "g/L", "mg/dl": "mg/dL", "mmol/l": "mmol/L",
        "µmol/l": "µmol/L", "umol/l": "µmol/L", "kg/m^3": "kg/m^3", "kg/m3": "kg/m^3",
    }
    return mapping.get(value.strip().lower(), value.strip())


def _contract_field_names(contract: Any) -> list[str]:
    if isinstance(contract, dict) and isinstance(contract.get("properties"), dict):
        return list(contract["properties"].keys())
    if isinstance(contract, dict) and isinstance(contract.get("fields"), list):
        return [x.get("name") or x.get("key") or x.get("id") for x in contract["fields"] if isinstance(x, dict)]
    if isinstance(contract, dict):
        return list(contract.keys())
    if isinstance(contract, list):
        return [x if isinstance(x, str) else (x.get("name") or x.get("key") or x.get("id")) for x in contract]
    return []


def _task_requirements(profile: dict) -> dict:
    text = profile.get("task_text", "")
    low = text.lower()
    norm = _normalized_name(text)
    chart_types = [name for name, words in CHART_KEYWORDS.items() if any(w in low for w in words)]
    tables = profile.get("tables") or []
    columns = tables[0].get("columns", []) if tables else []
    mentioned = [c for c in columns if _normalized_name(c) and _normalized_name(c) in norm]
    units: dict[str, str] = {}
    for col in columns:
        unit = _unit_from_name(col)
        if unit:
            units[col] = unit
            continue
        base = _base_label(col)
        nbase = _normalized_name(base)
        if not nbase:
            continue
        match = re.search(re.escape(nbase), norm)
        if not match:
            continue
        next_positions = [norm.find(_normalized_name(other), match.end()) for other in columns
                          if other != col and _normalized_name(other)]
        next_positions = [pos for pos in next_positions if pos >= 0]
        window_end = min(next_positions) if next_positions else match.end() + 60
        window = norm[match.end():min(window_end, match.end() + 60)]
        candidates = []
        for m in re.finditer(r"[\[\(（【]([^\]\)）】]+)[\]\)）】]", window):
            value = m.group(1).strip()
            if UNIT_RE.search(value) and len(value) <= 30:
                candidates.append(value)
        for m in re.finditer(r"(?:单位为|单位是|unit[:：=]?)\s*([^\s，。；,;]+)", window):
            value = m.group(1).strip()
            if UNIT_RE.search(value) and len(value) <= 30:
                candidates.append(value)
        if candidates:
            units[col] = _canonical_unit(candidates[0])
    error = None
    error_positions = []
    for name, words in ERROR_KEYWORDS.items():
        for word in words:
            pos = low.find(word)
            if pos >= 0:
                error_positions.append((pos, name))
    if error_positions:
        error = sorted(error_positions)[0][1]
    significance = None
    sig_positions = []
    for name, words in SIGNIFICANCE_KEYWORDS.items():
        for word in words:
            pos = low.find(word)
            if pos >= 0:
                sig_positions.append((pos, name))
    if sig_positions:
        significance = {"test": sorted(sig_positions)[0][1], "alpha": 0.05}
    log_x = any(w in low for w in ("log x", "x轴对数", "x 轴对数", "x-axis log", "横轴对数"))
    log_y = any(w in low for w in ("log y", "y轴对数", "y 轴对数", "y-axis log", "纵轴对数"))
    return {
        "chart_types": chart_types,
        "columns_mentioned": mentioned,
        "units": units,
        "error": error,
        "significance": significance,
        "log_x": log_x,
        "log_y": log_y,
        "sample_size_required": any(w in low for w in ("样本量", "sample size", "n=", "n =")),
        "legend_required": any(w in low for w in ("图例", "legend")),
        "caption_required": any(w in low for w in ("图注", "caption")),
        "panel_labels_required": any(w in low for w in ("panel a", "panel b", "panel label")) or bool(re.search(r"面板\s*[a-z]", low)),
    }


def _best_spec(chart_type: str, profile: dict, index: int) -> dict | None:
    tables = profile.get("tables") or []
    if not tables:
        return None
    table = tables[0]
    numeric = [c for c in table.get("numeric_columns", []) if not any(h in c.lower() for h in ("id", "index", "编号", "序号"))]
    categorical = [c for c in table.get("categorical_columns", []) if not any(h in c.lower() for h in ("id", "index", "编号", "序号"))]
    temporal = table.get("datetime_columns", [])
    spec = {"id": f"contract_{index:03d}", "chart_type": chart_type, "source_id": table["id"],
            "title": "", "rationale": "added by contract compiler to cover an explicit task requirement"}
    if chart_type == "scatter" and len(numeric) >= 2:
        spec.update(x=numeric[0], y=numeric[1], hue=categorical[0] if categorical else None)
    elif chart_type == "line" and numeric:
        spec.update(x=temporal[0] if temporal else (categorical[0] if categorical else numeric[0]), y=numeric[0],
                    series=numeric[:6] if temporal and len(numeric) > 1 else None)
    elif chart_type in {"bar", "box"} and numeric:
        x = categorical[0] if categorical else None
        if x:
            spec.update(x=x, y=numeric[0], error="sd" if chart_type == "bar" else "none")
        elif chart_type == "box":
            spec.update(x=None, y=numeric[0], error="none")
    elif chart_type == "hist" and numeric:
        spec.update(x=numeric[0])
    elif chart_type == "heatmap" and len(numeric) >= 2:
        spec.update(columns=numeric[:16], method="pearson")
    elif chart_type == "count" and categorical:
        spec.update(x=categorical[0])
    else:
        return None
    return spec


def compile_contract(profile: dict, raw_plan: Any = None, from_agent: bool = False) -> tuple[dict, dict]:
    if raw_plan is None:
        plan = auto_plan(profile)
        plan_warnings: list[str] = []
    else:
        plan, plan_warnings = normalize_plan(profile, raw_plan)
    requirements = _task_requirements(profile)
    charts = plan.get("charts") or []
    existing_types = {c.get("chart_type") for c in charts}
    for chart_type in requirements["chart_types"]:
        if chart_type in existing_types:
            continue
        spec = _best_spec(chart_type, profile, len(charts) + 1)
        if spec:
            charts.append(spec)
            existing_types.add(chart_type)
        else:
            plan_warnings.append(f"task requests {chart_type}, but discovered columns cannot support it")
    for i, spec in enumerate(charts):
        if from_agent:
            spec["contract_source"] = "agent-plan"
        else:
            spec["contract_source"] = "auto+task-contract"
        for axis in ("x", "y"):
            col = spec.get(axis)
            if col and col in requirements["units"] and not spec.get(f"unit_{axis}"):
                spec[f"unit_{axis}"] = requirements["units"][col]
        if spec.get("chart_type") == "bar" and requirements["error"]:
            if not spec.get("_error_explicit"):
                spec["error"] = requirements["error"]
            elif spec.get("error") != requirements["error"]:
                plan_warnings.append(f"{spec.get('id')}: agent error={spec.get('error')} conflicts with task error={requirements['error']}; preserved agent plan")
        if spec.get("chart_type") in {"bar", "box"} and requirements["significance"] and not spec.get("significance"):
            spec["significance"] = dict(requirements["significance"])
        if requirements["log_x"]:
            spec["log_x"] = True
        if requirements["log_y"]:
            spec["log_y"] = True
        if requirements["panel_labels_required"] and not spec.get("panel_label"):
            spec["panel_label"] = chr(ord("A") + i)
    planned_columns = set()
    for spec in charts:
        for key in ("x", "y", "hue"):
            if spec.get(key):
                planned_columns.add(spec[key])
        for key in ("series", "columns"):
            values = spec.get(key) or []
            if isinstance(values, list):
                planned_columns.update(values)
    planned_units = {}
    for spec in charts:
        for axis in ("x", "y"):
            col = spec.get(axis)
            if col and spec.get(f"unit_{axis}"):
                planned_units[col] = spec[f"unit_{axis}"]
    missing_units = {c: u for c, u in requirements["units"].items() if c in planned_columns and planned_units.get(c) != u}
    error_covered = not requirements["error"] or any(
        (c.get("chart_type") == "bar" and c.get("error") == requirements["error"]) or
        (c.get("chart_type") != "bar" and requirements["error"] == "none") for c in charts)
    significance_covered = not requirements["significance"] or any(c.get("significance") for c in charts)
    signatures = []
    duplicate_panels = []
    for spec in charts:
        signature = (spec.get("chart_type"), tuple(spec.get("columns") or []),
                     spec.get("x"), spec.get("y"), spec.get("hue"))
        if signature in signatures:
            duplicate_panels.append(spec.get("id"))
        signatures.append(signature)
    task_lines = [line.strip() for line in profile.get("task_text", "").splitlines() if line.strip()]
    core_question = task_lines[0] if task_lines else "Not stated in task.md"
    constraints = profile.get("constraints") or {}
    constraint_width = constraints.get("target_width_mm") or constraints.get("width_mm") if isinstance(constraints, dict) else None
    auto_contract = {
        "core_question": core_question,
        "core_conclusion": None,
        "conclusion_status": "not_inferred",
        "archetype": "quantitative_grid" if len(charts) > 1 else "single_panel",
        "target_width_mm": float(constraint_width) if constraint_width else (183.0 if len(charts) > 1 else 89.0),
        "target_height_mm": constraints.get("target_height_mm") if isinstance(constraints, dict) else None,
        "dpi": int(constraints.get("dpi", 300)) if isinstance(constraints, dict) else 300,
        "export_formats": ["svg", "pdf", "png"],
        "hero_panel": charts[0].get("id") if charts else None,
        "panels": [{"panel": chr(ord("A") + i), "chart_id": c.get("id"),
                    "role": "primary" if i == 0 else "supporting",
                    "unique_contribution": c.get("rationale") or f"{c.get('chart_type')} evidence for the stated question"}
                   for i, c in enumerate(charts)],
        "statistical_notes": {"error": requirements.get("error"), "significance": requirements.get("significance"),
                              "sample_size_required": requirements.get("sample_size_required")},
        "review_risks": [],
        "duplicate_panels": duplicate_panels,
    }
    if missing_units:
        auto_contract["review_risks"].append("Explicit units are missing from plotted columns")
    if requirements.get("significance") and not significance_covered:
        auto_contract["review_risks"].append("Requested significance is not represented")
    if duplicate_panels:
        auto_contract["review_risks"].append("Duplicate panel signatures: " + ", ".join(duplicate_panels))
    figure_contract = plan.get("figure_contract") or auto_contract
    if isinstance(figure_contract, dict):
        for key, value in auto_contract.items():
            figure_contract.setdefault(key, value)
        figure_contract["duplicate_panels"] = duplicate_panels
    else:
        figure_contract = auto_contract
    plan["figure_contract"] = figure_contract

    report = {
        "case_id": profile.get("case_id"),
        "compiler": "task-case-schema-contract/v2",
        "from_agent": from_agent,
        "requirements": requirements,
        "figure_contract": figure_contract,
        "coverage": {
            "requested_chart_types": requirements["chart_types"],
            "planned_chart_types": [c.get("chart_type") for c in charts],
            "missing_chart_types": [t for t in requirements["chart_types"] if t not in existing_types],
            "columns_mentioned": requirements["columns_mentioned"],
            "columns_planned": sorted(planned_columns),
            "units_requested": requirements["units"],
            "units_planned": planned_units,
            "missing_units": missing_units,
            "error_requested": requirements["error"],
            "error_covered": error_covered,
            "significance_requested": requirements["significance"],
            "significance_covered": significance_covered,
            "output_contract_fields": _contract_field_names(profile.get("output_contract")),
        },
        "warnings": plan_warnings,
    }
    report["complete"] = not report["coverage"]["missing_chart_types"] and not missing_units and error_covered and significance_covered
    plan["contract_report"] = report
    return plan, report

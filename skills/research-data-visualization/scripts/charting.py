"""Deterministic chart selection, statistics, rendering, and provenance."""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from discover import load_table_by_id

PALETTE = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#5A3D00", "#005A8D", "#000000", "#666666"]
MARKERS = ["o", "s", "^", "D", "P", "X", "v", "<"]
LINESTYLES = ["-", "--", "-.", ":", (0, (5, 1)), (0, (3, 1, 1, 1))]
HATCHES = ["", "//", "..", "xx", "\\\\", "++", "oo", "--"]
CHART_ALIASES = {
    "grouped_bar": "bar", "barplot": "bar", "count_bar": "count",
    "boxplot": "box", "histogram": "hist", "correlation": "heatmap",
    "correlation_heatmap": "heatmap", "scatterplot": "scatter", "lineplot": "line",
}


def _fmt(value: Any) -> str:
    if value is None or (isinstance(value, float) and not np.isfinite(value)):
        return "NA"
    if isinstance(value, (float, np.floating)):
        if abs(float(value)) >= 1000 or (abs(float(value)) < 0.001 and float(value) != 0):
            return f"{float(value):.3g}"
        return f"{float(value):.3f}".rstrip("0").rstrip(".")
    return str(value)


def _safe_float(value: Any) -> float | None:
    try:
        x = float(value)
        return x if np.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def _unit_from_name(name: str) -> str:
    match = re.search(r"[\[\(（【]([^\]\)）】]+)[\]\)）】]\s*$", str(name).strip())
    return match.group(1).strip() if match else ""


def _base_label(name: str) -> str:
    return re.sub(r"\s*[\[\(（【][^\]\)）】]+[\]\)）】]\s*$", "", str(name)).strip() or str(name)


def _label(name: str, unit: str = "") -> str:
    base = _base_label(name)
    unit = unit or _unit_from_name(name)
    return f"{base} ({unit})" if unit else base


def _is_id_name(name: str) -> bool:
    low = str(name).lower()
    return any(h in low for h in ("uuid", "guid", "index", "编号", "序号")) or low in {"id", "sample_id", "row_id"}



def _is_groupish(name: str) -> bool:
    low = str(name).lower()
    return any(h in low for h in ("group", "class", "species", "condition", "treatment", "category", "type", "组", "类", "品种", "处理", "对照"))


def _contains_cjk(text: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff]", text or ""))


def configure_matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    candidates = [
        "Noto Sans CJK SC", "Source Han Sans SC", "WenQuanYi Zen Hei", "PingFang SC",
        "Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans",
    ]
    available = {f.name for f in font_manager.fontManager.ttflist}
    chosen = next((c for c in candidates if c in available), "DejaVu Sans")
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [chosen] + [c for c in candidates if c != chosen],
        "axes.unicode_minus": False,
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "axes.linewidth": 0.8,
        "lines.linewidth": 1.2,
        "patch.linewidth": 0.8,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.hashsalt": "research-data-visualization-v1",
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "savefig.bbox": None,
        "savefig.pad_inches": 0.0,
        "figure.constrained_layout.use": True,
    })
    return plt, chosen


def _normalized_name(name: str) -> str:
    low = str(name).lower().replace("_", " ")
    low = re.sub(r"[\[\(（【][^\]\)）】]+[\]\)）】]", "", low)
    return re.sub(r"\s+", " ", low).strip()


def _task_columns(table: dict, task_text: str) -> list[str]:
    low = _normalized_name(task_text)
    cols = table.get("columns", [])
    mentioned = [c for c in cols if _normalized_name(c) and _normalized_name(c) in low]
    mentioned.sort(key=lambda c: low.find(_normalized_name(c)))
    return mentioned + [c for c in cols if c not in mentioned]


def auto_plan(profile: dict) -> dict:
    tables = profile.get("tables") or []
    if not tables:
        return {"case_id": profile.get("case_id"), "charts": [], "warnings": ["no tabular source"]}
    table = tables[0]
    task_text = profile.get("task_text", "")
    low = task_text.lower()
    norm_low = _normalized_name(task_text)
    ordered = _task_columns(table, task_text)
    numeric = [c for c in ordered if c in table.get("numeric_columns", []) and not _is_id_name(c)]
    categorical = [c for c in ordered if c in table.get("categorical_columns", []) and not _is_id_name(c)]
    group_candidates = [c for c in categorical if _is_groupish(c)]
    hue_candidate = group_candidates[0] if group_candidates else None
    temporal = [c for c in ordered if c in table.get("datetime_columns", [])]
    if not numeric:
        numeric = [c for c in table.get("numeric_columns", []) if not _is_id_name(c)]
    charts: list[dict] = []

    explicit = {
        "scatter": any(k in low for k in ("散点", "scatter", "relationship", "相关关系")),
        "line": any(k in low for k in ("趋势", "折线", "line chart", "time series", "时间序列")),
        "bar": any(k in low for k in ("柱状", "条形", "bar chart", "比较", "compare", "group")),
        "box": any(k in low for k in ("箱线", "boxplot", "box plot", "分布", "distribution")),
        "hist": any(k in low for k in ("直方图", "histogram", "hist")),
        "heatmap": any(k in low for k in ("热图", "热力图", "heatmap", "correlation matrix", "相关矩阵")),
    }

    if explicit["box"] and not any(k in low for k in ("柱状", "条形", "bar chart", "barplot")):
        explicit["bar"] = False

    def add(chart_type: str, **kwargs):
        base = {"id": f"chart_{len(charts) + 1:03d}", "chart_type": chart_type,
                "source_id": table["id"], "title": "", "caption": "", "rationale": ""}
        base.update(kwargs)
        charts.append(base)

    if explicit["heatmap"] and len(numeric) >= 2:
        add("heatmap", columns=numeric[:16], title="Correlation structure", method="pearson")
    if explicit["scatter"] and len(numeric) >= 2:
        add("scatter", x=numeric[0], y=numeric[1], hue=hue_candidate,
            title=f"{_base_label(numeric[0])} vs {_base_label(numeric[1])}", regression=True)
    if explicit["line"] and len(numeric) >= 1:
        x = temporal[0] if temporal else (categorical[0] if categorical else numeric[0])
        if temporal and len(numeric) > 1:
            add("line", x=x, series=numeric[:6], y_label="Value", title=f"Numeric series over {_base_label(x)}")
        else:
            add("line", x=x, y=numeric[0], hue=hue_candidate if hue_candidate and hue_candidate != x else None,
                title=f"{_base_label(numeric[0])} over {_base_label(x)}")
    if explicit["bar"] and numeric and categorical:
        add("bar", x=categorical[0], y=numeric[0], hue=next((c for c in group_candidates if c != categorical[0]), None),
            error="sd", aggregate="mean", title=f"{_base_label(numeric[0])} by {_base_label(categorical[0])}")
    if explicit["box"] and numeric:
        if categorical:
            mentioned_numeric = [c for c in numeric if _normalized_name(c) in norm_low]
            dist_y = mentioned_numeric[-1] if len(mentioned_numeric) > 1 else numeric[0]
            add("box", x=categorical[0], y=dist_y, hue=next((c for c in group_candidates if c != categorical[0]), None),
                title=f"Distribution of {_base_label(dist_y)} by {_base_label(categorical[0])}")
        else:
            add("hist", x=numeric[0], title=f"Distribution of {_base_label(numeric[0])}")
    if explicit["hist"] and numeric:
        add("hist", x=numeric[0], title=f"Distribution of {_base_label(numeric[0])}")

    if not charts:
        if len(numeric) >= 2:
            add("scatter", x=numeric[0], y=numeric[1], hue=hue_candidate,
                title=f"{_base_label(numeric[0])} vs {_base_label(numeric[1])}", regression=True)
        if numeric and categorical:
            add("bar", x=categorical[0], y=numeric[0], hue=next((c for c in group_candidates if c != categorical[0]), None),
                error="sd", aggregate="mean", title=f"{_base_label(numeric[0])} by {_base_label(categorical[0])}")
        if len(numeric) >= 4:
            add("heatmap", columns=numeric[:16], title="Correlation structure", method="pearson")
        if len(numeric) == 1:
            add("hist", x=numeric[0], title=f"Distribution of {_base_label(numeric[0])}")
        if not numeric and categorical:
            add("count", x=categorical[0], hue=next((c for c in group_candidates if c != categorical[0]), None),
                title=f"Counts by {_base_label(categorical[0])}")
    return {"case_id": profile.get("case_id"), "charts": charts[:3], "auto_selected": True,
            "selection_rule": "data-type + task-keyword deterministic baseline"}


def normalize_plan(profile: dict, raw: Any) -> tuple[dict, list[str]]:
    warnings_out: list[str] = []
    if raw is None:
        plan = auto_plan(profile)
    elif isinstance(raw, list):
        plan = {"case_id": profile.get("case_id"), "charts": raw}
    elif isinstance(raw, dict) and isinstance(raw.get("chart"), dict):
        plan = {"case_id": profile.get("case_id"), "charts": [raw["chart"]]}
    elif isinstance(raw, dict):
        plan = dict(raw)
    else:
        plan = auto_plan(profile)
        warnings_out.append("plan format unrecognized; used automatic plan")
    charts = plan.get("charts")
    if not isinstance(charts, list) or not charts:
        auto = auto_plan(profile)
        charts = auto.get("charts", [])
        warnings_out.append("plan has no charts; used automatic plan")
    valid_sources = {t["id"] for t in profile.get("tables", [])}
    normalized = []
    for i, item in enumerate(charts[:6], 1):
        if not isinstance(item, dict):
            warnings_out.append(f"chart {i} is not an object; skipped")
            continue
        spec = dict(item)
        ctype = str(spec.get("chart_type", spec.get("type", "scatter"))).lower()
        ctype = CHART_ALIASES.get(ctype, ctype)
        if ctype == "pie":
            warnings_out.append(f"chart {i}: pie chart rejected; converted to bar to avoid angle/area distortion")
            ctype = "bar"
            spec.setdefault("error", "sd")
            spec.setdefault("aggregate", "mean")
        if ctype not in {"scatter", "line", "bar", "box", "hist", "heatmap", "count"}:
            warnings_out.append(f"chart {i}: unsupported chart_type {ctype!r}; skipped")
            continue
        spec["chart_type"] = ctype
        spec["_error_explicit"] = "error" in spec
        spec["_significance_explicit"] = "significance" in spec
        spec["id"] = str(spec.get("id") or f"chart_{i:03d}")
        if spec.get("source_id") not in valid_sources:
            if spec.get("source_id"):
                warnings_out.append(f"chart {i}: source_id not found; used primary table")
            spec["source_id"] = profile.get("primary_table_id")
        if not spec.get("title"):
            sx, sy = spec.get("x"), spec.get("y")
            if ctype == "scatter" and sx and sy:
                spec["title"] = f"{_base_label(sx)} vs {_base_label(sy)}"
            elif ctype == "line" and sx and sy:
                spec["title"] = f"{_base_label(sy)} over {_base_label(sx)}"
            elif ctype in {"bar", "box"} and sx and sy:
                spec["title"] = (f"{_base_label(sy)} by {_base_label(sx)}" if ctype == "bar"
                                 else f"Distribution of {_base_label(sy)} by {_base_label(sx)}")
            elif ctype == "hist" and sx:
                spec["title"] = f"Distribution of {_base_label(sx)}"
            elif ctype == "count" and sx:
                spec["title"] = f"Counts by {_base_label(sx)}"
            elif ctype == "heatmap":
                spec["title"] = "Correlation structure"
            else:
                spec["title"] = f"{ctype.title()} {i}"
        spec.setdefault("error", "sd" if ctype == "bar" else "none")
        spec.setdefault("aggregate", "mean" if ctype in {"bar", "line"} else "none")
        spec.setdefault("drop_duplicates", False)
        spec.setdefault("drop_missing", True)
        spec.setdefault("outlier_policy", "keep")
        spec.setdefault("width_inches", 89.0 / 25.4)
        spec.setdefault("dpi", 300)
        normalized.append(spec)
    plan["charts"] = normalized
    plan["case_id"] = plan.get("case_id") or profile.get("case_id")
    return plan, warnings_out


def prepare_data(df: pd.DataFrame, spec: dict) -> tuple[pd.DataFrame, list[dict]]:
    changes: list[dict] = []
    out = df.copy()
    original_rows = len(out)
    if spec.get("drop_duplicates"):
        before = len(out)
        out = out.drop_duplicates()
        removed = before - len(out)
        if removed:
            changes.append({"rule": "drop_exact_duplicates", "rows_removed": removed,
                            "reason": "explicit plan request"})
    filters = spec.get("filters") or {}
    if isinstance(filters, dict):
        for col, value in filters.items():
            if col not in out.columns:
                changes.append({"rule": "filter", "column": col, "status": "skipped", "reason": "column not found"})
                continue
            before = len(out)
            out = out[out[col].isin(value if isinstance(value, list) else [value])]
            changes.append({"rule": "filter_equality", "column": col, "value": value,
                            "rows_removed": before - len(out)})
    ctype = spec["chart_type"]
    if spec.get("series") and (not spec.get("y") or spec.get("y") == "__value__") and ctype in {"line", "bar", "box"}:
        series = [c for c in spec["series"] if c in out.columns]
        if len(series) >= 2 and spec.get("x") in out.columns:
            original_columns = list(out.columns)
            out = out.melt(id_vars=[spec["x"]], value_vars=series, var_name="__series__", value_name="__value__")
            spec["original_series"] = series
            spec["y"] = "__value__"
            spec["hue"] = "__series__"
            spec.setdefault("y_label", "Value")
            changes.append({"rule": "wide_to_long", "id_vars": [spec["x"]], "value_vars": series,
                            "rows_before": len(df), "rows_after": len(out),
                            "source_columns": original_columns})
    needed: list[str] = []
    if ctype == "heatmap":
        needed = list(spec.get("columns") or [])
    else:
        for key in ("x", "y", "hue"):
            val = spec.get(key)
            if isinstance(val, list):
                needed.extend(val)
            elif val:
                needed.append(val)
    for col in needed:
        if col not in out.columns:
            raise ValueError(f"required column {col!r} not found; available: {list(out.columns)}")
    if spec.get("outlier_policy") == "remove_iqr":
        for col in [c for c in needed if c in out.columns and pd.api.types.is_numeric_dtype(out[c])]:
            s = pd.to_numeric(out[col], errors="coerce")
            q1, q3 = s.quantile([0.25, 0.75])
            iqr = q3 - q1
            if iqr > 0:
                before = len(out)
                out = out[(s >= q1 - 1.5 * iqr) & (s <= q3 + 1.5 * iqr)]
                changes.append({"rule": "remove_iqr_outliers", "column": col,
                                "rows_removed": before - len(out), "lower": float(q1 - 1.5 * iqr),
                                "upper": float(q3 + 1.5 * iqr)})
    if ctype in {"scatter", "line", "bar", "box", "hist"}:
        x = spec.get("x")
        if x and ctype in {"scatter", "line", "hist"}:
            before = int(pd.to_numeric(out[x], errors="coerce").isna().sum()) if not pd.api.types.is_datetime64_any_dtype(out[x]) else 0
            if x in (spec.get("datetime_columns") or []):
                out[x] = pd.to_datetime(out[x], errors="coerce")
            elif ctype != "line" or not _looks_temporal(out[x]):
                converted = pd.to_numeric(out[x], errors="coerce")
                coerced = int((out[x].notna() & converted.isna()).sum())
                if coerced:
                    changes.append({"rule": "numeric_coercion", "column": x, "values_coerced_to_missing": coerced})
                out[x] = converted
        y = spec.get("y")
        if y:
            converted = pd.to_numeric(out[y], errors="coerce")
            coerced = int((out[y].notna() & converted.isna()).sum())
            if coerced:
                changes.append({"rule": "numeric_coercion", "column": y, "values_coerced_to_missing": coerced})
            out[y] = converted
    subset = [c for c in needed if c in out.columns]
    if spec.get("drop_missing", True) and subset:
        before = len(out)
        out = out.dropna(subset=subset)
        removed = before - len(out)
        if removed:
            changes.append({"rule": "drop_rows_missing_required_fields", "columns": subset,
                            "rows_removed": removed, "values_imputed": False})
    if len(out) == 0:
        raise ValueError("no rows remain after applying explicit cleaning rules")
    changes.append({"rule": "row_accounting", "input_rows": original_rows, "plotted_rows": len(out),
                    "excluded_rows": original_rows - len(out)})
    return out, changes


def _looks_temporal(s: pd.Series) -> bool:
    if pd.api.types.is_datetime64_any_dtype(s):
        return True
    nonnull = s.dropna()
    if len(nonnull) == 0:
        return False
    parsed = pd.to_datetime(nonnull, errors="coerce", utc=False)
    return float(parsed.notna().mean()) >= 0.9


def _ci95(values: pd.Series) -> float:
    n = int(values.count())
    if n < 2:
        return 0.0
    sd = float(values.std(ddof=1))
    try:
        from scipy.stats import t
        return float(t.ppf(0.975, n - 1) * sd / math.sqrt(n))
    except Exception:
        return float(1.96 * sd / math.sqrt(n))


def _group_summary(df: pd.DataFrame, x: str, y: str, hue: str | None, error: str) -> pd.DataFrame:
    group_cols = [x] + ([hue] if hue and hue != x else [])
    rows = []
    for keys, g in df.groupby(group_cols, dropna=False, sort=True):
        if not isinstance(keys, tuple):
            keys = (keys,)
        vals = pd.to_numeric(g[y], errors="coerce").dropna()
        n = int(vals.count())
        mean = float(vals.mean()) if n else None
        sd = float(vals.std(ddof=1)) if n >= 2 else 0.0
        sem = float(sd / math.sqrt(n)) if n else 0.0
        err = {"sd": sd, "sem": sem, "ci95": _ci95(vals)}.get(error, 0.0)
        row = {group_cols[j]: keys[j] for j in range(len(group_cols))}
        row.update({"n": n, "mean": mean, "sd": sd, "sem": sem, "ci95": _ci95(vals), "error": err,
                    "median": float(vals.median()) if n else None,
                    "min": float(vals.min()) if n else None, "max": float(vals.max()) if n else None})
        rows.append(row)
    return pd.DataFrame(rows)


def compute_statistics(df: pd.DataFrame, spec: dict) -> tuple[dict, pd.DataFrame]:
    ctype = spec["chart_type"]
    stats: dict[str, Any] = {"chart_type": ctype, "n_rows": int(len(df))}
    chart_df = df.copy()
    if ctype in {"bar", "count"}:
        x = spec.get("x")
        if ctype == "count":
            group_cols = [x] + ([spec["hue"]] if spec.get("hue") and spec.get("hue") != x else [])
            chart_df = df.groupby(group_cols, dropna=False).size().reset_index(name="count")
            stats["groups"] = int(len(chart_df))
            stats["total"] = int(chart_df["count"].sum())
        else:
            chart_df = _group_summary(df, x, spec["y"], spec.get("hue"), spec.get("error", "sd"))
            stats["groups"] = int(len(chart_df))
            stats["error_definition"] = spec.get("error", "sd")
            stats["aggregation"] = spec.get("aggregate", "mean")
            stats["n_total"] = int(df[spec["y"]].count())
    elif ctype == "box":
        x, y = spec.get("x"), spec.get("y")
        if x:
            rows = []
            for key, g in df.groupby(x, dropna=False, sort=True):
                vals = pd.to_numeric(g[y], errors="coerce").dropna()
                rows.append({x: key, "n": int(vals.count()), "median": float(vals.median()),
                             "q1": float(vals.quantile(0.25)), "q3": float(vals.quantile(0.75)),
                             "min": float(vals.min()), "max": float(vals.max())})
            chart_df = pd.DataFrame(rows)
        else:
            vals = pd.to_numeric(df[y], errors="coerce").dropna()
            chart_df = pd.DataFrame([{"n": int(vals.count()), "median": float(vals.median()),
                                      "q1": float(vals.quantile(0.25)), "q3": float(vals.quantile(0.75)),
                                      "min": float(vals.min()), "max": float(vals.max())}])
        stats["n_total"] = int(df[y].count())
    elif ctype in {"scatter", "line"}:
        x, y = spec["x"], spec["y"]
        if ctype == "line" and _looks_temporal(df[x]):
            chart_df = chart_df.sort_values(x)
        else:
            chart_df[x] = pd.to_numeric(chart_df[x], errors="coerce")
            chart_df[y] = pd.to_numeric(chart_df[y], errors="coerce")
            chart_df = chart_df.dropna(subset=[x, y])
        stats["n_pairs"] = int(len(chart_df))
        if ctype == "scatter" and len(chart_df) >= 3:
            xv = pd.to_numeric(chart_df[x], errors="coerce").to_numpy(dtype=float)
            yv = pd.to_numeric(chart_df[y], errors="coerce").to_numpy(dtype=float)
            mask = np.isfinite(xv) & np.isfinite(yv)
            xv, yv = xv[mask], yv[mask]
            if len(xv) >= 3 and np.std(xv) > 0 and np.std(yv) > 0:
                stats["pearson_r"] = float(np.corrcoef(xv, yv)[0, 1])
                try:
                    from scipy.stats import pearsonr, spearmanr
                    pr = pearsonr(xv, yv)
                    sr = spearmanr(xv, yv)
                    stats["pearson_p"] = float(pr.pvalue)
                    stats["spearman_rho"] = float(sr.statistic)
                    stats["spearman_p"] = float(sr.pvalue)
                except Exception as exc:
                    stats["scipy_note"] = f"SciPy inference unavailable: {exc}"
                if spec.get("regression") and np.std(xv) > 0:
                    slope, intercept = np.polyfit(xv, yv, 1)
                    pred = slope * xv + intercept
                    ss_res = float(np.sum((yv - pred) ** 2))
                    ss_tot = float(np.sum((yv - np.mean(yv)) ** 2))
                    stats["regression"] = {"slope": float(slope), "intercept": float(intercept),
                                           "r_squared": 1 - ss_res / ss_tot if ss_tot else None}
    elif ctype == "hist":
        x = spec["x"]
        vals = pd.to_numeric(df[x], errors="coerce").dropna().to_numpy(dtype=float)
        bins = spec.get("bins") or "auto"
        counts, edges = np.histogram(vals, bins=bins, density=bool(spec.get("density", False)))
        chart_df = pd.DataFrame({"bin_left": edges[:-1], "bin_right": edges[1:], "count": counts})
        stats["n"] = int(len(vals))
        stats["bins"] = int(len(counts))
        stats["mean"] = float(np.mean(vals)) if len(vals) else None
        stats["median"] = float(np.median(vals)) if len(vals) else None
        stats["sd"] = float(np.std(vals, ddof=1)) if len(vals) > 1 else None
    elif ctype == "heatmap":
        cols = spec.get("columns") or [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
        cols = [c for c in cols if c in df.columns]
        numeric = df[cols].apply(pd.to_numeric, errors="coerce")
        method = spec.get("method", "pearson")
        corr = numeric.corr(method=method)
        chart_df = corr.reset_index().rename(columns={"index": "column"})
        stats["method"] = method
        stats["n_columns"] = len(cols)
        stats["pairwise_n"] = {f"{a}|{b}": int(numeric[[a, b]].dropna().shape[0]) for i, a in enumerate(cols) for b in cols[i + 1:]}
        stats["matrix"] = corr.where(np.triu(np.ones(corr.shape), k=1).astype(bool)).stack().to_dict()
        stats["matrix"] = {f"{a}|{b}": _safe_float(v) for (a, b), v in stats["matrix"].items()}
    sig = spec.get("significance")
    if isinstance(sig, dict) and sig.get("test") and ctype in {"bar", "box"} and spec.get("x") and spec.get("y"):
        stats["significance"] = _significance(df, spec, sig)
    return stats, chart_df


def _significance(df: pd.DataFrame, spec: dict, sig: dict) -> dict:
    x, y = spec["x"], spec["y"]
    test = str(sig["test"]).lower()
    groups = [(str(k), pd.to_numeric(g[y], errors="coerce").dropna().to_numpy(dtype=float))
              for k, g in df.groupby(x, dropna=False, sort=True)]
    groups = [(k, v) for k, v in groups if len(v) >= 2]
    result: dict[str, Any] = {"test": test, "alpha": float(sig.get("alpha", 0.05)), "groups": {k: len(v) for k, v in groups}}
    if len(groups) < 2:
        result["status"] = "insufficient_groups"
        return result
    try:
        from scipy import stats as st
        if test in {"anova", "one_way_anova"} and len(groups) >= 2:
            stat, p = st.f_oneway(*[v for _, v in groups])
            result.update({"statistic": float(stat), "p_value": float(p)})
        elif test in {"kruskal", "kruskal_wallis"}:
            stat, p = st.kruskal(*[v for _, v in groups])
            result.update({"statistic": float(stat), "p_value": float(p)})
        elif len(groups) == 2 and test in {"ttest_welch", "welch", "ttest"}:
            stat, p = st.ttest_ind(groups[0][1], groups[1][1], equal_var=False)
            result.update({"statistic": float(stat), "p_value": float(p)})
        elif len(groups) == 2 and test in {"mannwhitney", "mann_whitney", "wilcoxon"}:
            stat, p = st.mannwhitneyu(groups[0][1], groups[1][1], alternative="two-sided")
            result.update({"statistic": float(stat), "p_value": float(p)})
        else:
            result["status"] = "unsupported_test_or_group_count"
            return result
        result["status"] = "computed"
    except Exception as exc:
        result["status"] = "error"
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def _wrap(text: str, width: int = 42) -> str:
    words = str(text).split()
    lines, cur = [], ""
    for word in words:
        if len(cur) + len(word) + 1 > width and cur:
            lines.append(cur); cur = word
        else:
            cur = (cur + " " + word).strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines[:4])


def _layout_issues(fig) -> list[str]:
    """Return text artists that fall outside the physical figure canvas."""
    issues: list[str] = []
    try:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        frame = fig.bbox
        for index, ax in enumerate(fig.axes, 1):
            artists = [ax.title, ax.xaxis.label, ax.yaxis.label, ax.get_legend()]
            for artist in artists:
                if artist is None or not artist.get_visible() or (hasattr(artist, "get_text") and not artist.get_text()):
                    continue
                bbox = artist.get_window_extent(renderer)
                if bbox.x0 < frame.x0 - 1 or bbox.y0 < frame.y0 - 1 or bbox.x1 > frame.x1 + 1 or bbox.y1 > frame.y1 + 1:
                    issues.append(f"axes {index}: {type(artist).__name__} outside figure canvas")
    except Exception as exc:
        issues.append(f"layout inspection unavailable: {type(exc).__name__}: {exc}")
    return issues


def render_chart(df: pd.DataFrame, spec: dict, stats: dict, chart_df: pd.DataFrame,
                 output_base: Path | None, work_dir: Path | None, font_family: str,
                 ax=None, fig=None, save_output: bool = True) -> dict:
    plt, _ = configure_matplotlib()
    ctype = spec["chart_type"]
    created = fig is None or ax is None
    if created:
        width = float(spec.get("width_inches", 89.0 / 25.4))
        height = float(spec.get("height_inches", 4.2 if ctype == "heatmap" else 3.2))
        fig, ax = plt.subplots(figsize=(width, height), layout="constrained")
    render_warnings: list[str] = []
    x, y, hue = spec.get("x"), spec.get("y"), spec.get("hue")
    x_label = spec.get("x_label") or _label(x) if x else spec.get("x_label", "")
    y_label = spec.get("y_label") or _label(y) if y else spec.get("y_label", "")
    if spec.get("unit_x") and x:
        x_label = _label(x, spec["unit_x"])
    if spec.get("unit_y") and y:
        y_label = _label(y, spec["unit_y"])
    if ctype == "box" and not x:
        df = df.copy()
        x = "__all__"
        df[x] = "All"
        x_label = ""
    categories = list(pd.unique(df[x])) if x and x in df.columns else []
    if len(categories) > 30 and ctype in {"bar", "box", "count"}:
        render_warnings.append(f"{len(categories)} categories exceed 30; showing first 30 and recording truncation")
        categories = categories[:30]
        df = df[df[x].isin(categories)].copy()
        chart_df = chart_df[chart_df[x].isin(categories)].copy() if x in chart_df.columns else chart_df
    try:
        if ctype == "scatter":
            groups = list(pd.unique(df[hue])) if hue and hue in df.columns else [None]
            for i, group in enumerate(groups):
                g = df if group is None else df[df[hue] == group]
                ax.scatter(g[x], g[y], s=18, marker=MARKERS[i % len(MARKERS)],
                           color=PALETTE[i % len(PALETTE)], alpha=0.8, linewidths=0.4,
                           edgecolors="white", label=str(group) if group is not None else None)
            if spec.get("regression") and stats.get("regression"):
                reg = stats["regression"]
                xs = np.linspace(pd.to_numeric(df[x], errors="coerce").min(),
                                 pd.to_numeric(df[x], errors="coerce").max(), 100)
                ax.plot(xs, reg["slope"] * xs + reg["intercept"], color="#333333", linewidth=1.0,
                        label=f"linear fit (R²={_fmt(reg.get('r_squared'))})")
            ax.set_xlabel(x_label); ax.set_ylabel(y_label)
            if groups[0] is not None:
                ax.legend(frameon=False, loc="best")
        elif ctype == "line":
            groups = list(pd.unique(df[hue])) if hue and hue in df.columns else [None]
            for i, group in enumerate(groups):
                g = df if group is None else df[df[hue] == group]
                g = g.sort_values(x)
                ax.plot(g[x], g[y], color=PALETTE[i % len(PALETTE)], marker=MARKERS[i % len(MARKERS)],
                        linestyle=LINESTYLES[i % len(LINESTYLES)], markersize=3, linewidth=1.2,
                        label=str(group) if group is not None else None)
            ax.set_xlabel(x_label); ax.set_ylabel(y_label)
            if groups[0] is not None:
                ax.legend(frameon=False, loc="best")
        elif ctype in {"bar", "count"}:
            value_col = "count" if ctype == "count" else "mean"
            err_col = None if ctype == "count" else "error"
            if hue and hue != x:
                pivot = chart_df.pivot_table(index=x, columns=hue, values=value_col, aggfunc="first", sort=True)
                errs = chart_df.pivot_table(index=x, columns=hue, values=err_col, aggfunc="first", sort=True) if err_col else None
                ns = chart_df.pivot_table(index=x, columns=hue, values="n", aggfunc="first", sort=True) if ctype != "count" else None
                idx = np.arange(len(pivot.index)); nseries = len(pivot.columns)
                width_bar = 0.8 / max(1, nseries)
                for j, col in enumerate(pivot.columns):
                    vals = pivot[col].to_numpy(dtype=float)
                    err = errs[col].to_numpy(dtype=float) if errs is not None else None
                    ax.bar(idx + (j - (nseries - 1) / 2) * width_bar, vals, width=width_bar * 0.92,
                           color=PALETTE[j % len(PALETTE)], hatch=HATCHES[j % len(HATCHES)],
                           yerr=err, capsize=2, error_kw={"linewidth": 0.7}, label=str(col))
                    if ns is not None:
                        for k, nval in enumerate(ns[col].to_numpy()):
                            if np.isfinite(nval):
                                ax.text(idx[k] + (j - (nseries - 1) / 2) * width_bar,
                                        max(0, vals[k]) + (err[k] if err is not None else 0) * 1.05,
                                        f"n={int(nval)}", ha="center", va="bottom", fontsize=6)
                ax.set_xticks(idx); ax.set_xticklabels([str(v) for v in pivot.index], rotation=30 if len(pivot.index) > 5 else 0)
                ax.legend(frameon=False, title=str(hue), loc="best")
            else:
                vals = chart_df[value_col].to_numpy(dtype=float)
                err = chart_df[err_col].to_numpy(dtype=float) if err_col else None
                bars = ax.bar(np.arange(len(chart_df)), vals, width=0.72, color=PALETTE[0],
                              hatch=HATCHES[0], yerr=err, capsize=2, error_kw={"linewidth": 0.7})
                ax.set_xticks(np.arange(len(chart_df))); ax.set_xticklabels([str(v) for v in chart_df[x]], rotation=30 if len(chart_df) > 5 else 0)
                if ctype != "count":
                    for k, nval in enumerate(chart_df["n"]):
                        ax.text(k, max(0, vals[k]) + (err[k] if err is not None else 0) * 1.05,
                                f"n={int(nval)}", ha="center", va="bottom", fontsize=6)
            ax.set_xlabel(x_label); ax.set_ylabel(y_label if ctype != "count" else "Count")
            if ctype != "count":
                ax.set_ylim(bottom=0)
            sig = stats.get("significance") or {}
            if sig.get("p_value") is not None:
                pval = float(sig["p_value"])
                stars = "***" if pval < 0.001 else "**" if pval < 0.01 else "*" if pval < 0.05 else "ns"
                if not hue and len(chart_df) == 2:
                    top = float(np.nanmax(vals + (err if err is not None else 0)))
                    yb = top + max(abs(top), 1.0) * 0.12
                    ax.plot([0, 0, 1, 1], [yb * 0.96, yb, yb, yb * 0.96], color="#333333", linewidth=0.8)
                    ax.text(0.5, yb * 1.02, f"{stars}  p={_fmt(pval)}", ha="center", va="bottom", fontsize=7)
                    ax.set_ylim(top=yb * 1.18)
                else:
                    ax.text(0.5, 0.98, f"{sig.get('test')} p={_fmt(pval)}", transform=ax.transAxes,
                            ha="center", va="top", fontsize=7)
        elif ctype == "box":
            groups = list(pd.unique(df[hue])) if hue and hue in df.columns else [None]
            positions = np.arange(len(categories), dtype=float)
            data = [pd.to_numeric(df[df[x] == cat][y], errors="coerce").dropna().to_numpy() for cat in categories]
            bp = ax.boxplot(data, positions=positions, widths=0.55, patch_artist=True, showfliers=bool(spec.get("showfliers", True)),
                            medianprops={"color": "black", "linewidth": 1.0},
                            whiskerprops={"linewidth": 0.8}, capprops={"linewidth": 0.8})
            for patch in bp["boxes"]:
                patch.set_facecolor("#DCEAF2"); patch.set_edgecolor("#333333")
            rng = np.random.default_rng(0)
            for i, vals in enumerate(data):
                if len(vals):
                    jitter = rng.uniform(-0.16, 0.16, len(vals))
                    ax.scatter(np.full(len(vals), positions[i]) + jitter, vals, s=5, color=PALETTE[0], alpha=0.35, linewidths=0)
            ax.set_xticks(positions); ax.set_xticklabels([str(v) for v in categories], rotation=30 if len(categories) > 5 else 0)
            ax.set_xlabel(x_label); ax.set_ylabel(y_label)
            sig = stats.get("significance") or {}
            if sig.get("p_value") is not None:
                ax.text(0.5, 0.98, f"{sig.get('test')} p={_fmt(sig['p_value'])}", transform=ax.transAxes,
                        ha="center", va="top", fontsize=7)
        elif ctype == "hist":
            vals = pd.to_numeric(df[x], errors="coerce").dropna().to_numpy(dtype=float)
            ax.hist(vals, bins=spec.get("bins") or "auto", color=PALETTE[0], edgecolor="white", linewidth=0.5,
                    density=bool(spec.get("density", False)))
            ax.set_xlabel(x_label); ax.set_ylabel("Density" if spec.get("density") else "Count")
            if stats.get("mean") is not None:
                ax.axvline(stats["mean"], color="#D55E00", linestyle="--", linewidth=1.0,
                           label=f"mean={_fmt(stats['mean'])}")
                ax.legend(frameon=False)
        elif ctype == "heatmap":
            cols = spec.get("columns") or []
            corr = df[cols].apply(pd.to_numeric, errors="coerce").corr(method=spec.get("method", "pearson"))
            im = ax.imshow(corr.to_numpy(), cmap="viridis", vmin=-1, vmax=1, aspect="equal")
            ax.set_xticks(np.arange(len(cols))); ax.set_yticks(np.arange(len(cols)))
            labels = [_base_label(c) for c in cols]
            dense = len(cols) > 10
            ax.set_xticklabels(labels, rotation=60 if dense else 45, ha="right", fontsize=5 if dense else 6)
            ax.set_yticklabels(labels, fontsize=5 if dense else 6)
            if not dense:
                for i in range(len(cols)):
                    for j in range(len(cols)):
                        val = corr.iloc[i, j]
                        if np.isfinite(val):
                            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=6,
                                    color="white" if abs(val) > 0.6 else "black")
            else:
                render_warnings.append("dense heatmap: cell annotations omitted to preserve final-size readability")
            cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
            cbar.set_label(f"{spec.get('method', 'pearson').title()} correlation r")
        if ctype != "heatmap":
            ax.grid(axis="y", color="#E6E6E6", linewidth=0.6)
            ax.set_axisbelow(True)
            ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
        if spec.get("log_x"):
            if x and pd.to_numeric(df[x], errors="coerce").dropna().gt(0).all():
                ax.set_xscale("log")
            else:
                render_warnings.append("log_x requested but x contains non-positive values; kept linear scale")
        if spec.get("log_y"):
            if y and pd.to_numeric(df[y], errors="coerce").dropna().gt(0).all():
                ax.set_yscale("log")
            else:
                render_warnings.append("log_y requested but y contains non-positive values; kept linear scale")
        panel = spec.get("panel_label")
        title = f"{panel}. {spec.get('title', '')}" if panel else spec.get("title", "")
        ax.set_title(_wrap(title))
        all_text = " ".join([str(spec.get("title", "")), x_label, y_label] + [str(c) for c in categories])
        if _contains_cjk(all_text) and not any(k in font_family for k in ("CJK", "Han", "Hei", "PingFang", "YaHei", "Unicode")):
            render_warnings.append(f"CJK text detected but selected font {font_family!r} may lack glyphs; inspect PDF/PNG")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            if save_output:
                output_base.parent.mkdir(parents=True, exist_ok=True)
                svg_path = output_base.with_suffix(".svg")
                pdf_path = output_base.with_suffix(".pdf")
                png_path = output_base.with_suffix(".png")
                fig.savefig(svg_path, format="svg", metadata={"Creator": "research-data-visualization", "Date": None})
                fig.savefig(pdf_path, format="pdf", metadata={"Title": spec.get("title", ""), "Author": "research-data-visualization", "Creator": "Matplotlib"})
                dpi = int(spec.get("dpi", 300))
                fig.savefig(png_path, format="png", dpi=dpi, metadata={"Software": "research-data-visualization", "dpi": str(dpi)})
            else:
                svg_path = pdf_path = png_path = None
                fig.canvas.draw()
            for w in caught:
                render_warnings.append(str(w.message))
    finally:
        if created:
            plt.close(fig)
    caption = build_caption(spec, stats)
    rationale = spec.get("rationale") or default_rationale(spec)
    data_path = summary_path = None
    if save_output:
        data_path = work_dir / f"{output_base.name}_data.csv"
        chart_df.to_csv(data_path, index=False, encoding="utf-8-sig")
        summary_path = work_dir / f"{output_base.name}_summary.json"
        summary_path.write_text(json.dumps({"spec": spec, "statistics": stats, "caption": caption,
                                            "rationale": rationale, "warnings": render_warnings},
                                           ensure_ascii=False, indent=2), encoding="utf-8")
    legend_labels = []
    if hue and hue in df.columns:
        legend_labels = [str(v) for v in pd.unique(df[hue])]
    elif ctype in {"bar", "box", "count"} and x and x in df.columns:
        legend_labels = [str(v) for v in pd.unique(df[x])]
    return {"id": spec["id"], "chart_type": ctype, "title": spec.get("title"),
            "legend_labels": legend_labels,
            "svg": str(svg_path) if svg_path else None, "pdf": str(pdf_path) if pdf_path else None,
            "png": str(png_path) if png_path else None,
            "data": str(data_path) if data_path else None, "summary": str(summary_path) if summary_path else None,
            "caption": caption, "rationale": rationale, "statistics": stats,
            "warnings": render_warnings, "layout_issues": _layout_issues(fig) if not created else [],
            "spec": spec}


def render_composite(charts: list[dict], profile: dict, output_dir: Path,
                     work_dir: Path, font_family: str, figure_contract: dict | None = None) -> dict | None:
    """Compose multiple charts into one exact-size, editable multi-panel figure."""
    if len(charts) < 2:
        return None
    plt, _ = configure_matplotlib()
    contract = figure_contract or {}
    width_mm = float(contract.get("target_width_mm") or 183.0)
    n = len(charts)
    ncols = 1 if width_mm < 120 else (2 if n <= 4 else 3)
    nrows = int(math.ceil(n / ncols))
    height_mm = float(contract.get("target_height_mm") or max(72.0, 58.0 * nrows))
    fig = plt.figure(figsize=(width_mm / 25.4, height_mm / 25.4), layout="constrained")
    axes = fig.subplots(nrows, ncols, squeeze=False)
    flat_axes = axes.ravel()
    warnings_out: list[str] = []
    panel_records = []
    for i, chart in enumerate(charts):
        ax = flat_axes[i]
        try:
            df, _ = load_table_by_id(profile, chart["spec"].get("source_id"))
            prepared, _ = prepare_data(df, chart["spec"])
            stats, chart_df = compute_statistics(prepared, chart["spec"])
            spec = dict(chart["spec"])
            spec["panel_label"] = chr(ord("A") + i)
            spec["width_inches"] = width_mm / 25.4 / max(1, ncols)
            drawn = render_chart(prepared, spec, stats, chart_df, None, None, font_family,
                                 ax=ax, fig=fig, save_output=False)
            warnings_out.extend(f"{chart['id']}: {w}" for w in drawn.get("warnings", []))
            warnings_out.extend(f"{chart['id']}: {w}" for w in drawn.get("layout_issues", []))
            panel_records.append({"panel": spec["panel_label"], "chart_id": chart["id"],
                                  "title": chart.get("title"), "role": contract.get("panels", [{}])[i].get("role", "supporting")
                                  if i < len(contract.get("panels", [])) else "supporting"})
        except Exception as exc:
            warnings_out.append(f"{chart['id']}: composite panel failed: {type(exc).__name__}: {exc}")
            ax.set_visible(False)
    for ax in flat_axes[n:]:
        ax.set_visible(False)
    layout_issues = _layout_issues(fig)
    warnings_out.extend(layout_issues)
    output_dir.mkdir(parents=True, exist_ok=True)
    svg_path = output_dir / "figure.svg"
    pdf_path = output_dir / "figure.pdf"
    png_path = output_dir / "figure.png"
    dpi = int(contract.get("dpi") or 300)
    fig.savefig(svg_path, format="svg", metadata={"Creator": "research-data-visualization", "Date": None})
    fig.savefig(pdf_path, format="pdf", metadata={"Title": contract.get("core_question") or "Research figure",
                                                  "Author": "research-data-visualization", "Creator": "Matplotlib"})
    fig.savefig(png_path, format="png", dpi=dpi, metadata={"Software": "research-data-visualization", "dpi": str(dpi)})
    plt.close(fig)
    visual_dir = output_dir / "visual_qa"
    visual_dir.mkdir(parents=True, exist_ok=True)
    visual_path = visual_dir / "page-1.png"
    method = None
    if shutil.which("pdftoppm"):
        prefix = visual_dir / "page"
        p = subprocess.run(["pdftoppm", "-png", "-r", "150", str(pdf_path), str(prefix)],
                           capture_output=True, text=True, timeout=60)
        candidate = visual_dir / "page-1.png"
        if p.returncode == 0 and candidate.exists():
            method = "pdftoppm-150dpi"
        else:
            warnings_out.append(f"pdftoppm failed: {p.stderr.strip()[:300]}")
    if method is None and png_path.exists():
        shutil.copy2(png_path, visual_path)
        method = "png-copy-300dpi"
    visual_qa = {"status": "rendered_pending_agent_review", "method": method,
                 "path": str(visual_path) if visual_path.exists() else None,
                 "layout_issues": layout_issues, "warnings": warnings_out,
                 "checklist": ["final-size font legibility", "no title/axis/legend collision",
                               "panel order and labels", "consistent terminology and colors",
                               "error/n labels visible", "no clipped borders"]}
    write_json_local(visual_dir / "visual_qa.json", visual_qa)
    return {"svg": str(svg_path), "pdf": str(pdf_path), "png": str(png_path),
            "width_mm": width_mm, "height_mm": height_mm, "dpi": dpi,
            "panels": panel_records, "layout_issues": layout_issues,
            "warnings": warnings_out, "visual_qa": str(visual_dir / "visual_qa.json")}


def render_single_visual_qa(chart: dict, output_dir: Path) -> dict:
    """Export the documented rendered-review artifact for a single-panel figure."""
    visual_dir = output_dir / "visual_qa"
    visual_dir.mkdir(parents=True, exist_ok=True)
    visual_path = visual_dir / "page-1.png"
    pdf_path = Path(chart["pdf"])
    png_path = Path(chart["png"])
    warnings_out: list[str] = []
    method = None
    if shutil.which("pdftoppm"):
        prefix = visual_dir / "page"
        try:
            p = subprocess.run(["pdftoppm", "-png", "-r", "150", str(pdf_path), str(prefix)],
                               capture_output=True, text=True, timeout=60)
            if p.returncode == 0 and visual_path.exists():
                method = "pdftoppm-150dpi"
            else:
                warnings_out.append(f"pdftoppm failed: {p.stderr.strip()[:300]}")
        except Exception as exc:
            warnings_out.append(f"pdftoppm unavailable: {type(exc).__name__}: {exc}")
    if method is None and png_path.exists():
        shutil.copy2(png_path, visual_path)
        method = "png-copy-300dpi"
    visual_qa = {"status": "rendered_pending_agent_review", "method": method,
                 "path": str(visual_path) if visual_path.exists() else None,
                 "layout_issues": chart.get("layout_issues") or [], "warnings": warnings_out,
                 "checklist": ["final-size font legibility", "no title/axis/legend collision",
                               "consistent terminology and colors", "error/n labels visible",
                               "no clipped borders"]}
    visual_json = visual_dir / "visual_qa.json"
    write_json_local(visual_json, visual_qa)
    return {"visual_qa": str(visual_json), "warnings": warnings_out}


def write_json_local(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def default_rationale(spec: dict) -> str:
    ctype = spec["chart_type"]
    return {
        "scatter": "Position encodes two continuous variables; markers distinguish groups without implying category order.",
        "line": "Position and connected order encode change over an ordered x variable; not used for unordered categories.",
        "bar": "Length from a zero baseline encodes grouped summaries; error bars and n make uncertainty explicit.",
        "box": "Boxes summarize distribution quantiles while overlaid points expose spread and sample size.",
        "hist": "Adjacent bins show the distribution of one continuous variable without angle or area distortion.",
        "heatmap": "Ordered numeric columns and a perceptually uniform sequential colormap show correlation structure.",
        "count": "A zero-baseline bar chart compares category frequencies without pie-chart angle distortion.",
    }.get(ctype, "Chart selected from data type and analysis purpose.")


def build_caption(spec: dict, stats: dict) -> str:
    ctype = spec["chart_type"]
    pieces = [str(spec.get("caption") or spec.get("title") or ctype).strip()]
    if stats.get("n_rows") is not None:
        pieces.append(f"n={stats['n_rows']} plotted rows")
    if ctype == "bar":
        pieces.append(f"Bars show {stats.get('aggregation', 'mean')}; error bars show {stats.get('error_definition', 'sd')}.")
    elif ctype == "box":
        pieces.append("Boxes show median and interquartile range; whiskers follow the 1.5×IQR rule; points show observations.")
    elif ctype == "hist":
        pieces.append("Counts are shown per bin; the dashed line marks the mean when available.")
    elif ctype == "heatmap":
        pieces.append(f"Cells show {stats.get('method', 'pearson')} correlation coefficients; pairwise missing values are excluded.")
    elif ctype == "scatter" and stats.get("pearson_r") is not None:
        pieces.append(f"Pearson r={_fmt(stats['pearson_r'])}")
        if stats.get("pearson_p") is not None:
            pieces.append(f"p={_fmt(stats['pearson_p'])}")
    sig = stats.get("significance")
    if isinstance(sig, dict) and sig.get("p_value") is not None:
        pieces.append(f"{sig.get('test')} p={_fmt(sig['p_value'])}; no multiplicity correction unless explicitly requested.")
    if not spec.get("unit_y") and spec.get("y"):
        if spec.get("y") == "__value__":
            pieces.append("Values retain the units of their source series; no cross-series unit conversion was applied.")
        else:
            unit = _unit_from_name(spec["y"])
            if not unit:
                pieces.append(f"Unit for {_base_label(spec['y'])} was not specified in the source or plan; no unit was invented.")
    return " ".join(pieces)

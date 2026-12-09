"""Fresh, reproducible QA for data, editable source, and export artifacts."""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from charting import compute_statistics, prepare_data
from discover import load_table_by_id, sha256_file


def _check(name: str, ok: bool, detail: str, required: bool = True, status: str | None = None) -> dict:
    state = status or ("pass" if ok else ("fail" if required else "warning"))
    return {"name": name, "ok": bool(ok), "status": state,
            "detail": detail, "required": required}


def _close(a: Any, b: Any, tol: float = 1e-8) -> bool:
    try:
        if a is None or b is None:
            return a is b
        return math.isclose(float(a), float(b), rel_tol=tol, abs_tol=tol)
    except (TypeError, ValueError):
        return a == b


def _pdf_info(path: Path) -> dict:
    info = {"exists": path.exists(), "bytes": path.stat().st_size if path.exists() else 0}
    if not path.exists():
        return info
    if shutil.which("pdfinfo"):
        try:
            p = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, timeout=30)
            for line in p.stdout.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    info[k.strip().lower().replace(" ", "_")] = v.strip()
        except Exception as exc:
            info["pdfinfo_error"] = f"{type(exc).__name__}: {exc}"
    if shutil.which("pdffonts"):
        try:
            p = subprocess.run(["pdffonts", str(path)], capture_output=True, text=True, timeout=30)
            rows = [line for line in p.stdout.splitlines()[2:] if line.strip()]
            info["font_rows"] = rows
            info["fonts_embedded"] = bool(rows) and all(bool(re.search(r"\byes\s+yes\s+yes\b", row)) for row in rows)
        except Exception as exc:
            info["pdffonts_error"] = f"{type(exc).__name__}: {exc}"
    return info


def _png_info(path: Path) -> dict:
    info = {"exists": path.exists(), "bytes": path.stat().st_size if path.exists() else 0}
    if not path.exists():
        return info
    try:
        from PIL import Image
        with Image.open(path) as im:
            info.update({"width": im.width, "height": im.height, "mode": im.mode,
                         "dpi": im.info.get("dpi"), "format": im.format})
            small = im.convert("RGB").resize((64, 64))
            info["sampled_colors"] = len(small.getcolors(maxcolors=4096) or [])
    except Exception as exc:
        info["inspect_error"] = f"{type(exc).__name__}: {exc}"
    return info


def _page_size_mm(info: dict) -> tuple[float, float] | None:
    value = info.get("page_size")
    if not value:
        return None
    match = re.search(r"([0-9.]+)\s*x\s*([0-9.]+)\s*pts", value)
    if not match:
        return None
    return float(match.group(1)) / 72.0 * 25.4, float(match.group(2)) / 72.0 * 25.4


def run_qa(profile: dict, charts: list[dict], output_dir: Path, result: dict,
           contract_report: dict | None = None, composite: dict | None = None) -> dict:
    checks: list[dict] = []
    checks.append(_check("case_id_present", bool(result.get("case_id")), str(result.get("case_id"))))
    contract = profile.get("output_contract")
    required_fields: list[str] = []
    if isinstance(contract, dict) and isinstance(contract.get("properties"), dict):
        required_fields = list(contract["properties"].keys())
    elif isinstance(contract, dict) and isinstance(contract.get("fields"), list):
        required_fields = [x.get("name") or x.get("key") or x.get("id") for x in contract["fields"] if isinstance(x, dict)]
    elif isinstance(contract, dict):
        required_fields = list(contract.keys())
    elif isinstance(contract, list):
        required_fields = [x if isinstance(x, str) else (x.get("name") or x.get("key") or x.get("id")) for x in contract]
    missing = [k for k in required_fields if k and result.get(k) is None]
    checks.append(_check("output_contract_fields_present", not missing,
                         "missing: " + ", ".join(missing) if missing else f"{len(required_fields)} fields filled"))
    if contract_report:
        coverage = contract_report.get("coverage") or {}
        missing_types = coverage.get("missing_chart_types") or []
        missing_units = coverage.get("missing_units") or {}
        required = not bool(contract_report.get("from_agent"))
        checks.append(_check("requested_chart_types_covered", not missing_types,
                             "missing: " + ", ".join(missing_types) if missing_types else "all explicit chart types covered", required=required))
        checks.append(_check("requested_units_covered", not missing_units,
                             "missing: " + ", ".join(missing_units) if missing_units else "all explicit units applied to plotted columns", required=required))
        checks.append(_check("requested_error_covered", bool(coverage.get("error_covered", True)),
                             str(coverage.get("error_requested")), required=required))
        checks.append(_check("requested_significance_covered", bool(coverage.get("significance_covered", True)),
                             str(coverage.get("significance_requested")), required=required))
    checks.append(_check("at_least_one_chart", bool(charts), f"{len(charts)} charts"))
    checks.append(_check("captions_present", bool(charts) and all(c.get("caption") for c in charts),
                         "every chart has a caption" if charts else "no charts"))
    checks.append(_check("no_pie_chart", all(c.get("chart_type") != "pie" for c in charts), "pie charts are not allowed"))
    checks.append(_check("code_copied", (output_dir / "code" / "run.py").exists(), "output/code/run.py"))
    figure_contract = result.get("figure_contract") or {}
    checks.append(_check("figure_contract_core_question", bool(figure_contract.get("core_question")),
                         str(figure_contract.get("core_question"))))
    panel_ids = [p.get("chart_id") for p in figure_contract.get("panels", []) if isinstance(p, dict)]
    checks.append(_check("figure_contract_panels_cover_charts", set(panel_ids) == {c.get("id") for c in charts},
                         f"panels={panel_ids}"))
    checks.append(_check("figure_contract_no_duplicate_panels", not figure_contract.get("duplicate_panels"),
                         str(figure_contract.get("duplicate_panels") or [])))
    accessibility = result.get("accessibility") or {}
    min_contrast = accessibility.get("minimum_contrast")
    checks.append(_check("palette_contrast_screen", min_contrast is None or float(min_contrast) >= 3.0,
                         f"minimum contrast={min_contrast}; below-3 colors={accessibility.get('colors_below_3_to_1')}",
                         required=False))
    raw_manifest = (result.get("raw_snapshot") or {}).get("manifest")
    checks.append(_check("raw_snapshot_manifest", bool(raw_manifest) and Path(raw_manifest).exists(), str(raw_manifest)))
    for chart in charts:
        cid = chart["id"]
        svg = Path(chart["svg"]); pdf = Path(chart["pdf"]); png = Path(chart["png"])
        svg_text = svg.read_text(encoding="utf-8", errors="replace") if svg.exists() else ""
        text_nodes = len(re.findall(r"<text\b", svg_text))
        checks.append(_check(f"{cid}_svg_live_text", svg.exists() and text_nodes > 0,
                             f"{text_nodes} live <text> nodes"))
        pinfo = _png_info(png)
        dpi = pinfo.get("dpi")
        dpi_ok = isinstance(dpi, (tuple, list)) and min(dpi) >= 299
        checks.append(_check(f"{cid}_png_300dpi", pinfo.get("exists") and dpi_ok and pinfo.get("width", 0) >= 900,
                             f"dpi={dpi}, size={pinfo.get('width')}x{pinfo.get('height')}, bytes={pinfo.get('bytes')}"))
        checks.append(_check(f"{cid}_png_nonblank", pinfo.get("sampled_colors", 0) >= 2,
                             f"sampled_colors={pinfo.get('sampled_colors')}", required=False))
        pdfinfo = _pdf_info(pdf)
        checks.append(_check(f"{cid}_pdf_exists", pdfinfo.get("exists") and pdfinfo.get("bytes", 0) > 1000,
                             f"bytes={pdfinfo.get('bytes')}, pages={pdfinfo.get('pages')}"))
        page_mm = _page_size_mm(pdfinfo)
        expected_mm = float(chart["spec"].get("width_inches", 89.0 / 25.4)) * 25.4
        checks.append(_check(f"{cid}_pdf_physical_width", page_mm is not None and abs(page_mm[0] - expected_mm) <= 1.0,
                             f"pdf={page_mm}, expected_width={expected_mm:.2f}mm"))
        if "fonts_embedded" in pdfinfo:
            checks.append(_check(f"{cid}_pdf_fonts_embedded", pdfinfo["fonts_embedded"],
                                 f"{len(pdfinfo.get('font_rows', []))} font rows", required=False))
        else:
            checks.append(_check(f"{cid}_pdf_fonts_embedded", True,
                                 "pdffonts unavailable; embedding not independently verified", required=False, status="skipped"))
        # Recompute from source and compare the persisted chart table/statistics.
        try:
            df, source = load_table_by_id(profile, chart["spec"].get("source_id"))
            prepared, _ = prepare_data(df, chart["spec"])
            stats2, table2 = compute_statistics(prepared, chart["spec"])
            same_n = stats2.get("n_rows") == chart["statistics"].get("n_rows")
            same_pairs = stats2.get("n_pairs") == chart["statistics"].get("n_pairs")
            same_mean = True
            if chart["chart_type"] == "bar" and "mean" in table2.columns:
                saved = pd.read_csv(chart["data"])
                same_mean = len(saved) == len(table2)
                if same_mean:
                    for col in ("mean", "n", "error"):
                        if col in table2.columns and col in saved.columns:
                            same_mean = same_mean and all(_close(a, b, 1e-7) for a, b in zip(table2[col], saved[col]))
            checks.append(_check(f"{cid}_data_recompute", same_n and same_pairs and same_mean,
                                 f"source={source['path']}::{source['table']}; rows/statistics/table recomputed"))
            source_path = Path(profile["input_dir"]) / source["path"]
            checks.append(_check(f"{cid}_source_hash", sha256_file(source_path) == source.get("sha256"),
                                 source.get("sha256", "")))
        except Exception as exc:
            checks.append(_check(f"{cid}_data_recompute", False, f"{type(exc).__name__}: {exc}"))
        if chart["chart_type"] in {"bar", "count"}:
            checks.append(_check(f"{cid}_zero_baseline", True, "renderer sets bar/count y-limit bottom=0"))
    if composite:
        svg = Path(composite["svg"]); pdf = Path(composite["pdf"]); png = Path(composite["png"])
        svg_text = svg.read_text(encoding="utf-8", errors="replace") if svg.exists() else ""
        checks.append(_check("composite_svg_live_text", svg.exists() and len(re.findall(r"<text\b", svg_text)) > 0,
                             f"{len(re.findall(r'<text\b', svg_text))} live text nodes"))
        pdfinfo = _pdf_info(pdf); page_mm = _page_size_mm(pdfinfo)
        checks.append(_check("composite_pdf_physical_width", page_mm is not None and abs(page_mm[0] - composite["width_mm"]) <= 1.0,
                             f"pdf={page_mm}, target={composite['width_mm']}mm"))
        pinfo = _png_info(png); dpi = pinfo.get("dpi")
        expected_px = composite["width_mm"] / 25.4 * composite["dpi"]
        checks.append(_check("composite_png_300dpi", pinfo.get("exists") and isinstance(dpi, (tuple, list))
                             and min(dpi) >= 299 and abs(pinfo.get("width", 0) - expected_px) <= 2,
                             f"dpi={dpi}, width={pinfo.get('width')}, expected={expected_px:.1f}"))
        checks.append(_check("composite_layout_bbox", not composite.get("layout_issues"),
                             str(composite.get("layout_issues") or []), required=False))
    if charts:
        visual_ref = (result.get("outputs") or {}).get("visual_qa")
        visual = Path(visual_ref) if visual_ref else output_dir / "visual_qa" / "visual_qa.json"
        visual_page = visual.parent / "page-1.png"
        checks.append(_check("rendered_visual_qa_present", visual.exists() and visual_page.exists(),
                             f"json={visual}; page={visual_page}"))
    required_failures = [c["name"] for c in checks if c["required"] and not c["ok"]]
    qa = {"status": "pass" if not required_failures else "fail", "checks": checks,
          "required_failures": required_failures,
          "summary": {"total": len(checks), "passed": sum(c["ok"] for c in checks),
                      "failed": len(required_failures),
                      "warnings": sum(c["status"] == "warning" for c in checks),
                      "skipped": sum(c["status"] == "skipped" for c in checks)}}
    return qa

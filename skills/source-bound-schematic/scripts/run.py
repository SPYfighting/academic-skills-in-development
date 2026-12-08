#!/usr/bin/env python3
"""Build a source-bound editable scientific schematic and its evidence record."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

from discover import discover
from export import export_pdf, export_png, inspect_pdf
from model import load_json, normalize_spec, validate_spec, write_json
from qa import check_pdf, check_png, check_svg
from render import render_svg
from svgedit import apply_edits

HERE = Path(__file__).resolve().parent


def _now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _resolve(path, base_dirs):
    if not path:
        return None
    p = Path(path)
    if p.is_absolute():
        return p
    for base in base_dirs:
        candidate = Path(base) / p
        if candidate.exists():
            return candidate
    return Path(base_dirs[0]) / p


def _template(profile):
    return {
        "case_id": profile.get("case_id"),
        "title": "",
        "task_type": profile.get("task_type") or "editable_relationship_schematic",
        "canvas": {"width": 1200, "height": 800, "background": "#FFFFFF"},
        "style": {"font_family": "Arial, Helvetica, sans-serif", "font_size": 14},
        "panels": [{"id": "A", "title": ""}],
        "entities": [],
        "relations": [],
        "groups": [],
        "data": [],
        "evidence": [],
        "uncertainties": [],
        "edit_operations": [],
        "_instructions": [
            "Fill this spec from task.md, case.json, and the actual source files in case_profile.json.",
            "Every entity, relation, and data series must reference an evidence ID.",
            "Use x/y only when the source figure provides coordinates; otherwise leave them null for auto-layout.",
            "If an editable SVG source is provided and must be preserved, set mode='edit', source_svg, and edit_operations.",
        ],
    }


SYNONYMS = {
    "preview": "preview_png", "png": "preview_png", "preview_path": "preview_png",
    "svg": "editable_source", "source": "editable_source", "editable": "editable_source",
    "pdf": "pdf", "pdf_path": "pdf",
    "evidence_count": "evidence", "n_evidence": "evidence",
    "entity_count": "entities", "n_entities": "entities",
    "relation_count": "relations", "n_relations": "relations",
    "data_count": "data_panels", "n_data": "data_panels",
    "description": "summary", "caption": "summary",
}


COUNT_ALIASES = {
    "evidence_count": "evidence", "n_evidence": "evidence",
    "entity_count": "entities", "n_entities": "entities",
    "relation_count": "relations", "n_relations": "relations",
    "data_count": "data_panels", "n_data": "data_panels",
}


def _lookup(result, key, depth=0):
    if depth > 3:
        return None
    if key in COUNT_ALIASES:
        value = (result.get("counts") or {}).get(COUNT_ALIASES[key])
        if value is not None:
            return value
    if key in result and result[key] is not None:
        return result[key]
    sections = ("counts", "outputs") if (str(key).endswith("_count") or str(key).startswith("n_")) else ("outputs", "counts")
    for section in sections:
        value = (result.get(section) or {}).get(key)
        if value is not None:
            return value
    alt = SYNONYMS.get(str(key))
    if alt and alt != key:
        return _lookup(result, alt, depth + 1)
    if key == "summary":
        c = result.get("counts") or {}
        return "Editable source-bound schematic: %s entities, %s relations, %s data panels; status=%s." % (
            c.get("entities", 0), c.get("relations", 0), c.get("data_panels", 0), result.get("status"))
    return None


def _apply_contract(result, contract, outputs):
    missing = []
    if isinstance(contract, dict) and isinstance(contract.get("properties"), dict):
        contract = contract["properties"]
    if isinstance(contract, dict) and isinstance(contract.get("fields"), list):
        contract = contract["fields"]
    if isinstance(contract, dict):
        fields = list(contract.keys())
        for key in fields:
            value = _lookup(result, key)
            if value is None and isinstance(contract.get(key), dict) and "default" in contract[key]:
                value = contract[key]["default"]
            result[key] = value
            if value is None:
                missing.append(key)
    elif isinstance(contract, list):
        for item in contract:
            if isinstance(item, str):
                key, default = item, None
            elif isinstance(item, dict):
                key = item.get("name") or item.get("key") or item.get("id")
                default = item.get("default")
            else:
                continue
            if not key:
                continue
            value = _lookup(result, key)
            if value is None and default is not None:
                value = default
            result[key] = value
            if value is None:
                missing.append(key)
    return missing


def render_case(spec_path, output_dir, work_dir, input_dir=None, profile=None):
    output_dir = Path(output_dir)
    work_dir = Path(work_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    log = []
    raw = load_json(spec_path)
    base_dirs = [work_dir, input_dir or work_dir, Path(spec_path).parent]
    spec = normalize_spec(raw, base_dirs[0])
    mode = str(raw.get("mode") or ("edit" if raw.get("source_svg") and raw.get("edit_operations") else "generate"))
    if mode == "edit":
        errors, warnings = [], []
        if not spec.get("evidence") and input_dir:
            task_path = Path(input_dir) / "task.md"
            if task_path.exists():
                task_text = task_path.read_text(encoding="utf-8", errors="replace")
                spec["evidence"] = [{"id": "EV-EDIT", "source": "task.md", "locator": "edit instruction",
                                     "quote": task_text[:400]}]
        if not raw.get("source_svg"):
            errors.append("edit mode requires source_svg")
    else:
        errors, warnings = validate_spec(spec)
    uncertainties = [str(x) for x in (raw.get("uncertainties") or [])]
    for d in spec.get("data", []):
        if not d.get("series"):
            uncertainties.append("data panel %s has no series; no chart was drawn" % d.get("id"))
    if errors:
        result = {
            "case_id": spec.get("case_id"),
            "status": "failed",
            "errors": errors,
            "warnings": warnings,
            "generated_at": _now(),
        }
        write_json(output_dir / "result.json", result)
        return 2, result, log

    svg_path = output_dir / "figure.svg"
    changes = []
    if mode == "edit":
        source_svg = _resolve(raw.get("source_svg"), base_dirs)
        if not source_svg or not source_svg.exists():
            uncertainties.append("source_svg was requested but not found; fell back to regeneration")
            mode = "generate"
        else:
            changes = apply_edits(source_svg, raw.get("edit_operations") or [], svg_path, work_dir)
            log.append("source-preserving edit of %s -> %s" % (source_svg, svg_path))
            failed_edits = [c for c in changes if not c.get("ok")]
            if failed_edits:
                uncertainties.append("%d edit operation(s) did not match the source" % len(failed_edits))
    if mode != "edit" or not svg_path.exists():
        svg, meta = render_svg(spec)
        svg_path.write_text(svg, encoding="utf-8")
        log.append("rendered new SVG from %d entities, %d relations, %d data panels" %
                   (len(spec["entities"]), len(spec["relations"]), len(spec["data"])))
        write_json(work_dir / "layout.json", meta)

    pdf_path = output_dir / "figure.pdf"
    png_path = output_dir / "figure.png"
    pdf_res = export_pdf(svg_path, pdf_path, log)
    png_res = export_png(svg_path, png_path, log, dpi=int(raw.get("dpi") or 300))
    pdf_info = inspect_pdf(pdf_path)

    # QA: for regenerated figures use semantic checks; for source edits use structural checks only.
    checks = []
    if mode == "edit":
        checks = [{"name": "svg_well_formed", "ok": True, "detail": "XML parsed"}]
        import xml.etree.ElementTree as ET
        root = ET.parse(str(svg_path)).getroot()
        ns = "{http://www.w3.org/2000/svg}"
        checks.append({"name": "edited_svg_text", "ok": len(root.findall(".//" + ns + "text")) > 0,
                       "detail": "%d text elements" % len(root.findall(".//" + ns + "text"))})
        checks.append({"name": "source_preserved", "ok": all(c.get("ok") for c in changes),
                       "detail": "%d/%d edits applied" % (sum(1 for c in changes if c.get("ok")), len(changes))})
    else:
        meta = load_json(work_dir / "layout.json") if (work_dir / "layout.json").exists() else {}
        checks += check_svg(svg_path, spec, meta)
    checks += check_png(png_path)
    checks += check_pdf(pdf_info)
    if not pdf_res.get("ok"):
        uncertainties.append("PDF export failed: %s" % pdf_res.get("error"))
    if not png_res.get("ok"):
        uncertainties.append("PNG preview failed: %s" % png_res.get("error"))

    failed = [c for c in checks if not c.get("ok")]
    status = "success" if not failed and not uncertainties else "partial"
    if not svg_path.exists():
        status = "failed"

    evidence = spec.get("evidence", [])
    write_json(output_dir / "evidence.json", {
        "case_id": spec.get("case_id"),
        "evidence": evidence,
        "entity_map": {e["id"]: e.get("evidence", []) for e in spec["entities"]},
        "relation_map": {r["id"]: r.get("evidence", []) for r in spec["relations"]},
        "data_map": {d["id"]: d.get("evidence", []) for d in spec["data"]},
    })
    write_json(output_dir / "changes.json", {"mode": mode, "operations": changes})
    write_json(output_dir / "qa.json", {"checks": checks, "pdf": pdf_info, "export": {"pdf": pdf_res, "png": png_res}})
    (output_dir / "run.log").write_text("\n".join(log) + "\n", encoding="utf-8")

    outputs = {
        "editable_source": str(svg_path),
        "pdf": str(pdf_path) if pdf_path.exists() else None,
        "preview_png": str(png_path) if png_path.exists() else None,
        "evidence": str(output_dir / "evidence.json"),
        "changes": str(output_dir / "changes.json"),
        "qa": str(output_dir / "qa.json"),
        "run_log": str(output_dir / "run.log"),
    }
    for extra in ("svg_inventory.json", "edit_plan.json"):
        if (work_dir / extra).exists():
            outputs[extra.replace(".json", "")] = str(work_dir / extra)
    if mode == "edit":
        import xml.etree.ElementTree as ET
        root = ET.parse(str(svg_path)).getroot()
        ns = "{http://www.w3.org/2000/svg}"
        edit_texts = root.findall(".//" + ns + "text")
        edit_arrows = [el for el in root.iter() if el.get("marker-end") or el.get("marker-start")]
        counts = {"entities": len(edit_texts), "relations": len(edit_arrows),
                  "data_panels": 0, "evidence": len(evidence)}
    else:
        counts = {"entities": len(spec["entities"]), "relations": len(spec["relations"]),
                  "data_panels": len(spec["data"]), "evidence": len(evidence)}
    result = {
        "case_id": spec.get("case_id"),
        "status": status,
        "task_type": spec.get("task_type"),
        "title": spec.get("title"),
        "generated_at": _now(),
        "mode": mode,
        "outputs": outputs,
        "counts": counts,
        "checks": checks,
        "uncertainties": uncertainties,
        "warnings": warnings,
        "sources": [e.get("source") for e in evidence],
        "data": [{"id": d.get("id"), "chart": d.get("chart"), "x_label": d.get("x_label"),
                  "y_label": d.get("y_label"), "categories": len(d.get("categories") or []),
                  "series": [{"label": x.get("label"), "values": len(x.get("values") or []),
                              "has_errors": bool(x.get("errors"))} for x in d.get("series") or []],
                  "evidence": d.get("evidence", [])} for d in spec.get("data", [])],
    }
    contract = (profile or {}).get("output_contract") if profile else None
    if contract is None and (work_dir / "case_profile.json").exists():
        contract = load_json(work_dir / "case_profile.json").get("output_contract")
    result["artifacts"] = [
        {"path": outputs["editable_source"], "type": "figure", "format": "svg"},
        {"path": outputs.get("pdf"), "type": "figure", "format": "pdf"},
        {"path": outputs.get("preview_png"), "type": "figure", "format": "png"},
        {"path": outputs["evidence"], "type": "data", "format": "json"},
        {"path": outputs["qa"], "type": "data", "format": "json"},
    ]
    for key in ("svg_inventory", "edit_plan"):
        if outputs.get(key):
            result["artifacts"].append({"path": outputs[key], "type": "data", "format": "json"})
    result["result"] = {
        "summary": _lookup(result, "summary"),
        "status": result["status"],
        "counts": result["counts"],
        "outputs": outputs,
    }
    missing_contract = _apply_contract(result, contract, outputs) if contract else []
    if missing_contract:
        result["uncertainties"].append("output_contract fields not filled: " + ", ".join(missing_contract))
        result["status"] = "partial"
    write_json(output_dir / "result.json", result)
    write_json(work_dir / "result.json", result)
    return (0 if status == "success" else 1), result, log


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build a source-bound editable scientific schematic.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("discover")
    d.add_argument("--input", default="/input")
    d.add_argument("--work", default="/app/work")
    r = sub.add_parser("render")
    r.add_argument("--spec", required=True)
    r.add_argument("--output", default="/app/output")
    r.add_argument("--work", default="/app/work")
    r.add_argument("--input", default="/input")
    a = sub.add_parser("all")
    a.add_argument("--input", default="/input")
    a.add_argument("--output", default="/app/output")
    a.add_argument("--work", default="/app/work")
    au = sub.add_parser("autospec")
    au.add_argument("--input", default="/input")
    au.add_argument("--work", default="/app/work")
    au.add_argument("--write-spec", action="store_true", help="write spec.json directly instead of spec.auto.json")
    iv = sub.add_parser("inventory")
    iv.add_argument("--svg", required=True)
    iv.add_argument("--out", default="/app/work/svg_inventory.json")
    iv.add_argument("--prepared", default=None, help="write an ID-annotated SVG copy here")
    ep = sub.add_parser("editplan")
    ep.add_argument("--inventory", required=True)
    ep.add_argument("--task", default="/input/task.md")
    ep.add_argument("--out", default="/app/work/edit_plan.json")
    cv = sub.add_parser("convert")
    cv.add_argument("--pdf", required=True)
    cv.add_argument("--out", required=True)
    sub.add_parser("doctor")
    args = ap.parse_args(argv)

    if args.cmd == "autospec":
        from auto_spec import build as build_auto
        profile = discover(args.input, args.work)
        spec = build_auto(profile)
        target = Path(args.work) / ("spec.json" if args.write_spec else "spec.auto.json")
        write_json(target, spec)
        print(json.dumps({"path": str(target), "entities": len(spec["entities"]),
                          "relations": len(spec["relations"]), "data": len(spec["data"]),
                          "evidence": len(spec["evidence"]),
                          "next": "Review every entity/relation/value, then copy or rename to spec.json and render."},
                         ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "inventory":
        from svg_inventory import inventory
        prepared = args.prepared or str(Path(args.out).with_suffix(".svg"))
        inv = inventory(args.svg, prepared_svg=prepared)
        write_json(args.out, inv)
        print(json.dumps({"out": args.out, "prepared": prepared, "counts": inv["counts"]}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "editplan":
        from svg_edit_plan import plan
        inv = load_json(args.inventory)
        task = Path(args.task).read_text(encoding="utf-8", errors="replace") if Path(args.task).exists() else ""
        result = plan(task, inv)
        write_json(args.out, result)
        print(json.dumps({"out": args.out, "ops": result["count"], "unmatched": len(result["unmatched"])}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "convert":
        from export import convert_pdf_to_svg
        log = []
        result = convert_pdf_to_svg(args.pdf, args.out, log)
        print(json.dumps({"result": result, "log": log[-8:]}, ensure_ascii=False, indent=2))
        return 0 if result.get("ok") else 1

    if args.cmd == "doctor":
        import platform
        import shutil
        print("python:", platform.python_version(), platform.platform())
        for mod in ("cairosvg", "PIL", "reportlab", "svglib", "pptx", "fitz", "pdfplumber"):
            try:
                __import__(mod)
                print(mod + ":", "available")
            except Exception:
                print(mod + ":", "missing")
        for cmd in ("rsvg-convert", "inkscape", "soffice", "pdftocairo", "pdftoppm", "pdftotext", "pdffonts", "fc-match", "fc-list", "tesseract"):
            print(cmd + ":", shutil.which(cmd) or "missing")
        from export import _browser_path
        print("browser:", _browser_path() or "missing")
        return 0

    if args.cmd == "discover":
        profile = discover(args.input, args.work)
        print(json.dumps({"case_id": profile.get("case_id"), "files": len(profile.get("files", [])),
                          "output_contract": profile.get("output_contract")}, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "render":
        code, result, _ = render_case(args.spec, args.output, args.work, args.input)
        print(json.dumps({"status": result.get("status"), "case_id": result.get("case_id"),
                          "outputs": result.get("outputs")}, ensure_ascii=False, indent=2))
        return code

    profile = discover(args.input, args.work)
    spec_path = Path(args.work) / "spec.json"
    if not spec_path.exists():
        # Guarantee a usable draft instead of stopping with no artifacts.
        from auto_spec import build as build_auto
        draft = build_auto(profile)
        if not draft.get("entities"):
            svg_candidates = [f for f in profile.get("files", []) if f.get("suffix") == ".svg"]
            if not svg_candidates:
                pdf_candidates = [f for f in profile.get("files", []) if f.get("suffix") == ".pdf"]
                if not pdf_candidates:
                    office_candidates = [f for f in profile.get("files", []) if f.get("suffix") in (".pptx", ".docx", ".xlsx")]
                    if office_candidates:
                        from export import convert_office_to_pdf
                        converted_pdf = Path(args.work) / "converted_source.pdf"
                        conv_office = convert_office_to_pdf(office_candidates[0]["abs"], converted_pdf, [])
                        if conv_office.get("ok"):
                            pdf_candidates = [{"abs": str(converted_pdf)}]
                if pdf_candidates:
                    from export import convert_pdf_to_svg
                    converted = Path(args.work) / "converted_source.svg"
                    conv = convert_pdf_to_svg(pdf_candidates[0]["abs"], converted, [])
                    if conv.get("ok"):
                        svg_candidates = [{"abs": str(converted)}]
            if svg_candidates:
                from svg_inventory import inventory
                from svg_edit_plan import plan as plan_edits
                prepared = str(Path(args.work) / "source_with_ids.svg")
                inv = inventory(svg_candidates[0]["abs"], prepared_svg=prepared)
                task_text = profile.get("task_md_preview") or ""
                edit_plan = plan_edits(task_text, inv)
                write_json(Path(args.work) / "svg_inventory.json", inv)
                write_json(Path(args.work) / "edit_plan.json", edit_plan)
                draft = {
                    "case_id": profile.get("case_id"), "mode": "edit",
                    "source_svg": inv.get("prepared_svg") or svg_candidates[0]["abs"], "edit_operations": edit_plan.get("ops", []),
                    "uncertainties": ([] if edit_plan.get("ops") else ["No explicit edit operation was found; the source SVG is copied unchanged and must be edited after review."]),
                }
        write_json(Path(args.work) / "spec.auto.json", draft)
        write_json(spec_path, draft)
        print("No spec.json found; generated a reviewable draft at %s. Rendering it now as a partial result." % (Path(args.work) / "spec.auto.json"))
    code, result, _ = render_case(spec_path, args.output, args.work, args.input, profile)
    print(json.dumps({"status": result.get("status"), "case_id": result.get("case_id"),
                      "outputs": result.get("outputs")}, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())

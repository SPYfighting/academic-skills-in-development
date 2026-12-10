#!/usr/bin/env python3
"""Deterministic SVG/content/export/result-contract QA for a figure series."""
from __future__ import annotations

import argparse
import binascii
import json
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

from contract import (field_value, get_case_id, get_output_contract, load_json,
                      output_path, required_artifacts, required_result_fields, write_json)
from style_bind import inspect_svg_file as inspect_style_binding
from validate_config import validate_configs


def norm(text):
    return " ".join((text or "").split())


def local(element):
    return element.tag.split("}")[-1]


def style_attr(element, name, parents):
    current = element
    while current is not None:
        if element.get(name) is not None and current is element:
            return element.get(name)
        inline = current.get("style") or ""
        for declaration in inline.split(";"):
            key, sep, value = declaration.partition(":")
            if sep and key.strip() == name:
                return value.strip()
        if current.get(name) is not None:
            return current.get(name)
        current = parents.get(current)
    return None


def png_details(path):
    data = Path(path).read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("bad PNG signature")
    offset = 8
    width = height = None
    idat_bytes = 0
    ended = False
    while offset + 12 <= len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        start = offset + 8
        end = start + length
        if end + 4 > len(data):
            raise ValueError("truncated PNG chunk")
        payload = data[start:end]
        expected = struct.unpack(">I", data[end:end + 4])[0]
        actual = binascii.crc32(kind + payload) & 0xFFFFFFFF
        if actual != expected:
            raise ValueError("PNG chunk CRC mismatch: " + kind.decode("ascii", "replace"))
        if kind == b"IHDR":
            if length != 13:
                raise ValueError("bad IHDR")
            width, height = struct.unpack(">II", payload[:8])
        elif kind == b"IDAT":
            idat_bytes += length
        elif kind == b"IEND":
            ended = True
            break
        offset = end + 4
    if not width or not height or not idat_bytes or not ended:
        raise ValueError("PNG lacks dimensions, image data, or IEND")
    return {"width": width, "height": height, "idat_bytes": idat_bytes, "bytes": len(data)}


def style_bind_checks(path, figure, style, notes):
    """Turn the token-binding report into ordinary checks plus advisory notes."""
    checks = []
    try:
        result = inspect_style_binding(path, figure["id"], figure, style)
    except Exception as exc:
        checks.append({"id": "style_bind:" + figure["id"] + ":unavailable",
                       "figure_id": figure["id"], "ok": False,
                       "detail": "style binding could not run: " + str(exc)})
        return checks
    seen = set()
    for target in result["targets"]:
        seen.add(target["id"])
        checks.append({"id": target["id"], "figure_id": figure["id"],
                       "ok": target["ok"], "detail": target["detail"]})
    for blocker in result["blockers"]:
        if blocker["id"] in seen:
            continue
        seen.add(blocker["id"])
        checks.append({"id": blocker["id"], "figure_id": figure["id"],
                       "ok": False, "detail": blocker["detail"]})
    if notes is not None:
        notes["advisories"].extend(result["advisories"])
        notes["exemptions"].extend(result["exemptions"])
    return checks


def inspect_svg(path, figure, mapping, style, style_notes=None):
    checks = []

    def add(name, ok, detail):
        checks.append({"id": name, "figure_id": figure["id"], "ok": bool(ok), "detail": detail})

    try:
        root = ET.parse(str(path)).getroot()
    except Exception as exc:
        add("svg_well_formed", False, str(exc))
        return checks
    add("svg_well_formed", local(root) == "svg", "root=" + local(root))
    add("svg_viewbox", bool(root.get("viewBox")), root.get("viewBox") or "missing viewBox")
    add("layout_orientation", root.get("data-layout-orientation") == figure["orientation"],
        f"expected {figure['orientation']}, got {root.get('data-layout-orientation')}")
    add("style_version", root.get("data-style-version") == figure["style_version"],
        f"expected {figure['style_version']}, got {root.get('data-style-version')}")
    forbidden = [local(e) for e in root.iter() if local(e) in ("script", "foreignObject", "image")]
    add("editable_vector_only", not forbidden, "forbidden/raster elements: " + (", ".join(forbidden) or "none"))
    groups = {e.get("id") for e in root.iter() if local(e) == "g" and e.get("id")}
    add("semantic_layers", {"layer-nodes", "layer-edges"}.issubset(groups),
        "requires layer-nodes and layer-edges groups")
    ids = [e.get("id") for e in root.iter() if e.get("id")]
    add("unique_xml_ids", len(ids) == len(set(ids)), f"{len(ids)} ids, {len(set(ids))} unique")
    objects = {obj["id"]: obj for obj in mapping["objects"]}
    expected_nodes = {node["id"]: node for node in figure["nodes"]}
    node_elements = [e for e in root.iter() if e.get("data-node-id")]
    actual_node_ids = [e.get("data-node-id") for e in node_elements]
    add("node_count", len(node_elements) == figure["node_count"] and len(actual_node_ids) == len(set(actual_node_ids)),
        f"expected {figure['node_count']}, got {len(node_elements)}; duplicates={len(actual_node_ids)-len(set(actual_node_ids))}")
    add("node_identity", set(actual_node_ids) == set(expected_nodes),
        f"missing={sorted(set(expected_nodes)-set(actual_node_ids))}; unexpected={sorted(set(actual_node_ids)-set(expected_nodes))}")
    parents = {child: parent for parent in root.iter() for child in parent}
    for element in node_elements:
        node_id = element.get("data-node-id")
        if node_id not in expected_nodes:
            continue
        node = expected_nodes[node_id]
        obj = objects.get(node["object_id"], {})
        expected = (node["object_id"], obj.get("style_token"), obj.get("render_token"))
        actual = (element.get("data-object-id"), element.get("data-style-token"), element.get("data-render-token"))
        add("node_mapping:" + node_id, actual == expected, f"expected object/style/render={expected}, got {actual}")
        shape = next((child for child in element.iter()
                      if local(child) in ("rect", "circle", "ellipse", "polygon", "path")), None)
        expected_fill = style["palette"][style["object_styles"][obj["style_token"]]["fill"]] if obj.get("style_token") in style["object_styles"] else None
        actual_fill = style_attr(shape, "fill", parents) if shape is not None else None
        add("node_palette:" + node_id, (actual_fill or "").lower() == (expected_fill or "").lower(),
            f"expected {expected_fill}, got {actual_fill}")
        labels = [norm("".join(child.itertext())) for child in element.iter() if local(child) == "text"]
        add("node_label:" + node_id, node["label"] in labels,
            f"expected exact label {node['label']!r}, got {labels}")
    expected_edges = {edge["id"]: edge for edge in figure["edges"]}
    edge_elements = [e for e in root.iter() if e.get("data-edge-id")]
    actual_edge_ids = [e.get("data-edge-id") for e in edge_elements]
    add("edge_identity", len(actual_edge_ids) == len(set(actual_edge_ids)) and set(actual_edge_ids) == set(expected_edges),
        f"missing={sorted(set(expected_edges)-set(actual_edge_ids))}; unexpected={sorted(set(actual_edge_ids)-set(expected_edges))}")
    for element in edge_elements:
        edge_id = element.get("data-edge-id")
        if edge_id not in expected_edges:
            continue
        edge = expected_edges[edge_id]
        expected = (edge["source"], edge["target"], edge["kind"], str(edge["directed"]).lower())
        actual = (element.get("data-source"), element.get("data-target"), element.get("data-edge-kind"), element.get("data-directed"))
        add("edge_semantics:" + edge_id, actual == expected, f"expected source/target/kind/directed={expected}, got {actual}")
        graphics = [element] + list(element.iter())
        has_head = any(child.get("marker-end") for child in graphics)
        add("edge_direction_marker:" + edge_id, has_head == edge["directed"],
            f"directed={edge['directed']}, marker-end present={has_head}")
    text_elements = [e for e in root.iter() if local(e) == "text"]
    texts = [norm("".join(e.itertext())) for e in text_elements]
    missing_text = [text for text in figure["protected_text"] if not any(text in candidate for candidate in texts)]
    add("protected_text", not missing_text, "missing exact protected text: " + repr(missing_text))
    expected_font = style["typography"]["font_family"]
    bad_fonts = []
    for text in text_elements:
        actual = style_attr(text, "font-family", parents)
        if actual != expected_font:
            bad_fonts.append({"text": norm("".join(text.itertext())), "font": actual})
    add("series_font", not bad_fonts, f"expected {expected_font!r}; deviations={bad_fonts}")
    add("live_text", bool(text_elements), f"{len(text_elements)} text elements")
    checks.extend(style_bind_checks(path, figure, style, style_notes))
    return checks


def run_qa(case, mapping, style, runs, result, output_dir, report_path, schema_dir, allow_synthetic):
    checks = []
    style_notes = {"advisories": [], "exemptions": []}

    def add(name, ok, detail):
        checks.append({"id": name, "ok": bool(ok), "detail": detail})

    schema_errors = validate_configs(mapping, style, load_json(schema_dir / "asset-map.schema.json"),
                                     load_json(schema_dir / "style.schema.json"))
    add("config_schemas_and_references", not schema_errors, schema_errors or "mapping/style valid")
    add("result_case_id", result.get("case_id") == get_case_id(case) == mapping.get("case_id"),
        f"case={get_case_id(case)}, mapping={mapping.get('case_id')}, result={result.get('case_id')}")
    for figure in mapping.get("figures", []):
        try:
            svg_path = output_path(output_dir, figure["svg"])
            png_path = output_path(output_dir, figure["png"])
        except Exception as exc:
            add("safe_paths:" + figure.get("id", "?"), False, str(exc))
            continue
        if not svg_path.is_file():
            add("svg_exists:" + figure["id"], False, figure["svg"])
        else:
            checks.extend(inspect_svg(svg_path, figure, mapping, style, style_notes))
        try:
            details = png_details(png_path)
            add("png_valid:" + figure["id"], details["width"] >= 2 and details["height"] >= 2, details)
        except Exception as exc:
            add("png_valid:" + figure["id"], False, str(exc))
    run_records = runs.get("runs", []) if isinstance(runs, dict) else runs
    if not isinstance(run_records, list):
        run_records = []
    synthetic_used = False
    for figure in mapping.get("figures", []):
        matching = [run for run in run_records if isinstance(run, dict) and run.get("figure_id") == figure["id"]]
        completed = [run for run in matching if run.get("status") == "completed"]
        add("generation_record:" + figure["id"], bool(completed), f"{len(completed)} completed records")
        for run in completed:
            synthetic = bool(run.get("synthetic"))
            synthetic_used = synthetic_used or synthetic
            add("generation_provenance:" + figure["id"], bool(run.get("tool")) and bool(run.get("model")),
                {"tool": run.get("tool"), "model": run.get("model"), "synthetic": synthetic})
            add("generation_not_synthetic:" + figure["id"], allow_synthetic or not synthetic,
                "synthetic fixture allowed for local structural test" if synthetic and allow_synthetic else f"synthetic={synthetic}")
    if not mapping.get("figures"):
        add("generation_records_nonempty", False, "no figures")
    if not allow_synthetic:
        visual = result.get("visual_review") or {}
        add("agent_visual_review", visual.get("status") == "passed",
            "real runs require result.visual_review.status='passed' after inspecting every final PNG")
    contract = get_output_contract(case)
    for relative in required_artifacts(contract):
        try:
            path = output_path(output_dir, relative)
            exists = path.is_file() and path.stat().st_size > 0
            if path.resolve() == Path(report_path).resolve():
                exists = True  # this report is atomically written at the end
            add("contract_artifact:" + relative, exists, str(path))
        except Exception as exc:
            add("contract_artifact:" + relative, False, str(exc))
    for field in required_result_fields(contract):
        value, present = field_value(result, field)
        add("contract_result_field:" + field, present and value not in (None, ""), repr(value)[:500])
    warnings = []
    if synthetic_used:
        warnings.append("Synthetic fixtures passed structural QA only; this is not evidence of image-model quality.")
    warnings.append("Automated QA cannot prove scientific meaning or aesthetic quality; Harness Agent must inspect every final PNG against scientific_statements and the source figures.")
    return {
        "case_id": get_case_id(case),
        "ok": all(check["ok"] for check in checks),
        "mode": "synthetic-structural-test" if synthetic_used and allow_synthetic else "runtime-artifact-qa",
        "checks": checks,
        "summary": {
            "total": len(checks),
            "passed": sum(1 for check in checks if check["ok"]),
            "failed": sum(1 for check in checks if not check["ok"]),
            "figures": len(mapping.get("figures", [])),
        },
        "warnings": warnings,
        "style_bind": {
            "blockers": sum(1 for check in checks
                            if check["id"].startswith("style_bind:") and not check["ok"]),
            "targets": sum(1 for check in checks if check["id"].startswith("style_bind:")),
            "advisories": style_notes["advisories"],
            "exemptions": style_notes["exemptions"],
        },
    }


def main(argv=None):
    skill_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--style", required=True)
    parser.add_argument("--runs", required=True)
    parser.add_argument("--result", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--report", required=True)
    parser.add_argument("--schema-dir", default=str(skill_root / "schemas"))
    parser.add_argument("--allow-synthetic", action="store_true", help="Local fixtures only; never use for a real Harness result")
    args = parser.parse_args(argv)
    try:
        report = run_qa(load_json(args.case), load_json(args.mapping), load_json(args.style),
                        load_json(args.runs), load_json(args.result), args.output, args.report,
                        Path(args.schema_dir), args.allow_synthetic)
    except Exception as exc:
        report = {"ok": False, "checks": [], "summary": {"total": 0, "passed": 0, "failed": 1},
                  "error": str(exc)}
    write_json(args.report, report)
    print(json.dumps({"ok": report["ok"], "summary": report["summary"], "report": args.report,
                      "failed_checks": [check for check in report.get("checks", []) if not check["ok"]],
                      "warnings": report.get("warnings", [])}, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Graph-first relationship-diagram preparation, mock rendering, and validation."""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from collections import deque
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
from graph_geometry import build_layout as build_spatial_layout, review_layout as review_spatial_layout
from contract import (ContractError, field_value, get_case_id, get_output_contract,
                      load_json, output_path, required_artifacts,
                      required_result_fields, write_json)

NODE_KEYS = ("nodes", "entities", "node_list")
EDGE_KEYS = ("edges", "relations", "links", "connections")
ORIENTATION_ALIASES = {
    "lr": "LR", "left-to-right": "LR", "left_to_right": "LR", "horizontal": "LR", "landscape": "LR",
    "tb": "TB", "td": "TB", "top-to-bottom": "TB", "top_to_bottom": "TB", "vertical": "TB", "portrait": "TB",
    "bt": "BT", "bottom-to-top": "BT", "bottom_to_top": "BT",
    "rl": "RL", "right-to-left": "RL", "right_to_left": "RL",
}


class GraphError(ValueError):
    pass


def _listify(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return [value]
    raise GraphError("expected a list or object, got " + type(value).__name__)


def _find_graph_container(case):
    if isinstance(case, dict) and any(k in case for k in NODE_KEYS) and any(k in case for k in EDGE_KEYS):
        return case
    if isinstance(case, dict):
        for key in ("graph", "relationship_graph", "relation_graph", "correct_graph", "input", "data"):
            value = case.get(key)
            if isinstance(value, dict) and any(k in value for k in NODE_KEYS) and any(k in value for k in EDGE_KEYS):
                return value
    if isinstance(case, dict):
        for value in case.values():
            try:
                return _find_graph_container(value)
            except GraphError:
                pass
    raise GraphError("could not locate a graph object containing nodes and edges")


def _first(mapping, keys, default=None):
    for key in keys:
        if key in mapping and mapping[key] not in (None, ""):
            return mapping[key]
    return default


def _resolve_source_image(value, input_dir):
    if value in (None, ""):
        return None
    root = Path(input_dir).resolve()
    path = Path(str(value))
    if not path.is_absolute():
        path = root / path
    path = path.resolve()
    if path != root and root not in path.parents:
        raise GraphError("explicit source image escapes input directory: " + str(value))
    if not path.is_file():
        raise GraphError("explicit source image is missing: " + str(value))
    return str(path)


def normalize_graph(case):
    container = _find_graph_container(case)
    raw_nodes = _first(container, NODE_KEYS)
    raw_edges = _first(container, EDGE_KEYS)
    if raw_nodes is None or raw_edges is None:
        raise GraphError("graph must contain nodes and edges")

    nodes = []
    if isinstance(raw_nodes, dict):
        iterable = []
        for key, value in raw_nodes.items():
            item = dict(value) if isinstance(value, dict) else {"label": value}
            item.setdefault("id", key)
            iterable.append(item)
    else:
        iterable = _listify(raw_nodes)

    for index, item in enumerate(iterable, 1):
        if not isinstance(item, dict):
            raise GraphError(f"node {index} must be an object")
        node_id = _first(item, ("id", "node_id", "key"))
        label = _first(item, ("label", "text", "name"))
        if node_id in (None, "") or label in (None, ""):
            raise GraphError(f"node {index} requires id and label")
        nodes.append({"id": str(node_id), "label": str(label)})

    if isinstance(raw_edges, dict):
        iterable = []
        for key, value in raw_edges.items():
            item = dict(value) if isinstance(value, dict) else {"relation": value}
            item.setdefault("id", key)
            iterable.append(item)
    else:
        iterable = _listify(raw_edges)

    edges = []
    for index, item in enumerate(iterable, 1):
        if not isinstance(item, dict):
            raise GraphError(f"edge {index} must be an object")
        edge_id = _first(item, ("id", "edge_id", "key"), f"edge-{index}")
        source = _first(item, ("source", "from", "tail", "source_id"))
        target = _first(item, ("target", "to", "head", "target_id"))
        relation = _first(item, ("relation", "edge", "connection"))
        if source in (None, "") or target in (None, ""):
            if isinstance(relation, str) and "->" in relation:
                left, right = relation.split("->", 1)
                source, target = left.strip(), right.strip()
            else:
                raise GraphError(f"edge {edge_id} requires source and target")
        arrow_type = _first(item, ("arrow_type", "direction", "type", "kind", "style"))
        if arrow_type in (None, ""):
            directed = item.get("directed")
            if directed is True:
                arrow_type = "arrow"
            elif directed is False:
                arrow_type = "association"
            else:
                raise GraphError(f"edge {edge_id} requires arrow_type or direction")
        label = _first(item, ("label", "text", "meaning", "description"), "")
        edges.append({
            "id": str(edge_id), "source": str(source), "target": str(target),
            "arrow_type": str(arrow_type), "label": str(label),
        })

    manifest = {"case_id": get_case_id(case), "nodes": nodes, "edges": edges}
    errors, warnings = validate_manifest(manifest)
    if errors:
        raise GraphError("; ".join(errors))
    return manifest, warnings


def validate_manifest(manifest):
    errors, warnings = [], []
    if not isinstance(manifest, dict):
        return ["manifest must be an object"], []
    nodes, edges = manifest.get("nodes"), manifest.get("edges")
    if not isinstance(nodes, list) or not nodes:
        errors.append("nodes must be a non-empty list")
        nodes = []
    if not isinstance(edges, list):
        errors.append("edges must be a list")
        edges = []
    node_ids = [str(node.get("id", "")) for node in nodes if isinstance(node, dict)]
    if len(node_ids) != len(set(node_ids)):
        errors.append("node ids must be unique")
    for node in nodes:
        if not isinstance(node, dict) or not str(node.get("id", "")) or not str(node.get("label", "")):
            errors.append("every node requires non-empty id and label")
    known = set(node_ids)
    edge_ids = [str(edge.get("id", "")) for edge in edges if isinstance(edge, dict)]
    if len(edge_ids) != len(set(edge_ids)):
        errors.append("edge ids must be unique")
    for edge in edges:
        if not isinstance(edge, dict):
            errors.append("every edge must be an object")
            continue
        if str(edge.get("source", "")) not in known:
            errors.append(f"edge {edge.get('id')} has unknown source {edge.get('source')}")
        if str(edge.get("target", "")) not in known:
            errors.append(f"edge {edge.get('id')} has unknown target {edge.get('target')}")
        if not str(edge.get("arrow_type", "")):
            errors.append(f"edge {edge.get('id')} requires arrow_type")
    if len(nodes) > 40:
        warnings.append("more than 40 nodes may exceed one-slide readability; preserve all content and record layout risk")
    return errors, warnings


def compare_manifests(expected, actual):
    errors = []
    if not isinstance(actual, dict):
        return ["output manifest must be an object"]
    if str(expected.get("case_id")) != str(actual.get("case_id")):
        errors.append("manifest case_id differs from case")
    expected_nodes = {str(node.get("id")): node for node in expected.get("nodes", []) if isinstance(node, dict)}
    actual_nodes = {str(node.get("id")): node for node in actual.get("nodes", []) if isinstance(node, dict)}
    for node_id in sorted(set(expected_nodes) - set(actual_nodes)):
        errors.append("output manifest missing node " + node_id)
    for node_id in sorted(set(actual_nodes) - set(expected_nodes)):
        errors.append("output manifest has unexpected node " + node_id)
    for node_id in sorted(set(expected_nodes) & set(actual_nodes)):
        if str(expected_nodes[node_id].get("label", "")) != str(actual_nodes[node_id].get("label", "")):
            errors.append("output manifest label mismatch for node " + node_id)
    expected_edges = {str(edge.get("id")): edge for edge in expected.get("edges", []) if isinstance(edge, dict)}
    actual_edges = {str(edge.get("id")): edge for edge in actual.get("edges", []) if isinstance(edge, dict)}
    for edge_id in sorted(set(expected_edges) - set(actual_edges)):
        errors.append("output manifest missing edge " + edge_id)
    for edge_id in sorted(set(actual_edges) - set(expected_edges)):
        errors.append("output manifest has unexpected edge " + edge_id)
    for edge_id in sorted(set(expected_edges) & set(actual_edges)):
        for field in ("source", "target", "arrow_type", "label"):
            if str(expected_edges[edge_id].get(field, "")) != str(actual_edges[edge_id].get(field, "")):
                errors.append(f"output manifest {field} mismatch for edge {edge_id}")
    return errors


def compare_layout_topology(manifest, layout):
    """The movable layout is a view of the manifest, never a new graph."""
    actual = {
        "case_id": layout.get("case_id"),
        "nodes": [{"id": node.get("id"), "label": node.get("label")}
                  for node in layout.get("nodes", []) if isinstance(node, dict)],
        "edges": [{key: edge.get(key, "") for key in ("id", "source", "target", "arrow_type", "label")}
                  for edge in layout.get("edges", []) if isinstance(edge, dict)],
    }
    return [message.replace("output manifest", "layout") for message in compare_manifests(manifest, actual)]


def compare_layout(case, layout, input_dir):
    errors, warnings = [], []
    try:
        expected = extract_layout(case, input_dir)
    except Exception as exc:
        return [str(exc)], warnings
    if expected.get("source_image_error"):
        warnings.append(expected["source_image_error"])
    if expected["orientation"] != layout.get("orientation"):
        errors.append(f"layout orientation {layout.get('orientation')} does not match case {expected['orientation']}")
    if expected["output_file"] != layout.get("output_file"):
        errors.append(f"layout output_file {layout.get('output_file')} does not match case {expected['output_file']}")
    canvas = expected.get("canvas", {})
    actual_canvas = layout.get("canvas", {})
    for key in ("width", "height"):
        if key in canvas and str(canvas[key]) != str(actual_canvas.get(key)):
            errors.append(f"layout canvas {key} {actual_canvas.get(key)} does not match case {canvas[key]}")
    if expected.get("source_image"):
        actual_source = layout.get("source_image")
        try:
            same_source = actual_source is not None and Path(actual_source).resolve() == Path(expected["source_image"]).resolve()
        except Exception:
            same_source = False
        if not same_source:
            errors.append("layout source_image does not match the resolved case source image")
    return errors, warnings


def extract_layout(case, input_dir):
    layout_value = None
    for key in ("target_layout", "layout", "target_orientation", "orientation", "slide_orientation"):
        if isinstance(case, dict) and case.get(key) not in (None, ""):
            layout_value = case[key]
            break
    orientation = None
    canvas = {}
    if isinstance(layout_value, dict):
        orientation = _first(layout_value, ("orientation", "direction", "flow"), None)
        canvas = _first(layout_value, ("canvas", "size", "dimensions"), {}) or {}
    elif isinstance(layout_value, str):
        orientation = layout_value
    if orientation is None:
        orientation = _first(case, ("flow_direction", "direction"), "LR") if isinstance(case, dict) else "LR"
    orientation_key = str(orientation).strip().lower()
    if orientation_key not in ORIENTATION_ALIASES:
        raise GraphError("unsupported target orientation: " + str(orientation))
    orientation = ORIENTATION_ALIASES[orientation_key]

    source_image = None
    source_image_error = None
    explicit_source = False
    if isinstance(case, dict):
        source_image = _first(case, ("source_image", "input_image", "image_path", "image", "original_image"))
        explicit_source = source_image not in (None, "")
    if explicit_source:
        try:
            source_image = _resolve_source_image(source_image, input_dir)
        except GraphError as exc:
            if "escapes input directory" in str(exc):
                raise
            source_image_error = str(exc)
            source_image = None
    elif input_dir:
        candidates = sorted(p for p in Path(input_dir).rglob("*") if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".svg"})
        if candidates:
            source_image = _resolve_source_image(str(candidates[0]), input_dir)
    output_file = _first(case, ("file_name", "output_file", "output_image"), "relationship.png") if isinstance(case, dict) else "relationship.png"
    contract = get_output_contract(case)
    if output_file == "relationship.png":
        for artifact in required_artifacts(contract):
            if Path(artifact).suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".svg"}:
                output_file = artifact
                break
    allowed = _first(case, ("allowed_changes", "modification_scope", "allowed_modifications"), []) if isinstance(case, dict) else []
    return {
        "orientation": orientation,
        "canvas": canvas if isinstance(canvas, dict) else {},
        "source_image": str(source_image) if source_image else None,
        "source_image_error": source_image_error,
        "output_file": str(output_file),
        "allowed_changes": allowed,
    }


def _ranks(nodes, edges):
    ids = [node["id"] for node in nodes]
    indegree = {node_id: 0 for node_id in ids}
    outgoing = {node_id: [] for node_id in ids}
    for edge in edges:
        if edge["source"] in indegree and edge["target"] in indegree:
            indegree[edge["target"]] += 1
            outgoing[edge["source"]].append(edge["target"])
    queue = deque(node_id for node_id in ids if indegree[node_id] == 0)
    rank = {}
    while queue:
        node_id = queue.popleft()
        rank.setdefault(node_id, 0)
        for target in outgoing[node_id]:
            rank[target] = max(rank.get(target, 0), rank[node_id] + 1)
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    remaining = [node_id for node_id in ids if node_id not in rank]
    if remaining:
        start = max(rank.values(), default=-1) + 1
        for offset, node_id in enumerate(remaining):
            rank[node_id] = start + offset
    return rank


def build_layout(manifest, layout_input):
    return build_spatial_layout(manifest, layout_input, _ranks(manifest["nodes"], manifest["edges"]), GraphError)


def generation_prompt(manifest, layout):
    payload = json.dumps({"graph": manifest, "layout": layout}, ensure_ascii=False, indent=2)
    return f"""Edit the supplied relationship diagram according to the authoritative graph and layout contract below.\n\n{payload}\n\nRules:\n- Preserve every node id, exact label, edge id, source, target, arrow_type, and edge label.\n- Correct wrong endpoints and reversed arrows to match graph.edges exactly.\n- Use the target orientation and node positions as the layout plan; do not delete content to make it fit.\n- Bind every route start to its source_port on the original source node and every route end to its target_port on the original target node. Resolve port side/offset against current node geometry after any move or resize; never leave detached or stale endpoints. Moving a label must not change either port.\n- For self-loops, draw the complete visible route between two distinct ports with distinct start/end tangents. For multihop, feedback, same-level, and parallel edges, follow the assigned channel and lane; do not shortcut through an intermediate node.\n- A bidirectional edge needs arrowheads pointing outward toward both endpoint nodes; use a reversed start marker, not two same-facing markers.\n- Place each edge label at its explicit label_position and keep it inside label_bbox, clear of nodes, connectors, and other labels. Warnings require visual review, not deletion.\n- Keep every connector, arrowhead/T-bar, and label inside the canvas. Do not invent scientific relationships.\n- Return one complete modified image, not advice or a crop.\n"""


def prepare(args):
    case = load_json(args.case)
    input_dir = Path(args.input_dir)
    manifest, warnings = normalize_graph(case)
    layout_input = extract_layout(case, input_dir)
    if not layout_input.get("source_image"):
        warnings.append(layout_input.get("source_image_error") or "No source image found in the input directory; generation cannot be verified against an original.")
    layout = build_layout(manifest, layout_input)
    warnings.extend(layout.get("warnings", []))
    work = Path(args.work_dir)
    work.mkdir(parents=True, exist_ok=True)
    write_json(work / "case_profile.json", {
        "case_id": get_case_id(case), "input_files": [str(p.relative_to(input_dir)) for p in sorted(input_dir.rglob("*")) if p.is_file()],
        "output_contract": get_output_contract(case), "warnings": warnings,
    })
    write_json(work / "graph_manifest.json", manifest)
    write_json(work / "layout_plan.json", layout)
    (work / "generation_prompt.md").write_text(generation_prompt(manifest, layout), encoding="utf-8")
    write_json(work / "generation_request.json", {
        "case_id": manifest["case_id"], "source_image": layout.get("source_image"),
        "output_file": layout["output_file"], "graph_manifest": "graph_manifest.json",
        "layout_plan": "layout_plan.json", "prompt_file": "generation_prompt.md",
        "tool_contract": "Discover and call the actual Harness image-generation/edit tool. Do not assume a tool name or schema. Record the real tool/model/request id. Never use mock-render in an official run.",
        "budget": {"max_model_requests": 64, "max_seconds": 900, "max_tokens_per_response": 16384},
    })
    print(json.dumps({"ok": True, "case_id": manifest["case_id"], "nodes": len(manifest["nodes"]),
                      "edges": len(manifest["edges"]), "orientation": layout["orientation"],
                      "output_file": layout["output_file"], "warnings": warnings}, ensure_ascii=False, indent=2))
    return 0


def _png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)


def write_png(path, width, height, pixels):
    raw = b"".join(b"\x00" + pixels[y * width * 3:(y + 1) * width * 3] for y in range(height))
    data = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += _png_chunk(b"IDAT", zlib.compress(raw, 9)) + _png_chunk(b"IEND", b"")
    Path(path).write_bytes(data)


FONT = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01111","10000","10000","10000","10000","10000","01111"],
    "D": ["11110","10001","10001","10001","10001","10001","11110"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "G": ["01111","10000","10000","10111","10001","10001","01111"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["11111","00100","00100","00100","00100","00100","11111"],
    "J": ["00111","00010","00010","00010","10010","10010","01100"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
    "Q": ["01110","10001","10001","10001","10101","10010","01101"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","10101","01010"],
    "X": ["10001","10001","01010","00100","01010","10001","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    "Z": ["11111","00001","00010","00100","01000","10000","11111"],
    "0": ["01110","10001","10011","10101","11001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00010","00100","01000","11111"],
    "3": ["11110","00001","00001","01110","00001","00001","11110"],
    "4": ["00010","00110","01010","10010","11111","00010","00010"],
    "5": ["11111","10000","10000","11110","00001","00001","11110"],
    "6": ["01110","10000","10000","11110","10001","10001","01110"],
    "7": ["11111","00001","00010","00100","01000","01000","01000"],
    "8": ["01110","10001","10001","01110","10001","10001","01110"],
    "9": ["01110","10001","10001","01111","00001","00001","01110"],
    "-": ["00000","00000","00000","11111","00000","00000","00000"],
    "_": ["00000","00000","00000","00000","00000","00000","11111"],
    ".": ["00000","00000","00000","00000","00000","00110","00110"],
    ":": ["00000","00110","00110","00000","00110","00110","00000"],
    "/": ["00001","00010","00010","00100","01000","01000","10000"],
    "(": ["00010","00100","01000","01000","01000","00100","00010"],
    ")": ["01000","00100","00010","00010","00010","00100","01000"],
    ">": ["10000","01000","00100","00010","00100","01000","10000"],
    "<": ["00001","00010","00100","01000","00100","00010","00001"],
    "?": ["01110","10001","00001","00010","00100","00000","00100"],
    " ": ["00000","00000","00000","00000","00000","00000","00000"],
}


def _set_pixel(pixels, width, height, x, y, color):
    if 0 <= x < width and 0 <= y < height:
        offset = (y * width + x) * 3
        pixels[offset:offset + 3] = bytes(color)


def _rect(pixels, width, height, x0, y0, x1, y1, color):
    for y in range(max(0, int(y0)), min(height, int(y1) + 1)):
        for x in range(max(0, int(x0)), min(width, int(x1) + 1)):
            _set_pixel(pixels, width, height, x, y, color)


def _line(pixels, width, height, x0, y0, x1, y1, color, thickness=2):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        _rect(pixels, width, height, x0 - thickness // 2, y0 - thickness // 2,
              x0 + thickness // 2, y0 + thickness // 2, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def _arrowhead(pixels, width, height, tip, previous, color, size=12):
    angle = math.atan2(tip[1] - previous[1], tip[0] - previous[0])
    left = [tip[0] - size * math.cos(angle - math.pi / 6), tip[1] - size * math.sin(angle - math.pi / 6)]
    right = [tip[0] - size * math.cos(angle + math.pi / 6), tip[1] - size * math.sin(angle + math.pi / 6)]
    _line(pixels, width, height, tip[0], tip[1], left[0], left[1], color, 3)
    _line(pixels, width, height, tip[0], tip[1], right[0], right[1], color, 3)


def _text(pixels, width, height, text, center_x, center_y, scale, color):
    text = str(text).upper()
    total = len(text) * 6 * scale - scale
    x = int(center_x - total / 2)
    y = int(center_y - 7 * scale / 2)
    for char in text:
        glyph = FONT.get(char, FONT["?"])
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    _rect(pixels, width, height, x + col * scale, y + row * scale,
                          x + (col + 1) * scale - 1, y + (row + 1) * scale - 1, color)
        x += 6 * scale


def _arrow_kind(value):
    lowered = str(value).lower()
    if "bidirectional" in lowered or "double" in lowered or "both" in lowered:
        return "bidirectional"
    if "inhibition" in lowered or "inhibitory" in lowered or "t-bar" in lowered:
        return "inhibition"
    if "association" in lowered or lowered in {"none", "line", "plain"}:
        return "none"
    return "arrow"


def mock_render(args):
    manifest = load_json(args.manifest)
    layout = load_json(args.layout)
    errors, _ = validate_manifest(manifest)
    if errors:
        raise GraphError("; ".join(errors))
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "graph_manifest.json", manifest)
    write_json(out / "layout_plan.json", layout)
    width, height = int(layout["canvas"]["width"]), int(layout["canvas"]["height"])

    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto-start-reverse" markerUnits="strokeWidth"><path d="M0,0 L0,6 L9,3 z" fill="#222"/></marker></defs>',
           '<rect width="100%" height="100%" fill="white"/>']
    for edge in layout["edges"]:
        points = " ".join(f"{p[0]},{p[1]}" for p in edge["points"])
        kind = _arrow_kind(edge["arrow_type"])
        attrs = f'data-edge-id="{escape(edge["id"])}" data-source="{escape(edge["source"])}" data-target="{escape(edge["target"])}" data-arrow-type="{escape(edge["arrow_type"])}"'
        if kind == "inhibition":
            tip = edge["points"][-1]
            prev = edge["points"][-2]
            svg.append(f'<g {attrs}><polyline points="{points}" fill="none" stroke="#222" stroke-width="2"/>')
            if abs(tip[0] - prev[0]) >= abs(tip[1] - prev[1]):
                svg.append(f'<line data-role="inhibition-bar" x1="{tip[0]}" y1="{tip[1]-10}" x2="{tip[0]}" y2="{tip[1]+10}" stroke="#222" stroke-width="3"/>')
            else:
                svg.append(f'<line data-role="inhibition-bar" x1="{tip[0]-10}" y1="{tip[1]}" x2="{tip[0]+10}" y2="{tip[1]}" stroke="#222" stroke-width="3"/>')
            if edge.get("label"):
                position = edge.get("label_position") or {"x": edge["points"][1][0], "y": edge["points"][1][1] - 14}
                svg.append(f'<text data-role="edge-label" x="{position["x"]}" y="{position["y"]}" text-anchor="middle" font-family="sans-serif" font-size="14">{escape(edge["label"])}</text>')
            svg.append('</g>')
        else:
            marker = ' marker-start="url(#arrow)" marker-end="url(#arrow)"' if kind == "bidirectional" else (' marker-end="url(#arrow)"' if kind == "arrow" else '')
            svg.append(f'<g {attrs}><polyline points="{points}" fill="none" stroke="#222" stroke-width="2"{marker}/>')
            if edge.get("label"):
                position = edge.get("label_position") or {"x": edge["points"][1][0], "y": edge["points"][1][1] - 14}
                svg.append(f'<text data-role="edge-label" x="{position["x"]}" y="{position["y"]}" text-anchor="middle" font-family="sans-serif" font-size="14">{escape(edge["label"])}</text>')
            svg.append('</g>')
    fills = ["#e8f1fb", "#fdecea", "#eaf6ec", "#fff4d6", "#f3e8ff"]
    for index, node in enumerate(layout["nodes"]):
        svg.append(f'<g data-node-id="{escape(node["id"])}"><rect x="{node["x"]}" y="{node["y"]}" width="{node["width"]}" height="{node["height"]}" rx="10" fill="{fills[index % len(fills)]}" stroke="#222" stroke-width="2"/><text x="{node["x"] + node["width"]/2}" y="{node["y"] + node["height"]/2 + 5}" text-anchor="middle" font-family="sans-serif" font-size="16">{escape(node["label"])}</text></g>')
    svg.append('</svg>')
    (out / "relationship.svg").write_text("\n".join(svg) + "\n", encoding="utf-8")

    pixels = bytearray(b"\xff" * width * height * 3)
    for edge in layout["edges"]:
        points = [(int(p[0]), int(p[1])) for p in edge["points"]]
        for start, end in zip(points, points[1:]):
            _line(pixels, width, height, start[0], start[1], end[0], end[1], (34, 34, 34), 2)
        kind = _arrow_kind(edge["arrow_type"])
        if kind in {"arrow", "bidirectional"}:
            _arrowhead(pixels, width, height, points[-1], points[-2], (34, 34, 34))
        if kind == "bidirectional":
            _arrowhead(pixels, width, height, points[0], points[1], (34, 34, 34))
        if kind == "inhibition":
            tip, prev = points[-1], points[-2]
            if abs(tip[0] - prev[0]) >= abs(tip[1] - prev[1]):
                _line(pixels, width, height, tip[0], tip[1] - 10, tip[0], tip[1] + 10, (34, 34, 34), 3)
            else:
                _line(pixels, width, height, tip[0] - 10, tip[1], tip[0] + 10, tip[1], (34, 34, 34), 3)
        if edge.get("label"):
            position = edge.get("label_position") or {"x": points[1][0], "y": points[1][1] - 14}
            _text(pixels, width, height, edge["label"], position["x"], position["y"], 1, (34, 34, 34))
    palette = [(232,241,251),(253,236,234),(234,246,236),(255,244,214),(243,232,255)]
    for index, node in enumerate(layout["nodes"]):
        x, y, w, h = int(node["x"]), int(node["y"]), int(node["width"]), int(node["height"])
        _rect(pixels, width, height, x, y, x + w, y + h, palette[index % len(palette)])
        _rect(pixels, width, height, x, y, x + w, y, (34,34,34))
        _rect(pixels, width, height, x, y + h, x + w, y + h, (34,34,34))
        _rect(pixels, width, height, x, y, x, y + h, (34,34,34))
        _rect(pixels, width, height, x + w, y, x + w, y + h, (34,34,34))
        scale = 2 if 12 * len(node["label"]) + 20 <= w else 1
        _text(pixels, width, height, node["label"], x + w / 2, y + h / 2, scale, (20,20,20))
    image_path = out / layout["output_file"]
    if image_path.suffix.lower() != ".png":
        image_path = out / "relationship.png"
    image_path.parent.mkdir(parents=True, exist_ok=True)
    write_png(image_path, width, height, pixels)
    write_json(out / "visual_review.json", {
        "synthetic": True, "reviewer": "deterministic-local-mock", "status": "passed",
        "node_ids": [node["id"] for node in manifest["nodes"]],
        "edge_ids": [edge["id"] for edge in manifest["edges"]],
        "notes": "Synthetic mock render only; no image-generation model or official visual review was used.",
    })
    (out / "modification_notes.md").write_text(
        "# Synthetic local mock\n\nThis file was produced by the deterministic mock renderer for implementation testing. "
        "It is not an official case result and no image-generation model was called.\n", encoding="utf-8")
    print(json.dumps({"ok": True, "synthetic": True, "image": str(image_path), "svg": str(out / "relationship.svg"),
                      "width": width, "height": height}, ensure_ascii=False, indent=2))
    return 0


def _local_name(tag):
    return tag.rsplit("}", 1)[-1]


def _marker_id(value):
    if not value:
        return None
    match = re.search(r"url\(#([^)]+)\)", str(value))
    return match.group(1) if match else None


def _inspect_svg(path, manifest, layout):
    root = ET.parse(path).getroot()
    markers = {element.attrib.get("id"): element for element in root.iter() if _local_name(element.tag) == "marker"}
    node_elements = {el.attrib.get("data-node-id"): el for el in root.iter() if el.attrib.get("data-node-id")}
    edge_elements = {el.attrib.get("data-edge-id"): el for el in root.iter() if el.attrib.get("data-edge-id")}
    layout_nodes = {node["id"]: node for node in layout.get("nodes", [])}
    layout_edges = {edge["id"]: edge for edge in layout.get("edges", [])}
    errors = []
    for node in manifest["nodes"]:
        element = node_elements.get(node["id"])
        if element is None:
            errors.append("SVG missing node " + node["id"])
            continue
        texts = [child for child in element.iter() if _local_name(child.tag) == "text"]
        if not any(node["label"] in "".join(text.itertext()) for text in texts):
            errors.append("SVG label mismatch for node " + node["id"])
        shapes = [child for child in element.iter() if _local_name(child.tag) in {"rect", "circle", "ellipse", "polygon"}]
        if not shapes:
            errors.append("SVG node has no visible shape " + node["id"])
        elif _local_name(shapes[0].tag) == "rect" and node["id"] in layout_nodes:
            rect, expected = shapes[0], layout_nodes[node["id"]]
            try:
                actual_geometry = [float(rect.attrib[key]) for key in ("x", "y", "width", "height")]
                expected_geometry = [float(expected[key]) for key in ("x", "y", "width", "height")]
                if any(abs(a - b) > 1e-6 for a, b in zip(actual_geometry, expected_geometry)):
                    errors.append("SVG node geometry is stale for " + node["id"])
            except (KeyError, TypeError, ValueError):
                errors.append("SVG node rectangle geometry is invalid for " + node["id"])
    for edge in manifest["edges"]:
        element = edge_elements.get(edge["id"])
        if element is None:
            errors.append("SVG missing edge " + edge["id"])
            continue
        if element.attrib.get("data-source") != edge["source"] or element.attrib.get("data-target") != edge["target"]:
            errors.append("SVG endpoint mismatch for edge " + edge["id"])
        if element.attrib.get("data-arrow-type") != edge["arrow_type"]:
            errors.append("SVG arrow type mismatch for edge " + edge["id"])
        graphics = [child for child in element.iter() if _local_name(child.tag) in {"polyline", "line", "path"}]
        if not graphics:
            errors.append("SVG edge has no visible connector " + edge["id"])
            continue
        connector = graphics[0]
        connector_points = []
        if _local_name(connector.tag) == "polyline":
            try:
                connector_points = [tuple(map(float, item.split(","))) for item in connector.attrib.get("points", "").split()]
            except (TypeError, ValueError):
                errors.append("SVG connector points are invalid for edge " + edge["id"])
            planned = layout_edges.get(edge["id"])
            if planned is not None:
                expected_points = [tuple(map(float, point)) for point in planned.get("points", [])]
                if (len(connector_points) != len(expected_points) or
                        any(math.dist(a, b) > 1e-6 for a, b in zip(connector_points, expected_points))):
                    errors.append("SVG connector route does not match layout for edge " + edge["id"])
                for role, key, index in (("source", "source_port", 0), ("target", "target_port", -1)):
                    port = planned.get(key, {})
                    if len(connector_points) < 2 or not all(isinstance(port.get(axis), (int, float)) for axis in ("x", "y")):
                        errors.append(f"SVG {role} port is missing or detached for edge " + edge["id"])
                    elif math.dist(connector_points[index], (float(port["x"]), float(port["y"]))) > 1e-6:
                        errors.append(f"SVG {role} endpoint does not touch its {role} port for edge " + edge["id"])
        kind = _arrow_kind(edge["arrow_type"])
        start_marker = _marker_id(connector.attrib.get("marker-start"))
        end_marker = _marker_id(connector.attrib.get("marker-end"))
        if kind == "arrow":
            if end_marker is None or end_marker not in markers:
                errors.append("SVG arrow marker missing for edge " + edge["id"])
            if start_marker is not None:
                errors.append("SVG one-way edge has unexpected start marker " + edge["id"])
        elif kind == "bidirectional":
            if start_marker is None or start_marker not in markers or end_marker is None or end_marker not in markers:
                errors.append("SVG bidirectional markers missing for edge " + edge["id"])
            elif any(markers[marker].attrib.get("orient") != "auto-start-reverse" for marker in (start_marker, end_marker)):
                errors.append("SVG bidirectional markers are not correctly oriented for edge " + edge["id"])
        elif kind == "inhibition":
            if end_marker is not None or start_marker is not None:
                errors.append("SVG inhibition edge uses an arrow marker " + edge["id"])
            bars = [child for child in element.iter() if _local_name(child.tag) == "line" and child.attrib.get("data-role") == "inhibition-bar"]
            if not bars:
                errors.append("SVG inhibition bar missing for edge " + edge["id"])
            else:
                bar = bars[0]
                try:
                    bx0, by0 = float(bar.attrib["x1"]), float(bar.attrib["y1"])
                    bx1, by1 = float(bar.attrib["x2"]), float(bar.attrib["y2"])
                    points = [tuple(map(float, item.split(","))) for item in connector.attrib.get("points", "").split()]
                    if len(points) >= 2:
                        dx, dy = points[-1][0] - points[-2][0], points[-1][1] - points[-2][1]
                        dot = dx * (bx1 - bx0) + dy * (by1 - by0)
                        if abs(dot) > 1e-6:
                            errors.append("SVG inhibition bar is not perpendicular for edge " + edge["id"])
                except Exception:
                    errors.append("SVG inhibition bar geometry is invalid for edge " + edge["id"])
        else:
            if start_marker is not None or end_marker is not None:
                errors.append("SVG association edge has unexpected marker " + edge["id"])
        if edge.get("label"):
            labels = [child for child in element.iter() if _local_name(child.tag) == "text" and child.attrib.get("data-role") == "edge-label"]
            if not any(edge["label"] in "".join(label.itertext()) for label in labels):
                errors.append("SVG edge label missing for edge " + edge["id"])
    return errors


def _inspect_png(path, layout):
    data = Path(path).read_bytes()
    errors = []
    signature = b"\x89PNG\r\n\x1a\n"
    if not data.startswith(signature):
        return ["output is not a valid PNG"]
    offset = len(signature)
    chunks = []
    idat = bytearray()
    seen_ihdr = False
    seen_iend = False
    while offset < len(data):
        if offset + 12 > len(data):
            errors.append("PNG chunk header is truncated")
            break
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        kind = data[offset + 4:offset + 8]
        end = offset + 8 + length
        if end + 4 > len(data):
            errors.append("PNG chunk data is truncated")
            break
        payload = data[offset + 8:end]
        stored_crc = struct.unpack(">I", data[end:end + 4])[0]
        actual_crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            errors.append("PNG CRC mismatch in " + kind.decode("latin-1"))
        chunks.append(kind)
        if not seen_ihdr:
            if kind != b"IHDR" or length != 13:
                errors.append("PNG must start with a 13-byte IHDR")
                break
            seen_ihdr = True
        elif kind == b"IHDR":
            errors.append("PNG contains duplicate IHDR")
        if kind == b"IDAT":
            idat.extend(payload)
        if kind == b"IEND":
            if length != 0:
                errors.append("PNG IEND must be empty")
            seen_iend = True
            if end + 4 != len(data):
                errors.append("PNG has trailing data after IEND")
            break
        offset = end + 4
    if not seen_ihdr:
        errors.append("PNG IHDR missing")
    if not idat:
        errors.append("PNG IDAT missing")
    if not seen_iend:
        errors.append("PNG IEND missing")
    if errors:
        return errors
    width, height, bit_depth, color_type, compression, filtering, interlace = struct.unpack(">IIBBBBB", data[16:29])
    if width <= 0 or height <= 0:
        errors.append("PNG dimensions must be positive")
    expected = layout["canvas"]
    if width != int(expected["width"]) or height != int(expected["height"]):
        errors.append(f"PNG dimensions {width}x{height} do not match layout {expected['width']}x{expected['height']}")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color_type)
    if channels is None:
        errors.append("unsupported PNG color type " + str(color_type))
        return errors
    if interlace != 0:
        errors.append("interlaced PNG is not supported by the stdlib decoder")
        return errors
    try:
        raw = zlib.decompress(bytes(idat))
    except Exception as exc:
        errors.append("PNG IDAT cannot be decoded: " + str(exc))
        return errors
    bits_per_pixel = channels * bit_depth
    row_bytes = (width * bits_per_pixel + 7) // 8
    expected_raw = height * (row_bytes + 1)
    if len(raw) != expected_raw:
        errors.append(f"PNG decoded scanline length {len(raw)} does not match expected {expected_raw}")
    return errors


def _parse_overrides(items):
    out = {}
    for item in items:
        key, separator, raw = item.partition("=")
        if not separator or not key:
            raise ContractError("--field must be KEY=JSON_VALUE")
        try:
            out[key] = json.loads(raw)
        except json.JSONDecodeError:
            out[key] = raw
    return out


def _actual_outputs(out, image, contract):
    out = Path(out).resolve()
    required = set(required_artifacts(contract))
    candidates = []
    try:
        if image.is_file() and (out == image.resolve() or out in image.resolve().parents):
            candidates.append(str(image.resolve().relative_to(out)))
    except Exception:
        pass
    candidates.extend(["modification_notes.md", "graph_manifest.json", "layout_plan.json",
                       "visual_review.json", "qa.json", "result.json"])
    candidates.extend(sorted(required))
    outputs = []
    for name in candidates:
        if name == "relationship.svg" and name not in required and image.suffix.lower() != ".svg":
            continue
        try:
            path = output_path(out, name)
        except ContractError:
            continue
        if path.is_file() and path.stat().st_size > 0 and name not in outputs:
            outputs.append(name)
    return outputs


AUTHORITATIVE_RESULT_FIELDS = {
    "case_id", "status", "image_file", "outputs", "graph_manifest", "layout_plan",
    "modification_notes", "qa_report", "visual_review", "synthetic", "limitations",
    "uncertainties", "errors", "output_contract",
}


def _set_field_path(data, field, value):
    parts = field.split(".")
    if not field or any(not part for part in parts):
        raise ContractError("invalid dotted result field: " + field)
    current = data
    for part in parts[:-1]:
        if part not in current:
            current[part] = {}
        if not isinstance(current[part], dict):
            raise ContractError(f"result field {field} conflicts with scalar intermediate node {part}")
        current = current[part]
    leaf = parts[-1]
    if leaf in current and current[leaf] != value:
        raise ContractError(f"result field {field} conflicts with an existing value")
    current[leaf] = value


def validate(args):
    case = load_json(args.case)
    manifest = load_json(args.manifest)
    layout = load_json(args.layout)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    input_dir = Path(args.input_dir) if getattr(args, "input_dir", None) else Path(args.case).parent
    errors, warnings = validate_manifest(manifest)
    authoritative = None
    try:
        authoritative, _ = normalize_graph(case)
        errors.extend(compare_manifests(authoritative, manifest))
    except Exception as exc:
        errors.append("authoritative case manifest could not be normalized: " + str(exc))
    layout_errors, layout_warnings = compare_layout(case, layout, input_dir)
    if authoritative is not None:
        layout_errors.extend(compare_layout_topology(authoritative, layout))
    errors.extend(layout_errors)
    warnings.extend(layout_warnings)
    geometry_errors, geometry_warnings = review_spatial_layout(layout)
    errors.extend(geometry_errors)
    warnings.extend(geometry_warnings)
    review_manifest = authoritative or manifest

    image = Path(args.image) if args.image else output_path(out, layout["output_file"])
    image_errors = []
    if not image.is_file() or image.stat().st_size == 0:
        image_errors.append("modified image is missing or empty")
    else:
        try:
            if out.resolve() not in image.resolve().parents and image.resolve() != out.resolve():
                image_errors.append("modified image is outside the output directory")
        except Exception:
            image_errors.append("modified image path cannot be resolved")
        if image.suffix.lower() == ".svg":
            image_errors.extend(_inspect_svg(image, review_manifest, layout))
        elif image.suffix.lower() == ".png":
            image_errors.extend(_inspect_png(image, layout))
        else:
            image_errors.append("local validator supports PNG/SVG inspection; record another format as unverified")
    errors.extend(image_errors)

    review_path = Path(args.visual_review) if args.visual_review else out / "visual_review.json"
    review = {}
    if not review_path.is_file():
        errors.append("visual_review.json is missing")
    else:
        review = load_json(review_path)
        if set(review.get("node_ids", [])) != {node["id"] for node in review_manifest["nodes"]}:
            errors.append("visual review node set does not match authoritative manifest")
        if set(review.get("edge_ids", [])) != {edge["id"] for edge in review_manifest["edges"]}:
            errors.append("visual review edge set does not match authoritative manifest")
        if review.get("status") != "passed":
            errors.append("visual review did not pass")

    if not (out / "modification_notes.md").is_file() or (out / "modification_notes.md").stat().st_size == 0:
        errors.append("modification_notes.md is missing or empty")
    for name in ("graph_manifest.json", "layout_plan.json"):
        if not (out / name).is_file() or (out / name).stat().st_size == 0:
            errors.append(name + " is missing or empty in output")

    contract = get_output_contract(case)
    for artifact in required_artifacts(contract):
        if artifact in {"result.json", "qa.json"}:
            continue
        path = output_path(out, artifact)
        if not path.is_file():
            errors.append("required artifact missing: " + artifact)
        elif path.stat().st_size == 0:
            errors.append("required artifact missing or empty: " + artifact)

    overrides = _parse_overrides(args.field)
    limitations = list(args.limitation)
    synthetic = bool(review.get("synthetic"))
    if synthetic:
        limitations.append("Synthetic local mock: no image-generation model or official visual review was used.")
    if warnings:
        limitations.extend(warnings)
    status = "failed" if errors else ("partial" if synthetic or limitations else "success")
    result = {
        "case_id": get_case_id(case), "status": status,
        "image_file": str(image.relative_to(out)) if image.is_absolute() and out.resolve() in image.parents else layout["output_file"],
        "outputs": [],
        "graph_manifest": "graph_manifest.json", "layout_plan": "layout_plan.json",
        "modification_notes": "modification_notes.md", "qa_report": "qa.json",
        "visual_review": "visual_review.json", "synthetic": synthetic,
        "limitations": limitations, "uncertainties": limitations, "errors": errors,
        "output_contract": contract,
    }
    missing_fields, contract_conflicts = [], []
    for field in required_result_fields(contract):
        _, present = field_value(result, field)
        if present:
            continue
        root = field.split(".")[0]
        if root in AUTHORITATIVE_RESULT_FIELDS:
            message = "Mandatory result field conflicts with an authoritative generated value: " + field
            errors.append(message)
            limitations.append(message)
            missing_fields.append(field)
            contract_conflicts.append(field)
            continue
        if field in overrides:
            _set_field_path(result, field, overrides[field])
        else:
            _set_field_path(result, field, None)
            missing_fields.append(field)
    if missing_fields:
        if contract_conflicts:
            limitations.append("Mandatory fields could not be populated: " + ", ".join(missing_fields))
        else:
            limitations.append("Mandatory result fields had no available value and were explicitly set to null: " + ", ".join(missing_fields))
        if status == "success":
            status = "partial"
    for field, value in overrides.items():
        if field.split(".")[0] in AUTHORITATIVE_RESULT_FIELDS:
            message = "Override ignored for authoritative result field: " + field
            if message not in limitations:
                limitations.append(message)
            continue
        if field not in required_result_fields(contract):
            _set_field_path(result, field, value)
    if limitations and status == "success":
        status = "partial"
    if contract_conflicts:
        status = "failed"
    result["status"] = status
    result["limitations"] = limitations
    result["uncertainties"] = limitations
    qa = {"ok": not errors, "synthetic": synthetic, "official_score": False,
          "checks": {"manifest": not any("manifest" in e for e in errors),
                     "authoritative_match": authoritative is not None and not compare_manifests(authoritative, manifest),
                     "layout_match": not layout_errors,
                      "layout_geometry": not geometry_errors,
                     "image": not image_errors,
                     "visual_review": review.get("status") == "passed",
                     "contract_artifacts": not any("required artifact" in e for e in errors),
                     "contract_result_fields": all(field_value(result, field)[1] for field in required_result_fields(contract))},
          "errors": errors, "warnings": warnings}
    write_json(out / "qa.json", qa)
    result["outputs"] = _actual_outputs(out, image, contract)
    write_json(out / "result.json", result)
    result["outputs"] = _actual_outputs(out, image, contract)
    write_json(out / "result.json", result)
    print(json.dumps({"ok": qa["ok"], "status": status, "synthetic": synthetic,
                      "errors": errors, "result": str(out / "result.json")}, ensure_ascii=False, indent=2))
    return 0 if qa["ok"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--case", required=True)
    p.add_argument("--input-dir", required=True)
    p.add_argument("--work-dir", required=True)
    p.set_defaults(func=prepare)
    p = sub.add_parser("mock-render")
    p.add_argument("--manifest", required=True)
    p.add_argument("--layout", required=True)
    p.add_argument("--output-dir", required=True)
    p.set_defaults(func=mock_render)
    p = sub.add_parser("validate")
    p.add_argument("--case", required=True)
    p.add_argument("--manifest", required=True)
    p.add_argument("--layout", required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--input-dir")
    p.add_argument("--image")
    p.add_argument("--visual-review")
    p.add_argument("--field", action="append", default=[])
    p.add_argument("--limitation", action="append", default=[])
    p.set_defaults(func=validate)
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        if args.command == "validate":
            try:
                case_id = get_case_id(load_json(args.case))
            except Exception:
                case_id = "unknown-case"
            try:
                out = Path(args.output_dir)
                out.mkdir(parents=True, exist_ok=True)
                write_json(out / "qa.json", {"ok": False, "official_score": False,
                                              "checks": {"exception": False}, "errors": [error], "warnings": []})
                write_json(out / "result.json", {"case_id": case_id, "status": "failed", "outputs": [],
                                                  "errors": [error], "limitations": [error], "uncertainties": [error]})
            except Exception as write_exc:
                error += f"; failure-state export also failed: {type(write_exc).__name__}: {write_exc}"
        print(json.dumps({"ok": False, "error": error}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())

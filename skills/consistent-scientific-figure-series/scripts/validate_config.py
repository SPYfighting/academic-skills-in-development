#!/usr/bin/env python3
"""Schema and referential validation for reusable asset maps and style tokens."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from contract import load_json, write_json
from schema_check import validate


def _unique_errors(items, label):
    seen = set()
    errors = []
    for item in items:
        identifier = item.get("id")
        if identifier in seen:
            errors.append(f"duplicate {label} id: {identifier}")
        seen.add(identifier)
    return errors


def validate_configs(mapping, style, mapping_schema, style_schema, input_dir=None):
    errors = validate(mapping, mapping_schema)
    errors += validate(style, style_schema)
    if errors:
        return errors
    if mapping["case_id"] != style["case_id"]:
        errors.append("mapping/style case_id mismatch")
    assets = {item["id"]: item for item in mapping["assets"]}
    objects = {item["id"]: item for item in mapping["objects"]}
    figures = {item["id"]: item for item in mapping["figures"]}
    errors += _unique_errors(mapping["assets"], "asset")
    errors += _unique_errors(mapping["objects"], "object")
    errors += _unique_errors(mapping["figures"], "figure")
    for asset in mapping["assets"]:
        if input_dir is not None and not (Path(input_dir) / asset["path"]).is_file():
            errors.append(f"asset {asset['id']}: input file not found: {asset['path']}")
    for obj in mapping["objects"]:
        for asset_id in obj["asset_ids"]:
            if asset_id not in assets:
                errors.append(f"object {obj['id']}: unknown asset_id {asset_id}")
        if obj["style_token"] not in style["object_styles"]:
            errors.append(f"object {obj['id']}: unknown style token {obj['style_token']}")
    for figure in mapping["figures"]:
        if figure["style_version"] != style["version"]:
            errors.append(f"figure {figure['id']}: style_version does not match style.version")
        if figure["operation"] in ("add", "replace"):
            parent = figure.get("inherits_from")
            if not parent or parent not in figures:
                errors.append(f"figure {figure['id']}: add/replace must inherit from an existing figure id")
            elif parent == figure["id"]:
                errors.append(f"figure {figure['id']}: cannot inherit from itself")
        if figure["operation"] == "replace" and not figure.get("source"):
            errors.append(f"figure {figure['id']}: replace requires source")
        if figure["node_count"] != len(figure["nodes"]):
            errors.append(f"figure {figure['id']}: node_count {figure['node_count']} != {len(figure['nodes'])} nodes")
        errors += _unique_errors(figure["nodes"], f"node in {figure['id']}")
        errors += _unique_errors(figure["edges"], f"edge in {figure['id']}")
        node_ids = {node["id"] for node in figure["nodes"]}
        protected = set(figure["protected_text"])
        for node in figure["nodes"]:
            if node["object_id"] not in objects:
                errors.append(f"figure {figure['id']} node {node['id']}: unknown object_id {node['object_id']}")
            if node["label"] not in protected:
                errors.append(f"figure {figure['id']} node {node['id']}: label missing from protected_text")
        for edge in figure["edges"]:
            if edge["source"] not in node_ids or edge["target"] not in node_ids:
                errors.append(f"figure {figure['id']} edge {edge['id']}: unresolved source/target")
    for token, rule in style["object_styles"].items():
        for field in ("fill", "stroke", "text_color"):
            if rule[field] not in style["palette"]:
                errors.append(f"style {token}.{field}: unknown palette token {rule[field]}")
    edge_color = style["strokes"].get("color")
    if edge_color is not None and edge_color not in style["palette"]:
        errors.append(f"style strokes.color: unknown palette token {edge_color}")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mapping", required=True)
    parser.add_argument("--style", required=True)
    parser.add_argument("--input")
    parser.add_argument("--schema-dir", default=str(Path(__file__).resolve().parents[1] / "schemas"))
    parser.add_argument("--report")
    args = parser.parse_args(argv)
    schema_dir = Path(args.schema_dir)
    try:
        mapping = load_json(args.mapping)
        style = load_json(args.style)
        errors = validate_configs(mapping, style, load_json(schema_dir / "asset-map.schema.json"),
                                  load_json(schema_dir / "style.schema.json"), args.input)
    except Exception as exc:
        errors = [f"validation could not run: {exc}"]
        mapping = {}
    report = {"ok": not errors, "case_id": mapping.get("case_id"), "errors": errors,
              "mapping": str(args.mapping), "style": str(args.style)}
    if args.report:
        write_json(args.report, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

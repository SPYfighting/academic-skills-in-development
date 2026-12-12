#!/usr/bin/env python3
"""Discover actual case, source deck, and target template without assuming hidden keys."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from contract import get_case_id, get_output_contract, load_json, sha256, write_json


def path_values(value, prefix=""):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from path_values(item, (prefix + "." + key).strip("."))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from path_values(item, f"{prefix}[{index}]")
    elif isinstance(value, str) and value.lower().endswith(".pptx"):
        yield prefix.lower(), value


def resolve(input_dir, raw):
    path = Path(raw)
    candidates = [path] if path.is_absolute() else [input_dir / path, Path(raw)]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    return None


def choose(explicit, files, kind):
    if explicit:
        return explicit[0][1], None if len(explicit) == 1 else f"multiple explicit {kind} paths; first recorded path used"
    if kind == "template":
        matches = [path for path in files if "template" in path.stem.lower() or "模板" in path.stem]
    else:
        matches = [path for path in files if any(word in path.stem.lower() for word in ("source", "start", "deck")) and "template" not in path.stem.lower()]
    if len(matches) == 1:
        return matches[0], None
    return None, f"could not uniquely resolve {kind} PPTX; declare an explicit case path"


def discover(case_path, input_dir, work_dir):
    case_path, input_dir, work_dir = Path(case_path).resolve(), Path(input_dir).resolve(), Path(work_dir).resolve()
    case = load_json(case_path)
    files = sorted(path.resolve() for path in input_dir.rglob("*.pptx") if path.is_file())
    explicit = {"source": [], "template": []}
    unresolved = []
    for key_path, raw in path_values(case):
        resolved = resolve(input_dir, raw)
        if resolved is None:
            unresolved.append({"key": key_path, "value": raw})
            continue
        kind = "template" if "template" in key_path or "模板" in key_path else "source"
        explicit[kind].append((key_path, resolved))
    source, source_warning = choose(explicit["source"], files, "source")
    template, template_warning = choose(explicit["template"], files, "template")
    limitations = [item for item in (source_warning, template_warning) if item]
    limitations += [f"unresolved case path {item['key']}: {item['value']}" for item in unresolved]
    if source is None or template is None:
        limitations.append("source deck and target template are both required for this adaptation-only Skill")
    if source is not None and template is not None and source == template:
        limitations.append("source deck and target template resolve to the same file; refusing to claim adaptation")
    profile = {
        "schema_version": "slide-template-case/v1", "case_id": get_case_id(case),
        "case_path": str(case_path), "case_sha256": sha256(case_path),
        "output_contract": get_output_contract(case), "source_deck": str(source) if source else None,
        "target_template": str(template) if template else None,
        "pptx_files": [{"path": str(path), "sha256": sha256(path)} for path in files],
        "status": "discovered" if not limitations else "failed", "limitations": limitations,
        "scientific_content": "Read only from source_deck at adaptation time; no prepared answer layer.",
    }
    work_dir.mkdir(parents=True, exist_ok=True)
    write_json(work_dir / "case_profile.json", profile)
    print(json.dumps({"ok": not limitations, "case_id": profile["case_id"], "source_deck": profile["source_deck"],
                      "target_template": profile["target_template"], "limitations": limitations}, ensure_ascii=False, indent=2))
    return 0 if not limitations else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--work-dir", required=True)
    args = parser.parse_args(argv)
    return discover(args.case, args.input_dir, args.work_dir)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Lightweight finalizer for the redundant-defensive-editor Skill."""
import argparse
import hashlib
import json
from pathlib import Path


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def material_inventory(root):
    root = Path(root)
    rows = []
    if root.is_dir():
        for path in sorted(root.rglob("*")):
            if path.is_file() and not path.name.startswith("._") and "__pycache__" not in path.parts:
                rows.append({"path": str(path.relative_to(root)), "bytes": path.stat().st_size, "sha256": sha256(path)})
    return rows


def contract_fields(case):
    contract = case.get("output_contract") or case.get("result_contract") or {}
    if isinstance(contract, list):
        return [str(x) for x in contract]
    if isinstance(contract, dict):
        for key in ("required_result_fields", "result_fields", "fields", "required_fields"):
            value = contract.get(key)
            if isinstance(value, list):
                return [str(x) for x in value]
        return [str(k) for k, v in contract.items() if isinstance(v, dict) and v.get("required", True)]
    return []


def set_dotted(obj, dotted, value):
    parts = dotted.split(".")
    cur = obj
    for part in parts[:-1]:
        if not isinstance(cur.get(part), dict):
            cur[part] = {}
        cur = cur[part]
    cur[parts[-1]] = value


def build(args):
    case_path = Path(args.case)
    case = read_json(case_path)
    revised_path = Path(args.revised)
    changes_path = Path(args.changes)
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)
    revised = revised_path.read_text(encoding="utf-8")
    changes = changes_path.read_text(encoding="utf-8")
    materials = material_inventory(args.materials)
    uncertainties = []
    if not revised.strip():
        uncertainties.append("revised discussion is empty")
    if not changes.strip():
        uncertainties.append("change log is empty")
    required = contract_fields(case)
    result = {
        "case_id": case.get("case_id") or case.get("id"),
        "result": {"text": revised},
        "evidence": materials,
        "status": "partial" if uncertainties else "success",
        "uncertainties": uncertainties,
        "changes": changes,
    }
    missing = []
    for field in required:
        if field in ("case_id", "result", "evidence", "status", "uncertainties"):
            continue
        set_dotted(result, field, None)
        missing.append(field)
    if missing:
        result["status"] = "partial"
        result["uncertainties"].append("required contract fields need caller values: " + ", ".join(missing))
    (out / "revised.md").write_text(revised, encoding="utf-8")
    (out / "changes.md").write_text(changes, encoding="utf-8")
    (out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    qa = {
        "passed": result["status"] == "success",
        "case_sha256": sha256(case_path),
        "revised_sha256": sha256(revised_path),
        "changes_sha256": sha256(changes_path),
        "material_count": len(materials),
        "required_contract_fields": required,
        "missing_contract_fields": missing,
        "uncertainties": result["uncertainties"],
    }
    (out / "qa.json").write_text(json.dumps(qa, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "status": result["status"], "output": str(out), "missing_contract_fields": missing}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect")
    inspect.add_argument("--case", required=True)
    inspect.add_argument("--materials", required=True)
    build_p = sub.add_parser("build")
    build_p.add_argument("--case", required=True)
    build_p.add_argument("--materials", required=True)
    build_p.add_argument("--revised", required=True)
    build_p.add_argument("--changes", required=True)
    build_p.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.command == "inspect":
        case = read_json(args.case)
        print(json.dumps({"case_id": case.get("case_id") or case.get("id"), "materials": material_inventory(args.materials), "required_contract_fields": contract_fields(case)}, ensure_ascii=False, indent=2))
    else:
        build(args)


if __name__ == "__main__":
    main()

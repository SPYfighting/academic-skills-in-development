#!/usr/bin/env python3
"""Read-only discovery of a case, its output contract, and delimited sources."""
import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".tsv"}
CONTRACT_KEYS = ("output_contract", "outputContract", "required_outputs", "deliverables")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def decode(raw):
    """Strict candidates only; never silently replace malformed characters."""
    for encoding in ("utf-8-sig", "utf-16", "gb18030"):
        try:
            return raw.decode(encoding), encoding
        except (UnicodeDecodeError, UnicodeError):
            pass
    raise UnicodeError("no strict supported encoding matched (utf-8-sig, utf-16, gb18030)")


def read_json(path):
    text, _ = decode(path.read_bytes())
    return json.loads(text)


def find_contract(value, path=""):
    if isinstance(value, dict):
        for key, item in value.items():
            here = path + "/" + str(key)
            if key in CONTRACT_KEYS:
                return item, here
        for key, item in value.items():
            found = find_contract(item, path + "/" + str(key))
            if found:
                return found
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found = find_contract(item, path + "/" + str(index))
            if found:
                return found
    return None


def contract_fields(contract):
    if isinstance(contract, dict):
        return [str(key) for key in contract]
    if isinstance(contract, list):
        fields = []
        for item in contract:
            if isinstance(item, str):
                fields.append(item)
            elif isinstance(item, dict):
                name = item.get("name") or item.get("key") or item.get("field")
                if name:
                    fields.append(str(name))
        return fields
    return []


def delimiter_for(path, text):
    if path.suffix.lower() == ".tsv":
        return "\t"
    try:
        return csv.Sniffer().sniff(text[:8192], delimiters=",\t;|").delimiter
    except csv.Error:
        return ","


def profile_delimited(path):
    text, encoding = decode(path.read_bytes())
    delimiter = delimiter_for(path, text)
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    if not rows:
        return {"kind": "delimited", "encoding": encoding, "delimiter": delimiter,
                "headers": [], "row_count": 0, "sample_rows": [], "width_errors": []}
    headers = rows[0]
    data = rows[1:]
    width_errors = [index + 2 for index, row in enumerate(data) if len(row) != len(headers)]
    samples = []
    for row in data[:5]:
        padded = (row + [""] * len(headers))[:len(headers)]
        samples.append(dict(zip(headers, padded)))
    return {
        "kind": "delimited",
        "encoding": encoding,
        "delimiter": delimiter,
        "headers": headers,
        "row_count": len(data),
        "sample_rows": samples,
        "width_errors": width_errors[:50],
        "blank_headers": [index + 1 for index, name in enumerate(headers) if not name.strip()],
        "duplicate_headers": sorted({name for name in headers if headers.count(name) > 1}),
    }


def profile(path, input_root):
    item = {"path": path.relative_to(input_root).as_posix(),
            "bytes": path.stat().st_size, "sha256": sha256(path)}
    try:
        if path.suffix.lower() in {".csv", ".tsv"}:
            item.update(profile_delimited(path))
        elif path.suffix.lower() in TEXT_SUFFIXES:
            text, encoding = decode(path.read_bytes())
            item.update({"kind": "text", "encoding": encoding, "preview": text[:4000]})
        else:
            item["kind"] = "other"
    except Exception as exc:
        item.update({"kind": "error", "error": type(exc).__name__ + ": " + str(exc)[:500]})
    return item


def unique_id(stem, used):
    base = "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in stem) or "table"
    candidate = base
    number = 2
    while candidate in used:
        candidate = base + "_" + str(number)
        number += 1
    used.add(candidate)
    return candidate


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                         encoding="utf-8")
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--work", required=True)
    args = parser.parse_args()
    input_root = Path(args.input).resolve()
    work = Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    errors, warnings = [], []

    case_path = input_root / "case.json"
    if not case_path.is_file():
        candidates = sorted(input_root.rglob("case.json"))
        if candidates:
            case_path = candidates[0]
            warnings.append("case.json discovered below the input root")
        else:
            errors.append("case.json not found")
    case = {}
    if case_path.is_file():
        try:
            case = read_json(case_path)
            if not isinstance(case, dict):
                raise ValueError("case.json root must be an object")
        except Exception as exc:
            errors.append("case.json unreadable: " + type(exc).__name__ + ": " + str(exc)[:300])
            case = {}
    found = find_contract(case)
    contract, contract_path = found if found else (None, None)
    case_id = str(case.get("case_id") or case.get("caseId") or case.get("id") or case_path.parent.name)

    task_path = input_root / "task.md"
    if not task_path.is_file():
        candidates = sorted(input_root.rglob("task.md"))
        task_path = candidates[0] if candidates else task_path
    if not task_path.is_file():
        warnings.append("task.md not found")

    files = []
    for path in sorted(input_root.rglob("*")):
        if path.is_symlink():
            warnings.append("symlink skipped: " + path.relative_to(input_root).as_posix())
            continue
        if not path.is_file():
            continue
        files.append(profile(path, input_root))

    sources, used = [], set()
    for item in files:
        path = Path(item["path"])
        if item.get("kind") != "delimited" or path.name in {"case.json"}:
            continue
        source_id = unique_id(path.stem, used)
        fields = {}
        for header in item.get("headers", []):
            if header and header not in fields:
                fields[header] = {"source_column": header, "type": "string", "semantic": "REVIEW_REQUIRED"}
        sources.append({
            "id": source_id,
            "path": item["path"],
            "format": "tsv" if path.suffix.lower() == ".tsv" else "csv",
            "encoding": item.get("encoding", "utf-8-sig"),
            "delimiter": item.get("delimiter", "\t" if path.suffix.lower() == ".tsv" else ","),
            "role": "REVIEW_REQUIRED_remove_dictionary_or_rule_tables",
            "header_map": {},
            "fields": fields,
            "duplicates": [],
        })
    template = {
        "schema_version": "evidence-preserving-cleaning-plan/v1",
        "case_id": case_id,
        "sources": sources,
        "contract_values": {name: None for name in contract_fields(contract)},
        "artifacts": {},
        "uncertainties": ["Template only: map every field and rule to the actual dictionary and cleaning workorder."],
    }
    case_profile = {
        "schema_version": "evidence-preserving-case-profile/v1",
        "case_id": case_id,
        "case_path": case_path.relative_to(input_root).as_posix() if case_path.is_file() else None,
        "task_path": task_path.relative_to(input_root).as_posix() if task_path.is_file() else None,
        "case": case,
        "output_contract": contract,
        "output_contract_path": contract_path,
        "output_contract_fields": contract_fields(contract),
        "files": files,
        "warnings": warnings,
        "errors": errors,
        "template_warning": "Detected delimited files are candidates, not authoritative roles. Read task, dictionary, and workorder before editing the plan.",
    }
    write_json(work / "case_profile.json", case_profile)
    write_json(work / "cleaning_plan.template.json", template)
    print(json.dumps({"status": "partial" if errors else "ok", "case_id": case_id,
                      "files": len(files), "candidate_tables": len(sources),
                      "output_contract_path": contract_path,
                      "errors": errors, "warnings": warnings}, ensure_ascii=False))
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

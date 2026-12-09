#!/usr/bin/env python3
"""Read-only discovery of the actual case, source schemas, and output contract."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

TEXT_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".tsv"}
DATA_SUFFIXES = {".csv", ".tsv", ".json", ".db", ".sqlite", ".sqlite3"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def decode(raw):
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(encoding), encoding
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "replace"), "utf-8-replace"


def find_contract(value, path=""):
    names = {"output_contract", "outputContract", "required_outputs"}
    if isinstance(value, dict):
        for key, child in value.items():
            here = path + "/" + str(key)
            if key in names:
                return child, here
            found = find_contract(child, here)
            if found:
                return found
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found = find_contract(child, path + "/" + str(index))
            if found:
                return found
    return None


def quote_identifier(name):
    return '"' + str(name).replace('"', '""') + '"'


def sqlite_profile(path):
    result = {"kind": "sqlite", "tables": []}
    uri = "file:" + str(path.resolve()).replace("?", "%3f").replace("#", "%23") + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        names = [row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for name in names:
            schema = list(connection.execute("PRAGMA table_info(" + quote_identifier(name) + ")"))
            count = connection.execute("SELECT COUNT(*) FROM " + quote_identifier(name)).fetchone()[0]
            cursor = connection.execute("SELECT * FROM " + quote_identifier(name) + " LIMIT 5")
            columns = [item[0] for item in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            result["tables"].append({"name": name, "row_count": count, "sample_rows": rows,
                "columns": [{"name": item[1], "declared_type": item[2], "not_null": bool(item[3]),
                             "primary_key": bool(item[5])} for item in schema]})
    finally:
        connection.close()
    return result


def delimited_profile(path):
    text, encoding = decode(path.read_bytes())
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    if path.suffix.lower() == ".csv":
        try:
            delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",\t;|").delimiter
        except csv.Error:
            pass
    reader = csv.reader(text.splitlines(), delimiter=delimiter)
    rows = list(reader)
    if not rows:
        return {"kind": "delimited", "encoding": encoding, "headers": [], "row_count": 0, "columns": []}
    headers = [str(x).strip() for x in rows[0]]
    width = len(headers)
    data = [row[:width] + [""] * max(0, width - len(row)) for row in rows[1:]]
    columns = []
    for index, name in enumerate(headers):
        values = [row[index].strip() for row in data]
        present = [x for x in values if x != ""]
        numeric = 0
        for value in present:
            try:
                float(value)
                numeric += 1
            except ValueError:
                pass
        inferred = "numeric" if present and numeric == len(present) else "text_or_categorical"
        columns.append({"name": name, "inferred_type": inferred,
                        "missing_blank": len(values) - len(present),
                        "unique_nonblank": len(set(present)), "sample_values": present[:5]})
    tuples = [tuple(row) for row in data]
    return {"kind": "delimited", "encoding": encoding, "delimiter": delimiter,
            "headers": headers, "row_count": len(data), "columns": columns,
            "duplicate_full_rows": len(tuples) - len(set(tuples)),
            "sample_rows": [dict(zip(headers, row)) for row in data[:5]]}


def profile_file(path, root):
    result = {"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
              "sha256": sha256(path)}
    suffix = path.suffix.lower()
    if suffix in (".csv", ".tsv"):
        result.update(delimited_profile(path))
    elif suffix in (".db", ".sqlite", ".sqlite3"):
        result.update(sqlite_profile(path))
    elif suffix in TEXT_SUFFIXES:
        text, encoding = decode(path.read_bytes())
        result.update({"kind": "text", "encoding": encoding, "preview": text[:12000]})
    else:
        result["kind"] = "other; inspect with the actual installed reader"
    return result


def source_template(files):
    sources, units = [], {}
    used = set()
    for item in files:
        suffix = Path(item["path"]).suffix.lower()
        candidates = []
        if suffix in (".csv", ".tsv"):
            candidates = [(Path(item["path"]).stem, suffix[1:], None)]
        elif suffix in (".db", ".sqlite", ".sqlite3"):
            candidates = [(table["name"], "sqlite", table["name"]) for table in item.get("tables", [])]
        for base, kind, table in candidates:
            source_id = re.sub(r"[^A-Za-z0-9_]+", "_", base).strip("_") or "source"
            original = source_id
            counter = 2
            while source_id in used:
                source_id = original + "_" + str(counter)
                counter += 1
            used.add(source_id)
            source = {"id": source_id, "path": item["path"], "type": kind,
                      "duplicate_policy": "report", "key_columns": []}
            if table:
                source["table"] = table
            sources.append(source)
            for column in item.get("columns", []):
                units.setdefault(column["name"], None)
    return sources, units


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--work", required=True)
    args = parser.parse_args()
    root, work = Path(args.input).resolve(), Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    errors, warnings = [], []
    case_files = sorted(root.rglob("case.json")) if root.is_dir() else []
    case_path = root / "case.json" if (root / "case.json").is_file() else (case_files[0] if case_files else None)
    case = {}
    if case_path:
        try:
            case = json.loads(case_path.read_text(encoding="utf-8-sig"))
            if not isinstance(case, dict):
                raise ValueError("case.json root must be an object")
        except Exception as exc:
            errors.append("case.json unreadable: " + type(exc).__name__ + ": " + str(exc))
    else:
        errors.append("case.json not found")
    task_files = sorted(root.rglob("task.md")) if root.is_dir() else []
    task_path = root / "task.md" if (root / "task.md").is_file() else (task_files[0] if task_files else None)
    task_text = ""
    if task_path:
        task_text, _ = decode(task_path.read_bytes())
    else:
        warnings.append("task.md not found")
    found = find_contract(case)
    contract, contract_path = found if found else (None, None)
    case_id = str(case.get("case_id") or case.get("caseId") or case.get("id") or
                  (case_path.parent.name if case_path else "unknown_case"))
    files = []
    if root.is_dir():
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            if path.name in ("case.json", "task.md"):
                continue
            try:
                files.append(profile_file(path, root))
            except Exception as exc:
                errors.append(path.relative_to(root).as_posix() + ": " + type(exc).__name__ + ": " + str(exc))
    profile = {"schema_version": "design-aware-case-profile/v1", "generated_at": now(),
               "input_root": str(root), "case_id": case_id,
               "case_path": case_path.relative_to(root).as_posix() if case_path else None,
               "task_path": task_path.relative_to(root).as_posix() if task_path else None,
               "case": case, "task_text": task_text,
               "output_contract": contract, "output_contract_path": contract_path,
               "files": files, "errors": errors, "warnings": warnings}
    write_json(work / "case_profile.json", profile)
    sources, units = source_template(files)
    template = {"case_id": case_id, "title": "REVIEW_REQUIRED",
                "sources": sources, "units": units, "confidence": .95,
                "seed": 20261209, "bootstrap_samples": 1000,
                "analyses": [], "figures": [], "contract_values": {},
                "pending_human": ["Confirm field semantics, units, independent/paired design, group counts, methods requested by task.md, and every contract mapping."]}
    write_json(work / "analysis_plan.template.json", template)
    print(json.dumps({"status": "partial" if errors else "ok", "case_id": case_id,
                      "files_profiled": len(files), "output_contract_path": contract_path,
                      "errors": errors, "warnings": warnings}, ensure_ascii=False))
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

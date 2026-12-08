#!/usr/bin/env python3
"""Read-only case discovery for replayable scientific analysis."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

TEXT_EXT = {".md", ".txt", ".json", ".yaml", ".yml", ".csv", ".tsv"}
DATA_EXT = {".csv", ".tsv", ".json", ".db", ".sqlite", ".sqlite3"}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def find_key(obj, names, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            here = path + "/" + str(k)
            if str(k) in names:
                return v, here
            found = find_key(v, names, here)
            if found:
                return found
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            found = find_key(v, names, path + "/" + str(i))
            if found:
                return found
    return None


def decode_bytes(raw):
    for enc in ("utf-8-sig", "gb18030", "latin-1"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace"), "utf-8-replace"


def is_number(value):
    if value is None:
        return False
    s = str(value).strip()
    if not s:
        return False
    try:
        x = float(s)
        return math.isfinite(x)
    except Exception:
        return False


def profile_delimited(path):
    raw = path.read_bytes()
    text, encoding = decode_bytes(raw)
    if path.suffix.lower() == ".tsv":
        delimiter = "\t"
    else:
        try:
            delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",\t;|").delimiter
        except csv.Error:
            delimiter = ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = list(reader)
    if not rows:
        return {"kind": "delimited", "encoding": encoding, "delimiter": delimiter,
                "headers": [], "row_count": 0, "sample_rows": [], "columns": []}
    headers = [str(x).strip() for x in rows[0]]
    data = rows[1:]
    width = len(headers)
    normalized = []
    for row in data:
        if len(row) < width:
            row = row + [""] * (width - len(row))
        normalized.append(row[:width])
    columns = []
    for j, name in enumerate(headers):
        vals = [r[j] for r in normalized]
        nonblank = [str(v).strip() for v in vals if str(v).strip() != ""]
        numeric = sum(is_number(v) for v in nonblank)
        unique = len(set(nonblank))
        if nonblank and numeric >= 0.9 * len(nonblank):
            inferred = "numeric"
        elif nonblank and unique <= max(12, len(nonblank) // 2):
            inferred = "categorical"
        else:
            inferred = "text"
        columns.append({
            "name": name,
            "inferred_type": inferred,
            "missing": sum(str(v).strip() == "" for v in vals),
            "numeric_fraction": round(numeric / len(nonblank), 6) if nonblank else None,
            "unique": unique,
            "sample_values": nonblank[:5],
        })
    tuples = [tuple(str(v).strip() for v in r) for r in normalized]
    return {
        "kind": "delimited",
        "encoding": encoding,
        "delimiter": delimiter,
        "headers": headers,
        "row_count": len(normalized),
        "duplicate_full_rows": len(tuples) - len(set(tuples)),
        "sample_rows": [dict(zip(headers, r)) for r in normalized[:5]],
        "columns": columns,
    }


def quote_ident(name):
    return '"' + str(name).replace('"', '""') + '"'


def profile_sqlite(path):
    out = {"kind": "sqlite", "tables": []}
    uri = "file:" + str(path.resolve()).replace("?", "%3f").replace("#", "%23") + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    try:
        names = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for name in names:
            schema = list(conn.execute("PRAGMA table_info(" + quote_ident(name) + ")"))
            count = conn.execute("SELECT COUNT(*) FROM " + quote_ident(name)).fetchone()[0]
            cur = conn.execute("SELECT * FROM " + quote_ident(name) + " LIMIT 5")
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            out["tables"].append({
                "name": name,
                "row_count": count,
                "columns": [{"name": c[1], "declared_type": c[2], "not_null": bool(c[3]),
                             "default": c[4], "primary_key": bool(c[5])} for c in schema],
                "sample_rows": rows,
            })
    finally:
        conn.close()
    return out


def profile_json(path):
    try:
        obj = read_json(path)
    except Exception as exc:
        return {"kind": "json", "error": type(exc).__name__ + ": " + str(exc)[:300]}
    if isinstance(obj, list):
        return {"kind": "json", "root_type": "list", "length": len(obj),
                "sample": obj[:3], "item_keys": sorted(obj[0].keys()) if obj and isinstance(obj[0], dict) else []}
    if isinstance(obj, dict):
        return {"kind": "json", "root_type": "object", "keys": sorted(obj.keys()),
                "preview": {k: obj[k] for k in list(obj.keys())[:10]}}
    return {"kind": "json", "root_type": type(obj).__name__, "value": obj}


def profile_file(path, root):
    rel = path.relative_to(root).as_posix()
    item = {"path": rel, "bytes": path.stat().st_size, "sha256": sha256(path)}
    suffix = path.suffix.lower()
    try:
        if suffix in (".csv", ".tsv"):
            item.update(profile_delimited(path))
        elif suffix in (".db", ".sqlite", ".sqlite3"):
            item.update(profile_sqlite(path))
        elif suffix == ".json":
            item.update(profile_json(path))
        elif suffix in TEXT_EXT:
            text, encoding = decode_bytes(path.read_bytes())
            item.update({"kind": "text", "encoding": encoding, "preview": text[:4000]})
        else:
            item["kind"] = "other"
    except Exception as exc:
        item["kind"] = "error"
        item["error"] = type(exc).__name__ + ": " + str(exc)[:500]
    return item


def make_template(case_id, files, contract=None, task_text=""):
    sources = []
    source_profiles = {}
    for f in files:
        p = f["path"]
        suffix = Path(p).suffix.lower()
        if suffix in (".csv", ".tsv"):
            sid = Path(p).stem
            sources.append({"id": sid, "path": p, "type": suffix[1:]})
            cols = f.get("columns") or []
            source_profiles[sid] = {
                "numeric_columns": [c.get("name") for c in cols if c.get("inferred_type") == "numeric"],
                "categorical_columns": [c.get("name") for c in cols if c.get("inferred_type") == "categorical"],
                "all_columns": [c.get("name") for c in cols],
            }
        elif suffix in (".db", ".sqlite", ".sqlite3"):
            for table in f.get("tables", []):
                sid = table["name"]
                sources.append({"id": sid, "path": p, "type": "sqlite", "table": table["name"]})
                cols = table.get("columns") or []
                source_profiles[sid] = {
                    "numeric_columns": [c.get("name") for c in cols if any(t in str(c.get("declared_type", "")).upper() for t in ("INT", "REAL", "FLOAT", "DOUBLE", "NUM", "DEC"))],
                    "categorical_columns": [c.get("name") for c in cols if any(t in str(c.get("declared_type", "")).upper() for t in ("CHAR", "TEXT", "CLOB"))],
                    "all_columns": [c.get("name") for c in cols],
                }
    if isinstance(contract, dict):
        contract_paths = [str(k) for k in contract.keys()]
    elif isinstance(contract, list):
        contract_paths = [str(x) if isinstance(x, str) else str(x.get("name") or x.get("key") or x.get("field"))
                          for x in contract if isinstance(x, str) or isinstance(x, dict)]
    else:
        contract_paths = []
    suggested = []
    for line in task_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith(("-", "*")) or (len(line) > 2 and line[0].isdigit() and line[1] in ".)"):
            suggested.append(line.lstrip("-* ").strip())
        elif any(token in line.lower() for token in ("must", "need ", "required", "请", "需要", "应当", "确保")):
            suggested.append(line)
        if len(suggested) >= 20:
            break
    return {
        "case_id": case_id,
        "title": "TASK_SPECIFIC_TITLE",
        "sources": sources,
        "source_profiles": source_profiles,
        "contract_paths": contract_paths,
        "suggested_requirements": suggested,
        "cleaning": {s["id"]: [] for s in sources},
        "requirements": [],
        "analyses": [],
        "figures": [],
        "report": {"title": "Analysis report", "summary": "Read task.md and the data dictionary first.",
                   "conclusions": [], "limitations": []},
        "contract_values": {},
        "artifacts": {},
        "uncertainties": [],
        "pending_human": [],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--work", required=True)
    args = ap.parse_args()
    inp = Path(args.input).resolve()
    work = Path(args.work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    errors, warnings = [], []
    case_path = inp / "case.json"
    if not case_path.is_file():
        candidates = sorted(inp.rglob("case.json"))
        if candidates:
            case_path = candidates[0]
            warnings.append("case.json found at " + str(case_path.relative_to(inp)))
        else:
            errors.append("case.json not found")
    case = {}
    if case_path.is_file():
        try:
            case = read_json(case_path)
            if not isinstance(case, dict):
                errors.append("case.json root is not an object")
                case = {}
        except Exception as exc:
            errors.append("case.json unreadable: " + type(exc).__name__ + ": " + str(exc)[:300])
    found = find_key(case, {"output_contract", "outputContract", "required_outputs", "deliverables"})
    contract, contract_path = found if found else (None, None)
    case_id = case.get("case_id") or case.get("caseId") or case.get("id") or case_path.parent.name
    task_path = inp / "task.md"
    if not task_path.is_file():
        candidates = sorted(inp.rglob("task.md"))
        task_path = candidates[0] if candidates else task_path
    task_text = ""
    if task_path.is_file():
        try:
            task_text, _ = decode_bytes(task_path.read_bytes())
        except Exception as exc:
            errors.append("task.md unreadable: " + str(exc)[:300])
    else:
        warnings.append("task.md not found")
    files = []
    for path in sorted(p for p in inp.rglob("*") if p.is_file()):
        if path.name in ("case.json", "task.md"):
            continue
        try:
            files.append(profile_file(path, inp))
        except Exception as exc:
            errors.append("profile failed for " + str(path.relative_to(inp)) + ": " + str(exc)[:300])
    profile = {
        "schema_version": "scientific-case-profile/v1",
        "generated_at": utc_now(),
        "input_root": str(inp),
        "case_path": str(case_path.relative_to(inp)) if case_path.is_file() else None,
        "case_id": str(case_id),
        "case": case,
        "output_contract": contract,
        "output_contract_path": contract_path,
        "task_path": str(task_path.relative_to(inp)) if task_path.is_file() else None,
        "task_text": task_text,
        "files": files,
        "warnings": warnings,
        "errors": errors,
    }
    write_json(work / "case_profile.json", profile)
    write_json(work / "analysis_plan.template.json", make_template(str(case_id), files, contract, task_text))
    print(json.dumps({"status": "ok" if not errors else "partial", "case_id": str(case_id),
                      "files": len(files), "output_contract_path": contract_path,
                      "errors": errors, "warnings": warnings}, ensure_ascii=False))
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())

"""Discover case contracts and tabular sources without assuming one schema."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

MAX_ROWS = 200_000
DATA_SUFFIXES = {".csv", ".tsv", ".txt", ".json", ".jsonl", ".xlsx", ".xls", ".db", ".sqlite", ".sqlite3"}
NAME_HINTS_TIME = ("date", "time", "datetime", "timestamp", "year", "month", "day", "日期", "时间", "年", "月", "日")
NAME_HINTS_ID = ("id", "uuid", "guid", "index", "编号", "序号")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _json_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return value.isoformat()
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return None if np.isnan(value) else float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, float) and np.isnan(value):
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _find_key(obj: Any, keys: set[str]) -> Any:
    if not isinstance(obj, dict):
        return None
    for key in keys:
        if key in obj:
            return obj[key]
    for key, value in obj.items():
        if isinstance(value, dict):
            found = _find_key(value, keys)
            if found is not None:
                return found
    return None


def _read_text(path: Path) -> str:
    for enc in ("utf-8-sig", "utf-8", "gb18030", "utf-16"):
        try:
            return path.read_text(encoding=enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def _read_delimited(path: Path) -> tuple[pd.DataFrame, dict]:
    raw = path.read_bytes()
    text = None
    encoding = None
    for enc in ("utf-8-sig", "utf-8", "gb18030", "utf-16"):
        try:
            text = raw.decode(enc)
            encoding = enc
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = raw.decode("utf-8", errors="replace")
        encoding = "utf-8-replace"
    sample = text[:65536]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
        sep = dialect.delimiter
    except csv.Error:
        counts = {sep: sample.count(sep) for sep in (",", "\t", ";", "|")}
        sep = max(counts, key=counts.get)
        if counts[sep] == 0:
            sep = ","
    df = pd.read_csv(path, sep=sep, encoding=encoding, nrows=MAX_ROWS + 1, low_memory=False)
    truncated = len(df) > MAX_ROWS
    if truncated:
        df = df.iloc[:MAX_ROWS].copy()
    return df, {"encoding": encoding, "delimiter": sep, "truncated": truncated}


def _read_json_table(path: Path) -> list[tuple[str, pd.DataFrame, dict]]:
    text = _read_text(path)
    obj = json.loads(text)
    if isinstance(obj, list):
        return [("root", pd.DataFrame(obj), {"json_kind": "array"})]
    if isinstance(obj, dict):
        for key in ("data", "records", "rows", "items", "results"):
            if isinstance(obj.get(key), list):
                return [(key, pd.DataFrame(obj[key]), {"json_kind": "object-list", "container": key})]
        try:
            return [("root", pd.json_normalize(obj), {"json_kind": "object"})]
        except Exception:
            return []
    return []


def _read_sqlite(path: Path) -> list[tuple[str, pd.DataFrame, dict]]:
    uri = path.resolve().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    out: list[tuple[str, pd.DataFrame, dict]] = []
    try:
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            df = pd.read_sql_query(f"SELECT * FROM {quoted} LIMIT {MAX_ROWS + 1}", con)
            truncated = len(df) > MAX_ROWS
            if truncated:
                df = df.iloc[:MAX_ROWS].copy()
            sql = f'SELECT * FROM "{table.replace(chr(34), chr(34) * 2)}" LIMIT {MAX_ROWS + 1};'
            out.append((table, df, {"truncated": truncated, "sql": sql, "access": "sqlite-read-only"}))
    finally:
        con.close()
    return out


def load_tables(path: Path) -> list[tuple[str, pd.DataFrame, dict]]:
    suffix = path.suffix.lower()
    if suffix in {".csv", ".tsv", ".txt"}:
        df, meta = _read_delimited(path)
        return [("root", df, meta)]
    if suffix in {".json", ".jsonl"}:
        if suffix == ".jsonl":
            df = pd.read_json(path, lines=True, nrows=MAX_ROWS + 1)
            truncated = len(df) > MAX_ROWS
            if truncated:
                df = df.iloc[:MAX_ROWS].copy()
            return [("root", df, {"json_kind": "jsonl", "truncated": truncated})]
        return _read_json_table(path)
    if suffix in {".xlsx", ".xls"}:
        sheets = pd.read_excel(path, sheet_name=None, nrows=MAX_ROWS + 1)
        out = []
        for name, df in sheets.items():
            truncated = len(df) > MAX_ROWS
            if truncated:
                df = df.iloc[:MAX_ROWS].copy()
            out.append((str(name), df, {"sheet": str(name), "truncated": truncated}))
        return out
    if suffix in {".db", ".sqlite", ".sqlite3"}:
        return _read_sqlite(path)
    return []


def _column_profile(df: pd.DataFrame) -> tuple[dict, list[str], list[str], list[str]]:
    columns = {}
    numeric: list[str] = []
    categorical: list[str] = []
    temporal: list[str] = []
    for col in df.columns:
        s = df[col]
        nonnull = s.dropna()
        missing = int(s.isna().sum())
        unique = int(nonnull.nunique(dropna=True))
        item = {
            "name": str(col),
            "dtype": str(s.dtype),
            "missing": missing,
            "missing_fraction": round(missing / max(1, len(s)), 6),
            "unique": unique,
            "sample": [_json_value(v) for v in nonnull.head(5).tolist()],
        }
        is_numeric = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
        groupish = any(h in str(col).lower() for h in ("group", "class", "species", "condition", "treatment", "category", "type", "组", "类", "品种", "处理", "对照"))
        force_categorical = bool(is_numeric and groupish and unique <= 20)
        coercible = 0.0
        if not is_numeric and len(nonnull):
            converted = pd.to_numeric(nonnull, errors="coerce")
            coercible = float(converted.notna().mean())
            if coercible >= 0.95 and unique > 2:
                is_numeric = True
                item["coercible_numeric_fraction"] = round(coercible, 6)
        if is_numeric and not force_categorical:
            nums = pd.to_numeric(s, errors="coerce")
            item.update({
                "min": _json_value(nums.min()), "max": _json_value(nums.max()),
                "mean": _json_value(nums.mean()), "median": _json_value(nums.median()),
            })
            numeric.append(str(col))
        else:
            parsed = None
            if pd.api.types.is_datetime64_any_dtype(s):
                parsed = s
            elif any(h in str(col).lower() for h in NAME_HINTS_TIME) and len(nonnull):
                parsed = pd.to_datetime(nonnull, errors="coerce", utc=False)
                if parsed.notna().mean() < 0.9:
                    parsed = None
            if parsed is not None:
                item["datetime_parse_fraction"] = round(float(parsed.notna().mean()), 6) if len(nonnull) else 0.0
                item["min"] = _json_value(parsed.min())
                item["max"] = _json_value(parsed.max())
                temporal.append(str(col))
            elif unique <= 100 or not pd.api.types.is_numeric_dtype(s):
                categorical.append(str(col))
                if force_categorical:
                    item["semantic_type"] = "categorical_code"
        columns[str(col)] = item
    return columns, numeric, categorical, temporal


def _table_score(table: dict, task_text: str) -> float:
    score = 0.0
    score += min(table.get("rows", 0), 5000) / 5000.0
    score += 2.0 * len(table.get("numeric_columns", []))
    score += 0.5 * len(table.get("datetime_columns", []))
    name = (table.get("path", "") + " " + table.get("table", "")).lower()
    for token in re.findall(r"[A-Za-z_]{4,}|[\u4e00-\u9fff]{2,}", task_text.lower()):
        if token and token in name:
            score += 0.25
    return score


def discover(input_dir: str | Path, work_dir: str | Path) -> dict:
    input_dir = Path(input_dir)
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in input_dir.rglob("*") if p.is_file())
    case_path = input_dir / "case.json"
    if not case_path.exists():
        case_path = next((p for p in files if p.name == "case.json"), None)
    case: dict = {}
    case_error = None
    if case_path and case_path.exists():
        try:
            case = json.loads(_read_text(case_path))
            if not isinstance(case, dict):
                case = {"_value": case}
        except Exception as exc:
            case_error = f"{type(exc).__name__}: {exc}"
            case = {"_parse_error": case_error}
    task_path = input_dir / "task.md"
    task_text = _read_text(task_path) if task_path.exists() else ""
    profile: dict = {
        "input_dir": str(input_dir),
        "case_json": str(case_path) if case_path else None,
        "case_id": _find_key(case, {"case_id", "caseId", "id"}) or (case_path.parent.name if case_path else "case"),
        "task_type": _find_key(case, {"task_type", "taskType", "workorder", "type", "modality"}),
        "output_contract": _find_key(case, {"output_contract", "outputContract", "required_outputs", "requiredOutputs", "deliverables"}),
        "constraints": _find_key(case, {"constraints", "requirements", "canvas", "style", "export"}),
        "raw_case_keys": list(case.keys())[:80],
        "task_md": str(task_path) if task_path.exists() else None,
        "task_text": task_text[:30000],
        "files": [],
        "tables": [],
        "warnings": [],
    }
    if case_error:
        profile["warnings"].append(f"case.json parse error: {case_error}")
    if not task_text:
        profile["warnings"].append("task.md missing or empty; use case.json and actual files")
    for path in files:
        rel = str(path.relative_to(input_dir))
        item = {"path": rel, "suffix": path.suffix.lower(), "bytes": path.stat().st_size}
        if path.suffix.lower() in DATA_SUFFIXES and path not in {case_path, task_path}:
            item["sha256"] = sha256_file(path)
            try:
                loaded = load_tables(path)
                for table_name, df, meta in loaded:
                    columns, numeric, categorical, temporal = _column_profile(df)
                    table = {
                        "id": rel + "::" + table_name,
                        "path": rel,
                        "table": table_name,
                        "rows": int(len(df)),
                        "columns": list(map(str, df.columns)),
                        "column_profile": columns,
                        "numeric_columns": numeric,
                        "categorical_columns": categorical,
                        "datetime_columns": temporal,
                        "load": meta,
                        "sha256": item["sha256"],
                    }
                    profile["tables"].append(table)
                item["tables_loaded"] = len(loaded)
            except Exception as exc:
                item["load_error"] = f"{type(exc).__name__}: {exc}"
                profile["warnings"].append(f"could not load {rel}: {item['load_error']}")
        profile["files"].append(item)
    profile["tables"].sort(key=lambda t: _table_score(t, task_text), reverse=True)
    profile["primary_table_id"] = profile["tables"][0]["id"] if profile["tables"] else None
    if not profile["tables"]:
        profile["warnings"].append("no readable tabular data found; do not invent chart values")
    (work_dir / "case_profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")
    return profile


def load_table_by_id(profile: dict, table_id: str | None = None) -> tuple[pd.DataFrame, dict]:
    tables = profile.get("tables") or []
    chosen = next((t for t in tables if t.get("id") == table_id), None)
    if chosen is None:
        chosen = tables[0] if tables else None
    if chosen is None:
        raise ValueError("no readable table")
    path = Path(profile["input_dir"]) / chosen["path"]
    loaded = load_tables(path)
    match = next((x for x in loaded if x[0] == chosen["table"]), None)
    if match is None:
        raise ValueError(f"table {chosen['table']!r} no longer present in {path}")
    return match[1].copy(), chosen

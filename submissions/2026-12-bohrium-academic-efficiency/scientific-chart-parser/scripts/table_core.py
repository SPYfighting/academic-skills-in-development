"""Small deterministic CSV/TSV/JSON/Markdown table reader."""
from __future__ import annotations

import csv
import json
from pathlib import Path


def _read_markdown(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    rows = []
    for line in lines:
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [cell.strip() for cell in stripped[1:-1].split("|")]
        if cells and all(set(cell) <= set("-: ") for cell in cells):
            continue
        rows.append(cells)
    if not rows:
        return [], []
    return rows[0], rows[1:]


def parse_table(path, table_id=None):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv" or suffix == ".tsv":
        delimiter = "," if suffix == ".csv" else "\t"
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle, delimiter=delimiter)
            rows = list(reader)
        if not rows:
            return [], []
        return rows[0], rows[1:]
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for key in ("rows", "data", "records"):
                if isinstance(data.get(key), list):
                    data = data[key]
                    break
        if not isinstance(data, list):
            raise ValueError("JSON table must be a list of records")
        if not data:
            return [], []
        if isinstance(data[0], dict):
            headers = []
            for row in data:
                for key in row:
                    if key not in headers:
                        headers.append(key)
            return headers, [[row.get(key, "") for key in headers] for row in data]
        return [str(i) for i in range(len(data[0]))], data
    if suffix == ".md":
        return _read_markdown(path)
    raise ValueError("unsupported table format: %s" % suffix)


def read_table(path, table_id=None, source=None, role="raw_table"):
    headers, rows = parse_table(path)
    return {
        "id": table_id or Path(path).stem,
        "source": source or Path(path).name,
        "role": role,
        "headers": headers,
        "rows": rows,
        "row_count": len(rows),
        "column_count": len(headers),
        "units": {},
        "reading_type": "direct_from_table",
    }


def write_csv(path, headers, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        if headers:
            writer.writerow(headers)
        writer.writerows(rows)

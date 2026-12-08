"""Discover the case contract and source materials without assuming one schema."""
from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from model import write_json

TEXT_EXT = {".md", ".txt", ".csv", ".tsv", ".json", ".yaml", ".yml", ".xml", ".svg"}
PDF_EXT = {".pdf"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"}
OFFICE_EXT = {".pptx", ".docx", ".xlsx"}


def _walk_files(root):
    root = Path(root)
    out = []
    for dirpath, dirnames, filenames in os.walk(str(root)):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.startswith("."):
                continue
            out.append(Path(dirpath) / name)
    return sorted(out)


def _find_key(obj, keys, depth=0):
    if depth > 8:
        return None
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k) in keys and v not in (None, "", []):
                return v
        for v in obj.values():
            got = _find_key(v, keys, depth + 1)
            if got is not None:
                return got
    elif isinstance(obj, list):
        for v in obj:
            got = _find_key(v, keys, depth + 1)
            if got is not None:
                return got
    return None


def _text_preview(path, limit=6000):
    ext = path.suffix.lower()
    try:
        if ext in (".md", ".txt", ".yaml", ".yml"):
            return path.read_text(encoding="utf-8", errors="replace")[:limit]
        if ext in (".csv", ".tsv"):
            with open(str(path), newline="", encoding="utf-8-sig", errors="replace") as fh:
                sample = fh.read(4096)
                fh.seek(0)
                dialect = csv.Sniffer().sniff(sample, delimiters=",\t;")
                rows = list(csv.reader(fh, dialect))[:12]
            return {"rows": rows, "row_count_sample": len(rows)}
        if ext == ".json":
            data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            return {"top_level_keys": list(data.keys())[:40] if isinstance(data, dict) else "list[%d]" % len(data)}
        if ext == ".svg":
            root = ET.parse(str(path)).getroot()
            texts = ["".join(t.itertext()).strip() for t in root.iter("{http://www.w3.org/2000/svg}text")]
            return {"texts": [t for t in texts if t][:80], "width": root.get("width"), "height": root.get("height"), "viewBox": root.get("viewBox")}
        if ext in PDF_EXT:
            if shutil.which("pdftotext"):
                p = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=60)
                pages = [x for x in p.stdout.split("\f")]
                return {"pages": [{"page": i + 1, "text": page[:limit]} for i, page in enumerate(pages) if page.strip()]}
            return {"note": "pdftotext unavailable; install a PDF text tool or read the PDF visually"}
        if ext in OFFICE_EXT:
            return {"note": "office file; use the provided office renderer or python-pptx/openpyxl if available"}
    except Exception as exc:
        return {"error": str(exc)}
    return {"note": "binary or unsupported file; inspect with an appropriate tool"}


def discover(input_dir, work_dir):
    input_dir = Path(input_dir)
    work_dir = Path(work_dir)
    files = _walk_files(input_dir)
    case_path = None
    for candidate in [input_dir / "case.json"] + [p for p in files if p.name == "case.json"]:
        if candidate.exists():
            case_path = candidate
            break
    case = {}
    if case_path:
        try:
            case = json.loads(case_path.read_text(encoding="utf-8", errors="replace"))
        except Exception as exc:
            case = {"_parse_error": str(exc)}
    task_path = input_dir / "task.md"
    task_text = task_path.read_text(encoding="utf-8", errors="replace") if task_path.exists() else ""

    profile = {
        "input_dir": str(input_dir),
        "case_json": str(case_path) if case_path else None,
        "case_id": _find_key(case, {"case_id", "caseId", "id"}) or (case_path.parent.name if case_path else "case"),
        "task_type": _find_key(case, {"task_type", "workorder", "type", "modality"}),
        "output_contract": _find_key(case, {"output_contract", "outputContract", "required_outputs", "deliverables"}),
        "constraints": _find_key(case, {"constraints", "requirements", "canvas", "style"}),
        "raw_case_keys": list(case.keys())[:50] if isinstance(case, dict) else None,
        "task_md": str(task_path) if task_path.exists() else None,
        "task_md_preview": task_text[:8000],
        "files": [],
        "warnings": [],
    }
    for p in files:
        rel = str(p.relative_to(input_dir))
        item = {"path": rel, "abs": str(p), "suffix": p.suffix.lower(), "bytes": p.stat().st_size}
        if p.suffix.lower() in TEXT_EXT | PDF_EXT | OFFICE_EXT:
            item["preview"] = _text_preview(p)
        elif p.suffix.lower() in IMAGE_EXT:
            preview = {"note": "raster image; inspect visually, do not infer numeric values from pixels"}
            if shutil.which("tesseract"):
                try:
                    ocr = subprocess.run(["tesseract", str(p), "stdout", "-l", "eng"], capture_output=True, text=True, timeout=60)
                    preview["ocr_text_hint"] = ocr.stdout[:4000]
                    preview["ocr_note"] = "OCR text is a hint; verify every label and number against the image."
                except Exception as exc:
                    preview["ocr_error"] = str(exc)
            item["preview"] = preview
        profile["files"].append(item)
    if not case_path:
        profile["warnings"].append("no case.json found")
    if not task_text:
        profile["warnings"].append("no task.md found")
    if not any(p.suffix.lower() in {".csv", ".tsv", ".xlsx"} for p in files):
        profile["warnings"].append("no tabular data file found; do not invent chart values")
    if not any(p.suffix.lower() in {".svg", ".pptx", ".pdf"} | IMAGE_EXT for p in files):
        profile["warnings"].append("no figure source found; a new schematic may be required")
    write_json(work_dir / "case_profile.json", profile)
    return profile

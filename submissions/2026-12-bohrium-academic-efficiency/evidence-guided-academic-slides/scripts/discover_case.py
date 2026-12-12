#!/usr/bin/env python3
"""Discover case files and build a page-level PDF evidence index."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from contract import get_case_id, get_output_contract, load_json, write_json
from deck_plan import canonical_label, labels_in


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def figure_manifest(input_dir, files, evidence_pages):
    """Bind source image bytes at manifest time; filenames/captions are not vision semantics."""
    assets = []
    supported = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff"}
    for path in files:
        if path.suffix.lower() not in supported:
            continue
        figure_id = canonical_label(path.stem)
        item = {"figure_id": figure_id or path.stem, "path": str(path.relative_to(input_dir)),
                "sha256": file_sha256(path), "bytes": path.stat().st_size,
                "binding_origin": "actual input image bytes hashed by discover_case manifest",
                "figure_id_source": "canonical filename label" if figure_id else "unclassified filename"}
        if figure_id:
            matches = [page for page in evidence_pages if figure_id in labels_in(page.get("text", ""))]
            if matches:
                item.update({"source": matches[0].get("source"), "page": matches[0].get("page"),
                             "caption_label_match": True,
                             "caption_scope": "same figure label in PDF text; not visual semantic identification"})
        assets.append(item)
    return {"schema_version": "figure-assets/v1", "assets": assets,
            "policy": "figure_id/path/SHA-256 source-byte binding; no substitute images",
            "visual_semantic_recognition": False}


def discover(case_path, input_dir, work_dir):
    case = load_json(case_path)
    input_dir, work_dir = Path(input_dir), Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    files = [path for path in sorted(input_dir.rglob("*")) if path.is_file()]
    pdfs = [path for path in files if path.suffix.lower() == ".pdf"]
    pptx_files = [path for path in files if path.suffix.lower() == ".pptx"]
    profile = {
        "case_id": get_case_id(case), "input_files": [str(path.relative_to(input_dir)) for path in files],
        "pdfs": [str(path.relative_to(input_dir)) for path in pdfs],
        "pptx_files": [str(path.relative_to(input_dir)) for path in pptx_files],
        "output_contract": get_output_contract(case), "task_md": str((input_dir / "task.md").relative_to(input_dir)) if (input_dir / "task.md").is_file() else None,
    }
    evidence_pages = []
    limitations = []
    for pdf in pdfs:
        try:
            import pdfplumber
            with pdfplumber.open(pdf) as document:
                for index, page in enumerate(document.pages, 1):
                    text = page.extract_text() or ""
                    evidence_pages.append({
                        "id": f"{pdf.name}:p{index}", "source": str(pdf.relative_to(input_dir)),
                        "page": index, "text": text, "char_count": len(text),
                        "image_count": len(page.images), "rect_count": len(page.rects),
                        "line_count": len(page.lines), "status": "text" if text.strip() else "scanned_or_empty",
                    })
        except Exception as exc:
            limitations.append(f"PDF parse failed for {pdf.name}: {exc}")
    if not pdfs:
        limitations.append("No PDF input found; use the actual supplied material and record the missing PDF.")
    if any(page["status"] != "text" for page in evidence_pages):
        limitations.append("One or more PDF pages have no text layer; OCR is required before quoting them.")
    write_json(work_dir / "case_profile.json", profile)
    figures = figure_manifest(input_dir, files, evidence_pages)
    write_json(work_dir / "figure_manifest.json", figures)
    write_json(work_dir / "evidence_index.json", {"case_id": get_case_id(case), "pages": evidence_pages,
                                                   "figure_assets": figures["assets"], "limitations": limitations})
    print(json.dumps({"ok": True, "case_id": get_case_id(case), "files": len(files), "pdfs": len(pdfs),
                      "pptx_files": len(pptx_files), "pages": len(evidence_pages),
                      "figure_assets": len(figures["assets"]), "limitations": limitations},
                     ensure_ascii=False, indent=2))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--work-dir", required=True)
    args = parser.parse_args(argv)
    return discover(args.case, args.input_dir, args.work_dir)


if __name__ == "__main__":
    sys.exit(main())

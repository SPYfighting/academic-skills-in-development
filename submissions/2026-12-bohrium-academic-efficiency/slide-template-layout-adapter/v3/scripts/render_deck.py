#!/usr/bin/env python3
"""Render saved PPTX to real PDF and per-page PNG; always write an honest report."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from contract import write_json


def _report(output_dir, report):
    write_json(Path(output_dir) / "render_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0  # Zero means the degradation report was delivered, not that rendering passed.


def render(pptx_path, output_dir, renderer=None, expected_pages=None):
    pptx_path, output_dir = Path(pptx_path).resolve(), Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / (pptx_path.stem + ".pdf")
    if pdf_path.exists():
        pdf_path.unlink()
    for preview in output_dir.glob("slide-*.png"):
        if preview.is_file():
            preview.unlink()
    executable = renderer or shutil.which("soffice") or shutil.which("libreoffice")
    if not executable or not Path(executable).is_file() and not shutil.which(str(executable)):
        return _report(output_dir, {"ok": False, "status": "unverified", "recoverable": True,
                                    "error": "LibreOffice/soffice unavailable; editable PPTX preserved; PDF/PNG not generated"})
    if expected_pages is None:
        try:
            from pptx import Presentation
            expected_pages = len(Presentation(str(pptx_path)).slides)
        except Exception:
            expected_pages = None
    with tempfile.TemporaryDirectory(prefix="slide-render-") as profile:
        profile_uri = Path(profile).as_uri()
        command = [str(executable), f"-env:UserInstallation={profile_uri}", "--headless", "--convert-to", "pdf",
                   "--outdir", str(output_dir), str(pptx_path)]
        try:
            proc = subprocess.run(command, text=True, capture_output=True, timeout=180)
        except subprocess.TimeoutExpired as exc:
            return _report(output_dir, {"ok": False, "status": "failed", "tool": "LibreOffice",
                                        "error": "render timeout after 180 seconds",
                                        "stdout": str(exc.stdout or "")[-2000:], "stderr": str(exc.stderr or "")[-2000:]})
        except OSError as exc:
            return _report(output_dir, {"ok": False, "status": "failed", "tool": "LibreOffice", "error": str(exc)})
    if proc.returncode != 0 or not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        return _report(output_dir, {"ok": False, "status": "failed", "tool": "LibreOffice", "returncode": proc.returncode,
                                    "error": "renderer did not produce a nonempty PDF",
                                    "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]})
    try:
        try:
            import pymupdf
        except ImportError:
            import fitz as pymupdf
        from PIL import Image
        document = pymupdf.open(pdf_path)
        previews = []
        for index, page in enumerate(document, 1):
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
            preview = output_dir / f"slide-{index:02d}.png"
            pixmap.save(str(preview))
            with Image.open(preview) as image:
                extrema = image.convert("RGB").getextrema()
                nonblank = any(high > low for low, high in extrema)
            previews.append({"page": index, "file": preview.name, "nonblank": nonblank, "bytes": preview.stat().st_size})
        page_count = document.page_count
        document.close()
    except Exception as exc:
        return _report(output_dir, {"ok": False, "status": "failed", "tool": "LibreOffice+PyMuPDF",
                                    "error": str(exc), "pdf": pdf_path.name, "previews": []})
    try:
        version = subprocess.run([str(executable), "--version"], text=True, capture_output=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        version = f"unavailable: {exc}"
    pages_match = expected_pages is None or page_count == expected_pages
    passed = bool(previews) and pages_match and all(item["nonblank"] for item in previews)
    return _report(output_dir, {"ok": passed, "status": "passed" if passed else "failed", "tool": "LibreOffice",
                                "version": version, "pdf": pdf_path.name, "page_count": page_count,
                                "expected_page_count": expected_pages, "previews": previews,
                                **({} if passed else {"error": "blank page, no pages, or PDF/PPTX page-count mismatch"})})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pptx", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--renderer", help="explicit renderer executable; unavailable/failing renderers are reported")
    parser.add_argument("--expected-pages", type=int)
    args = parser.parse_args(argv)
    return render(args.pptx, args.output_dir, args.renderer, args.expected_pages)


if __name__ == "__main__":
    sys.exit(main())

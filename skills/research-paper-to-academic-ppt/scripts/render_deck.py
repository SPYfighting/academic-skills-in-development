#!/usr/bin/env python3
"""Render a PPTX through LibreOffice and inspect the real PDF/PNG output."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from contract import write_json


def render(pptx_path, output_dir):
    pptx_path, output_dir = Path(pptx_path), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    executable = shutil.which("soffice") or shutil.which("libreoffice")
    if not executable:
        report = {"ok": False, "status": "unverified", "error": "LibreOffice/soffice unavailable"}
        write_json(output_dir / "render_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1
    with tempfile.TemporaryDirectory(prefix="ppt-render-") as profile:
        command = [executable, f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "pdf",
                   "--outdir", str(output_dir), str(pptx_path)]
        proc = subprocess.run(command, text=True, capture_output=True, timeout=180)
    pdf_path = output_dir / (pptx_path.stem + ".pdf")
    if proc.returncode != 0 or not pdf_path.is_file():
        report = {"ok": False, "status": "failed", "tool": "LibreOffice", "returncode": proc.returncode,
                  "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]}
        write_json(output_dir / "render_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1
    try:
        import pymupdf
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
            previews.append({"page": index, "file": preview.name, "nonblank": nonblank})
        page_count = document.page_count
        document.close()
    except Exception as exc:
        report = {"ok": False, "status": "failed", "tool": "LibreOffice+PyMuPDF", "error": str(exc), "pdf": pdf_path.name}
        write_json(output_dir / "render_report.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1
    version = subprocess.run([executable, "--version"], text=True, capture_output=True).stdout.strip()
    report = {"ok": all(item["nonblank"] for item in previews), "status": "passed", "tool": "LibreOffice",
              "version": version, "pdf": pdf_path.name, "page_count": page_count, "previews": previews}
    write_json(output_dir / "render_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pptx", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args(argv)
    return render(args.pptx, args.output_dir)


if __name__ == "__main__":
    sys.exit(main())

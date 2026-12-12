#!/usr/bin/env python3
"""Render a saved PPTX through LibreOffice and inspect real PDF/PNG pixels."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from contract import write_json


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _report(output_dir: Path, report: dict) -> int:
    write_json(output_dir / "render_report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0  # A delivered degradation report is not a render pass.


def render(pptx_path, output_dir):
    pptx_path, output_dir = Path(pptx_path), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / (pptx_path.stem + ".pdf")
    pdf_path.unlink(missing_ok=True)
    for preview in output_dir.glob("slide-*.png"):
        if preview.is_file():
            preview.unlink()
    executable = shutil.which("soffice") or shutil.which("libreoffice")
    if not executable:
        return _report(output_dir, {
            "ok": False, "status": "unverified", "recoverable": True,
            "error": "LibreOffice/soffice unavailable; editable PPTX preserved, PDF/PNG not generated",
        })
    command = None
    with tempfile.TemporaryDirectory(prefix="ppt-render-") as profile:
        command = [executable, "-env:UserInstallation=" + Path(profile).as_uri(), "--headless",
                   "--convert-to", "pdf", "--outdir", str(output_dir), str(pptx_path)]
        try:
            proc = subprocess.run(command, text=True, capture_output=True, timeout=180)
        except subprocess.TimeoutExpired as exc:
            return _report(output_dir, {"ok": False, "status": "failed", "tool": "LibreOffice", "command": command,
                                        "error": "render timeout after 180 seconds", "stdout": str(exc.stdout or "")[-2000:],
                                        "stderr": str(exc.stderr or "")[-2000:]})
        except OSError as exc:
            return _report(output_dir, {"ok": False, "status": "failed", "tool": "LibreOffice", "command": command,
                                        "error": str(exc)})
    if proc.returncode != 0 or not pdf_path.is_file() or pdf_path.stat().st_size == 0:
        return _report(output_dir, {"ok": False, "status": "failed", "tool": "LibreOffice", "command": command,
                                    "returncode": proc.returncode, "error": "LibreOffice did not produce a nonempty PDF",
                                    "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-2000:]})
    try:
        import pymupdf
        from PIL import Image, ImageChops
        document = pymupdf.open(pdf_path)
        previews = []
        for index, page in enumerate(document, 1):
            pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
            preview = output_dir / f"slide-{index:02d}.png"
            pixmap.save(str(preview))
            with Image.open(preview) as image:
                rgb = image.convert("RGB")
                extrema = rgb.getextrema()
                nonblank = any(high > low for low, high in extrema)
                white = Image.new("RGB", rgb.size, "white")
                difference = ImageChops.difference(rgb, white)
                bbox = difference.getbbox()
                gray = difference.convert("L")
                histogram = gray.histogram()
                nonwhite = sum(histogram[9:])
                fraction = nonwhite / float(rgb.width * rgb.height)
            previews.append({"page": index, "file": preview.name, "nonblank": nonblank,
                             "width": rgb.width, "height": rgb.height, "content_bbox": bbox,
                             "nonwhite_fraction": round(fraction, 6), "sha256": sha256(preview)})
        page_count = document.page_count
        document.close()
    except Exception as exc:
        return _report(output_dir, {"ok": False, "status": "failed", "tool": "LibreOffice+PyMuPDF",
                                    "command": command, "error": str(exc), "pdf": pdf_path.name, "previews": []})
    try:
        version = subprocess.run([executable, "--version"], text=True, capture_output=True, timeout=30).stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        version = f"unavailable: {exc}"
    passed = bool(previews) and all(item["nonblank"] and item["nonwhite_fraction"] > 0 for item in previews)
    return _report(output_dir, {
        "ok": passed, "status": "passed" if passed else "failed", "tool": "LibreOffice", "version": version,
        "command": command, "pdf": pdf_path.name, "pdf_sha256": sha256(pdf_path), "page_count": page_count,
        "previews": previews, "image_check": "nonblank pixels, nonwhite fraction, content bbox, dimensions and SHA-256; not scientific review",
        **({} if passed else {"error": "one or more rendered pages are blank or no pages were rendered"}),
    })


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pptx", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args(argv)
    return render(args.pptx, args.output_dir)


if __name__ == "__main__":
    sys.exit(main())

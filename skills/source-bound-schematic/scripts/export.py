"""PDF/PNG export with explicit fallbacks and recorded provenance."""
from __future__ import annotations

import os
import sys
import shutil
import subprocess
from pathlib import Path

if sys.platform == "darwin":
    # Homebrew cairo is not on the default dyld search path on Apple Silicon.
    os.environ.setdefault("DYLD_FALLBACK_LIBRARY_PATH", "/opt/homebrew/lib")


def _which(cmd):
    return shutil.which(cmd)


def _run(cmd, log, cwd=None, timeout=120):
    log.append("$ " + " ".join(str(c) for c in cmd))
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        if p.stdout.strip():
            log.append(p.stdout.strip()[:4000])
        if p.stderr.strip():
            log.append(p.stderr.strip()[:4000])
        log.append("exit=%d" % p.returncode)
        return p.returncode == 0
    except Exception as exc:
        log.append("error: %s" % exc)
        return False



def _browser_path():
    import os
    for key in ("CHROME_PATH", "EDGE_PATH", "BROWSER_PATH"):
        if os.environ.get(key) and Path(os.environ[key]).exists():
            return os.environ[key]
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium", "/usr/bin/chromium-browser",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        p = shutil.which(name)
        if p:
            return p
    return None


def _chrome_pdf(browser, svg_path, pdf_path, log):
    import tempfile
    with tempfile.TemporaryDirectory(prefix="schema-chrome-") as profile:
        ok = _run([browser, "--headless=new", "--disable-gpu", "--no-sandbox",
                   "--user-data-dir=" + profile, "--no-pdf-header-footer",
                   "--print-to-pdf=" + str(pdf_path), Path(svg_path).resolve().as_uri()], log, timeout=120)
    return ok and Path(pdf_path).exists() and Path(pdf_path).stat().st_size > 500


def _chrome_png(browser, svg_path, png_path, log, width, height, scale=2):
    import tempfile
    with tempfile.TemporaryDirectory(prefix="schema-chrome-") as profile:
        ok = _run([browser, "--headless=new", "--disable-gpu", "--no-sandbox",
                   "--user-data-dir=" + profile, "--hide-scrollbars",
                   "--force-device-scale-factor=" + str(scale),
                   "--window-size=%d,%d" % (width, height),
                   "--screenshot=" + str(png_path), Path(svg_path).resolve().as_uri()], log, timeout=120)
    return ok and Path(png_path).exists() and Path(png_path).stat().st_size > 1000


def export_pdf(svg_path, pdf_path, log):
    svg_path, pdf_path = str(svg_path), str(pdf_path)
    Path(pdf_path).parent.mkdir(parents=True, exist_ok=True)
    # 1. cairosvg
    try:
        import cairosvg
        cairosvg.svg2pdf(url=svg_path, write_to=pdf_path)
        if Path(pdf_path).exists() and Path(pdf_path).stat().st_size > 500:
            log.append("pdf method: cairosvg")
            return {"ok": True, "method": "cairosvg"}
    except Exception as exc:
        log.append("cairosvg failed: %s" % exc)
    # 2. rsvg-convert
    if _which("rsvg-convert"):
        if _run(["rsvg-convert", "-f", "pdf", "-o", pdf_path, svg_path], log):
            if Path(pdf_path).stat().st_size > 500:
                return {"ok": True, "method": "rsvg-convert"}
    # 3. Headless Chromium/Edge
    browser = _browser_path()
    if browser and _chrome_pdf(browser, svg_path, pdf_path, log):
        return {"ok": True, "method": "chromium-print"}
    # 4. Inkscape
    if _which("inkscape"):
        if _run(["inkscape", svg_path, "--export-type=pdf", "--export-filename=" + pdf_path], log):
            if Path(pdf_path).exists() and Path(pdf_path).stat().st_size > 500:
                return {"ok": True, "method": "inkscape"}
    # 5. LibreOffice can import SVG and export PDF.
    if _which("soffice"):
        outdir = str(Path(pdf_path).parent)
        if _run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", outdir, svg_path], log):
            candidate = Path(outdir) / (Path(svg_path).stem + ".pdf")
            if candidate.exists():
                if str(candidate) != pdf_path:
                    shutil.move(str(candidate), pdf_path)
                if Path(pdf_path).stat().st_size > 500:
                    return {"ok": True, "method": "libreoffice"}
    # 6. svglib + reportlab
    try:
        from svglib.svglib import svg2rlg
        from reportlab.graphics import renderPDF
        drawing = svg2rlg(svg_path)
        if drawing is not None:
            renderPDF.drawToFile(drawing, pdf_path)
            if Path(pdf_path).exists() and Path(pdf_path).stat().st_size > 500:
                log.append("pdf method: svglib+reportlab")
                return {"ok": True, "method": "svglib+reportlab"}
    except Exception as exc:
        log.append("svglib failed: %s" % exc)
    return {"ok": False, "method": None, "error": "no PDF renderer available"}


def export_png(svg_path, png_path, log, dpi=300):
    svg_path, png_path = str(svg_path), str(png_path)
    Path(png_path).parent.mkdir(parents=True, exist_ok=True)
    scale = float(dpi) / 96.0
    try:
        import cairosvg
        cairosvg.svg2png(url=svg_path, write_to=png_path, scale=scale)
        if Path(png_path).exists() and Path(png_path).stat().st_size > 1000:
            log.append("png method: cairosvg scale=%.3f" % scale)
            return {"ok": True, "method": "cairosvg", "dpi": dpi}
    except Exception as exc:
        log.append("cairosvg png failed: %s" % exc)
    if _which("rsvg-convert"):
        if _run(["rsvg-convert", "-f", "png", "-d", str(dpi), "-p", str(dpi), "-o", png_path, svg_path], log):
            if Path(png_path).stat().st_size > 1000:
                return {"ok": True, "method": "rsvg-convert", "dpi": dpi}
    browser = _browser_path()
    if browser:
        # Derive the pixel size from the SVG viewBox so the screenshot matches the canvas.
        try:
            import re
            head = Path(svg_path).read_text(encoding="utf-8", errors="replace")[:2000]
            m = re.search(r'viewBox="0 0 ([0-9.]+) ([0-9.]+)"', head)
            w, h = (float(m.group(1)), float(m.group(2))) if m else (1200, 800)
        except Exception:
            w, h = 1200, 800
        if _chrome_png(browser, svg_path, png_path, log, int(w), int(h), scale=max(1, int(dpi / 96.0) or 1)):
            return {"ok": True, "method": "chromium-screenshot", "dpi": dpi}
    # Render from an already-exported PDF.
    pdf_path = Path(png_path).with_suffix(".pdf")
    if pdf_path.exists() and _which("pdftoppm"):
        prefix = str(Path(png_path).with_suffix(""))
        if _run(["pdftoppm", "-png", "-r", str(dpi), str(pdf_path), prefix], log):
            candidate = Path(prefix + "-1.png")
            if candidate.exists():
                shutil.move(str(candidate), png_path)
                if Path(png_path).stat().st_size > 1000:
                    return {"ok": True, "method": "pdftoppm", "dpi": dpi}
    return {"ok": False, "method": None, "error": "no PNG renderer available"}


def convert_office_to_pdf(src_path, pdf_path, log):
    """Convert PPTX/DOCX/XLSX to PDF with LibreOffice when available."""
    src_path, pdf_path = str(src_path), str(pdf_path)
    if not _which("soffice"):
        return {"ok": False, "method": None, "error": "LibreOffice (soffice) unavailable"}
    Path(pdf_path).parent.mkdir(parents=True, exist_ok=True)
    outdir = str(Path(pdf_path).parent)
    if _run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", outdir, src_path], log, timeout=180):
        candidate = Path(outdir) / (Path(src_path).stem + ".pdf")
        if candidate.exists():
            if str(candidate) != pdf_path:
                shutil.move(str(candidate), pdf_path)
            if Path(pdf_path).stat().st_size > 500:
                return {"ok": True, "method": "libreoffice"}
    return {"ok": False, "method": None, "error": "office→PDF conversion failed"}


def convert_pdf_to_svg(pdf_path, svg_path, log):
    """Convert a vector PDF to SVG when a Poppler/Inkscape/LO converter exists."""
    pdf_path, svg_path = str(pdf_path), str(svg_path)
    Path(svg_path).parent.mkdir(parents=True, exist_ok=True)
    if _which("pdftocairo"):
        if _run(["pdftocairo", "-svg", pdf_path, svg_path], log):
            if Path(svg_path).exists() and Path(svg_path).stat().st_size > 500:
                return {"ok": True, "method": "pdftocairo"}
    if _which("inkscape"):
        if _run(["inkscape", pdf_path, "--export-type=svg", "--export-filename=" + svg_path], log):
            if Path(svg_path).exists() and Path(svg_path).stat().st_size > 500:
                return {"ok": True, "method": "inkscape"}
    if _which("soffice"):
        outdir = str(Path(svg_path).parent)
        if _run(["soffice", "--headless", "--convert-to", "svg", "--outdir", outdir, pdf_path], log):
            candidate = Path(outdir) / (Path(pdf_path).stem + ".svg")
            if candidate.exists():
                if str(candidate) != svg_path:
                    shutil.move(str(candidate), svg_path)
                if Path(svg_path).stat().st_size > 500:
                    return {"ok": True, "method": "libreoffice"}
    return {"ok": False, "method": None, "error": "no PDF→SVG converter available"}


def inspect_pdf(pdf_path):
    info = {"path": str(pdf_path), "exists": Path(pdf_path).exists()}
    if not info["exists"]:
        return info
    info["bytes"] = Path(pdf_path).stat().st_size
    if _which("pdfinfo"):
        try:
            p = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True, timeout=30)
            for line in p.stdout.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    info[k.strip().lower().replace(" ", "_")] = v.strip()
        except Exception as exc:
            info["pdfinfo_error"] = str(exc)
    if _which("pdffonts"):
        try:
            p = subprocess.run(["pdffonts", str(pdf_path)], capture_output=True, text=True, timeout=30)
            info["fonts"] = p.stdout.strip().splitlines()[:30]
        except Exception as exc:
            info["pdffonts_error"] = str(exc)
    if _which("pdftotext"):
        try:
            p = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True, timeout=30)
            text = p.stdout.strip()
            info["extractable_text_chars"] = len(text)
            info["text_sample"] = text[:300]
        except Exception as exc:
            info["pdftotext_error"] = str(exc)
    return info

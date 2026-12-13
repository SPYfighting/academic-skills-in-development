#!/usr/bin/env python3
"""Independent, format-specific preflight probes for exported scientific artwork."""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import json
import math
import re
import shutil
import struct
import subprocess
from pathlib import Path


def _first(mapping, keys, default=None):
    for key in keys:
        if key in mapping and mapping[key] not in (None, ""):
            return mapping[key]
    return default


def requirement_view(raw):
    raw = raw if isinstance(raw, dict) else {}
    size = _first(raw, ("physical_size", "size_inches", "dimensions_inches", "size"), {}) or {}
    width = _first(raw, ("width_in", "width_inches", "width_mm", "width"))
    height = _first(raw, ("height_in", "height_inches", "height_mm", "height"))
    unit = None
    if isinstance(size, dict):
        unit = size.get("unit")
        if width is None:
            width = _first(size, ("width_in", "width_inches", "width_mm", "width"))
            height = _first(size, ("height_in", "height_inches", "height_mm", "height"))
    if width is not None and height is not None:
        if unit is None:
            if "width_mm" in raw or "height_mm" in raw:
                unit = "mm"
            elif "width_in" in raw or "height_in" in raw:
                unit = "in"
            else:
                raise ValueError("physical_size unit is required; supported units are mm and in")
        unit = str(unit).strip().lower()
        if unit not in {"mm", "in"}:
            raise ValueError("unsupported physical_size unit: " + str(unit))
        physical = {"width": float(width), "height": float(height), "unit": unit}
    else:
        physical = None
    return {
        "file_name": _first(raw, ("file_name", "filename", "output_file")),
        "format": _first(raw, ("format", "file_format")),
        "physical_size": physical,
        "dpi": _first(raw, ("dpi", "resolution_dpi", "resolution")),
        "color_mode": _first(raw, ("color_mode", "mode", "color_space", "colorspace")),
        "compression": _first(raw, ("compression", "tiff_compression", "pdf_compression")),
        "font_family": _first(raw, ("font_family", "font", "font_name")),
        "font_size": _first(raw, ("font_size", "font_size_pt")),
        "font_embedding": _first(raw, ("font_embedding", "embed_fonts", "embed_font")),
        "transparency": _first(raw, ("transparency", "transparent", "alpha")),
        "line_width": _first(raw, ("line_width", "linewidth")),
        "max_file_size": _first(raw, ("max_file_size_bytes", "max_size_bytes", "file_size_limit_bytes", "file_size_limit")),
        "bbox_inches": _first(raw, ("bbox_inches", "tight_bbox")),
        "require_render": _first(raw, ("require_render", "render_check", "verify_render"), False),
        "data_file": _first(raw, ("data_file", "raw_data_file", "source_data_file", "input_data_file")),
        "data_snapshot": _first(raw, ("data_snapshot", "raw_data_snapshot")),
        "editable_source": _first(raw, ("editable_source", "editable_source_file")),
        "derived_statistics": _first(raw, ("derived_statistics", "derived_statistics_file")),
    }


def _metric(name, required, measured, method, pass_value=None, notes=None):
    if pass_value is None:
        pass_value = required == measured
    item = {"name": name, "required": required, "measured": measured, "pass": bool(pass_value), "method": method}
    if notes:
        item["notes"] = notes
    return item


def _close(a, b, tolerance=0.02):
    try:
        return abs(float(a) - float(b)) <= tolerance
    except (TypeError, ValueError):
        return False


def _color_equal(required, measured):
    if required is None:
        return True
    aliases = {"rgb": "RGB", "rgba": "RGBA", "cmyk": "CMYK", "gray": "L", "grey": "L", "l": "L", "rgb24": "RGB"}
    left = aliases.get(str(required).lower(), str(required).upper())
    right = aliases.get(str(measured).lower(), str(measured).upper())
    return left == right


def _tool_versions():
    versions = {}
    try:
        import matplotlib
        versions["matplotlib"] = matplotlib.__version__
    except Exception:
        pass
    try:
        import PIL
        versions["pillow"] = PIL.__version__
    except Exception:
        pass
    try:
        import pdfplumber
        versions["pdfplumber"] = getattr(pdfplumber, "__version__", "unknown")
    except Exception:
        pass
    try:
        import pymupdf as fitz
        versions["pymupdf"] = getattr(fitz, "VersionBind", "unknown")
    except Exception:
        pass
    try:
        import fontTools
        versions["fonttools"] = getattr(fontTools, "__version__", "unknown")
    except Exception:
        pass
    return versions


def _render_tiff(path, out_dir, dpi=None):
    try:
        from PIL import Image, ImageStat
    except Exception as exc:
        return {"status": "unverified", "tool": None, "error": "Pillow unavailable: " + str(exc)}
    try:
        with Image.open(path) as image:
            image.load()
            extrema = image.convert("RGB").getextrema()
            nonblank = any(high > low for low, high in extrema)
            preview = Path(out_dir) / (Path(path).stem + "_preview.png")
            image.save(preview)
        return {"status": "passed" if nonblank else "failed", "tool": "Pillow", "nonblank": nonblank, "preview": str(preview)}
    except Exception as exc:
        return {"status": "failed", "tool": "Pillow", "error": str(exc)}


def _render_pdf(path, out_dir, dpi=None):
    try:
        import pymupdf as fitz
    except Exception as exc:
        return {"status": "unverified", "tool": None, "error": "PyMuPDF unavailable: " + str(exc)}
    try:
        document = fitz.open(path)
        if document.page_count == 0:
            return {"status": "failed", "tool": "PyMuPDF", "error": "PDF has no pages"}
        page = document[0]
        matrix = fitz.Matrix(2, 2)
        pixmap = page.get_pixmap(matrix=matrix, alpha=False)
        preview = Path(out_dir) / (Path(path).stem + "_preview.png")
        pixmap.save(str(preview))
        samples = pixmap.samples
        nonblank = len(set(samples)) > 1
        document.close()
        return {"status": "passed" if nonblank else "failed", "tool": "PyMuPDF", "nonblank": nonblank, "preview": str(preview)}
    except Exception as exc:
        return {"status": "failed", "tool": "PyMuPDF", "error": str(exc)}


def _render_eps(path, out_dir, dpi=None):
    executable = shutil.which("gs")
    if not executable:
        return {"status": "unverified", "tool": None, "error": "Ghostscript unavailable"}
    try:
        preview = Path(out_dir) / (Path(path).stem + "_preview.png")
        resolution = int(dpi or 150)
        proc = subprocess.run([executable, "-dSAFER", "-dBATCH", "-dNOPAUSE", "-sDEVICE=png16m",
                               f"-r{resolution}", f"-sOutputFile={preview}", str(path)],
                              text=True, capture_output=True, timeout=120)
        if proc.returncode != 0 or not preview.is_file():
            return {"status": "failed", "tool": "Ghostscript", "error": proc.stderr[-1000:]}
        return {"status": "passed", "tool": "Ghostscript", "preview": str(preview)}
    except Exception as exc:
        return {"status": "failed", "tool": "Ghostscript", "error": str(exc)}


def inspect_tiff(path, req):
    try:
        from PIL import Image
    except Exception as exc:
        return [], {"status": "unverified", "error": "Pillow unavailable: " + str(exc)}, ["TIFF inspector requires Pillow"]
    metrics, limitations = [], []
    with Image.open(path) as image:
        image.load()
        measured_format = image.format
        metrics.append(_metric("format", "TIFF", measured_format, "Pillow Image.format"))
        metrics.append(_metric("file_size", req.get("max_file_size"), path.stat().st_size,
                               "Path.stat", path.stat().st_size <= int(req["max_file_size"]) if req.get("max_file_size") else True))
        dpi = image.info.get("dpi")
        if req.get("dpi") is not None:
            measured_dpi = [float(dpi[0]), float(dpi[1])] if dpi else None
            passed = bool(measured_dpi) and all(_close(value, float(req["dpi"]), 0.1) for value in measured_dpi)
            metrics.append(_metric("dpi", float(req["dpi"]), measured_dpi, "Pillow TIFF dpi tag", passed))
        if req.get("physical_size") is not None:
            physical = req["physical_size"]
            if not dpi:
                measured_size = None
                passed = False
            else:
                width, height = image.size[0] / float(dpi[0]), image.size[1] / float(dpi[1])
                if physical.get("unit") == "mm":
                    width, height = width * 25.4, height * 25.4
                measured_size = {"width": round(width, 4), "height": round(height, 4), "unit": physical.get("unit", "in")}
                passed = _close(width, physical["width"]) and _close(height, physical["height"])
            metrics.append(_metric("physical_size", physical, measured_size, "pixels / TIFF dpi", passed))
        if req.get("color_mode") is not None:
            metrics.append(_metric("color_mode", req["color_mode"], image.mode, "Pillow Image.mode", _color_equal(req["color_mode"], image.mode)))
        if req.get("compression") is not None:
            compression = image.tag_v2.get(259) if hasattr(image, "tag_v2") else None
            compression_names = {1: "raw", 2: "ccittrle", 3: "ccittfax3", 4: "ccittfax4", 5: "lzw",
                                 6: "jpeg", 7: "jpeg", 8: "deflate", 32773: "packbits", 32946: "deflate"}
            measured = compression_names.get(compression, str(compression))
            required = str(req["compression"]).lower().replace("tiff_", "")
            metrics.append(_metric("compression", req["compression"], measured, "Pillow TIFF Compression tag",
                                   required == str(measured).lower()))
        if req.get("transparency") is not None:
            has_alpha = "A" in image.getbands() or "transparency" in image.info
            metrics.append(_metric("transparency", bool(req["transparency"]), has_alpha, "Pillow bands/transparency info", has_alpha == bool(req["transparency"])))
        if req.get("font_embedding") is not None:
            required = bool(req["font_embedding"])
            metrics.append(_metric("font_embedding", req["font_embedding"], "not_applicable", "format capability", not required,
                                   "TIFF has no font object; false is satisfied as not_applicable"))
    render = _render_tiff(path, path.parent, req.get("dpi")) if req.get("require_render") else {"status": "not_required"}
    return metrics, render, limitations


def _pdf_page_box(data):
    match = re.search(rb"/MediaBox\s*\[\s*([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s*\]", data)
    if not match:
        return None
    x0, y0, x1, y1 = map(float, match.groups())
    return {"width": abs(x1 - x0), "height": abs(y1 - y0), "unit": "pt"}


def inspect_pdf(path, req):
    data = path.read_bytes()
    metrics, limitations = [], []
    is_pdf = data.startswith(b"%PDF-")
    metrics.append(_metric("format", "PDF", "PDF" if is_pdf else Path(path).suffix.lstrip(".").upper(), "PDF header", is_pdf))
    metrics.append(_metric("file_size", req.get("max_file_size"), len(data), "Path.stat",
                           len(data) <= int(req["max_file_size"]) if req.get("max_file_size") else True))
    box = _pdf_page_box(data)
    if req.get("physical_size") is not None:
        physical = req["physical_size"]
        if box is None:
            measured, passed = None, False
        else:
            width, height = box["width"] / 72.0, box["height"] / 72.0
            if physical.get("unit") == "mm":
                width, height = width * 25.4, height * 25.4
            measured = {"width": round(width, 4), "height": round(height, 4), "unit": physical.get("unit", "in")}
            passed = _close(width, physical["width"]) and _close(height, physical["height"])
        metrics.append(_metric("physical_size", physical, measured, "PDF MediaBox", passed))
    if req.get("color_mode") is not None:
        colors = [name for name in (b"/DeviceRGB", b"/DeviceCMYK", b"/DeviceGray") if name in data]
        if not colors:
            try:
                import pymupdf
                document = pymupdf.open(path)
                stream_data = b"\n".join(document.xref_stream(x) for x in range(1, document.xref_length()) if document.xref_is_stream(x))
                document.close()
                colors = [name for name in (b"/DeviceRGB", b"/DeviceCMYK", b"/DeviceGray") if name in stream_data]
            except Exception:
                pass
        measured = colors[0].decode().replace("/Device", "") if colors else "unknown"
        metrics.append(_metric("color_mode", req["color_mode"], measured, "PDF color-space operators", _color_equal(req["color_mode"], measured)))
    if req.get("compression") is not None:
        filters = sorted(set(re.findall(rb"/Filter\s*/([A-Za-z0-9]+)", data)))
        measured = [item.decode() for item in filters]
        metrics.append(_metric("compression", req["compression"], measured, "PDF Filter entries",
                               str(req["compression"]).lower() in {item.lower() for item in measured}))
    if req.get("transparency") is not None:
        alpha_values = [float(value) for value in re.findall(rb"/(?:ca|CA)\s+([0-9.]+)", data)]
        has_transparency = bool(alpha_values) and any(value < 1.0 for value in alpha_values)
        metrics.append(_metric("transparency", bool(req["transparency"]), has_transparency, "PDF ExtGState alpha values", has_transparency == bool(req["transparency"])))
    if req.get("font_embedding") is not None:
        embedded = any(token in data for token in (b"/FontFile", b"/FontFile2", b"/FontFile3"))
        metrics.append(_metric("font_embedding", bool(req["font_embedding"]), embedded, "PDF FontFile entries", embedded == bool(req["font_embedding"])))
    if req.get("font_family") is not None:
        fonts = sorted(set(re.findall(rb"/BaseFont\s*/([A-Za-z0-9+_,-]+)", data)))
        measured = [item.decode() for item in fonts]
        normalize = lambda value: re.sub(r"[^a-z0-9]", "", str(value).lower().split("+")[-1])
        metrics.append(_metric("font_family", req["font_family"], measured, "PDF BaseFont entries",
                               any(normalize(req["font_family"]) in normalize(item) for item in measured)))
    vector_info = {"image_xobjects": data.count(b"/Subtype /Image")}
    try:
        import pymupdf as fitz
        document = fitz.open(path)
        page = document[0]
        vector_info["drawings"] = len(page.get_drawings())
        vector_info["images"] = len(page.get_images(full=True))
        widths = [float(drawing.get("width", 0)) for drawing in page.get_drawings() if drawing.get("width") is not None]
        vector_info["line_widths"] = widths
        document.close()
    except Exception:
        pass
    if req.get("line_width") is not None:
        widths = vector_info.get("line_widths", [])
        counts = {}
        for value in widths:
            key = round(float(value), 4)
            counts[key] = counts.get(key, 0) + 1
        measured = [{"width": width, "count": count} for width, count in sorted(counts.items())] or None
        modal = max(counts, key=counts.get) if counts else None
        passed = modal is not None and _close(modal, float(req["line_width"]), 0.05)
        metrics.append(_metric("line_width", float(req["line_width"]), measured, "PyMuPDF modal drawing width", passed,
                               "Modal vector width is compared; minor UI/axis accents may differ."))
    render = _render_pdf(path, path.parent, req.get("dpi")) if req.get("require_render") else {"status": "not_required"}
    if req.get("require_render") and render.get("status") == "unverified":
        limitations.append(render.get("error", "PDF renderer unavailable"))
    return metrics, render, limitations


def inspect_eps(path, req):
    data = path.read_bytes()
    text = data.decode("latin-1", errors="replace")
    metrics, limitations = [], []
    is_eps = text.lstrip().startswith("%!PS-Adobe")
    metrics.append(_metric("format", "EPS", "EPS" if is_eps else Path(path).suffix.lstrip(".").upper(), "EPS header", is_eps))
    metrics.append(_metric("file_size", req.get("max_file_size"), len(data), "Path.stat",
                           len(data) <= int(req["max_file_size"]) if req.get("max_file_size") else True))
    bbox = re.search(r"%%BoundingBox:\s*([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)\s+([0-9.+-]+)", text)
    if req.get("physical_size") is not None:
        physical = req["physical_size"]
        if not bbox:
            measured, passed = None, False
        else:
            x0, y0, x1, y1 = map(float, bbox.groups())
            width, height = abs(x1 - x0) / 72.0, abs(y1 - y0) / 72.0
            if physical.get("unit") == "mm":
                width, height = width * 25.4, height * 25.4
            measured = {"width": round(width, 4), "height": round(height, 4), "unit": physical.get("unit", "in")}
            passed = _close(width, physical["width"]) and _close(height, physical["height"])
        metrics.append(_metric("physical_size", physical, measured, "EPS %%BoundingBox", passed))
    if req.get("color_mode") is not None:
        colors = [name for name, token in (("RGB", "setrgbcolor"), ("CMYK", "setcmykcolor"), ("Gray", "setgray")) if token in text]
        measured = colors[0] if colors else "unknown"
        metrics.append(_metric("color_mode", req["color_mode"], measured, "EPS color operators", _color_equal(req["color_mode"], measured)))
    if req.get("compression") is not None:
        measured = "ASCII85" if "ASCII85" in text else ("binary" if "\x80" in text else "ascii")
        metrics.append(_metric("compression", req["compression"], measured, "EPS encoding markers",
                               str(req["compression"]).lower() == measured.lower()))
    if req.get("transparency") is not None:
        metrics.append(_metric("transparency", bool(req["transparency"]), False, "EPS has no native alpha", not bool(req["transparency"]),
                               "Transparency must be flattened before EPS export"))
    if req.get("font_embedding") is not None:
        embedded = "%%!PS-TrueTypeFont" in text or "/FontType 42" in text or "/FontType 1" in text
        metrics.append(_metric("font_embedding", bool(req["font_embedding"]), embedded, "EPS embedded font program", embedded == bool(req["font_embedding"])))
    if req.get("font_family") is not None:
        fonts = sorted(set(re.findall(r"/(?:FullName|FamilyName)\s*\(([^)]+)\)", text)))
        metrics.append(_metric("font_family", req["font_family"], fonts, "EPS font name records",
                               any(str(req["font_family"]).lower() in item.lower() for item in fonts)))
    if req.get("line_width") is not None:
        widths = [float(item) for item in re.findall(r"([0-9.]+)\s+setlinewidth|([0-9.]+)\s+w\b", text) for item in item if item]
        metrics.append(_metric("line_width", float(req["line_width"]), widths or None, "EPS line-width operators",
                               bool(widths) and all(_close(value, float(req["line_width"]), 0.05) for value in widths)))
    render = _render_eps(path, path.parent, req.get("dpi")) if req.get("require_render") else {"status": "not_required"}
    if req.get("require_render") and render.get("status") == "unverified":
        limitations.append(render.get("error", "EPS renderer unavailable"))
    return metrics, render, limitations


def run_preflight(path, raw_requirements):
    path = Path(path)
    req = requirement_view(raw_requirements)
    suffix = path.suffix.lower()
    if suffix in {".tif", ".tiff"}:
        metrics, render, limitations = inspect_tiff(path, req)
    elif suffix == ".pdf":
        metrics, render, limitations = inspect_pdf(path, req)
    elif suffix == ".eps":
        metrics, render, limitations = inspect_eps(path, req)
    else:
        return {"file": path.name, "all_pass": False, "metrics": [
            _metric("format", req.get("format") or "TIFF/PDF/EPS", suffix.lstrip(".").upper(), "extension", False)
        ], "render": {"status": "not_run"}, "tools": _tool_versions(), "limitations": ["Unsupported output format"]}
    if req.get("require_render"):
        metrics.append(_metric("render", True, render.get("status"), render.get("tool") or "unavailable", render.get("status") == "passed"))
    if req.get("format"):
        for item in metrics:
            if item.get("name") == "format":
                item["required"] = req["format"]
                break
    return {"file": path.name, "all_pass": all(item["pass"] for item in metrics), "metrics": metrics,
            "render": render, "tools": _tool_versions(), "limitations": limitations}


def _shared_smoke():
    """Exercise lineage/result helpers with real temporary text files, not artwork."""
    import hashlib
    import tempfile
    from contract import required_result_fields
    from lineage import collect_artifacts, result_payload, sha256_file, write_run_manifest

    checks = []
    with tempfile.TemporaryDirectory(prefix="artwork-preflight-smoke-") as temporary:
        root = Path(temporary)
        requirements = root / "requirements.json"
        plotting = root / "plotting.py"
        requirements.write_text('{"case_id":"smoke"}\n', encoding="utf-8")
        plotting.write_text("def make_figure():\n    raise NotImplementedError\n", encoding="utf-8")
        digest_file = root / "known.txt"
        digest_file.write_bytes(b"abc")
        checks.append({"name": "sha256_known_answer",
                       "pass": sha256_file(digest_file) == hashlib.sha256(b"abc").hexdigest()})
        parsed = requirement_view({"data_file": "raw.csv", "editable_source": "figure.svg",
                                   "derived_statistics": "statistics.csv"})
        checks.append({"name": "lineage_requirement_fields",
                       "pass": (parsed["data_file"], parsed["editable_source"], parsed["derived_statistics"])
                       == ("raw.csv", "figure.svg", "statistics.csv")})
        contract = {"output_contract": {"required_result_fields": ["case_id", "artifacts", "lineage"]}}
        checks.append({"name": "dynamic_contract_fields",
                       "pass": required_result_fields(contract["output_contract"])
                       == ["case_id", "artifacts", "lineage"]})

        output = root / "output"
        output.mkdir()
        (output / "artwork.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><text>x</text></svg>\n', encoding="utf-8")
        write_run_manifest(output, requirements, plotting, None, None,
                           "artwork.svg", None, "artwork.svg")
        preflight_data = {"file": "artwork.svg", "all_pass": True, "metrics": [], "limitations": []}
        (output / "preflight.json").write_text(json.dumps(preflight_data) + "\n", encoding="utf-8")
        result = result_payload("smoke", output, preflight_data)
        target = next(item for item in result["artifacts"] if item["role"] == "requested_export")
        checks.append({"name": "real_artifact_hash_in_result",
                       "pass": target["sha256"] == sha256_file(output / target["path"])
                       and result["status"] == "success"})
        before = target["sha256"]
        with (output / "artwork.svg").open("a", encoding="utf-8") as handle:
            handle.write("<!-- changed -->\n")
        after = next(item for item in collect_artifacts(output) if item["path"] == "artwork.svg")["sha256"]
        checks.append({"name": "hash_detects_changed_bytes", "pass": before != after})
    return checks


def main(argv=None):
    import argparse
    from package_qa import audit

    parser = argparse.ArgumentParser(description="Shared package audit and lineage/result smoke checks")
    parser.add_argument("--package", required=True)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--report", "--output", dest="report")
    args = parser.parse_args(argv)
    package = audit(args.package)
    smoke = _shared_smoke() if args.smoke else []
    errors = list(package["errors"])
    errors.extend("smoke failed: " + item["name"] for item in smoke if not item["pass"])
    report = {"ok": not errors, "package": package,
              "smoke": {"passed": sum(bool(item["pass"]) for item in smoke),
                        "total": len(smoke), "checks": smoke},
              "errors": errors, "official_score": False,
              "scope": "package and helper smoke only; full artwork generation is tested separately"}
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(text, encoding="utf-8")
    print(text, end="")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

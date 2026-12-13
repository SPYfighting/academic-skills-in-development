#!/usr/bin/env python3
"""Export a supplied matplotlib figure and independently preflight the real file."""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import shutil
import sys
from pathlib import Path, PurePosixPath

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
from lineage import result_payload, resolve_input_file, write_run_manifest
from preflight import requirement_view, run_preflight


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def safe_output_path(output_dir, file_name):
    if not isinstance(file_name, str) or not file_name.strip():
        raise ValueError("file_name must be a non-empty relative path")
    normalized = file_name.strip().replace("\\", "/")
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        raise ValueError("unsafe file_name: " + file_name)
    root = Path(output_dir).resolve()
    candidate = root.joinpath(*pure.parts)
    current = root
    for part in pure.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("file_name must not traverse a symlink: " + file_name)
    resolved = candidate.resolve()
    if resolved != root and root not in resolved.parents:
        raise ValueError("file_name escapes output directory: " + file_name)
    return candidate


def declared_format_matches(req):
    declared = req.get("format")
    if not declared:
        return True
    suffix = PurePosixPath(str(req.get("file_name", ""))).suffix.lower()
    expected = {".tif": "TIFF", ".tiff": "TIFF", ".pdf": "PDF", ".eps": "EPS"}.get(suffix)
    return expected is not None and str(declared).strip().upper() == expected


def write_failure(output_dir, raw, req, exc):
    error = f"{type(exc).__name__}: {exc}"
    metrics = []
    if req.get("format"):
        suffix = PurePosixPath(str(req.get("file_name", ""))).suffix.lower().lstrip(".").upper()
        metrics.append({"name": "format", "required": req["format"], "measured": suffix or None,
                        "pass": False, "method": "declared format vs file_name suffix"})
    preflight = {"file": req.get("file_name"), "all_pass": False, "metrics": metrics,
                 "render": {"status": "not_run"}, "tools": {}, "limitations": [error], "errors": [error]}
    result = {"case_id": str(raw.get("case_id", raw.get("caseId", "unknown-case"))), "status": "failed",
              "output_file": req.get("file_name"), "outputs": [], "preflight": "preflight.json",
              "all_pass": False, "limitations": [error], "errors": [error]}
    write_json(output_dir / "preflight.json", preflight)
    write_json(output_dir / "result.json", result)


def load_plotting_module(path):
    path = Path(path).resolve()
    spec = importlib.util.spec_from_file_location("case_plotting_script", path)
    if spec is None or spec.loader is None:
        raise ValueError("cannot load plotting script: " + str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def configure_figure(figure, req):
    import matplotlib
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from matplotlib.text import Text

    if req.get("physical_size"):
        size = req["physical_size"]
        width, height = float(size["width"]), float(size["height"])
        if size.get("unit") == "mm":
            width, height = width / 25.4, height / 25.4
        figure.set_size_inches(width, height, forward=True)
    if req.get("dpi") is not None:
        figure.set_dpi(float(req["dpi"]))
    if req.get("font_family"):
        matplotlib.rcParams["font.family"] = str(req["font_family"])
    if req.get("font_size") is not None:
        for text in figure.findobj(match=Text):
            text.set_fontsize(float(req["font_size"]))
    if req.get("line_width") is not None:
        matplotlib.rcParams["lines.linewidth"] = float(req["line_width"])
        matplotlib.rcParams["patch.linewidth"] = float(req["line_width"])
        matplotlib.rcParams["xtick.major.width"] = float(req["line_width"])
        matplotlib.rcParams["ytick.major.width"] = float(req["line_width"])
        matplotlib.rcParams["xtick.minor.width"] = float(req["line_width"])
        matplotlib.rcParams["ytick.minor.width"] = float(req["line_width"])
        matplotlib.rcParams["grid.linewidth"] = float(req["line_width"])
        matplotlib.rcParams["lines.markeredgewidth"] = float(req["line_width"])
        figure.canvas.draw()
        for line in figure.findobj(match=Line2D):
            line.set_linewidth(float(req["line_width"]))
        for patch in figure.findobj(match=Patch):
            patch.set_linewidth(float(req["line_width"]))
    if req.get("font_embedding"):
        matplotlib.rcParams["pdf.fonttype"] = 42
        matplotlib.rcParams["ps.fonttype"] = 42


def export_editable_svg(figure, output_path):
    """Save the same Figure as text-preserving, independently editable SVG."""
    import matplotlib

    output_path = Path(output_path)
    if output_path.suffix.lower() != ".svg":
        raise ValueError("editable_source must use the .svg extension")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    previous = matplotlib.rcParams["svg.fonttype"]
    try:
        matplotlib.rcParams["svg.fonttype"] = "none"
        figure.savefig(output_path, format="svg", metadata={"Date": None})
    finally:
        matplotlib.rcParams["svg.fonttype"] = previous


def export_derived_statistics(figure, output_path):
    """Persist statistics supplied by the plotting script, never recompute them here."""
    rows = getattr(figure, "derived_statistics", None)
    if rows is None:
        return False
    if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
        raise ValueError("figure.derived_statistics must be a non-empty list of dictionaries")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    if any(list(row) != fields for row in rows):
        raise ValueError("derived_statistics rows must have identical columns")
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return True


def export_figure(figure, output_path, req, raw):
    import matplotlib

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    suffix = output_path.suffix.lower()
    output_format = {".tif": "tiff", ".tiff": "tiff", ".pdf": "pdf", ".eps": "eps"}.get(suffix)
    if output_format is None:
        raise ValueError("output file must be TIFF, PDF, or EPS")
    kwargs = {"format": output_format, "dpi": float(req["dpi"]) if req.get("dpi") is not None else "figure"}
    if req.get("bbox_inches") is not None:
        kwargs["bbox_inches"] = req["bbox_inches"]
    if req.get("transparency") is not None:
        kwargs["transparent"] = bool(req["transparency"])
    if output_format == "tiff" and req.get("compression"):
        compression = str(req["compression"])
        compression = {"lzw": "tiff_lzw", "zip": "tiff_adobe_deflate", "deflate": "tiff_adobe_deflate"}.get(compression.lower(), compression)
        kwargs["pil_kwargs"] = {"compression": compression}
    if output_format == "eps" and req.get("transparency"):
        kwargs["transparent"] = False
    figure.savefig(output_path, **kwargs)
    if output_format == "tiff" and (req.get("color_mode") or req.get("transparency") is False):
        from PIL import Image
        target_mode = {"rgb": "RGB", "rgba": "RGBA", "cmyk": "CMYK", "gray": "L", "grey": "L", "l": "L"}.get(str(req.get("color_mode", "")).lower())
        if target_mode is None and req.get("transparency") is False:
            target_mode = "RGB"
        if target_mode:
            with Image.open(output_path) as image:
                converted = image.convert(target_mode)
                save_kwargs = {"dpi": image.info.get("dpi", (float(req["dpi"] or 300),) * 2)}
                compression = req.get("compression")
                if compression:
                    compression = {"lzw": "tiff_lzw", "zip": "tiff_adobe_deflate", "deflate": "tiff_adobe_deflate"}.get(str(compression).lower(), str(compression))
                    save_kwargs["compression"] = compression
                converted.save(output_path, **save_kwargs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requirements")
    parser.add_argument("plotting_script")
    parser.add_argument("output_dir")
    args = parser.parse_args(argv)
    raw = json.loads(Path(args.requirements).read_text(encoding="utf-8"))
    req = requirement_view(raw)
    if not req.get("file_name"):
        print(json.dumps({"ok": False, "error": "requirements must contain file_name"}, ensure_ascii=False, indent=2))
        return 1
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = safe_output_path(output_dir, req["file_name"])
    try:
        import matplotlib
        matplotlib.use("Agg")
        module = load_plotting_module(args.plotting_script)
        if not hasattr(module, "make_figure"):
            raise ValueError("plotting script must define make_figure()")
        figure = module.make_figure()
        configure_figure(figure, req)

        # A declared raw-data input is hashed and copied byte-for-byte before export.
        raw_data = resolve_input_file(args.requirements, req.get("data_file"))
        raw_snapshot = None
        if raw_data is not None:
            suffix = raw_data.suffix.lower() or ".csv"
            raw_snapshot = req.get("data_snapshot") or ("source_data" + suffix)
            snapshot_path = safe_output_path(output_dir, raw_snapshot)
            snapshot_path.parent.mkdir(parents=True, exist_ok=True)
            if raw_data != snapshot_path.resolve():
                shutil.copyfile(raw_data, snapshot_path)

        # Both editable source and delivery export come from this exact Figure object.
        editable_source = req.get("editable_source") or (output_path.stem + ".source.svg")
        editable_path = safe_output_path(output_dir, editable_source)
        export_editable_svg(figure, editable_path)
        derived_statistics = req.get("derived_statistics") or "derived_statistics.csv"
        derived_path = safe_output_path(output_dir, derived_statistics)
        if not export_derived_statistics(figure, derived_path):
            derived_statistics = None
        export_figure(figure, output_path, req, raw)
        write_run_manifest(output_dir, args.requirements, args.plotting_script, raw_data,
                           raw_snapshot, editable_source, derived_statistics, req["file_name"])
        preflight = run_preflight(output_path, raw)
        write_json(output_dir / "preflight.json", preflight)
        result = result_payload(raw.get("case_id", raw.get("caseId", "unknown-case")),
                                output_dir, preflight)
        write_json(output_dir / "result.json", result)
        print(json.dumps({"ok": True, "output": str(output_path), "all_pass": preflight["all_pass"],
                          "failed_metrics": [item["name"] for item in preflight["metrics"] if not item["pass"]]},
                         ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        error_result = {"case_id": str(raw.get("case_id", raw.get("caseId", "unknown-case"))),
                        "status": "failed", "output_file": req.get("file_name"),
                        "error": str(exc), "limitations": [str(exc)]}
        write_json(output_dir / "result.json", error_result)
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    finally:
        try:
            import matplotlib.pyplot as plt
            plt.close("all")
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())

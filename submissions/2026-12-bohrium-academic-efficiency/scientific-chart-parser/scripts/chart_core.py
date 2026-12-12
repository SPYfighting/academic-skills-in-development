"""Deterministic, standard-library chart calibration and extraction helpers.

This module intentionally has no network or model dependency.  It can read
8-bit PNG files without Pillow and writes editable SVG plus PNG overlays at
runtime.  Unknown image formats are reported as partial results by run.py.
"""
from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ChartError(ValueError):
    pass


def _paeth(a, b, c):
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def read_png(path):
    data = Path(path).read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        raise ChartError("not a PNG file")
    pos = 8
    width = height = None
    bit_depth = color_type = interlace = None
    idat = []
    while pos < len(data):
        if pos + 12 > len(data):
            raise ChartError("truncated PNG chunk")
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        kind = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(">IIBBBBB", payload)
        elif kind == b"IDAT":
            idat.append(payload)
        elif kind == b"IEND":
            break
    if width is None or height is None:
        raise ChartError("PNG missing IHDR")
    if bit_depth != 8 or interlace != 0:
        raise ChartError("only non-interlaced 8-bit PNG is supported by the stdlib fallback")
    channels = {0: 1, 2: 3, 4: 2, 6: 4}.get(color_type)
    if channels is None:
        raise ChartError("unsupported PNG color type")
    raw = zlib.decompress(b"".join(idat))
    stride = width * channels
    rows = []
    previous = bytearray(stride)
    offset = 0
    for _ in range(height):
        if offset + 1 + stride > len(raw):
            raise ChartError("truncated PNG pixel data")
        filter_type = raw[offset]
        offset += 1
        row = bytearray(raw[offset:offset + stride])
        offset += stride
        for i in range(stride):
            left = row[i - channels] if i >= channels else 0
            up = previous[i]
            upper_left = previous[i - channels] if i >= channels else 0
            if filter_type == 1:
                row[i] = (row[i] + left) & 255
            elif filter_type == 2:
                row[i] = (row[i] + up) & 255
            elif filter_type == 3:
                row[i] = (row[i] + ((left + up) // 2)) & 255
            elif filter_type == 4:
                row[i] = (row[i] + _paeth(left, up, upper_left)) & 255
            elif filter_type != 0:
                raise ChartError("unsupported PNG filter")
        rows.append(row)
        previous = row
    rgb = bytearray(width * height * 3)
    out = 0
    for row in rows:
        for x in range(width):
            i = x * channels
            if color_type == 0:
                g = row[i]
                r = g
                b = g
            elif color_type == 2:
                r, g, b = row[i], row[i + 1], row[i + 2]
            elif color_type == 4:
                g = row[i]
                r = g
                b = g
            else:
                r, g, b, a = row[i], row[i + 1], row[i + 2], row[i + 3]
                r = (r * a + 255 * (255 - a)) // 255
                g = (g * a + 255 * (255 - a)) // 255
                b = (b * a + 255 * (255 - a)) // 255
            rgb[out] = r
            rgb[out + 1] = g
            rgb[out + 2] = b
            out += 3
    return width, height, rgb


def _chunk(kind, payload):
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xffffffff)


def write_png(path, width, height, rgb):
    if len(rgb) != width * height * 3:
        raise ChartError("RGB buffer size mismatch")
    rows = bytearray()
    stride = width * 3
    for y in range(height):
        rows.append(0)
        rows.extend(rgb[y * stride:(y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    data = PNG_SIGNATURE + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + _chunk(b"IEND", b"")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(data)


def load_image(path):
    try:
        from PIL import Image
    except Exception:
        Image = None
    if Image is not None:
        with Image.open(path) as im:
            im = im.convert("RGB")
            return im.width, im.height, bytearray(im.tobytes())
    return read_png(path)


def parse_color(value):
    if not isinstance(value, str):
        raise ChartError("color must be a hex string")
    value = value.strip()
    if value.startswith("#"):
        value = value[1:]
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ChartError("color must be #rrggbb")
    try:
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError as exc:
        raise ChartError("invalid hex color") from exc


def color_distance(rgb, offset, color):
    dr = rgb[offset] - color[0]
    dg = rgb[offset + 1] - color[1]
    db = rgb[offset + 2] - color[2]
    return math.sqrt(dr * dr + dg * dg + db * db)


def draw_line(rgb, width, height, x0, y0, x1, y1, color, thickness=1):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx = abs(x1 - x0)
    sx = 1 if x0 < x1 else -1
    dy = -abs(y1 - y0)
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        for oy in range(-(thickness // 2), thickness // 2 + 1):
            for ox in range(-(thickness // 2), thickness // 2 + 1):
                x, y = x0 + ox, y0 + oy
                if 0 <= x < width and 0 <= y < height:
                    i = (y * width + x) * 3
                    rgb[i:i + 3] = bytes(color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def draw_rect(rgb, width, height, box, color, thickness=1):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    draw_line(rgb, width, height, x0, y0, x1, y0, color, thickness)
    draw_line(rgb, width, height, x1, y0, x1, y1, color, thickness)
    draw_line(rgb, width, height, x1, y1, x0, y1, color, thickness)
    draw_line(rgb, width, height, x0, y1, x0, y0, color, thickness)


def draw_circle(rgb, width, height, cx, cy, radius, color):
    cx, cy, radius = int(round(cx)), int(round(cy)), int(round(radius))
    for y in range(cy - radius, cy + radius + 1):
        for x in range(cx - radius, cx + radius + 1):
            if (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2 and 0 <= x < width and 0 <= y < height:
                i = (y * width + x) * 3
                rgb[i:i + 3] = bytes(color)


class AxisCalibration:
    def __init__(self, spec, axis_name, width=None, height=None):
        if not isinstance(spec, dict):
            raise ChartError("%s axis specification is missing" % axis_name)
        self.axis_name = axis_name
        self.label = spec.get("label", "")
        self.unit = spec.get("unit", "")
        self.scale = spec.get("scale", "linear")
        if self.scale not in ("linear", "log"):
            raise ChartError("%s axis scale must be linear or log" % axis_name)
        points = spec.get("points", [])
        if len(points) < 2:
            raise ChartError("%s axis needs at least two calibration points" % axis_name)
        pixels = []
        values = []
        for point in points:
            pixel = point.get("pixel")
            if isinstance(pixel, (list, tuple)):
                if len(pixel) != 2:
                    raise ChartError("%s axis calibration pixel must have two coordinates" % axis_name)
                px, py = float(pixel[0]), float(pixel[1])
                pixel = px if axis_name == "x" else py
                if width is not None and not (0 <= px < width):
                    raise ChartError("%s axis calibration x pixel is outside the image" % axis_name)
                if height is not None and not (0 <= py < height):
                    raise ChartError("%s axis calibration y pixel is outside the image" % axis_name)
            else:
                try:
                    pixel = float(pixel)
                except (TypeError, ValueError) as exc:
                    raise ChartError("%s axis calibration point is invalid" % axis_name) from exc
                limit = width if axis_name == "x" else height
                if limit is not None and not (0 <= pixel < limit):
                    raise ChartError("%s axis calibration pixel is outside the image" % axis_name)
            try:
                pixels.append(float(pixel))
                values.append(float(point.get("value")))
            except (TypeError, ValueError) as exc:
                raise ChartError("%s axis calibration point is invalid" % axis_name) from exc
        if self.scale == "log" and any(v <= 0 for v in values):
            raise ChartError("%s log axis values must be positive" % axis_name)
        transformed = [math.log10(v) for v in values] if self.scale == "log" else values
        mean_x = sum(pixels) / len(pixels)
        mean_y = sum(transformed) / len(transformed)
        denom = sum((p - mean_x) ** 2 for p in pixels)
        if denom == 0:
            raise ChartError("%s axis calibration pixels are not distinct" % axis_name)
        self.slope = sum((p - mean_x) * (v - mean_y) for p, v in zip(pixels, transformed)) / denom
        if abs(self.slope) < 1e-12:
            raise ChartError("%s axis calibration is degenerate" % axis_name)
        self.intercept = mean_y - self.slope * mean_x
        self.points = [{"pixel": p, "value": v} for p, v in zip(pixels, values)]
        self.residuals = [v - (self.slope * p + self.intercept) for p, v in zip(pixels, transformed)]
        self.max_residual = max(abs(r) for r in self.residuals)
        self.precision = spec.get("precision")

    def to_data(self, pixel):
        value = self.slope * float(pixel) + self.intercept
        return 10 ** value if self.scale == "log" else value

    def to_pixel(self, value):
        value = float(value)
        if self.scale == "log":
            if value <= 0:
                raise ChartError("log axis data values must be positive")
            value = math.log10(value)
        return (value - self.intercept) / self.slope

    def as_dict(self):
        return {
            "axis": self.axis_name,
            "label": self.label,
            "unit": self.unit,
            "scale": self.scale,
            "slope": self.slope,
            "intercept": self.intercept,
            "max_residual": self.max_residual,
            "residual_units": "log10" if self.scale == "log" else "data",
            "points": self.points,
        }


def _roi(series, width, height):
    roi = series.get("roi", [0, 0, width - 1, height - 1])
    if len(roi) != 4:
        raise ChartError("roi must have four values")
    x0, y0, x1, y1 = [int(round(v)) for v in roi]
    x0, x1 = sorted((max(0, x0), min(width - 1, x1)))
    y0, y1 = sorted((max(0, y0), min(height - 1, y1)))
    if x0 > x1 or y0 > y1:
        raise ChartError("empty roi")
    return [x0, y0, x1, y1]


def extract_xy(chart, width, height, rgb):
    xcal = AxisCalibration(chart.get("x_axis"), "x", width, height)
    ycal = AxisCalibration(chart.get("y_axis"), "y", width, height)
    chart_id = chart.get("id", "chart")
    evidence = chart.get("evidence", {})
    points = []
    series_summaries = []
    for series in chart.get("series", []):
        color = parse_color(series.get("color", "#0000ff"))
        tolerance = float(series.get("tolerance", 100))
        roi = _roi(series, width, height)
        step = max(1, int(series.get("sample_step", 2)))
        if series.get("x_values"):
            sample_x = [xcal.to_pixel(v) for v in series["x_values"]]
        else:
            sample_x = list(range(roi[0], roi[2] + 1, step))
        previous_y = None
        ambiguous = 0
        ambiguous_details = []
        for x in sample_x:
            x_int = int(round(x))
            if x_int < roi[0] or x_int > roi[2]:
                continue
            matches = []
            for y in range(roi[1], roi[3] + 1):
                if color_distance(rgb, (y * width + x_int) * 3, color) <= tolerance:
                    matches.append(y)
            if not matches:
                continue
            matches.sort()
            groups = []
            start = prev = matches[0]
            for value in matches[1:]:
                if value == prev + 1:
                    prev = value
                else:
                    groups.append((start, prev))
                    start = prev = value
            groups.append((start, prev))
            if previous_y is not None and len(groups) > 1:
                group = min(groups, key=lambda g: abs((g[0] + g[1]) / 2 - previous_y))
            else:
                group = max(groups, key=lambda g: g[1] - g[0])
            y = (group[0] + group[1]) / 2.0
            if len(groups) > 1:
                ambiguous += 1
                ambiguous_details.append({
                    "column": x,
                    "pixel_x": x_int,
                    "candidate_segments": [[a, b] for a, b in groups],
                    "selected_segment": [group[0], group[1]],
                    "reason": "multiple same-color segments in one column",
                })
            data_x = xcal.to_data(x)
            data_y = ycal.to_data(y)
            error_x = abs(xcal.slope) * 0.5
            error_y = abs(ycal.slope) * 0.5
            points.append({
                "chart_id": chart_id,
                "series": series.get("name", "series"),
                "x": data_x,
                "y": data_y,
                "x_unit": xcal.unit,
                "y_unit": ycal.unit,
                "pixel": [x, y],
                "method": "color_trace",
                "reading_type": "estimated_from_pixels",
                "ambiguous_column": len(groups) > 1,
                "candidate_segments": [[a, b] for a, b in groups] if len(groups) > 1 else None,
                "error_estimate": {"x": error_x, "y": error_y, "unit": "data", "basis": "half-pixel resolution"},
                "evidence": dict(evidence),
            })
            previous_y = y
        series_summaries.append({
            "name": series.get("name", "series"),
            "color": series.get("color"),
            "roi": roi,
            "point_count": sum(1 for p in points if p["series"] == series.get("name", "series")),
            "ambiguous_columns": ambiguous,
            "ambiguous_details": ambiguous_details,
        })
    return {
        "id": chart_id,
        "kind": chart.get("kind", "xy"),
        "panel": chart.get("panel"),
        "source": chart.get("source"),
        "x_axis": xcal.as_dict(),
        "y_axis": ycal.as_dict(),
        "series": series_summaries,
        "points": points,
        "evidence": evidence,
    }


def _color_near(rgb, width, height, x, y, color, tolerance, radius=2):
    x0, x1 = max(0, int(x) - radius), min(width - 1, int(x) + radius)
    y0, y1 = max(0, int(y) - radius), min(height - 1, int(y) + radius)
    for py in range(y0, y1 + 1):
        for px in range(x0, x1 + 1):
            if color_distance(rgb, (py * width + px) * 3, color) <= tolerance:
                return True
    return False


def _line_color_ratio(rgb, width, height, x0, y0, x1, y1, color, tolerance, radius=1):
    steps = max(1, int(max(abs(x1 - x0), abs(y1 - y0))))
    hits = 0
    for index in range(steps + 1):
        t = index / float(steps)
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        if _color_near(rgb, width, height, x, y, color, tolerance, radius):
            hits += 1
    return hits / float(steps + 1)


def extract_bars(chart, width, height, rgb):
    xcal = AxisCalibration(chart.get("x_axis"), "x", width, height)
    ycal = AxisCalibration(chart.get("y_axis"), "y", width, height)
    chart_id = chart.get("id", "chart")
    evidence = chart.get("evidence", {})
    bars = []
    for bar in chart.get("bars", []):
        color = parse_color(bar.get("color", "#0000ff"))
        tolerance = float(bar.get("tolerance", 100))
        roi = _roi(bar, width, height)
        matches = []
        for y in range(roi[1], roi[3] + 1):
            for x in range(roi[0], roi[2] + 1):
                if color_distance(rgb, (y * width + x) * 3, color) <= tolerance:
                    matches.append((x, y))
        if not matches:
            bars.append({"name": bar.get("name", "bar"), "status": "not_detected", "evidence": evidence})
            continue
        top = min(y for _, y in matches)
        center = (min(x for x, _ in matches) + max(x for x, _ in matches)) / 2.0
        baseline = float(bar.get("baseline_pixel", roi[3]))
        if not (0 <= baseline < height):
            raise ChartError("bar baseline pixel is outside the image")
        value = ycal.to_data(top)
        base_value = ycal.to_data(baseline)
        item = {
            "name": bar.get("name", "bar"),
            "x": xcal.to_data(center),
            "x_unit": xcal.unit,
            "value": value,
            "unit": ycal.unit,
            "pixel": {"center": center, "top": top, "baseline": baseline},
            "height_from_baseline": abs(value - base_value),
            "method": "color_bar_top",
            "reading_type": "estimated_from_pixels",
            "evidence": evidence,
        }
        if bar.get("error_bar"):
            err = bar["error_bar"]
            top_pixel = float(err.get("top_pixel", top))
            bottom_pixel = float(err.get("bottom_pixel", top))
            if not (0 <= top_pixel < height) or not (0 <= bottom_pixel < height):
                raise ChartError("error bar pixel is outside the image")
            error_color = parse_color(err.get("color", "#ff0000"))
            error_tolerance = float(err.get("tolerance", 100))
            center_x = int(round(center))
            endpoint_ok = _color_near(rgb, width, height, center_x, top_pixel, error_color, error_tolerance, 2) and _color_near(rgb, width, height, center_x, bottom_pixel, error_color, error_tolerance, 2)
            line_ratio = _line_color_ratio(rgb, width, height, center_x, top_pixel, center_x, bottom_pixel, error_color, error_tolerance, 1)
            verified = endpoint_ok and line_ratio >= 0.5
            if verified:
                top_value = ycal.to_data(top_pixel)
                bottom_value = ycal.to_data(bottom_pixel)
                item["error_bar"] = {"status": "verified", "upper": abs(top_value - value), "lower": abs(value - bottom_value), "unit": ycal.unit, "color": err.get("color", "#ff0000"), "line_ratio": line_ratio}
            else:
                item["error_bar"] = {"status": "unverified", "reason": "declared endpoints/color/line were not verified in the image", "unit": ycal.unit, "line_ratio": line_ratio}
            item["error_bar_verified"] = verified
        bars.append(item)
    return {"id": chart_id, "kind": "bar", "source": chart.get("source"), "bars": bars, "evidence": evidence}


def extract_measurements(chart, width=None, height=None, rgb=None):
    scale = chart.get("scale_bar", {})
    if not scale:
        raise ChartError("microscopy chart needs scale_bar")
    pixel_length = float(scale.get("pixel_length"))
    real_length = float(scale.get("real_length"))
    if pixel_length <= 0 or real_length <= 0:
        raise ChartError("scale bar lengths must be positive")
    unit = scale.get("unit", "")
    factor = real_length / pixel_length
    scale_verified = False
    scale_reason = "scale bar position/color was not supplied for image verification"
    actual_scale_length = None
    if rgb is not None and width is not None and height is not None and scale.get("position"):
        position = scale["position"]
        if len(position) != 4:
            raise ChartError("scale bar position must have four values")
        x0, y0, x1, y1 = [float(v) for v in position]
        actual_scale_length = math.hypot(x1 - x0, y1 - y0)
        scale_color = parse_color(scale.get("color", "#000000"))
        scale_tolerance = float(scale.get("tolerance", 120))
        ratio = _line_color_ratio(rgb, width, height, x0, y0, x1, y1, scale_color, scale_tolerance, 1)
        length_ok = abs(actual_scale_length - pixel_length) <= max(2.0, 0.02 * pixel_length)
        scale_verified = ratio >= 0.5 and length_ok
        scale_reason = "scale bar line/length verified" if scale_verified else "scale bar line or length did not match the image"
    measurements = []
    for item in chart.get("measurements", []):
        verification = item.get("verification", {})
        bbox = verification.get("bbox") or item.get("bbox")
        color_value = verification.get("color") or item.get("color")
        target_verified = False
        if rgb is not None and width is not None and height is not None and bbox and color_value:
            if len(bbox) != 4:
                raise ChartError("measurement bbox must have four values")
            x0, y0, x1, y1 = [int(round(v)) for v in bbox]
            x0, x1 = sorted((max(0, x0), min(width - 1, x1)))
            y0, y1 = sorted((max(0, y0), min(height - 1, y1)))
            target_color = parse_color(color_value)
            tolerance = float(verification.get("tolerance", 120))
            hits = 0
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if color_distance(rgb, (y * width + x) * 3, target_color) <= tolerance:
                        hits += 1
            target_verified = hits > 0
        verified = scale_verified and target_verified
        measurements.append({
            "name": item.get("name", "measurement"),
            "pixel_length": float(item.get("pixel_length")),
            "real_length": float(item.get("pixel_length")) * factor if verified else None,
            "unit": unit,
            "status": "verified" if verified else "unverified",
            "verification": {"scale_bar_verified": scale_verified, "target_verified": target_verified, "bbox": bbox, "color": color_value},
            "method": "scale_bar_conversion",
            "evidence": chart.get("evidence", {}),
        })
    return {
        "id": chart.get("id", "chart"),
        "kind": "microscopy",
        "source": chart.get("source"),
        "scale_bar": {"pixel_length": pixel_length, "real_length": real_length, "unit": unit, "pixels_per_unit": 1 / factor, "status": "verified" if scale_verified else "unverified", "actual_pixel_length": actual_scale_length, "reason": scale_reason},
        "measurements": measurements,
        "evidence": chart.get("evidence", {}),
    }


def write_overlays(chart_result, source_path, output_dir):
    chart_id = chart_result.get("id", "chart")
    safe_id = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in chart_id)
    artifacts_dir = Path(output_dir) / "artifacts"
    overlays_dir = Path(output_dir) / "overlays"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    overlays_dir.mkdir(parents=True, exist_ok=True)
    source = Path(source_path)
    source_name = safe_id + "_source" + source.suffix.lower()
    source_copy = artifacts_dir / source_name
    source_copy.write_bytes(source.read_bytes())
    width, height, base_rgb = load_image(source)
    overlay_rgb = bytearray(base_rgb)
    svg_parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (width, height, width, height),
        '<image href="../artifacts/%s" x="0" y="0" width="%d" height="%d"/>' % (source_name, width, height),
    ]
    for series in chart_result.get("series", []):
        roi = series.get("roi")
        if roi:
            draw_rect(overlay_rgb, width, height, roi, (255, 0, 255), 1)
            svg_parts.append('<rect x="%s" y="%s" width="%s" height="%s" fill="none" stroke="#ff00ff"/>' % (roi[0], roi[1], roi[2] - roi[0], roi[3] - roi[1]))
    for axis_name in ("x_axis", "y_axis"):
        axis = chart_result.get(axis_name, {})
        for point in axis.get("points", []):
            pixel = point.get("pixel")
            if isinstance(pixel, (int, float)):
                px = pixel if axis_name == "x_axis" else 0
                py = pixel if axis_name == "y_axis" else 0
            else:
                px, py = pixel
            draw_circle(overlay_rgb, width, height, px, py, 3, (255, 0, 0))
            svg_parts.append('<circle cx="%s" cy="%s" r="3" fill="#ff0000"/>' % (px, py))
    by_series = {}
    for point in chart_result.get("points", []):
        by_series.setdefault(point["series"], []).append(point)
    palette = [(0, 0, 255), (0, 128, 0), (255, 0, 0), (128, 0, 128)]
    for index, (name, points) in enumerate(sorted(by_series.items())):
        color = palette[index % len(palette)]
        pixel_points = [(p["pixel"][0], p["pixel"][1]) for p in points]
        for (x0, y0), (x1, y1) in zip(pixel_points, pixel_points[1:]):
            draw_line(overlay_rgb, width, height, x0, y0, x1, y1, color, 1)
        for p in pixel_points:
            draw_circle(overlay_rgb, width, height, p[0], p[1], 2, color)
        if pixel_points:
            poly = " ".join("%s,%s" % (x, y) for x, y in pixel_points)
            svg_parts.append('<polyline points="%s" fill="none" stroke="#%02x%02x%02x" stroke-width="1"/>' % (poly, *color))
    for bar in chart_result.get("bars", []):
        pixel = bar.get("pixel")
        if pixel:
            draw_line(overlay_rgb, width, height, pixel["center"], pixel["top"], pixel["center"], pixel["baseline"], (255, 0, 0), 2)
            svg_parts.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#ff0000"/>' % (pixel["center"], pixel["top"], pixel["center"], pixel["baseline"]))
    svg_parts.append("</svg>")
    svg_path = overlays_dir / (safe_id + "_overlay.svg")
    png_path = overlays_dir / (safe_id + "_overlay.png")
    svg_path.write_text("\n".join(svg_parts), encoding="utf-8")
    write_png(png_path, width, height, overlay_rgb)
    return {"source_copy": str(source_copy.relative_to(output_dir)), "svg": str(svg_path.relative_to(output_dir)), "png": str(png_path.relative_to(output_dir))}

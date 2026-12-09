"""Small, transparent palette contrast and grayscale audits."""
from __future__ import annotations

import math
from typing import Iterable


def _srgb_to_linear(value: float) -> float:
    value = value / 255.0
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")
    if len(value) != 6:
        raise ValueError(f"expected #RRGGBB, got {hex_color!r}")
    r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _srgb_to_linear(r) + 0.7152 * _srgb_to_linear(g) + 0.0722 * _srgb_to_linear(b)


def contrast_ratio(color_a: str, color_b: str = "#FFFFFF") -> float:
    la, lb = _luminance(color_a), _luminance(color_b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def _cie_lstar(hex_color: str) -> float:
    # WCAG relative luminance is a close, transparent screening proxy for CIE L*.
    y = _luminance(hex_color)
    return 116.0 * (y ** (1.0 / 3.0)) - 16.0 if y > (6.0 / 29.0) ** 3 else (29.0 / 3.0) ** 3 * y


def audit_palette(palette: Iterable[str], background: str = "#FFFFFF") -> dict:
    colors = list(dict.fromkeys(palette))
    contrasts = {c: round(contrast_ratio(c, background), 3) for c in colors}
    lstars = {c: round(_cie_lstar(c), 2) for c in colors}
    min_pair = None
    for i, a in enumerate(colors):
        for b in colors[i + 1:]:
            delta = abs(lstars[a] - lstars[b])
            if min_pair is None or delta < min_pair["delta_lstar"]:
                min_pair = {"colors": [a, b], "delta_lstar": round(delta, 2)}
    low = [c for c, ratio in contrasts.items() if ratio < 3.0]
    return {"background": background, "contrast_ratio": contrasts,
            "minimum_contrast": min(contrasts.values()) if contrasts else None,
            "colors_below_3_to_1": low, "cie_lstar_proxy": lstars,
            "minimum_pairwise_lstar_proxy": min_pair,
            "note": "Contrast is WCAG sRGB; L* is a relative-luminance screening proxy, not a color-vision certification. Redundant markers/hatches/linestyles remain required."}

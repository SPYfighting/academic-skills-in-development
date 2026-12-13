"""Small deterministic unit parser and dimensional checker (standard library)."""
from __future__ import annotations

import re


class UnitError(ValueError):
    pass


PREFIXES = {
    "": 1.0,
    "n": 1e-9,
    "u": 1e-6,
    "µ": 1e-6,
    "μ": 1e-6,
    "m": 1e-3,
    "c": 1e-2,
    "d": 1e-1,
    "k": 1e3,
    "M": 1e6,
    "G": 1e9,
}

# dimension exponents: length, mass, time, current, temperature, amount, luminosity
UNITS = {
    "m": ((1, 0, 0, 0, 0, 0, 0), 1.0),
    "g": ((0, 1, 0, 0, 0, 0, 0), 1e-3),
    "s": ((0, 0, 1, 0, 0, 0, 0), 1.0),
    "A": ((0, 0, 0, 1, 0, 0, 0), 1.0),
    "K": ((0, 0, 0, 0, 1, 0, 0), 1.0),
    "mol": ((0, 0, 0, 0, 0, 1, 0), 1.0),
    "cd": ((0, 0, 0, 0, 0, 0, 1), 1.0),
    "V": ((2, 1, -3, -1, 0, 0, 0), 1.0),
    "ohm": ((2, 1, -3, -2, 0, 0, 0), 1.0),
    "Ω": ((2, 1, -3, -2, 0, 0, 0), 1.0),
    "C": ((0, 0, 1, 1, 0, 0, 0), 1.0),
    "F": ((-2, -1, 4, 2, 0, 0, 0), 1.0),
    "H": ((2, 1, -2, -2, 0, 0, 0), 1.0),
    "W": ((2, 1, -3, 0, 0, 0, 0), 1.0),
    "J": ((2, 1, -2, 0, 0, 0, 0), 1.0),
    "N": ((1, 1, -2, 0, 0, 0, 0), 1.0),
    "Pa": ((-1, -1, 2, 0, 0, 0, 0), 1.0),
    "Hz": ((0, 0, -1, 0, 0, 0, 0), 1.0),
    "": ((0, 0, 0, 0, 0, 0, 0), 1.0),
}


def _add_dims(a, b, sign=1):
    return tuple(x + sign * y for x, y in zip(a, b))


def _mul_dim(a, factor):
    return tuple(x * factor for x in a)


def parse_unit(text):
    if text is None:
        raise UnitError("unit is missing")
    text = str(text).strip()
    if text in ("", "1", "dimensionless"):
        return {"dimensions": UNITS[""][0], "scale": 1.0, "normalized": "1"}
    # Tokenize while tracking division signs, so expressions such as
    # kg*m^2/s^3/A are handled without limiting the number of slashes.
    tokens = re.findall(r"[^*/\s]+|[*/]", text.replace("·", "*").replace("−", "-").replace("**", "^"))
    dims = UNITS[""][0]
    scale = 1.0
    sign = 1
    for token in tokens:
        if token == "*":
            sign = 1
            continue
        if token == "/":
            sign = -1
            continue
        m = re.fullmatch(r"([A-Za-zµμΩ]+)(?:\^(-?\d+(?:\.\d+)?))?", token)
        if not m:
            raise UnitError("unsupported unit token: %s" % token)
        name, exp_text = m.groups()
        exponent = float(exp_text) if exp_text else 1.0
        # Prefix is recognized only when the remainder is a known unit.
        selected = None
        for prefix_len in range(0, min(2, len(name)) + 1):
            prefix = name[:prefix_len]
            rest = name[prefix_len:]
            if prefix in PREFIXES and rest in UNITS:
                selected = (prefix, rest)
                break
        if selected is None:
            raise UnitError("unknown unit: %s" % name)
        prefix, rest = selected
        base_dims, base_scale = UNITS[rest]
        dims = _add_dims(dims, _mul_dim(base_dims, exponent * sign), 1)
        scale *= (PREFIXES[prefix] * base_scale) ** (exponent * sign)
    # Reconstruct a stable normalized representation from dimensions.
    labels = ["m", "kg", "s", "A", "K", "mol", "cd"]
    terms = []
    for label, power in zip(labels, dims):
        if abs(power) > 1e-12:
            terms.append("%s^%g" % (label, power))
    return {"dimensions": dims, "scale": scale, "normalized": "*".join(terms) if terms else "1"}


def same_dimension(a, b):
    return all(abs(x - y) < 1e-9 for x, y in zip(a["dimensions"], b["dimensions"]))


def combine_binary(left, right, op):
    if op in ("Add", "Sub"):
        if not same_dimension(left, right):
            raise UnitError("addition/subtraction requires matching dimensions")
        return left
    if op == "Mult":
        return {"dimensions": _add_dims(left["dimensions"], right["dimensions"]), "scale": left["scale"] * right["scale"], "normalized": "(%s)*(%s)" % (left.get("normalized", "1"), right.get("normalized", "1"))}
    if op == "Div":
        return {"dimensions": _add_dims(left["dimensions"], right["dimensions"], -1), "scale": left["scale"] / right["scale"], "normalized": "(%s)/(%s)" % (left.get("normalized", "1"), right.get("normalized", "1"))}
    raise UnitError("unsupported unit operation: %s" % op)

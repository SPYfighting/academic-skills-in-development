#!/usr/bin/env python3
"""Deterministic, provenance-preserving literature extraction cleaner.

Standard library only. All numeric arithmetic uses Decimal. The program never
infers scientific values from file names, labels, or expected answers.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, getcontext, localcontext
from pathlib import Path
from typing import Any, Iterable

VERSION = "1.0.0"
getcontext().prec = 60
MISSING = object()
DEC = r"[+-]?(?:(?:\d+(?:,\d{3})+|\d+)(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
MAG = rf"(?:{DEC}\s*(?:×|x)\s*10(?:\^|\*\*)?\s*\{{?[+-]?\d+\}}?|{DEC})"
SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


class CleanError(Exception):
    pass


def norm_header(value: Any) -> str:
    text = unicodedata.normalize("NFKC", str(value)).casefold().strip()
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def norm_text(value: Any) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(value)).strip())


def norm_synonym(value: Any) -> str:
    return norm_text(value).casefold()


def dec(value: Any) -> Decimal:
    text = str(value).strip()
    try:
        if "/" in text:
            a, b = text.split("/", 1)
            with localcontext() as ctx:
                ctx.prec = 60
                return Decimal(a.strip()) / Decimal(b.strip())
        return Decimal(text)
    except (InvalidOperation, ValueError) as exc:
        raise CleanError(f"invalid decimal in rules: {value!r}") from exc


def fmt(value: Decimal | None) -> str:
    if value is None:
        return ""
    if value == 0:
        return "0"
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def round_sig(value: Decimal, digits: int) -> str:
    digits = max(1, digits)
    if value == 0:
        return "0" if digits == 1 else "0." + "0" * (digits - 1)
    with localcontext() as ctx:
        ctx.prec = 60
        quantum = Decimal(1).scaleb(value.adjusted() - digits + 1)
        # Fixed-point formatting deliberately retains significant trailing zeroes.
        return format(value.quantize(quantum), "f")


def significant_figures(token: str) -> int | None:
    token = token.strip().lstrip("+-")
    token = re.split(r"[eE]|×|x", token, maxsplit=1)[0]
    token = token.replace(",", "")
    if not token or not any(c.isdigit() for c in token):
        return None
    if "." in token:
        integer, fraction = token.split(".", 1)
        digits = (integer + fraction).lstrip("0")
        return len(digits) if digits else 1
    digits = token.lstrip("0")
    return len(digits.rstrip("0")) if digits else 1


def decimal_places(token: str) -> int | None:
    base = re.split(r"[eE]|×|x", token.strip(), maxsplit=1)[0].replace(",", "")
    return len(base.split(".", 1)[1]) if "." in base else 0


def parse_decimal(token: str) -> Decimal:
    text = norm_text(token).replace("−", "-").replace("–", "-")
    magnitude = re.fullmatch(rf"({DEC})\s*(?:×|x)\s*10(?:\^|\*\*)?\s*\{{?([+-]?\d+)\}}?", text)
    with localcontext() as ctx:
        ctx.prec = 60
        if magnitude:
            return parse_decimal(magnitude.group(1)) * (Decimal(10) ** int(magnitude.group(2)))
        plain = text.replace(",", "")
        if "," in text and not re.fullmatch(r"[+-]?\d{1,3}(?:,\d{3})+(?:\.\d*)?", text):
            raise CleanError(f"ambiguous comma in number: {token!r}")
        return Decimal(plain)


@dataclass
class Number:
    kind: str
    raw: str
    value: Decimal | None = None
    lower: Decimal | None = None
    upper: Decimal | None = None
    uncertainty: Decimal | None = None
    qualifier: str = "exact"
    attached_unit: str = ""
    precision: dict[str, Any] | None = None


def parse_number(raw: Any, missing_tokens: set[str]) -> Number:
    text = norm_text(raw)
    if norm_synonym(text) in missing_tokens:
        return Number("missing", text)
    original = text
    text = text.replace("−", "-")
    qualifier = "exact"
    match = re.match(r"^(≈|~|ca\.?|approx\.?|approximately|<=|>=|≤|≥|<|>)\s*", text, re.I)
    if match:
        token = match.group(1).casefold()
        qualifier = {"≈": "approximately", "~": "approximately", "ca": "approximately", "ca.": "approximately",
                     "approx": "approximately", "approx.": "approximately", "approximately": "approximately",
                     "<=": "<=", "≤": "<=", ">=": ">=", "≥": ">="}.get(token, token)
        text = text[match.end():]
    try:
        range_match = re.fullmatch(rf"\s*({MAG})\s*(?:–|—|\bto\b|-)\s*({MAG})\s*(.*?)\s*", text, re.I)
        if range_match:
            a, b, rest = range_match.groups()
            lower, upper = parse_decimal(a), parse_decimal(b)
            if lower > upper:
                raise CleanError("range lower bound exceeds upper bound")
            return Number("range", original, lower=lower, upper=upper, qualifier=qualifier, attached_unit=rest.strip(),
                          precision={"lower_significant_figures": significant_figures(a),
                                     "upper_significant_figures": significant_figures(b),
                                     "lower_decimal_places": decimal_places(a), "upper_decimal_places": decimal_places(b),
                                     "rounding": "display values rounded to each original literal's significant figures; full Decimal values retained"})
        pm_match = re.fullmatch(rf"\s*({MAG})\s*(?:±|\+/-)\s*({MAG})\s*(.*?)\s*", text)
        if pm_match:
            a, pm, rest = pm_match.groups()
            return Number("plus_minus", original, value=parse_decimal(a), uncertainty=parse_decimal(pm), qualifier=qualifier,
                          attached_unit=rest.strip(), precision={"value_significant_figures": significant_figures(a),
                          "uncertainty_significant_figures": significant_figures(pm), "value_decimal_places": decimal_places(a),
                          "uncertainty_decimal_places": decimal_places(pm), "rounding": "full Decimal values retained; display uses original significant figures"})
        scalar_match = re.fullmatch(rf"\s*({MAG})\s*(.*?)\s*", text, re.I)
        if scalar_match:
            a, rest = scalar_match.groups()
            if re.match(r"^\s*[,;]", rest):
                return Number("invalid", original, precision={"error": "ambiguous comma or punctuation after numeric literal"})
            return Number("scalar", original, value=parse_decimal(a), qualifier=qualifier, attached_unit=rest.strip(),
                          precision={"value_significant_figures": significant_figures(a), "value_decimal_places": decimal_places(a),
                                     "rounding": "full Decimal value retained; display uses original significant figures"})
    except (InvalidOperation, CleanError) as exc:
        return Number("invalid", original, precision={"error": str(exc)})
    return Number("invalid", original, precision={"error": "no supported numeric literal matched"})


@dataclass
class Unit:
    dimensions: dict[str, int]
    scale: Decimal
    canonical: str
    scale_expression: str
    add: Decimal = Decimal(0)
    add_expression: str = "0"
    affine: bool = False


def unit_alias(text: str, aliases: dict[str, str]) -> str:
    stripped = norm_text(text).replace("−", "-")
    if stripped in aliases:
        return aliases[stripped]
    folded = stripped.casefold()
    for key, value in aliases.items():
        if key.casefold() == folded and key == key.casefold():
            return value
    return stripped


def atom_unit(token: str, definitions: dict[str, Any], prefixes: dict[str, str]) -> tuple[Unit, str]:
    aliases = definitions.get("__aliases__", {})
    token = unit_alias(token, aliases)
    if token in definitions:
        name, definition = token, definitions[token]
        prefix_expression = "1"
    else:
        name = definition = None
        prefix_expression = "1"
        for prefix in sorted(prefixes, key=len, reverse=True):
            if token.startswith(prefix) and token[len(prefix):] in definitions:
                name = token[len(prefix):]
                definition = definitions[name]
                prefix_expression = prefixes[prefix]
                break
        if definition is None:
            raise CleanError(f"unknown unit atom: {token!r}")
    if definition.get("affine") and prefix_expression != "1":
        raise CleanError("affine temperature units cannot take prefixes")
    scale = dec(definition.get("scale", "1")) * dec(prefix_expression)
    scale_expression = definition.get("scale", "1") if prefix_expression == "1" else f"({definition.get('scale', '1')}×{prefix_expression})"
    return Unit(dict(definition.get("dimensions", {})), scale, token, scale_expression,
                dec(definition.get("add", "0")), str(definition.get("add", "0")), bool(definition.get("affine"))), token


def parse_unit(raw: Any, unit_rules: dict[str, Any]) -> Unit:
    definitions = copy.deepcopy(unit_rules["definitions"])
    definitions["__aliases__"] = unit_rules.get("aliases", {})
    text = unit_alias(raw, unit_rules.get("aliases", {}))
    text = text.translate(SUPERSCRIPTS).replace("−", "-")
    text = re.sub(r"\s+per\s+", "/", text, flags=re.I)
    text = re.sub(r"([A-Za-zµμ%]+)\s*[-+]?\^?\s*(\d+)", lambda m: f"{m.group(1)}^-{m.group(2)}" if "-" in m.group(0) else f"{m.group(1)}^{m.group(2)}", text)
    text = text.replace("·", "*").replace("•", "*").replace("×", "*")
    if not text or any(char in text for char in "()[]{},;"):
        raise CleanError(f"unsupported unit expression: {raw!r}")
    terms: list[tuple[str, int]] = []
    denominator = False
    for part in text.split("/"):
        if not part.strip():
            raise CleanError(f"empty unit component: {raw!r}")
        for token in re.split(r"[\s*]+", part.strip()):
            if not token:
                continue
            match = re.fullmatch(r"(.+?)(?:\^([+-]?\d+))?", token)
            if not match:
                raise CleanError(f"invalid unit token: {token!r}")
            exponent = int(match.group(2) or "1")
            terms.append((match.group(1), -exponent if denominator else exponent))
        denominator = True
    if not terms:
        raise CleanError(f"empty unit: {raw!r}")
    result = Unit({}, Decimal(1), "", "1")
    canonical_terms: list[tuple[str, int]] = []
    for token, exponent in terms:
        atom, canonical_token = atom_unit(token, definitions, unit_rules.get("prefixes", {}))
        if atom.affine and (len(terms) != 1 or exponent != 1):
            raise CleanError("affine units cannot appear in compound units or powers")
        result.scale *= atom.scale ** exponent
        result.scale_expression = f"({result.scale_expression}×({atom.scale_expression})^{exponent})"
        for dimension, power in atom.dimensions.items():
            result.dimensions[dimension] = result.dimensions.get(dimension, 0) + power * exponent
            if result.dimensions[dimension] == 0:
                del result.dimensions[dimension]
        result.add, result.add_expression, result.affine = atom.add, atom.add_expression, atom.affine
        canonical_terms.append((canonical_token, exponent))
    positives = [(t, e) for t, e in canonical_terms if e > 0]
    negatives = [(t, -e) for t, e in canonical_terms if e < 0]
    def render(terms: list[tuple[str, int]]) -> str:
        return "*".join(t if e == 1 else f"{t}^{e}" for t, e in terms) or "1"
    result.canonical = render(positives) + ("/" + render(negatives) if negatives else "")
    return result


def convert_number(number: Number, source: Unit, target: Unit) -> tuple[dict[str, Decimal | None], str, Decimal | None]:
    if source.dimensions != target.dimensions:
        raise CleanError(f"incompatible dimensions: {source.dimensions} vs {target.dimensions}")
    factor = source.scale / target.scale
    def one(value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        with localcontext() as ctx:
            ctx.prec = 60
            return ((value + source.add) * source.scale / target.scale) - target.add
    values = {"value": one(number.value), "lower": one(number.lower), "upper": one(number.upper), "uncertainty": None}
    if number.uncertainty is not None:
        if source.affine or target.affine:
            values["uncertainty"] = number.uncertainty * source.scale / target.scale
        else:
            values["uncertainty"] = one(number.uncertainty)
    if source.affine or target.affine:
        formula = f"target = ((raw + {source.add_expression}) × ({source.scale_expression}) / ({target.scale_expression})) - {target.add_expression}"
    else:
        formula = f"target = raw × ({source.scale_expression}) / ({target.scale_expression}); numeric_factor = {fmt(factor)}"
    return values, formula, factor


def deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def load_rules(paths: Iterable[Path]) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    versions = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "version" not in data:
            raise CleanError(f"rule file lacks version: {path}")
        merged = deep_merge(merged, data)
        versions.append({"file": path.name, "rule_set": data.get("rule_set"), "version": data["version"], "sha256": sha256(path)})
    merged["loaded_versions"] = versions
    return merged


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def source_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise CleanError(f"cannot read JSON {path}: {exc}") from exc


def discover(case_dir: Path) -> dict[str, Path | None]:
    found: dict[str, Path | None] = {"case": None, "task": None, "schema": None}
    for name in ("case.json", "input.json"):
        if (case_dir / name).is_file():
            found["case"] = case_dir / name
            break
    if (case_dir / "task.md").is_file():
        found["task"] = case_dir / "task.md"
    for name in ("output_schema.json", "schema.json", "case.schema.json", "contract.json", "output_contract.json"):
        if (case_dir / name).is_file():
            found["schema"] = case_dir / name
            break
    return found


def rows_from_csv(path: Path, root: Path, delimiter: str | None = None) -> list[dict[str, Any]]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeError as exc:
        raise CleanError(f"input is not valid UTF-8: {path}: {exc}") from exc
    if delimiter is None:
        delimiter = "\t" if path.suffix.casefold() == ".tsv" else ","
    reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
    if not reader.fieldnames:
        return []
    rows = []
    for row in reader:
        rows.append({"raw": dict(row), "input_file": source_path(path, root), "row_number": reader.line_num, "record_index": len(rows)})
    return rows


def rows_from_jsonl(path: Path, root: Path) -> list[dict[str, Any]]:
    rows = []
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except UnicodeError as exc:
        raise CleanError(f"input is not valid UTF-8: {path}: {exc}") from exc
    for index, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            raise CleanError(f"invalid JSONL {path}:{index}: {exc}") from exc
        if not isinstance(value, dict):
            raise CleanError(f"JSONL row is not an object: {path}:{index}")
        rows.append({"raw": value, "input_file": source_path(path, root), "row_number": index, "record_index": len(rows)})
    return rows


def collect_embedded(case: Any, source_name: str = "case.json") -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    collection_keys = {"records", "rows", "extractions", "observations", "entries"}
    def walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                child = f"{path}.{key}" if path else key
                if key in collection_keys and isinstance(value, list) and all(isinstance(row, dict) for row in value):
                    for index, row in enumerate(value):
                        output.append({"raw": row, "input_file": source_name, "row_number": None,
                                       "record_index": index, "json_path": f"{child}[{index}]"})
                elif key == "data" and isinstance(value, list) and value and all(isinstance(row, dict) for row in value):
                    for index, row in enumerate(value):
                        output.append({"raw": row, "input_file": source_name, "row_number": None,
                                       "record_index": index, "json_path": f"{child}[{index}]"})
                elif isinstance(value, (dict, list)):
                    walk(value, child)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                if isinstance(value, (dict, list)):
                    walk(value, f"{path}[{index}]")
    walk(case, "")
    # Nested tables can otherwise be discovered twice through generic recursion.
    unique: dict[tuple[str, str], dict[str, Any]] = {}
    for row in output:
        unique[(row["input_file"], row.get("json_path", str(row["record_index"])))] = row
    return list(unique.values())


def external_records(case: Any, case_dir: Path, root: Path) -> list[dict[str, Any]]:
    candidates: list[Path] = []
    if isinstance(case, dict):
        for key, value in case.items():
            if key in {"records_file", "data_file", "table_file", "extractions_file"} and isinstance(value, str):
                candidates.append(case_dir / value)
        for container_key in ("input_files", "artifacts", "materials"):
            container = case.get(container_key)
            if isinstance(container, list):
                for item in container:
                    if isinstance(item, str):
                        candidates.append(case_dir / item)
                    elif isinstance(item, dict):
                        for key in ("path", "file", "filename"):
                            if isinstance(item.get(key), str):
                                candidates.append(case_dir / item[key])
    if not candidates:
        candidates = sorted(p for p in case_dir.iterdir() if p.suffix.casefold() in {".csv", ".tsv", ".jsonl"})
    rows: list[dict[str, Any]] = []
    seen = set()
    for path in candidates:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved in seen or not resolved.is_file() or resolved.suffix.casefold() not in {".csv", ".tsv", ".jsonl"}:
            continue
        seen.add(resolved)
        if resolved.suffix.casefold() == ".jsonl":
            rows.extend(rows_from_jsonl(resolved, root))
        else:
            rows.extend(rows_from_csv(resolved, root))
    return rows


def issue(code: str, message: str, rule_id: str, severity: str = "error", field: str = "") -> dict[str, Any]:
    return {"code": code, "message": message, "rule_id": rule_id, "severity": severity, "field": field}


def source_object(row: dict[str, Any], canonical: dict[str, Any], source_fields: list[str]) -> dict[str, Any]:
    locator = {key: canonical.get(key) for key in source_fields if canonical.get(key) not in (None, "")}
    return {"input_file": row["input_file"], "row_number": row.get("row_number"), "record_index": row.get("record_index"),
            "json_path": row.get("json_path"), "source_reference": locator}


def clean_rows(raw_rows: list[dict[str, Any]], rules: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    fields = rules.get("fields", {})
    alias_map: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for canonical, config in fields.items():
        for alias in config.get("aliases", []):
            alias_map.setdefault(norm_header(alias), []).append((canonical, config))
    records, changes, reviews = [], [], []
    unmapped = set()
    missing_tokens = {norm_synonym(x) for x in rules.get("missing_tokens", [])}
    for index, wrapped in enumerate(raw_rows, 1):
        raw = wrapped["raw"]
        row_uid = f"r{index:06d}"
        canonical: dict[str, Any] = {}
        extras: dict[str, Any] = {}
        mapping_conflicts: dict[str, Any] = {}
        issues: list[dict[str, Any]] = []
        row_changes: list[dict[str, Any]] = []
        explicit_id = next((raw[key] for key in raw if norm_header(key) in {"row_id", "input_row_id", "extraction_row_id"} and str(raw[key]).strip()), None)
        input_row_id = str(explicit_id) if explicit_id is not None else row_uid
        for original_key, original_value in raw.items():
            matches = alias_map.get(norm_header(original_key), [])
            if not matches:
                extras[original_key] = original_value
                unmapped.add(original_key)
                continue
            priorities = sorted(matches, key=lambda item: item[1].get("priority", 999999))
            canonical_name, config = priorities[0]
            if len({name for name, _ in matches}) > 1:
                issues.append(issue("ambiguous_field_alias", f"alias {original_key!r} maps to multiple canonical fields", config.get("rule_id", "F000"), field=original_key))
                continue
            new_value = original_value
            if canonical_name in canonical and norm_text(canonical[canonical_name]) != norm_text(new_value):
                mapping_conflicts[canonical_name] = [canonical[canonical_name], new_value]
                canonical[canonical_name] = None
                issues.append(issue("field_value_conflict", f"multiple source columns for {canonical_name} disagree", config.get("rule_id", "F000"), field=canonical_name))
            else:
                canonical[canonical_name] = new_value
            row_changes.append({"row_uid": row_uid, "input_row_id": input_row_id, "field": canonical_name,
                                "original_field": original_key, "original_value": original_value, "new_value": new_value,
                                "action": "map_field", "rule_id": config.get("rule_id", "F000"), "rule_version": rules.get("version"),
                                "formula": "", "source": source_object(wrapped, canonical, rules.get("source_fields", []))})
        for name, config in fields.items():
            value = canonical.get(name)
            synonyms = config.get("synonyms", {})
            if value not in (None, "") and norm_synonym(value) in {norm_synonym(k) for k in synonyms}:
                lookup = {norm_synonym(k): v for k, v in synonyms.items()}
                replacement = lookup[norm_synonym(value)]
                if norm_text(value) != norm_text(replacement):
                    row_changes.append({"row_uid": row_uid, "input_row_id": input_row_id, "field": name, "original_field": name,
                                        "original_value": value, "new_value": replacement, "action": "normalize_synonym",
                                        "rule_id": config.get("rule_id", "F000"), "rule_version": rules.get("version"), "formula": "",
                                        "source": source_object(wrapped, canonical, rules.get("source_fields", []))})
                canonical[name] = replacement
        source = source_object(wrapped, canonical, rules.get("source_fields", []))
        for prior_change in row_changes:
            prior_change["source"] = source
        number = parse_number(canonical.get("value", ""), missing_tokens)
        raw_unit = canonical.get("unit", "")
        if number.attached_unit:
            if raw_unit not in (None, "") and unit_alias(raw_unit, rules["units"].get("aliases", {})) != unit_alias(number.attached_unit, rules["units"].get("aliases", {})):
                issues.append(issue("attached_unit_conflict", "unit embedded in value disagrees with unit column", "U003", field="unit"))
            elif raw_unit in (None, ""):
                raw_unit = number.attached_unit
                row_changes.append({"row_uid": row_uid, "input_row_id": input_row_id, "field": "unit", "original_field": "value",
                                    "original_value": canonical.get("value"), "new_value": raw_unit, "action": "split_attached_unit",
                                    "rule_id": "U004", "rule_version": rules.get("version"), "formula": "", "source": source})
        if number.kind in {"missing", "invalid"}:
            issues.append(issue("missing_value" if number.kind == "missing" else "invalid_number",
                                "value is explicitly missing" if number.kind == "missing" else number.precision.get("error", "invalid number"),
                                "N001", field="value"))
        prop = norm_synonym(canonical.get("property", ""))
        target_unit = canonical.get("target_unit") or rules.get("unit_targets", {}).get(prop, "")
        unit_info: dict[str, Any] = {}
        converted = {"value": number.value, "lower": number.lower, "upper": number.upper, "uncertainty": number.uncertainty}
        formula = factor = ""
        output_unit = norm_text(raw_unit)
        if raw_unit not in (None, ""):
            try:
                source_unit = parse_unit(raw_unit, rules["units"])
            except CleanError as exc:
                converted = {"value": None, "lower": None, "upper": None, "uncertainty": None}
                issues.append(issue("unknown_unit", str(exc), rules["units"].get("unknown_rule_id", "U002"), field="unit"))
                source_unit = None
            if source_unit is not None:
                output_unit = source_unit.canonical
                unit_info["source_dimensions"] = source_unit.dimensions
                unit_info["source_scale_to_base"] = fmt(source_unit.scale)
                if target_unit not in (None, "") and number.kind not in {"missing", "invalid"}:
                    try:
                        target = parse_unit(target_unit, rules["units"])
                        converted, formula, factor_dec = convert_number(number, source_unit, target)
                    except CleanError as exc:
                        converted = {"value": None, "lower": None, "upper": None, "uncertainty": None}
                        issues.append(issue("unit_conversion_error", str(exc), rules["units"].get("unknown_rule_id", "U002"), field="unit"))
                    else:
                        factor = fmt(factor_dec)
                        output_unit = target.canonical
                        unit_info["target_dimensions"] = target.dimensions
                        row_changes.append({"row_uid": row_uid, "input_row_id": input_row_id, "field": "value", "original_field": "value/unit",
                                            "original_value": {"value": canonical.get("value"), "unit": raw_unit},
                                            "new_value": {key: fmt(value) for key, value in converted.items() if value is not None} | {"unit": output_unit},
                                            "action": "convert_unit", "rule_id": rules["units"].get("conversion_rule_id", "U001"),
                                            "rule_version": rules.get("version"), "formula": formula, "source": source})
        elif prop in {norm_synonym(x) for x in rules.get("unitless_properties", [])}:
            output_unit = "1"
        else:
            converted = {"value": None, "lower": None, "upper": None, "uncertainty": None}
            issues.append(issue("missing_unit", "no unit supplied; property is not explicitly declared unitless", "U005", field="unit"))
        if target_unit and raw_unit and number.kind not in {"missing", "invalid"} and not formula and not any(x["code"] in {"unknown_unit", "unit_conversion_error"} for x in issues):
            issues.append(issue("target_not_applied", "target unit was supplied but conversion was not applied", "U006", field="unit"))
        precision = number.precision or {}
        displays = {}
        for key, value in converted.items():
            sig = precision.get(f"{key}_significant_figures")
            displays[key] = round_sig(value, sig) if value is not None and sig else fmt(value)
        for item in issues:
            reviews.append({"row_uid": row_uid, "input_row_id": input_row_id, "status": "pending_confirmation", **item, "source": source})
        record = {"row_uid": row_uid, "input_row_id": input_row_id, "source": source, "raw": raw, "canonical": canonical,
                  "unmapped_fields": extras, "mapping_conflicts": mapping_conflicts, "raw_value": canonical.get("value"),
                  "raw_unit": canonical.get("unit", ""), "value_kind": number.kind, "qualifier": number.qualifier,
                  "value": fmt(converted["value"]), "lower": fmt(converted["lower"]), "upper": fmt(converted["upper"]),
                  "uncertainty": fmt(converted["uncertainty"]), "display": displays, "precision": precision,
                  "unit": output_unit, "target_unit": norm_text(target_unit), "conversion_factor": factor,
                  "conversion_formula": formula, "unit_details": unit_info, "issues": issues,
                  "status": "review" if issues else "clean", "duplicate_group": "", "duplicate_status": "unique",
                  "conflict_group": "", "analysis_ready": not any(x["severity"] == "error" for x in issues)}
        records.append(record)
        changes.extend(row_changes)
    return records, changes, reviews, sorted(unmapped)


def signature_value(record: dict[str, Any]) -> str:
    return json.dumps({"kind": record["value_kind"], "value": record["value"], "lower": record["lower"], "upper": record["upper"],
                       "uncertainty": record["uncertainty"], "qualifier": record["qualifier"], "unit": record["unit"]},
                      ensure_ascii=False, sort_keys=True)


def duplicate_processing(records: list[dict[str, Any]], changes: list[dict[str, Any]], reviews: list[dict[str, Any]], rules: dict[str, Any]) -> None:
    config = rules.get("duplicate", {})
    groups: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        canonical = record["canonical"]
        source_record = norm_text(canonical.get("source_record_id", ""))
        source_context = {key: norm_text(canonical.get(key, "")) for key in config.get("source_fields", []) if canonical.get(key) not in (None, "")}
        context = {key: norm_text(canonical.get(key, "")) for key in config.get("context_fields", []) if canonical.get(key) not in (None, "")}
        if not source_record and not source_context:
            continue
        base = json.dumps({"source_record_id": source_record, "source": source_context, "context": context}, ensure_ascii=False, sort_keys=True)
        groups.setdefault(base, []).append(record)
    group_number = conflict_number = 0
    for base, members in sorted(groups.items(), key=lambda item: min(x["row_uid"] for x in item[1])):
        if len(members) < 2:
            continue
        has_explicit_record = bool(json.loads(base)["source_record_id"])
        by_value: dict[str, list[dict[str, Any]]] = {}
        for member in members:
            by_value.setdefault(signature_value(member), []).append(member)
        if len(by_value) > 1 and has_explicit_record:
            conflict_number += 1
            conflict_id = f"conflict-{conflict_number:04d}"
            for member in members:
                member["conflict_group"] = conflict_id
                member["status"] = "review"
                member["analysis_ready"] = False
                item = issue("source_record_conflict", "same source record and experiment context has incompatible reported values", config.get("conflict_rule_id", "D003"), field="value")
                member["issues"].append(item)
                reviews.append({"row_uid": member["row_uid"], "input_row_id": member["input_row_id"], "status": "pending_confirmation",
                                **item, "conflict_group": conflict_id, "source": member["source"]})
            continue
        for members_same in by_value.values():
            if len(members_same) < 2:
                continue
            group_number += 1
            group_id = f"duplicate-{group_number:04d}"
            status = "confirmed_duplicate" if has_explicit_record else "candidate_duplicate"
            for position, member in enumerate(members_same):
                member["duplicate_group"] = group_id
                member["duplicate_status"] = "primary" if position == 0 else status
                if position > 0 and has_explicit_record:
                    member["analysis_ready"] = False
                    changes.append({"row_uid": member["row_uid"], "input_row_id": member["input_row_id"], "field": "analysis_ready",
                                    "original_field": "row", "original_value": True, "new_value": False, "action": "exclude_confirmed_duplicate",
                                    "rule_id": config.get("confirmation_rule_id", "D002"), "rule_version": rules.get("version"),
                                    "formula": f"same source_record_id + experiment context + normalized value; primary={members_same[0]['row_uid']}", "source": member["source"]})
                elif position > 0:
                    member["status"] = "review"
                    item = issue("duplicate_candidate", "same source/context/value but no shared source_record_id; retained for review, not auto-excluded",
                                 config.get("rule_id", "D001"), severity="warning", field="row")
                    member["issues"].append(item)
                    reviews.append({"row_uid": member["row_uid"], "input_row_id": member["input_row_id"], "status": "pending_confirmation",
                                    **item, "duplicate_group": group_id, "source": member["source"]})


def flatten(record: dict[str, Any]) -> dict[str, Any]:
    result = {"row_uid": record["row_uid"], "input_row_id": record["input_row_id"], "raw_value": record["raw_value"],
              "raw_unit": record["raw_unit"], "value_kind": record["value_kind"], "qualifier": record["qualifier"],
              "value": record["value"], "lower": record["lower"], "upper": record["upper"], "uncertainty": record["uncertainty"],
              "value_display": record["display"].get("value", ""), "lower_display": record["display"].get("lower", ""),
              "upper_display": record["display"].get("upper", ""), "unit": record["unit"], "target_unit": record["target_unit"],
              "conversion_factor": record["conversion_factor"], "conversion_formula": record["conversion_formula"],
              "precision_json": json.dumps(record["precision"], ensure_ascii=False, sort_keys=True),
              "source_json": json.dumps(record["source"], ensure_ascii=False, sort_keys=True),
              "raw_json": json.dumps(record["raw"], ensure_ascii=False, sort_keys=True),
              "unmapped_json": json.dumps(record["unmapped_fields"], ensure_ascii=False, sort_keys=True),
              "issues": ";".join(item["code"] for item in record["issues"]), "status": record["status"],
              "duplicate_group": record["duplicate_group"], "duplicate_status": record["duplicate_status"],
              "conflict_group": record["conflict_group"], "analysis_ready": str(record["analysis_ready"]).casefold()}
    for key, value in record["canonical"].items():
        if key not in result:
            result[key] = value
    return result


def write_csv(path: Path, rows: list[dict[str, Any]], preferred: list[str] | None = None) -> None:
    fields = list(preferred or [])
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    if not fields:
        fields = preferred or ["row_uid"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False, sort_keys=True) if isinstance(value, (dict, list)) else value for key, value in row.items()})


def find_contract(case: Any, schema: Any) -> Any:
    if isinstance(case, dict) and "output_contract" in case:
        return case["output_contract"]
    if isinstance(schema, dict) and "output_contract" in schema:
        return schema["output_contract"]
    return schema


def schema_template(schema: Any) -> Any:
    if isinstance(schema, list):
        result = {}
        for item in schema:
            if isinstance(item, str):
                result[item] = None
            elif isinstance(item, dict) and isinstance(item.get("name"), str):
                result[item["name"]] = schema_template(item) if "type" in item else None
        return result
    if not isinstance(schema, dict):
        return None
    if "fields" in schema:
        fields = schema["fields"]
        if isinstance(fields, list):
            return schema_template(fields)
        if isinstance(fields, dict):
            return {str(key): schema_template(value) if isinstance(value, dict) and ("type" in value or "properties" in value) else None for key in fields}
    if schema.get("type") == "object" or "properties" in schema:
        return {key: schema_template(value) for key, value in schema.get("properties", {}).items()}
    if schema.get("type") == "array":
        return []
    if schema.get("type") == "string":
        return ""
    if schema.get("type") in {"number", "integer", "boolean", "null"}:
        return None
    if schema and all(isinstance(key, str) for key in schema) and not any(key in schema for key in ("description", "title", "$schema")):
        return {key: schema_template(value) if isinstance(value, dict) else None for key, value in schema.items()}
    return None


def contract_base(records: list[dict[str, Any]], sources: list[dict[str, Any]], reviews: list[dict[str, Any]],
                  changes: list[dict[str, Any]], stats: dict[str, Any], artifacts: dict[str, str], case_id: str, status: str) -> dict[str, Any]:
    main = {"records": records, "statistics": stats, "artifacts": artifacts}
    return {"case_id": case_id, "status": status, "results": main, "result": main, "main_result": main,
            "records": records, "cleaned_records": records, "sources": sources, "evidence": sources,
            "uncertainty": reviews, "uncertainties": reviews, "pending_review": reviews,
            "changes": changes, "change_records": changes, "statistics": stats, "summary": stats, "artifacts": artifacts,
            "reason": "all rows processed" if records else "no supported extraction records discovered"}


def merge_result(template: Any, base: dict[str, Any], additional_properties: bool = True) -> dict[str, Any]:
    if not isinstance(template, dict):
        return copy.deepcopy(base)
    result = copy.deepcopy(base) if additional_properties else {}
    for key, blank in template.items():
        if key not in base:
            result[key] = blank
        elif isinstance(blank, dict) and isinstance(base[key], dict):
            result[key] = deep_merge(blank, base[key])
        else:
            result[key] = copy.deepcopy(base[key])
    return result


def validate_contract(result: dict[str, Any], contract: Any) -> list[str]:
    if not isinstance(contract, dict):
        return []
    schema = contract
    if "fields" in contract:
        fields = contract["fields"]
        names = ([item if isinstance(item, str) else item.get("name") for item in fields] if isinstance(fields, list)
                 else list(fields) if isinstance(fields, dict) else [])
        return [f"missing required field: {name}" for name in names if isinstance(name, str) and name not in result]
    errors = []
    for name in schema.get("required", []):
        if name not in result:
            errors.append(f"missing required field: {name}")
    properties = schema.get("properties", {})
    for name, definition in properties.items():
        if name not in result or not isinstance(definition, dict):
            continue
        value = result[name]
        expected = definition.get("type")
        types = expected if isinstance(expected, list) else [expected] if expected else []
        if value is None and "null" not in types and types:
            errors.append(f"{name}: null requires explicit case-specific completion or an allowed null type")
            continue
        checks = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float, Decimal), "boolean": bool}
        for kind in types:
            if kind in checks and isinstance(value, checks[kind]) and not (kind in {"integer", "number"} and isinstance(value, bool)):
                break
        else:
            if types and any(kind in checks for kind in types):
                errors.append(f"{name}: expected {types}, got {type(value).__name__}")
        if "enum" in definition and value not in definition["enum"]:
            errors.append(f"{name}: value outside allowed enum")
    return errors


def run(args: argparse.Namespace) -> int:
    case_dir = Path(args.case_dir).resolve()
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    discovered = discover(case_dir)
    case_path = Path(args.case).resolve() if args.case else discovered["case"]
    task_path = Path(args.task).resolve() if args.task else discovered["task"]
    schema_path = Path(args.schema).resolve() if args.schema else discovered["schema"]
    case = read_json(case_path) if case_path else {}
    schema = read_json(schema_path) if schema_path else None
    default_rules = Path(__file__).resolve().parent.parent / "rules" / "default.v1.json"
    rule_paths = [default_rules] + [Path(path).resolve() for path in (args.rules or [])]
    rules = load_rules(rule_paths)
    if args.records:
        records_path = Path(args.records).resolve()
        if records_path.suffix.casefold() == ".jsonl":
            raw_rows = rows_from_jsonl(records_path, case_dir)
        elif records_path.suffix.casefold() in {".csv", ".tsv"}:
            raw_rows = rows_from_csv(records_path, case_dir)
        else:
            data = read_json(records_path)
            raw_rows = collect_embedded(data, records_path.name)
            if not raw_rows and isinstance(data, list) and all(isinstance(x, dict) for x in data):
                raw_rows = [{"raw": row, "input_file": records_path.name, "row_number": None, "record_index": i, "json_path": f"[{i}]"} for i, row in enumerate(data)]
    else:
        raw_rows = collect_embedded(case, case_path.name if case_path else "case.json")
        if not raw_rows:
            raw_rows = external_records(case, case_dir, case_dir)
    records, changes, reviews, unmapped = clean_rows(raw_rows, rules)
    duplicate_processing(records, changes, reviews, rules)
    sources = [record["source"] for record in records]
    stats = {"input_rows": len(records), "clean_rows": sum(r["status"] == "clean" for r in records),
             "review_rows": sum(r["status"] == "review" for r in records),
             "analysis_ready_rows": sum(r["analysis_ready"] for r in records),
             "confirmed_duplicate_rows_excluded": sum(r["duplicate_status"] == "confirmed_duplicate" for r in records),
             "duplicate_candidate_rows_retained": sum(r["duplicate_status"] == "candidate_duplicate" for r in records),
             "conflict_rows": sum(bool(r["conflict_group"]) for r in records),
             "unknown_unit_rows": sum(any(i["code"] == "unknown_unit" for i in r["issues"]) for r in records),
             "missing_value_rows": sum(r["value_kind"] == "missing" for r in records),
             "converted_rows": sum(bool(r["conversion_formula"]) for r in records),
             "unmapped_fields": unmapped, "cleaner_version": VERSION, "rules": rules["loaded_versions"]}
    artifacts = {"cleaned_table": "cleaned.csv", "analysis_ready_table": "analysis_ready.csv", "change_records": "changes.csv",
                 "review_queue": "review.csv", "unmapped_fields": "unmapped_fields.csv"}
    write_csv(output / "cleaned.csv", [flatten(r) for r in records])
    write_csv(output / "analysis_ready.csv", [flatten(r) for r in records if r["analysis_ready"]])
    write_csv(output / "changes.csv", changes, ["row_uid", "input_row_id", "field", "original_field", "original_value", "new_value", "action", "rule_id", "rule_version", "formula", "source"])
    write_csv(output / "review.csv", reviews, ["row_uid", "input_row_id", "status", "code", "message", "rule_id", "severity", "field", "duplicate_group", "conflict_group", "source"])
    write_csv(output / "unmapped_fields.csv", [{"field_name": name} for name in unmapped], ["field_name"])
    status = "unable_to_determine" if not records else "partial" if reviews else "success"
    case_id = str(case.get("case_id", case.get("id", case_dir.name))) if isinstance(case, dict) else case_dir.name
    base = contract_base(records, sources, reviews, changes, stats, artifacts, case_id, status)
    contract = find_contract(case, schema)
    template = schema_template(contract)
    additional = not (isinstance(contract, dict) and contract.get("additionalProperties") is False)
    result = merge_result(template, base, additional)
    if args.result_overrides:
        overrides = read_json(Path(args.result_overrides).resolve())
        if not isinstance(overrides, dict):
            raise CleanError("result overrides must be a JSON object")
        result = deep_merge(result, overrides)
    errors = validate_contract(result, contract)
    result["contract_validation"] = {"valid": not errors, "errors": errors}
    result["input_provenance"] = {"case_file": source_path(case_path, case_dir) if case_path else None,
                                  "task_file": source_path(task_path, case_dir) if task_path else None,
                                  "schema_file": source_path(schema_path, case_dir) if schema_path else None,
                                  "case_sha256": sha256(case_path) if case_path else None,
                                  "task_sha256": sha256(task_path) if task_path else None,
                                  "schema_sha256": sha256(schema_path) if schema_path else None}
    result["status"] = "partial" if errors and result["status"] == "success" else result["status"]
    (output / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"case_id": case_id, "status": result["status"], "statistics": stats, "contract_validation": result["contract_validation"]}, ensure_ascii=False, sort_keys=True))
    return 0 if records and not errors else 2


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--case-dir", default="/input", help="directory containing case.json, task.md, schema and/or tabular inputs")
    p.add_argument("--case", help="explicit case JSON path")
    p.add_argument("--task", help="explicit task Markdown path (recorded as evidence, not parsed as answers)")
    p.add_argument("--schema", help="explicit output contract or JSON Schema path")
    p.add_argument("--records", help="explicit CSV/TSV/JSONL/JSON records path")
    p.add_argument("--rules", action="append", help="versioned case-rule JSON overlay; repeatable and applied after defaults")
    p.add_argument("--result-overrides", help="grounded case-specific result fields to deep-merge into result.json")
    p.add_argument("--output", default="/app/output")
    return p


if __name__ == "__main__":
    try:
        raise SystemExit(run(parser().parse_args()))
    except CleanError as exc:
        print(json.dumps({"status": "unable_to_determine", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)

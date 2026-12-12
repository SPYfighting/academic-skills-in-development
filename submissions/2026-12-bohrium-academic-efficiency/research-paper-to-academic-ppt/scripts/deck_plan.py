#!/usr/bin/env python3
"""Validate the evidence-first page contract before building a deck."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from contract import load_json, write_json

EXACT_UNITS = {
    "M": "M", "m": "m", "mV": "mV", "V": "V", "uV": "uV", "µV": "uV", "μV": "uV",
    "Pa": "Pa", "kPa": "kPa", "MPa": "MPa", "mmHg": "mmHg",
    "nm": "nm", "um": "um", "µm": "um", "μm": "um", "mm": "mm", "cm": "cm", "km": "km",
    "mg": "mg", "g": "g", "kg": "kg", "Hz": "Hz", "kHz": "kHz", "MHz": "MHz", "rpm": "rpm",
    "°C": "°C", "°F": "°F", "%": "percent",
}
WORD_ALIASES = {
    "percent": "percent", "percentage": "percent",
    "s": "s", "sec": "s", "second": "s", "seconds": "s",
    "min": "min", "minute": "min", "minutes": "min",
    "h": "h", "hr": "h", "hour": "h", "hours": "h",
    "day": "day", "days": "day",
    "stage": "stage", "stages": "stage", "step": "step", "steps": "step",
    "study": "study", "studies": "study", "patient": "patient", "patients": "patient",
    "participant": "participant", "participants": "participant", "sample": "sample", "samples": "sample",
    "cell": "cell", "cells": "cell", "mouse": "mouse", "mice": "mouse",
    "cohort": "cohort", "cohorts": "cohort", "trial": "trial", "trials": "trial",
    "replicate": "replicate", "replicates": "replicate", "frame": "frame", "frames": "frame",
    "slice": "slice", "slices": "slice", "fold": "fold", "times": "fold", "celsius": "°C",
}
EXACT_PATTERN = "|".join(sorted((re.escape(key) for key in EXACT_UNITS), key=len, reverse=True))
WORD_PATTERN = "|".join(sorted((re.escape(key) for key in WORD_ALIASES), key=len, reverse=True))
UNIT_PATTERN = rf"(?:{EXACT_PATTERN}|(?i:{WORD_PATTERN}))"
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
EXPRESSION = rf"(?:Δ\s*|delta\s+)?{NUMBER}(?:\s*(?:-|–|—|to|±)\s*{NUMBER})?"
MEASUREMENT_RE = re.compile(rf"(?<![A-Za-z0-9_.])(?P<expr>{EXPRESSION})\s*(?P<unit>{UNIT_PATTERN})(?![A-Za-z])")
BARE_NUMBER_RE = re.compile(rf"(?<![A-Za-z0-9_.]){NUMBER}(?![A-Za-z])")
LABEL_NUMBER_RE = re.compile(r"\b(?:figure|fig\.?|table|page|section)\s*\d+[A-Za-z]?\b", re.IGNORECASE)


def normalize(text):
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def infer_input_dir(plan_path, evidence_index_path):
    candidates = [Path(plan_path).parent / "input", Path(evidence_index_path).parent.parent / "input", Path("/input")]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    return Path("/input")


def measurements(text):
    text = str(text)
    pairs = []
    spans = []
    for match in MEASUREMENT_RE.finditer(text):
        unit_text = match.group("unit")
        if unit_text in EXACT_UNITS:
            unit = EXACT_UNITS[unit_text]
        else:
            unit = WORD_ALIASES.get(unit_text.lower(), unit_text)
        expression = re.sub(r"\s+", "", match.group("expr").replace("Δ", "delta"))
        pairs.append((expression, unit))
        spans.append(match.span())
    stripped = list(text)
    for start, end in spans:
        stripped[start:end] = " " * (end - start)
    remainder = LABEL_NUMBER_RE.sub(" ", "".join(stripped))
    bare = BARE_NUMBER_RE.findall(remainder)
    return pairs, bare


def resolve_figure_path(value, input_root):
    input_root = Path(input_root).resolve()
    path = Path(str(value))
    if not path.is_absolute():
        path = input_root / path
    if path.is_symlink():
        raise ValueError("figure_path must not be a symlink: " + str(value))
    path = path.resolve()
    escaped = input_root != path and input_root not in path.parents
    if not path.is_file() or path.stat().st_size == 0:
        suffix = " (also escapes input directory)" if escaped else ""
        raise ValueError("figure_path does not exist or is empty: " + str(value) + suffix)
    if escaped:
        raise ValueError("figure_path escapes input directory: " + str(value))
    if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff"}:
        raise ValueError("figure_path is not a supported image: " + str(value))
    return str(path)


def _figure_aliases(label):
    label = str(label).strip()
    compact = re.sub(r"[^A-Za-z0-9]", "", label)
    aliases = {label, compact, compact.upper(), compact.lower()}
    match = re.search(r"(?:figure|fig|table)\s*(\d+|[A-Za-z])", label, re.IGNORECASE)
    if match:
        number = match.group(1)
        kind = "Table" if label.lower().startswith("table") else "Figure"
        aliases.update({f"{kind} {number}", f"{kind.upper()}{number}", f"{kind.lower()}_{number}"})
        aliases.add(f"{'TAB' if kind == 'Table' else 'FIG'}{number}")
    return aliases


def build_figure_index(evidence_index, evidence):
    index = {}
    for page in evidence_index.get("pages", []):
        text = str(page.get("text", ""))
        for match in re.finditer(r"\b(Figure|Fig\.?|Table)\s*(\d+|[A-Za-z])\b[^\n]*", text, re.IGNORECASE):
            label = f"{'Table' if match.group(1).lower().startswith('table') else 'Figure'} {match.group(2)}"
            for alias in _figure_aliases(label):
                index[alias] = {"label": label, "source": page.get("source"), "page": page.get("page"), "caption": match.group(0)}
    for item in evidence:
        if not isinstance(item, dict):
            continue
        if str(item.get("type", "")).lower() not in {"figure", "figure_caption", "table", "table_caption"}:
            continue
        quote = str(item.get("quote", ""))
        match = re.search(r"\b(Figure|Fig\.?|Table)\s*(\d+|[A-Za-z])\b", quote, re.IGNORECASE)
        label = f"{'Table' if match.group(1).lower().startswith('table') else 'Figure'} {match.group(2)}" if match else str(item.get("figure_id", item.get("id", "")))
        if not label:
            continue
        for alias in _figure_aliases(label):
            index[alias] = {"label": label, "source": item.get("source"), "page": item.get("page"), "caption": quote}
    return index


def validate_plan(plan, evidence_index, input_dir=None):
    errors, warnings = [], []
    if not isinstance(plan, dict):
        return ["plan must be an object"], [], {}
    pages = plan.get("pages")
    evidence = plan.get("evidence")
    if not isinstance(pages, list) or not pages:
        return ["pages must be a non-empty list"], [], {}
    if not isinstance(evidence, list):
        return ["evidence must be a list"], [], {}
    input_root = Path(input_dir).resolve() if input_dir else Path("/input")
    evidence_ids = [str(item.get("id", "")) for item in evidence if isinstance(item, dict)]
    if len(evidence_ids) != len(set(evidence_ids)):
        errors.append("evidence ids must be unique")
    evidence_by_id = {str(item.get("id")): item for item in evidence if isinstance(item, dict)}
    source_pages = {str(page.get("source")) + ":p" + str(page.get("page")): page for page in evidence_index.get("pages", [])}
    figure_index = build_figure_index(evidence_index, evidence)
    slide_limit = plan.get("slide_limit")
    if slide_limit is not None and len(pages) > int(slide_limit):
        errors.append(f"page count {len(pages)} exceeds slide_limit {slide_limit}")
    page_ids = [str(page.get("page_id", page.get("id", ""))) for page in pages]
    if len(page_ids) != len(set(page_ids)):
        errors.append("page ids must be unique")
    mapping = []
    for index, page in enumerate(pages, 1):
        page_id = str(page.get("page_id", page.get("id", f"p{index}")))
        claim = str(page.get("claim", "")).strip()
        title = str(page.get("title", "")).strip()
        bullets = page.get("bullets", [])
        notes = str(page.get("notes", "")).strip()
        page_evidence = page.get("evidence_ids", [])
        if not claim:
            errors.append(f"{page_id}: claim is empty")
        if not title:
            errors.append(f"{page_id}: title is empty")
        if not isinstance(bullets, list) or not bullets:
            errors.append(f"{page_id}: bullets must be a non-empty list")
        if len(notes) < 20:
            errors.append(f"{page_id}: notes are missing or too short")
        elif normalize(notes) in {normalize(title), normalize(" ".join(map(str, bullets)))}:
            errors.append(f"{page_id}: notes repeat slide text")
        if not page_evidence:
            errors.append(f"{page_id}: no evidence_ids")
        quotes = []
        for evidence_id in page_evidence:
            item = evidence_by_id.get(str(evidence_id))
            if item is None:
                errors.append(f"{page_id}: unknown evidence_id {evidence_id}")
                continue
            quote = str(item.get("quote", "")).strip()
            source = str(item.get("source", ""))
            if not quote:
                errors.append(f"{page_id}: evidence {evidence_id} has no quote")
            quotes.append(quote)
            page_key = source + ":p" + str(item.get("page", ""))
            source_page = source_pages.get(page_key)
            if source_page is None:
                errors.append(f"{page_id}: evidence {evidence_id} does not match an indexed PDF page")
            elif normalize(quote) not in normalize(source_page.get("text", "")):
                errors.append(f"{page_id}: evidence {evidence_id} quote not found on {page_key}")
        slide_text = " ".join([title, claim] + [str(item) for item in bullets] + [notes])
        slide_pairs, slide_bare = measurements(slide_text)
        evidence_pairs, evidence_bare = measurements(" ".join(quotes))
        missing_pairs = sorted(set(slide_pairs) - set(evidence_pairs))
        if missing_pairs:
            errors.append(f"{page_id}: numbers not supported by cited evidence (number-unit pairs): {missing_pairs}")
        if slide_bare:
            unsupported_bare = sorted(set(slide_bare) - set(evidence_bare))
            if unsupported_bare:
                errors.append(f"{page_id}: numbers without parseable units or evidence support: {unsupported_bare}")
            else:
                warnings.append(f"{page_id}: bare numbers are supported by evidence but have no parseable unit")
        for figure_id in page.get("figure_ids", []):
            if not any(str(figure_id) == alias or str(figure_id).upper() == alias.upper() for alias in figure_index):
                errors.append(f"{page_id}: unknown figure_id {figure_id}")
        resolved_figure_path = None
        figure_path = page.get("figure_path")
        if figure_path:
            try:
                resolved_figure_path = resolve_figure_path(figure_path, input_root)
            except Exception as exc:
                errors.append(f"{page_id}: {exc}")
        mapping.append({"page": index, "page_id": page_id, "claim": claim, "evidence_ids": list(page_evidence),
                        "figure_ids": page.get("figure_ids", []), "notes": notes,
                        "resolved_figure_path": resolved_figure_path})
    if len(pages) > 20:
        warnings.append("more than 20 slides may exceed the fixed talk time; preserve evidence and record the risk")
    return errors, warnings, mapping


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--evidence-index", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--input-dir")
    args = parser.parse_args(argv)
    try:
        plan, evidence_index = load_json(args.plan), load_json(args.evidence_index)
        input_dir = Path(args.input_dir) if args.input_dir else infer_input_dir(args.plan, args.evidence_index)
        errors, warnings, mapping = validate_plan(plan, evidence_index, input_dir)
    except Exception as exc:
        errors, warnings, mapping = [f"{type(exc).__name__}: {exc}"], [], {}
    write_json(args.output, {"ok": not errors, "errors": errors, "warnings": warnings, "evidence_map": mapping})
    print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings, "pages": len(mapping)}, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

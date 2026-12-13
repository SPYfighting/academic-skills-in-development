#!/usr/bin/env python3
"""Validate page-level evidence cards and scientific claims before PPT building."""
from __future__ import annotations

import argparse
import hashlib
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
    "percent": "percent", "percentage": "percent", "percentage points": "percentage_points",
    "s": "s", "sec": "s", "second": "s", "seconds": "s", "min": "min", "minute": "min", "minutes": "min",
    "h": "h", "hr": "h", "hour": "h", "hours": "h", "day": "day", "days": "day",
    "stage": "stage", "stages": "stage", "step": "step", "steps": "step", "study": "study", "studies": "study",
    "patient": "patient", "patients": "patient", "participant": "participant", "participants": "participant",
    "sample": "sample", "samples": "sample", "cell": "cell", "cells": "cell", "mouse": "mouse", "mice": "mouse",
    "cohort": "cohort", "cohorts": "cohort", "trial": "trial", "trials": "trial", "replicate": "replicate",
    "replicates": "replicate", "frame": "frame", "frames": "frame", "slice": "slice", "slices": "slice",
    "fold": "fold", "times": "fold", "celsius": "°C",
}
EXACT_PATTERN = "|".join(sorted((re.escape(key) for key in EXACT_UNITS), key=len, reverse=True))
WORD_PATTERN = "|".join(sorted((re.escape(key) for key in WORD_ALIASES), key=len, reverse=True))
UNIT_PATTERN = rf"(?:{EXACT_PATTERN}|(?i:{WORD_PATTERN}))"
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
EXPRESSION = rf"(?:Δ\s*|delta\s+)?{NUMBER}(?:\s*(?:-|–|—|to|±)\s*{NUMBER})?"
MEASUREMENT_RE = re.compile(rf"(?<![A-Za-z0-9_.])(?P<expr>{EXPRESSION})\s*(?P<unit>{UNIT_PATTERN})(?![A-Za-z])")
BARE_NUMBER_RE = re.compile(rf"(?<![A-Za-z0-9_.]){NUMBER}(?![A-Za-z])")
LABEL_NUMBER_RE = re.compile(r"\b(?:figure|fig\.?|table|page|section)\s*\d+[A-Za-z]?\b", re.IGNORECASE)
FIGURE_LABEL_RE = re.compile(r"\b(Figure|Fig\.?|Table)\s*(\d+|[A-Za-z])\b", re.IGNORECASE)
CAUSAL_RE = re.compile(
    r"\b(?:causes?|caused|causing|drives?|drove|driven by|leads? to|led to|results? in|resulted in|due to|because of)\b",
    re.IGNORECASE,
)
PAPER_SECTIONS = ("question", "method", "result", "limitation")
VALIDATION_MODE = "v2-paper-coverage-evidence-gate"


def normalize(text):
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def content_hash(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def infer_input_dir(plan_path, evidence_index_path):
    candidates = [Path(plan_path).parent / "input", Path(evidence_index_path).parent.parent / "input", Path("/input")]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    return Path("/input")


def measurements(text):
    text = str(text)
    pairs, spans = [], []
    for match in MEASUREMENT_RE.finditer(text):
        unit_text = match.group("unit")
        unit = EXACT_UNITS[unit_text] if unit_text in EXACT_UNITS else WORD_ALIASES.get(unit_text.lower(), unit_text)
        expression = re.sub(r"\s+", "", match.group("expr").replace("Δ", "delta"))
        pairs.append((expression, unit))
        spans.append(match.span())
    stripped = list(text)
    for start, end in spans:
        stripped[start:end] = " " * (end - start)
    remainder = LABEL_NUMBER_RE.sub(" ", "".join(stripped))
    return pairs, BARE_NUMBER_RE.findall(remainder)


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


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


def canonical_label(label):
    match = FIGURE_LABEL_RE.search(str(label))
    if match:
        kind = "Table" if match.group(1).lower().startswith("table") else "Figure"
        return f"{kind} {match.group(2).upper()}"
    compact = re.sub(r"[^A-Za-z0-9]", "", str(label)).upper()
    match = re.fullmatch(r"(FIG|FIGURE|TAB|TABLE)(\d+|[A-Z])", compact)
    if match:
        return ("Table " if match.group(1) in {"TAB", "TABLE"} else "Figure ") + match.group(2)
    return None


def _figure_aliases(label):
    canonical = canonical_label(label)
    if not canonical:
        return {str(label)}
    kind, number = canonical.split(" ", 1)
    short = "TAB" if kind == "Table" else "FIG"
    return {canonical, canonical.lower(), canonical.upper(), f"{short}{number}", f"{short}_{number}",
            f"{kind.lower()}_{number}", f"{kind}{number}", f"{kind.lower()}{number}"}


def labels_in(text):
    return {canonical_label(match.group(0)) for match in FIGURE_LABEL_RE.finditer(str(text))}


def build_figure_index(evidence_index, evidence):
    index = {}
    for page in evidence_index.get("pages", []):
        text = str(page.get("text", ""))
        for match in FIGURE_LABEL_RE.finditer(text):
            label = canonical_label(match.group(0))
            for alias in _figure_aliases(label):
                index[alias] = {"label": label, "source": page.get("source"), "page": page.get("page"),
                                "caption": match.group(0)}
    for item in evidence:
        if not isinstance(item, dict):
            continue
        for label in labels_in(item.get("quote", "")):
            for alias in _figure_aliases(label):
                index[alias] = {"label": label, "source": item.get("source"), "page": item.get("page"),
                                "caption": item.get("quote", "")}
    return index


def build_figure_asset_index(evidence_index):
    index = {}
    for asset in evidence_index.get("figure_assets", []):
        if not isinstance(asset, dict):
            continue
        canonical = canonical_label(asset.get("figure_id", ""))
        if canonical:
            index.setdefault(canonical, []).append(asset)
    return index


def validate_figure_manifest(evidence_index, figure_manifest, input_dir):
    """Fail closed unless both manifests and the current source bytes agree."""
    errors = []
    if not isinstance(figure_manifest, dict) or not isinstance(figure_manifest.get("assets"), list):
        return ["figure_manifest.json must contain an assets list"]
    indexed_assets = evidence_index.get("figure_assets")
    if not isinstance(indexed_assets, list):
        return ["evidence_index.figure_assets must be a list"]
    manifest_assets = figure_manifest["assets"]
    fields = ("figure_id", "path", "sha256")
    manifest_projection = [{key: item.get(key) for key in fields} if isinstance(item, dict) else None
                           for item in manifest_assets]
    indexed_projection = [{key: item.get(key) for key in fields} if isinstance(item, dict) else None
                          for item in indexed_assets]
    if manifest_projection != indexed_projection:
        errors.append("figure_manifest and evidence_index.figure_assets differ in figure_id/path/SHA-256")
    for position, asset in enumerate(manifest_assets, 1):
        if not isinstance(asset, dict):
            errors.append(f"figure_manifest asset {position} must be an object")
            continue
        try:
            path = resolve_figure_path(asset.get("path", ""), input_dir)
            actual_sha256 = file_sha256(path)
            if asset.get("sha256") != actual_sha256:
                errors.append(f"figure_manifest asset {asset.get('figure_id')}: actual image SHA-256 mismatch")
        except Exception as exc:
            errors.append(f"figure_manifest asset {asset.get('figure_id')}: {exc}")
    return errors


def coverage_summary(coverage):
    """Summarize explicit source-bounded coverage without inferring absent science."""
    coverage = coverage if isinstance(coverage, dict) else {}
    return {
        "all_four_sections_accounted_for": all(section in coverage for section in PAPER_SECTIONS),
        "covered_sections": [section for section in PAPER_SECTIONS
                             if isinstance(coverage.get(section), dict) and coverage[section].get("status") == "covered"],
        "limited_sections": [section for section in PAPER_SECTIONS
                             if isinstance(coverage.get(section), dict) and coverage[section].get("status") == "limited"],
        "absence_detection": "declared after source review; the lexical gate does not prove a section is absent",
    }


def validate_paper_coverage(plan, pages, evidence_by_id):
    """Require every question/method/result/limitation section to be covered or limited."""
    errors, warnings = [], []
    coverage = plan.get("paper_coverage")
    if not isinstance(coverage, dict):
        return ["paper_coverage must explicitly declare question, method, result, and limitation"], warnings
    page_by_id = {str(page.get("page_id", page.get("id", ""))): page for page in pages}
    role_page_ids = {section: [str(page.get("page_id", page.get("id", ""))) for page in pages
                               if str(page.get("slide_role", "")).lower() == section]
                     for section in PAPER_SECTIONS}
    for section in PAPER_SECTIONS:
        record = coverage.get(section)
        if not isinstance(record, dict):
            errors.append(f"paper_coverage.{section} must be an object with status covered or limited")
            continue
        status = record.get("status")
        page_ids = record.get("page_ids", [])
        evidence_ids = record.get("evidence_ids", [])
        if not isinstance(page_ids, list) or not isinstance(evidence_ids, list):
            errors.append(f"paper_coverage.{section}: page_ids and evidence_ids must be lists")
            continue
        page_ids = [str(item) for item in page_ids]
        evidence_ids = [str(item) for item in evidence_ids]
        if len(page_ids) != len(set(page_ids)) or len(evidence_ids) != len(set(evidence_ids)):
            errors.append(f"paper_coverage.{section}: duplicate page/evidence IDs are not allowed")
        if status == "covered":
            if not page_ids or not evidence_ids:
                errors.append(f"paper_coverage.{section}: covered requires page_ids and source evidence_ids")
            if set(page_ids) != set(role_page_ids[section]):
                errors.append(f"paper_coverage.{section}: covered page_ids must exactly match all {section} slides")
            for page_id in page_ids:
                page = page_by_id.get(page_id)
                if page is None:
                    errors.append(f"paper_coverage.{section}: unknown page_id {page_id}")
                elif str(page.get("slide_role", "")).lower() != section:
                    errors.append(f"paper_coverage.{section}: {page_id} has a different slide_role")
            union = {str(item) for page_id in page_ids if page_id in page_by_id
                     for item in page_by_id[page_id].get("evidence_ids", [])}
            for evidence_id in evidence_ids:
                if evidence_id not in evidence_by_id:
                    errors.append(f"paper_coverage.{section}: unknown evidence_id {evidence_id}")
                if evidence_id not in union:
                    errors.append(f"paper_coverage.{section}: evidence_id {evidence_id} is detached from its coverage pages")
            if not set(union).issubset(set(evidence_ids)):
                errors.append(f"paper_coverage.{section}: coverage omits evidence IDs used by its pages")
        elif status == "limited":
            reason = str(record.get("reason", "")).strip()
            if len(reason) < 8:
                errors.append(f"paper_coverage.{section}: limited requires a truthful source-scope reason")
            if page_ids or evidence_ids or role_page_ids[section]:
                errors.append(f"paper_coverage.{section}: limited cannot declare pages/evidence or contain a {section} slide")
            else:
                warnings.append({"type": "paper_section_limited", "section": section, "reason": reason})
        else:
            errors.append(f"paper_coverage.{section}: status must be covered or limited")
    return errors, warnings


def validate_plan(plan, evidence_index, input_dir=None, figure_manifest=None):
    """Validate complete source-provided paper coverage and page-level evidence cards.

    The v1 numeric/unit, figure-label, causal-scope, and source-byte gates are unchanged.
    Missing sections are explicit limitations; this gate never invents their content.
    """
    errors, warnings = [], []
    if not isinstance(plan, dict):
        return ["plan must be an object"], [], []
    pages, evidence = plan.get("pages"), plan.get("evidence")
    if not isinstance(pages, list) or not pages:
        return ["pages must be a non-empty list"], [], []
    if not isinstance(evidence, list):
        return ["evidence must be a list"], [], []
    input_root = Path(input_dir).resolve() if input_dir else Path("/input")
    errors.extend(validate_figure_manifest(evidence_index, figure_manifest, input_root))
    evidence_ids = [str(item.get("id", "")) for item in evidence if isinstance(item, dict)]
    if len(evidence_ids) != len(set(evidence_ids)):
        errors.append("evidence ids must be unique")
    evidence_by_id = {str(item.get("id")): item for item in evidence if isinstance(item, dict)}
    coverage_errors, coverage_warnings = validate_paper_coverage(plan, pages, evidence_by_id)
    errors.extend(coverage_errors)
    warnings.extend(coverage_warnings)
    source_pages = {str(page.get("source")) + ":p" + str(page.get("page")): page
                    for page in evidence_index.get("pages", [])}
    figure_index = build_figure_index(evidence_index, evidence)
    figure_asset_index = build_figure_asset_index(evidence_index)
    slide_limit = plan.get("slide_limit")
    if slide_limit is not None and len(pages) > int(slide_limit):
        errors.append(f"page count {len(pages)} exceeds slide_limit {slide_limit}")
    page_ids = [str(page.get("page_id", page.get("id", ""))) for page in pages]
    if len(page_ids) != len(set(page_ids)):
        errors.append("page ids must be unique")
    mapping = []
    for index, page in enumerate(pages, 1):
        page_id = str(page.get("page_id", page.get("id", f"p{index}")))
        claim, title = str(page.get("claim", "")).strip(), str(page.get("title", "")).strip()
        bullets, notes = page.get("bullets", []), str(page.get("notes", "")).strip()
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
        quotes, cards = [], []
        for evidence_id in page_evidence:
            item = evidence_by_id.get(str(evidence_id))
            if item is None:
                errors.append(f"{page_id}: unknown evidence_id {evidence_id}")
                continue
            quote, source = str(item.get("quote", "")).strip(), str(item.get("source", ""))
            if not quote:
                errors.append(f"{page_id}: evidence {evidence_id} has no quote")
            quotes.append(quote)
            page_key = source + ":p" + str(item.get("page", ""))
            source_page = source_pages.get(page_key)
            if source_page is None:
                errors.append(f"{page_id}: evidence {evidence_id} does not match an indexed PDF page")
            elif normalize(quote) not in normalize(source_page.get("text", "")):
                errors.append(f"{page_id}: evidence {evidence_id} quote not found on {page_key}")
            card = dict(item)
            card["source_quote_or_value"] = quote
            cards.append(card)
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
        if CAUSAL_RE.search(slide_text) and not any(CAUSAL_RE.search(quote) for quote in quotes):
            errors.append(f"{page_id}: causal claim not supported by cited evidence; reduce causal wording or cite a causal statement")
        quoted_labels = set().union(*(labels_in(quote) for quote in quotes)) if quotes else set()
        slide_labels = labels_in(slide_text)
        for label in sorted(slide_labels - quoted_labels):
            errors.append(f"{page_id}: figure/table reference {label} is absent from this page's cited evidence")
        canonical_figure_ids = []
        for figure_id in page.get("figure_ids", []):
            canonical = canonical_label(figure_id)
            if not canonical or not any(str(figure_id).lower() == alias.lower() for alias in figure_index):
                errors.append(f"{page_id}: unknown figure_id {figure_id}")
                continue
            canonical_figure_ids.append(canonical)
            if canonical not in quoted_labels:
                errors.append(f"{page_id}: figure_id {figure_id} is not supported by this page's cited evidence")
        resolved_figure_path = None
        asset_binding = {"figure_ids": page.get("figure_ids", []), "resolved_figure_path": None,
                         "policy": "manifest figure_id + actual path + SHA-256; source bytes only",
                         "visual_semantic_recognition": False}
        figure_path = page.get("figure_path")
        if figure_path:
            if len(canonical_figure_ids) != 1:
                errors.append(f"{page_id}: figure_path requires exactly one source-bound figure_id; no substitute/placeholder figure is allowed")
            try:
                resolved_figure_path = resolve_figure_path(figure_path, input_root)
                asset_binding["resolved_figure_path"] = resolved_figure_path
            except Exception as exc:
                errors.append(f"{page_id}: {exc}")
            if len(canonical_figure_ids) == 1:
                canonical = canonical_figure_ids[0]
                assets = figure_asset_index.get(canonical, [])
                if len(assets) != 1:
                    errors.append(f"{page_id}: figure_id {canonical} must have exactly one extraction/manifest asset binding; found {len(assets)}")
                else:
                    asset = assets[0]
                    asset_binding.update({"figure_id": canonical, "manifest_path": asset.get("path"),
                                          "expected_sha256": asset.get("sha256"),
                                          "binding_origin": asset.get("binding_origin")})
                    try:
                        manifest_path = resolve_figure_path(asset.get("path", ""), input_root)
                        if resolved_figure_path and Path(manifest_path) != Path(resolved_figure_path):
                            errors.append(f"{page_id}: figure_id {canonical} is bound to {asset.get('path')}, not requested figure_path {figure_path}")
                    except Exception as exc:
                        errors.append(f"{page_id}: invalid manifest asset for {canonical}: {exc}")
                    if resolved_figure_path:
                        actual_sha256 = file_sha256(resolved_figure_path)
                        asset_binding["actual_sha256"] = actual_sha256
                        if str(asset.get("sha256", "")).lower() != actual_sha256:
                            errors.append(f"{page_id}: figure asset SHA-256 mismatch for {canonical}; image replacement or manifest hash tampering is rejected")
        content = {"title": title, "claim": claim, "bullets": bullets, "notes": notes,
                   "evidence_ids": list(page_evidence), "figure_ids": list(page.get("figure_ids", []))}
        mapping.append({
            "page": index, "page_id": page_id, "slide_role": page.get("slide_role", "unspecified"),
            "paper_section": page.get("slide_role") if page.get("slide_role") in PAPER_SECTIONS else None,
            "coverage_status": (plan.get("paper_coverage", {}).get(page.get("slide_role"), {}) or {}).get("status"),
            "claim": claim, "evidence_ids": list(page_evidence), "evidence_cards": cards,
            "figure_ids": page.get("figure_ids", []),
            "asset_binding": asset_binding,
            "uncertainty": page.get("uncertainty") or [card.get("uncertainty") for card in cards if card.get("uncertainty")],
            "notes": notes, "claim_sha256": hashlib.sha256(claim.encode("utf-8")).hexdigest(),
            "page_content_sha256": content_hash(content), "resolved_figure_path": resolved_figure_path,
        })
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
        figure_manifest = load_json(Path(args.evidence_index).parent / "figure_manifest.json")
        input_dir = Path(args.input_dir) if args.input_dir else infer_input_dir(args.plan, args.evidence_index)
        errors, warnings, mapping = validate_plan(plan, evidence_index, input_dir, figure_manifest)
    except Exception as exc:
        errors, warnings, mapping, plan = [f"{type(exc).__name__}: {exc}"], [], [], {}
    write_json(args.output, {"ok": not errors, "validation_mode": VALIDATION_MODE,
                             "errors": errors, "warnings": warnings, "evidence_map": mapping,
                             "paper_coverage": plan.get("paper_coverage"),
                             "coverage_summary": coverage_summary(plan.get("paper_coverage"))})
    print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings, "pages": len(mapping)},
                     ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

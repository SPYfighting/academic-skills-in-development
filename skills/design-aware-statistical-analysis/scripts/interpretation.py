#!/usr/bin/env python3
"""Bind cautious per-analysis interpretation cards to existing statistical values.

This module performs no statistical calculation and infers no design, unit, pairing,
endpoint valence, exclusion rule, or method. Directions are arithmetic only.
"""
from __future__ import annotations

import copy
import json


SCHEMA_VERSION = "analysis-interpretation/v1"


def _confidence(result):
    for container in (result.get("estimate"), result.get("effect_size")):
        if isinstance(container, dict) and isinstance(container.get("ci"), dict):
            value = container["ci"].get("confidence")
            if isinstance(value, (int, float)) and 0 < value < 1:
                return float(value)
    return 0.95


def _p_interpretation(result, confidence):
    p = result.get("p_value")
    status = result.get("status")
    if p is None:
        category = "not_applicable" if result.get("type") == "descriptive" else "not_estimable"
        return {"alpha": 1 - confidence, "category": category,
                "statement": "No p-value-based claim is available."}
    alpha = 1 - confidence
    if p < alpha:
        return {"alpha": alpha, "category": "below_alpha",
                "statement": "The p-value is below the stated alpha; this does not prove practical importance or causation."}
    return {"alpha": alpha, "category": "at_or_above_alpha",
            "statement": "The p-value is at or above the stated alpha; this does not establish equivalence or absence of an effect."}


def _directions(result):
    kind = result.get("type")
    effect = result.get("effect_size") or {}
    estimate = result.get("estimate") or {}
    estimate_direction = "not_applicable"
    effect_direction = effect.get("direction") or "not_applicable"
    if kind == "independent_groups":
        groups = result.get("groups") or []
        if len(groups) == 2:
            estimate_direction = f"{groups[0]} minus {groups[1]}; group order is explicit"
        else:
            estimate_direction = "No single omnibus direction; use each exported pairwise contrast label"
            effect_direction = effect.get("direction") or "Nonnegative omnibus effect; no group-direction claim"
    elif kind == "paired":
        estimate_direction = "after minus before"
        if effect and not effect.get("direction"):
            effect_direction = "Positive values indicate after-minus-before differences in the stated direction"
    elif kind == "correlation":
        estimate_direction = "not_applicable"
        value = effect.get("value")
        method = result.get("method")
        if value is None:
            effect_direction = "not_estimable"
        elif value > 0:
            effect_direction = f"Positive {method}: larger x tends to accompany larger y"
        elif value < 0:
            effect_direction = f"Negative {method}: larger x tends to accompany smaller y"
        else:
            effect_direction = f"Zero observed {method}; no directional association observed"
    elif kind == "categorical":
        estimate_direction = "Uses the exported contingency-table row/column order; no endpoint valence is inferred"
        effect_direction = "Cramer's V is nonnegative and has no directional interpretation"
    elif kind == "descriptive":
        estimate_direction = "not_applicable"
        effect_direction = "not_applicable"
    elif result.get("status") == "failed":
        estimate_direction = "not_estimable"
        effect_direction = "not_estimable"
    if estimate and "name" in estimate and estimate_direction == "not_applicable":
        estimate_direction = "See the exported estimate name and design; no endpoint valence is inferred"
    if effect and effect.get("value") is not None and effect_direction == "not_applicable":
        effect_direction = "See the effect-size definition; no endpoint valence is inferred"
    return {"estimate": estimate_direction, "effect_size": effect_direction}


def _units(result):
    kind = result.get("type")
    estimate = result.get("estimate") or {}
    effect = result.get("effect_size") or {}
    units = {"outcome": result.get("unit"), "estimate": estimate.get("unit"),
             "effect_size": "dimensionless" if effect else "not_applicable",
             "x": None, "y": None, "descriptive": result.get("units")}
    if kind == "correlation":
        source = result.get("units") or {}
        units.update({"x": source.get("x"), "y": source.get("y"),
                      "outcome": "not_applicable", "estimate": "not_applicable"})
    elif kind == "categorical":
        units.update({"outcome": "category counts", "estimate": "dimensionless" if estimate else "not_applicable"})
    elif kind == "descriptive":
        units.update({"outcome": "see descriptive mapping", "estimate": "not_applicable"})
    elif result.get("status") == "failed":
        units.update({"outcome": "not_available_after_failure", "estimate": "not_available_after_failure",
                      "effect_size": "not_available_after_failure"})
    return units


def _fmt(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _narrative(result, directions, units, p_interpretation):
    status = result.get("status")
    if status == "failed":
        return ("Analysis failed; no inferential or domain interpretation is available. "
                "Inspect the recorded error and do not treat missing output as a null finding.")
    if result.get("type") == "descriptive":
        return (f"Descriptive summary only: {len(result.get('rows') or [])} group-variable rows. "
                f"Units are the declared mapping {_fmt(units.get('descriptive') or {})}; "
                "no hypothesis test, practical-importance, or causal claim is implied.")
    chunks = []
    if status == "limited":
        chunks.append("Limited analysis: " + " ".join(result.get("warnings") or ["the requested inference is not estimable."]))
        chunks.append("Null statistic or p-value fields mean not estimable, not evidence of no effect.")
    else:
        chunks.append(f"Method: {result.get('method')}. {p_interpretation['statement']}")
    estimate = result.get("estimate") or {}
    if estimate.get("value") is not None:
        unit = estimate.get("unit") or "unit unconfirmed"
        chunks.append(f"Estimate {estimate.get('name')}={estimate['value']:.6g} {unit}; "
                      f"arithmetic direction: {directions['estimate']}; CI={_fmt(estimate.get('ci'))}.")
    effect = result.get("effect_size") or {}
    if effect.get("value") is not None:
        chunks.append(f"Effect {effect.get('name')}={effect['value']:.6g} (dimensionless); "
                      f"direction: {directions['effect_size']}; CI={_fmt(effect.get('ci'))}.")
    additional = result.get("additional_effect") or {}
    if additional.get("value") is not None:
        chunks.append(f"Additional effect {additional.get('name')}={additional['value']:.6g} (dimensionless); "
                      f"uses the exported table order; CI={_fmt(additional.get('ci'))}.")
    if result.get("unit") is None and result.get("type") in ("paired", "independent_groups"):
        chunks.append("The outcome unit is unconfirmed; domain interpretation remains limited.")
    chunks.append("Confidence intervals describe estimate uncertainty, not individual-value ranges; "
                  "use association language unless the actual design supports causation.")
    return " ".join(chunks)


def build_interpretation_record(analysis_id, result):
    """Return a card whose numeric payloads are exact copies of the current result."""
    confidence = _confidence(result)
    p_interpretation = _p_interpretation(result, confidence)
    directions = _directions(result)
    units = _units(result)
    return {
        "schema_version": SCHEMA_VERSION,
        "analysis_id": str(analysis_id),
        "type": result.get("type"),
        "status": result.get("status"),
        "method": result.get("method"),
        "statistic": copy.deepcopy(result.get("statistic")),
        "df": copy.deepcopy(result.get("df")),
        "p_value": copy.deepcopy(result.get("p_value")),
        "estimate": copy.deepcopy(result.get("estimate")),
        "effect_size": copy.deepcopy(result.get("effect_size")),
        "additional_effect": copy.deepcopy(result.get("additional_effect")),
        "confidence": confidence,
        "direction": directions,
        "units": units,
        "p_value_interpretation": p_interpretation,
        "warnings": copy.deepcopy(result.get("warnings") or []),
        "narrative": _narrative(result, directions, units, p_interpretation),
        "source_analysis": f"analysis/{analysis_id}.json",
        "scope": "Arithmetic direction and numerical interpretation only; no endpoint valence, design, unit, pairing, method, practical-importance, or causal inference is added.",
    }

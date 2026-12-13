"""Executable recomputation witnesses built from deterministic check results.

This module only renders evidence around formula_core's existing evaluation. It
never evaluates a second expression, invents missing values, or treats symbolic
simplification as experimental validation.
"""
from __future__ import annotations

import ast
import math
import re

from unit_core import parse_unit


SCOPE_NOTE = (
    "Deterministic arithmetic and dimensional recomputation only; "
    "not experimental validation and not proof of a scientific claim."
)


def _number(value):
    """Stable, round-trippable number rendering for human-readable steps."""
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    return format(float(value), ".17g")


def _display_si_unit(original_unit, parsed):
    """Readable SI label; the dimensional normalized field remains unchanged."""
    if abs(parsed["scale"] - 1.0) <= 1e-12:
        return str(original_unit)
    return re.sub(r"\^1(?!\d)", "", parsed["normalized"])


def _reason_code(message):
    text = str(message).lower()
    if "division by zero" in text:
        return "division_by_zero"
    if "logarithm requires a positive argument" in text or "math domain error" in text:
        return "domain_error"
    if "addition/subtraction requires matching dimensions" in text:
        return "dimensional_inconsistency"
    if "expected_unit is required" in text:
        return "missing_expected_unit"
    if "unknown unit" in text or "unsupported unit token" in text or "unit is missing" in text:
        return "unknown_or_missing_unit"
    if "unknown variable" in text or "'value'" in text:
        return "missing_numeric_input"
    if "non-finite" in text:
        return "non_finite_result"
    return "evaluation_unavailable"


def _domain_reason(message):
    text = str(message)
    if "math domain error" in text.lower():
        return (
            "A real-valued function argument is outside its domain (for example, "
            "sqrt requires a non-negative argument); original evaluator error: " + text
        )
    return text


def _input_witnesses(variables):
    inputs = []
    conversion_issues = []
    if not isinstance(variables, dict):
        return inputs, ["variables must be an object"]
    for symbol, spec in variables.items():
        if not isinstance(spec, dict):
            inputs.append({
                "symbol": symbol,
                "original_value": None,
                "original_unit": None,
                "si_value": None,
                "si_unit": None,
                "conversion_status": "unable_to_determine",
                "conversion_issue": "variable specification must be an object",
            })
            conversion_issues.append("%s: variable specification must be an object" % symbol)
            continue
        original_value = spec.get("value")
        original_unit = spec.get("unit", "1")
        item = {
            "symbol": symbol,
            "original_value": original_value,
            "original_unit": original_unit,
            "si_value": None,
            "si_unit": None,
            "conversion_status": "unable_to_determine",
        }
        try:
            if original_value is None or isinstance(original_value, bool):
                raise ValueError("numeric value is missing or not a number")
            numeric_value = float(original_value)
            if not math.isfinite(numeric_value):
                raise ValueError("numeric value is non-finite")
            unit = parse_unit(original_unit)
            display_unit = _display_si_unit(original_unit, unit)
            item.update({
                "si_value": numeric_value * unit["scale"],
                "si_unit": unit["normalized"],
                "si_display_unit": display_unit,
                "si_scale": unit["scale"],
                "conversion_status": "converted",
                "conversion_step": "%s %s = %s × %s %s = %s %s" % (
                    _number(original_value), original_unit, _number(original_value),
                    _number(unit["scale"]), display_unit,
                    _number(numeric_value * unit["scale"]), display_unit,
                ),
            })
        except Exception as exc:
            item["conversion_issue"] = str(exc)
            conversion_issues.append("%s: %s" % (symbol, exc))
        inputs.append(item)
    return inputs, conversion_issues


def _si_substitution(expression, inputs):
    """Render SI substitution without executing the rendered expression."""
    values = {
        item["symbol"]: item["si_value"]
        for item in inputs
        if item.get("conversion_status") == "converted"
    }
    unresolved = []

    class ReplaceNames(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in values:
                return ast.copy_location(ast.Constant(value=values[node.id]), node)
            unresolved.append(node.id)
            return node

    try:
        tree = ast.parse(expression or "", mode="eval")
        rendered = ast.unparse(ReplaceNames().visit(tree))
        return {
            "status": "rendered" if not unresolved else "partial",
            "original_expression": expression,
            "si_expression": rendered,
            "bindings": [
                {"symbol": item["symbol"], "value_si": item["si_value"], "unit_si": item["si_unit"]}
                for item in inputs if item.get("conversion_status") == "converted"
            ],
            "unresolved_symbols": sorted(set(unresolved)),
            "note": "The SI expression is a witness rendering; formula_core remains the sole evaluator.",
        }
    except Exception as exc:
        return {
            "status": "unable_to_determine",
            "original_expression": expression,
            "si_expression": None,
            "bindings": [],
            "reason": str(exc),
        }


def _calculation_steps(trace):
    steps = []
    for index, item in enumerate(trace or [], 1):
        step = {
            "step": index,
            "expression": item.get("expression"),
            "value_si": item.get("value"),
            "unit": item.get("unit"),
            "step_type": "input_lookup" if "original_value" in item else "arithmetic_or_function_evaluation",
        }
        if "original_value" in item:
            step["original_value"] = item.get("original_value")
            step["original_unit"] = item.get("original_unit")
        steps.append(step)
    return steps


def _unable_checks(reason):
    return {
        "dimension": {"status": "unable_to_determine", "reason": reason},
        "tolerance": {"status": "unable_to_determine", "reason": reason},
    }


def build_unable_witness(item, error, index=1):
    """Create an honest witness when the existing evaluator cannot finish."""
    item = item if isinstance(item, dict) else {}
    message = _domain_reason(str(error))
    inputs, conversion_issues = _input_witnesses(item.get("variables", {}))
    witness = {
        "id": "witness-%03d" % index,
        "numeric_check_id": item.get("id", "numeric-check"),
        "formula_id": item.get("formula_id"),
        "status": "unable_to_determine",
        "reason_code": _reason_code(str(error)),
        "reason": message,
        "scope": "deterministic_recomputation",
        "scope_note": SCOPE_NOTE,
        "experimental_validation": False,
        "expression": item.get("expression"),
        "inputs": inputs,
        "input_conversion_issues": conversion_issues,
        "substitution": _si_substitution(item.get("expression"), inputs),
        "calculation_steps": [],
        "result": None,
        "checks": _unable_checks(message),
    }
    return witness


def build_witness(item, checked, index=1):
    """Render explicit inputs, SI substitution, steps, result and pass checks."""
    inputs, conversion_issues = _input_witnesses(item.get("variables", {}))
    dimension_ok = checked.get("dimension_ok") is True
    tolerance_ok = checked.get("tolerance_ok") is True
    tolerance_type = checked.get("tolerance_type")
    expected_unit = checked.get("expected_unit") or {}
    actual_unit = checked.get("actual_unit") or {}
    error = checked.get("error")
    tolerance = checked.get("tolerance")
    if tolerance_type == "relative":
        comparison = (
            "abs(actual_value_si - expected_value_si) / "
            "max(abs(expected_value_si), 1e-30) = %s <= %s"
            % (_number(error), _number(tolerance))
        )
        error_unit = "1"
        tolerance_unit = "1"
    else:
        comparison = "abs(actual_value_si - expected_value_si) = %s <= %s" % (
            _number(error), _number(tolerance)
        )
        error_unit = expected_unit.get("normalized")
        tolerance_unit = expected_unit.get("normalized")
    reasons = []
    if not dimension_ok:
        reasons.append("actual and expected dimensions differ")
    if not tolerance_ok:
        reasons.append("numerical error exceeds the declared tolerance")
    status = checked.get("status", "unable_to_determine")
    reason = (
        "Arithmetic result, dimensional consistency and tolerance check all passed."
        if status == "passed" else "; ".join(reasons) or "The deterministic check did not pass."
    )
    return {
        "id": "witness-%03d" % index,
        "numeric_check_id": checked.get("id", item.get("id", "numeric-check")),
        "formula_id": item.get("formula_id"),
        "status": status,
        "reason_code": "recomputed" if status == "passed" else "check_failed",
        "reason": reason,
        "scope": "deterministic_recomputation",
        "scope_note": SCOPE_NOTE,
        "experimental_validation": False,
        "expression": checked.get("expression"),
        "inputs": inputs,
        "input_conversion_issues": conversion_issues,
        "substitution": _si_substitution(checked.get("expression"), inputs),
        "calculation_steps": _calculation_steps(checked.get("intermediate_values", [])),
        "result": {
            "actual_value_si": checked.get("actual_value_si"),
            "actual_unit": actual_unit,
            "expected_value_original": item.get("expected_value"),
            "expected_unit_original": item.get("expected_unit"),
            "expected_value_si": checked.get("expected_value_si"),
            "expected_unit": expected_unit,
        },
        "checks": {
            "dimension": {
                "status": "passed" if dimension_ok else "failed",
                "actual_dimensions": actual_unit.get("dimensions"),
                "expected_dimensions": expected_unit.get("dimensions"),
                "actual_unit_si": actual_unit.get("normalized"),
                "expected_unit_si": expected_unit.get("normalized"),
            },
            "tolerance": {
                "status": "passed" if tolerance_ok else "failed",
                "tolerance_type": tolerance_type,
                "error": error,
                "error_unit": error_unit,
                "tolerance": tolerance,
                "tolerance_unit": tolerance_unit,
                "comparison": comparison,
            },
        },
    }


def formula_recomputation(formula, linked_witnesses, declared=None):
    """Attach a formula-level link or an explicit non-recomputation reason."""
    declared = declared if isinstance(declared, dict) else {}
    if linked_witnesses:
        statuses = [item.get("status") for item in linked_witnesses]
        if any(status == "failed" for status in statuses):
            status = "failed"
        elif statuses and all(status == "passed" for status in statuses):
            status = "passed"
        else:
            status = "unable_to_determine"
        return {
            "status": status,
            "numeric_check_ids": [item.get("numeric_check_id") for item in linked_witnesses],
            "witness_ids": [item.get("id") for item in linked_witnesses],
            "reason": "Linked deterministic recomputation witness(es); see numeric_checks and recomputation_witnesses.",
            "experimental_validation": False,
        }
    if formula.get("status") != "parsed":
        return {
            "status": "not_recomputed",
            "reason_code": "unsupported_formula_structure",
            "reason": "Formula structure is not fully supported: %s" % formula.get("warning", "unknown parsing limitation"),
            "numeric_check_ids": [],
            "witness_ids": [],
            "experimental_validation": False,
        }
    declared_status = declared.get("status")
    if declared_status in ("symbolic_only", "insufficient_data", "not_recomputed"):
        return {
            "status": declared_status,
            "reason_code": "plan_declared_" + declared_status,
            "reason": declared.get("reason") or "The formula plan declares that this symbolic formula is not numerically recomputed; no inputs or result were invented.",
            "numeric_check_ids": [],
            "witness_ids": [],
            "experimental_validation": False,
        }
    return {
        "status": "not_recomputed",
        "reason_code": "no_linked_numeric_check",
        "reason": "No numeric check with explicit input values, units and expected result is linked to this symbolic formula; symbolic parsing is not experimental validation.",
        "numeric_check_ids": [],
        "witness_ids": [],
        "experimental_validation": False,
    }

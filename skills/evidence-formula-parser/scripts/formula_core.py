"""Safe numeric substitution, dimensional checks and derivation validation."""
from __future__ import annotations

import ast
import math
from unit_core import UnitError, combine_binary, parse_unit, same_dimension


class FormulaError(ValueError):
    pass


def _dims_identity():
    return parse_unit("1")


def evaluate_expression(expression, variables):
    """Evaluate a restricted arithmetic AST and infer SI dimensions.

    variables maps names to {"value": number, "unit": unit-string}.  Values are
    converted to SI before evaluation.  The returned trace contains real
    intermediate values and the inferred unit.
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise FormulaError("invalid expression syntax: %s" % exc) from exc
    trace = []
    si_variables = {}
    units = {}
    for name, spec in variables.items():
        unit = parse_unit(spec.get("unit", "1"))
        units[name] = unit
        si_variables[name] = float(spec["value"]) * unit["scale"]

    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise FormulaError("only numeric constants are allowed")
            trace.append({"expression": repr(node.value), "value": float(node.value), "unit": "1"})
            return float(node.value), _dims_identity()
        if isinstance(node, ast.Name):
            if node.id not in si_variables:
                raise FormulaError("unknown variable: %s" % node.id)
            value = si_variables[node.id]
            trace.append({"expression": node.id, "value": value, "unit": units[node.id]["normalized"], "original_value": variables[node.id]["value"], "original_unit": variables[node.id].get("unit", "1")})
            return value, units[node.id]
        if isinstance(node, ast.UnaryOp):
            value, unit = walk(node.operand)
            if isinstance(node.op, ast.UAdd):
                result = value
            elif isinstance(node.op, ast.USub):
                result = -value
            else:
                raise FormulaError("unsupported unary operator")
            trace.append({"expression": ast.unparse(node), "value": result, "unit": unit["normalized"]})
            return result, unit
        if isinstance(node, ast.BinOp):
            left, left_unit = walk(node.left)
            right, right_unit = walk(node.right)
            if isinstance(node.op, ast.Add):
                result, unit = left + right, combine_binary(left_unit, right_unit, "Add")
            elif isinstance(node.op, ast.Sub):
                result, unit = left - right, combine_binary(left_unit, right_unit, "Sub")
            elif isinstance(node.op, ast.Mult):
                result, unit = left * right, combine_binary(left_unit, right_unit, "Mult")
            elif isinstance(node.op, ast.Div):
                if right == 0:
                    raise FormulaError("division by zero")
                result, unit = left / right, combine_binary(left_unit, right_unit, "Div")
            elif isinstance(node.op, ast.Pow):
                if abs(right_unit["scale"] - 1.0) > 1e-12 or any(abs(x) > 1e-12 for x in right_unit["dimensions"]):
                    raise FormulaError("exponent must be dimensionless")
                result = left ** right
                unit = {"dimensions": tuple(x * right for x in left_unit["dimensions"]), "scale": left_unit["scale"] ** right, "normalized": "(%s)^%g" % (left_unit["normalized"], right)}
            else:
                raise FormulaError("unsupported binary operator")
            trace.append({"expression": ast.unparse(node), "value": result, "unit": unit["normalized"]})
            return result, unit
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.keywords:
                raise FormulaError("only simple math function calls are allowed")
            name = node.func.id
            if name not in ("sqrt", "exp", "log", "ln", "sin", "cos", "tan"):
                raise FormulaError("unsupported function: %s" % name)
            if len(node.args) != 1:
                raise FormulaError("function requires one argument")
            value, unit = walk(node.args[0])
            if name == "sqrt":
                if any(abs(x % 2) > 1e-9 for x in unit["dimensions"]):
                    raise FormulaError("square root requires even dimensional exponents in v1")
                result = math.sqrt(value)
                out_unit = {"dimensions": tuple(x / 2 for x in unit["dimensions"]), "scale": math.sqrt(unit["scale"]), "normalized": "sqrt(%s)" % unit["normalized"]}
            else:
                if any(abs(x) > 1e-12 for x in unit["dimensions"]):
                    raise FormulaError("%s requires a dimensionless argument" % name)
                if name == "exp":
                    result = math.exp(value)
                elif name in ("log", "ln"):
                    if value <= 0:
                        raise FormulaError("logarithm requires a positive argument")
                    result = math.log(value)
                elif name == "sin":
                    result = math.sin(value)
                elif name == "cos":
                    result = math.cos(value)
                else:
                    result = math.tan(value)
                out_unit = _dims_identity()
            trace.append({"expression": ast.unparse(node), "value": result, "unit": out_unit["normalized"]})
            return result, out_unit
        raise FormulaError("unsupported syntax: %s" % type(node).__name__)

    value, unit = walk(tree)
    if not math.isfinite(value):
        raise FormulaError("non-finite result")
    return {"value_si": value, "unit": unit, "trace": trace}


def check_numeric(item):
    if not item.get("expected_unit"):
        raise FormulaError("expected_unit is required; actual unit will not be borrowed")
    variables = item.get("variables", {})
    evaluated = evaluate_expression(item.get("expression", ""), variables)
    expected_unit = parse_unit(item.get("expected_unit"))
    dimension_ok = same_dimension(evaluated["unit"], expected_unit)
    expected_value = float(item.get("expected_value")) * expected_unit["scale"]
    actual_value = evaluated["value_si"]
    tolerance = float(item.get("tolerance", 0.0))
    tolerance_type = item.get("tolerance_type", "absolute")
    if tolerance_type not in ("absolute", "relative"):
        raise FormulaError("tolerance_type must be absolute or relative")
    if tolerance_type == "relative":
        error = abs(actual_value - expected_value) / max(abs(expected_value), 1e-30)
        tolerance_ok = error <= tolerance
    else:
        error = abs(actual_value - expected_value)
        tolerance_ok = error <= tolerance
    return {
        "id": item.get("id", "numeric-check"),
        "expression": item.get("expression"),
        "status": "passed" if dimension_ok and tolerance_ok else "failed",
        "dimension_ok": dimension_ok,
        "tolerance_ok": tolerance_ok,
        "actual_value_si": actual_value,
        "expected_value_si": expected_value,
        "actual_unit": evaluated["unit"],
        "expected_unit": expected_unit,
        "error": error,
        "tolerance": tolerance,
        "tolerance_type": tolerance_type,
        "intermediate_values": evaluated["trace"],
        "evidence": item.get("evidence", {}),
    }


def check_claim(item):
    observed = item.get("observed")
    expected = item.get("expected")
    if not isinstance(observed, (int, float)) or not isinstance(expected, (int, float)):
        return {"id": item.get("id", "claim"), "status": "unable_to_determine", "reason": "non-numeric or missing claim value", "evidence": item.get("evidence", {})}
    tolerance = float(item.get("tolerance", 0.0))
    error = abs(float(observed) - float(expected))
    return {"id": item.get("id", "claim"), "status": "passed" if error <= tolerance else "failed", "observed": observed, "expected": expected, "error": error, "tolerance": tolerance, "evidence": item.get("evidence", {})}


def validate_derivations(steps, formula_ids):
    results = []
    known = set(formula_ids)
    seen_ids = set()
    for index, step in enumerate(steps, 1):
        source_id = step.get("id") or "step-%d" % index
        step_id = source_id
        id_conflict = False
        warning = None
        if step_id in seen_ids:
            base = step_id
            suffix = 2
            while step_id in seen_ids:
                step_id = "%s#%d" % (base, suffix)
                suffix += 1
            id_conflict = True
            warning = "duplicate derivation step id %s; internal id %s" % (source_id, step_id)
        seen_ids.add(step_id)
        depends = step.get("depends_on", [])
        missing = [dep for dep in depends if dep not in known]
        required = ["statement", "reason"]
        missing_fields = [key for key in required if not step.get(key)]
        results.append({
            "id": step_id,
            "source_id": source_id,
            "id_conflict": id_conflict,
            "warning": warning,
            "statement": step.get("statement"),
            "reason": step.get("reason"),
            "assumptions": step.get("assumptions", []),
            "approximations": step.get("approximations", []),
            "boundary_conditions": step.get("boundary_conditions", []),
            "depends_on": depends,
            "missing_dependencies": missing,
            "missing_fields": missing_fields,
            "status": "passed" if not missing and not missing_fields and not id_conflict else "failed",
            "evidence": step.get("evidence", {}),
        })
        known.add(step_id)
    return results

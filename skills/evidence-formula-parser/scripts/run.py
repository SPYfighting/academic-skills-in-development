#!/usr/bin/env python3
"""Run the XML/MathML-first formula parsing and verification workflow."""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from discover import discover_case
from formula_core import check_claim, check_numeric, validate_derivations
from mathml_core import discover_mathml
from result_core import build_result, validate_result
from witness_core import build_unable_witness, build_witness, formula_recomputation


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def template_plan(profile):
    return {
        "case_id": profile.get("case_id"),
        "summary": "Template only; inspect actual XML and text before filling semantics.",
        "formula_semantics": [],
        "variables": [],
        "derivations": [],
        "numeric_checks": [],
        "claims": [],
        "contract_values": {},
        "uncertainties": ["formula_plan.json missing; no formulas or values invented"],
    }


def _valid_evidence(value):
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        return any(bool(v) for v in value.values())
    return False


def _load_plan(plan_path, profile):
    if not plan_path.exists():
        return template_plan(profile), False, None
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        if not isinstance(plan, dict):
            raise ValueError("formula plan must be a JSON object")
        return plan, True, None
    except Exception as exc:
        return template_plan(profile), True, "%s: %s" % (type(exc).__name__, exc)


class EvidenceResolver:
    def __init__(self, input_dir, profile):
        self.input_dir = Path(input_dir)
        self.files = {item["path"]: self.input_dir / item["path"] for item in profile.get("files", [])}
        self.texts = {}
        self.xml_ids = {}
        for rel, path in self.files.items():
            try:
                data = path.read_bytes()
                self.texts[rel] = data.decode("utf-8", "replace")
            except Exception:
                self.texts[rel] = ""
            if path.suffix.lower() == ".xml":
                ids = set()
                try:
                    root = ET.fromstring(data)
                    for element in root.iter():
                        for key in ("id", "data-id", "aria-label", "alttext"):
                            value = element.get(key)
                            if value:
                                ids.add(value)
                except Exception:
                    pass
                self.xml_ids[rel] = ids

    def validate(self, source, evidence, default_source=None):
        issues = []
        resolved_source = source or default_source
        if not resolved_source or resolved_source not in self.files:
            return {"source": resolved_source, "resolved": False, "issues": ["source is not present in the input file manifest"]}
        if isinstance(evidence, str):
            evidence = {"locator": evidence}
        if not isinstance(evidence, dict) or not evidence:
            return {"source": resolved_source, "resolved": False, "issues": ["evidence location is missing"]}
        has_locator = False
        if "xml_id" in evidence:
            has_locator = True
            if evidence["xml_id"] not in self.xml_ids.get(resolved_source, set()):
                issues.append("xml_id not found in source XML")
        if "locator" in evidence:
            has_locator = True
            locator = str(evidence["locator"])
            if locator not in self.texts.get(resolved_source, ""):
                issues.append("locator not found in source text")
        if "page" in evidence:
            has_locator = True
            try:
                page = int(evidence["page"])
                if page <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                issues.append("page must be a positive integer")
        if not has_locator:
            issues.append("evidence must include page, xml_id or locator")
        return {"source": resolved_source, "resolved": not issues, "issues": issues}


def run(input_dir, output_dir, work_dir, plan_path=None):
    input_dir = Path(input_dir)
    output_dir = Path(output_dir)
    work_dir = Path(work_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    profile = discover_case(input_dir)
    write_json(work_dir / "case_profile.json", profile)
    mathml = discover_mathml(input_dir)
    write_json(work_dir / "mathml_inventory.json", mathml)
    resolver = EvidenceResolver(input_dir, profile)
    default_evidence_source = mathml.get("files", [None])[0] if mathml.get("files") else ("task.md" if profile.get("task_present") else None)
    plan_path = Path(plan_path) if plan_path else work_dir / "formula_plan.json"
    plan, plan_supplied, plan_error = _load_plan(plan_path, profile)
    if not plan_supplied:
        write_json(work_dir / "formula_plan.template.json", plan)
    case_id = profile.get("case_id")
    errors = []
    uncertainties = list(plan.get("uncertainties", [])) + list(mathml.get("warnings", []))
    qa_checks = []
    if plan_error:
        errors.append("formula_plan.json could not be read: %s" % plan_error)
        qa_checks.append({"name": "plan_present", "status": "failed", "detail": plan_error})
    elif not plan_supplied:
        errors.append("formula_plan.json missing")
        qa_checks.append({"name": "plan_present", "status": "failed", "detail": "Agent must create formula_plan.json from real materials"})
    else:
        qa_checks.append({"name": "plan_present", "status": "passed", "detail": "formula_plan.json loaded"})
    if plan.get("case_id") and plan.get("case_id") != case_id:
        errors.append("plan case_id %r does not match authoritative case_id %r" % (plan.get("case_id"), case_id))
        uncertainties.append("plan case_id mismatch; authoritative case.json value was retained")
        qa_checks.append({"name": "case_id_authority", "status": "failed", "detail": "plan case_id mismatch"})
    else:
        qa_checks.append({"name": "case_id_authority", "status": "passed", "detail": "case_id from case.json/profile"})
    semantics = {}
    semantic_items = plan.get("formula_semantics", [])
    if not isinstance(semantic_items, list):
        semantic_items = []
        errors.append("formula_semantics must be a list")
    for item in semantic_items:
        if not isinstance(item, dict) or not item.get("id"):
            errors.append("formula semantics entry missing id")
            continue
        semantics_id = item.get("id")
        if semantics_id in semantics:
            message = "duplicate formula semantics id: %s; first entry retained" % semantics_id
            errors.append(message)
            uncertainties.append(message)
            continue
        semantics[semantics_id] = item
    formulas = []
    matched_semantics = set()
    evidence_issue_count = 0
    for formula in mathml.get("formulas", []):
        formula["id"] = formula.get("id") or formula.get("fallback_id")
        extra = semantics.get(formula["id"])
        if extra is None and formula.get("source_id") in semantics:
            extra = semantics[formula["source_id"]]
        if extra is not None:
            matched_semantics.add(extra.get("id"))
        formula["evidence"] = extra.get("evidence", {}) if extra else {}
        formula["notes"] = extra.get("notes", []) if extra else []
        if extra and extra.get("evidence"):
            validation = resolver.validate(formula.get("source"), extra.get("evidence"))
            formula["evidence_validation"] = validation
            if not validation["resolved"]:
                evidence_issue_count += len(validation["issues"])
                errors.append("formula %s evidence invalid: %s" % (formula["id"], "; ".join(validation["issues"])))
                uncertainties.append("formula %s evidence could not be resolved" % formula["id"])
        formulas.append(formula)
    missing_semantics = [key for key in semantics if key not in matched_semantics]
    for key in missing_semantics:
        uncertainties.append("formula semantics refers to missing source formula: %s" % key)
    variables = plan.get("variables", [])
    if not isinstance(variables, list):
        variables = []
        errors.append("variables must be a list")
    symbol_groups = {}
    for index, variable in enumerate(variables, 1):
        if not isinstance(variable, dict):
            errors.append("variable entry %d is not an object" % index)
            continue
        validation_errors = []
        for field in ("symbol", "definition", "unit", "first_definition", "source", "evidence", "definition_type"):
            if field == "evidence":
                if not _valid_evidence(variable.get(field)):
                    validation_errors.append(field)
            elif not variable.get(field):
                validation_errors.append(field)
        if not variable.get("range"):
            if variable.get("range_status") == "not_applicable" and variable.get("range_reason"):
                pass
            elif variable.get("range_status") not in (None, "", "not_applicable"):
                validation_errors.append("range_status")
            else:
                variable["range_status"] = "not_applicable"
                variable["range_reason"] = variable.get("range_reason") or "No range supplied in the formula plan; not inferred."
                variable["range_auto_not_applicable"] = True
        if variable.get("definition_type") not in ("source_defined", "context_inferred", "common_knowledge", "unspecified"):
            validation_errors.append("definition_type")
        evidence_validation = resolver.validate(variable.get("source"), variable.get("evidence"))
        variable["evidence_validation"] = evidence_validation
        if not evidence_validation["resolved"]:
            validation_errors.append("evidence_location")
            evidence_issue_count += len(evidence_validation["issues"])
        if validation_errors:
            variable["validation_errors"] = validation_errors
            errors.append("variable %s missing/invalid fields: %s" % (variable.get("symbol", "entry-%d" % index), ", ".join(validation_errors)))
            uncertainties.append("variable %s is incomplete; result cannot be success" % variable.get("symbol", "entry-%d" % index))
        symbol = variable.get("symbol")
        if symbol:
            symbol_groups.setdefault(symbol, []).append(variable)
    for symbol, group in symbol_groups.items():
        if len(group) > 1:
            for variable in group:
                variable["symbol_conflict"] = True
                variable["conflict_group"] = symbol
            errors.append("duplicate variable symbol: %s" % symbol)
            uncertainties.append("variable symbol %s has conflicting/duplicate definitions" % symbol)
    derivations = validate_derivations(plan.get("derivations", []), [f["id"] for f in formulas])
    for step in derivations:
        if step.get("id_conflict"):
            uncertainties.append(step.get("warning"))
        validation = resolver.validate(step.get("source"), step.get("evidence"), default_evidence_source)
        step["evidence_validation"] = validation
        if not validation["resolved"]:
            evidence_issue_count += len(validation["issues"])
            step["status"] = "failed"
            errors.append("derivation %s evidence invalid: %s" % (step.get("id"), "; ".join(validation["issues"])))
            uncertainties.append("derivation %s evidence could not be resolved" % step.get("id"))
    numeric_checks = []
    for index, item in enumerate(plan.get("numeric_checks", []), 1):
        try:
            checked = check_numeric(item)
            checked["formula_id"] = item.get("formula_id")
            checked["recomputation_witness"] = build_witness(item, checked, index)
            validation = resolver.validate(item.get("source"), item.get("evidence"), default_evidence_source)
            checked["evidence_validation"] = validation
            if not validation["resolved"]:
                evidence_issue_count += len(validation["issues"])
                checked["evidence_status"] = "failed"
                errors.append("%s evidence invalid: %s" % (item.get("id", "numeric-check"), "; ".join(validation["issues"])))
                uncertainties.append("%s evidence could not be resolved" % item.get("id", "numeric-check"))
            numeric_checks.append(checked)
        except Exception as exc:
            checked = {"id": item.get("id", "numeric-check"), "formula_id": item.get("formula_id"), "status": "unable_to_determine", "reason": str(exc), "evidence": item.get("evidence", {})}
            checked["recomputation_witness"] = build_unable_witness(item, exc, index)
            numeric_checks.append(checked)
            errors.append("%s: %s" % (item.get("id", "numeric-check"), exc))
    recomputation_witnesses = [check["recomputation_witness"] for check in numeric_checks]
    formula_ids = {formula.get("id") for formula in formulas}
    for witness in recomputation_witnesses:
        formula_id = witness.get("formula_id")
        if formula_id is None:
            witness["formula_link_status"] = "not_declared"
        elif formula_id in formula_ids:
            witness["formula_link_status"] = "resolved"
        else:
            witness["formula_link_status"] = "unresolved"
            uncertainties.append("numeric check %s refers to missing formula_id %s" % (witness.get("numeric_check_id"), formula_id))
    for formula in formulas:
        linked = [witness for witness in recomputation_witnesses if witness.get("formula_id") == formula.get("id")]
        extra = semantics.get(formula.get("id")) or semantics.get(formula.get("source_id")) or {}
        formula["recomputation"] = formula_recomputation(formula, linked, extra.get("recomputation"))
    qa_checks.append({
        "name": "recomputation_witnesses",
        "status": "passed" if len(recomputation_witnesses) == len(numeric_checks) and all(witness.get("formula_link_status") != "unresolved" for witness in recomputation_witnesses) else "failed",
        "detail": "%d witnesses for %d numeric checks; unresolved formula links: %d" % (
            len(recomputation_witnesses), len(numeric_checks),
            len([witness for witness in recomputation_witnesses if witness.get("formula_link_status") == "unresolved"]),
        ),
    })
    qa_checks.append({
        "name": "formula_recomputation_coverage",
        "status": "passed" if all(formula.get("recomputation", {}).get("reason") for formula in formulas) else "failed",
        "detail": "every formula has a linked witness or an explicit non-recomputation reason",
    })
    claims = []
    for item in plan.get("claims", []):
        checked = check_claim(item)
        validation = resolver.validate(item.get("source"), item.get("evidence"), default_evidence_source)
        checked["evidence_validation"] = validation
        if not validation["resolved"]:
            evidence_issue_count += len(validation["issues"])
            checked["evidence_status"] = "failed"
            errors.append("%s evidence invalid: %s" % (item.get("id", "claim"), "; ".join(validation["issues"])))
            uncertainties.append("%s evidence could not be resolved" % item.get("id", "claim"))
        claims.append(checked)
    qa_checks.append({"name": "evidence_locations", "status": "passed" if evidence_issue_count == 0 else "failed", "detail": "%d unresolved evidence issues" % evidence_issue_count})
    supported_formulas = [f for f in formulas if f.get("status") == "parsed"]
    if formulas:
        qa_checks.append({"name": "formulas_present", "status": "passed", "detail": "%d MathML formula nodes" % len(formulas)})
        qa_checks.append({"name": "formula_ids_present", "status": "passed" if all(f.get("id") for f in formulas) else "failed", "detail": "all formulas have stable ids"})
        qa_checks.append({"name": "all_formulas_supported", "status": "passed" if len(supported_formulas) == len(formulas) else "failed", "detail": "%d supported, %d unsupported" % (len(supported_formulas), len(formulas) - len(supported_formulas))})
    elif claims:
        uncertainties.append("no MathML formula nodes found; only explicit claims were checked and no formula was reverse-engineered")
        qa_checks.append({"name": "formulas_present", "status": "passed", "detail": "no formulas; explicit claims checked instead"})
    else:
        uncertainties.append("no MathML formula nodes found; no formula was reverse-engineered")
        qa_checks.append({"name": "formulas_present", "status": "failed", "detail": "no source formula nodes or explicit claims"})
    if numeric_checks:
        qa_checks.append({"name": "numeric_checks", "status": "passed" if all(c.get("status") == "passed" for c in numeric_checks) else "failed", "detail": "%d numeric checks" % len(numeric_checks)})
    if claims:
        qa_checks.append({"name": "claims", "status": "passed" if all(c.get("status") == "passed" for c in claims) else "failed", "detail": "%d claims" % len(claims)})
    if derivations:
        qa_checks.append({"name": "derivations", "status": "passed" if all(d.get("status") == "passed" for d in derivations) else "failed", "detail": "%d derivation steps" % len(derivations)})
    artifacts = {"formulas_json": "formulas.json", "formulas_tex": "formulas.tex", "variables_json": "variables.json", "derivations_json": "derivations.json", "numeric_checks_json": "numeric_checks.json", "recomputation_witnesses_json": "recomputation_witnesses.json", "claims_json": "claims.json", "evidence_json": "evidence.json", "qa_json": "qa.json", "result_json": "result.json"}
    result = build_result(case_id, profile, plan, formulas, variables, derivations, numeric_checks, claims, artifacts, uncertainties, qa_checks, errors, recomputation_witnesses=recomputation_witnesses)
    result["qa"]["checks"].extend(validate_result(result))
    result["qa"]["status"] = "passed" if all(c.get("status") == "passed" for c in result["qa"]["checks"]) else "failed"
    if result["qa"]["status"] != "passed" and result["status"] == "success":
        result["status"] = "partial"
    write_json(output_dir / "formulas.json", formulas)
    write_json(output_dir / "variables.json", variables)
    write_json(output_dir / "derivations.json", derivations)
    write_json(output_dir / "numeric_checks.json", numeric_checks)
    write_json(output_dir / "recomputation_witnesses.json", recomputation_witnesses)
    write_json(output_dir / "claims.json", claims)
    write_json(output_dir / "evidence.json", result["evidence"])
    write_json(output_dir / "qa.json", result["qa"])
    write_json(output_dir / "result.json", result)
    tex = ["% Synthetic formula output; not an official answer."]
    for formula in formulas:
        tex.append("%% source: %s id: %s status: %s" % (formula.get("source"), formula.get("id"), formula.get("status")))
        if formula.get("latex") is not None:
            tex.append(formula.get("latex", ""))
        else:
            tex.append("%% unsupported MathML retained in formulas.json: %s" % formula.get("warning", ""))
    (output_dir / "formulas.tex").write_text("\n".join(tex) + "\n", encoding="utf-8")
    summary = {"case_id": case_id, "status": result["status"], "formulas": len(formulas), "supported_formulas": len(supported_formulas), "variables": len(variables), "derivations": len(derivations), "numeric_checks": len(numeric_checks), "recomputation_witnesses": len(recomputation_witnesses), "witness_status_counts": {status: len([witness for witness in recomputation_witnesses if witness.get("status") == status]) for status in ("passed", "failed", "unable_to_determine")}, "claims": len(claims), "errors": errors, "uncertainties": uncertainties, "qa": result["qa"]["status"]}
    write_json(work_dir / "run_summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--plan")
    args = parser.parse_args()
    return run(args.input, args.output, args.work, args.plan)


if __name__ == "__main__":
    sys.exit(main())

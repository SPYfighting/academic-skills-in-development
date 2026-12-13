"""Formula result contract assembly and independent QA."""
from __future__ import annotations

from discover import contract_fields


def required_fields(contract):
    if isinstance(contract, dict) and not any(key in contract for key in ("fields", "required_fields", "result_fields", "required_result_fields")):
        return [key for key, spec in contract.items() if not (isinstance(spec, dict) and spec.get("required") is False)]
    return contract_fields(contract)


def build_result(case_id, profile, plan, formulas, variables, derivations, numeric_checks, claims, artifacts, uncertainties, qa_checks, errors, recomputation_witnesses=None):
    recomputation_witnesses = list(recomputation_witnesses or [])
    evidence = []
    for formula in formulas:
        evidence.append({"type": "formula", "id": formula.get("id") or formula.get("source_id"), "source_id": formula.get("source_id"), "source": formula.get("source"), "location": formula.get("evidence", {}), "reading_type": "direct_from_mathml"})
    for variable in variables:
        evidence.append({"type": "variable", "symbol": variable.get("symbol"), "source": variable.get("source"), "location": variable.get("evidence", {})})
    for step in derivations:
        evidence.append({"type": "derivation", "id": step.get("id"), "location": step.get("evidence", {})})
    for check in numeric_checks:
        evidence.append({"type": "numeric_check", "id": check.get("id"), "location": check.get("evidence", {})})
    for witness in recomputation_witnesses:
        evidence.append({"type": "recomputation_witness", "id": witness.get("id"), "numeric_check_id": witness.get("numeric_check_id"), "formula_id": witness.get("formula_id"), "reading_type": "deterministic_recomputation"})
    result = {
        "case_id": case_id,
        "status": "partial",
        "summary": plan.get("summary", "Formula parsing completed; see uncertainties and QA."),
        "formulas": formulas,
        "variables": variables,
        "derivations": derivations,
        "numeric_checks": numeric_checks,
        "recomputation_witnesses": recomputation_witnesses,
        "claims": claims,
        "evidence": evidence,
        "sources": profile.get("files", []),
        "uncertainties": uncertainties,
        "change_records": [{"version": "v1.0.4", "action": "generated_from_formula_plan_with_executable_recomputation_witnesses", "method": "mathml_structure_plus_agent_semantics_plus_deterministic_checks_plus_witnesses"}],
        "qa": {"status": "passed" if not errors and all(c.get("status") == "passed" for c in qa_checks) else "failed", "checks": qa_checks},
        "artifacts": artifacts,
        "errors": errors,
        "output_contract": profile.get("output_contract", {}),
    }
    aliases = {"variable_table": result["variables"], "derivation_steps": result["derivations"], "numeric_results": result["numeric_checks"], "recomputation_results": result["recomputation_witnesses"], "qa_report": result["qa"]}
    contract_values = plan.get("contract_values", {})
    unresolved = []
    for field in required_fields(profile.get("output_contract", {})):
        if field in result:
            continue
        if field in aliases:
            result[field] = aliases[field]
        elif field in contract_values:
            result[field] = contract_values[field]
        else:
            result[field] = None
            unresolved.append(field)
    result["unresolved_output_contract_fields"] = unresolved
    if not errors and not unresolved and not uncertainties and result["qa"]["status"] == "passed":
        result["status"] = "success"
    else:
        result["status"] = "partial"
    return result


def validate_result(result):
    checks = []

    def add(name, ok, detail):
        checks.append({"name": name, "status": "passed" if ok else "failed", "detail": detail})

    add("case_id_present", bool(result.get("case_id")), "case_id must be present")
    add("status_valid", result.get("status") in ("success", "partial", "unable_to_determine"), "invalid status")
    add("sources_present", bool(result.get("sources")), "sources must be recorded")
    add("uncertainties_list", isinstance(result.get("uncertainties"), list), "uncertainties must be a list")
    add("contract_fields_present", not result.get("unresolved_output_contract_fields"), "unresolved: %s" % result.get("unresolved_output_contract_fields"))
    add("no_errors", not result.get("errors"), "errors: %s" % result.get("errors"))
    add("qa_present", isinstance(result.get("qa"), dict), "qa must be present")
    add("artifacts_present", bool(result.get("artifacts")), "artifacts must be recorded")
    witnesses = result.get("recomputation_witnesses", [])
    add("recomputation_witness_count", len(witnesses) == len(result.get("numeric_checks", [])), "one executable witness is required per numeric check")
    add("recomputation_scope_honest", all(witness.get("experimental_validation") is False and witness.get("scope_note") for witness in witnesses), "witnesses must not claim experimental validation")
    if result.get("status") == "success":
        add("success_has_formulas_or_claims", bool(result.get("formulas") or result.get("claims")), "success requires formulas or checked claims")
        add("success_has_evidence", bool(result.get("evidence")), "success requires evidence")
    return checks

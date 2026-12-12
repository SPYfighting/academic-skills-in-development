"""Result contract assembly and independent QA checks."""
from __future__ import annotations

from discover import contract_fields


def _required_fields(contract):
    if isinstance(contract, dict) and not any(key in contract for key in ("fields", "required_fields", "result_fields", "required_result_fields")):
        return [key for key, spec in contract.items() if not (isinstance(spec, dict) and spec.get("required") is False)]
    return contract_fields(contract)


def build_result(case_id, profile, plan, chart_results, table_results, artifacts, uncertainties, qa_checks, errors):
    generated = {
        "case_id": case_id,
        "status": "partial",
        "summary": plan.get("summary", "Chart parsing completed with deterministic tools; see uncertainties and QA."),
        "charts": chart_results,
        "tables": table_results,
        "evidence": [item for chart in chart_results for item in chart.get("points", [])] + [item for chart in chart_results for item in chart.get("bars", [])] + [item for chart in chart_results for item in chart.get("measurements", [])],
        "sources": profile.get("files", []),
        "uncertainties": uncertainties,
        "change_records": [{"version": "v1.0.2", "action": "generated_from_chart_plan", "method": "agent_semantics_plus_deterministic_chart_tools"}],
        "qa": {"status": "passed" if not errors and all(c.get("status") == "passed" for c in qa_checks) else "failed", "checks": qa_checks},
        "artifacts": artifacts,
        "errors": errors,
        "output_contract": profile.get("output_contract", {}),
    }
    contract_values = plan.get("contract_values", {})
    aliases = {"qa_report": generated.get("qa")}
    unresolved = []
    for field in _required_fields(profile.get("output_contract", {})):
        if field in generated:
            continue
        if field in aliases and aliases[field] is not None:
            generated[field] = aliases[field]
        elif field in contract_values:
            generated[field] = contract_values[field]
        else:
            generated[field] = None
            unresolved.append(field)
    generated["unresolved_output_contract_fields"] = unresolved
    if not errors and not unresolved and not uncertainties and generated["qa"]["status"] == "passed":
        generated["status"] = "success"
    else:
        generated["status"] = "partial"
    return generated


def validate_result(result):
    checks = []

    def add(name, ok, detail):
        checks.append({"name": name, "status": "passed" if ok else "failed", "detail": detail})

    add("case_id_present", bool(result.get("case_id")), "case_id must be present")
    add("status_valid", result.get("status") in ("success", "partial", "unable_to_determine"), "status must be honest")
    add("sources_present", bool(result.get("sources")), "input files must be recorded")
    add("uncertainties_list", isinstance(result.get("uncertainties"), list), "uncertainties must be a list")
    add("qa_present", isinstance(result.get("qa"), dict), "qa object must be present")
    add("contract_fields_present", not result.get("unresolved_output_contract_fields"), "unresolved: %s" % result.get("unresolved_output_contract_fields"))
    add("no_errors", not result.get("errors"), "errors: %s" % result.get("errors"))
    add("artifacts_present", bool(result.get("artifacts")), "artifact paths must be recorded")
    if result.get("status") == "success":
        add("success_has_charts_or_tables", bool(result.get("charts") or result.get("tables")), "success requires parsed charts or tables")
        add("success_has_evidence", bool(result.get("evidence")), "success requires evidence entries")
    return checks

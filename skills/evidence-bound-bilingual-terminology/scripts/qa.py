#!/usr/bin/env python3
"""Fail-closed relational QA for evidence-bound bilingual terminology ledgers.

Standard library only. Structural/passing evidence checks do not replace semantic
review. The input snapshot is required so quotations can be checked against the
exact excerpts available to the run and so additions/merges can be conserved.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any

REQUIRED_FILES = (
    "terms.json", "pending.json", "sources.json", "evidence.json",
    "changes.json", "run-log.json", "summary.md",
)
TERM_ID = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+$")
DOI_URL = re.compile(r"^https://doi\.org/10\.\d{4,9}/[^\s]+$", re.I)
SOURCE_STATES = {"read", "missing", "unread", "access_failed", "concept_mismatch"}
PENDING_STATES = {"missing", "unread", "access_failed", "concept_mismatch"}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _norm(value: Any) -> str:
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", str(value).casefold())


def compose_case(input_path: str | Path, curation_path: str | Path | None = None,
                 revision_requests_path: str | Path | None = None) -> dict[str, Any]:
    """Compose source input, Agent curation, and optional post-raw revisions.

    Revision requests are accepted only after their recorded input, curation and
    first-build raw artifact hashes have been verified. This keeps the initial
    Agent curation immutable and prevents a preloaded revision plan.
    """
    input_path = Path(input_path)
    source_input = load_json(input_path)
    combined = copy.deepcopy(source_input)
    if source_input.get("mode") == "C03":
        for field in ("merges", "source_merges", "revisions"):
            if field in source_input:
                raise ValueError(f"request-only C03 public input must not contain prewritten {field}")
        for request in source_input.get("change_requests", []):
            if "outcome" in request:
                raise ValueError("request-only C03 public input must not contain prewritten outcome values")
        if not source_input.get("raw_output_path"):
            raise ValueError("C03 public input must identify its preserved first-run raw_output_path")
        if curation_path is None:
            raise ValueError("C03 requires independent maintenance curation after Agent reading")
    if curation_path is not None:
        curation_path = Path(curation_path)
        curation = load_json(curation_path)
        if curation.get("input_sha256") != sha256(input_path):
            raise ValueError("curation input_sha256 does not match public input")
        if curation.get("case_id") != source_input.get("case_id"):
            raise ValueError("curation case_id does not match public input")
        if "revisions" in curation:
            raise ValueError("initial Agent curation must not contain revisions; use a separate post-raw revision request file")
        if source_input.get("mode") == "C03":
            if curation.get("stage") != "initial_agent_maintenance_curation_before_first_build":
                raise ValueError("C03 maintenance curation has the wrong stage")
            if any(field in curation for field in ("candidates", "evidence")):
                raise ValueError("C03 maintenance curation must not replace the immutable legacy candidates/evidence")
        for field in ("candidates", "evidence", "merges", "source_merges", "change_requests"): 
            if field in curation:
                combined[field] = copy.deepcopy(curation[field])
    if revision_requests_path is not None:
        revision_requests_path = Path(revision_requests_path)
        requests = load_json(revision_requests_path)
        if curation_path is None:
            raise ValueError("external revision requests require the matching Agent curation")
        if requests.get("case_id") != source_input.get("case_id"):
            raise ValueError("revision-requests case_id does not match public input")
        if requests.get("input_sha256") != sha256(input_path):
            raise ValueError("revision-requests input_sha256 does not match public input")
        if requests.get("curation_sha256") != sha256(Path(curation_path)):
            raise ValueError("revision-requests curation_sha256 does not match Agent curation")
        raw_dir = input_path.parent / str(source_input.get("raw_output_path") or "raw-output")
        for key, name in (("raw_terms_sha256", "terms.json"),
                          ("raw_changes_sha256", "changes.json"),
                          ("raw_run_log_sha256", "run-log.json")):
            if requests.get(key) != sha256(raw_dir / name):
                raise ValueError(f"revision-requests {key} does not match the preserved first-build raw output")
        raw_log = load_json(raw_dir / "run-log.json")
        expected_raw_stage = ("first_agent_maintenance_before_revision_review" if source_input.get("mode") == "C03"
                              else "first_agent_build_before_revision_review")
        if raw_log.get("run_stage") != expected_raw_stage:
            raise ValueError("preserved raw run-log is not the required first pre-review Agent run")
        if raw_log.get("revisions_applied") is not False or raw_log.get("revision_requests_sha256") is not None:
            raise ValueError("preserved raw run unexpectedly references or applies revisions")
        if raw_log.get("input_sha256") != sha256(input_path) or raw_log.get("curation_sha256") != sha256(Path(curation_path)):
            raise ValueError("preserved raw run is not bound to the current input and curation")
        revisions = requests.get("revisions")
        if not isinstance(revisions, list) or not revisions:
            raise ValueError("revision-requests must contain a non-empty revisions list")
        combined["revisions"] = copy.deepcopy(revisions)
        # Evidence-only augmentation belongs to the same post-raw, hash-bound
        # request. Public source-only input and first-pass curation stay frozen.
        for field, target in (("source_additions", "sources"),
                              ("evidence_additions", "evidence")):
            additions = requests.get(field, [])
            if not isinstance(additions, list) or not all(isinstance(x, dict) for x in additions):
                raise ValueError(f"revision-requests {field} must be a list of objects")
            if additions:
                combined[field] = copy.deepcopy(additions)
                combined.setdefault(target, []).extend(copy.deepcopy(additions))
        evidence_revisions = requests.get("evidence_revisions", [])
        if not isinstance(evidence_revisions, list) or not all(isinstance(x, dict) for x in evidence_revisions):
            raise ValueError("revision-requests evidence_revisions must be a list of objects")
        combined["evidence_revisions"] = copy.deepcopy(evidence_revisions)
    return combined


def validate_case(case_dir: str | Path, input_path: str | Path,
                  curation_path: str | Path | None = None,
                  revision_requests_path: str | Path | None = None) -> dict[str, Any]:
    case_dir = Path(case_dir)
    input_path = Path(input_path)
    errors: list[str] = []
    warnings: list[str] = []
    data: dict[str, Any] = {}
    for name in REQUIRED_FILES:
        path = case_dir / name
        if not path.is_file():
            errors.append(f"missing required output: {name}")
        elif name.endswith(".json"):
            try:
                data[name] = load_json(path)
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                errors.append(f"invalid UTF-8 JSON {name}: {type(exc).__name__}")
    try:
        source_input = compose_case(input_path, curation_path, revision_requests_path)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        return {"ok": False, "error_count": 1, "warning_count": 0,
                "errors": [f"cannot read/compose input and curation: {type(exc).__name__}: {exc}"],
                "warnings": [], "metrics": {}}
    if len(data) != 6:
        return {"ok": False, "error_count": len(errors), "warning_count": 0,
                "errors": errors, "warnings": warnings, "metrics": {}}

    terms_doc = data["terms.json"]
    pending_doc = data["pending.json"]
    sources_doc = data["sources.json"]
    evidence_doc = data["evidence.json"]
    changes_doc = data["changes.json"]
    run_log = data["run-log.json"]
    terms = terms_doc.get("terms", [])
    pending = pending_doc.get("pending", [])
    sources = sources_doc.get("sources", [])
    evidence = evidence_doc.get("evidence", [])
    changes = changes_doc.get("changes", [])
    for label, value in (("terms", terms), ("pending", pending), ("sources", sources),
                         ("evidence", evidence), ("changes", changes)):
        if not isinstance(value, list):
            errors.append(f"{label} must be a list")
            value = []
    if not all(isinstance(x, dict) for x in terms + pending + sources + evidence + changes):
        errors.append("all ledger records must be JSON objects")
        return {"ok": False, "error_count": len(errors), "warning_count": 0,
                "errors": errors, "warnings": warnings, "metrics": {}}

    term_ids = [x.get("term_id") for x in terms]
    pending_ids = [x.get("term_id") for x in pending]
    source_ids = [x.get("source_id") for x in sources]
    evidence_ids = [x.get("evidence_id") for x in evidence]
    for label, ids in (("term", term_ids), ("pending term", pending_ids),
                       ("source", source_ids), ("evidence", evidence_ids)):
        if any(not isinstance(x, str) or not x for x in ids):
            errors.append(f"{label} records contain an empty/non-string ID")
        if len(ids) != len(set(ids)):
            errors.append(f"duplicate {label} IDs")
    for term_id in term_ids + pending_ids:
        if isinstance(term_id, str) and not TERM_ID.fullmatch(term_id):
            errors.append(f"unstable or malformed term ID: {term_id}")
    overlap = set(term_ids) & set(pending_ids)
    if overlap:
        errors.append(f"IDs cannot be both collected and pending: {sorted(overlap)}")

    for term in terms:
        tid = term.get("term_id", "<missing>")
        for field in ("zh", "en", "subfield", "definition", "usage_boundary"):
            if not isinstance(term.get(field), str) or not term.get(field, "").strip():
                errors.append(f"{tid}: missing {field}")
        if term.get("collection_status") != "collected":
            errors.append(f"{tid}: terms.json requires collection_status=collected")
        if not term.get("evidence_ids"):
            errors.append(f"{tid}: collected term has no evidence")
        if not isinstance(term.get("aliases"), list):
            errors.append(f"{tid}: aliases must be a list")
        if term.get("review_status") != "agent_semantically_reviewed":
            warnings.append(f"{tid}: semantic review status is not explicit")
    for lang in ("zh", "en"):
        groups: dict[str, list[str]] = {}
        for term in terms:
            groups.setdefault(_norm(term.get(lang, "")), []).append(term.get("term_id", ""))
        for normalized, ids in groups.items():
            if normalized and len(ids) > 1:
                errors.append(f"unmerged duplicate canonical {lang} name: {ids}")

    term_set, pending_set = set(term_ids), set(pending_ids)
    source_set, evidence_set = set(source_ids), set(evidence_ids)
    for term in terms:
        for eid in term.get("evidence_ids", []):
            if eid not in evidence_set:
                errors.append(f"{term.get('term_id')}: dangling evidence_id {eid}")
    source_by_id = {x.get("source_id"): x for x in sources}
    evidence_by_id = {x.get("evidence_id"): x for x in evidence}
    for item in evidence:
        eid = item.get("evidence_id", "<missing>")
        sid = item.get("source_id")
        if sid not in source_set:
            errors.append(f"{eid}: dangling source_id {sid}")
            continue
        source = source_by_id[sid]
        if source.get("access_status") != "read":
            errors.append(f"{eid}: evidence cites non-read source status {source.get('access_status')}")
        if not DOI_URL.fullmatch(str(source.get("doi_url", ""))):
            errors.append(f"{sid}: DOI must be recorded as an HTTPS DOI URL")
        elif source.get("doi") and source["doi_url"].lower() != "https://doi.org/" + str(source["doi"]).lower():
            errors.append(f"{sid}: doi and doi_url disagree")
        excerpt_id = item.get("excerpt_id")
        excerpts = source.get("excerpts", [])
        excerpt = next((x for x in excerpts if x.get("excerpt_id") == excerpt_id), None)
        if excerpt is None:
            errors.append(f"{eid}: excerpt_id {excerpt_id} is absent from {sid}")
        elif not isinstance(item.get("quote"), str) or item["quote"] not in excerpt.get("text", ""):
            errors.append(f"{eid}: quotation is not an exact substring of its stored excerpt")
        for field in ("quote", "locator", "read_scope"):
            if not isinstance(item.get(field), str) or not item.get(field, "").strip():
                errors.append(f"{eid}: missing {field}")
        linked_terms = item.get("term_ids", [])
        if not linked_terms or not set(linked_terms) <= (term_set | pending_set):
            errors.append(f"{eid}: missing/unknown term_ids {linked_terms}")
        for tid in linked_terms:
            if tid in term_set:
                term = next(x for x in terms if x["term_id"] == tid)
                if eid not in term.get("evidence_ids", []):
                    errors.append(f"{eid}: bidirectional link missing from {tid}")
    # A claimed direct Chinese equivalent must be visible as the complete
    # canonical name in an actually linked Chinese-name quotation. English
    # concept support or an alias-only/context-only quotation is insufficient.
    for term in terms:
        tid = term.get("term_id", "<missing>")
        status = term.get("chinese_name_status")
        if status is None:
            continue
        if status not in {"direct_chinese_usage", "working_translation"}:
            errors.append(f"{tid}: invalid chinese_name_status {status}")
            continue
        basis = str(term.get("chinese_name_basis", ""))
        if not basis.strip():
            errors.append(f"{tid}: Chinese-name status lacks chinese_name_basis")
        if status == "working_translation":
            if "工作译名" not in basis:
                errors.append(f"{tid}: working translation must be explicitly marked 工作译名")
            continue
        direct = []
        for eid in term.get("evidence_ids", []):
            item = evidence_by_id.get(eid, {})
            if "zh_name" in item.get("supports", []) and term.get("zh", "") in item.get("quote", ""):
                direct.append(eid)
        if not direct:
            errors.append(f"{tid}: direct_chinese_usage lacks an exact zh_name quotation")

    for eid in evidence_set:
        if not any(eid in x.get("evidence_ids", []) for x in terms + pending):
            warnings.append(f"evidence {eid} is retained but not currently referenced")

    doi_groups: dict[str, list[str]] = {}
    for source in sources:
        sid = source.get("source_id", "<missing>")
        if source.get("access_status") not in SOURCE_STATES:
            errors.append(f"{sid}: invalid source access_status")
        if not source.get("read_scope"):
            errors.append(f"{sid}: actual read_scope is required (including not-read scopes)")
        doi = str(source.get("doi", "")).lower()
        if doi:
            doi_groups.setdefault(doi, []).append(sid)
    for doi, ids in doi_groups.items():
        if len(ids) > 1:
            errors.append(f"same DOI represented as independent source records: {ids}")

    for item in pending:
        tid = item.get("term_id", "<missing>")
        if item.get("status") != "pending":
            errors.append(f"{tid}: pending table status must be pending")
        for field in ("reason", "attempted_scope", "required_action"):
            if not item.get(field):
                errors.append(f"{tid}: pending item lacks {field}")
        if item.get("source_status") not in PENDING_STATES:
            errors.append(f"{tid}: invalid pending source_status")
        if item.get("source_status") == "missing" and item.get("evidence_ids"):
            errors.append(f"{tid}: missing-source pending item cannot claim evidence")

    merges = source_input.get("merges", [])
    merge_old = {x.get("old_term_id") for x in merges}
    for merge in merges:
        old, target = merge.get("old_term_id"), merge.get("target_term_id")
        if not merge.get("reason"):
            errors.append(f"merge {old} lacks a concept-based reason")
        if old in term_set or old in pending_set:
            errors.append(f"merged-away ID remains as an active record: {old}")
        if target not in term_set:
            errors.append(f"merge target is absent: {target}")
        elif old not in next(x for x in terms if x["term_id"] == target).get("merged_term_ids", []):
            errors.append(f"target {target} does not retain merged old ID {old}")
        if not any(x.get("action") == "merge" and x.get("old_term_id") == old and
                   x.get("target_term_id") == target for x in changes):
            errors.append(f"changes.json lacks merge record for {old}")
    source_merges = source_input.get("source_merges", [])
    source_merge_old = {x.get("old_source_id") for x in source_merges}
    for merge in source_merges:
        old, target = merge.get("old_source_id"), merge.get("target_source_id")
        if old in source_set or target not in source_set:
            errors.append(f"invalid source merge conservation: {old} -> {target}")
        if not any(x.get("action") == "merge_source" and x.get("old_source_id") == old for x in changes):
            errors.append(f"changes.json lacks source merge record for {old}")

    candidate_ids = {x.get("term_id") for x in source_input.get("candidates", [])}
    accounted = term_set | pending_set | merge_old
    if candidate_ids != accounted:
        errors.append(f"term conservation mismatch: missing={sorted(candidate_ids-accounted)}, extra={sorted(accounted-candidate_ids)}")
    input_source_ids = {x.get("source_id") for x in source_input.get("sources", [])}
    accounted_sources = source_set | source_merge_old
    if input_source_ids != accounted_sources:
        errors.append("source entrance conservation mismatch")
    conservation = changes_doc.get("conservation", {})
    if not conservation.get("ok"):
        errors.append("changes.json conservation flag is false/missing")
    if conservation.get("input_candidate_count") != len(candidate_ids):
        errors.append("changes.json input candidate count disagrees with input")

    # Every applied post-raw semantic revision must preserve before/after values.
    # An initial C02 build has no declared revisions; no skip flag is involved.
    revision_policy = changes_doc.get("revision_policy")
    if revision_policy not in {"applied", "none_declared_initial_build"}:
        errors.append("changes.json has no explicit initial-build/applied revision policy")
    for revision in source_input.get("revisions", []):
        rid = revision.get("revision_id")
        record = next((x for x in changes if x.get("revision_id") == rid), None)
        if revision_policy == "none_declared_initial_build":
            errors.append(f"initial-build policy unexpectedly contains revision: {rid}")
            continue
        if record is None:
            errors.append(f"declared revision absent from changes.json: {rid}")
            continue
        if not revision.get("reason") or not record.get("fields"):
            errors.append(f"revision lacks reason or before/after fields: {rid}")

    request_ids = {x.get("request_id") for x in source_input.get("change_requests", [])}
    logged_requests = {x.get("request_id") for x in changes if x.get("request_id")}
    if request_ids != logged_requests:
        errors.append(f"change-request conservation mismatch: {sorted(request_ids-logged_requests)}")

    expected_hash = sha256(input_path)
    if run_log.get("input_sha256") != expected_hash:
        errors.append("run-log input_sha256 does not match the frozen input")
    if curation_path is not None and run_log.get("curation_sha256") != sha256(Path(curation_path)):
        errors.append("run-log curation_sha256 does not match the Agent curation snapshot")
    if revision_requests_path is not None and run_log.get("revision_requests_sha256") != sha256(Path(revision_requests_path)):
        errors.append("run-log revision_requests_sha256 does not match the post-raw revision requests")
    if revision_requests_path is None and run_log.get("revision_requests_sha256") is not None:
        errors.append("run-log unexpectedly references external revision requests")
    if run_log.get("case_id") != source_input.get("case_id"): 
        errors.append("run-log case_id mismatch")
    if run_log.get("network_access") != "none during replay; embedded excerpts only":
        errors.append("run-log must distinguish offline replay from earlier online collection")
    summary = (case_dir / "summary.md").read_text(encoding="utf-8") if (case_dir / "summary.md").is_file() else ""
    for token in (f"收录术语：{len(terms)}", f"待补证：{len(pending)}", f"独立来源：{len(sources)}"):
        if token not in summary:
            errors.append(f"summary.md count missing/inconsistent: {token}")
    if "公平 A/B" not in summary or "不声称" not in summary:
        errors.append("summary.md must state that no fair A/B gain claim is made")

    metrics = {
        "collected_terms": len(terms), "pending_terms": len(pending),
        "independent_sources": len(sources), "evidence_records": len(evidence),
        "changes": len(changes), "input_candidates": len(candidate_ids),
        "merged_terms": len(merge_old), "merged_source_entrances": len(source_merge_old),
        "input_sha256": expected_hash,
    }
    for doc, key, value in ((terms_doc, "term_count", len(terms)),
                            (pending_doc, "pending_count", len(pending)),
                            (sources_doc, "source_count", len(sources)),
                            (evidence_doc, "evidence_count", len(evidence))):
        if doc.get(key) != value:
            errors.append(f"declared {key} disagrees with list length")
    if pending:
        warnings.append(f"{len(pending)} candidate(s) remain pending; structural QA is not academic completion")
    return {"ok": not errors, "error_count": len(errors), "warning_count": len(warnings),
            "errors": errors, "warnings": warnings, "metrics": metrics,
            "scope": "relational and quotation QA; not a substitute for semantic or external scholarly review"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-dir", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--curation", type=Path, help="separate Agent semantic curation snapshot for source-only C02 input")
    parser.add_argument("--revision-requests", type=Path, help="separate post-raw revision requests bound to raw artifact hashes")
    parser.add_argument("--json", type=Path, dest="json_output")
    args = parser.parse_args()
    report = validate_case(args.case_dir, args.input, args.curation, args.revision_requests)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(rendered + "\n", encoding="utf-8")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

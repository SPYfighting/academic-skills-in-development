#!/usr/bin/env python3
"""Non-blocking question/method/result/limitation coverage checklist."""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
from contract import write_json

SECTIONS = ("question", "method", "result", "limitation")
TAG = "evidence-guided-academic-slides-v1.2.0"


def _strings(value):
    return [str(item) for item in value] if isinstance(value, list) else []


def _page_refs(items):
    seen, output = set(), []
    for item in items:
        if not isinstance(item, dict):
            continue
        ref = {"source": str(item.get("source", "")), "page": item.get("page")}
        key = (ref["source"], str(ref["page"]))
        if ref["source"] and ref["page"] not in (None, "") and key not in seen:
            seen.add(key)
            output.append(ref)
    return output


def assess_paper_coverage(plan, evidence_index):
    """Return source/coverage visibility only; never return a blocking error.

    Source absence is an explicit Agent source-review declaration, not a claim
    that keyword matching proves absence. Existing slides supply a conservative
    fallback for source presence when no declaration was authored.
    """
    pages = plan.get("pages", []) if isinstance(plan, dict) else []
    evidence = plan.get("evidence", []) if isinstance(plan, dict) else []
    evidence_by_id = {str(item.get("id")): item for item in evidence if isinstance(item, dict)}
    declared = plan.get("paper_coverage", {}) if isinstance(plan, dict) else {}
    global_warnings = []
    if not isinstance(declared, dict):
        declared = {}
        global_warnings.append({"type": "paper_coverage_declaration_invalid",
                                "message": "paper_coverage is not an object; checklist uses only verifiable slide evidence."})
    sections, warnings = {}, list(global_warnings)
    for section in SECTIONS:
        record = declared.get(section, {})
        if not isinstance(record, dict):
            record = {}
            warnings.append({"type": "paper_coverage_declaration_invalid", "section": section,
                             "message": "Section declaration is not an object; source presence is unverified."})
        role_pages = [(index, page) for index, page in enumerate(pages, 1)
                      if isinstance(page, dict) and str(page.get("slide_role", "")).lower() == section]
        covered_ids = []
        slide_pages = []
        for number, page in role_pages:
            ids = _strings(page.get("evidence_ids", []))
            covered_ids.extend(item for item in ids if item not in covered_ids)
            slide_pages.append({"page_id": str(page.get("page_id", page.get("id", f"p{number}"))),
                                "slide_number": number, "evidence_ids": ids})
        explicit_presence = record.get("source_present") if isinstance(record.get("source_present"), bool) else None
        source_present = explicit_presence if explicit_presence is not None else (True if covered_ids else None)
        declared_ids = _strings(record.get("source_evidence_ids", record.get("evidence_ids", [])))
        source_ids = declared_ids or list(covered_ids)
        unknown_ids = [item for item in source_ids if item not in evidence_by_id]
        source_cards = []
        for evidence_id in source_ids:
            card = evidence_by_id.get(evidence_id)
            if card is not None:
                source_cards.append({key: card.get(key) for key in
                                     ("id", "source", "page", "locator", "type", "quote")})
        uncovered_ids = [item for item in source_ids if item not in covered_ids]
        declared_pages = _page_refs(record.get("source_pages", []))
        source_pages = _page_refs(declared_pages + source_cards)
        indexed_pages = _page_refs(evidence_index.get("pages", []) if isinstance(evidence_index, dict) else [])
        reviewed_pages = _page_refs(record.get("reviewed_pages", [])) or (indexed_pages if source_present is False else [])
        reason = str(record.get("reason", "")).strip()
        section_warnings = []
        inconsistent_absence = source_present is False and bool(role_pages or source_ids)
        if inconsistent_absence:
            status = "partial"
            section_warnings.append({"type": "paper_coverage_inconsistent_absence", "section": section,
                                     "message": "Declared source absence conflicts with section slides/evidence; review the source declaration."})
        elif source_present is False:
            status = "limited"
            section_warnings.append({"type": "paper_section_limited", "section": section,
                                     "reason": reason or "Agent source review declares this section absent from the supplied paper; no content was invented."})
        elif source_present is True and (not role_pages or not covered_ids or uncovered_ids or unknown_ids):
            status = "partial"
            section_warnings.append({"type": "paper_section_uncovered", "section": section,
                                     "message": "The source section exists but is not fully represented by section slides and attached evidence.",
                                     "uncovered_source_evidence_ids": uncovered_ids,
                                     "unknown_source_evidence_ids": unknown_ids})
        elif source_present is True:
            status = "covered"
        else:
            status = "partial"
            section_warnings.append({"type": "paper_section_unverified", "section": section,
                                     "message": "Source presence and slide coverage are not explicitly established; no absence is inferred."})
        warnings.extend(section_warnings)
        sections[section] = {
            "source_present": source_present,
            "source_presence_basis": ("agent_declared_source_review" if explicit_presence is not None else
                                      "cited_section_slide_evidence" if source_present is True else "unverified"),
            "source_pages": source_pages,
            "source_evidence_ids": source_ids,
            "source_evidence": source_cards,
            "reviewed_pages": reviewed_pages,
            "slide_pages": slide_pages,
            "covered_evidence_ids": covered_ids,
            "uncovered_source_evidence_ids": uncovered_ids,
            "status": status,
            "warning": bool(section_warnings),
            "warnings": section_warnings,
            "reason": reason or None,
        }
    summary = {
        "covered_sections": [section for section in SECTIONS if sections[section]["status"] == "covered"],
        "partial_sections": [section for section in SECTIONS if sections[section]["status"] == "partial"],
        "limited_sections": [section for section in SECTIONS if sections[section]["status"] == "limited"],
        "all_four_sections_accounted_for": all(sections[section]["status"] in {"covered", "limited"} for section in SECTIONS),
        "blocking": False,
        "absence_detection": "explicit Agent source review; lexical absence is not treated as proof",
    }
    return {"schema_version": "paper-section-coverage/v1", "tag": TAG, "blocking": False,
            "sections": sections, "summary": summary, "warnings": warnings}


def write_coverage_outputs(output_dir, case_id, coverage):
    output_dir = Path(output_dir)
    document = dict(coverage)
    document["case_id"] = case_id
    write_json(output_dir / "paper_coverage.json", document)
    lines = ["# Paper section coverage (non-blocking)", "",
             "Statuses: `covered`, `partial` (warning), or `limited` (source-reviewed absence). "
             "This checklist never rejects the core PPTX.", ""]
    for section in SECTIONS:
        item = document["sections"][section]
        lines.extend([f"## {section} — {item['status']}", "",
                      f"Source present: `{item['source_present']}`; basis: {item['source_presence_basis']}.", ""])
        if item["source_pages"]:
            lines.append("Source pages: " + ", ".join(f"{ref['source']} p.{ref['page']}" for ref in item["source_pages"]))
        else:
            lines.append("Source pages: none; absence is based only on the recorded source review.")
        lines.append("")
        for card in item["source_evidence"]:
            lines.append(f"- `{card.get('id')}` — {card.get('source')} p.{card.get('page')}, {card.get('locator')}: “{card.get('quote')}”")
        if not item["source_evidence"]:
            lines.append("- Source evidence: none recorded.")
        for warning in item["warnings"]:
            lines.append(f"- Warning `{warning['type']}`: {warning.get('message') or warning.get('reason')}")
        lines.append("")
    (output_dir / "paper_coverage.md").write_text("\n".join(lines), encoding="utf-8")
    return document

#!/usr/bin/env python3
"""Deterministic, evidence-bound literature screening and ranking.

The Harness agent performs semantic assessment and writes assessments JSON.
This script validates evidence, conserves every input record, groups duplicates,
ranks deterministically, checks the output contract, and exports audit files.
It uses only the Python standard library and never performs network requests.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any

VERSION = "1.1.0"
DEFAULT_LABELS = {
    "include_direct": 0,
    "include_indirect": 1,
    "uncertain": 2,
    "exclude": 3,
}
LABEL_ALIASES = {
    "direct": "include_direct",
    "relevant": "include_direct",
    "include": "include_direct",
    "keep": "include_direct",
    "indirect": "include_indirect",
    "background": "include_indirect",
    "review": "uncertain",
    "maybe": "uncertain",
    "pending": "uncertain",
    "irrelevant": "exclude",
    "reject": "exclude",
}
CANDIDATE_KEYS = ("candidates", "records", "papers", "documents", "results", "items")
DOI_PREFIXES = (
    "https://doi.org/",
    "http://doi.org/",
    "https://dx.doi.org/",
    "http://dx.doi.org/",
    "doi:",
)


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def atomic_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def write_json(path: Path, obj: Any) -> None:
    atomic_text(path, json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def normalize_doi(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    for prefix in DOI_PREFIXES:
        if text.startswith(prefix):
            text = text[len(prefix) :]
            break
    return text.strip()


def normalize_title(value: Any) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).lower()
    text = "".join("" if unicodedata.category(ch).startswith("P") else ch for ch in text)
    return " ".join(text.split())


def first_author_surname(value: Any) -> str:
    if not value:
        return ""
    if isinstance(value, list):
        value = value[0] if value else ""
    if isinstance(value, dict):
        value = value.get("family") or value.get("name") or value.get("fullName") or ""
    text = unicodedata.normalize("NFKC", str(value)).strip().lower()
    if "," in text:
        text = text.split(",", 1)[0]
    else:
        text = text.split()[0] if text.split() else ""
    return normalize_title(text)


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def find_candidates(case: dict[str, Any]) -> tuple[list[Any], str | None]:
    for key in CANDIDATE_KEYS:
        value = case.get(key)
        if isinstance(value, list):
            return value, key
    return [], None


def normalize_criteria(raw: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if raw is None:
        return [], []
    if isinstance(raw, dict):
        if isinstance(raw.get("criteria"), list):
            raw = raw["criteria"]
        else:
            raw = [{"id": str(k), "text": as_text(v)} for k, v in raw.items()]
    if not isinstance(raw, list):
        return [], []
    out: list[dict[str, Any]] = []
    collisions: list[dict[str, Any]] = []
    seen: set[str] = set()
    for idx, item in enumerate(raw, 1):
        if isinstance(item, str):
            item = {"text": item}
        if not isinstance(item, dict):
            continue
        original_cid = str(item.get("id") or item.get("criterion_id") or f"C{idx}")
        cid = original_cid
        if cid in seen:
            cid = f"{original_cid}::dup-{idx:04d}"
            collisions.append({"original_id": original_cid, "internal_id": cid, "input_index": idx})
        seen.add(cid)
        ctype = str(item.get("type") or item.get("kind") or "hard").lower()
        if ctype not in {"hard", "soft"}:
            ctype = "hard"
        out.append(
            {
                "id": cid,
                "original_id": original_cid,
                "input_index": idx,
                "text": as_text(item.get("text") or item.get("description") or item.get("rule")),
                "type": ctype,
                "terms": [as_text(x) for x in item.get("terms", []) if as_text(x)],
            }
        )
    return out, collisions


def normalize_candidate(raw: Any, index: int) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raw = {"title": as_text(raw)}
    rid = raw.get("id") or raw.get("record_id") or raw.get("paper_id") or raw.get("doc_id")
    if rid is None:
        rid = normalize_doi(raw.get("doi")) or f"record-{index:04d}"
    title = as_text(raw.get("title") or raw.get("name") or "")
    abstract = as_text(raw.get("abstract") or raw.get("summary") or raw.get("abstractText") or "")
    text = as_text(raw.get("text") or raw.get("full_text") or "")
    authors = raw.get("authors") or raw.get("author") or raw.get("authorString") or []
    source = as_text(raw.get("source") or raw.get("database") or raw.get("provider") or "unknown")
    year = raw.get("year") or raw.get("pubYear") or raw.get("publication_year")
    if year is None and isinstance(raw.get("published"), dict):
        parts = raw["published"].get("date-parts") or []
        if parts and isinstance(parts[0], list) and parts[0]:
            year = parts[0][0]
    try:
        year = int(year) if year is not None else None
    except (TypeError, ValueError):
        year = None
    doi = normalize_doi(raw.get("doi") or raw.get("DOI"))
    missing_fields = [field for field, value in {
        "title": title,
        "abstract": abstract,
        "year": year,
        "doi": doi,
        "authors": authors,
        "source": source if source != "unknown" else "",
    }.items() if value in (None, "", [])]
    metadata_limitations = []
    if "title" in missing_fields:
        metadata_limitations.append("title missing")
    if "abstract" in missing_fields:
        metadata_limitations.append("abstract missing; semantic evidence limited")
    if "year" in missing_fields:
        metadata_limitations.append("year missing or invalid")
    if "doi" in missing_fields:
        metadata_limitations.append("DOI missing; identity relies on other fields")
    if "authors" in missing_fields:
        metadata_limitations.append("authors missing")
    if "source" in missing_fields:
        metadata_limitations.append("source missing")
    return {
        "record_id": str(rid),
        "original_id": str(rid),
        "input_index": index,
        "title": title,
        "abstract": abstract,
        "text": text,
        "year": year,
        "doi": doi,
        "authors": authors,
        "source": source,
        "type": as_text(raw.get("type") or raw.get("pubType") or ""),
        "missing_fields": missing_fields,
        "metadata_limitations": metadata_limitations,
        "raw": raw,
    }


def label_schema(case: dict[str, Any]) -> tuple[dict[str, int], list[dict[str, Any]]]:
    raw = case.get("label_schema") or case.get("labels")
    issues: list[dict[str, Any]] = []
    if isinstance(raw, dict):
        out: dict[str, int] = {}
        for key, value in raw.items():
            if isinstance(value, dict):
                tier = value.get("tier", value.get("order", len(out)))
            else:
                tier = value
            label = str(key).lower()
            try:
                if isinstance(tier, bool):
                    raise ValueError
                if isinstance(tier, float) and (not math.isfinite(tier) or not tier.is_integer()):
                    raise ValueError
                parsed = int(tier)
            except (TypeError, ValueError, OverflowError):
                issues.append({"label": label, "raw_tier": tier, "reason": "tier must be a finite integer or integer-convertible value", "fallback_tier": len(out)})
                parsed = len(out)
            out[label] = parsed
        return (out or dict(DEFAULT_LABELS)), issues
    if isinstance(raw, list) and raw:
        return {str(label).lower(): idx for idx, label in enumerate(raw)}, issues
    return dict(DEFAULT_LABELS), issues


def infer_semantic_role(label: str) -> str | None:
    lowered = str(label).strip().lower()
    if lowered in DEFAULT_LABELS:
        return lowered
    alias = LABEL_ALIASES.get(lowered)
    return alias if alias in DEFAULT_LABELS else None


def build_label_roles(case: dict[str, Any], labels: dict[str, int]) -> dict[str, str]:
    raw = case.get("label_roles") or case.get("semantic_labels") or {}
    if not isinstance(raw, dict):
        raw = {}
    schema = case.get("label_schema") or case.get("labels")
    if isinstance(schema, dict):
        for key, value in schema.items():
            if isinstance(value, dict):
                role = value.get("semantic_role") or value.get("role")
                if role:
                    raw = dict(raw)
                    raw[str(key).lower()] = role
    roles: dict[str, str] = {}
    for label in labels:
        explicit = raw.get(label) or raw.get(str(label).lower())
        role = infer_semantic_role(str(explicit)) if explicit else infer_semantic_role(label)
        if role:
            roles[label] = role
    return roles


def normalize_assessments(raw: Any) -> dict[str, dict[str, Any]]:
    if raw is None:
        return {}
    if isinstance(raw, dict):
        if isinstance(raw.get("assessments"), list):
            raw = raw["assessments"]
        else:
            converted = []
            for rid, value in raw.items():
                if isinstance(value, dict):
                    value = dict(value)
                    value.setdefault("record_id", rid)
                    converted.append(value)
            raw = converted
    if not isinstance(raw, list):
        return {}
    out: dict[str, dict[str, Any]] = {}
    duplicates: list[str] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        rid = item.get("record_id") or item.get("id") or item.get("paper_id")
        if rid is None:
            continue
        rid = str(rid)
        if rid in out:
            duplicates.append(rid)
        else:
            out[rid] = item
    if duplicates:
        out["__duplicate_assessment_ids__"] = {"ids": sorted(set(duplicates))}
    return out


def evidence_quote(evidence: Any) -> tuple[str, str]:
    if isinstance(evidence, str):
        return "", evidence
    if isinstance(evidence, dict):
        return as_text(evidence.get("field") or evidence.get("source_field")), as_text(
            evidence.get("quote") or evidence.get("text") or evidence.get("snippet")
        )
    return "", ""


def evidence_field_known(candidate: dict[str, Any], field: str) -> bool:
    if not field:
        return False
    canonical = {"title", "abstract", "summary", "text", "full_text", "combined"}
    if field in canonical:
        return True
    aliases = candidate.get("field_aliases") if isinstance(candidate.get("field_aliases"), dict) else {}
    target = aliases.get(field) or aliases.get(str(field).lower())
    if target:
        return str(target) in canonical or (isinstance(candidate.get("raw"), dict) and str(target) in candidate["raw"])
    raw = candidate.get("raw")
    return isinstance(raw, dict) and field in raw


def evidence_field_text(candidate: dict[str, Any], field: str) -> str:
    mapping = {
        "title": candidate["title"],
        "abstract": candidate["abstract"],
        "summary": candidate["abstract"],
        "text": candidate["text"],
        "full_text": candidate["text"],
        "combined": "\n".join(x for x in [candidate["title"], candidate["abstract"], candidate["text"]] if x),
    }
    if field in mapping:
        return mapping[field]
    aliases = candidate.get("field_aliases") if isinstance(candidate.get("field_aliases"), dict) else {}
    target = aliases.get(field) or aliases.get(str(field).lower())
    if target:
        target = str(target)
        if target in mapping:
            return mapping[target]
        raw = candidate.get("raw")
        if isinstance(raw, dict) and target in raw:
            return as_text(raw[target])
        return ""
    raw = candidate.get("raw")
    if field and isinstance(raw, dict) and field in raw:
        return as_text(raw[field])
    return ""


def validate_assessment(
    candidate: dict[str, Any],
    assessment: dict[str, Any] | None,
    criteria: list[dict[str, Any]],
    labels: dict[str, int],
    aliases: dict[str, str],
    label_roles: dict[str, str],
) -> tuple[dict[str, Any], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    role_to_label: dict[str, str] = {}
    for candidate_label in sorted(labels, key=lambda x: labels[x]):
        role = label_roles.get(candidate_label) or infer_semantic_role(candidate_label)
        if role and role not in role_to_label:
            role_to_label[role] = candidate_label
    unsupported_reported = False

    def downgrade_to_uncertain() -> None:
        nonlocal label, semantic_role, unsupported_reported
        semantic_role = "uncertain"
        target = role_to_label.get("uncertain")
        if target is not None:
            label = target
        else:
            label = "unsupported_uncertain"
            if not unsupported_reported:
                errors.append("unsupported: no label with uncertain semantic role is declared")
                unsupported_reported = True

    if assessment is None:
        assessment = {}
        warnings.append("missing assessment; downgraded to uncertain")
    raw_label = str(assessment.get("label") or assessment.get("decision") or "uncertain")
    label = aliases.get(raw_label.lower(), raw_label.lower())
    if label not in labels:
        inferred_role = infer_semantic_role(label)
        if inferred_role in role_to_label:
            label = role_to_label[inferred_role]
        else:
            errors.append(f"unknown label: {raw_label}")
            downgrade_to_uncertain()
    semantic_role = label_roles.get(label) or infer_semantic_role(label)
    if semantic_role not in DEFAULT_LABELS:
        errors.append(f"unsupported semantic role for label: {label}")
        downgrade_to_uncertain()
    try:
        confidence = float(assessment.get("confidence", 0.0))
        if not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("confidence must be a number between 0 and 1")
        confidence = 0.0
    reason = as_text(assessment.get("reason") or assessment.get("rationale") or "")
    raw_criteria = assessment.get("criteria") or assessment.get("criteria_assessment") or []
    if isinstance(raw_criteria, dict):
        raw_criteria = [{"criterion_id": k, "status": v} for k, v in raw_criteria.items()]
    if not isinstance(raw_criteria, list):
        raw_criteria = []
    by_id: dict[str, dict[str, Any]] = {}
    for item in raw_criteria:
        if not isinstance(item, dict):
            continue
        cid = str(item.get("criterion_id") or item.get("id") or "")
        if cid in by_id:
            errors.append(f"duplicate criterion assessment: {cid}")
        else:
            by_id[cid] = item
    criterion_map = {c["id"]: c for c in criteria}
    for cid in by_id:
        if cid not in criterion_map:
            errors.append(f"unknown criterion id: {cid}")
    assessed: list[dict[str, Any]] = []
    for criterion in criteria:
        item = by_id.get(criterion["id"])
        if item is None:
            assessed.append(
                {
                    "criterion_id": criterion["id"],
                    "type": criterion["type"],
                    "status": "uncertain",
                    "evidence": {"field": "", "quote": "", "field_known": False, "valid": False},
                    "note": "no assessment supplied",
                }
            )
            warnings.append(f"missing criterion assessment: {criterion['id']}")
            continue
        status = str(item.get("status") or item.get("result") or "uncertain").lower()
        if status not in {"met", "not_met", "uncertain"}:
            errors.append(f"invalid criterion status for {criterion['id']}: {status}")
            status = "uncertain"
        field, quote = evidence_quote(item.get("evidence"))
        field_known = evidence_field_known(candidate, field)
        valid = field_known and bool(quote) and quote in evidence_field_text(candidate, field)
        if not field_known:
            warnings.append(f"unknown evidence field for {criterion['id']}: {field or '<empty>'}")
        elif quote and not valid:
            warnings.append(f"evidence is not an exact input substring for {criterion['id']}")
        if status in {"met", "not_met"} and not valid:
            errors.append(f"evidence is not an exact input substring for {criterion['id']}")
            status = "uncertain"
        assessed.append(
            {
                "criterion_id": criterion["id"],
                "type": criterion["type"],
                "status": status,
                "evidence": {"field": field, "quote": quote, "field_known": field_known, "valid": valid},
                "note": as_text(item.get("note") or ""),
            }
        )
    hard = [x for x in assessed if x["type"] == "hard"]
    soft = [x for x in assessed if x["type"] == "soft"]
    hard_met = sum(x["status"] == "met" for x in hard)
    hard_not_met = sum(x["status"] == "not_met" for x in hard)
    soft_met = sum(x["status"] == "met" for x in soft)
    if not criteria:
        warnings.append("no structured criteria; semantic conclusion is uncertain")
        if semantic_role in {"include_direct", "include_indirect", "exclude"}:
            downgrade_to_uncertain()
    if semantic_role == "include_direct" and hard and hard_met != len(hard):
        errors.append("direct inclusion requires every hard criterion to be met")
        downgrade_to_uncertain()
    if semantic_role == "include_indirect" and hard_not_met:
        errors.append("inclusion label conflicts with a hard criterion not met")
        downgrade_to_uncertain()
    if semantic_role == "exclude" and hard and hard_not_met == 0:
        errors.append("exclusion label lacks a hard criterion not met")
        downgrade_to_uncertain()
    evidence_count = sum(x["evidence"]["valid"] for x in assessed)
    result = {
        "record_id": candidate["record_id"],
        "label": label,
        "semantic_role": semantic_role,
        "tier": labels.get(label, len(labels)),
        "confidence": round(confidence, 6),
        "reason": reason,
        "criteria": assessed,
        "hard_coverage": round(hard_met / len(hard), 6) if hard else 0.0,
        "soft_coverage": round(soft_met / len(soft), 6) if soft else 0.0,
        "evidence_completeness": round(evidence_count / len(assessed), 6) if assessed else 0.0,
        "uncertainty": [w for w in warnings if "missing" in w or "no structured" in w],
    }
    return result, errors, warnings


def duplicate_groups(records: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], set[str]]:
    parent = list(range(len(records)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    doi_index: dict[str, int] = {}
    for i, rec in enumerate(records):
        if rec["doi"]:
            if rec["doi"] in doi_index:
                union(i, doi_index[rec["doi"]])
            else:
                doi_index[rec["doi"]] = i
    exact_members: dict[int, list[int]] = {}
    for i in range(len(records)):
        exact_members.setdefault(find(i), []).append(i)

    groups: list[dict[str, Any]] = []
    canonical_indices: set[int] = set()
    for members in exact_members.values():
        if len(members) == 1:
            canonical_indices.add(members[0])
            continue
        ranked = sorted(
            members,
            key=lambda i: (
                -sum(bool(records[i][k]) for k in ("title", "abstract", "year", "source")),
                "preprint" in records[i]["type"].lower(),
                records[i]["record_id"],
            ),
        )
        canonical = ranked[0]
        canonical_indices.add(canonical)
        groups.append(
            {
                "group_id": "dup-" + hashlib.sha256("|".join(sorted(records[i]["record_id"] for i in members)).encode()).hexdigest()[:12],
                "relation": "exact_doi_duplicate",
                "auto_merged": True,
                "needs_review": False,
                "canonical_record_id": records[canonical]["record_id"],
                "members": [
                    {
                        "record_id": records[i]["record_id"],
                        "doi": records[i]["doi"],
                        "canonical": i == canonical,
                    }
                    for i in sorted(members, key=lambda x: records[x]["record_id"])
                ],
                "evidence": "shared normalized DOI",
            }
        )

    title_index: dict[tuple[str, str], list[int]] = {}
    for i, rec in enumerate(records):
        if not rec["title"]:
            continue
        key = (normalize_title(rec["title"]), first_author_surname(rec["authors"]))
        if key[0] and key[1]:
            title_index.setdefault(key, []).append(i)
    for (title, surname), members in title_index.items():
        if len(members) < 2:
            continue
        for a_pos in range(len(members)):
            for b_pos in range(a_pos + 1, len(members)):
                a, b = members[a_pos], members[b_pos]
                if records[a]["doi"] and records[a]["doi"] == records[b]["doi"]:
                    continue
                ya, yb = records[a]["year"], records[b]["year"]
                if ya is not None and yb is not None and ya != yb:
                    continue
                groups.append(
                    {
                        "group_id": "ver-" + hashlib.sha256(f"{records[a]['record_id']}|{records[b]['record_id']}".encode()).hexdigest()[:12],
                        "relation": "possible_version",
                        "auto_merged": False,
                        "needs_review": True,
                        "canonical_record_id": None,
                        "members": [
                            {"record_id": records[a]["record_id"], "doi": records[a]["doi"], "canonical": False},
                            {"record_id": records[b]["record_id"], "doi": records[b]["doi"], "canonical": False},
                        ],
                        "evidence": f"exact normalized title and first-author surname; years={ya},{yb}",
                    }
                )
    return groups, canonical_indices


def contract_fields(case: dict[str, Any]) -> list[str]:
    raw = case.get("output_contract")
    if raw is None:
        raw = case.get("required_result_fields")
    if raw is None:
        raw = case.get("result_fields")
    if isinstance(raw, list):
        return [str(x) for x in raw]
    if isinstance(raw, dict):
        if isinstance(raw.get("fields"), list):
            return [str(x.get("name") if isinstance(x, dict) else x) for x in raw["fields"]]
        if isinstance(raw.get("required_fields"), list):
            return [str(x) for x in raw["required_fields"]]
        return [str(k) for k in raw.keys()]
    return []


def ensure_contract_fields(result: dict[str, Any], fields: list[str]) -> list[str]:
    missing = []
    for field in fields:
        if field not in result:
            result[field] = None
            missing.append(field)
    return missing


def export_csv(path: Path, records: list[dict[str, Any]], rank_by_id: dict[str, int]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["record_id", "label", "rank", "tie_group", "score", "title", "doi", "source", "reason"])
        for rec in records:
            writer.writerow(
                [
                    rec["record_id"],
                    rec["label"],
                    rank_by_id.get(rec["record_id"], ""),
                    rec["tie_group"],
                    rec["score"],
                    rec["title"],
                    rec["doi"],
                    rec["source"],
                    rec["reason"],
                ]
            )


def run(case: dict[str, Any], assessments_raw: Any) -> dict[str, Any]:
    case_id = str(case.get("case_id") or case.get("id") or "unknown")
    candidates_raw, candidate_key = find_candidates(case)
    criteria, criterion_id_collisions = normalize_criteria(case.get("criteria") or case.get("eligibility_criteria") or case.get("inclusion_criteria"))
    labels, label_tier_issues = label_schema(case)
    label_roles = build_label_roles(case, labels)
    aliases = dict(LABEL_ALIASES)
    custom_aliases = case.get("label_aliases")
    if isinstance(custom_aliases, dict):
        aliases.update({str(k).lower(): str(v).lower() for k, v in custom_aliases.items()})
    candidates = [normalize_candidate(raw, i) for i, raw in enumerate(candidates_raw, 1)]
    field_aliases = case.get("field_aliases") if isinstance(case.get("field_aliases"), dict) else {}
    seen_ids: dict[str, int] = {}
    id_collisions: list[dict[str, Any]] = []
    for candidate in candidates:
        candidate["field_aliases"] = field_aliases
        original = candidate["record_id"]
        if original in seen_ids:
            proxy = f"{original}::dup-{candidate['input_index']:04d}"
            candidate["record_id"] = proxy
            id_collisions.append({"original_id": original, "proxy_id": proxy, "input_index": candidate["input_index"]})
        else:
            seen_ids[original] = candidate["input_index"]
    assessments = normalize_assessments(assessments_raw)
    duplicate_assessment_ids = assessments.pop("__duplicate_assessment_ids__", {}).get("ids", [])
    errors: list[str] = []
    warnings: list[str] = []
    if candidate_key is None:
        errors.append("no candidate list found")
    if duplicate_assessment_ids:
        errors.append("duplicate assessments: " + ", ".join(duplicate_assessment_ids))
    if id_collisions:
        warnings.append("duplicate candidate ids received deterministic proxy ids")
    if criterion_id_collisions:
        warnings.append("duplicate criterion ids received deterministic internal ids")
    if label_tier_issues:
        warnings.append("invalid label tiers recorded with deterministic fallbacks")
    records: list[dict[str, Any]] = []
    for candidate in candidates:
        record, rec_errors, rec_warnings = validate_assessment(
            candidate, assessments.get(candidate["record_id"]), criteria, labels, aliases, label_roles
        )
        errors.extend(f"{candidate['record_id']}: {e}" for e in rec_errors)
        warnings.extend(f"{candidate['record_id']}: {w}" for w in rec_warnings)
        record.update(
            {
                "input_index": candidate["input_index"],
                "title": candidate["title"],
                "abstract": candidate["abstract"],
                "year": candidate["year"],
                "doi": candidate["doi"],
                "authors": candidate["authors"],
                "source": candidate["source"],
                "type": candidate["type"],
                "raw": candidate["raw"],
                "original": candidate["raw"],
                "original_id": candidate["original_id"],
                "missing_fields": candidate["missing_fields"],
                "metadata_limitations": candidate["metadata_limitations"],
            }
        )
        records.append(record)
    groups, canonical_indices = duplicate_groups(candidates)
    canonical_ids = {candidates[i]["record_id"] for i in canonical_indices}
    for rec in records:
        rec["canonical"] = rec["record_id"] in canonical_ids
        rec["score"] = round(
            100 * (1 - rec["tier"] / max(len(labels), 1))
            + 20 * rec["hard_coverage"]
            + 10 * rec["evidence_completeness"]
            + 5 * rec["confidence"]
            + 5 * rec["soft_coverage"],
            6,
        )
        rec["score_components"] = {
            "tier": rec["tier"],
            "hard_coverage": rec["hard_coverage"],
            "evidence_completeness": rec["evidence_completeness"],
            "confidence": rec["confidence"],
            "soft_coverage": rec["soft_coverage"],
        }
        rec["tie_group"] = hashlib.sha256(
            json.dumps(rec["score_components"], sort_keys=True).encode("utf-8")
        ).hexdigest()[:12]
    ranking_records = [r for r in records if r["canonical"]]
    ranking_records.sort(
        key=lambda r: (
            r["tier"],
            -r["hard_coverage"],
            -r["evidence_completeness"],
            -r["confidence"],
            -r["soft_coverage"],
            normalize_title(r["title"]),
            r["doi"],
            r["record_id"],
        )
    )
    ranking = []
    for rank, rec in enumerate(ranking_records, 1):
        ranking.append(
            {
                "rank": rank,
                "record_id": rec["record_id"],
                "label": rec["label"],
                "tie_group": rec["tie_group"],
                "score": rec["score"],
                "score_components": rec["score_components"],
            }
        )
    k = case.get("k", case.get("top_k"))
    invalid_k = False
    try:
        k = int(k) if k is not None else None
        if k is not None and k < 0:
            invalid_k = True
            k = None
            warnings.append("negative k; full ranking returned")
    except (TypeError, ValueError):
        invalid_k = True
        k = None
        warnings.append("invalid k; full ranking returned")
    missing_fields = sorted({field for r in records for field in r["missing_fields"]})
    metadata_limitations = sorted({limitation for r in records for limitation in r["metadata_limitations"]})
    if missing_fields:
        warnings.append("metadata missing: " + ", ".join(missing_fields))
    result: dict[str, Any] = {
        "case_id": case_id,
        "schema_version": "literature-screening-result-v1",
        "skill_version": VERSION,
        "example": bool(case.get("_example")),
        "status": "success",
        "empty_fact": not records,
        "research_question": as_text(case.get("research_question") or case.get("question") or ""),
        "criteria": criteria,
        "label_schema": labels,
        "label_roles": label_roles,
        "missing_fields": missing_fields,
        "metadata_limitations": metadata_limitations,
        "input_count": len(records),
        "output_record_count": len(records),
        "canonical_count": len(canonical_ids),
        "records": records,
        "duplicate_groups": groups,
        "ranking": ranking,
        "top_k": ranking[:k] if k is not None else None,
        "k": k,
        "sources": sorted({r["source"] for r in records}),
        "uncertainty": [
            {"record_id": r["record_id"], "reasons": r["uncertainty"] + r["metadata_limitations"]}
            for r in records
            if r["uncertainty"] or r["metadata_limitations"]
        ],
        "change_log": [
            {"version": VERSION, "action": "validated assessments, grouped duplicates, ranked canonical records"}
        ],
        "budget_usage": {"model_requests_by_script": 0, "network_requests_by_script": 0},
        "qa": {
            "input_count": len(records),
            "assessed_count": sum(r["record_id"] in assessments for r in records),
            "canonical_count": len(canonical_ids),
            "ranking_count": len(ranking),
            "duplicate_group_count": len(groups),
            "invalid_evidence_count": sum(
                not c["evidence"]["valid"] for r in records for c in r["criteria"]
            ),
            "unknown_evidence_fields": sorted({
                c["evidence"]["field"] or "<empty>"
                for r in records
                for c in r["criteria"]
                if not c["evidence"].get("field_known", False)
            }),
            "id_collisions": id_collisions,
            "criterion_id_collisions": criterion_id_collisions,
            "label_tier_issues": label_tier_issues,
            "empty_fact": not records,
            "missing_fields": missing_fields,
            "metadata_limitations": metadata_limitations,
            "invalid_k": invalid_k,
            "errors": errors,
            "warnings": warnings,
        },
    }
    missing_contract = ensure_contract_fields(result, contract_fields(case))
    if missing_contract:
        warnings.append("output_contract fields filled as null: " + ", ".join(missing_contract))
    if errors or warnings or missing_contract:
        result["status"] = "partial"
        result["uncertainty"].append({
            "scope": "run",
            "errors": list(errors),
            "warnings": list(warnings),
            "missing_contract_fields": list(missing_contract),
        })
    elif not records:
        result["status"] = "empty"
    result["qa"]["missing_contract_fields"] = missing_contract
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default="/input/case.json")
    parser.add_argument("--assessments")
    parser.add_argument("--task")
    parser.add_argument("--output", default="/app/output/result.json")
    args = parser.parse_args()
    output = Path(args.output)
    try:
        case = read_json(Path(args.case))
        if not isinstance(case, dict):
            raise ValueError("case JSON must be an object")
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
        result = {
            "case_id": "unknown",
            "schema_version": "literature-screening-result-v1",
            "skill_version": VERSION,
            "status": "failed",
            "error": message,
            "records": [],
            "ranking": [],
            "sources": [],
            "uncertainty": [{"scope": "run", "errors": [message], "warnings": []}],
            "change_log": [],
            "qa": {"errors": [message], "warnings": [], "missing_contract_fields": []},
        }
        write_json(output, result)
        write_json(output.with_name("qa.json"), result["qa"])
        export_csv(output.with_name("screening.csv"), [], {})
        return 0
    assessments = None
    if args.assessments:
        try:
            assessments = read_json(Path(args.assessments))
        except Exception as exc:
            assessments = None
            case = dict(case)
            case["_assessment_load_error"] = f"{type(exc).__name__}: {exc}"
    try:
        result = run(case, assessments)
    except Exception as exc:
        message = f"{type(exc).__name__}: {exc}"
        result = {
            "case_id": str(case.get("case_id") or case.get("id") or "unknown"),
            "schema_version": "literature-screening-result-v1",
            "skill_version": VERSION,
            "status": "failed",
            "error": message,
            "records": [],
            "ranking": [],
            "sources": [],
            "uncertainty": [{"scope": "run", "errors": [message], "warnings": []}],
            "change_log": [],
            "qa": {"errors": [message], "warnings": [], "missing_contract_fields": []},
        }
        missing_contract = ensure_contract_fields(result, contract_fields(case))
        result["qa"]["missing_contract_fields"] = missing_contract
        if missing_contract:
            result["uncertainty"].append({
                "scope": "output_contract", "errors": [],
                "warnings": ["unavailable after run failure: " + ", ".join(missing_contract)],
                "missing_contract_fields": list(missing_contract),
            })
    if case.get("_assessment_load_error"):
        if result["status"] != "failed":
            result["status"] = "partial"
        result["qa"]["errors"].append(case["_assessment_load_error"])
        result.setdefault("uncertainty", []).append({
            "scope": "run", "errors": [case["_assessment_load_error"]], "warnings": [],
        })
    write_json(output, result)
    write_json(output.with_name("qa.json"), result["qa"])
    rank_by_id = {item["record_id"]: item["rank"] for item in result["ranking"]}
    export_csv(output.with_name("screening.csv"), result["records"], rank_by_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())

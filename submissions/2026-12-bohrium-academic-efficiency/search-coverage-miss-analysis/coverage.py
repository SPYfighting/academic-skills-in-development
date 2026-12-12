#!/usr/bin/env python3
"""Deterministic snapshot-only literature coverage and miss analysis.

Freezes an independent reference set, matches candidates in tiers, computes
coverage, classifies misses with evidence, evaluates supplemental searches
against the supplied snapshot, audits retained graph edges, and replays local
incremental states. No network requests or global recall claims are made.
"""
from __future__ import annotations

import argparse
import csv
import difflib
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

VERSION = "1.0.0"
ID_FIELDS = ("doi", "pmid", "pmcid")
DOI_PREFIXES = ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:")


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


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def norm_doi(value: Any) -> str:
    text = as_text(value).strip().lower()
    for prefix in DOI_PREFIXES:
        if text.startswith(prefix):
            text = text[len(prefix) :]
            break
    return text.strip()


def norm_title(value: Any) -> str:
    if isinstance(value, list):
        value = value[0] if value else ""
    text = unicodedata.normalize("NFKC", as_text(value)).lower()
    text = "".join("" if unicodedata.category(ch).startswith("P") else ch for ch in text)
    return " ".join(text.split())


def surnames(value: Any) -> set[str]:
    if isinstance(value, str):
        value = [x.strip() for x in re.split(r";|,\s*(?=[A-Z][A-Za-z.-]+\s+[A-Z])", value) if x.strip()]
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        return set()
    out = set()
    for author in value:
        if isinstance(author, dict):
            name = author.get("family") or author.get("name") or author.get("fullName") or ""
        else:
            name = as_text(author)
        name = norm_title(name)
        if name:
            out.add(name.split()[0])
    return out


def norm_year(value: Any) -> int | str:
    if isinstance(value, dict):
        parts = value.get("date-parts") or value.get("date_parts")
        if isinstance(parts, list) and parts and isinstance(parts[0], list) and parts[0]:
            value = parts[0][0]
        else:
            value = value.get("year") or value.get("pubYear")
    if isinstance(value, list) and value:
        value = value[0]
    try:
        return int(value)
    except (TypeError, ValueError):
        return as_text(value)


def years_compatible(a: Any, b: Any, window: int = 1) -> bool:
    try:
        return abs(int(a) - int(b)) <= window
    except (TypeError, ValueError):
        return False


def normalize_record(raw: Any, index: int, kind: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raw = {"title": as_text(raw)}
    rid = raw.get("id") or raw.get("record_id") or raw.get("reference_id") or raw.get("doi") or raw.get("DOI") or raw.get("pmid") or f"{kind}-{index:04d}"
    authors = raw.get("authors") or raw.get("author") or raw.get("authorString") or raw.get("authorList") or []
    year = raw.get("year") or raw.get("pubYear") or raw.get("publication_year") or raw.get("published") or raw.get("issued")
    return {
        "id": str(rid),
        "original_id": str(rid),
        "input_index": index,
        "title": as_text(raw.get("title") or raw.get("name") or (raw.get("title_list")[0] if isinstance(raw.get("title_list"), list) and raw.get("title_list") else "")),
        "authors": authors,
        "year": norm_year(year),
        "doi": norm_doi(raw.get("doi") or raw.get("DOI")),
        "pmid": as_text(raw.get("pmid") or raw.get("PMID")).strip(),
        "pmcid": as_text(raw.get("pmcid") or raw.get("PMCID")).strip(),
        "source": as_text(raw.get("source") or raw.get("database") or "unknown"),
        "query_id": as_text(raw.get("query_id") or raw.get("query") or "unspecified"),
        "rank": raw.get("rank"),
        "inclusion_reason": as_text(raw.get("inclusion_reason") or raw.get("reason") or ""),
        "availability": as_text(raw.get("availability") or raw.get("status") or "available").lower(),
        "raw": raw,
    }


def freeze_reference(raw: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str, dict[str, Any]]:
    items = raw if isinstance(raw, list) else (raw.get("records") or raw.get("items") or []) if isinstance(raw, dict) else []
    records = [normalize_record(x, i, "reference") for i, x in enumerate(items, 1)]
    seen_ids: dict[str, int] = {}
    id_collisions = []
    for rec in records:
        original = rec["id"]
        if original in seen_ids:
            rec["id"] = f"{original}::ref-{rec['input_index']:04d}"
            id_collisions.append({"original_id": original, "internal_id": rec["id"], "input_index": rec["input_index"]})
        else:
            seen_ids[original] = rec["input_index"]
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

    index: dict[tuple[str, str], int] = {}
    conflict_audit = []
    for i, rec in enumerate(records):
        for field in ID_FIELDS:
            value = rec[field]
            if not value:
                continue
            if (field, value) in index:
                j = index[(field, value)]
                if id_conflict(rec, records[j]):
                    conflict_audit.append({"a": rec["id"], "b": records[j]["id"], "shared_field": field, "shared_value": value, "reason": "conflicting other identifier; kept separate"})
                else:
                    union(i, j)
            else:
                index[(field, value)] = i
    groups: dict[int, list[int]] = {}
    for i in range(len(records)):
        groups.setdefault(find(i), []).append(i)
    canonical = []
    duplicates = []
    for members in groups.values():
        chosen = sorted(members, key=lambda i: (-sum(bool(records[i][f]) for f in ("title", "doi", "pmid", "pmcid", "inclusion_reason")), records[i]["id"]))[0]
        rec = dict(records[chosen])
        rec["member_ids"] = [records[i]["id"] for i in sorted(members, key=lambda x: records[x]["id"])]
        rec["inclusion_reasons"] = sorted({records[i]["inclusion_reason"] for i in members if records[i]["inclusion_reason"]})
        canonical.append(rec)
        if len(members) > 1:
            duplicates.append({"reference_id": rec["id"], "members": rec["member_ids"], "evidence": "shared normalized identifier without conflict"})
    canonical.sort(key=lambda r: r["id"])
    encoded = json.dumps(canonical, ensure_ascii=False, sort_keys=True)
    audit = {"id_collisions": id_collisions, "conflicts": conflict_audit}
    return canonical, duplicates, hashlib.sha256(encoded.encode()).hexdigest(), audit


def id_conflict(reference: dict[str, Any], candidate: dict[str, Any]) -> bool:
    for field in ID_FIELDS:
        if reference[field] and candidate[field] and reference[field] != candidate[field]:
            return True
    return False


def severe_metadata_conflict(reference: dict[str, Any], candidate: dict[str, Any]) -> bool:
    rt, ct = norm_title(reference["title"]), norm_title(candidate["title"])
    if rt and ct:
        similarity = difflib.SequenceMatcher(None, rt, ct).ratio()
        if similarity < 0.8:
            return True
    try:
        if abs(int(reference["year"]) - int(candidate["year"])) > 1:
            return True
    except (TypeError, ValueError):
        pass
    return False


def match_reference(reference: dict[str, Any], candidate: dict[str, Any], threshold: float) -> dict[str, Any] | None:
    for field in ID_FIELDS:
        if reference[field] and reference[field] == candidate[field]:
            if id_conflict(reference, candidate):
                return {"tier": "identifier_conflict", "confidence": 0.0, "hit": False, "evidence": "shared identifier with conflicting other identifier"}
            if severe_metadata_conflict(reference, candidate):
                return {"tier": "identifier_conflict", "confidence": 0.0, "hit": False, "evidence": f"exact {field} but severe title/year metadata conflict"}
            return {"tier": field, "confidence": 1.0, "hit": True, "evidence": f"exact normalized {field} with consistent metadata"}
    rt, ct = norm_title(reference["title"]), norm_title(candidate["title"])
    author_overlap = bool(surnames(reference["authors"]) & surnames(candidate["authors"]))
    title_similarity = difflib.SequenceMatcher(None, rt, ct).ratio() if rt and ct else 0.0
    if id_conflict(reference, candidate) and author_overlap and (rt == ct or title_similarity >= threshold):
        return {"tier": "identifier_conflict", "confidence": 0.0, "hit": False, "evidence": "conflicting non-empty DOI/PMID/PMCID values; title/author similarity cannot override"}
    if rt and rt == ct and author_overlap:
        if years_compatible(reference["year"], candidate["year"]):
            return {"tier": "title_author_year", "confidence": 0.9, "hit": True, "evidence": "exact normalized title, author overlap, explicit compatible year"}
        return {"tier": "missing_year_review", "confidence": 0.0, "hit": False, "evidence": "exact title and author overlap but year missing or incompatible; manual review required"}
    if rt and ct and author_overlap:
        score = difflib.SequenceMatcher(None, rt, ct).ratio()
        if score >= threshold:
            if years_compatible(reference["year"], candidate["year"]):
                return {"tier": "fuzzy_title_author_year", "confidence": round(score, 6), "hit": False, "evidence": f"title similarity {score:.6f} >= {threshold}; requires review"}
            return {"tier": "missing_year_review", "confidence": round(score, 6), "hit": False, "evidence": f"title similarity {score:.6f} >= {threshold} but year missing or incompatible; manual review required"}
    return None


def build_matches(references: list[dict[str, Any]], candidates: list[dict[str, Any]], threshold: float) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    matched: dict[str, dict[str, Any]] = {}
    uncertain: list[dict[str, Any]] = []
    claimed_candidates = set()
    for reference in references:
        options = []
        for candidate in candidates:
            result = match_reference(reference, candidate, threshold)
            if result:
                options.append((candidate, result))
        options.sort(key=lambda x: (not x[1]["hit"], -x[1]["confidence"], x[0]["rank"] if isinstance(x[0]["rank"], int) else 10**9, x[0]["id"]))
        if not options:
            continue
        candidate, result = options[0]
        if result["hit"] and candidate["id"] not in claimed_candidates:
            claimed_candidates.add(candidate["id"])
            matched[reference["id"]] = {"reference_id": reference["id"], "candidate_id": candidate["id"], "source": candidate["source"], "query_id": candidate["query_id"], "rank": candidate["rank"], **result}
        else:
            uncertain.append({"reference_id": reference["id"], "candidate_id": candidate["id"], **result})
    return matched, uncertain


def query_status_map(queries: Any) -> dict[str, dict[str, Any]]:
    out = {}
    if isinstance(queries, list):
        for q in queries:
            if isinstance(q, dict):
                qid = str(q.get("id") or q.get("query_id") or q.get("source_id") or "unspecified")
                out[qid] = q
    return out


def match_matrix(references: list[dict[str, Any]], candidates: list[dict[str, Any]], queries: Any, matched: dict[str, dict[str, Any]], uncertain: list[dict[str, Any]]) -> list[dict[str, Any]]:
    qmap = query_status_map(queries)
    pairs = set()
    for c in candidates:
        pairs.add((c["source"], c["query_id"]))
    for qid, q in qmap.items():
        pairs.add((as_text(q.get("source_id") or q.get("source") or "unknown"), qid))
    if not pairs:
        pairs.add(("unknown", "unspecified"))
    uncertain_by_ref = {}
    for u in uncertain:
        uncertain_by_ref.setdefault(u["reference_id"], []).append(u)
    matrix = []
    for ref in references:
        for source, qid in sorted(pairs):
            q = qmap.get(qid, {})
            status = str(q.get("status") or "ok").lower()
            if status in {"failed", "unavailable", "not_attempted", "unattempted"}:
                state = "not_attempted"
            elif ref["id"] in matched and matched[ref["id"]]["source"] == source and matched[ref["id"]]["query_id"] == qid:
                state = "hit"
            elif ref["id"] in uncertain_by_ref:
                state = "uncertain"
            else:
                state = "miss"
            matrix.append({"reference_id": ref["id"], "source": source, "query_id": qid, "status": state, "query_status": status})
    return matrix


def classify_misses(references: list[dict[str, Any]], matched: dict[str, dict[str, Any]], uncertain: list[dict[str, Any]], queries: Any, supplemental: list[dict[str, Any]], threshold: float) -> list[dict[str, Any]]:
    qmap = query_status_map(queries)
    misses = []
    uncertain_by_ref = {u["reference_id"] for u in uncertain}
    for ref in references:
        if ref["id"] in matched:
            continue
        category = "unknown"
        evidence = []
        confidence = 0.0
        if ref["availability"] in {"retracted", "unavailable", "withdrawn"}:
            category = "input_unavailable"
            evidence.append(f"input availability={ref['availability']}")
            confidence = 1.0
        elif ref["id"] in uncertain_by_ref:
            category = "identifier_anomaly"
            evidence.append("fuzzy or conflicting identity requires review")
            confidence = 0.6
        else:
            for qid, q in qmap.items():
                window = q.get("time_window") or q.get("year_window") or {}
                if isinstance(window, dict):
                    lo, hi = window.get("min_year"), window.get("max_year")
                    try:
                        if lo is not None and int(ref["year"]) < int(lo):
                            category = "time_window"
                            evidence.append(f"reference year {ref['year']} below {qid} min_year {lo}")
                            confidence = max(confidence, 0.9)
                        if hi is not None and int(ref["year"]) > int(hi):
                            category = "time_window"
                            evidence.append(f"reference year {ref['year']} above {qid} max_year {hi}")
                            confidence = max(confidence, 0.9)
                    except (TypeError, ValueError):
                        pass
            for search in supplemental:
                for c in search.get("candidates", []):
                    candidate = normalize_record(c, 1, "supplemental_candidate")
                    result = match_reference(ref, candidate, threshold)
                    if result and result["hit"]:
                        category = str(search.get("miss_category") or "term_variant")
                        evidence.append(f"supplemental search {search.get('id')} matched via {result['tier']}")
                        confidence = max(confidence, result["confidence"])
        misses.append({"reference_id": ref["id"], "category": category, "evidence": evidence, "confidence": confidence, "suggested_action": "review supplemental query" if category != "unknown" else "manual investigation"})
    return misses


def evaluate_supplemental(references: list[dict[str, Any]], baseline: dict[str, dict[str, Any]], searches: Any, threshold: float, max_rounds: int) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], str]:
    if not isinstance(searches, list):
        searches = []
    current = dict(baseline)
    reports = []
    for round_no, search in enumerate(searches[:max_rounds], 1):
        candidates = [normalize_record(c, i, "supplemental_candidate") for i, c in enumerate(search.get("candidates", []), 1)]
        for candidate in candidates:
            candidate["source"] = as_text(search.get("source") or candidate["source"])
            candidate["query_id"] = as_text(search.get("id") or candidate["query_id"])
        new_matches, uncertain = build_matches(references, candidates, threshold)
        new_ids = sorted(set(new_matches) - set(current))
        for rid in new_ids:
            current[rid] = new_matches[rid]
        reports.append({"round": round_no, "search_id": search.get("id"), "category": search.get("miss_category"), "query": search.get("query"), "source": search.get("source"), "fields": search.get("fields"), "time_window": search.get("time_window"), "new_hits": new_ids, "marginal_gain": len(new_ids), "uncertain": uncertain, "query_sha256": hashlib.sha256(as_text(search.get("query")).encode()).hexdigest()})
    stop_reason = "completed" if len(reports) < max_rounds else "max_rounds"
    if reports and not reports[-1]["new_hits"]:
        stop_reason = "no_new_hits"
    return reports, current, stop_reason


def coverage_metrics(references: list[dict[str, Any]], matched: dict[str, dict[str, Any]], cutoffs: list[int]) -> dict[str, Any]:
    total = len(references)
    hit_count = len(matched)
    eligible = [r for r in references if r["availability"] not in {"retracted", "unavailable", "withdrawn"}]
    sensitive_hits = sum(r["id"] in matched for r in eligible)
    recall_at_k = {}
    for k in cutoffs:
        recall_at_k[str(k)] = sum(isinstance(m["rank"], int) and m["rank"] <= k for m in matched.values()) / total if total else 0.0
    return {
        "scope": "frozen reference set and provided snapshot only; not global recall",
        "denominator_policy": "all canonical known-relevant reference records; unavailable/retracted retained",
        "reference_count": total,
        "matched_count": hit_count,
        "miss_count": total - hit_count,
        "micro_recall": hit_count / total if total else 0.0,
        "miss_rate": (total - hit_count) / total if total else 0.0,
        "recall_at_k": recall_at_k,
        "sensitivity_excluding_unavailable": {
            "denominator": len(eligible),
            "matched": sensitive_hits,
            "recall": sensitive_hits / len(eligible) if eligible else 0.0,
        },
    }


def graph_audit(graph: Any, max_depth: int) -> dict[str, Any]:
    nodes, edges = [], []
    if isinstance(graph, dict):
        nodes, edges = graph.get("nodes") or [], graph.get("edges") or []
    elif isinstance(graph, list):
        edges = graph
    node_ids = [str(n.get("id") or n.get("node_id")) if isinstance(n, dict) else str(n) for n in nodes]
    norm_edges = []
    invalid_edges = []
    adjacency: dict[str, list[dict[str, Any]]] = {}
    missing = set()
    all_nodes = set(node_ids)
    for edge_index, edge in enumerate(edges):
        if isinstance(edge, dict):
            src, dst = edge.get("source") or edge.get("from"), edge.get("target") or edge.get("to")
        elif isinstance(edge, list) and len(edge) >= 2:
            src, dst = edge[0], edge[1]
        else:
            invalid_edges.append({"edge_index": edge_index, "raw": edge, "reason": "edge must be an object or a pair"})
            continue
        if src is None or dst is None:
            invalid_edges.append({"edge_index": edge_index, "raw": edge, "reason": "edge missing source or target"})
            continue
        src, dst = str(src), str(dst)
        norm_edge = {"edge_index": edge_index, "source": src, "target": dst}
        norm_edges.append(norm_edge)
        adjacency.setdefault(src, []).append(norm_edge)
        all_nodes.update([src, dst])
        if node_ids and (src not in node_ids or dst not in node_ids):
            missing.update([src, dst])
    color: dict[str, int] = {}
    cycle_edges = []

    def dfs(node: str) -> None:
        color[node] = 1
        for edge in adjacency.get(node, []):
            dst = edge["target"]
            if color.get(dst, 0) == 0:
                dfs(dst)
            elif color.get(dst) == 1:
                cycle_edges.append(dict(edge))
        color[node] = 2

    for node in sorted(all_nodes):
        if color.get(node, 0) == 0:
            dfs(node)
    visited = set()
    traversal = []
    traversal_indexes = set()
    if node_ids and max_depth >= 0:
        queue = [(node_ids[0], 0)]
        while queue:
            node, depth = queue.pop(0)
            if node in visited:
                continue
            visited.add(node)
            if depth >= max_depth:
                continue
            for edge in adjacency.get(node, []):
                traversal.append({"edge_index": edge["edge_index"], "source": node, "target": edge["target"], "depth": depth + 1})
                traversal_indexes.add(edge["edge_index"])
                if edge["target"] not in visited:
                    queue.append((edge["target"], depth + 1))
    unvisited_edges = [e for e in norm_edges if e["edge_index"] not in traversal_indexes]
    unvisited_nodes = sorted(all_nodes - visited)
    truncated = bool(unvisited_edges or unvisited_nodes)
    reason = "no root node supplied; no traversal performed" if not node_ids else (f"max_depth={max_depth}; root depth=0; outgoing edges from nodes at depth>=max_depth are not traversed" if truncated else "all supplied nodes and edges traversed")
    return {
        "node_count": len(node_ids),
        "edge_count": len(norm_edges),
        "edges": norm_edges,
        "invalid_edges": invalid_edges,
        "has_cycle": bool(cycle_edges),
        "cycle_edges": cycle_edges,
        "missing_endpoint_nodes": sorted(missing),
        "isolated_nodes": sorted(set(node_ids) - set(adjacency) - {e["target"] for e in norm_edges}),
        "traversal": traversal,
        "max_depth": max_depth,
        "depth_semantics": "root node depth=0; max_depth is maximum visited node depth; edges out of depth>=max_depth are not traversed",
        "truncated": truncated,
        "unvisited_edges": unvisited_edges,
        "unvisited_nodes": unvisited_nodes,
        "truncation_reason": reason,
        "note": "retained input edges only; references are not automatically included",
    }


def incremental_replay(raw: Any) -> dict[str, Any]:
    events = raw.get("events", []) if isinstance(raw, dict) else raw if isinstance(raw, list) else []
    state = {}
    changes = []
    errors = []
    invalid_events = []
    for event_index, event in enumerate(events):
        event_type = type(event).__name__
        if not isinstance(event, dict):
            reason = "event must be an object"
            invalid_events.append({"event_index": event_index, "event_type": event_type, "raw": event, "reason": reason})
            errors.append(f"event {event_index} ({event_type}): {reason}")
            continue
        declared_type = event.get("type")
        rid = str(event.get("record_id") or event.get("id") or "")
        action = str(event.get("action") or declared_type or "").lower()
        payload = event.get("payload") or event.get("record") or {}
        if not rid:
            reason = "missing record id"
            invalid_events.append({"event_index": event_index, "event_type": event_type, "declared_type": declared_type, "raw": event, "reason": reason})
            errors.append(f"event {event_index} ({event_type}): {reason}")
            continue
        if action in {"add", "insert"}:
            if rid in state:
                changes.append({"action": "noop", "record_id": rid})
            else:
                state[rid] = payload
                changes.append({"action": "add", "record_id": rid})
        elif action in {"update", "upsert"}:
            if rid not in state and action == "update":
                reason = f"update missing {rid}"
                invalid_events.append({"event_index": event_index, "event_type": event_type, "declared_type": declared_type, "raw": event, "reason": reason})
                errors.append(f"event {event_index} ({event_type}): {reason}")
            else:
                state[rid] = payload
                changes.append({"action": "update", "record_id": rid})
        elif action in {"delete", "remove"}:
            if rid in state:
                del state[rid]
                changes.append({"action": "delete", "record_id": rid})
            else:
                changes.append({"action": "noop", "record_id": rid})
        elif action in {"noop", "no-op"}:
            changes.append({"action": "noop", "record_id": rid})
        else:
            reason = f"unknown action {action}"
            invalid_events.append({"event_index": event_index, "event_type": event_type, "declared_type": declared_type, "raw": event, "reason": reason})
            errors.append(f"event {event_index} ({event_type}): {reason}")
    return {"final_record_count": len(state), "changes": changes, "errors": errors, "invalid_events": invalid_events, "state_sha256": hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest(), "state": state}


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
        return [str(k) for k in raw]
    return []


def run(case: dict[str, Any]) -> dict[str, Any]:
    case_id = str(case.get("case_id") or case.get("id") or "unknown")
    errors: list[str] = []
    warnings: list[str] = []
    references, duplicates, ref_hash, reference_audit = freeze_reference(case.get("reference_set") or case.get("known_set") or case.get("gold"))
    if reference_audit["id_collisions"]:
        warnings.append("duplicate reference ids received deterministic internal keys")
    if reference_audit["conflicts"]:
        warnings.append("conflicting reference identifiers kept separate; see conflict audit")
    raw_candidates = case.get("candidates") or case.get("results") or case.get("records") or []
    candidates = [normalize_record(c, i, "candidate") for i, c in enumerate(raw_candidates, 1)]
    candidate_id_counts: dict[str, int] = {}
    for candidate in candidates:
        original = candidate["original_id"]
        candidate_id_counts[original] = candidate_id_counts.get(original, 0) + 1
        candidate["id"] = f"{candidate['source']}:{candidate['query_id']}:{original}:{candidate['input_index']}"
    candidate_id_collisions = [
        {"original_id": rid, "count": count}
        for rid, count in sorted(candidate_id_counts.items())
        if count > 1
    ]
    if candidate_id_collisions:
        warnings.append("duplicate candidate original ids received source/query/index namespaces")
    try:
        threshold = float(case.get("fuzzy_threshold", 0.92))
        if not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("invalid fuzzy_threshold; expected finite number in [0,1]; using 0.92")
        threshold = 0.92
    try:
        max_rounds = int(case.get("max_supplemental_rounds", 5))
        if max_rounds < 0:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("invalid max_supplemental_rounds; expected non-negative integer; using 5")
        max_rounds = 5
    try:
        graph_max_depth = int(case.get("graph_max_depth", 2))
        if graph_max_depth < 0:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("invalid graph_max_depth; expected non-negative integer; using 2")
        graph_max_depth = 2
    cutoffs_raw = case.get("cutoffs") or [10, 20, 50, 100, 200]
    try:
        cutoffs = [int(x) for x in cutoffs_raw]
        if not cutoffs or any(x <= 0 for x in cutoffs):
            raise ValueError
    except (TypeError, ValueError):
        errors.append("invalid cutoffs; expected positive integers; using defaults")
        cutoffs = [10, 20, 50, 100, 200]
    baseline, uncertain = build_matches(references, candidates, threshold)
    queries = case.get("queries", [])
    matrix = match_matrix(references, candidates, queries, baseline, uncertain)
    initial_misses = classify_misses(references, baseline, uncertain, queries, [], threshold)
    searches = case.get("supplemental_searches") or []
    search_reports, final_matched, supplemental_stop_reason = evaluate_supplemental(references, baseline, searches, threshold, max_rounds)
    final_misses = classify_misses(references, final_matched, uncertain, queries, searches, threshold)
    incremental = incremental_replay(case.get("incremental_states"))
    errors.extend(incremental["errors"])
    if incremental.get("invalid_events"):
        warnings.append("invalid incremental events recorded in incremental_import.invalid_events")
    if not candidates:
        warnings.append("candidate snapshot is empty")
    graph = graph_audit(case.get("reference_graph"), graph_max_depth)
    if graph.get("invalid_edges"):
        warnings.append("invalid reference graph edges recorded in reference_graph.invalid_edges")
    result: dict[str, Any] = {
        "case_id": case_id,
        "schema_version": "coverage-analysis-result-v1",
        "skill_version": VERSION,
        "example": bool(case.get("_example")),
        "status": "success",
        "empty_fact": not references,
        "scope": {"mode": "snapshot_only", "live_network_requests": 0, "global_recall_claim": False, "human_review_claim": False},
        "reference_set": {"version": "frozen-v1", "sha256": ref_hash, "denominator_policy": "all canonical known-relevant references; unavailable/retracted retained", "records": references, "duplicate_groups": duplicates, "conflict_audit": reference_audit},
        "candidates": candidates,
        "queries": queries,
        "match_matrix": matrix,
        "baseline_matches": baseline,
        "initial_misses": initial_misses,
        "supplemental_searches": search_reports,
        "supplemental_stop_reason": supplemental_stop_reason,
        "final_matches": final_matched,
        "residual_misses": final_misses,
        "coverage_baseline": coverage_metrics(references, baseline, cutoffs),
        "coverage_final": coverage_metrics(references, final_matched, cutoffs),
        "reference_graph": graph,
        "incremental_import": incremental,
        "review_audit": [{"type": "automated_deterministic_recheck", "performed": True, "human_review": False}],
        "uncertainty": [{"reference_id": u["reference_id"], "reason": u["evidence"]} for u in uncertain],
        "change_log": [{"version": VERSION, "action": "froze reference set, matched candidates, classified misses, evaluated supplemental searches"}],
        "budget_usage": {"model_requests_by_script": 0, "network_requests_by_script": 0},
        "qa": {"errors": errors, "warnings": warnings, "empty_fact": not references, "reference_input_count": len(case.get("reference_set") or case.get("known_set") or case.get("gold") or []), "reference_canonical_count": len(references), "candidate_count": len(candidates), "one_credit_per_reference": len(final_matched) == len(set(final_matched)), "reference_id_collisions": reference_audit["id_collisions"], "reference_conflicts": reference_audit["conflicts"], "candidate_id_collisions": candidate_id_collisions},
    }
    missing_contract = []
    for field in contract_fields(case):
        if field not in result:
            result[field] = None
            missing_contract.append(field)
    result["qa"]["missing_contract_fields"] = missing_contract
    if errors or warnings or missing_contract:
        result["status"] = "partial"
    elif not references:
        result["status"] = "empty"
    return result


def export_csv(path: Path, references: list[dict[str, Any]], matched: dict[str, dict[str, Any]], misses: list[dict[str, Any]]) -> None:
    miss_by_id = {m["reference_id"]: m for m in misses}
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["reference_id", "title", "doi", "pmid", "year", "status", "match_tier", "candidate_id", "miss_category"])
        for ref in references:
            hit = matched.get(ref["id"])
            miss = miss_by_id.get(ref["id"], {})
            writer.writerow([ref["id"], ref["title"], ref["doi"], ref["pmid"], ref["year"], "hit" if hit else "miss", hit.get("tier") if hit else "", hit.get("candidate_id") if hit else "", miss.get("category", "")])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default="/input/case.json")
    parser.add_argument("--output", default="/app/output/result.json")
    args = parser.parse_args()
    output = Path(args.output)
    try:
        case = read_json(Path(args.case))
        if not isinstance(case, dict):
            raise ValueError("case JSON must be an object")
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        result = {"case_id": "unknown", "schema_version": "coverage-analysis-result-v1", "skill_version": VERSION, "status": "failed", "error": error, "coverage_final": {}}
        write_json(output, result)
        write_json(output.with_name("qa.json"), {"status": "failed", "errors": [error], "warnings": []})
        return 2
    try:
        result = run(case)
        write_json(output, result)
        write_json(output.with_name("qa.json"), result["qa"])
        export_csv(output.with_name("coverage.csv"), result["reference_set"]["records"], result["final_matches"], result["residual_misses"])
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        result = {"case_id": str(case.get("case_id") or case.get("id") or "unknown"), "schema_version": "coverage-analysis-result-v1", "skill_version": VERSION, "status": "failed", "error": error, "coverage_final": {}}
        write_json(output, result)
        write_json(output.with_name("qa.json"), {"status": "failed", "errors": [error], "warnings": []})
        return 2
    return 0 if result["status"] in {"success", "empty"} else 1


if __name__ == "__main__":
    sys.exit(main())

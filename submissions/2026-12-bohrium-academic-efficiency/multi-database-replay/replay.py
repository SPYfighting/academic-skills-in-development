#!/usr/bin/env python3
"""Replay finite Crossref/Europe PMC/publisher snapshots into an auditable merged set.

No network requests are made. The script adapts source responses, normalizes
fields with provenance, groups duplicate identities, preserves conflicts,
summarizes snapshot coverage, traverses only supplied reference edges, and
replays organizer-local incremental states deterministically.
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
CANONICAL_FIELDS = (
    "title",
    "authors",
    "journal",
    "year",
    "doi",
    "pmid",
    "pmcid",
    "type",
    "abstract",
    "url",
    "references",
)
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


def stable_digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def normalize_doi(value: Any) -> str:
    text = as_text(value).strip().lower()
    for prefix in DOI_PREFIXES:
        if text.startswith(prefix):
            text = text[len(prefix) :]
            break
    return text.strip()


def normalize_title(value: Any) -> str:
    if isinstance(value, list):
        value = value[0] if value else ""
    text = unicodedata.normalize("NFKC", as_text(value)).lower()
    text = "".join("" if unicodedata.category(ch).startswith("P") else ch for ch in text)
    return " ".join(text.split())


def author_surnames(value: Any) -> set[str]:
    if isinstance(value, str):
        if "," in value and ";" not in value:
            value = [x.strip() for x in value.split(",") if x.strip()]
        else:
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
        name = normalize_title(name)
        if name:
            out.add(name.split()[0])
    return out


def get_path(obj: Any, path: str) -> Any:
    if not path:
        return None
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
    return cur


def source_records(response: Any, source_type: str) -> tuple[list[Any], list[str]]:
    warnings: list[str] = []
    if source_type == "crossref":
        if isinstance(response, dict) and isinstance(response.get("message"), dict):
            items = response["message"].get("items")
            if isinstance(items, list):
                return items, warnings
        if isinstance(response, dict) and isinstance(response.get("items"), list):
            return response["items"], warnings
    if source_type in {"europepmc", "europe_pmc"}:
        if isinstance(response, dict) and isinstance(response.get("resultList"), dict):
            items = response["resultList"].get("result")
            if isinstance(items, list):
                return items, warnings
        if isinstance(response, dict) and isinstance(response.get("result"), list):
            return response["result"], warnings
    if isinstance(response, list):
        return response, warnings
    if isinstance(response, dict):
        for key in ("records", "items", "results", "data", "candidates"):
            if isinstance(response.get(key), list):
                return response[key], warnings
        if any(k in response for k in ("title", "DOI", "doi", "pmid", "id")):
            return [response], warnings
    warnings.append("response shape not recognized")
    return [], warnings


def normalize_year(value: Any) -> int | str:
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


def normalize_authors(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, dict):
        if isinstance(value.get("author"), list):
            return normalize_authors(value["author"])
        value = [value]
    if not isinstance(value, list):
        return []
    out = []
    for author in value:
        if isinstance(author, dict):
            full = author.get("fullName") or author.get("name")
            if not full:
                full = " ".join(x for x in [as_text(author.get("given")), as_text(author.get("family"))] if x)
            text = full.strip()
        else:
            text = as_text(author).strip()
        if text:
            out.append(text)
    return out


def default_source_field(source_type: str, field: str) -> str:
    if source_type == "crossref":
        return {"title": "title", "authors": "author", "journal": "container-title", "year": "published", "doi": "DOI", "type": "type", "url": "URL", "references": "reference"}.get(field, field)
    if source_type in {"europepmc", "europe_pmc"}:
        return {"title": "title", "authors": "authorString", "journal": "journalInfo.journal.title", "year": "pubYear", "doi": "doi", "pmid": "pmid", "pmcid": "pmcid", "type": "pubTypeList.pubType", "abstract": "abstractText"}.get(field, field)
    return field


def default_field_mapping(source_type: str, raw: dict[str, Any], field: str) -> tuple[str, Any, str]:
    common = {
        "title": ["title", "name"],
        "authors": ["authors", "author", "authorString", "authorList"],
        "journal": ["journal", "journalTitle", "container-title", "container_title", "journalInfo.journal.title"],
        "year": ["year", "pubYear", "publication_year", "published", "issued", "journalInfo.yearOfPublication"],
        "doi": ["doi", "DOI"],
        "pmid": ["pmid", "PMID"],
        "pmcid": ["pmcid", "PMCID"],
        "type": ["type", "pubType", "pubTypeList.pubType"],
        "abstract": ["abstract", "abstractText", "summary"],
        "url": ["url", "URL", "link"],
        "references": ["references", "reference"],
    }
    preferred = default_source_field(source_type, field)
    paths = [preferred] + [p for p in common.get(field, [field]) if p != preferred]
    for path in paths:
        value = get_path(raw, path)
        if value not in (None, "", []):
            return path, value, f"default:{path}"
    return paths[0], None, "missing"


def normalize_field(field: str, value: Any) -> Any:
    if field == "doi":
        return normalize_doi(value)
    if field in {"pmid", "pmcid"}:
        return as_text(value).strip()
    if field == "year":
        return normalize_year(value)
    if field == "authors":
        return normalize_authors(value)
    if field == "title":
        if isinstance(value, list):
            value = value[0] if value else ""
        return as_text(value).strip()
    if field == "journal":
        if isinstance(value, list):
            value = value[0] if value else ""
        return as_text(value).strip()
    if field == "references":
        if value is None:
            return []
        return value if isinstance(value, list) else [value]
    return as_text(value).strip()


def adapt_source(source: dict[str, Any], response: Any, resource_meta: dict[str, Any] | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    source_id = str(source.get("id") or source.get("name") or "unknown")
    source_type = str(source.get("type") or source.get("kind") or "generic").lower()
    query_id = str(source.get("query_id") or source.get("query") or "unspecified")
    resource_meta = resource_meta or {}
    resource_id = str(resource_meta.get("resource_id") or source.get("resource_id") or f"inline:{source_id}")
    response_path = resource_meta.get("response_path") or source.get("path")
    response_sha256 = resource_meta.get("response_sha256") or source.get("sha256") or stable_digest(response)
    items, warnings = source_records(response, source_type)
    field_map = source.get("field_map") if isinstance(source.get("field_map"), dict) else {}
    records = []
    raw_id_counts: dict[str, int] = {}
    for item in items:
        if isinstance(item, dict):
            raw_id = item.get("id") or item.get("record_id") or item.get("DOI") or item.get("doi") or item.get("pmid") or item.get("pmcid")
            if raw_id is not None:
                raw_id_counts[str(raw_id)] = raw_id_counts.get(str(raw_id), 0) + 1
    id_collisions = sorted(rid for rid, count in raw_id_counts.items() if count > 1)
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            item = {"title": as_text(item)}
        raw_id = item.get("id") or item.get("record_id") or item.get("DOI") or item.get("doi") or item.get("pmid") or item.get("pmcid")
        source_record_id = str(raw_id) if raw_id is not None else None
        record_id = f"{source_id}:{query_id}:{source_record_id or 'record'}:{index}"
        raw_pointer = f"{resource_id}#records[{index}]"
        fields: dict[str, Any] = {}
        provenance: dict[str, Any] = {}
        for field in CANONICAL_FIELDS:
            if field in field_map:
                source_field = str(field_map[field])
                raw_value = get_path(item, source_field)
                mapping_rule = "explicit_field_map"
            else:
                source_field, raw_value, mapping_rule = default_field_mapping(source_type, item, field)
            normalized = normalize_field(field, raw_value)
            fields[field] = normalized
            provenance[field] = {
                "source_id": source_id,
                "query_id": query_id,
                "source_field": source_field,
                "mapping_rule": mapping_rule,
                "raw_value": raw_value,
                "normalized_value": normalized,
                "resource_id": resource_id,
                "response_path": response_path,
                "response_sha256": response_sha256,
                "record_index": index,
                "raw_pointer": raw_pointer,
                "present": raw_value is not None and raw_value != "" and raw_value != [],
            }
        records.append(
            {
                "record_id": record_id,
                "source_record_id": source_record_id,
                "source_id": source_id,
                "query_id": query_id,
                "source_type": source_type,
                "resource_id": resource_id,
                "response_path": response_path,
                "response_sha256": response_sha256,
                "record_index": index,
                "raw_pointer": raw_pointer,
                "fields": fields,
                "provenance": provenance,
                "raw": item,
            }
        )
    status = {
        "source_id": source_id,
        "source_index": source.get("source_index"),
        "type": source_type,
        "query_id": query_id,
        "status": "ok" if items else "empty",
        "raw_count": len(items),
        "parsed_count": len(records),
        "resource_id": resource_id,
        "response_path": response_path,
        "response_sha256": response_sha256,
        "record_index_base": 0,
        "id_collisions": id_collisions,
        "warnings": warnings,
    }
    return records, status


def identifiers_conflict(a: dict[str, Any], b: dict[str, Any]) -> bool:
    for key in ("doi", "pmid", "pmcid"):
        av, bv = a["fields"].get(key), b["fields"].get(key)
        if not av or not bv or av == bv:
            continue
        shared_other = any(a["fields"].get(k) and a["fields"].get(k) == b["fields"].get(k) for k in ("doi", "pmid", "pmcid") if k != key)
        if shared_other:
            return True
    return False


def deduplicate(records: list[dict[str, Any]], threshold: float = 0.92) -> tuple[list[dict[str, Any]], set[int], list[dict[str, Any]]]:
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

    conflicts = []
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            shared = [k for k in ("doi", "pmid", "pmcid") if records[i]["fields"].get(k) and records[i]["fields"].get(k) == records[j]["fields"].get(k)]
            if shared and identifiers_conflict(records[i], records[j]):
                conflicts.append({"a": records[i]["record_id"], "b": records[j]["record_id"], "shared": shared, "reason": "conflicting other identifier"})
                continue
            if shared:
                union(i, j)
    groups: dict[int, list[int]] = {}
    for i in range(len(records)):
        groups.setdefault(find(i), []).append(i)

    source_priority = {}
    canonical_indices: set[int] = set()
    duplicate_groups = []
    for members in groups.values():
        if len(members) == 1:
            canonical_indices.add(members[0])
            continue
        ranked = sorted(members, key=lambda i: (-sum(bool(records[i]["fields"].get(f)) for f in CANONICAL_FIELDS), records[i]["source_id"], records[i]["record_id"]))
        canonical = ranked[0]
        canonical_indices.add(canonical)
        duplicate_groups.append(
            {
                "group_id": "id-" + hashlib.sha256("|".join(sorted(records[i]["record_id"] for i in members)).encode()).hexdigest()[:12],
                "relation": "exact_identifier",
                "auto_merged": True,
                "needs_review": False,
                "canonical_record_id": records[canonical]["record_id"],
                "members": [records[i]["record_id"] for i in sorted(members, key=lambda x: records[x]["record_id"])],
                "evidence": "shared normalized DOI/PMID/PMCID",
            }
        )

    fuzzy_groups = []
    for i in range(len(records)):
        if i in canonical_indices and len(groups[find(i)]) > 1:
            continue
        for j in range(i + 1, len(records)):
            if j in canonical_indices and len(groups[find(j)]) > 1:
                continue
            if find(i) == find(j):
                continue
            ti, tj = normalize_title(records[i]["fields"].get("title")), normalize_title(records[j]["fields"].get("title"))
            if not ti or not tj:
                continue
            yi, yj = records[i]["fields"].get("year"), records[j]["fields"].get("year")
            try:
                yi_int, yj_int = int(yi), int(yj)
            except (TypeError, ValueError):
                yi_int = yj_int = None
            if yi_int is not None and yj_int is not None and abs(yi_int - yj_int) > 1:
                continue
            if not (author_surnames(records[i]["fields"].get("authors")) & author_surnames(records[j]["fields"].get("authors"))):
                continue
            score = difflib.SequenceMatcher(None, ti, tj).ratio()
            if score >= threshold:
                fuzzy_groups.append(
                    {
                        "group_id": "fuzzy-" + hashlib.sha256(f"{records[i]['record_id']}|{records[j]['record_id']}".encode()).hexdigest()[:12],
                        "relation": "fuzzy_title_author_year",
                        "auto_merged": False,
                        "needs_review": True,
                        "canonical_record_id": None,
                        "members": [records[i]["record_id"], records[j]["record_id"]],
                        "similarity": round(score, 6),
                        "threshold": threshold,
                        "evidence": "normalized title similarity plus author overlap and compatible year",
                    }
                )
    return duplicate_groups + fuzzy_groups, canonical_indices, conflicts


def merge_groups(records: list[dict[str, Any]], canonical_indices: set[int], source_priority: dict[str, int]) -> list[dict[str, Any]]:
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

    id_index: dict[tuple[str, str], int] = {}
    for i, rec in enumerate(records):
        for key in ("doi", "pmid", "pmcid"):
            value = rec["fields"].get(key)
            if not value:
                continue
            if (key, value) in id_index:
                if not identifiers_conflict(records[i], records[id_index[(key, value)]]):
                    union(i, id_index[(key, value)])
            else:
                id_index[(key, value)] = i
    groups: dict[int, list[int]] = {}
    for i in range(len(records)):
        groups.setdefault(find(i), []).append(i)
    merged = []
    for members in groups.values():
        ordered = sorted(members, key=lambda i: (-source_priority.get(records[i]["source_id"], 0), -sum(bool(records[i]["fields"].get(f)) for f in CANONICAL_FIELDS), records[i]["record_id"]))
        canonical = ordered[0]
        fields = {}
        field_provenance = {}
        conflicts = {}
        for field in CANONICAL_FIELDS:
            values = []
            for i in ordered:
                value = records[i]["fields"].get(field)
                if value not in (None, "", []):
                    values.append((i, value))
            if not values:
                fields[field] = None if field != "references" else []
                field_provenance[field] = None
                conflicts[field] = []
                continue
            chosen_i, chosen_value = values[0]
            fields[field] = chosen_value
            field_provenance[field] = records[chosen_i]["provenance"][field]
            distinct = []
            for _, value in values[1:]:
                if value != chosen_value and value not in distinct:
                    distinct.append(value)
            conflicts[field] = distinct
        merged.append(
            {
                "merged_id": "merged-" + hashlib.sha256("|".join(sorted(records[i]["record_id"] for i in members)).encode()).hexdigest()[:12],
                "canonical_record_id": records[canonical]["record_id"],
                "member_record_ids": [records[i]["record_id"] for i in sorted(members, key=lambda x: records[x]["record_id"])],
                "source_ids": sorted({records[i]["source_id"] for i in members}),
                "query_ids": sorted({records[i]["query_id"] for i in members}),
                "fields": fields,
                "field_provenance": field_provenance,
                "field_conflicts": conflicts,
            }
        )
    return merged


def coverage_report(records: list[dict[str, Any]], merged: list[dict[str, Any]], statuses: list[dict[str, Any]]) -> dict[str, Any]:
    by_source: dict[str, dict[str, Any]] = {}
    for rec in records:
        entry = by_source.setdefault(rec["source_id"], {"raw_records": 0, "fields_present": {f: 0 for f in CANONICAL_FIELDS}, "queries": {}})
        entry["raw_records"] += 1
        entry["queries"][rec["query_id"]] = entry["queries"].get(rec["query_id"], 0) + 1
        for field in CANONICAL_FIELDS:
            if rec["fields"].get(field) not in (None, "", []):
                entry["fields_present"][field] += 1
    for status in statuses:
        entry = by_source.setdefault(status["source_id"], {"raw_records": 0, "fields_present": {f: 0 for f in CANONICAL_FIELDS}, "queries": {}})
        entry["status"] = status["status"]
        entry["warnings"] = status["warnings"]
    return {
        "scope": "provided snapshot only; not global recall",
        "sources": by_source,
        "merged_records": len(merged),
        "single_source_records": sum(len(m["source_ids"]) == 1 for m in merged),
        "multi_source_records": sum(len(m["source_ids"]) > 1 for m in merged),
        "field_conflict_records": sum(any(m["field_conflicts"].values()) for m in merged),
    }


def graph_report(graph: Any, max_depth: int) -> dict[str, Any]:
    nodes = []
    edges = []
    if isinstance(graph, dict):
        nodes = graph.get("nodes") or []
        edges = graph.get("edges") or []
    elif isinstance(graph, list):
        edges = graph
    node_ids = []
    for node in nodes:
        if isinstance(node, dict):
            node_ids.append(str(node.get("id") or node.get("node_id")))
        else:
            node_ids.append(str(node))
    norm_edges = []
    missing = set()
    adjacency: dict[str, list[dict[str, Any]]] = {}
    all_nodes = set(node_ids)
    for edge_index, edge in enumerate(edges):
        if isinstance(edge, dict):
            src = edge.get("source") or edge.get("from") or edge.get("src")
            dst = edge.get("target") or edge.get("to") or edge.get("dst")
        elif isinstance(edge, list) and len(edge) >= 2:
            src, dst = edge[0], edge[1]
        else:
            continue
        if src is None or dst is None:
            continue
        src, dst = str(src), str(dst)
        norm_edge = {"edge_index": edge_index, "source": src, "target": dst}
        norm_edges.append(norm_edge)
        adjacency.setdefault(src, []).append(norm_edge)
        all_nodes.update([src, dst])
        if node_ids and (src not in node_ids or dst not in node_ids):
            missing.update([src, dst])

    color: dict[str, int] = {}
    cycle_edges: list[dict[str, Any]] = []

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
    traversal_edge_indexes = set()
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
                traversal_edge_indexes.add(edge["edge_index"])
                if edge["target"] not in visited:
                    queue.append((edge["target"], depth + 1))
    unvisited_edges = [e for e in norm_edges if e["edge_index"] not in traversal_edge_indexes]
    unvisited_nodes = sorted(all_nodes - visited)
    truncated = bool(unvisited_edges or unvisited_nodes)
    if not node_ids:
        reason = "no root node supplied; no traversal performed"
    elif truncated:
        reason = f"max_depth={max_depth}; root depth=0; outgoing edges from nodes at depth>=max_depth are not traversed"
    else:
        reason = "all supplied nodes and edges traversed"
    return {
        "node_count": len(node_ids),
        "edge_count": len(norm_edges),
        "edges": norm_edges,
        "has_cycle": bool(cycle_edges),
        "cycle_edges": cycle_edges,
        "isolated_nodes": sorted(set(node_ids) - set(adjacency) - {e["target"] for e in norm_edges}),
        "missing_endpoint_nodes": sorted(missing),
        "max_depth": max_depth,
        "depth_semantics": "root node depth=0; max_depth is maximum visited node depth; edges out of depth>=max_depth are not traversed",
        "traversal": traversal,
        "truncated": truncated,
        "unvisited_edges": unvisited_edges,
        "unvisited_nodes": unvisited_nodes,
        "truncation_reason": reason,
        "note": "only supplied retained edges; no live citation claim",
    }


def replay_incremental(raw: Any) -> dict[str, Any]:
    events = []
    snapshots = []
    if isinstance(raw, dict):
        events = raw.get("events") or []
        snapshots = raw.get("snapshots") or []
    elif isinstance(raw, list):
        if raw and all(isinstance(x, dict) and isinstance(x.get("records"), list) for x in raw):
            snapshots = raw
        else:
            events = raw
    state: dict[str, Any] = {}
    changes = []
    errors = []
    if snapshots:
        previous = {}
        for snapshot in snapshots:
            current = {}
            for rec in snapshot.get("records", []):
                if isinstance(rec, dict):
                    rid = str(rec.get("id") or rec.get("record_id") or rec.get("doi") or rec.get("title"))
                    current[rid] = rec
            for rid in sorted(set(current) - set(previous)):
                changes.append({"action": "add", "record_id": rid})
            for rid in sorted(set(previous) - set(current)):
                changes.append({"action": "delete", "record_id": rid})
            for rid in sorted(set(previous) & set(current)):
                if previous[rid] != current[rid]:
                    changes.append({"action": "update", "record_id": rid})
            state = current
            previous = current
    else:
        for event in events:
            if not isinstance(event, dict):
                continue
            rid = str(event.get("record_id") or event.get("id") or "")
            action = str(event.get("action") or event.get("type") or "").lower()
            payload = event.get("payload") or event.get("record") or {}
            if not rid:
                errors.append("event missing record id")
                continue
            if action in {"add", "insert"}:
                if rid in state:
                    changes.append({"action": "noop", "record_id": rid, "reason": "already present"})
                else:
                    state[rid] = payload
                    changes.append({"action": "add", "record_id": rid})
            elif action in {"update", "upsert"}:
                if rid not in state and action == "update":
                    errors.append(f"update for missing record {rid}")
                else:
                    state[rid] = payload
                    changes.append({"action": "update", "record_id": rid})
            elif action in {"delete", "remove"}:
                if rid in state:
                    del state[rid]
                    changes.append({"action": "delete", "record_id": rid})
                else:
                    changes.append({"action": "noop", "record_id": rid, "reason": "already absent"})
            elif action in {"noop", "no-op"}:
                changes.append({"action": "noop", "record_id": rid})
            else:
                errors.append(f"unknown action {action} for {rid}")
    encoded = json.dumps(state, ensure_ascii=False, sort_keys=True)
    return {"final_record_count": len(state), "changes": changes, "errors": errors, "state_sha256": hashlib.sha256(encoded.encode()).hexdigest(), "state": state}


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


def run(case: dict[str, Any], external_sources: dict[str, Any]) -> dict[str, Any]:
    case_id = str(case.get("case_id") or case.get("id") or "unknown")
    records = []
    statuses = []
    errors = []
    warnings = []
    sources = case.get("sources") or []
    if not isinstance(sources, list):
        errors.append("sources must be a list")
        warnings.append("invalid sources container; no sources replayed")
        sources = []
    seen_source_ids: set[str] = set()
    for source_index, source in enumerate(sources):
        if not isinstance(source, dict):
            message = f"source at index {source_index} has type {type(source).__name__}; expected object"
            statuses.append({"source_id": f"invalid-source-{source_index}", "source_index": source_index, "source_type": type(source).__name__, "status": "error", "raw_count": 0, "parsed_count": 0, "warnings": [message]})
            errors.append(message)
            warnings.append(message)
            continue
        raw_sid = source.get("id") or source.get("name")
        if raw_sid is None:
            sid = f"source-{source_index:04d}"
            warnings.append(f"source at index {source_index} missing id; using {sid}")
        else:
            sid = str(raw_sid)
        if sid in seen_source_ids:
            message = f"duplicate source id {sid} at index {source_index}; definition rejected"
            statuses.append({"source_id": sid, "source_index": source_index, "source_type": str(source.get("type") or source.get("kind") or "generic"), "status": "error", "raw_count": 0, "parsed_count": 0, "warnings": [message]})
            errors.append(message)
            warnings.append(message)
            continue
        seen_source_ids.add(sid)
        source["source_index"] = source_index
        response = source.get("response", source.get("data", source.get("records")))
        resource_meta: dict[str, Any] = {}
        if response is None and sid in external_sources:
            external_value = external_sources[sid]
            if isinstance(external_value, dict) and "__response__" in external_value:
                response = external_value["__response__"]
                resource_meta = external_value.get("__meta__") or {}
            else:
                response = external_value
                resource_meta = {"resource_id": f"external:{sid}", "response_sha256": stable_digest(response)}
        if isinstance(response, dict) and "__load_error__" in response:
            errors.append(f"source {sid}: {response['__load_error__']}")
            response = None
        if response is None:
            statuses.append({"source_id": sid, "source_index": source_index, "status": "unavailable", "raw_count": 0, "parsed_count": 0, "resource_id": resource_meta.get("resource_id", f"inline:{sid}"), "response_path": resource_meta.get("response_path"), "response_sha256": resource_meta.get("response_sha256"), "warnings": ["no embedded or external response"]})
            errors.append(f"source {sid} unavailable")
            continue
        try:
            adapted, status = adapt_source(source, response, resource_meta)
            records.extend(adapted)
            statuses.append(status)
            warnings.extend(f"{sid}: {w}" for w in status["warnings"])
            if status.get("id_collisions"):
                warnings.append(f"{sid}: duplicate source record ids: {', '.join(status['id_collisions'])}")
        except Exception as exc:
            statuses.append({"source_id": sid, "source_index": source_index, "status": "error", "raw_count": 0, "parsed_count": 0, "resource_id": resource_meta.get("resource_id", f"inline:{sid}"), "response_path": resource_meta.get("response_path"), "response_sha256": resource_meta.get("response_sha256"), "warnings": [f"{type(exc).__name__}: {exc}"]})
            errors.append(f"source {sid}: {type(exc).__name__}: {exc}")
    try:
        threshold = float(case.get("fuzzy_threshold", 0.92))
        if not math.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("invalid fuzzy_threshold; expected finite number in [0,1]; using 0.92")
        threshold = 0.92
    try:
        graph_max_depth = int(case.get("graph_max_depth", 2))
        if graph_max_depth < 0:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("invalid graph_max_depth; expected non-negative integer; using 2")
        graph_max_depth = 2
    source_priority_raw = case.get("source_priority") if isinstance(case.get("source_priority"), dict) else {}
    source_priority: dict[str, int] = {}
    for key, value in source_priority_raw.items():
        try:
            source_priority[str(key)] = int(value)
        except (TypeError, ValueError):
            errors.append(f"invalid source_priority for {key}; expected integer; ignored")
    duplicate_groups, canonical_indices, conflicts = deduplicate(records, threshold)
    merged = merge_groups(records, canonical_indices, source_priority)
    coverage = coverage_report(records, merged, statuses)
    graph = graph_report(case.get("reference_graph"), graph_max_depth)
    incremental = replay_incremental(case.get("incremental_states"))
    errors.extend(incremental["errors"])
    result: dict[str, Any] = {
        "case_id": case_id,
        "schema_version": "multi-source-replay-result-v1",
        "skill_version": VERSION,
        "example": bool(case.get("_example")),
        "status": "success",
        "empty_fact": not records,
        "scope": {"mode": "snapshot_replay", "live_network_requests": 0, "global_recall_claim": False},
        "queries": case.get("queries", []),
        "sources": statuses,
        "raw_record_count": len(records),
        "canonical_record_count": len(canonical_indices),
        "merged_record_count": len(merged),
        "raw_records": records,
        "duplicate_groups": duplicate_groups,
        "identifier_conflicts": conflicts,
        "merged_records": merged,
        "coverage": coverage,
        "reference_graph": graph,
        "incremental_import": incremental,
        "uncertainty": [{"source_id": s["source_id"], "reason": s["warnings"]} for s in statuses if s["warnings"]],
        "change_log": [{"version": VERSION, "action": "replayed snapshots, normalized fields, merged identities, audited coverage/graph/incremental state"}],
        "budget_usage": {"model_requests_by_script": 0, "network_requests_by_script": 0},
        "qa": {"errors": errors, "warnings": warnings, "empty_fact": not records, "raw_equals_member_count": len(records) == sum(len(m["member_record_ids"]) for m in merged), "id_collision_sources": [s["source_id"] for s in statuses if s.get("id_collisions")]},
    }
    missing_contract = []
    for field in contract_fields(case):
        if field not in result:
            result[field] = None
            missing_contract.append(field)
    result["qa"]["missing_contract_fields"] = missing_contract
    if errors or warnings or missing_contract:
        result["status"] = "partial"
    elif not records:
        result["status"] = "empty"
    return result


def export_csv(path: Path, merged: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["merged_id", "title", "doi", "pmid", "year", "source_ids", "member_record_ids", "conflict_fields"])
        for rec in merged:
            f = rec["fields"]
            writer.writerow([rec["merged_id"], f.get("title"), f.get("doi"), f.get("pmid"), f.get("year"), "|".join(rec["source_ids"]), "|".join(rec["member_record_ids"]), "|".join(k for k, v in rec["field_conflicts"].items() if v)])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", default="/input/case.json")
    parser.add_argument("--source", action="append", default=[], help="SOURCE_ID=PATH; repeatable")
    parser.add_argument("--output", default="/app/output/result.json")
    args = parser.parse_args()
    output = Path(args.output)
    try:
        case = read_json(Path(args.case))
        if not isinstance(case, dict):
            raise ValueError("case JSON must be an object")
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        result = {"case_id": "unknown", "schema_version": "multi-source-replay-result-v1", "skill_version": VERSION, "status": "failed", "error": error, "merged_records": []}
        write_json(output, result)
        write_json(output.with_name("qa.json"), {"status": "failed", "errors": [error], "warnings": []})
        return 2
    external = {}
    for spec in args.source:
        if "=" not in spec:
            continue
        sid, path = spec.split("=", 1)
        try:
            source_path = Path(path)
            payload = source_path.read_bytes()
            response = json.loads(payload.decode("utf-8"))
            external[sid] = {"__response__": response, "__meta__": {"resource_id": f"external:{sid}", "response_path": str(source_path), "response_sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)}}
        except Exception as exc:
            external[sid] = {"__load_error__": f"{type(exc).__name__}: {exc}"}
    try:
        result = run(case, external)
        write_json(output, result)
        write_json(output.with_name("qa.json"), result["qa"])
        export_csv(output.with_name("merged.csv"), result["merged_records"])
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        result = {"case_id": str(case.get("case_id") or case.get("id") or "unknown"), "schema_version": "multi-source-replay-result-v1", "skill_version": VERSION, "status": "failed", "error": error, "merged_records": []}
        write_json(output, result)
        write_json(output.with_name("qa.json"), {"status": "failed", "errors": [error], "warnings": []})
        return 2
    return 0 if result["status"] in {"success", "empty"} else 1


if __name__ == "__main__":
    sys.exit(main())

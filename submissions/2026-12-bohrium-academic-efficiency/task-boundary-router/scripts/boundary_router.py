#!/usr/bin/env python3
"""Create a current-turn boundary card and package an actual agent response.

The tool never chooses an action, edits prose, translates, or invents evidence.
The calling agent supplies the route and the first completed natural response.
Only explicitly named current/history sources are read; directories are never
scanned for future requests or attachments.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

SCHEMA_VERSION = "task-boundary-router/v1.0.0"
STATUSES = {"success", "partial", "failed"}


class RouterError(ValueError):
    """A recoverable input or source-identity error."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise RouterError("cannot read {}: {}".format(path, exc)) from exc


def read_json(path: Path) -> Tuple[Dict[str, Any], bytes]:
    raw = read_bytes(path)
    try:
        value = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RouterError("invalid UTF-8 JSON object: {}".format(path)) from exc
    if not isinstance(value, dict):
        raise RouterError("JSON root must be an object: {}".format(path))
    return value, raw


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(str(temporary), str(path))


def write_json(path: Path, value: Dict[str, Any]) -> None:
    data = (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True,
                       allow_nan=False) + "\n").encode("utf-8")
    write_bytes(path, data)


def require_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RouterError("{} must be a non-empty string".format(label))
    return value.strip()


def parse_source(argument: str, visibility: str) -> Tuple[str, Path]:
    if "=" in argument:
        source_id, filename = argument.split("=", 1)
        source_id = require_text(source_id, "source id")
        if not re.fullmatch(r"[A-Za-z0-9_.:-]+", source_id):
            raise RouterError("source id may contain only letters, digits, '.', '_', ':', '-'")
    else:
        filename = argument
        source_id = "{}:{}".format(visibility, Path(argument).name)
    path = Path(filename).resolve()
    if not path.is_file():
        raise RouterError("source is not a readable file: {}".format(filename))
    return source_id, path


def source_entry(source_id: str, path: Path, visibility: str) -> Dict[str, str]:
    return {
        "id": source_id,
        "path": path.name,
        "sha256": sha256_bytes(read_bytes(path)),
        "visibility": visibility,
    }


def source_map(card: Dict[str, Any]) -> Dict[str, Dict[str, str]]:
    result: Dict[str, Dict[str, str]] = {}
    for item in card.get("visible_sources", []):
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            result[item["id"]] = item
    return result


def hydrate_route(card: Dict[str, Any]) -> None:
    """Resolve only source identity; action/version/scope remain agent-authored."""
    available = source_map(card)
    deliverables = card.get("deliverables")
    if not isinstance(deliverables, list):
        raise RouterError("deliverables must be a list")
    for index, item in enumerate(deliverables):
        if not isinstance(item, dict):
            raise RouterError("deliverables[{}] must be an object".format(index))
        source = item.get("source")
        if not isinstance(source, dict):
            raise RouterError("deliverables[{}].source must be an object".format(index))
        source_id = require_text(source.get("id"), "deliverables[{}].source.id".format(index))
        if source_id not in available:
            raise RouterError("source id is not visible this turn or in supplied history: {}".format(source_id))
        known = available[source_id]
        supplied_hash = source.get("sha256")
        if supplied_hash is not None and supplied_hash != known["sha256"]:
            raise RouterError("SOURCE_HASH_MISMATCH for {}".format(source_id))
        item["source"] = dict(known)


def make_card(args: argparse.Namespace) -> Dict[str, Any]:
    request_path = Path(args.request).resolve()
    if not request_path.is_file():
        raise RouterError("current request is not a file: {}".format(args.request))
    request_raw = read_bytes(request_path)
    sources: List[Dict[str, str]] = [{
        "id": "current-request",
        "path": request_path.name,
        "sha256": sha256_bytes(request_raw),
        "visibility": "current_request",
    }]
    for visibility, arguments in (("current", args.attachment), ("history", args.history_source)):
        for argument in arguments:
            source_id, path = parse_source(argument, visibility)
            sources.append(source_entry(source_id, path, visibility))
    ids = [item["id"] for item in sources]
    if len(ids) != len(set(ids)):
        raise RouterError("duplicate visible source id; use explicit ID=PATH labels")

    route: Dict[str, Any] = {}
    if args.route:
        route, _ = read_json(Path(args.route).resolve())
    unknown = set(route) - {"deliverables", "status", "uncertainties", "notes"}
    if unknown:
        raise RouterError("unknown route-spec keys: {}".format(", ".join(sorted(unknown))))
    status = route.get("status", "success")
    if status not in STATUSES:
        raise RouterError("status must be success, partial, or failed")
    uncertainties = route.get("uncertainties", [])
    if not isinstance(uncertainties, list) or not all(isinstance(x, str) for x in uncertainties):
        raise RouterError("uncertainties must be a list of strings")
    notes = route.get("notes", [])
    if not isinstance(notes, list) or not all(isinstance(x, str) for x in notes):
        raise RouterError("notes must be a list of strings")
    card = {
        "schema_version": SCHEMA_VERSION,
        "case_id": require_text(args.case_id, "case_id"),
        "turn_id": require_text(args.turn_id, "turn_id"),
        "current_request": {
            "path": request_path.name,
            "sha256": sha256_bytes(request_raw),
        },
        "visible_sources": sources,
        "deliverables": route.get("deliverables", []),
        "status": status,
        "uncertainties": uncertainties,
        "notes": notes,
        "reading_rule": "Only this request, supplied history, and explicitly listed sources were used; no directory scan or future-request read.",
    }
    hydrate_route(card)
    return card


def validate_card(card: Dict[str, Any]) -> None:
    if card.get("schema_version") != SCHEMA_VERSION:
        raise RouterError("unsupported or missing schema_version")
    require_text(card.get("case_id"), "case_id")
    require_text(card.get("turn_id"), "turn_id")
    if card.get("status") not in STATUSES:
        raise RouterError("invalid status")
    uncertainties = card.get("uncertainties")
    if not isinstance(uncertainties, list) or not all(isinstance(x, str) for x in uncertainties):
        raise RouterError("uncertainties must be a list of strings")
    request = card.get("current_request")
    if not isinstance(request, dict) or not re.fullmatch(r"[0-9a-f]{64}", str(request.get("sha256", ""))):
        raise RouterError("current_request.sha256 is missing or invalid")
    available = source_map(card)
    if "current-request" not in available or available["current-request"]["sha256"] != request["sha256"]:
        raise RouterError("current request identity does not match visible sources")
    deliverables = card.get("deliverables")
    if not isinstance(deliverables, list) or not deliverables:
        raise RouterError("at least one agent-authored deliverable route is required")
    seen = set()
    for index, item in enumerate(deliverables):
        if not isinstance(item, dict):
            raise RouterError("deliverables[{}] must be an object".format(index))
        item_id = require_text(item.get("id"), "deliverables[{}].id".format(index))
        if item_id in seen:
            raise RouterError("duplicate deliverable id: {}".format(item_id))
        seen.add(item_id)
        for field in ("action", "object", "version", "scope"):
            require_text(item.get(field), "deliverables[{}].{}".format(index, field))
        source = item.get("source")
        if not isinstance(source, dict):
            raise RouterError("deliverables[{}].source must be an object".format(index))
        source_id = require_text(source.get("id"), "deliverables[{}].source.id".format(index))
        if source_id not in available:
            raise RouterError("UNKNOWN_SOURCE: {}".format(source_id))
        known = available[source_id]
        if source.get("sha256") != known.get("sha256"):
            raise RouterError("SOURCE_HASH_MISMATCH for {}".format(source_id))
        if not re.fullmatch(r"[0-9a-f]{64}", str(source.get("sha256", ""))):
            raise RouterError("invalid source hash for {}".format(source_id))


def finalize(args: argparse.Namespace) -> Dict[str, Any]:
    card_path = Path(args.card).resolve()
    card, card_raw = read_json(card_path)
    validate_card(card)
    response_path = Path(args.response).resolve()
    response_raw = read_bytes(response_path)
    try:
        response_text = response_raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RouterError("actual response must be UTF-8 text") from exc
    if not response_text.strip():
        raise RouterError("actual response is empty; a clarification must contain the actual question")

    compact_deliverables = []
    evidence_deliverables = []
    used_source_ids = set()
    for item in card["deliverables"]:
        compact = {
            "id": item["id"].strip(),
            "action": item["action"].strip(),
            "object": item["object"].strip(),
            "source": {
                "id": item["source"]["id"],
                "path": item["source"]["path"],
                "sha256": item["source"]["sha256"],
            },
            "version": item["version"].strip(),
            "scope": item["scope"].strip(),
        }
        if item.get("purpose") is not None:
            compact["purpose"] = require_text(item["purpose"], "purpose")
        compact_deliverables.append(compact)
        used_source_ids.add(item["source"]["id"])
        evidence_deliverables.append({
            "deliverable_id": compact["id"],
            "source_id": compact["source"]["id"],
            "source_sha256": compact["source"]["sha256"],
            "basis": item.get("basis"),
        })
    sources = [item for item in card["visible_sources"] if item["id"] in used_source_ids]
    result = {
        "case_id": card["case_id"],
        "result": {
            "text": response_text,
            "deliverables": compact_deliverables,
        },
        "evidence": {
            "turn_id": card["turn_id"],
            "current_request_sha256": card["current_request"]["sha256"],
            "actual_response_sha256": sha256_bytes(response_raw),
            "route_card_sha256": sha256_bytes(card_raw),
            "sources": sources,
            "deliverables": evidence_deliverables,
        },
        "status": card["status"],
        "uncertainties": card["uncertainties"],
        "decision": None,
    }
    output = Path(args.output).resolve()
    write_json(output / "result.json", result)
    write_bytes(output / "main-response.md", response_raw)
    write_bytes(output / "route-card.json", card_raw)
    return result


def render(args: argparse.Namespace) -> None:
    result, _ = read_json(Path(args.result).resolve())
    body = result.get("result")
    if not isinstance(body, dict) or not isinstance(body.get("text"), str):
        raise RouterError("result.text is missing")
    sys.stdout.write(body["text"])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    card = subparsers.add_parser("card", help="hash current/history sources and hydrate an agent route")
    card.add_argument("--case-id", required=True)
    card.add_argument("--turn-id", required=True)
    card.add_argument("--request", required=True, help="current request text file only")
    card.add_argument("--attachment", action="append", default=[], help="current attachment: PATH or ID=PATH")
    card.add_argument("--history-source", action="append", default=[], help="already-seen source: PATH or ID=PATH")
    card.add_argument("--route", help="agent-authored route spec; no semantic inference is performed")
    card.add_argument("--output", required=True)

    final = subparsers.add_parser("finalize", help="validate source identity and package the actual response")
    final.add_argument("--card", required=True)
    final.add_argument("--response", required=True, help="first completed natural main response")
    final.add_argument("--output", required=True)

    show = subparsers.add_parser("render", help="print result.text verbatim")
    show.add_argument("--result", required=True)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.command == "card":
            card = make_card(args)
            write_json(Path(args.output).resolve(), card)
            summary = {"status": "card_created", "case_id": card["case_id"],
                       "turn_id": card["turn_id"], "deliverable_count": len(card["deliverables"]),
                       "visible_source_count": len(card["visible_sources"])}
        elif args.command == "finalize":
            result = finalize(args)
            summary = {"case_id": result["case_id"], "status": result["status"],
                       "deliverable_count": len(result["result"]["deliverables"])}
        else:
            render(args)
            return 0
        print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
        return 0
    except RouterError as exc:
        print(json.dumps({"status": "failed", "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

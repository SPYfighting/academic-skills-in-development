#!/usr/bin/env python3
"""Deterministic helpers for evidence-bound scientific discussion drafting.

This program discovers inputs, registers human/model-authored prose and evidence,
and validates delivery artifacts. It never drafts or rewrites scientific text.
Only the Python standard library is used; no network or credentials are needed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

OUTER_FIELDS = ("case_id", "result", "evidence", "status", "uncertainties")
LAYERS = {"fact", "unverified_question", "future_recommendation"}
CLAIM_KINDS = {
    "fact",
    "interpretation",
    "boundary",
    "negative_result",
    "future_recommendation",
}
ID_KEYS = (
    "evidence_id", "record_id", "outline_id", "question_id", "item_id",
    "finding_id", "source_id", "id",
)
TEXT_EXCLUDE_KEYS = set(ID_KEYS) | {
    "case_id", "caseId", "output_contract", "status", "source_status", "state", "type", "kind", "layer",
}
WORD_MIN_KEYS = {"min_words", "word_min", "min_word_count", "minimum_words"}
WORD_MAX_KEYS = {"max_words", "word_max", "max_word_count", "maximum_words"}
DEFAULT_PATTERNS = [
    {
        "code": "STACKED_HEDGE",
        "pattern": r"\b(?:may|might|could)\s+(?:potentially|possibly)\b|或许\s*可能|可能\s*在一定程度上",
        "message": "Stacked hedges found; retain only uncertainty supported by a source.",
    },
    {
        "code": "NEGATIVE_DISCLAIMER",
        "pattern": r"\b(?:we|this\s+(?:study|paper|analysis))\s+(?:do|does)\s+not\s+claim\b|\bthis\s+does\s+not\s+mean\b|本文并不声称|本研究无意|这并不是说",
        "message": "Negative disclaimer found; use positive scope unless the negation itself is necessary.",
    },
    {
        "code": "GENERIC_LIMITATION",
        "pattern": r"\balthough\s+this\s+study\s+has\s+limitations\b|尽管本研究存在[^。！？\n]{0,30}局限|仍有很大提升空间|只能提供有限参考",
        "message": "Generic limitation found; name a sourced design boundary or remove it.",
    },
    {
        "code": "STOCK_SIGNPOST",
        "pattern": r"\bit\s+(?:should|must)\s+be\s+noted\s+that\b|\bto\s+be\s+clear\b|值得注意的是|需要澄清的是",
        "message": "Stock signpost found; check whether it adds scientific information.",
    },
    {
        "code": "GENERIC_FUTURE",
        "pattern": r"\bfurther\s+research\s+is\s+needed\b|未来研究需要进一步|尚需进一步研究",
        "message": "Generic future-work wording found; include only an outline-authorized, specific recommendation.",
    },
]


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_json(path: Path) -> Any:
    return json.loads(read_text(path))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def norm(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def canonical_discussion(value: str) -> str:
    value = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    blocks = [block.strip() for block in re.split(r"\n\s*\n", value) if block.strip()]
    return "\n\n".join(blocks)


def split_paragraphs(value: str) -> List[str]:
    canonical = canonical_discussion(value)
    return canonical.split("\n\n") if canonical else []


def direct_text(value: Any) -> str:
    """Collect direct scalar text without recursively duplicating child records."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, list):
        return " ".join(direct_text(item) for item in value if not isinstance(item, dict)).strip()
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            if key in TEXT_EXCLUDE_KEYS or isinstance(item, dict):
                continue
            text = direct_text(item)
            if text:
                parts.append(text)
        return " ".join(parts).strip()
    return ""


def source_status(node: Dict[str, Any]) -> str:
    for key in ("source_status", "status", "state", "layer", "kind", "type"):
        if key in node and not isinstance(node[key], (dict, list)):
            return str(node[key])
    return "unspecified"


def build_catalog(case: Any) -> List[Dict[str, str]]:
    """Build stable source handles; the model still performs semantic source triage."""
    catalog: List[Dict[str, str]] = []
    seen_ids: Dict[str, int] = {}

    def visit(node: Any, path: str) -> None:
        if isinstance(node, dict):
            text = direct_text(node)
            if text:
                raw_id = next((str(node[key]) for key in ID_KEYS if key in node and not isinstance(node[key], (dict, list))), "")
                if raw_id:
                    seen_ids[raw_id] = seen_ids.get(raw_id, 0) + 1
                    source_id = raw_id if seen_ids[raw_id] == 1 else "%s__%d" % (raw_id, seen_ids[raw_id])
                else:
                    source_id = "SRC%03d" % (len(catalog) + 1)
                catalog.append({
                    "id": source_id,
                    "path": path or "$",
                    "text": text,
                    "status": source_status(node),
                })
            for key, child in node.items():
                if key == "output_contract":
                    continue
                visit(child, "%s.%s" % (path or "$", key))
        elif isinstance(node, list):
            for index, child in enumerate(node):
                visit(child, "%s[%d]" % (path or "$", index))

    visit(case, "$")
    return catalog


def walk_items(node: Any, path: str = "$") -> Iterable[Tuple[str, Any]]:
    yield path, node
    if isinstance(node, dict):
        for key, child in node.items():
            for item in walk_items(child, "%s.%s" % (path, key)):
                yield item
    elif isinstance(node, list):
        for index, child in enumerate(node):
            for item in walk_items(child, "%s[%d]" % (path, index)):
                yield item


def find_output_contract(case: Any) -> Tuple[Any, str]:
    for path, node in walk_items(case):
        if isinstance(node, dict) and "output_contract" in node:
            return node["output_contract"], path + ".output_contract"
    return {}, "not_present_in_case"


def parse_int(value: Any) -> Optional[int]:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and re.fullmatch(r"\s*\d+\s*", value):
        return int(value.strip())
    return None


def word_limits(*documents: Any) -> Dict[str, Any]:
    """Extract common machine-readable range spellings without guessing prose rules."""
    minimums: List[Tuple[int, str]] = []
    maximums: List[Tuple[int, str]] = []
    for document in documents:
        for path, node in walk_items(document):
            if not isinstance(node, dict):
                continue
            for key, value in node.items():
                number = parse_int(value)
                if key in WORD_MIN_KEYS and number is not None:
                    minimums.append((number, path + "." + key))
                if key in WORD_MAX_KEYS and number is not None:
                    maximums.append((number, path + "." + key))
                if key in {"word_range", "word_count_range", "length_words"}:
                    low = high = None
                    if isinstance(value, (list, tuple)) and len(value) == 2:
                        low, high = parse_int(value[0]), parse_int(value[1])
                    elif isinstance(value, dict):
                        low = next((parse_int(value[k]) for k in sorted(WORD_MIN_KEYS) if k in value), None)
                        high = next((parse_int(value[k]) for k in sorted(WORD_MAX_KEYS) if k in value), None)
                    elif isinstance(value, str):
                        match = re.search(r"(\d+)\s*(?:-|–|—|~|～|至|到)\s*(\d+)\s*(?:words?|字|词)?", value, re.I)
                        if match:
                            low, high = int(match.group(1)), int(match.group(2))
                    if low is not None:
                        minimums.append((low, path + "." + key))
                    if high is not None:
                        maximums.append((high, path + "." + key))
    result: Dict[str, Any] = {"sources": []}
    if minimums:
        value, source = max(minimums, key=lambda item: item[0])
        result["min_words"] = value
        result["sources"].append({"min_words": value, "source": source})
    if maximums:
        value, source = min(maximums, key=lambda item: item[0])
        result["max_words"] = value
        result["sources"].append({"max_words": value, "source": source})
    if "min_words" in result and "max_words" in result and result["min_words"] > result["max_words"]:
        result["error"] = "Conflicting word limits: minimum exceeds maximum."
    return result


def count_words(text: str) -> Dict[str, Any]:
    latin = re.findall(r"[A-Za-z0-9]+(?:[’'\-][A-Za-z0-9]+)*", text)
    cjk = re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", text)
    use_cjk = len(cjk) > len(latin)
    return {
        "value": len(cjk) + len(latin) if use_cjk else len(latin),
        "method": "cjk_characters_plus_latin_words" if use_cjk else "whitespace_independent_latin_tokens",
        "latin_words": len(latin),
        "cjk_characters": len(cjk),
    }


def discover_case(explicit: Optional[str], input_root: Path) -> Path:
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if not path.is_file():
            raise ValueError("Case file not found: %s" % path)
        return path
    candidates = [input_root / "case.json", input_root / "input.json", Path.cwd() / "case.json"]
    for path in candidates:
        if path.is_file():
            return path.resolve()
    discovered: List[Path] = []
    if input_root.is_dir():
        for name in ("case.json", "input.json"):
            discovered.extend(path for path in input_root.rglob(name) if path.is_file())
    discovered = sorted(set(path.resolve() for path in discovered), key=lambda p: str(p))
    if len(discovered) == 1:
        return discovered[0]
    if not discovered:
        raise ValueError("No case.json/input.json found under %s; pass CASE explicitly." % input_root)
    raise ValueError("Multiple case files found; pass CASE explicitly: %s" % ", ".join(map(str, discovered)))


def collect_task_files(case_path: Path, input_root: Path) -> Dict[str, str]:
    candidates = [
        input_root / "task.md",
        case_path.parent / "task.md",
        input_root / "common" / "task-instruction.txt",
        input_root / "common" / "output-requirements.md",
        case_path.parent.parent / "common" / "task-instruction.txt",
        case_path.parent.parent / "common" / "output-requirements.md",
    ]
    result: Dict[str, str] = {}
    for path in candidates:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if resolved.is_file() and str(resolved) not in result:
            result[str(resolved)] = read_text(resolved)
    return result


def empty_result(case_id: str, contract: Any, status: str, uncertainties: List[str], stage: str) -> Dict[str, Any]:
    return {
        "case_id": case_id,
        "result": {
            "discussion": "",
            "discussion_text": "",
            "discussion_file": "discussion.md",
            "paragraphs": [],
            "claims": [],
            "output_contract": contract,
        },
        "evidence": [],
        "status": status,
        "uncertainties": uncertainties,
        "run_record": {"stage": stage, "scientific_prose_generated_by_helper": False},
    }


def command_discover(args: argparse.Namespace) -> int:
    work = Path(args.work).resolve()
    out = Path(args.out).resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    try:
        case_path = discover_case(args.case, Path(args.input_root).resolve())
        case = load_json(case_path)
        if not isinstance(case, dict):
            raise ValueError("The case root must be a JSON object.")
        case_id = str(case.get("case_id") or case.get("caseId") or case.get("id") or case_path.parent.name)
        contract, contract_path = find_output_contract(case)
        for candidate in (case_path.parent / "output_contract.json", Path(args.input_root) / "output_contract.json"):
            if not contract and candidate.is_file():
                contract = load_json(candidate)
                contract_path = str(candidate.resolve())
        tasks = collect_task_files(case_path, Path(args.input_root).resolve())
        contract_documentation = sorted(
            path for path in tasks if Path(path).name == "output-requirements.md"
        )
        catalog = build_catalog(case)
        limits = word_limits(case, contract)
        warnings = []
        notes = []
        if not catalog:
            warnings.append("No source records with text were catalogued; inspect the raw case before drafting.")
        if contract_path == "not_present_in_case":
            if contract_documentation:
                notes.append(
                    "No inline output_contract; using the discovered common output-requirements.md."
                )
            else:
                warnings.append(
                    "No output_contract or common output-requirements.md was found; confirm the delivery contract."
                )
        context = {
            "case_id": case_id,
            "case_path": str(case_path),
            "case_sha256": sha256_file(case_path),
            "case": case,
            "task_files": tasks,
            "output_contract": contract,
            "output_contract_path": contract_path,
            "output_contract_documentation": contract_documentation,
            "evidence_catalog": catalog,
            "word_limits": limits,
            "discovery_warnings": warnings,
            "discovery_notes": notes,
        }
        write_json(work / "context.json", context)
        write_json(out / "result.json", empty_result(
            case_id, contract, "unable_to_determine",
            warnings + ["Discussion drafting and evidence registration have not yet completed."],
            "discover",
        ))
        print("case_id=%s sources=%d contract=%s contract_docs=%d" % (
            case_id, len(catalog), contract_path, len(contract_documentation),
        ))
        print("context=%s" % (work / "context.json"))
        for note in notes:
            print("NOTE " + note)
        for warning in warnings:
            print("WARN " + warning)
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        case_id = "unknown"
        write_json(out / "result.json", empty_result(
            case_id, {}, "unable_to_determine", [str(exc)], "discover",
        ))
        print("ERROR " + str(exc), file=sys.stderr)
        return 2


def registry_from_args(args: argparse.Namespace) -> Tuple[Dict[str, Any], str]:
    registry_path = Path(args.registry).resolve()
    registry = load_json(registry_path)
    if not isinstance(registry, dict):
        raise ValueError("Registry root must be a JSON object.")
    discussion_path = Path(args.discussion).resolve() if args.discussion else registry_path.parent / "discussion.md"
    return registry, canonical_discussion(read_text(discussion_path))


def validate_registry(registry: Dict[str, Any], body: str, catalog: List[Dict[str, str]]) -> Tuple[Dict[str, Any], List[str]]:
    errors: List[str] = []
    sources = {entry["id"]: entry for entry in catalog}
    paragraphs = split_paragraphs(body)
    specs = registry.get("paragraphs")
    if not isinstance(specs, list):
        return {}, ["Registry paragraphs must be an array aligned to blank-line-separated discussion paragraphs."]
    if len(specs) != len(paragraphs):
        errors.append("Paragraph count mismatch: discussion=%d registry=%d." % (len(paragraphs), len(specs)))
    triage = registry.get("triage")
    if not isinstance(triage, list) or not triage:
        errors.append("Registry triage must be a non-empty array separating fact, unverified_question and future_recommendation sources.")
        triage = []
    clean_triage = []
    triage_ids = set()
    for index, row in enumerate(triage, 1):
        if not isinstance(row, dict):
            errors.append("Triage row %d is not an object." % index)
            continue
        source_id = str(row.get("source_id") or "")
        layer = str(row.get("layer") or "")
        if source_id not in sources:
            errors.append("Triage row %d has unknown source_id %r." % (index, source_id))
        if layer not in LAYERS:
            errors.append("Triage row %d has invalid layer %r." % (index, layer))
        if source_id in triage_ids:
            errors.append("Triage source_id repeated: %s." % source_id)
        triage_ids.add(source_id)
        clean_triage.append({
            "source_id": source_id,
            "layer": layer,
            "handling": str(row.get("handling") or ""),
            "reason": str(row.get("reason") or ""),
        })

    clean_paragraphs = []
    seen_paragraphs = set()
    for index, spec in enumerate(specs):
        if not isinstance(spec, dict):
            errors.append("Paragraph registry row %d is not an object." % (index + 1))
            continue
        paragraph_id = str(spec.get("id") or "P%02d" % (index + 1))
        text = paragraphs[index] if index < len(paragraphs) else ""
        if paragraph_id in seen_paragraphs:
            errors.append("Duplicate paragraph id: %s." % paragraph_id)
        seen_paragraphs.add(paragraph_id)
        claims = spec.get("claims")
        if not isinstance(claims, list) or not claims:
            errors.append("%s must contain at least one claim-evidence binding." % paragraph_id)
            claims = []
        clean_claims = []
        seen_claims = set()
        for claim_index, claim in enumerate(claims, 1):
            if not isinstance(claim, dict):
                errors.append("%s claim %d is not an object." % (paragraph_id, claim_index))
                continue
            claim_id = str(claim.get("id") or "%s-C%02d" % (paragraph_id, claim_index))
            statement = str(claim.get("statement") or "")
            kind = str(claim.get("kind") or "")
            if claim_id in seen_claims:
                errors.append("%s repeats claim id %s." % (paragraph_id, claim_id))
            seen_claims.add(claim_id)
            if not statement or norm(statement) not in norm(text):
                errors.append("%s/%s statement must be a verbatim contiguous span of its paragraph." % (paragraph_id, claim_id))
            if kind not in CLAIM_KINDS:
                errors.append("%s/%s has invalid kind %r." % (paragraph_id, claim_id, kind))
            bindings = claim.get("evidence")
            if not isinstance(bindings, list) or not bindings:
                errors.append("%s/%s requires at least one source binding." % (paragraph_id, claim_id))
                bindings = []
            clean_bindings = []
            for binding_index, binding in enumerate(bindings, 1):
                if not isinstance(binding, dict):
                    errors.append("%s/%s evidence %d is not an object." % (paragraph_id, claim_id, binding_index))
                    continue
                source_id = str(binding.get("source_id") or "")
                quote = str(binding.get("quote") or "")
                if source_id not in sources:
                    errors.append("%s/%s references unknown source_id %r." % (paragraph_id, claim_id, source_id))
                    continue
                if not quote or norm(quote) not in norm(sources[source_id]["text"]):
                    errors.append("%s/%s quote is not a verbatim span of %s." % (paragraph_id, claim_id, source_id))
                clean_bindings.append({
                    "source_id": source_id,
                    "quote": quote,
                    "source_path": sources[source_id]["path"],
                    "source_status": sources[source_id]["status"],
                })
            clean_claims.append({
                "id": claim_id,
                "kind": kind,
                "statement": statement,
                "evidence": clean_bindings,
                "note": str(claim.get("note") or ""),
            })
        clean_paragraphs.append({"id": paragraph_id, "text": text, "claims": clean_claims})
    clean = {
        "paragraphs": clean_paragraphs,
        "triage": clean_triage,
        "omitted": registry.get("omitted") if isinstance(registry.get("omitted"), list) else [],
        "uncertainties": [str(item) for item in registry.get("uncertainties", [])],
        "review_notes": [str(item) for item in registry.get("review_notes", [])],
        "result_extra": registry.get("result_extra") if isinstance(registry.get("result_extra"), dict) else {},
    }
    return clean, errors


def command_register(args: argparse.Namespace) -> int:
    work = Path(args.work).resolve()
    try:
        context = load_json(work / "context.json")
        registry, body = registry_from_args(args)
        clean, errors = validate_registry(registry, body, context.get("evidence_catalog", []))
        ledger = {
            "case_id": context["case_id"],
            "discussion_sha256": sha256_text(body),
            "discussion": body,
            **clean,
        }
        write_json(work / "evidence_ledger.json", ledger)
        print("paragraphs=%d claims=%d triage=%d errors=%d" % (
            len(clean.get("paragraphs", [])),
            sum(len(p["claims"]) for p in clean.get("paragraphs", [])),
            len(clean.get("triage", [])), len(errors),
        ))
        for error in errors:
            print("ERROR " + error)
        return 2 if errors else 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print("ERROR " + str(exc), file=sys.stderr)
        return 2


EVIDENCE_ANCHOR_PATTERNS = [
    r"\bn\s*=\s*\d+",
    r"\b(?:p|P)\s*[=<>≤≥]\s*0?\.\d+",
    r"\d+(?:\.\d+)?\s*%",
    r"\b(?:95\s*%\s*)?CI\b|\bconfidence\s+interval\b",
    r"\d+(?:\.\d+)?\s*(?:mg|g|kg|µg|μg|ng|mL|ml|L|mol|mmol|µmol|μmol|mM|µM|μM|nM|kPa|MPa|Pa|°C|K|h|min|s|mm|cm|µm|μm|nm|kDa|Da|fold)\b",
    r"\b(?:in\s+vitro|in\s+vivo|ex\s+vivo|in\s+situ)\b",
    r"\b(?:mice|mouse|rats?|patients?|participants?|volunteers?|cell\s+lines?|cohorts?|samples?|specimens?)\b",
    r"\b(?:randomi[sz]ed|blinded|placebo|single[- ]cent(?:re|er)|multi[- ]cent(?:re|er)|retrospective|prospective|cross[- ]sectional|longitudinal|case[- ]control)\b",
    r"\b(?:did\s+not\s+differ|no\s+significant|not\s+significantly?\s+different|no\s+difference)\b",
    r"\d+\s*(?:例|名|只|人|个样本|份)",
    r"(?:体外|体内|小鼠|大鼠|患者|受试者|细胞系|队列|样本|标本)",
    r"(?:随机|盲法|安慰剂|单中心|多中心|回顾性|前瞻性|横断面|纵向|病例对照)",
    r"(?:无显著差异|未见显著差异|差异无统计学意义|无统计学差异)",
]

SPECIFIC_NEXT_STEP_PATTERN = (
    r"\b(?:should|would|will|need\s+to)\b[^.!?\n]{0,40}\b(?:test|measure|compare|validate|replicate|assess|quantify)\b"
    r"|(?:应当|需要|应|必须|须)[^。！？\n]{0,30}(?:检测|测量|比较|验证|重复|评估|量化|复测|重测|随访|追踪|测定|检验)"
)

REDUNDANT_CODES = ("STACKED_HEDGE", "STOCK_SIGNPOST")
CONDITIONAL_CODES = ("NEGATIVE_DISCLAIMER", "GENERIC_LIMITATION")


def evidence_anchors(sentence: str) -> List[str]:
    """Return short sourced-evidence markers that make a qualifier legitimate."""
    anchors = []
    for pattern in EVIDENCE_ANCHOR_PATTERNS:
        match = re.search(pattern, sentence, re.I)
        if match:
            anchors.append(match.group(0).strip())
    return anchors[:3]


def classify_finding(code: str, sentence: str, anchors: List[str]) -> Tuple[str, str]:
    """Decide whether a flagged sentence should be revised or protected.

    ``revise`` marks a wording problem the drafter should fix; ``keep`` marks a
    qualifier carrying sourced scope that must not be deleted to sound
    confident. The helper only advises: the model still makes the call.
    """
    if code in REDUNDANT_CODES:
        return "revise", "Redundant modality or signpost carries no additional scientific information."
    if code in CONDITIONAL_CODES:
        if anchors:
            return "keep", "Qualifier is anchored to sourced design or measurement detail (%s)." % ", ".join(anchors)
        return "revise", "Self-protective wording without a sourced constraint; state positive scope instead."
    if code == "GENERIC_FUTURE":
        if re.search(SPECIFIC_NEXT_STEP_PATTERN, sentence, re.I):
            return "keep", "Authorized next step is stated specifically."
        return "revise", "Generic future work without an authorized, specific next step."
    return "review", "Unclassified pattern; judge by its function."


def defensive_scan(paragraphs: List[Dict[str, Any]], patterns: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    findings = []
    for paragraph in paragraphs:
        text = paragraph["text"]
        sentences = [s.strip() for s in re.split(r"(?<=[.!?。！？])\s+", text) if norm(s)]
        for sentence in sentences:
            anchors = evidence_anchors(sentence)
            for item in patterns:
                match = re.search(item["pattern"], sentence, re.I)
                if not match:
                    continue
                decision, reason = classify_finding(item["code"], sentence, anchors)
                findings.append({
                    "paragraph_id": paragraph["id"],
                    "code": item["code"],
                    "match": match.group(0),
                    "message": item["message"],
                    "sentence": sentence,
                    "decision": decision,
                    "reason": reason,
                    "evidence_anchors": anchors,
                })
        normalized = [norm(s).lower() for s in re.split(r"(?<=[.!?。！？])\s+", text) if norm(s)]
        duplicates = sorted({sentence for sentence in normalized if normalized.count(sentence) > 1})
        for sentence in duplicates:
            findings.append({
                "paragraph_id": paragraph["id"],
                "code": "REPEATED_SENTENCE",
                "match": sentence,
                "message": "Repeated sentence found; check for repeated disclaimer or duplicated finding.",
                "sentence": sentence,
                "decision": "review",
                "reason": "Repeated sentence; keep once where the claim depends on it.",
                "evidence_anchors": evidence_anchors(sentence),
            })
    return findings


def required_artifacts(contract: Any) -> List[str]:
    artifacts = {"discussion.md", "result.json"}
    for _, node in walk_items(contract):
        if not isinstance(node, dict):
            continue
        for key in ("required_artifacts", "required_files"):
            values = node.get(key)
            if not isinstance(values, list):
                continue
            for value in values:
                candidate = ""
                if isinstance(value, str):
                    candidate = value
                elif isinstance(value, dict):
                    candidate = str(value.get("path") or value.get("name") or "")
                candidate = candidate.strip()
                if candidate and re.search(r"\.[A-Za-z0-9]+$", candidate):
                    name = candidate.replace("\\", "/").split("/")[-1]
                    if name not in {".", ".."}:
                        artifacts.add(name)
    return sorted(artifacts)


def load_patterns(config_path: Optional[str]) -> List[Dict[str, str]]:
    path = Path(config_path).resolve() if config_path else Path(__file__).resolve().parent.parent / "config.json"
    if not path.is_file():
        return DEFAULT_PATTERNS
    config = load_json(path)
    patterns = config.get("defensive_patterns")
    return patterns if isinstance(patterns, list) and patterns else DEFAULT_PATTERNS


def command_check(args: argparse.Namespace) -> int:
    work = Path(args.work).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    context: Dict[str, Any] = {}
    errors: List[str] = []
    warnings: List[Dict[str, str]] = []
    try:
        context = load_json(work / "context.json")
        ledger = load_json(work / "evidence_ledger.json")
        body = canonical_discussion(str(ledger.get("discussion") or ""))
        if not body:
            errors.append("Discussion body is empty.")
        if sha256_text(body) != ledger.get("discussion_sha256"):
            errors.append("Discussion hash does not match the registered ledger.")
        clean, validation_errors = validate_registry(ledger, body, context.get("evidence_catalog", []))
        errors.extend(validation_errors)
        details = count_words(body)
        limits = context.get("word_limits") or {}
        if limits.get("error"):
            errors.append(str(limits["error"]))
        minimum = limits.get("min_words")
        maximum = limits.get("max_words")
        within = True
        if minimum is not None and details["value"] < minimum:
            within = False
            errors.append("Word count %d is below minimum %d." % (details["value"], minimum))
        if maximum is not None and details["value"] > maximum:
            within = False
            errors.append("Word count %d exceeds maximum %d." % (details["value"], maximum))
        details["within_range"] = within
        details["limits"] = limits
        warnings = defensive_scan(clean.get("paragraphs", []), load_patterns(args.config))

        result_body = dict(clean.get("result_extra") or {})
        result_body.update({
            "discussion": body,
            "discussion_text": body,
            "discussion_body": body,
            "discussion_file": "discussion.md",
            "format": "markdown",
            "word_count": details["value"],
            "word_count_details": details,
            "paragraphs": [
                {"id": p["id"], "text": p["text"], "claim_ids": [c["id"] for c in p["claims"]]}
                for p in clean.get("paragraphs", [])
            ],
            "claims": [
                {"paragraph_id": p["id"], **claim}
                for p in clean.get("paragraphs", []) for claim in p["claims"]
            ],
            "triage": clean.get("triage", []),
            "omitted": clean.get("omitted", []),
            "review_notes": clean.get("review_notes", []),
            "output_contract": context.get("output_contract", {}),
            "output_contract_documentation": context.get("output_contract_documentation", []),
        })
        evidence = [
            {"paragraph_id": p["id"], "claim_id": claim["id"], **binding}
            for p in clean.get("paragraphs", []) for claim in p["claims"]
            for binding in claim["evidence"]
        ]
        uncertainties = list(context.get("discovery_warnings") or []) + list(clean.get("uncertainties") or [])
        contract_artifacts = required_artifacts(context.get("output_contract", {}))
        for artifact in contract_artifacts:
            if artifact == "result.json":
                continue
            if artifact == "discussion.md":
                (out / artifact).write_text(body + "\n", encoding="utf-8")
            if not (out / artifact).is_file():
                errors.append("Required output artifact is missing: %s." % artifact)
        result_body["artifacts"] = [
            artifact for artifact in contract_artifacts
            if artifact == "result.json" or (out / artifact).is_file()
        ]
        status = "failed" if errors else ("partial" if uncertainties else "success")
        result = {
            "case_id": context.get("case_id", "unknown"),
            "result": result_body,
            "evidence": evidence,
            "status": status,
            "uncertainties": uncertainties + errors,
            "run_record": {
                "skill_version": "3.0.0",
                "stage": "check",
                "case_path": context.get("case_path", ""),
                "case_sha256": context.get("case_sha256", ""),
                "discussion_sha256": sha256_text(body),
                "scientific_prose_generated_by_helper": False,
                "semantic_review_required": True,
                "steps": [
                    "reload discovered case and output_contract",
                    "revalidate paragraph claims and verbatim source quotes",
                    "count words and evaluate discovered limits",
                    "scan defensive-writing risks (warnings only)",
                    "write editable discussion.md and result.json",
                ],
                "model_and_sampling": "Provided by the host harness; not visible to this helper.",
                "qa": {"errors": errors, "warnings": warnings},
            },
        }
        missing_outer = [field for field in OUTER_FIELDS if field not in result]
        if missing_outer:
            result["status"] = "failed"
            result["uncertainties"].append("Missing outer fields: %s" % missing_outer)
        write_json(out / "result.json", result)
        print("status=%s words=%d paragraphs=%d evidence=%d errors=%d warnings=%d" % (
            result["status"], details["value"], len(clean.get("paragraphs", [])),
            len(evidence), len(errors), len(warnings),
        ))
        for warning in warnings:
            print("WARN %(paragraph_id)s %(code)s: %(match)s" % warning)
        for error in errors:
            print("ERROR " + error)
        print("discussion=%s" % (out / "discussion.md"))
        print("result_json=%s" % (out / "result.json"))
        return 2 if errors else 0
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        errors.append(str(exc))
        case_id = str(context.get("case_id") or "unknown")
        result = empty_result(case_id, context.get("output_contract", {}), "failed", errors, "check")
        write_json(out / "result.json", result)
        print("ERROR " + str(exc), file=sys.stderr)
        return 2


def command_package_check(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    errors: List[str] = []
    files: List[Path] = []
    if not root.is_dir():
        errors.append("Submission root is not a directory: %s" % root)
    else:
        for path in root.rglob("*"):
            if path.is_symlink():
                errors.append("Symbolic link is forbidden: %s" % path.relative_to(root))
            elif path.is_file():
                files.append(path)
        if len(files) > 50:
            errors.append("More than 50 files: %d" % len(files))
        total = 0
        for path in files:
            size = path.stat().st_size
            total += size
            relative = str(path.relative_to(root))
            if size > 500 * 1024:
                errors.append("File exceeds 500 KiB: %s" % relative)
            try:
                text = read_text(path)
            except UnicodeDecodeError:
                errors.append("Not UTF-8 text: %s" % relative)
                continue
            if "\x00" in text:
                errors.append("NUL byte indicates binary content: %s" % relative)
            if re.search(r"asp_[A-Za-z0-9]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|\bsk-[A-Za-z0-9]{20,}", text):
                errors.append("Credential-like secret detected: %s" % relative)
        if total > 2 * 1024 * 1024:
            errors.append("Total size exceeds 2 MiB: %d bytes" % total)
        for required in ("SKILL.md", "README.md", "SUBMISSION.md", "NOTICE.md", "LICENSE", "GITHUB_URL.txt"):
            if not (root / required).is_file():
                errors.append("Missing required file: %s" % required)
        skill = root / "SKILL.md"
        if skill.is_file():
            text = read_text(skill)
            match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            if not match:
                errors.append("SKILL.md lacks YAML frontmatter delimited by --- lines.")
            else:
                frontmatter = match.group(1)
                if not re.search(r"^name:\s*[A-Za-z0-9][A-Za-z0-9_-]*\s*$", frontmatter, re.M):
                    errors.append("SKILL.md frontmatter lacks a simple valid name.")
                if not re.search(r"^description:\s*\S.+$", frontmatter, re.M):
                    errors.append("SKILL.md frontmatter lacks a non-empty description.")
        for heading in ("好任务", "好作品", "好效果"):
            submission = root / "SUBMISSION.md"
            if submission.is_file() and not re.search(r"^#{1,6}\s*" + re.escape(heading) + r"\s*$", read_text(submission), re.M):
                errors.append("SUBMISSION.md lacks heading: %s" % heading)
    print("root=%s files=%d bytes=%d errors=%d" % (
        root, len(files), sum(path.stat().st_size for path in files), len(errors),
    ))
    for error in errors:
        print("ERROR " + error)
    return 2 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    discover = sub.add_parser("discover", help="Discover case, task files, output_contract and source IDs.")
    discover.add_argument("case", nargs="?", help="Optional case.json/input.json path; otherwise search /input.")
    discover.add_argument("--input-root", default="/input")
    discover.add_argument("--work", default="/app/work")
    discover.add_argument("--out", default="/app/output")
    discover.set_defaults(func=command_discover)

    register = sub.add_parser("register", help="Attach evidence bindings to model-authored discussion paragraphs.")
    register.add_argument("--registry", required=True, help="JSON registry authored after discussion.md.")
    register.add_argument("--discussion", help="Defaults to discussion.md beside the registry.")
    register.add_argument("--work", default="/app/work")
    register.set_defaults(func=command_register)

    check = sub.add_parser("check", help="Validate counts, evidence, risks and output artifacts; build result.json.")
    check.add_argument("--work", default="/app/work")
    check.add_argument("--out", default="/app/output")
    check.add_argument("--config", help="Defaults to the Skill config.json.")
    check.set_defaults(func=command_check)

    package = sub.add_parser("package-check", help="Check submission text files, limits and required entry documents.")
    package.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    package.set_defaults(func=command_package_check)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Validate drafted faithful rewrites and build result.json/result.md.

The checks are deliberately lexical and conservative. They locate possible
fact drift; they do not claim to prove semantic fidelity. The agent must supply
the source-to-revision fidelity checklist.
"""
from __future__ import annotations

import argparse
import json
import platform
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

NUMBER_RE = re.compile(r"(?<![A-Za-z])\d+(?:\.\d+)?%?")
BRACKET_CITATION_RE = re.compile(r"\[(?:\d+(?:\s*[-–,]\s*\d+)*)\]")
AUTHOR_YEAR_RE = re.compile(r"\b[A-Z][A-Za-z-]+(?:\s+et\s+al\.)?,\s*\d{4}\b")
CN_AUTHOR_YEAR_RE = re.compile(r"[（(][^（）()]{1,40}[，,]\s*\d{4}[）)]")
CODE_RE = re.compile(r"\b[A-Z][A-Z0-9]*(?:[-_][A-Z0-9]+)+\b|\b[A-Z]{2,}\d+[A-Z0-9]*\b")
LABEL_RE = re.compile(r"(?<![A-Za-z0-9])E\s*0*\d{1,3}(?!\d)", re.IGNORECASE)


def now():
    return datetime.now(timezone.utc).isoformat()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())


def cjk_ratio(s: str) -> float:
    if not s:
        return 0.0
    return sum(1 for ch in s if "\u3400" <= ch <= "\u9fff") / len(s)


def strip_target_label(text: str, target_id: str) -> str:
    patterns = [
        rf"\[{re.escape(target_id)}\]",
        rf"【{re.escape(target_id)}】",
        rf"（{re.escape(target_id)}）",
        rf"\({re.escape(target_id)}\)",
        rf"^{re.escape(target_id)}\s*[:：]",
    ]
    out = text
    for pat in patterns:
        out = re.sub(pat, "", out, flags=re.IGNORECASE)
    return out.strip()


def multiset_diff(original: str, revised: str, pattern: re.Pattern) -> dict:
    a = Counter(m.group(0) for m in pattern.finditer(original))
    b = Counter(m.group(0) for m in pattern.finditer(revised))
    return {
        "missing": sorted((a - b).elements()),
        "added": sorted((b - a).elements()),
    }



def term_pattern(term: str) -> str:
    escaped = re.escape(term)
    if any("\u3400" <= ch <= "\u9fff" for ch in term):
        return escaped
    return rf"(?<![A-Za-z]){escaped}(?![A-Za-z])"


def term_diff(original: str, revised: str, terms: list[str]) -> dict:
    missing = []
    for term in terms:
        n = len(re.findall(term_pattern(term), original, flags=re.IGNORECASE))
        if n:
            m = len(re.findall(term_pattern(term), revised, flags=re.IGNORECASE))
            if m < n:
                missing.append({"term": term, "original_count": n, "revised_count": m})
    return missing



def strip_stock_phrases(text: str, phrases: list[str]) -> str:
    out = text
    for phrase in phrases:
        out = re.sub(re.escape(phrase), " ", out, flags=re.IGNORECASE)
    return out


def negation_count(text: str, terms: list[str]) -> int:
    return sum(len(re.findall(term_pattern(term), text, flags=re.IGNORECASE)) for term in terms)


def find_terms(text: str, terms: list[str]) -> list[str]:
    return [term for term in terms if re.search(term_pattern(term), text, flags=re.IGNORECASE)]


def check_fidelity_rows(target: dict, edit: dict, minimum: int = 3) -> tuple[list[dict], list[str]]:
    rows = edit.get("fidelity") or []
    errors = []
    warnings = []
    if len(rows) < minimum:
        warnings.append(f"fidelity checklist has {len(rows)} rows; at least {minimum} protected points are expected")
    cleaned = []
    for i, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            errors.append(f"fidelity row {i} is not an object")
            continue
        point = str(row.get("point") or "").strip()
        original = str(row.get("original") or "").strip()
        revised = str(row.get("revised") or "").strip()
        status = str(row.get("status") or "").strip()
        if not point or not status:
            errors.append(f"fidelity row {i} lacks point or status")
        if status in ("preserved", "bounded", "needs_author_check"):
            if original and norm(original) not in norm(target.get("source_quote") or target.get("text") or ""):
                errors.append(f"fidelity row {i} original span not found verbatim: {original!r}")
            if revised and norm(revised) not in norm(edit.get("replacement", "")):
                errors.append(f"fidelity row {i} revised span not found verbatim: {revised!r}")
        elif status.startswith("deleted"):
            if original and norm(original) not in norm(target.get("source_quote") or target.get("text") or ""):
                errors.append(f"fidelity row {i} deleted span not found verbatim: {original!r}")
        cleaned.append({
            "point": point,
            "original": original,
            "revised": revised,
            "status": status,
            "note": str(row.get("note") or "").strip(),
        })
    return cleaned, errors + warnings


def automatic_checks(target: dict, edit: dict, cfg: dict, locked_spans: list[str], fidelity_rows: list[dict] | None = None, review_note: str = "") -> tuple[dict, list[str], list[str], list[str]]:
    original = strip_target_label((target.get("source_quote") or target.get("text") or ""), target["id"])
    replacement = str(edit.get("replacement") or "").strip()
    errors = []
    warnings = []
    explained = []
    checks = {}
    fidelity_rows = fidelity_rows or []

    def add_warning(message: str, is_explained: bool = False):
        (explained if is_explained else warnings).append(message)

    numbers = multiset_diff(original, replacement, NUMBER_RE)
    checks["numbers"] = numbers
    if numbers["missing"] or numbers["added"]:
        repeat_spans = [r.get("original", "") for r in fidelity_rows if str(r.get("status", "")).startswith("deleted (repeat)")]
        number_explained = (
            not numbers["added"]
            and bool(numbers["missing"])
            and all(any(num in span for span in repeat_spans) for num in numbers["missing"])
        )
        message = f"number difference missing={numbers['missing']} added={numbers['added']}"
        if numbers["added"]:
            errors.append(message)
        else:
            add_warning(message, number_explained)

    citations = {}
    for name, pattern in (
        ("bracket", BRACKET_CITATION_RE),
        ("author_year", AUTHOR_YEAR_RE),
        ("chinese_author_year", CN_AUTHOR_YEAR_RE),
    ):
        d = multiset_diff(original, replacement, pattern)
        if d["missing"] or d["added"]:
            citations[name] = d
    checks["citations"] = citations
    if citations:
        warnings.append(f"citation difference: {json.dumps(citations, ensure_ascii=False)}")

    codes = multiset_diff(original, replacement, CODE_RE)
    checks["codes"] = codes
    if codes["missing"] or codes["added"]:
        add_warning(f"code difference missing={codes['missing']} added={codes['added']}", bool(review_note) and not codes["added"])

    c = cfg.get("checks", {})
    status_missing = term_diff(original, replacement, c.get("status_terms", []))
    hedge_missing = term_diff(original, replacement, c.get("hedge_terms", []))
    original_for_negation = strip_stock_phrases(original, c.get("stock_phrases", []))
    revised_for_negation = strip_stock_phrases(replacement, c.get("stock_phrases", []))
    neg_original = negation_count(original_for_negation, c.get("negation_terms", []))
    neg_revised = negation_count(revised_for_negation, c.get("negation_terms", []))
    negation_missing = [] if neg_revised >= neg_original else [{
        "term": "negation total", "original_count": neg_original, "revised_count": neg_revised
    }]
    checks["status_terms_missing"] = status_missing
    checks["hedge_terms_missing"] = hedge_missing
    checks["negation_terms_missing"] = negation_missing
    stock_spans = [r.get("original", "") for r in fidelity_rows if str(r.get("status", "")).startswith("deleted (stock phrasing)")]
    for label, items in (("status", status_missing), ("hedge", hedge_missing), ("negation", negation_missing)):
        if items:
            term_explained = all(any(str(item["term"]).lower() in span.lower() for span in stock_spans) for item in items)
            if label == "negation":
                neg_in_stock = negation_count(" ".join(stock_spans), c.get("negation_terms", []))
                term_explained = neg_in_stock >= max(0, neg_original - neg_revised)
                if not term_explained and review_note:
                    term_explained = any(
                        "exception" in str(r.get("point", "")).lower() or "例外" in str(r.get("point", ""))
                        for r in fidelity_rows
                    )
            add_warning(f"{label} term count reduced: {items}", term_explained)

    stronger = find_terms(replacement, c.get("stronger_claim_terms", []))
    checks["stronger_claim_terms_added"] = stronger
    if stronger:
        add_warning(f"stronger claim wording present: {stronger}")

    stock = find_terms(replacement, c.get("stock_phrases", []))
    checks["stock_phrases_remaining"] = stock
    if stock:
        add_warning(f"stock phrasing remains: {stock}")

    lock_missing = [s for s in locked_spans if s in original and s not in replacement]
    checks["locked_spans_missing"] = lock_missing
    if lock_missing:
        errors.append(f"locked span missing from replacement: {lock_missing}")

    if LABEL_RE.search(replacement):
        add_warning("replacement still contains an E## target label")

    orig_lang = "zh" if cjk_ratio(original) >= 0.2 else "en"
    rev_lang = "zh" if cjk_ratio(replacement) >= 0.2 else "en"
    checks["language"] = {"original": orig_lang, "replacement": rev_lang}
    if orig_lang != rev_lang:
        add_warning(f"language changed from {orig_lang} to {rev_lang}")

    ratio = len(replacement) / max(1, len(original))
    checks["length_ratio"] = round(ratio, 3)
    if ratio > c.get("max_length_ratio", 1.35):
        add_warning(f"replacement is {ratio:.2f}x original length; check for retained padding", bool(review_note))

    pattern_code = str(edit.get("pattern_code") or "").strip()
    known_patterns = set(cfg.get("pattern_codes", []))
    checks["pattern_code"] = {
        "value": pattern_code,
        "known": (not pattern_code) or pattern_code in known_patterns,
    }
    checks["explained_warnings"] = explained
    checks["ok"] = not errors and not warnings
    return checks, errors, warnings, explained


def md_escape(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", "<br>")


def build_markdown(result: dict) -> str:
    lines = [
        f"# Faithful rewrite result — {result['case_id']}",
        "",
        f"Status: **{result['status']}**",
        "",
    ]
    for p in result["result"]["passages"]:
        lines.extend([
            f"## {p['id']}",
            "",
            f"- Location: {p['location']}",
            f"- Action: {p['action']}",
            f"- Issue: {p['issue_diagnosed']}",
            f"- Change: {p['change_made']}",
            "",
            "### Replacement",
            "",
            p["replacement"],
            "",
            "### Fidelity checklist",
            "",
            "| Point | Original | Revised | Status | Note |",
            "|---|---|---|---|---|",
        ])
        for row in p["fidelity_checklist"]:
            lines.append("| " + " | ".join(md_escape(row.get(k, "")) for k in ("point", "original", "revised", "status", "note")) + " |")
        if p.get("review_flag"):
            lines.extend(["", f"Review flag: {p['review_flag']}"])
        lines.append("")
    if result.get("uncertainties"):
        lines.extend(["## Uncertainties", ""])
        lines.extend(f"- {x}" for x in result["uncertainties"])
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--out", default="/app/output")
    ap.add_argument("--config", default=str(Path(__file__).resolve().parent.parent / "config.json"))
    args = ap.parse_args()
    work = Path(args.work)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = load(Path(args.config))
    targets_doc = load(work / "targets.json")
    edits = load(work / "edits.json")
    targets = targets_doc.get("targets", [])
    target_by_id = {t["id"]: t for t in targets}
    expected = set(target_by_id)
    actual = set(edits)
    global_errors = []
    global_warnings = list(targets_doc.get("extraction_warnings") or [])
    if expected - actual:
        global_errors.append(f"missing edits for targets: {sorted(expected - actual)}")
    if actual - expected:
        global_errors.append(f"edits contain out-of-scope IDs: {sorted(actual - expected)}")

    passages = []
    fidelity_table = []
    fidelity_summaries = []
    uncertainties = list(global_warnings)
    review_notes = []
    any_pending_review = False
    for target in targets:
        tid = target["id"]
        edit = edits.get(tid)
        if not isinstance(edit, dict):
            continue
        replacement = str(edit.get("replacement") or "").strip()
        kept = bool(edit.get("kept_unchanged"))
        if not replacement:
            global_errors.append(f"{tid}: empty replacement")
            continue
        if kept and replacement != strip_target_label((target.get("source_quote") or target.get("text") or ""), tid):
            global_errors.append(f"{tid}: kept_unchanged is true but replacement is not verbatim")
        rows, row_messages = check_fidelity_rows(target, edit, int(cfg.get("checks", {}).get("min_fidelity_rows", 3)))
        for msg in row_messages:
            (global_errors if "lacks" in msg or "not found" in msg or "not an object" in msg else global_warnings).append(f"{tid}: {msg}")
        review_note = str(edit.get("review_note") or "").strip()
        review_flag = str(edit.get("review_flag") or "").strip()
        checks, errors, warnings, explained = automatic_checks(
            target, edit, cfg, targets_doc.get("locked_spans", []), rows, review_note
        )
        for msg in errors:
            global_errors.append(f"{tid}: {msg}")
        for msg in warnings:
            global_warnings.append(f"{tid}: {msg}")
        for msg in explained:
            review_notes.append(f"{tid}: {msg}")
        if review_note:
            review_notes.append(f"{tid}: {review_note}")
        if review_flag:
            uncertainties.append(f"{tid}: {review_flag}")
        fidelity_summary = edit.get("fidelity_summary") or {}
        if not isinstance(fidelity_summary, dict):
            fidelity_summary = {}
        pending_review = bool(review_flag) or bool(fidelity_summary.get("pending_review"))
        any_pending_review = any_pending_review or pending_review
        if pending_review and not review_flag:
            uncertainties.append(f"{tid}: pending author review requested in fidelity_summary")
        summary_row = {
            "id": tid,
            "fact_preserved": fidelity_summary.get("fact_preserved"),
            "evidence_preserved": fidelity_summary.get("evidence_preserved"),
            "strength_preserved": fidelity_summary.get("strength_preserved"),
            "pending_review": pending_review,
        }
        passage = {
            "id": tid,
            "location": target.get("location", ""),
            "action": "kept_unchanged" if kept else "rewrite",
            "original": (target.get("source_quote") or target.get("text") or ""),
            "replacement": replacement,
            "pattern_code": str(edit.get("pattern_code") or "").strip(),
            "issue_diagnosed": str(edit.get("issue") or "").strip(),
            "change_made": str(edit.get("change") or "").strip(),
            "fidelity_checklist": rows,
            "fidelity_summary": summary_row,
            "automatic_checks": checks,
            "review_note": review_note,
            "review_flag": review_flag,
            "pending_review": pending_review,
        }
        passages.append(passage)
        for row in rows:
            fidelity_table.append({"id": tid, **row})
        fidelity_summaries.append(summary_row)

    if global_errors:
        status = "failed"
    elif not targets:
        status = "unable_to_determine"
        uncertainties.append("No numbered targets were available to rewrite.")
    elif len(passages) < len(targets) or global_warnings or any_pending_review:
        status = "partial"
    else:
        status = "success"

    result = {
        "case_id": targets_doc.get("case_id", ""),
        "result": {
            "scope": {
                "rule": "Only numbered target paragraphs may be replaced; unnumbered paragraphs are context only.",
                "target_ids": [t["id"] for t in targets],
                "delivered_ids": [p["id"] for p in passages],
                "case_specific_instruction": targets_doc.get("case_metadata", {}).get("case_specific_instruction", ""),
                "requirement_texts": [r.get("text", "") for r in targets_doc.get("requirements", [])],
                "locked_spans": targets_doc.get("locked_spans", []),
            },
            "passages": passages,
            "rewrites": [
                {
                    "id": p["id"],
                    "pattern_code": p["pattern_code"],
                    "original": p["original"],
                    "rewrite": p["replacement"],
                    "change_note": p["change_made"],
                    "fidelity": p["fidelity_checklist"],
                }
                for p in passages
            ],
            "fidelity_checklist": fidelity_table,
            "fidelity_checklist_by_target": fidelity_summaries,
            "fidelity_summary": fidelity_summaries,
            "fidelity_table": fidelity_table,
            "review_notes": review_notes,
            "replacements": [
                {"id": p["id"], "replacement": p["replacement"], "action": p["action"]}
                for p in passages
            ],
        },
        "evidence": [
            {
                "id": t["id"],
                "location": t.get("location", ""),
                "highlighted_spans": t.get("highlighted_spans", []),
                "commission": t.get("commission", ""),
                "source_quote": t.get("source_quote", ""),
                "previous_context": t.get("previous_context", ""),
                "next_context": t.get("next_context", ""),
            }
            for t in targets
        ],
        "status": status,
        "uncertainties": uncertainties + global_warnings + global_errors,
        "run_record": {
            "skill_version": cfg.get("skill_version", "unknown"),
            "stage": "build_and_check",
            "generated_at": now(),
            "python_version": platform.python_version(),
            "source": targets_doc.get("source", {}),
            "config": {
                "path": str(Path(args.config)),
                "sha256": __import__("hashlib").sha256(Path(args.config).read_bytes()).hexdigest(),
            },
            "steps": [
                "load extracted targets and edits.json",
                "validate target coverage and fidelity rows",
                "run lexical invariant checks",
                "write result.json and result.md",
            ],
            "model_and_sampling": "Provided by the host harness; not visible to this skill.",
            "summary": {
                "targets": len(targets),
                "delivered": len(passages),
                "errors": len(global_errors),
                "warnings": len(global_warnings),
                "explained_warnings": len(review_notes),
                "pending_review": any_pending_review,
            },
        },
    }
    write_json(out / "result.json", result)
    (out / "result.md").write_text(build_markdown(result), encoding="utf-8")
    print(f"status={status} targets={len(targets)} delivered={len(passages)} errors={len(global_errors)} warnings={len(global_warnings)}")
    for p in passages:
        mark = "OK" if p["automatic_checks"].get("ok") else "WARN"
        print(f"{mark} {p['id']} {p['action']} fidelity_rows={len(p['fidelity_checklist'])}")
    for msg in global_errors:
        print(f"ERROR {msg}")
    for msg in global_warnings:
        print(f"WARN {msg}")
    print(f"result_json={out / 'result.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

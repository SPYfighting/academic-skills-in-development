#!/usr/bin/env python3
"""Build and maintain C01/C02/C03 evidence-bound bilingual terminology ledgers.

The Agent supplies candidate concepts and semantic judgments after reading real
sources; source-only C02 keeps them in a separate curation.json. This deterministic standard-library program preserves those judgments,
applies explicit merges/revisions, writes the seven required ledgers plus a case
result, and runs fail-closed relational QA. It does not invent translations,
quotations, evidence, online retrieval, or quality/efficiency gains.
"""
from __future__ import annotations

import argparse
import copy
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from qa import compose_case, sha256, validate_case

SCRIPT_VERSION = "1.3.0"
SLUG = "evidence-bound-bilingual-terminology"
OUTPUT_FILES = ("terms.json", "pending.json", "sources.json", "evidence.json",
                "changes.json", "run-log.json", "summary.md")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique(values: list[Any]) -> list[Any]:
    result = []
    for value in values:
        if value not in result:
            result.append(value)
    return result


def active_term(candidate: dict[str, Any]) -> dict[str, Any]:
    term = {
        "term_id": candidate["term_id"], "zh": candidate["zh"], "en": candidate["en"],
        "subfield": candidate["subfield"], "definition": candidate["definition"],
        "usage_boundary": candidate["usage_boundary"], "aliases": candidate.get("aliases", []),
        "evidence_ids": candidate.get("evidence_ids", []), "collection_status": "collected",
        "review_status": candidate.get("review_status", "agent_semantically_reviewed"),
        "definition_basis": candidate.get("definition_basis", "source_backed_paraphrase"),
        "chinese_name_basis": candidate.get("chinese_name_basis", "curated_translation"),
        "origin": candidate.get("origin", "new_in_this_case"),
        "merged_term_ids": candidate.get("merged_term_ids", []),
    }
    # Add the explicit Chinese-name state only where it was actually reviewed;
    # legacy C01/C03 fixtures retain their historical output contract.
    if "chinese_name_status" in candidate:
        term["chinese_name_status"] = candidate["chinese_name_status"]
    return term


def pending_term(candidate: dict[str, Any]) -> dict[str, Any]:
    return {
        "term_id": candidate["term_id"], "candidate_zh": candidate.get("zh", ""),
        "candidate_en": candidate.get("en", ""), "subfield": candidate.get("subfield", ""),
        "reason": candidate.get("pending_reason", ""), "status": "pending",
        "source_status": candidate.get("source_status", "missing"),
        "evidence_ids": candidate.get("evidence_ids", []),
        "attempted_scope": candidate.get("attempted_scope", ""),
        "required_action": candidate.get("required_action", ""),
        "origin": candidate.get("origin", "new_in_this_case"),
    }


def summary_text(case: dict[str, Any], terms: list[dict[str, Any]], pending: list[dict[str, Any]],
                 sources: list[dict[str, Any]], evidence: list[dict[str, Any]], changes: list[dict[str, Any]],
                 raw: bool) -> str:
    lines = [
        f"# {case['case_id']} 运行摘要", "",
        f"- 模式：{case['mode']}（C01 旧表审核 / C02 新建 / C03 维护）",
        f"- 领域：{case['domain']['zh']} / {case['domain']['en']}",
        f"- 收录术语：{len(terms)}", f"- 待补证：{len(pending)}",
        f"- 独立来源：{len(sources)}", f"- 证据记录：{len(evidence)}",
        f"- 变化记录：{len(changes)}", "- 结构 QA：待运行", "",
        "## 实际范围", "",
        case["scope_note"], "",
        "本次复跑只读取公开 input.json 及（如有）单独保存的 Agent curation，不联网；C02 公开输入不含中英答案表。此前的在线检索与阅读范围在 sources.json 中逐条记录。摘要证据与正文证据分别标记，局部阅读不称为全文核验。", "",
        "## 收录条目", "",
    ]
    for term in terms:
        name_state = f"；中文名证据 {term['chinese_name_status']}" if term.get("chinese_name_status") else ""
        lines.append(f"- `{term['term_id']}`：{term['zh']} / {term['en']}{name_state}；证据 {', '.join(term['evidence_ids'])}。")
    if any(term.get("chinese_name_status") for term in terms):
        direct = sum(term.get("chinese_name_status") == "direct_chinese_usage" for term in terms)
        working = sum(term.get("chinese_name_status") == "working_translation" for term in terms)
        lines.extend(["", "## 中文等价名称证据", "",
                      f"逐项复核后，{direct} 项为 direct_chinese_usage，{working} 项为工作译名。直接用法要求完整规范中文名出现在实际读取并保存的中文短引中；新增中文名称证据不承担英文定义或边界的证明责任。",
                      "工作译名必须保留该标记与限制；不得为追求覆盖率改名或编造中文来源。"])
    lines.extend(["", "## 待补证与限制", ""])
    if pending:
        for item in pending:
            lines.append(f"- `{item['term_id']}`：{item['candidate_zh']} / {item['candidate_en']}；{item['source_status']}；{item['reason']}")
    else:
        lines.append("- 无待补证项；这不等于完成了领域全覆盖。")
    lines.extend([
        "- 中文规范名逐项区分 direct_chinese_usage 与工作译名；直接用法只证明中文名称，不自动证明定义、边界或译名偏好已获专家共识。",
        "- 本流程执行结构、关联、原文短引和记录守恒检查，不替代专家对定义和中英概念对应的语义审查。",
        "- 本次没有公平 A/B 对照，不声称质量、效率或稳定性增益。",
    ])
    if raw:
        activity = "维护" if case.get("mode") == "C03" else "建表"
        lines.extend(["", f"## 首次 Agent {activity}原始输出", "", f"这是首次实际运行 revision-free Agent {activity} curation 得到的未修订输出；运行时没有 revisions 或 revision-requests，也未使用 skip-revisions。随后复核另写维护修订请求，最终表及 changes.json 保存修订前后值。"])
    elif case.get("mode") in {"C02", "C03"} and case.get("revisions"):
        lines.extend(["", "## 修订链", "", f"{case.get('raw_output_path')} 是首次 Agent 运行的未修订输出；复核后形成的独立修订请求已绑定输入、curation 和 raw 文件哈希，本目录为应用这些请求后的结果。"])
    if case.get("mode") == "C03":
        lines.extend(["", "## 真实维护链边界", "", "C03 使用自建旧表与请求，但公开输入不再提供 outcome/merges/revisions。Agent 阅读旧表、来源和证据后独立形成 maintenance curation；首次 raw 之后才形成复核修订。脚本只落账，不代替 Agent 的语义维护决策。"])
    if case.get("change_requests"):
        lines.extend(["", "## 维护请求", ""])
        for request in case["change_requests"]:
            lines.append(f"- `{request['request_id']}`：{request['outcome']}")
    return "\n".join(lines) + "\n"


def build_documents(case: dict[str, Any]) -> dict[str, Any]:
    working = copy.deepcopy(case.get("candidates", []))
    sources = copy.deepcopy(case.get("sources", []))
    evidence = copy.deepcopy(case.get("evidence", []))
    changes: list[dict[str, Any]] = []
    by_id = {x["term_id"]: x for x in working}

    # compose_case has already appended these post-raw additions to the working
    # source/evidence collections. Record them without mutating frozen inputs.
    for source in case.get("source_additions", []):
        sid = source.get("source_id")
        if sum(x.get("source_id") == sid for x in sources) != 1:
            raise ValueError(f"source addition is absent or duplicated: {sid}")
        changes.append({"action": "add_source", "source_id": sid,
                        "new_value": {"doi": source.get("doi"), "title": source.get("title")},
                        "reason": "post-raw source-backed evidence augmentation"})
    for item in case.get("evidence_additions", []):
        eid = item.get("evidence_id")
        if sum(x.get("evidence_id") == eid for x in evidence) != 1:
            raise ValueError(f"evidence addition is absent or duplicated: {eid}")
        changes.append({"action": "add_evidence", "evidence_id": eid,
                        "new_value": {"term_ids": item.get("term_ids"), "source_id": item.get("source_id"),
                                      "supports": item.get("supports")},
                        "reason": "actually read source evidence recorded with quote/locator/read_scope"})

    for revision in case.get("evidence_revisions", []):
        target = next(x for x in evidence if x["evidence_id"] == revision["evidence_id"])
        fields = []
        for field, new_value in revision.get("set", {}).items():
            old_value = copy.deepcopy(target.get(field))
            if old_value != new_value:
                fields.append({"field": field, "old_value": old_value, "new_value": new_value})
                target[field] = copy.deepcopy(new_value)
        if fields:
            changes.append({"action": "revise_evidence", "evidence_id": revision["evidence_id"],
                            "fields": fields, "reason": revision["reason"],
                            "reviewer": revision.get("reviewer", "curating agent"),
                            "reviewed_at": revision.get("reviewed_at", case["frozen_on"])})

    for merge in case.get("merges", []):
        old_id, target_id = merge["old_term_id"], merge["target_term_id"]
        old, target = by_id[old_id], by_id[target_id]
        target["aliases"] = unique(target.get("aliases", []) + old.get("aliases", []) + [old.get("zh", ""), old.get("en", "")])
        target["evidence_ids"] = unique(target.get("evidence_ids", []) + old.get("evidence_ids", []))
        target["merged_term_ids"] = unique(target.get("merged_term_ids", []) + [old_id])
        changes.append({"action": "merge", "old_term_id": old_id, "target_term_id": target_id,
                        "old_value": {"zh": old.get("zh"), "en": old.get("en")},
                        "new_value": {"target_term_id": target_id, "aliases": target["aliases"]},
                        "reason": merge["reason"], "evidence_ids": merge.get("evidence_ids", target["evidence_ids"])})
        working.remove(old)
        del by_id[old_id]

    for merge in case.get("source_merges", []):
        old_id, target_id = merge["old_source_id"], merge["target_source_id"]
        old = next(x for x in sources if x["source_id"] == old_id)
        target = next(x for x in sources if x["source_id"] == target_id)
        target["entry_aliases"] = unique(target.get("entry_aliases", []) + old.get("entry_aliases", []) + [old.get("url", "")])
        target["merged_source_ids"] = unique(target.get("merged_source_ids", []) + [old_id])
        for item in evidence:
            if item.get("source_id") == old_id:
                item["source_id"] = target_id
                item["source_entrance_note"] = f"Originally indexed as {old_id}; canonicalized to {target_id}; not independent support."
        changes.append({"action": "merge_source", "old_source_id": old_id, "target_source_id": target_id,
                        "old_value": {"source_id": old_id, "url": old.get("url")},
                        "new_value": {"source_id": target_id, "entry_aliases": target["entry_aliases"]},
                        "reason": merge["reason"]})
        sources.remove(old)

    for revision in case.get("revisions", []):
        target = by_id[revision["term_id"]]
        fields = []
        for field, new_value in revision.get("set", {}).items():
            old_value = copy.deepcopy(target.get(field))
            if old_value != new_value:
                fields.append({"field": field, "old_value": old_value, "new_value": new_value})
                target[field] = copy.deepcopy(new_value)
        if fields:
            changes.append({"action": "revise", "revision_id": revision["revision_id"],
                            "term_id": revision["term_id"], "fields": fields,
                            "reason": revision["reason"], "reviewer": revision.get("reviewer", "curating agent"),
                            "reviewed_at": revision.get("reviewed_at", case["frozen_on"])})

    candidates_final = sorted(working, key=lambda x: x["term_id"])
    terms = [active_term(x) for x in candidates_final if x.get("status") == "collected"]
    pending = [pending_term(x) for x in candidates_final if x.get("status") == "pending"]
    sources = sorted(sources, key=lambda x: x["source_id"])
    evidence = sorted(evidence, key=lambda x: x["evidence_id"])
    final_ids = {x["term_id"] for x in terms + pending}
    merged_old = {x["old_term_id"] for x in case.get("merges", [])}
    for candidate in sorted(case.get("candidates", []), key=lambda x: x["term_id"]):
        tid = candidate["term_id"]
        if tid in merged_old:
            continue
        if tid not in final_ids:
            raise ValueError(f"unconserved candidate: {tid}")
        action = "retain_pending" if tid in {x["term_id"] for x in pending} else {"C01": "audit", "C03": "retain"}.get(case["mode"], "add")
        changes.insert(0, {"action": action, "term_id": tid,
                           "new_value": {"zh": candidate.get("zh"), "en": candidate.get("en"),
                                         "status": candidate.get("status")},
                           "reason": candidate.get("pending_reason", "candidate conserved in the curated output")})
    # Stable ordering by operation and IDs; input order never controls output order.
    changes.sort(key=lambda x: (x.get("action", ""), x.get("term_id") or x.get("old_term_id") or x.get("old_source_id") or "", x.get("revision_id", "")))
    for request in case.get("change_requests", []):
        changes.append({"action": "request_review", "request_id": request["request_id"],
                        "target_id": request.get("target_id"), "outcome": request["outcome"],
                        "reason": request["reason"], "evidence_ids": request.get("evidence_ids", [])})
    conservation = {
        "input_candidate_count": len(case.get("candidates", [])),
        "collected_count": len(terms), "pending_count": len(pending), "merged_away_count": len(merged_old),
        "accounted_count": len(terms) + len(pending) + len(merged_old),
        "input_source_record_count": len(case.get("sources", [])),
        "canonical_source_count": len(sources),
        "merged_source_entrance_count": len(case.get("source_merges", [])),
    }
    conservation["ok"] = (conservation["input_candidate_count"] == conservation["accounted_count"] and
                          conservation["input_source_record_count"] == len(sources) + conservation["merged_source_entrance_count"])
    common = {"schema_version": "1.0.0", "case_id": case["case_id"],
              "library_version": case["library_version"], "domain": case["domain"]}
    return {
        "terms.json": {**common, "terms": terms, "term_count": len(terms),
                       "status_note": "collected is the curator's collection state, not an external review verdict"},
        "pending.json": {**common, "pending": pending, "pending_count": len(pending)},
        "sources.json": {**common, "sources": sources, "source_count": len(sources),
                         "independent_work_count": len({x.get("doi", "").lower() for x in sources}),
                         "source_note": "Multiple entrances to one DOI are merged and are not independent evidence."},
        "evidence.json": {**common, "evidence": evidence, "evidence_count": len(evidence),
                          "evidence_note": "abstract_direct and full_text_direct identify the actually read material; definitions are source-backed paraphrases, not quotations."},
        "changes.json": {**common, "changes": changes, "change_count": len(changes),
                         "revision_policy": "applied" if case.get("revisions") else "none_declared_initial_build",
                         "conservation": conservation},
        "_terms": terms, "_pending": pending, "_sources": sources, "_evidence": evidence, "_changes": changes,
    }


def run(case_path: Path, output_dir: Path, curation_path: Path | None = None,
        revision_requests_path: Path | None = None) -> dict[str, Any]:
    started_wall = utc_now()
    started = time.monotonic()
    case = compose_case(case_path, curation_path, revision_requests_path)
    if case.get("mode") not in {"C01", "C02", "C03"}:
        raise ValueError("mode must be C01, C02, or C03")
    if case.get("mode") == "C02" and "candidates" not in case:
        raise ValueError("source-only C02 requires --curation produced by the Agent after reading the public materials")
    if case.get("mode") == "C03" and curation_path is None:
        raise ValueError("C03 requires --curation with independent post-reading maintenance decisions; the public input is request-only")
    docs = build_documents(case)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_log = {
        "schema_version": "1.0.0", "case_id": case["case_id"], "mode": case["mode"],
        "skill_slug": SLUG, "script_version": SCRIPT_VERSION, "library_version": case["library_version"],
        "input_sha256": sha256(case_path), "input_frozen_on": case["frozen_on"],
        "curation_sha256": sha256(curation_path) if curation_path is not None else None,
        "curation_role": ("independent Agent maintenance decisions after reading the request-only C03 input; no revisions" if case.get("mode") == "C03" and curation_path is not None else
                          "Agent semantic intermediate without revisions; not part of the source-only public input" if curation_path is not None else "case input already contains legacy/curation records"),
        "revision_requests_sha256": sha256(revision_requests_path) if revision_requests_path is not None else None,
        "run_stage": ("post_raw_revision_application" if revision_requests_path is not None else
                      "first_agent_maintenance_before_revision_review" if case.get("mode") == "C03" and case.get("raw_output_path") and not case.get("revisions") else
                      "first_agent_build_before_revision_review" if case.get("mode") == "C02" and case.get("raw_output_path") and not case.get("revisions") else
                      "self_contained_fixture_execution"),
        "command": " ".join([Path(sys.argv[0]).name] + sys.argv[1:]),
        "started_at": started_wall, "finished_at": utc_now(),
        "duration_seconds": round(time.monotonic() - started, 3),
        "python": platform.python_version(), "dependencies": "Python standard library only",
        "actual_tools": ["scripts/terminology.py", "scripts/qa.py"],
        "evidence_collection_tools": ["paper_search", "web_search", "web_fetch"],
        "network_access": "none during replay; embedded excerpts only",
        "revisions_applied": bool(case.get("revisions")),
        "raw_output_preserved": case.get("raw_output_path"),
        "limitations": ["Semantic judgments are preserved in the input/curation snapshots; the script does not perform autonomous literature discovery.",
                        "Pending candidates and partial source reading remain explicit."],
        "unfinished": [x["term_id"] for x in docs["_pending"]],
    }
    original_status = {x["term_id"]: x.get("status") for x in case.get("candidates", [])}
    resolved = [{"term_id": revision["term_id"], "revision_id": revision["revision_id"]}
                for revision in case.get("revisions", [])
                if original_status.get(revision["term_id"]) == "pending" and revision.get("set", {}).get("status") == "collected"]
    if resolved:
        run_log["pending_resolution"] = resolved
    if case.get("source_additions") or case.get("evidence_additions") or case.get("evidence_revisions"):
        run_log["evidence_augmentation"] = {
            "stage": "post_raw_hash_bound_evidence_augmentation",
            "source_additions": len(case.get("source_additions", [])),
            "evidence_additions": len(case.get("evidence_additions", [])),
            "evidence_revisions": len(case.get("evidence_revisions", [])),
            "evidence_summaries": ["work/中文证据摘要.md", "work/v4-检索摘要.md"],
            "note": "Online reading preceded this offline replay; additions carry only their explicitly declared name, context, definition and boundary support."
        }
        run_log["limitations"].append("Direct Chinese-name evidence verifies recorded wording only, not expert consensus or preferred-translation status.")
    if case.get("mode") == "C03":
        run_log["limitations"].append("C03 uses a self-created legacy table and requests; independent Agent decisions are in the external maintenance curation, while this script only applies and audits them.")
        run_log["maintenance_session"] = "work/agent-maintenance-session.md"
    docs["run-log.json"] = run_log
    is_first_raw = case.get("mode") in {"C02", "C03"} and bool(case.get("raw_output_path")) and not case.get("revisions")
    docs["summary.md"] = summary_text(case, docs["_terms"], docs["_pending"], docs["_sources"], docs["_evidence"], docs["_changes"], is_first_raw)
    for name in OUTPUT_FILES:
        if name.endswith(".json"):
            dump(output_dir / name, docs[name])
        else:
            (output_dir / name).write_text(docs[name], encoding="utf-8")
    result = {"case_id": case["case_id"], "status": "partial", "outputs": list(OUTPUT_FILES),
              "limitations": run_log["limitations"]}
    dump(output_dir / "result.json", result)
    report = validate_case(output_dir, case_path, curation_path, revision_requests_path)
    run_log["qa"] = {"ok": report["ok"], "error_count": report["error_count"], "warning_count": report["warning_count"]}
    run_log["finished_at"] = utc_now()
    run_log["duration_seconds"] = round(time.monotonic() - started, 3)
    dump(output_dir / "run-log.json", run_log)
    docs["summary.md"] = docs["summary.md"].replace("结构 QA：待运行", f"结构 QA：{report['error_count']} 错误；{report['warning_count']} 警告")
    (output_dir / "summary.md").write_text(docs["summary.md"], encoding="utf-8")
    result["qa"] = report
    result["status"] = "failed" if not report["ok"] else ("partial" if docs["_pending"] else "success")
    dump(output_dir / "result.json", result)
    final_report = validate_case(output_dir, case_path, curation_path, revision_requests_path)
    result["qa"] = final_report
    dump(output_dir / "result.json", result)
    return final_report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True, help="frozen public input.json")
    parser.add_argument("--curation", type=Path, help="separate revision-free Agent curation snapshot required to replay source-only C02 deterministically")
    parser.add_argument("--revision-requests", type=Path, help="separate revision requests created only after reviewing the first raw build")
    parser.add_argument("--output", type=Path, required=True, help="output directory")
    args = parser.parse_args()
    try:
        report = run(args.input, args.output, curation_path=args.curation,
                     revision_requests_path=args.revision_requests)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False))
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

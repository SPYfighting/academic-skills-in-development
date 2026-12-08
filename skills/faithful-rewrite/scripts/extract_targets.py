#!/usr/bin/env python3
"""Extract numbered rewrite targets from a case JSON and its Word manuscript.

Standard library only. The script always writes a contract-shaped result.json
placeholder before semantic drafting begins, so an interrupted run still leaves
an honest partial or unable_to_determine artifact.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import xml.etree.ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
TARGET_RE = re.compile(r"(?<![A-Za-z0-9])E\s*0*(\d{1,3})(?!\d)", re.IGNORECASE)
LABEL_RE = re.compile(r"^\s*(?:\[\s*E\s*0*(\d{1,3})\s*\]|【\s*E\s*0*(\d{1,3})\s*】|E\s*0*(\d{1,3})(?=\s|[:：、.．)）]))", re.IGNORECASE)
COMMENT_TARGET_RE = re.compile(r"^\s*(?:\[\s*E\s*0*(\d{1,3})\s*\]|【\s*E\s*0*(\d{1,3})\s*】|E\s*0*(\d{1,3})(?=\s|[:：、.．)）]))", re.IGNORECASE)
LOCK_RE = re.compile(r"锁定|原样保留|保持不变|keep\s+exact|verbatim|unchanged", re.IGNORECASE)
REQ_RE = re.compile(
    r"要求|范围|锁定|体裁|语言|不改|保留|编辑委托|scope|lock|language|genre|keep|unchanged|commission",
    re.IGNORECASE,
)


def qn(local: str) -> str:
    return f"{{{W}}}{local}"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def resolve_material(case_path: Path, case: dict, direct: str | None) -> Path | None:
    if direct:
        p = Path(direct).expanduser().resolve()
        return p if p.is_file() else None
    material = case.get("material") or {}
    candidates = []
    if material.get("path"):
        candidates.append(case_path.parent / material["path"])
    if material.get("filename"):
        candidates.extend([
            case_path.parent / "materials" / material["filename"],
            case_path.parent / material["filename"],
        ])
    candidates.append(case_path.parent / "input.docx")
    for p in candidates:
        if p.is_file():
            return p.resolve()
    docx_files = sorted(case_path.parent.rglob("*.docx"))
    if len(docx_files) == 1:
        return docx_files[0].resolve()
    return None


def run_text(run: ET.Element) -> str:
    parts = []
    for el in run.iter():
        if el.tag == qn("t"):
            parts.append(el.text or "")
        elif el.tag == qn("tab"):
            parts.append("\t")
        elif el.tag in (qn("br"), qn("cr")):
            parts.append("\n")
    return "".join(parts)


def para_text(p: ET.Element) -> str:
    """Visible paragraph text; include insertions, exclude deleted text."""
    parts = []

    def walk(el: ET.Element, deleted: bool = False):
        deleted = deleted or el.tag == qn("del")
        if el.tag == qn("del"):
            return
        if el.tag == qn("t") and not deleted:
            parts.append(el.text or "")
        elif el.tag == qn("tab") and not deleted:
            parts.append("\t")
        elif el.tag in (qn("br"), qn("cr")) and not deleted:
            parts.append("\n")
        for child in list(el):
            walk(child, deleted)

    walk(p)
    return "".join(parts).strip()


def comment_text(comment: ET.Element) -> str:
    return " ".join(t.text or "" for t in comment.iter(qn("t"))).strip()


def parse_comments(zf: zipfile.ZipFile) -> dict[str, dict]:
    if "word/comments.xml" not in zf.namelist():
        return {}
    root = ET.fromstring(zf.read("word/comments.xml"))
    out = {}
    for c in root.findall("w:comment", NS):
        cid = c.attrib.get(qn("id"))
        if cid is None:
            continue
        out[cid] = {
            "id": cid,
            "author": c.attrib.get(qn("author"), ""),
            "date": c.attrib.get(qn("date"), ""),
            "text": comment_text(c),
        }
    return out


def para_comment_ids(p: ET.Element) -> list[str]:
    ids = []
    for tag in ("commentRangeStart", "commentRangeEnd", "commentReference"):
        for el in p.iter(qn(tag)):
            cid = el.attrib.get(qn("id"))
            if cid is not None and cid not in ids:
                ids.append(cid)
    return ids


def highlighted_spans(p: ET.Element) -> list[str]:
    spans = []
    for run in p.iter(qn("r")):
        rpr = run.find("w:rPr", NS)
        marked = False
        if rpr is not None:
            h = rpr.find("w:highlight", NS)
            if h is not None:
                val = (h.attrib.get(qn("val")) or "").lower()
                marked = val not in ("", "none", "auto")
            shd = rpr.find("w:shd", NS)
            if shd is not None:
                fill = (shd.attrib.get(qn("fill")) or "").upper()
                marked = marked or fill in ("FFFF00", "FF0", "YELLOW")
        text = run_text(run)
        if marked and text.strip():
            spans.append(text.strip())
    return spans


def parent_map(root: ET.Element) -> dict[ET.Element, ET.Element]:
    return {child: parent for parent in root.iter() for child in list(parent)}


def inside_table(p: ET.Element, parents: dict[ET.Element, ET.Element]) -> bool:
    cur = parents.get(p)
    while cur is not None:
        if cur.tag == qn("tbl"):
            return True
        cur = parents.get(cur)
    return False


def parse_tables(root: ET.Element) -> list[list[list[str]]]:
    tables = []
    for tbl in root.iter(qn("tbl")):
        rows = []
        for tr in tbl.findall("w:tr", NS):
            cells = []
            for tc in tr.findall("w:tc", NS):
                cell_paras = [para_text(p) for p in tc.findall(".//w:p", NS)]
                cells.append("\n".join(x for x in cell_paras if x))
            rows.append(cells)
        tables.append(rows)
    return tables


def parse_notes(zf: zipfile.ZipFile, member: str) -> list[dict]:
    if member not in zf.namelist():
        return []
    root = ET.fromstring(zf.read(member))
    notes = []
    for note in root:
        nid = note.attrib.get(qn("id"))
        text = " ".join(para_text(p) for p in note.findall(".//w:p", NS)).strip()
        if text:
            notes.append({"id": nid, "text": text})
    return notes


def extract_locked_spans(case: dict, comments: dict[str, dict], requirement_paras: list[str]) -> list[str]:
    spans = []

    def add(value):
        if isinstance(value, str) and value.strip():
            s = value.strip()
            if s not in spans:
                spans.append(s)
        elif isinstance(value, list):
            for x in value:
                add(x)
        elif isinstance(value, dict):
            for x in value.values():
                add(x)

    for key in ("locked_spans", "locks", "keep_exact", "locked_text", "verbatim_spans"):
        if key in case:
            add(case[key])
    material = case.get("material") or {}
    for key in ("locked_spans", "locks", "keep_exact", "locked_text"):
        if key in material:
            add(material[key])

    texts = [c["text"] for c in comments.values()] + requirement_paras
    quote_re = re.compile(r"[“\"`]([^”\"`]{1,300})[”\"`]|[‘']([^’']{1,300})[’']")
    for text in texts:
        if not LOCK_RE.search(text):
            continue
        found = False
        for m in quote_re.finditer(text):
            add(m.group(1) or m.group(2))
            found = True
        if not found:
            for line in re.split(r"[\n；;]", text):
                if LOCK_RE.search(line) and ":" in line:
                    add(line.split(":", 1)[1].strip())
                elif LOCK_RE.search(line) and "：" in line:
                    add(line.split("：", 1)[1].strip())
    return spans



def read_optional_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return ""


def content_control_target_ids(p: ET.Element, parents: dict[ET.Element, ET.Element]) -> list[str]:
    ids = []
    cur = parents.get(p)
    while cur is not None:
        if cur.tag == qn("sdtPr"):
            for child in list(cur):
                if child.tag in (qn("tag"), qn("alias")):
                    val = child.attrib.get(qn("val"), "")
                    m = TARGET_RE.search(val)
                    if m:
                        tid = f"E{int(m.group(1)):02d}"
                        if tid not in ids:
                            ids.append(tid)
        cur = parents.get(cur)
    return ids


def strip_labels(text: str, target_id: str) -> str:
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


def skeleton(case_id: str, evidence: list[dict], status: str, uncertainties: list[str], source: dict, version: str = "1.3.0") -> dict:
    return {
        "case_id": case_id,
        "result": {
            "scope": {
                "rule": "Only numbered target paragraphs may be replaced; unnumbered paragraphs are context only.",
                "target_ids": [e.get("id") for e in evidence if e.get("id")],
            },
            "passages": [],
            "fidelity_table": [],
        },
        "evidence": evidence,
        "status": status,
        "uncertainties": uncertainties,
        "run_record": {
            "skill_version": version,
            "stage": "extraction",
            "generated_at": now(),
            "python_version": platform.python_version(),
            "source": source,
            "steps": ["resolve case and Word material", "extract targets and context", "write placeholder result"],
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="case JSON or a direct .docx path")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--out", default="/app/output")
    args = ap.parse_args()

    work = Path(args.work)
    out = Path(args.out)
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    input_path = Path(args.input).expanduser().resolve()
    try:
        cfg = load_json(Path(__file__).resolve().parent.parent / "config.json")
        skill_version = str(cfg.get("skill_version", "1.3.0"))
    except Exception:
        skill_version = "1.3.0"

    if input_path.suffix.lower() == ".docx":
        case = {"case_id": input_path.stem, "material": {"path": input_path.name, "filename": input_path.name}}
        case_path = input_path.parent / "case.json"
    else:
        case_path = input_path
        try:
            case = load_json(case_path)
        except Exception as exc:
            case = {"case_id": case_path.parent.name}
            err = f"Unable to read case JSON: {type(exc).__name__}: {exc}"
            write_json(out / "result.json", skeleton(case["case_id"], [], "unable_to_determine", [err], {"case_path": str(case_path)}, skill_version))
            print(err)
            return 0

    case_id = str(case.get("case_id") or case.get("id") or case_path.parent.name)
    task_md_candidates = [Path("/input/task.md"), case_path.parent / "task.md"]
    task_md_path = next((p for p in task_md_candidates if p.is_file()), None)
    task_md_text = read_optional_text(task_md_path) if task_md_path else ""
    common_paths = {}
    common_texts = {}
    for key in ("common_task", "common_output"):
        rel = case.get(key)
        if isinstance(rel, str) and rel.strip():
            cp = (case_path.parent / rel).resolve()
            common_paths[key] = str(cp)
            common_texts[key] = read_optional_text(cp)
    output_contract = case.get("output_contract") or {}
    material = case.get("material") or {}
    docx_path = resolve_material(case_path, case, str(input_path) if input_path.suffix.lower() == ".docx" else None)
    source = {
        "case_path": str(case_path),
        "material_declared": material,
        "resolved_material": str(docx_path) if docx_path else None,
        "task_md_path": str(task_md_path) if task_md_path else None,
        "common_paths": common_paths,
        "output_contract": output_contract,
    }
    if docx_path is None:
        msg = "Word material not found; no manuscript text was reconstructed from the case description."
        write_json(out / "result.json", skeleton(case_id, [], "unable_to_determine", [msg], source, skill_version))
        print(msg)
        return 0

    actual_sha = sha256(docx_path)
    source["sha256_actual"] = actual_sha
    source["sha256_declared"] = material.get("sha256")
    source["sha256_match"] = not material.get("sha256") or actual_sha == material["sha256"]
    uncertainties = []
    if not source["sha256_match"]:
        uncertainties.append(
            f"Word SHA-256 mismatch: declared {material.get('sha256')}, actual {actual_sha}."
        )

    try:
        with zipfile.ZipFile(docx_path) as zf:
            comments = parse_comments(zf)
            root = ET.fromstring(zf.read("word/document.xml"))
            parents = parent_map(root)
            paragraphs = []
            requirements = []
            evidence = []
            all_paras = list(root.iter(qn("p")))
            for idx, p in enumerate(all_paras, start=1):
                text = para_text(p)
                if not text:
                    continue
                cids = para_comment_ids(p)
                attached = [comments[cid] for cid in cids if cid in comments]
                ids = []
                m = LABEL_RE.search(text)
                if m:
                    tid = f"E{int(next(g for g in m.groups() if g)):02d}"
                    ids.append(tid)
                for c in attached:
                    m = COMMENT_TARGET_RE.search(c["text"])
                    if m:
                        tid = f"E{int(next(g for g in m.groups() if g)):02d}"
                        if tid not in ids:
                            ids.append(tid)
                for tid in content_control_target_ids(p, parents):
                    if tid not in ids:
                        ids.append(tid)
                rec = {
                    "paragraph_index": idx,
                    "text": text,
                    "comment_ids": cids,
                    "comments": attached,
                    "highlighted_spans": highlighted_spans(p),
                    "in_table": inside_table(p, parents),
                    "target_ids": ids,
                }
                paragraphs.append(rec)
                if REQ_RE.search(text) or any(REQ_RE.search(c["text"]) for c in attached):
                    requirements.append(rec)
                if ids:
                    commission = "\n".join(c["text"] for c in attached if c["text"].strip())
                    for tid in ids:
                        evidence.append({
                            "id": tid,
                            "location": f"paragraph {idx}" + (" (table)" if rec["in_table"] else ""),
                            "paragraph_index": idx,
                            "highlighted_spans": rec["highlighted_spans"],
                            "commission": commission,
                            "source_quote": text,
                            "previous_context": paragraphs[-2]["text"] if len(paragraphs) > 1 else "",
                            "next_context": "",
                            "comment_ids": cids,
                        })
            # Fill next context from the paragraph stream.
            for i, rec in enumerate(paragraphs):
                if rec["target_ids"]:
                    for ev in evidence:
                        if ev["paragraph_index"] == rec["paragraph_index"]:
                            ev["next_context"] = paragraphs[i + 1]["text"] if i + 1 < len(paragraphs) else ""
            tables = parse_tables(root)
            footnotes = parse_notes(zf, "word/footnotes.xml")
            endnotes = parse_notes(zf, "word/endnotes.xml")
    except Exception as exc:
        msg = f"Unable to parse Word material: {type(exc).__name__}: {exc}"
        write_json(out / "result.json", skeleton(case_id, [], "unable_to_determine", uncertainties + [msg], source, skill_version))
        print(msg)
        return 0

    fallback_candidates = []
    if not evidence:
        for rec in paragraphs:
            if rec["highlighted_spans"] or rec["comments"]:
                fallback_candidates.append({
                    "paragraph_index": rec["paragraph_index"],
                    "text": rec["text"],
                    "highlighted_spans": rec["highlighted_spans"],
                    "comments": rec["comments"],
                    "reason": "Highlighted or commented paragraph has no reliable E## identifier; manual inspection required.",
                })

    evidence.sort(key=lambda x: (x["paragraph_index"], x["id"]))
    target_ids = [e["id"] for e in evidence]
    duplicates = [k for k, v in Counter(target_ids).items() if v > 1]
    if duplicates:
        uncertainties.append(f"Duplicate target IDs found: {', '.join(duplicates)}; first occurrence retained.")
    seen = set()
    unique_evidence = []
    for ev in evidence:
        if ev["id"] not in seen:
            unique_evidence.append(ev)
            seen.add(ev["id"])
    evidence = unique_evidence

    locked_spans = extract_locked_spans(case, comments, [r["text"] for r in requirements])
    targets_doc = {
        "schema_version": "faithful-rewrite-targets/v1",
        "case_id": case_id,
        "source": source,
        "case_metadata": {k: v for k, v in case.items() if k != "material"},
        "task_md_text": task_md_text,
        "common_task_text": common_texts.get("common_task", ""),
        "common_output_text": common_texts.get("common_output", ""),
        "output_contract": output_contract,
        "requirements": requirements,
        "fallback_candidates": fallback_candidates,
        "locked_spans": locked_spans,
        "targets": evidence,
        "context": paragraphs,
        "comments": list(comments.values()),
        "tables": tables,
        "footnotes": footnotes,
        "endnotes": endnotes,
        "extraction_warnings": uncertainties,
    }
    write_json(work / "targets.json", targets_doc)
    template = {
        ev["id"]: {
            "replacement": "",
            "kept_unchanged": False,
            "pattern_code": "",
            "issue": "",
            "change": "",
            "fidelity": [],
            "fidelity_summary": {
                "fact_preserved": None,
                "evidence_preserved": None,
                "strength_preserved": None,
                "pending_review": False,
            },
            "review_note": "",
            "review_flag": "",
        }
        for ev in evidence
    }
    write_json(work / "edits.template.json", template)
    if not (work / "edits.json").exists():
        write_json(work / "edits.json", template)

    status = "partial" if evidence else "unable_to_determine"
    if not evidence:
        if fallback_candidates:
            uncertainties.append(
                f"No numbered E## targets were found; {len(fallback_candidates)} highlighted/commented fallback candidate(s) require manual inspection."
            )
        else:
            uncertainties.append("No numbered E## targets were found in paragraph text, comments or content-control tags.")
    result = skeleton(case_id, evidence, status, uncertainties, source, skill_version)
    result["run_record"]["steps"].append("write targets.json and edits template")
    write_json(out / "result.json", result)

    print(f"case_id={case_id}")
    print(f"material={docx_path}")
    print(f"sha256={actual_sha}")
    print(f"targets={len(evidence)}:{','.join(e['id'] for e in evidence)}")
    print(f"requirements={len(requirements)} locked_spans={len(locked_spans)}")
    if uncertainties:
        print("warnings=" + " | ".join(uncertainties))
    print(f"targets_json={work / 'targets.json'}")
    print(f"result_json={out / 'result.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

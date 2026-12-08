"""Conservative draft extraction from notes and tables.

This is a starting point, not an oracle. The agent must review every entity,
relation, and value against the actual source before rendering.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path


EN_PATTERNS = [
    (r"([^.;\n]{2,80}?)\s+(activates|induces|promotes|recruits|stimulates|upregulates|enhances|increases|stabilizes)\s+([^.;\n]{2,80})", "activation"),
    (r"([^.;\n]{2,80}?)\s+(inhibits|represses|suppresses|retains|blocks|downregulates|decreases|reduces|prevents|destabilizes)\s+([^.;\n]{2,80})", "inhibition"),
    (r"([^.;\n]{2,80}?)\s+(binds|interacts with|associates with|forms a complex with|colocalizes with)\s+([^.;\n]{2,80})", "binding"),
    (r"([^.;\n]{2,80}?)\s+(transports|translocates|moves)\s+([^.;\n]{2,80})", "transport"),
    (r"([^.;\n]{2,80}?)\s+(phosphorylates|modifies|cleaves|ubiquitinates|degrades)\s+([^.;\n]{2,80})", "modification"),
    (r"([^.;\n]{2,80}?)\s+(is required for|is necessary for|is sufficient for)\s+([^.;\n]{2,80})", "activation"),
]
ZH_PATTERN = re.compile(r"([\u4e00-\u9fffA-Za-z0-9κβ\- ]{2,40}?)(激活|促进|诱导|招募|增强|上调|抑制|阻断|减弱|下调|结合|转运|稳定|降解)([\u4e00-\u9fffA-Za-z0-9κβ\- ]{2,40})")
ZH_MAP = {"激活": "activation", "促进": "activation", "诱导": "activation", "招募": "activation",
          "增强": "activation", "上调": "activation",
          "抑制": "inhibition", "阻断": "inhibition", "减弱": "inhibition", "下调": "inhibition",
          "结合": "binding", "转运": "transport", "稳定": "activation", "降解": "inhibition"}


def _clean(label):
    s = re.sub(r"^\s*(the|a|an|that|which|we found that|these data show that|结果表明|研究发现)\s+", "", str(label), flags=re.I)
    s = re.sub(r"\s+", " ", s).strip(" ,;:.，。；：")
    # Drop common trailing location phrases that are not part of the entity name.
    s = re.sub(r"\s+(in|on|at|within|inside|outside)\s+the\s+[A-Za-z0-9 κβ\-]+$", "", s, flags=re.I)
    if len(s) < 2 or len(s) > 40:
        return ""
    if re.search(r"\b(activates|inhibits|binds|transports|phosphorylates)\b", s, re.I):
        return ""
    return s


def _type(label):
    low = label.lower()
    if any(k in low for k in ("lps", "ligand", "stimulus", "配体", "刺激")):
        return "stimulus"
    if any(k in low for k in ("receptor", "tlr", "受体")):
        return "receptor"
    if any(k in low for k in ("gene", "mrna", "tnf", "il-", "基因")):
        return "gene"
    if any(k in low for k in ("cell", "细胞")):
        return "cell"
    return "protein"


def _sentences(text):
    parts = re.split(r"(?<=[.!?。！？])\s+|\n+", text)
    return [p.strip() for p in parts if p.strip()]


def extract_from_text(text, source_name, locator_prefix=""):
    entities, relations, evidence = [], [], []
    by_label = {}
    for idx, sent in enumerate(_sentences(text), 1):
        ev_id = "EV%d" % (len(evidence) + 1)
        matched = False
        for pattern, rel_type in EN_PATTERNS:
            m = re.search(pattern, sent, re.I)
            if m:
                subj, verb, obj = _clean(m.group(1)), m.group(2), _clean(m.group(3))
                if subj and obj and subj.lower() != obj.lower():
                    matched = True
                    for label in (subj, obj):
                        key = label.lower()
                        if key not in by_label:
                            by_label[key] = "E%d" % (len(entities) + 1)
                            entities.append({"id": by_label[key], "label": label, "type": _type(label),
                                             "panel": "A", "evidence": []})
                        ent = next(e for e in entities if e["id"] == by_label[key])
                        if ev_id not in ent["evidence"]:
                            ent["evidence"].append(ev_id)
                    relations.append({"id": "R%d" % (len(relations) + 1),
                                      "source": by_label[subj.lower()], "target": by_label[obj.lower()],
                                      "type": rel_type, "label": verb.lower(), "evidence": [ev_id]})
                    break
        if not matched:
            m = ZH_PATTERN.search(sent)
            if m:
                subj, verb, obj = _clean(m.group(1)), m.group(2), _clean(m.group(3))
                if subj and obj and subj != obj:
                    matched = True
                    for label in (subj, obj):
                        key = label.lower()
                        if key not in by_label:
                            by_label[key] = "E%d" % (len(entities) + 1)
                            entities.append({"id": by_label[key], "label": label, "type": _type(label),
                                             "panel": "A", "evidence": []})
                        ent = next(e for e in entities if e["id"] == by_label[key])
                        if ev_id not in ent["evidence"]:
                            ent["evidence"].append(ev_id)
                    relations.append({"id": "R%d" % (len(relations) + 1),
                                      "source": by_label[subj.lower()], "target": by_label[obj.lower()],
                                      "type": ZH_MAP[verb], "label": verb, "evidence": [ev_id]})
        if matched:
            locator = ("%s, sentence %d" % (locator_prefix, idx)) if locator_prefix else ("sentence %d" % idx)
            evidence.append({"id": ev_id, "source": source_name, "locator": locator, "quote": sent[:300]})
    return entities, relations, evidence


def _norm_header(text):
    text = re.sub(r"[\(\[].*?[\)\]]", "", str(text or ""))
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def _error_base(text):
    m = re.match(r"^(.*?)[\s_-]*(sd|sem|se|err|error|stdev|std)$", str(text or "").strip(), re.I)
    return m.group(1).strip() if m else None


def extract_rows(rows, source_name):
    if len(rows) < 2:
        return None, None
    header = [str(x).strip() if x is not None else "" for x in rows[0]]
    body = [r for r in rows[1:] if any(str(c).strip() for c in r if c is not None)]
    if len(header) < 2 or not body:
        return None, None
    categories = [str(r[0]).strip() if r[0] is not None else "" for r in body]

    def numeric(col):
        vals, ok = [], 0
        for r in body:
            if col >= len(r) or r[col] is None:
                vals.append(None); continue
            raw = str(r[col]).strip().replace(",", "").replace("%", "")
            try:
                vals.append(float(raw)); ok += 1
            except ValueError:
                vals.append(None)
        return vals if ok >= max(2, len(body) // 2) else None

    # Separate data columns from error columns such as WT_sd / KO_SEM.
    error_cols = {}
    for col in range(1, len(header)):
        base = _error_base(header[col])
        if base:
            vals = numeric(col)
            if vals is not None:
                error_cols[col] = (base, vals)
    series = []
    used_error_cols = set()
    for col in range(1, len(header)):
        if col in error_cols:
            continue
        vals = numeric(col)
        if vals is None:
            continue
        err_vals = None
        base_key = _norm_header(header[col])
        for ecol, (base, evals) in error_cols.items():
            if ecol in used_error_cols:
                continue
            if _norm_header(base) == base_key:
                err_vals = evals
                used_error_cols.add(ecol)
                break
        item = {"label": header[col] or "series %d" % col, "values": vals}
        if err_vals is not None:
            item["errors"] = err_vals
        series.append(item)
    # If one unpaired error column remains and one series exists, attach it.
    if len(series) == 1:
        for ecol, (base, evals) in error_cols.items():
            if ecol not in used_error_cols:
                series[0]["errors"] = evals
                used_error_cols.add(ecol)
                break
    if not series:
        return None, None
    chart = "bar" if len(categories) <= 6 else "line"
    y_label = series[0]["label"]
    for col in range(1, len(header)):
        m = re.search(r"[\(\[](.+?)[\)\]]", header[col])
        if m:
            y_label = m.group(1).strip()
            break
    data = {"id": "D1", "panel": "B", "chart": chart,
            "title": "", "x_label": header[0], "y_label": y_label,
            "categories": categories, "series": series, "evidence": ["EV1"]}
    ev = {"id": "EV1", "source": Path(source_name).name, "locator": "rows 2-%d" % len(rows),
          "quote": "columns: " + ", ".join(header)}
    return data, ev


def extract_table(path):
    suffix = Path(path).suffix.lower()
    rows = []
    if suffix in (".csv", ".tsv"):
        with open(str(path), newline="", encoding="utf-8-sig", errors="replace") as fh:
            rows = list(csv.reader(fh))
    elif suffix == ".xlsx":
        try:
            import openpyxl
            wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
            ws = wb.active
            rows = [list(r) for r in ws.iter_rows(values_only=True)]
            wb.close()
        except Exception:
            return None, None
    else:
        return None, None
    return extract_rows(rows, Path(path).name)


def build(profile):
    entities, relations, evidence = [], [], []
    for f in profile.get("files", []):
        suffix = f.get("suffix")
        preview = f.get("preview")
        page_chunks = []
        if suffix in (".md", ".txt") and isinstance(preview, str):
            page_chunks = [("", preview)]
        elif suffix == ".pdf" and isinstance(preview, dict):
            page_chunks = [("p.%d" % p.get("page", i + 1), p.get("text", ""))
                           for i, p in enumerate(preview.get("pages", []))]
        if page_chunks:
            e, r, ev = [], [], []
            for prefix, chunk in page_chunks:
                ce, cr, cev = extract_from_text(chunk, Path(f["path"]).name, prefix)
                e.extend(ce); r.extend(cr); ev.extend(cev)
            # Keep IDs unique across files.
            offset = len(entities)
            for item in e:
                item["id"] = "E%d" % (offset + int(item["id"][1:]))
            for item in r:
                item["source"] = "E%d" % (offset + int(item["source"][1:]))
                item["target"] = "E%d" % (offset + int(item["target"][1:]))
                item["id"] = "R%d" % (len(relations) + 1)
            ev_offset = len(evidence)
            for item in ev:
                old = item["id"]; item["id"] = "EV%d" % (ev_offset + int(old[2:]))
                for rel in r:
                    rel["evidence"] = [item["id"] if x == old else x for x in rel["evidence"]]
                for ent in e:
                    ent["evidence"] = [item["id"] if x == old else x for x in ent["evidence"]]
            entities.extend(e); relations.extend(r); evidence.extend(ev)
    # Merge duplicate entity labels across files and remap relation endpoints.
    global_by_label = {}
    remap = {}
    merged = []
    for ent in entities:
        key = ent["label"].strip().lower()
        if key in global_by_label:
            target = global_by_label[key]
            for ev in ent.get("evidence", []):
                if ev not in target["evidence"]:
                    target["evidence"].append(ev)
            remap[ent["id"]] = target["id"]
        else:
            new_id = "E%d" % (len(merged) + 1)
            remap[ent["id"]] = new_id
            ent["id"] = new_id
            merged.append(ent)
            global_by_label[key] = ent
    for rel in relations:
        rel["source"] = remap.get(rel["source"], rel["source"])
        rel["target"] = remap.get(rel["target"], rel["target"])
    entities = [e for e in merged]

    data_items = []
    for f in profile.get("files", []):
        if f.get("suffix") == ".csv":
            data, data_ev = extract_table(f["abs"])
            if data:
                data_ev["id"] = "EV%d" % (len(evidence) + 1)
                data["evidence"] = [data_ev["id"]]
                data["id"] = "D%d" % (len(data_items) + 1)
                data["panel"] = chr(66 + len(data_items)) if len(data_items) < 24 else "B"
                evidence.append(data_ev)
                data_items.append(data)
    task_hint = str(profile.get("task_md_preview") or "").lower()
    for item in data_items:
        if "scatter" in task_hint or "散点" in task_hint:
            item["chart"] = "scatter"
        elif "line" in task_hint or "折线" in task_hint:
            item["chart"] = "line"
        elif "bar" in task_hint or "柱状" in task_hint:
            item["chart"] = "bar"
    scale_bars = []
    task_text = str(profile.get("task_md_preview") or "")
    patterns = [
        r"scale\s*bar[^0-9]*([0-9.]+)\s*(μm|um|nm|mm)",
        r"([0-9.]+)\s*(μm|um|nm|mm)\s*(?:scale\s*bar|比例尺)",
        r"比例尺[^0-9]*([0-9.]+)\s*(μm|um|nm|mm)",
    ]
    m = None
    for pat in patterns:
        m = re.search(pat, task_text, re.I)
        if m:
            break
    if m:
        unit = "μm" if m.group(2).lower() == "um" else m.group(2)
        scale_bars.append({"id": "SB1", "panel": "A", "length": float(m.group(1)), "unit": unit,
                           "label": "%s %s" % (m.group(1), unit), "pixel_length": 70})
    panels = [{"id": "A", "title": ""}] if entities else []
    if not entities:
        for i, item in enumerate(data_items):
            item["panel"] = chr(65 + i) if i < 26 else "A"
            panels.append({"id": item["panel"], "title": ""})
    else:
        for item in data_items:
            if item["panel"] not in [p["id"] for p in panels]:
                panels.append({"id": item["panel"], "title": ""})
    spec = {
        "case_id": profile.get("case_id"),
        "title": "",
        "task_type": profile.get("task_type") or "editable_relationship_schematic",
        "panels": panels,
        "entities": entities,
        "relations": relations,
        "groups": [],
        "data": data_items,
        "scale_bars": scale_bars,
        "evidence": evidence,
        "uncertainties": ["Auto-generated draft from notes/tables; review every entity, relation, and value against the source before rendering."],
    }
    return spec

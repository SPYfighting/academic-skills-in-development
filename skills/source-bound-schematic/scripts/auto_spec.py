"""Conservative draft extraction from notes and tables.

This is a starting point, not an oracle. The agent must review every entity,
relation, and value against the actual source before rendering.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path


EN_PATTERNS = [
    (r"([^.;\n]{2,80}?)\s+(activates|induces|promotes|recruits|stimulates|upregulates)\s+([^.;\n]{2,80})", "activation"),
    (r"([^.;\n]{2,80}?)\s+(inhibits|represses|suppresses|retains|blocks|downregulates)\s+([^.;\n]{2,80})", "inhibition"),
    (r"([^.;\n]{2,80}?)\s+(binds|interacts with|associates with)\s+([^.;\n]{2,80})", "binding"),
    (r"([^.;\n]{2,80}?)\s+(transports|translocates)\s+([^.;\n]{2,80})", "transport"),
    (r"([^.;\n]{2,80}?)\s+(phosphorylates|modifies|cleaves)\s+([^.;\n]{2,80})", "modification"),
]
ZH_PATTERN = re.compile(r"([\u4e00-\u9fffA-Za-z0-9κβ\- ]{2,40}?)(激活|促进|诱导|招募|抑制|阻断|结合|转运)([\u4e00-\u9fffA-Za-z0-9κβ\- ]{2,40})")
ZH_MAP = {"激活": "activation", "促进": "activation", "诱导": "activation", "招募": "activation",
          "抑制": "inhibition", "阻断": "inhibition", "结合": "binding", "转运": "transport"}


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


def extract_from_text(text, source_name):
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
            evidence.append({"id": ev_id, "source": source_name, "locator": "sentence %d" % idx, "quote": sent[:300]})
    return entities, relations, evidence


def extract_table(path):
    with open(str(path), newline="", encoding="utf-8-sig", errors="replace") as fh:
        rows = list(csv.reader(fh))
    if len(rows) < 2:
        return None, None
    header = rows[0]
    body = [r for r in rows[1:] if any(c.strip() for c in r)]
    if len(header) < 2 or not body:
        return None, None
    categories = [r[0].strip() for r in body]
    series = []
    for col in range(1, len(header)):
        vals = []
        ok = 0
        for r in body:
            if col >= len(r):
                vals.append(None); continue
            raw = r[col].strip().replace(",", "").replace("%", "")
            try:
                vals.append(float(raw)); ok += 1
            except ValueError:
                vals.append(None)
        if ok >= max(2, len(body) // 2):
            series.append({"label": header[col].strip() or "series %d" % col, "values": vals})
    if not series:
        return None, None
    chart = "bar" if len(categories) <= 6 else "line"
    data = {"id": "D1", "panel": "B", "chart": chart,
            "title": "", "x_label": header[0].strip(), "y_label": series[0]["label"],
            "categories": categories, "series": series,
            "evidence": ["EV%d" % 1]}
    ev = {"id": "EV1", "source": Path(path).name, "locator": "rows 2-%d" % len(rows),
          "quote": "columns: " + ", ".join(header)}
    return data, ev


def build(profile):
    entities, relations, evidence = [], [], []
    for f in profile.get("files", []):
        suffix = f.get("suffix")
        preview = f.get("preview")
        if suffix in (".md", ".txt", ".pdf") and isinstance(preview, str):
            e, r, ev = extract_from_text(preview, Path(f["path"]).name)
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

    data, data_ev = None, None
    for f in profile.get("files", []):
        if f.get("suffix") == ".csv":
            data, data_ev = extract_table(f["abs"])
            if data:
                break
    if data:
        # Re-number the data evidence ID and attach it to the data item.
        data_ev["id"] = "EV%d" % (len(evidence) + 1)
        data["evidence"] = [data_ev["id"]]
        evidence.append(data_ev)
    panels = [{"id": "A", "title": ""}]
    if data:
        panels.append({"id": "B", "title": ""})
    spec = {
        "case_id": profile.get("case_id"),
        "title": "",
        "task_type": profile.get("task_type") or "editable_relationship_schematic",
        "panels": panels,
        "entities": entities,
        "relations": relations,
        "groups": [],
        "data": [data] if data else [],
        "evidence": evidence,
        "uncertainties": ["Auto-generated draft from notes/tables; review every entity, relation, and value against the source before rendering."],
    }
    return spec

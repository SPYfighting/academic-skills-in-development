#!/usr/bin/env python3
"""Compile task text and data dictionary into a review-required analysis draft."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(path))


def parse_markdown_dictionary(text, source):
    rows = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if "|" not in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        lower = [c.lower() for c in cells]
        if not any(any(k in c for k in ("field", "column", "variable", "name", "字段", "变量")) for c in lower):
            continue
        headers = lower
        for raw in lines[i + 2:i + 80]:
            if "|" not in raw:
                if rows:
                    break
                continue
            vals = [c.strip() for c in raw.strip().strip("|").split("|")]
            if len(vals) < 2 or all(set(v) <= set("-: ") for v in vals):
                continue
            row = {"source": source}
            for h, v in zip(headers, vals):
                if "type" in h or "类型" in h: row["type"] = v
                elif "unit" in h or "单位" in h: row["unit"] = v
                elif "description" in h or "meaning" in h or "说明" in h or "含义" in h: row["description"] = v
                elif "key" in h or "主键" in h: row["key_role"] = v
                else: row.setdefault("name", v)
            if row.get("name"):
                rows.append(row)
    return rows


def extract_dictionary(profile):
    records = []
    for f in profile.get("files", []):
        if f.get("kind") != "text":
            continue
        text = str(f.get("preview") or "")
        records.extend(parse_markdown_dictionary(text, f.get("path")))
    case = profile.get("case") or {}
    def walk(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                here = path + "/" + str(k)
                if str(k).lower() in {"fields", "columns", "variables", "schema", "data_dictionary"}:
                    if isinstance(v, dict):
                        for name, spec in v.items():
                            row = {"name": name, "source": "case.json" + here}
                            if isinstance(spec, dict):
                                for key in ("type", "unit", "description", "key", "role", "allowed_values"):
                                    if key in spec: row[key] = spec[key]
                            records.append(row)
                    elif isinstance(v, list):
                        for spec in v:
                            if isinstance(spec, dict):
                                name = spec.get("name") or spec.get("field") or spec.get("column")
                                if name:
                                    records.append({**spec, "name": name, "source": "case.json" + here})
                walk(v, here)
        elif isinstance(obj, list):
            for i, v in enumerate(obj): walk(v, path + "/" + str(i))
    walk(case)
    unique = {}
    for row in records:
        unique[str(row.get("name"))] = row
    return list(unique.values())


def map_requirement(text, analyses):
    low = text.lower()
    mapped = []
    for a in analyses:
        typ = a.get("type")
        if typ == "group_compare" and any(w in low for w in ("compare", "difference", "group", "比较", "差异", "组间")):
            mapped.append(a.get("id"))
        elif typ == "correlation" and any(w in low for w in ("correl", "association", "相关", "关联")):
            mapped.append(a.get("id"))
        elif typ == "regression" and any(w in low for w in ("regress", "predict", "model", "回归", "预测", "模型")):
            mapped.append(a.get("id"))
        elif typ == "descriptive" and any(w in low for w in ("describe", "summary", "mean", "median", "描述", "汇总", "统计")):
            mapped.append(a.get("id"))
    return mapped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--work", required=True)
    args = ap.parse_args()
    work = Path(args.work).resolve()
    subprocess.run([sys.executable, str(Path(__file__).with_name("draft_plan.py")),
                    "--input", args.input, "--work", args.work], check=True)
    profile = read_json(work / "case_profile.json")
    draft = read_json(work / "analysis_plan.draft.json")
    dictionary = extract_dictionary(profile)
    write_json(work / "data_dictionary.json", {"fields": dictionary, "field_count": len(dictionary)})
    field_mapping = {}
    for f in dictionary:
        name = str(f.get("name"))
        field_mapping[name] = {k: v for k, v in f.items() if k not in ("name", "source")}
    write_json(work / "field_mapping.json", field_mapping)

    analyses = draft.get("analyses") or []
    for a in analyses:
        if a.get("type") == "group_compare":
            a["pairwise"] = True
    draft.setdefault("report", {})["answer"] = "WRITE_A_DIRECT_2_TO_5_SENTENCE_ANSWER_FROM_THE_ACTUAL_RESULTS"
    requirements = []
    for i, text in enumerate(draft.get("suggested_requirements") or []):
        requirements.append({"id": f"R{i+1}", "requirement": text,
                             "evidence": map_requirement(text, analyses), "source": "task.md"})
    for key in draft.get("contract_paths") or []:
        requirements.append({"id": f"C{len(requirements)+1}", "requirement": f"Fill output contract field {key}",
                             "evidence": [key], "source": "output_contract"})
    draft["requirements"] = requirements
    draft["draft_metadata"]["compiler"] = "compile_task.py"
    draft["draft_metadata"]["data_dictionary_fields"] = len(dictionary)
    draft["draft_metadata"]["answer_required"] = True
    write_json(work / "requirements.json", {"requirements": requirements})
    write_json(work / "analysis_plan.draft.json", draft)
    print(json.dumps({"status": "compiled", "requirements": len(requirements),
                      "dictionary_fields": len(dictionary), "review_required": True}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

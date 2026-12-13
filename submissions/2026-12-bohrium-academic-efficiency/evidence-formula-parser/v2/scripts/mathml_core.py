"""Deterministic MathML discovery and presentation-to-LaTeX conversion."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path


class MathMLWarning(ValueError):
    pass


def local_name(tag):
    return tag.rsplit("}", 1)[-1]


def element_text(element):
    return "".join(element.itertext()).strip()


def _children(element):
    return [child for child in list(element) if local_name(child.tag) != "annotation-xml"]


def to_latex(element):
    tag = local_name(element.tag)
    children = _children(element)
    if tag in ("mi", "mn", "mtext", "ms"):
        text = element_text(element)
        if tag == "mtext":
            return r"\text{%s}" % text
        return text
    if tag == "mo":
        text = element_text(element)
        return text
    if tag in ("mrow", "math"):
        return "".join(to_latex(child) for child in children)
    if tag == "semantics":
        if not children:
            return ""
        return to_latex(children[0])
    if tag == "mfrac":
        if len(children) != 2:
            raise MathMLWarning("mfrac requires two children")
        return r"\frac{%s}{%s}" % (to_latex(children[0]), to_latex(children[1]))
    if tag in ("msub", "msup", "msubsup"):
        needed = {"msub": 2, "msup": 2, "msubsup": 3}[tag]
        if len(children) != needed:
            raise MathMLWarning("%s requires %d children" % (tag, needed))
        base = to_latex(children[0])
        if tag == "msub":
            return "%s_{%s}" % (base, to_latex(children[1]))
        if tag == "msup":
            return "%s^{%s}" % (base, to_latex(children[1]))
        return "%s_{%s}^{%s}" % (base, to_latex(children[1]), to_latex(children[2]))
    if tag in ("munder", "mover", "munderover"):
        needed = 3 if tag == "munderover" else 2
        if len(children) != needed:
            raise MathMLWarning("%s requires %d children" % (tag, needed))
        base = to_latex(children[0])
        if tag == "munder":
            return r"\underset{%s}{%s}" % (to_latex(children[1]), base)
        if tag == "mover":
            return r"\overset{%s}{%s}" % (to_latex(children[1]), base)
        return r"\underset{%s}{\overset{%s}{%s}}" % (to_latex(children[2]), to_latex(children[1]), base)
    if tag == "msqrt":
        return r"\sqrt{%s}" % "".join(to_latex(child) for child in children)
    if tag == "mroot":
        if len(children) != 2:
            raise MathMLWarning("mroot requires two children")
        return r"\sqrt[%s]{%s}" % (to_latex(children[1]), to_latex(children[0]))
    if tag == "mtable":
        rows = []
        for child in children:
            if local_name(child.tag) != "mtr":
                continue
            cells = [to_latex(cell) for cell in _children(child) if local_name(cell.tag) == "mtd"]
            rows.append(" & ".join(cells))
        return r"\begin{matrix}" + r"\\".join(rows) + r"\end{matrix}"
    if tag == "mtr":
        return " & ".join(to_latex(child) for child in children)
    if tag == "mtd":
        return "".join(to_latex(child) for child in children)
    if tag == "mfenced":
        inner = "".join(to_latex(child) for child in children)
        return element.get("open", "(") + inner + element.get("close", ")")
    if tag == "mspace":
        return r"\;"
    if tag == "mphantom":
        return r"\phantom{%s}" % "".join(to_latex(child) for child in children)
    if tag in ("menclose", "mpadded", "mstyle", "merror"):
        return "".join(to_latex(child) for child in children)
    # Preserve unknown constructs as structured warnings rather than silently dropping them.
    raise MathMLWarning("unsupported MathML tag: %s" % tag)


def to_structure(element):
    tag = local_name(element.tag)
    node = {"tag": tag, "attributes": dict(element.attrib)}
    children = _children(element)
    if tag in ("mi", "mn", "mtext", "ms", "mo"):
        node["text"] = element_text(element)
    elif children:
        node["children"] = [to_structure(child) for child in children]
    return node


def formula_number(math_element):
    for key in ("id", "data-id", "aria-label", "alttext"):
        value = math_element.get(key)
        if value:
            return value
    parent = None
    return ""


def find_formulas(xml_path):
    path = Path(xml_path)
    tree = ET.parse(path)
    root = tree.getroot()
    formulas = []
    for index, element in enumerate(root.iter(), 1):
        if local_name(element.tag) != "math":
            continue
        source_id = formula_number(element)
        item = {
            "source": path.name,
            "source_id": source_id,
            "latex": None,
            "structure": to_structure(element),
            "reading_type": "direct_from_mathml",
            "status": "parsed",
        }
        try:
            item["latex"] = to_latex(element)
        except Exception as exc:
            item["status"] = "unsupported"
            item["warning"] = str(exc)
        item["fallback_id"] = "formula-%03d" % index
        formulas.append(item)
    return formulas


def discover_mathml(input_dir):
    input_dir = Path(input_dir)
    formulas = []
    files = []
    warnings = []
    for path in sorted(input_dir.rglob("*.xml")):
        rel = path.relative_to(input_dir).as_posix()
        files.append(rel)
        try:
            found = find_formulas(path)
            for formula in found:
                formula["source"] = rel
            formulas.extend(found)
        except Exception as exc:
            warnings.append("%s: %s" % (rel, exc))
    source_counts = {}
    for formula in formulas:
        source_id = formula.get("source_id")
        if source_id:
            source_counts[source_id] = source_counts.get(source_id, 0) + 1
    used_ids = set()
    for formula in formulas:
        source = formula.get("source", "")
        source_id = formula.get("source_id") or ""
        fallback_id = formula.get("fallback_id") or "formula"
        if formula.get("status") == "unsupported":
            warnings.append("%s:%s: %s" % (source, source_id or fallback_id, formula.get("warning", "unsupported MathML")))
        if not source_id:
            formula["id"] = "%s::%s" % (source, fallback_id)
        elif source_counts.get(source_id, 0) == 1:
            formula["id"] = source_id
        else:
            base = "%s@%s" % (source_id, source)
            candidate = base
            suffix = 2
            while candidate in used_ids:
                candidate = "%s#%d" % (base, suffix)
                suffix += 1
            formula["id"] = candidate
            formula["id_conflict"] = True
            formula["conflict_group"] = source_id
            warnings.append("duplicate source id %s in %s; internal id %s" % (source_id, source, candidate))
        used_ids.add(formula["id"])
    return {"files": files, "formulas": formulas, "warnings": warnings}

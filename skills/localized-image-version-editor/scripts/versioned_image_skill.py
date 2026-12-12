#!/usr/bin/env python3
"""Fail-closed localized-image editing workflow with immutable version provenance.

The official image edit is performed by the Harness Agent's real image tool.
This program prepares that call and validates its returned artifact.  The SVG
mock is deliberately restricted to inputs declaring ``synthetic: true`` and
always produces a partial result.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True

# Explicit imports keep the runtime dependency surface standard-library only.
from contract import (
    ContractError,
    case_id as get_case_id,
    find_key,
    get_field,
    load_json,
    output_contract,
    output_path,
    parse_override,
    required_artifacts,
    required_result_fields,
    safe_relative,
    set_field,
    write_json,
)

VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
AUTHORITATIVE_FIELDS = {
    "case_id", "status", "outputs", "artifacts", "limitations", "uncertainties",
    "image_file", "before_file", "comparison_file", "base_version",
    "loaded_version", "version_id", "parent_version", "synthetic", "official_score",
}
IMAGE_SUFFIXES = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"}


class SkillError(RuntimeError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def version_id(value, label):
    if not isinstance(value, str) or not VERSION_RE.fullmatch(value):
        raise SkillError("INVALID_VERSION", label + " must be a safe explicit version ID")
    return value


def resolve_input_path(value, input_dir):
    if isinstance(value, dict):
        value = next((value[key] for key in ("path", "file", "image", "filename") if key in value), None)
    if not isinstance(value, str) or not value.strip():
        raise SkillError("BASE_IMAGE_REQUIRED", "an actual base image path is required")
    path = Path(value)
    if not path.is_absolute():
        path = Path(input_dir) / path
    path = path.resolve()
    if not path.is_file():
        raise SkillError("BASE_IMAGE_MISSING", "base image does not exist: " + str(path))
    return path


def inspect_image(path):
    """Recognize and minimally parse common images without third-party codecs."""
    path = Path(path)
    if not path.is_file() or path.stat().st_size == 0:
        raise SkillError("IMAGE_MISSING", "image is missing or empty: " + str(path))
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24:
        width, height = struct.unpack(">II", data[16:24])
        if width and height:
            return {"format": "png", "width": width, "height": height, "bytes": len(data)}
    if data.startswith((b"GIF87a", b"GIF89a")) and len(data) >= 10:
        width, height = struct.unpack("<HH", data[6:10])
        return {"format": "gif", "width": width, "height": height, "bytes": len(data)}
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP" and len(data) >= 16:
        return {"format": "webp", "width": None, "height": None, "bytes": len(data)}
    if data.startswith(b"\xff\xd8") and b"\xff\xd9" in data[-32:]:
        return {"format": "jpeg", "width": None, "height": None, "bytes": len(data)}
    try:
        root = ET.fromstring(data)
        if root.tag.rsplit("}", 1)[-1] == "svg":
            return {
                "format": "svg", "width": root.get("width"), "height": root.get("height"),
                "viewBox": root.get("viewBox"), "bytes": len(data),
            }
    except (ET.ParseError, UnicodeDecodeError):
        pass
    raise SkillError("IMAGE_UNREADABLE", "unsupported or malformed image: " + str(path))


def load_chain(work_dir):
    path = Path(work_dir) / "version_chain.json"
    if path.exists():
        chain = load_json(path)
        if not isinstance(chain, dict) or not isinstance(chain.get("versions"), list):
            raise SkillError("CHAIN_INVALID", "version_chain.json is malformed")
        return chain
    return {"schema_version": 1, "versions": []}


def save_chain(work_dir, chain):
    path = Path(work_dir) / "version_chain.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    # Atomic replacement prevents a partially written chain; registered image
    # files themselves are never replaced by this operation.
    fd, temporary = tempfile.mkstemp(prefix=".version-chain-", suffix=".json", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(chain, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def chain_entry(chain, version):
    return next((item for item in chain["versions"] if item.get("version_id") == version), None)


def version_source_decision(required_base, loaded_version, enforce=True):
    """The sole v1 intervention: enforce required vs actual loaded identity.

    ``enforce=False`` is the local v0 ablation used by tests only.  The official
    CLI never exposes this switch.
    """
    mismatch = required_base != loaded_version
    return {
        "required_base_version": required_base,
        "actual_loaded_version": loaded_version,
        "match": not mismatch,
        "gate_enforced": bool(enforce),
        "passed": not mismatch or not enforce,
        "decision": "allow" if not mismatch or not enforce else "fail_before_edit",
        "mismatch_would_be_recorded_only_in_v0": mismatch and not enforce,
    }


def ensure_required_result_fields(result, contract):
    """Add every missing mandatory field as null, including authoritative roots."""
    for field in required_result_fields(contract):
        if get_field(result, field)[1]:
            continue
        parts = field.split(".")
        if not all(parts):
            raise ContractError("required result field is empty or malformed: " + field)
        cursor = result
        for part in parts[:-1]:
            if not isinstance(cursor.get(part), dict):
                cursor[part] = {}
            cursor = cursor[part]
        cursor[parts[-1]] = None


def failure_result(case, output_dir, code, message, extra=None):
    result = {
        "case_id": get_case_id(case), "status": "failed", "outputs": [],
        "synthetic": case.get("synthetic") is True if isinstance(case, dict) else False,
        "official_score": False,
        "error": {"code": code, "message": message},
        "limitations": [message], "uncertainties": ["No successful edit was produced."],
    }
    if extra:
        result.update(extra)
    result["status"] = "failed"
    contract = output_contract(case) if isinstance(case, dict) else {}
    ensure_required_result_fields(result, contract)
    write_json(Path(output_dir) / "result.json", result)
    return result


def normalized_list(value):
    if value in (None, ""):
        return []
    return value if isinstance(value, list) else [value]


def cmd_prepare(args):
    case = load_json(args.case)
    work = Path(args.work_dir).resolve()
    output = Path(args.output_dir).resolve()
    work.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    required = args.required_base_version or find_key(
        case, {"required_base_version", "base_version", "baseVersion", "source_version"})
    loaded = args.loaded_version or find_key(case, {"actual_loaded_version", "loaded_version"})
    new_version = args.new_version or find_key(case, {"new_version", "output_version", "target_version"})
    try:
        required = version_id(required, "required base version")
        loaded = version_id(loaded, "actual loaded version")
        new_version = version_id(new_version, "new version")
        if new_version == required:
            raise SkillError("VERSION_COLLISION", "new version must differ from its base version")
        base_value = args.base_image or find_key(
            case, {"base_image", "source_image", "original_image", "image_path", "image_file"})
        base = resolve_input_path(base_value, args.input_dir)
        base_hash = digest(base)
        inspect_image(base)
    except SkillError as exc:
        failure_result(case, output, exc.code, exc.message)
        print(json.dumps({"ok": False, "code": exc.code, "error": exc.message}, ensure_ascii=False))
        return 2

    chain = load_chain(work)
    # Test-only ablation: the official CLI has no record-only option, and the
    # environment switch is ignored unless the case is explicitly synthetic.
    record_only_v0 = case.get("synthetic") is True and os.environ.get("G03_TEST_RECORD_ONLY_V0") == "1"
    decision = version_source_decision(required, loaded, enforce=not record_only_v0)
    decision.update({"base_image": str(base), "base_sha256": base_hash})
    registered = chain_entry(chain, required)
    if registered and registered.get("sha256") != base_hash:
        decision.update({"passed": False, "decision": "fail_before_edit", "code": "BASE_CONTENT_MISMATCH"})
    if chain_entry(chain, new_version):
        decision.update({"passed": False, "decision": "fail_before_edit", "code": "VERSION_EXISTS"})
    write_json(work / ("preflight_" + new_version + ".json"), decision)
    if not decision["passed"]:
        code = decision.get("code", "BASE_VERSION_MISMATCH")
        message = (
            "required base version " + required + " but actually loaded " + loaded
            if code == "BASE_VERSION_MISMATCH" else
            "loaded content or new-version identity failed the immutable chain check"
        )
        failure_result(case, output, code, message, {
            "base_version": required, "loaded_version": loaded,
            "version_source": decision,
        })
        print(json.dumps({"ok": False, "code": code, "error": message,
                          "editing_started": False}, ensure_ascii=False))
        return 2

    if not registered:
        chain["versions"].append({
            "version_id": required, "path": str(base), "sha256": base_hash,
            "parent_version": None, "origin": "input", "immutable": True,
        })
        save_chain(work, chain)

    raw_target = find_key(case, {"target", "edit_target", "target_object", "target_region"})
    raw_change = find_key(case, {"modification", "edit", "change", "modification_instruction", "instruction"})
    raw_protect = find_key(case, {"protected_regions", "protection", "protect", "preserve"})
    target = dict(raw_target) if isinstance(raw_target, dict) else {"description": raw_target}
    modification = dict(raw_change) if isinstance(raw_change, dict) else {"description": raw_change}
    protected = normalized_list(raw_protect)
    target_id = args.target_element_id or target.get("element_id") or target.get("id")
    color = args.color or modification.get("color") or modification.get("new_color") or modification.get("fill")
    attribute = args.attribute or modification.get("attribute") or "fill"
    protected_ids = list(args.protect_id or [])
    for item in protected:
        if isinstance(item, dict) and (item.get("element_id") or item.get("id")):
            protected_ids.append(str(item.get("element_id") or item.get("id")))
    protected_ids = list(dict.fromkeys(protected_ids))
    if not target or not modification:
        exc = SkillError("EDIT_SCOPE_REQUIRED", "explicit target and modification are required")
        failure_result(case, output, exc.code, exc.message)
        print(json.dumps({"ok": False, "code": exc.code, "error": exc.message}, ensure_ascii=False))
        return 2
    if target_id in protected_ids:
        exc = SkillError("TARGET_PROTECTED", "target element is also explicitly protected")
        failure_result(case, output, exc.code, exc.message)
        print(json.dumps({"ok": False, "code": exc.code, "error": exc.message}, ensure_ascii=False))
        return 2

    suffix = base.suffix.lower() if base.suffix.lower() in IMAGE_SUFFIXES else ".png"
    output_name = safe_relative(args.output_name or ("edited_" + new_version + suffix))
    output_path(output, output_name)
    candidate = work / "candidates" / (new_version + suffix)
    request_id = "req-" + new_version + "-" + base_hash[:12]
    plan = {
        "schema_version": 1, "request_id": request_id, "case_id": get_case_id(case),
        "case_path": str(Path(args.case).resolve()), "synthetic": case.get("synthetic") is True,
        "work_dir": str(work), "output_dir": str(output),
        "base_version": required, "actual_loaded_version": loaded,
        "base_image": str(base), "base_sha256": base_hash,
        "parent_version": required, "new_version": new_version,
        "target": target, "target_element_id": target_id,
        "modification": modification, "mock_color": color, "mock_attribute": attribute,
        "protected_regions": protected, "protected_element_ids": protected_ids,
        "candidate_path": str(candidate), "output_name": output_name,
        "version_source": decision,
        "preservation_rules": [
            "Edit only the requested target and allowed blending band.",
            "Do not alter protected regions, non-target objects, background, labels, or scientific content.",
            "Do not overwrite the base image or any earlier version.",
            "Do not invent experimental details; group translation/layout belongs to G04.",
        ],
    }
    plan_path = work / ("edit_plan_" + new_version + ".json")
    write_json(plan_path, plan)
    request = {
        "request_id": request_id, "operation": "localized_image_edit",
        "source_image": str(base), "source_version": required,
        "actual_loaded_version": loaded, "candidate_path": str(candidate),
        "target": target, "modification": modification,
        "protected_regions": protected, "preservation_rules": plan["preservation_rules"],
        "official_image_tool_required": True,
        "note": "This is a request manifest, not a generated image or a model-call record.",
    }
    write_json(work / ("generation_request_" + new_version + ".json"), request)
    prompt = (
        "Edit the supplied source image, not a substitute. Required base version: " + required +
        "; actually loaded version: " + loaded + ".\n" +
        "Modify only this target: " + json.dumps(target, ensure_ascii=False) + ".\n" +
        "Requested modification: " + json.dumps(modification, ensure_ascii=False) + ".\n" +
        "Protected regions: " + json.dumps(protected, ensure_ascii=False) + ".\n" +
        "Preserve all other content and return one real edited image. Do not return advice only.\n"
    )
    (work / ("generation_prompt_" + new_version + ".md")).write_text(prompt, encoding="utf-8")
    print(json.dumps({"ok": True, "version_source": decision, "plan": str(plan_path),
                      "candidate_path": str(candidate), "official_tool_required": True}, ensure_ascii=False, indent=2))
    return 0


def request_path_for(plan):
    return Path(plan["work_dir"]) / ("generation_request_" + plan["new_version"] + ".json")


def run_path_for(plan):
    return Path(plan["work_dir"]) / ("generation_runs_" + plan["new_version"] + ".json")


def review_path_for(plan):
    return Path(plan["work_dir"]) / ("visual_review_" + plan["new_version"] + ".json")


def cmd_record_run(args):
    plan = load_json(args.plan)
    if "mock" in args.tool_name.lower() or "synthetic" in args.tool_name.lower():
        raise SkillError("INVALID_TOOL_NAME", "a mock name cannot be recorded as an official image tool")
    candidate = Path(args.candidate or plan["candidate_path"]).resolve()
    if args.status == "succeeded":
        inspect_image(candidate)
    record = {
        "request_id": plan["request_id"], "request_sha256": digest(request_path_for(plan)),
        "tool_invoked": True, "synthetic": False,
        "tool_name": args.tool_name, "model": args.model or "unknown",
        "provider_request_id": args.provider_request_id or "unknown",
        "status": args.status, "candidate_path": str(candidate),
        "candidate_sha256": digest(candidate) if candidate.is_file() else None,
        "error": args.error,
        "note": "Recorded by the agent after the real Harness image-tool call; unreported fields remain unknown.",
    }
    write_json(run_path_for(plan), record)
    print(json.dumps({"ok": True, "run": str(run_path_for(plan)), "synthetic": False}, ensure_ascii=False))
    return 0


def find_svg_element(root, element_id):
    if root.get("id") == element_id:
        return root
    return root.find(".//*[@id='" + element_id + "']")


def cmd_mock_edit(args):
    plan = load_json(args.plan)
    if not plan.get("synthetic"):
        raise SkillError("MOCK_FORBIDDEN", "mock-edit requires case synthetic=true; official cases need the real Harness tool")
    base = Path(plan["base_image"])
    if digest(base) != plan["base_sha256"]:
        raise SkillError("BASE_CHANGED", "base image changed after preflight")
    if base.suffix.lower() != ".svg":
        raise SkillError("MOCK_SVG_ONLY", "the local deterministic mock supports SVG only")
    target_id = plan.get("target_element_id")
    color = plan.get("mock_color")
    if not target_id or not color:
        raise SkillError("MOCK_SCOPE", "synthetic mock requires target element_id and modification color")
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    tree = ET.parse(str(base))
    root = tree.getroot()
    target = find_svg_element(root, target_id)
    if target is None:
        raise SkillError("TARGET_MISSING", "target SVG element id not found: " + target_id)
    protected_before = {}
    for element_id in plan.get("protected_element_ids", []):
        element = find_svg_element(root, element_id)
        if element is None:
            raise SkillError("PROTECTED_MISSING", "protected SVG element id not found: " + element_id)
        protected_before[element_id] = ET.tostring(element, encoding="utf-8")
    target.set(plan.get("mock_attribute") or "fill", color)
    protected_ok = all(
        ET.tostring(find_svg_element(root, element_id), encoding="utf-8") == before
        for element_id, before in protected_before.items()
    )
    if not protected_ok:
        raise SkillError("PROTECTION_FAILED", "mock altered a protected element")
    candidate = Path(plan["candidate_path"])
    candidate.parent.mkdir(parents=True, exist_ok=True)
    if candidate.exists():
        raise SkillError("CANDIDATE_EXISTS", "refusing to overwrite an existing candidate")
    tree.write(str(candidate), encoding="utf-8", xml_declaration=True)
    inspect_image(candidate)
    record = {
        "request_id": plan["request_id"], "request_sha256": digest(request_path_for(plan)),
        "tool_invoked": False, "synthetic": True,
        "tool_name": "deterministic-svg-mock", "model": "not-a-model",
        "provider_request_id": "not-applicable", "status": "succeeded",
        "candidate_path": str(candidate), "candidate_sha256": digest(candidate), "error": None,
        "note": "Local synthetic/partial fixture only; not an official model call.",
    }
    write_json(run_path_for(plan), record)
    review = {
        "synthetic": True, "reviewer": "deterministic-structural-check",
        "visual_inspection_performed": False, "status": "passed" if protected_ok else "failed",
        "request_id": plan["request_id"], "request_sha256": digest(request_path_for(plan)),
        "case_id": plan["case_id"],
        "base_image": str(base.resolve()), "base_sha256": plan["base_sha256"],
        "base_version": plan["base_version"],
        "actual_loaded_version": plan["actual_loaded_version"],
        "new_version": plan["new_version"],
        "candidate_path": str(candidate.resolve()), "candidate_sha256": digest(candidate),
        "target_element_id": target_id,
        "protected_regions_verified": plan.get("protected_regions", []),
        "checks": {
            "target_modification": True, "protected_regions": protected_ok,
            "inherited_features": True, "blending": True, "comparison_reviewed": True,
        },
        "notes": "Synthetic SVG structural check only; no official model or human/agent visual-quality claim.",
    }
    write_json(review_path_for(plan), review)
    print(json.dumps({"ok": True, "synthetic": True, "status": "partial",
                      "candidate": str(candidate), "official_model": False}, ensure_ascii=False, indent=2))
    return 0


def copy_immutable(source, destination):
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    if source == destination:
        raise SkillError("IMMUTABLE_OVERWRITE", "refusing to overwrite the source image")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        if digest(destination) != digest(source):
            raise SkillError("IMMUTABLE_OVERWRITE", "refusing to replace a different existing artifact: " + str(destination))
        return False
    shutil.copyfile(str(source), str(destination))
    # Reopen and compare bytes after copying.
    if digest(destination) != digest(source):
        raise SkillError("COPY_MISMATCH", "copied image hash differs from source")
    return True


def canonical_region(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def validate_visual_review(review, plan, run, candidate, candidate_hash, case):
    """Bind every review assertion to this exact request, base, and candidate."""
    request_hash = digest(request_path_for(plan))
    if run.get("request_sha256") != request_hash:
        raise SkillError("PROVENANCE_MISMATCH", "tool record is not bound to the current request manifest")
    expected = {
        "request_id": plan["request_id"], "request_sha256": request_hash,
        "case_id": get_case_id(case),
        "base_image": str(Path(plan["base_image"]).resolve()),
        "base_sha256": plan["base_sha256"],
        "base_version": plan["base_version"],
        "actual_loaded_version": plan["actual_loaded_version"],
        "new_version": plan["new_version"],
        "candidate_path": str(Path(candidate).resolve()),
        "candidate_sha256": candidate_hash,
    }
    if plan.get("case_id") != get_case_id(case) or run.get("request_id") != plan["request_id"]:
        raise SkillError("PROVENANCE_MISMATCH", "case, plan, and tool request identities do not match")
    for field, value in expected.items():
        if review.get(field) != value:
            raise SkillError("VISUAL_REVIEW_BINDING", "visual review has a missing or stale binding: " + field)
    planned = plan.get("protected_regions")
    verified = review.get("protected_regions_verified")
    if not isinstance(planned, list) or not planned or not isinstance(verified, list) or not verified:
        raise SkillError("PROTECTED_REGIONS_INCOMPLETE", "planned and verified protected-region lists must be non-empty")
    if sorted(canonical_region(item) for item in planned) != sorted(canonical_region(item) for item in verified):
        raise SkillError("PROTECTED_REGIONS_INCOMPLETE", "visual review must cover every exact protected region in the current plan")
    required_checks = ("target_modification", "protected_regions", "inherited_features", "blending", "comparison_reviewed")
    if review.get("status") != "passed" or not all(review.get("checks", {}).get(key) is True for key in required_checks):
        raise SkillError("VISUAL_REVIEW_FAILED", "target/protection/inheritance/blending review did not pass")
    if not run.get("synthetic") and review.get("visual_inspection_performed") is not True:
        raise SkillError("VISUAL_REVIEW_MISSING", "official success requires actual agent visual inspection")
    if bool(run.get("synthetic")) != bool(review.get("synthetic")):
        raise SkillError("PROVENANCE_MISMATCH", "run and review disagree about synthetic provenance")


def parse_artifact_adapters(items):
    """Parse DEST=@role or DEST=/actual/source safe output adaptations."""
    adapters = []
    for text in items or []:
        if "=" not in text:
            raise ContractError("artifact adapter must be DEST=@role or DEST=SOURCE")
        destination, source = text.split("=", 1)
        destination = safe_relative(destination)
        if not source.strip():
            raise ContractError("artifact adapter source must not be empty")
        adapters.append((destination, source.strip()))
    return adapters


def notes_text(plan, run, review, image_name, comparison_name):
    return (
        "# Modification record: " + plan["new_version"] + "\n\n" +
        "- Case: `" + plan["case_id"] + "`\n" +
        "- Required base / actually loaded: `" + plan["base_version"] + "` / `" + plan["actual_loaded_version"] + "`\n" +
        "- Parent -> new version: `" + plan["parent_version"] + "` -> `" + plan["new_version"] + "`\n" +
        "- Base SHA-256: `" + plan["base_sha256"] + "`\n" +
        "- Edited image: `" + image_name + "`\n" +
        "- Before/after comparison: `" + comparison_name + "`\n" +
        "- Tool: `" + run["tool_name"] + "`; synthetic: `" + str(run["synthetic"]).lower() + "`\n" +
        "- Target: `" + json.dumps(plan["target"], ensure_ascii=False) + "`\n" +
        "- Modification: `" + json.dumps(plan["modification"], ensure_ascii=False) + "`\n" +
        "- Protected regions: `" + json.dumps(plan["protected_regions"], ensure_ascii=False) + "`\n" +
        "- Review: " + review["status"] + "; " + review.get("notes", "") + "\n\n" +
        "The base image remains immutable. A prompt/request manifest alone is not evidence of an image edit.\n"
    )


def comparison_html(plan, before_name, image_name, comparison_name):
    title = "Before/after " + plan["new_version"]
    parent = posixpath.dirname(comparison_name)
    before_href = posixpath.relpath(before_name, parent) if parent else before_name
    image_href = posixpath.relpath(image_name, parent) if parent else image_name
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>""" + html.escape(title) + """</title>
<style>body{font-family:sans-serif;background:#fff;color:#222;margin:2rem}main{display:flex;gap:2rem;flex-wrap:wrap}figure{max-width:48%;margin:0}img{max-width:100%;height:auto;border:1px solid #bbb}figcaption{font-weight:600;margin:.5rem 0}</style></head>
<body><h1>""" + html.escape(title) + """</h1><p>Base """ + html.escape(plan["base_version"]) + " → " + html.escape(plan["new_version"]) + """</p>
<main><figure><figcaption>Before (immutable base)</figcaption><img src=\"""" + html.escape(before_href, quote=True) + """\" alt="Before"></figure>
<figure><figcaption>After (actual returned image)</figcaption><img src=\"""" + html.escape(image_href, quote=True) + """\" alt="After"></figure></main></body></html>
"""


def finalize_failure(case, output, exc, plan=None):
    known = {}
    if isinstance(plan, dict):
        for result_key, plan_key in (
            ("base_version", "base_version"), ("loaded_version", "actual_loaded_version"),
            ("version_id", "new_version"), ("parent_version", "parent_version"),
        ):
            if plan.get(plan_key) is not None:
                known[result_key] = plan[plan_key]
    failure_result(case, output, exc.code, exc.message, known)
    write_json(Path(output) / "qa.json", {
        "ok": False, "synthetic": case.get("synthetic") is True,
        "official_score": False, "errors": [exc.message], "checks": {},
    })
    print(json.dumps({"ok": False, "code": exc.code, "error": exc.message}, ensure_ascii=False))
    return 1


def cmd_finalize(args):
    case = load_json(args.case)
    plan = load_json(args.plan)
    output = Path(args.output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    try:
        chain = load_chain(plan["work_dir"])
        base = Path(plan["base_image"])
        if digest(base) != plan["base_sha256"]:
            raise SkillError("BASE_CHANGED", "immutable base hash changed after preflight")
        run = load_json(args.run or run_path_for(plan))
        if run.get("request_id") != plan["request_id"] or run.get("status") != "succeeded":
            raise SkillError("TOOL_NOT_SUCCEEDED", "no successful returned-image record for this request")
        candidate = Path(run["candidate_path"])
        inspect_image(candidate)
        candidate_hash = digest(candidate)
        if candidate_hash != run.get("candidate_sha256"):
            raise SkillError("CANDIDATE_CHANGED", "returned image hash differs from the tool record")
        if candidate_hash == plan["base_sha256"]:
            raise SkillError("NO_IMAGE_CHANGE", "returned image is byte-identical to the base")
        review_file = Path(args.visual_review) if args.visual_review else review_path_for(plan)
        if not review_file.is_file():
            raise SkillError("VISUAL_REVIEW_MISSING", "visual review is required; write the actual review before finalize")
        review = load_json(review_file)
        validate_visual_review(review, plan, run, candidate, candidate_hash, case)

        source = plan["version_source"]
        source_ok = (
            source.get("passed") is True
            and source.get("required_base_version") == plan["base_version"]
            and source.get("actual_loaded_version") == plan["actual_loaded_version"]
        )
        if source.get("gate_enforced") is not False:
            source_ok = source_ok and source.get("gate_enforced") is True and source.get("match") is True \
                and plan["base_version"] == plan["actual_loaded_version"]
        elif not (case.get("synthetic") is True and run.get("synthetic") is True
                  and os.environ.get("G03_TEST_RECORD_ONLY_V0") == "1"):
            raise SkillError("PROVENANCE_MISMATCH", "record-only ablation is restricted to the explicit synthetic test run")
        if not source_ok:
            raise SkillError("PROVENANCE_MISMATCH", "current plan failed the source-version provenance check")

        new_version = plan["new_version"]
        existing = chain_entry(chain, new_version)
        if existing and (existing.get("sha256") != candidate_hash or existing.get("parent_version") != plan["parent_version"]):
            raise SkillError("VERSION_EXISTS", "new version already names different immutable content")

        names = {
            "image": safe_relative(plan["output_name"]),
            "before": "before_" + new_version + Path(plan["base_image"]).suffix.lower(),
            "comparison": safe_relative(args.comparison_name or (
                "comparison_" + new_version + (Path(args.comparison).suffix.lower() if args.comparison else ".html")
            )),
            "notes": "modification_notes_" + new_version + ".md",
            "review": "visual_review_" + new_version + ".json",
            "plan": "edit_plan_" + new_version + ".json",
            "chain": "version_chain.json",
        }
        aliases = {
            "@image": "image", "@base": "before", "@before": "before",
            "@comparison": "comparison", "@notes": "notes", "@modification-notes": "notes",
            "@review": "review", "@visual-review": "review", "@plan": "plan",
            "@edit-plan": "plan", "@chain": "chain", "@version-chain": "chain",
        }
        external_adapters = []
        adapted_roles = set()
        for destination, source_name in parse_artifact_adapters(args.artifact):
            role = aliases.get(source_name.lower())
            if role:
                if role in adapted_roles and names[role] != destination:
                    raise ContractError("conflicting artifact adapter for " + role)
                names[role] = destination
                adapted_roles.add(role)
            elif source_name.startswith("@"):
                raise ContractError("unknown generated-artifact role: " + source_name)
            else:
                external_adapters.append((destination, Path(source_name).resolve()))

        image_path = output_path(output, names["image"])
        before_path = output_path(output, names["before"])
        comparison_path = output_path(output, names["comparison"])
        copy_immutable(base, before_path)
        copy_immutable(candidate, image_path)
        if args.comparison:
            copy_immutable(args.comparison, comparison_path)
        else:
            comparison_path.parent.mkdir(parents=True, exist_ok=True)
            comparison_path.write_text(comparison_html(plan, names["before"], names["image"], names["comparison"]), encoding="utf-8")
        published_plan = dict(plan)
        published_plan["output_name"] = names["image"]
        published_plan["artifact_paths"] = dict(names)
        write_json(output_path(output, names["plan"]), published_plan)
        write_json(output_path(output, names["review"]), review)
        notes_path = output_path(output, names["notes"])
        notes_path.parent.mkdir(parents=True, exist_ok=True)
        notes_path.write_text(notes_text(plan, run, review, names["image"], names["comparison"]), encoding="utf-8")
        if not existing:
            chain["versions"].append({
                "version_id": new_version, "path": str(image_path), "sha256": candidate_hash,
                "parent_version": plan["parent_version"], "origin": "synthetic-mock" if run.get("synthetic") else "harness-image-tool",
                "immutable": True, "request_id": plan["request_id"],
            })
            save_chain(plan["work_dir"], chain)
        write_json(output_path(output, names["chain"]), chain)
        for destination, source_path in external_adapters:
            copy_immutable(source_path, output_path(output, destination))

        outputs = list(names.values()) + [destination for destination, _ in external_adapters] + ["qa.json", "result.json"]
        outputs = list(dict.fromkeys(outputs))
        result = {
            "case_id": get_case_id(case), "status": "partial", "synthetic": bool(run.get("synthetic")),
            "official_score": False, "base_version": plan["base_version"],
            "loaded_version": plan["actual_loaded_version"], "version_id": new_version,
            "parent_version": plan["parent_version"], "image_file": names["image"],
            "before_file": names["before"], "comparison_file": names["comparison"],
            "outputs": outputs,
            "artifacts": {
                "image": names["image"], "before": names["before"], "comparison": names["comparison"],
                "modification_notes": names["notes"], "visual_review": names["review"],
                "edit_plan": names["plan"], "version_chain": names["chain"],
            },
            "provenance": {"tool_name": run["tool_name"], "model": run.get("model", "unknown"),
                           "provider_request_id": run.get("provider_request_id", "unknown"),
                           "tool_invoked": run["tool_invoked"], "candidate_sha256": candidate_hash},
            "limitations": [], "uncertainties": [],
        }
        if result["synthetic"]:
            result["limitations"].append("Local synthetic mock only: partial, not an official model result.")
            result["uncertainties"].append("Official image-tool quality and visual fusion were not tested.")
        contract = output_contract(case)
        for text in args.field or []:
            name, value = parse_override(text)
            set_field(result, name, value, AUTHORITATIVE_FIELDS)
        for field in required_result_fields(contract):
            if not get_field(result, field)[1]:
                ensure_required_result_fields(result, {"required_result_fields": [field]})
                result["limitations"].append("Required case field needs a truthful runtime value: " + field)
                result["uncertainties"].append("Unresolved output_contract field: " + field)
        # These two metadata files are written immediately below.  Defer only
        # their exact top-level paths; every other required artifact must exist
        # before result/QA consistency is evaluated.
        finalize_generated = {"result.json", "qa.json"}
        missing = [item for item in required_artifacts(contract)
                   if item not in finalize_generated and not output_path(output, item).is_file()]
        errors = ["required artifact missing: " + item for item in missing]
        checks = {
            "version_source": source_ok,
            "base_immutable": digest(base) == plan["base_sha256"],
            "new_version_unique": True, "actual_image": True, "image_changed": True,
            "tool_record": True, "visual_review_record": True, "visual_review_binding": True,
            "protected_regions": review["checks"]["protected_regions"] is True
                and sorted(canonical_region(item) for item in plan["protected_regions"])
                == sorted(canonical_region(item) for item in review["protected_regions_verified"]),
            "inherited_features": review["checks"]["inherited_features"],
            "comparison": comparison_path.is_file(), "required_artifacts": not missing,
            "contract_result_fields": all(get_field(result, field)[1] for field in required_result_fields(contract)),
        }
        if errors:
            result["status"] = "failed"
            result["limitations"].extend(errors)
        elif not result["limitations"] and not result["synthetic"]:
            result["status"] = "success"
        else:
            result["status"] = "partial"
        qa = {
            "ok": not errors and all(checks.values()), "synthetic": result["synthetic"],
            "official_score": False, "official_image_tool": not result["synthetic"],
            "checks": checks, "errors": errors,
            "warnings": list(result["limitations"]), "status": result["status"],
        }
        write_json(output / "qa.json", qa)
        write_json(output / "result.json", result)
        print(json.dumps({"ok": qa["ok"], "status": result["status"], "synthetic": result["synthetic"],
                          "errors": errors, "result": str(output / "result.json")}, ensure_ascii=False, indent=2))
        return 0 if qa["ok"] else 1
    except (SkillError, ContractError, KeyError, OSError, json.JSONDecodeError) as exc:
        if isinstance(exc, SkillError):
            wrapped = exc
        else:
            wrapped = SkillError("FINALIZE_INVALID", str(exc))
        return finalize_failure(case, output, wrapped, plan)


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare", help="verify source version and prepare a real-tool request")
    prepare.add_argument("--case", required=True)
    prepare.add_argument("--input-dir", required=True)
    prepare.add_argument("--work-dir", required=True)
    prepare.add_argument("--output-dir", required=True)
    prepare.add_argument("--required-base-version")
    prepare.add_argument("--loaded-version", help="actual loaded identity; never copied from the requirement")
    prepare.add_argument("--base-image")
    prepare.add_argument("--new-version")
    prepare.add_argument("--output-name")
    prepare.add_argument("--target-element-id")
    prepare.add_argument("--color")
    prepare.add_argument("--attribute")
    prepare.add_argument("--protect-id", action="append")
    prepare.set_defaults(func=cmd_prepare)

    record = sub.add_parser("record-run", help="record an already performed real Harness image-tool call")
    record.add_argument("--plan", required=True)
    record.add_argument("--tool-name", required=True)
    record.add_argument("--candidate")
    record.add_argument("--model")
    record.add_argument("--provider-request-id")
    record.add_argument("--status", choices=("succeeded", "failed"), default="succeeded")
    record.add_argument("--error")
    record.set_defaults(func=cmd_record_run)

    mock = sub.add_parser("mock-edit", help="local synthetic SVG fixture only; always partial")
    mock.add_argument("--plan", required=True)
    mock.set_defaults(func=cmd_mock_edit)

    final = sub.add_parser("finalize", help="validate returned image, comparison, review, and dynamic result")
    final.add_argument("--case", required=True)
    final.add_argument("--plan", required=True)
    final.add_argument("--output-dir", required=True)
    final.add_argument("--run")
    final.add_argument("--visual-review")
    final.add_argument("--comparison")
    final.add_argument("--comparison-name")
    final.add_argument("--artifact", action="append",
                       help="exact output adapter: DEST=@image/@base/@comparison/@notes/@review/@plan/@chain, or DEST=SOURCE")
    final.add_argument("--field", action="append")
    final.set_defaults(func=cmd_finalize)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (SkillError, ContractError, OSError, json.JSONDecodeError) as exc:
        code = exc.code if isinstance(exc, SkillError) else "INVALID_INPUT"
        print(json.dumps({"ok": False, "code": code, "error": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

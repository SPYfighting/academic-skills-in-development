#!/usr/bin/env python3
"""Dependency-free package audit and the single shared preflight-smoke gate."""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from build_result import main as build_result_main
from contract import load_json

ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv", ".tex", ".py", ".sh", ".js", ".html", ".css", ".svg"}
REQUIRED = {"SKILL.md", "SUBMISSION.md", "GITHUB_URL.txt", "README.md", "CHANGELOG.md", "LICENSE", "NOTICE.md"}
SLUG = "evidence-guided-academic-slides"
TAG = "evidence-guided-academic-slides-v1.0.0"


def audit(root):
    root = Path(root)
    errors, files = [], []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append("symlink not allowed: " + str(path.relative_to(root)))
            continue
        if not path.is_file():
            continue
        relative = str(path.relative_to(root))
        files.append(path)
        if path.name.startswith("._") or path.name == ".DS_Store":
            errors.append("metadata file not allowed: " + relative)
        if "__pycache__" in path.parts or path.suffix.lower() in {".pyc", ".pyo"}:
            errors.append("Python cache not allowed: " + relative)
        if path.suffix.lower() not in ALLOWED and path.name != "LICENSE":
            errors.append("disallowed file type: " + relative)
        if path.stat().st_size > 500 * 1024:
            errors.append("file exceeds 500KB: " + relative)
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append("file is not UTF-8 text: " + relative)
            continue
        if re.search(r"asp_(?!your_token_here\b|\.\.\.)[A-Za-z0-9_-]{20,}", text):
            errors.append("credential-like token in " + relative)
        local_patterns = ["/mnt/" + "d/", "/home/" + "dev/", "C:" + "\\Users\\", "C:" + "/Users/"]
        if any(pattern in text for pattern in local_patterns):
            errors.append("personal/local path in " + relative)
        if relative in {"result.json", "evidence_map.json", "render_report.json", "versions.json"}:
            errors.append("prepared runtime output not allowed: " + relative)
    names = {str(path.relative_to(root)) for path in files}
    for required in sorted(REQUIRED):
        if required not in names:
            errors.append("missing required root file: " + required)
    if len(files) > 50:
        errors.append(f"too many files: {len(files)}")
    total = sum(path.stat().st_size for path in files)
    if total > 2 * 1024 * 1024:
        errors.append(f"package exceeds 2MB: {total}")
    skill = root / "SKILL.md"
    if skill.is_file():
        text = skill.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errors.append("SKILL.md missing YAML frontmatter")
        else:
            front = text.split("---", 2)[1]
            if not re.search(rf"(?m)^name:\s*{re.escape(SLUG)}\s*$", front):
                errors.append("SKILL.md name must be " + SLUG)
            if not re.search(r"(?m)^description:\s*\S+", front):
                errors.append("SKILL.md missing description")
        if text.count("# preflight-smoke") != 1:
            errors.append("SKILL.md must contain exactly one # preflight-smoke block")
    github = root / "GITHUB_URL.txt"
    if github.is_file() and TAG not in github.read_text(encoding="utf-8"):
        errors.append("GITHUB_URL.txt does not contain planned tag " + TAG)
    return {"ok": not errors, "file_count": len(files), "total_bytes": total, "errors": errors}


def smoke(root):
    """Run only truthful failed-result assembly; never claims a PPTX or render."""
    with tempfile.TemporaryDirectory(prefix="evidence-preflight-") as temporary:
        output = Path(temporary) / "output"
        case = root / "examples" / "case.example.json"
        rc = build_result_main(["--case", str(case), "--output-dir", str(output),
                                "--field", 'custom_required_field={"value":"synthetic-smoke"}'])
        result = load_json(output / "result.json")
        assertions = {
            "assembler_exit_zero": rc == 0,
            "case_id_preserved": result.get("case_id") == "synthetic-evidence-slides-001",
            "missing_core_is_failed": result.get("status") == "failed",
            "limitations_present": bool(result.get("uncertainties")),
            "no_fake_pptx": not (output / "presentation.pptx").exists(),
            "no_fake_render": not (output / "presentation.pdf").exists(),
        }
        return {"ok": all(assertions.values()), "scope": "dependency-free failed-result assembly only",
                "assertions": assertions, "official_case": False, "render_verified": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args(argv)
    root = Path(args.package).resolve()
    package_report = audit(root)
    smoke_report = smoke(root) if args.smoke and package_report["ok"] else None
    errors = list(package_report["errors"])
    if args.smoke and smoke_report is None:
        errors.append("smoke skipped because package audit failed")
    elif smoke_report and not smoke_report["ok"]:
        errors.append("preflight smoke assertions failed")
    report = {"schema_version": "evidence-guided-preflight/v1", "slug": SLUG, "tag": TAG,
              "status": "passed" if not errors else "failed", "error_count": len(errors), "errors": errors,
              "package": package_report, "smoke": smoke_report,
              "github_url_access": "not checked; no network/Git/release action is part of preflight"}
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

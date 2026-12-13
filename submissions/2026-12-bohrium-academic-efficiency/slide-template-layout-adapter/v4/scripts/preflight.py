#!/usr/bin/env python3
"""Shared dependency-free text-package audit and the sole preflight-smoke gate."""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

from contract import sha256, write_json

ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv", ".py", ".sh"}
REQUIRED = {"SKILL.md", "SUBMISSION.md", "README.md", "CHANGELOG.md", "LICENSE", "NOTICE.md", "GITHUB_URL.txt"}
SLUG = "slide-template-layout-adapter"


def audit(root):
    root = Path(root).resolve()
    errors, warnings, files = [], [], []
    if not root.is_dir():
        return {"ok": False, "errors": ["package directory not found"], "error_count": 1}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            errors.append("symlink not allowed: " + relative)
            continue
        if not path.is_file():
            continue
        files.append(path)
        if path.name.startswith("._") or path.name == ".DS_Store":
            errors.append("metadata file not allowed: " + relative)
        if "__pycache__" in path.parts or path.suffix.lower() in {".pyc", ".pyo"}:
            errors.append("Python cache not allowed: " + relative)
        if path.suffix.lower() not in ALLOWED and path.name != "LICENSE":
            errors.append("disallowed non-text file: " + relative)
        if path.stat().st_size > 500 * 1024:
            errors.append("file exceeds 500KB: " + relative)
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append("not UTF-8 text: " + relative)
            continue
        if re.search(r"asp_(?!your_token_here\b|\.\.\.)[A-Za-z0-9_-]{20,}", text):
            errors.append("credential-like token: " + relative)
        local_tokens = ("/mnt/" + "d/", "C:" + "\\Users\\", "C:" + "/Users/", "/home/" + "dev/")
        if any(token in text for token in local_tokens):
            errors.append("personal/local path: " + relative)
        if relative in {"result.json", "adaptation_report.json", "render_report.json", "source_manifest.json"}:
            errors.append("prepared runtime output not allowed: " + relative)
        if path.suffix == ".py":
            try:
                ast.parse(text, filename=relative)
            except SyntaxError as exc:
                errors.append(f"Python syntax {relative}:{exc.lineno}: {exc.msg}")
    names = {path.relative_to(root).as_posix() for path in files}
    for name in sorted(REQUIRED - names):
        errors.append("missing required root file: " + name)
    if len(files) > 50:
        errors.append(f"too many files: {len(files)} > 50")
    total = sum(path.stat().st_size for path in files)
    if total > 2 * 1024 * 1024:
        errors.append(f"package exceeds 2MB: {total}")
    skill = root / "SKILL.md"
    if skill.is_file():
        text = skill.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errors.append("SKILL.md missing YAML frontmatter")
        else:
            pieces = text.split("---", 2)
            if len(pieces) < 3:
                errors.append("unterminated YAML frontmatter")
            else:
                front = pieces[1]
                if not re.search(rf"(?m)^name:\s*{re.escape(SLUG)}\s*$", front):
                    errors.append("frontmatter name must equal " + SLUG)
                if not re.search(r"(?m)^description:\s*\S+", front):
                    errors.append("frontmatter description missing")
        if text.count("# preflight-smoke") != 1:
            errors.append("SKILL.md must contain exactly one # preflight-smoke marker")
    github = root / "GITHUB_URL.txt"
    if github.is_file() and not github.read_text(encoding="utf-8").splitlines()[0].startswith("https://github.com/"):
        errors.append("GITHUB_URL.txt first line must be a GitHub HTTPS URL")
    return {
        "schema_version": "slide-template-preflight/v1", "status": "passed" if not errors else "failed",
        "ok": not errors, "mode": "smoke", "package": str(root), "file_count": len(files),
        "total_bytes": total, "errors": errors, "warnings": warnings,
        "error_count": len(errors), "warning_count": len(warnings),
        "files": [{"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
                   "sha256": sha256(path)} for path in files],
        "limitation": "Text/package gate only; not an official-case, scientific-quality, rendering, or score claim.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True)
    parser.add_argument("--smoke", action="store_true", help="run the dependency-free package smoke")
    parser.add_argument("--report", help="write the complete JSON report here")
    args = parser.parse_args(argv)
    if not args.smoke:
        parser.error("use --smoke; this package has one preflight entry point")
    report = audit(args.package)
    if args.report:
        write_json(args.report, report)
    print(json.dumps({key: report[key] for key in ("status", "file_count", "total_bytes", "error_count", "warning_count", "errors")},
                     ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

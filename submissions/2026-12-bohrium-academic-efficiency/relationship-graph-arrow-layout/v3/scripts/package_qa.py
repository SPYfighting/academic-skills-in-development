#!/usr/bin/env python3
"""Audit the text-only Skill package before release."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv", ".tex", ".py", ".sh", ".js", ".html", ".css", ".svg"}
REQUIRED = {"SKILL.md", "SUBMISSION.md", "GITHUB_URL.txt"}


def audit(root):
    root = Path(root)
    errors, warnings = [], []
    files = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append("symlink not allowed: " + str(path.relative_to(root)))
            continue
        if not path.is_file():
            continue
        relative = str(path.relative_to(root))
        files.append(path)
        if path.name.startswith("._") or path.name == ".DS_Store":
            errors.append("AppleDouble/metadata file not allowed: " + relative)
        if "__pycache__" in path.parts or path.suffix.lower() in {".pyc", ".pyo"}:
            errors.append("Python cache not allowed: " + relative)
        if path.suffix.lower() not in ALLOWED and path.name != "LICENSE":
            errors.append("disallowed file type: " + relative)
        size = path.stat().st_size
        if size > 500 * 1024:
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
        if relative in {"result.json", "preflight.json"}:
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
            if not re.search(r"(?m)^name:\s*\S+", front):
                errors.append("SKILL.md missing name")
            if not re.search(r"(?m)^description:\s*\S+", front):
                errors.append("SKILL.md missing description")
    return {"ok": not errors, "file_count": len(files), "total_bytes": total,
            "errors": errors, "warnings": warnings}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True)
    args = parser.parse_args(argv)
    report = audit(args.package)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

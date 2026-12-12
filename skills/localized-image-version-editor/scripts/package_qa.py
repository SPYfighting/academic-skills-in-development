#!/usr/bin/env python3
"""Audit this text-only Skill package; no network, Git, or third-party modules."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv", ".tex", ".py", ".sh", ".js", ".html", ".css", ".svg"}
REQUIRED = {"SKILL.md", "SUBMISSION.md", "README.md", "CHANGELOG.md", "LICENSE", "NOTICE.md", "GITHUB_URL.txt"}


def audit(root):
    root = Path(root).resolve()
    errors = []
    warnings = []
    files = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append("symlink not allowed: " + str(path.relative_to(root)))
            continue
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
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
        if re.search(r"[A-Za-z]:[\\/]+Users[\\/]+", text, re.I) or re.search(r"(?<![\w])/(?:home|Users)/[^/\s]+/", text):
            errors.append("personal/machine-specific path in " + relative)
        mount_prefix = "/" + "mnt/"
        if mount_prefix in text:
            errors.append("machine-specific mount path in " + relative)
        if relative in {"result.json", "qa.json", "preflight.json"}:
            errors.append("prepared runtime output not allowed: " + relative)
    names = {path.relative_to(root).as_posix() for path in files}
    for required in sorted(REQUIRED):
        if required not in names:
            errors.append("missing required root file: " + required)
    if len(files) > 50:
        errors.append("too many files: " + str(len(files)))
    total = sum(path.stat().st_size for path in files)
    if total > 2 * 1024 * 1024:
        errors.append("package exceeds 2MB: " + str(total))
    skill = root / "SKILL.md"
    if skill.is_file():
        text = skill.read_text(encoding="utf-8")
        match = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
        if not match:
            errors.append("SKILL.md missing YAML frontmatter")
        else:
            front = match.group(1)
            if not re.search(r"(?m)^name:\s*localized-image-version-editor\s*$", front):
                errors.append("SKILL.md has wrong or missing name")
            if not re.search(r"(?m)^description:\s*\S+", front):
                errors.append("SKILL.md missing description")
        blocks = re.findall(r"```(?:bash|sh)\s*\n(.*?)```", text, re.S | re.I)
        marked = [block for block in blocks if next((line.strip() for line in block.splitlines() if line.strip()), "") == "# preflight-smoke"]
        if len(blocks) != 1 or len(marked) != 1:
            errors.append("SKILL.md must contain exactly one bash/sh block and it must be # preflight-smoke")
        if "SKILL_DIR=/skills/weekly-skill" not in text or "/app/submission" not in text:
            errors.append("SKILL.md lacks per-shell install-path fallback")
    github = root / "GITHUB_URL.txt"
    if github.is_file():
        lines = github.read_text(encoding="utf-8").splitlines()
        first = next((line.strip() for line in lines if line.strip()), "")
        if not re.fullmatch(r"https://github\.com/[^\s]+", first):
            errors.append("GITHUB_URL.txt needs an HTTPS GitHub URL")
        if "/tree/localized-image-version-editor-v1.0.0/" not in first:
            errors.append("GITHUB_URL.txt does not use the planned immutable v1 tag")
    return {"ok": not errors, "file_count": len(files), "total_bytes": total,
            "max_file_bytes": max((path.stat().st_size for path in files), default=0),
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

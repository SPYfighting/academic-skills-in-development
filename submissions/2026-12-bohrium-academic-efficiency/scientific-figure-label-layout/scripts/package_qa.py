#!/usr/bin/env python3
"""Audit this UTF-8 text-only Skill package without third-party dependencies."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv", ".tex", ".py", ".sh", ".js", ".html", ".css", ".svg"}
REQUIRED = {"SKILL.md", "SUBMISSION.md", "GITHUB_URL.txt", "README.md", "CHANGELOG.md", "LICENSE", "NOTICE.md"}
SECRET = re.compile(r"asp_[A-Za-z0-9_-]{8,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")
PERSONAL = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+|/(?:home|Users)/[^/\s]+/|/mnt/[a-z]/", re.I)


def audit(root):
    root = Path(root).resolve()
    errors, warnings, files = [], [], []
    if not root.is_dir():
        return {"ok": False, "file_count": 0, "total_bytes": 0, "errors": ["package directory missing"], "warnings": []}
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
        if path.name != "LICENSE" and path.suffix.lower() not in ALLOWED:
            errors.append("disallowed file type: " + relative)
        if path.stat().st_size > 500 * 1024:
            errors.append("file exceeds 500KB: " + relative)
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            errors.append("file is not readable UTF-8 text: " + relative)
            continue
        if SECRET.search(text):
            errors.append("credential-like content in " + relative)
        if PERSONAL.search(text):
            errors.append("personal/local path in " + relative)
    names = {path.relative_to(root).as_posix() for path in files}
    for name in sorted(REQUIRED - names):
        errors.append("missing required root file: " + name)
    if len(files) > 50:
        errors.append("too many files: %d" % len(files))
    total = sum(path.stat().st_size for path in files)
    if total > 2 * 1024 * 1024:
        errors.append("package exceeds 2MB: %d" % total)
    skill = root / "SKILL.md"
    if skill.is_file():
        text = skill.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errors.append("SKILL.md missing YAML frontmatter")
        else:
            parts = text.split("---", 2)
            front = parts[1] if len(parts) > 2 else ""
            if not re.search(r"(?m)^name:\s*scientific-figure-label-layout\s*$", front):
                errors.append("SKILL.md name must be scientific-figure-label-layout")
            if not re.search(r"(?m)^description:\s*\S+", front):
                errors.append("SKILL.md missing description")
        blocks = re.findall(r"```(?:bash|sh)\s*\n(.*?)```", text, re.S | re.I)
        marked = [block for block in blocks if next((x.strip() for x in block.splitlines() if x.strip()), "") == "# preflight-smoke"]
        if len(marked) != 1:
            errors.append("SKILL.md needs exactly one # preflight-smoke bash/sh block")
    github = root / "GITHUB_URL.txt"
    if github.is_file():
        lines = github.read_text(encoding="utf-8").splitlines()
        first = next((x.strip() for x in lines if x.strip()), "")
        if not re.fullmatch(r"https://github\.com/[^\s]+", first):
            errors.append("GITHUB_URL.txt must start with an HTTPS GitHub URL")
        if "/tree/main/" in first or "/tree/master/" in first:
            errors.append("GITHUB_URL.txt must use an immutable tag/commit")
    return {"ok": not errors, "file_count": len(files), "total_bytes": total,
            "max_file_bytes": max((x.stat().st_size for x in files), default=0),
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

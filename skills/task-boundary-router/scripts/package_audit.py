#!/usr/bin/env python3
"""Audit this text-only Skill package without running or publishing it."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv", ".tex",
           ".py", ".sh", ".js", ".html", ".css", ".svg"}
REQUIRED = {"SKILL.md", "SUBMISSION.md", "README.md", "CHANGELOG.md", "LICENSE",
            "NOTICE.md", "GITHUB_URL.txt"}
SECRET = re.compile(r"asp_[A-Za-z0-9_-]{8,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:PLAYGROUND_TOKEN|API_KEY|SECRET_KEY)\s*=\s*[\"']?(?!<|your_|example|placeholder)[^\s\"']{8,}", re.I)
PERSONAL_PATH = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/]+|(?<![A-Za-z0-9_])/(?:home|Users)/(?:dev|[^/\s]+)/|/mnt/[a-z]/", re.I)


def audit(package: Path) -> Dict[str, Any]:
    package = package.resolve()
    errors: List[str] = []
    warnings: List[str] = []
    files: List[Path] = []
    total = 0
    maximum = 0
    if not package.is_dir():
        return {"ok": False, "errors": ["package directory does not exist"], "warnings": []}
    for root, dirs, names in os.walk(str(package), followlinks=False):
        root_path = Path(root)
        for name in dirs:
            path = root_path / name
            if path.is_symlink():
                errors.append("symbolic link directory: " + path.relative_to(package).as_posix())
            if name == "__pycache__":
                errors.append("__pycache__ is forbidden")
        for name in names:
            path = root_path / name
            rel = path.relative_to(package).as_posix()
            if path.is_symlink() or not path.is_file():
                errors.append("non-regular or symbolic file: " + rel)
                continue
            files.append(path)
            size = path.stat().st_size
            total += size
            maximum = max(maximum, size)
            if name != "LICENSE" and path.suffix.lower() not in ALLOWED:
                errors.append("extension is not allowed: " + rel)
            if name.endswith(".pyc") or name.startswith("._") or name == ".DS_Store":
                errors.append("cache or metadata file: " + rel)
            if size > 500 * 1024:
                errors.append("file exceeds 500 KiB: " + rel)
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                errors.append("not readable UTF-8 text: " + rel)
                continue
            if SECRET.search(text):
                errors.append("possible credential: " + rel)
            if PERSONAL_PATH.search(text):
                errors.append("machine-specific path: " + rel)
    names = {path.relative_to(package).as_posix() for path in files}
    for name in sorted(REQUIRED - names):
        errors.append("missing required root file: " + name)
    if len(files) > 50:
        errors.append("file count exceeds 50")
    if total > 2 * 1024 * 1024:
        errors.append("package exceeds 2 MiB")

    skill_path = package / "SKILL.md"
    if skill_path.is_file():
        skill = skill_path.read_text(encoding="utf-8")
        match = re.match(r"\A---\n(.*?)\n---\n", skill, re.S)
        if not match:
            errors.append("SKILL.md frontmatter is invalid")
        else:
            frontmatter = match.group(1)
            if not re.search(r"(?m)^name:\s*task-boundary-router\s*$", frontmatter):
                errors.append("frontmatter name mismatch")
            if not re.search(r"(?m)^description:\s*\S.+$", frontmatter):
                errors.append("frontmatter description missing")
        if skill.count("# preflight-smoke") != 1:
            errors.append("SKILL.md must contain exactly one preflight-smoke marker")
        if "SKILL_DIR=/skills/weekly-skill" not in skill or "/app/submission" not in skill:
            errors.append("dual installation initialization missing")
    submission_path = package / "SUBMISSION.md"
    if submission_path.is_file():
        submission = submission_path.read_text(encoding="utf-8")
        for heading in ("好任务", "好作品", "好效果"):
            if not re.search(r"(?m)^#+\s*" + heading, submission):
                errors.append("SUBMISSION heading missing: " + heading)
    github_path = package / "GITHUB_URL.txt"
    if github_path.is_file():
        lines = github_path.read_text(encoding="utf-8").splitlines()
        first = next((line.strip() for line in lines if line.strip()), "")
        if not re.fullmatch(r"https://github\.com/[^\s]+", first):
            errors.append("invalid GitHub URL")
        if re.search(r"/(?:tree|blob)/(?:main|master)(?:/|$)", first):
            errors.append("mutable GitHub branch URL")
        warnings.append("GitHub publication and anonymous HTTP 200 were not checked by this local audit")
    return {"ok": not errors, "files": len(files), "bytes": total,
            "max_file_bytes": maximum, "errors": errors, "warnings": warnings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.package)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

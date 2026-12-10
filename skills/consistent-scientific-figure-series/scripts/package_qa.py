#!/usr/bin/env python3
"""Validate the text-only submission package without creating cache files."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ALLOWED = {".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv", ".tex", ".py", ".sh", ".js", ".html", ".css", ".svg"}
EXPECTED_GITHUB = "https://github.com/SPYfighting/academic-skills-in-development/tree/figure-series-v2.0.0/skills/consistent-scientific-figure-series"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--report", help="Optional JSON report outside the package")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    errors = []
    files = []
    if root.is_symlink() or not root.is_dir():
        errors.append("root is not a real directory: " + str(root))
    for directory, dirnames, filenames in os.walk(str(root), followlinks=False):
        for name in dirnames:
            if Path(directory, name).is_symlink():
                errors.append("symlink directory: " + str(Path(directory, name)))
        for name in filenames:
            path = Path(directory, name)
            if path.is_symlink():
                errors.append("symlink file: " + str(path))
                continue
            files.append(path)
    total = 0
    for path in sorted(files):
        rel = str(path.relative_to(root))
        size = path.stat().st_size
        total += size
        if path.name != "LICENSE" and path.suffix.lower() not in ALLOWED:
            errors.append("disallowed file type: " + rel)
        if path.name == "result.json":
            errors.append("pre-generated result.json is not part of the Skill package: " + rel)
        if size > 500 * 1024:
            errors.append("file exceeds 500 KiB: " + rel)
        try:
            raw = path.read_bytes()
            if b"\x00" in raw:
                errors.append("NUL/binary content: " + rel)
            text = raw.decode("utf-8")
        except Exception as exc:
            errors.append("not UTF-8 text: " + rel + ": " + str(exc))
            continue
        if re.search(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|asp_[A-Za-z0-9]{12,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}", text):
            errors.append("credential-like secret: " + rel)
        if ("/" + "Users/") in text:
            errors.append("personal absolute path: " + rel)
        if path.suffix == ".py":
            try:
                compile(text, str(path), "exec")
            except SyntaxError as exc:
                errors.append("Python syntax: " + rel + ": " + str(exc))
        elif path.suffix == ".json":
            try:
                json.loads(text)
            except Exception as exc:
                errors.append("JSON syntax: " + rel + ": " + str(exc))
        elif path.suffix == ".svg":
            try:
                ET.fromstring(text)
            except Exception as exc:
                errors.append("SVG XML syntax: " + rel + ": " + str(exc))
    if len(files) > 50:
        errors.append(f"too many files: {len(files)} > 50")
    if total > 2 * 1024 * 1024:
        errors.append(f"package too large: {total} bytes")
    for required in ("SKILL.md", "README.md", "SUBMISSION.md", "NOTICE.md", "LICENSE", "GITHUB_URL.txt"):
        if not (root / required).is_file():
            errors.append("missing required file: " + required)
    try:
        skill = (root / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"\A---\n(.*?)\n---\n", skill, re.S)
        if not match:
            errors.append("SKILL.md frontmatter missing/not closed")
        else:
            frontmatter = match.group(1)
            name = re.search(r"^name:\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*$", frontmatter, re.M)
            description = re.search(r'^description:\s*"(?:[^"\\]|\\.)+"\s*$', frontmatter, re.M)
            if not name:
                errors.append("frontmatter name missing/invalid")
            if not description:
                errors.append("frontmatter description missing/invalid")
            if "\t" in frontmatter:
                errors.append("frontmatter contains tab indentation")
    except Exception as exc:
        errors.append("cannot inspect SKILL.md: " + str(exc))
    try:
        submission = (root / "SUBMISSION.md").read_text(encoding="utf-8")
        for heading in ("好任务", "好作品", "好效果"):
            if not re.search(r"^## " + re.escape(heading) + r"\s*$", submission, re.M):
                errors.append("SUBMISSION.md missing heading: " + heading)
    except Exception as exc:
        errors.append("cannot inspect SUBMISSION.md: " + str(exc))
    try:
        first = (root / "GITHUB_URL.txt").read_text(encoding="utf-8").splitlines()[0]
        if first != EXPECTED_GITHUB:
            errors.append("GITHUB_URL.txt first line differs from required tagged work URL")
    except Exception as exc:
        errors.append("cannot inspect GITHUB_URL.txt: " + str(exc))
    report = {"ok": not errors, "root": str(root), "files": len(files), "bytes": total,
              "limits": {"files": 50, "bytes": 2 * 1024 * 1024, "per_file_bytes": 500 * 1024},
              "errors": errors}
    if args.report:
        report_path = Path(args.report).resolve()
        if report_path == root or root in report_path.parents:
            errors.append("--report must be outside the package")
            report["errors"] = errors
            report["ok"] = False
        else:
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

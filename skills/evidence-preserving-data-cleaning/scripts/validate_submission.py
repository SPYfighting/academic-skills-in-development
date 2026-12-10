#!/usr/bin/env python3
"""Validate the static submission package without contacting the platform."""
import json
import re
import sys
from pathlib import Path

EXPECTED_URL = "https://github.com/SPYfighting/academic-skills-in-development/tree/research-cleaning-v3.0.0/skills/evidence-preserving-data-cleaning"
REQUIRED = {"SKILL.md", "README.md", "SUBMISSION.md", "NOTICE.md", "LICENSE", "GITHUB_URL.txt"}
SECRET_PATTERNS = [re.compile(r"asp_[A-Za-z0-9_-]{12,}"), re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")]


def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
    errors = []
    files = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append("symlink: " + path.relative_to(root).as_posix())
        elif path.is_file():
            files.append(path)
    names = {path.name for path in files}
    for name in sorted(REQUIRED - names):
        errors.append("missing required file: " + name)
    if len(files) > 50:
        errors.append("too many files: " + str(len(files)))
    total = 0
    for path in files:
        relative = path.relative_to(root).as_posix()
        size = path.stat().st_size
        total += size
        if size > 500 * 1024:
            errors.append("file exceeds 500KB: " + relative)
        raw = path.read_bytes()
        if b"\x00" in raw:
            errors.append("binary/NUL content: " + relative)
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append("not UTF-8: " + relative + ": " + str(exc))
            continue
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append("credential-like content: " + relative)
    if total > 2 * 1024 * 1024:
        errors.append("package exceeds 2MB: " + str(total))
    skill = root / "SKILL.md"
    if skill.is_file():
        text = skill.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "\n---\n" not in text[4:]:
            errors.append("SKILL.md lacks YAML frontmatter")
        else:
            frontmatter = text.split("---", 2)[1]
            if not re.search(r"(?m)^name:\s*[a-z0-9-]+\s*$", frontmatter):
                errors.append("frontmatter name missing/invalid")
            if not re.search(r"(?m)^description:\s*.+$", frontmatter):
                errors.append("frontmatter description missing")
    submission = root / "SUBMISSION.md"
    if submission.is_file():
        text = submission.read_text(encoding="utf-8")
        for heading in ("好任务", "好作品", "好效果"):
            if not re.search(r"(?m)^#{1,6}\s*" + re.escape(heading) + r"\s*$", text):
                errors.append("SUBMISSION.md heading missing: " + heading)
    github = root / "GITHUB_URL.txt"
    if github.is_file():
        first = github.read_text(encoding="utf-8").splitlines()[0]
        if first != EXPECTED_URL:
            errors.append("GITHUB_URL.txt first line differs from required URL")
    print(json.dumps({"status": "ok" if not errors else "error", "root": str(root),
                      "files": len(files), "bytes": total, "errors": errors}, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())

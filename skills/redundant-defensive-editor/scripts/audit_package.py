#!/usr/bin/env python3
"""Audit a text-only Skill submission package against the challenge limits."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ALLOWED_SUFFIXES = {'.md', '.txt', '.json', '.yaml', '.yml', '.toml', '.csv', '.tex', '.py', '.sh', '.js', '.html', '.css', '.svg'}
REQUIRED_FILES = {'SKILL.md', 'SUBMISSION.md', 'GITHUB_URL.txt'}
FORBIDDEN_NAMES = {'result.json', 'revised.md', 'changes.md', 'qa.json'}
SECRET_RE = re.compile(r'asp_[A-Za-z0-9_-]{12,}|Bearer\s+[A-Za-z0-9._-]{16,}|(?:api[_-]?key|token|password)\s*[:=]\s*["\']?[A-Za-z0-9._-]{16,}', re.I)
PERSONAL_PATH_RE = re.compile(r'[A-Za-z]:' + r'\\Users\\|/home/' + r'dev/|/mnt/' + r'd/|[A-Za-z]:' + r'\\AI\\')
SYNTHETIC_ID_RE = re.compile(r'SYNTH-' + r'(?:EN|ZH)-\d+|C0' + r'[123]_固定案例|P01' + r'_公开开发案例')


def error(code: str, path: str, message: str) -> dict[str, str]:
    return {'code': code, 'path': path, 'message': message}


def audit(package: Path) -> dict[str, object]:
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    if not package.exists() or not package.is_dir():
        return {'passed': False, 'file_count': 0, 'total_bytes': 0, 'errors': [error('MISSING_PACKAGE', '.', 'package directory is missing')], 'warnings': []}
    files: list[Path] = []
    total_bytes = 0
    for path in sorted(package.rglob('*')):
        relative = path.relative_to(package).as_posix()
        if path.is_symlink():
            errors.append(error('SYMLINK', relative, 'symlinks are not allowed'))
            continue
        if path.is_dir():
            if path.name in {'__pycache__', '.git'} or relative.startswith('._'):
                errors.append(error('FORBIDDEN_DIRECTORY', relative, 'directory is not allowed in the submission'))
            continue
        if not path.is_file():
            continue
        files.append(path)
        size = path.stat().st_size
        total_bytes += size
        if path.name.startswith('._') or path.name == '.DS_Store' or path.suffix == '.pyc':
            errors.append(error('FORBIDDEN_FILE', relative, 'AppleDouble or Python cache file is not allowed'))
        if path.suffix.lower() not in ALLOWED_SUFFIXES and path.name != 'LICENSE':
            errors.append(error('DISALLOWED_EXTENSION', relative, f'extension {path.suffix or "(none)"} is not allowed'))
        if path.name in FORBIDDEN_NAMES or path.name.startswith('SYNTH-'):
            errors.append(error('FORBIDDEN_TEST_OUTPUT', relative, 'formal or synthetic test output must not be submitted'))
        if size > 500 * 1024:
            errors.append(error('FILE_TOO_LARGE', relative, f'{size} bytes exceeds 500 KiB'))
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            errors.append(error('NOT_UTF8', relative, 'file is not valid UTF-8 text'))
            continue
        if SECRET_RE.search(text):
            errors.append(error('POSSIBLE_CREDENTIAL', relative, 'possible credential literal found'))
        if PERSONAL_PATH_RE.search(text):
            errors.append(error('PERSONAL_PATH', relative, 'personal absolute path found'))
        if SYNTHETIC_ID_RE.search(text):
            errors.append(error('POSSIBLE_PREPARED_CASE', relative, 'synthetic or fixed-case identifier found'))

    names = {path.relative_to(package).as_posix() for path in files}
    for required in sorted(REQUIRED_FILES):
        if required not in names:
            errors.append(error('MISSING_REQUIRED_FILE', required, 'required root file is missing'))
    if len(files) > 50:
        errors.append(error('TOO_MANY_FILES', '.', f'{len(files)} files exceeds 50'))
    if total_bytes > 2 * 1024 * 1024:
        errors.append(error('PACKAGE_TOO_LARGE', '.', f'{total_bytes} bytes exceeds 2 MiB'))

    skill = package / 'SKILL.md'
    if skill.exists():
        text = skill.read_text(encoding='utf-8')
        if not text.startswith('---\n'):
            errors.append(error('INVALID_SKILL_FRONTMATTER', 'SKILL.md', 'missing YAML frontmatter'))
        else:
            try:
                frontmatter = text.split('---', 2)[1]
            except IndexError:
                frontmatter = ''
            if not re.search(r'^name:\s*[a-z0-9]+(?:-[a-z0-9]+)*\s*$', frontmatter, re.M):
                errors.append(error('INVALID_SKILL_NAME', 'SKILL.md', 'name must be kebab-case'))
            if not re.search(r'^description:\s*\S.+', frontmatter, re.M):
                errors.append(error('INVALID_SKILL_DESCRIPTION', 'SKILL.md', 'description is missing'))

    github = package / 'GITHUB_URL.txt'
    if github.exists():
        first_line = github.read_text(encoding='utf-8').splitlines()[0] if github.read_text(encoding='utf-8').splitlines() else ''
        if not first_line.startswith('https://github.com/'):
            errors.append(error('INVALID_GITHUB_URL', 'GITHUB_URL.txt', 'first line must be a public GitHub URL'))
        else:
            warnings.append({'code': 'PLANNED_TAG', 'path': 'GITHUB_URL.txt', 'message': 'release-steward must verify or replace the planned tag after publication'})

    return {
        'passed': not errors,
        'file_count': len(files),
        'total_bytes': total_bytes,
        'errors': errors,
        'warnings': warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='Audit text-only Skill package')
    parser.add_argument('package')
    parser.add_argument('--report', required=True)
    args = parser.parse_args()
    report = audit(Path(args.package))
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

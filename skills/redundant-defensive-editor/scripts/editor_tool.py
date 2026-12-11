#!/usr/bin/env python3
"""Validate and package evidence-bound minimal edits; never rewrites prose."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
import zipfile
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Callable
import xml.etree.ElementTree as ET

VERSION = '1.0.1'
TEXT_SUFFIXES = {'.md', '.txt', '.json', '.yaml', '.yml', '.toml', '.csv', '.tex'}
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
UNIT_STOPWORDS = {
    'the', 'a', 'an', 'and', 'or', 'with', 'without', 'in', 'on', 'at', 'for',
    'from', 'to', 'of', 'by', 'as', 'is', 'are', 'was', 'were', 'be', 'been',
    'being', 'this', 'that', 'these', 'those', 'it', 'its', 'we', 'our', 'their',
    'than', 'then', 'there', 'here', 'which', 'who', 'whom', 'whose', 'what',
    'when', 'where', 'why', 'how', 'per', 'via', 'using', 'use', 'used', 'effect',
}

class InputError(Exception):
    """Expected invalid input with a stable exit code."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError as exc:
        raise InputError(f'missing JSON file: {path.name}') from exc
    except UnicodeDecodeError as exc:
        raise InputError(f'JSON file is not UTF-8: {path.name}') from exc
    except json.JSONDecodeError as exc:
        raise InputError(f'invalid JSON in {path.name}: line {exc.lineno} column {exc.colno}') from exc


def require_object(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise InputError(f'{label} must be a JSON object')
    return value


def require_string(value: object, label: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise InputError(f'{label} must be a {"possibly empty " if allow_empty else "non-empty "}string')
    return value


def require_string_list(value: object, label: str) -> list[str]:
    if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
        raise InputError(f'{label} must be a list of non-empty strings')
    return list(value)


def case_id_from(case: dict[str, object]) -> str:
    for key in ('case_id', 'caseId', 'id'):
        value = case.get(key)
        if isinstance(value, (str, int)) and str(value).strip():
            return str(value)
    raise InputError('case JSON lacks case_id/caseId/id')


def material_files(materials: Path) -> list[Path]:
    if not materials.exists() or not materials.is_dir():
        raise InputError('materials directory is missing or is not a directory')
    files: list[Path] = []
    for path in sorted(materials.rglob('*')):
        if path.is_symlink():
            raise InputError(f'symlink is not allowed in materials: {path.relative_to(materials)}')
        if path.is_file():
            files.append(path)
    if not files:
        raise InputError('materials directory contains no files')
    return files


def extract_docx_text(path: Path) -> str:
    try:
        with zipfile.ZipFile(path) as archive:
            xml = archive.read('word/document.xml')
        root = ET.fromstring(xml)
    except (zipfile.BadZipFile, KeyError, ET.ParseError, UnicodeDecodeError, OSError, RuntimeError, NotImplementedError) as exc:
        raise InputError(f'invalid DOCX ZIP/XML/encoding: {path.name}') from exc
    paragraphs: list[str] = []
    for paragraph in root.iter(f'{{{W_NS}}}p'):
        parts: list[str] = []
        for node in paragraph.iter():
            if node.tag == f'{{{W_NS}}}t' and node.text:
                parts.append(node.text)
            elif node.tag == f'{{{W_NS}}}tab':
                parts.append('\t')
            elif node.tag == f'{{{W_NS}}}br':
                parts.append('\n')
        paragraphs.append(''.join(parts))
    return '\n'.join(paragraphs)


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == '.docx':
        return extract_docx_text(path)
    if suffix in TEXT_SUFFIXES:
        try:
            return path.read_text(encoding='utf-8')
        except UnicodeDecodeError as exc:
            raise InputError(f'material is not UTF-8 text: {path.name}') from exc
    raise InputError(f'unsupported material type for text extraction: {path.name}')


def evidence_source(item: str) -> str:
    return item.split('#', 1)[0].strip()


def split_locator(locator: str) -> tuple[str, str | None]:
    if '#' not in locator:
        return locator.strip(), None
    source, fragment = locator.split('#', 1)
    return source.strip(), fragment.strip()


def line_offsets(text: str, line_number: int) -> tuple[int, int] | None:
    lines = text.splitlines(keepends=True)
    if line_number < 1 or line_number > len(lines):
        return None
    start = sum(len(line) for line in lines[:line_number - 1])
    end = start + len(lines[line_number - 1].rstrip('\r\n'))
    return start, end


def locator_range(locator: str, source_text: str | None) -> tuple[bool, str | None, tuple[int, int] | None]:
    """Validate common line/range/character locators; return the covered range."""
    _, fragment = split_locator(locator)
    if fragment is None:
        if source_text is None:
            return False, 'source text is unavailable for locator validation', None
        return True, None, (0, len(source_text))
    if not fragment:
        return False, 'empty locator fragment after #', None
    if source_text is None:
        return False, 'source text is unavailable for locator validation', None

    match = re.fullmatch(r'L(\d+)(?:-L?(\d+))?', fragment, re.I)
    if match:
        start_line = int(match.group(1))
        end_line = int(match.group(2) or match.group(1))
        if start_line < 1 or end_line < start_line:
            return False, f'invalid line range: {fragment}', None
        start = line_offsets(source_text, start_line)
        end = line_offsets(source_text, end_line)
        if start is None or end is None:
            return False, f'line range exceeds source length: {fragment}', None
        return True, None, (start[0], end[1])

    match = re.fullmatch(r'L(\d+):(\d+)(?:-L(\d+):(\d+))?', fragment, re.I)
    if match:
        start_line, start_col = int(match.group(1)), int(match.group(2))
        end_line, end_col = int(match.group(3) or match.group(1)), int(match.group(4) or match.group(2))
        if start_line < 1 or end_line < start_line or start_col < 1 or end_col < 1:
            return False, f'invalid line/position range: {fragment}', None
        start_bounds = line_offsets(source_text, start_line)
        end_bounds = line_offsets(source_text, end_line)
        if start_bounds is None or end_bounds is None:
            return False, f'line range exceeds source length: {fragment}', None
        if start_col > start_bounds[1] - start_bounds[0] + 1 or end_col > end_bounds[1] - end_bounds[0] + 1:
            return False, f'character position exceeds line length: {fragment}', None
        start = start_bounds[0] + start_col - 1
        end = end_bounds[0] + end_col - 1
        if end < start:
            return False, f'invalid line/position range: {fragment}', None
        return True, None, (start, end)

    match = re.fullmatch(r'C(\d+)(?:-C?(\d+))?', fragment, re.I)
    if match:
        start = int(match.group(1))
        end = int(match.group(2) or match.group(1))
        if start < 1 or end < start or end > len(source_text):
            return False, f'character range exceeds source length: {fragment}', None
        return True, None, (start - 1, end)

    return False, f'unrecognized or invalid locator fragment: #{fragment}', None


def normalize_match_text(text: str) -> str:
    """Normalize presentation differences while preserving scientific meaning."""
    superscripts = str.maketrans({
        '⁰': '^0', '¹': '^1', '²': '^2', '³': '^3', '⁴': '^4',
        '⁵': '^5', '⁶': '^6', '⁷': '^7', '⁸': '^8', '⁹': '^9',
        '⁻': '^-', '⁺': '^+',
    })
    text = text.translate(superscripts)
    text = unicodedata.normalize('NFKC', text)
    text = text.replace('μ', 'u').replace('µ', 'u').lower()
    output: list[str] = []
    for index, char in enumerate(text):
        if char.isspace():
            output.append(' ')
        elif char.isalnum():
            output.append(char)
        elif char in '<>≤≥≠=±%°×/→^':
            output.append(char)
        elif char in '−–—':
            output.append('-')
        elif char == '.' and index > 0 and index + 1 < len(text) and text[index - 1].isdigit() and text[index + 1].isdigit():
            output.append('.')
        elif char == '+':
            output.append('+')
        elif char == '-':
            previous_is_digit = index > 0 and text[index - 1].isdigit()
            next_is_digit = index + 1 < len(text) and text[index + 1].isdigit()
            if previous_is_digit or next_is_digit:
                output.append('-')
        elif char == '·':
            output.append('.')
    normalized = ''.join(output)
    normalized = re.sub(r'\s*([<>≤≥≠=±%°×/→^+\-])\s*', r'\1', normalized)
    return ' '.join(normalized.split())


def canonical_number(token: str) -> str:
    try:
        value = Decimal(token)
    except InvalidOperation:
        return token
    if value == 0:
        return '0'
    rendered = format(value, 'f')
    if '.' in rendered:
        rendered = rendered.rstrip('0').rstrip('.')
    return rendered


def scientific_tokens(text: str) -> dict[str, set[str]]:
    normalized = normalize_match_text(text)
    numbers = {
        canonical_number(token)
        for token in re.findall(r'(?<![a-z0-9])[+-]?\d+(?:\.\d+)?(?:e[+-]?\d+)?', normalized)
    }
    comparators = set(re.findall(r'<=|>=|<|>|≤|≥|≠|=', normalized))
    units: set[str] = set()
    for match in re.finditer(r'(?<![a-z0-9])[+-]?\d+(?:\.\d+)?(?:e[+-]?\d+)?\s*([a-z]+(?:/[a-z]+)?|°c|%)', normalized):
        unit = match.group(1)
        if unit and unit not in UNIT_STOPWORDS:
            units.add(unit)
    return {'numbers': numbers, 'units': units, 'comparators': comparators}


def protected_source_supported(text: str, locator: str, get_source_text: Callable[[str], str | None]) -> tuple[bool, str | None]:
    source = evidence_source(locator)
    source_text = get_source_text(source)
    valid, warning, covered = locator_range(locator, source_text)
    if not valid or source_text is None or covered is None:
        return False, warning or 'protected source could not be validated'
    covered_text = source_text[covered[0]:covered[1]]
    normalized_text = normalize_match_text(text)
    normalized_source = normalize_match_text(covered_text)
    if normalized_text and normalized_text in normalized_source:
        return True, None
    return False, 'protected text is not a verbatim or normalized-contained phrase in the cited source range'


def discover_output_contract(case: dict[str, object], materials: Path, material_names: set[str]) -> tuple[object, str | None, list[str]]:
    contract = case.get('output_contract', case.get('output_contract_fields'))
    source = 'case.json' if contract is not None else None
    if contract is None:
        for name in ('output-contract.json', 'output_contract.json'):
            if name in material_names:
                try:
                    contract = read_json(materials / name)
                    source = name
                except InputError as exc:
                    return None, name, [str(exc)]
                break
    if isinstance(contract, str):
        declared_source = contract
        candidate = materials / contract
        if candidate.exists() and candidate.suffix.lower() == '.json':
            try:
                contract = read_json(candidate)
                source = declared_source
            except InputError as exc:
                return contract, source, [str(exc)]
        else:
            try:
                contract = json.loads(contract)
            except json.JSONDecodeError:
                return contract, source, ['output_contract was present but no JSON field list could be recovered']
    return contract, source, []


def output_contract_fields(contract: object) -> list[str]:
    if isinstance(contract, list):
        return [item for item in contract if isinstance(item, str) and item.strip()]
    if isinstance(contract, dict):
        for key in ('required_fields', 'fields'):
            value = contract.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, str) and item.strip()]
            if isinstance(value, dict):
                return [str(item) for item in value]
        return [str(key) for key in contract if key not in {'version', 'metadata', 'notes'}]
    return []


def output_contract_default(contract: object, field: str) -> object:
    if isinstance(contract, dict) and field in contract:
        specification = contract[field]
        if isinstance(specification, dict) and 'default' in specification:
            return specification['default']
    return None


def field_exists(payload: dict[str, object], field: str) -> bool:
    current: object = payload
    for part in field.split('.'):
        if not isinstance(current, dict) or part not in current:
            return False
        current = current[part]
    return True


def set_missing_field(payload: dict[str, object], field: str, value: object) -> None:
    parts = field.split('.')
    current = payload
    for part in parts[:-1]:
        nested = current.get(part)
        if not isinstance(nested, dict):
            nested = {}
            current[part] = nested
        current = nested
    current[parts[-1]] = value


def validate_plan(
    plan: dict[str, object],
    original_text: str,
    material_names: set[str],
    get_source_text: Callable[[str], str | None],
) -> dict[str, object]:
    revised_text = require_string(plan.get('revised_text'), 'plan.revised_text', allow_empty=True)
    status = require_string(plan.get('status'), 'plan.status')
    if status not in {'success', 'partial', 'failed'}:
        raise InputError('plan.status must be success, partial, or failed')
    uncertainties = require_string_list(plan.get('uncertainties'), 'plan.uncertainties')
    if status == 'partial' and not uncertainties:
        raise InputError('partial results require at least one uncertainty')
    if status == 'failed' and not uncertainties:
        raise InputError('failed results require at least one uncertainty')
    warnings: list[str] = []

    raw_changes = plan.get('changes')
    if not isinstance(raw_changes, list):
        raise InputError('plan.changes must be a list')
    changes: list[dict[str, object]] = []
    seen_ids: set[str] = set()
    spans: list[tuple[int, int, str]] = []
    for index, raw in enumerate(raw_changes):
        change = require_object(raw, f'plan.changes[{index}]')
        change_id = require_string(change.get('id'), f'plan.changes[{index}].id')
        if change_id in seen_ids:
            raise InputError(f'duplicate change id: {change_id}')
        seen_ids.add(change_id)
        original_span = require_string(change.get('original_span'), f'{change_id}.original_span')
        revised_span = require_string(change.get('revised_span'), f'{change_id}.revised_span', allow_empty=True)
        reason = require_string(change.get('reason'), f'{change_id}.reason')
        evidence = require_string_list(change.get('evidence'), f'{change_id}.evidence')
        evidence_checks: list[dict[str, object]] = []
        evidence_texts: list[str] = []
        for item in evidence:
            source = evidence_source(item)
            if source != 'case.json' and source not in material_names:
                raise InputError(f'{change_id} evidence source is not a supplied material: {source}')
            source_text = get_source_text(source)
            valid, warning, covered = locator_range(item, source_text)
            evidence_checks.append({'locator': item, 'source': source, 'valid': valid, 'warning': warning})
            if valid and source_text is not None and covered is not None:
                evidence_texts.append(source_text[covered[0]:covered[1]])
            else:
                warnings.append(f'{change_id} evidence anchor invalid: {warning}')
                uncertainties.append(f'{change_id} evidence anchor requires review: {item}')
        original_tokens = scientific_tokens(original_span)
        revised_tokens = scientific_tokens(revised_span)
        evidence_token_sets = [scientific_tokens(text) for text in evidence_texts]
        scientific_token_checks: list[dict[str, object]] = []
        for kind in ('numbers', 'units', 'comparators'):
            for token in sorted(revised_tokens[kind] - original_tokens[kind]):
                supported = any(token in tokens[kind] for tokens in evidence_token_sets)
                check = {'kind': kind, 'token': token, 'supported': supported}
                if not supported:
                    check['warning'] = f'{kind} token {token!r} is not locatable in the cited source range'
                    warnings.append(f'{change_id} {kind} token lacks source support: {token}')
                    uncertainties.append(f'{change_id} introduces or changes {kind} token {token!r}, but the cited source range does not support it.')
                scientific_token_checks.append(check)
        start = original_text.find(original_span)
        if start < 0:
            raise InputError(f'{change_id} original_span is not present in original_text')
        if original_text.find(original_span, start + 1) >= 0:
            raise InputError(f'{change_id} original_span is ambiguous; include more context')
        end = start + len(original_span)
        spans.append((start, end, change_id))
        changes.append({
            'id': change_id,
            'original_span': original_span,
            'revised_span': revised_span,
            'reason': reason,
            'evidence': evidence,
            'evidence_checks': evidence_checks,
            'scientific_token_checks': scientific_token_checks,
        })

    spans.sort()
    for previous, current in zip(spans, spans[1:]):
        if current[0] < previous[1]:
            raise InputError(f'overlapping change spans: {previous[2]} and {current[2]}')

    raw_protected = plan.get('protected_items')
    if not isinstance(raw_protected, list):
        raise InputError('plan.protected_items must be a list')
    protected: list[dict[str, object]] = []
    for index, raw in enumerate(raw_protected):
        item = require_object(raw, f'plan.protected_items[{index}]')
        text = require_string(item.get('text'), f'plan.protected_items[{index}].text')
        source = require_string(item.get('source'), f'plan.protected_items[{index}].source')
        source_name = evidence_source(source)
        if source_name != 'case.json' and source_name not in material_names:
            raise InputError(f'protected item source is not a supplied material: {source_name}')
        exact_present = text in revised_text
        equivalent_present = normalize_match_text(text) in normalize_match_text(revised_text)
        if not equivalent_present:
            raise InputError(f'protected item is missing from revised_text: {text[:60]}')
        if not exact_present:
            warnings.append(f'protected item is present only in normalized equivalent form: {text[:60]}')
            uncertainties.append(f'protected item declaration differs from revised_text by case or punctuation: {text[:60]}')
        supported, warning = protected_source_supported(text, source, get_source_text)
        protected.append({
            'text': text,
            'source': source,
            'valid': supported,
            'warning': warning,
            'present_in_revision': exact_present,
            'equivalent_match': equivalent_present,
        })
        if not supported:
            warnings.append(f'protected item source invalid: {warning}')
            uncertainties.append(f'protected item source requires review: {text[:60]}')
    if not protected:
        warnings.append('no protected items were declared')
        uncertainties.append('No protected items were declared, so necessary limits and locked content could not be verified.')

    if status != 'failed':
        reconstructed = original_text
        for start, end, change_id in sorted(spans, reverse=True):
            change = next(item for item in changes if item['id'] == change_id)
            reconstructed = reconstructed[:start] + str(change['revised_span']) + reconstructed[end:]
        if reconstructed != revised_text:
            raise InputError('revised_text contains differences not accounted for by plan.changes')
        if not revised_text.strip():
            raise InputError('success/partial results require non-empty revised_text')

    if warnings and status == 'success':
        status = 'partial'
    if warnings and not uncertainties:
        uncertainties.append('One or more evidence or protection checks require review.')

    evidence: list[dict[str, object]] = []
    for change in changes:
        for check in change['evidence_checks']:
            evidence.append({'change_id': change['id'], **check})

    return {
        'revised_text': revised_text,
        'changes': changes,
        'protected_items': protected,
        'evidence': evidence,
        'status': status,
        'uncertainties': uncertainties,
        'warnings': warnings,
    }


def render_changes(validated: dict[str, object]) -> str:
    lines = ['# Major changes and evidence', '']
    changes = validated['changes']
    if not changes:
        lines.append('No changes were necessary; the original text was retained.')
    for change in changes:
        lines.extend([
            f"## {change['id']}",
            '',
            f"- Original span: {change['original_span']}",
            f"- Revised span: {change['revised_span'] or '(deleted)'}",
            f"- Reason: {change['reason']}",
        ])
        for check in change['evidence_checks']:
            suffix = '' if check['valid'] else f" [invalid: {check['warning']}]"
            lines.append(f"- Evidence: {check['locator']}{suffix}")
        for check in change['scientific_token_checks']:
            suffix = '' if check['supported'] else f" [unsupported: {check['warning']}]"
            lines.append(f"- Scientific token: {check['kind']} {check['token']}{suffix}")
        lines.append('')
    lines.extend(['# Protected items', ''])
    for item in validated['protected_items']:
        suffix = '' if item['valid'] else f" [invalid: {item['warning']}]"
        if not item['present_in_revision']:
            suffix += ' [normalized equivalent only; review case/punctuation]'
        lines.append(f"- {item['text']} — {item['source']}{suffix}")
    if validated['warnings']:
        lines.extend(['', '# Warnings', ''])
        lines.extend(f'- {warning}' for warning in validated['warnings'])
    return '\n'.join(lines).rstrip() + '\n'


def command_inspect(args: argparse.Namespace) -> int:
    case = require_object(read_json(Path(args.case)), 'case JSON')
    case_id = case_id_from(case)
    materials = Path(args.materials)
    files = material_files(materials)
    max_bytes = args.max_input_bytes
    documents: list[dict[str, object]] = []
    for path in files:
        size = path.stat().st_size
        if size > max_bytes:
            raise InputError(f'material exceeds max_input_bytes: {path.name}')
        relative = path.relative_to(materials).as_posix()
        item: dict[str, object] = {
            'path': relative,
            'bytes': size,
            'sha256': file_sha256(path),
            'extractable': path.suffix.lower() in TEXT_SUFFIXES | {'.docx'},
        }
        if item['extractable']:
            item['text'] = extract_text(path)
        documents.append(item)
    print(json.dumps({'case_id': case_id, 'documents': documents}, ensure_ascii=False, indent=2))
    return 0


def command_build(args: argparse.Namespace) -> int:
    case_path = Path(args.case)
    case = require_object(read_json(case_path), 'case JSON')
    case_id = case_id_from(case)
    materials = Path(args.materials)
    files = material_files(materials)
    material_names = {path.relative_to(materials).as_posix() for path in files}
    plan_path = Path(args.plan)
    plan = require_object(read_json(plan_path), 'edit plan')
    original_text = require_string(plan.get('original_text'), 'plan.original_text')
    if len(original_text.encode('utf-8')) > args.max_input_bytes:
        raise InputError('original_text exceeds max_input_bytes')

    source_cache: dict[str, str | None] = {'case.json': case_path.read_text(encoding='utf-8')}

    def get_source_text(source: str) -> str | None:
        if source in source_cache:
            return source_cache[source]
        path = materials / source
        if path.suffix.lower() not in TEXT_SUFFIXES | {'.docx'}:
            source_cache[source] = None
        else:
            source_cache[source] = extract_text(path)
        return source_cache[source]

    original_material_bound = bool(args.original_material)
    if original_material_bound:
        if args.original_material not in material_names:
            raise InputError('original_material is not a supplied material')
        extracted = extract_text(materials / args.original_material).rstrip('\r\n')
        if extracted != original_text.rstrip('\r\n'):
            raise InputError('plan.original_text does not match the supplied original material')

    validated = validate_plan(plan, original_text, material_names, get_source_text)
    warnings = list(validated['warnings'])
    uncertainties = list(validated['uncertainties'])
    if not original_material_bound:
        warning = 'original_material_bound=false: plan.original_text was not compared with a supplied original material'
        warnings.append(warning)
        uncertainties.append('Original material binding was omitted; the complete original text could not be verified against the supplied manuscript.')
        if validated['status'] == 'success':
            validated['status'] = 'partial'

    contract, contract_source, contract_warnings = discover_output_contract(case, materials, material_names)
    warnings.extend(contract_warnings)
    uncertainties.extend(contract_warnings)
    if contract_warnings and validated['status'] == 'success':
        validated['status'] = 'partial'

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    revised_text = str(validated['revised_text'])
    (output / 'revised.md').write_text(revised_text, encoding='utf-8')
    (output / 'changes.md').write_text(render_changes(validated), encoding='utf-8')
    input_hashes = {
        'case.json': file_sha256(case_path),
        'plan.json': file_sha256(plan_path),
        'materials': {name: file_sha256(materials / name) for name in sorted(material_names)},
    }
    result: dict[str, object] = {
        'case_id': case_id,
        'result': {
            'text': revised_text,
            'changes': validated['changes'],
            'protected_items': validated['protected_items'],
        },
        'evidence': validated['evidence'],
        'status': validated['status'],
        'uncertainties': uncertainties,
        'metadata': {
            'skill_version': VERSION,
            'input_sha256': input_hashes,
            'original_material_bound': original_material_bound,
            'output_contract': contract,
            'output_contract_source': contract_source,
            'note': 'Status and evidence are supplied by the calling agent; this tool validates and packages them.',
        },
    }
    missing_contract_fields: list[str] = []
    for field in output_contract_fields(contract):
        if field_exists(result, field):
            continue
        set_missing_field(result, field, output_contract_default(contract, field))
        missing_contract_fields.append(field)
        warning = f"output_contract field could not be populated and was set explicitly: {field}"
        warnings.append(warning)
        uncertainties.append(f'{field} was required by the discovered output_contract but no value was available; it is recorded as null or its declared default.')
    if missing_contract_fields and result['status'] == 'success':
        result['status'] = 'partial'

    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    protected_items_present = bool(validated['protected_items']) and all(
        item['present_in_revision'] or item['equivalent_match'] for item in validated['protected_items']
    )
    evidence_sources_supplied = all(
        check['source'] == 'case.json' or check['source'] in material_names
        for change in validated['changes'] for check in change['evidence_checks']
    )
    scientific_tokens_supported = all(
        check['supported'] for change in validated['changes'] for check in change['scientific_token_checks']
    )
    qa = {
        'passed': not warnings,
        'checks': {
            'candidate_changes_account_for_all_text_differences': validated['status'] != 'failed',
            'protected_items_present': protected_items_present,
            'protected_item_sources_valid': all(item['valid'] for item in validated['protected_items']),
            'evidence_anchors_valid': all(item['valid'] for item in validated['evidence']),
            'evidence_sources_are_supplied_materials': evidence_sources_supplied,
            'scientific_tokens_supported': scientific_tokens_supported,
            'output_contract_fields_present': not missing_contract_fields,
            'original_material_bound': original_material_bound,
            'result_text_matches_revised_file': (output / 'revised.md').read_text(encoding='utf-8') == result['result']['text'],
            'status_is_allowed': result['status'] in {'success', 'partial', 'failed'},
        },
        'warnings': warnings,
        'output_sha256': {
            'revised.md': file_sha256(output / 'revised.md'),
            'changes.md': file_sha256(output / 'changes.md'),
            'result.json': file_sha256(output / 'result.json'),
        },
    }
    (output / 'qa.json').write_text(json.dumps(qa, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'case_id': case_id, 'status': result['status'], 'output': str(output), 'changes': len(validated['changes']), 'warnings': len(warnings)}, ensure_ascii=False))
    return 3 if result['status'] == 'failed' else 0


def command_render(args: argparse.Namespace) -> int:
    result = require_object(read_json(Path(args.result)), 'result JSON')
    result_object = result.get('result')
    if not isinstance(result_object, dict):
        raise InputError('result.result must be an object containing text')
    if 'text' not in result_object:
        raise InputError('result.text is missing')
    text = result_object['text']
    if not isinstance(text, str):
        raise InputError('result.text must be a string')
    if text:
        sys.stdout.write(text)
        if not text.endswith('\n'):
            sys.stdout.write('\n')
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Evidence-bound defensive-expression editing helper')
    subparsers = parser.add_subparsers(dest='command', required=True)
    inspect_parser = subparsers.add_parser('inspect', help='List and extract supplied materials')
    inspect_parser.add_argument('--case', required=True)
    inspect_parser.add_argument('--materials', required=True)
    inspect_parser.add_argument('--max-input-bytes', type=int, default=5_000_000)
    inspect_parser.set_defaults(func=command_inspect)
    build_parser = subparsers.add_parser('build', help='Validate an edit plan and export result files')
    build_parser.add_argument('--case', required=True)
    build_parser.add_argument('--materials', required=True)
    build_parser.add_argument('--plan', required=True)
    build_parser.add_argument('--original-material')
    build_parser.add_argument('--output', required=True)
    build_parser.add_argument('--max-input-bytes', type=int, default=5_000_000)
    build_parser.set_defaults(func=command_build)
    render_parser = subparsers.add_parser('render', help='Print the complete revised discussion for the final response')
    render_parser.add_argument('--result', required=True)
    render_parser.set_defaults(func=command_render)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return int(args.func(args))
    except InputError as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())

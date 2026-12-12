#!/usr/bin/env python3
"""Validate context-bound candidate judgments; never classifies or rewrites prose."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Callable
import xml.etree.ElementTree as ET

VERSION = '1.1.0'
TEXT_SUFFIXES = {'.md', '.txt', '.json', '.yaml', '.yml', '.toml', '.csv', '.tex'}
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
VERDICTS = {'应修改', '应保留'}
STATUSES = {'success', 'partial', 'unable_to_determine', 'failed'}
ALLOWED_JUDGMENT_KEYS = {
    'candidate_id', 'original_span', 'observed_feature', 'verdict',
    'contextual_function', 'evidence', 'handling_direction',
}
REWRITE_MARKERS = (
    'replacement', 'rewrite', 'revisedtext', 'rewrittentext',
    'editedtext', 'newtext', 'suggestedtext', 'proposedtext',
)


class InputError(Exception):
    """Expected invalid input with a stable exit code."""


def file_sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        raise InputError(f'could not read file for hashing: {path.name}') from exc


def read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError as exc:
        raise InputError(f'missing JSON file: {path.name}') from exc
    except UnicodeDecodeError as exc:
        raise InputError(f'JSON file is not UTF-8: {path.name}') from exc
    except OSError as exc:
        raise InputError(f'could not read JSON file: {path.name}') from exc
    except json.JSONDecodeError as exc:
        raise InputError(f'invalid JSON in {path.name}: line {exc.lineno} column {exc.colno}') from exc


def require_object(value: object, label: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise InputError(f'{label} must be a JSON object')
    return value


def require_string(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InputError(f'{label} must be a non-empty string')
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


def resolve_material_path(materials: Path, raw_path: str) -> Path:
    """Resolve a candidate path and confine it to a non-symlink regular file."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise InputError('candidate path must be a non-empty string')
    root = materials.resolve()
    candidate = (root / raw_path).resolve()
    if candidate == root or not candidate.is_relative_to(root):
        raise InputError('candidate path escapes the materials root')
    relative = candidate.relative_to(root)
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise InputError('candidate path contains a symlink')
    if not candidate.is_file():
        raise InputError('candidate path is not a regular file')
    return candidate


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
        except OSError as exc:
            raise InputError(f'could not read material: {path.name}') from exc
    raise InputError(f'unsupported material type for text extraction: {path.name}')


def normalize_candidates(raw: object, original_text: str) -> list[dict[str, str]]:
    if isinstance(raw, dict):
        raw = raw.get('candidates')
    if not isinstance(raw, list) or not raw:
        raise InputError('candidate list must be a non-empty list')
    candidates: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        candidate = require_object(item, f'candidates[{index}]')
        candidate_id = None
        for key in ('id', 'candidate_id', 'candidateId'):
            if isinstance(candidate.get(key), (str, int)) and str(candidate[key]).strip():
                candidate_id = str(candidate[key]).strip()
                break
        if not candidate_id:
            raise InputError(f'candidates[{index}] lacks an id')
        if candidate_id in seen:
            raise InputError(f'duplicate candidate id: {candidate_id}')
        seen.add(candidate_id)
        span = None
        for key in ('original_span', 'span', 'text', 'anchor'):
            if isinstance(candidate.get(key), str) and candidate[key].strip():
                span = candidate[key]
                break
        if not span:
            raise InputError(f'{candidate_id} lacks original_span/span/text/anchor')
        if span not in original_text:
            raise InputError(f'{candidate_id} anchor is not present in the original material')
        trigger = candidate.get('trigger', candidate.get('feature', ''))
        candidates.append({'id': candidate_id, 'original_span': span, 'trigger': str(trigger)})
    return candidates


def load_candidates(case: dict[str, object], materials: Path, explicit: str | None, original_text: str) -> list[dict[str, str]]:
    if explicit:
        path = resolve_material_path(materials, explicit)
        return normalize_candidates(read_json(path), original_text)
    if 'candidates' in case:
        return normalize_candidates(case['candidates'], original_text)
    for key in ('candidates_file', 'candidate_file', 'candidate_list_file'):
        if isinstance(case.get(key), str) and case[key].strip():
            path = resolve_material_path(materials, case[key])
            return normalize_candidates(read_json(path), original_text)
    for name in ('candidates.json', 'candidate-list.json', 'candidates.yaml'):
        path = materials / name
        if path.exists():
            path = resolve_material_path(materials, name)
            if path.suffix == '.json':
                return normalize_candidates(read_json(path), original_text)
            raise InputError('YAML candidate lists require an explicit JSON conversion; no YAML dependency is assumed')
    raise InputError('no candidate list found in case JSON or materials')


def evidence_source(locator: str) -> str:
    return locator.split('#', 1)[0].strip()


def line_offsets(text: str, line_number: int) -> tuple[int, int] | None:
    lines = text.splitlines(keepends=True)
    if line_number < 1 or line_number > len(lines):
        return None
    start = sum(len(line) for line in lines[:line_number - 1])
    end = start + len(lines[line_number - 1].rstrip('\r\n'))
    return start, end


def paragraph_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    offset = 0
    start: int | None = None
    end = 0
    for line in text.splitlines(keepends=True):
        if line.strip():
            if start is None:
                start = offset
            end = offset + len(line.rstrip('\r\n'))
        elif start is not None:
            spans.append((start, end))
            start = None
        offset += len(line)
    if start is not None:
        spans.append((start, end))
    return spans


def locator_range(locator: str, source_text: str | None) -> tuple[bool, str | None, tuple[int, int] | None]:
    _, fragment = evidence_source(locator), locator.split('#', 1)[1].strip() if '#' in locator else None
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

    match = re.fullmatch(r'(?:paragraph|para|p)-?(\d+)', fragment, re.I)
    if match:
        paragraph_number = int(match.group(1))
        spans = paragraph_spans(source_text)
        if paragraph_number < 1 or paragraph_number > len(spans):
            return False, f'paragraph anchor exceeds source length: {fragment}', None
        return True, None, spans[paragraph_number - 1]

    return False, f'unrecognized or invalid locator fragment: #{fragment}', None


def normalize_locked_spans(case: dict[str, object]) -> list[str]:
    present = False
    raw: object = []
    for key in ('locked_spans', 'locked_text', 'locks'):
        if key in case:
            raw = case[key]
            present = True
            break
    if not present:
        return []
    if not isinstance(raw, list):
        raise InputError('locked_spans must be a list')
    spans: list[str] = []
    for index, item in enumerate(raw):
        if isinstance(item, str) and item.strip():
            spans.append(item)
        elif isinstance(item, dict) and isinstance(item.get('text'), str) and item['text'].strip():
            spans.append(item['text'])
        else:
            raise InputError(f'locked_spans[{index}] must be a non-empty string or an object with non-empty text')
    return spans


def normalized_key(key: str) -> str:
    return re.sub(r'[^a-z0-9]', '', key.lower())


def validate_judgments(
    payload: dict[str, object],
    candidates: list[dict[str, str]],
    material_names: set[str],
    locked_spans: list[str],
    get_source_text: Callable[[str], str | None],
) -> dict[str, object]:
    raw_judgments = payload.get('judgments')
    if not isinstance(raw_judgments, list):
        raise InputError('judgments must be a list')
    status = require_string(payload.get('status'), 'status')
    if status not in STATUSES:
        raise InputError('status must be success, partial, unable_to_determine, or failed')
    uncertainties = require_string_list(payload.get('uncertainties'), 'uncertainties')
    if status != 'success' and not uncertainties:
        raise InputError('non-success status requires at least one uncertainty')
    warnings: list[str] = []
    for key in payload:
        if key not in {'judgments', 'status', 'uncertainties'}:
            warnings.append(f'unknown top-level field was ignored: {key}')
            uncertainties.append(f'Unknown top-level field requires review: {key}')

    by_id = {candidate['id']: candidate for candidate in candidates}
    seen: set[str] = set()
    judgments: list[dict[str, object]] = []
    for index, raw in enumerate(raw_judgments):
        item = require_object(raw, f'judgments[{index}]')
        for key in item:
            normalized = normalized_key(str(key))
            if any(marker in normalized for marker in REWRITE_MARKERS):
                raise InputError(f'judgments[{index}] contains rewrite field: {key}')
            if key not in ALLOWED_JUDGMENT_KEYS:
                raise InputError(f'judgments[{index}] contains unknown field: {key}')
        candidate_id = require_string(item.get('candidate_id'), f'judgments[{index}].candidate_id')
        if candidate_id not in by_id:
            raise InputError(f'judgment references a candidate outside the supplied list: {candidate_id}')
        if candidate_id in seen:
            raise InputError(f'duplicate judgment for candidate: {candidate_id}')
        seen.add(candidate_id)
        original_span = require_string(item.get('original_span'), f'{candidate_id}.original_span')
        if original_span != by_id[candidate_id]['original_span']:
            raise InputError(f'{candidate_id} original_span does not match the supplied candidate anchor')
        observed_feature = require_string(item.get('observed_feature'), f'{candidate_id}.observed_feature')
        verdict = require_string(item.get('verdict'), f'{candidate_id}.verdict')
        if verdict not in VERDICTS:
            raise InputError(f'{candidate_id}.verdict must be exactly 应修改 or 应保留')
        if verdict == '应修改' and any(original_span in locked or locked in original_span for locked in locked_spans):
            raise InputError(f'{candidate_id} is inside a locked span and cannot be marked 应修改')
        contextual_function = require_string(item.get('contextual_function'), f'{candidate_id}.contextual_function')
        evidence = require_string_list(item.get('evidence'), f'{candidate_id}.evidence')
        evidence_checks: list[dict[str, object]] = []
        for locator in evidence:
            source = evidence_source(locator)
            if source not in material_names and source != 'case.json':
                raise InputError(f'{candidate_id} evidence source is not supplied: {source}')
            valid, warning, _ = locator_range(locator, get_source_text(source))
            evidence_checks.append({'locator': locator, 'valid': valid, 'warning': warning})
            if not valid:
                warnings.append(f'{candidate_id} evidence anchor invalid: {warning}')
                uncertainties.append(f'{candidate_id} evidence anchor requires review: {locator}')
        handling_direction = require_string(item.get('handling_direction'), f'{candidate_id}.handling_direction')
        judgments.append({
            'candidate_id': candidate_id,
            'original_span': original_span,
            'observed_feature': observed_feature,
            'verdict': verdict,
            'contextual_function': contextual_function,
            'evidence': evidence,
            'evidence_checks': evidence_checks,
            'handling_direction': handling_direction,
        })

    expected_order = [candidate['id'] for candidate in candidates]
    actual_order = [item['candidate_id'] for item in judgments]
    if actual_order != expected_order:
        missing = [item for item in expected_order if item not in seen]
        extra = [item for item in actual_order if item not in by_id]
        raise InputError(f'judgments must cover every candidate in input order; missing={missing}, extra={extra}')

    if warnings and status == 'success':
        status = 'partial'
    if warnings and not uncertainties:
        uncertainties.append('One or more evidence or schema checks require review.')

    evidence: list[dict[str, object]] = []
    for item in judgments:
        for check in item['evidence_checks']:
            evidence.append({'candidate_id': item['candidate_id'], **check})
    return {'judgments': judgments, 'evidence': evidence, 'status': status, 'uncertainties': uncertainties, 'warnings': warnings}


def render_markdown(validated: dict[str, object]) -> str:
    lines = ['# Candidate context judgments', '']
    for item in validated['judgments']:
        lines.extend([
            f"## {item['candidate_id']} — {item['verdict']}",
            '',
            f"- Original span: {item['original_span']}",
            f"- Observed feature: {item['observed_feature']}",
            f"- Contextual function: {item['contextual_function']}",
        ])
        for check in item['evidence_checks']:
            suffix = '' if check['valid'] else f" [invalid: {check['warning']}]"
            lines.append(f"- Evidence: {check['locator']}{suffix}")
        lines.extend([f"- Handling direction: {item['handling_direction']}", ''])
    if validated['warnings']:
        lines.extend(['# Warnings', ''])
        lines.extend(f'- {warning}' for warning in validated['warnings'])
    return '\n'.join(lines).rstrip() + '\n'


def discover_output_contract(case: dict[str, object], materials: Path, material_names: set[str]) -> tuple[object, str | None, list[str]]:
    contract = case.get('output_contract', case.get('output_contract_fields'))
    source = 'case.json' if contract is not None else None
    if contract is None:
        for name in ('output-contract.json', 'output_contract.json'):
            if name in material_names:
                try:
                    contract = read_json(resolve_material_path(materials, name))
                    source = name
                except InputError as exc:
                    return None, name, [str(exc)]
                break
    if isinstance(contract, str):
        declared_source = contract
        try:
            path = resolve_material_path(materials, contract)
            contract = read_json(path)
            source = declared_source
        except InputError as exc:
            return contract, source, [str(exc)]
    return contract, source, []


def output_contract_fields(contract: object) -> list[str]:
    if isinstance(contract, list):
        return [item for item in contract if isinstance(item, str) and item.strip()]
    if isinstance(contract, dict):
        for key in ('required_result_fields', 'required_fields', 'fields'):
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


def set_missing_field(payload: dict[str, object], field: str, value: object) -> tuple[bool, str | None]:
    """Set a missing dotted field without replacing an existing non-dict node."""
    parts = field.split('.')
    current = payload
    for index, part in enumerate(parts[:-1]):
        if part not in current:
            current[part] = {}
        else:
            nested = current[part]
            if not isinstance(nested, dict):
                node_path = '.'.join(parts[:index + 1])
                return False, f"intermediate node '{node_path}' is {type(nested).__name__}, not dict"
        current = current[part]
    current[parts[-1]] = value
    return True, None


def command_inspect(args: argparse.Namespace) -> int:
    case = require_object(read_json(Path(args.case)), 'case JSON')
    case_id = case_id_from(case)
    materials = Path(args.materials)
    files = material_files(materials)
    documents: list[dict[str, object]] = []
    original_text = ''
    for path in files:
        relative = path.relative_to(materials).as_posix()
        if path.stat().st_size > args.max_input_bytes:
            raise InputError(f'material exceeds max_input_bytes: {relative}')
        extractable = path.suffix.lower() in TEXT_SUFFIXES | {'.docx'}
        item: dict[str, object] = {'path': relative, 'bytes': path.stat().st_size, 'sha256': file_sha256(path), 'extractable': extractable}
        if extractable:
            text = extract_text(path)
            item['text'] = text
            if relative == args.original_material:
                original_text = text
        documents.append(item)
    candidates = load_candidates(case, materials, args.candidates, original_text) if original_text else []
    print(json.dumps({'case_id': case_id, 'documents': documents, 'candidates': candidates}, ensure_ascii=False, indent=2))
    return 0


def command_build(args: argparse.Namespace) -> int:
    case_path = Path(args.case)
    case = require_object(read_json(case_path), 'case JSON')
    case_id = case_id_from(case)
    materials = Path(args.materials)
    files = material_files(materials)
    material_names = {path.relative_to(materials).as_posix() for path in files}
    if not args.original_material:
        raise InputError('--original-material is required to verify candidate anchors')
    if args.original_material not in material_names:
        raise InputError('original_material is not a supplied material')
    original_text = extract_text(materials / args.original_material)
    if len(original_text.encode('utf-8')) > args.max_input_bytes:
        raise InputError('original material exceeds max_input_bytes')
    candidates = load_candidates(case, materials, args.candidates, original_text)
    judgments_path = Path(args.judgments)
    payload = require_object(read_json(judgments_path), 'judgments JSON')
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

    validated = validate_judgments(payload, candidates, material_names, normalize_locked_spans(case), get_source_text)
    warnings = list(validated['warnings'])
    uncertainties = list(validated['uncertainties'])
    limitations: list[str] = []
    if warnings and validated['status'] == 'success':
        validated['status'] = 'partial'

    contract, contract_source, contract_warnings = discover_output_contract(case, materials, material_names)
    warnings.extend(contract_warnings)
    uncertainties.extend(contract_warnings)
    limitations.extend(contract_warnings)
    if contract_warnings and validated['status'] == 'success':
        validated['status'] = 'partial'

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'judgments.md').write_text(render_markdown(validated), encoding='utf-8')
    result: dict[str, object] = {
        'case_id': case_id,
        'result': validated['judgments'],
        'evidence': validated['evidence'],
        'status': validated['status'],
        'uncertainties': uncertainties,
        'limitations': limitations,
        'metadata': {
            'skill_version': VERSION,
            'input_sha256': {
                'case.json': file_sha256(case_path),
                'judgments.json': file_sha256(judgments_path),
                'materials': {name: file_sha256(materials / name) for name in sorted(material_names)},
            },
            'output_contract': contract,
            'output_contract_source': contract_source,
            'note': 'Judgments are supplied by the calling agent; this tool validates scope, anchors, fields, and packaging.',
        },
    }
    missing_contract_fields: list[str] = []
    for field in output_contract_fields(contract):
        if field_exists(result, field):
            continue
        missing_contract_fields.append(field)
        populated, conflict = set_missing_field(result, field, output_contract_default(contract, field))
        if populated:
            warning = f'output_contract field could not be populated and was set explicitly: {field}'
            limitation = f'{field} was required by the discovered output_contract but no value was available; it is recorded as null or its declared default.'
        else:
            warning = f'output_contract field could not be populated because of an intermediate node type conflict: {field}'
            limitation = f'{field} could not be filled: {conflict}. The existing value was preserved; the main result remains intact.'
        warnings.append(warning)
        uncertainties.append(limitation)
        limitations.append(limitation)
    if missing_contract_fields and result['status'] == 'success':
        result['status'] = 'partial'

    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    qa = {
        'passed': not warnings,
        'checks': {
            'candidate_coverage_exact': True,
            'candidate_order_preserved': True,
            'candidate_ids_unique': True,
            'verdicts_strict_binary': True,
            'anchors_match_original': True,
            'evidence_sources_supplied': True,
            'evidence_anchors_valid': all(item['valid'] for item in validated['evidence']),
            'no_rewrite_or_unknown_judgment_fields': True,
            'locked_spans_valid': True,
            'locked_spans_not_marked_for_revision': True,
            'output_contract_fields_present': not missing_contract_fields,
        },
        'warnings': warnings,
        'limitations': limitations,
        'output_sha256': {'judgments.md': file_sha256(output / 'judgments.md'), 'result.json': file_sha256(output / 'result.json')},
    }
    (output / 'qa.json').write_text(json.dumps(qa, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'case_id': case_id, 'status': result['status'], 'candidate_count': len(candidates), 'output': str(output), 'warnings': len(warnings)}, ensure_ascii=False))
    return 0


def command_build_failure(args: argparse.Namespace, exc: Exception) -> int:
    """Export preserved raw judgments after a build-processing failure.

    Preparation is deliberately best-effort.  The write boundary is outside all
    recovery handlers: an actual output I/O failure propagates and stays nonzero.
    """
    errors = [f'{type(exc).__name__}: {exc}']
    uncertainties = [f'Build could not be fully validated: {type(exc).__name__}: {exc}']
    case: dict[str, object] = {}
    try:
        case = require_object(read_json(Path(args.case)), 'case JSON')
    except (InputError, OSError) as case_exc:
        errors.append(f'case recovery: {case_exc}')
    case_id: str | None = None
    if case:
        try:
            case_id = case_id_from(case)
        except InputError as case_exc:
            errors.append(str(case_exc))

    rows: list[dict[str, object]] = []
    try:
        raw_payload = require_object(read_json(Path(args.judgments)), 'judgments JSON')
        raw_judgments = raw_payload.get('judgments')
        if isinstance(raw_judgments, list):
            for index, raw in enumerate(raw_judgments):
                if not isinstance(raw, dict):
                    uncertainties.append(f'judgments[{index}] was {type(raw).__name__}; no object was available to preserve')
                    continue
                rows.append({key: value for key, value in raw.items() if key in ALLOWED_JUDGMENT_KEYS})
                dropped = sorted(str(key) for key in raw if key not in ALLOWED_JUDGMENT_KEYS)
                if dropped:
                    uncertainties.append(f'judgments[{index}] non-deliverable fields omitted: {", ".join(dropped)}')
        else:
            uncertainties.append('judgments was not a list; no candidate rows could be preserved')
    except (InputError, OSError) as judgment_exc:
        errors.append(f'judgment recovery: {judgment_exc}')

    materials = Path(args.materials)
    material_names: set[str] = set()
    try:
        material_names = {path.relative_to(materials).as_posix() for path in material_files(materials)}
    except InputError as material_exc:
        uncertainties.append(f'Material inventory unavailable during failure export: {material_exc}')
    contract = case.get('output_contract', case.get('output_contract_fields')) if case else None
    contract_source = 'case.json' if contract is not None else None
    if case and material_names:
        try:
            contract, contract_source, contract_warnings = discover_output_contract(case, materials, material_names)
            uncertainties.extend(contract_warnings)
        except Exception as contract_exc:
            uncertainties.append(f'Output contract recovery failed: {type(contract_exc).__name__}: {contract_exc}')

    evidence: list[dict[str, object]] = []
    for row in rows:
        raw_evidence = row.get('evidence')
        if isinstance(raw_evidence, list):
            evidence.extend({
                'candidate_id': row.get('candidate_id'), 'locator': locator, 'valid': None,
            } for locator in raw_evidence)
    result: dict[str, object] = {
        'case_id': case_id,
        'result': rows,
        'evidence': evidence,
        'status': 'failed',
        'uncertainties': uncertainties,
        'limitations': list(uncertainties),
        'metadata': {
            'skill_version': VERSION,
            'output_contract': contract,
            'output_contract_source': contract_source,
            'note': 'Failure export preserves existing allowed judgment fields without assigning or correcting verdicts; checks are incomplete.',
        },
    }
    missing_contract_fields: list[str] = []
    for field in output_contract_fields(contract):
        if field_exists(result, field):
            continue
        missing_contract_fields.append(field)
        populated, conflict = set_missing_field(result, field, output_contract_default(contract, field))
        if conflict:
            uncertainties.append(f'Could not populate output_contract field {field}: {conflict}')
    if missing_contract_fields:
        uncertainties.append('Fields unavailable after build failure: ' + ', '.join(missing_contract_fields))

    lines = ['# Best-available candidate judgments — FAILED VALIDATION', '']
    for index, row in enumerate(rows):
        lines.append(f"## Row {index + 1}: {row.get('candidate_id', 'candidate id unavailable')}")
        lines.append('')
        for key, value in row.items():
            lines.append(f'- {key}: {json.dumps(value, ensure_ascii=False)}')
        lines.append('')
    lines.extend(['# Errors', ''] + [f'- {message}' for message in errors])
    markdown = '\n'.join(lines).rstrip() + '\n'
    qa = {
        'passed': False,
        'checks': {
            'candidate_coverage_exact': None,
            'candidate_order_preserved': None,
            'candidate_ids_unique': None,
            'verdicts_strict_binary': None,
            'anchors_match_original': None,
            'evidence_sources_supplied': None,
            'evidence_anchors_valid': None,
            'no_rewrite_or_unknown_judgment_fields': None,
            'locked_spans_valid': None,
            'locked_spans_not_marked_for_revision': None,
            'output_contract_fields_present': not missing_contract_fields,
        },
        'errors': errors,
        'warnings': [],
        'limitations': uncertainties,
        'output_contract_missing_fields': missing_contract_fields,
    }

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'judgments.md').write_text(markdown, encoding='utf-8')
    (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (output / 'qa.json').write_text(json.dumps(qa, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'case_id': case_id, 'status': 'failed', 'candidate_rows_preserved': len(rows), 'output': str(output)}, ensure_ascii=False))
    return 0


def command_render(args: argparse.Namespace) -> int:
    result = require_object(read_json(Path(args.result)), 'result JSON')
    rows = result.get('result')
    if not isinstance(rows, list):
        raise InputError('result.result must be a list')
    for row in rows:
        item = require_object(row, 'result row')
        print(f"{item.get('candidate_id')} — {item.get('verdict')}")
        print(f"功能：{item.get('contextual_function')}")
        print(f"依据：{', '.join(item.get('evidence', []))}")
        print(f"方向：{item.get('handling_direction')}")
        print()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Context-bound candidate judgment helper')
    subparsers = parser.add_subparsers(dest='command', required=True)
    inspect_parser = subparsers.add_parser('inspect', help='List materials, extract text, and normalize candidates')
    inspect_parser.add_argument('--case', required=True)
    inspect_parser.add_argument('--materials', required=True)
    inspect_parser.add_argument('--original-material')
    inspect_parser.add_argument('--candidates')
    inspect_parser.add_argument('--max-input-bytes', type=int, default=5_000_000)
    inspect_parser.set_defaults(func=command_inspect)
    build_parser = subparsers.add_parser('build', help='Validate judgments and export result files')
    build_parser.add_argument('--case', required=True)
    build_parser.add_argument('--materials', required=True)
    build_parser.add_argument('--judgments', required=True)
    build_parser.add_argument('--original-material', required=True)
    build_parser.add_argument('--candidates')
    build_parser.add_argument('--output', required=True)
    build_parser.add_argument('--max-input-bytes', type=int, default=5_000_000)
    build_parser.set_defaults(func=command_build)
    render_parser = subparsers.add_parser('render', help='Print the per-candidate judgments')
    render_parser.add_argument('--result', required=True)
    render_parser.set_defaults(func=command_render)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return int(args.func(args))
    except InputError as exc:
        if args.command == 'build':
            return command_build_failure(args, exc)
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    except (UnicodeDecodeError, OSError) as exc:
        print(json.dumps({'status': 'failed', 'error': f'UTF-8/IO failure: {exc}'}, ensure_ascii=False), file=sys.stderr)
        return 2
    except Exception as exc:
        if args.command == 'build':
            return command_build_failure(args, exc)
        raise


if __name__ == '__main__':
    raise SystemExit(main())

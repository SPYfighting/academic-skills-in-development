#!/usr/bin/env python3
"""Deterministic, workorder-driven cleaning with cell and row evidence.

Only operations explicitly present in the plan are performed. Missing, sentinel,
invalid, out-of-QC, unknown-unit, and conflicting duplicate values are never
imputed. Decimal is used instead of binary floating point for unit conversion.
"""
import argparse
import csv
import io
import json
import os
import platform
import re
import shutil
import sys
import unicodedata
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN
from pathlib import Path

from delivery_audit import write_delivery_audit
from discover import contract_fields, decode, find_contract, read_json, sha256

LEDGER_COLUMNS = [
    "event_id", "source", "row_number", "column", "original_value", "action",
    "result_value", "rule", "reason", "needs_review", "review_code", "duplicate_key",
]
FORBIDDEN_ACTIONS = {"impute", "mean_impute", "median_impute", "mode_impute", "interpolate"}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2,
                                    sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(str(temporary), str(path))


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    os.replace(str(temporary), str(path))


def write_csv(path, headers, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: csv_value(row.get(key, "")) for key in headers})
    os.replace(str(temporary), str(path))


def csv_value(value):
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def safe_path(root, relative):
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError("path must be relative and remain inside its root: " + str(relative))
    resolved = (root / candidate).resolve()
    if resolved != root and root not in resolved.parents:
        raise ValueError("path escapes root: " + str(relative))
    return resolved


def canonical_decimal(value):
    if value == 0:
        return "0"
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def normalized_key_text(value, transforms):
    text = "" if value is None else str(value)
    for transform in transforms:
        if transform == "trim":
            text = text.strip()
        elif transform == "casefold":
            text = text.casefold()
        elif transform == "unicode_nfkc":
            text = unicodedata.normalize("NFKC", text)
        else:
            raise ValueError("unsupported duplicate-key transform: " + transform)
    return text


def normalized_token(value):
    return re.sub(r"[^a-z0-9]+", "", str(value).lower())


class Cleaner:
    def __init__(self, input_root, work, output, plan, case, contract):
        self.input_root = input_root
        self.work = work
        self.output = output
        self.plan = plan
        self.case = case
        self.contract = contract
        self.case_id = str(case.get("case_id") or case.get("caseId") or case.get("id") or "unknown_case")
        self.ledger = []
        self.pending_events = []
        self.errors = []
        self.source_results = []
        self.cleaned_paths = {}
        self.lineage = []
        self.quality = {}
        self.result = {}
        self.qa = {}

    def event(self, source, row_number, column, original, action, result, rule, reason,
              needs_review=False, review_code="", duplicate_key=""):
        item = {
            "event_id": "E" + str(len(self.ledger) + 1).zfill(6),
            "source": source,
            "row_number": row_number,
            "column": column,
            "original_value": original,
            "action": action,
            "result_value": result,
            "rule": rule,
            "reason": reason,
            "needs_review": bool(needs_review),
            "review_code": review_code,
            "duplicate_key": duplicate_key,
        }
        self.ledger.append(item)
        if needs_review:
            self.pending_events.append(item)
        return item

    def read_source(self, spec):
        source_id = str(spec["id"])
        if str(spec.get("role", "")).startswith("REVIEW_REQUIRED"):
            raise ValueError("unreviewed discovery candidate; confirm source role and remove REVIEW_REQUIRED")
        path = safe_path(self.input_root, spec["path"])
        if path.is_symlink() or not path.is_file():
            raise ValueError("source is absent or is a symlink: " + spec["path"])
        original_hash = sha256(path)
        snapshot = safe_path(self.work / "original_snapshot", spec["path"])
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(str(path), str(snapshot))
        if sha256(snapshot) != original_hash:
            raise IOError("snapshot hash mismatch")
        text, detected_encoding = decode(path.read_bytes())
        requested_encoding = spec.get("encoding")
        if requested_encoding:
            text = path.read_bytes().decode(requested_encoding)
            detected_encoding = requested_encoding
        delimiter = spec.get("delimiter")
        if not delimiter:
            if str(spec.get("format", "")).lower() == "tsv" or path.suffix.lower() == ".tsv":
                delimiter = "\t"
            else:
                try:
                    delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",\t;|").delimiter
                except csv.Error:
                    delimiter = ","
        raw_rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
        if not raw_rows:
            raise ValueError("empty source has no header")
        raw_headers = raw_rows[0]
        header_map = spec.get("header_map") or {}
        headers = [header_map.get(name, name) for name in raw_headers]
        if any(not name for name in headers):
            raise ValueError("blank mapped header")
        duplicates = sorted({name for name in headers if headers.count(name) > 1})
        if duplicates:
            raise ValueError("duplicate mapped headers: " + ", ".join(duplicates))
        for raw_name, mapped_name in sorted(header_map.items()):
            if raw_name not in raw_headers:
                raise ValueError("header_map source does not exist: " + raw_name)
            if raw_name != mapped_name:
                self.event(source_id, 0, "__header__", raw_name, "header_mapped", mapped_name,
                           "sources[].header_map", "explicit storage/encoding repair")
        fields = spec.get("fields") or {}
        if not isinstance(fields, dict) or not fields:
            raise ValueError("fields must be a non-empty object")
        required = []
        unit_controllers = set()
        for output_name, field in fields.items():
            if not field.get("semantic") or field.get("semantic") == "REVIEW_REQUIRED":
                raise ValueError("field semantic must be reviewed against the dictionary: " + output_name)
            field_type = field.get("type", "string")
            if field_type not in {"string", "text", "unit", "decimal", "integer", "number", "numeric"}:
                raise ValueError("unsupported field type for " + output_name + ": " + str(field_type))
            if field_type != "unit":
                required.append(field.get("source_column", output_name))
            unit = field.get("unit") or {}
            if unit.get("source_column"):
                required.append(unit["source_column"])
            if unit.get("output_column"):
                unit_controllers.add(unit["output_column"])
                target_field = fields.get(unit["output_column"])
                if not target_field or target_field.get("type") != "unit":
                    raise ValueError("unit output_column must declare a unit field: " + unit["output_column"])
            qc_by_key = field.get("qc_by_key") or {}
            if qc_by_key.get("source_column"):
                required.append(qc_by_key["source_column"])
        for output_name, field in fields.items():
            if field.get("type") == "unit" and output_name not in unit_controllers:
                raise ValueError("unit field has no numeric controller: " + output_name)
        missing = sorted({name for name in required if name and name not in headers})
        if missing:
            raise ValueError("mapped source columns absent: " + ", ".join(missing))

        records = []
        for row_number, values in enumerate(raw_rows[1:], start=2):
            if not values:
                continue
            if len(values) > len(headers):
                raw = dict(zip(raw_headers, values[:len(raw_headers)]))
                raw["__extra_values__"] = values[len(headers):]
                self.event(source_id, row_number, "__row__", raw, "drop_malformed_row", None,
                           "CSV width", "row has more cells than the header", True, "malformed_row")
                continue
            if len(values) < len(headers):
                values = values + [""] * (len(headers) - len(values))
                self.event(source_id, row_number, "__row__", dict(zip(raw_headers, values)),
                           "pad_short_row", "retained", "CSV width",
                           "short row padded with missing values; no source value inferred", True, "malformed_row")
            raw_display = dict(zip(raw_headers, (values + [""] * len(raw_headers))[:len(raw_headers)]))
            records.append({"_source_row": row_number, "_raw": raw_display,
                            **dict(zip(headers, values))})
        metadata = {
            "id": source_id,
            "path": spec["path"],
            "sha256": original_hash,
            "snapshot": snapshot.relative_to(self.work).as_posix(),
            "encoding": detected_encoding,
            "delimiter": delimiter,
            "input_rows": len(records) + sum(1 for e in self.ledger
                                               if e["source"] == source_id and e["action"] == "drop_malformed_row"),
        }
        return spec, records, metadata

    def qc_rule(self, field, record):
        rule = dict(field.get("qc") or {})
        per_key = field.get("qc_by_key") or {}
        if per_key:
            key = str(record.get(per_key["source_column"], "")).strip()
            specific = (per_key.get("rules") or {}).get(key)
            if specific:
                rule.update(specific)
        return rule

    def clean_numeric(self, source_id, record, output_name, field, output_row):
        row_number = record["_source_row"]
        source_column = field.get("source_column", output_name)
        original = record.get(source_column, "")
        text = str(original).strip()
        encoding_map = field.get("encoding_map") or {}
        mapped = encoding_map.get(text, text)
        encoding_changed = mapped != text
        text = mapped
        sentinels = field.get("sentinels") or {}
        unit_spec = field.get("unit") or {}
        unit_output = unit_spec.get("output_column")
        unit_source = unit_spec.get("source_column")
        raw_unit = str(record.get(unit_source, "")).strip() if unit_source else str(unit_spec.get("source_unit", ""))
        aliases = unit_spec.get("aliases") or {}
        source_unit = aliases.get(raw_unit, raw_unit)
        if unit_output and raw_unit != source_unit:
            self.event(source_id, row_number, unit_output, raw_unit, "unit_encoding_normalized",
                       source_unit, "fields." + output_name + ".unit.aliases",
                       "explicit alias; no encoding guess")
        if text == "" or text in sentinels:
            meaning = sentinels.get(text, "source_blank")
            action = "source_blank" if text == "" and text not in sentinels else "sentinel_to_missing"
            output_row[output_name] = ""
            if unit_output:
                output_row[unit_output] = ""
            self.event(source_id, row_number, output_name, original, action, "",
                       "fields." + output_name + ".sentinels", meaning)
            if unit_output and raw_unit:
                self.event(source_id, row_number, unit_output, raw_unit, "unit_cleared_with_value", "",
                           "fields." + output_name + ".unit", "source value is missing/invalid")
            return
        try:
            number = Decimal(text)
            if not number.is_finite():
                raise InvalidOperation("non-finite number")
            if field.get("type") == "integer" and number != number.to_integral_value():
                raise InvalidOperation("non-integral value for integer field")
        except (InvalidOperation, ValueError):
            output_row[output_name] = ""
            if unit_output:
                output_row[unit_output] = ""
                if raw_unit:
                    self.event(source_id, row_number, unit_output, raw_unit, "unit_cleared_with_value", "",
                               "fields." + output_name + ".unit", "source value is not numeric")
            self.event(source_id, row_number, output_name, original, "invalid_numeric_to_missing", "",
                       "fields." + output_name + ".type", "not a finite numeric source value; not imputed",
                       True, "invalid_numeric")
            return

        actions = []
        if encoding_changed:
            actions.append("encoding_normalized")
        factor = Decimal("1")
        target_unit = unit_spec.get("target")
        if unit_spec:
            if not target_unit or not source_unit:
                output_row[output_name] = ""
                if unit_output:
                    output_row[unit_output] = ""
                    if raw_unit:
                        self.event(source_id, row_number, unit_output, raw_unit, "unit_cleared_with_value", "",
                                   "fields." + output_name + ".unit", "unit cannot be validated")
                self.event(source_id, row_number, output_name, original, "unknown_unit_to_missing", "",
                           "fields." + output_name + ".unit", "unit absent or target unspecified; not converted",
                           True, "unknown_unit")
                return
            factors = unit_spec.get("factors") or {}
            if source_unit not in factors:
                output_row[output_name] = ""
                if unit_output:
                    output_row[unit_output] = ""
                    if raw_unit:
                        self.event(source_id, row_number, unit_output, raw_unit, "unit_cleared_with_value", "",
                                   "fields." + output_name + ".unit", "unit cannot be validated")
                self.event(source_id, row_number, output_name, original, "unknown_unit_to_missing", "",
                           "fields." + output_name + ".unit", "unlisted source unit: " + source_unit,
                           True, "unknown_unit")
                return
            factor = Decimal(str(factors[source_unit]))
            number = number * factor
            if source_unit != target_unit or factor != 1:
                actions.append("unit_converted")
            if unit_output:
                output_row[unit_output] = target_unit
                if raw_unit != target_unit:
                    self.event(source_id, row_number, unit_output, raw_unit, "unit_converted", target_unit,
                               "fields." + output_name + ".unit", "factor=" + canonical_decimal(factor))
        if "decimal_places" in field:
            places = int(field["decimal_places"])
            quantum = Decimal("1").scaleb(-places)
            number = number.quantize(quantum, rounding=field.get("rounding", ROUND_HALF_EVEN))
            actions.append("explicitly_rounded")
        result = canonical_decimal(number)
        qc = self.qc_rule(field, record)
        violation = []
        if "min" in qc:
            minimum = Decimal(str(qc["min"]))
            if number < minimum or (number == minimum and qc.get("min_inclusive") is False):
                violation.append("min=" + str(qc["min"]))
        if "max" in qc:
            maximum = Decimal(str(qc["max"]))
            if number > maximum or (number == maximum and qc.get("max_inclusive") is False):
                violation.append("max=" + str(qc["max"]))
        if "allowed" in qc and result not in [str(item) for item in qc["allowed"]]:
            violation.append("not in allowed list")
        if violation:
            on_violation = qc.get("on_violation", "null")
            if on_violation not in {"null", "flag"}:
                raise ValueError("qc.on_violation must be null or flag")
            output_row[output_name] = result if on_violation == "flag" else ""
            if unit_output and on_violation == "null":
                output_row[unit_output] = ""
                if raw_unit:
                    self.event(source_id, row_number, unit_output, raw_unit, "unit_cleared_with_value", "",
                               "fields." + output_name + ".unit", "value failed QC")
            self.event(source_id, row_number, output_name, original,
                       "qc_flagged" if on_violation == "flag" else "qc_invalid_to_missing",
                       output_row[output_name], "fields." + output_name + ".qc/qc_by_key",
                       "; ".join(violation) + "; no replacement inferred", True, "qc_violation")
            return
        output_row[output_name] = result
        if result != str(original) or actions:
            if not actions:
                actions.append("numeric_canonicalized")
            self.event(source_id, row_number, output_name, original, "+".join(actions), result,
                       "fields." + output_name, "deterministic Decimal conversion")

    def clean_string(self, source_id, record, output_name, field, output_row):
        row_number = record["_source_row"]
        source_column = field.get("source_column", output_name)
        original = record.get(source_column, "")
        text = str(original)
        actions = []
        for transform in field.get("transforms", []):
            if transform == "trim":
                text = text.strip()
            elif transform == "casefold":
                text = text.casefold()
            elif transform == "unicode_nfkc":
                text = unicodedata.normalize("NFKC", text)
            else:
                raise ValueError("unsupported string transform: " + transform)
            actions.append(transform)
        mapped = (field.get("encoding_map") or {}).get(text, text)
        if mapped != text:
            actions.append("encoding_normalized")
            text = mapped
        value_mapped = (field.get("value_map") or {}).get(text, text)
        if value_mapped != text:
            actions.append("value_mapped")
            text = value_mapped
        sentinels = field.get("sentinels") or {}
        if text == "" or text in sentinels:
            output_row[output_name] = ""
            meaning = sentinels.get(text, "source_blank")
            self.event(source_id, row_number, output_name, original,
                       "source_blank" if text == "" and text not in sentinels else "sentinel_to_missing",
                       "", "fields." + output_name + ".sentinels", meaning)
            return
        allowed = field.get("allowed_values")
        if allowed is not None and text not in allowed:
            on_violation = field.get("on_violation", "null")
            output_row[output_name] = text if on_violation == "flag" else ""
            self.event(source_id, row_number, output_name, original, "semantic_invalid", output_row[output_name],
                       "fields." + output_name + ".allowed_values", "outside dictionary values", True,
                       "semantic_invalid")
            return
        output_row[output_name] = text
        if text != str(original):
            self.event(source_id, row_number, output_name, original, "+".join(actions or ["value_mapped"]),
                       text, "fields." + output_name, "explicit text normalization")

    def apply_duplicates(self, spec, records, cleaned_rows):
        source_id = spec["id"]
        retained = set(range(len(records)))
        for rule_index, rule in enumerate(spec.get("duplicates") or []):
            keys = rule.get("keys") or []
            if not keys:
                raise ValueError("duplicate rule keys cannot be empty")
            for key in keys:
                if key not in spec["fields"]:
                    raise ValueError("duplicate key is not an output field: " + key)
            transforms = rule.get("normalize", [])
            groups = defaultdict(list)
            for index, record in enumerate(records):
                if index not in retained:
                    continue
                values = [normalized_key_text(cleaned_rows[index].get(key, ""), transforms) for key in keys]
                if any(value == "" for value in values):
                    self.event(source_id, record["_source_row"], "__row__", record["_raw"],
                               "duplicate_key_missing", "retained", "duplicates[" + str(rule_index) + "]",
                               "blank real key; no duplicate inference", True, "duplicate_key_missing")
                    continue
                groups[json.dumps(values, ensure_ascii=False)].append(index)
            action = rule.get("action", "flag")
            if action not in {"flag", "drop"}:
                raise ValueError("duplicate action must be flag or drop")
            if rule.get("keep", "first") not in {"first", "last"}:
                raise ValueError("duplicate keep must be first or last")
            if rule.get("conflicts", "review") not in {"review", "drop"}:
                raise ValueError("duplicate conflicts must be review or drop")
            latest_events = {(event["row_number"], event["column"]): event for event in self.ledger
                             if event["source"] == source_id and event["column"] not in {"__row__", "__header__"}}

            def duplicate_signature(index):
                signature = dict(cleaned_rows[index])
                for column, value in signature.items():
                    if value != "":
                        continue
                    event = latest_events.get((records[index]["_source_row"], column))
                    if event:
                        signature[column] = {"cleaned": "", "original": event["original_value"],
                                             "action": event["action"], "reason": event["reason"]}
                return json.dumps(signature, ensure_ascii=False, sort_keys=True)

            for key_text, indexes in sorted(groups.items(), key=lambda item: min(item[1])):
                if len(indexes) < 2:
                    continue
                keep = rule.get("keep", "first")
                keeper = indexes[0] if keep == "first" else indexes[-1]
                signatures = {duplicate_signature(index) for index in indexes}
                conflict = len(signatures) > 1
                review_conflict = conflict and rule.get("conflicts", "review") == "review"
                if action == "flag" or review_conflict:
                    for index in indexes:
                        self.event(source_id, records[index]["_source_row"], "__row__", records[index]["_raw"],
                                   "duplicate_conflict" if conflict else "duplicate_candidate", "retained",
                                   "duplicates[" + str(rule_index) + "]",
                                   "same declared key; " + ("conflicting values" if conflict else "identical cleaned values"),
                                   True, "duplicate_conflict" if conflict else "duplicate_candidate", key_text)
                    continue
                for index in indexes:
                    if index == keeper:
                        continue
                    retained.remove(index)
                    self.event(source_id, records[index]["_source_row"], "__row__", records[index]["_raw"],
                               "drop_duplicate", None, "duplicates[" + str(rule_index) + "]",
                               "authorized keep=" + keep + "; duplicate key=" + key_text, False, "", key_text)
        return [index for index in range(len(records)) if index in retained]

    def process_source(self, spec):
        spec, records, metadata = self.read_source(spec)
        cleaned_rows = []
        for record in records:
            output_row = {}
            for output_name, field in spec["fields"].items():
                if field.get("type") == "unit":
                    continue
                if field.get("type") in {"decimal", "integer", "number", "numeric"}:
                    self.clean_numeric(spec["id"], record, output_name, field, output_row)
                else:
                    self.clean_string(spec["id"], record, output_name, field, output_row)
            cleaned_rows.append(output_row)
        retained_indexes = self.apply_duplicates(spec, records, cleaned_rows)
        headers = list(spec["fields"])
        output_rows = [cleaned_rows[index] for index in retained_indexes]
        relative = Path("cleaned") / (spec["id"] + ".csv")
        destination = safe_path(self.output, relative)
        write_csv(destination, headers, output_rows)
        self.cleaned_paths[spec["id"]] = relative.as_posix()
        for output_index, source_index in enumerate(retained_indexes, start=1):
            self.lineage.append({"source": spec["id"], "source_row": records[source_index]["_source_row"],
                                 "output_row": output_index, "output_path": relative.as_posix()})
        metadata.update({"output_rows": len(output_rows), "cleaned_path": relative.as_posix(),
                         "columns": headers})
        self.source_results.append(metadata)

    def manual_review(self):
        grouped = {}
        for event in self.pending_events:
            key = (event["source"], event["column"], event["action"], event["review_code"], event["reason"])
            if key not in grouped:
                grouped[key] = {"code": event["review_code"], "source": event["source"],
                                "column": event["column"], "action": event["action"],
                                "reason": event["reason"], "rows": [], "event_ids": []}
            grouped[key]["rows"].append(event["row_number"])
            grouped[key]["event_ids"].append(event["event_id"])
        return list(grouped.values())

    def compute_quality(self):
        """Recompute quality evidence from the cleaned tables and the final ledger.

        Additive sections (the existing schema and keys are unchanged):

        * ``issue_summary`` - one block per output column with the four required
          categories ``missing`` / ``anomaly`` / ``format_conversion`` /
          ``duplicate_key_participation`` plus ``uncategorized``. Every key is
          always present and zero-filled (``event_count`` 0, ``cell_count`` 0,
          ``affected_rows``/``event_ids``/``actions``/``reasons``/``rules``/
          ``review_codes`` empty), so coverage is explicit.
        * ``duplicate_groups`` - per source duplicate key groups reconstructed
          from ``__row__`` ledger events (``key_fields``, ``key``, ``rows``,
          ``kept``, ``dropped``, ``conflict``, ``event_ids``).
        * ``consistency`` - non-blocking self-check. ``blocking`` is always
          ``false``; problems only append warnings and never raise or touch
          ``self.errors``.

        Counting rules: an ``action`` such as
        ``"encoding_normalized+unit_converted"`` is split on ``+`` before it is
        classified, so one ledger event may carry several actions.
        ``event_count`` is the number of ledger events (after that split a
        composite event still counts once) and always equals
        ``len(event_ids)``. ``cell_count`` is the number of distinct
        ``(row_number, column)`` cells, so two actions on one cell, or a
        unit-column mirror of a value-column conversion, count once.
        ``unit_cleared_with_value`` and unit-column ``unit_converted`` /
        ``unit_encoding_normalized`` mirrors of a recorded value conversion are
        kept as ``consequence`` evidence and excluded from the primary counts,
        so four missing cells stay four primary events (plus four consequences)
        instead of eight, and one conversion is not reported three times.

        ``blank_fraction`` keeps its original meaning: ``output_blank /
        output_rows``, the share of blank cells in the cleaned output. It is not
        a missingness rate; raw reasons (``not_detected``, ``not_reported``, QC,
        unit and numeric reasons) remain in ``issue_summary.missing.reasons``,
        and ``blank_fraction_is_missingness_rate`` is ``false``.
        """
        categories = ("missing", "anomaly", "format_conversion",
                      "duplicate_key_participation")
        missing_actions = {"source_blank", "sentinel_to_missing", "invalid_numeric_to_missing",
                           "unknown_unit_to_missing", "qc_invalid_to_missing",
                           "unit_cleared_with_value"}
        anomaly_actions = {"qc_flagged", "semantic_invalid", "duplicate_key_missing",
                           "drop_malformed_row", "pad_short_row"}
        format_actions = {"trim", "casefold", "unicode_nfkc", "encoding_normalized",
                          "value_mapped", "numeric_canonicalized", "explicitly_rounded",
                          "unit_converted", "unit_encoding_normalized", "header_mapped"}
        duplicate_actions = {"duplicate_candidate", "duplicate_conflict", "drop_duplicate"}
        known_actions = missing_actions | anomaly_actions | format_actions | duplicate_actions

        def split_actions(action):
            return [part.strip() for part in str(action).split("+") if part.strip()]

        def category_for(action):
            if action in missing_actions:
                return "missing"
            if action in anomaly_actions:
                return "anomaly"
            if action in format_actions:
                return "format_conversion"
            if action in duplicate_actions:
                return "duplicate_key_participation"
            return None

        specs = {}
        for spec in self.plan.get("sources") or []:
            if isinstance(spec, dict) and spec.get("id") is not None:
                specs[str(spec["id"])] = spec
        controllers = {}
        for source_id, spec in specs.items():
            mapping = {}
            for name, field in (spec.get("fields") or {}).items():
                unit = field.get("unit") or {}
                if unit.get("output_column"):
                    mapping[str(unit["output_column"])] = str(name)
            controllers[source_id] = mapping
        value_conversion_cells = set()
        for event in self.ledger:
            if "unit_converted" in split_actions(event["action"]):
                value_conversion_cells.add((str(event["source"]), event["row_number"],
                                            str(event["column"])))
        columns_by_source = {str(item["id"]): [str(column) for column in item["columns"]]
                             for item in self.source_results}

        def key_fields_for(source_id, rule_text):
            match = re.fullmatch(r"duplicates\[(\d+)\]", str(rule_text or ""))
            rules = (specs.get(source_id) or {}).get("duplicates") or []
            if not match:
                return []
            index = int(match.group(1))
            if index >= len(rules):
                return []
            return [str(key) for key in rules[index].get("keys") or []]

        def attributed(event):
            """Return (target columns, category, consequence flag) for one event."""
            actions = split_actions(event["action"])
            if any(action not in known_actions for action in actions):
                category = "uncategorized"
            else:
                found = {category_for(action) for action in actions}
                category = found.pop() if len(found) == 1 and None not in found else "uncategorized"
            source_id = str(event["source"])
            column = str(event["column"])
            columns = columns_by_source.get(source_id, [])
            if column in columns:
                targets = [column]
            elif (column == "__header__" and event["action"] == "header_mapped"
                  and str(event["result_value"]) in columns):
                targets = [str(event["result_value"])]
            elif column == "__row__":
                targets = [key for key in key_fields_for(source_id, event["rule"])
                           if key in columns]
            else:
                targets = []
            consequence = False
            if category != "uncategorized":
                if "unit_cleared_with_value" in actions:
                    consequence = True
                elif (column in controllers.get(source_id, {})
                      and any(item in {"unit_converted", "unit_encoding_normalized"}
                              for item in actions)):
                    controller = controllers[source_id][column]
                    if (event["source"], event["row_number"], controller) in value_conversion_cells:
                        consequence = True
            return targets, category, consequence

        def summarize(events):
            event_ids = sorted({event["event_id"] for event in events})
            return {
                "event_count": len(event_ids),
                "cell_count": len({(event["row_number"], str(event["column"]))
                                   for event in events}),
                "affected_rows": sorted({event["row_number"] for event in events}),
                "event_ids": event_ids,
                "actions": sorted({action for event in events
                                   for action in split_actions(event["action"])}),
                "reasons": sorted({str(event["reason"]) for event in events
                                   if event["reason"] not in (None, "")}),
                "rules": sorted({str(event["rule"]) for event in events
                                 if event["rule"] not in (None, "")}),
                "review_codes": sorted({str(event["review_code"]) for event in events
                                        if event["review_code"]}),
            }

        def build_groups(source_id):
            grouped = {}
            for event in self.ledger:
                if str(event["source"]) != source_id or str(event["column"]) != "__row__":
                    continue
                if not event["duplicate_key"]:
                    continue
                grouped.setdefault((str(event["rule"]), str(event["duplicate_key"])),
                                   []).append(event)
            table_rows = []
            metadata = next((item for item in self.source_results
                             if str(item["id"]) == source_id), None)
            if metadata:
                try:
                    with (self.output / metadata["cleaned_path"]).open(
                            "r", encoding="utf-8", newline="") as handle:
                        table = list(csv.DictReader(handle))
                    lineage = [item for item in self.lineage
                               if str(item["source"]) == source_id]
                    table_rows = [(lineage[index]["source_row"], row)
                                  for index, row in enumerate(table) if index < len(lineage)]
                except Exception:
                    table_rows = []
            ordered = sorted(grouped.items(),
                             key=lambda item: (min(event["row_number"] for event in item[1]),
                                               item[0][0], item[0][1]))
            groups = []
            for (rule, key_text), events in ordered:
                key_fields = key_fields_for(source_id, rule)
                match = re.fullmatch(r"duplicates\[(\d+)\]", rule)
                rules = (specs.get(source_id) or {}).get("duplicates") or []
                transforms = []
                if match and int(match.group(1)) < len(rules):
                    transforms = rules[int(match.group(1))].get("normalize", []) or []
                rows = {event["row_number"] for event in events}
                for source_row, row in table_rows:
                    if source_row is None or not key_fields:
                        continue
                    values = [normalized_key_text(row.get(field, ""), transforms)
                              for field in key_fields]
                    if json.dumps(values, ensure_ascii=False) == key_text:
                        rows.add(source_row)
                rows = sorted(rows)
                dropped = sorted({event["row_number"] for event in events
                                  if event["action"] == "drop_duplicate"})
                try:
                    key = json.loads(key_text)
                except (TypeError, ValueError):
                    key = key_text
                groups.append({
                    "rule": rule,
                    "key_fields": key_fields,
                    "key": key,
                    "rows": rows,
                    "kept": [row for row in rows if row not in dropped],
                    "dropped": dropped,
                    "conflict": any(event["action"] == "duplicate_conflict" for event in events),
                    "event_ids": sorted({event["event_id"] for event in events}),
                })
            return {"group_count": len(groups), "groups": groups}

        def build_consistency(report):
            warnings = []
            checks = []

            def check(name, passed, detail):
                checks.append({"name": name, "passed": bool(passed), "detail": detail})
                if not passed:
                    warnings.append(name + ": " + detail)

            ledger_by_id = {event["event_id"]: event for event in self.ledger}
            expected = {}
            for event in self.ledger:
                targets, category, consequence = attributed(event)
                for column in targets:
                    slot = expected.setdefault((str(event["source"]), column, category),
                                               {"primary": [], "consequence": []})
                    slot["consequence" if consequence else "primary"].append(event["event_id"])
            for slot in expected.values():
                slot["primary"].sort()
                slot["consequence"].sort()

            id_problems = []
            count_problems = []
            set_problems = []
            row_problems = []
            for source_report in report.get("sources", []):
                source_id = str(source_report["id"])
                for column, field_report in source_report["fields"].items():
                    summary = field_report["issue_summary"]
                    for category in categories + ("uncategorized",):
                        item = summary[category]
                        ids = item["event_ids"]
                        if item["event_count"] != len(ids) or len(ids) != len(set(ids)):
                            count_problems.append(source_id + "/" + column + "/" + category)
                        if item["consequence_event_count"] != len(item["consequence_event_ids"]):
                            count_problems.append(source_id + "/" + column + "/" + category + "/consequence")
                        rows = []
                        for event_id in ids:
                            event = ledger_by_id.get(event_id)
                            if event is None:
                                id_problems.append(event_id + ":absent")
                                continue
                            rows.append(event["row_number"])
                            event_targets, event_category, unused = attributed(event)
                            if str(event["source"]) != source_id:
                                id_problems.append(event_id + ":source")
                            elif column not in event_targets:
                                id_problems.append(event_id + ":column")
                            elif event_category != category:
                                id_problems.append(event_id + ":category")
                        if sorted(set(rows)) != item["affected_rows"]:
                            row_problems.append(source_id + "/" + column + "/" + category)
                        slot = expected.get((source_id, column, category),
                                            {"primary": [], "consequence": []})
                        if slot["primary"] != ids or slot["consequence"] != item["consequence_event_ids"]:
                            set_problems.append(source_id + "/" + column + "/" + category)
            check("issue_event_ids_resolve", not id_problems,
                  "problems=" + ",".join(id_problems[:20]))
            check("issue_event_count_matches_event_ids", not count_problems,
                  "problems=" + ",".join(count_problems[:20]))
            check("issue_events_match_ledger_attribution", not set_problems,
                  "problems=" + ",".join(set_problems[:20]))
            check("issue_affected_rows_match_ledger", not row_problems,
                  "problems=" + ",".join(row_problems[:20]))

            blank_problems = []
            for source_report in report.get("sources", []):
                try:
                    with (self.output / source_report["cleaned_path"]).open(
                            "r", encoding="utf-8", newline="") as handle:
                        rows = list(csv.DictReader(handle))
                except Exception as exc:
                    blank_problems.append(str(source_report["id"]) + ":"
                                          + type(exc).__name__)
                    continue
                if len(rows) != source_report["output_rows_recomputed"]:
                    blank_problems.append(str(source_report["id"]) + ":row_count")
                for column, field_report in source_report["fields"].items():
                    blank = sum(1 for row in rows if row.get(column, "") == "")
                    if blank != field_report["output_blank"]:
                        blank_problems.append(str(source_report["id"]) + ":" + column
                                              + ":output_blank")
                    if len(rows) - blank != field_report["output_nonblank"]:
                        blank_problems.append(str(source_report["id"]) + ":" + column
                                              + ":output_nonblank")
            check("output_blank_matches_cleaned_table", not blank_problems,
                  "problems=" + ",".join(blank_problems[:20]))

            group_problems = []
            for source_report in report.get("sources", []):
                source_id = str(source_report["id"])
                grouped = {}
                for event in self.ledger:
                    if (str(event["source"]) == source_id and str(event["column"]) == "__row__"
                            and event["duplicate_key"]):
                        grouped.setdefault((str(event["rule"]), str(event["duplicate_key"])),
                                           []).append(event)
                groups_report = source_report["duplicate_groups"]
                if groups_report["group_count"] != len(groups_report["groups"]):
                    group_problems.append(source_id + ":group_count")
                if groups_report["group_count"] != len(grouped):
                    group_problems.append(source_id + ":groups_vs_ledger")
                if len({key for unused, key in grouped}) != source_report["duplicate_groups_in_ledger"]:
                    group_problems.append(source_id + ":distinct_keys_vs_ledger")
                for group in groups_report["groups"]:
                    events = [ledger_by_id[event_id] for event_id in group["event_ids"]
                              if event_id in ledger_by_id]
                    if not {event["row_number"] for event in events}.issubset(set(group["rows"])):
                        group_problems.append(source_id + ":rows")
                    if sorted({event["row_number"] for event in events
                               if event["action"] == "drop_duplicate"}) != group["dropped"]:
                        group_problems.append(source_id + ":dropped")
                    if [row for row in group["rows"] if row not in group["dropped"]] != group["kept"]:
                        group_problems.append(source_id + ":kept")
                    if any(event["action"] == "duplicate_conflict" for event in events) != group["conflict"]:
                        group_problems.append(source_id + ":conflict")
            check("duplicate_groups_match_ledger", not group_problems,
                  "problems=" + ",".join(sorted(set(group_problems))[:20]))

            expected_totals = {
                "input_rows": sum(item["input_rows"] for item in report.get("sources", [])),
                "output_rows": sum(item["output_rows_recomputed"]
                                   for item in report.get("sources", [])),
                "ledger_events": len(self.ledger),
                "manual_review_events": len(self.pending_events),
            }
            totals = report.get("totals") or {}
            total_problems = [name for name, value in expected_totals.items()
                              if totals.get(name) != value]
            expected_actions = dict(sorted(Counter(event["action"]
                                                   for event in self.ledger).items()))
            if report.get("actions") != expected_actions:
                total_problems.append("actions")
            check("totals_match_sources", not total_problems,
                  "problems=" + ",".join(total_problems))

            unknown = sorted({action for event in self.ledger
                              for action in split_actions(event["action"])
                              if action not in known_actions})
            check("actions_recognized", not unknown,
                  "uncategorized=" + ",".join(unknown[:20]))
            return {"status": "ok" if not warnings else "warning",
                    "blocking": False,
                    "warnings": warnings[:100],
                    "checks": checks}

        sources = []
        for metadata in self.source_results:
            source_id = metadata["id"]
            path = self.output / metadata["cleaned_path"]
            with path.open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            fields = {}
            for column in metadata["columns"]:
                events = [event for event in self.ledger if event["source"] == source_id and event["column"] == column]
                blank = sum(1 for row in rows if row.get(column, "") == "")
                counts = Counter(event["action"] for event in events)
                fields[column] = {
                    "output_rows": len(rows),
                    "output_nonblank": len(rows) - blank,
                    "output_blank": blank,
                    "blank_fraction": canonical_decimal(Decimal(blank) / Decimal(len(rows))) if rows else "0",
                    "events_by_action": dict(sorted(counts.items())),
                    "event_count": len(events),
                }
            row_events = [event for event in self.ledger if event["source"] == source_id and event["column"] == "__row__"]
            duplicate_keys = {event["duplicate_key"] for event in row_events if event["duplicate_key"]}
            sources.append({
                "id": source_id,
                "cleaned_path": metadata["cleaned_path"],
                "cleaned_sha256": sha256(path),
                "input_rows": metadata["input_rows"],
                "output_rows_recomputed": len(rows),
                "row_reconciliation": metadata["input_rows"] - len(rows),
                "dropped_rows_recomputed": sum(event["action"] in {"drop_duplicate", "drop_malformed_row"}
                                                for event in row_events),
                "duplicate_groups_in_ledger": len(duplicate_keys),
                "fields": fields,
            })
        issue_error = None
        try:
            buckets = {}
            for event in self.ledger:
                targets, category, consequence = attributed(event)
                for column in targets:
                    slot = buckets.setdefault((str(event["source"]), column), {
                        name: {"primary": [], "consequence": []}
                        for name in categories + ("uncategorized",)})
                    slot[category]["consequence" if consequence else "primary"].append(event)
            for source_report in sources:
                source_id = str(source_report["id"])
                for column, field_report in source_report["fields"].items():
                    slot = buckets.get((source_id, column))
                    summary = {}
                    counts = {}
                    for category in categories + ("uncategorized",):
                        primary = summarize((slot or {}).get(category, {}).get("primary", []))
                        consequence = summarize((slot or {}).get(category, {}).get("consequence", []))
                        primary["consequence_event_count"] = consequence["event_count"]
                        primary["consequence_event_ids"] = consequence["event_ids"]
                        primary["consequence_actions"] = consequence["actions"]
                        summary[category] = primary
                        counts[category] = {"events": primary["event_count"],
                                            "cells": primary["cell_count"],
                                            "rows": len(primary["affected_rows"]),
                                            "consequence_events": consequence["event_count"]}
                    field_report["issue_summary"] = summary
                    field_report["issue_counts"] = counts
                    field_report["blank_fraction_is_missingness_rate"] = False
                source_report["duplicate_groups"] = build_groups(source_id)
        except Exception as exc:
            issue_error = type(exc).__name__ + ": " + str(exc)[:300]
            empty = summarize([])
            empty.update({"consequence_event_count": 0, "consequence_event_ids": [],
                          "consequence_actions": []})
            for source_report in sources:
                for column, field_report in source_report["fields"].items():
                    if "issue_summary" not in field_report:
                        field_report["issue_summary"] = {
                            category: json.loads(json.dumps(empty))
                            for category in categories + ("uncategorized",)}
                        field_report["issue_counts"] = {
                            category: {"events": 0, "cells": 0, "rows": 0,
                                       "consequence_events": 0}
                            for category in categories + ("uncategorized",)}
                        field_report["blank_fraction_is_missingness_rate"] = False
                if "duplicate_groups" not in source_report:
                    source_report["duplicate_groups"] = {"group_count": 0, "groups": []}

        action_counts = Counter(event["action"] for event in self.ledger)
        report = {
            "schema_version": "evidence-preserving-quality-report/v1",
            "case_id": self.case_id,
            "derivation": "Counts are recomputed by reading cleaned CSV outputs and the final change ledger; no running narrative counters are used.",
            "sources": sources,
            "totals": {"input_rows": sum(item["input_rows"] for item in sources),
                       "output_rows": sum(item["output_rows_recomputed"] for item in sources),
                       "ledger_events": len(self.ledger),
                       "manual_review_events": len(self.pending_events)},
            "actions": dict(sorted(action_counts.items())),
            "policy": {"population_statistics_inferred": False, "missing_or_invalid_values_imputed": False},
            "issue_derivation": {
                "event_count": "ledger events after splitting composite actions on '+' (one event stays one event)",
                "cell_count": "distinct (row_number, column) cells",
                "consequence_evidence": "unit_cleared_with_value and unit-column mirrors of a recorded value conversion; listed but excluded from primary counts",
                "blank_fraction": "output_blank / output_rows; output emptiness, not a missingness rate",
            },
        }
        if issue_error:
            report["consistency"] = {
                "status": "warning", "blocking": False,
                "warnings": ["issue_summary_build_failed: " + issue_error],
                "checks": [{"name": "issue_summary_build", "passed": False,
                            "detail": issue_error}],
            }
            return report
        if getattr(self, "quality_consistency_verifier", None) is None:
            self.quality_consistency_verifier = build_consistency
        try:
            report["consistency"] = self.quality_consistency_verifier(report)
        except Exception as exc:
            detail = type(exc).__name__ + ": " + str(exc)[:300]
            report["consistency"] = {
                "status": "warning", "blocking": False,
                "warnings": ["consistency_check_failed: " + detail],
                "checks": [{"name": "consistency_check", "passed": False, "detail": detail}],
            }
        return report

    def contract_value(self, name, base):
        explicit = (self.plan.get("contract_values") or {})
        if name in explicit and explicit[name] is not None:
            return explicit[name]
        artifacts = self.plan.get("artifacts") or {}
        if name in artifacts and artifacts[name] is not None:
            return artifacts[name]
        if name in base:
            return base[name]
        token = normalized_token(name)
        cleaned = self.cleaned_paths.get(next(iter(self.cleaned_paths))) if len(self.cleaned_paths) == 1 else dict(self.cleaned_paths)
        if "clean" in token and any(word in token for word in ("data", "table", "csv", "file", "path", "output")):
            return cleaned
        if "quality" in token:
            return "quality_report.json"
        if "lineage" in token:
            return "row_lineage.csv"
        if "ledger" in token or "changelog" in token or token == "changes":
            return "change_ledger.json"
        if "manual" in token or "pending" in token:
            return "manual_review.json" if "file" in token or "path" in token else base["pending_human"]
        if "uncertaint" in token:
            return base["uncertainties"]
        if "qa" in token:
            return "qa.json"
        if "report" in token:
            return "report.md"
        if "source" in token:
            return base["sources"]
        if token == "status":
            return base["status"]
        return None

    def build_result(self, errors, pending, unresolved_pre=None):
        base = {
            "case_id": self.case_id,
            "status": "error" if errors else ("partial" if pending else "ok"),
            "sources": self.source_results,
            "cleaned_data": self.cleaned_paths,
            "artifacts": {
                "quality_report": "quality_report.json",
                "change_ledger": "change_ledger.json",
                "change_ledger_csv": "change_ledger.csv",
                "row_lineage": "row_lineage.csv",
                "manual_review": "manual_review.json",
                "report": "report.md",
                "qa": "qa.json",
            },
            "pending_human": pending,
            "uncertainties": list(self.plan.get("uncertainties") or []),
            "errors": errors,
        }
        base["artifacts"].update(self.plan.get("artifacts") or {})
        unresolved = []
        for name in contract_fields(self.contract):
            value = self.contract_value(name, base)
            base[name] = value
            if value is None or value == "" or value == []:
                unresolved.append(name)
        if unresolved_pre:
            unresolved.extend(name for name in unresolved_pre if name not in unresolved)
        if unresolved and not errors:
            base["status"] = "partial"
        base["unresolved_output_contract_fields"] = unresolved
        return base

    def run_qa(self, pending):
        checks = []

        def check(name, passed, detail):
            checks.append({"name": name, "passed": bool(passed), "detail": detail})

        check("no_forbidden_imputation",
              not any(event["action"] in FORBIDDEN_ACTIONS for event in self.ledger),
              "ledger contains no imputation/interpolation action")
        check("input_unchanged", all(sha256(safe_path(self.input_root, item["path"])) == item["sha256"]
                                      for item in self.source_results),
              "source hashes match the snapshots taken by this run")
        lineage_map = {(item["source"], item["source_row"]): item for item in self.lineage}
        latest_cell_events = {}
        for event in self.ledger:
            if event["column"] not in {"__row__", "__header__"}:
                latest_cell_events[(event["source"], event["row_number"], event["column"])] = event
        mismatches = []
        output_cache = {}
        for event in latest_cell_events.values():
            lineage = lineage_map.get((event["source"], event["row_number"]))
            if not lineage:
                continue
            path = self.output / lineage["output_path"]
            if path not in output_cache:
                with path.open("r", encoding="utf-8", newline="") as handle:
                    output_cache[path] = list(csv.DictReader(handle))
            row = output_cache[path][lineage["output_row"] - 1]
            if event["column"] not in row:
                continue
            actual = row[event["column"]]
            expected = csv_value(event["result_value"])
            if actual != expected:
                mismatches.append(event["event_id"])
        check("ledger_results_match_cleaned_cells", not mismatches,
              "mismatches=" + ",".join(mismatches[:20]))
        recomputation_errors = []
        for report_source in self.quality.get("sources", []):
            with (self.output / report_source["cleaned_path"]).open("r", encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            if len(rows) != report_source["output_rows_recomputed"]:
                recomputation_errors.append(report_source["id"] + ":row_count")
            for column, field_report in report_source["fields"].items():
                blank = sum(row.get(column, "") == "" for row in rows)
                if blank != field_report["output_blank"]:
                    recomputation_errors.append(report_source["id"] + ":" + column)
        check("quality_report_recomputed_from_outputs", not recomputation_errors,
              "errors=" + ",".join(recomputation_errors[:20]))
        row_reconciliation = all(item["row_reconciliation"] == item["dropped_rows_recomputed"]
                                 for item in self.quality.get("sources", []))
        check("row_count_reconciliation", row_reconciliation,
              "input-output difference equals logged malformed/duplicate row drops")
        missing_contract = list(self.result.get("unresolved_output_contract_fields") or [])
        check("output_contract_complete", not missing_contract, "missing=" + ",".join(missing_contract))
        missing_artifacts = []
        for name, value in (self.plan.get("artifacts") or {}).items():
            if isinstance(value, str) and ("/" in value or "." in Path(value).name):
                if not (self.output / value).is_file():
                    missing_artifacts.append(name + "=" + value)
        check("declared_artifacts_exist", not missing_artifacts, "missing=" + ",".join(missing_artifacts))
        failed = [item["name"] for item in checks if not item["passed"]]
        return {"schema_version": "evidence-preserving-qa/v1", "case_id": self.case_id,
                "passed": not failed, "checks": checks,
                "summary": {"checks": len(checks), "failed": failed,
                            "manual_review_groups": len(pending)}}

    def execute(self):
        self.output.mkdir(parents=True, exist_ok=True)
        self.work.mkdir(parents=True, exist_ok=True)
        pending = []
        self.result = self.build_result(["run has not completed"], pending)
        write_json(self.output / "result.json", self.result)
        planned_id = str(self.plan.get("case_id") or self.case_id)
        if planned_id != self.case_id:
            self.errors.append("plan case_id does not match case.json")
        sources = self.plan.get("sources") or []
        if not isinstance(sources, list) or not sources:
            self.errors.append("plan must contain at least one source")
        seen = set()
        for spec in sources:
            try:
                if not isinstance(spec, dict) or not spec.get("id") or not spec.get("path"):
                    raise ValueError("each source requires id and path")
                if spec["id"] in seen:
                    raise ValueError("duplicate source id: " + str(spec["id"]))
                seen.add(spec["id"])
                self.process_source(spec)
            except Exception as exc:
                self.errors.append(str(spec.get("id", "unknown_source")) + ": " +
                                   type(exc).__name__ + ": " + str(exc)[:500])
        write_json(self.output / "change_ledger.json",
                   {"schema_version": "evidence-preserving-change-ledger/v1", "case_id": self.case_id,
                    "events": self.ledger})
        write_csv(self.output / "change_ledger.csv", LEDGER_COLUMNS, self.ledger)
        write_csv(self.output / "row_lineage.csv", ["source", "source_row", "output_row", "output_path"], self.lineage)
        self.quality = self.compute_quality()
        write_json(self.output / "quality_report.json", self.quality)
        pending = self.manual_review()
        write_json(self.output / "manual_review.json", pending)
        unresolved = [] if contract_fields(self.contract) else ["__no_output_contract_discovered__"]
        self.result = self.build_result(self.errors, pending, unresolved)
        write_json(self.output / "result.json", self.result)
        report_lines = [
            "# Cleaning report", "", "Case: `" + self.case_id + "`", "",
            "This report describes only explicit workorder execution. It does not infer population statistics or replace missing/invalid source values.",
            "", "| Source | Input rows | Output rows | Difference |", "|---|---:|---:|---:|",
        ]
        for item in self.quality.get("sources", []):
            report_lines.append("| " + item["id"] + " | " + str(item["input_rows"]) + " | " +
                                str(item["output_rows_recomputed"]) + " | " + str(item["row_reconciliation"]) + " |")
        report_lines.extend(["", "## Actions", ""])
        for action, count in self.quality.get("actions", {}).items():
            report_lines.append("- `" + action + "`: " + str(count))
        report_lines.extend(["", "## Manual confirmation", "",
                             "Groups requiring human confirmation: **" + str(len(pending)) + "**.",
                             "See `manual_review.json`; unresolved source values remain blank or retained only when the explicit QC rule says `flag`.",
                             "", "## Contract and errors", "",
                             "Unresolved output fields: " + (", ".join(self.result["unresolved_output_contract_fields"]) or "none"),
                             "Errors: " + ("; ".join(self.errors) or "none"), ""])
        write_text(self.output / "report.md", "\n".join(report_lines))
        self.qa = self.run_qa(pending)
        write_json(self.output / "qa.json", self.qa)
        if not self.qa["passed"] and not self.errors:
            self.result["status"] = "partial"
        self.result["qa"] = {"passed": self.qa["passed"], **self.qa["summary"]}
        for name in contract_fields(self.contract):
            if normalized_token(name) == "status":
                self.result[name] = self.result["status"]
        write_json(self.output / "result.json", self.result)
        log = [
            "schema=evidence-preserving-cleaning-run/v1",
            "python=" + platform.python_version(),
            "dependencies=Python standard library only",
            "stages=early_partial,snapshot,explicit_transform,duplicates,cleaned_csv,ledger,lineage,quality_recompute,contract,qa",
            "sources=" + str(len(self.source_results)),
            "ledger_events=" + str(len(self.ledger)),
            "manual_review_groups=" + str(len(pending)),
            "qa_passed=" + str(self.qa["passed"]).lower(),
            "status=" + self.result["status"],
            "",
        ]
        write_text(self.output / "run.log", "\n".join(log))
        return self.result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--work", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--plan", required=True)
    args = parser.parse_args()
    input_root = Path(args.input).resolve()
    work = Path(args.work).resolve()
    output = Path(args.output).resolve()
    try:
        case = read_json(input_root / "case.json")
        found = find_contract(case)
        contract = found[0] if found else None
        plan = read_json(Path(args.plan))
        cleaner = Cleaner(input_root, work, output, plan, case, contract)
        result = cleaner.execute()
        write_delivery_audit(output, result, contract)
        print(json.dumps({"status": result["status"], "case_id": result["case_id"],
                          "sources": len(result["sources"]),
                          "manual_review_groups": len(result["pending_human"]),
                          "unresolved_output_contract_fields": result["unresolved_output_contract_fields"],
                          "qa_passed": result["qa"]["passed"] if "qa" in result else False,
                          "errors": result["errors"]}, ensure_ascii=False))
        return 1 if result["status"] == "error" else 0
    except Exception as exc:
        output.mkdir(parents=True, exist_ok=True)
        known_case = case if "case" in locals() and isinstance(case, dict) else {}
        known_contract = contract if "contract" in locals() else None
        failure = Cleaner(input_root, work, output,
                          {"uncertainties": ["Runner failed before completion."]},
                          known_case, known_contract).build_result(
                              [type(exc).__name__ + ": " + str(exc)], [],
                              [] if contract_fields(known_contract) else ["__no_output_contract_discovered__"])
        write_json(output / "result.json", failure)
        write_delivery_audit(output, failure, known_contract)
        print(json.dumps(failure, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())

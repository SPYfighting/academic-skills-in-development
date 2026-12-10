#!/usr/bin/env python3
"""Integration tests on a three-figure synthetic series; no model calls."""
from __future__ import annotations

import argparse
import binascii
import json
import os
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

from contract import load_json, write_json


def png_chunk(kind, payload):
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", binascii.crc32(kind + payload) & 0xFFFFFFFF)


def make_png(path, width=640, height=240):
    """Write a valid synthetic RGB PNG for parser/contract tests only."""
    rows = []
    for y in range(height):
        row = bytearray([255, 255, 255] * width)
        if 30 <= y < 34 or 120 <= y < 124:
            row[:] = bytearray([47, 107, 154] * width)
        rows.append(b"\x00" + bytes(row))
    data = b"\x89PNG\r\n\x1a\n"
    data += png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += png_chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
    data += png_chunk(b"IEND", b"")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(data)


def prepare_positive(example, destination):
    input_dir = destination / "input"
    output_dir = destination / "output"
    shutil.copytree(example / "input", input_dir, dirs_exist_ok=True)
    shutil.copytree(example / "figures", output_dir / "figures", dirs_exist_ok=True)
    for source, target in (("asset_map.json", "asset_map.json"), ("style.json", "style.json"),
                           ("generation_runs.synthetic.json", "generation_runs.json")):
        shutil.copyfile(example / source, output_dir / target)
    for figure_id in ("fig-a", "fig-b", "fig-c"):
        make_png(output_dir / "figures" / (figure_id + ".png"))
    return input_dir, output_dir


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", required=True, help="External scratch directory; temporary PNGs are written here")
    args = parser.parse_args(argv)
    skill_root = Path(__file__).resolve().parents[1]
    example = skill_root / "examples" / "minimal_series"
    work = Path(args.work).resolve()
    if work == skill_root or skill_root in work.parents:
        parser.error("--work must be outside the submission package")
    work.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONHASHSEED="0", PYTHONDONTWRITEBYTECODE="1")
    logs = []

    def invoke(name, arguments, expected=0):
        command = [sys.executable] + [str(skill_root / "scripts" / arguments[0])] + arguments[1:]
        proc = subprocess.run(command, cwd=str(skill_root), env=env, capture_output=True, text=True)
        log = "$ " + " ".join(command) + "\nexit=" + str(proc.returncode) + "\n" + proc.stdout + proc.stderr
        logs.append(log)
        (work / (name + ".log")).write_text(log, encoding="utf-8")
        if proc.returncode != expected:
            raise AssertionError(f"{name}: expected exit {expected}, got {proc.returncode}; see {name}.log")
        return proc

    tests = []
    positive = work / "positive"
    input_dir, output_dir = prepare_positive(example, positive)
    common = ["--case", str(input_dir / "case.json"), "--mapping", str(output_dir / "asset_map.json"),
              "--style", str(output_dir / "style.json"), "--runs", str(output_dir / "generation_runs.json"),
              "--result", str(output_dir / "result.json"), "--output", str(output_dir),
              "--report", str(output_dir / "qa.json")]
    invoke("discover", ["discover_case.py", "--input", str(input_dir), "--work", str(positive / "work")])
    profile = load_json(positive / "work" / "case_profile.json")
    assert profile["case_id"] == "synthetic-series-001"
    assert len(profile["required_artifacts"]) == 11
    invoke("validate", ["validate_config.py", "--mapping", str(output_dir / "asset_map.json"),
                        "--style", str(output_dir / "style.json"), "--input", str(input_dir),
                        "--report", str(positive / "work" / "config_validation.json")])
    invoke("build_result", ["build_result.py", "--case", str(input_dir / "case.json"),
                            "--mapping", str(output_dir / "asset_map.json"),
                            "--runs", str(output_dir / "generation_runs.json"),
                            "--result", str(output_dir / "result.json"), "--status", "success"])
    assert load_json(output_dir / "result.json")["status"] == "partial"
    invoke("positive_qa", ["qa.py"] + common + ["--allow-synthetic"])
    report = load_json(output_dir / "qa.json")
    assert report["ok"] and report["summary"]["figures"] == 3 and report["summary"]["failed"] == 0
    shutil.copyfile(output_dir / "qa.json", work / "positive-qa-pass.json")
    tests.append({"name": "three_figure_positive", "ok": True, "checks": report["summary"]["total"]})

    def negative(name, mutate, expected_check, validator=False):
        destination = work / name
        shutil.copytree(positive, destination, dirs_exist_ok=True)
        neg_input = destination / "input"
        neg_output = destination / "output"
        mutate(neg_input, neg_output)
        arguments = ["validate_config.py", "--mapping", str(neg_output / "asset_map.json"),
                     "--style", str(neg_output / "style.json"), "--input", str(neg_input)] if validator else ["qa.py"] + [
                     "--case", str(neg_input / "case.json"), "--mapping", str(neg_output / "asset_map.json"),
                     "--style", str(neg_output / "style.json"), "--runs", str(neg_output / "generation_runs.json"),
                     "--result", str(neg_output / "result.json"), "--output", str(neg_output),
                     "--report", str(neg_output / "qa.json"), "--allow-synthetic"]
        invoke(name, arguments, expected=1)
        neg_report = load_json(destination / ("output/qa.json" if not validator else "output/qa.json"))
        failed = [check["id"] for check in neg_report.get("checks", []) if not check.get("ok")]
        assert any(expected_check in check for check in failed), (name, expected_check, failed)
        tests.append({"name": name, "ok": True, "expected_failure_detected": expected_check})

    def change_text(_, out):
        path = out / "figures/fig-a.svg"
        path.write_text(path.read_text(encoding="utf-8").replace(">Reactor</text>", ">Changed</text>"), encoding="utf-8")
    negative("protected_text_failure", change_text, "protected_text")

    def remove_node(_, out):
        path = out / "figures/fig-b.svg"
        path.write_text(path.read_text(encoding="utf-8").replace(' data-node-id="R1"', "", 1), encoding="utf-8")
    negative("node_count_failure", remove_node, "node_count")

    def reverse_edge(_, out):
        path = out / "figures/fig-a.svg"
        text = path.read_text(encoding="utf-8").replace('data-source="R1" data-target="C1"',
                                                         'data-source="C1" data-target="R1"')
        path.write_text(text, encoding="utf-8")
    negative("reversed_edge_failure", reverse_edge, "edge_semantics:E1")

    def missing_png(_, out):
        target = (out / "figures/fig-c.png").resolve()
        expected_parent = (out / "figures").resolve()
        assert target.parent == expected_parent and target.name == "fig-c.png"
        target.unlink()
    negative("missing_png_failure", missing_png, "png_valid:fig-c")

    def wrong_style(_, out):
        path = out / "figures/fig-a.svg"
        path.write_text(path.read_text(encoding="utf-8").replace('data-style-token="vessel"',
                                                                  'data-style-token="wrong"'), encoding="utf-8")
    negative("style_token_failure", wrong_style, "node_mapping:R1")

    def bad_node_count(_, out):
        path = out / "asset_map.json"
        data = load_json(path)
        data["figures"][0]["node_count"] = 99
        write_json(path, data)
    negative("schema_reference_failure", bad_node_count, "config_schemas_and_references")

    def missing_result_field(_, out):
        path = out / "result.json"
        data = load_json(path)
        del data["style_config"]
        write_json(path, data)
    negative("result_contract_failure", missing_result_field, "contract_result_field:style_config")

    invoke("synthetic_guard", ["qa.py"] + common, expected=1)
    guard_report = load_json(output_dir / "qa.json")
    guard_failed = [check["id"] for check in guard_report["checks"] if not check["ok"]]
    assert any("generation_not_synthetic" in check for check in guard_failed)
    tests.append({"name": "synthetic_guard", "ok": True, "expected_failure_detected": "generation_not_synthetic"})

    # v3 single-variable tests: an already annotated editable SVG is the sole
    # semantic/geometric authority. Only presentation attributes may change.
    source_test = work / "source-preserving"
    source_test.mkdir(parents=True, exist_ok=True)
    source_svg = source_test / "source.svg"
    edited_svg = source_test / "edited.svg"
    source_text = (output_dir / "figures/fig-a.svg").read_text(encoding="utf-8")
    source_text = source_text.replace("#DCEAF7", "#111111").replace("#FBE4D5", "#222222")
    source_text = source_text.replace('font-family="Arial"', 'font-family="Liberation Sans"')
    source_text = source_text.replace('font-size="15"', 'font-size="14"')
    source_svg.write_text(source_text, encoding="utf-8")
    source_before = source_svg.read_bytes()
    source_arguments = ["--source", str(source_svg), "--mapping", str(output_dir / "asset_map.json"),
                        "--style", str(output_dir / "style.json"), "--figure-id", "fig-a"]
    invoke("source_style_positive", ["source_svg_style.py"] + source_arguments + [
        "--output", str(edited_svg), "--report", str(source_test / "edit-report.json")])
    edit_report = load_json(source_test / "edit-report.json")
    assert source_svg.read_bytes() == source_before and source_before != edited_svg.read_bytes()
    assert edit_report["ok"] and edit_report["protected"]["node_ids"] == ["R1", "C1"]
    assert edit_report["protected"]["edge_ids"] == ["E1"]
    assert edit_report["protected"]["xml_ids"] and edit_report["protected"]["text_count"] == 4
    assert edit_report["protected"]["geometry_and_non_style_attributes_unchanged"]
    assert {"fill", "font-family", "font-size", "stroke"}.issubset(
        set(edit_report["changed_style_properties"]))
    invoke("source_style_positive_check", ["source_svg_style.py"] + source_arguments + [
        "--output", str(edited_svg), "--check", "--report", str(source_test / "check-report.json")])
    assert load_json(source_test / "check-report.json")["ok"]
    tests.append({"name": "source_preserving_style_positive", "ok": True,
                  "protected": edit_report["protected"],
                  "changed_style_properties": edit_report["changed_style_properties"]})

    # The edited source must still satisfy the unchanged v1 100-check QA chain.
    source_qa = work / "source-style-full-series"
    shutil.copytree(positive, source_qa, dirs_exist_ok=True)
    shutil.copyfile(edited_svg, source_qa / "output/figures/fig-a.svg")
    source_common = ["--case", str(source_qa / "input/case.json"),
                     "--mapping", str(source_qa / "output/asset_map.json"),
                     "--style", str(source_qa / "output/style.json"),
                     "--runs", str(source_qa / "output/generation_runs.json"),
                     "--result", str(source_qa / "output/result.json"),
                     "--output", str(source_qa / "output"),
                     "--report", str(source_qa / "output/qa.json"), "--allow-synthetic"]
    invoke("source_style_full_series_qa", ["qa.py"] + source_common)
    source_qa_report = load_json(source_qa / "output/qa.json")
    assert source_qa_report["ok"] and source_qa_report["summary"]["total"] == 100
    tests.append({"name": "source_style_v1_qa_compatibility", "ok": True, "checks": 100})

    def source_negative(name, old, new, expected_error):
        bad_svg = source_test / (name + ".svg")
        mutated = edited_svg.read_text(encoding="utf-8")
        assert old in mutated
        bad_svg.write_text(mutated.replace(old, new, 1), encoding="utf-8")
        report_path = source_test / (name + ".json")
        invoke(name, ["source_svg_style.py"] + source_arguments + [
            "--output", str(bad_svg), "--check", "--report", str(report_path)], expected=1)
        negative_report = load_json(report_path)
        assert not negative_report["ok"]
        assert any(expected_error in error for error in negative_report["errors"]), negative_report
        tests.append({"name": name, "ok": True, "expected_failure_detected": expected_error})

    source_negative("source_text_tamper", ">Reactor</text>", ">Changed</text>", "text changed")
    source_negative("source_node_tamper", 'data-node-id="R1"', 'data-node-id="R1-changed"',
                    "protected attribute changed: data-node-id")
    source_negative("source_edge_tamper", 'data-source="R1" data-target="C1"',
                    'data-source="C1" data-target="R1"', "protected attribute changed: data-source")
    source_negative("source_xml_id_tamper", 'id="node-R1"', 'id="renamed-R1"',
                    "protected attribute changed: id")
    source_negative("source_geometry_tamper", '<rect x="60" y="90" width="140"',
                    '<rect x="61" y="90" width="140"', "protected attribute changed: x")
    source_negative("source_hidden_semantic_tamper", '<g id="node-R1"',
                    '<g style="display: none" id="node-R1"', "forbidden inline style change: display")

    invoke("package_qa", ["package_qa.py", "--root", str(skill_root), "--report", str(work / "package-qa.json")])
    package_report = load_json(work / "package-qa.json")
    tests.append({"name": "text_package_contract", "ok": package_report["ok"],
                  "files": package_report["files"], "bytes": package_report["bytes"]})

    summary = {"ok": True, "model_calls": 0, "positive_figures": 3,
               "positive_checks": report["summary"]["total"],
               "source_preservation_positive": 1, "source_preservation_negative": 6, "tests": tests,
               "note": "All generated images are temporary structural PNG fixtures, not model-generated scientific answers."}
    write_json(work / "summary.json", summary)
    (work / "selftest.log").write_text("\n\n".join(logs), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        sys.exit(1)

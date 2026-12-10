#!/usr/bin/env python3
"""Integration tests on a three-figure synthetic series; no model calls."""
from __future__ import annotations

import argparse
import binascii
import hashlib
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

    # --- style token binding: one variable, check/apply/refuse paths ---
    def qa_arguments(root):
        return ["qa.py", "--case", str(root / "input/case.json"),
                "--mapping", str(root / "output/asset_map.json"),
                "--style", str(root / "output/style.json"),
                "--runs", str(root / "output/generation_runs.json"),
                "--result", str(root / "output/result.json"),
                "--output", str(root / "output"), "--report", str(root / "output/qa.json"),
                "--allow-synthetic"]

    def bind_arguments(root, mode):
        return ["style_bind.py", mode, "--style", str(root / "output/style.json"),
                "--mapping", str(root / "output/asset_map.json"), "--output", str(root / "output")]

    def sha(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    def replace_once(path, old, new):
        path = Path(path)
        data = path.read_bytes()
        needle = old.encode("utf-8")
        assert data.count(needle) == 1, (path.name, old, data.count(needle))
        path.write_bytes(data.replace(needle, new.encode("utf-8")))

    fixture_hashes = {path.name: sha(path) for path in sorted((example / "figures").glob("*.svg"))}
    bind_checks = [check for check in report["checks"] if check["id"].startswith("style_bind:")]
    clean = invoke("style_bind_clean_check", bind_arguments(positive, "--check"))
    clean_report = json.loads(clean.stdout)
    assert bind_checks and all(check["ok"] for check in bind_checks), bind_checks
    assert clean_report["summary"]["blockers"] == 0
    assert clean_report["summary"]["targets"] == len(bind_checks) == 18
    assert clean_report["advisories"] == [] and clean_report["exemptions"] == []
    assert report["style_bind"]["blockers"] == 0 and report["style_bind"]["advisories"] == []
    tests.append({"name": "style_bind_zero_false_positive", "ok": True,
                  "targets": len(bind_checks), "examples": 3})

    deviation = work / "style_bind_deviation"
    shutil.copytree(positive, deviation, dirs_exist_ok=True)
    dev_out = deviation / "output"
    dev_svg = dev_out / "figures/fig-a.svg"
    dev_original = dev_svg.read_bytes()
    for old, new in (
            ('font-size="15" fill="#172B4D">Reactor</text>',
             'font-size="13.5" fill="#172B4D">Reactor</text>'),
            ('rx="16" fill="#DCEAF7" stroke="#172B4D" stroke-width="2"',
             'rx="16" fill="#DCEAF7" stroke="#172B4D" stroke-width="1.6"'),
            ('stroke="#2F6B9A" stroke-width="2.5"', 'stroke="#000000" stroke-width="2.5"'),
            ('L9,3 z" fill="#2F6B9A"', 'L9,3 z" fill="#000000"')):
        replace_once(dev_svg, old, new)
    dev_check = invoke("style_bind_deviation_check", bind_arguments(deviation, "--check"), expected=1)
    dev_report = json.loads(dev_check.stdout)
    dev_blockers = sorted(blocker["id"] for blocker in dev_report["blockers"])
    assert dev_report["summary"]["blockers"] == 3 == len(dev_blockers), dev_report["blockers"]
    assert dev_blockers == ["style_bind:fig-a:E1:edge", "style_bind:fig-a:R1:label",
                            "style_bind:fig-a:R1:shape"], dev_blockers
    invoke("style_bind_deviation_qa", qa_arguments(deviation), expected=1)
    dev_qa = load_json(dev_out / "qa.json")
    dev_failed = sorted(check["id"] for check in dev_qa["checks"] if not check["ok"])
    assert dev_failed == dev_blockers, dev_failed
    dev_apply = invoke("style_bind_deviation_apply", bind_arguments(deviation, "--apply"))
    dev_apply_report = json.loads(dev_apply.stdout)
    assert len(dev_apply_report["changes"]) == 3, dev_apply_report["changes"]
    applied = []
    for change in dev_apply_report["changes"]:
        assert change["target"].startswith("style_bind:fig-a:")
        assert change["element"] and change["binding"] in ("label", "shape", "edge")
        assert change["attributes"], change
        for attribute in change["attributes"]:
            assert attribute["name"] in ("fill", "stroke", "stroke-width", "font-size",
                                         "font-family", "font-weight", "stroke-dasharray")
            assert attribute["before"] != attribute["after"]
            assert attribute["line"] >= 1 and attribute["location"] == "attribute"
            applied.append((attribute["name"], attribute["before"], attribute["after"]))
    assert sorted(applied) == [("fill", "#000000", "#2F6B9A"), ("font-size", "13.5", "15"),
                               ("stroke", "#000000", "#2F6B9A"), ("stroke-width", "1.6", "2")], applied
    assert dev_svg.read_bytes() == dev_original, "repair must restore the exact source bytes"
    for name in ("fig-b.svg", "fig-c.svg"):
        assert sha(dev_out / "figures" / name) == sha(output_dir / "figures" / name)
    recheck = invoke("style_bind_deviation_recheck", bind_arguments(deviation, "--check"))
    assert json.loads(recheck.stdout)["summary"]["blockers"] == 0
    tests.append({"name": "style_bind_three_blockers_repaired", "ok": True, "blockers": 3,
                  "changes": 3, "qa_failed_checks": 3})

    dev_hashes = {path.name: sha(path) for path in sorted((dev_out / "figures").glob("*.svg"))}
    second_apply = invoke("style_bind_idempotent_apply", bind_arguments(deviation, "--apply"))
    second = json.loads(second_apply.stdout)
    assert second["changes"] == [] and second["summary"]["changes"] == 0
    assert {path.name: sha(path) for path in sorted((dev_out / "figures").glob("*.svg"))} == dev_hashes
    tests.append({"name": "style_bind_idempotent_apply", "ok": True, "second_run_changes": 0,
                  "sha256_stable": True})

    advisory = work / "style_bind_advisory"
    shutil.copytree(positive, advisory, dirs_exist_ok=True)
    replace_once(advisory / "output/figures/fig-a.svg", 'font-size="20"', 'font-size="17"')
    advisory_check = invoke("style_bind_advisory_check", bind_arguments(advisory, "--check"))
    advisory_report = json.loads(advisory_check.stdout)
    assert advisory_report["summary"]["blockers"] == 0
    assert len(advisory_report["advisories"]) == 1, advisory_report["advisories"]
    invoke("style_bind_advisory_qa", qa_arguments(advisory))
    advisory_qa = load_json(advisory / "output/qa.json")
    assert advisory_qa["ok"] is True and advisory_qa["style_bind"]["advisories"]
    tests.append({"name": "style_bind_outside_text_advisory", "ok": True,
                  "advisories": len(advisory_report["advisories"]), "qa_ok": True})

    exemption = work / "style_bind_exemption"
    shutil.copytree(positive, exemption, dirs_exist_ok=True)
    replace_once(exemption / "output/figures/fig-a.svg", 'fill="#172B4D">Reactor', 'fill="url(#grad)">Reactor')
    exemption_check = invoke("style_bind_exemption_check", bind_arguments(exemption, "--check"))
    exemption_report = json.loads(exemption_check.stdout)
    assert exemption_report["summary"]["blockers"] == 0
    assert [item["attribute"] for item in exemption_report["exemptions"]] == ["fill"]
    invoke("style_bind_exemption_qa", qa_arguments(exemption))
    assert load_json(exemption / "output/qa.json")["ok"] is True
    tests.append({"name": "style_bind_paint_exemption", "ok": True, "exemptions": 1})

    refusal = work / "style_bind_refusal"
    shutil.copytree(positive, refusal, dirs_exist_ok=True)
    replace_once(refusal / "output/figures/fig-c.svg", '<text id="title"',
                 '<text id="title" style="display:none"')
    refused_hash = sha(refusal / "output/figures/fig-c.svg")
    refused = invoke("style_bind_refuse_inline_display", bind_arguments(refusal, "--apply"), expected=2)
    assert "display/visibility" in (json.loads(refused.stdout).get("error") or "")
    assert sha(refusal / "output/figures/fig-c.svg") == refused_hash
    tests.append({"name": "style_bind_refuse_unsafe_inline_style", "ok": True, "exit": 2,
                  "bytes_unchanged": True})

    bad_color = work / "style_bind_bad_color"
    shutil.copytree(positive, bad_color, dirs_exist_ok=True)
    bad_style = load_json(bad_color / "output/style.json")
    bad_style["strokes"]["color"] = "missing_accent"
    write_json(bad_color / "output/style.json", bad_style)
    validated = invoke("style_bind_bad_color_validate", [
        "validate_config.py", "--mapping", str(bad_color / "output/asset_map.json"),
        "--style", str(bad_color / "output/style.json"), "--input", str(bad_color / "input")], expected=1)
    assert any("strokes.color" in error for error in json.loads(validated.stdout)["errors"])
    tests.append({"name": "style_bind_unknown_strokes_color", "ok": True, "validator": "strokes.color"})

    optional = work / "style_bind_optional_color"
    shutil.copytree(positive, optional, dirs_exist_ok=True)
    optional_style = load_json(optional / "output/style.json")
    optional_style["strokes"]["color"] = "accent"
    write_json(optional / "output/style.json", optional_style)
    invoke("style_bind_optional_color_validate", [
        "validate_config.py", "--mapping", str(optional / "output/asset_map.json"),
        "--style", str(optional / "output/style.json"), "--input", str(optional / "input")])
    invoke("style_bind_optional_color_check", bind_arguments(optional, "--check"))
    tests.append({"name": "style_bind_optional_color_compatible", "ok": True, "required_unchanged": True})

    invoke("synthetic_guard", ["qa.py"] + common, expected=1)
    guard_report = load_json(output_dir / "qa.json")
    guard_failed = [check["id"] for check in guard_report["checks"] if not check["ok"]]
    assert any("generation_not_synthetic" in check for check in guard_failed)
    tests.append({"name": "synthetic_guard", "ok": True, "expected_failure_detected": "generation_not_synthetic"})

    invoke("package_qa", ["package_qa.py", "--root", str(skill_root), "--report", str(work / "package-qa.json")])
    package_report = load_json(work / "package-qa.json")
    tests.append({"name": "text_package_contract", "ok": package_report["ok"],
                  "files": package_report["files"], "bytes": package_report["bytes"]})
    assert {path.name: sha(path) for path in sorted((example / "figures").glob("*.svg"))} == fixture_hashes

    summary = {"ok": True, "model_calls": 0, "positive_figures": 3,
               "positive_checks": report["summary"]["total"], "tests": tests,
               "style_bind": {"targets": len(bind_checks),
                              "blockers": len(dev_blockers),
                              "repaired_changes": len(dev_apply_report["changes"]),
                              "second_apply_changes": len(second["changes"]),
                              "advisories": len(advisory_report["advisories"]),
                              "exemptions": len(exemption_report["exemptions"]),
                              "refused_exit": 2},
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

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

    # v2 single-variable tests: persist one figure at a time and bind final success
    # to complete artifacts plus explicit real-call provenance. These remain synthetic.
    checkpoint_root = work / "checkpoint_positive"
    checkpoint_input, checkpoint_output = prepare_positive(example, checkpoint_root)
    all_synthetic_runs = load_json(checkpoint_output / "generation_runs.json")
    for figure_id in ("fig-b", "fig-c"):
        for suffix in (".svg", ".png"):
            target = (checkpoint_output / "figures" / (figure_id + suffix)).resolve()
            assert target.parent == (checkpoint_output / "figures").resolve()
            target.unlink()
    all_synthetic_runs["runs"] = all_synthetic_runs["runs"][:1]
    write_json(checkpoint_output / "generation_runs.json", all_synthetic_runs)
    checkpoint_common = ["--case", str(checkpoint_input / "case.json"),
                         "--mapping", str(checkpoint_output / "asset_map.json"),
                         "--style", str(checkpoint_output / "style.json"),
                         "--runs", str(checkpoint_output / "generation_runs.json"),
                         "--output", str(checkpoint_output), "--allow-synthetic"]
    invoke("checkpoint_first_figure", ["checkpoint.py"] + checkpoint_common)
    first_result = load_json(checkpoint_output / "result.json")
    first_qa = load_json(checkpoint_output / "qa.json")
    assert first_result["status"] == "partial"
    assert first_result["checkpoint"]["model_calls"] == 0
    assert first_result["checkpoint"]["delivered_figure_ids"] == ["fig-a"]
    assert not first_qa["ok"]
    assert (checkpoint_output / "figures/fig-a.svg").is_file()
    assert (checkpoint_output / "figures/fig-a.png").is_file()
    first_svg_bytes = (checkpoint_output / "figures/fig-a.svg").read_bytes()
    first_png_bytes = (checkpoint_output / "figures/fig-a.png").read_bytes()

    # A second checkpoint retains fig-a and adds fig-b without rebuilding fig-a.
    shutil.copyfile(example / "figures/fig-b.svg", checkpoint_output / "figures/fig-b.svg")
    make_png(checkpoint_output / "figures/fig-b.png")
    fixture_runs = load_json(example / "generation_runs.synthetic.json")["runs"]
    all_synthetic_runs["runs"].append(fixture_runs[1])
    write_json(checkpoint_output / "generation_runs.json", all_synthetic_runs)
    invoke("checkpoint_second_figure", ["checkpoint.py"] + checkpoint_common)
    second_result = load_json(checkpoint_output / "result.json")
    assert second_result["checkpoint"]["delivered_figure_ids"] == ["fig-a", "fig-b"]
    assert second_result["status"] == "partial"
    assert (checkpoint_output / "figures/fig-a.svg").read_bytes() == first_svg_bytes
    assert (checkpoint_output / "figures/fig-a.png").read_bytes() == first_png_bytes

    shutil.copyfile(example / "figures/fig-c.svg", checkpoint_output / "figures/fig-c.svg")
    make_png(checkpoint_output / "figures/fig-c.png")
    all_synthetic_runs["runs"].append(fixture_runs[2])
    write_json(checkpoint_output / "generation_runs.json", all_synthetic_runs)
    invoke("checkpoint_complete_structural", ["checkpoint.py"] + checkpoint_common)
    complete_result = load_json(checkpoint_output / "result.json")
    complete_qa = load_json(checkpoint_output / "qa.json")
    assert complete_qa["ok"]
    assert complete_result["status"] == "partial"  # synthetic can never finalize
    assert complete_result["checkpoint"]["model_calls"] == 0
    assert complete_result["checkpoint"]["delivered_figure_ids"] == ["fig-a", "fig-b", "fig-c"]
    assert (checkpoint_output / "figures/fig-a.svg").read_bytes() == first_svg_bytes
    assert (checkpoint_output / "figures/fig-a.png").read_bytes() == first_png_bytes
    tests.append({"name": "per_figure_checkpoint_positive", "ok": True,
                  "checkpoints": 3, "model_calls": 0, "final_structural_qa": True})

    invoke("checkpoint_synthetic_success_guard",
           ["checkpoint.py"] + checkpoint_common + ["--request-success", "--visual-review-passed"], expected=1)
    synthetic_success = load_json(checkpoint_output / "result.json")
    assert synthetic_success["status"] == "partial" and not synthetic_success["checkpoint"]["complete"]
    assert load_json(checkpoint_output / "qa.json")["ok"]
    tests.append({"name": "checkpoint_synthetic_success_guard", "ok": True,
                  "expected_failure_detected": "synthetic records cannot finalize"})

    checkpoint_missing = work / "checkpoint_missing_png"
    shutil.copytree(checkpoint_root, checkpoint_missing, dirs_exist_ok=True)
    missing_target = (checkpoint_missing / "output/figures/fig-c.png").resolve()
    assert missing_target.parent == (checkpoint_missing / "output/figures").resolve()
    missing_target.unlink()
    missing_args = ["--case", str(checkpoint_missing / "input/case.json"),
                    "--mapping", str(checkpoint_missing / "output/asset_map.json"),
                    "--style", str(checkpoint_missing / "output/style.json"),
                    "--runs", str(checkpoint_missing / "output/generation_runs.json"),
                    "--output", str(checkpoint_missing / "output"), "--allow-synthetic",
                    "--request-success", "--visual-review-passed"]
    invoke("checkpoint_incomplete_artifact_guard", ["checkpoint.py"] + missing_args, expected=1)
    missing_result = load_json(checkpoint_missing / "output/result.json")
    missing_qa = load_json(checkpoint_missing / "output/qa.json")
    assert missing_result["status"] == "partial"
    assert any("png_valid:fig-c" in check["id"] for check in missing_qa["checks"] if not check["ok"])
    tests.append({"name": "checkpoint_incomplete_artifact_guard", "ok": True,
                  "expected_failure_detected": "png_valid:fig-c"})

    # Fault injection only: non-synthetic-looking legacy records still lack an
    # explicit actual invocation marker and therefore must not finalize.
    unverified = work / "checkpoint_unverified_call"
    shutil.copytree(checkpoint_root, unverified, dirs_exist_ok=True)
    unverified_runs = load_json(unverified / "output/generation_runs.json")
    for record in unverified_runs["runs"]:
        record["synthetic"] = False
        record.pop("model_call", None)
    write_json(unverified / "output/generation_runs.json", unverified_runs)
    unverified_args = ["--case", str(unverified / "input/case.json"),
                       "--mapping", str(unverified / "output/asset_map.json"),
                       "--style", str(unverified / "output/style.json"),
                       "--runs", str(unverified / "output/generation_runs.json"),
                       "--output", str(unverified / "output"),
                       "--request-success", "--visual-review-passed"]
    invoke("checkpoint_unverified_call_guard", ["checkpoint.py"] + unverified_args, expected=1)
    unverified_result = load_json(unverified / "output/result.json")
    assert unverified_result["status"] == "partial"
    assert unverified_result["checkpoint"]["model_calls"] == 0
    assert not unverified_result["checkpoint"]["real_completed_figure_ids"]
    tests.append({"name": "checkpoint_unverified_call_guard", "ok": True,
                  "expected_failure_detected": "missing model_call=true provenance"})

    invoke("package_qa", ["package_qa.py", "--root", str(skill_root), "--report", str(work / "package-qa.json")])
    package_report = load_json(work / "package-qa.json")
    assert package_report["ok"], package_report["errors"]
    tests.append({"name": "text_package_contract", "ok": package_report["ok"],
                  "files": package_report["files"], "bytes": package_report["bytes"]})

    summary = {"ok": True, "model_calls": 0, "positive_figures": 3,
               "positive_checks": report["summary"]["total"], "tests": tests,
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

"""Compiles and executes C++20 System 1 monitor, candidate gate seam, and static realization checks."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(BENCH / "runner")):
    if p not in sys.path:
        sys.path.insert(0, p)

from run_offline_rehearsal import compile_cpp20_binary  # noqa: E402
from scripts import export_odd_openodd_json as exporter  # noqa: E402
from synthetic_adr0011_bundle import build_synthetic_export_bundle  # noqa: E402
from world_side_import import load_evaluator_module  # noqa: E402


def test_cpp20_monitor_and_candidate_gate_unit_tests_compile_and_pass(tmp_path: Path) -> None:
    inc_monitor = [BENCH / "contracts" / "include", BENCH / "monitor" / "include"]
    inc_gate = [BENCH / "contracts" / "include", BENCH / "candidate-gate" / "include"]

    mon_bin = compile_cpp20_binary(
        BENCH / "monitor" / "tests" / "odd_monitor_unit_tests.cpp",
        tmp_path / "odd_monitor_unit_tests",
        inc_monitor,
    )
    proc_m = subprocess.run([str(mon_bin)], capture_output=True, text=True)
    assert proc_m.returncode == 0, proc_m.stdout + proc_m.stderr

    gate_bin = compile_cpp20_binary(
        BENCH / "candidate-gate" / "tests" / "odd_candidate_gate_unit_tests.cpp",
        tmp_path / "odd_candidate_gate_unit_tests",
        inc_gate,
    )
    proc_g = subprocess.run([str(gate_bin)], capture_output=True, text=True)
    assert proc_g.returncode == 0, proc_g.stdout + proc_g.stderr

    # Verify all three runtime C++20 mains compile cleanly with -Wall -Wextra -Werror.
    compiled_mains: dict[str, Path] = {}
    for src_name in (
        "odd_monitor_offline_driver.cpp",
        "odd_ruleset_identity_score_main.cpp",
        "odd_compliance_monitor_score_main.cpp",
    ):
        compiled_mains[src_name] = compile_cpp20_binary(
            BENCH / "monitor" / "src" / src_name,
            tmp_path / src_name.removesuffix(".cpp"),
            inc_monitor,
        )

    # R1: malformed stimulus JSONL with missing fields must exit cleanly with code 1 (never SIGSEGV).
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path / "proj_bad_stim", emit_runtime_configs=False)
    bad_stim = tmp_path / "bad_stim.jsonl"
    bad_stim.write_text('{"kind":"onboard","sim_time_s":0.0}\n', encoding="utf-8")
    bad_run = subprocess.run(
        [
            str(compiled_mains["odd_monitor_offline_driver.cpp"]),
            "--openodd-json",
            str(proj["openodd_path"]),
            "--stimulus-jsonl",
            str(bad_stim),
            "--out-dir",
            str(tmp_path / "bad_out"),
        ],
        capture_output=True,
        text=True,
    )
    assert bad_run.returncode == 1, f"expected clean exit 1, got {bad_run.returncode}: {bad_run.stderr}"

    # R3: S-CORE bootstrap mains must reject unknown CLI flags with exit 2.
    for main_name in ("odd_ruleset_identity_score_main.cpp", "odd_compliance_monitor_score_main.cpp"):
        unk = subprocess.run([str(compiled_mains[main_name]), "--unknown-flag"], capture_output=True, text=True)
        assert unk.returncode == 2, f"{main_name} expected exit 2 on unknown flag, got {unk.returncode}"


def test_static_realization_inspection_proves_zero_hardcoded_bounds_and_zero_aebs_hooks(tmp_path: Path) -> None:
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path, emit_runtime_configs=True)
    topo = json.loads((Path(proj["runtime_dir"]) / "odd_bench_topology.json").read_text(encoding="utf-8"))

    evaluators = load_evaluator_module(BENCH)
    insp = evaluators.inspect_monitor_realization_static(ROOT, topo)
    assert insp["zeroHardcodedThresholdOverrides"] is True, insp["hardcodedOverrideHits"]
    assert insp["zeroParallelOddCopies"] is True, insp["parallelOddCopyHits"]
    assert insp["zeroAebsStaticInterfaces"] is True, insp["aebsStaticHits"]
    assert len(insp["scannedFiles"]) >= 6

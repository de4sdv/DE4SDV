#!/usr/bin/env python3
"""Offline closed-loop rehearsal runner executing the real compiled C++20 System 1 monitor
across all 21 scheduled runs (SC-ODD-001..SC-ODD-006) and evaluating all 13 cases (VC-ODD-001..013).

Explicitly tagged `offline_rehearsal_not_phase10_evidence`: zero CARLA execution, zero cloud spend,
and zero Phase 10 SysML evidence claims.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
BENCH = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(BENCH), str(BENCH / "runner")):
    if p not in sys.path:
        sys.path.insert(0, p)

from scripts import export_odd_openodd_json as exporter  # noqa: E402
from world_side_import import load_evaluator_module, load_scenarios_module  # noqa: E402


def compile_cpp20_binary(source: Path, out_bin: Path, include_dirs: list[Path]) -> Path:
    cxx = shutil.which("clang++") or shutil.which("g++")
    if not cxx:
        raise RuntimeError("No C++20 compiler (clang++ or g++) found on PATH")
    out_bin.parent.mkdir(parents=True, exist_ok=True)
    cmd = [cxx, "-std=c++20", "-Wall", "-Wextra", "-Werror", "-O2"]
    for inc in include_dirs:
        cmd.extend(["-I", str(inc)])
    cmd.extend([str(source), "-o", str(out_bin)])
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"C++20 compilation failed ({' '.join(cmd)}):\n{proc.stderr}")
    return out_bin


def run_offline_rehearsal(
    *,
    source: exporter.ModelSource,
    work_dir: Path,
    driver_bin: Path | None = None,
    repo_root: Path = ROOT,
) -> dict[str, Any]:
    scenarios = load_scenarios_module(BENCH)
    evaluators = load_evaluator_module(BENCH)

    proj_dir = work_dir / "projected"
    proj = exporter.export_all(source, out_dir=proj_dir, emit_runtime_configs=True)
    openodd_path = Path(proj["openodd_path"])
    openodd_doc = json.loads(openodd_path.read_text(encoding="utf-8"))
    topology = json.loads((proj_dir / "runtime" / "odd_bench_topology.json").read_text(encoding="utf-8"))

    if driver_bin is None:
        driver_bin = compile_cpp20_binary(
            BENCH / "monitor" / "src" / "odd_monitor_offline_driver.cpp",
            work_dir / "bin" / "odd_monitor_offline_driver",
            [BENCH / "contracts" / "include", BENCH / "monitor" / "include"],
        )

    campaign_dir = work_dir / "campaign"
    campaign_dir.mkdir(parents=True, exist_ok=True)
    plans = scenarios.build_21_run_plans(topology)
    manifest_runs: list[dict[str, Any]] = []

    for plan in plans:
        run_dir = campaign_dir / plan.run_key
        stim_path = run_dir / "stimulus.jsonl"
        events = scenarios.generate_stimulus_events(plan, topology, openodd_doc)
        scenarios.write_stimulus_jsonl(events, stim_path)

        proc = subprocess.run(
            [
                str(driver_bin),
                "--openodd-json",
                str(openodd_path),
                "--stimulus-jsonl",
                str(stim_path),
                "--out-dir",
                str(run_dir),
                "--run-identity",
                f"offline-{plan.run_key}",
                "--scenario-id",
                plan.scenario_id,
                "--build-commit",
                source.git_commit,
            ],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Offline driver failed on {plan.run_key}:\n{proc.stderr}")

        manifest_runs.append(
            {
                "run_key": plan.run_key,
                "run_dir": plan.run_key,
                "scenario_id": plan.scenario_id,
                "scenario_enum": plan.scenario_enum,
                "active_fault_run": plan.active_fault_run,
                "silence_fault_run": plan.silence_fault_run,
                "recovery_run": plan.recovery_run,
                "fault_start_s": plan.fault_start_s,
                "return_inside_bounds_s": plan.return_inside_bounds_s,
                "last_event_s": plan.last_event_s,
                "duration_s": plan.duration_s,
            }
        )

    manifest = {
        "schema": "de4sdv.odd_campaign_manifest.v1",
        "evidence_tier": "offline_rehearsal_not_phase10_evidence",
        "configurationIdentity": topology["configurationId"],
        "receiptSha256": topology["receiptSha256"],
        "openoddSha256": proj["openodd_sha256"],
        "runs": manifest_runs,
    }
    (campaign_dir / "campaign_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    inspection = evaluators.inspect_monitor_realization_static(repo_root, topology)
    expected_settings = {
        "execution_mode": "offline_rehearsal_cpp20_core",
        "mw_com_ruleset_service_id": "7420",
        "mw_com_onboard_service_id": "7421",
        "mw_com_external_service_id": "7422",
        "mw_com_gate_service_id": "7423",
        "mw_com_status_service_id": "7424",
        "mw_com_activation_service_id": "7425",
        "someip_status_service_id": "0x4df4",
        "someip_status_tcp_port": "30514",
    }
    report = evaluators.evaluate_campaign(
        campaign_dir=campaign_dir,
        topology=topology,
        openodd_doc=openodd_doc,
        expected_openodd_sha256=proj["openodd_sha256"],
        inspection=inspection,
        expected_runtime_settings=expected_settings,
    )
    return {
        "projection": proj,
        "campaign_dir": str(campaign_dir),
        "inspection": inspection,
        "evaluation": report,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Run full 21-run offline C++20 ODD monitor rehearsal and 13 evaluators.")
    p.add_argument("--export-bundle", type=Path, required=True)
    p.add_argument("--work-dir", type=Path, required=True)
    args = p.parse_args(argv)

    source = exporter.load_model_from_export_bundle(args.export_bundle)
    result = run_offline_rehearsal(source=source, work_dir=args.work_dir)
    print(json.dumps(result["evaluation"], indent=2))
    return 0 if result["evaluation"]["verdictCounts"]["pass"] == 13 else 1


if __name__ == "__main__":
    raise SystemExit(main())

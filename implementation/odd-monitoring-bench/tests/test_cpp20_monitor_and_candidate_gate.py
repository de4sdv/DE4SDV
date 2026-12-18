"""Compiles and executes C++20 System 1 monitor, candidate gate seam, and static realization checks."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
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


def _compile_with_mock_score(src_path: Path, out_bin: Path, include_dirs: list[Path], std_flag: str = "-std=c++17") -> Path:
    import shutil

    cxx = shutil.which("clang++") or shutil.which("g++")
    assert cxx is not None, "C++ compiler (clang++ or g++) is required"
    cmd = [
        cxx,
        std_flag,
        "-Wall",
        "-Wextra",
        "-Werror",
        "-O2",
        "-DDE4SDV_WITH_SCORE_MW_COM",
        str(src_path),
        "-o",
        str(out_bin),
    ]
    for inc in include_dirs:
        cmd.extend(["-I", str(inc)])
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode == 0, f"compile failed ({std_flag}) for {src_path.name}:\n{proc.stdout}\n{proc.stderr}"
    return out_bin


def test_all_five_score_mains_compile_under_cpp17_and_cpp20_and_loopback_end_to_end(tmp_path: Path) -> None:
    import os
    import time

    mock_hdrs = BENCH / "tests" / "mock_score_headers"
    common_inc = [BENCH / "contracts" / "include", mock_hdrs]

    specs = [
        ("odd_ruleset_identity_score_main", BENCH / "monitor" / "src" / "odd_ruleset_identity_score_main.cpp", common_inc + [BENCH / "monitor" / "include"]),
        ("odd_compliance_monitor_score_main", BENCH / "monitor" / "src" / "odd_compliance_monitor_score_main.cpp", common_inc + [BENCH / "monitor" / "include"]),
        ("odd_candidate_gate_score_main", BENCH / "candidate-gate" / "src" / "odd_candidate_gate_score_main.cpp", common_inc + [BENCH / "candidate-gate" / "include"]),
        ("odd_world_publisher_score_main", BENCH / "world-side" / "score_bridge" / "odd_world_publisher_score_main.cpp", common_inc),
        ("odd_bus_observer_score_main", BENCH / "world-side" / "score_bridge" / "odd_bus_observer_score_main.cpp", common_inc),
    ]

    bins: dict[str, Path] = {}
    for name, src_path, incs in specs:
        # Verify non-SCORE build + S-CORE C++17 (FEO default) + C++20 all compile with -Wall -Wextra -Werror.
        compile_cpp20_binary(src_path, tmp_path / f"{name}_noscore", [i for i in incs if i != mock_hdrs])
        _compile_with_mock_score(src_path, tmp_path / f"{name}_score_cpp20", incs, std_flag="-std=c++20")
        bins[name] = _compile_with_mock_score(src_path, tmp_path / f"{name}_score_cpp17", incs, std_flag="-std=c++17")

        unk = subprocess.run([str(bins[name]), "--unknown-flag"], capture_output=True, text=True)
        assert unk.returncode == 2, f"{name} expected exit 2 on unknown flag, got {unk.returncode}"

    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path / "proj", emit_runtime_configs=True)
    cfg = Path(proj["runtime_dir"]) / "mw_com_config_odd_monitor.json"

    # Cross-process loopback via mock LoLa IPC bus (proves ruleset -> monitor -> gate + 0x4df4 observer,
    # end-marker clean exit with ZERO trailing synthetic silence, and exact field preservation).
    bus_dir = tmp_path / "mock_bus"
    rdir = tmp_path / "loopback_run"
    rdir.mkdir()
    bus_env = dict(os.environ, ODD_MOCK_BUS_DIR=str(bus_dir))

    # 1. Ruleset identity service publishes 7420 and writes odd_run_identity.json.
    res_rs = subprocess.run(
        [
            str(bins["odd_ruleset_identity_score_main"]),
            "--openodd-json",
            str(proj["openodd_path"]),
            "--identity-out",
            str(rdir / "odd_run_identity.json"),
            "--mw-com-config",
            str(cfg),
            "--run-identity",
            "loopback-r1",
            "--scenario-id",
            "SC-ODD-001",
            "--build-commit",
            "deadbeef",
            "--ready-file",
            str(rdir / ".ready_7420"),
            "--log-7420",
            str(rdir / "mw_com_7420_ruleset.jsonl"),
            "--max-publishes",
            "1",
        ],
        env=bus_env,
        capture_output=True,
        text=True,
    )
    assert res_rs.returncode == 0, res_rs.stdout + res_rs.stderr
    assert (rdir / ".ready_7420").read_text(encoding="utf-8").startswith("READY sha256=")
    stamp = json.loads((rdir / "odd_run_identity.json").read_text(encoding="utf-8"))["written_wall_utc"]
    assert datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").isoformat() + "Z" == stamp

    # 2. Launch monitor with --end-marker-file, plus candidate gate consumer and passive bus observer.
    end_marker = rdir / ".stream_done"
    mon_proc = subprocess.Popen(
        [
            str(bins["odd_compliance_monitor_score_main"]),
            "--mw-com-config",
            str(cfg),
            "--out-dir",
            str(rdir),
            "--ready-file",
            str(rdir / ".ready_monitor"),
            "--end-marker-file",
            str(end_marker),
        ],
        env=bus_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    gate_proc = subprocess.Popen(
        [
            str(bins["odd_candidate_gate_score_main"]),
            "--mw-com-config",
            str(cfg),
            "--log-out",
            str(rdir / "candidate_gate_consumer.jsonl"),
            "--max-wall-s",
            "4.0",
        ],
        env=bus_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    obs_proc = subprocess.Popen(
        [
            str(bins["odd_bus_observer_score_main"]),
            "--mw-com-config",
            str(cfg),
            "--out-dir",
            str(rdir / "observer"),
            "--max-wall-s",
            "4.0",
        ],
        env=bus_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        deadline = time.time() + 5.0
        while not (rdir / ".ready_monitor").exists() and time.time() < deadline:
            time.sleep(0.02)
        assert (rdir / ".ready_monitor").exists(), "monitor did not receive 7420 ruleset over mock bus"

        # 3. Stream a 3.6 s nominal warmup + activation request at t=3.5 s (using valid lane_marking_state='clear').
        stim = rdir / "nominal_stim.jsonl"
        lines = []
        for idx in range(37):
            t = round(idx * 0.1, 6)
            lines.append(
                json.dumps(
                    {
                        "kind": "onboard",
                        "sim_time_s": t,
                        "ego_speed_kmh": 80.0,
                        "lane_marking_state": "clear",
                        "perception_health": "valid",
                        "sample_time_s": t,
                        "sample_valid": True,
                    }
                )
            )
            lines.append(
                json.dumps(
                    {
                        "kind": "external",
                        "sim_time_s": t,
                        "roadway_class": "motorway",
                        "zone_status": "insideAuthorizedZone",
                        "precipitation": "none",
                        "visibility_range_m": 1000.0,
                        "illumination": "daylight",
                        "sample_time_s": t,
                        "sample_valid": True,
                    }
                )
            )
            if idx == 35:
                lines.append(json.dumps({"kind": "activation_request", "sim_time_s": t, "requested": True, "request_time_s": t}))
        stim.write_text("\n".join(lines) + "\n", encoding="utf-8")

        res_pub = subprocess.run(
            [
                str(bins["odd_world_publisher_score_main"]),
                "--mw-com-config",
                str(cfg),
                "--stimulus-jsonl",
                str(stim),
                "--out-dir",
                str(rdir),
            ],
            env=bus_env,
            capture_output=True,
            text=True,
        )
        assert res_pub.returncode == 0, res_pub.stdout + res_pub.stderr

        # Touch end marker -> monitor must drain all 37 ticks + activation and exit 0 with ZERO synthetic silence rows!
        end_marker.write_text("done\n", encoding="utf-8")
        mon_out, mon_err = mon_proc.communicate(timeout=5)
        assert mon_proc.returncode == 0, mon_out + mon_err

        time.sleep(0.15)
        gate_proc.terminate()
        obs_proc.terminate()
        gate_proc.communicate(timeout=5)
        obs_proc.communicate(timeout=5)
    finally:
        for p in (mon_proc, gate_proc, obs_proc):
            if p.poll() is None:
                p.kill()
                p.wait()

    # Verify exact decoded field preservation on 7421 (lane_marking_state='clear', NOT coerced 'unknown').
    ob_rows = [json.loads(ln) for ln in (rdir / "mw_com_7421_onboard.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(ob_rows) == 37
    assert all(r["lane_marking_state"] == "clear" for r in ob_rows)

    # Verify monitor processed ALL 37 ticks strictly monotonically with ZERO post-run synthetic silence!
    assess_rows = [json.loads(ln) for ln in (rdir / "inproc_assessments.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(assess_rows) == 37, f"expected exact 37 ticks (no dropped/synthetic rows), got {len(assess_rows)}"
    times = [r["sim_time_s"] for r in assess_rows]
    assert times == sorted(times) and len(set(times)) == 37
    assert assess_rows[-1]["compliance_state"] == "inODD"
    assert all(not r["stream_silent"] for r in assess_rows)

    # Verify permit on 7423 reached candidate_gate_consumer AND 0x4df4 reached odd_bus_observer.
    gate_rows = [json.loads(ln) for ln in (rdir / "mw_com_7423_engagement_gate.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert [g["gate_kind"] for g in gate_rows] == ["permit"]
    obs_7423 = [json.loads(ln) for ln in (rdir / "observer" / "observer_7423_engagement_gate.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    obs_7424 = [json.loads(ln) for ln in (rdir / "observer" / "observer_7424_status_notification.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(obs_7423) >= 1 and obs_7423[0]["gate_kind"] == "permit"
    assert len(obs_7424) >= 2

    # Verify R10 fail-closed on monitor 7424 Send failure (exits 1, omits unsent 7424/0x4df4 log lines).
    bus_fail_mon = tmp_path / "mock_bus_fail_mon"
    rdir_fm = tmp_path / "fail_mon_run"
    rdir_fm.mkdir()
    fm_rs = subprocess.run(
        [
            str(bins["odd_ruleset_identity_score_main"]),
            "--openodd-json",
            str(proj["openodd_path"]),
            "--identity-out",
            str(rdir_fm / "odd_run_identity.json"),
            "--mw-com-config",
            str(cfg),
            "--run-identity",
            "failmon-r1",
            "--scenario-id",
            "SC-ODD-001",
            "--max-publishes",
            "1",
        ],
        env=dict(os.environ, ODD_MOCK_BUS_DIR=str(bus_fail_mon)),
        capture_output=True,
        text=True,
    )
    assert fm_rs.returncode == 0
    fm_stim = rdir_fm / "one_tick.jsonl"
    fm_stim.write_text("\n".join(lines[:2]) + "\n", encoding="utf-8")
    assert subprocess.run(
        [str(bins["odd_world_publisher_score_main"]), "--mw-com-config", str(cfg), "--stimulus-jsonl", str(fm_stim), "--out-dir", str(rdir_fm)],
        env=dict(os.environ, ODD_MOCK_BUS_DIR=str(bus_fail_mon)),
        capture_output=True,
        text=True,
    ).returncode == 0
    fm_end = rdir_fm / ".done"
    fm_end.write_text("done\n", encoding="utf-8")
    fm_mon = subprocess.run(
        [str(bins["odd_compliance_monitor_score_main"]), "--mw-com-config", str(cfg), "--out-dir", str(rdir_fm), "--end-marker-file", str(fm_end)],
        env=dict(os.environ, ODD_MOCK_BUS_DIR=str(bus_fail_mon), ODD_MOCK_FAIL_SEND_SPEC="de4sdv/odd_monitor/status_notification"),
        capture_output=True,
        text=True,
    )
    assert fm_mon.returncode == 1
    assert "SendStatusNotificationPreSerialized(7424)" in fm_mon.stderr
    assert (rdir_fm / "mw_com_7424_status_notification.jsonl").read_text(encoding="utf-8") == ""
    assert (rdir_fm / "someip_0x4df4_frames.jsonl").read_text(encoding="utf-8") == ""

    # 4. Verify R10 fail-closed behavior: SendSample failure on 7421 must exit 1 and NOT log unsent rows.
    fail_out = tmp_path / "fail_send_pub"
    fail_env = dict(os.environ, ODD_MOCK_FAIL_SEND_SPEC="de4sdv/odd_monitor/onboard_observation")
    res_fail = subprocess.run(
        [
            str(bins["odd_world_publisher_score_main"]),
            "--mw-com-config",
            str(cfg),
            "--stimulus-jsonl",
            str(stim),
            "--out-dir",
            str(fail_out),
        ],
        env=fail_env,
        capture_output=True,
        text=True,
    )
    assert res_fail.returncode == 1
    assert "SendSample(7421" in res_fail.stderr
    assert (fail_out / "mw_com_7421_onboard.jsonl").read_text(encoding="utf-8") == ""


def test_build_odd_score_bench_dry_run_and_config_filename_parity(tmp_path: Path) -> None:
    import re

    bundle = build_synthetic_export_bundle()
    bundle_path = tmp_path / "synthetic_export.json"
    bundle_path.write_text(json.dumps(bundle), encoding="utf-8")
    out_root = tmp_path / "odd_build_out"

    proc = subprocess.run(
        [
            "bash",
            str(BENCH / "score-build" / "build_odd_score_bench.sh"),
            "--export-bundle",
            str(bundle_path),
            "--out-root",
            str(out_root),
            "--dry-run",
        ],
        env={"PATH": "/usr/bin:/bin:/sbin:/usr/sbin", "PYTHON_BIN": sys.executable},
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "DRY_RUN_OK" in proc.stdout
    assert (out_root / "projected" / "highway_corridor.openodd.json").is_file()
    assert (out_root / "projected" / "runtime" / "odd_bench_topology.json").is_file()
    assert (out_root / "projected" / "runtime" / "someip_gateway_config_odd.json").is_file()
    assert (out_root / "projected" / "runtime" / "vsomeip_someipd_odd.json").is_file()

    # Every projected config .json referenced in build_odd_score_bench.sh and odd_score_run_campaign.sh
    # MUST actually be emitted by export_odd_openodd_json.py (regression guard against R1 filename drift).
    emitted = {p.name for p in (out_root / "projected").rglob("*.json")}
    for script_path in (
        BENCH / "score-build" / "build_odd_score_bench.sh",
        BENCH / "runner" / "remote" / "odd_score_run_campaign.sh",
    ):
        txt = script_path.read_text(encoding="utf-8")
        refs = set(re.findall(r"(?:\$(?:RUNTIME_DIR|CFG)|config)/([A-Za-z0-9_.-]+\.json)", txt))
        assert refs, f"no config refs parsed from {script_path}"
        missing = sorted(refs - emitted)
        assert not missing, f"{script_path.name} references non-emitted config(s): {missing} (emitted={sorted(emitted)})"


def test_live_score_binaries_paced_silence_runs_and_200ms_carla_jitter_pass_evaluator(tmp_path: Path) -> None:
    """Proves R15 permanently: both paced SC-ODD-005 silence runs pass _load_and_check_run with
    post-event tail >= 1.0 s and observationStale inside (200, 400] ms, AND a 200 ms CARLA jitter
    stall on a nominal run causes ZERO premature synthetic silence steps or dropped COD samples."""
    import os
    import time

    from world_side_import import load_scenarios_module

    mock_hdrs = BENCH / "tests" / "mock_score_headers"
    common_inc = [BENCH / "contracts" / "include", mock_hdrs]
    rs_bin = _compile_with_mock_score(
        BENCH / "monitor" / "src" / "odd_ruleset_identity_score_main.cpp",
        tmp_path / "rs_bin",
        common_inc + [BENCH / "monitor" / "include"],
    )
    mon_bin = _compile_with_mock_score(
        BENCH / "monitor" / "src" / "odd_compliance_monitor_score_main.cpp",
        tmp_path / "mon_bin",
        common_inc + [BENCH / "monitor" / "include"],
    )
    pub_bin = _compile_with_mock_score(
        BENCH / "world-side" / "score_bridge" / "odd_world_publisher_score_main.cpp",
        tmp_path / "pub_bin",
        common_inc,
    )

    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path / "proj", emit_runtime_configs=True)
    topo_path = Path(proj["runtime_dir"]) / "odd_bench_topology.json"
    openodd_path = Path(proj["openodd_path"])
    topo = json.loads(topo_path.read_text(encoding="utf-8"))
    openodd_doc = json.loads(openodd_path.read_text(encoding="utf-8"))
    cfg = Path(proj["runtime_dir"]) / "mw_com_config_odd_monitor.json"

    odd_scenarios = load_scenarios_module(BENCH)
    evaluators = load_evaluator_module(BENCH)
    rules = evaluators._extract_openodd_rules(openodd_doc)
    plans = {pl.run_key: pl for pl in odd_scenarios.build_21_run_plans(topo)}

    # 1. Execute BOTH real-time paced SC-ODD-005 silence runs through compiled live binaries.
    for run_key in ("sc_odd_005_preact_stream_silence", "sc_odd_005_active_stream_silence"):
        plan = plans[run_key]
        bus_dir = tmp_path / f"bus_{run_key}"
        rdir = tmp_path / f"run_{run_key}"
        rdir.mkdir()
        env = dict(os.environ, ODD_MOCK_BUS_DIR=str(bus_dir))

        assert subprocess.run(
            [
                str(rs_bin),
                "--openodd-json",
                str(openodd_path),
                "--identity-out",
                str(rdir / "odd_run_identity.json"),
                "--mw-com-config",
                str(cfg),
                "--run-identity",
                f"paced-{run_key}",
                "--scenario-id",
                plan.scenario_id,
                "--log-7420",
                str(rdir / "mw_com_7420_ruleset.jsonl"),
                "--ready-file",
                str(rdir / ".ready_7420"),
                "--max-publishes",
                "1",
            ],
            env=env,
            capture_output=True,
            text=True,
        ).returncode == 0

        end_marker = rdir / ".stream_done"
        mon = subprocess.Popen(
            [
                str(mon_bin),
                "--mw-com-config",
                str(cfg),
                "--out-dir",
                str(rdir),
                "--ready-file",
                str(rdir / ".ready_monitor"),
                "--end-marker-file",
                str(end_marker),
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            dl = time.time() + 5.0
            while not (rdir / ".ready_monitor").exists() and time.time() < dl:
                time.sleep(0.02)
            assert (rdir / ".ready_monitor").exists()

            stim = rdir / "stimulus.jsonl"
            events = odd_scenarios.generate_stimulus_events(plan, topo, openodd_doc)
            stim.write_text("\n".join(json.dumps(ev, sort_keys=True) for ev in events) + "\n", encoding="utf-8")

            pub = subprocess.run(
                [
                    str(pub_bin),
                    "--mw-com-config",
                    str(cfg),
                    "--stimulus-jsonl",
                    str(stim),
                    "--out-dir",
                    str(rdir),
                    "--pace-realtime",
                ],
                env=env,
                capture_output=True,
                text=True,
            )
            assert pub.returncode == 0, pub.stdout + pub.stderr
            end_marker.write_text("done\n", encoding="utf-8")
            mout, merr = mon.communicate(timeout=5)
            assert mon.returncode == 0, mout + merr
        finally:
            if mon.poll() is None:
                mon.kill()
                mon.wait()

        rmeta = {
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
        loaded, status, reason = evaluators._load_and_check_run(rdir, rmeta, topo, rules)
        assert status == "judged" and loaded is not None, f"{run_key} failed judged gate: status={status} reason={reason}"
        if run_key == "sc_odd_005_active_stream_silence":
            diseng = [g for g in loaded["logs"]["gates_7423"] if g["gate_kind"] == "controlledDisengage"]
            assert len(diseng) == 1 and diseng[0]["cause"] == "observationStale", diseng
            dt_ms = (diseng[0]["issue_time_s"] - plan.fault_start_s) * 1000.0
            assert 200.0 < dt_ms <= 400.0, f"silence reaction {dt_ms} ms outside (200, 400] ms"
        else:
            inhib = [g for g in loaded["logs"]["gates_7423"] if g["gate_kind"] == "inhibit"]
            assert len(inhib) == 1 and inhib[0]["cause"] == "observationStale", inhib

    # 2. Inject a real 200 ms wall-clock CARLA jitter stall between ticks t=0.5 and t=0.6 on a nominal stream:
    # monitor MUST NOT fire premature silence (< 280 ms) and MUST process ALL 10 real ticks 1:1!
    j_bus = tmp_path / "bus_jitter"
    j_dir = tmp_path / "run_jitter"
    j_dir.mkdir()
    j_env = dict(os.environ, ODD_MOCK_BUS_DIR=str(j_bus))
    assert subprocess.run(
        [
            str(rs_bin),
            "--openodd-json",
            str(openodd_path),
            "--identity-out",
            str(j_dir / "odd_run_identity.json"),
            "--mw-com-config",
            str(cfg),
            "--run-identity",
            "jitter-r1",
            "--scenario-id",
            "SC-ODD-001",
            "--max-publishes",
            "1",
        ],
        env=j_env,
        capture_output=True,
        text=True,
    ).returncode == 0
    j_end = j_dir / ".done"
    j_mon = subprocess.Popen(
        [str(mon_bin), "--mw-com-config", str(cfg), "--out-dir", str(j_dir), "--ready-file", str(j_dir / ".ready"), "--end-marker-file", str(j_end)],
        env=j_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    j_pub = subprocess.Popen(
        [str(pub_bin), "--mw-com-config", str(cfg), "--stimulus-jsonl", "-", "--out-dir", str(j_dir)],
        env=j_env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        dl = time.time() + 5.0
        while not (j_dir / ".ready").exists() and time.time() < dl:
            time.sleep(0.02)
        assert j_pub.stdin is not None
        for idx in range(10):
            if idx == 6:
                time.sleep(0.20)  # 200 ms CARLA jitter spike!
            t = round(idx * 0.1, 6)
            j_pub.stdin.write(
                json.dumps({"kind": "onboard", "sim_time_s": t, "ego_speed_kmh": 80.0, "lane_marking_state": "clear", "perception_health": "valid", "sample_time_s": t, "sample_valid": True}) + "\n"
            )
            j_pub.stdin.write(
                json.dumps({"kind": "external", "sim_time_s": t, "roadway_class": "motorway", "zone_status": "insideAuthorizedZone", "precipitation": "none", "visibility_range_m": 1000.0, "illumination": "daylight", "sample_time_s": t, "sample_valid": True}) + "\n"
            )
            j_pub.stdin.flush()
            time.sleep(0.05)
        j_pub.stdin.close()
        assert j_pub.wait(timeout=5) == 0
        j_end.write_text("done\n", encoding="utf-8")
        assert j_mon.wait(timeout=5) == 0
    finally:
        for p in (j_mon, j_pub):
            if p.poll() is None:
                p.kill()
                p.wait()

    j_rows = [json.loads(ln) for ln in (j_dir / "inproc_assessments.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert [r["sim_time_s"] for r in j_rows] == [round(i * 0.1, 6) for i in range(10)], j_rows
    assert all(not r["stream_silent"] for r in j_rows)

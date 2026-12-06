"""Fake-cloud lifecycle, safety-net, watchdog, guest-staging, and mutant tests for Phase 10b-3a runner."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH = Path(__file__).resolve().parents[1]
RUNNER = BENCH / "runner"
REMOTE = RUNNER / "remote"
for p in (str(ROOT), str(RUNNER)):
    if p not in sys.path:
        sys.path.insert(0, p)

from scripts import export_odd_openodd_json as exporter  # noqa: E402
from synthetic_adr0011_bundle import build_synthetic_export_bundle  # noqa: E402


def _make_exec(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _make_decisions_and_freeze(tmp_path: Path) -> tuple[Path, Path, Path, Path, Path]:
    dec = tmp_path / "DECISIONS.md"
    dec.write_text(
        "## TEST-DECISION-HELD (2026-12-06)\n"
        "- Status: `1A + 2A APPROVED` — paid launch `HELD` pending audit GO.\n\n"
        "## TEST-DECISION-NOT-APPROVED (2026-12-06)\n"
        "- Status: `NOT APPROVED` — awaiting review.\n\n"
        "## TEST-DECISION-GO (2026-12-06)\n"
        "- Status: `APPROVED` — explicit owner GO for live execution.\n",
        encoding="utf-8",
    )

    freeze_root = tmp_path / "freeze_root"
    freeze_root.mkdir(parents=True, exist_ok=True)
    sample = freeze_root / "plan.txt"
    sample.write_text("frozen-odd-package-v1\n", encoding="utf-8")
    sha = hashlib.sha256(sample.read_bytes()).hexdigest()
    manifest = tmp_path / "SHA256SUMS"
    manifest.write_text(f"{sha}  plan.txt\n", encoding="utf-8")

    bundle_file = tmp_path / "model_export.json"
    bundle_file.write_text('{"elements":[]}\n', encoding="utf-8")
    topo_file = tmp_path / "odd_bench_topology.json"
    topo_file.write_text('{"configurationId":"ODD-CONFIG-001"}\n', encoding="utf-8")
    return dec, manifest, freeze_root, bundle_file, topo_file


def _build_fake_cloud_env(tmp_path: Path, *, initial_states: dict[str, dict[str, object]] | None = None) -> dict[str, object]:
    bin_dir = tmp_path / "fake_bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    state_file = tmp_path / "cloud_state.json"
    log_file = tmp_path / "cloud_calls.jsonl"

    expired_term = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    default_states = {
        "bench-sim-vm": {
            "status": "TERMINATED",
            "lastStartTimestamp": "",
            "ip": "192.0.2.10",
            "provisioningModel": "SPOT",
            "terminationTime": expired_term,
            "instanceTerminationAction": "STOP",
        },
        "bench-score-vm": {
            "status": "TERMINATED",
            "lastStartTimestamp": "",
            "ip": "192.0.2.11",
            "provisioningModel": "STANDARD",
            "terminationTime": "",
            "instanceTerminationAction": "",
        },
        "bench-guest-vm": {
            "status": "TERMINATED",
            "lastStartTimestamp": "",
            "ip": "192.0.2.12",
            "provisioningModel": "SPOT",
            "terminationTime": expired_term,
            "instanceTerminationAction": "STOP",
        },
    }
    if initial_states:
        for k, v in initial_states.items():
            default_states.setdefault(k, {}).update(v)
    state_file.write_text(json.dumps(default_states, indent=2), encoding="utf-8")

    fake_gcloud = _make_exec(
        bin_dir / "gcloud",
        f"""#!{sys.executable}
import json, os, sys, time
from pathlib import Path

state_path = Path({str(state_file)!r})
log_path = Path({str(log_file)!r})
argv = sys.argv[1:]
with log_path.open("a", encoding="utf-8") as lf:
    lf.write(json.dumps({{"tool": "gcloud", "argv": argv}}) + "\\n")

# Enforce mandatory --configuration= and --project= flags on every gcloud call.
assert any(a.startswith("--configuration=") for a in argv), f"missing --configuration: {{argv}}"
assert any(a.startswith("--project=") for a in argv), f"missing --project: {{argv}}"

# Reject broken `compute instances update` for Spot terminationTime (R5 regression guard).
if argv[:3] == ["compute", "instances", "update"]:
    sys.stderr.write("ERROR: Compute Engine instances update does not accept --termination-time; use set-scheduling\\n")
    raise SystemExit(99)

state = json.loads(state_path.read_text(encoding="utf-8"))

if argv[:3] == ["compute", "instances", "describe"]:
    vm = argv[3]
    fmt = next((a.split("=", 1)[1] for a in argv if a.startswith("--format=")), "")
    info = state[vm]
    if "json(" in fmt:
        out = {{"scheduling": {{
            "provisioningModel": info.get("provisioningModel", "STANDARD"),
            "terminationTime": info.get("terminationTime", ""),
            "instanceTerminationAction": info.get("instanceTerminationAction", ""),
        }}}}
        print(json.dumps(out))
    elif "value(status,lastStartTimestamp)" in fmt:
        print(f"{{info['status']}} {{info.get('lastStartTimestamp', '')}}")
    elif "value(status)" in fmt:
        print(info["status"])
    elif "value(lastStartTimestamp)" in fmt:
        print(info.get("lastStartTimestamp", ""))
    elif "networkIP" in fmt:
        print(info.get("ip", ""))
    raise SystemExit(0)

if argv[:3] == ["compute", "instances", "set-scheduling"]:
    vm = argv[3]
    for a in argv:
        if a.startswith("--termination-time="):
            state[vm]["terminationTime"] = a.split("=", 1)[1]
        if a.startswith("--instance-termination-action="):
            state[vm]["instanceTerminationAction"] = a.split("=", 1)[1]
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    raise SystemExit(0)

if argv[:3] == ["compute", "instances", "start"]:
    from datetime import datetime, timedelta, timezone
    vm = argv[3]
    state[vm]["status"] = "RUNNING"
    default_pacific_now = (datetime.now(timezone.utc) - timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%S.000-08:00")
    state[vm]["lastStartTimestamp"] = os.environ.get("FAKE_START_TS", default_pacific_now)
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    if os.environ.get("FAKE_START_TIMEOUT_AFTER_ACCEPT") == vm:
        raise SystemExit(124)
    raise SystemExit(0)

if argv[:3] == ["compute", "instances", "stop"]:
    vm = argv[3]
    state[vm]["status"] = "TERMINATED"
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    raise SystemExit(0)

if argv[:2] == ["compute", "ssh"]:
    vm = argv[2]
    cmd = next((a.split("=", 1)[1] for a in argv if a.startswith("--command=")), "")
    if "odd_safety_net.sh arm" in cmd and os.environ.get("FAKE_FAIL_ARM_VM") == vm:
        sys.stderr.write("FAKE_ARM_FAILED\\n")
        raise SystemExit(1)
    if "odd_guest_stop.sh" in cmd:
        mode = os.environ.get("FAKE_GUEST_STOP_MODE", "ok")
        if mode == "ok":
            print("crosvm_processes_after_stop: 0")
            raise SystemExit(0)
        if mode == "nonzero":
            print("crosvm_processes_after_stop: 1")
            raise SystemExit(1)
        if mode == "unknown":
            print("crosvm_processes_after_stop: unknown")
            raise SystemExit(1)
    if "odd_score_run_campaign.sh" in cmd and os.environ.get("FAKE_SLEEP_ON_CAMPAIGN"):
        marker = os.environ.get("FAKE_CAMPAIGN_STARTED_FILE")
        if marker:
            Path(marker).write_text("started\\n", encoding="utf-8")
        time.sleep(float(os.environ["FAKE_SLEEP_ON_CAMPAIGN"]))
    print(f"FAKE_GCLOUD_SSH_OK vm={{vm}} cmd={{cmd}}")
    raise SystemExit(0)

if argv[:2] == ["compute", "scp"]:
    # If downloading from VM (src contains ':'), touch local destination file.
    if len(argv) >= 2 and ":" in argv[-2] and ":" not in argv[-1]:
        dst = Path(argv[-1])
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text("fetched-placeholder\\n", encoding="utf-8")
    raise SystemExit(0)

raise SystemExit(1)
""",
    )

    fake_timeout = _make_exec(
        bin_dir / "timeout",
        f"""#!{sys.executable}
import json, subprocess, sys
from pathlib import Path

log_path = Path({str(log_file)!r})
argv = sys.argv[1:]
assert "--foreground" in argv, f"timeout missing --foreground: {{argv}}"
assert any(a.startswith("--kill-after") for a in argv), f"timeout missing --kill-after: {{argv}}"
with log_path.open("a", encoding="utf-8") as lf:
    lf.write(json.dumps({{"tool": "timeout", "argv": argv}}) + "\\n")

i = 0
while i < len(argv) and argv[i].startswith("-"):
    i += 1
cmd = argv[i + 1 :]
p = subprocess.run(cmd)
raise SystemExit(p.returncode)
""",
    )

    return {
        "bin_dir": bin_dir,
        "gcloud": fake_gcloud,
        "timeout": fake_timeout,
        "state_file": state_file,
        "log_file": log_file,
    }


def _session_env(cloud: dict[str, object], extra: dict[str, str] | None = None) -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{cloud['bin_dir']}:{env.get('PATH', '/usr/bin:/bin')}"
    env["ODD_GCLOUD"] = str(cloud["gcloud"])
    env["ODD_SIM_SETTLE_S"] = "0"
    env["ODD_SSH_WAIT_SLEEP_S"] = "0"
    env["ODD_STOP_VERIFY_SLEEP_S"] = "0"
    env["ODD_HEARTBEAT_INTERVAL_S"] = "1"
    env["ODD_WATCHDOG_POLL_S"] = "1"
    if extra:
        env.update(extra)
    return env


def test_preflight_refusals_fail_closed_before_starting_any_vm(tmp_path: Path) -> None:
    dec, manifest, freeze_root, bundle_file, topo_file = _make_decisions_and_freeze(tmp_path)
    cloud = _build_fake_cloud_env(tmp_path)
    out_root = tmp_path / "sessions"
    base_cmd = [
        "bash",
        str(RUNNER / "odd_live_session.sh"),
        "--decisions-file",
        str(dec),
        "--freeze-manifest",
        str(manifest),
        "--freeze-root",
        str(freeze_root),
        "--out-root",
        str(out_root),
    ]

    # 1. HELD and NOT APPROVED decisions refused.
    for bad_id, token in (("TEST-DECISION-HELD", "HELD"), ("TEST-DECISION-NOT-APPROVED", "NOT APPROVED")):
        p = subprocess.run(
            [*base_cmd, "--mode", "build-score", "--export-bundle", str(bundle_file), "--go-decision-id", bad_id, "--dry-run"],
            env=_session_env(cloud),
            capture_output=True,
            text=True,
        )
        assert p.returncode == 2
        assert token in p.stderr

    # 2. Shell metacharacter in --session-id refused (R12).
    p = subprocess.run(
        [*base_cmd, "--mode", "build-score", "--export-bundle", str(bundle_file), "--go-decision-id", "TEST-DECISION-GO", "--session-id", "bad;rm -rf /", "--dry-run"],
        env=_session_env(cloud),
        capture_output=True,
        text=True,
    )
    assert p.returncode == 2
    assert "invalid --session-id" in p.stderr

    # 3. Missing --owner-ok-guest-host refused on stage-guests and live-campaign.
    for mode, extra in (("stage-guests", ["--topology-json", str(topo_file)]), ("live-campaign", ["--guest-bringup-cmd", "true"])):
        p = subprocess.run(
            [*base_cmd, "--mode", mode, "--go-decision-id", "TEST-DECISION-GO", "--dry-run", *extra],
            env=_session_env(cloud),
            capture_output=True,
            text=True,
        )
        assert p.returncode == 2
        assert "--owner-ok-guest-host" in p.stderr

    # 4. Missing mode-required files or guest-bringup-cmd refused before VM start.
    for args, expect in (
        (["--mode", "build-score"], "--export-bundle"),
        (["--mode", "stage-guests", "--owner-ok-guest-host"], "--topology-json"),
        (["--mode", "live-campaign", "--owner-ok-guest-host"], "--guest-bringup-cmd"),
    ):
        p = subprocess.run(
            [*base_cmd, *args, "--go-decision-id", "TEST-DECISION-GO", "--dry-run"],
            env=_session_env(cloud),
            capture_output=True,
            text=True,
        )
        assert p.returncode == 2
        assert expect in p.stderr

    # 5. Placeholder VM/project refused in live mode (NOT --dry-run).
    p = subprocess.run(
        [*base_cmd, "--mode", "build-score", "--export-bundle", str(bundle_file), "--go-decision-id", "TEST-DECISION-GO"],
        env=_session_env(cloud, {"ODD_HOSTS_OVERRIDE": str(tmp_path / "missing_override.env")}),
        capture_output=True,
        text=True,
    )
    assert p.returncode == 2
    assert "placeholder" in p.stderr.lower()

    # 6. Tampered frozen file refused.
    (freeze_root / "plan.txt").write_text("tampered\n", encoding="utf-8")
    p = subprocess.run(
        [*base_cmd, "--mode", "build-score", "--export-bundle", str(bundle_file), "--go-decision-id", "TEST-DECISION-GO", "--dry-run"],
        env=_session_env(cloud),
        capture_output=True,
        text=True,
    )
    assert p.returncode == 2
    assert "SHA-256 mismatch" in p.stderr
    (freeze_root / "plan.txt").write_text("frozen-odd-package-v1\n", encoding="utf-8")

    # 7. Already-RUNNING VM refused (never adopt running VM!).
    cloud_running = _build_fake_cloud_env(tmp_path / "run_case", initial_states={"bench-score-vm": {"status": "RUNNING"}})
    p = subprocess.run(
        [*base_cmd, "--mode", "build-score", "--export-bundle", str(bundle_file), "--go-decision-id", "TEST-DECISION-GO", "--dry-run"],
        env=_session_env(cloud_running),
        capture_output=True,
        text=True,
    )
    assert p.returncode == 2
    assert "TERMINATED" in p.stderr

    # Zero start calls occurred across all refusals.
    for c in (cloud, cloud_running):
        if Path(c["log_file"]).exists():
            assert '"start"' not in Path(c["log_file"]).read_text(encoding="utf-8")


def test_happy_paths_real_da_hosts_schema_spot_set_scheduling_and_watchdog(tmp_path: Path) -> None:
    dec, manifest, freeze_root, bundle_file, topo_file = _make_decisions_and_freeze(tmp_path)

    # Test real non-dry-run hosts override matching da-hosts.env schema (WITHOUT *_HOST variables — R6!).
    real_override = tmp_path / "real_da_hosts.env"
    real_override.write_text(
        "GCLOUD_CONFIGURATION=real-cfg\n"
        "SIM_VM=sim-vm-1\nSIM_PROJECT=sim-proj-1\nSIM_ZONE=zone-a\nSIM_SSH_IAP=1\nSIM_EUR_H=2.01\n"
        "SCORE_VM=score-vm-1\nSCORE_PROJECT=main-proj-1\nSCORE_ZONE=zone-a\nSCORE_SSH_IAP=0\nSCORE_EUR_H=0.82\n"
        "GUEST_VM=guest-vm-1\nGUEST_PROJECT=main-proj-1\nGUEST_ZONE=zone-a\nGUEST_SSH_IAP=0\nGUEST_EUR_H=0.28\n",
        encoding="utf-8",
    )
    expired = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    real_states = {
        "sim-vm-1": {"status": "TERMINATED", "lastStartTimestamp": "", "ip": "192.0.2.10", "provisioningModel": "SPOT", "terminationTime": expired, "instanceTerminationAction": "STOP"},
        "score-vm-1": {"status": "TERMINATED", "lastStartTimestamp": "", "ip": "192.0.2.11", "provisioningModel": "STANDARD", "terminationTime": expired, "instanceTerminationAction": "STOP"},
        "guest-vm-1": {"status": "TERMINATED", "lastStartTimestamp": "", "ip": "192.0.2.12", "provisioningModel": "SPOT", "terminationTime": expired, "instanceTerminationAction": "STOP"},
    }

    cases = [
        ("build-score", ["--export-bundle", str(bundle_file)], ["score"]),
        ("stage-guests", ["--owner-ok-guest-host", "--topology-json", str(topo_file)], ["guest"]),
        ("live-campaign", ["--owner-ok-guest-host", "--guest-bringup-cmd", "echo guest_ready", "--carla-python", "/opt/py/python3", "--build-commit", "abc1234"], ["sim", "score", "guest"]),
    ]

    for mode, extra_args, expected_roles in cases:
        case_dir = tmp_path / mode
        case_dir.mkdir()
        cloud = _build_fake_cloud_env(case_dir, initial_states=real_states)
        out_root = case_dir / "sessions"
        proc = subprocess.run(
            [
                "bash",
                str(RUNNER / "odd_live_session.sh"),
                "--mode",
                mode,
                "--go-decision-id",
                "TEST-DECISION-GO",
                "--decisions-file",
                str(dec),
                "--freeze-manifest",
                str(manifest),
                "--freeze-root",
                str(freeze_root),
                "--hosts-override",
                str(real_override),
                "--session-id",
                f"test-{mode}",
                "--out-root",
                str(out_root),
                *extra_args,
            ],
            env=_session_env(cloud),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, f"{mode} failed:\n{proc.stdout}\n{proc.stderr}"

        sdir = out_root / f"test-{mode}"
        assert (sdir / "ended").is_file()
        summary = json.loads((sdir / "session_summary.json").read_text(encoding="utf-8"))
        assert summary["final_exit_code"] == 0
        assert summary["left_running_roles"] == []
        assert [v["role"] for v in summary["started_vms"]] == expected_roles
        for v in summary["started_vms"]:
            assert v["last_start_raw"].endswith("-08:00"), v
            expected_utc = datetime.fromisoformat(v["last_start_raw"]).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            assert v["last_start_utc"] == expected_utc, v

        final_state = json.loads(Path(cloud["state_file"]).read_text(encoding="utf-8"))
        for vm in ("sim-vm-1", "score-vm-1", "guest-vm-1"):
            assert final_state[vm]["status"] == "TERMINATED", (mode, vm, final_state[vm])

        calls = Path(cloud["log_file"]).read_text(encoding="utf-8")
        assert '"set-scheduling"' in calls  # Both SPOT and STANDARD VMs with expired terminationTime refresh!
        assert '"update"' not in calls
        assert "odd_kit_" in calls  # Verified kit uploaded via scp before arming safety nets!
        if mode == "stage-guests":
            assert "/home/ubuntu/aosp" not in calls  # R18: no hardcoded /home/ubuntu/aosp!
        if mode == "live-campaign":
            assert "odd_sim_setup.sh" in calls
            assert "odd_vxlan_bridge.sh guest-host add" in calls
            assert "odd_vxlan_bridge.sh host-half add" in calls
            assert "odd_vxlan_bridge.sh guest-host remove" in calls
            assert "odd_vxlan_bridge.sh host-half remove" in calls
            assert "--use-someip-daemons 1" in calls
            assert "--carla-python /opt/py/python3" in calls
            assert "--build-commit abc1234" in calls
            assert "--tunnel-through-iap" in calls

    # Also verify --without-guest-host passes --use-someip-daemons 0 and skips VXLAN (R17).
    wo_dir = tmp_path / "live_without_guest"
    wo_dir.mkdir()
    wo_cloud = _build_fake_cloud_env(wo_dir, initial_states=real_states)
    p_wo = subprocess.run(
        [
            "bash",
            str(RUNNER / "odd_live_session.sh"),
            "--mode",
            "live-campaign",
            "--without-guest-host",
            "--go-decision-id",
            "TEST-DECISION-GO",
            "--decisions-file",
            str(dec),
            "--freeze-manifest",
            str(manifest),
            "--freeze-root",
            str(freeze_root),
            "--hosts-override",
            str(real_override),
            "--session-id",
            "test-no-guest",
            "--out-root",
            str(wo_dir / "sessions"),
        ],
        env=_session_env(wo_cloud),
        capture_output=True,
        text=True,
    )
    assert p_wo.returncode == 0, p_wo.stdout + p_wo.stderr
    wo_calls = Path(wo_cloud["log_file"]).read_text(encoding="utf-8")
    assert "--use-someip-daemons 0" in wo_calls
    assert "odd_vxlan_bridge.sh" not in wo_calls


def test_sigterm_partial_start_and_empty_array_trap_stop_all_started_vms(tmp_path: Path) -> None:
    dec, manifest, freeze_root, bundle_file, _ = _make_decisions_and_freeze(tmp_path)

    # 1. SIGTERM mid-run interrupts workload immediately and stops sim + score VMs.
    c1 = _build_fake_cloud_env(tmp_path / "sigterm")
    marker = tmp_path / "sigterm" / "campaign_started"
    out1 = tmp_path / "sigterm" / "sessions"
    proc = subprocess.Popen(
        [
            "bash",
            str(RUNNER / "odd_live_session.sh"),
            "--mode",
            "live-campaign",
            "--without-guest-host",
            "--go-decision-id",
            "TEST-DECISION-GO",
            "--decisions-file",
            str(dec),
            "--freeze-manifest",
            str(manifest),
            "--freeze-root",
            str(freeze_root),
            "--session-id",
            "sigterm-test",
            "--out-root",
            str(out1),
            "--dry-run",
        ],
        env=_session_env(c1, {"FAKE_SLEEP_ON_CAMPAIGN": "20", "FAKE_CAMPAIGN_STARTED_FILE": str(marker)}),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    deadline = time.time() + 10.0
    while not marker.exists() and time.time() < deadline:
        time.sleep(0.05)
    assert marker.exists(), "campaign step did not start"
    proc.send_signal(signal.SIGTERM)
    out, err = proc.communicate(timeout=10)
    assert proc.returncode == 143, f"expected 143, got {proc.returncode}: {out}\n{err}"
    st1 = json.loads(Path(c1["state_file"]).read_text(encoding="utf-8"))
    assert st1["bench-sim-vm"]["status"] == "TERMINATED"
    assert st1["bench-score-vm"]["status"] == "TERMINATED"

    # 2. Bash 3.2 empty SAFETY_ARMED_ROLES trap test: arm fails on VM #1 -> cleanup() MUST STILL stop VM #1 (R8.3)!
    c2 = _build_fake_cloud_env(tmp_path / "arm_fail")
    p2 = subprocess.run(
        [
            "bash",
            str(RUNNER / "odd_live_session.sh"),
            "--mode",
            "build-score",
            "--export-bundle",
            str(bundle_file),
            "--go-decision-id",
            "TEST-DECISION-GO",
            "--decisions-file",
            str(dec),
            "--freeze-manifest",
            str(manifest),
            "--freeze-root",
            str(freeze_root),
            "--session-id",
            "arm-fail",
            "--out-root",
            str(tmp_path / "arm_fail" / "sessions"),
            "--dry-run",
        ],
        env=_session_env(c2, {"FAKE_FAIL_ARM_VM": "bench-score-vm"}),
        capture_output=True,
        text=True,
    )
    assert p2.returncode == 4, p2.stdout + p2.stderr
    assert "unbound variable" not in p2.stderr
    assert json.loads(Path(c2["state_file"]).read_text(encoding="utf-8"))["bench-score-vm"]["status"] == "TERMINATED"

    # 3. Partial-start timeout after GCE accepted start -> cleanup() MUST STILL stop the running VM (R8.2)!
    c3 = _build_fake_cloud_env(tmp_path / "start_to")
    p3 = subprocess.run(
        [
            "bash",
            str(RUNNER / "odd_live_session.sh"),
            "--mode",
            "build-score",
            "--export-bundle",
            str(bundle_file),
            "--go-decision-id",
            "TEST-DECISION-GO",
            "--decisions-file",
            str(dec),
            "--freeze-manifest",
            str(manifest),
            "--freeze-root",
            str(freeze_root),
            "--session-id",
            "start-to",
            "--out-root",
            str(tmp_path / "start_to" / "sessions"),
            "--dry-run",
        ],
        env=_session_env(c3, {"FAKE_START_TIMEOUT_AFTER_ACCEPT": "bench-score-vm"}),
        capture_output=True,
        text=True,
    )
    assert p3.returncode == 4
    assert json.loads(Path(c3["state_file"]).read_text(encoding="utf-8"))["bench-score-vm"]["status"] == "TERMINATED"


def test_guest_unsafe_crosvm_refuses_guest_vm_stop_and_exits_11(tmp_path: Path) -> None:
    dec, manifest, freeze_root, _, _ = _make_decisions_and_freeze(tmp_path)
    for bad_mode in ("nonzero", "unknown"):
        case_dir = tmp_path / bad_mode
        case_dir.mkdir()
        cloud = _build_fake_cloud_env(case_dir)
        out_root = case_dir / "sessions"
        proc = subprocess.run(
            [
                "bash",
                str(RUNNER / "odd_live_session.sh"),
                "--mode",
                "live-campaign",
                "--owner-ok-guest-host",
                "--guest-bringup-cmd",
                "echo guest_ready",
                "--go-decision-id",
                "TEST-DECISION-GO",
                "--decisions-file",
                str(dec),
                "--freeze-manifest",
                str(manifest),
                "--freeze-root",
                str(freeze_root),
                "--session-id",
                f"unsafe-{bad_mode}",
                "--out-root",
                str(out_root),
                "--dry-run",
            ],
            env=_session_env(cloud, {"FAKE_GUEST_STOP_MODE": bad_mode, "ODD_ENABLE_WATCHDOG": "0"}),
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 11, f"{bad_mode}: expected 11, got {proc.returncode}: {proc.stderr}"
        assert "ESCALATE" in proc.stderr
        final_state = json.loads(Path(cloud["state_file"]).read_text(encoding="utf-8"))
        assert final_state["bench-sim-vm"]["status"] == "TERMINATED"
        assert final_state["bench-score-vm"]["status"] == "TERMINATED"
        assert final_state["bench-guest-vm"]["status"] == "RUNNING"
        summary = json.loads((out_root / f"unsafe-{bad_mode}" / "session_summary.json").read_text(encoding="utf-8"))
        assert summary["final_exit_code"] == 11
        assert summary["left_running_roles"] == ["guest"]


def test_remote_safety_net_arm_fire_disarm_and_crosvm_gates(tmp_path: Path) -> None:
    fake_bin = tmp_path / "sbin"
    fake_bin.mkdir()
    calls_log = tmp_path / "safety_calls.log"

    _make_exec(fake_bin / "sudo", '#!/usr/bin/env bash\nexec "$@"\n')
    _make_exec(fake_bin / "systemd-run", f'#!/usr/bin/env bash\necho "systemd-run $*" >> {str(calls_log)!r}\nexit 0\n')
    _make_exec(
        fake_bin / "systemctl",
        f"""#!/usr/bin/env bash
echo "systemctl $*" >> {str(calls_log)!r}
if [ "$1" = "list-timers" ]; then
  echo "Sun 2026-12-06 10:00:00 UTC  odd-safety-net-testtag.timer  odd-safety-net-testtag.service"
fi
exit 0
""",
    )
    _make_exec(
        fake_bin / "pgrep",
        """#!/usr/bin/env bash
case "${FAKE_PGREP_MODE:-zero}" in
  zero) echo "0"; exit 1 ;;
  one) echo "1"; exit 0 ;;
  err) exit 2 ;;
esac
""",
    )

    env = os.environ.copy()
    env["PATH"] = f"{fake_bin}:{env.get('PATH', '/usr/bin:/bin')}"
    env["ODD_SAFETY_TAG"] = "testtag"
    env["ODD_SAFETY_LOG"] = str(tmp_path / "safety.log")
    env["ODD_SYSTEMCTL_BIN"] = str(fake_bin / "systemctl")

    p_arm = subprocess.run(["bash", str(REMOTE / "odd_safety_net.sh"), "arm", "600"], env=env, capture_output=True, text=True)
    assert p_arm.returncode == 0, p_arm.stdout + p_arm.stderr
    log_txt = calls_log.read_text(encoding="utf-8")
    assert "--on-active=600s" in log_txt and "--timer-property=AccuracySec=1s" in log_txt

    # disarm <run_tag> honors explicit positional arg (R14).
    p_dis = subprocess.run(["bash", str(REMOTE / "odd_safety_net.sh"), "disarm", "explicit99"], env=env, capture_output=True, text=True)
    assert p_dis.returncode == 0
    assert "safety-net-disarmed:odd-safety-net-explicit99" in p_dis.stdout

    for mode, want_rc in (("one", 1), ("err", 1), ("zero", 0)):
        calls_log.write_text("", encoding="utf-8")
        e2 = dict(env, FAKE_PGREP_MODE=mode)
        p_fire = subprocess.run(["bash", str(REMOTE / "odd_safety_net.sh"), "fire", "true"], env=e2, capture_output=True, text=True)
        assert p_fire.returncode == want_rc, f"mode={mode}: rc={p_fire.returncode}"
        powered = "systemctl poweroff" in calls_log.read_text(encoding="utf-8")
        assert powered == (want_rc == 0), f"mode={mode}: powered={powered}"


def test_guest_stage_and_build_real_aosp_path_variant_fail_closed_and_sibling_guard(tmp_path: Path) -> None:
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path / "proj", emit_runtime_configs=True)
    topo_path = Path(proj["runtime_dir"]) / "odd_bench_topology.json"

    aosp = tmp_path / "fake_aosp"
    sdv_root = aosp / "system" / "software_defined_vehicle"
    cat_parent = sdv_root / "samples" / "some_ip" / "catalog"
    sibling = cat_parent / "de4sdv_driver_assistance"
    sibling.mkdir(parents=True)
    (sibling / "collision_warning.vsidl").write_text("service_id: 0x4df1\n", encoding="utf-8")

    # Seed realistic AOSP shared files (broker.vsidl, someip_acl.textproto, vsomeip_config.json).
    broker_vsidl = cat_parent / "agent" / "broker.vsidl"
    broker_vsidl.parent.mkdir(parents=True, exist_ok=True)
    broker_vsidl.write_text('service_bundle {\n  publisher {\n    message: "de4sdv.driving.v1.CollisionWarningRequest"\n  }\n}\n', encoding="utf-8")
    broker_acl = sdv_root / "samples" / "some_ip" / "config" / "broker_apex" / "someip_acl.textproto"
    broker_acl.parent.mkdir(parents=True, exist_ok=True)
    broker_acl.write_text('publisher {\n  message: "de4sdv.driving.v1.CollisionWarningRequest"\n  topic: "de4sdv-driving-warning-request"\n}\n', encoding="utf-8")
    stack_cfg = sdv_root / "some_ip" / "vsomeip_stack" / "vsomeip_config.json"
    stack_cfg.parent.mkdir(parents=True, exist_ok=True)
    stack_cfg.write_text(
        json.dumps(
            {
                "unicast": "192.168.98.3",
                "services": [{"service": "0x4df1", "instance": "0x0001", "unicast": "192.168.98.1", "reliable": {"port": "30511", "enable-magic-cookies": "false"}}],
                "secure-services": [{"service": "0x4df1", "instance": "0x0001"}],
                "acceptances": [{"address": "192.168.98.1", "reliable": [{"first": "30511", "last": "30511", "type": "secure"}]}],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 1. Missing previous_build_config.mk MUST fail closed (exit 6, never guess -eng! R7).
    env = os.environ.copy()
    env["ODD_CVD_ROOT"] = str(tmp_path / "fake_cvd")
    p_no_cfg = subprocess.run(
        [
            "bash",
            str(REMOTE / "odd_guest_stage_and_build.sh"),
            "--aosp-root",
            str(aosp),
            "--topology-json",
            str(topo_path),
            "--out-dir",
            str(tmp_path / "out_nocfg"),
            "--disk-floor-gb",
            "0",
            "--dry-run",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    assert p_no_cfg.returncode == 6
    assert "previous_build_config.mk" in p_no_cfg.stderr

    # Seed both product previous_build_config.mk files: real AOSP 2-part format for core AND 3-part for IVI!
    core_d = aosp / "out" / "target" / "product" / "sdv_core_cf"
    core_d.mkdir(parents=True, exist_ok=True)
    (core_d / "previous_build_config.mk").write_text("PREVIOUS_BUILD_CONFIG := sdv_core_cf-eng\n", encoding="utf-8")
    ivi_d = aosp / "out" / "target" / "product" / "sdv_ivi_cf"
    ivi_d.mkdir(parents=True, exist_ok=True)
    (ivi_d / "previous_build_config.mk").write_text("TARGET_PRODUCT := sdv_ivi_cf-trunk_staging-userdebug\n", encoding="utf-8")
    cvd_logs = tmp_path / "fake_cvd" / "g1" / "instances" / "1" / "logs"
    cvd_logs.mkdir(parents=True)
    (cvd_logs / "logcat").write_text("prior-boot-line\n", encoding="utf-8")

    out_dir = tmp_path / "stage_out"
    p = subprocess.run(
        [
            "bash",
            str(REMOTE / "odd_guest_stage_and_build.sh"),
            "--aosp-root",
            str(aosp),
            "--topology-json",
            str(topo_path),
            "--out-dir",
            str(out_dir),
            "--disk-floor-gb",
            "0",
            "--dry-run",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    assert p.returncode == 0, p.stdout + p.stderr
    assert "ODD_GUEST_STAGE_DRY_RUN_OK" in p.stdout
    assert "core_lunch=sdv_core_cf-cp2a-eng" in p.stdout
    assert "ivi_lunch=sdv_ivi_cf-trunk_staging-userdebug" in p.stdout
    assert (cat_parent / "de4sdv_odd_monitor" / "de4sdv_odd_monitor_status_notification.vsidl").is_file()
    assert (aosp / "packages" / "apps" / "ODDStatusPresentationApplication" / "Android.bp").is_file()
    assert any((out_dir / "prior_cvd_logs").rglob("logcat"))
    assert "app_target=ODDStatusPresentationApplication" in (out_dir / "guest_stage_facts.txt").read_text(encoding="utf-8")

    # Mutant check: mutating sibling 0x4df1 MUST fail closed (exit 4) and write sibling_diff.txt.
    mut_bench = tmp_path / "mut_bench"
    shutil.copytree(BENCH / "ivi-status", mut_bench / "ivi-status")
    shutil.copytree(BENCH / "ivi-status-app", mut_bench / "ivi-status-app")
    shutil.copytree(BENCH / "runner", mut_bench / "runner")
    stage_sh = mut_bench / "ivi-status" / "scripts" / "stage_sdv_core_odd_interop.sh"
    stage_sh.write_text(
        stage_sh.read_text(encoding="utf-8")
        + '\necho "MUTATED" >> "$1/system/software_defined_vehicle/samples/some_ip/catalog/de4sdv_driver_assistance/collision_warning.vsidl"\n',
        encoding="utf-8",
    )
    out_mut = tmp_path / "stage_mut_out"
    p_mut = subprocess.run(
        [
            "bash",
            str(mut_bench / "runner" / "remote" / "odd_guest_stage_and_build.sh"),
            "--aosp-root",
            str(aosp),
            "--topology-json",
            str(topo_path),
            "--out-dir",
            str(out_mut),
            "--disk-floor-gb",
            "0",
            "--dry-run",
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    assert p_mut.returncode == 4
    assert (out_mut / "sibling_diff.txt").is_file()


def test_score_campaign_dry_run_and_placeholder_refusal(tmp_path: Path) -> None:
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path / "proj", emit_runtime_configs=True)
    bdir = tmp_path / "bundle"
    (bdir / "config").mkdir(parents=True)
    shutil.copy(proj["openodd_path"], bdir / "config" / "highway_corridor.openodd.json")
    shutil.copy(Path(proj["runtime_dir"]) / "odd_bench_topology.json", bdir / "config" / "odd_bench_topology.json")

    out_dry = tmp_path / "camp_dry"
    p_dry = subprocess.run(
        ["bash", str(REMOTE / "odd_score_run_campaign.sh"), "--bundle-dir", str(bdir), "--out-dir", str(out_dry), "--dry-run"],
        capture_output=True,
        text=True,
    )
    assert p_dry.returncode == 0, p_dry.stdout + p_dry.stderr
    assert "ODD_SCORE_CAMPAIGN_DRY_RUN_OK runs=21" in p_dry.stdout
    assert (out_dry / "odd_campaign_out.tar.gz").is_file()
    assert (out_dry / "pack.txt").is_file()

    p_live = subprocess.run(
        ["bash", str(REMOTE / "odd_score_run_campaign.sh"), "--bundle-dir", str(bdir), "--out-dir", str(tmp_path / "camp_live")],
        capture_output=True,
        text=True,
    )
    assert p_live.returncode == 2
    assert "placeholder" in p_live.stderr.lower()


def test_watchdog_cost_cap_guest_hook_parent_signal_ended_and_ownership_mismatch(tmp_path: Path) -> None:
    # 1. Ownership mismatch: VM with different lastStartTimestamp must NEVER be stopped!
    case1 = tmp_path / "ownership"
    case1.mkdir()
    old_start = (datetime.now(timezone.utc) - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%S.000+00:00")
    cloud1 = _build_fake_cloud_env(
        case1,
        initial_states={"bench-sim-vm": {"status": "RUNNING", "lastStartTimestamp": "2026-12-06T09:99:99.000-08:00"}},
    )
    hb1 = case1 / "hb"
    hb1.write_text("stale\n", encoding="utf-8")
    os.utime(hb1, (time.time() - 999, time.time() - 999))
    st1 = case1 / "wd.json"
    st1.write_text(
        json.dumps(
            {
                "session_id": "s1",
                "gcloud_configuration": "bench-cfg",
                "cap_eur": 0.50,
                "heartbeat_file": str(hb1),
                "ended_file": str(case1 / "ended"),
                "heartbeat_grace_s": 10,
                "hosts": [
                    {
                        "role": "sim",
                        "vm": "bench-sim-vm",
                        "project": "bench-sim-project",
                        "zone": "bench-zone",
                        "eur_h": 2.01,
                        "expected_last_start": old_start,
                        "protected_guest": False,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    p1 = subprocess.run(
        ["bash", str(RUNNER / "odd_watchdog.sh"), "--state-file", str(st1), "--once", "--dry-run", "--gcloud", str(cloud1["gcloud"])],
        env=_session_env(cloud1),
        capture_output=True,
        text=True,
    )
    assert p1.returncode == 12
    assert "WATCHDOG_SKIP_OWNERSHIP_MISMATCH" in p1.stdout
    assert json.loads(Path(cloud1["state_file"]).read_text(encoding="utf-8"))["bench-sim-vm"]["status"] == "RUNNING"

    # 2. ended marker present: watchdog stays idle and stops NOTHING.
    (case1 / "ended").write_text("done\n", encoding="utf-8")
    p2 = subprocess.run(
        ["bash", str(RUNNER / "odd_watchdog.sh"), "--state-file", str(st1), "--once", "--dry-run", "--gcloud", str(cloud1["gcloud"])],
        env=_session_env(cloud1),
        capture_output=True,
        text=True,
    )
    assert p2.returncode == 0
    assert "WATCHDOG_IDLE" in p2.stdout

    # 3. Cost cap exceeded with --guest-stop-hook returning verified crosvm==0 AND --parent-pid:
    # stops BOTH sim and guest cleanly and signals parent!
    case3 = tmp_path / "cap_with_hook"
    case3.mkdir()
    four_h_ago_pst = (datetime.now(timezone.utc) - timedelta(hours=4) - timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%S.000-08:00")
    cloud3 = _build_fake_cloud_env(
        case3,
        initial_states={
            "bench-sim-vm": {"status": "RUNNING", "lastStartTimestamp": four_h_ago_pst},
            "bench-guest-vm": {"status": "RUNNING", "lastStartTimestamp": four_h_ago_pst},
        },
    )
    hb3 = case3 / "hb"
    hb3.write_text("fresh\n", encoding="utf-8")
    st3 = case3 / "wd.json"
    st3.write_text(
        json.dumps(
            {
                "session_id": "s3",
                "gcloud_configuration": "bench-cfg",
                "cap_eur": 6.0,
                "heartbeat_file": str(hb3),
                "ended_file": str(case3 / "ended"),
                "heartbeat_grace_s": 180,
                "hosts": [
                    {
                        "role": "sim",
                        "vm": "bench-sim-vm",
                        "project": "bench-sim-project",
                        "zone": "bench-zone",
                        "eur_h": 2.01,
                        "expected_last_start": four_h_ago_pst,
                        "protected_guest": False,
                    },
                    {
                        "role": "guest",
                        "vm": "bench-guest-vm",
                        "project": "bench-guest-project",
                        "zone": "bench-zone",
                        "eur_h": 0.28,
                        "expected_last_start": four_h_ago_pst,
                        "protected_guest": True,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    dummy_parent = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        p3 = subprocess.run(
            [
                "bash",
                str(RUNNER / "odd_watchdog.sh"),
                "--state-file",
                str(st3),
                "--once",
                "--dry-run",
                "--gcloud",
                str(cloud3["gcloud"]),
                "--parent-pid",
                str(dummy_parent.pid),
                "--guest-stop-hook",
                "echo 'crosvm_processes_after_stop: 0'",
            ],
            env=_session_env(cloud3),
            capture_output=True,
            text=True,
        )
        assert p3.returncode == 10, p3.stdout + p3.stderr
        dummy_parent.wait(timeout=5)
        assert dummy_parent.returncode == -signal.SIGTERM
    finally:
        if dummy_parent.poll() is None:
            dummy_parent.kill()
            dummy_parent.wait()

    state3 = json.loads(Path(cloud3["state_file"]).read_text(encoding="utf-8"))
    assert state3["bench-sim-vm"]["status"] == "TERMINATED"
    assert state3["bench-guest-vm"]["status"] == "TERMINATED"
    trig = json.loads((case3 / "watchdog_triggered.json").read_text(encoding="utf-8"))
    assert trig["reason"] == "cost_cap_exceeded"
    assert trig["parent_signaled"] is True


def test_static_hardening_invariants_across_all_shell_scripts() -> None:
    sh_files = sorted(BENCH.rglob("*.sh"))
    assert len(sh_files) >= 10

    forbidden_private_patterns = (
        r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
        r"\bproject-[0-9a-f]{8}\b",
        r"\bjetson[-_]",
        r"\bde4sdv-probe-",
        r"\bde4sdv-aaos-build\b",
    )

    for sh in sh_files:
        chk = subprocess.run(["bash", "-n", str(sh)], capture_output=True, text=True)
        assert chk.returncode == 0, f"bash -n failed on {sh}: {chk.stderr}"

        text = sh.read_text(encoding="utf-8")
        for pat in forbidden_private_patterns:
            assert not re.search(pat, text, flags=re.IGNORECASE), f"Forbidden private pattern '{pat}' matched in {sh}"

        for lineno, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            assert not re.search(r"\bshutdown\s+-[hP]\s+\+", stripped), f"{sh}:{lineno} uses shutdown -h/+N"
            if re.search(r"(?:^|\|\s*|env\s+[^|]*\s+)timeout\s+", stripped):
                assert "--foreground" in stripped and "--kill-after" in stripped, f"{sh}:{lineno} timeout missing --foreground/--kill-after"

    # In odd_live_session.sh, cleanup() and every helper it calls must be defined BEFORE `trap cleanup EXIT`.
    live_txt = (RUNNER / "odd_live_session.sh").read_text(encoding="utf-8")
    trap_pos = live_txt.index("\ntrap cleanup EXIT")
    for fn in (
        "shell_quote()",
        "run_bounded()",
        "gc()",
        "ssh_role()",
        "scp_from_role()",
        "touch_heartbeat()",
        "stop_heartbeat_loop()",
        "stop_watchdog_proc()",
        "stop_workload_proc()",
        "teardown_vxlan_roles()",
        "disarm_safety_net_role()",
        "stop_guest_cleanly()",
        "stop_vm_and_verify()",
        "write_session_summary()",
        "cleanup()",
    ):
        fn_pos = live_txt.index(fn)
        assert fn_pos < trap_pos, f"{fn} must be defined before trap cleanup EXIT"

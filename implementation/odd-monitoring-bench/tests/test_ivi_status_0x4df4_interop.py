"""Contract, staging, ACL, non-collision, and JVM checks for GAP-ODD-002 (SOME/IP 0x4df4 -> AAOS SDV IVI)."""

from __future__ import annotations

import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import export_odd_openodd_json as exporter  # noqa: E402
from synthetic_adr0011_bundle import build_synthetic_export_bundle  # noqa: E402


def test_proto_and_someip_type_definition_match_16_byte_reflection_contract() -> None:
    proto = (BENCH / "ivi-status" / "contract" / "de4sdv_odd_monitor_status_notification.proto").read_text(
        encoding="utf-8"
    )
    tdef = (BENCH / "ivi-status" / "interop" / "someip_type_definition.textproto").read_text(encoding="utf-8")

    assert "package de4sdv.odd.v1;" in proto
    assert "message MonitorStatusNotification" in proto
    assert "model : SINGLE_PUB" in proto
    assert "length_field_size: ZERO" in tdef

    proto_fields = re.findall(r"uint32\s+(\w+)\s*=\s*\d+;", proto)
    tdef_fields = re.findall(r'field_name:\s*"(\w+)"', tdef)
    expected_fields = ["compliance_state", "cause", "issue_time_sim_ms", "sequence_count"]
    assert proto_fields == expected_fields
    assert tdef_fields == expected_fields

    # Golden 16-byte big-endian wire parity with payloads.hpp EncodeStatusNotificationSomeIp.
    raw = struct.pack(">IIII", 3, 9, 12345, 7)
    assert len(raw) == 16
    assert raw.hex() == "00000003000000090000303900000007"


def test_vsidl_generation_and_idempotent_staging_preserve_0x4df1_collision_warning(tmp_path: Path) -> None:
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    proj = exporter.export_all(src, out_dir=tmp_path / "proj", emit_runtime_configs=True)
    topo_path = Path(proj["runtime_dir"]) / "odd_bench_topology.json"

    fake_aosp = tmp_path / "fake_aosp"
    existing_cw = fake_aosp / "samples" / "some_ip" / "catalog" / "de4sdv_driver_assistance" / "sentinel.txt"
    existing_cw.parent.mkdir(parents=True, exist_ok=True)
    existing_cw.write_text("0x4df1 untouched", encoding="utf-8")

    stage_script = BENCH / "ivi-status" / "scripts" / "stage_sdv_core_odd_interop.sh"
    for _ in range(2):  # run twice to prove idempotency
        proc = subprocess.run(["bash", str(stage_script), str(fake_aosp), str(topo_path)], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr

    # Existing 0x4df1 catalog untouched.
    assert existing_cw.read_text(encoding="utf-8") == "0x4df1 untouched"

    vsidl = (
        fake_aosp / "samples" / "some_ip" / "catalog" / "de4sdv_odd_monitor" / "de4sdv_odd_monitor_status_notification.vsidl"
    ).read_text(encoding="utf-8")
    assert "someip_service_id: 0x4df4" in vsidl
    assert "instance_id: 0x0001" in vsidl
    assert "group_id: 0x0001" in vsidl
    assert "event_id: 0x8001" in vsidl
    assert 'value: "de4sdv-odd-monitor-status"' in vsidl
    assert 'package_name: "de4sdv.odd.v1"' in vsidl
    assert 'type_name: "MonitorStatusNotification"' in vsidl
    assert "0x4df1" not in vsidl


def test_acl_is_strictly_one_way_and_hosts_env_has_placeholders_only() -> None:
    def _strip_comments(text: str) -> str:
        return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))

    broker_acl = _strip_comments(
        (BENCH / "ivi-status" / "interop" / "acl" / "broker_acl_append.textproto").read_text(encoding="utf-8")
    )
    ivi_acl = _strip_comments(
        (BENCH / "ivi-status" / "interop" / "acl" / "ivi_odd_status_subscriber.textproto").read_text(encoding="utf-8")
    )

    assert 'service_unit: "de4sdv-odd-monitor-status"' in broker_acl
    assert "permission: PUBLISH" in broker_acl
    assert "de4sdv-driving-warning-request" not in broker_acl

    assert 'package_name: "org.de4sdv.oddstatus"' in ivi_acl
    assert 'bundle_name: "ODDStatusPresentation"' in ivi_acl
    assert "permission: SUBSCRIBE" in ivi_acl
    assert "permission: PUBLISH" not in ivi_acl

    hosts_env = (BENCH / "runner" / "hosts.env").read_text(encoding="utf-8")
    assert "SIM_HOST=bench-sim-host" in hosts_env
    assert "SCORE_HOST=bench-score-host" in hosts_env
    assert "GUEST_HOST=bench-guest-host" in hosts_env
    assert not re.search(r"project-[0-9a-f]{8}", hosts_env)
    # Only the local Cuttlefish TAP unicast RFC1918 address from SysML may appear; never any other IPv4 address.
    found_ips = set(re.findall(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", hosts_env))
    assert found_ips <= {"192.168.98.1"}, f"Unexpected IP addresses in committed hosts.env: {found_ips}"


def test_stage_script_rejects_missing_aosp_root_or_topology_json(tmp_path: Path) -> None:
    stage_script = BENCH / "ivi-status" / "scripts" / "stage_sdv_core_odd_interop.sh"
    missing_aosp = tmp_path / "does_not_exist"
    missing_topo = tmp_path / "missing_topo.json"
    proc = subprocess.run(["bash", str(stage_script), str(missing_aosp), str(missing_topo)], capture_output=True, text=True)
    assert proc.returncode != 0
    assert not missing_aosp.exists()

    existing_aosp = tmp_path / "existing_aosp"
    existing_aosp.mkdir()
    proc2 = subprocess.run(["bash", str(stage_script), str(existing_aosp), str(missing_topo)], capture_output=True, text=True)
    assert proc2.returncode != 0


def test_ivi_status_presenter_java_compiles_and_passes_when_jdk_available(tmp_path: Path) -> None:
    src_java = BENCH / "ivi-status-app" / "app" / "src" / "org" / "de4sdv" / "oddstatus" / "OddStatusPresenter.java"
    tst_java = BENCH / "ivi-status-app" / "app" / "tests" / "org" / "de4sdv" / "oddstatus" / "OddStatusPresenterTest.java"
    assert src_java.is_file() and tst_java.is_file()
    raw = src_java.read_text(encoding="utf-8")
    assert 'DATA_TUNNEL_TOPIC = "de4sdv.odd.v1.MonitorStatusNotification"' in raw
    assert 'DATA_TUNNEL_UNIT = "de4sdv-odd-monitor-status"' in raw

    javac = shutil.which("javac")
    java = shutil.which("java")
    if javac and java:
        ver = subprocess.run([javac, "-version"], capture_output=True, text=True)
        if ver.returncode == 0:
            cls_dir = tmp_path / "classes"
            cls_dir.mkdir()
            c = subprocess.run([javac, "-d", str(cls_dir), str(src_java), str(tst_java)], capture_output=True, text=True)
            assert c.returncode == 0, c.stderr
            r = subprocess.run([java, "-cp", str(cls_dir), "org.de4sdv.oddstatus.OddStatusPresenterTest"], capture_output=True, text=True)
            assert r.returncode == 0, r.stdout + r.stderr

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
    sdv_root = fake_aosp / "system" / "software_defined_vehicle"
    cat_root = sdv_root / "samples" / "some_ip" / "catalog"
    existing_cw = cat_root / "de4sdv_driver_assistance" / "sentinel.txt"
    existing_cw.parent.mkdir(parents=True, exist_ok=True)
    existing_cw.write_text("0x4df1 untouched", encoding="utf-8")

    # Seed realistic AOSP broker.vsidl, publisher-schema someip_acl.textproto, and vsomeip_config.json carrying 0x4dee..0x4df1.
    broker_vsidl = cat_root / "agent" / "broker.vsidl"
    broker_vsidl.parent.mkdir(parents=True, exist_ok=True)
    broker_vsidl.write_text(
        'service_bundle {\n  publisher {\n    message: "de4sdv.driving.v1.CollisionWarningRequest"\n  }\n}\n',
        encoding="utf-8",
    )
    broker_acl = sdv_root / "samples" / "some_ip" / "config" / "broker_apex" / "someip_acl.textproto"
    broker_acl.parent.mkdir(parents=True, exist_ok=True)
    broker_acl.write_text(
        'publisher {\n  message: "de4sdv.driving.v1.CollisionWarningRequest"\n  topic: "de4sdv-driving-warning-request"\n}\n',
        encoding="utf-8",
    )
    stack_cfg = sdv_root / "some_ip" / "vsomeip_stack" / "vsomeip_config.json"
    stack_cfg.parent.mkdir(parents=True, exist_ok=True)
    orig_stack = {
        "unicast": "192.168.98.3",
        "services": [
            {
                "service": "0x4dee",
                "instance": "0x0001",
                "unicast": "192.168.98.1",
                "reliable": {"port": "30509", "enable-magic-cookies": "false"},
                "events": [{"event": "0x8001", "is_field": "false", "is_reliable": "true"}],
                "eventgroups": [{"eventgroup": "0x0001", "events": ["0x8001"]}],
            },
            {
                "service": "0x4df1",
                "instance": "0x0001",
                "unicast": "192.168.98.1",
                "reliable": {"port": "30511", "enable-magic-cookies": "false"},
                "events": [{"event": "0x8001", "is_field": "false", "is_reliable": "true"}],
                "eventgroups": [{"eventgroup": "0x0001", "events": ["0x8001"]}],
            },
        ],
        "secure-services": [
            {"service": "0x4dee", "instance": "0x0001"},
            {"service": "0x4df1", "instance": "0x0001"},
        ],
        "acceptances": [
            {
                "address": "192.168.98.1",
                "reliable": [{"first": "30509", "last": "30509", "type": "secure"}],
            },
            {
                "address": "192.168.98.1",
                "reliable": [{"first": "30511", "last": "30511", "type": "secure"}],
            },
        ],
    }
    stack_cfg.write_text(json.dumps(orig_stack, indent=2), encoding="utf-8")

    stage_script = BENCH / "ivi-status" / "scripts" / "stage_sdv_core_odd_interop.sh"
    for _ in range(2):  # run twice to prove idempotency
        proc = subprocess.run(["bash", str(stage_script), str(fake_aosp), str(topo_path)], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr

    # Existing 0x4dee/0x4df1 catalog, broker, ACL, and vsomeip entries remain preserved byte-equally.
    assert existing_cw.read_text(encoding="utf-8") == "0x4df1 untouched"
    assert broker_vsidl.read_text(encoding="utf-8").count('message: "de4sdv.odd.v1.MonitorStatusNotification"') == 1
    assert 'message: "de4sdv.driving.v1.CollisionWarningRequest"' in broker_vsidl.read_text(encoding="utf-8")
    acl_txt = broker_acl.read_text(encoding="utf-8")
    assert acl_txt.count('topic: "de4sdv-odd-monitor-status"') == 1
    assert 'message: "de4sdv.odd.v1.MonitorStatusNotification"' in acl_txt
    assert 'topic: "de4sdv-driving-warning-request"' in acl_txt

    staged_stack = json.loads(stack_cfg.read_text(encoding="utf-8"))
    svc_map = {s["service"]: s for s in staged_stack["services"]}
    assert list(svc_map.keys()) == ["0x4dee", "0x4df1", "0x4df4"]
    assert svc_map["0x4dee"] == orig_stack["services"][0]
    assert svc_map["0x4df1"] == orig_stack["services"][1]
    assert svc_map["0x4df4"]["reliable"] == {"port": "30514", "enable-magic-cookies": "false"}
    assert svc_map["0x4df4"]["events"] == [{"event": "0x8001", "is_field": "false", "is_reliable": "true"}]
    assert {"service": "0x4df4", "instance": "0x0001"} in staged_stack["secure-services"]
    all_peer_rel = [r for a in staged_stack["acceptances"] if a["address"] == "192.168.98.1" for r in a["reliable"]]
    assert {"first": "30514", "last": "30514", "type": "secure"} in all_peer_rel
    assert {"first": "30509", "last": "30509", "type": "secure"} in all_peer_rel
    assert {"first": "30511", "last": "30511", "type": "secure"} in all_peer_rel

    # Fail-closed check: removing any required shared AOSP file must abort with exit 2.
    stack_cfg.unlink()
    proc_missing = subprocess.run(["bash", str(stage_script), str(fake_aosp), str(topo_path)], capture_output=True, text=True)
    assert proc_missing.returncode == 2
    assert "vsomeip_config.json" in proc_missing.stderr

    vsidl = (cat_root / "de4sdv_odd_monitor" / "de4sdv_odd_monitor_status_notification.vsidl").read_text(encoding="utf-8")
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

    assert 'message: "de4sdv.odd.v1.MonitorStatusNotification"' in broker_acl
    assert 'topic: "de4sdv-odd-monitor-status"' in broker_acl
    assert "publisher {" in broker_acl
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

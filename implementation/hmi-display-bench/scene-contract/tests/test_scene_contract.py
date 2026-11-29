"""Contract consistency tests for INC-HMI-001 scene-contract (service 0x4df2 & 0x4df3)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IDS = ROOT / "service_ids.json"
PROTO = ROOT / "contract" / "de4sdv_hmi_display_scene.proto"
TYPE_DEF = ROOT / "interop" / "someip_type_definition.textproto"
VSIDL = ROOT / "interop" / "de4sdv_hmi_display_scene.vsidl"
BUNDLE = ROOT / "interop" / "de4sdv_hmi_display_scene_bundle.vsidl"
BROKER_ACL = ROOT / "interop" / "broker_acl_append.textproto"
IVI_SUB_ACL = ROOT / "interop" / "acl" / "ivi_scene_subscriber.textproto"
IVI_OBJ_ACL = ROOT / "interop" / "acl" / "ivi_broker_object_policy.textproto"
STACK = ROOT / "interop" / "vsomeip_config.json"
GEN = ROOT / "scripts" / "gen_scene_someip_vsidl.py"


def _ids() -> dict:
    return json.loads(IDS.read_text(encoding="utf-8"))


def test_generated_vsidl_mapping_is_not_stale() -> None:
    res = subprocess.run([sys.executable, str(GEN), "--check"], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr


def test_proto_fields_match_service_ids_and_someip_type_definition() -> None:
    icd = _ids()["icd"]
    expected = [(f["name"], f["number"], f["proto_type"]) for f in icd["data_tunnel"]["fields"]]
    proto_text = PROTO.read_text(encoding="utf-8")
    parsed = [
        (m.group(2), int(m.group(3)), m.group(1).strip())
        for m in re.finditer(
            r"^\s*((?:repeated\s+)?(?:uint32|float))\s+(\w+)\s*=\s*(\d+)",
            proto_text,
            re.M,
        )
    ]
    assert parsed == expected
    assert "option (.sdv.vsidl.v1.publication)" in proto_text

    td_names = re.findall(r'field_name:\s*"([^"]+)"', TYPE_DEF.read_text(encoding="utf-8"))
    assert td_names == [name for name, _, _ in expected]


def test_proto_repeated_field_bounds_match_service_ids() -> None:
    fields = _ids()["icd"]["data_tunnel"]["fields"]
    proto_text = PROTO.read_text(encoding="utf-8")
    for field in fields:
        if field["proto_type"].startswith("repeated "):
            pat = rf'{field["name"]}\s*=\s*{field["number"]}\s*\[\s*\(\.sdv\.vsidl\.v1\.repeated_field_max_count\)\s*=\s*{field["max_count"]}\s*\]'
            assert re.search(pat, proto_text), f"missing max_count for {field['name']}"


def test_service_ids_are_unique_across_kept_and_hmi_services() -> None:
    icd = _ids()["icd"]
    services = [
        *(k["service_id"] for k in icd["someip_kept"]),
        icd["someip_display_scene"]["service_id"],
        icd["someip_renderer_vehicle_data"]["service_id"],
    ]
    ports = [
        *(k["port"] for k in icd["someip_kept"]),
        icd["someip_display_scene"]["port"],
        icd["someip_renderer_vehicle_data"]["port"],
    ]
    assert len(services) == len(set(services)) == 5
    assert len(ports) == len(set(ports)) == 5

    stack = json.loads(STACK.read_text(encoding="utf-8"))
    stack_sids = [s["service"] for s in stack["services"]]
    assert stack_sids == services
    stack_ports = [int(s["reliable"]["port"]) for s in stack["services"]]
    assert stack_ports == ports


def test_acls_and_bundle_agree_on_message_unit_and_subject() -> None:
    data = _ids()
    tunnel = data["icd"]["data_tunnel"]
    ivi = data["lane_choices"]["ivi_subscriber"]
    hb = data["lane_choices"]["har_heartbeat"]
    subject = f"{ivi['package']}.{ivi['bundle']}"

    for path in (VSIDL, BUNDLE, BROKER_ACL, IVI_SUB_ACL, IVI_OBJ_ACL):
        text = path.read_text(encoding="utf-8")
        if path != VSIDL:
            assert tunnel["message"] in text, path.name
        if path != BUNDLE:
            assert tunnel["service_unit"] in text, path.name

    assert f'include: "{subject}"' in IVI_OBJ_ACL.read_text(encoding="utf-8")
    sub_text = IVI_SUB_ACL.read_text(encoding="utf-8")
    assert "client {" not in sub_text
    assert hb["service"] == "com.google.displaysafety.harry.DriverUIService"
    assert hb["channel"] == "driver-ui-service"

    # Renderer external topics bind to HarSdvVehicleDataPublisher (never duplicated in SomeIpBroker bundle).
    vsidl_text = VSIDL.read_text(encoding="utf-8")
    bundle_text = BUNDLE.read_text(encoding="utf-8")
    broker_acl_text = BROKER_ACL.read_text(encoding="utf-8")
    assert "sdv_topic_parameterization {" in vsidl_text
    assert 'service_bundle_name: "HarSdvVehicleDataPublisher"' not in vsidl_text
    assert "com.sdv.google.display_safety.VehicleSpeed" not in bundle_text
    assert "com.sdv.google.display_safety.TellTaleStatus" not in bundle_text
    for ev in data["icd"]["someip_renderer_vehicle_data"]["events"]:
        assert f'topic: "{ev["topic"]}"' in vsidl_text
        if ev["name"] not in ("vehicle_speed_ext", "current_gear_ext"):
            assert ev["service_unit"] in broker_acl_text
            assert f'name: "{ev["service_unit"]}"' in broker_acl_text
    assert 'name: "de4sdv-hmi-display-scene"' in broker_acl_text


def test_vsidl_has_separate_some_ip_mapping_and_instance_impl_and_bool_primitive() -> None:
    text = VSIDL.read_text(encoding="utf-8")
    assert text.count("some_ip_mapping {") == 2
    assert text.count("instance_impl {") == 5  # 1 for 0x4df2 + 4 for 0x4df3
    assert "someip_primitive: BOOLEAN" not in text
    assert "someip_primitive: BOOL" in text

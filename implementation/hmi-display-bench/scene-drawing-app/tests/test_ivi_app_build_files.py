"""Build-file, manifest, sepolicy, and contract alignment checks for AAOS IVI SceneDrawingApplication."""

from __future__ import annotations

import json
import re
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
CONTRACT_ROOT = APP_ROOT.parent / "scene-contract"
APP_BP = APP_ROOT / "app" / "Android.bp"
CONTRACT_BP = APP_ROOT / "contract" / "Android.bp"
MANIFEST = APP_ROOT / "app" / "AndroidManifest.xml"
SEPOLICY = APP_ROOT / "sepolicy" / "de4sdv_hmi_scene_app.te"
SUBSCRIBER = APP_ROOT / "app" / "src" / "org" / "de4sdv" / "hmidisplay" / "ivi" / "SceneGatewaySubscriber.java"
HEARTBEAT = APP_ROOT / "app" / "src" / "org" / "de4sdv" / "hmidisplay" / "ivi" / "HarHeartbeatSender.java"
IDS = CONTRACT_ROOT / "service_ids.json"


def _bp_list(text: str, module_name: str, field: str) -> list[str]:
    mod = re.search(rf'name:\s*"{re.escape(module_name)}".*?\n\}}', text, re.S)
    assert mod, f"module {module_name} missing"
    block = re.search(rf'{field}:\s*\[(.*?)\]', mod.group(0), re.S)
    assert block, f"field {field} missing in {module_name}"
    return re.findall(r'"([^"]+)"', block.group(1))


def _strip_bp_comments(text: str) -> str:
    return re.sub(r"//.*", "", text)


def test_android_bp_has_no_soong_namespace_and_matches_model_splits() -> None:
    app_bp = APP_BP.read_text(encoding="utf-8")
    contract_bp = CONTRACT_BP.read_text(encoding="utf-8")
    assert "soong_namespace" not in _strip_bp_comments(app_bp)
    assert "soong_namespace" not in _strip_bp_comments(contract_bp)

    scene_srcs = _bp_list(app_bp, "de4sdv_hmi_scene_model", "srcs")
    ivi_srcs = _bp_list(app_bp, "de4sdv_hmi_ivi_model", "srcs")
    excluded = _bp_list(app_bp, "De4sdvHmiSceneDrawingApp", "exclude_srcs")
    assert sorted(excluded) == sorted(scene_srcs + ivi_srcs)

    for rel in scene_srcs + ivi_srcs:
        assert (APP_ROOT / "app" / rel).is_file(), f"Android.bp lists missing source {rel}"

    static_libs = _bp_list(app_bp, "De4sdvHmiSceneDrawingApp", "static_libs")
    assert "de4sdv_hmi_display_scene_proto_java" in static_libs
    assert "harsdv-grpc-java-proto-lite" in static_libs
    assert "grpc-java-okhttp-client-lite" in static_libs


def test_manifest_subscriber_heartbeat_and_sepolicy_match_service_ids() -> None:
    data = json.loads(IDS.read_text(encoding="utf-8"))
    ivi = data["lane_choices"]["ivi_subscriber"]
    broker = data["lane_choices"]["sdv_core_broker"]
    tunnel = data["icd"]["data_tunnel"]
    hb = data["lane_choices"]["har_heartbeat"]

    manifest = MANIFEST.read_text(encoding="utf-8")
    assert f'package="{ivi["package"]}"' in manifest
    assert 'android:name="libsdvgatewayclient-java-sdk"' in manifest
    assert 'android:name="org.de4sdv.hmidisplay.ivi.MainActivity"' in manifest

    sub = SUBSCRIBER.read_text(encoding="utf-8")
    assert f'SUBJECT_PACKAGE = "{ivi["package"]}"' in sub
    assert f'SUBJECT_BUNDLE = "{ivi["bundle"]}"' in sub
    assert f'PUBLISHER_PACKAGE = "{broker["package"]}"' in sub
    assert f'PUBLISHER_BUNDLE = "{broker["bundle"]}"' in sub
    assert f'MESSAGE_NAME = "{tunnel["message"]}"' in sub
    assert f'UNIT = "{tunnel["service_unit"]}"' in sub

    hb_src = HEARTBEAT.read_text(encoding="utf-8")
    assert f'DEFAULT_TARGET = "{hb["default_proxy_addr"]}"' in hb_src
    assert "SOURCE_INSTRUMENT_CLUSTER" in hb_src

    sepolicy = SEPOLICY.read_text(encoding="utf-8")
    assert "sdv_gateway_client_domain(de4sdv_hmi_scene_app)" in sepolicy
    assert "net_domain(de4sdv_hmi_scene_app)" in sepolicy

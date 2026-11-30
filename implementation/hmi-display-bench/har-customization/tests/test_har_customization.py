"""Patch-series integrity, localization codec, and boundary tests for DE4SDV HAR customization."""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

HAR_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = HAR_ROOT / "scripts"
PATCHES = HAR_ROOT / "patches"
ASSETS = HAR_ROOT / "assets"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import generate_metric_locale as loc  # noqa: E402


def test_patch_sha256sums_and_no_framework_changes() -> None:
    sums_file = PATCHES / "SHA256SUMS"
    assert sums_file.is_file()
    lines = [ln.strip() for ln in sums_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 4

    listed: set[str] = set()
    for line in lines:
        digest, name = line.split(None, 1)
        name = name.lstrip("*")
        listed.add(name)
        patch = PATCHES / name
        assert patch.is_file(), name
        actual = hashlib.sha256(patch.read_bytes()).hexdigest()
        assert actual == digest, f"SHA256 mismatch for {name}"

        text = patch.read_text(encoding="utf-8")
        touched = re.findall(r"^\+\+\+ b/(.+)$", text, re.M)
        assert touched, f"empty patch {name}"
        for path in touched:
            assert not path.startswith("framework/"), f"patch {name} must not modify framework/: {path}"

    on_disk = {p.name for p in PATCHES.glob("*.diff")}
    assert on_disk == listed


def test_gitattributes_disables_whitespace_check_on_diffs() -> None:
    attr = (PATCHES / ".gitattributes").read_text(encoding="utf-8")
    assert "*.diff -whitespace" in attr


def test_metric_and_warning_locale_protobuf_is_up_to_date_and_decodes_cleanly() -> None:
    res = subprocess.run(
        [sys.executable, str(SCRIPTS / "generate_metric_locale.py"), "--check"],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, res.stdout + res.stderr

    entries = dict(loc.decode_locale_protobuf((ASSETS / "default.protobuf").read_bytes()))
    assert entries["label_mph"] == "km/h"
    assert entries["label_high_voltage_alert"] == "COLLISION WARNING"
    assert entries["desc_charge_now_to_avoid_malfunction"] == "BRAKE NOW"
    assert entries["desc_charge_now_to_avoid_malfunction_1"] == "BRAKE NOW"
    assert entries["label_low_tire_pressure"] == "WARNING UNAVAILABLE"
    assert entries["label_please_check_tire_pressure"] == "Collision warning offline"
    # Unrelated upstream entries remain intact.
    assert entries["app_name"] == "DriverUI"
    assert entries["label_speed_limit"] == "SPEED LIMIT"


def test_patch_02_covers_every_exhaustive_telltale_crate_and_fixes_update_alerts_bug() -> None:
    p2 = (PATCHES / "0002-de4sdv-har-collision-warning-and-ext-topics.diff").read_text(encoding="utf-8")
    required_files = [
        "service/vehicledata/sdv_vehicledata_catalog_v1/vehicledata_system.vsidl",
        "service/vehicledata/vehicledata_publisher_service/src/lib.rs",
        "service/har-sdv-service/src/observe.rs",
        "service/har-sdv-service/src/integrations_v1.rs",
        "service/product/har_sdv_service_bundle_apex/acl_configs/har_sdv_service/acl.textproto",
        "service/product/har_sdv_service_bundle_apex/acl_configs/har_sdv_vehicle_data_publisher/acl.textproto",
        "reference/harry-control-api/src/vehicle_data.rs",
        "reference/harry-grpcio-server/src/legacy_vehicle_data_service.rs",
        "reference/harry-grpcio-server/src/vehicle_data_service.rs",
        "reference/harry-grpcio-server/src/clients/vehicle_data_client.rs",
        "reference/harry-tonic-server/src/vehicle_data_service.rs",
        "reference/harry-tonic-server/src/client/vehicle_data_client.rs",
        "reference/harry-app-core/src/state/app_state.rs",
        "reference/harry-app-core/src/state/actions.rs",
        "reference/harry-app-core/src/test_log.rs",
        "reference/harry-app-core/src/ui/presenter.rs",
        "utils/harry-rpc-client/src/main.rs",
    ]
    touched = set(re.findall(r"^\+\+\+ b/(.+)$", p2, re.M))
    for path in required_files:
        assert path in touched, f"Patch 0002 missing {path}"
    assert "self.active_alerts.remove(&alert_type);" in p2
    assert "NotificationVariant::Emergency" in p2
    assert "SomeIpBrokerPublisher" in p2


def test_apply_script_dry_runs_cleanly_when_local_display_safety_clone_is_set() -> None:
    ds_dir = os.environ.get("DE4SDV_DISPLAY_SAFETY_DIR")
    if not ds_dir or not Path(ds_dir).is_dir():
        pytest.skip("DE4SDV_DISPLAY_SAFETY_DIR not set (optional local pin verification)")
    res = subprocess.run(
        ["bash", str(SCRIPTS / "apply_har_patches.sh"), "check", ds_dir],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, res.stdout + res.stderr


def test_patch_03_hides_center_weather_panel_strictly_in_reference_ui_model() -> None:
    p3 = (PATCHES / "0003-de4sdv-har-hide-center-weather-panel.diff").read_text(encoding="utf-8")
    touched = set(re.findall(r"^\+\+\+ b/(.+)$", p3, re.M))
    assert touched == {"reference/harry-app-core/src/ui/model.rs"}
    assert "#har-panel2-2" in p3
    assert "Weather/M" in p3
    assert "weather_panel_visible: false" in p3
    assert "weather_card_visible: false" in p3


def test_patch_04_adds_loopback_audio_fallback_and_zero_default_fcw_hold() -> None:
    p4 = (PATCHES / "0004-de4sdv-har-loopback-audio-and-fcw-hold.diff").read_text(encoding="utf-8")
    touched = set(re.findall(r"^\+\+\+ b/(.+)$", p4, re.M))
    assert touched == {
        "reference/platforms/har-platform-android/src/audio/v2.rs",
        "reference/harry-app-core/src/configuration.rs",
        "reference/harry-app-core/src/state/app_state.rs",
        "reference/harry-app-core/src/state/actions.rs",
        "reference/harry-app/src/services.rs",
    }
    assert "LoopbackMono" in p4
    assert "collision_warning_min_hold_ms" in p4
    assert "Duration::ZERO" in p4
    assert "CollisionWarningHoldExpired" in p4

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
import patch_warning_banner_dcf as dcf  # noqa: E402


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


def _build_synthetic_dcf() -> bytes:
    """Construct a minimal synthetic DesignCompose binary matching the Notification layout."""
    def view_node(name: str, style: bytes, children: list[bytes] | None = None) -> bytes:
        fs: list[tuple[int, int, bytes | int]] = [
            (1, 0, 1),
            (2, 2, b"1:1"),
            (3, 2, name.encode("utf-8")),
            (8, 2, style),
        ]
        if children:
            cont = dcf._encode_fields([(2, 2, c) for c in children])
            fs.append((9, 2, dcf._encode_fields([(1, 2, cont)])))
        return dcf._encode_fields(fs)

    def make_style(
        w: float, h: float, ty: float = 0.0, top_y: float = 0.0, bg: bytes | None = None, tc: bytes | None = None
    ) -> bytes:
        ls = dcf._encode_fields([
            (1, 2, dcf._encode_rect_points(670.0, 0.0, top_y, 0.0)),
            (2, 2, dcf._encode_rect_points(16.0, 16.0, 16.0, 16.0)),
            (3, 2, dcf._encode_fields([(1, 0, 10)])),
            (8, 2, dcf._encode_dim_points(w)),
            (9, 2, dcf._encode_dim_points(h)),
            (10, 2, dcf._encode_dim_points(w)),
            (12, 2, dcf._encode_dim_points(h)),
            (14, 2, dcf._encode_size(w, h)),
            (20, 0, 1),
        ])
        ns_fields: list[tuple[int, int, bytes | int]] = [
            (4, 2, dcf._encode_font_weight(400.0)),
            (12, 2, dcf._encode_fields([(13, 5, dcf._f32(4.0)), (14, 5, dcf._f32(ty))])),
            (13, 0, 1),
            (17, 2, dcf._encode_size(w, h)),
        ]
        if bg is not None:
            ns_fields.append((7, 2, bg))
        if tc is not None:
            ns_fields.append((45, 2, tc))
        return dcf._encode_fields([(1, 2, ls), (2, 2, dcf._encode_fields(ns_fields))])

    charcoal = dcf._encode_solid_background((32, 31, 31, 255))
    gray = dcf._encode_solid_background((141, 146, 143, 255))

    def make_variant(vname: str) -> bytes:
        title = view_node("Low tire pressure", make_style(381.0, 36.0, tc=gray))
        sub = view_node("Please check tire pressure.", make_style(381.0, 28.0, tc=gray))
        txt = view_node("Text", make_style(381.0, 64.0, ty=38.0), [title, sub])
        sp_top = view_node("Frame 1739329251", make_style(381.0, 32.0))
        col = view_node("Frame 1739329248", make_style(381.0, 140.0), [sp_top, txt])
        img = view_node("Image", make_style(148.0, 70.0))
        inner = view_node("Frame 1739329249", make_style(539.0, 140.0), [col, img])
        card = view_node("Alert/S", make_style(571.0, 172.0, ty=-35.0, bg=charcoal), [inner])
        return view_node(vname, make_style(579.0, 102.0), [card])

    emg = make_variant("#driving/notification=emergency")
    wrn = make_variant("#driving/notification=warning")
    stage = view_node("#HAR-stage", make_style(1920.0, 720.0), [view_node("Notification", make_style(579.0, 102.0, ty=612.0, top_y=612.0))])
    cset = view_node("Notification", make_style(599.0, 390.0), [wrn, emg])

    body = dcf._encode_fields([
        (1, 2, dcf._encode_fields([(1, 2, dcf.EMERGENCY_KEY), (2, 2, emg)])),
        (1, 2, dcf._encode_fields([(1, 2, dcf.WARNING_KEY), (2, 2, wrn)])),
        (1, 2, dcf._encode_fields([(1, 2, dcf.COMPONENT_SET_KEY), (2, 2, cset)])),
        (1, 2, dcf._encode_fields([(1, 2, dcf.HAR_STAGE_KEY), (2, 2, stage)])),
    ])
    header = b"HDR"
    tail = b"TAILBYTES"
    return dcf._encode_varint(len(header)) + header + dcf._encode_varint(len(body)) + body + tail


def test_patch_warning_banner_dcf_sets_red_unclipped_layout_and_top_center_position(tmp_path: Path) -> None:
    raw = _build_synthetic_dcf()
    patched, stats = dcf.patch_dcf_bytes(raw)
    assert stats == {"alert_cards_patched": 4, "stage_positions_patched": 1}
    assert patched.endswith(b"TAILBYTES")

    # Idempotent
    patched2, stats2 = dcf.patch_dcf_bytes(patched)
    assert patched2 == patched
    assert stats2 == stats

    # Verify solid red background bytes appear in Emergency and amber in Warning,
    # and charcoal (32, 31, 31) is gone from patched Alert/S cards.
    red_bg = dcf._encode_solid_background(dcf.EMERGENCY_BG_RGBA)
    amber_bg = dcf._encode_solid_background(dcf.WARNING_BG_RGBA)
    white_fg = dcf._encode_solid_background(dcf.TITLE_FG_RGBA)
    assert red_bg in patched
    assert amber_bg in patched
    assert white_fg in patched
    assert dcf._f32(dcf.CARD_HEIGHT) in patched
    assert dcf._f32(dcf.NOTIFICATION_TOP_Y) in patched
    assert dcf._f32(-35.0) not in patched
    assert dcf._f32(612.0) not in patched

    # CLI check mode works cleanly on synthetic file.
    p = tmp_path / "CuF1b1eAIukB6YszX6B5OZ"
    p.write_bytes(raw)
    res_apply = subprocess.run(
        [sys.executable, str(SCRIPTS / "patch_warning_banner_dcf.py"), "--allow-any-upstream", str(p)],
        capture_output=True, text=True,
    )
    assert res_apply.returncode == 0, res_apply.stdout + res_apply.stderr
    res_check = subprocess.run(
        [sys.executable, str(SCRIPTS / "patch_warning_banner_dcf.py"), "--check", str(p)],
        capture_output=True, text=True,
    )
    assert res_check.returncode == 0, res_check.stdout + res_check.stderr

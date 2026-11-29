"""Tests for Cuttlefish 3-guest HAR-over-IVI overlay generator and shell launchers."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SESSION_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = SESSION_ROOT / "scripts"
if str(SESSION_ROOT) not in sys.path:
    sys.path.insert(0, str(SESSION_ROOT))

import cuttlefish_overlay as ov  # noqa: E402


def test_overlay_cli_generates_valid_three_guest_config_and_manifest(tmp_path: Path) -> None:
    out_json = tmp_path / "overlay.json"
    out_manifest = tmp_path / "manifest.json"
    res = subprocess.run(
        [
            sys.executable,
            str(SESSION_ROOT / "cuttlefish_overlay.py"),
            "--host-package", "/opt/aosp/out/host/linux-x86",
            "--har-product-out", "/opt/aosp/out/target/product/sdv_har_cf",
            "--ivi-product-out", "/opt/aosp/out/target/product/sdv_ivi_cf",
            "--core-product-out", "/opt/aosp/out/target/product/sdv_core_cf",
            "--out", str(out_json),
            "--manifest-out", str(out_manifest),
        ],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, res.stdout + res.stderr

    cfg = json.loads(out_json.read_text(encoding="utf-8"))
    ov.validate_overlay_config(cfg)
    assert len(cfg["instances"]) == 3
    assert cfg["instances"][0]["graphics"]["gpu_mode"] == ov.HAR_GPU_MODE
    assert cfg["instances"][1]["graphics"]["displays"][1]["overlays"] == [
        {"vm_index": 0, "display_index": 0}
    ]
    assert "androidboot.sdv.someip.enable=true" in cfg["instances"][2]["boot"]["extra_bootconfig_args"]

    manifest = json.loads(out_manifest.read_text(encoding="utf-8"))
    assert manifest["overlay"] == {
        "target_vm": "vm1",
        "target_display_index": 1,
        "source_vm": "vm0",
        "source_display_index": 0,
    }
    assert [g["guest_enforce_security"] for g in manifest["guests"]] == [False, False, True]


def test_overlay_validator_rejects_duplicate_sdv_instance_and_mismatched_dimensions() -> None:
    spec = ov.OverlaySpec(
        host_package="/opt/host",
        har_product_out="/opt/har",
        ivi_product_out="/opt/ivi",
        core_product_out="/opt/core",
    )
    cfg = ov.build_overlay_config(spec)
    cfg["instances"][1]["graphics"]["displays"][1]["height"] = 1080
    with pytest.raises(ov.OverlayConfigError, match="must match IVI cluster display 1"):
        ov.validate_overlay_config(cfg)

    cfg2 = ov.build_overlay_config(spec)
    cfg2["instances"][2]["boot"]["extra_bootconfig_args"] = cfg2["instances"][1]["boot"]["extra_bootconfig_args"]
    with pytest.raises(ov.OverlayConfigError, match="duplicate"):
        ov.validate_overlay_config(cfg2)


def test_shell_scripts_pass_bash_n_and_render_and_refuse_systemd_unit(tmp_path: Path) -> None:
    boot_sh = SCRIPTS / "boot_hmi_three_guests.sh"
    cap_sh = SCRIPTS / "capture_hmi_session.sh"
    for script in (boot_sh, cap_sh):
        chk = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
        assert chk.returncode == 0, chk.stderr

    out_dir = tmp_path / "out"
    env = os.environ.copy()
    env.update({
        "AOSP_HOST_OUT": "/opt/aosp/out/host/linux-x86",
        "HAR_PRODUCT_OUT": "/opt/aosp/out/target/product/sdv_har_cf",
        "IVI_PRODUCT_OUT": "/opt/aosp/out/target/product/sdv_ivi_cf",
        "CORE_PRODUCT_OUT": "/opt/aosp/out/target/product/sdv_core_cf",
    })
    rendered = subprocess.run(["bash", str(boot_sh), "render", str(out_dir)], env=env, capture_output=True, text=True)
    assert rendered.returncode == 0, rendered.stdout + rendered.stderr
    assert (out_dir / "hmi_three_guests_overlay.json").is_file()
    assert (out_dir / "overlay_manifest.json").is_file()

    # Verify systemd --user unit refusal via injectable CGROUP_PATH.
    fake_cgroup = tmp_path / "cgroup"
    fake_cgroup.write_text("0::/user.slice/user-1000.slice/user@1000.service/app.slice/foo.service\n", encoding="utf-8")
    env["CGROUP_PATH"] = str(fake_cgroup)
    refused = subprocess.run(["bash", str(boot_sh), "check", str(out_dir)], env=env, capture_output=True, text=True)
    assert refused.returncode != 0
    assert "systemd --user unit" in refused.stdout + refused.stderr

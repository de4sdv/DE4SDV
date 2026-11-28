"""Staging and guest-install script checks for AAOS IVI SceneDrawingApplication."""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = APP_ROOT / "scripts" / "stage_scene_drawing_app.sh"


def test_stage_and_revert_into_fake_aosp_tree(tmp_path: Path) -> None:
    aosp = tmp_path / "aosp"
    samples = aosp / "system" / "software_defined_vehicle" / "samples"
    gw_src = aosp / "system" / "software_defined_vehicle" / "sdv_gateway" / "libsdvgatewayclient_java" / "src"
    samples.mkdir(parents=True)
    (gw_src / "google" / "sdv" / "gateway" / "client").mkdir(parents=True)
    (gw_src / "google" / "sdv" / "gateway" / "client" / "SdvGatewayClient.java").write_text(
        "package google.sdv.gateway.client; public class SdvGatewayClient {}\n",
        encoding="utf-8",
    )

    env = {**os.environ, "AOSP_TOP": str(aosp)}
    for cmd in ("check", "stage"):
        res = subprocess.run(["bash", str(SCRIPT), cmd], env=env, capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr

    staged = samples / "de4sdv_hmi_scene_drawing"
    assert (staged / "app" / "Android.bp").is_file()
    assert (staged / "app" / "AndroidManifest.xml").is_file()
    assert (staged / "app" / "src" / "google" / "sdv" / "gateway" / "client" / "SdvGatewayClient.java").is_file()
    assert (staged / "app" / "src" / "org" / "de4sdv" / "hmidisplay" / "ivi" / "MainActivity.java").is_file()
    assert (staged / "app" / "resources" / "org" / "de4sdv" / "hmidisplay" / "scene" / "fonts" / "DejaVuSans.ttf").is_file()
    assert (staged / "contract" / "Android.bp").is_file()
    assert (staged / "contract" / "de4sdv_hmi_display_scene.proto").is_file()
    assert (staged / "sepolicy" / "de4sdv_hmi_scene_app.te").is_file()

    rev = subprocess.run(["bash", str(SCRIPT), "revert"], env=env, capture_output=True, text=True)
    assert rev.returncode == 0, rev.stdout + rev.stderr
    assert not staged.exists()


def test_install_pushes_apk_and_acls_through_fake_adb(tmp_path: Path) -> None:
    aosp = tmp_path / "aosp"
    apk = aosp / "out/target/product/sdv_ivi_cf/vendor/priv-app/De4sdvHmiSceneDrawingApp/De4sdvHmiSceneDrawingApp.apk"
    apk.parent.mkdir(parents=True)
    apk.write_bytes(b"fake-apk")

    adb_log = tmp_path / "adb.log"
    fake_adb = tmp_path / "adb"
    fake_adb.write_text(
        f"#!/usr/bin/env bash\necho \"$*\" >> \"{adb_log}\"\n",
        encoding="utf-8",
    )
    fake_adb.chmod(fake_adb.stat().st_mode | stat.S_IXUSR)

    env = {**os.environ, "AOSP_TOP": str(aosp), "ADB": str(fake_adb), "IVI_ADB": "127.0.0.1:6522"}
    res = subprocess.run(["bash", str(SCRIPT), "install"], env=env, capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr

    log = adb_log.read_text(encoding="utf-8")
    assert "De4sdvHmiSceneDrawingApp.apk /vendor/priv-app/De4sdvHmiSceneDrawingApp/De4sdvHmiSceneDrawingApp.apk" in log
    assert "/product/etc/sdv_authz_acls/org.de4sdv.hmidisplay/SceneDrawingApplication.textproto" in log
    assert "/product/etc/sdv_authz_acls/com.android.sdv.someip/SomeIpBroker.textproto" in log

"""Staging and stack-config preservation tests for INC-HMI-001 scene-contract."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

CONTRACT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = CONTRACT_ROOT / "scripts"
TEMPLATE = CONTRACT_ROOT / "interop" / "vsomeip_config.json"


def _make_fake_aosp(tmp_path: Path, peer: str = "192.168.98.1") -> Path:
    aosp = tmp_path / "aosp"
    samples = aosp / "system" / "software_defined_vehicle" / "samples"
    catalog = samples / "some_ip" / "catalog"
    (catalog / "agent").mkdir(parents=True)
    (samples / "some_ip" / "config" / "broker_apex").mkdir(parents=True)
    stack_dir = aosp / "system" / "software_defined_vehicle" / "some_ip" / "vsomeip_stack"
    stack_dir.mkdir(parents=True)

    (catalog / "agent" / "broker.vsidl").write_text(
        'package: "com.android.sdv.someip"\n\nservice_bundle {\n  name: "SomeIpBroker"\n'
        '  publisher {\n    message: "de4sdv.driving.v1.CollisionWarningRequest"\n  }\n}\n',
        encoding="utf-8",
    )
    (samples / "some_ip" / "config" / "broker_apex" / "someip_acl.textproto").write_text(
        'publisher {\n  message: "de4sdv.driving.v1.CollisionWarningRequest"\n'
        '  topic: "de4sdv-driving-warning-request"\n}\n',
        encoding="utf-8",
    )
    # Seed stack config with prior increments 0x4dee, 0x4df0, 0x4df1.
    full = json.loads(TEMPLATE.read_text(encoding="utf-8").replace("__SCORE_SOMEIP_PEER__", peer))
    prior = {
        **full,
        "services": [s for s in full["services"] if s["service"] in ("0x4dee", "0x4df0", "0x4df1")],
        "secure-services": [
            s for s in full["secure-services"] if s["service"] in ("0x4dee", "0x4df0", "0x4df1")
        ],
        "acceptances": [
            {
                "address": peer,
                "reliable": [
                    {"first": "30509", "last": "30509", "type": "secure"},
                    {"first": "30510", "last": "30510", "type": "secure"},
                    {"first": "30511", "last": "30511", "type": "secure"},
                ],
            }
        ],
    }
    (stack_dir / "vsomeip_config.json").write_text(json.dumps(prior, indent=2) + "\n", encoding="utf-8")
    return aosp


def test_render_stack_config_merges_acceptances_and_rejects_prior_drift(tmp_path: Path) -> None:
    out = tmp_path / "rendered.json"
    res = subprocess.run(
        [sys.executable, str(SCRIPTS / "render_stack_config.py"),
         "--template", str(TEMPLATE), "--peer", "192.168.98.1", "--out", str(out)],
        capture_output=True, text=True,
    )
    assert res.returncode == 0, res.stderr
    rendered = json.loads(out.read_text(encoding="utf-8"))
    assert len(rendered["acceptances"]) == 1
    assert len(rendered["acceptances"][0]["reliable"]) == 5

    # If existing tree has a modified 0x4df1 port, renderer refuses to overwrite it.
    bad_current = tmp_path / "bad_current.json"
    mutated = json.loads(out.read_text(encoding="utf-8"))
    for svc in mutated["services"]:
        if svc["service"] == "0x4df1":
            svc["reliable"]["port"] = "39999"
    bad_current.write_text(json.dumps(mutated), encoding="utf-8")
    refused = subprocess.run(
        [sys.executable, str(SCRIPTS / "render_stack_config.py"),
         "--template", str(TEMPLATE), "--peer", "192.168.98.1",
         "--current", str(bad_current), "--out", str(tmp_path / "should_not_exist.json")],
        capture_output=True, text=True,
    )
    assert refused.returncode != 0
    assert not (tmp_path / "should_not_exist.json").exists()


def test_stage_and_revert_preserve_prior_increments_and_are_idempotent(tmp_path: Path) -> None:
    aosp = _make_fake_aosp(tmp_path)
    run_dir = tmp_path / "run"
    env = {
        **os.environ,
        "AOSP_TOP": str(aosp),
        "SCORE_SOMEIP_PEER": "192.168.98.1",
        "RUN_DIR": str(run_dir),
    }
    script = str(SCRIPTS / "stage_sdv_core_interop.sh")

    for cmd in ("check", "stage", "stage"):  # second stage verifies idempotence
        res = subprocess.run(["bash", script, cmd], env=env, capture_output=True, text=True)
        assert res.returncode == 0, res.stdout + res.stderr

    catalog_dir = aosp / "system/software_defined_vehicle/samples/some_ip/catalog/de4sdv_hmi_display"
    assert (catalog_dir / "de4sdv_hmi_display_scene.proto").is_file()
    assert (catalog_dir / "de4sdv_hmi_display_scene_someip.vsidl").is_file()

    broker_vsidl = (aosp / "system/software_defined_vehicle/samples/some_ip/catalog/agent/broker.vsidl").read_text()
    assert broker_vsidl.count("de4sdv.hmi.v1.DisplaySceneMessage") == 1
    assert "de4sdv.driving.v1.CollisionWarningRequest" in broker_vsidl
    assert "com.sdv.google.display_safety.VehicleSpeed" not in broker_vsidl
    assert "com.sdv.google.display_safety.TellTaleStatus" not in broker_vsidl

    broker_acl = (aosp / "system/software_defined_vehicle/samples/some_ip/config/broker_apex/someip_acl.textproto").read_text()
    assert broker_acl.count('topic: "de4sdv-hmi-display-scene"') == 1
    assert broker_acl.count('name: "de4sdv-hmi-display-scene"') == 1
    assert "de4sdv-driving-warning-request" in broker_acl

    stack = json.loads((aosp / "system/software_defined_vehicle/some_ip/vsomeip_stack/vsomeip_config.json").read_text())
    assert [s["service"] for s in stack["services"]] == ["0x4dee", "0x4df0", "0x4df1", "0x4df2", "0x4df3"]

    rev = subprocess.run(["bash", script, "revert"], env=env, capture_output=True, text=True)
    assert rev.returncode == 0, rev.stdout + rev.stderr
    assert not catalog_dir.exists()
    reverted_stack = json.loads((aosp / "system/software_defined_vehicle/some_ip/vsomeip_stack/vsomeip_config.json").read_text())
    assert [s["service"] for s in reverted_stack["services"]] == ["0x4dee", "0x4df0", "0x4df1"]

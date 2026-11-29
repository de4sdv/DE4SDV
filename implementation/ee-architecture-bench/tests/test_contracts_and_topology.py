"""Contract tests for pure-SysML EE bench projection, vxedge manifests, mw::com configs, and S1 stream."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zlib

import pytest
import yaml

from evaluators.verdict_schema import load_sysml_projector
from runner.s1_stream import (
    RECORD_SIZE,
    extract_s1_commands_from_jsonl,
    write_binary_stream,
)

BENCH_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BENCH_ROOT.parents[1]
GENERATOR = REPO_ROOT / "scripts" / "generate_ee_bench_artifacts.py"
PROJECTOR = load_sysml_projector(REPO_ROOT)


def test_topology_holds_both_routes_in_one_topology() -> None:
    topo = PROJECTOR.build_topology_dict(REPO_ROOT)
    assert topo["increment"] == "INC-EE-001"
    assert topo["configurationIdentity"] == "EE-CONFIG-001"
    node_ids = {n["id"] for n in topo["nodes"]}
    assert node_ids == {
        "eeCentralComputer",
        "eeActuationZoneController",
        "eeOtherZoneController",
        "eeActuationECU",
    }
    link_map = {lk["id"]: lk for lk in topo["links"]}
    assert set(link_map) == {
        "eeEthernetBackbone",
        "eeActuationZoneCANFDBus",
        "eeOtherZoneCANFDBus",
        "eeDirectCANFDLink",
    }
    assert link_map["eeDirectCANFDLink"]["endpoints"] == ["eeCentralComputer", "eeActuationECU"]
    assert link_map["eeDirectCANFDLink"]["mtu"] == 72
    assert link_map["eeActuationZoneCANFDBus"]["mtu"] == 72
    assert set(topo["routes"]) == {"zoneControllerRoute", "directLinkRoute"}
    assert "eeActuationZoneController" not in topo["routes"]["directLinkRoute"]
    assert "eeOtherZoneController" not in topo["routes"]["zoneControllerRoute"]
    assert "eeOtherZoneController" not in topo["routes"]["directLinkRoute"]


def test_vxedge_manifests_define_all_container_four_node_vehicle_with_net_admin_gate() -> None:
    rendered = PROJECTOR.render_runtime_artifacts(REPO_ROOT)
    vehicle = yaml.safe_load(rendered["config/vxedge/vehicle.yaml"])
    parts = yaml.safe_load(rendered["config/vxedge/parts.yaml"])
    assert vehicle["kind"] == "vehicle"
    assert vehicle["id"] == "de4sdv-ee-inc-001"
    assert vehicle["class"] == "road"
    assert vehicle["subtype"] == "car"
    assert parts["kind"] == "baseline"
    assert parts["id"] == "bl-de4sdv-ee-inc-001"
    assert isinstance(vehicle["devices"], dict) and len(vehicle["devices"]) == 4
    assert all(d["backend"] == "container" for d in vehicle["devices"].values())
    assert set(vehicle["devices"]) == {"central-hpc", "zone-actuation", "zone-other", "actuation-ecu"}
    assert vehicle["devices"]["central-hpc"]["role"] == "hpc"
    assert vehicle["devices"]["zone-actuation"]["role"] == "zone-controller"
    assert vehicle["devices"]["zone-other"]["role"] == "zone-controller"
    assert vehicle["devices"]["actuation-ecu"]["role"] == "ecu"
    assert set(vehicle["functions"]) == {f"fn-{dev}" for dev in vehicle["devices"]}
    for fn_id, fn_spec in vehicle["functions"].items():
        assert fn_spec["deployed_on"] in vehicle["devices"], fn_id
    targeted: set[str] = set()
    for part in parts["parts"]:
        assert part["ref"].startswith("localhost/de4sdv/")
        assert part["run"]["cap_add"] == ["NET_ADMIN"]
        for tid in part["target_ids"]:
            assert tid in vehicle["functions"], tid
            targeted.add(tid)
    assert targeted == set(vehicle["functions"])


def test_mw_com_configs_match_inc_driving_002_service_7411_with_distinct_app_ids() -> None:
    rendered = PROJECTOR.render_runtime_artifacts(REPO_ROOT)
    rep = json.loads(rendered["config/mw_com_config_replayer.json"])
    sub = json.loads(rendered["config/mw_com_config_central_net.json"])
    assert rep["global"]["applicationID"] != sub["global"]["applicationID"]
    for cfg in (rep, sub):
        assert cfg["serviceTypes"][0]["bindings"][0]["serviceId"] == 7411
        assert cfg["serviceInstances"][0]["instanceSpecifier"] == "de4sdv/driver_assistance/driving_command"


def test_hosts_env_keeps_strict_placeholder_defaults() -> None:
    text = (BENCH_ROOT / "runner" / "hosts.env").read_text(encoding="utf-8")
    for token in ("bench-ee-host", "bench-project", "bench-zone", "bench-gcloud-config"):
        assert token in text
    assert "de4sdv-ee-vm" not in text
    assert "europe-west" not in text


def test_s1_stream_extractor_preserves_negative_zero_and_verifies_crc32_and_sha256(
    tmp_path: Path,
) -> None:
    # Build a synthetic S1 JSONL including IEEE 754 -0.0 printed as "-0" (exact S1 seq=1 vector).
    raw20_1 = struct.pack("<ffdI", 1.4972531795501709, -0.0, 1515.9394812742321, 1)
    crc1 = zlib.crc32(raw20_1) & 0xFFFFFFFF
    assert crc1 == 3240432682

    raw20_2 = struct.pack("<ffdI", -0.459, -1.25, 1516.0394812757222, 2)
    crc2 = zlib.crc32(raw20_2) & 0xFFFFFFFF

    jsonl = tmp_path / "actuationAdapter.jsonl"
    lines = [
        '{"event":"start","data":{}}',
        (
            '{"event":"in.driving_command","data":{"seq":1,"verdict":"accepted",'
            '"acceleration":1.4972531795501709,"steeringAngle":-0,'
            f'"issueTime_sim_s":1515.9394812742321,"checkValue":{crc1}'
            "}}"
        ),
        (
            '{"event":"in.driving_command","data":{"seq":99,"verdict":"rejected",'
            '"acceleration":0.0,"steeringAngle":0.0,"issueTime_sim_s":1516.0,"checkValue":0}}'
        ),
        (
            '{"event":"in.driving_command","data":{"seq":2,"verdict":"accepted",'
            '"acceleration":-0.459,"steeringAngle":-1.25,'
            f'"issueTime_sim_s":1516.0394812757222,"checkValue":{crc2}'
            "}}"
        ),
    ]
    jsonl.write_text("\n".join(lines) + "\n", encoding="utf-8")
    expected_sha = hashlib.sha256(jsonl.read_bytes()).hexdigest()

    out_bin = tmp_path / "cmds.bin"
    meta = write_binary_stream(jsonl, out_bin, expected_sha256=expected_sha)
    assert meta.record_count == 2
    assert meta.first_seq == 1 and meta.last_seq == 2
    assert len(out_bin.read_bytes()) == 2 * RECORD_SIZE

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        extract_s1_commands_from_jsonl(jsonl, expected_sha256="0" * 64)

    bad_jsonl = tmp_path / "bad.jsonl"
    bad_jsonl.write_text(
        lines[1].replace(str(crc1), str(crc1 ^ 1)) + "\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="CRC32 mismatch"):
        extract_s1_commands_from_jsonl(bad_jsonl)


def test_sysml_projection_verifies_zero_committed_yaml_or_json_and_materializes_on_demand(
    tmp_path: Path,
) -> None:
    proc = subprocess.run(
        [sys.executable, str(GENERATOR), "--verify"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"SysML projection verify failed:\n{proc.stdout}\n{proc.stderr}"
    assert "0 committed YAML/JSON copies" in proc.stdout
    assert PROJECTOR.find_forbidden_committed_artifacts(REPO_ROOT) == []

    out_dir = tmp_path / "ephemeral_session" / "generated"
    mat = subprocess.run(
        [sys.executable, str(GENERATOR), "--out-dir", str(out_dir)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert mat.returncode == 0, f"Materialize failed:\n{mat.stdout}\n{mat.stderr}"
    for rel in PROJECTOR.RUNTIME_ARTIFACT_KEYS:
        assert (out_dir / rel).is_file(), rel


def test_sysml_projector_fails_closed_on_stray_yaml_in_bench_or_unknown_sys1_node(
    tmp_path: Path,
) -> None:
    # Build a minimal temporary repo copy with the 7 authoritative source files.
    ee_rel = Path("textual-notation-of-model/packages/features/ee")
    (tmp_path / ee_rel).mkdir(parents=True)
    for name in (
        "ee_architecture_framing.sysml",
        "ee_architecture_needs_requirements.sysml",
        "ee_architecture_physical_ee_realization.sysml",
        "ee_architecture_variability_configuration.sysml",
        "ee_architecture_verification_evidence.sysml",
    ):
        shutil.copy2(REPO_ROOT / ee_rel / name, tmp_path / ee_rel / name)

    hdr_rel = Path("implementation/ee-architecture-bench/contracts/include/de4sdv/ee_bench/driving_command.h")
    (tmp_path / hdr_rel.parent).mkdir(parents=True)
    shutil.copy2(REPO_ROOT / hdr_rel, tmp_path / hdr_rel)

    gen_rel = Path("scripts/generate_ee_bench_artifacts.py")
    (tmp_path / gen_rel.parent).mkdir(parents=True)
    shutil.copy2(REPO_ROOT / gen_rel, tmp_path / gen_rel)

    # Clean repo copy (even with retained Phase 10b evidence JSON under evidence/) passes --verify.
    ev_sample = tmp_path / "implementation/ee-architecture-bench/evidence/sample/verdicts.json"
    ev_sample.parent.mkdir(parents=True)
    ev_sample.write_text('{"verdict": "pass"}\n', encoding="utf-8")
    assert subprocess.run(
        [sys.executable, str(GENERATOR), "--verify", "--repo-root", str(tmp_path)],
        capture_output=True,
        text=True,
    ).returncode == 0

    # 1) Refuses --out-dir targeting inside implementation/ee-architecture-bench/.
    refused = subprocess.run(
        [
            sys.executable,
            str(GENERATOR),
            "--out-dir",
            str(tmp_path / "implementation/ee-architecture-bench/config"),
            "--repo-root",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
    )
    assert refused.returncode != 0
    assert "Refusing to materialize" in refused.stderr

    # 2) Any stray YAML/JSON placed under implementation/ee-architecture-bench/ MUST fail --verify!
    stray = tmp_path / "implementation/ee-architecture-bench/config/vxedge/vehicle.yaml"
    stray.parent.mkdir(parents=True)
    stray.write_text("kind: vehicle\n", encoding="utf-8")
    drifted = subprocess.run(
        [sys.executable, str(GENERATOR), "--verify", "--repo-root", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert drifted.returncode != 0
    assert "vehicle.yaml" in drifted.stderr
    stray.unlink()

    # 3) Unknown System 1 node ref in SysML MUST fail closed during extraction.
    ev_path = tmp_path / ee_rel / "ee_architecture_verification_evidence.sysml"
    ev_path.write_text(
        ev_path.read_text(encoding="utf-8").replace(
            "eeVehicleNetworkPhysicalSystem.eeCentralComputer",
            "eeVehicleNetworkPhysicalSystem.eeUnknownGhostNode",
        ),
        encoding="utf-8",
    )
    broken = subprocess.run(
        [sys.executable, str(GENERATOR), "--verify", "--repo-root", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert broken.returncode != 0
    assert "eeUnknownGhostNode" in broken.stderr

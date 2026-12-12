"""Verify pure-SysML projection, zero committed YAML/JSON, and INC-EE-002 contracts."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from evaluators.verdict_schema import (
    CASE_REQUIREMENTS,
    CONFIGURATION_IDENTITY,
    INCREMENT_ID,
    REPO_ROOT,
    VERDICT_MAP,
    EETimedClockTestCondition,
    EETimedTrafficShapingMode,
    EETimedVehicleNetworkEvidenceOutcome,
    EETimedVehicleNetworkRouteIdentity,
    EETimedVehicleNetworkScenarioIdentity,
    load_sysml_projector,
    map_outcome_to_verdict,
)

BENCH_ROOT = Path(__file__).resolve().parents[1]
PROJECTOR = load_sysml_projector(REPO_ROOT)


def test_sysml_projection_verify_passes_and_zero_committed_yaml_json() -> None:
    assert PROJECTOR.find_forbidden_committed_artifacts(REPO_ROOT) == []
    digests = PROJECTOR.verify_sysml_projection(REPO_ROOT)
    assert set(digests) == set(PROJECTOR.RUNTIME_ARTIFACT_KEYS)
    assert len(digests) == 6
    for digest in digests.values():
        assert len(digest) == 64


def test_cli_verify_and_ephemeral_out_dir_materialization(tmp_path: Path) -> None:
    script = REPO_ROOT / "scripts" / "generate_ee_timed_bench_artifacts.py"
    v_res = subprocess.run([sys.executable, str(script), "--verify"], capture_output=True, text=True)
    assert v_res.returncode == 0, v_res.stderr

    out_dir = tmp_path / "ephemeral_gen"
    m_res = subprocess.run(
        [sys.executable, str(script), "--out-dir", str(out_dir)],
        capture_output=True,
        text=True,
    )
    assert m_res.returncode == 0, m_res.stderr

    for rel in PROJECTOR.RUNTIME_ARTIFACT_KEYS:
        assert (out_dir / rel).is_file(), f"Missing materialized file: {rel}"

    vehicle = yaml.safe_load((out_dir / "config/vxedge/vehicle.yaml").read_text(encoding="utf-8"))
    parts = yaml.safe_load((out_dir / "config/vxedge/parts.yaml").read_text(encoding="utf-8"))
    topo = json.loads((out_dir / "config/topology.json").read_text(encoding="utf-8"))
    cat = json.loads((out_dir / "evaluators/ee_timed_case_catalogue.json").read_text(encoding="utf-8"))

    assert vehicle["kind"] == "vehicle"
    assert vehicle["id"] == "de4sdv-ee-inc-002"
    assert vehicle["class"] == "road"
    assert vehicle["subtype"] == "car"
    assert "zones" in vehicle and "links" in vehicle
    assert parts["kind"] == "baseline"
    assert parts["id"] == "bl-de4sdv-ee-inc-002"
    assert all("ref" in p and "run" in p and "cap_add" in p["run"] for p in parts["parts"])
    assert len(vehicle["devices"]) == 4
    assert len(vehicle["functions"]) == 4
    assert len(topo["nodes"]) == 4
    assert len(topo["links"]) == 4
    assert topo["clockSyncProfile"]["commandCanFrameId"] == 291  # 0x123u
    assert topo["clockSyncProfile"]["canSyncFrameId"] == 128      # 0x080u
    assert topo["clockSyncProfile"]["canFollowUpFrameId"] == 129  # 0x081u
    assert topo["campaignSchedule"]["totalJudgedRuns"] == 24
    assert len(topo["configurationRoles"]) == 12
    assert {
        "partName": "platformSoftwareConfigRole",
        "roleName": "sysml_platform_software",
        "repoPath": "textual-notation-of-model/packages/shared-assets/platform-software/platform_physical_software_realization.sysml",
    } in topo["configurationRoles"]
    assert any(
        r["repoPath"] == "textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml"
        for r in topo["configurationRoles"]
    )
    assert len(cat["cases"]) == 13


def test_refuses_materializing_inside_bench_directory() -> None:
    with pytest.raises(PROJECTOR.GenerationError):
        PROJECTOR.write_runtime_artifacts(BENCH_ROOT / "forbidden_out", REPO_ROOT)


def test_verdict_schema_bindings_match_sysml() -> None:
    assert INCREMENT_ID == "ee-vehicle-network"
    assert CONFIGURATION_IDENTITY == "EE-CONFIG-002"
    assert len(CASE_REQUIREMENTS) == 13
    for idx in range(11, 24):
        assert CASE_REQUIREMENTS[f"VC-EE-{idx:03d}"] == f"REQ-EE-{idx:03d}"

    assert [r.value for r in EETimedVehicleNetworkRouteIdentity] == [
        "zoneControllerRoute",
        "directLinkRoute",
    ]
    assert len(list(EETimedVehicleNetworkScenarioIdentity)) == 5
    assert [m.value for m in EETimedTrafficShapingMode] == [
        "shapedStrictPriority",
        "unshapedBaseline",
    ]
    assert len(list(EETimedClockTestCondition)) == 3
    assert set(VERDICT_MAP.values()) == {"pass", "fail", "inconclusive", "error"}
    assert map_outcome_to_verdict(EETimedVehicleNetworkEvidenceOutcome.PASS_BOUNDED_VERIFICATION) == "pass"
    assert map_outcome_to_verdict(EETimedVehicleNetworkEvidenceOutcome.FAIL_OBSERVED_BEHAVIOR) == "fail"
    assert map_outcome_to_verdict(EETimedVehicleNetworkEvidenceOutcome.INCONCLUSIVE_MISSING_EVIDENCE) == "inconclusive"
    assert map_outcome_to_verdict(EETimedVehicleNetworkEvidenceOutcome.ERROR_EVIDENCE) == "error"


def test_no_duplicated_driving_command_header_under_timed_bench() -> None:
    dups = list(BENCH_ROOT.rglob("driving_command.h"))
    assert dups == [], f"driving_command.h must be reused from INC-EE-001, not copied: {dups}"

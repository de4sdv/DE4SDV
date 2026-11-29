"""Positive and fault-injected negative tests for all 10 evaluators VC-EE-001..VC-EE-010."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from evaluators.evaluate_ee_cases import (
    REQUIRED_CONFIG_KEYS,
    REQUIRED_RUNTIME_PROJECTION_KEYS,
    TOPOLOGY_MODEL_KEY,
    evaluate_all_cases,
    evaluate_vc_ee_001,
    evaluate_vc_ee_002,
    evaluate_vc_ee_003,
    evaluate_vc_ee_004,
    evaluate_vc_ee_005,
    evaluate_vc_ee_006,
    evaluate_vc_ee_007,
    evaluate_vc_ee_008,
    evaluate_vc_ee_009,
    evaluate_vc_ee_010,
)
from evaluators.verdict_schema import (
    EEVehicleNetworkEvidenceOutcome as Outcome,
    REPO_ROOT,
    load_sysml_projector,
    map_outcome_to_verdict,
)
from runner.fault_schedule import build_canonical_campaign

_PROJECTOR = load_sysml_projector(REPO_ROOT)


def _good_topology() -> dict[str, Any]:
    return _PROJECTOR.build_topology_dict(REPO_ROOT)


def _good_inspection() -> dict[str, Any]:
    return {
        "configurationIdentity": "EE-CONFIG-001",
        "receiptSha256": "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7",
        "modelRevision": "86f977e4",
        "inspectorIdentity": "independent-reviewer",
        "runConfigsMatchTopology": True,
        "noDetectionPartRecomputationInTransit": True,
    }


def _make_nominal_run(
    run_id: str,
    route: str,
    scenario: str,
    *,
    fault_kind: str = "none",
    target_link: str = "none",
) -> dict[str, Any]:
    score_in = []
    act_in = []
    outputs = []
    for seq in range(1, 6):
        issue_s = 10.0 + (seq - 1) * 0.1
        take_s = issue_s + 0.010
        arr_s = take_s + 0.015
        acc = -0.2 * seq
        steer = 1.5 * seq
        raw = f"{seq:048x}"
        score_in.append(
            {
                "seq": seq,
                "source": "eclipseSCORE",
                "issueSimS": issue_s,
                "takeSimS": take_s,
                "rawHex": raw,
                "checkValue": 100 + seq,
                "crcOk": True,
            }
        )
        act_in.append(
            {
                "seq": seq,
                "arrivalSimS": arr_s,
                "rawHex": raw,
                "valid": True,
                "acceleration": acc,
                "steeringAngle": steer,
                "crcOk": True,
            }
        )
        outputs.append(
            {
                "mode": "valid_command",
                "seq": seq,
                "simS": arr_s,
                "acceleration": acc,
                "steeringAngle": steer,
            }
        )

    if route == "zoneControllerRoute":
        hops = {
            "eeCentralComputer": 5,
            "eeEthernetBackbone": 5,
            "eeActuationZoneController": 5,
            "eeActuationZoneCANFDBus": 5,
            "eeActuationECU": 5,
            "eeDirectCANFDLink": 0,
        }
    else:
        hops = {
            "eeCentralComputer": 5,
            "eeEthernetBackbone": 0,
            "eeActuationZoneController": 0,
            "eeActuationZoneCANFDBus": 0,
            "eeDirectCANFDLink": 5,
            "eeActuationECU": 5,
        }

    cfg_digests = {k: "a" * 64 for k in REQUIRED_CONFIG_KEYS}
    gen_digests = {k: "b" * 64 for k in REQUIRED_RUNTIME_PROJECTION_KEYS}
    return {
        "runIdentity": run_id,
        "route": route,
        "scenario": scenario,
        "faultKind": fault_kind,
        "targetLink": target_link,
        "judged": True,
        "networkIdentityRecord": {
            "recordedSimS": 9.95,
            "route": route,
            "commitSha": "86f977e4",
            "gitDiffSha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "startupReadbackNodes": ["eeActuationZoneController", "eeActuationECU"],
            "zoneConfigPrefix": cfg_digests[TOPOLOGY_MODEL_KEY][:16],
            "actuationConfigPrefix": cfg_digests[TOPOLOGY_MODEL_KEY][:16],
            "configDigests": cfg_digests,
            "generatedRuntimeDigests": gen_digests,
            "externalSettings": {"route": route, "commandCount": 5},
            "reproducedByIndependentEngineer": True,
            "reproducedHashesMatch": True,
        },
        "observations": {
            "runStartSimS": 10.0,
            "runEndSimS": 10.50,
            "scoreIngress": score_in,
            "actuationIngress": act_in,
            "actuationOutputs": outputs,
            "preFirstValidOutputCount": 0,
            "faultAffectedSeqs": [],
            "elementForwards": hops,
            "otherZoneMonitor": {"livenessSeen": 1, "actuationFrames": 0},
        },
    }


def _make_fault_stop_run(
    *,
    run_id: str = "zone_backbone_fault_corruption_sc003",
    route: str = "zoneControllerRoute",
    scenario: str = "commandFaultOnRoute",
    fault_kind: str = "corruption",
    target_link: str = "eeEthernetBackbone",
) -> dict[str, Any]:
    run = _make_nominal_run(run_id, route, scenario, fault_kind=fault_kind, target_link=target_link)
    if fault_kind == "repetition":
        run["observations"]["faultAffectedSeqs"] = [2]
        dup = copy.deepcopy(run["observations"]["actuationIngress"][1])
        dup["valid"] = False
        dup["arrivalSimS"] += 0.005
        run["observations"]["actuationIngress"].insert(2, dup)
    elif fault_kind == "link_down":
        run["observations"]["faultAffectedSeqs"] = [2, 3, 4, 5]
        run["observations"]["actuationIngress"] = run["observations"]["actuationIngress"][:1]
        run["observations"]["actuationOutputs"] = [
            run["observations"]["actuationOutputs"][0],
            {
                "mode": "stop_response",
                "seq": 1,
                "simS": 10.230,
                "acceleration": -4.0,
                "steeringAngle": 1.5,
            },
        ]
    else:
        run["observations"]["faultAffectedSeqs"] = [2]
        if fault_kind == "loss":
            run["observations"]["actuationIngress"].pop(1)
            for rx in run["observations"]["actuationIngress"][1:]:
                rx["valid"] = False
        else:
            if fault_kind == "corruption":
                run["observations"]["actuationIngress"][1]["rawHex"] = "f" * 48
                run["observations"]["actuationIngress"][1]["crcOk"] = False
            for rx in run["observations"]["actuationIngress"][1:]:
                rx["valid"] = False
        run["observations"]["actuationOutputs"] = [
            run["observations"]["actuationOutputs"][0],
            {
                "mode": "stop_response",
                "seq": 1,
                "simS": 10.230,
                "acceleration": -4.0,
                "steeringAngle": 1.5,
            },
        ]

    zone_in_crc = not (target_link == "eeEthernetBackbone" and fault_kind == "corruption")
    traces = [
        {
            "element": "eeCentralComputer",
            "seq": 2,
            "inDetectionParts": {"issueSimS": 10.1, "seq": 2, "checkValue": 102, "crcOk": True},
            "outDetectionParts": {"issueSimS": 10.1, "seq": 2, "checkValue": 102, "crcOk": True},
        }
    ]
    if route == "zoneControllerRoute":
        traces.append(
            {
                "element": "eeActuationZoneController",
                "seq": 2,
                "inDetectionParts": {"issueSimS": 10.1, "seq": 2, "checkValue": 102, "crcOk": zone_in_crc},
                "outDetectionParts": {"issueSimS": 10.1, "seq": 2, "checkValue": 102, "crcOk": zone_in_crc},
            }
        )
    run["observations"]["transitDetectionParts"] = traces
    return run


def _make_full_17_run_set() -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for spec in build_canonical_campaign(command_count=50, inject_after_seq=10):
        if spec.fault_kind == "none":
            runs.append(_make_nominal_run(spec.run_id, spec.route, spec.scenario_enum))
        else:
            runs.append(
                _make_fault_stop_run(
                    run_id=spec.run_id,
                    route=spec.route,
                    scenario=spec.scenario_enum,
                    fault_kind=spec.fault_kind,
                    target_link=spec.target_link,
                )
            )
    return runs


def test_outcome_to_verdict_map_is_total_and_exact() -> None:
    assert map_outcome_to_verdict(Outcome.PASS_BOUNDED_VERIFICATION) == "pass"
    assert map_outcome_to_verdict(Outcome.PASS_BOUNDED_VALIDATION) == "pass"
    assert map_outcome_to_verdict(Outcome.FAIL_OBSERVED_BEHAVIOR) == "fail"
    assert map_outcome_to_verdict(Outcome.ERROR_EVIDENCE) == "error"
    assert map_outcome_to_verdict(Outcome.INCONCLUSIVE_MISSING_EVIDENCE) == "inconclusive"
    assert map_outcome_to_verdict(Outcome.BLOCKED_TARGET_RUNTIME) == "inconclusive"


def test_all_ten_evaluators_pass_on_complete_17_run_phase5_set() -> None:
    runs = _make_full_17_run_set()
    assert len(runs) == 17
    results = evaluate_all_cases(
        inspection=_good_inspection(),
        topology=_good_topology(),
        runs=runs,
    )
    assert sorted(results) == [f"VC-EE-{i:03d}" for i in range(1, 11)]
    for cid, res in results.items():
        assert res.outcome == Outcome.PASS_BOUNDED_VERIFICATION, (cid, res.reasons)
        assert res.verdict == "pass"


def test_evaluate_all_cases_fails_closed_when_backbone_runs_missing() -> None:
    # Omitting the 5 eeEthernetBackbone runs (12-run subset) MUST fail closed to inconclusive!
    partial_12 = [r for r in _make_full_17_run_set() if r["targetLink"] != "eeEthernetBackbone"]
    assert len(partial_12) == 12
    results = evaluate_all_cases(
        inspection=_good_inspection(),
        topology=_good_topology(),
        runs=partial_12,
    )
    for cid in ("VC-EE-002", "VC-EE-003", "VC-EE-004", "VC-EE-006", "VC-EE-007", "VC-EE-008", "VC-EE-009", "VC-EE-010"):
        assert results[cid].outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE, (cid, results[cid])
        assert "incomplete Phase 5 Run set" in results[cid].reasons[0]


def test_all_ten_evaluators_fail_closed_on_missing_or_malformed_evidence() -> None:
    res = evaluate_all_cases(inspection=None, topology=None, runs=[])
    for cid, r in res.items():
        assert r.outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE, cid
        assert r.verdict == "inconclusive"

    malformed = evaluate_vc_ee_002([{"runIdentity": "bad"}])
    assert malformed.outcome == Outcome.ERROR_EVIDENCE
    assert malformed.verdict == "error"


def test_vc_ee_001_rejects_direct_link_passing_zone_controller() -> None:
    topo = _good_topology()
    for lk in topo["links"]:
        if lk["id"] == "eeDirectCANFDLink":
            lk["endpoints"] = ["eeCentralComputer", "eeActuationZoneController", "eeActuationECU"]
    r = evaluate_vc_ee_001(_good_inspection(), topo)
    assert r.outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_002_rejects_injected_command_not_from_score() -> None:
    run = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    run["observations"]["actuationIngress"].append(
        {"seq": 99, "arrivalSimS": 10.45, "rawHex": "9" * 48, "valid": True, "acceleration": 0.0, "steeringAngle": 0.0}
    )
    assert evaluate_vc_ee_002([run]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_003_rejects_dead_other_zone_monitor_and_leaked_frames() -> None:
    dead = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    dead["observations"]["otherZoneMonitor"]["livenessSeen"] = 0
    assert evaluate_vc_ee_003([dead]).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

    leaked = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    leaked["observations"]["otherZoneMonitor"]["actuationFrames"] = 1
    assert evaluate_vc_ee_003([leaked]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    wrong_hop = _make_nominal_run("direct_nom", "directLinkRoute", "directRouteNominal")
    wrong_hop["observations"]["elementForwards"]["eeActuationZoneController"] = 1
    assert evaluate_vc_ee_003([wrong_hop]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_004_rejects_mutated_payload_on_unaffected_command() -> None:
    run = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    run["observations"]["actuationIngress"][2]["rawHex"] = "c" * 48
    assert evaluate_vc_ee_004([run]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_005_rejects_over_50ms_carriage_and_unjudged_score_share() -> None:
    z = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    d = _make_nominal_run("direct_nom", "directLinkRoute", "directRouteNominal")
    z_slow = copy.deepcopy(z)
    z_slow["observations"]["actuationIngress"][0]["arrivalSimS"] = (
        z_slow["observations"]["scoreIngress"][0]["takeSimS"] + 0.051
    )
    assert evaluate_vc_ee_005([z_slow, d]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    z_bad_score = copy.deepcopy(z)
    z_bad_score["observations"]["scoreIngress"][0]["takeSimS"] = (
        z_bad_score["observations"]["scoreIngress"][0]["issueSimS"] + 0.055
    )
    assert evaluate_vc_ee_005([z_bad_score, d]).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE


def test_vc_ee_006_rejects_unapplied_valid_command() -> None:
    run = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    run["observations"]["actuationOutputs"].pop()
    assert evaluate_vc_ee_006([run]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_007_rejects_recomputed_detection_part_and_requires_corrupted_zone_passthrough() -> None:
    run = _make_fault_stop_run()
    run["observations"]["transitDetectionParts"][1]["outDetectionParts"]["checkValue"] = 777
    assert evaluate_vc_ee_007(_good_inspection(), [run]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    # If a backbone-corruption run falsely claims crcOk=True through zone controller, must fail.
    fake_clean = _make_fault_stop_run()
    fake_clean["observations"]["transitDetectionParts"][1]["inDetectionParts"]["crcOk"] = True
    fake_clean["observations"]["transitDetectionParts"][1]["outDetectionParts"]["crcOk"] = True
    assert evaluate_vc_ee_007(_good_inspection(), [fake_clean]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_008_rejects_invalid_command_or_pre_first_output() -> None:
    run = _make_fault_stop_run()
    run["observations"]["actuationOutputs"].insert(
        1, {"mode": "valid_command", "seq": 2, "simS": 10.125, "acceleration": 0.0, "steeringAngle": 0.0}
    )
    assert evaluate_vc_ee_008([run]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    pre = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    pre["observations"]["preFirstValidOutputCount"] = 1
    assert evaluate_vc_ee_008([pre]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("simS", 10.220),
        ("simS", 10.330),
        ("acceleration", -3.5),
        ("steeringAngle", 0.0),
    ],
)
def test_vc_ee_009_rejects_bad_stop_timing_deceleration_or_steering(field: str, value: float) -> None:
    run = _make_fault_stop_run()
    run["observations"]["actuationOutputs"][1][field] = value
    assert evaluate_vc_ee_009([run]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_009_rejects_command_applied_after_200ms_or_spurious_stop() -> None:
    run = _make_fault_stop_run()
    run["observations"]["actuationOutputs"].append(
        {"mode": "valid_command", "seq": 5, "simS": 10.425, "acceleration": 0.0, "steeringAngle": 0.0}
    )
    assert evaluate_vc_ee_009([run]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    spurious = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    spurious["observations"]["actuationOutputs"].append(
        {"mode": "stop_response", "seq": 5, "simS": 10.48, "acceleration": -4.0, "steeringAngle": 7.5}
    )
    assert evaluate_vc_ee_009([spurious]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_010_rejects_late_identity_wrong_route_missing_node_config_or_diff() -> None:
    late = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    late["networkIdentityRecord"]["recordedSimS"] = 10.05
    assert evaluate_vc_ee_010([late]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    wrong_route = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    wrong_route["networkIdentityRecord"]["route"] = "directLinkRoute"
    assert evaluate_vc_ee_010([wrong_route]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    missing_node = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    missing_node["networkIdentityRecord"]["startupReadbackNodes"] = ["eeActuationZoneController"]
    assert evaluate_vc_ee_010([missing_node]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    missing_hdr = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    del missing_hdr["networkIdentityRecord"]["configDigests"][
        "implementation/ee-architecture-bench/contracts/include/de4sdv/ee_bench/driving_command.h"
    ]
    assert evaluate_vc_ee_010([missing_hdr]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    missing_gen = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    del missing_gen["networkIdentityRecord"]["generatedRuntimeDigests"]["config/vxedge/vehicle.yaml"]
    assert evaluate_vc_ee_010([missing_gen]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    bad_cfg_prefix = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    bad_cfg_prefix["networkIdentityRecord"]["zoneConfigPrefix"] = "0000000000000000"
    assert evaluate_vc_ee_010([bad_cfg_prefix]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    missing_diff = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    del missing_diff["networkIdentityRecord"]["gitDiffSha256"]
    assert evaluate_vc_ee_010([missing_diff]).outcome == Outcome.FAIL_OBSERVED_BEHAVIOR

    unrepro = _make_nominal_run("zone_nom", "zoneControllerRoute", "zoneRouteNominal")
    unrepro["networkIdentityRecord"]["reproducedByIndependentEngineer"] = False
    assert evaluate_vc_ee_010([unrepro]).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

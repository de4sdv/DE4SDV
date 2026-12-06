"""Comprehensive passing + targeted fail + hostile-input mutation tests for VC-EE-011..023."""

from __future__ import annotations

import copy
from typing import Any

import pytest

from evaluators.evaluate_ee_timed_cases import (
    ALL_TRANSIT_ELEMENTS,
    REMOTE_COMPUTE_NODES,
    REQUIRED_CONFIG_KEYS,
    REQUIRED_RUNTIME_PROJECTION_KEYS,
    compute_command_crc32,
    evaluate_all_cases,
    evaluate_vc_ee_011,
    evaluate_vc_ee_012,
    evaluate_vc_ee_013,
    evaluate_vc_ee_014,
    evaluate_vc_ee_015,
    evaluate_vc_ee_016,
    evaluate_vc_ee_017,
    evaluate_vc_ee_018,
    evaluate_vc_ee_019,
    evaluate_vc_ee_020,
    evaluate_vc_ee_021,
    evaluate_vc_ee_022,
    evaluate_vc_ee_023,
    nearest_rank_percentile,
)
from evaluators.verdict_schema import (
    EETimedVehicleNetworkEvidenceOutcome as Outcome,
    REPO_ROOT,
    load_sysml_projector,
)
from runner.campaign_schedule import (
    CLOCK_MINUS_150,
    CLOCK_PLUS_150,
    CLOCK_SYNC,
    SHAPED,
    TimedCampaignRunSpec,
    build_canonical_timed_campaign,
)
from runner.shaping_control import describe_runtime_shaping_settings, load_shaping_parameters

PROJECTOR = load_sysml_projector(REPO_ROOT)
TOPOLOGY = PROJECTOR.build_topology_dict(REPO_ROOT)
SHAPING_PARAMS = load_shaping_parameters(REPO_ROOT)


def _valid_topology_inspection() -> dict[str, Any]:
    return {
        "inspectedRealization": "DE4SDV_EENetworkTimingPhysicalEERealization + PhysicalSoftwareRealization",
        "inspectorIdentity": "independent-vv-auditor",
        "phase8TopologyVerified": True,
        "bothRoutesPresent": True,
        "shapingElementsPresent": True,
        "clockSyncElementsOnAllFourNodes": True,
        "separatedFromSystem2ClockControls": True,
        "allRunConfigurationsInspected": True,
        "configurationMismatchFound": False,
    }


def _valid_transit_inspection() -> dict[str, Any]:
    return {
        "transitCodeAnalyzed": True,
        "phase8RealizationAnalyzed": True,
        "recomputationFound": False,
        "inspectedTransitElements": sorted(ALL_TRANSIT_ELEMENTS),
    }


def _build_synthetic_run(spec: TimedCampaignRunSpec) -> dict[str, Any]:
    """Synthesize a clean, physically consistent judged run record matching ``spec``."""
    cfg_digests = {k: f"{i:064x}" for i, k in enumerate(sorted(REQUIRED_CONFIG_KEYS), start=1)}
    gen_digests = {k: f"{i + 100:064x}" for i, k in enumerate(sorted(REQUIRED_RUNTIME_PROJECTION_KEYS), start=1)}
    bin_digests = {"ee_timed_central_net": "a" * 64, "ee_timed_actuation_ecu": "b" * 64}

    score_in: list[dict[str, Any]] = []
    act_in: list[dict[str, Any]] = []
    outputs: list[dict[str, Any]] = []
    elem_fwds: list[dict[str, Any]] = []
    transit: list[dict[str, Any]] = []

    is_zone = spec.route == "zoneControllerRoute"
    n = spec.command_count
    t0 = 1.0
    trig = spec.inject_after_seq

    if spec.fault_kind == "none":
        fault_affected: list[int] = []
    elif spec.fault_kind == "link_down":
        fault_affected = list(range(trig, n + 1))
    else:
        fault_affected = [trig]

    last_valid_mono = t0
    last_valid_steer = 0.0
    stop_latched = False
    ref_seq = 0

    for seq in range(1, n + 1):
        issue_s = round(t0 + (seq - 1) * 0.1, 6)
        take_s = round(issue_s + 0.002, 6)
        steer = round(1.0 + 0.01 * seq, 4)
        accel = -0.5
        crc = compute_command_crc32(acceleration=accel, steering_angle=steer, issue_sim_s=issue_s, seq=seq)
        score_in.append(
            {
                "seq": seq,
                "source": "eclipse_score",
                "issueSimS": issue_s,
                "takeSimS": take_s,
                "steeringAngle": steer,
                "acceleration": accel,
                "checkValue": crc,
            }
        )
        for hop in spec.active_hops:
            elem_fwds.append({"element": hop, "seq": seq, "checkValue": crc})

        # Simulate wire carriage + fault
        if spec.fault_kind == "link_down" and seq >= trig:
            if not stop_latched and (issue_s + 0.250 - last_valid_mono) * 1000.0 > 200.0:
                stop_latched = True
                outputs.append(
                    {
                        "mode": "stop_response",
                        "seq": ref_seq,
                        "appliedSimS": round(last_valid_mono + 0.210, 6),
                        "acceleration": -4.0,
                        "steeringAngle": last_valid_steer,
                    }
                )
            continue

        if spec.fault_kind == "loss" and seq == trig:
            continue

        base_delay_ms = 2.0 + (seq % 3) * 0.4
        if spec.shaping_mode == "unshapedBaseline":
            base_delay_ms = 35.0 + (seq % 10) * 3.0  # unshaped FIFO queuing

        if spec.fault_kind == "delay_300ms" and seq == trig:
            carriage_ms = 302.0
            affected_flag = True
        elif spec.fault_kind == "delay_300ms" and seq > trig and seq <= trig + 3:
            carriage_ms = max(2.0, 302.0 - (seq - trig) * 95.0)
            affected_flag = False
        else:
            carriage_ms = base_delay_ms
            affected_flag = False

        arr_mono_s = round(take_s + carriage_ms / 1000.0, 6)
        clock_offset_s = 0.0005
        if spec.clock_condition == CLOCK_PLUS_150 and seq > trig:
            clock_offset_s = +0.150
        elif spec.clock_condition == CLOCK_MINUS_150 and seq > trig:
            clock_offset_s = -0.150
        arr_local_s = round(arr_mono_s + clock_offset_s, 6)

        arr_steer = steer
        arr_crc = crc
        corrupted_flag = False
        if spec.fault_kind == "corruption" and seq == trig:
            arr_steer = steer + 5.0  # payload mutated, checkValue NOT recomputed
            corrupted_flag = True
            affected_flag = True

        # Transit trace (includes bad-CRC passthrough for backbone corruption!)
        if spec.fault_kind == "corruption" and spec.target_link == "eeTimedEthernetBackbone" and seq == trig:
            in_crc_ok = False
            out_crc_ok = False
        else:
            in_crc_ok = True
            out_crc_ok = True
        transit.append(
            {
                "element": "eeTimedActuationZoneController" if is_zone else "eeTimedCentralComputer",
                "seq": seq,
                "inDetectionParts": {
                    "issueSimS": issue_s,
                    "seq": seq,
                    "checkValue": arr_crc,
                    "crcOk": in_crc_ok,
                },
                "outDetectionParts": {
                    "issueSimS": issue_s,
                    "seq": seq,
                    "checkValue": arr_crc,
                    "crcOk": out_crc_ok,
                },
            }
        )

        # Deliver frame(s) to actuationIngress
        deliveries = [(arr_steer, arr_crc, arr_local_s, arr_mono_s, carriage_ms, affected_flag, corrupted_flag)]
        if spec.fault_kind == "repetition" and seq == trig:
            deliveries.append(
                (steer, crc, round(arr_local_s + 0.001, 6), round(arr_mono_s + 0.001, 6), carriage_ms + 1.0, True, False)
            )

        for d_steer, d_crc, d_loc, d_mono, d_ms, d_aff, d_corr in deliveries:
            rec: dict[str, Any] = {
                "seq": seq,
                "steeringAngle": d_steer,
                "acceleration": accel,
                "issueSimS": issue_s,
                "checkValue": d_crc,
                "arrivalLocalClockSimS": d_loc,
                "arrivalMonoSimS": d_mono,
                "fromZoneBus": is_zone,
                "carriageDelayMs": round(d_ms, 4),
                "affectedByFault": d_aff,
            }
            if d_corr:
                rec["corruptedFromScore"] = True
            act_in.append(rec)

            # Actuation ECU state machine (exact REQ-EE-019/021/022)
            if not stop_latched and (d_mono - last_valid_mono) * 1000.0 > 200.0 + 1e-6:
                stop_latched = True
                outputs.append(
                    {
                        "mode": "stop_response",
                        "seq": ref_seq,
                        "appliedSimS": round(last_valid_mono + 0.210, 6),
                        "acceleration": -4.0,
                        "steeringAngle": last_valid_steer,
                    }
                )
            if stop_latched:
                continue
            crc_ok = compute_command_crc32(
                acceleration=accel, steering_angle=d_steer, issue_sim_s=issue_s, seq=seq
            ) == d_crc
            if not crc_ok:
                continue
            if seq <= ref_seq:
                continue
            prev_ref = ref_seq
            ref_seq = seq
            if seq > prev_ref + 1:
                continue
            age_ms = (d_loc - issue_s) * 1000.0
            if age_ms < -5.0 - 1e-9 or age_ms > 100.0 + 1e-9:
                continue
            last_valid_mono = d_mono
            last_valid_steer = d_steer
            outputs.append(
                {
                    "mode": "valid_command",
                    "seq": seq,
                    "appliedSimS": d_mono,
                    "acceleration": accel,
                    "steeringAngle": d_steer,
                }
            )

    run_end_s = round(t0 + (n - 1) * 0.1 + 0.100, 6)
    if not stop_latched and (run_end_s - last_valid_mono) * 1000.0 > 200.0 + 1e-6:
        stop_latched = True
        outputs.append(
            {
                "mode": "stop_response",
                "seq": ref_seq,
                "appliedSimS": round(last_valid_mono + 0.210, 6),
                "acceleration": -4.0,
                "steeringAngle": last_valid_steer,
            }
        )

    is_bb_down = spec.fault_kind == "link_down" and spec.target_link == "eeTimedEthernetBackbone"
    ext_settings = {
        **describe_runtime_shaping_settings(spec.shaping_mode, SHAPING_PARAMS),
        "clockCondition": spec.clock_condition,
        "clockOffsetMs": spec.clock_offset_ms,
        "commandCount": spec.command_count,
        "commandCadenceMs": spec.command_cadence_ms,
    }

    return {
        "runIdentity": spec.run_id,
        "route": spec.route,
        "scenario": spec.scenario,
        "shapingMode": spec.shaping_mode,
        "clockCondition": spec.clock_condition,
        "faultKind": spec.fault_kind,
        "targetLink": spec.target_link,
        "pairedControlRunIdentity": spec.paired_control_run_id,
        "judged": True,
        "judgedChecks": {
            "simToWallRatio": 1.0002,
            "centralClockAnchored": True,
            "competingLoadExecutedAsConfigured": True,
        },
        "timedNetworkIdentityRecord": {
            "commitSha": "deadbeef" * 5,
            "gitDiffSha256": "0" * 64,
            "route": spec.route,
            "shapingMode": spec.shaping_mode,
            "recordedSimS": 0.850,
            "startupReadbackNodes": list(REMOTE_COMPUTE_NODES),
            "configDigests": cfg_digests,
            "generatedRuntimeDigests": gen_digests,
            "binaryDigests": bin_digests,
            "externalSettings": ext_settings,
            "reproducedByIndependentEngineer": True,
            "reproducedHashesMatch": True,
        },
        "observations": {
            "runStartSimS": t0,
            "runEndSimS": run_end_s,
            "faultAffectedSeqs": fault_affected,
            "scoreIngress": score_in,
            "actuationIngress": act_in,
            "actuationOutputs": outputs,
            "preFirstValidOutputCount": 0,
            "elementForwards": elem_fwds,
            "backgroundForwards": (
                []
                if is_bb_down
                else [{"element": hop, "entryBoundary": "competing_load_boundary"} for hop in spec.background_hops]
            ),
            "isolationMonitors": {
                "actuationZoneBgMonitorActive": True,
                "otherZoneCmdMonitorActive": True,
                "inactiveCanMonitorActive": True,
                "otherZoneUnexpectedCommands": 0,
                "inactiveCanUnexpectedCommands": 0,
                "actuationZoneUnexpectedBackground": 0,
                "directCanUnexpectedBackground": 0,
                "actuationEcuUnexpectedBackground": 0,
            },
            "backgroundTraffic": {
                "offeredBytes": 16_352_000,
                "receivedAtNonActuationBoundaryBytes": 3_000_000 if is_bb_down else 15_800_000,
            },
            "nodeClockOffsetsMs": {
                "eeTimedActuationZoneController": [0.1, -0.2, 0.3],
                "eeTimedOtherZoneController": [-0.1, 0.2, -0.3],
                "eeTimedActuationECU": [0.4, -0.4, 0.5],
            },
            "transitDetectionParts": transit,
        },
    }


def _build_passing_24_run_campaign() -> list[dict[str, Any]]:
    specs = build_canonical_timed_campaign(repo_root=REPO_ROOT)
    return [_build_synthetic_run(s) for s in specs]


def test_nearest_rank_percentile_exact() -> None:
    vals = [float(i) for i in range(1, 201)]
    assert nearest_rank_percentile(vals, 50.0) == 100.0
    assert nearest_rank_percentile(vals, 99.0) == 198.0


def test_full_24_run_passing_campaign_passes_all_13_cases() -> None:
    runs = _build_passing_24_run_campaign()
    results = evaluate_all_cases(
        topology_inspection=_valid_topology_inspection(),
        transit_inspection=_valid_transit_inspection(),
        topology=TOPOLOGY,
        runs=runs,
        require_full_run_set=True,
    )
    assert len(results) == 13
    for cid, res in results.items():
        assert res.verdict == "pass", f"{cid} failed unexpectedly: {res.outcome} {res.reasons}"
        assert res.outcome == Outcome.PASS_BOUNDED_VERIFICATION


# ─── Targeted FAIL mutations for ALL 13 verification cases (VC-EE-011..023) ───


def test_vc_ee_011_fail_mutation() -> None:
    runs = _build_passing_24_run_campaign()
    bad_insp = _valid_topology_inspection()
    bad_insp["separatedFromSystem2ClockControls"] = False
    res = evaluate_vc_ee_011(bad_insp, TOPOLOGY, runs)
    assert res.verdict == "fail" and res.outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_012_fail_mutation_foreign_command() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["actuationIngress"][5]["checkValue"] ^= 0x1234
    res = evaluate_vc_ee_012(runs)
    assert res.verdict == "fail" and res.outcome == Outcome.FAIL_OBSERVED_BEHAVIOR


def test_vc_ee_013_fail_mutation_off_path_background_and_command() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["isolationMonitors"]["actuationZoneUnexpectedBackground"] = 1
    assert evaluate_vc_ee_013(runs).verdict == "fail"

    runs2 = _build_passing_24_run_campaign()
    runs2[2]["observations"]["isolationMonitors"]["otherZoneUnexpectedCommands"] = 1
    assert evaluate_vc_ee_013(runs2).verdict == "fail"


def test_vc_ee_014_fail_mutation_mutated_unaffected_command() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["actuationIngress"][10]["steeringAngle"] += 0.5
    assert evaluate_vc_ee_014(runs).verdict == "fail"


def test_vc_ee_015_fail_mutation_below_80_percent_background() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["backgroundTraffic"]["receivedAtNonActuationBoundaryBytes"] = int(16_352_000 * 0.79)
    assert evaluate_vc_ee_015(runs).verdict == "fail"


def test_vc_ee_016_fail_mutation_carriage_delay_above_20ms() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["actuationIngress"][50]["carriageDelayMs"] = 20.1
    assert evaluate_vc_ee_016(runs).verdict == "fail"


def test_vc_ee_017_fail_mutation_spread_above_5ms_and_missing_cmd() -> None:
    runs = _build_passing_24_run_campaign()
    for i in range(195, 200):
        runs[0]["observations"]["actuationIngress"][i]["carriageDelayMs"] = 9.5
    assert evaluate_vc_ee_017(runs).verdict == "fail"

    runs2 = _build_passing_24_run_campaign()
    runs2[0]["observations"]["actuationIngress"].pop()
    assert evaluate_vc_ee_017(runs2).verdict == "fail"


def test_vc_ee_018_fail_mutation_clock_offset_above_5ms() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["nodeClockOffsetsMs"]["eeTimedActuationECU"].append(-5.05)
    assert evaluate_vc_ee_018(runs).verdict == "fail"


def test_vc_ee_019_fail_mutation_missed_and_queued_valid_command() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["actuationOutputs"].pop(10)
    assert evaluate_vc_ee_019(runs).verdict == "fail"

    runs2 = _build_passing_24_run_campaign()
    runs2[0]["observations"]["actuationOutputs"][10]["appliedSimS"] += 0.020  # 20 ms queued delay
    assert evaluate_vc_ee_019(runs2).verdict == "fail"


def test_vc_ee_020_fail_mutation_recomputation_and_wire_mutation() -> None:
    runs = _build_passing_24_run_campaign()
    bad_tr = _valid_transit_inspection()
    bad_tr["recomputationFound"] = True
    assert evaluate_vc_ee_020(bad_tr, runs).verdict == "fail"

    # Transit gateway silently repairs CRC on backbone corruption run -> MUST fail!
    bb_corr = next(r for r in runs if r["runIdentity"] == "sc012_zone_backbone_corruption")
    for tr in bb_corr["observations"]["transitDetectionParts"]:
        tr["inDetectionParts"]["crcOk"] = True
        tr["outDetectionParts"]["crcOk"] = True
    assert evaluate_vc_ee_020(_valid_transit_inspection(), runs).verdict == "fail"


def test_vc_ee_021_fail_mutation_pre_first_output_and_uncommanded_value() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["preFirstValidOutputCount"] = 1
    assert evaluate_vc_ee_021(runs).verdict == "fail"

    runs2 = _build_passing_24_run_campaign()
    runs2[0]["observations"]["actuationOutputs"][3]["steeringAngle"] += 2.0
    assert evaluate_vc_ee_021(runs2).verdict == "fail"


def test_vc_ee_022_fail_mutations_misfire_late_onset_and_post_stop_apply() -> None:
    # 1. Misfire on nominal fault-free run
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["actuationOutputs"].append(
        {"mode": "stop_response", "seq": 200, "appliedSimS": 20.95, "acceleration": -4.0, "steeringAngle": 3.0}
    )
    assert evaluate_vc_ee_022(runs).verdict == "fail"

    # 2. Onset > 300 ms on +150 ms clock offset run
    runs2 = _build_passing_24_run_campaign()
    r_plus = next(r for r in runs2 if r["runIdentity"] == "sc011_zone_plus150ms")
    stop_ev = next(o for o in r_plus["observations"]["actuationOutputs"] if o["mode"] == "stop_response")
    stop_ev["appliedSimS"] += 0.150  # pushes onset to ~360 ms
    assert evaluate_vc_ee_022(runs2).verdict == "fail"

    # 3. Late valid command applied AFTER stop response latched
    runs3 = _build_passing_24_run_campaign()
    r_down = next(r for r in runs3 if r["runIdentity"] == "sc012_zone_backbone_link_down")
    r_down["observations"]["actuationOutputs"].append(
        {"mode": "valid_command", "seq": 100, "appliedSimS": 10.0, "acceleration": 0.0, "steeringAngle": 0.0}
    )
    assert evaluate_vc_ee_022(runs3).verdict == "fail"


def test_vc_ee_023_fail_mutations_late_record_missing_node_and_bad_repro() -> None:
    runs = _build_passing_24_run_campaign()
    runs[0]["timedNetworkIdentityRecord"]["recordedSimS"] = 1.050  # after first command (1.002)
    assert evaluate_vc_ee_023(runs).verdict == "fail"

    runs2 = _build_passing_24_run_campaign()
    runs2[0]["timedNetworkIdentityRecord"]["startupReadbackNodes"].remove("eeTimedOtherZoneController")
    assert evaluate_vc_ee_023(runs2).verdict == "fail"

    runs3 = _build_passing_24_run_campaign()
    runs3[0]["timedNetworkIdentityRecord"]["reproducedHashesMatch"] = False
    assert evaluate_vc_ee_023(runs3).verdict == "fail"


# ─── Hostile INCONCLUSIVE and ERROR mutations ───


def test_hostile_inconclusive_mutations() -> None:
    # 1. Missing 1 run -> incomplete 24-run Phase 5 Run set -> inconclusive
    runs = _build_passing_24_run_campaign()
    runs.pop()
    assert evaluate_vc_ee_012(runs).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE
    assert evaluate_vc_ee_011(_valid_topology_inspection(), TOPOLOGY, runs).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

    # 2. Fewer than 200 commands -> unjudged -> inconclusive
    runs2 = _build_passing_24_run_campaign()
    runs2[0]["observations"]["scoreIngress"].pop()
    assert evaluate_vc_ee_014(runs2).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

    # 3. Unpaired SC-EE-008 / SC-EE-010 (commit differs) -> run set unjudged (inconclusive), NOT VC-EE-023 fail!
    runs3 = _build_passing_24_run_campaign()
    runs3[1]["timedNetworkIdentityRecord"]["commitSha"] = "cafebabe" * 5
    assert evaluate_vc_ee_016(runs3).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE
    assert evaluate_vc_ee_023(runs3).verdict == "pass"

    # 4. Dead isolation monitor -> inconclusive (never infer isolation from 0!)
    runs4 = _build_passing_24_run_campaign()
    runs4[0]["observations"]["isolationMonitors"]["actuationZoneBgMonitorActive"] = False
    assert evaluate_vc_ee_013(runs4).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

    # 5. Missing independent checkout reproduction -> inconclusive on VC-EE-023
    runs5 = _build_passing_24_run_campaign()
    runs5[0]["timedNetworkIdentityRecord"]["reproducedByIndependentEngineer"] = False
    assert evaluate_vc_ee_023(runs5).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

    # 6. S-CORE boundary delay > 50 ms -> unjudged -> inconclusive
    runs6 = _build_passing_24_run_campaign()
    runs6[0]["observations"]["scoreIngress"][0]["takeSimS"] += 0.060
    assert evaluate_vc_ee_012(runs6).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE


def test_hostile_error_mutations_bool_as_int_nan_and_schema() -> None:
    # 1. bool masquerading as int in offeredBytes
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["backgroundTraffic"]["offeredBytes"] = True
    assert evaluate_vc_ee_015(runs).outcome == Outcome.ERROR_EVIDENCE

    # 2. NaN in carriageDelayMs
    runs2 = _build_passing_24_run_campaign()
    runs2[0]["observations"]["actuationIngress"][0]["carriageDelayMs"] = float("nan")
    assert evaluate_vc_ee_016(runs2).outcome == Outcome.ERROR_EVIDENCE

    # 3. Non-bool in judged field
    runs3 = _build_passing_24_run_campaign()
    runs3[0]["judged"] = 1
    assert evaluate_vc_ee_012(runs3).outcome == Outcome.ERROR_EVIDENCE

    # 4. NaN in clock offset trace
    runs4 = _build_passing_24_run_campaign()
    runs4[0]["observations"]["nodeClockOffsetsMs"]["eeTimedActuationECU"][0] = float("inf")
    assert evaluate_vc_ee_018(runs4).outcome == Outcome.ERROR_EVIDENCE

    # 5. Non-bool in affectedByFault
    runs5 = _build_passing_24_run_campaign()
    runs5[0]["observations"]["actuationIngress"][0]["affectedByFault"] = "yes"
    assert evaluate_vc_ee_014(runs5).outcome == Outcome.ERROR_EVIDENCE

    # 6. Deepcopy sanity: untouched campaign still passes 13/13
    fresh = copy.deepcopy(_build_passing_24_run_campaign())
    assert all(
        r.verdict == "pass"
        for r in evaluate_all_cases(
            topology_inspection=_valid_topology_inspection(),
            transit_inspection=_valid_transit_inspection(),
            topology=TOPOLOGY,
            runs=fresh,
        ).values()
    )


def test_r8_to_r11_reviewer_loophole_regressions() -> None:
    # R8: fault-free run claiming faultAffectedSeqs=[1..200] must return errorEvidence
    runs = _build_passing_24_run_campaign()
    runs[0]["observations"]["faultAffectedSeqs"] = list(range(1, 201))
    assert evaluate_vc_ee_014(runs).outcome == Outcome.ERROR_EVIDENCE
    assert evaluate_vc_ee_016(runs).outcome == Outcome.ERROR_EVIDENCE

    # R8: VC-EE-016 fails if an unaffected command is dropped from actuationIngress
    runs2 = _build_passing_24_run_campaign()
    runs2[0]["observations"]["actuationIngress"].pop(10)
    assert evaluate_vc_ee_016(runs2).verdict == "fail"

    # R9: VC-EE-022 fails if a late command is applied in (200 ms, stop_onset] before stop latch
    runs3 = _build_passing_24_run_campaign()
    r_down = next(r for r in runs3 if r["runIdentity"] == "sc012_zone_backbone_link_down")
    stop_idx = next(i for i, o in enumerate(r_down["observations"]["actuationOutputs"]) if o["mode"] == "stop_response")
    stop_t = r_down["observations"]["actuationOutputs"][stop_idx]["appliedSimS"]
    r_down["observations"]["actuationOutputs"].insert(
        stop_idx,
        {"mode": "valid_command", "seq": 999, "appliedSimS": stop_t - 0.002, "acceleration": -0.5, "steeringAngle": 1.0},
    )
    assert evaluate_vc_ee_022(runs3).verdict == "fail"

    # R9: NaN in post-stop setpoint must return errorEvidence (never silent pass)
    runs4 = _build_passing_24_run_campaign()
    r_down2 = next(r for r in runs4 if r["runIdentity"] == "sc012_zone_backbone_link_down")
    r_down2["observations"]["actuationOutputs"].append(
        {"mode": "stop_response", "seq": 39, "appliedSimS": 6.0, "acceleration": float("nan"), "steeringAngle": 1.0}
    )
    assert evaluate_vc_ee_022(runs4).outcome == Outcome.ERROR_EVIDENCE

    # R10: VC-EE-011 with runs=None and require_full_run_set=True must return inconclusive
    assert evaluate_vc_ee_011(_valid_topology_inspection(), TOPOLOGY, runs=None, require_full_run_set=True).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

    # R10: paired SC-EE-008/SC-EE-010 both missing commitSha must NOT pass pairing
    runs5 = _build_passing_24_run_campaign()
    runs5[0]["timedNetworkIdentityRecord"]["commitSha"] = ""
    runs5[1]["timedNetworkIdentityRecord"]["commitSha"] = ""
    assert evaluate_vc_ee_016(runs5).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

    # R10: VC-EE-023 must fail if traversed bus contradicts identity route
    runs6 = _build_passing_24_run_campaign()
    runs6[0]["observations"]["actuationIngress"][0]["fromZoneBus"] = False
    assert evaluate_vc_ee_023(runs6).verdict == "fail"

    # R11: VC-EE-017 duplicate masking a lost seq must fail
    runs7 = _build_passing_24_run_campaign()
    runs7[0]["observations"]["actuationIngress"][5] = copy.deepcopy(runs7[0]["observations"]["actuationIngress"][4])
    assert evaluate_vc_ee_017(runs7).verdict == "fail"

    # R11: VC-EE-019 duplicate valid_command output must fail
    runs8 = _build_passing_24_run_campaign()
    runs8[0]["observations"]["actuationOutputs"].insert(1, copy.deepcopy(runs8[0]["observations"]["actuationOutputs"][0]))
    assert evaluate_vc_ee_019(runs8).verdict == "fail"
    assert evaluate_vc_ee_021(runs8).verdict == "fail"

    # R11: VC-EE-020 sparse trace missing arrived seqs returns inconclusive; crcOk flip fails
    runs9 = _build_passing_24_run_campaign()
    sc10 = next(r for r in runs9 if r["runIdentity"] == "sc010_zone_unshaped_control")
    sc10["observations"]["transitDetectionParts"] = sc10["observations"]["transitDetectionParts"][:1]
    assert evaluate_vc_ee_020(_valid_transit_inspection(), runs9).outcome == Outcome.INCONCLUSIVE_MISSING_EVIDENCE

    runs10 = _build_passing_24_run_campaign()
    sc10_b = next(r for r in runs10 if r["runIdentity"] == "sc010_zone_unshaped_control")
    sc10_b["observations"]["transitDetectionParts"][0]["inDetectionParts"]["crcOk"] = False
    sc10_b["observations"]["transitDetectionParts"][0]["outDetectionParts"]["crcOk"] = True
    assert evaluate_vc_ee_020(_valid_transit_inspection(), runs10).verdict == "fail"

    # R17: link_down starting at seq=1 would make VC-EE-014 vacuous -> must return errorEvidence
    runs11 = _build_passing_24_run_campaign()
    r_ld = next(r for r in runs11 if r["runIdentity"] == "sc012_zone_backbone_link_down")
    r_ld["observations"]["faultAffectedSeqs"] = list(range(1, 201))
    assert evaluate_vc_ee_014(runs11).outcome == Outcome.ERROR_EVIDENCE


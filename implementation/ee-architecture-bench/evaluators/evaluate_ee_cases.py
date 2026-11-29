"""Pure, fail-closed evaluators for VC-EE-001 through VC-EE-010 (REQ-EE-001..010).

Every evaluator separates:
- ``passBoundedVerification`` -> ``pass`` (every clause met across required runs)
- ``failObservedBehavior`` -> ``fail`` (any clause violated)
- ``inconclusiveMissingEvidence`` -> ``inconclusive`` (missing/partial/unjudged/dead-capture)
- ``errorEvidence`` -> ``error`` (malformed record or schema violation)

None of these evaluators treats zero observed forbidden traffic as isolation
proof unless active monitor liveness is positively proven, and full campaign
evaluation fails closed unless the complete 17-run Phase 5 Run set (both routes,
all active links including eeEthernetBackbone) is present.
"""

from __future__ import annotations

import math
from typing import Any

try:
    from evaluators.verdict_schema import (
        CaseEvaluationResult,
        EEVehicleNetworkEvidenceOutcome as Outcome,
        EEVehicleNetworkRouteIdentity as Route,
        EEVehicleNetworkScenarioIdentity as Scenario,
        REPO_ROOT,
        load_sysml_projector,
        make_result,
    )
except ImportError:
    from verdict_schema import (  # type: ignore[no-redef]
        CaseEvaluationResult,
        EEVehicleNetworkEvidenceOutcome as Outcome,
        EEVehicleNetworkRouteIdentity as Route,
        EEVehicleNetworkScenarioIdentity as Scenario,
        REPO_ROOT,
        load_sysml_projector,
        make_result,
    )

_PROJECTOR = load_sysml_projector(REPO_ROOT)
_TOPOLOGY = _PROJECTOR.build_topology_dict(REPO_ROOT)

ROUTE_ELEMENTS: dict[str, set[str]] = {
    route_name: set(hops) for route_name, hops in _TOPOLOGY["routes"].items()
}

# Authoritative SysML deployment model file whose SHA-256 prefix is read back by
# ee_zone_gw and ee_actuation_ecu at startup (REQ-EE-010).
TOPOLOGY_MODEL_KEY: str = _PROJECTOR.EVIDENCE_PATH

# All 7 authoritative REQ-EE-010 source-of-truth configuration roles declared in
# SysML (5 EE SysML model files + driving_command.h + runtime projection serializer).
REQUIRED_CONFIG_KEYS: set[str] = {
    entry["repoPath"] for entry in _TOPOLOGY["configurationRoles"]
}

# All 6 ephemeral runtime files materialized on demand into <session_dir>/generated/.
REQUIRED_RUNTIME_PROJECTION_KEYS: set[str] = set(_PROJECTOR.RUNTIME_ARTIFACT_KEYS)

# Complete 17-run Phase 5 Run set: (route, scenario, faultKind, targetLink).
REQUIRED_ACTIVE_FAULT_LINKS: tuple[tuple[str, str], ...] = (
    (Route.ZONE_CONTROLLER_ROUTE.value, "eeEthernetBackbone"),
    (Route.ZONE_CONTROLLER_ROUTE.value, "eeActuationZoneCANFDBus"),
    (Route.DIRECT_LINK_ROUTE.value, "eeDirectCANFDLink"),
)

REQUIRED_SC003_RUN_SET: set[tuple[str, str, str, str]] = {
    (route, Scenario.COMMAND_FAULT_ON_ROUTE.value, fault, link)
    for route, link in REQUIRED_ACTIVE_FAULT_LINKS
    for fault in ("loss", "delay_300ms", "repetition", "corruption")
}

REQUIRED_SC004_RUN_SET: set[tuple[str, str, str, str]] = {
    (route, Scenario.LINK_DOWN_ON_ROUTE.value, "link_down", link)
    for route, link in REQUIRED_ACTIVE_FAULT_LINKS
}

REQUIRED_NOMINAL_RUN_SET: set[tuple[str, str, str, str]] = {
    (Route.ZONE_CONTROLLER_ROUTE.value, Scenario.ZONE_ROUTE_NOMINAL.value, "none", "none"),
    (Route.DIRECT_LINK_ROUTE.value, Scenario.DIRECT_ROUTE_NOMINAL.value, "none", "none"),
}

REQUIRED_FULL_RUN_SET: set[tuple[str, str, str, str]] = (
    REQUIRED_NOMINAL_RUN_SET | REQUIRED_SC003_RUN_SET | REQUIRED_SC004_RUN_SET
)

MAX_NETWORK_CARRIAGE_MS = 50.0
MAX_SCORE_PATH_SHARE_MS = 50.0
STOP_THRESHOLD_MS = 200.0
STOP_UPPER_BOUND_MS = 300.0
STOP_DECEL_TARGET_MPS2 = -4.0
STOP_DECEL_TOLERANCE_MPS2 = 0.2
FLOAT_TOL = 1e-5


def _run_set_key(run: dict[str, Any]) -> tuple[str, str, str, str]:
    return (
        str(run.get("route", "")),
        str(run.get("scenario", "")),
        str(run.get("faultKind", "none")),
        str(run.get("targetLink", "none")),
    )


def _check_required_run_set(
    runs: list[dict[str, Any]],
    required: set[tuple[str, str, str, str]],
    *,
    case_id: str,
    req_id: str,
) -> CaseEvaluationResult | None:
    present = {_run_set_key(r) for r in runs}
    missing = sorted(required - present)
    if missing:
        desc = ", ".join(f"{r}/{s}/{f}@{lk}" for r, s, f, lk in missing)
        return make_result(
            case_id,
            req_id,
            Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
            [f"incomplete Phase 5 Run set ({len(missing)} missing): {desc}"],
            checked_runs=len(runs),
        )
    return None


def _validate_run_base(run: Any) -> str | None:
    if not isinstance(run, dict):
        return "run record is not a mapping"
    for key in ("runIdentity", "route", "scenario", "judged", "observations"):
        if key not in run:
            return f"missing required field: {key}"
    if run["route"] not in ROUTE_ELEMENTS:
        return f"invalid route: {run['route']!r}"
    if run["scenario"] not in {s.value for s in Scenario}:
        return f"invalid scenario: {run['scenario']!r}"
    if not isinstance(run["observations"], dict):
        return "observations is not a mapping"
    return None


def _check_runs_nonempty_and_judged(
    runs: list[dict[str, Any]],
    *,
    case_id: str,
    req_id: str,
) -> CaseEvaluationResult | None:
    if not isinstance(runs, list):
        return make_result(case_id, req_id, Outcome.ERROR_EVIDENCE, ["runs must be a list"])
    if not runs:
        return make_result(
            case_id, req_id, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["no run records supplied"]
        )
    for idx, run in enumerate(runs):
        err = _validate_run_base(run)
        if err is not None:
            return make_result(
                case_id, req_id, Outcome.ERROR_EVIDENCE, [f"run[{idx}]: {err}"]
            )
    unjudged = [r["runIdentity"] for r in runs if not r.get("judged")]
    if unjudged:
        return make_result(
            case_id,
            req_id,
            Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
            [f"unjudged run(s): {', '.join(str(x) for x in unjudged)}"],
            checked_runs=len(runs),
        )
    return None


def evaluate_vc_ee_001(
    inspection: dict[str, Any] | None,
    topology: dict[str, Any] | None,
) -> CaseEvaluationResult:
    """VC-EE-001 / REQ-EE-001: both routes coexist in one topology."""
    cid, rid = "VC-EE-001", "REQ-EE-001"
    if inspection is None or topology is None:
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["missing inspection or topology record"]
        )
    if not isinstance(inspection, dict) or not isinstance(topology, dict):
        return make_result(cid, rid, Outcome.ERROR_EVIDENCE, ["malformed inspection/topology"])

    for req_field in ("configurationIdentity", "receiptSha256", "modelRevision", "inspectorIdentity"):
        if not inspection.get(req_field):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, [f"inspection missing {req_field}"]
            )

    nodes = topology.get("nodes", [])
    links = topology.get("links", [])
    routes = topology.get("routes", {})
    if not isinstance(nodes, list) or not isinstance(links, list) or not isinstance(routes, dict):
        return make_result(cid, rid, Outcome.ERROR_EVIDENCE, ["malformed topology collections"])

    failures: list[str] = []
    roles = [n.get("role") for n in nodes if isinstance(n, dict)]
    if roles.count("central_computer") != 1:
        failures.append(f"expected 1 central_computer, found {roles.count('central_computer')}")
    zone_count = roles.count("actuation_zone_controller") + roles.count("other_zone_controller")
    if zone_count != 2:
        failures.append(f"expected 2 zone controllers, found {zone_count}")
    if roles.count("actuation_ecu") != 1:
        failures.append(f"expected 1 actuation_ecu, found {roles.count('actuation_ecu')}")

    link_ids = {lk.get("id"): lk for lk in links if isinstance(lk, dict)}
    for expected_link in (
        "eeEthernetBackbone",
        "eeActuationZoneCANFDBus",
        "eeOtherZoneCANFDBus",
        "eeDirectCANFDLink",
    ):
        if expected_link not in link_ids:
            failures.append(f"missing required link {expected_link}")

    direct_link = link_ids.get("eeDirectCANFDLink", {})
    direct_eps = set(direct_link.get("endpoints", []))
    if direct_eps != {"eeCentralComputer", "eeActuationECU"}:
        failures.append(f"direct link endpoints {sorted(direct_eps)} must connect central and actuation ECU only")

    for rname, expected_seq in (
        (Route.ZONE_CONTROLLER_ROUTE.value, ROUTE_ELEMENTS[Route.ZONE_CONTROLLER_ROUTE.value]),
        (Route.DIRECT_LINK_ROUTE.value, ROUTE_ELEMENTS[Route.DIRECT_LINK_ROUTE.value]),
    ):
        if rname not in routes:
            failures.append(f"topology missing route {rname}")
        elif set(routes[rname]) != expected_seq:
            failures.append(f"route {rname} elements mismatch: {routes[rname]}")

    if not inspection.get("runConfigsMatchTopology", False):
        failures.append("run-set configuration inspection did not confirm single topology across runs")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=1)
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["single dual-route topology verified"], checked_runs=1)


def evaluate_vc_ee_002(
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = False,
) -> CaseEvaluationResult:
    """VC-EE-002 / REQ-EE-002: driving commands enter only from the Eclipse S-CORE path."""
    cid, rid = "VC-EE-002", "REQ-EE-002"
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard
    if require_full_run_set:
        cov = _check_required_run_set(runs, REQUIRED_FULL_RUN_SET, case_id=cid, req_id=rid)
        if cov is not None:
            return cov

    failures: list[str] = []
    for run in runs:
        obs = run["observations"]
        score_in = obs.get("scoreIngress")
        act_rx = obs.get("actuationIngress")
        if not isinstance(score_in, list) or not isinstance(act_rx, list):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing scoreIngress or actuationIngress"],
                checked_runs=len(runs),
            )
        if not score_in:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: empty scoreIngress"],
                checked_runs=len(runs),
            )
        allowed = {
            (c["seq"], c.get("rawHex"))
            for c in score_in
            if c.get("source") == "eclipseSCORE"
        }
        non_score = [c["seq"] for c in score_in if c.get("source") != "eclipseSCORE"]
        if non_score:
            failures.append(f"{run['runIdentity']}: non-S-CORE boundary ingress seqs {non_score}")
        affected = set(obs.get("faultAffectedSeqs", []))
        for rx in act_rx:
            if rx["seq"] in affected and run.get("faultKind") == "corruption":
                if not any(s == rx["seq"] for s, _ in allowed):
                    failures.append(f"{run['runIdentity']}: actuation seq {rx['seq']} never taken from S-CORE")
                continue
            if (rx["seq"], rx.get("rawHex")) not in allowed:
                failures.append(
                    f"{run['runIdentity']}: actuation received command seq={rx['seq']} not taken from Eclipse S-CORE"
                )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["all actuation commands originated on Eclipse S-CORE"], checked_runs=len(runs))


def evaluate_vc_ee_003(
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = False,
) -> CaseEvaluationResult:
    """VC-EE-003 / REQ-EE-003: commands travel only through active-route elements; other zone sees 0."""
    cid, rid = "VC-EE-003", "REQ-EE-003"
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard
    if require_full_run_set:
        cov = _check_required_run_set(runs, REQUIRED_FULL_RUN_SET, case_id=cid, req_id=rid)
        if cov is not None:
            return cov

    failures: list[str] = []
    for run in runs:
        obs = run["observations"]
        allowed_elements = ROUTE_ELEMENTS[run["route"]]
        hops = obs.get("elementForwards")
        other_mon = obs.get("otherZoneMonitor")
        if not isinstance(hops, dict) or not isinstance(other_mon, dict):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing elementForwards or otherZoneMonitor"],
                checked_runs=len(runs),
            )
        if other_mon.get("livenessSeen", 0) < 1:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: eeOtherZoneController monitor liveness not proven (livenessSeen < 1)"],
                checked_runs=len(runs),
            )
        if other_mon.get("actuationFrames", 0) != 0:
            failures.append(
                f"{run['runIdentity']}: eeOtherZoneController observed {other_mon['actuationFrames']} actuation frames"
            )
        for elem, count in hops.items():
            if count > 0 and elem not in allowed_elements:
                failures.append(
                    f"{run['runIdentity']}: inactive element {elem} forwarded {count} command(s) on {run['route']}"
                )
        for req_elem in allowed_elements:
            if hops.get(req_elem, 0) < 1:
                failures.append(
                    f"{run['runIdentity']}: active route element {req_elem} forwarded 0 commands"
                )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["strict route exclusivity and other-zone isolation verified"], checked_runs=len(runs))


def evaluate_vc_ee_004(
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = False,
) -> CaseEvaluationResult:
    """VC-EE-004 / REQ-EE-004: unaffected commands arrive once, in order, unchanged."""
    cid, rid = "VC-EE-004", "REQ-EE-004"
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard
    if require_full_run_set:
        cov = _check_required_run_set(runs, REQUIRED_FULL_RUN_SET, case_id=cid, req_id=rid)
        if cov is not None:
            return cov

    failures: list[str] = []
    for run in runs:
        obs = run["observations"]
        score_in = obs.get("scoreIngress")
        act_rx = obs.get("actuationIngress")
        if not isinstance(score_in, list) or not isinstance(act_rx, list) or not score_in:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing scoreIngress or actuationIngress"],
                checked_runs=len(runs),
            )
        affected = set(obs.get("faultAffectedSeqs", []))
        expected = [(c["seq"], c["rawHex"]) for c in score_in if c["seq"] not in affected]
        observed = [(c["seq"], c["rawHex"]) for c in act_rx if c["seq"] not in affected]
        if observed != expected:
            failures.append(
                f"{run['runIdentity']}: unaffected stream mismatch (expected {len(expected)} cmds, observed {len(observed)})"
            )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["unaffected command stream delivered once, in order, unchanged"], checked_runs=len(runs))


def evaluate_vc_ee_005(runs: list[dict[str, Any]]) -> CaseEvaluationResult:
    """VC-EE-005 / REQ-EE-005: nominal runs carry every command within <= 50 ms simulation time."""
    cid, rid = "VC-EE-005", "REQ-EE-005"
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard

    nominal_runs = [
        r for r in runs
        if r["scenario"] in (Scenario.ZONE_ROUTE_NOMINAL.value, Scenario.DIRECT_ROUTE_NOMINAL.value)
    ]
    seen_routes = {r["route"] for r in nominal_runs}
    if seen_routes != set(ROUTE_ELEMENTS):
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
            [f"nominal runs must cover both routes; saw {sorted(seen_routes)}"],
            checked_runs=len(nominal_runs),
        )

    failures: list[str] = []
    for run in nominal_runs:
        obs = run["observations"]
        score_in = {c["seq"]: c for c in obs.get("scoreIngress", [])}
        act_rx = obs.get("actuationIngress", [])
        if not score_in or not act_rx:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing nominal timing observations"],
                checked_runs=len(nominal_runs),
            )
        for rx in act_rx:
            seq = rx["seq"]
            if seq not in score_in:
                failures.append(f"{run['runIdentity']}: actuation seq {seq} missing boundary take timestamp")
                continue
            src = score_in[seq]
            score_share_ms = (src["takeSimS"] - src["issueSimS"]) * 1000.0
            if score_share_ms > MAX_SCORE_PATH_SHARE_MS + FLOAT_TOL or score_share_ms < -FLOAT_TOL:
                return make_result(
                    cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                    [f"{run['runIdentity']} seq={seq}: S-CORE path share {score_share_ms:.2f} ms violated judged-run precondition"],
                    checked_runs=len(nominal_runs),
                )
            net_ms = (rx["arrivalSimS"] - src["takeSimS"]) * 1000.0
            if net_ms > MAX_NETWORK_CARRIAGE_MS + FLOAT_TOL or net_ms < -FLOAT_TOL:
                failures.append(
                    f"{run['runIdentity']} seq={seq}: carriage {net_ms:.2f} ms exceeds 50.0 ms limit"
                )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(nominal_runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["all nominal commands carried within <= 50 ms on both routes"], checked_runs=len(nominal_runs))


def evaluate_vc_ee_006(
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = False,
) -> CaseEvaluationResult:
    """VC-EE-006 / REQ-EE-006: actuation ECU applies every valid command arriving before stop and <= 200 ms."""
    cid, rid = "VC-EE-006", "REQ-EE-006"
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard
    if require_full_run_set:
        cov = _check_required_run_set(runs, REQUIRED_FULL_RUN_SET, case_id=cid, req_id=rid)
        if cov is not None:
            return cov

    failures: list[str] = []
    for run in runs:
        obs = run["observations"]
        act_rx = obs.get("actuationIngress")
        outputs = obs.get("actuationOutputs")
        run_start = obs.get("runStartSimS")
        if not isinstance(act_rx, list) or not isinstance(outputs, list) or run_start is None:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing actuationIngress, actuationOutputs, or runStartSimS"],
                checked_runs=len(runs),
            )
        stop_outputs = [o for o in outputs if o.get("mode") == "stop_response"]
        stop_start_s = stop_outputs[0]["simS"] if stop_outputs else None
        applied_valid = {
            o["seq"]: o for o in outputs if o.get("mode") == "valid_command"
        }

        last_valid_arrival_s = float(run_start)
        for rx in act_rx:
            if not rx.get("valid"):
                continue
            arr_s = float(rx["arrivalSimS"])
            gap_ms = (arr_s - last_valid_arrival_s) * 1000.0
            if stop_start_s is not None and arr_s >= stop_start_s - FLOAT_TOL:
                continue
            if gap_ms > STOP_THRESHOLD_MS + FLOAT_TOL:
                continue
            seq = rx["seq"]
            if seq not in applied_valid:
                failures.append(f"{run['runIdentity']}: valid seq={seq} at {arr_s:.4f}s was not applied")
            else:
                out_t = float(applied_valid[seq]["simS"])
                if abs(out_t - arr_s) > 1e-3:
                    failures.append(
                        f"{run['runIdentity']}: valid seq={seq} applied at {out_t:.4f}s != arrival {arr_s:.4f}s"
                    )
            last_valid_arrival_s = arr_s

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["every valid pre-stop command applied at arrival"], checked_runs=len(runs))


def evaluate_vc_ee_007(
    inspection: dict[str, Any] | None,
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = False,
) -> CaseEvaluationResult:
    """VC-EE-007 / REQ-EE-007: zero recomputation of detection parts (inspection + SC-EE-003 records)."""
    cid, rid = "VC-EE-007", "REQ-EE-007"
    if inspection is None:
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["missing realization inspection record"]
        )
    if not isinstance(inspection, dict):
        return make_result(cid, rid, Outcome.ERROR_EVIDENCE, ["malformed inspection record"])
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard

    fault_runs = [r for r in runs if r["scenario"] == Scenario.COMMAND_FAULT_ON_ROUTE.value]
    if not fault_runs:
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
            ["no SC-EE-003 fault runs supplied for VC-EE-007"],
        )
    if require_full_run_set:
        cov = _check_required_run_set(fault_runs, REQUIRED_SC003_RUN_SET, case_id=cid, req_id=rid)
        if cov is not None:
            return cov

    failures: list[str] = []
    if not inspection.get("noDetectionPartRecomputationInTransit", False):
        failures.append("realization analysis did not confirm zero detection-part recomputation")

    for run in fault_runs:
        traces = run["observations"].get("transitDetectionParts")
        if not isinstance(traces, list) or not traces:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing transitDetectionParts trace"],
                checked_runs=len(fault_runs),
            )
        for tr in traces:
            if tr.get("inDetectionParts") != tr.get("outDetectionParts"):
                failures.append(
                    f"{run['runIdentity']} element={tr.get('element')} seq={tr.get('seq')}: "
                    f"detection parts altered in transit"
                )
        # When corruption is injected upstream on eeEthernetBackbone, verify the corrupted
        # command actually traversed eeActuationZoneController untouched (crcOk stays False).
        if run.get("targetLink") == "eeEthernetBackbone" and run.get("faultKind") == "corruption":
            affected = set(run["observations"].get("faultAffectedSeqs", []))
            zone_corrupt_traces = [
                tr
                for tr in traces
                if tr.get("element") == "eeActuationZoneController" and tr.get("seq") in affected
            ]
            if not zone_corrupt_traces:
                failures.append(
                    f"{run['runIdentity']}: missing eeActuationZoneController transit trace for corrupted backbone command"
                )
            else:
                for tr in zone_corrupt_traces:
                    in_p = tr.get("inDetectionParts", {})
                    out_p = tr.get("outDetectionParts", {})
                    if in_p.get("crcOk") is not False or out_p.get("crcOk") is not False:
                        failures.append(
                            f"{run['runIdentity']} seq={tr.get('seq')}: expected corrupted frame crcOk=False entering and leaving eeActuationZoneController"
                        )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(fault_runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["detection parts passed verbatim by every transit element"], checked_runs=len(fault_runs))


def evaluate_vc_ee_008(
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = False,
) -> CaseEvaluationResult:
    """VC-EE-008 / REQ-EE-008: before stop response, vehicle receives only last valid applied command."""
    cid, rid = "VC-EE-008", "REQ-EE-008"
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard
    if require_full_run_set:
        cov = _check_required_run_set(runs, REQUIRED_FULL_RUN_SET, case_id=cid, req_id=rid)
        if cov is not None:
            return cov

    failures: list[str] = []
    for run in runs:
        obs = run["observations"]
        act_rx = obs.get("actuationIngress")
        outputs = obs.get("actuationOutputs")
        if not isinstance(act_rx, list) or not isinstance(outputs, list):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing actuationIngress or actuationOutputs"],
                checked_runs=len(runs),
            )
        valid_by_seq = {
            rx["seq"]: rx for rx in act_rx if rx.get("valid")
        }
        seen_first_valid = False
        for out in outputs:
            mode = out.get("mode")
            if mode == "stop_response":
                break
            if mode != "valid_command":
                failures.append(f"{run['runIdentity']}: unexpected pre-stop output mode {mode!r}")
                continue
            seq = out.get("seq")
            if seq not in valid_by_seq:
                failures.append(f"{run['runIdentity']}: output emitted for invalid/unknown seq={seq}")
                continue
            rx = valid_by_seq[seq]
            if (
                abs(float(out["acceleration"]) - float(rx["acceleration"])) > FLOAT_TOL
                or abs(float(out["steeringAngle"]) - float(rx["steeringAngle"])) > FLOAT_TOL
            ):
                failures.append(
                    f"{run['runIdentity']}: output values for seq={seq} differ from valid command"
                )
            seen_first_valid = True
        if obs.get("preFirstValidOutputCount", 0) != 0:
            failures.append(f"{run['runIdentity']}: non-empty actuation output emitted before first valid command")
        if not seen_first_valid and any(o.get("mode") == "valid_command" for o in outputs):
            failures.append(f"{run['runIdentity']}: valid_command output without valid ingress")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["only last valid applied commands emitted prior to stop response"], checked_runs=len(runs))


def evaluate_vc_ee_009(
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = False,
) -> CaseEvaluationResult:
    """VC-EE-009 / REQ-EE-009: >200 ms without valid command triggers latched -4.0 m/s^2 stop <=300 ms."""
    cid, rid = "VC-EE-009", "REQ-EE-009"
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard
    if require_full_run_set:
        cov = _check_required_run_set(runs, REQUIRED_FULL_RUN_SET, case_id=cid, req_id=rid)
        if cov is not None:
            return cov

    failures: list[str] = []
    for run in runs:
        obs = run["observations"]
        run_start = obs.get("runStartSimS")
        run_end = obs.get("runEndSimS")
        act_rx = obs.get("actuationIngress")
        outputs = obs.get("actuationOutputs")
        if run_start is None or run_end is None or not isinstance(act_rx, list) or not isinstance(outputs, list):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing runStartSimS, runEndSimS, actuationIngress, or actuationOutputs"],
                checked_runs=len(runs),
            )

        valid_arrivals = [rx for rx in act_rx if rx.get("valid")]
        ref_t = float(run_start)
        last_valid_steer = 0.0
        expected_stop_ref_t: float | None = None
        expected_stop_steer = 0.0

        for rx in valid_arrivals:
            arr_t = float(rx["arrivalSimS"])
            if (arr_t - ref_t) * 1000.0 > STOP_THRESHOLD_MS + FLOAT_TOL:
                expected_stop_ref_t = ref_t
                expected_stop_steer = last_valid_steer
                break
            ref_t = arr_t
            last_valid_steer = float(rx["steeringAngle"])

        if expected_stop_ref_t is None:
            if (float(run_end) - ref_t) * 1000.0 > STOP_THRESHOLD_MS + FLOAT_TOL:
                expected_stop_ref_t = ref_t
                expected_stop_steer = last_valid_steer

        stop_outputs = [o for o in outputs if o.get("mode") == "stop_response"]
        if expected_stop_ref_t is None:
            if stop_outputs:
                failures.append(
                    f"{run['runIdentity']}: unexpected stop response at {stop_outputs[0]['simS']:.4f}s when no >200 ms gap occurred"
                )
            continue

        if not stop_outputs:
            failures.append(
                f"{run['runIdentity']}: missing stop response after >200 ms gap from {expected_stop_ref_t:.4f}s"
            )
            continue

        first_stop = stop_outputs[0]
        delay_ms = (float(first_stop["simS"]) - expected_stop_ref_t) * 1000.0
        if not (STOP_THRESHOLD_MS + FLOAT_TOL < delay_ms <= STOP_UPPER_BOUND_MS + FLOAT_TOL):
            failures.append(
                f"{run['runIdentity']}: stop response started at +{delay_ms:.2f} ms (must be >200 ms and <=300 ms)"
            )
        for sp in stop_outputs:
            acc = float(sp["acceleration"])
            steer = float(sp["steeringAngle"])
            if not math.isfinite(acc) or abs(acc - STOP_DECEL_TARGET_MPS2) > STOP_DECEL_TOLERANCE_MPS2 + FLOAT_TOL:
                failures.append(
                    f"{run['runIdentity']}: stop response deceleration {acc} outside -4.0 +- 0.2 m/s^2"
                )
            if not math.isfinite(steer) or abs(steer - expected_stop_steer) > FLOAT_TOL:
                failures.append(
                    f"{run['runIdentity']}: stop response steering {steer} != held {expected_stop_steer}"
                )

        cutoff_s = expected_stop_ref_t + STOP_THRESHOLD_MS / 1000.0
        late_applied = [
            o["seq"]
            for o in outputs
            if o.get("mode") == "valid_command" and float(o["simS"]) > cutoff_s + FLOAT_TOL
        ]
        if late_applied:
            failures.append(
                f"{run['runIdentity']}: applied driving command(s) {late_applied} after >200 ms stop boundary"
            )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["stop response timing, deceleration, steering hold, and latch verified"], checked_runs=len(runs))


def evaluate_vc_ee_010(
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = False,
) -> CaseEvaluationResult:
    """VC-EE-010 / REQ-EE-010: startup node-identity record before first command + reproducible hashes."""
    cid, rid = "VC-EE-010", "REQ-EE-010"
    guard = _check_runs_nonempty_and_judged(runs, case_id=cid, req_id=rid)
    if guard is not None:
        return guard
    if require_full_run_set:
        cov = _check_required_run_set(runs, REQUIRED_FULL_RUN_SET, case_id=cid, req_id=rid)
        if cov is not None:
            return cov

    failures: list[str] = []
    for run in runs:
        obs = run["observations"]
        id_rec = run.get("networkIdentityRecord")
        if not isinstance(id_rec, dict):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: missing networkIdentityRecord"],
                checked_runs=len(runs),
            )
        if not id_rec.get("reproducedByIndependentEngineer"):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: independent checkout/hash reproduction not yet recorded"],
                checked_runs=len(runs),
            )
        score_in = obs.get("scoreIngress", [])
        if not score_in:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run['runIdentity']}: empty scoreIngress"],
                checked_runs=len(runs),
            )
        first_cmd_s = min(float(c["takeSimS"]) for c in score_in)
        rec_s = float(id_rec.get("recordedSimS", math.inf))
        if not (rec_s < first_cmd_s):
            failures.append(
                f"{run['runIdentity']}: identity recorded at {rec_s}s not strictly before first command {first_cmd_s}s"
            )
        if id_rec.get("route") != run["route"]:
            failures.append(
                f"{run['runIdentity']}: identity route {id_rec.get('route')!r} != observed run route {run['route']!r}"
            )
        nodes_seen = set(id_rec.get("startupReadbackNodes", []))
        if nodes_seen != {"eeActuationZoneController", "eeActuationECU"}:
            failures.append(
                f"{run['runIdentity']}: startup readback nodes {sorted(nodes_seen)} incomplete"
            )
        cfg_hashes = id_rec.get("configDigests", {})
        if not isinstance(cfg_hashes, dict) or not REQUIRED_CONFIG_KEYS.issubset(cfg_hashes.keys()):
            missing_keys = sorted(REQUIRED_CONFIG_KEYS - set(cfg_hashes.keys())) if isinstance(cfg_hashes, dict) else sorted(REQUIRED_CONFIG_KEYS)
            failures.append(f"{run['runIdentity']}: configDigests missing required authoritative files: {missing_keys}")
        topo_prefix = cfg_hashes.get(TOPOLOGY_MODEL_KEY, "")[:16] if isinstance(cfg_hashes, dict) else ""
        if topo_prefix:
            for cfg_field in ("zoneConfigPrefix", "actuationConfigPrefix"):
                if id_rec.get(cfg_field) != topo_prefix:
                    failures.append(
                        f"{run['runIdentity']}: {cfg_field}={id_rec.get(cfg_field)!r} != expected SysML topology prefix {topo_prefix!r}"
                    )
        gen_hashes = id_rec.get("generatedRuntimeDigests", {})
        if not isinstance(gen_hashes, dict) or not REQUIRED_RUNTIME_PROJECTION_KEYS.issubset(gen_hashes.keys()):
            missing_gen = (
                sorted(REQUIRED_RUNTIME_PROJECTION_KEYS - set(gen_hashes.keys()))
                if isinstance(gen_hashes, dict)
                else sorted(REQUIRED_RUNTIME_PROJECTION_KEYS)
            )
            failures.append(
                f"{run['runIdentity']}: generatedRuntimeDigests missing projected runtime files: {missing_gen}"
            )
        else:
            bad_gen = [
                k for k in REQUIRED_RUNTIME_PROJECTION_KEYS
                if not isinstance(gen_hashes.get(k), str) or len(gen_hashes[k]) != 64
            ]
            if bad_gen:
                failures.append(
                    f"{run['runIdentity']}: malformed generatedRuntimeDigests entries: {sorted(bad_gen)}"
                )
        diff_sha = id_rec.get("gitDiffSha256", "")
        if not isinstance(diff_sha, str) or len(diff_sha) != 64:
            failures.append(f"{run['runIdentity']}: missing or malformed gitDiffSha256")
        if not isinstance(id_rec.get("externalSettings"), dict):
            failures.append(f"{run['runIdentity']}: missing externalSettings mapping")
        if not id_rec.get("commitSha") or not id_rec.get("reproducedHashesMatch", False):
            failures.append(f"{run['runIdentity']}: commit or reproduced configuration hashes did not match")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=len(runs))
    return make_result(cid, rid, Outcome.PASS_BOUNDED_VERIFICATION, ["startup identity readback and reproducible configuration hashes verified"], checked_runs=len(runs))


def evaluate_all_cases(
    *,
    inspection: dict[str, Any] | None,
    topology: dict[str, Any] | None,
    runs: list[dict[str, Any]],
    require_full_run_set: bool = True,
) -> dict[str, CaseEvaluationResult]:
    """Run all 10 INC-EE-001 verification case evaluators.

    By default ``require_full_run_set=True`` enforces the complete 17-run Phase 5
    Run set (both routes, all 3 active links including eeEthernetBackbone) so a
    partial campaign fails closed to ``inconclusiveMissingEvidence``.
    """
    results = [
        evaluate_vc_ee_001(inspection, topology),
        evaluate_vc_ee_002(runs, require_full_run_set=require_full_run_set),
        evaluate_vc_ee_003(runs, require_full_run_set=require_full_run_set),
        evaluate_vc_ee_004(runs, require_full_run_set=require_full_run_set),
        evaluate_vc_ee_005(runs),
        evaluate_vc_ee_006(runs, require_full_run_set=require_full_run_set),
        evaluate_vc_ee_007(inspection, runs, require_full_run_set=require_full_run_set),
        evaluate_vc_ee_008(runs, require_full_run_set=require_full_run_set),
        evaluate_vc_ee_009(runs, require_full_run_set=require_full_run_set),
        evaluate_vc_ee_010(runs, require_full_run_set=require_full_run_set),
    ]
    return {r.case_id: r for r in results}

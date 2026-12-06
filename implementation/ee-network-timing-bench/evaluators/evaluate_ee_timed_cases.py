"""Pure, fail-closed evaluators for VC-EE-011 through VC-EE-023 (REQ-EE-011..023).

Every evaluator separates:
- ``passBoundedVerification`` -> ``pass`` (every clause met across required runs)
- ``failObservedBehavior`` -> ``fail`` (any clause violated)
- ``inconclusiveMissingEvidence`` -> ``inconclusive`` (missing, partial, unjudged,
  unpaired SC-EE-008/SC-EE-010, dead isolation monitor, or unverified checkout)
- ``errorEvidence`` -> ``error`` (malformed record, wrong types, bool-as-numeric,
  NaN/Inf, or schema violation)

None of these evaluators treats zero observed forbidden traffic as isolation
proof unless active monitor liveness is positively proven, and full-campaign
evaluation fails closed unless the complete 24-run Phase 5 paired Run set is
present and judged.
"""

from __future__ import annotations

import math
import re
import struct
import zlib
from typing import Any

try:
    from evaluators.verdict_schema import (
        CaseEvaluationResult,
        EETimedClockTestCondition as ClockCondition,
        EETimedTrafficShapingMode as ShapingMode,
        EETimedVehicleNetworkEvidenceOutcome as Outcome,
        EETimedVehicleNetworkRouteIdentity as Route,
        EETimedVehicleNetworkScenarioIdentity as Scenario,
        REPO_ROOT,
        load_sysml_projector,
        make_result,
    )
except ImportError:
    from verdict_schema import (  # type: ignore[no-redef]
        CaseEvaluationResult,
        EETimedClockTestCondition as ClockCondition,
        EETimedTrafficShapingMode as ShapingMode,
        EETimedVehicleNetworkEvidenceOutcome as Outcome,
        EETimedVehicleNetworkRouteIdentity as Route,
        EETimedVehicleNetworkScenarioIdentity as Scenario,
        REPO_ROOT,
        load_sysml_projector,
        make_result,
    )

_PROJECTOR = load_sysml_projector(REPO_ROOT)
_TOPOLOGY = _PROJECTOR.build_topology_dict(REPO_ROOT)

ROUTE_ELEMENTS: dict[str, set[str]] = {
    route_name: set(hops) for route_name, hops in _TOPOLOGY["routes"].items()
}
BACKGROUND_ELEMENTS: set[str] = set(_TOPOLOGY["backgroundPath"])
REMOTE_COMPUTE_NODES: tuple[str, ...] = (
    "eeTimedActuationZoneController",
    "eeTimedOtherZoneController",
    "eeTimedActuationECU",
)
ALL_TRANSIT_ELEMENTS: set[str] = {
    "eeTimedCentralComputer",
    "eeTimedEthernetBackbone",
    "eeTimedActuationZoneController",
    "eeTimedActuationZoneCANFDBus",
    "eeTimedDirectCANFDLink",
}

REQUIRED_CONFIG_KEYS: set[str] = {
    entry["repoPath"] for entry in _TOPOLOGY["configurationRoles"]
}
REQUIRED_RUNTIME_PROJECTION_KEYS: set[str] = set(_PROJECTOR.RUNTIME_ARTIFACT_KEYS)

REQUIRED_ACTIVE_FAULT_LINKS: tuple[tuple[str, str], ...] = (
    (Route.ZONE_CONTROLLER_ROUTE.value, "eeTimedEthernetBackbone"),
    (Route.ZONE_CONTROLLER_ROUTE.value, "eeTimedActuationZoneCANFDBus"),
    (Route.DIRECT_LINK_ROUTE.value, "eeTimedDirectCANFDLink"),
)
FAULT_KINDS: tuple[str, ...] = ("loss", "delay_300ms", "repetition", "corruption", "link_down")

RunKey = tuple[str, str, str, str, str, str]

REQUIRED_SC008_KEY: RunKey = (
    Route.ZONE_CONTROLLER_ROUTE.value,
    Scenario.ZONE_ROUTE_SHAPED_LOAD.value,
    ShapingMode.SHAPED_STRICT_PRIORITY.value,
    ClockCondition.SYNCHRONIZED_BOUNDED_DRIFT.value,
    "none",
    "none",
)
REQUIRED_SC010_KEY: RunKey = (
    Route.ZONE_CONTROLLER_ROUTE.value,
    Scenario.ZONE_ROUTE_UNSHAPED_CONTROL.value,
    ShapingMode.UNSHAPED_BASELINE.value,
    ClockCondition.SYNCHRONIZED_BOUNDED_DRIFT.value,
    "none",
    "none",
)
REQUIRED_SC009_KEY: RunKey = (
    Route.DIRECT_LINK_ROUTE.value,
    Scenario.DIRECT_ROUTE_BACKBONE_LOAD.value,
    ShapingMode.SHAPED_STRICT_PRIORITY.value,
    ClockCondition.SYNCHRONIZED_BOUNDED_DRIFT.value,
    "none",
    "none",
)
REQUIRED_SC011_RUN_SET: set[RunKey] = {
    (
        route.value,
        Scenario.CLOCK_SYNC_AND_OFFSET_UNDER_LOAD.value,
        ShapingMode.SHAPED_STRICT_PRIORITY.value,
        cond.value,
        "none",
        "none",
    )
    for route in (Route.ZONE_CONTROLLER_ROUTE, Route.DIRECT_LINK_ROUTE)
    for cond in (
        ClockCondition.SYNCHRONIZED_BOUNDED_DRIFT,
        ClockCondition.OFFSET_INJECTED_PLUS_150_MS,
        ClockCondition.OFFSET_INJECTED_MINUS_150_MS,
    )
}
REQUIRED_SC012_RUN_SET: set[RunKey] = {
    (
        route,
        Scenario.FAULT_OR_UNTIMELY_UNDER_LOAD.value,
        ShapingMode.SHAPED_STRICT_PRIORITY.value,
        ClockCondition.SYNCHRONIZED_BOUNDED_DRIFT.value,
        fault,
        link,
    )
    for route, link in REQUIRED_ACTIVE_FAULT_LINKS
    for fault in FAULT_KINDS
}
REQUIRED_FULL_RUN_SET: set[RunKey] = (
    {REQUIRED_SC008_KEY, REQUIRED_SC010_KEY, REQUIRED_SC009_KEY}
    | REQUIRED_SC011_RUN_SET
    | REQUIRED_SC012_RUN_SET
)
assert len(REQUIRED_FULL_RUN_SET) == 24

MIN_JUDGED_COMMANDS = 200
MAX_SCORE_BOUNDARY_DELAY_MS = 50.0
MIN_BACKGROUND_CARRIAGE_RATIO = 0.80
MAX_CARRIAGE_DELAY_MS = 20.0
MAX_DELAY_SPREAD_MS = 5.0
MAX_CLOCK_OFFSET_MS = 5.0
COMMAND_AGE_MIN_MS = -5.0
COMMAND_AGE_MAX_MS = 100.0
STOP_THRESHOLD_MS = 200.0
STOP_UPPER_BOUND_MS = 300.0
STOP_DECEL_TARGET_MPS2 = -4.0
STOP_DECEL_TOLERANCE_MPS2 = 0.2
MAX_IMMEDIATE_APPLY_DELAY_MS = 5.0
FLOAT_TOL = 1e-4
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_HEX_RE = re.compile(r"^[0-9a-f]{7,40}$")


def _is_bool(value: Any) -> bool:
    return type(value) is bool


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_num(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def compute_command_crc32(
    *,
    acceleration: float,
    steering_angle: float,
    issue_sim_s: float,
    seq: int,
) -> int:
    """Compute IEEE 802.3 CRC-32 matching ``de4sdv::ee_bench::DrivingCommandCheckValue``."""
    raw = struct.pack("<ffdI", float(acceleration), float(steering_angle), float(issue_sim_s), int(seq) & 0xFFFFFFFF)
    return zlib.crc32(raw) & 0xFFFFFFFF


def nearest_rank_percentile(values: list[float], percentile: float) -> float:
    """Exact nearest-rank percentile (Phase 5 REQ-EE-017 definition)."""
    if not values:
        raise ValueError("values must be non-empty")
    if not (0.0 < percentile <= 100.0):
        raise ValueError(f"percentile out of range (0, 100]: {percentile}")
    ordered = sorted(values)
    rank = math.ceil((percentile / 100.0) * len(ordered))
    idx = max(0, min(len(ordered) - 1, rank - 1))
    return ordered[idx]


def _run_key(run: dict[str, Any]) -> RunKey:
    return (
        str(run.get("route", "")),
        str(run.get("scenario", "")),
        str(run.get("shapingMode", "")),
        str(run.get("clockCondition", "")),
        str(run.get("faultKind", "none")),
        str(run.get("targetLink", "none")),
    )


def _validate_run_base(run: Any) -> str | None:
    if not isinstance(run, dict):
        return "run record is not a mapping"
    for key in ("runIdentity", "route", "scenario", "shapingMode", "clockCondition", "judged", "observations"):
        if key not in run:
            return f"missing required field: {key}"
    if not isinstance(run["runIdentity"], str) or not run["runIdentity"].strip():
        return "runIdentity must be a non-empty string"
    if run["route"] not in ROUTE_ELEMENTS:
        return f"invalid route: {run['route']!r}"
    if run["scenario"] not in {s.value for s in Scenario}:
        return f"invalid scenario: {run['scenario']!r}"
    if run["shapingMode"] not in {m.value for m in ShapingMode}:
        return f"invalid shapingMode: {run['shapingMode']!r}"
    if run["clockCondition"] not in {c.value for c in ClockCondition}:
        return f"invalid clockCondition: {run['clockCondition']!r}"
    if not _is_bool(run["judged"]):
        return "judged must be a strict boolean"
    if not isinstance(run["observations"], dict):
        return "observations is not a mapping"
    return None


def _check_paired_control_judged(runs: list[dict[str, Any]]) -> str | None:
    """Verify Phase 5 judged-run-set pairing between SC-EE-008 and SC-EE-010."""
    sc008 = [r for r in runs if _run_key(r) == REQUIRED_SC008_KEY]
    sc010 = [r for r in runs if _run_key(r) == REQUIRED_SC010_KEY]
    if not sc008 and not sc010:
        return None
    if len(sc008) != 1 or len(sc010) != 1:
        return f"paired SC-EE-008/SC-EE-010 count mismatch (sc008={len(sc008)}, sc010={len(sc010)})"
    r8, r10 = sc008[0], sc010[0]
    if r8.get("pairedControlRunIdentity") != r10["runIdentity"] or r10.get("pairedControlRunIdentity") != r8["runIdentity"]:
        return "SC-EE-008 and SC-EE-010 pairedControlRunIdentity do not cross-reference each other"
    id8 = r8.get("timedNetworkIdentityRecord")
    id10 = r10.get("timedNetworkIdentityRecord")
    if not isinstance(id8, dict) or not isinstance(id10, dict):
        return "SC-EE-008/SC-EE-010 missing timedNetworkIdentityRecord for pairing check"
    for field in ("commitSha", "gitDiffSha256", "configDigests", "generatedRuntimeDigests", "binaryDigests"):
        v8 = id8.get(field)
        v10 = id10.get(field)
        if not v8 or not v10:
            return f"paired SC-EE-008/SC-EE-010 missing non-empty identity field {field!r}"
        if v8 != v10:
            return f"paired SC-EE-008 and SC-EE-010 differ in non-shaping identity field {field!r}"
    ext8 = id8.get("externalSettings")
    ext10 = id10.get("externalSettings")
    if not isinstance(ext8, dict) or not isinstance(ext10, dict):
        return "paired SC-EE-008/SC-EE-010 missing externalSettings"
    shaping_only_keys = {"shapingMode", "ethernetShapingActive", "activeQdisc"}
    non_shaping_8 = {k: v for k, v in ext8.items() if k not in shaping_only_keys}
    non_shaping_10 = {k: v for k, v in ext10.items() if k not in shaping_only_keys}
    if not non_shaping_8 or non_shaping_8 != non_shaping_10:
        return "paired SC-EE-008 and SC-EE-010 missing or differing in non-shaping externalSettings"
    if ext8.get("ethernetShapingActive") is not True or ext10.get("ethernetShapingActive") is not False:
        return "paired SC-EE-008 must have shaping active and SC-EE-010 shaping inactive"
    return None


def _check_run_judged_preconditions(run: dict[str, Any]) -> tuple[str, str] | None:
    """Return ``(kind, reason)`` where kind is ``'error'`` or ``'inconclusive'`` if run is unjudged."""
    rid = run["runIdentity"]
    if run["judged"] is not True:
        return ("inconclusive", f"{rid}: run marked judged=False")
    obs = run["observations"]
    score_in = obs.get("scoreIngress")
    if not isinstance(score_in, list):
        return ("error", f"{rid}: observations.scoreIngress must be a list")
    if len(score_in) < MIN_JUDGED_COMMANDS:
        return ("inconclusive", f"{rid}: only {len(score_in)} commands (< {MIN_JUDGED_COMMANDS} judged floor)")
    for idx, entry in enumerate(score_in):
        if not isinstance(entry, dict):
            return ("error", f"{rid}: scoreIngress[{idx}] is not a mapping")
        issue_s = entry.get("issueSimS")
        take_s = entry.get("takeSimS")
        if not (_is_num(issue_s) and _is_num(take_s)):
            return ("error", f"{rid}: scoreIngress[{idx}] missing finite issueSimS/takeSimS")
        share_ms = (float(take_s) - float(issue_s)) * 1000.0
        if share_ms > MAX_SCORE_BOUNDARY_DELAY_MS + 1e-6:
            return ("inconclusive", f"{rid}: S-CORE boundary delay {share_ms:.2f} ms > 50 ms at index {idx}")

    checks = run.get("judgedChecks")
    if not isinstance(checks, dict):
        return ("inconclusive", f"{rid}: missing judgedChecks record")
    ratio = checks.get("simToWallRatio")
    if not _is_num(ratio):
        return ("error", f"{rid}: judgedChecks.simToWallRatio must be finite numeric")
    if not (0.98 <= float(ratio) <= 1.02):
        return ("inconclusive", f"{rid}: simToWallRatio {ratio} outside 1:1 wall-clock band [0.98, 1.02]")
    if checks.get("centralClockAnchored") is not True:
        return ("inconclusive", f"{rid}: central node clock not anchored to simulation time")
    if checks.get("competingLoadExecutedAsConfigured") is not True:
        return ("inconclusive", f"{rid}: competing background load profile diverged from configured profile")
    return None


def _preflight_judged_runs(
    runs: Any,
    *,
    case_id: str,
    req_id: str,
    required_set: set[RunKey] | None = None,
    check_pairing: bool = True,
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
            return make_result(case_id, req_id, Outcome.ERROR_EVIDENCE, [f"run[{idx}]: {err}"])
    if required_set is not None:
        present = {_run_key(r) for r in runs}
        missing = sorted(required_set - present)
        if missing:
            desc = ", ".join(f"{r}/{s}/{sh}/{ck}/{f}@{lk}" for r, s, sh, ck, f, lk in missing[:5])
            return make_result(
                case_id,
                req_id,
                Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"incomplete Phase 5 Run set ({len(missing)} missing): {desc}"],
                checked_runs=len(runs),
            )
    for run in runs:
        issue = _check_run_judged_preconditions(run)
        if issue is not None:
            kind, reason = issue
            outcome = Outcome.ERROR_EVIDENCE if kind == "error" else Outcome.INCONCLUSIVE_MISSING_EVIDENCE
            return make_result(case_id, req_id, outcome, [reason], checked_runs=len(runs))
    if check_pairing:
        pair_err = _check_paired_control_judged(runs)
        if pair_err is not None:
            return make_result(
                case_id, req_id, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, [pair_err], checked_runs=len(runs)
            )
    return None


def _validate_fault_affected_seqs(run: dict[str, Any]) -> tuple[str | None, set[int]]:
    """Fail-closed validation of ``observations.faultAffectedSeqs`` against ``faultKind`` (R8)."""
    obs = run["observations"]
    raw = obs.get("faultAffectedSeqs")
    if not isinstance(raw, list) or not all(_is_int(s) and s >= 1 for s in raw):
        return ("faultAffectedSeqs must be list[int >= 1]", set())
    if len(raw) != len(set(raw)):
        return ("faultAffectedSeqs contains duplicate sequence numbers", set())
    fk = str(run.get("faultKind", "none"))
    score_seqs = [int(c["seq"]) for c in obs.get("scoreIngress", []) if isinstance(c, dict) and _is_int(c.get("seq"))]
    max_seq = max(score_seqs) if score_seqs else 0
    if fk == "none":
        if raw:
            return (f"faultKind='none' must have empty faultAffectedSeqs, got {len(raw)} entries", set())
        return (None, set())
    if fk in ("loss", "delay_300ms", "repetition", "corruption"):
        if len(raw) != 1 or (max_seq > 0 and raw[0] > max_seq):
            return (f"single-command fault {fk!r} must name exactly 1 valid sequence, got {raw!r}", set())
        return (None, set(raw))
    if fk == "link_down":
        ordered = sorted(raw)
        if not ordered or ordered[0] < 2:
            return ("link_down faultAffectedSeqs must be non-empty starting at seq >= 2", set())
        expected_suffix = list(range(ordered[0], max_seq + 1)) if max_seq >= ordered[0] else ordered
        if ordered != expected_suffix:
            return (f"link_down faultAffectedSeqs must be a contiguous suffix through seq {max_seq}", set())
        return (None, set(ordered))
    return (f"unknown faultKind {fk!r}", set())


def _reconstruct_actuation_stream(
    run: dict[str, Any],
) -> tuple[str | None, list[dict[str, Any]], float | None, float, float]:
    """Independently simulate Phase 5 validity & >200 ms stop-response rules on ``actuationIngress``.

    Returns ``(error_msg, expected_valid_cmds, expected_stop_ref_s, expected_stop_steer, run_end_s)``.
    ``expected_stop_ref_s`` is ``None`` iff no continuous monotonic absence > 200 ms occurred.
    """
    obs = run["observations"]
    run_start_s = obs.get("runStartSimS")
    run_end_s = obs.get("runEndSimS")
    act_in = obs.get("actuationIngress")
    if not (_is_num(run_start_s) and _is_num(run_end_s)):
        return ("missing finite runStartSimS/runEndSimS", [], None, 0.0, 0.0)
    if not isinstance(act_in, list):
        return ("observations.actuationIngress must be a list", [], None, 0.0, 0.0)
    t_start = float(run_start_s)
    t_end = float(run_end_s)
    if t_end < t_start:
        return ("runEndSimS < runStartSimS", [], None, 0.0, 0.0)

    expected_zone_bus = run["route"] == Route.ZONE_CONTROLLER_ROUTE.value
    ref_seq = 0
    has_valid = False
    last_valid_mono_s = t_start
    last_valid_steer = 0.0
    stop_ref_s: float | None = None
    expected_valid: list[dict[str, Any]] = []

    for idx, frame in enumerate(act_in):
        if not isinstance(frame, dict):
            return (f"actuationIngress[{idx}] is not a mapping", [], None, 0.0, t_end)
        for req_k in ("seq", "steeringAngle", "acceleration", "issueSimS", "checkValue",
                      "arrivalLocalClockSimS", "arrivalMonoSimS", "fromZoneBus"):
            if req_k not in frame:
                return (f"actuationIngress[{idx}] missing field {req_k!r}", [], None, 0.0, t_end)
        if not _is_int(frame["seq"]) or not _is_int(frame["checkValue"]) or not _is_bool(frame["fromZoneBus"]):
            return (f"actuationIngress[{idx}] invalid seq/checkValue/fromZoneBus type", [], None, 0.0, t_end)
        if not (_is_num(frame["arrivalLocalClockSimS"]) and _is_num(frame["arrivalMonoSimS"])):
            return (f"actuationIngress[{idx}] non-finite arrival timestamps", [], None, 0.0, t_end)

        mono_s = float(frame["arrivalMonoSimS"])
        local_s = float(frame["arrivalLocalClockSimS"])
        if stop_ref_s is None and (mono_s - last_valid_mono_s) * 1000.0 > STOP_THRESHOLD_MS + 1e-6:
            stop_ref_s = last_valid_mono_s
        if stop_ref_s is not None:
            continue

        if frame["fromZoneBus"] != expected_zone_bus:
            continue

        finite_fields = (
            _is_num(frame["steeringAngle"])
            and _is_num(frame["acceleration"])
            and _is_num(frame["issueSimS"])
        )
        if not finite_fields:
            continue
        crc_actual = compute_command_crc32(
            acceleration=float(frame["acceleration"]),
            steering_angle=float(frame["steeringAngle"]),
            issue_sim_s=float(frame["issueSimS"]),
            seq=int(frame["seq"]),
        )
        if crc_actual != int(frame["checkValue"]):
            continue
        seq = int(frame["seq"])
        if seq <= ref_seq:
            continue
        prev_ref = ref_seq
        ref_seq = seq
        if seq > prev_ref + 1:
            continue
        age_ms = (local_s - float(frame["issueSimS"])) * 1000.0
        if age_ms < COMMAND_AGE_MIN_MS - 1e-9 or age_ms > COMMAND_AGE_MAX_MS + 1e-9:
            continue

        has_valid = True
        last_valid_mono_s = mono_s
        last_valid_steer = float(frame["steeringAngle"])
        expected_valid.append(
            {
                "seq": seq,
                "steeringAngle": float(frame["steeringAngle"]),
                "acceleration": float(frame["acceleration"]),
                "arrivalMonoSimS": mono_s,
            }
        )

    if stop_ref_s is None and (t_end - last_valid_mono_s) * 1000.0 > STOP_THRESHOLD_MS + 1e-6:
        stop_ref_s = last_valid_mono_s
    return (None, expected_valid, stop_ref_s, last_valid_steer if has_valid else 0.0, t_end)


# ─── VC-EE-011 .. VC-EE-023 evaluators ───


def evaluate_vc_ee_011(
    inspection: dict[str, Any] | None,
    topology: dict[str, Any] | None,
    runs: list[dict[str, Any]] | None = None,
    *,
    require_full_run_set: bool = True,
) -> CaseEvaluationResult:
    """VC-EE-011 / REQ-EE-011: inspect Phase 8 realizations and run configurations."""
    cid, rid = "VC-EE-011", "REQ-EE-011"
    if inspection is None or topology is None:
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["missing realization inspection or topology"]
        )
    if not isinstance(inspection, dict) or not isinstance(topology, dict):
        return make_result(cid, rid, Outcome.ERROR_EVIDENCE, ["inspection and topology must be mappings"])

    required_bools = (
        "phase8TopologyVerified",
        "bothRoutesPresent",
        "shapingElementsPresent",
        "clockSyncElementsOnAllFourNodes",
        "separatedFromSystem2ClockControls",
        "allRunConfigurationsInspected",
        "configurationMismatchFound",
    )
    for k in ("inspectedRealization", "inspectorIdentity"):
        if not isinstance(inspection.get(k), str) or not str(inspection[k]).strip():
            return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, [f"missing inspection.{k}"])
    for k in required_bools:
        if k not in inspection:
            return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, [f"missing inspection.{k}"])
        if not _is_bool(inspection[k]):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"inspection.{k} must be strict bool"])

    failures: list[str] = []
    nodes = topology.get("nodes", [])
    links = topology.get("links", [])
    routes = topology.get("routes", {})
    roles = {r.get("repoPath") for r in topology.get("configurationRoles", []) if isinstance(r, dict)}
    if len(nodes) != 4 or len(links) != 4:
        failures.append(f"topology must hold 4 nodes and 4 links (got {len(nodes)} nodes, {len(links)} links)")
    if set(routes) != {Route.ZONE_CONTROLLER_ROUTE.value, Route.DIRECT_LINK_ROUTE.value}:
        failures.append("topology missing zoneControllerRoute or directLinkRoute")
    if not isinstance(topology.get("shapingProfile"), dict) or not isinstance(topology.get("clockSyncProfile"), dict):
        failures.append("topology missing shapingProfile or clockSyncProfile")
    if not REQUIRED_CONFIG_KEYS.issubset(roles):
        failures.append("topology missing required REQ-EE-023 configurationRoles")

    for k in (
        "phase8TopologyVerified",
        "bothRoutesPresent",
        "shapingElementsPresent",
        "clockSyncElementsOnAllFourNodes",
        "separatedFromSystem2ClockControls",
    ):
        if inspection[k] is not True:
            failures.append(f"inspection.{k} is False")
    if inspection["configurationMismatchFound"] is True:
        failures.append("inspection reported configurationMismatchFound=True")
    if not inspection["allRunConfigurationsInspected"] and not failures:
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["not all run configurations inspected"]
        )

    checked = 0
    if runs is None:
        if require_full_run_set and not failures:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                ["run records are required to inspect timed network configuration across all 24 runs"],
                checked_runs=0,
            )
    else:
        if not isinstance(runs, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, ["runs must be a list"])
        checked = len(runs)
        for run in runs:
            err = _validate_run_base(run)
            if err is not None:
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [err])
        if require_full_run_set:
            present = {_run_key(r) for r in runs}
            missing = sorted(REQUIRED_FULL_RUN_SET - present)
            if missing and not failures:
                return make_result(
                    cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                    [f"incomplete Phase 5 Run set for REQ-EE-011 config inspection ({len(missing)} missing)"],
                    checked_runs=checked,
                )
        for run in runs:
            ident = run.get("timedNetworkIdentityRecord")
            if not isinstance(ident, dict) or not isinstance(ident.get("configDigests"), dict):
                return make_result(
                    cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                    [f"{run['runIdentity']}: missing timedNetworkIdentityRecord.configDigests"],
                    checked_runs=checked,
                )
            if not REQUIRED_CONFIG_KEYS.issubset(set(ident["configDigests"])):
                failures.append(f"{run['runIdentity']}: configDigests missing required roles")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures, checked_runs=checked)
    return make_result(
        cid,
        rid,
        Outcome.PASS_BOUNDED_VERIFICATION,
        ["4-node zonal topology, both routes, Ethernet shaping, and 4-node clock sync verified separate from System 2"],
        checked_runs=checked,
    )


def evaluate_vc_ee_012(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-012 / REQ-EE-012: take driving commands only from the Eclipse S-CORE path."""
    cid, rid = "VC-EE-012", "REQ-EE-012"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    failures: list[str] = []
    for run in runs:
        run_id = run["runIdentity"]
        obs = run["observations"]
        score_in = obs["scoreIngress"]
        allowed_pairs: set[tuple[int, int]] = set()
        allowed_seqs: set[int] = set()
        for idx, rec in enumerate(score_in):
            if rec.get("source") != "eclipse_score":
                failures.append(f"{run_id}: scoreIngress[{idx}] source={rec.get('source')!r} != 'eclipse_score'")
            if not _is_int(rec.get("seq")) or not _is_int(rec.get("checkValue")):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid scoreIngress seq/checkValue"])
            allowed_pairs.add((int(rec["seq"]), int(rec["checkValue"])))
            allowed_seqs.add(int(rec["seq"]))

        is_corrupt_run = run.get("faultKind") == "corruption"
        fa_err, affected_seqs = _validate_fault_affected_seqs(run)
        if fa_err is not None:
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: {fa_err}"])
        for field in ("elementForwards", "actuationIngress"):
            entries = obs.get(field)
            if not isinstance(entries, list):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: {field} must be a list"])
            for idx, item in enumerate(entries):
                if not isinstance(item, dict) or not _is_int(item.get("seq")) or not _is_int(item.get("checkValue")):
                    return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed {field}[{idx}]"])
                if "corruptedFromScore" in item and not _is_bool(item["corruptedFromScore"]):
                    return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: corruptedFromScore must be bool"])
                pair = (int(item["seq"]), int(item["checkValue"]))
                if pair not in allowed_pairs:
                    if (
                        is_corrupt_run
                        and int(item["seq"]) in allowed_seqs
                        and int(item["seq"]) in affected_seqs
                        and item.get("corruptedFromScore") is True
                    ):
                        continue
                    failures.append(f"{run_id}: foreign driving command seq={pair[0]} check={pair[1]} on {field}[{idx}]")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(runs))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"all observed driving commands across {len(runs)} judged runs entered solely from Eclipse S-CORE"],
        checked_runs=len(runs),
    )


def evaluate_vc_ee_013(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-013 / REQ-EE-013: isolate active command route and competing background path."""
    cid, rid = "VC-EE-013", "REQ-EE-013"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    failures: list[str] = []
    for run in runs:
        run_id = run["runIdentity"]
        obs = run["observations"]
        route = run["route"]
        active_set = ROUTE_ELEMENTS[route]
        expected_zone_bus = route == Route.ZONE_CONTROLLER_ROUTE.value

        monitors = obs.get("isolationMonitors")
        if not isinstance(monitors, dict):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: missing observations.isolationMonitors"], checked_runs=len(runs)
            )
        for mkey in ("actuationZoneBgMonitorActive", "otherZoneCmdMonitorActive", "inactiveCanMonitorActive"):
            val = monitors.get(mkey)
            if not _is_bool(val):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: {mkey} must be strict bool"])
            if val is not True:
                return make_result(
                    cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                    [f"{run_id}: isolation monitor {mkey} not proven active"], checked_runs=len(runs)
                )
        for ckey in (
            "otherZoneUnexpectedCommands",
            "inactiveCanUnexpectedCommands",
            "actuationZoneUnexpectedBackground",
            "directCanUnexpectedBackground",
            "actuationEcuUnexpectedBackground",
        ):
            val = monitors.get(ckey)
            if not _is_int(val) or val < 0:
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid monitor count {ckey}"])
            if val > 0:
                failures.append(f"{run_id}: off-path isolation breach {ckey}={val}")

        elem_fwds = obs.get("elementForwards")
        bg_fwds = obs.get("backgroundForwards")
        act_in = obs.get("actuationIngress")
        if not isinstance(elem_fwds, list) or not isinstance(bg_fwds, list) or not isinstance(act_in, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: missing forward/ingress lists"])
        if not elem_fwds:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: empty elementForwards trace"], checked_runs=len(runs)
            )
        is_bb_down = run.get("faultKind") == "link_down" and run.get("targetLink") == "eeTimedEthernetBackbone"
        if not is_bb_down and not bg_fwds:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: empty backgroundForwards trace on non-backbone-loss run"], checked_runs=len(runs)
            )

        for item in elem_fwds:
            el = item.get("element") if isinstance(item, dict) else None
            if el not in active_set:
                failures.append(f"{run_id}: driving command observed on off-route element {el!r}")
        for item in act_in:
            if not isinstance(item, dict) or not _is_bool(item.get("fromZoneBus")):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed actuationIngress"])
            if item["fromZoneBus"] != expected_zone_bus:
                failures.append(f"{run_id}: driving command arrived on inactive CAN bus")
        for item in bg_fwds:
            if not isinstance(item, dict):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed backgroundForwards"])
            if item.get("entryBoundary") != "competing_load_boundary":
                failures.append(f"{run_id}: background packet entryBoundary={item.get('entryBoundary')!r}")
            if item.get("element") not in BACKGROUND_ELEMENTS:
                failures.append(f"{run_id}: background packet observed on forbidden element {item.get('element')!r}")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(runs))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"active command route and background path isolated with active monitors proven across {len(runs)} runs"],
        checked_runs=len(runs),
    )


def evaluate_vc_ee_014(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-014 / REQ-EE-014: carry unaffected commands once, in order, unchanged (shaped or direct)."""
    cid, rid = "VC-EE-014", "REQ-EE-014"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    scoped = [
        r for r in runs
        if r["shapingMode"] == ShapingMode.SHAPED_STRICT_PRIORITY.value
        or r["route"] == Route.DIRECT_LINK_ROUTE.value
    ]
    if not scoped:
        return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["no shaped or direct runs supplied"])

    failures: list[str] = []
    for run in scoped:
        run_id = run["runIdentity"]
        obs = run["observations"]
        fa_err, affected = _validate_fault_affected_seqs(run)
        if fa_err is not None:
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: {fa_err}"])

        for c in obs["scoreIngress"]:
            if not _is_int(c.get("seq")) or not _is_int(c.get("checkValue")):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid scoreIngress seq/checkValue"])
        expected = [c for c in obs["scoreIngress"] if int(c["seq"]) not in affected]
        act_in = obs.get("actuationIngress")
        if not isinstance(act_in, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: actuationIngress must be a list"])
        for c in act_in:
            if not isinstance(c, dict) or not _is_int(c.get("seq")) or not _is_int(c.get("checkValue")):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed actuationIngress entry"])
            if "affectedByFault" in c and not _is_bool(c["affectedByFault"]):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: affectedByFault must be strict bool"])
        actual = [
            c for c in act_in
            if not c.get("affectedByFault", False) and int(c["seq"]) not in affected
        ]
        if len(actual) != len(expected):
            failures.append(
                f"{run_id}: unaffected actuation arrival count {len(actual)} != expected {len(expected)}"
            )
            continue
        for exp_c, act_c in zip(expected, actual):
            if int(exp_c["seq"]) != int(act_c["seq"]) or int(exp_c["checkValue"]) != int(act_c["checkValue"]):
                failures.append(
                    f"{run_id}: seq/checkValue mismatch expected ({exp_c['seq']}, {exp_c['checkValue']}) "
                    f"got ({act_c['seq']}, {act_c['checkValue']})"
                )
                break
            for fk in ("steeringAngle", "acceleration", "issueSimS"):
                if not (_is_num(exp_c.get(fk)) and _is_num(act_c.get(fk))):
                    return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: non-finite {fk}"])
                if abs(float(exp_c[fk]) - float(act_c[fk])) > FLOAT_TOL:
                    failures.append(f"{run_id}: seq={exp_c['seq']} mutated {fk}: {exp_c[fk]} != {act_c[fk]}")
                    break

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(scoped))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"all unaffected commands carried once, in order, and unchanged across {len(scoped)} shaped/direct runs"],
        checked_runs=len(scoped),
    )


def evaluate_vc_ee_015(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-015 / REQ-EE-015: deliver >= 80% offered competing background bytes (non-backbone-loss runs)."""
    cid, rid = "VC-EE-015", "REQ-EE-015"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    scoped = [
        r for r in runs
        if not (r.get("faultKind") == "link_down" and r.get("targetLink") == "eeTimedEthernetBackbone")
    ]
    if not scoped:
        return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["no non-backbone-loss runs supplied"])

    failures: list[str] = []
    for run in scoped:
        run_id = run["runIdentity"]
        bg = run["observations"].get("backgroundTraffic")
        if not isinstance(bg, dict):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: missing observations.backgroundTraffic"], checked_runs=len(scoped)
            )
        offered = bg.get("offeredBytes")
        received = bg.get("receivedAtNonActuationBoundaryBytes")
        if not (_is_int(offered) and _is_int(received)):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: background byte counts must be strict int"])
        if offered <= 0:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: offeredBytes={offered} must be positive"], checked_runs=len(scoped)
            )
        if received < 0 or received > offered:
            return make_result(
                cid, rid, Outcome.ERROR_EVIDENCE,
                [f"{run_id}: impossible background byte counts received={received}, offered={offered}"]
            )
        ratio = received / offered
        if ratio + 1e-12 < MIN_BACKGROUND_CARRIAGE_RATIO:
            failures.append(f"{run_id}: background carriage ratio {ratio:.4f} < 0.80 ({received}/{offered} B)")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(scoped))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"competing background carriage >= 80% across all {len(scoped)} non-backbone-loss judged runs"],
        checked_runs=len(scoped),
    )


def evaluate_vc_ee_016(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-016 / REQ-EE-016: wall-clock carriage delay <= 20 ms (shaped or direct, no 300 ms delay)."""
    cid, rid = "VC-EE-016", "REQ-EE-016"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    scoped = [
        r for r in runs
        if (
            r["shapingMode"] == ShapingMode.SHAPED_STRICT_PRIORITY.value
            or r["route"] == Route.DIRECT_LINK_ROUTE.value
        )
        and r.get("faultKind") != "delay_300ms"
    ]
    if not scoped:
        return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["no eligible runs for VC-EE-016"])

    failures: list[str] = []
    for run in scoped:
        run_id = run["runIdentity"]
        obs = run["observations"]
        fa_err, affected = _validate_fault_affected_seqs(run)
        if fa_err is not None:
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: {fa_err}"])
        expected_unaffected_seqs = {
            int(c["seq"])
            for c in obs["scoreIngress"]
            if _is_int(c.get("seq")) and int(c["seq"]) not in affected
        }
        act_in = obs.get("actuationIngress")
        if not isinstance(act_in, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: actuationIngress must be a list"])
        seen_unaffected: set[int] = set()
        for item in act_in:
            if not isinstance(item, dict) or not _is_int(item.get("seq")):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed actuationIngress entry"])
            if "affectedByFault" in item and not _is_bool(item["affectedByFault"]):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: affectedByFault must be strict bool"])
            if item.get("affectedByFault", False) or int(item["seq"]) in affected:
                continue
            seen_unaffected.add(int(item["seq"]))
            delay = item.get("carriageDelayMs")
            if delay is None:
                return make_result(
                    cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                    [f"{run_id}: missing carriageDelayMs on seq={item['seq']}"], checked_runs=len(scoped)
                )
            if not _is_num(delay) or float(delay) < 0.0:
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid carriageDelayMs={delay!r}"])
            if float(delay) > MAX_CARRIAGE_DELAY_MS + 1e-9:
                failures.append(f"{run_id}: seq={item['seq']} carriageDelayMs={float(delay):.3f} > 20.0 ms")
        missing_unaffected = sorted(expected_unaffected_seqs - seen_unaffected)
        if missing_unaffected:
            failures.append(
                f"{run_id}: {len(missing_unaffected)} unaffected command(s) did not reach actuation (first seq={missing_unaffected[0]})"
            )
        if not seen_unaffected and not failures:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: zero unaffected commands observed"], checked_runs=len(scoped)
            )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(scoped))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"all unaffected commands held <= 20 ms wall-clock carriage delay across {len(scoped)} runs"],
        checked_runs=len(scoped),
    )


def evaluate_vc_ee_017(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-017 / REQ-EE-017: nearest-rank p99 - p50 carriage delay <= 5 ms (fault-free shaped/direct)."""
    cid, rid = "VC-EE-017", "REQ-EE-017"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    scoped = [
        r for r in runs
        if (
            r["shapingMode"] == ShapingMode.SHAPED_STRICT_PRIORITY.value
            or r["route"] == Route.DIRECT_LINK_ROUTE.value
        )
        and r.get("faultKind", "none") == "none"
    ]
    if not scoped:
        return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["no fault-free shaped/direct runs"])

    failures: list[str] = []
    for run in scoped:
        run_id = run["runIdentity"]
        obs = run["observations"]
        score_in = obs["scoreIngress"]
        act_in = obs.get("actuationIngress")
        if not isinstance(act_in, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: actuationIngress must be a list"])
        if len(act_in) != len(score_in):
            failures.append(
                f"{run_id}: fault-free arrival count {len(act_in)} != taken count {len(score_in)}"
            )
            continue
        score_seqs: list[int] = []
        act_seqs: list[int] = []
        delays: list[float] = []
        for s_item, item in zip(score_in, act_in):
            if not isinstance(item, dict) or not _is_int(item.get("seq")) or not _is_int(s_item.get("seq")):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed seq in VC-EE-017"])
            score_seqs.append(int(s_item["seq"]))
            act_seqs.append(int(item["seq"]))
            delay = item.get("carriageDelayMs")
            if delay is None:
                return make_result(
                    cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                    [f"{run_id}: missing carriageDelayMs"], checked_runs=len(scoped)
                )
            if not _is_num(delay) or float(delay) < 0.0:
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid carriageDelayMs={delay!r}"])
            delays.append(float(delay))
        if act_seqs != score_seqs:
            failures.append(f"{run_id}: fault-free arrival sequence list diverges from scoreIngress (duplicate/loss)")
            continue
        p99 = nearest_rank_percentile(delays, 99.0)
        p50 = nearest_rank_percentile(delays, 50.0)
        spread = p99 - p50
        if spread > MAX_DELAY_SPREAD_MS + 1e-9:
            failures.append(
                f"{run_id}: nearest-rank p99-p50 spread {spread:.3f} ms > 5.0 ms (p99={p99:.3f}, p50={p50:.3f})"
            )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(scoped))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"nearest-rank p99 - p50 wall-clock delay spread <= 5 ms across all {len(scoped)} fault-free runs"],
        checked_runs=len(scoped),
    )


def evaluate_vc_ee_018(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-018 / REQ-EE-018: |clock offset| <= 5 ms on all 3 remote nodes (shaped/direct, no link_down/delay/offset)."""
    cid, rid = "VC-EE-018", "REQ-EE-018"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    scoped = [
        r for r in runs
        if (
            r["shapingMode"] == ShapingMode.SHAPED_STRICT_PRIORITY.value
            or r["route"] == Route.DIRECT_LINK_ROUTE.value
        )
        and r["clockCondition"] == ClockCondition.SYNCHRONIZED_BOUNDED_DRIFT.value
        and r.get("faultKind", "none") not in ("link_down", "delay_300ms")
    ]
    if not scoped:
        return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["no synchronized shaped/direct runs"])

    failures: list[str] = []
    for run in scoped:
        run_id = run["runIdentity"]
        offsets = run["observations"].get("nodeClockOffsetsMs")
        if not isinstance(offsets, dict):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: missing observations.nodeClockOffsetsMs"], checked_runs=len(scoped)
            )
        for node in REMOTE_COMPUTE_NODES:
            trace = offsets.get(node)
            if not isinstance(trace, list) or not trace:
                return make_result(
                    cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                    [f"{run_id}: missing/empty clock offset trace for {node}"], checked_runs=len(scoped)
                )
            for idx, val in enumerate(trace):
                if not _is_num(val):
                    return make_result(
                        cid, rid, Outcome.ERROR_EVIDENCE,
                        [f"{run_id}: non-finite clock offset {val!r} on {node}[{idx}]"]
                    )
                if abs(float(val)) > MAX_CLOCK_OFFSET_MS + 1e-9:
                    failures.append(f"{run_id}: {node}[{idx}] offset {float(val):.3f} ms exceeds +/-5.0 ms")
                    break

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(scoped))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"all 3 remote compute nodes kept |clock offset| <= 5 ms across {len(scoped)} synchronized runs"],
        checked_runs=len(scoped),
    )


def evaluate_vc_ee_019(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-019 / REQ-EE-019: apply every qualifying valid command upon arrival check without queued delay."""
    cid, rid = "VC-EE-019", "REQ-EE-019"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    failures: list[str] = []
    for run in runs:
        run_id = run["runIdentity"]
        err, expected_valid, _, _, _ = _reconstruct_actuation_stream(run)
        if err is not None:
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: {err}"])
        outputs = run["observations"].get("actuationOutputs")
        if not isinstance(outputs, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: actuationOutputs must be a list"])
        applied_by_seq: dict[int, dict[str, Any]] = {}
        for out in outputs:
            if not isinstance(out, dict):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed actuationOutput"])
            if out.get("mode") == "valid_command":
                if not _is_int(out.get("seq")) or not _is_num(out.get("appliedSimS")):
                    return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed valid output"])
                s_val = int(out["seq"])
                if s_val in applied_by_seq:
                    failures.append(f"{run_id}: duplicate valid_command output for seq={s_val}")
                    continue
                applied_by_seq[s_val] = out

        for exp in expected_valid:
            seq = exp["seq"]
            act_out = applied_by_seq.get(seq)
            if act_out is None:
                failures.append(f"{run_id}: qualifying valid command seq={seq} was not applied")
                continue
            if not (_is_num(act_out.get("steeringAngle")) and _is_num(act_out.get("acceleration"))):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: non-finite output values"])
            if (
                abs(float(act_out["steeringAngle"]) - exp["steeringAngle"]) > FLOAT_TOL
                or abs(float(act_out["acceleration"]) - exp["acceleration"]) > FLOAT_TOL
            ):
                failures.append(f"{run_id}: applied values for seq={seq} do not match arriving valid command")
                continue
            apply_delay_ms = (float(act_out["appliedSimS"]) - exp["arrivalMonoSimS"]) * 1000.0
            if apply_delay_ms < -1e-6 or apply_delay_ms > MAX_IMMEDIATE_APPLY_DELAY_MS + 1e-6:
                failures.append(
                    f"{run_id}: seq={seq} queued/delayed application ({apply_delay_ms:.3f} ms)"
                )

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(runs))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"every qualifying valid command applied immediately across {len(runs)} judged runs"],
        checked_runs=len(runs),
    )


def evaluate_vc_ee_020(
    inspection: dict[str, Any] | None,
    runs: list[dict[str, Any]],
    *,
    require_full_run_set: bool = True,
) -> CaseEvaluationResult:
    """VC-EE-020 / REQ-EE-020: analyze transit code + Phase 8 realizations + SC-EE-010..012 wire parity."""
    cid, rid = "VC-EE-020", "REQ-EE-020"
    if inspection is None:
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["missing transit-code & realization analysis record"]
        )
    if not isinstance(inspection, dict):
        return make_result(cid, rid, Outcome.ERROR_EVIDENCE, ["inspection must be a mapping"])

    for key in ("transitCodeAnalyzed", "phase8RealizationAnalyzed", "recomputationFound"):
        if key not in inspection:
            return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, [f"missing inspection.{key}"])
        if not _is_bool(inspection[key]):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"inspection.{key} must be strict bool"])

    inspected_els = inspection.get("inspectedTransitElements")
    if not isinstance(inspected_els, list) or not ALL_TRANSIT_ELEMENTS.issubset(set(inspected_els)):
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
            ["inspection.inspectedTransitElements does not cover all route transit elements"],
        )
    if not inspection["transitCodeAnalyzed"] or not inspection["phase8RealizationAnalyzed"]:
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
            ["transit code or Phase 8 realization analysis incomplete"],
        )
    if inspection["recomputationFound"] is True:
        return make_result(
            cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR,
            ["transit-code analysis detected detection-part recomputation"],
        )

    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    scoped_scenarios = {
        Scenario.ZONE_ROUTE_UNSHAPED_CONTROL.value,
        Scenario.CLOCK_SYNC_AND_OFFSET_UNDER_LOAD.value,
        Scenario.FAULT_OR_UNTIMELY_UNDER_LOAD.value,
    }
    scoped = [r for r in runs if r["scenario"] in scoped_scenarios]
    if not scoped:
        return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["no SC-EE-010..012 runs supplied"])

    failures: list[str] = []
    for run in scoped:
        run_id = run["runIdentity"]
        traces = run["observations"].get("transitDetectionParts")
        if not isinstance(traces, list) or not traces:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: missing/empty transitDetectionParts"], checked_runs=len(scoped)
            )
        route_transit_els = ROUTE_ELEMENTS[run["route"]] - {"eeTimedActuationECU"}
        act_in = run["observations"].get("actuationIngress")
        expected_traced_seqs = (
            {int(c["seq"]) for c in act_in if isinstance(c, dict) and _is_int(c.get("seq"))}
            if isinstance(act_in, list)
            else set()
        )
        traced_seqs: set[int] = set()
        saw_corrupted_passthrough = False
        for idx, tr in enumerate(traces):
            if not isinstance(tr, dict):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed transit trace[{idx}]"])
            el = tr.get("element")
            if el not in route_transit_els:
                failures.append(f"{run_id}: transit trace element {el!r} not on active route transit elements")
            in_p = tr.get("inDetectionParts")
            out_p = tr.get("outDetectionParts")
            if not isinstance(in_p, dict) or not isinstance(out_p, dict):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: missing in/outDetectionParts"])
            for fk in ("seq", "checkValue"):
                if not (_is_int(in_p.get(fk)) and _is_int(out_p.get(fk))):
                    return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: non-int transit {fk}"])
                if int(in_p[fk]) != int(out_p[fk]):
                    failures.append(
                        f"{run_id}: {el} mutated {fk} ({in_p[fk]} -> {out_p[fk]})"
                    )
            if not (_is_num(in_p.get("issueSimS")) and _is_num(out_p.get("issueSimS"))):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: non-finite transit issueSimS"])
            if abs(float(in_p["issueSimS"]) - float(out_p["issueSimS"])) > 1e-6:
                failures.append(
                    f"{run_id}: {el} mutated issueSimS ({in_p['issueSimS']} -> {out_p['issueSimS']})"
                )
            if not (_is_bool(in_p.get("crcOk")) and _is_bool(out_p.get("crcOk"))):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: transit crcOk must be strict bool"])
            if in_p["crcOk"] != out_p["crcOk"]:
                failures.append(f"{run_id}: {el} changed crcOk ({in_p['crcOk']} -> {out_p['crcOk']})")
            traced_seqs.add(int(in_p["seq"]))
            if in_p["crcOk"] is False and out_p["crcOk"] is False:
                saw_corrupted_passthrough = True
        if expected_traced_seqs and not expected_traced_seqs.issubset(traced_seqs) and not failures:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: transitDetectionParts missing coverage for {len(expected_traced_seqs - traced_seqs)} arrived seq(s)"],
                checked_runs=len(scoped),
            )
        if (
            run.get("faultKind") == "corruption"
            and run.get("targetLink") == "eeTimedEthernetBackbone"
            and not saw_corrupted_passthrough
        ):
            failures.append(f"{run_id}: backbone corruption run lacked observed bad-CRC passthrough at zone gateway")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(scoped))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"transit-code analysis and SC-EE-010..012 traces ({len(scoped)} runs) prove zero detection-part recomputation"],
        checked_runs=len(scoped),
    )


def evaluate_vc_ee_021(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-021 / REQ-EE-021: pre-stop actuation output matches only last valid applied command (none before first)."""
    cid, rid = "VC-EE-021", "REQ-EE-021"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    failures: list[str] = []
    for run in runs:
        run_id = run["runIdentity"]
        obs = run["observations"]
        pre_first = obs.get("preFirstValidOutputCount")
        if not _is_int(pre_first) or pre_first < 0:
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid preFirstValidOutputCount"])
        if pre_first > 0:
            failures.append(f"{run_id}: {pre_first} actuation output(s) emitted before first valid command")

        err, expected_valid, _, _, _ = _reconstruct_actuation_stream(run)
        if err is not None:
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: {err}"])
        expected_map = {e["seq"]: e for e in expected_valid}
        outputs = obs.get("actuationOutputs")
        if not isinstance(outputs, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: actuationOutputs must be a list"])

        last_seq = 0
        seen_out_seqs: set[int] = set()
        for idx, out in enumerate(outputs):
            if not isinstance(out, dict):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed actuationOutputs[{idx}]"])
            mode = out.get("mode")
            if mode == "stop_response":
                break
            if mode != "valid_command":
                failures.append(f"{run_id}: unexpected pre-stop output mode {mode!r}")
                continue
            seq = out.get("seq")
            if not _is_int(seq) or seq not in expected_map:
                failures.append(f"{run_id}: unauthorized actuation output seq={seq!r} not in valid stream")
                continue
            if seq in seen_out_seqs or seq <= last_seq:
                failures.append(f"{run_id}: duplicate or out-of-order actuation output seq={seq} after {last_seq}")
                continue
            seen_out_seqs.add(seq)
            last_seq = seq
            exp = expected_map[seq]
            if not (_is_num(out.get("steeringAngle")) and _is_num(out.get("acceleration")) and _is_num(out.get("appliedSimS"))):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: non-finite output value/timestamp"])
            if float(out["appliedSimS"]) < exp["arrivalMonoSimS"] - 1e-6:
                failures.append(f"{run_id}: pre-arrival output seq={seq} at {out['appliedSimS']} < {exp['arrivalMonoSimS']}")
            if (
                abs(float(out["steeringAngle"]) - exp["steeringAngle"]) > FLOAT_TOL
                or abs(float(out["acceleration"]) - exp["acceleration"]) > FLOAT_TOL
            ):
                failures.append(f"{run_id}: pre-stop output seq={seq} values diverge from valid command")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(runs))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"pre-stop actuation output matched only last valid applied command across {len(runs)} judged runs"],
        checked_runs=len(runs),
    )


def evaluate_vc_ee_022(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-022 / REQ-EE-022: absence > 200 ms starts 4 m/s^2 stop in (200, 300] ms, holds, no late command, no misfire."""
    cid, rid = "VC-EE-022", "REQ-EE-022"
    pre = _preflight_judged_runs(
        runs, case_id=cid, req_id=rid, required_set=REQUIRED_FULL_RUN_SET if require_full_run_set else None
    )
    if pre is not None:
        return pre

    failures: list[str] = []
    for run in runs:
        run_id = run["runIdentity"]
        err, expected_valid, stop_ref_s, expected_steer, _ = _reconstruct_actuation_stream(run)
        if err is not None:
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: {err}"])
        outputs = run["observations"].get("actuationOutputs")
        if not isinstance(outputs, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: actuationOutputs must be a list"])
        for idx, o in enumerate(outputs):
            if not isinstance(o, dict):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: actuationOutputs[{idx}] not a mapping"])

        stop_indices = [i for i, o in enumerate(outputs) if o.get("mode") == "stop_response"]
        if stop_ref_s is None:
            if stop_indices:
                failures.append(f"{run_id}: stop response misfired when no >200 ms absence occurred")
            continue

        if not stop_indices:
            failures.append(f"{run_id}: missing stop response after >200 ms absence from {stop_ref_s:.3f} s")
            continue

        first_idx = stop_indices[0]
        # REQ-EE-022 (R9): fail if ANY command arriving after those 200 ms was applied
        # even BEFORE stop_response latched (e.g. in (200 ms, stop_onset]).
        expected_valid_seqs = {e["seq"] for e in expected_valid}
        for pre_out in outputs[:first_idx]:
            if pre_out.get("mode") == "valid_command":
                if not _is_num(pre_out.get("appliedSimS")) or not _is_int(pre_out.get("seq")):
                    return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed pre-stop output"])
                if (
                    (float(pre_out["appliedSimS"]) - stop_ref_s) * 1000.0 > STOP_THRESHOLD_MS + 1e-6
                    or int(pre_out["seq"]) not in expected_valid_seqs
                ):
                    failures.append(
                        f"{run_id}: late command seq={pre_out['seq']} applied after 200 ms absence before stop latch"
                    )

        stop_ev = outputs[first_idx]
        if not (
            _is_num(stop_ev.get("appliedSimS"))
            and _is_num(stop_ev.get("acceleration"))
            and _is_num(stop_ev.get("steeringAngle"))
        ):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: malformed stop_response event"])
        onset_ms = (float(stop_ev["appliedSimS"]) - stop_ref_s) * 1000.0
        if onset_ms <= STOP_THRESHOLD_MS + 1e-6 or onset_ms > STOP_UPPER_BOUND_MS + 1e-6:
            failures.append(f"{run_id}: stop onset {onset_ms:.3f} ms outside (200.0, 300.0] ms")
        if abs(float(stop_ev["acceleration"]) - STOP_DECEL_TARGET_MPS2) > STOP_DECEL_TOLERANCE_MPS2 + 1e-6:
            failures.append(
                f"{run_id}: stop deceleration {stop_ev['acceleration']} outside -4.0 +/- 0.2 m/s^2"
            )
        if abs(float(stop_ev["steeringAngle"]) - expected_steer) > FLOAT_TOL:
            failures.append(
                f"{run_id}: stop steering {stop_ev['steeringAngle']} != expected held {expected_steer}"
            )
        # Must hold until run end and apply no command arriving after those 200 ms.
        for later in outputs[first_idx + 1 :]:
            if later.get("mode") != "stop_response":
                failures.append(f"{run_id}: late command applied or stop response released ({later.get('mode')!r})")
                break
            if not (_is_num(later.get("acceleration")) and _is_num(later.get("steeringAngle"))):
                return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: non-finite post-stop setpoint"])
            if (
                abs(float(later["acceleration"]) - STOP_DECEL_TARGET_MPS2) > STOP_DECEL_TOLERANCE_MPS2 + 1e-6
                or abs(float(later["steeringAngle"]) - expected_steer) > FLOAT_TOL
            ):
                failures.append(f"{run_id}: stop response setpoint drifted after latch")
                break

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(runs))
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"stop response triggered in (200, 300] ms, held to run end, and never misfired across {len(runs)} runs"],
        checked_runs=len(runs),
    )


def evaluate_vc_ee_023(
    runs: list[dict[str, Any]], *, require_full_run_set: bool = True
) -> CaseEvaluationResult:
    """VC-EE-023 / REQ-EE-023: startup timed network identity before first command + independent checkout reproduction.

    Note: pairing of SC-EE-008 and SC-EE-010 is a judged-run-set precondition
    and NOT an additional failure clause on REQ-EE-023 (Phase 10a VC-EE-023 doc).
    """
    cid, rid = "VC-EE-023", "REQ-EE-023"
    if not isinstance(runs, list):
        return make_result(cid, rid, Outcome.ERROR_EVIDENCE, ["runs must be a list"])
    if not runs:
        return make_result(cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE, ["no run records supplied"])
    for idx, run in enumerate(runs):
        err = _validate_run_base(run)
        if err is not None:
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"run[{idx}]: {err}"])
    if require_full_run_set:
        present = {_run_key(r) for r in runs}
        missing = sorted(REQUIRED_FULL_RUN_SET - present)
        if missing:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"incomplete Phase 5 Run set ({len(missing)} missing)"], checked_runs=len(runs)
            )

    failures: list[str] = []
    missing_repro: list[str] = []

    for run in runs:
        run_id = run["runIdentity"]
        ident = run.get("timedNetworkIdentityRecord")
        if not isinstance(ident, dict):
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: missing timedNetworkIdentityRecord"], checked_runs=len(runs)
            )
        commit = ident.get("commitSha")
        diff_sha = ident.get("gitDiffSha256")
        if not isinstance(commit, str) or not COMMIT_HEX_RE.match(commit):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid commitSha {commit!r}"])
        if not isinstance(diff_sha, str) or not SHA256_RE.match(diff_sha):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid gitDiffSha256"])

        if ident.get("route") != run["route"]:
            failures.append(f"{run_id}: identity route {ident.get('route')!r} != run route {run['route']!r}")
        if ident.get("shapingMode") != run["shapingMode"]:
            failures.append(
                f"{run_id}: identity shapingMode {ident.get('shapingMode')!r} != {run['shapingMode']!r}"
            )

        # REQ-EE-023 (R10): verify recorded route matches the route ACTUALLY TRAVERSED
        # by the run's commands (elementForwards + actuationIngress.fromZoneBus).
        id_route = ident.get("route")
        if id_route in ROUTE_ELEMENTS:
            allowed_els = ROUTE_ELEMENTS[id_route]
            elem_fwds = run["observations"].get("elementForwards")
            act_in = run["observations"].get("actuationIngress")
            if not isinstance(elem_fwds, list) or not elem_fwds or not isinstance(act_in, list):
                return make_result(
                    cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                    [f"{run_id}: missing traversed command observations for REQ-EE-023 route check"],
                    checked_runs=len(runs),
                )
            for item in elem_fwds:
                if not isinstance(item, dict) or item.get("element") not in allowed_els:
                    failures.append(f"{run_id}: traversed element {item!r} contradicts identity route {id_route!r}")
                    break
            expected_zone_bus = id_route == Route.ZONE_CONTROLLER_ROUTE.value
            for item in act_in:
                if not isinstance(item, dict) or not _is_bool(item.get("fromZoneBus")):
                    return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: invalid actuationIngress.fromZoneBus"])
                if item["fromZoneBus"] != expected_zone_bus:
                    failures.append(f"{run_id}: actuationIngress bus contradicts identity route {id_route!r}")
                    break

        # Must be recorded BEFORE first command of the run.
        score_in = run["observations"].get("scoreIngress")
        if not isinstance(score_in, list) or not score_in:
            return make_result(
                cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
                [f"{run_id}: missing scoreIngress for first-command timestamp check"], checked_runs=len(runs)
            )
        first_take_s = score_in[0].get("takeSimS")
        rec_sim_s = ident.get("recordedSimS")
        if not (_is_num(first_take_s) and _is_num(rec_sim_s)):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: non-finite recordedSimS/takeSimS"])
        if float(rec_sim_s) >= float(first_take_s):
            failures.append(
                f"{run_id}: timed network identity recorded at {rec_sim_s} s, not before first command ({first_take_s} s)"
            )

        nodes = ident.get("startupReadbackNodes")
        if not isinstance(nodes, list):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: startupReadbackNodes must be list"])
        if not set(REMOTE_COMPUTE_NODES).issubset(set(nodes)):
            failures.append(
                f"{run_id}: startupReadbackNodes {nodes!r} missing one or more of {REMOTE_COMPUTE_NODES}"
            )

        cfg_digests = ident.get("configDigests")
        gen_digests = ident.get("generatedRuntimeDigests")
        ext_settings = ident.get("externalSettings")
        if not isinstance(cfg_digests, dict) or not isinstance(gen_digests, dict) or not isinstance(ext_settings, dict):
            return make_result(cid, rid, Outcome.ERROR_EVIDENCE, [f"{run_id}: missing digest/settings mappings"])
        missing_cfg = REQUIRED_CONFIG_KEYS - set(cfg_digests)
        if missing_cfg:
            failures.append(f"{run_id}: configDigests missing {sorted(missing_cfg)}")
        else:
            for k, v in cfg_digests.items():
                if not isinstance(v, str) or not SHA256_RE.match(v):
                    failures.append(f"{run_id}: invalid SHA-256 digest for {k}")
        missing_gen = REQUIRED_RUNTIME_PROJECTION_KEYS - set(gen_digests)
        if missing_gen:
            failures.append(f"{run_id}: generatedRuntimeDigests missing {sorted(missing_gen)}")
        else:
            for k, v in gen_digests.items():
                if not isinstance(v, str) or not SHA256_RE.match(v):
                    failures.append(f"{run_id}: invalid runtime SHA-256 digest for {k}")

        expected_active = run["shapingMode"] == ShapingMode.SHAPED_STRICT_PRIORITY.value
        if ext_settings.get("shapingMode") != run["shapingMode"] or ext_settings.get("ethernetShapingActive") is not expected_active:
            failures.append(f"{run_id}: externalSettings shaping fields mismatch run shapingMode")
        if ext_settings.get("clockCondition") != run["clockCondition"]:
            failures.append(f"{run_id}: externalSettings clockCondition mismatch")
        expected_offset_by_cond = {
            ClockCondition.SYNCHRONIZED_BOUNDED_DRIFT.value: 0.0,
            ClockCondition.OFFSET_INJECTED_PLUS_150_MS.value: 150.0,
            ClockCondition.OFFSET_INJECTED_MINUS_150_MS.value: -150.0,
        }
        exp_off = expected_offset_by_cond[run["clockCondition"]]
        if not _is_num(ext_settings.get("clockOffsetMs")) or abs(float(ext_settings["clockOffsetMs"]) - exp_off) > 1e-6:
            failures.append(f"{run_id}: externalSettings.clockOffsetMs mismatch (expected {exp_off})")
        if not _is_int(ext_settings.get("commandCount")) or ext_settings["commandCount"] != len(score_in):
            failures.append(f"{run_id}: externalSettings.commandCount mismatch")
        if not _is_int(ext_settings.get("commandCadenceMs")) or ext_settings["commandCadenceMs"] != 100:
            failures.append(f"{run_id}: externalSettings.commandCadenceMs != 100")

        repro = ident.get("reproducedByIndependentEngineer")
        repro_match = ident.get("reproducedHashesMatch")
        if not _is_bool(repro) or not _is_bool(repro_match):
            return make_result(
                cid, rid, Outcome.ERROR_EVIDENCE,
                [f"{run_id}: reproducedByIndependentEngineer/reproducedHashesMatch must be strict bool"]
            )
        if repro is False:
            missing_repro.append(run_id)
        elif repro_match is False:
            failures.append(f"{run_id}: independent checkout hash reproduction FAILED")

    if failures:
        return make_result(cid, rid, Outcome.FAIL_OBSERVED_BEHAVIOR, failures[:20], checked_runs=len(runs))
    if missing_repro:
        return make_result(
            cid, rid, Outcome.INCONCLUSIVE_MISSING_EVIDENCE,
            [f"independent checkout reproduction not yet completed for {len(missing_repro)} run(s)"],
            checked_runs=len(runs),
        )
    return make_result(
        cid, rid, Outcome.PASS_BOUNDED_VERIFICATION,
        [f"all {len(runs)} runs recorded startup identity across 3 remote nodes before first command with reproduced digests"],
        checked_runs=len(runs),
    )


def evaluate_all_cases(
    *,
    topology_inspection: dict[str, Any] | None,
    transit_inspection: dict[str, Any] | None,
    topology: dict[str, Any] | None,
    runs: list[dict[str, Any]],
    require_full_run_set: bool = True,
) -> dict[str, CaseEvaluationResult]:
    """Evaluate all thirteen INC-EE-002 verification cases (VC-EE-011..VC-EE-023)."""
    return {
        "VC-EE-011": evaluate_vc_ee_011(
            topology_inspection, topology, runs, require_full_run_set=require_full_run_set
        ),
        "VC-EE-012": evaluate_vc_ee_012(runs, require_full_run_set=require_full_run_set),
        "VC-EE-013": evaluate_vc_ee_013(runs, require_full_run_set=require_full_run_set),
        "VC-EE-014": evaluate_vc_ee_014(runs, require_full_run_set=require_full_run_set),
        "VC-EE-015": evaluate_vc_ee_015(runs, require_full_run_set=require_full_run_set),
        "VC-EE-016": evaluate_vc_ee_016(runs, require_full_run_set=require_full_run_set),
        "VC-EE-017": evaluate_vc_ee_017(runs, require_full_run_set=require_full_run_set),
        "VC-EE-018": evaluate_vc_ee_018(runs, require_full_run_set=require_full_run_set),
        "VC-EE-019": evaluate_vc_ee_019(runs, require_full_run_set=require_full_run_set),
        "VC-EE-020": evaluate_vc_ee_020(transit_inspection, runs, require_full_run_set=require_full_run_set),
        "VC-EE-021": evaluate_vc_ee_021(runs, require_full_run_set=require_full_run_set),
        "VC-EE-022": evaluate_vc_ee_022(runs, require_full_run_set=require_full_run_set),
        "VC-EE-023": evaluate_vc_ee_023(runs, require_full_run_set=require_full_run_set),
    }

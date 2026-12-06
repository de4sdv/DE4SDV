"""Fail-closed deterministic evaluators for all thirteen INC-ODD-001 verification cases (VC-ODD-001..013).

Maps every case outcome strictly through MapODDMonitoringEvidenceOutcomeToVerdict:
  - passBoundedVerification -> pass
  - passBoundedValidation   -> pass (reserved; never emitted here)
  - failObservedBehavior    -> fail
  - errorEvidence           -> error
  - inconclusiveMissingEvidence / blockedTargetRuntime -> inconclusive

Every threshold is read dynamically from the projected highway_corridor.openodd.json and
odd_bench_topology.json — zero hard-coded highway thresholds exist here.
Missing, partial, or unjudged records in the 21-run set always yield inconclusiveMissingEvidence, never pass.
"""

from __future__ import annotations

import json
import math
import re
import struct
from pathlib import Path
from typing import Any

OUTCOME_TO_VERDICT: dict[str, str] = {
    "passBoundedVerification": "pass",
    "passBoundedValidation": "pass",
    "failObservedBehavior": "fail",
    "inconclusiveMissingEvidence": "inconclusive",
    "blockedTargetRuntime": "inconclusive",
    "errorEvidence": "error",
}

STATE_CODE_TO_NAME: dict[int, str] = {
    0: "unknownFailClosed",
    1: "inODD",
    2: "boundaryWarning",
    3: "outOfODD",
}

CAUSE_CODE_TO_NAME: dict[int, str] = {
    0: "startupWarmup",
    1: "nominalInsideEnvelope",
    2: "approachingZoneBoundary",
    3: "outsideRoadwayClass",
    4: "outsideLaneMarkings",
    5: "outsideAuthorizedZone",
    6: "outsidePrecipitation",
    7: "outsideVisibility",
    8: "outsideIllumination",
    9: "outsideEgoSpeed",
    10: "observationInvalid",
    11: "observationStale",
    12: "awaitingDriverRequest",
}

ALL_SC2_ATTRIBUTE_RUNS: tuple[tuple[str, str], ...] = (
    ("sc_odd_002_roadway_class", "outsideRoadwayClass"),
    ("sc_odd_002_lane_markings", "outsideLaneMarkings"),
    ("sc_odd_002_authorized_zone", "outsideAuthorizedZone"),
    ("sc_odd_002_precipitation", "outsidePrecipitation"),
    ("sc_odd_002_visibility", "outsideVisibility"),
    ("sc_odd_002_illumination", "outsideIllumination"),
    ("sc_odd_002_ego_speed", "outsideEgoSpeed"),
)

ALL_SC34_DEPARTURE_RUNS: tuple[tuple[str, str], ...] = (
    ("sc_odd_003_heavy_rain_exit", "outsidePrecipitation"),
    ("sc_odd_003_dense_fog_exit", "outsideVisibility"),
    ("sc_odd_003_night_exit", "outsideIllumination"),
    ("sc_odd_004_overspeed_exit", "outsideEgoSpeed"),
    ("sc_odd_004_zone_boundary_exit", "outsideAuthorizedZone"),
)

ALL_SC5_PREACT_RUNS: tuple[tuple[str, str], ...] = (
    ("sc_odd_005_preact_startup_warmup", "startupWarmup"),
    ("sc_odd_005_preact_invalid_sample", "observationInvalid"),
    ("sc_odd_005_preact_stream_silence", "observationStale"),
)

ALL_SC5_ACTIVE_RUNS: tuple[tuple[str, str], ...] = (
    ("sc_odd_005_active_invalid_sample", "observationInvalid"),
    ("sc_odd_005_active_stream_silence", "observationStale"),
)

ALL_SC6_RECOVERY_RUNS: tuple[str, ...] = (
    "sc_odd_006_clean_recovery_and_manual_reengage",
    "sc_odd_006_interrupted_recovery_timer_reset",
)

FORBIDDEN_COMMITTED_ARTIFACT_SUFFIXES = (".json", ".yaml", ".yml")


def map_outcome_to_verdict(outcome: str) -> str:
    if outcome not in OUTCOME_TO_VERDICT:
        return "error"
    return OUTCOME_TO_VERDICT[outcome]


def _make_result(
    case_id: str,
    req_id: str,
    outcome: str,
    reasons: list[str],
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "caseId": case_id,
        "requirementId": req_id,
        "outcome": outcome,
        "verdict": map_outcome_to_verdict(outcome),
        "reasons": reasons,
        "details": details or {},
    }


def _load_jsonl(path: Path) -> tuple[list[dict[str, Any]] | None, str | None]:
    if not path.is_file():
        return None, f"missing file: {path.name}"
    rows: list[dict[str, Any]] = []
    try:
        for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict):
                return None, f"non-object JSONL entry in {path.name}:{idx}"
            rows.append(obj)
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"malformed JSONL in {path.name}: {exc}"
    return rows, None


def _decode_someip_hex(payload_hex: str) -> tuple[dict[str, Any] | None, str | None]:
    try:
        raw = bytes.fromhex(payload_hex)
    except ValueError as exc:
        return None, f"invalid hex: {exc}"
    if len(raw) != 16:
        return None, f"expected 16-byte SOME/IP payload, got {len(raw)}"
    st_code, cause_code, issue_ms, seq = struct.unpack(">IIII", raw)
    if st_code not in STATE_CODE_TO_NAME or cause_code not in CAUSE_CODE_TO_NAME:
        return None, f"unknown SOME/IP enum codes state={st_code} cause={cause_code}"
    return {
        "compliance_state": STATE_CODE_TO_NAME[st_code],
        "cause": CAUSE_CODE_TO_NAME[cause_code],
        "issue_time_sim_ms": issue_ms,
        "sequence_count": seq,
    }, None


def _extract_openodd_rules(openodd_doc: dict[str, Any]) -> dict[str, Any]:
    modules = openodd_doc["modules"]
    mod = next(iter(modules.values()))
    inc = mod["INCLUDE_AND"]
    sup = openodd_doc["runtime_supervision"]
    return {
        "allowed_roadway": set(inc["scenery.roadway_class"]),
        "allowed_lane": set(inc["scenery.lane_marking_state"]),
        "allowed_zone": set(inc["scenery.operational_zone_status"]),
        "boundary_zone": mod["boundary_warning_condition"]["scenery.operational_zone_status"],
        "allowed_precip": set(inc["environmental_conditions.precipitation"]),
        "min_vis_m": float(inc["environmental_conditions.visibility_range_m"]["value"]),
        "allowed_illum": set(inc["environmental_conditions.illumination"]),
        "max_speed_kmh": float(inc["dynamic_elements.ego_speed_kmh"]["value"]),
        "req_health": inc["internal_preconditions.perception_health"][0],
        "startup_state": sup["startup_compliance_state"],
        "freshness_ms": int(sup["freshness_ceiling_ms"]),
        "rec_min_ms": int(sup["recovery_window_min_ms"]),
        "rec_max_ms": int(sup["recovery_window_max_ms"]),
        "cadence_ms": int(sup["cod_cadence_ms"]),
        "deadlines_ms": dict(sup["deadlines_ms"]),
    }


def _latest_assessment_at_or_before(assess_rows: list[dict[str, Any]], t: float) -> dict[str, Any] | None:
    latest: dict[str, Any] | None = None
    for a in assess_rows:
        at = float(a["sim_time_s"])
        if at <= t + 1e-6:
            latest = a
        else:
            break
    return latest


def _latest_assessment_strictly_before(assess_rows: list[dict[str, Any]], t: float) -> dict[str, Any] | None:
    latest: dict[str, Any] | None = None
    for a in assess_rows:
        at = float(a["sim_time_s"])
        if at < t - 1e-6:
            latest = a
        else:
            break
    return latest


def _oracle_expected_assessments(
    onboard_rows: list[dict[str, Any]],
    external_rows: list[dict[str, Any]],
    assess_rows: list[dict[str, Any]],
    rules: dict[str, Any],
) -> list[tuple[float, str, str, float]]:
    """Independent Python oracle reproducing restrictive ODD + freshness + recovery rules.

    Advances onboard/external pointers to the latest sample with ``sample_sim_t <= eval_t``
    so off-tick and non-aligned stream arrivals are evaluated identically to the monitor core.
    Returns ``(eval_t, expected_state, expected_cause, sample_receipt_s)`` tuples.
    """
    ob_idx = 0
    ex_idx = 0
    latest_ob: dict[str, Any] | None = None
    latest_ex: dict[str, Any] | None = None

    state = rules["startup_state"]
    cause = "startupWarmup"
    rec_start: float | None = None
    out: list[tuple[float, str, str, float]] = []
    eps = 1e-6

    for a in assess_rows:
        t = round(float(a["sim_time_s"]), 6)
        consumed_receipts: list[float] = []
        while ob_idx < len(onboard_rows) and float(onboard_rows[ob_idx]["sim_time_s"]) <= t + eps:
            latest_ob = onboard_rows[ob_idx]
            consumed_receipts.append(float(latest_ob.get("receipt_time_s", latest_ob["sim_time_s"])))
            ob_idx += 1
        while ex_idx < len(external_rows) and float(external_rows[ex_idx]["sim_time_s"]) <= t + eps:
            latest_ex = external_rows[ex_idx]
            consumed_receipts.append(float(latest_ex.get("receipt_time_s", latest_ex["sim_time_s"])))
            ex_idx += 1

        receipt_s = max(consumed_receipts) if consumed_receipts else t

        if latest_ob is None or latest_ex is None:
            rec_start = None
            state, cause = "unknownFailClosed", "startupWarmup"
            out.append((t, state, cause, receipt_s))
            continue

        ob_ok = (
            bool(latest_ob.get("sample_valid"))
            and math.isfinite(float(latest_ob.get("ego_speed_kmh", -1.0)))
            and float(latest_ob["ego_speed_kmh"]) >= 0.0
            and math.isfinite(float(latest_ob.get("sample_time_s", -1.0)))
            and float(latest_ob["sample_time_s"]) >= 0.0
            and latest_ob.get("lane_marking_state") != "unknown"
            and latest_ob.get("perception_health") == rules["req_health"]
        )
        ex_ok = (
            bool(latest_ex.get("sample_valid"))
            and math.isfinite(float(latest_ex.get("visibility_range_m", -1.0)))
            and float(latest_ex["visibility_range_m"]) >= 0.0
            and math.isfinite(float(latest_ex.get("sample_time_s", -1.0)))
            and float(latest_ex["sample_time_s"]) >= 0.0
            and latest_ex.get("roadway_class") != "unknown"
            and latest_ex.get("zone_status") != "unknown"
            and latest_ex.get("precipitation") != "unknown"
            and latest_ex.get("illumination") != "unknown"
        )
        age_ob_ms = (t - float(latest_ob["sample_time_s"])) * 1000.0
        age_ex_ms = (t - float(latest_ex["sample_time_s"])) * 1000.0
        worst_age = max(age_ob_ms, age_ex_ms)

        if not ob_ok or not ex_ok or age_ob_ms < -eps or age_ex_ms < -eps:
            rec_start = None
            state, cause = "unknownFailClosed", "observationInvalid"
            out.append((t, state, cause, receipt_s))
            continue
        if worst_age > rules["freshness_ms"] + eps:
            rec_start = None
            state, cause = "unknownFailClosed", "observationStale"
            out.append((t, state, cause, receipt_s))
            continue

        viol: str | None = None
        if latest_ex["roadway_class"] not in rules["allowed_roadway"]:
            viol = "outsideRoadwayClass"
        elif latest_ob["lane_marking_state"] not in rules["allowed_lane"]:
            viol = "outsideLaneMarkings"
        elif latest_ex["zone_status"] not in rules["allowed_zone"]:
            viol = "outsideAuthorizedZone"
        elif latest_ex["precipitation"] not in rules["allowed_precip"]:
            viol = "outsidePrecipitation"
        elif float(latest_ex["visibility_range_m"]) + 1e-9 < rules["min_vis_m"]:
            viol = "outsideVisibility"
        elif latest_ex["illumination"] not in rules["allowed_illum"]:
            viol = "outsideIllumination"
        elif float(latest_ob["ego_speed_kmh"]) > rules["max_speed_kmh"] + 1e-9:
            viol = "outsideEgoSpeed"

        if viol is not None:
            rec_start = None
            state, cause = "outOfODD", viol
            out.append((t, state, cause, receipt_s))
            continue

        approaching = latest_ex["zone_status"] == rules["boundary_zone"]
        elig_state = "boundaryWarning" if approaching else "inODD"
        elig_cause = "approachingZoneBoundary" if approaching else "nominalInsideEnvelope"
        if state in ("unknownFailClosed", "outOfODD"):
            if rec_start is None:
                rec_start = t
            if (t - rec_start) * 1000.0 + eps >= rules["rec_min_ms"]:
                state, cause = elig_state, elig_cause
                rec_start = None
        else:
            state, cause = elig_state, elig_cause
        out.append((t, state, cause, receipt_s))

    return out


def _numeric_literal_pattern_for_value(val: int | float) -> str:
    if float(val).is_integer():
        return rf"{int(val)}(?:\.0+)?[uUlLfF]*"
    return rf"{re.escape(str(val))}[fFlL]*"


def _strip_hash_comments(text: str) -> str:
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))


def inspect_monitor_realization_static(repo_root: Path, topology: dict[str, Any]) -> dict[str, Any]:
    """Produce RetainedODDMonitoringRealizationInspection by dynamically inspecting all System 1/gate/IVI artifacts."""
    bench_root = repo_root / "implementation" / "odd-monitoring-bench"
    source_dirs = [
        bench_root / "contracts" / "include",
        bench_root / "monitor" / "include",
        bench_root / "monitor" / "src",
        bench_root / "candidate-gate" / "include",
    ]
    scanned_files: list[str] = []
    hardcoded_hits: list[str] = []
    aebs_hits: list[str] = []
    parallel_hits: list[str] = []

    rs = topology["projectedRulesetSpec"]
    threshold_vals = [
        rs["minVisibilityRangeMeters"],
        rs["maxEgoSpeedKmh"],
        rs["freshnessCeilingMs"],
        rs["recoveryWindowMinimumMs"],
        rs["recoveryWindowMaximumMs"],
    ]
    threshold_alts = "|".join(_numeric_literal_pattern_for_value(v) for v in threshold_vals)
    threshold_pattern = re.compile(rf"(?<![0-9A-Za-z_.])(?:{threshold_alts})(?![0-9A-Za-z_.])")

    forbidden_svcs = [str(s) for s in topology["harnessBinding"]["forbiddenMonitorWriteServiceIds"]]
    forbidden_someip = [s.lower() for s in topology["harnessBinding"]["forbiddenMonitorWriteSomeIpHex"]]
    cw_unit = str(topology["guestNotification"]["collisionWarningServiceUnit"])

    svc_pattern = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in forbidden_svcs) + r")\b")
    someip_pattern = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in forbidden_someip) + r")\b", re.I)
    forbidden_token_pattern = re.compile(
        r"(?:" + "|".join(re.escape(tok) for tok in (cw_unit, "CollisionWarningRequest")) + r"|\baebs\b)",
        re.I,
    )

    for sdir in source_dirs:
        if not sdir.is_dir():
            continue
        for fpath in sorted(sdir.rglob("*")):
            if not fpath.is_file() or fpath.suffix not in (".h", ".hpp", ".cpp"):
                continue
            rel = fpath.relative_to(repo_root).as_posix()
            scanned_files.append(rel)
            raw = fpath.read_text(encoding="utf-8")
            # Strip comments; keep string literals in `code` for forbidden AEBS/channel scans,
            # strip string literals in `code_no_str` for numeric threshold scans.
            code = re.sub(r"/\*.*?\*/", " ", raw, flags=re.S)
            code = re.sub(r"//.*", " ", code)
            code_no_str = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)

            for m in threshold_pattern.finditer(code_no_str):
                hardcoded_hits.append(f"{rel}: literal {m.group(0)}")
            for m in svc_pattern.finditer(code_no_str):
                aebs_hits.append(f"{rel}: forbidden service id {m.group(0)}")
            for m in someip_pattern.finditer(code):
                aebs_hits.append(f"{rel}: forbidden someip id {m.group(0)}")
            for m in forbidden_token_pattern.finditer(code):
                aebs_hits.append(f"{rel}: forbidden AEBS/warning token {m.group(0)!r}")
            if "highway_corridor.openodd.yaml" in raw or "odd_monitor_ruleset.json" in raw:
                parallel_hits.append(f"{rel}: forbidden parallel ODD artifact reference")

    # Also inspect the on-disk bench directory for stray committed JSON/YAML files outside evidence/.
    if bench_root.is_dir():
        for fpath in sorted(bench_root.rglob("*")):
            if not fpath.is_file():
                continue
            rel_bench = fpath.relative_to(bench_root)
            if rel_bench.parts and rel_bench.parts[0] == "evidence":
                continue
            if fpath.suffix.lower() in FORBIDDEN_COMMITTED_ARTIFACT_SUFFIXES:
                parallel_hits.append(f"{fpath.relative_to(repo_root).as_posix()}: stray committed declarative file")

    # Dynamically verify the Eclipse S-CORE / SOME/IP / AAOS SDV Core realization path artifacts.
    score_path_missing: list[str] = []
    build_bazel = bench_root / "BUILD.bazel"
    if not build_bazel.is_file():
        score_path_missing.append("missing BUILD.bazel")
    else:
        btxt = build_bazel.read_text(encoding="utf-8")
        for target in ("odd_ruleset_identity_score_main", "odd_compliance_monitor_score_main"):
            if target not in btxt:
                score_path_missing.append(f"BUILD.bazel missing target {target}")
    for main_cpp in (
        bench_root / "monitor" / "src" / "odd_ruleset_identity_score_main.cpp",
        bench_root / "monitor" / "src" / "odd_compliance_monitor_score_main.cpp",
    ):
        if not main_cpp.is_file():
            score_path_missing.append(f"missing {main_cpp.name}")
    proto_file = bench_root / "ivi-status" / "contract" / "de4sdv_odd_monitor_status_notification.proto"
    if not proto_file.is_file() or "MonitorStatusNotification" not in proto_file.read_text(encoding="utf-8"):
        score_path_missing.append("missing or invalid MonitorStatusNotification .proto")
    tdef_file = bench_root / "ivi-status" / "interop" / "someip_type_definition.textproto"
    if not tdef_file.is_file() or "length_field_size: ZERO" not in tdef_file.read_text(encoding="utf-8"):
        score_path_missing.append("missing or invalid someip_type_definition.textproto")
    for script_path in (
        bench_root / "ivi-status" / "scripts" / "gen_odd_someip_vsidl.py",
        bench_root / "ivi-status" / "scripts" / "stage_sdv_core_odd_interop.sh",
    ):
        if not script_path.is_file():
            score_path_missing.append(f"missing {script_path.name}")
    broker_acl_file = bench_root / "ivi-status" / "interop" / "acl" / "broker_acl_append.textproto"
    if not broker_acl_file.is_file():
        score_path_missing.append("missing broker_acl_append.textproto")
    else:
        b_acl = _strip_hash_comments(broker_acl_file.read_text(encoding="utf-8"))
        if (
            "publisher {" not in b_acl
            or f'topic: "{topology["guestNotification"]["dataTunnelServiceUnit"]}"' not in b_acl
            or f'message: "{topology["guestNotification"]["dataTunnelTopic"]}"' not in b_acl
        ):
            score_path_missing.append("invalid broker_acl_append.textproto")
    ivi_acl_file = bench_root / "ivi-status" / "interop" / "acl" / "ivi_odd_status_subscriber.textproto"
    if not ivi_acl_file.is_file():
        score_path_missing.append("missing ivi_odd_status_subscriber.textproto")
    else:
        i_acl = _strip_hash_comments(ivi_acl_file.read_text(encoding="utf-8"))
        if "permission: SUBSCRIBE" not in i_acl or "permission: PUBLISH" in i_acl:
            score_path_missing.append("invalid one-way ivi_odd_status_subscriber.textproto")

    return {
        "configurationIdentity": topology["configurationId"],
        "receiptSha256": topology["receiptSha256"],
        "modelRevision": topology["modelGitCommit"],
        "inspectedRealization": (
            "ODDMonitoringPhysicalSystem, ODDComplianceMonitorSoftwareRealization, "
            "ODDRulesetAndIdentityService, ODDComplianceMonitorSCOREApplication, "
            "ODDObservationIngressModule, ODDComplianceEngineModule, "
            "ODDEngagementGateModule, ODDStatusPublisherModule, "
            "ODDEngagementGateConsumer"
        ),
        "inspectorIdentity": "de4sdv-static-realization-inspector",
        "claimBoundary": "Static source inspection for ODD-CONFIG-001 only; makes no safety or SOTIF claim.",
        "scannedFiles": scanned_files,
        "zeroHardcodedThresholdOverrides": (len(hardcoded_hits) == 0 and len(scanned_files) >= 6),
        "hardcodedOverrideHits": hardcoded_hits,
        "zeroParallelOddCopies": (len(parallel_hits) == 0),
        "parallelOddCopyHits": parallel_hits,
        "zeroAebsStaticInterfaces": (len(aebs_hits) == 0 and len(scanned_files) >= 6),
        "aebsStaticHits": aebs_hits,
        "scorePathRealized": (len(score_path_missing) == 0),
        "scorePathMissing": score_path_missing,
    }


def _load_and_check_run(
    run_dir: Path,
    run_meta: dict[str, Any],
    topology: dict[str, Any],
    rules: dict[str, Any],
) -> tuple[dict[str, Any] | None, str, str]:
    """Load all logs for one run and check judged-run eligibility.

    Returns ``(loaded_run_or_None, status, reason)`` where status is one of:
    ``"judged"``, ``"inconclusive"``, ``"error"``.
    """
    if not run_dir.is_dir():
        return None, "inconclusive", f"missing run directory for {run_meta['run_key']}"

    id_path = run_dir / "odd_run_identity.json"
    if not id_path.is_file():
        return None, "inconclusive", f"{run_meta['run_key']}: missing odd_run_identity.json"
    try:
        identity = json.loads(id_path.read_text(encoding="utf-8"))
        if not isinstance(identity, dict):
            return None, "error", f"{run_meta['run_key']}: odd_run_identity.json is not a JSON object"
    except (OSError, json.JSONDecodeError) as exc:
        return None, "error", f"{run_meta['run_key']}: malformed odd_run_identity.json ({exc})"

    required_logs = {
        "ruleset_7420": "mw_com_7420_ruleset.jsonl",
        "onboard_7421": "mw_com_7421_onboard.jsonl",
        "external_7422": "mw_com_7422_external.jsonl",
        "activation_7425": "mw_com_7425_activation.jsonl",
        "assessments": "inproc_assessments.jsonl",
        "gates_7423": "mw_com_7423_engagement_gate.jsonl",
        "status_7424": "mw_com_7424_status_notification.jsonl",
        "someip_0x4df4": "someip_0x4df4_frames.jsonl",
    }
    loaded: dict[str, list[dict[str, Any]]] = {}
    for k, fname in required_logs.items():
        rows, err = _load_jsonl(run_dir / fname)
        if err is not None:
            kind = "inconclusive" if err.startswith("missing file:") else "error"
            return None, kind, f"{run_meta['run_key']}: {err}"
        assert rows is not None
        loaded[k] = rows

    # Configuration & receipt binding check.
    if identity.get("configuration_identity") != topology["configurationId"]:
        return None, "inconclusive", f"{run_meta['run_key']}: configuration_identity mismatch"
    if identity.get("receipt_sha256") != topology["receiptSha256"]:
        return None, "inconclusive", f"{run_meta['run_key']}: receipt_sha256 mismatch"

    # Non-empty assessments and monotonic simulation timestamps on all traces.
    assess = loaded["assessments"]
    if not assess:
        return None, "inconclusive", f"{run_meta['run_key']}: empty inproc_assessments.jsonl"

    for log_name, rows in loaded.items():
        prev_t = -1.0
        for row in rows:
            if "sim_time_s" not in row or isinstance(row["sim_time_s"], bool) or not isinstance(row["sim_time_s"], (int, float)):
                return None, "inconclusive", f"{run_meta['run_key']}: missing sim_time_s in {log_name}"
            t = float(row["sim_time_s"])
            if not math.isfinite(t) or t < prev_t - 1e-9:
                return None, "inconclusive", f"{run_meta['run_key']}: non-monotonic sim_time_s in {log_name}"
            prev_t = t

    # 100 ms COD cadence compliance (full run for normal runs; pre-fault interval up to fault_start_s for silence runs).
    cadence_s = rules["cadence_ms"] / 1000.0
    if run_meta.get("silence_fault_run", False):
        fault_start = float(run_meta["fault_start_s"])
        for stream_key in ("onboard_7421", "external_7422"):
            pre_times = [float(r["sim_time_s"]) for r in loaded[stream_key] if float(r["sim_time_s"]) <= fault_start + 1e-6]
            if len(pre_times) < 2:
                return None, "inconclusive", f"{run_meta['run_key']}: insufficient pre-silence samples in {stream_key}"
            if abs(pre_times[-1] - fault_start) > 0.002:
                return None, "inconclusive", (
                    f"{run_meta['run_key']}: {stream_key} last pre-silence sample {pre_times[-1]:.3f} s != fault_start {fault_start:.3f} s"
                )
            for a_t, b_t in zip(pre_times, pre_times[1:]):
                dt = b_t - a_t
                if abs(dt - cadence_s) > 0.002:
                    return None, "inconclusive", (
                        f"{run_meta['run_key']}: pre-silence {stream_key} cadence {dt:.4f} s violates {cadence_s:.3f} s"
                    )
    else:
        for stream_key in ("onboard_7421", "external_7422"):
            times = [float(r["sim_time_s"]) for r in loaded[stream_key]]
            if len(times) < 2:
                return None, "inconclusive", f"{run_meta['run_key']}: insufficient samples in {stream_key}"
            for a_t, b_t in zip(times, times[1:]):
                dt = b_t - a_t
                if abs(dt - cadence_s) > 0.002:
                    return None, "inconclusive", (
                        f"{run_meta['run_key']}: {stream_key} cadence {dt:.4f} s violates {cadence_s:.3f} s"
                    )

    # Active-fault runs must complete startup recovery and engage assistance before fault starts.
    if run_meta.get("active_fault_run", False):
        fault_start = float(run_meta["fault_start_s"])
        permits_before = [
            g for g in loaded["gates_7423"]
            if g.get("gate_kind") == "permit" and float(g["sim_time_s"]) < fault_start - 1e-6
        ]
        if not permits_before:
            return None, "inconclusive", (
                f"{run_meta['run_key']}: active fault at {fault_start} s started before assistance engagement"
            )
        last_permit_t = float(permits_before[-1]["issue_time_s"])
        a_at_permit = _latest_assessment_at_or_before(assess, last_permit_t)
        if a_at_permit is None or a_at_permit.get("startup_recovery_complete") is not True:
            return None, "inconclusive", (
                f"{run_meta['run_key']}: permit at {last_permit_t} s occurred before startup recovery completed"
            )
        engaged_before_fault = any(
            a.get("startup_recovery_complete") is True
            and a.get("assistance_active") is True
            and last_permit_t - 1e-6 <= float(a["sim_time_s"]) < fault_start - 1e-6
            for a in assess
        )
        if not engaged_before_fault:
            return None, "inconclusive", (
                f"{run_meta['run_key']}: active assistance was never established before fault at {fault_start} s"
            )

    # Post-event tail duration: >= 1.0 s past final event, and >= 4.0 s past return inside bounds in SC-ODD-006.
    final_t = float(assess[-1]["sim_time_s"])
    last_event_s = float(run_meta["last_event_s"])
    min_post_tail = float(topology["minPostEventTailSeconds"])
    if final_t - last_event_s + 1e-6 < min_post_tail:
        return None, "inconclusive", (
            f"{run_meta['run_key']}: post-event tail {final_t - last_event_s:.2f} s < {min_post_tail:.2f} s"
        )
    if run_meta.get("recovery_run", False):
        ret_s = float(run_meta["return_inside_bounds_s"])
        min_rec_tail = float(topology["minRecoveryTailSeconds"])
        if final_t - ret_s + 1e-6 < min_rec_tail:
            return None, "inconclusive", (
                f"{run_meta['run_key']}: SC-ODD-006 recovery tail {final_t - ret_s:.2f} s < {min_rec_tail:.2f} s"
            )

    return {
        "meta": run_meta,
        "identity": identity,
        "logs": loaded,
    }, "judged", "ok"


def evaluate_campaign(
    *,
    campaign_dir: Path,
    topology: dict[str, Any],
    openodd_doc: dict[str, Any],
    expected_openodd_sha256: str,
    inspection: dict[str, Any] | None,
    expected_runtime_settings: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Evaluate all thirteen verification cases VC-ODD-001..VC-ODD-013 fail-closed.

    Enforces the Phase 5/10a judged run-set rule: every scenario run in the 21-run set
    must be a judged run before ANY VC-ODD-001..013 case can pass.
    """
    rules = _extract_openodd_rules(openodd_doc)
    manifest_path = campaign_dir / "campaign_manifest.json"
    if not manifest_path.is_file():
        return _all_cases_uniform(
            "inconclusiveMissingEvidence",
            [f"missing campaign_manifest.json under {campaign_dir}"],
        )
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict) or not isinstance(manifest.get("runs"), list):
            return _all_cases_uniform("errorEvidence", ["malformed campaign_manifest.json"])
    except (OSError, json.JSONDecodeError) as exc:
        return _all_cases_uniform("errorEvidence", [f"unreadable campaign_manifest.json: {exc}"])

    scheduled_keys = list(topology["campaignSchedule"]["judgedRunKeys"])
    runs_by_key: dict[str, dict[str, Any]] = {}
    inconclusive_reasons: list[str] = []
    error_reasons: list[str] = []

    manifest_runs = {r["run_key"]: r for r in manifest["runs"] if isinstance(r, dict) and "run_key" in r}
    for key in scheduled_keys:
        if key not in manifest_runs:
            inconclusive_reasons.append(f"missing scheduled run {key}")
            continue
        rmeta = manifest_runs[key]
        run_dir = campaign_dir / rmeta.get("run_dir", key)
        loaded, status, reason = _load_and_check_run(run_dir, rmeta, topology, rules)
        if status == "error":
            error_reasons.append(reason)
        elif status != "judged" or loaded is None:
            inconclusive_reasons.append(reason)
        else:
            runs_by_key[key] = loaded

    all_keys = scheduled_keys

    def _run_set_gate(*, require_inspection: bool = False) -> tuple[str | None, list[str]]:
        if error_reasons:
            return "errorEvidence", list(error_reasons)
        if inconclusive_reasons:
            return "inconclusiveMissingEvidence", list(inconclusive_reasons)
        missing_keys = [k for k in all_keys if k not in runs_by_key]
        if missing_keys:
            return "inconclusiveMissingEvidence", [f"unjudged run(s) in 21-run set: {missing_keys}"]
        if require_inspection and not inspection:
            return "inconclusiveMissingEvidence", ["missing RetainedODDMonitoringRealizationInspection record"]
        return None, []

    sc1_keys = [k for k in all_keys if k.startswith("sc_odd_001_")]
    sc34_keys = [k for k in all_keys if k.startswith(("sc_odd_003_", "sc_odd_004_"))]
    sc5_act_keys = [k for k in all_keys if k.startswith("sc_odd_005_active_")]
    sc6_keys = [k for k in all_keys if k.startswith("sc_odd_006_")]

    cases: list[dict[str, Any]] = []

    # ─── VC-ODD-001 (REQ-ODD-001): Projected ruleset only, zero overrides, zero parallel copies ───
    st, rsns = _run_set_gate(require_inspection=True)
    if st:
        cases.append(_make_result("VC-ODD-001", "REQ-ODD-001", st, rsns))
    else:
        assert inspection is not None
        fails: list[str] = []
        if not inspection.get("zeroHardcodedThresholdOverrides"):
            fails.append(f"hard-coded overrides detected: {inspection.get('hardcodedOverrideHits')}")
        if not inspection.get("zeroParallelOddCopies"):
            fails.append(f"parallel ODD copy detected: {inspection.get('parallelOddCopyHits')}")
        for key in all_keys:
            run = runs_by_key[key]
            ident = run["identity"]
            if ident.get("openodd_artifact_name") != "highway_corridor.openodd.json":
                fails.append(f"{key}: wrong openodd_artifact_name {ident.get('openodd_artifact_name')!r}")
            if ident.get("openodd_sha256") != expected_openodd_sha256:
                fails.append(f"{key}: openodd_sha256 drift vs ADR 0011 export")
            r7420 = run["logs"]["ruleset_7420"]
            if not r7420 or any(e.get("openodd_sha256") != expected_openodd_sha256 for e in r7420):
                fails.append(f"{key}: mw::com 7420 missing or mismatched openodd_sha256")
        cases.append(_make_result(
            "VC-ODD-001", "REQ-ODD-001",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"Verified zero overrides, zero parallel copies, and exact SHA-256 across {len(all_keys)} runs."],
        ))

    # ─── VC-ODD-002 (REQ-ODD-002): Every COD sample -> exact monitor state <= 100 ms (1:1 cardinality) ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-002", "REQ-ODD-002", st, rsns))
    else:
        fails = []
        eval_max_ms = rules["deadlines_ms"]["evaluation_max_ms"]
        cadence_s = rules["cadence_ms"] / 1000.0
        total_samples = 0
        for key in all_keys:
            run = runs_by_key[key]
            logs = run["logs"]
            assess = logs["assessments"]
            assess_ticks = [round(float(a["sim_time_s"]), 6) for a in assess]
            if len(assess_ticks) != len(set(assess_ticks)):
                fails.append(f"{key}: duplicate assessment sim_time_s entries detected")
                continue
            assess_tick_set = set(assess_ticks)
            sample_ticks = {round(float(r["sim_time_s"]), 6) for r in logs["onboard_7421"]} | {
                round(float(r["sim_time_s"]), 6) for r in logs["external_7422"]
            }
            missing_ticks = sorted(sample_ticks - assess_tick_set)
            if missing_ticks:
                fails.append(f"{key}: dropped assessment(s) for COD sample tick(s) {missing_ticks[:5]}")
                continue
            if not run["meta"].get("silence_fault_run", False):
                extra_ticks = sorted(assess_tick_set - sample_ticks)
                if extra_ticks:
                    fails.append(f"{key}: extra off-tick assessment(s) without COD sample {extra_ticks[:5]}")
                    continue
            else:
                for t_a, t_b in zip(assess_ticks, assess_ticks[1:]):
                    if (t_b - t_a) > cadence_s + 0.002:
                        fails.append(f"{key}: assessment gap {t_b - t_a:.4f} s > {cadence_s:.3f} s during silence run")
                        break
            expected = _oracle_expected_assessments(logs["onboard_7421"], logs["external_7422"], assess, rules)
            for row, (exp_t, exp_state, exp_cause, receipt_s) in zip(assess, expected):
                total_samples += 1
                eval_t = float(row["evaluation_time_s"])
                if not math.isfinite(eval_t):
                    fails.append(f"{key}@{exp_t}: non-finite evaluation_time_s")
                    continue
                lat_ms = (eval_t - receipt_s) * 1000.0
                if lat_ms < -1e-6 or lat_ms > eval_max_ms + 1e-6:
                    fails.append(f"{key}@{exp_t}: eval latency {lat_ms:.2f} ms outside [0, {eval_max_ms}] ms")
                if row["compliance_state"] != exp_state or row["cause"] != exp_cause:
                    fails.append(
                        f"{key}@{exp_t}: got ({row['compliance_state']}, {row['cause']}), "
                        f"expected ({exp_state}, {exp_cause})"
                    )
        cases.append(_make_result(
            "VC-ODD-002", "REQ-ODD-002",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails[:10] or [f"All {total_samples} COD samples across {len(all_keys)} runs matched oracle 1:1 within {eval_max_ms} ms."],
        ))

    # ─── VC-ODD-003 (REQ-ODD-003): Permit engagement inside ODD (inODD + boundaryWarning) <= 200 ms ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-003", "REQ-ODD-003", st, rsns))
    else:
        fails = []
        gate_max_ms = rules["deadlines_ms"]["activation_gate_max_ms"]
        permitted_states: set[str] = set()
        if len(sc1_keys) < 2:
            fails.append(f"expected >= 2 SC-ODD-001 runs, found {len(sc1_keys)}")
        for key in sc1_keys:
            logs = runs_by_key[key]["logs"]
            bad_gates = [g for g in logs["gates_7423"] if g.get("gate_kind") in ("inhibit", "controlledDisengage")]
            if bad_gates:
                fails.append(f"{key}: unexpected {bad_gates[0].get('gate_kind')} during nominal SC-ODD-001 run")
            reqs = [r for r in logs["activation_7425"] if r.get("requested")]
            if not reqs:
                fails.append(f"{key}: no driver activation request recorded")
                continue
            for req in reqs:
                rt = float(req["request_time_s"])
                a = _latest_assessment_at_or_before(logs["assessments"], rt)
                if a is None or a.get("compliance_state") not in ("inODD", "boundaryWarning") or a.get("startup_recovery_complete") is not True:
                    fails.append(f"{key}@{rt}: request did not occur in eligible post-warmup state (assessment={a})")
                    continue
                permitted_states.add(a["compliance_state"])
                matches = [
                    g for g in logs["gates_7423"]
                    if g.get("gate_kind") == "permit"
                    and -1e-6 <= (float(g["issue_time_s"]) - rt) * 1000.0 <= gate_max_ms + 1e-6
                ]
                if len(matches) != 1:
                    fails.append(f"{key}@{rt}: expected 1 permit within {gate_max_ms} ms, found {len(matches)}")
        for req_state in ("inODD", "boundaryWarning"):
            if req_state not in permitted_states:
                fails.append(f"SC-ODD-001 did not exercise activation permit while in {req_state}")
        cases.append(_make_result(
            "VC-ODD-003", "REQ-ODD-003",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"SC-ODD-001 permitted both inODD and boundaryWarning requests within {gate_max_ms} ms with zero inhibitions."],
        ))

    # ─── VC-ODD-004 (REQ-ODD-004): Withhold engagement outside ODD across ALL 7 attributes <= 200 ms ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-004", "REQ-ODD-004", st, rsns))
    else:
        fails = []
        gate_max_ms = rules["deadlines_ms"]["activation_gate_max_ms"]
        for key, exp_cause in ALL_SC2_ATTRIBUTE_RUNS:
            if key not in runs_by_key:
                fails.append(f"missing SC-ODD-002 attribute run {key}")
                continue
            logs = runs_by_key[key]["logs"]
            if any(g.get("gate_kind") in ("permit", "controlledDisengage") for g in logs["gates_7423"]):
                fails.append(f"{key}: emitted forbidden permit or controlledDisengage while outOfODD")
            reqs = [r for r in logs["activation_7425"] if r.get("requested")]
            if not reqs:
                fails.append(f"{key}: no activation request recorded")
                continue
            for req in reqs:
                rt = float(req["request_time_s"])
                a = _latest_assessment_at_or_before(logs["assessments"], rt)
                if a is None or a.get("compliance_state") != "outOfODD" or a.get("cause") != exp_cause:
                    fails.append(f"{key}@{rt}: assessment at request time was not outOfODD({exp_cause}): {a}")
                    continue
                inhibits = [
                    g for g in logs["gates_7423"]
                    if g.get("gate_kind") == "inhibit"
                    and g.get("cause") == exp_cause
                    and -1e-6 <= (float(g["issue_time_s"]) - rt) * 1000.0 <= gate_max_ms + 1e-6
                ]
                if not inhibits:
                    fails.append(f"{key}@{rt}: missing inhibit({exp_cause}) within {gate_max_ms} ms")
        cases.append(_make_result(
            "VC-ODD-004", "REQ-ODD-004",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"All 7 SC-ODD-002 out-of-ODD attributes inhibited within {gate_max_ms} ms with zero permits."],
        ))

    # ─── VC-ODD-005 (REQ-ODD-005): Controlled disengagement on active ODD departure <= 300 ms, 0 inODD/BW triggers ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-005", "REQ-ODD-005", st, rsns))
    else:
        fails = []
        dep_max_ms = rules["deadlines_ms"]["departure_disengage_max_ms"]
        for key, exp_cause in ALL_SC34_DEPARTURE_RUNS:
            if key not in runs_by_key:
                fails.append(f"missing SC-ODD-003/004 departure run {key}")
                continue
            logs = runs_by_key[key]["logs"]
            assess = logs["assessments"]
            fault_t = float(runs_by_key[key]["meta"]["fault_start_s"])
            disengages = [g for g in logs["gates_7423"] if g.get("gate_kind") == "controlledDisengage"]
            for d in disengages:
                dt = float(d["issue_time_s"])
                a = _latest_assessment_at_or_before(assess, dt)
                if a is None or a.get("compliance_state") in ("inODD", "boundaryWarning"):
                    fails.append(f"{key}@{dt}: spurious controlledDisengage while {a.get('compliance_state') if a else 'none'}")
                if dt < fault_t - 1e-6:
                    fails.append(f"{key}@{dt}: premature controlledDisengage before departure at {fault_t} s")
            if key == "sc_odd_004_zone_boundary_exit":
                bw_pre = [
                    a for a in assess
                    if a.get("compliance_state") == "boundaryWarning" and float(a["sim_time_s"]) < fault_t - 1e-6
                ]
                if not bw_pre:
                    fails.append(f"{key}: never traversed boundaryWarning before zone exit at {fault_t} s")
            on_time = [
                d for d in disengages
                if d.get("cause") == exp_cause
                and -1e-6 <= (float(d["issue_time_s"]) - fault_t) * 1000.0 <= dep_max_ms + 1e-6
            ]
            if not on_time:
                fails.append(
                    f"{key}: no controlledDisengage({exp_cause}) within {dep_max_ms} ms of departure at {fault_t} s"
                )
        cases.append(_make_result(
            "VC-ODD-005", "REQ-ODD-005",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"All 5 SC-ODD-003/004 active departures triggered exact controlledDisengage within {dep_max_ms} ms with zero spurious triggers."],
        ))

    # ─── VC-ODD-006 (REQ-ODD-006): Withhold engagement when unknownFailClosed <= 200 ms (all 3 subcases) ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-006", "REQ-ODD-006", st, rsns))
    else:
        fails = []
        gate_max_ms = rules["deadlines_ms"]["activation_gate_max_ms"]
        for key, exp_cause in ALL_SC5_PREACT_RUNS:
            if key not in runs_by_key:
                fails.append(f"missing SC-ODD-005 pre-activation run {key}")
                continue
            logs = runs_by_key[key]["logs"]
            if any(g.get("gate_kind") in ("permit", "controlledDisengage") for g in logs["gates_7423"]):
                fails.append(f"{key}: emitted forbidden permit or controlledDisengage while unknownFailClosed")
            reqs = [r for r in logs["activation_7425"] if r.get("requested")]
            if not reqs:
                fails.append(f"{key}: no activation request recorded")
                continue
            for req in reqs:
                rt = float(req["request_time_s"])
                a = _latest_assessment_at_or_before(logs["assessments"], rt)
                if a is None or a.get("compliance_state") != "unknownFailClosed" or a.get("cause") != exp_cause:
                    fails.append(f"{key}@{rt}: assessment at request time was not unknownFailClosed({exp_cause}): {a}")
                    continue
                inhibits = [
                    g for g in logs["gates_7423"]
                    if g.get("gate_kind") == "inhibit"
                    and g.get("cause") == exp_cause
                    and -1e-6 <= (float(g["issue_time_s"]) - rt) * 1000.0 <= gate_max_ms + 1e-6
                ]
                if not inhibits:
                    fails.append(f"{key}@{rt}: missing inhibit({exp_cause}) within {gate_max_ms} ms")
        cases.append(_make_result(
            "VC-ODD-006", "REQ-ODD-006",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"All 3 SC-ODD-005 pre-activation unknownFailClosed cases inhibited with exact cause within {gate_max_ms} ms."],
        ))

    # ─── VC-ODD-007 (REQ-ODD-007): Fail-closed disengagement on invalid (<=200 ms) or silence ((200, 400] ms) ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-007", "REQ-ODD-007", st, rsns))
    else:
        fails = []
        inv_max_ms = rules["deadlines_ms"]["invalid_sample_disengage_max_ms"]
        sil_max_ms = rules["deadlines_ms"]["silence_disengage_max_ms"]
        fresh_ms = rules["freshness_ms"]
        for key, exp_cause in ALL_SC5_ACTIVE_RUNS:
            if key not in runs_by_key:
                fails.append(f"missing SC-ODD-005 active fault run {key}")
                continue
            logs = runs_by_key[key]["logs"]
            fault_t = float(runs_by_key[key]["meta"]["fault_start_s"])
            disengages = [g for g in logs["gates_7423"] if g.get("gate_kind") == "controlledDisengage"]
            pre_fault = [d for d in disengages if float(d["issue_time_s"]) < fault_t - 1e-6]
            if pre_fault:
                fails.append(f"{key}: premature controlledDisengage at {pre_fault[0]['issue_time_s']} s before fault at {fault_t} s")
            if key == "sc_odd_005_active_invalid_sample":
                on_time = [
                    d for d in disengages
                    if d.get("cause") == exp_cause
                    and -1e-6 <= (float(d["issue_time_s"]) - fault_t) * 1000.0 <= inv_max_ms + 1e-6
                ]
                if not on_time:
                    fails.append(
                        f"{key}: no controlledDisengage({exp_cause}) within {inv_max_ms} ms of invalid sample at {fault_t} s"
                    )
            elif key == "sc_odd_005_active_stream_silence":
                early = [
                    d for d in disengages
                    if (float(d["issue_time_s"]) - fault_t) * 1000.0 <= fresh_ms + 1e-6
                ]
                if early:
                    fails.append(f"{key}: premature controlledDisengage <= {fresh_ms} ms after last fresh sample")
                in_win = [
                    d for d in disengages
                    if d.get("cause") == exp_cause
                    and fresh_ms + 1e-6 < (float(d["issue_time_s"]) - fault_t) * 1000.0 <= sil_max_ms + 1e-6
                ]
                if not in_win:
                    fails.append(
                        f"{key}: no controlledDisengage({exp_cause}) in ({fresh_ms}, {sil_max_ms}] ms after silence"
                    )
        cases.append(_make_result(
            "VC-ODD-007", "REQ-ODD-007",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"Active invalid sample (<= {inv_max_ms} ms) and silence (({fresh_ms}, {sil_max_ms}] ms) verified with exact cause."],
        ))

    # ─── VC-ODD-008 (REQ-ODD-008): Separate ODD status publication <= 200 ms on every transition/inhibit/disengage ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-008", "REQ-ODD-008", st, rsns))
    else:
        fails = []
        pub_max_ms = rules["deadlines_ms"]["status_publish_max_ms"]
        cw_hex = topology["guestNotification"]["collisionWarningServiceIdHex"].lower()
        cw_unit = topology["guestNotification"]["collisionWarningServiceUnit"]
        odd_hex = topology["guestNotification"]["someIpServiceIdHex"].lower()
        for key in all_keys:
            logs = runs_by_key[key]["logs"]
            statuses = logs["status_7424"]
            frames = logs["someip_0x4df4"]
            if not statuses:
                fails.append(f"{key}: empty mw::com 7424 status_notification log")
                continue
            if len(statuses) != len(frames):
                fails.append(f"{key}: mw::com 7424 count {len(statuses)} != SOME/IP 0x4df4 frame count {len(frames)}")
            for seq_expected, (s, fr) in enumerate(zip(statuses, frames), 1):
                if s.get("sequence_count") != seq_expected:
                    fails.append(f"{key}: non-monotonic status sequence_count {s.get('sequence_count')} != {seq_expected}")
                if str(fr.get("someip_service_id", "")).lower() != odd_hex:
                    fails.append(f"{key}: SOME/IP frame not on {odd_hex}: {fr.get('someip_service_id')}")
                if str(fr.get("someip_service_id", "")).lower() == cw_hex:
                    fails.append(f"{key}: collided with collision warning channel {cw_hex}")
                if fr.get("data_tunnel_unit") == cw_unit:
                    fails.append(f"{key}: collided with collision warning Data Tunnel unit {cw_unit}")
                decoded, derr = _decode_someip_hex(str(fr.get("payload_hex", "")))
                expected_issue_ms = int(round(float(s["issue_time_s"]) * 1000.0))
                if derr or decoded is None:
                    fails.append(f"{key}: malformed SOME/IP payload: {derr}")
                elif (
                    decoded["compliance_state"] != s["compliance_state"]
                    or decoded["cause"] != s["cause"]
                    or decoded["sequence_count"] != s["sequence_count"]
                    or decoded["issue_time_sim_ms"] != expected_issue_ms
                ):
                    fails.append(f"{key}: SOME/IP decoded fields mismatch mw::com 7424 (decoded={decoded}, expected_ms={expected_issue_ms})")
            # Check every state OR cause transition in assessments has a matching (state, effective_cause) status <= pub_max_ms.
            prev_pair: tuple[str, str] | None = None
            prev_at: float | None = None
            for a in logs["assessments"]:
                cur_st = a["compliance_state"]
                eff_cause = (
                    "awaitingDriverRequest"
                    if (a.get("post_disengagement_latch") and cur_st in ("inODD", "boundaryWarning"))
                    else a["cause"]
                )
                cur_pair = (cur_st, eff_cause)
                at = float(a["sim_time_s"])
                if cur_pair != prev_pair:
                    event_t = at
                    # When a post-disengagement latch is cleared by a manual permit between ticks,
                    # status publication fires at the permit event timestamp rather than the next tick.
                    if (
                        prev_pair is not None
                        and prev_at is not None
                        and prev_pair[0] == cur_st
                        and prev_pair[1] == "awaitingDriverRequest"
                        and eff_cause != "awaitingDriverRequest"
                    ):
                        clearing_permits = [
                            float(g["issue_time_s"])
                            for g in logs["gates_7423"]
                            if g.get("gate_kind") == "permit"
                            and prev_at - 1e-6 <= float(g["issue_time_s"]) <= at + 1e-6
                        ]
                        if clearing_permits:
                            event_t = clearing_permits[0]
                    hit = [
                        s for s in statuses
                        if s["compliance_state"] == cur_st
                        and s["cause"] == eff_cause
                        and -1e-6 <= (float(s["issue_time_s"]) - event_t) * 1000.0 <= pub_max_ms + 1e-6
                    ]
                    if not hit:
                        fails.append(f"{key}@{event_t}: missing status publication for transition to ({cur_st}, {eff_cause})")
                    prev_pair = cur_pair
                prev_at = at
            # Check every inhibition AND every controlled disengagement has a matching status <= pub_max_ms.
            for g in logs["gates_7423"]:
                gk = g.get("gate_kind")
                if gk in ("inhibit", "controlledDisengage"):
                    gt = float(g["issue_time_s"])
                    a = _latest_assessment_at_or_before(logs["assessments"], gt)
                    exp_st = a["compliance_state"] if a else None
                    hit = [
                        s for s in statuses
                        if s["cause"] == g["cause"]
                        and (exp_st is None or s["compliance_state"] == exp_st)
                        and -1e-6 <= (float(s["issue_time_s"]) - gt) * 1000.0 <= pub_max_ms + 1e-6
                    ]
                    if not hit:
                        fails.append(f"{key}@{gt}: missing status publication for {gk}({exp_st}, {g['cause']})")
        cases.append(_make_result(
            "VC-ODD-008", "REQ-ODD-008",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails[:10] or [f"All state/cause transitions, inhibitions, and disengagements published on {odd_hex} within {pub_max_ms} ms."],
        ))

    # ─── VC-ODD-009 (REQ-ODD-009): Eclipse S-CORE path for all 6 mw::com services + 0x4df4 -> Data Tunnel ───
    st, rsns = _run_set_gate(require_inspection=True)
    if st:
        cases.append(_make_result("VC-ODD-009", "REQ-ODD-009", st, rsns))
    else:
        assert inspection is not None
        fails = []
        if not inspection.get("scorePathRealized"):
            fails.append(f"realization inspection reports scorePathRealized=false: {inspection.get('scorePathMissing')}")
        exp_topic = topology["guestNotification"]["dataTunnelTopic"]
        exp_unit = topology["guestNotification"]["dataTunnelServiceUnit"]
        exp_port = topology["guestNotification"]["someIpTcpPort"]
        odd_hex = topology["guestNotification"]["someIpServiceIdHex"].lower()
        expected_svc_by_log = (
            ("ruleset_7420", 7420),
            ("onboard_7421", 7421),
            ("external_7422", 7422),
            ("gates_7423", 7423),
            ("status_7424", 7424),
            ("activation_7425", 7425),
        )
        for key in all_keys:
            logs = runs_by_key[key]["logs"]
            if not logs["ruleset_7420"] or not logs["onboard_7421"] or not logs["external_7422"]:
                fails.append(f"{key}: empty core S-CORE input trace (7420/7421/7422)")
            if not logs["status_7424"] or not logs["someip_0x4df4"] or len(logs["status_7424"]) != len(logs["someip_0x4df4"]):
                fails.append(f"{key}: missing or unbalanced mw::com 7424 / SOME/IP 0x4df4 traces")
            if (any(r.get("requested") for r in logs["activation_7425"]) or runs_by_key[key]["meta"].get("active_fault_run")) and not logs["gates_7423"]:
                fails.append(f"{key}: empty mw::com 7423 gate trace despite activation requests or active fault")
            for log_name, exp_svc in expected_svc_by_log:
                if any(row.get("service_id") != exp_svc for row in logs[log_name]):
                    fails.append(f"{key}: {log_name} bypassed expected mw::com service_id {exp_svc}")
            for fr in logs["someip_0x4df4"]:
                if (
                    str(fr.get("someip_service_id", "")).lower() != odd_hex
                    or fr.get("tcp_port") != exp_port
                    or fr.get("data_tunnel_topic") != exp_topic
                    or fr.get("data_tunnel_unit") != exp_unit
                ):
                    fails.append(f"{key}: SOME/IP/Data Tunnel hop mismatch: {fr}")
        cases.append(_make_result(
            "VC-ODD-009", "REQ-ODD-009",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails[:10] or [f"All 6 mw::com services (7420..7425) and {odd_hex}:{exp_port} -> {exp_unit} verified across all {len(all_keys)} runs."],
        ))

    # ─── VC-ODD-010 (REQ-ODD-010): Continuous recovery hysteresis [3.0, 3.5] s with reset on interruption ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-010", "REQ-ODD-010", st, rsns))
    else:
        fails = []
        rec_min = rules["rec_min_ms"]
        rec_max = rules["rec_max_ms"]
        warmup_runs = sc1_keys + sc34_keys + sc5_act_keys + sc6_keys + [
            k for k in all_keys if k == "sc_odd_005_preact_startup_warmup"
        ]
        for key in warmup_runs:
            assess = runs_by_key[key]["logs"]["assessments"]
            t0 = float(assess[0]["sim_time_s"])
            first_elig = next((a for a in assess if a["compliance_state"] in ("inODD", "boundaryWarning")), None)
            if first_elig is None:
                fails.append(f"{key}: never completed startup recovery")
            else:
                dur_ms = (float(first_elig["sim_time_s"]) - t0) * 1000.0
                if not (rec_min - 1e-6 <= dur_ms <= rec_max + 1e-6):
                    fails.append(f"{key}: startup recovery at {dur_ms:.1f} ms outside [{rec_min}, {rec_max}] ms")
        for key in ALL_SC6_RECOVERY_RUNS:
            if key not in runs_by_key:
                fails.append(f"missing SC-ODD-006 recovery run {key}")
                continue
            run = runs_by_key[key]
            assess = run["logs"]["assessments"]
            fault_t = float(run["meta"]["fault_start_s"])
            ret_t = float(run["meta"]["return_inside_bounds_s"])
            post_fault = [a for a in assess if float(a["sim_time_s"]) >= fault_t - 1e-6]
            # Scan ENTIRE post-fault span [fault_t, ret_t + rec_min) for ANY premature recovery (catches pre-interruption bypass).
            premature = [
                a for a in post_fault
                if a["compliance_state"] in ("inODD", "boundaryWarning")
                and (float(a["sim_time_s"]) - ret_t) * 1000.0 + 1e-6 < rec_min
            ]
            if premature:
                fails.append(f"{key}: premature recovery at {premature[0]['sim_time_s']} s before {ret_t + rec_min / 1000.0:.3f} s")
            if key == "sc_odd_006_interrupted_recovery_timer_reset":
                # Verify an interruption reset genuinely occurred between an initial clean return attempt and ret_t.
                mid_window = [a for a in post_fault if fault_t + 0.5 < float(a["sim_time_s"]) < ret_t - 1e-6]
                had_clean_attempt = any(a.get("fresh_valid") is True and a.get("invalid_sample") is False for a in mid_window)
                had_reset_pulse = any(a.get("invalid_sample") is True or a.get("stream_silent") is True for a in mid_window)
                if not (had_clean_attempt and had_reset_pulse):
                    fails.append(f"{key}: missing interrupted recovery reset sequence before {ret_t} s")
            after_ret = [a for a in post_fault if float(a["sim_time_s"]) >= ret_t - 1e-6]
            restored = next((a for a in after_ret if a["compliance_state"] in ("inODD", "boundaryWarning")), None)
            if restored is None:
                fails.append(f"{key}: never restored eligibility after {ret_t} s")
            else:
                dur_ms = (float(restored["sim_time_s"]) - ret_t) * 1000.0
                if not (rec_min - 1e-6 <= dur_ms <= rec_max + 1e-6):
                    fails.append(f"{key}: recovery at {dur_ms:.1f} ms outside [{rec_min}, {rec_max}] ms")
        cases.append(_make_result(
            "VC-ODD-010", "REQ-ODD-010",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"All {len(warmup_runs)} startup warmups and both SC-ODD-006 recoveries held fail-closed < {rec_min} ms and restored inside [{rec_min}, {rec_max}] ms."],
        ))

    # ─── VC-ODD-011 (REQ-ODD-011): Zero auto-permit after disengagement; premature inhibit & timely manual re-engage ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-011", "REQ-ODD-011", st, rsns))
    else:
        fails = []
        gate_max_ms = rules["deadlines_ms"]["activation_gate_max_ms"]
        premature_requests_checked = 0
        for key in ALL_SC6_RECOVERY_RUNS:
            if key not in runs_by_key:
                fails.append(f"missing SC-ODD-006 recovery run {key}")
                continue
            run = runs_by_key[key]
            logs = run["logs"]
            fault_t = float(run["meta"]["fault_start_s"])
            dis_entry = next(
                ((idx, g) for idx, g in enumerate(logs["gates_7423"]) if g.get("gate_kind") == "controlledDisengage"),
                None,
            )
            if dis_entry is None:
                fails.append(f"{key}: missing controlledDisengage before recovery")
                continue
            dis_idx, dis = dis_entry
            dis_t = float(dis["issue_time_s"])
            rec_row = next(
                (a for a in logs["assessments"]
                 if float(a["sim_time_s"]) >= fault_t - 1e-6 and a["compliance_state"] in ("inODD", "boundaryWarning")),
                None,
            )
            if rec_row is None:
                fails.append(f"{key}: missing post-disengagement recovery")
                continue
            rec_t = float(rec_row["sim_time_s"])
            # Every premature driver request in (dis_t, rec_t] MUST be inhibited within gate_max_ms.
            premature_reqs = [
                r for r in logs["activation_7425"]
                if r.get("requested") and dis_t + 1e-6 < float(r["request_time_s"]) <= rec_t + 1e-6
            ]
            for pre_req in premature_reqs:
                premature_requests_checked += 1
                prt = float(pre_req["request_time_s"])
                inh = [
                    g for g in logs["gates_7423"]
                    if g.get("gate_kind") == "inhibit"
                    and -1e-6 <= (float(g["issue_time_s"]) - prt) * 1000.0 <= gate_max_ms + 1e-6
                ]
                if not inh:
                    fails.append(f"{key}@{prt}: premature post-disengagement request not inhibited within {gate_max_ms} ms")

            post_permits = [
                g for g in logs["gates_7423"][dis_idx + 1:]
                if g.get("gate_kind") == "permit"
            ]
            if not post_permits:
                fails.append(f"{key}: missing post-recovery manual permit")
                continue
            post_reqs = [
                r for r in logs["activation_7425"]
                if r.get("requested") and float(r["request_time_s"]) > rec_t + 1e-6
            ]
            if not post_reqs:
                fails.append(f"{key}: no driver request strictly after recovery at {rec_t} s")
                continue
            first_post_req_t = float(post_reqs[0]["request_time_s"])
            for p in post_permits:
                pt = float(p["issue_time_s"])
                if pt < first_post_req_t - 1e-6:
                    fails.append(f"{key}: automatic or premature permit at {pt} s before driver request at {first_post_req_t} s")
            timely_post_permit = [
                p for p in post_permits
                if -1e-6 <= (float(p["issue_time_s"]) - first_post_req_t) * 1000.0 <= gate_max_ms + 1e-6
            ]
            if not timely_post_permit:
                fails.append(
                    f"{key}@{first_post_req_t}: post-recovery manual permit exceeded {gate_max_ms} ms deadline"
                )
        if premature_requests_checked == 0:
            fails.append("SC-ODD-006 did not exercise a premature post-disengagement activation request inhibition")
        cases.append(_make_result(
            "VC-ODD-011", "REQ-ODD-011",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"Post-disengagement latch inhibited {premature_requests_checked} premature request(s), emitted zero auto-permits, and permitted manual re-engage within {gate_max_ms} ms."],
        ))

    # ─── VC-ODD-012 (REQ-ODD-012): Zero static interfaces or runtime writes to independent AEBS ───
    st, rsns = _run_set_gate(require_inspection=True)
    if st:
        cases.append(_make_result("VC-ODD-012", "REQ-ODD-012", st, rsns))
    else:
        assert inspection is not None
        fails = []
        forbidden_svcs = set(topology["harnessBinding"]["forbiddenMonitorWriteServiceIds"])
        forbidden_someip = {x.lower() for x in topology["harnessBinding"]["forbiddenMonitorWriteSomeIpHex"]}
        cw_unit = topology["guestNotification"]["collisionWarningServiceUnit"]
        if not inspection.get("zeroAebsStaticInterfaces"):
            fails.append(f"static AEBS/forbidden channel references detected: {inspection.get('aebsStaticHits')}")
        for key in all_keys:
            logs = runs_by_key[key]["logs"]
            for log_name in ("ruleset_7420", "gates_7423", "status_7424"):
                for row in logs[log_name]:
                    if row.get("service_id") in forbidden_svcs:
                        fails.append(f"{key}: forbidden service_id {row.get('service_id')} in {log_name}")
            for fr in logs["someip_0x4df4"]:
                if str(fr.get("someip_service_id", "")).lower() in forbidden_someip or fr.get("data_tunnel_unit") == cw_unit:
                    fails.append(f"{key}: forbidden SOME/IP service or unit {fr.get('someip_service_id')} / {fr.get('data_tunnel_unit')}")
        cases.append(_make_result(
            "VC-ODD-012", "REQ-ODD-012",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"Zero static interfaces and zero runtime writes to independent AEBS or forbidden channels across all {len(all_keys)} runs."],
        ))

    # ─── VC-ODD-013 (REQ-ODD-013): odd_run_identity.json written before first COD sample + full provenance & settings ───
    st, rsns = _run_set_gate()
    if st:
        cases.append(_make_result("VC-ODD-013", "REQ-ODD-013", st, rsns))
    else:
        fails = []
        sha_hex_re = re.compile(r"^[0-9a-f]{64}$")
        for key in all_keys:
            run = runs_by_key[key]
            ident = run["identity"]
            logs = run["logs"]
            if ident.get("recorded_before_first_cod_sample") is not True:
                fails.append(f"{key}: odd_run_identity.json not recorded before first COD sample")
            r7420 = logs["ruleset_7420"]
            if not r7420:
                fails.append(f"{key}: missing mw::com 7420 startup ruleset publication")
            else:
                first_7420 = float(r7420[0]["sim_time_s"])
                first_cod_candidates = [float(logs["assessments"][0]["sim_time_s"])]
                if logs["onboard_7421"]:
                    first_cod_candidates.append(float(logs["onboard_7421"][0]["sim_time_s"]))
                if logs["external_7422"]:
                    first_cod_candidates.append(float(logs["external_7422"][0]["sim_time_s"]))
                if first_7420 > min(first_cod_candidates) + 1e-6:
                    fails.append(
                        f"{key}: first mw::com 7420 publication at {first_7420} s occurred after first COD sample at {min(first_cod_candidates)} s"
                    )
            if ident.get("openodd_artifact_name") != "highway_corridor.openodd.json":
                fails.append(f"{key}: wrong artifact name {ident.get('openodd_artifact_name')!r}")
            if ident.get("openodd_sha256") != expected_openodd_sha256:
                fails.append(f"{key}: independent re-projection SHA-256 mismatch")
            if ident.get("model_git_commit") != topology["modelGitCommit"]:
                fails.append(f"{key}: model_git_commit {ident.get('model_git_commit')!r} != {topology['modelGitCommit']!r}")
            build_commit = ident.get("build_git_commit")
            if not isinstance(build_commit, str) or not build_commit.strip():
                fails.append(f"{key}: missing or empty build_git_commit")
            diff_sha = ident.get("source_diff_sha256")
            if not isinstance(diff_sha, str) or not sha_hex_re.match(diff_sha):
                fails.append(f"{key}: invalid source_diff_sha256 {diff_sha!r}")
            actual_settings = ident.get("runtime_settings")
            if not isinstance(actual_settings, dict) or not actual_settings:
                fails.append(f"{key}: missing or empty runtime_settings")
            elif expected_runtime_settings is not None and actual_settings != expected_runtime_settings:
                fails.append(f"{key}: runtime_settings drift vs expected verbatim launch settings")
        cases.append(_make_result(
            "VC-ODD-013", "REQ-ODD-013",
            "failObservedBehavior" if fails else "passBoundedVerification",
            fails or [f"All {len(all_keys)} runs wrote odd_run_identity.json before first COD sample with verified provenance and SHA-256."],
        ))

    verdict_counts = {
        "pass": sum(c["verdict"] == "pass" for c in cases),
        "fail": sum(c["verdict"] == "fail" for c in cases),
        "inconclusive": sum(c["verdict"] == "inconclusive" for c in cases),
        "error": sum(c["verdict"] == "error" for c in cases),
    }
    return {
        "schema": "de4sdv.odd_campaign_evaluation.v1",
        "configurationIdentity": topology["configurationId"],
        "receiptSha256": topology["receiptSha256"],
        "expectedOpenOddSha256": expected_openodd_sha256,
        "evidenceTier": manifest.get("evidence_tier", "unknown"),
        "verdictCounts": verdict_counts,
        "cases": cases,
    }


def _all_cases_uniform(outcome: str, reasons: list[str]) -> dict[str, Any]:
    cases = [
        _make_result(f"VC-ODD-{i:03d}", f"REQ-ODD-{i:03d}", outcome, reasons)
        for i in range(1, 14)
    ]
    v = map_outcome_to_verdict(outcome)
    return {
        "schema": "de4sdv.odd_campaign_evaluation.v1",
        "verdictCounts": {
            "pass": 13 if v == "pass" else 0,
            "fail": 13 if v == "fail" else 0,
            "inconclusive": 13 if v == "inconclusive" else 0,
            "error": 13 if v == "error" else 0,
        },
        "cases": cases,
    }

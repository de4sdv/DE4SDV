"""End-to-end 21-run C++20 offline rehearsal plus 20 hostile mutation probes killing all 13 evaluators."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Callable

import pytest

ROOT = Path(__file__).resolve().parents[3]
BENCH = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(BENCH / "runner")):
    if p not in sys.path:
        sys.path.insert(0, p)

from run_offline_rehearsal import run_offline_rehearsal  # noqa: E402
from scripts import export_odd_openodd_json as exporter  # noqa: E402
from synthetic_adr0011_bundle import build_synthetic_export_bundle  # noqa: E402
from world_side_import import load_evaluator_module  # noqa: E402


@pytest.fixture(scope="module")
def rehearsal_baseline(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Any]:
    work_dir = tmp_path_factory.mktemp("odd_rehearsal")
    bundle = build_synthetic_export_bundle()
    src = exporter.ModelSource(elements=bundle["elements"], git_commit=bundle["git_commit"], source_kind="synthetic")
    res = run_offline_rehearsal(source=src, work_dir=work_dir, repo_root=ROOT)
    proj_dir = work_dir / "projected"
    res["openodd_doc"] = json.loads((proj_dir / "highway_corridor.openodd.json").read_text(encoding="utf-8"))
    res["topology"] = json.loads((proj_dir / "runtime" / "odd_bench_topology.json").read_text(encoding="utf-8"))
    return res


def _case_by_id(report: dict[str, Any], case_id: str) -> dict[str, Any]:
    return next(c for c in report["cases"] if c["caseId"] == case_id)


def test_full_21_run_cpp20_offline_rehearsal_passes_all_13_evaluators(rehearsal_baseline: dict[str, Any]) -> None:
    report = rehearsal_baseline["evaluation"]
    assert report["evidenceTier"] == "offline_rehearsal_not_phase10_evidence"
    assert report["verdictCounts"] == {"pass": 13, "fail": 0, "inconclusive": 0, "error": 0}
    assert len(report["cases"]) == 13


def _rewrite_jsonl(path: Path, fn: Callable[[list[dict[str, Any]]], list[dict[str, Any]]]) -> None:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = fn(rows)
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def _clone_and_eval(
    rehearsal_baseline: dict[str, Any],
    tmp_path: Path,
    mutate_fn: Callable[[Path, dict[str, Any]], None],
) -> dict[str, Any]:
    camp_copy = tmp_path / "campaign"
    shutil.copytree(Path(rehearsal_baseline["campaign_dir"]), camp_copy)
    insp_copy = json.loads(json.dumps(rehearsal_baseline["inspection"]))
    mutate_fn(camp_copy, insp_copy)
    evaluators = load_evaluator_module(BENCH)
    return evaluators.evaluate_campaign(
        campaign_dir=camp_copy,
        topology=rehearsal_baseline["topology"],
        openodd_doc=rehearsal_baseline["openodd_doc"],
        expected_openodd_sha256=rehearsal_baseline["projection"]["openodd_sha256"],
        inspection=insp_copy,
    )


def test_hostile_mutations_kill_all_13_evaluators_and_fail_closed_on_unjudged_and_malformed(
    rehearsal_baseline: dict[str, Any],
    tmp_path: Path,
) -> None:
    # M1 (VC-ODD-001): hard-coded override detected in realization inspection -> fail.
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m1", lambda _c, i: i.__setitem__("zeroHardcodedThresholdOverrides", False))
    assert _case_by_id(rep, "VC-ODD-001")["verdict"] == "fail"

    # M2 (VC-ODD-002): wrong assessment state -> fail.
    def _m2(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_001_nominal_clear_day" / "inproc_assessments.jsonl", lambda rows: (rows[-1].__setitem__("compliance_state", "outOfODD"), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m2", _m2)
    assert _case_by_id(rep, "VC-ODD-002")["verdict"] == "fail"

    # M3 (VC-ODD-003): permit delayed > 200 ms -> fail.
    def _m3(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_001_nominal_clear_day" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[0].__setitem__("issue_time_s", rows[0]["issue_time_s"] + 0.25), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m3", _m3)
    assert _case_by_id(rep, "VC-ODD-003")["verdict"] == "fail"

    # M4 (VC-ODD-004): forbidden permit while outOfODD -> fail.
    def _m4(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_002_visibility" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[0].__setitem__("gate_kind", "permit"), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m4", _m4)
    assert _case_by_id(rep, "VC-ODD-004")["verdict"] == "fail"

    # M5 (VC-ODD-005): active departure disengage delayed > 300 ms -> fail.
    def _m5(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_003_heavy_rain_exit" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[-1].__setitem__("issue_time_s", rows[-1]["issue_time_s"] + 0.35), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m5", _m5)
    assert _case_by_id(rep, "VC-ODD-005")["verdict"] == "fail"

    # M6 (VC-ODD-005 spurious): disengage injected while boundaryWarning -> fail.
    def _m6(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_004_zone_boundary_exit" / "mw_com_7423_engagement_gate.jsonl",
            lambda rows: rows[:1] + [{"sim_time_s": 4.6, "service_id": 7423, "gate_kind": "controlledDisengage", "cause": "approachingZoneBoundary", "issue_time_s": 4.6, "sequence_count": 99}] + rows[1:],
        )
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m6", _m6)
    assert _case_by_id(rep, "VC-ODD-005")["verdict"] == "fail"

    # M7 (VC-ODD-006): permit emitted during startup warm-up -> fail.
    def _m7(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_005_preact_startup_warmup" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[0].__setitem__("gate_kind", "permit"), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m7", _m7)
    assert _case_by_id(rep, "VC-ODD-006")["verdict"] == "fail"

    # M8 (VC-ODD-007 invalid): invalid sample disengage delayed > 200 ms -> fail.
    def _m8(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_005_active_invalid_sample" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[-1].__setitem__("issue_time_s", rows[-1]["issue_time_s"] + 0.25), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m8", _m8)
    assert _case_by_id(rep, "VC-ODD-007")["verdict"] == "fail"

    # M9 (VC-ODD-007 early silence): silence trigger <= 200 ms -> fail.
    def _m9(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_005_active_stream_silence" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[-1].__setitem__("issue_time_s", 5.2), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m9", _m9)
    assert _case_by_id(rep, "VC-ODD-007")["verdict"] == "fail"

    # M10 (VC-ODD-007 late silence): silence trigger > 400 ms -> fail.
    def _m10(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_005_active_stream_silence" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[-1].__setitem__("issue_time_s", 5.45), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m10", _m10)
    assert _case_by_id(rep, "VC-ODD-007")["verdict"] == "fail"

    # M11 (VC-ODD-008): SOME/IP status frame collides with collision warning 0x4df1 -> fail.
    def _m11(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_001_nominal_clear_day" / "someip_0x4df4_frames.jsonl", lambda rows: (rows[0].__setitem__("someip_service_id", "0x4df1"), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m11", _m11)
    assert _case_by_id(rep, "VC-ODD-008")["verdict"] == "fail"

    # M12 (VC-ODD-009): engagement gate off-path bypass (wrong service_id) -> fail.
    def _m12(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_001_nominal_clear_day" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[0].__setitem__("service_id", 9999), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m12", _m12)
    assert _case_by_id(rep, "VC-ODD-009")["verdict"] == "fail"

    # M13 (VC-ODD-010): premature recovery before 3.0 s -> fail.
    def _m13(c: Path, _i: dict) -> None:
        def _mut(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
            for r in rows:
                if abs(float(r["sim_time_s"]) - 8.5) < 1e-6:
                    r["compliance_state"] = "inODD"
            return rows
        _rewrite_jsonl(c / "sc_odd_006_clean_recovery_and_manual_reengage" / "inproc_assessments.jsonl", _mut)
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m13", _m13)
    assert _case_by_id(rep, "VC-ODD-010")["verdict"] == "fail"

    # M14 (VC-ODD-011): automatic permit upon recovery before new driver request -> fail.
    def _m14(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_006_clean_recovery_and_manual_reengage" / "mw_com_7423_engagement_gate.jsonl",
            lambda rows: rows[:-1] + [{"sim_time_s": 9.0, "service_id": 7423, "gate_kind": "permit", "cause": "nominalInsideEnvelope", "issue_time_s": 9.0, "sequence_count": 3}] + rows[-1:],
        )
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m14", _m14)
    assert _case_by_id(rep, "VC-ODD-011")["verdict"] == "fail"

    # M15 (VC-ODD-012): forbidden AEBS signal-frame service ID 7310 in gate log -> fail.
    def _m15(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_001_nominal_clear_day" / "mw_com_7423_engagement_gate.jsonl", lambda rows: (rows[0].__setitem__("service_id", 7310), rows)[1])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m15", _m15)
    assert _case_by_id(rep, "VC-ODD-012")["verdict"] == "fail"

    # M16 (VC-ODD-013): tampered openodd_sha256 in odd_run_identity.json -> fail.
    def _m16(c: Path, _i: dict) -> None:
        p = c / "sc_odd_001_nominal_clear_day" / "odd_run_identity.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["openodd_sha256"] = "0" * 64
        p.write_text(json.dumps(d), encoding="utf-8")
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m16", _m16)
    assert _case_by_id(rep, "VC-ODD-013")["verdict"] == "fail"

    # M17 (unjudged/missing): delete one run directory -> inconclusive, never pass.
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m17", lambda c, _i: shutil.rmtree(c / "sc_odd_001_nominal_clear_day"))
    assert _case_by_id(rep, "VC-ODD-003")["outcome"] == "inconclusiveMissingEvidence"
    assert _case_by_id(rep, "VC-ODD-003")["verdict"] == "inconclusive"

    # M18 (unjudged cadence): corrupt 100 ms COD cadence -> inconclusive.
    def _m18(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_001_nominal_clear_day" / "mw_com_7421_onboard.jsonl", lambda rows: [r for idx, r in enumerate(rows) if idx != 5])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m18", _m18)
    assert _case_by_id(rep, "VC-ODD-002")["outcome"] == "inconclusiveMissingEvidence"

    # M19 (unjudged short SC-ODD-006 tail < 4.0 s): truncate assessments -> inconclusive.
    def _m19(c: Path, _i: dict) -> None:
        _rewrite_jsonl(c / "sc_odd_006_clean_recovery_and_manual_reengage" / "inproc_assessments.jsonl", lambda rows: [r for r in rows if float(r["sim_time_s"]) <= 9.5])
    rep = _clone_and_eval(rehearsal_baseline, tmp_path / "m19", _m19)
    assert _case_by_id(rep, "VC-ODD-010")["outcome"] == "inconclusiveMissingEvidence"

    # M20 (malformed JSON): corrupt odd_run_identity.json -> errorEvidence (error).
    rep = _clone_and_eval(
        rehearsal_baseline, tmp_path / "m20",
        lambda c, _i: (c / "sc_odd_001_nominal_clear_day" / "odd_run_identity.json").write_text("{broken json", encoding="utf-8"),
    )
    assert _case_by_id(rep, "VC-ODD-013")["outcome"] == "errorEvidence"
    assert _case_by_id(rep, "VC-ODD-013")["verdict"] == "error"


def test_round1_audit_loophole_regressions_l1_through_l16(
    rehearsal_baseline: dict[str, Any],
    tmp_path: Path,
) -> None:
    # L1a (VC-ODD-002): dropping an assessment row breaks 1:1 COD sample cardinality -> fail.
    def _l1a(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_001_nominal_clear_day" / "inproc_assessments.jsonl",
            lambda rows: [r for idx, r in enumerate(rows) if idx != 10],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l1a", _l1a), "VC-ODD-002")["verdict"] == "fail"

    # L1b (VC-ODD-002): duplicate assessment sim_time_s -> fail.
    def _l1b(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_001_nominal_clear_day" / "inproc_assessments.jsonl",
            lambda rows: rows[:5] + [dict(rows[5])] + rows[5:],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l1b", _l1b), "VC-ODD-002")["verdict"] == "fail"

    # L2 (VC-ODD-003): removing boundaryWarning state from SC-ODD-001 fails coverage of both eligible states -> fail.
    def _l2(c: Path, _i: dict) -> None:
        def _mut(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
            for r in rows:
                if r.get("compliance_state") == "boundaryWarning":
                    r["compliance_state"] = "inODD"
                    r["cause"] = "nominalInsideEnvelope"
            return rows
        _rewrite_jsonl(c / "sc_odd_001_light_rain_boundary_warning" / "inproc_assessments.jsonl", _mut)
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l2", _l2), "VC-ODD-003")["verdict"] == "fail"

    # L3 (VC-ODD-004): SC-ODD-002 request occurring while assessment is inODD instead of outOfODD -> fail.
    def _l3(c: Path, _i: dict) -> None:
        def _mut(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
            for r in rows:
                if abs(float(r["sim_time_s"]) - 3.5) < 1e-6:
                    r["compliance_state"] = "inODD"
            return rows
        _rewrite_jsonl(c / "sc_odd_002_visibility" / "inproc_assessments.jsonl", _mut)
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l3", _l3), "VC-ODD-004")["verdict"] == "fail"

    # L4 (VC-ODD-005): inter-tick spurious controlledDisengage at t=4.55 while boundaryWarning -> fail.
    def _l4(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_004_zone_boundary_exit" / "mw_com_7423_engagement_gate.jsonl",
            lambda rows: rows[:1] + [{
                "sim_time_s": 4.55, "service_id": 7423, "gate_kind": "controlledDisengage",
                "cause": "outsideAuthorizedZone", "issue_time_s": 4.55, "sequence_count": 99,
            }] + rows[1:],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l4", _l4), "VC-ODD-005")["verdict"] == "fail"

    # L5 (VC-ODD-005): wrong departure cause on SC-ODD-003 heavy rain -> fail.
    def _l5(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_003_heavy_rain_exit" / "mw_com_7423_engagement_gate.jsonl",
            lambda rows: (rows[-1].__setitem__("cause", "outsideEgoSpeed"), rows)[1],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l5", _l5), "VC-ODD-005")["verdict"] == "fail"

    # L6 (VC-ODD-006): wrong inhibition cause on SC-ODD-005 preact stream silence -> fail.
    def _l6(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_005_preact_stream_silence" / "mw_com_7423_engagement_gate.jsonl",
            lambda rows: (rows[0].__setitem__("cause", "startupWarmup"), rows)[1],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l6", _l6), "VC-ODD-006")["verdict"] == "fail"

    # L7 (VC-ODD-007): early controlledDisengage before fault_start_s on active invalid sample -> fail.
    def _l7(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_005_active_invalid_sample" / "mw_com_7423_engagement_gate.jsonl",
            lambda rows: rows[:1] + [{
                "sim_time_s": 4.0, "service_id": 7423, "gate_kind": "controlledDisengage",
                "cause": "observationInvalid", "issue_time_s": 4.0, "sequence_count": 99,
            }] + rows[1:],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l7", _l7), "VC-ODD-007")["verdict"] == "fail"

    # L8 (VC-ODD-008): non-monotonic sequence_count or wrong issue_time_sim_ms in SOME/IP payload -> fail.
    def _l8(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_001_nominal_clear_day" / "mw_com_7424_status_notification.jsonl",
            lambda rows: (rows[-1].__setitem__("issue_time_s", rows[-1]["issue_time_s"] + 0.05), rows)[1],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l8", _l8), "VC-ODD-008")["verdict"] == "fail"

    # L9 (VC-ODD-009): emptying status_7424 & someip_0x4df4 logs cannot pass vacuously -> fail.
    def _l9(c: Path, _i: dict) -> None:
        (c / "sc_odd_001_nominal_clear_day" / "mw_com_7424_status_notification.jsonl").write_text("", encoding="utf-8")
        (c / "sc_odd_001_nominal_clear_day" / "someip_0x4df4_frames.jsonl").write_text("", encoding="utf-8")
    rep_l9 = _clone_and_eval(rehearsal_baseline, tmp_path / "l9", _l9)
    assert _case_by_id(rep_l9, "VC-ODD-008")["verdict"] == "fail"
    assert _case_by_id(rep_l9, "VC-ODD-009")["verdict"] == "fail"

    # L10 (VC-ODD-009): scorePathRealized=False fails VC-ODD-009.
    rep_l10 = _clone_and_eval(rehearsal_baseline, tmp_path / "l10", lambda _c, i: i.__setitem__("scorePathRealized", False))
    assert _case_by_id(rep_l10, "VC-ODD-009")["verdict"] == "fail"

    # L12 (VC-ODD-010): premature recovery at t=7.0 BEFORE t=8.0 interruption in SC-ODD-006 -> fail.
    def _l12(c: Path, _i: dict) -> None:
        def _mut(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
            for r in rows:
                if abs(float(r["sim_time_s"]) - 7.0) < 1e-6:
                    r["compliance_state"] = "inODD"
            return rows
        _rewrite_jsonl(c / "sc_odd_006_interrupted_recovery_timer_reset" / "inproc_assessments.jsonl", _mut)
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l12", _l12), "VC-ODD-010")["verdict"] == "fail"

    # L13a (VC-ODD-011): deleting premature request inhibit at t=10.0 fails VC-ODD-011.
    def _l13a(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_006_interrupted_recovery_timer_reset" / "mw_com_7423_engagement_gate.jsonl",
            lambda rows: [r for r in rows if r.get("gate_kind") != "inhibit"],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l13a", _l13a), "VC-ODD-011")["verdict"] == "fail"

    # L13b (VC-ODD-011): delaying post-recovery manual permit > 200 ms fails VC-ODD-011.
    def _l13b(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_006_clean_recovery_and_manual_reengage" / "mw_com_7423_engagement_gate.jsonl",
            lambda rows: (rows[-1].__setitem__("issue_time_s", rows[-1]["issue_time_s"] + 0.35), rows)[1],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l13b", _l13b), "VC-ODD-011")["verdict"] == "fail"

    # L14a (VC-ODD-013): delaying first mw::com 7420 ruleset publication past first COD sample fails VC-ODD-013.
    def _l14a(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_001_nominal_clear_day" / "mw_com_7420_ruleset.jsonl",
            lambda rows: [r for r in rows if float(r["sim_time_s"]) >= 1.0],
        )
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l14a", _l14a), "VC-ODD-013")["verdict"] == "fail"

    # L14b (VC-ODD-013): clearing build_git_commit fails VC-ODD-013.
    def _l14b(c: Path, _i: dict) -> None:
        p = c / "sc_odd_001_nominal_clear_day" / "odd_run_identity.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        d["build_git_commit"] = ""
        p.write_text(json.dumps(d), encoding="utf-8")
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "l14b", _l14b), "VC-ODD-013")["verdict"] == "fail"

    # L15 (Full 21-run judged run-set rule): deleting one SC-ODD-006 run makes ALL 13 cases inconclusive (including VC-ODD-003).
    rep_l15 = _clone_and_eval(
        rehearsal_baseline, tmp_path / "l15",
        lambda c, _i: shutil.rmtree(c / "sc_odd_006_clean_recovery_and_manual_reengage"),
    )
    assert rep_l15["verdictCounts"] == {"pass": 0, "fail": 0, "inconclusive": 13, "error": 0}
    assert _case_by_id(rep_l15, "VC-ODD-003")["outcome"] == "inconclusiveMissingEvidence"

    # L16 (Pre-fault cadence on silence run): dropping a pre-silence sample makes run unjudged -> inconclusive.
    def _l16(c: Path, _i: dict) -> None:
        _rewrite_jsonl(
            c / "sc_odd_005_active_stream_silence" / "mw_com_7421_onboard.jsonl",
            lambda rows: [r for idx, r in enumerate(rows) if idx != 5],
        )
    rep_l16 = _clone_and_eval(rehearsal_baseline, tmp_path / "l16", _l16)
    assert _case_by_id(rep_l16, "VC-ODD-007")["outcome"] == "inconclusiveMissingEvidence"

    # R13 (VC-ODD-002): extra off-tick assessment breaks exact 1:1 COD sample cardinality -> fail.
    def _r13(c: Path, _i: dict) -> None:
        def _mut(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
            extra = dict(rows[10])
            extra["sim_time_s"] = 1.05
            extra["evaluation_time_s"] = 1.05
            return rows[:11] + [extra] + rows[11:]
        _rewrite_jsonl(c / "sc_odd_001_nominal_clear_day" / "inproc_assessments.jsonl", _mut)
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "r13", _r13), "VC-ODD-002")["verdict"] == "fail"

    # R14 (VC-ODD-011): spurious same-timestamp permit immediately following controlledDisengage -> fail.
    def _r14(c: Path, _i: dict) -> None:
        def _mut(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
            dis_idx = next(idx for idx, r in enumerate(rows) if r.get("gate_kind") == "controlledDisengage")
            spurious = {
                "sim_time_s": rows[dis_idx]["issue_time_s"],
                "service_id": 7423,
                "gate_kind": "permit",
                "cause": "nominalInsideEnvelope",
                "issue_time_s": rows[dis_idx]["issue_time_s"],
                "sequence_count": 99,
            }
            return rows[: dis_idx + 1] + [spurious] + rows[dis_idx + 1 :]
        _rewrite_jsonl(c / "sc_odd_006_clean_recovery_and_manual_reengage" / "mw_com_7423_engagement_gate.jsonl", _mut)
    assert _case_by_id(_clone_and_eval(rehearsal_baseline, tmp_path / "r14", _r14), "VC-ODD-011")["verdict"] == "fail"

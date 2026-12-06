"""Pins for INC-EE-002 Phase 10 slice 10b retained evidence (campaign EE-TIMED-C2-20261206T030528Z)."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
EV_DIR = ROOT / "implementation" / "ee-network-timing-bench" / "evidence" / "ee-timed-c2-20261206"
EE_DIR = ROOT / "textual-notation-of-model" / "packages" / "features" / "ee"
SLICE = EE_DIR / "ee_network_timing_verification_evidence.sysml"
NEEDS = EE_DIR / "ee_network_timing_needs_requirements.sysml"

EXEC_COMMIT = "eb23f669672b1368b3714834c5b963a593ba7075"
EXEC_TREE = "b5376a378901ad32f059eb63bccb4fe6ee1f50ee"
RECEIPT_SHA256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a"
EMPTY_DIFF_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
S1_SOURCE_SHA256 = "19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6"


def _derive_verdict_map_from_slice() -> dict[str, str]:
    """Parse MapEETimedVehicleNetworkEvidenceOutcomeToVerdict directly from SysML."""
    code = strip_comments(SLICE.read_text(encoding="utf-8"))
    enum_body = braced_body(code, "enum def EETimedVehicleNetworkEvidenceOutcome")
    outcomes = re.findall(r"(?m)^\s*(\w+)\s*;", enum_body)
    calc_body = braced_body(code, "calc def MapEETimedVehicleNetworkEvidenceOutcomeToVerdict")
    explicit = dict(
        re.findall(
            r"outcome\s*==\s*EETimedVehicleNetworkEvidenceOutcome::(\w+)\s*\?\s*VerdictKind::(\w+)",
            calc_body,
        )
    )
    else_match = re.findall(r"\belse\s+VerdictKind::(\w+)\s*;", calc_body)
    assert len(else_match) == 1
    default = else_match[0]
    return {outcome: explicit.get(outcome, default) for outcome in outcomes}


def test_committed_evidence_bundle_files_are_complete_and_sha256_bound() -> None:
    expected_files = {
        "README.md",
        "verdicts.json",
        "session_summary.json",
        "inspection_and_reproduction.json",
        "SHA256SUMS",
    }
    present = {p.name for p in EV_DIR.iterdir() if p.is_file()}
    assert present == expected_files

    sums_lines = [ln.strip() for ln in (EV_DIR / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(sums_lines) == 443
    for ln in sums_lines:
        assert re.match(r"^[0-9a-f]{64}  \./", ln), f"malformed SHA256SUMS line: {ln}"

    verdicts_doc = json.loads((EV_DIR / "verdicts.json").read_text(encoding="utf-8"))
    summary_doc = json.loads((EV_DIR / "session_summary.json").read_text(encoding="utf-8"))
    insp_doc = json.loads((EV_DIR / "inspection_and_reproduction.json").read_text(encoding="utf-8"))

    for doc in (verdicts_doc, summary_doc, insp_doc):
        assert doc["sessionId"] == "EE-TIMED-C2-20261206T030528Z"
        assert doc["increment"] == "INC-EE-002"
        assert doc["configurationIdentity"] == "EE-CONFIG-002"
        assert doc["receiptSha256"] == RECEIPT_SHA256
        assert doc["executionCommit"] == EXEC_COMMIT
        assert doc["executionTree"] == EXEC_TREE

    assert verdicts_doc["gitDiffSha256"] == EMPTY_DIFF_SHA256
    assert verdicts_doc["requireFullRunSet"] is True
    assert verdicts_doc["preliminaryHostRuntimeVerdictsReproducedIdentically"] is True
    assert verdicts_doc["adversarialMissingRunFailClosedVerified"] is True
    assert verdicts_doc["overallAuditVerdict"] == "PASS_AUDIT"
    assert verdicts_doc["verdictSummary"] == {"pass": 13, "fail": 0, "inconclusive": 0, "error": 0}

    assert summary_doc["runCount"] == 24
    assert summary_doc["totalDaemonExecutions"] == 125
    assert summary_doc["nonZeroDaemonExits"] == 0
    assert summary_doc["rawVsCampaignRecordDiscrepancies"] == 0
    assert summary_doc["hostEnvironment"]["existingProtectedUntouched"] is True
    assert summary_doc["s1Stream"]["sourceArtifactSha256"] == S1_SOURCE_SHA256
    assert summary_doc["s1Stream"]["executedCommandsPerRun"] == 200
    assert summary_doc["vxedgeManifestValidate"]["version"] == "0.35.1"
    assert summary_doc["vxedgeManifestValidate"]["exitCode"] == 0
    assert len(summary_doc["configDigests"]) == 11
    assert len(summary_doc["generatedRuntimeDigests"]) == 6
    assert len(summary_doc["binaryDigests"]) == 5

    # Timing & shaping bounds sanity pins.
    stats = summary_doc["timingStatistics"]
    assert stats["globalScoreShareMs"]["all4800CommandsWithinLimit"] is True
    assert stats["vcEe016UnaffectedCarriageMs"]["allWithinLimit"] is True
    assert stats["vcEe016UnaffectedCarriageMs"]["max"] <= 20.0
    assert stats["vcEe017FaultFreeSpreadMs"]["allWithinLimit"] is True
    assert stats["vcEe017FaultFreeSpreadMs"]["maxSpreadMs"] <= 5.0
    assert stats["vcEe018SynchronizedClockOffsetMs"]["allWithinLimit"] is True
    assert stats["vcEe018SynchronizedClockOffsetMs"]["maxAbsOffsetRangeMs"]["max"] <= 5.0
    assert stats["vcEe015BackgroundCarriage"]["minCarriageRatio"] >= 0.80
    assert stats["vcEe022StopResponse"]["stopTriggeringRunCount"] == 16
    assert stats["vcEe022StopResponse"]["nonStopMisfireCount"] == 0
    assert stats["vcEe022StopResponse"]["allStopDelaysWithin200To300Ms"] is True
    assert stats["vcEe022StopResponse"]["allHeldSteeringMatchLastValid"] is True
    assert stats["pairedShapingComparison"]["sc008Shaped"]["p99MinusP50Ms"] <= 5.0
    assert stats["pairedShapingComparison"]["sc010UnshapedControl"]["p99MinusP50Ms"] > 5.0

    # Inspection & independent reproduction pins.
    assert insp_doc["topologyInspection"]["phase8TopologyVerified"] is True
    assert insp_doc["topologyInspection"]["configurationMismatchFound"] is False
    assert insp_doc["transitCodeAnalysis"]["recomputationFound"] is False
    assert insp_doc["transitCodeAnalysis"]["alterationFound"] is False
    assert insp_doc["transitCodeAnalysis"]["alteredRecords"] == 0
    assert insp_doc["transitCodeAnalysis"]["backboneCorruptionLiveProof"]["zoneInCrcOk"] is False
    assert insp_doc["transitCodeAnalysis"]["backboneCorruptionLiveProof"]["zoneOutCrcOk"] is False
    assert insp_doc["independentConfigReproduction"]["configDigestsMatched"] == 11
    assert insp_doc["independentConfigReproduction"]["generatedRuntimeDigestsMatched"] == 6
    assert insp_doc["independentConfigReproduction"]["mismatches"] == 0
    assert insp_doc["independentConfigReproduction"]["reproducedOffVmByIndependentAuditor"] is True


def test_verdict_map_and_requirement_vvstatus_closure_match_verdicts_json() -> None:
    calc_map = _derive_verdict_map_from_slice()
    status_rule = {
        "pass": "Completed",
        "fail": "Completed",
        "inconclusive": "CompletedUnsuccessful",
        "error": "CompletedUnsuccessful",
    }

    verdicts_doc = json.loads((EV_DIR / "verdicts.json").read_text(encoding="utf-8"))
    needs_code = strip_comments(NEEDS.read_text(encoding="utf-8"))
    req_statuses: dict[str, str] = {}
    for req_id, req_usage, req_type in re.findall(
        r"requirement\s+<'(REQ-EE-\d+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", needs_code
    ):
        body = braced_body(needs_code, f"requirement <'{req_id}'> {req_usage} : {req_type}")
        st = re.findall(r"attribute\s*:>>\s*verificationStatus\s*=\s*VVStatus::(\w+)\s*;", body)
        assert len(st) == 1, req_id
        req_statuses[req_id] = st[0]

    assert sorted(verdicts_doc["verdicts"]) == [f"VC-EE-{i:03d}" for i in range(11, 24)]
    for cid, entry in verdicts_doc["verdicts"].items():
        derived_verdict = calc_map[entry["outcome"]]
        assert entry["verdict"] == derived_verdict, cid
        expected_vvstatus = status_rule[derived_verdict]
        assert req_statuses[entry["requirementId"]] == expected_vvstatus, (cid, entry["requirementId"])


def test_sysml_retains_all_26_evidence_records_and_exposes_them_in_assurance_view() -> None:
    summary = json.loads((EV_DIR / "session_summary.json").read_text(encoding="utf-8"))
    raw = SLICE.read_text(encoding="utf-8")
    code = strip_comments(raw)
    assert "no case has started" not in raw.lower()
    assert "no retained instance exists" not in raw.lower()

    run_items = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*RetainedEETimedVehicleNetworkRunEvidence\b", code)
    insp_items = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*RetainedEETimedVehicleNetworkRealizationInspection\b", code)
    assert len(run_items) == 24
    assert len(insp_items) == 2

    view_body = braced_body(code, "view eeNetworkTimingAssuranceView")
    for uname in [*run_items, *insp_items]:
        assert f"expose {uname};" in view_body, uname

    for r in summary["runs"]:
        assert f'{r["evidenceId"]}.' in raw, r["evidenceId"]
        assert f'attribute :>> runIdentity = "{r["runIdentity"]}";' in code, r["runIdentity"]
        assert f"attribute :>> route = EETimedVehicleNetworkRouteIdentity::{r['route']};" in code, r["runIdentity"]
        assert f"attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::{r['scenario']};" in code, r["runIdentity"]
        assert f"attribute :>> shapingMode = EETimedTrafficShapingMode::{r['shapingMode']};" in code, r["runIdentity"]
        assert f"attribute :>> clockCondition = EETimedClockTestCondition::{r['clockCondition']};" in code, r["runIdentity"]

    for ev_id in ("EVID-EE-044", "EVID-EE-045"):
        assert f"{ev_id}." in raw, ev_id

    # Every one of the 26 retained evidence items binds EE-CONFIG-002, exact receipt, and EXEC_COMMIT.
    for uname in [*run_items, *insp_items]:
        item_type = (
            "RetainedEETimedVehicleNetworkRunEvidence"
            if uname in run_items
            else "RetainedEETimedVehicleNetworkRealizationInspection"
        )
        ibody = braced_body(code, f"item {uname} : {item_type}")
        assert 'attribute :>> configurationIdentity = "EE-CONFIG-002";' in ibody, uname
        assert f'attribute :>> receiptSha256 = "{RECEIPT_SHA256}";' in ibody, uname
        assert f'attribute :>> modelRevision = "{EXEC_COMMIT}";' in ibody, uname

    # Cross-file parity: session_summary.json VC-EE-017/018 bounds agree with README.md, guide, and SysML.
    stats = summary["timingStatistics"]
    vc17_min = f"{stats['vcEe017FaultFreeSpreadMs']['minSpreadMs']:.3f}"
    vc17_max = f"{stats['vcEe017FaultFreeSpreadMs']['maxSpreadMs']:.3f}"
    vc18_min = f"{stats['vcEe018SynchronizedClockOffsetMs']['maxAbsOffsetRangeMs']['min']:.3f}"
    vc18_max = f"{stats['vcEe018SynchronizedClockOffsetMs']['maxAbsOffsetRangeMs']['max']:.3f}"
    ev_readme = (EV_DIR / "README.md").read_text(encoding="utf-8")
    guide_text = (ROOT / "docs/guides/ee-network-timing-increment.md").read_text(encoding="utf-8")
    assert f"{vc17_min}–{vc17_max} ms" in ev_readme
    assert f"{vc18_min}–{vc18_max} ms" in ev_readme
    assert f"{vc17_min} to {vc17_max} ms" in raw
    assert f"{vc18_min} to {vc18_max} ms" in raw
    assert f"`{vc17_min}` to `{vc17_max} ms`" in guide_text
    assert f"`{vc18_min}` to `{vc18_max} ms`" in guide_text
    assert "EE-TIMED" not in raw and "TIMED-C2" not in raw

    # Table view statuses all reflect Pass (bounded).
    assert code.count('attribute verificationStatus : ScalarValues::String = "Pass (bounded)";') == 13
    assert '"Not started"' not in code


def test_executed_timed_bench_files_remain_byte_identical_to_eb23f669() -> None:
    """Condition of record: executed bench files and runtime projector stay byte-identical to eb23f669."""
    has_commit = subprocess.run(
        ["git", "cat-file", "-e", f"{EXEC_COMMIT}^{{commit}}"],
        cwd=ROOT,
        capture_output=True,
    )
    if has_commit.returncode != 0:
        return
    diff = subprocess.run(
        [
            "git",
            "diff",
            "--name-only",
            EXEC_COMMIT,
            "--",
            "implementation/ee-network-timing-bench/contracts",
            "implementation/ee-network-timing-bench/nodes",
            "implementation/ee-network-timing-bench/runner",
            "implementation/ee-network-timing-bench/evaluators",
            "implementation/ee-network-timing-bench/BUILD.bazel",
            "scripts/generate_ee_timed_bench_artifacts.py",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert diff.stdout.strip() == "", f"Executed timed bench files drifted from {EXEC_COMMIT}:\n{diff.stdout}"


def test_root_upstream_index_and_ee_record_document_inc_ee_002_bench() -> None:
    index_text = (ROOT / "UPSTREAM.md").read_text(encoding="utf-8")
    vxedge_rows = [line for line in index_text.splitlines() if line.startswith("| [vxedge](https://vxedge.dev)")]
    assert len(vxedge_rows) == 1
    row = vxedge_rows[0]
    assert "ee_network_timing_verification_evidence.sysml" in row
    assert "implementation/ee-network-timing-bench/README.md" in row
    assert "0.35.1" not in row and "0.30.0" not in row

    score_rows = [line for line in index_text.splitlines() if line.startswith("| Eclipse S-CORE:")]
    assert len(score_rows) == 1
    assert "ee_network_timing_verification_evidence.sysml" in score_rows[0]
    assert "implementation/ee-network-timing-bench/README.md" in score_rows[0]

    ee_upstream = (ROOT / "textual-notation-of-model/packages/features/ee/upstream.md").read_text(encoding="utf-8")
    assert "ee-timed-c2-20261206" in ee_upstream
    assert "`0.35.1`" in ee_upstream
    assert "ee_network_timing_verification_evidence.sysml" in ee_upstream
    assert "isolated Linux `ip netns` namespaces" in ee_upstream

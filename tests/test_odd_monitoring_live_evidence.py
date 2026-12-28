"""Pins for INC-ODD-001 Phase 10 slice 10b retained live evidence (campaign odd-live-20261206)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_public_hygiene  # noqa: E402
from sysml_shapes import braced_body, strip_comments  # noqa: E402
EV_DIR = ROOT / "implementation" / "odd-monitoring-bench" / "evidence" / "odd-live-20261206"
ODD_DIR = ROOT / "textual-notation-of-model" / "packages" / "features" / "odd"
SHARED = ROOT / "textual-notation-of-model/packages/shared-assets"
SLICE = SHARED / "verification/odd_monitoring_verification_evidence.sysml"
NEEDS = SHARED / "adas-ad/odd_monitoring_needs_requirements.sysml"

CAMPAIGN_ID = "odd-live-20261206"
SESSION_ID = "stage3-live-campaign-20261206T163546Z"
MODEL_COMMIT = "7d619309124f8b4da2de9f2aa1684ad7ffc3bec4"
MODEL_TREE = "84cecd62ec7b855f9cd14295720046532c8169ca"
MODEL_SQUASH = "c2a550ecc6ec44533c41f0dc273200c1264ae91c"
EXEC_COMMIT = "7ecb7ac87ea42de84780268bd1ffff71c26f5338"
TESTED_FEATURE_COMMIT = "595eb71eb3e09ba37c4decafb36b2c98a389bef1"
EXEC_TREE = "e5735996ce6bef73af2841767673917750e841ae"
RECEIPT_SHA256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a"
EMPTY_DIFF_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
EXPORT_BUNDLE_SHA256 = "93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7"
OPENODD_SHA256 = "acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f"
ARCHIVE_SHA256 = "db6d0b2f39095f230800fa5fdc67f708f19fd43bbcdb63bb98568a8db804dc0c"
GUEST_RECEIPTS_SHA256 = "7fe907425fa49ec60cfec764e44d484a33584cdd2bd9022de88440dec1ddaf89"
APK_SHA256 = "e6dbfa5335bd1784f081a247a65bcffdf8dce56a981f02cb1ab8b5de436b69d9"


def _derive_verdict_map_from_slice() -> dict[str, str]:
    """Parse MapODDMonitoringEvidenceOutcomeToVerdict directly from SysML."""
    code = strip_comments(SLICE.read_text(encoding="utf-8"))
    enum_body = braced_body(code, "enum def ODDMonitoringEvidenceOutcome")
    outcomes = re.findall(r"(?m)^\s*(\w+)\s*;", enum_body)
    calc_body = braced_body(code, "calc def MapODDMonitoringEvidenceOutcomeToVerdict")
    explicit = dict(
        re.findall(
            r"outcome\s*==\s*ODDMonitoringEvidenceOutcome::(\w+)\s*\?\s*VerdictKind::(\w+)",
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
    assert len(sums_lines) == 570
    sums_map: dict[str, str] = {}
    for ln in sums_lines:
        m = re.match(r"^([0-9a-f]{64})  (\./.+)$", ln)
        assert m, f"malformed SHA256SUMS line: {ln}"
        sums_map[m.group(2)] = m.group(1)
    assert sums_map["./odd_campaign_out.tar.gz"] == ARCHIVE_SHA256
    assert sums_map["./guest_live_receipts.txt"] == GUEST_RECEIPTS_SHA256

    verdicts_doc = json.loads((EV_DIR / "verdicts.json").read_text(encoding="utf-8"))
    summary_doc = json.loads((EV_DIR / "session_summary.json").read_text(encoding="utf-8"))
    insp_doc = json.loads((EV_DIR / "inspection_and_reproduction.json").read_text(encoding="utf-8"))

    for doc in (verdicts_doc, summary_doc, insp_doc):
        assert doc["campaignId"] == CAMPAIGN_ID
        assert doc["sessionId"] == SESSION_ID
        assert doc["increment"] == "INC-ODD-001"
        assert doc["configurationIdentity"] == "ODD-CONFIG-001"
        assert doc["receiptSha256"] == RECEIPT_SHA256
        assert doc["modelGitCommit"] == MODEL_COMMIT
        assert doc["executionCommit"] == EXEC_COMMIT
        assert doc["testedFeatureCommit"] == TESTED_FEATURE_COMMIT
        assert doc["executionTree"] == EXEC_TREE

    assert verdicts_doc["gitDiffSha256"] == EMPTY_DIFF_SHA256
    assert verdicts_doc["exportBundleSha256"] == EXPORT_BUNDLE_SHA256
    assert verdicts_doc["expectedOpenOddSha256"] == OPENODD_SHA256
    assert verdicts_doc["archiveBytes"] == 189732
    assert verdicts_doc["archiveSha256"] == ARCHIVE_SHA256
    assert verdicts_doc["guestReceiptsSha256"] == GUEST_RECEIPTS_SHA256
    assert verdicts_doc["adversarialMissingRunFailClosedVerified"] is True
    assert verdicts_doc["verdictSummary"] == {"pass": 13, "fail": 0, "inconclusive": 0, "error": 0}

    assert summary_doc["gitDiffSha256"] == EMPTY_DIFF_SHA256
    assert summary_doc["finalExitCode"] == 0
    assert summary_doc["leftRunningRoles"] == []
    assert summary_doc["openoddSha256"] == OPENODD_SHA256
    assert len(summary_doc["configRoleDigests"]) == 11
    assert len(summary_doc["projectedRuntimeDigests"]) == 11
    assert len(summary_doc["runs"]) == 21

    totals = summary_doc["campaignTotals"]
    assert totals["runCount"] == 21
    assert totals["judgedRunCount"] == 21
    assert totals["extractedRawFileCount"] == 568
    assert totals["sha256SumsEntries"] == 570
    assert totals["totalJsonlLines"] == 10245
    assert totals["totalCodSamplesEvaluated"] == 1372
    assert totals["totalEngagementGates7423"] == 33
    assert totals["candidateGateConsumerMismatches"] == 0
    assert totals["totalStatusFrames7424And0x4df4"] == 60
    assert totals["worstEvalLatencyMs"] == 10.179
    assert totals["worstEvalLatencyMs"] <= 100.0
    assert totals["totalCollisions"] == 0
    assert totals["maxWeatherReadbackError"] == 0.0
    assert totals["maxStraightLaneOffsetM"] <= 1.2
    assert totals["maxExitRampLaneOffsetM"] <= 1.2
    assert totals["someipRemoteSubscribeAcceptedRuns"] == 21
    assert totals["someipLocalNetworkServiceSubscribedRuns"] == 21
    assert totals["someipRejectedSubscriptions"] == 0
    assert totals["someipKeyOrderBugWarnings"] == 0

    guests = summary_doc["aaosGuests"]
    assert guests["sdvCoreGetenforce"] == "Enforcing"
    assert guests["sdvIviGetenforce"] == "Enforcing"
    assert guests["sdvCoreSiblingsUnchanged"] is True
    assert guests["sdvIviImagesUnchanged"] is True
    assert guests["stack4df4RegisterEventCount"] == 21
    assert guests["stack4df4SubscribeCount"] == 21
    assert guests["stack4df4UnsubscribeCount"] == 42
    assert guests["stack4df4SubscribeReceiptGrepCount"] == 63
    assert guests["crosvmProcessesAfterStop"] == 0

    # Internal arithmetic consistency across all 21 runs and SHA256SUMS parity for every odd_run_identity.json.
    runs = summary_doc["runs"]
    assert sum(r["assessmentCount"] for r in runs) == totals["totalCodSamplesEvaluated"]
    assert sum(r["gate7423Count"] for r in runs) == totals["totalEngagementGates7423"]
    assert sum(r["gate7423Count"] - r["candidateGateConsumerCount"] for r in runs) == 0
    assert sum(r["status7424Count"] for r in runs) == totals["totalStatusFrames7424And0x4df4"]
    assert sum(r["someip0x4df4FrameCount"] for r in runs) == totals["totalStatusFrames7424And0x4df4"]
    assert max(r["maxEvalLatencyMs"] for r in runs) == totals["worstEvalLatencyMs"]
    assert sum(r["collisionsCount"] for r in runs) == 0
    assert max(r["maxWeatherReadbackError"] for r in runs) == 0.0
    assert all(r["someipRemoteSubscribeAccepted"] is True for r in runs)
    assert all(r["someipLocalNetworkServiceSubscribed"] is True for r in runs)
    for r in runs:
        sum_key = f"./runs/{r['runKey']}/odd_run_identity.json"
        assert sum_key in sums_map, sum_key
        assert sums_map[sum_key] == r["oddRunIdentitySha256"], sum_key

    assert insp_doc["zeroOddSysmlDiffToExecutionCommit"] is True
    ri = insp_doc["realizationInspection"]
    assert ri["evidenceId"] == "EVID-ODD-022"
    assert ri["sysmlItemName"] == "oddMonitorRealizationAndStaticInspectionEvidence"
    assert len(ri["scannedFiles"]) == 10
    assert ri["zeroHardcodedThresholdOverrides"] is True
    assert ri["hardcodedOverrideHits"] == []
    assert ri["zeroParallelOddCopies"] is True
    assert ri["parallelOddCopyHits"] == []
    assert ri["zeroAebsStaticInterfaces"] is True
    assert ri["aebsStaticHits"] == []
    assert ri["scorePathRealized"] is True
    assert ri["scorePathMissing"] == []

    repro = insp_doc["independentOpenOddReproduction"]
    assert repro["reproducedFromCommit"] == EXEC_COMMIT
    assert repro["executionTree"] == EXEC_TREE
    assert repro["exportBundleSha256"] == EXPORT_BUNDLE_SHA256
    assert repro["reproducedOpenOddSha256"] == OPENODD_SHA256
    assert repro["matchesAll21RunIdentities"] is True
    assert repro["projectedRuntimeFilesMatched"] == 11
    assert repro["vsomeipServiceBeforeEventsKeyOrderVerified"] is True
    assert repro["zeroStrayCommittedArtifactsVerified"] is True
    assert repro["mismatches"] == 0

    live = insp_doc["liveSomeIpAndGuestReceipts"]
    assert live["sdvCoreGetenforce"] == "Enforcing"
    assert live["sdvIviGetenforce"] == "Enforcing"
    assert live["sdvCoreSiblings0x4deeTo0x4df3Unchanged"] is True
    assert live["sdvIviImagesUnchanged"] is True
    assert live["remoteSubscribeAcceptedRuns"] == 21
    assert live["localNetworkServiceSubscribedRuns"] == 21
    assert live["rejectedSubscriptions"] == 0
    assert live["vsomeipKeyOrderBugWarnings"] == 0
    assert live["oddAppApkBuiltSha256"] == APK_SHA256
    assert live["oddAppApkInstalledOnIvi"] is False

    # Public hygiene guard across every committed evidence file (canonical ruleset + generic operator/path guards).
    for p in EV_DIR.iterdir():
        txt = p.read_text(encoding="utf-8")
        rel = p.relative_to(ROOT).as_posix()
        assert check_public_hygiene.check_text(rel, txt) == [], rel
        assert not re.search(r"\beng\.[a-z0-9_-]+:", txt, re.I), p.name
        assert "/home/" not in txt and "/Users/" not in txt, p.name

    # Verify all 11 REQ-ODD-013 configRoleDigests against git show EXEC_COMMIT:<repoPath> when commit is local.
    has_commit = subprocess.run(["git", "cat-file", "-e", f"{EXEC_COMMIT}^{{commit}}"], cwd=ROOT, capture_output=True)
    if has_commit.returncode == 0:
        for role_entry in summary_doc["configRoleDigests"].values():
            blob = subprocess.run(
                ["git", "show", f"{EXEC_COMMIT}:{role_entry['repoPath']}"],
                cwd=ROOT,
                capture_output=True,
                check=True,
            ).stdout
            assert hashlib.sha256(blob).hexdigest() == role_entry["sha256"], role_entry["repoPath"]

    # A full clone of main can lack the pre-squash export commit. Use the
    # squash only after proving the whole tree is the one the export read.
    model_inputs = [r for r in summary_doc["configRoleDigests"].values() if r["repoPath"].endswith(".sysml")]
    assert len(model_inputs) == 9
    for revision in (MODEL_COMMIT, MODEL_SQUASH):
        tree = subprocess.run(["git", "rev-parse", "--verify", f"{revision}^{{tree}}"], cwd=ROOT, capture_output=True)
        if tree.returncode != 0:
            continue
        assert tree.stdout.decode().strip() == MODEL_TREE, revision
        for role in model_inputs:
            source = subprocess.check_output(["git", "show", f"{revision}:{role['repoPath']}"], cwd=ROOT)
            assert hashlib.sha256(source).hexdigest() == role["sha256"], role["repoPath"]
        break
    else:
        assert subprocess.check_output(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT).strip() == b"true"


def test_live_exporter_role_uses_the_system_source_without_renaming_its_key() -> None:
    code = strip_comments(SLICE.read_text(encoding="utf-8"))
    topology = braced_body(code, "part oddMonitoringBenchRuntimeTopology : ODDMonitoringBenchRuntimeTopology")
    role = braced_body(topology, "part :>> framingModelConfigRole")
    assert 'attribute :>> roleName = "sysml_framing";' in role
    assert 'attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_system.sysml";' in role


def test_current_topology_redirects_only_the_seven_moved_configuration_inputs() -> None:
    recorded = json.loads((EV_DIR / "session_summary.json").read_text(encoding="utf-8"))["configRoleDigests"]
    expected = {role: entry["repoPath"] for role, entry in recorded.items()}
    # The exporter keeps this key. Only the live source path changes, never the run record.
    assert expected["sysml_framing"] == "textual-notation-of-model/packages/features/odd/odd_monitoring_framing.sysml"
    expected["sysml_framing"] = "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_system.sysml"
    for role, owner in {
        "sysml_operational_context": "adas-ad",
        "sysml_needs_and_requirements": "adas-ad",
        "sysml_functional_architecture": "adas-ad",
        "sysml_logical_architecture": "adas-ad",
        "sysml_physical_software_realization": "adas-ad",
        "sysml_verification_and_bench_topology": "verification",
    }.items():
        original = Path(expected[role])
        assert ROOT / original.parent == ODD_DIR
        expected[role] = f"textual-notation-of-model/packages/shared-assets/{owner}/{original.name}"

    code = strip_comments(SLICE.read_text(encoding="utf-8"))
    topology = braced_body(code, "part oddMonitoringBenchRuntimeTopology : ODDMonitoringBenchRuntimeTopology")
    parts = {
        "framingModelConfigRole": "sysml_framing",
        "operationalDomainModelConfigRole": "sysml_operational_domain_types",
        "operationalContextModelConfigRole": "sysml_operational_context",
        "needsRequirementsModelConfigRole": "sysml_needs_and_requirements",
        "functionalArchitectureModelConfigRole": "sysml_functional_architecture",
        "logicalArchitectureModelConfigRole": "sysml_logical_architecture",
        "physicalSoftwareModelConfigRole": "sysml_physical_software_realization",
        "variabilityConfigRole": "sysml_variability_configuration",
        "verificationEvidenceModelConfigRole": "sysml_verification_and_bench_topology",
        "openOddExporterConfigRole": "adr0011_openodd_json_exporter",
        "benchContractsConfigRole": "wire_payload_contracts",
    }
    assert set(parts.values()) == set(expected)
    # A duplicate with a different body shape must not disappear from the comparison.
    for field in ("roleName", "repoPath"):
        assert len(re.findall(rf"\battribute\s*:>>\s*{field}\b", topology)) == len(parts), field
    roles = re.findall(
        r'\bpart\s*:>>\s*(\w+)\s*\{\s*attribute\s*:>>\s*roleName\s*=\s*"([^"]+)";\s*'
        r'attribute\s*:>>\s*repoPath\s*=\s*"([^"]+)";\s*\}',
        topology,
    )
    assert sorted(roles) == sorted((part, role, expected[role]) for part, role in parts.items())
    assert all((ROOT / path).is_file() for _, _, path in roles)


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
        r"requirement\s+<'(REQ-ODD-\d+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", needs_code
    ):
        body = braced_body(needs_code, f"requirement <'{req_id}'> {req_usage} : {req_type}")
        st = re.findall(r"attribute\s*:>>\s*verificationStatus\s*=\s*VVStatus::(\w+)\s*;", body)
        assert len(st) == 1, req_id
        req_statuses[req_id] = st[0]

    cases = verdicts_doc["cases"]
    assert [c["caseId"] for c in cases] == [f"VC-ODD-{i:03d}" for i in range(1, 14)]
    for entry in cases:
        derived_verdict = calc_map[entry["outcome"]]
        assert entry["verdict"] == derived_verdict, entry["caseId"]
        expected_vvstatus = status_rule[derived_verdict]
        assert req_statuses[entry["requirementId"]] == expected_vvstatus, (entry["caseId"], entry["requirementId"])

    # Stakeholder needs (NEED-ODD-001..010) stay validation-planned with zero VVStatus::Completed closure.
    need_decls = re.findall(r"requirement\s+<'(NEED-ODD-\d+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", needs_code)
    assert len(need_decls) == 10
    for need_id, need_usage, need_type in need_decls:
        nbody = braced_body(needs_code, f"requirement <'{need_id}'> {need_usage} : {need_type}")
        assert "verificationStatus" not in nbody and "VVStatus::Completed" not in nbody, need_id


def test_sysml_retains_all_22_evidence_records_and_exposes_them_in_assurance_view() -> None:
    summary = json.loads((EV_DIR / "session_summary.json").read_text(encoding="utf-8"))
    raw = SLICE.read_text(encoding="utf-8")
    code = strip_comments(raw)
    assert "no case has started" not in raw.lower()
    assert "no record exists" not in raw.lower()

    run_items = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*RetainedODDMonitoringRunEvidence\b", code)
    insp_items = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*RetainedODDMonitoringRealizationInspection\b", code)
    assert len(run_items) == 21
    assert len(insp_items) == 1

    view_body = braced_body(code, "view oddMonitoringAssuranceView")
    for uname in [*run_items, *insp_items]:
        assert f"expose {uname};" in view_body, uname

    for r in summary["runs"]:
        assert f'{r["evidenceId"]}.' in raw, r["evidenceId"]
        assert f'attribute :>> runIdentity = "{r["runIdentity"]}";' in code, r["runIdentity"]
        assert f"attribute :>> scenario = ODDMonitoringScenarioIdentity::{r['scenarioEnum']};" in code, r["runIdentity"]
        assert f'sha256={r["oddRunIdentitySha256"]}' in code, r["runIdentity"]
        assert f'writtenWallUtc={r["writtenWallUtc"]}' in code, r["runIdentity"]
        assert f'assessments={r["assessmentCount"]} maxEvalLatencyMs={r["maxEvalLatencyMs"]}' in code, r["runIdentity"]
        assert f'gate7423={r["gate7423Count"]} candidateGateMatches={r["candidateGateConsumerCount"]}/{r["gate7423Count"]}' in code, r["runIdentity"]
        assert f'status7424={r["status7424Count"]} someip0x4df4={r["someip0x4df4FrameCount"]}' in code, r["runIdentity"]
        assert f'client={r["someipRemoteClientEndpoint"]}' in code, r["runIdentity"]

    assert "EVID-ODD-022." in raw
    insp_doc = json.loads((EV_DIR / "inspection_and_reproduction.json").read_text(encoding="utf-8"))
    ev22_body = braced_body(code, "item oddMonitorRealizationAndStaticInspectionEvidence : RetainedODDMonitoringRealizationInspection")
    for token in (
        insp_doc["realizationInspection"]["inspectedRealization"],
        "10 C++20 files scanned",
        "zeroHardcodedThresholdOverrides=true (0 hits)",
        "zeroParallelOddCopies=true (0 hits)",
        "zeroAebsStaticInterfaces=true (0 hits)",
        "scorePathRealized=true (0 missing)",
        f"sha256={OPENODD_SHA256}",
        f"exportBundleSha256={EXPORT_BUNDLE_SHA256}",
        f"modelGitCommit={MODEL_COMMIT}",
        "de4sdv-static-realization-inspector",
        "Makes no safety, freedom-from-interference, SOTIF, compliance, or product-line admission claim.",
    ):
        assert token in ev22_body, token

    for uname in [*run_items, *insp_items]:
        item_type = (
            "RetainedODDMonitoringRunEvidence"
            if uname in run_items
            else "RetainedODDMonitoringRealizationInspection"
        )
        ibody = braced_body(code, f"item {uname} : {item_type}")
        assert 'attribute :>> configurationIdentity = "ODD-CONFIG-001";' in ibody, uname
        assert f'attribute :>> receiptSha256 = "{RECEIPT_SHA256}";' in ibody, uname
        assert f'attribute :>> modelRevision = "{EXEC_COMMIT}";' in ibody, uname

    # Cross-file parity: README.md, guide, and SysML agree on headline metrics and commit.
    ev_readme = (EV_DIR / "README.md").read_text(encoding="utf-8")
    guide_text = (ROOT / "docs/guides/odd-monitoring-increment.md").read_text(encoding="utf-8")
    for token in ("odd-live-20261206", "7ecb7ac8", "e5735996", "10.179 ms", "1,372"):
        assert token in ev_readme, token
        assert token in raw, token
        assert token in guide_text, token

    assert code.count('attribute verificationStatus : ScalarValues::String = "Pass (bounded)";') == 13
    assert '"Not started"' not in code


def test_executed_odd_bench_files_remain_byte_identical_to_7ecb7ac8() -> None:
    """Condition of record: executed bench files and OpenODD exporter stay byte-identical to 7ecb7ac8."""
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
            "implementation/odd-monitoring-bench/contracts",
            "implementation/odd-monitoring-bench/monitor",
            "implementation/odd-monitoring-bench/candidate-gate",
            "implementation/odd-monitoring-bench/ivi-status",
            "implementation/odd-monitoring-bench/ivi-status-app",
            "implementation/odd-monitoring-bench/score-build",
            "implementation/odd-monitoring-bench/world-side",
            "implementation/odd-monitoring-bench/evaluators",
            "scripts/export_odd_openodd_json.py",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert diff.stdout.strip() == "", f"Executed ODD bench files drifted from {EXEC_COMMIT}:\n{diff.stdout}"


def test_odd_upstream_record_and_implementation_readmes_document_live_campaign() -> None:
    upstream = (ODD_DIR / "upstream.md").read_text(encoding="utf-8")
    for token in ("odd-live-20261206", "CARLA `1.0`", "`0.6.0`", "`CP2A.260605.016`", "odd_monitoring_verification_evidence.sysml"):
        assert token in upstream, token

    bench_readme = (ROOT / "implementation/odd-monitoring-bench/README.md").read_text(encoding="utf-8")
    assert "odd-live-20261206" in bench_readme
    assert "VVStatus::Completed" in bench_readme
    assert "GAP-ODD-003" in bench_readme

    impl_readme = (ROOT / "implementation/README.md").read_text(encoding="utf-8")
    assert "odd-live-20261206" in impl_readme
    assert "7ecb7ac8" in impl_readme

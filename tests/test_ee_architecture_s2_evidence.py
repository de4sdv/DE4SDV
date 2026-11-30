"""Pins for INC-EE-001 Phase 10 slice 10b retained evidence (campaign EE-S2-20261129)."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
EV_DIR = ROOT / "implementation" / "ee-architecture-bench" / "evidence" / "ee-s2-20261129"
EE_DIR = ROOT / "textual-notation-of-model" / "packages" / "features" / "ee"
SLICE = EE_DIR / "ee_architecture_verification_evidence.sysml"
NEEDS = EE_DIR / "ee_architecture_needs_requirements.sysml"

EXEC_COMMIT = "95d636710f674e2fee3f401469e5d07ee0bc4793"
EXEC_TREE = "3cac72dd7946591c93d5984c0f9e89a571af3970"
RECEIPT_SHA256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7"
EMPTY_DIFF_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def _derive_verdict_map_from_slice() -> dict[str, str]:
    """Parse MapEEVehicleNetworkEvidenceOutcomeToVerdict directly from SysML (no hand map)."""
    code = strip_comments(SLICE.read_text(encoding="utf-8"))
    enum_body = braced_body(code, "enum def EEVehicleNetworkEvidenceOutcome")
    outcomes = re.findall(r"(?m)^\s*(\w+)\s*;", enum_body)
    calc_body = braced_body(code, "calc def MapEEVehicleNetworkEvidenceOutcomeToVerdict")
    explicit = dict(
        re.findall(
            r"outcome\s*==\s*EEVehicleNetworkEvidenceOutcome::(\w+)\s*\?\s*VerdictKind::(\w+)",
            calc_body,
        )
    )
    else_match = re.findall(r"\belse\s+VerdictKind::(\w+)\s*;", calc_body)
    assert len(else_match) == 1
    default = else_match[0]
    return {o: explicit.get(o, default) for o in outcomes}


def test_committed_evidence_files_exist_nonempty_and_parse_cleanly() -> None:
    expected = {
        "README.md",
        "SHA256SUMS",
        "inspection_and_reproduction.json",
        "session_summary.json",
        "verdicts.json",
    }
    actual = {p.name for p in EV_DIR.iterdir() if p.is_file()}
    assert actual == expected
    for name in expected:
        assert (EV_DIR / name).stat().st_size > 0, name
    for name in ("verdicts.json", "session_summary.json", "inspection_and_reproduction.json"):
        json.loads((EV_DIR / name).read_text(encoding="utf-8"))
    checksum_lines = [ln for ln in (EV_DIR / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(checksum_lines) == 243


def test_verdicts_and_requirement_vvstatus_derive_cleanly_from_slice_calc() -> None:
    verdicts_doc = json.loads((EV_DIR / "verdicts.json").read_text(encoding="utf-8"))
    assert verdicts_doc["executionCommit"] == EXEC_COMMIT
    assert verdicts_doc["executionTree"] == EXEC_TREE
    assert verdicts_doc["receiptSha256"] == RECEIPT_SHA256
    assert verdicts_doc["gitDiffSha256"] == EMPTY_DIFF_SHA256
    assert verdicts_doc["requireFullRunSet"] is True
    assert verdicts_doc["preliminaryHostVerdictsReproducedIdentically"] is True
    assert verdicts_doc["adversarialMissingRunFailClosedVerified"] is True

    calc_map = _derive_verdict_map_from_slice()
    status_rule = {"pass": "Completed", "fail": "Completed", "inconclusive": "CompletedUnsuccessful"}

    needs_code = strip_comments(NEEDS.read_text(encoding="utf-8"))
    req_statuses: dict[str, str] = {}
    for m in re.finditer(r"\brequirement\s+<'(REQ-EE-\d+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", needs_code):
        req_id, req_usage, req_type = m.group(1), m.group(2), m.group(3)
        body = braced_body(needs_code, f"requirement <'{req_id}'> {req_usage} : {req_type}")
        st = re.findall(r"attribute\s*:>>\s*verificationStatus\s*=\s*VVStatus::(\w+)\s*;", body)
        assert len(st) == 1, req_id
        req_statuses[req_id] = st[0]

    assert sorted(verdicts_doc["verdicts"]) == [f"VC-EE-{i:03d}" for i in range(1, 11)]
    for cid, entry in verdicts_doc["verdicts"].items():
        derived_verdict = calc_map[entry["outcome"]]
        assert entry["verdict"] == derived_verdict, cid
        expected_vvstatus = status_rule[derived_verdict]
        assert req_statuses[entry["requirementId"]] == expected_vvstatus, (cid, entry["requirementId"])


def test_sysml_retains_all_19_evidence_records_and_exposes_them_in_assurance_view() -> None:
    summary = json.loads((EV_DIR / "session_summary.json").read_text(encoding="utf-8"))
    assert summary["runCount"] == 17
    assert summary["rawVsCampaignRecordDiscrepancies"] == 0
    assert summary["vxedgeManifestValidate"]["exitCode"] == 0

    raw = SLICE.read_text(encoding="utf-8")
    code = strip_comments(raw)
    assert "no case has started" not in raw.lower()
    assert "no record exists yet" not in raw.lower()

    run_items = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*RetainedEEVehicleNetworkRunEvidence\b", code)
    insp_items = re.findall(r"(?m)^  item\s+(\w+)\s*:\s*RetainedEEVehicleNetworkRealizationInspection\b", code)
    assert len(run_items) == 17
    assert len(insp_items) == 2

    view_body = braced_body(code, "view eeArchitectureAssuranceView")
    for uname in [*run_items, *insp_items]:
        assert f"expose {uname};" in view_body, uname

    # Every committed run in session_summary.json appears in its SysML RetainedEEVehicleNetworkRunEvidence item.
    for r in summary["runs"]:
        assert f'{r["evidenceId"]}.' in raw, r["evidenceId"]
        assert f'attribute :>> runIdentity = "{r["runIdentity"]}";' in code, r["runIdentity"]
        assert f"attribute :>> route = EEVehicleNetworkRouteIdentity::{r['route']};" in code, r["runIdentity"]
        assert f"attribute :>> scenario = EEVehicleNetworkScenarioIdentity::{r['scenario']};" in code, r["runIdentity"]

    for ev_id in ("EVID-EE-018", "EVID-EE-019"):
        assert f"{ev_id}." in raw, ev_id


def test_executed_bench_runtime_files_remain_byte_identical_to_95d63671() -> None:
    """Condition of record: files that ran on the Linux host stay byte-identical to 95d63671."""
    # Only enforce when EXEC_COMMIT exists in local git history (skip gracefully on shallow clones without it).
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
            "implementation/ee-architecture-bench/contracts",
            "implementation/ee-architecture-bench/nodes",
            "implementation/ee-architecture-bench/runner",
            "implementation/ee-architecture-bench/evaluators",
            "implementation/ee-architecture-bench/BUILD.bazel",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert diff.stdout.strip() == "", f"Executed bench files drifted from {EXEC_COMMIT}:\n{diff.stdout}"


def test_root_upstream_index_and_ee_record_document_vxedge() -> None:
    index_text = (ROOT / "UPSTREAM.md").read_text(encoding="utf-8")
    vxedge_rows = [line for line in index_text.splitlines() if line.startswith("| [vxedge](https://vxedge.dev)")]
    assert len(vxedge_rows) == 1
    row = vxedge_rows[0]
    assert "https://github.com/vxedge/docs" in row
    assert "ee_architecture_verification_evidence.sysml" in row
    assert "textual-notation-of-model/packages/features/ee/upstream.md" in row
    assert "does not launch containers through `vxedge vehicle up`" in row
    # UPSTREAM.md must not repeat versions so it cannot drift from the record.
    assert "0.30.0" not in row

    score_rows = [line for line in index_text.splitlines() if line.startswith("| Eclipse S-CORE:")]
    assert len(score_rows) == 1
    assert "implementation/ee-architecture-bench/README.md" in score_rows[0]

    ee_upstream = (ROOT / "textual-notation-of-model/packages/features/ee/upstream.md").read_text(encoding="utf-8")
    assert "## Verification bench" in ee_upstream
    assert "https://vxedge.dev" in ee_upstream
    assert "https://github.com/vxedge/docs" in ee_upstream
    assert "`0.30.0`" in ee_upstream
    assert "`vxedge.io/v1`" in ee_upstream
    assert "`vxedge manifest validate`" in ee_upstream
    assert "For this increment DE4SDV has built and run nothing." not in ee_upstream

"""System 2 trace responsibility and inspection plans, not inspection results."""

import re
from collections import Counter

import pytest

from sysml_shapes import (
    MODEL_ROOT, bound_requirement_verifications, braced_body, code_with_offsets,
    strip_comments, verification_code, verification_definition_bodies, verification_usages,
)


ROOT = MODEL_ROOT / "packages/shared-assets/verification"
ASSURANCE = ROOT / "aebs_assurance_needs_requirements.sysml"
INSPECTIONS = ROOT / "aebs_assurance_inspections.sysml"
TEAM = "assuranceContext.engineeringTeam"
CASES = {
    "classification": (
        "011", "reqKeepProductLineClassificationExplicit",
        "every AEBS behavior and scope element", "common capability, feature, variation and variant",
        "list all aebs behaviors and scope elements from the model at this revision.",
        "compare the classifications with the governed scope and feature model",
    ),
    "requirementTrace": (
        "012", "reqTraceRequirementVVAndGaps",
        "every draft AEBS requirement",
        "source, stakeholder need, unresolved gaps, validation reference and controlled V&V planning attachment",
        "enumerate draft aebs requirements from the product and assurance baselines.",
        "compare both endpoints of each link with the controlled trace matrix",
    ),
    "contractBoundary": (
        "013", "reqTraceEvidenceContractsToControlledBoundary",
        "every AEBS evidence contract", "operational boundary, assumptions, source constraints and exclusions",
        "enumerate aebs evidence contracts from their declarations, including contracts without runs.",
        "resolve each contract link against its own controlled boundary",
    ),
}


def _code(source):
    return " ".join(re.sub(r"\bdoc\b", "", verification_code(source)).split())


def _body(code, header):
    assert code.count(header + " {") == 1, header
    return braced_body(code, header + " ").strip()


def _instruction(source, start, declaration):
    body = braced_body(source[start:], declaration)
    doc = re.match(r"\s*doc\s*/\*(.*?)\*/", body, re.DOTALL)
    assert doc, declaration
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", doc[1]).lower().split())


def test_trace_maintenance_is_allocated_to_the_teams_logical_stewardship():
    code = _code(ASSURANCE.read_text(encoding="utf-8"))
    assignments = re.findall(r"\ballocation (\w+) allocate ([\w.]+) to ([\w.]+);", code)
    assert Counter(assignments) == Counter([
        ("reqEvidenceResponsibility", "reqTraceRequirementVVAndGaps", f"{TEAM}.maintainTraces"),
        ("traceMaintenanceResponsibility", f"{TEAM}.maintainTraces", f"{TEAM}.traceStewardship"),
    ])
    assert code.count("allocate ") == len(assignments)
    assert _body(code, "part assuranceContext : SystemContext") == (
        "part engineeringTeam : AEBSAssuranceTeam :>> systemOfInterest;"
    )
    assert _body(code, "part def AEBSAssuranceTeam") == (
        "action maintainTraces : MaintainAEBSRequirementTraces; "
        "part traceStewardship : AEBSTraceStewardshipLogicalSystem;"
    )
    assert _body(code, "#LogicalArchitecture part def AEBSTraceStewardshipLogicalSystem") == (
        "ref occurrence controlledWork : EngineeringIncrement; "
        "attribute baselineRevision : ScalarValues::String; "
        "attribute traceRegisterLocation : ScalarValues::String;"
    )
    assert "#Physical" not in code


def _inspection_source():
    return INSPECTIONS.read_text(encoding="utf-8") if INSPECTIONS.is_file() else ""


@pytest.mark.parametrize("name", CASES)
def test_inspection_targets_the_controlled_work_and_checks_its_own_criterion(name):
    number, requirement, population, fields, inventory, comparison = CASES[name]
    definition = name[0].upper() + name[1:] + "Inspection"
    source = _inspection_source()
    code = _code(source)
    bodies = dict(verification_definition_bodies(code))
    assert definition in bodies, f"missing inspection for {requirement}"
    body = bodies[definition]
    assert f"private import DE4SDV_AEBSAssuranceNeedsRequirements::{requirement};" in code
    assert bound_requirement_verifications(code).count((
        name + "Objective", requirement, "increment", "workUnderReview", "AEBSAssuranceReview",
    )) == 1
    assert _body(body, f"objective {name}Objective") == (
        f"verify {requirement} {{ subject increment = verifiedBench.workUnderReview; }}"
    )
    usage = name + "Inspection"
    named = " ".join(strip_comments(source).split())
    assert named.count(f"verification <'VC-AEBS-S2-{number}'> {usage} : {definition} {{") == 1
    assert _body(code, f"verification <''> {usage} : {definition}") == (
        "@VerificationMethod{ kind = inspect; } subject verifiedBench :> assuranceReview;"
    )
    assert _body(code, "part assuranceInspectionTeam").count(f"perform {usage};") == 1
    assert body.count("@VerificationMethod{") == 3
    assert body.strip().startswith("subject verifiedBench : AEBSAssuranceReview;")
    assert body.count("return verdict") == 1 and body.strip().endswith(
        "return verdict : VerdictKind = evaluateData.verdict;"
    )
    collect = _body(body, "action collectData")
    assert "in baselineRevision : String = verifiedBench.stewardship.baselineRevision;" in collect
    assert "in traceRegisterLocation : String = verifiedBench.stewardship.traceRegisterLocation;" in collect
    assert "out item records : AEBSInspectionRecord;" in collect
    for action in ("collectData", "processData", "evaluateData"):
        assert "@VerificationMethod{ kind = inspect; }" in _body(body, f"action {action}")
    process = _body(body, "action processData")
    assert "in item records : AEBSInspectionRecord = collectData.records;" in process
    assert "out item findings : AEBSInspectionFindings;" in process
    evaluate = _body(body, "action evaluateData")
    assert "in item findings : AEBSInspectionFindings = processData.findings;" in evaluate
    assert "out verdict : VerdictKind = AEBSInspectionVerdict(findings);" in evaluate
    requirements = " ".join(strip_comments(ASSURANCE.read_text(encoding="utf-8")).split())
    raw = _body(requirements, f" {requirement} : RequirementCandidate")
    assert "subject increment : EngineeringIncrement;" in raw
    assert 'attribute :>> verificationMethod = "inspect";' in raw
    assert "attribute :>> verificationStatus = VVStatus::NotStarted;" in raw
    criteria = re.findall(r'attribute\s+:>>\s+successCriteria\s*=\s*"([^"]+)";', raw)
    assert len(criteria) == 1 and population in criteria[0] and fields in criteria[0]
    masked = code_with_offsets(source)
    case = braced_body(masked, f"verification def {definition}")
    for action, instruction in (("action collectData", inventory), ("action processData", comparison)):
        start = masked.index(case) + case.index(action)
        assert _instruction(source, start, action).startswith(instruction)


def test_trace_inspection_uses_revision_matched_sources_independent_of_the_register():
    source = _inspection_source()
    code = code_with_offsets(source)
    case = braced_body(code, "verification def RequirementTraceInspection")
    start = code.index(case)
    collect = _instruction(source, start + case.index("action collectData"), "action collectData")
    process = _instruction(source, start + case.index("action processData"), "action processData")
    assert "derive the controlled trace matrix" in collect
    assert "at the same revision" in collect and "independently of the register" in collect
    assert "verificationplan" in process and "by requirement id" in process
    assert "explicitly records no criterion gap" in process


def test_inspections_share_one_revision_and_fail_closed_on_incomplete_reviews():
    source = _inspection_source()
    code = _code(source)
    record = "item def AEBSInspectionRecord"
    assert _body(code, record) == (
        "attribute caseId : String; attribute reviewer : String; attribute revision : String; "
        "attribute expectedIds : String[*]; attribute observations : String[*];"
    )
    instruction = _instruction(source, code_with_offsets(source).index(record), record)
    assert "build the expected list from the controlled sources independently of the register." in instruction
    assert "each observed entry with its source location, including missing entries." in instruction
    assert Counter(verification_usages(code)) == Counter(
        (name + "Inspection", name[0].upper() + name[1:] + "Inspection") for name in CASES
    )
    assert len(re.findall(r"\bverify\b", code)) == len(CASES)
    assert len(verification_definition_bodies(code)) == len(CASES)
    assert len(re.findall(r"\bobjective\b", code)) == len(CASES)
    assert len(re.findall(r"\bperform\b", code)) == len(CASES)
    assert not re.search(r"\b(?:satisfy|allocate|requirement|IncrementCharter)\b|#Physical", code)
    assert _body(code, "part def AEBSAssuranceReview") == (
        "ref part stewardship : AEBSTraceStewardshipLogicalSystem; "
        "ref occurrence workUnderReview : EngineeringIncrement = stewardship.controlledWork;"
    )
    assert _body(code, "part assuranceReview : AEBSAssuranceReview") == (
        f"ref part :>> stewardship = {TEAM}.traceStewardship;"
    )
    findings = _body(code, "item def AEBSInspectionFindings")
    for field in ("procedureError", "baselineConfirmed", "violationFound"):
        assert f"attribute {field} : Boolean;" in findings
    for field in ("expectedCount", "checkedCount"):
        assert f"attribute {field} : Natural;" in findings
    assert _body(code, "calc def AEBSInspectionVerdict") == (
        "in findings : AEBSInspectionFindings; return verdict : VerdictKind = "
        "if findings.procedureError? VerdictKind::error "
        "else if not findings.baselineConfirmed? VerdictKind::inconclusive "
        "else if findings.violationFound? VerdictKind::fail "
        "else if findings.expectedCount > 0 and findings.checkedCount == findings.expectedCount? VerdictKind::pass "
        "else VerdictKind::inconclusive;"
    )

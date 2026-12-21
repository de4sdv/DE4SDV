"""Check native AEBS verification plans without treating gaps as success criteria."""

from __future__ import annotations

import re
from pathlib import Path

from sysml_shapes import code_with_offsets

ROOT = Path(__file__).parents[1]
MODEL_PATHS = (
    ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml",
    ROOT / "textual-notation-of-model/packages/shared-assets/verification/aebs_assurance_needs_requirements.sysml",
)
MD_PATH = (
    ROOT / "methodologies/sysmod-sysmlv2/pilots/aebs-needs-requirements.md"
)

# A valid method on the wrong obligation is still a change to the review plan.
METHODS = {
    "analyze": ("001",),
    "demo": ("002", "004"),
    "inspect": ("005", "006", "007", "S2-001"),
    "test": ("003", "008", "009", "010", "011", "012", "013", "014", "015"),
}

# Regression anchors: a short name must still identify the same usage.
REQ_TO_USAGE = {
    "REQ-AEBS-001": "reqDetectForwardCollisionRisk",
    "REQ-AEBS-002": "reqProvideCollisionWarning",
    "REQ-AEBS-003": "reqCommandEmergencyBraking",
    "REQ-AEBS-004": "reqAllowDriverOverride",
    "REQ-AEBS-005": "reqDetectAEBSFailureCondition",
    "REQ-AEBS-006": "reqKeepProductLineClassificationExplicit",
    "REQ-AEBS-007": "reqTraceRequirementVVAndGaps",
    "REQ-AEBS-S2-001": "reqTraceEvidenceContractsToControlledBoundary",
    "REQ-AEBS-008": "reqResistFalseReaction",
    "REQ-AEBS-009": "reqHandleDegradedUnavailableInputs",
    "REQ-AEBS-010": "reqPedestrianTargetResponse",
    "REQ-AEBS-011": "reqBicycleTargetResponse",
    "REQ-AEBS-012": "reqResistFalseBrakingCommand",
    "REQ-AEBS-013": "reqIndicateDegradedUnavailableStatus",
    "REQ-AEBS-014": "reqPedestrianTargetControlledResponse",
    "REQ-AEBS-015": "reqBicycleTargetControlledResponse",
}


def test_every_aebs_requirement_states_native_verification_attributes():
    seen = set()
    for path in MODEL_PATHS:
        raw = path.read_text(encoding="utf-8")
        code = code_with_offsets(raw)
        for match in re.finditer(r"\brequirement\s+<[^>]+>\s+(req\w+)\s*:\s*\w+\s*\{", code):
            header = raw[match.start():match.end()]
            [req_id] = re.findall(r"<'([^']+)'>", header)
            assert req_id not in seen and REQ_TO_USAGE[req_id] == match[1]
            seen.add(req_id)
            # Inspect direct attributes only, not examples in doc blocks or nested constraints.
            start = match.end()
            depth = 1
            fields = []
            for token in re.finditer(r"[{}]|\battribute\b", code[start:]):
                if depth == 1 and token[0] == "attribute":
                    offset = start + token.start()
                    fields.append(raw[offset:code.index(";", offset) + 1])
                depth += (token[0] == "{") - (token[0] == "}")
                if not depth:
                    break
            assert not depth, req_id
            [method] = [field for field in fields if "verificationMethod" in field]
            [kind] = [key for key, ids in METHODS.items() if req_id.removeprefix("REQ-AEBS-") in ids]
            assert method == f'attribute :>> verificationMethod = "{kind}";', req_id
            assert [field for field in fields if "verificationStatus" in field] == [
                "attribute :>> verificationStatus = VVStatus::NotStarted;"
            ], req_id
            criteria = [field for field in fields if "successCriteria" in field]
            if path == MODEL_PATHS[0]:
                assert not criteria, f"{req_id}: open product criteria need review before promotion"
            else:
                assert len(criteria) == 1 and re.search(r'= "[^\"]+";', criteria[0]), req_id
    assert seen == set(REQ_TO_USAGE)


def test_product_planning_traces_each_candidate_to_its_own_open_criteria():
    # The second set of ends matters: shared conditions cannot replace a
    # target's criteria. Two similar plans must not authorize one another.
    expected = {
        "operatingConditionsGap": (1, 2, 3, 8, 10, 11, 12, 14, 15),
        "detectionCriteriaGap": (1,), "warningCriteriaGap": (2,), "brakingActivationGap": (3,),
        "nonActivationGap": (8, 12), "overrideCriteriaGap": (3, 4), "failureDetectionGap": (5,),
        "nonActivationScenarioGap": (8, 12), "degradedStateOwnershipGap": (9, 13),
        "regulatoryApplicabilityGap": (10, 11, 14, 15),
        "pedestrianTargetGap": (10, 14), "bicycleTargetGap": (11, 15),
    }
    code = code_with_offsets(MODEL_PATHS[0].read_text(encoding="utf-8"))
    gaps = set(re.findall(r"\bitem\s+(\w+)\s*:\s*IncrementGap\b", code))
    assert expected.keys() <= gaps
    pairs = [(REQ_TO_USAGE[f"REQ-AEBS-{n:03}"], gap) for gap, numbers in expected.items() for n in numbers]
    # Account for every dependency. Do not silently drop extra qualified or multi-end links.
    links = re.findall(r"\bdependency\s+\w+\s+from\s+(\w+)\s+to\s+([\w:]+)\s*;", code)
    assert len(links) == len(re.findall(r"\bdependency\b", code))
    actual = []
    for source, target in links:
        if target.startswith("vehicleTargetAEBSFunctionalFlow::"):
            assert target.split("::")[-1] not in gaps
            continue
        assert target in gaps, target
        actual.append((source, target))
    assert sorted(actual) == sorted(pairs)
    assert {source for source, _ in pairs} == set(re.findall(r"\brequirement\s+<[^>]+>\s+(req\w+)\s*:", code))


def test_markdown_planning_section_documents_the_migration():
    markdown = MD_PATH.read_text(encoding="utf-8")
    assert "verificationMethod" in markdown
    assert "VVStatus" in markdown

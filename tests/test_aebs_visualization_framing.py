"""AEBS visualization: instrument boundary, predecessor, needs and requirements."""

import re
from collections import Counter
from pathlib import Path

import pytest

from sysml_shapes import braced_body, code_with_offsets, strip_comments

MODEL_DIR = Path("textual-notation-of-model/packages/shared-assets/verification")
ENGINEERING_NEEDS = MODEL_DIR / "aebs_assurance_needs_requirements.sysml"
VEHICLE_NEEDS = Path("textual-notation-of-model/packages/shared-assets/adas-ad/aebs_needs_requirements.sysml")
ASSURANCE = MODEL_DIR / "aebs_visualization_assurance.sysml"
OPERATIONAL = MODEL_DIR / "aebs_visualization_operational_context.sysml"
NEEDS = MODEL_DIR / "aebs_visualization_needs_requirements.sysml"
MW_EVIDENCE = (
    Path("textual-notation-of-model/packages/shared-assets/verification")
    / "platform_software_verification.sysml"
)


#: An optional SysML short name before a usage name (`requirement <'ID'> name`),
#: so a short-named usage never drops out of a population (#355 review R4).
SHORT_NAME = r"(?:<(?:'[^']*'|\w+)>\s*)?"
REQUIREMENT_USAGE = re.compile(rf"\brequirement\s+{SHORT_NAME}(\w+)\s*:\s*[\w:]+\s*\{{")
CANDIDATE_REQUIREMENT_USAGE = re.compile(
    rf"\brequirement\s+{SHORT_NAME}(req\w+)\s*:\s*VisualizationInstrumentRequirementCandidate\s*\{{"
)
NEED_USAGE = re.compile(rf"\brequirement\s+{SHORT_NAME}(need\w+)\s*:\s*\w+\s*\{{")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _existing_aebs_requirement_ids() -> set[str]:
    text = _read(VEHICLE_NEEDS) + "\n" + _read(ENGINEERING_NEEDS)
    return set(re.findall(r"REQ-AEBS-(?:S2-)?\d+", text))


def _existing_aebs_need_ids() -> set[str]:
    text = _read(VEHICLE_NEEDS) + "\n" + _read(ENGINEERING_NEEDS)
    return set(re.findall(r"N-AEBS-\d+", text))


def test_boundary_view_frames_the_instrument_concerns_for_their_reviewers() -> None:
    code = " ".join(code_with_offsets(_read(ASSURANCE)).split())
    view = braced_body(code, "view aebsVisualizationBoundaryAssuranceView")
    framed = braced_body(view, "viewpoint selectedBoundaryViewpoint : ArgumentationAssuranceViewpoint")
    concerns = re.findall(r"\bconcern (\w+) : ArgumentationAssuranceConcern \{", code)
    assert Counter(re.findall(r"\bframe (\w+);", framed)) == Counter(concerns)
    for name, specialist in (
        ("visualizationProvenanceConcern", "ProductLineEngineer"),
        ("visualizationBoundaryConcern", "VerificationEngineer"),
        ("predecessorIndependenceConcern", "Maintainer"),
    ):
        assert concerns.count(name) == 1
        body = braced_body(code, f"concern {name} : ArgumentationAssuranceConcern")
        holders = re.findall(r"\bstakeholder \w+ : (\w+);", body)
        assert {"SystemsEngineer", "OpenSourceReviewer", specialist} <= set(holders), name


def test_framing_declares_successor_dependency_to_mw010_decision() -> None:
    framing = " ".join(code_with_offsets(_read(ASSURANCE)).split())
    assert "private import DE4SDV_PlatformSoftwareVerification::successorIncrementDecision010;" in framing
    assert re.findall(r"\bdependency successorMandate from (\w+) to (\w+);", framing) == [
        ("system2VisualizationInstrument", "successorIncrementDecision010")
    ]


def test_predecessor_decision_exists_in_mw010_evidence_model() -> None:
    mw = _read(MW_EVIDENCE)
    assert "item successorIncrementDecision010 : IncrementLifecycleDecision" in mw


def test_framing_records_no_retroactive_mw010_claim() -> None:
    framing = _read(ASSURANCE)
    assert "neither satisfies its gate 8 retroactively" in framing
    assert "E-MW-011..E-MW-014" in framing


def test_framing_scope_excludes_production_hmi_and_safety_claims() -> None:
    framing = _read(ASSURANCE)
    text = " ".join(framing.replace("*", " ").split())
    assert "not a production driver HMI" in text
    assert "not a demonstration of the full Autoware stack, cluster display safety or human factors" in text
    assert "no safety, compliance or certification claim" in text


def test_needs_continue_existing_n_aebs_series_without_collision() -> None:
    needs = _read(NEEDS)
    planned = {
        "N-AEBS-009",
        "N-AEBS-010",
        "N-AEBS-011",
        "N-AEBS-012",
        "N-AEBS-013",
    }
    for need_id in planned:
        assert need_id in needs
    collisions = planned & _existing_aebs_need_ids()
    assert not collisions


def test_requirements_use_dedicated_s2_series_without_collision() -> None:
    needs = _read(NEEDS)
    planned = {f"REQ-AEBS-S2-{number:03d}" for number in range(2, 22)}
    for requirement_id in planned:
        assert requirement_id in needs
    collisions = planned & _existing_aebs_requirement_ids()
    assert not collisions


@pytest.mark.parametrize(
    "need_id,requirement_ids",
    [
        (
            "N-AEBS-009",
            {
                "REQ-AEBS-S2-002",
                "REQ-AEBS-S2-003",
                "REQ-AEBS-S2-004",
                "REQ-AEBS-S2-010",
                "REQ-AEBS-S2-012",
                "REQ-AEBS-S2-013",
            },
        ),
        ("N-AEBS-010", {"REQ-AEBS-S2-002", "REQ-AEBS-S2-014"}),
        ("N-AEBS-011", {"REQ-AEBS-S2-006", "REQ-AEBS-S2-007", "REQ-AEBS-S2-008", "REQ-AEBS-S2-009"}),
        ("N-AEBS-012", {"REQ-AEBS-S2-010", "REQ-AEBS-S2-011"}),
        ("N-AEBS-013", {"REQ-AEBS-S2-005"}),
    ],
)
def test_requirement_derivations_present(
    need_id: str, requirement_ids: set[str]
) -> None:
    needs = _read(NEEDS)
    # Method rule 4: a requirement derives from a need only through the
    # governed DerivesFromNeed connection (need -> derivedRequirement); the
    # former plain dependencies were converted under the same names. Usage
    # names carry the semantic target-need stem (e.g.
    # reqNonInterferenceDerivedFromNonInterference for N-AEBS-013); the legacy need ID
    # itself is pinned by each requirement's `source` attribute below.
    need_usage = {
        "N-AEBS-009": "needLiveVisualizationOnAAOS",
        "N-AEBS-010": "needPreservedSourceProvenance",
        "N-AEBS-011": "needFailClosedDegradation",
        "N-AEBS-012": "needCorrelatableEvidence",
        "N-AEBS-013": "needNonInterference",
    }
    for requirement_id in sorted(requirement_ids):
        usage_match = re.search(
            rf"\brequirement\s+(\w+)\s*:[^{{]+\{{\s*"
            rf"doc\s*/\*\s*{re.escape(requirement_id)}\b",
            needs,
        )
        assert usage_match, f"missing requirement usage for {requirement_id}"
        requirement_usage = usage_match.group(1)
        derivation = re.search(
            rf"\bconnection\s+\w+\s*:\s*DerivesFromNeed\s+connect\s+"
            rf"{re.escape(need_usage[need_id])}\s+to\s+{re.escape(requirement_usage)}\s*;",
            needs,
        )
        assert derivation, (
            f"missing DerivesFromNeed derivation for {requirement_id} -> {need_id}"
        )
        # The derivation matrix is additionally pinned by the requirement doc
        # and source attributes naming the legacy need IDs verbatim.
        seq = requirement_id.rsplit("-", 1)[1]
        candidates = (
            f"REQ-AEBS-S2-{seq} System 2 candidate derived from {need_id}",
            f"REQ-AEBS-S2-{seq} System 2 candidate derived from {need_id} and",
            f"REQ-AEBS-S2-{seq} System 2 candidate derived from ",
        )
        assert any(anchor in needs for anchor in candidates), (
            f"missing source attribution for {requirement_id} -> {need_id}"
        )


# Obligations moved out of acceptance criteria AC-AEBS-S2-003..006 (owner
# decision 2026-10-09) derive from their needs through the DerivesFromNeed
# application connection, never a plain dependency.
@pytest.mark.parametrize(
    "requirement_id,need_usage",
    [
        ("REQ-AEBS-S2-015", "needNonInterference"),
        ("REQ-AEBS-S2-016", "needPreservedSourceProvenance"),
        ("REQ-AEBS-S2-017", "needPreservedSourceProvenance"),
        ("REQ-AEBS-S2-018", "needPreservedSourceProvenance"),
        ("REQ-AEBS-S2-019", "needFailClosedDegradation"),
        ("REQ-AEBS-S2-020", "needFailClosedDegradation"),
        ("REQ-AEBS-S2-021", "needFailClosedDegradation"),
    ],
)
def test_moved_criterion_obligations_derive_through_derives_from_need(
    requirement_id: str, need_usage: str
) -> None:
    needs = _read(NEEDS)
    usage_match = re.search(
        rf"\brequirement\s+(\w+)\s*:[^{{]+\{{\s*"
        rf"doc\s*/\*\s*{re.escape(requirement_id)}\b",
        needs,
    )
    assert usage_match, f"missing requirement usage for {requirement_id}"
    requirement_usage = usage_match.group(1)
    assert re.search(
        rf"\bconnection\s+\w+\s*:\s*DerivesFromNeed\s+connect\s+"
        rf"{re.escape(need_usage)}\s+to\s+{re.escape(requirement_usage)}\s*;",
        needs,
    ), f"missing DerivesFromNeed derivation for {requirement_id}"


def test_no_plain_dependency_restates_a_requirement_derivation() -> None:
    # A plain dependency from a requirement to a need would be a parallel,
    # non-counting trace next to the DerivesFromNeed connection.
    needs = _read(NEEDS)
    plain = re.findall(r"\bdependency\s+\w+\s+from\s+req\w+\s+to\s+need\w+\s*;", needs)
    assert not plain, plain


def test_soi_definition_types_the_framed_visualization_test_system() -> None:
    framing = _read(ASSURANCE)
    assert "part def AEBSVisualizationTestSystem :> System2EngineeringAndAssuranceSystem {" in framing
    assert "part system2VisualizationInstrument : AEBSVisualizationTestSystem {" in framing


def _requirement_usages() -> dict[str, str]:
    """Every requirement usage of the VisualizationRequirements package -> its body."""
    package = braced_body(_read(NEEDS), "package VisualizationRequirements")
    usages = {}
    for match in REQUIREMENT_USAGE.finditer(code_with_offsets(package, keep_identifiers=True)):
        assert match[1] not in usages, match[1]
        usages[match[1]] = _brace_block(package, match.end() - 1)
    return usages


def test_population_patterns_see_short_named_usages() -> None:
    """`requirement <'ID'> name : T {` is a form the AEBS model uses, so a short
    name must not hide a usage from a population (#355 review R4)."""
    for pattern, name, kind in (
        (REQUIREMENT_USAGE, "reqPlanted", "VisualizationInstrumentRequirementCandidate"),
        (CANDIDATE_REQUIREMENT_USAGE, "reqPlanted", "VisualizationInstrumentRequirementCandidate"),
        (NEED_USAGE, "needPlanted", "VisualizationNeed"),
    ):
        for declaration in (
            f"requirement {name} : {kind} {{",
            f"requirement <'planted short name'> {name} : {kind} {{",
            f"requirement <'planted short name'>{name} : {kind} {{",
            f"requirement <R9> {name} : {kind} {{",
        ):
            assert [m[1] for m in pattern.finditer(declaration)] == [name], (pattern.pattern, declaration)


def test_the_requirement_population_includes_a_short_named_usage(monkeypatch) -> None:
    real = _read(NEEDS)
    start = real.index("{", real.index("package VisualizationRequirements")) + 1
    planted = (
        real[:start]
        + "\n    requirement <'planted short name'> reqPlantedShortNamed"
        " : VisualizationInstrumentRequirementCandidate {\n    }\n"
        + real[start:]
    )
    unplanted = set(_requirement_usages())
    assert unplanted
    original = _read
    monkeypatch.setitem(globals(), "_read", lambda path: planted if path == NEEDS else original(path))
    assert set(_requirement_usages()) == unplanted | {"reqPlantedShortNamed"}


def test_requirement_subject_is_the_visualization_test_system() -> None:
    """Every requirement usage has exactly one subject: the visualization test system."""
    usages = _requirement_usages()
    assert usages, "the VisualizationRequirements package declares no requirement usage"
    for usage, body in usages.items():
        subjects = re.findall(r"\bsubject\s+([^;]+);", body)
        assert subjects == ["visualizationTestSystem :> system2VisualizationInstrument"], (usage, subjects)


def test_need_subject_is_the_visualization_test_system() -> None:
    """Needs take the system of interest as subject, never the increment (the problem statement keeps it)."""
    needs = _read(NEEDS)
    needs_only = needs.split("package VisualizationNeeds")[1].split("package VisualizationRequirements")[0]
    subjects = re.findall(r"\bsubject\s+([^;]+);", needs_only)
    assert len(subjects) == 5
    assert set(subjects) == {"visualizationTestSystem :> system2VisualizationInstrument"}
    assert "subject increment" not in needs


def test_operational_context_places_the_instrument_in_the_subject_role() -> None:
    code = " ".join(strip_comments(_read(OPERATIONAL)).split())
    context = braced_body(code, "part aebsVisualizationOperationalContext : SystemContext")
    assert "part visualizationTestSystem : AEBSVisualizationTestSystem :>> systemOfInterest;" in context
    story = braced_body(code, "use case aebsVisualizationStory : ObserveAEBSVisualizationOnAAOS")
    assert "subject visualizationTestSystem = aebsVisualizationOperationalContext::visualizationTestSystem;" in story


def test_needs_stay_technology_neutral() -> None:
    needs = _read(NEEDS)
    needs_only = needs.split("package VisualizationRequirements")[0]
    # Strip the file header comment before scanning for technology words.
    header_end = needs_only.index("*/") + 2
    needs_only = needs_only[header_end:]
    for technology in ("TCP", "protobuf", "SDV Gateway", "Java", "Cuttlefish"):
        assert technology not in needs_only


def test_real_rendering_requirement_forbids_host_browser_surface() -> None:
    needs = _read(NEEDS)
    assert (
        "shall not use a host-side browser page as the AEBS rendering surface"
        in needs
    )


def test_native_participation_requirement_forbids_provenance_relabeling() -> None:
    needs = _read(NEEDS)
    assert (
        "shall not present coordinator-derived distance values as native Autoware output"
        in needs
    )


def test_operational_context_models_fail_closed_suppression() -> None:
    operational = _read(OPERATIONAL)
    assert "action def SuppressStalePresentation" in operational
    assert "flow from validate.freshness to suppress.freshness;" in operational


def test_operational_context_declares_bounded_scenario_set() -> None:
    operational = _read(OPERATIONAL)
    scenarios = (
        "scenarioHealthyMonitoring",
        "scenarioWarningInterventionRelease",
        "scenarioStaleSource",
        "scenarioUnavailableSource",
        "scenarioInvalidEnvelope",
        "scenarioRestoration",
    )
    assert Counter(re.findall(r"\bitem (\w+) : InScopeItem \{", code_with_offsets(operational))) == Counter(scenarios)
    for number, name in enumerate(scenarios, 1):
        body = braced_body(operational, f"item {name} : InScopeItem")
        assert body.strip().startswith(f"doc /* SC-AEBS-010-{number:02d}:"), name


def test_native_derivations_match_candidate_sources_and_documented_ids() -> None:
    """The independent derivation checks above pin the reviewed endpoints.
    Also reject extra, duplicate or unowned links, including moved criteria.
    """
    _, _, needs = _s2_validation_plan_population()
    assert sorted(needs.values()) == [f"N-AEBS-{n:03d}" for n in range(9, 14)]
    identifiers = []
    expected = []
    for name, body in _requirement_usages().items():
        doc = re.match(r"\s*doc\s*/\*\s*(REQ-AEBS-S2-\d{3}) System 2 candidate derived from ([^.]+)\.", body)
        assert doc, name
        identifiers.append(doc[1])
        sources = re.findall(r'attribute :>> source = "Derived from ([^;"]+)', strip_comments(body))
        assert sources == [doc[2]], name
        expected.extend((need, name) for need in doc[2].split(" and "))
    assert sorted(identifiers) == [f"REQ-AEBS-S2-{n:03d}" for n in range(2, 22)]
    code = " ".join(code_with_offsets(_read(NEEDS), keep_identifiers=True).split())
    links = re.findall(rf"\bconnection {SHORT_NAME}\w+ : DerivesFromNeed connect (\w+) to (\w+);", code)
    assert len(links) == code.count("DerivesFromNeed")
    assert Counter((needs.get(need), req) for need, req in links) == Counter(expected)


def test_target_and_freshness_gaps_remain_deferred_on_the_instrument() -> None:
    needs = _read(NEEDS)
    gaps = re.findall(r"\bitem (\w+) : IncrementGap \{", code_with_offsets(needs))
    expected = ("gapAaosTargetUnproven", "gapFreshnessParametersOpen")
    assert Counter(gaps) == Counter(expected)
    for number, name in enumerate(expected, 4):
        body = braced_body(needs, f"item {name} : IncrementGap")
        assert body.strip().startswith(f"doc /* GAP-AEBS-010-{number:03d}:"), name
        assert "attribute :>> disposition = LifecycleDisposition::deferred;" in strip_comments(body)


def test_assurance_and_planning_add_no_product_obligation_or_verdict() -> None:
    for path in (ASSURANCE, OPERATIONAL, NEEDS):
        code = code_with_offsets(_read(path))
        assert not re.search(r"\b(?:IncrementCharter|ProductLineFeatureCandidate|verify|satisfy|VerdictKind)\b", code)
    assert "All requirements are System 2 engineering-instrumentation candidates" in _read(NEEDS)


def test_instrument_stays_out_of_the_bill_of_features() -> None:
    text = _read(ASSURANCE)
    start = text.index("part def AEBSVisualizationTestSystem")
    assert "not a product feature and stays outside the bill of features" in _brace_block(text, text.index("{", start))


def test_decision_distance_requirement_matches_the_hmi_contract() -> None:
    """REQ-AEBS-S2-018 follows the HMI contract (VISUALIZATION-CONTRACT.md
    section 13.4): the display presents no native AEB decision distance, and
    the requirement no longer asks for the removed "not visualized" row,
    which tests/test_aebs_visualization_hmi_presentation_contract.py forbids."""
    needs = _read(NEEDS)
    block = re.search(
        r"requirement reqDecisionDistanceExclusionStatement : \w+ \{.*?\n    \}", needs, re.S
    )
    assert block
    statement = re.search(r"require constraint statement \{[^}]*\}", block.group(0)).group(0)
    assert "shall present no native AEB decision distance on its rendered display" in statement
    assert "not visualized" not in statement
    contract = Path(
        "implementation/aebs-aaos-sdv-visualization-bench/VISUALIZATION-CONTRACT.md"
    ).read_text(encoding="utf-8")
    assert "boundary row is\n  removed" in contract or "boundary row is removed" in " ".join(contract.split())


# ---------------------------------------------------------------------------
# S2 validation planning and verification-method vocabulary mirror the S1
# guards in test_trace_allocation_completeness and test_aebs_verification_attributes.
# The Method Check is advisory, so these regressions must fail CI.
# ---------------------------------------------------------------------------

VERIFICATION_METHOD_VOCABULARY = {"inspect", "demo", "test", "analyze"}


def _brace_block(text: str, open_index: int) -> str:
    depth = 0
    for index in range(open_index, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[open_index + 1:index]
    raise AssertionError("unbalanced braces")


def _s2_validation_plan_population(raw=None):
    if raw is None:
        raw = _read(NEEDS)
    code = code_with_offsets(raw, keep_identifiers=True)
    plans = {}
    for match in re.finditer(r"\boccurrence\s+(\w+)\s*:\s*ValidationPlanningScenario\s*\{", code):
        body = _brace_block(raw, match.end() - 1)
        ids = re.match(r"\s*doc\s*/\*\s*(SC-AEBS-010-\d{2}),\s*(N-AEBS-\d{3}):", body)
        assert ids, (match[1], "planning doc must start with the SC and need identifiers")
        assert match[1] not in plans, match[1]
        plans[match[1]] = (ids[1], ids[2], body)
    links = re.findall(
        r"\bconnection\s+(\w+)\s*:\s*ValidationPlanningAssociation\s+connect\s+(\w+)\s+to\s+(\w+)\s*;", code
    )
    assert len(links) == len(re.findall(r"\bValidationPlanningAssociation\b", code))
    needs = {}
    package = braced_body(raw, "package VisualizationNeeds")
    for match in NEED_USAGE.finditer(code_with_offsets(package, keep_identifiers=True)):
        ident = re.match(r"\s*doc\s*/\*\s*(N-AEBS-\d{3}) draft System 2 need\.", package[match.end():])
        assert ident and match[1] not in needs, match[1]
        assert "VisualizationEngineeringNeed" in match[0], match[1]
        needs[match[1]] = ident[1]
    # Discover by type across the file, not just by the names in VisualizationNeeds.
    typed = re.findall(
        rf"\brequirement\s+{SHORT_NAME}([\w']+)\s*:\s*(?:\w+::)*VisualizationEngineeringNeed\b", code
    )
    assert Counter(typed) == Counter(needs.keys()), "need population outside VisualizationNeeds"
    return plans, links, needs


def test_need_outside_the_reviewed_package_cannot_escape_validation_planning():
    raw = _read(NEEDS)
    original = "requirement needNonInterference : VisualizationEngineeringNeed"
    duplicate = "requirement otherNeed : VisualizationEngineeringNeed {" + braced_body(raw, original) + "}"
    anchor = "package VisualizationNeeds {"
    assert raw.count(anchor) == 1
    with pytest.raises(AssertionError, match="need population"):
        _s2_validation_plan_population(raw.replace(anchor, duplicate + "\n  " + anchor))


def test_every_s2_need_has_exactly_one_planned_validation_scenario() -> None:
    plans, links, needs = _s2_validation_plan_population()
    assert len(needs) == 5 and len(plans) == 5
    assert sorted(sc for sc, _, _ in plans.values()) == [f"SC-AEBS-010-{n:02d}" for n in range(7, 12)]
    per_plan, per_need = {}, {}
    for _name, need, plan in links:
        assert plan in plans and need in needs, (need, plan)
        assert needs[need] == plans[plan][1], (need, plan, "association must target the planned need")
        per_plan.setdefault(plan, []).append(need)
        per_need.setdefault(need, []).append(plan)
    assert set(per_plan) == set(plans) and all(len(v) == 1 for v in per_plan.values())
    assert set(per_need) == set(needs) and all(len(v) == 1 for v in per_need.values())


def test_s2_validation_planning_docs_claim_no_execution_result_or_acceptance() -> None:
    plans, _links, _needs = _s2_validation_plan_population()
    for name, (_sc, _need, body) in plans.items():
        text = " ".join(re.sub(r"\n\s*\*(?!/)", "\n", body).split())
        assert "No execution, result or acceptance." in text, name
        assert not re.search(r"\b(passed|validated|accepted|verdict)\b", text, re.I), name


def test_every_s2_requirement_states_one_standard_verification_method() -> None:
    """ADR 0009: verificationMethod is typed String upstream, so the
    VerificationMethodKind vocabulary is test-enforced."""
    needs = _read(NEEDS)
    requirements = needs.split("package VisualizationRequirements {", 1)[1]
    blocks = {}
    for match in CANDIDATE_REQUIREMENT_USAGE.finditer(requirements):
        blocks[match[1]] = _brace_block(requirements, match.end() - 1)
    # Every requirement usage of the package is checked (by name, not by count).
    assert blocks and set(blocks) == set(_requirement_usages())
    for usage, body in blocks.items():
        methods = re.findall(r'attribute :>> verificationMethod = "(\w+)";', body)
        assert len(methods) == 1, (usage, methods)
        assert methods[0] in VERIFICATION_METHOD_VOCABULARY, (usage, methods[0])

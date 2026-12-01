"""Content and structural pins for the Phase 0 framing of INC-ODD-001.

INC-ODD-001 frames a restrictive SysML v2 Operational Design Domain (ODD)
specification over a European divided multi-lane highway corridor, its
deterministic ASAM OpenODD 1.0.0 projection, and an onboard runtime ODD
compliance monitor on the Eclipse S-CORE path alongside the camera-only
driver-assistance candidate (INC-DRIVING-002, BL-DRIVING-002-P11). These tests
hold the Phase 0 package shape, scope, assumptions, gaps, boundary concern,
framing view, INC-DRIVING-002 anchor cross-checks, guide parity, non-claims,
and global declaration uniqueness. They read SysML text; semantic validation
belongs to licensed Syside.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
ODD_DIR = ROOT / "textual-notation-of-model/packages/features/odd"
MODEL = ODD_DIR / "odd_monitoring_framing.sysml"
DRIVING_FRAMING = ROOT / "textual-notation-of-model/packages/features/driving/driver_assistance_framing.sysml"
UPSTREAM_RECORD = ODD_DIR / "upstream.md"
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"
METHOD_TOOLS_GUIDE = ROOT / "docs/guides/drive-an-increment-with-the-method-tools.md"
SOURCE_NOTES = ROOT / "docs/references/source-notes.md"

PACKAGE = "DE4SDV_ODDMonitoringFraming"
IDENTITY = "INC-ODD-001"

DOC = re.compile(r"\bdoc\s*/\*(.*?)\*/", re.DOTALL)
PACKAGE_USAGE = re.compile(r"(?m)^  (part|requirement|concern)\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*(\w+)")

PAST_BEHAVIOR = re.compile(
    r"(?i)\b(?:braked|stopped|rejected|detected|routed|forwarded|passed|failed|"
    r"dropped|recovered|crashed|hung|delivered)\b"
)
APPROVAL = re.compile(r"(?i)\b(?:compliant|complies|certified|homologated|type-approved|admitted)\b")
DATED = re.compile(r"(?i)\b(?:already|still|yet|today|currently|settled?)\b")

IN_SCOPE = {
    "oddSpecificationInScope": (
        "Restrictive SysML v2 ODD specification for the INC-DRIVING-002 candidate "
        "on a geofenced European divided highway corridor. It covers "
        "DE4SDV_OperationalDomain OD attributes (roadway class, lane markings, "
        "zone status, precipitation, visibility, illumination, ego speed) and "
        "perception health preconditions. Each bound declares an observability "
        "source and exit strategy."
    ),
    "oddProjectionInScope": (
        "Deterministic projection from SysML v2 to ASAM OpenODD 1.0.0 artifacts, "
        "monitor ruleset configuration and scenario tables. No hand-edited "
        "parallel ODD specification copy exists."
    ),
    "oddRuntimeMonitorInScope": (
        "Onboard runtime ODD monitor on Eclipse S-CORE evaluating COD samples "
        "into fail-closed states (inODD, boundaryWarning, outOfODD, "
        "unknownFailClosed). It gates pre-activation, triggers bounded fallback "
        "on exit or stale inputs, and keeps the protected AEBS path independent."
    ),
    "oddDriverNotificationInScope": (
        "Publication of ODD compliance state, activation inhibition reason and "
        "runtime exit cause over Eclipse S-CORE to AAOS SDV, distinct from the "
        "independent AEBS collision warning."
    ),
    "oddVerdictEvidenceInScope": (
        "Measured pass or fail verdicts for at most ten requirements across "
        "in-ODD, inhibition, exit, sensor-loss and recovery scenarios in highway "
        "simulation. Each verdict binds to the projected ODD specification, "
        "monitor configuration, scenarios, simulator build and commit revision."
    ),
}

OUT_OF_SCOPE = {
    "oddFullTaxonomyOutOfScope": (
        "Exhaustive modeling of ISO 34503 or ASAM OpenODD 1.0.0 attributes beyond "
        "the bounded measurable subset bound to requirements and verification "
        "cases in this increment."
    ),
    "oddOodOmsMonitoringOutOfScope": (
        "Machine-learning out-of-distribution (OOD) monitoring, "
        "out-of-model-scope (OMS) monitoring and onboard vision-language ODD "
        "perception. These stay candidates for later increments or offline "
        "System 2 dataset auditing."
    ),
    "oddDriverMonitoringOutOfScope": (
        "Driver attention monitoring, hands-on-wheel supervision, takeover "
        "readiness scoring and driver override ergonomics."
    ),
    "oddMrmVehicleControlOutOfScope": (
        "Full Minimal Risk Maneuver (MRM) lateral lane-change planning to a "
        "highway shoulder beyond a bounded fallback or disengagement trigger; "
        "candidate for a later increment."
    ),
    "oddAEBSModificationOutOfScope": (
        "Any change to the protected Autoware AEBS application, its emergency "
        "command path independence or its verification criteria."
    ),
    "oddProductLineVariabilityOutOfScope": (
        "Multi-member ODD product-line comparison (such as camera-only versus "
        "LiDAR-plus-camera envelopes) and governed product-line scope admission "
        "under ADR 0014; candidate for a later increment."
    ),
    "oddOnRoadAndSensorsOutOfScope": (
        "On-road vehicle operation, physical meteorological or perception sensor "
        "hardware calibration and hardware-in-the-loop timing characterization."
    ),
    "oddSafetyComplianceOutOfScope": (
        "Any safety case, ASIL allocation or SOTIF release argument. Any ISO "
        "26262, ISO 21448, ISO/PAS 8800, ISO 34503, ASAM OpenODD, UNECE R152 or "
        "ADS compliance, homologation, type approval or certification claim."
    ),
}

ASSUMPTIONS = {
    "asmODDBuildsOnDrivingBaseline": (
        "Builds on the baselined INC-DRIVING-002 (BL-DRIVING-002-P11)",
        "gapDeclaredOperatingConditions",
        "neither reopens nor alters any BL-DRIVING-002-P11 record or verdict.",
    ),
    "asmODDSimulatedWorldStandsIn": (
        "Closed-loop CARLA simulation on Town06_Opt",
        "It gives no physical weather, real sensor, real GNSS map-matching or on-road evidence.",
        "Every measured verdict belongs to that simulated environment and configuration only.",
    ),
    "asmODDDeclaredBoundsSufficientForIncrement": (
        "DE4SDV_OperationalDomain",
        "A readiness probe verifies that each selected attribute can be driven and read on Town06_Opt",
        "If any attribute cannot, the owner decides how the increment goes on.",
    ),
}

GAPS = {
    "gapODDNumericBoundsAndDeadlinesOpen": "Phase 5 derives concrete numeric thresholds, deadlines and fail-closed criteria",
    "gapODDObservabilityOracleVsOnboard": "is open for Phases 2, 6 to 8 and the readiness probe.",
    "gapODDFallbackMechanismOpen": "is open for Phases 5 to 8.",
    "gapODDOpenODDProjectionContractOpen": "is open for Phases 6 to 8 and Phase 10.",
    "gapODDCameraPathLossCarryover": "is open for Phase 5 criteria, the readiness probe and Phase 10.",
    "gapODDHmiPresentationBoundaryOpen": "is open for Phases 2 and 6 to 8.",
    "gapODDProductLineAdmissionOpen": "Any scope promotion waits for a separate owner decision.",
}

OPEN_POINTS = {
    "gapODDNumericBoundsAndDeadlinesOpen": "Formal numeric ODD bounds and timing deadlines",
    "gapODDObservabilityOracleVsOnboard": "Simulated world oracle versus onboard perception observability",
    "gapODDFallbackMechanismOpen": "Bounded System 1 fallback response",
    "gapODDOpenODDProjectionContractOpen": "ASAM OpenODD 1.0.0 projection schema contract",
    "gapODDCameraPathLossCarryover": "Camera-path startup image loss carryover",
    "gapODDHmiPresentationBoundaryOpen": "AAOS SDV ODD presentation boundary",
    "gapODDProductLineAdmissionOpen": "Product-line variability and scope admission boundary",
}

APPLICABLE_PHASES = [
    "MethodPhase::phase0_incrementFraming",
    "MethodPhase::phase1_concernFraming",
    "MethodPhase::phase2_operationalContext",
    "MethodPhase::phase3_capabilityClassification",
    "MethodPhase::phase4_needs",
    "MethodPhase::phase5_requirements",
    "MethodPhase::phase6_functionalArchitecture",
    "MethodPhase::phase7_logicalArchitecture",
    "MethodPhase::phase8_physicalRealization",
    "MethodPhase::phase9_variabilityConfiguration",
    "MethodPhase::phase10_vvEvidence",
    "MethodPhase::phase11_baseline",
]


def _raw() -> str:
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(text.split())


def _doc(declaration: str) -> str:
    match = DOC.search(braced_body(_raw(), declaration))
    assert match, f"{declaration} has no doc"
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)).split())


def _declared(kind: str) -> set[str]:
    return set(re.findall(rf"\bpart\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*{kind}\b", _code()))


def test_phase_zero_package_structure_charter_and_scope_items() -> None:
    code = _code()
    assert f"package {PACKAGE}" in code
    assert "part def ODDMonitoringIncrement :> EngineeringIncrement;" in code
    assert f"part <'{IDENTITY}'> oddMonitoringIncrement : ODDMonitoringIncrement" in code
    assert "requirement oddMonitoringProblem : ProblemStatement" in code
    assert "part oddMonitoringQuestion : IncrementEngineeringQuestion" in code
    assert "part oddMonitoringDecision : IncrementLifecycleDecision" in code
    assert "part def ODDComplianceMonitorSystem" in code
    assert "part oddComplianceMonitorSystem : ODDComplianceMonitorSystem;" in code
    assert "part oddMonitoringScope : IncrementScope" in code
    assert "part oddMonitoringVerificationEnvironment : System2EngineeringAndAssuranceSystem" in code
    assert "IncrementBaselineDecision" not in code, "framing package holds no baseline decision before phase 11"

    charter = braced_body(code, "part oddMonitoringCharter : IncrementCharter")
    assert "ref part :>> increment = oddMonitoringIncrement;" in charter
    assert "ref part :>> systemOfInterest = oddComplianceMonitorSystem;" in charter
    assert 'attribute :>> owner = "Orkun Yilmaz";' in charter
    assert re.findall(r"MethodPhase::\w+", charter) == APPLICABLE_PHASES
    expected_artifacts = re.search(r"attribute\s*:>>\s*expectedArtifacts\s*=\s*(.*?);", charter, re.S)
    assert expected_artifacts, "charter must declare expectedArtifacts"
    assert re.findall(r'"([^"]+)"', expected_artifacts.group(1)) == [PACKAGE], \
        "phase 0 charter names only packages with content now"

    assert _declared("InScopeItem") == set(IN_SCOPE)
    assert _declared("OutOfScopeItem") == set(OUT_OF_SCOPE)
    for name, expected in {**IN_SCOPE, **OUT_OF_SCOPE}.items():
        kind = "InScopeItem" if name in IN_SCOPE else "OutOfScopeItem"
        assert _doc(f"part {name} : {kind}") == expected, name

    # System 1 boundary must not leak System 2 simulator names or compliance claims.
    s1_doc = _doc("part def ODDComplianceMonitorSystem")
    for forbidden in ("CARLA", "Town06_Opt", "OpenDRIVE", "projection script", "cloud host"):
        assert forbidden not in s1_doc, f"System 1 boundary leaked {forbidden!r}"

    assert "dependency scopeToODDMonitoringQuestion" in code
    assert "from oddMonitoringScope to oddMonitoringQuestion;" in code
    assert "dependency oddMonitoringQuestionToProblem" in code
    assert "from oddMonitoringQuestion to oddMonitoringProblem;" in code
    assert "dependency oddMonitoringBuildsOnDrivingBaseline" in code
    assert "from asmODDBuildsOnDrivingBaseline to driverAssistanceBaselineDecision;" in code
    assert "dependency oddMonitoringAddressesDeclaredConditionsGap" in code
    assert "from oddMonitoringProblem to gapDeclaredOperatingConditions;" in code

    # Cross-check cited INC-DRIVING-002 anchors exist verbatim in INC-DRIVING-002 framing.
    driving_text = DRIVING_FRAMING.read_text(encoding="utf-8")
    for anchor in (
        "BL-DRIVING-002-P11",
        "driverAssistanceBaselineDecision",
        "gapDeclaredOperatingConditions",
        "gapDriverHmiInProductLine",
        "GAP-DRIVING-014",
        "SC-DRIVING-014",
        "SC-DRIVING-015",
    ):
        assert anchor in driving_text, f"cited INC-DRIVING-002 anchor missing: {anchor}"


def test_assumptions_and_gaps_are_undisposed_and_grounded() -> None:
    code = _code()
    assert _declared("IncrementAssumption") == set(ASSUMPTIONS)
    gap_order = re.findall(r"\bpart\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*IncrementGap\b", code)
    assert gap_order == list(GAPS) == list(OPEN_POINTS)
    for name, phrases in ASSUMPTIONS.items():
        doc = _doc(f"part {name} : IncrementAssumption")
        for phrase in phrases:
            assert phrase in doc, (name, phrase)
    for name, phrase in GAPS.items():
        assert phrase in _doc(f"part {name} : IncrementGap"), name
    assert "disposition" not in code, "framing gaps carry no disposition before phase 11"


def test_boundary_concern_and_framing_view_expose_all_phase_zero_elements() -> None:
    code = _code()
    concerns = re.findall(r"\bconcern\s+(\w+)\s*:\s*(\w+)", code)
    assert concerns == [("oddMonitoringBoundary", "IncrementBoundaryConcern")], \
        "Phase 0 slice holds only the boundary concern; Phase 1 concerns wait for a later slice"

    boundary = braced_body(code, "concern oddMonitoringBoundary : IncrementBoundaryConcern")
    assert "subject increment : ODDMonitoringIncrement;" in boundary
    assert "stakeholder systemsEngineer : SystemsEngineer;" in boundary
    assert "stakeholder verificationEngineer : VerificationEngineer;" in boundary
    assert _doc("concern oddMonitoringBoundary : IncrementBoundaryConcern").startswith(
        "Systems engineers and verification engineers need"
    )

    view = braced_body(code, "view oddMonitoringFramingView")
    viewpoint = braced_body(view, "viewpoint oddMonitoringFramingViewpoint : IncrementFramingViewpoint")
    assert re.findall(r"\bframe\s+(\w+)\s*;", viewpoint) == ["oddMonitoringBoundary"]
    assert "render asTreeDiagram;" in view
    exposed = re.findall(r"\bexpose\s+(\w+)\s*;", view)
    assert len(exposed) == len(set(exposed)), "each element is exposed once"
    usages = {name for _kind, name, _type in PACKAGE_USAGE.findall(code)}
    assert set(exposed) == usages | {"ODDMonitoringIncrement"}, (
        f"missing={sorted(usages - set(exposed))}, extra={sorted(set(exposed) - usages)}"
    )


def test_framing_has_no_verification_approval_past_behavior_or_dated_words() -> None:
    raw = _raw()
    code = _code()
    assert not re.search(r"\b(?:verify|satisfy)\s+\w+", code)
    assert not re.search(r"\bverification\b", code)
    assert "ProductLineMemberProduct" not in raw
    header = raw.split("package", 1)[0]
    for phrase in (
        "Phase 0 framing only",
        "no implementation",
        "no runtime result",
        "no product-line admission",
        "no compliance",
    ):
        assert phrase in _flat(header.replace("*", "")), phrase

    guide_text = GUIDE.read_text(encoding="utf-8")
    for label, text in ((MODEL.name, raw), (GUIDE.name, guide_text)):
        assert not PAST_BEHAVIOR.findall(text), f"{label} reports past behavior: {PAST_BEHAVIOR.findall(text)}"
        assert not APPROVAL.findall(text), f"{label} makes approval/admission claim: {APPROVAL.findall(text)}"
    assert not DATED.findall(raw), f"model text contains moment-bound words: {DATED.findall(raw)}"
    guide_sans_heading = guide_text.replace("## What the framing already records as open", "")
    assert not DATED.findall(guide_sans_heading), f"guide contains moment-bound words: {DATED.findall(guide_sans_heading)}"
    assert check_naming.check_identifier_tokens_in_text(guide_text, display_path=GUIDE.name, suffix=".md") == []
    assert check_naming.check_identifier_tokens_in_text(
        UPSTREAM_RECORD.read_text(encoding="utf-8"), display_path=UPSTREAM_RECORD.name, suffix=".md"
    ) == []


def test_identity_is_unique_registered_and_declarations_do_not_collide() -> None:
    declarations = []
    for root in MODEL_ROOTS:
        for path in root.rglob("*.sysml"):
            if f"<'{IDENTITY}'>" in path.read_text(encoding="utf-8"):
                declarations.append(path.relative_to(ROOT).as_posix())
    assert declarations == [MODEL.relative_to(ROOT).as_posix()]
    assert _raw().count(f"<'{IDENTITY}'>") == 1
    assert IDENTITY.split("-")[1] in check_naming.REGISTERED_SUBJECTS
    assert check_naming.check_identifier_tokens_in_text(_raw(), display_path=MODEL.name, suffix=".sysml") == []

    kinds = r"(?:part def|part|requirement def|requirement|concern def|concern|view def|view|dependency)"
    declared = set(re.findall(rf"(?m)^  {kinds}\s+(?:<'[^']*'>\s*)?(\w+)", _code()))
    assert len(declared) >= 34
    anywhere = re.compile(rf"\b{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            for name in anywhere.findall(strip_comments(path.read_text(encoding="utf-8"))):
                if name in declared:
                    taken.setdefault(name, []).append(path.name)
    assert not taken, f"declaration collision with another package: {taken}"


def test_guide_quotes_question_decision_scope_gaps_and_boundaries_word_for_word() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    flat = _flat(guide)
    assert "**Status: Phase 0 framing, proposal.**" in flat
    assert "The next model obligation is **Phase 1**" in flat
    assert flat.count("The next model obligation is") == 1
    assert "A readiness probe comes before the architecture rests on what it tests" in flat
    assert "Later phases and any readiness probe wait for a further decision of the owner." in flat
    assert "These are repository and lexical checks, not SysML semantic validation and not runtime verification." in flat

    inc_doc = _doc(f"part <'{IDENTITY}'> oddMonitoringIncrement : ODDMonitoringIncrement")
    assert "Owner-requested increment on ODD specification, ASAM OpenODD 1.0.0 projection and runtime ODD monitoring" in inc_doc
    assert "This package holds Phase 0 only." in inc_doc

    quoted = _flat(" ".join(line[1:].strip() for line in guide.splitlines() if line.startswith(">")))
    assert quoted == _doc("part oddMonitoringQuestion : IncrementEngineeringQuestion")

    decision = _doc("part oddMonitoringDecision : IncrementLifecycleDecision")
    assert decision.startswith("Decide ")
    assert "The increment supports one decision: " + decision[len("Decide "):] in flat, \
        "guide must quote oddMonitoringDecision verbatim"

    rows = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in guide.split("## What the increment judges", 1)[1].split("\n\n", 2)[1].splitlines()
    ]
    assert rows[0] == ["In scope", "Out of scope"]
    assert [row[0] for row in rows[2:] if row[0]] == list(IN_SCOPE.values())
    assert [row[1] for row in rows[2:] if row[1]] == list(OUT_OF_SCOPE.values())

    open_points = guide.split("## What the framing already records as open", 1)[1].split("\n## ", 1)[0]
    bullets = re.findall(r"(?ms)^- \*\*(.+?)\*\*\s+\(`(\w+)`\)\.\s+(.*?)(?=^- \*\*|\n\n|\Z)", open_points)
    assert [(name, label) for label, name, _body in bullets] == list(OPEN_POINTS.items())
    for _label, name, body in bullets:
        assert _flat(body) == _doc(f"part {name} : IncrementGap"), name

    boundaries = _flat(guide.split("## Boundaries", 1)[1].split("\n## ", 1)[0])
    for phrase in (
        "European divided multi-lane highway corridor",
        "The CARLA closed-loop simulation bench on `Town06_Opt`",
        "**System 2** enabler, not a vehicle feature.",
        "No physical meteorological sensor, real GNSS map-matching or on-road claim follows.",
    ):
        assert phrase in boundaries, phrase

    for target in (
        "../../textual-notation-of-model/packages/features/odd/odd_monitoring_framing.sysml",
        "../../textual-notation-of-model/packages/architecture/operational_domain.sysml",
        "../../textual-notation-of-model/packages/features/odd/VIEWS.md",
        "../../textual-notation-of-model/packages/features/odd/upstream.md",
        "driver-assistance-increment.md",
    ):
        assert f"]({target})" in guide, target

    assert "odd-monitoring-increment.md" in METHOD_TOOLS_GUIDE.read_text(encoding="utf-8")
    assert "textual-notation-of-model/packages/features/odd/upstream.md" in SOURCE_NOTES.read_text(encoding="utf-8")
    assert guide.endswith("\n") and not guide.endswith("\n\n")


def test_upstream_record_states_standards_research_and_no_contact() -> None:
    upstream = _flat(UPSTREAM_RECORD.read_text(encoding="utf-8"))
    for phrase in (
        "ISO 34503:2023",
        "ASAM OpenODD 1.0.0",
        "ISO 21448:2022",
        "ISO/PAS 8800:2024",
        "arXiv:2408.14481",
        "arXiv:2509.02221",
        "arXiv:2604.26411",
        "hal-05752126",
        "../driving/upstream.md",
        "DE4SDV has contacted no standards body, paper author or upstream software maintainer about `INC-ODD-001`.",
    ):
        assert phrase in upstream, phrase

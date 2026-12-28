"""Content and structural pins for the Phase 0 framing and Phase 1 concerns of INC-ODD-001.

INC-ODD-001 frames a restrictive SysML v2 Operational Design Domain (ODD)
specification over a European divided multi-lane highway corridor, its
deterministic ASAM OpenODD 1.0.0 projection, and an onboard runtime ODD
compliance monitor on the Eclipse S-CORE path alongside the camera-only
driver-assistance candidate (INC-DRIVING-002, BL-DRIVING-002-P11). These tests
hold the Phase 0 package shape, scope, assumptions, gaps, Phase 1 SAF
concerns, stakeholders, answering viewpoints and SAF domains, framing view,
INC-DRIVING-002 anchor cross-checks, guide parity, non-claims, and global
declaration uniqueness. They read SysML text; semantic validation belongs to
licensed Syside.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from driving_sources import ASSISTANCE_FRAMING as DRIVING_FRAMING, original_assistance_framing
from odd_sources import ADAS, SYSTEM, VERIFICATION, odd_sources, original_framing, original_source
from sysml_shapes import braced_body, strip_comments, verification_code
from test_saf_domains import SAF_FILE, _domains
from test_views_per_phase import _canonical_list

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
ODD_DIR = ROOT / "textual-notation-of-model/packages/features/odd"
MODEL = ODD_DIR / "odd_monitoring_framing.sysml"
UPSTREAM_RECORD = ODD_DIR / "upstream.md"
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"
METHOD_TOOLS_GUIDE = ROOT / "docs/guides/drive-an-increment-with-the-method-tools.md"
SOURCE_NOTES = ROOT / "docs/references/source-notes.md"

PACKAGE = "DE4SDV_ODDMonitoringFraming"
IDENTITY = "INC-ODD-001"

DOC = re.compile(r"\bdoc\s*/\*(.*?)\*/", re.DOTALL)
PACKAGE_USAGE = re.compile(r"(?m)^  (part|item|occurrence|requirement|concern)\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*(\w+)")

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
        "Measured pass or fail verdicts for at most thirteen requirements across "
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

#: Phase 1: concern -> (SAF concern def, in-scope items, optional part qualifier,
#: native stakeholders in order, pinned sentences, answering (phase, viewpoint) pairs)
PHASE1_CONCERNS = {
    "oddHighwayAvailabilityConcern": (
        "OperationalCapabilityConcern",
        ("oddSpecificationInScope", "oddRuntimeMonitorInScope"),
        "operational",
        [("occupant", "VehicleOccupant"), ("roadUser", "RoadUser")],
        (
            "Vehicle occupants and road users need automated highway driving assistance to engage only inside its "
            "declared highway corridor and operating conditions.",
            "They also need the vehicle to withdraw assistance predictably when conditions leave that envelope or "
            "observations stop, and to inform the occupant why.",
            "This concern states what they expect, not how well the system meets it.",
            "No on-road, safety, SOTIF or product-line admission claim follows from it.",
        ),
        ((2, "OperationalStoryViewpoint"),),
    ),
    "oddOperationalStateConcern": (
        "OperationalStateConcern",
        ("oddSpecificationInScope",),
        "operational states",
        [("systemsEngineer", "SystemsEngineer"), ("safetyExpert", "SafetyExpert")],
        (
            "Systems engineers and safety experts need to see which operational states govern highway operation "
            "across roadway, lane markings, zone, weather, visibility, illumination and speed.",
            "They need to see which operational processes each state allows, such as engagement, nominal highway "
            "assistance or bounded exit transition.",
            "They also need to see which operational states follow an operating-condition change.",
            "Numeric bounds stay open for phase 5 (gapODDNumericBoundsAndDeadlinesOpen).",
            "Separating onboard observations from external world feeds stays open for phases 2 and 6 to 8 "
            "(gapODDObservabilityOracleVsOnboard).",
            "No safety or SOTIF argument follows from it.",
        ),
        ((2, "OperationalStateViewpoint"),),
    ),
    "oddFailClosedMonitorStateConcern": (
        "SystemStateConcern",
        ("oddRuntimeMonitorInScope",),
        "mode and state",
        [("safetyExpert", "SafetyExpert"), ("systemsEngineer", "SystemsEngineer")],
        (
            "Safety experts and systems engineers need to see the fail-closed compliance states of the runtime "
            "monitor, independent of the realizing platform.",
            "Those states span nominal compliance, boundary warning, exit and unknown fail-closed.",
            "They need to see which monitor functions depend on each state, covering engagement gating, stale-input "
            "handling, fallback triggering and recovery hysteresis.",
            "Exit deadlines, freshness limits and startup warm-up rules stay open for phase 5 "
            "(gapODDNumericBoundsAndDeadlinesOpen, gapODDCameraPathLossCarryover).",
            "Bounded fallback choice stays open for phases 5 to 8 (gapODDFallbackMechanismOpen).",
            "No safety or SOTIF argument follows from it.",
        ),
        ((6, "SystemStateViewpoint"),),
    ),
    "oddBoundaryObservationExchangeConcern": (
        "SystemContextExchangeConcern",
        ("oddRuntimeMonitorInScope", "oddDriverNotificationInScope"),
        "exchange",
        [("systemsEngineer", "SystemsEngineer"), ("safetyExpert", "SafetyExpert")],
        (
            "Systems engineers and safety experts need to see which external entities exchange operating-condition "
            "observations, health metadata, activation requests, fallback triggers and driver notifications.",
            "They need to see how onboard observable inputs stay distinct from external world-state feeds "
            "(gapODDObservabilityOracleVsOnboard).",
            "They also need to see how driver ODD notifications stay distinct from collision warnings "
            "(gapODDHmiPresentationBoundaryOpen).",
            "Response deadlines and bounded fallback behavior stay open for phases 5 to 8 "
            "(gapODDNumericBoundsAndDeadlinesOpen, gapODDFallbackMechanismOpen).",
            "No on-road or safety claim follows from it.",
        ),
        ((6, "SystemProcessViewpoint"),),
    ),
    "oddMonitorRealizationStructureConcern": (
        "PhysicalStructureConcern",
        ("oddSpecificationInScope", "oddRuntimeMonitorInScope"),
        "structure",
        [("systemArchitect", "SystemArchitect"), ("productLineEngineer", "ProductLineEngineer")],
        (
            "System architects and product-line engineers need to see which physical and software elements realize "
            "the runtime ODD monitor (asmODDBuildsOnDrivingBaseline).",
            "They need to see each element's role on the reused INC-DRIVING-002 configuration and which element "
            "loads the projected ruleset (gapODDOpenODDProjectionContractOpen).",
            "System 2 projection scripts and simulation enablers stay outside this System 1 structure.",
            "Multi-member ODD variability and governed product-line scope admission stay outside this increment "
            "(gapODDProductLineAdmissionOpen).",
            "No hardware sensor or on-road claim follows from it.",
        ),
        ((8, "PhysicalStructureDefinitionViewpoint"),),
    ),
    "oddScoreMonitorAndNotificationPathConcern": (
        "PhysicalInternalExchangeConcern",
        ("oddRuntimeMonitorInScope", "oddDriverNotificationInScope"),
        "path",
        [("systemArchitect", "SystemArchitect"), ("systemsEngineer", "SystemsEngineer")],
        (
            "System architects and systems engineers need to see which physical roles exchange COD observations, "
            "engagement gates and fallback triggers over Eclipse S-CORE.",
            "They need to see how ODD state, inhibition reason and exit cause reach the AAOS SDV guest beside the "
            "INC-DRIVING-002 candidate.",
            "That path must keep ODD notifications separate from the independent AEBS collision warning "
            "(gapODDHmiPresentationBoundaryOpen) and keep the protected AEBS path unaltered.",
            "Bounded fallback selection and world-feed boundary handling stay open for phases 5 to 8 "
            "(gapODDFallbackMechanismOpen, gapODDObservabilityOracleVsOnboard).",
            "No hardware sensor or on-road claim follows from it.",
        ),
        ((8, "PhysicalInternalExchangeViewpoint"),),
    ),
    "oddVerdictAndProjectionAssuranceConcern": (
        "ArgumentationAssuranceConcern",
        ("oddVerdictEvidenceInScope", "oddProjectionInScope"),
        None,
        [("productLineEngineer", "ProductLineEngineer"), ("verificationEngineer", "VerificationEngineer")],
        (
            "Product-line engineers and verification engineers need the lifecycle decision to rest on a measured "
            "pass or fail verdict for each requirement.",
            "Those verdicts must cover in-ODD, inhibition, exit, sensor-loss and recovery scenarios in highway "
            "simulation.",
            "Each verdict must bind to the SysML-projected ASAM OpenODD 1.0.0 artifact, monitor ruleset, scenario "
            "table, simulator build and commit revision (gapODDOpenODDProjectionContractOpen).",
            "No hand-edited parallel ODD copy may exist.",
            "Every measured result holds for simulated driving on Town06_Opt and one configuration only "
            "(asmODDSimulatedWorldStandsIn, asmODDDeclaredBoundsSufficientForIncrement).",
            "Startup camera-path image loss stays open for phase 5 criteria, the readiness probe and phase 10 "
            "(gapODDCameraPathLossCarryover).",
            "A fail stays a recorded result, and no hardware sensor, on-road, safety, SOTIF or product-line "
            "admission claim follows (gapODDProductLineAdmissionOpen).",
        ),
        ((10, "ArgumentationAssuranceViewpoint"),),
    ),
}

#: Phase 1 concern -> (guide bullet label, non-claim or boundary sentences kept in the guide)
GUIDE_CONCERNS = {
    "oddHighwayAvailabilityConcern": (
        "Highway driving envelope, operational part",
        (
            "No on-road, safety, SOTIF or product-line admission claim follows from it.",
        ),
    ),
    "oddOperationalStateConcern": (
        "Highway operational states and permitted processes",
        (
            "No safety or SOTIF argument follows from it.",
        ),
    ),
    "oddFailClosedMonitorStateConcern": (
        "Fail-closed monitor modes and dependent functions",
        (
            "independent of the realizing platform.",
            "No safety or SOTIF argument follows from it.",
        ),
    ),
    "oddBoundaryObservationExchangeConcern": (
        "Boundary observations, fallback and driver notifications",
        (
            "How onboard observable inputs stay distinct from external world-state feeds",
            "No on-road or safety claim follows from it.",
        ),
    ),
    "oddMonitorRealizationStructureConcern": (
        "Runtime monitor structure on the reused configuration",
        (
            "System 2 projection scripts and simulation enablers stay outside this System 1 structure.",
            "No hardware sensor or on-road claim follows from it.",
        ),
    ),
    "oddScoreMonitorAndNotificationPathConcern": (
        "Eclipse S-CORE monitoring and AAOS SDV notification path",
        (
            "keeps ODD notifications separate from the independent AEBS collision warning and keeps the protected AEBS path unaltered.",
            "No hardware sensor or on-road claim follows from it.",
        ),
    ),
    "oddVerdictAndProjectionAssuranceConcern": (
        "Projected ODD parity and requirement verdicts",
        (
            "with no hand-edited parallel ODD copy.",
            "Every measured result holds for simulated driving on `Town06_Opt` and one configuration only.",
            "No hardware sensor, on-road, safety, SOTIF or product-line admission claim follows.",
        ),
    ),
}

VIEW_PHRASES = {
    "operational story": "OperationalStoryViewpoint",
    "operational state view": "OperationalStateViewpoint",
    "system state view": "SystemStateViewpoint",
    "system process": "SystemProcessViewpoint",
    "physical structure definition": "PhysicalStructureDefinitionViewpoint",
    "view of the claimed path": "PhysicalInternalExchangeViewpoint",
    "argumentation assurance view": "ArgumentationAssuranceViewpoint",
}
ANSWER_SENTENCE = re.compile(r"[^.]*\banswered\b[^.]*\.", re.I)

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
    return original_framing()


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(text.split())


def _doc(declaration: str) -> str:
    match = DOC.search(braced_body(_raw(), declaration))
    assert match, f"{declaration} has no doc"
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)).split())


def _concern_doc(name: str, kind: str) -> str:
    return _doc(f"concern {name} : {kind}")


def _declared(kind: str) -> set[str]:
    return set(re.findall(rf"\b(?:part|item|occurrence)\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*{kind}\b", _code()))


def _answers(doc: str) -> set[tuple[int, str]]:
    phrases = "|".join(re.escape(phrase) for phrase in VIEW_PHRASES)
    found = set()
    for sentence in ANSWER_SENTENCE.findall(doc):
        pairs = re.findall(rf"\b({phrases}) (?:of|in) phase (\d+)\b", sentence)
        assert pairs, f"an answer that names no view of the method: {sentence.strip()}"
        found.update((int(phase), VIEW_PHRASES[phrase]) for phrase, phase in pairs)
    return found


def _words(name: str) -> str:
    return " ".join(re.findall(r"[A-Z][a-z]*", name)).lower()


def _definition_and_holders(name: str) -> str:
    code = _code()
    kind = re.search(rf"\bconcern {name}\s*:\s*(\w+)\s*\{{", code).group(1)
    roles = re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", braced_body(code, f"concern {name} : {kind}"))
    definition = _words(kind.removesuffix("Concern")).capitalize()
    return f"{definition}; " + " and ".join(_words(role) + "s" for role in roles) + "."


def test_phase_zero_package_structure_charter_and_scope_items() -> None:
    code = _code()
    assert f"package {PACKAGE}" in code
    assert "occurrence def ODDMonitoringIncrement :> EngineeringIncrement;" in code
    assert f"occurrence <'{IDENTITY}'> oddMonitoringIncrement : ODDMonitoringIncrement" in code
    assert "requirement oddMonitoringProblem : ProblemStatement" in code
    assert "item oddMonitoringQuestion : IncrementEngineeringQuestion" in code
    assert "item oddMonitoringDecision : IncrementLifecycleDecision" in code
    assert "part def ODDComplianceMonitorSystem" in code
    assert "part oddComplianceMonitorSystem : ODDComplianceMonitorSystem;" in code
    assert "item oddMonitoringScope : IncrementScope" in code
    assert "part oddMonitoringVerificationEnvironment : System2EngineeringAndAssuranceSystem" in code
    assert "item oddMonitoringBaselineDecision : IncrementBaselineDecision" in code, \
        "phase 11 records the baseline decision beside the framing decision"

    charter = braced_body(code, "item oddMonitoringCharter : IncrementCharter")
    assert "ref occurrence :>> increment = oddMonitoringIncrement;" in charter
    assert "ref part :>> systemOfInterest = oddComplianceMonitorSystem;" in charter
    assert 'attribute :>> owner = "Orkun Yilmaz";' in charter
    assert re.findall(r"MethodPhase::\w+", charter) == APPLICABLE_PHASES
    expected_artifacts = re.search(r"attribute\s*:>>\s*expectedArtifacts\s*=\s*(.*?);", charter, re.S)
    assert expected_artifacts, "charter must declare expectedArtifacts"
    assert re.findall(r'"([^"]+)"', expected_artifacts.group(1)) == [
        PACKAGE,
        "DE4SDV_ODDMonitoringOperationalContext",
        "DE4SDV_ODDMonitoringCapabilityClassification",
        "DE4SDV_ODDMonitoringNeedsRequirements",
        "DE4SDV_ODDMonitoringFunctionalArchitecture",
        "DE4SDV_ODDMonitoringLogicalArchitecture",
        "DE4SDV_ODDMonitoringPhysicalSoftwareRealization",
        "DE4SDV_ODDMonitoringVariabilityConfiguration",
        "DE4SDV_ODDMonitoringVerificationEvidence",
    ], "charter names only packages with content now"

    assert _declared("InScopeItem") == set(IN_SCOPE)
    assert _declared("OutOfScopeItem") == set(OUT_OF_SCOPE)
    for name, expected in {**IN_SCOPE, **OUT_OF_SCOPE}.items():
        kind = "InScopeItem" if name in IN_SCOPE else "OutOfScopeItem"
        assert _doc(f"item {name} : {kind}") == expected, name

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

    living = strip_comments(DRIVING_FRAMING.read_text(encoding="utf-8"))
    assert "part candidateDriverAssistanceSystem : DriverAssistanceSystem;" in living
    assert "item gapDeclaredOperatingConditions : IncrementGap" in living
    assert "item gapDriverHmiInProductLine : IncrementGap" in living
    # The decision and the cited campaign limits are historical, not runtime evidence for ODD.
    driving_text = original_assistance_framing()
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


def test_original_assumptions_and_gaps_are_grounded() -> None:
    code = _code()
    assert _declared("IncrementAssumption") == set(ASSUMPTIONS)
    gap_order = re.findall(r"\bitem\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*IncrementGap\b", code)
    assert gap_order == list(GAPS) == list(OPEN_POINTS)
    for name, phrases in ASSUMPTIONS.items():
        doc = _doc(f"item {name} : IncrementAssumption")
        for phrase in phrases:
            assert phrase in doc, (name, phrase)
    for name, phrase in GAPS.items():
        assert phrase in _doc(f"item {name} : IncrementGap"), name
    assert "LifecycleDisposition::" in code, "phase 11 records a disposition on every framing gap"


def test_boundary_and_phase_one_concerns_are_framed_and_exposed() -> None:
    code = _code()
    concerns = re.findall(r"\bconcern\s+(\w+)\s*:\s*(\w+)", code)
    expected_concerns = [("oddMonitoringBoundary", "IncrementBoundaryConcern")] + [
        (name, spec[0]) for name, spec in PHASE1_CONCERNS.items()
    ]
    assert concerns == expected_concerns, "boundary concern followed by the seven phase 1 concerns in order"

    boundary = braced_body(code, "concern oddMonitoringBoundary : IncrementBoundaryConcern")
    assert "subject increment : ODDMonitoringIncrement;" in boundary
    assert "stakeholder systemsEngineer : SystemsEngineer;" in boundary
    assert "stakeholder verificationEngineer : VerificationEngineer;" in boundary
    assert _doc("concern oddMonitoringBoundary : IncrementBoundaryConcern").startswith(
        "Systems engineers and verification engineers need"
    )

    view = braced_body(code, "view oddMonitoringFramingView")
    viewpoint = braced_body(view, "viewpoint oddMonitoringFramingViewpoint : IncrementFramingViewpoint")
    assert re.findall(r"\bframe\s+(\w+)\s*;", viewpoint) == [name for name, _kind in expected_concerns]
    assert "render asTreeDiagram;" in view
    exposed = re.findall(r"\bexpose\s+(\w+)\s*;", view)
    assert len(exposed) == len(set(exposed)), "each element is exposed once"
    usages = {name for _kind, name, _type in PACKAGE_USAGE.findall(code)}
    assert set(exposed) == usages | {"ODDMonitoringIncrement"}, (
        f"missing={sorted(usages - set(exposed))}, extra={sorted(set(exposed) - usages)}"
    )


def test_phase_one_frames_one_concern_for_each_question_of_the_scope() -> None:
    code = _code()
    assert "private import SAF_Viewpoints::*;" in code, "SAF concern definitions come from the catalogue"
    assert not re.search(r"\b(?:concern|viewpoint) def\b", code), \
        "concern types come from the catalogue, never the slice"
    assert re.findall(r"\b(?:occurrence|part) def (\w+)", code) == ["ODDMonitoringIncrement", "ODDComplianceMonitorSystem"], \
        "stakeholder roles come from the kernel, never the slice"

    catalogue = SAF_FILE.read_text(encoding="utf-8")
    answered = set()
    for name, (kind, items, part_label, holders, sentences, answer) in PHASE1_CONCERNS.items():
        assert len(re.findall(rf"\bconcern def {kind}\b", catalogue)) == 1, \
            f"{name}: {kind} must be an SAF concern definition"
        body = braced_body(code, f"concern {name} : {kind}")
        parameters = [line.strip() for line in body.splitlines() if line.strip() and line.strip() != "doc"]
        assert parameters[0] == "subject;", f"{name}: subject; must be the first parameter"
        assert re.findall(r"\bstakeholder\s+(\w+)\s*:\s*(\w+)\s*;", body) == holders, name
        doc = _concern_doc(name, kind)
        lead = ", ".join(items[:-1]) + (" and " if len(items) > 1 else "") + items[-1]
        lead += f", {part_label} part." if part_label else "."
        assert doc.startswith(lead), f"{name}: doc must open with {lead!r}, got {doc[:90]!r}"
        for sentence in sentences:
            assert sentence in doc, (name, sentence)
        rest = ANSWER_SENTENCE.sub("", doc[len(lead):])
        assert rest.split() == " ".join(sentences).split(), \
            f"{name}: doc must hold only its pinned sentences and its answer"
        assert doc.index(sentences[0]) == len(lead) + 1, f"{name}: holders' need must immediately follow lead-in"
        assert _answers(doc) == set(answer), (name, sorted(_answers(doc)))
        answered.update(items)

    in_scope = _declared("InScopeItem")
    assert answered == in_scope, f"in-scope items without a concern: {sorted(in_scope - answered)}"
    outside = [
        name for name, (kind, *_rest) in PHASE1_CONCERNS.items()
        if re.search(rf"\bconcern def {kind} :> \w+DomainConcern\s*\{{", catalogue)
    ]
    assert outside == list(PHASE1_CONCERNS), "each Phase 1 concern lies outside the boundary-concern lineage"


def test_every_stakeholder_of_the_problem_holds_a_phase_one_concern_and_beneficiaries_hold_their_own() -> None:
    code = _code()
    problem = braced_body(code, "requirement oddMonitoringProblem : ProblemStatement")
    roles = set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", problem))
    declared = {
        name: set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", braced_body(code, f"concern {name} : {kind}")))
        for name, (kind, *_rest) in PHASE1_CONCERNS.items()
    }
    held = set().union(*declared.values())
    assert roles <= held, f"problem stakeholders holding no Phase 1 concern: {sorted(roles - held)}"
    assert held - roles == {"VehicleOccupant", "RoadUser"}, sorted(held - roles)
    beneficiaries = [name for name, holders in declared.items() if {"VehicleOccupant", "RoadUser"} & holders]
    assert beneficiaries == ["oddHighwayAvailabilityConcern"]
    assert declared["oddHighwayAvailabilityConcern"] == {"VehicleOccupant", "RoadUser"}, \
        "occupants and road users hold the operational capability concern alone"
    assert PHASE1_CONCERNS["oddHighwayAvailabilityConcern"][0] == "OperationalCapabilityConcern"
    operational = _concern_doc("oddHighwayAvailabilityConcern", "OperationalCapabilityConcern")
    assert "Reviewers need" not in operational and "engineers" not in operational
    assert not re.search(r"(?i)\b(?:latency|jitter|deadline|freshness|hysteresis|safe|safely|safer|compliance|reliab\w*|performs?)\b", operational)


def test_phase_one_concerns_are_bounded_domain_clean_and_reference_real_records() -> None:
    names = set(
        re.findall(
            r"\bitem\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*"
            r"(?:IncrementGap|IncrementAssumption|InScopeItem|OutOfScopeItem)\b",
            _code(),
        )
    )
    domains = _domains(SAF_FILE.read_text(encoding="utf-8"))
    abstract_forbidden_ci = re.compile(
        r"(?i)\b(?:Eclipse S-CORE|S-CORE|AAOS|VisionPilot|Autoware|CARLA|Town06_Opt|OpenDRIVE|"
        r"OpenODD|YAML|JSON|Python|Linux|ROS|DDS|Ethernet|CAN FD)\b"
    )
    abstract_forbidden_cs = re.compile(r"\b(?:AEBS|CAN|ECU|GNSS|V2X|VLM)\b")
    operational_mode_forbidden = re.compile(r"\b(?:inODD|boundaryWarning|outOfODD|unknownFailClosed)\b")
    sys2_tools = re.compile(
        r"(?i)\b(?:generate_odd_artifacts|carla-odd-scenarios|odd-monitor-rules|podman|docker|pytest)\b"
    )

    for name, (kind, *_rest) in PHASE1_CONCERNS.items():
        doc = _concern_doc(name, kind)
        named = set(re.findall(r"\b((?:gap|asm)[A-Z]\w+|\w+(?:InScope|OutOfScope))\b", doc))
        assert named <= names, f"{name} names undeclared framing record(s): {sorted(named - names)}"
        assert not PAST_BEHAVIOR.findall(doc) and not APPROVAL.findall(doc), name
        assert not DATED.findall(doc), f"{name} contains moment-bound word(s): {DATED.findall(doc)}"
        assert not re.search(r"\b\d+(?:\.\d+)?\s*(?:s|ms|us|ns|m|km/h|mph|m/s)\b", doc), \
            f"{name}: numeric timing/speed criteria belong to phase 5"
        assert not sys2_tools.findall(doc), f"{name}: System 2 tool name leaked into concern: {sys2_tools.findall(doc)}"
        if domains[kind] in ("Operational", "Conceptual"):
            leaks = abstract_forbidden_ci.findall(doc) + abstract_forbidden_cs.findall(doc)
            assert not leaks, f"{name}: {domains[kind]} concern must stay platform/product-independent: {leaks}"
        if domains[kind] == "Operational":
            mode_leaks = operational_mode_forbidden.findall(doc)
            assert not mode_leaks, f"{name}: Operational concern must stay free of monitor mode literals: {mode_leaks}"


def test_each_phase_one_concern_is_answered_by_a_view_of_its_phase_in_its_saf_domain() -> None:
    listed = _canonical_list()
    domains = _domains(SAF_FILE.read_text(encoding="utf-8"))
    for name, (kind, _items, _part, _holders, _sentences, answers) in PHASE1_CONCERNS.items():
        assert answers, f"{name} names no answering view"
        for phase, viewpoint in answers:
            assert viewpoint in listed[phase], f"{name}: {viewpoint} is not listed for phase {phase}"
            assert domains[viewpoint] == domains[kind], \
                f"{name}: {kind} is in {domains[kind]}, {viewpoint} is in {domains[viewpoint]}"


def test_framing_has_no_verification_approval_past_behavior_or_dated_words() -> None:
    raw = _raw()
    code = _code()
    assert not re.search(r"\b(?:verify|satisfy)\s+\w+", code)
    assert not re.search(r"\bverification\b", code)
    assert "ProductLineMemberProduct" not in raw
    header = raw.split("package", 1)[0]
    for phrase in (
        "Phase 0 framing, the Phase 1 concerns and the baseline decision of Phase 11",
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
    assert not declarations
    assert _raw().count(f"<'{IDENTITY}'>") == 1
    assert IDENTITY.split("-")[1] in check_naming.REGISTERED_SUBJECTS
    assert check_naming.check_identifier_tokens_in_text(_raw(), display_path=MODEL.name, suffix=".sysml") == []

    kinds = r"(?:part def|part|item def|item|occurrence def|occurrence|requirement def|requirement|concern def|concern|view def|view|dependency)"
    assert SYSTEM.is_file()
    current = verification_code(SYSTEM.read_text(encoding="utf-8"))
    declared = set(re.findall(rf"(?m)^  {kinds}\s+(?:<'[^']*'>\s*)?(\w+)", current))
    assert {"ODDComplianceMonitorSystem", "oddComplianceMonitorSystem", *PHASE1_CONCERNS} <= declared
    anywhere = re.compile(rf"(?m)^\s*{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == SYSTEM:
                continue
            for name in anywhere.findall(strip_comments(path.read_text(encoding="utf-8"))):
                if name in declared:
                    taken.setdefault(name, []).append(path.name)
    assert not taken, f"declaration collision with another package: {taken}"


def test_guide_quotes_question_decision_scope_concerns_gaps_and_boundaries() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    flat = _flat(guide)
    assert "**Status: baselined (Phase 11).**" in flat
    assert "Phase 10 verification and evidence." not in flat
    assert "The increment ended at its baseline decision." in flat
    assert "`baseline/pre-mbple-consolidation-2026-12`" in guide
    assert "`sysml_framing`" in guide and "`odd_monitoring_system.sysml`" in guide
    assert "The five withdrawn gaps belong only to the historical record." in flat
    assert "The next model obligation is" not in flat
    assert "A readiness probe comes before the architecture rests on what it tests" in flat
    assert "These are repository and lexical checks, not SysML semantic validation and not runtime verification." in flat

    inc_doc = _doc(f"occurrence <'{IDENTITY}'> oddMonitoringIncrement : ODDMonitoringIncrement")
    assert "Owner-requested increment on ODD specification, ASAM OpenODD 1.0.0 projection and runtime ODD monitoring" in inc_doc
    assert "Phase 2 onward and any bench readiness probe wait for a further decision of the owner." in inc_doc
    assert "This package holds Phase 0 and the Phase 1 concerns." in inc_doc
    assert "This package holds Phase 0 only." not in inc_doc

    quoted = _flat(" ".join(line[1:].strip() for line in guide.splitlines() if line.startswith(">")))
    assert quoted == _doc("item oddMonitoringQuestion : IncrementEngineeringQuestion")

    decision = _doc("item oddMonitoringDecision : IncrementLifecycleDecision")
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

    # Phase 1 concerns section in guide
    assert guide.index("## What the increment judges") < guide.index("## Concerns (Phase 1)") \
        < guide.index("## Operational context, story and states (Phase 2)") \
        < guide.index("## Capability classification (Phase 3)") \
        < guide.index("## Stakeholder needs (Phase 4)") \
        < guide.index("## Requirements (Phase 5)") \
        < guide.index("## Functional architecture (Phase 6)") \
        < guide.index("## Logical architecture (Phase 7)") \
        < guide.index("## Physical and software realization (Phase 8)") \
        < guide.index("## What the framing already records as open")
    concerns_section = guide.split("## Concerns (Phase 1)", 1)[1].split("\n## ", 1)[0]
    concern_bullets = re.findall(r"(?ms)^- \*\*([^*]+):\*\*\s+`(\w+)`\.\s+(.*?)(?=^- \*\*|\n\n|\Z)", concerns_section)
    assert len(re.findall(r"(?m)^- ", concerns_section)) == len(concern_bullets), \
        "every Phase 1 guide bullet has a label and names its concern"
    model_order = re.findall(r"\bconcern\s+(\w+)\s*:", _code())
    assert model_order[0] == "oddMonitoringBoundary" and model_order[1:] == list(PHASE1_CONCERNS)
    assert [name for _label, name, _body in concern_bullets] == model_order[1:], \
        "one guide bullet per Phase 1 concern, in model order"
    for label, name, body in concern_bullets:
        expected_label, kept = GUIDE_CONCERNS[name]
        assert label == expected_label, (name, label)
        kind_and_holders = _definition_and_holders(name)
        assert kind_and_holders in _flat(body).replace("-", " "), (name, kind_and_holders)
        for sentence in kept:
            assert sentence in _flat(body), (name, sentence)
        expected_answers = set(PHASE1_CONCERNS[name][5])
        assert _answers(_flat(body).lower()) == expected_answers, (
            f"{name}: guide bullet answering view must match model ({expected_answers})"
        )
    concerns_flat = _flat(concerns_section)
    for phrase in (
        "held by the parties whose interest it states.",
        "The vehicle occupants and the road users hold their own concern beside the engineering roles.",
        "The seven concerns belong to the monitor. Each answering viewpoint frames its concern directly.",
        "They do not judge whether the stakeholder, risk and viewpoint coverage is adequate; review does.",
    ):
        assert phrase in concerns_flat, phrase

    open_points = guide.split("## What the framing already records as open", 1)[1].split("\n## ", 1)[0]
    bullets = re.findall(r"(?ms)^- \*\*(.+?)\*\*\s+\(`(\w+)`\)\.\s+(.*?)(?=^- \*\*|\n\n|\Z)", open_points)
    assert [(name, label) for label, name, _body in bullets] == list(OPEN_POINTS.items())
    for _label, name, body in bullets:
        original_gap_doc = _doc(f"item {name} : IncrementGap").split(" At the baseline decision:", 1)[0]
        assert _flat(body) == original_gap_doc, name

    boundaries = _flat(guide.split("## Boundaries", 1)[1].split("\n## ", 1)[0])
    for phrase in (
        "European divided multi-lane highway corridor",
        "The CARLA closed-loop simulation bench on `Town06_Opt`",
        "**System 2** enabler, not a vehicle feature.",
        "No physical meteorological sensor, real GNSS map-matching or on-road claim follows.",
    ):
        assert phrase in boundaries, phrase

    for target in (
        "../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_system.sysml",
        "../../configuration-management/baselines/bl-odd-001-p11.md",
        "../../textual-notation-of-model/packages/architecture/operational_domain.sysml",
        "../../textual-notation-of-model/packages/features/odd/VIEWS.md",
        "../../textual-notation-of-model/packages/features/odd/upstream.md",
        "driver-assistance-increment.md",
    ):
        assert f"]({target})" in guide, target

    assert "odd-monitoring-increment.md" in METHOD_TOOLS_GUIDE.read_text(encoding="utf-8")
    assert "textual-notation-of-model/packages/features/odd/upstream.md" in SOURCE_NOTES.read_text(encoding="utf-8")
    assert guide.endswith("\n") and not guide.endswith("\n\n")


def test_monitor_owns_the_feature_dependency_assistance_context_and_input_limits() -> None:
    assert SYSTEM.is_file(), "The shared ADAS/AD monitor boundary is missing"
    raw = SYSTEM.read_text(encoding="utf-8")
    code = _flat(verification_code(raw))
    assert "package DE4SDV_ODDMonitoringSystem {" in code
    assert "part def ODDComplianceMonitorSystem {" in code
    assert "part oddComplianceMonitorSystem : ODDComplianceMonitorSystem;" in code
    assert "private import DE4SDV_DriverAssistanceSystem::candidateDriverAssistanceSystem;" in code
    assert "private import DE4SDV_DriverAssistanceSystem::gapDeclaredOperatingConditions;" in code
    assert "dependency oddMonitoringUsesAssistanceCandidate from asmODDBuildsOnDrivingBaseline to candidateDriverAssistanceSystem;" in code
    assert "dependency oddMonitoringAddressesDeclaredConditionsGap from oddComplianceMonitorSystem to gapDeclaredOperatingConditions;" in code
    assert ("dependency oddComplianceMonitorSystemOnVisionPilotFeature from oddComplianceMonitorSystem to "
            "DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::visionPilot;") in code
    assert sorted(re.findall(r"\bitem (\w+) : IncrementAssumption\b", code)) == [
        "asmODDBuildsOnDrivingBaseline", "asmODDDeclaredBoundsSufficient",
    ]
    assert "System2EngineeringAndAssuranceSystem" not in code
    assert not re.search(r"\b(?:IncrementCharter|IncrementScope|IncrementEngineeringQuestion|IncrementLifecycleDecision|"
                         r"IncrementBaselineDecision|IncrementFramingViewpoint|InScopeItem|OutOfScopeItem|ProblemStatement)\b",
                         code)
    assert not re.search(r"(?i)\b(?:phase \d+|this increment|INC-ODD-001|INC-DRIVING-002)\b", raw)
    assert not APPROVAL.findall(raw) and not PAST_BEHAVIOR.findall(raw) and not DATED.findall(raw)
    boundary = _flat(braced_body(raw, "part def ODDComplianceMonitorSystem").replace("*", ""))
    for phrase in ("right-hand traffic", "at least two lanes per direction", "no junctions", "no vulnerable road users",
                   "geofenced authorized zone", "timestamped", "perception input health", "activation requests",
                   "inODD", "boundaryWarning", "outOfODD", "unknownFailClosed", "recovery hysteresis",
                   "disengagement trigger", "exit cause", "protected AEBS path"):
        assert phrase in boundary, phrase
    assert not re.search(r"CARLA|Town06_Opt|OpenDRIVE|projection script|cloud host", boundary)
    limit = _flat(braced_body(raw, "item gapODDObservabilityOracleVsOnboard : IncrementGap").replace("*", ""))
    assert all(term in limit for term in ("7421", "7422", "CARLA", "onboard weather perception"))
    admission = _flat(braced_body(raw, "item gapODDProductLineAdmissionOpen : IncrementGap").replace("*", ""))
    assert all(term in admission for term in ("ODD-CONFIG-001", "ML OOD", "OMS", "lateral", "sensor calibration", "ADR 0014"))


def test_original_concerns_keep_their_holders_and_answering_viewpoints() -> None:
    assert SYSTEM.is_file(), "The monitor concerns must not depend on a charter"
    code = verification_code(SYSTEM.read_text(encoding="utf-8"))
    assert re.findall(r"\bconcern\s+(\w+)\s*:", code) == list(PHASE1_CONCERNS)
    consumers = {path: verification_code(path.read_text(encoding="utf-8")) for path in odd_sources() if path != SYSTEM}
    for name, (kind, _items, _part, holders, _sentences, answers) in PHASE1_CONCERNS.items():
        body = braced_body(code, f"concern {name} : {kind}")
        assert re.findall(r"\bstakeholder\s+(\w+)\s*:\s*(\w+)\s*;", body) == holders, name
        target = rf"\bframe\s+(?:DE4SDV_ODDMonitoringSystem\s*::\s*)?{name}\s*;"
        actual = []
        for path, source in consumers.items():
            for decl, viewpoint in re.findall(r"\b(viewpoint\s+\w+\s*:\s*(\w+))\s*\{", source):
                for _ in re.finditer(target, braced_body(source, decl)):
                    assert f"private import DE4SDV_ODDMonitoringSystem::{name};" in source, path
                    actual.append(viewpoint)
        expected = [viewpoint for _, viewpoint in answers]
        if name == "oddVerdictAndProjectionAssuranceConcern":
            # The monitor specifies the criteria. Verification still owns the answer.
            expected.append("SystemRequirementDefinitionViewpoint")
            source = consumers[ADAS / "odd_monitoring_needs_requirements.sysml"]
            table = braced_body(source, "view oddMonitoringRequirementsView : TVD::TableView")
            declaration = "viewpoint selectedODDRequirementDefinitionViewpoint : SystemRequirementDefinitionViewpoint"
            assert table.count(declaration) == 1
            before = table.partition(declaration)[0]
            assert before.count("{") == before.count("}"), "The table must own the viewpoint, not a column"
            assert re.fullmatch(
                rf"\s*frame\s+oddMonitoringRequirementTraceConcern\s*;\s*frame\s+{name}\s*;\s*",
                braced_body(table, declaration),
            )
        # A qualified viewpoint type can escape the header scan, but not the frame count.
        assert sum(len(re.findall(target, source)) for source in consumers.values()) == len(expected), name
        assert sorted(actual) == sorted(expected), name


def _retired_references(folder: Path) -> dict[Path, set[str]]:
    retired = set(IN_SCOPE) | set(OUT_OF_SCOPE) | (set(GAPS) - {
        "gapODDObservabilityOracleVsOnboard", "gapODDProductLineAdmissionOpen",
    }) | {PACKAGE, "oddMonitoringCharter", "oddMonitoringIncrement", "oddMonitoringProblem", "oddMonitoringQuestion",
          "oddMonitoringDecision", "oddMonitoringScope", "oddMonitoringBoundary", "oddMonitoringBaselineDecision",
          "asmODDDeclaredBoundsSufficientForIncrement", "oddMonitoringFramingView", "odd_monitoring_framing"}
    # Discover sources independently of the expected packages and their filenames.
    found = {}
    for path in folder.rglob("*.sysml"):
        words = set(re.findall(r"\w+", path.read_text(encoding="utf-8")))
        if words & retired:
            found[path] = words & retired
    return found


def test_renamed_source_cannot_hide_a_charter_or_a_withdrawn_gap(tmp_path: Path) -> None:
    path = tmp_path / "legacy.sysml"
    path.write_text(
        "package DE4SDV_ODDMonitoringFraming { item gapODDFallbackMechanismOpen : IncrementGap; }",
        encoding="utf-8",
    )
    assert _retired_references(tmp_path) == {path: {PACKAGE, "gapODDFallbackMechanismOpen"}}


def test_no_retired_charter_or_withdrawn_gap_consumers_in_living_sources() -> None:
    assert not MODEL.exists(), "The work record must not own a live system"
    assert not (ODD_DIR / "diagrams/diagram-oddMonitoringFramingView.svg").exists()
    for folder in (ODD_DIR, ADAS, VERIFICATION):
        assert not _retired_references(folder), folder


def test_all_odd_needs_and_requirements_keep_their_statement_and_monitor_subject() -> None:
    [path] = [p for p in odd_sources() if p.stem == "odd_monitoring_needs_requirements"]
    before = original_source(path.stem)
    current = path.read_text(encoding="utf-8")
    statements = r"require constraint statement\s*\{.*?\}"
    assert len(re.findall(statements, before, re.S)) == 23
    assert re.findall(statements, current, re.S) == re.findall(statements, before, re.S)
    code = strip_comments(current)
    declarations = r"\brequirement\s+<'(?:NEED|REQ)-ODD-\d+'>\s+\w+\s*:\s*\w+"
    names = re.findall(declarations, code)
    assert len(names) == 23 and names == re.findall(declarations, strip_comments(before))
    for decl in names:
        body = braced_body(code, decl)
        assert re.findall(r"\bsubject\s+([^;]+);", body) == [
            "oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem"
        ], decl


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

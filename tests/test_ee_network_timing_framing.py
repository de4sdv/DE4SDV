"""Content and structural pins for the Phase 0 framing and Phase 1 concerns of INC-EE-002.

INC-EE-002 frames Ethernet timing, traffic shaping under competing load, and
node clock synchronization on the zonal vehicle network between the central
computer and an actuation ECU on CAN, building on INC-EE-001 (BL-EE-001-P11).
These tests hold the Phase 0 package shape, scope, assumptions, gaps, Phase 1
SAF concerns, stakeholders, answering viewpoints and SAF domains, framing
view, INC-EE-001 anchor cross-checks, guide parity, non-claims, and global
declaration uniqueness. They read SysML text; semantic validation belongs to
licensed Syside.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from sysml_shapes import braced_body, strip_comments
from test_saf_domains import SAF_FILE, _domains
from test_views_per_phase import _canonical_list

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
EE_DIR = ROOT / "textual-notation-of-model/packages/features/ee"
MODEL = EE_DIR / "ee_network_timing_framing.sysml"
INC_EE_001_FRAMING = EE_DIR / "ee_architecture_framing.sysml"
INC_EE_001_NEEDS_REQS = EE_DIR / "ee_architecture_needs_requirements.sysml"
UPSTREAM_RECORD = EE_DIR / "upstream.md"
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"
INDEX = ROOT / "UPSTREAM.md"

PACKAGE = "DE4SDV_EENetworkTimingFraming"
IDENTITY = "INC-EE-002"

DOC = re.compile(r"\bdoc\s*/\*(.*?)\*/", re.DOTALL)
PACKAGE_USAGE = re.compile(r"(?m)^  (part|item|occurrence|requirement|concern)\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*(\w+)")

PAST_BEHAVIOR = re.compile(
    r"(?i)\b(?:braked|stopped|rejected|detected|routed|forwarded|passed|failed|"
    r"dropped|recovered|crashed|hung|delivered)\b"
)
APPROVAL = re.compile(r"(?i)\b(?:compliant|complies|certified|homologated|type-approved|admitted)\b")
DATED = re.compile(r"(?i)\b(?:already|still|yet|today|currently|settled?)\b")

IN_SCOPE = {
    "eeTimingTopologyReuseInScope": (
        "Reuse of the INC-EE-001 four-node zonal vehicle-network topology "
        "carrying the INC-DRIVING-002 driving command on both routes. That "
        "topology comprises the central computer network side, Ethernet "
        "backbone, two zone controllers, zone CAN FD buses, direct CAN FD "
        "link and actuation ECU."
    ),
    "eeTimingCompetingLoadInScope": (
        "Defined competing background Ethernet traffic profiles sharing the "
        "Ethernet backbone alongside the driving command stream. Profiles "
        "include bulk burst and steady non-actuation flows across the "
        "backbone and non-actuation zone."
    ),
    "eeTimingTrafficShapingInScope": (
        "Ethernet traffic shaping and priority separation on the backbone, "
        "compared against an unshaped baseline under the same competing load. "
        "Phases 6 to 8 select the mechanism, such as IEEE 802.1Qbv time-aware "
        "scheduling, IEEE 802.1Qav credit-based shaping or strict-priority "
        "queuing."
    ),
    "eeTimingClockSyncInScope": (
        "Time synchronization across the vehicle network nodes, selected in "
        "Phases 6 to 8 (such as IEEE 802.1AS / gPTP or bounded per-node "
        "clock-offset handling). Scope also includes explicit measurement of "
        "clock-offset and drift effects on command issue-time validity and "
        "end-to-end latency."
    ),
    "eeTimingVerdictEvidenceInScope": (
        "Measured pass or fail verdicts for at most thirteen requirements "
        "across both routes on a reproducible software testbed. Verdicts cover "
        "end-to-end latency bound, jitter bound, competing-load isolation, "
        "clock-offset resilience, and preserved INC-EE-001 command-detection "
        "and 200 ms simulation-time stop-response properties. Each verdict "
        "binds to topology, shaping configuration, load profile, clock "
        "configuration and commit revision."
    ),
}

OUT_OF_SCOPE = {
    "eeTimingClosedLoopOutOfScope": (
        "Closed-loop driving with a vehicle simulator such as CARLA through "
        "the vehicle network; candidate for a later increment."
    ),
    "eeTimingSensorFeedbackOutOfScope": (
        "Upstream sensor data, such as CAN vehicle speed or perception "
        "streams, from ECUs to the central computer; candidate for a later "
        "increment."
    ),
    "eeTimingHardwareCalibrationOutOfScope": (
        "Physical Ethernet PHY, hardware NIC offload, physical CAN bit timing, "
        "real microcontroller RTOS execution and hardware-in-the-loop latency "
        "calibration; candidate for a later increment."
    ),
    "eeTimingSafetyFFIOutOfScope": (
        "Any safety argument, ASIL allocation, freedom-from-interference proof "
        "(GAP-MW-029 / gapEESafetyPathArchitecture), compliance, type approval "
        "or certification claim."
    ),
    "eeTimingDiagnosticsOtaOutOfScope": (
        "ECU diagnostics and over-the-air software updates through the zone "
        "controllers."
    ),
    "eeTimingSecurityOutOfScope": (
        "Cryptographic message authentication (SecOC/MACsec), key distribution "
        "and security hardening."
    ),
    "eeTimingRedundancyPowerOutOfScope": (
        "Fail-operational zone or backbone redundancy, zone-loss failover and "
        "vehicle sleep and wake power modes."
    ),
    "eeTimingVariabilityOutOfScope": (
        "Multiple E/E topologies and governed product-line variability "
        "admission (ADR 0014 change control stays outside this increment)."
    ),
}

ASSUMPTIONS = {
    "asmEETimingBuildsOnINC001Baseline": (
        "Builds directly on the baselined INC-EE-001 (BL-EE-001-P11) topology",
        "Phase 8 24-byte CAN FD driving-command frame layout (EECommandFrame)",
        "transit detection preservation (REQ-EE-007)",
    ),
    "asmEETimingSoftwareTestbedBounds": (
        "A Linux software testbed with kernel queuing disciplines, software clock-sync or clock-offset controls",
        "It gives no hardware NIC, PHY, hardware PTP clock or MCU timing",
        "Every measured latency and jitter figure belongs to that software testbed",
    ),
    "asmEETimingControlledLoadComparison": (
        "A paired run compares shaped and unshaped backbone configurations on the same host under the exact same competing background traffic profile.",
        "That comparison can isolate queuing-discipline effects above host scheduling jitter without hardware timestamps.",
        "A readiness probe tests both host kernel support",
        "whether shaping effects remain separable from host noise first.",
        "If it does not hold, the owner decides how the increment goes on.",
    ),
}

GAPS = {
    "gapEETimingBudgetsNotSet": "Phase 5 derives explicit latency, jitter and clock-offset budgets",
    "gapEETimingShapingMechanismOpen": "is open for Phases 6 to 8.",
    "gapEETimingClockSyncModelOpen": (
        "is open for Phases 6 to 8. Those phases decide whether it relies on IEEE 802.1AS / gPTP or bounded "
        "per-node clock-offset tolerance. How the Linux host testbed emulates or runs that synchronization "
        "belongs to the readiness probe and Phase 10 bench selection."
    ),
    "gapEETimingTestbedOrchestrationOpen": "is open until the host readiness probe and Phase 10 bench selection.",
    "gapEETimingHostJitterAndPreemptRt": "is open for Phase 5 measurement criteria, the host readiness probe and Phase 10.",
    "gapEETimingReferenceAdmissionOpen": "Reference vehicle-network admission stays open for the owner decision",
}

OPEN_POINTS = {
    "gapEETimingBudgetsNotSet": "Concrete latency, jitter and clock-skew budgets",
    "gapEETimingShapingMechanismOpen": "Ethernet traffic-shaping mechanism and load classes",
    "gapEETimingClockSyncModelOpen": "Node clock-synchronization mechanism",
    "gapEETimingTestbedOrchestrationOpen": "Testbed orchestration path",
    "gapEETimingHostJitterAndPreemptRt": "Host scheduling jitter without PREEMPT_RT",
    "gapEETimingReferenceAdmissionOpen": "Reference vehicle-network admission boundary",
}

#: Phase 1: concern -> (SAF concern def, in-scope items, optional part qualifier,
#: native stakeholders in order, pinned sentences, answering (phase, viewpoint) pairs)
PHASE1_CONCERNS = {
    "eeTimedVehicleCommandConcern": (
        "OperationalCapabilityConcern",
        ("eeTimingTopologyReuseInScope", "eeTimingCompetingLoadInScope"),
        "operational",
        [("occupant", "VehicleOccupant"), ("roadUser", "RoadUser")],
        (
            "Vehicle occupants and road users need the vehicle to act in time on driving commands from its central "
            "computer across the vehicle network.",
            "This applies on every route even while other vehicle domains share the network with competing "
            "background traffic, applying no untimely or invalid command.",
            "It states what they expect, not how well the network meets it: no hardware timing, safety, "
            "freedom-from-interference or product-line admission claim follows from it.",
        ),
        ((2, "OperationalStoryViewpoint"),),
    ),
    "eeCompetingLoadExchangeConcern": (
        "SystemContextExchangeConcern",
        ("eeTimingCompetingLoadInScope",),
        None,
        [("systemsEngineer", "SystemsEngineer"), ("safetyExpert", "SafetyExpert")],
        (
            "Systems engineers and safety experts need to see which external vehicle-domain applications exchange "
            "competing non-safety background traffic across the system boundary alongside the driving command.",
            "They also need to see which conceptual bulk-burst and steady non-safety background traffic flows "
            "enter the vehicle network.",
            "Those flows leave toward their non-actuation destination separately from the actuation output to the "
            "vehicle, with no freedom-from-interference claim.",
            "Concrete competing-load latency and jitter budgets are open for phase 5 (gapEETimingBudgetsNotSet).",
            "How competing background traffic classes are parameterized is open for phases 6 to 8 "
            "(gapEETimingShapingMechanismOpen).",
        ),
        ((6, "SystemProcessViewpoint"),),
    ),
    "eeTimingClockBehaviorConcern": (
        "SystemProcessConcern",
        ("eeTimingClockSyncInScope",),
        "behavior",
        [("safetyExpert", "SafetyExpert"), ("systemsEngineer", "SystemsEngineer")],
        (
            "Safety experts and systems engineers need to see the temporal ordering and sequence from "
            "driving-command issue through transit under competing load.",
            "That sequence continues through arrival check to actuation response, independent of the elements and "
            "protocols that realize synchronization.",
            "It covers how clock offset and drift affect command issue-time validity, end-to-end latency and "
            "jitter bounds, and preserved INC-EE-001 command-detection and stop-response behavior.",
            "Concrete latency, jitter and clock-offset budgets with explicit time-domain bindings are open for "
            "phase 5 (gapEETimingBudgetsNotSet).",
            "The choice of clock-synchronization mechanism is open for phases 6 to 8 "
            "(gapEETimingClockSyncModelOpen).",
            "No safety argument or hardware timing claim follows from it.",
        ),
        ((6, "SystemProcessViewpoint"),),
    ),
    "eeTimedTopologyStructureConcern": (
        "PhysicalStructureConcern",
        ("eeTimingTopologyReuseInScope",),
        None,
        [("systemArchitect", "SystemArchitect"), ("productLineEngineer", "ProductLineEngineer")],
        (
            "System architects and product-line engineers need to see which physical and software elements extend "
            "the reused INC-EE-001 four-node zonal vehicle-network topology (asmEETimingBuildsOnINC001Baseline).",
            "That topology includes the central computer's network side, Ethernet backbone, two zone controllers, "
            "zone CAN FD buses, direct CAN FD link and actuation ECU.",
            "They need to see how those elements provide Ethernet traffic shaping, priority queuing and node "
            "clock synchronization, plus each element's internal role.",
            "Which System 1 traffic-shaping discipline and node clock-synchronization mechanism govern those "
            "elements is open for phases 6 to 8 (gapEETimingShapingMechanismOpen, gapEETimingClockSyncModelOpen).",
            "Reference vehicle-network admission stays open beyond this increment "
            "(gapEETimingReferenceAdmissionOpen).",
        ),
        ((8, "PhysicalStructureDefinitionViewpoint"),),
    ),
    "eeTrafficShapingPathConcern": (
        "PhysicalInternalExchangeConcern",
        ("eeTimingTrafficShapingInScope",),
        "path",
        [("systemArchitect", "SystemArchitect"), ("systemsEngineer", "SystemsEngineer")],
        (
            "System architects and systems engineers need to see which internal physical roles exchange the "
            "driving command alongside competing background flows.",
            "The driving command enters across the Eclipse S-CORE boundary interface.",
            "It traverses either the zone-controller route across the shared Ethernet backbone or the direct CAN "
            "FD link.",
            "That direct link bypasses the backbone and zone controllers under concurrent backbone load.",
            "Competing background flows enter across the competing-load boundary interface and leave across the "
            "non-actuation boundary interface via the Ethernet backbone and non-actuation zone.",
            "Ethernet traffic shaping and priority separation govern backbone and node egress queuing.",
            "They keep actuation routes isolated from competing traffic and keep the non-actuation zone free of "
            "actuation commands.",
            "Which System 1 shaping discipline governs the backbone and how competing background traffic classes "
            "are parameterized is open for phases 6 to 8 (gapEETimingShapingMechanismOpen).",
            "No hardware NIC, PHY or MCU timing claim follows from it.",
        ),
        ((8, "PhysicalInternalExchangeViewpoint"),),
    ),
    "eeClockSyncAllocationConcern": (
        "PhysicalLogicalMappingConcern",
        ("eeTimingClockSyncInScope",),
        "realization",
        [("systemArchitect", "SystemArchitect"), ("systemsEngineer", "SystemsEngineer")],
        (
            "System architects and systems engineers need to see which physical and software element roles across "
            "the four compute nodes realize the conceptual roles.",
            "Those conceptual roles are node clock-synchronization and clock-offset-handling roles "
            "(gapEETimingClockSyncModelOpen).",
            "The four compute nodes are the central computer network side, two zone controllers on the Ethernet "
            "backbone, and the actuation ECU on CAN FD.",
            "They also need to see System 1 synchronization roles kept distinct from System 2 software testbed "
            "clock controls (asmEETimingSoftwareTestbedBounds).",
            "No hardware PTP clock, NIC or MCU timing claim follows from it.",
        ),
        ((8, "PhysicalLogicalMappingViewpoint"),),
    ),
    "eeTimingVerdictConcern": (
        "ArgumentationAssuranceConcern",
        ("eeTimingVerdictEvidenceInScope", "eeTimingTrafficShapingInScope"),
        "comparison",
        [("productLineEngineer", "ProductLineEngineer"), ("verificationEngineer", "VerificationEngineer")],
        (
            "Product-line engineers and verification engineers need the lifecycle decision to rest on a measured "
            "pass or fail verdict for each increment requirement.",
            "Verdicts cover both the zone-controller route and the direct link under paired unshaped and shaped "
            "competing-load profiles and clock-offset conditions (asmEETimingControlledLoadComparison).",
            "Each verdict binds to topology, shaping configuration, load profile, clock configuration and commit "
            "revision.",
            "Every measured latency and jitter figure holds for the software testbed on its host kernel only.",
            "Those figures make no hardware timing, safety, compliance or reference vehicle-network admission "
            "claim (asmEETimingSoftwareTestbedBounds, gapEETimingReferenceAdmissionOpen).",
            "Testbed orchestration (gapEETimingTestbedOrchestrationOpen) and separation of host scheduling noise "
            "from queuing-discipline latency (gapEETimingHostJitterAndPreemptRt) stay open.",
            "Both stay open for phase 5 measurement criteria, the host readiness probe and phase 10, and a fail "
            "stays a recorded result.",
        ),
        ((10, "ArgumentationAssuranceViewpoint"),),
    ),
}

#: Phase 1 concern -> (guide bullet label, non-claim or boundary sentences kept in the guide)
GUIDE_CONCERNS = {
    "eeTimedVehicleCommandConcern": (
        "The timed driving command, operational part",
        (
            "No hardware timing, safety, freedom-from-interference or product-line admission claim follows from it.",
        ),
    ),
    "eeCompetingLoadExchangeConcern": (
        "Competing background traffic at the boundary",
        (
            "Those background flows stay separate from the actuation output to the vehicle, with no "
            "freedom-from-interference claim.",
        ),
    ),
    "eeTimingClockBehaviorConcern": (
        "Clock-offset behavior and timing sequence",
        (
            "independent of the elements and protocols that realize synchronization.",
            "No safety argument or hardware timing claim follows from it.",
        ),
    ),
    "eeTimedTopologyStructureConcern": (
        "Reused topology with shaping and synchronization elements",
        (
            "Reference vehicle-network admission stays open beyond this increment.",
        ),
    ),
    "eeTrafficShapingPathConcern": (
        "Ethernet traffic shaping along the command path",
        (
            "the direct CAN FD link that bypasses the backbone and zone controllers.",
            "keep actuation routes isolated from competing traffic and the non-actuation zone free of actuation commands.",
            "No hardware NIC, PHY or MCU timing claim follows from it.",
        ),
    ),
    "eeClockSyncAllocationConcern": (
        "Node clock-synchronization realization across compute nodes",
        (
            "It also asks whether System 1 synchronization roles stay distinct from System 2 software testbed clock controls.",
            "No hardware PTP clock, NIC or MCU timing claim follows from it.",
        ),
    ),
    "eeTimingVerdictConcern": (
        "Paired timing verdicts",
        (
            "Every measured latency and jitter figure holds for the software testbed on its host kernel only.",
            "Those figures make no hardware timing, safety, compliance or reference vehicle-network admission claim.",
        ),
    ),
}

VIEW_PHRASES = {
    "operational story": "OperationalStoryViewpoint",
    "system process": "SystemProcessViewpoint",
    "physical structure definition": "PhysicalStructureDefinitionViewpoint",
    "view of the claimed path": "PhysicalInternalExchangeViewpoint",
    "physical-logical mapping": "PhysicalLogicalMappingViewpoint",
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
    return MODEL.read_text(encoding="utf-8")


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
    assert "occurrence def EENetworkTimingIncrement :> EngineeringIncrement;" in code
    assert f"occurrence <'{IDENTITY}'> eeNetworkTimingIncrement : EENetworkTimingIncrement" in code
    assert "requirement eeNetworkTimingProblem : ProblemStatement" in code
    assert "item eeNetworkTimingQuestion : IncrementEngineeringQuestion" in code
    assert "item eeNetworkTimingDecision : IncrementLifecycleDecision" in code
    assert "part def EETimedVehicleNetworkSystem" in code
    assert "part eeTimedVehicleNetworkSystem : EETimedVehicleNetworkSystem;" in code
    assert "item eeNetworkTimingScope : IncrementScope" in code
    scope_doc = _doc("item eeNetworkTimingScope : IncrementScope")
    assert "at most thirteen requirements" in scope_doc
    assert "(REQ-EE-001 to REQ-EE-010)" in scope_doc
    assert "controlled shaped versus unshaped runs" in scope_doc
    assert "part eeNetworkTimingVerificationEnvironment : System2EngineeringAndAssuranceSystem" in code
    assert "IncrementBaselineDecision" not in code, "framing package holds no baseline decision before phase 11"

    charter = braced_body(code, "item eeNetworkTimingCharter : IncrementCharter")
    assert "ref occurrence :>> increment = eeNetworkTimingIncrement;" in charter
    assert "ref part :>> systemOfInterest = eeTimedVehicleNetworkSystem;" in charter
    assert 'attribute :>> owner = "Orkun Yilmaz";' in charter
    assert re.findall(r"MethodPhase::\w+", charter) == APPLICABLE_PHASES
    expected_artifacts = re.search(r"attribute\s*:>>\s*expectedArtifacts\s*=\s*(.*?);", charter, re.S)
    assert expected_artifacts, "charter must declare expectedArtifacts"
    assert re.findall(r'"([^"]+)"', expected_artifacts.group(1)) == [
        PACKAGE,
        "DE4SDV_EENetworkTimingOperationalContext",
        "DE4SDV_EENetworkTimingCapabilityClassification",
        "DE4SDV_EENetworkTimingNeedsRequirements",
        "DE4SDV_EENetworkTimingFunctionalArchitecture",
        "DE4SDV_EENetworkTimingLogicalArchitecture",
        "DE4SDV_EENetworkTimingPhysicalEERealization",
        "DE4SDV_EENetworkTimingPhysicalSoftwareRealization",
        "DE4SDV_EENetworkTimingVariabilityConfiguration",
        "DE4SDV_EENetworkTimingVerificationEvidence",
    ], "charter names only packages that hold content now"

    assert _declared("InScopeItem") == set(IN_SCOPE)
    assert _declared("OutOfScopeItem") == set(OUT_OF_SCOPE)
    for name, expected in {**IN_SCOPE, **OUT_OF_SCOPE}.items():
        kind = "InScopeItem" if name in IN_SCOPE else "OutOfScopeItem"
        assert _doc(f"item {name} : {kind}") == expected, name

    # System 1 boundary must not leak System 2 tools or unmodeled switch nodes or FFI claims.
    s1_doc = _doc("part def EETimedVehicleNetworkSystem")
    for forbidden in ("backbone switch", "without interfering", "tc taprio", "linuxptp", "vxedge"):
        assert forbidden not in s1_doc, f"System 1 boundary leaked {forbidden!r}"

    assert "dependency scopeToEENetworkTimingQuestion" in code
    assert "from eeNetworkTimingScope to eeNetworkTimingQuestion;" in code
    assert "dependency eeNetworkTimingQuestionToProblem" in code
    assert "from eeNetworkTimingQuestion to eeNetworkTimingProblem;" in code
    assert "dependency eeNetworkTimingBuildsOnINC001Baseline" in code
    assert "from asmEETimingBuildsOnINC001Baseline to eeArchitectureBaselineDecision;" in code

    # Cross-check cited INC-EE-001 anchors exist verbatim in INC-EE-001 files.
    ee001_framing = INC_EE_001_FRAMING.read_text(encoding="utf-8")
    for anchor in ("BL-EE-001-P11", "eeTimingOutOfScope", "eeTrafficShapingOutOfScope", "gapEESafetyPathArchitecture"):
        assert anchor in ee001_framing, f"cited INC-EE-001 anchor missing: {anchor}"
    ee001_reqs = INC_EE_001_NEEDS_REQS.read_text(encoding="utf-8")
    for req_id in ("REQ-EE-001", "REQ-EE-005", "REQ-EE-007", "REQ-EE-009", "REQ-EE-010"):
        assert req_id in ee001_reqs, f"cited INC-EE-001 requirement missing: {req_id}"


def test_assumptions_and_gaps_are_undisposed_and_grounded() -> None:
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
    # System 1 shaping and clock-sync gaps stay free of Linux System 2 tools.
    for sys1_gap in ("gapEETimingShapingMechanismOpen", "gapEETimingClockSyncModelOpen"):
        gap_doc = _doc(f"item {sys1_gap} : IncrementGap")
        for tool in ("tc taprio", "tc cbs", "linuxptp", "vxedge"):
            assert tool not in gap_doc, (sys1_gap, tool)
    assert "disposition" not in code, "framing gaps carry no disposition before phase 11"


def test_boundary_and_phase_one_concerns_are_framed_and_exposed() -> None:
    code = _code()
    concerns = re.findall(r"\bconcern\s+(\w+)\s*:\s*(\w+)", code)
    expected_concerns = [("eeNetworkTimingBoundary", "IncrementBoundaryConcern")] + [
        (name, spec[0]) for name, spec in PHASE1_CONCERNS.items()
    ]
    assert concerns == expected_concerns, "boundary concern followed by the seven phase 1 concerns in order"

    boundary = braced_body(code, "concern eeNetworkTimingBoundary : IncrementBoundaryConcern")
    assert "subject increment : EENetworkTimingIncrement;" in boundary
    assert "stakeholder systemsEngineer : SystemsEngineer;" in boundary
    assert "stakeholder verificationEngineer : VerificationEngineer;" in boundary
    assert _doc("concern eeNetworkTimingBoundary : IncrementBoundaryConcern").startswith(
        "Systems engineers and verification engineers need"
    )

    view = braced_body(code, "view eeNetworkTimingFramingView")
    viewpoint = braced_body(view, "viewpoint eeNetworkTimingFramingViewpoint : IncrementFramingViewpoint")
    assert re.findall(r"\bframe\s+(\w+)\s*;", viewpoint) == [name for name, _kind in expected_concerns]
    assert "render asTreeDiagram;" in view
    exposed = re.findall(r"\bexpose\s+(\w+)\s*;", view)
    assert len(exposed) == len(set(exposed)), "each element is exposed once"
    usages = {name for _kind, name, _type in PACKAGE_USAGE.findall(code)}
    assert set(exposed) == usages | {"EENetworkTimingIncrement"}, (
        f"missing={sorted(usages - set(exposed))}, extra={sorted(set(exposed) - usages)}"
    )


def test_phase_one_frames_one_concern_for_each_question_of_the_scope() -> None:
    code = _code()
    assert "private import SAF_Viewpoints::*;" in code, "SAF concern definitions come from the catalogue"
    assert not re.search(r"\b(?:concern|viewpoint) def\b", code), \
        "concern types come from the catalogue, never the slice"
    assert re.findall(r"\b(?:occurrence|part) def (\w+)", code) == ["EENetworkTimingIncrement", "EETimedVehicleNetworkSystem"], \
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
    problem = braced_body(code, "requirement eeNetworkTimingProblem : ProblemStatement")
    roles = set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", problem))
    declared = {
        name: set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", braced_body(code, f"concern {name} : {kind}")))
        for name, (kind, *_rest) in PHASE1_CONCERNS.items()
    }
    held = set().union(*declared.values())
    assert roles <= held, f"problem stakeholders holding no Phase 1 concern: {sorted(roles - held)}"
    assert held - roles == {"VehicleOccupant", "RoadUser"}, sorted(held - roles)
    beneficiaries = [name for name, holders in declared.items() if {"VehicleOccupant", "RoadUser"} & holders]
    assert beneficiaries == ["eeTimedVehicleCommandConcern"]
    assert declared["eeTimedVehicleCommandConcern"] == {"VehicleOccupant", "RoadUser"}, \
        "occupants and road users hold the operational concern alone"
    assert PHASE1_CONCERNS["eeTimedVehicleCommandConcern"][0] == "OperationalCapabilityConcern"
    operational = _concern_doc("eeTimedVehicleCommandConcern", "OperationalCapabilityConcern")
    assert "Reviewers need" not in operational and "engineers" not in operational
    assert not re.search(r"(?i)\b(?:latency|jitter|safe|safely|safer|compliance|reliab\w*|performs?)\b", operational)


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
        r"(?i)\b(?:Ethernet|CAN FD|Eclipse S-CORE|S-CORE|802\.1Qbv|802\.1Qav|802\.1AS|gPTP|"
        r"IEEE 1722|ACF_CAN|Linux|PREEMPT_RT|tc taprio|linuxptp|vxedge)\b"
    )
    abstract_forbidden_cs = re.compile(r"\b(?:CAN|ECU|VLAN|NIC|PHY|MCU|PTP)\b")
    sys2_tools = re.compile(
        r"(?i)\b(?:tc taprio|tc cbs|mqprio|linuxptp|SO_TIMESTAMPING|vxedge|veth|vxcan|"
        r"OVS|ptp4l|phc2sys|podman|docker)\b"
    )

    for name, (kind, *_rest) in PHASE1_CONCERNS.items():
        doc = _concern_doc(name, kind)
        named = set(re.findall(r"\b((?:gap|asm)[A-Z]\w+|\w+(?:InScope|OutOfScope))\b", doc))
        assert named <= names, f"{name} names undeclared framing record(s): {sorted(named - names)}"
        assert not PAST_BEHAVIOR.findall(doc) and not APPROVAL.findall(doc), name
        assert not DATED.findall(doc), f"{name} contains moment-bound word(s): {DATED.findall(doc)}"
        assert not re.search(r"\b\d+(?:\.\d+)?\s*(?:s|ms|us|ns|m|km/h|m/s)\b", doc), \
            f"{name}: numeric timing/criterion values belong to phase 5"
        assert not sys2_tools.findall(doc), f"{name}: System 2 tool name leaked into concern: {sys2_tools.findall(doc)}"
        if domains[kind] in ("Operational", "Conceptual"):
            leaks = abstract_forbidden_ci.findall(doc) + abstract_forbidden_cs.findall(doc)
            assert not leaks, f"{name}: {domains[kind]} concern must stay platform/protocol-independent: {leaks}"
        if name == "eeTrafficShapingPathConcern":
            assert "asmEETimingControlledLoadComparison" not in doc, \
                "paired unshaped-vs-shaped runtime comparison belongs to Phase 10, not Phase 8 static exchange view"
        if name == "eeTimingClockBehaviorConcern":
            assert "route-isolation" not in doc and "route isolation" not in doc, \
                "physical route isolation belongs to Phase 8, not Conceptual Phase 6 system process"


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
        "Phase 0 framing and the Phase 1 concerns only",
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

    kinds = r"(?:part def|part|item def|item|occurrence def|occurrence|requirement def|requirement|concern def|concern|view def|view|dependency)"
    declared = set(re.findall(rf"(?m)^  {kinds}\s+(?:<'[^']*'>\s*)?(\w+)", _code()))
    assert len(declared) >= 42
    anywhere = re.compile(rf"(?m)^\s*{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            for name in anywhere.findall(strip_comments(path.read_text(encoding="utf-8"))):
                if name in declared:
                    taken.setdefault(name, []).append(path.name)
    assert not taken, f"declaration collision with another package: {taken}"


def test_guide_quotes_question_decision_scope_concerns_gaps_and_boundaries() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    flat = _flat(guide)
    assert '**Status: Phases 0 to 10 (framing through variability configuration and Phase 10 verification and evidence, slices 10a and 10b), proposal.**' in flat
    assert "The next model obligation is **Phase 11**" in flat
    assert "The next model obligation is **Phase 10**" not in flat
    assert "The next model obligation is **Phase 9**" not in flat
    assert "The next model obligation is **Phase 8**" not in flat
    assert "The next model obligation is **Phase 7**" not in flat
    assert "The next model obligation is **Phase 6**" not in flat
    assert "The next model obligation is **Phase 5**" not in flat
    assert "The next model obligation is **Phase 4**" not in flat
    assert "The next model obligation is **Phase 3**" not in flat
    assert "The next model obligation is **Phase 2**" not in flat
    assert "The next model obligation is **Phase 1**" not in flat
    assert flat.count("The next model obligation is") == 1
    assert "A readiness probe comes before the architecture rests on what it tests" in flat
    assert "Phase 10 (slices 10a and 10b) sits in `DE4SDV_EENetworkTimingVerificationEvidence` with `VC-EE-011` to `VC-EE-023` and `EVID-EE-020` to `EVID-EE-045`." in flat
    assert "These are repository and lexical checks, not SysML semantic validation and not runtime verification." in flat

    inc_doc = _doc(f"occurrence <'{IDENTITY}'> eeNetworkTimingIncrement : EENetworkTimingIncrement")
    assert "Owner-requested increment on timing, Ethernet traffic shaping under competing load and clock synchronization" in inc_doc
    assert "Phase 2 onward and any testbed readiness probe wait for a further decision of the owner." in inc_doc
    assert "This package holds Phase 0 and the Phase 1 concerns." in inc_doc
    assert "This package holds Phase 0 only." not in inc_doc

    # Opening paragraph names BL-EE-001-P11's full hold basis and one configuration.
    intro = _flat(guide.split("\n\n", 2)[1])
    for phrase in (
        "BL-EE-001-P11",
        "REQ-EE-005",
        "sensor feedback and closed-loop driving, and the safety-path containment choice",
        "ADR 0014",
        "for one configuration",
    ):
        assert phrase in intro, phrase

    quoted = _flat(" ".join(line[1:].strip() for line in guide.splitlines() if line.startswith(">")))
    assert quoted == _doc("item eeNetworkTimingQuestion : IncrementEngineeringQuestion")

    decision = _doc("item eeNetworkTimingDecision : IncrementLifecycleDecision")
    assert decision.startswith("Decide ")
    assert "The increment supports one decision: " + decision[len("Decide "):] in flat, \
        "guide must quote all three sentences of eeNetworkTimingDecision verbatim"

    rows = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in guide.split("## What the increment judges", 1)[1].split("\n\n", 2)[1].splitlines()
    ]
    assert rows[0] == ["In scope", "Out of scope"]
    assert [row[0] for row in rows[2:] if row[0]] == list(IN_SCOPE.values())
    assert [row[1] for row in rows[2:] if row[1]] == list(OUT_OF_SCOPE.values())

    # Phase 1 concerns section in guide
    assert guide.index("## What the increment judges") < guide.index("## Concerns (Phase 1)") \
        < guide.index("## What the framing already records as open")
    concerns_section = guide.split("## Concerns (Phase 1)", 1)[1].split("\n## ", 1)[0]
    concern_bullets = re.findall(r"(?ms)^- \*\*([^*]+):\*\*\s+`(\w+)`\.\s+(.*?)(?=^- \*\*|\n\n|\Z)", concerns_section)
    assert len(re.findall(r"(?m)^- ", concerns_section)) == len(concern_bullets), \
        "every Phase 1 guide bullet has a label and names its concern"
    model_order = re.findall(r"\bconcern\s+(\w+)\s*:", _code())
    assert model_order[0] == "eeNetworkTimingBoundary" and model_order[1:] == list(PHASE1_CONCERNS)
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
        "The framing viewpoint frames all seven, and a view of a later phase that answers a concern frames it as well.",
        "They do not judge whether the stakeholder, risk and viewpoint coverage is adequate; review does.",
    ):
        assert phrase in concerns_flat, phrase

    open_points = guide.split("## What the framing already records as open", 1)[1].split("\n## ", 1)[0]
    bullets = re.findall(r"(?ms)^- \*\*(.+?)\*\*\s+\(`(\w+)`\)\.\s+(.*?)(?=^- \*\*|\n\n|\Z)", open_points)
    assert [(name, label) for label, name, _body in bullets] == list(OPEN_POINTS.items())
    for _label, name, body in bullets:
        assert _flat(body) == _doc(f"item {name} : IncrementGap"), name

    boundaries = _flat(guide.split("## Boundaries", 1)[1].split("\n## ", 1)[0])
    for phrase in (
        "That scope makes no freedom-from-interference claim.",
        "Command-stream replay, fault injection, records and evaluators are also **System 2** enablers",
        "Testbed orchestration is chosen after a readiness probe; this framing selects none.",
        "Those figures never belong to production automotive Ethernet hardware, hardware PTP clocks or MCUs.",
    ):
        assert phrase in boundaries, phrase

    for target in (
        "../../textual-notation-of-model/packages/features/ee/ee_network_timing_framing.sysml",
        "../../textual-notation-of-model/packages/features/ee/VIEWS.md",
        "../../textual-notation-of-model/packages/features/ee/upstream.md",
        "ee-architecture-increment.md",
    ):
        assert f"]({target})" in guide, target

    assert guide.endswith("\n") and not guide.endswith("\n\n")


def test_upstream_index_and_record_link_live_vxedge_repo_and_contact() -> None:
    index_text = INDEX.read_text(encoding="utf-8")
    assert "https://github.com/vxedge/vxedge" in index_text
    assert "network-timing (`INC-EE-002`) benches" in index_text
    assert "docs/guides/ee-network-timing-increment.md" in index_text

    upstream_text = _flat(UPSTREAM_RECORD.read_text(encoding="utf-8"))
    assert "https://github.com/vxedge/vxedge" in upstream_text
    assert "https://vxedge.dev/collaborate/" in upstream_text
    assert "23:49 UTC on 2026-11-29" in upstream_text
    assert "On 2026-11-30, the project owner wrote to the vxedge contact (`hello@vxedge.dev`)" in upstream_text
    assert "does not follow replies" in upstream_text

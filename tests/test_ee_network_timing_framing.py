"""Content and structural pins for the Phase 0 framing of INC-EE-002.

INC-EE-002 frames Ethernet timing, traffic shaping under competing load, and
node clock synchronization on the zonal vehicle network between the central
computer and an actuation ECU on CAN, building on INC-EE-001 (BL-EE-001-P11).
These tests hold the Phase 0 package shape, scope, assumptions, gaps, framing
view, INC-EE-001 anchor cross-checks, guide parity, non-claims, and global
declaration uniqueness. They read SysML text; semantic validation belongs to
licensed Syside.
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
PACKAGE_USAGE = re.compile(r"(?m)^  (part|requirement|concern)\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*(\w+)")

PAST_BEHAVIOR = re.compile(
    r"(?i)\b(?:braked|stopped|rejected|detected|routed|forwarded|passed|failed|"
    r"dropped|recovered|crashed|hung|delivered)\b"
)
APPROVAL = re.compile(r"(?i)\b(?:compliant|complies|certified|homologated|type-approved|admitted)\b")
DATED = re.compile(r"(?i)\b(?:already|still|yet|today|currently|settled?)\b")

IN_SCOPE = {
    "eeTimingTopologyReuseInScope": (
        "Reuse of the INC-EE-001 four-node zonal vehicle-network topology "
        "(central computer network side, Ethernet backbone, two zone "
        "controllers, zone CAN FD buses, direct CAN FD link and actuation ECU) "
        "carrying the INC-DRIVING-002 driving command on both routes."
    ),
    "eeTimingCompetingLoadInScope": (
        "Defined competing background Ethernet traffic profiles sharing the "
        "Ethernet backbone alongside the driving command stream, including "
        "bulk burst and steady non-actuation flows across the backbone and "
        "non-actuation zone."
    ),
    "eeTimingTrafficShapingInScope": (
        "Ethernet traffic shaping and priority separation on the backbone "
        "(such as IEEE 802.1Qbv time-aware scheduling, IEEE 802.1Qav "
        "credit-based shaping or strict-priority queuing, selected in Phases "
        "6 to 8) compared against an unshaped baseline under the same "
        "competing load."
    ),
    "eeTimingClockSyncInScope": (
        "Time synchronization across the vehicle network nodes (such as IEEE "
        "802.1AS / gPTP or bounded per-node clock-offset handling, selected in "
        "Phases 6 to 8) and explicit measurement of clock-offset and drift "
        "effects on command issue-time validity and end-to-end latency."
    ),
    "eeTimingVerdictEvidenceInScope": (
        "Measured pass or fail verdicts for at most ten requirements "
        "(end-to-end latency bound, jitter bound, competing-load isolation, "
        "clock-offset resilience, and preserved INC-EE-001 command-detection "
        "and 200 ms simulation-time stop-response properties) across both "
        "routes on a reproducible software testbed, bound to topology, shaping "
        "configuration, load profile, clock configuration and commit revision."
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
        "every measured latency and jitter figure belongs to that software testbed",
    ),
    "asmEETimingControlledLoadComparison": (
        "Comparing shaped and unshaped backbone configurations under the exact same competing background traffic profile",
        "A readiness probe tests both host kernel support",
        "whether shaping effects remain separable from host noise first.",
        "If it does not hold, the owner decides how the increment goes on.",
    ),
}

GAPS = {
    "gapEETimingBudgetsNotSet": "Phase 5 derives explicit latency, jitter and clock-offset budgets",
    "gapEETimingShapingMechanismOpen": "is open for Phases 6 to 8.",
    "gapEETimingClockSyncModelOpen": "is open for Phases 6 to 8; how the Linux host testbed emulates or runs that synchronization belongs to the readiness probe and Phase 10 bench selection.",
    "gapEETimingTestbedOrchestrationOpen": "is open until the host readiness probe and Phase 10 bench selection.",
    "gapEETimingHostJitterAndPreemptRt": "is open for Phase 5 measurement criteria, the host readiness probe and Phase 10.",
    "gapEETimingReferenceAdmissionOpen": "reference vehicle-network admission stays open for the owner decision",
}

OPEN_POINTS = {
    "gapEETimingBudgetsNotSet": "Concrete latency, jitter and clock-skew budgets",
    "gapEETimingShapingMechanismOpen": "Ethernet traffic-shaping mechanism and load classes",
    "gapEETimingClockSyncModelOpen": "Node clock-synchronization mechanism",
    "gapEETimingTestbedOrchestrationOpen": "Testbed orchestration path",
    "gapEETimingHostJitterAndPreemptRt": "Host scheduling jitter without PREEMPT_RT",
    "gapEETimingReferenceAdmissionOpen": "Reference vehicle-network admission boundary",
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
    assert "part def EENetworkTimingIncrement :> EngineeringIncrement;" in code
    assert f"part <'{IDENTITY}'> eeNetworkTimingIncrement : EENetworkTimingIncrement" in code
    assert "requirement eeNetworkTimingProblem : ProblemStatement" in code
    assert "part eeNetworkTimingQuestion : IncrementEngineeringQuestion" in code
    assert "part eeNetworkTimingDecision : IncrementLifecycleDecision" in code
    assert "part def EETimedVehicleNetworkSystem" in code
    assert "part eeTimedVehicleNetworkSystem : EETimedVehicleNetworkSystem;" in code
    assert "part eeNetworkTimingScope : IncrementScope" in code
    assert "part eeNetworkTimingVerificationEnvironment : System2EngineeringAndAssuranceSystem" in code
    assert "IncrementBaselineDecision" not in code, "phase 0 framing has no baseline decision"

    charter = braced_body(code, "part eeNetworkTimingCharter : IncrementCharter")
    assert "ref part :>> increment = eeNetworkTimingIncrement;" in charter
    assert "ref part :>> systemOfInterest = eeTimedVehicleNetworkSystem;" in charter
    assert 'attribute :>> owner = "Orkun Yilmaz";' in charter
    assert re.findall(r"MethodPhase::\w+", charter) == APPLICABLE_PHASES
    expected_artifacts = re.search(r"attribute\s*:>>\s*expectedArtifacts\s*=\s*(.*?);", charter, re.S)
    assert expected_artifacts, "charter must declare expectedArtifacts"
    assert re.findall(r'"([^"]+)"', expected_artifacts.group(1)) == [PACKAGE], \
        "phase 0 charter names only the package that holds content now"

    assert _declared("InScopeItem") == set(IN_SCOPE)
    assert _declared("OutOfScopeItem") == set(OUT_OF_SCOPE)
    for name, expected in {**IN_SCOPE, **OUT_OF_SCOPE}.items():
        kind = "InScopeItem" if name in IN_SCOPE else "OutOfScopeItem"
        assert _doc(f"part {name} : {kind}") == expected, name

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
    gap_order = re.findall(r"\bpart\s+(?:<'[^']*'>\s*)?(\w+)\s*:\s*IncrementGap\b", code)
    assert gap_order == list(GAPS) == list(OPEN_POINTS)
    for name, phrases in ASSUMPTIONS.items():
        doc = _doc(f"part {name} : IncrementAssumption")
        for phrase in phrases:
            assert phrase in doc, (name, phrase)
    for name, phrase in GAPS.items():
        assert phrase in _doc(f"part {name} : IncrementGap"), name
    # System 1 shaping and clock-sync gaps stay free of Linux System 2 tools.
    for sys1_gap in ("gapEETimingShapingMechanismOpen", "gapEETimingClockSyncModelOpen"):
        gap_doc = _doc(f"part {sys1_gap} : IncrementGap")
        for tool in ("tc taprio", "tc cbs", "linuxptp", "vxedge"):
            assert tool not in gap_doc, (sys1_gap, tool)
    assert "disposition" not in code, "phase 0 gaps carry no disposition before phase 11"


def test_boundary_concern_and_framing_view_expose_every_package_usage() -> None:
    code = _code()
    concerns = re.findall(r"\bconcern\s+(\w+)\s*:\s*(\w+)", code)
    assert concerns == [("eeNetworkTimingBoundary", "IncrementBoundaryConcern")], \
        "phase 0 declares only the boundary concern; phase 1 adds engineering concerns"
    boundary = braced_body(code, "concern eeNetworkTimingBoundary : IncrementBoundaryConcern")
    assert "subject increment : EENetworkTimingIncrement;" in boundary
    assert "stakeholder systemsEngineer : SystemsEngineer;" in boundary
    assert "stakeholder verificationEngineer : VerificationEngineer;" in boundary
    assert _doc("concern eeNetworkTimingBoundary : IncrementBoundaryConcern").startswith(
        "Systems engineers and verification engineers need"
    )

    view = braced_body(code, "view eeNetworkTimingFramingView")
    viewpoint = braced_body(view, "viewpoint eeNetworkTimingFramingViewpoint : IncrementFramingViewpoint")
    assert re.findall(r"\bframe\s+(\w+)\s*;", viewpoint) == ["eeNetworkTimingBoundary"]
    assert "render asTreeDiagram;" in view
    exposed = re.findall(r"\bexpose\s+(\w+)\s*;", view)
    assert len(exposed) == len(set(exposed)), "each element is exposed once"
    usages = {name for _kind, name, _type in PACKAGE_USAGE.findall(code)}
    assert set(exposed) == usages | {"EENetworkTimingIncrement"}, (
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
    assert len(declared) >= 28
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
    assert "later phases and any readiness probe wait for a further decision of the owner." in flat
    assert "These are repository and lexical checks, not SysML semantic validation and not runtime verification." in flat
    assert "Owner-requested increment on timing, Ethernet traffic shaping under competing load and clock synchronization" in _doc(
        f"part <'{IDENTITY}'> eeNetworkTimingIncrement : EENetworkTimingIncrement"
    )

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
    assert quoted == _doc("part eeNetworkTimingQuestion : IncrementEngineeringQuestion")

    decision = _doc("part eeNetworkTimingDecision : IncrementLifecycleDecision")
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

    open_points = guide.split("## What the framing already records as open", 1)[1].split("\n## ", 1)[0]
    bullets = re.findall(r"(?ms)^- \*\*(.+?)\*\*\s+\(`(\w+)`\)\.\s+(.*?)(?=^- \*\*|\n\n|\Z)", open_points)
    assert [(name, label) for label, name, _body in bullets] == list(OPEN_POINTS.items())
    for _label, name, body in bullets:
        assert _flat(body) == _doc(f"part {name} : IncrementGap"), name

    boundaries = _flat(guide.split("## Boundaries", 1)[1].split("\n## ", 1)[0])
    for phrase in (
        "with no freedom-from-interference claim.",
        "command-stream replay, fault injection, records and evaluators are **System 2** enablers",
        "Testbed orchestration is chosen after a readiness probe; this framing selects none.",
        "never to production automotive Ethernet hardware, hardware PTP clocks or MCUs.",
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
    assert "candidate System 2 testbed named in the `INC-EE-002` framing (unselected pending readiness probe)" in index_text
    assert "docs/guides/ee-network-timing-increment.md" in index_text

    upstream_text = _flat(UPSTREAM_RECORD.read_text(encoding="utf-8"))
    assert "https://github.com/vxedge/vxedge" in upstream_text
    assert "https://vxedge.dev/collaborate/" in upstream_text
    assert "23:49 UTC on 2026-11-29" in upstream_text
    assert "On 2026-11-30, the project owner wrote to the vxedge contact (`hello@vxedge.dev`)" in upstream_text
    assert "does not follow replies" in upstream_text

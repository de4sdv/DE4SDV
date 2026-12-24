"""Content pins for the ODD monitoring operational context (INC-ODD-001 Phase 2).

These tests hold the Phase 2 operational context, boundary roles, standalone
HighwayCorridorODD bounds and CurrentOperationalDomain anchor, directional item
flows, control successions, solution-independent HighwayOperationalStates,
SYSMOD operational story and six scenarios (SC-ODD-001 to SC-ODD-006), Phase 0
traces and comments, three operational views and concerns, System 1/2
separation, abstraction-level hygiene, prose clarity, guide parity, and global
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

from scripts import check_naming, check_prose_clarity  # noqa: E402
from test_odd_monitoring_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"
ODD_DIR = ROOT / "textual-notation-of-model/packages/features/odd"
FRAMING = ODD_DIR / "odd_monitoring_framing.sysml"
MODEL = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_operational_context.sysml"

PACKAGE = "DE4SDV_ODDMonitoringOperationalContext"
FRAMING_PACKAGE = "DE4SDV_ODDMonitoringFraming"
DA_FRAMING_PACKAGE = "DE4SDV_DriverAssistanceFraming"
DA_OC_PACKAGE = "DE4SDV_DriverAssistanceOperationalContext"
MW_OC_PACKAGE = "DE4SDV_PlatformSoftwareOperationalContext"
CONTEXT = "oddMonitoringOperationalContext"
SOI = "oddComplianceMonitor"
SOI_TYPE = "ODDComplianceMonitorSystem"

#: Top-level context parts around the system of interest and their operational types.
CONTEXT_PARTS = {
    "highwayCorridor": "HighwayCorridorEnvironment",
    "environmentalConditionSource": "EnvironmentalConditionSource",
    "subjectVehicle": "SubjectVehicle",
    "driverAssistanceApplication": "DriverAssistanceSystem",
    "scorePath": "SCORECommandAndWarningPath",
    "aaosSDVGuest": "AAOSSDVGuestExecutionDomain",
    "protectedAEBSPath": "ProtectedAEBSPath",
    "driver": "Driver",
}

#: Actor bindings expected on oddMonitoringStory and each included scenario.
STORY_ACTORS = {
    "highwayCorridor": ("HighwayCorridorEnvironment", f"{CONTEXT}::highwayCorridor"),
    "environmentalConditionSource": ("EnvironmentalConditionSource", f"{CONTEXT}::environmentalConditionSource"),
    "subjectVehicle": ("SubjectVehicle", f"{CONTEXT}::subjectVehicle"),
    "driverAssistanceApplication": ("DriverAssistanceSystem", f"{CONTEXT}::driverAssistanceApplication"),
    "scorePath": ("SCORECommandAndWarningPath", f"{CONTEXT}::scorePath"),
    "oddStatusPresentation": ("ODDStatusPresentation", f"{CONTEXT}::aaosSDVGuest::oddStatusPresentation"),
    "protectedAEBSPath": ("ProtectedAEBSPath", f"{CONTEXT}::protectedAEBSPath"),
    "driver": ("Driver", f"{CONTEXT}::driver"),
}

ODD_BOUNDS = (
    "roadwayClassBound",
    "laneMarkingBound",
    "authorizedZoneBound",
    "precipitationBound",
    "visibilityBound",
    "illuminationBound",
    "egoSpeedBound",
    "perceptionHealthPrecondition",
)

OPERATIONAL_STATES = (
    "insideDeclaredEnvelope",
    "approachingEnvelopeBoundary",
    "outsideDeclaredEnvelope",
    "operatingConditionsUnobserved",
)

STORY = "oddMonitoringStory"
USE_CASE_DEF = "SuperviseHighwayOperatingEnvelope"
SCENARIOS = {
    "driveWithinDeclaredHighwayEnvelope": (
        "SC-ODD-001",
        "The ODD monitor enables engagement over Eclipse S-CORE",
    ),
    "inhibitEngagementOutsideHighwayEnvelope": (
        "SC-ODD-002",
        "The ODD monitor inhibits engagement over Eclipse S-CORE",
    ),
    "exitEnvelopeOnWeatherOrIlluminationChange": (
        "SC-ODD-003",
        "triggers bounded fallback over Eclipse S-CORE and reports the environmental exit cause",
    ),
    "exitEnvelopeOnSpeedOrZoneBoundary": (
        "SC-ODD-004",
        "triggers bounded exit on departure over Eclipse S-CORE and reports the exit cause",
    ),
    "failClosedOnUnavailableOrStaleObservations": (
        "SC-ODD-005",
        "inhibits engagement or triggers bounded fail-closed exit over Eclipse S-CORE",
    ),
    "recoverEligibilityAfterReturnInsideEnvelope": (
        "SC-ODD-006",
        "restores assistance eligibility without rapid oscillation",
    ),
}

OPERATION = "ODDMonitoringOperation"
ACTIONS = {
    "senseVehicleAndPerception": [("out", "onboardObservation", "OnboardOperatingObservation")],
    "observeExternalConditions": [("out", "worldObservation", "ExternalWorldObservation")],
    "requestHighwayAssistance": [("out", "activationRequest", "AssistanceActivationRequest")],
    "evaluateOperatingEnvelope": [
        ("in", "onboardObservation", "OnboardOperatingObservation"),
        ("in", "worldObservation", "ExternalWorldObservation"),
        ("in", "activationRequest", "AssistanceActivationRequest"),
        ("out", "gateCommand", "EngagementGateCommand"),
        ("out", "statusRequest", "ODDStatusNotificationRequest"),
    ],
    "carryODDExchangesOverSCORE": [
        ("in", "gateCommand", "EngagementGateCommand"),
        ("in", "statusRequest", "ODDStatusNotificationRequest"),
        ("out", "carriedGateCommand", "EngagementGateCommand"),
        ("out", "carriedStatusRequest", "ODDStatusNotificationRequest"),
    ],
    "gateDriverAssistance": [("in", "gateCommand", "EngagementGateCommand")],
    "presentODDStatus": [
        ("in", "statusRequest", "ODDStatusNotificationRequest"),
        ("out", "driverNotification", "DriverODDNotification"),
    ],
    "receiveODDNotification": [("in", "driverNotification", "DriverODDNotification")],
}

FLOWS = [
    ("senseVehicleAndPerception", "onboardObservation", "evaluateOperatingEnvelope", "onboardObservation"),
    ("observeExternalConditions", "worldObservation", "evaluateOperatingEnvelope", "worldObservation"),
    ("requestHighwayAssistance", "activationRequest", "evaluateOperatingEnvelope", "activationRequest"),
    ("evaluateOperatingEnvelope", "gateCommand", "carryODDExchangesOverSCORE", "gateCommand"),
    ("evaluateOperatingEnvelope", "statusRequest", "carryODDExchangesOverSCORE", "statusRequest"),
    ("carryODDExchangesOverSCORE", "carriedGateCommand", "gateDriverAssistance", "gateCommand"),
    ("carryODDExchangesOverSCORE", "carriedStatusRequest", "presentODDStatus", "statusRequest"),
    ("presentODDStatus", "driverNotification", "receiveODDNotification", "driverNotification"),
]

SUCCESSIONS = [
    ("evaluateOperatingEnvelope", "carryODDExchangesOverSCORE"),
    ("carryODDExchangesOverSCORE", "gateDriverAssistance"),
    ("carryODDExchangesOverSCORE", "presentODDStatus"),
    ("presentODDStatus", "receiveODDNotification"),
]

NONCLAIM = "No hardware sensor, on-road, safety, SOTIF, compliance or product-line admission claim is made."

#: Concrete signal/protocol/tool tokens and numeric thresholds kept out of Phase 2.
FORM_OR_PROTOCOL = re.compile(
    r"(?i)\b(?:COVESA_VSS|mw::com|SOME/IP|ROS 2|DDS|YAML|JSON|OpenODD|Pkl|Python|Linux|"
    r"ISO 26262|ISO 21448|ISO/PAS 8800|UNECE|R152|VisionPilot|Autoware|hz|mph|km/h|m/s)\b|\d"
)
IDENTITY = re.compile(
    r"\b(?:SC|INC|REQ)-[A-Z]+-\d{3}\b|\bBL-DRIVING-002-P11\b|\bADR 0014\b|"
    r"\b[Pp]hases? (?:[0-9]|1[01])(?: (?:to|and) (?:[0-9]|1[01]))?\b|\bSystem [12]\b|"
    r"\battribute depth = [12];|\bmaxRowHeight = 300;|\bcolumnWidth = 360;|DE4SDV|S-CORE|Town06_Opt"
)
SYS2_DOC_WORDS = re.compile(
    r"(?i)\b(?:CARLA|Town06_Opt|OpenDRIVE|simulator|simulated|injectors?|injected|injection|"
    r"projection scripts?|recordings?|recorded|evaluators?|cloud hosts?|testbeds?)\b"
)
SYS2_EXPLICIT_BOUNDARY = (
    "In verification a System 2 enabler stands in for it (oddMonitoringVerificationEnvironment)."
)


def _raw() -> str:
    assert MODEL.is_file(), "phase 2 of INC-ODD-001 needs an operational context model"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _top(body: str) -> str:
    kept, depth = [], 0
    for char in body:
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        elif depth == 0:
            kept.append(char)
    return "".join(kept)


def _package() -> str:
    return _top(braced_body(_code(), f"package {PACKAGE}"))


def _flat(text: str) -> str:
    return " ".join(text.split())


def _doc(raw: str, declaration: str) -> str:
    body = braced_body(raw, declaration)
    match = re.search(r"\bdoc\s*/\*(.*?)\*/", body, re.S)
    assert match, f"{declaration} has a doc"
    return _flat(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)))


def _guide_section() -> str:
    section = re.search(
        r"(?ms)^## Operational context, story and states \(Phase 2\)\n(.*?)(?=^## )",
        GUIDE.read_text(encoding="utf-8"),
    )
    assert section, "the guide has a Phase 2 section"
    return _flat(section.group(1))


def test_increment_has_exactly_one_operational_context_named_in_charter() -> None:
    code = _code()
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    assert re.findall(r"(?m)^package\s+(\w+)\s*\{", code) == [PACKAGE], "one global package per file"
    contexts = re.findall(r"\bpart\s+(\w+)\s*:\s*SystemContext\b", code)
    contexts += re.findall(r"\bpart\s+(\w+)\s*:\s*SystemContext\b", framing)
    assert contexts == [CONTEXT]
    charter = braced_body(framing, "item oddMonitoringCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts and re.findall(r'"([^"]+)"', artifacts.group(1))[:2] == [FRAMING_PACKAGE, PACKAGE]


def test_system_of_interest_is_black_box_and_boundary_matches_phase_zero() -> None:
    raw = _raw()
    code = _code()
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    charter = braced_body(framing, "item oddMonitoringCharter : IncrementCharter")
    soi_usage = re.search(r"systemOfInterest\s*=\s*(\w+)\s*;", charter).group(1)
    assert re.search(rf"\bpart\s+{soi_usage}\s*:\s*{SOI_TYPE}\s*;", framing)

    context = braced_body(code, f"part {CONTEXT} : SystemContext")
    assert re.search(rf"\bpart\s+{SOI}\s*:\s*{SOI_TYPE}\s*:>>\s*systemOfInterest\s*;", context)
    assert not re.search(rf"\bpart\s+{SOI}\s*:[^;{{]*\{{", context), "SoI must stay a black box in phase 2"
    parts = dict(re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)", _top(context)))
    assert parts == {SOI: SOI_TYPE, **CONTEXT_PARTS}

    aaos_body = braced_body(context, "part aaosSDVGuest : AAOSSDVGuestExecutionDomain")
    assert "part oddStatusPresentation : ODDStatusPresentation;" in aaos_body

    for pkg, symbol in (
        (FRAMING_PACKAGE, SOI_TYPE),
        (FRAMING_PACKAGE, "oddHighwayAvailabilityConcern"),
        (FRAMING_PACKAGE, "oddOperationalStateConcern"),
        (DA_FRAMING_PACKAGE, "DriverAssistanceSystem"),
        (DA_OC_PACKAGE, "SCORECommandAndWarningPath"),
        (MW_OC_PACKAGE, "AAOSSDVGuestExecutionDomain"),
    ):
        assert f"private import {pkg}::{symbol};" in code, f"{symbol} must be imported singly from {pkg}"
        assert not re.search(rf"\b(?:part|item)\s+def\s+{symbol}\b", code), f"reuse {symbol}, never redeclare"
    for forbidden_wildcard in (FRAMING_PACKAGE, DA_FRAMING_PACKAGE, DA_OC_PACKAGE, MW_OC_PACKAGE):
        assert not re.search(rf"\bprivate\s+import\s+{forbidden_wildcard}::\*", code)

    ctx_doc = _doc(raw, f"part {CONTEXT} : SystemContext")
    for phrase in ("oddMonitoringVerificationEnvironment", "black box", "System 1 roles only"):
        assert phrase in ctx_doc, phrase


def test_standalone_highway_odd_specification_and_cod_use_kernel_types() -> None:
    raw = _raw()
    code = _code()
    assert "item def HighwayCorridorODD :> OperationalDesignDomain" in code
    odd_def = braced_body(code, "item def HighwayCorridorODD :> OperationalDesignDomain")
    bounds = re.findall(r"\bitem\s+(\w+)\s*:\s*ODDAttributeConstraint\b", odd_def)
    assert tuple(bounds) == ODD_BOUNDS
    for bound in ODD_BOUNDS:
        doc = _doc(braced_body(raw, "item def HighwayCorridorODD :> OperationalDesignDomain"), f"item {bound} : ODDAttributeConstraint")
        assert "Observability:" in doc, f"{bound}: must declare observability source"
        assert "Exit strategy:" in doc, f"{bound}: must declare exit strategy"
    assert "item highwayCorridorODD : HighwayCorridorODD;" in code
    assert "item highwayCurrentOperationalDomain : CurrentOperationalDomain" in code
    assert "OperationalDesignDomain" not in braced_body(code, f"part {CONTEXT} : SystemContext"), \
        "ODD specification sits alongside SystemContext, not as a context actor"


def test_operational_states_stay_solution_independent() -> None:
    raw = _raw()
    code = _code()
    states_block = braced_body(code, "state def HighwayOperationalStates")
    raw_states = braced_body(raw, "state def HighwayOperationalStates")
    declared_states = tuple(re.findall(r"\bstate\s+(\w+)\s*\{", states_block))
    assert declared_states == OPERATIONAL_STATES
    transitions = re.findall(r"\btransition\s+first\s+(\w+)\s+then\s+(\w+)\s*;", states_block)
    assert len(transitions) == 10
    for src, dst in transitions:
        assert src in OPERATIONAL_STATES and dst in OPERATIONAL_STATES
    for state_name in OPERATIONAL_STATES:
        doc = _doc(raw_states, f"state {state_name}")
        assert "Permitted processes:" in doc and "Resulting states:" in doc, state_name
    # Operational states must stay strictly free of conceptual monitor modes and platform names.
    for forbidden in (
        "inODD",
        "boundaryWarning",
        "outOfODD",
        "unknownFailClosed",
        "S-CORE",
        "AAOS",
        "VisionPilot",
        "AEBS",
        "CARLA",
        "Town06_Opt",
    ):
        assert forbidden not in raw_states, f"HighwayOperationalStates leaked {forbidden!r}"


def test_context_and_story_hold_system_one_roles_only() -> None:
    raw = _raw()
    code = _code()
    context = braced_body(code, f"part {CONTEXT} : SystemContext")
    forbidden_code = (
        r"\b(?:System2\w*|DE4SDVEvidenceBaseline|OpenSourceReviewer|VerificationEngineer|"
        r"\w*Testbed\w*|\w*Injector\w*|\w*Recorder\w*|\w*Evaluator\w*|\w*Host\w*|"
        r"\w*Probe\w*|oddMonitoringVerificationEnvironment)\b"
    )
    assert not re.search(forbidden_code, context)
    for name in (STORY, *SCENARIOS):
        assert not re.search(forbidden_code, braced_body(code, f"use case {name}")), name

    sys1_blocks = [
        (f"action def {OPERATION}", braced_body(raw, f"action def {OPERATION}")),
        ("state def HighwayOperationalStates", braced_body(raw, "state def HighwayOperationalStates")),
        ("item def HighwayCorridorODD", braced_body(raw, "item def HighwayCorridorODD :> OperationalDesignDomain")),
        (f"use case def {USE_CASE_DEF}", braced_body(raw, f"use case def {USE_CASE_DEF} :> SYSMODSystemUseCaseBase")),
        *[(f"use case {name}", braced_body(raw, f"use case {name}")) for name in (STORY, *SCENARIOS)],
        (
            "part def EnvironmentalConditionSource",
            _doc(raw, "part def EnvironmentalConditionSource").replace(SYS2_EXPLICIT_BOUNDARY, ""),
        ),
    ]
    for label, text in sys1_blocks:
        leaks = SYS2_DOC_WORDS.findall(text)
        assert not leaks, f"{label}: System 2 wording leaked: {leaks}"


def test_every_use_case_binds_subject_and_actors_to_context() -> None:
    code = _code()
    usages = re.findall(r"\buse case\s+(?!def\b)(\w+)", _package())
    assert usages == [STORY, *SCENARIOS]
    for name in usages:
        body = braced_body(code, f"use case {name}")
        assert re.search(rf"\bsubject\s+{SOI}\s*:\s*{SOI_TYPE}\s*=\s*{CONTEXT}::{SOI}\s*;", body), name
        declared = re.findall(r"\bactor\s+(\w+)\s*:", body)
        actors = re.findall(rf"\bactor\s+(\w+)\s*:\s*(\w+)\s*=\s*({CONTEXT}::[\w:]+)\s*;", body)
        assert len(actors) == len(declared), f"{name}: every actor must bind to a context part"
        assert {a: (t, p) for a, t, p in actors} == STORY_ACTORS, name

    uc_def = braced_body(code, f"use case def {USE_CASE_DEF} :> SYSMODSystemUseCaseBase")
    for slot in ("ucMotivation", "ucTrigger", "ucResult"):
        assert re.search(rf'\battribute\s+redefines\s+{slot}\s*=\s*"[^"]+"\s*;', uc_def), slot


def test_story_holds_six_scenarios_with_nonclaims() -> None:
    raw = _raw()
    code = _code()
    story = braced_body(code, f"use case {STORY} : {USE_CASE_DEF}")
    assert re.findall(r"\binclude\s+(\w+)\s*;", story) == list(SCENARIOS)
    assert re.search(r"\bfirst\s+start\s*;", story) and re.search(r"\bthen\s+done\s*;", story)
    for name, (scenario_id, phrase) in SCENARIOS.items():
        doc = _doc(raw, f"use case {name}")
        assert doc.startswith(scenario_id + " "), f"{name} must start with {scenario_id}"
        assert phrase in doc, f"{name} missing expected phrase"
        assert doc.endswith(NONCLAIM), f"{name} missing required non-claim"
    ids = re.findall(r"SC-ODD-\d{3}", raw)
    assert sorted(set(ids)) == sorted(s[0] for s in SCENARIOS.values())


def test_boundary_flows_and_control_successions_preserve_aebs_independence() -> None:
    code = _code()
    operation = braced_body(code, f"action def {OPERATION}")
    flows = re.findall(r"\bflow\s+from\s+(\w+)\.(\w+)\s+to\s+(\w+)\.(\w+)\s*;", operation)
    assert sorted(flows) == sorted(FLOWS)
    assert re.findall(r"\bfirst\s+(\w+)\s+then\s+(\w+)\s*;", operation) == SUCCESSIONS
    assert re.findall(r"\baction\s+(\w+)\s*\{", operation) == list(ACTIONS)
    for action, parameters in ACTIONS.items():
        assert re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", braced_body(operation, f"action {action}")) == parameters, action
    assert not [f for f in flows if "aebs" in " ".join(f).lower()], "no operational flow enters or alters protected AEBS"
    assert not [f for f in flows if f[0] == "receiveODDNotification"], "driver notification is receive-only"
    assert re.search(rf"\baction\s+oddMonitoringOperation\s*:\s*{OPERATION}\s*;", code)


def test_three_operational_views_frame_phase_two_and_phase_one_concerns() -> None:
    code = _code()
    assert re.findall(r"\bview\s+(\w+)", _package()) == [
        "oddMonitoringOperationalContextView",
        "oddMonitoringOperationalStoryView",
        "oddOperationalStateTableView",
    ]

    ctx_view = braced_body(code, "view oddMonitoringOperationalContextView")
    assert "OperationalContextDefinitionViewpoint" in ctx_view
    assert re.findall(r"\bframe\s+([\w:]+)\s*;", ctx_view) == ["oddMonitoringContextConcern"]
    assert set(re.findall(r"\bexpose\s+([\w:*]+)\s*;", ctx_view)) == {
        CONTEXT,
        f"{CONTEXT}::*",
        "highwayCorridorODD",
        "highwayCorridorODD::*",
        "highwayCurrentOperationalDomain",
        "oddMonitoringOperation",
    }
    assert "render asTreeDiagram;" in ctx_view

    story_view = braced_body(code, "view oddMonitoringOperationalStoryView")
    assert "OperationalStoryViewpoint" in story_view
    assert re.findall(r"\bframe\s+([\w:]+)\s*;", story_view) == [
        "oddMonitoringStoryConcern",
        "oddHighwayAvailabilityConcern",
    ]
    assert set(re.findall(r"\bexpose\s+([\w:*]+)\s*;", story_view)) == {STORY, f"{STORY}::*"}
    assert "render asTreeDiagram;" in story_view

    state_view = braced_body(code, "view oddOperationalStateTableView : TVD::TableView")
    assert "OperationalStateViewpoint" in state_view
    assert re.findall(r"\bframe\s+([\w:]+)\s*;", state_view) == [
        "oddMonitoringOperationalStateConcern",
        "oddOperationalStateConcern",
    ]
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", state_view) == [
        f"HighwayOperationalStates::{state}" for state in OPERATIONAL_STATES
    ]
    assert "filter @ SysML::StateUsage;" in state_view


def test_dependencies_and_comments_trace_to_phase_zero() -> None:
    raw = _raw()
    code = _code()
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    deps = re.findall(r"\bdependency\s+(\w+)\s+from\s+([\w:]+)\s+to\s+([\w:]+)\s*;", code)
    assert len(deps) == 10
    for _, _, supplier in deps:
        assert supplier.startswith(f"{FRAMING_PACKAGE}::"), supplier
        name = supplier.split("::")[-1]
        assert re.search(rf"\b(?:requirement|part|item)\s+{name}\s*:", framing), f"{name} not found in framing"

    abouts = re.findall(r"\bcomment\s+(\w+)\s+about\s+([\w:]+)", raw)
    assert abouts == [
        ("oddProtectedAEBSIndependenceComment", f"{FRAMING_PACKAGE}::oddAEBSModificationOutOfScope"),
        ("oddObservabilitySourceBoundaryComment", f"{FRAMING_PACKAGE}::gapODDObservabilityOracleVsOnboard"),
    ]


def test_phase_two_keeps_abstraction_hygiene_prose_clarity_and_unique_declarations() -> None:
    raw = _raw()
    code = _code()
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []
    assert check_prose_clarity.check_text(raw, path=MODEL.relative_to(ROOT).as_posix(), suffix=".sysml") == []
    assert not re.search(r"\b(?:verify|satisfy)\s+\w+", code)
    assert "COVESA_VSS" not in raw

    for item_name in (
        "OnboardOperatingObservation",
        "ExternalWorldObservation",
        "AssistanceActivationRequest",
        "EngagementGateCommand",
        "ODDStatusNotificationRequest",
        "DriverODDNotification",
    ):
        assert braced_body(code, f"item def {item_name}").split() == ["doc"], f"{item_name} stays untyped in phase 2"

    for label, text in ((MODEL.name, raw), ("guide Phase 2 section", _guide_section())):
        assert not PAST_BEHAVIOR.findall(text), f"{label} reports past behavior: {PAST_BEHAVIOR.findall(text)}"
        assert not APPROVAL.findall(text), f"{label} makes approval claim: {APPROVAL.findall(text)}"
        assert not DATED.findall(text), f"{label} contains dated word: {DATED.findall(text)}"
        body_text = text.split(f"package {PACKAGE}", 1)[1] if label == MODEL.name else text
        flattened = _flat(re.sub(r"(?m)^\s*\*\s?", " ", body_text))
        for sentence in re.split(r"(?<=[.;:])\s+", flattened):
            bare = re.sub(IDENTITY, "", sentence)
            assert not FORM_OR_PROTOCOL.search(bare), f"{label} leaks phase 5/8 detail or number: {sentence}"

    kinds = r"(?:part def|part|item def|action def|action|state def|use case def|use case|concern|view|dependency)"
    declared = set(re.findall(rf"(?m)^  {kinds}\s+(?:<'[^']*'>\s*)?(\w+)", code))
    assert len(declared) >= 35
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


def test_guide_has_phase_two_section_and_links_operational_context() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    assert "../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_operational_context.sysml" in guide
    flat = _guide_section()
    for phrase in (
        "Phase 2 draws the boundary that Phase 0 states and does not move it.",
        "`HighwayCorridorEnvironment`",
        "`EnvironmentalConditionSource`",
        "`SubjectVehicle`",
        "`DriverAssistanceSystem`",
        "`SCORECommandAndWarningPath`",
        "`AAOSSDVGuestExecutionDomain`",
        "`ProtectedAEBSPath`",
        "`Driver`",
        "`HighwayCorridorODD`",
        "`SC-ODD-001`",
        "`SC-ODD-002`",
        "`SC-ODD-003`",
        "`SC-ODD-004`",
        "`SC-ODD-005`",
        "`SC-ODD-006`",
        "`HighwayOperationalStates`",
        "`oddMonitoringOperationalContextView`",
        "`oddMonitoringOperationalStoryView`",
        "`oddOperationalStateTableView`",
        NONCLAIM,
    ):
        assert phrase in flat, phrase

"""Content pins for the E/E vehicle-network timing operational context (INC-EE-002 Phase 2).

These tests hold the Phase 2 operational context, boundary roles, directional
item flows, control successions, SYSMOD operational story and five scenarios
(SC-EE-008 to SC-EE-012), Phase 0 traces and comments, operational views and
concerns, System 1/2 separation, abstraction-level hygiene, guide parity, and
global declaration uniqueness. They read SysML text; semantic validation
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
from test_ee_network_timing_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"
EE = ROOT / "textual-notation-of-model/packages/features/ee"
FRAMING = EE / "ee_network_timing_framing.sysml"
MODEL = EE / "ee_network_timing_operational_context.sysml"

PACKAGE = "DE4SDV_EENetworkTimingOperationalContext"
FRAMING_PACKAGE = "DE4SDV_EENetworkTimingFraming"
EE001_OC_PACKAGE = "DE4SDV_EEArchitectureOperationalContext"
DA_PACKAGE = "DE4SDV_DriverAssistanceOperationalContext"
CONTEXT = "eeNetworkTimingOperationalContext"
SOI = "timedVehicleNetwork"
SOI_TYPE = "EETimedVehicleNetworkSystem"

#: Context parts around the system of interest and their kernel, reused or new operational types.
CONTEXT_PARTS = {
    "commandSource": "DrivingCommandSource",
    "scorePath": "SCORECommandAndWarningPath",
    "backgroundTrafficSource": "VehicleDomainBackgroundTrafficSource",
    "vehicle": "SubjectVehicle",
    "nonActuationDestination": "NonActuationTrafficDestination",
}

STORY = "timedVehicleNetworkStory"
USE_CASE_DEF = "CarryTimedDrivingCommandUnderLoad"
SCENARIOS = {
    "carryCommandOnZoneRouteUnderShapedLoad": (
        "SC-EE-008",
        "crosses the Ethernet backbone and a zone controller alongside competing background traffic with traffic shaping active",
    ),
    "carryCommandOnDirectLinkUnderBackboneLoad": (
        "SC-EE-009",
        "takes the direct link that bypasses the Ethernet backbone and zone controllers while competing background traffic loads the backbone",
    ),
    "carryCommandUnderUnshapedCompetingLoad": (
        "SC-EE-010",
        "traverses the Ethernet backbone and a zone controller without backbone traffic shaping active while competing background traffic shares the backbone",
    ),
    "carryCommandUnderNodeClockOffset": (
        "SC-EE-011",
        "operates under node clock synchronization, clock offset or drift across the compute nodes alongside competing background traffic",
    ),
    "respondToFaultOrUntimelyCommandUnderLoad": (
        "SC-EE-012",
        "encounters a command fault, untimely command or link loss under competing background traffic on either route",
    ),
}

OPERATION = "TimedVehicleNetworkOperation"
ACTIONS = {
    "giveDrivingCommand": [("out", "drivingCommand", "DrivingCommand")],
    "carryCommandOverSCORE": [("in", "drivingCommand", "DrivingCommand"), ("out", "carriedCommand", "DrivingCommand")],
    "offerCompetingBackgroundTraffic": [("out", "backgroundTraffic", "CompetingBackgroundTraffic")],
    "carryTimedCommandUnderLoad": [
        ("in", "drivingCommand", "DrivingCommand"),
        ("in", "competingTraffic", "CompetingBackgroundTraffic"),
        ("out", "appliedCommand", "DrivingCommand"),
        ("out", "carriedBackgroundTraffic", "CompetingBackgroundTraffic"),
    ],
    "moveVehicle": [("in", "appliedCommand", "DrivingCommand")],
    "receiveNonActuationTraffic": [("in", "backgroundTraffic", "CompetingBackgroundTraffic")],
}
ACTION_DOC_PHRASES = {
    "giveDrivingCommand": "gives the driving command",
    "carryCommandOverSCORE": "hands the driving command to the timed vehicle network",
    "offerCompetingBackgroundTraffic": "offer competing non-safety background traffic",
    "carryTimedCommandUnderLoad": "stop response leaves toward the vehicle on the same actuation flow",
    "moveVehicle": "nothing flows back to the timed vehicle network",
    "receiveNonActuationTraffic": "nothing flows back to the timed vehicle network",
}
FLOWS = [
    ("giveDrivingCommand", "drivingCommand", "carryCommandOverSCORE", "drivingCommand"),
    ("carryCommandOverSCORE", "carriedCommand", "carryTimedCommandUnderLoad", "drivingCommand"),
    ("offerCompetingBackgroundTraffic", "backgroundTraffic", "carryTimedCommandUnderLoad", "competingTraffic"),
    ("carryTimedCommandUnderLoad", "appliedCommand", "moveVehicle", "appliedCommand"),
    ("carryTimedCommandUnderLoad", "carriedBackgroundTraffic", "receiveNonActuationTraffic", "backgroundTraffic"),
]
SUCCESSIONS = [
    ("giveDrivingCommand", "carryCommandOverSCORE"),
    ("carryCommandOverSCORE", "carryTimedCommandUnderLoad"),
]

#: Phase 5/8 command fields, numeric criteria, rates, concrete shaping/sync protocols, and platform allocations kept out of Phase 2.
FORM_OR_PROTOCOL = re.compile(
    r"(?i)\b(?:issue[ -]?times?|sequence[ -]?counts?|sequence[ -]?numbers?|check[ -]?values?|"
    r"checksums?|counters?|counting|cadences?|periods?|periodic|rates?|hz|cycle times?|"
    r"steps? sizes?|delay limits?|802\.1Qbv|802\.1Qav|802\.1AS|Qbv|Qav|1AS|gPTP|PTP|TSN|"
    r"IEEE 1722|ACF_CAN|VLAN|tc taprio|tc cbs|taprio|cbs|mqprio|netem|linuxptp|ptp4l|phc2sys|"
    r"SO_TIMESTAMPING|OVS|vxedge|veth|vxcan|podman|docker|PREEMPT_RT|"
    r"strict[- ]priority|credit[- ]based|time[- ]aware|infotainment|IVI|AAOS)\b|\d"
)
#: Constrained phase/system/identifier tokens stripped before checking bare digits.
IDENTITY = re.compile(
    r"\b(?:SC|INC|REQ)-[A-Z]+-\d{3}\b|\bBL-EE-001-P11\b|\bADR 0014\b|"
    r"\b[Pp]hases? (?:[0-9]|1[01])(?: (?:to|and) (?:[0-9]|1[01]))?\b|\bSystem [12]\b|"
    r"\battribute depth = [12];|DE4SDV|INC001|S-CORE"
)
CLAIM = re.compile(
    r"(?i)\b(?:deadline|latency|jitter|real-time|meets|guarantee[sd]?|ASIL|safe|safely|safer|"
    r"freedom[- ]from[- ]interference)\b"
)
#: Exact permitted non-claim sentences where "freedom-from-interference" appears only as a negation.
NONCLAIM_SENTENCES = frozenset({
    "No hardware timing, safety, freedom-from-interference, compliance or product-line admission claim is made.",
    "Operate the timed zonal vehicle network under competing background traffic and node clock-offset conditions "
    "without selecting shaping or clock-synchronization mechanisms and without any hardware timing, safety, "
    "freedom-from-interference, compliance or product-line admission claim.",
})
SYS2_DOC_WORDS = re.compile(
    r"(?i)\b(?:replays?|testbeds?|recordings?|recorded|injections?|injected|injectors?|"
    r"generators?|probes?|evaluators?|hosts?)\b"
)
SYS2_PART_DEF_EXPLICIT_BOUNDARY = (
    "In verification a System 2 enabler stands in for it (eeNetworkTimingVerificationEnvironment)."
)

CONCERN_DOCS = {
    "eeNetworkTimingContextConcern": (
        "OperationalContextConcern",
        "System architects, systems engineers and open-source reviewers need to see what sits inside the timed "
        "zonal vehicle network and what sits around it: the driving-command source, the Eclipse S-CORE path, the "
        "external vehicle-domain applications offering competing background traffic, the subject vehicle and the "
        "non-actuation destination, and which item crosses the boundary in which direction with no upstream "
        "feedback.",
    ),
    "eeNetworkTimingStoryConcern": (
        "OperationalStoryConcern",
        "Systems engineers, verification engineers and open-source reviewers need the timed zonal vehicle network "
        "told in stakeholder language: driving-command carriage on the zone-controller route under shaped "
        "competing load, on the direct link under concurrent backbone load, under unshaped competing load, under "
        "node clock offset or drift, and under faults or untimely commands leading to the stop response.",
    ),
}


def _raw() -> str:
    assert MODEL.is_file(), "phase 2 of INC-EE-002 needs an operational context model"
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
        r"(?ms)^## Operational context and story \(Phase 2\)\n(.*?)(?=^## )",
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
    charter = braced_body(framing, "part eeNetworkTimingCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts and re.findall(r'"([^"]+)"', artifacts.group(1))[:2] == [FRAMING_PACKAGE, PACKAGE]


def test_system_of_interest_is_charter_network_as_black_box() -> None:
    code = _code()
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    charter = braced_body(framing, "part eeNetworkTimingCharter : IncrementCharter")
    soi_usage = re.search(r"systemOfInterest\s*=\s*(\w+)\s*;", charter).group(1)
    assert re.search(rf"\bpart\s+{soi_usage}\s*:\s*{SOI_TYPE}\s*;", framing)
    context = braced_body(code, f"part {CONTEXT} : SystemContext")
    assert re.search(rf"\bpart\s+{SOI}\s*:\s*{SOI_TYPE}\s*:>>\s*systemOfInterest\s*;", context)
    assert not re.search(rf"\bpart\s+{SOI}\s*:[^;{{]*\{{", context), "SoI must stay a black box in phase 2"
    parts = dict(re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)", _top(context)))
    assert parts == {SOI: SOI_TYPE, **CONTEXT_PARTS}


def test_phase_zero_boundary_and_reused_definitions_hold() -> None:
    raw = _raw()
    code = _code()
    context = braced_body(code, f"part {CONTEXT} : SystemContext")
    for name, type_name in re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)", context):
        if name == SOI:
            continue
        assert not re.search(
            r"(?i)ecu|zone|backbone|\bcan\b|directlink|centralcomputer|gateway|shaper|switch|clock",
            f"{name} {type_name}",
        ), f"{name}: internal network element leaked into context"
        if name != "nonActuationDestination":
            assert "actuat" not in f"{name} {type_name}".lower(), f"{name}: actuation element belongs inside SoI"

    for pkg, symbol in (
        (DA_PACKAGE, "DrivingCommand"),
        (DA_PACKAGE, "SCORECommandAndWarningPath"),
        (EE001_OC_PACKAGE, "DrivingCommandSource"),
    ):
        assert f"private import {pkg}::{symbol};" in code, f"{symbol} must be imported singly from {pkg}"
        assert not re.search(rf"\b(?:part|item)\s+def\s+{symbol}\b", code), f"reuse {symbol}, never redeclare it"
    assert not re.search(rf"\bprivate\s+import\s+{DA_PACKAGE}::\*", code)
    assert not re.search(rf"\bprivate\s+import\s+{EE001_OC_PACKAGE}::\*", code)

    assert re.findall(r"\b(?:part|item|action|use case)\s+def\s+(\w+)", code) == [
        "VehicleDomainBackgroundTrafficSource",
        "NonActuationTrafficDestination",
        "CompetingBackgroundTraffic",
        OPERATION,
        USE_CASE_DEF,
    ]
    assert re.search(r"\bpart\s+def\s+VehicleDomainBackgroundTrafficSource\s*:>\s*OperationalEntity\s*\{", code)
    assert re.search(r"\bpart\s+def\s+NonActuationTrafficDestination\s*:>\s*OperationalEntity\s*\{", code)
    assert not re.search(r"\bconcern def\b", code)

    item_body = braced_body(code, "item def CompetingBackgroundTraffic")
    assert item_body.split() == ["doc"], "phase 2 item def must stay untyped"

    for role_def in ("VehicleDomainBackgroundTrafficSource", "NonActuationTrafficDestination"):
        role_doc = _doc(raw, f"part def {role_def} :> OperationalEntity")
        assert "phase 8" in role_doc.lower() and "allocation" in role_doc.lower(), role_def
        assert "System 1" in role_doc, role_def

    ctx_doc = _doc(raw, f"part {CONTEXT} : SystemContext")
    for phrase in (
        "eeNetworkTimingVerificationEnvironment",
        "black box",
        "System 1 roles only",
        "receives only",
    ):
        assert phrase in ctx_doc, phrase


def test_context_and_story_hold_system_one_roles_only() -> None:
    raw = _raw()
    code = _code()
    context = braced_body(code, f"part {CONTEXT} : SystemContext")
    forbidden_code = (
        r"\b(?:System2\w*|DE4SDVEvidenceBaseline|OpenSourceReviewer|VerificationEngineer|"
        r"\w*Testbed\w*|\w*Replay\w*|\w*Injection\w*|\w*Injector\w*|\w*VehicleModel\w*|"
        r"\w*Recorder\w*|\w*Recording\w*|\w*Evaluator\w*|\w*Host\w*|\w*Generator\w*|"
        r"\w*Probe\w*|eeNetworkTimingVerificationEnvironment)\b"
    )
    assert not re.search(forbidden_code, context), "System 2 roles must not appear in SystemContext code"
    for name in (STORY, *SCENARIOS):
        assert not re.search(forbidden_code, braced_body(code, f"use case {name}")), name

    # Scan System 2 wording (including plurals) across all System 1 definitions, context child parts, action and use cases.
    sys1_blocks = [
        ("item def CompetingBackgroundTraffic", braced_body(raw, "item def CompetingBackgroundTraffic")),
        (f"action def {OPERATION}", braced_body(raw, f"action def {OPERATION}")),
        (f"use case def {USE_CASE_DEF}", braced_body(raw, f"use case def {USE_CASE_DEF} :> SYSMODSystemUseCaseBase")),
        *[(f"use case {name}", braced_body(raw, f"use case {name}")) for name in (STORY, *SCENARIOS)],
        *[
            (f"part {part}", braced_body(braced_body(raw, f"part {CONTEXT} : SystemContext"), f"part {part} : {ptype}"))
            for part, ptype in CONTEXT_PARTS.items()
        ],
    ]
    for role_def in ("VehicleDomainBackgroundTrafficSource", "NonActuationTrafficDestination"):
        doc_clean = _doc(raw, f"part def {role_def} :> OperationalEntity").replace(SYS2_PART_DEF_EXPLICIT_BOUNDARY, "")
        sys1_blocks.append((f"part def {role_def}", doc_clean))

    for label, text in sys1_blocks:
        leaks = SYS2_DOC_WORDS.findall(text)
        assert not leaks, f"{label}: System 2 wording leaked: {leaks}"

    assert not re.search(
        r"\b(?:part|item|concern|use case) def (?:SubjectVehicle|SystemContext|OperationalEntity|"
        r"EETimedVehicleNetworkSystem|DrivingCommandSource)\b",
        code,
    ), "kernel and precedent definitions must never be shadowed"


def test_every_use_case_binds_subject_and_actors_to_context() -> None:
    code = _code()
    context_parts = dict(
        re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)", _top(braced_body(code, f"part {CONTEXT} : SystemContext")))
    )
    usages = re.findall(r"\buse case\s+(?!def\b)(\w+)", _package())
    assert usages == [STORY, *SCENARIOS]
    for name in usages:
        body = braced_body(code, f"use case {name}")
        assert re.search(rf"\bsubject\s+{SOI}\s*:\s*{SOI_TYPE}\s*=\s*{CONTEXT}::{SOI}\s*;", body), \
            f"{name}: subject must bind to context SoI"
        declared = re.findall(r"\bactor\s+(\w+)\s*:", body)
        actors = re.findall(rf"\bactor\s+(\w+)\s*:\s*(\w+)\s*=\s*{CONTEXT}::(\w+)\s*;", body)
        assert len(actors) == len(declared), f"{name}: every actor must bind to a context part"
        assert {(a, t, p) for a, t, p in actors} == {(p, t, p) for p, t in CONTEXT_PARTS.items()}, \
            f"{name}: all five context actors must be bound"
        assert context_parts.get(SOI) == SOI_TYPE
        for actor, type_name, part in actors:
            assert context_parts.get(part) == type_name, f"{name}: actor {actor} type mismatch"

    assert f"use case def {USE_CASE_DEF} :> SYSMODSystemUseCaseBase" in code
    uc_def = braced_body(code, f"use case def {USE_CASE_DEF} :> SYSMODSystemUseCaseBase")
    for slot in ("ucMotivation", "ucTrigger", "ucResult"):
        assert re.search(rf'\battribute\s+redefines\s+{slot}\s*=\s*"[^"]+"\s*;', uc_def), slot
    assert "needs a timed zonal vehicle network" in uc_def, "ucMotivation states System 1 operational need, not a S2 question"
    assert re.search(rf"\buse case\s+{STORY}\s*:\s*{USE_CASE_DEF}\s*\{{", code)


def test_story_holds_five_scenarios_with_nonclaims() -> None:
    raw = _raw()
    code = _code()
    story = braced_body(code, f"use case {STORY} : {USE_CASE_DEF}")
    assert re.findall(r"\binclude\s+(\w+)\s*;", story) == list(SCENARIOS)
    assert re.search(r"\bfirst\s+start\s*;", story) and re.search(r"\bthen\s+done\s*;", story)
    for name, (scenario_id, phrase) in SCENARIOS.items():
        doc = _doc(raw, f"use case {name}")
        assert doc.startswith(scenario_id + " "), f"{name} must start with {scenario_id}"
        assert phrase in doc, f"{name} missing expected phrase"
        assert doc.endswith(
            "No hardware timing, safety, freedom-from-interference, compliance or product-line admission claim is made."
        ), f"{name} missing required non-claim"

    # SC-EE-010 must complete the full System 1 operational path to the actuation ECU and vehicle.
    unshaped = _doc(raw, "use case carryCommandUnderUnshapedCompetingLoad")
    for phrase in ("zone controller", "actuation ECU", "vehicle", "stop response"):
        assert phrase in unshaped, f"SC-EE-010 missing operational end-to-end phrase {phrase!r}"
    for forbidden in ("baseline condition", "alongside the shaped case", "runtime outcome", "comparative verdicts"):
        assert forbidden not in unshaped, f"SC-EE-010 leaked System 2 test-campaign wording {forbidden!r}"

    # Parent use case def and story objectives carry explicit non-claims.
    uc_def_obj = _doc(braced_body(raw, f"use case def {USE_CASE_DEF} :> SYSMODSystemUseCaseBase"), "objective")
    assert uc_def_obj.endswith(
        "No hardware timing, safety, freedom-from-interference, compliance or product-line admission claim is made."
    )
    story_obj = _doc(braced_body(raw, f"use case {STORY} : {USE_CASE_DEF}"), "objective")
    assert story_obj in NONCLAIM_SENTENCES

    ids = re.findall(r"SC-[A-Z]+-\d{3}", raw)
    assert sorted(set(ids)) == sorted(s[0] for s in SCENARIOS.values()), "only SC-EE-008 to SC-EE-012"


def test_boundary_flows_and_control_successions_cross_in_drawn_directions() -> None:
    raw = _raw()
    code = _code()
    operation = braced_body(code, f"action def {OPERATION}")
    flows = re.findall(r"\bflow\s+from\s+(\w+)\.(\w+)\s+to\s+(\w+)\.(\w+)\s*;", operation)
    assert {(s, i) for s, i, t, _ in flows if t == "carryTimedCommandUnderLoad"} == {
        ("carryCommandOverSCORE", "carriedCommand"),
        ("offerCompetingBackgroundTraffic", "backgroundTraffic"),
    }
    assert {(i, t) for s, i, t, _ in flows if s == "carryTimedCommandUnderLoad"} == {
        ("appliedCommand", "moveVehicle"),
        ("carriedBackgroundTraffic", "receiveNonActuationTraffic"),
    }
    assert not [f for f in flows if f[0] in ("moveVehicle", "receiveNonActuationTraffic")], \
        "vehicle and non-actuation destination are receive-only (no upstream feedback)"
    assert sorted(flows) == sorted(FLOWS)

    successions = re.findall(r"\bfirst\s+(\w+)\s+then\s+(\w+)\s*;", operation)
    assert successions == SUCCESSIONS, "only command source -> S-CORE -> timed network is serialized; competing load stays concurrent"

    assert re.findall(r"\baction\s+(\w+)\s*\{", operation) == list(ACTIONS)
    op_raw = braced_body(raw, f"action def {OPERATION}")
    for action, parameters in ACTIONS.items():
        assert re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", braced_body(operation, f"action {action}")) == \
            parameters, action
        assert ACTION_DOC_PHRASES[action] in _doc(op_raw, f"action {action}"), action
    assert re.search(rf"\baction\s+timedVehicleNetworkOperation\s*:\s*{OPERATION}\s*;", code)


def test_operational_views_frame_operational_concerns_and_phase_one_beneficiary_concern() -> None:
    raw = _raw()
    code = _code()
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    expected = {
        "eeNetworkTimingOperationalContextView": (
            "OperationalContextDefinitionViewpoint",
            ["eeNetworkTimingContextConcern"],
            "OperationalContextConcern",
            {CONTEXT, f"{CONTEXT}::*", "timedVehicleNetworkOperation"},
            "2",
        ),
        "eeNetworkTimingOperationalStoryView": (
            "OperationalStoryViewpoint",
            ["eeNetworkTimingStoryConcern", "eeTimedVehicleCommandConcern"],
            "OperationalStoryConcern",
            {STORY, f"{STORY}::*"},
            "1",
        ),
    }
    assert re.findall(r"\bview\s+(\w+)", _package()) == list(expected)
    assert re.search(r"\bconcern\s+eeTimedVehicleCommandConcern\s*:\s*OperationalCapabilityConcern\b", framing)
    assert "Answered by the operational story of phase 2." in _doc(
        FRAMING.read_text(encoding="utf-8"),
        "concern eeTimedVehicleCommandConcern : OperationalCapabilityConcern",
    )
    for view_name, (viewpoint, frames, concern_type, exposed, depth) in expected.items():
        view = braced_body(code, f"view {view_name}")
        assert re.search(rf"\bviewpoint\s+\w+\s*:\s*{viewpoint}\s*\{{", view), view_name
        assert re.findall(r"\bframe\s+([\w:]+)\s*;", view) == frames, view_name
        assert set(re.findall(r"\bexpose\s+([\w:*]+)\s*;", view)) == exposed, view_name
        assert re.search(rf"\battribute\s+depth\s*=\s*{depth}\s*;", view), view_name
        assert re.search(r"\battribute\s+showAnnotationRows\s*=\s*false\s*;", view), view_name
        assert re.search(r"\brender\s+asTreeDiagram\s*;", view), view_name
        concern_body = braced_body(code, f"concern {frames[0]} : {concern_type}")
        lines = [line.strip() for line in concern_body.splitlines() if line.strip() and line.strip() != "doc"]
        assert lines[0] == "subject;", frames[0]

    holders = {
        "eeNetworkTimingContextConcern": (
            "OperationalContextConcern",
            [
                ("systemArchitect", "SystemArchitect"),
                ("systemsEngineer", "SystemsEngineer"),
                ("reviewer", "OpenSourceReviewer"),
            ],
        ),
        "eeNetworkTimingStoryConcern": (
            "OperationalStoryConcern",
            [
                ("systemsEngineer", "SystemsEngineer"),
                ("verificationEngineer", "VerificationEngineer"),
                ("reviewer", "OpenSourceReviewer"),
            ],
        ),
    }
    for concern, (ctype, expected_holders) in holders.items():
        body = braced_body(code, f"concern {concern} : {ctype}")
        assert re.findall(r"\bstakeholder\s+(\w+)\s*:\s*(\w+)\s*;", body) == expected_holders, concern
        assert _doc(raw, f"concern {concern} : {ctype}") == CONCERN_DOCS[concern][1], concern


def test_dependencies_and_comments_trace_to_phase_zero() -> None:
    raw = _raw()
    code = _code()
    deps = re.findall(r"\bdependency\s+(\w+)\s+from\s+([\w:]+)\s+to\s+([\w:]+)\s*;", code)
    assert {(name, client, supplier) for name, client, supplier in deps} == {
        ("timedNetworkStoryAnswersProblem", STORY, f"{FRAMING_PACKAGE}::eeNetworkTimingProblem"),
        ("timedCommandSourceOnINC001Baseline", f"{CONTEXT}::commandSource", f"{FRAMING_PACKAGE}::asmEETimingBuildsOnINC001Baseline"),
        ("timedScorePathOnINC001Baseline", f"{CONTEXT}::scorePath", f"{FRAMING_PACKAGE}::asmEETimingBuildsOnINC001Baseline"),
        ("backgroundSourceOnShapingGap", "VehicleDomainBackgroundTrafficSource", f"{FRAMING_PACKAGE}::gapEETimingShapingMechanismOpen"),
        ("nonActuationDestinationOnShapingGap", "NonActuationTrafficDestination", f"{FRAMING_PACKAGE}::gapEETimingShapingMechanismOpen"),
        ("competingTrafficItemOnShapingGap", "CompetingBackgroundTraffic", f"{FRAMING_PACKAGE}::gapEETimingShapingMechanismOpen"),
        ("timedStoryOnBudgetsGap", STORY, f"{FRAMING_PACKAGE}::gapEETimingBudgetsNotSet"),
        ("timedStoryOnClockSyncGap", STORY, f"{FRAMING_PACKAGE}::gapEETimingClockSyncModelOpen"),
    }
    assert len(deps) == 8
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    for _, _, supplier in deps:
        name = supplier.split("::")[-1]
        assert re.search(rf"\b(?:requirement|part)\s+{name}\s*:", framing), f"{name} is not a phase 0 record"

    abouts = re.findall(r"\bcomment\s+(\w+)\s+about\s+([\w:]+)", raw)
    assert abouts == [
        ("timedBoundaryNoFeedbackComment", f"{FRAMING_PACKAGE}::eeTimingSensorFeedbackOutOfScope"),
        ("timedBackgroundPlatformComment", f"{FRAMING_PACKAGE}::gapEETimingShapingMechanismOpen"),
    ]
    for _, target in abouts:
        tname = target.split("::")[-1]
        assert re.search(rf"\b(?:requirement|part)\s+{tname}\s*:", framing), f"{tname} is not a phase 0 record"

    no_fb = _flat(re.sub(
        r"(?m)^\s*\*\s?", "",
        re.search(r"comment timedBoundaryNoFeedbackComment about [\w:]+\s*/\*(.*?)\*/", raw, re.S).group(1),
    ))
    assert "no upstream flow from the subject vehicle or the non-actuation destination" in no_fb
    assert "reopen this operational context." in no_fb

    bg_plat = _flat(re.sub(
        r"(?m)^\s*\*\s?", "",
        re.search(r"comment timedBackgroundPlatformComment about [\w:]+\s*/\*(.*?)\*/", raw, re.S).group(1),
    ))
    assert "System 1 operational roles with no concrete platform allocation." in bg_plat
    assert "Phases 6 to 8 decide concrete shaping disciplines" in bg_plat


def test_phase_two_keeps_abstraction_hygiene_nonclaims_and_unique_declarations() -> None:
    raw = _raw()
    code = _code()
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []
    assert not re.search(r"\b(?:verify|satisfy)\s+\w+", code)
    assert not re.search(
        r"\bDE4SDV_DriverAssistance(?:NeedsRequirements|FunctionalArchitecture|LogicalArchitecture|"
        r"PhysicalSoftwareRealization|VerificationEvidence)\b",
        code,
    ), "phase 2 reads no later phase of INC-DRIVING-002"

    for label, text in ((MODEL.name, raw), ("the guide's Phase 2 section", _guide_section())):
        assert not PAST_BEHAVIOR.findall(text), f"{label} reports past behavior: {PAST_BEHAVIOR.findall(text)}"
        assert not APPROVAL.findall(text), f"{label} makes approval claim: {APPROVAL.findall(text)}"
        assert not DATED.findall(text), f"{label} contains dated word: {DATED.findall(text)}"
        flattened = _flat(re.sub(r"(?m)^\s*\*\s?", " ", text))
        for sentence in re.split(r"(?<=[.;:])\s+", flattened):
            bare = re.sub(IDENTITY, "", sentence)
            assert not FORM_OR_PROTOCOL.search(bare), f"{label} leaks phase 5/8 field, number or protocol: {sentence}"
            without_nonclaim = sentence
            for allowed in NONCLAIM_SENTENCES:
                without_nonclaim = without_nonclaim.replace(allowed, "")
            assert not CLAIM.search(without_nonclaim), f"{label} makes timing, latency/jitter or safety claim: {sentence}"

    kinds = r"(?:part def|part|item def|action def|action|use case def|use case|concern|view|dependency)"
    declared = set(re.findall(rf"(?m)^  {kinds}\s+(?:<'[^']*'>\s*)?(\w+)", code))
    assert len(declared) >= 21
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
    assert "../../textual-notation-of-model/packages/features/ee/ee_network_timing_operational_context.sysml" in guide
    assert guide.index("## Concerns (Phase 1)") < guide.index("## Operational context and story (Phase 2)") \
        < guide.index("## What the framing already records as open")
    flat = _guide_section()
    for phrase in (
        "Phase 2 draws the boundary that Phase 0 states and does not move it.",
        "`DrivingCommandSource`",
        "`SCORECommandAndWarningPath`",
        "`VehicleDomainBackgroundTrafficSource`",
        "`NonActuationTrafficDestination`",
        "`SubjectVehicle`",
        "`SC-EE-008`",
        "`SC-EE-009`",
        "`SC-EE-010`",
        "`SC-EE-011`",
        "`SC-EE-012`",
        "`eeNetworkTimingContextConcern`",
        "`eeNetworkTimingStoryConcern`",
        "`eeTimedVehicleCommandConcern`",
        "`eeNetworkTimingVerificationEnvironment`",
        "No hardware timing, safety, freedom-from-interference, compliance or product-line admission claim is made.",
    ):
        assert phrase in flat, phrase

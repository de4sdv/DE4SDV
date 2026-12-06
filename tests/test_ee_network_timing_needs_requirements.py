"""Content pins for the E/E vehicle-network timing stakeholder needs (INC-EE-002, Phase 4).

Each need is held by the parties the timed zonal vehicle network serves, leads
its source with the Phase 1 concern it derives from, and has one planned
stakeholder review on the Phase 2 use cases it covers. The five reviewer-question
concerns stay on the reviews and in their parent needs' sources and rationales.
These tests read SysML and Markdown text; semantic validation belongs to licensed
Syside.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from sysml_shapes import braced_body, charter_package_files, strip_comments

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402
from test_ee_network_timing_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
EE = ROOT / "textual-notation-of-model/packages/features/ee"
FRAMING = EE / "ee_network_timing_framing.sysml"
CONTEXT = EE / "ee_network_timing_operational_context.sysml"
MODEL = EE / "ee_network_timing_needs_requirements.sysml"
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"

PACKAGE = "DE4SDV_EENetworkTimingNeedsRequirements"
FRAMING_PACKAGE = "DE4SDV_EENetworkTimingFraming"
CONTEXT_PACKAGE = "DE4SDV_EENetworkTimingOperationalContext"
CLASSIFICATION_PACKAGE = "DE4SDV_EENetworkTimingCapabilityClassification"
SYSTEM_OF_INTEREST = f"{FRAMING_PACKAGE}::eeTimedVehicleNetworkSystem"
INCREMENT = "INC-EE-002"
GUIDE_MODEL_LINK = "../../textual-notation-of-model/packages/features/ee/ee_network_timing_needs_requirements.sysml"

#: need -> (short name, the roles that hold it, the Phase 1 concern that leads its source)
NEEDS = {
    "needBoundedCommandCarriageUnderCompetingLoad": (
        "NEED-EE-004",
        {"VehicleOccupant", "RoadUser"},
        "eeTimedVehicleCommandConcern",
    ),
    "needValidCommandAppliedUnderNodeClockOffset": (
        "NEED-EE-005",
        {"VehicleOccupant", "RoadUser"},
        "eeTimedVehicleCommandConcern",
    ),
    "needNoInvalidOrExpiredCommandAppliedUnderLoad": (
        "NEED-EE-006",
        {"VehicleOccupant", "RoadUser"},
        "eeTimedVehicleCommandConcern",
    ),
    "needRunsIdentifyTimedNetworkConfiguration": (
        "NEED-EE-007",
        {"VerificationEngineer", "ProductLineEngineer"},
        "eeTimingVerdictConcern",
    ),
}

#: need -> (short name of its planned review, Phase 2 use cases the review depends on)
VALIDATION = {
    "needBoundedCommandCarriageUnderCompetingLoad": (
        "SC-EE-013",
        (
            "carryCommandOnZoneRouteUnderShapedLoad",
            "carryCommandOnDirectLinkUnderBackboneLoad",
            "carryCommandUnderUnshapedCompetingLoad",
        ),
    ),
    "needValidCommandAppliedUnderNodeClockOffset": (
        "SC-EE-014",
        ("carryCommandUnderNodeClockOffset",),
    ),
    "needNoInvalidOrExpiredCommandAppliedUnderLoad": (
        "SC-EE-015",
        (
            "carryCommandUnderUnshapedCompetingLoad",
            "carryCommandUnderNodeClockOffset",
            "respondToFaultOrUntimelyCommandUnderLoad",
        ),
    ),
    "needRunsIdentifyTimedNetworkConfiguration": (
        "SC-EE-016",
        (
            "carryCommandOnZoneRouteUnderShapedLoad",
            "carryCommandOnDirectLinkUnderBackboneLoad",
            "carryCommandUnderUnshapedCompetingLoad",
            "carryCommandUnderNodeClockOffset",
            "respondToFaultOrUntimelyCommandUnderLoad",
        ),
    ),
}

#: Phase 2 use case -> its scenario identity
SCENARIOS = {
    "carryCommandOnZoneRouteUnderShapedLoad": "SC-EE-008",
    "carryCommandOnDirectLinkUnderBackboneLoad": "SC-EE-009",
    "carryCommandUnderUnshapedCompetingLoad": "SC-EE-010",
    "carryCommandUnderNodeClockOffset": "SC-EE-011",
    "respondToFaultOrUntimelyCommandUnderLoad": "SC-EE-012",
}

#: Five reviewer-question concerns: their roles check the answer rather than use it, so they lead no need;
#: a need's source names them and its planned review asks their question, carried out by their roles.
REVIEWED_CONCERNS = {
    "eeCompetingLoadExchangeConcern": (
        "needBoundedCommandCarriageUnderCompetingLoad",
        "Can systems engineers and safety experts tell",
        "which external vehicle-domain applications exchange competing background traffic across the system "
        "boundary alongside the driving command? Can they tell which conceptual bulk-burst and steady "
        "background traffic flows enter the timed vehicle network? Can they tell which flows leave toward their "
        "non-actuation destination separately from the actuation output to the vehicle?",
    ),
    "eeTrafficShapingPathConcern": (
        "needBoundedCommandCarriageUnderCompetingLoad",
        "Can system architects and systems engineers tell",
        "which internal physical roles exchange the driving command alongside competing background flows? The "
        "driving command enters across the Eclipse S-CORE boundary interface. It goes onto the zone-controller "
        "route across the shared Ethernet backbone or over the direct CAN FD link. That direct link bypasses "
        "the backbone and zone controllers under concurrent backbone load. Competing background flows enter "
        "across the competing-load boundary interface and leave across the non-actuation boundary interface via "
        "the Ethernet backbone and non-actuation zone. Can they tell where Ethernet traffic shaping and "
        "priority separation govern backbone and node egress queuing? Can they tell whether they keep actuation "
        "routes isolated from competing traffic and the non-actuation zone free of actuation commands?",
    ),
    "eeTimedTopologyStructureConcern": (
        "needBoundedCommandCarriageUnderCompetingLoad",
        "Can system architects and product-line engineers tell",
        "which physical and software elements extend the reused INC-EE-001 four-node zonal vehicle-network "
        "topology? Those extensions provide Ethernet traffic shaping, priority queuing and node clock "
        "synchronization. Can they tell in which internal role each element is used? Can they also tell whether "
        "reference vehicle-network admission stays open beyond this increment "
        "(gapEETimingReferenceAdmissionOpen)?",
    ),
    "eeClockSyncAllocationConcern": (
        "needValidCommandAppliedUnderNodeClockOffset",
        "Can system architects and systems engineers tell",
        "which physical and software element roles across the four compute nodes realize the conceptual roles? "
        "Those conceptual roles are node clock-synchronization and clock-offset-handling roles "
        "(gapEETimingClockSyncModelOpen). Those four compute nodes are the central computer network side, two "
        "zone controllers on the Ethernet backbone, and the actuation ECU on CAN FD. Can they also tell whether "
        "System 1 synchronization roles stay distinct from System 2 software testbed clock controls "
        "(asmEETimingSoftwareTestbedBounds)?",
    ),
    "eeTimingClockBehaviorConcern": (
        "needNoInvalidOrExpiredCommandAppliedUnderLoad",
        "Can safety experts and systems engineers follow",
        "the temporal ordering and sequence from driving-command issue through transit under competing load? "
        "That sequence continues to arrival check and actuation response, independent of the elements and "
        "protocols that realize synchronization. It includes the effect of clock offset and drift on command "
        "age validity, end-to-end delay and variation bounds. It also includes preservation of the "
        "command-detection and stop-response behavior of INC-EE-001.",
    ),
}

#: stakeholder definition -> plural words used in reviews and guide
ROLE_WORDS = {
    "SafetyExpert": "safety experts",
    "ProductLineEngineer": "product-line engineers",
    "SystemsEngineer": "systems engineers",
    "SystemArchitect": "system architects",
    "VerificationEngineer": "verification engineers",
    "VehicleOccupant": "vehicle occupants",
    "RoadUser": "road users",
}
ALL_ROLE_WORDS = (*ROLE_WORDS.values(), "compliance engineers", "software developers", "maintainers", "open-source reviewers")
ROLE_WORDS_RE = re.compile(r"(?i)\b(?:" + "|".join(re.escape(w) for w in ALL_ROLE_WORDS) + r")\b")

#: plan -> exact roles carrying out the planned review
REVIEWERS = {
    "SC-EE-013": {"systems engineers", "verification engineers", "safety experts", "system architects", "product-line engineers"},
    "SC-EE-014": {"verification engineers", "systems engineers", "system architects"},
    "SC-EE-015": {"verification engineers", "safety experts", "systems engineers"},
    "SC-EE-016": {"verification engineers", "product-line engineers"},
}
NOT_CHECKERS = {"vehicle occupants", "road users"}

#: every non-boundary Phase 1 concern of INC-EE-002
PHASE1_CONCERNS = {
    "eeTimedVehicleCommandConcern",
    "eeCompetingLoadExchangeConcern",
    "eeTimingClockBehaviorConcern",
    "eeTimedTopologyStructureConcern",
    "eeTrafficShapingPathConcern",
    "eeClockSyncAllocationConcern",
    "eeTimingVerdictConcern",
}

#: wording the charter excludes from needs and non-exempt model sentences
EXCLUDED = re.compile(
    r"(?i)\b(?:certif\w*|homologat\w*|complian\w*|complies|approv\w*|type.approv\w*|admi(?:t|ss)\w*|"
    r"on-road|member products?|UNECE|R152|passe[sd]|fail(?:s|ed))\b"
)
ANTI_CHEATING = re.compile(r"(?i)\b(?:autopilot|replay\w*|overlay\w*|recording|recorded|acts? instead|stands? in)\b")
NUMBER_WITH_UNIT = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:ms|us|ns|s|m|km/h|m/s|m/s2|m/s²|g|Hz|Mbps|Gbps|%|px|mm|°|bytes?)(?![\w/])")
ALLOWED_DIGITS = re.compile(
    r"\b(?:[Pp]hases? \d+(?: to \d+)?|System [12]|[A-Z]+-[A-Z]+-\d{3}|BL-EE-001-P11|"
    r"asmEETimingBuildsOnINC001Baseline|ADR \d{4}|\d{4}-\d{2}-\d{2})\b"
)
NUMBER_WORDS = re.compile(
    r"(?i)\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|half)\s+(?:a\s+)?"
    r"(?:seconds?|milliseconds?|microseconds?|metres?|meters?|kilometres?|kilometers?|km/h|bytes?)\b"
)
ROUTE_COUNT = re.compile(r"(?i)\b(?:two|both)\b")
CLAUSE_NUMBER = re.compile(r"(?i)\b(?:annex|paragraph|clause|appendix|section)\s+\d|§\s*\d|\b\d+(?:\.\d+){2,}\b")
SAFETY_CLAIM = re.compile(r"(?i)(?<!no )\bsaf(?:e|ety|ely)\b")
TIMING_CLAIM = re.compile(r"(?i)(?<!no )\b(?:timing|latency|jitter|in time|real[- ]time|deadline)\b")
FFI_CLAIM = re.compile(r"(?i)(?<!no claim of )(?<!no )\bfreedom[- ]from[- ]interference\b")
COMMAND_FIELD = re.compile(r"(?i)\b(?:sequence counts?|check values?|issue times?|frames?|CRC\w*|payload\w*)\b")
OUTSIDE = re.compile(r"(?i)\b(?:sensor\w*|camera\w*|AEBS|hand-off|speed|CARLA|SecOC|MACsec|OTA|diagnostic\w*)\b")
ROUTE_HARDWARE = re.compile(
    r"(?i)\b(?:Ethernet|backbone|zone controllers?|direct link|802\.1Qbv|802\.1Qav|802\.1AS|"
    r"IEEE 1722|ACF_CAN|taprio|cbs|mqprio|netem|linuxptp|ptp4l|phc2sys|strict[- ]priority|"
    r"credit[- ]based|time[- ]aware|SO_TIMESTAMPING|vxedge|veth|vxcan|podman|docker|PREEMPT_RT)\b"
)
ROUTE_HARDWARE_CS = re.compile(r"\b(?:CAN|Qbv|Qav|1AS|gPTP|PTP|TSN|VLAN|OVS|NIC|PHY|MCU|RTOS)\b")
#: GtWR R7 vague-word guard matching statement_sweep.py DEFAULT_WORDS
VAGUE_STATEMENT_WORDS = re.compile(
    r"(?i)\b(?:imminent\w*|defined (?:\w+ )?conditions?|appropriate\w*|adequate\w*|sufficient\w*|timely|"
    r"promptly|quickly|as soon as possible|if necessary|where possible|reasonabl\w+|relevant|"
    r"significant\w*|uncontrolled|minimi[sz]e\w*|maximi[sz]e\w*|robust\w*|reliabl\w+|safe(?:ly)?|"
    r"normal\w*|acceptabl\w+|in time|risk)\b"
)

HEADER_TITLE = "DE4SDV E/E vehicle-network timing stakeholder needs and requirements."
HEADER_INTRO = (
    "INC-EE-002, phase 4: the stakeholder needs of the timed zonal vehicle network, the system of interest "
    "the charter declares. Each need is held by the parties the timed vehicle network serves and leads its "
    "source with the phase 1 concern it derives from. Each has one planned stakeholder review on the "
    "scenarios of phase 2 it covers, carried out by the roles that check the answer. Five concerns are "
    "reviewer questions: a need's source names them and its review checks them."
)
HEADER_COUNT = "Five concerns are reviewer questions: a need's source names them and its review checks them."
HEADER_REASONS = (
    "Each of these five concerns asks to see the answer that the view of a later phase gives, and the "
    "timed vehicle network gives its roles nothing that they use in their own work: "
    "eeCompetingLoadExchangeConcern, held by systems engineers and safety experts, "
    "eeTrafficShapingPathConcern, held by system architects and systems engineers, and "
    "eeTimedTopologyStructureConcern, held by system architects and product-line engineers, ask about "
    "the competing background flows across the boundary, the internal traffic-shaping path and the "
    "extended zonal topology, and NEED-EE-004 names them; eeClockSyncAllocationConcern, held by system "
    "architects and systems engineers, asks which elements across the four compute nodes realize node "
    "clock synchronization separately from System 2 controls, and NEED-EE-005 names it; "
    "eeTimingClockBehaviorConcern, held by safety experts and systems engineers, asks about the temporal "
    "sequence from command issue through transit under competing load and clock offset to arrival check, "
    "actuation and stop response, and NEED-EE-006 names it. The stakeholder needs of INC-DRIVING-002, "
    "INC-EE-001 and INC-HMI-001 keep such concerns as reviewer questions in the same way."
)
HEADER_NON_CLAIM = (
    "No hardware timing, safety, freedom-from-interference, compliance or product-line admission claim "
    "is made, and no member product is claimed."
)
HEADER_PARAGRAPHS = (HEADER_TITLE, HEADER_INTRO, HEADER_REASONS, HEADER_NON_CLAIM)

NEEDS_CONCERN_DOC = (
    "Systems engineers and product-line engineers need the stakeholder needs of the timed zonal vehicle "
    "network, with their statements, sources and planned stakeholder reviews. They use this information to "
    "judge whether the needs cover the concerns of phase 1."
)

#: Exact model sentences permitted to name non-claim words ("timing", "safety", "admission", "compliance")
#: by equality, never by loose phrase exemption.
ALLOWED_CLAIM_SENTENCES = frozenset({
    HEADER_TITLE,
    HEADER_NON_CLAIM,
    "Can they also tell whether reference vehicle-network admission stays open beyond this increment "
    "(gapEETimingReferenceAdmissionOpen)?",
})

STATEMENTS = {
    "needBoundedCommandCarriageUnderCompetingLoad": (
        "Vehicle occupants and road users need the timed vehicle network to carry each driving command "
        "that the central computer gives to the actuation ECU on each route of the command within bounded "
        "end-to-end delay and variation while competing background traffic shares the network, so that the "
        "actuation ECU applies that command to the vehicle."
    ),
    "needValidCommandAppliedUnderNodeClockOffset": (
        "Vehicle occupants and road users need the timed vehicle network to apply to the vehicle each "
        "valid driving command that the central computer gives on each route of the command under bounded "
        "node clock offset and drift while competing background traffic shares the network."
    ),
    "needNoInvalidOrExpiredCommandAppliedUnderLoad": (
        "Vehicle occupants and road users need the timed vehicle network to apply to the vehicle no "
        "driving command that a fault of the network, competing background traffic or node clock offset "
        "beyond its bound has made invalid or older than its age bound, on each route of the command."
    ),
    "needRunsIdentifyTimedNetworkConfiguration": (
        "Verification engineers and product-line engineers need each run of the timed vehicle network to "
        "identify the route that carried the driving command and the topology, traffic-shaping "
        "configuration, clock configuration and revision of the network that ran, so that each verdict is "
        "bound to what ran."
    ),
}

SOURCES = {
    "needBoundedCommandCarriageUnderCompetingLoad": (
        "INC-EE-002 eeTimedVehicleCommandConcern, eeCompetingLoadExchangeConcern, "
        "eeTrafficShapingPathConcern, eeTimedTopologyStructureConcern, scope items "
        "eeTimingTopologyReuseInScope, eeTimingCompetingLoadInScope and eeTimingTrafficShapingInScope, "
        "assumptions asmEETimingBuildsOnINC001Baseline and asmEETimingControlledLoadComparison, gaps "
        "gapEETimingBudgetsNotSet, gapEETimingShapingMechanismOpen, gapEETimingClockSyncModelOpen and "
        "gapEETimingReferenceAdmissionOpen, scenarios SC-EE-008, SC-EE-009 and SC-EE-010"
    ),
    "needValidCommandAppliedUnderNodeClockOffset": (
        "INC-EE-002 eeTimedVehicleCommandConcern, eeClockSyncAllocationConcern, scope items "
        "eeTimingClockSyncInScope and eeTimingCompetingLoadInScope, assumption "
        "asmEETimingSoftwareTestbedBounds, gaps gapEETimingBudgetsNotSet and "
        "gapEETimingClockSyncModelOpen, scenario SC-EE-011"
    ),
    "needNoInvalidOrExpiredCommandAppliedUnderLoad": (
        "INC-EE-002 eeTimedVehicleCommandConcern, eeTimingClockBehaviorConcern, scope items "
        "eeTimingCompetingLoadInScope, eeTimingClockSyncInScope and eeTimingVerdictEvidenceInScope, "
        "assumption asmEETimingBuildsOnINC001Baseline, gaps gapEETimingBudgetsNotSet and "
        "gapEETimingClockSyncModelOpen, scenarios SC-EE-010, SC-EE-011 and SC-EE-012"
    ),
    "needRunsIdentifyTimedNetworkConfiguration": (
        "INC-EE-002 eeTimingVerdictConcern, scope items eeTimingVerdictEvidenceInScope, "
        "eeTimingTopologyReuseInScope and eeTimingTrafficShapingInScope, assumptions "
        "asmEETimingSoftwareTestbedBounds and asmEETimingControlledLoadComparison, gaps "
        "gapEETimingTestbedOrchestrationOpen, gapEETimingHostJitterAndPreemptRt and "
        "gapEETimingReferenceAdmissionOpen, scenarios SC-EE-008 to SC-EE-012"
    ),
}

RATIONALES = {
    "needBoundedCommandCarriageUnderCompetingLoad": (
        "Keeping end-to-end delay and variation bounded on each route of the reused INC-EE-001 topology "
        "(asmEETimingBuildsOnINC001Baseline) lets the actuation ECU receive and apply each driving command "
        "while competing background traffic shares the network; paired unshaped and shaped competing-load "
        "comparison belongs to the increment's verification framing (asmEETimingControlledLoadComparison). "
        "The form of the driving command comes from the INC-DRIVING-002 baseline as reused in INC-EE-001; "
        "concrete delay and variation limits wait for Phase 5 (gapEETimingBudgetsNotSet), and the "
        "traffic-shaping discipline, background traffic classes and node clock-synchronization mechanism "
        "wait for Phases 6 to 8 (gapEETimingShapingMechanismOpen, gapEETimingClockSyncModelOpen). The need "
        "states what vehicle occupants and road users expect, not how well the network meets it, and "
        "carries no timing claim for hardware, no safety claim and no claim of freedom from interference; "
        "reference vehicle-network scope status stays open beyond this increment "
        "(gapEETimingReferenceAdmissionOpen). Phase 5 derives its requirements and their limits. Phase 5 "
        "also derives from this need the requirements on competing background traffic exchanges across the "
        "boundary, on the internal traffic-shaping and priority-separation path and on the elements "
        "extending the reused topology: its source names their concerns, and SC-EE-013 asks their "
        "questions."
    ),
    "needValidCommandAppliedUnderNodeClockOffset": (
        "NEED-EE-004 asks for bounded end-to-end delay and variation under competing background traffic; "
        "this need adds that bounded clock offset and drift across the compute nodes do not prevent the "
        "actuation ECU from applying valid driving commands on each route. Concrete clock-offset limits "
        "and time-domain bindings wait for Phase 5 (gapEETimingBudgetsNotSet), and the System 1 node "
        "clock-synchronization mechanism waits for Phases 6 to 8 (gapEETimingClockSyncModelOpen), kept "
        "distinct from System 2 software testbed clock controls (asmEETimingSoftwareTestbedBounds). The "
        "need states what vehicle occupants and road users expect, not how synchronization is realized, "
        "and carries no timing claim for hardware, no safety claim and no claim of freedom from "
        "interference. Phase 5 derives its requirements and their limits. Phase 5 also derives from this "
        "need the requirements on allocating System 1 node clock-synchronization and clock-offset-handling "
        "roles across the compute nodes separately from System 2 controls: its source names "
        "eeClockSyncAllocationConcern, and SC-EE-014 asks its question."
    ),
    "needNoInvalidOrExpiredCommandAppliedUnderLoad": (
        "A driving command that a network fault, competing background traffic, link loss or node clock "
        "offset beyond its bound makes invalid or older than its age bound no longer stands for what the "
        "central computer gave, so the vehicle is not to act on it. This preserves the command-detection, "
        "invalid-command rejection and stop-response behavior of INC-EE-001 (REQ-EE-007 to REQ-EE-009, "
        "after REQ-MW-006, REQ-DRIVING-028 of INC-DRIVING-001 and REQ-DRIVING-039 of INC-DRIVING-002; "
        "asmEETimingBuildsOnINC001Baseline) under competing background traffic and node clock offset. "
        "NEED-EE-005 asks that valid commands stay applied within bounded clock offset and drift; this "
        "need adds that no command made invalid or older than its age bound by a network fault, competing "
        "background traffic or node clock offset beyond its bound is applied. Concrete age, clock-offset "
        "and delay limits wait for Phase 5 (gapEETimingBudgetsNotSet), and the node clock-synchronization "
        "mechanism waits for Phases 6 to 8 (gapEETimingClockSyncModelOpen). The need carries no timing "
        "claim for hardware, no safety claim and no claim of freedom from interference. Phase 5 derives "
        "its requirements and their limits, including the stop response when no valid command reaches "
        "actuation within its bound. Phase 5 also derives from this need the requirements on the temporal "
        "ordering and sequence from command issue through transit under competing load and clock offset to "
        "arrival check, actuation and stop response: its source names eeTimingClockBehaviorConcern, and "
        "SC-EE-015 asks its question."
    ),
    "needRunsIdentifyTimedNetworkConfiguration": (
        "The lifecycle decision rests on a measured pass or fail verdict for each requirement on each "
        "route under paired unshaped and shaped competing load and clock-offset conditions "
        "(asmEETimingControlledLoadComparison), and a verdict holds only for the route, topology, "
        "traffic-shaping configuration, clock configuration and revision that ran. The driving-command "
        "stream, competing background load profile, host kernel timestamp probes, testbed orchestration "
        "(gapEETimingTestbedOrchestrationOpen), host scheduling-noise separation "
        "(gapEETimingHostJitterAndPreemptRt) and evaluators belong to System 2 and are bound there "
        "(asmEETimingSoftwareTestbedBounds), so this need covers only what the timed vehicle network "
        "itself runs. Every verdict holds for the software testbed on its host kernel only and is no "
        "timing claim for hardware, no safety claim and no claim of freedom from interference; reference "
        "vehicle-network scope status stays open beyond this increment "
        "(gapEETimingReferenceAdmissionOpen). Phase 5 derives its requirements."
    ),
}

PLAN_DOCS = {
    "SC-EE-013": (
        "For NEED-EE-004, a planned stakeholder review. This review runs across SC-EE-008, SC-EE-009 and "
        "SC-EE-010. Those cover the zone-controller route under shaped competing load, the direct link under "
        "concurrent backbone load and the zone-controller route under unshaped competing load. On each route, "
        "can systems engineers and verification engineers confirm whether the actuation ECU applies the driving "
        "command that the central computer gave? Can they confirm whether it does so within bounded end-to-end "
        "delay and variation while competing background traffic shares the network? Can systems engineers and "
        "safety experts tell which external vehicle-domain applications exchange competing background traffic "
        "across the system boundary alongside the driving command? Can they tell which conceptual bulk-burst "
        "and steady background traffic flows enter the timed vehicle network? Can they tell which flows leave "
        "toward their non-actuation destination separately from the actuation output to the vehicle? Can system "
        "architects and systems engineers tell which internal physical roles exchange the driving command "
        "alongside competing background flows? The driving command enters across the Eclipse S-CORE boundary "
        "interface. It goes onto the zone-controller route across the shared Ethernet backbone or over the "
        "direct CAN FD link. That direct link bypasses the backbone and zone controllers under concurrent "
        "backbone load. Competing background flows enter across the competing-load boundary interface and leave "
        "across the non-actuation boundary interface via the Ethernet backbone and non-actuation zone. Can they "
        "tell where Ethernet traffic shaping and priority separation govern backbone and node egress queuing? "
        "Can they tell whether they keep actuation routes isolated from competing traffic and the non-actuation "
        "zone free of actuation commands? Can system architects and product-line engineers tell which physical "
        "and software elements extend the reused INC-EE-001 four-node zonal vehicle-network topology? Those "
        "extensions provide Ethernet traffic shaping, priority queuing and node clock synchronization. Can they "
        "tell in which internal role each element is used? Can they also tell whether reference vehicle-network "
        "admission stays open beyond this increment (gapEETimingReferenceAdmissionOpen)?"
    ),
    "SC-EE-014": (
        "For NEED-EE-005, a planned stakeholder review. This review runs during node clock synchronization, "
        "clock offset and drift under competing background traffic on either route (SC-EE-011). When node clock "
        "offset and drift remain within their bound, can verification engineers and systems engineers confirm "
        "the actuation ECU's response? Specifically, can they confirm whether it applies each valid driving "
        "command that the central computer gave? Can system architects and systems engineers tell which "
        "physical and software element roles across the four compute nodes realize the conceptual roles? Those "
        "conceptual roles are node clock-synchronization and clock-offset-handling roles "
        "(gapEETimingClockSyncModelOpen). Those four compute nodes are the central computer network side, two "
        "zone controllers on the Ethernet backbone, and the actuation ECU on CAN FD. Can they also tell whether "
        "System 1 synchronization roles stay distinct from System 2 software testbed clock controls "
        "(asmEETimingSoftwareTestbedBounds)?"
    ),
    "SC-EE-015": (
        "For NEED-EE-006, a planned stakeholder review. This review runs across SC-EE-010, SC-EE-011 and "
        "SC-EE-012. Those cover unshaped competing load on the zone-controller route and node clock offset "
        "beyond tolerance. They also cover a command fault, untimely command or link loss under competing "
        "background traffic. Can verification engineers and safety experts confirm whether the actuation ECU "
        "applied any driving command made invalid or older than its age bound? When no valid command reached "
        "actuation within its bound, can they confirm whether the stop response followed, and when? Can safety "
        "experts and systems engineers follow the temporal ordering and sequence from driving-command issue "
        "through transit under competing load? That sequence continues to arrival check and actuation response, "
        "independent of the elements and protocols that realize synchronization. It includes the effect of "
        "clock offset and drift on command age validity, end-to-end delay and variation bounds. It also includes "
        "preservation of the command-detection and stop-response behavior of INC-EE-001."
    ),
    "SC-EE-016": (
        "For NEED-EE-007, a planned stakeholder review. This review runs across SC-EE-008 to SC-EE-012. Those "
        "cover shaped competing load on the zone-controller route, concurrent backbone load on the direct link "
        "and unshaped competing load. They also cover node clock offset or drift, and command faults or link "
        "loss under load. From each run, can verification engineers and product-line engineers tell which route "
        "carried the driving command? Can they tell which topology, traffic-shaping configuration, clock "
        "configuration and revision of the timed vehicle network ran? Can they also tell whether each paired "
        "unshaped and shaped verdict is bound to them? That binding sits alongside the System 2 load profile, "
        "testbed orchestration and host kernel."
    ),
}

GUIDE_STATUS = '**Status: Phases 0 to 10 (framing through variability configuration and Phase 10 verification and evidence, slices 10a and 10b), proposal.** Bounded software-virtual verification evidence for `EE-CONFIG-002` is retained from campaign `ee-timed-c2-20261206` at commit `eb23f669` (`EVID-EE-020` to `EVID-EE-045`, 13/13 pass under independent V&V audit). No operational validation, hardware timing claim, safety claim, compliance claim or product-line admission exists in this slice.'
GUIDE_FRAME_BULLET = (
    f"[SysML stakeholder needs and requirements]({GUIDE_MODEL_LINK}): Phase 4 stakeholder needs "
    "(`NEED-EE-004` to `NEED-EE-007`) and planned stakeholder reviews (`SC-EE-013` to `SC-EE-016`). It "
    "also holds Phase 5 requirements (`REQ-EE-011` to `REQ-EE-023`), derivations and table views."
)
GUIDE_NEXT_PHASE7 = 'Phase 10 (slices 10a and 10b) sits in `DE4SDV_EENetworkTimingVerificationEvidence` with `VC-EE-011` to `VC-EE-023` and `EVID-EE-020` to `EVID-EE-045`. Those 26 records come from campaign `ee-timed-c2-20261206` at commit `eb23f669`, and `REQ-EE-011` to `REQ-EE-023` carry `VVStatus::Completed`. The next model obligation is **Phase 11**: the baseline decision, gap dispositions and lifecycle admission judgment (`incrementHasBaselineDecision`, `baselineDecisionStatesDisposition` and `openGapStatesDisposition`).'

GUIDE_BULLETS = {
    "NEED-EE-004": (
        "the timed vehicle network carries each driving command of the central computer to the actuation "
        "ECU on each route. It keeps end-to-end delay and variation bounded while competing background "
        "traffic shares the network. Vehicle occupants and road users. Reviewed by `SC-EE-013` on "
        "`SC-EE-008`, `SC-EE-009` and `SC-EE-010`."
    ),
    "NEED-EE-005": (
        "the timed vehicle network applies each valid driving command to the vehicle on each route. That "
        "holds under bounded node clock offset and drift while competing background traffic shares the "
        "network. Vehicle occupants and road users. Reviewed by `SC-EE-014` on `SC-EE-011`."
    ),
    "NEED-EE-006": (
        "on each route, the timed vehicle network applies to the vehicle no driving command made invalid "
        "or older than its age bound. That covers commands affected by a fault of the network, competing "
        "background traffic or node clock offset beyond its bound. Vehicle occupants and road users. "
        "Reviewed by `SC-EE-015` on `SC-EE-010`, `SC-EE-011` and `SC-EE-012`. That review also asks "
        "whether the stop response followed when no valid command reached actuation within its bound, and "
        "when."
    ),
    "NEED-EE-007": (
        "each run identifies the route that carried the driving command. It also identifies the topology, "
        "traffic-shaping configuration, clock configuration and revision of the timed vehicle network that "
        "ran. Verification engineers and product-line engineers, who use the run identity in their own "
        "work. Reviewed by `SC-EE-016` on all five scenarios (`SC-EE-008` to `SC-EE-012`)."
    ),
}

GUIDE_PARAGRAPHS = (
    f"The [stakeholder needs]({GUIDE_MODEL_LINK}) say what the parties of the Phase 1 concerns expect of "
    "the timed zonal vehicle network. Each need is held by the parties it serves and leads its source with "
    "the concern it comes from. Each has one planned stakeholder review on the Phase 2 scenarios it "
    "covers, carried out by the roles that check the answer.",
    "Five concerns get no need of their own. Three cover competing background flows across the boundary, "
    "the internal traffic-shaping path, and the extended zonal topology. The fourth covers node "
    "clock-synchronization allocation across the four compute nodes. The fifth covers the temporal "
    "sequence from command issue through transit under competing load and clock offset to actuation and "
    "stop response. Their roles check the answer rather than use it, as in the stakeholder needs of "
    "INC-DRIVING-002, INC-EE-001 and INC-HMI-001. Each concern is therefore a question for a planned "
    "review. `NEED-EE-004` names the first three in its source, and `SC-EE-013` asks them. `NEED-EE-005` "
    "names clock-synchronization allocation, and `SC-EE-014` asks it. `NEED-EE-006` names the temporal "
    "sequence, and `SC-EE-015` asks it. No need states a number or selects a shaping or synchronization "
    "mechanism. Phase 5 derives the requirements along with concrete end-to-end delay, variation, age and "
    "clock-offset limits with explicit time-domain bindings. Phase 5 also derives command-detection, "
    "invalid-command rejection and stop-response behavior preserving INC-EE-001 (`REQ-EE-007` to "
    "`REQ-EE-009`, after `REQ-MW-006`, `REQ-DRIVING-028` and `REQ-DRIVING-039`). Phases 6 to 8 decide the "
    "mechanisms.",
    "`tests/test_ee_network_timing_needs_requirements.py` pins the needs, their holders and sources, and "
    "the planned reviews with their scenarios. It also pins the two table views and the wording a need may "
    "not use. The Phase 4 gates check that each need has a statement, a stakeholder, a source, a rationale "
    "and a planned review. Review judges whether the needs are the right ones.",
)

GUIDE_HOLDERS = {
    "NEED-EE-004": "Vehicle occupants and road users.",
    "NEED-EE-005": "Vehicle occupants and road users.",
    "NEED-EE-006": "Vehicle occupants and road users.",
    "NEED-EE-007": "Verification engineers and product-line engineers, who use the run identity in their own work.",
}


def _raw() -> str:
    assert MODEL.is_file(), "phase 4 of INC-EE-002 needs a stakeholder needs model"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", text).split())


def _need(name: str) -> str:
    return braced_body(_raw(), f"requirement <'{NEEDS[name][0]}'> {name} : StakeholderNeedCandidate")


def _attribute(body: str, attribute: str) -> str:
    match = re.search(rf'\battribute\s+:>>\s+{attribute}\s*=\s*"([^"]*)"\s*;', body)
    assert match, f"missing {attribute}"
    return match.group(1)


def _statement(body: str) -> str:
    match = re.search(r'\brequire\s+constraint\s+statement\s*\{\s*language\s+"English"\s*/\*(.*?)\*/\s*\}', body, re.S)
    assert match, "missing the English require constraint statement"
    return _flat(match.group(1))


def _plans() -> dict[str, str]:
    return dict(re.findall(r"\boccurrence\s+<'(SC-EE-\d{3})'>\s+(\w+)\s*:\s*ValidationPlanningScenario\b", _code()))


def _plan_doc(short: str) -> str:
    body = braced_body(_raw(), f"occurrence <'{short}'> {_plans()[short]} : ValidationPlanningScenario")
    match = re.search(r"\bdoc\s*/\*(.*?)\*/", body, re.S)
    assert match, f"{short} has no doc"
    return _flat(match.group(1))


def _need_text(name: str) -> str:
    body = _need(name)
    return " ".join((_statement(body), _attribute(body, "source"), _attribute(body, "rationale")))


def _framing_holders(concern: str) -> set[str]:
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    return set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", braced_body(framing, f"concern {concern} :")))


def _scenarios_of(text: str) -> set[str]:
    found = set(re.findall(r"\bSC-EE-\d{3}\b", text))
    for start, end in re.findall(r"\bSC-EE-(\d{3})\s+to\s+SC-EE-(\d{3})\b", text):
        found.update(f"SC-EE-{n:03d}" for n in range(int(start), int(end) + 1))
    return found


def _guide_heading(heading: str) -> str:
    guide = GUIDE.read_text(encoding="utf-8")
    matches = re.findall(rf"(?ms)^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", guide)
    assert len(matches) == 1, f"expected one '## {heading}' section"
    return matches[0]


def test_package_declares_exact_phase_4_needs_and_globally_unique_ids() -> None:
    raw = _raw()
    code = _code()
    assert re.findall(r"(?m)^package\s+(\w+)\s*\{", code) == [PACKAGE], "one global package per file"
    declared = re.findall(r"\brequirement\s+<'([^']+)'>\s+(\w+)\s*:\s*StakeholderNeedCandidate\b", code)
    assert declared == [(short, name) for name, (short, _roles, _concern) in NEEDS.items()]
    assert not re.search(r"\b\w+\s+def\b", code), "phase 4 and phase 5 declare no new definitions"
    assert not re.search(r"\b(?:verify|satisfy)\s+\w+", code)
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []

    # Global uniqueness of short names and package/top-level declarations across both model roots.
    own_shorts = {short for short, _roles, _concern in NEEDS.values()} | {
        short for short, _ucs in VALIDATION.values()
    }
    kinds = r"(?:requirement|part|connection|dependency|concern|view|package)"
    own_decls = set(re.findall(rf"(?m)^(?:  )?{kinds}\s+(?:<'[^']*'>\s*)?(\w+)", code))
    assert PACKAGE in own_decls and len(own_decls) >= 24
    decl_re = re.compile(rf"\b{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            other_raw = path.read_text(encoding="utf-8")
            for short in own_shorts:
                assert f"<'{short}'>" not in other_raw, f"duplicate short name {short} in {path}"
            other_code = strip_comments(other_raw)
            collisions = own_decls & set(decl_re.findall(other_code))
            assert not collisions, f"declaration collision with {path.name}: {sorted(collisions)}"


def test_each_need_has_subject_holders_statement_source_and_rationale() -> None:
    for name, (_short, roles, concern) in NEEDS.items():
        body = _need(name)
        body_code = strip_comments(body)
        assert not re.search(r"\bdoc\b", body_code), f"{name} puts doc inside need body"

        # Strict per-line member order: subject, exact stakeholders, require constraint statement, source, rationale.
        lines = [line.strip() for line in body_code.splitlines() if line.strip()]
        assert lines[0] == f"subject timedVehicleNetwork :> {SYSTEM_OF_INTEREST};", (name, lines[0])
        holder_lines = lines[1 : 1 + len(roles)]
        assert all(re.fullmatch(r"stakeholder\s+\w+\s*:\s*\w+\s*;", ln) for ln in holder_lines), (name, holder_lines)
        declared_holders = {re.search(r":\s*(\w+)\s*;", ln).group(1) for ln in holder_lines}
        assert declared_holders == roles, (name, declared_holders)
        rest = lines[1 + len(roles) :]
        assert len(rest) == 3, f"{name}: unexpected extra members in need body: {rest}"
        assert re.fullmatch(r'require\s+constraint\s+statement\s*\{\s*language\s+"English"\s*\}', rest[0]), (name, rest[0])
        assert rest[1].startswith('attribute :>> source = "') and rest[1].endswith('";'), (name, rest[1])
        assert rest[2].startswith('attribute :>> rationale = "') and rest[2].endswith('";'), (name, rest[2])

        statement = _statement(body)
        assert statement == STATEMENTS[name], (name, "statement")
        # Statement names exactly its declared holders and no other known role (H1).
        mentioned_roles = {w for w in ALL_ROLE_WORDS if w in statement.lower()}
        assert mentioned_roles == {ROLE_WORDS[r] for r in roles}, (name, mentioned_roles)

        source = _attribute(body, "source")
        assert source.startswith(f"{INCREMENT} {concern},"), (name, source)
        assert source == SOURCES[name], (name, "source")
        assert _attribute(body, "rationale") == RATIONALES[name], (name, "rationale")


def test_each_need_is_held_by_holders_of_its_first_source_concern() -> None:
    for name, (_short, roles, concern) in NEEDS.items():
        first = re.findall(r"\b(\w+Concern)\b", _attribute(_need(name), "source"))[0]
        assert first == concern, (name, first)
        declared = set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", strip_comments(_need(name))))
        holders = _framing_holders(first)
        assert declared and declared <= holders and declared == roles, (name, declared, holders)


def test_every_non_boundary_concern_and_phase_0_anchor_is_traced() -> None:
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    concerns = {
        name
        for name, kind in re.findall(r"\bconcern\s+(\w+)\s*:\s*(\w+)\s*\{", framing)
        if kind != "IncrementBoundaryConcern"
    }
    assert concerns == PHASE1_CONCERNS
    named_concerns: set[str] = set()
    all_sources = " ".join(_attribute(_need(name), "source") for name in NEEDS)
    for name in NEEDS:
        named_concerns.update(re.findall(r"\b(\w+Concern)\b", _attribute(_need(name), "source")))
    assert named_concerns == concerns, sorted(named_concerns ^ concerns)
    assert "eeNetworkTimingBoundary" not in " ".join(_need_text(name) for name in NEEDS)

    # Every in-scope item, assumption and gap of INC-EE-002 framing is traced in at least one need source.
    for kind in ("InScopeItem", "IncrementAssumption", "IncrementGap"):
        items = set(re.findall(rf"\bpart\s+(\w+)\s*:\s*{kind}\b", framing))
        missing = [item for item in sorted(items) if item not in all_sources]
        assert not missing, f"{kind} missing from Phase 4 sources: {missing}"


def test_reviewer_question_concerns_are_named_by_needs_and_asked_by_reviews() -> None:
    leading = {concern for _short, _roles, concern in NEEDS.values()}
    assert set(REVIEWED_CONCERNS) == PHASE1_CONCERNS - leading
    for concern, (need, asked_by, question) in REVIEWED_CONCERNS.items():
        assert concern not in leading, f"{concern} is a reviewer question and leads no need"
        hosts = [n for n in NEEDS if concern in _attribute(_need(n), "source")]
        assert hosts == [need], (concern, hosts)
        plan_short = VALIDATION[need][0]
        rationale = _attribute(_need(need), "rationale")
        assert "Phase 5 also derives from this need" in rationale and plan_short in rationale, (concern, need)
        doc = _plan_doc(plan_short)
        assert f"{asked_by} {question}" in doc, (concern, "its review asks the full question led by its roles")
        for role in _framing_holders(concern):
            assert ROLE_WORDS[role] in asked_by.lower(), (concern, role, "the concern's own roles ask its question")

    header_match = re.match(r"\s*/\*(.*?)\*/\s*package\b", _raw(), re.S)
    assert header_match, "the slice opens with a header comment before its package"
    header_raw = header_match.group(1)
    header = _flat(header_raw)
    assert HEADER_COUNT in header
    assert HEADER_NON_CLAIM in header
    for concern in REVIEWED_CONCERNS:
        assert concern in header, concern
    paragraphs = tuple(_flat(part) for part in re.split(r"\n\s*\*\s*\n", header_raw))
    for paragraph in HEADER_PARAGRAPHS:
        assert paragraph in paragraphs, "every Phase 4 header paragraph stays pinned whole"


def test_each_need_has_one_planned_review_bound_to_exact_phase_2_use_cases() -> None:
    code = _code()
    context_raw = CONTEXT.read_text(encoding="utf-8")
    context = strip_comments(context_raw)
    assert set(SCENARIOS.values()) == set(re.findall(r"\bSC-EE-\d{3}\b", context_raw)), \
        "SCENARIOS must match every Phase 2 scenario ID in operational context"
    plans = _plans()
    assert list(plans) == [short for short, _ucs in VALIDATION.values()]

    associations = re.findall(
        r"\bconnection\s+\w+\s*:\s*ValidationPlanningAssociation\s+connect\s+(\w+)\s+to\s+(\w+)\s*;",
        code,
    )
    dependencies = re.findall(r"\bdependency\s+\w+\s+from\s+(\w+)\s+to\s+([\w:]+)\s*;", code)
    for need, (plan_short, use_cases) in VALIDATION.items():
        plan = plans[plan_short]
        assert associations.count((need, plan)) == 1, (need, plan)
        doc = _plan_doc(plan_short)
        assert doc.startswith(f"For {NEEDS[need][0]}, a planned stakeholder review."), plan
        assert doc == PLAN_DOCS[plan_short], (plan_short, "reviewed question pinned whole")
        assert sorted(target for src, target in dependencies if src == plan) == sorted(
            f"{CONTEXT_PACKAGE}::{uc}" for uc in use_cases
        ), (plan, use_cases)
        for uc in use_cases:
            assert re.search(rf"\buse\s+case\s+{uc}\s*\{{", context), uc
            assert SCENARIOS[uc] in braced_body(context_raw, f"use case {uc}"), uc

        watched = {SCENARIOS[uc] for uc in use_cases}
        assert _scenarios_of(_attribute(_need(need), "source")) == watched, need
        assert _scenarios_of(doc) == watched, plan_short
        assert doc.count("?") >= 1, plan_short

        reviewers = {words for words in ALL_ROLE_WORDS if words in doc.lower()}
        assert reviewers == REVIEWERS[plan_short], (plan_short, reviewers)
        assert not (reviewers & NOT_CHECKERS), (plan_short, "operational holders never check their own need")
        assert not re.search(r"(?i)\bcan [\w\s-]+ (?:confirm|tell|follow),? how\b", doc), \
            (plan_short, "review question must not presuppose its answer with 'how'")
        assert not re.search(r"(?i)\b(?:confirm|tell|follow)\s+that\b", doc), \
            (plan_short, "review question must ask 'whether', not presuppose with 'that'")

    assert len(associations) == len(NEEDS)
    # Total package dependencies must equal only the 12 plan -> Phase 2 use-case dependencies
    # plus the single Phase 9 Rule 5 dependency from REQ-EE-012 to eclipseSCORE (no plain need->concern deps).
    expected_rule5_dep = (
        "reqTakeCommandsOnlyFromSCOREPath",
        "DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::eclipseSCORE",
    )
    non_plan_deps = [dep for dep in dependencies if dep[0] not in plans.values()]
    assert non_plan_deps == [expected_rule5_dep], non_plan_deps
    assert len(dependencies) == sum(len(ucs) for _p, ucs in VALIDATION.values()) + 1
    assert len(re.findall(r"\bdependency\b", code)) == len(dependencies)
    assert not re.search(r"<'SC-EE-0(?:0[1-9]|1[0-2])'>", code), "phase 4 reviews start at SC-EE-013"


def test_model_and_needs_carry_no_claims_numbers_vague_terms_or_phase_5_or_8_details() -> None:
    for name in NEEDS:
        body = _need(name)
        statement = _statement(body)
        rationale = _attribute(body, "rationale")
        text = _need_text(name)

        assert not EXCLUDED.findall(text), (name, EXCLUDED.findall(text))
        assert not ANTI_CHEATING.findall(text), (name, ANTI_CHEATING.findall(text))
        assert not SAFETY_CLAIM.findall(text), (name, SAFETY_CLAIM.findall(text))
        assert not TIMING_CLAIM.findall(text), (name, TIMING_CLAIM.findall(text))
        assert not FFI_CLAIM.findall(text), (name, FFI_CLAIM.findall(text))
        assert not OUTSIDE.findall(text), (name, OUTSIDE.findall(text))
        assert not APPROVAL.findall(text), (name, APPROVAL.findall(text))
        assert not PAST_BEHAVIOR.findall(text), (name, PAST_BEHAVIOR.findall(text))
        assert not DATED.findall(text), (name, DATED.findall(text))
        assert not NUMBER_WITH_UNIT.findall(_flat(body)), (name, NUMBER_WITH_UNIT.findall(_flat(body)))
        assert not VAGUE_STATEMENT_WORDS.findall(statement), (name, VAGUE_STATEMENT_WORDS.findall(statement))
        assert "shall" not in statement.lower(), f"{name}: stakeholder need must not use 'shall'"
        assert not re.search(r"\d", statement), (name, "statement carries no digit")
        assert not ROUTE_COUNT.findall(statement), (name, ROUTE_COUNT.findall(statement))

        for part in (statement, rationale):
            assert not re.search(r"\d", ALLOWED_DIGITS.sub("", part)), (name, "stray digit", part)
            assert not NUMBER_WORDS.findall(part), (name, NUMBER_WORDS.findall(part))
            assert not COMMAND_FIELD.findall(part), (name, COMMAND_FIELD.findall(part))
            assert not ROUTE_HARDWARE.findall(part), (name, ROUTE_HARDWARE.findall(part))
            assert not ROUTE_HARDWARE_CS.findall(part), (name, ROUTE_HARDWARE_CS.findall(part))
        assert "Phase 5" in rationale, f"{name}: rationale leaves requirements and limits to Phase 5"

    # Whole-file sentence-level claim guard over header, needs concern doc, and planned reviews.
    concern_raw = braced_body(_raw(), "concern eeNetworkTimingNeedsConcern : StakeholderNeedsConcern")
    concern_doc = _flat(re.search(r"\bdoc\s*/\*(.*?)\*/", concern_raw, re.S).group(1))
    blocks = [
        ("header", " ".join(HEADER_PARAGRAPHS)),
        ("eeNetworkTimingNeedsConcern", concern_doc),
        *((short, _plan_doc(short)) for short, _ucs in VALIDATION.values()),
    ]
    sentence_split = re.compile(r"(?<=[.?])\s+")
    for label, block in blocks:
        for sentence in sentence_split.split(block):
            assert not NUMBER_WITH_UNIT.findall(sentence), (label, sentence)
            assert not OUTSIDE.findall(sentence), (label, sentence)
            assert not APPROVAL.findall(sentence), (label, sentence)
            assert not PAST_BEHAVIOR.findall(sentence), (label, sentence)
            assert not DATED.findall(sentence), (label, sentence)
            if sentence in ALLOWED_CLAIM_SENTENCES:
                continue
            blanked = ROLE_WORDS_RE.sub("", sentence)
            assert not EXCLUDED.findall(blanked), (label, EXCLUDED.findall(blanked), sentence)
            assert not SAFETY_CLAIM.findall(blanked), (label, SAFETY_CLAIM.findall(blanked), sentence)
            assert not TIMING_CLAIM.findall(blanked), (label, TIMING_CLAIM.findall(blanked), sentence)
            assert not FFI_CLAIM.findall(blanked), (label, FFI_CLAIM.findall(blanked), sentence)

    # Stop response stays out of NEED-EE-006's singular statement and on its rationale & SC-EE-015 review.
    s6 = _statement(_need("needNoInvalidOrExpiredCommandAppliedUnderLoad"))
    assert "stop" not in s6.lower() and "response" not in s6.lower()
    assert "stop response" in _attribute(_need("needNoInvalidOrExpiredCommandAppliedUnderLoad"), "rationale")
    assert "When no valid command reached actuation within its bound, can they confirm whether the stop response followed, and when?" in \
        _plan_doc("SC-EE-015")

    raw = _raw()
    assert not CLAUSE_NUMBER.findall(raw), CLAUSE_NUMBER.findall(raw)


def test_two_canonical_tables_frame_the_needs_concern_and_charter_lists_package() -> None:
    raw = _raw()
    code = _code()
    assert "columnWidth" not in code, "inert columnWidth earns no place (render_grid_csv ignores it)"

    # Phase 4 concern and views framing it (Phase 5 adds RequirementTraceConcern and its table view).
    needs_concerns = re.findall(r"\bconcern\s+(\w+)\s*:\s*StakeholderNeedsConcern\b", code)
    assert needs_concerns == ["eeNetworkTimingNeedsConcern"]
    concern_code = braced_body(code, "concern eeNetworkTimingNeedsConcern : StakeholderNeedsConcern")
    concern_lines = [line.strip() for line in concern_code.splitlines() if line.strip() and line.strip() != "doc"]
    assert concern_lines[0] == "subject;", concern_lines
    assert set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", concern_code)) == {
        "SystemsEngineer",
        "ProductLineEngineer",
    }
    concern_raw = braced_body(raw, "concern eeNetworkTimingNeedsConcern : StakeholderNeedsConcern")
    assert _flat(re.search(r"\bdoc\s*/\*(.*?)\*/", concern_raw, re.S).group(1)) == NEEDS_CONCERN_DOC

    views = [
        view
        for view in re.findall(r"\bview\s+(\w+)\s*:\s*TVD::TableView\b", code)
        if re.search(r"\bframe\s+eeNetworkTimingNeedsConcern\s*;", braced_body(code, f"view {view} : TVD::TableView"))
    ]
    assert views == ["eeNetworkTimingNeedsView", "eeNetworkTimingNeedValidationView"]

    exposed: dict[str, list[str]] = {}
    for view in views:
        body = braced_body(code, f"view {view} : TVD::TableView")
        assert re.search(
            r"\bviewpoint\s+\w+\s*:\s*StakeholderRequirementDefinitionViewpoint\s*\{\s*frame\s+"
            r"eeNetworkTimingNeedsConcern\s*;\s*\}",
            body,
        ), view
        assert "attribute :>> includeReferenceElements = true;" in body, view
        exposed[view] = re.findall(r"\bexpose\s+([^;]+);", body)

    assert exposed["eeNetworkTimingNeedsView"] == list(NEEDS)
    assert exposed["eeNetworkTimingNeedValidationView"] == list(_plans().values())

    needs_body = braced_body(code, "view eeNetworkTimingNeedsView : TVD::TableView")
    assert "filter @ SysML::RequirementUsage;" in needs_body
    assert re.findall(r"\bview\s+(\w+)\s*:>\s*columnViews\b", needs_body) == ["ID", "Need", "Statement", "Source"]
    assert re.search(r"\bview\s+ID\s*:>\s*columnViews\s*\{[^}]*CT::reqId\s*;", needs_body)
    assert re.search(r"\bview\s+Need\s*:>\s*columnViews\s*\{[^}]*CT::declaredName\s*;", needs_body)
    assert re.search(r'CT::constraintLanguage\s*\{\s*attribute\s+constraintName\s*=\s*"statement"\s*;', needs_body)
    assert re.search(r"attribute\s+constraintType\s*=\s*CL::ConT::required\s*;", needs_body)
    assert re.search(r'attribute\s+constraintLanguage\s*=\s*"English"\s*;', needs_body)
    assert re.search(r'CT::attributeValue\s*\{\s*attribute\s+attributeName\s*=\s*"source"\s*;', needs_body)

    plans_body = braced_body(code, "view eeNetworkTimingNeedValidationView : TVD::TableView")
    assert "filter @ SysML::OccurrenceUsage;" in plans_body
    assert re.findall(r"\bview\s+(\w+)\s*:>\s*columnViews\b", plans_body) == ["Plan", "Review"]
    assert re.search(r"\bview\s+Plan\s*:>\s*columnViews\s*\{[^}]*CT::declaredName\s*;", plans_body)
    assert "CT::documentation;" in plans_body and "CT::reqId" not in plans_body

    # Charter lists the Phase 4 package right after Phase 3.
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    charter = braced_body(framing, "item eeNetworkTimingCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    listed = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert listed[:4] == [FRAMING_PACKAGE, CONTEXT_PACKAGE, CLASSIFICATION_PACKAGE, PACKAGE], listed
    assert MODEL in charter_package_files(FRAMING, "eeNetworkTimingCharter")


def test_guide_has_phase_4_section_and_links_model() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    flat = " ".join(guide.split())
    assert GUIDE_STATUS in flat
    assert guide.count("## Stakeholder needs (Phase 4)") == 1
    assert guide.index("## Capability classification (Phase 3)") < guide.index("## Stakeholder needs (Phase 4)") \
        < guide.index("## What the framing already records as open")

    frame_sec = " ".join(_guide_heading("Authoritative frame").split())
    assert GUIDE_FRAME_BULLET in frame_sec

    raw_section = _guide_heading("Stakeholder needs (Phase 4)")
    section = " ".join(raw_section.split())
    assert f"]({GUIDE_MODEL_LINK})" in section
    for short, _roles, _concern in NEEDS.values():
        assert short in section, short
    for plan_short, _ucs in VALIDATION.values():
        assert plan_short in section, plan_short

    assert len(re.findall(r"(?m)^- ", raw_section)) == len(NEEDS), "no stray unpinned bullets in Phase 4 section"
    bullets = {
        match[1]: " ".join(match[2].split())
        for match in re.finditer(r"(?ms)^- `(NEED-EE-\d{3})`:(.*?)(?=^- `|^\s*$)", raw_section)
    }
    assert list(bullets) == [short for short, _roles, _concern in NEEDS.values()]
    assert bullets == GUIDE_BULLETS, "Phase 4 guide bullets pinned whole"

    paragraphs = [
        " ".join(part.split())
        for part in re.split(r"\n\s*\n", raw_section.strip())
        if not part.lstrip().startswith("- ")
    ]
    assert tuple(paragraphs) == GUIDE_PARAGRAPHS, "Phase 4 guide paragraphs pinned whole"

    for _name, (short, roles, _concern) in NEEDS.items():
        assert GUIDE_HOLDERS[short] in bullets[short], short
        named = {words for words in ALL_ROLE_WORDS if words in bullets[short].lower()}
        assert named == {ROLE_WORDS[role] for role in roles}, (short, named)

    assert not CLAUSE_NUMBER.findall(raw_section), CLAUSE_NUMBER.findall(raw_section)

    next_sec = " ".join(_guide_heading("Next obligation and execution limits").split())
    assert GUIDE_NEXT_PHASE7 in next_sec

    check_sec = " ".join(_guide_heading("Check the framing change").split())
    assert "tests/test_ee_network_timing_needs_requirements.py" in check_sec
    assert "stakeholder needs, planned validation review and requirements views" in check_sec

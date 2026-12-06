"""Content pins for the E/E vehicle-network timing requirements (INC-EE-002, Phase 5).

Thirteen requirements (REQ-EE-011 to REQ-EE-023) derive from the four Phase 4
stakeholder needs (NEED-EE-004 to NEED-EE-007) within the framing scope cap of
at most thirteen requirements (owner decision of 2026-12-01), preserving
INC-EE-001 command-path properties (REQ-EE-001 to REQ-EE-010, after
REQ-MW-006, REQ-DRIVING-028 and REQ-DRIVING-039) while setting concrete
competing-load carriage floors, wall-clock latency, delay-spread and node
clock-offset bounds and local-clock validity windows. These tests read SysML
and Markdown text; semantic validation belongs to licensed Syside.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from sysml_shapes import braced_body, short_name_declarations, strip_comments

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402
from test_ee_network_timing_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402
from test_ee_network_timing_needs_requirements import (  # noqa: E402
    HEADER_INTRO,
    HEADER_NON_CLAIM,
    HEADER_REASONS,
    HEADER_TITLE,
    NEEDS as PHASE4_NEEDS,
)

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
EE = ROOT / "textual-notation-of-model/packages/features/ee"
MODEL = EE / "ee_network_timing_needs_requirements.sysml"
FRAMING = EE / "ee_network_timing_framing.sysml"
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"

PACKAGE = "DE4SDV_EENetworkTimingNeedsRequirements"
FRAMING_PACKAGE = "DE4SDV_EENetworkTimingFraming"
SUBJECT_NAME = "eeTimedVehicleNetworkSystem"
SUBJECT_DEF = "EETimedVehicleNetworkSystem"
SUBJECT_LINE = f"subject timedVehicleNetwork :> {FRAMING_PACKAGE}::{SUBJECT_NAME};"
GUIDE_MODEL_LINK = "../../textual-notation-of-model/packages/features/ee/ee_network_timing_needs_requirements.sysml"

SCOPE_CAP = 13
R = "RequirementCandidate"
F = "FunctionalRequirementCandidate"

NEED_SHORT = {name: short for name, (short, _roles, _concern) in PHASE4_NEEDS.items()}

#: name -> (short name, Phase 4 need, SysML requirement kind, verificationMethod)
REQUIREMENTS = {
    "reqTimedTopologyExtendsZonalRoutes": (
        "REQ-EE-011",
        "needBoundedCommandCarriageUnderCompetingLoad",
        R,
        "inspect",
    ),
    "reqTakeCommandsOnlyFromSCOREPath": (
        "REQ-EE-012",
        "needBoundedCommandCarriageUnderCompetingLoad",
        R,
        "test",
    ),
    "reqIsolateActiveRouteAndBackgroundPath": (
        "REQ-EE-013",
        "needBoundedCommandCarriageUnderCompetingLoad",
        R,
        "test",
    ),
    "reqCarryUnaffectedCommandsUnchanged": (
        "REQ-EE-014",
        "needBoundedCommandCarriageUnderCompetingLoad",
        F,
        "test",
    ),
    "reqCarryCompetingBackgroundTrafficAcrossBackbone": (
        "REQ-EE-015",
        "needBoundedCommandCarriageUnderCompetingLoad",
        F,
        "test",
    ),
    "reqCarryCommandWithin20MsUnderShapedLoad": (
        "REQ-EE-016",
        "needBoundedCommandCarriageUnderCompetingLoad",
        R,
        "test",
    ),
    "reqBoundDelaySpreadWithin5Ms": (
        "REQ-EE-017",
        "needBoundedCommandCarriageUnderCompetingLoad",
        R,
        "test",
    ),
    "reqKeepNodeClockOffsetWithin5Ms": (
        "REQ-EE-018",
        "needValidCommandAppliedUnderNodeClockOffset",
        R,
        "test",
    ),
    "reqApplyValidCommandsUnderClockOffsetAndLoad": (
        "REQ-EE-019",
        "needValidCommandAppliedUnderNodeClockOffset",
        F,
        "test",
    ),
    "reqPassDetectionPartsUnchangedUnderLoad": (
        "REQ-EE-020",
        "needNoInvalidOrExpiredCommandAppliedUnderLoad",
        R,
        "analyze",
    ),
    "reqGiveOnlyLastValidCommandUnderLoad": (
        "REQ-EE-021",
        "needNoInvalidOrExpiredCommandAppliedUnderLoad",
        F,
        "test",
    ),
    "reqStartStopResponseAfter200MsUnderLoad": (
        "REQ-EE-022",
        "needNoInvalidOrExpiredCommandAppliedUnderLoad",
        F,
        "test",
    ),
    "reqRecordTimedNetworkIdentity": (
        "REQ-EE-023",
        "needRunsIdentifyTimedNetworkConfiguration",
        F,
        "test",
    ),
}

KIND_WORDS = {
    "reqTimedTopologyExtendsZonalRoutes": "design constraint",
    "reqTakeCommandsOnlyFromSCOREPath": "design constraint",
    "reqIsolateActiveRouteAndBackgroundPath": "design constraint",
    "reqCarryUnaffectedCommandsUnchanged": "functional",
    "reqCarryCompetingBackgroundTrafficAcrossBackbone": "functional",
    "reqCarryCommandWithin20MsUnderShapedLoad": "performance",
    "reqBoundDelaySpreadWithin5Ms": "performance",
    "reqKeepNodeClockOffsetWithin5Ms": "performance",
    "reqApplyValidCommandsUnderClockOffsetAndLoad": "functional",
    "reqPassDetectionPartsUnchangedUnderLoad": "design constraint",
    "reqGiveOnlyLastValidCommandUnderLoad": "functional",
    "reqStartStopResponseAfter200MsUnderLoad": "functional",
    "reqRecordTimedNetworkIdentity": "functional",
}
KIND_OPENING = {
    "design constraint": "This is a design constraint",
    "performance": "This is a performance requirement",
}

TIMED = re.compile(r"\b\d+(?:\.\d+)?\s*(?:ms|s)\b")
#: Timed requirement -> required time-domain phrase in statement
TIMED_REQUIREMENTS = {
    "REQ-EE-016": "wall-clock time",
    "REQ-EE-017": "wall-clock time",
    "REQ-EE-018": "wall-clock time",
    "REQ-EE-019": "simulation time",
    "REQ-EE-022": "simulation time",
}

REQUIREMENT_PATTERN = re.compile(
    r"\brequirement\s+<'([^']+)'>\s+(\w+)\s*:\s*(FunctionalRequirementCandidate|RequirementCandidate)\b"
)

#: Requirement statement precision and anti-cheating guards.
STATEMENT_REVIEW_WORDING = re.compile(
    r"(?i)\b(?:imminent\w*|defined (?:\w+ )?conditions?|appropriate\w*|adequate\w*|sufficient\w*|timely|"
    r"promptly|quickly|as soon as possible|if necessary|where possible|reasonabl\w+|relevant|"
    r"significant\w*|uncontrolled|minimi[sz]e\w*|maximi[sz]e\w*|robust\w*|reliabl\w+|safe(?:ly)?|"
    r"normal\w*|acceptabl\w+|in time|risk|"
    r"autopilot|replay\w*|overlay\w*|recording|recorded|acts? instead|stands? in)\b"
)
STATEMENT_ESCAPE_OPEN = re.compile(
    r"(?i)\b(?:where possible|if possible|if necessary|as appropriate|if practicable|as applicable|"
    r"as soon as possible|including but not limited to|and so on|and/or)\b|\betc\.?(?!\w)"
)
STATEMENT_SUPERFLUOUS_INF = re.compile(r"(?i)\b(?:be able to|be capable of|enable\w*|allow\w*)\b")
STATEMENT_OBLIQUE = re.compile(r"(?i)(?<![a-z0-9²°])/(?![a-z0-9²°])|\b(?!m/s\b|km/h\b)[a-z]+/[a-z]+\b")
STATEMENT_PARENS = re.compile(r"[()\[\]]")
STATEMENT_PRONOUNS = re.compile(
    r"(?i)\b(?:it|its|itself|they|them|their|theirs|themselves|he|him|his|she|her|hers|we|us|our|you|your)\b"
)
STATEMENT_UNIVERSAL = re.compile(r"(?i)\b(?:both|all|any)\b")
STATEMENT_ACRONYM = re.compile(r"(?<![A-Za-z0-9-])(?:[A-Z]-[A-Z]{2,}|[A-Z]{2,}(?:-[A-Z0-9]+)?)(?![A-Za-z0-9-])")
KNOWN_BRAND_ACRONYMS = frozenset({"S-CORE", "ID"})
EXCLUDED = re.compile(
    r"(?i)\b(?:certif\w*|homologat\w*|complian\w*|complies|approv\w*|type.approv\w*|on-road|"
    r"member products?|UNECE|R152)\b"
)
SAFETY_CLAIM = re.compile(r"(?i)(?<!no )\bsaf(?:e|ety|ely)\b")
TIMING_CLAIM = re.compile(r"(?i)(?<!no )\b(?:timing|real[- ]time|deadline|in time|latency)\b")
FFI_CLAIM = re.compile(r"(?i)(?<!no claim of )(?<!no )\bfreedom[- ]from[- ]interference\b")
CLAUSE_NUMBER = re.compile(r"(?i)\b(?:annex|paragraph|clause|appendix|section)\s+\d|§\s*\d|\b\d+(?:\.\d+){2,}\b")
VARIANT_NAMES = re.compile(r"(?i)\b(?:Eclipse\s+S-CORE|S-CORE|AAOS|VisionPilot|Autoware|Apollo|QNX|Zephyr|ROS\s*2)\b")
OLD_TEXTS = (
    "Until that baseline, both can change.",
    "Phase 4 onward",
    "form and the cadence",
    "form and cadence",
    "its form and its cadence",
    "The next model obligation is **Phase 4**",
    "The next model obligation is **Phase 5**",
    "at most ten requirements",
)

STATEMENTS = {
    "reqTimedTopologyExtendsZonalRoutes": (
        "The timed vehicle network shall hold the zone-controller route, the direct route, Ethernet "
        "traffic-shaping elements on the Ethernet backbone and compute-node egress interfaces, and node "
        "clock-synchronization elements on each of the four compute nodes in one four-node zonal topology."
    ),
    "reqTakeCommandsOnlyFromSCOREPath": (
        "The timed vehicle network shall take driving commands only from the Eclipse S-CORE path."
    ),
    "reqIsolateActiveRouteAndBackgroundPath": (
        "In each run, the timed vehicle network shall confine driving commands to the elements of the active "
        "route and competing background traffic to the background path."
    ),
    "reqCarryUnaffectedCommandsUnchanged": (
        "In each run in which traffic shaping is active or the direct route is selected, the timed vehicle "
        "network shall carry each driving command that no fault affects from the command boundary interface "
        "to the actuation ECU."
    ),
    "reqCarryCompetingBackgroundTrafficAcrossBackbone": (
        "In each run without Ethernet backbone link loss, the timed vehicle network shall deliver at least "
        "80% of the offered competing background traffic bytes from the competing-load boundary interface "
        "across the background path to the non-actuation boundary interface."
    ),
    "reqCarryCommandWithin20MsUnderShapedLoad": (
        "In each run that has no 300 ms delay fault and in which traffic shaping is active or the direct "
        "route is selected, the timed vehicle network shall hold the carriage delay of each driving command "
        "that no fault affects within 20 ms of wall-clock time."
    ),
    "reqBoundDelaySpreadWithin5Ms": (
        "In each fault-free run in which traffic shaping is active or the direct route is selected, the "
        "timed vehicle network shall hold the ninety-ninth-percentile minus fiftieth-percentile carriage "
        "delay of the driving commands within 5 ms of wall-clock time."
    ),
    "reqKeepNodeClockOffsetWithin5Ms": (
        "In each run that has no link loss or 300 ms delay fault or clock-offset injection and in which "
        "traffic shaping is active or the direct route is selected, the timed vehicle network shall hold the "
        "clock offset between each other compute node and the central computer network node within 5 ms in "
        "magnitude of wall-clock time."
    ),
    "reqApplyValidCommandsUnderClockOffsetAndLoad": (
        "Until more than 200 ms of simulation time pass with no valid driving command reaching the actuation "
        "ECU or the stop response starts, the timed vehicle network shall apply each valid driving command "
        "at the actuation ECU."
    ),
    "reqPassDetectionPartsUnchangedUnderLoad": (
        "At each element, the timed vehicle network shall pass the detection parts of each driving command "
        "on to the actuation ECU as the element received the detection parts, without computing a detection "
        "part anew."
    ),
    "reqGiveOnlyLastValidCommandUnderLoad": (
        "Until the stop response starts, the timed vehicle network shall give the vehicle at the actuation "
        "ECU only the steering angle and the acceleration of the last valid driving command applied by the "
        "actuation ECU."
    ),
    "reqStartStopResponseAfter200MsUnderLoad": (
        "When more than 200 ms of simulation time pass with no valid driving command reaching the actuation "
        "ECU, the timed vehicle network shall start the stop response at the actuation ECU later than 200 ms "
        "and at most 300 ms of simulation time after the last valid driving command arrived or after run "
        "start."
    ),
    "reqRecordTimedNetworkIdentity": (
        "The timed vehicle network shall record the timed network identity of each run before taking the "
        "first driving command of the run."
    ),
}

SOURCES = {
    "reqTimedTopologyExtendsZonalRoutes": (
        "NEED-EE-004; eeTimedTopologyStructureConcern; scope item eeTimingTopologyReuseInScope; assumption "
        "asmEETimingBuildsOnINC001Baseline"
    ),
    "reqTakeCommandsOnlyFromSCOREPath": (
        "NEED-EE-004; eeTrafficShapingPathConcern; scope item eeTimingTopologyReuseInScope; REQ-EE-002; "
        "scenarios SC-EE-008 to SC-EE-012"
    ),
    "reqIsolateActiveRouteAndBackgroundPath": (
        "NEED-EE-004; eeCompetingLoadExchangeConcern; eeTrafficShapingPathConcern; scope item "
        "eeTimingCompetingLoadInScope; REQ-EE-003; scenarios SC-EE-008 to SC-EE-012"
    ),
    "reqCarryUnaffectedCommandsUnchanged": (
        "NEED-EE-004; eeTimedVehicleCommandConcern; eeTrafficShapingPathConcern; scope item "
        "eeTimingTopologyReuseInScope; REQ-EE-004; scenarios SC-EE-008, SC-EE-009, SC-EE-011 and SC-EE-012"
    ),
    "reqCarryCompetingBackgroundTrafficAcrossBackbone": (
        "NEED-EE-004; eeCompetingLoadExchangeConcern; eeTrafficShapingPathConcern; scope items "
        "eeTimingCompetingLoadInScope and eeTimingTrafficShapingInScope; scenarios SC-EE-008 to SC-EE-012"
    ),
    "reqCarryCommandWithin20MsUnderShapedLoad": (
        "NEED-EE-004; eeTimedVehicleCommandConcern; eeTrafficShapingPathConcern; gap "
        "gapEETimingBudgetsNotSet; scenarios SC-EE-008, SC-EE-009, SC-EE-011 and SC-EE-012"
    ),
    "reqBoundDelaySpreadWithin5Ms": (
        "NEED-EE-004; eeTimedVehicleCommandConcern; eeTrafficShapingPathConcern; gaps "
        "gapEETimingBudgetsNotSet and gapEETimingHostJitterAndPreemptRt; scenarios SC-EE-008, SC-EE-009 "
        "and SC-EE-011"
    ),
    "reqKeepNodeClockOffsetWithin5Ms": (
        "NEED-EE-005; eeClockSyncAllocationConcern; scope item eeTimingClockSyncInScope; gaps "
        "gapEETimingBudgetsNotSet and gapEETimingClockSyncModelOpen; scenarios SC-EE-008, SC-EE-009, "
        "SC-EE-011 and SC-EE-012"
    ),
    "reqApplyValidCommandsUnderClockOffsetAndLoad": (
        "NEED-EE-005; eeTimedVehicleCommandConcern; eeTimingClockBehaviorConcern; gap "
        "gapEETimingBudgetsNotSet; scenarios SC-EE-008 to SC-EE-012"
    ),
    "reqPassDetectionPartsUnchangedUnderLoad": (
        "NEED-EE-006; eeTimingClockBehaviorConcern; REQ-EE-007; REQ-DRIVING-039; scenarios SC-EE-010 to "
        "SC-EE-012"
    ),
    "reqGiveOnlyLastValidCommandUnderLoad": (
        "NEED-EE-006; eeTimingClockBehaviorConcern; REQ-EE-008; REQ-MW-006; REQ-DRIVING-039; scenarios "
        "SC-EE-010 to SC-EE-012"
    ),
    "reqStartStopResponseAfter200MsUnderLoad": (
        "NEED-EE-006; eeTimingClockBehaviorConcern; REQ-EE-009; REQ-DRIVING-028; scenarios SC-EE-010 to "
        "SC-EE-012"
    ),
    "reqRecordTimedNetworkIdentity": (
        "NEED-EE-007; eeTimingVerdictConcern; scope item eeTimingVerdictEvidenceInScope; scenarios "
        "SC-EE-008 to SC-EE-012"
    ),
}

RATIONALES = {
    "reqTimedTopologyExtendsZonalRoutes": (
        "This is a design constraint on the structure of the timed vehicle network. Paired verdicts across "
        "the zone-controller route and the direct route under competing background traffic and node clock "
        "synchronization judge one candidate topology reused from INC-EE-001 "
        "(asmEETimingBuildsOnINC001Baseline) rather than separate networks. Keeping Ethernet traffic-shaping "
        "elements on the backbone and compute-node egress interfaces and node clock-synchronization elements "
        "explicit across all four compute nodes separates the network's own synchronization elements from "
        "System 2 software testbed clock controls (asmEETimingSoftwareTestbedBounds), matching "
        "eeClockSyncAllocationConcern under NEED-EE-005 (REQ-EE-018). Phases 6 to 8 decide the concrete "
        "traffic-shaping discipline (gapEETimingShapingMechanismOpen) and clock-synchronization mechanism "
        "(gapEETimingClockSyncModelOpen); reference vehicle-network admission stays open beyond this "
        "increment (gapEETimingReferenceAdmissionOpen)."
    ),
    "reqTakeCommandsOnlyFromSCOREPath": (
        "This is a design constraint on the driving-command input boundary of the timed vehicle network, "
        "preserving INC-EE-001 REQ-EE-002. A command injected onto an internal link or CAN FD bus outside "
        "the command boundary interface would bypass the active route and traffic-shaping discipline. "
        "Keeping Eclipse S-CORE ingress in its own requirement isolates the product-line link under Rule 5 "
        "so Phase 9 links only REQ-EE-012 to the feature eclipseSCORE while path isolation (REQ-EE-013) "
        "remains source-neutral. No freedom-from-interference claim follows from ingress confinement."
    ),
    "reqIsolateActiveRouteAndBackgroundPath": (
        "This is a design constraint on internal path isolation across the timed vehicle network, extending "
        "INC-EE-001 REQ-EE-003 to competing background traffic. A verdict holds for the active route only if "
        "every driving command observed on any element traverses only the active route and never enters "
        "inactive-route elements or the non-actuation zone, while competing background traffic enters only "
        "at the competing-load boundary interface, traverses only the background path, and never reaches the "
        "actuation-zone controller, the actuation-zone CAN FD bus, the direct CAN FD link or the actuation "
        "ECU. This statement is source-neutral and carries no feature link of its own. No "
        "freedom-from-interference claim follows from path isolation."
    ),
    "reqCarryUnaffectedCommandsUnchanged": (
        "Preserves INC-EE-001 REQ-EE-004 across shaped competing load (SC-EE-008), direct-route concurrent "
        "backbone load (SC-EE-009), clock-offset runs (SC-EE-011) and link-fault runs (SC-EE-012). Because "
        "the actuation ECU accepts a command only when its check value holds and its sequence count equals "
        "one more than the reference count, any loss, duplication, reordering or part alteration by a "
        "shaping queue or gateway invalidates the command and breaks downstream actuation. Requiring "
        "unaffected commands to be carried in SC-EE-012 ensures the network continues carrying the command "
        "stream around a fault (including after a repetition fault) rather than going silent; unshaped "
        "control runs (SC-EE-010) are excluded so backbone FIFO congestion can manifest without violating "
        "this requirement, while REQ-EE-023 confirms identical forwarding software across paired SC-EE-008 "
        "and SC-EE-010 runs."
    ),
    "reqCarryCompetingBackgroundTrafficAcrossBackbone": (
        "Prevents trivial satisfaction of the driving-command carriage-delay and delay-spread bounds "
        "(REQ-EE-016 and REQ-EE-017) by discarding competing background traffic at ingress before the "
        "Ethernet backbone. Because the 10 Hz 24-byte driving command stream consumes less than 0.1% of "
        "Ethernet backbone capacity, a real traffic shaper protecting actuation frames leaves nearly all "
        "backbone bandwidth available for competing background traffic while allowing bounded burst "
        "tail-drop up to 20%. Excluding only the SC-EE-012 Ethernet backbone link-loss run matches the "
        "physical severance of the backbone in that run. No freedom-from-interference claim and no timing "
        "claim for hardware follow from background traffic carriage."
    ),
    "reqCarryCommandWithin20MsUnderShapedLoad": (
        "This is a performance requirement on end-to-end carriage delay under competing background traffic "
        "(gapEETimingBudgetsNotSet). INC-EE-001 REQ-EE-005 gave the unloaded network 50 ms of simulation "
        "time out of the 100 ms command age limit, leaving 50 ms to the path before the command boundary "
        "interface in a judged run. Tightening the timed network share to 20 ms of wall-clock time "
        "(including actuation-ECU receipt, check and output commit when applied, with simulation time "
        "advancing at 1:1 with wall-clock time) leaves 30 ms of age headroom for bounded node clock offset "
        "(+5 ms under REQ-EE-018) and margin on a standard Linux host kernel without PREEMPT_RT. Covering "
        "unaffected commands in SC-EE-012 loss, repetition, corruption and link-loss runs guarantees at "
        "least 230 ms between valid commands across a single loss or corruption (deterministic stop-response "
        "onset under REQ-EE-022) and at most 170 ms across a repetition (no false stop response). Unshaped "
        "control runs (SC-EE-010) and 300 ms link-delay fault runs (SC-EE-012, where commands queue behind "
        "the held frame) are outside this bound; clock-offset injection in SC-EE-011 alters local node "
        "clocks, not wall-clock carriage delay, so all runs of SC-EE-011 stay within it. Every figure holds "
        "for the software testbed on its host kernel only and makes no timing claim for hardware "
        "(asmEETimingSoftwareTestbedBounds)."
    ),
    "reqBoundDelaySpreadWithin5Ms": (
        "This is a performance requirement on carriage-delay spread under competing background traffic "
        "(gapEETimingBudgetsNotSet). Bounding the nearest-rank 99th-percentile minus 50th-percentile "
        "carriage delay to 5 ms of wall-clock time over a judged run of at least 200 driving commands "
        "verifies that Ethernet traffic shaping or the direct route keeps queuing delay tight under "
        "bulk-burst and steady background flows while genuinely discounting up to two isolated single-packet "
        "host scheduling outliers on a non-PREEMPT_RT cloud VM kernel (gapEETimingHostJitterAndPreemptRt), "
        "while REQ-EE-016 caps every individual command at 20 ms and any unarrived command fails the metric. "
        "Comparing SC-EE-008 against the paired unshaped control run SC-EE-010 on the same host, build and "
        "competing-load profile confirms that the shaping discipline drives the separation "
        "(asmEETimingControlledLoadComparison). Unshaped control runs (SC-EE-010) and fault runs "
        "(SC-EE-012) are outside this bound; clock-offset injection in SC-EE-011 does not alter wall-clock "
        "carriage delay, so all runs of SC-EE-011 stay within it. Every figure holds for the software "
        "testbed on its host kernel only and makes no timing claim for hardware "
        "(asmEETimingSoftwareTestbedBounds)."
    ),
    "reqKeepNodeClockOffsetWithin5Ms": (
        "This is a performance requirement on node clock synchronization across the four compute nodes "
        "(gapEETimingBudgetsNotSet, eeClockSyncAllocationConcern). With the central computer network node's "
        "local node clock anchored to simulation time in every judged run, holding absolute clock offset "
        "within 5 ms of wall-clock time throughout the run bounds cumulative node clock drift across the run "
        "and ensures that worst-case observed command age under maximum path share (50 ms), maximum shaped "
        "carriage delay (20 ms) and +5 ms positive actuation-clock offset stays at 75 ms (25 ms below the "
        "100 ms validity bound), while worst-case -5 ms negative actuation-clock offset stays inside the "
        "-5 ms lower validity bound and worst-case consecutive command spacing stays at 170 ms of wall-clock "
        "time (180 ms even across a full 10 ms offset swing, below the 200 ms stop-response onset). Covering "
        "SC-EE-012 loss, repetition and corruption runs ensures clock drift cannot cause a false stop "
        "response after a repetition fault. Unshaped control runs (SC-EE-010), beyond-tolerance "
        "clock-offset-injection runs of SC-EE-011, link-loss runs and 300 ms link-delay runs of SC-EE-012 "
        "(where a severed or delayed link can perturb synchronization) are outside this bound. Phases 6 to 8 "
        "choose the System 1 synchronization mechanism across the four compute nodes separately from System "
        "2 controls (gapEETimingClockSyncModelOpen). Every figure holds for the software testbed on its host "
        "kernel only and makes no timing claim for hardware (asmEETimingSoftwareTestbedBounds)."
    ),
    "reqApplyValidCommandsUnderClockOffsetAndLoad": (
        "Preserves INC-EE-001 REQ-EE-006 under competing background traffic and distributed node clocks with "
        "bounded offset and clock drift. Under the valid driving command term, the actuation ECU evaluates "
        "command age against its own local node clock across [-5 ms, +100 ms] of simulation time so that "
        "bounded negative clock offset up to -5 ms does not cause false exclusion of a valid command while "
        "bounded positive offset up to +5 ms leaves 25 ms margin below 100 ms at maximum path share (50 ms) "
        "and maximum shaped carriage delay (20 ms). Applying commits each valid command upon arrival check "
        "without queued delay inside its carriage delay, keeping the check feasible on continuous 1:1 Linux "
        "wall-clock time. After a repetition fault in SC-EE-012, REQ-EE-014, REQ-EE-016 and REQ-EE-018 keep "
        "the next unaffected valid command within 170 ms and within bounded clock offset, so it is applied "
        "without entering the stop response. Once more than 200 ms of simulation time pass without a valid "
        "driving command reaching actuation, the stop response is due (REQ-EE-022) and no later command is "
        "applied; stating that 200 ms boundary directly in the statement aligns it with the criteria even "
        "while onset lies inside its (200 ms, 300 ms] tolerance. Every figure holds for the software testbed "
        "on its host kernel only and makes no timing claim for hardware and no safety claim "
        "(asmEETimingSoftwareTestbedBounds)."
    ),
    "reqPassDetectionPartsUnchangedUnderLoad": (
        "This is a design constraint preserving INC-EE-001 REQ-EE-007 and REQ-DRIVING-039 across the "
        "extended traffic-shaping and clock-synchronization elements. A shaping queue, zone-controller "
        "gateway or clock-handling module that re-stamps the command issue time, rewrites its sequence count "
        "or recomputes its check value would hide transit delay, competing-load aging, clock-offset "
        "violation or corruption from the actuation ECU. Because no test can distinguish a recomputed check "
        "value over unchanged fields from the original one, verification is by analysis of the Phase 8 "
        "realization and the records of SC-EE-010 to SC-EE-012. Makes no freedom-from-interference claim."
    ),
    "reqGiveOnlyLastValidCommandUnderLoad": (
        "Preserves INC-EE-001 REQ-EE-008 and the actuation share of REQ-MW-006 under unshaped competing load "
        "(SC-EE-010), beyond-tolerance clock-offset injection (SC-EE-011 holding +150 ms or -150 ms for the "
        "remainder of the run) and injected link faults (SC-EE-012). Any command whose check value does not "
        "hold, whose sequence count is not one more than the reference count, or whose issue time lies more "
        "than 100 ms before or more than 5 ms after the actuation ECU's local node clock at arrival is "
        "invalid and is never applied; the actuation ECU holds the steering angle and acceleration of the "
        "last valid command it applied, and gives nothing before applying the first. Applying an invalid "
        "command, a neutral control or an uncommanded value violates this requirement. No safety claim and "
        "no freedom-from-interference claim are made."
    ),
    "reqStartStopResponseAfter200MsUnderLoad": (
        "Preserves INC-EE-001 REQ-EE-009 and the vehicle-network share of REQ-DRIVING-028 under competing "
        "background traffic, node clock offset and link faults. At the inherited 100 ms command cadence, a "
        "command arriving at exactly 200 ms counts as within bound; under maximum shaped budgets (50 ms path "
        "share, 20 ms carriage delay under REQ-EE-016 and +-5 ms clock offset under REQ-EE-018), consecutive "
        "valid commands arrive at most 170 ms of wall-clock time apart (180 ms even across a 10 ms offset "
        "swing), so no fault-free shaped, direct-route, synchronized-clock or repetition-fault run triggers "
        "the stop response. Conversely, because REQ-EE-016 bounds unaffected commands at 20 ms in SC-EE-012 "
        "loss and corruption runs, a single loss or corruption leaves at least 230 ms between valid commands "
        "(30 ms past 200 ms), guaranteeing stop-response onset. The elapsed-absence timer at the actuation "
        "ECU counts elapsed local time since the last valid driving command arrived, independent of "
        "synchronized clock-offset steps, so a clock-offset step causes the stop response only after more "
        "than 200 ms pass without a valid driving command. Under beyond-tolerance clock-offset injection "
        "(SC-EE-011 holding +150 ms or -150 ms for the remainder of the run, leaving observed command age at "
        "least 50 ms past +100 ms or at least 75 ms below -5 ms even at maximum 70 ms transit delay), 300 ms "
        "link delay, loss, corruption or link loss (SC-EE-012), or sustained unshaped backbone congestion "
        "preventing any valid command from reaching actuation for more than 200 ms (SC-EE-010), the stop "
        "response starts from later than 200 ms to at most 300 ms of simulation time and holds until run "
        "end. Every figure holds for the software testbed on its host kernel only and makes no timing claim "
        "for hardware and no safety claim (asmEETimingSoftwareTestbedBounds)."
    ),
    "reqRecordTimedNetworkIdentity": (
        "Extends INC-EE-001 REQ-EE-010 so every paired unshaped and shaped verdict across SC-EE-008 to "
        "SC-EE-012 is bound reproducibly to the active route, topology, traffic-shaping configuration, clock "
        "configuration and build revision that ran. Recording the repository commit, source diff and SHA-256 "
        "digest of every timed network configuration file lets an independent engineer reproduce every file "
        "digest from source control, while recording external runtime settings verbatim binds settings "
        "supplied outside files and lets the judged run set confirm that paired SC-EE-008 and SC-EE-010 runs "
        "share the identical network build, topology and non-shaping configuration "
        "(asmEETimingControlledLoadComparison). The driving-command recording, competing-load profile, host "
        "kernel metadata, timestamp probes and evaluators belong to System 2 and are bound there "
        "(asmEETimingSoftwareTestbedBounds, gapEETimingTestbedOrchestrationOpen). Phase 8 names the timed "
        "network configuration files."
    ),
}

CRITERIA = {
    "reqTimedTopologyExtendsZonalRoutes": (
        "Met when inspection of the Phase 8 realization and the timed network configuration of each run of "
        "the run set shows one four-node zonal topology holding both routes, the Ethernet traffic-shaping "
        "elements on the Ethernet backbone and compute-node egress interfaces, and the node "
        "clock-synchronization elements of the timed vehicle network across all four compute nodes, separate "
        "from the clock controls of the software testbed."
    ),
    "reqTakeCommandsOnlyFromSCOREPath": (
        "Met when the run set is judged and, in each of its runs, every driving command observed on any "
        "element of the timed vehicle network was taken from the Eclipse S-CORE path at the command boundary "
        "interface."
    ),
    "reqIsolateActiveRouteAndBackgroundPath": (
        "Met when the run set is judged and, in each of its runs, every driving command observed on any "
        "element of the timed vehicle network traverses only the elements of the active route with zero "
        "driving commands observed on inactive-route elements or in the non-actuation zone, and every "
        "competing background traffic packet enters at the competing-load boundary interface and traverses "
        "only the background path with zero competing background traffic packets observed on the "
        "actuation-zone controller, the actuation-zone CAN FD bus, the direct CAN FD link or the actuation "
        "ECU."
    ),
    "reqCarryUnaffectedCommandsUnchanged": (
        "Met when the run set is judged and, in each run in which traffic shaping is active or the direct "
        "route is selected (SC-EE-008, SC-EE-009, SC-EE-011 and SC-EE-012), the driving commands reaching "
        "the actuation ECU, apart from those affected by a fault, are every driving command taken at the "
        "command boundary interface without those, each once, in its order and with all five parts "
        "unchanged."
    ),
    "reqCarryCompetingBackgroundTrafficAcrossBackbone": (
        "Met when the run set is judged and, in each run without Ethernet backbone link loss (SC-EE-008, "
        "SC-EE-009, SC-EE-010, SC-EE-011 and every run of SC-EE-012 other than Ethernet backbone link loss), "
        "at least 80% of the competing background traffic bytes offered at the competing-load boundary "
        "interface traverse the Ethernet backbone across the background path and reach the non-actuation "
        "boundary interface."
    ),
    "reqCarryCommandWithin20MsUnderShapedLoad": (
        "Met when the run set is judged and, in each run without a 300 ms delay fault in which traffic "
        "shaping is active or the direct route is selected (SC-EE-008, SC-EE-009, SC-EE-011 and loss, "
        "repetition, corruption and link-loss runs of SC-EE-012), every driving command taken at the command "
        "boundary interface that no fault affects reaches the actuation ECU with a carriage delay of at most "
        "20 ms of wall-clock time."
    ),
    "reqBoundDelaySpreadWithin5Ms": (
        "Met when the run set is judged and, in each fault-free run in which traffic shaping is active or "
        "the direct route is selected (SC-EE-008, SC-EE-009 and SC-EE-011), every driving command taken at "
        "the command boundary interface reaches the actuation ECU and the nearest-rank "
        "ninety-ninth-percentile minus fiftieth-percentile carriage delay across all driving commands of the "
        "run is at most 5 ms of wall-clock time."
    ),
    "reqKeepNodeClockOffsetWithin5Ms": (
        "Met when the run set is judged and, in each run without link loss, a 300 ms delay fault or "
        "clock-offset injection in which traffic shaping is active or the direct route is selected "
        "(SC-EE-008, SC-EE-009, synchronized-clock runs of SC-EE-011 and loss, repetition and corruption "
        "runs of SC-EE-012), the magnitude of the clock offset between each other compute node and the "
        "central computer network node remains at most 5 ms of wall-clock time throughout the run."
    ),
    "reqApplyValidCommandsUnderClockOffsetAndLoad": (
        "Met when the run set is judged and, in each of its runs, the actuation ECU applies each valid "
        "driving command that reaches it before the stop response starts and at most 200 ms of simulation "
        "time after the preceding valid driving command reached it, or after the run started when it is the "
        "first, upon arrival check without queued delay."
    ),
    "reqPassDetectionPartsUnchangedUnderLoad": (
        "Met when the run set is judged and analysis of the Phase 8 realization and the records of SC-EE-010 "
        "to SC-EE-012 shows, for every element of each route including traffic-shaping and "
        "clock-synchronization modules, that the element passes on the issue time, sequence count and check "
        "value of each driving command as received and computes none of them anew."
    ),
    "reqGiveOnlyLastValidCommandUnderLoad": (
        "Met when the run set is judged and, in each of its runs, what the actuation ECU gives the vehicle "
        "before the stop response starts is solely the steering angle and acceleration of the last valid "
        "driving command it applied, and nothing before it applies the first."
    ),
    "reqStartStopResponseAfter200MsUnderLoad": (
        "Met when the run set is judged and, in each of its runs in which more than 200 ms of simulation "
        "time pass with no valid driving command reaching the actuation ECU, the actuation ECU gives the "
        "vehicle the stop response from later than 200 ms and at most 300 ms of simulation time after the "
        "last valid driving command reached it, or after run start when none did, until run end, and applies "
        "no driving command reaching it after those 200 ms; and when no run of the run set starts the stop "
        "response at another time."
    ),
    "reqRecordTimedNetworkIdentity": (
        "Met when each run of the run set records its timed network identity before the timed vehicle "
        "network takes its first driving command; when the recorded active route matches the route traversed "
        "by the run's commands; when the hashed files match the timed network configuration files named in "
        "Phase 8; when checking out the named commit, applying the recorded source diff and hashing those "
        "files reproduces every recorded file digest; and when every recorded external runtime setting "
        "matches the verbatim runtime setting applied to the run."
    ),
}

TERMS_COMMENT = "termsOfTheTimedVehicleNetworkRequirements"
TERMS_INTRO = (
    "Terms of the requirements of the timed vehicle network below, which the needs above use in the same "
    "sense."
)
TERM_DEFINITIONS = {
    "Timed vehicle network": (
        "the system of interest that the charter declares: the reused INC-EE-001 four-node zonal "
        "vehicle-network topology (network side of the central computer, Ethernet backbone, two zone "
        "controllers, CAN FD bus of each zone, direct CAN FD link and actuation ECU) extended with Ethernet "
        "traffic shaping, priority queuing and node clock synchronization across the four compute nodes."
    ),
    "Compute node": (
        "one of the four nodes of the timed vehicle network: the network side of the central computer, "
        "either zone controller or the actuation ECU."
    ),
    "Element": (
        "a compute node or a link of the timed vehicle network: the network side of the central computer, a "
        "zone controller or the actuation ECU, or the Ethernet backbone, a CAN FD bus or the direct CAN FD "
        "link."
    ),
    "Four-node zonal topology": (
        "the reused INC-EE-001 arrangement of elements: one central computer network node, two zone "
        "controllers acting as gateways between the Ethernet backbone and Controller Area Network Flexible "
        "Data-Rate (CAN FD), one Ethernet backbone between the central computer and the zone controllers, "
        "one CAN FD bus in each zone, and one direct CAN FD link from the central computer to the actuation "
        "ECU bypassing both zone controllers."
    ),
    "Route": (
        "the way of a driving command from the command boundary interface to the actuation ECU: the "
        "zone-controller route passes the central computer network node, the Ethernet backbone, the "
        "actuation-zone controller and the actuation-zone CAN FD bus; the direct route passes the central "
        "computer network node and the direct CAN FD link. The elements of a route are those it passes and "
        "the actuation ECU."
    ),
    "Active route": (
        "the route selected for a run, either the zone-controller route or the direct route."
    ),
    "Command boundary interface": (
        "the interface on the central computer at which the timed vehicle network takes each driving command "
        "from the path that carries it there."
    ),
    "Competing-load boundary interface": (
        "the interface on the central computer network side at which the timed vehicle network receives "
        "competing background traffic from external vehicle-domain applications."
    ),
    "Non-actuation boundary interface": (
        "the interface at which competing background traffic leaves the timed vehicle network toward its "
        "non-actuation destination via the Ethernet backbone and non-actuation zone, separate from the "
        "actuation output to the vehicle."
    ),
    "Background path": (
        "the path of competing background traffic from the competing-load boundary interface across the "
        "central computer network node, the Ethernet backbone and the non-actuation zone to the "
        "non-actuation boundary interface, excluding the actuation-zone controller, the actuation-zone CAN "
        "FD bus, the direct CAN FD link and the actuation ECU."
    ),
    "Take": (
        "receive a driving command at the command boundary interface at the simulation time and wall-clock "
        "time at which the path that carries it there gives it."
    ),
    "Carry": (
        "deliver a driving command from the command boundary interface to the actuation ECU once, in its "
        "order and with all five parts unchanged."
    ),
    "Actuation ECU": (
        "the Electronic Control Unit (ECU) compute node on the actuation-zone CAN FD bus, at the end of both "
        "routes, that checks and applies driving commands to the vehicle."
    ),
    "Vehicle": (
        "the subject vehicle that the actuation ECU drives, modeled by the virtual vehicle of the software "
        "testbed."
    ),
    "Driving command": (
        "a steering and acceleration command in the 24-byte baseline form of INC-DRIVING-002 and INC-EE-001 "
        "with five parts: a steering angle in degrees, positive to the left; an acceleration in m/s², "
        "negative when it decelerates; an issue time in seconds of simulation time; a sequence count, an "
        "unsigned 32-bit count starting at 1 in each run; and a check value, the 32-bit Cyclic Redundancy "
        "Check (CRC-32) over the other parts. The check value holds when it equals the CRC-32 over the other "
        "parts as they reach the actuation ECU."
    ),
    "Detection parts": (
        "the issue time, the sequence count and the check value of a driving command, which reveal a delay, "
        "a loss or a repetition, and a corruption."
    ),
    "Competing background traffic": (
        "bulk-burst and steady non-actuation Ethernet traffic flows offered at the competing-load boundary "
        "interface and carried across the background path alongside the driving command stream."
    ),
    "Carriage delay": (
        "the elapsed wall-clock time from the instant the timed vehicle network takes a driving command at "
        "the command boundary interface to the instant the actuation ECU finishes receiving and checking "
        "that command, including committing it to the vehicle output when applied."
    ),
    "Ninety-ninth-percentile minus fiftieth-percentile carriage delay": (
        "the difference between the nearest-rank 99th-percentile and nearest-rank 50th-percentile carriage "
        "delay computed across all driving commands taken in a fault-free run, measuring queuing-delay "
        "spread while discounting isolated single-packet host outliers; the metric requires every driving "
        "command taken in that run to reach the actuation ECU."
    ),
    "Local node clock": (
        "the clock read by a compute node on the simulation-time epoch; in every judged run, the central "
        "computer network node's local node clock equals simulation time, while the other three compute "
        "nodes track it through node clock synchronization except during clock-offset injection."
    ),
    "Clock offset": (
        "the signed difference between the local node clock of a compute node and the local node clock of "
        "the central computer network node at the same wall-clock instant."
    ),
    "Clock-offset injection": (
        "a System 2 disturbance that offsets the local node clock of the actuation ECU relative to the "
        "central computer network node by +150 ms or -150 ms and holds that offset for the remainder of the "
        "run during a beyond-tolerance run of SC-EE-011."
    ),
    "Simulation time": (
        "the time of the virtual vehicle in seconds, advancing at 1:1 with host wall-clock time during each "
        "judged run; the issue time of each driving command counts on it."
    ),
    "Wall-clock time": (
        "elapsed time measured on the host testbed's monotonic clock and kernel packet timestamps in seconds "
        "or milliseconds; every carriage-delay, delay-variation and clock-offset figure holds for the "
        "software testbed on its host kernel only."
    ),
    "Run": (
        "one execution of the timed vehicle network on one active route of one scenario, from the first "
        "driving command given at the command boundary interface until 100 ms of simulation time after the "
        "last driving command given there."
    ),
    "Fault": (
        "a disturbance injected from outside the timed vehicle network on one link of the active route that "
        "causes a driving command loss, a 300 ms in-order delay on that link, a repetition, a part "
        "corruption or a link loss for the remainder of the run. A fault affects only the lost, repeated, "
        "corrupted or delayed command, each command on the link when link loss occurs and each command given "
        "to the link while it is down; a command that waits behind a delayed command is unaffected by the "
        "fault even though its carriage delay increases. A defect of an element is no fault."
    ),
    "Judged run": (
        "a run of at least 200 driving commands (at least 20 s of simulation time at 100 ms cadence) in "
        "which the path to the command boundary interface gives each driving command there at most 50 ms of "
        "simulation time after its issue time, simulation time advances at 1:1 with wall-clock time, the "
        "central computer network node's local node clock equals simulation time, and the competing "
        "background traffic profile runs as configured."
    ),
    "Run set": (
        "the paired test campaign across SC-EE-008 to SC-EE-012: on the zone-controller route, a shaped "
        "competing-load run (SC-EE-008) paired on the same host, build, topology and competing-load profile "
        "with an unshaped control run (SC-EE-010) differing only in whether Ethernet traffic shaping is "
        "active; on the direct route, a concurrent-backbone-load run (SC-EE-009); on each route under shaped "
        "competing load (zone-controller route) or concurrent backbone load (direct route), a "
        "synchronized-clock run under bounded node clock drift without clock-offset injection and "
        "beyond-tolerance clock-offset-injection runs holding +150 ms and -150 ms for the remainder of the "
        "run (SC-EE-011); and on each route under shaped competing load (zone-controller route) or "
        "concurrent backbone load (direct route), a run for each of loss, 300 ms delay, repetition, "
        "corruption and link loss on each link of the active route (SC-EE-012). The run set is judged when "
        "every run in it is a judged run and the recorded timed network identities of the paired SC-EE-008 "
        "and SC-EE-010 runs match in commit, source diff and non-shaping configuration digests."
    ),
    "Reference count": (
        "the highest sequence count among driving commands that reached the actuation ECU earlier in the run "
        "with a check value that holds; it is 0 at the start of each run."
    ),
    "Valid driving command": (
        "a driving command that reaches the actuation ECU with a check value that holds, a sequence count "
        "one more than the reference count, and an issue time that is a finite number neither more than "
        "100 ms of simulation time before nor more than 5 ms of simulation time after the actuation ECU's "
        "local node clock at arrival. A corruption that leaves the check value holding is judged by its "
        "sequence count and issue time alone: the bound of the check value."
    ),
    "Apply": (
        "commit a valid driving command's steering angle and acceleration to the vehicle output at the "
        "actuation ECU upon arrival check without queued delay (within its carriage delay), and hold them as "
        "the output of the actuation ECU until it gives others."
    ),
    "Stop response": (
        "from its start until the run ends, the actuation ECU gives the vehicle a deceleration of 4 m/s², "
        "within the tolerance of REQ-DRIVING-020, and the steering angle of the last valid driving command "
        "it applied, or 0° when it applied none (after REQ-DRIVING-020 to REQ-DRIVING-022 and REQ-EE-009)."
    ),
    "Timed network configuration": (
        "every file and parameter setting that defines the four-node zonal topology, active route, "
        "traffic-shaping configuration, clock configuration and software of each element of the timed "
        "vehicle network."
    ),
    "Timed network identity": (
        "the active route of the run; the DE4SDV repository commit and source diff from which the timed "
        "vehicle network software and timed network configuration were built; the Secure Hash Algorithm "
        "256-bit (SHA-256) digest of each file of the timed network configuration; and every runtime setting "
        "read from outside a file, including traffic-shaping and clock configuration, verbatim."
    ),
}
TERM_INFLECTIONS = {
    "Take": ("takes", "taking", "taken"),
    "Carry": ("carries", "carried", "carrying"),
    "Apply": ("applies", "applied", "applying"),
}

STATEMENT_TERMS = {
    "REQ-EE-011": ("Timed vehicle network", "Route", "Element", "Compute node", "Four-node zonal topology"),
    "REQ-EE-012": ("Timed vehicle network", "Take", "Driving command"),
    "REQ-EE-013": (
        "Run",
        "Timed vehicle network",
        "Driving command",
        "Element",
        "Active route",
        "Competing background traffic",
        "Background path",
    ),
    "REQ-EE-014": (
        "Run",
        "Route",
        "Timed vehicle network",
        "Carry",
        "Driving command",
        "Fault",
        "Command boundary interface",
        "Actuation ECU",
    ),
    "REQ-EE-015": (
        "Run",
        "Timed vehicle network",
        "Competing background traffic",
        "Competing-load boundary interface",
        "Background path",
        "Non-actuation boundary interface",
    ),
    "REQ-EE-016": (
        "Run",
        "Fault",
        "Route",
        "Timed vehicle network",
        "Carriage delay",
        "Driving command",
        "Wall-clock time",
    ),
    "REQ-EE-017": (
        "Run",
        "Fault",
        "Route",
        "Timed vehicle network",
        "Ninety-ninth-percentile minus fiftieth-percentile carriage delay",
        "Driving command",
        "Wall-clock time",
    ),
    "REQ-EE-018": (
        "Run",
        "Fault",
        "Clock-offset injection",
        "Route",
        "Timed vehicle network",
        "Clock offset",
        "Compute node",
        "Wall-clock time",
    ),
    "REQ-EE-019": (
        "Simulation time",
        "Valid driving command",
        "Actuation ECU",
        "Stop response",
        "Timed vehicle network",
        "Apply",
    ),
    "REQ-EE-020": ("Timed vehicle network", "Detection parts", "Driving command", "Actuation ECU", "Element"),
    "REQ-EE-021": ("Stop response", "Timed vehicle network", "Vehicle", "Actuation ECU", "Valid driving command", "Apply"),
    "REQ-EE-022": (
        "Simulation time",
        "Valid driving command",
        "Actuation ECU",
        "Timed vehicle network",
        "Stop response",
        "Run",
    ),
    "REQ-EE-023": ("Timed vehicle network", "Timed network identity", "Take", "Driving command", "Run"),
}

GAP_COMMENTS = {
    "timingBudgetsFixedInPhase5": (
        (f"{FRAMING_PACKAGE}::gapEETimingBudgetsNotSet",),
        "What phase 5 fixes of this gap, and what stays open. Fixed: at least 80% competing "
        "background traffic byte carriage across the Ethernet backbone (REQ-EE-015), 20 ms wall-clock "
        "carriage delay ceiling including actuation check (REQ-EE-016), 5 ms wall-clock nearest-rank "
        "99th-percentile minus 50th-percentile carriage-delay spread over at least 200 driving commands "
        "(REQ-EE-017), 5 ms wall-clock absolute node clock-offset magnitude bound across the four compute "
        "nodes with central-computer local node clock anchored to simulation time (REQ-EE-018), distributed "
        "local-clock command-age validity window [-5 ms, +100 ms] of simulation time (REQ-EE-019 and "
        "REQ-EE-021), beyond-tolerance clock-offset-injection test points holding +150 ms or -150 ms for the "
        "remainder of the run (SC-EE-011), and preserved > 200 ms to <= 300 ms simulation-time stop-response "
        "onset (REQ-EE-022) at the inherited 100 ms command cadence. Open, for phases 6 to 8 and the host "
        "readiness probe: concrete System 1 traffic-shaping discipline and background traffic classes "
        "(gapEETimingShapingMechanismOpen), System 1 node clock-synchronization mechanism "
        "(gapEETimingClockSyncModelOpen), exact judged stream slice length of at least 200 commands "
        "confirmed in Phase 10, and readiness-probe verification on the target non-PREEMPT_RT kernel before "
        "Phase 10; any budget revision after the readiness probe requires an explicit owner decision.",
    ),
    "timedTestbedObligationsOfPhase5": (
        (
            f"{FRAMING_PACKAGE}::gapEETimingHostJitterAndPreemptRt",
            f"{FRAMING_PACKAGE}::gapEETimingTestbedOrchestrationOpen",
        ),
        "What the criteria of phase 5 ask of System 2, whose testbed is not chosen: each is an obligation of "
        "the verification environment and none a criterion of the timed vehicle network. The testbed "
        "advances simulation time at 1:1 with host wall-clock time during each judged run and anchors the "
        "central computer network node's local node clock to simulation time so wall-clock queuing delays "
        "and simulation-time command ages share one epoch and scale. Command-stream replay feeds at least "
        "200 driving commands (at least 20 s of simulation time at 100 ms cadence, up to the full "
        "562-command SHA-256-bound INC-DRIVING-002 recording, exact slice confirmed in Phase 10) from "
        "sequence count 1 into the Eclipse S-CORE path; a run where the path misses its 50 ms share to the "
        "command boundary interface is reported with what it missed, gets no verdict and is re-run, with "
        "both runs reported. The competing background traffic generator offers identical bulk-burst and "
        "steady non-actuation Ethernet flows at the competing-load boundary interface across paired shaped "
        "(SC-EE-008) and unshaped (SC-EE-010) runs on the same host kernel "
        "(asmEETimingControlledLoadComparison), sized with a run-average offered rate within Ethernet "
        "backbone link capacity so at least 80% byte carriage stays physically feasible in both runs "
        "while transient bulk bursts induce measurable unshaped queuing degradation over the shaped run "
        "rather than a vacuous light-load pass, with sustained unshaped congestion bursts timed at least "
        "500 ms before run end when stop-response onset is judged. System 2 "
        "captures kernel or software packet timestamps (such as SO_TIMESTAMPING) and host scheduling-noise "
        "telemetry beside the paired comparison to separate host outliers from queuing-discipline delay "
        "(gapEETimingHostJitterAndPreemptRt), and applies bounded node clock drift during the "
        "synchronized-clock run of SC-EE-011 without injecting a clock offset. Fault injection (SC-EE-012) "
        "and beyond-tolerance clock-offset injection (holding +150 ms or -150 ms for the remainder of the "
        "run in SC-EE-011) act after the first valid driving command and at least 500 ms of simulation time "
        "before run end, holding delayed commands for 300 ms in order. Open: testbed orchestration choice "
        "(gapEETimingTestbedOrchestrationOpen), host readiness probe, and non-PREEMPT_RT kernel separability "
        "(gapEETimingHostJitterAndPreemptRt).",
    ),
}

HEADER_PHASE5_PARAGRAPH = (
    "Phase 5: thirteen requirements (REQ-EE-011 to REQ-EE-023) derived from the four Phase 4 needs and "
    "preserving INC-EE-001 command-path properties (REQ-EE-001 to REQ-EE-010, after REQ-MW-006, "
    "REQ-DRIVING-028 and REQ-DRIVING-039) within the framing scope cap of at most thirteen requirements "
    "(owner decision of 2026-12-01 raising the proposal cap from ten so every obligation stays singular "
    "with clean Rule 5 isolation and separate verdicts). Each requirement has one subject, the timed "
    "vehicle network, one DerivesFromNeed link, one verification method and explicit success criteria. "
    "Concrete timing budgets and stream floors set here with explicit time domains: at least 80% "
    "competing background traffic byte carriage across the Ethernet backbone (REQ-EE-015), 20 ms "
    "wall-clock carriage delay ceiling including actuation check (REQ-EE-016), 5 ms wall-clock "
    "nearest-rank 99th-minus-50th-percentile carriage-delay spread over at least 200 driving commands "
    "(REQ-EE-017), 5 ms wall-clock node clock-offset magnitude bound across the four compute nodes with "
    "the central computer local node clock anchored to simulation time (REQ-EE-018), distributed "
    "local-clock command-age validity window [-5 ms, +100 ms] of simulation time (REQ-EE-019 and "
    "REQ-EE-021), beyond-tolerance clock-offset-injection test points holding +150 ms or -150 ms for the "
    "remainder of the run (SC-EE-011), and preserved > 200 ms to <= 300 ms simulation-time stop-response "
    "onset (REQ-EE-022). The comment on gapEETimingBudgetsNotSet records what Phase 5 fixes and what "
    "stays open, and the comment on gapEETimingHostJitterAndPreemptRt and "
    "gapEETimingTestbedOrchestrationOpen records System 2 obligations. Rule 5 of the increment workflow "
    "makes a requirement core when its subject has no link and it has none. Phase 3 records no feature "
    "candidate for the timed vehicle network and leaves scope admission open. Phase 9 therefore leaves "
    "eeTimedVehicleNetworkSystem unlinked as common-candidate content and claims no member. Only "
    "REQ-EE-012 names the Eclipse S-CORE path, so Phase 9 links it to eclipseSCORE in Rule 5's "
    "dependency form. The other twelve requirements stay source-neutral and carry no feature link of "
    "their own."
)
FULL_HEADER_PARAGRAPHS = (
    HEADER_TITLE,
    HEADER_INTRO,
    HEADER_REASONS,
    HEADER_PHASE5_PARAGRAPH,
    HEADER_NON_CLAIM,
)

CONCERN = "eeNetworkTimingRequirementTraceConcern"
CONCERN_HOLDERS = [("reviewer", "OpenSourceReviewer"), ("verificationEngineer", "VerificationEngineer")]
CONCERN_DOC = (
    "Verification engineers and open-source reviewers need each requirement of the timed zonal vehicle "
    "network traced to the need it derives from. Each entry shows source, rationale, verification "
    "method and success criteria to judge Phase 4 need coverage and verifiability. No concern of the "
    "framing names this table. eeTimingVerdictConcern asks for a measured pass or fail verdict for each "
    "requirement on both routes. Those verdicts cover paired competing-load and clock-offset conditions, "
    "and this table gives those requirements."
)

VIEW = "eeNetworkTimingRequirementsView"
VIEWPOINT_USAGE = "selectedRequirementDefinitionViewpoint"
VIEWPOINT = "SystemRequirementDefinitionViewpoint"
MAX_ROW_HEIGHT = 500
COLUMNS = (
    ("ID", "CT::reqId"),
    ("Requirement", "CT::declaredName"),
    ("Statement", "constraintLanguage"),
    ("Source", "source"),
    ("Rationale", "rationale"),
    ("Method", "verificationMethod"),
    ("Criteria", "successCriteria"),
)

GUIDE_HEADING = "## Requirements (Phase 5)"
GUIDE_STATUS_NEW = '**Status: Phases 0 to 10 (framing through variability configuration and Phase 10 verification and evidence, slices 10a and 10b), proposal.** Bounded software-virtual verification evidence for `EE-CONFIG-002` is retained from campaign `ee-timed-c2-20261206` at commit `eb23f669` (`EVID-EE-020` to `EVID-EE-045`, 13/13 pass under independent V&V audit). No operational validation, hardware timing claim, safety claim, compliance claim or product-line admission exists in this slice.'
GUIDE_STATUS_OLD = (
    "**Status: Phase 0 framing, Phase 1 concerns, Phase 2 operational context, Phase 3 capability "
    "classification and Phase 4 stakeholder needs, proposal.**"
)
GUIDE_FRAME_BULLET = (
    f"[SysML stakeholder needs and requirements]({GUIDE_MODEL_LINK}): Phase 4 stakeholder needs "
    "(`NEED-EE-004` to `NEED-EE-007`) and planned stakeholder reviews (`SC-EE-013` to `SC-EE-016`). It "
    "also holds Phase 5 requirements (`REQ-EE-011` to `REQ-EE-023`), derivations and table views."
)
GUIDE_NEXT_NEW = 'Phase 10 (slices 10a and 10b) sits in `DE4SDV_EENetworkTimingVerificationEvidence` with `VC-EE-011` to `VC-EE-023` and `EVID-EE-020` to `EVID-EE-045`. Those 26 records come from campaign `ee-timed-c2-20261206` at commit `eb23f669`, and `REQ-EE-011` to `REQ-EE-023` carry `VVStatus::Completed`. The next model obligation is **Phase 11**: the baseline decision, gap dispositions and lifecycle admission judgment (`incrementHasBaselineDecision`, `baselineDecisionStatesDisposition` and `openGapStatesDisposition`).'
GUIDE_NEXT_OLD = "The next model obligation is **Phase 5**"

GUIDE_NON_CLAIM_SENTENCES = (
    "Every measured wall-clock delay, spread and clock-offset limit holds for the software testbed on its "
    "host kernel only.",
    "Those limits make no hardware timing, safety, freedom-from-interference, compliance or product-line "
    "admission claim.",
)
GUIDE_PARAGRAPHS = (
    f"The [requirements]({GUIDE_MODEL_LINK}) state what the timed zonal vehicle network shall do and how "
    "each obligation is verified. Each has one subject, the timed vehicle network, and derives from one "
    "Phase 4 need via `DerivesFromNeed`. Each carries one verification method and explicit success "
    "criteria. They derive from `NEED-EE-004` to `NEED-EE-007` and preserve `INC-EE-001` command-path "
    "properties (`REQ-EE-001` to `REQ-EE-010`, after `REQ-MW-006`, `REQ-DRIVING-028` and "
    "`REQ-DRIVING-039`). They stay within the framing scope cap of at most thirteen requirements. An "
    "owner decision of 2026-12-01 raised that proposal cap from ten so every obligation stays singular "
    f"with clean Rule 5 isolation and separate verdicts. {' '.join(GUIDE_NON_CLAIM_SENTENCES)}",
    "Eight Phase 5 decisions fix the scope cap, timing budgets, validity margins and testbed obligations "
    "recorded in the requirements and gap comments:",
    "A comment about `gapEETimingBudgetsNotSet` records what Phase 5 fixes and what stays open for "
    "Phases 6 to 8 and the host readiness probe. A comment about `gapEETimingHostJitterAndPreemptRt` "
    "and `gapEETimingTestbedOrchestrationOpen` records what the criteria ask of System 2. "
    "`tests/test_ee_network_timing_requirements.py` pins the requirements, derivations, terms, gap "
    "comments and table view. The Phase 5 gates check that each requirement has a statement, one subject, "
    "a `DerivesFromNeed` link and one verification method. Review judges whether the requirements are the "
    "right ones.",
)

GUIDE_BULLETS = {
    "REQ-EE-011": (
        "one four-node zonal topology holding the zone-controller route and the direct route. It includes "
        "Ethernet traffic-shaping elements on the Ethernet backbone and compute-node egress interfaces. It "
        "also includes node clock-synchronization elements on each of the four compute nodes. From "
        "`NEED-EE-004`, by inspection; a design constraint."
    ),
    "REQ-EE-012": (
        "driving commands taken only from the Eclipse S-CORE path. From `NEED-EE-004`, by test; a design "
        "constraint."
    ),
    "REQ-EE-013": (
        "driving commands confined to the elements of the active route and competing background traffic "
        "confined to the background path. From `NEED-EE-004`, by test; a design constraint."
    ),
    "REQ-EE-014": (
        "each driving command unaffected by a fault carried once, in order and unchanged from the command "
        "boundary interface to the actuation ECU. Applies in shaped or direct-route runs, including "
        "`SC-EE-012`. From `NEED-EE-004`, by test; functional."
    ),
    "REQ-EE-015": (
        "at least 80% of offered competing background traffic bytes carried from the competing-load "
        "boundary interface across the background path to the non-actuation boundary interface. Applies in "
        "every run without Ethernet backbone link loss. From `NEED-EE-004`, by test; functional."
    ),
    "REQ-EE-016": (
        "carriage delay of each unaffected driving command, including actuation check, within 20 ms of "
        "wall-clock time. Applies in runs without a 300 ms delay fault when traffic shaping is active or "
        "on the direct route. From `NEED-EE-004`, by test; a performance requirement."
    ),
    "REQ-EE-017": (
        "nearest-rank 99th-percentile minus 50th-percentile carriage delay within 5 ms of wall-clock time "
        "over at least 200 commands. Applies in fault-free runs when traffic shaping is active or on the "
        "direct route. From `NEED-EE-004`, by test; a performance requirement."
    ),
    "REQ-EE-018": (
        "node clock offset between each other compute node and the central computer network node within "
        "5 ms in magnitude of wall-clock time. Applies in shaped or direct-route runs without link loss, "
        "a 300 ms delay fault or clock-offset injection. From `NEED-EE-005`, by test; a performance "
        "requirement."
    ),
    "REQ-EE-019": (
        "each valid driving command applied at the actuation ECU upon arrival check without queued delay. "
        "Uses local-clock validity [-5 ms, +100 ms] of simulation time. Applies until more than 200 ms of "
        "simulation time pass without a valid driving command or the stop response starts. From "
        "`NEED-EE-005`, by test; functional."
    ),
    "REQ-EE-020": (
        "each element passes on the issue time, sequence count and check value of every driving command as "
        "received without computing any anew. From `NEED-EE-006`, by analysis; a design constraint."
    ),
    "REQ-EE-021": (
        "until the stop response starts, the actuation ECU gives the vehicle only the last valid driving "
        "command it applied. That output holds its steering angle and acceleration. From `NEED-EE-006`, "
        "by test; functional."
    ),
    "REQ-EE-022": (
        "stop response onset at the actuation ECU later than 200 ms and at most 300 ms of simulation time. "
        "Measured from last valid arrival or run start once more than 200 ms pass with no valid driving "
        "command reaching actuation. From `NEED-EE-006`, by test; functional."
    ),
    "REQ-EE-023": (
        "timed network identity recorded before taking the first driving command of each run, separating "
        "source-reproducible file digests from verbatim runtime settings. This enables judged run-set "
        "build parity across paired `SC-EE-008` and `SC-EE-010` runs. From `NEED-EE-007`, by test; "
        "functional."
    ),
}

GUIDE_METHOD = {"inspect": "by inspection", "analyze": "by analysis", "test": "by test"}
GUIDE_KIND = {
    "design constraint": "a design constraint",
    "performance": "a performance requirement",
    "functional": "functional",
}

GUIDE_DECISIONS = (
    "**Scope-cap expansion (2026-12-01):** raising the proposal cap from ten to thirteen requirements "
    "keeps every obligation singular. It restores functional command carriage (`REQ-EE-014`) across "
    "`SC-EE-012` and non-starved competing background traffic carriage (`REQ-EE-015`, at least 80% of "
    "offered bytes). It keeps `REQ-EE-012` as the sole Eclipse S-CORE ingress constraint under Rule 5 "
    "while `REQ-EE-013` path isolation remains source-neutral.",
    "**Time-domain binding and clock epoch:** carriage delay (`REQ-EE-016`), delay spread (`REQ-EE-017`) "
    "and node clock offset (`REQ-EE-018`) count in host wall-clock time. Carriage delay covers receipt, "
    "check and output commit. Command issue time, age validity (`REQ-EE-019`, `REQ-EE-021`) and "
    "stop-response onset (`REQ-EE-022`) count in simulation time. System 2 advances simulation time at "
    "1:1 with wall-clock time. It anchors the central computer network node's local node clock to "
    "simulation time in every judged run.",
    "**Carriage delay, spread estimator and stream length:** `REQ-EE-016` tightens the unloaded 50 ms "
    "share of `INC-EE-001` `REQ-EE-005` to a 20 ms wall-clock ceiling. That ceiling also covers "
    "unaffected commands in `SC-EE-012` loss, repetition, corruption and link-loss runs. `REQ-EE-017` "
    "sets a 5 ms wall-clock nearest-rank 99th-minus-50th-percentile spread over at least 200 driving "
    "commands (`>= 20 s` at 10 Hz). That budget leaves 30 ms of headroom below the 100 ms age bound and "
    "discounts up to two isolated non-PREEMPT_RT host outliers. It fails on any unarrived command and "
    "pairs against unshaped `SC-EE-010`.",
    "**Distributed node clock-offset budget, drift and validity window:** `REQ-EE-018` holds absolute "
    "node clock offset within 5 ms in magnitude of wall-clock time throughout the run. That bound limits "
    "cumulative node clock drift. It keeps worst-case observed age at 75 ms (`<= 100 ms`) and prevents "
    "negative offsets up to `-5 ms` from causing false command exclusion. It also keeps maximum "
    "consecutive command spacing at 170 ms of wall-clock time (180 ms across a 10 ms offset swing, "
    "`< 200 ms` stop-response onset).",
    "**Beyond-tolerance clock offsets and fault margins:** `SC-EE-011` holds `+150 ms` and `-150 ms` "
    "clock offsets for the remainder of the run. Those offsets stay clear of `[-5 ms, +100 ms]` even at "
    "maximum 70 ms transit delay. They stay at least 50 ms past `+100 ms` and 75 ms below `-5 ms`. "
    "`REQ-EE-016` guarantees at least 230 ms across a single loss or corruption in `SC-EE-012`, and "
    "`SC-EE-012` holds delayed commands for 300 ms. Faults, clock offsets and sustained `SC-EE-010` "
    "bursts act at least 500 ms before run end, with each run ending 100 ms after the last command. That "
    "spacing ensures deterministic stop-response onset later than 200 ms and at most 300 ms on every "
    "clock.",
    "**Monotonic elapsed-absence timer:** the actuation ECU counts the `> 200 ms` stop-response absence "
    "window on elapsed local time independent of synchronized clock-offset steps. A clock-offset step "
    "therefore causes the stop response only after more than 200 ms pass without a valid driving "
    "command.",
    "**Preserved `INC-EE-001` detection, soundness and stop response:** `REQ-EE-020` preserves "
    "detection-part pass-through by analysis across `SC-EE-010` to `SC-EE-012`. `REQ-EE-021` preserves "
    "output soundness (only last valid command applied). `REQ-EE-022` preserves the 4 m/s² deceleration "
    "and held-steering (or 0°) stop response after `REQ-DRIVING-020` to `REQ-DRIVING-022` and "
    "`REQ-DRIVING-028`.",
    "**Reviewer-question concerns and Rule 5 variability:** all five Phase 1 reviewer-question concerns "
    "map into Phase 5 requirements (`REQ-EE-011` to `REQ-EE-022`). Only `REQ-EE-012` names the Eclipse "
    "S-CORE path, so Phase 9 links only `REQ-EE-012` to `eclipseSCORE`. The other twelve requirements "
    "stay source-neutral and carry no feature link of their own.",
)


def _raw() -> str:
    assert MODEL.is_file(), "phase 5 of INC-EE-002 needs the needs-and-requirements model"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", text).split())


def _short(name: str) -> str:
    return REQUIREMENTS[name][0]


def _requirement(name: str) -> str:
    short, _need, kind, _method = REQUIREMENTS[name]
    return braced_body(_raw(), f"requirement <'{short}'> {name} : {kind}")


def _attribute(body: str, attribute: str) -> str:
    match = re.search(rf'\battribute\s+:>>\s+{attribute}\s*=\s*"([^"]*)"\s*;', body)
    assert match, f"missing {attribute}"
    return match.group(1)


def _statement(body: str) -> str:
    match = re.search(r'\brequire\s+constraint\s+statement\s*\{\s*language\s+"English"\s*/\*(.*?)\*/\s*\}', body, re.S)
    assert match, "missing the English require constraint statement"
    return _flat(match.group(1))


def _texts(name: str) -> dict[str, str]:
    body = _requirement(name)
    return {
        "statement": _statement(body),
        "source": _attribute(body, "source"),
        "rationale": _attribute(body, "rationale"),
        "criteria": _attribute(body, "successCriteria"),
    }


def _terms_comment() -> str:
    matches = re.findall(rf"\bcomment\s+{TERMS_COMMENT}\s*/\*(.*?)\*/", _raw(), re.S)
    assert len(matches) == 1, "one comment defines the terms of the timed vehicle network requirements"
    return matches[0]


def _used_terms(text: str) -> set[str]:
    """Longest-match defined terms used in text (e.g. 'the timed vehicle network' matches Timed vehicle network)."""
    low = text.lower()
    found = []
    for head in TERM_DEFINITIONS:
        for form in (head.lower(), head.lower() + "s") + TERM_INFLECTIONS.get(head, ()):
            found += [(m.start(), m.end(), head) for m in re.finditer(rf"\b{re.escape(form)}\b", low)]
    taken: list[tuple[int, int]] = []
    used: set[str] = set()
    for start, end, head in sorted(found, key=lambda item: item[0] - item[1]):
        if all(end <= first or start >= last for first, last in taken):
            taken.append((start, end))
            used.add(head)
    return used


def _columns(body: str) -> list[str]:
    return re.findall(r"\bview\s+(\w+)\s*:>\s*columnViews\s*\{", body)


def _column(body: str, column: str) -> str:
    return braced_body(body, f"view {column} :> columnViews")


def _guide_section(guide: str, heading: str) -> str:
    matches = re.findall(rf"(?ms)^{re.escape(heading)}\n(.*?)(?=^## |\Z)", guide)
    assert len(matches) == 1, f"expected one '{heading}' section"
    return matches[0]


def test_the_requirements_are_exactly_the_thirteen_of_phase_5_in_order() -> None:
    declared = REQUIREMENT_PATTERN.findall(_code())
    assert declared == [(short, name, kind) for name, (short, _need, kind, _method) in REQUIREMENTS.items()]
    assert len(declared) <= SCOPE_CAP, "the charter's scope cap: at most thirteen requirements"
    assert [short for short, _name, _kind in declared] == [f"REQ-EE-{n:03d}" for n in range(11, 11 + len(declared))], \
        "REQ-EE-011 onward, without a gap, in order"


def test_each_requirement_has_its_subject_one_statement_and_its_attributes() -> None:
    for name, (_short, _need, _kind, method) in REQUIREMENTS.items():
        body = _requirement(name)
        code = strip_comments(body)
        assert not re.search(r"\bdoc\b", code), f"{name} puts doc inside requirement body"
        lines = [line.strip() for line in code.splitlines() if line.strip()]
        assert lines[0] == SUBJECT_LINE, (name, lines[0])
        assert len(lines) == 7, f"{name}: unexpected member count ({len(lines)}): {lines}"
        assert re.fullmatch(r'require\s+constraint\s+statement\s*\{\s*language\s+"English"\s*\}', lines[1]), name
        assert lines[2].startswith('attribute :>> source = "') and lines[2].endswith('";'), name
        assert lines[3].startswith('attribute :>> rationale = "') and lines[3].endswith('";'), name
        assert lines[4] == f'attribute :>> verificationMethod = "{method}";', (name, lines[4])
        assert lines[5].startswith('attribute :>> successCriteria = "Met when') and lines[5].endswith('";'), name
        assert lines[6] == "attribute :>> verificationStatus = VVStatus::Completed;", (name, lines[6])
        assert len(re.findall(r"\brequire\b", code)) == 1, (name, "one require constraint")
        assert len(re.findall(r"\bverificationStatus\b", code)) == 1, name


def test_each_text_of_the_requirements_is_pinned_whole() -> None:
    for name in REQUIREMENTS:
        texts = _texts(name)
        assert texts["statement"] == STATEMENTS[name], (name, "statement")
        assert texts["source"] == SOURCES[name], (name, "source")
        assert texts["rationale"] == RATIONALES[name], (name, "rationale")
        assert texts["criteria"] == CRITERIA[name], (name, "criteria")


def test_each_statement_holds_one_obligation_in_the_positive_form() -> None:
    expansion_pool = " ".join(TERM_DEFINITIONS.values())
    for name in REQUIREMENTS:
        statement = _statement(_requirement(name))
        assert statement.count(" shall ") == 1, (name, "one obligation per statement")
        assert len(statement.split()) <= 60, (name, len(statement.split()))
        assert not re.search(r"\bnot\b", statement), (name, "the positive form")
        assert "n't" not in statement, (name, "the positive form")
        assert not STATEMENT_REVIEW_WORDING.findall(statement), (name, STATEMENT_REVIEW_WORDING.findall(statement))
        assert not STATEMENT_ESCAPE_OPEN.findall(statement), (
            name,
            "escape or open-ended clause",
            STATEMENT_ESCAPE_OPEN.findall(statement),
        )
        assert not STATEMENT_SUPERFLUOUS_INF.findall(statement), (
            name,
            "superfluous infinitive",
            STATEMENT_SUPERFLUOUS_INF.findall(statement),
        )
        assert not STATEMENT_OBLIQUE.findall(statement), (
            name,
            "oblique slash",
            STATEMENT_OBLIQUE.findall(statement),
        )
        assert not STATEMENT_PARENS.findall(statement), (name, "parentheses or brackets")
        assert not STATEMENT_PRONOUNS.findall(statement), (
            name,
            "pronoun in statement",
            STATEMENT_PRONOUNS.findall(statement),
        )
        assert not STATEMENT_UNIVERSAL.findall(statement), (
            name,
            "universal quantifier in statement",
            STATEMENT_UNIVERSAL.findall(statement),
        )
        assert not re.search(r"(?i)\bpercent\b", statement), (name, "use '%' alongside symbol units")
        for acr in sorted(set(STATEMENT_ACRONYM.findall(statement))):
            if acr not in KNOWN_BRAND_ACRONYMS and not acr.startswith(("REQ-", "SC-", "NEED-", "INC-")):
                assert f"({acr})" in expansion_pool or f"({acr})" in _attribute(_requirement(name), "rationale"), (
                    name,
                    f"acronym {acr} needs expansion in terms or rationale",
                )
        assert not re.search(r"\bSystem [12]\b", statement), (name, "no methodology meta-terminology in statements")
        assert re.search(r"(?i)(?:^|, )the timed vehicle network$", statement.split(" shall ", 1)[0]), \
            (name, "the timed vehicle network is the subject of the statement")


def test_each_source_leads_with_its_need_and_all_columns_wrap() -> None:
    for name, (_short, need, _kind, _method) in REQUIREMENTS.items():
        texts = _texts(name)
        source = texts["source"]
        assert source.startswith(NEED_SHORT[need] + ";"), (name, source)
        assert not re.search(r"\bconcern\s+\w+", source), (name, "a model-wide test reads 'concern <name>'")
        for field in ("source", "rationale", "criteria"):
            longest = max(texts[field].split(), key=len)
            assert len(longest) <= 40, (name, field, longest)


def test_no_phase_5_model_text_makes_an_excluded_dated_approval_or_past_behavior_claim() -> None:
    for name in REQUIREMENTS:
        texts = _texts(name)
        for field in ("statement", "rationale", "criteria"):
            text = texts[field]
            for pattern in (EXCLUDED, SAFETY_CLAIM, TIMING_CLAIM, FFI_CLAIM, APPROVAL, DATED, PAST_BEHAVIOR):
                assert not pattern.findall(text), (name, field, pattern.findall(text))
            for old in OLD_TEXTS:
                assert old not in text, (name, field, old)

    non_req_blocks = [
        ("HEADER_PHASE5_PARAGRAPH", HEADER_PHASE5_PARAGRAPH),
        ("CONCERN_DOC", CONCERN_DOC),
        *((f"term:{head}", definition) for head, definition in TERM_DEFINITIONS.items()),
        *((f"gap:{name}", text) for name, (_targets, text) in GAP_COMMENTS.items()),
    ]
    for label, text in non_req_blocks:
        for pattern in (EXCLUDED, SAFETY_CLAIM, FFI_CLAIM, APPROVAL, DATED, PAST_BEHAVIOR):
            assert not pattern.findall(text), (label, pattern.findall(text))
        for old in OLD_TEXTS:
            assert old not in text, (label, old)

    raw = _raw()
    assert not CLAUSE_NUMBER.findall(raw), CLAUSE_NUMBER.findall(raw)
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []


def test_each_timed_requirement_names_its_time_domain_and_its_non_claim() -> None:
    timed: dict[str, str] = {}
    for name in REQUIREMENTS:
        texts = _texts(name)
        short = _short(name)
        if TIMED.search(texts["statement"]):
            expected_domain = TIMED_REQUIREMENTS.get(short)
            assert expected_domain is not None, f"unexpected timed requirement {short}"
            assert expected_domain in texts["statement"], (short, expected_domain)
            assert "software testbed on its host kernel only" in texts["rationale"], short
            assert "no timing claim for hardware" in texts["rationale"], short
            timed[short] = expected_domain
    assert timed == TIMED_REQUIREMENTS


def test_each_kind_opens_its_rationale() -> None:
    for name, (_short, _need, kind, _method) in REQUIREMENTS.items():
        rationale = _attribute(_requirement(name), "rationale")
        if kind == R:
            assert rationale.startswith(KIND_OPENING[KIND_WORDS[name]]), (name, KIND_WORDS[name])
        else:
            assert KIND_WORDS[name] == "functional", name
            assert not rationale.startswith(tuple(KIND_OPENING.values())), name


def test_each_requirement_derives_from_its_need_through_derives_from_need_only() -> None:
    code = _code()
    derivations = re.findall(
        r"\bconnection\s+(\w+)\s*:\s*DerivesFromNeed\s+connect\s+(\w+)\s+to\s+(\w+)\s*;",
        code,
    )
    assert len(derivations) == len(REQUIREMENTS)
    expected = [
        (f"{name[3].lower()}{name[4:]}Derivation", need, name)
        for name, (_short, need, _kind, _method) in REQUIREMENTS.items()
    ]
    assert derivations == expected
    assert {need for _derivation, need, _name in derivations} == set(NEED_SHORT), "every Phase 4 need has derivations"
    plain = re.findall(r"\bdependency\s+\w+\s+from\s+(\w+)\s+to\s+([\w:]+)\s*;", code)
    assert not [pair for pair in plain if pair[0] in REQUIREMENTS and pair[1].split("::")[-1] in NEED_SHORT]


def test_the_terms_are_defined_once_used_and_match_each_statement() -> None:
    comment = _terms_comment()
    text = _flat(comment)
    assert text.startswith(TERMS_INTRO), "the terms open with their intro"
    heads = tuple(re.findall(r"(?m)^\s*\*\s+- ([^:\n]+):", comment))
    assert heads == tuple(TERM_DEFINITIONS), heads
    for head, definition in TERM_DEFINITIONS.items():
        assert f"- {head}: {definition}" in text, head

    by_short = {short: name for name, (short, _need, _kind, _method) in REQUIREMENTS.items()}
    assert sorted(STATEMENT_TERMS) == sorted(by_short)
    for short, expected_heads in STATEMENT_TERMS.items():
        assert set(expected_heads) <= set(TERM_DEFINITIONS), (short, sorted(set(expected_heads) - set(TERM_DEFINITIONS)))
        assert _used_terms(_statement(_requirement(by_short[short]))) == set(expected_heads), short

    # Every defined term is referenced by at least one requirement (statement, rationale or criteria).
    all_req_text = " ".join(
        " ".join(_texts(name).values()) for name in REQUIREMENTS
    ).lower()
    unused = [
        head
        for head in TERM_DEFINITIONS
        if not any(
            re.search(rf"\b{re.escape(form)}\b", all_req_text)
            for form in (head.lower(), head.lower() + "s") + TERM_INFLECTIONS.get(head, ())
        )
    ]
    assert not unused, f"unused defined terms: {unused}"


def test_the_gap_comments_and_phase_5_header_are_pinned_whole() -> None:
    raw = _raw()
    code = _code()
    all_comments = re.findall(r"(?m)^  comment\s+(\w+)\b", code)
    assert all_comments == [TERMS_COMMENT, *GAP_COMMENTS], all_comments
    framing_code = strip_comments(FRAMING.read_text(encoding="utf-8"))
    for name, (targets, text) in GAP_COMMENTS.items():
        declaration = f"comment {name} about {', '.join(targets)}"
        assert raw.count(declaration) == 1, declaration
        assert len(re.findall(rf"\bcomment\s+{name}\b", raw)) == 1, name
        match = re.search(rf"{re.escape(declaration)}\s*/\*(.*?)\*/", raw, re.S)
        assert match, declaration
        assert _flat(match.group(1)) == text, name
        for target in targets:
            gap_name = target.split("::")[-1]
            assert re.search(rf"\bitem\s+{gap_name}\s*:\s*IncrementGap\b", framing_code), gap_name

    header = raw.split("\npackage ", 1)[0]
    header_inner = re.match(r"\s*/\*(.*?)\*/\s*$", header, re.S)
    assert header_inner
    paragraphs = tuple(_flat(part) for part in re.split(r"\n\s*\*\s*\n", header_inner.group(1)))
    assert paragraphs == FULL_HEADER_PARAGRAPHS, "complete Phase 4 + Phase 5 header pinned whole"


def test_phase_9_rule_5_links_only_req_ee_012_and_isolates_score_reference() -> None:
    raw = _raw()
    code = _code()
    assert not re.search(r"\bimport\s+DE4SDV_(?:ProductLine|SDVProductLineFeatureModel)\b", raw)
    # Phase 9 Rule 5 adds one dependency from REQ-EE-012 alone to eclipseSCORE without importing the feature model.
    expected_rule5 = (
        "dependency reqTakeCommandsOnlyFromSCOREPathOnEclipseSCORE "
        "from reqTakeCommandsOnlyFromSCOREPath "
        "to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::eclipseSCORE"
    )
    feature_refs = [
        " ".join(dep.split())
        for dep in re.findall(r"\bdependency\b[^;{]*", code)
        if "DE4SDV_SDVProductLineFeatureModel" in dep
    ]
    assert feature_refs == [expected_rule5], feature_refs
    assert code.count("DE4SDV_SDVProductLineFeatureModel") == 1
    assert "#FeatureBinding" not in raw
    assert not re.search(r"\b(?:verify|satisfy)\s+\w+", code)

    # Cross-model sweep: Phase 8 E/E carries only the two structural constraints (REQ-EE-011, REQ-EE-013)
    # by architectural dependency from EETimedVehicleNetworkPhysicalSystem; Phase 9 Rule 5 carries only
    # REQ-EE-012 -> eclipseSCORE in this file; zero feature links or dependencies touch any other
    # requirement or the subject.
    req_tokens = set(REQUIREMENTS) | {short for short, _need, _kind, _method in REQUIREMENTS.values()}
    subject_tokens = {SUBJECT_NAME, SUBJECT_DEF}
    phase8_ee_file = MODEL.parent / "ee_network_timing_physical_ee_realization.sysml"
    allowed_phase8_tokens = {
        "reqTimedTopologyExtendsZonalRoutes",
        "reqIsolateActiveRouteAndBackgroundPath",
    }
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            other_code = strip_comments(path.read_text(encoding="utf-8"))
            for dep in re.findall(r"\bdependency\b[^;{]*", other_code):
                flat_dep = " ".join(dep.split())
                for token in req_tokens | subject_tokens:
                    if re.search(rf"(?<!\w){re.escape(token)}(?!\w)", dep):
                        is_phase8_structural = (
                            path == phase8_ee_file
                            and token in allowed_phase8_tokens
                            and re.fullmatch(
                                rf"dependency\s+\w+\s+from\s+EETimedVehicleNetworkPhysicalSystem\s+to\s+{re.escape(token)}",
                                flat_dep,
                            ) is not None
                        )
                        is_phase9_rule5 = (
                            path == MODEL
                            and token == "reqTakeCommandsOnlyFromSCOREPath"
                            and flat_dep == expected_rule5
                        )
                        assert is_phase8_structural or is_phase9_rule5, (path.name, dep)
            if "#FeatureBinding" in other_code:
                for token in req_tokens | subject_tokens:
                    assert not re.search(rf"(?<!\w){re.escape(token)}(?!\w)", other_code), \
                        f"{path.name} carries #FeatureBinding alongside {token}"

    # Rule 5 readiness: only REQ-EE-012 names a product-line variant in statements, and no term names any variant.
    variant_reqs = [_short(name) for name in REQUIREMENTS if VARIANT_NAMES.search(_statement(_requirement(name)))]
    assert variant_reqs == ["REQ-EE-012"], variant_reqs
    for head, definition in TERM_DEFINITIONS.items():
        assert not VARIANT_NAMES.search(f"{head}: {definition}"), (head, "defined terms stay variant-neutral")


def test_one_table_defines_each_requirement_with_its_verification_and_frames_the_trace_concern() -> None:
    raw = _raw()
    code = _code()
    assert "columnWidth" not in code, "inert columnWidth earns no place (render_grid_csv ignores it)"
    assert re.findall(r"\bconcern\s+(\w+)\s*:\s*RequirementTraceConcern\b", code) == [CONCERN]
    all_concerns = re.findall(r"\bconcern\s+(\w+)\s*:", code)
    assert all_concerns == ["eeNetworkTimingNeedsConcern", CONCERN], all_concerns

    concern = braced_body(code, f"concern {CONCERN} : RequirementTraceConcern")
    assert len(re.findall(r"\bsubject\s*;", concern)) == 1
    holders = sorted(re.findall(r"\bstakeholder\s+(\w+)\s*:\s*(\w+)\s*;", concern))
    assert holders == CONCERN_HOLDERS
    rest = re.sub(r"\bstakeholder\s+\w+\s*:\s*\w+\s*;|\bsubject\s*;|\bdoc\b", "", concern)
    assert not rest.strip(), ("the concern holds its doc, its subject and its stakeholders, nothing else", rest)
    raw_concern = braced_body(raw, f"concern {CONCERN} : RequirementTraceConcern")
    doc = re.search(r"\bdoc\s*/\*(.*?)\*/", raw_concern, re.S)
    assert doc and _flat(doc.group(1)) == CONCERN_DOC

    all_top_views = re.findall(r"(?m)^  view\s+(\w+)\b", code)
    assert all_top_views == ["eeNetworkTimingNeedsView", "eeNetworkTimingNeedValidationView", VIEW], all_top_views
    framing = []
    for view, kind in re.findall(r"\bview\s+(\w+)\s*:\s*([\w:]+)\s*\{", code):
        if re.search(rf"\bframe\s+{CONCERN}\s*;", braced_body(code, f"view {view} : {kind}")):
            framing.append((view, kind))
    assert framing == [(VIEW, "TVD::TableView")], "one table for phase 5, not two forms of the same requirements"

    raw_body = braced_body(raw, f"view {VIEW} : TVD::TableView")
    assert not re.search(r"\bdoc\b", raw_body), "no doc inside the requirements table view"
    assert "/*" not in raw_body, "no block comment inside the requirements table view"

    body = braced_body(code, f"view {VIEW} : TVD::TableView")
    assert re.search(rf"\bviewpoint\s+{VIEWPOINT_USAGE}\s*:\s*{VIEWPOINT}\s*\{{\s*frame\s+{CONCERN}\s*;\s*\}}", body)
    assert re.findall(r"\bexpose\s+([^;]+);", body) == list(REQUIREMENTS)
    assert "filter @ SysML::RequirementUsage;" in body
    assert "attribute :>> includeReferenceElements = true;" in body
    assert f"attribute :>> maxRowHeight = {MAX_ROW_HEIGHT};" in body
    assert _columns(body) == [column for column, _render in COLUMNS]
    for column, render in COLUMNS:
        text = _column(body, column)
        if render.startswith("CT::"):
            assert re.search(rf"featureToRender\s*=\s*{re.escape(render)}\s*;", text), column
        elif render == "constraintLanguage":
            assert re.search(r'CT::constraintLanguage\s*\{\s*attribute\s+constraintName\s*=\s*"statement"\s*;', text)
            assert re.search(r"attribute\s+constraintType\s*=\s*CL::ConT::required\s*;", text)
            assert re.search(r'attribute\s+constraintLanguage\s*=\s*"English"\s*;', text)
        else:
            assert re.search(
                rf'CT::attributeValue\s*\{{\s*attribute\s+attributeName\s*=\s*"{render}"\s*;\s*\}}',
                text,
            ), column


def test_each_identity_and_declared_name_is_declared_once_in_the_model() -> None:
    declared = short_name_declarations(r"REQ-EE-\d{3}", MODEL_ROOTS)
    own_shorts = {short for short, _need, _kind, _method in REQUIREMENTS.values()}
    assert own_shorts <= set(declared), sorted(own_shorts - set(declared))
    for short in own_shorts:
        assert declared[short] == [MODEL], (short, declared[short])
    for short, paths in declared.items():
        assert len(paths) == 1, f"duplicate REQ-EE short name {short}: {paths}"

    names = [
        *REQUIREMENTS,
        *(f"{name[3].lower()}{name[4:]}Derivation" for name in REQUIREMENTS),
        TERMS_COMMENT,
        *GAP_COMMENTS,
        CONCERN,
        VIEW,
    ]
    counts = dict.fromkeys(names, 0)
    pattern = re.compile(
        r"\b(?:requirement|connection|comment|concern|view|part|attribute|item|action|dependency|"
        r"port|interface|allocation|constraint|state|use\s+case|verification|analysis|viewpoint|"
        r"rendering|occurrence|calc|enum|package)(?:\s+|(?=<))(?:def\b\s*)?(?:<'[^']*'>\s*)?(?!def\b)'?(\w+)\b"
    )
    for path in sorted(path for root in MODEL_ROOTS for path in root.rglob("*.sysml")):
        for name in pattern.findall(strip_comments(path.read_text(encoding="utf-8"))):
            if name in counts:
                counts[name] += 1
    assert counts == dict.fromkeys(names, 1), {name: count for name, count in counts.items() if count != 1}


def test_the_guide_states_phase_5_and_moves_next_obligation_to_phase_6() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert guide.index("## Stakeholder needs (Phase 4)") < guide.index(GUIDE_HEADING) \
        < guide.index("## What the framing already records as open")

    frame_sec = " ".join(_guide_section(guide, "## Authoritative frame").split())
    assert GUIDE_FRAME_BULLET in frame_sec

    raw_section = _guide_section(guide, GUIDE_HEADING)
    prose_paragraphs = tuple(
        " ".join(part.split())
        for part in re.split(r"\n\s*\n", raw_section.strip())
        if not part.lstrip().startswith("- ") and not re.match(r"^\d+\.\s", part.lstrip())
    )
    assert prose_paragraphs == GUIDE_PARAGRAPHS, "Phase 5 guide paragraphs pinned whole with no stray prose"

    assert len(re.findall(r"(?m)^- ", raw_section)) == len(REQUIREMENTS) + len(GUIDE_DECISIONS), (
        "no stray unpinned bullets in Phase 5"
    )
    bullets = [
        (match[1], " ".join(match[2].split()))
        for match in re.finditer(r"(?ms)^- `(REQ-EE-\d{3})`:(.*?)(?=^- `|^\s*$)", raw_section)
    ]
    assert bullets == list(GUIDE_BULLETS.items()), "the guide's Phase 5 bullets, pinned whole, in order"

    decisions = [
        " ".join(match[1].split())
        for match in re.finditer(r"(?ms)^- (\*\*.*?)(?=^- \*\*|^\s*$)", raw_section)
    ]
    assert decisions == list(GUIDE_DECISIONS), "the decisions, in order"

    for name, (short, need, _kind, method) in REQUIREMENTS.items():
        bullet = GUIDE_BULLETS[short]
        assert f"From `{NEED_SHORT[need]}`, {GUIDE_METHOD[method]}; " in bullet, (short, method)
        assert bullet.endswith(f"; {GUIDE_KIND[KIND_WORDS[name]]}."), (short, KIND_WORDS[name])

    assert not CLAUSE_NUMBER.findall(raw_section), CLAUSE_NUMBER.findall(raw_section)
    assert not PAST_BEHAVIOR.findall(raw_section), PAST_BEHAVIOR.findall(raw_section)
    assert not APPROVAL.findall(raw_section), APPROVAL.findall(raw_section)
    assert not DATED.findall(raw_section), DATED.findall(raw_section)

    # Sentence-level claim hygiene across the Phase 5 guide section (exact match exemption for the non-claim sentences).
    for sentence in re.split(r"(?<=[.?])\s+", " ".join(raw_section.split())):
        if sentence in GUIDE_NON_CLAIM_SENTENCES:
            continue
        for pattern in (EXCLUDED, SAFETY_CLAIM, FFI_CLAIM):
            assert not pattern.findall(sentence), (pattern.findall(sentence), sentence)

    flat = " ".join(guide.split())
    assert GUIDE_STATUS_NEW in flat and GUIDE_STATUS_OLD not in flat
    assert GUIDE_NEXT_NEW in flat and GUIDE_NEXT_OLD not in flat

    check_sec = " ".join(_guide_section(guide, "## Check the framing change").split())
    assert "tests/test_ee_network_timing_requirements.py" in check_sec
    assert "stakeholder needs, planned validation review and requirements views" in check_sec

"""Content pins for the ODD monitoring logical architecture (phase 7), not semantic validation.

INC-ODD-001 phase 7 gives the runtime Operational Design Domain (ODD) compliance
monitor an inside: five technology-independent logical elements that realize the
seven functions of phase 6, one level below the functional boundary. Method
Check holds the DefineLogicalArchitecture rule (each function allocated to a
logical element by a native allocation; advisory, each logical element carries a
function). These pins hold what the design decides on top of it:

- the decomposition subject is the system of interest:
  ODDComplianceMonitorLogicalSystem specializes the phase 6 functional boundary
  under the #LogicalArchitecture anchor, keeps its five ports, and owns the five
  logical elements; its one usage, oddComplianceMonitorLogicalSystem, exists for
  the views (SysIDE draws usages, not definitions), depicts the context's
  oddComplianceMonitor, and is bound to nothing;
- five logical elements for seven functions (owner decision of 2026-12-05):
  oddRulesetAuthority carries oddLoadProjectedODDRuleset and
  oddRecordMonitorRunIdentity, oddObservationSupervisor carries
  oddSuperviseCODObservations, oddComplianceEvaluator carries
  oddEvaluateCODCompliance, oddEngagementGate carries
  oddTriggerControlledDisengagement and oddGateHighwayEngagement, and
  oddStatusPublisher carries oddPublishMonitorStatus;
- each function allocated to its logical element by untyped native allocations
  from the definition-nested function usages of phase 6;
- the exchanges as connections between typed ports: five delegations from the
  inherited boundary ports and six internal exchanges in one acyclic graph;
  onboard and external world observations stay on separate inputs into
  oddObservationSupervisor, oddRulesetAuthority takes zero runtime inputs,
  oddEngagementGate drives engagementGateOut alone, and oddStatusPublisher feeds
  zero upstream element;
- one view per SAF question of phase 7: logical structure (tree), function
  mapping (matrix), and internal exchange (interconnection), each framed by a
  phase 7 concern typed by the catalogue;
- no technology, platform, transport, serialization format, VSS, or approval
  claim in any doc, and no allocation or trace of REQ-ODD-009 or REQ-ODD-012,
  which phase 8 carries;
- the texts of record whole, the package skeleton whole, and the guide's Phase 7
  section block by block.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import zip_longest
from pathlib import Path
import re
import sys

import pytest

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_naming, check_prose_clarity  # noqa: E402
from test_odd_monitoring_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402
from test_odd_monitoring_functional_architecture import (  # noqa: E402
    FUNCTIONS as PHASE_6_FUNCTIONS,
)

ODD = ROOT / "textual-notation-of-model/packages/features/odd"
MODEL = ODD / "odd_monitoring_logical_architecture.sysml"
FUNCTIONAL = ODD / "odd_monitoring_functional_architecture.sysml"
FRAMING = ODD / "odd_monitoring_framing.sysml"
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")

PACKAGE = "DE4SDV_ODDMonitoringLogicalArchitecture"
FUNCTIONAL_PACKAGE = "DE4SDV_ODDMonitoringFunctionalArchitecture"
SYSTEM = "ODDComplianceMonitorLogicalSystem"
SYSTEM_USAGE = "oddComplianceMonitorLogicalSystem"
BOUNDARY = "ODDComplianceMonitorFunctionalBoundary"
SOI = "ODDComplianceMonitorSystem"
FLOW = "ODDMonitoringFunctionalFlow"
FLOW_USAGE = "oddMonitoringFunctionalFlow"

#: Each logical element of the system, in the order of owned parts -> (definition, carried functions).
ELEMENTS = {
    "oddRulesetAuthority": (
        "ODDRulesetAuthority",
        ("oddLoadProjectedODDRuleset", "oddRecordMonitorRunIdentity"),
    ),
    "oddObservationSupervisor": (
        "ODDObservationSupervisor",
        ("oddSuperviseCODObservations",),
    ),
    "oddComplianceEvaluator": (
        "ODDComplianceEvaluator",
        ("oddEvaluateCODCompliance",),
    ),
    "oddEngagementGate": (
        "ODDEngagementGate",
        ("oddTriggerControlledDisengagement", "oddGateHighwayEngagement"),
    ),
    "oddStatusPublisher": (
        "ODDStatusPublisher",
        ("oddPublishMonitorStatus",),
    ),
}

#: The seven functions of phase 6, in flow order.
FUNCTIONS = tuple(PHASE_6_FUNCTIONS)

#: Each logical element definition -> its ports, in order; boundary port defs come from phase 6.
PORTS = {
    "ODDRulesetAuthority": [
        ("oddRulesetBoundsOut", "ODDRulesetBoundsOutbound"),
    ],
    "ODDObservationSupervisor": [
        ("oddOnboardInputIn", "ODDOnboardObservationInbound"),
        ("oddWorldInputIn", "ODDExternalWorldObservationInbound"),
        ("oddSupervisorRulesetIn", "ODDRulesetBoundsInbound"),
        ("oddSupervisedSampleOut", "ODDSupervisedCODSampleOutbound"),
    ],
    "ODDComplianceEvaluator": [
        ("oddEvaluatorRulesetIn", "ODDRulesetBoundsInbound"),
        ("oddSupervisedSampleIn", "ODDSupervisedCODSampleInbound"),
        ("oddComplianceAssessmentOut", "ODDComplianceAssessmentOutbound"),
    ],
    "ODDEngagementGate": [
        ("oddDriverRequestIn", "ODDAssistanceActivationRequestInbound"),
        ("oddGateAssessmentIn", "ODDComplianceAssessmentInbound"),
        ("oddGateCommandOut", "ODDEngagementGateOutbound"),
        ("oddGateDecisionEventOut", "ODDGateDecisionEventOutbound"),
    ],
    "ODDStatusPublisher": [
        ("oddStatusAssessmentIn", "ODDComplianceAssessmentInbound"),
        ("oddStatusGateEventIn", "ODDGateDecisionEventInbound"),
        ("oddStatusOutputOut", "ODDStatusPublicationOutbound"),
    ],
}

#: The five inherited boundary ports from phase 6 -> their port definitions.
BOUNDARY_PORTS = {
    "onboardObservationIn": "ODDOnboardObservationInbound",
    "externalWorldObservationIn": "ODDExternalWorldObservationInbound",
    "activationRequestIn": "ODDAssistanceActivationRequestInbound",
    "engagementGateOut": "ODDEngagementGateOutbound",
    "statusPublicationOut": "ODDStatusPublicationOutbound",
}

#: The inner port definitions of this package -> (direction, item name, item type).
INTERNAL_PORT_ITEMS = {
    "ODDRulesetBoundsOutbound": ("out", "oddRulesetBounds", "ODDProjectedRulesetBounds"),
    "ODDRulesetBoundsInbound": ("in", "oddRulesetBounds", "ODDProjectedRulesetBounds"),
    "ODDSupervisedCODSampleOutbound": ("out", "oddSupervisedSample", "ODDSupervisedCODSample"),
    "ODDSupervisedCODSampleInbound": ("in", "oddSupervisedSample", "ODDSupervisedCODSample"),
    "ODDComplianceAssessmentOutbound": ("out", "oddComplianceAssessment", "ODDComplianceAssessment"),
    "ODDComplianceAssessmentInbound": ("in", "oddComplianceAssessment", "ODDComplianceAssessment"),
    "ODDGateDecisionEventOutbound": ("out", "oddGateEvent", "ODDGateDecisionEvent"),
    "ODDGateDecisionEventInbound": ("in", "oddGateEvent", "ODDGateDecisionEvent"),
}

#: The eleven connections in order: five boundary delegations followed by six internal exchanges.
CONNECTIONS = [
    ("oddOnboardObservationDelegation", "onboardObservationIn", "oddObservationSupervisor.oddOnboardInputIn"),
    ("oddExternalWorldObservationDelegation", "externalWorldObservationIn", "oddObservationSupervisor.oddWorldInputIn"),
    ("oddActivationRequestDelegation", "activationRequestIn", "oddEngagementGate.oddDriverRequestIn"),
    ("oddEngagementGateDelegation", "oddEngagementGate.oddGateCommandOut", "engagementGateOut"),
    ("oddStatusPublicationDelegation", "oddStatusPublisher.oddStatusOutputOut", "statusPublicationOut"),
    (
        "oddRulesetToSupervisorExchange",
        "oddRulesetAuthority.oddRulesetBoundsOut",
        "oddObservationSupervisor.oddSupervisorRulesetIn",
    ),
    (
        "oddRulesetToEvaluatorExchange",
        "oddRulesetAuthority.oddRulesetBoundsOut",
        "oddComplianceEvaluator.oddEvaluatorRulesetIn",
    ),
    (
        "oddSupervisedSampleExchange",
        "oddObservationSupervisor.oddSupervisedSampleOut",
        "oddComplianceEvaluator.oddSupervisedSampleIn",
    ),
    (
        "oddAssessmentToGateExchange",
        "oddComplianceEvaluator.oddComplianceAssessmentOut",
        "oddEngagementGate.oddGateAssessmentIn",
    ),
    (
        "oddAssessmentToPublisherExchange",
        "oddComplianceEvaluator.oddComplianceAssessmentOut",
        "oddStatusPublisher.oddStatusAssessmentIn",
    ),
    (
        "oddGateEventToPublisherExchange",
        "oddEngagementGate.oddGateDecisionEventOut",
        "oddStatusPublisher.oddStatusGateEventIn",
    ),
]

CONNECTION_KINDS = {
    "oddOnboardObservationDelegation": "inbound delegation",
    "oddExternalWorldObservationDelegation": "inbound delegation",
    "oddActivationRequestDelegation": "inbound delegation",
    "oddEngagementGateDelegation": "outbound delegation",
    "oddStatusPublicationDelegation": "outbound delegation",
    "oddRulesetToSupervisorExchange": "exchange",
    "oddRulesetToEvaluatorExchange": "exchange",
    "oddSupervisedSampleExchange": "exchange",
    "oddAssessmentToGateExchange": "exchange",
    "oddAssessmentToPublisherExchange": "exchange",
    "oddGateEventToPublisherExchange": "exchange",
}

#: The seven untyped allocations in Phase 6 flow order: (allocation name, function usage, logical part usage).
ALLOCATIONS = [
    ("oddLoadRulesetAllocation", "oddLoadProjectedODDRuleset", "oddRulesetAuthority"),
    ("oddRecordRunIdentityAllocation", "oddRecordMonitorRunIdentity", "oddRulesetAuthority"),
    ("oddSuperviseCODAllocation", "oddSuperviseCODObservations", "oddObservationSupervisor"),
    ("oddEvaluateComplianceAllocation", "oddEvaluateCODCompliance", "oddComplianceEvaluator"),
    ("oddTriggerDisengagementAllocation", "oddTriggerControlledDisengagement", "oddEngagementGate"),
    ("oddGateEngagementAllocation", "oddGateHighwayEngagement", "oddEngagementGate"),
    ("oddPublishStatusAllocation", "oddPublishMonitorStatus", "oddStatusPublisher"),
]

STRUCTURE_VIEW = "oddMonitoringLogicalStructureView"
MATRIX_VIEW = "oddMonitoringFunctionMappingView"
EXCHANGE_VIEW = "oddMonitoringInternalExchangeView"

VIEWS = {
    STRUCTURE_VIEW: (
        None,
        "render asTreeDiagram;",
        [SYSTEM_USAGE, *(f"{SYSTEM_USAGE}::{element}" for element in ELEMENTS)],
        ["oddMonitoringLogicalStructureConcern"],
        "oddLogicalStructureViewpoint",
    ),
    MATRIX_VIEW: (
        "MVD::MatrixView",
        None,
        [f"{FLOW_USAGE}::{function}" for function in FUNCTIONS]
        + [f"{SYSTEM}::{element}" for element in ELEMENTS]
        + [f"{PACKAGE}::*"],
        ["oddMonitoringFunctionMappingConcern"],
        "oddFunctionMappingViewpoint",
    ),
    EXCHANGE_VIEW: (
        None,
        "render asInterconnectionDiagram;",
        [SYSTEM_USAGE, f"{SYSTEM_USAGE}::**"],
        ["oddMonitoringInternalExchangeConcern"],
        "oddInternalExchangeViewpoint",
    ),
}

VIEWPOINTS = {
    "oddMonitoringLogicalStructureConcern": "SystemStructureDefinitionViewpoint",
    "oddMonitoringFunctionMappingConcern": "SystemFunctionMappingViewpoint",
    "oddMonitoringInternalExchangeConcern": "SystemInternalExchangeViewpoint",
}

CATALOGUE_CONCERNS = {
    "oddMonitoringLogicalStructureConcern": (
        "ConceptualStructureConcern",
        ["SystemArchitect", "SoftwareDeveloper"],
    ),
    "oddMonitoringFunctionMappingConcern": (
        "ConceptualFunctionMappingConcern",
        ["SystemArchitect", "VerificationEngineer"],
    ),
    "oddMonitoringInternalExchangeConcern": (
        "ConceptualInternalExchangeConcern",
        ["SystemsEngineer", "SoftwareDeveloper"],
    ),
}

IMPORTS = [
    "DE4SDV_Stakeholders::*",
    "DE4SDV_TraceVocabulary::LogicalArchitecture",
    f"{FUNCTIONAL_PACKAGE}::{BOUNDARY}",
    f"{FUNCTIONAL_PACKAGE}::{FLOW}",
    f"{FUNCTIONAL_PACKAGE}::{FLOW_USAGE}",
    f"{FUNCTIONAL_PACKAGE}::ODDOnboardObservationInbound",
    f"{FUNCTIONAL_PACKAGE}::ODDExternalWorldObservationInbound",
    f"{FUNCTIONAL_PACKAGE}::ODDAssistanceActivationRequestInbound",
    f"{FUNCTIONAL_PACKAGE}::ODDEngagementGateOutbound",
    f"{FUNCTIONAL_PACKAGE}::ODDStatusPublicationOutbound",
    f"{FUNCTIONAL_PACKAGE}::ODDProjectedRulesetBounds",
    f"{FUNCTIONAL_PACKAGE}::ODDSupervisedCODSample",
    f"{FUNCTIONAL_PACKAGE}::ODDComplianceAssessment",
    f"{FUNCTIONAL_PACKAGE}::ODDGateDecisionEvent",
    "SAF_Viewpoints::*",
    "SysideViews::**",
    "Views::*",
]

DECLARED_NAMES = {
    PACKAGE,
    *INTERNAL_PORT_ITEMS,
    *(item for _, item, _ in INTERNAL_PORT_ITEMS.values()),
    *(d for d, _ in ELEMENTS.values()),
    SYSTEM,
    *ELEMENTS,
    *(port for ports in PORTS.values() for port, _ in ports),
    *(c for c, _, _ in CONNECTIONS),
    SYSTEM_USAGE,
    *(a for a, _, _ in ALLOCATIONS),
    *CATALOGUE_CONCERNS,
    *VIEWS,
    *(v[4] for v in VIEWS.values()),
}

USAGE_KINDS = (
    "part",
    "port",
    "item",
    "action",
    "attribute",
    "state",
    "requirement",
    "constraint",
    "calc",
    "interface",
    "occurrence",
    "connection",
    "allocation",
    "concern",
    "view",
    "viewpoint",
    "flow",
    "message",
    "ref",
    "enum",
)

NOTES = [
    "The boundary items, delegated from the inherited ports of phase 6.",
    "The exchanges between the logical elements.",
]

#: Technology, platform, format, product, and signal-catalogue words banned in Phase 7 docs and guide section.
PHASE7_TECH_CI = re.compile(
    r"(?i)\b(?:Eclipse|S-?CORE|AAOS|Android|VisionPilot|Autoware|CARLA|Town06_Opt|OpenDRIVE|OpenODD|"
    r"Linux|QNX|Zephyr|NXP|ROS2?|DDS|SOME/IP|Ethernet|CAN\s+FD|VLANs?|ECUs?|hypervisors?|VMs?|"
    r"virtual\s+machines?|containers?|Docker|Podman|Python|YAML|JSON|protobuf|gRPC|IPC|iceoryx|"
    r"REST|HTTP|SHA-?256|COVESA|generate_odd_artifacts|carla-odd-scenarios|odd-monitor-rules|pytest)\b"
)
PHASE7_TECH_CS = re.compile(r"\b(?:AEBS|CAN|GNSS|V2X|VLM|VSS|SCORE|mw::com)\b|(?<!\w)C\+\+(?!\w)")
CLAUSE_NUMBER = re.compile(r"(?i)\b(?:clause|section|chapter)\s+\d+(?:\.\d+)*\b")
GENERIC_REVIEWERS = re.compile(r"(?<!open-source )\breviewers?\b", re.IGNORECASE)
SAME_SYSTEM = re.compile(r"(?i)\bthe same system\b")
THIS_ONE = re.compile(r"(?i)\bthis one\b")

BANS = (
    PHASE7_TECH_CI,
    PHASE7_TECH_CS,
    PAST_BEHAVIOR,
    CLAUSE_NUMBER,
    APPROVAL,
    DATED,
    GENERIC_REVIEWERS,
    SAME_SYSTEM,
    THIS_ONE,
)

GRID = (
    "ODD monitor function-to-logical-element mapping",
    "Maps the seven functions of the runtime ODD monitor to the five logical elements that carry them.",
    "system functions (action usages)",
    "logical elements (part usages)",
)

HEADER_PARAGRAPHS = [
    "DE4SDV Operational Design Domain (ODD) monitoring logical architecture.",
    (
        "INC-ODD-001, phase 7: the logical architecture of the runtime ODD monitor. "
        "Which technology-independent logical elements realize the seven functions of phase 6?"
    ),
    (
        "The decomposition subject is the system of interest one level inside its phase 6 functional boundary. "
        "ODDComplianceMonitorLogicalSystem specializes ODDComplianceMonitorFunctionalBoundary under the "
        "LogicalArchitecture anchor, keeps its five boundary ports, and owns five logical elements. "
        "All phase 2 context elements stay outside and undivided. "
        "Functions stay in phase 6, and native untyped allocations (allocatedTo) assign each function to its "
        "carrying logical element. "
        "An allocation assigns responsibility only; it makes no realization, deployment, safety, or runtime claim."
    ),
    (
        "Five logical elements carry seven functions (owner decision of 2026-12-05). "
        "Functions share a logical element when nothing asks for separate placement. "
        "They split where a requirement constrains an exchange, an observability boundary isolates observation "
        "sources, or publication stays one-way. "
        "The ruleset authority loads the projected ODD ruleset and records monitor run identity before the first "
        "Current Operational Domain (COD) sample. "
        "Both functions share startup custody with zero downstream runtime input, so they share one logical element. "
        "The observation supervisor takes onboard vehicle observations and external world observations on separate "
        "inputs, assembles the COD sample, and enforces 200 ms freshness. "
        "It stands alone so onboard sensing stays separate from external world feeds "
        "(gapODDObservabilityOracleVsOnboard) and from compliance logic. "
        "The compliance evaluator classifies each supervised sample within 100 ms into four fail-closed states and "
        "enforces 3.0 s to 3.5 s continuous recovery hysteresis. "
        "It stands alone as the single authority for monitor compliance state transitions. "
        "The engagement gate computes exit-condition triggers, tracks active highway assistance, gates engagement "
        "requests, and holds the post-disengagement manual re-engagement latch. "
        "Exit triggering and engagement gating share the single gate output and active-assistance state, so both "
        "share one logical element. "
        "The status publisher emits monitor state and active cause within 200 ms on a separate channel and feeds "
        "zero upstream element. "
        "It stands alone to keep status publication strictly one-way (gapODDHmiPresentationBoundaryOpen)."
    ),
    (
        "Five boundary delegations link the inherited ports to the elements that take or provide their items. "
        "Onboard and external observations delegate separately to the observation supervisor, while driver "
        "activation requests delegate to the engagement gate alone. "
        "Engagement gate commands leave from the engagement gate, and status publications leave from the status "
        "publisher. "
        "Inside, projected ruleset bounds run from the ruleset authority to the observation supervisor and the "
        "compliance evaluator. "
        "Supervised COD samples run from the observation supervisor to the compliance evaluator. "
        "Compliance assessments run from the compliance evaluator to the engagement gate and the status publisher. "
        "Gate decision events run from the engagement gate to the status publisher. "
        "Zero connections run back from the status publisher or engagement gate into upstream elements, and zero "
        "ports touch the independent emergency braking path. "
        "REQ-ODD-009 constrains the platform path carrying monitor outputs, and REQ-ODD-012 forbids commands, "
        "gates, or overrides to the independent emergency braking path. "
        "Phase 8 carries both design constraints by the elements that it places on those paths. "
        "Nothing here names a platform, process, transport, serialization format, or signal catalogue."
    ),
]

PORT_DOCS = {
    "ODDRulesetBoundsOutbound": (
        "Output port for projected ODD ruleset bounds. "
        "The ruleset authority supplies loaded highway bounds after startup ruleset load and run-identity "
        "recording."
    ),
    "ODDRulesetBoundsInbound": (
        "Input port for projected ODD ruleset bounds. "
        "Observation supervision and compliance evaluation consume the active bounds with zero hard-coded "
        "overrides."
    ),
    "ODDSupervisedCODSampleOutbound": (
        "Output port for supervised COD samples. "
        "The observation supervisor gives the compliance evaluator each assembled COD sample with validity, "
        "freshness age, and stream-silence flags."
    ),
    "ODDSupervisedCODSampleInbound": (
        "Input port for supervised COD samples. "
        "The compliance evaluator takes each supervised COD sample for 100 ms simulation-time fail-closed "
        "classification."
    ),
    "ODDComplianceAssessmentOutbound": (
        "Output port for compliance assessments. "
        "The compliance evaluator gives the engagement gate and status publisher each monitor state, active "
        "cause, evaluation time, and startup recovery flag."
    ),
    "ODDComplianceAssessmentInbound": (
        "Input port for compliance assessments. "
        "The engagement gate and status publisher take each fail-closed compliance assessment without feeding "
        "anything back."
    ),
    "ODDGateDecisionEventOutbound": (
        "Output port for engagement gate decision events. "
        "The engagement gate gives the status publisher each permit, inhibition, or controlled disengagement "
        "event."
    ),
    "ODDGateDecisionEventInbound": (
        "Input port for engagement gate decision events. "
        "The status publisher takes each gate decision event so every inhibition or exit triggers a status "
        "publication within 200 ms of simulation time."
    ),
}

ELEMENT_DOCS = {
    "ODDRulesetAuthority": (
        "Carries startup loading of the projected ODD ruleset and recording of monitor run identity (REQ-ODD-001 "
        "and REQ-ODD-013). "
        "At startup, this element loads all highway operational bounds exclusively from the deterministic "
        "SysML-projected ODD ruleset with zero hard-coded overrides. "
        "Before the first COD sample, it records the monitor run identity binding projected artifact digests, "
        "build commit, source diff, and verbatim runtime settings. "
        "Both functions share startup custody with zero downstream runtime input, so both share one logical "
        "element. "
        "It gives active ruleset bounds to the observation supervisor and compliance evaluator and takes nothing "
        "from another logical element. "
        "Phase 8 selects the concrete ruleset loader, file layout, and startup identity recorder."
    ),
    "ODDObservationSupervisor": (
        "Carries COD sample assembly and freshness supervision across separate observation inputs (REQ-ODD-002, "
        "REQ-ODD-005, and REQ-ODD-007). "
        "It takes onboard vehicle observations and external world observations on two distinct ports so onboard "
        "sensing stays separate from external world feeds (gapODDObservabilityOracleVsOnboard). "
        "Using loaded ruleset bounds, it checks sample validity, perception health, known attribute values, and "
        "0 ms to 200 ms simulation-time freshness. "
        "It flags every explicit invalid sample and every stream silence past 200 ms of simulation time, and "
        "passes supervised samples only to the compliance evaluator. "
        "It stands alone to isolate observation-source separation and freshness supervision from compliance "
        "state logic. "
        "Phase 8 maps its onboard and external inputs to concrete software interfaces and signal types."
    ),
    "ODDComplianceEvaluator": (
        "Carries fail-closed COD compliance evaluation and continuous recovery hysteresis (REQ-ODD-002, "
        "REQ-ODD-005, REQ-ODD-007, and REQ-ODD-010). "
        "It starts each run in unknownFailClosed through startup warm-up. "
        "It evaluates each supervised sample against all loaded restrictive bounds within 100 ms of simulation "
        "time. "
        "It enters outOfODD when a fresh valid sample violates any bound. "
        "It enters unknownFailClosed on any invalid sample or stream silence past 200 ms of simulation time. "
        "It restores inODD or boundaryWarning only after continuous fresh valid in-ODD observations hold for "
        "3.0 s to 3.5 s of simulation time. "
        "Any interruption resets that recovery timer. "
        "It stands alone as the single authority for monitor compliance state transitions and supplies "
        "assessments to the engagement gate and status publisher. "
        "Phase 8 realizes this element in monitor software."
    ),
    "ODDEngagementGate": (
        "Carries exit-condition trigger computation and highway engagement gating (REQ-ODD-003, REQ-ODD-004, "
        "REQ-ODD-005, REQ-ODD-006, REQ-ODD-007, and REQ-ODD-011). "
        "During pre-activation, it outputs a permit gate within 200 ms of simulation time upon request when "
        "inODD or boundaryWarning after startup recovery. "
        "During pre-activation, it outputs an inhibition gate within 200 ms of simulation time upon request when "
        "outOfODD, unknownFailClosed, or latched. "
        "It tracks active highway assistance from its issued gate history and driver requests, driving the "
        "single gate output toward the driver-assistance candidate. "
        "While assistance is active, it issues controlled disengagement within 300 ms of simulation time on ODD "
        "departure. "
        "While assistance is active, it triggers within 200 ms of simulation time after an invalid sample. "
        "During active stream silence, it triggers in (200 ms, 400 ms] of simulation time after the last fresh "
        "valid sample. "
        "It asserts zero disengagement triggers while the monitor state stays inODD or boundaryWarning. "
        "After controlled disengagement, it latches inhibition until a new driver request arrives strictly after "
        "inODD or boundaryWarning eligibility returns. "
        "Exit triggering and engagement gating share active-assistance state and the single gate output, so both "
        "share one logical element. "
        "It sends gate decision events only to the status publisher and touches no independent emergency braking "
        "path. "
        "Phase 8 realizes its output over the platform path constrained by REQ-ODD-009 and REQ-ODD-012."
    ),
    "ODDStatusPublisher": (
        "Carries separate publication of monitor compliance state and active cause (REQ-ODD-008). "
        "Upon every compliance state transition or engagement inhibition event, it emits a status publication "
        "within 200 ms of simulation time. "
        "Each publication identifies current compliance state, simulation timestamp, and active inhibition or "
        "exit cause on a channel distinct from collision warnings. "
        "It takes compliance assessments from the compliance evaluator and gate decision events from the "
        "engagement gate, and feeds zero upstream element. "
        "It stands alone so status publication stays strictly one-way (gapODDHmiPresentationBoundaryOpen). "
        "Phase 8 realizes its output over the platform path constrained by REQ-ODD-009."
    ),
}

SYSTEM_DOC = (
    "The runtime ODD monitor of phase 2, one level inside the phase 6 functional boundary, with five logical "
    "elements and eleven connections. "
    "The five inherited boundary ports delegate to the elements that take or provide their items. "
    "Onboard vehicle observations and external world observations delegate separately to the observation "
    "supervisor, and driver activation requests delegate to the engagement gate alone. "
    "Engagement gate commands leave from the engagement gate, and status publications leave from the status "
    "publisher. "
    "Inside, projected ruleset bounds run from the ruleset authority to the observation supervisor and the "
    "compliance evaluator. "
    "Supervised COD samples run from the observation supervisor to the compliance evaluator. "
    "Compliance assessments run from the compliance evaluator to the engagement gate and the status publisher. "
    "Gate decision events run from the engagement gate to the status publisher. "
    "The ruleset authority takes zero runtime inputs, and neither the engagement gate nor the status publisher "
    "feeds back to any upstream element. "
    "Zero ports or connections touch the independent emergency braking path. "
    "This definition names no platform, process, transport, serialization format, or signal catalogue. "
    "oddComplianceMonitorLogicalSystem is its usage for the views, which draw usages. "
    "It depicts the context's oddComplianceMonitor, whose definition ODDComplianceMonitorLogicalSystem "
    "specializes, and is bound to nothing."
)

USAGE_DOC = (
    "The runtime ODD monitor as the views draw it: the one usage of the logical definition. "
    "It depicts the context's oddComplianceMonitor and is bound to nothing."
)

CONCERN_DOCS = {
    "oddMonitoringLogicalStructureConcern": (
        "System architects and software developers need the logical elements of the runtime ODD monitor one "
        "level inside its functional boundary. "
        "Before phase 8 allocates each logical element to physical and software elements, they need to see which "
        "logical elements exist. "
        "They also need each element's responsibility, its ports, and why each stands alone."
    ),
    "oddMonitoringFunctionMappingConcern": (
        "System architects and verification engineers need each function of phase 6 allocated to the logical "
        "element that carries it. "
        "They also need each logical element to carry a function before phase 8 allocates logical elements and "
        "phase 10 verifies their requirements."
    ),
    "oddMonitoringInternalExchangeConcern": (
        "Systems engineers and software developers need the exchanges of the runtime ODD monitor between its "
        "logical elements, each carried item, and its direction. "
        "Five boundary delegations connect the inherited ports, keeping onboard and external observations "
        "separate and leaving zero path to independent emergency braking. "
        "Projected ruleset bounds run from the ruleset authority to the observation supervisor and compliance "
        "evaluator before the first COD sample. "
        "Supervised COD samples run to the compliance evaluator, and compliance assessments run to the engagement "
        "gate and status publisher. "
        "Gate decision events run to the status publisher. "
        "Zero feedback runs from the engagement gate or status publisher into upstream elements. "
        "Phase 8 maps these exchanges onto concrete software interfaces and platform paths."
    ),
}

GUIDE_HEADING = "## Logical architecture (Phase 7)"
GUIDE_MODEL_LINK = "../../textual-notation-of-model/packages/features/odd/odd_monitoring_logical_architecture.sysml"
GUIDE_FRAME_BULLET = (
    f"[SysML logical architecture]({GUIDE_MODEL_LINK}): "
    "`DE4SDV_ODDMonitoringLogicalArchitecture`, holding five logical elements, eleven connections, seven "
    "function allocations and three review views."
)
GUIDE_STATUS_NEW = (
    "**Status: Phases 0 to 7 (framing, concerns, operational context, capability classification, needs, "
    "requirements, functional architecture and logical architecture), proposal.** "
    "No physical realization, implementation or simulation run exists in this slice. "
    "No hardware sensor, safety, SOTIF, compliance or product-line admission claim exists either."
)
GUIDE_STATUS_OLD = (
    "**Status: Phases 0 to 6 (framing, concerns, operational context, capability classification, needs, "
    "requirements and functional architecture), proposal.**"
)
GUIDE_NEXT_NEW = (
    "The next model obligation is **Phase 8**: allocate the five logical elements to physical and software "
    "elements (`logicalElementAllocatedToPhysicalElement`) after the readiness probe checks `Town06_Opt` "
    "observability."
)
GUIDE_NEXT_OLD = "The next model obligation is **Phase 7**"

GUIDE_OPENING = (
    f"Phase 7 gives the runtime ODD monitor five logical elements in `{PACKAGE}`. "
    "`ODDComplianceMonitorLogicalSystem` specializes `ODDComplianceMonitorFunctionalBoundary` under the "
    "`LogicalArchitecture` anchor, so it keeps the five boundary ports. "
    "Native untyped allocations assign each of the seven Phase 6 functions to its carrying logical element. "
    "On 2026-12-05, the owner chose five logical elements for seven functions. "
    "Functions share a logical element when nothing asks for separate placement. "
    "They split where a requirement constrains an exchange, an observability boundary isolates observation "
    "sources or publication stays one-way."
)

GUIDE_ELEMENTS = [
    (
        "`oddRulesetAuthority` carries `oddLoadProjectedODDRuleset` and `oddRecordMonitorRunIdentity` "
        "(`REQ-ODD-001`, `REQ-ODD-013`). "
        "Both functions share startup custody before the first COD sample with zero downstream runtime input, "
        "so they share one logical element."
    ),
    (
        "`oddObservationSupervisor` carries `oddSuperviseCODObservations` (`REQ-ODD-002`, `REQ-ODD-005`, "
        "`REQ-ODD-007`). "
        "It keeps onboard vehicle observations and external world observations on separate inputs "
        "(`gapODDObservabilityOracleVsOnboard`) and enforces `200 ms` freshness before compliance logic, so it "
        "stands alone."
    ),
    (
        "`oddComplianceEvaluator` carries `oddEvaluateCODCompliance` (`REQ-ODD-002`, `REQ-ODD-005`, "
        "`REQ-ODD-007`, `REQ-ODD-010`). "
        "It owns `100 ms` fail-closed state classification and `3.0 s` to `3.5 s` continuous recovery "
        "hysteresis. "
        "It stands alone as the single compliance state authority."
    ),
    (
        "`oddEngagementGate` carries `oddTriggerControlledDisengagement` and `oddGateHighwayEngagement` "
        "(`REQ-ODD-003` to `REQ-ODD-007`, `REQ-ODD-011`). "
        "Exit triggering and engagement gating share active-assistance state, the post-disengagement latch and "
        "the single gate output, so both share one logical element."
    ),
    (
        "`oddStatusPublisher` carries `oddPublishMonitorStatus` (`REQ-ODD-008`). "
        "It publishes state and active cause within `200 ms` on a separate channel and feeds zero upstream "
        "element (`gapODDHmiPresentationBoundaryOpen`), so it stands alone."
    ),
]

GUIDE_EXCHANGES = (
    "Five boundary delegations link the inherited ports to the elements that take or provide their items. "
    "They keep onboard and external observations on separate inputs and leave zero port to the independent "
    "emergency braking path. "
    "Inside, projected ruleset bounds run from `oddRulesetAuthority` to `oddObservationSupervisor` and "
    "`oddComplianceEvaluator`. "
    "Supervised COD samples run from `oddObservationSupervisor` to `oddComplianceEvaluator`. "
    "Compliance assessments run from `oddComplianceEvaluator` to `oddEngagementGate` and "
    "`oddStatusPublisher`, and gate decision events run from `oddEngagementGate` to `oddStatusPublisher`. "
    "Zero connections feed back from `oddEngagementGate` or `oddStatusPublisher` to upstream elements. "
    "`REQ-ODD-009` constrains the platform path carrying monitor outputs, and `REQ-ODD-012` forbids "
    "commands, gates or overrides to the independent emergency braking path. "
    "Phase 8 carries both design constraints by the elements that it places on those paths."
)

GUIDE_VIEWS = (
    "Three views publish Phase 7: the logical structure tree (`oddMonitoringLogicalStructureView`), the "
    "function-to-logical-element mapping matrix (`oddMonitoringFunctionMappingView`) and the internal "
    "exchange interconnection diagram (`oddMonitoringInternalExchangeView`). "
    "`tests/test_odd_monitoring_logical_architecture.py` pins the five elements, eleven connections, "
    "acyclic one-way flow, seven allocations, three views, package skeleton and guide parity."
)

TEST_FILE = "tests/test_odd_monitoring_logical_architecture.py"

SKELETON = """\
/*…*/
package DE4SDV_ODDMonitoringLogicalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDComplianceMonitorFunctionalBoundary;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDMonitoringFunctionalFlow;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::oddMonitoringFunctionalFlow;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDOnboardObservationInbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDExternalWorldObservationInbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDAssistanceActivationRequestInbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDEngagementGateOutbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDStatusPublicationOutbound;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDProjectedRulesetBounds;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDSupervisedCODSample;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDComplianceAssessment;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDGateDecisionEvent;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;
  /* The ports of the exchanges inside the runtime ODD monitor */
  port def ODDRulesetBoundsOutbound {
    doc /*…*/
    out item oddRulesetBounds : ODDProjectedRulesetBounds;
  port def ODDRulesetBoundsInbound {
    doc /*…*/
    in item oddRulesetBounds : ODDProjectedRulesetBounds;
  port def ODDSupervisedCODSampleOutbound {
    doc /*…*/
    out item oddSupervisedSample : ODDSupervisedCODSample;
  port def ODDSupervisedCODSampleInbound {
    doc /*…*/
    in item oddSupervisedSample : ODDSupervisedCODSample;
  port def ODDComplianceAssessmentOutbound {
    doc /*…*/
    out item oddComplianceAssessment : ODDComplianceAssessment;
  port def ODDComplianceAssessmentInbound {
    doc /*…*/
    in item oddComplianceAssessment : ODDComplianceAssessment;
  port def ODDGateDecisionEventOutbound {
    doc /*…*/
    out item oddGateEvent : ODDGateDecisionEvent;
  port def ODDGateDecisionEventInbound {
    doc /*…*/
    in item oddGateEvent : ODDGateDecisionEvent;
  /* The five logical elements of the runtime ODD monitor */
  part def ODDRulesetAuthority {
    doc /*…*/
    port oddRulesetBoundsOut : ODDRulesetBoundsOutbound;
  part def ODDObservationSupervisor {
    doc /*…*/
    port oddOnboardInputIn : ODDOnboardObservationInbound;
    port oddWorldInputIn : ODDExternalWorldObservationInbound;
    port oddSupervisorRulesetIn : ODDRulesetBoundsInbound;
    port oddSupervisedSampleOut : ODDSupervisedCODSampleOutbound;
  part def ODDComplianceEvaluator {
    doc /*…*/
    port oddEvaluatorRulesetIn : ODDRulesetBoundsInbound;
    port oddSupervisedSampleIn : ODDSupervisedCODSampleInbound;
    port oddComplianceAssessmentOut : ODDComplianceAssessmentOutbound;
  part def ODDEngagementGate {
    doc /*…*/
    port oddDriverRequestIn : ODDAssistanceActivationRequestInbound;
    port oddGateAssessmentIn : ODDComplianceAssessmentInbound;
    port oddGateCommandOut : ODDEngagementGateOutbound;
    port oddGateDecisionEventOut : ODDGateDecisionEventOutbound;
  part def ODDStatusPublisher {
    doc /*…*/
    port oddStatusAssessmentIn : ODDComplianceAssessmentInbound;
    port oddStatusGateEventIn : ODDGateDecisionEventInbound;
    port oddStatusOutputOut : ODDStatusPublicationOutbound;
  /* The runtime ODD monitor one level inside its boundary */
  #LogicalArchitecture part def ODDComplianceMonitorLogicalSystem :> ODDComplianceMonitorFunctionalBoundary {
    doc /*…*/
    part oddRulesetAuthority : ODDRulesetAuthority;
    part oddObservationSupervisor : ODDObservationSupervisor;
    part oddComplianceEvaluator : ODDComplianceEvaluator;
    part oddEngagementGate : ODDEngagementGate;
    part oddStatusPublisher : ODDStatusPublisher;
    connection oddOnboardObservationDelegation connect onboardObservationIn to \
oddObservationSupervisor.oddOnboardInputIn;
    connection oddExternalWorldObservationDelegation connect externalWorldObservationIn to \
oddObservationSupervisor.oddWorldInputIn;
    connection oddActivationRequestDelegation connect activationRequestIn to \
oddEngagementGate.oddDriverRequestIn;
    connection oddEngagementGateDelegation connect oddEngagementGate.oddGateCommandOut to engagementGateOut;
    connection oddStatusPublicationDelegation connect oddStatusPublisher.oddStatusOutputOut to statusPublicationOut;
    connection oddRulesetToSupervisorExchange connect oddRulesetAuthority.oddRulesetBoundsOut to \
oddObservationSupervisor.oddSupervisorRulesetIn;
    connection oddRulesetToEvaluatorExchange connect oddRulesetAuthority.oddRulesetBoundsOut to \
oddComplianceEvaluator.oddEvaluatorRulesetIn;
    connection oddSupervisedSampleExchange connect oddObservationSupervisor.oddSupervisedSampleOut to \
oddComplianceEvaluator.oddSupervisedSampleIn;
    connection oddAssessmentToGateExchange connect oddComplianceEvaluator.oddComplianceAssessmentOut to \
oddEngagementGate.oddGateAssessmentIn;
    connection oddAssessmentToPublisherExchange connect oddComplianceEvaluator.oddComplianceAssessmentOut to \
oddStatusPublisher.oddStatusAssessmentIn;
    connection oddGateEventToPublisherExchange connect oddEngagementGate.oddGateDecisionEventOut to \
oddStatusPublisher.oddStatusGateEventIn;
  part oddComplianceMonitorLogicalSystem : ODDComplianceMonitorLogicalSystem {
    doc /*…*/
  /* Function-to-logical-element allocations (allocatedTo) */
  allocation oddLoadRulesetAllocation allocate \
ODDMonitoringFunctionalFlow::oddLoadProjectedODDRuleset to \
ODDComplianceMonitorLogicalSystem::oddRulesetAuthority;
  allocation oddRecordRunIdentityAllocation allocate \
ODDMonitoringFunctionalFlow::oddRecordMonitorRunIdentity to \
ODDComplianceMonitorLogicalSystem::oddRulesetAuthority;
  allocation oddSuperviseCODAllocation allocate \
ODDMonitoringFunctionalFlow::oddSuperviseCODObservations to \
ODDComplianceMonitorLogicalSystem::oddObservationSupervisor;
  allocation oddEvaluateComplianceAllocation allocate \
ODDMonitoringFunctionalFlow::oddEvaluateCODCompliance to \
ODDComplianceMonitorLogicalSystem::oddComplianceEvaluator;
  allocation oddTriggerDisengagementAllocation allocate \
ODDMonitoringFunctionalFlow::oddTriggerControlledDisengagement to \
ODDComplianceMonitorLogicalSystem::oddEngagementGate;
  allocation oddGateEngagementAllocation allocate \
ODDMonitoringFunctionalFlow::oddGateHighwayEngagement to \
ODDComplianceMonitorLogicalSystem::oddEngagementGate;
  allocation oddPublishStatusAllocation allocate \
ODDMonitoringFunctionalFlow::oddPublishMonitorStatus to \
ODDComplianceMonitorLogicalSystem::oddStatusPublisher;
  /* Views */
  concern oddMonitoringLogicalStructureConcern : ConceptualStructureConcern {
    doc /*…*/
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  view oddMonitoringLogicalStructureView {
    viewpoint oddLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame oddMonitoringLogicalStructureConcern;
    expose oddComplianceMonitorLogicalSystem;
    expose oddComplianceMonitorLogicalSystem::oddRulesetAuthority;
    expose oddComplianceMonitorLogicalSystem::oddObservationSupervisor;
    expose oddComplianceMonitorLogicalSystem::oddComplianceEvaluator;
    expose oddComplianceMonitorLogicalSystem::oddEngagementGate;
    expose oddComplianceMonitorLogicalSystem::oddStatusPublisher;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  concern oddMonitoringFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*…*/
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  view oddMonitoringFunctionMappingView : MVD::MatrixView {
    viewpoint oddFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame oddMonitoringFunctionMappingConcern;
    view :>> rowView {
      expose oddMonitoringFunctionalFlow::oddLoadProjectedODDRuleset;
      expose oddMonitoringFunctionalFlow::oddRecordMonitorRunIdentity;
      expose oddMonitoringFunctionalFlow::oddSuperviseCODObservations;
      expose oddMonitoringFunctionalFlow::oddEvaluateCODCompliance;
      expose oddMonitoringFunctionalFlow::oddTriggerControlledDisengagement;
      expose oddMonitoringFunctionalFlow::oddGateHighwayEngagement;
      expose oddMonitoringFunctionalFlow::oddPublishMonitorStatus;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    view :>> columnView {
      expose ODDComplianceMonitorLogicalSystem::oddRulesetAuthority;
      expose ODDComplianceMonitorLogicalSystem::oddObservationSupervisor;
      expose ODDComplianceMonitorLogicalSystem::oddComplianceEvaluator;
      expose ODDComplianceMonitorLogicalSystem::oddEngagementGate;
      expose ODDComplianceMonitorLogicalSystem::oddStatusPublisher;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    view :>> cellView {
      expose DE4SDV_ODDMonitoringLogicalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
  concern oddMonitoringInternalExchangeConcern : ConceptualInternalExchangeConcern {
    doc /*…*/
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  view oddMonitoringInternalExchangeView {
    viewpoint oddInternalExchangeViewpoint : SystemInternalExchangeViewpoint {
      frame oddMonitoringInternalExchangeConcern;
    expose oddComplianceMonitorLogicalSystem;
    expose oddComplianceMonitorLogicalSystem::**;
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
"""


def _raw() -> str:
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(re.sub(r"//\*.*?\*/", "", _raw(), flags=re.S))


def _flat(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*(?!/)\s?", "", text).split())


def _doc(declaration: str) -> str:
    assert _raw().count(declaration) == 1, f"{declaration}: one copy in the file, so no note holds a decoy"
    body = braced_body(_raw(), declaration)
    match = re.match(r"\s*doc\s*/\*(.*?)\*/", body, re.S)
    assert match, f"{declaration}: the doc must open the body"
    return _flat(match.group(1))


def _paragraphs(text: str) -> list[str]:
    return [
        " ".join(re.sub(r"(?m)^\s*\*\s?", "", part).split())
        for part in re.split(r"\n\s*\*\s*\n", text)
        if part.strip()
    ]


def _header_paragraphs() -> list[str]:
    head = _raw().split(f"package {PACKAGE}", 1)[0]
    assert head.startswith("/*") and head.rstrip().endswith("*/")
    return _paragraphs(head.strip()[2:-2])


def _header() -> str:
    return " ".join(_header_paragraphs())


def _direct(body: str) -> str:
    out, depth = [], 0
    for char in body:
        if char == "}":
            depth -= 1
        out.append(char if depth == 0 else " ")
        if char == "{":
            depth += 1
    return "".join(out)


def _system_body() -> str:
    return braced_body(_code(), f"part def {SYSTEM} :> {BOUNDARY}")


def _connections() -> list[tuple[str, str, str]]:
    return re.findall(r"\bconnection\s+(\w+)\s+connect\s+([\w.]+)\s+to\s+([\w.]+)\s*;", _system_body())


def _allocations() -> list[tuple[str, str, str]]:
    code = _code()
    rows = re.findall(r"\ballocation\s+(\w+)(?:\s*:\s*([\w:]+))?\s+allocate\s+(\S+)\s+to\s+([^\s;{]+)\s*;", code)
    assert all(not typed for _, typed, _, _ in rows), "allocations are untyped, as in phase 6"
    assert len(rows) == len(re.findall(r"\ballocation\b", code)) == len(re.findall(r"\ballocate\b", code)), (
        "every allocation has the one form"
    )
    return [(name, source, target) for name, _, source, target in rows]


def _docs() -> list[str]:
    return [_flat(text) for text in re.findall(r"/\*(.*?)\*/", _raw(), re.S)] + [
        _flat(text) for text in re.findall(r"//([^\n]*)", _raw())
    ]


def _port_items() -> dict[str, tuple[str, str, str]]:
    items = {}
    for path in (FUNCTIONAL, MODEL):
        code = strip_comments(path.read_text(encoding="utf-8"))
        for name in re.findall(r"\bport\s+def\s+(\w+)\s*\{", code):
            found = re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", braced_body(code, f"port def {name}"))
            assert len(found) == 1, name
            items[name] = found[0]
    return items


def _skeleton() -> list[str]:
    raw = _raw()
    lines: list[str] = []
    pending, depth, at = "", 0, 0

    def emit(text: str) -> None:
        lines.append("  " * depth + " ".join(text.split()))

    while at < len(raw):
        if raw.startswith("//*", at):
            at = raw.index("*/", at + 3) + 2
        elif raw.startswith("//", at):
            end = raw.find("\n", at)
            at = len(raw) if end < 0 else end
        elif raw.startswith("/*", at):
            end = raw.index("*/", at + 2) + 2
            if re.fullmatch(r"\s*(?:doc|comment)\b[\w\s:,]*", pending) or not (lines or pending.strip()):
                emit(pending + " /*…*/")
                pending = ""
            elif pending.strip():
                pending += " /* " + " ".join(raw[at + 2 : end - 2].split()) + " */ "
            else:
                emit("/* " + " ".join(raw[at + 2 : end - 2].split()) + " */")
            at = end
        elif raw[at] in "\"'":
            end = raw.index(raw[at], at + 1) + 1
            pending += raw[at:end]
            at = end
        elif raw[at] == "{":
            emit(pending + " {")
            pending, depth, at = "", depth + 1, at + 1
        elif raw[at] == ";":
            emit(pending + ";")
            pending, at = "", at + 1
        elif raw[at] == "}":
            if pending.strip():
                emit(pending)
            assert depth > 0, "a } that closes no body"
            pending, depth, at = "", depth - 1, at + 1
        else:
            pending += raw[at]
            at += 1
    if pending.strip():
        emit(pending)
    assert depth == 0, "a body that is never closed"
    return lines


def _guide() -> str:
    return GUIDE.read_text(encoding="utf-8")


def _guide_section(guide: str, heading: str = GUIDE_HEADING) -> str:
    return guide.split(heading + "\n", 1)[1].split("\n## ", 1)[0]


def test_the_charter_names_the_package_after_the_functional_architecture():
    charter = braced_body(
        strip_comments(FRAMING.read_text(encoding="utf-8")),
        "item oddMonitoringCharter : IncrementCharter",
    )
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(FUNCTIONAL_PACKAGE) + 1
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_the_header_states_its_text_of_record():
    assert _header_paragraphs() == HEADER_PARAGRAPHS


def test_the_package_imports_one_by_one():
    imports = re.findall(r"^\s*private\s+import\s+([\w:*]+)\s*;", _code(), re.M)
    assert sorted(imports) == sorted(IMPORTS), "the imports, each once; their order is free"
    assert len(re.findall(r"\bimport\b", _code())) == len(IMPORTS)
    assert not re.search(r"\bpublic\s+import\b", _code())


def test_the_five_elements_are_plain_parts_under_the_logical_anchor():
    code = _code()
    declared = re.findall(r"\bpart\s+def\s+(\w+)\s*\{", code)
    assert declared == [definition for definition, _ in ELEMENTS.values()]
    assert "LogicalAllocationElement" not in code
    assert re.search(rf"#LogicalArchitecture\s+part\s+def\s+{SYSTEM}\s*:>\s*{BOUNDARY}\s*\{{", code)
    assert re.findall(r"\bpart\s+def\s+(\w+)", code) == declared + [SYSTEM]
    for definition, _ in ELEMENTS.values():
        assert _doc(f"part def {definition}").startswith("Carries "), definition


def test_the_system_is_the_boundary_of_phase_6_one_level_inside_and_owns_the_five_elements():
    code = _code()
    assert re.search(rf"#LogicalArchitecture\s+part\s+def\s+{SYSTEM}\s*:>\s*{BOUNDARY}\s*\{{", code)
    functional = strip_comments(FUNCTIONAL.read_text(encoding="utf-8"))
    assert re.search(rf"\bpart\s+def\s+{BOUNDARY}\s*:>\s*{SOI}\s*\{{", functional), "the chain runs to the SoI"
    body = _direct(_system_body())
    owned = re.findall(r"^\s*part\s+(\w+)\s*:\s*(\w+)\s*[;{]", body, re.M)
    assert owned == [(usage, definition) for usage, (definition, _) in ELEMENTS.items()]
    assert len(re.findall(r"\bpart\b", body)) == len(ELEMENTS)
    assert re.findall(rf"^\s*part\s+(\w+)\s*:\s*{SYSTEM}\s*[{{;=]", code, re.M) == [SYSTEM_USAGE]
    assert re.findall(rf"\b(\w+)\s*:(?![:>])\s*{SYSTEM}\b", code) == [SYSTEM_USAGE], "nothing else is typed by it"
    assert braced_body(code, f"part {SYSTEM_USAGE} : {SYSTEM}").split() == ["doc"], "the usage adds nothing"
    package = _direct(braced_body(code, f"package {PACKAGE}"))
    assert re.findall(r"\bpart\s+(?!def\b)(\w+)\s*:", package) == [SYSTEM_USAGE]
    roles = "|".join(definition for definition, _ in ELEMENTS.values())
    assert re.findall(rf"\b(\w+)\s*:(?![:>])\s*({roles})\b", code) == [
        (usage, definition) for usage, (definition, _) in ELEMENTS.items()
    ]
    assert re.findall(r"\bpart\s+(?!def\b)(\w+)", code) == [*ELEMENTS, SYSTEM_USAGE]
    assert len(re.findall(r"\bport\s+(?!def\b)\w+", code)) == sum(len(ports) for ports in PORTS.values()) == 15
    assert len(re.findall(r"\bconnect\b", code)) == len(CONNECTIONS) == 11
    assert not re.search(rf"(?<!:):(?!:)\s*(?:{BOUNDARY}|{SOI})\b", code), "no usage of the boundary or the SoI"
    assert not re.search(rf"\b{SOI}\b", code)
    assert not re.search(r"\bport\b", body), "boundary ports are inherited, never redeclared"


@pytest.mark.parametrize("definition", sorted(PORTS), ids=sorted(PORTS))
def test_each_element_declares_exactly_its_ports(definition):
    body = braced_body(_code(), f"part def {definition}")
    assert re.findall(r"\bport\s+(\w+)\s*:\s*(\w+)\s*;", body) == PORTS[definition]
    assert len(re.findall(r"\bport\b", body)) == len(PORTS[definition])
    assert not re.search(r"\b(part|action|perform|exhibit|flow|item|attribute|connection|ref)\b", body), (
        "the logical element definition has ports and nothing else"
    )


def test_the_inner_ports_carry_each_internal_item_in_one_direction():
    code = _code()
    assert re.findall(r"\bport\s+def\s+(\w+)", code) == list(INTERNAL_PORT_ITEMS)
    for port_def, (direction, item, item_type) in INTERNAL_PORT_ITEMS.items():
        body = braced_body(code, f"port def {port_def}")
        assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", body) == [
            (direction, item, item_type)
        ], port_def
        assert body.split()[0] == "doc" and len(re.findall(r"\b(?:item|attribute|port|ref|in|out)\b", body)) == 2, (
            port_def
        )
    assert not re.search(r"\bitem\s+def\b", code), "the items are phase 2's and phase 6's"
    for port_def in BOUNDARY_PORTS.values():
        assert not re.search(rf"\bport\s+def\s+{port_def}\b", code), "the boundary port definitions are phase 6's"
    functional = strip_comments(FUNCTIONAL.read_text(encoding="utf-8"))
    boundary = braced_body(functional, f"part def {BOUNDARY} :> {SOI}")
    assert dict(re.findall(r"\bport\s+(\w+)\s*:\s*(\w+)\s*;", boundary)) == BOUNDARY_PORTS


def test_the_exchanges_are_exactly_these_eleven_connections():
    connections = _connections()
    assert connections == CONNECTIONS
    body = _system_body()
    assert len(re.findall(r"\bconnect\b", body)) == len(CONNECTIONS)
    assert len(re.findall(r"\bconnection\b", _code())) == len(CONNECTIONS)
    assert not re.search(r"\b(flow|bind|binding|interface|message|succession)\b", _code()), (
        "the file's only exchanges are the system's eleven connections"
    )
    for _, *ends in connections:
        for end in ends:
            if "." in end:
                element, port = end.split(".")
                assert port in dict(PORTS[ELEMENTS[element][0]]), end
            else:
                assert end in BOUNDARY_PORTS, end


def test_each_connection_runs_in_the_direction_of_its_port_items():
    items = _port_items()
    for name, source, target in _connections():
        ends = []
        for end in (source, target):
            if "." in end:
                element, port = end.split(".")
                ends.append(("part", items[dict(PORTS[ELEMENTS[element][0]])[port]]))
            else:
                ends.append(("frame", items[BOUNDARY_PORTS[end]]))
        (kind_a, (dir_a, _, type_a)), (kind_b, (dir_b, _, type_b)) = ends
        kind = {
            ("frame", "in", "part", "in"): "inbound delegation",
            ("part", "out", "frame", "out"): "outbound delegation",
            ("part", "out", "part", "in"): "exchange",
        }.get((kind_a, dir_a, kind_b, dir_b))
        assert kind == CONNECTION_KINDS[name], (name, kind)
        assert type_a == type_b, (name, type_a, type_b)


def test_the_exchanges_are_acyclic_one_way_and_isolated_from_emergency_braking():
    connections = _connections()
    graph: dict[str, set[str]] = defaultdict(set)
    for name, source, target in connections:
        assert "protectedAEBSPath" not in source and "protectedAEBSPath" not in target, name
        if "." in source and "." in target:
            src_el, dst_el = source.split(".")[0], target.split(".")[0]
            assert src_el != dst_el, f"self-loop on {src_el}: {name}"
            graph[src_el].add(dst_el)
        if source.startswith("oddStatusPublisher."):
            assert name == "oddStatusPublicationDelegation" and target == "statusPublicationOut", name
        if source.startswith("oddEngagementGate."):
            assert (name == "oddEngagementGateDelegation" and target == "engagementGateOut") or (
                name == "oddGateEventToPublisherExchange" and target.startswith("oddStatusPublisher.")
            ), name
        assert not target.startswith("oddRulesetAuthority."), "ruleset authority takes zero runtime inputs"

    # Strict DAG check via topological traversal across all logical elements.
    state: dict[str, int] = {}

    def dfs(node: str) -> None:
        state[node] = 1
        for nxt in graph.get(node, ()):
            assert state.get(nxt, 0) != 1, f"cycle detected involving {node} -> {nxt}"
            if state.get(nxt, 0) == 0:
                dfs(nxt)
        state[node] = 2

    for element in ELEMENTS:
        if state.get(element, 0) == 0:
            dfs(element)

    # Separate observation boundary delegations into oddObservationSupervisor only.
    assert [target for _, source, target in connections if source == "onboardObservationIn"] == [
        "oddObservationSupervisor.oddOnboardInputIn"
    ]
    assert [target for _, source, target in connections if source == "externalWorldObservationIn"] == [
        "oddObservationSupervisor.oddWorldInputIn"
    ]
    assert [target for _, source, target in connections if source == "activationRequestIn"] == [
        "oddEngagementGate.oddDriverRequestIn"
    ]
    assert [source for _, source, target in connections if target == "engagementGateOut"] == [
        "oddEngagementGate.oddGateCommandOut"
    ]
    assert [source for _, source, target in connections if target == "statusPublicationOut"] == [
        "oddStatusPublisher.oddStatusOutputOut"
    ]
    assert "protectedAEBSPath" not in _raw()


def test_the_internal_exchanges_match_the_phase_6_cross_element_flows():
    functional = strip_comments(FUNCTIONAL.read_text(encoding="utf-8"))
    flow_body = braced_body(functional, f"action def {FLOW}")
    fn_defs = dict(re.findall(r"^\s*action\s+(\w+)\s*:\s*(\w+)\s*[{;]", flow_body, re.M))
    fn_param_types: dict[tuple[str, str], str] = {}
    for fn_usage, fn_def in fn_defs.items():
        def_body = braced_body(functional, f"action def {fn_def}")
        for _dir, param, item_type in re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", def_body):
            fn_param_types[(fn_usage, param)] = item_type

    phase6_flows = re.findall(r"\bflow\s+from\s+(\w+)\.(\w+)\s+to\s+(\w+)\.(\w+)\s*;", flow_body)
    carriers = {function: element for _, function, element in ALLOCATIONS}
    expected_triples: set[tuple[str, str, str]] = set()
    for src_fn, src_param, dst_fn, dst_param in phase6_flows:
        src_type = fn_param_types[(src_fn, src_param)]
        dst_type = fn_param_types[(dst_fn, dst_param)]
        assert src_type == dst_type, (src_fn, src_param, src_type, dst_fn, dst_param, dst_type)
        if carriers[src_fn] != carriers[dst_fn]:
            expected_triples.add((carriers[src_fn], carriers[dst_fn], src_type))

    port_items = _port_items()
    actual_triples: set[tuple[str, str, str]] = set()
    for _name, source, target in _connections():
        if "." in source and "." in target:
            src_el, src_port = source.split(".")
            dst_el, dst_port = target.split(".")
            src_item_type = port_items[dict(PORTS[ELEMENTS[src_el][0]])[src_port]][2]
            dst_item_type = port_items[dict(PORTS[ELEMENTS[dst_el][0]])[dst_port]][2]
            assert src_item_type == dst_item_type, (source, src_item_type, target, dst_item_type)
            actual_triples.add((src_el, dst_el, src_item_type))

    assert actual_triples == expected_triples


def test_each_function_is_allocated_to_the_element_the_owner_decided():
    rows = _allocations()
    assert rows == [(name, f"{FLOW}::{function}", f"{SYSTEM}::{element}") for name, function, element in ALLOCATIONS]
    carried: dict[str, list[str]] = {}
    for _, function, element in ALLOCATIONS:
        carried.setdefault(element, []).append(function)
    assert carried == {usage: list(functions) for usage, (_, functions) in ELEMENTS.items()}
    assert carried["oddRulesetAuthority"] == ["oddLoadProjectedODDRuleset", "oddRecordMonitorRunIdentity"]
    assert carried["oddObservationSupervisor"] == ["oddSuperviseCODObservations"]
    assert carried["oddComplianceEvaluator"] == ["oddEvaluateCODCompliance"]
    assert carried["oddEngagementGate"] == ["oddTriggerControlledDisengagement", "oddGateHighwayEngagement"]
    assert carried["oddStatusPublisher"] == ["oddPublishMonitorStatus"]
    assert sorted(function for _, function, _ in ALLOCATIONS) == sorted(FUNCTIONS)
    assert "Five logical elements carry seven functions (owner decision of 2026-12-05)." in _header_paragraphs()[3]


def test_the_functions_allocated_are_the_seven_of_phase_6():
    functional = strip_comments(FUNCTIONAL.read_text(encoding="utf-8"))
    flow = braced_body(functional, f"action def {FLOW}")
    declared = re.findall(r"^\s*action\s+(\w+)\s*:\s*\w+\s*[{;]", flow, re.M)
    assert declared == list(FUNCTIONS)


@pytest.mark.parametrize("definition", sorted(ELEMENT_DOCS), ids=sorted(ELEMENT_DOCS))
def test_each_element_states_its_text_of_record(definition):
    assert _doc(f"part def {definition}") == ELEMENT_DOCS[definition]


def test_the_system_its_usage_and_its_ports_state_their_texts_of_record():
    assert _doc(f"part def {SYSTEM} :> {BOUNDARY}") == SYSTEM_DOC
    assert _doc(f"part {SYSTEM_USAGE} : {SYSTEM}") == USAGE_DOC
    for port_def, text in PORT_DOCS.items():
        assert _doc(f"port def {port_def}") == text, port_def


def test_the_notes_of_the_file_are_exactly_the_two_of_the_system_definition():
    raw = _raw()
    assert [" ".join(note.split()) for note in re.findall(r"//(?!\*)([^\n]*)", raw)] == NOTES
    assert "//*" not in raw, "no multi-line note"
    system = braced_body(raw, f"part def {SYSTEM} :> {BOUNDARY}")
    assert [" ".join(note.split()) for note in re.findall(r"//([^\n]*)", system)] == NOTES


def test_the_package_publishes_exactly_one_view_per_question():
    declared = re.findall(r"^\s*view\s+(\w+)\s*(?::\s*(?!>)[\w:]+)?\s*\{", _code(), re.M)
    assert declared == list(VIEWS)
    assert len(re.findall(r"\bview\s+(?!:>>)\w+", _code())) == len(VIEWS)


@pytest.mark.parametrize("view_name", sorted(VIEWS), ids=sorted(VIEWS))
def test_each_view_frames_its_concern_and_exposes_its_content(view_name):
    view_type, render, exposes, frames, viewpoint_usage = VIEWS[view_name]
    code = _code()
    header = rf"\bview\s+{view_name}\s*" + (rf":\s*{re.escape(view_type)}\s*" if view_type else "") + r"\{"
    assert re.search(header, code), view_name
    view = braced_body(code, f"view {view_name}" + (f" : {view_type}" if view_type else ""))
    viewpoint = braced_body(view, f"viewpoint {viewpoint_usage}")
    assert re.findall(r"\bframe\s+(\w+)\s*;", viewpoint) == frames
    assert re.search(rf"viewpoint\s+{viewpoint_usage}\s*:\s*{VIEWPOINTS[frames[0]]}\s*\{{", view), view_name
    assert len(re.findall(r"\bviewpoint\b", view)) == 1
    assert len(re.findall(r"\bframe\b", view)) == 1
    assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", view) == exposes
    assert len(re.findall(r"\bexpose\b", view)) == len(exposes)
    if render:
        assert re.findall(r"\brender\s+[^;]+;", view) == [render]
    else:
        assert "render" not in view, "the view type selects the kind"


def test_the_matrix_maps_the_functions_to_the_elements_with_reference_elements():
    view = braced_body(_code(), f"view {MATRIX_VIEW} : MVD::MatrixView")
    rows = braced_body(view, "view :>> rowView")
    columns = braced_body(view, "view :>> columnView")
    cells = braced_body(view, "view :>> cellView")
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", rows) == [f"{FLOW_USAGE}::{function}" for function in FUNCTIONS]
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", columns) == [f"{SYSTEM}::{element}" for element in ELEMENTS]
    for axis in (rows, columns):
        assert re.findall(r"\battribute\s+[^;]+;", axis) == [
            "attribute :>> includeReferenceElements = true;",
            "attribute :>> representation = Rep::name;",
        ]
    assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", cells) == [f"{PACKAGE}::*"]
    assert re.findall(r"\battribute\s+[^;]+;", cells) == [
        "attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;"
    ]
    assert not re.search(r"\bfilter\b", view), "the allocations are the cells; no filter of the matrix hides them"
    assert re.findall(r"\bview\s+:>>\s*(\w+)", view) == ["rowView", "columnView", "cellView"]
    from scripts.render_grid_csv import GRID_METADATA

    metadata = GRID_METADATA[f"matrix-{MATRIX_VIEW}"]
    assert (metadata.title, metadata.description, metadata.row_label, metadata.column_label) == GRID


def test_the_diagrams_draw_the_elements_without_the_allocations():
    for view_name in (STRUCTURE_VIEW, EXCHANGE_VIEW):
        view = braced_body(_code(), f"view {view_name}")
        assert re.findall(r"\bfilter\s+([^;]+);", view) == ["not (@ SysML::AllocationUsage)"], view_name
    view = braced_body(_code(), f"view {EXCHANGE_VIEW}")
    assert re.findall(r"\battribute\s+(\w+)\s*=\s*([^;]+);", view) == [
        ("depth", "-1"),
        ("showAnnotationRows", "false"),
    ]
    assert len(re.findall(r"\battribute\b", view)) == 2
    assert "attribute" not in braced_body(_code(), f"view {STRUCTURE_VIEW}")


@pytest.mark.parametrize("concern_name", sorted(CATALOGUE_CONCERNS), ids=sorted(CATALOGUE_CONCERNS))
def test_each_phase_7_concern_is_typed_by_the_catalogue_and_held_by_the_party_it_serves(concern_name):
    catalogue, stakeholders = CATALOGUE_CONCERNS[concern_name]
    concern = braced_body(_code(), f"concern {concern_name} : {catalogue}")
    assert concern.split()[0] == "doc"
    members = re.findall(r"\b(subject|stakeholder|require|assume|attribute|ref)\b", concern)
    assert members == ["subject"] + ["stakeholder"] * len(stakeholders)
    assert re.search(r"\bsubject\s*;", concern)
    assert re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", concern) == stakeholders
    assert _doc(f"concern {concern_name} : {catalogue}") == CONCERN_DOCS[concern_name]
    assert len(re.findall(r"\bconcern\s+\w+\s*:", _code())) == len(CATALOGUE_CONCERNS)


def test_no_doc_of_the_package_and_no_sentence_of_the_guide_section_names_a_technology_or_a_claim():
    docs = _docs()
    assert len(docs) >= 24, "the population of the check must not be vacuous"
    prose = re.sub(r"\]\([^)]*\)", " ", _guide_section(_guide())).replace("`", "")
    for text in docs + [" ".join(prose.split())]:
        found = [ban.search(text).group(0) for ban in BANS if ban.search(text)]
        assert not found, (text[:80], found)
    assert check_naming.check_identifier_tokens_in_text(_raw(), display_path=MODEL.name, suffix=".sysml") == []
    assert check_prose_clarity.check_text(_raw(), path=MODEL.relative_to(ROOT).as_posix(), suffix=".sysml") == []


def test_the_package_types_no_signal_and_holds_no_other_kind():
    code = _code()
    assert "VSS" not in _raw() and "COVESA" not in _raw() and "DE4SDV_VSS_Extensions" not in code
    assert not re.search(r":\s*Vehicle_\w+", code), "VSS typing starts at phase 8"
    assert not re.search(
        r"\b(item\s+def|ref\s+part|ref|perform|exhibit|state|action|dependency|satisfy|refine|"
        r"alias|attribute\s+def|enum|calc|constraint|requirement|occurrence)\b",
        code,
    )
    assert not re.search(rf"^\s*part\s+\w+\s*:\s*{SYSTEM}\s*=", code, re.M), "the usage is bound to nothing"
    assert not re.search(
        r":>>?\s*\w*[Cc]ontext\w*|oddMonitoringOperationalContext|\boddComplianceMonitor\b",
        code,
    ), "the usage is bound to no context part"
    assert not re.search(r"\breq[A-Z]\w*", code), "REQ-ODD-009 and REQ-ODD-012 stay with phase 8; no req link here"
    assert "NeedsRequirements" not in code
    assert not re.search(r"[^\x00-\x7f]", code), "the code is ASCII: only docs and comments hold other characters"


def test_the_package_is_exactly_its_skeleton():
    expected = SKELETON.replace("\\\n", "").splitlines()
    actual = _skeleton()
    assert len(expected) >= 140, "the skeleton must not be vacuous"
    for number, (line, pinned) in enumerate(zip_longest(actual, expected), 1):
        assert line == pinned, f"skeleton line {number}: {line!r}, pinned {pinned!r}"


def test_the_package_declares_no_name_that_another_model_package_declares():
    kinds = r"(?:package|part def|port def|part|port|item|connection|allocation|concern|view|viewpoint)"
    anywhere = re.compile(rf"\b{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    declared = set(anywhere.findall(_code()))
    assert declared == DECLARED_NAMES
    assert len(declared) == 67, f"expected 67 declared names, got {len(declared)}"
    assert all(name.startswith(("odd", "ODD")) for name in declared - {PACKAGE}), sorted(
        name for name in declared if not name.startswith(("odd", "ODD"))
    )
    definitions = re.compile(r"\b\w+\s+def\s+(\w+)")
    usages = re.compile(rf"\b(?:package|{'|'.join(USAGE_KINDS)})\s+(?:<'[^']*'>\s*)?(?=(\w+))")
    top_level = re.compile(rf"(?m)^  (?:\w+\s+def|package|{'|'.join(USAGE_KINDS)})\s+(?:<'[^']*'>\s*)?(\w+)")
    taken: dict[str, list[str]] = {}
    scanned = 0
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            scanned += 1
            code = strip_comments(path.read_text(encoding="utf-8"))
            for name in definitions.findall(code) + usages.findall(code):
                if name in declared:
                    taken.setdefault(name, []).append(path.name)
            for name in top_level.findall(code):
                if name in declared:
                    taken.setdefault(name, []).append(f"{path.name} (top level)")
    assert scanned > 100, "the population of the scan must not be vacuous"
    assert not taken, f"declared in another package too: {taken}"


def test_the_allocation_file_is_governed_with_its_five_endpoint_definitions():
    import test_trace_allocation_completeness as trace

    assert trace.ODD_L == MODEL
    assert trace.ALLOCATION_FILES[trace.ODD_L] == (
        (trace.ODD_L, trace.ODD_F),
        {(trace.FUNCTION, trace.LOGICAL): len(ALLOCATIONS)},
        {},
        (trace.FUNCTION, trace.LOGICAL),
    )
    assert trace.LAYER_ANCHORS[trace.ODD_L] == ("LogicalArchitecture", {SYSTEM})
    assert trace.GOVERNED[trace.ODD_L] == {d for d, _ in ELEMENTS.values()}
    assert trace.LINEAGE_FILES.index(trace.ODD_L) == trace.LINEAGE_FILES.index(trace.ODD_F) + 1


def test_the_guide_has_a_phase_7_section_and_names_the_next_obligation():
    guide = _guide()
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert (
        guide.index("## Functional architecture (Phase 6)")
        < guide.index(GUIDE_HEADING)
        < guide.index("## What the framing already records as open")
    )
    frame_sec = " ".join(_guide_section(guide, "## Authoritative frame").split())
    assert GUIDE_FRAME_BULLET in frame_sec
    raw_section = _guide_section(guide)
    blocks = [" ".join(block.split()) for block in re.split(r"\n\s*\n", raw_section.strip())]
    assert blocks == [
        GUIDE_OPENING,
        " ".join(f"- {text}" for text in GUIDE_ELEMENTS),
        GUIDE_EXCHANGES,
        GUIDE_VIEWS,
    ], "every block of the section, whole and in order"
    bullets = re.split(r"\n\s*\n", raw_section.strip())[1]
    items = [" ".join(match[1].split()) for match in re.finditer(r"(?ms)^- (.*?)(?=^- |\Z)", bullets)]
    assert items == list(GUIDE_ELEMENTS), "one item per logical element, in order"
    assert all(line.startswith(("- ", "  ")) for line in bullets.splitlines()), "a two-space hanging indent"
    assert all(len(line) <= 79 for line in raw_section.splitlines()), "the guide wraps at 79"
    flat = " ".join(guide.split())
    assert flat.count(GUIDE_STATUS_NEW) == 1
    assert GUIDE_STATUS_OLD not in flat, "the status line moved to phase 7"
    assert GUIDE_NEXT_NEW in flat
    assert GUIDE_NEXT_OLD not in flat
    assert "logicalElementAllocatedToPhysicalElement" in flat
    check = " ".join(guide.split("## Check the framing change", 1)[1].split())
    assert f"tests/test_odd_monitoring_functional_architecture.py {TEST_FILE} " in check

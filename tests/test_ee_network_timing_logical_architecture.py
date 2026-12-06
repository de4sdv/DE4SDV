"""Content pins for the E/E vehicle-network timing logical architecture (phase 7), not semantic validation.

INC-EE-002 phase 7 gives the timed zonal vehicle network an inside: the technology-independent logical elements that
realize the seven functions of phase 6, one level below the functional boundary. Method Check holds the
DefineLogicalArchitecture rule (each function allocated to a logical element by a native allocation; advisory, each
logical element carries a function). These pins hold what the design decides on top of it:

- the decomposition subject is the system of interest: EETimedVehicleNetworkLogicalSystem specializes the functional
  boundary of phase 6 under the #LogicalArchitecture anchor, keeps its four ports and owns the five logical elements;
  its one usage, eeTimedVehicleNetworkLogicalSystem, exists for the views (SysIDE draws usages, not definitions),
  depicts the context's timedVehicleNetwork and is bound to nothing;
- five logical elements for seven functions (owner decision of 2026-12-05): the timed identity recorder carries
  recordTimedNetworkIdentity, the node clock synchronizer carries synchronizeNodeClocks, the timed command carrier
  carries takeTimedDrivingCommand and carryTimedDrivingCommand, the background traffic carrier carries
  carryCompetingBackgroundTraffic, and the timed actuation end carries checkTimedDrivingCommand and
  applyTimedDrivingCommand;
- each function allocated to its logical element, by untyped native allocations from the definition-nested function
  usages that phase 6 allocated the requirements to;
- the exchanges as connections between typed ports: four delegations from the inherited ports and six internal
  exchanges (carried driving commands from command carrier to actuation end, local clock readings from clock
  synchronizer to actuation end, and four startup identity reports to the identity recorder matching phase 6);
  strict path isolation leaves zero connections between the background traffic carrier and command carriage, clock
  synchronization or actuation; nothing runs back from the actuation end to another loop or carrier element, and the
  driving command enters by one delegation only (REQ-EE-012);
- one view per SAF question of phase 7: logical structure (tree), function mapping (matrix) and internal exchange
  (interconnection), each framed by a phase 7 concern typed by the catalogue;
- no technology, platform, transport, VSS or claim in any doc, and no allocation or trace of REQ-EE-011 or
  REQ-EE-013, which phase 8 carries;
- the texts of record whole, the package skeleton whole, and the guide's Phase 7 section block by block.
"""

from __future__ import annotations

from itertools import zip_longest
from pathlib import Path
import re
import sys

import pytest

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from test_ee_network_timing_functional_architecture import (  # noqa: E402
    APPROVAL,
    BOUNDARY_PORT_USAGES,
    CLAUSE_NUMBER,
    DATED,
    FUNCTIONS as PHASE_6_FUNCTIONS,
    GENERIC_REVIEWERS,
    MODE_WORD,
    NETWORK_NAMES,
    PAST_BEHAVIOR,
    ROUTE_AND_TECHNOLOGY,
)

EE = ROOT / "textual-notation-of-model/packages/features/ee"
MODEL = EE / "ee_network_timing_logical_architecture.sysml"
FUNCTIONAL = EE / "ee_network_timing_functional_architecture.sysml"
FRAMING = EE / "ee_network_timing_framing.sysml"
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
PACKAGE = "DE4SDV_EENetworkTimingLogicalArchitecture"
FUNCTIONAL_PACKAGE = "DE4SDV_EENetworkTimingFunctionalArchitecture"
SYSTEM = "EETimedVehicleNetworkLogicalSystem"
SYSTEM_USAGE = "eeTimedVehicleNetworkLogicalSystem"
BOUNDARY = "EETimedVehicleNetworkFunctionalBoundary"
SOI = "EETimedVehicleNetworkSystem"
FLOW = "EETimedVehicleNetworkFunctionalFlow"
FLOW_USAGE = "eeTimedVehicleNetworkFunctionalFlow"

#: Each logical element of the system, in the order of the owned parts -> (definition, the functions it carries).
ELEMENTS = {
    "eeTimedIdentityRecorder": ("EETimedIdentityRecorder", ("recordTimedNetworkIdentity",)),
    "eeTimedClockSynchronizer": ("EETimedClockSynchronizer", ("synchronizeNodeClocks",)),
    "eeTimedCommandCarrier": (
        "EETimedCommandCarrier",
        ("takeTimedDrivingCommand", "carryTimedDrivingCommand"),
    ),
    "eeTimedBackgroundCarrier": ("EETimedBackgroundCarrier", ("carryCompetingBackgroundTraffic",)),
    "eeTimedActuationEnd": (
        "EETimedActuationEnd",
        ("checkTimedDrivingCommand", "applyTimedDrivingCommand"),
    ),
}
#: The seven functions of phase 6, in the order of the flow.
FUNCTIONS = tuple(PHASE_6_FUNCTIONS)

#: Each logical element definition -> its ports, in order; boundary port defs are those of phase 6.
PORTS = {
    "EETimedIdentityRecorder": [
        ("eeTimedCarrierIdentityIn", "EETimedElementIdentityReportInbound"),
        ("eeTimedBackgroundIdentityIn", "EETimedElementIdentityReportInbound"),
        ("eeTimedClockSyncIdentityIn", "EETimedElementIdentityReportInbound"),
        ("eeTimedActuationIdentityIn", "EETimedElementIdentityReportInbound"),
    ],
    "EETimedClockSynchronizer": [
        ("eeTimedLocalClockOut", "EETimedLocalClockReadingOutbound"),
        ("eeTimedClockSyncIdentityOut", "EETimedElementIdentityReportOutbound"),
    ],
    "EETimedCommandCarrier": [
        ("eeTimedCommandIn", "EETimedDrivingCommandInbound"),
        ("eeTimedCarriedCommandOut", "EETimedCarriedCommandOutbound"),
        ("eeTimedCarrierIdentityOut", "EETimedElementIdentityReportOutbound"),
    ],
    "EETimedBackgroundCarrier": [
        ("eeTimedCompetingTrafficIn", "EETimedCompetingTrafficInbound"),
        ("eeTimedBackgroundTrafficOut", "EETimedBackgroundTrafficOutbound"),
        ("eeTimedBackgroundIdentityOut", "EETimedElementIdentityReportOutbound"),
    ],
    "EETimedActuationEnd": [
        ("eeTimedCarriedCommandIn", "EETimedCarriedCommandInbound"),
        ("eeTimedLocalClockIn", "EETimedLocalClockReadingInbound"),
        ("eeTimedActuationOut", "EETimedActuationOutbound"),
        ("eeTimedActuationIdentityOut", "EETimedElementIdentityReportOutbound"),
    ],
}
#: The ports the system inherits from the boundary of phase 6 -> their port definitions.
BOUNDARY_PORTS = dict(BOUNDARY_PORT_USAGES)
#: The inner port definitions of this package -> (direction, item, item type): one item each, one direction.
INTERNAL_PORT_ITEMS = {
    "EETimedCarriedCommandOutbound": ("out", "eeTimedCarriedCommand", "DrivingCommand"),
    "EETimedCarriedCommandInbound": ("in", "eeTimedCarriedCommand", "DrivingCommand"),
    "EETimedLocalClockReadingOutbound": ("out", "eeTimedLocalClockReading", "EETimedLocalClockReading"),
    "EETimedLocalClockReadingInbound": ("in", "eeTimedLocalClockReading", "EETimedLocalClockReading"),
    "EETimedElementIdentityReportOutbound": (
        "out",
        "eeTimedElementIdentityReport",
        "EETimedElementIdentityReport",
    ),
    "EETimedElementIdentityReportInbound": (
        "in",
        "eeTimedElementIdentityReport",
        "EETimedElementIdentityReport",
    ),
}

#: Every connection of the system, in order: the four delegations, then the six internal exchanges.
CONNECTIONS = [
    ("eeTimedCommandToCarrierDelegation", "drivingCommandIn", "eeTimedCommandCarrier.eeTimedCommandIn"),
    (
        "eeTimedCompetingToBackgroundDelegation",
        "competingTrafficIn",
        "eeTimedBackgroundCarrier.eeTimedCompetingTrafficIn",
    ),
    ("eeTimedActuationFromEndDelegation", "eeTimedActuationEnd.eeTimedActuationOut", "actuationOut"),
    (
        "eeTimedBackgroundFromCarrierDelegation",
        "eeTimedBackgroundCarrier.eeTimedBackgroundTrafficOut",
        "backgroundTrafficOut",
    ),
    (
        "eeTimedCarriedCommandExchange",
        "eeTimedCommandCarrier.eeTimedCarriedCommandOut",
        "eeTimedActuationEnd.eeTimedCarriedCommandIn",
    ),
    (
        "eeTimedLocalClockExchange",
        "eeTimedClockSynchronizer.eeTimedLocalClockOut",
        "eeTimedActuationEnd.eeTimedLocalClockIn",
    ),
    (
        "eeTimedCarrierIdentityExchange",
        "eeTimedCommandCarrier.eeTimedCarrierIdentityOut",
        "eeTimedIdentityRecorder.eeTimedCarrierIdentityIn",
    ),
    (
        "eeTimedBackgroundIdentityExchange",
        "eeTimedBackgroundCarrier.eeTimedBackgroundIdentityOut",
        "eeTimedIdentityRecorder.eeTimedBackgroundIdentityIn",
    ),
    (
        "eeTimedClockSyncIdentityExchange",
        "eeTimedClockSynchronizer.eeTimedClockSyncIdentityOut",
        "eeTimedIdentityRecorder.eeTimedClockSyncIdentityIn",
    ),
    (
        "eeTimedActuationIdentityExchange",
        "eeTimedActuationEnd.eeTimedActuationIdentityOut",
        "eeTimedIdentityRecorder.eeTimedActuationIdentityIn",
    ),
]
#: The kind of each connection, read from the directions of the port items at its two ends.
CONNECTION_KINDS = {
    "eeTimedCommandToCarrierDelegation": "inbound delegation",
    "eeTimedCompetingToBackgroundDelegation": "inbound delegation",
    "eeTimedActuationFromEndDelegation": "outbound delegation",
    "eeTimedBackgroundFromCarrierDelegation": "outbound delegation",
    "eeTimedCarriedCommandExchange": "exchange",
    "eeTimedLocalClockExchange": "exchange",
    "eeTimedCarrierIdentityExchange": "exchange",
    "eeTimedBackgroundIdentityExchange": "exchange",
    "eeTimedClockSyncIdentityExchange": "exchange",
    "eeTimedActuationIdentityExchange": "exchange",
}
#: The four carriage requirements that phase 6 allocates to carryTimedDrivingCommand (two shared with actuation).
CARRIAGE_REQUIREMENTS = {
    "REQ-EE-014": ("reqCarryUnaffectedCommandsUnchanged", {"carryTimedDrivingCommand"}),
    "REQ-EE-016": (
        "reqCarryCommandWithin20MsUnderShapedLoad",
        {"carryTimedDrivingCommand", "checkTimedDrivingCommand", "applyTimedDrivingCommand"},
    ),
    "REQ-EE-017": (
        "reqBoundDelaySpreadWithin5Ms",
        {"carryTimedDrivingCommand", "checkTimedDrivingCommand", "applyTimedDrivingCommand"},
    ),
    "REQ-EE-020": ("reqPassDetectionPartsUnchangedUnderLoad", {"carryTimedDrivingCommand"}),
}

#: The seven allocations, in phase 6 flow order -> (name, function, logical element).
ALLOCATIONS = [
    ("eeTimedRecordNetworkIdentityAllocation", "recordTimedNetworkIdentity", "eeTimedIdentityRecorder"),
    ("eeTimedSynchronizeNodeClocksAllocation", "synchronizeNodeClocks", "eeTimedClockSynchronizer"),
    ("eeTimedTakeDrivingCommandAllocation", "takeTimedDrivingCommand", "eeTimedCommandCarrier"),
    ("eeTimedCarryDrivingCommandAllocation", "carryTimedDrivingCommand", "eeTimedCommandCarrier"),
    (
        "eeTimedCarryCompetingBackgroundTrafficAllocation",
        "carryCompetingBackgroundTraffic",
        "eeTimedBackgroundCarrier",
    ),
    ("eeTimedCheckDrivingCommandAllocation", "checkTimedDrivingCommand", "eeTimedActuationEnd"),
    ("eeTimedApplyDrivingCommandAllocation", "applyTimedDrivingCommand", "eeTimedActuationEnd"),
]

STRUCTURE_VIEW = "eeNetworkTimingLogicalStructureView"
MATRIX_VIEW = "eeNetworkTimingFunctionMappingView"
EXCHANGE_VIEW = "eeNetworkTimingInternalExchangeView"
#: view -> (type or None, render, exposes in order, framed concerns, viewpoint usage)
VIEWS = {
    STRUCTURE_VIEW: (
        None,
        "render asTreeDiagram;",
        [SYSTEM_USAGE] + [f"{SYSTEM_USAGE}::{element}" for element in ELEMENTS],
        ["eeTimedVehicleNetworkLogicalStructureConcern"],
        "eeTimedLogicalStructureViewpoint",
    ),
    MATRIX_VIEW: (
        "MVD::MatrixView",
        None,
        [f"{FLOW_USAGE}::{function}" for function in FUNCTIONS]
        + [f"{SYSTEM}::{element}" for element in ELEMENTS]
        + [f"{PACKAGE}::*"],
        ["eeTimedVehicleNetworkFunctionMappingConcern"],
        "eeTimedFunctionMappingViewpoint",
    ),
    EXCHANGE_VIEW: (
        None,
        "render asInterconnectionDiagram;",
        [SYSTEM_USAGE, f"{SYSTEM_USAGE}::**"],
        ["eeTimedVehicleNetworkInternalExchangeConcern"],
        "eeTimedInternalExchangeViewpoint",
    ),
}
VIEWPOINTS = {
    "eeTimedVehicleNetworkLogicalStructureConcern": "SystemStructureDefinitionViewpoint",
    "eeTimedVehicleNetworkFunctionMappingConcern": "SystemFunctionMappingViewpoint",
    "eeTimedVehicleNetworkInternalExchangeConcern": "SystemInternalExchangeViewpoint",
}
#: concern -> (catalogue type, the parties that hold it, in order)
CATALOGUE_CONCERNS = {
    "eeTimedVehicleNetworkLogicalStructureConcern": (
        "ConceptualStructureConcern",
        ["SystemArchitect", "SoftwareDeveloper"],
    ),
    "eeTimedVehicleNetworkFunctionMappingConcern": (
        "ConceptualFunctionMappingConcern",
        ["SystemArchitect", "VerificationEngineer"],
    ),
    "eeTimedVehicleNetworkInternalExchangeConcern": (
        "ConceptualInternalExchangeConcern",
        ["SystemsEngineer", "SoftwareDeveloper"],
    ),
}
#: The package's imports, one by one (the set is pinned, not the order).
IMPORTS = [
    "DE4SDV_Stakeholders::*",
    "DE4SDV_TraceVocabulary::LogicalArchitecture",
    f"{FUNCTIONAL_PACKAGE}::{BOUNDARY}",
    f"{FUNCTIONAL_PACKAGE}::{FLOW}",
    f"{FUNCTIONAL_PACKAGE}::{FLOW_USAGE}",
    f"{FUNCTIONAL_PACKAGE}::EETimedDrivingCommandInbound",
    f"{FUNCTIONAL_PACKAGE}::EETimedCompetingTrafficInbound",
    f"{FUNCTIONAL_PACKAGE}::EETimedActuationOutbound",
    f"{FUNCTIONAL_PACKAGE}::EETimedBackgroundTrafficOutbound",
    f"{FUNCTIONAL_PACKAGE}::EETimedElementIdentityReport",
    f"{FUNCTIONAL_PACKAGE}::EETimedLocalClockReading",
    "DE4SDV_DriverAssistanceOperationalContext::DrivingCommand",
    "SAF_Viewpoints::*",
    "SysideViews::**",
    "Views::*",
]
#: Every name the package declares, owned ones included (stakeholder usages keep the catalogue role names).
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
#: The usage kinds that the name test reads in every other model file, beside every definition kind.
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
#: The two `//` notes of the file, both in the system definition, in order.
NOTES = [
    "The boundary items, delegated from the inherited ports of phase 6.",
    "The exchanges between the logical elements.",
]

#: Technology words banned in phase 7 docs and guide section, beside the phase 6 bans.
PHASE7_TECH = re.compile(
    r"(?i)\b(?:ECUs?|central\s+computers?|network\s+side|switch(?:es)?|VLANs?|S-?CORE|Eclipse|Zephyr|NXP|QNX|"
    r"Android|hypervisors?|VMs?|virtual\s+machines?|containers?)\b"
)
#: The model states only the definition chain: no text calls the usage "the same system".
SAME_SYSTEM = re.compile(r"(?i)\bthe same system\b")
#: After "it" (the usage), "this one" reads as the usage: a text names the definition it means.
THIS_ONE = re.compile(r"(?i)\bthis one\b")
#: Every ban that the docs of the package and the guide's Phase 7 section are held to.
BANS = (
    ROUTE_AND_TECHNOLOGY,
    NETWORK_NAMES,
    MODE_WORD,
    PAST_BEHAVIOR,
    CLAUSE_NUMBER,
    APPROVAL,
    DATED,
    GENERIC_REVIEWERS,
    PHASE7_TECH,
    SAME_SYSTEM,
    THIS_ONE,
)

#: The grid script's names for the matrix: title, description, row label, column label.
GRID = (
    "Timed vehicle network function-to-logical-element mapping",
    "Maps the seven functions of the timed vehicle network to the five logical elements that carry them.",
    "system functions (action usages)",
    "logical elements (part usages)",
)

#: The texts of record of the design, pinned whole: the header, paragraph by paragraph.
HEADER_PARAGRAPHS = [
    "DE4SDV E/E vehicle-network timing logical architecture.",
    (
        "INC-EE-002, phase 7: the logical architecture of the timed vehicle network. "
        "Which technology-independent logical elements realize the seven functions of phase 6?"
    ),
    (
        "The decomposition subject is the system of interest one level inside its phase 6 functional boundary. "
        "EETimedVehicleNetworkLogicalSystem specializes EETimedVehicleNetworkFunctionalBoundary under the "
        "LogicalArchitecture anchor, keeps its four boundary ports, and owns five logical elements. "
        "All five phase 2 context elements stay outside and undivided. "
        "Functions stay in phase 6, and native untyped allocations (allocatedTo) assign each function to its "
        "carrying logical element. "
        "An allocation assigns responsibility only; it makes no realization, deployment, safety or runtime claim."
    ),
    (
        "Five logical elements carry seven functions (owner decision of 2026-12-05). "
        "Functions share a logical element when nothing asks for separate placement. "
        "They split where a requirement constrains an exchange, confines a path, or demands survival when another "
        "part fails. "
        "The timed command carrier takes each driving command at the command boundary interface and carries it to "
        "the actuation end. "
        "Nothing asks command intake and command carriage to sit apart. "
        "The timed actuation end checks each arriving command against the local clock reading and applies each valid "
        "command until the stop response starts. "
        "It stands apart from the timed command carrier and the node clock synchronizer because carriage and clock "
        "limits constrain their outputs. "
        "By REQ-EE-022, the stop response starts on monotonic local time once more than 200 ms of simulation time "
        "pass without a valid command. "
        "Checking stays with application because phase 5 judges validity at the end of the active route and both "
        "functions share REQ-EE-016, REQ-EE-017, REQ-EE-019 and REQ-EE-021. "
        "The background traffic carrier stands alone because REQ-EE-013 confines competing background traffic to the "
        "background path. "
        "Phase 6 puts zero flow from background carriage into command checking or actuation. "
        "The node clock synchronizer stands alone because REQ-EE-011 spans all four nodes and REQ-EE-018 bounds "
        "clock offset across them. "
        "In SC-EE-011, clock-offset injection disturbs its clock reading. "
        "The timed identity recorder stands alone because REQ-EE-023 binds build and configuration identity across "
        "all four other logical elements before the first driving command."
    ),
    (
        "Four boundary delegations link the inherited ports to the elements that take or provide their items. "
        "By REQ-EE-012, the driving command delegates to the timed command carrier alone. "
        "Inside, carried driving commands run from the timed command carrier to the timed actuation end under "
        "REQ-EE-014, REQ-EE-016, REQ-EE-017 and REQ-EE-020. "
        "Local clock readings run from the node clock synchronizer to the timed actuation end under REQ-EE-018, "
        "REQ-EE-019 and REQ-EE-021. "
        "Each of the four non-recorder elements sends one startup identity report (EETimedElementIdentityReport) to "
        "the timed identity recorder before the first driving command. "
        "No connection links the background traffic carrier to command carriage, clock synchronization or actuation. "
        "REQ-EE-011 and REQ-EE-013 constrain the topology, routes, traffic-shaping placement and path confinement. "
        "Phase 8 carries both requirements by the elements that it places on the routes. "
        "Nothing here names a platform, process, transport, shaping discipline, clock protocol or signal catalogue."
    ),
]

#: Each inner port definition -> its doc.
PORT_DOCS = {
    "EETimedCarriedCommandOutbound": (
        "Output port for carried driving commands. "
        "The timed command carrier gives the timed actuation end each driving command that it carries. "
        "Each part stays as the path that carries it there gives it."
    ),
    "EETimedCarriedCommandInbound": (
        "Input port for carried driving commands. "
        "The timed actuation end takes each driving command that reaches it. "
        "It judges each command there by the phase 5 term valid driving command."
    ),
    "EETimedLocalClockReadingOutbound": (
        "Output port for local node clock readings. "
        "The node clock synchronizer gives the timed actuation end the current local node clock reading on the "
        "simulation-time epoch."
    ),
    "EETimedLocalClockReadingInbound": (
        "Input port for local node clock readings. "
        "The timed actuation end takes the current local node clock reading for command-age validity checking across "
        "[-5 ms, +100 ms] of simulation time."
    ),
    "EETimedElementIdentityReportOutbound": (
        "Output port for a startup identity report. "
        "A logical element gives its startup identity report to the timed identity recorder before the first driving "
        "command of each run is taken."
    ),
    "EETimedElementIdentityReportInbound": (
        "Input port for a startup identity report. "
        "The timed identity recorder takes the startup identity report of another logical element before the first "
        "driving command of each run is taken."
    ),
}

#: Each logical element definition -> its doc.
ELEMENT_DOCS = {
    "EETimedIdentityRecorder": (
        "Carries the recording of the timed network identity (REQ-EE-023). "
        "Before the first driving command of each run is taken, this element records the timed network identity "
        "defined in phase 5. "
        "The record binds the active route, topology, repository commit, source diff, configuration file digests and "
        "external runtime settings verbatim. "
        "It covers software, traffic-shaping configuration and clock configuration across all four other logical "
        "elements, so recording stands alone. "
        "It takes one startup identity report from each of the four other logical elements before the first driving "
        "command. "
        "It gives nothing to another logical element. "
        "Phase 8 realizes this element and its startup order in the software of the timed vehicle network."
    ),
    "EETimedClockSynchronizer": (
        "Carries node clock synchronization across the four nodes of the topology (REQ-EE-018). "
        "Outside unshaped control runs (SC-EE-010), it holds clock offset within 5 ms in magnitude of wall-clock "
        "time. "
        "That bound follows the phase 5 term clock offset. "
        "It applies without link loss, a 300 ms delay fault or clock-offset injection. "
        "It gives the timed actuation end the current local node clock reading on the simulation-time epoch, "
        "including under SC-EE-011 clock-offset injection. "
        "It stands alone because REQ-EE-011 spans all four nodes and SC-EE-011 disturbs its clock output while "
        "actuation keeps running on monotonic elapsed time. "
        "It takes nothing from another logical element and sends its startup identity report to the timed identity "
        "recorder before the first command. "
        "Phase 8 realizes this element across the four nodes separately from System 2 controls and selects the "
        "clock-synchronization mechanism."
    ),
    "EETimedCommandCarrier": (
        "Carries the taking and the carriage of driving commands (REQ-EE-012, REQ-EE-014, REQ-EE-016, REQ-EE-017 and "
        "REQ-EE-020). "
        "At the command boundary interface, it takes each driving command from the path that carries it there, and "
        "from nowhere else. "
        "It takes each command at the simulation time and wall-clock time at which that path gives it. "
        "Outside unshaped control runs (SC-EE-010), it carries each driving command unaffected by a fault once, in "
        "order, with all five parts unchanged. "
        "It passes on the issue time, sequence count and check value as received without computing any detection "
        "part anew. "
        "Outside SC-EE-010 and 300 ms delay faults, it shares the 20 ms wall-clock carriage-delay ceiling and, in "
        "fault-free runs, the 5 ms wall-clock delay-spread bound. "
        "Nothing asks instantaneous intake and carriage to sit apart, so both functions share one logical element. "
        "It takes nothing from another logical element and sends its startup identity report to the timed identity "
        "recorder before the first command. "
        "Phase 8 realizes it on the active-route elements constrained by REQ-EE-011 and REQ-EE-013, and selects the "
        "traffic-shaping discipline."
    ),
    "EETimedBackgroundCarrier": (
        "Carries competing non-safety background traffic across the background path (REQ-EE-015). "
        "Without path link loss, it carries at least 80% of offered competing background traffic bytes from the "
        "competing-load boundary interface to the non-actuation boundary interface. "
        "It stands alone because REQ-EE-013 confines competing background traffic to the background path. "
        "Phase 6 puts zero flow from background carriage into command checking or actuation. "
        "No connection links this element to the timed command carrier, the node clock synchronizer or the timed "
        "actuation end. "
        "It takes nothing from another logical element and sends its startup identity report to the timed identity "
        "recorder before the first driving command. "
        "Phase 8 realizes it on the elements of the background path and selects the traffic-shaping discipline and "
        "traffic classes."
    ),
    "EETimedActuationEnd": (
        "Carries command checking and actuation output to the subject vehicle (REQ-EE-016, REQ-EE-017, REQ-EE-019, "
        "REQ-EE-021 and REQ-EE-022). "
        "By the phase 5 term valid driving command, it checks the check value and sequence count of each arriving "
        "command. "
        "It also checks issue time against the local node clock reading across [-5 ms, +100 ms] of simulation time. "
        "It applies each valid command upon arrival check without queued delay within its carriage delay, and "
        "applies nothing in place of an invalid command. "
        "Outside SC-EE-010 and 300 ms delay faults, it shares the 20 ms wall-clock carriage-delay ceiling because "
        "carriage delay covers check and commit. "
        "In fault-free runs outside SC-EE-010, it also shares the 5 ms wall-clock delay-spread bound. "
        "Until the stop response starts, it gives the vehicle only the last valid steering angle and acceleration, "
        "and nothing before the first. "
        "It tracks absence on monotonic elapsed local time independent of synchronized clock-offset steps. "
        "Once more than 200 ms of simulation time pass with no valid command reaching it, it applies no later "
        "command. "
        "It starts the stop response later than 200 ms and at most 300 ms of simulation time after last valid "
        "arrival or run start. "
        "That response holds until run end. "
        "Checking and application share REQ-EE-016, REQ-EE-017, REQ-EE-019 and REQ-EE-021 at the end of the active "
        "route, so both share one logical element. "
        "It stands apart from command carriage and clock synchronization because it keeps working when carriage "
        "delivers nothing or clock offset exceeds tolerance. "
        "It sends its startup identity report to the timed identity recorder before the first command and gives "
        "nothing else to another logical element. "
        "Phase 8 realizes it on the last element that a driving command reaches."
    ),
}

SYSTEM_DOC = (
    "The timed vehicle network of phase 2, one level inside the phase 6 functional boundary, with five logical "
    "elements and ten connections. "
    "The four inherited boundary ports delegate to the logical elements that take or provide their items. "
    "The driving command delegates to the timed command carrier alone, and applied commands leave from the timed "
    "actuation end. "
    "Competing background traffic delegates into and out of the background traffic carrier with zero connection to "
    "command carriage, clock synchronization or actuation. "
    "Inside, carried driving commands run from the timed command carrier to the timed actuation end. "
    "Local clock readings run from the node clock synchronizer to the timed actuation end. "
    "Each of the four non-recorder elements sends one startup identity report to the timed identity recorder before "
    "the first driving command. "
    "The timed identity recorder gives nothing to another logical element, and no driving command runs back from "
    "the timed actuation end. "
    "This definition names no platform, process, transport, shaping discipline, clock protocol or signal catalogue. "
    "eeTimedVehicleNetworkLogicalSystem is its usage for the views, which draw usages. "
    "It depicts the context's timedVehicleNetwork, whose definition EETimedVehicleNetworkLogicalSystem specializes, "
    "and is bound to nothing."
)

USAGE_DOC = (
    "The timed vehicle network as the views draw it: the one usage of the logical definition. "
    "It depicts the context's timedVehicleNetwork and is bound to nothing."
)

#: Each concern -> its doc.
CONCERN_DOCS = {
    "eeTimedVehicleNetworkLogicalStructureConcern": (
        "System architects and software developers need the logical elements of the timed vehicle network one level "
        "inside its functional boundary. "
        "Before phase 8 allocates each logical element to physical and software elements, they need to see which "
        "logical elements exist. "
        "They also need each element's responsibility, its ports and why each stands alone."
    ),
    "eeTimedVehicleNetworkFunctionMappingConcern": (
        "System architects and verification engineers need each function of phase 6 allocated to the logical element "
        "that carries it. "
        "They also need each logical element to carry a function before phase 8 allocates logical elements and "
        "phase 10 verifies their requirements."
    ),
    "eeTimedVehicleNetworkInternalExchangeConcern": (
        "Systems engineers and software developers need the exchanges of the timed vehicle network between its "
        "logical elements, each carried item and its direction. "
        "Carried driving commands run from the timed command carrier to the timed actuation end under REQ-EE-014, "
        "REQ-EE-016, REQ-EE-017 and REQ-EE-020. "
        "Absence of a valid command past 200 ms of simulation time starts the stop response (REQ-EE-022). "
        "Local clock readings run from the node clock synchronizer to the timed actuation end under REQ-EE-018, "
        "REQ-EE-019 and REQ-EE-021. "
        "Four startup identity reports run to the timed identity recorder for REQ-EE-023 before the first driving "
        "command. "
        "Four boundary delegations connect the inherited ports and keep one driving-command input (REQ-EE-012). "
        "Zero connections link the background traffic carrier to command carriage, clock synchronization or "
        "actuation. "
        "Phase 8 places these exchanges on the routes and background path."
    ),
}

#: Guide status, frame bullet, next obligation, and Phase 7 section blocks.
GUIDE_HEADING = "## Logical architecture (Phase 7)"
GUIDE_MODEL_LINK = "../../textual-notation-of-model/packages/features/ee/ee_network_timing_logical_architecture.sysml"
GUIDE_FRAME_BULLET = (
    f"[SysML logical architecture]({GUIDE_MODEL_LINK}): "
    "Phase 7 logical decomposition into five elements, ten connections, seven function allocations and three "
    "review views."
)
GUIDE_STATUS_NEW = '**Status: Phases 0 to 10 (framing through variability configuration and Phase 10 verification and evidence, slices 10a and 10b), proposal.** Bounded software-virtual verification evidence for `EE-CONFIG-002` is retained from campaign `ee-timed-c2-20261206` at commit `eb23f669` (`EVID-EE-020` to `EVID-EE-045`, 13/13 pass under independent V&V audit). No operational validation, hardware timing claim, safety claim, compliance claim or product-line admission exists in this slice.'
GUIDE_STATUS_OLD = (
    "**Status: Phases 0 to 6 (framing, concerns, context, classification, needs, requirements and functional "
    "architecture), proposal.**"
)
GUIDE_NEXT_NEW = 'Phase 10 (slices 10a and 10b) sits in `DE4SDV_EENetworkTimingVerificationEvidence` with `VC-EE-011` to `VC-EE-023` and `EVID-EE-020` to `EVID-EE-045`. Those 26 records come from campaign `ee-timed-c2-20261206` at commit `eb23f669`, and `REQ-EE-011` to `REQ-EE-023` carry `VVStatus::Completed`. The next model obligation is **Phase 11**: the baseline decision, gap dispositions and lifecycle admission judgment (`incrementHasBaselineDecision`, `baselineDecisionStatesDisposition` and `openGapStatesDisposition`).'
GUIDE_NEXT_OLD = "The next model obligation is **Phase 7**"
GUIDE_OPENING = (
    f"Phase 7 gives the timed vehicle network five logical elements in {PACKAGE}. "
    "EETimedVehicleNetworkLogicalSystem specializes EETimedVehicleNetworkFunctionalBoundary under the "
    "LogicalArchitecture anchor, so it keeps the four boundary ports. "
    "Native untyped allocations assign each of the seven Phase 6 functions to its carrying logical element. "
    "On 2026-12-05 the owner chose five logical elements for seven functions. "
    "Functions share a logical element when nothing asks for separate placement. "
    "They split where a requirement constrains an exchange, confines a path, or demands survival when another "
    "part fails."
)
GUIDE_ELEMENTS = [
    (
        "eeTimedIdentityRecorder carries recordTimedNetworkIdentity (REQ-EE-023). "
        "The record covers build and configuration identity across all four other logical elements before the first "
        "driving command, so it stands alone. "
        "It takes one startup identity report from each of the four other logical elements."
    ),
    (
        "eeTimedClockSynchronizer carries synchronizeNodeClocks (REQ-EE-018). "
        "It spans all four nodes under REQ-EE-011 and provides local clock readings to the actuation end, including "
        "under SC-EE-011 clock-offset injection, so it stands alone."
    ),
    (
        "eeTimedCommandCarrier carries takeTimedDrivingCommand and carryTimedDrivingCommand (REQ-EE-012, "
        "REQ-EE-014, REQ-EE-016, REQ-EE-017 and REQ-EE-020). "
        "Nothing asks instantaneous intake and carriage to sit apart."
    ),
    (
        "eeTimedBackgroundCarrier carries carryCompetingBackgroundTraffic (REQ-EE-015). "
        "REQ-EE-013 confines competing background traffic to the background path. "
        "Zero connections link this element to command carriage, clock synchronization or actuation, so it stands "
        "alone."
    ),
    (
        "eeTimedActuationEnd carries checkTimedDrivingCommand and applyTimedDrivingCommand (REQ-EE-016, "
        "REQ-EE-017, REQ-EE-019, REQ-EE-021 and REQ-EE-022). "
        "Checking and application share four requirements at the end of the active route. "
        "It stands apart from command carriage and clock synchronization because it keeps working when either fails. "
        "On monotonic local time, it starts the stop response once more than 200 ms of simulation time pass without "
        "a valid command."
    ),
]
GUIDE_EXCHANGES = (
    "Four boundary delegations link the inherited ports to the elements that take or provide their items. "
    "They keep one driving-command input (REQ-EE-012) and isolate competing background traffic from actuation. "
    "Carried driving commands run from the timed command carrier to the timed actuation end. "
    "Local clock readings run from the node clock synchronizer to the timed actuation end. "
    "Four startup identity reports run to the timed identity recorder before the first driving command. "
    "REQ-EE-011 and REQ-EE-013 constrain the topology, routes, traffic-shaping placement and path confinement. "
    "Phase 8 carries both requirements by the elements that it places on the routes. "
    "No standalone traffic-shaper logical element exists because Phase 6 declares no separate shaping function; "
    "Phase 8 selects the traffic-shaping discipline and clock-synchronization mechanism."
)
GUIDE_VIEWS = (
    "Three views publish Phase 7: the logical structure tree, the function-to-logical-element mapping matrix and "
    "the internal exchange interconnection diagram. "
    "`tests/test_ee_network_timing_logical_architecture.py` pins the five elements, ten connections, path "
    "isolation, seven allocations, three views, package skeleton and guide parity."
)
TEST_FILE = "tests/test_ee_network_timing_logical_architecture.py"

#: The package's code, every declaration at its own depth (two spaces a level), as `_skeleton` reads it.
SKELETON = """\
/*…*/
package DE4SDV_EENetworkTimingLogicalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedVehicleNetworkFunctionalBoundary;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedVehicleNetworkFunctionalFlow;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::eeTimedVehicleNetworkFunctionalFlow;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedDrivingCommandInbound;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedCompetingTrafficInbound;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedActuationOutbound;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedBackgroundTrafficOutbound;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedElementIdentityReport;
  private import DE4SDV_EENetworkTimingFunctionalArchitecture::EETimedLocalClockReading;
  private import DE4SDV_DriverAssistanceOperationalContext::DrivingCommand;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;
  /* ─── The ports of the exchanges inside the timed vehicle network ─── */
  port def EETimedCarriedCommandOutbound {
    doc /*…*/
    out item eeTimedCarriedCommand : DrivingCommand;
  port def EETimedCarriedCommandInbound {
    doc /*…*/
    in item eeTimedCarriedCommand : DrivingCommand;
  port def EETimedLocalClockReadingOutbound {
    doc /*…*/
    out item eeTimedLocalClockReading : EETimedLocalClockReading;
  port def EETimedLocalClockReadingInbound {
    doc /*…*/
    in item eeTimedLocalClockReading : EETimedLocalClockReading;
  port def EETimedElementIdentityReportOutbound {
    doc /*…*/
    out item eeTimedElementIdentityReport : EETimedElementIdentityReport;
  port def EETimedElementIdentityReportInbound {
    doc /*…*/
    in item eeTimedElementIdentityReport : EETimedElementIdentityReport;
  /* ─── The five logical elements of the timed vehicle network ─── */
  part def EETimedIdentityRecorder {
    doc /*…*/
    port eeTimedCarrierIdentityIn : EETimedElementIdentityReportInbound;
    port eeTimedBackgroundIdentityIn : EETimedElementIdentityReportInbound;
    port eeTimedClockSyncIdentityIn : EETimedElementIdentityReportInbound;
    port eeTimedActuationIdentityIn : EETimedElementIdentityReportInbound;
  part def EETimedClockSynchronizer {
    doc /*…*/
    port eeTimedLocalClockOut : EETimedLocalClockReadingOutbound;
    port eeTimedClockSyncIdentityOut : EETimedElementIdentityReportOutbound;
  part def EETimedCommandCarrier {
    doc /*…*/
    port eeTimedCommandIn : EETimedDrivingCommandInbound;
    port eeTimedCarriedCommandOut : EETimedCarriedCommandOutbound;
    port eeTimedCarrierIdentityOut : EETimedElementIdentityReportOutbound;
  part def EETimedBackgroundCarrier {
    doc /*…*/
    port eeTimedCompetingTrafficIn : EETimedCompetingTrafficInbound;
    port eeTimedBackgroundTrafficOut : EETimedBackgroundTrafficOutbound;
    port eeTimedBackgroundIdentityOut : EETimedElementIdentityReportOutbound;
  part def EETimedActuationEnd {
    doc /*…*/
    port eeTimedCarriedCommandIn : EETimedCarriedCommandInbound;
    port eeTimedLocalClockIn : EETimedLocalClockReadingInbound;
    port eeTimedActuationOut : EETimedActuationOutbound;
    port eeTimedActuationIdentityOut : EETimedElementIdentityReportOutbound;
  /* ─── The timed vehicle network one level inside its boundary ─── */
  #LogicalArchitecture part def EETimedVehicleNetworkLogicalSystem :> EETimedVehicleNetworkFunctionalBoundary {
    doc /*…*/
    part eeTimedIdentityRecorder : EETimedIdentityRecorder;
    part eeTimedClockSynchronizer : EETimedClockSynchronizer;
    part eeTimedCommandCarrier : EETimedCommandCarrier;
    part eeTimedBackgroundCarrier : EETimedBackgroundCarrier;
    part eeTimedActuationEnd : EETimedActuationEnd;
    connection eeTimedCommandToCarrierDelegation connect drivingCommandIn to \
eeTimedCommandCarrier.eeTimedCommandIn;
    connection eeTimedCompetingToBackgroundDelegation connect competingTrafficIn to \
eeTimedBackgroundCarrier.eeTimedCompetingTrafficIn;
    connection eeTimedActuationFromEndDelegation connect eeTimedActuationEnd.eeTimedActuationOut to actuationOut;
    connection eeTimedBackgroundFromCarrierDelegation connect eeTimedBackgroundCarrier.eeTimedBackgroundTrafficOut \
to backgroundTrafficOut;
    connection eeTimedCarriedCommandExchange connect eeTimedCommandCarrier.eeTimedCarriedCommandOut to \
eeTimedActuationEnd.eeTimedCarriedCommandIn;
    connection eeTimedLocalClockExchange connect eeTimedClockSynchronizer.eeTimedLocalClockOut to \
eeTimedActuationEnd.eeTimedLocalClockIn;
    connection eeTimedCarrierIdentityExchange connect eeTimedCommandCarrier.eeTimedCarrierIdentityOut to \
eeTimedIdentityRecorder.eeTimedCarrierIdentityIn;
    connection eeTimedBackgroundIdentityExchange connect eeTimedBackgroundCarrier.eeTimedBackgroundIdentityOut to \
eeTimedIdentityRecorder.eeTimedBackgroundIdentityIn;
    connection eeTimedClockSyncIdentityExchange connect eeTimedClockSynchronizer.eeTimedClockSyncIdentityOut to \
eeTimedIdentityRecorder.eeTimedClockSyncIdentityIn;
    connection eeTimedActuationIdentityExchange connect eeTimedActuationEnd.eeTimedActuationIdentityOut to \
eeTimedIdentityRecorder.eeTimedActuationIdentityIn;
  part eeTimedVehicleNetworkLogicalSystem : EETimedVehicleNetworkLogicalSystem {
    doc /*…*/
  /* ─── Function-to-logical-element allocations (allocatedTo) ─── */
  allocation eeTimedRecordNetworkIdentityAllocation allocate \
EETimedVehicleNetworkFunctionalFlow::recordTimedNetworkIdentity to \
EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder;
  allocation eeTimedSynchronizeNodeClocksAllocation allocate \
EETimedVehicleNetworkFunctionalFlow::synchronizeNodeClocks to \
EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer;
  allocation eeTimedTakeDrivingCommandAllocation allocate \
EETimedVehicleNetworkFunctionalFlow::takeTimedDrivingCommand to \
EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
  allocation eeTimedCarryDrivingCommandAllocation allocate \
EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand to \
EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
  allocation eeTimedCarryCompetingBackgroundTrafficAllocation allocate \
EETimedVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic to \
EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier;
  allocation eeTimedCheckDrivingCommandAllocation allocate \
EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand to \
EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;
  allocation eeTimedApplyDrivingCommandAllocation allocate \
EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand to \
EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;
  /* ─── Views ─── */
  concern eeTimedVehicleNetworkLogicalStructureConcern : ConceptualStructureConcern {
    doc /*…*/
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  view eeNetworkTimingLogicalStructureView {
    viewpoint eeTimedLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame eeTimedVehicleNetworkLogicalStructureConcern;
    expose eeTimedVehicleNetworkLogicalSystem;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier;
    expose eeTimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  concern eeTimedVehicleNetworkFunctionMappingConcern : ConceptualFunctionMappingConcern {
    doc /*…*/
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  view eeNetworkTimingFunctionMappingView : MVD::MatrixView {
    viewpoint eeTimedFunctionMappingViewpoint : SystemFunctionMappingViewpoint {
      frame eeTimedVehicleNetworkFunctionMappingConcern;
    view :>> rowView {
      expose eeTimedVehicleNetworkFunctionalFlow::recordTimedNetworkIdentity;
      expose eeTimedVehicleNetworkFunctionalFlow::synchronizeNodeClocks;
      expose eeTimedVehicleNetworkFunctionalFlow::takeTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic;
      expose eeTimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    view :>> columnView {
      expose EETimedVehicleNetworkLogicalSystem::eeTimedIdentityRecorder;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedClockSynchronizer;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedCommandCarrier;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedBackgroundCarrier;
      expose EETimedVehicleNetworkLogicalSystem::eeTimedActuationEnd;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    view :>> cellView {
      expose DE4SDV_EENetworkTimingLogicalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
  concern eeTimedVehicleNetworkInternalExchangeConcern : ConceptualInternalExchangeConcern {
    doc /*…*/
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  view eeNetworkTimingInternalExchangeView {
    viewpoint eeTimedInternalExchangeViewpoint : SystemInternalExchangeViewpoint {
      frame eeTimedVehicleNetworkInternalExchangeConcern;
    expose eeTimedVehicleNetworkLogicalSystem;
    expose eeTimedVehicleNetworkLogicalSystem::**;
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
        "item eeNetworkTimingCharter : IncrementCharter",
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
    assert len(re.findall(r"\bport\s+(?!def\b)\w+", code)) == sum(len(ports) for ports in PORTS.values()) == 16
    assert len(re.findall(r"\bconnect\b", code)) == len(CONNECTIONS) == 10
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


def test_the_identity_recorder_takes_four_startup_reports_and_gives_nothing():
    body = braced_body(_code(), "part def EETimedIdentityRecorder")
    assert re.findall(r"\bport\s+(\w+)\s*:\s*(\w+)\s*;", body) == PORTS["EETimedIdentityRecorder"]
    assert not any(source.startswith("eeTimedIdentityRecorder.") for _, source, _ in _connections()), (
        "the identity recorder gives nothing to another logical element"
    )
    assert [name for name, _, target in _connections() if target.startswith("eeTimedIdentityRecorder.")] == [
        "eeTimedCarrierIdentityExchange",
        "eeTimedBackgroundIdentityExchange",
        "eeTimedClockSyncIdentityExchange",
        "eeTimedActuationIdentityExchange",
    ]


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
    for definition in ("EETimedCarryDrivingCommand", "EETimedCheckDrivingCommand"):
        body = braced_body(functional, f"action def {definition}")
        assert re.search(r"\b(?:in|out)\s+\w+\s*:\s*DrivingCommand\s*;", body), definition
        assert re.search(r"\bout\s+\w+\s*:\s*EETimedElementIdentityReport\s*;", body), definition
    for definition in ("EETimedSynchronizeNodeClocks", "EETimedCheckDrivingCommand"):
        body = braced_body(functional, f"action def {definition}")
        assert re.search(r"\b(?:in|out)\s+\w+\s*:\s*EETimedLocalClockReading\s*;", body), definition
    boundary = braced_body(functional, f"part def {BOUNDARY} :> {SOI}")
    assert dict(re.findall(r"\bport\s+(\w+)\s*:\s*(\w+)\s*;", boundary)) == BOUNDARY_PORTS


def test_the_exchanges_are_exactly_these_ten_connections():
    connections = _connections()
    assert connections == CONNECTIONS
    body = _system_body()
    assert len(re.findall(r"\bconnect\b", body)) == len(CONNECTIONS)
    assert len(re.findall(r"\bconnection\b", _code())) == len(CONNECTIONS)
    assert not re.search(r"\b(flow|bind|binding|interface|message|succession)\b", _code()), (
        "the file's only exchanges are the system's ten connections"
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


def test_the_exchanges_enforce_one_way_flow_single_command_input_and_background_isolation():
    connections = _connections()
    end = "eeTimedActuationEnd."
    carrier = "eeTimedCommandCarrier."
    background = "eeTimedBackgroundCarrier."
    clock = "eeTimedClockSynchronizer."
    recorder = "eeTimedIdentityRecorder."
    for name, source, target in connections:
        if source.startswith(end):
            assert (name == "eeTimedActuationFromEndDelegation" and "." not in target) or (
                name == "eeTimedActuationIdentityExchange" and target.startswith(recorder)
            ), name
        if target.startswith(carrier):
            assert name == "eeTimedCommandToCarrierDelegation" and "." not in source, name
        if target.startswith(background):
            assert name == "eeTimedCompetingToBackgroundDelegation" and "." not in source, name
        if source.startswith(background):
            assert (name == "eeTimedBackgroundFromCarrierDelegation" and "." not in target) or (
                name == "eeTimedBackgroundIdentityExchange" and target.startswith(recorder)
            ), name
        if source.startswith(clock):
            assert (name == "eeTimedLocalClockExchange" and target.startswith(end)) or (
                name == "eeTimedClockSyncIdentityExchange" and target.startswith(recorder)
            ), name
        assert not target.startswith(clock), "nothing runs into the clock synchronizer"
        assert not source.startswith(recorder), "the identity recorder gives nothing to another logical element"
        # Strict background isolation from command carriage, clock synchronization and actuation
        assert not (
            source.startswith(background) and target.startswith((carrier, clock, end))
        ), f"background traffic must not reach command/clock/actuation: {name}"
        assert not (
            target.startswith(background) and source.startswith((carrier, clock, end))
        ), f"command/clock/actuation must not reach background carrier: {name}"

    between = [name for name, source, target in connections if "." in source and "." in target]
    assert between == [
        "eeTimedCarriedCommandExchange",
        "eeTimedLocalClockExchange",
        "eeTimedCarrierIdentityExchange",
        "eeTimedBackgroundIdentityExchange",
        "eeTimedClockSyncIdentityExchange",
        "eeTimedActuationIdentityExchange",
    ]
    assert [name for name, source, target in connections if "drivingCommandIn" in (source, target)] == [
        "eeTimedCommandToCarrierDelegation"
    ]
    assert len(re.findall(r"\bdrivingCommandIn\b", _code())) == 1
    assert [name for name, source, target in connections if "competingTrafficIn" in (source, target)] == [
        "eeTimedCompetingToBackgroundDelegation"
    ]
    assert [source for _, source, target in connections if target == "actuationOut"] == [
        "eeTimedActuationEnd.eeTimedActuationOut"
    ]
    assert [source for _, source, target in connections if target == "backgroundTrafficOut"] == [
        "eeTimedBackgroundCarrier.eeTimedBackgroundTrafficOut"
    ]


def test_the_internal_exchanges_match_the_phase_6_constrained_flows():
    functional = strip_comments(FUNCTIONAL.read_text(encoding="utf-8"))
    assert re.search(
        r"\bflow\s+from\s+carryTimedDrivingCommand\.carriedCommand\s+to\s+checkTimedDrivingCommand\.carriedCommand\s*;",
        functional,
    )
    assert re.search(
        r"\bflow\s+from\s+synchronizeNodeClocks\.localClockReading\s+to\s+checkTimedDrivingCommand\.localClockReading\s*;",
        functional,
    )
    carriers = {function: element for _, function, element in ALLOCATIONS}
    assert (carriers["carryTimedDrivingCommand"], carriers["checkTimedDrivingCommand"]) == (
        "eeTimedCommandCarrier",
        "eeTimedActuationEnd",
    )
    assert (carriers["synchronizeNodeClocks"], carriers["checkTimedDrivingCommand"]) == (
        "eeTimedClockSynchronizer",
        "eeTimedActuationEnd",
    )
    for identity, (requirement, expected_fns) in CARRIAGE_REQUIREMENTS.items():
        allocated = set(re.findall(rf"\ballocate\s+{requirement}\s+to\s+{FLOW}::(\w+)\s*;", functional))
        assert allocated == expected_fns, (identity, allocated)
    assert "REQ-EE-014, REQ-EE-016, REQ-EE-017 and REQ-EE-020" in _header()
    assert "REQ-EE-018, REQ-EE-019 and REQ-EE-021" in _header()


def test_each_function_is_allocated_to_the_element_the_owner_decided():
    rows = _allocations()
    assert rows == [(name, f"{FLOW}::{function}", f"{SYSTEM}::{element}") for name, function, element in ALLOCATIONS]
    carried: dict[str, list[str]] = {}
    for _, function, element in ALLOCATIONS:
        carried.setdefault(element, []).append(function)
    assert carried == {usage: list(functions) for usage, (_, functions) in ELEMENTS.items()}
    assert carried["eeTimedIdentityRecorder"] == ["recordTimedNetworkIdentity"]
    assert carried["eeTimedClockSynchronizer"] == ["synchronizeNodeClocks"]
    assert carried["eeTimedCommandCarrier"] == ["takeTimedDrivingCommand", "carryTimedDrivingCommand"]
    assert carried["eeTimedBackgroundCarrier"] == ["carryCompetingBackgroundTraffic"]
    assert carried["eeTimedActuationEnd"] == ["checkTimedDrivingCommand", "applyTimedDrivingCommand"]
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
    assert len(docs) >= 22, "the population of the check must not be vacuous"
    prose = re.sub(r"`[^`]*`|\]\([^)]*\)", " ", _guide_section(_guide()))
    for text in docs + [" ".join(prose.split())]:
        found = [ban.search(text).group(0) for ban in BANS if ban.search(text)]
        assert not found, (text[:80], found)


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
        r":>>?\s*\w*[Cc]ontext\w*|eeNetworkTimingOperationalContext|\btimedVehicleNetwork\b",
        code,
    ), "the usage is bound to no context part"
    assert not re.search(r"\breq[A-Z]\w*", code), "REQ-EE-011 and REQ-EE-013 stay with phase 8; no req link here"
    assert "NeedsRequirements" not in code
    assert not re.search(r"[^\x00-\x7f]", code), "the code is ASCII: only docs and comments hold other characters"


def test_the_package_is_exactly_its_skeleton():
    expected = SKELETON.replace("\\\n", "").splitlines()
    actual = _skeleton()
    assert len(expected) >= 130, "the skeleton must not be vacuous"
    for number, (line, pinned) in enumerate(zip_longest(actual, expected), 1):
        assert line == pinned, f"skeleton line {number}: {line!r}, pinned {pinned!r}"


def test_the_package_declares_no_name_that_another_model_package_declares():
    kinds = r"(?:package|part def|port def|part|port|item|connection|allocation|concern|view|viewpoint)"
    anywhere = re.compile(rf"\b{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    declared = set(anywhere.findall(_code()))
    assert declared == DECLARED_NAMES
    assert len(declared) == 64, f"expected 64 declared names, got {len(declared)}"
    assert all(name.startswith(("ee", "EE")) for name in declared - {PACKAGE}), sorted(
        name for name in declared if not name.startswith(("ee", "EE"))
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

    assert trace.EE_TIMING_L == MODEL
    assert trace.ALLOCATION_FILES[trace.EE_TIMING_L] == (
        (trace.EE_TIMING_L, trace.EE_TIMING_F),
        {(trace.FUNCTION, trace.LOGICAL): len(ALLOCATIONS)},
        {},
        (trace.FUNCTION, trace.LOGICAL),
    )
    assert trace.LAYER_ANCHORS[trace.EE_TIMING_L] == ("LogicalArchitecture", {SYSTEM})
    assert trace.GOVERNED[trace.EE_TIMING_L] == {d for d, _ in ELEMENTS.values()}
    assert trace.LINEAGE_FILES.index(trace.EE_TIMING_L) == trace.LINEAGE_FILES.index(trace.EE_TIMING_F) + 1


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
    check = " ".join(guide.split("## Check the framing change", 1)[1].split())
    assert f"tests/test_ee_network_timing_functional_architecture.py {TEST_FILE} " in check

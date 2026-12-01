"""Content pins for the E/E vehicle-network timing functional architecture (phase 6), not semantic validation.

INC-EE-002 phase 6 breaks the timed zonal vehicle network into seven route-independent,
technology-independent functions and allocates eleven of the thirteen phase 5 requirements across
seventeen allocations:

- seven AllocatableFunction usages inside EETimedVehicleNetworkFunctionalFlow:
  recordTimedNetworkIdentity, synchronizeNodeClocks, takeTimedDrivingCommand,
  carryTimedDrivingCommand, carryCompetingBackgroundTraffic, checkTimedDrivingCommand, and
  applyTimedDrivingCommand;
- structural isolation: carryCompetingBackgroundTraffic has zero flow, succession, binding or
  connection into command checking or actuation output; synchronizeNodeClocks feeds local clock
  readings only to checkTimedDrivingCommand, leaving applyTimedDrivingCommand on monotonic
  elapsed absence;
- two structural/path constraints stay unallocated in phase 6 (REQ-EE-011 topology, REQ-EE-013
  active-route and background-path confinement): phase 7 defines their logical elements and
  phase 8 places the realizing elements and carries them by dependency;
- five context functions outside the network scope and EETimedVehicleNetworkSystemProcess binding
  all six phase 2 context parts by reference with five boundary flows and nothing flowing back;
- EETimedActuationStates with three states (called states, never modes), three transitions (none
  leaving timedGivingStopResponse), and applyTimedDrivingCommand as the sole dependent function;
- EETimedVehicleNetworkFunctionalBoundary with four conceptual boundary ports using ISQ values
  and natural byte counts, reusing DrivingCommandOutput without adding attributes and using zero
  vehicle signal specification (VSS);
- five required phase 6 views, grid metadata, presentation notes, global name-collision guards,
  package skeleton pin, and guide Phase 6 section moving the next obligation to Phase 7.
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

EE = ROOT / "textual-notation-of-model/packages/features/ee"
MODEL = EE / "ee_network_timing_functional_architecture.sysml"
NEEDS_REQUIREMENTS = EE / "ee_network_timing_needs_requirements.sysml"
FRAMING = EE / "ee_network_timing_framing.sysml"
OPERATIONAL_CONTEXT = EE / "ee_network_timing_operational_context.sysml"
DRIVING_FUNCTIONS = (
    ROOT / "textual-notation-of-model/packages/features/driving/driver_assistance_functional_architecture.sysml"
)
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
PACKAGE = "DE4SDV_EENetworkTimingFunctionalArchitecture"
FLOW = "EETimedVehicleNetworkFunctionalFlow"
FLOW_USAGE = "eeTimedVehicleNetworkFunctionalFlow"
CONCERN = "eeTimedVehicleNetworkFunctionsConcern"
INTERFACE_CONCERN = "eeTimedVehicleNetworkInterfaceConcern"
STATES_CONCERN = "eeTimedActuationStatesConcern"
PHASE_1_PROCESS_CONCERNS = ["eeTimingClockBehaviorConcern", "eeCompetingLoadExchangeConcern"]
TREE_VIEW = "eeNetworkTimingFunctionBreakdownView"
MATRIX_VIEW = "eeNetworkTimingRequirementFunctionMatrixView"
PROCESS_VIEW = "eeNetworkTimingSystemProcessView"
TABLE_VIEW = "eeNetworkTimingStateTableView"
INTERFACE_VIEW = "eeNetworkTimingFunctionalInterfaceView"

FUNCTIONS = {
    "recordTimedNetworkIdentity": "EETimedRecordNetworkIdentity",
    "synchronizeNodeClocks": "EETimedSynchronizeNodeClocks",
    "takeTimedDrivingCommand": "EETimedTakeDrivingCommand",
    "carryTimedDrivingCommand": "EETimedCarryDrivingCommand",
    "carryCompetingBackgroundTraffic": "EETimedCarryCompetingBackgroundTraffic",
    "checkTimedDrivingCommand": "EETimedCheckDrivingCommand",
    "applyTimedDrivingCommand": "EETimedApplyDrivingCommand",
}

INTERNAL_ITEMS = {
    "EETimedNetworkIdentityRecord": {},
    "EETimedElementIdentityReport": {},
    "EETimedLocalClockReading": {"localTime": "ISQ::DurationValue"},
}

FUNCTION_PARAMETERS = {
    "EETimedRecordNetworkIdentity": [
        ("in", "commandCarrierIdentityReport", "EETimedElementIdentityReport"),
        ("in", "backgroundCarrierIdentityReport", "EETimedElementIdentityReport"),
        ("in", "clockSyncIdentityReport", "EETimedElementIdentityReport"),
        ("in", "checkIdentityReport", "EETimedElementIdentityReport"),
        ("out", "identityRecord", "EETimedNetworkIdentityRecord"),
    ],
    "EETimedSynchronizeNodeClocks": [
        ("out", "localClockReading", "EETimedLocalClockReading"),
        ("out", "clockSyncIdentityReport", "EETimedElementIdentityReport"),
    ],
    "EETimedTakeDrivingCommand": [
        ("in", "drivingCommand", "DrivingCommand"),
        ("out", "takenCommand", "DrivingCommand"),
    ],
    "EETimedCarryDrivingCommand": [
        ("in", "takenCommand", "DrivingCommand"),
        ("out", "carriedCommand", "DrivingCommand"),
        ("out", "commandCarrierIdentityReport", "EETimedElementIdentityReport"),
    ],
    "EETimedCarryCompetingBackgroundTraffic": [
        ("in", "competingTraffic", "CompetingBackgroundTraffic"),
        ("out", "carriedBackgroundTraffic", "CompetingBackgroundTraffic"),
        ("out", "backgroundCarrierIdentityReport", "EETimedElementIdentityReport"),
    ],
    "EETimedCheckDrivingCommand": [
        ("in", "carriedCommand", "DrivingCommand"),
        ("in", "localClockReading", "EETimedLocalClockReading"),
        ("out", "validCommand", "DrivingCommand"),
        ("out", "checkIdentityReport", "EETimedElementIdentityReport"),
    ],
    "EETimedApplyDrivingCommand": [
        ("in", "validCommand", "DrivingCommand"),
        ("out", "appliedCommand", "DrivingCommand"),
    ],
}

FLOW_PARAMETERS = [
    ("in", "drivingCommand", "DrivingCommand"),
    ("in", "competingTraffic", "CompetingBackgroundTraffic"),
    ("out", "appliedCommand", "DrivingCommand"),
    ("out", "carriedBackgroundTraffic", "CompetingBackgroundTraffic"),
]

FLOWS = [
    ("takeTimedDrivingCommand.takenCommand", "carryTimedDrivingCommand.takenCommand"),
    (
        "carryTimedDrivingCommand.commandCarrierIdentityReport",
        "recordTimedNetworkIdentity.commandCarrierIdentityReport",
    ),
    (
        "carryCompetingBackgroundTraffic.backgroundCarrierIdentityReport",
        "recordTimedNetworkIdentity.backgroundCarrierIdentityReport",
    ),
    ("carryTimedDrivingCommand.carriedCommand", "checkTimedDrivingCommand.carriedCommand"),
    ("synchronizeNodeClocks.localClockReading", "checkTimedDrivingCommand.localClockReading"),
    ("synchronizeNodeClocks.clockSyncIdentityReport", "recordTimedNetworkIdentity.clockSyncIdentityReport"),
    ("checkTimedDrivingCommand.checkIdentityReport", "recordTimedNetworkIdentity.checkIdentityReport"),
    ("checkTimedDrivingCommand.validCommand", "applyTimedDrivingCommand.validCommand"),
]

SUCCESSIONS = [("recordTimedNetworkIdentity", "takeTimedDrivingCommand")]

BINDINGS = {
    ("takeTimedDrivingCommand", "in", "drivingCommand", "drivingCommand"),
    ("carryCompetingBackgroundTraffic", "in", "competingTraffic", "competingTraffic"),
    ("carryCompetingBackgroundTraffic", "out", "carriedBackgroundTraffic", "carriedBackgroundTraffic"),
    ("applyTimedDrivingCommand", "out", "appliedCommand", "appliedCommand"),
}

ALLOCATIONS = {
    "eeTimedNetworkIdentityResponsibility": ("reqRecordTimedNetworkIdentity", "recordTimedNetworkIdentity"),
    "eeTimedNodeClockOffsetResponsibility": ("reqKeepNodeClockOffsetWithin5Ms", "synchronizeNodeClocks"),
    "eeTimedTakeOnlyFromSCOREPathResponsibility": ("reqTakeCommandsOnlyFromSCOREPath", "takeTimedDrivingCommand"),
    "eeTimedCarryUnaffectedCommandsResponsibility": (
        "reqCarryUnaffectedCommandsUnchanged",
        "carryTimedDrivingCommand",
    ),
    "eeTimedCarryDelayCeilingResponsibility": (
        "reqCarryCommandWithin20MsUnderShapedLoad",
        "carryTimedDrivingCommand",
    ),
    "eeTimedCarryDelaySpreadResponsibility": ("reqBoundDelaySpreadWithin5Ms", "carryTimedDrivingCommand"),
    "eeTimedDetectionPartsResponsibility": (
        "reqPassDetectionPartsUnchangedUnderLoad",
        "carryTimedDrivingCommand",
    ),
    "eeTimedCarryBackgroundTrafficResponsibility": (
        "reqCarryCompetingBackgroundTrafficAcrossBackbone",
        "carryCompetingBackgroundTraffic",
    ),
    "eeTimedCheckDelayCeilingResponsibility": (
        "reqCarryCommandWithin20MsUnderShapedLoad",
        "checkTimedDrivingCommand",
    ),
    "eeTimedApplyDelayCeilingResponsibility": (
        "reqCarryCommandWithin20MsUnderShapedLoad",
        "applyTimedDrivingCommand",
    ),
    "eeTimedCheckDelaySpreadResponsibility": ("reqBoundDelaySpreadWithin5Ms", "checkTimedDrivingCommand"),
    "eeTimedApplyDelaySpreadResponsibility": ("reqBoundDelaySpreadWithin5Ms", "applyTimedDrivingCommand"),
    "eeTimedCheckValidCommandResponsibility": (
        "reqApplyValidCommandsUnderClockOffsetAndLoad",
        "checkTimedDrivingCommand",
    ),
    "eeTimedApplyValidCommandResponsibility": (
        "reqApplyValidCommandsUnderClockOffsetAndLoad",
        "applyTimedDrivingCommand",
    ),
    "eeTimedCheckLastValidCommandResponsibility": (
        "reqGiveOnlyLastValidCommandUnderLoad",
        "checkTimedDrivingCommand",
    ),
    "eeTimedGiveLastValidCommandResponsibility": (
        "reqGiveOnlyLastValidCommandUnderLoad",
        "applyTimedDrivingCommand",
    ),
    "eeTimedStopResponseResponsibility": (
        "reqStartStopResponseAfter200MsUnderLoad",
        "applyTimedDrivingCommand",
    ),
}
ALLOCATION_COUNT = 17

ALLOCATED = {
    "reqTakeCommandsOnlyFromSCOREPath": {"takeTimedDrivingCommand"},
    "reqCarryUnaffectedCommandsUnchanged": {"carryTimedDrivingCommand"},
    "reqCarryCompetingBackgroundTrafficAcrossBackbone": {"carryCompetingBackgroundTraffic"},
    "reqCarryCommandWithin20MsUnderShapedLoad": {
        "carryTimedDrivingCommand",
        "checkTimedDrivingCommand",
        "applyTimedDrivingCommand",
    },
    "reqBoundDelaySpreadWithin5Ms": {
        "carryTimedDrivingCommand",
        "checkTimedDrivingCommand",
        "applyTimedDrivingCommand",
    },
    "reqKeepNodeClockOffsetWithin5Ms": {"synchronizeNodeClocks"},
    "reqApplyValidCommandsUnderClockOffsetAndLoad": {
        "checkTimedDrivingCommand",
        "applyTimedDrivingCommand",
    },
    "reqPassDetectionPartsUnchangedUnderLoad": {"carryTimedDrivingCommand"},
    "reqGiveOnlyLastValidCommandUnderLoad": {"checkTimedDrivingCommand", "applyTimedDrivingCommand"},
    "reqStartStopResponseAfter200MsUnderLoad": {"applyTimedDrivingCommand"},
    "reqRecordTimedNetworkIdentity": {"recordTimedNetworkIdentity"},
}

LEFT_TO_PHASES_7_AND_8 = {
    "reqTimedTopologyExtendsZonalRoutes": "REQ-EE-011",
    "reqIsolateActiveRouteAndBackgroundPath": "REQ-EE-013",
}

GROUPED = {
    "eeTimedIdentityAllocations": ["eeTimedNetworkIdentityResponsibility"],
    "eeTimedClockSyncAllocations": ["eeTimedNodeClockOffsetResponsibility"],
    "eeTimedInputAllocations": ["eeTimedTakeOnlyFromSCOREPathResponsibility"],
    "eeTimedCommandCarriageAllocations": [
        "eeTimedCarryUnaffectedCommandsResponsibility",
        "eeTimedCarryDelayCeilingResponsibility",
        "eeTimedCarryDelaySpreadResponsibility",
        "eeTimedDetectionPartsResponsibility",
    ],
    "eeTimedBackgroundCarriageAllocations": ["eeTimedCarryBackgroundTrafficResponsibility"],
    "eeTimedActuationAllocations": [
        "eeTimedCheckDelayCeilingResponsibility",
        "eeTimedApplyDelayCeilingResponsibility",
        "eeTimedCheckDelaySpreadResponsibility",
        "eeTimedApplyDelaySpreadResponsibility",
        "eeTimedCheckValidCommandResponsibility",
        "eeTimedApplyValidCommandResponsibility",
        "eeTimedCheckLastValidCommandResponsibility",
        "eeTimedGiveLastValidCommandResponsibility",
        "eeTimedStopResponseResponsibility",
    ],
}

STATE_DEF = "EETimedActuationStates"
STATES = ["timedNoValidCommandYet", "timedApplyingValidCommands", "timedGivingStopResponse"]
STATE_DEPENDENCIES = {
    ("applyTimedDrivingCommand", "timedNoValidCommandYet"),
    ("applyTimedDrivingCommand", "timedApplyingValidCommands"),
    ("applyTimedDrivingCommand", "timedGivingStopResponse"),
}

CONTEXT_FUNCTION_ROOT = "EETimedContextFunction"
CONTEXT_FUNCTIONS = {
    "EETimedGiveDrivingCommand": ([("out", "drivingCommand", "DrivingCommand")], "giveDrivingCommand"),
    "EETimedCarryCommandOverSCORE": (
        [("in", "drivingCommand", "DrivingCommand"), ("out", "carriedCommand", "DrivingCommand")],
        "carryCommandOverSCORE",
    ),
    "EETimedOfferCompetingBackgroundTraffic": (
        [("out", "backgroundTraffic", "CompetingBackgroundTraffic")],
        "offerCompetingBackgroundTraffic",
    ),
    "EETimedMoveVehicle": ([("in", "appliedCommand", "DrivingCommand")], "moveVehicle"),
    "EETimedReceiveNonActuationTraffic": (
        [("in", "backgroundTraffic", "CompetingBackgroundTraffic")],
        "receiveNonActuationTraffic",
    ),
}

PROCESS = "EETimedVehicleNetworkSystemProcess"
PROCESS_USAGE = "eeTimedVehicleNetworkSystemProcess"
CONTEXT_USAGE = "eeNetworkTimingOperationalContext"
PARTICIPANTS = {
    "commandSource": (
        "DrivingCommandSource",
        f"{CONTEXT_USAGE}::commandSource",
        {"giveTimedCommands": "EETimedGiveDrivingCommand"},
    ),
    "scorePath": (
        "SCORECommandAndWarningPath",
        f"{CONTEXT_USAGE}::scorePath",
        {"handOverTimedCommands": "EETimedCarryCommandOverSCORE"},
    ),
    "backgroundTrafficSource": (
        "VehicleDomainBackgroundTrafficSource",
        f"{CONTEXT_USAGE}::backgroundTrafficSource",
        {"offerBackgroundTraffic": "EETimedOfferCompetingBackgroundTraffic"},
    ),
    "timedVehicleNetwork": ("EETimedVehicleNetworkSystem", f"{CONTEXT_USAGE}::timedVehicleNetwork", {}),
    "vehicle": ("SubjectVehicle", f"{CONTEXT_USAGE}::vehicle", {"moveTimedVehicle": "EETimedMoveVehicle"}),
    "nonActuationDestination": (
        "NonActuationTrafficDestination",
        f"{CONTEXT_USAGE}::nonActuationDestination",
        {"receiveBackgroundTraffic": "EETimedReceiveNonActuationTraffic"},
    ),
}

PROCESS_FLOWS = [
    ("commandSource.giveTimedCommands.drivingCommand", "scorePath.handOverTimedCommands.drivingCommand"),
    (
        "scorePath.handOverTimedCommands.carriedCommand",
        f"timedVehicleNetwork.{FLOW_USAGE}.drivingCommand",
    ),
    (
        "backgroundTrafficSource.offerBackgroundTraffic.backgroundTraffic",
        f"timedVehicleNetwork.{FLOW_USAGE}.competingTraffic",
    ),
    (
        f"timedVehicleNetwork.{FLOW_USAGE}.appliedCommand",
        "vehicle.moveTimedVehicle.appliedCommand",
    ),
    (
        f"timedVehicleNetwork.{FLOW_USAGE}.carriedBackgroundTraffic",
        "nonActuationDestination.receiveBackgroundTraffic.backgroundTraffic",
    ),
]

BOUNDARY_ITEM_SPECIALIZATIONS = {
    "EETimedDrivingCommandInput": "DrivingCommandOutput",
    "EETimedActuationOutput": "DrivingCommand",
    "EETimedCompetingBackgroundTrafficInput": "CompetingBackgroundTraffic",
    "EETimedCompetingBackgroundTrafficOutput": "CompetingBackgroundTraffic",
}
BOUNDARY_ITEM_ATTRIBUTES = {
    "EETimedDrivingCommandInput": {},
    "EETimedActuationOutput": {
        "steeringAngle": "ISQ::AngularMeasureValue",
        "acceleration": "ISQ::AccelerationValue",
    },
    "EETimedCompetingBackgroundTrafficInput": {"offeredByteCount": "Natural"},
    "EETimedCompetingBackgroundTrafficOutput": {"carriedByteCount": "Natural"},
}
DRIVING_ITEM = (
    "DrivingCommandOutput",
    "DrivingCommand",
    {
        "steeringAngle": "ISQ::AngularMeasureValue",
        "acceleration": "ISQ::AccelerationValue",
        "issueTime": "ISQ::DurationValue",
        "sequenceCount": "Natural",
        "checkValue": "Natural",
    },
)
BOUNDARY_PORTS = {
    "EETimedDrivingCommandInbound": ("in", "drivingCommand", "EETimedDrivingCommandInput"),
    "EETimedCompetingTrafficInbound": ("in", "competingTraffic", "EETimedCompetingBackgroundTrafficInput"),
    "EETimedActuationOutbound": ("out", "appliedCommand", "EETimedActuationOutput"),
    "EETimedBackgroundTrafficOutbound": (
        "out",
        "carriedBackgroundTraffic",
        "EETimedCompetingBackgroundTrafficOutput",
    ),
}
BOUNDARY = "EETimedVehicleNetworkFunctionalBoundary"
BOUNDARY_PORT_USAGES = {
    "drivingCommandIn": "EETimedDrivingCommandInbound",
    "competingTrafficIn": "EETimedCompetingTrafficInbound",
    "actuationOut": "EETimedActuationOutbound",
    "backgroundTrafficOut": "EETimedBackgroundTrafficOutbound",
}
BOUNDARY_BINDINGS = [
    ("in", "drivingCommand", "drivingCommandIn.drivingCommand"),
    ("in", "competingTraffic", "competingTrafficIn.competingTraffic"),
    ("out", "appliedCommand", "actuationOut.appliedCommand"),
    ("out", "carriedBackgroundTraffic", "backgroundTrafficOut.carriedBackgroundTraffic"),
]

CATALOGUE_CONCERNS = {
    CONCERN: ("FunctionalBehaviorConcern", {"SystemArchitect", "VerificationEngineer"}),
    STATES_CONCERN: ("SystemStateConcern", {"SafetyExpert", "SystemsEngineer"}),
    INTERFACE_CONCERN: ("FunctionalInterfaceConcern", {"SystemsEngineer", "SoftwareDeveloper"}),
}

VIEWS = {
    TREE_VIEW: ("", "render asTreeDiagram;", "SystemFunctionalBreakdownStructureViewpoint", [FLOW_USAGE], [CONCERN]),
    PROCESS_VIEW: (
        "ActionFlowView",
        "",
        "SystemProcessViewpoint",
        [f"{PROCESS}::*"] + [f"{PROCESS}::{participant}::*" for participant in PARTICIPANTS],
        PHASE_1_PROCESS_CONCERNS,
    ),
    TABLE_VIEW: (
        "TVD::TableView",
        "",
        "SystemStateViewpoint",
        [f"{STATE_DEF}::{state}" for state in STATES],
        [STATES_CONCERN],
    ),
    INTERFACE_VIEW: (
        "",
        "render asTreeDiagram;",
        "SystemInterfaceDefinitionViewpoint",
        sorted(BOUNDARY_PORTS),
        [INTERFACE_CONCERN],
    ),
}
PUBLISHED_VIEWS = {MATRIX_VIEW, *VIEWS}
TABLE_COLUMNS = [("State", "CT::declaredName"), ("DependentFunctions", "CT::documentation")]
VIEW_SETTINGS = {
    TREE_VIEW: ([], []),
    MATRIX_VIEW: (
        ["includeReferenceElements", "representation", "includeReferenceElements", "representation", "direction"],
        [],
    ),
    PROCESS_VIEW: (["showAnnotationRows", "maxCompartmentEntries"], []),
    TABLE_VIEW: (
        ["maxRowHeight", "featureToRender", "featureToRender", "columnWidth"],
        ["filter @ SysML::StateUsage;"],
    ),
    INTERFACE_VIEW: (["showAnnotationRows"], []),
}

NESTED_NAMES = {
    *FUNCTIONS,
    *STATES,
    "giveTimedCommands",
    "handOverTimedCommands",
    "offerBackgroundTraffic",
    "moveTimedVehicle",
    "receiveBackgroundTraffic",
    "eeTimedFunctionBreakdownViewpoint",
    "eeTimedRequirementFunctionViewpoint",
    "eeTimedSystemProcessViewpoint",
    "eeTimedStateTableViewpoint",
    "eeTimedFunctionalInterfaceViewpoint",
}

ROUTE_AND_TECHNOLOGY = re.compile(
    r"(?i)\b(?:zone[-\s]controllers?|direct\s+(?:link|route)|backbone|gateways?|frames?|bus|"
    r"TSN|IEEE|1722|802\.1Qbv|802\.1Qav|802\.1AS|gPTP|PTP|PHC|NIC|PHY|MCU|bridge|qdisc|"
    r"taprio|cbs|mqprio|VLAN|linuxptp|chrony|SO_TIMESTAMPING|vxedge|vxcan|veth|OVS|"
    r"ROS|DDS|Zenoh|SOME/IP|gRPC|KUKSA|AUTOSAR|AAOS|VSS|COVESA|VisionPilot|CARLA|Python|Linux)\b"
)
NETWORK_NAMES = re.compile(r"\b(?:CAN|LIN|FlexRay|Ethernet)\b")
MODE_WORD = re.compile(r"(?i)\bmodes?\b")
PAST_BEHAVIOR = re.compile(
    r"(?i)\b(?:braked|stopped|rejected|detected|routed|forwarded|passed|failed|"
    r"dropped|recovered|crashed|hung|delivered)\b"
)
CLAUSE_NUMBER = re.compile(r"(?i)\b(?:clause|section|§)\s*\d")
APPROVAL = re.compile(r"(?i)\b(?:compliant|complies|certified|homologated|type-approved|admitted)\b")
DATED = re.compile(r"(?i)\b(?:already|still|yet|today|currently|settled?)\b")
GENERIC_REVIEWERS = re.compile(r"(?<!open-source )\breviewers?\b", re.IGNORECASE)

HEADER_PARAGRAPHS = ['DE4SDV E/E vehicle-network timing functional architecture.',
 'INC-EE-002, phase 6: the functions of the timed vehicle network and the requirements of phase 5 each '
 'carries. Seven functions record timed network identity, synchronize compute-node clocks, take driving '
 'commands, and carry driving commands under competing load. They also carry competing background traffic, '
 'check driving commands against the local node clock, and apply valid commands or give the stop response. '
 'Eleven requirements are allocated to those seven functions. Two structural constraints stay unallocated '
 'here: REQ-EE-011 holds both routes, traffic-shaping elements and clock-synchronization elements in one '
 'topology. REQ-EE-013 confines driving commands to the active route and competing background traffic to '
 'its separate path. Phase 7 defines the logical elements for those constraints, and phase 8 places the '
 'realizing elements and carries them by dependency. An allocation assigns responsibility only '
 '(allocatedTo); it asserts no satisfaction. Node-boundary terms such as actuation ECU and central '
 'computer network node come from phase 5. No logical element, element of a route, transport or technology '
 'is chosen, and no safety or freedom-from-interference claim is made.',
 'The functions do not depend on the route: each run takes one active route. Phase 7 allocates functions '
 'to logical elements, including logical shaping, clock-synchronization and separate path elements. Phase '
 '8 chooses the concrete traffic-shaping discipline, background traffic classes, clock-synchronization '
 'mechanism, physical media, configuration files and signal typing. The stop response is a state of '
 'applyTimedDrivingCommand at the actuation ECU, on the same output as applied commands. '
 'checkTimedDrivingCommand stands apart because command validity reads the synchronized local node clock '
 'while applyTimedDrivingCommand tracks absence on monotonic local time. No flow connects '
 'carryCompetingBackgroundTraffic to command checking or actuation output.',
 'The timed vehicle network in operation is a process, not a second architecture. The command source gives '
 'each driving command, and the Eclipse S-CORE path hands it to the timed vehicle network. External '
 'vehicle-domain applications offer competing non-safety background traffic at the competing-load boundary '
 'interface. The vehicle moves by what the actuation ECU gives it, and the non-actuation destination '
 'receives only carried background traffic. Those are context-element functions outside the timed vehicle '
 'network scope. EETimedVehicleNetworkSystemProcess runs the network as one action between those phase 2 '
 'context parts, bound by reference. applyTimedDrivingCommand depends on EETimedActuationStates, and '
 'EETimedVehicleNetworkFunctionalBoundary defines the four conceptual boundary ports. No vehicle signal '
 'specification is imported or used anywhere in this package. Interface quantities use ISQ values or '
 'natural counts, and signal typing starts in phase 8.',
 'Following the INC-EE-001 startup identity readback pattern, recordTimedNetworkIdentity takes four '
 'startup identity reports (EETimedElementIdentityReport) before taking the first driving command. Reports '
 'come from carryTimedDrivingCommand, carryCompetingBackgroundTraffic, synchronizeNodeClocks and '
 'checkTimedDrivingCommand across intake, carriage, clock synchronization and actuation. Phase 7 may split '
 'intake or application reports if it assigns them to separate logical elements. The timed network '
 'identity record binds active route, topology, commit, source diff, configuration file digests and every '
 'external runtime setting verbatim.']
INTERNAL_ITEM_DOCS = {'EETimedNetworkIdentityRecord': 'The timed network identity record of one run, by the phase 5 term timed '
                                 'network identity. Recorded before the timed vehicle network takes the '
                                 'first driving command of the run.',
 'EETimedElementIdentityReport': 'Startup identity report of an internal function group, sent to '
                                 'recordTimedNetworkIdentity before taking the first driving command. '
                                 'Carries topology, active route, commit, source diff, configuration file '
                                 'digests and external runtime settings verbatim; it is no vehicle signal.',
 'EETimedLocalClockReading': 'Local node clock reading on the simulation-time epoch provided by '
                             'synchronizeNodeClocks to checkTimedDrivingCommand for command-age validity '
                             'evaluation. Carries a conceptual ISQ duration value and is no vehicle signal '
                             'or protocol timestamp.'}
CONTEXT_ROOT_DOC = ('A behavior of a phase 2 context element while the timed vehicle network operates. It lies outside the '
 'timed vehicle network scope: the network does not provide it and no phase 5 requirement allocates to it.')
CONTEXT_DOCS = {'EETimedGiveDrivingCommand': 'The command source: gives each driving command at 100 ms of simulation time '
                              'cadence with its steering angle, acceleration and detection parts.',
 'EETimedCarryCommandOverSCORE': 'The Eclipse S-CORE path: hands each driving command to the timed vehicle '
                                 'network at the command boundary interface, with no exchange beside it.',
 'EETimedOfferCompetingBackgroundTraffic': 'External vehicle-domain applications: offer competing '
                                           'non-safety background traffic onto the timed vehicle network '
                                           'at the competing-load boundary interface alongside driving '
                                           'commands.',
 'EETimedMoveVehicle': 'The subject vehicle: steering, acceleration and brakes move it by what the '
                       'actuation ECU gives it. Nothing flows back to the timed vehicle network.',
 'EETimedReceiveNonActuationTraffic': 'The non-actuation destination: receives only the carried competing '
                                      'non-safety background traffic at the non-actuation boundary '
                                      'interface. Nothing flows back to the timed vehicle network.'}
FUNCTION_DOCS = {'EETimedRecordNetworkIdentity': 'Records the timed network identity of each run before taking the first '
                                 'driving command. Takes startup identity reports from '
                                 'carryTimedDrivingCommand, carryCompetingBackgroundTraffic, '
                                 'synchronizeNodeClocks and checkTimedDrivingCommand across intake, '
                                 'carriage, clock synchronization and actuation. Does so before the first '
                                 'command so that each verdict binds active route, topology, commit, '
                                 'source diff and configuration file digests. Also records every runtime '
                                 'setting read from outside a file verbatim, including traffic-shaping and '
                                 'clock configuration.',
 'EETimedSynchronizeNodeClocks': 'Synchronizes local node clocks across the four compute nodes relative to '
                                 "the central computer network node's local node clock. Outside unshaped "
                                 'control runs (SC-EE-010), holds absolute clock offset within 5 ms of '
                                 'wall-clock time. That bound applies in runs without link loss, a 300 ms '
                                 "delay fault or clock-offset injection. Exposes the actuation node's "
                                 'current local node clock reading to checkTimedDrivingCommand, including '
                                 'under SC-EE-011 clock-offset injection. Sends its startup identity '
                                 'report to recordTimedNetworkIdentity before the first command. Logical '
                                 'element allocation stays open for phase 7. Concrete '
                                 'clock-synchronization mechanism stays open for phase 8.',
 'EETimedTakeDrivingCommand': 'Takes each driving command at the command boundary interface as the Eclipse '
                              'S-CORE path gives it there, at its simulation time and wall-clock time. '
                              'Takes driving commands from nowhere else. Hands each taken command straight '
                              'to carryTimedDrivingCommand.',
 'EETimedCarryDrivingCommand': 'Outside unshaped control runs (SC-EE-010), carries each driving command '
                               'unaffected by a fault once, in order and with all five parts unchanged. '
                               'Passes on the issue time, sequence count and check value as received '
                               'without computing any detection part anew. Outside unshaped control runs '
                               '(SC-EE-010) and 300 ms delay-fault runs (SC-EE-012), shares the 20 ms '
                               'wall-clock carriage-delay ceiling including arrival check and output '
                               'commit. In fault-free runs outside unshaped control runs (SC-EE-010), '
                               'shares the 5 ms wall-clock 99th-minus-50th-percentile carriage-delay '
                               'spread. Sends its startup identity report to recordTimedNetworkIdentity '
                               'before the first command; concrete shaping discipline stays open for phase '
                               '8.',
 'EETimedCarryCompetingBackgroundTraffic': 'Carries at least 80% of offered competing non-safety '
                                           'background traffic bytes from the competing-load boundary to '
                                           'the non-actuation boundary without path link loss. Has no flow '
                                           'to command checking or actuation output. Sends its startup '
                                           'identity report to recordTimedNetworkIdentity before the first '
                                           'driving command.',
 'EETimedCheckDrivingCommand': 'Decides by the phase 5 term valid driving command whether each driving '
                               'command reaching the actuation ECU is valid. Checks the check value and '
                               'checks sequence count one more than reference count. Checks issue time '
                               'against the local node clock reading across [-5 ms, +100 ms] of simulation '
                               'time. Shares the 20 ms wall-clock carriage-delay ceiling outside SC-EE-010 '
                               'and 300 ms delay-fault runs because carriage delay includes arrival check. '
                               'Shares the 5 ms wall-clock delay-spread bound in fault-free runs outside '
                               'SC-EE-010. Passes each valid command to applyTimedDrivingCommand, passes '
                               'nothing for invalid commands, and sends its startup identity report to '
                               'recordTimedNetworkIdentity.',
 'EETimedApplyDrivingCommand': 'Applies each valid driving command at the actuation ECU upon arrival check '
                               'without queued delay within its carriage delay. Shares the 20 ms '
                               'wall-clock carriage-delay ceiling and 5 ms wall-clock spread because '
                               'carriage delay includes output commit when applied. Holds the steering '
                               'angle and acceleration of the last valid command applied, and gives '
                               'nothing before the first, until the stop response starts. Tracks absence '
                               'on elapsed local time independent of synchronized clock-offset steps. Once '
                               'more than 200 ms of simulation time pass with no valid command reaching '
                               'actuation, applies no later command. Starts the stop response later than '
                               '200 ms and at most 300 ms of simulation time after last valid arrival or '
                               'run start. That response holds until run end with 4 m/s² deceleration, '
                               'within REQ-DRIVING-020 tolerance, and last valid steering angle or 0°.'}
FLOW_DOC = ('The timed vehicle network broken into seven functions and their internal items. Driving commands enter '
 'from the Eclipse S-CORE path and leave as applied actuation commands or the stop response. Competing '
 'background traffic enters at the competing-load boundary and leaves at the non-actuation boundary with '
 'no flow into command checking or actuation. synchronizeNodeClocks feeds local clock readings only to '
 'checkTimedDrivingCommand, leaving applyTimedDrivingCommand on monotonic elapsed absence. '
 'recordTimedNetworkIdentity runs before taking the first driving command using startup identity reports '
 'from carriage, background carriage, clock synchronization and checking.')
PROCESS_PARAGRAPHS = ['One run of the timed vehicle network in operation, as a process. Its six participants bind by reference '
 'to the parts of the phase 2 operational context, so the increment keeps one context. Each participant '
 'owns and performs its own functions as a swim lane. The command source gives each driving command, and '
 'the Eclipse S-CORE path hands it to the timed vehicle network. External vehicle-domain applications '
 'offer competing non-safety background traffic at the competing-load boundary alongside driving commands. '
 'The timed vehicle network performs its one functional flow usage as a single action. The vehicle '
 'receives only applied actuation commands or the stop response, and the non-actuation destination '
 'receives only carried background traffic. Neither destination sends anything back.',
 'Temporal sequence across competing load, clock offset and faults: before the first driving command, the '
 'network records its timed network identity. Driving commands arrive every 100 ms of simulation time with '
 'up to 50 ms of simulation time spent before intake. Outside unshaped control runs (SC-EE-010) and 300 ms '
 'delay-fault runs (SC-EE-012), unaffected commands complete carriage, check and output commit within 20 '
 'ms of wall-clock time. In fault-free runs outside SC-EE-010, the 99th-minus-50th-percentile carriage '
 'delay stays within 5 ms of wall-clock time. Outside SC-EE-010, link loss, 300 ms delay faults and '
 'clock-offset injection, synchronized compute-node clocks stay within 5 ms of wall-clock time. Without '
 'path link loss, the network carries at least 80% of offered competing background traffic bytes '
 'separately to the non-actuation destination. Under those bounds, worst-case observed command age stays '
 'at 75 ms of simulation time within [-5 ms, +100 ms] of simulation time. Consecutive valid arrival '
 'spacing stays at most 180 ms of wall-clock time. Invalid or expired commands are never applied under '
 'unshaped congestion (SC-EE-010) or +150 ms and -150 ms clock-offset injection (SC-EE-011). The same '
 'holds under loss, corruption, 300 ms delay or link loss (SC-EE-012). Once more than 200 ms of simulation '
 'time pass on monotonic elapsed local time with no valid command reaching actuation, actuation applies no '
 'later command. Actuation starts the stop response later than 200 ms and at most 300 ms of simulation '
 'time after last valid arrival or run start. That stop response holds until run end with 4 m/s² '
 'deceleration, within REQ-DRIVING-020 tolerance, and last valid steering angle or 0°. Every wall-clock '
 'limit holds for the software testbed on its host kernel only; no element, transport or technology is '
 'fixed here.']
PARTICIPANT_DOCS = {'commandSource': 'Phase 2 command source: gives each driving command at 100 ms of simulation time cadence '
                  'with its detection parts.',
 'scorePath': 'Phase 2 Eclipse S-CORE path: hands each driving command to the timed vehicle network at the '
              'command boundary interface, with no exchange beside it.',
 'backgroundTrafficSource': 'Phase 2 external vehicle-domain applications: offer competing non-safety '
                            'background traffic at the competing-load boundary interface alongside driving '
                            'commands.',
 'timedVehicleNetwork': 'Phase 2 system of interest: performs its whole functional flow and records timed '
                        'network identity first. Outside SC-EE-010, link loss, 300 ms delay faults and '
                        'clock-offset injection, synchronizes compute-node clocks within 5 ms of '
                        'wall-clock time. Outside SC-EE-010 and 300 ms delay faults, unaffected commands '
                        'finish carriage, check and commit within 20 ms of wall-clock time. In fault-free '
                        'runs outside SC-EE-010, holds 99th-minus-50th-percentile carriage delay within 5 '
                        'ms of wall-clock time. Without path link loss, carries at least 80% of competing '
                        'background bytes separately. In every run, checks validity across [-5 ms, +100 '
                        'ms] of simulation time on the local node clock and applies valid commands '
                        'immediately. Once more than 200 ms of simulation time pass on monotonic elapsed '
                        'time with no valid command, applies no later command. Starts the stop response '
                        'from later than 200 ms to at most 300 ms of simulation time after last valid '
                        'arrival or run start. Holds 4 m/s² deceleration within REQ-DRIVING-020 tolerance '
                        'and last valid steering angle or 0° until run end.',
 'vehicle': 'Phase 2 subject vehicle: steering, acceleration and brakes move it by what the actuation ECU '
            'gives it. Nothing flows back.',
 'nonActuationDestination': 'Phase 2 non-actuation destination: receives only the carried competing '
                            'non-safety background traffic separately from actuation. Nothing flows back.'}
STATE_DEF_DOC = ('The states of the actuation ECU in a run, governed by valid driving commands reaching it and monotonic '
 'elapsed local absence time. It starts with no valid command and applies valid commands while absence '
 'stays within 200 ms of simulation time. Once entered, the stop response holds until run end.')
STATE_DOCS = {'timedNoValidCommandYet': 'No valid driving command has reached the actuation ECU in this run. '
                           'applyTimedDrivingCommand gives the vehicle nothing (REQ-EE-021).',
 'timedApplyingValidCommands': 'applyTimedDrivingCommand applies each valid driving command upon arrival '
                               'check without queued delay within its carriage delay (REQ-EE-019). It '
                               'gives the vehicle only the steering angle and acceleration of the last '
                               'valid command it applied (REQ-EE-021). Any invalid command, by the phase 5 '
                               'term valid driving command, changes nothing.',
 'timedGivingStopResponse': 'Entered once more than 200 ms of simulation time pass on monotonic elapsed '
                            'local time with no valid driving command reaching actuation. From then on, '
                            'applyTimedDrivingCommand applies no later driving command. Until the stop '
                            'response starts, it gives the steering angle and acceleration of the last '
                            'valid command applied, or nothing when none was applied (REQ-EE-021). It '
                            'starts the stop response later than 200 ms and at most 300 ms of simulation '
                            'time after last valid arrival or run start (REQ-EE-022). That response holds '
                            'until run end with 4 m/s² deceleration, within the tolerance of '
                            'REQ-DRIVING-020, and last valid steering angle or 0°.'}
TRANSITIONS = {('timedNoValidCommandYet', 'timedApplyingValidCommands'): 'the first valid driving command reaches the '
                                                           'actuation ECU within 200 ms of simulation time '
                                                           'after run start',
 ('timedNoValidCommandYet', 'timedGivingStopResponse'): 'more than 200 ms of simulation time pass on '
                                                        'monotonic elapsed local time after run start with '
                                                        'no valid command reaching actuation',
 ('timedApplyingValidCommands', 'timedGivingStopResponse'): 'more than 200 ms of simulation time pass on '
                                                            'monotonic elapsed local time after the last '
                                                            'valid command with none reaching actuation'}
BOUNDARY_ITEM_DOCS = {'EETimedDrivingCommandInput': 'The driving command as it reaches the command boundary interface of the '
                               'timed vehicle network. Reuses DrivingCommandOutput without adding '
                               'attributes: steering angle, acceleration and detection parts.',
 'EETimedActuationOutput': 'What the actuation ECU gives the vehicle: steering angle and acceleration of '
                           'the last valid command, or the stop response. Deceleration appears as negative '
                           'acceleration. It carries no detection part.',
 'EETimedCompetingBackgroundTrafficInput': 'Competing non-safety background traffic offered at the '
                                           'competing-load boundary interface alongside driving commands. '
                                           'Carries its offered conceptual byte count; concrete traffic '
                                           'classes belong to phase 8.',
 'EETimedCompetingBackgroundTrafficOutput': 'Carried competing non-safety background traffic leaving the '
                                            'non-actuation boundary interface separately from actuation. '
                                            'Carries its conceptual byte count for the 80% carriage '
                                            'criterion without path link loss.'}
PORT_DOCS = {'EETimedDrivingCommandInbound': 'Input port of the driving command at the command boundary interface. The '
                                 'Eclipse S-CORE path gives each driving command there.',
 'EETimedCompetingTrafficInbound': 'Input port of competing non-safety background traffic at the '
                                   'competing-load boundary interface. External vehicle-domain '
                                   'applications offer background flows there.',
 'EETimedActuationOutbound': 'Output port of applied actuation commands and the stop response at the '
                             'actuation boundary. The subject vehicle takes it and sends nothing back.',
 'EETimedBackgroundTrafficOutbound': 'Output port of carried competing non-safety background traffic at '
                                     'the non-actuation boundary interface. The non-actuation destination '
                                     'takes it and sends nothing back.'}
BOUNDARY_DOC = ('The timed vehicle network as a conceptual functional boundary. Declares two input ports and two output '
 'ports matching the four phase 2 boundary exchanges. Each item specializes its phase 2 or '
 'driver-assistance item with ISQ quantities or natural counts and no signal catalogue. Performs the one '
 'functional flow usage of the timed vehicle network.')
ALLOCATION_GROUPS = {'eeTimedIdentityAllocations': 'recordTimedNetworkIdentity carries REQ-EE-023: timed network identity is '
                               'recorded before taking the first driving command of each run.',
 'eeTimedClockSyncAllocations': 'synchronizeNodeClocks carries REQ-EE-018, a performance requirement '
                                'holding node clock offset within 5 ms in magnitude of wall-clock time.',
 'eeTimedInputAllocations': 'takeTimedDrivingCommand carries REQ-EE-012, a design constraint on command '
                            'intake: driving commands enter only from the Eclipse S-CORE path. Following '
                            'INC-EE-001, intake is instantaneous boundary receipt, while '
                            'carryTimedDrivingCommand carries REQ-EE-014, REQ-EE-016, REQ-EE-017 and '
                            'REQ-EE-020.',
 'eeTimedCommandCarriageAllocations': 'carryTimedDrivingCommand carries REQ-EE-014 and REQ-EE-020, whose '
                                      'detection-part analysis rests on phase 8. It also shares the '
                                      'carriage-delay performance bounds REQ-EE-016 and REQ-EE-017 with '
                                      'checking and application because carriage delay includes arrival '
                                      'check and commit.',
 'eeTimedBackgroundCarriageAllocations': 'carryCompetingBackgroundTraffic carries REQ-EE-015, delivering '
                                         'at least 80% of offered competing background traffic bytes '
                                         'separately from actuation.',
 'eeTimedActuationAllocations': 'checkTimedDrivingCommand and applyTimedDrivingCommand share REQ-EE-016, '
                                'REQ-EE-017, REQ-EE-019 and REQ-EE-021 for bounded arrival check, '
                                'local-clock validity, immediate application and last-valid output '
                                'soundness. applyTimedDrivingCommand alone carries REQ-EE-022 for '
                                'monotonic elapsed-absence stop-response onset.'}
CONCERN_DOCS = {'eeTimedVehicleNetworkFunctionsConcern': 'System architects and verification engineers need the functions '
                                          'of the timed vehicle network and each phase 5 requirement '
                                          'mapped to its carrying functions. Phase 7 assigns those '
                                          'functions to logical elements, and phase 10 verifies each '
                                          'requirement on them.',
 'eeTimedActuationStatesConcern': 'Safety experts and systems engineers need the states of the actuation '
                                  'ECU in a run and the function whose behavior differs in each. States '
                                  'span before the first valid command, applying valid commands, and once '
                                  'more than 200 ms of simulation time pass without a valid command.',
 'eeTimedVehicleNetworkInterfaceConcern': 'Systems engineers and software developers need the conceptual '
                                          'interfaces of the timed vehicle network before phase 7 '
                                          'allocates functions and phase 8 places software. Each boundary '
                                          'port states its item, direction and specialized item; signal '
                                          'typing starts in phase 8.'}
GRIDS = {'matrix-eeNetworkTimingRequirementFunctionMatrixView': ('Timed vehicle network requirements by function',
                                                         'Each phase 5 requirement and the functions of '
                                                         'the timed vehicle network that carry it; '
                                                         'REQ-EE-011 and REQ-EE-013 defer to phases 7 and '
                                                         '8.',
                                                         'requirements (requirement usages)',
                                                         'system functions (action usages)'),
 'table-eeNetworkTimingStateTableView': ('Timed vehicle network actuation states',
                                         'The states of the actuation ECU in a run, by valid driving '
                                         'commands and monotonic absence time, and the dependent function.',
                                         'states (state usages)',
                                         '')}
TREE_VIEW_NOTE = ('SysIDE lists the items and the seven functions of `eeTimedVehicleNetworkFunctionalFlow` without drawing '
 'the internal flows. The flows live in `EETimedVehicleNetworkFunctionalFlow`, and the requirement '
 'allocations live in `eeNetworkTimingRequirementFunctionMatrixView`.')
PROCESS_VIEW_NOTE = ('The diagram draws the six lanes, the timed vehicle network action and the five boundary flows between '
 'them. It frames both `eeTimingClockBehaviorConcern` and `eeCompetingLoadExchangeConcern` (this index '
 'prints the first). The timing, clock-offset and stop-response sequence lives in '
 '`EETimedVehicleNetworkSystemProcess` documentation, whose rows the diagram hides.')

GUIDE_HEADING = "## Functional architecture (Phase 6)"
GUIDE_STATUS_NEW = (
    "**Status: Phases 0 to 6 (framing, concerns, context, classification, needs, requirements and "
    "functional architecture), proposal.** No logical architecture, physical realization, "
    "implementation, testbed run, hardware timing claim, safety claim, compliance claim or "
    "product-line admission exists in this slice."
)
GUIDE_STATUS_OLD = (
    "**Status: Phase 0 framing, Phase 1 concerns, Phase 2 operational context, Phase 3 capability "
    "classification, Phase 4 stakeholder needs and Phase 5 requirements, proposal.**"
)
GUIDE_FRAME_BULLET = (
    f"[SysML functional architecture](../../textual-notation-of-model/packages/features/ee/ee_network_timing_functional_architecture.sysml): Phase 6 functions, flows, actuation states, "
    "conceptual boundary interfaces, requirement allocations and five review views."
)
GUIDE_NEXT_NEW = (
    "Phase 6 is proposed in this slice. Phase 7 onward and any testbed readiness probe wait for a "
    "further decision of the owner. The next model obligation is **Phase 7**, logical architecture "
    "(`DE4SDV_EENetworkTimingLogicalArchitecture`). It allocates the seven Phase 6 functions to "
    "technology-independent logical elements and defines logical active-route and background-path "
    "exchanges."
)
GUIDE_NEXT_OLD = "The next model obligation is **Phase 6**"
GUIDE_PARAGRAPHS = ['Phase 6 breaks the timed zonal vehicle network into seven functions in '
 '[DE4SDV_EENetworkTimingFunctionalArchitecture](../../textual-notation-of-model/packages/features/ee/ee_network_timing_functional_architecture.sysml). '
 'Those functions are `recordTimedNetworkIdentity`, `synchronizeNodeClocks`, `takeTimedDrivingCommand`, '
 '`carryTimedDrivingCommand`, `carryCompetingBackgroundTraffic`, `checkTimedDrivingCommand` and '
 '`applyTimedDrivingCommand`. Eleven of the thirteen Phase 5 requirements allocate to them across '
 'seventeen allocations. `recordTimedNetworkIdentity` carries `REQ-EE-023`, `synchronizeNodeClocks` '
 'carries `REQ-EE-018`, `takeTimedDrivingCommand` carries `REQ-EE-012`, and '
 '`carryCompetingBackgroundTraffic` carries `REQ-EE-015`. `carryTimedDrivingCommand` carries `REQ-EE-014` '
 'and `REQ-EE-020`, and shares `REQ-EE-016` and `REQ-EE-017` with `checkTimedDrivingCommand` and '
 '`applyTimedDrivingCommand`. `checkTimedDrivingCommand` and `applyTimedDrivingCommand` also share '
 '`REQ-EE-019` and `REQ-EE-021`, while `applyTimedDrivingCommand` alone carries `REQ-EE-022`. Two '
 'structural constraints stay unallocated in Phase 6: `REQ-EE-011` (topology) and `REQ-EE-013` '
 '(active-route and background-path confinement).',
 'The functions stay route-independent and technology-independent. `carryCompetingBackgroundTraffic` has '
 'no flow into command checking or actuation output, keeping background carriage structurally separate '
 'from actuation. `synchronizeNodeClocks` feeds local node clock readings only to '
 '`checkTimedDrivingCommand` for `[-5 ms, +100 ms]` age checking. `applyTimedDrivingCommand` tracks '
 'absence on monotonic elapsed local time so synchronized clock-offset steps never trigger a false stop '
 'response. The stop response is a state of `applyTimedDrivingCommand` leaving on the same output as '
 'applied commands, not a second command source. Before taking the first command, '
 '`recordTimedNetworkIdentity` collects startup identity reports from command carriage, background '
 'carriage, clock synchronization and command checking.',
 '`EETimedVehicleNetworkSystemProcess` runs the timed vehicle network between all six Phase 2 context '
 'parts, bound by reference. Its documentation states the competing-load, clock-offset and fault sequence, '
 'answering `eeCompetingLoadExchangeConcern` and `eeTimingClockBehaviorConcern`. `EETimedActuationStates` '
 'defines the three actuation ECU states and three transitions, with none leaving '
 '`timedGivingStopResponse`. `EETimedVehicleNetworkFunctionalBoundary` defines two input ports and two '
 'output ports using ISQ quantities and natural byte counts, with zero vehicle signal specification '
 'typing.',
 'Five views publish Phase 6: the function breakdown tree, the requirement-to-function matrix, the system '
 'process, the state table and the functional interface tree. Phase 7 owns allocating functions to logical '
 'elements and defining logical active-route and background-path exchanges (`REQ-EE-011`, `REQ-EE-013`). '
 'Phase 8 owns concrete traffic-shaping disciplines (`gapEETimingShapingMechanismOpen`), '
 'clock-synchronization mechanisms (`gapEETimingClockSyncModelOpen`), configuration files, signal typing, '
 '`REQ-EE-020` analysis and dependencies carrying `REQ-EE-011` and `REQ-EE-013`. The readiness probe and '
 'Phase 10 own testbed orchestration, host-jitter separability and measured verdicts. '
 '`tests/test_ee_network_timing_functional_architecture.py` pins the Phase 6 functions, flows, isolation, '
 'states, boundary, views and guide.']

SKELETON = """/*…*/
package DE4SDV_EENetworkTimingFunctionalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_TraceVocabulary::AllocatableFunction;
  private import DE4SDV_EENetworkTimingFraming::EETimedVehicleNetworkSystem;
  private import DE4SDV_EENetworkTimingFraming::eeCompetingLoadExchangeConcern;
  private import DE4SDV_EENetworkTimingFraming::eeTimingClockBehaviorConcern;
  private import DE4SDV_EENetworkTimingOperationalContext::CompetingBackgroundTraffic;
  private import DE4SDV_EENetworkTimingOperationalContext::NonActuationTrafficDestination;
  private import DE4SDV_EENetworkTimingOperationalContext::VehicleDomainBackgroundTrafficSource;
  private import DE4SDV_EENetworkTimingOperationalContext::eeNetworkTimingOperationalContext;
  private import DE4SDV_EEArchitectureOperationalContext::DrivingCommandSource;
  private import DE4SDV_DriverAssistanceOperationalContext::DrivingCommand;
  private import DE4SDV_DriverAssistanceOperationalContext::SCORECommandAndWarningPath;
  private import DE4SDV_OperationalContext::SubjectVehicle;
  private import DE4SDV_DriverAssistanceFunctionalArchitecture::DrivingCommandOutput;
  private import DE4SDV_EENetworkTimingNeedsRequirements::*;
  private import ScalarValues::Natural;
  private import SAF_Viewpoints::*;
  private import StandardViewDefinitions::*;
  private import SysideViews::**;
  private import Views::*;
  /* The items the functions exchange inside the timed vehicle network */
  item def EETimedNetworkIdentityRecord {
    doc /*…*/
  item def EETimedElementIdentityReport {
    doc /*…*/
  item def EETimedLocalClockReading {
    doc /*…*/
    attribute localTime : ISQ::DurationValue;
  /* The functions of the context elements of phase 2 */
  action def EETimedContextFunction {
    doc /*…*/
  action def EETimedGiveDrivingCommand :> EETimedContextFunction {
    doc /*…*/
    out drivingCommand : DrivingCommand;
  action def EETimedCarryCommandOverSCORE :> EETimedContextFunction {
    doc /*…*/
    in drivingCommand : DrivingCommand;
    out carriedCommand : DrivingCommand;
  action def EETimedOfferCompetingBackgroundTraffic :> EETimedContextFunction {
    doc /*…*/
    out backgroundTraffic : CompetingBackgroundTraffic;
  action def EETimedMoveVehicle :> EETimedContextFunction {
    doc /*…*/
    in appliedCommand : DrivingCommand;
  action def EETimedReceiveNonActuationTraffic :> EETimedContextFunction {
    doc /*…*/
    in backgroundTraffic : CompetingBackgroundTraffic;
  /* Functions */
  action def EETimedRecordNetworkIdentity :> AllocatableFunction {
    doc /*…*/
    in commandCarrierIdentityReport : EETimedElementIdentityReport;
    in backgroundCarrierIdentityReport : EETimedElementIdentityReport;
    in clockSyncIdentityReport : EETimedElementIdentityReport;
    in checkIdentityReport : EETimedElementIdentityReport;
    out identityRecord : EETimedNetworkIdentityRecord;
  action def EETimedSynchronizeNodeClocks :> AllocatableFunction {
    doc /*…*/
    out localClockReading : EETimedLocalClockReading;
    out clockSyncIdentityReport : EETimedElementIdentityReport;
  action def EETimedTakeDrivingCommand :> AllocatableFunction {
    doc /*…*/
    in drivingCommand : DrivingCommand;
    out takenCommand : DrivingCommand;
  action def EETimedCarryDrivingCommand :> AllocatableFunction {
    doc /*…*/
    in takenCommand : DrivingCommand;
    out carriedCommand : DrivingCommand;
    out commandCarrierIdentityReport : EETimedElementIdentityReport;
  action def EETimedCarryCompetingBackgroundTraffic :> AllocatableFunction {
    doc /*…*/
    in competingTraffic : CompetingBackgroundTraffic;
    out carriedBackgroundTraffic : CompetingBackgroundTraffic;
    out backgroundCarrierIdentityReport : EETimedElementIdentityReport;
  action def EETimedCheckDrivingCommand :> AllocatableFunction {
    doc /*…*/
    in carriedCommand : DrivingCommand;
    in localClockReading : EETimedLocalClockReading;
    out validCommand : DrivingCommand;
    out checkIdentityReport : EETimedElementIdentityReport;
  action def EETimedApplyDrivingCommand :> AllocatableFunction {
    doc /*…*/
    in validCommand : DrivingCommand;
    out appliedCommand : DrivingCommand;
  /* The functional breakdown of the timed vehicle network */
  action def EETimedVehicleNetworkFunctionalFlow {
    doc /*…*/
    in item drivingCommand : DrivingCommand;
    in item competingTraffic : CompetingBackgroundTraffic;
    out item appliedCommand : DrivingCommand;
    out item carriedBackgroundTraffic : CompetingBackgroundTraffic;
    action recordTimedNetworkIdentity : EETimedRecordNetworkIdentity {
      in commandCarrierIdentityReport;
      in backgroundCarrierIdentityReport;
      in clockSyncIdentityReport;
      in checkIdentityReport;
      out identityRecord;
    action synchronizeNodeClocks : EETimedSynchronizeNodeClocks {
      out localClockReading;
      out clockSyncIdentityReport;
    action takeTimedDrivingCommand : EETimedTakeDrivingCommand {
      in drivingCommand = EETimedVehicleNetworkFunctionalFlow::drivingCommand;
      out takenCommand;
    first recordTimedNetworkIdentity then takeTimedDrivingCommand;
    action carryTimedDrivingCommand : EETimedCarryDrivingCommand {
      in takenCommand;
      out carriedCommand;
      out commandCarrierIdentityReport;
    flow from takeTimedDrivingCommand.takenCommand to carryTimedDrivingCommand.takenCommand;
    flow from carryTimedDrivingCommand.commandCarrierIdentityReport to recordTimedNetworkIdentity.commandCarrierIdentityReport;
    action carryCompetingBackgroundTraffic : EETimedCarryCompetingBackgroundTraffic {
      in competingTraffic = EETimedVehicleNetworkFunctionalFlow::competingTraffic;
      out carriedBackgroundTraffic = EETimedVehicleNetworkFunctionalFlow::carriedBackgroundTraffic;
      out backgroundCarrierIdentityReport;
    flow from carryCompetingBackgroundTraffic.backgroundCarrierIdentityReport to recordTimedNetworkIdentity.backgroundCarrierIdentityReport;
    action checkTimedDrivingCommand : EETimedCheckDrivingCommand {
      in carriedCommand;
      in localClockReading;
      out validCommand;
      out checkIdentityReport;
    flow from carryTimedDrivingCommand.carriedCommand to checkTimedDrivingCommand.carriedCommand;
    flow from synchronizeNodeClocks.localClockReading to checkTimedDrivingCommand.localClockReading;
    flow from synchronizeNodeClocks.clockSyncIdentityReport to recordTimedNetworkIdentity.clockSyncIdentityReport;
    flow from checkTimedDrivingCommand.checkIdentityReport to recordTimedNetworkIdentity.checkIdentityReport;
    action applyTimedDrivingCommand : EETimedApplyDrivingCommand {
      in validCommand;
      out appliedCommand = EETimedVehicleNetworkFunctionalFlow::appliedCommand;
    flow from checkTimedDrivingCommand.validCommand to applyTimedDrivingCommand.validCommand;
  action eeTimedVehicleNetworkFunctionalFlow : EETimedVehicleNetworkFunctionalFlow;
  /* The system process: the timed vehicle network between the context elements */
  action def EETimedVehicleNetworkSystemProcess {
    doc /*…*/
    ref part commandSource : DrivingCommandSource = eeNetworkTimingOperationalContext::commandSource {
      doc /*…*/
      perform action giveTimedCommands : EETimedGiveDrivingCommand;
    ref part scorePath : SCORECommandAndWarningPath = eeNetworkTimingOperationalContext::scorePath {
      doc /*…*/
      perform action handOverTimedCommands : EETimedCarryCommandOverSCORE;
    ref part backgroundTrafficSource : VehicleDomainBackgroundTrafficSource = eeNetworkTimingOperationalContext::backgroundTrafficSource {
      doc /*…*/
      perform action offerBackgroundTraffic : EETimedOfferCompetingBackgroundTraffic;
    ref part timedVehicleNetwork : EETimedVehicleNetworkSystem = eeNetworkTimingOperationalContext::timedVehicleNetwork {
      doc /*…*/
      perform eeTimedVehicleNetworkFunctionalFlow;
    ref part vehicle : SubjectVehicle = eeNetworkTimingOperationalContext::vehicle {
      doc /*…*/
      perform action moveTimedVehicle : EETimedMoveVehicle;
    ref part nonActuationDestination : NonActuationTrafficDestination = eeNetworkTimingOperationalContext::nonActuationDestination {
      doc /*…*/
      perform action receiveBackgroundTraffic : EETimedReceiveNonActuationTraffic;
    flow from commandSource.giveTimedCommands.drivingCommand to scorePath.handOverTimedCommands.drivingCommand;
    flow from scorePath.handOverTimedCommands.carriedCommand to timedVehicleNetwork.eeTimedVehicleNetworkFunctionalFlow.drivingCommand;
    flow from backgroundTrafficSource.offerBackgroundTraffic.backgroundTraffic to timedVehicleNetwork.eeTimedVehicleNetworkFunctionalFlow.competingTraffic;
    flow from timedVehicleNetwork.eeTimedVehicleNetworkFunctionalFlow.appliedCommand to vehicle.moveTimedVehicle.appliedCommand;
    flow from timedVehicleNetwork.eeTimedVehicleNetworkFunctionalFlow.carriedBackgroundTraffic to nonActuationDestination.receiveBackgroundTraffic.backgroundTraffic;
  action eeTimedVehicleNetworkSystemProcess : EETimedVehicleNetworkSystemProcess;
  /* States */
  state def EETimedActuationStates {
    doc /*…*/
    state timedNoValidCommandYet {
      doc /*…*/
    state timedApplyingValidCommands {
      doc /*…*/
    state timedGivingStopResponse {
      doc /*…*/
    transition first timedNoValidCommandYet then timedApplyingValidCommands;
    transition first timedNoValidCommandYet then timedGivingStopResponse;
    transition first timedApplyingValidCommands then timedGivingStopResponse;
  /* The function whose behavior differs by state depends on it */
  dependency eeTimedApplyDependsOnNoValidCommandYetState from EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand to EETimedActuationStates::timedNoValidCommandYet;
  dependency eeTimedApplyDependsOnApplyingValidCommandsState from EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand to EETimedActuationStates::timedApplyingValidCommands;
  dependency eeTimedApplyDependsOnGivingStopResponseState from EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand to EETimedActuationStates::timedGivingStopResponse;
  /* The conceptual interfaces of the timed vehicle network */
  item def EETimedDrivingCommandInput :> DrivingCommandOutput {
    doc /*…*/
  item def EETimedActuationOutput :> DrivingCommand {
    doc /*…*/
    attribute steeringAngle : ISQ::AngularMeasureValue;
    attribute acceleration : ISQ::AccelerationValue;
  item def EETimedCompetingBackgroundTrafficInput :> CompetingBackgroundTraffic {
    doc /*…*/
    attribute offeredByteCount : Natural;
  item def EETimedCompetingBackgroundTrafficOutput :> CompetingBackgroundTraffic {
    doc /*…*/
    attribute carriedByteCount : Natural;
  port def EETimedDrivingCommandInbound {
    doc /*…*/
    in item drivingCommand : EETimedDrivingCommandInput;
  port def EETimedCompetingTrafficInbound {
    doc /*…*/
    in item competingTraffic : EETimedCompetingBackgroundTrafficInput;
  port def EETimedActuationOutbound {
    doc /*…*/
    out item appliedCommand : EETimedActuationOutput;
  port def EETimedBackgroundTrafficOutbound {
    doc /*…*/
    out item carriedBackgroundTraffic : EETimedCompetingBackgroundTrafficOutput;
  part def EETimedVehicleNetworkFunctionalBoundary :> EETimedVehicleNetworkSystem {
    doc /*…*/
    port drivingCommandIn : EETimedDrivingCommandInbound;
    port competingTrafficIn : EETimedCompetingTrafficInbound;
    port actuationOut : EETimedActuationOutbound;
    port backgroundTrafficOut : EETimedBackgroundTrafficOutbound;
    perform eeTimedVehicleNetworkFunctionalFlow : EETimedVehicleNetworkFunctionalFlow {
      in item drivingCommand = drivingCommandIn.drivingCommand;
      in item competingTraffic = competingTrafficIn.competingTraffic;
      out item appliedCommand = actuationOut.appliedCommand;
      out item carriedBackgroundTraffic = backgroundTrafficOut.carriedBackgroundTraffic;
  /* Requirement-to-function allocations (allocatedTo) */
  comment eeTimedIdentityAllocations /*…*/
  allocation eeTimedNetworkIdentityResponsibility allocate reqRecordTimedNetworkIdentity to EETimedVehicleNetworkFunctionalFlow::recordTimedNetworkIdentity;
  comment eeTimedClockSyncAllocations /*…*/
  allocation eeTimedNodeClockOffsetResponsibility allocate reqKeepNodeClockOffsetWithin5Ms to EETimedVehicleNetworkFunctionalFlow::synchronizeNodeClocks;
  comment eeTimedInputAllocations /*…*/
  allocation eeTimedTakeOnlyFromSCOREPathResponsibility allocate reqTakeCommandsOnlyFromSCOREPath to EETimedVehicleNetworkFunctionalFlow::takeTimedDrivingCommand;
  comment eeTimedCommandCarriageAllocations /*…*/
  allocation eeTimedCarryUnaffectedCommandsResponsibility allocate reqCarryUnaffectedCommandsUnchanged to EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
  allocation eeTimedCarryDelayCeilingResponsibility allocate reqCarryCommandWithin20MsUnderShapedLoad to EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
  allocation eeTimedCarryDelaySpreadResponsibility allocate reqBoundDelaySpreadWithin5Ms to EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
  allocation eeTimedDetectionPartsResponsibility allocate reqPassDetectionPartsUnchangedUnderLoad to EETimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
  comment eeTimedBackgroundCarriageAllocations /*…*/
  allocation eeTimedCarryBackgroundTrafficResponsibility allocate reqCarryCompetingBackgroundTrafficAcrossBackbone to EETimedVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic;
  comment eeTimedActuationAllocations /*…*/
  allocation eeTimedCheckDelayCeilingResponsibility allocate reqCarryCommandWithin20MsUnderShapedLoad to EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
  allocation eeTimedApplyDelayCeilingResponsibility allocate reqCarryCommandWithin20MsUnderShapedLoad to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  allocation eeTimedCheckDelaySpreadResponsibility allocate reqBoundDelaySpreadWithin5Ms to EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
  allocation eeTimedApplyDelaySpreadResponsibility allocate reqBoundDelaySpreadWithin5Ms to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  allocation eeTimedCheckValidCommandResponsibility allocate reqApplyValidCommandsUnderClockOffsetAndLoad to EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
  allocation eeTimedApplyValidCommandResponsibility allocate reqApplyValidCommandsUnderClockOffsetAndLoad to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  allocation eeTimedCheckLastValidCommandResponsibility allocate reqGiveOnlyLastValidCommandUnderLoad to EETimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
  allocation eeTimedGiveLastValidCommandResponsibility allocate reqGiveOnlyLastValidCommandUnderLoad to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  allocation eeTimedStopResponseResponsibility allocate reqStartStopResponseAfter200MsUnderLoad to EETimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
  /* Views */
  concern eeTimedVehicleNetworkFunctionsConcern : FunctionalBehaviorConcern {
    doc /*…*/
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  view eeNetworkTimingFunctionBreakdownView {
    viewpoint eeTimedFunctionBreakdownViewpoint : SystemFunctionalBreakdownStructureViewpoint {
      frame eeTimedVehicleNetworkFunctionsConcern;
    expose eeTimedVehicleNetworkFunctionalFlow;
    render asTreeDiagram;
  view eeNetworkTimingRequirementFunctionMatrixView : MVD::MatrixView {
    viewpoint eeTimedRequirementFunctionViewpoint : SystemRequirementTraceabilityViewpoint {
      frame eeTimedVehicleNetworkFunctionsConcern;
    view :>> rowView {
      expose reqTimedTopologyExtendsZonalRoutes;
      expose reqTakeCommandsOnlyFromSCOREPath;
      expose reqIsolateActiveRouteAndBackgroundPath;
      expose reqCarryUnaffectedCommandsUnchanged;
      expose reqCarryCompetingBackgroundTrafficAcrossBackbone;
      expose reqCarryCommandWithin20MsUnderShapedLoad;
      expose reqBoundDelaySpreadWithin5Ms;
      expose reqKeepNodeClockOffsetWithin5Ms;
      expose reqApplyValidCommandsUnderClockOffsetAndLoad;
      expose reqPassDetectionPartsUnchangedUnderLoad;
      expose reqGiveOnlyLastValidCommandUnderLoad;
      expose reqStartStopResponseAfter200MsUnderLoad;
      expose reqRecordTimedNetworkIdentity;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    view :>> columnView {
      expose eeTimedVehicleNetworkFunctionalFlow::recordTimedNetworkIdentity;
      expose eeTimedVehicleNetworkFunctionalFlow::synchronizeNodeClocks;
      expose eeTimedVehicleNetworkFunctionalFlow::takeTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::carryTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::carryCompetingBackgroundTraffic;
      expose eeTimedVehicleNetworkFunctionalFlow::checkTimedDrivingCommand;
      expose eeTimedVehicleNetworkFunctionalFlow::applyTimedDrivingCommand;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    view :>> cellView {
      expose DE4SDV_EENetworkTimingFunctionalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
  /* The timed vehicle network in operation as a process */
  view eeNetworkTimingSystemProcessView : ActionFlowView {
    viewpoint eeTimedSystemProcessViewpoint : SystemProcessViewpoint {
      frame eeTimingClockBehaviorConcern;
      frame eeCompetingLoadExchangeConcern;
    expose EETimedVehicleNetworkSystemProcess::*;
    expose EETimedVehicleNetworkSystemProcess::commandSource::*;
    expose EETimedVehicleNetworkSystemProcess::scorePath::*;
    expose EETimedVehicleNetworkSystemProcess::backgroundTrafficSource::*;
    expose EETimedVehicleNetworkSystemProcess::timedVehicleNetwork::*;
    expose EETimedVehicleNetworkSystemProcess::vehicle::*;
    expose EETimedVehicleNetworkSystemProcess::nonActuationDestination::*;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
  /* The states, and the function that depends on them */
  concern eeTimedActuationStatesConcern : SystemStateConcern {
    doc /*…*/
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  view eeNetworkTimingStateTableView : TVD::TableView {
    viewpoint eeTimedStateTableViewpoint : SystemStateViewpoint {
      frame eeTimedActuationStatesConcern;
    expose EETimedActuationStates::timedNoValidCommandYet;
    expose EETimedActuationStates::timedApplyingValidCommands;
    expose EETimedActuationStates::timedGivingStopResponse;
    filter @ SysML::StateUsage;
    attribute :>> maxRowHeight = 300;
    view State :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    view DependentFunctions :> columnViews {
      attribute :>> featureToRender = CT::documentation;
      attribute :>> columnWidth = 360;
  /* The conceptual interfaces of the timed vehicle network */
  concern eeTimedVehicleNetworkInterfaceConcern : FunctionalInterfaceConcern {
    doc /*…*/
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  view eeNetworkTimingFunctionalInterfaceView {
    viewpoint eeTimedFunctionalInterfaceViewpoint : SystemInterfaceDefinitionViewpoint {
      frame eeTimedVehicleNetworkInterfaceConcern;
    expose EETimedActuationOutbound;
    expose EETimedBackgroundTrafficOutbound;
    expose EETimedCompetingTrafficInbound;
    expose EETimedDrivingCommandInbound;
    attribute showAnnotationRows = false;
    render asTreeDiagram;"""


def _raw() -> str:
    assert MODEL.is_file(), "phase 6 of INC-EE-002 needs the functional architecture model"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", text).split())


def _header_paragraphs() -> list[str]:
    match = re.match(r"/\*(.*?)\*/", _raw(), re.S)
    assert match, "file header missing"
    raw_lines = [re.sub(r"^\s*\*\s?", "", line).rstrip() for line in match.group(1).splitlines()]
    return [" ".join(block.split()) for block in re.split(r"\n\s*\n", "\n".join(raw_lines).strip())]


def _header() -> str:
    return " ".join(_header_paragraphs())


def _doc(declaration: str) -> str:
    raw = _raw()
    assert raw.count(declaration) == 1, f"expected one declaration for {declaration}"
    body = braced_body(raw, declaration)
    match = re.match(r"\s*doc\s*/\*(.*?)\*/", body, re.S)
    assert match, f"leading doc missing in {declaration}"
    return _flat(match.group(1))


def _comment(name: str) -> str:
    match = re.search(rf"(?m)^  comment\s+{re.escape(name)}\s*/\*(.*?)\*/", _raw(), re.S)
    assert match, f"comment {name} missing"
    return _flat(match.group(1))


def _direct(body: str) -> str:
    out: list[str] = []
    depth = 0
    for ch in body:
        if ch == "{":
            if depth == 0:
                out.append(ch)
            depth += 1
        elif ch == "}":
            depth -= 1
        elif depth == 0:
            out.append(ch)
    return "".join(out)


def _attributes(body: str) -> dict[str, str]:
    direct = _direct(body)
    declared = dict(re.findall(r"\battribute\s+(\w+)\s*:\s*([\w:]+)\s*;", direct))
    assert len(re.findall(r"\battribute\b", direct)) == len(declared)
    return declared


def _docs() -> list[str]:
    """Every /* ... */ and // ... comment text of the package, flattened."""
    raw = _raw()
    return [_flat(text) for text in re.findall(r"/\*(.*?)\*/", raw, re.S)] + [
        _flat(text) for text in re.findall(r"//([^\n]*)", raw)
    ]


def _flow_body() -> str:
    return braced_body(_code(), f"action def {FLOW}")


def _process_body() -> str:
    return braced_body(_code(), f"action def {PROCESS}")


def _process_paragraphs() -> list[str]:
    body = braced_body(_raw(), f"action def {PROCESS}")
    match = re.match(r"\s*doc\s*/\*(.*?)\*/", body, re.S)
    assert match, "process doc missing"
    raw_lines = [re.sub(r"^\s*\*\s?", "", line).rstrip() for line in match.group(1).splitlines()]
    return [" ".join(block.split()) for block in re.split(r"\n\s*\n", "\n".join(raw_lines).strip())]


def _requirements() -> list[tuple[str, str, str]]:
    code = strip_comments(NEEDS_REQUIREMENTS.read_text(encoding="utf-8"))
    reqs = re.findall(r"\brequirement\s+<'(REQ-EE-\d+)'>\s+(\w+)\s*:\s*(\w+)\s*\{", code)
    assert len(reqs) == 13
    return reqs


def _allocations() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for _alloc, req, fn in re.findall(
        rf"(?m)^  allocation\s+(\w+)\s+allocate\s+(\w+)\s+to\s+{FLOW}::(\w+)\s*;",
        _code(),
    ):
        found.setdefault(req, set()).add(fn)
    return found


def _skeleton() -> list[str]:
    """Declarations + section comments skeleton matching INC-EE-001."""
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


def _guide_section(guide: str, heading: str) -> str:
    after = guide.split(heading + "\n", 1)[1]
    return after.split("\n## ", 1)[0]


def test_the_charter_includes_the_phase_6_package():
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    charter = braced_body(framing, "part eeNetworkTimingCharter : IncrementCharter")
    artifacts = re.findall(r'"(\w+)"', re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S).group(1))
    assert artifacts.index(PACKAGE) == artifacts.index("DE4SDV_EENetworkTimingNeedsRequirements") + 1
    assert artifacts.count(PACKAGE) == 1
    assert re.search(rf"(?m)^package\s+{PACKAGE}\s*\{{", _code())
    assert len(re.findall(r"(?m)^package\s+\w+", _code())) == 1


def test_the_package_declares_the_seven_functions_and_internal_items():
    code = _code()
    assert f"package {PACKAGE} {{" in code
    assert code.count("private import DE4SDV_TraceVocabulary::AllocatableFunction;") == 1
    assert not re.search(r"\bdef\s+AllocatableFunction\b", code), "no local homonym of AllocatableFunction"
    items = re.findall(r"(?m)^  item def (\w+)\s*\{", code)
    assert items == list(INTERNAL_ITEMS)
    for item_name, attrs in INTERNAL_ITEMS.items():
        body = braced_body(code, f"item def {item_name}")
        assert _attributes(body) == attrs, item_name
        assert _doc(f"item def {item_name}") == INTERNAL_ITEM_DOCS[item_name], item_name

    defs = re.findall(r"(?m)^  action def (\w+)\s*:>\s*AllocatableFunction\s*\{", code)
    assert defs == list(FUNCTIONS.values())
    all_specialized = re.findall(r"\baction\s+def\s+(\w+)\s*:>\s*([^{;]+?)\s*\{", code)
    assert {name: base for name, base in all_specialized if base == "AllocatableFunction"} == {
        name: "AllocatableFunction" for name in FUNCTIONS.values()
    }
    assert {name: base for name, base in all_specialized if base != "AllocatableFunction"} == {
        name: CONTEXT_FUNCTION_ROOT for name in CONTEXT_FUNCTIONS
    }
    for fn_usage, fn_def in FUNCTIONS.items():
        raw_body = braced_body(code, f"action def {fn_def} :> AllocatableFunction")
        assert "{" not in raw_body, f"{fn_def}: leaf function owns no nested block"
        params = re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", raw_body)
        assert params == FUNCTION_PARAMETERS[fn_def], fn_def
        assert len(re.findall(r"\b(?:in|out|inout)\b", raw_body)) == len(params), (
            f"{fn_def}: every directed feature must be a pinned parameter"
        )
        doc = _doc(f"action def {fn_def} :> AllocatableFunction")
        assert doc == FUNCTION_DOCS[fn_def], fn_def
        assert "REQ-EE-" not in doc, f"{fn_def}: no inline REQ-EE- citation in function doc"
    assert re.search(rf"\baction\s+{FLOW_USAGE}\s*:\s*{FLOW}\s*;", code)


def test_the_functional_flow_connects_items_and_enforces_structural_isolation():
    body = _flow_body()
    direct = _direct(body)
    assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", direct) == FLOW_PARAMETERS
    assert re.findall(r"\baction\s+(\w+)\s*:\s*(\w+)\s*\{", direct) == list(FUNCTIONS.items())
    assert len(re.findall(r"\baction\b", direct)) == len(FUNCTIONS), "no stealth semicolon-only action"
    actual_flows = re.findall(r"(?m)^\s*flow\s+from\s+([\w.]+)\s+to\s+([\w.]+)\s*;\s*$", direct)
    assert actual_flows == FLOWS
    assert len(re.findall(r"\bflow\b", body)) == len(FLOWS), "only whole-line plain flows in flow body"
    assert not re.search(r"\b(?:succession|message|bind|connection|connect|interface|allocate)\b", body), (
        "no succession flow, message, bind, connection, interface or allocate in flow body"
    )
    assert re.findall(r"(?m)^\s*first\s+(\w+)\s+then\s+(\w+)\s*;\s*$", direct) == SUCCESSIONS
    assert len(re.findall(r"\b(?:first|then)\b", body)) == 2 * len(SUCCESSIONS)

    # Exact reference-count guards on isolated functions in flow body
    assert len(re.findall(r"\bcarryCompetingBackgroundTraffic\b", body)) == 2
    assert len(re.findall(r"\bsynchronizeNodeClocks\b", body)) == 3
    assert len(re.findall(r"\brecordTimedNetworkIdentity\b", body)) == 6

    # Bindings to flow parameters
    found_bindings: set[tuple[str, str, str, str]] = set()
    for fn_usage, fn_def in FUNCTIONS.items():
        fn_body = braced_body(body, f"action {fn_usage} : {fn_def}")
        for direction, param, target in re.findall(
            rf"\b(in|out)\s+(\w+)\s*=\s*{FLOW}::(\w+)\s*;", fn_body
        ):
            found_bindings.add((fn_usage, direction, param, target))
    assert found_bindings == BINDINGS
    assert _doc(f"action def {FLOW}") == FLOW_DOC

    # Structural isolation checked against parsed model flows (not hardcoded constant)
    command_fns = {
        "takeTimedDrivingCommand",
        "carryTimedDrivingCommand",
        "checkTimedDrivingCommand",
        "applyTimedDrivingCommand",
    }
    for src, dst in actual_flows:
        src_fn, dst_fn = src.split(".")[0], dst.split(".")[0]
        if src_fn == "carryCompetingBackgroundTraffic":
            assert dst_fn not in command_fns, f"background traffic leaked into {dst_fn}"
        if src_fn in command_fns:
            assert dst_fn != "carryCompetingBackgroundTraffic", "command flow leaked into background carriage"
        if src_fn == "synchronizeNodeClocks":
            assert dst_fn != "applyTimedDrivingCommand", (
                "local clock reading must not feed applyTimedDrivingCommand (monotonic elapsed absence)"
            )
        if src_fn == "recordTimedNetworkIdentity":
            pytest.fail(f"recordTimedNetworkIdentity must not feed {dst_fn}")


def test_eleven_requirements_allocate_across_seventeen_allocations():
    code = _code()
    raw_allocs = re.findall(
        rf"(?m)^  allocation\s+(\w+)\s+allocate\s+(\w+)\s+to\s+{FLOW}::(\w+)\s*;", code
    )
    assert len(raw_allocs) == ALLOCATION_COUNT
    assert {a: (r, f) for a, r, f in raw_allocs} == ALLOCATIONS
    assert len(re.findall(r"\ballocation\b", code)) == ALLOCATION_COUNT

    allocated = _allocations()
    assert allocated == ALLOCATED
    requirements = _requirements()
    functional = [name for _, name, kind in requirements if kind == "FunctionalRequirementCandidate"]
    assert len(functional) == 6 and all(name in allocated for name in functional)
    assert {name for _, name, _ in requirements} - set(allocated) == set(LEFT_TO_PHASES_7_AND_8)
    assert set(allocated) <= {name for _, name, _ in requirements}
    assert set().union(*allocated.values()) == set(FUNCTIONS), "every function carries a requirement"


def test_req_ee_011_and_req_ee_013_are_left_to_phases_7_and_8():
    header = _header()
    assert "REQ-EE-011" in header and "REQ-EE-013" in header
    assert "Phase 7 defines the logical elements for those constraints" in header
    assert "phase 8 places the realizing elements and carries them by dependency" in header
    code = _code()
    req_pairs = {(s, n) for s, n, _ in _requirements()}
    for name, short in LEFT_TO_PHASES_7_AND_8.items():
        assert name not in _allocations(), short
        assert not re.search(rf"\b(?:allocate|dependency|satisfy|refine)\b[^;]*\b{name}\b", code), short
        assert (short, name) in req_pairs


def test_the_package_asserts_no_satisfaction_and_no_refinement():
    assert not re.search(r"\b(?:satisfy|refine)\b", _code()), "phase 6 asserts no satisfaction"


@pytest.mark.parametrize("group", list(ALLOCATION_GROUPS))
def test_each_group_of_allocations_states_its_text_of_record(group):
    assert _comment(group) == ALLOCATION_GROUPS[group]
    names = re.findall(r"(?m)^  comment\s+(\w+)|^  allocation\s+(\w+)", _raw())
    order = [comment or allocation for comment, allocation in names]
    start = order.index(group)
    following = order[start + 1 :]
    end = next((n for n, name in enumerate(following) if name in ALLOCATION_GROUPS), len(following))
    assert following[:end] == GROUPED[group], group
    assert [name for name in order if name in ALLOCATION_GROUPS] == list(ALLOCATION_GROUPS)


def test_the_states_transitions_and_state_dependencies():
    code = _code()
    assert not re.search(r"\b(?:parallel|calc|exhibit)\b", code), "no parallel, calc or exhibit in package"
    state_body = braced_body(code, f"state def {STATE_DEF}")
    assert not re.search(
        r"\b(?:parallel|entry|do|exit|accept|perform|action|calc|exhibit)\b", state_body
    ), "no executable behaviors in state def"
    direct_states = _direct(state_body)
    assert re.findall(r"\bstate\s+(\w+)\s*\{", direct_states) == STATES
    assert len(re.findall(r"\bstate\b", direct_states)) == len(STATES)
    assert _doc(f"state def {STATE_DEF}") == STATE_DEF_DOC
    for state in STATES:
        body = braced_body(state_body, f"state {state}")
        assert not re.search(r"\b(?:entry|do|exit|accept|perform|action)\b", body), state
        assert _doc(f"state {state}") == STATE_DOCS[state], state

    # Parse every transition in code (catches commentless illegal transitions too)
    code_transitions = re.findall(r"\btransition\s+first\s+(\w+)\s+then\s+(\w+)\s*;", state_body)
    assert len(re.findall(r"\btransition\b", state_body)) == len(code_transitions) == len(TRANSITIONS)
    assert code_transitions == list(TRANSITIONS)

    # Parse transition lines and multi-line // comments directly from raw text
    raw_state = braced_body(_raw(), f"state def {STATE_DEF}")
    found_trans: dict[tuple[str, str], str] = {}
    lines = raw_state.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^\s*transition\s+first\s+(\w+)\s+then\s+(\w+)\s*;\s*//\s*(.*)$", lines[i])
        if m:
            parts = [m.group(3).strip()]
            i += 1
            while i < len(lines) and re.match(r"^\s*//\s*(.*)$", lines[i]):
                parts.append(re.match(r"^\s*//\s*(.*)$", lines[i]).group(1).strip())
                i += 1
            found_trans[(m.group(1), m.group(2))] = " ".join(parts)
            continue
        i += 1
    assert found_trans == TRANSITIONS
    assert not [dst for src, dst in code_transitions if src == "timedGivingStopResponse"], (
        "no transition leaves timedGivingStopResponse"
    )

    deps = set(
        re.findall(
            rf"\bdependency\s+\w+\s+from\s+{FLOW}::(\w+)\s+to\s+{STATE_DEF}::(\w+)\s*;",
            code,
        )
    )
    assert deps == STATE_DEPENDENCIES
    assert len(re.findall(r"\bdependency\b", code)) == len(STATE_DEPENDENCIES)


def test_the_context_elements_and_system_process():
    code = _code()
    assert re.search(rf"\baction\s+def\s+{CONTEXT_FUNCTION_ROOT}\s*\{{", code)
    assert not re.search(rf"\baction\s+def\s+{CONTEXT_FUNCTION_ROOT}\s*:>", code)
    assert _doc(f"action def {CONTEXT_FUNCTION_ROOT}") == CONTEXT_ROOT_DOC

    operation = braced_body(
        strip_comments(OPERATIONAL_CONTEXT.read_text(encoding="utf-8")),
        "action def TimedVehicleNetworkOperation",
    )
    for name, (parameters, phase_2_action) in CONTEXT_FUNCTIONS.items():
        raw_body = braced_body(code, f"action def {name} :> {CONTEXT_FUNCTION_ROOT}")
        assert "{" not in raw_body, f"{name}: context function owns no nested block"
        found_params = re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", raw_body)
        assert found_params == parameters, name
        assert len(re.findall(r"\b(?:in|out|inout)\b", raw_body)) == len(parameters), name
        phase_2 = braced_body(operation, f"action {phase_2_action}")
        assert re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", phase_2) == parameters, name
        assert _doc(f"action def {name} :> {CONTEXT_FUNCTION_ROOT}") == CONTEXT_DOCS[name], name

    body = _process_body()
    direct = _direct(body)
    assert re.findall(r"\bref\s+part\s+(\w+)\s*:\s*(\w+)\s*=\s*([\w:]+)\s*\{", direct) == [
        (name, typed, bound) for name, (typed, bound, _) in PARTICIPANTS.items()
    ]
    assert len(re.findall(r"\bpart\b", direct)) == len(PARTICIPANTS)
    assert not re.search(r"(?<!ref )\bpart\s+\w+", direct), "process declares no part of its own"
    context = _direct(
        braced_body(
            strip_comments(OPERATIONAL_CONTEXT.read_text(encoding="utf-8")),
            f"part {CONTEXT_USAGE} : SystemContext",
        )
    )
    parts = dict(re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)", context))
    assert set(parts) == set(PARTICIPANTS), "one participant per phase 2 context part"
    for name, (typed, bound, functions) in PARTICIPANTS.items():
        assert parts[bound.split("::")[-1]] == typed, name
        part = braced_body(body, f"ref part {name} : {typed} = {bound}")
        assert re.findall(r"\bperform\s+action\s+(\w+)\s*:\s*(\w+)\s*;", part) == list(functions.items()), name
        if name == "timedVehicleNetwork":
            assert re.findall(r"\bperform\s+(\w+)\s*;", part) == [FLOW_USAGE]
        else:
            assert not re.search(r"\bperform\s+\w+\s*;", part), name
        assert _doc(f"ref part {name} : {typed} = {bound}") == PARTICIPANT_DOCS[name], name

    actual_process_flows = re.findall(r"(?m)^\s*flow\s+from\s+([\w.]+)\s+to\s+([\w.]+)\s*;\s*$", body)
    assert actual_process_flows == PROCESS_FLOWS
    assert len(re.findall(r"\bflow\b", body)) == len(PROCESS_FLOWS)
    assert not [f for f in actual_process_flows if f[0].startswith(("vehicle.", "nonActuationDestination."))], (
        "nothing flows back from vehicle or nonActuationDestination"
    )
    assert re.search(rf"\baction\s+{PROCESS_USAGE}\s*:\s*{PROCESS}\s*;", code)
    assert "allocate" not in body
    assert _process_paragraphs() == PROCESS_PARAGRAPHS


def test_the_boundary_reuses_driving_command_output_and_uses_no_vss():
    code = _code()
    raw = _raw()
    assert "VSS" not in raw and "COVESA" not in raw and "DE4SDV_VSS_Extensions" not in raw
    assert "No vehicle signal specification is imported or used anywhere in this package." in _header()
    assert "private import ISQ::*;" not in code

    item, base, attributes = DRIVING_ITEM
    assert code.count("private import DE4SDV_DriverAssistanceFunctionalArchitecture::") == 1
    assert f"private import DE4SDV_DriverAssistanceFunctionalArchitecture::{item};" in code
    driving = strip_comments(DRIVING_FUNCTIONS.read_text(encoding="utf-8"))
    assert _attributes(braced_body(driving, f"item def {item} :> {base}")) == attributes
    assert not re.search(
        r"\b(?:attribute|item|part|ref)\b",
        braced_body(code, "item def EETimedDrivingCommandInput :> DrivingCommandOutput"),
    ), "EETimedDrivingCommandInput must add no attribute"

    specializations = dict(re.findall(r"\bitem\s+def\s+(\w+)\s*:>\s*(\w+)\s*\{", code))
    assert specializations == BOUNDARY_ITEM_SPECIALIZATIONS
    for name, attrs in BOUNDARY_ITEM_ATTRIBUTES.items():
        body = braced_body(code, f"item def {name} :> {BOUNDARY_ITEM_SPECIALIZATIONS[name]}")
        assert _attributes(body) == attrs, name
        assert _doc(f"item def {name} :> {BOUNDARY_ITEM_SPECIALIZATIONS[name]}") == BOUNDARY_ITEM_DOCS[name], name

    for port, spec in BOUNDARY_PORTS.items():
        body = braced_body(code, f"port def {port}")
        assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", body) == [spec], port
        assert len(re.findall(r"\b(?:in|out|inout)\b", body)) == 1, port
        assert _doc(f"port def {port}") == PORT_DOCS[port], port
    assert re.findall(r"\bport\s+def\s+(\w+)", code) == list(BOUNDARY_PORTS)

    boundary = braced_body(code, f"part def {BOUNDARY} :> EETimedVehicleNetworkSystem")
    assert re.findall(r"\bport\s+(\w+)\s*:\s*(\w+)\s*;", _direct(boundary)) == list(
        BOUNDARY_PORT_USAGES.items()
    )
    perform = braced_body(boundary, f"perform {FLOW_USAGE} : {FLOW}")
    assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*=\s*([\w.]+)\s*;", perform) == BOUNDARY_BINDINGS
    assert not re.search(rf"\bpart\s+\w+\s*:\s*{BOUNDARY}\b", code), "no second system usage"
    assert _doc(f"part def {BOUNDARY} :> EETimedVehicleNetworkSystem") == BOUNDARY_DOC


def test_the_views_concerns_grids_and_presentation_notes():
    code = _code()
    declared_views = re.findall(r"^\s*view\s+(\w+)\s*(?::\s*(?!>)[\w:]+)?\s*\{", code, re.M)
    assert sorted(declared_views) == sorted(PUBLISHED_VIEWS)
    assert len(declared_views) == 5

    for concern_name, (catalogue, holders) in CATALOGUE_CONCERNS.items():
        concern = braced_body(code, f"concern {concern_name} : {catalogue}")
        members = re.findall(r"\b(subject|stakeholder)\b", concern)
        assert members and members[0] == "subject"
        assert set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", concern)) == holders
        assert _doc(f"concern {concern_name} : {catalogue}") == CONCERN_DOCS[concern_name]
    assert set(re.findall(r"\bconcern\s+(\w+)\s*:", code)) == set(CATALOGUE_CONCERNS)

    # Matrix view
    matrix = braced_body(code, f"view {MATRIX_VIEW} : MVD::MatrixView")
    assert re.search(r"viewpoint\s+\w+\s*:\s*SystemRequirementTraceabilityViewpoint\s*\{", matrix)
    assert re.findall(r"\bframe\s+(\w+)\s*;", braced_body(matrix, "viewpoint")) == [CONCERN]
    rows = braced_body(matrix, "view :>> rowView")
    cols = braced_body(matrix, "view :>> columnView")
    cells = braced_body(matrix, "view :>> cellView")
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", rows) == [n for _, n, _ in _requirements()]
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", cols) == [f"{FLOW_USAGE}::{f}" for f in FUNCTIONS]
    assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", cells) == [f"{PACKAGE}::*"]
    assert "MatrixTraceabilityDirection::row2col" in cells
    assert not re.search(r"\bfilter\b", matrix)

    # Four non-matrix views
    for view_name, (view_type, render, viewpoint_def, exposes, frames) in VIEWS.items():
        header = f"view {view_name}" + (f" : {view_type}" if view_type else "")
        view = braced_body(code, header)
        assert re.search(rf"viewpoint\s+\w+\s*:\s*{viewpoint_def}\s*\{{", view), view_name
        assert re.findall(r"\bframe\s+(\w+)\s*;", braced_body(view, "viewpoint")) == frames, view_name
        assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", view) == exposes, view_name
        if render:
            assert re.findall(r"\brender\s+\w+\s*;", view) == [render]
        else:
            assert "render as" not in view

    # Exact settings & filters on every view
    for view_name, (settings, filters) in VIEW_SETTINGS.items():
        view_type = "MVD::MatrixView" if view_name == MATRIX_VIEW else VIEWS[view_name][0]
        view = braced_body(code, f"view {view_name}" + (f" : {view_type}" if view_type else ""))
        assert re.findall(r"(\w+)\s*=", view) == settings, view_name
        assert re.findall(r"\bfilter\b[^;]*;", view) == filters, view_name

    # Exact values for presentation-hiding attributes
    proc_view = braced_body(code, f"view {PROCESS_VIEW} : ActionFlowView")
    assert "attribute showAnnotationRows = false;" in proc_view
    assert "attribute maxCompartmentEntries = 0;" in proc_view
    iface_view = braced_body(code, f"view {INTERFACE_VIEW}")
    assert "attribute showAnnotationRows = false;" in iface_view

    # State table columns
    table = braced_body(code, f"view {TABLE_VIEW} : TVD::TableView")
    for label, feature in TABLE_COLUMNS:
        col = braced_body(table, f"view {label} :> columnViews")
        assert f"attribute :>> featureToRender = {feature}" in col

    # Process view links both Phase 1 concerns
    framing_text = _flat(FRAMING.read_text(encoding="utf-8"))
    assert framing_text.count("Answered by the system process of phase 6.") == 2
    for concern in PHASE_1_PROCESS_CONCERNS:
        assert f"private import DE4SDV_EENetworkTimingFraming::{concern};" in code

    from scripts.generate_view_index import KNOWN_PRESENTATION_NOTES
    from scripts.render_grid_csv import GRID_METADATA

    assert KNOWN_PRESENTATION_NOTES[TREE_VIEW] == TREE_VIEW_NOTE
    assert KNOWN_PRESENTATION_NOTES[PROCESS_VIEW] == PROCESS_VIEW_NOTE
    for key, expected in GRIDS.items():
        grid = GRID_METADATA[key]
        assert (grid.title, grid.description, grid.row_label, grid.column_label) == expected, key
        assert not MODE_WORD.search(grid.title) and not MODE_WORD.search(grid.description), key


def test_the_package_imports_one_by_one():
    imports = re.findall(r"(?m)^  private import ([\w:*]+);", _code())
    assert imports == [
        "DE4SDV_Stakeholders::*",
        "DE4SDV_TraceVocabulary::AllocatableFunction",
        "DE4SDV_EENetworkTimingFraming::EETimedVehicleNetworkSystem",
        "DE4SDV_EENetworkTimingFraming::eeCompetingLoadExchangeConcern",
        "DE4SDV_EENetworkTimingFraming::eeTimingClockBehaviorConcern",
        "DE4SDV_EENetworkTimingOperationalContext::CompetingBackgroundTraffic",
        "DE4SDV_EENetworkTimingOperationalContext::NonActuationTrafficDestination",
        "DE4SDV_EENetworkTimingOperationalContext::VehicleDomainBackgroundTrafficSource",
        f"DE4SDV_EENetworkTimingOperationalContext::{CONTEXT_USAGE}",
        "DE4SDV_EEArchitectureOperationalContext::DrivingCommandSource",
        "DE4SDV_DriverAssistanceOperationalContext::DrivingCommand",
        "DE4SDV_DriverAssistanceOperationalContext::SCORECommandAndWarningPath",
        "DE4SDV_OperationalContext::SubjectVehicle",
        "DE4SDV_DriverAssistanceFunctionalArchitecture::DrivingCommandOutput",
        "DE4SDV_EENetworkTimingNeedsRequirements::*",
        "ScalarValues::Natural",
        "SAF_Viewpoints::*",
        "StandardViewDefinitions::*",
        "SysideViews::**",
        "Views::*",
    ]
    assert len(re.findall(r"\bimport\b", _code())) == len(imports)


def test_lexical_hygiene_header_and_skeleton():
    assert _header_paragraphs() == HEADER_PARAGRAPHS
    assert not MODE_WORD.search(_raw()), "no mode word anywhere in model"
    docs = _docs()
    assert len(docs) >= 45
    for text in docs:
        assert not ROUTE_AND_TECHNOLOGY.search(text), (ROUTE_AND_TECHNOLOGY.search(text), text[:80])
        assert not NETWORK_NAMES.search(text), (NETWORK_NAMES.search(text), text[:80])
        assert not MODE_WORD.search(text), (MODE_WORD.search(text), text[:80])
        assert not PAST_BEHAVIOR.search(text), (PAST_BEHAVIOR.search(text), text[:80])
        assert not CLAUSE_NUMBER.search(text), (CLAUSE_NUMBER.search(text), text[:80])
        assert not APPROVAL.search(text), (APPROVAL.search(text), text[:80])
        assert not DATED.search(text), (DATED.search(text), text[:80])
        assert not GENERIC_REVIEWERS.search(text), (GENERIC_REVIEWERS.search(text), text[:80])

    expected = SKELETON.splitlines()
    actual = _skeleton()
    assert len(expected) >= 260
    assert not re.search(r"[^\x00-\x7f]", _code()), "code must be ASCII"
    for number, (line, pinned) in enumerate(zip_longest(actual, expected), 1):
        assert line == pinned, f"skeleton line {number}: {line!r}, pinned {pinned!r}"


def test_the_package_declares_no_name_that_another_model_package_declares():
    kinds = (
        r"(?:part def|item def|action def|state def|port def|part|item|action|state|port|"
        r"concern|view|dependency|allocation|comment)"
    )
    raw_code = re.sub(r"/\*.*?\*/|//[^\n]*", "", _raw().split(f"package {PACKAGE}", 1)[1], flags=re.S)
    declared = set(re.findall(rf"(?m)^  {kinds}\s+(\w+)", _raw()))
    assert len(declared) >= 60
    assert all(name.startswith(("ee", "EE")) for name in declared), sorted(
        name for name in declared if not name.startswith(("ee", "EE"))
    )
    anywhere = re.compile(rf"\b(?:{kinds}|viewpoint)\s+(?:<'[^']*'>\s*)?(\w+)")
    here = set(anywhere.findall(raw_code))
    assert NESTED_NAMES <= here
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            other = strip_comments(path.read_text(encoding="utf-8"))
            for name in anywhere.findall(other):
                if name in declared | NESTED_NAMES:
                    taken.setdefault(name, []).append(path.name)
            for name in re.findall(rf"(?m)^  {kinds}\s+(\w+)", other):
                if name in here:
                    taken.setdefault(name, []).append(f"{path.name} (top level)")
    assert not taken, f"declared in another package too: {taken}"


def test_the_guide_states_phase_6_and_moves_next_obligation_to_phase_7():
    guide = _guide()
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert (
        guide.index("## Requirements (Phase 5)")
        < guide.index(GUIDE_HEADING)
        < guide.index("## What the framing already records as open")
    )
    frame_sec = " ".join(_guide_section(guide, "## Authoritative frame").split())
    assert GUIDE_FRAME_BULLET in frame_sec

    raw_section = _guide_section(guide, GUIDE_HEADING)
    blocks = [" ".join(block.split()) for block in re.split(r"\n\s*\n", raw_section.strip())]
    assert blocks == GUIDE_PARAGRAPHS
    assert not ROUTE_AND_TECHNOLOGY.search(raw_section) and not NETWORK_NAMES.search(raw_section)
    assert not PAST_BEHAVIOR.search(raw_section) and not CLAUSE_NUMBER.search(raw_section)
    assert not MODE_WORD.search(raw_section) and not APPROVAL.search(raw_section)
    assert not DATED.search(raw_section) and not GENERIC_REVIEWERS.search(raw_section)

    flat = " ".join(guide.split())
    assert GUIDE_STATUS_NEW in flat and GUIDE_STATUS_OLD not in flat
    assert GUIDE_NEXT_NEW in flat and GUIDE_NEXT_OLD not in flat

    check_sec = " ".join(_guide_section(guide, "## Check the framing change").split())
    assert "tests/test_ee_network_timing_functional_architecture.py" in check_sec

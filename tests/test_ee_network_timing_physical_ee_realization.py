"""Content and structural pins for the E/E vehicle-network timing physical E/E realization (Phase 8, PR 1).

INC-EE-002 Phase 8 realizes the timed zonal vehicle network in two packages (owner decisions of 2026-12-05):
this first package is the E/E realization (DE4SDV_EENetworkTimingPhysicalEERealization), declaring the four
compute nodes, four links, two downstream context sinks, seven wire items, 25 connections, ten untyped
logical-to-physical allocations, 21 signal mappings, three requirement/baseline dependencies, four framing
comments, two Phase 8 E/E gaps and three Physical-domain review views.

It places no software, execution runtime layer, local HAL or SoftwareToNodeAssignment (those belong to the
second Phase 8 package, DE4SDV_EENetworkTimingPhysicalSoftwareRealization) and models no System 2 bench part.
These tests read SysML text; semantic validation belongs to licensed Syside and Method Check.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import check_naming  # noqa: E402
from test_ee_network_timing_framing import APPROVAL, DATED, PAST_BEHAVIOR  # noqa: E402
from test_ee_network_timing_functional_architecture import CLAUSE_NUMBER  # noqa: E402

EE = ROOT / "textual-notation-of-model/packages/features/ee"
MODEL = EE / "ee_network_timing_physical_ee_realization.sysml"
LOGICAL = EE / "ee_network_timing_logical_architecture.sysml"
FRAMING = EE / "ee_network_timing_framing.sysml"
NEEDS = EE / "ee_network_timing_needs_requirements.sysml"
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")

PACKAGE = "DE4SDV_EENetworkTimingPhysicalEERealization"
LOGICAL_PACKAGE = "DE4SDV_EENetworkTimingLogicalArchitecture"
LOGICAL_SYSTEM = "EETimedVehicleNetworkLogicalSystem"
SYSTEM = "EETimedVehicleNetworkPhysicalSystem"
SYSTEM_USAGE = "eeTimedVehicleNetworkPhysicalSystem"
CENTRAL = "EETimedCentralComputer"

#: The four realizing elements carrying the five logical elements of Phase 7, in file order.
ELEMENT_DEFINITIONS = [
    "EETimedCentralComputerNetworkSide",
    "EETimedActuationZoneController",
    "EETimedOtherZoneController",
    "EETimedActuationECU",
]

#: Every part definition -> its declared specialization (None when plain), in file order.
BASES = {
    "EETimedCentralComputerNetworkSide": None,
    "EETimedActuationZoneController": "ComputeNode",
    "EETimedOtherZoneController": "ComputeNode",
    "EETimedActuationECU": "ComputeNode",
    "EETimedCentralComputer": "ComputeNode",
    "EETimedEthernetBackbone": None,
    "EETimedActuationZoneCANFDBus": None,
    "EETimedOtherZoneCANFDBus": None,
    "EETimedDirectCANFDLink": None,
    "EETimedActuatedVehicle": None,
    "EETimedNonActuationDestinationContext": None,
    "EETimedVehicleNetworkPhysicalSystem": None,
}

#: The four vehicle compute nodes specializing ComputeNode (links never specialize ComputeNode).
NODES = [
    "EETimedActuationZoneController",
    "EETimedOtherZoneController",
    "EETimedActuationECU",
    "EETimedCentralComputer",
]
TYPING_NONCLAIM = (
    "Its typing as a vehicle compute node of the execution environments claims no board, "
    "no operating system and no qualification."
)
LINKS = [
    "EETimedEthernetBackbone",
    "EETimedActuationZoneCANFDBus",
    "EETimedOtherZoneCANFDBus",
    "EETimedDirectCANFDLink",
]

#: Item definitions -> (parent or None, owned attributes (name, type)), in file order.
ITEMS = {
    "EETimedCommandFrame": (
        "EETimedDrivingCommandInput",
        [
            ("eeTimedSteeringAngleSignal", "Vehicle_ADAS_Driving_Command_SteeringAngle"),
            ("eeTimedAccelerationSignal", "Vehicle_ADAS_Driving_Command_Acceleration"),
        ],
    ),
    "EETimedCommandPacket": (None, []),
    "EETimedBackgroundEthernetFrame": ("CompetingBackgroundTraffic", []),
    "EETimedEthernetClockSyncPacket": (None, []),
    "EETimedCanClockSyncFrame": (None, []),
    "EETimedNodeIdentityFrame": ("EETimedElementIdentityReport", []),
    "EETimedNodeIdentityPacket": (None, []),
}
PACKET_ITEMS = {
    "EETimedCommandPacket": ("eeTimedCarriedFrame", "EETimedCommandFrame"),
    "EETimedNodeIdentityPacket": ("eeTimedCarriedIdentityFrame", "EETimedNodeIdentityFrame"),
}

#: Directed port definitions -> (direction, item name, item type); ATTACHMENT carries no item.
PORT_ITEMS = {
    "EETimedBoundaryCommandIn": ("in", "eeTimedDrivingCommand", "DrivingCommandEventPayload"),
    "EETimedBoundaryCompetingTrafficIn": ("in", "eeTimedCompetingTraffic", "EETimedBackgroundEthernetFrame"),
    "EETimedCommandPacketOut": ("out", "eeTimedCommandPacket", "EETimedCommandPacket"),
    "EETimedCommandPacketIn": ("in", "eeTimedCommandPacket", "EETimedCommandPacket"),
    "EETimedCommandFrameOut": ("out", "eeTimedCommandFrame", "EETimedCommandFrame"),
    "EETimedCommandFrameIn": ("in", "eeTimedCommandFrame", "EETimedCommandFrame"),
    "EETimedBackgroundFrameOut": ("out", "eeTimedBackgroundFrame", "EETimedBackgroundEthernetFrame"),
    "EETimedBackgroundFrameIn": ("in", "eeTimedBackgroundFrame", "EETimedBackgroundEthernetFrame"),
    "EETimedEthernetClockSyncOut": ("out", "eeTimedEthernetClockSync", "EETimedEthernetClockSyncPacket"),
    "EETimedEthernetClockSyncIn": ("in", "eeTimedEthernetClockSync", "EETimedEthernetClockSyncPacket"),
    "EETimedCanClockSyncOut": ("out", "eeTimedCanClockSync", "EETimedCanClockSyncFrame"),
    "EETimedCanClockSyncIn": ("in", "eeTimedCanClockSync", "EETimedCanClockSyncFrame"),
    "EETimedNodeIdentityPacketOut": ("out", "eeTimedNodeIdentityPacket", "EETimedNodeIdentityPacket"),
    "EETimedNodeIdentityPacketIn": ("in", "eeTimedNodeIdentityPacket", "EETimedNodeIdentityPacket"),
    "EETimedNodeIdentityFrameOut": ("out", "eeTimedNodeIdentityFrame", "EETimedNodeIdentityFrame"),
    "EETimedNodeIdentityFrameIn": ("in", "eeTimedNodeIdentityFrame", "EETimedNodeIdentityFrame"),
    "EETimedAppliedCommandOut": ("out", "eeTimedAppliedCommand", "EETimedActuationOutput"),
    "EETimedAppliedCommandIn": ("in", "eeTimedAppliedCommand", "EETimedActuationOutput"),
}
ATTACHMENT = "EETimedNetworkAttachment"

#: Each part definition with ports -> its declared ports (name, port def) in order.
PORTS = {
    "EETimedCentralComputerNetworkSide": [
        ("eeTimedDrivingCommandIn", "EETimedBoundaryCommandIn"),
        ("eeTimedCompetingBoundaryIn", "EETimedBoundaryCompetingTrafficIn"),
        ("eeTimedBackbonePacketOut", "EETimedCommandPacketOut"),
        ("eeTimedBackboneBackgroundOut", "EETimedBackgroundFrameOut"),
        ("eeTimedBackboneClockSyncOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedDirectLinkFrameOut", "EETimedCommandFrameOut"),
        ("eeTimedDirectLinkClockSyncOut", "EETimedCanClockSyncOut"),
        ("eeTimedBackboneIdentityIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedDirectLinkIdentityIn", "EETimedNodeIdentityFrameIn"),
    ],
    "EETimedActuationZoneController": [
        ("eeTimedPacketIn", "EETimedCommandPacketIn"),
        ("eeTimedClockSyncIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedFrameOut", "EETimedCommandFrameOut"),
        ("eeTimedCanClockSyncOut", "EETimedCanClockSyncOut"),
        ("eeTimedZoneBusIdentityIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedBackboneIdentityOut", "EETimedNodeIdentityPacketOut"),
    ],
    "EETimedOtherZoneController": [
        ("eeTimedBackgroundIn", "EETimedBackgroundFrameIn"),
        ("eeTimedClockSyncIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedBackgroundOut", "EETimedBackgroundFrameOut"),
        ("eeTimedBackboneIdentityOut", "EETimedNodeIdentityPacketOut"),
        ("eeTimedZoneBusAttachment", "EETimedNetworkAttachment"),
    ],
    "EETimedActuationECU": [
        ("eeTimedZoneBusFrameIn", "EETimedCommandFrameIn"),
        ("eeTimedDirectLinkFrameIn", "EETimedCommandFrameIn"),
        ("eeTimedZoneBusClockSyncIn", "EETimedCanClockSyncIn"),
        ("eeTimedDirectLinkClockSyncIn", "EETimedCanClockSyncIn"),
        ("eeTimedAppliedCommandOut", "EETimedAppliedCommandOut"),
        ("eeTimedZoneBusIdentityOut", "EETimedNodeIdentityFrameOut"),
        ("eeTimedDirectLinkIdentityOut", "EETimedNodeIdentityFrameOut"),
    ],
    "EETimedCentralComputer": [
        ("eeTimedBackbonePacketOut", "EETimedCommandPacketOut"),
        ("eeTimedBackboneBackgroundOut", "EETimedBackgroundFrameOut"),
        ("eeTimedBackboneClockSyncOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedDirectLinkFrameOut", "EETimedCommandFrameOut"),
        ("eeTimedDirectLinkClockSyncOut", "EETimedCanClockSyncOut"),
        ("eeTimedBackboneIdentityIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedDirectLinkIdentityIn", "EETimedNodeIdentityFrameIn"),
    ],
    "EETimedEthernetBackbone": [
        ("eeTimedPacketIn", "EETimedCommandPacketIn"),
        ("eeTimedPacketOut", "EETimedCommandPacketOut"),
        ("eeTimedBackgroundIn", "EETimedBackgroundFrameIn"),
        ("eeTimedBackgroundOut", "EETimedBackgroundFrameOut"),
        ("eeTimedClockSyncIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedActuationZoneClockSyncOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedOtherZoneClockSyncOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedActuationZoneIdentityIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedOtherZoneIdentityIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedIdentityPacketOut", "EETimedNodeIdentityPacketOut"),
    ],
    "EETimedActuationZoneCANFDBus": [
        ("eeTimedFrameIn", "EETimedCommandFrameIn"),
        ("eeTimedFrameOut", "EETimedCommandFrameOut"),
        ("eeTimedClockSyncIn", "EETimedCanClockSyncIn"),
        ("eeTimedClockSyncOut", "EETimedCanClockSyncOut"),
        ("eeTimedIdentityFrameIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedIdentityFrameOut", "EETimedNodeIdentityFrameOut"),
    ],
    "EETimedOtherZoneCANFDBus": [
        ("eeTimedZoneControllerAttachment", "EETimedNetworkAttachment"),
    ],
    "EETimedDirectCANFDLink": [
        ("eeTimedFrameIn", "EETimedCommandFrameIn"),
        ("eeTimedFrameOut", "EETimedCommandFrameOut"),
        ("eeTimedClockSyncIn", "EETimedCanClockSyncIn"),
        ("eeTimedClockSyncOut", "EETimedCanClockSyncOut"),
        ("eeTimedIdentityFrameIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedIdentityFrameOut", "EETimedNodeIdentityFrameOut"),
    ],
    "EETimedActuatedVehicle": [
        ("eeTimedAppliedCommandIn", "EETimedAppliedCommandIn"),
    ],
    "EETimedNonActuationDestinationContext": [
        ("eeTimedBackgroundIn", "EETimedBackgroundFrameIn"),
    ],
}

PARTS = {
    "EETimedCentralComputer": [
        ("part", "eeTimedNetworkSide", "EETimedCentralComputerNetworkSide"),
    ],
    "EETimedVehicleNetworkPhysicalSystem": [
        ("part", "eeTimedCentralComputer", "EETimedCentralComputer"),
        ("part", "eeTimedEthernetBackbone", "EETimedEthernetBackbone"),
        ("part", "eeTimedActuationZoneController", "EETimedActuationZoneController"),
        ("part", "eeTimedOtherZoneController", "EETimedOtherZoneController"),
        ("part", "eeTimedActuationZoneCANFDBus", "EETimedActuationZoneCANFDBus"),
        ("part", "eeTimedOtherZoneCANFDBus", "EETimedOtherZoneCANFDBus"),
        ("part", "eeTimedDirectCANFDLink", "EETimedDirectCANFDLink"),
        ("part", "eeTimedActuationECU", "EETimedActuationECU"),
        ("ref part", "eeTimedActuatedVehicle", "EETimedActuatedVehicle"),
        ("ref part", "eeTimedNonActuationDestination", "EETimedNonActuationDestinationContext"),
    ],
}

BINDS = {
    "EETimedCentralComputer": [
        ("eeTimedBackbonePacketOut", "eeTimedNetworkSide.eeTimedBackbonePacketOut"),
        ("eeTimedBackboneBackgroundOut", "eeTimedNetworkSide.eeTimedBackboneBackgroundOut"),
        ("eeTimedBackboneClockSyncOut", "eeTimedNetworkSide.eeTimedBackboneClockSyncOut"),
        ("eeTimedDirectLinkFrameOut", "eeTimedNetworkSide.eeTimedDirectLinkFrameOut"),
        ("eeTimedDirectLinkClockSyncOut", "eeTimedNetworkSide.eeTimedDirectLinkClockSyncOut"),
        ("eeTimedBackboneIdentityIn", "eeTimedNetworkSide.eeTimedBackboneIdentityIn"),
        ("eeTimedDirectLinkIdentityIn", "eeTimedNetworkSide.eeTimedDirectLinkIdentityIn"),
    ],
    "EETimedVehicleNetworkPhysicalSystem": [],
}

CONNECTIONS = [
    # Zone-controller driving-command route (4).
    (
        "eeTimedBackbonePacketFromCentralComputer",
        "eeTimedCentralComputer.eeTimedBackbonePacketOut",
        "eeTimedEthernetBackbone.eeTimedPacketIn",
    ),
    (
        "eeTimedBackbonePacketToActuationZone",
        "eeTimedEthernetBackbone.eeTimedPacketOut",
        "eeTimedActuationZoneController.eeTimedPacketIn",
    ),
    (
        "eeTimedZoneBusFrameFromZoneController",
        "eeTimedActuationZoneController.eeTimedFrameOut",
        "eeTimedActuationZoneCANFDBus.eeTimedFrameIn",
    ),
    (
        "eeTimedZoneBusFrameToActuationECU",
        "eeTimedActuationZoneCANFDBus.eeTimedFrameOut",
        "eeTimedActuationECU.eeTimedZoneBusFrameIn",
    ),
    # Direct driving-command route (2).
    (
        "eeTimedDirectLinkFrameFromCentralComputer",
        "eeTimedCentralComputer.eeTimedDirectLinkFrameOut",
        "eeTimedDirectCANFDLink.eeTimedFrameIn",
    ),
    (
        "eeTimedDirectLinkFrameToActuationECU",
        "eeTimedDirectCANFDLink.eeTimedFrameOut",
        "eeTimedActuationECU.eeTimedDirectLinkFrameIn",
    ),
    # Competing background traffic path (3).
    (
        "eeTimedBackboneBackgroundFromCentralComputer",
        "eeTimedCentralComputer.eeTimedBackboneBackgroundOut",
        "eeTimedEthernetBackbone.eeTimedBackgroundIn",
    ),
    (
        "eeTimedBackboneBackgroundToOtherZone",
        "eeTimedEthernetBackbone.eeTimedBackgroundOut",
        "eeTimedOtherZoneController.eeTimedBackgroundIn",
    ),
    (
        "eeTimedBackgroundToNonActuationDestination",
        "eeTimedOtherZoneController.eeTimedBackgroundOut",
        "eeTimedNonActuationDestination.eeTimedBackgroundIn",
    ),
    # Node clock synchronization across all four compute nodes (7).
    (
        "eeTimedBackboneClockSyncFromCentralComputer",
        "eeTimedCentralComputer.eeTimedBackboneClockSyncOut",
        "eeTimedEthernetBackbone.eeTimedClockSyncIn",
    ),
    (
        "eeTimedBackboneClockSyncToActuationZone",
        "eeTimedEthernetBackbone.eeTimedActuationZoneClockSyncOut",
        "eeTimedActuationZoneController.eeTimedClockSyncIn",
    ),
    (
        "eeTimedBackboneClockSyncToOtherZone",
        "eeTimedEthernetBackbone.eeTimedOtherZoneClockSyncOut",
        "eeTimedOtherZoneController.eeTimedClockSyncIn",
    ),
    (
        "eeTimedZoneBusClockSyncFromZoneController",
        "eeTimedActuationZoneController.eeTimedCanClockSyncOut",
        "eeTimedActuationZoneCANFDBus.eeTimedClockSyncIn",
    ),
    (
        "eeTimedZoneBusClockSyncToActuationECU",
        "eeTimedActuationZoneCANFDBus.eeTimedClockSyncOut",
        "eeTimedActuationECU.eeTimedZoneBusClockSyncIn",
    ),
    (
        "eeTimedDirectLinkClockSyncFromCentralComputer",
        "eeTimedCentralComputer.eeTimedDirectLinkClockSyncOut",
        "eeTimedDirectCANFDLink.eeTimedClockSyncIn",
    ),
    (
        "eeTimedDirectLinkClockSyncToActuationECU",
        "eeTimedDirectCANFDLink.eeTimedClockSyncOut",
        "eeTimedActuationECU.eeTimedDirectLinkClockSyncIn",
    ),
    # Startup identity readback before the first driving command (REQ-EE-023) (7).
    (
        "eeTimedZoneBusIdentityFromActuationECU",
        "eeTimedActuationECU.eeTimedZoneBusIdentityOut",
        "eeTimedActuationZoneCANFDBus.eeTimedIdentityFrameIn",
    ),
    (
        "eeTimedZoneBusIdentityToZoneController",
        "eeTimedActuationZoneCANFDBus.eeTimedIdentityFrameOut",
        "eeTimedActuationZoneController.eeTimedZoneBusIdentityIn",
    ),
    (
        "eeTimedBackboneIdentityFromActuationZone",
        "eeTimedActuationZoneController.eeTimedBackboneIdentityOut",
        "eeTimedEthernetBackbone.eeTimedActuationZoneIdentityIn",
    ),
    (
        "eeTimedBackboneIdentityFromOtherZone",
        "eeTimedOtherZoneController.eeTimedBackboneIdentityOut",
        "eeTimedEthernetBackbone.eeTimedOtherZoneIdentityIn",
    ),
    (
        "eeTimedBackboneIdentityToCentralComputer",
        "eeTimedEthernetBackbone.eeTimedIdentityPacketOut",
        "eeTimedCentralComputer.eeTimedBackboneIdentityIn",
    ),
    (
        "eeTimedDirectLinkIdentityFromActuationECU",
        "eeTimedActuationECU.eeTimedDirectLinkIdentityOut",
        "eeTimedDirectCANFDLink.eeTimedIdentityFrameIn",
    ),
    (
        "eeTimedDirectLinkIdentityToCentralComputer",
        "eeTimedDirectCANFDLink.eeTimedIdentityFrameOut",
        "eeTimedCentralComputer.eeTimedDirectLinkIdentityIn",
    ),
    # Applied actuation command to the vehicle (1).
    (
        "eeTimedAppliedCommandToVehicle",
        "eeTimedActuationECU.eeTimedAppliedCommandOut",
        "eeTimedActuatedVehicle.eeTimedAppliedCommandIn",
    ),
    # Other zone CAN FD bus attachment carrying no item (1).
    (
        "eeTimedOtherZoneBusOnZoneController",
        "eeTimedOtherZoneController.eeTimedZoneBusAttachment",
        "eeTimedOtherZoneCANFDBus.eeTimedZoneControllerAttachment",
    ),
]

#: Untyped logical-to-physical allocations (name, logical part, physical target under SYSTEM_USAGE).
ALLOCATIONS = [
    ("eeTimedRecorderToNetworkSide", "eeTimedIdentityRecorder", "eeTimedCentralComputer::eeTimedNetworkSide"),
    ("eeTimedCommandCarrierToNetworkSide", "eeTimedCommandCarrier", "eeTimedCentralComputer::eeTimedNetworkSide"),
    ("eeTimedCommandCarrierToActuationZone", "eeTimedCommandCarrier", "eeTimedActuationZoneController"),
    ("eeTimedBackgroundCarrierToNetworkSide", "eeTimedBackgroundCarrier", "eeTimedCentralComputer::eeTimedNetworkSide"),
    ("eeTimedBackgroundCarrierToOtherZone", "eeTimedBackgroundCarrier", "eeTimedOtherZoneController"),
    ("eeTimedClockSyncToNetworkSide", "eeTimedClockSynchronizer", "eeTimedCentralComputer::eeTimedNetworkSide"),
    ("eeTimedClockSyncToActuationZone", "eeTimedClockSynchronizer", "eeTimedActuationZoneController"),
    ("eeTimedClockSyncToOtherZone", "eeTimedClockSynchronizer", "eeTimedOtherZoneController"),
    ("eeTimedClockSyncToActuationECU", "eeTimedClockSynchronizer", "eeTimedActuationECU"),
    ("eeTimedActuationEndToActuationECU", "eeTimedActuationEnd", "eeTimedActuationECU"),
]

#: Signal mappings (alloc name, short name, record name, logical part, target under SYSTEM_USAGE).
MAPPINGS = [
    (
        "eeTimedScoreCommandMapping",
        "MAP-EE-TIMED-SCORE-COMMAND",
        "eeTimedScoreCommandMappingRecord",
        "eeTimedCommandCarrier",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedDrivingCommandIn",
    ),
    (
        "eeTimedZoneRoutePacketMapping",
        "MAP-EE-TIMED-ZONE-ROUTE-PACKET",
        "eeTimedZoneRoutePacketMappingRecord",
        "eeTimedCommandCarrier",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedBackbonePacketOut",
    ),
    (
        "eeTimedDirectLinkFrameMapping",
        "MAP-EE-TIMED-DIRECT-LINK-FRAME",
        "eeTimedDirectLinkFrameMappingRecord",
        "eeTimedCommandCarrier",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedDirectLinkFrameOut",
    ),
    (
        "eeTimedZoneBusFrameMapping",
        "MAP-EE-TIMED-ZONE-BUS-FRAME",
        "eeTimedZoneBusFrameMappingRecord",
        "eeTimedCommandCarrier",
        "eeTimedActuationZoneController.eeTimedFrameOut",
    ),
    (
        "eeTimedActuationZoneIdentityPacketMapping",
        "MAP-EE-TIMED-ACTUATION-ZONE-IDENTITY",
        "eeTimedActuationZoneIdentityPacketMappingRecord",
        "eeTimedCommandCarrier",
        "eeTimedActuationZoneController.eeTimedBackboneIdentityOut",
    ),
    (
        "eeTimedCompetingTrafficBoundaryMapping",
        "MAP-EE-TIMED-COMPETING-BOUNDARY",
        "eeTimedCompetingTrafficBoundaryMappingRecord",
        "eeTimedBackgroundCarrier",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedCompetingBoundaryIn",
    ),
    (
        "eeTimedBackboneBackgroundMapping",
        "MAP-EE-TIMED-BACKBONE-BACKGROUND",
        "eeTimedBackboneBackgroundMappingRecord",
        "eeTimedBackgroundCarrier",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedBackboneBackgroundOut",
    ),
    (
        "eeTimedOtherZoneBackgroundOutMapping",
        "MAP-EE-TIMED-NON-ACTUATION-OUT",
        "eeTimedOtherZoneBackgroundOutMappingRecord",
        "eeTimedBackgroundCarrier",
        "eeTimedOtherZoneController.eeTimedBackgroundOut",
    ),
    (
        "eeTimedOtherZoneIdentityPacketMapping",
        "MAP-EE-TIMED-OTHER-ZONE-IDENTITY",
        "eeTimedOtherZoneIdentityPacketMappingRecord",
        "eeTimedBackgroundCarrier",
        "eeTimedOtherZoneController.eeTimedBackboneIdentityOut",
    ),
    (
        "eeTimedBackboneClockSyncMasterMapping",
        "MAP-EE-TIMED-GPTP-MASTER",
        "eeTimedBackboneClockSyncMasterMappingRecord",
        "eeTimedClockSynchronizer",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedBackboneClockSyncOut",
    ),
    (
        "eeTimedDirectCanClockSyncMasterMapping",
        "MAP-EE-TIMED-DIRECT-CANTSYN",
        "eeTimedDirectCanClockSyncMasterMappingRecord",
        "eeTimedClockSynchronizer",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedDirectLinkClockSyncOut",
    ),
    (
        "eeTimedActuationZoneClockSyncFollowerMapping",
        "MAP-EE-TIMED-ACTUATION-ZONE-GPTP",
        "eeTimedActuationZoneClockSyncFollowerMappingRecord",
        "eeTimedClockSynchronizer",
        "eeTimedActuationZoneController.eeTimedClockSyncIn",
    ),
    (
        "eeTimedZoneBusCanClockSyncMasterMapping",
        "MAP-EE-TIMED-ZONE-CANTSYN",
        "eeTimedZoneBusCanClockSyncMasterMappingRecord",
        "eeTimedClockSynchronizer",
        "eeTimedActuationZoneController.eeTimedCanClockSyncOut",
    ),
    (
        "eeTimedOtherZoneClockSyncFollowerMapping",
        "MAP-EE-TIMED-OTHER-ZONE-GPTP",
        "eeTimedOtherZoneClockSyncFollowerMappingRecord",
        "eeTimedClockSynchronizer",
        "eeTimedOtherZoneController.eeTimedClockSyncIn",
    ),
    (
        "eeTimedActuationECUClockSyncFollowerMapping",
        "MAP-EE-TIMED-ACTUATION-CANTSYN",
        "eeTimedActuationECUClockSyncFollowerMappingRecord",
        "eeTimedClockSynchronizer",
        "eeTimedActuationECU",
    ),
    (
        "eeTimedActuationFrameMapping",
        "MAP-EE-TIMED-ACTUATION-FRAME",
        "eeTimedActuationFrameMappingRecord",
        "eeTimedActuationEnd",
        "eeTimedActuationECU",
    ),
    (
        "eeTimedAppliedCommandMapping",
        "MAP-EE-TIMED-APPLIED-COMMAND",
        "eeTimedAppliedCommandMappingRecord",
        "eeTimedActuationEnd",
        "eeTimedActuationECU.eeTimedAppliedCommandOut",
    ),
    (
        "eeTimedActuationIdentityFrameMapping",
        "MAP-EE-TIMED-ACTUATION-IDENTITY",
        "eeTimedActuationIdentityFrameMappingRecord",
        "eeTimedActuationEnd",
        "eeTimedActuationECU",
    ),
    (
        "eeTimedIdentityRecordMapping",
        "MAP-EE-TIMED-IDENTITY-RECORD",
        "eeTimedIdentityRecordMappingRecord",
        "eeTimedIdentityRecorder",
        "eeTimedCentralComputer.eeTimedNetworkSide",
    ),
    (
        "eeTimedRecorderBackboneIdentityMapping",
        "MAP-EE-TIMED-RECORDER-BACKBONE-IDENTITY",
        "eeTimedRecorderBackboneIdentityMappingRecord",
        "eeTimedIdentityRecorder",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedBackboneIdentityIn",
    ),
    (
        "eeTimedRecorderDirectIdentityMapping",
        "MAP-EE-TIMED-RECORDER-DIRECT-IDENTITY",
        "eeTimedRecorderDirectIdentityMappingRecord",
        "eeTimedIdentityRecorder",
        "eeTimedCentralComputer.eeTimedNetworkSide.eeTimedDirectLinkIdentityIn",
    ),
]

RECORD_ATTRIBUTES = (
    "semanticSource",
    "softwareContractArtifact",
    "softwareContractMessage",
    "softwareContractField",
    "dataTypeAndUnit",
    "timingQualityAndState",
    "transformationRule",
    "disposition",
    "owner",
    "nextAction",
    "evidenceOrGap",
)

DEPENDENCIES = [
    ("eeTimedPhysicalSystemCarriesTopologyAndTimingElements", "reqTimedTopologyExtendsZonalRoutes"),
    ("eeTimedPhysicalSystemCarriesPathIsolation", "reqIsolateActiveRouteAndBackgroundPath"),
    ("eeTimedPhysicalSystemBuildsOnINC001Baseline", "asmEETimingBuildsOnINC001Baseline"),
]

COMMENTS = {
    "eeTimedPhase8ShapingMechanismChosen": ["gapEETimingShapingMechanismOpen"],
    "eeTimedPhase8ClockSyncChosen": ["gapEETimingClockSyncModelOpen"],
    "eeTimedPhase8TestbedQuestionsRefined": [
        "gapEETimingHostJitterAndPreemptRt",
        "gapEETimingTestbedOrchestrationOpen",
    ],
    "eeTimedPhase8StartupIdentityScopeKept": [
        "eeTimingDiagnosticsOtaOutOfScope",
        "eeTimingSensorFeedbackOutOfScope",
    ],
}

GAPS = [
    "gapEETimedConfigurationNamedByRole",
    "gapEETimedNodeSoftwareOpen",
]

STRUCTURE_VIEW = "eeNetworkTimingPhysicalStructureView"
MATRIX_VIEW = "eeNetworkTimingPhysicalLogicalMappingView"
PATH_VIEW = "eeNetworkTimingTrafficShapingExchangeView"

FRAMING_CONCERNS = {
    "eeTimedTopologyStructureConcern": "PhysicalStructureConcern",
    "eeClockSyncAllocationConcern": "PhysicalLogicalMappingConcern",
    "eeTrafficShapingPathConcern": "PhysicalInternalExchangeConcern",
}

VIEWS = {
    STRUCTURE_VIEW: (
        None,
        "render asTreeDiagram;",
        [
            SYSTEM_USAGE,
            f"{SYSTEM_USAGE}::eeTimedCentralComputer",
            f"{SYSTEM_USAGE}::eeTimedCentralComputer::eeTimedNetworkSide",
            f"{SYSTEM_USAGE}::eeTimedEthernetBackbone",
            f"{SYSTEM_USAGE}::eeTimedActuationZoneController",
            f"{SYSTEM_USAGE}::eeTimedOtherZoneController",
            f"{SYSTEM_USAGE}::eeTimedActuationZoneCANFDBus",
            f"{SYSTEM_USAGE}::eeTimedOtherZoneCANFDBus",
            f"{SYSTEM_USAGE}::eeTimedDirectCANFDLink",
            f"{SYSTEM_USAGE}::eeTimedActuationECU",
            f"{SYSTEM_USAGE}::eeTimedActuatedVehicle",
            f"{SYSTEM_USAGE}::eeTimedNonActuationDestination",
        ],
        "PhysicalStructureDefinitionViewpoint",
        ["eeTimedTopologyStructureConcern"],
    ),
    MATRIX_VIEW: (
        "MVD::MatrixView",
        None,
        [
            f"{LOGICAL_SYSTEM}::eeTimedIdentityRecorder",
            f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
            f"{LOGICAL_SYSTEM}::eeTimedCommandCarrier",
            f"{LOGICAL_SYSTEM}::eeTimedBackgroundCarrier",
            f"{LOGICAL_SYSTEM}::eeTimedActuationEnd",
            f"{SYSTEM_USAGE}::eeTimedCentralComputer::eeTimedNetworkSide",
            f"{SYSTEM_USAGE}::eeTimedActuationZoneController",
            f"{SYSTEM_USAGE}::eeTimedOtherZoneController",
            f"{SYSTEM_USAGE}::eeTimedActuationECU",
            f"{PACKAGE}::*",
        ],
        "PhysicalLogicalMappingViewpoint",
        ["eeClockSyncAllocationConcern"],
    ),
    PATH_VIEW: (
        None,
        "render asInterconnectionDiagram;",
        [
            SYSTEM_USAGE,
            f"{SYSTEM_USAGE}::eeTimedCentralComputer",
            *[f"{SYSTEM_USAGE}::eeTimedCentralComputer::{p}" for p, _ in PORTS["EETimedCentralComputer"]],
            f"{SYSTEM_USAGE}::eeTimedCentralComputer::eeTimedNetworkSide",
            *[
                f"{SYSTEM_USAGE}::eeTimedCentralComputer::eeTimedNetworkSide::{p}"
                for p, _ in PORTS["EETimedCentralComputerNetworkSide"]
            ],
            f"{SYSTEM_USAGE}::eeTimedEthernetBackbone",
            *[f"{SYSTEM_USAGE}::eeTimedEthernetBackbone::{p}" for p, _ in PORTS["EETimedEthernetBackbone"]],
            f"{SYSTEM_USAGE}::eeTimedActuationZoneController",
            *[
                f"{SYSTEM_USAGE}::eeTimedActuationZoneController::{p}"
                for p, _ in PORTS["EETimedActuationZoneController"]
            ],
            f"{SYSTEM_USAGE}::eeTimedOtherZoneController",
            *[f"{SYSTEM_USAGE}::eeTimedOtherZoneController::{p}" for p, _ in PORTS["EETimedOtherZoneController"]],
            f"{SYSTEM_USAGE}::eeTimedActuationZoneCANFDBus",
            *[f"{SYSTEM_USAGE}::eeTimedActuationZoneCANFDBus::{p}" for p, _ in PORTS["EETimedActuationZoneCANFDBus"]],
            f"{SYSTEM_USAGE}::eeTimedOtherZoneCANFDBus",
            *[f"{SYSTEM_USAGE}::eeTimedOtherZoneCANFDBus::{p}" for p, _ in PORTS["EETimedOtherZoneCANFDBus"]],
            f"{SYSTEM_USAGE}::eeTimedDirectCANFDLink",
            *[f"{SYSTEM_USAGE}::eeTimedDirectCANFDLink::{p}" for p, _ in PORTS["EETimedDirectCANFDLink"]],
            f"{SYSTEM_USAGE}::eeTimedActuationECU",
            *[f"{SYSTEM_USAGE}::eeTimedActuationECU::{p}" for p, _ in PORTS["EETimedActuationECU"]],
            f"{SYSTEM_USAGE}::eeTimedActuatedVehicle",
            *[f"{SYSTEM_USAGE}::eeTimedActuatedVehicle::{p}" for p, _ in PORTS["EETimedActuatedVehicle"]],
            f"{SYSTEM_USAGE}::eeTimedNonActuationDestination",
            *[
                f"{SYSTEM_USAGE}::eeTimedNonActuationDestination::{p}"
                for p, _ in PORTS["EETimedNonActuationDestinationContext"]
            ],
            *[f"{SYSTEM_USAGE}::{c}" for c, _, _ in CONNECTIONS],
        ],
        "PhysicalInternalExchangeViewpoint",
        ["eeTrafficShapingPathConcern"],
    ),
}

VIEW_FILTERS = {
    STRUCTURE_VIEW: ["not (@ SysML::AllocationUsage)", "not (@ SysML::BindingConnectorAsUsage)"],
    MATRIX_VIEW: [],
    PATH_VIEW: ["not (@ SysML::AllocationUsage)", "not (@ SysML::InterfaceUsage)"],
}

GRID = (
    "Timed vehicle network logical-to-physical mapping",
    "Maps the five logical elements of the timed vehicle network to the four active compute-node elements that carry them.",
    "logical elements (part usages)",
    "nodes (part usages)",
)

STAND_IN_PHRASES = (
    "stands in",
    "stand in for",
    "stand in with",
    "System 2 only reads",
    "No part here stands for an element of the bench",
    "distinct from System 2",
    "System 2 bench orchestration stays open",
    "asks System 2 to",
    "System 2 pairs that shaped run",
    "System 2 injects +150 ms",
    "host readiness probe of 2026-12-05",
    "exact 1:1 structural parity with the shared-capacity software testbed",
    "on the bench, host wall-clock and simulation time stand in",
    "on the bench, anchored to simulation time",
    "on the bench, disciplines the actuation ECU's per-node software clock",
    "simulation time on the bench",
)

GUIDE_HEADING = "## E/E realization (Phase 8)"
GUIDE_LINK = "../../textual-notation-of-model/packages/features/ee/ee_network_timing_physical_ee_realization.sysml"
GUIDE_STATUS = (
    "**Status: Phases 0 to 9 (framing, concerns, context, classification, needs, requirements, "
    "functional architecture, logical architecture, E/E realization, software realization and "
    "variability configuration), proposal.**"
)


def _raw() -> str:
    assert MODEL.exists(), f"missing model file: {MODEL}"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _strings_blanked(text: str) -> str:
    return re.sub(r'"(?:[^"\\]|\\.)*"', '""', text)


def _flat(text: str) -> str:
    return " ".join(text.split())


def _direct(body: str) -> str:
    out, depth = [], 0
    for ch in body:
        if ch == "}":
            depth -= 1
        out.append(ch if depth == 0 else " ")
        if ch == "{":
            depth += 1
    assert depth == 0, "unbalanced body"
    return "".join(out)


def _declaration(name: str) -> str:
    base = BASES[name]
    prefix = f"#PhysicalEERealization " if name == SYSTEM else ""
    return f"{prefix}part def {name}" + (f" :> {base}" if base else "")


def _definition(name: str) -> str:
    return braced_body(_code(), _declaration(name))


def _doc(declaration: str) -> str:
    match = re.search(r"\bdoc\s*/\*(.*?)\*/", braced_body(_raw(), declaration), re.S)
    assert match, f"missing doc on {declaration}"
    return _flat(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)))


def _comment(name: str) -> str:
    match = re.search(rf"\bcomment\s+{re.escape(name)}\s+about\s+[\w\s,]+?/\*(.*?)\*/", _raw(), re.S)
    assert match, f"missing comment {name}"
    return _flat(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)))


def _records() -> dict[str, dict[str, str]]:
    code = _code()
    out: dict[str, dict[str, str]] = {}
    for _, short, record, _, _ in MAPPINGS:
        body = braced_body(code, f"item <'{short}'> {record} : LogicalToSoftwareSignalMappingRecord")
        attrs = re.findall(r'\battribute\s*:>>\s*(\w+)\s*=\s*(?:"((?:[^"\\]|\\.)*)"|([\w:]+))\s*;', body)
        out[record] = {k: (s if s != "" else e) for k, s, e in attrs}
    return out


def _all_texts() -> list[str]:
    raw = _raw()
    header = raw.split(f"package {PACKAGE}", 1)[0]
    texts = [_flat(re.sub(r"(?m)^\s*\*?\s?", "", header.strip("/* ")))]
    for match in re.finditer(r"\bdoc\s*/\*(.*?)\*/", raw, re.S):
        texts.append(_flat(re.sub(r"(?m)^\s*\*\s?", "", match.group(1))))
    for match in re.finditer(r"\bcomment\s+\w+\s+about\s+[\w\s,]+?/\*(.*?)\*/", raw, re.S):
        texts.append(_flat(re.sub(r"(?m)^\s*\*\s?", "", match.group(1))))
    for values in _records().values():
        texts.extend(values.values())
    return texts


def _end_port_def(endpoint: str) -> str:
    part_name, port_name = endpoint.split(".")
    part_type = dict((name, typ) for _, name, typ in PARTS[SYSTEM])[part_name]
    return dict(PORTS[part_type])[port_name]


def _guide() -> str:
    return GUIDE.read_text(encoding="utf-8")


def _guide_section(text: str) -> str:
    return text.split(GUIDE_HEADING + "\n", 1)[1].split("\n## ", 1)[0]


# -- structure, nodes, items, ports and System 1 boundary ---------------------------------------------------------


def test_package_anchor_and_part_definitions_match_four_node_zonal_topology() -> None:
    code = _code()
    assert f"package {PACKAGE} {{" in code
    found = re.findall(r"(?:#(\w+)\s+)?part\s+def\s+(\w+)\s*(?::>\s*(\w+)\s*)?\{", code)
    assert [(name, base or None) for _, name, base in found] == list(BASES.items())
    anchors = [(anchor, name) for anchor, name, _ in found if anchor]
    assert anchors == [("PhysicalEERealization", SYSTEM)]
    for container, expected_parts in PARTS.items():
        body = _direct(_definition(container))
        actual = re.findall(r"^\s*(ref\s+part|part)\s+(\w+)\s*:\s*(\w+)\s*;", body, re.M)
        assert actual == expected_parts, container
    for part_def, expected_ports in PORTS.items():
        body = _direct(_definition(part_def))
        actual = re.findall(r"^\s*port\s+(\w+)\s*:\s*(\w+)\s*;", body, re.M)
        assert actual == expected_ports, part_def
    for container, expected_binds in BINDS.items():
        body = _direct(_definition(container))
        actual = re.findall(r"^\s*bind\s+(\w+)\s*=\s*([\w.]+)\s*;", body, re.M)
        assert actual == expected_binds, container


def test_every_compute_node_specializes_compute_node_and_no_link_does() -> None:
    nodes = [name for name, base in BASES.items() if base == "ComputeNode"]
    assert nodes == NODES
    assert not (set(LINKS) & set(nodes))
    assert BASES["EETimedCentralComputerNetworkSide"] is None
    for node in NODES:
        assert TYPING_NONCLAIM in _doc(_declaration(node)), node
    assert len(re.findall(r"\bComputeNode\b", _code())) == len(NODES) + 1


def test_wire_items_vss_typing_and_ports_carry_one_item_each() -> None:
    code = _code()
    declared = re.findall(r"\bitem\s+def\s+(\w+)\s*(?::>\s*(\w+)\s*)?\{", code)
    assert [(name, parent or None) for name, parent in declared] == [(n, p) for n, (p, _) in ITEMS.items()]
    for name, (_, attributes) in ITEMS.items():
        body = braced_body(code, f"item def {name}")
        assert re.findall(r"\battribute\s+(\w+)\s*:\s*(\w+)\s*;", body) == attributes, name
    for packet_def, expected_item in PACKET_ITEMS.items():
        assert re.findall(r"\bitem\s+(\w+)\s*:\s*(\w+)\s*;", braced_body(code, f"item def {packet_def}")) == [
            expected_item
        ], packet_def
    # VSS signals are reused from DE4SDV_VSS_Extensions on EETimedCommandFrame only, without redefinition.
    clean = _strings_blanked(code)
    assert re.findall(r"(?<!:):(?!:)\s*(Vehicle_\w+)", clean) == [
        "Vehicle_ADAS_Driving_Command_SteeringAngle",
        "Vehicle_ADAS_Driving_Command_Acceleration",
    ]
    assert "COVESA_VSS" not in clean and "VssSignalMetadata" not in clean
    frame_body = braced_body(clean, "item def EETimedCommandFrame :> EETimedDrivingCommandInput")
    assert ":>>" not in frame_body
    # Port definitions: 18 directed + 1 item-less attachment, every port def used.
    assert re.findall(r"\bport\s+def\s+(\w+)", code) == list(PORT_ITEMS) + [ATTACHMENT]
    for port_def, (direction, item_name, item_type) in PORT_ITEMS.items():
        body = braced_body(code, f"port def {port_def}")
        assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", body) == [(direction, item_name, item_type)]
    assert braced_body(code, f"port def {ATTACHMENT}").split() == ["doc"]
    used_port_defs = {port_def for ports in PORTS.values() for _, port_def in ports}
    assert used_port_defs == set(PORT_ITEMS) | {ATTACHMENT}


def test_no_software_hal_platform_layer_or_bench_host_exists_in_ee_realization() -> None:
    code = _strings_blanked(_code())
    assert not re.search(
        r"\b(?:AAOSGuestHost|DriverAssistanceSCOREHost|ClosedLoopDrivingLinuxHost|\w*GuestHost|"
        r"LinuxPlatform|KVMHypervisor|OSPlatformLayer|HypervisorLayer|HardwareLayer|EclipseSCORE|"
        r"VehicleNetworkBoundary|EngineeringComputeNode|NXPVehicleComputeCandidate|"
        r"HmiDisplayCentralComputer|SoftwareToNodeAssignment)\b",
        code,
    )
    assert not re.search(r"\b\w*(?:Application|Service|Adapter|Firmware|HAL|RuntimeLayer)\w*\s*[;{]", code)
    assert not re.search(r"\b(?:deployedTo|flow|binding|interface|message|succession|perform|exhibit)\b", code)
    assert re.findall(r"\bref\s+part\s+(\w+)", code) == ["eeTimedActuatedVehicle", "eeTimedNonActuationDestination"]
    assert "DE4SDV_SDVPlatformStack" not in code and "DE4SDV_HmiDisplay" not in code
    assert not re.search(r"[^\x00-\x7f]", code), "code outside docs/comments/strings stays ASCII"


# -- connections, traffic shaping, clock sync and path isolation --------------------------------------------------


def test_every_connection_matches_direction_item_and_path_isolation() -> None:
    body = _definition(SYSTEM)
    actual = re.findall(r"\bconnection\s+(\w+)\s+connect\s+([\w.]+)\s+to\s+([\w.]+)\s*;", body)
    assert actual == CONNECTIONS
    assert len(re.findall(r"\bconnect\b", _code())) == len(CONNECTIONS)
    for name, src, dst in CONNECTIONS:
        src_def, dst_def = _end_port_def(src), _end_port_def(dst)
        if ATTACHMENT in (src_def, dst_def):
            assert (src_def, dst_def) == (ATTACHMENT, ATTACHMENT), name
            continue
        assert PORT_ITEMS[src_def][0] == "out" and PORT_ITEMS[dst_def][0] == "in", name
        assert PORT_ITEMS[src_def][2] == PORT_ITEMS[dst_def][2], name

    # REQ-EE-013 structural path isolation:
    # 1. Zero driving commands reach eeTimedOtherZoneController, eeTimedOtherZoneCANFDBus or eeTimedNonActuationDestination.
    for name, src, dst in CONNECTIONS:
        src_def = _end_port_def(src)
        item_type = None if src_def == ATTACHMENT else PORT_ITEMS[src_def][2]
        if item_type in ("EETimedCommandPacket", "EETimedCommandFrame"):
            assert not any(
                node in dst
                for node in (
                    "eeTimedOtherZoneController",
                    "eeTimedOtherZoneCANFDBus",
                    "eeTimedNonActuationDestination",
                )
            ), (name, dst)
        # 2. Zero competing background traffic reaches actuation zone controller, actuation zone CAN FD bus,
        #    direct CAN FD link or actuation ECU.
        if item_type == "EETimedBackgroundEthernetFrame":
            assert not any(
                node in dst
                for node in (
                    "eeTimedActuationZoneController",
                    "eeTimedActuationZoneCANFDBus",
                    "eeTimedDirectCANFDLink",
                    "eeTimedActuationECU",
                    "eeTimedActuatedVehicle",
                )
            ), (name, dst)

    # 3. Zero upstream flow back from either downstream external sink.
    assert not [c for c, s, _ in CONNECTIONS if s.startswith("eeTimedActuatedVehicle.")]
    assert not [c for c, s, _ in CONNECTIONS if s.startswith("eeTimedNonActuationDestination.")]
    # 4. Other zone CAN FD bus carries zero items (item-less attachment only).
    other_bus_conns = [(c, s, d) for c, s, d in CONNECTIONS if "eeTimedOtherZoneCANFDBus" in (s + d)]
    assert len(other_bus_conns) == 1
    assert _end_port_def(other_bus_conns[0][1]) == ATTACHMENT
    # 5. Both upstream boundary ports on eeTimedNetworkSide remain open for Phase 8 PR 2 software context.
    sys_body = _strings_blanked(body)
    assert "eeTimedDrivingCommandIn" not in sys_body
    assert "eeTimedCompetingBoundaryIn" not in sys_body


def test_shaping_clock_sync_and_pass_through_semantics_are_stated_on_nodes_and_links() -> None:
    header = _flat(re.sub(r"(?m)^\s*\*?\s?", "", _raw().split(f"package {PACKAGE}", 1)[0].strip("/* ")))
    for phrase in (
        "IEEE 802.1Q",
        "IEEE 802.1AS",
        "CanTSyn",
        "ALT-EE-TIMING-QBV-001",
        "ALT-EE-TIMING-QAV-001",
        "ALT-EE-TIMING-NOSYNC-001",
        "Nothing in this package claims that a requirement is met",
    ):
        assert phrase in header, phrase
    side_doc = _doc(_declaration("EETimedCentralComputerNetworkSide"))
    assert "IEEE 802.1Q" in side_doc and "IEEE 802.1AS" in side_doc and "CanTSyn" in side_doc
    assert "REQ-EE-020" in side_doc and "REQ-EE-023" in side_doc
    zone_doc = _doc(_declaration("EETimedActuationZoneController"))
    assert "unpacks" in zone_doc and "repacks nothing" in zone_doc and "REQ-EE-020" in zone_doc
    assert "IEEE 802.1AS" in zone_doc and "CanTSyn" in zone_doc
    other_doc = _doc(_declaration("EETimedOtherZoneController"))
    assert "IEEE 802.1AS" in other_doc and "REQ-EE-013" in other_doc and "REQ-EE-015" in other_doc
    ecu_doc = _doc(_declaration("EETimedActuationECU"))
    assert "CanTSyn" in ecu_doc and "[-5 ms, +100 ms]" in ecu_doc and "monotonic elapsed local time" in ecu_doc
    for link in ("EETimedEthernetBackbone", "EETimedActuationZoneCANFDBus", "EETimedDirectCANFDLink"):
        assert "computes nothing" in _doc(_declaration(link)), link
    assert "IEEE 802.1Q" in _doc(_declaration("EETimedEthernetBackbone"))


# -- allocations, signal mappings, dependencies, comments and gaps ------------------------------------------------


def test_logical_to_physical_allocations_cover_all_five_logical_elements() -> None:
    code = _code()
    rows = re.findall(r"\ballocation\s+(\w+)\s+allocate\s+(\S+)\s+to\s+([^\s;{]+)\s*;", code)
    assert rows == [(name, f"{LOGICAL_SYSTEM}::{logical}", f"{SYSTEM_USAGE}::{physical}") for name, logical, physical in ALLOCATIONS]
    assert len(re.findall(r"\ballocation\b", code)) == len(ALLOCATIONS) + len(MAPPINGS)

    logical_code = strip_comments(LOGICAL.read_text(encoding="utf-8"))
    phase7_elements = re.findall(
        r"^\s*part\s+(\w+)\s*:\s*\w+\s*[;{]",
        braced_body(logical_code, f"part def {LOGICAL_SYSTEM}"),
        re.M,
    )
    allocated_logical = list(dict.fromkeys(logical for _, logical, _ in ALLOCATIONS))
    assert set(allocated_logical) == set(phase7_elements)

    # All four realizing physical elements receive allocations; zero links or external sinks do.
    targets = {physical.split("::")[-1] for _, _, physical in ALLOCATIONS}
    assert targets == {
        "eeTimedNetworkSide",
        "eeTimedActuationZoneController",
        "eeTimedOtherZoneController",
        "eeTimedActuationECU",
    }
    all_ends = re.findall(r"\ballocation\s+\w+(?:\s*:\s*\w+)?\s+allocate\s+\S+\s+to\s+([^\s;{]+)", code)
    top_targets = {re.split(r"::|\.", end)[1] for end in all_ends}
    assert top_targets == {
        "eeTimedCentralComputer",
        "eeTimedActuationZoneController",
        "eeTimedOtherZoneController",
        "eeTimedActuationECU",
    }


def test_signal_mappings_cover_all_ten_logical_physical_pairs_with_complete_records() -> None:
    code = _code()
    found = re.findall(
        r"\ballocation\s+(\w+)\s*:\s*SystemToSoftwareSignalMappingCandidate\s+allocate\s+(\S+)\s+to\s+"
        r"([^\s{;]+)\s*\{\s*item\s+<'([A-Z0-9-]+)'>\s+(\w+)\s*:\s*LogicalToSoftwareSignalMappingRecord",
        code,
    )
    assert found == [
        (
            name,
            f"{LOGICAL_SYSTEM}::{logical}",
            f"{SYSTEM_USAGE}{'.' if '.' in target else '::'}{target}",
            short,
            record,
        )
        for name, short, record, logical, target in MAPPINGS
    ]
    assert len(re.findall(r"\bSystemToSoftwareSignalMappingCandidate\b", code)) == len(MAPPINGS) + 1

    # Verify EVERY (logical, realizing_element) pair from ALLOCATIONS is covered by at least one signal mapping.
    allocation_pairs = {
        (logical, physical.split("::")[-1]) for _, logical, physical in ALLOCATIONS
    }
    mapped_pairs = set()
    for _, _, _, logical, target in MAPPINGS:
        segs = target.split(".")
        realizer = segs[1] if segs[0] == "eeTimedCentralComputer" else segs[0]
        mapped_pairs.add((logical, realizer))
    assert mapped_pairs == allocation_pairs

    # Verify every MAPPINGS target resolves to a declared part or port in PARTS/PORTS.
    system_parts = {name: typ for _, name, typ in PARTS[SYSTEM]}
    central_parts = {name: typ for _, name, typ in PARTS[CENTRAL]}
    for _, short, _, _, target in MAPPINGS:
        segs = target.split(".")
        assert segs[0] in system_parts, (short, target)
        part_type = system_parts[segs[0]]
        if len(segs) == 2:
            if segs[0] == "eeTimedCentralComputer" and segs[1] in central_parts:
                continue
            assert segs[1] in dict(PORTS[part_type]), (short, target)
        elif len(segs) == 3:
            assert segs[0] == "eeTimedCentralComputer" and segs[1] in central_parts, (short, target)
            assert segs[2] in dict(PORTS[central_parts[segs[1]]]), (short, target)
        else:
            assert len(segs) == 1, (short, target)

    records = _records()
    for _, short, record, _, _ in MAPPINGS:
        values = records[record]
        assert tuple(values) == RECORD_ATTRIBUTES, record
        assert values["disposition"] == "SignalMappingDisposition::candidate", record
        assert values["owner"] == "DE4SDV maintainers", record
        assert values["nextAction"].endswith("; none is started"), record
        assert values["evidenceOrGap"].startswith("no runtime evidence of record; "), record
        src = values["semanticSource"]
        if short in (
            "MAP-EE-TIMED-SCORE-COMMAND",
            "MAP-EE-TIMED-ZONE-BUS-FRAME",
            "MAP-EE-TIMED-DIRECT-LINK-FRAME",
        ):
            assert "Vehicle_ADAS_Driving_Command_SteeringAngle" in src, short
            assert "Vehicle_ADAS_Driving_Command_Acceleration" in src, short
        if short == "MAP-EE-TIMED-APPLIED-COMMAND":
            assert (
                "EETimedActuationOutput" in src
                and "Vehicle_ADAS_Driving_Command_SteeringAngle" in src
                and "Vehicle_ADAS_Driving_Command_Acceleration" in src
            )
        else:
            assert "no vehicle signal" in src, short


def test_dependencies_comments_and_gaps_are_complete() -> None:
    code = _code()
    assert re.findall(r"\bdependency\s+(\w+)\s+from\s+(\w+)\s+to\s+(\w+)\s*;", code) == [
        (name, SYSTEM, target) for name, target in DEPENDENCIES
    ]
    assert len(re.findall(r"\bdependency\b", code)) == len(DEPENDENCIES)
    assert not re.search(r"\ballocate\s+\w*req[A-Z]", code)

    found_comments = {
        m.group(1): [s.strip() for s in m.group(2).split(",")]
        for m in re.finditer(r"\bcomment\s+(\w+)\s+about\s+([\w\s,]+?)\s*(?=/\*)", _raw())
    }
    assert found_comments == COMMENTS

    assert re.findall(r"\bitem\s+(\w+)\s*:\s*IncrementGap\s*\{", code) == GAPS
    assert len(re.findall(r"\bIncrementGap\b", code)) == len(GAPS)
    for gap in GAPS:
        body = braced_body(code, f"item {gap} : IncrementGap")
        assert "disposition" not in body, f"{gap}: phase 8 gaps carry no disposition before phase 11"
    cfg_doc = _doc("item gapEETimedConfigurationNamedByRole : IncrementGap")
    assert "REQ-EE-023" in cfg_doc and "IEEE 802.1Q" in cfg_doc and "IEEE 802.1AS" in cfg_doc and "CanTSyn" in cfg_doc
    sw_doc = _doc("item gapEETimedNodeSoftwareOpen : IncrementGap")
    assert "DE4SDV_EENetworkTimingPhysicalSoftwareRealization" in sw_doc


# -- views, concerns, naming, prose discipline and uniqueness -----------------------------------------------------


def test_three_phase_8_views_frame_all_three_phase_1_physical_concerns() -> None:
    code = _code()
    assert re.findall(r"^\s*view\s+(\w+)\s*(?::\s*(?!>)[\w:]+)?\s*\{", code, re.M) == list(VIEWS)
    assert not re.search(r"\bconcern\s+\w+\s*:", code), "all three Phase 1 Physical concerns are framed directly"
    framing_code = strip_comments(FRAMING.read_text(encoding="utf-8"))
    for concern, catalogue in FRAMING_CONCERNS.items():
        assert re.search(rf"\bconcern\s+{concern}\s*:\s*{catalogue}\b", framing_code), concern
        assert f"private import DE4SDV_EENetworkTimingFraming::{concern};" in code, concern

    for view_name, (view_type, render, exposes, vp_type, frames) in VIEWS.items():
        view = braced_body(code, f"view {view_name}" + (f" : {view_type}" if view_type else ""))
        viewpoint = braced_body(view, "viewpoint")
        assert re.findall(r"\bframe\s+(\w+)\s*;", viewpoint) == frames, view_name
        assert re.search(rf"viewpoint\s+\w+\s*:\s*{vp_type}\s*\{{", view), view_name
        assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", view) == exposes, view_name
        assert re.findall(r"\bfilter\s+([^;]+);", view) == VIEW_FILTERS[view_name], view_name
        if render:
            assert render in view, view_name
        else:
            assert "render as" not in view, view_name

    # Matrix view rows (5 logical) x columns (4 physical) + GRID_METADATA check.
    matrix = braced_body(code, f"view {MATRIX_VIEW} : MVD::MatrixView")
    rows = braced_body(matrix, "view :>> rowView")
    cols = braced_body(matrix, "view :>> columnView")
    cells = braced_body(matrix, "view :>> cellView")
    assert len(re.findall(r"\bexpose\s+", rows)) == 5
    assert len(re.findall(r"\bexpose\s+", cols)) == 4
    assert "attribute :>> includeReferenceElements = true;" in rows
    assert "attribute :>> includeReferenceElements = true;" in cols
    assert f"expose {PACKAGE}::*;" in cells

    from scripts.render_grid_csv import GRID_METADATA

    metadata = GRID_METADATA[f"matrix-{MATRIX_VIEW}"]
    assert (metadata.title, metadata.description, metadata.row_label, metadata.column_label) == GRID

    # Path view uses named exposes only (zero wildcards) and names every connection endpoint.
    path_view = braced_body(code, f"view {PATH_VIEW}")
    assert "::**" not in path_view and "::*;" not in path_view
    assert re.findall(r"\battribute\s+(\w+)\s*=\s*([^;]+);", path_view) == [
        ("depth", "-1"),
        ("showAnnotationRows", "false"),
    ]
    named = set(VIEWS[PATH_VIEW][2])
    for _, src, dst in CONNECTIONS:
        assert f"{SYSTEM_USAGE}::{src.replace('.', '::')}" in named, src
        assert f"{SYSTEM_USAGE}::{dst.replace('.', '::')}" in named, dst

    import test_views_per_phase as views_mod

    assert not [key for key in views_mod.KNOWN_DEVIATIONS if key[0] == "INC-EE-002"]


def test_system2_stand_in_discipline_nonclaims_and_lexical_bans() -> None:
    raw = _raw()
    guide_full = _guide()
    guide_sans_heading = guide_full.replace("## What the framing already records as open", "")
    for label, text in (("model", raw), ("guide", guide_sans_heading)):
        assert not PAST_BEHAVIOR.findall(text), f"{label}: {PAST_BEHAVIOR.findall(text)}"
        assert not APPROVAL.findall(text), f"{label}: {APPROVAL.findall(text)}"
        assert not DATED.findall(text), f"{label}: {DATED.findall(text)}"
        assert not CLAUSE_NUMBER.findall(text), f"{label}: {CLAUSE_NUMBER.findall(text)}"
        assert not re.search(r"(?i)\b(?:the owner said|owner's words|in his words|he said)\b", text), label
        assert not re.search(r"(?i)\b(?:issue|pull request|PR)\s*#?\d+|#\d{2,}", text), label
        assert not re.search(r"\bEE-P\d+\b", text), f"{label}: internal probe ID leaked"
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []
    assert check_naming.check_identifier_tokens_in_text(_guide(), display_path=GUIDE.name, suffix=".md") == []
    assert not re.search(r"\b(?:realizedBy|deployedTo|validatedBy|constrainedBy|satisfy|verify)\b", _strings_blanked(_code()))

    # System 2 / bench words appear only in stand-in, readiness-probe or non-claim sentences.
    for text in _all_texts():
        for sentence in re.split(r"(?<=[.;])\s+", text):
            if re.search(r"(?i)\b(?:bench|testbed|System 2)\b", sentence):
                assert any(phrase in sentence for phrase in STAND_IN_PHRASES), sentence


def test_all_declared_names_are_globally_unique_across_model_roots() -> None:
    kinds = (
        r"(?:package|part def|port def|item def|part|port|item|connection|allocation|concern|view|viewpoint|"
        r"dependency|comment|attribute)"
    )
    anywhere = re.compile(rf"\b{kinds}\s+(?:<'[^']*'>\s*)?(\w+)")
    declared = set(anywhere.findall(_strings_blanked(_code()))) - {"def", "depth", "showAnnotationRows"}
    assert len(declared) >= 130
    assert all(name.startswith(("eeTimed", "EETimed", "eeNetworkTiming", "gapEETimed")) for name in declared - {PACKAGE}), sorted(
        name for name in declared - {PACKAGE} if not name.startswith(("eeTimed", "EETimed", "eeNetworkTiming", "gapEETimed"))
    )
    definitions = re.compile(r"\b\w+\s+def\s+(\w+)")
    usages = re.compile(rf"\b{kinds}\s+(?:<'[^']*'>\s*)?(?=(\w+))")
    taken: dict[str, list[str]] = {}
    scanned = 0
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            scanned += 1
            other_code = strip_comments(path.read_text(encoding="utf-8"))
            for name in definitions.findall(other_code) + usages.findall(other_code):
                if name in declared:
                    taken.setdefault(name, []).append(path.name)
    assert scanned > 100
    assert not taken, f"declaration collision with another package: {taken}"


# -- registrations and guide parity -------------------------------------------------------------------------------


def test_charter_and_trace_governance_registrations() -> None:
    framing_code = strip_comments(FRAMING.read_text(encoding="utf-8"))
    charter = braced_body(framing_code, "item eeNetworkTimingCharter : IncrementCharter")
    artifacts = re.findall(r'"([^"]+)"', re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S).group(1))
    assert PACKAGE in artifacts
    assert artifacts.index(PACKAGE) == artifacts.index(LOGICAL_PACKAGE) + 1

    import test_trace_allocation_completeness as trace

    assert trace.EE_TIMING_P == MODEL
    assert trace.LAYER_ANCHORS[trace.EE_TIMING_P] == ("PhysicalEERealization", {SYSTEM})
    assert trace.GOVERNED[trace.EE_TIMING_P] == set(ELEMENT_DEFINITIONS)
    assert trace.ALLOWED_DOMAIN_BASES[trace.EE_TIMING_P] == {"ComputeNode"}
    assert trace.ALLOCATION_FILES[trace.EE_TIMING_P] == (
        (trace.EE_TIMING_P, trace.EE_TIMING_L),
        {(trace.LOGICAL, trace.PHYSICAL): len(ALLOCATIONS)},
        {"SystemToSoftwareSignalMappingCandidate": len(MAPPINGS)},
        (trace.LOGICAL, trace.PHYSICAL),
    )
    assert trace.LINEAGE_FILES.index(trace.EE_TIMING_P) == trace.LINEAGE_FILES.index(trace.EE_TIMING_L) + 1


def test_guide_documents_phase_8_ee_realization_and_next_obligations() -> None:
    guide = _guide()
    flat = _flat(guide)
    assert flat.count(GUIDE_STATUS) == 1
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert guide.index("## Logical architecture (Phase 7)") < guide.index(GUIDE_HEADING) < guide.index(
        "## What the framing already records as open"
    )
    section = _guide_section(guide)
    assert f"]({GUIDE_LINK})" in section
    flat_sec = _flat(section)
    for phrase in (
        PACKAGE,
        "IEEE 802.1Q",
        "IEEE 802.1AS",
        "CanTSyn",
        "DE4SDV_EENetworkTimingPhysicalSoftwareRealization",
        "gapEETimedConfigurationNamedByRole",
        "gapEETimedNodeSoftwareOpen",
        "tests/test_ee_network_timing_physical_ee_realization.py",
    ):
        assert phrase in flat_sec, phrase

    # Phase 9 variability and configuration is proposed and Phase 10 is the next model obligation.
    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert "DE4SDV_EENetworkTimingVariabilityConfiguration" in nxt
    assert "**Phase 10**" in nxt
    check_sec = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_ee_network_timing_physical_ee_realization.py" in check_sec

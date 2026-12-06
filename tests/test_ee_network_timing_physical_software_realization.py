"""Content and structural pins for the E/E vehicle-network timing physical software realization (Phase 8, PR 2).

INC-EE-002 Phase 8 realizes the timed zonal vehicle network in two packages (owner decisions of 2026-12-05):
the first package (DE4SDV_EENetworkTimingPhysicalEERealization) declared the four compute nodes, four links,
wire frames and priority/clock-sync protocols; this second package
(DE4SDV_EENetworkTimingPhysicalSoftwareRealization) imports those four compute nodes without redeclaring them
and places ten single-responsibility software elements, execution runtime layers, local node-level HAL
boundaries, ten logical-to-software allocations, ten SoftwareToNodeAssignment placements across all four
compute nodes, twelve signal mappings, four framing/E/E comments, two Phase 8 software gaps and three
Physical-domain software views.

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

EE = ROOT / "textual-notation-of-model/packages/features/ee"
MODEL = EE / "ee_network_timing_physical_software_realization.sysml"
EE_REALIZATION = EE / "ee_network_timing_physical_ee_realization.sysml"
LOGICAL = EE / "ee_network_timing_logical_architecture.sysml"
FRAMING = EE / "ee_network_timing_framing.sysml"
GUIDE = ROOT / "docs/guides/ee-network-timing-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")

PACKAGE = "DE4SDV_EENetworkTimingPhysicalSoftwareRealization"
EE_PACKAGE = "DE4SDV_EENetworkTimingPhysicalEERealization"
LOGICAL_PACKAGE = "DE4SDV_EENetworkTimingLogicalArchitecture"
LOGICAL_SYSTEM = "EETimedVehicleNetworkLogicalSystem"
PHYSICAL_SYSTEM_USAGE = "eeTimedVehicleNetworkPhysicalSystem"
SYSTEM = "EETimedVehicleNetworkSoftwareSystem"
SYSTEM_USAGE = "eeTimedVehicleNetworkSoftwareSystem"

ELEMENT_DEFINITIONS = [
    "EETimedNetworkIdentityRecorderService",
    "EETimedNetworkGatewayService",
    "EETimedBackgroundTrafficService",
    "EETimedCentralClockSyncService",
    "EETimedActuationZoneGatewayFirmware",
    "EETimedActuationZoneClockSyncFirmware",
    "EETimedOtherZoneBackgroundFirmware",
    "EETimedOtherZoneClockSyncFirmware",
    "EETimedActuationControlFirmware",
    "EETimedActuationClockSyncFirmware",
]

LAYERS_AND_HALS = [
    "EETimedEmbeddedRuntimeLayer",
    "EETimedCentralNetworkHAL",
    "EETimedActuationZoneNetworkHAL",
    "EETimedOtherZoneNetworkHAL",
    "EETimedActuationNetworkHAL",
    "EETimedActuationOutputHAL",
]

STACKS_AND_CONTEXT = [
    "EETimedCentralSoftwareStack",
    "EETimedActuationZoneSoftwareStack",
    "EETimedOtherZoneSoftwareStack",
    "EETimedActuationSoftwareStack",
    "EETimedScoreCommandContext",
    "EETimedBackgroundSourceContext",
    "EETimedSmartVehicleActuatorsContext",
    "EETimedNonActuationSinkContext",
]

LOCAL_PORT_ITEMS = {
    "EETimedSwIdentityReadyOut": ("out", "eeTimedSwIdentityReady", "EETimedSwIdentityReady"),
    "EETimedSwIdentityReadyIn": ("in", "eeTimedSwIdentityReady", "EETimedSwIdentityReady"),
    "EETimedSwLocalClockReadingOut": ("out", "eeTimedSwLocalClockReading", "EETimedSwLocalClockReading"),
    "EETimedSwLocalClockReadingIn": ("in", "eeTimedSwLocalClockReading", "EETimedSwLocalClockReading"),
    "EETimedSwActuatorSetpointOut": ("out", "eeTimedSwActuatorSetpoint", "EETimedSwActuatorMotionSetpoint"),
    "EETimedSwActuatorSetpointIn": ("in", "eeTimedSwActuatorSetpoint", "EETimedSwActuatorMotionSetpoint"),
}

IMPORTED_PORT_ITEMS = {
    "DrivingCommandEventOut": ("out", "DrivingCommandEventPayload"),
    "EETimedBoundaryCommandIn": ("in", "DrivingCommandEventPayload"),
    "EETimedBoundaryCompetingTrafficIn": ("in", "EETimedBackgroundEthernetFrame"),
    "EETimedCommandPacketOut": ("out", "EETimedCommandPacket"),
    "EETimedCommandPacketIn": ("in", "EETimedCommandPacket"),
    "EETimedCommandFrameOut": ("out", "EETimedCommandFrame"),
    "EETimedCommandFrameIn": ("in", "EETimedCommandFrame"),
    "EETimedBackgroundFrameOut": ("out", "EETimedBackgroundEthernetFrame"),
    "EETimedBackgroundFrameIn": ("in", "EETimedBackgroundEthernetFrame"),
    "EETimedEthernetClockSyncOut": ("out", "EETimedEthernetClockSyncPacket"),
    "EETimedEthernetClockSyncIn": ("in", "EETimedEthernetClockSyncPacket"),
    "EETimedCanClockSyncOut": ("out", "EETimedCanClockSyncFrame"),
    "EETimedCanClockSyncIn": ("in", "EETimedCanClockSyncFrame"),
    "EETimedNodeIdentityPacketOut": ("out", "EETimedNodeIdentityPacket"),
    "EETimedNodeIdentityPacketIn": ("in", "EETimedNodeIdentityPacket"),
    "EETimedNodeIdentityFrameOut": ("out", "EETimedNodeIdentityFrame"),
    "EETimedNodeIdentityFrameIn": ("in", "EETimedNodeIdentityFrame"),
}

ALL_PORT_DIRECTIONS = {
    **{name: (direction, item_type) for name, (direction, _item, item_type) in LOCAL_PORT_ITEMS.items()},
    **IMPORTED_PORT_ITEMS,
}

PORTS = {
    "EETimedEmbeddedRuntimeLayer": [],
    "EETimedCentralNetworkHAL": [
        ("eeTimedSwCentralHalBackboneCmdTxIn", "EETimedCommandPacketIn"),
        ("eeTimedSwCentralHalBackboneCmdTxOut", "EETimedCommandPacketOut"),
        ("eeTimedSwCentralHalBackboneBgTxIn", "EETimedBackgroundFrameIn"),
        ("eeTimedSwCentralHalBackboneBgTxOut", "EETimedBackgroundFrameOut"),
        ("eeTimedSwCentralHalBackboneClkTxIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedSwCentralHalBackboneClkTxOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedSwCentralHalDirectCmdTxIn", "EETimedCommandFrameIn"),
        ("eeTimedSwCentralHalDirectCmdTxOut", "EETimedCommandFrameOut"),
        ("eeTimedSwCentralHalDirectClkTxIn", "EETimedCanClockSyncIn"),
        ("eeTimedSwCentralHalDirectClkTxOut", "EETimedCanClockSyncOut"),
        ("eeTimedSwCentralHalBackboneIdRxIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedSwCentralHalBackboneIdRxOut", "EETimedNodeIdentityPacketOut"),
        ("eeTimedSwCentralHalDirectIdRxIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedSwCentralHalDirectIdRxOut", "EETimedNodeIdentityFrameOut"),
    ],
    "EETimedActuationZoneNetworkHAL": [
        ("eeTimedSwActZoneHalBackboneCmdRxIn", "EETimedCommandPacketIn"),
        ("eeTimedSwActZoneHalBackboneCmdRxOut", "EETimedCommandPacketOut"),
        ("eeTimedSwActZoneHalBusCmdTxIn", "EETimedCommandFrameIn"),
        ("eeTimedSwActZoneHalBusCmdTxOut", "EETimedCommandFrameOut"),
        ("eeTimedSwActZoneHalBackboneClkRxIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedSwActZoneHalBackboneClkRxOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedSwActZoneHalBusClkTxIn", "EETimedCanClockSyncIn"),
        ("eeTimedSwActZoneHalBusClkTxOut", "EETimedCanClockSyncOut"),
        ("eeTimedSwActZoneHalBusIdRxIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedSwActZoneHalBusIdRxOut", "EETimedNodeIdentityFrameOut"),
        ("eeTimedSwActZoneHalBackboneIdTxIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedSwActZoneHalBackboneIdTxOut", "EETimedNodeIdentityPacketOut"),
    ],
    "EETimedOtherZoneNetworkHAL": [
        ("eeTimedSwOtherZoneHalBackboneBgRxIn", "EETimedBackgroundFrameIn"),
        ("eeTimedSwOtherZoneHalBackboneBgRxOut", "EETimedBackgroundFrameOut"),
        ("eeTimedSwOtherZoneHalSinkBgTxIn", "EETimedBackgroundFrameIn"),
        ("eeTimedSwOtherZoneHalSinkBgTxOut", "EETimedBackgroundFrameOut"),
        ("eeTimedSwOtherZoneHalBackboneClkRxIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedSwOtherZoneHalBackboneClkRxOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedSwOtherZoneHalBackboneIdTxIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedSwOtherZoneHalBackboneIdTxOut", "EETimedNodeIdentityPacketOut"),
    ],
    "EETimedActuationNetworkHAL": [
        ("eeTimedSwActHalZoneCmdRxIn", "EETimedCommandFrameIn"),
        ("eeTimedSwActHalZoneCmdRxOut", "EETimedCommandFrameOut"),
        ("eeTimedSwActHalDirectCmdRxIn", "EETimedCommandFrameIn"),
        ("eeTimedSwActHalDirectCmdRxOut", "EETimedCommandFrameOut"),
        ("eeTimedSwActHalZoneClkRxIn", "EETimedCanClockSyncIn"),
        ("eeTimedSwActHalZoneClkRxOut", "EETimedCanClockSyncOut"),
        ("eeTimedSwActHalDirectClkRxIn", "EETimedCanClockSyncIn"),
        ("eeTimedSwActHalDirectClkRxOut", "EETimedCanClockSyncOut"),
        ("eeTimedSwActHalZoneIdTxIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedSwActHalZoneIdTxOut", "EETimedNodeIdentityFrameOut"),
        ("eeTimedSwActHalDirectIdTxIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedSwActHalDirectIdTxOut", "EETimedNodeIdentityFrameOut"),
    ],
    "EETimedActuationOutputHAL": [
        ("eeTimedSwActOutHalIn", "EETimedSwActuatorSetpointIn"),
        ("eeTimedSwActOutHalOut", "EETimedSwActuatorSetpointOut"),
    ],
    "EETimedNetworkIdentityRecorderService": [
        ("eeTimedSwRecBackboneIdIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedSwRecDirectIdIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedSwRecReadyOut", "EETimedSwIdentityReadyOut"),
    ],
    "EETimedNetworkGatewayService": [
        ("eeTimedSwGwReadyIn", "EETimedSwIdentityReadyIn"),
        ("eeTimedSwGwScoreCmdIn", "EETimedBoundaryCommandIn"),
        ("eeTimedSwGwLocalClockIn", "EETimedSwLocalClockReadingIn"),
        ("eeTimedSwGwBackboneCmdOut", "EETimedCommandPacketOut"),
        ("eeTimedSwGwDirectCmdOut", "EETimedCommandFrameOut"),
    ],
    "EETimedBackgroundTrafficService": [
        ("eeTimedSwBgBoundaryIn", "EETimedBoundaryCompetingTrafficIn"),
        ("eeTimedSwBgBackboneOut", "EETimedBackgroundFrameOut"),
    ],
    "EETimedCentralClockSyncService": [
        ("eeTimedSwCentralClkBackboneOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedSwCentralClkDirectOut", "EETimedCanClockSyncOut"),
        ("eeTimedSwCentralClkLocalOut", "EETimedSwLocalClockReadingOut"),
    ],
    "EETimedActuationZoneGatewayFirmware": [
        ("eeTimedSwActZoneFwCmdIn", "EETimedCommandPacketIn"),
        ("eeTimedSwActZoneFwFrameOut", "EETimedCommandFrameOut"),
        ("eeTimedSwActZoneFwBusIdIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedSwActZoneFwBackboneIdOut", "EETimedNodeIdentityPacketOut"),
    ],
    "EETimedActuationZoneClockSyncFirmware": [
        ("eeTimedSwActZoneFwClkIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedSwActZoneFwCanClkOut", "EETimedCanClockSyncOut"),
    ],
    "EETimedOtherZoneBackgroundFirmware": [
        ("eeTimedSwOtherZoneFwBgIn", "EETimedBackgroundFrameIn"),
        ("eeTimedSwOtherZoneFwBgOut", "EETimedBackgroundFrameOut"),
        ("eeTimedSwOtherZoneFwBackboneIdOut", "EETimedNodeIdentityPacketOut"),
    ],
    "EETimedOtherZoneClockSyncFirmware": [
        ("eeTimedSwOtherZoneFwClockIn", "EETimedEthernetClockSyncIn"),
    ],
    "EETimedActuationControlFirmware": [
        ("eeTimedSwActFwZoneCmdIn", "EETimedCommandFrameIn"),
        ("eeTimedSwActFwDirectCmdIn", "EETimedCommandFrameIn"),
        ("eeTimedSwActFwLocalClockIn", "EETimedSwLocalClockReadingIn"),
        ("eeTimedSwActFwZoneIdOut", "EETimedNodeIdentityFrameOut"),
        ("eeTimedSwActFwDirectIdOut", "EETimedNodeIdentityFrameOut"),
        ("eeTimedSwActFwAppliedOut", "EETimedSwActuatorSetpointOut"),
    ],
    "EETimedActuationClockSyncFirmware": [
        ("eeTimedSwActClkZoneIn", "EETimedCanClockSyncIn"),
        ("eeTimedSwActClkDirectIn", "EETimedCanClockSyncIn"),
        ("eeTimedSwActClockReadingOut", "EETimedSwLocalClockReadingOut"),
    ],
    "EETimedCentralSoftwareStack": [
        ("eeTimedSwCentralCmdIn", "EETimedBoundaryCommandIn"),
        ("eeTimedSwCentralBgIn", "EETimedBoundaryCompetingTrafficIn"),
        ("eeTimedSwCentralBackboneCmdOut", "EETimedCommandPacketOut"),
        ("eeTimedSwCentralBackboneBgOut", "EETimedBackgroundFrameOut"),
        ("eeTimedSwCentralBackboneClkOut", "EETimedEthernetClockSyncOut"),
        ("eeTimedSwCentralDirectCmdOut", "EETimedCommandFrameOut"),
        ("eeTimedSwCentralDirectClkOut", "EETimedCanClockSyncOut"),
        ("eeTimedSwCentralBackboneIdIn", "EETimedNodeIdentityPacketIn"),
        ("eeTimedSwCentralDirectIdIn", "EETimedNodeIdentityFrameIn"),
    ],
    "EETimedActuationZoneSoftwareStack": [
        ("eeTimedSwActZoneBackboneCmdIn", "EETimedCommandPacketIn"),
        ("eeTimedSwActZoneBusCmdOut", "EETimedCommandFrameOut"),
        ("eeTimedSwActZoneBackboneClkIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedSwActZoneBusClkOut", "EETimedCanClockSyncOut"),
        ("eeTimedSwActZoneBusIdIn", "EETimedNodeIdentityFrameIn"),
        ("eeTimedSwActZoneBackboneIdOut", "EETimedNodeIdentityPacketOut"),
    ],
    "EETimedOtherZoneSoftwareStack": [
        ("eeTimedSwOtherZoneBackboneBgIn", "EETimedBackgroundFrameIn"),
        ("eeTimedSwOtherZoneSinkBgOut", "EETimedBackgroundFrameOut"),
        ("eeTimedSwOtherZoneBackboneClkIn", "EETimedEthernetClockSyncIn"),
        ("eeTimedSwOtherZoneBackboneIdOut", "EETimedNodeIdentityPacketOut"),
    ],
    "EETimedActuationSoftwareStack": [
        ("eeTimedSwActZoneCmdIn", "EETimedCommandFrameIn"),
        ("eeTimedSwActDirectCmdIn", "EETimedCommandFrameIn"),
        ("eeTimedSwActZoneClkIn", "EETimedCanClockSyncIn"),
        ("eeTimedSwActDirectClkIn", "EETimedCanClockSyncIn"),
        ("eeTimedSwActZoneIdOut", "EETimedNodeIdentityFrameOut"),
        ("eeTimedSwActDirectIdOut", "EETimedNodeIdentityFrameOut"),
        ("eeTimedSwActSetpointOut", "EETimedSwActuatorSetpointOut"),
    ],
    "EETimedScoreCommandContext": [
        ("eeTimedSwScoreSourceOut", "DrivingCommandEventOut"),
    ],
    "EETimedBackgroundSourceContext": [
        ("eeTimedSwBgSourceOut", "EETimedBackgroundFrameOut"),
    ],
    "EETimedSmartVehicleActuatorsContext": [
        ("eeTimedSwActuatorTargetIn", "EETimedSwActuatorSetpointIn"),
    ],
    "EETimedNonActuationSinkContext": [
        ("eeTimedSwNonActuationSinkIn", "EETimedBackgroundFrameIn"),
    ],
    SYSTEM: [],
}

CONTAINER_PARTS = {
    "EETimedCentralSoftwareStack": [
        ("ref part", "eeTimedSwCentralOS", "OSPlatformLayer"),
        ("ref part", "eeTimedSwCentralSCORE", "EclipseSCORE"),
        ("part", "eeTimedCentralNetworkHAL", "EETimedCentralNetworkHAL"),
        ("part", "eeTimedNetworkIdentityRecorderService", "EETimedNetworkIdentityRecorderService"),
        ("part", "eeTimedNetworkGatewayService", "EETimedNetworkGatewayService"),
        ("part", "eeTimedBackgroundTrafficService", "EETimedBackgroundTrafficService"),
        ("part", "eeTimedCentralClockSyncService", "EETimedCentralClockSyncService"),
    ],
    "EETimedActuationZoneSoftwareStack": [
        ("part", "eeTimedSwActZoneRuntime", "EETimedEmbeddedRuntimeLayer"),
        ("part", "eeTimedActZoneNetworkHAL", "EETimedActuationZoneNetworkHAL"),
        ("part", "eeTimedActuationZoneGatewayFirmware", "EETimedActuationZoneGatewayFirmware"),
        ("part", "eeTimedActuationZoneClockSyncFirmware", "EETimedActuationZoneClockSyncFirmware"),
    ],
    "EETimedOtherZoneSoftwareStack": [
        ("part", "eeTimedSwOtherZoneRuntime", "EETimedEmbeddedRuntimeLayer"),
        ("part", "eeTimedOtherZoneNetworkHAL", "EETimedOtherZoneNetworkHAL"),
        ("part", "eeTimedOtherZoneBackgroundFirmware", "EETimedOtherZoneBackgroundFirmware"),
        ("part", "eeTimedOtherZoneClockSyncFirmware", "EETimedOtherZoneClockSyncFirmware"),
    ],
    "EETimedActuationSoftwareStack": [
        ("part", "eeTimedSwActRuntime", "EETimedEmbeddedRuntimeLayer"),
        ("part", "eeTimedActuationNetworkHAL", "EETimedActuationNetworkHAL"),
        ("part", "eeTimedActuationOutputHAL", "EETimedActuationOutputHAL"),
        ("part", "eeTimedActuationControlFirmware", "EETimedActuationControlFirmware"),
        ("part", "eeTimedActuationClockSyncFirmware", "EETimedActuationClockSyncFirmware"),
    ],
    SYSTEM: [
        ("ref part", "eeTimedScoreCommandContext", "EETimedScoreCommandContext"),
        ("ref part", "eeTimedBackgroundSourceContext", "EETimedBackgroundSourceContext"),
        ("part", "eeTimedCentralSoftware", "EETimedCentralSoftwareStack"),
        ("part", "eeTimedActuationZoneSoftware", "EETimedActuationZoneSoftwareStack"),
        ("part", "eeTimedOtherZoneSoftware", "EETimedOtherZoneSoftwareStack"),
        ("part", "eeTimedActuationSoftware", "EETimedActuationSoftwareStack"),
        ("ref part", "eeTimedSmartVehicleActuatorsContext", "EETimedSmartVehicleActuatorsContext"),
        ("ref part", "eeTimedNonActuationSinkContext", "EETimedNonActuationSinkContext"),
    ],
}

BINDS = {
    "EETimedCentralSoftwareStack": [
        ("eeTimedSwCentralCmdIn", "eeTimedNetworkGatewayService.eeTimedSwGwScoreCmdIn"),
        ("eeTimedSwCentralBgIn", "eeTimedBackgroundTrafficService.eeTimedSwBgBoundaryIn"),
        ("eeTimedSwCentralBackboneCmdOut", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneCmdTxOut"),
        ("eeTimedSwCentralBackboneBgOut", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneBgTxOut"),
        ("eeTimedSwCentralBackboneClkOut", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneClkTxOut"),
        ("eeTimedSwCentralDirectCmdOut", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectCmdTxOut"),
        ("eeTimedSwCentralDirectClkOut", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectClkTxOut"),
        ("eeTimedSwCentralBackboneIdIn", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneIdRxIn"),
        ("eeTimedSwCentralDirectIdIn", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectIdRxIn"),
    ],
    "EETimedActuationZoneSoftwareStack": [
        ("eeTimedSwActZoneBackboneCmdIn", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneCmdRxIn"),
        ("eeTimedSwActZoneBusCmdOut", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusCmdTxOut"),
        ("eeTimedSwActZoneBackboneClkIn", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneClkRxIn"),
        ("eeTimedSwActZoneBusClkOut", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusClkTxOut"),
        ("eeTimedSwActZoneBusIdIn", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusIdRxIn"),
        ("eeTimedSwActZoneBackboneIdOut", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneIdTxOut"),
    ],
    "EETimedOtherZoneSoftwareStack": [
        ("eeTimedSwOtherZoneBackboneBgIn", "eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneBgRxIn"),
        ("eeTimedSwOtherZoneSinkBgOut", "eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalSinkBgTxOut"),
        ("eeTimedSwOtherZoneBackboneClkIn", "eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneClkRxIn"),
        ("eeTimedSwOtherZoneBackboneIdOut", "eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneIdTxOut"),
    ],
    "EETimedActuationSoftwareStack": [
        ("eeTimedSwActZoneCmdIn", "eeTimedActuationNetworkHAL.eeTimedSwActHalZoneCmdRxIn"),
        ("eeTimedSwActDirectCmdIn", "eeTimedActuationNetworkHAL.eeTimedSwActHalDirectCmdRxIn"),
        ("eeTimedSwActZoneClkIn", "eeTimedActuationNetworkHAL.eeTimedSwActHalZoneClkRxIn"),
        ("eeTimedSwActDirectClkIn", "eeTimedActuationNetworkHAL.eeTimedSwActHalDirectClkRxIn"),
        ("eeTimedSwActZoneIdOut", "eeTimedActuationNetworkHAL.eeTimedSwActHalZoneIdTxOut"),
        ("eeTimedSwActDirectIdOut", "eeTimedActuationNetworkHAL.eeTimedSwActHalDirectIdTxOut"),
        ("eeTimedSwActSetpointOut", "eeTimedActuationOutputHAL.eeTimedSwActOutHalOut"),
    ],
    SYSTEM: [],
}

CONNECTIONS = {
    "EETimedCentralSoftwareStack": [
        ("eeTimedSwIdentityReadyGate", "eeTimedNetworkIdentityRecorderService.eeTimedSwRecReadyOut",
         "eeTimedNetworkGatewayService.eeTimedSwGwReadyIn"),
        ("eeTimedSwCentralLocalClockToGateway", "eeTimedCentralClockSyncService.eeTimedSwCentralClkLocalOut",
         "eeTimedNetworkGatewayService.eeTimedSwGwLocalClockIn"),
        ("eeTimedSwGwToBackboneHAL", "eeTimedNetworkGatewayService.eeTimedSwGwBackboneCmdOut",
         "eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneCmdTxIn"),
        ("eeTimedSwGwToDirectHAL", "eeTimedNetworkGatewayService.eeTimedSwGwDirectCmdOut",
         "eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectCmdTxIn"),
        ("eeTimedSwBgToBackboneHAL", "eeTimedBackgroundTrafficService.eeTimedSwBgBackboneOut",
         "eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneBgTxIn"),
        ("eeTimedSwClkToBackboneHAL", "eeTimedCentralClockSyncService.eeTimedSwCentralClkBackboneOut",
         "eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneClkTxIn"),
        ("eeTimedSwClkToDirectHAL", "eeTimedCentralClockSyncService.eeTimedSwCentralClkDirectOut",
         "eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectClkTxIn"),
        ("eeTimedSwBackboneIdFromHAL", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalBackboneIdRxOut",
         "eeTimedNetworkIdentityRecorderService.eeTimedSwRecBackboneIdIn"),
        ("eeTimedSwDirectIdFromHAL", "eeTimedCentralNetworkHAL.eeTimedSwCentralHalDirectIdRxOut",
         "eeTimedNetworkIdentityRecorderService.eeTimedSwRecDirectIdIn"),
    ],
    "EETimedActuationZoneSoftwareStack": [
        ("eeTimedSwActZoneCmdFromHAL", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneCmdRxOut",
         "eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwCmdIn"),
        ("eeTimedSwActZoneFrameToHAL", "eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwFrameOut",
         "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusCmdTxIn"),
        ("eeTimedSwActZoneClkFromHAL", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneClkRxOut",
         "eeTimedActuationZoneClockSyncFirmware.eeTimedSwActZoneFwClkIn"),
        ("eeTimedSwActZoneCanClkToHAL", "eeTimedActuationZoneClockSyncFirmware.eeTimedSwActZoneFwCanClkOut",
         "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusClkTxIn"),
        ("eeTimedSwActZoneBusIdFromHAL", "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBusIdRxOut",
         "eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwBusIdIn"),
        ("eeTimedSwActZoneBackboneIdToHAL", "eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwBackboneIdOut",
         "eeTimedActZoneNetworkHAL.eeTimedSwActZoneHalBackboneIdTxIn"),
    ],
    "EETimedOtherZoneSoftwareStack": [
        ("eeTimedSwOtherZoneBgFromHAL", "eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneBgRxOut",
         "eeTimedOtherZoneBackgroundFirmware.eeTimedSwOtherZoneFwBgIn"),
        ("eeTimedSwOtherZoneBgToHAL", "eeTimedOtherZoneBackgroundFirmware.eeTimedSwOtherZoneFwBgOut",
         "eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalSinkBgTxIn"),
        ("eeTimedSwOtherZoneClkFromHAL", "eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneClkRxOut",
         "eeTimedOtherZoneClockSyncFirmware.eeTimedSwOtherZoneFwClockIn"),
        ("eeTimedSwOtherZoneIdToHAL", "eeTimedOtherZoneBackgroundFirmware.eeTimedSwOtherZoneFwBackboneIdOut",
         "eeTimedOtherZoneNetworkHAL.eeTimedSwOtherZoneHalBackboneIdTxIn"),
    ],
    "EETimedActuationSoftwareStack": [
        ("eeTimedSwActZoneCmdFromHAL", "eeTimedActuationNetworkHAL.eeTimedSwActHalZoneCmdRxOut",
         "eeTimedActuationControlFirmware.eeTimedSwActFwZoneCmdIn"),
        ("eeTimedSwActDirectCmdFromHAL", "eeTimedActuationNetworkHAL.eeTimedSwActHalDirectCmdRxOut",
         "eeTimedActuationControlFirmware.eeTimedSwActFwDirectCmdIn"),
        ("eeTimedSwActZoneClkFromHAL", "eeTimedActuationNetworkHAL.eeTimedSwActHalZoneClkRxOut",
         "eeTimedActuationClockSyncFirmware.eeTimedSwActClkZoneIn"),
        ("eeTimedSwActDirectClkFromHAL", "eeTimedActuationNetworkHAL.eeTimedSwActHalDirectClkRxOut",
         "eeTimedActuationClockSyncFirmware.eeTimedSwActClkDirectIn"),
        ("eeTimedSwActLocalClockToControl", "eeTimedActuationClockSyncFirmware.eeTimedSwActClockReadingOut",
         "eeTimedActuationControlFirmware.eeTimedSwActFwLocalClockIn"),
        ("eeTimedSwActAppliedToOutputHAL", "eeTimedActuationControlFirmware.eeTimedSwActFwAppliedOut",
         "eeTimedActuationOutputHAL.eeTimedSwActOutHalIn"),
        ("eeTimedSwActZoneIdToHAL", "eeTimedActuationControlFirmware.eeTimedSwActFwZoneIdOut",
         "eeTimedActuationNetworkHAL.eeTimedSwActHalZoneIdTxIn"),
        ("eeTimedSwActDirectIdToHAL", "eeTimedActuationControlFirmware.eeTimedSwActFwDirectIdOut",
         "eeTimedActuationNetworkHAL.eeTimedSwActHalDirectIdTxIn"),
    ],
    SYSTEM: [
        ("eeTimedSwScoreEventToCentral", "eeTimedScoreCommandContext.eeTimedSwScoreSourceOut",
         "eeTimedCentralSoftware.eeTimedSwCentralCmdIn"),
        ("eeTimedSwCompetingBgToCentral", "eeTimedBackgroundSourceContext.eeTimedSwBgSourceOut",
         "eeTimedCentralSoftware.eeTimedSwCentralBgIn"),
        ("eeTimedSwBackboneCmdExchange", "eeTimedCentralSoftware.eeTimedSwCentralBackboneCmdOut",
         "eeTimedActuationZoneSoftware.eeTimedSwActZoneBackboneCmdIn"),
        ("eeTimedSwZoneBusCmdExchange", "eeTimedActuationZoneSoftware.eeTimedSwActZoneBusCmdOut",
         "eeTimedActuationSoftware.eeTimedSwActZoneCmdIn"),
        ("eeTimedSwDirectLinkCmdExchange", "eeTimedCentralSoftware.eeTimedSwCentralDirectCmdOut",
         "eeTimedActuationSoftware.eeTimedSwActDirectCmdIn"),
        ("eeTimedSwBackboneBgExchange", "eeTimedCentralSoftware.eeTimedSwCentralBackboneBgOut",
         "eeTimedOtherZoneSoftware.eeTimedSwOtherZoneBackboneBgIn"),
        ("eeTimedSwBgToNonActuationSink", "eeTimedOtherZoneSoftware.eeTimedSwOtherZoneSinkBgOut",
         "eeTimedNonActuationSinkContext.eeTimedSwNonActuationSinkIn"),
        ("eeTimedSwBackboneClkToActZone", "eeTimedCentralSoftware.eeTimedSwCentralBackboneClkOut",
         "eeTimedActuationZoneSoftware.eeTimedSwActZoneBackboneClkIn"),
        ("eeTimedSwBackboneClkToOtherZone", "eeTimedCentralSoftware.eeTimedSwCentralBackboneClkOut",
         "eeTimedOtherZoneSoftware.eeTimedSwOtherZoneBackboneClkIn"),
        ("eeTimedSwZoneBusClkToActECU", "eeTimedActuationZoneSoftware.eeTimedSwActZoneBusClkOut",
         "eeTimedActuationSoftware.eeTimedSwActZoneClkIn"),
        ("eeTimedSwDirectLinkClkToActECU", "eeTimedCentralSoftware.eeTimedSwCentralDirectClkOut",
         "eeTimedActuationSoftware.eeTimedSwActDirectClkIn"),
        ("eeTimedSwZoneBusIdReadback", "eeTimedActuationSoftware.eeTimedSwActZoneIdOut",
         "eeTimedActuationZoneSoftware.eeTimedSwActZoneBusIdIn"),
        ("eeTimedSwBackboneActZoneIdReadback", "eeTimedActuationZoneSoftware.eeTimedSwActZoneBackboneIdOut",
         "eeTimedCentralSoftware.eeTimedSwCentralBackboneIdIn"),
        ("eeTimedSwBackboneOtherZoneIdReadback", "eeTimedOtherZoneSoftware.eeTimedSwOtherZoneBackboneIdOut",
         "eeTimedCentralSoftware.eeTimedSwCentralBackboneIdIn"),
        ("eeTimedSwDirectLinkIdReadback", "eeTimedActuationSoftware.eeTimedSwActDirectIdOut",
         "eeTimedCentralSoftware.eeTimedSwCentralDirectIdIn"),
        ("eeTimedSwActuatorSetpointToVehicle", "eeTimedActuationSoftware.eeTimedSwActSetpointOut",
         "eeTimedSmartVehicleActuatorsContext.eeTimedSwActuatorTargetIn"),
    ],
}

ALLOCATIONS = [
    ("eeTimedSwRecorderToIdentityService", f"{LOGICAL_SYSTEM}::eeTimedIdentityRecorder",
     f"{SYSTEM_USAGE}::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService"),
    ("eeTimedSwCmdCarrierToGatewayService", f"{LOGICAL_SYSTEM}::eeTimedCommandCarrier",
     f"{SYSTEM_USAGE}::eeTimedCentralSoftware::eeTimedNetworkGatewayService"),
    ("eeTimedSwBgCarrierToBackgroundService", f"{LOGICAL_SYSTEM}::eeTimedBackgroundCarrier",
     f"{SYSTEM_USAGE}::eeTimedCentralSoftware::eeTimedBackgroundTrafficService"),
    ("eeTimedSwClockSyncToCentralService", f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
     f"{SYSTEM_USAGE}::eeTimedCentralSoftware::eeTimedCentralClockSyncService"),
    ("eeTimedSwCmdCarrierToActZoneFirmware", f"{LOGICAL_SYSTEM}::eeTimedCommandCarrier",
     f"{SYSTEM_USAGE}::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware"),
    ("eeTimedSwClockSyncToActZoneFirmware", f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
     f"{SYSTEM_USAGE}::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware"),
    ("eeTimedSwBgCarrierToOtherZoneFirmware", f"{LOGICAL_SYSTEM}::eeTimedBackgroundCarrier",
     f"{SYSTEM_USAGE}::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware"),
    ("eeTimedSwClockSyncToOtherZoneFirmware", f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
     f"{SYSTEM_USAGE}::eeTimedOtherZoneSoftware::eeTimedOtherZoneClockSyncFirmware"),
    ("eeTimedSwActuationEndToControlFirmware", f"{LOGICAL_SYSTEM}::eeTimedActuationEnd",
     f"{SYSTEM_USAGE}::eeTimedActuationSoftware::eeTimedActuationControlFirmware"),
    ("eeTimedSwClockSyncToActClockFirmware", f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
     f"{SYSTEM_USAGE}::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware"),
]

NODE_ASSIGNMENTS = [
    ("eeTimedAssignIdentityServiceToCentral",
     f"{SYSTEM_USAGE}::eeTimedCentralSoftware::eeTimedNetworkIdentityRecorderService",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedCentralComputer"),
    ("eeTimedAssignGatewayServiceToCentral",
     f"{SYSTEM_USAGE}::eeTimedCentralSoftware::eeTimedNetworkGatewayService",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedCentralComputer"),
    ("eeTimedAssignBackgroundServiceToCentral",
     f"{SYSTEM_USAGE}::eeTimedCentralSoftware::eeTimedBackgroundTrafficService",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedCentralComputer"),
    ("eeTimedAssignClockSyncServiceToCentral",
     f"{SYSTEM_USAGE}::eeTimedCentralSoftware::eeTimedCentralClockSyncService",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedCentralComputer"),
    ("eeTimedAssignActZoneGatewayToActZone",
     f"{SYSTEM_USAGE}::eeTimedActuationZoneSoftware::eeTimedActuationZoneGatewayFirmware",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedActuationZoneController"),
    ("eeTimedAssignActZoneClockSyncToActZone",
     f"{SYSTEM_USAGE}::eeTimedActuationZoneSoftware::eeTimedActuationZoneClockSyncFirmware",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedActuationZoneController"),
    ("eeTimedAssignOtherZoneBgToOtherZone",
     f"{SYSTEM_USAGE}::eeTimedOtherZoneSoftware::eeTimedOtherZoneBackgroundFirmware",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedOtherZoneController"),
    ("eeTimedAssignOtherZoneClockSyncToOtherZone",
     f"{SYSTEM_USAGE}::eeTimedOtherZoneSoftware::eeTimedOtherZoneClockSyncFirmware",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedOtherZoneController"),
    ("eeTimedAssignActControlToActECU",
     f"{SYSTEM_USAGE}::eeTimedActuationSoftware::eeTimedActuationControlFirmware",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedActuationECU"),
    ("eeTimedAssignActClockSyncToActECU",
     f"{SYSTEM_USAGE}::eeTimedActuationSoftware::eeTimedActuationClockSyncFirmware",
     f"{PHYSICAL_SYSTEM_USAGE}::eeTimedActuationECU"),
]

MAPPINGS = [
    ("eeTimedSwScoreBoundaryMapping", f"{LOGICAL_SYSTEM}::eeTimedCommandCarrier",
     f"{SYSTEM_USAGE}.eeTimedCentralSoftware.eeTimedNetworkGatewayService.eeTimedSwGwScoreCmdIn",
     "MAP-EE-TIMED-SW-SCORE-BOUNDARY", "eeTimedSwScoreBoundaryMappingRecord"),
    ("eeTimedSwCentralHalTxMapping", f"{LOGICAL_SYSTEM}::eeTimedCommandCarrier",
     f"{SYSTEM_USAGE}.eeTimedCentralSoftware.eeTimedNetworkGatewayService",
     "MAP-EE-TIMED-SW-CENTRAL-HAL-TX", "eeTimedSwCentralHalTxMappingRecord"),
    ("eeTimedSwCentralBgHalMapping", f"{LOGICAL_SYSTEM}::eeTimedBackgroundCarrier",
     f"{SYSTEM_USAGE}.eeTimedCentralSoftware.eeTimedBackgroundTrafficService",
     "MAP-EE-TIMED-SW-CENTRAL-BG-HAL", "eeTimedSwCentralBgHalMappingRecord"),
    ("eeTimedSwCentralClockMapping", f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
     f"{SYSTEM_USAGE}.eeTimedCentralSoftware.eeTimedCentralClockSyncService",
     "MAP-EE-TIMED-SW-CENTRAL-CLOCK", "eeTimedSwCentralClockMappingRecord"),
    ("eeTimedSwIdentityReadbackMapping", f"{LOGICAL_SYSTEM}::eeTimedIdentityRecorder",
     f"{SYSTEM_USAGE}.eeTimedCentralSoftware.eeTimedNetworkIdentityRecorderService.eeTimedSwRecReadyOut",
     "MAP-EE-TIMED-SW-IDENTITY-READBACK", "eeTimedSwIdentityReadbackMappingRecord"),
    ("eeTimedSwActZoneGatewayHalMapping", f"{LOGICAL_SYSTEM}::eeTimedCommandCarrier",
     f"{SYSTEM_USAGE}.eeTimedActuationZoneSoftware.eeTimedActuationZoneGatewayFirmware.eeTimedSwActZoneFwFrameOut",
     "MAP-EE-TIMED-SW-ACT-ZONE-GATEWAY-HAL", "eeTimedSwActZoneGatewayHalMappingRecord"),
    ("eeTimedSwActZoneClockMapping", f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
     f"{SYSTEM_USAGE}.eeTimedActuationZoneSoftware.eeTimedActuationZoneClockSyncFirmware",
     "MAP-EE-TIMED-SW-ACT-ZONE-CLOCK", "eeTimedSwActZoneClockMappingRecord"),
    ("eeTimedSwOtherZoneBgHalMapping", f"{LOGICAL_SYSTEM}::eeTimedBackgroundCarrier",
     f"{SYSTEM_USAGE}.eeTimedOtherZoneSoftware.eeTimedOtherZoneBackgroundFirmware.eeTimedSwOtherZoneFwBgOut",
     "MAP-EE-TIMED-SW-OTHER-ZONE-BG-HAL", "eeTimedSwOtherZoneBgHalMappingRecord"),
    ("eeTimedSwOtherZoneClockMapping", f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
     f"{SYSTEM_USAGE}.eeTimedOtherZoneSoftware.eeTimedOtherZoneClockSyncFirmware.eeTimedSwOtherZoneFwClockIn",
     "MAP-EE-TIMED-SW-OTHER-ZONE-CLOCK", "eeTimedSwOtherZoneClockMappingRecord"),
    ("eeTimedSwActuationInputHalMapping", f"{LOGICAL_SYSTEM}::eeTimedActuationEnd",
     f"{SYSTEM_USAGE}.eeTimedActuationSoftware.eeTimedActuationControlFirmware",
     "MAP-EE-TIMED-SW-ACTUATION-INPUT-HAL", "eeTimedSwActuationInputHalMappingRecord"),
    ("eeTimedSwActuationOutputHalMapping", f"{LOGICAL_SYSTEM}::eeTimedActuationEnd",
     f"{SYSTEM_USAGE}.eeTimedActuationSoftware.eeTimedActuationControlFirmware.eeTimedSwActFwAppliedOut",
     "MAP-EE-TIMED-SW-ACTUATION-OUTPUT-HAL", "eeTimedSwActuationOutputHalMappingRecord"),
    ("eeTimedSwActuationClockMapping", f"{LOGICAL_SYSTEM}::eeTimedClockSynchronizer",
     f"{SYSTEM_USAGE}.eeTimedActuationSoftware.eeTimedActuationClockSyncFirmware.eeTimedSwActClockReadingOut",
     "MAP-EE-TIMED-SW-ACTUATION-CLOCK", "eeTimedSwActuationClockMappingRecord"),
]

VSS_COMMAND_MAPPINGS = {
    "MAP-EE-TIMED-SW-SCORE-BOUNDARY",
    "MAP-EE-TIMED-SW-CENTRAL-HAL-TX",
    "MAP-EE-TIMED-SW-ACT-ZONE-GATEWAY-HAL",
    "MAP-EE-TIMED-SW-ACTUATION-INPUT-HAL",
    "MAP-EE-TIMED-SW-ACTUATION-OUTPUT-HAL",
}

COMMENTS = [
    ("eeTimedPhase8SwNodeSoftwareDefined", ["gapEETimedNodeSoftwareOpen"]),
    ("eeTimedPhase8SwConfigRolesRefined", ["gapEETimedConfigurationNamedByRole"]),
    ("eeTimedPhase8SwBaselinePreserved", ["asmEETimingBuildsOnINC001Baseline"]),
    ("eeTimedPhase8SwOutOfScopeKept", [
        "eeTimingSensorFeedbackOutOfScope",
        "eeTimingDiagnosticsOtaOutOfScope",
        "eeTimingVariabilityOutOfScope",
    ]),
]

GAPS = [
    "gapEETimedSwRuntimeNotSelected",
    "gapEETimedSwImplementationOpen",
]

CONCERNS = {
    "eeTimedSoftwareStructureConcern": ("PhysicalStructureConcern", ["SystemArchitect", "SoftwareDeveloper"]),
    "eeTimedSoftwareLogicalMappingConcern": ("PhysicalLogicalMappingConcern", ["SystemArchitect", "VerificationEngineer"]),
    "eeTimedSoftwareExchangeConcern": ("PhysicalInternalExchangeConcern", ["SystemsEngineer", "SoftwareDeveloper"]),
}

VIEWS = {
    "eeNetworkTimingSoftwareStructureView": (
        "PhysicalStructureDefinitionViewpoint",
        ["eeTimedSoftwareStructureConcern"],
    ),
    "eeNetworkTimingSoftwareLogicalMappingView": (
        "PhysicalLogicalMappingViewpoint",
        ["eeTimedSoftwareLogicalMappingConcern"],
    ),
    "eeNetworkTimingSoftwareExchangeView": (
        "PhysicalInternalExchangeViewpoint",
        ["eeTimedSoftwareExchangeConcern"],
    ),
}

GUIDE_HEADING = "## Software realization (Phase 8)"
GUIDE_LINK = "../../textual-notation-of-model/packages/features/ee/ee_network_timing_physical_software_realization.sysml"
GUIDE_STATUS = '**Status: Phases 0 to 10 (framing through variability configuration and Phase 10 verification and evidence, slices 10a and 10b), proposal.**'
GUIDE_NEXT = 'The next model obligation is **Phase 11**: the baseline decision, gap dispositions and lifecycle admission judgment (`incrementHasBaselineDecision`, `baselineDecisionStatesDisposition` and `openGapStatesDisposition`).'


def _raw() -> str:
    assert MODEL.exists(), f"missing model file: {MODEL}"
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _package_body() -> str:
    return braced_body(_code(), f"package {PACKAGE}")


def _guide() -> str:
    return GUIDE.read_text(encoding="utf-8")


def _guide_section(guide: str) -> str:
    return guide.split(GUIDE_HEADING, 1)[1].split("\n## ", 1)[0]


def _flat(text: str) -> str:
    return " ".join(text.split())


def test_the_charter_names_the_package_after_the_ee_realization():
    charter = braced_body(strip_comments(FRAMING.read_text(encoding="utf-8")),
                          "item eeNetworkTimingCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(EE_PACKAGE) + 1
    assert names[names.index(PACKAGE) + 1:] == [
        "DE4SDV_EENetworkTimingVariabilityConfiguration",
        "DE4SDV_EENetworkTimingVerificationEvidence",
    ]
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_the_header_records_decisions_alternatives_and_non_claims():
    raw_header = _raw().split("\npackage ", 1)[0]
    header = _flat(re.sub(r"(?m)^\s*(?:/\*+|\*/|\*)\s?", " ", raw_header))
    for phrase in (
        "INC-EE-002, phase 8 (second package): the software realization of the timed zonal vehicle network.",
        "owner decisions of 2026-12-05",
        "without altering DE4SDV_SDVPlatformStack",
        "IEEE 802.1Q",
        "IEEE 802.1AS",
        "CanTSyn",
        "SoftwareToNodeAssignment",
        "ALT-EE-TIMED-SW-STACKHAL-001",
        "ALT-EE-TIMED-SW-SPEEDLOOP-001",
        "ALT-EE-VSSBROKER-001",
        "all four compute nodes",
        "eeTimingSensorFeedbackOutOfScope",
        "structural responsibility or placement relation only",
    ):
        assert phrase in header, phrase


def test_the_package_imports_compute_nodes_and_never_redeclares_them():
    body = _package_body()
    imports = re.findall(r"(?m)^\s*private\s+import\s+([^;]+);", body)
    for required in (
        "DE4SDV_TraceVocabulary::PhysicalSoftwareRealization",
        "DE4SDV_TraceVocabulary::SoftwareToNodeAssignment",
        "DE4SDV_ExecutionEnvironments::ExecutionRuntime",
        "DE4SDV_SDVPlatformStack::OSPlatformLayer",
        "DE4SDV_SDVPlatformStack::EclipseSCORE",
        "DE4SDV_DriverAssistancePhysicalSoftwareRealization::DrivingCommandEventPayload",
        "DE4SDV_DriverAssistancePhysicalSoftwareRealization::DrivingCommandEventOut",
        f"{EE_PACKAGE}::{PHYSICAL_SYSTEM_USAGE}",
        "DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_Acceleration",
        "DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_SteeringAngle",
    ):
        assert required in imports, required
    assert not any("ComputeNodeAllocationElement" in imp or "ComputeNode" in imp for imp in imports)
    assert "ComputeNodeAllocationElement" not in body
    assert "ComputeNode" not in body
    assert "deployedTo" not in body


def test_the_ten_software_elements_and_anchor_match_the_design():
    body = _package_body()
    part_defs = re.findall(r"(?m)^\s*(?:#PhysicalSoftwareRealization\s+)?part\s+def\s+(\w+)(?:\s*:>\s*([^{;]+))?\s*\{", body)
    names = [name for name, _ in part_defs]
    assert names == LAYERS_AND_HALS + ELEMENT_DEFINITIONS + STACKS_AND_CONTEXT + [SYSTEM]
    assert "PhysicalAllocationElement" not in body
    assert re.findall(r"#PhysicalSoftwareRealization\s+part\s+def\s+(\w+)", body) == [SYSTEM]
    bases = dict(part_defs)
    assert bases["EETimedEmbeddedRuntimeLayer"].strip() == "ExecutionRuntime"
    for elem in ELEMENT_DEFINITIONS:
        assert bases[elem] == "", elem
    assert bases[SYSTEM].strip() == "EETimedVehicleNetworkSystem"


def test_the_local_items_and_ports_carry_vss_typing_without_vehicle_speed():
    body = _package_body()
    item_defs = re.findall(r"(?m)^\s*item\s+def\s+(\w+)(?:\s*:>\s*(\w+))?\s*\{", body)
    assert item_defs == [
        ("EETimedSwIdentityReady", ""),
        ("EETimedSwLocalClockReading", ""),
        ("EETimedSwActuatorMotionSetpoint", "EETimedActuationOutput"),
    ]
    assert braced_body(body, "item def EETimedSwIdentityReady").strip() == "doc"
    assert braced_body(body, "item def EETimedSwLocalClockReading").strip() == "doc"
    sp_body = braced_body(body, "item def EETimedSwActuatorMotionSetpoint :> EETimedActuationOutput")
    attrs = re.findall(r"(?m)^\s*attribute\s+(\w+)\s*:\s*(\w+)\s*;", sp_body)
    assert attrs == [
        ("eeTimedSwSteeringAngleSignal", "Vehicle_ADAS_Driving_Command_SteeringAngle"),
        ("eeTimedSwAccelerationSignal", "Vehicle_ADAS_Driving_Command_Acceleration"),
    ]
    assert "Speed" not in sp_body and "speed" not in sp_body

    port_defs = re.findall(r"(?m)^\s*port\s+def\s+(\w+)\s*\{", body)
    assert port_defs == list(LOCAL_PORT_ITEMS)
    for name, expected in LOCAL_PORT_ITEMS.items():
        pbody = braced_body(body, f"port def {name}")
        items = re.findall(r"(?m)^\s*(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", pbody)
        assert items == [expected], (name, items)


@pytest.mark.parametrize("definition", list(PORTS))
def test_each_part_definition_declares_exactly_its_ports(definition):
    body = _package_body()
    header = re.search(rf"(?m)^\s*((?:#PhysicalSoftwareRealization\s+)?part\s+def\s+{definition}\b[^{{]*)", body)
    assert header, definition
    pbody = braced_body(body, header.group(1).strip())
    found = re.findall(r"(?m)^\s*port\s+(\w+)\s*:\s*(\w+)\s*;", pbody)
    assert found == PORTS[definition], definition


@pytest.mark.parametrize("container", list(CONTAINER_PARTS))
def test_each_container_holds_exactly_its_parts_binds_and_connections(container):
    body = _package_body()
    header = re.search(rf"(?m)^\s*((?:#PhysicalSoftwareRealization\s+)?part\s+def\s+{container}\b[^{{]*)", body)
    assert header, container
    cbody = braced_body(body, header.group(1).strip())
    parts = re.findall(r"(?m)^\s*(ref\s+part|part)\s+(\w+)\s*:\s*(\w+)\s*;", cbody)
    assert parts == CONTAINER_PARTS[container], container
    binds = re.findall(r"(?m)^\s*bind\s+(\S+)\s*=\s*(\S+)\s*;", cbody)
    assert binds == BINDS[container], container
    conns = re.findall(r"(?s)\bconnection\s+(\w+)\s+connect\s+(\S+)\s+to\s+(\S+)\s*;", cbody)
    assert conns == CONNECTIONS[container], container


def test_every_connection_runs_out_to_in_and_every_bind_matches_port_definition():
    part_type_of = {
        container: {name: ptype for _kw, name, ptype in parts}
        for container, parts in CONTAINER_PARTS.items()
    }
    port_type_of = {
        defn: {pname: ptype for pname, ptype in plist}
        for defn, plist in PORTS.items()
    }

    total_conns = 0
    for container, conns in CONNECTIONS.items():
        for cname, src, dst in conns:
            total_conns += 1
            src_part, src_port = src.split(".")
            dst_part, dst_port = dst.split(".")
            src_ptype = port_type_of[part_type_of[container][src_part]][src_port]
            dst_ptype = port_type_of[part_type_of[container][dst_part]][dst_port]
            src_dir, src_item = ALL_PORT_DIRECTIONS[src_ptype]
            dst_dir, dst_item = ALL_PORT_DIRECTIONS[dst_ptype]
            assert src_dir == "out", (container, cname, src, src_ptype)
            assert dst_dir == "in", (container, cname, dst, dst_ptype)
            assert src_item == dst_item, (container, cname, src_item, dst_item)
    assert total_conns == 43

    total_binds = 0
    for container, binds in BINDS.items():
        for outer_port, inner_ref in binds:
            total_binds += 1
            inner_part, inner_port = inner_ref.split(".")
            outer_ptype = port_type_of[container][outer_port]
            inner_ptype = port_type_of[part_type_of[container][inner_part]][inner_port]
            assert outer_ptype == inner_ptype, (container, outer_port, outer_ptype, inner_ref, inner_ptype)
    assert total_binds == 26


def test_path_isolation_and_platform_stack_boundaries_hold():
    body = _package_body()
    central = braced_body(body, "part def EETimedCentralSoftwareStack")
    assert "ref part eeTimedSwCentralOS : OSPlatformLayer;" in central
    assert "ref part eeTimedSwCentralSCORE : EclipseSCORE;" in central
    type_refs = re.findall(r"(?m)^\s*(?:ref\s+)?(?:part|port|item)\s+\w+\s*:\s*([\w:]+)", body)
    for forbidden in ("HypervisorLayer", "AndroidHLOS", "AAOS", "Bench", "Testbed"):
        assert not any(forbidden in tref for tref in type_refs), (forbidden, type_refs)

    # Background traffic never touches actuation zone software, actuation ECU software or command gateway.
    for defn in (
        "EETimedNetworkGatewayService",
        "EETimedActuationZoneNetworkHAL",
        "EETimedActuationZoneGatewayFirmware",
        "EETimedActuationZoneSoftwareStack",
        "EETimedActuationNetworkHAL",
        "EETimedActuationOutputHAL",
        "EETimedActuationControlFirmware",
        "EETimedActuationClockSyncFirmware",
        "EETimedActuationSoftwareStack",
    ):
        assert not any("Background" in ptype for _pname, ptype in PORTS[defn]), defn

    # Driving commands and CAN FD frames never touch background traffic service or other zone controller software.
    for defn in (
        "EETimedBackgroundTrafficService",
        "EETimedOtherZoneNetworkHAL",
        "EETimedOtherZoneBackgroundFirmware",
        "EETimedOtherZoneClockSyncFirmware",
        "EETimedOtherZoneSoftwareStack",
    ):
        assert not any("Command" in ptype for _pname, ptype in PORTS[defn]), defn
        assert not any(
            token in ptype for _pname, ptype in PORTS[defn]
            for token in ("CanClockSync", "CommandFrame", "NodeIdentityFrame")
        ), defn

    # Background service connects to no central command, clock-sync or identity service.
    for _cname, src, dst in CONNECTIONS["EETimedCentralSoftwareStack"]:
        if src.startswith("eeTimedBackgroundTrafficService.") or dst.startswith("eeTimedBackgroundTrafficService."):
            other = dst if src.startswith("eeTimedBackgroundTrafficService.") else src
            assert other.startswith("eeTimedCentralNetworkHAL."), (src, dst)

    # Both external sinks receive only and send nothing back.
    assert not any(src.startswith("eeTimedSmartVehicleActuatorsContext.") for _n, src, _d in CONNECTIONS[SYSTEM])
    assert not any(src.startswith("eeTimedNonActuationSinkContext.") for _n, src, _d in CONNECTIONS[SYSTEM])


def test_logical_to_software_allocations_cover_all_logical_and_software_elements():
    body = _package_body()
    found = re.findall(r"(?s)\ballocation\s+(\w+)\s+allocate\s+(\S+)\s+to\s+(\S+)\s*;", body)
    assert found == ALLOCATIONS
    logical_code = strip_comments(LOGICAL.read_text(encoding="utf-8"))
    logical_sys = braced_body(logical_code, f"part def {LOGICAL_SYSTEM} :> EETimedVehicleNetworkFunctionalBoundary")
    logical_parts = re.findall(r"(?m)^\s*part\s+(\w+)\s*:", logical_sys)
    allocated_sources = {src.split("::")[-1] for _name, src, _dst in found}
    assert allocated_sources == set(logical_parts)
    allocated_targets = [dst.split("::")[-1] for _name, _src, dst in found]
    expected_targets = [
        "eeTimedNetworkIdentityRecorderService",
        "eeTimedNetworkGatewayService",
        "eeTimedBackgroundTrafficService",
        "eeTimedCentralClockSyncService",
        "eeTimedActuationZoneGatewayFirmware",
        "eeTimedActuationZoneClockSyncFirmware",
        "eeTimedOtherZoneBackgroundFirmware",
        "eeTimedOtherZoneClockSyncFirmware",
        "eeTimedActuationControlFirmware",
        "eeTimedActuationClockSyncFirmware",
    ]
    assert allocated_targets == expected_targets


def test_software_to_node_assignments_cover_all_four_imported_compute_nodes():
    body = _package_body()
    found = re.findall(
        r"(?s)\ballocation\s+(\w+)\s*:\s*SoftwareToNodeAssignment\s+allocate\s+(\S+)\s+to\s+(\S+)\s*;",
        body,
    )
    assert found == NODE_ASSIGNMENTS
    for name, src, dst in found:
        assert "::" in src and "." not in src, (name, src)
        assert "::" in dst and "." not in dst, (name, dst)
        assert dst.startswith(f"{PHYSICAL_SYSTEM_USAGE}::"), (name, dst)

    assigned_nodes = {dst.split("::")[-1] for _n, _s, dst in found}
    assert assigned_nodes == {
        "eeTimedCentralComputer",
        "eeTimedActuationZoneController",
        "eeTimedOtherZoneController",
        "eeTimedActuationECU",
    }
    # Every assigned compute node exists on EETimedVehicleNetworkPhysicalSystem.
    ee_code = strip_comments(EE_REALIZATION.read_text(encoding="utf-8"))
    ee_sys = braced_body(ee_code, "#PhysicalEERealization part def EETimedVehicleNetworkPhysicalSystem")
    ee_parts = set(re.findall(r"(?m)^\s*part\s+(\w+)\s*:", ee_sys))
    assert assigned_nodes <= ee_parts


def test_each_software_crossing_has_one_signal_mapping_with_a_complete_record():
    body = _package_body()
    pattern = re.compile(
        r"allocation\s+(\w+)\s*:\s*SystemToSoftwareSignalMappingCandidate\s+"
        r"allocate\s+(\S+)\s+to\s+(\S+)\s*\{\s*"
        r"item\s*<'([^']+)'>\s*(\w+)\s*:\s*LogicalToSoftwareSignalMappingRecord\s*\{",
        re.S,
    )
    found = pattern.findall(body)
    assert found == MAPPINGS

    part_type_of = {
        container: {name: ptype for _kw, name, ptype in parts}
        for container, parts in CONTAINER_PARTS.items()
    }
    port_type_of = {
        defn: {pname: ptype for pname, ptype in plist}
        for defn, plist in PORTS.items()
    }
    mapped_pairs = set()
    records: dict[str, dict[str, str]] = {}
    for _alloc, src, dst, short_id, rec_name in found:
        segments = dst.split(".")
        assert segments[0] == SYSTEM_USAGE
        stack_type = part_type_of[SYSTEM][segments[1]]
        elem_type = part_type_of[stack_type][segments[2]]
        mapped_pairs.add((src.split("::")[-1], segments[2]))
        if len(segments) == 4:
            assert segments[3] in port_type_of[elem_type], (short_id, dst)
        else:
            assert len(segments) == 3, (short_id, dst)

        rec_body = braced_body(body, f"item <'{short_id}'> {rec_name} : LogicalToSoftwareSignalMappingRecord")
        attrs = dict(re.findall(r'(?m)^\s*attribute\s*:>>\s*(\w+)\s*=\s*(".*?"|\S+)\s*;', rec_body))
        assert set(attrs) == set(RECORD_ATTRIBUTES), (short_id, set(attrs) ^ set(RECORD_ATTRIBUTES))
        assert attrs["disposition"] == "SignalMappingDisposition::candidate", short_id
        assert attrs["owner"] == '"DE4SDV maintainers"', short_id
        assert "none is started" in attrs["nextAction"], short_id
        assert "no runtime evidence of record" in attrs["evidenceOrGap"], short_id
        for k, v in attrs.items():
            if k != "disposition":
                assert v.startswith('"') and v.endswith('"') and len(v) > 2, (short_id, k, v)
        if short_id in VSS_COMMAND_MAPPINGS:
            assert "Vehicle_ADAS_Driving_Command_SteeringAngle" in attrs["semanticSource"], short_id
            assert "Vehicle_ADAS_Driving_Command_Acceleration" in attrs["semanticSource"], short_id
        else:
            assert "no vehicle signal" in attrs["semanticSource"], short_id
        records[short_id] = attrs

    # Exact (logical, software) pair parity with ALLOCATIONS.
    expected_pairs = {(src.split("::")[-1], dst.split("::")[-1]) for _n, src, dst in ALLOCATIONS}
    assert mapped_pairs == expected_pairs

    # Semantic pins for REQ-EE-015, REQ-EE-018 to REQ-EE-023.
    bg_out = records["MAP-EE-TIMED-SW-OTHER-ZONE-BG-HAL"]["timingQualityAndState"]
    assert "at least 80%" in bg_out and "100%" not in bg_out
    for clk_id in (
        "MAP-EE-TIMED-SW-CENTRAL-CLOCK",
        "MAP-EE-TIMED-SW-ACT-ZONE-CLOCK",
        "MAP-EE-TIMED-SW-OTHER-ZONE-CLOCK",
        "MAP-EE-TIMED-SW-ACTUATION-CLOCK",
    ):
        tqs = records[clk_id]["timingQualityAndState"]
        assert "within 5 ms in magnitude of wall-clock time" in tqs, clk_id
        assert "in shaped or direct-route runs without link loss, a 300 ms delay fault or clock-offset injection" in tqs, clk_id
    assert "System 2 SC-EE-011" in records["MAP-EE-TIMED-SW-ACTUATION-CLOCK"]["timingQualityAndState"]
    act_in = records["MAP-EE-TIMED-SW-ACTUATION-INPUT-HAL"]["transformationRule"]
    assert "received CRC-32 over the other received parts" in act_in
    assert "sequenceCount == referenceCount + 1" in act_in
    assert "without computing any detection part anew (REQ-EE-020)" in act_in
    assert "monotonic absence independent of clock-offset steps" in act_in
    assert "at 1:1" in records["MAP-EE-TIMED-SW-SCORE-BOUNDARY"]["timingQualityAndState"]
    assert "on the zone route" in records["MAP-EE-TIMED-SW-ACT-ZONE-GATEWAY-HAL"]["softwareContractMessage"]
    for cid in ("MAP-EE-TIMED-SW-ACT-ZONE-GATEWAY-HAL", "MAP-EE-TIMED-SW-OTHER-ZONE-BG-HAL", "MAP-EE-TIMED-SW-ACTUATION-INPUT-HAL"):
        assert "clock-sync" in records[cid]["softwareContractMessage"], cid


def test_comments_and_gaps_record_decisions_and_open_work():
    body = _package_body()
    comments = [
        (name, [t.strip() for t in targets.split(",")])
        for name, targets in re.findall(r"(?m)^\s*comment\s+(\w+)\s+about\s+([^\n;/{]+)", body)
    ]
    assert comments == COMMENTS
    gaps = re.findall(r"(?m)^\s*item\s+(?:<'[^']+'>\s+)?(\w+)\s*:\s*IncrementGap\s*\{", body)
    assert gaps == GAPS
    assert not re.search(r"item\s+<'[^']+'>\s+gapEETimedSw", body)
    for gap_name in GAPS:
        gbody = braced_body(body, f"item {gap_name} : IncrementGap")
        assert "disposition" not in gbody, gap_name


def test_views_concerns_and_grid_metadata_are_complete():
    body = _package_body()
    concerns = re.findall(r"(?m)^\s*concern\s+(\w+)\s*:\s*(\w+)\s*\{", body)
    assert [name for name, _ in concerns] == list(CONCERNS)
    for name, ctype in concerns:
        expected_type, expected_stakeholders = CONCERNS[name]
        assert ctype == expected_type, name
        cbody = braced_body(body, f"concern {name} : {ctype}")
        assert re.search(r"(?m)^\s*subject\s*;", cbody), name
        stakeholders = re.findall(r"(?m)^\s*stakeholder\s+\w+\s*:\s*(\w+)\s*;", cbody)
        assert stakeholders == expected_stakeholders, name

    views = re.findall(r"(?m)^\s*view\s+(\w+)(?:\s*:\s*([\w:]+))?\s*\{", body)
    assert [name for name, _ in views] == list(VIEWS)
    for vname, vtype in views:
        expected_vp, expected_frames = VIEWS[vname]
        header = f"view {vname} : {vtype}" if vtype else f"view {vname}"
        vbody = braced_body(body, header)
        vp = re.search(r"viewpoint\s+\w+\s*:\s*(\w+)\s*\{(.*?)\}", vbody, re.S)
        assert vp and vp.group(1) == expected_vp, vname
        assert re.findall(r"\bframe\s+(\w+)\s*;", vp.group(2)) == expected_frames, vname

    # Structure view exposes the root, all 8 system parts and all 20 stack children, with tree filters.
    struct = braced_body(body, "view eeNetworkTimingSoftwareStructureView")
    struct_exposes = re.findall(r"(?m)^\s*expose\s+([^;]+);", struct)
    expected_struct = [SYSTEM_USAGE]
    for _kw, sp_name, sp_type in CONTAINER_PARTS[SYSTEM]:
        expected_struct.append(f"{SYSTEM_USAGE}::{sp_name}")
        for _ckw, child_name, _ctype in CONTAINER_PARTS.get(sp_type, []):
            expected_struct.append(f"{SYSTEM_USAGE}::{sp_name}::{child_name}")
    assert struct_exposes == expected_struct
    assert "filter not (@ SysML::AllocationUsage);" in struct
    assert "filter not (@ SysML::BindingConnectorAsUsage);" in struct
    assert "render asTreeDiagram;" in struct

    # Matrix view exposes 5 logical rows, 10 software columns and package cells, plus GRID_METADATA.
    mat = braced_body(body, "view eeNetworkTimingSoftwareLogicalMappingView : MVD::MatrixView")
    row_exposes = re.findall(r"(?m)^\s*expose\s+([^;]+);", braced_body(mat, "view :>> rowView"))
    col_exposes = re.findall(r"(?m)^\s*expose\s+([^;]+);", braced_body(mat, "view :>> columnView"))
    cell_exposes = re.findall(r"(?m)^\s*expose\s+([^;]+);", braced_body(mat, "view :>> cellView"))
    assert len(row_exposes) == 5
    assert set(row_exposes) == {src for _n, src, _dst in ALLOCATIONS}
    assert col_exposes == [dst for _n, _src, dst in ALLOCATIONS]
    assert cell_exposes == [f"{PACKAGE}::*"]
    assert "includeReferenceElements = true;" in mat
    assert "representation = Rep::name;" in mat
    assert "SysideViews::MatrixTraceabilityDirection::row2col;" in mat
    import scripts.render_grid_csv as render_grid_csv
    meta = render_grid_csv.GRID_METADATA["matrix-eeNetworkTimingSoftwareLogicalMappingView"]
    assert meta.title == "Timed vehicle network logical-to-software mapping"
    assert meta.row_label == "logical elements (part usages)"
    assert meta.column_label == "software elements (part usages)"

    # Exchange path view exposes all parts, ports and 43 connections without wildcards.
    exch = braced_body(body, "view eeNetworkTimingSoftwareExchangeView")
    assert "::**" not in exch and "::*;" not in exch
    assert "filter not (@ SysML::AllocationUsage);" in exch
    assert "filter not (@ SysML::InterfaceUsage);" in exch
    assert "attribute depth = -1;" in exch
    assert "attribute showAnnotationRows = false;" in exch
    assert "render asInterconnectionDiagram;" in exch
    for _kw, sp_name, sp_type in CONTAINER_PARTS[SYSTEM]:
        assert f"expose {SYSTEM_USAGE}::{sp_name};" in exch
        for pname, _ptype in PORTS[sp_type]:
            assert f"expose {SYSTEM_USAGE}::{sp_name}::{pname};" in exch
    for container, conns in CONNECTIONS.items():
        for cname, _src, _dst in conns:
            assert f"::{cname};" in exch, (container, cname)

    import test_views_per_phase as vpp
    assert not any(inc == "INC-EE-002" for inc, _v in vpp.KNOWN_DEVIATIONS)


def test_no_text_carries_banned_words_clause_numbers_or_unregistered_ids():
    raw = _raw()
    code = _code()
    guide_sw = _guide_section(_guide())
    for label, text in ((MODEL.name, raw), ("guide Phase 8 software section", guide_sw)):
        assert not PAST_BEHAVIOR.findall(text), (label, PAST_BEHAVIOR.findall(text))
        assert not APPROVAL.findall(text), (label, APPROVAL.findall(text))
        assert not DATED.findall(text), (label, DATED.findall(text))
        assert not CLAUSE_NUMBER.findall(text), (label, CLAUSE_NUMBER.findall(text))
        assert not re.search(r"\b[123][ab]\b", text), (label, "chat option code leaked")
        assert not re.search(r"\bEE-P\d+\b", text), (label, "internal probe id leaked")
        assert not re.search(r"(?i)\b(?:the owner said|owner's words|in his words|he said)\b", text), label
        assert not re.search(r"(?i)\b(?:issue|pull request|PR)\s*#?\d+|#\d{2,}", text), label
    code_no_strings = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)
    assert not re.search(r"\b(?:realizedBy|validatedBy|constrainedBy|satisfy|verify)\b", code_no_strings)
    assert "COVESA_VSS" not in code_no_strings and "VssSignalMetadata" not in code_no_strings
    assert all(ord(ch) < 128 for ch in code_no_strings), "non-ASCII character in SysML code"
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []
    assert check_naming.check_identifier_tokens_in_text(_guide(), display_path=GUIDE.name, suffix=".md") == []


def test_the_package_declares_no_name_that_another_model_package_declares():
    decl = re.compile(
        r"(?m)^\s*(?:#\w+\s+)?(?:(?:ref\s+)?part|port|item|attribute|connection|allocation|comment|concern|view|viewpoint)"
        r"(?:\s+def)?\s+(?:<'[^']+'>\s+)?(\w+)\b"
    )
    declared = set(decl.findall(_package_body()))
    assert SYSTEM in declared
    declared -= {
        "systemArchitect", "softwareDeveloper", "verificationEngineer", "systemsEngineer",
        "depth", "showAnnotationRows",
    }
    assert len(declared) >= 241
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            other = set(decl.findall(strip_comments(path.read_text(encoding="utf-8"))))
            for name in sorted(declared & other):
                taken.setdefault(name, []).append(path.name)
    assert not taken, f"declared in another package too: {taken}"


def test_the_allocation_file_is_governed_in_trace_allocation_completeness():
    import test_trace_allocation_completeness as trace

    assert trace.EE_TIMING_SW == MODEL
    assert trace.GOVERNED[trace.EE_TIMING_SW] == set(ELEMENT_DEFINITIONS)
    assert trace.LAYER_ANCHORS[trace.EE_TIMING_SW] == ("PhysicalSoftwareRealization", {SYSTEM})
    assert trace.ALLOCATION_FILES[trace.EE_TIMING_SW] == (
        (trace.EE_TIMING_SW, trace.EE_TIMING_L, trace.EE_TIMING_P),
        {(trace.LOGICAL, trace.PHYSICAL): len(ALLOCATIONS)},
        {
            "SystemToSoftwareSignalMappingCandidate": len(MAPPINGS),
            "SoftwareToNodeAssignment": len(NODE_ASSIGNMENTS),
        },
        (trace.LOGICAL, trace.PHYSICAL),
    )
    assert trace.LINEAGE_FILES.index(trace.EE_TIMING_SW) == trace.LINEAGE_FILES.index(trace.EE_TIMING_P) + 1


def test_the_guide_has_a_phase_8_software_section_and_names_phase_9_next():
    guide = _guide()
    assert guide.count(GUIDE_HEADING + "\n") == 1
    assert guide.index("## E/E realization (Phase 8)") < guide.index(GUIDE_HEADING) \
        < guide.index("## What the framing already records as open")
    raw_section = _guide_section(guide)
    assert f"]({GUIDE_LINK})" in raw_section
    assert all(len(line) <= 78 or "](" in line for line in raw_section.splitlines()), "the guide wraps at 78"
    section = _flat(raw_section)
    for token in (
        PACKAGE,
        "SoftwareToNodeAssignment",
        "DE4SDV_SDVPlatformStack",
        "EETimedNetworkIdentityRecorderService",
        "EETimedNetworkGatewayService",
        "EETimedBackgroundTrafficService",
        "EETimedCentralClockSyncService",
        "EETimedActuationZoneGatewayFirmware",
        "EETimedActuationZoneClockSyncFirmware",
        "EETimedOtherZoneBackgroundFirmware",
        "EETimedOtherZoneClockSyncFirmware",
        "EETimedActuationControlFirmware",
        "EETimedActuationClockSyncFirmware",
        "OSPlatformLayer",
        "EclipseSCORE",
        "EETimedEmbeddedRuntimeLayer",
        "EETimedCentralNetworkHAL",
        "EETimedActuationZoneNetworkHAL",
        "EETimedOtherZoneNetworkHAL",
        "EETimedActuationNetworkHAL",
        "EETimedActuationOutputHAL",
        "EETimedSwActuatorMotionSetpoint",
        "gapEETimedSwRuntimeNotSelected",
        "gapEETimedSwImplementationOpen",
        "tests/test_ee_network_timing_physical_software_realization.py",
    ):
        assert token in section, token
    flat = _flat(guide)
    assert flat.count(GUIDE_STATUS) == 1
    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.count(GUIDE_NEXT) == 1
    assert "The remaining Phase 8 package is" not in nxt
    assert flat.count("The next model obligation is") == 1
    check = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_ee_network_timing_physical_software_realization.py" in check

"""Content pins for the E/E architecture software realization (phase 8, second package), not semantic validation.

INC-EE-001 phase 8 splits into two packages: DE4SDV_EEArchitecturePhysicalEERealization (compute nodes, links,
CAN FD / IEEE 1722 carriers) and DE4SDV_EEArchitecturePhysicalSoftwareRealization (software elements, execution
layers, local node-level HAL boundaries, software-to-compute-node assignments and software-contract signal
mappings). Method Check holds the DefinePhysicalRealization rule and the Phase 8 compute-node placement rules
(computeNodeDeclaredInEERealization, computeNodeDeclaredOnce, softwareToNodeAssignmentValid,
computeNodeHasSoftwareAssignment). These pins hold what the design settled on top of them:

- compute nodes are imported from DE4SDV_EEArchitecturePhysicalEERealization and never redeclared here;
- four software PhysicalAllocationElement definitions realize the three logical elements of phase 7 and assign
  to three active compute nodes via typed SoftwareToNodeAssignment allocations (structural placement only),
  leaving eeOtherZoneController unassigned per REQ-EE-003;
- local node-level HAL boundaries inside this package keep DE4SDV_SDVPlatformStack untouched: the central
  computer's network side runs on main-side OSPlatformLayer and EclipseSCORE above EECentralNetworkHAL, while
  the actuation zone controller and actuation ECU run on MCU-class EEEmbeddedRuntimeLayer above their local
  network and actuator HALs (owner decision of 2026-11-29);
- startup identity readback runs across those HALs into EENetworkIdentityRecorderService, which gates
  EENetworkGatewayService via EESwIdentityReady before the first driving command of each run (REQ-EE-010, the
  startup identity readback decision of 2026-11-29);
- EEActuationControlFirmware hands applied steering angle and acceleration motion set-points
  (EESwActuatorMotionSetpoint, typed by DE4SDV_VSS_Extensions) across EEActuationOutputHAL directly to smart
  low-level vehicle actuators with no vehicle speed input (owner decision of 2026-11-29, eeSensorDataOutOfScope);
- all 22 connections run out -> in on matching item types and all 14 binds delegate matching port definitions;
- six signal mappings hold complete eleven-attribute records, three Phase 8 views match their concerns and
  GRID_METADATA, declared names collide with no other model package, and the guide's Phase 8 software section
  matches the model.
"""

from pathlib import Path
import hashlib
import re

import pytest

from sysml_shapes import braced_body, strip_comments
from test_ee_architecture_framing import APPROVAL, PAST_BEHAVIOR
from test_ee_architecture_physical_ee_realization import (
    CLAUSE_NUMBER,
    PRIVATE_SHA256,
)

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

ROOT = Path(__file__).resolve().parents[1]
EE = ROOT / "textual-notation-of-model/packages/features/ee"
MODEL = EE / "ee_architecture_physical_software_realization.sysml"
EE_REALIZATION = EE / "ee_architecture_physical_ee_realization.sysml"
LOGICAL = EE / "ee_architecture_logical_architecture.sysml"
FRAMING = EE / "ee_architecture_framing.sysml"
GUIDE = ROOT / "docs/guides/ee-architecture-increment.md"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")

PACKAGE = "DE4SDV_EEArchitecturePhysicalSoftwareRealization"
EE_PACKAGE = "DE4SDV_EEArchitecturePhysicalEERealization"
LOGICAL_PACKAGE = "DE4SDV_EEArchitectureLogicalArchitecture"
LOGICAL_SYSTEM = "EEVehicleNetworkLogicalSystem"
PHYSICAL_SYSTEM_USAGE = "eeVehicleNetworkPhysicalSystem"
SYSTEM = "EEVehicleNetworkSoftwareSystem"
SYSTEM_USAGE = "eeVehicleNetworkSoftwareSystem"

ELEMENT_DEFINITIONS = [
    "EENetworkIdentityRecorderService",
    "EENetworkGatewayService",
    "EEZoneGatewayFirmware",
    "EEActuationControlFirmware",
]

LAYERS_AND_HALS = [
    "EEEmbeddedRuntimeLayer",
    "EECentralNetworkHAL",
    "EEZoneNetworkHAL",
    "EEActuationNetworkHAL",
    "EEActuationOutputHAL",
]

STACKS_AND_CONTEXT = [
    "EECentralSoftwareStack",
    "EEZoneSoftwareStack",
    "EEActuationSoftwareStack",
    "EEScoreCommandContext",
    "EESmartVehicleActuatorsContext",
]

NOT_ELEMENTS = LAYERS_AND_HALS + STACKS_AND_CONTEXT + [SYSTEM]

LOCAL_PORT_ITEMS = {
    "EESwIdentityReadyOut": ("out", "eeSwIdentityReady", "EESwIdentityReady"),
    "EESwIdentityReadyIn": ("in", "eeSwIdentityReady", "EESwIdentityReady"),
    "EESwActuatorSetpointOut": ("out", "eeSwActuatorSetpoint", "EESwActuatorMotionSetpoint"),
    "EESwActuatorSetpointIn": ("in", "eeSwActuatorSetpoint", "EESwActuatorMotionSetpoint"),
}

IMPORTED_PORT_ITEMS = {
    "DrivingCommandEventOut": ("out", "DrivingCommandEventPayload"),
    "EEBoundaryCommandIn": ("in", "DrivingCommandEventPayload"),
    "EECommandPacketOut": ("out", "EECommandPacket"),
    "EECommandPacketIn": ("in", "EECommandPacket"),
    "EECommandFrameOut": ("out", "EECommandFrame"),
    "EECommandFrameIn": ("in", "EECommandFrame"),
    "EENodeIdentityPacketOut": ("out", "EENodeIdentityPacket"),
    "EENodeIdentityPacketIn": ("in", "EENodeIdentityPacket"),
    "EENodeIdentityFrameOut": ("out", "EENodeIdentityFrame"),
    "EENodeIdentityFrameIn": ("in", "EENodeIdentityFrame"),
}

ALL_PORT_DIRECTIONS = {
    **{name: (direction, item_type) for name, (direction, _item, item_type) in LOCAL_PORT_ITEMS.items()},
    **IMPORTED_PORT_ITEMS,
}

PORTS = {
    "EEEmbeddedRuntimeLayer": [],
    "EECentralNetworkHAL": [
        ("eeSwCentralHalBackboneTxIn", "EECommandPacketIn"),
        ("eeSwCentralHalDirectTxIn", "EECommandFrameIn"),
        ("eeSwCentralHalBackboneTxOut", "EECommandPacketOut"),
        ("eeSwCentralHalDirectTxOut", "EECommandFrameOut"),
        ("eeSwCentralHalBackboneIdRxIn", "EENodeIdentityPacketIn"),
        ("eeSwCentralHalDirectIdRxIn", "EENodeIdentityFrameIn"),
        ("eeSwCentralHalBackboneIdRxOut", "EENodeIdentityPacketOut"),
        ("eeSwCentralHalDirectIdRxOut", "EENodeIdentityFrameOut"),
    ],
    "EEZoneNetworkHAL": [
        ("eeSwZoneHalBackboneRxIn", "EECommandPacketIn"),
        ("eeSwZoneHalBackboneRxOut", "EECommandPacketOut"),
        ("eeSwZoneHalBusTxIn", "EECommandFrameIn"),
        ("eeSwZoneHalBusTxOut", "EECommandFrameOut"),
        ("eeSwZoneHalBusIdRxIn", "EENodeIdentityFrameIn"),
        ("eeSwZoneHalBusIdRxOut", "EENodeIdentityFrameOut"),
        ("eeSwZoneHalBackboneIdTxIn", "EENodeIdentityPacketIn"),
        ("eeSwZoneHalBackboneIdTxOut", "EENodeIdentityPacketOut"),
    ],
    "EEActuationNetworkHAL": [
        ("eeSwActHalZoneRxIn", "EECommandFrameIn"),
        ("eeSwActHalZoneRxOut", "EECommandFrameOut"),
        ("eeSwActHalDirectRxIn", "EECommandFrameIn"),
        ("eeSwActHalDirectRxOut", "EECommandFrameOut"),
        ("eeSwActHalZoneIdTxIn", "EENodeIdentityFrameIn"),
        ("eeSwActHalZoneIdTxOut", "EENodeIdentityFrameOut"),
        ("eeSwActHalDirectIdTxIn", "EENodeIdentityFrameIn"),
        ("eeSwActHalDirectIdTxOut", "EENodeIdentityFrameOut"),
    ],
    "EEActuationOutputHAL": [
        ("eeSwActOutHalIn", "EESwActuatorSetpointIn"),
        ("eeSwActOutHalOut", "EESwActuatorSetpointOut"),
    ],
    "EENetworkIdentityRecorderService": [
        ("eeSwRecBackboneIdIn", "EENodeIdentityPacketIn"),
        ("eeSwRecDirectIdIn", "EENodeIdentityFrameIn"),
        ("eeSwRecReadyOut", "EESwIdentityReadyOut"),
    ],
    "EENetworkGatewayService": [
        ("eeSwGwReadyIn", "EESwIdentityReadyIn"),
        ("eeSwGwScoreCmdIn", "EEBoundaryCommandIn"),
        ("eeSwGwBackboneTxOut", "EECommandPacketOut"),
        ("eeSwGwDirectTxOut", "EECommandFrameOut"),
    ],
    "EEZoneGatewayFirmware": [
        ("eeSwZoneFwPacketIn", "EECommandPacketIn"),
        ("eeSwZoneFwFrameOut", "EECommandFrameOut"),
        ("eeSwZoneFwBusIdIn", "EENodeIdentityFrameIn"),
        ("eeSwZoneFwBackboneIdOut", "EENodeIdentityPacketOut"),
    ],
    "EEActuationControlFirmware": [
        ("eeSwActFwZoneRxIn", "EECommandFrameIn"),
        ("eeSwActFwDirectRxIn", "EECommandFrameIn"),
        ("eeSwActFwZoneIdOut", "EENodeIdentityFrameOut"),
        ("eeSwActFwDirectIdOut", "EENodeIdentityFrameOut"),
        ("eeSwActFwAppliedOut", "EESwActuatorSetpointOut"),
    ],
    "EECentralSoftwareStack": [
        ("eeSwCentralCmdIn", "EEBoundaryCommandIn"),
        ("eeSwCentralBackboneOut", "EECommandPacketOut"),
        ("eeSwCentralDirectOut", "EECommandFrameOut"),
        ("eeSwCentralBackboneIdIn", "EENodeIdentityPacketIn"),
        ("eeSwCentralDirectIdIn", "EENodeIdentityFrameIn"),
    ],
    "EEZoneSoftwareStack": [
        ("eeSwZoneBackboneIn", "EECommandPacketIn"),
        ("eeSwZoneBusOut", "EECommandFrameOut"),
        ("eeSwZoneBusIdIn", "EENodeIdentityFrameIn"),
        ("eeSwZoneBackboneIdOut", "EENodeIdentityPacketOut"),
    ],
    "EEActuationSoftwareStack": [
        ("eeSwActZoneIn", "EECommandFrameIn"),
        ("eeSwActDirectIn", "EECommandFrameIn"),
        ("eeSwActZoneIdOut", "EENodeIdentityFrameOut"),
        ("eeSwActDirectIdOut", "EENodeIdentityFrameOut"),
        ("eeSwActSetpointOut", "EESwActuatorSetpointOut"),
    ],
    "EEScoreCommandContext": [
        ("eeSwScoreSourceOut", "DrivingCommandEventOut"),
    ],
    "EESmartVehicleActuatorsContext": [
        ("eeSwActuatorTargetIn", "EESwActuatorSetpointIn"),
    ],
    SYSTEM: [],
}

CONTAINER_PARTS = {
    "EECentralSoftwareStack": [
        ("ref part", "eeSwCentralOS", "OSPlatformLayer"),
        ("ref part", "eeSwCentralSCORE", "EclipseSCORE"),
        ("part", "eeCentralNetworkHAL", "EECentralNetworkHAL"),
        ("part", "eeNetworkIdentityRecorderService", "EENetworkIdentityRecorderService"),
        ("part", "eeNetworkGatewayService", "EENetworkGatewayService"),
    ],
    "EEZoneSoftwareStack": [
        ("part", "eeSwZoneRuntime", "EEEmbeddedRuntimeLayer"),
        ("part", "eeZoneNetworkHAL", "EEZoneNetworkHAL"),
        ("part", "eeZoneGatewayFirmware", "EEZoneGatewayFirmware"),
    ],
    "EEActuationSoftwareStack": [
        ("part", "eeSwActRuntime", "EEEmbeddedRuntimeLayer"),
        ("part", "eeActuationNetworkHAL", "EEActuationNetworkHAL"),
        ("part", "eeActuationOutputHAL", "EEActuationOutputHAL"),
        ("part", "eeActuationControlFirmware", "EEActuationControlFirmware"),
    ],
    SYSTEM: [
        ("part", "eeScoreCommandContext", "EEScoreCommandContext"),
        ("part", "eeCentralSoftware", "EECentralSoftwareStack"),
        ("part", "eeZoneSoftware", "EEZoneSoftwareStack"),
        ("part", "eeActuationSoftware", "EEActuationSoftwareStack"),
        ("part", "eeSmartVehicleActuatorsContext", "EESmartVehicleActuatorsContext"),
    ],
}

BINDS = {
    "EECentralSoftwareStack": [
        ("eeSwCentralCmdIn", "eeNetworkGatewayService.eeSwGwScoreCmdIn"),
        ("eeSwCentralBackboneOut", "eeCentralNetworkHAL.eeSwCentralHalBackboneTxOut"),
        ("eeSwCentralDirectOut", "eeCentralNetworkHAL.eeSwCentralHalDirectTxOut"),
        ("eeSwCentralBackboneIdIn", "eeCentralNetworkHAL.eeSwCentralHalBackboneIdRxIn"),
        ("eeSwCentralDirectIdIn", "eeCentralNetworkHAL.eeSwCentralHalDirectIdRxIn"),
    ],
    "EEZoneSoftwareStack": [
        ("eeSwZoneBackboneIn", "eeZoneNetworkHAL.eeSwZoneHalBackboneRxIn"),
        ("eeSwZoneBusOut", "eeZoneNetworkHAL.eeSwZoneHalBusTxOut"),
        ("eeSwZoneBusIdIn", "eeZoneNetworkHAL.eeSwZoneHalBusIdRxIn"),
        ("eeSwZoneBackboneIdOut", "eeZoneNetworkHAL.eeSwZoneHalBackboneIdTxOut"),
    ],
    "EEActuationSoftwareStack": [
        ("eeSwActZoneIn", "eeActuationNetworkHAL.eeSwActHalZoneRxIn"),
        ("eeSwActDirectIn", "eeActuationNetworkHAL.eeSwActHalDirectRxIn"),
        ("eeSwActZoneIdOut", "eeActuationNetworkHAL.eeSwActHalZoneIdTxOut"),
        ("eeSwActDirectIdOut", "eeActuationNetworkHAL.eeSwActHalDirectIdTxOut"),
        ("eeSwActSetpointOut", "eeActuationOutputHAL.eeSwActOutHalOut"),
    ],
    SYSTEM: [],
}

CONNECTIONS = {
    "EECentralSoftwareStack": [
        ("eeSwIdentityReadyGate", "eeNetworkIdentityRecorderService.eeSwRecReadyOut",
         "eeNetworkGatewayService.eeSwGwReadyIn"),
        ("eeSwGatewayToBackboneHAL", "eeNetworkGatewayService.eeSwGwBackboneTxOut",
         "eeCentralNetworkHAL.eeSwCentralHalBackboneTxIn"),
        ("eeSwGatewayToDirectHAL", "eeNetworkGatewayService.eeSwGwDirectTxOut",
         "eeCentralNetworkHAL.eeSwCentralHalDirectTxIn"),
        ("eeSwBackboneIdFromHAL", "eeCentralNetworkHAL.eeSwCentralHalBackboneIdRxOut",
         "eeNetworkIdentityRecorderService.eeSwRecBackboneIdIn"),
        ("eeSwDirectIdFromHAL", "eeCentralNetworkHAL.eeSwCentralHalDirectIdRxOut",
         "eeNetworkIdentityRecorderService.eeSwRecDirectIdIn"),
    ],
    "EEZoneSoftwareStack": [
        ("eeSwZoneRxPacketFromHAL", "eeZoneNetworkHAL.eeSwZoneHalBackboneRxOut",
         "eeZoneGatewayFirmware.eeSwZoneFwPacketIn"),
        ("eeSwZoneTxFrameToHAL", "eeZoneGatewayFirmware.eeSwZoneFwFrameOut",
         "eeZoneNetworkHAL.eeSwZoneHalBusTxIn"),
        ("eeSwZoneRxIdFromHAL", "eeZoneNetworkHAL.eeSwZoneHalBusIdRxOut",
         "eeZoneGatewayFirmware.eeSwZoneFwBusIdIn"),
        ("eeSwZoneTxIdToHAL", "eeZoneGatewayFirmware.eeSwZoneFwBackboneIdOut",
         "eeZoneNetworkHAL.eeSwZoneHalBackboneIdTxIn"),
    ],
    "EEActuationSoftwareStack": [
        ("eeSwActZoneFrameFromHAL", "eeActuationNetworkHAL.eeSwActHalZoneRxOut",
         "eeActuationControlFirmware.eeSwActFwZoneRxIn"),
        ("eeSwActDirectFrameFromHAL", "eeActuationNetworkHAL.eeSwActHalDirectRxOut",
         "eeActuationControlFirmware.eeSwActFwDirectRxIn"),
        ("eeSwActAppliedToOutputHAL", "eeActuationControlFirmware.eeSwActFwAppliedOut",
         "eeActuationOutputHAL.eeSwActOutHalIn"),
        ("eeSwActZoneIdToHAL", "eeActuationControlFirmware.eeSwActFwZoneIdOut",
         "eeActuationNetworkHAL.eeSwActHalZoneIdTxIn"),
        ("eeSwActDirectIdToHAL", "eeActuationControlFirmware.eeSwActFwDirectIdOut",
         "eeActuationNetworkHAL.eeSwActHalDirectIdTxIn"),
    ],
    SYSTEM: [
        ("eeSwScoreEventToCentral", "eeScoreCommandContext.eeSwScoreSourceOut",
         "eeCentralSoftware.eeSwCentralCmdIn"),
        ("eeSwBackbonePacketExchange", "eeCentralSoftware.eeSwCentralBackboneOut",
         "eeZoneSoftware.eeSwZoneBackboneIn"),
        ("eeSwZoneBusFrameExchange", "eeZoneSoftware.eeSwZoneBusOut",
         "eeActuationSoftware.eeSwActZoneIn"),
        ("eeSwDirectLinkFrameExchange", "eeCentralSoftware.eeSwCentralDirectOut",
         "eeActuationSoftware.eeSwActDirectIn"),
        ("eeSwZoneBusIdReadback", "eeActuationSoftware.eeSwActZoneIdOut",
         "eeZoneSoftware.eeSwZoneBusIdIn"),
        ("eeSwBackboneIdReadback", "eeZoneSoftware.eeSwZoneBackboneIdOut",
         "eeCentralSoftware.eeSwCentralBackboneIdIn"),
        ("eeSwDirectLinkIdReadback", "eeActuationSoftware.eeSwActDirectIdOut",
         "eeCentralSoftware.eeSwCentralDirectIdIn"),
        ("eeSwActuatorSetpointToVehicle", "eeActuationSoftware.eeSwActSetpointOut",
         "eeSmartVehicleActuatorsContext.eeSwActuatorTargetIn"),
    ],
}

ALLOCATIONS = [
    ("eeSwRecorderToIdentityService", f"{LOGICAL_SYSTEM}::eeIdentityRecorder",
     f"{SYSTEM_USAGE}::eeCentralSoftware::eeNetworkIdentityRecorderService"),
    ("eeSwCarrierToGatewayService", f"{LOGICAL_SYSTEM}::eeCommandCarrier",
     f"{SYSTEM_USAGE}::eeCentralSoftware::eeNetworkGatewayService"),
    ("eeSwCarrierToZoneFirmware", f"{LOGICAL_SYSTEM}::eeCommandCarrier",
     f"{SYSTEM_USAGE}::eeZoneSoftware::eeZoneGatewayFirmware"),
    ("eeSwActuationEndToControlFirmware", f"{LOGICAL_SYSTEM}::eeActuationEnd",
     f"{SYSTEM_USAGE}::eeActuationSoftware::eeActuationControlFirmware"),
]

NODE_ASSIGNMENTS = [
    ("eeAssignIdentityServiceToCentralComputer",
     f"{SYSTEM_USAGE}::eeCentralSoftware::eeNetworkIdentityRecorderService",
     f"{PHYSICAL_SYSTEM_USAGE}::eeCentralComputer"),
    ("eeAssignGatewayServiceToCentralComputer",
     f"{SYSTEM_USAGE}::eeCentralSoftware::eeNetworkGatewayService",
     f"{PHYSICAL_SYSTEM_USAGE}::eeCentralComputer"),
    ("eeAssignZoneFirmwareToActuationZoneController",
     f"{SYSTEM_USAGE}::eeZoneSoftware::eeZoneGatewayFirmware",
     f"{PHYSICAL_SYSTEM_USAGE}::eeActuationZoneController"),
    ("eeAssignControlFirmwareToActuationECU",
     f"{SYSTEM_USAGE}::eeActuationSoftware::eeActuationControlFirmware",
     f"{PHYSICAL_SYSTEM_USAGE}::eeActuationECU"),
]

MAPPINGS = [
    ("eeSwScoreBoundaryMapping", f"{LOGICAL_SYSTEM}::eeCommandCarrier",
     f"{SYSTEM_USAGE}.eeCentralSoftware.eeNetworkGatewayService.eeSwGwScoreCmdIn",
     "MAP-EE-SW-SCORE-BOUNDARY", "eeSwScoreBoundaryMappingRecord"),
    ("eeSwCentralHalTxMapping", f"{LOGICAL_SYSTEM}::eeCommandCarrier",
     f"{SYSTEM_USAGE}.eeCentralSoftware.eeNetworkGatewayService",
     "MAP-EE-SW-CENTRAL-HAL-TX", "eeSwCentralHalTxMappingRecord"),
    ("eeSwZoneGatewayHalMapping", f"{LOGICAL_SYSTEM}::eeCommandCarrier",
     f"{SYSTEM_USAGE}.eeZoneSoftware.eeZoneGatewayFirmware.eeSwZoneFwFrameOut",
     "MAP-EE-SW-ZONE-GATEWAY-HAL", "eeSwZoneGatewayHalMappingRecord"),
    ("eeSwActuationInputHalMapping", f"{LOGICAL_SYSTEM}::eeActuationEnd",
     f"{SYSTEM_USAGE}.eeActuationSoftware.eeActuationControlFirmware",
     "MAP-EE-SW-ACTUATION-INPUT-HAL", "eeSwActuationInputHalMappingRecord"),
    ("eeSwActuationOutputHalMapping", f"{LOGICAL_SYSTEM}::eeActuationEnd",
     f"{SYSTEM_USAGE}.eeActuationSoftware.eeActuationControlFirmware.eeSwActFwAppliedOut",
     "MAP-EE-SW-ACTUATION-OUTPUT-HAL", "eeSwActuationOutputHalMappingRecord"),
    ("eeSwIdentityReadbackMapping", f"{LOGICAL_SYSTEM}::eeIdentityRecorder",
     f"{SYSTEM_USAGE}.eeCentralSoftware.eeNetworkIdentityRecorderService.eeSwRecReadyOut",
     "MAP-EE-SW-IDENTITY-READBACK", "eeSwIdentityReadbackMappingRecord"),
]

COMMENTS = [
    ("eePhase8SwActuationEndSettled", "gapEEActuationEnd"),
    ("eePhase8SwStackBoundarySettled", "gapEEStackAndNetworkBoundary"),
    ("eePhase8SwScoreSourcePlaced", "asmEEScoreCommandSource"),
    ("eePhase8SwNodeSoftwareSettled", "gapEENodeSoftwareOpen"),
]

GAPS = ["gapEESwRuntimeNotSelected", "gapEESwImplementationOpen"]

CONCERNS = {
    "eeSoftwareStructureConcern": ("PhysicalStructureConcern", ["SystemArchitect", "SoftwareDeveloper"]),
    "eeSoftwareLogicalMappingConcern": ("PhysicalLogicalMappingConcern", ["SystemArchitect", "VerificationEngineer"]),
    "eeSoftwareExchangeConcern": ("PhysicalInternalExchangeConcern", ["SystemsEngineer", "SoftwareDeveloper"]),
}

VIEWS = {
    "eeSoftwarePhysicalStructureView": ("PhysicalStructureDefinitionViewpoint", ["eeSoftwareStructureConcern"]),
    "eeSoftwarePhysicalLogicalMappingView": ("PhysicalLogicalMappingViewpoint", ["eeSoftwareLogicalMappingConcern"]),
    "eeSoftwareExchangePathView": ("PhysicalInternalExchangeViewpoint", ["eeSoftwareExchangeConcern"]),
}

GUIDE_HEADING = "## Software realization (Phase 8)"
GUIDE_LINK = "../../textual-notation-of-model/packages/features/ee/ee_architecture_physical_software_realization.sysml"
GUIDE_STATUS = (
    "**Status: Phase 0 framing, Phase 1 concerns, Phase 2 operational context, Phase 3 capability "
    "classification, Phase 4 stakeholder needs, Phase 5 requirements, Phase 6 functional architecture, "
    "Phase 7 logical architecture, Phase 8 physical E/E and software realization, Phase 9 variability "
    "and configuration and the first slice of Phase 10 verification and evidence, proposal.**"
)
GUIDE_NEXT = (
    "The next model obligation is **Phase 10**: verification and evidence, its second slice, which "
    "follows the readiness probe and adds the bench, the runs, the retained records and the statuses "
    "(`verificationCaseHasEvidenceRecordOrStatus` stays advisory until runs exist, so the first open "
    "blocking gate of the Method Check is Phase 11's `incrementHasBaselineDecision`)."
)


def _raw() -> str:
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


def _doc_blocks(text: str) -> list[str]:
    return [m.group(1) for m in re.finditer(r"/\*(.*?)\*/", text, re.S)]


def test_the_charter_names_the_package_after_the_ee_realization():
    charter = braced_body(strip_comments(FRAMING.read_text(encoding="utf-8")),
                          "part eeArchitectureCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(EE_PACKAGE) + 1
    assert names[names.index(PACKAGE) + 1:] == [
        "DE4SDV_EEArchitectureVariabilityConfiguration",
        "DE4SDV_EEArchitectureVerificationEvidence",
    ]
    assert names.count(PACKAGE) == 1
    assert re.search(rf"\bpackage\s+{PACKAGE}\s*\{{", _code())


def test_the_header_records_decisions_alternatives_and_non_claims():
    raw_header = _raw().split("\npackage ", 1)[0]
    header = _flat(re.sub(r"(?m)^\s*(?:/\*+|\*/|\*)\s?", " ", raw_header))
    for phrase in (
        "INC-EE-001, phase 8 (second package): the software realization of the vehicle network.",
        "owner decisions of 2026-11-26",
        "the startup identity readback decision of 2026-11-29",
        "Actuation output contract (owner decision of 2026-11-29)",
        "Local node-level HAL boundary (owner decision of 2026-11-29)",
        "without altering DE4SDV_SDVPlatformStack",
        "ALT-EE-SW-STACKHAL-001",
        "ALT-EE-SW-SPEEDLOOP-001",
        "SoftwareToNodeAssignment",
        "deployedTo stays retired",
        "eeOtherZoneController",
        "eeSensorDataOutOfScope",
        "structural responsibility or placement relation only, no deployment, execution, scheduling, safety isolation or runtime claim",
    ):
        assert phrase in header, phrase


def test_the_package_imports_compute_nodes_and_never_redeclares_them():
    body = _package_body()
    imports = re.findall(r"(?m)^\s*private\s+import\s+([^;]+);", body)
    for required in (
        "DE4SDV_TraceVocabulary::PhysicalAllocationElement",
        "DE4SDV_TraceVocabulary::SoftwareToNodeAssignment",
        "DE4SDV_SDVPlatformStack::OSPlatformLayer",
        "DE4SDV_SDVPlatformStack::EclipseSCORE",
        "DE4SDV_DriverAssistancePhysicalSoftwareRealization::DrivingCommandEventPayload",
        "DE4SDV_DriverAssistancePhysicalSoftwareRealization::DrivingCommandEventOut",
        f"{EE_PACKAGE}::{PHYSICAL_SYSTEM_USAGE}",
        "DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_Acceleration",
        "DE4SDV_VSS_Extensions::Vehicle_ADAS_Driving_Command_SteeringAngle",
    ):
        assert required in imports, required
    assert not any("ComputeNodeAllocationElement" in imp or "VehicleComputeNode" in imp for imp in imports)
    assert "ComputeNodeAllocationElement" not in body
    assert "VehicleComputeNode" not in body
    assert "deployedTo" not in body


def test_the_four_software_elements_are_the_only_physical_allocation_elements():
    body = _package_body()
    part_defs = re.findall(r"(?m)^\s*part\s+def\s+(\w+)(?:\s*:>\s*([^{;]+))?\s*\{", body)
    names = [name for name, _ in part_defs]
    assert names == NOT_ELEMENTS[:len(LAYERS_AND_HALS)] + ELEMENT_DEFINITIONS + STACKS_AND_CONTEXT + [SYSTEM]
    phys = [name for name, base in part_defs if base and "PhysicalAllocationElement" in base]
    assert phys == ELEMENT_DEFINITIONS
    non_phys = [name for name, base in part_defs if not (base and "PhysicalAllocationElement" in base)]
    assert non_phys == NOT_ELEMENTS
    sys_base = dict(part_defs)[SYSTEM].strip()
    assert sys_base == "EEVehicleNetworkSystem"


def test_the_local_items_and_ports_carry_vss_typing_without_vehicle_speed():
    body = _package_body()
    item_defs = re.findall(r"(?m)^\s*item\s+def\s+(\w+)(?:\s*:>\s*(\w+))?\s*\{", body)
    assert item_defs == [
        ("EESwIdentityReady", ""),
        ("EESwActuatorMotionSetpoint", "EEActuationOutput"),
    ]
    ready_body = braced_body(body, "item def EESwIdentityReady")
    assert ready_body.strip() == "doc"
    sp_body = braced_body(body, "item def EESwActuatorMotionSetpoint :> EEActuationOutput")
    attrs = re.findall(r"(?m)^\s*attribute\s+(\w+)\s*:\s*(\w+)\s*;", sp_body)
    assert attrs == [
        ("eeSwSteeringAngleSignal", "Vehicle_ADAS_Driving_Command_SteeringAngle"),
        ("eeSwAccelerationSignal", "Vehicle_ADAS_Driving_Command_Acceleration"),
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
    header = re.search(rf"(?m)^\s*(part\s+def\s+{definition}\b[^{{]*)", body)
    assert header, definition
    pbody = braced_body(body, header.group(1).strip())
    found = re.findall(r"(?m)^\s*port\s+(\w+)\s*:\s*(\w+)\s*;", pbody)
    assert found == PORTS[definition], definition


@pytest.mark.parametrize("container", list(CONTAINER_PARTS))
def test_each_container_holds_exactly_its_parts_binds_and_connections(container):
    body = _package_body()
    header = re.search(rf"(?m)^\s*(part\s+def\s+{container}\b[^{{]*)", body)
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
    assert total_conns == 22

    total_binds = 0
    for container, binds in BINDS.items():
        for outer_port, inner_ref in binds:
            total_binds += 1
            inner_part, inner_port = inner_ref.split(".")
            outer_ptype = port_type_of[container][outer_port]
            inner_ptype = port_type_of[part_type_of[container][inner_part]][inner_port]
            assert outer_ptype == inner_ptype, (container, outer_port, outer_ptype, inner_ref, inner_ptype)
    assert total_binds == 14


def test_central_stack_uses_main_side_platform_layers_and_no_guest_or_bench_parts():
    body = _package_body()
    central = braced_body(body, "part def EECentralSoftwareStack")
    assert "ref part eeSwCentralOS : OSPlatformLayer;" in central
    assert "ref part eeSwCentralSCORE : EclipseSCORE;" in central
    type_refs = re.findall(r"(?m)^\s*(?:ref\s+)?(?:part|port|item)\s+\w+\s*:\s*([\w:]+)", body)
    for forbidden in ("HypervisorLayer", "AndroidHLOS", "AAOS", "Bench", "Testbed"):
        assert not any(forbidden in tref for tref in type_refs), (forbidden, type_refs)
    # Actuator context is sink-only: no feedback path from smart actuators into the vehicle network.
    assert PORTS["EESmartVehicleActuatorsContext"] == [("eeSwActuatorTargetIn", "EESwActuatorSetpointIn")]
    assert not any(src.startswith("eeSmartVehicleActuatorsContext.") for _n, src, _d in CONNECTIONS[SYSTEM])


def test_logical_to_software_allocations_cover_all_logical_and_software_elements():
    body = _package_body()
    found = re.findall(r"(?s)\ballocation\s+(\w+)\s+allocate\s+(\S+)\s+to\s+(\S+)\s*;", body)
    assert found == ALLOCATIONS
    # Every logical element of EEVehicleNetworkLogicalSystem is allocated at least once.
    logical_code = strip_comments(LOGICAL.read_text(encoding="utf-8"))
    logical_sys = braced_body(logical_code, f"part def {LOGICAL_SYSTEM} :> EEVehicleNetworkFunctionalBoundary")
    logical_parts = re.findall(r"(?m)^\s*part\s+(\w+)\s*:", logical_sys)
    allocated_sources = {src.split("::")[-1] for _name, src, _dst in found}
    assert allocated_sources == set(logical_parts)
    # Every software PhysicalAllocationElement usage carries a logical element.
    allocated_targets = [dst.split("::")[-1] for _name, _src, dst in found]
    assert allocated_targets == [
        "eeNetworkIdentityRecorderService",
        "eeNetworkGatewayService",
        "eeZoneGatewayFirmware",
        "eeActuationControlFirmware",
    ]


def test_software_to_node_assignments_target_imported_active_compute_nodes_only():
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
    # eeOtherZoneController lies on neither route (REQ-EE-003) and receives no software assignment.
    assert not any("eeOtherZoneController" in dst for _n, _s, dst in found)
    # Every assigned node exists on EEVehicleNetworkPhysicalSystem in the E/E realization package.
    ee_code = strip_comments(EE_REALIZATION.read_text(encoding="utf-8"))
    ee_sys = braced_body(ee_code, "part def EEVehicleNetworkPhysicalSystem")
    ee_parts = set(re.findall(r"(?m)^\s*part\s+(\w+)\s*:", ee_sys))
    for _n, _s, dst in found:
        assert dst.split("::")[-1] in ee_parts, dst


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
    for _alloc, _src, _dst, short_id, rec_name in found:
        rec_body = braced_body(body, f"item <'{short_id}'> {rec_name} : LogicalToSoftwareSignalMappingRecord")
        attrs = dict(re.findall(r'(?m)^\s*attribute\s*:>>\s*(\w+)\s*=\s*(".*?"|\S+)\s*;', rec_body))
        assert set(attrs) == set(RECORD_ATTRIBUTES), (short_id, set(attrs) ^ set(RECORD_ATTRIBUTES))
        assert attrs["disposition"] == "SignalMappingDisposition::candidate", short_id
        for k, v in attrs.items():
            if k != "disposition":
                assert v.startswith('"') and v.endswith('"') and len(v) > 2, (short_id, k, v)
        if short_id == "MAP-EE-SW-IDENTITY-READBACK":
            assert "no vehicle signal" in attrs["semanticSource"], short_id
        else:
            assert "Vehicle_ADAS_Driving_Command_SteeringAngle" in attrs["semanticSource"], short_id
            assert "Vehicle_ADAS_Driving_Command_Acceleration" in attrs["semanticSource"], short_id


def test_comments_and_gaps_record_settled_items_and_open_work():
    body = _package_body()
    comments = re.findall(r"(?m)^\s*comment\s+(\w+)\s+about\s+(\w+)\b", body)
    assert comments == COMMENTS
    gaps = re.findall(r"(?m)^\s*part\s+(?:<'[^']+'>\s+)?(\w+)\s*:\s*IncrementGap\s*\{", body)
    assert gaps == GAPS
    # No short names on phase 8 realization gaps (matches E/E realization convention).
    assert not re.search(r"part\s+<'[^']+'>\s+gapEESw", body)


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

    # Matrix view structure and GRID_METADATA registration.
    mat = braced_body(body, "view eeSoftwarePhysicalLogicalMappingView : MVD::MatrixView")
    assert "includeReferenceElements = true;" in mat
    assert "representation = Rep::name;" in mat
    assert "SysideViews::MatrixTraceabilityDirection::row2col;" in mat
    import scripts.render_grid_csv as render_grid_csv
    assert "matrix-eeSoftwarePhysicalLogicalMappingView" in render_grid_csv.GRID_METADATA

    # Exchange path view exposes all 22 connections and renders as interconnection diagram.
    exch = braced_body(body, "view eeSoftwareExchangePathView")
    assert "attribute depth = -1;" in exch
    assert "attribute showAnnotationRows = false;" in exch
    assert "render asInterconnectionDiagram;" in exch
    for container, conns in CONNECTIONS.items():
        for cname, _src, _dst in conns:
            assert f"::{cname};" in exch, (container, cname)


def test_no_text_carries_banned_words_clause_numbers_approval_claims_or_private_tokens():
    raw = _raw()
    guide_sw = _guide_section(_guide())
    for label, text in ((MODEL.name, raw), ("guide Phase 8 software section", guide_sw)):
        assert not PAST_BEHAVIOR.findall(text), (label, PAST_BEHAVIOR.findall(text))
        assert not CLAUSE_NUMBER.findall(text), (label, CLAUSE_NUMBER.findall(text))
        assert not re.search(r"\b[123][ab]\b", text), (label, "chat option code leaked")
        for sentence in re.split(r"(?<=[.;:])\s+", _flat(re.sub(r"(?m)^\s*\*\s?", " ", text))):
            if "no " in sentence.lower() or "never" in sentence.lower() or "neither" in sentence.lower():
                continue
            assert not APPROVAL.search(sentence), (label, sentence)
        words = re.findall(r"[A-Za-z0-9_]+", text.lower())
        for n in range(1, 6):
            for i in range(len(words) - n + 1):
                ng = " ".join(words[i:i + n])
                assert hashlib.sha256(ng.encode()).hexdigest() not in PRIVATE_SHA256, (label, ng)


def test_the_package_declares_no_name_that_another_model_package_declares():
    decl = re.compile(
        r"(?m)^\s*(?:(?:ref\s+)?part|port|item|attribute|connection|allocation|comment|concern|view|viewpoint)"
        r"(?:\s+def)?\s+(?:<'[^']+'>\s+)?(\w+)\b"
    )
    declared = set(decl.findall(_package_body()))
    # Skip generic stakeholder usage names and Syside view option attributes.
    declared -= {
        "systemArchitect", "softwareDeveloper", "verificationEngineer", "systemsEngineer",
        "depth", "showAnnotationRows",
    }
    assert len(declared) >= 140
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

    assert trace.EE_SW == MODEL
    assert trace.GOVERNED[trace.EE_SW] == (trace.PHYSICAL, set(ELEMENT_DEFINITIONS))
    assert trace.NOT_ENDPOINTS[trace.EE_SW] == set(NOT_ELEMENTS)
    assert trace.ALLOCATION_FILES[trace.EE_SW] == (
        (trace.EE_SW, trace.EE_L, trace.EE_P),
        {(trace.LOGICAL, trace.PHYSICAL): len(ALLOCATIONS)},
        {
            "SystemToSoftwareSignalMappingCandidate": len(MAPPINGS),
            "SoftwareToNodeAssignment": len(NODE_ASSIGNMENTS),
        },
        (trace.LOGICAL, trace.PHYSICAL),
    )
    assert trace.LINEAGE_FILES.index(trace.EE_SW) == trace.LINEAGE_FILES.index(trace.EE_P) + 1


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
        "EENetworkIdentityRecorderService",
        "EENetworkGatewayService",
        "EEZoneGatewayFirmware",
        "EEActuationControlFirmware",
        "OSPlatformLayer",
        "EclipseSCORE",
        "EEEmbeddedRuntimeLayer",
        "EECentralNetworkHAL",
        "EEZoneNetworkHAL",
        "EEActuationNetworkHAL",
        "EEActuationOutputHAL",
        "EESwActuatorMotionSetpoint",
        "eeOtherZoneController",
        "gapEESwRuntimeNotSelected",
        "gapEESwImplementationOpen",
        "tests/test_ee_architecture_physical_software_realization.py",
    ):
        assert token in section, token
    flat = _flat(guide)
    assert flat.count(GUIDE_STATUS) == 1
    nxt = _flat(guide.split("## Next obligation and execution limits", 1)[1].split("\n## ", 1)[0])
    assert nxt.count(GUIDE_NEXT) == 1
    assert flat.count("The next model obligation is") == 1
    check = _flat(guide.split("## Check the framing change", 1)[1])
    assert "tests/test_ee_architecture_physical_software_realization.py" in check

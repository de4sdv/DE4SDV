"""Content, structural, grammar, acyclicity, and isolation pins for INC-ODD-001 Phase 6.

INC-ODD-001 Phase 6 decomposes the runtime Operational Design Domain (ODD)
compliance monitor into seven plain SysML v2 functions in one acyclic composite
flow, allocates eleven of thirteen Phase 5 requirements across eighteen untyped
allocations, defines the four-state fail-closed compliance state machine,
models the seven-participant system process over the Phase 2 operational
context, and declares five conceptual ISQ boundary interfaces with zero VSS
typing and zero flow to the protected AEBS path.

These tests read SysML text and repository scripts; semantic validation and
SVG rendering belong to licensed SysIDE.
"""

from __future__ import annotations

import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest
from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import check_naming, check_prose_clarity  # noqa: E402

MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
ODD_DIR = ROOT / "textual-notation-of-model/packages/features/odd"
FRAMING = ODD_DIR / "odd_monitoring_framing.sysml"
OPERATIONAL_CONTEXT = ODD_DIR / "odd_monitoring_operational_context.sysml"
NEEDS_REQUIREMENTS = ODD_DIR / "odd_monitoring_needs_requirements.sysml"
MODEL = ODD_DIR / "odd_monitoring_functional_architecture.sysml"
GUIDE = ROOT / "docs/guides/odd-monitoring-increment.md"

PACKAGE = "DE4SDV_ODDMonitoringFunctionalArchitecture"
FLOW = "ODDMonitoringFunctionalFlow"
FLOW_USAGE = "oddMonitoringFunctionalFlow"
PROCESS = "ODDMonitoringSystemProcess"
PROCESS_USAGE = "oddMonitoringSystemProcess"
CONTEXT_USAGE = "oddMonitoringOperationalContext"
CONTEXT_FUNCTION_ROOT = "ODDMonitoringContextFunction"
STATE_DEF = "ODDMonitorComplianceStates"
BOUNDARY = "ODDComplianceMonitorFunctionalBoundary"

ENUMS = {
    "ODDEngagementGateKind": ["permit", "inhibit", "controlledDisengage"],
    "ODDStatusCause": [
        "nominalInsideEnvelope",
        "approachingZoneBoundary",
        "outsideRoadwayClass",
        "outsideLaneMarkings",
        "outsideAuthorizedZone",
        "outsidePrecipitation",
        "outsideVisibility",
        "outsideIllumination",
        "outsideEgoSpeed",
        "observationInvalid",
        "observationStale",
        "startupWarmup",
        "awaitingDriverRequest",
    ],
}

INTERNAL_ITEMS = {
    "ODDProjectedRulesetBounds": [
        ("allowedRoadwayClasses", "RoadwayClass[1..*]"),
        ("allowedLaneMarkingStates", "LaneMarkingState[1..*]"),
        ("allowedZoneStatuses", "OperationalZoneStatus[1..*]"),
        ("allowedPrecipitations", "PrecipitationClass[1..*]"),
        ("allowedIlluminations", "IlluminationClass[1..*]"),
        ("requiredPerceptionHealth", "PerceptionInputHealth"),
        ("minVisibilityRange", "ISQ::LengthValue"),
        ("maxEgoSpeed", "ISQ::SpeedValue"),
        ("freshnessCeiling", "ISQ::DurationValue"),
        ("recoveryWindowMinimum", "ISQ::DurationValue"),
        ("recoveryWindowMaximum", "ISQ::DurationValue"),
    ],
    "ODDElementIdentityReport": [],
    "ODDMonitorRunIdentityRecord": [],
    "ODDSupervisedCODSample": [
        ("freshValid", "Boolean"),
        ("observationAge", "ISQ::DurationValue"),
        ("invalidSample", "Boolean"),
        ("streamSilent", "Boolean"),
    ],
    "ODDComplianceAssessment": [
        ("complianceState", "ODDComplianceState"),
        ("cause", "ODDStatusCause"),
        ("evaluationTime", "ISQ::DurationValue"),
        ("startupRecoveryComplete", "Boolean"),
    ],
    "ODDDisengagementOrder": [
        ("exitConditionTriggered", "Boolean"),
        ("cause", "ODDStatusCause"),
        ("triggerTime", "ISQ::DurationValue"),
    ],
    "ODDGateDecisionEvent": [
        ("gateKind", "ODDEngagementGateKind"),
        ("cause", "ODDStatusCause"),
        ("eventTime", "ISQ::DurationValue"),
    ],
}

FUNCTIONS = {
    "oddLoadProjectedODDRuleset": "ODDLoadProjectedODDRuleset",
    "oddRecordMonitorRunIdentity": "ODDRecordMonitorRunIdentity",
    "oddSuperviseCODObservations": "ODDSuperviseCODObservations",
    "oddEvaluateCODCompliance": "ODDEvaluateCODCompliance",
    "oddTriggerControlledDisengagement": "ODDTriggerControlledDisengagement",
    "oddGateHighwayEngagement": "ODDGateHighwayEngagement",
    "oddPublishMonitorStatus": "ODDPublishMonitorStatus",
}

FUNCTION_PARAMETERS = {
    "ODDLoadProjectedODDRuleset": [
        ("out", "rulesetBounds", "ODDProjectedRulesetBounds"),
        ("out", "rulesetIdentityReport", "ODDElementIdentityReport"),
    ],
    "ODDRecordMonitorRunIdentity": [
        ("in", "rulesetIdentityReport", "ODDElementIdentityReport"),
        ("out", "runIdentityRecord", "ODDMonitorRunIdentityRecord"),
    ],
    "ODDSuperviseCODObservations": [
        ("in", "onboardObservation", "OnboardOperatingObservation"),
        ("in", "worldObservation", "ExternalWorldObservation"),
        ("in", "rulesetBounds", "ODDProjectedRulesetBounds"),
        ("out", "supervisedSample", "ODDSupervisedCODSample"),
    ],
    "ODDEvaluateCODCompliance": [
        ("in", "supervisedSample", "ODDSupervisedCODSample"),
        ("in", "rulesetBounds", "ODDProjectedRulesetBounds"),
        ("out", "complianceAssessment", "ODDComplianceAssessment"),
    ],
    "ODDTriggerControlledDisengagement": [
        ("in", "complianceAssessment", "ODDComplianceAssessment"),
        ("out", "disengagementOrder", "ODDDisengagementOrder"),
    ],
    "ODDGateHighwayEngagement": [
        ("in", "complianceAssessment", "ODDComplianceAssessment"),
        ("in", "disengagementOrder", "ODDDisengagementOrder"),
        ("in", "activationRequest", "AssistanceActivationRequest"),
        ("out", "gateCommand", "EngagementGateCommand"),
        ("out", "gateEvent", "ODDGateDecisionEvent"),
    ],
    "ODDPublishMonitorStatus": [
        ("in", "complianceAssessment", "ODDComplianceAssessment"),
        ("in", "gateEvent", "ODDGateDecisionEvent"),
        ("out", "statusRequest", "ODDStatusNotificationRequest"),
    ],
}

FLOW_PARAMETERS = [
    ("in", "onboardObservation", "OnboardOperatingObservation"),
    ("in", "worldObservation", "ExternalWorldObservation"),
    ("in", "activationRequest", "AssistanceActivationRequest"),
    ("out", "gateCommand", "EngagementGateCommand"),
    ("out", "statusRequest", "ODDStatusNotificationRequest"),
]

FLOWS = [
    ("oddLoadProjectedODDRuleset.rulesetIdentityReport", "oddRecordMonitorRunIdentity.rulesetIdentityReport"),
    ("oddLoadProjectedODDRuleset.rulesetBounds", "oddSuperviseCODObservations.rulesetBounds"),
    ("oddSuperviseCODObservations.supervisedSample", "oddEvaluateCODCompliance.supervisedSample"),
    ("oddLoadProjectedODDRuleset.rulesetBounds", "oddEvaluateCODCompliance.rulesetBounds"),
    ("oddEvaluateCODCompliance.complianceAssessment", "oddTriggerControlledDisengagement.complianceAssessment"),
    ("oddEvaluateCODCompliance.complianceAssessment", "oddGateHighwayEngagement.complianceAssessment"),
    ("oddTriggerControlledDisengagement.disengagementOrder", "oddGateHighwayEngagement.disengagementOrder"),
    ("oddEvaluateCODCompliance.complianceAssessment", "oddPublishMonitorStatus.complianceAssessment"),
    ("oddGateHighwayEngagement.gateEvent", "oddPublishMonitorStatus.gateEvent"),
]

SUCCESSIONS = [
    ("oddLoadProjectedODDRuleset", "oddRecordMonitorRunIdentity"),
    ("oddRecordMonitorRunIdentity", "oddSuperviseCODObservations"),
]

BINDINGS = {
    ("oddSuperviseCODObservations", "in", "onboardObservation", "onboardObservation"),
    ("oddSuperviseCODObservations", "in", "worldObservation", "worldObservation"),
    ("oddGateHighwayEngagement", "in", "activationRequest", "activationRequest"),
    ("oddGateHighwayEngagement", "out", "gateCommand", "gateCommand"),
    ("oddPublishMonitorStatus", "out", "statusRequest", "statusRequest"),
}

ALLOCATIONS = {
    "oddLoadProjectedRulesetResponsibility": (
        "reqLoadDeterministicProjectedODDRuleset",
        "oddLoadProjectedODDRuleset",
    ),
    "oddRecordMonitorRunIdentityResponsibility": (
        "reqRecordMonitorRunIdentityBeforeFirstSample",
        "oddRecordMonitorRunIdentity",
    ),
    "oddSuperviseSampleForEvaluationResponsibility": (
        "reqEvaluateCODSampleIntoMonitorStateWithin100Ms",
        "oddSuperviseCODObservations",
    ),
    "oddSuperviseDepartureSampleResponsibility": (
        "reqTriggerControlledDisengagementOnODDDeparture",
        "oddSuperviseCODObservations",
    ),
    "oddSuperviseObservationLossExitResponsibility": (
        "reqTriggerFailClosedDisengagementOnObservationLoss",
        "oddSuperviseCODObservations",
    ),
    "oddEvaluateCODSampleWithin100MsResponsibility": (
        "reqEvaluateCODSampleIntoMonitorStateWithin100Ms",
        "oddEvaluateCODCompliance",
    ),
    "oddEvaluateDepartureForDisengagementResponsibility": (
        "reqTriggerControlledDisengagementOnODDDeparture",
        "oddEvaluateCODCompliance",
    ),
    "oddEvaluateObservationLossStateResponsibility": (
        "reqTriggerFailClosedDisengagementOnObservationLoss",
        "oddEvaluateCODCompliance",
    ),
    "oddEvaluateRecoveryHysteresisResponsibility": (
        "reqRestoreEligibilityAfter3SecondsContinuousRecovery",
        "oddEvaluateCODCompliance",
    ),
    "oddTriggerDepartureDisengagementResponsibility": (
        "reqTriggerControlledDisengagementOnODDDeparture",
        "oddTriggerControlledDisengagement",
    ),
    "oddTriggerObservationLossDisengagementResponsibility": (
        "reqTriggerFailClosedDisengagementOnObservationLoss",
        "oddTriggerControlledDisengagement",
    ),
    "oddGatePermitInsideODDResponsibility": (
        "reqPermitEngagementInsideDeclaredHighwayODD",
        "oddGateHighwayEngagement",
    ),
    "oddGateInhibitOutsideODDResponsibility": (
        "reqWithholdEngagementOutsideDeclaredHighwayODD",
        "oddGateHighwayEngagement",
    ),
    "oddGateInhibitUnknownFailClosedResponsibility": (
        "reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed",
        "oddGateHighwayEngagement",
    ),
    "oddGateEmitDepartureDisengagementResponsibility": (
        "reqTriggerControlledDisengagementOnODDDeparture",
        "oddGateHighwayEngagement",
    ),
    "oddGateEmitObservationLossDisengagementResponsibility": (
        "reqTriggerFailClosedDisengagementOnObservationLoss",
        "oddGateHighwayEngagement",
    ),
    "oddGateRequireNewDriverRequestResponsibility": (
        "reqRequireNewDriverRequestAfterControlledDisengagement",
        "oddGateHighwayEngagement",
    ),
    "oddPublishMonitorStatusResponsibility": (
        "reqPublishMonitorStateAndCauseSeparatelyWithin200Ms",
        "oddPublishMonitorStatus",
    ),
}

ALLOCATION_COUNT = 18

DEFERRED_TO_PHASE_8 = {
    "reqExchangeODDMonitorOutputsOverEclipseSCORE": "REQ-ODD-009",
    "reqIssueZeroCommandsToIndependentEmergencyBrakingPath": "REQ-ODD-012",
}

ALLOCATION_GROUPS = (
    "oddRulesetAndIdentityAllocations",
    "oddObservationSupervisionAllocations",
    "oddComplianceEvaluationAllocations",
    "oddDisengagementTriggerAllocations",
    "oddEngagementGatingAllocations",
    "oddStatusPublicationAllocations",
)

GROUPED = {
    "oddRulesetAndIdentityAllocations": [
        "oddLoadProjectedRulesetResponsibility",
        "oddRecordMonitorRunIdentityResponsibility",
    ],
    "oddObservationSupervisionAllocations": [
        "oddSuperviseSampleForEvaluationResponsibility",
        "oddSuperviseDepartureSampleResponsibility",
        "oddSuperviseObservationLossExitResponsibility",
    ],
    "oddComplianceEvaluationAllocations": [
        "oddEvaluateCODSampleWithin100MsResponsibility",
        "oddEvaluateDepartureForDisengagementResponsibility",
        "oddEvaluateObservationLossStateResponsibility",
        "oddEvaluateRecoveryHysteresisResponsibility",
    ],
    "oddDisengagementTriggerAllocations": [
        "oddTriggerDepartureDisengagementResponsibility",
        "oddTriggerObservationLossDisengagementResponsibility",
    ],
    "oddEngagementGatingAllocations": [
        "oddGatePermitInsideODDResponsibility",
        "oddGateInhibitOutsideODDResponsibility",
        "oddGateInhibitUnknownFailClosedResponsibility",
        "oddGateEmitDepartureDisengagementResponsibility",
        "oddGateEmitObservationLossDisengagementResponsibility",
        "oddGateRequireNewDriverRequestResponsibility",
    ],
    "oddStatusPublicationAllocations": [
        "oddPublishMonitorStatusResponsibility",
    ],
}

STATES = [
    "oddUnknownFailClosed",
    "oddInODD",
    "oddBoundaryWarning",
    "oddOutOfODD",
]

EXPECTED_TRANSITIONS = [
    ("oddUnknownFailClosed", "oddInODD"),
    ("oddUnknownFailClosed", "oddBoundaryWarning"),
    ("oddUnknownFailClosed", "oddOutOfODD"),
    ("oddInODD", "oddBoundaryWarning"),
    ("oddInODD", "oddOutOfODD"),
    ("oddInODD", "oddUnknownFailClosed"),
    ("oddBoundaryWarning", "oddInODD"),
    ("oddBoundaryWarning", "oddOutOfODD"),
    ("oddBoundaryWarning", "oddUnknownFailClosed"),
    ("oddOutOfODD", "oddInODD"),
    ("oddOutOfODD", "oddBoundaryWarning"),
    ("oddOutOfODD", "oddUnknownFailClosed"),
]

STATE_DEPENDENCIES = {
    ("oddEvaluateCODCompliance", "oddUnknownFailClosed"),
    ("oddEvaluateCODCompliance", "oddOutOfODD"),
    ("oddGateHighwayEngagement", "oddUnknownFailClosed"),
    ("oddGateHighwayEngagement", "oddInODD"),
    ("oddGateHighwayEngagement", "oddBoundaryWarning"),
    ("oddGateHighwayEngagement", "oddOutOfODD"),
    ("oddTriggerControlledDisengagement", "oddUnknownFailClosed"),
    ("oddTriggerControlledDisengagement", "oddInODD"),
    ("oddTriggerControlledDisengagement", "oddBoundaryWarning"),
    ("oddTriggerControlledDisengagement", "oddOutOfODD"),
    ("oddPublishMonitorStatus", "oddUnknownFailClosed"),
    ("oddPublishMonitorStatus", "oddInODD"),
    ("oddPublishMonitorStatus", "oddBoundaryWarning"),
    ("oddPublishMonitorStatus", "oddOutOfODD"),
}

CONTEXT_FUNCTIONS = {
    "ODDSenseVehicleAndPerception": (
        [("out", "onboardObservation", "OnboardOperatingObservation")],
        "senseVehicleAndPerception",
    ),
    "ODDObserveExternalConditions": (
        [("out", "worldObservation", "ExternalWorldObservation")],
        "observeExternalConditions",
    ),
    "ODDRequestHighwayAssistance": (
        [("out", "activationRequest", "AssistanceActivationRequest")],
        "requestHighwayAssistance",
    ),
    "ODDCarryExchangesOverSCORE": (
        [
            ("in", "gateCommand", "EngagementGateCommand"),
            ("in", "statusRequest", "ODDStatusNotificationRequest"),
            ("out", "carriedGateCommand", "EngagementGateCommand"),
            ("out", "carriedStatusRequest", "ODDStatusNotificationRequest"),
        ],
        "carryODDExchangesOverSCORE",
    ),
    "ODDGateDriverAssistance": (
        [("in", "gateCommand", "EngagementGateCommand")],
        "gateDriverAssistance",
    ),
    "ODDPresentODDStatus": (
        [
            ("in", "statusRequest", "ODDStatusNotificationRequest"),
            ("out", "driverNotification", "DriverODDNotification"),
        ],
        "presentODDStatus",
    ),
    "ODDReceiveODDNotification": (
        [("in", "driverNotification", "DriverODDNotification")],
        "receiveODDNotification",
    ),
}

PARTICIPANTS = {
    "subjectVehicle": (
        "SubjectVehicle",
        f"{CONTEXT_USAGE}::subjectVehicle",
        {"oddSenseVehicleAndPerception": "ODDSenseVehicleAndPerception"},
    ),
    "environmentalConditionSource": (
        "EnvironmentalConditionSource",
        f"{CONTEXT_USAGE}::environmentalConditionSource",
        {"oddObserveExternalConditions": "ODDObserveExternalConditions"},
    ),
    "driver": (
        "Driver",
        f"{CONTEXT_USAGE}::driver",
        {
            "oddRequestHighwayAssistance": "ODDRequestHighwayAssistance",
            "oddReceiveODDNotification": "ODDReceiveODDNotification",
        },
    ),
    "oddComplianceMonitor": (
        "ODDComplianceMonitorSystem",
        f"{CONTEXT_USAGE}::oddComplianceMonitor",
        {},
    ),
    "scorePath": (
        "SCORECommandAndWarningPath",
        f"{CONTEXT_USAGE}::scorePath",
        {"oddCarryExchangesOverSCORE": "ODDCarryExchangesOverSCORE"},
    ),
    "driverAssistanceApplication": (
        "DriverAssistanceSystem",
        f"{CONTEXT_USAGE}::driverAssistanceApplication",
        {"oddGateDriverAssistance": "ODDGateDriverAssistance"},
    ),
    "oddStatusPresentation": (
        "ODDStatusPresentation",
        f"{CONTEXT_USAGE}::aaosSDVGuest::oddStatusPresentation",
        {"oddPresentODDStatus": "ODDPresentODDStatus"},
    ),
}

OMITTED_CONTEXT_PARTS = {"highwayCorridor", "aaosSDVGuest", "protectedAEBSPath"}

PROCESS_FLOWS = [
    ("subjectVehicle.oddSenseVehicleAndPerception.onboardObservation", "oddComplianceMonitor.oddMonitoringFunctionalFlow.onboardObservation"),
    ("environmentalConditionSource.oddObserveExternalConditions.worldObservation", "oddComplianceMonitor.oddMonitoringFunctionalFlow.worldObservation"),
    ("driver.oddRequestHighwayAssistance.activationRequest", "oddComplianceMonitor.oddMonitoringFunctionalFlow.activationRequest"),
    ("oddComplianceMonitor.oddMonitoringFunctionalFlow.gateCommand", "scorePath.oddCarryExchangesOverSCORE.gateCommand"),
    ("oddComplianceMonitor.oddMonitoringFunctionalFlow.statusRequest", "scorePath.oddCarryExchangesOverSCORE.statusRequest"),
    ("scorePath.oddCarryExchangesOverSCORE.carriedGateCommand", "driverAssistanceApplication.oddGateDriverAssistance.gateCommand"),
    ("scorePath.oddCarryExchangesOverSCORE.carriedStatusRequest", "oddStatusPresentation.oddPresentODDStatus.statusRequest"),
    ("oddStatusPresentation.oddPresentODDStatus.driverNotification", "driver.oddReceiveODDNotification.driverNotification"),
]

BOUNDARY_ITEM_SPECIALIZATIONS = {
    "ODDOnboardObservationInput": "OnboardOperatingObservation",
    "ODDExternalWorldObservationInput": "ExternalWorldObservation",
    "ODDAssistanceActivationRequestInput": "AssistanceActivationRequest",
    "ODDEngagementGateOutput": "EngagementGateCommand",
    "ODDStatusPublicationOutput": "ODDStatusNotificationRequest",
}

BOUNDARY_ITEM_ATTRIBUTES = {
    "ODDOnboardObservationInput": [
        ("egoSpeed", "ISQ::SpeedValue"),
        ("laneMarkingState", "LaneMarkingState"),
        ("perceptionHealth", "PerceptionInputHealth"),
        ("sampleTime", "ISQ::DurationValue"),
        ("sampleValid", "Boolean"),
    ],
    "ODDExternalWorldObservationInput": [
        ("roadwayClass", "RoadwayClass"),
        ("zoneStatus", "OperationalZoneStatus"),
        ("precipitation", "PrecipitationClass"),
        ("visibilityRange", "ISQ::LengthValue"),
        ("illumination", "IlluminationClass"),
        ("sampleTime", "ISQ::DurationValue"),
        ("sampleValid", "Boolean"),
    ],
    "ODDAssistanceActivationRequestInput": [
        ("activationRequested", "Boolean"),
        ("requestTime", "ISQ::DurationValue"),
    ],
    "ODDEngagementGateOutput": [
        ("gateKind", "ODDEngagementGateKind"),
        ("commandTime", "ISQ::DurationValue"),
    ],
    "ODDStatusPublicationOutput": [
        ("complianceState", "ODDComplianceState"),
        ("cause", "ODDStatusCause"),
        ("publicationTime", "ISQ::DurationValue"),
    ],
}

BOUNDARY_PORTS = {
    "ODDOnboardObservationInbound": ("in", "onboardObservation", "ODDOnboardObservationInput"),
    "ODDExternalWorldObservationInbound": ("in", "worldObservation", "ODDExternalWorldObservationInput"),
    "ODDAssistanceActivationRequestInbound": ("in", "activationRequest", "ODDAssistanceActivationRequestInput"),
    "ODDEngagementGateOutbound": ("out", "gateCommand", "ODDEngagementGateOutput"),
    "ODDStatusPublicationOutbound": ("out", "statusRequest", "ODDStatusPublicationOutput"),
}

BOUNDARY_PORT_USAGES = {
    "onboardObservationIn": "ODDOnboardObservationInbound",
    "externalWorldObservationIn": "ODDExternalWorldObservationInbound",
    "activationRequestIn": "ODDAssistanceActivationRequestInbound",
    "engagementGateOut": "ODDEngagementGateOutbound",
    "statusPublicationOut": "ODDStatusPublicationOutbound",
}

BOUNDARY_BINDINGS = [
    ("in", "onboardObservation", "onboardObservationIn.onboardObservation"),
    ("in", "worldObservation", "externalWorldObservationIn.worldObservation"),
    ("in", "activationRequest", "activationRequestIn.activationRequest"),
    ("out", "gateCommand", "engagementGateOut.gateCommand"),
    ("out", "statusRequest", "statusPublicationOut.statusRequest"),
]

TREE_VIEW = "oddMonitoringFunctionBreakdownView"
MATRIX_VIEW = "oddMonitoringRequirementFunctionMatrixView"
PROCESS_VIEW = "oddMonitoringSystemProcessView"
TABLE_VIEW = "oddMonitoringStateTableView"
INTERFACE_VIEW = "oddMonitoringFunctionalInterfaceView"
PUBLISHED_VIEWS = (TREE_VIEW, MATRIX_VIEW, PROCESS_VIEW, TABLE_VIEW, INTERFACE_VIEW)

CATALOGUE_CONCERNS = {
    "oddMonitoringFunctionsConcern": ("FunctionalBehaviorConcern", {"SystemArchitect", "VerificationEngineer"}),
    "oddMonitoringInterfaceConcern": ("FunctionalInterfaceConcern", {"SystemsEngineer", "SoftwareDeveloper"}),
}

VIEWS = {
    TREE_VIEW: (
        None,
        "asTreeDiagram",
        "SystemFunctionalBreakdownStructureViewpoint",
        [FLOW_USAGE],
        ["oddMonitoringFunctionsConcern"],
    ),
    PROCESS_VIEW: (
        "ActionFlowView",
        None,
        "SystemProcessViewpoint",
        [
            f"{PROCESS}::*",
            f"{PROCESS}::subjectVehicle::*",
            f"{PROCESS}::environmentalConditionSource::*",
            f"{PROCESS}::driver::*",
            f"{PROCESS}::oddComplianceMonitor::*",
            f"{PROCESS}::scorePath::*",
            f"{PROCESS}::driverAssistanceApplication::*",
            f"{PROCESS}::oddStatusPresentation::*",
        ],
        ["oddBoundaryObservationExchangeConcern"],
    ),
    TABLE_VIEW: (
        "TVD::TableView",
        None,
        "SystemStateViewpoint",
        [f"{STATE_DEF}::{state}" for state in STATES],
        ["oddFailClosedMonitorStateConcern"],
    ),
    INTERFACE_VIEW: (
        None,
        "asTreeDiagram",
        "SystemInterfaceDefinitionViewpoint",
        sorted(BOUNDARY_PORTS),
        ["oddMonitoringInterfaceConcern"],
    ),
}

VIEW_SETTINGS = {
    TREE_VIEW: ([], []),
    MATRIX_VIEW: (
        ["includeReferenceElements", "representation", "includeReferenceElements", "representation", "direction"],
        [],
    ),
    PROCESS_VIEW: (["showAnnotationRows", "maxCompartmentEntries"], []),
    TABLE_VIEW: (["maxRowHeight", "featureToRender", "featureToRender", "columnWidth"], ["filter @ SysML::StateUsage;"]),
    INTERFACE_VIEW: (["showAnnotationRows"], []),
}

PAST_BEHAVIOR = re.compile(
    r"(?i)\b(?:braked|stopped|rejected|detected|routed|forwarded|passed|failed|"
    r"dropped|recovered|crashed|hung|delivered)\b"
)
APPROVAL = re.compile(r"(?i)\b(?:compliant|complies|certified|homologated|type-approved|admitted)\b")
DATED = re.compile(r"(?i)\b(?:already|still|yet|today|currently|settled?)\b")
CONCEPTUAL_TECH_LEAK = re.compile(
    r"(?i)\b(?:ROS\s*2?|DDS|SOME/IP|Ethernet|CAN\s*FD|Python|C\+\+|Rust|Linux|Bazel|Podman|Docker|YAML|JSON|VSS|COVESA)\b"
)
MODE_WORD = re.compile(r"(?i)\bmodes?\b")
GENERIC_REVIEWERS = re.compile(r"(?i)(?<!open-source )\breviewers\b")


def _raw() -> str:
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(text.split())


def _direct(body: str) -> str:
    """Return text at brace depth 0 inside a braced body."""
    out: list[str] = []
    depth = 0
    for ch in body:
        if ch == "{":
            depth += 1
            out.append(ch)
        elif ch == "}":
            depth -= 1
            out.append(ch)
        elif depth == 0:
            out.append(ch)
    return "".join(out)


def _doc(declaration: str) -> str:
    match = re.search(r"\bdoc\s*/\*(.*?)\*/", braced_body(_raw(), declaration), re.S)
    assert match, f"{declaration} has no doc"
    return " ".join(re.sub(r"(?m)^\s*\*\s?", "", match.group(1)).split())


def _attributes(body: str) -> list[tuple[str, str]]:
    found = re.findall(r"\battribute\s+(\w+)\s*:\s*([\w:]+(?:\[[\d.*]+\])?)\s*;", body)
    assert len(re.findall(r"\battribute\b", body)) == len(found), f"unparsed attribute in {body!r}"
    return found


def _requirements() -> list[tuple[str, str, str]]:
    code = strip_comments(NEEDS_REQUIREMENTS.read_text(encoding="utf-8"))
    return re.findall(
        r"\brequirement\s+<'((?:REQ-ODD-)\d+)'>\s+(\w+)\s*:\s*(FunctionalRequirementCandidate|RequirementCandidate)\s*\{",
        code,
    )


def _header() -> str:
    raw = _raw().split(f"package {PACKAGE}", 1)[0]
    return " ".join(re.sub(r"(?m)^\s*(?:/\*+|\*+/|\*)\s?", "", raw).split())


def _all_prose_blocks() -> list[str]:
    raw = _raw()
    blocks = [
        " ".join(re.sub(r"(?m)^\s*\*\s?", "", m.group(1)).split())
        for m in re.finditer(r"/\*(.*?)\*/", raw, re.S)
    ]
    blocks.extend(m.group(1).strip() for m in re.finditer(r"//([^\n]*)", raw))
    return [b for b in blocks if b]


def test_the_charter_includes_the_phase_6_package() -> None:
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    charter = braced_body(framing, "item oddMonitoringCharter : IncrementCharter")
    artifacts = re.findall(r'"(\w+)"', re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S).group(1))
    assert artifacts.index(PACKAGE) == artifacts.index("DE4SDV_ODDMonitoringNeedsRequirements") + 1
    assert artifacts.count(PACKAGE) == 1
    assert re.search(rf"(?m)^package\s+{PACKAGE}\s*\{{", _code())
    assert len(re.findall(r"(?m)^package\s+\w+", _code())) == 1


def test_the_package_declares_seven_plain_functions_enums_and_internal_items() -> None:
    code = _code()
    assert f"package {PACKAGE} {{" in code
    for retired in (
        "AllocatableFunction",
        "LogicalAllocationElement",
        "PhysicalAllocationElement",
        "ComputeNodeAllocationElement",
    ):
        assert retired not in code, f"retired marker {retired} must not appear (ADR 0028)"

    enums = re.findall(r"(?m)^  enum def (\w+)\s*\{", code)
    assert enums == list(ENUMS)
    for enum_name, expected_literals in ENUMS.items():
        body = braced_body(code, f"enum def {enum_name}")
        literals = re.findall(r"(?m)^\s*(\w+)\s*;", body)
        assert literals == expected_literals, enum_name
        assert _doc(f"enum def {enum_name}")

    items = re.findall(r"(?m)^  item def (\w+)\s*\{", code)
    assert items == list(INTERNAL_ITEMS)
    for item_name, attrs in INTERNAL_ITEMS.items():
        body = braced_body(code, f"item def {item_name}")
        assert _attributes(body) == attrs, item_name
        if item_name == "ODDSupervisedCODSample":
            assert re.findall(r"\bitem\s+(\w+)\s*:\s*([\w:]+)\s*;", body) == [
                ("codSample", "OperationalDomainSample")
            ]
            assert len(re.findall(r"\bitem\b", body)) == 1
        else:
            assert not re.search(r"\bitem\b", body), f"{item_name}: unexpected nested item"
        assert _doc(f"item def {item_name}")

    plain_defs = re.findall(r"(?m)^  action def (\w+)\s*\{", code)
    assert [name for name in plain_defs if name in FUNCTIONS.values()] == list(FUNCTIONS.values())
    assert set(plain_defs) == {CONTEXT_FUNCTION_ROOT, FLOW, PROCESS, *FUNCTIONS.values()}
    all_specialized = dict(re.findall(r"\baction\s+def\s+(\w+)\s*:>\s*([^{;]+?)\s*\{", code))
    assert all_specialized == {name: CONTEXT_FUNCTION_ROOT for name in CONTEXT_FUNCTIONS}

    for fn_def in FUNCTIONS.values():
        raw_body = braced_body(code, f"action def {fn_def}")
        assert "{" not in raw_body, f"{fn_def}: leaf function owns no nested block"
        params = re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", raw_body)
        assert params == FUNCTION_PARAMETERS[fn_def], fn_def
        assert len(re.findall(r"\b(?:in|out|inout)\b", raw_body)) == len(params), (
            f"{fn_def}: every directed feature must be a pinned parameter"
        )
        doc = _doc(f"action def {fn_def}")
        assert "REQ-ODD-" not in doc, f"{fn_def}: no inline REQ-ODD- citation in function doc"
    assert re.search(rf"\baction\s+{FLOW_USAGE}\s*:\s*{FLOW}\s*;", code)


def test_the_functional_flow_is_acyclic_orders_startup_and_enforces_isolation() -> None:
    body = braced_body(_code(), f"action def {FLOW}")
    direct = _direct(body)
    assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", direct) == FLOW_PARAMETERS
    assert len(re.findall(r"\b(?:in|out|inout)\b", direct)) == len(FLOW_PARAMETERS)
    assert re.findall(r"\baction\s+(\w+)\s*:\s*(\w+)\s*\{", direct) == list(FUNCTIONS.items())
    assert len(re.findall(r"\baction\b", direct)) == len(FUNCTIONS), "no stealth semicolon-only action"

    actual_flows = re.findall(r"(?m)^\s*flow\s+from\s+([\w.]+)\s+to\s+([\w.]+)\s*;\s*$", direct)
    assert actual_flows == FLOWS
    assert len(re.findall(r"\bflow\b", body)) == len(FLOWS), "only whole-line plain flows in flow body"
    assert not re.search(r"\b(?:succession|message|bind|connection|connect|interface|allocate)\b", body), (
        "no succession flow, message, bind, connection, interface or allocate in flow body"
    )
    actual_successions = re.findall(r"(?m)^\s*first\s+(\w+)\s+then\s+(\w+)\s*;\s*$", direct)
    assert actual_successions == SUCCESSIONS
    assert len(re.findall(r"\b(?:first|then)\b", body)) == 2 * len(SUCCESSIONS)

    # Exact reference-count guards on isolated functions in flow body
    assert len(re.findall(r"\boddRecordMonitorRunIdentity\b", body)) == 4
    assert len(re.findall(r"\boddPublishMonitorStatus\b", body)) == 3

    found_bindings: set[tuple[str, str, str, str]] = set()
    for fn_usage, fn_def in FUNCTIONS.items():
        fn_body = braced_body(body, f"action {fn_usage} : {fn_def}")
        for direction, param, target in re.findall(
            rf"\b(in|out)\s+(\w+)\s*=\s*{FLOW}::(\w+)\s*;", fn_body
        ):
            found_bindings.add((fn_usage, direction, param, target))
    assert found_bindings == BINDINGS

    # Combined flow + succession graph must be strictly acyclic (DAG)
    adj: dict[str, set[str]] = defaultdict(set)
    for src, dst in actual_flows:
        src_fn, dst_fn = src.split(".")[0], dst.split(".")[0]
        assert src_fn != "oddRecordMonitorRunIdentity", f"run identity recorder must not feed {dst_fn}"
        assert src_fn != "oddPublishMonitorStatus", f"status publisher must not feed {dst_fn}"
        adj[src_fn].add(dst_fn)
    for src_fn, dst_fn in actual_successions:
        adj[src_fn].add(dst_fn)

    color: dict[str, int] = {}

    def _visit(node: str) -> None:
        color[node] = 1
        for nxt in adj[node]:
            assert color.get(nxt, 0) != 1, f"directed cycle detected through {node} -> {nxt}"
            if color.get(nxt, 0) == 0:
                _visit(nxt)
        color[node] = 2

    for fn in FUNCTIONS:
        if color.get(fn, 0) == 0:
            _visit(fn)

    assert "protectedAEBSPath" not in body and "AEBS" not in body
    assert _doc(f"action def {FLOW}")


def test_eleven_requirements_allocate_across_eighteen_allocations() -> None:
    code = _code()
    raw_allocs = re.findall(
        rf"(?m)^  allocation\s+(\w+)\s+allocate\s+(\w+)\s+to\s+{FLOW}::(\w+)\s*;", code
    )
    assert len(raw_allocs) == ALLOCATION_COUNT
    assert {a: (r, f) for a, r, f in raw_allocs} == ALLOCATIONS
    assert len(re.findall(r"\ballocation\b", code)) == ALLOCATION_COUNT

    allocated: dict[str, set[str]] = {}
    for _alloc, req, fn in raw_allocs:
        allocated.setdefault(req, set()).add(fn)

    requirements = _requirements()
    assert len(requirements) == 13
    functional = [name for _, name, kind in requirements if kind == "FunctionalRequirementCandidate"]
    assert len(functional) == 10 and all(name in allocated for name in functional)
    assert {name for _, name, _ in requirements} - set(allocated) == set(DEFERRED_TO_PHASE_8)
    assert set(allocated) <= {name for _, name, _ in requirements}
    assert set().union(*allocated.values()) == set(FUNCTIONS), "every function carries a requirement"

    # Symmetry checks: pre-activation gating on oddGateHighwayEngagement; active exits share the 4-fn chain
    for pre_req in (
        "reqPermitEngagementInsideDeclaredHighwayODD",
        "reqWithholdEngagementOutsideDeclaredHighwayODD",
        "reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed",
    ):
        assert allocated[pre_req] == {"oddGateHighwayEngagement"}, pre_req
    exit_chain = {
        "oddSuperviseCODObservations",
        "oddEvaluateCODCompliance",
        "oddTriggerControlledDisengagement",
        "oddGateHighwayEngagement",
    }
    assert allocated["reqTriggerControlledDisengagementOnODDDeparture"] == exit_chain
    assert allocated["reqTriggerFailClosedDisengagementOnObservationLoss"] == exit_chain


def test_req_odd_009_and_req_odd_012_defer_to_phase_8_and_no_satisfaction() -> None:
    header = _header()
    assert "REQ-ODD-009" in header and "REQ-ODD-012" in header
    assert "Phase 7" in header and "Phase 8" in header
    code = _code()
    assert not re.search(r"\b(?:satisfy|refine)\b", code), "phase 6 asserts no satisfaction or refinement"
    req_pairs = {(s, n) for s, n, _ in _requirements()}
    for name, short in DEFERRED_TO_PHASE_8.items():
        assert not re.search(rf"\b(?:allocate|dependency|satisfy|refine)\b[^;]*\b{name}\b", code), short
        assert (short, name) in req_pairs

    raw = _raw()
    assert re.search(
        r"\bcomment\s+oddReadinessProbeDeferredToPhase8\s+about\s+asmODDDeclaredBoundsSufficientForIncrement\b",
        raw,
    )
    assert re.search(
        r"\bcomment\s+oddPhase6GapDeferrals\s+about\s+gapODDObservabilityOracleVsOnboard\b",
        raw,
    )
    deferrals_match = re.search(
        r"\bcomment\s+oddPhase6GapDeferrals\s+about\s+gapODDObservabilityOracleVsOnboard\s*/\*(.*?)\*/",
        raw,
        re.S,
    )
    assert deferrals_match
    deferrals_text = " ".join(re.sub(r"(?m)^\s*\*\s?", "", deferrals_match.group(1)).split())
    assert "Phase 10 owns static analysis and bus-trace verification of REQ-ODD-012" in deferrals_text
    assert "Option A" not in raw


@pytest.mark.parametrize("group", list(ALLOCATION_GROUPS))
def test_allocation_groups_are_ordered_and_documented(group: str) -> None:
    raw = _raw()
    assert re.search(rf"(?m)^  comment\s+{group}\b", raw), group
    alloc_section = raw.split("/* Requirement-to-function allocations (allocatedTo) */", 1)[1].split(
        "/* Phase 6 probe-sequencing and gap-deferral records */", 1
    )[0]
    names = re.findall(r"(?m)^  comment\s+(\w+)|^  allocation\s+(\w+)", alloc_section)
    order = [comment or allocation for comment, allocation in names]
    start = order.index(group)
    following = order[start + 1 :]
    end = next((n for n, name in enumerate(following) if name in ALLOCATION_GROUPS), len(following))
    assert following[:end] == GROUPED[group], group
    assert [name for name in order if name in ALLOCATION_GROUPS] == list(ALLOCATION_GROUPS)


def test_states_transitions_and_state_dependencies() -> None:
    code = _code()
    assert not re.search(r"\b(?:parallel|calc|exhibit)\b", code), "no parallel, calc or exhibit in package"
    state_body = braced_body(code, f"state def {STATE_DEF}")
    assert not re.search(
        r"\b(?:parallel|entry|do|exit|accept|perform|action|calc|exhibit)\b", state_body
    ), "no executable behaviors in state def"
    direct_states = _direct(state_body)
    assert re.findall(r"\bstate\s+(\w+)\s*\{", direct_states) == STATES
    assert len(re.findall(r"\bstate\b", direct_states)) == len(STATES)
    assert _doc(f"state def {STATE_DEF}")

    expected_literals = {
        "oddUnknownFailClosed": "unknownFailClosed",
        "oddInODD": "inODD",
        "oddBoundaryWarning": "boundaryWarning",
        "oddOutOfODD": "outOfODD",
    }
    for state in STATES:
        body = braced_body(state_body, f"state {state}")
        assert not re.search(r"\b(?:entry|do|exit|accept|perform|action)\b", body), state
        doc = _doc(f"state {state}")
        assert expected_literals[state] in doc, state
    assert "within 200 ms" in _doc("state oddBoundaryWarning")
    for eligible_state in ("oddInODD", "oddBoundaryWarning"):
        doc = _doc(f"state {eligible_state}")
        assert "(REQ-ODD-005, REQ-ODD-007)" in doc, eligible_state

    code_transitions = re.findall(r"\btransition\s+first\s+(\w+)\s+then\s+(\w+)\s*;", state_body)
    assert len(re.findall(r"\btransition\b", state_body)) == len(code_transitions) == len(EXPECTED_TRANSITIONS)
    assert code_transitions == EXPECTED_TRANSITIONS

    raw_state = braced_body(_raw(), f"state def {STATE_DEF}")
    lines = raw_state.splitlines()
    found_comments: dict[tuple[str, str], str] = {}
    i = 0
    while i < len(lines):
        m = re.match(r"^\s*transition\s+first\s+(\w+)\s+then\s+(\w+)\s*;\s*//\s*(.*)$", lines[i])
        if m:
            parts = [m.group(3).strip()]
            i += 1
            while i < len(lines) and re.match(r"^\s*//\s*(.*)$", lines[i]):
                parts.append(re.match(r"^\s*//\s*(.*)$", lines[i]).group(1).strip())
                i += 1
            found_comments[(m.group(1), m.group(2))] = " ".join(parts)
            continue
        i += 1
    assert set(found_comments) == set(EXPECTED_TRANSITIONS)
    for src in ("oddUnknownFailClosed", "oddOutOfODD"):
        for dst in ("oddInODD", "oddBoundaryWarning"):
            comment_text = found_comments[(src, dst)]
            assert "3.0 s to 3.5 s, ending with" in comment_text, (src, dst, comment_text)

    deps = set(
        re.findall(
            rf"\bdependency\s+\w+\s+from\s+{FLOW}::(\w+)\s+to\s+{STATE_DEF}::(\w+)\s*;",
            code,
        )
    )
    assert deps == STATE_DEPENDENCIES
    assert len(re.findall(r"\bdependency\b", code)) == len(STATE_DEPENDENCIES)


def test_context_functions_and_system_process_keep_aebs_isolated() -> None:
    code = _code()
    assert re.search(rf"\baction\s+def\s+{CONTEXT_FUNCTION_ROOT}\s*\{{", code)
    assert not re.search(rf"\baction\s+def\s+{CONTEXT_FUNCTION_ROOT}\s*:>", code)
    assert _doc(f"action def {CONTEXT_FUNCTION_ROOT}")

    operation = braced_body(
        strip_comments(OPERATIONAL_CONTEXT.read_text(encoding="utf-8")),
        "action def ODDMonitoringOperation",
    )
    for name, (parameters, phase_2_action) in CONTEXT_FUNCTIONS.items():
        raw_body = braced_body(code, f"action def {name} :> {CONTEXT_FUNCTION_ROOT}")
        assert "{" not in raw_body, f"{name}: context function owns no nested block"
        found_params = re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", raw_body)
        assert found_params == parameters, name
        assert len(re.findall(r"\b(?:in|out|inout)\b", raw_body)) == len(parameters), name
        phase_2 = braced_body(operation, f"action {phase_2_action}")
        assert re.findall(r"\b(in|out)\s+(\w+)\s*:\s*(\w+)\s*;", phase_2) == parameters, name
        assert _doc(f"action def {name} :> {CONTEXT_FUNCTION_ROOT}")

    body = braced_body(code, f"action def {PROCESS}")
    direct = _direct(body)
    assert re.findall(r"\bref\s+part\s+(\w+)\s*:\s*(\w+)\s*=\s*([\w:]+)\s*\{", direct) == [
        (name, typed, bound) for name, (typed, bound, _) in PARTICIPANTS.items()
    ]
    assert len(re.findall(r"\bpart\b", direct)) == len(PARTICIPANTS)
    assert not re.search(r"(?<!ref )\bpart\s+\w+", direct), "process declares no part of its own"
    assert not re.search(r"\b(?:succession|first|then|message|bind|connection|connect|interface|allocate)\b", body)
    assert "protectedAEBSPath" not in body and "ProtectedAEBSPath" not in body

    context_code = strip_comments(OPERATIONAL_CONTEXT.read_text(encoding="utf-8"))
    context_body = braced_body(context_code, f"part {CONTEXT_USAGE} : SystemContext")
    top_context_parts = dict(re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)", _direct(context_body)))
    all_context_parts = dict(re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)", context_body))
    assert set(top_context_parts) - set(PARTICIPANTS) == OMITTED_CONTEXT_PARTS
    for name, (typed, bound, functions) in PARTICIPANTS.items():
        assert all_context_parts[bound.split("::")[-1]] == typed, name
        part = braced_body(body, f"ref part {name} : {typed} = {bound}")
        assert re.findall(r"\bperform\s+action\s+(\w+)\s*:\s*(\w+)\s*;", part) == list(functions.items()), name
        if name == "oddComplianceMonitor":
            assert re.findall(r"\bperform\s+(\w+)\s*;", part) == [FLOW_USAGE]
        else:
            assert not re.search(r"\bperform\s+\w+\s*;", part), name
        assert _doc(f"ref part {name} : {typed} = {bound}")

    actual_process_flows = re.findall(r"(?m)^\s*flow\s+from\s+([\w.]+)\s+to\s+([\w.]+)\s*;\s*$", body)
    assert actual_process_flows == PROCESS_FLOWS
    assert len(re.findall(r"\bflow\b", body)) == len(PROCESS_FLOWS)
    assert not [f for f in actual_process_flows if f[0].startswith(("driverAssistanceApplication.",))], (
        "nothing flows back from driverAssistanceApplication"
    )
    assert not [
        f for f in actual_process_flows if f[0].startswith("oddStatusPresentation.") and not f[1].startswith("driver.")
    ], "status presentation sends only driver notifications to the driver"
    assert not [f for f in actual_process_flows if "oddReceiveODDNotification" in f[0]], (
        "nothing flows back from driver notification receipt"
    )
    assert re.search(rf"\baction\s+{PROCESS_USAGE}\s*:\s*{PROCESS}\s*;", code)

    proc_doc = _doc(f"action def {PROCESS}")
    for timing_token in ("100 ms", "200 ms", "300 ms", "400 ms", "3.0 s", "3.5 s", "150 m", "113 km/h", "protectedAEBSPath"):
        assert timing_token in proc_doc, f"process doc missing {timing_token!r}"
    monitor_lane_doc = _doc(
        f"ref part oddComplianceMonitor : ODDComplianceMonitorSystem = {CONTEXT_USAGE}::oddComplianceMonitor"
    )
    for token in (
        "simulation time",
        "within 200 ms after an invalid sample",
        "later than 200 ms and at most 400 ms",
        "new driver request after disengagement",
    ):
        assert token in monitor_lane_doc, f"monitor lane doc missing {token!r}"


def test_conceptual_boundary_reuses_operational_domain_and_uses_no_vss() -> None:
    code = _code()
    raw = _raw()
    assert "VSS" not in raw and "COVESA" not in raw and "DE4SDV_VSS_Extensions" not in raw
    assert "No vehicle signal specification is imported or used anywhere in this package." in _header()
    assert "private import ISQ::*;" not in code

    specializations = dict(re.findall(r"\bitem\s+def\s+(\w+)\s*:>\s*(\w+)\s*\{", code))
    assert specializations == BOUNDARY_ITEM_SPECIALIZATIONS
    for name, attrs in BOUNDARY_ITEM_ATTRIBUTES.items():
        body = braced_body(code, f"item def {name} :> {BOUNDARY_ITEM_SPECIALIZATIONS[name]}")
        assert _attributes(body) == attrs, name
        assert not re.search(r"\bitem\b", body), f"{name}: unexpected nested item"
        assert _doc(f"item def {name} :> {BOUNDARY_ITEM_SPECIALIZATIONS[name]}")

    for port, spec in BOUNDARY_PORTS.items():
        body = braced_body(code, f"port def {port}")
        assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", body) == [spec], port
        assert len(re.findall(r"\b(?:in|out|inout)\b", body)) == 1, port
        assert _doc(f"port def {port}")
    assert re.findall(r"\bport\s+def\s+(\w+)", code) == list(BOUNDARY_PORTS)

    boundary = braced_body(code, f"part def {BOUNDARY} :> ODDComplianceMonitorSystem")
    boundary_direct = _direct(boundary)
    assert re.findall(r"\bport\s+(\w+)\s*:\s*(\w+)\s*;", boundary_direct) == list(BOUNDARY_PORT_USAGES.items())
    assert len(re.findall(r"\bport\b", boundary_direct)) == len(BOUNDARY_PORT_USAGES)
    assert not re.search(r"\bpart\b", boundary), "functional boundary owns no nested parts"
    perform = braced_body(boundary, f"perform {FLOW_USAGE} : {FLOW}")
    assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*=\s*([\w.]+)\s*;", perform) == BOUNDARY_BINDINGS
    assert len(re.findall(r"\b(?:in|out|inout)\b", perform)) == len(BOUNDARY_BINDINGS)
    assert not re.search(rf"\bpart\s+\w+\s*:\s*{BOUNDARY}\b", code), "no second system usage"
    assert _doc(f"part def {BOUNDARY} :> ODDComplianceMonitorSystem")


def test_five_phase_6_views_concerns_grids_and_presentation_notes() -> None:
    code = _code()
    declared_views = re.findall(r"^\s*view\s+(\w+)\s*(?::\s*(?!>)[\w:]+)?\s*\{", code, re.M)
    assert sorted(declared_views) == sorted(PUBLISHED_VIEWS)
    assert len(declared_views) == 5

    for concern_name, (catalogue, holders) in CATALOGUE_CONCERNS.items():
        concern = braced_body(code, f"concern {concern_name} : {catalogue}")
        members = re.findall(r"\b(subject|stakeholder)\b", concern)
        assert members and members[0] == "subject"
        assert set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", concern)) == holders
        assert _doc(f"concern {concern_name} : {catalogue}")
    assert set(re.findall(r"\bconcern\s+(\w+)\s*:", code)) == set(CATALOGUE_CONCERNS)

    matrix = braced_body(code, f"view {MATRIX_VIEW} : MVD::MatrixView")
    assert re.search(r"viewpoint\s+\w+\s*:\s*SystemRequirementTraceabilityViewpoint\s*\{", matrix)
    assert re.findall(r"\bframe\s+(\w+)\s*;", braced_body(matrix, "viewpoint")) == ["oddMonitoringFunctionsConcern"]
    rows = braced_body(matrix, "view :>> rowView")
    cols = braced_body(matrix, "view :>> columnView")
    cells = braced_body(matrix, "view :>> cellView")
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", rows) == [n for _, n, _ in _requirements()]
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", cols) == [f"{FLOW_USAGE}::{f}" for f in FUNCTIONS]
    assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", cells) == [f"{PACKAGE}::*"]
    assert "MatrixTraceabilityDirection::row2col" in cells
    assert not re.search(r"\bfilter\b", matrix)

    for view_name, (view_type, render, viewpoint_def, exposes, frames) in VIEWS.items():
        header = f"view {view_name}" + (f" : {view_type}" if view_type else "")
        view = braced_body(code, header)
        assert re.search(rf"viewpoint\s+\w+\s*:\s*{viewpoint_def}\s*\{{", view), view_name
        assert re.findall(r"\bframe\s+(\w+)\s*;", braced_body(view, "viewpoint")) == frames, view_name
        assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", view) == exposes, view_name
        if render:
            assert re.findall(r"\brender\s+(\w+)\s*;", view) == [render]
        else:
            assert "render as" not in view

    for view_name, (settings, filters) in VIEW_SETTINGS.items():
        view_type = "MVD::MatrixView" if view_name == MATRIX_VIEW else VIEWS[view_name][0]
        view = braced_body(code, f"view {view_name}" + (f" : {view_type}" if view_type else ""))
        assert re.findall(r"(\w+)\s*=", view) == settings, view_name
        assert re.findall(r"\bfilter\b[^;]*;", view) == filters, view_name

    proc_view = braced_body(code, f"view {PROCESS_VIEW} : ActionFlowView")
    assert "attribute showAnnotationRows = false;" in proc_view
    assert "attribute maxCompartmentEntries = 0;" in proc_view
    iface_view = braced_body(code, f"view {INTERFACE_VIEW}")
    assert "attribute showAnnotationRows = false;" in iface_view

    table = braced_body(code, f"view {TABLE_VIEW} : TVD::TableView")
    assert "attribute :>> featureToRender = CT::declaredName;" in braced_body(table, "view State :> columnViews")
    assert "attribute :>> featureToRender = CT::documentation;" in braced_body(
        table, "view DependentFunctions :> columnViews"
    )

    from scripts.generate_view_index import KNOWN_PRESENTATION_NOTES
    from scripts.render_grid_csv import GRID_METADATA

    assert TREE_VIEW in KNOWN_PRESENTATION_NOTES
    assert PROCESS_VIEW in KNOWN_PRESENTATION_NOTES
    assert f"matrix-{MATRIX_VIEW}" in GRID_METADATA
    assert f"table-{TABLE_VIEW}" in GRID_METADATA
    for key in (f"matrix-{MATRIX_VIEW}", f"table-{TABLE_VIEW}"):
        grid = GRID_METADATA[key]
        assert not MODE_WORD.search(grid.title) and not MODE_WORD.search(grid.description), key


def test_imports_lexical_hygiene_and_cross_model_name_uniqueness() -> None:
    code = _code()
    imports = re.findall(r"(?m)^  private import ([\w:*]+);", code)
    assert imports == [
        "DE4SDV_Stakeholders::*",
        "DE4SDV_OperationalDomain::IlluminationClass",
        "DE4SDV_OperationalDomain::LaneMarkingState",
        "DE4SDV_OperationalDomain::ODDComplianceState",
        "DE4SDV_OperationalDomain::OperationalDomainSample",
        "DE4SDV_OperationalDomain::OperationalZoneStatus",
        "DE4SDV_OperationalDomain::PerceptionInputHealth",
        "DE4SDV_OperationalDomain::PrecipitationClass",
        "DE4SDV_OperationalDomain::RoadwayClass",
        "DE4SDV_ODDMonitoringFraming::ODDComplianceMonitorSystem",
        "DE4SDV_ODDMonitoringFraming::asmODDDeclaredBoundsSufficientForIncrement",
        "DE4SDV_ODDMonitoringFraming::gapODDObservabilityOracleVsOnboard",
        "DE4SDV_ODDMonitoringFraming::oddBoundaryObservationExchangeConcern",
        "DE4SDV_ODDMonitoringFraming::oddFailClosedMonitorStateConcern",
        "DE4SDV_ODDMonitoringOperationalContext::AssistanceActivationRequest",
        "DE4SDV_ODDMonitoringOperationalContext::DriverODDNotification",
        "DE4SDV_ODDMonitoringOperationalContext::EngagementGateCommand",
        "DE4SDV_ODDMonitoringOperationalContext::EnvironmentalConditionSource",
        "DE4SDV_ODDMonitoringOperationalContext::ExternalWorldObservation",
        "DE4SDV_ODDMonitoringOperationalContext::ODDStatusNotificationRequest",
        "DE4SDV_ODDMonitoringOperationalContext::ODDStatusPresentation",
        "DE4SDV_ODDMonitoringOperationalContext::OnboardOperatingObservation",
        f"DE4SDV_ODDMonitoringOperationalContext::{CONTEXT_USAGE}",
        "DE4SDV_DriverAssistanceFraming::DriverAssistanceSystem",
        "DE4SDV_DriverAssistanceOperationalContext::SCORECommandAndWarningPath",
        "DE4SDV_OperationalContext::Driver",
        "DE4SDV_OperationalContext::SubjectVehicle",
        "DE4SDV_ODDMonitoringNeedsRequirements::*",
        "ScalarValues::Boolean",
        "SAF_Viewpoints::*",
        "StandardViewDefinitions::*",
        "SysideViews::**",
        "Views::*",
    ]
    assert len(re.findall(r"\bimport\b", code)) == len(imports)

    raw = _raw()
    assert not MODE_WORD.search(raw), "use state rather than mode in Phase 6 ODD model"
    assert not re.search(r"[^\x00-\x7f]", code), "SysML code must be ASCII"
    assert check_naming.check_identifier_tokens_in_text(raw, display_path=MODEL.name, suffix=".sysml") == []
    assert check_prose_clarity.check_text(raw, path=MODEL.relative_to(ROOT).as_posix(), suffix=".sysml") == []

    prose_blocks = _all_prose_blocks()
    assert len(prose_blocks) >= 55
    for text in prose_blocks:
        assert not CONCEPTUAL_TECH_LEAK.search(text), (CONCEPTUAL_TECH_LEAK.search(text), text[:80])
        assert not PAST_BEHAVIOR.search(text), (PAST_BEHAVIOR.search(text), text[:80])
        assert not APPROVAL.search(text), (APPROVAL.search(text), text[:80])
        assert not DATED.search(text), (DATED.search(text), text[:80])
        assert not GENERIC_REVIEWERS.search(text), (GENERIC_REVIEWERS.search(text), text[:80])

    kinds = (
        r"(?:part def|item def|action def|state def|port def|enum def|part|item|action|state|port|"
        r"concern|view|dependency|allocation|comment)"
    )
    declared = set(re.findall(rf"(?m)^  {kinds}\s+(\w+)", raw))
    assert len(declared) >= 65
    assert all(name.startswith(("odd", "ODD")) for name in declared), sorted(
        name for name in declared if not name.startswith(("odd", "ODD"))
    )

    anywhere = re.compile(rf"\b(?:{kinds}|viewpoint)\s+(?:<'[^']*'>\s*)?(\w+)")
    raw_code = re.sub(r"/\*.*?\*/|//[^\n]*", "", raw.split(f"package {PACKAGE}", 1)[1], flags=re.S)
    here = set(anywhere.findall(raw_code))
    nested_odd = {name for name in here if name.startswith(("odd", "ODD"))} - declared
    taken: dict[str, list[str]] = {}
    for root in MODEL_ROOTS:
        for path in sorted(root.rglob("*.sysml")):
            if path == MODEL:
                continue
            other = strip_comments(path.read_text(encoding="utf-8"))
            for name in anywhere.findall(other):
                if name in declared:
                    taken.setdefault(name, []).append(path.name)
            for name in re.findall(rf"(?m)^  {kinds}\s+(\w+)", other):
                if name in nested_odd:
                    taken.setdefault(name, []).append(f"{path.name} (top level)")
    assert not taken, f"declared in another package too: {taken}"


def test_guide_documents_phase_6_and_advances_next_obligation_to_phase_7() -> None:
    guide = GUIDE.read_text(encoding="utf-8")
    flat = _flat(guide)
    assert guide.count("## Functional architecture (Phase 6)\n") == 1
    assert (
        guide.index("## Requirements (Phase 5)")
        < guide.index("## Functional architecture (Phase 6)")
        < guide.index("## What the framing already records as open")
    )
    link = "../../textual-notation-of-model/packages/features/odd/odd_monitoring_functional_architecture.sysml"
    assert f"]({link})" in guide.split("## Authoritative frame", 1)[1].split("\n## ", 1)[0]
    sec = guide.split("## Functional architecture (Phase 6)", 1)[1].split("\n## ", 1)[0]
    assert f"]({link})" in sec
    for token in (
        "DE4SDV_ODDMonitoringFunctionalArchitecture",
        "oddLoadProjectedODDRuleset",
        "oddRecordMonitorRunIdentity",
        "oddSuperviseCODObservations",
        "oddEvaluateCODCompliance",
        "oddTriggerControlledDisengagement",
        "oddGateHighwayEngagement",
        "oddPublishMonitorStatus",
        "REQ-ODD-009",
        "REQ-ODD-012",
        "ODDMonitorComplianceStates",
        "ODDMonitoringSystemProcess",
        "ODDComplianceMonitorFunctionalBoundary",
    ):
        assert token in sec, token

    assert (
        "**Status: Phases 0 to 6 (framing, concerns, operational context, capability "
        "classification, needs, requirements and functional architecture), proposal.**"
    ) in flat
    assert "The next model obligation is **Phase 7**" in flat
    assert "The next model obligation is **Phase 6**" not in flat
    assert "tests/test_odd_monitoring_functional_architecture.py" in guide

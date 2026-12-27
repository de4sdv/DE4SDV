"""Content pins for the driver-assistance physical/software realization (phase 8), not semantic validation.

INC-DRIVING-002 phase 8 places the four logical elements of phase 7 on software: the candidate, VisionPilot at
014e0e7a, stays one process and becomes an Eclipse S-CORE application through a DE4SDV S-CORE interface module (the
owner's choice of 2026-11-15); the identity recorder is an S-CORE application of its own beside it. Method Check holds
the DefinePhysicalRealization rule (each logical element allocated to a physical element; advisory, each physical
element carries one, each crossing has a signal mapping and each record names its semantic source). These pins hold
what the phase settled on top of it:

- topology: two upstream modules (the perception and fusion, the safety guardian's planner) and three DE4SDV modules
  (camera interface, vehicle interface, warning request publisher) of one process, plus the recording application,
  are the six physical elements; the warning requester and the driving commander share the planner
  (gapNoSeparateEmergencyFunction);
- the S-CORE path and the AAOS SDV stay outside the candidate: the actuation adapter, the gateway processes, the
  guests and the warning presentation are context realizations, typed by no kernel class;
- the actuation adapter rejects a detected failed command and applies nothing in its place, and has no stop response;
  by the adapter counting decision of 2026-11-18 it counts from the last received command whose check value holds,
  so that one lost or late command, or one whose corruption the check value detects, does not make the later valid
  commands fail; a command before the first world snapshot, or with an issue time that is not a finite number, is
  rejected as a delay;
- the clock and the three hosts are INC-DRIVING-001's decisions of 2026-11-08 and 2026-11-09, carried over;
- the simulator is CARLA 1.0 on Unreal Engine 5.8 (the simulator decision of 2026-11-15) and receives CARLA's
  Ackermann control, typed by the fields of its API reference, the same as in 0.9.16;
- the amendment of 2026-11-17: a fixed step of 0.05 s with the front camera at one image per 0.1 s (the step
  decision; limits once written in steps are written in simulation time), an NVIDIA RTX PRO 6000 for the simulator
  host (the simulator host decision), and the candidate's own visualization drawn by a DE4SDV visualization recorder
  in its process, an observer of System 2 and no module of the loop that goes only into the bench's recording and is
  not the driver's display (the visualization decision); its readiness probe found the command a few milliseconds
  later with the recorder on, 0.8 ms over the probe's bound, and the owner kept the recorder in every run with the
  delay stated;
- VSS only at the ports: the command, the speed and the warning request; the 0.2 s share of REQ-DRIVING-042 is divided
  0.1 s for the path and 0.1 s for the presentation;
- the two path requirements are carried by a dependency from the publishing definitions;
- one view per SAF question of the phase: the structure as a tree, the logical-to-physical mapping as a matrix, the
  S-CORE path as an interconnection of the S-CORE host, the two phase 1 concerns of the Physical domain framed there.
"""

import re
from pathlib import Path

import pytest

from driving_sources import ASSISTANCE_FRAMING as FRAMING, VERIFICATION, original_assistance_framing
from sysml_shapes import braced_body, strip_comments

ROOT = Path(__file__).resolve().parents[1]
DRIVING = ROOT / "textual-notation-of-model/packages/features/driving"
ADAS = ROOT / "textual-notation-of-model/packages/shared-assets/adas-ad"
MODEL = ADAS / "driver_assistance_physical_software_realization.sysml"
EXTENSIONS = ROOT / "textual-notation-of-model/libraries/covesa-vss-sysmlv2/DE4SDV_VSS_Extensions.sysml"
GUIDE = ROOT / "docs/guides/driver-assistance-increment.md"
UPSTREAM = DRIVING / "upstream.md"
PACKAGE = "DE4SDV_DriverAssistancePhysicalSoftwareRealization"
LOGICAL_PACKAGE = "DE4SDV_DriverAssistanceLogicalArchitecture"
LOGICAL_SYSTEM = "DriverAssistanceLogicalSystem"
IDENTITY = "DriverAssistanceSystem"
SYSTEM = "DriverAssistancePhysicalSystem"
SYSTEM_USAGE = "driverAssistancePhysicalSystem"
HOST = "DriverAssistanceSCOREHost"
HOST_USAGE = "driverAssistanceSCOREHost"
SIMULATOR_HOST = "DriverAssistanceSimulatorHost"
#: the guest host is INC-DRIVING-001's definition, imported: it owns Linux and KVM and nothing of either increment
GUEST_HOST = "AAOSGuestHost"
REALIZATION = "DriverAssistanceSoftwareRealization"
APPLICATION = "VisionPilotSCOREApplication"
ADAPTER = "DrivingCommandActuationAdapter"
PIN = "014e0e7a56ee8e597c2cab8175233f74edd9b856"
SOFTWARE = f"{SYSTEM_USAGE}::scoreHost::assistanceSoftware"
#: the same software realization as a feature chain: a mapping's port target is written through the usage, since the
#: ports are declared on the definitions and a qualified name would resolve to the definition's port
SOFTWARE_CHAIN = f"{SYSTEM_USAGE}.scoreHost.assistanceSoftware"

#: The physical element definitions -> (usage path below the software realization, the logical elements it carries).
ELEMENT_DEFINITIONS = {
    "CandidateIdentityRecordingApplication": ("identityRecording", ("identityRecorder",)),
    "SCORECameraInterface": ("visionPilotApplication::cameraInterface", ("vehicleAheadAssessor",)),
    "VisionPilotPerceptionAndFusion": ("visionPilotApplication::perceptionAndFusion", ("vehicleAheadAssessor",)),
    "VisionPilotSafetyGuardianPlanner": ("visionPilotApplication::safetyGuardianPlanner",
                                         ("warningRequester", "drivingCommander")),
    "SCOREVehicleInterface": ("visionPilotApplication::vehicleInterface", ("drivingCommander",)),
    "SCOREWarningRequestPublisher": ("visionPilotApplication::warningRequestPublisher", ("warningRequester",)),
}
LOGICAL_ELEMENTS = ("identityRecorder", "vehicleAheadAssessor", "warningRequester", "drivingCommander")
#: allocation name -> (logical element, physical usage path below the software realization)
ALLOCATIONS = {
    "recorderToIdentityRecording": ("identityRecorder", "identityRecording"),
    "assessorToCameraInterface": ("vehicleAheadAssessor", "visionPilotApplication::cameraInterface"),
    "assessorToPerceptionAndFusion": ("vehicleAheadAssessor", "visionPilotApplication::perceptionAndFusion"),
    "requesterToSafetyGuardianPlanner": ("warningRequester", "visionPilotApplication::safetyGuardianPlanner"),
    "requesterToWarningRequestPublisher": ("warningRequester", "visionPilotApplication::warningRequestPublisher"),
    "commanderToSafetyGuardianPlanner": ("drivingCommander", "visionPilotApplication::safetyGuardianPlanner"),
    "commanderToVehicleInterface": ("drivingCommander", "visionPilotApplication::vehicleInterface"),
}

#: Each definition -> its ports.
PORTS = {
    "CandidateIdentityRecordingApplication": {"candidateRecordOut": "CandidateRecordEventOut"},
    "SCORECameraInterface": {"frontCameraImageIn": "FrontCameraStreamIn", "imageOut": "FrontCameraStreamOut"},
    "VisionPilotPerceptionAndFusion": {"imageIn": "FrontCameraStreamIn", "assessmentOut": "AssessmentResultOut"},
    "VisionPilotSafetyGuardianPlanner": {"assessmentIn": "AssessmentResultIn", "vehicleSpeedIn": "VehicleSpeedSampleIn",
                                         "planOut": "PlannedCommandOut", "plannedWarningsOut": "PlannedWarningsOut"},
    "SCOREVehicleInterface": {"vehicleSpeedIn": "VehicleSpeedSampleIn", "vehicleSpeedOut": "VehicleSpeedSampleOut",
                              "planIn": "PlannedCommandIn", "candidateRecordIn": "CandidateRecordEventIn",
                              "drivingCommandOut": "DrivingCommandEventOut"},
    "SCOREWarningRequestPublisher": {"plannedWarningsIn": "PlannedWarningsIn",
                                     "warningRequestOut": "WarningRequestEventOut"},
    APPLICATION: {"frontCameraImageIn": "FrontCameraStreamIn", "vehicleSpeedIn": "VehicleSpeedSampleIn",
                  "candidateRecordIn": "CandidateRecordEventIn", "drivingCommandOut": "DrivingCommandEventOut",
                  "warningRequestOut": "WarningRequestEventOut"},
    REALIZATION: {"frontCameraImageIn": "FrontCameraStreamIn", "vehicleSpeedIn": "VehicleSpeedSampleIn",
                  "drivingCommandOut": "DrivingCommandEventOut", "warningRequestOut": "WarningRequestEventOut"},
    ADAPTER: {"drivingCommandIn": "DrivingCommandEventIn", "simulationClockIn": "SimulationClockIn",
              "vehicleSpeedIn": "VehicleSpeedSampleIn", "ackermannControlOut": "AckermannControlOut"},
    "DriverAssistanceSimulationServer": {"frontCameraStreamOut": "FrontCameraStreamOut",
                                         "vehicleSpeedOut": "VehicleSpeedSampleOut",
                                         "simulationClockOut": "SimulationClockOut",
                                         "ackermannControlIn": "AckermannControlIn"},
    HOST: {"frontCameraImageIn": "FrontCameraStreamIn", "vehicleSpeedIn": "VehicleSpeedSampleIn",
           "simulationClockIn": "SimulationClockIn", "adapterVehicleSpeedIn": "VehicleSpeedSampleIn",
           "ackermannControlOut": "AckermannControlOut", "warningRequestOut": "WarningRequestEventOut"},
    SIMULATOR_HOST: {"frontCameraStreamOut": "FrontCameraStreamOut", "vehicleSpeedOut": "VehicleSpeedSampleOut",
                     "simulationClockOut": "SimulationClockOut", "ackermannControlIn": "AckermannControlIn"},
    "DriverAssistanceSDVCoreGuest": {"someIpIn": "WarningRequestEventIn", "topicOut": "DataTunnelPort"},
    "DriverAssistanceIVIGuest": {"topicIn": "DataTunnelPort"},
    "CollisionWarningPresentationApplication": {"warningRequestIn": "WarningRequestEventIn"},
}
GATEWAY_PROCESSES = ("gatewayd", "someipd")
GATEWAY_PORTS = {"warningRequestIn": "WarningRequestEventIn", "warningRequestOut": "WarningRequestEventOut"}
#: port definition -> (direction, item, item type); one pair per item, whatever hop carries it
PORT_ITEMS = {
    "FrontCameraStreamOut": ("out", "frontCameraImage", "FrontCameraImage"),
    "FrontCameraStreamIn": ("in", "frontCameraImage", "FrontCameraImage"),
    "VehicleSpeedSampleOut": ("out", "vehicleSpeed", "VehicleSpeedSamplePayload"),
    "VehicleSpeedSampleIn": ("in", "vehicleSpeed", "VehicleSpeedSamplePayload"),
    "AssessmentResultOut": ("out", "assessment", "VehicleAheadAssessment"),
    "AssessmentResultIn": ("in", "assessment", "VehicleAheadAssessment"),
    "PlannedCommandOut": ("out", "plannedCommand", "DrivingCommand"),
    "PlannedCommandIn": ("in", "plannedCommand", "DrivingCommand"),
    "PlannedWarningsOut": ("out", "plannedWarnings", "PlannedWarnings"),
    "PlannedWarningsIn": ("in", "plannedWarnings", "PlannedWarnings"),
    "DrivingCommandEventOut": ("out", "drivingCommand", "DrivingCommandEventPayload"),
    "DrivingCommandEventIn": ("in", "drivingCommand", "DrivingCommandEventPayload"),
    "WarningRequestEventOut": ("out", "warningRequest", "WarningRequestEventPayload"),
    "WarningRequestEventIn": ("in", "warningRequest", "WarningRequestEventPayload"),
    "CandidateRecordEventOut": ("out", "candidateRecord", "CandidateIdentityRecord"),
    "CandidateRecordEventIn": ("in", "candidateRecord", "CandidateIdentityRecord"),
    "AckermannControlOut": ("out", "ackermannControl", "SimulatorAckermannControl"),
    "AckermannControlIn": ("in", "ackermannControl", "SimulatorAckermannControl"),
}
#: the payloads this phase types, each a realization of a phase 2 item -> (base item, attribute -> type)
PAYLOADS = {
    "VehicleSpeedSamplePayload": ("VehicleSpeed", {"speed": "Vehicle_Speed", "sampleTime": "Real"}),
    "DrivingCommandEventPayload": ("DrivingCommand", {
        "acceleration": "Vehicle_ADAS_Driving_Command_Acceleration",
        "steeringAngle": "Vehicle_ADAS_Driving_Command_SteeringAngle", "issueTime": "Real",
        "sequenceCount": "Natural", "checkValue": "Natural"}),
    "WarningRequestEventPayload": ("WarningRequest", {"requested": "Vehicle_ADAS_AEBS_DriverWarning_IsActive",
                                                      "issueTime": "Real"}),
}
#: the plan's warnings as the planner hands them to the publisher: a phase 8 item, not phase 7's warning state (R7)
PLANNED_WARNINGS = {"forwardCollisionWarning": "Boolean", "emergencyBraking": "Boolean"}
VSS_IMPORTS = {
    "Vehicle_Speed": "COVESA_VSS::SignalDefinitions",
    "Vehicle_ADAS_Driving_Command_Acceleration": "DE4SDV_VSS_Extensions",
    "Vehicle_ADAS_Driving_Command_SteeringAngle": "DE4SDV_VSS_Extensions",
    "Vehicle_ADAS_AEBS_DriverWarning_IsActive": "DE4SDV_VSS_Extensions",
}
#: The fields of carla.VehicleAckermannControl in the Python API reference of CARLA 1.0 (as in 0.9.16), in its order
ACKERMANN_FIELDS = [("steer", "Real"), ("steerSpeed", "Real"), ("speed", "Real"), ("acceleration", "Real"),
                    ("jerk", "Real")]

APPLICATION_PARTS = [("cameraInterface", "SCORECameraInterface"), ("perceptionAndFusion", "VisionPilotPerceptionAndFusion"),
                     ("safetyGuardianPlanner", "VisionPilotSafetyGuardianPlanner"),
                     ("vehicleInterface", "SCOREVehicleInterface"),
                     ("warningRequestPublisher", "SCOREWarningRequestPublisher")]
#: The delegations of the candidate's process are binds, as the precedent's realization binds its own ports: the
#: S-CORE path view draws them as edges between exposed ports.
APPLICATION_BINDS = {
    ("frontCameraImageIn", "cameraInterface.frontCameraImageIn"),
    ("vehicleSpeedIn", "vehicleInterface.vehicleSpeedIn"),
    ("candidateRecordIn", "vehicleInterface.candidateRecordIn"),
    ("drivingCommandOut", "vehicleInterface.drivingCommandOut"),
    ("warningRequestOut", "warningRequestPublisher.warningRequestOut"),
}
#: The hand-offs of the candidate's process, in the order of the loop.
APPLICATION_CONNECTIONS = {
    "imageHandOff": ("cameraInterface.imageOut", "perceptionAndFusion.imageIn"),
    "assessmentHandOff": ("perceptionAndFusion.assessmentOut", "safetyGuardianPlanner.assessmentIn"),
    "vehicleSpeedHandOff": ("vehicleInterface.vehicleSpeedOut", "safetyGuardianPlanner.vehicleSpeedIn"),
    "plannedCommandHandOff": ("safetyGuardianPlanner.planOut", "vehicleInterface.planIn"),
    "plannedWarningsHandOff": ("safetyGuardianPlanner.plannedWarningsOut",
                               "warningRequestPublisher.plannedWarningsIn"),
}
REALIZATION_BINDS = {
    ("frontCameraImageIn", "visionPilotApplication.frontCameraImageIn"),
    ("vehicleSpeedIn", "visionPilotApplication.vehicleSpeedIn"),
    ("drivingCommandOut", "visionPilotApplication.drivingCommandOut"),
    ("warningRequestOut", "visionPilotApplication.warningRequestOut"),
}
REALIZATION_CONNECTIONS = {
    "candidateRecordOverSCORECommunication": ("identityRecording.candidateRecordOut",
                                              "visionPilotApplication.candidateRecordIn"),
}
HOST_BINDS = {
    ("frontCameraImageIn", "assistanceSoftware.frontCameraImageIn"),
    ("vehicleSpeedIn", "assistanceSoftware.vehicleSpeedIn"),
    ("simulationClockIn", "actuationAdapter.simulationClockIn"),
    ("adapterVehicleSpeedIn", "actuationAdapter.vehicleSpeedIn"),
    ("ackermannControlOut", "actuationAdapter.ackermannControlOut"),
    ("warningRequestOut", "scoreServices.someipd.warningRequestOut"),
}
HOST_CONNECTIONS = {
    "drivingCommandOverSCORECommunication": ("assistanceSoftware.drivingCommandOut", "actuationAdapter.drivingCommandIn"),
    "warningRequestOverSCORECommunication": ("assistanceSoftware.warningRequestOut",
                                             "scoreServices.gatewayd.warningRequestIn"),
    "warningRequestOverGatewayIPC": ("scoreServices.gatewayd.warningRequestOut", "scoreServices.someipd.warningRequestIn"),
}
SIMULATOR_HOST_CONNECTIONS = {
    "frontCameraStreamDelegation": ("carlaServer.frontCameraStreamOut", "frontCameraStreamOut"),
    "vehicleSpeedDelegation": ("carlaServer.vehicleSpeedOut", "vehicleSpeedOut"),
    "simulationClockDelegation": ("carlaServer.simulationClockOut", "simulationClockOut"),
    "ackermannControlDelegation": ("ackermannControlIn", "carlaServer.ackermannControlIn"),
}
SYSTEM_CONNECTIONS = {
    "frontCameraStreamOverBenchNetwork": ("simulatorHost.frontCameraStreamOut", "scoreHost.frontCameraImageIn"),
    "vehicleSpeedOverBenchNetwork": ("simulatorHost.vehicleSpeedOut", "scoreHost.vehicleSpeedIn"),
    "vehicleSpeedToActuationOverBenchNetwork": ("simulatorHost.vehicleSpeedOut", "scoreHost.adapterVehicleSpeedIn"),
    "simulationClockOverBenchNetwork": ("simulatorHost.simulationClockOut", "scoreHost.simulationClockIn"),
    "ackermannControlOverBenchNetwork": ("scoreHost.ackermannControlOut", "simulatorHost.ackermannControlIn"),
    "warningRequestOverSOMEIPAcrossVXLANSegment": ("scoreHost.warningRequestOut", "sdvCoreGuest.someIpIn"),
    "warningRequestTopicOverDataTunnelAcrossVMs": ("sdvCoreGuest.topicOut", "iviGuest.topicIn"),
}
SDV_CORE_GUEST_BINDS = {("sdvCore", "sdvMiddleware"), ("someIpIn", "sdvCore.someIp.someIpPort"),
                        ("topicOut", "sdvCore.dataTunnel.topicSubscribePort")}
SDV_CORE_GUEST_CONNECTIONS = {("sdvCore.someIp.topicPublishOut", "sdvCore.dataTunnel.topicPublishPort")}
IVI_GUEST_BINDS = {("topicIn", "sdvGateway.dataTunnelPort")}
IVI_GUEST_CONNECTIONS = {("sdvGateway.clientPort", "warningPresentation.warningRequestIn")}

#: signal mapping -> (logical element, target port path below the software realization, record short name)
SIGNAL_MAPPINGS = {
    "cameraImageIngressMapping": ("vehicleAheadAssessor", "visionPilotApplication::cameraInterface::frontCameraImageIn",
                                  "MAP-DRIVING-DA-CAMERA-IMAGE"),
    "vehicleSpeedIngressMapping": ("drivingCommander", "visionPilotApplication::vehicleInterface::vehicleSpeedIn",
                                   "MAP-DRIVING-DA-VEHICLE-SPEED"),
    "vehicleAheadAssessmentMapping": ("vehicleAheadAssessor",
                                      "visionPilotApplication::perceptionAndFusion::assessmentOut",
                                      "MAP-DRIVING-DA-ASSESSMENT"),
    "plannedWarningsMapping": ("warningRequester",
                               "visionPilotApplication::safetyGuardianPlanner::plannedWarningsOut",
                               "MAP-DRIVING-DA-PLANNED-WARNINGS"),
    "plannedCommandMapping": ("drivingCommander", "visionPilotApplication::safetyGuardianPlanner::planOut",
                              "MAP-DRIVING-DA-PLAN"),
    "drivingCommandMapping": ("drivingCommander", "visionPilotApplication::vehicleInterface::drivingCommandOut",
                              "MAP-DRIVING-DA-COMMAND"),
    "warningRequestMapping": ("warningRequester",
                              "visionPilotApplication::warningRequestPublisher::warningRequestOut",
                              "MAP-DRIVING-DA-WARNING-REQUEST"),
    "candidateRecordMapping": ("identityRecorder", "identityRecording::candidateRecordOut",
                               "MAP-DRIVING-DA-CANDIDATE-RECORD"),
}
RECORD_ATTRIBUTES = ("semanticSource", "softwareContractArtifact", "softwareContractMessage",
                     "softwareContractField", "dataTypeAndUnit", "timingQualityAndState", "transformationRule",
                     "disposition", "owner", "nextAction", "evidenceOrGap")
#: record -> the requirements whose verification cases its crossing waits for
RECORD_REQUIREMENTS = {
    "MAP-DRIVING-DA-CAMERA-IMAGE": {36, 40, 41},
    "MAP-DRIVING-DA-VEHICLE-SPEED": {36, 37},
    "MAP-DRIVING-DA-ASSESSMENT": {40, 41},
    "MAP-DRIVING-DA-PLANNED-WARNINGS": {40, 42},
    "MAP-DRIVING-DA-PLAN": {36, 37, 41},
    "MAP-DRIVING-DA-COMMAND": {36, 38, 39, 44},
    "MAP-DRIVING-DA-WARNING-REQUEST": {40, 42, 43},
    "MAP-DRIVING-DA-CANDIDATE-RECORD": {44},
}
#: the records whose item is no vehicle signal and that say so where the method reads it
NO_VEHICLE_SIGNAL = ("MAP-DRIVING-DA-CAMERA-IMAGE", "MAP-DRIVING-DA-ASSESSMENT", "MAP-DRIVING-DA-PLANNED-WARNINGS",
                     "MAP-DRIVING-DA-PLAN", "MAP-DRIVING-DA-CANDIDATE-RECORD")

#: The division of REQ-DRIVING-042's 0.2 s share, as the warning-request record states it.
WARNING_SHARE = (
    "Of the 0.2 s of wall-clock time that REQ-DRIVING-042 allots from the request to each mode of the warning, 0.1 s "
    "is for the path, from the publisher's send to the receipt by the warning presentation on the IVI VM, and 0.1 s is "
    "for the presentation, from the receipt to the first displayed frame with the warning and to the start of the sound."
)
WARNING_SHARE_BASIS = (
    "Basis: the latency of the same chain was measured in a readiness probe of INC-DRIVING-001; the start of the sound "
    "on the guest is unmeasured, and the split is revisited when it is measured"
)
#: figures whose record lies outside the repository stay out of the model and the guide (review R8)
UNRECORDED_FIGURES = ("15.5 ms", "15.9 ms", "±24 ms")
#: The steering sign: the integration takes the candidate's steering as upstream's own simulator path does, unchanged
#: into CARLA's steer; the VSS steering angle, positive to the left, is its negative (review R1, ASM-DRIVING-006).
STEERING_RULE = (
    "steeringAngle = -steering[1] * 180 / pi: the integration takes the candidate's steering in the sign of CARLA's "
    "steer, positive to the right, as upstream's own simulator path does, which gives the steering to CARLA's steer "
    "without a change (vehicle_ros2_interface.cpp:67, carla_control_publisher_node.py:49), and the VSS steering angle "
    "is positive to the left (ASM-DRIVING-006). At the actuation adapter, for CARLA's Ackermann control, whose steer is "
    "positive to the right (the Python API references of CARLA 1.0 and of CARLA 0.9.16, which upstream's path runs): "
    "steer = -steeringAngle * pi / 180 in rad, so "
    "the simulator receives the candidate's steering unchanged, as on upstream's path;"
)
#: the rejection the adapter applies, as the command record states it (review R10, P2; the adapter counting decision
#: of 2026-11-18)
REJECTION_RULE = (
    "The adapter checks the check value, then the sequence count, then the issue time, against the reference count, "
    "the highest sequence count among the commands received earlier in the run whose check value holds, 0 at the "
    "start of the run: it rejects a command whose check value fails, whose sequence count is not one more than the "
    "reference count, or whose issue time is older than the newest world time by more than 0.1 s of simulation "
    "time, and applies nothing in its place; the count of a command whose check value holds and whose count is "
    "greater than the reference count becomes the reference count, whether the command is accepted or not "
    "(REQ-DRIVING-039, REQ-MW-006, the adapter counting decision of 2026-11-18)"
)
#: The adapter counting decision of 2026-11-18, as the package head records it.
COUNTING_DECISION = (
    "On 2026-11-18 the owner chose how the actuation adapter counts the driving commands it receives: from the last "
    "received command whose check value holds, not from the last accepted command.",
    "Counted from the last accepted command, one lost, corrupted or late command makes the next command fail its "
    "sequence count, and with it every later one, so the simulator would keep the last valid control for the rest "
    "of the run.",
    "A repetition is still rejected; the command that reveals a gap is rejected, and counting resumes from it; a "
    "corrupted or a late command is rejected as before.",
    "The vehicle interface keeps its count, one more than that of the command before it, and the limit of 0.1 s of "
    "simulation time stays (DrivingCommandActuationAdapter): the adapter counting decision of 2026-11-18.",
)
#: What the receiving rule costs, in the adapter's doc, the comment the analysis reads and the guide: bounded to the
#: corruptions that the check value detects (the check-value bound decision of 2026-11-21, finding F2 of the
#: analysis of REQ-DRIVING-039)
COUNTING_COST = ("A late command or a repetition costs that one command. A loss or a corruption that the check value "
                 "detects costs the lost or corrupted command and the next one, which reveals the gap. None of those "
                 "failures makes later valid commands fail.")
#: What a corruption that the check value misses does, beside the cost, in the adapter's doc and the guide.
MISSED_CORRUPTION = ("A corruption that the check value misses is none of them, so the command counts as valid. If its "
                     "sequence count is higher, that count becomes the reference count. In that case, later valid "
                     "commands up to that count are rejected as repetitions (the check-value bound decision of "
                     "2026-11-21).")
#: The same cost and bound in comment reqDetectableDrivingCommandRejection, which the analysis of REQ-DRIVING-039 reads.
COMMENT_COUNTING_COST = ("a late command or a repetition costs that one command; a loss or a corruption that the check "
                         "value detects costs the lost or corrupted command and the next one, which reveals the gap; "
                         "none of them makes later valid commands fail.")
COMMENT_MISSED_CORRUPTION = ("A corruption that the check value misses is none of them: the command counts as valid "
                             "and, if its sequence count is higher, that count becomes the reference count, so that "
                             "the later valid commands up to it are rejected as repetitions (the check-value bound "
                             "decision of 2026-11-21).")
#: The check-value bound decision of 2026-11-21, as the package head records it after the upstream contact decision.
CHECK_VALUE_DECISION = (
    "On 2026-11-21 the statement of what a rejected command costs was bounded to the corruptions that the check value "
    "detects.",
    "The analysis of REQ-DRIVING-039 found that a corruption that the check value misses counts as valid and, with a "
    "higher sequence count, becomes the reference count, so that later valid commands are rejected as repetitions; "
    "the bench code states that limit, and the realization did not.",
    "The rule of the adapter is unchanged (DrivingCommandActuationAdapter): the check-value bound decision of "
    "2026-11-21.",
)
#: What the adapter does with a command that comes before it has a world time to compare the issue time with.
NO_WORLD_TIME = ("A command arriving before a world snapshot, or with a non-finite issue time, counts as older than "
                 "the limit. In that case, reject it as a delay.")
#: the receiving rule as merged before the adapter counting decision of 2026-11-18: gone from the model and the guide
RETIRED_COUNTING_STATEMENTS = ("the last accepted command (a loss or a repetition)",
                               "not one more than that of the last accepted",
                               # the cost and the decision's scope before review R4 and R8 of the 10a review
                               "costs the missing command", "which reveals it;",
                               "so that one lost, corrupted or late command does not make",
                               "among the commands of the run whose check value holds",
                               # the unbounded cost before the check-value bound decision of 2026-11-21
                               "a loss or a corruption costs the lost or corrupted command")
#: The owner's decision of 2026-11-15, as the package head records it.
OWNER_DECISION = (
    "On 2026-11-15 the owner chose that the candidate's process becomes an Eclipse S-CORE application through a DE4SDV "
    "S-CORE interface module: an S-CORE branch beside the existing interface selection in the application's main "
    "function, before its loop (VisionPilot/app/vision_pilot.cpp:59-79 at the pin), and one hand-off of the warnings "
    "that the planner already computes, in the loop after vision_pilot.cpp:174; the decision logic under "
    "VisionPilot/modules/ is unchanged.",
    "It is a small change with an upstream path: upstream's own safety element description lists warning requests "
    "among the outputs and calls the interface technology implementation dependent "
    "(Functional_Safety/SAFETY_ELEMENT_OUT_OF_CONTEXT.md:95-104 at the pin).",
    "The consequence is recorded with gapCandidateBehaviorUnverified: every build on the S-CORE path carries this "
    "change, which upstream has not merged, so every verdict names the build: 014e0e7a with the DE4SDV S-CORE "
    "interface, and REQ-DRIVING-044's record carries the difference.",
)
#: The upstream contact decision of 2026-11-18, as the package head records it after the counting decision.
CONTACT_DECISION = (
    "On 2026-11-18 the owner chose that nothing goes upstream before the scenarios of phase 10 have run in CARLA: "
    "then the VisionPilot maintainers are shown a draft of the warning output and the interface seam, with the "
    "results; nothing is posted without the owner: the upstream contact decision of 2026-11-18.",
)
#: The owner's second decision of 2026-11-15, after the readiness probe, as the package head records it.
GPU_DECISION = (
    "On 2026-11-15 the owner also chose a GPU of its own for the S-CORE host, an NVIDIA L4, for the candidate's "
    "networks, which run with the CUDA provider that upstream's configuration sets "
    "(VisionPilot/config/vision_pilot.conf:11 at the pin): the GPU decision of 2026-11-15.",
    "The readiness probe of this phase found the processor alone too slow for the 0.1 s cycle, so "
    "asmProcessorInferenceSufficient does not hold (phase8ProcessorInferenceNotHeld).",
)
#: The commit of CARLA that the simulator decision of 2026-11-15 pins, the build that the readiness probe ran.
CARLA_COMMIT = "14ac3b1a502da45a44506cb2ed82ab800f1baf4c"
#: The owner's third decision of 2026-11-15, after the readiness probe, as the package head records it.
SIMULATOR_DECISION = (
    "On 2026-11-15 the owner also chose CARLA 1.0 on Unreal Engine 5.8 for the bench's simulator, in place of CARLA "
    "0.9.16 on Unreal Engine 4, and the build that the readiness probe of this phase ran: commit "
    f"{CARLA_COMMIT} of CARLA's branch ue58-dev, two commits after the tag 1.0, from CARLA's weekly package of "
    "that day, of which DE4SDV keeps a copy (upstream.md): the simulator decision of 2026-11-15.",
    "The probe ran its server in synchronous mode with the fixed step of 0.1 s at wall-clock pace on one NVIDIA L4, "
    "and its C++ client library inside an S-CORE process; synchronous mode, the fixed step and the pacer of the clock "
    "decision of 2026-11-08 stay.",
)
#: The owner's three decisions of 2026-11-17, as the package head records them, in this order after the decisions of
#: 2026-11-15: the step, the simulator host after the readiness probes of 2026-11-16 and 2026-11-17, the
#: visualization.
STEP_DECISION = (
    "On 2026-11-17 the owner chose a fixed step of 0.05 s for the bench's simulator, so that the bench's recording view "
    "can be rendered at 20 frames per second: a camera renders at most once per step.",
    "The front camera keeps one image per 0.1 s of simulation time, every second step, so the candidate still receives "
    "images 0.1 s apart, the spacing that its fusion takes for two processed frames.",
    "Synchronous mode and the world-side pacer of the clock decision of 2026-11-08 stay, and the limits that were "
    "written in steps are written in simulation time: the step decision of 2026-11-17.",
)
SIMULATOR_HOST_DECISION = (
    "On 2026-11-17 the owner also chose an NVIDIA RTX PRO 6000 for the simulator host.",
    "At the step of 0.05 s, with the front camera and a recording camera of 1920 by 1080 pixels, one NVIDIA L4 did not "
    "keep wall-clock pace in the readiness probe of 2026-11-16, and one NVIDIA RTX PRO 6000 did in the readiness probe "
    "of 2026-11-17: the simulator host decision of 2026-11-17.",
)
VISUALIZATION_DECISION = (
    "On 2026-11-17 the owner also chose that the bench records the candidate's own visualization with each run: "
    "upstream's drawing, at the pin, of what the candidate perceives and plans over its camera image.",
    "It is not the driver's display: it goes only into the bench's recording.",
    "A DE4SDV visualization recorder in the candidate's process draws it on a thread of its own, from a second "
    "hand-off in the loop after vision_pilot.cpp:174, and encodes it with the video encoder of the S-CORE host's GPU: "
    "an observer of System 2 that carries no logical element.",
    "The configuration keeps visualization_on = false, so upstream's drawing in the loop stays off.",
    "With the recorder running the candidate gives its command a few milliseconds later, by the readiness probe of "
    "the recorder on 2026-11-17, and the owner kept the recorder in every run with that delay stated in each verdict "
    "(phase8VisualizationRecorderPlaced): the visualization decision of 2026-11-17.",
    "The draft shown to the VisionPilot maintainers includes this hand-off.",
)
#: What the step decision of 2026-11-17 retired, anywhere in the model and the guide: limits and rates written in
#: steps. The clock record of 2026-11-08 keeps its own step of 0.1 s as it was decided.
RETIRED_STEP_STATEMENTS = ("more than one step of 0.1 s", "by more than one step,", "one RGB image per simulation step",
                           "It runs in synchronous mode with a fixed step of 0.1 s")
#: The visualization recorder as the candidate's process describes it: beside the loop, an observer, no module.
VISUALIZATION_RECORDER = (
    "Beside the loop, on its own thread, runs the DE4SDV visualization recorder (visualization decision of "
    "2026-11-17), an observer of System 2.",
    "A second hand-off after vision_pilot.cpp:174 gives it a copy of the pass's image, inference result, plan, and "
    "speed.",
    "From that copy, it draws upstream's visualization at the pin, as visualization_on = true would in the loop "
    "(vision_pilot.cpp:176-181, visual_interface.hpp:77-82).",
    "It encodes each drawn image into the bench's recording using the host GPU's video encoder.",
    "The loop never waits for it: a hand-off that finds it busy replaces the copy that waits and is counted.",
    "It is no module of the loop, carries no logical element and sends nothing to any element of the candidate or of "
    "the path.",
)
#: What the readiness probe of the recorder closed, anywhere in the model and the guide: the open readiness item.
RETIRED_RECORDER_STATEMENTS = ("Readiness item, open until the readiness probe of this phase has run",
                               "keeps its timing with the recorder running is a readiness item")
#: What the simulator decision retired, anywhere in the model and the guide: the bench's own simulator, client and
#: API reference are CARLA 1.0's. CARLA 0.9.16 stays named where it is upstream's path or the record of 2026-11-08.
RETIRED_SIMULATOR_STATEMENTS = ("the C++ client library of CARLA 0.9.16", "System 2: CARLA 0.9.16",
                                "simulator client library of CARLA 0.9.16",
                                "(the Python API reference of CARLA 0.9.16)",
                                "Python API reference of CARLA 0.9.16 (five floats")
#: What the GPU decision and the readiness probe retired, anywhere in the model and the guide.
RETIRED_HOST_STATEMENTS = ("stays open until the readiness probe", "run on the CPU provider", "engine.provider = cpu",
                           "readiness probe pending", "that the CPU keeps the cycle", "with one C++ standard library",
                           "Whether the S-CORE host needs a GPU", "Whether it needs a GPU")
CARRIED_OVER = (
    "Clock, the clock decision of 2026-11-08: CARLA 0.9.16 in synchronous mode with a fixed step of 0.1 s, ticked by a "
    "world-side pacer at wall-clock pace.",
    "Simulation time is the time of the world snapshot, in seconds since the scenario started, one step of 0.1 s per "
    "frame; each camera image carries the simulation time of the snapshot it was rendered in.",
    "The issue time of a driving command and of a warning request is the capture simulation time of the frame it was "
    "computed from, so it and the newest world time that the actuation adapter compares it with are read on one "
    "clock; the 0.2 s share of REQ-DRIVING-042 is wall-clock time.",
    "Simulation/CARLA/ROS2/src/carla_bridge_bringup/scripts/config_carla.py:192-240",
    "Hosts, the three-host decision of 2026-11-09: the S-CORE host, the simulator host, and the guest host with KVM for "
    "the two AAOS SDV guests, with a VXLAN segment from the S-CORE host into the guests' bridge.",
    f"Revision: the bench runs VisionPilot at {PIN}, upstream's main on 2026-11-15; the tag v1.2 (9a96c3e7) is an older "
    "ancestor.",
)
CONFIGURATION = ("engine.provider = cuda, as upstream's configuration sets it (vision_pilot.conf:11)",
                 "model.precision = fp32", "visualization_on = false",
                 "rrd_on = true for the evaluators' record of the warnings", "speed_limit set per scenario by System 2")
ALTERNATIVES = ("ALT-DRIVING-WARNFROMCOMMAND-001", "ALT-DRIVING-ROS2BRIDGE-001", "ALT-DRIVING-HARWARNING-001")
#: The alternative of 2026-11-17 for the warning's presentation, as the package head records it.
HAR_ALTERNATIVE = (
    "ALT-DRIVING-HARWARNING-001: the High Availability Renderer of Android SDV's display safety shows the collision "
    "warning on the cluster display behind the steering wheel and sounds it, in a third guest, SDV Media, instead of "
    "the application on the IVI VM.",
    "Android SDV's vehicle data has no collision signal and the renderer's reference application no collision symbol "
    "or chime (upstream.md), so DE4SDV would add all three and a bridge from SDV Core to SDV Media.",
    "Not selected by the owner on 2026-11-17 for this increment.",
)
#: The pin of Android SDV's display safety project that the record of the alternative read.
DISPLAY_SAFETY_COMMIT = "951af0fd68b691a69bab68542c981291ad4cf1c3"
#: comment -> the records it is about
COMMENTS = {
    "phase8WarningOutputPlaced": ("gapWarningOutput",),
    "phase8ScoreIntegrationPlaced": ("gapScoreIntegration",),
    "phase8EmergencyFunctionAnswered": ("gapNoSeparateEmergencyFunction",),
    "phase8CandidateBuildCarriesTheSCOREInterface": ("gapCandidateBehaviorUnverified",),
    "reqDetectableDrivingCommandRejection": ("reqDetectableDrivingCommand", ADAPTER),
    "phase8ProcessorInferenceNotHeld": ("asmProcessorInferenceSufficient",),
    "phase8SimulatorPathHeld": ("asmSimulatorPathUsable",),
    "phase8VisualizationRecorderPlaced": ("gapCandidateBehaviorUnverified",),
}
#: what each comment must state
COMMENT_STATEMENTS = {
    "phase8WarningOutputPlaced": (
        "Placed, not closed:", "one hand-off of the warnings that its planner already computes",
        "after vision_pilot.cpp:174", "The decision logic under VisionPilot/modules/ is not changed.",
        "gapCandidateBehaviorUnverified", "rrd_on = true", "it is no warning request"),
    "phase8ScoreIntegrationPlaced": (
        "Placement decided, readiness items open:", "the owner's choice of 2026-11-15", "Launch Manager",
        "with no hop beside S-CORE before them",
        "The readiness probe of 2026-11-15 built one process with the S-CORE toolchain that links mw::com, the "
        "simulator's C++ client library, ONNX Runtime, OpenCV and the Rerun SDK, and ran it",
        "It then built the same process with the C++ client library of CARLA 1.0, which needs C++20: only the unit "
        "that calls the library was compiled as C++20, the rest of the process as C++17.",
        "Run against a CARLA 1.0 server, it gave the same network, data log and mw::com events, every front-camera "
        "image at the rig's size, and an Ackermann control that moved the ego vehicle.",
        "Its ONNX Runtime was the prebuilt build for the processor, which loads a second C++ standard library into "
        "the process beside the binary's own.",
        "Open before phase 10: the link with the build of ONNX Runtime for CUDA that the GPU decision of 2026-11-15 "
        "needs;",
        "whether the process may hold a second C++ standard library or builds ONNX Runtime with the S-CORE toolchain;",
        "and that the candidate record reaches the vehicle interface, which subscribes after the record was "
        "published: the probe did not test it."),
    "phase8EmergencyFunctionAnswered": (
        "Answered for the realization, not closed:",
        "the warning requester and the driving commander are both allocated to the planner module",
        "The independence of a protected emergency command path is not realized by the candidate.",
        "The exchange of phase 7 from the warning requester to the driving commander, the warning state, has no "
        "realization in the candidate: the warning and the braking come from the one planned acceleration.",
        "REQ-DRIVING-039's detectable command and the actuation adapter's rejection of what it detects",
        "Whether the candidate's braking can stand for the common capability stays with the member decision after the "
        "evidence of phase 10."),
    "phase8CandidateBuildCarriesTheSCOREInterface": (
        "the owner's choice of 2026-11-15", "a change that upstream has not merged",
        "Every verdict names the build, 014e0e7a with the DE4SDV S-CORE interface",
        "the record of REQ-DRIVING-044 carries the difference"),
    "phase8ProcessorInferenceNotHeld": (
        "On 2026-11-15 a host with eight vCPUs used the CPU provider.",
        "The candidate exceeded the 0.1 s cycle on every measured image.",
        "Its three networks in fp32 consumed most of that time.",
        "The loop left most images unprocessed.",
        "With the CUDA provider on an NVIDIA L4 shared with the simulator, the ROS 2 build gave one command per step "
        "for one minute.",
        "The S-CORE bench uses its own GPU. This probe cannot establish its cadence.",
        "A dropped image in a judged window prevents a verdict (MAP-DRIVING-DA-CAMERA-IMAGE)."),
    "phase8SimulatorPathHeld": (
        "Holds only for the pinned ROS 2 build with CARLA 0.9.16.",
        "On 2026-11-15 CARLA 0.9.16 ran synchronously at a fixed step of 0.1 s with the two upstream ROS 2 bridge nodes.",
        "With CUDA, the unmodified candidate gave a command for every step in the minute measured.",
        "The S-CORE build uses the DE4SDV interface module instead of ROS 2 (phase8ScoreIntegrationPlaced).",
        "The CARLA 1.0 probe exercised the server, not the candidate.",
        "S1 ran the modified S-CORE build on CARLA 1.0 (GAP-DRIVING-014), not the ROS 2 build.",
        "A client in an S-CORE process drove the ego vehicle.",
        "With a front camera and a recording camera, the server kept wall-clock pace at 0.1 s on one NVIDIA L4.",
        "At 0.05 s with the front camera and a 1920 by 1080 recording camera, it missed that pace on the L4 on 2026-11-16.",
        "It kept pace on one NVIDIA RTX PRO 6000 on 2026-11-17."),
    "phase8VisualizationRecorderPlaced": (
        "What the visualization decision of 2026-11-17 means for this gap: every build on the S-CORE path also carries "
        "the DE4SDV visualization recorder and its hand-off after vision_pilot.cpp:174, a change that upstream has not "
        "merged.",
        "The record of REQ-DRIVING-044 carries it in the difference, and every verdict names the build as 014e0e7a with "
        "the DE4SDV S-CORE interface and the visualization recorder.",
        "The recorder only observes: it takes copies after the command is written, and it gives nothing back to the "
        "loop, to the candidate's inputs or to its outputs.",
        # the readiness item answered by the readiness probe of the recorder, and the owner's choice of 2026-11-17
        "What it costs, by the readiness probe of the recorder on 2026-11-17: one build on one NVIDIA L4 replayed a "
        "recorded front-camera clip of 70 s at the camera's pace of 0.1 s, three times with the recorder off and three "
        "times with it on, in pairs.",
        "With the recorder on, the time from an image to its command rose from 41.6 ms to 43.6 ms at the median and "
        "from 59.3 ms to 65.1 ms at the 99th percentile; the longest took 67.5 ms off and 69.5 ms on.",
        "The images dropped did not change: in each arm one pass of the loop ran over the 0.1 s cycle.",
        "The probe's bound, at most 5 ms more at the 99th percentile, was missed by 0.8 ms.",
        "On 2026-11-17 the owner kept the recorder in every run, so that each run's recording shows the run that is "
        "judged, and every verdict states the delay.",
        "The delay acts alike on the warning request and the braking command, which leave the same pass of the loop, "
        "and comes before the 0.2 s from the request to each mode of the warning."),
    "reqDetectableDrivingCommandRejection": (
        "its issue time, a sequence count from 1 in each run and a CRC-32 check value",
        "detects a loss or a repetition by the sequence count, a corruption by the check value and a delay by the issue "
        "time against the newest world time, rejects the command and applies nothing in its place",
        # the effect of the adapter counting decision of 2026-11-18, which the analysis of REQ-DRIVING-039 reads
        "It counts from the last received command whose check value holds (the adapter counting decision of "
        "2026-11-18; DrivingCommandActuationAdapter states the rule):",
        COMMENT_COUNTING_COST,
        COMMENT_MISSED_CORRUPTION,
        "it makes no freedom-from-interference claim"),
}
#: The actuation adapter: the rejection, nothing applied in its place, no stop response, and why (decision D7b).
ADAPTER_STATEMENTS = (
    "It carries no logical element; it is a share of the S-CORE path, which is outside the candidate.",
    # the receiving rule, by the adapter counting decision of 2026-11-18: the reference count, its start, the order
    # of the checks, and what each outcome does to the reference count
    "It subscribes to the driving command event and checks each command against a reference count (adapter counting "
    "decision of 2026-11-18).",
    "The reference count is the highest sequence count among earlier commands in the run whose check value holds. "
    "Equivalently, it is the count of the last such command not rejected as a repetition.",
    "At each run's start, the reference count is 0. Because the vehicle interface counts from 1 in each run, the "
    "first command is one more.",
    "The adapter checks the check value first, then the sequence count, then the issue time:",
    "- Check value fails: reject the command (corruption) and leave the reference count unchanged.",
    "- Sequence count is not greater than the reference count: reject the command (repetition) and leave the "
    "reference count unchanged.",
    "- Sequence count is more than one greater than the reference count: reject the command (loss detected), and set "
    "the reference count to its count.",
    "- Sequence count is one more than the reference count: set the reference count to its count. Accept it unless "
    "its issue time trails the newest world time by over 0.1 s of simulation time. If it trails by over 0.1 s, "
    "reject it (delay).",
    COUNTING_COST,
    MISSED_CORRUPTION,
    "Rejecting what it detects is the share of the product that holds the path (REQ-MW-006).",
    "It applies nothing in place of a rejected command: the simulator keeps the last valid control.",
    "The issue time and the newest world time are simulation times of world snapshots, on one clock.",
    "Its simulator client takes the simulation time and the speed of the ego vehicle from the newest world snapshot. "
    "The delay check needs the time, and the speed rule of MAP-DRIVING-DA-COMMAND needs the speed.",
    "It has no stop response of its own.",
    "REQ-DRIVING-038's success criterion stops the S-CORE path in SC-DRIVING-012 and requires that no driving "
    "command reaches actuation afterward. A stop or neutral control from the adapter would blur that run. No "
    "requirement of this increment asks for a stop response. The share of REQ-MW-006 placed here is not applying the "
    "rejected command.",
    "The autopilot of the ego vehicle stays off.",
)
ASSUMPTIONS = {"ASM-DRIVING-005": "asmActuationFollowsCommandedDeceleration",
               "ASM-DRIVING-006": "asmCandidateSteeringTurnsTowardLaneCentre"}
ASSUMPTION_STATEMENTS = (
    "The actuation adapter's Ackermann control makes the simulated ego vehicle follow the commanded acceleration up "
    "to 5.0 m/s² deceleration. This ensures REQ-DRIVING-036 and REQ-DRIVING-037 cannot fail because of the bench.",
    "A calibration run before phase 10 shows it",
    "No evidence of record holds it, so it stays an assumption.",
)
#: the steering sign the integration rests on (review R1)
STEERING_ASSUMPTION_STATEMENTS = (
    "The candidate's steering, given to the simulator by the rule of MAP-DRIVING-DA-COMMAND, turns the simulated ego "
    "vehicle back toward its lane centre.",
    "The rule takes the candidate's steering in CARLA's steer sign (positive to the right), as upstream's own "
    "simulator path does.",
    "That path passes the steering to CARLA's steer unchanged (vehicle_ros2_interface.cpp:67 and "
    "carla_control_publisher_node.py:49 at the pin).",
    "With the other sign the lateral control would diverge in the first run.",
    "With the ego vehicle placed right of its lane centre, the candidate's commands turn it left, shown by the yaw "
    "rate sign.",
    "No evidence of record holds it, so it stays an assumption.",
)
#: the two dependencies that carry the path requirements (owed since phase 6): from a part definition, never a
#: connection, so that the advisory requirementCarriedByArchitecture reads them as hasRelevantArchitecture
PATH_DEPENDENCIES = {
    "drivingCommandPublisherCarriesCommandOverSCORE": ("SCOREVehicleInterface", "reqDrivingCommandOverSCORE"),
    "warningRequestPublisherCarriesWarningOverSCORE": ("SCOREWarningRequestPublisher", "reqWarningRequestOverSCORE"),
}

STRUCTURE_VIEW = "driverAssistancePhysicalStructureView"
MATRIX_VIEW = "driverAssistancePhysicalLogicalMappingView"
PATH_VIEW = "driverAssistanceSCOREPathExchangeView"
TREE_EXPOSES = [SYSTEM_USAGE] + [f"{SYSTEM_USAGE}::{path}" for path in (
    "scoreHost", "scoreHost::os", "scoreHost::assistanceSoftware", "scoreHost::assistanceSoftware::identityRecording",
    "scoreHost::assistanceSoftware::visionPilotApplication",
    *(f"scoreHost::assistanceSoftware::visionPilotApplication::{part}" for part, _ in APPLICATION_PARTS),
    "scoreHost::actuationAdapter", "scoreHost::scoreServices", "scoreHost::scoreServices::launchManager",
    "scoreHost::scoreServices::gatewayd", "scoreHost::scoreServices::someipd",
    "simulatorHost", "simulatorHost::os", "simulatorHost::carlaServer", "simulatorHost::carlaServer::cameraRig",
    "simulatorHost::carlaServer::cameraRig::frontCamera",
    "guestHost", "guestHost::os", "guestHost::hypervisor",
    "sdvCoreGuest", "sdvCoreGuest::os", "sdvCoreGuest::sdvMiddleware", "sdvCoreGuest::sdvCore",
    "iviGuest", "iviGuest::os", "iviGuest::sdvGateway", "iviGuest::warningPresentation")]
#: view -> (type or None, render, exposes in order, viewpoint type, framed concerns in order)
VIEWS = {
    STRUCTURE_VIEW: (None, "render asTreeDiagram;", TREE_EXPOSES, "PhysicalStructureDefinitionViewpoint",
                     ["driverAssistancePhysicalStructureConcern"]),
    MATRIX_VIEW: ("MVD::MatrixView", None,
                  [f"{LOGICAL_SYSTEM}::{element}" for element in LOGICAL_ELEMENTS]
                  + [f"{SOFTWARE}::{path}" for path, _ in ELEMENT_DEFINITIONS.values()] + [f"{PACKAGE}::*"],
                  "PhysicalLogicalMappingViewpoint",
                  ["driverAssistancePhysicalAllocationConcern", "emergencyBrakingIndependenceConcern"]),
    PATH_VIEW: (None, "render asInterconnectionDiagram;", [HOST_USAGE, f"{HOST_USAGE}::**"],
                "PhysicalInternalExchangeViewpoint",
                ["scoreCommandAndWarningPathConcern", "emergencyBrakingIndependenceConcern"]),
}
#: the concerns this phase declares -> (catalogue type, the parties that hold it)
CATALOGUE_CONCERNS = {
    "driverAssistancePhysicalStructureConcern": ("PhysicalStructureConcern", {"SystemArchitect", "SoftwareDeveloper"}),
    "driverAssistancePhysicalAllocationConcern": ("PhysicalLogicalMappingConcern",
                                                  {"SystemArchitect", "VerificationEngineer"}),
}
#: the phase 1 concerns of the Physical domain this phase frames, imported from the framing
FRAMING_CONCERNS = {"emergencyBrakingIndependenceConcern": "PhysicalFunctionalMappingConcern",
                    "scoreCommandAndWarningPathConcern": "PhysicalInternalExchangeConcern"}
#: context realizations, composites and bench parts carry no kernel typing: the advisory would name them
NOT_ELEMENTS = (SYSTEM, HOST, SIMULATOR_HOST, REALIZATION, APPLICATION, ADAPTER, "DriverAssistanceSimulationServer",
                "FrontCameraRig", "SimulatedFrontCamera", "DriverAssistanceSDVCoreGuest", "DriverAssistanceIVIGuest",
                "CollisionWarningPresentationApplication")
CLAIM_WORDS = ("certif", "homolog", "complian", "approv", "production-ready", "production ready", "guarantee",
               "proves that", "proven on", "is met", "are met")
#: readings of the pinned upstream code that stay out of the repository until upstream has seen them
UNSHOWN_READINGS = ("dt = 0.05", "dt=0.05", "watchdog", "README")


def _raw() -> str:
    return MODEL.read_text(encoding="utf-8")


def _code() -> str:
    return strip_comments(_raw())


def _flat(text: str) -> str:
    return " ".join(line.strip().lstrip("*").strip() for line in text.splitlines()).strip()


def _head() -> str:
    raw = _raw()
    return _flat(raw[:raw.index("package " + PACKAGE)].replace("/*", "").replace("*/", ""))


def _doc(declaration: str, source: str | None = None) -> str:
    body = braced_body(source if source is not None else _raw(), declaration)
    match = re.match(r"\s*doc\s*/\*(.*?)\*/", body, re.S)
    assert match, f"{declaration}: the doc must open the body"
    return _flat(match.group(1))


def _direct(body: str) -> str:
    """Blank nested bodies, keeping their braces, so only direct members remain visible."""
    out, depth = [], 0
    for char in body:
        if char == "}":
            depth -= 1
        out.append(char if depth == 0 else " ")
        if char == "{":
            depth += 1
    assert depth == 0, "unbalanced body"
    return "".join(out)


def _connections(body: str) -> list[tuple[str, str]]:
    return re.findall(r"\bconnection\s+\w+\s+connect\s+([\w.]+)\s+to\s+([\w.]+)\s*[;{]", body)


def _named_connections(body: str) -> dict[str, tuple[str, str]]:
    return {name: (source, target) for name, source, target in re.findall(
        r"\bconnection\s+(\w+)\s+connect\s+([\w.]+)\s+to\s+([\w.]+)\s*[;{]", body)}


def _binds(body: str) -> set[tuple[str, str]]:
    return set(re.findall(r"\bbind\s+([\w.]+)\s*=\s*([\w.]+)\s*;", body))


def _owned(body: str) -> list[tuple[str, str]]:
    return re.findall(r"^\s*part\s+(\w+)\s*:\s*(\w+)\s*[;{]", _direct(body), re.M)


def _ports(body: str) -> dict[str, str]:
    return dict(re.findall(r"^\s*port\s+(\w+)\s*:\s*(\w+)\s*;", _direct(body), re.M))


def _allocations() -> list[tuple[str, str, str, str, str]]:
    """(name, definition or '', source, target, body or '') of every allocation usage."""
    code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', _code())
    rows = []
    for match in re.finditer(r"\ballocation\s+(\w+)(?:\s*:\s*(\w+))?\s+allocate\s+(\S+)\s+to\s+([^\s;{]+)\s*([;{])",
                             code):
        body = braced_body(code, match.group(0)[:-1].rstrip()) if match.group(5) == "{" else ""
        rows.append((match.group(1), match.group(2) or "", match.group(3), match.group(4), body))
    assert len(rows) == len(re.findall(r"\ballocate\b", code)), "unrecognized allocation form"
    return rows


def _body_of_definition(name: str) -> str:
    return braced_body(_code(), f"part def {name}")


def _record_value(short: str, attribute: str) -> str:
    record = braced_body(_raw(), f"item <'{short}'>")
    match = re.search(rf'attribute\s*:>>\s*{attribute}\s*=\s*"((?:[^"\\]|\\.)*)"\s*;', record)
    assert match, (short, attribute)
    return match.group(1)


def _comment(name: str, source: str | None = None) -> str:
    found = re.findall(rf"\bcomment\s+{name}\s+about\s+[\w,\s]+?/\*(.*?)\*/",
                       _raw() if source is None else source, re.S)
    assert len(found) == 1, name
    return _flat(found[0])


def _expand(numbers: str) -> set[int]:
    """'036, -040 and -041' -> {36, 40, 41}."""
    found: set[int] = set()
    for first, last in re.findall(r"-?(\d{3})(?: to -(\d{3}))?", numbers):
        found |= set(range(int(first), int(last or first) + 1))
    return found


# -- the charter and the elements ---------------------------------------------------------------------------------


def test_the_original_charter_names_the_package_after_the_logical_architecture():
    charter = braced_body(strip_comments(original_assistance_framing()),
                          "item driverAssistanceCharter : IncrementCharter")
    artifacts = re.search(r"expectedArtifacts\s*=\s*\((.*?)\);", charter, re.S)
    assert artifacts
    names = re.findall(r'"([^"]+)"', artifacts.group(1))
    assert names.index(PACKAGE) == names.index(LOGICAL_PACKAGE) + 1
    assert re.findall(r"(?m)^package\s+(\w+)\s*\{", _code()) == [PACKAGE], "one global package per file"


def test_the_six_definitions_are_the_physical_elements_and_nothing_else_is():
    code = _code()
    assert "PhysicalAllocationElement" not in code
    assert re.findall(r"#PhysicalSoftwareRealization\s+part\s+def\s+(\w+)", code) == [REALIZATION]
    assert "private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;" in code
    assert not re.search(r"\b(LogicalAllocationElement|AllocatableFunction)\b", code), "zero retired markers"
    for definition in ELEMENT_DEFINITIONS:
        assert re.search(rf"\bpart\s+def\s+{definition}\s*\{{", code), definition
        assert _doc(f"part def {definition}").startswith("Carries the "), definition
    for name in NOT_ELEMENTS:
        header = re.search(rf"\bpart\s+def\s+{name}\b([^{{]*)\{{", code)
        assert header and "PhysicalAllocationElement" not in header.group(1), name


def test_the_software_realization_is_the_system_of_interest_and_owns_the_two_programs():
    code = _code()
    assert re.search(rf"#PhysicalSoftwareRealization\s+part\s+def\s+{REALIZATION}\s*:>\s*{IDENTITY}\s*\{{", code)
    assert f"private import DE4SDV_DriverAssistanceSystem::{IDENTITY};" in code
    body = _body_of_definition(REALIZATION)
    assert _owned(body) == [("identityRecording", "CandidateIdentityRecordingApplication"),
                            ("visionPilotApplication", APPLICATION)]
    for context in ("scoreServices", "actuationAdapter", "gatewayd", "someipd", "EclipseSCORE"):
        assert context not in body, f"{context}: the S-CORE path is outside the candidate (phase 0)"
    assert _binds(_direct(body)) == REALIZATION_BINDS, "the boundary ports are bound to the process's"
    assert _named_connections(body) == REALIZATION_CONNECTIONS and len(_connections(body)) == 1
    doc = _doc(f"part def {REALIZATION} :> {IDENTITY}")
    for phrase in ("the same system as the context's candidateSystem", "The phase 0 boundary stays unchanged",
                   "sit on the host beside the realization, not in it", "phase 9 derives it"):
        assert phrase in doc, phrase
    # realization by allocation, as the precedents do: no second specialization of the phase 7 system
    assert not re.search(rf":>\s*{LOGICAL_SYSTEM}\b", code)
    assert not re.search(rf"\bpart\s+\w+\s*:\s*{LOGICAL_SYSTEM}\b", code)


def test_the_candidate_stays_one_process_with_five_modules_in_the_order_of_the_loop():
    body = _body_of_definition(APPLICATION)
    assert _owned(body) == APPLICATION_PARTS
    assert _named_connections(body) == APPLICATION_CONNECTIONS
    assert len(_connections(body)) == len(APPLICATION_CONNECTIONS)
    assert _binds(body) == APPLICATION_BINDS
    assert not re.search(r"\bflow\b", body)
    for source, target in [*APPLICATION_CONNECTIONS.values(), *APPLICATION_BINDS]:
        for end in (source, target):
            if "." in end:
                part, port = end.split(".")
                assert port in PORTS[dict(APPLICATION_PARTS)[part]], end
            else:
                assert end in PORTS[APPLICATION], end
    doc = _doc(f"part def {APPLICATION}")
    for phrase in ("one Linux process", f"VisionPilot at {PIN}. It is built with the DE4SDV S-CORE interface module "
                   "and without ROS 2.", "Launch Manager of S-CORE Lifecycle", "(vision_pilot.cpp:59-79)",
                   "after the write at vision_pilot.cpp:174", "a readiness item",
                   "ONNX Runtime with its CUDA provider",
                   "with no inter-process hops.", "Across processes, it speaks mw::com only.", *CONFIGURATION):
        assert phrase in doc, phrase
    # the visualization decision of 2026-11-17: an observer of System 2 beside the loop, described, never a module or a
    # part
    for phrase in VISUALIZATION_RECORDER:
        assert phrase in doc, phrase
    assert doc.index("speaks mw::com only") < doc.index(VISUALIZATION_RECORDER[0]) < doc.index("Configuration:")
    assert not re.search(r"\bpart\s+def\s+\w*(?:Display|Visuali[sz]ation|Recorder)\w*", _code()), \
        "the recorder carries no element of the candidate"


@pytest.mark.parametrize("definition", sorted(PORTS), ids=sorted(PORTS))
def test_each_definition_declares_exactly_its_ports(definition):
    body = _body_of_definition(definition)
    assert _ports(body) == PORTS[definition]
    if definition in ELEMENT_DEFINITIONS:
        assert not re.search(r"\b(part|action|perform|flow|state)\b", body), "an element carries by allocation only"


def test_the_port_definitions_carry_one_item_each_in_one_direction():
    code = _code()
    declared = re.findall(r"\bport\s+def\s+(\w+)\s*\{", code)
    assert sorted(declared) == sorted(PORT_ITEMS)
    for port_def, (direction, item, item_type) in PORT_ITEMS.items():
        body = braced_body(code, f"port def {port_def} ")
        assert re.findall(r"\b(in|out)\s+item\s+(\w+)\s*:\s*(\w+)\s*;", body) == [(direction, item, item_type)], port_def
    for item in ("FrontCameraImage", "VehicleSpeed", "DrivingCommand", "WarningRequest"):
        assert f"private import DE4SDV_DriverAssistanceOperationalContext::{item};" in code, item
    for item in ("VehicleAheadAssessment", "CandidateIdentityRecord"):
        assert f"private import DE4SDV_DriverAssistanceFunctionalArchitecture::{item};" in code, item
    assert "WarningRequestState" not in code, "the hand-off carries the plan's warnings, not phase 7's warning state"
    assert re.findall(r"\bitem\s+def\s+(\w+)", code) == [*PAYLOADS, "PlannedWarnings", "SimulatorAckermannControl"]
    body = braced_body(code, "item def PlannedWarnings ")
    assert dict(re.findall(r"\battribute\s+(\w+)\s*:\s*(\w+)\s*;", body)) == PLANNED_WARNINGS
    doc = _doc("item def PlannedWarnings ")
    for phrase in ("(Plan in types.hpp:34-38 at the pin)", "FCW, AEB, LLDW, and RLDW of Warning (types.hpp:26-32)",
                   "The publisher reads FCW and AEB.", "not a vehicle signal",
                   "From it, the publisher forms phase 7's warning state: whether the request has started and when"):
        assert phrase in doc, phrase
    # the simulation clock is INC-DRIVING-001's item and ports, reused, never redeclared
    for port_def in ("SimulationClockOut", "SimulationClockIn"):
        assert f"private import DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization::{port_def};" in code


def test_the_simulator_receives_the_ackermann_control_the_adapter_applies_and_nothing_else():
    body = braced_body(_code(), "item def SimulatorAckermannControl")
    assert re.findall(r"\battribute\s+(\w+)\s*:\s*(\w+)\s*;", body) == ACKERMANN_FIELDS
    doc = _doc("item def SimulatorAckermannControl")
    for phrase in ("The only information that crosses to the simulator", "carla.VehicleAckermannControl",
                   "in the CARLA 1.0 Python API reference, identical to CARLA 0.9.16. In the client library's "
                   "VehicleAckermannControl, those are five floats, each defaulting to 0.0:",
                   "steer: desired steering angle in rad, positive to the right",
                   "steerSpeed: steering velocity in rad/s", "speed: desired speed in m/s",
                   "acceleration: desired acceleration in m/s²", "jerk: desired jerk in m/s³",
                   "each defaulting to 0.0", "The adapter sets steer, speed, acceleration, and jerk as upstream's own "
                   "simulator path does (carla_control_publisher_node.py:43-54 at the pin). steerSpeed stays at "
                   "its default of 0.0."):
        assert phrase in doc, phrase
    assert "SimulatorVehicleControl" not in _code(), "the Ackermann contract, not INC-DRIVING-001's throttle and brake"


@pytest.mark.parametrize("payload", sorted(PAYLOADS), ids=sorted(PAYLOADS))
def test_the_payloads_realize_phase_2_items_and_type_vehicle_signals_with_vss(payload):
    base, attributes = PAYLOADS[payload]
    code = _code()
    body = braced_body(code, f"item def {payload} :> {base}")
    assert dict(re.findall(r"\battribute\s+(\w+)\s*:\s*(\w+)\s*;", body)) == attributes
    assert not re.search(r"\bflow\b|\bpart\b", body)
    for signal in attributes.values():
        if signal in VSS_IMPORTS:
            assert f"private import {VSS_IMPORTS[signal]}::{signal};" in code, signal


def test_no_vss_extension_is_added_and_vss_types_only_ports_and_payloads():
    assert "INC-DRIVING-002" not in EXTENSIONS.read_text(encoding="utf-8"), "no new VSS extension (decision D9)"
    code = _code()
    typed = re.findall(r"\battribute\s+\w+\s*:\s*(Vehicle_\w+)\s*;", code)
    assert sorted(set(typed)) == sorted(VSS_IMPORTS)
    for name in ELEMENT_DEFINITIONS:
        assert "Vehicle_" not in _body_of_definition(name), "VSS is read at ports, never at elements"


# -- the context realizations ---------------------------------------------------------------------------------------


def test_the_score_host_holds_the_candidate_and_beside_it_the_share_of_the_path():
    code = _code()
    host = _body_of_definition(HOST)
    assert _owned(host) == [("os", "LinuxPlatform"), ("assistanceSoftware", REALIZATION), ("actuationAdapter", ADAPTER),
                            ("scoreServices", "EclipseSCORE")]
    assert "ref part" not in host, "owned services draw their processes (INC-DRIVING-001's render)"
    services = braced_body(host, "part scoreServices : EclipseSCORE")
    assert re.findall(r"^\s*part\s+(\w+)", _direct(services), re.M) == ["launchManager", *GATEWAY_PROCESSES]
    assert not re.search(r"\bpart\s+(launchManager|gatewayd|someipd)\s*:", services), "context, typed by nothing"
    for process in GATEWAY_PROCESSES:
        assert _ports(braced_body(services, f"part {process} ")) == GATEWAY_PORTS, process
    assert _named_connections(host) == HOST_CONNECTIONS and len(_connections(host)) == len(HOST_CONNECTIONS)
    assert _binds(host) == HOST_BINDS and "flow" not in host
    launch = _doc("part launchManager", braced_body(_raw(), f"part def {HOST}"))
    for phrase in ("starts the identity recording application before the candidate's process",
                   "for the further run of REQ-DRIVING-038"):
        assert phrase in launch, phrase
    doc = _doc(f"part def {HOST}")
    for phrase in ("the three-host decision of 2026-11-09", "x86_64 Linux with its own GPU, an NVIDIA L4, for the "
                   "candidate's networks (GPU decision of 2026-11-15)", "VXLAN", "192.168.98.1"):
        assert phrase in doc, phrase
    for layer in ("LinuxPlatform", "EclipseSCORE", "AndroidHLOS", "AndroidSDVMiddleware", "OSHypervisorInterface"):
        assert f"private import DE4SDV_SDVPlatformStack::{layer};" in code, layer


def test_the_actuation_adapter_rejects_what_it_detects_and_applies_nothing_in_its_place():
    doc = _doc(f"part def {ADAPTER}")
    for statement in ADAPTER_STATEMENTS:
        assert statement in doc, statement
    for gone in ("stop response itself", "zero throttle", "neutral control after", "200 ms"):
        assert gone not in doc, gone
    assert _owned(_body_of_definition(ADAPTER)) == [], "an application, no nested element"


def test_the_simulator_server_carries_the_front_camera_rig_and_keeps_the_clock_of_inc_driving_001():
    code = _code()
    server = _body_of_definition("DriverAssistanceSimulationServer")
    assert _owned(server) == [("cameraRig", "FrontCameraRig")]
    rig = _body_of_definition("FrontCameraRig")
    assert _owned(rig) == [("frontCamera", "SimulatedFrontCamera")], "one front camera"
    assert not re.search(r"\b(connection|bind|flow|port)\b", rig), "nothing in the rig draws as a box"
    assert _body_of_definition("SimulatedFrontCamera").strip() == "doc", "a rendered camera, attributes only"
    rig_doc = _doc("part def FrontCameraRig")
    for phrase in ("one front camera", "1920 by 1280 pixels", "50-degree field of view",
                   "Simulation/CARLA/ROS2/config/carla916.json:5-15", "H.yaml", "gapCameraImageAndGeometry",
                   "ground truth",
                   "It sits on vehicle.lincoln.mkz_2020 (carla916.json:2), which CARLA 1.0 does not have, so the bench "
                   "mounts the camera on another vehicle.",
                   "It renders one image per 0.1 s of simulation time, every second step of the server (the step "
                   "decision of 2026-11-17)."):
        assert phrase in rig_doc, phrase
    server_doc = _doc("part def DriverAssistanceSimulationServer")
    for phrase in ("The simulator server, System 2: CARLA 1.0 on Unreal Engine 5.8, at 14ac3b1a50 (simulator "
                   "decision of 2026-11-15). It renders the ego vehicle's front camera",
                   "It runs in synchronous mode with a fixed 0.05 s step (step decision of 2026-11-17). A "
                   "world-side pacer in the bench's scenario tooling ticks it at wall-clock pace.",
                   "clock decision of 2026-11-08",
                   "Its one sensor is the front camera of the rig below; the camera of the bench's recording view "
                   "stands for no sensor of the vehicle.",
                   "Simulation time is the world snapshot time in seconds since the scenario started.",
                   "Three clients", "The autopilot and the traffic manager have no control of the ego vehicle"):
        assert phrase in server_doc, phrase
    simulator = _body_of_definition(SIMULATOR_HOST)
    assert _owned(simulator) == [("os", "LinuxPlatform"), ("carlaServer", "DriverAssistanceSimulationServer")]
    assert ("x86_64 Linux with its own rendering GPU, an NVIDIA RTX PRO 6000 (simulator host "
            "decision of 2026-11-17).") in _doc(f"part def {SIMULATOR_HOST}")
    assert _named_connections(simulator) == SIMULATOR_HOST_CONNECTIONS
    into_server = [name for name, (_, target) in SIMULATOR_HOST_CONNECTIONS.items() if target.startswith("carlaServer.")]
    assert into_server == ["ackermannControlDelegation"], "the Ackermann control is the only thing the simulator receives"
    assert "2026-11-09" in _doc(f"part def {SIMULATOR_HOST}") and "own rendering GPU" in _doc(f"part def {SIMULATOR_HOST}")
    assert "CARLASimulationServer" not in code and "SimulatedSensorRig" not in code, "INC-DRIVING-001's six-camera rig"


def test_the_guests_carry_the_warning_path_and_the_presentation_sends_nothing_back():
    code = _code()
    core = _body_of_definition("DriverAssistanceSDVCoreGuest")
    assert _owned(core) == [("os", "AndroidHLOS"), ("sdvMiddleware", "AndroidSDVMiddleware")]
    assert re.search(r"^\s*ref\s+part\s+sdvCore\s*:\s*SDVCoreBoundary\s*;", core, re.M), "referenced, never owned"
    assert _binds(core) == SDV_CORE_GUEST_BINDS and set(_connections(core)) == SDV_CORE_GUEST_CONNECTIONS
    assert "open until phase 10" in _doc("part def DriverAssistanceSDVCoreGuest")
    ivi = _body_of_definition("DriverAssistanceIVIGuest")
    assert _owned(ivi) == [("os", "AndroidHLOS"), ("sdvGateway", "SDVGatewayOnIVIBoundary"),
                           ("warningPresentation", "CollisionWarningPresentationApplication")]
    assert _binds(ivi) == IVI_GUEST_BINDS and set(_connections(ivi)) == IVI_GUEST_CONNECTIONS
    assert re.search(r"\bpart\s+def\s+CollisionWarningPresentationApplication\s*:>\s*DriverWarningPresentation\s*\{", code)
    assert "private import DE4SDV_DriverAssistanceOperationalContext::DriverWarningPresentation;" in code
    presentation = _doc("part def CollisionWarningPresentationApplication :> DriverWarningPresentation")
    for phrase in ("a bench build item, named here and not claimed", "shows the collision warning on the display "
                   "and starts a warning sound", "It sends nothing to the candidate.",
                   "Of that budget, 0.1 s is the path's, from the publisher's send to receipt by this application. "
                   "The other 0.1 s is this application's, from receipt to the first displayed warning frame and "
                   "the sound's start.", "not the informational visualization"):
        assert phrase in presentation, phrase
    for name in ("SDVCoreBoundary", "SDVGatewayOnIVIBoundary", "DataTunnelPort"):
        assert f"private import DE4SDV_AAOSSDVMiddlewareBoundary::{name};" in code, name


def test_the_physical_system_joins_the_three_hosts_and_the_two_guests():
    code = _code()
    system = _body_of_definition(SYSTEM)
    assert _owned(system) == [("scoreHost", HOST), ("simulatorHost", SIMULATOR_HOST), ("guestHost", GUEST_HOST),
                              ("sdvCoreGuest", "DriverAssistanceSDVCoreGuest"),
                              ("iviGuest", "DriverAssistanceIVIGuest")]
    assert f"private import DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization::{GUEST_HOST};" in code
    assert not re.search(rf"\bpart\s+def\s+{GUEST_HOST}\b", code), "reused, never redeclared"
    assert _named_connections(system) == SYSTEM_CONNECTIONS and "flow" not in system and _binds(system) == set()
    into_simulator = [name for name, (_, target) in SYSTEM_CONNECTIONS.items() if target.startswith("simulatorHost.")]
    assert into_simulator == ["ackermannControlOverBenchNetwork"], "into the simulator goes the Ackermann control only"
    assert not [name for name, (source, target) in SYSTEM_CONNECTIONS.items()
                if source.startswith(("sdvCoreGuest.", "iviGuest.")) and not target.startswith("iviGuest.")], \
        "nothing back from the guests"
    interfaces = re.findall(r"\binterface\s+(\w+)\s*:\s*OSHypervisorInterface\s+connect\s+([\w.]+)\s+to\s+([\w.]+)\s*;",
                            system)
    assert interfaces == [("sdvCoreGuestUnderKVM", "sdvCoreGuest.os.hypervisorPort", "guestHost.hypervisor.guestPort"),
                          ("iviGuestUnderKVM", "iviGuest.os.hypervisorPort", "guestHost.hypervisor.guestPort")]
    assert re.findall(rf"^\s*part\s+(\w+)\s*:\s*{SYSTEM}\s*[{{;=]", code, re.M) == [SYSTEM_USAGE]
    # the path view draws usages: one package-level usage of the S-CORE host exists for it
    assert re.findall(rf"^  part\s+(\w+)\s*:\s*{HOST}\s*[{{;=]", code, re.M) == [HOST_USAGE]
    assert "the same host as the physical system's scoreHost, not a second one" in _doc(f"part {HOST_USAGE} : {HOST}")
    assert not re.findall(rf"^  part\s+(\w+)\s*:\s*{REALIZATION}\s*[{{;=]", code, re.M)


# -- allocations, dependencies and mappings ------------------------------------------------------------------------


def test_each_logical_element_is_allocated_to_its_software_and_each_element_carries_one():
    rows = [(name, source, target) for name, kind, source, target, _ in _allocations() if not kind]
    assert [name for name, *_ in rows] == list(ALLOCATIONS)
    for name, source, target in rows:
        logical, path = ALLOCATIONS[name]
        assert (source, target) == (f"{LOGICAL_SYSTEM}::{logical}", f"{SOFTWARE}::{path}"), name
    assert {source for _, source, _ in rows} == {f"{LOGICAL_SYSTEM}::{logical}" for logical in LOGICAL_ELEMENTS}
    assert {target for _, _, target in rows} == {f"{SOFTWARE}::{path}" for path, _ in ELEMENT_DEFINITIONS.values()}
    for definition, (path, carried) in ELEMENT_DEFINITIONS.items():
        assert sorted(logical for logical, target in ALLOCATIONS.values() if target == path) == sorted(carried), definition
    assert f"private import {LOGICAL_PACKAGE}::{LOGICAL_SYSTEM};" in _code()


def test_the_warning_requester_and_the_driving_commander_share_the_planner_module():
    """gapNoSeparateEmergencyFunction, answered at module level: the emergency braking has no element of its own."""
    planner = ELEMENT_DEFINITIONS["VisionPilotSafetyGuardianPlanner"][0]
    assert {logical for logical, path in ALLOCATIONS.values() if path == planner} == {"warningRequester",
                                                                                     "drivingCommander"}
    doc = _doc("part def VisionPilotSafetyGuardianPlanner")
    for phrase in ("two ranges of that one planned acceleration (planning.cpp:113-121). The warning runs from -5.0 to "
                   "-3.0 m/s², and emergency braking lies below -5.0 m/s².",
                   "At the pin there is no emergency function apart from this planner",
                   "The plan's warnings go to the warning request publisher, which forms the warning request from "
                   "them. Phase 7's warning-state exchange from warning requester to driving commander has no "
                   "realization in the candidate.",
                   "REQ-DRIVING-042 holds only if planned acceleration reaches -3.0 m/s² at least 1.0 s of simulation "
                   "time before falling below -5.0 m/s². Phase 10 judges it."):
        assert phrase in doc, phrase
    assert "is realized in the process as the warnings of the same plan" not in doc
    assessor = _doc("part def VisionPilotPerceptionAndFusion")
    assert ("the three networks AutoSpeed, AutoSteer, and AutoDrive. Those networks run on ONNX Runtime with the CUDA "
            "provider in fp32 on the S-CORE host's GPU (vision_pilot.cpp:96-98, 138; onnx_engine.cpp:36-38, 63-76)") \
        in assessor
    for phrase in ("They compute no time to collision, needed deceleration, or imminence",
                   "They read no vehicle speed: the speed reaches the planner only."):
        assert phrase in assessor, phrase


def test_the_two_path_requirements_are_carried_by_the_publishing_definitions():
    code = _code()
    declared = {name: (source, target) for name, source, target in re.findall(
        r"\bdependency\s+(\w+)\s+from\s+(\w+)\s+to\s+(\w+)\s*;", code)}
    assert declared == PATH_DEPENDENCIES
    assert len(re.findall(r"\bdependency\b", code)) == len(PATH_DEPENDENCIES)
    for source, requirement in PATH_DEPENDENCIES.values():
        assert re.search(rf"\bpart\s+def\s+{source}\s*\{{", code), "the source is a part definition, not a connection"
        assert f"private import DE4SDV_DriverAssistanceNeedsRequirements::{requirement};" in code
    for definition, requirement in (("SCOREVehicleInterface", "REQ-DRIVING-038"),
                                    ("SCOREWarningRequestPublisher", "REQ-DRIVING-043")):
        assert f"the first hop of {requirement}" in _doc(f"part def {definition}")


def test_the_mw_com_hops_are_named_on_the_score_host_and_in_the_realization():
    host = _named_connections(_body_of_definition(HOST))
    assert host["drivingCommandOverSCORECommunication"] == ("assistanceSoftware.drivingCommandOut",
                                                           "actuationAdapter.drivingCommandIn")
    assert host["warningRequestOverSCORECommunication"] == ("assistanceSoftware.warningRequestOut",
                                                           "scoreServices.gatewayd.warningRequestIn")
    into_adapter = [name for name, (_, target) in host.items() if target.startswith("actuationAdapter.")]
    assert into_adapter == ["drivingCommandOverSCORECommunication"], \
        "the driving command reaches the actuation adapter on the mw::com event only"
    bound = _binds(_body_of_definition(HOST))
    assert [inner for outer, inner in bound if outer == "ackermannControlOut"] == ["actuationAdapter.ackermannControlOut"], \
        "the adapter alone writes the simulator's control"


def test_each_crossing_has_one_signal_mapping_with_a_complete_record():
    mappings = [(name, source, target, body) for name, kind, source, target, body in _allocations()
                if kind == "SystemToSoftwareSignalMappingCandidate"]
    assert [name for name, *_ in mappings] == list(SIGNAL_MAPPINGS)
    raw = _raw()
    for name, source, target, body in mappings:
        logical, path, short = SIGNAL_MAPPINGS[name]
        assert source == f"{LOGICAL_SYSTEM}::{logical}", name
        assert target == f"{SOFTWARE_CHAIN}.{path.replace('::', '.')}", name
        assert "::" not in target, "a chain through the realizing usage, not a qualified name"
        records = re.findall(r"\bitem\s+<'([^']+)'>\s+(\w+)\s*:\s*LogicalToSoftwareSignalMappingRecord\s*\{", body)
        assert records == [(short, f"{name}Record")], name
        record = braced_body(raw, f"item <'{short}'> {records[0][1]} : LogicalToSoftwareSignalMappingRecord")
        assert re.match(r"\s*doc\s*/\*", record), short
        stated = dict(re.findall(r'attribute\s*:>>\s*(\w+)\s*=\s*("(?:[^"\\]|\\.)*"|SignalMappingDisposition::\w+)\s*;',
                                 record))
        assert tuple(stated) == RECORD_ATTRIBUTES, (short, tuple(stated))
        for attribute, value in stated.items():
            assert len(value) > 12 and not re.search(r"\b(TBD|TBC|TODO)\b|<[^']", value), (short, attribute)
        assert stated["disposition"] == "SignalMappingDisposition::candidate", short
        assert stated["owner"] == '"DE4SDV maintainers"', short
        assert "none is started" not in stated["nextAction"], short
        assert "no runtime evidence of record" not in stated["evidenceOrGap"], short
    for name in ("SystemToSoftwareSignalMappingCandidate", "LogicalToSoftwareSignalMappingRecord",
                 "SignalMappingDisposition"):
        assert f"private import DE4SDV_MethodProcess::{name};" in _code(), name
    # each element that realizes a logical element and has a directed port has a mapping for each element it carries
    mapped = {(logical, path.rsplit("::", 1)[0]) for logical, path, _ in SIGNAL_MAPPINGS.values()}
    assert mapped == set(ALLOCATIONS.values())


def test_mapping_qualification_stays_open_after_the_modified_build_ran():
    assert list(RECORD_REQUIREMENTS) == [short for _, _, short in SIGNAL_MAPPINGS.values()]
    for short, requirements in RECORD_REQUIREMENTS.items():
        action = _record_value(short, "nextAction")
        left = re.search(r"check this mapping against REQ-DRIVING-(.+)$", action)
        assert left, (short, action)
        assert _expand(left.group(1)) == requirements, (short, left.group(1))
        evidence = _record_value(short, "evidenceOrGap")
        assert "S1 covers the modified build only and does not qualify this mapping" in evidence, short
    speed = _record_value("MAP-DRIVING-DA-VEHICLE-SPEED", "evidenceOrGap")
    assert "VC-DRIVING-036 and VC-DRIVING-037 failed" in speed
    warning = _record_value("MAP-DRIVING-DA-WARNING-REQUEST", "nextAction")
    assert warning.startswith("measure warning delivery time")


def test_the_records_say_what_each_item_is_and_where_the_vss_typing_is():
    for short in NO_VEHICLE_SIGNAL:
        assert "no vehicle signal" in _record_value(short, "semanticSource"), short
    speed = _record_value("MAP-DRIVING-DA-VEHICLE-SPEED", "semanticSource")
    assert "Vehicle_Speed [km/h]" in speed
    rule = _record_value("MAP-DRIVING-DA-VEHICLE-SPEED", "transformationRule")
    for phrase in ("speed = |velocity| * 3.6 as the VSS km/h value", "speed / 3.6 in m/s",
                   "the speed reaches the planner only, not the perception"):
        assert phrase in rule, phrase
    command = _record_value("MAP-DRIVING-DA-COMMAND", "semanticSource")
    assert "Vehicle_ADAS_Driving_Command_Acceleration [m/s^2]" in command
    assert "Vehicle_ADAS_Driving_Command_SteeringAngle [degrees]" in command
    assert "REQ-DRIVING-038" in _record_value("MAP-DRIVING-DA-COMMAND", "softwareContractArtifact")
    warning = _record_value("MAP-DRIVING-DA-WARNING-REQUEST", "semanticSource")
    assert warning.startswith("the warning request of the candidate, typed at the port by "
                              "Vehicle_ADAS_AEBS_DriverWarning_IsActive")
    artifact = _record_value("MAP-DRIVING-DA-WARNING-REQUEST", "softwareContractArtifact")
    for hop in ("mw::com", "gatewayd", "someipd", "SOME/IP", "VXLAN", "Data Tunnel", "SDV Gateway",
                "REQ-DRIVING-043"):
        assert hop in artifact, hop
    assert "open until phase 10" in _record_value("MAP-DRIVING-DA-WARNING-REQUEST", "softwareContractMessage")
    assessment = _record_value("MAP-DRIVING-DA-ASSESSMENT", "transformationRule")
    assert ("the candidate computes no time to collision, no needed deceleration and no imminence, so the assessment of "
            "phase 6 is realized in part, and phase 10 judges the imminence from the simulator's ground truth") \
        in assessment
    record = _record_value("MAP-DRIVING-DA-CANDIDATE-RECORD", "softwareContractField")
    for phrase in ("vision_pilot.conf", "H.yaml", "the DE4SDV interface configuration", "the mw::com manifest",
                   "the network files", "the working directory"):
        assert phrase in record, phrase
    assert "never empty (gapCandidateBehaviorUnverified)" in _record_value("MAP-DRIVING-DA-CANDIDATE-RECORD",
                                                                          "transformationRule")


def test_the_warning_request_record_divides_the_share_of_the_path_and_the_presentation():
    timing = _flat(_record_value("MAP-DRIVING-DA-WARNING-REQUEST", "timingQualityAndState"))
    assert WARNING_SHARE in timing
    assert timing.endswith(WARNING_SHARE_BASIS)
    for figure in UNRECORDED_FIGURES:
        assert figure not in _raw() and figure not in GUIDE.read_text(encoding="utf-8"), figure


def test_a_warning_is_requested_for_the_forward_collision_warning_and_for_the_emergency_braking():
    """Both ranges of the one planned acceleration request the warning, so a plan that goes straight to the
    emergency braking still requests one. The rule is stated three times, and each copy is pinned."""
    rule = _record_value("MAP-DRIVING-DA-WARNING-REQUEST", "transformationRule")
    assert rule.startswith("requested = the plan's warnings hold FCW or AEB; issueTime = the capture simulation time "
                           "of the frame the plan was computed from; ")
    publisher = _doc("part def SCOREWarningRequestPublisher")
    assert "requested is true while the plan holds a forward-collision warning or an emergency braking" in publisher
    assert ("The issue time is the capture simulation time of the frame the plan was computed from. The interface "
            "module keeps that capture time from the camera interface for the pass.") in publisher
    assert _record_value("MAP-DRIVING-DA-PLANNED-WARNINGS", "softwareContractField").endswith(
        "the publisher reads FCW and AEB")
    assert _record_value("MAP-DRIVING-DA-PLANNED-WARNINGS", "transformationRule").startswith(
        "FCW for a planned acceleration from -5.0 to -3.0 m/s², AEB below -5.0 m/s² (planning.cpp:113-121)")


def test_the_command_record_places_the_detectable_form_the_rejection_and_the_steering_sign():
    unit = _record_value("MAP-DRIVING-DA-COMMAND", "dataTypeAndUnit")
    for phrase in ("steeringAngle float degrees, positive to the left", "issueTime in simulation seconds",
                   "sequenceCount an unsigned 32-bit count from 1 in each run",
                   "checkValue the CRC-32 over the other fields"):
        assert phrase in unit, phrase
    # the sign of the VSS steering angle is the extension's, read from the extension (review R10, P4)
    extension = braced_body(EXTENSIONS.read_text(encoding="utf-8"),
                            "@VssSignalMetadata about Vehicle_ADAS_Driving_Command_SteeringAngle")
    assert "Positive = degrees to the left." in extension
    timing = _record_value("MAP-DRIVING-DA-COMMAND", "timingQualityAndState")
    assert timing == ("one command per plan; none before the candidate record has arrived (REQ-DRIVING-044); the "
                      "issue time is the capture simulation time of the frame the command was computed from")
    rule = _record_value("MAP-DRIVING-DA-COMMAND", "transformationRule")
    assert rule.startswith("acceleration unchanged; " + STEERING_RULE)
    assert "steeringAngle = steering[1]" not in rule and "lateral_" not in _raw(), "the sign follows upstream's path"
    for phrase in ("speed = max(0, v + 2 * acceleration) with v the speed of the ego vehicle in the newest world "
                   "snapshot", "acceleration unchanged and jerk = 10.0",
                   "(carla_control_publisher_node.py:44-53); steerSpeed stays at its default of 0.0"):
        assert phrase in rule, phrase
    assert rule.endswith(REJECTION_RULE)
    # the second copy of the sign, in the plan record (each copy is pinned)
    assert _record_value("MAP-DRIVING-DA-PLAN", "dataTypeAndUnit") == (
        "acceleration float m/s², negative decelerates; steering a tyre angle in rad, taken in the sign of CARLA's "
        "steer, positive to the right, as upstream's own simulator path takes it (ASM-DRIVING-006)")
    assert _record_value("MAP-DRIVING-DA-COMMAND", "nextAction").startswith(
        "review the S1 calibrations of ASM-DRIVING-005 and ASM-DRIVING-006")


def test_the_capture_time_travels_inside_the_interface_module_and_dropped_images_are_counted():
    """Review R2, R3 and R4: the frame reaches the loop without a time, so the interface module keeps it; the
    candidate's fusion takes two processed frames as 0.1 s apart, so each dropped image is counted and a run with one
    in its judged window is not judged; the issue time and the world time are read on one clock."""
    camera = _doc("part def SCORECameraInterface")
    for phrase in ("It drops older images and counts each dropped image, as upstream's own camera interface counts "
                   "dropped frames.",
                   "The frame enters the loop without a time (camera_interface.hpp:18). The module keeps its capture "
                   "time: the simulation time of the world snapshot in which the image was rendered. In the same pass "
                   "of the loop, sibling modules (the vehicle interface and warning request publisher) read that "
                   "capture time."):
        assert phrase in camera, phrase
    vehicle = _doc("part def SCOREVehicleInterface")
    assert ("- the issue time: the capture simulation time of the source frame, kept by the interface module from "
            "the camera interface for the pass;") in vehicle
    timing = _record_value("MAP-DRIVING-DA-CAMERA-IMAGE", "timingQualityAndState")
    assert timing == ("one image per 0.1 s of simulation time; the camera interface hands on the newest image, drops "
                      "older ones and counts each image it drops; the candidate's fusion takes two processed frames "
                      "as 0.1 s apart, its nominal step, since no step is passed to it (longitudinal_fusion.hpp:40, "
                      "inference.cpp:206-207), so every run reports the images dropped, and phase 10 judges no run "
                      "whose judged window holds a dropped image; the capture time is the simulation time of the "
                      "world snapshot the image was rendered in")
    field = _record_value("MAP-DRIVING-DA-CAMERA-IMAGE", "softwareContractField")
    assert field.endswith("out: the image to the loop, candidate, and its capture time to the vehicle interface and "
                          "the warning request publisher inside the interface module, candidate")
    assert "frame index" not in _raw() and "frame index" not in GUIDE.read_text(encoding="utf-8")


def test_the_texts_place_the_seam_the_hashes_and_the_record_delivery_as_the_pinned_code_does():
    """Review R5, R13 and R11: the interface selection runs once in the main function, the record hashes what the
    process reads for its configuration, and the delivery of the record to a later subscriber is a readiness item."""
    assert "main loop (VisionPilot/app/vision_pilot.cpp:59-79" not in _head()
    application = _doc(f"part def {APPLICATION}")
    assert ("Before the loop, its main function takes the S-CORE branch beside the existing interface selection "
            "(vision_pilot.cpp:59-79). In the loop, after the write at vision_pilot.cpp:174, it hands the plan's "
            "warnings to the warning request publisher.") in application
    hashed_doc = ("the SHA-256 of each configuration, calibration, manifest, and network file that the candidate's "
                  "process reads")
    hashed_record = ("the SHA-256 of each configuration, calibration, manifest and network file that the candidate's "
                     "process reads")
    recorder = _doc("part def CandidateIdentityRecordingApplication")
    assert hashed_doc in recorder and "opens" not in recorder
    assert hashed_record in _record_value("MAP-DRIVING-DA-CANDIDATE-RECORD", "softwareContractField")
    assert _record_value("MAP-DRIVING-DA-CANDIDATE-RECORD", "timingQualityAndState").endswith(
        "the record has to reach the vehicle interface, which subscribes after it was published; how mw::com "
        "delivers it is a readiness item (phase8ScoreIntegrationPlaced)")


# -- what the package records --------------------------------------------------------------------------------------


def test_the_package_head_records_the_owner_decision_of_2026_11_15():
    head = _head()
    for statement in OWNER_DECISION:
        assert statement in head, statement
    for statement in CARRIED_OVER:
        assert statement in head, statement
    for statement in GPU_DECISION:
        assert statement in head, statement
    for statement in SIMULATOR_DECISION:
        assert statement in head, statement
    assert head.index(GPU_DECISION[0]) < head.index(SIMULATOR_DECISION[0]) < head.index(
        "Carried over from the dated decisions of INC-DRIVING-001"), "decisions of this phase, not ones carried over"
    for alternative in ALTERNATIVES:
        assert alternative in head, alternative
    assert ("the simulator receives the candidate's steering unchanged and the planned acceleration, as on that path. "
            "That the vehicle follows the commanded deceleration is ASM-DRIVING-005, and that the candidate's steering "
            "turns it toward its lane centre is ASM-DRIVING-006.") in head
    for phrase in ("An allocation here is a responsibility assignment, no deployment, execution or runtime claim; a "
                   "signal mapping is no interoperability claim",
                   "Nothing in this package claims a requirement met or a case run."):
        assert phrase in head, phrase


def test_the_package_head_records_the_decisions_of_2026_11_17_after_those_of_2026_11_15():
    head = _head()
    for statement in (*STEP_DECISION, *SIMULATOR_HOST_DECISION, *VISUALIZATION_DECISION):
        assert statement in head, statement
    assert head.index(SIMULATOR_DECISION[-1]) < head.index(STEP_DECISION[0]) < head.index(
        SIMULATOR_HOST_DECISION[0]) < head.index(VISUALIZATION_DECISION[0]) < head.index(
        "Carried over from the dated decisions of INC-DRIVING-001"), "this phase's decisions in the order of their days"
    # the decisions of 2026-11-15 and the clock record of 2026-11-08 stay as they were decided
    assert SIMULATOR_DECISION[1] in head and CARRIED_OVER[0] in head and CARRIED_OVER[1] in head
    # the alternative of 2026-11-17 for the warning's presentation: recorded and not selected
    for statement in HAR_ALTERNATIVE:
        assert statement in head, statement
    assert head.index("Alternatives recorded and not selected:") < head.index("ALT-DRIVING-ROS2BRIDGE-001") < \
        head.index(HAR_ALTERNATIVE[0]) < head.index("The S-CORE path and the AAOS SDV are System 1 parts"), \
        "the third alternative closes the list"


def test_the_package_head_records_the_adapter_counting_decision_after_those_of_2026_11_17():
    head = _head()
    for statement in COUNTING_DECISION:
        assert statement in head, statement
    assert head.index(VISUALIZATION_DECISION[-1]) < head.index(COUNTING_DECISION[0]) < head.index(
        "Carried over from the dated decisions of INC-DRIVING-001"), "this phase's decisions in the order of their days"
    assert not re.search(r"(?i)\bthe owner (?:said|answered|wrote)\b", head), "a decision, never a quote"


def test_the_package_head_records_the_upstream_contact_decision_after_the_counting_decision():
    """The upstream contact decision of 2026-11-18 is a dated record of its own, after the counting decision of the
    same day, and no longer a sentence of the S-CORE interface decision of 2026-11-15."""
    head = _head()
    for statement in CONTACT_DECISION:
        assert head.count(statement) == 1, statement
    assert head.index(COUNTING_DECISION[-1]) < head.index(CONTACT_DECISION[0]) < head.index(
        "Carried over from the dated decisions of INC-DRIVING-001"), "this phase's decisions in the order of their days"
    interface_decision = head[head.index(OWNER_DECISION[0]):head.index(GPU_DECISION[0])]
    assert interface_decision.rstrip().endswith("REQ-DRIVING-044's record carries the difference."), \
        "the decision of 2026-11-15 ends with the difference the record carries"
    assert "VisionPilot maintainers" not in interface_decision and "2026-11-18" not in interface_decision
    assert head.count("the upstream contact decision of 2026-11-18") == 1


def test_the_package_head_records_the_check_value_bound_decision_after_those_of_2026_11_18():
    head = _head()
    for statement in CHECK_VALUE_DECISION:
        assert head.count(statement) == 1, statement
    assert head.index(CONTACT_DECISION[-1]) < head.index(CHECK_VALUE_DECISION[0]) < head.index(
        "Carried over from the dated decisions of INC-DRIVING-001"), "this phase's decisions in the order of their days"


def test_the_cost_of_a_rejection_is_bounded_to_the_corruptions_the_check_value_detects():
    """The check-value bound decision of 2026-11-21: the sentence that no rejection makes later valid commands fail
    holds for the corruptions that the check value detects; the adapter's doc, the comment that the analysis of
    REQ-DRIVING-039 reads and the guide say what a corruption that the check value misses does, right after it."""
    model = _flat(_raw())
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    adapter = _doc(f"part def {ADAPTER}")
    rejection_comment = _comment("reqDetectableDrivingCommandRejection")
    assert model.count(COUNTING_COST) == 1 and model.count(COMMENT_COUNTING_COST) == 1
    assert model.count(MISSED_CORRUPTION) == 1 and model.count(COMMENT_MISSED_CORRUPTION) == 1
    assert guide.count(MISSED_CORRUPTION) == 1
    assert adapter.index(COUNTING_COST) < adapter.index(MISSED_CORRUPTION), "the bound follows the cost"
    assert rejection_comment.index(COMMENT_COUNTING_COST) < rejection_comment.index(COMMENT_MISSED_CORRUPTION)
    assert guide.index(COUNTING_COST) < guide.index(MISSED_CORRUPTION)
    for text in (model, guide):
        assert "a loss or a corruption costs the lost or corrupted command" not in text


def test_the_adapter_counts_from_the_last_received_command_whose_check_value_holds():
    """The adapter counting decision of 2026-11-18: one lost or late command, or one whose corruption the check
    value detects, no longer makes every later command fail its sequence count; the sender's count and the 0.1 s
    limit stay as they were. A command before the first world snapshot, or whose issue time is not a finite number,
    is rejected as a delay, as the bench code does."""
    doc = _doc(f"part def {ADAPTER}")
    # the checks in their order: the check value, then the sequence count, then the issue time
    order = [doc.index(phrase) for phrase in ("- Check value fails: reject the command (corruption)",
                                              "reject the command (repetition)", "reject the command (loss detected)",
                                              "If it trails by over 0.1 s, reject it (delay).")]
    assert order == sorted(order), "the rule reads in the order of the checks"
    model = _flat(_raw())
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    for statement in RETIRED_COUNTING_STATEMENTS:
        assert statement not in model and statement not in guide, statement
    assert model.count(COUNTING_COST) == 1 and "(adapter counting decision of 2026-11-18)" in doc
    # a command with no world time to compare with is rejected as a delay, as the bench code does (review R9)
    assert doc.count(NO_WORLD_TIME) == 1
    assert doc.index("If it trails by over 0.1 s, reject it (delay).") < \
        doc.index(NO_WORLD_TIME) < doc.index(COUNTING_COST), "beside the issue-time check, before the cost"
    # the record keeps the 0.1 s limit and the sender's count from 1 in each run
    assert "0.05 s" not in doc and "more than 0.1 s of simulation time" in REJECTION_RULE
    assert "sequenceCount an unsigned 32-bit count from 1 in each run" in _record_value(
        "MAP-DRIVING-DA-COMMAND", "dataTypeAndUnit")


def test_the_step_decision_writes_the_step_limits_in_simulation_time():
    """The step decision of 2026-11-17 halves the step: a limit written as one step would halve with it, so the
    delay limit and the camera rate are written in simulation time, as they were meant (0.1 s)."""
    model = _flat(_raw())
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    for statement in RETIRED_STEP_STATEMENTS:
        assert statement not in model and statement not in guide, statement
    assert REJECTION_RULE in _record_value("MAP-DRIVING-DA-COMMAND", "transformationRule")
    assert _record_value("MAP-DRIVING-DA-CAMERA-IMAGE", "softwareContractMessage") == (
        "in: one RGB image per 0.1 s of simulation time, every second simulation step (the step decision of "
        "2026-11-17), with its frame number and simulation time, candidate; out: one image per pass of the loop, "
        "candidate")
    assert _record_value("MAP-DRIVING-DA-CAMERA-IMAGE", "timingQualityAndState").startswith(
        "one image per 0.1 s of simulation time;")
    assert "0.05 s" not in _doc(f"part def {ADAPTER}"), "the delay limit stays 0.1 s of simulation time"


def test_the_gpu_decision_retires_the_processor_statements():
    """The readiness probe and the GPU decision of 2026-11-15 settle what phase 8 left open: no text keeps it open."""
    model = _flat(_raw())
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    for statement in RETIRED_HOST_STATEMENTS:
        assert statement not in model and statement not in guide, statement


def test_the_recorder_probe_closes_the_readiness_item():
    """The readiness probe of the recorder on 2026-11-17 answered the readiness item: no text keeps it open, and the
    package head, the comment and the guide state the measured delay and the owner's choice to keep the recorder."""
    model = _flat(_raw())
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    for statement in RETIRED_RECORDER_STATEMENTS:
        assert statement not in model and statement not in guide, statement
    comment = _comment("phase8VisualizationRecorderPlaced")
    assert comment.index("41.6 ms to 43.6 ms") < comment.index("missed by 0.8 ms") < comment.index(
        "the owner kept the recorder in every run")


def test_the_simulator_decision_moves_the_bench_to_carla_1_0():
    """The simulator decision of 2026-11-15: the bench's server, its client library and the contract strings name
    CARLA 1.0; CARLA 0.9.16 stays where it is upstream's path or the clock record of 2026-11-08."""
    model = _flat(_raw())
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    for statement in RETIRED_SIMULATOR_STATEMENTS:
        assert statement not in model and statement not in guide, statement
    camera = _doc("part def SCORECameraInterface")
    assert ("A simulator client (CARLA 1.0 C++ client library) receives front-camera images over the bench network.") \
        in camera
    assert _record_value("MAP-DRIVING-DA-CAMERA-IMAGE", "softwareContractArtifact").startswith(
        "in: the camera sensor stream of the simulator client library of CARLA 1.0, an RGB camera as in upstream's "
        "rig (Simulation/CARLA/ROS2/config/carla916.json:5-15), candidate;")
    assert _record_value("MAP-DRIVING-DA-VEHICLE-SPEED", "softwareContractArtifact").startswith(
        "in: the velocity of the ego vehicle in the world snapshot of the simulator client library of CARLA 1.0, "
        "candidate;")
    assert CARRIED_OVER[0] in _head(), "the clock record of 2026-11-08 stays as it was decided"


def test_the_comments_record_what_phase_8_settled_on_the_framing_records():
    code = _code()
    declared = {name: tuple(part.strip() for part in about.split(",")) for name, about in re.findall(
        r"\bcomment\s+(\w+)\s+about\s+([\w,\s]+?)\s*(?=$|\n)", code, re.M)}
    probes = {"phase8ProcessorInferenceNotHeld", "phase8SimulatorPathHeld"}
    evidence = (VERIFICATION / "driver_assistance_verification_evidence.sysml").read_text(encoding="utf-8")
    assert declared == {k: v for k, v in COMMENTS.items() if k not in probes}
    for name in probes:
        target, = COMMENTS[name]
        assert f"comment {name} about {target}" in strip_comments(evidence)
    for name, statements in COMMENT_STATEMENTS.items():
        text = _comment(name, evidence if name in probes else None)
        for statement in statements:
            assert statement in text, (name, statement)
    for gap in ("gapNoSeparateEmergencyFunction", "gapWarningOutput", "gapCandidateBehaviorUnverified",
                "gapScoreIntegration"):
        assert f"private import DE4SDV_DriverAssistanceSystem::{gap};" in code, gap
    for assumption in ("asmProcessorInferenceSufficient", "asmSimulatorPathUsable"):
        assert assumption not in code
        assert f"item {assumption} : IncrementAssumption" in strip_comments(evidence)
    assert "private import DE4SDV_DriverAssistanceNeedsRequirements::reqDetectableDrivingCommand;" in code


def test_the_assumption_of_the_realization_is_recorded_with_its_short_name_and_no_gap_is_added():
    code = _code()
    assert dict(re.findall(r"\bitem\s+<'(ASM-DRIVING-\d{3})'>\s+(\w+)\s*:\s*IncrementAssumption\s*\{", code)) == ASSUMPTIONS
    assert not re.search(r"<'GAP-DRIVING-\d{3}'>", code), "the open points stay with the framing's records"
    assert len(re.findall(r"<'(?:ASM|GAP)-[A-Z]+-\d{3}'>", code)) == 2
    doc = _doc("item <'ASM-DRIVING-005'> asmActuationFollowsCommandedDeceleration : IncrementAssumption")
    for statement in ASSUMPTION_STATEMENTS:
        assert statement in doc, statement
    steering = _doc("item <'ASM-DRIVING-006'> asmCandidateSteeringTurnsTowardLaneCentre : IncrementAssumption")
    for statement in STEERING_ASSUMPTION_STATEMENTS:
        assert statement in steering, statement
    assert "private import DE4SDV_IncrementGovernance::*;" in code


def test_the_slice_names_no_upstream_thread_and_no_reading_the_maintainers_have_not_seen():
    raw = _raw()
    flat = _flat(raw)
    assert not re.search(r"(?i)\b(?:issue|pull request|PR)\s*#?\d+|#\d{2,}", flat), "no upstream issue or PR number"
    assert not re.search(r"(?i)\bpull requests?\b", flat)
    for reading in UNSHOWN_READINGS:
        assert reading not in raw, reading
    assert not re.search(r"(?i)\b(?:the owner said|owner's words|in his words)\b", flat), "decisions, never quotes"
    assert not re.search(r"(?i)\b(?:clause|paragraph|annex)\s+\d", flat), "regulation titles, not clause numbers"


def test_the_element_docs_make_no_assurance_claim():
    declarations = [f"part def {d}" for d in ELEMENT_DEFINITIONS]
    declarations += [f"part def {name}" for name in NOT_ELEMENTS]
    for declaration in declarations:
        doc = _doc(declaration)
        found = [word for word in CLAIM_WORDS if word in doc.lower()]
        assert not found, (declaration, found)
    assert not [word for word in CLAIM_WORDS if word in _head().lower()]
    assert not re.search(r"\b(realizedBy|deployedTo|validatedBy|constrainedBy|satisfy|verify)\b",
                         re.sub(r'"(?:[^"\\]|\\.)*"', '""', _code()))


# -- views ---------------------------------------------------------------------------------------------------------


def test_the_package_publishes_exactly_one_view_per_question():
    declared = re.findall(r"^\s*view\s+(\w+)\s*(?::\s*(?!>)[\w:]+)?\s*\{", _code(), re.M)
    assert sorted(declared) == sorted(VIEWS) and len(declared) == 3


@pytest.mark.parametrize("view_name", sorted(VIEWS), ids=sorted(VIEWS))
def test_each_view_frames_its_concerns_and_exposes_its_content(view_name):
    view_type, render, exposes, viewpoint_type, frames = VIEWS[view_name]
    code = _code()
    header = rf"\bview\s+{view_name}\s*" + (rf":\s*{re.escape(view_type)}\s*" if view_type else "") + r"\{"
    assert re.search(header, code), view_name
    view = braced_body(code, f"view {view_name}" + (f" : {view_type}" if view_type else ""))
    viewpoint = braced_body(view, "viewpoint")
    assert re.findall(r"\bframe\s+(\w+)\s*;", viewpoint) == frames
    assert re.search(rf"viewpoint\s+\w+\s*:\s*{viewpoint_type}\s*\{{", view), view_name
    assert len(re.findall(r"\bviewpoint\b", view)) == 1
    assert re.findall(r"\bexpose\s+([\w:*]+)\s*;", view) == exposes
    if render:
        assert render in view
        assert "filter not (@ SysML::AllocationUsage);" in view, "SysIDE draws the package's allocations otherwise"
    else:
        assert "render as" not in view, "the view type selects the kind"


def test_the_tree_and_the_path_view_take_the_forms_the_precedent_rendered():
    code = _code()
    tree = braced_body(code, f"view {STRUCTURE_VIEW}")
    assert "filter not (@ SysML::BindingConnectorAsUsage);" in tree, "a bind draws as a box with two ends in a tree"
    path = braced_body(code, f"view {PATH_VIEW}")
    assert "attribute depth = -1;" in path and "attribute showAnnotationRows = false;" in path
    assert "BindingConnectorAsUsage" not in path, "the host's and the process's binds draw as edges between exposed ports"
    doc = _doc(f"view {PATH_VIEW}")
    for phrase in ("scoreCommandAndWarningPathConcern", "emergencyBrakingIndependenceConcern",
                   "the only writer of the simulator's Ackermann control",
                   "Emergency braking leaves in that one driving command.",
                   "not a function-by-software matrix", "The guests are drawn in the structure tree only."):
        assert phrase in doc, phrase


def test_the_matrix_maps_the_logical_elements_to_the_software_with_reference_elements():
    view = braced_body(_code(), f"view {MATRIX_VIEW} : MVD::MatrixView")
    rows = braced_body(view, "view :>> rowView")
    columns = braced_body(view, "view :>> columnView")
    cells = braced_body(view, "view :>> cellView")
    assert re.findall(r"\bexpose\s+([\w:]+)\s*;", rows) == [f"{LOGICAL_SYSTEM}::{element}" for element in LOGICAL_ELEMENTS]
    assert len(re.findall(r"\bexpose\s+([\w:]+)\s*;", columns)) == 6
    for axis in (rows, columns):
        assert "attribute :>> includeReferenceElements = true;" in axis
        assert "attribute :>> representation = Rep::name;" in axis
    assert f"expose {PACKAGE}::*;" in cells
    assert "attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;" in cells
    from scripts.render_grid_csv import GRID_METADATA

    metadata = GRID_METADATA[f"matrix-{MATRIX_VIEW}"]
    assert metadata.title and "four logical elements" in metadata.description and "six software elements" in \
        metadata.description


@pytest.mark.parametrize("concern_name", sorted(CATALOGUE_CONCERNS), ids=sorted(CATALOGUE_CONCERNS))
def test_each_phase_8_concern_is_typed_by_the_catalogue_and_held_by_the_party_it_serves(concern_name):
    catalogue, stakeholders = CATALOGUE_CONCERNS[concern_name]
    concern = braced_body(_code(), f"concern {concern_name} : {catalogue}")
    members = re.findall(r"\b(subject|stakeholder)\b", concern)
    assert members and members[0] == "subject"
    assert set(re.findall(r"\bstakeholder\s+\w+\s*:\s*(\w+)\s*;", concern)) == stakeholders
    assert "need" in _doc(f"concern {concern_name} : {catalogue}")


def test_the_phase_1_physical_concerns_are_framed_here_in_their_domain_and_need_no_deviation():
    framing = strip_comments(FRAMING.read_text(encoding="utf-8"))
    code = _code()
    for concern, catalogue in FRAMING_CONCERNS.items():
        assert re.search(rf"\bconcern\s+{concern}\s*:\s*{catalogue}\b", framing), concern
        assert f"private import DE4SDV_DriverAssistanceSystem::{concern};" in code, concern
        assert not re.search(rf"\bconcern\s+{concern}\b", code), "framed, never redeclared"
    import test_views_per_phase as views

    assert not [key for key in views.KNOWN_DEVIATIONS if key[0] == "INC-DRIVING-002"], "the method's own list"


# -- registrations -------------------------------------------------------------------------------------------------


def test_the_allocation_file_is_governed_with_its_six_endpoint_definitions():
    import test_trace_allocation_completeness as trace

    assert trace.ASSIST_P == MODEL
    assert trace.ALLOCATION_FILES[trace.ASSIST_P] == (
        (trace.ASSIST_P, trace.ASSIST_L), {(trace.LOGICAL, trace.PHYSICAL): 7},
        {"SystemToSoftwareSignalMappingCandidate": 8}, (trace.LOGICAL, trace.PHYSICAL))
    assert trace.GOVERNED[trace.ASSIST_P] == set(ELEMENT_DEFINITIONS)
    assert trace.LAYER_ANCHORS[trace.ASSIST_P] == ("PhysicalSoftwareRealization", {REALIZATION})
    assert trace.ASSIST_P in trace.LINEAGE_FILES


def test_the_guide_describes_phase_8_and_names_the_next_work():
    guide = GUIDE.read_text(encoding="utf-8")
    flat = " ".join(guide.split())
    order = [guide.index(heading) for heading in ("## Logical architecture (Phase 7)",
                                                  "## Physical and software realization (Phase 8)",
                                                  "## Current gaps and evidence limits")]
    assert order == sorted(order)
    section = " ".join(guide.split("## Physical and software realization (Phase 8)", 1)[1].split("\n## ", 1)[0].split())
    for phrase in ("(../../textual-notation-of-model/packages/shared-assets/adas-ad/"
                   "driver_assistance_physical_software_realization.sysml)",
                   "On 2026-11-15, the owner chose to make the candidate's process an Eclipse S-CORE application "
                   "through a DE4SDV S-CORE interface module.",
                   "every verdict names the build, 014e0e7a with the DE4SDV S-CORE interface",
                   "carries both the warning requester and the driving commander. Both share the planner module",
                   "applies nothing in its place", "no stop response",
                   "gives 0.1 s of that budget to the path and 0.1 s to the presentation", "`ASM-DRIVING-005`",
                   "`reqDrivingCommandOverSCORE`", "`reqWarningRequestOverSCORE`",
                   "As that path does, it gives the simulator the candidate's steering unchanged.",
                   "so the vehicle interface negates the candidate's steering. The integration takes the candidate's "
                   "steering in the sign of CARLA's steer, which is positive to the right.",
                   "`ASM-DRIVING-006`", "counts dropped images",
                   "an S-CORE branch beside the existing interface selection in the application's main function, "
                   "before its loop",
                   "hashes every configuration, calibration, manifest, and network file that the candidate's process "
                   "reads",
                   "CARLA 0.9.16 in synchronous mode with a 0.1 s fixed step, wall-clock pace",
                   "2026-11-08", "2026-11-09",
                   "On 2026-11-15, the owner chose a dedicated NVIDIA L4 GPU on the S-CORE host for the candidate's "
                   "networks.",
                   "The Phase 8 readiness probe found the processor alone too slow for the 0.1 s cycle.",
                   "On the same day, the owner replaced CARLA 0.9.16 on Unreal Engine 4 with CARLA 1.0 on Unreal "
                   "Engine 5.8 for the bench's simulator. The owner selected the build that the readiness probe ran:",
                   "commit `14ac3b1a50` on CARLA's branch `ue58-dev`, two commits after tag `1.0`. That build comes "
                   "from CARLA's weekly package of 2026-11-15, of which DE4SDV keeps a copy",
                   "ran the C++20 client library inside an S-CORE process whose other code stays C++17",
                   "Upstream's camera rig sits on a vehicle that CARLA 1.0 does not have, so the bench mounts the "
                   "camera on another one.",
                   "The candidate itself has not yet driven on CARLA 1.0.",
                   "On 2026-11-17, the owner chose a fixed step of 0.05 s for the bench's simulator. That step lets "
                   "the bench render its recording view at 20 frames per second.",
                   "The actuation adapter's delay limit is written as 0.1 s of simulation time instead of one step.",
                   "On the same day, the owner chose an NVIDIA RTX PRO 6000 for the simulator host.",
                   "one NVIDIA L4 did not keep wall-clock pace, and the RTX PRO 6000 did.",
                   "The owner also chose to record the candidate's own visualization with each run. That "
                   "visualization is upstream's drawing of what the candidate perceives and plans over its camera "
                   "image.",
                   "It is not the driver's display; it goes only into the bench's recording.",
                   "Upstream's drawing in the loop stays switched off.",
                   "A readiness probe measured the recorder's cost. With the recorder on, the candidate gave its "
                   "command about 2 ms later at the median and about 6 ms later at the 99th percentile. That "
                   "99th-percentile delay was 0.8 ms over the bound that the probe had set, and the candidate dropped "
                   "no more images.",
                   "The owner kept the recorder in every run, so that each run's recording shows the run that is "
                   "judged, and every verdict states the delay.",
                   "The owner also chose to keep the collision warning on the application of the IVI VM for this "
                   "increment.",
                   "The High Availability Renderer of Android SDV's display safety was considered and not selected "
                   "(`ALT-DRIVING-HARWARNING-001`). It draws safety-relevant parts of the cluster display behind the "
                   "steering wheel in a separate guest, SDV Media. Android SDV's vehicle data has no collision "
                   "signal, and the renderer's reference application has no collision symbol or chime. Selecting it "
                   "would require DE4SDV to add all three and a bridge from SDV Core to SDV Media.",
                   # the adapter counting decision of 2026-11-18
                   "On 2026-11-18, the owner chose how the actuation adapter counts received commands: from the last "
                   "received command whose check value holds. Therefore, one lost or late command, or one whose "
                   "corruption the check value detects, does not make every later command fail its sequence count.",
                   "The adapter checks the check value, then the sequence count, then the issue time.",
                   "Its reference count is the highest sequence count among earlier commands of the run whose check "
                   "value holds. The reference count is 0 when the run starts, and the vehicle interface counts from "
                   "1.",
                   "A command whose check value fails is rejected as a corruption and leaves the reference count as "
                   "it is.",
                   "A command whose count is not greater than the reference count is rejected as a repetition and "
                   "leaves the reference count as it is.",
                   "A command whose count is more than one greater reveals a loss: it is rejected, and counting "
                   "resumes from it.",
                   "Consider a command whose count is one greater than the reference count. If its issue time is over "
                   "0.1 s of simulation time older than the newest world time, the adapter rejects it as a delay. "
                   "Otherwise, the adapter accepts it; either way, counting continues from it.",
                   COUNTING_COST,
                   MISSED_CORRUPTION,
                   "tests/test_driver_assistance_physical_software_realization.py"):
        assert phrase in section, phrase
    assert "- - " not in section, "each software element is one bullet"
    assert "VisionPilot/" not in section and ".cpp" not in section, "the guide carries no upstream paths"
    assert "like the VSS steering angle" not in section and "changes its sign" not in section, "review R1"
    assert "**Status: baselined (Phase 11).**" in flat
    assert "The increment ended at its baseline decision." in flat
    assert "its first gate is `verificationCaseVerifiesRequirement`" not in flat, "phase 10's first slice landed"
    assert "The next model obligation is **Phase 9**" not in flat
    assert "The next model obligation is **Phase 8**" not in flat
    check = " ".join(guide.split("## Check the framing change", 1)[1].split())
    assert "tests/test_driver_assistance_physical_software_realization.py" in check


def test_the_upstream_record_names_what_the_alternative_of_2026_11_17_read():
    record = UPSTREAM.read_text(encoding="utf-8")
    assert record.index("\n## VisionPilot\n") < record.index("\n## Android SDV display safety\n") < record.index(
        "\n## Questions requiring upstream engagement\n")
    section = record.split("\n## Android SDV display safety\n", 1)[1].split("\n## ", 1)[0]
    text = " ".join(section.split())
    assert ("Read for the alternative `ALT-DRIVING-HARWARNING-001` of the physical and software realization of "
            "INC-DRIVING-002 on 2026-11-17. The inspection used commit `951af0fd` of the display safety project, the "
            "head of its branch `android17-release`:") in text
    base = f"https://android.googlesource.com/platform/packages/services/display_safety/+/{DISPLAY_SAFETY_COMMIT}/"
    for path, finding in (
            ("service/vehicledata/sdv_vehicledata_catalog_v1/vehicledata_system.vsidl",
             "the publisher of the telltale status has 21 topics, from the oil pressure to the emergency light; none "
             "is a collision warning."),
            ("reference/harry-app-core/src/ui/model.rs",
             "the reference application binds the telltale symbols of its design, from the seatbelt to the turn "
             "signals; none is a collision warning."),
            ("service/harry-prebuilt/data/assets/sdv/config/harry-chimes-config.json",
             "the reference configuration has three chimes, an alert, a welcome sound and a seatbelt alert; none is a "
             "collision warning.")):
        assert f"({base}{path}):" in section, path
        assert finding in text, finding
    assert len(re.findall(r"android\.googlesource\.com/", record)) == 3, "every source link of the record is pinned"
    assert ("[Display safety](https://source.android.com/docs/automotive/sdv/display-safety), the page of 2026-09-24: "
            "the High Availability Renderer draws the safety-relevant and regulatory elements of the cluster display "
            "in SDV Media. Google provides reference implementations that carmakers customize.") in text


def test_the_upstream_record_names_what_phase_8_read_at_the_pin():
    record = UPSTREAM.read_text(encoding="utf-8")
    section = record.split("\n## VisionPilot\n", 1)[1].split("\n## ", 1)[0]
    text = " ".join(section.split())
    assert ("Read for the physical and software realization of INC-DRIVING-002 on 2026-11-15, at the same commit. "
            "Phase 8 takes that commit for the bench with the DE4SDV S-CORE interface module.") in text
    for path in ("VisionPilot/modules/safety_guardian/fusion/include/fusion/longitudinal_fusion.hpp",
                 "VisionPilot/modules/models/src/inference.cpp",
                 "VisionPilot/modules/sensing/camera_interface/include/camera_interface/camera_interface.hpp",
                 "VisionPilot/modules/middleware_interfaces/ros2_interface/vehicle_ros2_interface/src/"
                 "vehicle_ros2_interface.cpp",
                 "VisionPilot/modules/common/include/common/types.hpp",
                 "VisionPilot/modules/config/src/vision_pilot_config.cpp",
                 "VisionPilot/modules/engine/src/onnx_engine.cpp",
                 "Simulation/CARLA/ROS2/src/carla_bridge_bringup/scripts/config_carla.py",
                 "Simulation/CARLA/ROS2/config/carla916.json",
                 "Simulation/CARLA/ROS2/src/carla_control_publisher/carla_control_publisher/"
                 "carla_control_publisher_node.py"):
        assert f"https://github.com/autowarefoundation/vision_pilot/blob/{PIN}/{path}" in section, path
    assert f"https://github.com/autowarefoundation/vision_pilot/blob/{PIN}/VisionPilot/config/vision_pilot.conf#L11-L17" \
        in section, "the provider and the precision of the configuration that upstream ships"
    assert (f"https://github.com/carla-simulator/carla/blob/{CARLA_COMMIT}/Docs/python_api.md"
            "#carlavehicleackermanncontrol" in section), "the API reference of the Ackermann control the bench runs"
    assert ("https://github.com/carla-simulator/carla/blob/0.9.16/Docs/python_api.md#carlavehicleackermanncontrol"
            in section), "the API reference of the release that upstream's simulator path runs"
    assert "line 2 names the vehicle, `vehicle.lincoln.mkz_2020`. Lines 5 to 15 attach one RGB camera" in text
    assert ("https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/ros2/subscribers/"
            "AckermannControlSubscriber.cpp") in section
    assert "lateral_planning.cpp" not in section and "lateral_fusion.hpp" not in section, "the model cites neither"
    assert ("Read for an amendment of the physical and software realization of INC-DRIVING-002 on 2026-11-17, at the "
            "same commit.") in text
    for path in ("VisionPilot/app/vision_pilot.cpp#L174-L185",
                 "VisionPilot/modules/visualization/include/visualization/visual_interface.hpp#L56-L89"):
        assert f"https://github.com/autowarefoundation/vision_pilot/blob/{PIN}/{path}" in section, path
    for phrase in ("lines 13 to 18 give the closest object in the path with its distance and velocity, negative "
                   "while it approaches. Line 40 gives a nominal step of 0.10 s.",
                   "lines 152 to 154 keep the previous and the current processed frame, and lines 206 and 207 update "
                   "the fusion without a step", "line 18 returns the newest image alone",
                   "lines 64 to 68 publish the steering that the loop writes as it is",
                   "Line 49 gives the steering to the Ackermann control's steering angle without a change.",
                   "line 12 sets the control's steer to the message's steering angle",
                   "run the simulator in synchronous mode with a fixed step of 0.1 s",
                   "lines 32 to 46 create the session for the configured provider, cpu, cuda or tensorrt, and refuse "
                   "any other. Lines 63 to 76 create the CUDA session with ONNX Runtime's CUDA execution provider on "
                   "the configured device.",
                   "line 11 sets the provider to cuda and line 17 the precision to fp32",
                   "steer in rad (positive to the right), steer_speed in rad/s, speed in m/s, acceleration in m/s², "
                   "and jerk in m/s³. Each field has a default of 0.0.",
                   "When the visualization is switched on, lines 176 to 181 draw it in the loop onto the cropped and "
                   "resized image of the networks. In that case, those lines hand the drawn image to the data log.",
                   "lines 56 to 89 declare the interface of the application's visualization. Lines 77 to 82 declare "
                   "the function that draws a visualization frame from the image, inference result, plan, speed, and "
                   "speed limit."):
        assert phrase in text, phrase


def test_the_upstream_record_pins_the_carla_build_of_the_simulator_decision():
    """The simulator decision of 2026-11-15 pins a weekly build that CARLA overwrites: the record names it by commit,
    version string, package and digest, and says that DE4SDV keeps the copy. INC-DRIVING-001's bench keeps 0.9.16."""
    record = UPSTREAM.read_text(encoding="utf-8")
    section = " ".join(record.split("\n## CARLA\n", 1)[1].split("\n## ", 1)[0].split())
    for phrase in ("The driver-assistance bench of INC-DRIVING-002 runs CARLA 1.0 on Unreal Engine 5.8 instead "
                   "(the simulator decision of 2026-11-15 in [its realization]"
                   "(../../shared-assets/adas-ad/driver_assistance_physical_software_realization.sysml)). It uses commit "
                   f"[`{CARLA_COMMIT}`](https://github.com/carla-simulator/carla/tree/{CARLA_COMMIT}) of the branch "
                   "`ue58-dev`, two commits after the tag",
                   "(`a1770de89a6b93cda10b03f6eabb2a7a4ffb0f1d`), and a descendant of the inspected commit.",
                   "The server and the client built from it report the version `1.0-14ac3b1a5`.",
                   "The build is CARLA's weekly package for Linux of 2026-11-15, `CARLA_UE5_Weekly.tar.gz`: "
                   "14,096,474,749 bytes, SHA-256 "
                   "`2e45cc695a2b570a5a4dec3cc127b43f5a4b6bd99abb1e8716cf9ac063c94cca`.",
                   "CARLA replaces that download every week and had published no package of 1.0 on 2026-11-15, so "
                   "DE4SDV keeps a copy of this one.",
                   f"(https://github.com/carla-simulator/carla/blob/{CARLA_COMMIT}/CMake/Common.cmake#L5-L6), "
                   "lines 5 and 6), and the package has no `vehicle.lincoln.mkz_2020`."):
        assert phrase in section, phrase
    assert "The bench runs release 0.9.16: tag" in section, "INC-DRIVING-001's bench keeps its release"


def test_every_upstream_file_the_model_cites_by_line_is_in_the_upstream_record():
    """Review R9, generalized: each file that the model cites by line is read in upstream.md, by its file name."""
    record = UPSTREAM.read_text(encoding="utf-8")
    cited = sorted(set(re.findall(r"([\w./-]+\.(?:cpp|hpp|py|json|md)):\d", _raw())))
    assert len(cited) >= 12, cited
    assert not [path for path in cited if path.rsplit("/", 1)[-1] not in record]


#: The upstream contact decision of 2026-11-18: the draft goes to the VisionPilot maintainers after the CARLA runs.
CONTACT_IN_GUIDE = ("On 2026-11-18, the owner chose that nothing goes upstream before the scenarios of Phase 10 have "
                    "run in CARLA. After those runs, the VisionPilot maintainers receive a draft of the warning "
                    "output and the interface seam with the results. Nothing is posted without the owner (the "
                    "upstream contact decision of 2026-11-18).")
#: The contact as it stood before that decision, anywhere in the model and the guide.
RETIRED_CONTACT_STATEMENTS = ("Before phase 10 builds, the VisionPilot maintainers are shown a draft",
                              "Before Phase 10 builds, the VisionPilot maintainers are shown a draft",
                              "shown to the VisionPilot maintainers before phase 10 builds",
                              "shown to the VisionPilot maintainers before Phase 10 builds")


def test_the_upstream_contact_decision_moves_the_draft_after_the_carla_runs():
    """The upstream contact decision of 2026-11-18: nothing goes upstream before the scenarios of phase 10 have run
    in CARLA; the draft of the warning output and the interface seam then goes with the results."""
    evidence = ROOT / "textual-notation-of-model/packages/shared-assets/verification/driver_assistance_verification_evidence.sysml"
    model = _flat(_raw()) + " " + _flat(evidence.read_text(encoding="utf-8"))
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    for statement in RETIRED_CONTACT_STATEMENTS:
        assert statement not in model and statement not in guide, statement
    assert CONTACT_IN_GUIDE in guide
    assert CONTACT_DECISION[0] in _head()


def test_the_guide_records_the_upstream_contact_decision_apart_from_that_of_2026_11_15():
    """The guide's Phase 8 account of the S-CORE interface decision of 2026-11-15 ends at the candidate record; the
    upstream contact decision of 2026-11-18 is its own paragraph after it."""
    text = GUIDE.read_text(encoding="utf-8")
    paragraphs = [" ".join(p.split()) for p in text.split("\n\n")]
    interface = [p for p in paragraphs if p.startswith("The [physical and software realization]")]
    assert len(interface) == 1
    assert interface[0].endswith("(`gapCandidateBehaviorUnverified`).")
    assert "upstream contact decision" not in interface[0]
    following = paragraphs[paragraphs.index(interface[0]) + 1]
    assert following == CONTACT_IN_GUIDE

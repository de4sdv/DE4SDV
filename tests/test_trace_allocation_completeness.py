"""Relationship-redesign model completeness: allocatedTo endpoints, validation
planning and the governed transition record.

Lexical guards only. They do not parse SysML, resolve imports like the
licensed validator, or prove live API closure; privileged Syside validation
and ingestion remain separate gates.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from sysml_shapes import braced_body, code_with_offsets, strip_comments

ROOT = Path(__file__).resolve().parents[1]
FEATURES = ROOT / "textual-notation-of-model/packages/features"
SHARED_ASSETS = ROOT / "textual-notation-of-model/packages/shared-assets"
KERNEL = ROOT / "textual-notation-of-model/packages/methods/de4sdv"
TRACE_VOCABULARY = KERNEL / "de4sdv_trace_vocabulary.sysml"
TRACE_CONTRACT_DATA = KERNEL / "de4sdv_trace_contract_data.sysml"
#: The derivation connection lives with the trace relations; it is served through the frozen
#: derivation predicates and its own kernel class pin, not through a relation record.
DERIVATION_CONNECTION = "DerivesFromNeed"

VIS_F = SHARED_ASSETS / "verification/aebs_visualization_functional_architecture.sysml"
VIS_L = SHARED_ASSETS / "verification/aebs_visualization_logical_architecture.sysml"
VIS_P = SHARED_ASSETS / "verification/aebs_visualization_physical_software_realization.sysml"
VIS_N = SHARED_ASSETS / "verification/aebs_visualization_needs_requirements.sysml"
MW_N = SHARED_ASSETS / "platform-software/platform_software_needs_requirements.sysml"
MW_F = SHARED_ASSETS / "platform-software/platform_software_functional_architecture.sysml"
MW_L = SHARED_ASSETS / "platform-software/platform_software_logical_architecture.sysml"
MW_P = SHARED_ASSETS / "platform-software/platform_aaos_sdv_software_realization.sysml"
AEBS_P = SHARED_ASSETS / "adas-ad/aebs_physical_software_realization.sysml"
AEBS_F = SHARED_ASSETS / "adas-ad/aebs_functional_architecture.sysml"
AEBS_L = SHARED_ASSETS / "adas-ad/aebs_logical_architecture.sysml"
AEBS_NOMINAL = SHARED_ASSETS / "adas-ad/aebs_nominal_physical_software_realization.sysml"
AEBS_SIM = SHARED_ASSETS / "verification/aebs_simulation_deployment.sysml"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
AEBS_NEEDS = SHARED_ASSETS / "adas-ad/aebs_needs_requirements.sysml"
AEBS_ASSURANCE = SHARED_ASSETS / "verification/aebs_assurance_needs_requirements.sysml"
SCORE_P = SHARED_ASSETS / "platform-software/platform_score_software_realization.sysml"
DRIVING_N = SHARED_ASSETS / "adas-ad/closed_loop_driving_needs_requirements.sysml"
DRIVING_F = SHARED_ASSETS / "adas-ad/closed_loop_driving_functional_architecture.sysml"
DRIVING_L = SHARED_ASSETS / "adas-ad/closed_loop_driving_logical_architecture.sysml"
DRIVING_P = SHARED_ASSETS / "adas-ad/closed_loop_driving_physical_software_realization.sysml"
ASSIST_N = SHARED_ASSETS / "adas-ad/driver_assistance_needs_requirements.sysml"
ASSIST_F = SHARED_ASSETS / "adas-ad/driver_assistance_functional_architecture.sysml"
ASSIST_L = SHARED_ASSETS / "adas-ad/driver_assistance_logical_architecture.sysml"
ASSIST_P = SHARED_ASSETS / "adas-ad/driver_assistance_physical_software_realization.sysml"
HMI_N = SHARED_ASSETS / "hmi/hmi_display_needs_requirements.sysml"
HMI_F = SHARED_ASSETS / "hmi/hmi_display_functional_architecture.sysml"
HMI_L = SHARED_ASSETS / "hmi/hmi_display_logical_architecture.sysml"
HMI_P = SHARED_ASSETS / "hmi/hmi_display_physical_software_realization.sysml"
EE_N = SHARED_ASSETS / "ee-vehicle-network/ee_vehicle_network_needs_requirements.sysml"
EE_F = SHARED_ASSETS / "ee-vehicle-network/ee_vehicle_network_functional_architecture.sysml"
EE_L = SHARED_ASSETS / "ee-vehicle-network/ee_vehicle_network_logical_architecture.sysml"
EE_P = SHARED_ASSETS / "ee-vehicle-network/ee_vehicle_network_physical_ee_realization.sysml"
EE_SW = SHARED_ASSETS / "ee-vehicle-network/ee_vehicle_network_physical_software_realization.sysml"
ADAS_L = SHARED_ASSETS / "adas-ad/adas_logical_architecture.sysml"
VEHICLE_F = SHARED_ASSETS / "vehicle/vehicle_functional_architecture.sysml"
VEHICLE_L = SHARED_ASSETS / "vehicle/vehicle_logical_architecture.sysml"
VEHICLE_P = SHARED_ASSETS / "vehicle/vehicle_physical_architecture.sysml"
PLATFORM_SW = SHARED_ASSETS / "platform-software/platform_physical_software_realization.sysml"
ODD_N = SHARED_ASSETS / "adas-ad/odd_monitoring_needs_requirements.sysml"
ODD_F = SHARED_ASSETS / "adas-ad/odd_monitoring_functional_architecture.sysml"
ODD_L = SHARED_ASSETS / "adas-ad/odd_monitoring_logical_architecture.sysml"
ODD_P = SHARED_ASSETS / "adas-ad/odd_monitoring_physical_software_realization.sysml"

RETIRED_MARKERS = (
    "AllocatableFunction",
    "LogicalAllocationElement",
    "PhysicalAllocationElement",
    "ComputeNodeAllocationElement",
)
RETIRED_PHANTOM_CARRIERS = (
    "RequirementFunctionAssignment",
    "FunctionLogicalAssignment",
    "LogicalPhysicalAssignment",
)
FUNCTION, LOGICAL, PHYSICAL = "Function", "LogicalElement", "PhysicalElement"
REQUIREMENT = "RequirementCandidate"

# Governed root-only architectural layer anchors per file (ADR 0028).
LAYER_ANCHORS = {
    VIS_L: ("LogicalArchitecture", {"AEBSVisualizationLogicalSystem"}),
    VIS_P: ("PhysicalSoftwareRealization", {"AEBSVisualizationSoftwareRealization"}),
    MW_L: ("LogicalArchitecture", {"VehicleBaseServicesLogicalSystem"}),
    MW_P: ("PhysicalSoftwareRealization", {"AAOSSDVIntegrationSoftwareRealization"}),
    AEBS_L: ("LogicalArchitecture", {"VehicleTargetAEBSLogicalSystem"}),
    AEBS_ASSURANCE: ("LogicalArchitecture", {"AEBSTraceStewardshipLogicalSystem"}),
    AEBS_P: ("PhysicalSoftwareRealization", {"VehicleTargetAEBSSoftwareRealization"}),
    AEBS_NOMINAL: ("PhysicalSoftwareRealization", {"nominalCoordinator"}),
    AEBS_SIM: ("PhysicalSoftwareRealization", {"AEBSCandidateSoftwareRealization"}),
    SCORE_P: ("PhysicalSoftwareRealization", {"SCOREIntegrationSoftwareRealization", "adapter", "scoreServices"}),
    DRIVING_L: ("LogicalArchitecture", {"ClosedLoopDrivingLogicalSystem"}),
    DRIVING_P: ("PhysicalSoftwareRealization", {"ClosedLoopDrivingSoftwareRealization"}),
    ASSIST_L: ("LogicalArchitecture", {"DriverAssistanceLogicalSystem"}),
    ASSIST_P: ("PhysicalSoftwareRealization", {"DriverAssistanceSoftwareRealization"}),
    HMI_L: ("LogicalArchitecture", {"HmiDisplayLogicalSystem"}),
    HMI_P: ("PhysicalSoftwareRealization", {"HmiDisplaySoftwareRealization"}),
    EE_L: ("LogicalArchitecture", {"VehicleNetworkLogicalSystem"}),
    EE_P: ("PhysicalEERealization", {"VehicleNetworkEERealization", "CentralComputerNetworkEERealization"}),
    VEHICLE_P: ("PhysicalEERealization", {"VehicleEERealization"}),
    PLATFORM_SW: ("PhysicalSoftwareRealization", {"PlatformSoftwareRealization"}),
    EE_SW: ("PhysicalSoftwareRealization", {"VehicleNetworkSoftwareRealization", "ActuationECUSoftwareRealization"}),
    ODD_L: ("LogicalArchitecture", {"ODDComplianceMonitorLogicalSystem"}),
    ODD_P: ("PhysicalSoftwareRealization", {"ODDComplianceMonitorSoftwareRealization"}),
}
# Governed plain SysML v2 definitions per file: zero marker bases on any definition.
GOVERNED = {
    VEHICLE_F: {"VehicleFunctionalBoundary"},
    AEBS_NOMINAL: {"NominalAEBSCoordinatorRole"},
    VIS_F: {"ObserveAEBSSources", "AssembleVisualizationFrame", "ValidateFrame", "SuperviseHealth",
            "TransportFrame", "PublishToDisplayService", "RenderAEBSState",
            "RecordVisualizationEvidence"},
    VIS_L: {"NativeAEBSourceRole", "De4sdvCoordinatorSourceRole", "VisualizationSourceAdapterRole",
            "ReverseFrameTransportRole", "DisplayIngressRole", "DisplayServiceRole",
            "VisualizationApplicationRole", "VisualizationEvidenceRole",
            "VisualizationHealthSupervisorRole"},
    VIS_P: {"De4sdv009bCoordinatorExecution", "Ros2VisualizationSourceAdapter",
            "BoundedLengthDelimitedTransport", "SdvGatewayIngressService",
            "SdvGatewayDataTunnelService", "JavaCenterDisplayApplication",
            "VisualizationEvidenceRecorder"},
    MW_F: {"TranslateVehicleSignal", "ProxyDiagnosticAccess", "CoordinateLifecycle",
           "ForwardServiceHealth", "CoordinateIntegrationUpdate", "DiscoverAndBindService",
           "ProtectEmergencyInterventionPath", "CarryAEBSSignalFramesToHMI"},
    MW_L: {"SignalTranslator", "DiagnosticProxy", "LifecycleBridge", "HealthProxy",
           "UpdateCoordinator", "ServiceBindingManager", "HMIFrameRelay"},
    MW_P: {"SignalAccessClient", "DiagnosticAccessClient", "LifecycleClient", "HealthClient",
           "UpdateClient", "ServiceDiscoveryClient"},
    DRIVING_F: {"IdentifyRun", "AssembleCheckpointInputs", "PlanTrajectory", "SuperviseDrivingLoop",
                "CommandVehicle", "ApplyCommandsAtActuation", "PublishOperationalState"},
    DRIVING_L: {"InputConditioner", "TrajectoryPlanner", "LoopSupervisor", "VehicleCommander",
                "ActuationGateway", "OperationalStatePublisher"},
    DRIVING_P: {"InputConditioningActivity", "PlanInferenceActivity", "LoopSupervisionActivity",
                "VehicleCommandActivity", "ActuationAdapterApplication",
                "OperationalStatePublisherApplication"},
    ASSIST_F: {"IdentifyCandidate", "AssessVehicleAhead", "RequestCollisionWarning", "GiveDrivingCommand"},
    ASSIST_L: {"CandidateIdentityRecorder", "VehicleAheadAssessor", "CollisionWarningRequester",
               "DrivingCommander"},
    ASSIST_P: {"CandidateIdentityRecordingApplication", "SCORECameraInterface",
               "VisionPilotPerceptionAndFusion", "VisionPilotSafetyGuardianPlanner", "SCOREVehicleInterface",
               "SCOREWarningRequestPublisher"},
    HMI_F: {"RecordDisplayIdentity", "DrawScene", "JudgeCurrency", "ShowContent", "GiveCollisionWarning"},
    HMI_L: {"DisplayIdentityRecorder", "SceneDrawer", "DisplayPresenter"},
    HMI_P: {"DisplayIdentityRecordingService", "SceneDrawingApplication",
            "HighAvailabilityRenderer", "DisplayPlaneComposition"},
    EE_F: {"EERecordNetworkIdentity", "EESynchronizeNodeClocks",
           "EETakeDrivingCommand", "EECarryDrivingCommand",
           "EECarryCompetingBackgroundTraffic", "EECheckDrivingCommand",
           "EEApplyDrivingCommand"},
    EE_L: {"IdentityRecorder", "ClockSynchronizer",
           "CommandCarrier", "BackgroundCarrier",
           "ActuationEnd"},
    EE_P: {"EECentralComputerNetworkSide", "EEActuationZoneController",
           "EENonActuationZoneController", "EEActuationECU"},
    EE_SW: {"EENetworkIdentityRecorderService", "EENetworkGatewayService",
            "EEBackgroundTrafficService", "EECentralClockSyncService",
            "ZoneCommandGateway", "EthernetToCanTimeSynchronizationGateway",
            "NonActuationTrafficForwarder", "EthernetTimeSynchronizationClient",
            "ActuationCommandSupervisor", "CanTimeSynchronizationClient"},
    ODD_F: {"ODDLoadProjectedODDRuleset", "ODDRecordMonitorRunIdentity",
            "ODDSuperviseCODObservations", "ODDEvaluateCODCompliance",
            "ODDTriggerControlledDisengagement", "ODDGateHighwayEngagement",
            "ODDPublishMonitorStatus"},
    ODD_L: {"ODDRulesetAuthority", "ODDObservationSupervisor",
            "ODDComplianceEvaluator", "ODDEngagementGate",
            "ODDStatusPublisher"},
    ODD_P: {"ODDRulesetAndIdentityService", "ODDObservationIngressModule",
            "ODDComplianceEngineModule", "ODDEngagementGateModule",
            "ODDStatusPublisherModule"},
}
# Domain bases allowed on plain SysML v2 definitions (non-marker domain specialization).
ALLOWED_DOMAIN_BASES = {
    VEHICLE_F: {"VehicleSystem"},
    EE_P: {"ComputeNode"},
}
# Allocation definition -> governed end pair. Excluded mappings stay outside.
PAIRS = {
    "System2RequirementToFunction": (REQUIREMENT, FUNCTION),
    "LogicalRoleToFunction": (FUNCTION, LOGICAL),  # allocates functions to logical roles
    "LogicalRoleToPhysicalRealization": (LOGICAL, PHYSICAL),
    "FunctionalToSystemResponsibility": (FUNCTION, LOGICAL),
    "AEBSResponsibility": (FUNCTION, LOGICAL),
    "ClosedLoopDrivingResponsibility": (FUNCTION, LOGICAL),
    "DriverAssistanceResponsibility": (FUNCTION, LOGICAL),
    "ODDMonitoringResponsibility": (FUNCTION, LOGICAL),
    "LogicalToPhysicalSoftwareCandidate": (LOGICAL, PHYSICAL),
    # AEBS core slices (pre-existing allocations, now pinned too).
    "AvailableLogicalToPhysicalSoftwareRealization": (LOGICAL, PHYSICAL),
    "PartialLogicalToPhysicalSoftwareRealization": (LOGICAL, PHYSICAL),
    "SimulationLogicalToPhysicalRealization": (LOGICAL, PHYSICAL),
}
EXCLUDED_ALLOCATION_DEFS = {
    "SystemToSoftwareSignalMappingCandidate",
    "LogicalToPhysicalItemRealization",
    "SoftwareToNodeAssignment",
}
# Allocation file -> (files searched for endpoint heads, expected counts by pair,
# expected excluded-definition counts, untyped pair or pairs by name, or None).
# This table must name EVERY model file that contains a native allocation:
# test_every_model_allocation_file_is_governed derives the file set.
ALLOCATION_FILES = {
    VEHICLE_F: ((VEHICLE_F, MW_N, MW_F), {(REQUIREMENT, FUNCTION): 1}, {}, (REQUIREMENT, FUNCTION)),
    VEHICLE_L: ((VEHICLE_L, VEHICLE_F, ADAS_L, AEBS_F, AEBS_L, MW_F, MW_L,
                 DRIVING_F, DRIVING_L, ASSIST_F, ASSIST_L, ODD_F, ODD_L),
                {(FUNCTION, LOGICAL): 5}, {}, (FUNCTION, LOGICAL)),
    VIS_F: ((VIS_F, VIS_N), {(REQUIREMENT, FUNCTION): 10}, {}, None),
    VIS_L: ((VIS_L, VIS_F), {(FUNCTION, LOGICAL): 8}, {}, None),
    VIS_P: ((VIS_P, VIS_L), {(LOGICAL, PHYSICAL): 9}, {}, None),
    MW_F: ((MW_F, MW_N), {(REQUIREMENT, FUNCTION): 17}, {}, (REQUIREMENT, FUNCTION)),
    MW_L: ((MW_L, MW_F), {(FUNCTION, LOGICAL): 8}, {}, (FUNCTION, LOGICAL)),
    MW_P: ((MW_P, MW_L), {(LOGICAL, PHYSICAL): 6}, {"SystemToSoftwareSignalMappingCandidate": 6}, None),
    AEBS_NEEDS: ((AEBS_NEEDS, AEBS_L, AEBS_F), {(REQUIREMENT, FUNCTION): 6}, {}, (REQUIREMENT, FUNCTION)),
    AEBS_ASSURANCE: ((AEBS_ASSURANCE,), {(REQUIREMENT, FUNCTION): 1, (FUNCTION, LOGICAL): 1}, {}, {
        "reqEvidenceResponsibility": (REQUIREMENT, FUNCTION),
        "traceMaintenanceResponsibility": (FUNCTION, LOGICAL),
    }),
    AEBS_L: ((AEBS_L, AEBS_F), {(FUNCTION, LOGICAL): 11}, {}, None),
    AEBS_P: ((AEBS_P, AEBS_L), {(LOGICAL, PHYSICAL): 7}, {"SystemToSoftwareSignalMappingCandidate": 13}, None),
    AEBS_NOMINAL: ((AEBS_NOMINAL, AEBS_L), {(LOGICAL, PHYSICAL): 3},
                   {"SystemToSoftwareSignalMappingCandidate": 13}, None),
    AEBS_SIM: ((AEBS_SIM, AEBS_L), {(LOGICAL, PHYSICAL): 7}, {"LogicalToPhysicalItemRealization": 4}, None),
    SCORE_P: ((SCORE_P, MW_L), {(LOGICAL, PHYSICAL): 7}, {"SystemToSoftwareSignalMappingCandidate": 3},
              (LOGICAL, PHYSICAL)),
    DRIVING_F: ((DRIVING_F, DRIVING_N), {(REQUIREMENT, FUNCTION): 35}, {}, (REQUIREMENT, FUNCTION)),
    DRIVING_L: ((DRIVING_L, DRIVING_F), {(FUNCTION, LOGICAL): 8}, {}, (FUNCTION, LOGICAL)),
    DRIVING_P: ((DRIVING_P, DRIVING_L), {(LOGICAL, PHYSICAL): 8}, {"SystemToSoftwareSignalMappingCandidate": 9},
                (LOGICAL, PHYSICAL)),
    ASSIST_F: ((ASSIST_F, ASSIST_N), {(REQUIREMENT, FUNCTION): 12}, {}, (REQUIREMENT, FUNCTION)),
    ASSIST_L: ((ASSIST_L, ASSIST_F), {(FUNCTION, LOGICAL): 5}, {}, (FUNCTION, LOGICAL)),
    ASSIST_P: ((ASSIST_P, ASSIST_L), {(LOGICAL, PHYSICAL): 7}, {"SystemToSoftwareSignalMappingCandidate": 8},
               (LOGICAL, PHYSICAL)),
    HMI_F: ((HMI_F, HMI_N), {(REQUIREMENT, FUNCTION): 17}, {}, (REQUIREMENT, FUNCTION)),
    HMI_L: ((HMI_L, HMI_F), {(FUNCTION, LOGICAL): 5}, {}, (FUNCTION, LOGICAL)),
    HMI_P: ((HMI_P, HMI_L), {(LOGICAL, PHYSICAL): 4}, {"SystemToSoftwareSignalMappingCandidate": 8},
            (LOGICAL, PHYSICAL)),
    EE_F: ((EE_F, EE_N), {(REQUIREMENT, FUNCTION): 17}, {}, (REQUIREMENT, FUNCTION)),
    EE_L: ((EE_L, EE_F), {(FUNCTION, LOGICAL): 7}, {}, (FUNCTION, LOGICAL)),
    EE_P: ((EE_P, EE_L), {(LOGICAL, PHYSICAL): 10},
           {"SystemToSoftwareSignalMappingCandidate": 21}, (LOGICAL, PHYSICAL)),
    EE_SW: ((EE_SW, EE_L, EE_P), {(LOGICAL, PHYSICAL): 10},
            {"SystemToSoftwareSignalMappingCandidate": 12, "SoftwareToNodeAssignment": 5},
            (LOGICAL, PHYSICAL)),
    VEHICLE_P: ((VEHICLE_P, EE_SW, EE_P, PLATFORM_SW), {}, {"SoftwareToNodeAssignment": 20}, None),
    ODD_F: ((ODD_F, ODD_N), {(REQUIREMENT, FUNCTION): 18}, {}, (REQUIREMENT, FUNCTION)),
    ODD_L: ((ODD_L, ODD_F), {(FUNCTION, LOGICAL): 8}, {}, (FUNCTION, LOGICAL)),
    ODD_P: ((ODD_P, ODD_L), {(LOGICAL, PHYSICAL): 5}, {"SystemToSoftwareSignalMappingCandidate": 7},
            (LOGICAL, PHYSICAL)),
}
LINEAGE_FILES = (VIS_F, VIS_L, VIS_P, VIS_N, MW_F, MW_L, MW_P, AEBS_P, AEBS_F, AEBS_L, AEBS_NOMINAL, AEBS_SIM, AEBS_NEEDS, AEBS_ASSURANCE,
                 DRIVING_F, DRIVING_L, DRIVING_P, ASSIST_F, ASSIST_L, ASSIST_P, HMI_F, HMI_L, HMI_P, EE_F,
                 EE_L, EE_P, EE_SW, ODD_F, ODD_L, ODD_P, VEHICLE_F, VEHICLE_L, ADAS_L,
                 KERNEL / "de4sdv_requirements_kernel.sysml")
AEBS_CORE_COMPOSITE_DEVIATIONS = {"VehicleTargetAEBSFunctionalFlow", "VehicleTargetAEBSLogicalSystem"}


def code_of(path: Path) -> str:
    return strip_comments(path.read_text(encoding="utf-8"))


def block(code: str, start: int) -> str:
    """Body text after the ``{`` at ``start`` up to its matching brace."""
    depth = 0
    for index in range(start, len(code)):
        depth += (code[index] == "{") - (code[index] == "}")
        if depth == 0:
            return code[start + 1:index]
    raise AssertionError("unclosed block")


def direct(body: str) -> str:
    """Blank nested bodies but keep their own braces, so offsets are stable
    and only direct members (and their opening brace) remain visible."""
    out, depth = [], 0
    for char in body:
        if char == "}":
            depth -= 1
        out.append(char if depth == 0 else " ")
        if char == "{":
            depth += 1
    assert depth == 0, "unbalanced body"
    return "".join(out)


def definition(codes, name):
    """(header, body) of exactly one ``<kind> def name`` across ``codes``."""
    found = []
    for code in codes:
        for match in re.finditer(rf"\b(?:part|action|requirement)\s+def\s+{re.escape(name)}\b([^{{;]*)([{{;])", code):
            found.append((match[1].strip(), block(code, match.end() - 1) if match[2] == "{" else ""))
    assert len(found) == 1, (name, "missing or ambiguous definition")
    return found[0]


def types_of(typing: str) -> list[str]:
    """The type names of one type or of a typing list (``A, B``)."""
    return [name.strip() for name in typing.split(",")]


def lineage(codes, name, seen=None):
    """The definitions that ``name``, one type or a typing list, specializes, itself included."""
    seen = set() if seen is None else seen
    for one in types_of(name):
        if one in seen:
            continue
        seen.add(one)
        try:
            header, _ = definition(codes, one)
        except AssertionError:
            continue  # external base (kernel class): lineage stops here
        for base in re.findall(r"[A-Za-z_]\w*", header.replace(":>", " ")):
            lineage(codes, base, seen)
    return seen


# An optional short name (<'REQ-MW-010'>) or layer anchor metadata (#LogicalArchitecture)
# may precede the declared name, and a usage may have more than one type (``part adapter : A, B``).
USAGE = (
    r"\b(?P<ref>ref\s+)?(?:#(?:LogicalArchitecture|PhysicalEERealization|PhysicalSoftwareRealization)\s+)?"
    r"(?P<kind>part|action|requirement|end)\s+(?:(?::>>|redefines)\s+)?(?:<'[^']*'>\s*)?{name}"
    r"(?:\s*:\s*(?P<typing>\w+(?:\s*,\s*\w+)*)(?:\s*:>>\s*systemOfInterest\b)?)?"
    r"(?:\s*\[0\.\.1\])?\s*(?P<delimiter>[{{;])"
)


def usage(hit, body, name):
    inline = block(body, hit.end() - 1) if hit["delimiter"] == "{" else ""
    return hit["typing"] or name, inline, hit["kind"], bool(hit["ref"])


def member(body: str, name: str):
    hits = list(re.finditer(USAGE.format(name=re.escape(name)), direct(body)))
    assert len(hits) <= 1, (name, "ambiguous member")
    if not hits:
        return None
    return usage(hits[0], body, name)


def resolve(path: str, files) -> str:
    """Bounded endpoint resolution: package, top-level usage or definition head,
    then owned members through inline bodies or typing definitions."""
    codes = [code_of(f) for f in files]
    segments = [s for s in re.split(r"::|\.", path) if s]
    if re.fullmatch(r"DE4SDV_\w+", segments[0]):
        segments = segments[1:]
    head, rest = segments[0], segments[1:]
    candidates = []
    for code in codes:
        candidates += [usage(m, code, head)[:2]
                       for m in re.finditer(USAGE.format(name=re.escape(head)), code)]
        if candidates:
            break  # nearest file wins, mirroring the slice's own package first
    if not candidates:
        candidates = [(head, definition(codes, head)[1])]
    assert len(candidates) == 1, (path, "ambiguous endpoint head")
    current, inline = candidates[0]
    for segment in rest:
        found = member(inline, segment) if inline else None
        for typed in types_of(current) if found is None else ():
            queue, seen = [typed], set()
            while queue and found is None:
                candidate = queue.pop(0)
                if candidate in seen:
                    continue
                seen.add(candidate)
                try:
                    header, body = definition(codes, candidate)
                except AssertionError:
                    continue  # a type that the searched files do not define, such as a kernel class
                found = member(body, segment)
                if found is None:
                    queue.extend(re.findall(r"[A-Za-z_]\w*", header.replace(":>", " ")))
            if found is not None:
                break
        assert found is not None, (path, segment)
        current, inline = found[:2]
    return current


def responsibility_end(path, root_file, kind, codes):
    """Follow this application only. A matching leaf in a sibling cannot fill a missing hop."""
    code = codes[root_file]
    scope = block(code, code.index("{"))
    steps = path.split(".")
    for index, step in enumerate(steps):
        found = member(scope, step)
        assert found is not None, (path, step, "missing endpoint")
        typed, inline, actual, reference = found
        assert actual == kind and not reference, (path, actual, reference)
        if index < len(steps) - 1:
            # These paths use the type's own members, not inline substitutions.
            assert inline.strip() in ("", "doc"), (path, "unexpected inline refinement")
            scope = definition(codes.values(), typed)[1]
    return typed


def no_strings(code):
    return re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)


def allocations(code):
    """Every native allocation usage as (name, definition or "", source, target).
    The usage ends with ``;`` or opens a body ``{`` (a signal mapping owns its
    record there). Any ``allocate`` or ``allocation`` usage outside this one
    form fails."""
    code = no_strings(code)
    rows = re.findall(r"\ballocation\s+(\w+)(?:\s*:\s*(\w+))?\s+allocate\s+(\S+)\s+to\s+([^\s;{]+)\s*[;{]", code)
    assert len(rows) == len(re.findall(r"\ballocate\b", code)), "unrecognized allocation form"
    assert len(rows) == len(re.findall(r"\ballocation\b(?!\s+def\b)", code)), "unrecognized allocation usage"
    return rows


def model_files():
    for root in MODEL_ROOTS:
        yield from sorted(root.rglob("*.sysml"))


def _anchors_in(code: str) -> list[tuple[str, str]]:
    a = re.findall(r"#(LogicalArchitecture|PhysicalEERealization|PhysicalSoftwareRealization)\s+(?:ref\s+)?part(?:\s+def)?\s+(\w+)", code)
    b = re.findall(r"ref\s+#(LogicalArchitecture|PhysicalEERealization|PhysicalSoftwareRealization)\s+part\s+(\w+)", code)
    return a + b


def test_retired_markers_and_phantom_carriers_have_no_model_usage():
    """ADR 0028 retires marker supertypes and phantom allocation carriers across all model roots."""
    forbidden = RETIRED_MARKERS + RETIRED_PHANTOM_CARRIERS
    pattern = re.compile(r"\b(?:" + "|".join(forbidden) + r")\b")
    for path in model_files():
        code = no_strings(code_of(path))
        assert not pattern.search(code), (path.relative_to(ROOT), pattern.findall(code))


@pytest.mark.parametrize("path", sorted(LAYER_ANCHORS, key=str), ids=lambda p: p.stem)
def test_every_architecture_slice_anchors_its_own_root(path):
    assert path.is_file(), f"missing architecture slice: {path.name}"
    code = code_of(path)
    spec = LAYER_ANCHORS[path]
    expected_pairs = spec if isinstance(spec, set) else {(spec[0], root) for root in spec[1]}
    found = _anchors_in(code)
    assert found, f"no layer anchor in {path.relative_to(ROOT)}"
    assert set(found) == expected_pairs, (path.stem, found)


@pytest.mark.parametrize("path", sorted(GOVERNED, key=str), ids=lambda p: p.stem)
def test_governed_definitions_are_plain_sysml_without_marker_bases(path):
    code = code_of(path)
    names = GOVERNED[path]
    allowed_bases = ALLOWED_DOMAIN_BASES.get(path, set())
    for name in names:
        header, _ = definition([code], name)
        bases = set(re.findall(r"[A-Za-z_]\w*", header.replace(":>", " ")))
        if path == VIS_P and name == "De4sdv009bCoordinatorExecution":
            assert header == ":> NominalAEBSCoordinatorRole"
        else:
            assert bases <= allowed_bases, (path.stem, name, header)
    for header in re.findall(r"\b(?:item|port)\s+def\s+\w+\b([^{;]*)", code):
        assert not set(re.findall(r"\w+", header)) & set(RETIRED_MARKERS), header


@pytest.mark.parametrize("path", sorted(ALLOCATION_FILES, key=str), ids=lambda p: p.stem)
def test_every_native_allocation_grounds_one_governed_end_pair(path):
    files, expected, expected_excluded, untyped = ALLOCATION_FILES[path]
    codes = [code_of(f) for f in LINEAGE_FILES]
    counts, excluded = {}, {}
    for name, kind, source, target in allocations(code_of(path)):
        if kind in EXCLUDED_ALLOCATION_DEFS:
            excluded[kind] = excluded.get(kind, 0) + 1
            continue
        if not kind:
            assert untyped, (name, "untyped allocation outside a file with a governed untyped end pair")
            pair = untyped[name] if isinstance(untyped, dict) else untyped
        else:
            assert kind in PAIRS, (name, kind, "allocation definition outside the governed profile")
            pair = PAIRS[kind]
        left, right = resolve(source, files), resolve(target, files)
        for endpoint, role in ((left, pair[0]), (right, pair[1])):
            if role == REQUIREMENT:
                assert REQUIREMENT in lineage(codes, endpoint), (name, endpoint, role)
            else:
                # Structural endpoint: resolves to a real action/part definition in scope.
                assert endpoint and all(m not in lineage(codes, endpoint) for m in RETIRED_MARKERS), (name, endpoint)
        counts[pair] = counts.get(pair, 0) + 1
    assert counts == expected
    assert excluded == expected_excluded


def test_assurance_allocation_resolves_the_typed_system_context_role():
    path = "assuranceContext.engineeringTeam.maintainTraces"
    owner = "assuranceContext.engineeringTeam.traceStewardship"
    assert sorted(allocations(code_of(AEBS_ASSURANCE))) == [
        ("reqEvidenceResponsibility", "", "reqTraceRequirementVVAndGaps", path),
        ("traceMaintenanceResponsibility", "", path, owner),
    ]
    assert resolve(path, (AEBS_ASSURANCE,)) == "MaintainAEBSRequirementTraces"
    assert resolve(owner, (AEBS_ASSURANCE,)) == "AEBSTraceStewardshipLogicalSystem"
    with pytest.raises(AssertionError, match="recordEvidence"):
        resolve("assuranceContext.engineeringTeam.recordEvidence", (AEBS_ASSURANCE, AEBS_F))


def subsystem_assignments(path, package_name, recipe, application, behavior, owner,
                          flow_type, system_type, flow_usage, system_usage):
    """Resolve the two formal ends before comparing the local subaction/part pairs."""
    code = code_with_offsets(path.read_text(encoding="utf-8"), keep_identifiers=True)
    package = braced_body(code, f"package {package_name}")
    members = direct(package)
    assert allocations(members) == [(application, recipe, flow_usage, system_usage)]
    usage = f"allocation {application} : {recipe} allocate {flow_usage} to {system_usage};"
    assert usage in " ".join(members.split())
    assert re.findall(r"\ballocation\s+def\s+(\w+)\s*\{", members) == [recipe]
    body = braced_body(package, f"allocation def {recipe}")
    assert re.findall(r"\bend\s+(\w+)\s*:\s*(\w+)\s*;", direct(body)) == [
        (behavior, flow_type), (owner, system_type)]
    files = ALLOCATION_FILES[path][0]
    assert resolve(flow_usage, files) == flow_type
    assert resolve(system_usage, files) == system_type
    rows = allocations(direct(body))
    assert len({name for name, *_ in rows}) == len(rows)
    assert len(allocations(package)) == len(rows) + 1
    assert len(re.findall(r"\bend\b", body)) == 2 and "{" not in body
    pairs = []
    for name, kind, source, target in rows:
        assert not kind and source.startswith(behavior + ".") and target.startswith(owner + ".")
        pairs.append((name, source.split(".", 1)[1], target.split(".", 1)[1]))
    return pairs


def application_pairs(codes, recipe, action, target, functional, logical):
    """Bind the ordered ends, then check every subaction and part under these roots."""
    body = direct(recipe)
    ends = re.findall(r"\bend\s+(\w+)\s*:\s*(\w+)\s*;", body)
    assert len(ends) == len(re.findall(r"\bend\b", body)) == 2
    (behavior, flow_type), (owner, system_type) = ends
    assert responsibility_end(action, functional, "action", codes) == flow_type
    assert responsibility_end(target, logical, "part", codes) == system_type
    rows = allocations(body)
    assert rows and rows == allocations(recipe)
    pairs = []
    for name, _, source, destination in rows:
        assert source.startswith(behavior + ".") and destination.startswith(owner + ".")
        left = action + source[len(behavior):]
        right = target + destination[len(owner):]
        pairs.append((name, left, right, responsibility_end(left, functional, "action", codes),
                      responsibility_end(right, logical, "part", codes)))
    return pairs


def test_vehicle_assigns_each_performance_through_the_composed_vehicle():
    assert allocations(code_of(VEHICLE_F)) == [
        ("vehiclePathIsolation", "", "DE4SDV_PlatformSoftwareNeedsRequirements::reqIsolateSafetyPath", "vehiclePathProtection"),
    ]
    code = code_with_offsets(VEHICLE_L.read_text(encoding="utf-8"), keep_identifiers=True)
    package = braced_body(code, "package DE4SDV_VehicleLogicalArchitecture")
    members = direct(package)
    adas = "vehicleLogicalSystem.adas"
    assignments = [
        ("vehicleCollisionAssignment", "AEBSResponsibility", "vehicleCollisionResponse", f"{adas}.vehicleTargetAEBS"),
        ("vehicleProtectionObservation", "", "vehiclePathProtection", "vehicleLogicalSystem.vehicleBaseServices.healthProxy"),
        ("vehicleDrivingAssignment", "ClosedLoopDrivingResponsibility", "vehicleClosedLoopDriving", f"{adas}.closedLoopDriving"),
        ("vehicleAssistanceAssignment", "DriverAssistanceResponsibility", "vehicleDriverAssistance", f"{adas}.driverAssistance"),
        ("vehicleSupervisionAssignment", "ODDMonitoringResponsibility", "vehicleODDSupervision", f"{adas}.oddMonitoring"),
    ]
    actual = allocations(members)
    assert actual == assignments
    owners = {
        "AEBSResponsibility": ("AEBS", AEBS_F, AEBS_L),
        "ClosedLoopDrivingResponsibility": ("ClosedLoopDriving", DRIVING_F, DRIVING_L),
        "DriverAssistanceResponsibility": ("DriverAssistance", ASSIST_F, ASSIST_L),
        "ODDMonitoringResponsibility": ("ODDMonitoring", ODD_F, ODD_L),
    }
    codes = {p: code_with_offsets(p.read_text(encoding="utf-8"), keep_identifiers=True)
             for p in ALLOCATION_FILES[VEHICLE_L][0]}
    allowed = []
    for name, kind, action, target in actual:
        group = target.rsplit(".", 1)[0]
        if kind:
            domain, functional, logical = owners[kind]
            home = f"DE4SDV_{domain}LogicalArchitecture"
            assert f"private import {home}::{kind};" in members
            local = braced_body(codes[logical], f"package {home}")
            recipe = braced_body(local, f"allocation def {kind}")
            (_, _, local_action, local_target), = [row for row in allocations(direct(local)) if row[1] == kind]
            standalone = application_pairs(codes, recipe, local_action, local_target, functional, logical)
            integrated = application_pairs(codes, recipe, action, target, VEHICLE_F, VEHICLE_L)
            assert integrated == [
                (leaf, action + left[len(local_action):], target + right[len(local_target):], source_type, target_type)
                for leaf, left, right, source_type, target_type in standalone
            ]
        else:
            assert responsibility_end(action, VEHICLE_F, "action", codes) == "ProtectEmergencyInterventionPath"
            assert responsibility_end(target, VEHICLE_L, "part", codes) == "HealthProxy"
        header = f"allocation {name}" + (f" : {kind}" if kind else "")
        assignment = block(package, package.index("{", members.index(header)))
        assert re.fullmatch(rf"\s*ref part \w+ references {re.escape(group)};\s*", assignment)
        allowed.extend([f"private import DE4SDV_VehicleFunctionalArchitecture::{action};",
                        f"{header} allocate {action} to {target} {{"])
    references = re.compile(
        r"\b(?:DE4SDV_VehicleFunctionalArchitecture|healthProxy|" + "|".join(row[2] for row in assignments) + r")\b"
    )
    assert len(allocations(package)) == len(assignments)
    assert len(re.findall(r"\bref part\b", package)) == len(assignments)
    for scope in (members, package):  # Require direct ownership and reject nested uses, too.
        statements = re.findall(r"[^;{}]+[;{}]", scope)
        assert sorted(" ".join(s.split()) for s in statements if references.search(s)) == sorted(allowed)
    assert not re.search(r"\b(?:action|perform|succession|first|then|bind|flow|message|connect|connection|"
                         r"if|guard|accept|send|transition)\b", package)
    assert not re.search(r"\b(?:warningManagement|interventionDecision|emergencyCoordination)\b", package)
    assert ("platformSoftwareFunctionalFlow::protectSafetyPath", "vehicleBaseServicesLogicalSystem::healthProxy") in [
        (s, t) for _, _, s, t in allocations(code_of(MW_L))
    ]


def test_aebs_binds_the_same_ten_assignments_locally_and_in_the_vehicle():
    package = braced_body(code_with_offsets(AEBS_L.read_text()), "package DE4SDV_AEBSLogicalArchitecture")
    assert allocations(direct(package)) == [
        ("aebsAssignment", "AEBSResponsibility", "vehicleTargetAEBSFunctionalFlow", "system")]
    body = braced_body(package, "allocation def AEBSResponsibility")
    assert re.findall(r"\bend (\w+) : (\w+);", direct(body)) == [
        ("response", "VehicleTargetAEBSFunctionalFlow"), ("aebs", "VehicleTargetAEBSLogicalSystem")]
    expected = {
        "acquireState": ("stateAcquisition",),
        "assessRisk": ("egoPathPrediction", "targetProcessing", "collisionRiskEvaluation"),
        "requestWarning": ("warningManagement",),
        "evaluateOverride": ("interventionDecision",),
        "requestBraking": ("interventionDecision", "emergencyCoordination"),
        "monitorFailure": ("healthSupervision",),
        "recordEvidence": ("evidenceRecording",),
    }
    assert sorted((kind, s, t) for _, kind, s, t in allocations(direct(body))) == sorted(
        ("FunctionalToSystemResponsibility", f"response.{s}", f"aebs.{t}")
        for s, targets in expected.items() for t in targets)
    matrix = braced_body(package, "view aebsSystemFunctionMappingView")
    assert "expose DE4SDV_AEBSLogicalArchitecture::AEBSResponsibility::*;" in matrix


def test_native_logical_method_declares_responsibility_checks():
    text = (KERNEL / "de4sdv_increment_workflow.sysml").read_text()
    gate = text.split("metadata logicalArchitectureAllocationValid :", 1)[1].split(":>> check", 1)[0]
    for term in ("nearest", "grouping", "subaction", "usage path", "unreadable"):
        assert term in gate


def test_vehicle_assigns_platform_services_and_application_to_their_own_nodes():
    """Resolve both ends, including the complete path through the composed vehicle."""
    package = block(code_of(VEHICLE_P), code_of(VEHICLE_P).index("{"))
    rows = allocations(direct(package))
    expected = {
        "eeNetworkIdentityRecorderService": "EENetworkIdentityRecorderService",
        "eeNetworkGatewayService": "EENetworkGatewayService",
        "eeBackgroundTrafficService": "EEBackgroundTrafficService",
        "eeCentralClockSyncService": "EECentralClockSyncService",
    }
    platform = {
        "centralOS": ("OSPlatformLayer", "centralComputer", "VehicleCentralComputer"),
        "actuationZoneRuntime": ("EmbeddedExecutionRuntime", "vehicleNetworkEERealization.eeActuationZoneController", "EEActuationZoneController"),
        "nonActuationZoneRuntime": ("EmbeddedExecutionRuntime", "vehicleNetworkEERealization.eeNonActuationZoneController", "EENonActuationZoneController"),
        "actuationRuntime": ("EmbeddedExecutionRuntime", "vehicleNetworkEERealization.eeActuationECU", "EEActuationECU"),
    }
    # Each capability must sit on its consumer's node, not merely on any valid node.
    for runtime, services in {
        "centralOS": {"centralClock": "NodeClock", "centralNetworkAccess": "EthernetAndCanAccess",
                      "centralMiddleware": "MiddlewareLayer"},
        "actuationZoneRuntime": {"actuationZoneClock": "NodeClock", "actuationZoneNetworkAccess": "EthernetAndCanAccess"},
        "nonActuationZoneRuntime": {"nonActuationZoneClock": "NodeClock", "nonActuationZoneNetworkAccess": "EthernetAccess"},
        "actuationRuntime": {"actuationClock": "NodeClock", "actuationNetworkAccess": "CanAccess",
                             "actuationAbsenceTimer": "MonotonicTimer", "actuatorOutputAccess": "ActuatorDeviceAccess"},
    }.items():
        _, node, node_type = platform[runtime]
        for name, kind in services.items():
            platform[name] = (kind, node, node_type)
    application = {"vehiclePhysicalSystem.actuationSoftware.actuationCommandSupervisor"}
    assert len(rows) == len(expected) + len(platform) + len(application)
    files = ALLOCATION_FILES[VEHICLE_P][0]
    for _, kind, source, target in rows:
        assert kind == "SoftwareToNodeAssignment"
        if source in application:
            application.remove(source)
            assert resolve(source, files) == "ActuationCommandSupervisor"
            assert target == "vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU"
            assert resolve(target, files) == "EEActuationECU"
            continue
        if source.startswith("vehiclePhysicalSystem.platformSoftware."):
            role = source.removeprefix("vehiclePhysicalSystem.platformSoftware.")
            assert role in platform
            sw_type, node, node_type = platform.pop(role)
            assert target == f"vehiclePhysicalSystem.vehicleEERealization.{node}"
            assert resolve(source, files) == sw_type
            assert resolve(target, files) == node_type
            continue
        assert target == "vehiclePhysicalSystem.vehicleEERealization.centralComputer"
        assert resolve(target, files) == "VehicleCentralComputer"
        service = source.removeprefix("vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.")
        assert service != source and service in expected
        assert resolve(source, files) == expected.pop(service)
    assert not expected
    assert not platform
    assert not application


def test_network_software_assigns_each_zonal_and_ecu_protocol_component_to_its_own_node():
    """Every SoftwareToNodeAssignment in the network software package must resolve to the exact node."""
    package = block(code_of(EE_SW), code_of(EE_SW).index("{"))
    rows = [
        row for row in allocations(direct(package))
        if row[1] == "SoftwareToNodeAssignment"
    ]
    expected = {
        "vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::zoneCommandGateway": (
            "ZoneCommandGateway",
            "vehicleNetworkEERealization::eeActuationZoneController",
            "EEActuationZoneController",
        ),
        "vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway": (
            "EthernetToCanTimeSynchronizationGateway",
            "vehicleNetworkEERealization::eeActuationZoneController",
            "EEActuationZoneController",
        ),
        "vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationTrafficForwarder": (
            "NonActuationTrafficForwarder",
            "vehicleNetworkEERealization::eeNonActuationZoneController",
            "EENonActuationZoneController",
        ),
        "vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::ethernetTimeClient": (
            "EthernetTimeSynchronizationClient",
            "vehicleNetworkEERealization::eeNonActuationZoneController",
            "EENonActuationZoneController",
        ),
        "vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient": (
            "CanTimeSynchronizationClient",
            "vehicleNetworkEERealization::eeActuationECU",
            "EEActuationECU",
        ),
    }
    files = ALLOCATION_FILES[EE_SW][0]
    assert len(rows) == len(expected)
    for _, _, source, target in rows:
        assert source in expected, source
        sw_type, exp_target, node_type = expected.pop(source)
        assert target == exp_target, (source, target, exp_target)
        assert resolve(source, files) == sw_type
        assert resolve(target, files) == node_type
    assert not expected


def test_every_model_allocation_file_is_governed():
    """Derive the allocation file set from every model root; a new native
    allocation in an unlisted file (or a listed file losing all) fails. A step
    parameter typed by an allocation definition (``out allocation x : T;``, the
    workflow's signal mappings) declares no allocation."""
    found = set()
    for path in model_files():
        code = no_strings(code_of(path))
        if re.search(r"\ballocate\b|(?<!\bin )(?<!\bout )(?<!\binout )\ballocation\b(?!\s+def\b)", code):
            found.add(path)
    assert found == set(ALLOCATION_FILES), sorted(str(p.relative_to(ROOT)) for p in found ^ set(ALLOCATION_FILES))


def test_recorded_composite_deviations_only_bind_as_complete_responsibility_applications():
    ends = set()
    applications = []
    for path, (files, _, _, _) in ALLOCATION_FILES.items():
        for name, kind, source, target in allocations(code_of(path)):
            if kind == "AEBSResponsibility":
                assert resolve(source, files) == "VehicleTargetAEBSFunctionalFlow"
                assert resolve(target, files) == "VehicleTargetAEBSLogicalSystem"
                applications.append((path, name))
                continue
            if kind not in EXCLUDED_ALLOCATION_DEFS:
                ends |= {*types_of(resolve(source, files)), *types_of(resolve(target, files))}
    assert set(applications) == {(AEBS_L, "aebsAssignment"), (VEHICLE_L, "vehicleCollisionAssignment")}
    assert len(ends) >= 55, "the scan must resolve the allocation endpoints"
    assert not ends & AEBS_CORE_COMPOSITE_DEVIATIONS


def test_signal_mapping_allocation_stays_outside_the_allocated_to_pairs():
    rows = [row for row in allocations(code_of(MW_P)) if row[1] in EXCLUDED_ALLOCATION_DEFS]
    assert [row[0] for row in rows] == [
        "vehicleSpeedSystemToSoftwareSignalCandidate",
        "diagnosticAccessSystemToSoftwareSignalCandidate",
        "lifecycleSystemToSoftwareSignalCandidate",
        "updateSystemToSoftwareSignalCandidate",
        "serviceDiscoverySystemToSoftwareSignalCandidate",
        "healthSystemToSoftwareSignalCandidate",
    ]
    assert rows[0][3].endswith("aaosSignal::vehicleSpeed")


# Identify the review by its topic and expected output, not by a second
# copy of the full question. Each association stays in the need's package.
VALIDATION_TOPICS = {
    1: ("stakeholder scenario review", "vehicle-target", "requirements review record"),
    2: ("inspection", "out-of-scope cases", "boundary/assumption review checklist"),
    3: ("inspection", "common capability", "product-line classification review note"),
    4: ("inspection", "regulatory assumptions", "regulatory-assumption review note"),
    5: ("inspection", "V&V planning", "requirements V&V inspection record"),
    6: ("pedestrian stakeholder and applicability review", "pedestrian-target", "pedestrian candidate review record"),
    7: ("cyclist stakeholder and applicability review", "bicycle-target", "bicycle candidate review record"),
    8: ("road-user and vehicle-occupant safety/availability review", "degraded-state", "degraded-state stakeholder review record"),
    14: ("road-user and vehicle-occupant false-reaction review", "trustworthy-intervention", "false-reaction stakeholder review record"),
}


@pytest.mark.parametrize("path, numbers", [(AEBS_NEEDS, (1, 6, 7, 8, 14)), (AEBS_ASSURANCE, (2, 3, 4, 5))])
def test_every_need_has_its_own_validation_question_and_planned_record(path, numbers):
    raw = path.read_text(encoding="utf-8")
    code = code_with_offsets(raw)
    plans, needs = {}, {}
    for match in re.finditer(r"\boccurrence\s+(\w+)\s*:\s*ValidationPlanningScenario\s*\{", code):
        start = match.end()
        body = raw[start:start + len(block(code, start - 1))]
        plan = re.fullmatch(r"\s*doc\s*/\*\s*VAL-AEBS-(\d{3}),\s*N-AEBS-\1:(.*?)\*/\s*", body, re.S)
        assert plan and match[1] not in plans, match[1]
        number = int(plan[1])
        plans[match[1]] = number
        method, topic, record = VALIDATION_TOPICS[number]
        text = " ".join(re.sub(r"(?m)^\s*\*\s?", "", plan[2]).split())
        question, sep, output = text.partition("?")
        assert sep and question.startswith(f"planned {method}. "), (number, text)
        review = re.search(r"[.][ ]+((?:Do|Does|Are) .+)$", question)
        assert review and topic in review[1], (number, text)
        assert output == f" Output: planned {record}. No execution, result or acceptance.", number
        assert not re.search(r"\b(passed|validated|accepted|verdict)\b", text, re.I), text
    assert sorted(plans.values()) == list(numbers)
    assert len(plans) == code.count("ValidationPlanningScenario")
    for match in re.finditer(r"\brequirement\s+<[^>]+>\s*(need\w+)\s*:\s*\w+\s*\{", code):
        header = raw[match.start():match.end()]
        ident = re.search(r"<'N-AEBS-(\d{3})'>", header)
        assert ident and match[1] not in needs
        assert re.match(rf"\s*doc\s*/\*\s*N-AEBS-{ident[1]}\b", raw[match.end():])
        needs[match[1]] = int(ident[1])
    assert sorted(needs.values()) == list(numbers)
    links = re.findall(r"\bconnection\s+\w+\s*:\s*ValidationPlanningAssociation\s+connect\s+(\w+)\s+to\s+(\w+)\s*;", code)
    assert len(links) == code.count("ValidationPlanningAssociation") == len(numbers)
    assert sorted((needs[need], plans[plan]) for need, plan in links) == [(n, n) for n in numbers]


def _trace_vocabulary_code():
    return TRACE_VOCABULARY.read_text(encoding="utf-8")


# Exact non-claim wording of each successor definition (topic 1/2/5 boundaries).
ROLE_NON_CLAIMS = {
    "allocatedTo": ("never read from names",
                    "Allocation proves no satisfaction, execution, deployment, fulfillment or transitivity",
                    "it is not a composed requirement-to-architecture realization"),
    "hasValidationScenario": ("It records planning only: no execution, result, fitness-for-use verdict, "
                              "completed validation or stakeholder acceptance",),
    "hasRegulatorySource": ("recorded as requirement-source provenance only",
                            "Applicability, interpretation, binding requirements or required conditions, "
                            "fulfillment evidence and authorized compliance assessment remain distinct",
                            "provenance neither makes an applicable obligation optional nor proves compliance"),
}


def _role_bodies():
    text = re.sub(r"//[^\n]*", "", _trace_vocabulary_code())
    bodies = {m[1]: " ".join(m[2].replace("*", " ").split())
              for m in re.finditer(r"\bcomment\s+(\w+)VocabularyRole\s+about\s+[\w\s,]+?\s*/\*(.*?)\*/", text, re.S)}
    for m in re.finditer(r"\bdoc\s+(\w+)OntologyDefinition\s*/\*(.*?)\*/", text, re.S):
        bodies[m[1]] = " ".join(m[2].replace("*", " ").split())
    return bodies


def test_successor_vocabulary_roles_keep_their_exact_non_claims():
    bodies = _role_bodies()
    assert set(bodies) == set(ROLE_NON_CLAIMS)
    for predicate, phrases in ROLE_NON_CLAIMS.items():
        for phrase in phrases:
            assert phrase in bodies[predicate], (predicate, phrase)


def test_trace_vocabulary_file_declares_exactly_the_contract_carriers_classes_and_records():
    """No orphan carrier: every connection def is a contract carrier or the
    derivation connection, and the file's definitions are exactly those, the
    contract's endpoint classes and the record definitions."""
    from de4sdv.semantic.model_contract import load_trace_contract
    from model_contract_fixtures import model_contract
    contract = load_trace_contract(ROOT)
    code = no_strings(code_of(TRACE_VOCABULARY))
    carriers = {row["carrier"] for rows in contract["relations"].values() for row in rows if row.get("carrier")}
    assert set(re.findall(r"\bconnection\s+def\s+(\w+)", code)) == carriers | {DERIVATION_CONNECTION}
    assert model_contract().classes[DERIVATION_CONNECTION]["kernel"] == {
        "file": TRACE_VOCABULARY.relative_to(ROOT).as_posix(),
        "declaration": f"connection def {DERIVATION_CONNECTION}"}
    classes = {entry["declaration"].split()[-1] for entry in contract["classes"].values()
               if entry["file"].endswith(TRACE_VOCABULARY.name)}
    phase8_compute_node_defs = {
        "SoftwareToNodeAssignment": "allocation def SoftwareToNodeAssignment",
    }
    architecture_layer_anchor_defs = {
        "ArchitectureLayerAnchor": "metadata def ArchitectureLayerAnchor",
        "LogicalArchitecture": "metadata def LogicalArchitecture",
        "PhysicalRealization": "metadata def PhysicalRealization",
        "PhysicalEERealization": "metadata def PhysicalEERealization",
        "PhysicalSoftwareRealization": "metadata def PhysicalSoftwareRealization",
    }
    for identity, declaration in {**phase8_compute_node_defs, **architecture_layer_anchor_defs}.items():
        assert model_contract().classes[identity]["kernel"] == {
            "file": TRACE_VOCABULARY.relative_to(ROOT).as_posix(),
            "declaration": declaration,
        }
    records = {"TraceRelationRecord", "RetiredRelationRecord", "TraceVocabularyVersionRecord"}
    record_enums = {"TraceRelationMechanism", "TraceRelationStrength", "TraceEndpointUsageKind"}
    assert set(re.findall(r"\bdef\s+(\w+)", code)) == (
        carriers
        | {DERIVATION_CONNECTION}
        | classes
        | set(phase8_compute_node_defs)
        | set(architecture_layer_anchor_defs)
        | records
        | record_enums
    )
    assert not re.search(r"\b(?:connection|allocation|interface|flow)\s+(?!def\b)\w+", code), "carrier usage in kernel"


def test_each_successor_predicate_owns_one_vocabulary_role_definition():
    from de4sdv.semantic.model_contract import load_trace_contract
    contract = load_trace_contract(ROOT)
    text = re.sub(r"//[^\n]*", "", _trace_vocabulary_code())
    roles = {m[1]: (set(re.split(r"\s*,\s*", m[2].strip())), m[3])
             for m in re.finditer(r"\bcomment\s+(\w+)VocabularyRole\s+about\s+([\w\s,]+?)\s*/\*(.*?)\*/", text, re.S)}
    named_docs = {m[1]: m[2]
                  for m in re.finditer(r"\bdoc\s+(\w+)OntologyDefinition\s*/\*(.*?)\*/", text, re.S)}
    assert "allocatedToVocabularyRole" not in text
    assert set(roles) | set(named_docs) == set(contract["relations"])
    assert not (set(roles) & set(named_docs))
    retired = set(contract["retired"])
    mentioned = set()
    for predicate, rows in contract["relations"].items():
        carriers = {row["carrier"] for row in rows if row.get("carrier")}
        if carriers:
            about, body = roles[predicate]
            assert about == carriers, predicate
        else:
            body = named_docs[predicate]
        assert "Successor" in body and "definition" in body
        mentioned |= {name for name in retired if re.search(rf"\b{name}\b", body)}
    assert mentioned == retired, "every retired name must name its successor definition"


def test_relationship_and_trace_redesign_elements_stay_in_place():
    """The model elements of the relationship and trace redesign stay in place:
    retirement and successor records, trace obligations and their usages. The
    transition record and plan that accounted for them are archived."""
    assured = (KERNEL / "de4sdv_assurance_vocabulary.sysml").read_text(encoding="utf-8")
    for role in ("hasEvidenceStatusVocabularyRole", "supportedByEvidenceVocabularyRole"):
        assert re.search(rf"\bcomment\s+{role}\s+about\b", assured), role
    contract_data = TRACE_CONTRACT_DATA.read_text(encoding="utf-8")
    for name in ("oldRealization", "oldDeployment", "oldRegulatoryName", "oldValidationForward",
                 "oldValidationInverse", "requirementAllocation", "functionAllocation", "physicalAllocation",
                 "validationPlanning", "regulatoryProvenance"):
        assert re.search(rf"\bitem\s+{name}\s*:", contract_data), name
    # The trace obligations live in the increment-workflow package, which also
    # declares the increment charter as their specialization; a declaration is
    # typed by either.
    workflow = (KERNEL / "de4sdv_increment_workflow.sysml").read_text(encoding="utf-8")
    assert re.search(r"\bitem\s+def\s+IncrementTraceObligations\b", workflow)
    assert re.search(r"\bitem\s+def\s+IncrementCharter\s*:>\s*IncrementTraceObligations\b", workflow)
    # None of the configured subjects needs a parallel work charter.
    for folder in ("driving", "odd", "hmi"):
        files = sorted((FEATURES / folder).rglob("*.sysml"))
        assert files, folder
        for path in files:
            assert not re.search(r"\b(?:IncrementCharter|IncrementTraceObligations)\b", code_of(path)), path
    display = code_of(SHARED_ASSETS / "hmi/hmi_display_system.sysml")
    assert "part hmiDisplaySystem : HmiDisplaySystem;" in display
    assert "IncrementCharter" not in display and "IncrementTraceObligations" not in display
    for stem, subject in (("closed_loop_driving", "candidateDrivingSystem"),
                          ("driver_assistance", "candidateDriverAssistanceSystem"),
                          ("odd_monitoring", "oddComplianceMonitorSystem")):
        boundary = code_of(SHARED_ASSETS / f"adas-ad/{stem}_system.sysml")
        assert f"part {subject} :" in boundary
        assert "IncrementCharter" not in boundary and "IncrementTraceObligations" not in boundary
    assurance = code_of(SHARED_ASSETS / "verification/aebs_visualization_assurance.sysml")
    assert "visualizationTraceObligations" not in assurance
    assert re.search(r"\bdependency\s+successorMandate\s+from\s+system2VisualizationInstrument\s+"
                     r"to\s+successorIncrementDecision010\s*;", assurance)


def test_retired_trace_vocabulary_has_no_model_usage():
    for path in sorted((ROOT / "textual-notation-of-model").rglob("*.sysml")):
        code = strip_comments(path.read_text(encoding="utf-8"))
        assert not re.search(r"\b(TraceLink|RequiredTraceChain|IncrementTraceabilityShell)\b", code), path
        assert not re.search(r"\b(realizedBy|deployedTo|validatedBy|validatesFitnessForUse|constrainedBy)\b",
                             re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)), path


@pytest.mark.parametrize("prefix, baseline", [
    ("closed_loop_driving", "bl-driving-001-p11"),
    ("driver_assistance", "bl-driving-002-p11"),
])
@pytest.mark.parametrize("layer", ["operational_context", "capability_classification",
                                   "functional_architecture", "logical_architecture"])
def test_driving_architecture_has_one_adas_owner(prefix, baseline, layer):
    owner = SHARED_ASSETS / "adas-ad" / f"{prefix}_{layer}.sysml"
    assert list(SHARED_ASSETS.parent.rglob(owner.name)) == [owner]
    text = owner.read_text(encoding="utf-8")
    assert "baseline/pre-mbple-consolidation-2026-12" in text
    assert f"configuration-management/baselines/{baseline}.md" in text
    assert not re.search(r"\b(?:phases?\s+\d+|INC-DRIVING-\d+|the increment)\b", text, re.I)
    code = code_with_offsets(text)
    assert not re.search(r"\b(?:IncrementCharter|IncrementBaselineDecision|OutOfScopeItem|"
                         r"\w+VerificationEvidence|\w+PhysicalSoftwareRealization)\b", code)

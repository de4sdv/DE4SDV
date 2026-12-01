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
import yaml
from sysml_shapes import strip_comments

ROOT = Path(__file__).resolve().parents[1]
FEATURES = ROOT / "textual-notation-of-model/packages/features"
KERNEL = ROOT / "textual-notation-of-model/packages/methods/de4sdv"
TRACE_VOCABULARY = KERNEL / "de4sdv_trace_vocabulary.sysml"
#: The derivation connection lives with the trace relations; it is served through the frozen
#: derivation predicates and its own kernel class pin, not through a relation record.
DERIVATION_CONNECTION = "DerivesFromNeed"

VIS_F = FEATURES / "aebs/aebs_visualization_functional_architecture.sysml"
VIS_L = FEATURES / "aebs/aebs_visualization_logical_architecture.sysml"
VIS_P = FEATURES / "aebs/aebs_visualization_physical_software_realization.sysml"
VIS_N = FEATURES / "aebs/aebs_visualization_needs_requirements.sysml"
MW_F = FEATURES / "middleware/middleware_functional_architecture.sysml"
MW_L = FEATURES / "middleware/middleware_logical_architecture.sysml"
MW_P = FEATURES / "middleware/middleware_physical_software_realization.sysml"
AEBS_P = FEATURES / "aebs/aebs_physical_software_realization.sysml"
AEBS_F = FEATURES / "aebs/aebs_functional_architecture.sysml"
AEBS_L = FEATURES / "aebs/aebs_logical_architecture.sysml"
AEBS_SIM = FEATURES / "aebs/aebs_simulation_deployment.sysml"
MODEL_ROOTS = (ROOT / "textual-notation-of-model", ROOT / "model-based-product-line-engineering")
AEBS_NEEDS = FEATURES / "aebs/aebs_needs_requirements.sysml"
AEBS_YAML = ROOT / "methodologies/sysmod-sysmlv2/pilots/aebs-needs-requirements.yaml"
SCORE_N = FEATURES / "middleware/middleware_score_needs_requirements.sysml"
SCORE_F = FEATURES / "middleware/middleware_score_functional_architecture.sysml"
SCORE_L = FEATURES / "middleware/middleware_score_logical_architecture.sysml"
SCORE_P = FEATURES / "middleware/middleware_score_physical_software_realization.sysml"
DRIVING_N = FEATURES / "driving/closed_loop_driving_needs_requirements.sysml"
DRIVING_F = FEATURES / "driving/closed_loop_driving_functional_architecture.sysml"
DRIVING_L = FEATURES / "driving/closed_loop_driving_logical_architecture.sysml"
DRIVING_P = FEATURES / "driving/closed_loop_driving_physical_software_realization.sysml"
ASSIST_N = FEATURES / "driving/driver_assistance_needs_requirements.sysml"
ASSIST_F = FEATURES / "driving/driver_assistance_functional_architecture.sysml"
ASSIST_L = FEATURES / "driving/driver_assistance_logical_architecture.sysml"
ASSIST_P = FEATURES / "driving/driver_assistance_physical_software_realization.sysml"
HMI_N = FEATURES / "hmi/hmi_display_needs_requirements.sysml"
HMI_F = FEATURES / "hmi/hmi_display_functional_architecture.sysml"
HMI_L = FEATURES / "hmi/hmi_display_logical_architecture.sysml"
HMI_P = FEATURES / "hmi/hmi_display_physical_software_realization.sysml"
EE_N = FEATURES / "ee/ee_architecture_needs_requirements.sysml"
EE_F = FEATURES / "ee/ee_architecture_functional_architecture.sysml"
EE_L = FEATURES / "ee/ee_architecture_logical_architecture.sysml"
EE_P = FEATURES / "ee/ee_architecture_physical_ee_realization.sysml"
EE_SW = FEATURES / "ee/ee_architecture_physical_software_realization.sysml"
EE_TIMING_N = FEATURES / "ee/ee_network_timing_needs_requirements.sysml"
EE_TIMING_F = FEATURES / "ee/ee_network_timing_functional_architecture.sysml"

FUNCTION, LOGICAL, PHYSICAL = "AllocatableFunction", "LogicalAllocationElement", "PhysicalAllocationElement"
REQUIREMENT = "RequirementCandidate"

# Governed endpoint definitions introduced by this wave, per file. Exact sets:
# composites, items and ports must not acquire layer lineage.
GOVERNED = {
    VIS_F: (FUNCTION, {"ObserveAEBSSources", "AssembleVisualizationFrame", "ValidateFrame", "SuperviseHealth",
                       "TransportFrame", "PublishToDisplayService", "RenderAEBSState",
                       "RecordVisualizationEvidence"}),
    VIS_L: (LOGICAL, {"NativeAEBSourceRole", "De4sdvCoordinatorSourceRole", "VisualizationSourceAdapterRole",
                      "ReverseFrameTransportRole", "DisplayIngressRole", "DisplayServiceRole",
                      "VisualizationApplicationRole", "VisualizationEvidenceRole",
                      "VisualizationHealthSupervisorRole"}),
    VIS_P: (PHYSICAL, {"De4sdv009bCoordinatorExecution", "Ros2VisualizationSourceAdapter",
                       "BoundedLengthDelimitedTransport", "SdvGatewayIngressService",
                       "SdvGatewayDataTunnelService", "JavaCenterDisplayApplication",
                       "VisualizationEvidenceRecorder"}),
    MW_F: (FUNCTION, {"TranslateVehicleSignal", "ProxyDiagnosticAccess", "CoordinateLifecycle",
                      "ForwardServiceHealth", "CoordinateIntegrationUpdate", "DiscoverAndBindService",
                      "ProtectEmergencyInterventionPath"}),
    MW_L: (LOGICAL, {"SignalTranslator", "DiagnosticProxy", "LifecycleBridge", "HealthProxy",
                     "UpdateCoordinator", "ServiceBindingManager"}),
    MW_P: (PHYSICAL, {"SignalAccessClient", "DiagnosticAccessClient", "LifecycleClient", "HealthClient",
                      "UpdateClient", "ServiceDiscoveryClient"}),
    DRIVING_F: (FUNCTION, {"IdentifyRun", "AssembleCheckpointInputs", "PlanTrajectory", "SuperviseDrivingLoop",
                           "CommandVehicle", "ApplyCommandsAtActuation", "PublishOperationalState"}),
    DRIVING_L: (LOGICAL, {"InputConditioner", "TrajectoryPlanner", "LoopSupervisor", "VehicleCommander",
                          "ActuationGateway", "OperationalStatePublisher"}),
    DRIVING_P: (PHYSICAL, {"InputConditioningActivity", "PlanInferenceActivity", "LoopSupervisionActivity",
                           "VehicleCommandActivity", "ActuationAdapterApplication",
                           "OperationalStatePublisherApplication"}),
    ASSIST_F: (FUNCTION, {"IdentifyCandidate", "AssessVehicleAhead", "RequestCollisionWarning", "GiveDrivingCommand"}),
    ASSIST_L: (LOGICAL, {"CandidateIdentityRecorder", "VehicleAheadAssessor", "CollisionWarningRequester",
                         "DrivingCommander"}),
    ASSIST_P: (PHYSICAL, {"CandidateIdentityRecordingApplication", "SCORECameraInterface",
                          "VisionPilotPerceptionAndFusion", "VisionPilotSafetyGuardianPlanner", "SCOREVehicleInterface",
                          "SCOREWarningRequestPublisher"}),
    HMI_F: (FUNCTION, {"RecordDisplayIdentity", "DrawScene", "JudgeCurrency", "ShowContent", "GiveCollisionWarning"}),
    HMI_L: (LOGICAL, {"DisplayIdentityRecorder", "SceneDrawer", "DisplayPresenter"}),
    HMI_P: (PHYSICAL, {"DisplayIdentityRecordingService", "SceneDrawingApplication",
                       "HighAvailabilityRenderer", "DisplayPlaneComposition"}),
    EE_F: (FUNCTION, {"EERecordNetworkIdentity", "EETakeDrivingCommand", "EECarryDrivingCommand",
                      "EECheckDrivingCommand", "EEApplyDrivingCommand"}),
    EE_L: (LOGICAL, {"EEIdentityRecorder", "EECommandCarrier", "EEActuationEnd"}),
    EE_P: (PHYSICAL, {"EECentralComputerNetworkSide", "EEActuationZoneController", "EEActuationECU"}),
    EE_SW: (PHYSICAL, {"EENetworkIdentityRecorderService", "EENetworkGatewayService",
                       "EEZoneGatewayFirmware", "EEActuationControlFirmware"}),
    EE_TIMING_F: (FUNCTION, {"EETimedRecordNetworkIdentity", "EETimedSynchronizeNodeClocks",
                             "EETimedTakeDrivingCommand", "EETimedCarryDrivingCommand",
                             "EETimedCarryCompetingBackgroundTraffic", "EETimedCheckDrivingCommand",
                             "EETimedApplyDrivingCommand"}),
}
# A governed definition's header names its base alone, apart from these listed bases beside it, per file. The E/E
# realization types every node that software runs on as a vehicle compute node of the execution environments, so
# its two nodes that carry a logical element take two bases (the default of 2026-11-26). VehicleComputeNode
# specializes the phase-8 compute-node end base ComputeNodeAllocationElement (not an allocatedTo layer), so each
# definition keeps one direct allocatedTo lineage.
EXTRA_BASES = {EE_P: ("VehicleComputeNode",)}
NOT_ENDPOINTS = {
    VIS_F: {"AebsVisualizationFunctionalFlow"},
    VIS_L: {"AEBSVisualizationLogicalSystem", "AEBSVisualizationLogicalInstrument"},
    VIS_P: {"AEBSVisualizationPhysicalSystem", "AEBSVisualizationInstrumentRealization", "SdvIviCfGuestTarget"},
    MW_F: {"MiddlewareIntegrationFunctionalFlow"},
    MW_L: {"MiddlewareSystem"},
    MW_P: {"MiddlewarePhysicalSoftwareBoundary", "AutowareToAAOSSDVAdapterPhysical", "AutowareRos2TopicBoundary"},
    DRIVING_F: {"ClosedLoopDrivingFunctionalFlow"},
    DRIVING_L: {"ClosedLoopDrivingLogicalSystem"},
    DRIVING_P: {"ClosedLoopDrivingPhysicalSystem", "ClosedLoopDrivingLinuxHost", "ClosedLoopDrivingSoftwareRealization",
                "DrivingAgentApplication", "CARLASimulationServer", "ScenarioRouteProvider", "AAOSSDVCoreGuest",
                "AAOSIVIGuest", "ClosedLoopDrivingSimulatorHost", "AAOSGuestHost"},
    ASSIST_F: {"DriverAssistanceFunctionalFlow"},
    ASSIST_L: {"DriverAssistanceLogicalSystem"},
    ASSIST_P: {"DriverAssistancePhysicalSystem", "DriverAssistanceSCOREHost", "DriverAssistanceSimulatorHost",
               "DriverAssistanceSoftwareRealization", "VisionPilotSCOREApplication", "DrivingCommandActuationAdapter",
               "DriverAssistanceSimulationServer", "FrontCameraRig", "SimulatedFrontCamera",
               "DriverAssistanceSDVCoreGuest", "DriverAssistanceIVIGuest", "CollisionWarningPresentationApplication"},
    HMI_F: {"HmiDisplayFunctionalFlow"},
    HMI_L: {"HmiDisplayLogicalSystem"},
    HMI_P: {"RendererVehicleDataPublisher", "HmiDisplaySDVCoreGuest", "HmiDisplayIVIGuest",
            "HmiDisplaySDVMediaGuest", "HmiDisplayCentralComputer", "HmiDisplayPhysicalSystem"},
    EE_F: {"EEVehicleNetworkFunctionalFlow"},
    EE_L: {"EEVehicleNetworkLogicalSystem"},
    EE_P: {"EECentralComputer", "EEOtherZoneController", "EEEthernetBackbone", "EEActuationZoneCANFDBus",
           "EEOtherZoneCANFDBus", "EEDirectCANFDLink", "EEActuatedVehicle", "EEVehicleNetworkPhysicalSystem"},
    EE_SW: {"EEEmbeddedRuntimeLayer", "EECentralNetworkHAL", "EEZoneNetworkHAL", "EEActuationNetworkHAL",
            "EEActuationOutputHAL", "EECentralSoftwareStack", "EEZoneSoftwareStack", "EEActuationSoftwareStack",
            "EEScoreCommandContext", "EESmartVehicleActuatorsContext", "EEVehicleNetworkSoftwareSystem"},
    EE_TIMING_F: {"EETimedVehicleNetworkFunctionalFlow", "EETimedVehicleNetworkSystemProcess",
                  "EETimedVehicleNetworkFunctionalBoundary"},
}
# Allocation definition -> governed end pair. Excluded mappings stay outside.
PAIRS = {
    "System2RequirementToFunction": (REQUIREMENT, FUNCTION),
    "LogicalRoleToFunction": (FUNCTION, LOGICAL),  # allocates functions to logical roles
    "LogicalRoleToPhysicalRealization": (LOGICAL, PHYSICAL),
    "FunctionalToSystemResponsibility": (FUNCTION, LOGICAL),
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
# expected excluded-definition counts, end pair of untyped allocations or None).
# This table must name EVERY model file that contains a native allocation:
# test_every_model_allocation_file_is_governed derives the file set.
ALLOCATION_FILES = {
    VIS_F: ((VIS_F, VIS_N), {(REQUIREMENT, FUNCTION): 10}, {}, None),
    VIS_L: ((VIS_L, VIS_F), {(FUNCTION, LOGICAL): 8}, {}, None),
    VIS_P: ((VIS_P, VIS_L), {(LOGICAL, PHYSICAL): 9}, {}, None),
    MW_L: ((MW_L, MW_F), {(FUNCTION, LOGICAL): 7}, {}, None),
    MW_P: ((MW_P, MW_L), {(LOGICAL, PHYSICAL): 6}, {"SystemToSoftwareSignalMappingCandidate": 1}, None),
    AEBS_NEEDS: ((AEBS_NEEDS, AEBS_L, AEBS_F), {(REQUIREMENT, FUNCTION): 7}, {}, (REQUIREMENT, FUNCTION)),
    AEBS_L: ((AEBS_L, AEBS_F), {(FUNCTION, LOGICAL): 10}, {}, None),
    AEBS_P: ((AEBS_P, AEBS_L), {(LOGICAL, PHYSICAL): 7}, {}, None),
    AEBS_SIM: ((AEBS_SIM, AEBS_L), {(LOGICAL, PHYSICAL): 7}, {"LogicalToPhysicalItemRealization": 4}, None),
    SCORE_F: ((SCORE_F, SCORE_N, MW_F), {(REQUIREMENT, FUNCTION): 9}, {}, (REQUIREMENT, FUNCTION)),
    SCORE_L: ((SCORE_L, SCORE_F, MW_L), {(FUNCTION, LOGICAL): 2}, {}, (FUNCTION, LOGICAL)),
    SCORE_P: ((SCORE_P, SCORE_L, MW_L), {(LOGICAL, PHYSICAL): 7}, {"SystemToSoftwareSignalMappingCandidate": 3},
              (LOGICAL, PHYSICAL)),
    DRIVING_F: ((DRIVING_F, DRIVING_N), {(REQUIREMENT, FUNCTION): 35}, {}, (REQUIREMENT, FUNCTION)),
    DRIVING_L: ((DRIVING_L, DRIVING_F), {(FUNCTION, LOGICAL): 7}, {}, (FUNCTION, LOGICAL)),
    DRIVING_P: ((DRIVING_P, DRIVING_L), {(LOGICAL, PHYSICAL): 8}, {"SystemToSoftwareSignalMappingCandidate": 9},
                (LOGICAL, PHYSICAL)),
    ASSIST_F: ((ASSIST_F, ASSIST_N), {(REQUIREMENT, FUNCTION): 12}, {}, (REQUIREMENT, FUNCTION)),
    ASSIST_L: ((ASSIST_L, ASSIST_F), {(FUNCTION, LOGICAL): 4}, {}, (FUNCTION, LOGICAL)),
    ASSIST_P: ((ASSIST_P, ASSIST_L), {(LOGICAL, PHYSICAL): 7}, {"SystemToSoftwareSignalMappingCandidate": 8},
               (LOGICAL, PHYSICAL)),
    HMI_F: ((HMI_F, HMI_N), {(REQUIREMENT, FUNCTION): 17}, {}, (REQUIREMENT, FUNCTION)),
    HMI_L: ((HMI_L, HMI_F), {(FUNCTION, LOGICAL): 5}, {}, (FUNCTION, LOGICAL)),
    HMI_P: ((HMI_P, HMI_L), {(LOGICAL, PHYSICAL): 4}, {"SystemToSoftwareSignalMappingCandidate": 8},
            (LOGICAL, PHYSICAL)),
    EE_F: ((EE_F, EE_N), {(REQUIREMENT, FUNCTION): 10}, {}, (REQUIREMENT, FUNCTION)),
    EE_L: ((EE_L, EE_F), {(FUNCTION, LOGICAL): 5}, {}, (FUNCTION, LOGICAL)),
    EE_P: ((EE_P, EE_L), {(LOGICAL, PHYSICAL): 4}, {"SystemToSoftwareSignalMappingCandidate": 11},
           (LOGICAL, PHYSICAL)),
    EE_SW: ((EE_SW, EE_L, EE_P), {(LOGICAL, PHYSICAL): 4},
            {"SystemToSoftwareSignalMappingCandidate": 6, "SoftwareToNodeAssignment": 4},
            (LOGICAL, PHYSICAL)),
    EE_TIMING_F: ((EE_TIMING_F, EE_TIMING_N), {(REQUIREMENT, FUNCTION): 17}, {}, (REQUIREMENT, FUNCTION)),
}
LINEAGE_FILES = (VIS_F, VIS_L, VIS_P, VIS_N, MW_F, MW_L, MW_P, AEBS_P, AEBS_F, AEBS_L, AEBS_SIM, AEBS_NEEDS,
                 DRIVING_F, DRIVING_L, DRIVING_P, ASSIST_F, ASSIST_L, ASSIST_P, HMI_F, HMI_L, HMI_P, EE_F,
                 EE_L, EE_P, EE_SW, EE_TIMING_F, KERNEL / "de4sdv_method_context.sysml")
# AEBS core endpoint lineage, pinned exactly. The two composites are a
# recorded pre-existing deviation (w6-transition-record.md), not a pattern.
AEBS_CORE_LINEAGE = {
    AEBS_F: (FUNCTION, {"AcquireVehicleAndTargetState", "AssessForwardCollisionRisk", "RequestDriverWarning",
                        "EvaluateDriverOverride", "RequestEmergencyBraking", "MonitorAEBSFailureStatus",
                        "RecordAEBSEvidenceEvent", "VehicleTargetAEBSFunctionalFlow"}),
    AEBS_L: (LOGICAL, {"StateAcquisitionAndNormalization", "EgoPathPrediction", "TargetProcessing",
                       "CollisionRiskEvaluation", "InterventionDecisionAndArbitration", "DriverWarningManagement",
                       "EmergencyInterventionCoordination", "HealthAndDegradationSupervision", "EvidenceRecording",
                       "VehicleTargetAEBSSystem"}),
    AEBS_P: (PHYSICAL, {"AutowareAutonomousEmergencyBrakingNode"}),
    AEBS_SIM: (PHYSICAL, {"DeployedAEBNode", "DiagnosticGraphAggregatorNode",
                          "CommandModeToOperationModeAvailabilityConverterNode", "MrmHandlerNode",
                          "EmergencyStopOperatorNode", "LegacyVehicleCommandGateNode"}),
}
AEBS_CORE_COMPOSITE_DEVIATIONS = {"VehicleTargetAEBSFunctionalFlow", "VehicleTargetAEBSSystem"}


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


# An optional short name (<'REQ-MW-010'>) may precede the declared name, and a
# usage may have more than one type (``part adapter : A, B``).
USAGE = r"\b(?:part|action|requirement)\s+(?:<'[^']*'>\s*)?{name}\s*:\s*(\w+(?:\s*,\s*\w+)*)\s*([{{;])"


def member(body: str, name: str):
    hits = list(re.finditer(USAGE.format(name=re.escape(name)), direct(body)))
    assert len(hits) <= 1, (name, "ambiguous member")
    if not hits:
        return None
    hit = hits[0]
    return hit[1], (block(body, hit.end() - 1) if hit[2] == "{" else "")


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
        candidates += [(m[1], block(code, m.end() - 1) if m[2] == "{" else "")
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
            try:
                found = member(definition(codes, typed)[1], segment)
            except AssertionError:
                found = None  # a type that the searched files do not define, such as a kernel class
            if found is not None:
                break
        assert found is not None, (path, segment)
        current, inline = found
    return current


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


@pytest.mark.parametrize("path", sorted(GOVERNED, key=str), ids=lambda p: p.stem)
def test_exact_endpoint_definitions_carry_one_direct_governed_lineage(path):
    code = code_of(path)
    base, names = GOVERNED[path]
    actual = set(re.findall(rf"\b(?:part|action)\s+def\s+(\w+)\s*:>\s*{base}\b", code))
    assert actual == names
    allowed = {f":> {base}"} | {f":> {base}, {extra}" for extra in EXTRA_BASES.get(path, ())}
    for name in names:
        header, _ = definition([code], name)
        assert header in allowed, (name, header)
    assert code.count(f"private import DE4SDV_TraceVocabulary::{base};") == 1
    assert not re.search(rf"\bdef\s+{base}\b", code), "local homonym would shadow the kernel identity"
    others = {FUNCTION, LOGICAL, PHYSICAL} - {base}
    assert not any(re.search(rf":>\s*[^{{;]*\b{other}\b", code) for other in others), "second layer meaning"
    for name in NOT_ENDPOINTS[path]:
        header, _ = definition([code], name)
        assert not set(re.findall(r"\w+", header)) & {FUNCTION, LOGICAL, PHYSICAL}, name
    for header in re.findall(r"\b(?:item|port)\s+def\s+\w+\b([^{;]*)", code):
        assert not set(re.findall(r"\w+", header)) & {FUNCTION, LOGICAL, PHYSICAL}, header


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
            pair = untyped
        else:
            assert kind in PAIRS, (name, kind, "allocation definition outside the governed profile")
            pair = PAIRS[kind]
        left, right = resolve(source, files), resolve(target, files)
        for endpoint, base in ((left, pair[0]), (right, pair[1])):
            ancestors = lineage(codes, endpoint)
            assert base in ancestors, (name, endpoint, base)
            assert not ({FUNCTION, LOGICAL, PHYSICAL} - {base}) & ancestors, (name, endpoint, "overlapping layers")
        counts[pair] = counts.get(pair, 0) + 1
    assert counts == expected
    assert excluded == expected_excluded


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


def test_recorded_composite_deviations_are_never_allocation_endpoints():
    ends = set()
    for path, (files, _, _, _) in ALLOCATION_FILES.items():
        for _, kind, source, target in allocations(code_of(path)):
            if kind not in EXCLUDED_ALLOCATION_DEFS:
                ends |= {*types_of(resolve(source, files)), *types_of(resolve(target, files))}
    assert len(ends) >= 60, "the scan must resolve the allocation endpoints"
    assert not ends & AEBS_CORE_COMPOSITE_DEVIATIONS


@pytest.mark.parametrize("path", sorted(AEBS_CORE_LINEAGE, key=str), ids=lambda p: p.stem)
def test_aebs_core_endpoint_lineage_is_pinned_with_named_composite_deviations(path):
    code = code_of(path)
    base, names = AEBS_CORE_LINEAGE[path]
    actual = set(re.findall(rf"\b(?:part|action)\s+def\s+(\w+)\s*:>\s*{base}\b", code))
    assert actual == names
    others = {FUNCTION, LOGICAL, PHYSICAL} - {base}
    assert not any(re.search(rf":>\s*[^{{;]*\b{other}\b", code) for other in others), "second layer meaning"


def test_signal_mapping_allocation_stays_outside_the_allocated_to_pairs():
    rows = [row for row in allocations(code_of(MW_P)) if row[1] in EXCLUDED_ALLOCATION_DEFS]
    assert [row[0] for row in rows] == ["vehicleSpeedSystemToSoftwareSignalCandidate"]
    assert rows[0][3].endswith("aaosSignal::vehicleSpeed")


def validation_plan_population():
    raw = AEBS_NEEDS.read_text(encoding="utf-8")
    code = strip_comments(raw)
    plans = {}
    for match in re.finditer(r"\bpart\s+(\w+)\s*:\s*ValidationPlanningScenario\s*\{", raw):
        body = block(raw, match.end() - 1)
        ids = re.match(r"\s*doc\s*/\*\s*(VAL-AEBS-\d{3}),\s*(N-AEBS-\d{3}):", body)
        assert ids, (match[1], "planning doc must start with the VAL and need identifiers")
        plans[match[1]] = (ids[1], ids[2])
    links = re.findall(r"\bconnection\s+(\w+)\s*:\s*ValidationPlanningAssociation\s+connect\s+(\w+)\s+to\s+(\w+)\s*;", code)
    assert len(links) == len(re.findall(r"\bValidationPlanningAssociation\b", code))
    needs = {}
    for match in re.finditer(r"\brequirement\s+(need\w+)\s*:\s*\w+\s*\{", raw):
        ident = re.match(r"\s*doc\s*/\*\s*(N-AEBS-\d{3})\b", block(raw, match.end() - 1))
        if ident:
            needs[match[1]] = ident[1]
    return plans, links, needs


def test_every_yaml_validation_scenario_has_one_model_planning_association():
    plans, links, needs = validation_plan_population()
    rows = yaml.safe_load(AEBS_YAML.read_text(encoding="utf-8"))["validation_scenarios"]
    expected = {(row["id"], row["validates_need"]) for row in rows}
    assert len(expected) == len(rows) == 9
    assert set(plans.values()) == expected and len(plans) == len(expected)
    connected = {}
    for _, need, plan in links:
        assert plan in plans and need in needs, (need, plan)
        assert needs[need] == plans[plan][1], (need, plan, "association must target the planned need")
        connected.setdefault(plan, []).append(need)
    assert set(connected) == set(plans) and all(len(v) == 1 for v in connected.values())


def test_validation_planning_docs_claim_no_execution_result_or_acceptance():
    raw = AEBS_NEEDS.read_text(encoding="utf-8")
    for match in re.finditer(r"\bpart\s+\w+\s*:\s*ValidationPlanningScenario\s*\{", raw):
        body = block(raw, match.end() - 1)
        assert "No execution, result or acceptance." in body
        assert not re.search(r"\b(passed|validated|accepted|verdict)\b", body, re.I), body


def _trace_vocabulary_code():
    return TRACE_VOCABULARY.read_text(encoding="utf-8")


# Exact non-claim wording of each successor definition (topic 1/2/5 boundaries).
ROLE_NON_CLAIMS = {
    "allocatedTo": ("never from usage or allocation names",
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
    return {m[1]: " ".join(m[2].replace("*", " ").split())
            for m in re.finditer(r"\bcomment\s+(\w+)VocabularyRole\s+about\s+[\w\s,]+?\s*/\*(.*?)\*/", text, re.S)}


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
    carriers = {row["carrier"] for rows in contract["relations"].values() for row in rows}
    assert set(re.findall(r"\bconnection\s+def\s+(\w+)", code)) == carriers | {DERIVATION_CONNECTION}
    assert model_contract().classes[DERIVATION_CONNECTION]["kernel"] == {
        "file": TRACE_VOCABULARY.relative_to(ROOT).as_posix(),
        "declaration": f"connection def {DERIVATION_CONNECTION}"}
    classes = {entry["declaration"].split()[-1] for entry in contract["classes"].values()
               if entry["file"].endswith(TRACE_VOCABULARY.name)}
    phase8_compute_node_defs = {
        "ComputeNodeAllocationElement": "part def ComputeNodeAllocationElement",
        "SoftwareToNodeAssignment": "allocation def SoftwareToNodeAssignment",
    }
    for identity, declaration in phase8_compute_node_defs.items():
        assert model_contract().classes[identity]["kernel"] == {
            "file": TRACE_VOCABULARY.relative_to(ROOT).as_posix(),
            "declaration": declaration,
        }
    records = {"TraceRelationRecord", "RetiredRelationRecord", "TraceVocabularyVersionRecord"}
    assert set(re.findall(r"\bdef\s+(\w+)", code)) == (
        carriers | {DERIVATION_CONNECTION} | classes | set(phase8_compute_node_defs) | records
    )
    assert not re.search(r"\b(?:connection|allocation|interface|flow)\s+(?!def\b)\w+", code), "carrier usage in kernel"


def test_each_successor_predicate_owns_one_vocabulary_role_definition():
    from de4sdv.semantic.model_contract import load_trace_contract
    contract = load_trace_contract(ROOT)
    text = re.sub(r"//[^\n]*", "", _trace_vocabulary_code())
    roles = {m[1]: (set(re.split(r"\s*,\s*", m[2].strip())), m[3])
             for m in re.finditer(r"\bcomment\s+(\w+)VocabularyRole\s+about\s+([\w\s,]+?)\s*/\*(.*?)\*/", text, re.S)}
    assert set(roles) == set(contract["relations"])
    retired = set(contract["retired"])
    mentioned = set()
    for predicate, rows in contract["relations"].items():
        about, body = roles[predicate]
        assert about == {row["carrier"] for row in rows}, predicate
        assert "Successor" in body and "definition" in body
        mentioned |= {name for name in retired if re.search(rf"\b{name}\b", body)}
    assert mentioned == retired, "every retired name must name its successor definition"


def test_relationship_and_trace_redesign_elements_stay_in_place():
    """The model elements of the relationship and trace redesign stay in place:
    retirement and successor records, trace obligations and their usages. The
    transition record and plan that accounted for them are archived."""
    assured = (KERNEL / "de4sdv_method_context.sysml").read_text(encoding="utf-8")
    for role in ("hasEvidenceStatusVocabularyRole", "supportedByEvidenceVocabularyRole"):
        assert re.search(rf"\bcomment\s+{role}\s+about\b", assured), role
    carriers = _trace_vocabulary_code()
    for name in ("oldRealization", "oldDeployment", "oldRegulatoryName", "oldValidationForward",
                 "oldValidationInverse", "requirementAllocation", "functionAllocation", "physicalAllocation",
                 "validationPlanning", "regulatoryProvenance"):
        assert re.search(rf"\bpart\s+{name}\s*:", carriers), name
    # The trace obligations live in the increment-workflow package, which also
    # declares the increment charter as their specialization; a declaration is
    # typed by either.
    workflow = (KERNEL / "de4sdv_increment_workflow.sysml").read_text(encoding="utf-8")
    assert re.search(r"\bpart\s+def\s+IncrementTraceObligations\b", workflow)
    assert re.search(r"\bpart\s+def\s+IncrementCharter\s*:>\s*IncrementTraceObligations\b", workflow)
    for usage, framing in (("visualizationTraceObligations", "aebs/aebs_visualization_framing.sysml"),
                           ("traceObligationsMW002", "middleware/middleware_increment_framing.sysml")):
        assert re.search(rf"\bpart\s+{usage}\s*:\s*(?:IncrementTraceObligations|IncrementCharter)\b",
                         (FEATURES / framing).read_text())


def test_retired_trace_vocabulary_has_no_model_usage():
    for path in sorted((ROOT / "textual-notation-of-model").rglob("*.sysml")):
        code = strip_comments(path.read_text(encoding="utf-8"))
        assert not re.search(r"\b(TraceLink|RequiredTraceChain|IncrementTraceabilityShell)\b", code), path
        assert not re.search(r"\b(realizedBy|deployedTo|validatedBy|validatesFitnessForUse|constrainedBy)\b",
                             re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)), path

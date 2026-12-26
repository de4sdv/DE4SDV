"""Check the living vehicle roots, platform software and ADAS/AD sensing (ADR 0029, ADR 0030)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic import relation_checks as rc
from de4sdv.semantic.increment_scope import ModelView
from de4sdv.semantic.living_evaluation import check_system2_isolation, evaluate_domain
from de4sdv.semantic.living_scope import (
    EXECUTION_ENVIRONMENTS_SOURCE,
    SHARED_ASSETS_PREFIX,
    SYSTEM1_LAYER,
    SYSTEM2_FEATURE_MODEL,
    SYSTEM2_LAYER,
    discover_domains,
)
from de4sdv.semantic.relation_checks import SAF_CATALOGUE, SAF_DOMAINS
from increment_model_fixtures import cut_method_builder, ref
from scripts import generate_view_index, list_view_folders
from sysml_shapes import MODEL_ROOT, braced_body, code_with_offsets, strip_comments
from test_revision_index import _traversal

ROOT = Path(__file__).resolve().parents[1]
SHARED_ASSETS = MODEL_ROOT / "packages" / "shared-assets"
VEHICLE_DIR = SHARED_ASSETS / "vehicle"
ADAS_AD_DIR = SHARED_ASSETS / "adas-ad"
PLATFORM_DIR = SHARED_ASSETS / "platform-software"
PLATFORM_FILE = PLATFORM_DIR / "platform_physical_software_realization.sysml"
ARCHITECTURE_DIR = MODEL_ROOT / "packages" / "architecture"

VEHICLE_SYSTEM_FILE = VEHICLE_DIR / "vehicle_system.sysml"
VEHICLE_LOGICAL_FILE = VEHICLE_DIR / "vehicle_logical_architecture.sysml"
VEHICLE_PHYSICAL_FILE = VEHICLE_DIR / "vehicle_physical_architecture.sysml"
VEHICLE_REQ_FILE = VEHICLE_DIR / "vehicle_requirements.sysml"
SENSING_FILE = ADAS_AD_DIR / "vehicle_sensing_boundary.sysml"
ADR_0030 = ROOT / "docs" / "architecture-decisions" / "0030-adopt-vehicle-reference-logical-and-physical-decomposition.md"
ADR_README = ROOT / "docs" / "architecture-decisions" / "README.md"
REVISION = me.RevisionIdentity("a" * 40, "project-vehicle-root", "commit-vehicle-root", "full-model")

_ROLLOUT_STAGE_RE = re.compile(r"\b(?:Stage\s+[0-5][a-f]?|Bucket\s+[AB])\b", re.IGNORECASE)


def test_adr_0030_is_recorded_and_indexed() -> None:
    """ADR 0030 exists, is Accepted, and is listed in the ADR index."""
    assert ADR_0030.is_file()
    adr_text = ADR_0030.read_text(encoding="utf-8")
    assert "Accepted" in adr_text
    assert "VehicleLogicalSystem" in adr_text
    assert "VehiclePhysicalSystem" in adr_text
    assert ADR_0030.name in ADR_README.read_text(encoding="utf-8")
    # Accepted Decision 1 preserves its original transitional-assets record; platform ownership lives in a dated note.
    assert "### Platform execution-role ownership" in adr_text
    assert "SDVPlatformStack`,\n     `VehicleSensingAssembly`, and `VehicleTargetExecutionEnvironment` remain" in adr_text


def test_vehicle_root_model_separates_logical_and_physical_system1_roots() -> None:
    """vehicle/ splits cleanly by layer: VehicleSystem, VehicleLogicalSystem, VehiclePhysicalSystem, VehicleRequirements."""
    sys_code = strip_comments(VEHICLE_SYSTEM_FILE.read_text(encoding="utf-8"))
    log_code = strip_comments(VEHICLE_LOGICAL_FILE.read_text(encoding="utf-8"))
    phys_code = strip_comments(VEHICLE_PHYSICAL_FILE.read_text(encoding="utf-8"))

    # Level 1 black-box system root + living assumptions/gaps (no logical/physical white-box clutter).
    assert "package DE4SDV_VehicleSystem" in sys_code
    assert "part def VehicleSystem" in sys_code
    assert "part vehicleSystem : VehicleSystem" in sys_code
    assert "part def VehicleLogicalSystem" not in sys_code
    assert "part def VehiclePhysicalSystem" not in sys_code
    assert "private import DE4SDV_IncrementGovernance::LifecycleDisposition;" in sys_code

    # Living governance items without per-increment charter boilerplate, all gaps with explicit deferred disposition.
    assert "item vehicleLogicalPhysicalSeparationAssumption : IncrementAssumption" in sys_code
    for gap_name in (
        "vehicleLogicalDomainsConsolidationGap",
        "vehiclePlatformStackConsolidationGap",
        "vehicleSensingIntegrationGap",
    ):
        gap_body = braced_body(sys_code, f"item {gap_name} : IncrementGap")
        assert "attribute :>> disposition = LifecycleDisposition::deferred;" in gap_body, gap_name
    coordination = braced_body(sys_code, "item <'GAP-VEHICLE-001'> vehicleCommandCoordinationGap : IncrementGap")
    assert "attribute :>> disposition = LifecycleDisposition::deferred;" in coordination
    warning = braced_body(sys_code, "item <'GAP-VEHICLE-002'> vehicleWarningPresentationGap : IncrementGap")
    assert "attribute :>> disposition = LifecycleDisposition::deferred;" in warning
    assert "EngineeringIncrement" not in sys_code
    assert "IncrementCharter" not in sys_code

    # Level 1 Logical root stays strictly hardware- and platform-agnostic and specializes VehicleSystem (ADR 0030).
    assert "package DE4SDV_VehicleLogicalArchitecture" in log_code
    assert "private import DE4SDV_VehicleSystem::VehicleSystem;" in log_code
    assert "private import DE4SDV_VehicleNetworkLogicalArchitecture::VehicleNetworkLogicalSystem;" in log_code
    assert "private import DE4SDV_PlatformSoftwareLogicalArchitecture::VehicleBaseServicesLogicalSystem;" in log_code
    logical_body = braced_body(log_code, "part def VehicleLogicalSystem :> VehicleSystem")
    assert "SDVPlatformStack" not in logical_body
    assert "VehicleTargetExecutionEnvironment" not in logical_body
    assert "VehicleSensingAssembly" not in logical_body
    assert "EE" not in logical_body
    assert "Physical" not in logical_body
    assert "Software" not in logical_body
    assert "part vehicleNetwork : VehicleNetworkLogicalSystem;" in logical_body
    assert "part vehicleBaseServices : VehicleBaseServicesLogicalSystem;" in logical_body
    assert "part vehicleLogicalSystem : VehicleLogicalSystem" in log_code

    logical_concern = braced_body(log_code, "concern vehicleLogicalStructureConcern : ConceptualStructureConcern")
    assert "stakeholder systemsEngineer : SystemsEngineer;" in logical_concern
    assert "stakeholder reviewer : OpenSourceReviewer;" in logical_concern
    logical_view = braced_body(log_code, "view vehicleLogicalStructureView")
    assert "viewpoint selectedLogicalStructureViewpoint : SystemStructureDefinitionViewpoint" in logical_view
    assert "frame vehicleLogicalStructureConcern;" in logical_view
    assert "expose VehicleLogicalSystem;" in logical_view
    assert "expose VehicleLogicalSystem::vehicleNetwork;" in logical_view
    assert "expose VehicleLogicalSystem::vehicleBaseServices;" in logical_view
    assert "render asTreeDiagram;" in logical_view

    # Neither mixed platform catalogue belongs to the vehicle.
    assert "package DE4SDV_VehiclePhysicalArchitecture" in phys_code
    assert "private import DE4SDV_VehicleSystem::VehicleSystem;" in phys_code
    assert "private import DE4SDV_PlatformPhysicalSoftwareRealization::PlatformSoftwareRealization;" in phys_code
    assert not re.search(r"\b(?:SDVPlatformStack|VehicleTargetExecutionEnvironment|platformStack|vehicleComputeTarget)\b", phys_code)
    assert "private import DE4SDV_VehicleNetworkPhysicalEERealization::VehicleNetworkEERealization;" in phys_code
    assert "private import DE4SDV_VehicleNetworkPhysicalSoftwareRealization::VehicleNetworkSoftwareRealization;" in phys_code
    assert "#PhysicalSoftwareRealization" not in phys_code
    physical_body = braced_body(phys_code, "part def VehiclePhysicalSystem :> VehicleSystem")
    assert "part platformSoftware : PlatformSoftwareRealization;" in physical_body
    assert "part perceptionSoftware : PerceptionSoftwareRealization;" in physical_body
    assert "part vehicleEERealization : VehicleEERealization;" in physical_body
    assert "VehicleNetworkEERealization" not in physical_body
    assert "part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization;" in physical_body
    assert "PhysicalSystem" not in physical_body
    assert "vehicleNetworkPhysical" not in physical_body
    assert "part vehiclePhysicalSystem : VehiclePhysicalSystem" in phys_code

    physical_concern = braced_body(phys_code, "concern vehiclePhysicalStructureConcern : PhysicalStructureConcern")
    assert "stakeholder systemsEngineer : SystemsEngineer;" in physical_concern
    assert "stakeholder reviewer : OpenSourceReviewer;" in physical_concern
    physical_view = braced_body(phys_code, "view vehiclePhysicalStructureView")
    assert "viewpoint selectedPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint" in physical_view
    assert "frame vehiclePhysicalStructureConcern;" in physical_view
    assert "expose vehiclePhysicalSystem;" in physical_view
    assert "expose vehiclePhysicalSystem::platformSoftware;" in physical_view
    assert "expose vehiclePhysicalSystem::actuationSoftware;" in physical_view
    assert "expose vehiclePhysicalSystem::perceptionSoftware;" in physical_view
    for group in ("motionSensors", "perceptionSensors"):
        assert f"expose vehiclePhysicalSystem::vehicleEERealization::{group};" in physical_view
    assert "expose vehiclePhysicalSystem::vehicleEERealization;" in physical_view
    assert "expose vehiclePhysicalSystem::vehicleEERealization::centralComputer;" in physical_view
    assert "expose vehiclePhysicalSystem::vehicleEERealization::vehicleNetworkEERealization;" in physical_view
    assert "expose vehiclePhysicalSystem::vehicleNetworkSoftwareRealization;" in physical_view
    # Compartment rows show bound references as if they were additional owned parts.
    assert "attribute maxCompartmentEntries = 0;" in physical_view
    assert "render asTreeDiagram;" in physical_view

    # Requirements root targets black-box VehicleSystem; VehicleIntegrationRequirements binds subsystem groups.
    req_code = strip_comments(VEHICLE_REQ_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleRequirements" in req_code
    assert "private import DE4SDV_VehicleSystem::VehicleSystem;" in req_code
    assert "private import DE4SDV_VehicleNetworkNeedsRequirements::VehicleNetworkRequirements;" in req_code
    assert "private import DE4SDV_PlatformSoftwareNeedsRequirements::PlatformSoftwareRequirements;" in req_code
    req_body = braced_body(req_code, "requirement def VehicleRequirements")
    assert "subject vehicle : VehicleSystem;" in req_body
    assert "vehicleNetworkRequirements" not in req_body
    integration = braced_body(req_code, "requirement def VehicleIntegrationRequirements :> VehicleRequirements")
    assert "subject vehicle : VehicleLogicalSystem;" in integration
    network = braced_body(integration, "requirement vehicleNetworkRequirements : VehicleNetworkRequirements")
    assert "subject vehicleNetwork = vehicle.vehicleNetwork;" in network
    platform_reqs = braced_body(integration, "requirement platformSoftwareRequirements : PlatformSoftwareRequirements")
    assert "subject platformSoftware = vehicle.vehicleBaseServices;" in platform_reqs


def test_vehicle_journey_binds_the_vehicle_and_actors_to_one_operating_situation() -> None:
    source = VEHICLE_DIR / "vehicle_operational_context.sysml"
    assert source.is_file(), "The vehicle has no operating context"
    code = _sensing_code(source)
    assert "private import DE4SDV_VehicleSystem::VehicleSystem;" in code
    assert "private import DE4SDV_OperationalContext::SystemContext;" in code
    context = braced_body(code, "part vehicleOperationalContext : SystemContext")
    assert context.split() == (
        "part vehicle : VehicleSystem :>> systemOfInterest; part driver : Driver[1] :> actors; "
        "part roadEnvironment : RoadEnvironment[1] :> actors; part traffic : OperationalTarget[0..*] :> actors;"
    ).split()
    definition = braced_body(code, "use case def DriveInTraffic :> SYSMODSystemUseCaseBase")
    assert definition.split() == (
        "subject vehicle : VehicleSystem; actor driver : Driver; "
        "actor roadEnvironment : RoadEnvironment; actor traffic : OperationalTarget[0..*]; "
        "attribute redefines ucMotivation = ; attribute redefines ucTrigger = ; "
        "attribute redefines ucResult = ; objective { }"
    ).split()
    story = braced_body(code, "use case driveInTraffic : DriveInTraffic")
    assert story.split() == (
        "subject vehicle = vehicleOperationalContext::vehicle; "
        "actor driver = vehicleOperationalContext::driver; "
        "actor roadEnvironment = vehicleOperationalContext::roadEnvironment; "
        "actor traffic : OperationalTarget[0..*] = vehicleOperationalContext::traffic;"
    ).split()


def test_vehicle_journey_references_local_stories_without_requiring_them() -> None:
    source = VEHICLE_DIR / "vehicle_operational_context.sysml"
    assert source.is_file(), "The vehicle has no journey linking the local stories"
    code = _sensing_code(source)
    stories = {
        "collisionSituation": "DE4SDV_AEBSOperationalContext::vehicleTargetForwardCollisionStory",
        "closedLoopSituation": "DE4SDV_ClosedLoopDrivingOperationalContext::driveBoundedScenarioClosedLoop",
        "assistanceSituation": "DE4SDV_DriverAssistanceOperationalContext::driverAssistanceStory",
        "supervisionSituation": "DE4SDV_ODDMonitoringOperationalContext::oddMonitoringStory",
        "displaySituation": "DE4SDV_HmiDisplayOperationalContext::hmiDisplayStory",
    }
    links = re.findall(r"\bdependency (\w+) from driveInTraffic to ([\w:]+);", code)
    assert sorted(links) == sorted(stories.items())
    assert len(re.findall(r"\bdependency\b", code)) == len(links)
    assert not re.search(r"\b(?:include|filter|FeatureBinding|perform)\b", code)
    for suffix in ("Context", "Story"):
        name = f"vehicleOperational{suffix}"
        concern = braced_body(code, f"concern {name}Concern : Operational{suffix}Concern")
        assert "subject vehicle : VehicleSystem;" in concern
        view = braced_body(code, f"view {name}View")
        assert re.findall(r"\bframe (\w+);", view) == [name + "Concern"]
        assert "render asTreeDiagram;" in view
        expected = ["vehicleOperationalContext", "vehicleOperationalContext::*"] if suffix == "Context" else [
            "driveInTraffic", "driveInTraffic::*", *stories, *stories.values(),
        ]
        assert sorted(re.findall(r"\bexpose ([^;]+);", view)) == sorted(expected)


def test_vehicle_performs_candidate_flows_without_gating_emergency_braking() -> None:
    from test_trace_allocation_completeness import direct

    source = VEHICLE_DIR / "vehicle_functional_architecture.sysml"
    code = " ".join(code_with_offsets(source.read_text(encoding="utf-8")).split())
    package = braced_body(code, "package DE4SDV_VehicleFunctionalArchitecture")
    members = direct(package)
    assert "private import DE4SDV_VehicleSystem::VehicleSystem;" in package
    actions = {
        "vehicleCollisionResponse": ("AEBS", "VehicleTargetAEBSFunctionalFlow"),
        "vehiclePathProtection": ("PlatformSoftware", "ProtectEmergencyInterventionPath"),
        "vehicleClosedLoopDriving": ("ClosedLoopDriving", "ClosedLoopDrivingFunctionalFlow"),
        "vehicleDriverAssistance": ("DriverAssistance", "DriverAssistanceFunctionalFlow"),
        "vehicleODDSupervision": ("ODDMonitoring", "ODDMonitoringFunctionalFlow"),
    }
    boundary = braced_body(package, "part def VehicleFunctionalBoundary :> VehicleSystem")
    assert boundary.strip() == " ".join(f"perform {name};" for name in actions)
    assert len(re.findall(r"\bperform\b", package)) == len(actions)
    for name, (domain, flow) in actions.items():
        assert members.count(f"private import DE4SDV_{domain}FunctionalArchitecture::{flow};") == 1
        assert members.count(f"action {name} : {flow};") == 1
    assert len(re.findall(r"\baction\b", package)) == len(actions)

    # Review dependencies only. No succession, control or data path between the performances.
    links = re.findall(r"\bdependency (\w+) from ([\w:]+) to ([\w:]+(?:, [\w:]+)*);", members)
    assert len(re.findall(r"\bdependency\b", package)) == len(links)
    gap = "DE4SDV_VehicleSystem::vehicleCommandCoordinationGap"
    warning = "DE4SDV_VehicleSystem::vehicleWarningPresentationGap"
    assert sorted(links) == sorted([
        ("protectedRequest", "vehiclePathProtection", "vehicleCollisionResponse::requestBraking"),
        ("responseDuringJourney", "vehicleCollisionResponse", "DE4SDV_VehicleOperationalContext::driveInTraffic"),
        ("closedLoopSituationTrace", "vehicleClosedLoopDriving",
         "DE4SDV_ClosedLoopDrivingOperationalContext::driveBoundedScenarioClosedLoop"),
        ("assistanceSituationTrace", "vehicleDriverAssistance",
         "DE4SDV_DriverAssistanceOperationalContext::driverAssistanceStory"),
        ("supervisionSituationTrace", "vehicleODDSupervision", "DE4SDV_ODDMonitoringOperationalContext::oddMonitoringStory"),
        ("supervisedHighwayEngagement", "vehicleODDSupervision", "vehicleDriverAssistance"),
        ("highwayGateConsumer", "vehicleODDSupervision",
         "DE4SDV_ODDMonitoringFunctionalArchitecture::ODDMonitoringSystemProcess::"
         "driverAssistanceApplication::oddGateDriverAssistance"),
        ("reviewDrivingCommand", gap, "vehicleClosedLoopDriving, vehicleClosedLoopDriving::commandVehicle"),
        ("reviewActuationStop", gap, "vehicleClosedLoopDriving, vehicleClosedLoopDriving::applyCommands"),
        ("reviewStopDeadline", gap, "DE4SDV_ClosedLoopDrivingNeedsRequirements::reqStopOnLostCommands"),
        ("reviewAssistanceCommand", gap, "vehicleDriverAssistance, vehicleDriverAssistance::commandVehicle"),
        ("reviewEmergencyRequest", gap, "vehicleCollisionResponse, vehicleCollisionResponse::requestBraking"),
        ("reviewDriverOverride", gap, "vehicleCollisionResponse, vehicleCollisionResponse::evaluateOverride"),
        ("reviewAssistanceWarning", warning, "vehicleDriverAssistance, vehicleDriverAssistance::requestWarning"),
        ("reviewEmergencyWarning", warning, "vehicleCollisionResponse, vehicleCollisionResponse::requestWarning"),
        ("reviewWarningOrder", warning,
         "DE4SDV_DriverAssistanceNeedsRequirements::reqWarningRequestBeforeEmergencyBraking"),
        ("reviewDriverWarning", warning, "DE4SDV_AEBSNeedsRequirements::reqProvideCollisionWarning"),
        ("reviewMonitorIsolation", gap, "vehicleODDSupervision, "
         "DE4SDV_ODDMonitoringNeedsRequirements::reqIssueZeroCommandsToIndependentEmergencyBrakingPath"),
    ])
    assert not re.search(r"\b(?:filter|FeatureBinding|include|satisfy|port|succession|first|then|bind|flow|message|"
                         r"connect|connection|if|accept|send|transition|guard|constraint|decide|merge|join)\b", package)
    for domain, performance, action, definition in (
        ("closed_loop_driving", "vehicleClosedLoopDriving", "commandVehicle", "CommandVehicle"),
        ("closed_loop_driving", "vehicleClosedLoopDriving", "applyCommands", "ApplyCommandsAtActuation"),
        ("driver_assistance", "vehicleDriverAssistance", "commandVehicle", "GiveDrivingCommand"),
        ("driver_assistance", "vehicleDriverAssistance", "requestWarning", "RequestCollisionWarning"),
        ("aebs", "vehicleCollisionResponse", "requestWarning", "RequestDriverWarning"),
        ("aebs", "vehicleCollisionResponse", "evaluateOverride", "EvaluateDriverOverride"),
        ("aebs", "vehicleCollisionResponse", "requestBraking", "RequestEmergencyBraking"),
    ):
        source = ADAS_AD_DIR / f"{domain}_functional_architecture.sysml"
        flow = braced_body(_sensing_code(source), f"action def {actions[performance][1]}")
        assert f"action {action} : {definition} {{" in direct(flow)
    driving = _sensing_code(ADAS_AD_DIR / "closed_loop_driving_functional_architecture.sysml")
    sequence = direct(braced_body(driving, "action def ClosedLoopDrivingFunctionalFlow"))
    assert "first commandVehicle then applyCommands;" in sequence
    assert "flow from commandVehicle.command to applyCommands.command;" in sequence
    assistance = _sensing_code(ADAS_AD_DIR / "driver_assistance_functional_architecture.sysml")
    assert "flow from requestWarning.warningState to commandVehicle.warningState;" in direct(
        braced_body(assistance, "action def DriverAssistanceFunctionalFlow"))
    concern = braced_body(package, "concern vehicleFunctionalBehaviorConcern : FunctionalBehaviorConcern")
    assert "subject vehicle : VehicleFunctionalBoundary;" in concern
    view = braced_body(package, "view vehicleFunctionBreakdownView")
    assert "frame vehicleFunctionalBehaviorConcern;" in view
    assert re.findall(r"\bexpose ([^;]+);", view) == [
        "VehicleFunctionalBoundary", *actions,
        "vehiclePathIsolation", "DE4SDV_PlatformSoftwareNeedsRequirements::reqIsolateSafetyPath",
    ]
    assert "render asTreeDiagram;" in view


def test_vehicle_odd_gate_reaches_only_assistance_and_status_reaches_the_driver() -> None:
    from test_odd_monitoring_functional_architecture import PARTICIPANTS, PROCESS_FLOWS
    from test_trace_allocation_completeness import direct

    odd = _sensing_code(ADAS_AD_DIR / "odd_monitoring_functional_architecture.sysml")
    process = braced_body(odd, "action def ODDMonitoringSystemProcess")
    members = direct(process)
    assert len(re.findall(r"\bpart\b", process)) == len(PARTICIPANTS)
    for role, (typed, bound, actions) in PARTICIPANTS.items():
        header = f"ref part {role} : {typed} = {bound}"
        assert header + " {" in members
        expected = [f"perform action {name} : {definition};" for name, definition in actions.items()]
        if role == "oddComplianceMonitor":
            expected.append("perform oddMonitoringFunctionalFlow;")
        assert braced_body(process, header).strip() == " ".join(expected)
    flows = re.findall(r"\bflow from ([\w.]+) to ([\w.]+);", members)
    assert len(re.findall(r"\bflow\b", process)) == len(flows)
    assert sorted(flows) == sorted(PROCESS_FLOWS)
    assert not re.search(r"\b(?:bind|connect|connection|message|send|succession|protectedAEBSPath)\b", process)
    monitor = "oddComplianceMonitor.oddMonitoringFunctionalFlow"
    carrier = "scorePath.oddCarryExchangesOverSCORE"
    display = "oddStatusPresentation.oddPresentODDStatus"
    outputs = [pair for pair in flows if pair[0].startswith((monitor + ".", carrier + ".", display + "."))]
    assert sorted(outputs) == sorted([
        (f"{monitor}.gateCommand", f"{carrier}.gateCommand"),
        (f"{carrier}.carriedGateCommand", "driverAssistanceApplication.oddGateDriverAssistance.gateCommand"),
        (f"{monitor}.statusRequest", f"{carrier}.statusRequest"),
        (f"{carrier}.carriedStatusRequest", f"{display}.statusRequest"),
        (f"{display}.driverNotification", "driver.oddReceiveODDNotification.driverNotification"),
    ])

    # The statement is English, not a quoted attribute or a documentation note.
    raw = (ADAS_AD_DIR / "odd_monitoring_needs_requirements.sysml").read_text(encoding="utf-8")
    code = code_with_offsets(raw, keep_identifiers=True)
    name = "reqIssueZeroCommandsToIndependentEmergencyBrakingPath"
    header = re.search(rf"\brequirement\s+<'_+'>\s+{name}\s*:\s*RequirementCandidate\s*\{{", code)
    assert header and "<'REQ-ODD-012'>" in raw[header.start():header.end()]
    body = braced_body(code, header[0][:-1])
    statements = list(re.finditer(r"\brequire\s+constraint\s+statement\s*\{", direct(body)))
    assert len(statements) == 1
    pos = header.end() + statements[0].end()
    assert " ".join(raw[pos:code.index("}", pos)].split()) == (
        'language "English" /* Across each monitor state in each run, the runtime ODD monitor shall issue '
        'zero commands, gates or state overrides to the independent emergency braking path. */')


def _logical_members(body: str) -> list[str]:
    # These integration roots contain only direct, typed composite parts.
    declarations = " ".join(body.split()).removeprefix("doc ")
    assert declarations.endswith(";")
    return sorted(member.strip() for member in declarations[:-1].split(";"))


def test_vehicle_composes_one_adas_subsystem_and_exposes_its_logical_parts() -> None:
    code = code_with_offsets(VEHICLE_LOGICAL_FILE.read_text(encoding="utf-8"))
    vehicle = braced_body(code, "part def VehicleLogicalSystem :> VehicleSystem")
    assert "private import DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem;" in code
    assert _logical_members(vehicle) == [
        "part adas : ADASLogicalSystem",
        "part vehicleBaseServices : VehicleBaseServicesLogicalSystem",
        "part vehicleNetwork : VehicleNetworkLogicalSystem",
    ]
    view = braced_body(code, "view vehicleLogicalStructureView")
    assert "filter not (@ SysML::AllocationUsage);" in view
    # Show each role at its declaring owner, not through an allocation end.
    adas = "DE4SDV_ADASLogicalArchitecture::ADASLogicalSystem"
    assert sorted(re.findall(r"\bexpose\s+([^;]+);", view)) == sorted([
        "VehicleLogicalSystem", "VehicleLogicalSystem::vehicleNetwork",
        "VehicleLogicalSystem::vehicleBaseServices", "VehicleLogicalSystem::adas",
        adas, f"{adas}::vehicleTargetAEBS", f"{adas}::closedLoopDriving",
        f"{adas}::driverAssistance", f"{adas}::oddMonitoring",
    ])


def test_adas_composes_existing_logical_roots_without_making_candidates_mandatory() -> None:
    source = ADAS_AD_DIR / "adas_logical_architecture.sysml"
    assert source.is_file(), "The vehicle has no ADAS/AD logical composition"
    code = code_with_offsets(source.read_text(encoding="utf-8"))
    package = braced_body(code, "package DE4SDV_ADASLogicalArchitecture")
    assert "#LogicalArchitecture" not in package  # Integration root, not a second allocation layer.
    body = braced_body(package, "part def ADASLogicalSystem")
    expected = [
        ("vehicleTargetAEBS", "VehicleTargetAEBSLogicalSystem", "", "AEBS", "aebs"),
        ("closedLoopDriving", "ClosedLoopDrivingLogicalSystem", "[0..1]", "ClosedLoopDriving", "closed_loop_driving"),
        ("driverAssistance", "DriverAssistanceLogicalSystem", "[0..1]", "DriverAssistance", "driver_assistance"),
        ("oddMonitoring", "ODDComplianceMonitorLogicalSystem", "[0..1]", "ODDMonitoring", "odd_monitoring"),
    ]
    assert _logical_members(body) == sorted(
        f"part {role} : {kind}{bounds}" for role, kind, bounds, _, _ in expected
    )
    # Keep feature selection out of the integration package, including its imports.
    imports, definition = package.split("part def ADASLogicalSystem")
    assert sorted(" ".join(imports.split()).removesuffix(";").split("; ")) == sorted(
        f"private import DE4SDV_{prefix}LogicalArchitecture::{kind}" for _, kind, _, prefix, _ in expected
    )
    assert definition.strip() == "{" + body + "}"
    for _, kind, _, prefix, stem in expected:
        owner = f"DE4SDV_{prefix}LogicalArchitecture"
        provider = ADAS_AD_DIR / f"{stem}_logical_architecture.sysml"
        definitions = braced_body(code_with_offsets(provider.read_text(encoding="utf-8")), f"package {owner}")
        assert re.search(rf"#LogicalArchitecture\s+part def {kind}\b", definitions)


def test_nested_logical_integration_distinguishes_grouping_from_allocation_slots() -> None:
    b = cut_method_builder("nested-logical")
    grouping = b.package("Grouping", source=SHARED_ASSETS_PREFIX + "adas-ad/group.sysml")
    vehicle = b.package("Assembly", source=SHARED_ASSETS_PREFIX + "vehicle/assembly.sysml")
    system = b.definition("PartDefinition", "System", vehicle)
    group = b.definition("PartDefinition", "Group", grouping)
    component = b.definition("PartDefinition", "Component", grouping)
    b.annotate(component, b.kernel_definition("LogicalArchitecture"))
    slot = b.usage("PartUsage", "component", group, [component], membership="FeatureMembership", isComposite=True)
    nested = b.usage("PartUsage", "group", system, [group], membership="FeatureMembership", isComposite=True)
    peer = b.usage("PartUsage", "peer", system, [component], membership="FeatureMembership", isComposite=True)
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    roots = set(rc.structural_logical_integration_roots(view))
    assert {system["@id"], group["@id"]} <= roots
    slots = set(rc.logical_integration_slots(view))
    assert {slot["@id"], peer["@id"]} <= slots
    assert nested["@id"] not in slots


def test_vehicle_owns_the_central_computer_and_binds_the_network_role() -> None:
    code = strip_comments(VEHICLE_PHYSICAL_FILE.read_text(encoding="utf-8"))
    assert "#PhysicalEERealization part def VehicleEERealization" in code
    assert "private import DE4SDV_ExecutionEnvironments::ComputeNode;" in code
    assert "private import DE4SDV_VehicleNetworkPhysicalEERealization::CentralComputerNetworkEERealization;" in code
    assert "private import DE4SDV_SDVPlatformStack::CentralComputeHardware;" in code
    assert re.search(r"part def VehicleCentralComputer\s*:>\s*ComputeNode,\s*CentralComputerNetworkEERealization,"
                     r"\s*CentralComputeHardware;", code)
    ee = braced_body(code, "part def VehicleEERealization")
    ee_norm = " ".join(ee.split())
    for required in (
        "part centralComputer : VehicleCentralComputer;",
        "part vehicleNetworkEERealization : VehicleNetworkEERealization;",
        "bind vehicleNetworkEERealization.eeCentralComputer = centralComputer;",
    ):
        assert required in ee_norm, required
    assert len(re.findall(r"\bpart\s+\w+\s*:\s*VehicleCentralComputer\b", code)) == 1
    assert "SoftwareToNodeAssignment" not in braced_body(code, "part def VehiclePhysicalSystem")


def test_stack_uses_the_central_hardware_contract_without_owning_a_computer_or_sensors() -> None:
    stack = strip_comments((ARCHITECTURE_DIR / "sdv_platform_stack.sysml").read_text(encoding="utf-8"))
    body = braced_body(stack, "part def SDVPlatformStack")
    assert re.findall(r"\b(?:ref\s+)?part\s+hardware\b[^;{}]*;", " ".join(body.split())) == [
        "ref part hardware : CentralComputeHardware;"
    ]
    assert stack.count("CentralComputeHardware") == 2  # Definition and reference, no second host.
    assert "connect hypervisor.hypervisorPort to hardware.hypervisorPort;" in " ".join(body.split())
    contract = braced_body(stack, "part def CentralComputeHardware")
    assert " ".join(contract.split()) == "port hypervisorPort : HardwareHypervisorPort;"
    sensing = strip_comments(SENSING_FILE.read_text(encoding="utf-8"))
    assert "HardwareLayer" not in stack + sensing
    assert "CentralComputeHardware" not in sensing
    assert "DE4SDV_SDVPlatformStack" not in sensing


def test_platform_owns_node_services_and_exposes_each_role() -> None:
    assert PLATFORM_FILE.is_file(), "missing platform software realization"
    code = strip_comments(PLATFORM_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_PlatformPhysicalSoftwareRealization" in code
    assert "private import DE4SDV_SDVPlatformStack::OSPlatformLayer;" in code
    assert "private import DE4SDV_SDVPlatformStack::MiddlewareLayer;" in code
    assert "private import DE4SDV_SDVPlatformStack::MiddlewareOSInterface;" in code
    assert "private import DE4SDV_ExecutionEnvironments::ExecutionRuntime;" in code
    assert not re.search(r"\b(?:ComputeNode|HardwareLayer|CentralComputeHardware|VehicleTargetExecutionEnvironment|"
                         r"SDVPlatformStack|FeatureBinding)\b", code)
    assert not re.search(r"\bDE4SDV_(?:Vehicle|ADAS|DriverAssistance|HMI|ODD)\w*", code)
    assert re.search(r"part def EmbeddedExecutionRuntime\s*:>\s*ExecutionRuntime\b", code)
    body = braced_body(code, "#PhysicalSoftwareRealization part def PlatformSoftwareRealization")
    expected = {"centralOS": "OSPlatformLayer", "actuationZoneRuntime": "EmbeddedExecutionRuntime",
                "nonActuationZoneRuntime": "EmbeddedExecutionRuntime", "actuationRuntime": "EmbeddedExecutionRuntime"}
    expected.update({
        "centralMiddleware": "MiddlewareLayer",
        "centralNetworkAccess": "EthernetAndCanAccess",
        "actuationZoneNetworkAccess": "EthernetAndCanAccess",
        "nonActuationZoneNetworkAccess": "EthernetAccess",
        "actuationNetworkAccess": "CanAccess",
        "centralClock": "NodeClock",
        "actuationZoneClock": "NodeClock",
        "nonActuationZoneClock": "NodeClock",
        "actuationClock": "NodeClock",
        "actuationAbsenceTimer": "MonotonicTimer",
        "actuatorOutputAccess": "ActuatorDeviceAccess",
    })
    assert sorted(re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)\s*;", body)) == sorted(expected.items())
    assert len(re.findall(r"\bpart\b", body)) == len(expected)
    assert not re.search(r"\b(?:ref|variation|variant)\b", body)
    assert ("interface centralMiddlewareOS : MiddlewareOSInterface "
            "connect centralMiddleware.osPort to centralOS.middlewarePort;") in " ".join(body.split())
    assert "EclipseSCORE" not in code
    assert "part platformSoftware : PlatformSoftwareRealization;" in code
    view = braced_body(code, "view platformSoftwareStructureView")
    assert "frame platformSoftwareStructureConcern;" in view
    assert "PhysicalStructureDefinitionViewpoint" in view
    assert "expose platformSoftware;" in view
    assert sorted(re.findall(r"expose platformSoftware::(\w+);", view)) == sorted(expected)


def test_network_and_actuation_reference_the_same_vehicle_platform_roles() -> None:
    path = SHARED_ASSETS / "ee-vehicle-network/ee_vehicle_network_physical_software_realization.sysml"
    network = strip_comments(path.read_text(encoding="utf-8"))
    # Share the clock contract only. The network cannot import the platform assembly.
    assert re.findall(r"DE4SDV_PlatformPhysicalSoftwareRealization::(\w+)", network) == ["EESwLocalClockReading"]
    assembly = braced_body(network, "part def VehicleNetworkSoftwareRealization")
    vehicle = strip_comments(VEHICLE_PHYSICAL_FILE.read_text(encoding="utf-8"))
    root = braced_body(vehicle, "part def VehiclePhysicalSystem")
    expected: set[frozenset[str]] = set()
    for stack, definition, role, owner in (
        ("eeCentralSoftware", "CentralComputerNetworkSoftware", "eeSwCentralOS", "centralOS"),
        ("eeCentralSoftware", "CentralComputerNetworkSoftware", "eeSwCentralSCORE", "centralMiddleware"),
        ("eeActuationZoneSoftware", "ActuationZoneNetworkSoftware", "eeSwActZoneRuntime", "actuationZoneRuntime"),
        ("eeNonActuationZoneSoftware", "NonActuationZoneNetworkSoftware", "eeSwNonActuationZoneRuntime", "nonActuationZoneRuntime"),
        ("eeActuationNetworkSoftware", "ActuationECUNetworkSoftware", "eeSwActRuntime", "actuationRuntime"),
    ):
        assert re.search(rf"(?m)^\s*part {stack} : {definition};", assembly)
        role_type = {"centralOS": "OSPlatformLayer", "centralMiddleware": "EclipseSCORE"}.get(owner, "ExecutionRuntime")
        assert f"ref part {role} : {role_type};" in braced_body(network, f"part def {definition}")
        expected.add(frozenset({f"vehicleNetworkSoftwareRealization.{stack}.{role}", f"platformSoftware.{owner}"}))
    assert "ref part eeActuationSoftware : ActuationECUSoftwareRealization;" in assembly
    assert re.search(r"(?m)^\s*part actuationSoftware : ActuationECUSoftwareRealization;", root)
    assert "expose vehiclePhysicalSystem::actuationSoftware;" in vehicle
    application = braced_body(network, "part def ActuationECUSoftwareRealization")
    assert "ref part applicationRuntime : ExecutionRuntime;" in application
    expected.add(frozenset({"vehicleNetworkSoftwareRealization.eeActuationSoftware", "actuationSoftware"}))
    expected.add(frozenset({"actuationSoftware.applicationRuntime", "platformSoftware.actuationRuntime"}))
    for path, clock in (
        ("eeCentralSoftware.eeCentralClockSyncService.eeSwCentralClkLocalOut", "centralClock"),
        ("eeActuationNetworkSoftware.canTimeClient.eeSwActClockReadingOut", "actuationClock"),
    ):
        expected.add(frozenset({f"vehicleNetworkSoftwareRealization.{path}.eeSwLocalClockReading",
                                f"platformSoftware.{clock}.reading"}))
    assert "EEEmbeddedRuntimeLayer" not in network
    raw_binds = re.findall(
        r"\b(?:binding(?:\s*<[^>]+>)?(?:\s+\w+)?\s+)?bind\s+([\w.:]+)\s*=\s*([\w.:]+)\s*[{;]", root
    )
    assert len(raw_binds) == len(expected), raw_binds
    assert {frozenset({lhs, rhs}) for lhs, rhs in raw_binds} == expected


def test_vehicle_time_source_is_a_separate_zonal_candidate_not_a_second_active_master() -> None:
    vehicle = strip_comments(VEHICLE_PHYSICAL_FILE.read_text(encoding="utf-8"))
    profile = braced_body(vehicle, "part zonalTimeCandidate")
    assert "zonalTimeCandidate" not in braced_body(vehicle, "part def VehiclePhysicalSystem")
    assert "ref part clocks references DE4SDV_PlatformPhysicalSoftwareRealization::platformSoftware;" in profile
    assert sorted(re.findall(r"connection \w+ : (\w+)\s+connect clocks\.(\w+) to clocks\.(\w+);", profile)) == [
        ("CanTimeDistribution", "actuationZoneClock", "actuationClock"),
        ("EthernetTimeDistribution", "actuationZoneClock", "centralClock"),
        ("EthernetTimeDistribution", "actuationZoneClock", "nonActuationZoneClock"),
    ]
    assert "to zonalTimeCandidate;" in vehicle


def test_clock_contract_includes_platform_quality_and_monotonic_validity() -> None:
    platform = strip_comments(PLATFORM_FILE.read_text(encoding="utf-8"))
    assert "item reading : EESwLocalClockReading;" in braced_body(platform, "part def NodeClock")
    reading = braced_body(platform, "item def EESwLocalClockReading")
    for field in ("synchronizedTimeS", "errorBoundMs", "sampleMonoS", "validUntilMonoS"):
        assert f"attribute {field} : ScalarValues::Real;" in reading
    for field in ("synchronizedToSource", "expectedDomain", "integrityValid"):
        assert f"attribute {field} : ScalarValues::Boolean;" in reading
    assert "synchronizedToSource and expectedDomain and integrityValid" in " ".join(reading.split())
    assert "errorBoundMs >= 0 and errorBoundMs <= 5" in " ".join(reading.split())


def test_only_the_expected_software_clients_depend_on_each_platform_service() -> None:
    vehicle = strip_comments(VEHICLE_PHYSICAL_FILE.read_text(encoding="utf-8"))
    clients = {
        "centralMiddleware": "eeCentralSoftware::eeNetworkGatewayService",
        "centralNetworkAccess": "eeCentralSoftware::centralNetworkAdapter",
        "actuationZoneNetworkAccess": "eeActuationZoneSoftware::actuationZoneNetworkAdapter",
        "nonActuationZoneNetworkAccess": "eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter",
        "actuationNetworkAccess": "eeActuationNetworkSoftware::actuationNetworkAdapter",
        "centralClock": "eeCentralSoftware::eeCentralClockSyncService",
        "actuationZoneClock": "eeActuationZoneSoftware::ethernetToCanTimeGateway",
        "nonActuationZoneClock": "eeNonActuationZoneSoftware::ethernetTimeClient",
        "actuationClock": "eeActuationNetworkSoftware::canTimeClient",
        "actuationAbsenceTimer": "actuationSoftware::actuationCommandSupervisor",
        "actuatorOutputAccess": "actuationSoftware::actuatorOutputAdapter",
    }
    no_strings = re.sub(r'"(?:[^"\\]|\\.)*"', '""', vehicle)
    rows = re.findall(
        r"\bdependency\s+\w+\s+from\s+vehiclePhysicalSystem::([\w:]+)\s+"
        r"to\s+vehiclePhysicalSystem::platformSoftware::(\w+)\s*;", no_strings,
    )
    total_deps = len(re.findall(r"\bdependency\b(?!\s+def\b)", no_strings))
    assert "from vehicleTimeDeploymentGap to zonalTimeCandidate;" in " ".join(no_strings.split())
    assert len(rows) == len(clients) and total_deps == len(clients) + 1, (len(rows), total_deps)
    for client, role in rows:
        expected = clients.pop(role)
        if not expected.startswith("actuationSoftware::"):
            expected = "vehicleNetworkSoftwareRealization::" + expected
        assert client == expected
    assert not clients


def test_exported_vehicle_integration_binds_network_requirement_subject_to_vehicle_network() -> None:
    """Verify the exported FeatureChainExpression shape for subject vehicleNetwork = vehicle.vehicleNetwork."""
    from de4sdv.semantic.pleml_configuration import _Graph
    from de4sdv.semantic.revision_index import RevisionIndex, reference_ids

    def _check_binding(elements: list[dict[str, Any]], sources: dict[str, str], req_id: str,
                       expected_root: str, expected_part: str) -> None:
        graph = _Graph(elements, sources)
        idx = RevisionIndex(elements)
        members = [m for rel in idx.owned_relationships(req_id, "SubjectMembership") for m in reference_ids(rel.get("memberElement"))]
        assert len(members) == 1, f"expected one explicit local SubjectMembership on {req_id}"
        val = graph.value_expression(members[0])
        assert val is not None, "nested requirement subject lacks a FeatureValue binding"
        expr = val[0]
        assert graph.kind(expr) == "FeatureChainExpression"
        params = graph.members(expr, "ParameterMembership")
        assert len(params) == 1
        root_val = graph.value_expression(params[0])
        assert root_val is not None and graph.referents(root_val[0]) == [expected_root]
        assert graph.referents(expr) == [expected_part]
        targets = graph.subject_targets(req_id)
        assert expected_root in targets and expected_part in targets

    # Build the exact SysIDE Automator export shape for both valid and defective bindings.
    def _build(mode: str):
        b = cut_method_builder()
        vpkg = b.package("DE4SDV_VehicleRequirements", source="textual-notation-of-model/packages/shared-assets/vehicle/vehicle_requirements.sysml")
        lpkg = b.package("DE4SDV_VehicleLogicalArchitecture", source="textual-notation-of-model/packages/shared-assets/vehicle/vehicle_logical_architecture.sysml")
        epkg = b.package("DE4SDV_VehicleNetworkNeedsRequirements", source="textual-notation-of-model/packages/shared-assets/ee-vehicle-network/ee_vehicle_network_needs_requirements.sysml")
        log_sys = b.definition("PartDefinition", "VehicleLogicalSystem", lpkg)
        net_def = b.definition("PartDefinition", "VehicleNetworkLogicalSystem", lpkg)
        net_part = b.usage("PartUsage", "vehicleNetwork", log_sys, [net_def])
        wrong_part = b.usage("PartUsage", "otherSubsystem", log_sys)
        net_req_def = b.definition("RequirementDefinition", "VehicleNetworkRequirements", epkg)
        integ = b.definition("RequirementDefinition", "VehicleIntegrationRequirements", vpkg)
        veh_subj = b.new("ReferenceUsage", name="vehicle", source=b.sources[vpkg["@id"]])
        b.own(integ, veh_subj, kind="SubjectMembership", member_name="vehicle")
        b.typed(veh_subj, log_sys)
        nested = b.usage("RequirementUsage", "vehicleNetworkRequirements", integ, [net_req_def])
        if mode != "omitted":
            nsub = b.new("ReferenceUsage", name="vehicleNetwork", source=b.sources[vpkg["@id"]])
            b.own(nested, nsub, kind="SubjectMembership", member_name="vehicleNetwork")
            chain = b.new("FeatureChainExpression", source=b.sources[vpkg["@id"]])
            b.own(nsub, chain, kind="FeatureValue")
            param = b.new("Feature", source=b.sources[vpkg["@id"]], direction="in")
            b.own(chain, param, kind="ParameterMembership")
            fref = b.new("FeatureReferenceExpression", source=b.sources[vpkg["@id"]])
            b.own(param, fref, kind="FeatureValue")
            b.relationship("Membership", fref, memberElement=ref(veh_subj))
            b.relationship("Membership", chain, memberElement=ref(net_part if mode == "valid" else wrong_part))
        return b, nested["@id"], veh_subj["@id"], net_part["@id"]

    b, nid, vid, pid = _build("valid")
    _check_binding(b.elements, b.sources, nid, vid, pid)
    for defect in ("omitted", "wrong"):
        b_bad, nid_bad, vid_bad, pid_bad = _build(defect)
        try:
            _check_binding(b_bad.elements, b_bad.sources, nid_bad, vid_bad, pid_bad)
        except AssertionError:
            pass
        else:
            raise AssertionError(f"defect {defect!r} was not detected")


def _sensing_code(path: Path) -> str:
    code = re.sub(r'/\*.*?\*/|//[^\n]*|"(?:[^"\\]|\\.)*"', ' ', path.read_text(encoding="utf-8"), flags=re.S)
    return " ".join(re.sub(r"\bdoc\b", "", code).split())


def test_sensing_preserves_common_motion_and_independent_perception_choices() -> None:
    code = _sensing_code(SENSING_FILE)
    assert "VehicleSensingAssembly" not in code
    assert "variation part" not in code  # No disconnected second catalogue of present/absent variants.
    for name, members in {
        "MotionSensorsEERealization": (
            "part imuSensor : IMUSensorBoundary;",
            "part wheelOdometrySensor : WheelOdometrySensorBoundary;",
        ),
        "PerceptionSensorsEERealization": (
            "part lidarSensor : LiDARSensorBoundary[0..1];",
            "part radarSensor : RadarSensorBoundary[0..1];",
            "part cameraSensor : CameraSensorBoundary[0..1];",
        ),
        "PerceptionSoftwareRealization": ("part perceptionPipeline : PerceptionPipelineBoundary;",),
    }.items():
        anchor = "PhysicalSoftwareRealization" if "Software" in name else "PhysicalEERealization"
        declaration = f"#{anchor} part def {name}"
        assert code.count(declaration) == 1
        body = braced_body(code, declaration).strip()
        assert body.endswith(";") and sorted(body[:-1].split("; ")) == sorted(m[:-1] for m in members)
    pipeline = braced_body(code, "part def PerceptionPipelineBoundary")
    assert "port rawSensorIn : ~SensingOutputPort;" in pipeline
    assert "port perceivedObjectsOut : SensingOutputPort;" in pipeline
    for source, target in (
        ("LiDARSensorBoundary", "PointCloud2Message"), ("IMUSensorBoundary", "ImuMessage"),
        ("WheelOdometrySensorBoundary", "VelocityReportMessage"),
        ("PerceptionPipelineBoundary", "PredictedObjectsMessage"), ("PerceptionPipelineBoundary", "PointCloud2Message"),
    ):
        assert code.count(f"from {source} to {target};") == 1


def test_vehicle_owns_sensors_only_in_ee_and_connects_them_to_peer_software() -> None:
    code = _sensing_code(VEHICLE_PHYSICAL_FILE)
    ee = braced_body(code, "#PhysicalEERealization part def VehicleEERealization")
    vehicle = braced_body(code, "part def VehiclePhysicalSystem :> VehicleSystem")
    assert "VehicleSensingAssembly" not in code
    assert "vehicleTransitionalMixedAssetsSplitGap" not in _sensing_code(VEHICLE_SYSTEM_FILE)
    for owner, declaration in (
        (ee, "motionSensors : MotionSensorsEERealization;"),
        (ee, "perceptionSensors : PerceptionSensorsEERealization[0..1];"),
        (vehicle, "perceptionSoftware : PerceptionSoftwareRealization;"),
    ):
        name, role = declaration[:-1].split(" : ")
        kind = role.split("[")[0]
        assert f"private import DE4SDV_VehicleSensingBoundary::{kind};" in code
        assert f"part {declaration}" in [stmt.strip() + ";" for stmt in owner.split(";")]
        assert len(re.findall(rf"\bpart\b[^;{{}}]*:\s*(?:\w+::)*{kind}\b", code)) == 1, name
        assert not any(name in edge for edge in re.findall(r"\ballocation\b[^;]+;", code))
    for group, mult in (("motion", ""), ("perception", "[0..1]")):
        edge = f"connection {group}Access : {group.capitalize()}ObservationAccess{mult} "
        edge += f"connect vehicleEERealization.{group}Sensors to perceptionSoftware.perceptionPipeline;"
        assert vehicle.count(edge) == 1


def test_standalone_aebs_uses_the_same_sensor_types_without_importing_the_vehicle() -> None:
    code = _sensing_code(ROOT / "model-based-product-line-engineering/product-models/aebs_autoware_reference_product.sysml")
    product = braced_body(code, "part def AEBSAutowareReferenceProduct")
    assert "VehicleSensingAssembly" not in code and "VehiclePhysicalSystem" not in code
    assert "part platformStack : AEBSAutowareLinuxLidarCamera;" in product
    for slot, kind in (("motionSensors", "MotionSensorsEERealization"),
                       ("perceptionSensors", "PerceptionSensorsEERealization"),
                       ("perceptionSoftware", "PerceptionSoftwareRealization")):
        assert f"part {slot} : {kind};" in product
        assert f"from {slot} to platformStack;" in product
    assert not re.search(r"\b(?:bind|allocate|redefines)\b|:>>", product)


def test_sensing_boundary_consolidated_under_adas_ad_without_duplication() -> None:
    """vehicle_sensing_boundary.sysml lives under shared-assets/adas-ad/ with no duplicate file or expose."""
    assert SENSING_FILE.is_file()
    assert not (SHARED_ASSETS / "sensing").exists()
    assert not (ARCHITECTURE_DIR / "vehicle_sensing_boundary.sysml").exists()
    assert not (ARCHITECTURE_DIR / "diagrams" / "diagram-sensingBoundaryView.svg").exists()

    code = strip_comments(SENSING_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleSensingBoundary" in code
    view_body = braced_body(code, "view sensingBoundaryView")
    for role in ("MotionSensorsEERealization", "PerceptionSensorsEERealization", "PerceptionSoftwareRealization"):
        assert view_body.count(f"expose {role};") == 1


def test_shared_assets_system1_isolation_and_no_rollout_jargon() -> None:
    """System 1 living shared assets stay isolated from System 2 and contain no rollout stage jargon."""
    verification_dir = SHARED_ASSETS / "verification"
    for sysml_file in sorted(SHARED_ASSETS.rglob("*.sysml")):
        raw = sysml_file.read_text(encoding="utf-8")
        code = strip_comments(raw)
        if not sysml_file.is_relative_to(verification_dir):
            assert "EngineeringExecutionEnvironment" not in code, sysml_file
            assert "shared-assets/verification" not in code, sysml_file
            assert "DE4SDV_VehicleNetworkVerification" not in code, sysml_file
        assert not _ROLLOUT_STAGE_RE.search(raw), f"rollout stage jargon found in {sysml_file}"
        assert "150%" not in raw, f"colloquial '150%' label belongs to product-line supersets, not individual elements: {sysml_file}"

    for svg_file in sorted(SHARED_ASSETS.rglob("*.svg")):
        raw = svg_file.read_text(encoding="utf-8")
        assert not _ROLLOUT_STAGE_RE.search(raw), f"rollout stage jargon found in {svg_file}"
        assert "150%" not in raw, f"colloquial '150%' label found in {svg_file}"


def test_shared_assets_view_folders_and_committed_indexes_are_complete() -> None:
    """VIEWS.md and licensed SVGs match the declared shared-asset views."""
    folders = list_view_folders.view_folders(repository=ROOT)
    assert "textual-notation-of-model/packages/shared-assets/vehicle" in folders
    assert "textual-notation-of-model/packages/shared-assets/adas-ad" in folders
    assert "textual-notation-of-model/packages/shared-assets/platform-software" in folders
    assert "textual-notation-of-model/packages/shared-assets/sensing" not in folders

    for folder, expected_heading, expected_views in (
        (VEHICLE_DIR, "# Vehicle Views", ("vehicleLogicalStructureView", "vehiclePhysicalStructureView")),
        (ADAS_AD_DIR, "# ADAS/AD Views", ("sensingBoundaryView",)),
        (PLATFORM_DIR, "# Platform Software Views", ("platformSoftwareStructureView",)),
    ):
        collected = generate_view_index.collect_views(folder)
        view_names = [spec.name for _path, specs in collected for spec in specs]
        views_md = folder / "VIEWS.md"
        assert views_md.is_file(), views_md
        md_text = views_md.read_text(encoding="utf-8")
        assert md_text.startswith(expected_heading + "\n"), (folder, md_text.splitlines()[:1])
        for expected_view in expected_views:
            assert expected_view in view_names, (folder, expected_view)
            svg = folder / "diagrams" / f"diagram-{expected_view}.svg"
            assert svg.is_file(), svg
            svg_text = svg.read_text(encoding="utf-8")
            assert "«end»" not in svg_text, svg
            assert f"### `{expected_view}`" in md_text
            assert f"![{expected_view}](diagrams/diagram-{expected_view}.svg)" in md_text

    arch_views_md = (ARCHITECTURE_DIR / "VIEWS.md").read_text(encoding="utf-8")
    assert "sensingBoundaryView" not in arch_views_md
    assert "vehicle_sensing_boundary.sysml" not in arch_views_md


def _build_vehicle_root_model_view(*, leak_system2_import: bool = False) -> ModelView:
    """Model the vehicle's System 1 imports and keep a separate System 2 population."""
    b = cut_method_builder("vehicle-root")
    veh_sys_src = SHARED_ASSETS_PREFIX + "vehicle/vehicle_system.sysml"
    veh_log_src = SHARED_ASSETS_PREFIX + "vehicle/vehicle_logical_architecture.sysml"
    veh_phys_src = SHARED_ASSETS_PREFIX + "vehicle/vehicle_physical_architecture.sysml"
    veh_req_src = SHARED_ASSETS_PREFIX + "vehicle/vehicle_requirements.sysml"
    adas_src = SHARED_ASSETS_PREFIX + "adas-ad/vehicle_sensing_boundary.sysml"
    verif_src = SHARED_ASSETS_PREFIX + "verification/synthetic_verification.sysml"
    platform_src = SHARED_ASSETS_PREFIX + "platform-software/platform_physical_software_realization.sysml"

    # SAF_Viewpoints roots + concrete Conceptual/Physical concern & viewpoint definitions.
    saf_pkg = b.package("SAF_Viewpoints", source=SAF_CATALOGUE)
    saf_roots: dict[tuple[str, str], dict[str, Any]] = {}
    for domain in SAF_DOMAINS:
        for keyword, kind in (("concern", "ConcernDefinition"), ("viewpoint", "ViewpointDefinition")):
            saf_roots[(domain, keyword)] = b.definition(kind, f"{domain}Domain{keyword.capitalize()}", saf_pkg)
    conceptual_concern_def = b.definition(
        "ConcernDefinition", "ConceptualStructureConcern", saf_pkg, [saf_roots[("Conceptual", "concern")]]
    )
    conceptual_vp_def = b.definition(
        "ViewpointDefinition", "SystemStructureDefinitionViewpoint", saf_pkg, [saf_roots[("Conceptual", "viewpoint")]]
    )
    physical_concern_def = b.definition(
        "ConcernDefinition", "PhysicalStructureConcern", saf_pkg, [saf_roots[("Physical", "concern")]]
    )
    physical_vp_def = b.definition(
        "ViewpointDefinition", "PhysicalStructureDefinitionViewpoint", saf_pkg, [saf_roots[("Physical", "viewpoint")]]
    )

    # Stakeholders + pinned architecture definitions (System 1 & System 2 execution environments).
    stk_pkg = b.package(
        "DE4SDV_Stakeholders",
        source="textual-notation-of-model/packages/methods/de4sdv/de4sdv_stakeholders.sysml",
    )
    se_def = b.definition("PartDefinition", "SystemsEngineer", stk_pkg, [b.kernel_definition("Stakeholder")])
    rev_def = b.definition("PartDefinition", "OpenSourceReviewer", stk_pkg, [b.kernel_definition("Stakeholder")])

    exec_pkg = b.package("DE4SDV_ExecutionEnvironments", source=EXECUTION_ENVIRONMENTS_SOURCE)
    b.definition("PartDefinition", "EngineeringExecutionEnvironment", exec_pkg)
    compute = b.definition("PartDefinition", "ComputeNode", exec_pkg)
    runtime = b.definition("PartDefinition", "ExecutionRuntime", exec_pkg)
    os_def = b.definition("PartDefinition", "OperatingSystem", exec_pkg)
    env_def = b.definition("PartDefinition", "ExecutionEnvironment", exec_pkg)

    platform_pkg = b.package("DE4SDV_PlatformPhysicalSoftwareRealization", source=platform_src)
    platform_def = b.definition("PartDefinition", "PlatformSoftwareRealization", platform_pkg)
    b.annotate(platform_def, b.kernel_definition("PhysicalSoftwareRealization"))
    b.relationship("MembershipImport", platform_pkg, importedMembership=dict(runtime["owningRelationship"]))
    os_layer = b.definition("PartDefinition", "OSPlatformLayer", platform_pkg)
    emb_rt = b.definition("PartDefinition", "EmbeddedExecutionRuntime", platform_pkg, [runtime])
    node_clock_def = b.definition("PartDefinition", "NodeClock", platform_pkg)
    central_os = b.usage("PartUsage", "centralOS", platform_def, [os_layer], membership="FeatureMembership", isComposite=True)
    b.usage("PartUsage", "actuationZoneRuntime", platform_def, [emb_rt], membership="FeatureMembership", isComposite=True)
    central_clock = b.usage("PartUsage", "centralClock", platform_def, [node_clock_def], membership="FeatureMembership", isComposite=True)
    platform_usage = b.usage("PartUsage", "platformSoftware", platform_pkg, [platform_def])
    platform_concern = b.usage("ConcernUsage", "platformSoftwareStructureConcern", platform_pkg, [physical_concern_def])
    b.subject(platform_concern, platform_def)
    b.stakeholder(platform_concern, "systemsEngineer", se_def)
    b.stakeholder(platform_concern, "reviewer", rev_def)
    platform_view = b.usage("ViewUsage", "platformSoftwareStructureView", platform_pkg)
    platform_vp = b.usage(
        "ViewpointUsage",
        "selectedPhysicalStructureViewpoint",
        platform_view,
        [physical_vp_def],
        membership="FeatureMembership",
    )
    b.frame(platform_vp, platform_concern)
    b.relationship("MembershipExpose", platform_view, importedMembership=dict(platform_usage["owningRelationship"]))

    # Isolated System 2 populations (verification domain + engineering feature model) so isolation checks are non-vacuous.
    verif_pkg = b.package("DE4SDV_SyntheticVerification", source=verif_src)
    verif_bench = b.definition("PartDefinition", "SyntheticVerificationBench", verif_pkg)
    sys2_fm_pkg = b.package("DE4SDV_EngineeringExecutionEnvironmentsFeatureModel", source=SYSTEM2_FEATURE_MODEL)
    b.definition("PartDefinition", "EngineeringExecutionEnvironmentFeatureTree", sys2_fm_pkg)

    # Living domain 1: adas-ad (vehicle sensing boundary)
    adas_pkg = b.package("DE4SDV_VehicleSensingBoundary", source=adas_src)
    motion_def = b.definition("PartDefinition", "MotionSensorsEERealization", adas_pkg)
    sensors_def = b.definition("PartDefinition", "PerceptionSensorsEERealization", adas_pkg)
    software_def = b.definition("PartDefinition", "PerceptionSoftwareRealization", adas_pkg)
    for group in (motion_def, sensors_def):
        b.annotate(group, b.kernel_definition("PhysicalEERealization"))
    b.annotate(software_def, b.kernel_definition("PhysicalSoftwareRealization"))
    sens_concern = b.usage("ConcernUsage", "sensingBoundaryStructureConcern", adas_pkg, [physical_concern_def])
    b.subject(sens_concern, sensors_def)
    b.stakeholder(sens_concern, "systemsEngineer", se_def)
    b.stakeholder(sens_concern, "reviewer", rev_def)
    sens_view = b.usage("ViewUsage", "sensingBoundaryView", adas_pkg)
    sens_vp = b.usage(
        "ViewpointUsage",
        "selectedPhysicalStructureViewpoint",
        sens_view,
        [physical_vp_def],
        membership="FeatureMembership",
    )
    b.frame(sens_vp, sens_concern)
    for root in (motion_def, sensors_def, software_def):
        b.relationship("MembershipExpose", sens_view, importedMembership=dict(root["owningRelationship"]))

    # Living domain 2: vehicle (4 layer-split packages: system, logical, physical, requirements)
    veh_pkg = b.package("DE4SDV_VehicleSystem", source=veh_sys_src)
    veh_sys_def = b.definition("PartDefinition", "VehicleSystem", veh_pkg)
    b.usage("PartUsage", "vehicleSystem", veh_pkg, [veh_sys_def])

    b.usage("ItemUsage", "vehicleLogicalPhysicalSeparationAssumption", veh_pkg, [b.kernel_definition("Assumption")])
    enum_def = b.kernel_definition("LifecycleDisposition")
    disp_literals = b.enumeration("LifecycleDisposition", ("accepted", "deferred", "invalidated"))
    gap_def = b.kernel_definition("Gap")
    try:
        gap_disp = b.feature_of(gap_def, "disposition")
    except KeyError:
        gap_disp = b.usage("AttributeUsage", "disposition", gap_def, [enum_def], membership="FeatureMembership")
    for gap_name in (
        "vehicleLogicalDomainsConsolidationGap",
        "vehiclePlatformStackConsolidationGap",
        "vehicleSensingIntegrationGap",
    ):
        gap_usage = b.usage("ItemUsage", gap_name, veh_pkg, [gap_def])
        b.attribute(gap_usage, "disposition", disp_literals["deferred"], redefines=gap_disp)

    veh_log_pkg = b.package("DE4SDV_VehicleLogicalArchitecture", source=veh_log_src)
    b.relationship("MembershipImport", veh_log_pkg, importedMembership=dict(veh_sys_def["owningRelationship"]))
    logical_def = b.definition("PartDefinition", "VehicleLogicalSystem", veh_log_pkg, specializes=[veh_sys_def])
    b.usage("PartUsage", "vehicleLogicalSystem", veh_log_pkg, [logical_def])

    logical_concern = b.usage("ConcernUsage", "vehicleLogicalStructureConcern", veh_log_pkg, [conceptual_concern_def])
    b.subject(logical_concern, logical_def)
    b.stakeholder(logical_concern, "systemsEngineer", se_def)
    b.stakeholder(logical_concern, "reviewer", rev_def)
    logical_view = b.usage("ViewUsage", "vehicleLogicalStructureView", veh_log_pkg)
    logical_vp = b.usage(
        "ViewpointUsage",
        "selectedLogicalStructureViewpoint",
        logical_view,
        [conceptual_vp_def],
        membership="FeatureMembership",
    )
    b.frame(logical_vp, logical_concern)
    b.relationship("MembershipExpose", logical_view, importedMembership=dict(logical_def["owningRelationship"]))

    veh_phys_pkg = b.package("DE4SDV_VehiclePhysicalArchitecture", source=veh_phys_src)
    for imported in (veh_sys_def, platform_def, motion_def, sensors_def, software_def):
        b.relationship("MembershipImport", veh_phys_pkg, importedMembership=dict(imported["owningRelationship"]))
    if leak_system2_import:
        b.relationship("MembershipImport", veh_phys_pkg, importedMembership=dict(verif_bench["owningRelationship"]))
    physical_def = b.definition("PartDefinition", "VehiclePhysicalSystem", veh_phys_pkg, specializes=[veh_sys_def])
    ee_def = b.definition("PartDefinition", "VehicleEERealization", veh_phys_pkg)
    b.annotate(ee_def, b.kernel_definition("PhysicalEERealization"))
    veh_central_def = b.definition("PartDefinition", "VehicleCentralComputer", veh_phys_pkg, [compute])
    central = b.usage("PartUsage", "centralComputer", ee_def, [veh_central_def], membership="FeatureMembership", isComposite=True)
    b.usage("PartUsage", "vehicleEERealization", physical_def, [ee_def])
    b.allocation("assignCentralOSToCentralComputer", veh_phys_pkg, central_os, central,
                 typed_by=b.kernel_definition("SoftwareToNodeAssignment"))
    b.allocation("assignCentralClockToCentralComputer", veh_phys_pkg, central_clock, central,
                 typed_by=b.kernel_definition("SoftwareToNodeAssignment"))
    b.usage("PartUsage", "platformSoftware", physical_def, [platform_def])
    b.usage("PartUsage", "perceptionSoftware", physical_def, [software_def], membership="FeatureMembership", isComposite=True)
    pipeline = b.usage("PartUsage", "perceptionPipeline", software_def, membership="FeatureMembership", isComposite=True)
    for group, root, leaf in (("motion", motion_def, "imuSensor"), ("perception", sensors_def, "cameraSensor")):
        slot = b.usage("PartUsage", group + "Sensors", ee_def, [root], membership="FeatureMembership", isComposite=True)
        b.usage("PartUsage", leaf, root, membership="FeatureMembership", isComposite=True)
        access = b.definition("ConnectionDefinition", group.capitalize() + "ObservationAccess", adas_pkg)
        b.connection(group + "Access", physical_def, access, [("sensors", slot), ("pipeline", pipeline)])
    physical_usage = b.usage("PartUsage", "vehiclePhysicalSystem", veh_phys_pkg, [physical_def])

    physical_concern = b.usage("ConcernUsage", "vehiclePhysicalStructureConcern", veh_phys_pkg, [physical_concern_def])
    b.subject(physical_concern, physical_def)
    b.stakeholder(physical_concern, "systemsEngineer", se_def)
    b.stakeholder(physical_concern, "reviewer", rev_def)
    physical_view = b.usage("ViewUsage", "vehiclePhysicalStructureView", veh_phys_pkg)
    physical_vp = b.usage(
        "ViewpointUsage",
        "selectedPhysicalStructureViewpoint",
        physical_view,
        [physical_vp_def],
        membership="FeatureMembership",
    )
    b.frame(physical_vp, physical_concern)
    b.relationship("MembershipExpose", physical_view, importedMembership=dict(physical_usage["owningRelationship"]))

    req_pkg = b.package("DE4SDV_VehicleRequirements", source=veh_req_src)
    b.relationship("MembershipImport", req_pkg, importedMembership=dict(veh_sys_def["owningRelationship"]))
    req_root = b.definition("RequirementDefinition", "VehicleRequirements", req_pkg)
    b.subject(req_root, veh_sys_def)

    return ModelView(b.elements, _traversal(b), sources=b.sources, library_bindings={
        rc.COMPUTE_NODE: compute["@id"],
        rc.EXECUTION_RUNTIME: runtime["@id"],
        rc.OPERATING_SYSTEM: os_def["@id"],
        rc.EXECUTION_ENVIRONMENT: env_def["@id"],
    })


def test_living_domains_vehicle_and_adas_ad_evaluate_ready_and_isolated() -> None:
    """The vehicle and sensing roots remain isolated from System 2 with the new platform import."""
    view = _build_vehicle_root_model_view()
    domains = {d.domain_id: d for d in discover_domains(view)}
    assert sorted(domains) == ["adas-ad", "platform-software", "vehicle", "verification"]
    assert domains["adas-ad"].system_layer == SYSTEM1_LAYER
    assert domains["platform-software"].system_layer == SYSTEM1_LAYER
    assert domains["vehicle"].system_layer == SYSTEM1_LAYER
    assert domains["verification"].system_layer == SYSTEM2_LAYER

    veh_status = evaluate_domain(view, "vehicle", revision=REVISION).status()
    assert veh_status["readiness"] == "READY", veh_status
    assert veh_status["conformance_verdict"] == "PASS"
    assert veh_status["counts"]["blocking"] == 0
    assert veh_status["counts"]["method_side_blockers"] == 0
    # This fixture has no SAF library pins or external evidence source.
    notes = evaluate_domain(view, "vehicle", revision=REVISION).gaps()["advisory"]
    assert {note["gate"] for note in notes} == {"livingConcernAnsweredInDomain"}
    assert veh_status["counts"]["advisory"] == veh_status["counts"]["advisory_indeterminate"] == 1
    assert veh_status["counts"]["assumptions"] == 1
    assert veh_status["counts"]["open_gaps"] == 3
    assert set(veh_status["domain"]["active_phases"]) == {
        "phase1_concernFraming",
        "phase7_logicalArchitecture",
        "phase8_physicalRealization",
        "phase11_baseline",
    }
    veh_p8 = next(ph for ph in veh_status["phases"] if ph["phase"] == "phase8_physicalRealization")
    assert {
        gate: veh_p8["gates"][gate] for gate in (
            "physicalDisciplinePurity",
            "computeNodeDeclaredInEERealization",
            "computeNodeDeclaredOnce",
            "computeNodeHasSoftwareAssignment",
            "softwareToNodeAssignmentValid",
        )
    } == {
        "physicalDisciplinePurity": "PASS",
        "computeNodeDeclaredInEERealization": "PASS",
        "computeNodeDeclaredOnce": "PASS",
        "computeNodeHasSoftwareAssignment": "PASS",
        "softwareToNodeAssignmentValid": "PASS",
    }

    platform_status = evaluate_domain(view, "platform-software", revision=REVISION).status()
    assert platform_status["readiness"] == "READY", platform_status
    assert platform_status["conformance_verdict"] == "PASS"
    assert platform_status["counts"]["blocking"] == 0
    assert platform_status["counts"]["method_side_blockers"] == 0
    platform_notes = evaluate_domain(view, "platform-software", revision=REVISION).gaps()["advisory"]
    assert {note["gate"] for note in platform_notes} == {"livingConcernAnsweredInDomain"}
    assert platform_status["counts"]["advisory"] == platform_status["counts"]["advisory_indeterminate"] == 1
    assert set(platform_status["domain"]["active_phases"]) == {
        "phase1_concernFraming",
        "phase8_physicalRealization",
        "phase11_baseline",
    }
    plat_p8 = next(ph for ph in platform_status["phases"] if ph["phase"] == "phase8_physicalRealization")
    assert {
        gate: plat_p8["gates"][gate] for gate in ("physicalDisciplinePurity", "physicalPartEarnsItsPlace")
    } == {
        "physicalDisciplinePurity": "PASS",
        "physicalPartEarnsItsPlace": "PASS",
    }

    adas_status = evaluate_domain(view, "adas-ad", revision=REVISION).status()
    assert adas_status["readiness"] == "READY"
    assert adas_status["conformance_verdict"] == "PASS"
    assert adas_status["counts"]["blocking"] == 0
    assert adas_status["counts"]["method_side_blockers"] == 0
    # This fixture has no SAF library pins or external evidence source.
    notes = evaluate_domain(view, "adas-ad", revision=REVISION).gaps()["advisory"]
    assert {note["gate"] for note in notes} == {"livingConcernAnsweredInDomain"}
    assert adas_status["counts"]["advisory"] == adas_status["counts"]["advisory_indeterminate"] == 1
    assert set(adas_status["domain"]["active_phases"]) == {
        "phase1_concernFraming", "phase8_physicalRealization", "phase11_baseline",
    }
    adas_p8 = next(ph for ph in adas_status["phases"] if ph["phase"] == "phase8_physicalRealization")
    assert adas_p8["gates"]["physicalDisciplinePurity"] == "PASS"
    assert adas_p8["gates"]["physicalPartEarnsItsPlace"] == "PASS"

    iso = check_system2_isolation(view)
    assert iso.status == "satisfied", iso.diagnostics


def test_system2_isolation_rejects_vehicle_domain_importing_verification() -> None:
    """Negative control: importing a System 2 verification element into vehicle/ violates isolation."""
    leaked_view = _build_vehicle_root_model_view(leak_system2_import=True)
    iso = check_system2_isolation(leaked_view)
    assert iso.status == "violated"
    assert any("vehicle" in diag and "verification" in diag for diag in iso.diagnostics)

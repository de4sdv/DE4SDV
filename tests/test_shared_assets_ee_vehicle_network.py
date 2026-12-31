"""Consolidated E/E vehicle-network living shared-asset and verification tests (ADR 0029, ADR 0030)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pytest

from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic.increment_scope import ModelView
from de4sdv.semantic.living_evaluation import check_system2_isolation, evaluate_domain
from de4sdv.semantic.living_scope import (
    EXECUTION_ENVIRONMENTS_SOURCE,
    SHARED_ASSETS_PREFIX,
    SYSTEM1_LAYER,
    SYSTEM2_FEATURE_MODEL,
    SYSTEM2_LAYER,
    SYSTEM_CONTEXT_SOURCE,
    discover_domains,
)
from de4sdv.semantic.relation_checks import COMPUTE_NODE, SAF_CATALOGUE, SAF_DOMAINS
from increment_model_fixtures import cut_method_builder, ref
from scripts import generate_ee_timed_bench_artifacts as ee_projector
from scripts import generate_view_index, list_view_folders
from sysml_shapes import MODEL_ROOT, braced_body, strip_comments
from test_revision_index import _traversal

ROOT = Path(__file__).resolve().parents[1]
SHARED_ASSETS = MODEL_ROOT / "packages" / "shared-assets"
EE_DIR = SHARED_ASSETS / "ee-vehicle-network"
VERIF_DIR = SHARED_ASSETS / "verification"
LEGACY_EE_DIR = MODEL_ROOT / "packages" / "features" / "ee"

SYSTEM_FILE = EE_DIR / "ee_vehicle_network_system.sysml"
OP_CONTEXT_FILE = EE_DIR / "ee_vehicle_network_operational_context.sysml"
NEEDS_REQ_FILE = EE_DIR / "ee_vehicle_network_needs_requirements.sysml"
FUNC_FILE = EE_DIR / "ee_vehicle_network_functional_architecture.sysml"
LOGICAL_FILE = EE_DIR / "ee_vehicle_network_logical_architecture.sysml"
PHYS_EE_FILE = EE_DIR / "ee_vehicle_network_physical_ee_realization.sysml"
PHYS_SW_FILE = EE_DIR / "ee_vehicle_network_physical_software_realization.sysml"
VERIF_FILE = VERIF_DIR / "ee_verification.sysml"

ALL_EE_SYSTEM1_FILES = (
    SYSTEM_FILE,
    OP_CONTEXT_FILE,
    NEEDS_REQ_FILE,
    FUNC_FILE,
    LOGICAL_FILE,
    PHYS_EE_FILE,
    PHYS_SW_FILE,
)
REVISION = me.RevisionIdentity("b" * 40, "project-ee-network", "commit-ee-network", "full-model")


def test_legacy_features_ee_retired_and_living_files_present() -> None:
    """packages/features/ee/ and the superseded INC-EE-001 projector are retired; living files exist."""
    assert not LEGACY_EE_DIR.exists()
    assert not (ROOT / "scripts" / "generate_ee_bench_artifacts.py").exists()
    for path in (*ALL_EE_SYSTEM1_FILES, EE_DIR / "upstream.md", VERIF_FILE):
        assert path.is_file(), path


def test_system1_ee_files_clean_of_clone_prefixes_charters_invalidated_gaps_and_sys2_leaks() -> None:
    """Living System 1 E/E files drop EETimed clone prefixes, Phase 0/9/11 shells, and System 2 imports."""
    for path in ALL_EE_SYSTEM1_FILES:
        raw = path.read_text(encoding="utf-8")
        code = strip_comments(raw)
        assert "EETimed" not in code, path
        assert "eeTimed" not in code, path
        assert "EENetworkTiming" not in code, path
        assert "eeNetworkTiming" not in code, path
        assert "EngineeringIncrement" not in code, path
        assert "IncrementCharter" not in code, path
        assert "IncrementBaselineDecision" not in code, path
        assert "OutOfScopeItem" not in code, path
        assert "LifecycleDisposition::invalidated" not in code, path
        assert "DE4SDV_SDVProductLineFeatureModel" not in code, path
        assert "DE4SDV_VehicleNetworkVerification" not in code, path
        assert "System2EngineeringAndAssuranceSystem" not in code, path
        assert "EngineeringExecutionEnvironment" not in code, path
        assert "baseline/pre-mbple-consolidation-2026-12" in raw, path


def test_score_ingress_applicability_remains_open_until_the_product_projection() -> None:
    body = strip_comments(SYSTEM_FILE.read_text(encoding="utf-8"))
    assert "item gapEECommandSourceApplicability : IncrementGap" in body
    text = NEEDS_REQ_FILE.read_text(encoding="utf-8")
    rationale = braced_body(text, "requirement <'REQ-EE-012'>").split("attribute :>> rationale = ", 1)[1].split('";', 1)[0]
    assert "gapEECommandSourceApplicability" in rationale
    assert "binds only REQ-EE-012" not in rationale
    gap = braced_body(body, "item gapEECommandSourceApplicability : IncrementGap")
    assert "disposition = LifecycleDisposition::deferred;" in gap


def test_system_use_case_keeps_the_three_inherited_story_attributes() -> None:
    text = strip_comments(OP_CONTEXT_FILE.read_text(encoding="utf-8"))
    story = braced_body(text, "use case def CarryTimedDrivingCommandUnderLoad :> SYSMODSystemUseCaseBase")
    for key in ("ucMotivation", "ucTrigger", "ucResult"):
        assert re.search(rf'attribute\s+(?:redefines\s+|:>>\s*){key}\s*=\s*"[^"\s]', story)


def test_boundary_and_story_share_the_system_and_its_external_roles() -> None:
    code = strip_comments(OP_CONTEXT_FILE.read_text(encoding="utf-8"))
    for kind, question, target in (
        ("Context", "SystemContextDefinition", "eeVehicleNetworkOperationalContext"),
        ("Story", "OperationalStory", "vehicleNetworkStory"),
    ):
        view = braced_body(code, f"view eeVehicleNetworkOperational{kind}View")
        vp = braced_body(view, f"viewpoint eeVehicleNetwork{kind}Viewpoint : {question}Viewpoint")
        assert f"frame eeVehicleNetwork{kind}Concern;" in vp
        assert f"expose {target};" in view and f"expose {target}::*;" in view

    context = braced_body(code, "part eeVehicleNetworkOperationalContext : SystemContext")
    story = braced_body(code, "use case vehicleNetworkStory : CarryTimedDrivingCommandUnderLoad")
    assert "part vehicleNetwork : VehicleNetworkSystem :>> systemOfInterest;" in context
    roles = re.findall(r"\bpart\s+(\w+)\s*:\s*(\w+)", context)
    assert {name for name, _ in roles} == {
        "vehicleNetwork", "commandSource", "scorePath", "backgroundTrafficSource", "vehicle", "nonActuationDestination"}
    for name, role in roles:
        keyword = "subject" if name == "vehicleNetwork" else "actor"
        assert f"{keyword} {name} : {role} = eeVehicleNetworkOperationalContext::{name};" in story


def test_network_black_box_does_not_describe_the_internal_topology() -> None:
    forbidden = r"four-node|Ethernet|CAN FD|zone controllers?|central computer|actuation ECU"
    for path, declaration in (
        (SYSTEM_FILE, "part def VehicleNetworkSystem"),
        (OP_CONTEXT_FILE, "part def DrivingCommandSource"),
        (OP_CONTEXT_FILE, "part eeVehicleNetworkOperationalContext : SystemContext"),
        (OP_CONTEXT_FILE, "concern eeVehicleNetworkContextConcern : SystemContextConcern"),
    ):
        body = braced_body(path.read_text(encoding="utf-8"), declaration)
        docs = re.findall(r"\bdoc\s*/\*(.*?)\*/", body, re.S)
        assert docs, declaration
        for doc in docs:
            prose = " ".join(doc.replace("*", " ").split())
            assert not re.search(forbidden, prose, re.I), (declaration, prose)


def test_consolidated_living_gaps_needs_requirements_and_cross_domain_verifiers() -> None:
    """All 7 active System 1 gaps, 4 needs, 13 requirements, and 13 System 2 verification cases align 1:1."""
    sys_code = strip_comments(SYSTEM_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleNetworkSystem" in sys_code
    assert "part def VehicleNetworkSystem" in sys_code
    assert "part vehicleNetworkSystem : VehicleNetworkSystem" in sys_code
    for gap in (
        "gapEEZoneRouteInVehicles",
        "gapEESafetyPathArchitecture",
        "gapEEBrakeHandoff",
        "gapEEReferenceAdmissionOpen",
    ):
        assert f"item {gap} : IncrementGap" in sys_code, gap

    fn_code = strip_comments(FUNC_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleNetworkFunctionalArchitecture" in fn_code
    assert "part def VehicleNetworkFunctionalBoundary :> VehicleNetworkSystem" in fn_code
    assert "action def VehicleNetworkFunctionalFlow" in fn_code
    assert "action def VehicleNetworkSystemProcess" in fn_code

    log_code = strip_comments(LOGICAL_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleNetworkLogicalArchitecture" in log_code
    assert "#LogicalArchitecture part def VehicleNetworkLogicalSystem :> VehicleNetworkFunctionalBoundary" in log_code
    assert "part vehicleNetworkLogicalSystem : VehicleNetworkLogicalSystem" in log_code
    log_root_body = braced_body(log_code, "part def VehicleNetworkLogicalSystem :> VehicleNetworkFunctionalBoundary")
    for part_name, part_type in (
        ("identityRecorder", "IdentityRecorder"),
        ("clockSynchronizer", "ClockSynchronizer"),
        ("commandCarrier", "CommandCarrier"),
        ("backgroundCarrier", "BackgroundCarrier"),
        ("actuationEnd", "ActuationEnd"),
    ):
        assert f"part {part_name} : {part_type};" in log_root_body
    assert "EE" not in log_root_body

    phys_ee_code = strip_comments(PHYS_EE_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleNetworkPhysicalEERealization" in phys_ee_code
    assert "#PhysicalEERealization part def VehicleNetworkEERealization :> VehicleNetworkSystem" in phys_ee_code
    assert "part vehicleNetworkEERealization : VehicleNetworkEERealization" in phys_ee_code
    assert "item gapEECentralComputerHandover : IncrementGap" in phys_ee_code

    phys_sw_code = strip_comments(PHYS_SW_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleNetworkPhysicalSoftwareRealization" in phys_sw_code
    assert "#PhysicalSoftwareRealization part def VehicleNetworkSoftwareRealization :> VehicleNetworkSystem" in phys_sw_code
    assert "part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization" in phys_sw_code
    assert "item gapEESwRuntimeNotSelected : IncrementGap" in phys_sw_code

    req_code = strip_comments(NEEDS_REQ_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleNetworkNeedsRequirements" in req_code
    need_ids = re.findall(r"requirement\s+<'(NEED-EE-\d+)'>", req_code)
    req_ids = re.findall(r"requirement\s+<'(REQ-EE-\d+)'>", req_code)
    assert need_ids == [f"NEED-EE-{i:03d}" for i in range(4, 8)]
    assert req_ids == [f"REQ-EE-{i:03d}" for i in range(11, 24)]
    assert "requirement def VehicleNetworkRequirements" in req_code
    req_container_body = braced_body(req_code, "requirement def VehicleNetworkRequirements")
    assert "subject vehicleNetwork : VehicleNetworkSystem;" in req_container_body
    expected_req_names = re.findall(r"requirement\s+<'REQ-EE-\d+'>\s+([A-Za-z_][A-Za-z0-9_]*)\s*:", req_code)
    assert len(expected_req_names) == 13
    for req_name in expected_req_names:
        bounds = "[0..1]" if req_name == "reqTakeCommandsOnlyFromSCOREPath" else ""
        assert req_container_body.count(f"require {req_name}{bounds};") == 1, req_name

    verif_code = strip_comments(VERIF_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleNetworkVerification" in verif_code
    vc_ids = re.findall(r"verification\s+<'(VC-EE-\d+)'>", verif_code)
    assert vc_ids == [f"VC-EE-{i:03d}" for i in range(11, 24)]
    assert "part eeVerificationEnvironment : System2EngineeringAndAssuranceSystem" in verif_code
    assert "item gapEEHostJitterAndPreemptRt : IncrementGap" in verif_code
    assert "item gapEEVerificationEnvironmentOpen : IncrementGap" in verif_code
    assert "private import DE4SDV_EEVehicleNetworkVariabilityConfiguration" not in verif_code
    assert "private import DE4SDV_EENetworkTimingVariabilityConfiguration" not in verif_code
    # Historical BL-EE-002-P11 evidence string payloads keep their verbatim eb23f669 package names.
    assert "DE4SDV_EENetworkTimingVariabilityConfiguration (EE-CONFIG-002)" in verif_code


def test_ee_and_verification_view_folders_indexes_and_svgs_are_complete() -> None:
    """list_view_folders discovers ee-vehicle-network and verification; VIEWS.md and SVGs match declared views."""
    folders = list_view_folders.view_folders(repository=ROOT)
    assert "textual-notation-of-model/packages/shared-assets/ee-vehicle-network" in folders
    assert "textual-notation-of-model/packages/shared-assets/verification" in folders
    assert "textual-notation-of-model/packages/features/ee" not in folders

    for folder, expected_heading, expected_count in (
        (EE_DIR, "# E/E Vehicle Network Views", 19),
        # E/E (2), platform (1), AEBS scenarios (7), host (1), deployment (8), visualization (16),
        # AEBS assurance (4), input review (2), driving assurance (2), ODD (2), HMI (1).
        (VERIF_DIR, "# Verification Views", 46),
    ):
        collected = generate_view_index.collect_views(folder)
        specs = [spec for _path, view_specs in collected for spec in view_specs]
        names = [spec.name for spec in specs]
        assert len(names) == len(set(names)) == expected_count, (folder, names)
        if folder == VERIF_DIR:
            by_source = {path.name: {spec.name for spec in views} for path, views in collected}
            assert by_source["aebs_input_review_operational_context.sysml"] == {
                "inputReviewContextView", "inputReviewStoryView",
            }
            assert by_source["odd_monitoring_verification_evidence.sysml"] == {
                "oddMonitoringAssuranceView", "oddMonitoringVerificationCasesView",
            }
            assert by_source["hmi_verification.sysml"] == {"hmiDisplayAssuranceView"}
        views_md = folder / "VIEWS.md"
        assert views_md.is_file(), views_md
        md_text = views_md.read_text(encoding="utf-8")
        assert md_text.startswith(expected_heading + "\n"), (folder, md_text.splitlines()[:1])
        for spec in specs:
            fname = generate_view_index.artifact_filename(spec.name, spec.view_type)
            svg = folder / "diagrams" / fname
            heading = f"### `{spec.name}`"
            assert heading in md_text
            if spec.name in generate_view_index.DIAGRAM_PUBLICATION_GAPS:
                section = md_text.split(heading, 1)[1].split("\n##", 1)[0]
                assert generate_view_index.DIAGRAM_PUBLICATION_GAPS[spec.name] in section
                assert not svg.exists() and f"![{spec.name}]" not in section
                continue
            assert svg.is_file(), svg
            assert svg.stat().st_size > 0, svg
            assert f"![{spec.name}](diagrams/{fname})" in md_text


@pytest.mark.parametrize("folder", [EE_DIR, VERIF_DIR], ids=["network", "verification"])
def test_structure_and_assurance_views_have_no_loose_connector_ends(folder: Path) -> None:
    # Report every affected drawing without hiding unrelated index or link errors.
    loose_ends = {}
    for _path, views in generate_view_index.collect_views(folder):
        for spec in views:
            name = generate_view_index.artifact_filename(spec.name, spec.view_type)
            svg = folder / "diagrams" / name
            if spec.name in generate_view_index.DIAGRAM_PUBLICATION_GAPS:
                assert not svg.exists(), svg
                continue
            assert svg.is_file(), svg
            count = svg.read_text(encoding="utf-8").count("«end»")
            if count:
                loose_ends[name] = count
    assert not loose_ends, loose_ends


def test_network_references_only_the_central_role_and_owns_the_zonal_nodes() -> None:
    code = strip_comments(PHYS_EE_FILE.read_text(encoding="utf-8"))
    body = braced_body(code, "part def VehicleNetworkEERealization")
    assert "ref part eeCentralComputer : CentralComputerNetworkEERealization;" in body
    assert "DE4SDV_VehiclePhysicalArchitecture" not in code
    assert set(re.findall(r"\bpart def (\w+)\s*:>\s*ComputeNode\b", code)) == {
        "EEActuationZoneController", "EENonActuationZoneController", "EEActuationECU",
    }
    role = braced_body(code, "part def CentralComputerNetworkEERealization")
    assert "part eeNetworkSide : EECentralComputerNetworkSide;" in role
    ports = re.findall(r"\bport (\w+)\s*:", role)
    assert len(set(ports)) == len(ports) == 7
    for port in ports:
        assert f"bind {port} = eeNetworkSide.{port};" in role


def test_network_and_actuation_have_separate_responsibilities() -> None:
    code = strip_comments(PHYS_SW_FILE.read_text(encoding="utf-8"))
    root = braced_body(code, "part def VehicleNetworkSoftwareRealization")
    assert "ref part eeActuationSoftware : ActuationECUSoftwareRealization;" in root
    assert "part eeActuationNetworkSoftware : ActuationECUNetworkSoftware;" in root
    app = braced_body(code, "part def ActuationECUSoftwareRealization")
    transport = braced_body(code, "part def ActuationECUNetworkSoftware")
    assert re.findall(r"(?m)^\s*part (\w+) : (\w+);", app) == [
        ("actuationCommandSupervisor", "ActuationCommandSupervisor"),
        ("actuatorOutputAdapter", "ActuatorOutputAdapter"),
    ]
    assert "part actuationNetworkAdapter : ActuationNetworkAdapter;" in transport
    assert "part canTimeClient : CanTimeSynchronizationClient;" in transport
    assert "ActuationCommandSupervisor" not in transport
    assert "ActuatorOutputAdapter" not in transport
    assert not re.search(r"\bpart def \w*(?:HAL|Firmware|SoftwareStack)\b", code)
    assert not re.search(r"\b\w*OtherZone\w*\b", code)
    for src, dst in (
        ("eeSwActZoneCmdOut", "eeSwActZoneCmdIn"),
        ("eeSwActDirectCmdOut", "eeSwActDirectCmdIn"),
        ("eeSwActLocalClockOut", "eeSwActLocalClockIn"),
    ):
        assert f"connect eeActuationNetworkSoftware.{src} to eeActuationSoftware.{dst};" in root
    for channel in ("Zone", "Direct"):
        assert (f"connect eeActuationSoftware.eeSwAct{channel}IdOut "
                f"to eeActuationNetworkSoftware.eeSwAct{channel}IdIn;") in root


def test_historical_realizations_and_their_tests_link_to_the_executed_revision() -> None:
    guide = (ROOT / "docs/guides/ee-network-timing-increment.md").read_text(encoding="utf-8")
    executed = "https://github.com/de4sdv/DE4SDV/blob/eb23f669672b1368b3714834c5b963a593ba7075/"
    for heading, domain in (("E/E", "ee"), ("Software", "software")):
        section = guide.split(f"## {heading} realization (Phase 8)", 1)[1].split("\n## ", 1)[0]
        stem = f"ee_network_timing_physical_{domain}_realization"
        links = re.findall(r"\]\(([^)]+)\)", section)
        assert executed + f"textual-notation-of-model/packages/features/ee/{stem}.sysml" in links
        assert executed + f"tests/test_{stem}.py" in links
        assert not any("/shared-assets/" in link for link in links)


def test_time_gateway_and_followers_use_their_own_protocols() -> None:
    code = strip_comments(PHYS_SW_FILE.read_text(encoding="utf-8"))
    ports = {
        "EthernetToCanTimeSynchronizationGateway": ["EEEthernetClockSyncIn", "EECanClockSyncOut"],
        "EthernetTimeSynchronizationClient": ["EEEthernetClockSyncIn"],
        "CanTimeSynchronizationClient": ["EECanClockSyncIn", "EECanClockSyncIn", "EESwLocalClockReadingOut"],
    }
    for name, types in ports.items():
        body = braced_body(code, f"part def {name}")
        assert sorted(re.findall(r"\bport \w+ : (\w+);", body)) == sorted(types)
    assert "bind eeSwActLocalClockOut = canTimeClient.eeSwActClockReadingOut;" in code
    assert "bind eeSwActLocalClockIn = actuationCommandSupervisor.eeSwActControlLocalClockIn;" in code


@pytest.mark.parametrize("path", [PHYS_SW_FILE, PHYS_EE_FILE])
def test_physical_models_do_not_export_section_banners_or_increment_summaries(path) -> None:
    raw = path.read_text(encoding="utf-8")
    assert not re.search(r"/\*\s*──|\bcomment\s+eePhase8", raw)


def test_bench_uses_the_composed_network_not_the_standalone_views() -> None:
    code = strip_comments(VERIF_FILE.read_text(encoding="utf-8"))
    assert "private import DE4SDV_VehiclePhysicalArchitecture::vehiclePhysicalSystem;" in code
    bench = braced_body(code, "part def EEVehicleNetworkVerificationBench")
    assert "eeVerifiedNetwork :> vehicleNetworkSystem = vehiclePhysicalSystem.vehicleNetworkSoftwareRealization;" in bench
    topology = braced_body(code, "part eeBenchRuntimeTopology : EEBenchRuntimeTopology")
    deployed = re.findall(r"ref part realized(Node|Link) references ([\w.]+);", topology)
    owner = "vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization."
    assert len(deployed) == 8
    assert all(path.startswith(owner) for _, path in deployed)
    assert ("Node", owner + "eeCentralComputer") in deployed
    assert ("Node", owner + "eeNonActuationZoneController") in deployed
    assert ("Link", owner + "eeNonActuationZoneCANFDBus") in deployed


VEHICLE_PHYSICAL = SHARED_ASSETS / "vehicle" / "vehicle_physical_architecture.sysml"
CENTRAL_DEF = "part def VehicleCentralComputer :> ComputeNode, CentralComputerNetworkEERealization, CentralComputeHardware"
BIND_CENTRAL = "bind vehicleNetworkEERealization.eeCentralComputer = centralComputer;"
TOPOLOGY_USAGE = "part eeBenchRuntimeTopology : EEBenchRuntimeTopology {"


@pytest.mark.parametrize("file, original, replacement, diagnostic", [
    *((VEHICLE_PHYSICAL, BIND_CENTRAL,
       BIND_CENTRAL + f" bind vehicleNetworkEERealization::{member} = spare;", "eeCentralComputer")
      for member in ("eeOtherZoneController", "eeOtherZoneCANFDBus",
                     "eeNonActuationZoneController", "eeNonActuationZoneCANFDBus")),
    (VERIF_FILE, "vehicleNetworkEERealization.eeNonActuationZoneController;",
     "vehicleNetworkEERealization.eeActuationZoneController;", "otherZoneNodeDeployment"),
    (VERIF_FILE, "vehicleNetworkEERealization.eeNonActuationZoneCANFDBus;",
     "vehicleNetworkEERealization.eeActuationZoneCANFDBus;", "otherZoneCanDeployment"),
    (PHYS_EE_FILE, "ref part eeCentralComputer :", "part eeCentralComputer :", "eeCentralComputer"),
    (VEHICLE_PHYSICAL, "part centralComputer :", "ref part centralComputer :", "centralComputer"),
    (VEHICLE_PHYSICAL, "part vehicleEERealization :", "ref part vehicleEERealization :", "vehicleEERealization"),
    (VEHICLE_PHYSICAL, "ComputeNode, CentralComputerNetworkEERealization", "ComputeNode", "VehicleCentralComputer"),
    (VERIF_FILE, "vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer;",
     "vehicleNetworkEERealization.eeCentralComputer;", "centralNodeDeployment"),
    (VERIF_FILE, "vehicleNetworkEERealization.eeCentralComputer;",
     "vehicleNetworkEERealization.eeNonActuationZoneController;", "centralNodeDeployment"),
    *((VEHICLE_PHYSICAL, BIND_CENTRAL, replacement, "eeCentralComputer") for replacement in (
        "", BIND_CENTRAL.replace("= centralComputer", "= spare"), BIND_CENTRAL * 2,
        BIND_CENTRAL + "\n    binding b2 bind vehicleNetworkEERealization.eeCentralComputer = spare;",
        f"part decoy {{ {BIND_CENTRAL} }}", f"// {BIND_CENTRAL}", f'attribute note = "{BIND_CENTRAL}";',
    )),
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {\n    ref part :>> vehicleEERealization : VehicleEERealization;",
     "vehiclePhysicalSystem"),
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {\n    bind vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer = spare;",
     "vehiclePhysicalSystem"),
    (VEHICLE_PHYSICAL, "part vehicleNetworkEERealization : VehicleNetworkEERealization;",
     "part vehicleNetworkEERealization : VehicleNetworkEERealization {\n      part :>> eeCentralComputer : CentralComputerNetworkEERealization;\n    }",
     "vehicleNetworkEERealization"),
    (VEHICLE_PHYSICAL, "part vehicleNetworkEERealization : VehicleNetworkEERealization;",
     "part vehicleNetworkEERealization : VehicleNetworkEERealization {\n      ref part :>> eeCentralComputer = spare;\n    }",
     "vehicleNetworkEERealization"),
    (VEHICLE_PHYSICAL, "part vehicleEERealization : VehicleEERealization;",
     "part vehicleEERealization : VehicleEERealization {\n      bind vehicleNetworkEERealization.eeCentralComputer = spare;\n    }",
     "vehicleEERealization"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     "bind vehicleNetworkEERealization.eeCentralComputer = centralComputer {\n      bind vehicleNetworkEERealization.eeCentralComputer = spare;\n    }",
     "eeCentralComputer"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     BIND_CENTRAL + "\n    bind centralComputer = spare;",
     "eeCentralComputer"),
    (PHYS_EE_FILE, "ref part eeCentralComputer :",
     "part spare : CentralComputerNetworkEERealization; bind eeCentralComputer = spare; ref part eeCentralComputer :",
     "VehicleNetworkEERealization"),
    (VEHICLE_PHYSICAL, "part vehicleEERealization : VehicleEERealization;",
     "part vehicleEERealization : VehicleEERealization; part spare : VehicleCentralComputer; "
     "private binding conflict bind spare = vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer;",
     "VehiclePhysicalSystem"),
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "part spare : VehicleCentralComputer; "
     "bind vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer = spare; "
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {", "DE4SDV_VehiclePhysicalArchitecture"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     BIND_CENTRAL + " part spareNet : VehicleNetworkEERealization; bind vehicleNetworkEERealization = spareNet;",
     "eeCentralComputer"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     BIND_CENTRAL + " part spare : VehicleCentralComputer; bind spare = 'centralComputer';", "eeCentralComputer"),
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "part spare : VehiclePhysicalSystem; bind spare = vehiclePhysicalSystem; "
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {", "DE4SDV_VehiclePhysicalArchitecture"),
    (VEHICLE_PHYSICAL, CENTRAL_DEF + ";",
     CENTRAL_DEF + ";\n  part def VehicleCentralComputer :> ComputeNode;",
     "VehicleCentralComputer"),
    (VEHICLE_PHYSICAL, CENTRAL_DEF + ";",
     CENTRAL_DEF + " {\n    ref part :>> eeNetworkSide : EECentralComputerNetworkSide;\n  }",
     "VehicleCentralComputer"),
    # Nested package or usage blocks and verification-file bindings cannot silently rebind deployed nodes.
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "package Override { part spare : VehicleCentralComputer; "
     "bind vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer = spare; } "
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "DE4SDV_VehiclePhysicalArchitecture"),
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {\n    occurrence rebind { "
     "bind vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer = spare; }",
     "vehiclePhysicalSystem"),
    (VERIF_FILE, "part eeBenchRuntimeTopology : EEBenchRuntimeTopology {",
     "part spare : CentralComputerNetworkEERealization; "
     "bind vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer = spare; "
     "part eeBenchRuntimeTopology : EEBenchRuntimeTopology {",
     "DE4SDV_VehicleNetworkVerification"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     BIND_CENTRAL + "\n    part spareZone : EEActuationZoneController; "
     "bind vehicleNetworkEERealization.eeActuationZoneController = spareZone;",
     "VehicleEERealization"),
    (PHYS_EE_FILE, "ref part eeCentralComputer :",
     "part spareZone : EEActuationZoneController; bind eeActuationZoneController = spareZone; "
     "ref part eeCentralComputer :",
     "VehicleNetworkEERealization"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     "bind OtherDef::centralComputer = vehicleNetworkEERealization.eeCentralComputer;",
     "eeCentralComputer"),
    # ::-separated and mixed ::/. usage paths cannot bypass scope guards (R1).
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     BIND_CENTRAL + "\n    part spare : CentralComputerNetworkEERealization; "
     "bind vehicleNetworkEERealization::eeCentralComputer = spare;",
     "eeCentralComputer"),
    (VEHICLE_PHYSICAL, "part vehicleEERealization : VehicleEERealization;",
     "part vehicleEERealization : VehicleEERealization; part spare : VehicleCentralComputer; "
     "bind vehicleEERealization::centralComputer = spare;",
     "VehiclePhysicalSystem"),
    (VEHICLE_PHYSICAL, "part vehicleEERealization : VehicleEERealization;",
     "part vehicleEERealization : VehicleEERealization; part spare : CentralComputerNetworkEERealization; "
     "bind vehicleEERealization::vehicleNetworkEERealization.eeCentralComputer = spare;",
     "VehiclePhysicalSystem"),
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "part spare : CentralComputerNetworkEERealization; "
     "bind vehiclePhysicalSystem::vehicleEERealization::vehicleNetworkEERealization::eeCentralComputer = spare; "
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "DE4SDV_VehiclePhysicalArchitecture"),
    (VERIF_FILE, "part eeBenchRuntimeTopology : EEBenchRuntimeTopology {",
     "part spare : CentralComputerNetworkEERealization; "
     "bind vehiclePhysicalSystem::vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer = spare; "
     "part eeBenchRuntimeTopology : EEBenchRuntimeTopology {",
     "DE4SDV_VehicleNetworkVerification"),
    # Bindings inside eeBenchRuntimeTopology or node/link deployment blocks fail closed (R2).
    (VERIF_FILE, "ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer;",
     "ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer; "
     "part spare : CentralComputerNetworkEERealization; bind realizedNode = spare;",
     "eeBenchRuntimeTopology"),
    (VERIF_FILE, "part :>> centralNodeDeployment {",
     "part spare : CentralComputerNetworkEERealization; bind centralNodeDeployment.realizedNode = spare; "
     "part :>> centralNodeDeployment {",
     "eeBenchRuntimeTopology"),
    (VERIF_FILE, "ref part realizedLink references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeEthernetBackbone;",
     "ref part realizedLink references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeEthernetBackbone; "
     "bind realizedLink = spare;",
     "eeBenchRuntimeTopology"),
    (VERIF_FILE, "part eeBenchRuntimeTopology : EEBenchRuntimeTopology {",
     "part spare : CentralComputerNetworkEERealization; "
     "bind eeBenchRuntimeTopology.centralNodeDeployment.realizedNode = spare; "
     "part eeBenchRuntimeTopology : EEBenchRuntimeTopology {",
     "DE4SDV_VehicleNetworkVerification"),
    # A binding can replace a whole deployment without naming its realized endpoint.
    *((VERIF_FILE, TOPOLOGY_USAGE, statement + " " + TOPOLOGY_USAGE, "DE4SDV_VehicleNetworkVerification")
      for statement in (
          "part spare : EEBenchNodeDeployment; bind eeBenchRuntimeTopology.centralNodeDeployment = spare;",
          "bind spare = eeBenchRuntimeTopology::otherZoneNodeDeployment;",
          "bind eeBenchRuntimeTopology.ethernetBackboneDeployment = spare;",
          "bind DE4SDV_VehicleNetworkVerification::eeBenchRuntimeTopology::directCanDeployment = spare;",
          "bind eeBenchRuntimeTopology.zoneRouteSpec = spare;",
          "bind eeBenchRuntimeTopology.platformSoftwareConfigRole.repoPath = spare;",
          "bind EEBenchRuntimeTopology::centralNodeDeployment = spare;",
          "bind DE4SDV_VehicleNetworkVerification::EEBenchRuntimeTopology::directCanDeployment = spare;",
          "bind EEBenchLinkDeployment::protocol = spare;",
      )),
    (VERIF_FILE, "part def EEVehicleNetworkVerificationBench {",
     "part def EEVehicleNetworkVerificationBench { bind eeBenchRuntimeTopology.actuationZoneNodeDeployment = spare;",
     "DE4SDV_VehicleNetworkVerification"),
    *((VERIF_FILE, f"part def {definition} {{", f"part def {definition} {{ bind a = b;", definition)
      for definition in ("EEBenchRuntimeTopology", "EEBenchNodeDeployment", "EEBenchLinkDeployment")),
    *((VERIF_FILE, f"part {name} : {kind};", replacement, name)
      for name, kind, replacement in (
          ("centralNodeDeployment", "EEBenchNodeDeployment", "part centralNodeDeployment : SpoofNodeDeployment;"),
          ("directCanDeployment", "EEBenchLinkDeployment", "part directCanDeployment : Other::EEBenchLinkDeployment;"),
          ("otherZoneNodeDeployment", "EEBenchNodeDeployment",
           "part decoy { part otherZoneNodeDeployment : EEBenchNodeDeployment; }"),
          ("otherZoneCanDeployment", "EEBenchLinkDeployment",
           "part otherZoneCanDeployment : EEBenchLinkDeployment; part otherZoneCanDeployment : Spoof;"),
          ("centralNodeDeployment", "EEBenchNodeDeployment",
           "part centralNodeDeployment : EEBenchNodeDeployment { ref part decoy references spare; }"),
          ("centralNodeDeployment", "EEBenchNodeDeployment",
           "part centralNodeDeployment : EEBenchNodeDeployment; part alias :>> centralNodeDeployment : EEBenchNodeDeployment;"),
      )),
    # Redefining realizedNode/realizedLink inside a deployment block must fail closed.
    (VERIF_FILE,
     "ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer;",
     "ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer; "
     "ref part alias :>> realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;",
     "realizedNode"),
    # Qualified, comma-listed, shorthand, and short-named duplicate/redefinition forms must fail closed.
    *((VERIF_FILE, "part centralNodeDeployment : EEBenchNodeDeployment;", replacement, "centralNodeDeployment")
      for replacement in (
          "part centralNodeDeployment : EEBenchNodeDeployment; part alias :>> EEBenchRuntimeTopology::centralNodeDeployment : Spoof;",
          "part centralNodeDeployment : EEBenchNodeDeployment; part alias :>> other, centralNodeDeployment : Spoof;",
          "part centralNodeDeployment : EEBenchNodeDeployment; :>> centralNodeDeployment : Spoof;",
          "part centralNodeDeployment : EEBenchNodeDeployment; ref :>> centralNodeDeployment : Spoof;",
          "part centralNodeDeployment : EEBenchNodeDeployment; part <'alt'> centralNodeDeployment : Spoof;",
          "part centralNodeDeployment : EEBenchNodeDeployment; part <'centralNodeDeployment'> alias : Spoof;",
      )),
    *((VERIF_FILE,
       "ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer;",
       "ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer; " + extra,
       "realizedNode")
      for extra in (
          "ref part alias :>> centralNodeDeployment::realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;",
          ":>> realizedNode = vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;",
          "ref :>> realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;",
          "ref part <'alt'> realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;",
      )),
    *((PHYS_EE_FILE, "part eeActuationZoneController : EEActuationZoneController;", replacement, "eeActuationZoneController")
      for replacement in (
          "part eeActuationZoneController : Other::EEActuationZoneController;",
          "part eeActuationZoneController : EEActuationZoneController; part alias :>> VehicleNetworkEERealization::eeActuationZoneController : WrongType;",
          "part eeActuationZoneController : EEActuationZoneController; :>> eeActuationZoneController : WrongType;",
          "part eeActuationZoneController : EEActuationZoneController; part <'alt'> eeActuationZoneController : WrongType;",
          "part eeActuationZoneController : EEActuationZoneController; part <'eeActuationZoneController'> alias : WrongType;",
      )),
    *((PHYS_EE_FILE, "part <'eeOtherZoneController'> eeNonActuationZoneController : EENonActuationZoneController;",
       replacement, "eeNonActuationZoneController")
      for replacement in (
          "part <'eeOtherZoneController'> eeNonActuationZoneController : Other::EENonActuationZoneController;",
          "part <'eeOtherZoneController'> eeNonActuationZoneController : EENonActuationZoneController; :>> eeNonActuationZoneController : WrongType;",
      )),
    # Duplicate or nested-decoy deployment blocks in eeBenchRuntimeTopology must fail closed.
    *((VERIF_FILE, "part :>> centralNodeDeployment {", extra + " part :>> centralNodeDeployment {", "centralNodeDeployment")
      for extra in (
          "part alias :>> centralNodeDeployment { ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU; }",
          "part redefines centralNodeDeployment { ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU; }",
          "part :>> EEBenchRuntimeTopology::centralNodeDeployment { ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU; }",
      )),
    (VERIF_FILE, "part :>> centralNodeDeployment {",
     "part decoy { part :>> centralNodeDeployment { ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeCentralComputer; } } part :>> otherUnused {",
     "centralNodeDeployment"),
    # Swapping non-otherZone node or link deployments or retyping owned network parts must fail closed.
    (VERIF_FILE,
     "part :>> actuationZoneNodeDeployment {\n      ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationZoneController;",
     "part :>> actuationZoneNodeDeployment {\n      ref part realizedNode references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;",
     "actuationZoneNodeDeployment"),
    (VERIF_FILE,
     "part :>> directCanDeployment {\n      ref part realizedLink references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeDirectCANFDLink;",
     "part :>> directCanDeployment {\n      ref part realizedLink references vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeEthernetBackbone;",
     "directCanDeployment"),
    (PHYS_EE_FILE, "part eeActuationZoneController : EEActuationZoneController;",
     "part eeActuationZoneController : WrongType;", "eeActuationZoneController"),
    (PHYS_EE_FILE, "part eeActuationZoneController : EEActuationZoneController;",
     "part eeActuationZoneController : EEActuationZoneController { ref part decoy references spare; }",
     "eeActuationZoneController"),
    # String literals must not satisfy the physical software part-def presence check.
    (PHYS_SW_FILE, "part def ActuationCommandSupervisor {",
     'part def RenamedSupervisor { attribute note = "part def ActuationCommandSupervisor";',
     "ActuationCommandSupervisor"),
    *((VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
       f"bind {endpoint} = spare; part vehiclePhysicalSystem : VehiclePhysicalSystem {{",
       "DE4SDV_VehiclePhysicalArchitecture") for endpoint in (
           "VehicleEERealization::centralComputer",
           "DE4SDV_VehiclePhysicalArchitecture::VehiclePhysicalSystem::vehicleEERealization",
           "VehicleNetworkEERealization::eeCentralComputer",
       )),
    (PHYS_EE_FILE, "package DE4SDV_VehicleNetworkPhysicalEERealization {",
     "package DE4SDV_VehicleNetworkPhysicalEERealization { bind VehicleNetworkEERealization::eeCentralComputer = spare;",
     "DE4SDV_VehicleNetworkPhysicalEERealization"),
])
def test_projection_requires_a_direct_vehicle_binding(monkeypatch, file, original, replacement, diagnostic) -> None:
    read = Path.read_text
    text = read(file, encoding="utf-8")
    assert text.count(original) == 1

    def misbind(path, *args, **kwargs):
        if path == file:
            return text.replace(original, replacement)
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", misbind)
    with pytest.raises(ee_projector.GenerationError, match=diagnostic):
        ee_projector.build_topology_dict(ROOT)


@pytest.mark.parametrize("file, original, replacement", [
    (VEHICLE_PHYSICAL, CENTRAL_DEF + ";",
     "part def VehicleCentralComputer :> CentralComputerNetworkEERealization, CentralComputeHardware, "
     "DE4SDV_ExecutionEnvironments::ComputeNode { doc /* central */ }"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     "binding bindCentral bind centralComputer = vehicleNetworkEERealization.eeCentralComputer;"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     BIND_CENTRAL + " ref part a; ref part b; binding centralComputerBackup bind a = b;"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     BIND_CENTRAL + " ref part side; bind side = centralComputer.eeNetworkSide;"),
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "part other { ref part centralComputer; ref part spare; bind centralComputer = spare; } "
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {"),
    (VEHICLE_PHYSICAL, "part centralComputer : VehicleCentralComputer;",
     "part centralComputer : VehicleCentralComputer { doc /* owned */ }"),
    # Colliding leaf names on unrelated parts, single-quoted/short-named bindings, and qualified ends stay valid.
    (VEHICLE_PHYSICAL, "part vehicleEERealization : VehicleEERealization;",
     "part vehicleEERealization : VehicleEERealization; "
     "bind sensingAssembly.centralComputer = platformSoftware.centralOS;"),
    (VEHICLE_PHYSICAL, "part vehiclePhysicalSystem : VehiclePhysicalSystem {",
     "part otherVehicle : OtherVehicle; bind otherVehicle.vehicleEERealization = otherEE; "
     "part vehiclePhysicalSystem : VehiclePhysicalSystem {"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     BIND_CENTRAL + " part aux : AuxSubsystem; bind aux.centralComputer = auxHost;"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     "binding 'bindCentral' bind centralComputer = vehicleNetworkEERealization.eeCentralComputer;"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     "binding <'B1'> bindCentral bind centralComputer = vehicleNetworkEERealization.eeCentralComputer;"),
    (VEHICLE_PHYSICAL, BIND_CENTRAL,
     "bind VehicleEERealization::centralComputer = vehicleNetworkEERealization.eeCentralComputer;"),
    (VERIF_FILE, TOPOLOGY_USAGE,
     "bind otherTopology.centralNodeDeployment = aux; "
     "bind Unrelated::eeBenchRuntimeTopology.centralNodeDeployment = aux; " + TOPOLOGY_USAGE),
    (VERIF_FILE, "part centralNodeDeployment : EEBenchNodeDeployment;",
     "part centralNodeDeployment : DE4SDV_VehicleNetworkVerification::EEBenchNodeDeployment;"),
    (PHYS_EE_FILE, "part <'eeOtherZoneController'> eeNonActuationZoneController : EENonActuationZoneController;",
     "public part <'eeOtherZoneController'> eeNonActuationZoneController : DE4SDV_VehicleNetworkPhysicalEERealization::EENonActuationZoneController { doc /* owned */ }"),
    (PHYS_EE_FILE, "part <'eeOtherZoneController'> eeNonActuationZoneController : EENonActuationZoneController;",
     "part <'eeOtherZoneController'> eeNonActuationZoneController : DE4SDV_VehicleNetworkPhysicalEERealization :: EENonActuationZoneController;"),
    (PHYS_EE_FILE, "part eeActuationZoneController : EEActuationZoneController;",
     "public part eeActuationZoneController : DE4SDV_VehicleNetworkPhysicalEERealization::EEActuationZoneController { doc /* owned */ }"),
    (VERIF_FILE, "part :>> centralNodeDeployment {",
     "part redefines DE4SDV_VehicleNetworkVerification :: EEBenchRuntimeTopology :: centralNodeDeployment {"),
    (VERIF_FILE, 'attribute :>> clockRole = "cantsyn_follower";',
     "attribute :>> 'clockRole' = \"cantsyn_follower\";"),
])
def test_projection_accepts_equivalent_valid_sysml_forms(monkeypatch, file, original, replacement) -> None:
    read = Path.read_text
    text = read(file, encoding="utf-8")
    assert text.count(original) == 1

    def rewrite(path, *args, **kwargs):
        if path == file:
            return text.replace(original, replacement)
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", rewrite)
    topo = ee_projector.build_topology_dict(ROOT)
    assert {n["sysmlElement"] for n in topo["nodes"]} == {
        "eeCentralComputer", "eeActuationZoneController", "eeOtherZoneController", "eeActuationECU",
    }


@pytest.mark.parametrize("relative", [
    "vehicle/vehicle_physical_architecture.sysml",
    "platform-software/platform_physical_software_realization.sysml",
])
def test_projection_rejects_redirected_sysml_config_role(monkeypatch, relative) -> None:
    read = Path.read_text
    text = read(VERIF_FILE, encoding="utf-8")
    target = f'attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/{relative}";'
    assert text.count(target) == 1

    def swap(path, *args, **kwargs):
        if path == VERIF_FILE:
            return text.replace(target, 'attribute :>> repoPath = "README.md";')
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", swap)
    with pytest.raises(ee_projector.GenerationError, match=re.escape(relative)):
        ee_projector.build_topology_dict(ROOT)
    with pytest.raises(ee_projector.GenerationError, match=re.escape(relative)):
        ee_projector.verify_sysml_projection(ROOT)


@pytest.mark.parametrize("original, replacement, diagnostic", [
    ("sysml_platform_software", "sysml_physical_software_realization", "roleName"),
    ("scripts/generate_ee_timed_bench_artifacts.py", "implementation/ee-network-timing-bench/runner/shaping_control.py", "repoPath"),
])
def test_projection_rejects_duplicate_configuration_keys(monkeypatch, original, replacement, diagnostic) -> None:
    read = Path.read_text
    text = read(VERIF_FILE, encoding="utf-8")
    target = f'"{original}"'
    assert text.count(target) == 1 and f'"{replacement}"' in text

    def duplicate(path, *args, **kwargs):
        if path == VERIF_FILE:
            return text.replace(target, f'"{replacement}"')
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", duplicate)
    with pytest.raises(ee_projector.GenerationError, match=diagnostic):
        ee_projector.build_topology_dict(ROOT)


def test_projection_rejects_missing_platform_software_file(monkeypatch) -> None:
    real_is_file = Path.is_file
    platform_path = ROOT / ee_projector.PLATFORM_PATH

    def hide_platform(path: Path) -> bool:
        if path == platform_path:
            return False
        return real_is_file(path)

    monkeypatch.setattr(Path, "is_file", hide_platform)
    with pytest.raises(ee_projector.GenerationError, match=r"platform_sw|platform_physical_software_realization"):
        ee_projector.build_topology_dict(ROOT)


@pytest.mark.parametrize("kind", ["Controller", "CANFDBus"])
def test_non_actuation_bench_keys_are_short_names_of_the_deployed_parts(kind, monkeypatch) -> None:
    read = Path.read_text
    raw = read(PHYS_EE_FILE, encoding="utf-8")
    short = f"eeOtherZone{kind}"
    member = f"eeNonActuationZone{kind}"
    declaration = f"part <'{short}'> {member} : EENonActuationZone{kind};"
    assert raw.count(declaration) == 1
    rows = ee_projector.build_topology_dict(ROOT)["nodes" if kind == "Controller" else "links"]
    assert [row["sysmlElement"] for row in rows].count(short) == 1
    for mutation in (
        declaration.replace(short, "unrelated"),
        declaration.replace("part <", "ref part <"),
        declaration.replace(f"EENonActuationZone{kind}", "WrongType"),
        declaration + f" part {short} : EENonActuationZone{kind};",
    ):
        def replace(path, *args, **kwargs):
            if path == PHYS_EE_FILE:
                return raw.replace(declaration, mutation)
            return read(path, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", replace)
        with pytest.raises(ee_projector.GenerationError, match=member):
            ee_projector.build_topology_dict(ROOT)


@pytest.mark.parametrize("role", [
    "gptp_grandmaster_and_direct_cantsyn_master", "gptp_follower_and_zone_cantsyn_master",
    "gptp_follower", "cantsyn_follower",
])
def test_bench_refuses_a_clock_role_its_nodes_do_not_implement(monkeypatch, role) -> None:
    read = Path.read_text
    text = read(VERIF_FILE, encoding="utf-8")
    original = f'attribute :>> clockRole = "{role}";'
    assert text.count(original) == 1
    different = "gptp_follower" if role != "gptp_follower" else "cantsyn_follower"

    def swap(path, *args, **kwargs):
        if path == VERIF_FILE:
            return text.replace(original, f'attribute :>> clockRole = "{different}";')
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", swap)
    with pytest.raises(ee_projector.GenerationError, match=f"clockRole.*{role}"):
        ee_projector.build_topology_dict(ROOT)


def test_nested_clock_role_cannot_substitute_for_the_node_role(monkeypatch) -> None:
    read = Path.read_text
    text = read(VERIF_FILE, encoding="utf-8")
    role = 'attribute :>> clockRole = "cantsyn_follower";'
    assert text.count(role) == 1

    def nest(path, *args, **kwargs):
        if path == VERIF_FILE:
            return text.replace(role, 'part spare { attribute clockRole = "cantsyn_follower"; }')
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", nest)
    with pytest.raises(ee_projector.GenerationError, match="clockRole"):
        ee_projector.build_topology_dict(ROOT)


@pytest.mark.parametrize("mutation", [
    'attribute :>> \'clockRole\' = "zonal_grandmaster"; part spare { attribute clockRole = "cantsyn_follower"; }',
    'attribute :>> \'clockRole\' = "cantsyn_follower"; part spare { attribute clockRole = "zonal_grandmaster"; }',
    'attribute :>> \'clockRole\' = "zonal_grandmaster";',
])
def test_quoted_clock_role_or_nested_decoy_cannot_bypass_node_role(monkeypatch, mutation) -> None:
    read = Path.read_text
    text = read(VERIF_FILE, encoding="utf-8")
    role = 'attribute :>> clockRole = "cantsyn_follower";'
    assert text.count(role) == 1

    def mutate(path, *args, **kwargs):
        if path == VERIF_FILE:
            return text.replace(role, mutation)
        return read(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", mutate)
    with pytest.raises(ee_projector.GenerationError, match="clockRole"):
        ee_projector.build_topology_dict(ROOT)


def test_ee_timed_bench_projector_verifies_against_living_shared_assets() -> None:
    """scripts/generate_ee_timed_bench_artifacts.py projects 6 ephemeral artifacts cleanly from shared-assets/."""
    digests = ee_projector.verify_sysml_projection(ROOT)
    assert set(digests) == set(ee_projector.RUNTIME_ARTIFACT_KEYS)
    topo = ee_projector.build_topology_dict(ROOT)
    assert topo["increment"] == "ee-vehicle-network"
    assert topo["configurationIdentity"] == "EE-CONFIG-002"
    assert len(topo["configurationRoles"]) == 12
    assert len({r["repoPath"] for r in topo["configurationRoles"]}) == 12
    assert any(
        r["repoPath"] == "textual-notation-of-model/packages/shared-assets/vehicle/vehicle_physical_architecture.sysml"
        for r in topo["configurationRoles"]
    )
    assert {n["sysmlElement"] for n in topo["nodes"]} == {
        "eeCentralComputer",
        "eeActuationZoneController",
        "eeOtherZoneController",
        "eeActuationECU",
    }
    assert {l["sysmlElement"] for l in topo["links"]} == {
        "eeEthernetBackbone",
        "eeActuationZoneCANFDBus",
        "eeOtherZoneCANFDBus",
        "eeDirectCANFDLink",
    }


def _verify_committed_evidence_dir(
    evidence_dir: Path,
    *,
    expected_commit: str,
    expected_case_count: int,
    min_manifest_entries: int,
) -> None:
    sums_file = evidence_dir / "SHA256SUMS"
    assert sums_file.is_file(), sums_file
    entries = [line.strip() for line in sums_file.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(entries) >= min_manifest_entries, (evidence_dir, len(entries))
    for line in entries:
        digest, _rel = line.split(None, 1)
        assert re.fullmatch(r"[0-9a-f]{64}", digest), (evidence_dir, line)

    for required_file in ("README.md", "inspection_and_reproduction.json", "session_summary.json", "verdicts.json"):
        target = evidence_dir / required_file
        assert target.is_file(), target
        if required_file.endswith(".json"):
            json.loads(target.read_text(encoding="utf-8"))

    verdicts_doc = json.loads((evidence_dir / "verdicts.json").read_text(encoding="utf-8"))
    summary_doc = json.loads((evidence_dir / "session_summary.json").read_text(encoding="utf-8"))
    assert expected_commit in json.dumps(summary_doc)
    verdict_items = verdicts_doc.get("verdicts") or verdicts_doc.get("cases") or verdicts_doc
    if isinstance(verdict_items, dict):
        assert len(verdict_items) == expected_case_count
        assert all(
            (v.get("verdict") if isinstance(v, dict) else v) == "pass"
            for v in verdict_items.values()
        )
    else:
        assert len(verdict_items) == expected_case_count
        assert all(item.get("verdict") == "pass" for item in verdict_items)


def test_retained_historical_ee_baseline_evidence_digests_remain_intact() -> None:
    """Immutable retained BL-EE-001-P11 and BL-EE-002-P11 campaign artifacts remain byte-intact."""
    ee1_dir = ROOT / "implementation/ee-architecture-bench/evidence/ee-s2-20261129"
    ee2_dir = ROOT / "implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206"
    _verify_committed_evidence_dir(
        ee1_dir, expected_commit="95d63671", expected_case_count=10, min_manifest_entries=200
    )
    _verify_committed_evidence_dir(
        ee2_dir, expected_commit="eb23f669", expected_case_count=13, min_manifest_entries=400
    )


def _build_living_ee_and_verification_model_view() -> ModelView:
    """Build a ModelView mirroring living ee-vehicle-network and verification cross-domain evaluation."""
    b = cut_method_builder("ee-living")
    ee_sys_src = SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee_vehicle_network_system.sysml"
    ee_req_src = SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee_vehicle_network_needs_requirements.sysml"
    ee_log_src = SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee_vehicle_network_logical_architecture.sysml"
    ee_phy_src = SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee_vehicle_network_physical_ee_realization.sysml"
    ee_sw_src = SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee_vehicle_network_physical_software_realization.sysml"
    verif_src = SHARED_ASSETS_PREFIX + "verification/ee_verification.sysml"

    saf_pkg = b.package("SAF_Viewpoints", source=SAF_CATALOGUE)
    saf_roots: dict[tuple[str, str], dict[str, Any]] = {}
    for domain in SAF_DOMAINS:
        for keyword, kind in (("concern", "ConcernDefinition"), ("viewpoint", "ViewpointDefinition")):
            saf_roots[(domain, keyword)] = b.definition(kind, f"{domain}Domain{keyword.capitalize()}", saf_pkg)
    req_concern_def = b.definition("ConcernDefinition", "RequirementTraceConcern", saf_pkg, [saf_roots[("Conceptual", "concern")]])
    req_vp_def = b.definition("ViewpointDefinition", "SystemRequirementDefinitionViewpoint", saf_pkg, [saf_roots[("Conceptual", "viewpoint")]])
    assur_concern_def = b.definition("ConcernDefinition", "ArgumentationAssuranceConcern", saf_pkg, [saf_roots[("ArchitectureManagement", "concern")]])
    assur_vp_def = b.definition("ViewpointDefinition", "ArgumentationAssuranceViewpoint", saf_pkg, [saf_roots[("ArchitectureManagement", "viewpoint")]])

    stk_pkg = b.package("DE4SDV_Stakeholders", source="textual-notation-of-model/packages/methods/de4sdv/de4sdv_stakeholders.sysml")
    se_def = b.definition("PartDefinition", "SystemsEngineer", stk_pkg, [b.kernel_definition("Stakeholder")])
    ve_def = b.definition("PartDefinition", "VerificationEngineer", stk_pkg, [b.kernel_definition("Stakeholder")])

    exec_pkg = b.package("DE4SDV_ExecutionEnvironments", source=EXECUTION_ENVIRONMENTS_SOURCE)
    compute_node_def = b.definition("PartDefinition", "ComputeNode", exec_pkg)
    b.definition("PartDefinition", "EngineeringExecutionEnvironment", exec_pkg)
    sys2_fm_pkg = b.package("DE4SDV_EngineeringExecutionEnvironmentsFeatureModel", source=SYSTEM2_FEATURE_MODEL)
    b.definition("PartDefinition", "EngineeringExecutionEnvironmentFeatureTree", sys2_fm_pkg)

    # System 1 ee-vehicle-network domain (reuse cut_method_builder's real kernel SystemContext & successCriteria)
    ee_op_src = SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee_vehicle_network_operational_context.sysml"
    ee_fn_src = SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee_vehicle_network_functional_architecture.sysml"

    sys_ctx_def = next(
        e for e in b.elements
        if e.get("declaredName") == "SystemContext" and b.sources.get(e["@id"]) == SYSTEM_CONTEXT_SOURCE
    )
    ctx_soi_feat = next(
        e for e in b.elements
        if e.get("declaredName") == "systemOfInterest" and b.sources.get(e["@id"]) == SYSTEM_CONTEXT_SOURCE
    )
    success_criteria_feat = next(
        e for e in b.elements
        if e.get("declaredName") == "successCriteria" and e.get("@type") == "AttributeUsage"
    )

    sys_pkg = b.package("DE4SDV_VehicleNetworkSystem", source=ee_sys_src)
    soi_def = b.definition("PartDefinition", "VehicleNetworkSystem", sys_pkg)
    b.usage("ItemUsage", "asmEECommandFromDrivingBaseline", sys_pkg, [b.kernel_definition("Assumption")])
    enum_def = b.kernel_definition("LifecycleDisposition")
    gap_def = b.kernel_definition("Gap")
    try:
        gap_disp_feat = b.feature_of(gap_def, "disposition")
    except KeyError:
        gap_disp_feat = b.usage("AttributeUsage", "disposition", gap_def, [enum_def], membership="FeatureMembership")
    deferred_lit = b.members(enum_def)["deferred"]
    gap_open = b.usage("ItemUsage", "gapEEReferenceAdmissionOpen", sys_pkg, [gap_def])
    b.attribute(gap_open, "disposition", deferred_lit, redefines=gap_disp_feat)

    op_pkg = b.package("DE4SDV_VehicleNetworkOperationalContext", source=ee_op_src)
    op_ctx = b.usage("PartUsage", "eeVehicleNetworkOperationalContext", op_pkg, [sys_ctx_def])
    op_soi = b.usage("PartUsage", "vehicleNetwork", op_ctx, [soi_def], membership="FeatureMembership")
    b.relationship(
        "Redefinition",
        op_soi,
        general=ref(ctx_soi_feat),
        specific=ref(op_soi),
        subsettedFeature=ref(ctx_soi_feat),
        subsettingFeature=ref(op_soi),
        redefinedFeature=ref(ctx_soi_feat),
        redefiningFeature=ref(op_soi),
    )

    req_pkg = b.package("DE4SDV_VehicleNetworkNeedsRequirements", source=ee_req_src)
    need = b.usage("RequirementUsage", "needBoundedCommandCarriage", req_pkg, typed_by=[b.kernel_definition("Need")])
    b.subject(need, soi_def)
    b.stakeholder(need, "systemsEngineer", se_def)
    b.statement(need)
    b.attribute(need, "source", "eeVehicleCommandConcern", redefines=b.library_feature("source"))
    b.attribute(need, "rationale", "Bounded carriage across zonal network.", redefines=b.library_feature("rationale"))
    val_scn = b.usage(
        "OccurrenceUsage", "boundedValidationPlan", req_pkg, typed_by=[b.kernel_definition("ValidationPlanningScenario")]
    )
    b.connection(
        "valPlanBoundedCarriage",
        req_pkg,
        b.kernel_definition("ValidationPlanningAssociation"),
        [("validatedNeed", need), ("validationScenario", val_scn)],
    )

    req = b.usage("RequirementUsage", "reqCarryCommandWithin20Ms", req_pkg, typed_by=[b.kernel_definition("Requirement")])
    b.subject(req, soi_def)
    b.statement(req)
    b.attribute(req, "verificationMethod", "test", redefines=b.library_feature("verificationMethod"))
    b.attribute(req, "successCriteria", "<= 20 ms", redefines=success_criteria_feat)
    b.connection(
        "deriveCarryCommandWithin20Ms",
        req_pkg,
        b.kernel_definition("DerivesFromNeed"),
        [("need", need), ("derivedRequirement", req)],
    )

    req_concern = b.usage("ConcernUsage", "eeVehicleNetworkRequirementTraceConcern", req_pkg, [req_concern_def])
    b.subject(req_concern, soi_def)
    b.stakeholder(req_concern, "verificationEngineer", ve_def)
    req_view = b.usage("ViewUsage", "eeVehicleNetworkRequirementsView", req_pkg)
    req_vp = b.usage("ViewpointUsage", "selectedReqVp", req_view, [req_vp_def], membership="ViewRenderingMembership")
    b.frame(req_vp, req_concern)
    b.relationship("MembershipExpose", req_view, importedMembership=dict(req["owningRelationship"]))

    fn_pkg = b.package("DE4SDV_VehicleNetworkFunctionalArchitecture", source=ee_fn_src)
    fn_def = b.definition("ActionDefinition", "EECarryDrivingCommand", fn_pkg)
    flow_def = b.definition("ActionDefinition", "VehicleNetworkFunctionalFlow", fn_pkg)
    fn_carry = b.usage("ActionUsage", "carryDrivingCommand", flow_def, [fn_def], membership="FeatureMembership")
    flow = b.usage("ActionUsage", "vehicleNetworkFunctionalFlow", fn_pkg, [flow_def])
    b.perform(soi_def, flow)
    b.allocation("allocReqToCarry", fn_pkg, req, fn_carry)

    log_pkg = b.package("DE4SDV_VehicleNetworkLogicalArchitecture", source=ee_log_src)
    log_root = b.definition("PartDefinition", "VehicleNetworkLogicalSystem", log_pkg, [soi_def])
    b.annotate(log_root, b.kernel_definition("LogicalArchitecture"))
    cmd_carrier_def = b.definition("PartDefinition", "CommandCarrier", log_pkg)
    cmd_carrier = b.usage("PartUsage", "commandCarrier", log_root, [cmd_carrier_def], membership="FeatureMembership", isComposite=True)
    b.allocation("allocCarryToCarrier", log_pkg, fn_carry, cmd_carrier)

    phy_pkg = b.package("DE4SDV_VehicleNetworkPhysicalEERealization", source=ee_phy_src)
    phy_root = b.definition("PartDefinition", "VehicleNetworkEERealization", phy_pkg, [soi_def])
    b.annotate(phy_root, b.kernel_definition("PhysicalEERealization"))
    central_role_def = b.definition("PartDefinition", "CentralComputerNetworkEERealization", phy_pkg)
    b.annotate(central_role_def, b.kernel_definition("PhysicalEERealization"))
    net_side_def = b.definition("PartDefinition", "EECentralComputerNetworkSide", phy_pkg)
    net_side = b.usage("PartUsage", "eeNetworkSide", central_role_def, [net_side_def], membership="FeatureMembership", isComposite=True)
    b.usage("PartUsage", "eeCentralComputer", phy_root, [central_role_def], membership="FeatureMembership", isComposite=False, isReference=True)
    zone_def = b.definition("PartDefinition", "EEActuationZoneController", phy_pkg, [compute_node_def])
    zone_node = b.usage("PartUsage", "eeActuationZoneController", phy_root, [zone_def], membership="FeatureMembership", isComposite=True)
    b.allocation("allocCarrierToNetSide", phy_pkg, cmd_carrier, net_side)
    b.allocation("allocCarrierToZone", phy_pkg, cmd_carrier, zone_node)

    sw_pkg = b.package("DE4SDV_VehicleNetworkPhysicalSoftwareRealization", source=ee_sw_src)
    sw_root = b.definition("PartDefinition", "VehicleNetworkSoftwareRealization", sw_pkg, [soi_def])
    b.annotate(sw_root, b.kernel_definition("PhysicalSoftwareRealization"))
    act_root = b.definition("PartDefinition", "ActuationECUSoftwareRealization", sw_pkg)
    b.annotate(act_root, b.kernel_definition("PhysicalSoftwareRealization"))
    sup_def = b.definition("PartDefinition", "ActuationCommandSupervisor", sw_pkg)
    sup_sw = b.usage("PartUsage", "actuationCommandSupervisor", act_root, [sup_def], membership="FeatureMembership", isComposite=True)
    b.usage("PartUsage", "eeActuationSoftware", sw_root, [act_root], membership="FeatureMembership", isComposite=False, isReference=True)
    gw_def = b.definition("PartDefinition", "EENetworkGatewayService", sw_pkg)
    gw_sw = b.usage("PartUsage", "eeNetworkGatewayService", sw_root, [gw_def], membership="FeatureMembership", isComposite=True)
    zone_fw_def = b.definition("PartDefinition", "ZoneCommandGateway", sw_pkg)
    zone_fw = b.usage("PartUsage", "zoneCommandGateway", sw_root, [zone_fw_def], membership="FeatureMembership", isComposite=True)
    b.allocation("allocCarrierToGw", sw_pkg, cmd_carrier, gw_sw)
    b.allocation("allocCarrierToZoneFw", sw_pkg, cmd_carrier, zone_fw)
    b.allocation("allocCarrierToSup", sw_pkg, cmd_carrier, sup_sw)
    b.allocation("assignZoneFwToZone", sw_pkg, zone_fw, zone_node, typed_by=b.kernel_definition("SoftwareToNodeAssignment"))

    veh_phys_src = SHARED_ASSETS_PREFIX + "vehicle/vehicle_physical_architecture.sysml"
    veh_pkg = b.package("DE4SDV_VehiclePhysicalArchitecture", source=veh_phys_src)
    veh_central_def = b.definition("PartDefinition", "VehicleCentralComputer", veh_pkg, [compute_node_def, central_role_def])
    veh_ee_root = b.definition("PartDefinition", "VehicleEERealization", veh_pkg)
    b.annotate(veh_ee_root, b.kernel_definition("PhysicalEERealization"))
    veh_central = b.usage("PartUsage", "centralComputer", veh_ee_root, [veh_central_def], membership="FeatureMembership", isComposite=True)
    b.usage("PartUsage", "vehicleNetworkEERealization", veh_ee_root, [phy_root], membership="FeatureMembership", isComposite=True)
    veh_phys_def = b.definition("PartDefinition", "VehiclePhysicalSystem", veh_pkg)
    b.usage("PartUsage", "actuationSoftware", veh_phys_def, [act_root], membership="FeatureMembership", isComposite=True)
    b.allocation("assignGwToCentral", veh_pkg, gw_sw, veh_central, typed_by=b.kernel_definition("SoftwareToNodeAssignment"))
    b.allocation("assignSupToZone", veh_pkg, sup_sw, zone_node, typed_by=b.kernel_definition("SoftwareToNodeAssignment"))

    # System 2 verification domain (one-way import into System 1)
    verif_pkg = b.package("DE4SDV_VehicleNetworkVerification", source=verif_src)
    b.relationship("MembershipImport", verif_pkg, importedMembership=dict(req["owningRelationship"]))
    vc = b.usage("VerificationCaseUsage", "vcCarryCommandWithin20Ms", verif_pkg)
    b.objective(vc, "verifyCarryCommandWithin20Ms", [req])
    assur_concern = b.usage("ConcernUsage", "eeVerdictConcern", verif_pkg, [assur_concern_def])
    b.subject(assur_concern, soi_def)
    b.stakeholder(assur_concern, "verificationEngineer", ve_def)
    assur_view = b.usage("ViewUsage", "eeVehicleNetworkAssuranceView", verif_pkg)
    assur_vp = b.usage("ViewpointUsage", "selectedAssurVp", assur_view, [assur_vp_def], membership="ViewRenderingMembership")
    b.frame(assur_vp, assur_concern)
    b.relationship("MembershipExpose", assur_view, importedMembership=dict(vc["owningRelationship"]))

    return ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={COMPUTE_NODE: compute_node_def["@id"]},
    )


def test_living_ee_and_verification_domains_evaluate_ready_with_cross_domain_verification() -> None:
    """Living ee-vehicle-network and verification domains evaluate READY without blockers, including where advisory inputs are unavailable."""
    view = _build_living_ee_and_verification_model_view()
    domains = {d.domain_id: d for d in discover_domains(view)}
    assert sorted(domains) == ["ee-vehicle-network", "vehicle", "verification"]
    assert domains["ee-vehicle-network"].system_layer == SYSTEM1_LAYER
    assert domains["verification"].system_layer == SYSTEM2_LAYER

    ee_status = evaluate_domain(view, "ee-vehicle-network", revision=REVISION).status()
    assert ee_status["readiness"] == "READY", ee_status
    assert ee_status["conformance_verdict"] == "PASS", ee_status
    assert ee_status["counts"]["blocking"] == 0, ee_status
    # This fixture has no SAF library pins or external evidence source.
    notes = evaluate_domain(view, "ee-vehicle-network", revision=REVISION).gaps()["advisory"]
    assert {note["gate"] for note in notes} == {"livingConcernAnsweredInDomain"}
    assert ee_status["counts"]["advisory"] == ee_status["counts"]["advisory_indeterminate"] == 1
    assert ee_status["verification_coverage"]["requirements_verified"] == 1

    veh_status = evaluate_domain(view, "vehicle", revision=REVISION).status()
    assert veh_status["readiness"] == "READY", veh_status
    assert veh_status["conformance_verdict"] == "PASS", veh_status
    assert veh_status["counts"]["blocking"] == 0, veh_status
    assert evaluate_domain(view, "vehicle", revision=REVISION).gaps()["advisory"] == []

    verif_status = evaluate_domain(view, "verification", revision=REVISION).status()
    assert verif_status["readiness"] == "READY", verif_status
    assert verif_status["conformance_verdict"] == "PASS", verif_status
    assert verif_status["counts"]["blocking"] == 0, verif_status
    # This fixture has no SAF library pins or external evidence source.
    notes = evaluate_domain(view, "verification", revision=REVISION).gaps()["advisory"]
    assert {note["gate"] for note in notes} == {"livingConcernAnsweredInDomain", "verificationCaseHasEvidenceRecordOrStatus"}
    assert verif_status["counts"]["advisory"] == verif_status["counts"]["advisory_indeterminate"] == 2

    iso = check_system2_isolation(view)
    assert iso.status == "satisfied", iso.diagnostics


def test_living_ee_and_verification_models_drop_retired_increment_symbols_and_align_adr0030() -> None:
    """Living E/E and verification models carry zero retired increment symbols or L2-to-L2 handover drift."""
    retired_tokens = (
        "eeTimingTopologyReuseInScope",
        "eeTimingCompetingLoadInScope",
        "eeTimingTrafficShapingInScope",
        "eeTimingClockSyncInScope",
        "eeTimingVerdictEvidenceInScope",
        "eeTimingSensorFeedbackOutOfScope",
        "eeTimingDiagnosticsOtaOutOfScope",
        "eeTimingSafetyFFIOutOfScope",
        "asmEETimingBuildsOnINC001Baseline",
        "gapEETimingBudgetsNotSet",
        "gapEETimingShapingMechanismOpen",
        "gapEETimingClockSyncModelOpen",
        "gapEETimingTestbedOrchestrationOpen",
        "gapEEConfigurationNamedByRole",
        "gapEENodeSoftwareOpen",
        "gapEESwImplementationOpen",
        "none is started",
        "no runtime evidence of record",
    )
    for path in (*ALL_EE_SYSTEM1_FILES, VERIF_FILE):
        raw = path.read_text(encoding="utf-8")
        for token in retired_tokens:
            assert token not in raw, (path.name, token)
        assert not re.search(r"\b(?:phase 0|phase 11|this increment|the increment)\b", raw, re.IGNORECASE), path.name

    phys_ee_raw = PHYS_EE_FILE.read_text(encoding="utf-8")
    assert "to import EECentralComputer" not in phys_ee_raw
    assert "Level 1\n     * VehicleEERealization" in phys_ee_raw or "Level 1 VehicleEERealization" in phys_ee_raw


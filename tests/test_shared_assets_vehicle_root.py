"""Deterministic verification for living shared-assets vehicle root and sensing domain (ADR 0029)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from de4sdv.semantic import method_evaluator as me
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
from increment_model_fixtures import cut_method_builder
from scripts import generate_view_index, list_view_folders
from sysml_shapes import MODEL_ROOT, braced_body, strip_comments
from test_revision_index import _traversal

ROOT = Path(__file__).resolve().parents[1]
SHARED_ASSETS = MODEL_ROOT / "packages" / "shared-assets"
VEHICLE_DIR = SHARED_ASSETS / "vehicle"
SENSING_DIR = SHARED_ASSETS / "sensing"
ARCHITECTURE_DIR = MODEL_ROOT / "packages" / "architecture"

VEHICLE_SYSTEM_FILE = VEHICLE_DIR / "sdv_vehicle_system.sysml"
VEHICLE_REQ_FILE = VEHICLE_DIR / "sdv_vehicle_requirements.sysml"
SENSING_FILE = SENSING_DIR / "vehicle_sensing_boundary.sysml"
REVISION = me.RevisionIdentity("a" * 40, "project-vehicle-root", "commit-vehicle-root", "full-model")

_ROLLOUT_STAGE_RE = re.compile(r"\b(?:Stage\s+[0-5][a-f]?|Bucket\s+[AB])\b", re.IGNORECASE)


def test_vehicle_root_model_declares_system1_superset_and_requirements_root() -> None:
    """SDVVehicleSystem composes System 1 shared assets; SDVVehicleRequirements targets it."""
    sys_code = strip_comments(VEHICLE_SYSTEM_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_SDVVehicleSystem" in sys_code
    assert "private import DE4SDV_SDVPlatformStack::SDVPlatformStack;" in sys_code
    assert "private import DE4SDV_VehicleSensingBoundary::VehicleSensingAssembly;" in sys_code
    assert "private import DE4SDV_ExecutionEnvironments::VehicleTargetExecutionEnvironment;" in sys_code

    part_body = braced_body(sys_code, "part def SDVVehicleSystem")
    assert "part platformStack : SDVPlatformStack;" in part_body
    assert "part sensingAssembly : VehicleSensingAssembly;" in part_body
    assert "part vehicleComputeTarget : VehicleTargetExecutionEnvironment;" in part_body
    assert "part sdvVehicleSystem : SDVVehicleSystem" in sys_code

    # Living governance items without per-increment charter boilerplate.
    assert "item vehicleRootSharedAssetAssumption : IncrementAssumption" in sys_code
    assert "item vehicleDomainCompositionGap : IncrementGap" in sys_code
    assert "item vehiclePlatformStackConsolidationGap : IncrementGap" in sys_code
    assert "EngineeringIncrement" not in sys_code
    assert "IncrementCharter" not in sys_code

    # SAF conceptual structure concern + view.
    concern_body = braced_body(sys_code, "concern vehicleProductLineStructureConcern : ConceptualStructureConcern")
    assert "stakeholder systemsEngineer : SystemsEngineer;" in concern_body
    assert "stakeholder reviewer : OpenSourceReviewer;" in concern_body

    view_body = braced_body(sys_code, "view sdvVehicleSystemStructureView")
    assert "viewpoint selectedSystemStructureViewpoint : SystemStructureDefinitionViewpoint" in view_body
    assert "frame vehicleProductLineStructureConcern;" in view_body
    assert "expose sdvVehicleSystem;" in view_body
    assert "render asTreeDiagram;" in view_body

    req_code = strip_comments(VEHICLE_REQ_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_SDVVehicleRequirements" in req_code
    assert "private import DE4SDV_SDVVehicleSystem::SDVVehicleSystem;" in req_code
    req_body = braced_body(req_code, "requirement def SDVVehicleRequirements")
    assert "subject vehicle : SDVVehicleSystem;" in req_body


def test_sensing_boundary_consolidated_into_shared_assets_without_duplication() -> None:
    """vehicle_sensing_boundary.sysml lives under shared-assets/sensing/ with no duplicate file or expose."""
    assert SENSING_FILE.is_file()
    assert not (ARCHITECTURE_DIR / "vehicle_sensing_boundary.sysml").exists()
    assert not (ARCHITECTURE_DIR / "diagrams" / "diagram-sensingBoundaryView.svg").exists()

    code = strip_comments(SENSING_FILE.read_text(encoding="utf-8"))
    assert "package DE4SDV_VehicleSensingBoundary" in code
    view_body = braced_body(code, "view sensingBoundaryView")
    assert view_body.count("expose SensorSuite;") == 1


def test_shared_assets_system1_isolation_and_no_rollout_jargon() -> None:
    """System 1 living shared assets stay isolated from System 2 and contain no rollout stage jargon."""
    for sysml_file in sorted(SHARED_ASSETS.rglob("*.sysml")):
        raw = sysml_file.read_text(encoding="utf-8")
        code = strip_comments(raw)
        assert "EngineeringExecutionEnvironment" not in code, sysml_file
        assert "shared-assets/verification" not in code, sysml_file
        assert not _ROLLOUT_STAGE_RE.search(raw), f"rollout stage jargon found in {sysml_file}"

    for svg_file in sorted(SHARED_ASSETS.rglob("*.svg")):
        raw = svg_file.read_text(encoding="utf-8")
        assert not _ROLLOUT_STAGE_RE.search(raw), f"rollout stage jargon found in {svg_file}"


def test_shared_assets_view_folders_and_committed_indexes_are_complete() -> None:
    """list_view_folders discovers vehicle and sensing; VIEWS.md and SVGs match declared views."""
    folders = list_view_folders.view_folders(repository=ROOT)
    assert "textual-notation-of-model/packages/shared-assets/vehicle" in folders
    assert "textual-notation-of-model/packages/shared-assets/sensing" in folders

    for folder, expected_view in (
        (VEHICLE_DIR, "sdvVehicleSystemStructureView"),
        (SENSING_DIR, "sensingBoundaryView"),
    ):
        collected = generate_view_index.collect_views(folder)
        view_names = [spec.name for _path, specs in collected for spec in specs]
        assert expected_view in view_names, folder
        svg = folder / "diagrams" / f"diagram-{expected_view}.svg"
        assert svg.is_file(), svg
        svg_text = svg.read_text(encoding="utf-8")
        assert "«end»" not in svg_text, svg
        views_md = folder / "VIEWS.md"
        assert views_md.is_file(), views_md
        md_text = views_md.read_text(encoding="utf-8")
        assert f"### `{expected_view}`" in md_text
        assert f"![{expected_view}](diagrams/diagram-{expected_view}.svg)" in md_text

    arch_views_md = (ARCHITECTURE_DIR / "VIEWS.md").read_text(encoding="utf-8")
    assert "sensingBoundaryView" not in arch_views_md
    assert "vehicle_sensing_boundary.sysml" not in arch_views_md


def _build_vehicle_root_model_view(*, leak_system2_import: bool = False) -> ModelView:
    """Build a ModelView mirroring the authored living vehicle and sensing shared-asset domains."""
    b = cut_method_builder("vehicle-root")
    veh_sys_src = SHARED_ASSETS_PREFIX + "vehicle/sdv_vehicle_system.sysml"
    veh_req_src = SHARED_ASSETS_PREFIX + "vehicle/sdv_vehicle_requirements.sysml"
    sensing_src = SHARED_ASSETS_PREFIX + "sensing/vehicle_sensing_boundary.sysml"
    verif_src = SHARED_ASSETS_PREFIX + "verification/synthetic_verification.sysml"
    stack_src = "textual-notation-of-model/packages/architecture/sdv_platform_stack.sysml"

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
    stk_pkg = b.package("DE4SDV_Stakeholders", source="textual-notation-of-model/packages/methods/de4sdv/de4sdv_stakeholders.sysml")
    se_def = b.definition("PartDefinition", "SystemsEngineer", stk_pkg, [b.kernel_definition("Stakeholder")])
    rev_def = b.definition("PartDefinition", "OpenSourceReviewer", stk_pkg, [b.kernel_definition("Stakeholder")])

    stack_pkg = b.package("DE4SDV_SDVPlatformStack", source=stack_src)
    stack_def = b.definition("PartDefinition", "SDVPlatformStack", stack_pkg)

    exec_pkg = b.package("DE4SDV_ExecutionEnvironments", source=EXECUTION_ENVIRONMENTS_SOURCE)
    b.definition("PartDefinition", "EngineeringExecutionEnvironment", exec_pkg)
    target_env_def = b.definition("PartDefinition", "VehicleTargetExecutionEnvironment", exec_pkg)

    # Isolated System 2 populations (verification domain + engineering feature model) so isolation checks are non-vacuous.
    verif_pkg = b.package("DE4SDV_SyntheticVerification", source=verif_src)
    verif_bench = b.definition("PartDefinition", "SyntheticVerificationBench", verif_pkg)
    sys2_fm_pkg = b.package("DE4SDV_EngineeringExecutionEnvironmentsFeatureModel", source=SYSTEM2_FEATURE_MODEL)
    b.definition("PartDefinition", "EngineeringExecutionEnvironmentFeatureTree", sys2_fm_pkg)

    # Living domain 1: sensing
    sens_pkg = b.package("DE4SDV_VehicleSensingBoundary", source=sensing_src)
    sens_asm_def = b.definition("PartDefinition", "VehicleSensingAssembly", sens_pkg)
    sens_concern = b.usage("ConcernUsage", "sensingBoundaryStructureConcern", sens_pkg, [physical_concern_def])
    b.subject(sens_concern, sens_asm_def)
    b.stakeholder(sens_concern, "systemsEngineer", se_def)
    b.stakeholder(sens_concern, "reviewer", rev_def)
    sens_view = b.usage("ViewUsage", "sensingBoundaryView", sens_pkg)
    sens_vp = b.usage("ViewpointUsage", "selectedPhysicalStructureViewpoint", sens_view, [physical_vp_def], membership="FeatureMembership")
    b.frame(sens_vp, sens_concern)
    b.relationship("MembershipExpose", sens_view, importedMembership=dict(sens_asm_def["owningRelationship"]))

    # Living domain 2: vehicle (system root + requirements root)
    veh_pkg = b.package("DE4SDV_SDVVehicleSystem", source=veh_sys_src)
    for imported in (stack_def, sens_asm_def, target_env_def):
        b.relationship("MembershipImport", veh_pkg, importedMembership=dict(imported["owningRelationship"]))
    if leak_system2_import:
        b.relationship("MembershipImport", veh_pkg, importedMembership=dict(verif_bench["owningRelationship"]))
    veh_def = b.definition("PartDefinition", "SDVVehicleSystem", veh_pkg)
    b.usage("PartUsage", "platformStack", veh_def, [stack_def])
    b.usage("PartUsage", "sensingAssembly", veh_def, [sens_asm_def])
    b.usage("PartUsage", "vehicleComputeTarget", veh_def, [target_env_def])
    veh_usage = b.usage("PartUsage", "sdvVehicleSystem", veh_pkg, [veh_def])
    b.usage("ItemUsage", "vehicleRootSharedAssetAssumption", veh_pkg, [b.kernel_definition("Assumption")])
    b.usage("ItemUsage", "vehicleDomainCompositionGap", veh_pkg, [b.kernel_definition("Gap")])
    b.usage("ItemUsage", "vehiclePlatformStackConsolidationGap", veh_pkg, [b.kernel_definition("Gap")])
    veh_concern = b.usage("ConcernUsage", "vehicleProductLineStructureConcern", veh_pkg, [conceptual_concern_def])
    b.subject(veh_concern, veh_def)
    b.stakeholder(veh_concern, "systemsEngineer", se_def)
    b.stakeholder(veh_concern, "reviewer", rev_def)
    veh_view = b.usage("ViewUsage", "sdvVehicleSystemStructureView", veh_pkg)
    veh_vp = b.usage("ViewpointUsage", "selectedSystemStructureViewpoint", veh_view, [conceptual_vp_def], membership="FeatureMembership")
    b.frame(veh_vp, veh_concern)
    b.relationship("MembershipExpose", veh_view, importedMembership=dict(veh_usage["owningRelationship"]))

    req_pkg = b.package("DE4SDV_SDVVehicleRequirements", source=veh_req_src)
    b.relationship("MembershipImport", req_pkg, importedMembership=dict(veh_def["owningRelationship"]))
    req_root = b.definition("RequirementDefinition", "SDVVehicleRequirements", req_pkg)
    b.subject(req_root, veh_def)

    return ModelView(b.elements, _traversal(b), sources=b.sources)


def test_living_domains_vehicle_and_sensing_evaluate_ready_and_isolated() -> None:
    """Both living shared-asset domains pass continuous evaluation and System 2 isolation with zero findings."""
    view = _build_vehicle_root_model_view()
    domains = {d.domain_id: d for d in discover_domains(view)}
    assert sorted(domains) == ["sensing", "vehicle", "verification"]
    assert domains["sensing"].system_layer == SYSTEM1_LAYER
    assert domains["vehicle"].system_layer == SYSTEM1_LAYER
    assert domains["verification"].system_layer == SYSTEM2_LAYER

    veh_status = evaluate_domain(view, "vehicle", revision=REVISION).status()
    assert veh_status["readiness"] == "READY"
    assert veh_status["conformance_verdict"] == "PASS"
    assert veh_status["counts"]["blocking"] == 0
    assert veh_status["counts"]["method_side_blockers"] == 0
    assert veh_status["counts"]["advisory"] == 0
    assert veh_status["counts"]["assumptions"] == 1
    assert veh_status["counts"]["open_gaps"] == 2
    assert set(veh_status["domain"]["active_phases"]) == {"phase1_concernFraming", "phase11_baseline"}

    sens_status = evaluate_domain(view, "sensing", revision=REVISION).status()
    assert sens_status["readiness"] == "READY"
    assert sens_status["conformance_verdict"] == "PASS"
    assert sens_status["counts"]["blocking"] == 0
    assert sens_status["counts"]["method_side_blockers"] == 0
    assert sens_status["counts"]["advisory"] == 0
    assert set(sens_status["domain"]["active_phases"]) == {"phase1_concernFraming", "phase11_baseline"}

    iso = check_system2_isolation(view)
    assert iso.status == "satisfied", iso.diagnostics


def test_system2_isolation_rejects_vehicle_domain_importing_verification() -> None:
    """Negative control: importing a System 2 verification element into vehicle/ violates isolation."""
    leaked_view = _build_vehicle_root_model_view(leak_system2_import=True)
    iso = check_system2_isolation(leaked_view)
    assert iso.status == "violated"
    assert any("vehicle" in diag and "verification" in diag for diag in iso.diagnostics)

"""Positive and hostile negative tests for MBPLE architecture & evaluator hardening.

Covers all eight architectural checks with real SysIDE 0.10.3 JSON shapes
(VariantMembership isComposite=True, FeatureChaining allocations & verify,
ReferenceSubsetting package-level require composition, proxyFeature, Requirement
kernel lineage, and 3-root @PLEML::FCFGB product models):
1. Structural integration-root detection (zero new kernel anchors; CustomSDVLogicalRoot).
2. Un-gated Phase 8 checks (M2, computeNodeDeclaredInEERealization, computeNodeDeclaredOnce,
   softwareToNodeAssignmentValid, and advisory computeNodeHasSoftwareAssignment).
3. System 2 isolation catching EngineeringExecutionEnvironment inside VehiclePhysicalSystem
   and any System 1 domain root.
4. L1 logical integration-root slot recognition in structural_layer_map without false
   unallocated-leaf flags in logicalElementAllocatedToPhysicalElement.
5. Lazy black-box <SoI>System discovery when SystemContext is omitted per ADR 0021.
6. Advisory physicalPartEarnsItsPlace handling of VariantMembership children and composed
   central/zonal #PhysicalEERealization sub-assemblies.
7. PLEML 1.1.1 proxyFeature admission, active_requirements concrete leaf filtering,
   package-level `require reqFoo;` composition + @PLEML::FCFGB rendering + live SysIDE check,
   and FeatureChaining verified_requirements unwrapping.
8. 3-root @PLEML::FCFGB resolve_product + VEHICLE/ADAS/PLATFORM naming registration +
   generalized integration-root naming lint + ADR 0030 / kernel doc hygiene.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from de4sdv.semantic import living_evaluation as le
from de4sdv.semantic import living_scope as ls
from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic import pleml_configuration as pleml_eval
from de4sdv.semantic import pleml_package
from de4sdv.semantic import pleml_receipts as receipts
from de4sdv.semantic import relation_checks as rc
from de4sdv.semantic.increment_scope import ModelView
from de4sdv.sysml_api.baseline import build_export_bundle
from increment_model_fixtures import cut_method_builder, ref as inc_ref
from pleml_graph_fixtures import (
    GOVERNED_SETS,
    SCOPE,
    PlemlGraph,
    ref as pleml_ref,
    synthetic_contract,
)
from scripts import check_naming as cn
from scripts import run_pleml_configuration_evaluation as pleml_cli
from test_revision_index import _traversal

ROOT = Path(__file__).resolve().parents[1]
REVISION = me.RevisionIdentity("a" * 40, "mbple-hardening", "commit-hardening", "full-model")
SERIALIZER = {
    "name": "syside",
    "version": "0.10.3",
    "options": "production export",
    "executor_revision": "e" * 40,
}
SYNTHETIC_LIBRARY = {
    "package": "pkg:sysand/mbse4u/pleml",
    "version": "1.1.1",
    "tag_commit": "b" * 40,
    "path": pleml_eval.LIBRARY_SOURCE,
    "sha256": receipts.sha256(f"synthetic {pleml_eval.LIBRARY_SOURCE}\n".encode()),
}

_cfg_spec = importlib.util.spec_from_file_location("configure_variant", ROOT / "tools/configure_variant.py")
assert _cfg_spec is not None and _cfg_spec.loader is not None
configurator = importlib.util.module_from_spec(_cfg_spec)
_cfg_spec.loader.exec_module(configurator)


def _annotate(b, owner: dict[str, Any], meta_def: dict[str, Any], *, attrs: dict[str, str] | None = None):
    meta = b.new("MetadataUsage", source=b.sources[owner["@id"]])
    b.typed(meta, meta_def)
    ann = b.relationship(
        "Annotation",
        owner,
        annotatedElement=inc_ref(owner),
        ownedRelatedElement=[inc_ref(meta)],
    )
    meta["owningRelationship"] = inc_ref(ann)
    for attr_name, val in (attrs or {}).items():
        b.attribute(meta, attr_name, val)
    return meta


def _add_real_chained_alloc(b, name: str, owner: dict[str, Any], src_chain, tgt_chain, typed_by=None):
    """Exact real SysIDE 0.10.3 JSON shape for ``allocate a.b.c to x.y.z;``."""
    alloc = b.usage("AllocationUsage", name, owner, typed_by=[typed_by] if typed_by else [])
    for chain in (src_chain, tgt_chain):
        end_feat = b.new("Feature", source=b.sources[owner["@id"]])
        end_feat["isEnd"] = True
        mem = b.relationship(
            "EndFeatureMembership",
            alloc,
            ownedRelatedElement=[inc_ref(end_feat)],
            memberElement=inc_ref(end_feat),
        )
        end_feat["owningRelationship"] = inc_ref(mem)
        if len(chain) == 1:
            target = chain[0]
        else:
            target = b.new("Feature", source=b.sources[owner["@id"]])
            om = b.relationship(
                "OwningMembership",
                end_feat,
                ownedRelatedElement=[inc_ref(target)],
                memberElement=inc_ref(target),
            )
            target["owningRelationship"] = inc_ref(om)
            for link in chain:
                b.relationship("FeatureChaining", target, chainingFeature=inc_ref(link))
        b.relationship(
            "ReferenceSubsetting",
            end_feat,
            referencedFeature=inc_ref(target),
            subsettedFeature=inc_ref(target),
            general=inc_ref(target),
            specific=inc_ref(end_feat),
            subsettingFeature=inc_ref(end_feat),
        )
    return alloc


def _add_chained_verify(graph: PlemlGraph, vc_id: str, owner_usage_id: str, nested_req_id: str) -> None:
    """Real SysIDE 0.10.3 JSON shape for ``objective { verify owner.nestedReq; }``."""
    obj = graph.own(vc_id, "ObjectiveMembership", "RequirementUsage", declaredName="obj")
    ver_req = graph.own(obj, "RequirementVerificationMembership", "RequirementUsage")
    chain_feat = graph.own(ver_req, "OwningMembership", "Feature")
    graph.relate(chain_feat, "FeatureChaining", chainingFeature=pleml_ref(owner_usage_id))
    graph.relate(chain_feat, "FeatureChaining", chainingFeature=pleml_ref(nested_req_id))
    graph.relate(
        ver_req,
        "ReferenceSubsetting",
        general=pleml_ref(chain_feat),
        subsettedFeature=pleml_ref(chain_feat),
        referencedFeature=pleml_ref(chain_feat),
        specific=pleml_ref(ver_req),
        subsettingFeature=pleml_ref(ver_req),
    )


def _infra_bases(b) -> dict[str, dict[str, Any]]:
    exec_pkg = next(
        (
            e
            for e in b.elements
            if e.get("@type") == "Package"
            and e.get("declaredName") == "DE4SDV_ExecutionEnvironments"
            and b.sources.get(e["@id"]) == ls.EXECUTION_ENVIRONMENTS_SOURCE
        ),
        None,
    ) or b.package("DE4SDV_ExecutionEnvironments", source=ls.EXECUTION_ENVIRONMENTS_SOURCE)
    bases: dict[str, dict[str, Any]] = {}
    for name in ("ComputeNode", "OperatingSystem", "ExecutionRuntime", "ExecutionEnvironment"):
        existing = next(
            (
                e
                for e in b.elements
                if e.get("@type") == "PartDefinition"
                and e.get("declaredName") == name
                and b.sources.get(e["@id"]) == ls.EXECUTION_ENVIRONMENTS_SOURCE
            ),
            None,
        )
        bases[name] = existing or b.definition("PartDefinition", name, exec_pkg)
    bases["EngineeringExecutionEnvironment"] = b.definition(
        "PartDefinition",
        "EngineeringExecutionEnvironment",
        exec_pkg,
        specializes=[bases["ExecutionEnvironment"]],
    )
    bases["VehicleTargetExecutionEnvironment"] = b.definition(
        "PartDefinition",
        "VehicleTargetExecutionEnvironment",
        exec_pkg,
        specializes=[bases["ExecutionEnvironment"]],
    )
    return bases


def _build_central_zonal_multilevel_model(
    *,
    allocate_driving_var: bool = True,
    allocate_sensor_slot: bool = True,
    connect_sensor_slot: bool = False,
    leak_into_logical_root: str | None = None,
    leak_sys2_in_vehicle_physical: bool = False,
    add_unrelated_req_subject: bool = False,
    add_orphan_ee_part: bool = False,
    add_unallocated_logical_leaf: bool = False,
) -> tuple[ModelView, dict[str, Any]]:
    """Build a realistic L1/L2 central/zonal living model with zero new kernel anchors."""
    b = cut_method_builder("central-zonal")
    view0 = ModelView(b.elements, _traversal(b), sources=b.sources)
    sys_ctx_def = view0.index.by_id[ls.resolve_system_context_def(view0)]
    sys_ctx_soi = view0.index.by_id[view0.index.feature(sys_ctx_def["@id"], "systemOfInterest")]
    func_req_def = view0.index.by_id[ls.resolve_functional_requirement_def(view0)]

    bases = _infra_bases(b)
    log_anchor = b.kernel_definition("LogicalArchitecture")
    ee_anchor = b.kernel_definition("PhysicalEERealization")
    sw_anchor = b.kernel_definition("PhysicalSoftwareRealization")
    sw_assign_def = b.kernel_definition("SoftwareToNodeAssignment")

    # PLEML metadata defs for 3-root FCFGB testing.
    pleml_pkg = b.package("ProductLineEngineeringModelingLanguage", source=ls.PLEML_LIBRARY_PATH)
    pleml_pkg["declaredShortName"] = "PLEML"
    md_ft = b.definition("MetadataDefinition", "FeatureTreeMetadata", pleml_pkg)
    md_ft["declaredShortName"] = "featureTree"
    md_f = b.definition("MetadataDefinition", "FeatureMetadata", pleml_pkg)
    md_f["declaredShortName"] = "feature"
    md_fc = b.definition("MetadataDefinition", "FeatureConfigurationMetadata", pleml_pkg)
    md_fc["declaredShortName"] = "featureConfiguration"
    md_fcfgb = b.definition("MetadataDefinition", "FeatureConfigurationBinding", pleml_pkg)
    md_fcfgb["declaredShortName"] = "FCFGB"

    # L2 ADAS (with SystemContext, variation part, VariantMembership isComposite=True, sub-assembly EE)
    adas_src = ls.SHARED_ASSETS_PREFIX + "adas-ad/adas.sysml"
    adas_pkg = b.package("DE4SDV_HardeningADAS", source=adas_src)
    stk_def = b.definition("PartDefinition", "SystemsEngineer", adas_pkg, specializes=[b.kernel_definition("Stakeholder")])
    adas_sys_def = b.definition("PartDefinition", "ADASSystem", adas_pkg)
    adas_ctx = b.usage("PartUsage", "adasSystemContext", adas_pkg, typed_by=[sys_ctx_def])
    adas_ctx_soi = b.usage("PartUsage", "adas", adas_ctx, typed_by=[adas_sys_def], membership="FeatureMembership")
    b.relationship("Redefinition", adas_ctx_soi, redefinedFeature=inc_ref(sys_ctx_soi))

    adas_need = b.usage("RequirementUsage", "needBraking", adas_pkg, typed_by=[b.kernel_definition("Need")])
    b.subject(adas_need, adas_sys_def)
    b.stakeholder(adas_need, "se", stk_def)
    b.statement(adas_need)
    b.attribute(adas_need, "source", "Safety", redefines=b.library_feature("source"))
    b.attribute(adas_need, "rationale", "Safety", redefines=b.library_feature("rationale"))
    val_sc = b.usage("OccurrenceUsage", "valBraking", adas_pkg, typed_by=[b.kernel_definition("ValidationPlanningScenario")])
    b.connection(
        "valPlan",
        adas_pkg,
        b.kernel_definition("ValidationPlanningAssociation"),
        [("validatedNeed", adas_need), ("validationScenario", val_sc)],
    )

    req_aebs = b.usage("RequirementUsage", "reqBraking", adas_pkg, typed_by=[func_req_def])
    b.subject(req_aebs, adas_sys_def)
    b.statement(req_aebs)
    b.attribute(req_aebs, "verificationMethod", "test", redefines=b.library_feature("verificationMethod"))
    b.attribute(req_aebs, "successCriteria", "<=100ms", redefines=b.library_feature("successCriteria"))
    b.connection(
        "deriveAEBS",
        adas_pkg,
        b.kernel_definition("DerivesFromNeed"),
        [("need", adas_need), ("derivedRequirement", req_aebs)],
    )

    adas_flow_def = b.definition("ActionDefinition", "ADASFunctionalFlow", adas_pkg)
    act_det = b.usage("ActionUsage", "detectHazard", adas_flow_def, membership="FeatureMembership")
    act_det["isComposite"] = True
    adas_flow = b.usage("ActionUsage", "adasFlow", adas_pkg, typed_by=[adas_flow_def])
    adas_fb = b.definition("PartDefinition", "ADASFunctionalBoundary", adas_pkg, specializes=[adas_sys_def])
    p_adas = b.usage("PerformActionUsage", "perfAdas", adas_fb, membership="FeatureMembership")
    b.relationship("ReferenceSubsetting", p_adas, referencedFeature=inc_ref(adas_flow))

    adas_log_def = b.definition("PartDefinition", "ADASLogicalSystem", adas_pkg, specializes=[adas_sys_def])
    _annotate(b, adas_log_def, log_anchor)
    adas_perc_log = b.usage("PartUsage", "perceptionAndSensing", adas_log_def, membership="FeatureMembership")
    adas_perc_log["isComposite"] = True
    adas_aebs_log = b.usage("PartUsage", "aebs", adas_log_def, membership="FeatureMembership")
    adas_aebs_log["isComposite"] = True
    if add_unallocated_logical_leaf:
        orphan_log = b.usage("PartUsage", "unallocatedLogicalLeaf", adas_log_def, membership="FeatureMembership")
        orphan_log["isComposite"] = True
    _add_real_chained_alloc(b, "reqToDet", adas_pkg, [req_aebs], [adas_flow, act_det])
    _add_real_chained_alloc(b, "detToPerc", adas_pkg, [adas_flow, act_det], [adas_perc_log])
    _add_real_chained_alloc(b, "detToAEBS", adas_pkg, [adas_flow, act_det], [adas_aebs_log])

    sens_ee_def = b.definition("PartDefinition", "PerceptionSensorsEERealization", adas_pkg)
    _annotate(b, sens_ee_def, ee_anchor)
    lidar_u = b.usage("PartUsage", "lidarSensor", sens_ee_def, membership="FeatureMembership")
    lidar_u["isComposite"] = True
    camera_u = b.usage("PartUsage", "cameraSensor", sens_ee_def, membership="FeatureMembership")
    camera_u["isComposite"] = True

    adas_sw_def = b.definition("PartDefinition", "ADASSoftwareRealization", adas_pkg)
    _annotate(b, adas_sw_def, sw_anchor)
    drv_var = b.usage("PartUsage", "drivingApplication", adas_sw_def, membership="FeatureMembership")
    drv_var["isVariation"] = True
    drv_var["isComposite"] = True
    drv_aw = b.usage("PartUsage", "autoware", drv_var, membership="VariantMembership")
    drv_aw["isComposite"] = True
    drv_vp = b.usage("PartUsage", "visionPilot", drv_var, membership="VariantMembership")
    drv_vp["isComposite"] = True
    aebs_sw = b.usage("PartUsage", "aebsCore", adas_sw_def, membership="FeatureMembership")
    aebs_sw["isComposite"] = True
    perc_sw = b.usage("PartUsage", "perceptionPipeline", adas_sw_def, membership="FeatureMembership")
    perc_sw["isComposite"] = True

    # L2 Platform Software
    plat_src = ls.SHARED_ASSETS_PREFIX + "platform-software/platform_software.sysml"
    plat_pkg = b.package("DE4SDV_HardeningPlatSW", source=plat_src)
    plat_sw_def = b.definition("PartDefinition", "PlatformSoftwareRealization", plat_pkg)
    _annotate(b, plat_sw_def, sw_anchor)
    linux_os_def = b.definition("PartDefinition", "LinuxVehicleOS", plat_pkg, specializes=[bases["OperatingSystem"]])
    os_var = b.usage(
        "PartUsage", "osPlatform", plat_sw_def, typed_by=[bases["OperatingSystem"]], membership="FeatureMembership"
    )
    os_var["isVariation"] = True
    os_var["isComposite"] = True
    os_lin = b.usage("PartUsage", "linux", os_var, typed_by=[linux_os_def], membership="VariantMembership")
    os_lin["isComposite"] = True

    # L1 Vehicle (omits SystemContext lazily per ADR 0021; uses CustomSDVLogicalRoot with zero new anchors!)
    veh_sys_pkg = b.package("DE4SDV_HardeningVehSys", source=ls.SHARED_ASSETS_PREFIX + "vehicle/vehicle_system.sysml")
    veh_sys_def = b.definition("PartDefinition", "VehicleSystem", veh_sys_pkg)
    unrelated_def = b.definition("PartDefinition", "UnrelatedWidget", veh_sys_pkg)

    veh_req_pkg = b.package(
        "DE4SDV_HardeningVehReq", source=ls.SHARED_ASSETS_PREFIX + "vehicle/vehicle_requirements.sysml"
    )
    veh_need = b.usage("RequirementUsage", "needVehBraking", veh_req_pkg, typed_by=[b.kernel_definition("Need")])
    b.subject(veh_need, veh_sys_def)
    b.stakeholder(veh_need, "se", stk_def)
    b.statement(veh_need)
    b.attribute(veh_need, "source", "Safety", redefines=b.library_feature("source"))
    b.attribute(veh_need, "rationale", "Safety", redefines=b.library_feature("rationale"))
    veh_val = b.usage("OccurrenceUsage", "valVehBraking", veh_req_pkg, typed_by=[b.kernel_definition("ValidationPlanningScenario")])
    b.connection(
        "valVehPlan",
        veh_req_pkg,
        b.kernel_definition("ValidationPlanningAssociation"),
        [("validatedNeed", veh_need), ("validationScenario", veh_val)],
    )

    veh_req = b.usage("RequirementUsage", "reqVeh", veh_req_pkg, typed_by=[func_req_def])
    b.subject(veh_req, unrelated_def if add_unrelated_req_subject else veh_sys_def)
    b.statement(veh_req)
    b.attribute(veh_req, "verificationMethod", "test", redefines=b.library_feature("verificationMethod"))
    b.attribute(veh_req, "successCriteria", "<=150ms", redefines=b.library_feature("successCriteria"))
    b.connection(
        "deriveVeh",
        veh_req_pkg,
        b.kernel_definition("DerivesFromNeed"),
        [("need", veh_need), ("derivedRequirement", veh_req)],
    )

    veh_fun_pkg = b.package(
        "DE4SDV_HardeningVehFun", source=ls.SHARED_ASSETS_PREFIX + "vehicle/vehicle_functional_architecture.sysml"
    )
    veh_flow_def = b.definition("ActionDefinition", "VehE2EFlow", veh_fun_pkg)
    veh_act = b.usage("ActionUsage", "senseHazard", veh_flow_def, membership="FeatureMembership")
    veh_act["isComposite"] = True
    veh_flow = b.usage("ActionUsage", "vehE2E", veh_fun_pkg, typed_by=[veh_flow_def])
    veh_fb = b.definition("PartDefinition", "VehicleFunctionalBoundary", veh_fun_pkg, specializes=[veh_sys_def])
    p_veh = b.usage("PerformActionUsage", "perfVeh", veh_fb, membership="FeatureMembership")
    b.relationship("ReferenceSubsetting", p_veh, referencedFeature=inc_ref(veh_flow))
    _add_real_chained_alloc(b, "reqVehToSense", veh_fun_pkg, [veh_req], [veh_flow, veh_act])

    veh_log_pkg = b.package(
        "DE4SDV_HardeningVehLog", source=ls.SHARED_ASSETS_PREFIX + "vehicle/vehicle_logical_architecture.sysml"
    )
    veh_log_def = b.definition("PartDefinition", "CustomSDVLogicalRoot", veh_log_pkg, specializes=[veh_sys_def])
    veh_log_adas = b.usage(
        "PartUsage", "adas", veh_log_def, typed_by=[adas_log_def], membership="FeatureMembership"
    )
    veh_log_adas["isComposite"] = True
    if leak_into_logical_root == "compute_node":
        bad = b.usage("PartUsage", "leakedNode", veh_log_def, typed_by=[bases["ComputeNode"]], membership="FeatureMembership")
        bad["isComposite"] = True
    elif leak_into_logical_root == "physical_ee":
        bad = b.usage("PartUsage", "leakedEE", veh_log_def, typed_by=[sens_ee_def], membership="FeatureMembership")
        bad["isComposite"] = True
    veh_log_inst = b.usage("PartUsage", "vehicleLogicalSystem", veh_log_pkg, typed_by=[veh_log_def])
    _add_real_chained_alloc(b, "senseToADAS", veh_log_pkg, [veh_flow, veh_act], [veh_log_inst, veh_log_adas])

    veh_phys_pkg = b.package(
        "DE4SDV_HardeningVehPhys", source=ls.SHARED_ASSETS_PREFIX + "vehicle/vehicle_physical_architecture.sysml"
    )
    veh_cc_def = b.definition("PartDefinition", "VehicleCentralComputer", veh_phys_pkg, specializes=[bases["ComputeNode"]])
    nxp_def = b.definition("PartDefinition", "NXPVehicleComputeCandidate", veh_phys_pkg, specializes=[bases["ComputeNode"]])
    veh_ee_def = b.definition("PartDefinition", "VehicleEERealization", veh_phys_pkg)
    _annotate(b, veh_ee_def, ee_anchor)
    cc_var = b.usage(
        "PartUsage", "centralComputer", veh_ee_def, typed_by=[bases["ComputeNode"]], membership="FeatureMembership"
    )
    cc_var["isVariation"] = True
    cc_var["isComposite"] = True
    cc_hpc = b.usage("PartUsage", "referenceHPC", cc_var, typed_by=[veh_cc_def], membership="VariantMembership")
    cc_hpc["isComposite"] = True
    cc_nxp = b.usage("PartUsage", "nxpVehicleCompute", cc_var, typed_by=[nxp_def], membership="VariantMembership")
    cc_nxp["isComposite"] = True
    sens_slot = b.usage(
        "PartUsage", "perceptionSensors", veh_ee_def, typed_by=[sens_ee_def], membership="FeatureMembership"
    )
    sens_slot["isComposite"] = True
    if connect_sensor_slot:
        conn_def = b.definition("ConnectionDefinition", "SensorBusLink", veh_phys_pkg)
        b.connection("sensorToCentral", veh_ee_def, conn_def, [("src", sens_slot), ("dst", cc_var)])
    if add_orphan_ee_part:
        orphan_ee = b.usage("PartUsage", "orphanBracket", veh_ee_def, membership="FeatureMembership")
        orphan_ee["isComposite"] = True

    veh_phys_def = b.definition("PartDefinition", "VehiclePhysicalSystem", veh_phys_pkg, specializes=[veh_sys_def])
    u_ee = b.usage(
        "PartUsage", "vehicleEERealization", veh_phys_def, typed_by=[veh_ee_def], membership="FeatureMembership"
    )
    u_ee["isComposite"] = True
    u_plat = b.usage(
        "PartUsage", "platformSoftware", veh_phys_def, typed_by=[plat_sw_def], membership="FeatureMembership"
    )
    u_plat["isComposite"] = True
    u_adas_sw = b.usage(
        "PartUsage", "adasSoftware", veh_phys_def, typed_by=[adas_sw_def], membership="FeatureMembership"
    )
    u_adas_sw["isComposite"] = True
    if leak_sys2_in_vehicle_physical:
        leaked_eng = b.usage(
            "PartUsage",
            "leakedBenchHost",
            veh_phys_def,
            typed_by=[bases["EngineeringExecutionEnvironment"]],
            membership="FeatureMembership",
        )
        leaked_eng["isComposite"] = True
    veh_phys_inst = b.usage("PartUsage", "vehiclePhysicalSystem", veh_phys_pkg, typed_by=[veh_phys_def])

    # Package-level SoftwareToNodeAssignment & Logical->Physical allocations (real FeatureChaining).
    _add_real_chained_alloc(
        b, "platformOnCentral", veh_phys_pkg, [veh_phys_inst, u_plat, os_var], [veh_phys_inst, u_ee, cc_var], typed_by=sw_assign_def
    )
    _add_real_chained_alloc(
        b, "adasCoreOnCentral", veh_phys_pkg, [veh_phys_inst, u_adas_sw, aebs_sw], [veh_phys_inst, u_ee, cc_var], typed_by=sw_assign_def
    )
    if allocate_driving_var:
        _add_real_chained_alloc(
            b, "drivingAppOnCentral", veh_phys_pkg, [veh_phys_inst, u_adas_sw, drv_var], [veh_phys_inst, u_ee, cc_var], typed_by=sw_assign_def
        )
    if allocate_sensor_slot:
        _add_real_chained_alloc(
            b, "adasPercToSensors", veh_phys_pkg, [veh_log_inst, veh_log_adas, adas_perc_log], [veh_phys_inst, u_ee, sens_slot]
        )
    _add_real_chained_alloc(
        b, "adasPercToPipe", veh_phys_pkg, [veh_log_inst, veh_log_adas, adas_perc_log], [veh_phys_inst, u_adas_sw, perc_sw]
    )
    _add_real_chained_alloc(
        b, "adasAEBSToCore", veh_phys_pkg, [veh_log_inst, veh_log_adas, adas_aebs_log], [veh_phys_inst, u_adas_sw, aebs_sw]
    )

    # Verification domain
    verif_pkg = b.package("DE4SDV_HardeningVerif", source=ls.SHARED_ASSETS_PREFIX + "verification/vehicle_verification.sysml")
    vc1 = b.usage("VerificationCaseUsage", "vcAEBS", verif_pkg)
    b.objective(vc1, "o1", [req_aebs])
    vc2 = b.usage("VerificationCaseUsage", "vcVeh", verif_pkg)
    b.objective(vc2, "o2", [veh_req])

    # 3-root @PLEML::FCFGB product model (one without @ProductModelProjectionName, one with it)
    fm_pkg = b.package("DE4SDV_HardeningFM", source=ls.FEATURE_MODELS_PREFIX + "sdv_product_line.sysml")
    root_t = b.definition("OccurrenceDefinition", "SDVTree", fm_pkg)
    _annotate(b, root_t, md_ft)
    cfg_pkg = b.package("DE4SDV_HardeningCfg", source=ls.FEATURE_CONFIGS_PREFIX + "aebs3.sysml")
    cfg_u = b.usage("OccurrenceUsage", "aebs3Root", cfg_pkg, typed_by=[root_t])
    _annotate(b, cfg_u, md_fc)
    cfg_u2 = b.usage("OccurrenceUsage", "vp3Root", cfg_pkg, typed_by=[root_t])
    _annotate(b, cfg_u2, md_fc)
    _annotate(b, cfg_u2, b.kernel_definition("ProductModelProjectionName"), attrs={"partDefinitionName": "VisionPilot3Root"})

    prod_pkg = b.package("DE4SDV_AEBS3RootProductModel", source=ls.PRODUCT_MODELS_PREFIX + "aebs_3root.sysml")
    _annotate(b, prod_pkg, md_fcfgb, attrs={"featureConfiguration": "aebs3Root", "featureModel": "SDVFM"})
    b.definition("RequirementDefinition", "AEBS3RootRequirements", prod_pkg)
    b.definition("PartDefinition", "AEBS3Root_VehicleLogicalSystem", prod_pkg, specializes=[veh_log_def])
    b.definition("PartDefinition", "AEBS3Root_VehiclePhysicalSystem", prod_pkg, specializes=[veh_phys_def])

    prod_pkg2 = b.package("DE4SDV_CustomNamedPkg", source=ls.PRODUCT_MODELS_PREFIX + "vp_3root.sysml")
    _annotate(b, prod_pkg2, md_fcfgb, attrs={"featureConfiguration": "vp3Root", "featureModel": "SDVFM"})
    b.definition("RequirementDefinition", "VisionPilot3RootRequirements", prod_pkg2)
    b.definition("PartDefinition", "VisionPilot3Root_VehicleLogicalSystem", prod_pkg2, specializes=[veh_log_def])
    b.definition("PartDefinition", "VisionPilot3Root_VehiclePhysicalSystem", prod_pkg2, specializes=[veh_phys_def])

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={
            rc.COMPUTE_NODE: bases["ComputeNode"]["@id"],
            rc.OPERATING_SYSTEM: bases["OperatingSystem"]["@id"],
            rc.EXECUTION_RUNTIME: bases["ExecutionRuntime"]["@id"],
            rc.EXECUTION_ENVIRONMENT: bases["ExecutionEnvironment"]["@id"],
        },
    )
    return view, {
        "veh_sys_def": veh_sys_def,
        "veh_log_def": veh_log_def,
        "veh_phys_def": veh_phys_def,
        "veh_log_adas": veh_log_adas,
        "veh_act": veh_act,
        "lidar_u": lidar_u,
        "drv_var": drv_var,
        "drv_aw": drv_aw,
        "cc_var": cc_var,
        "cc_hpc": cc_hpc,
    }


# ---------------------------------------------------------------------------
# 1. Structural integration-root detection & M1 purity
# ---------------------------------------------------------------------------


def test_structural_logical_integration_root_detected_and_enforced_with_custom_name():
    """CustomSDVLogicalRoot (no 'VehicleLogicalSystem' name, zero new kernel anchors) is
    detected structurally, passes M1 when clean, and fails M1 when physical parts leak."""
    clean_view, ctx = _build_central_zonal_multilevel_model()
    dom_veh = ls.resolve_domain(clean_view, "vehicle")
    assert ctx["veh_log_def"]["@id"] in rc.structural_logical_integration_roots(
        clean_view, scope=dom_veh.scope_closure
    )
    assert ctx["veh_phys_def"]["@id"] in rc.structural_physical_integration_roots(
        clean_view, scope=dom_veh.scope_closure
    )

    ev_clean = le.evaluate_domain(clean_view, "vehicle", revision=REVISION)
    gm_clean = {g.gate_id: g for g in ev_clean.gates}
    assert gm_clean["logicalArchitecturePurity"].verdict == me.VERDICT_PASS
    assert ev_clean.status()["readiness"] == "READY"
    assert ev_clean.status()["counts"]["blocking"] == 0
    assert ev_clean.status()["counts"]["advisory"] == 0

    for leak in ("compute_node", "physical_ee"):
        bad_view, _ = _build_central_zonal_multilevel_model(leak_into_logical_root=leak)
        ev_bad = le.evaluate_domain(bad_view, "vehicle", revision=REVISION)
        gm_bad = {g.gate_id: g for g in ev_bad.gates}
        assert gm_bad["logicalArchitecturePurity"].verdict == me.VERDICT_FAIL, leak
        assert ev_bad.status()["readiness"] == "BLOCKED", leak


# ---------------------------------------------------------------------------
# 2. Un-gated Phase 8 (M2, compute nodes, SoftwareToNodeAssignment, advisory)
# ---------------------------------------------------------------------------


def test_phase8_ungated_catches_bad_assignment_and_stray_compute_node_without_physical_parts():
    """A domain holding zero anchored #Physical*Realization parts still runs Phase 8
    softwareToNodeAssignmentValid, computeNodeDeclaredInEERealization, and computeNodeDeclaredOnce."""
    b = cut_method_builder("ungated-p8")
    bases = _infra_bases(b)
    ee_a = b.kernel_definition("PhysicalEERealization")
    sw_a = b.kernel_definition("PhysicalSoftwareRealization")
    sw_asgn = b.kernel_definition("SoftwareToNodeAssignment")

    sw_pkg = b.package("DE4SDV_UngatedSW", source=ls.SHARED_ASSETS_PREFIX + "platform-software/sw.sysml")
    sw_def = b.definition("PartDefinition", "PlatformSoftwareRealization", sw_pkg)
    _annotate(b, sw_def, sw_a)
    sw_part = b.usage("PartUsage", "app", sw_def, membership="FeatureMembership")
    sw_part["isComposite"] = True

    ee_pkg = b.package("DE4SDV_UngatedEE", source=ls.SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee.sysml")
    ee_def = b.definition("PartDefinition", "VehicleNetworkEERealization", ee_pkg)
    _annotate(b, ee_def, ee_a)
    ecu_def = b.definition("PartDefinition", "ZonalECU", ee_pkg, specializes=[bases["ComputeNode"]])
    ecu_u = b.usage("PartUsage", "zonalECU", ee_def, typed_by=[ecu_def], membership="FeatureMembership")
    ecu_u["isComposite"] = True

    # vehicle/ holds NO anchored #Physical*Realization parts at all, only a bad package-level
    # SoftwareToNodeAssignment and a stray ComputeNode usage outside #PhysicalEERealization!
    veh_pkg = b.package("DE4SDV_UngatedVeh", source=ls.SHARED_ASSETS_PREFIX + "vehicle/veh_phys.sysml")
    veh_phys = b.definition("PartDefinition", "VehiclePhysicalSystem", veh_pkg)
    stray_cn = b.usage("PartUsage", "strayECU", veh_phys, typed_by=[ecu_def], membership="FeatureMembership")
    stray_cn["isComposite"] = True
    _add_real_chained_alloc(b, "badAsgn", veh_pkg, [sw_part], [sw_part], typed_by=sw_asgn)

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={
            rc.COMPUTE_NODE: bases["ComputeNode"]["@id"],
            rc.OPERATING_SYSTEM: bases["OperatingSystem"]["@id"],
            rc.EXECUTION_RUNTIME: bases["ExecutionRuntime"]["@id"],
            rc.EXECUTION_ENVIRONMENT: bases["ExecutionEnvironment"]["@id"],
        },
    )
    ev_veh = le.evaluate_domain(view, "vehicle", revision=REVISION)
    gm_veh = {g.gate_id: g for g in ev_veh.gates}
    assert "phase8_physicalRealization" in ev_veh.active_phases
    assert gm_veh["softwareToNodeAssignmentValid"].verdict == me.VERDICT_FAIL
    assert gm_veh["computeNodeDeclaredInEERealization"].verdict == me.VERDICT_FAIL
    assert gm_veh["computeNodeDeclaredOnce"].verdict == me.VERDICT_FAIL
    assert gm_veh["computeNodeHasSoftwareAssignment"].verdict == me.VERDICT_FAIL  # advisory
    assert ev_veh.status()["readiness"] == "BLOCKED"

    # Also confirm ee-vehicle-network reports advisory computeNodeHasSoftwareAssignment for unassigned zonalECU.
    ev_ee = le.evaluate_domain(view, "ee-vehicle-network", revision=REVISION)
    gm_ee = {g.gate_id: g for g in ev_ee.gates}
    assert gm_ee["computeNodeHasSoftwareAssignment"].verdict == me.VERDICT_FAIL


def test_phase8_ungated_physical_discipline_purity_catches_conflicting_anchor_on_integration_root():
    """Physical integration root with a conflicting #LogicalArchitecture anchor triggers M2."""
    b = cut_method_builder("ungated-m2")
    bases = _infra_bases(b)
    ee_a = b.kernel_definition("PhysicalEERealization")
    log_a = b.kernel_definition("LogicalArchitecture")

    ee_pkg = b.package("DE4SDV_M2EE", source=ls.SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee.sysml")
    ee_def = b.definition("PartDefinition", "VehicleNetworkEERealization", ee_pkg)
    _annotate(b, ee_def, ee_a)

    veh_pkg = b.package("DE4SDV_M2Veh", source=ls.SHARED_ASSETS_PREFIX + "vehicle/veh.sysml")
    bad_root = b.definition("PartDefinition", "ConflictingPhysicalRoot", veh_pkg)
    _annotate(b, bad_root, log_a)
    _annotate(b, bad_root, ee_a)

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={rc.COMPUTE_NODE: bases["ComputeNode"]["@id"]},
    )
    ev = le.evaluate_domain(view, "vehicle", revision=REVISION)
    gm = {g.gate_id: g for g in ev.gates}
    assert gm["physicalDisciplinePurity"].verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"


# ---------------------------------------------------------------------------
# 3. System 2 isolation directly inside VehiclePhysicalSystem
# ---------------------------------------------------------------------------


def test_system2_isolation_catches_engineering_env_directly_in_vehicle_physical_system():
    """EngineeringExecutionEnvironment composed directly inside unanchored VehiclePhysicalSystem
    is caught as VIOLATED by check_system2_isolation."""
    clean_view, _ = _build_central_zonal_multilevel_model(leak_sys2_in_vehicle_physical=False)
    assert le.check_system2_isolation(clean_view).status == "satisfied"

    leaked_view, _ = _build_central_zonal_multilevel_model(leak_sys2_in_vehicle_physical=True)
    res = le.check_system2_isolation(leaked_view)
    assert res.status == "violated"
    assert any("EngineeringExecutionEnvironment" in d for d in res.diagnostics)


# ---------------------------------------------------------------------------
# 4. L1 logical integration-root slot allocation & non-leaf handling
# ---------------------------------------------------------------------------


def test_l1_logical_integration_slot_recognized_without_false_unallocated_leaf_flag():
    """senseToADAS (Function -> vehicleLogicalSystem.adas) passes allocation validity,
    vehicleLogicalSystem.adas is NOT flagged as an unallocated logical leaf, while a real
    unallocated leaf inside ADASLogicalSystem IS still caught."""
    clean_view, ctx = _build_central_zonal_multilevel_model()
    assert rc.is_logical_element(clean_view, ctx["veh_log_adas"]["@id"])

    ev_veh = le.evaluate_domain(clean_view, "vehicle", revision=REVISION)
    gm_veh = {g.gate_id: g for g in ev_veh.gates}
    assert gm_veh["functionalArchitectureAllocationValid"].verdict == me.VERDICT_PASS
    assert gm_veh["functionAllocatedToLogicalElement"].verdict == me.VERDICT_PASS
    assert "logicalElementAllocatedToPhysicalElement" not in gm_veh

    bad_view, _ = _build_central_zonal_multilevel_model(add_unallocated_logical_leaf=True)
    ev_adas = le.evaluate_domain(bad_view, "adas-ad", revision=REVISION)
    gm_adas = {g.gate_id: g for g in ev_adas.gates}
    assert gm_adas["logicalElementAllocatedToPhysicalElement"].verdict == me.VERDICT_FAIL
    assert ev_adas.status()["readiness"] == "BLOCKED"


# ---------------------------------------------------------------------------
# 5. Lazy black-box <SoI>System discovery
# ---------------------------------------------------------------------------


def test_lazy_absent_system_context_discovers_black_box_soi_and_rejects_unrelated_subject():
    """Omitting SystemContext lazily (ADR 0021) still discovers black-box VehicleSystem,
    making need/requirement subject checks and performed_system_functions pass while
    rejecting unrelated subjects."""
    clean_view, ctx = _build_central_zonal_multilevel_model()
    dom_veh = ls.resolve_domain(clean_view, "vehicle")
    assert ctx["veh_sys_def"]["@id"] in dom_veh.system_of_interest_types
    funcs = rc.performed_system_functions(clean_view, dom_veh.as_increment_scope())
    assert ctx["veh_act"]["@id"] in funcs

    ev_veh = le.evaluate_domain(clean_view, "vehicle", revision=REVISION)
    gm_veh = {g.gate_id: g for g in ev_veh.gates}
    assert gm_veh["needSubjectIsSystemOfInterest"].verdict == me.VERDICT_PASS
    assert gm_veh["requirementSubjectIsSystemOfInterest"].verdict == me.VERDICT_PASS
    assert gm_veh["functionalRequirementAllocatedToFunction"].verdict == me.VERDICT_PASS

    bad_view, _ = _build_central_zonal_multilevel_model(add_unrelated_req_subject=True)
    ev_bad = le.evaluate_domain(bad_view, "vehicle", revision=REVISION)
    gm_bad = {g.gate_id: g for g in ev_bad.gates}
    assert gm_bad["requirementSubjectIsSystemOfInterest"].verdict == me.VERDICT_FAIL


# ---------------------------------------------------------------------------
# 6. Advisory physicalPartEarnsItsPlace: VariantMembership & EE sub-assembly
# ---------------------------------------------------------------------------


def test_physical_part_earns_its_place_handles_variants_and_ee_subassemblies_honestly():
    """VariantMembership children defer to their variation part; composed #PhysicalEERealization
    sub-assembly leaves inherit justification from an allocated or connected sub-assembly slot;
    genuinely unallocated/unconnected parts still fail."""
    # Positive 1: allocated sub-assembly slot + assigned variation drivingApplication
    clean_view, _ = _build_central_zonal_multilevel_model(allocate_driving_var=True, allocate_sensor_slot=True)
    ev_adas = le.evaluate_domain(clean_view, "adas-ad", revision=REVISION)
    gm_adas = {g.gate_id: g for g in ev_adas.gates}
    assert gm_adas["physicalPartEarnsItsPlace"].verdict == me.VERDICT_PASS, gm_adas["physicalPartEarnsItsPlace"].diagnostics
    assert ev_adas.status()["counts"]["advisory"] == 0

    # Positive 2: connected (unallocated) sub-assembly slot still justifies leaves
    conn_view, _ = _build_central_zonal_multilevel_model(
        allocate_driving_var=True, allocate_sensor_slot=False, connect_sensor_slot=True
    )
    ev_conn = le.evaluate_domain(conn_view, "adas-ad", revision=REVISION)
    assert {g.gate_id: g for g in ev_conn.gates}["physicalPartEarnsItsPlace"].verdict == me.VERDICT_PASS

    # Negative 1: unallocated & unassigned variation part drivingApplication STILL fails,
    # while VariantMembership child autoware is NOT flagged independently!
    unassigned_var_view, _ = _build_central_zonal_multilevel_model(allocate_driving_var=False, allocate_sensor_slot=True)
    ev_uv = le.evaluate_domain(unassigned_var_view, "adas-ad", revision=REVISION)
    gate_uv = {g.gate_id: g for g in ev_uv.gates}["physicalPartEarnsItsPlace"]
    assert gate_uv.verdict == me.VERDICT_FAIL
    assert any("drivingApplication" in d for d in gate_uv.diagnostics)
    assert not any("drivingApplication::autoware" in d for d in gate_uv.diagnostics)

    # Negative 2: sub-assembly slot neither allocated nor connected -> lidarSensor/cameraSensor STILL fail!
    orphan_sub_view, _ = _build_central_zonal_multilevel_model(
        allocate_driving_var=True, allocate_sensor_slot=False, connect_sensor_slot=False
    )
    ev_os = le.evaluate_domain(orphan_sub_view, "adas-ad", revision=REVISION)
    gate_os = {g.gate_id: g for g in ev_os.gates}["physicalPartEarnsItsPlace"]
    assert gate_os.verdict == me.VERDICT_FAIL
    assert any("lidarSensor" in d for d in gate_os.diagnostics)

    # Negative 3: unallocated, unconnected orphanBracket directly in top-level VehicleEERealization STILL fails!
    orphan_ee_view, _ = _build_central_zonal_multilevel_model(add_orphan_ee_part=True)
    ev_oe = le.evaluate_domain(orphan_ee_view, "vehicle", revision=REVISION)
    gate_oe = {g.gate_id: g for g in ev_oe.gates}["physicalPartEarnsItsPlace"]
    assert gate_oe.verdict == me.VERDICT_FAIL
    assert any("orphanBracket" in d for d in gate_oe.diagnostics)


# ---------------------------------------------------------------------------
# 7. PLEML 1.1.1: proxyFeature admission, package-level `require` composition,
#    FeatureChaining verify unwrapping, active_requirements leaf filtering,
#    and live SysIDE verification
# ---------------------------------------------------------------------------


def _make_bundle(graph: PlemlGraph, root: Path):
    elements, sources = graph.build()
    documents: dict[str, list[dict[str, Any]]] = {}
    for element in elements:
        documents.setdefault(sources[element["@id"]], []).append(element)
    bundle = build_export_bundle(git_commit="a" * 40, source_documents=documents)
    manifest = []
    for label in sorted(documents):
        data = f"synthetic {label}\n".encode()
        (root / label).parent.mkdir(parents=True, exist_ok=True)
        (root / label).write_bytes(data)
        if label.startswith("model-based-product-line-engineering/feature-models/"):
            authority = "pleml-feature-model"
        elif label.startswith("model-based-product-line-engineering/feature-configurations/"):
            authority = "pleml-feature-configuration"
        else:
            authority = "reviewed"
        manifest.append({"path": label, "authority": authority, "sha256": receipts.sha256(data), "size": len(data)})
    return dataclasses.replace(bundle, source_manifest=tuple(manifest))


def _synthetic_scope_validator(elements, sources):
    named = {
        element.get("declaredName"): element["@id"]
        for element in elements
        if sources.get(element["@id"]) == SCOPE and element.get("@type") == "PartUsage"
    }
    record = {"schema": pleml_eval.SCOPE_SCHEMA, "scope_source": SCOPE}
    for key, names in GOVERNED_SETS.items():
        members = {name: named[name] for name in names}
        if key == "alternatives":
            record["vehicle_platform_integration_mode"] = {"alternatives": members}
        else:
            record[key] = members
    return record


def test_pleml_proxy_admission_active_requirements_leaf_filter_and_require_composition_with_live_syside(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """End-to-end proof of proxyFeature admission, concrete leaf requirement filtering,
    package-level `require` composition, FeatureChaining verify, and live syside check."""
    sens_doc = "model-based-product-line-engineering/feature-models/sensing_tree.sysml"
    plat_doc = "model-based-product-line-engineering/feature-models/platform_tree.sysml"
    root_doc = "model-based-product-line-engineering/feature-models/z_root_tree.sysml"
    veh_req_doc = "textual-notation-of-model/packages/shared-assets/vehicle/vehicle_requirements.sysml"
    adas_req_doc = "textual-notation-of-model/packages/shared-assets/adas-ad/adas_needs_requirements.sysml"
    verif_doc = "textual-notation-of-model/packages/shared-assets/verification/adas_verification.sysml"
    req_kernel_doc = pleml_eval.REQUIREMENTS_KERNEL_SOURCE

    graph = PlemlGraph(model=sens_doc, library=pleml_eval.LIBRARY_SOURCE, assets=veh_req_doc)
    scope = graph.governed_scope(GOVERNED_SETS)

    # Pinned requirements kernel defs (Need, ProblemStatement, EvidenceContract, FunctionalRequirementCandidate)
    rk_pkg = graph.element("Package", req_kernel_doc, declaredName="DE4SDV_RequirementsKernel")
    need_def = graph.own(rk_pkg, "OwningMembership", "RequirementDefinition", member_name="StakeholderNeedCandidate", declaredName="StakeholderNeedCandidate")
    prob_def = graph.own(rk_pkg, "OwningMembership", "RequirementDefinition", member_name="ProblemStatement", declaredName="ProblemStatement")
    evid_def = graph.own(rk_pkg, "OwningMembership", "RequirementDefinition", member_name="EvidenceContract", declaredName="EvidenceContract")
    freq_def = graph.own(rk_pkg, "OwningMembership", "RequirementDefinition", member_name="FunctionalRequirementCandidate", declaredName="FunctionalRequirementCandidate")

    # Domain requirements via package-level `require` composition (`require reqCore; require reqPed;`) + non-requirement decoys!
    adas_pkg = graph.element("Package", adas_req_doc, declaredName="DE4SDV_ReqCompADASReqs")
    # Typed StakeholderNeedCandidate WITH sneaky REQ- shortName -> MUST STILL BE EXCLUDED by kernel lineage!
    need_typed = graph.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="needTyped", declaredName="needTyped", declaredShortName="REQ-SNEAKY-NEED", isVariation=False,
    )
    graph.typed(need_typed, need_def)
    # Untyped NEED-* in synthetic fixture -> MUST ALSO BE EXCLUDED!
    graph.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="needUntyped", declaredName="needUntyped", declaredShortName="NEED-ADAS-001", isVariation=False,
    )
    prob_u = graph.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="probADAS", declaredName="probADAS", isVariation=False,
    )
    graph.typed(prob_u, prob_def)
    sub_evid_def = graph.own(
        adas_pkg, "OwningMembership", "RequirementDefinition",
        member_name="NominalEvidenceContract", declaredName="NominalEvidenceContract", isVariation=False,
    )
    graph.relate(sub_evid_def, "Subclassification", subclassifier=pleml_ref(sub_evid_def), superclassifier=pleml_ref(evid_def))
    evid_u = graph.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="evidContract", declaredName="evidContract", declaredShortName="REQ-EVID-001", isVariation=False,
    )
    graph.typed(evid_u, sub_evid_def)

    # Concrete leaf requirements (package-level, composed via `require`)
    req_core = graph.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqCoreBraking", declaredName="reqCoreBraking", declaredShortName="REQ-ADAS-001", isVariation=False,
    )
    graph.typed(req_core, freq_def)
    req_ped = graph.optional_element(adas_pkg, "reqPedestrianDetection", kind="RequirementUsage", short="REQ-ADAS-002")
    graph.typed(req_ped, freq_def)

    adas_reqs_def = graph.own(
        adas_pkg, "OwningMembership", "RequirementDefinition",
        member_name="ADASRequirements", declaredName="ADASRequirements", isVariation=False,
    )
    # Package-level `require reqCoreBraking;` (name=None) and `require reqPedestrianDetection;` (effective name set, declaredName=None!)
    anon_core = graph.own(adas_reqs_def, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
    graph.relate(
        anon_core, "ReferenceSubsetting",
        referencedFeature=pleml_ref(req_core), subsettedFeature=pleml_ref(req_core),
        general=pleml_ref(req_core), specific=pleml_ref(anon_core), subsettingFeature=pleml_ref(anon_core),
    )
    anon_ped = graph.own(
        adas_reqs_def, "RequirementConstraintMembership", "RequirementUsage",
        name="reqPedestrianDetection", isVariation=False,
    )
    graph.relate(
        anon_ped, "ReferenceSubsetting",
        referencedFeature=pleml_ref(req_ped), subsettedFeature=pleml_ref(req_ped),
        general=pleml_ref(req_ped), specific=pleml_ref(anon_ped), subsettingFeature=pleml_ref(anon_ped),
    )
    adas_reqs_pkg_slot = graph.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="adasRequirements", declaredName="adasRequirements", isVariation=False,
    )
    graph.typed(adas_reqs_pkg_slot, adas_reqs_def)

    veh_req_root = graph.shared_assets(
        "DE4SDV_ReqCompVehicleReqs", "VehicleRequirements", document=veh_req_doc, owner_kind="RequirementDefinition"
    )
    veh_req_slot = graph.own(
        veh_req_root, "RequirementConstraintMembership", "RequirementUsage",
        member_name="adasRequirements", declaredName="adasRequirements", isVariation=False,
    )
    graph.typed(veh_req_slot, adas_reqs_def)

    # Verification cases: direct verify on req_core + FeatureChaining verify on req_ped
    verif_pkg = graph.element("Package", verif_doc, declaredName="DE4SDV_ReqCompVerif")
    graph.verification_case(verif_pkg, "verifyCore", [req_core], short="VC-ADAS-001")
    vc_chained = graph.own(
        verif_pkg, "OwningMembership", "VerificationCaseUsage",
        member_name="verifyPedChained", declaredName="verifyPedChained", declaredShortName="VC-ADAS-002",
    )
    _add_chained_verify(graph, vc_chained, adas_reqs_pkg_slot, req_ped)

    # Multi-tree PLEML with proxyFeature pointing to authoritative feature in sensing tree!
    sens_tree = graph.tree_definition("SensingTree", short="PL-SENS")
    f_cam = graph.feature(sens_tree, "camera", (0, 1), short="F-SENS-CAM")
    f_ped = graph.feature(sens_tree, "pedestrian", (0, 1), short="F-CAP-PED")

    graph.model_document(plat_doc, "DE4SDV_PlatFM")
    plat_tree = graph.tree_definition("PlatTree", short="PL-PLAT")
    f_mw = graph.feature(plat_tree, "middleware", (1, 1), short="F-PLAT-MW")
    f_none = graph.feature(plat_tree, "noMiddleware", (0, 1), subsets=f_mw, short="F-PLAT-MW-NONE")
    f_score = graph.feature(plat_tree, "eclipseSCORE", (0, 1), subsets=f_mw, short="F-PLAT-MW-SCORE")
    f_cam_proxy = graph.feature(plat_tree, "cameraProxy", (0, 1), short="F-PROXY-CAM")
    graph.external_representation(f_cam_proxy, "F-SENS-CAM")

    graph.model_document(root_doc, "DE4SDV_RootFM")
    root_tree = graph.tree_definition("RootTree", short="PL-ROOT")
    s_sens = graph.composed_subtree(root_tree, "sensing", sens_tree, (1, 1), short="F-SENSING")
    s_plat = graph.composed_subtree(root_tree, "platform", plat_tree, (1, 1), short="F-PLATFORM")
    fm = graph.feature_model("RootFM", tree_definition=root_tree)
    graph.kernel_record(
        fm, "projection",
        {"packageName": "DE4SDV_ReqCompVehicleReqs", "ownerName": "VehicleRequirements", "label": "vehicle-requirements"},
    )
    graph.binding(req_ped, f_ped, name="pedReqBinding")

    # Authoritative features carry correspondences; proxy cameraProxy deliberately has NONE!
    graph.correspondence(f_none, scope["standalone"])
    graph.correspondence(f_score, scope["eclipseSCORE"])
    graph.correspondence(f_cam, scope["currentSensingBaseline"])
    graph.correspondence(f_ped, scope["expandedAEBSCapabilityVariability"])  # deferred -> not admitted when on

    def add_cfg(name: str, *, mw_f: str, cam_on: bool, cam_proxy_on: bool, ped_on: bool, proj_name: str | None = None):
        cfg = graph.configuration(fm, name, root_tree, projection_name=proj_name, description=f"Config {name}.")
        ss = graph.setting(cfg, s_sens, (1, 1))
        graph.setting(ss, f_cam, (1, 1) if cam_on else (0, 0))
        graph.setting(ss, f_ped, (1, 1) if ped_on else (0, 0))
        ps = graph.setting(cfg, s_plat, (1, 1))
        graph.setting(ps, f_mw, (1, 1), [mw_f])
        graph.setting(ps, mw_f, (1, 1))
        graph.setting(ps, f_cam_proxy, (1, 1) if cam_proxy_on else (0, 0))
        return cfg

    add_cfg("admittedStandalone", mw_f=f_none, cam_on=True, cam_proxy_on=True, ped_on=False, proj_name="ReqCompStandalone")
    add_cfg("candidatePedOn", mw_f=f_none, cam_on=True, cam_proxy_on=True, ped_on=True, proj_name="ReqCompPedOn")
    add_cfg("proxyMismatch", mw_f=f_none, cam_on=True, cam_proxy_on=False, ped_on=False)

    report = graph.evaluate()
    fm_rep = report["feature_models"][0]
    assert fm_rep["integrity_errors"] == []
    by_cfg = {c["configuration"]: c for c in fm_rep["configurations"]}

    # Resolved proxy delegation: admittedStandalone is valid AND admitted=True despite cameraProxy having no correspondence!
    c_ok = by_cfg["admittedStandalone"]
    assert c_ok["valid"] is True
    assert c_ok["admission"]["admitted"] is True, c_ok["admission"]
    assert c_ok["admission"]["alternative"] == "standalone"

    # Negative proxy check: deferred authoritative feature (ped) STILL blocks admission!
    c_ped = by_cfg["candidatePedOn"]
    assert c_ped["valid"] is True
    assert c_ped["admission"]["admitted"] is False

    # Negative proxy check: proxy/authoritative mismatch STILL fails validity!
    assert by_cfg["proxyMismatch"]["valid"] is False
    assert any(r["code"] == "proxy-mismatch" for r in by_cfg["proxyMismatch"]["reasons"])

    # Concrete leaf filter: active_requirements contains ONLY concrete named leaf RequirementUsages!
    ok_req_ids = [r["short_name"] or r["name"] for r in c_ok["active_requirements"]]
    assert ok_req_ids == ["REQ-ADAS-001"], ok_req_ids
    ped_req_ids = [r["short_name"] or r["name"] for r in c_ped["active_requirements"]]
    assert ped_req_ids == ["REQ-ADAS-001", "REQ-ADAS-002"], ped_req_ids

    # Package-level require composition: optional_resolutions emits exact nested path ["adasRequirements", "reqPedestrianDetection"]!
    assert c_ok["optional_resolutions"] == [
        {
            "element_id": req_ped,
            "name": "reqPedestrianDetection",
            "kind": "RequirementUsage",
            "path": ["adasRequirements", "reqPedestrianDetection"],
            "path_kinds": ["RequirementUsage", "RequirementUsage"],
            "projection_owner": "DE4SDV_ReqCompVehicleReqs::VehicleRequirements",
            "multiplicity": 0,
            "active": False,
            "binding": "pedReqBinding",
        }
    ]
    assert c_ped["optional_resolutions"][0]["multiplicity"] == 1
    assert c_ped["optional_resolutions"][0]["active"] is True

    # Chained verify unwrapping: FeatureChaining verify deactivates VC-ADAS-002 when ped is off and names reqPedestrianDetection when on!
    assert [v["short_name"] for v in c_ok["active_verification_cases"]] == ["VC-ADAS-001"]
    ped_vcs = {v["short_name"]: v["verified_requirements"] for v in c_ped["active_verification_cases"]}
    assert ped_vcs == {"VC-ADAS-001": ["reqCoreBraking"], "VC-ADAS-002": ["reqPedestrianDetection"]}

    # Generate @PLEML::FCFGB product models via tools/configure_variant.py & validate live under SysIDE 0.10.3!
    tree_root = tmp_path / "tree"
    rec_out = tmp_path / "receipts"
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))
    written = pleml_cli.write_receipts(_make_bundle(graph, tree_root), rec_out, serializer=SERIALIZER, source_root=tree_root)
    assert written["failures"] == []
    (rec_path,) = written["receipts"]

    rec1, mod1, cfg1, w1, assets1 = configurator.load_receipt_configuration(rec_path, "admittedStandalone", root=tree_root)
    rendered_off = configurator.receipt_projection(rec_path, rec1, mod1, cfg1, w1, assets1, root=tree_root)
    assert "requirement :>> adasRequirements {" in rendered_off
    assert "requirement :>> reqPedestrianDetection[0];" in rendered_off
    assert "REQ-ADAS-001 (core)" in rendered_off
    assert "NEED-ADAS-001" not in rendered_off
    assert "REQ-SNEAKY-NEED" not in rendered_off
    assert "REQ-EVID-001" not in rendered_off

    rec2, mod2, cfg2, w2, assets2 = configurator.load_receipt_configuration(rec_path, "candidatePedOn", root=tree_root)
    rendered_on = configurator.receipt_projection(rec_path, rec2, mod2, cfg2, w2, assets2, root=tree_root)
    assert "requirement :>> reqPedestrianDetection[1];" in rendered_on
    assert "REQ-ADAS-002 (direct)" in rendered_on

    syside_bin = shutil.which("syside") or (
        str(Path.home() / ".local/bin/syside") if (Path.home() / ".local/bin/syside").is_file() else None
    )
    pleml_lib = ROOT / pleml_package.LIBRARY_PATH
    if syside_bin and pleml_lib.is_file():
        shared_sysml = tmp_path / "reqcomp_shared.sysml"
        shared_sysml.write_text(
            "package DE4SDV_ReqCompADASReqs {\n"
            "  requirement <'REQ-ADAS-001'> reqCoreBraking;\n"
            "  requirement <'REQ-ADAS-002'> reqPedestrianDetection[0..1];\n"
            "  requirement def ADASRequirements {\n"
            "    require reqCoreBraking;\n"
            "    require reqPedestrianDetection;\n"
            "  }\n"
            "}\n"
            "package DE4SDV_ReqCompVehicleReqs {\n"
            "  private import DE4SDV_ReqCompADASReqs::ADASRequirements;\n"
            "  requirement def VehicleRequirements {\n"
            "    requirement adasRequirements : ADASRequirements;\n"
            "  }\n"
            "}\n",
            encoding="utf-8",
        )
        prod_off = tmp_path / "reqcomp_off.sysml"
        prod_on = tmp_path / "reqcomp_on.sysml"
        prod_off.write_text(rendered_off + "\n", encoding="utf-8")
        prod_on.write_text(rendered_on + "\n", encoding="utf-8")
        chk = subprocess.run(
            [syside_bin, "check", "--warnings-as-errors", str(pleml_lib), str(shared_sysml), str(prod_off), str(prod_on)],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        assert chk.returncode == 0, f"syside check failed:\n{chk.stdout}\n{chk.stderr}"


# ---------------------------------------------------------------------------
# 8. 3-root @PLEML::FCFGB resolve_product, Naming Registry & Docs
# ---------------------------------------------------------------------------


def test_resolve_product_handles_3root_fcfgb_with_and_without_projection_name_metadata():
    """resolve_product resolves 3-root @PLEML::FCFGB products cleanly by projection name,
    both when @ProductModelProjectionName is present and via DE4SDV_<Name>ProductModel."""
    view, _ = _build_central_zonal_multilevel_model()

    r1 = ls.resolve_product(view, "AEBS3Root")
    assert r1.resolved is True
    assert r1.binding_mode == ls.BINDING_MODE_FCFGB
    assert r1.projection_name == "AEBS3Root"
    assert r1.configuration_name == "aebs3Root"

    r2 = ls.resolve_product(view, "VisionPilot3Root")
    assert r2.resolved is True
    assert r2.binding_mode == ls.BINDING_MODE_FCFGB
    assert r2.projection_name == "VisionPilot3Root"
    assert r2.configuration_name == "vp3Root"

    r_missing = ls.resolve_product(view, "NonExistentProduct")
    assert r_missing.resolved is False


def test_registered_subjects_and_generalized_integration_root_naming_lint():
    """VEHICLE, ADAS, and PLATFORM are registered; generalized integration-root naming lint
    catches bad parts inside arbitrary structural logical and physical integration roots."""
    for subj in ("VEHICLE", "ADAS", "PLATFORM"):
        assert subj in cn.REGISTERED_SUBJECTS
        assert cn.check_identifier_tokens_in_text(f"requirement <'REQ-{subj}-001'> r;\n", "x.sysml", ".sysml") == []
        assert cn.check_identifier_tokens_in_text(f"requirement <'NEED-{subj}-001'> n;\n", "x.sysml", ".sysml") == []
        assert cn.check_identifier_tokens_in_text(f"verification <'VC-{subj}-001'> v;\n", "x.sysml", ".sysml") == []
        assert cn.check_identifier_tokens_in_text(f"id: {subj}-CONFIG-001\n", "x.yaml", ".yaml") == []

    bad_custom_logical = """
    package DE4SDV_CustomLogical {
      part def CustomSDVLogicalRoot {
        part adas : ADASLogicalSystem;
        part badNode : ComputeHardwareUnit;
      }
    }
    """
    log_errs = cn.check_shared_assets_architecture_names_in_text(bad_custom_logical, "custom.sysml")
    assert any("CustomSDVLogicalRoot" in e and "badNode" in e and "hardware" in e for e in log_errs), log_errs

    bad_custom_physical = """
    package DE4SDV_CustomPhysical {
      part def CustomSDVPhysicalRoot {
        part ee : VehicleEERealization;
        part wrongSlot : DomainPhysicalSystem;
      }
    }
    """
    phys_errs = cn.check_shared_assets_architecture_names_in_text(bad_custom_physical, "custom.sysml")
    assert any("CustomSDVPhysicalRoot" in e and "DomainPhysicalSystem" in e for e in phys_errs), phys_errs


def test_adr0030_amendment_and_kernel_workflow_doc_hygiene():
    """Keep the project matrix distinct from SAF's viewpoint grid."""
    adr = (
        ROOT / "docs/architecture-decisions/0030-adopt-vehicle-reference-logical-and-physical-decomposition.md"
    ).read_text(encoding="utf-8")
    for required in (
        "Central/Zonal Physical Architecture",
        "centralCompute",
        "zonalCompute",
        "package-level `require` composition",
        "platform-software/",
        "Structural integration-root detection",
        "VehicleEERealization",
    ):
        assert required in adr, f"ADR 0030 missing expected amendment wording: {required!r}"
    # Accepted decisions keep their original wording. Check the dated clarification, not the historical record.
    clarification = adr.partition("### Viewpoint selection and decomposition")[2].split("\n## ", 1)[0]
    assert "Engineering questions × decomposition levels" in clarification
    assert "SAF domains × aspects" in clarification
    assert not re.search(r"layers\s*×\s*levels|horizontal abstraction layers", clarification, re.I)

    wf = (
        ROOT / "textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml"
    ).read_text(encoding="utf-8")
    assert "VehicleLogicalSystem" not in wf
    assert "No `#LogicalArchitecture` root or logical integration root composes execution infrastructure" in wf


def test_standalone_part_usage_logical_integration_root_and_variant_direct_non_orphan_check():
    """Standalone PartUsage structural logical integration root (no PartDefinition wrapper) is
    caught by M1 when leaking ComputeNode; direct physicalPartNonOrphan call on VariantMembership
    child delegates to its enclosing variation part."""
    b = cut_method_builder("standalone-usage-root")
    bases = _infra_bases(b)
    log_a = b.kernel_definition("LogicalArchitecture")

    adas_pkg = b.package("DE4SDV_UsageADAS", source=ls.SHARED_ASSETS_PREFIX + "adas-ad/adas.sysml")
    adas_log = b.definition("PartDefinition", "ADASLogicalSystem", adas_pkg)
    _annotate(b, adas_log, log_a)
    leaf = b.usage("PartUsage", "aebs", adas_log, membership="FeatureMembership")
    leaf["isComposite"] = True

    veh_pkg = b.package("DE4SDV_UsageVeh", source=ls.SHARED_ASSETS_PREFIX + "vehicle/veh.sysml")
    standalone_root = b.usage("PartUsage", "customLogicalUsageRoot", veh_pkg)
    standalone_root["isComposite"] = True
    slot = b.usage("PartUsage", "adas", standalone_root, typed_by=[adas_log], membership="FeatureMembership")
    slot["isComposite"] = True
    bad = b.usage("PartUsage", "badCompute", standalone_root, typed_by=[bases["ComputeNode"]], membership="FeatureMembership")
    bad["isComposite"] = True

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={rc.COMPUTE_NODE: bases["ComputeNode"]["@id"]},
    )
    ev = le.evaluate_domain(view, "vehicle", revision=REVISION)
    gm = {g.gate_id: g for g in ev.gates}
    assert gm["logicalArchitecturePurity"].verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"

    # Direct physicalPartNonOrphan on VariantMembership child delegates to enclosing variation part.
    from de4sdv.semantic.method_checks import NAMED_CHECKS

    justified_view, ctx_ok = _build_central_zonal_multilevel_model(allocate_driving_var=True)
    dom_ok = ls.resolve_domain(justified_view, "adas-ad").as_increment_scope()
    assert NAMED_CHECKS["physicalPartNonOrphan"](justified_view, dom_ok, ctx_ok["drv_aw"]["@id"]).status == "satisfied"

    orphan_view, ctx_bad = _build_central_zonal_multilevel_model(allocate_driving_var=False)
    dom_bad = ls.resolve_domain(orphan_view, "adas-ad").as_increment_scope()
    assert NAMED_CHECKS["physicalPartNonOrphan"](orphan_view, dom_bad, ctx_bad["drv_aw"]["@id"]).status == "violated"


def test_require_composition_ambiguous_duplicate_require_refused():
    """Binding an optional package-level requirement referenced via `require` along two distinct
    paths under VehicleRequirements is refused with an ambiguous-projection-path PlemlShapeError."""
    cap_doc = "model-based-product-line-engineering/feature-models/ambig_require_comp.sysml"
    veh_req_doc = "textual-notation-of-model/packages/shared-assets/vehicle/veh_reqs.sysml"
    adas_req_doc = "textual-notation-of-model/packages/shared-assets/adas-ad/adas_reqs.sysml"

    g = PlemlGraph(model=cap_doc, library=pleml_eval.LIBRARY_SOURCE, assets=veh_req_doc)
    t = g.tree_definition("AmbigTree", short="PL-AMBIG")
    f_opt = g.feature(t, "opt", (0, 1), short="F-AMBIG-OPT")
    pkg = g.element("Package", adas_req_doc, declaredName="DE4SDV_AmbigReqs")
    req_opt = g.optional_element(pkg, "reqSharedOpt", kind="RequirementUsage", short="REQ-EXAMPLE-501")

    def make_container(name: str):
        cdef = g.own(pkg, "OwningMembership", "RequirementDefinition", member_name=name, declaredName=name, isVariation=False)
        anon = g.own(cdef, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
        g.relate(
            anon, "ReferenceSubsetting",
            referencedFeature=pleml_ref(req_opt), subsettedFeature=pleml_ref(req_opt),
            general=pleml_ref(req_opt), specific=pleml_ref(anon), subsettingFeature=pleml_ref(anon),
        )
        return cdef

    c1 = make_container("ContainerOne")
    c2 = make_container("ContainerTwo")
    veh_root = g.shared_assets("DE4SDV_AmbigVehReqs", "VehicleRequirements", document=veh_req_doc, owner_kind="RequirementDefinition")
    for slot_name, cdef in (("slotOne", c1), ("slotTwo", c2)):
        slot = g.own(veh_root, "RequirementConstraintMembership", "RequirementUsage", member_name=slot_name, declaredName=slot_name, isVariation=False)
        g.typed(slot, cdef)

    fm = g.feature_model("AmbigFM", tree_definition=t)
    g.kernel_record(fm, "projection", {"packageName": "DE4SDV_AmbigVehReqs", "ownerName": "VehicleRequirements", "label": "reqs"})
    g.binding(req_opt, f_opt, name="ambigOptBinding")
    cfg = g.configuration(fm, "ambigCfg", t)
    g.setting(cfg, f_opt, (1, 1))

    with pytest.raises(pleml_eval.PlemlShapeError, match="ambiguously reachable"):
        g.evaluate()


# ---------------------------------------------------------------------------
# 9. Adversarial edge-case regression guards
# ---------------------------------------------------------------------------


def test_system_context_and_sys2_bench_never_misclassified_as_integration_roots():
    """SystemContext, OperationalContext, EngineeringExecutionEnvironment (System 2), and
    product-model projections must never be misclassified as System 1 integration roots in
    either relation_checks or scripts/check_naming.py."""
    b = cut_method_builder("ctx-not-int-root")
    view0 = ModelView(b.elements, _traversal(b), sources=b.sources)
    sys_ctx_def = view0.index.by_id[ls.resolve_system_context_def(view0)]
    sys_ctx_soi = view0.index.by_id[view0.index.feature(sys_ctx_def["@id"], "systemOfInterest")]
    bases = _infra_bases(b)
    log_a = b.kernel_definition("LogicalArchitecture")
    sw_a = b.kernel_definition("PhysicalSoftwareRealization")

    adas_src = ls.SHARED_ASSETS_PREFIX + "adas-ad/ctx_probe.sysml"
    pkg = b.package("DE4SDV_CtxProbe", source=adas_src)
    log_def = b.definition("PartDefinition", "ProbeLogicalSystem", pkg)
    _annotate(b, log_def, log_a)
    leaf = b.usage("PartUsage", "detector", log_def, membership="FeatureMembership")
    leaf["isComposite"] = True

    ctx_def = b.definition("PartDefinition", "ProbeSystemContext", pkg, specializes=[sys_ctx_def])
    ctx_soi = b.usage("PartUsage", "soi", ctx_def, typed_by=[log_def], membership="FeatureMembership")
    ctx_soi["isComposite"] = True
    b.relationship("Redefinition", ctx_soi, redefinedFeature=inc_ref(sys_ctx_soi))
    ext_host = b.usage("PartUsage", "externalTestHost", ctx_def, typed_by=[bases["ComputeNode"]], membership="FeatureMembership")
    ext_host["isComposite"] = True

    sw_def = b.definition("PartDefinition", "ProbeSoftwareRealization", pkg)
    _annotate(b, sw_def, sw_a)
    sw_leaf = b.usage("PartUsage", "app", sw_def, membership="FeatureMembership")
    sw_leaf["isComposite"] = True

    verif_pkg = b.package("DE4SDV_VerifProbe", source=ls.SHARED_ASSETS_PREFIX + "verification/verif_probe.sysml")
    bench_def = b.definition("PartDefinition", "ProbeSimBench", verif_pkg, specializes=[bases["EngineeringExecutionEnvironment"]])
    bench_dut = b.usage("PartUsage", "dut", bench_def, typed_by=[sw_def], membership="FeatureMembership")
    bench_dut["isComposite"] = True

    prod_pkg = b.package("DE4SDV_ProdProj", source=ls.PRODUCT_MODELS_PREFIX + "prod_proj.sysml")
    prod_def = b.definition("PartDefinition", "ProdLogicalProj", prod_pkg)
    prod_slot = b.usage("PartUsage", "adas", prod_def, typed_by=[log_def], membership="FeatureMembership")
    prod_slot["isComposite"] = True

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={
            rc.COMPUTE_NODE: bases["ComputeNode"]["@id"],
            rc.OPERATING_SYSTEM: bases["OperatingSystem"]["@id"],
            rc.EXECUTION_RUNTIME: bases["ExecutionRuntime"]["@id"],
            rc.EXECUTION_ENVIRONMENT: bases["ExecutionEnvironment"]["@id"],
        },
    )
    assert ctx_def["@id"] not in rc.structural_logical_integration_roots(view)
    assert prod_def["@id"] not in rc.structural_logical_integration_roots(view)
    assert bench_def["@id"] not in rc.structural_physical_integration_roots(view)

    ev_adas = le.evaluate_domain(view, "adas-ad", revision=REVISION)
    gm_adas = {g.gate_id: g for g in ev_adas.gates}
    assert gm_adas["logicalArchitecturePurity"].verdict == me.VERDICT_PASS, gm_adas["logicalArchitecturePurity"].diagnostics

    # Naming lint must likewise skip SystemContext and System 2 benches while still catching System 1 leaks.
    ctx_sysml = """
    package DE4SDV_ADASContext {
      part def ADASSystemContext :> SystemContext {
        part adas : ADASLogicalSystem :>> systemOfInterest;
        part externalHost : VehicleTargetExecutionEnvironment;
      }
    }
    """
    assert cn.check_shared_assets_architecture_names_in_text(ctx_sysml, "shared-assets/adas-ad/adas_context.sysml") == []

    verif_sysml = """
    package DE4SDV_ADASVerif {
      part def ADASSimBench :> EngineeringExecutionEnvironment {
        part dut : ADASSoftwareRealization;
        part host : BenchPhysicalSystem;
      }
    }
    """
    assert cn.check_shared_assets_architecture_names_in_text(verif_sysml, "shared-assets/verification/adas_verif.sysml") == []


def test_lazy_soi_fallback_excludes_external_actors_and_supports_phase6_only_domain():
    """Omitting SystemContext lazily must never promote an external actor with PerformActionUsage
    (such as Driver) into system_of_interest_types or performed_system_functions, while still
    discovering VehicleSystem in a Phase 6-only domain before Phase 7/8 exists."""
    # Case 1: Phase 7 exists alongside an external actor Driver performing an action.
    b = cut_method_builder("lazy-soi-driver")
    bases = _infra_bases(b)
    log_a = b.kernel_definition("LogicalArchitecture")
    veh_src = ls.SHARED_ASSETS_PREFIX + "vehicle/veh.sysml"
    pkg = b.package("DE4SDV_LazyDriverVeh", source=veh_src)
    veh_sys = b.definition("PartDefinition", "VehicleSystem", pkg)
    veh_log = b.definition("PartDefinition", "VehicleLogicalSystem", pkg, specializes=[veh_sys])
    _annotate(b, veh_log, log_a)
    leaf = b.usage("PartUsage", "brain", veh_log, membership="FeatureMembership")
    leaf["isComposite"] = True
    driver_def = b.definition("PartDefinition", "Driver", pkg)
    drv_act = b.usage("ActionUsage", "driverPressesBrake", pkg)
    drv_act["isComposite"] = True
    p_drv = b.usage("PerformActionUsage", "perfDriver", driver_def, membership="FeatureMembership")
    b.relationship("ReferenceSubsetting", p_drv, referencedFeature=inc_ref(drv_act))
    need_driver = b.usage("RequirementUsage", "needDriver", pkg, typed_by=[b.kernel_definition("Need")])
    b.subject(need_driver, driver_def)

    view = ModelView(b.elements, _traversal(b), sources=b.sources, library_bindings={rc.COMPUTE_NODE: bases["ComputeNode"]["@id"]})
    dom = ls.resolve_domain(view, "vehicle")
    assert veh_sys["@id"] in dom.system_of_interest_types
    assert driver_def["@id"] not in dom.system_of_interest_types
    assert drv_act["@id"] not in rc.performed_system_functions(view, dom.as_increment_scope())
    from de4sdv.semantic.method_checks import NAMED_CHECKS

    assert NAMED_CHECKS["subjectIsSystemOfInterest"](view, dom.as_increment_scope(), need_driver["@id"]).status == "violated"

    # Case 2: Phase 6-only domain (no SystemContext, no Phase 7/8) with FunctionalBoundary :> VehicleSystem + Driver.
    b6 = cut_method_builder("lazy-soi-p6only")
    veh6_src = ls.SHARED_ASSETS_PREFIX + "vehicle/veh_p6.sysml"
    pkg6 = b6.package("DE4SDV_LazyP6Veh", source=veh6_src)
    veh6_sys = b6.definition("PartDefinition", "VehicleSystem", pkg6)
    veh6_fb = b6.definition("PartDefinition", "VehicleFunctionalBoundary", pkg6, specializes=[veh6_sys])
    sys_act = b6.usage("ActionUsage", "senseHazard", pkg6)
    sys_act["isComposite"] = True
    p_sys = b6.usage("PerformActionUsage", "perfSys", veh6_fb, membership="FeatureMembership")
    b6.relationship("ReferenceSubsetting", p_sys, referencedFeature=inc_ref(sys_act))
    drv6 = b6.definition("PartDefinition", "Driver", pkg6)
    drv6_act = b6.usage("ActionUsage", "pressBrake", pkg6)
    drv6_act["isComposite"] = True
    p_drv6 = b6.usage("PerformActionUsage", "perfDrv6", drv6, membership="FeatureMembership")
    b6.relationship("ReferenceSubsetting", p_drv6, referencedFeature=inc_ref(drv6_act))

    view6 = ModelView(b6.elements, _traversal(b6), sources=b6.sources)
    dom6 = ls.resolve_domain(view6, "vehicle")
    assert veh6_sys["@id"] in dom6.system_of_interest_types
    assert veh6_fb["@id"] in dom6.system_of_interest_types
    assert drv6["@id"] not in dom6.system_of_interest_types
    funcs6 = rc.performed_system_functions(view6, dom6.as_increment_scope())
    assert sys_act["@id"] in funcs6
    assert drv6_act["@id"] not in funcs6


def test_physical_part_non_orphan_variant_children_nested_ee_and_direct_physical_root_subassembly():
    """physicalPartNonOrphan aggregates justification across VariantMembership children of a
    variation part, inherits recursively through 2-level nested #PhysicalEERealization
    sub-assemblies, and supports #PhysicalEERealization sub-assemblies directly inside a
    structural physical integration root while still rejecting genuinely orphan sub-assemblies."""
    from de4sdv.semantic.method_checks import NAMED_CHECKS

    b = cut_method_builder("non-orphan-edge")
    bases = _infra_bases(b)
    log_a = b.kernel_definition("LogicalArchitecture")
    ee_a = b.kernel_definition("PhysicalEERealization")
    sw_a = b.kernel_definition("PhysicalSoftwareRealization")
    sw_asgn = b.kernel_definition("SoftwareToNodeAssignment")

    adas_pkg = b.package("DE4SDV_EdgeADAS", source=ls.SHARED_ASSETS_PREFIX + "adas-ad/edge.sysml")
    log_def = b.definition("PartDefinition", "EdgeLogicalSystem", adas_pkg)
    _annotate(b, log_def, log_a)
    l_sens = b.usage("PartUsage", "sensing", log_def, membership="FeatureMembership")
    l_sens["isComposite"] = True

    # 2-level nested EE sub-assembly: VehicleEE -> adasSensors -> frontSensors -> lidar
    front_ee = b.definition("PartDefinition", "FrontSensorsEERealization", adas_pkg)
    _annotate(b, front_ee, ee_a)
    lidar = b.usage("PartUsage", "lidar", front_ee, membership="FeatureMembership")
    lidar["isComposite"] = True

    adas_ee = b.definition("PartDefinition", "ADASSensorsEERealization", adas_pkg)
    _annotate(b, adas_ee, ee_a)
    front_slot = b.usage("PartUsage", "frontSensors", adas_ee, typed_by=[front_ee], membership="FeatureMembership")
    front_slot["isComposite"] = True

    # Direct-in-VehiclePhysicalSystem EE sub-assemblies (one allocated, one orphan)
    direct_ee = b.definition("PartDefinition", "DirectSensorsEERealization", adas_pkg)
    _annotate(b, direct_ee, ee_a)
    radar = b.usage("PartUsage", "radar", direct_ee, membership="FeatureMembership")
    radar["isComposite"] = True

    orphan_sub_ee = b.definition("PartDefinition", "OrphanSensorsEERealization", adas_pkg)
    _annotate(b, orphan_sub_ee, ee_a)
    orphan_cam = b.usage("PartUsage", "orphanCam", orphan_sub_ee, membership="FeatureMembership")
    orphan_cam["isComposite"] = True

    # Variation part whose VariantMembership child holds the SoftwareToNodeAssignment
    sw_def = b.definition("PartDefinition", "EdgeSoftwareRealization", adas_pkg)
    _annotate(b, sw_def, sw_a)
    app_var = b.usage("PartUsage", "drivingApp", sw_def, membership="FeatureMembership")
    app_var["isVariation"] = True
    app_var["isComposite"] = True
    app_aw = b.usage("PartUsage", "autoware", app_var, membership="VariantMembership")
    app_aw["isComposite"] = True

    veh_pkg = b.package("DE4SDV_EdgeVeh", source=ls.SHARED_ASSETS_PREFIX + "vehicle/edge_veh.sysml")
    veh_ee = b.definition("PartDefinition", "VehicleEERealization", veh_pkg)
    _annotate(b, veh_ee, ee_a)
    ecu_def = b.definition("PartDefinition", "HPC", veh_pkg, specializes=[bases["ComputeNode"]])
    cc_var = b.usage("PartUsage", "centralComputer", veh_ee, typed_by=[bases["ComputeNode"]], membership="FeatureMembership")
    cc_var["isVariation"] = True
    cc_var["isComposite"] = True
    cc_hpc = b.usage("PartUsage", "hpc", cc_var, typed_by=[ecu_def], membership="VariantMembership")
    cc_hpc["isComposite"] = True
    adas_slot = b.usage("PartUsage", "adasSensors", veh_ee, typed_by=[adas_ee], membership="FeatureMembership")
    adas_slot["isComposite"] = True

    veh_phys = b.definition("PartDefinition", "VehiclePhysicalSystem", veh_pkg)
    u_ee = b.usage("PartUsage", "ee", veh_phys, typed_by=[veh_ee], membership="FeatureMembership")
    u_ee["isComposite"] = True
    direct_slot = b.usage("PartUsage", "directSensors", veh_phys, typed_by=[direct_ee], membership="FeatureMembership")
    direct_slot["isComposite"] = True
    orphan_slot = b.usage("PartUsage", "orphanSensors", veh_phys, typed_by=[orphan_sub_ee], membership="FeatureMembership")
    orphan_slot["isComposite"] = True

    _add_real_chained_alloc(b, "awOnHpc", veh_pkg, [app_aw], [cc_hpc], typed_by=sw_asgn)
    _add_real_chained_alloc(b, "allocOuter", veh_pkg, [l_sens], [adas_slot])
    _add_real_chained_alloc(b, "allocDirect", veh_pkg, [l_sens], [direct_slot])

    view = ModelView(b.elements, _traversal(b), sources=b.sources, library_bindings={rc.COMPUTE_NODE: bases["ComputeNode"]["@id"]})
    dom_adas = ls.resolve_domain(view, "adas-ad").as_increment_scope()
    assert NAMED_CHECKS["physicalPartNonOrphan"](view, dom_adas, app_var["@id"]).status == "satisfied"
    assert NAMED_CHECKS["physicalPartNonOrphan"](view, dom_adas, lidar["@id"]).status == "satisfied"
    assert NAMED_CHECKS["physicalPartNonOrphan"](view, dom_adas, radar["@id"]).status == "satisfied"
    assert NAMED_CHECKS["physicalPartNonOrphan"](view, dom_adas, orphan_cam["@id"]).status == "violated"


def test_system2_isolation_catches_inherited_engineering_env_via_subclassification():
    """System 1 VehiclePhysicalSystem specializing an external base PartDefinition that composes
    EngineeringExecutionEnvironment is caught as VIOLATED by check_system2_isolation."""
    b = cut_method_builder("s2-inherited-leak")
    bases = _infra_bases(b)
    arch_pkg = b.package("DE4SDV_BaseArchLeak", source="textual-notation-of-model/packages/architecture/base_leak.sysml")
    base_phys = b.definition("PartDefinition", "BasePhys", arch_pkg)
    leaked = b.usage("PartUsage", "simHost", base_phys, typed_by=[bases["EngineeringExecutionEnvironment"]], membership="FeatureMembership")
    leaked["isComposite"] = True
    veh_pkg = b.package("DE4SDV_VehInheritedLeak", source=ls.SHARED_ASSETS_PREFIX + "vehicle/veh_leak.sysml")
    b.definition("PartDefinition", "VehiclePhysicalSystem", veh_pkg, specializes=[base_phys])

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={
            rc.COMPUTE_NODE: bases["ComputeNode"]["@id"],
            rc.EXECUTION_ENVIRONMENT: bases["ExecutionEnvironment"]["@id"],
        },
    )
    res = le.check_system2_isolation(view)
    assert res.status == "violated"
    assert any("EngineeringExecutionEnvironment" in d for d in res.diagnostics)


def test_require_composition_shadow_optional_multilevel_nesting_assume_and_unadmitted_proxy_target(tmp_path: Path):
    """Package-level `require` composition handles [0..1] authored on the `require` shadow,
    2-level nested containers across three files, concrete leaf requirements owning named
    `assume` constraints (kind='assumption'), live SysIDE checks, and still rejects admission
    when a proxy's authoritative target is not admitted in governed scope."""
    sens_doc = "model-based-product-line-engineering/feature-models/p6_sens.sysml"
    plat_doc = "model-based-product-line-engineering/feature-models/p6_plat.sysml"
    root_doc = "model-based-product-line-engineering/feature-models/p6_root.sysml"
    veh_doc = "textual-notation-of-model/packages/shared-assets/vehicle/p6_veh.sysml"
    adas_doc = "textual-notation-of-model/packages/shared-assets/adas-ad/p6_adas.sysml"
    aebs_doc = "textual-notation-of-model/packages/shared-assets/adas-ad/p6_aebs.sysml"

    g = PlemlGraph(model=sens_doc, library=pleml_eval.LIBRARY_SOURCE, assets=veh_doc)
    scope = g.governed_scope(GOVERNED_SETS)

    aebs_pkg = g.element("Package", aebs_doc, declaredName="DE4SDV_P6AEBS")
    req_shadow_opt = g.own(
        aebs_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqShadowOpt", declaredName="reqShadowOpt", declaredShortName="REQ-ADAS-101", isVariation=False,
    )
    req_with_assume = g.own(
        aebs_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqWithAssume", declaredName="reqWithAssume", declaredShortName="REQ-ADAS-102", isVariation=False,
    )
    assume_child = g.own(
        req_with_assume,
        "RequirementConstraintMembership",
        "RequirementUsage",
        member_name="assumeSensorPowered",
        declaredName="assumeSensorPowered",
        isVariation=False,
    )
    for el in g.elements:
        if el.get("@id") == g.by_id[assume_child]["owningRelationship"]["@id"]:
            el["kind"] = "assumption"

    aebs_def = g.own(aebs_pkg, "OwningMembership", "RequirementDefinition", member_name="AEBSReqs", declaredName="AEBSReqs", isVariation=False)
    anon_opt = g.own(aebs_def, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
    g.multiplicity(anon_opt, 0, 1)
    g.relate(
        anon_opt, "ReferenceSubsetting",
        referencedFeature=pleml_ref(req_shadow_opt), subsettedFeature=pleml_ref(req_shadow_opt),
        general=pleml_ref(req_shadow_opt), specific=pleml_ref(anon_opt), subsettingFeature=pleml_ref(anon_opt),
    )
    anon_assume = g.own(aebs_def, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
    g.relate(
        anon_assume, "ReferenceSubsetting",
        referencedFeature=pleml_ref(req_with_assume), subsettedFeature=pleml_ref(req_with_assume),
        general=pleml_ref(req_with_assume), specific=pleml_ref(anon_assume), subsettingFeature=pleml_ref(anon_assume),
    )

    adas_pkg = g.element("Package", adas_doc, declaredName="DE4SDV_P6ADAS")
    adas_def = g.own(adas_pkg, "OwningMembership", "RequirementDefinition", member_name="ADASReqs", declaredName="ADASReqs", isVariation=False)
    aebs_slot = g.own(adas_def, "RequirementConstraintMembership", "RequirementUsage", member_name="aebsReqs", declaredName="aebsReqs", isVariation=False)
    g.typed(aebs_slot, aebs_def)
    adas_slot_pkg = g.own(adas_pkg, "OwningMembership", "RequirementUsage", member_name="adasReqs", declaredName="adasReqs", isVariation=False)
    g.typed(adas_slot_pkg, adas_def)

    veh_root = g.shared_assets("DE4SDV_P6Veh", "VehicleRequirements", document=veh_doc, owner_kind="RequirementDefinition")
    anon_adas = g.own(veh_root, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
    g.relate(
        anon_adas, "ReferenceSubsetting",
        referencedFeature=pleml_ref(adas_slot_pkg), subsettedFeature=pleml_ref(adas_slot_pkg),
        general=pleml_ref(adas_slot_pkg), specific=pleml_ref(anon_adas), subsettingFeature=pleml_ref(anon_adas),
    )

    # Multi-tree with proxy targeting an authoritative feature WITHOUT a governed-scope correspondence!
    sens_tree = g.tree_definition("P6SensTree", short="PL-P6-SENS")
    f_unadmitted = g.feature(sens_tree, "ungovernedSensor", (0, 1), short="F-P6-UNGOV")
    f_opt = g.feature(sens_tree, "optReq", (0, 1), short="F-P6-OPT")

    g.model_document(plat_doc, "DE4SDV_P6Plat")
    plat_tree = g.tree_definition("P6PlatTree", short="PL-P6-PLAT")
    f_mw = g.feature(plat_tree, "mw", (1, 1), short="F-P6-MW")
    f_none = g.feature(plat_tree, "none", (0, 1), subsets=f_mw, short="F-P6-NONE")
    f_proxy_ungov = g.feature(plat_tree, "ungovProxy", (0, 1), short="F-P6-PROXY-UNGOV")
    g.external_representation(f_proxy_ungov, "F-P6-UNGOV")

    g.model_document(root_doc, "DE4SDV_P6Root")
    root_tree = g.tree_definition("P6RootTree", short="PL-P6-ROOT")
    s_sens = g.composed_subtree(root_tree, "sens", sens_tree, (1, 1), short="F-P6-S")
    s_plat = g.composed_subtree(root_tree, "plat", plat_tree, (1, 1), short="F-P6-P")
    fm = g.feature_model("P6FM", tree_definition=root_tree)
    g.kernel_record(fm, "projection", {"packageName": "DE4SDV_P6Veh", "ownerName": "VehicleRequirements", "label": "reqs"})
    g.binding(req_shadow_opt, f_opt, name="optShadowBinding")
    g.correspondence(f_none, scope["standalone"])
    g.correspondence(f_opt, scope["expandedAEBSCapabilityVariability"])
    # f_unadmitted deliberately has NO correspondence in governed scope!

    def mk_cfg(name: str, *, opt_on: bool, ungov_on: bool):
        cfg = g.configuration(fm, name, root_tree)
        ss = g.setting(cfg, s_sens, (1, 1))
        g.setting(ss, f_opt, (1, 1) if opt_on else (0, 0))
        g.setting(ss, f_unadmitted, (1, 1) if ungov_on else (0, 0))
        ps = g.setting(cfg, s_plat, (1, 1))
        g.setting(ps, f_mw, (1, 1), [f_none])
        g.setting(ps, f_none, (1, 1))
        g.setting(ps, f_proxy_ungov, (1, 1) if ungov_on else (0, 0))

    mk_cfg("cfgOff", opt_on=False, ungov_on=False)
    mk_cfg("cfgUngovOnly", opt_on=False, ungov_on=True)
    mk_cfg("cfgOn", opt_on=True, ungov_on=False)

    rep = g.evaluate()
    by_cfg = {c["configuration"]: c for c in rep["feature_models"][0]["configurations"]}
    c_off = by_cfg["cfgOff"]
    c_ungov = by_cfg["cfgUngovOnly"]
    c_on = by_cfg["cfgOn"]

    # 2-level require composition + [0..1] on require shadow produces full 3-segment optional resolution!
    assert c_off["optional_resolutions"] == [
        {
            "element_id": req_shadow_opt,
            "name": "reqShadowOpt",
            "kind": "RequirementUsage",
            "path": ["adasReqs", "aebsReqs", "reqShadowOpt"],
            "path_kinds": ["RequirementUsage", "RequirementUsage", "RequirementUsage"],
            "projection_owner": "DE4SDV_P6Veh::VehicleRequirements",
            "multiplicity": 0,
            "active": False,
            "binding": "optShadowBinding",
        }
    ]
    assert c_on["optional_resolutions"][0]["multiplicity"] == 1
    assert c_on["optional_resolutions"][0]["active"] is True

    # Leaf requirement with named `assume requirement assumeSensorPowered` (kind='assumption'):
    # enclosing concrete leaf REQ-ADAS-102 stays included while assumeSensorPowered is excluded!
    assert [r["short_name"] for r in c_off["active_requirements"]] == ["REQ-ADAS-102"]
    assert [r["name"] for r in c_off["active_requirements"]] == ["reqWithAssume"]
    assert [r["short_name"] for r in c_on["active_requirements"]] == ["REQ-ADAS-101", "REQ-ADAS-102"]
    assert "assumeSensorPowered" not in [r["name"] for r in c_on["active_requirements"]]

    # Negative proxy admission check: authoritative ungovernedSensor STILL blocks admission (while proxy itself is not blamed)!
    assert c_off["admission"]["admitted"] is True
    assert c_ungov["admission"]["admitted"] is False
    reasons_text = " ".join(c_ungov["admission"]["reasons"])
    assert "ungovernedSensor: not in the governed scope" in reasons_text
    assert "ungovProxy" not in reasons_text

    # Live SysIDE verification of both `require reqOpt[0..1];` and 2-level package-level require composition!
    syside_bin = shutil.which("syside") or (
        str(Path.home() / ".local/bin/syside") if (Path.home() / ".local/bin/syside").is_file() else None
    )
    if syside_bin:
        sysml = tmp_path / "reqcomp_edge_check.sysml"
        sysml.write_text(
            "package DE4SDV_RC2AEBS {\n"
            "  requirement <'REQ-ADAS-101'> reqShadowOpt;\n"
            "  requirement def AEBSReqs {\n"
            "    require reqShadowOpt[0..1];\n"
            "  }\n"
            "}\n"
            "package DE4SDV_RC2ADAS {\n"
            "  private import DE4SDV_RC2AEBS::AEBSReqs;\n"
            "  requirement def ADASReqs {\n"
            "    requirement aebsReqs : AEBSReqs;\n"
            "  }\n"
            "  requirement adasReqs : ADASReqs;\n"
            "}\n"
            "package DE4SDV_RC2Veh {\n"
            "  private import DE4SDV_RC2ADAS::adasReqs;\n"
            "  requirement def VehReqs {\n"
            "    require adasReqs;\n"
            "  }\n"
            "}\n"
            "package DE4SDV_RC2Prod {\n"
            "  private import DE4SDV_RC2Veh::VehReqs;\n"
            "  requirement def ProdReqs :> VehReqs {\n"
            "    requirement :>> adasReqs {\n"
            "      requirement :>> aebsReqs {\n"
            "        requirement :>> reqShadowOpt[0];\n"
            "      }\n"
            "    }\n"
            "  }\n"
            "}\n",
            encoding="utf-8",
        )
        chk = subprocess.run(
            [syside_bin, "check", "--warnings-as-errors", str(sysml)],
            capture_output=True, text=True, check=False, timeout=60,
        )
        assert chk.returncode == 0, f"syside check failed:\n{chk.stdout}\n{chk.stderr}"


# ---------------------------------------------------------------------------
# 10. Audit regression guards (memo isolation, proxy scope, require container
#     deactivation, anchored variation root, library pin fallback, PartUsage
#     logical-root suffix guard)
# ---------------------------------------------------------------------------


def test_bare_traversal_allocated_to_does_not_poison_full_view_revision_index_memo():
    """Calling traversal.traverse('allocatedTo', leaf, b.elements) creates a bare ModelView
    sharing the same RevisionIndex; subsequent full-view evaluation must NOT misclassify
    SystemContext or System 2 EngineeringExecutionEnvironment benches as integration roots."""
    b = cut_method_builder("memo-isolation")
    view0 = ModelView(b.elements, _traversal(b), sources=b.sources)
    sys_ctx_def = view0.index.by_id[ls.resolve_system_context_def(view0)]
    sys_ctx_soi = view0.index.by_id[view0.index.feature(sys_ctx_def["@id"], "systemOfInterest")]
    bases = _infra_bases(b)
    log_a = b.kernel_definition("LogicalArchitecture")
    sw_a = b.kernel_definition("PhysicalSoftwareRealization")

    adas_src = ls.SHARED_ASSETS_PREFIX + "adas-ad/memo_probe.sysml"
    pkg = b.package("DE4SDV_MemoProbe", source=adas_src)
    log_def = b.definition("PartDefinition", "ProbeLogicalSystem", pkg)
    _annotate(b, log_def, log_a)
    leaf = b.usage("PartUsage", "detector", log_def, membership="FeatureMembership")
    leaf["isComposite"] = True

    ctx_def = b.definition("PartDefinition", "ProbeSystemContext", pkg, specializes=[sys_ctx_def])
    ctx_soi = b.usage("PartUsage", "soi", ctx_def, typed_by=[log_def], membership="FeatureMembership")
    ctx_soi["isComposite"] = True
    b.relationship("Redefinition", ctx_soi, redefinedFeature=inc_ref(sys_ctx_soi))
    ext_host = b.usage("PartUsage", "externalTestHost", ctx_def, typed_by=[bases["ComputeNode"]], membership="FeatureMembership")
    ext_host["isComposite"] = True

    sw_def = b.definition("PartDefinition", "ProbeSoftwareRealization", pkg)
    _annotate(b, sw_def, sw_a)
    sw_leaf = b.usage("PartUsage", "app", sw_def, membership="FeatureMembership")
    sw_leaf["isComposite"] = True
    _add_real_chained_alloc(b, "detToApp", pkg, [leaf], [sw_leaf])

    verif_pkg = b.package("DE4SDV_MemoVerif", source=ls.SHARED_ASSETS_PREFIX + "verification/memo_verif.sysml")
    bench_def = b.definition("PartDefinition", "ProbeSimBench", verif_pkg, specializes=[bases["EngineeringExecutionEnvironment"]])
    bench_dut = b.usage("PartUsage", "dut", bench_def, typed_by=[sw_def], membership="FeatureMembership")
    bench_dut["isComposite"] = True

    # Prime the shared RevisionIndex via a bare ModelView inside traversal.traverse("allocatedTo", ...).
    traversal = _traversal(b)
    hops = traversal.traverse("allocatedTo", leaf, b.elements)
    assert any(h.target.get("@id") == sw_leaf["@id"] for h in hops)
    # Confirm the bare traversal view populated its own bare-context structural cache on the shared index.
    shared_index = traversal.revision_index(b.elements)
    assert ("structural-layer-map", False, 0, ()) in shared_index._memo
    assert ("non-integration-root-lineages", False, 0, ()) in shared_index._memo

    # Sequential ephemeral sources dicts of identical length sharing one traversal must not collide.
    wrong_sources = {k: "other/wrong.sysml" for k in b.sources}
    wrong_view = ModelView(b.elements, traversal, sources=wrong_sources)
    assert ctx_def["@id"] in rc.structural_logical_integration_roots(wrong_view)
    del wrong_view, wrong_sources

    full_view = ModelView(
        b.elements,
        traversal,
        sources=dict(b.sources),
        library_bindings={
            rc.COMPUTE_NODE: bases["ComputeNode"]["@id"],
            rc.OPERATING_SYSTEM: bases["OperatingSystem"]["@id"],
            rc.EXECUTION_RUNTIME: bases["ExecutionRuntime"]["@id"],
            rc.EXECUTION_ENVIRONMENT: bases["ExecutionEnvironment"]["@id"],
        },
    )
    assert ctx_def["@id"] not in rc.structural_logical_integration_roots(full_view)
    assert bench_def["@id"] not in rc.structural_physical_integration_roots(full_view)

    ev_adas = le.evaluate_domain(full_view, "adas-ad", revision=REVISION)
    gm_adas = {g.gate_id: g for g in ev_adas.gates}
    assert gm_adas["logicalArchitecturePurity"].verdict == me.VERDICT_PASS, gm_adas["logicalArchitecturePurity"].diagnostics


def test_unresolved_typo_proxy_feature_fails_governed_scope_admission():
    """A selected ungoverned feature whose externalRepresentation fails to resolve to a
    co-evaluated authoritative feature must NOT bypass governed-scope admission."""
    fm_doc = "model-based-product-line-engineering/feature-models/typo_proxy.sysml"
    g = PlemlGraph(model=fm_doc, library=pleml_eval.LIBRARY_SOURCE)
    scope = g.governed_scope(GOVERNED_SETS)

    tree = g.tree_definition("TypoProxyTree", short="PL-TYPO")
    f_mw = g.feature(tree, "mw", (1, 1), short="F-TYPO-MW")
    f_none = g.feature(tree, "none", (0, 1), subsets=f_mw, short="F-TYPO-NONE")
    f_typo_proxy = g.feature(tree, "brokenProxy", (0, 1), short="F-TYPO-PROXY")
    g.external_representation(f_typo_proxy, "F-DOES-NOT-EXIST-TYPO")

    fm = g.feature_model("TypoProxyFM", tree_definition=tree)
    g.correspondence(f_none, scope["standalone"])
    # f_typo_proxy deliberately has NO correspondence and its target does NOT exist.

    cfg = g.configuration(fm, "cfgTypoProxy", tree)
    g.setting(cfg, f_mw, (1, 1), [f_none])
    g.setting(cfg, f_none, (1, 1))
    g.setting(cfg, f_typo_proxy, (1, 1))

    rep = g.evaluate()
    c = rep["feature_models"][0]["configurations"][0]
    assert c["valid"] is True
    assert c["admission"]["admitted"] is False, c["admission"]
    reasons_text = " ".join(c["admission"]["reasons"])
    assert "brokenProxy: not in the governed scope" in reasons_text


def test_require_container_deactivation_propagates_to_composed_package_requirements():
    """Deactivating a bound requirement container slot (`adasRequirements[0]`) or definition
    deactivates its package-level `require` requirements (and verifying VCs), while keeping
    requirements active when the container is `[1]` or referenced by another active container."""
    fm_doc = "model-based-product-line-engineering/feature-models/req_container_deact.sysml"
    veh_doc = "textual-notation-of-model/packages/shared-assets/vehicle/rcd_veh.sysml"
    adas_doc = "textual-notation-of-model/packages/shared-assets/adas-ad/rcd_adas.sysml"
    verif_doc = "textual-notation-of-model/packages/shared-assets/verification/rcd_verif.sysml"

    g = PlemlGraph(model=fm_doc, library=pleml_eval.LIBRARY_SOURCE, assets=veh_doc)
    t = g.tree_definition("ContainerTree", short="PL-CONT")
    f_adas = g.feature(t, "adasPkg", (0, 1), short="F-CONT-ADAS")
    f_other = g.feature(t, "otherPkg", (0, 1), short="F-CONT-OTHER")
    f_def_bound = g.feature(t, "defBoundPkg", (0, 1), short="F-CONT-DEF")

    adas_pkg = g.element("Package", adas_doc, declaredName="DE4SDV_RCDADAS")
    req_adas_only = g.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqADASCore", declaredName="reqADASCore", declaredShortName="REQ-ADAS-001", isVariation=False,
    )
    req_shared = g.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqSharedSafety", declaredName="reqSharedSafety", declaredShortName="REQ-ADAS-002", isVariation=False,
    )
    req_def_only = g.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqDefBound", declaredName="reqDefBound", declaredShortName="REQ-ADAS-003", isVariation=False,
    )

    def _make_req_def(name: str, targets: list[str]) -> str:
        rdef = g.own(adas_pkg, "OwningMembership", "RequirementDefinition", member_name=name, declaredName=name, isVariation=False)
        for tgt in targets:
            anon = g.own(rdef, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
            g.relate(
                anon, "ReferenceSubsetting",
                referencedFeature=pleml_ref(tgt), subsettedFeature=pleml_ref(tgt),
                general=pleml_ref(tgt), specific=pleml_ref(anon), subsettingFeature=pleml_ref(anon),
            )
        return rdef

    adas_def = _make_req_def("ADASRequirements", [req_adas_only, req_shared])
    other_def = _make_req_def("OtherRequirements", [req_shared])
    bound_def = _make_req_def("BoundDefRequirements", [req_def_only])

    veh_root = g.shared_assets("DE4SDV_RCDVeh", "VehicleRequirements", document=veh_doc, owner_kind="RequirementDefinition")
    adas_slot = g.optional_element(veh_root, "adasRequirements", kind="RequirementUsage")
    g.typed(adas_slot, adas_def)
    other_slot = g.optional_element(veh_root, "otherRequirements", kind="RequirementUsage")
    g.typed(other_slot, other_def)
    def_slot = g.own(veh_root, "RequirementConstraintMembership", "RequirementUsage", member_name="defBoundReqs", declaredName="defBoundReqs", isVariation=False)
    g.typed(def_slot, bound_def)

    verif_pkg = g.element("Package", verif_doc, declaredName="DE4SDV_RCDVerif")
    g.verification_case(verif_pkg, "verifyADASCore", [req_adas_only], short="VC-ADAS-001")
    g.verification_case(verif_pkg, "verifyShared", [req_shared], short="VC-ADAS-002")

    fm = g.feature_model("ContainerFM", tree_definition=t)
    g.kernel_record(fm, "projection", {"packageName": "DE4SDV_RCDVeh", "ownerName": "VehicleRequirements", "label": "reqs"})
    g.binding(adas_slot, f_adas, name="adasContainerBinding")
    g.binding(other_slot, f_other, name="otherContainerBinding")
    g.binding(bound_def, f_def_bound, name="boundDefContainerBinding")

    def add_cfg(name: str, *, adas_on: bool, other_on: bool, def_on: bool):
        cfg = g.configuration(fm, name, t)
        g.setting(cfg, f_adas, (1, 1) if adas_on else (0, 0))
        g.setting(cfg, f_other, (1, 1) if other_on else (0, 0))
        g.setting(cfg, f_def_bound, (1, 1) if def_on else (0, 0))

    add_cfg("allOff", adas_on=False, other_on=False, def_on=False)
    add_cfg("adasOnOnly", adas_on=True, other_on=False, def_on=False)
    add_cfg("otherOnOnly", adas_on=False, other_on=True, def_on=False)
    add_cfg("allOn", adas_on=True, other_on=True, def_on=True)

    by_cfg = {c["configuration"]: c for c in g.evaluate()["feature_models"][0]["configurations"]}

    # All containers off -> REQ-ADAS-001, REQ-ADAS-002, REQ-ADAS-003 and their VCs are deactivated!
    assert by_cfg["allOff"]["active_requirements"] == []
    assert by_cfg["allOff"]["active_verification_cases"] == []

    # adasRequirements[1], otherRequirements[0] -> REQ-ADAS-001 & REQ-ADAS-002 active; REQ-ADAS-003 off.
    adas_on_reqs = {r["short_name"]: r["binding_mode"] for r in by_cfg["adasOnOnly"]["active_requirements"]}
    assert adas_on_reqs == {"REQ-ADAS-001": "container", "REQ-ADAS-002": "container"}
    assert {v["short_name"] for v in by_cfg["adasOnOnly"]["active_verification_cases"]} == {"VC-ADAS-001", "VC-ADAS-002"}

    # adasRequirements[0], otherRequirements[1] -> REQ-ADAS-001 off, while shared REQ-ADAS-002 STAYS ACTIVE!
    other_on_reqs = {r["short_name"]: r["binding_mode"] for r in by_cfg["otherOnOnly"]["active_requirements"]}
    assert other_on_reqs == {"REQ-ADAS-002": "container"}
    assert {v["short_name"] for v in by_cfg["otherOnOnly"]["active_verification_cases"]} == {"VC-ADAS-002"}

    # All containers on (including definition-bound BoundDefRequirements) -> all three requirements active.
    all_on_reqs = {r["short_name"]: r["binding_mode"] for r in by_cfg["allOn"]["active_requirements"]}
    assert all_on_reqs == {"REQ-ADAS-001": "container", "REQ-ADAS-002": "container", "REQ-ADAS-003": "container"}


def test_anchored_variation_root_variant_member_not_silently_skipped_in_physical_part_earns_its_place():
    """When a VariantMembership child's owning variation is the anchored root itself (so the
    owning variation is NOT in physical_parts), physicalPartEarnsItsPlace must NOT silently
    skip the child; an unjustified variant fails, while a justified one passes."""
    for allocate_variant in (False, True):
        b = cut_method_builder(f"anchored-var-root-{allocate_variant}")
        bases = _infra_bases(b)
        log_a = b.kernel_definition("LogicalArchitecture")
        sw_a = b.kernel_definition("PhysicalSoftwareRealization")

        pkg = b.package("DE4SDV_VarRootADAS", source=ls.SHARED_ASSETS_PREFIX + "adas-ad/var_root.sysml")
        log_def = b.definition("PartDefinition", "VarRootLogicalSystem", pkg)
        _annotate(b, log_def, log_a)
        log_leaf = b.usage("PartUsage", "planner", log_def, membership="FeatureMembership")
        log_leaf["isComposite"] = True

        # The variation part itself carries #PhysicalSoftwareRealization, so physical_parts holds
        # only its VariantMembership children (not the owning variation root).
        var_root = b.usage("PartUsage", "drivingApplication", pkg)
        var_root["isVariation"] = True
        var_root["isComposite"] = True
        _annotate(b, var_root, sw_a)
        v_aw = b.usage("PartUsage", "autoware", var_root, membership="VariantMembership")
        v_aw["isComposite"] = True
        if allocate_variant:
            _add_real_chained_alloc(b, "planToVar", pkg, [log_leaf], [v_aw])

        view = ModelView(
            b.elements,
            _traversal(b),
            sources=b.sources,
            library_bindings={
                rc.COMPUTE_NODE: bases["ComputeNode"]["@id"],
                rc.OPERATING_SYSTEM: bases["OperatingSystem"]["@id"],
                rc.EXECUTION_RUNTIME: bases["ExecutionRuntime"]["@id"],
                rc.EXECUTION_ENVIRONMENT: bases["ExecutionEnvironment"]["@id"],
            },
        )
        ev = le.evaluate_domain(view, "adas-ad", revision=REVISION)
        gm = {g.gate_id: g for g in ev.gates}
        assert "physicalPartEarnsItsPlace" in gm
        if allocate_variant:
            assert gm["physicalPartEarnsItsPlace"].verdict == me.VERDICT_PASS
        else:
            assert gm["physicalPartEarnsItsPlace"].verdict == me.VERDICT_FAIL


def test_inside_execution_environment_uses_library_pin_fallback_without_explicit_binding():
    """inside_execution_environment resolves ExecutionEnvironment via resolve_library_pin_lineage
    even when library_bindings omits EXECUTION_ENVIRONMENT (using exact source identity)."""
    b = cut_method_builder("exec-env-fallback")
    bases = _infra_bases(b)
    verif_pkg = b.package("DE4SDV_FallbackBench", source=ls.SHARED_ASSETS_PREFIX + "verification/fb_bench.sysml")
    bench = b.definition("PartDefinition", "FallbackBench", verif_pkg, specializes=[bases["EngineeringExecutionEnvironment"]])
    bench_node = b.usage("PartUsage", "simHost", bench, typed_by=[bases["ComputeNode"]], membership="FeatureMembership")
    bench_node["isComposite"] = True

    # Deliberately omit EXECUTION_ENVIRONMENT, OPERATING_SYSTEM, and EXECUTION_RUNTIME from library_bindings;
    # sources provides exact pin identity for both inside_execution_environment and execution_infrastructure_lineage.
    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={rc.COMPUTE_NODE: bases["ComputeNode"]["@id"]},
    )
    assert rc.inside_execution_environment(view, bench_node["@id"]) is True
    exec_infra = rc.execution_infrastructure_lineage(view)
    assert bases["OperatingSystem"]["@id"] in exec_infra
    assert bases["ExecutionRuntime"]["@id"] in exec_infra


def test_unpopulated_package_level_part_usage_logical_root_fails_logical_purity():
    """A standalone unpopulated package-level PartUsage whose declaredName ends in
    'LogicalSystem' and composes a #PhysicalEERealization child fails logicalArchitecturePurity."""
    b = cut_method_builder("unpop-usage-logical")
    bases = _infra_bases(b)
    ee_a = b.kernel_definition("PhysicalEERealization")

    ee_pkg = b.package("DE4SDV_UnpopEE", source=ls.SHARED_ASSETS_PREFIX + "ee-vehicle-network/unpop_ee.sysml")
    ee_def = b.definition("PartDefinition", "SensorEERealization", ee_pkg)
    _annotate(b, ee_def, ee_a)

    veh_pkg = b.package("DE4SDV_UnpopVeh", source=ls.SHARED_ASSETS_PREFIX + "vehicle/unpop_veh.sysml")
    rogue_usage = b.usage("PartUsage", "vehicleLogicalSystem", veh_pkg)
    rogue_usage["isComposite"] = True
    bad_child = b.usage("PartUsage", "leakedEE", rogue_usage, typed_by=[ee_def], membership="FeatureMembership")
    bad_child["isComposite"] = True

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={
            rc.COMPUTE_NODE: bases["ComputeNode"]["@id"],
            rc.OPERATING_SYSTEM: bases["OperatingSystem"]["@id"],
            rc.EXECUTION_RUNTIME: bases["ExecutionRuntime"]["@id"],
            rc.EXECUTION_ENVIRONMENT: bases["ExecutionEnvironment"]["@id"],
        },
    )
    ev = le.evaluate_domain(view, "vehicle", revision=REVISION)
    gm = {g.gate_id: g for g in ev.gates}
    assert gm["logicalArchitecturePurity"].verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"


def test_nested_requirement_inside_assume_precondition_excluded_from_active_requirements():
    """Named RequirementUsages nested transitively beneath an assume requirement
    (RequirementConstraintMembership with kind='assumption') must stay excluded from
    active_requirements while the enclosing concrete leaf requirement stays included."""
    fm_doc = "model-based-product-line-engineering/feature-models/assume_nested.sysml"
    veh_doc = "textual-notation-of-model/packages/shared-assets/vehicle/an_veh.sysml"
    adas_doc = "textual-notation-of-model/packages/shared-assets/adas-ad/an_adas.sysml"

    g = PlemlGraph(model=fm_doc, library=pleml_eval.LIBRARY_SOURCE, assets=veh_doc)
    t = g.tree_definition("AssumeNestedTree", short="PL-AN")
    f_opt = g.feature(t, "opt", (0, 1), short="F-AN-OPT")

    adas_pkg = g.element("Package", adas_doc, declaredName="DE4SDV_ANADAS")
    req_opt = g.optional_element(adas_pkg, "reqOptAN", kind="RequirementUsage")
    g.by_id[req_opt]["declaredShortName"] = "REQ-AN-001"
    req_outer = g.own(
        adas_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqOuterAN", declaredName="reqOuterAN", declaredShortName="REQ-AN-002", isVariation=False,
    )
    assume_mid = g.own(
        req_outer, "RequirementConstraintMembership", "RequirementUsage",
        member_name="assumeEnvReady", declaredName="assumeEnvReady", isVariation=False,
    )
    for el in g.elements:
        if el.get("@id") == g.by_id[assume_mid]["owningRelationship"]["@id"]:
            el["kind"] = "assumption"
    # Nested named RequirementUsage inside the assume precondition.
    g.own(
        assume_mid, "RequirementConstraintMembership", "RequirementUsage",
        member_name="innerPrecondition", declaredName="innerPrecondition", isVariation=False,
    )

    veh_root = g.shared_assets("DE4SDV_ANVeh", "VehicleRequirements", document=veh_doc, owner_kind="RequirementDefinition")
    for tgt in (req_opt, req_outer):
        anon = g.own(veh_root, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
        g.relate(
            anon, "ReferenceSubsetting",
            referencedFeature=pleml_ref(tgt), subsettedFeature=pleml_ref(tgt),
            general=pleml_ref(tgt), specific=pleml_ref(anon), subsettingFeature=pleml_ref(anon),
        )

    fm = g.feature_model("AssumeNestedFM", tree_definition=t)
    g.kernel_record(fm, "projection", {"packageName": "DE4SDV_ANVeh", "ownerName": "VehicleRequirements", "label": "reqs"})
    g.binding(req_opt, f_opt, name="anOptBinding")
    cfg = g.configuration(fm, "cfgOn", t)
    g.setting(cfg, f_opt, (1, 1))

    active_names = [r["name"] for r in g.evaluate()["feature_models"][0]["configurations"][0]["active_requirements"]]
    assert active_names == ["reqOptAN", "reqOuterAN"]


def test_requirement_container_deactivation_covers_inline_unprojected_direct_owner_and_fcfgb(tmp_path: Path):
    """Deactivating a bound optional slot (`adasReqs[0]`) deactivates BOTH inline requirements
    owned by an unbound RequirementDefinition and package-level `require` targets (including
    unprojected slots and directly-bound inner requirements, verified through FCFGB rendering
    and live SysIDE), while preserving requirements owned directly by an active container even
    when also referenced via `require` inside an inactive container."""
    # 1. Projected: inline + package-level + directly-bound inner requirement + active-owned shared requirement
    fm_doc = "model-based-product-line-engineering/feature-models/rcd_mixed.sysml"
    veh_doc = "textual-notation-of-model/packages/shared-assets/vehicle/rcdm_veh.sysml"
    adas_doc = "textual-notation-of-model/packages/shared-assets/adas-ad/rcdm_adas.sysml"
    verif_doc = "textual-notation-of-model/packages/shared-assets/verification/rcdm_verif.sysml"

    g = PlemlGraph(model=fm_doc, library=pleml_eval.LIBRARY_SOURCE, assets=veh_doc)
    t = g.tree_definition("MixedContTree", short="PL-MCONT")
    f_adas = g.feature(t, "adasPkg", (0, 1), short="F-MCONT-ADAS")
    f_inner_opt = g.feature(t, "innerOpt", (0, 1), short="F-MCONT-OPT")

    adas_pkg = g.element("Package", adas_doc, declaredName="DE4SDV_MContADAS")
    req_pkg_opt = g.optional_element(adas_pkg, "reqPkgOpt", kind="RequirementUsage")
    g.by_id[req_pkg_opt]["declaredShortName"] = "REQ-MC-OPT"
    core_def = g.own(adas_pkg, "OwningMembership", "RequirementDefinition", member_name="CoreReqs", declaredName="CoreReqs", isVariation=False)
    req_core_owned = g.own(
        core_def, "RequirementConstraintMembership", "RequirementUsage",
        member_name="reqCoreOwned", declaredName="reqCoreOwned", declaredShortName="REQ-MC-CORE", isVariation=False,
    )

    adas_def = g.own(adas_pkg, "OwningMembership", "RequirementDefinition", member_name="ADASReqs", declaredName="ADASReqs", isVariation=False)
    req_inline = g.own(
        adas_def, "RequirementConstraintMembership", "RequirementUsage",
        member_name="reqInline", declaredName="reqInline", declaredShortName="REQ-MC-INLINE", isVariation=False,
    )
    for tgt in (req_pkg_opt, req_core_owned):
        anon = g.own(adas_def, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
        g.relate(
            anon, "ReferenceSubsetting",
            referencedFeature=pleml_ref(tgt), subsettedFeature=pleml_ref(tgt),
            general=pleml_ref(tgt), specific=pleml_ref(anon), subsettingFeature=pleml_ref(anon),
        )

    veh_root = g.shared_assets("DE4SDV_MContVeh", "VehicleRequirements", document=veh_doc, owner_kind="RequirementDefinition")
    core_slot = g.own(veh_root, "RequirementConstraintMembership", "RequirementUsage", member_name="coreReqs", declaredName="coreReqs", isVariation=False)
    g.typed(core_slot, core_def)
    adas_slot = g.optional_element(veh_root, "adasReqs", kind="RequirementUsage")
    g.typed(adas_slot, adas_def)

    verif_pkg = g.element("Package", verif_doc, declaredName="DE4SDV_MContVerif")
    g.verification_case(verif_pkg, "verifyInline", [req_inline], short="VC-MC-INLINE")

    fm = g.feature_model("MixedContFM", tree_definition=t)
    g.kernel_record(fm, "projection", {"packageName": "DE4SDV_MContVeh", "ownerName": "VehicleRequirements", "label": "reqs"})
    g.binding(adas_slot, f_adas, name="adasSlotBind")
    g.binding(req_pkg_opt, f_inner_opt, name="innerOptBind")

    cfg_off_inner_on = g.configuration(fm, "slotOffInnerOn", t)
    g.setting(cfg_off_inner_on, f_adas, (0, 0))
    g.setting(cfg_off_inner_on, f_inner_opt, (1, 1))

    cfg_on_inner_off = g.configuration(fm, "slotOnInnerOff", t)
    g.setting(cfg_on_inner_off, f_adas, (1, 1))
    g.setting(cfg_on_inner_off, f_inner_opt, (0, 0))

    cfg_both_on = g.configuration(fm, "bothOn", t)
    g.setting(cfg_both_on, f_adas, (1, 1))
    g.setting(cfg_both_on, f_inner_opt, (1, 1))

    by_cfg = {c["configuration"]: c for c in g.evaluate()["feature_models"][0]["configurations"]}

    # adasReqs[0] + innerOpt[1]: REQ-MC-INLINE, REQ-MC-OPT, and VC-MC-INLINE are all deactivated;
    # REQ-MC-CORE (directly owned by active CoreReqs) MUST remain active as core!
    assert [(r["short_name"], r["binding_mode"]) for r in by_cfg["slotOffInnerOn"]["active_requirements"]] == [
        ("REQ-MC-CORE", "core")
    ]
    assert by_cfg["slotOffInnerOn"]["active_verification_cases"] == []
    opt_off = {(tuple(o["path"]), o["multiplicity"], o["active"]) for o in by_cfg["slotOffInnerOn"]["optional_resolutions"]}
    assert opt_off == {(("adasReqs",), 0, False), (("adasReqs", "reqPkgOpt"), 0, False)}

    # adasReqs[1] + innerOpt[0]: REQ-MC-CORE and REQ-MC-INLINE active; REQ-MC-OPT deactivated.
    assert {r["short_name"]: r["binding_mode"] for r in by_cfg["slotOnInnerOff"]["active_requirements"]} == {
        "REQ-MC-CORE": "core",
        "REQ-MC-INLINE": "container",
    }
    assert {v["short_name"] for v in by_cfg["slotOnInnerOff"]["active_verification_cases"]} == {"VC-MC-INLINE"}

    # adasReqs[1] + innerOpt[1]: all three active, with REQ-MC-OPT marked direct+container.
    assert {r["short_name"]: r["binding_mode"] for r in by_cfg["bothOn"]["active_requirements"]} == {
        "REQ-MC-CORE": "core",
        "REQ-MC-INLINE": "container",
        "REQ-MC-OPT": "direct+container",
    }

    # 2. Unprojected bound slot (`adasSlot[0] : UnprojADASReqs`) without a requirements projection
    g_unproj = PlemlGraph(
        model="model-based-product-line-engineering/feature-models/rcd_unproj.sysml",
        library=pleml_eval.LIBRARY_SOURCE,
        assets="textual-notation-of-model/packages/shared-assets/adas-ad/rcdu_adas.sysml",
    )
    tu = g_unproj.tree_definition("UnprojTree", short="PL-UNP")
    fu = g_unproj.feature(tu, "adasU", (0, 1), short="F-UNP-ADAS")
    upkg = g_unproj.element("Package", "textual-notation-of-model/packages/shared-assets/adas-ad/rcdu_adas.sysml", declaredName="DE4SDV_UnprojADAS")
    u_req_pkg = g_unproj.own(upkg, "OwningMembership", "RequirementUsage", member_name="reqUnprojPkg", declaredName="reqUnprojPkg", declaredShortName="REQ-UNP-1", isVariation=False)
    u_def = g_unproj.own(upkg, "OwningMembership", "RequirementDefinition", member_name="UnprojADASReqs", declaredName="UnprojADASReqs", isVariation=False)
    u_req_inline = g_unproj.own(u_def, "RequirementConstraintMembership", "RequirementUsage", member_name="reqUnprojInline", declaredName="reqUnprojInline", declaredShortName="REQ-UNP-2", isVariation=False)
    u_anon = g_unproj.own(u_def, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
    g_unproj.relate(
        u_anon, "ReferenceSubsetting",
        referencedFeature=pleml_ref(u_req_pkg), subsettedFeature=pleml_ref(u_req_pkg),
        general=pleml_ref(u_req_pkg), specific=pleml_ref(u_anon), subsettingFeature=pleml_ref(u_anon),
    )
    u_slot = g_unproj.optional_element(upkg, "unprojAdasSlot", kind="RequirementUsage")
    g_unproj.typed(u_slot, u_def)
    fm_u = g_unproj.feature_model("UnprojFM", tree_definition=tu)
    g_unproj.binding(u_slot, fu, name="unprojSlotBind")
    cfg_u_off = g_unproj.configuration(fm_u, "uOff", tu)
    g_unproj.setting(cfg_u_off, fu, (0, 0))
    cfg_u_on = g_unproj.configuration(fm_u, "uOn", tu)
    g_unproj.setting(cfg_u_on, fu, (1, 1))
    u_by_cfg = {c["configuration"]: c for c in g_unproj.evaluate()["feature_models"][0]["configurations"]}
    assert u_by_cfg["uOff"]["active_requirements"] == []
    assert {r["short_name"] for r in u_by_cfg["uOn"]["active_requirements"]} == {"REQ-UNP-1", "REQ-UNP-2"}
    assert u_req_inline in {r["element_id"] for r in u_by_cfg["uOn"]["active_requirements"]}

    # 3. Render FCFGB for slotOffInnerOn & slotOnInnerOff and validate via live SysIDE when available.
    spec = importlib.util.spec_from_file_location("_cv_mixed", ROOT / "tools" / "configure_variant.py")
    assert spec and spec.loader
    cv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cv)

    rendered_blocks = []
    for cname in ("slotOffInnerOn", "slotOnInnerOff"):
        c = by_cfg[cname]
        opt_by_owner: dict[str, list[Any]] = {}
        for opt in c["optional_resolutions"]:
            anc = tuple(cv.SYSML_USAGE_KEYWORDS.get(k, "part") for k in (opt.get("path_kinds") or ())[:-1])
            kw = cv.SYSML_USAGE_KEYWORDS.get(opt["kind"], "part")
            opt_by_owner.setdefault(opt["projection_owner"], []).append((tuple(opt["path"]), kw, opt["multiplicity"], anc))
        text = cv.render_pleml_product_model(
            name=f"MCont_{cname}",
            configuration_name=cname,
            feature_model_name="MixedContFM",
            description="",
            projections=[{"package": "DE4SDV_MContVeh", "owner": "VehicleRequirements", "label": "reqs"}],
            root_kinds={"DE4SDV_MContVeh::VehicleRequirements": "RequirementDefinition"},
            variant_entries_by_owner={},
            optional_entries_by_owner=opt_by_owner,
            derived_ids_by_variation={},
            capability_annotations=[],
            active_requirements=c["active_requirements"],
            active_verification_cases=c["active_verification_cases"],
            admission={},
            provenance=["test"],
            source="test",
        )
        rendered_blocks.append(text)
    assert "requirement :>> adasReqs[0];" in rendered_blocks[0]
    assert "requirement :>> adasReqs[1] {" in rendered_blocks[1]
    assert "requirement :>> reqPkgOpt[0];" in rendered_blocks[1]

    syside_bin = shutil.which("syside") or (
        str(Path.home() / ".local/bin/syside") if (Path.home() / ".local/bin/syside").is_file() else None
    )
    if syside_bin:
        sysml_file = tmp_path / "mcont_fcfgb_check.sysml"
        sysml_file.write_text(
            "package DE4SDV_MContADAS {\n"
            "  requirement <'REQ-MC-OPT'> reqPkgOpt[0..1];\n"
            "  requirement def CoreReqs {\n"
            "    requirement <'REQ-MC-CORE'> reqCoreOwned;\n"
            "  }\n"
            "  requirement def ADASReqs {\n"
            "    requirement <'REQ-MC-INLINE'> reqInline;\n"
            "    require reqPkgOpt;\n"
            "  }\n"
            "}\n"
            "package DE4SDV_MContVeh {\n"
            "  private import DE4SDV_MContADAS::CoreReqs;\n"
            "  private import DE4SDV_MContADAS::ADASReqs;\n"
            "  requirement def VehicleRequirements {\n"
            "    requirement coreReqs : CoreReqs;\n"
            "    requirement adasReqs[0..1] : ADASReqs;\n"
            "  }\n"
            "}\n"
            + "\n\n".join(rendered_blocks) + "\n",
            encoding="utf-8",
        )
        pleml_lib = ROOT / pleml_eval.LIBRARY_SOURCE
        chk = subprocess.run(
            [syside_bin, "check", "--warnings-as-errors", str(pleml_lib), str(sysml_file)],
            capture_output=True, text=True, check=False, timeout=60,
        )
        assert chk.returncode == 0, f"syside check failed:\n{chk.stdout}\n{chk.stderr}"


def test_cross_package_part_usage_logical_root_with_leaked_ee_child_fails_logical_purity():
    """A package-level PartUsage ending in 'LogicalSystem' typed by a logical integration root
    in another package must still be checked by logicalArchitecturePurity when it composes a
    #PhysicalEERealization child in its own package."""
    b = cut_method_builder("cross-pkg-usage-logical")
    bases = _infra_bases(b)
    log_a = b.kernel_definition("LogicalArchitecture")
    ee_a = b.kernel_definition("PhysicalEERealization")

    veh_pkg = b.package("DE4SDV_CrossBaseLog", source=ls.SHARED_ASSETS_PREFIX + "vehicle/cross_base_log.sysml")
    inner_log = b.definition("PartDefinition", "InnerLogicalSystem", veh_pkg)
    _annotate(b, inner_log, log_a)
    inner_leaf = b.usage("PartUsage", "calc", inner_log, membership="FeatureMembership")
    inner_leaf["isComposite"] = True
    veh_log_def = b.definition("PartDefinition", "VehicleLogicalSystem", veh_pkg)
    u_inner = b.usage("PartUsage", "inner", veh_log_def, typed_by=[inner_log], membership="FeatureMembership")
    u_inner["isComposite"] = True

    ee_pkg = b.package("DE4SDV_CrossEE", source=ls.SHARED_ASSETS_PREFIX + "ee-vehicle-network/cross_ee.sysml")
    ee_def = b.definition("PartDefinition", "SensorEERealization", ee_pkg)
    _annotate(b, ee_def, ee_a)

    adas_pkg = b.package("DE4SDV_CrossADAS", source=ls.SHARED_ASSETS_PREFIX + "adas-ad/cross_adas.sysml")
    rogue_usage = b.usage("PartUsage", "adasLogicalSystem", adas_pkg, typed_by=[veh_log_def])
    rogue_usage["isComposite"] = True
    bad_child = b.usage("PartUsage", "leakedEE", rogue_usage, typed_by=[ee_def], membership="FeatureMembership")
    bad_child["isComposite"] = True

    view = ModelView(
        b.elements,
        _traversal(b),
        sources=b.sources,
        library_bindings={
            rc.COMPUTE_NODE: bases["ComputeNode"]["@id"],
            rc.OPERATING_SYSTEM: bases["OperatingSystem"]["@id"],
            rc.EXECUTION_RUNTIME: bases["ExecutionRuntime"]["@id"],
            rc.EXECUTION_ENVIRONMENT: bases["ExecutionEnvironment"]["@id"],
        },
    )
    ev_adas = le.evaluate_domain(view, "adas-ad", revision=REVISION)
    gm_adas = {g.gate_id: g for g in ev_adas.gates}
    assert gm_adas["logicalArchitecturePurity"].verdict == me.VERDICT_FAIL
    assert ev_adas.status()["readiness"] == "BLOCKED"


def test_network_command_source_projection_contract_with_real_middleware_selections():
    """Exercise the proposed binding, not a production receipt or a new portfolio decision."""
    import json

    from sysml_shapes import braced_body, strip_comments

    feature_root = ROOT / "model-based-product-line-engineering/feature-models"
    data = json.loads((feature_root / "receipts/sdv_product_line.receipt.json").read_text(encoding="utf-8"))
    configs = {c["configuration"]: c for model in data["evaluation"]["feature_models"] for c in model["configurations"]}
    score = "middlewareAutowareSCOREReference"
    aaos = "middlewareAutowareAAOSSDVReference"
    key = "platformStack.eclipseSCORE"
    assert [configs[n]["states"][key] for n in (score, aaos)] == ["enabled", "omitted"]
    assets = ROOT / ls.SHARED_ASSETS_PREFIX
    network = assets / "ee-vehicle-network/ee_vehicle_network_needs_requirements.sysml"
    group = braced_body(strip_comments(network.read_text(encoding="utf-8")), "requirement def VehicleNetworkRequirements")
    specific = "reqTakeCommandsOnlyFromSCOREPath"
    common = "reqIsolateActiveRouteAndBackgroundPath"
    assert f"require {specific}[0..1];" in group and f"require {common};" in group
    verification = strip_comments((assets / "verification/ee_verification.sysml").read_text(encoding="utf-8"))
    for leaf in (specific, common):
        assert f"verify {leaf} " in verification

    # Synthetic scope switch: neither legacy receipt includes a vehicle-network root.
    vehicle = f"{ls.SHARED_ASSETS_PREFIX}vehicle/pilot.sysml"
    g = PlemlGraph(model=f"{ls.FEATURE_MODELS_PREFIX}pilot.sysml", library=pleml_eval.LIBRARY_SOURCE, assets=vehicle)
    tree = g.tree_definition("PilotTree", short="PL-PILOT")
    included = g.feature(tree, "network", (0, 1), short="F-PILOT-NET")
    ingress = g.feature(tree, "eclipseSCORE", (0, 1), short="F-PILOT-SCORE")
    fm = g.feature_model("PilotFM", tree_definition=tree)
    root = g.shared_assets("PilotVehicle", "Integration", document=vehicle, owner_kind="RequirementDefinition")
    g.kernel_record(fm, "projection", {"packageName": "PilotVehicle", "ownerName": "Integration", "label": "network"})
    package = g.element("Package", f"{ls.SHARED_ASSETS_PREFIX}ee-vehicle-network/pilot.sysml", declaredName="PilotNetwork")
    cases = g.element("Package", f"{ls.SHARED_ASSETS_PREFIX}verification/pilot.sysml", declaredName="PilotCases")
    definition = g.own(package, "OwningMembership", "RequirementDefinition", declaredName="NetworkRequirements")
    slot = g.optional_element(root, "vehicleNetworkRequirements", kind="RequirementUsage", typed_by=definition)
    g.binding(slot, included)
    for suffix, name in (("012", specific), ("013", common)):
        req = g.own(package, "OwningMembership", "RequirementUsage", member_name=name, declaredName=name,
                    declaredShortName=f"REQ-EE-{suffix}", isVariation=False)
        shadow = g.own(definition, "RequirementConstraintMembership", "ConstraintUsage", name=name, isVariation=False)
        g.relate(shadow, "ReferenceSubsetting", referencedFeature=pleml_ref(req), general=pleml_ref(req),
                 subsettedFeature=pleml_ref(req), specific=pleml_ref(shadow), subsettingFeature=pleml_ref(shadow))
        if name == specific:
            g.multiplicity(shadow, 0, 1)
            g.binding(req, ingress)
        g.verification_case(cases, f"case{suffix}", [req], short=f"VC-EE-{suffix}")
    for name, reference, in_scope in ((score, score, True), (aaos, aaos, True), ("noNetwork", score, False)):
        cfg = g.configuration(fm, name, tree)
        g.setting(cfg, included, (1, 1) if in_scope else (0, 0))
        g.setting(cfg, ingress, (1, 1) if key in configs[reference]["selected"] else (0, 0))
    result = g.evaluate()["feature_models"][0]
    assert not result["integrity_errors"]
    rows = {c["configuration"]: c for c in result["configurations"]}
    for name, active in ((score, {"012", "013"}), (aaos, {"013"}), ("noNetwork", set())):
        row = rows[name]
        assert row["valid"], row["reasons"]
        assert {r["short_name"] for r in row["active_requirements"]} == {f"REQ-EE-{s}" for s in active}
        assert {c["short_name"] for c in row["active_verification_cases"]} == {f"VC-EE-{s}" for s in active}
        overrides = [(tuple(o["path"]), "requirement", f"[{o['multiplicity']}];", ("requirement",) * (len(o["path"]) - 1))
                     for o in row["optional_resolutions"]]
        emitted = "\n".join(configurator._render_redefinition_tree(overrides))
        if name == "noNetwork":
            assert "vehicleNetworkRequirements[0];" in emitted and specific not in emitted
        else:
            assert "vehicleNetworkRequirements[1] {" in emitted
            assert f"requirement :>> {specific}[{int(name == score)}];" in emitted


def test_syside_automator_constraint_usage_require_shadows_in_projected_and_unprojected_containers():
    """Live SysIDE 0.10.3 Automator JSON emits `require reqFoo;` as an anonymous ConstraintUsage
    (declaredName absent, effective name/shortName set) inside a RequirementConstraintMembership
    referencing the package-level RequirementUsage via ReferenceSubsetting.

    Both projected (`walk_root`), unprojected (`record_unprojected_require_containers`), and
    container-exclusion (`_owns_child_requirement`) paths must traverse those ConstraintUsage
    shadows while keeping plain `require constraint { ... }` statement blocks excluded.
    """
    veh_req_doc = f"{ls.SHARED_ASSETS_PREFIX}vehicle/cs_vehicle_requirements.sysml"
    dom_doc = f"{ls.SHARED_ASSETS_PREFIX}ee-vehicle-network/cs_ee_reqs.sysml"
    unproj_doc = f"{ls.SHARED_ASSETS_PREFIX}hmi/cs_hmi_reqs.sysml"
    fm_doc = "model-based-product-line-engineering/feature-models/cs_root_fm.sysml"

    g = PlemlGraph(model=fm_doc, library=pleml_eval.LIBRARY_SOURCE, assets=veh_req_doc)

    def _set_rel_kind(member_id: str, rel_kind_val: str) -> None:
        rel_id = g.by_id[member_id]["owningRelationship"]["@id"]
        for el in g.elements:
            if el.get("@id") == rel_id:
                el["kind"] = rel_kind_val

    # Projected domain requirements composed via SysIDE-shape ConstraintUsage require shadows.
    dom_pkg = g.element("Package", dom_doc, declaredName="DE4SDV_CSProjectedReqs")
    req_core = g.own(
        dom_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqCoreCarry", declaredName="reqCoreCarry", declaredShortName="REQ-CS-001", isVariation=False,
    )
    # Regular `require constraint { doc /* ... */ }` statement block (no ReferenceSubsetting) — must stay ignored.
    stmt_blk = g.own(req_core, "RequirementConstraintMembership", "ConstraintUsage", isVariation=False)
    _set_rel_kind(stmt_blk, "requirement")

    req_opt = g.optional_element(dom_pkg, "reqOptionalShaping", kind="RequirementUsage")
    g.by_id[req_opt]["declaredShortName"] = "REQ-CS-002"

    dom_reqs_def = g.own(
        dom_pkg, "OwningMembership", "RequirementDefinition",
        member_name="NetworkRequirements", declaredName="NetworkRequirements", isVariation=False,
    )
    # Plain `require constraint` inside the container definition (no ReferenceSubsetting) — must NOT count as child req.
    plain_c = g.own(dom_reqs_def, "RequirementConstraintMembership", "ConstraintUsage", isVariation=False)
    _set_rel_kind(plain_c, "requirement")
    for target, target_name, target_short in (
        (req_core, "reqCoreCarry", "REQ-CS-001"),
        (req_opt, "reqOptionalShaping", "REQ-CS-002"),
    ):
        shadow = g.own(
            dom_reqs_def, "RequirementConstraintMembership", "ConstraintUsage",
            name=target_name, shortName=target_short, isVariation=False,
        )
        _set_rel_kind(shadow, "requirement")
        g.relate(
            shadow, "ReferenceSubsetting",
            referencedFeature=pleml_ref(target), subsettedFeature=pleml_ref(target),
            general=pleml_ref(target), specific=pleml_ref(shadow), subsettingFeature=pleml_ref(shadow),
        )

    veh_req_root = g.shared_assets(
        "DE4SDV_CSVehicleReqs", "VehicleRequirements", document=veh_req_doc, owner_kind="RequirementDefinition"
    )
    veh_slot = g.own(
        veh_req_root, "FeatureMembership", "RequirementUsage",
        member_name="networkRequirements", declaredName="networkRequirements", isVariation=False,
    )
    g.typed(veh_slot, dom_reqs_def)

    # Unprojected optional container using a SysIDE-shape ConstraintUsage require shadow.
    unproj_pkg = g.element("Package", unproj_doc, declaredName="DE4SDV_CSUnprojReqs")
    req_unproj = g.own(
        unproj_pkg, "OwningMembership", "RequirementUsage",
        member_name="reqUnprojectedAlert", declaredName="reqUnprojectedAlert", declaredShortName="REQ-CS-003",
        isVariation=False,
    )
    unproj_def = g.own(
        unproj_pkg, "OwningMembership", "RequirementDefinition",
        member_name="AlertRequirements", declaredName="AlertRequirements", isVariation=False,
    )
    unproj_shadow = g.own(
        unproj_def, "RequirementConstraintMembership", "ConstraintUsage",
        name="reqUnprojectedAlert", shortName="REQ-CS-003", isVariation=False,
    )
    _set_rel_kind(unproj_shadow, "requirement")
    g.relate(
        unproj_shadow, "ReferenceSubsetting",
        referencedFeature=pleml_ref(req_unproj), subsettedFeature=pleml_ref(req_unproj),
        general=pleml_ref(req_unproj), specific=pleml_ref(unproj_shadow), subsettingFeature=pleml_ref(unproj_shadow),
    )
    unproj_slot = g.optional_element(unproj_pkg, "alertRequirements", kind="RequirementUsage")
    g.typed(unproj_slot, unproj_def)

    # Feature model with optional shaping and optional alert features.
    tree = g.tree_definition("ConstraintShadowTree", short="PL-CS")
    f_core = g.feature(tree, "coreNet", (1, 1), short="F-CS-CORE")
    f_shape = g.feature(tree, "shaping", (0, 1), short="F-CS-SHAPE")
    f_alert = g.feature(tree, "alerts", (0, 1), short="F-CS-ALERT")
    fm = g.feature_model("ConstraintShadowFM", tree_definition=tree)
    g.kernel_record(
        fm, "projection",
        {"packageName": "DE4SDV_CSVehicleReqs", "ownerName": "VehicleRequirements", "label": "vehicle-requirements"},
    )
    g.binding(req_opt, f_shape, name="bindShapingReq")
    g.binding(unproj_slot, f_alert, name="bindAlertContainer")

    def add_cfg(name: str, *, shape_on: bool, alert_on: bool) -> None:
        cfg = g.configuration(fm, name, tree, description=f"Config {name}.")
        g.setting(cfg, f_core, (1, 1))
        g.setting(cfg, f_shape, (1, 1) if shape_on else (0, 0))
        g.setting(cfg, f_alert, (1, 1) if alert_on else (0, 0))

    add_cfg("cfgOff", shape_on=False, alert_on=False)
    add_cfg("cfgOn", shape_on=True, alert_on=True)

    report = g.evaluate()
    fm_rep = report["feature_models"][0]
    assert fm_rep["integrity_errors"] == [], fm_rep["integrity_errors"]
    by_cfg = {c["configuration"]: c for c in fm_rep["configurations"]}

    c_off = by_cfg["cfgOff"]
    c_on = by_cfg["cfgOn"]
    assert c_off["valid"] is True and c_on["valid"] is True

    # Concrete leaf requirements exclude container slots (`networkRequirements`, `alertRequirements`)
    # and anonymous ConstraintUsage shadows; both projected and unprojected require targets toggle cleanly.
    assert [r["short_name"] for r in c_off["active_requirements"]] == ["REQ-CS-001"], c_off["active_requirements"]
    assert [r["short_name"] for r in c_on["active_requirements"]] == [
        "REQ-CS-001", "REQ-CS-002", "REQ-CS-003"
    ], c_on["active_requirements"]

    # Projected optional resolution emits the nested path across the ConstraintUsage require shadow!
    assert c_off["optional_resolutions"] == [
        {
            "element_id": req_opt,
            "name": "reqOptionalShaping",
            "kind": "RequirementUsage",
            "path": ["networkRequirements", "reqOptionalShaping"],
            "path_kinds": ["RequirementUsage", "RequirementUsage"],
            "projection_owner": "DE4SDV_CSVehicleReqs::VehicleRequirements",
            "multiplicity": 0,
            "active": False,
            "binding": "bindShapingReq",
        }
    ]
    assert c_on["optional_resolutions"][0]["multiplicity"] == 1
    assert c_on["optional_resolutions"][0]["active"] is True

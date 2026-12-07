"""Positive and hostile negative tests for PR A Method & Naming Guardrails (M1-M4 + ADR 0030).

Covers:
- M1 (`logicalArchitecturePurity` on `DefineLogicalArchitecture`):
  blocking check forbidding `ComputeNode`, `OperatingSystem`, `ExecutionRuntime`,
  `ExecutionEnvironment`, and physical-realization composition inside `#LogicalArchitecture`
  roots and `VehicleLogicalSystem`, while respecting ADR 0028 Decision 1 (`same_package_only=True`)
  and `ref part` boundaries.
- M2 (`physicalDisciplinePurity` on `DefinePhysicalRealization`):
  blocking check forbidding `OperatingSystem`, `ExecutionRuntime`, and `#PhysicalSoftwareRealization`
  parts inside `#PhysicalEERealization` roots, and forbidding conflicting layer anchors on a single
  `PartDefinition`/`PartUsage` even with zero child parts and zero allocations.
- M3 (`sharedAssetsFreeOfFeatureModelImports` on `ValidateProductModel`):
  blocking check enforcing ADR 0027 one-way variability bindings by rejecting System 1
  `shared-assets/` imports of PLEML `#featureTree` / `#featureConfiguration` packages and
  rejecting `#FeatureBinding` / `#DerivedVariantBinding` dependencies owned in `shared-assets/`.
- M4 (`livingOpenGapStatesDisposition` on `PublishViews`):
  blocking check requiring every open `IncrementGap` in a living domain to state an explicit
  `LifecycleDisposition::accepted` or `LifecycleDisposition::deferred` on the usage itself
  (never missing, definition-only, or `invalidated`), even when the domain publishes zero views.
- ADR 0030 wording checks + remedy coverage for M1-M4.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic.living_evaluation import (
    check_shared_assets_free_of_feature_model_imports,
    evaluate_domain,
    evaluate_pleml_integrity,
    evaluate_product,
)
from de4sdv.semantic.living_scope import (
    EXECUTION_ENVIRONMENTS_SOURCE,
    FEATURE_CONFIGS_PREFIX,
    FEATURE_MODELS_PREFIX,
    PRODUCT_MODELS_PREFIX,
    SHARED_ASSETS_PREFIX,
    VEHICLE_SYSTEM_SOURCE,
)
from de4sdv.semantic.relation_checks import ModelView
from de4sdv.semantic.remedies import check_remedy
from increment_model_fixtures import cut_method_builder, ref
from test_revision_index import _traversal

ROOT = Path(__file__).resolve().parents[1]
REVISION = me.RevisionIdentity("a" * 40, "project-guardrails", "commit-guardrails", "full-model")


def _annotate(
    b,
    target: dict[str, Any],
    metadata_def: dict[str, Any],
    *,
    attrs: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Attach a MetadataUsage via SysML Annotation (matching real SysIDE #prefix / @block serialization)."""
    md = b.new("MetadataUsage", source=b.sources[target["@id"]])
    b.typed(md, metadata_def)
    ann = b.relationship(
        "Annotation",
        target,
        annotatedElement=ref(target),
        ownedRelatedElement=[ref(md)],
    )
    md["owningRelationship"] = ref(ann)
    for attr_name, val in (attrs or {}).items():
        b.attribute(md, attr_name, val)
    return md


def _infra_bases(b) -> dict[str, dict[str, Any]]:
    """Adopt the pinned DE4SDV_ExecutionEnvironments base PartDefinitions already in
    cut_method_builder (ComputeNode, OperatingSystem, ExecutionRuntime, ExecutionEnvironment),
    creating them only if absent, and add VehicleTargetExecutionEnvironment."""
    ee_env_pkg = next(
        (
            e for e in b.elements
            if e.get("@type") == "Package"
            and e.get("declaredName") == "DE4SDV_ExecutionEnvironments"
            and b.sources.get(e["@id"]) == EXECUTION_ENVIRONMENTS_SOURCE
        ),
        None,
    ) or b.package("DE4SDV_ExecutionEnvironments", source=EXECUTION_ENVIRONMENTS_SOURCE)

    bases: dict[str, dict[str, Any]] = {}
    for name in ("ComputeNode", "OperatingSystem", "ExecutionRuntime", "ExecutionEnvironment"):
        existing = next(
            (
                e for e in b.elements
                if e.get("@type") == "PartDefinition"
                and e.get("declaredName") == name
                and b.sources.get(e["@id"]) == EXECUTION_ENVIRONMENTS_SOURCE
            ),
            None,
        )
        bases[name] = existing or b.definition("PartDefinition", name, ee_env_pkg)

    vtee = next(
        (
            e for e in b.elements
            if e.get("@type") == "PartDefinition"
            and e.get("declaredName") == "VehicleTargetExecutionEnvironment"
            and b.sources.get(e["@id"]) == EXECUTION_ENVIRONMENTS_SOURCE
        ),
        None,
    )
    bases["VehicleTargetExecutionEnvironment"] = vtee or b.definition(
        "PartDefinition",
        "VehicleTargetExecutionEnvironment",
        ee_env_pkg,
        specializes=[bases["ExecutionEnvironment"]],
    )
    return bases


def _setup_gap_disposition(b) -> tuple[dict[str, Any], dict[str, dict[str, Any]], dict[str, Any]]:
    enum_def = b.kernel_definition("LifecycleDisposition")
    literals = b.enumeration("LifecycleDisposition", ("accepted", "deferred", "invalidated"))
    gap_def = b.kernel_definition("Gap")
    try:
        gap_disp = b.feature_of(gap_def, "disposition")
    except KeyError:
        gap_disp = b.usage("AttributeUsage", "disposition", gap_def, [enum_def], membership="FeatureMembership")
    return gap_def, literals, gap_disp


def _build_architecture_domain(*, domain: str = "vehicle-network"):
    """Build a clean living domain with separate canonical packages for #LogicalArchitecture,
    #PhysicalEERealization, and #PhysicalSoftwareRealization plus pinned execution-infrastructure bases."""
    b = cut_method_builder(f"guardrails-{domain}")
    bases = _infra_bases(b)

    log_pkg = b.package(
        "DE4SDV_VehicleNetworkLogicalArchitecture",
        source=f"{SHARED_ASSETS_PREFIX}{domain}/vehicle_network_logical_architecture.sysml",
    )
    ee_pkg = b.package(
        "DE4SDV_VehicleNetworkPhysicalEERealization",
        source=f"{SHARED_ASSETS_PREFIX}{domain}/vehicle_network_physical_ee_realization.sysml",
    )
    sw_pkg = b.package(
        "DE4SDV_VehicleNetworkPhysicalSoftwareRealization",
        source=f"{SHARED_ASSETS_PREFIX}{domain}/vehicle_network_physical_software_realization.sysml",
    )

    log_root = b.definition("PartDefinition", "VehicleNetworkLogicalSystem", log_pkg)
    _annotate(b, log_root, b.kernel_definition("LogicalArchitecture"))
    log_leaf = b.usage("PartUsage", "routingController", log_root, membership="FeatureMembership")
    log_usage = b.usage("PartUsage", "vehicleNetworkLogical", log_pkg, typed_by=[log_root])

    ee_root = b.definition("PartDefinition", "VehicleNetworkEERealization", ee_pkg)
    _annotate(b, ee_root, b.kernel_definition("PhysicalEERealization"))
    ecu_def = b.definition("PartDefinition", "CentralZonalECU", ee_pkg, specializes=[bases["ComputeNode"]])
    ecu_part = b.usage("PartUsage", "centralZonalECU", ee_root, typed_by=[ecu_def], membership="FeatureMembership")
    ee_usage = b.usage("PartUsage", "vehicleNetworkEE", ee_pkg, typed_by=[ee_root])

    sw_root = b.definition("PartDefinition", "VehicleNetworkSoftwareRealization", sw_pkg)
    _annotate(b, sw_root, b.kernel_definition("PhysicalSoftwareRealization"))
    os_def = b.definition("PartDefinition", "RealTimeOS", sw_pkg, specializes=[bases["OperatingSystem"]])
    rt_def = b.definition("PartDefinition", "AdaptiveRuntime", sw_pkg, specializes=[bases["ExecutionRuntime"]])
    os_part = b.usage("PartUsage", "realTimeOS", sw_root, typed_by=[os_def], membership="FeatureMembership")
    rt_part = b.usage("PartUsage", "adaptiveRuntime", sw_root, typed_by=[rt_def], membership="FeatureMembership")
    sw_part = b.usage("PartUsage", "routingDaemon", sw_root, membership="FeatureMembership")
    sw_usage = b.usage("PartUsage", "vehicleNetworkSW", sw_pkg, typed_by=[sw_root])

    # Satisfy Phase 8 logical -> physical allocation and software-to-node assignment cleanly.
    b.allocation("allocRoutingToDaemon", sw_pkg, log_leaf, sw_part)
    b.allocation("assignDaemonToECU", sw_pkg, sw_part, ecu_part, typed_by=b.kernel_definition("SoftwareToNodeAssignment"))

    return {
        "builder": b,
        "bases": bases,
        "pkg": log_pkg,
        "ee_pkg": ee_pkg,
        "sw_pkg": sw_pkg,
        "domain": domain,
        "log_root": log_root,
        "log_usage": log_usage,
        "log_leaf": log_leaf,
        "ee_root": ee_root,
        "ee_usage": ee_usage,
        "ecu_def": ecu_def,
        "ecu_part": ecu_part,
        "sw_root": sw_root,
        "sw_usage": sw_usage,
        "os_def": os_def,
        "rt_def": rt_def,
        "os_part": os_part,
        "rt_part": rt_part,
        "sw_part": sw_part,
    }


def _view(b, bases: dict[str, dict[str, Any]] | None = None) -> ModelView:
    lib_bindings: dict[str, str] = {}
    if bases:
        for name in ("ComputeNode", "OperatingSystem", "ExecutionRuntime", "ExecutionEnvironment"):
            if name in bases:
                lib_bindings[f"DE4SDV_ExecutionEnvironments::{name}"] = bases[name]["@id"]
    return ModelView(b.elements, _traversal(b), sources=b.sources, library_bindings=lib_bindings)


def _gate_by_id(ev, gate_id: str):
    matches = [g for g in ev.gates if g.gate_id == gate_id]
    assert matches, f"gate {gate_id!r} not emitted; emitted={[g.gate_id for g in ev.gates]}"
    return matches[0]


# ---------------------------------------------------------------------------
# M1: logicalArchitecturePurity
# ---------------------------------------------------------------------------


def test_m1_clean_logical_and_physical_domain_passes():
    c = _build_architecture_domain()
    ev = evaluate_domain(_view(c["builder"], c["bases"]), c["domain"], revision=REVISION)
    gate = _gate_by_id(ev, "logicalArchitecturePurity")
    assert gate.verdict == me.VERDICT_PASS
    assert ev.status()["readiness"] == "READY"
    assert ev.status()["conformance_verdict"] == me.VERDICT_PASS


@pytest.mark.parametrize(
    "infra_key",
    ("ComputeNode", "OperatingSystem", "ExecutionRuntime", "ExecutionEnvironment"),
)
def test_m1_rejects_execution_infrastructure_inside_logical_architecture(infra_key: str):
    c = _build_architecture_domain()
    b = c["builder"]
    sub_def = b.definition("PartDefinition", f"Leaked{infra_key}", c["pkg"], specializes=[c["bases"][infra_key]])
    b.usage("PartUsage", f"leaked{infra_key}", c["log_root"], typed_by=[sub_def], membership="FeatureMembership")

    ev = evaluate_domain(_view(b), c["domain"], revision=REVISION)
    gate = _gate_by_id(ev, "logicalArchitecturePurity")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"
    assert any(infra_key in d for d in gate.diagnostics), gate.diagnostics


def test_m1_rejects_physical_realization_part_composed_inside_logical_root():
    c = _build_architecture_domain()
    b = c["builder"]
    b.usage("PartUsage", "nestedEE", c["log_root"], typed_by=[c["ee_root"]], membership="FeatureMembership")

    ev = evaluate_domain(_view(b), c["domain"], revision=REVISION)
    gate = _gate_by_id(ev, "logicalArchitecturePurity")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"
    assert any("physical realization root" in d for d in gate.diagnostics), gate.diagnostics


def test_m1_rejects_infrastructure_composed_on_same_package_logical_usage():
    """Putting a ComputeNode inside a PartUsage typed by a #LogicalArchitecture root must also fail M1."""
    c = _build_architecture_domain()
    b = c["builder"]
    b.usage(
        "PartUsage",
        "sneakyUsageNode",
        c["log_usage"],
        typed_by=[c["bases"]["ComputeNode"]],
        membership="FeatureMembership",
    )

    ev = evaluate_domain(_view(b), c["domain"], revision=REVISION)
    gate = _gate_by_id(ev, "logicalArchitecturePurity")
    assert gate.verdict == me.VERDICT_FAIL
    assert any("sneakyUsageNode" in d and "ComputeNode" in d for d in gate.diagnostics), gate.diagnostics


@pytest.mark.parametrize("offender_kind", ("compute_node", "execution_env", "physical_ee_root", "physical_sw_root"))
def test_m1_rejects_physical_and_infrastructure_parts_in_vehicle_logical_system(offender_kind: str):
    """Unanchored VehicleLogicalSystem in shared-assets/vehicle/vehicle_system.sysml is guarded by M1."""
    b = cut_method_builder(f"m1-vehicle-{offender_kind}")
    bases = _infra_bases(b)
    veh_pkg = b.package("DE4SDV_VehicleSystem", source=VEHICLE_SYSTEM_SOURCE)
    vls_def = b.definition("PartDefinition", "VehicleLogicalSystem", veh_pkg)
    b.usage("PartUsage", "vehicleLogicalSystem", veh_pkg, typed_by=[vls_def])

    other_pkg = b.package("DE4SDV_VehicleNetworkRealization", source=f"{SHARED_ASSETS_PREFIX}vehicle-network/net.sysml")
    ee_root = b.definition("PartDefinition", "VehicleNetworkEERealization", other_pkg)
    _annotate(b, ee_root, b.kernel_definition("PhysicalEERealization"))
    sw_root = b.definition("PartDefinition", "VehicleNetworkSoftwareRealization", other_pkg)
    _annotate(b, sw_root, b.kernel_definition("PhysicalSoftwareRealization"))

    target_type = {
        "compute_node": bases["ComputeNode"],
        "execution_env": bases["VehicleTargetExecutionEnvironment"],
        "physical_ee_root": ee_root,
        "physical_sw_root": sw_root,
    }[offender_kind]
    b.usage("PartUsage", "badPart", vls_def, typed_by=[target_type], membership="FeatureMembership")

    ev = evaluate_domain(_view(b), "vehicle", revision=REVISION)
    gate = _gate_by_id(ev, "logicalArchitecturePurity")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"


def test_m1_respects_adr0028_same_package_only_and_ref_part_boundaries():
    """M1 respects ADR 0028 Decision 1 (same_package_only=True) and excludes non-composite ref parts."""
    c = _build_architecture_domain()
    b = c["builder"]

    # Non-composite ref part inside #LogicalArchitecture pointing to ComputeNode must NOT fail composition check.
    ref_part = b.usage(
        "PartUsage", "referencedComputeNode", c["log_root"], typed_by=[c["bases"]["ComputeNode"]], membership="FeatureMembership"
    )
    ref_part["isComposite"] = False

    # Cross-package plain PartDefinition whose own internal child is typed by ComputeNode is outside same_package_only.
    other_pkg = b.package("DE4SDV_SharedTypes", source=f"{SHARED_ASSETS_PREFIX}other/shared_types.sysml")
    shared_def = b.definition("PartDefinition", "SharedBoundaryDef", other_pkg)
    b.usage("PartUsage", "internalForeignNode", shared_def, typed_by=[c["bases"]["ComputeNode"]], membership="FeatureMembership")
    b.usage("PartUsage", "importedBoundary", c["log_root"], typed_by=[shared_def], membership="FeatureMembership")

    ev = evaluate_domain(_view(b), c["domain"], revision=REVISION)
    gate = _gate_by_id(ev, "logicalArchitecturePurity")
    assert gate.verdict == me.VERDICT_PASS, gate.diagnostics


# ---------------------------------------------------------------------------
# M2: physicalDisciplinePurity
# ---------------------------------------------------------------------------


def test_m2_clean_ee_and_sw_roots_pass():
    c = _build_architecture_domain()
    ev = evaluate_domain(_view(c["builder"], c["bases"]), c["domain"], revision=REVISION)
    gate = _gate_by_id(ev, "physicalDisciplinePurity")
    assert gate.verdict == me.VERDICT_PASS
    assert ev.status()["readiness"] == "READY"


@pytest.mark.parametrize("sw_kind", ("OperatingSystem", "ExecutionRuntime"))
def test_m2_rejects_software_infrastructure_composed_inside_ee_realization(sw_kind: str):
    c = _build_architecture_domain()
    b = c["builder"]
    sw_sub = b.definition("PartDefinition", f"Wrong{sw_kind}", c["pkg"], specializes=[c["bases"][sw_kind]])
    b.usage("PartUsage", f"leaked{sw_kind}", c["ee_root"], typed_by=[sw_sub], membership="FeatureMembership")

    ev = evaluate_domain(_view(b), c["domain"], revision=REVISION)
    gate = _gate_by_id(ev, "physicalDisciplinePurity")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"
    assert any(sw_kind in d for d in gate.diagnostics), gate.diagnostics


def test_m2_rejects_software_realization_root_composed_inside_ee_realization():
    c = _build_architecture_domain()
    b = c["builder"]
    b.usage("PartUsage", "nestedSoftware", c["ee_root"], typed_by=[c["sw_root"]], membership="FeatureMembership")

    ev = evaluate_domain(_view(b), c["domain"], revision=REVISION)
    gate = _gate_by_id(ev, "physicalDisciplinePurity")
    assert gate.verdict == me.VERDICT_FAIL
    assert any("PhysicalSoftwareRealization" in d for d in gate.diagnostics), gate.diagnostics


@pytest.mark.parametrize(
    "anchor_a, anchor_b, metatype",
    (
        ("LogicalArchitecture", "PhysicalEERealization", "PartDefinition"),
        ("LogicalArchitecture", "PhysicalSoftwareRealization", "PartDefinition"),
        ("PhysicalEERealization", "PhysicalSoftwareRealization", "PartDefinition"),
        ("LogicalArchitecture", "PhysicalEERealization", "PartUsage"),
        ("PhysicalEERealization", "PhysicalSoftwareRealization", "PartUsage"),
    ),
)
def test_m2_rejects_conflicting_layer_anchors_without_child_parts_or_allocations(
    anchor_a: str, anchor_b: str, metatype: str
):
    """Conflicting layer anchors on one PartDefinition or PartUsage fail M2 immediately even with
    zero child parts and zero allocations."""
    b = cut_method_builder(f"m2-conflict-{anchor_a}-{anchor_b}-{metatype}")
    _infra_bases(b)
    pkg = b.package("DE4SDV_ConflictFixture", source=f"{SHARED_ASSETS_PREFIX}conflict-domain/conflict.sysml")
    if metatype == "PartDefinition":
        elem = b.definition("PartDefinition", "ConflictingRoot", pkg)
    else:
        elem = b.usage("PartUsage", "conflictingRoot", pkg)
    _annotate(b, elem, b.kernel_definition(anchor_a))
    _annotate(b, elem, b.kernel_definition(anchor_b))

    ev = evaluate_domain(_view(b), "conflict-domain", revision=REVISION)
    gate = _gate_by_id(ev, "physicalDisciplinePurity")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"
    assert any("conflicting" in d.lower() for d in gate.diagnostics), gate.diagnostics


# ---------------------------------------------------------------------------
# M3: sharedAssetsFreeOfFeatureModelImports
# ---------------------------------------------------------------------------


def _build_pleml_m3_corpus(
    *,
    import_tree_ns: bool = False,
    import_config_member: bool = False,
    own_fb_in_shared: bool = False,
    own_dvb_in_shared: bool = False,
):
    b = cut_method_builder("m3-pleml")
    pleml_src = ".sysand/lib/mbse4u-pleml_1.1.1/PLEML.sysml"
    pleml_pkg = b.package("PLEML", source=pleml_src)
    md_tree = b.definition("MetadataDefinition", "FeatureTreeMetadata", pleml_pkg)
    md_tree["declaredShortName"] = "featureTree"
    md_feat = b.definition("MetadataDefinition", "FeatureMetadata", pleml_pkg)
    md_feat["declaredShortName"] = "feature"
    md_fb = b.definition("MetadataDefinition", "FeatureBinding", pleml_pkg)
    md_fb["declaredShortName"] = "FB"
    md_fc = b.definition("MetadataDefinition", "FeatureConfigurationMetadata", pleml_pkg)
    md_fc["declaredShortName"] = "featureConfiguration"
    md_fcfgb = b.definition("MetadataDefinition", "FeatureConfigurationBinding", pleml_pkg)
    md_fcfgb["declaredShortName"] = "FCFGB"

    shared_pkg = b.package("DE4SDV_VehicleNetwork", source=f"{SHARED_ASSETS_PREFIX}vehicle-network/net.sysml")
    sys_def = b.definition("PartDefinition", "VehicleNetworkLogicalSystem", shared_pkg)
    sys_usage = b.usage("PartUsage", "vehicleNetwork", shared_pkg, typed_by=[sys_def])
    var_part = b.usage("PartUsage", "busVariation", shared_pkg)
    var_part["isVariation"] = True
    var_choice = b.usage("PartUsage", "ethVariant", var_part, membership="VariantMembership")

    fm_pkg = b.package("DE4SDV_SDVProductLineFeatureModel", source=f"{FEATURE_MODELS_PREFIX}sdv_product_line.sysml")
    tree = b.definition("PartDefinition", "SDVProductLineFeatureTree", fm_pkg)
    _annotate(b, tree, md_tree)
    feat = b.usage("PartUsage", "zonalEthernet", tree)
    _annotate(b, feat, md_feat)

    # Valid one-way binding in feature-models/
    valid_fb = b.dependency("validBinding", fm_pkg, sys_usage, feat)
    _annotate(b, valid_fb, md_fb)

    fc_pkg = b.package("DE4SDV_RefConfig", source=f"{FEATURE_CONFIGS_PREFIX}ref_config.sysml")
    fc_occ = b.usage("OccurrenceUsage", "refConfig", fc_pkg)
    _annotate(b, fc_occ, md_fc)
    _annotate(b, fc_occ, b.kernel_definition("ProductModelProjectionName"), attrs={"partDefinitionName": "RefProduct"})

    pm_pkg = b.package("DE4SDV_RefProduct", source=f"{PRODUCT_MODELS_PREFIX}ref_product.sysml")
    b.definition("PartDefinition", "RefProduct", pm_pkg, specializes=[sys_def])
    _annotate(
        b,
        pm_pkg,
        md_fcfgb,
        attrs={"featureConfiguration": "refConfig", "featureModel": "SDVProductLineFeatureModel"},
    )

    if import_tree_ns:
        b.relationship("NamespaceImport", shared_pkg, importedNamespace=ref(fm_pkg))
    if import_config_member:
        b.relationship("MembershipImport", shared_pkg, importedMembership=dict(fc_occ["owningRelationship"]))
    if own_fb_in_shared:
        bad_fb = b.dependency("illegalSharedFB", shared_pkg, sys_usage, feat)
        _annotate(b, bad_fb, md_fb)
    if own_dvb_in_shared:
        bad_dvb = b.dependency("illegalSharedDVB", shared_pkg, sys_usage, var_choice)
        _annotate(b, bad_dvb, b.kernel_definition("DerivedVariantBinding"))

    return b


def test_m3_clean_one_way_bindings_pass():
    b = _build_pleml_m3_corpus()
    v = _view(b)
    outcome = check_shared_assets_free_of_feature_model_imports(v)
    assert outcome.status == "satisfied", outcome.diagnostics
    integrity = evaluate_pleml_integrity(v, receipts_dir=None)
    m3_gate = integrity["gates"]["sharedAssetsFreeOfFeatureModelImports"]
    assert m3_gate["conformance_verdict"] == me.VERDICT_PASS


def test_m3_rejects_shared_assets_importing_feature_tree_package():
    b = _build_pleml_m3_corpus(import_tree_ns=True)
    v = _view(b)
    outcome = check_shared_assets_free_of_feature_model_imports(v)
    assert outcome.status == "violated"
    assert any("DE4SDV_VehicleNetwork" in d and "DE4SDV_SDVProductLineFeatureModel" in d for d in outcome.diagnostics)
    integrity = evaluate_pleml_integrity(v, receipts_dir=None)
    m3_gate = integrity["gates"]["sharedAssetsFreeOfFeatureModelImports"]
    assert m3_gate["conformance_verdict"] == me.VERDICT_FAIL
    assert integrity["blocking_failures"] >= 1


def test_m3_rejects_shared_assets_importing_feature_configuration_member():
    b = _build_pleml_m3_corpus(import_config_member=True)
    v = _view(b)
    outcome = check_shared_assets_free_of_feature_model_imports(v)
    assert outcome.status == "violated"
    assert any("DE4SDV_VehicleNetwork" in d and "DE4SDV_RefConfig" in d for d in outcome.diagnostics)


def test_m3_rejects_feature_binding_owned_inside_shared_assets():
    b = _build_pleml_m3_corpus(own_fb_in_shared=True)
    v = _view(b)
    outcome = check_shared_assets_free_of_feature_model_imports(v)
    assert outcome.status == "violated"
    assert any("illegalSharedFB" in d and "FeatureBinding" in d for d in outcome.diagnostics)


def test_m3_rejects_derived_variant_binding_owned_inside_shared_assets():
    b = _build_pleml_m3_corpus(own_dvb_in_shared=True)
    v = _view(b)
    outcome = check_shared_assets_free_of_feature_model_imports(v)
    assert outcome.status == "violated"
    assert any("illegalSharedDVB" in d and "DerivedVariantBinding" in d for d in outcome.diagnostics)


def test_m3_blocks_product_evaluation_when_shared_assets_import_feature_model(tmp_path: Path):
    import json

    b = _build_pleml_m3_corpus(import_tree_ns=True)
    rdir = tmp_path / "receipts"
    rdir.mkdir()
    receipt = {
        "schema": "de4sdv.pleml-configuration-receipt/v1",
        "evaluation": {
            "feature_models": [
                {
                    "feature_model": "SDVProductLineFeatureModel",
                    "integrity_errors": [],
                    "configurations": [
                        {
                            "configuration": "refConfig",
                            "projection_name": "RefProduct",
                            "valid": True,
                            "admission": {"evaluated": True, "admitted": True},
                            "active_requirements": [],
                            "active_verification_cases": [],
                        }
                    ],
                }
            ]
        },
    }
    (rdir / "sdv_product_line.receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
    ev = evaluate_product(_view(b), "ref_product", revision=REVISION, receipts_dir=rdir)
    assert ev.status()["readiness"] == "BLOCKED"
    assert any(g["gate"] == "sharedAssetsFreeOfFeatureModelImports" for g in ev.gaps()["blocking"])


# ---------------------------------------------------------------------------
# M4: livingOpenGapStatesDisposition
# ---------------------------------------------------------------------------


def _build_m4_domain(*, disposition: str | None = "deferred", on_definition_only: bool = False, include_view: bool = True):
    b = cut_method_builder(f"m4-{disposition}-{on_definition_only}-{include_view}")
    gap_def, literals, gap_disp = _setup_gap_disposition(b)
    pkg = b.package("DE4SDV_GapDomain", source=f"{SHARED_ASSETS_PREFIX}gap-domain/gap_domain.sysml")
    sys_def = b.definition("PartDefinition", "GapDomainLogicalSystem", pkg)
    sys_usage = b.usage("PartUsage", "gapDomain", pkg, typed_by=[sys_def])

    if on_definition_only and disposition is not None:
        custom_gap_def = b.definition("ItemDefinition", "DefaultDeferredGap", pkg, specializes=[gap_def])
        b.attribute(custom_gap_def, "disposition", literals[disposition], redefines=gap_disp)
        b.usage("ItemUsage", "openDomainGap", pkg, typed_by=[custom_gap_def])
    else:
        gap = b.usage("ItemUsage", "openDomainGap", pkg, typed_by=[gap_def])
        if disposition is not None:
            b.attribute(gap, "disposition", literals[disposition], redefines=gap_disp)

    if include_view:
        stakeholder_def = b.definition(
            "PartDefinition", "DomainEngineer", pkg, specializes=[b.kernel_definition("Stakeholder")]
        )
        concern = b.usage("ConcernUsage", "domainConcern", pkg)
        b.stakeholder(concern, "engineer", stakeholder_def)
        view_usage = b.usage("ViewUsage", "domainView", pkg)
        vp = b.usage("ViewpointUsage", "domainViewpoint", view_usage, membership="ViewRenderingMembership")
        b.frame(vp, concern)
        b.relationship("MembershipExpose", view_usage, importedMembership=dict(sys_usage["owningRelationship"]))

    return b


@pytest.mark.parametrize("disp", ("accepted", "deferred"))
def test_m4_accepts_accepted_and_deferred_living_open_gaps_symmetrically(disp: str):
    b = _build_m4_domain(disposition=disp)
    ev = evaluate_domain(_view(b), "gap-domain", revision=REVISION)
    gate = _gate_by_id(ev, "livingOpenGapStatesDisposition")
    assert gate.verdict == me.VERDICT_PASS
    assert ev.status()["readiness"] == "READY"


def test_m4_rejects_missing_disposition_on_living_open_gap():
    b = _build_m4_domain(disposition=None)
    ev = evaluate_domain(_view(b), "gap-domain", revision=REVISION)
    gate = _gate_by_id(ev, "livingOpenGapStatesDisposition")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"
    assert any("states no living disposition" in d for d in gate.diagnostics), gate.diagnostics


def test_m4_rejects_definition_only_disposition_on_living_open_gap():
    b = _build_m4_domain(disposition="deferred", on_definition_only=True)
    ev = evaluate_domain(_view(b), "gap-domain", revision=REVISION)
    gate = _gate_by_id(ev, "livingOpenGapStatesDisposition")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"


def test_m4_rejects_invalidated_disposition_in_living_shared_assets():
    b = _build_m4_domain(disposition="invalidated")
    ev = evaluate_domain(_view(b), "gap-domain", revision=REVISION)
    gate = _gate_by_id(ev, "livingOpenGapStatesDisposition")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"
    assert any("invalidated" in d for d in gate.diagnostics), gate.diagnostics


def test_m4_enforces_gap_disposition_even_when_domain_publishes_zero_views():
    """A living domain with open gaps and zero ViewUsage elements must STILL activate phase11_baseline
    and fail M4 when a gap lacks a valid living disposition."""
    b = _build_m4_domain(disposition="invalidated", include_view=False)
    ev = evaluate_domain(_view(b), "gap-domain", revision=REVISION)
    assert "phase11_baseline" in ev.active_phases
    gate = _gate_by_id(ev, "livingOpenGapStatesDisposition")
    assert gate.verdict == me.VERDICT_FAIL
    assert ev.status()["readiness"] == "BLOCKED"


# ---------------------------------------------------------------------------
# Remedies & ADR 0030 contract checks
# ---------------------------------------------------------------------------


def test_remedies_registered_for_all_four_guardrails():
    c = _build_architecture_domain()
    view = _view(c["builder"])
    for check_id in (
        "logicalArchitecturePurity",
        "physicalDisciplinePurity",
        "sharedAssetsFreeOfFeatureModelImports",
        "livingOpenGapStatesDisposition",
    ):
        rem = check_remedy(view, check_id)
        assert rem is not None and rem.instruction, check_id


def test_adr_0030_tightening_documents_hierarchy_anchors_and_transitional_assets():
    adr = (
        ROOT / "docs/architecture-decisions/0030-adopt-vehicle-reference-logical-and-physical-decomposition.md"
    ).read_text(encoding="utf-8")
    for required in (
        "Logical Reference Architecture",
        "VehicleLogicalSystem",
        "SAF Physical Domain",
        "VehiclePhysicalSystem",
        "#PhysicalEERealization",
        "#PhysicalSoftwareRealization",
        "#PhysicalMechanicalRealization",
        "SDVPlatformStack",
        "VehicleSensingAssembly",
        "VehicleTargetExecutionEnvironment",
        "transitional mixed-layer",
    ):
        assert required in adr, f"ADR 0030 missing expected wording: {required!r}"

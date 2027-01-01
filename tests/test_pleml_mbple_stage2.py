"""Stage 2 PLEML 1.1.1 evaluator, ADR 0027 bindings, receipts, and @PLEML::FCFGB generator tests.

Covers:
- Connected multi-tree System 1 feature models (composed #featureTree sub-trees
  across documents, cross-tree constraints, proxy features via
  externalRepresentation, and strict System 1 / System 2 isolation).
- Connected-component receipt partitioning in write_receipts (lifting the
  single-document restriction for connected System 1 models).
- One-to-many #FeatureBinding links across variation part, variation
  requirement, variation action, and nested variations.
- Optional [0..1] shared-asset resolutions ([1]/[0]).
- ADR 0027 element-level #FeatureBinding, derived-pair #DerivedVariantBinding,
  through-the-subject requirement propagation, redundant-binding detection,
  one-link-per-element enforcement, and active verification-case sets.
- Receipt churn guard (variability-bearing digests for living shared assets
  vs full file digests for feature models, configurations, scope, kernel, and
  the pinned PLEML library).
- Unified @PLEML::FCFGB product-model generation in tools/configure_variant.py,
  including live SysIDE syntax/semantic validation when syside is installed.
"""
from __future__ import annotations

import copy
import dataclasses
import importlib.util
import json
import shutil
import subprocess
import sys
from functools import partial
from pathlib import Path

import pytest

from de4sdv.semantic import pleml_configuration as evaluator
from de4sdv.semantic import pleml_package
from de4sdv.semantic import pleml_receipts as receipts
from de4sdv.sysml_api.baseline import build_export_bundle
from scripts import run_pleml_configuration_evaluation as cli
from tests.pleml_graph_fixtures import (
    ASSETS,
    CONFIGURATIONS,
    GOVERNED_SETS,
    MODEL,
    SCOPE,
    PlatformLine,
    PlemlGraph,
    ref,
    synthetic_contract,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIGURATOR_PATH = ROOT / "tools/configure_variant.py"
_SPEC = importlib.util.spec_from_file_location("_configure_variant_stage2", CONFIGURATOR_PATH)
assert _SPEC is not None and _SPEC.loader is not None
configurator = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(configurator)

SERIALIZER = {"name": "syside", "version": "0.10.3", "options": "production export", "executor_revision": "e" * 40}
SYNTHETIC_LIBRARY = {
    "package": "pkg:sysand/mbse4u/pleml",
    "version": "1.1.1",
    "tag_commit": "b" * 40,
    "path": evaluator.LIBRARY_SOURCE,
    "sha256": receipts.sha256(f"synthetic {evaluator.LIBRARY_SOURCE}\n".encode()),
}


def _synthetic_scope_validator(elements, sources):
    named = {
        element.get("declaredName"): element["@id"]
        for element in elements
        if sources.get(element["@id"]) == SCOPE and element.get("@type") == "PartUsage"
    }
    record = {"schema": evaluator.SCOPE_SCHEMA, "scope_source": SCOPE}
    for key, names in GOVERNED_SETS.items():
        members = {name: named[name] for name in names}
        if key == "alternatives":
            record["vehicle_platform_integration_mode"] = {"alternatives": members}
        else:
            record[key] = members
    return record


def _make_bundle(graph: PlemlGraph, root: Path, *, file_contents: dict[str, bytes] | None = None):
    elements, sources = graph.build()
    documents: dict[str, list] = {}
    for element in elements:
        documents.setdefault(sources[element["@id"]], []).append(element)
    bundle = build_export_bundle(git_commit="a" * 40, source_documents=documents)
    manifest = []
    for label in sorted(documents):
        if file_contents and label in file_contents:
            data = file_contents[label]
        else:
            data = f"synthetic {label}\n".encode()
        (root / label).parent.mkdir(parents=True, exist_ok=True)
        (root / label).write_bytes(data)
        if label.startswith("model-based-product-line-engineering/feature-models/"):
            authority = "pleml-feature-model"
        elif label.startswith(CONFIGURATIONS):
            authority = "pleml-feature-configuration"
        else:
            authority = "reviewed"
        manifest.append({"path": label, "authority": authority, "sha256": receipts.sha256(data), "size": len(data)})
    return dataclasses.replace(bundle, source_manifest=tuple(manifest))


def _build_multi_layer_mbple_graph(*, library: str = evaluator.LIBRARY_SOURCE) -> dict:
    """Build a synthetic multi-tree, multi-layer, ADR 0027 MBPLE graph across multiple documents.

    Notice the sub-tree document filename (`a_platform_subtree.sysml`) sorts
    alphabetically BEFORE the root tree document (`z_vehicle_root.sysml`) to
    verify parent-before-child evaluation order independent of file names.
    """
    sub_doc = "model-based-product-line-engineering/feature-models/a_platform_subtree.sysml"
    root_doc = "model-based-product-line-engineering/feature-models/z_vehicle_root.sysml"
    req_asset_doc = "textual-notation-of-model/packages/shared-assets/vehicle/synthetic_requirements.sysml"
    arch_asset_doc = "textual-notation-of-model/packages/shared-assets/vehicle/synthetic_vehicle.sysml"
    verif_asset_doc = "textual-notation-of-model/packages/shared-assets/verification/synthetic_verification.sysml"

    graph = PlemlGraph(model=sub_doc, library=library, assets=arch_asset_doc)
    scope = graph.governed_scope(GOVERNED_SETS)

    # Shared assets: requirements root + vehicle architecture root + nested subsystem + verification cases.
    req_root = graph.shared_assets("SyntheticVehicleReqs", "VehicleRequirementsRoot",
                                   document=req_asset_doc, owner_kind="RequirementDefinition")
    req_pkg = graph.asset_package
    mw_req_var = graph.variation("middlewareReq", ("scoreReq", "noneReq"), owner=req_root, kind="RequirementUsage")
    ped_req = graph.optional_element(req_root, "pedestrianReq", kind="RequirementUsage", short="REQ-PED-001")

    veh_root = graph.shared_assets("SyntheticVehicleArch", "VehicleSystemRoot",
                                   document=arch_asset_doc, owner_kind="PartDefinition")
    veh_pkg = graph.asset_package
    sub_def = graph.own(veh_pkg, "OwningMembership", "PartDefinition",
                        member_name="MiddlewareSubsystem", declaredName="MiddlewareSubsystem", isVariation=False)
    mw_part_var = graph.variation("middleware", ("eclipseSCORE", "none"), owner=sub_def, kind="PartUsage")
    mw_action_var = graph.variation("transportStep", ("scoreStep", "directStep"), owner=sub_def, kind="ActionUsage")
    app_var = graph.variation("vehicleApplication", ("autoware",), owner=veh_root, kind="PartUsage")
    adapter_var = graph.variation("applicationMiddlewareAdapter", ("autowareToSCORE", "none"),
                                  owner=veh_root, kind="PartUsage")

    sub_usage = graph.own(veh_root, "FeatureMembership", "PartUsage", member_name="subsystem",
                          declaredName="subsystem", isComposite=True, isVariable=True, isVariation=False)
    graph.typed(sub_usage, sub_def)
    ped_detector = graph.optional_element(veh_root, "pedestrianDetector", kind="PartUsage")

    # Separate optional subsystem definition + requirement whose subject is that subsystem (ADR 0027 Decision 4).
    ped_sub_def = graph.own(veh_pkg, "OwningMembership", "PartDefinition",
                            member_name="PedestrianDetectorSubsystem", declaredName="PedestrianDetectorSubsystem",
                            isVariation=False)
    core_sub_def = graph.own(veh_pkg, "OwningMembership", "PartDefinition",
                             member_name="CoreBrakingSubsystem", declaredName="CoreBrakingSubsystem",
                             isVariation=False)
    core_req = graph.own(req_pkg, "OwningMembership", "RequirementUsage",
                         member_name="reqCoreBraking", declaredName="reqCoreBraking",
                         declaredShortName="REQ-CORE-001", isVariation=False)
    graph.subject(core_req, "braking", core_sub_def)

    subject_bound_req = graph.own(req_pkg, "OwningMembership", "RequirementUsage",
                                  member_name="reqPedestrianLatency",
                                  declaredName="reqPedestrianLatency",
                                  declaredShortName="REQ-PED-LAT-001", isVariation=False)
    graph.subject(subject_bound_req, "detector", ped_sub_def)

    pair_req = graph.own(req_pkg, "OwningMembership", "RequirementUsage",
                         member_name="reqAutowareSCORELink",
                         declaredName="reqAutowareSCORELink",
                         declaredShortName="REQ-PAIR-SCORE-001", isVariation=False)

    verif_pkg = graph.element("Package", verif_asset_doc, declaredName="SyntheticVerification")
    vc_core = graph.verification_case(verif_pkg, "VerifyCoreBraking", [core_req],
                                      subject_type=core_sub_def, short="VC-CORE-001")
    vc_ped = graph.verification_case(verif_pkg, "VerifyPedestrianLatency", [subject_bound_req],
                                     subject_type=ped_sub_def, short="VC-PED-001")
    vc_pair = graph.verification_case(verif_pkg, "VerifyAutowareSCORELink", [pair_req], short="VC-PAIR-001")

    # Sub-tree in a_platform_subtree.sysml (with a proxy feature pointing to F-CAP-PED in root tree).
    sub_tree = graph.tree_definition("PlatformSubTree", short="PL-PLATFORM")
    app_grp = graph.feature(sub_tree, "vehicleApplication", (1, 1), short="F-APP")
    autoware = graph.feature(sub_tree, "autoware", (0, 1), subsets=app_grp, short="F-APP-AUTOWARE")
    mw_grp = graph.feature(sub_tree, "middleware", (1, 1), short="F-MW")
    score = graph.feature(sub_tree, "eclipseSCORE", (0, 1), subsets=mw_grp, short="F-MW-SCORE")
    no_mw = graph.feature(sub_tree, "noMiddleware", (0, 1), subsets=mw_grp, short="F-MW-NONE")
    ped_proxy = graph.feature(sub_tree, "pedestrianProxy", (0, 1), short="F-PROXY-PED")
    graph.external_representation(ped_proxy, "F-CAP-PED")

    # Root tree in z_vehicle_root.sysml composing sub_tree + adding cross-tree constraint.
    graph.model_document(root_doc, "SyntheticVehicleRootModel")
    root_tree = graph.tree_definition("VehicleRootTree", short="PL-VEHICLE")
    caps = graph.feature(root_tree, "capabilities", (1, 1), short="F-CAPS")
    ped = graph.feature(caps, "pedestrianDetection", (0, 1), short="F-CAP-PED")
    graph.requires(ped, [score], short="C-PED-REQUIRES-SCORE", name="pedestrianRequiresSCORE")
    platform_slot = graph.composed_subtree(root_tree, "platform", sub_tree, (1, 1), short="F-PLATFORM-SLOT")

    model = graph.feature_model("VehicleProductLineFeatureModel", tree_definition=root_tree)
    graph.kernel_record(model, "projection", {
        "packageName": "SyntheticVehicleReqs", "ownerName": "VehicleRequirementsRoot", "label": "vehicle-requirements",
    })
    graph.kernel_record(model, "projection", {
        "packageName": "SyntheticVehicleArch", "ownerName": "VehicleSystemRoot", "label": "vehicle-system",
    })

    # One-to-many #FeatureBinding: middleware group binds part, action, and requirement variations!
    graph.binding(app_var["autoware"], autoware, name="appAutowareBinding")
    graph.binding(mw_part_var["eclipseSCORE"], score, name="mwPartSCOREBinding")
    graph.binding(mw_part_var["none"], no_mw, name="mwPartNoneBinding")
    graph.binding(mw_action_var["scoreStep"], score, name="mwActionSCOREBinding")
    graph.binding(mw_action_var["directStep"], no_mw, name="mwActionNoneBinding")
    graph.binding(mw_req_var["scoreReq"], score, name="mwReqSCOREBinding")
    graph.binding(mw_req_var["noneReq"], no_mw, name="mwReqNoneBinding")

    # Element-level #FeatureBinding on [0..1] part, [0..1] requirement, and subject subsystem definition.
    graph.binding(ped_detector, ped, name="pedDetectorBinding")
    graph.binding(ped_req, ped, name="pedReqBinding")
    graph.binding(ped_sub_def, ped, name="pedSubsystemDefBinding")

    # Derived adapter variation + ADR 0027 Decision 5 #DerivedVariantBinding on pair_req.
    graph.derived_variation(adapter_var["@variation"], [app_grp, mw_grp],
                            short="D-ASSET-ADAPTER", name="adapterDerivation")
    graph.rule(adapter_var["autowareToSCORE"], [autoware, score], name="autowareSCORERule")
    graph.rule(adapter_var["none"], [autoware, no_mw], name="autowareNoneRule")
    graph.derived_variant_binding(pair_req, adapter_var["autowareToSCORE"], name="pairReqFollowsSCORERule")

    # Governed-scope correspondences.
    graph.correspondence(autoware, scope["autowareApplication"])
    graph.correspondence(score, scope["eclipseSCORE"])
    graph.correspondence(no_mw, scope["standalone"])
    graph.correspondence(ped, scope["expandedAEBSCapabilityVariability"])

    def configure(name: str, *, mw_feature: str, ped_on: bool, proxy_on: bool | None = None,
                  projection_name: str | None = None, description: str | None = None) -> str:
        cfg = graph.configuration(model, name, root_tree, projection_name=projection_name, description=description)
        caps_s = graph.setting(cfg, caps, (1, 1))
        graph.setting(caps_s, ped, (1, 1) if ped_on else (0, 0))
        plat_s = graph.setting(cfg, platform_slot, (1, 1))
        graph.setting(plat_s, app_grp, (1, 1), [autoware])
        graph.setting(plat_s, autoware, (1, 1))
        graph.setting(plat_s, mw_grp, (1, 1), [mw_feature])
        graph.setting(plat_s, mw_feature, (1, 1))
        proxy_flag = ped_on if proxy_on is None else proxy_on
        graph.setting(plat_s, ped_proxy, (1, 1) if proxy_flag else (0, 0))
        return cfg

    return {
        "graph": graph, "scope": scope, "model": model, "root_tree": root_tree, "sub_tree": sub_tree,
        "req_pkg": req_pkg, "veh_pkg": veh_pkg, "verif_pkg": verif_pkg, "veh_root": veh_root,
        "sub_doc": sub_doc, "root_doc": root_doc, "req_asset_doc": req_asset_doc, "arch_asset_doc": arch_asset_doc,
        "verif_asset_doc": verif_asset_doc, "ped": ped, "score": score, "no_mw": no_mw, "autoware": autoware,
        "ped_sub_def": ped_sub_def, "subject_bound_req": subject_bound_req, "pair_req": pair_req,
        "core_req": core_req, "ped_req": ped_req, "ped_detector": ped_detector,
        "vc_core": vc_core, "vc_ped": vc_ped, "vc_pair": vc_pair, "adapter_var": adapter_var,
        "configure": configure,
    }


# -- multi-tree, cross-tree, proxy, one-to-many, ADR 0027 tests -----------------------------------


def test_composed_subtree_one_to_many_bindings_and_adr0027_resolution():
    """Composed multi-doc trees, 1-to-many multi-layer bindings, [0..1] resolutions, subject
    propagation, derived-variant bindings, and active verification cases all evaluate cleanly."""
    ctx = _build_multi_layer_mbple_graph()
    ctx["configure"]("scoreWithPed", mw_feature=ctx["score"], ped_on=True, projection_name="ScoreWithPed",
                     description="Candidate with S-CORE and pedestrian detection.")
    ctx["configure"]("standaloneCore", mw_feature=ctx["no_mw"], ped_on=False, projection_name="StandaloneCore",
                     description="Standalone core without pedestrian detection.")
    ctx["configure"]("invalidPedWithoutScore", mw_feature=ctx["no_mw"], ped_on=True)
    ctx["configure"]("invalidProxyMismatch", mw_feature=ctx["score"], ped_on=True, proxy_on=False)

    report = ctx["graph"].evaluate()
    assert len(report["feature_models"]) == 1, "pure composed sub-tree is folded into its root tree"
    fm = report["feature_models"][0]
    assert fm["integrity_errors"] == []
    assert fm["sub_tree_sources"] == [ctx["sub_doc"]]
    assert len(fm["projections"]) == 2
    assert len(fm["element_bindings"]) == 3
    assert len(fm["derived_variant_bindings"]) == 1

    by_cfg = {c["configuration"]: c for c in fm["configurations"]}

    # 1. Valid SCORE + Pedestrian configuration: all 4 bound variations + derived adapter + all optionals [1] + all 3 VCs.
    score_cfg = by_cfg["scoreWithPed"]
    assert score_cfg["valid"] is True
    assert score_cfg["admission"]["admitted"] is False  # D1: candidate stays not admitted
    derived = {(d["variation"], d["variant"], d["variation_kind"], tuple(d["variation_path"]))
               for d in score_cfg["derived_variants"]}
    assert derived == {
        ("vehicleApplication", "autoware", "PartUsage", ("vehicleApplication",)),
        ("middleware", "eclipseSCORE", "PartUsage", ("subsystem", "middleware")),
        ("transportStep", "scoreStep", "ActionUsage", ("subsystem", "transportStep")),
        ("middlewareReq", "scoreReq", "RequirementUsage", ("middlewareReq",)),
        ("applicationMiddlewareAdapter", "autowareToSCORE", "PartUsage", ("applicationMiddlewareAdapter",)),
    }
    opt_by_name = {o["name"]: (o["multiplicity"], o["active"]) for o in score_cfg["optional_resolutions"]}
    assert opt_by_name == {"pedestrianDetector": (1, True), "pedestrianReq": (1, True)}
    req_modes = {r["short_name"] or r["name"]: r["binding_mode"] for r in score_cfg["active_requirements"]}
    assert req_modes["REQ-CORE-001"] == "core"
    assert req_modes["REQ-PED-001"] == "direct"
    assert req_modes["REQ-PED-LAT-001"] == "subject"
    assert req_modes["REQ-PAIR-SCORE-001"] == "derived-variant"
    assert req_modes["scoreReq"] == "variant"
    assert "noneReq" not in req_modes
    vc_ids = {v["short_name"] for v in score_cfg["active_verification_cases"]}
    assert vc_ids == {"VC-CORE-001", "VC-PED-001", "VC-PAIR-001"}

    # 2. Standalone core without pedestrian: optionals [0], subject-bound & pair-bound requirements & VCs inactive.
    core_cfg = by_cfg["standaloneCore"]
    assert core_cfg["valid"] is True
    opt_core = {o["name"]: (o["multiplicity"], o["active"]) for o in core_cfg["optional_resolutions"]}
    assert opt_core == {"pedestrianDetector": (0, False), "pedestrianReq": (0, False)}
    core_reqs = {r["short_name"] or r["name"] for r in core_cfg["active_requirements"]}
    assert "REQ-CORE-001" in core_reqs and "noneReq" in core_reqs
    assert not ({"REQ-PED-001", "REQ-PED-LAT-001", "REQ-PAIR-SCORE-001", "scoreReq"} & core_reqs)
    assert {v["short_name"] for v in core_cfg["active_verification_cases"]} == {"VC-CORE-001"}

    # 3. Cross-tree requires constraint rejects pedestrianDetection without platform.eclipseSCORE.
    bad_cross = by_cfg["invalidPedWithoutScore"]
    assert bad_cross["valid"] is False
    assert any(r["constraint"] == "C-PED-REQUIRES-SCORE" for r in bad_cross["reasons"])

    # 4. Proxy inconsistency rejects pedestrianProxy=0 when authoritative pedestrianDetection=1.
    bad_proxy = by_cfg["invalidProxyMismatch"]
    assert bad_proxy["valid"] is False
    assert any(r["code"] == "proxy-mismatch" for r in bad_proxy["reasons"])


def test_adr0027_decision4_redundant_requirement_binding_and_decision6_double_binding():
    """ADR 0027 Decision 4 flags a requirement repeating its subject's binding; Decision 6 forbids two links."""
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]
    # Decision 4 violation: subject_bound_req already has subject ped_sub_def bound to ctx["ped"].
    graph.binding(ctx["subject_bound_req"], ctx["ped"], name="redundantPedLatencyBinding")
    # Decision 6 violation: ped_detector already bound to ctx["ped"], add second binding to derived variant.
    graph.derived_variant_binding(ctx["ped_detector"], ctx["adapter_var"]["autowareToSCORE"],
                                  name="secondLinkOnPedDetector")
    fm = graph.evaluate()["feature_models"][0]
    assert any("repeats its subject's binding" in e for e in fm["integrity_errors"]), fm["integrity_errors"]
    assert any("carries more than one variability binding" in e for e in fm["integrity_errors"]), fm["integrity_errors"]


def test_system1_and_system2_cross_tree_isolation_is_strictly_enforced():
    """Cross-tree constraints or proxy features crossing the System 1 / System 2 boundary are refused."""
    for mode in ("constraint", "proxy"):
        graph = PlemlGraph(library=evaluator.LIBRARY_SOURCE)
        scope = graph.governed_scope(GOVERNED_SETS)

        # System 1 tree
        sys1_tree = graph.tree_definition("System1Tree", short="PL-SYS1")
        f1 = graph.feature(sys1_tree, "mode", (1, 1), short="F-SYS1-MODE")
        f1_a = graph.feature(sys1_tree, "optA", (0, 1), subsets=f1, short="F-SYS1-A")
        graph.feature_model("System1Model", tree_definition=sys1_tree)
        graph.correspondence(f1_a, scope["standalone"])

        # System 2 tree (corresponds to excluded_system2)
        graph.model_document("model-based-product-line-engineering/feature-models/sys2_env.sysml", "Sys2Pkg")
        sys2_tree = graph.tree_definition("System2Tree", short="PL-SYS2")
        host = graph.feature(sys2_tree, "host", (1, 1), short="F-SYS2-HOST")
        jetson = graph.feature(sys2_tree, "jetson", (0, 1), subsets=host, short="F-SYS2-JETSON")
        graph.feature_model("System2Model", tree_definition=sys2_tree)
        graph.correspondence(sys2_tree, scope["engineeringExecutionEnvironments"])

        if mode == "constraint":
            graph.requires(f1_a, [jetson], short="C-ILLEGAL-S1-S2", name="illegalCrossSystemConstraint")
        else:
            proxy = graph.feature(sys2_tree, "sys1Proxy", (0, 1), short="F-SYS2-PROXY")
            graph.external_representation(proxy, "F-SYS1-A")

        with pytest.raises(evaluator.PlemlShapeError, match="System 1 / System 2 boundary"):
            graph.evaluate()


def _compute_families(*, standalone=True, optional=False, nested=False):
    """Two independent OS groups. Make both leaves admissible to isolate the family decision."""
    graph = PlemlGraph(library=evaluator.LIBRARY_SOURCE)
    scope = graph.governed_scope({**GOVERNED_SETS, "deferred": ("vehicleRuntimeVariability",)})
    vehicle = graph.tree_definition("VehicleTree")
    model = graph.feature_model("VehicleModel", tree_definition=vehicle)
    central = graph.feature(vehicle, "centralCompute", (1, 1))
    host_os = graph.feature(central, "operatingSystem", (1, 1))
    linux = graph.feature(central, "linux", (0, 1), subsets=host_os)
    graph.correspondence(linux, scope["standalone"])
    if optional:
        # A distinct alternative has no zonal realization to select.
        other = graph.feature(central, "otherHost", (0, 1), subsets=host_os)
        graph.correspondence(other, scope["aaosIntegrated"])

    parent = vehicle
    if nested:
        parent = graph.tree_definition("NetworkTree")
        network = graph.composed_subtree(vehicle, "network", parent)
    graph.model_document("model-based-product-line-engineering/feature-models/synthetic_zone.sysml", "Zone")
    zone = graph.tree_definition("ZoneTree")
    zone_os = graph.feature(zone, "operatingSystem", (1, 1))
    rtos = graph.feature(zone, "rtos", (0, 1), subsets=zone_os)
    graph.correspondence(rtos, scope["standalone"])
    if standalone:
        target = graph.feature_model("TargetModel", tree_definition=zone)
        graph.select(graph.configuration(target, "targetOnly", zone), rtos)
    slot = graph.composed_subtree(parent, "zonalCompute", zone, (0 if optional else 1, 1))
    if optional:
        # A correspondence on the optional usage cannot override one on its definition.
        graph.correspondence(slot, scope["standalone"])
        alone = graph.configuration(model, "centralOnly", vehicle)
        graph.select(graph.setting(alone, central, (1, 1)), other)
    both = graph.configuration(model, "combined", vehicle)
    graph.select(graph.setting(both, central, (1, 1)), linux)
    owner = graph.setting(both, network, (1, 1)) if nested else both
    graph.select(graph.setting(owner, slot, (1, 1)), rtos)
    return graph, scope, vehicle, zone


@pytest.mark.parametrize("standalone", [True, False])
def test_composed_compute_family_keeps_its_deferred_scope(standalone):
    graph, scope, _, zone = _compute_families(standalone=standalone, nested=True)
    link = graph.correspondence(zone, scope["vehicleRuntimeVariability"])
    models = {m["feature_model"]: m for m in graph.evaluate()["feature_models"]}
    vehicle = models["VehicleModel"]
    (combined,) = vehicle["configurations"]
    assert combined["valid"] is True
    assert {"centralCompute.linux", "network.zonalCompute.rtos"} <= set(combined["selected"])
    assert combined["admission"]["admitted"] is False
    assert combined["admission"]["reasons"] == [
        "selects content the governed scope does not admit: network.zonalCompute family: deferred vehicleRuntimeVariability"
    ]
    (row,) = [item for item in vehicle["correspondences"] if item["element_id"] == link]
    assert row["feature"] is None  # The definition's scope is not another alternative on the usage.
    assert (row["family_path"], row["family_id"]) == ("network.zonalCompute", zone)
    if standalone:
        (target,) = models["TargetModel"]["configurations"]
        assert target["valid"] and not target["admission"]["admitted"]
        assert "the feature family: deferred vehicleRuntimeVariability" in target["admission"]["reasons"][0]
    else:
        assert set(models) == {"VehicleModel"}


@pytest.mark.parametrize("classification, admitted", [
    ("standalone", True), ("aaosIntegrated", False), ("vehicleRuntimeVariability", False), ("apollo", False),
])
def test_only_selected_compute_families_participate_in_admission(classification, admitted):
    graph, scope, _, zone = _compute_families(optional=True)
    graph.correspondence(zone, scope[classification])
    decisions = {c["configuration"]: c for m in graph.evaluate()["feature_models"] for c in m["configurations"]}
    central, combined = decisions["centralOnly"], decisions["combined"]
    assert central["valid"] and central["admission"]["admitted"]
    assert central["admission"]["alternatives_realized"] == {"aaosIntegrated": ["centralCompute.otherHost"]}
    assert combined["valid"]
    assert combined["admission"]["admitted"] is admitted
    if classification == "aaosIntegrated":
        assert combined["admission"]["alternative"] is None
        assert combined["admission"]["alternatives_realized"][classification] == ["zonalCompute family"]


@pytest.mark.parametrize("standalone", [True, False])
@pytest.mark.parametrize("engineering_parent", [True, False])
def test_compute_tree_composition_cannot_cross_the_system_boundary(standalone, engineering_parent):
    graph, scope, vehicle, zone = _compute_families(standalone=standalone, optional=True)
    graph.correspondence(vehicle if engineering_parent else zone, scope["engineeringExecutionEnvironments"])
    with pytest.raises(evaluator.PlemlShapeError, match="zonalCompute.*System 1 / System 2 boundary"):
        graph.evaluate()


def test_nested_compute_tree_exclusion_stays_with_its_declaring_tree():
    graph, scope, _, zone = _compute_families(standalone=False, nested=True)
    tools = graph.feature(zone, "tools", (1, 1))
    probe = graph.feature(tools, "probe", (0, 1))
    graph.correspondence(probe, scope["engineeringExecutionEnvironments"])
    with pytest.raises(evaluator.PlemlShapeError, match=r"network\.zonalCompute.*System 1 / System 2 boundary"):
        graph.evaluate()


def test_composed_engineering_families_remain_valid_but_excluded():
    graph, scope, vehicle, zone = _compute_families(standalone=False)
    for tree in (vehicle, zone):
        graph.correspondence(tree, scope["engineeringExecutionEnvironments"])
    (model,) = graph.evaluate()["feature_models"]
    (combined,) = model["configurations"]
    assert combined["valid"] and not combined["admission"]["admitted"]
    assert "zonalCompute family: excluded engineeringExecutionEnvironments" in combined["admission"]["reasons"][0]


def test_compute_tree_cannot_lose_scope_by_omitting_its_model_document():
    graph, scope, _, zone = _compute_families(standalone=False)
    graph.correspondence(zone, scope["vehicleRuntimeVariability"])
    with pytest.raises(evaluator.PlemlShapeError, match="zonalCompute.*outside the evaluated model documents"):
        graph.evaluate(model_sources=sorted(graph.model_documents - {graph.sources[zone]}))


# -- connected-component receipts and variability-bearing digest churn guard ----------------------


def test_connected_system1_trees_write_one_component_receipt_alongside_separate_system2(tmp_path, monkeypatch):
    """write_receipts lifts the single-document restriction for connected System 1 trees while keeping
    System 2 in its own separate receipt."""
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))

    ctx = _build_multi_layer_mbple_graph()
    ctx["configure"]("scoreWithPed", mw_feature=ctx["score"], ped_on=True, projection_name="ScoreWithPed")
    graph = ctx["graph"]

    # Add a separate System 2 tree in its own document.
    sys2_doc = "model-based-product-line-engineering/feature-models/sys2_engineering.sysml"
    graph.model_document(sys2_doc, "Sys2EngPkg")
    sys2_tree = graph.tree_definition("EngTree", short="PL-ENG")
    host = graph.feature(sys2_tree, "host", (1, 1))
    mac = graph.feature(sys2_tree, "mac", (0, 1), subsets=host)
    sys2_model = graph.feature_model("EngModel", tree_definition=sys2_tree)
    graph.correspondence(sys2_tree, ctx["scope"]["engineeringExecutionEnvironments"])
    sys2_cfg = graph.configuration(sys2_model, "macCandidate", sys2_tree)
    graph.select(sys2_cfg, mac)

    root = tmp_path / "tree"
    result = cli.write_receipts(_make_bundle(graph, root), tmp_path / "receipts",
                                serializer=SERIALIZER, source_root=root)
    assert result["failures"] == []
    names = sorted(p.name for p in result["receipts"])
    assert names == ["sys2_engineering.receipt.json", "z_vehicle_root.receipt.json"]
    assert receipts.replay_committed(tmp_path / "receipts", root) == []

    sys1_receipt = json.loads((tmp_path / "receipts/z_vehicle_root.receipt.json").read_text(encoding="utf-8"))
    assert ctx["sub_doc"] in sys1_receipt["model_sources"]
    assert ctx["root_doc"] in sys1_receipt["model_sources"]
    assert sys2_doc not in sys1_receipt["model_sources"]


def _single_document_receipt(tmp_path, monkeypatch, graph):
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))
    root = tmp_path / "tree"
    monkeypatch.syspath_prepend(str(root))
    result = cli.write_receipts(_make_bundle(graph, root), tmp_path / "receipts",
                                serializer=SERIALIZER, source_root=root)
    assert result["failures"] == []
    (path,) = result["receipts"]
    return root, path


def _single_document_projection(tmp_path, monkeypatch, *, optional=False, owner_kind="PartDefinition", case=False):
    graph = PlemlGraph(library=evaluator.LIBRARY_SOURCE)
    line = PlatformLine(graph, governed=True)
    graph.by_id[graph.asset_owner]["@type"] = owner_kind
    if optional:
        recorder = graph.optional_element(graph.asset_owner, "recorder")
        graph.binding(recorder, line.features["eclipseSCORE"], name="recorderBinding")
    if case:
        # A composed tree records active cases even if it has no active leaf requirements.
        subtree = graph.tree_definition("SensorsTree", short="PL-SUBTREE")
        graph.feature(subtree, "controlSignal", (1, 1), short="F-CONTROL")
        graph.composed_subtree(line.tree, "sensorOptions", subtree, short="F-SENSORS")
        graph.verification_case(graph.asset_package, "VerifyCommon", [], short="VC-CORE-001")
    line.configure("standalone", "autoware", "noMiddleware", "linux", "noHypervisor", projection_name="Standalone")
    line.configure("integrated", "autoware", "eclipseSCORE", "linux", "noHypervisor", projection_name="Integrated")
    root, path = _single_document_receipt(tmp_path, monkeypatch, graph)

    def project(name, fmt):
        args = configurator.load_receipt_configuration(path, name, root=root)
        assert args[2]["valid"] and args[4] == graph.assets
        assert args[3]["root_kinds"] == {"DE4SDV_SDVPlatformStack::SDVPlatformStack": owner_kind}
        if case:
            assert args[2]["active_requirements"] == []
            assert [v["short_name"] for v in args[2]["active_verification_cases"]] == ["VC-CORE-001"]
        return configurator.receipt_projection(path, *args, root=root, output_format=fmt)

    return project


def _variant_only_receipt(tmp_path, monkeypatch, *, nested, derived=False):
    graph = PlemlGraph(model=MODEL, library=evaluator.LIBRARY_SOURCE)
    graph.governed_scope({**GOVERNED_SETS})
    owner = graph.shared_assets("ModePkg", "Vehicle", document=ASSETS)
    if nested:
        subsystem = graph.own(graph.asset_package, "OwningMembership", "PartDefinition",
                              member_name="Subsystem", declaredName="Subsystem")
        usage = graph.own(owner, "FeatureMembership", "PartUsage", member_name="controller",
                          declaredName="controller", isComposite=True, isVariable=True, isVariation=False)
        graph.typed(usage, subsystem)
        graph.multiplicity(usage, 1, 1)
        owner = subsystem
    variants = graph.variation("mode", ("fast", "safe"), owner=owner, kind="PartUsage" if nested else "ActionUsage")
    tree = graph.tree_definition("ModeTree", short="PL-MODES")
    group = graph.feature(tree, "modeGroup", (1, 1), short="F-MODE")
    fast = graph.feature(tree, "fastMode", (0, 1), subsets=group, short="F-FAST")
    safe = graph.feature(tree, "safeMode", (0, 1), subsets=group, short="F-SAFE")
    model = graph.feature_model("ModeModel", tree_definition=tree,
                                projection={"package": "ModePkg", "owner": "Vehicle", "label": "vehicle"})
    if derived:
        platform = graph.feature(tree, "platform", (1, 1), short="F-PLATFORM")
        local = graph.feature(tree, "local", (0, 1), subsets=platform, short="F-LOCAL")
        graph.derived_variation(variants["@variation"], [group, platform], name="deriveMode", short="D-MODE")
        graph.rule(variants["fast"], [fast, local], name="fastRule")
        graph.rule(variants["safe"], [safe, local], name="safeRule")
    else:
        graph.binding(variants["fast"], fast, name="fastBinding")
        graph.binding(variants["safe"], safe, name="safeBinding")
    config = graph.configuration(model, "fastVehicle", tree, projection_name="FastVehicle")
    if derived:
        graph.setting(config, platform, (1, 1), [local])
        graph.setting(config, local, (1, 1))
    graph.setting(config, group, (1, 1), [fast])
    graph.setting(config, fast, (1, 1))
    graph.setting(config, safe, (0, 0))
    return _single_document_receipt(tmp_path, monkeypatch, graph)


@pytest.mark.parametrize("nested", [True, False], ids=["nested-part", "flat-action"])
def test_variant_alone_can_require_unified_output(tmp_path, monkeypatch, nested):
    root, path = _variant_only_receipt(tmp_path, monkeypatch, nested=nested)
    _check_mode_projection(root, path, nested, derived=False)


@pytest.mark.parametrize("nested", [True, False], ids=["nested-part", "flat-action"])
def test_rule_alone_can_require_unified_output(tmp_path, monkeypatch, nested):
    root, path = _variant_only_receipt(tmp_path, monkeypatch, nested=nested, derived=True)
    _check_mode_projection(root, path, nested, derived=True)


def _check_mode_projection(root, path, nested, *, derived):
    args = configurator.load_receipt_configuration(path, "fastVehicle", root=root)
    _, model, config, writer, assets = args
    assert config["valid"] and assets == ASSETS and writer["root_kinds"] == {"ModePkg::Vehicle": "PartDefinition"}
    assert not model.get("element_bindings") and not model.get("derived_variant_bindings")
    (choice,) = config["derived_variants"]
    assert (choice.get("rule") == "fastRule") == derived
    unified = configurator.receipt_projection(path, *args, root=root, output_format="pleml")
    assert configurator.receipt_projection(path, *args, root=root) == unified
    assert not any(config[key] for key in ("optional_resolutions", "active_requirements", "active_verification_cases"))
    assert choice["variation_kind"] == ("PartUsage" if nested else "ActionUsage")
    assert choice["variation_path"] == (["controller", "mode"] if nested else ["mode"])
    if nested:
        assert "part :>> controller {\n      part :>> mode = mode::fast;\n    }" in unified
    else:
        assert "action :>> mode = mode::fast;" in unified
    with pytest.raises(ValueError, match="legacy projection.*--format pleml"):
        configurator.receipt_projection(path, *args, root=root, output_format="legacy")


@pytest.mark.parametrize("existing", [False, True])
def test_cli_refuses_lossy_output_before_writing(tmp_path, monkeypatch, capsys, existing):
    root, path = _variant_only_receipt(tmp_path, monkeypatch, nested=True)
    monkeypatch.setattr(configurator, "load_receipt_configuration",
                        partial(configurator.load_receipt_configuration, root=root))
    monkeypatch.setattr(configurator, "receipt_projection", partial(configurator.receipt_projection, root=root))
    output = tmp_path / "product.sysml"
    if existing:
        output.write_bytes(b"previous projection\n")
    previous = output.read_bytes() if existing else None
    argv = ["configure_variant.py", "--receipt", str(path), "--configuration", "fastVehicle",
            "--format", "legacy", "--output", str(output)]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit) as exc:
        configurator.main()
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert not captured.out and "legacy projection" in captured.err and "--format pleml" in captured.err
    assert (output.read_bytes() if output.exists() else None) == previous
    monkeypatch.setattr(sys, "argv", [*argv, "--check-only"])
    configurator.main()
    captured = capsys.readouterr()
    assert not captured.out and "Configuration valid" in captured.err
    assert (output.read_bytes() if output.exists() else None) == previous
    monkeypatch.setattr(sys, "argv", [*argv[:5], "--output", str(output)])
    configurator.main()
    assert "part :>> controller {\n      part :>> mode = mode::fast;" in output.read_text(encoding="utf-8")


@pytest.mark.parametrize("name, multiplicity", [("standalone", 0), ("integrated", 1)])
def test_legacy_cannot_drop_a_single_document_optional_resolution(tmp_path, monkeypatch, name, multiplicity):
    project = _single_document_projection(tmp_path, monkeypatch, optional=True)
    text = project(name, "auto")
    assert text == project(name, "pleml")
    assert f"part :>> recorder[{multiplicity}];" in text
    with pytest.raises(ValueError, match="legacy projection.*--format pleml"):
        project(name, "legacy")


@pytest.mark.parametrize("fmt", ["auto", "legacy"])
def test_flat_part_selections_do_not_turn_an_occurrence_root_into_a_part(tmp_path, monkeypatch, fmt):
    project = _single_document_projection(tmp_path, monkeypatch, owner_kind="OccurrenceDefinition")
    unified = project("standalone", "pleml")
    assert "occurrence def Standalone :> SDVPlatformStack {" in unified
    if fmt == "auto":
        assert project("standalone", fmt) == unified
    else:
        with pytest.raises(ValueError, match="legacy projection.*--format pleml"):
            project("standalone", fmt)


@pytest.mark.parametrize("fmt", ["auto", "legacy"])
def test_case_summary_does_not_depend_on_an_active_leaf_requirement(tmp_path, monkeypatch, fmt):
    project = _single_document_projection(tmp_path, monkeypatch, case=True)
    unified = project("integrated", "pleml")
    assert "Active verification cases (1):" in unified and "VC-CORE-001" in unified
    if fmt == "auto":
        assert project("integrated", fmt) == unified
    else:
        with pytest.raises(ValueError, match="legacy projection.*--format pleml"):
            project("integrated", fmt)


@pytest.mark.parametrize("fmt", ["auto", "legacy", "pleml"])
def test_projection_requires_a_root_type_before_format_selection(tmp_path, monkeypatch, fmt):
    graph = PlemlGraph(library=evaluator.LIBRARY_SOURCE)
    line = PlatformLine(graph, governed=True)
    line.configure("standalone", "autoware", "noMiddleware", "linux", "noHypervisor", projection_name="Standalone")
    root, path = _single_document_receipt(tmp_path, monkeypatch, graph)
    args = configurator.load_receipt_configuration(path, "standalone", root=root)
    assert args[3].pop("root_kinds") == {"DE4SDV_SDVPlatformStack::SDVPlatformStack": "PartDefinition"}
    with pytest.raises(ValueError, match="projection root DE4SDV_SDVPlatformStack::SDVPlatformStack"):
        configurator.receipt_projection(path, *args, root=root, output_format=fmt)


def test_flat_part_selections_on_a_part_root_still_allow_legacy(tmp_path, monkeypatch):
    project = _single_document_projection(tmp_path, monkeypatch)
    flat = project("integrated", "legacy")
    assert "part def Integrated :> SDVPlatformStack {" in flat and "@FCFGB" not in flat
    unified = project("integrated", "auto")
    assert "@FCFGB" in unified and unified == project("integrated", "pleml")


@pytest.mark.parametrize("protected", [evaluator.LIBRARY_SOURCE, evaluator.KERNEL_SOURCE,
                                       evaluator.REQUIREMENTS_KERNEL_SOURCE, receipts.SCOPE_SOURCE,
                                       "alternate/library.sysml", "alternate/derivation.sysml", SCOPE])
def test_reviewed_method_inputs_are_not_shared_assets_under_equivalent_labels(protected):
    for label in (protected, "./" + protected, protected.replace("/", "/./"), protected.replace("/", "\\")):
        assert not receipts.is_variability_digested_source(
            {"path": label, "authority": "reviewed"}, library_source="./alternate/library.sysml",
            kernel_source="./alternate/derivation.sysml", scope_source="./" + SCOPE,
        )


@pytest.mark.parametrize("source", [evaluator.REQUIREMENTS_KERNEL_SOURCE, evaluator.KERNEL_SOURCE],
                         ids=["requirements", "derivation"])
@pytest.mark.parametrize("prefix", ["", "./"])
@pytest.mark.parametrize("supplied_digest", [False, True])
def test_method_kernels_always_need_a_full_file_digest(tmp_path, monkeypatch, supplied_digest, prefix, source):
    """A prose-only change to either method input invalidates both replay and offline refresh."""
    kernel = prefix + source
    derivation = kernel if source == evaluator.KERNEL_SOURCE else evaluator.KERNEL_SOURCE
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract(derivation))
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))

    line = PlatformLine(PlemlGraph(library=evaluator.LIBRARY_SOURCE, kernel=derivation), governed=True)
    line.configure("member", "autoware", "noMiddleware", "linux", "noHypervisor", projection_name="Member")
    if source == evaluator.REQUIREMENTS_KERNEL_SOURCE:
        line.graph.element("Package", kernel, declaredName="SyntheticClassifiers")
    original = b"package SyntheticClassifiers { doc /* First text. */ }"
    root = tmp_path / "tree"
    bundle = _make_bundle(line.graph, root, file_contents={kernel: original})
    result = cli.write_receipts(bundle, tmp_path / "receipts", serializer=SERIALIZER, source_root=root)
    assert not result["failures"]
    [path] = result["receipts"]
    receipt = receipts.replay(path, root)
    assert line.graph.assets in receipt["variability_digests"]
    assert [s["sha256"] for s in receipt["sources"] if s["path"] == kernel] == [receipts.sha256(original)]

    if supplied_digest:
        receipt["variability_digests"][kernel] = receipts.variability_sha256(original)
        receipts.write_receipt(path, receipt)
        reason = "must be checked by full file digest"
    else:
        reason = "changed after the serialization"
    edited = original.replace(b"First", b"Other")
    assert edited != original and receipts.variability_sha256(edited) == receipts.variability_sha256(original)
    (root / kernel).write_bytes(edited)
    for read in (receipts.replay, receipts.refreshed):
        with pytest.raises(receipts.StaleReceipt, match=f"{kernel} {reason}"):
            read(path, root)
    assert not receipts.source_advisories(receipt, root)
    # Advisories read the evaluation independently, even after replay failed.
    receipt["evaluation"]["kernel_source"] = "alternate/derivation.sysml"
    assert not receipts.source_advisories(receipt, root)
    if not supplied_digest:
        assert kernel not in receipt["variability_digests"]


def test_variability_digest_must_name_a_manifest_source(tmp_path, monkeypatch):
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))
    line = PlatformLine(PlemlGraph(library=evaluator.LIBRARY_SOURCE), governed=True)
    line.configure("member", "autoware", "noMiddleware", "linux", "noHypervisor", projection_name="Member")
    root = tmp_path / "tree"
    result = cli.write_receipts(_make_bundle(line.graph, root), tmp_path / "receipts",
                                serializer=SERIALIZER, source_root=root)
    assert not result["failures"]
    [path] = result["receipts"]
    receipt = receipts.replay(path, root)
    kernel = evaluator.REQUIREMENTS_KERNEL_SOURCE
    assert kernel not in {source["path"] for source in receipt["sources"]}
    receipt["variability_digests"][kernel] = receipts.variability_sha256(b"package SyntheticClassifiers {}")
    receipts.write_receipt(path, receipt)
    for read in (receipts.replay, receipts.refreshed):
        with pytest.raises(receipts.StaleReceipt, match=f"{kernel} is not in the source manifest"):
            read(path, root)


@pytest.mark.parametrize("binding", ["feature", "derived"])
@pytest.mark.parametrize("prefix", ["", "./"])
@pytest.mark.parametrize("source", [evaluator.REQUIREMENTS_KERNEL_SOURCE, evaluator.KERNEL_SOURCE,
                                    "alternate/derivation.sysml", evaluator.LIBRARY_SOURCE, receipts.SCOPE_SOURCE],
                         ids=["requirements", "derivation", "configured", "library", "scope"])
def test_method_classifier_cannot_be_a_shared_asset_binding_client(binding, prefix, source):
    ctx = _build_multi_layer_mbple_graph(library="alternate/library.sysml")
    graph = ctx["graph"]
    package = graph.element("Package", prefix + source, declaredName="SyntheticClassifiers")
    classifier = graph.own(package, "OwningMembership", "RequirementDefinition",
                           member_name="FunctionalRequirementCandidate", declaredName="FunctionalRequirementCandidate")
    if binding == "feature":
        graph.binding(classifier, ctx["ped"], name="bindClassifier")
    else:
        graph.derived_variant_binding(classifier, ctx["adapter_var"]["autowareToSCORE"], name="bindClassifier")
    ctx["configure"]("member", mw_feature=ctx["score"], ped_on=True)
    with pytest.raises(evaluator.PlemlShapeError, match="bindClassifier.*not a living shared asset"):
        graph.evaluate(kernel_source="./alternate/derivation.sysml")


@pytest.mark.parametrize("source", [evaluator.REQUIREMENTS_KERNEL_SOURCE, evaluator.KERNEL_SOURCE],
                         ids=["requirements", "derivation"])
def test_method_kernel_is_not_a_transitive_obligation_source(source):
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]
    package = graph.element("Package", source, declaredName="SyntheticClassifiers")
    internal = graph.own(package, "OwningMembership", "RequirementUsage", member_name="methodOnly",
                         declaredName="methodOnly", declaredShortName="REQ-METHOD-ONLY", isVariation=False)
    graph.subject(internal, "detector", ctx["ped_sub_def"])
    ctx["configure"]("member", mw_feature=ctx["score"], ped_on=True)
    [model] = graph.evaluate(kernel_source="alternate/derivation.sysml")["feature_models"]
    assert not model["integrity_errors"]
    [row] = model["configurations"]
    assert row["valid"]
    active = {r["element_id"] for r in row["active_requirements"]}
    assert ctx["subject_bound_req"] in active
    assert internal not in active


@pytest.mark.parametrize("link", ["subset", "type-only"])
def test_verified_usage_keeps_its_identity_and_asset_links(link):
    graph = PlemlGraph()
    model = graph.feature_model("ExampleModel")
    tree = graph.tree(model, "tree")
    feature = graph.feature(tree, "monitor", (0, 1))
    for name, count in (("included", 1), ("excluded", 0)):
        graph.setting(graph.configuration(model, name, tree), feature, (count, count))

    graph.shared_assets()
    definition = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="ReportDef")
    graph.binding(definition, feature)
    package = graph.asset_package
    if link == "type-only":
        package = graph.element("Package", "checks.sysml", declaredName="Checks")
    requirement = graph.own(package, "OwningMembership", "RequirementUsage", declaredName="reportStatus")
    graph.typed(requirement, definition)
    if link == "subset":
        base = graph.own(package, "OwningMembership", "RequirementUsage", declaredName="baseStatus")
        graph.subsets(requirement, base)
    direct = graph.own(package, "OwningMembership", "VerificationCaseDefinition", declaredName="DirectCheck")
    objective = graph.own(direct, "ObjectiveMembership", "RequirementUsage")
    graph.relate(objective, "RequirementVerificationMembership", verifiedRequirement=ref(requirement))
    wrapped = graph.verification_case(package, "WrappedCheck", [requirement])
    # A forward ownership edge also identifies the wrapper without its inverse.
    [membership] = [element for element in graph.elements
                    if element["@type"] == "RequirementVerificationMembership" and "memberElement" in element]
    del graph.by_id[membership["memberElement"]["@id"]]["owningRelationship"]

    [result] = graph.evaluate()["feature_models"]
    assert not result["integrity_errors"]
    rows = {row["configuration"]: row for row in result["configurations"]}
    assert set(rows) == {"included", "excluded"} and all(row["valid"] for row in rows.values())
    for name, row in rows.items():
        selected = name == "included"
        assert (requirement in {r["element_id"] for r in row["active_requirements"]}) == selected
        cases = {case["element_id"]: case["verified_requirements"] for case in row["active_verification_cases"]}
        assert cases == ({direct: ["reportStatus"], wrapped: ["reportStatus"]} if selected else {})


def _projection_inputs(graph):
    elements, sources = graph.build()
    return {"elements": elements, "element_sources": sources, "model_sources": sorted(graph.model_documents),
            "library_source": graph.library, "kernel_source": graph.kernel}


@pytest.mark.parametrize("reader", ["evaluate", "writer"])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("fault", ["missing", "same-kind", "mixed-kind", "metadata", "method-only"])
def test_projection_requires_one_shared_definition_per_root(reader, reverse, fault):
    line = PlatformLine()
    graph = line.graph
    projection = {"package": "DE4SDV_SDVPlatformStack", "owner": "SDVPlatformStack", "label": "platform-stack"}
    model = {"projections": [projection]}
    if fault == "metadata":
        graph.kernel_record(line.model, "projection", {a: projection[k] for a, k in graph.names.projection_fields})
        model["projections"].append(dict(projection))
    elif fault == "missing":
        graph.by_id[graph.asset_owner]["declaredName"] = "OtherStack"
    elif fault == "method-only":
        graph.sources[graph.asset_owner] = "./" + evaluator.REQUIREMENTS_KERNEL_SOURCE
    else:
        kind = "PartDefinition" if fault == "same-kind" else "OccurrenceDefinition"
        graph.own(graph.asset_package, "OwningMembership", kind,
                  member_name="SDVPlatformStack", declaredName="SDVPlatformStack")
    if reverse:
        graph.elements.reverse()
    diagnostic = "duplicate projection root" if fault == "metadata" else "projection root"
    with pytest.raises(evaluator.PlemlShapeError, match=diagnostic + " DE4SDV_SDVPlatformStack::SDVPlatformStack"):
        if reader == "evaluate":
            graph.evaluate()
        else:
            configurator._root_metatypes(model, _projection_inputs(graph))


def test_excluded_owner_cannot_supply_variations_to_an_empty_shared_homonym():
    line = PlatformLine()
    graph = line.graph
    graph.sources[graph.asset_owner] = "./" + evaluator.REQUIREMENTS_KERNEL_SOURCE
    graph.own(graph.asset_package, "OwningMembership", "PartDefinition",
              member_name="SDVPlatformStack", declaredName="SDVPlatformStack")
    (model,) = graph.evaluate()["feature_models"]
    assert sorted(model["integrity_errors"]) == sorted(
        f"variation {name} is not owned by the projection owner DE4SDV_SDVPlatformStack::SDVPlatformStack"
        for name in line.variations
    )


@pytest.mark.parametrize("choice", ["vehicleApplication", "applicationMiddlewareAdapter"])
@pytest.mark.parametrize("target", ["variation", "variant"])
def test_projected_choices_must_be_shared_assets(choice, target):
    line = PlatformLine()
    members = line.variations[choice]
    element = members["@variation"] if target == "variation" else next(v for k, v in members.items() if k != "@variation")
    line.graph.sources[element] = "./" + evaluator.REQUIREMENTS_KERNEL_SOURCE
    (model,) = line.graph.evaluate()["feature_models"]
    assert any(choice in error and "living shared asset" in error for error in model["integrity_errors"])


@pytest.mark.parametrize("reverse", [False, True])
def test_projection_distinguishes_owners_by_package_and_source(reverse):
    line = PlatformLine()
    graph = line.graph
    first = {"package": "DE4SDV_SDVPlatformStack", "owner": "SDVPlatformStack", "label": "platform-stack"}
    second = {"package": "OtherAssets", "owner": "SDVPlatformStack", "label": "other"}
    graph.kernel_record(line.model, "projection", {a: second[k] for a, k in graph.names.projection_fields})
    package = graph.element("LibraryPackage", graph.assets, name="OtherAssets")
    graph.own(package, "OwningMembership", "ActionDefinition", member_name="SDVPlatformStack", name="SDVPlatformStack")
    for source in (graph.model, graph.library, graph.kernel, evaluator.REQUIREMENTS_KERNEL_SOURCE):
        decoy = graph.element("Package", source, declaredName="DE4SDV_SDVPlatformStack")
        graph.own(decoy, "OwningMembership", "OccurrenceDefinition",
                  member_name="SDVPlatformStack", declaredName="SDVPlatformStack")
    if reverse:
        graph.elements.reverse()
    (model,) = graph.evaluate()["feature_models"]
    assert not model["integrity_errors"] and model["projections"] == [first, second]
    assert configurator._root_metatypes(model, _projection_inputs(graph)) == {
        "DE4SDV_SDVPlatformStack::SDVPlatformStack": "PartDefinition", "OtherAssets::SDVPlatformStack": "ActionDefinition",
    }


def test_variability_digest_ignores_shared_asset_prose_edits_but_catches_structural_edits(tmp_path, monkeypatch):
    """Routine doc/comment edits in living shared assets stay valid with a provenance advisory;
    structural edits or non-shared-asset edits make the receipt stale."""
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))

    line = PlatformLine(PlemlGraph(library=evaluator.LIBRARY_SOURCE), governed=True)
    line.configure("member", "autoware", "noMiddleware", "linux", "noHypervisor", projection_name="Member")
    asset_path = line.graph.assets
    initial_asset = (
        'package DE4SDV_SDVPlatformStack {\n'
        '  part def SDVPlatformStack {\n'
        '    doc /* Initial prose description. */\n'
        '    attribute url = "https://de4sdv.org//not-a-comment";\n'
        '    variation part middleware {\n'
        '      variant part none;\n'
        '    }\n'
        '  }\n'
        '}\n'
    ).encode("utf-8")

    root = tmp_path / "tree"
    bundle = _make_bundle(line.graph, root, file_contents={asset_path: initial_asset})
    result = cli.write_receipts(bundle, tmp_path / "receipts", serializer=SERIALIZER, source_root=root)
    assert result["failures"] == []
    (receipt_path,) = result["receipts"]
    loaded = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert asset_path in loaded["variability_digests"]
    assert MODEL not in loaded["variability_digests"]
    assert SCOPE not in loaded["variability_digests"]

    # 1. Edit anonymous doc /* ... */, add line & block comments, change whitespace -> STILL VALID + advisory!
    prose_edited = (
        '// Leading file comment added\n'
        'package DE4SDV_SDVPlatformStack {\n'
        '  /* Block comment added */\n'
        '  part def SDVPlatformStack {\n'
        '    doc /* Updated prose description with new guidance. */\n'
        '    attribute url = "https://de4sdv.org//not-a-comment";\n'
        '    variation part middleware {\n'
        '      doc /* Newly added doc block */\n'
        '      variant part none;\n'
        '    }\n'
        '  }\n'
        '}\n'
    ).encode("utf-8")
    (root / asset_path).write_bytes(prose_edited)
    assert receipts.replay_committed(tmp_path / "receipts", root) == []
    advisories = receipts.source_advisories(loaded, root)
    assert advisories == [f"{asset_path}: prose-only change since serialization; variability structure unchanged"]

    # 2. Structural edit (adding a variant) -> IMMEDIATELY STALE!
    struct_edited = prose_edited.replace(b"variant part none;", b"variant part none;\n      variant part extra;")
    (root / asset_path).write_bytes(struct_edited)
    with pytest.raises(receipts.StaleReceipt, match="variability structure changed"):
        receipts.replay(receipt_path, root)

    # 3. Changing string literal containing // -> IMMEDIATELY STALE (lexer preserves string literals)!
    url_edited = prose_edited.replace(b"https://de4sdv.org//not-a-comment", b"https://de4sdv.org//changed")
    (root / asset_path).write_bytes(url_edited)
    with pytest.raises(receipts.StaleReceipt, match="variability structure changed"):
        receipts.replay(receipt_path, root)

    # 4. Tampering variability_digests to cover a feature model is refused!
    (root / asset_path).write_bytes(prose_edited)
    tampered = json.loads(receipt_path.read_text(encoding="utf-8"))
    tampered["variability_digests"][MODEL] = receipts.variability_sha256((root / MODEL).read_bytes())
    receipt_path.write_text(json.dumps(tampered, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with pytest.raises(receipts.StaleReceipt, match="must be checked by full file digest"):
        receipts.replay(receipt_path, root)


# -- unified @PLEML::FCFGB product-model generator + live SysIDE check ----------------------------


def test_unified_pleml_fcfgb_product_model_generation_and_syside_validation(tmp_path, monkeypatch):
    """configure_variant.py emits a unified @PLEML::FCFGB SysML v2 product model covering requirements,
    nested architecture variations (part + action), derived adapter, and [1]/[0] optionals."""
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))

    ctx = _build_multi_layer_mbple_graph()
    ctx["configure"]("scoreWithPed", mw_feature=ctx["score"], ped_on=True, projection_name="ScoreWithPed",
                     description="Candidate product with S-CORE and pedestrian detection.")
    ctx["configure"]("standaloneCore", mw_feature=ctx["no_mw"], ped_on=False, projection_name="StandaloneCore",
                     description="Standalone core product.")

    root = tmp_path / "tree"
    monkeypatch.syspath_prepend(str(root))
    result = cli.write_receipts(_make_bundle(ctx["graph"], root), tmp_path / "receipts",
                                serializer=SERIALIZER, source_root=root)
    assert result["failures"] == []
    (receipt_path,) = result["receipts"]

    # Generate both configurations under auto format (auto-selects unified @PLEML::FCFGB format).
    rec1, model1, cfg1, writer1, assets1 = configurator.load_receipt_configuration(
        receipt_path, "scoreWithPed", root=root
    )
    rendered_score = configurator.receipt_projection(receipt_path, rec1, model1, cfg1, writer1, assets1, root=root)
    assert "package DE4SDV_ScoreWithPedProductModel {" in rendered_score
    assert "private import PLEML::FCFGB;" in rendered_score
    assert 'featureConfiguration = "scoreWithPed";' in rendered_score
    assert 'featureModel = "VehicleProductLineFeatureModel";' in rendered_score
    assert "Governed scope admitted: false." in rendered_score
    assert "requirement def ScoreWithPedRequirements :> VehicleRequirementsRoot {" in rendered_score
    assert "requirement :>> middlewareReq = middlewareReq::scoreReq;" in rendered_score
    assert "requirement :>> pedestrianReq[1];" in rendered_score
    assert "part def ScoreWithPed :> VehicleSystemRoot {" in rendered_score
    assert "part :>> subsystem {" in rendered_score
    assert "part :>> middleware = middleware::eclipseSCORE;" in rendered_score
    assert "action :>> transportStep = transportStep::scoreStep;" in rendered_score
    assert "part :>> applicationMiddlewareAdapter = applicationMiddlewareAdapter::autowareToSCORE;" in rendered_score
    assert "part :>> pedestrianDetector[1];" in rendered_score
    assert "REQ-PED-LAT-001 (subject)" in rendered_score
    assert "REQ-PAIR-SCORE-001 (derived-variant)" in rendered_score
    assert "VC-PAIR-001" in rendered_score

    rec2, model2, cfg2, writer2, assets2 = configurator.load_receipt_configuration(
        receipt_path, "standaloneCore", root=root
    )
    rendered_core = configurator.receipt_projection(receipt_path, rec2, model2, cfg2, writer2, assets2, root=root)
    assert "requirement :>> pedestrianReq[0];" in rendered_core
    assert "part :>> pedestrianDetector[0];" in rendered_core
    assert "part :>> middleware = middleware::none;" in rendered_core
    assert "action :>> transportStep = transportStep::directStep;" in rendered_core

    # If local licensed SysIDE and pinned PLEML library are installed, validate the generated product models live!
    syside_bin = shutil.which("syside") or (
        str(Path.home() / ".local/bin/syside") if (Path.home() / ".local/bin/syside").is_file() else None
    )
    pleml_lib = ROOT / pleml_package.LIBRARY_PATH
    if syside_bin and pleml_lib.is_file():
        shared_sysml = tmp_path / "shared_assets.sysml"
        shared_sysml.write_text(
            "package SyntheticVehicleReqs {\n"
            "  requirement def VehicleRequirementsRoot {\n"
            "    variation requirement middlewareReq {\n"
            "      variant requirement scoreReq;\n"
            "      variant requirement noneReq;\n"
            "    }\n"
            "    requirement pedestrianReq[0..1];\n"
            "  }\n"
            "}\n"
            "package SyntheticVehicleArch {\n"
            "  part def MiddlewareSubsystem {\n"
            "    variation part middleware {\n"
            "      variant part eclipseSCORE;\n"
            "      variant part none;\n"
            "    }\n"
            "    variation action transportStep {\n"
            "      variant action scoreStep;\n"
            "      variant action directStep;\n"
            "    }\n"
            "  }\n"
            "  part def VehicleSystemRoot {\n"
            "    variation part vehicleApplication {\n"
            "      variant part autoware;\n"
            "    }\n"
            "    variation part applicationMiddlewareAdapter {\n"
            "      variant part autowareToSCORE;\n"
            "      variant part none;\n"
            "    }\n"
            "    part subsystem : MiddlewareSubsystem;\n"
            "    part pedestrianDetector[0..1];\n"
            "  }\n"
            "}\n",
            encoding="utf-8",
        )
        prod_score = tmp_path / "score_product.sysml"
        prod_core = tmp_path / "core_product.sysml"
        prod_score.write_text(rendered_score + "\n", encoding="utf-8")
        prod_core.write_text(rendered_core + "\n", encoding="utf-8")
        check = subprocess.run(
            [syside_bin, "check", str(pleml_lib), str(shared_sysml), str(prod_score), str(prod_core)],
            capture_output=True, text=True, check=False, timeout=60,
        )
        assert check.returncode == 0, f"syside check failed:\n{check.stdout}\n{check.stderr}"


@pytest.mark.parametrize("enabled", [False, True])
def test_performed_action_keeps_its_keyword_through_receipt_replay(tmp_path, monkeypatch, enabled):
    """The performer references a package action. It does not own another composite action."""
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]
    shared = graph.own(ctx["veh_pkg"], "OwningMembership", "ActionUsage",
                       member_name="reviewScene", declaredName="reviewScene")
    # Short-form perform: the serialized effective name comes from the performed action.
    entry = graph.own(ctx["veh_root"], "FeatureMembership", "PerformActionUsage",
                      member_name="reviewScene", name="reviewScene", isComposite=False)
    graph.relate(entry, "ReferenceSubsetting", general=ref(shared), subsettedFeature=ref(shared),
                 specific=ref(entry), subsettingFeature=ref(entry))
    graph.multiplicity(entry, 0, 1)
    graph.binding(entry, ctx["ped"], name="sceneReviewBinding")
    local = graph.optional_element(ctx["veh_root"], "recordScene", kind="ActionUsage")
    graph.binding(local, ctx["ped"], name="sceneRecordBinding")
    ctx["configure"]("sceneTrial", mw_feature=ctx["score"], ped_on=enabled,
                     projection_name="SceneTrial", description="Scene review and recording.")

    root = tmp_path / "tree"
    monkeypatch.syspath_prepend(str(root))
    result = cli.write_receipts(_make_bundle(graph, root), tmp_path / "receipts",
                                serializer=SERIALIZER, source_root=root)
    assert result["failures"] == []
    (path,) = result["receipts"]
    args = configurator.load_receipt_configuration(path, "sceneTrial", root=root)
    resolutions = {opt["element_id"]: opt for opt in args[2]["optional_resolutions"]}
    assert shared not in resolutions
    for element, kind, name in ((entry, "PerformActionUsage", "reviewScene"), (local, "ActionUsage", "recordScene")):
        opt = resolutions[element]
        assert opt["kind"] == kind and opt["path_kinds"] == [kind]
        assert opt["path"] == [name] and opt["projection_owner"] == "SyntheticVehicleArch::VehicleSystemRoot"
        assert opt["active"] is enabled and opt["multiplicity"] == int(enabled)
    rendered = configurator.receipt_projection(path, *args, root=root)
    actions = [line.strip() for line in rendered.splitlines() if "action :>>" in line and "Scene[" in line]
    assert sorted(actions) == [f"action :>> recordScene[{int(enabled)}];",
                               f"perform action :>> reviewScene[{int(enabled)}];"]


def test_adr0027_decision4_direct_plus_subject_requirement_needs_both_features():
    """A requirement bound to feature A whose subject is bound to feature B is active only when both apply."""
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]
    # Requirement with subject ped_sub_def (bound to ped) AND its own direct binding to score (different feature!).
    combo_req = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementUsage",
                          member_name="reqPedestrianOnSCORE",
                          declaredName="reqPedestrianOnSCORE",
                          declaredShortName="REQ-PED-SCORE-COMBO", isVariation=False)
    graph.subject(combo_req, "detector", ctx["ped_sub_def"])
    graph.binding(combo_req, ctx["score"], name="comboReqSCOREBinding")
    ctx["configure"]("bothOn", mw_feature=ctx["score"], ped_on=True)
    ctx["configure"]("onlyScore", mw_feature=ctx["score"], ped_on=False)

    fm = graph.evaluate()["feature_models"][0]
    assert fm["integrity_errors"] == []
    by_cfg = {c["configuration"]: c for c in fm["configurations"]}
    both_reqs = {r["short_name"]: r["binding_mode"] for r in by_cfg["bothOn"]["active_requirements"] if r["short_name"]}
    only_score_reqs = {r["short_name"] for r in by_cfg["onlyScore"]["active_requirements"] if r["short_name"]}
    assert both_reqs["REQ-PED-SCORE-COMBO"] == "direct+subject"
    assert "REQ-PED-SCORE-COMBO" not in only_score_reqs


def test_derived_requirement_and_its_case_follow_both_the_pair_and_the_subject(tmp_path, monkeypatch):
    """The derived link alone cannot explain why the same adapter gives different obligations."""
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]
    requirement = ctx["pair_req"]
    # The fixture's pedestrian detector already requires S-CORE. Use an independent subject.
    recorder = graph.own(ctx["veh_pkg"], "OwningMembership", "PartDefinition",
                         member_name="Recorder", declaredName="Recorder", isVariation=False)
    recording = graph.feature(ctx["root_tree"], "recording", (0, 1))
    graph.binding(recorder, recording, name="recorderBinding")
    graph.subject(requirement, "recorder", recorder)
    selections = {
        "both": (ctx["score"], True),
        "pairOnly": (ctx["score"], False),
        "subjectOnly": (ctx["no_mw"], True),
        "neither": (ctx["no_mw"], False),
    }
    for name, (middleware, enabled) in selections.items():
        cfg = ctx["configure"](name, mw_feature=middleware, ped_on=False, projection_name=name.capitalize())
        graph.setting(cfg, recording, (1, 1) if enabled else (0, 0))

    root = tmp_path / "tree"
    monkeypatch.syspath_prepend(str(root))
    result = cli.write_receipts(_make_bundle(graph, root), tmp_path / "receipts",
                                serializer=SERIALIZER, source_root=root)
    assert not result["failures"]
    [path] = result["receipts"]
    [model] = receipts.replay(path, root)["evaluation"]["feature_models"]
    assert not model["integrity_errors"]
    rows = {row["configuration"]: row for row in model["configurations"]}
    assert rows.keys() == selections.keys() and len(model["configurations"]) == len(rows)
    modes = {}
    for name, row in rows.items():
        assert row["valid"], row["reasons"]
        active = name == "both"
        [adapter] = [item for item in row["derived_variants"] if item["variation"] == "applicationMiddlewareAdapter"]
        assert adapter["variant"] == ("autowareToSCORE" if name in {"both", "pairOnly"} else "none")
        requirements = [item for item in row["active_requirements"] if item["element_id"] == requirement]
        cases = [item for item in row["active_verification_cases"] if item["element_id"] == ctx["vc_pair"]]
        assert len(requirements) == len(cases) == int(active)
        [record] = [item for key in ("active_elements", "inactive_elements") for item in row[key]
                    if item["element_id"] == requirement]
        assert (record in row["active_elements"]) == active
        modes[name] = record["binding_mode"]
        if active:
            assert requirements[0]["binding_mode"] == modes[name]
            assert cases[0]["binding_mode"] == "verified-requirement"
        inputs = configurator.load_receipt_configuration(path, name, root=root)
        rendered = configurator.receipt_projection(path, *inputs, root=root, output_format="pleml")
        assert ("REQ-PAIR-SCORE-001" in rendered) == active
        assert ("VC-PAIR-001" in rendered) == active
        if active:
            assert "REQ-PAIR-SCORE-001 (derived-variant+subject)" in rendered
    assert modes == {name: "derived-variant+subject" for name in selections}


def test_unbound_subject_does_not_repeat_the_constraint_of_its_owner():
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]
    recorder = graph.own(ctx["veh_pkg"], "OwningMembership", "PartDefinition",
                         member_name="Recorder", declaredName="Recorder")
    graph.subject(ctx["pair_req"], "recorder", recorder)
    graph.subject(ctx["vc_pair"], "recorder", recorder)
    ctx["configure"]("pair", mw_feature=ctx["score"], ped_on=False)
    (model,) = graph.evaluate()["feature_models"]
    (row,) = model["configurations"]
    assert not model["integrity_errors"] and row["valid"]
    modes = {r["element_id"]: r["binding_mode"] for key in ("active_requirements", "active_verification_cases")
             for r in row[key]}
    assert (modes[ctx["pair_req"]], modes[ctx["vc_pair"]]) == ("derived-variant", "verified-requirement")


def test_derived_links_report_the_verified_requirement_and_container_constraints():
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]
    adapter = ctx["adapter_var"]["autowareToSCORE"]
    case = graph.verification_case(ctx["verif_pkg"], "VerifyAdapterLatency", [ctx["subject_bound_req"]])
    graph.derived_variant_binding(case, adapter, name="adapterLatencyCheck")

    group = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementDefinition",
                      member_name="RecordingRequirements", declaredName="RecordingRequirements", isVariation=False)
    graph.binding(group, ctx["ped"], name="recordPedestrianDetection")
    target = ctx["pair_req"]
    member = graph.own(group, "RequirementConstraintMembership", "RequirementUsage", isVariation=False)
    graph.relate(member, "ReferenceSubsetting", referencedFeature=ref(target), subsettedFeature=ref(target),
                 general=ref(target), specific=ref(member), subsettingFeature=ref(member))

    for name in ("on", "off"):
        ctx["configure"](name, mw_feature=ctx["score"], ped_on=name == "on")
    [model] = graph.evaluate()["feature_models"]
    assert not model["integrity_errors"]
    rows = {row["configuration"]: row for row in model["configurations"]}
    assert set(rows) == {"on", "off"}
    for name, row in rows.items():
        assert row["valid"], row["reasons"]
        key = "active_elements" if name == "on" else "inactive_elements"
        modes = {item["element_id"]: item["binding_mode"] for item in row[key]}
        assert {case, target} <= modes.keys()
        assert (modes[case], modes[target]) == ("derived-variant+verified-requirement", "derived-variant+container")
        summaries = [item["binding_mode"] for item in row["active_verification_cases"] if item["element_id"] == case]
        assert summaries == (["derived-variant+verified-requirement"] if name == "on" else [])


def test_real_committed_receipt_renders_valid_pleml_fcfgb_product_model(tmp_path):
    """--format pleml on the live committed sdv_product_line receipt emits valid SysML v2 with @FCFGB."""
    from scripts import validate_sysml

    receipt = ROOT / "model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json"
    output = tmp_path / "aebs_pleml.sysml"
    run = subprocess.run(
        [
            sys.executable,
            str(CONFIGURATOR_PATH),
            "--receipt", str(receipt),
            "--configuration", "aebsAutowareLinuxLidarCamera",
            "--format", "pleml",
            "--output", str(output),
        ],
        capture_output=True, text=True, cwd=ROOT, check=False, timeout=120,
    )
    assert run.returncode == 0, run.stderr
    committed = ROOT / "model-based-product-line-engineering/product-models/aebs_autoware_linux_lidar_camera.sysml"
    assert output.read_bytes() == committed.read_bytes()
    # Check membership even on hosts without Syside. The exclusion also applies to the root itself.
    relative = committed.relative_to(ROOT)
    assert validate_sysml.EXCLUDED_PART not in relative.parts and any(
        committed in validate_sysml.model_files(ROOT, root) for root in validate_sysml.MODEL_PATHS
        if relative.is_relative_to(root)
    ), f"{relative} missing from validation inputs"
    text = output.read_text(encoding="utf-8")
    assert "private import PLEML::FCFGB;" in text
    assert 'featureConfiguration = "aebsAutowareLinuxLidarCamera";' in text
    assert "Governed scope admitted: true." in text
    assert "part def AEBSAutowareLinuxLidarCamera :> SDVPlatformStack {" in text

    syside_bin = shutil.which("syside") or (
        str(Path.home() / ".local/bin/syside") if (Path.home() / ".local/bin/syside").is_file() else None
    )
    pleml_lib = ROOT / pleml_package.LIBRARY_PATH
    if syside_bin and pleml_lib.is_file():
        # The checked roots already include the byte-identical product. Do not load its package twice.
        check = subprocess.run(
            validate_sysml.check_command(syside_bin),
            capture_output=True, text=True, cwd=ROOT, check=False, timeout=90,
        )
        assert check.returncode == 0, f"syside check failed:\n{check.stdout}\n{check.stderr}"


# -- Bucket B audit regression & real-export shadow guards (R12-R17, R19) -------------------------


def test_r12_cli_receipts_writes_variability_digests_and_compare_handles_prose_only(tmp_path, monkeypatch):
    """CLI `receipts` defaults --source-root to ROOT so variability_digests is live; compare_with_committed
    accepts prose-only shared-asset changes when variability_digests and evaluation stay identical."""
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))

    root = tmp_path / "tree"
    ctx = _build_multi_layer_mbple_graph()
    ctx["configure"]("scoreCfg", mw_feature=ctx["score"], ped_on=True, projection_name="ScoreCfg")
    bundle = _make_bundle(ctx["graph"], root)
    bundle_file = tmp_path / "bundle.json"
    bundle.write(bundle_file)

    monkeypatch.setattr(cli, "ROOT", root)
    out1 = tmp_path / "out1"
    rc = cli.main([
        "receipts", "--bundle", str(bundle_file), "--serializer-version", "0.10.3",
        "--executor-revision", "e" * 40, "--out", str(out1),
    ])
    assert rc == 0
    receipt_path = out1 / "z_vehicle_root.receipt.json"
    loaded1 = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert ctx["arch_asset_doc"] in loaded1.get("variability_digests", {})
    assert len(loaded1["variability_digests"]) >= 1

    # Simulate prose-only edit to shared asset and fresh serialization with updated Documentation element.
    asset_file = root / ctx["arch_asset_doc"]
    asset_file.write_text(asset_file.read_text(encoding="utf-8") + "\n/* prose-only edit */\n", encoding="utf-8")
    ctx2 = _build_multi_layer_mbple_graph()
    ctx2["configure"]("scoreCfg", mw_feature=ctx2["score"], ped_on=True, projection_name="ScoreCfg")
    ctx2["graph"].documentation(ctx2["veh_root"], "Updated doc comment only.")
    bundle2 = _make_bundle(ctx2["graph"], root)
    out2 = tmp_path / "out2"
    res2 = cli.write_receipts(bundle2, out2, serializer=SERIALIZER, source_root=root)
    assert res2["failures"] == []
    # Elements differ in Documentation body, yet compare_with_committed accepts prose-only shared-asset delta.
    assert receipts._elements_identity(receipt_path) != receipts._elements_identity(res2["receipts"][0])
    assert receipts.compare_with_committed(res2["receipts"], out1) == []

    # Mutating a feature-model element still fails compare_with_committed strictly.
    ctx3 = _build_multi_layer_mbple_graph()
    ctx3["configure"]("scoreCfg", mw_feature=ctx3["score"], ped_on=True, projection_name="ScoreCfg")
    ctx3["graph"].documentation(ctx3["root_tree"], "Feature-model doc change must fail compare.")
    out3 = tmp_path / "out3"
    res3 = cli.write_receipts(_make_bundle(ctx3["graph"], root), out3, serializer=SERIALIZER, source_root=root)
    assert receipts.compare_with_committed(res3["receipts"], out1) != []


def test_r13_real_syside_vc_usage_typing_and_requirement_subject_shapes():
    """VerificationCaseUsage : VerificationCaseDefinition, RequirementUsage : RequirementDefinition,
    Subsetting subjects, FeatureValue subjects, and truthful verified-requirement mode."""
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]

    # 1. Real DE4SDV VC pattern: VerificationCaseDefinition owns objective { verify req; },
    #    VerificationCaseUsage is typed by VerificationCaseDefinition via FeatureTyping.
    vc_def = graph.verification_case(ctx["verif_pkg"], "PedLatencyVCDef", [ctx["subject_bound_req"]],
                                     short="VC-PED-DEF")
    vc_usage = graph.own(ctx["verif_pkg"], "OwningMembership", "VerificationCaseUsage",
                         member_name="vcPedLatency", declaredName="vcPedLatency",
                         declaredShortName="VC-PED-USE")
    graph.typed(vc_usage, vc_def)

    # 2. Real DE4SDV RequirementUsage with subject via Subsetting (subject s :> pedestrianDetector)
    #    and another RequirementUsage with subject via FeatureValue (subject s = pedestrianDetector).
    req_sub = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementUsage",
                        member_name="reqPedSubsetting", declaredName="reqPedSubsetting",
                        declaredShortName="REQ-PED-SUBSET", isVariation=False)
    subj_sub = graph.own(req_sub, "SubjectMembership", "ReferenceUsage",
                         member_name="s", declaredName="s")
    graph.subsets(subj_sub, ctx["ped_detector"])

    req_val = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementUsage",
                        member_name="reqPedFeatureVal", declaredName="reqPedFeatureVal",
                        declaredShortName="REQ-PED-FVAL", isVariation=False)
    subj_val = graph.own(req_val, "SubjectMembership", "ReferenceUsage",
                         member_name="s", declaredName="s")
    graph.reference_value(subj_val, [ctx["ped_detector"]])

    # 3. RequirementUsage typed by a bound RequirementDefinition (inherits definition binding).
    pair_req_def = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementDefinition",
                             member_name="PairReqDef", declaredName="PairReqDef", isVariation=False)
    graph.derived_variant_binding(pair_req_def, ctx["adapter_var"]["autowareToSCORE"],
                                  name="pairReqDefFollowsSCORERule")
    req_use_typed = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementUsage",
                              member_name="reqPairUsage", declaredName="reqPairUsage",
                              declaredShortName="REQ-PAIR-USE", isVariation=False)
    graph.typed(req_use_typed, pair_req_def)

    ctx["configure"]("allOn", mw_feature=ctx["score"], ped_on=True)
    ctx["configure"]("allOff", mw_feature=ctx["no_mw"], ped_on=False)

    fm = graph.evaluate()["feature_models"][0]
    assert fm["integrity_errors"] == []
    by_cfg = {c["configuration"]: c for c in fm["configurations"]}

    on_reqs = {r["short_name"]: r["binding_mode"] for r in by_cfg["allOn"]["active_requirements"] if r["short_name"]}
    off_reqs = {r["short_name"] for r in by_cfg["allOff"]["active_requirements"] if r["short_name"]}
    assert on_reqs["REQ-PED-SUBSET"] == "subject"
    assert on_reqs["REQ-PED-FVAL"] == "subject"
    assert on_reqs["REQ-PAIR-USE"] == "definition"
    assert "REQ-PED-SUBSET" not in off_reqs
    assert "REQ-PED-FVAL" not in off_reqs
    assert "REQ-PAIR-USE" not in off_reqs

    on_vcs = {v["short_name"]: v["binding_mode"] for v in by_cfg["allOn"]["active_verification_cases"] if v["short_name"]}
    off_vcs = {v["short_name"] for v in by_cfg["allOff"]["active_verification_cases"] if v["short_name"]}
    assert on_vcs["VC-PED-USE"] == "verified-requirement"
    assert on_vcs["VC-PAIR-001"] == "verified-requirement"
    assert "VC-PED-USE" not in off_vcs
    assert "VC-PAIR-001" not in off_vcs


def test_r13_real_genuine_export_resolves_verification_cases_and_requirement_subjects():
    """Real-export shadow guard: pleml_configuration resolves Requirement subject targets on the genuine
    SysIDE 0.10.3 inc-aebs-010 export and evaluates all 3 real committed receipts cleanly."""
    import gzip

    export_path = ROOT / "tests" / "fixtures" / "genuine_export" / "inc-aebs-010.json.gz"
    bundle = json.loads(gzip.decompress(export_path.read_bytes()).decode("utf-8"))
    elements = bundle["elements"]
    element_sources = bundle["element_sources"]
    # Exercise _Graph structural traversal directly on real SysIDE 0.10.3 export JSON.
    graph = evaluator._Graph(elements, element_sources)
    reqs = [eid for eid, elem in graph.by_id.items() if elem.get("@type") in ("RequirementUsage", "RequirementDefinition")]
    req_with_subjects = [eid for eid in reqs if graph.subject_targets(eid)]
    assert len(reqs) >= 50 and len(req_with_subjects) >= 20, (
        f"expected real Requirement subjects to resolve on genuine export (got {len(req_with_subjects)}/{len(reqs)})"
    )
    # Also verify real committed PLEML elements replay cleanly through the updated evaluator.
    committed = ROOT / "model-based-product-line-engineering" / "feature-models" / "receipts"
    assert receipts.replay_committed(committed, ROOT) == []


def test_r14_uncomposed_separate_tree_cross_tree_constraint_refused():
    """Cross-tree xor/requires targeting an uncomposed separate #featureTree must fail closed (PlemlShapeError)."""
    graph = PlemlGraph(model=MODEL)
    graph.shared_assets("SyntheticSharedAssets", "SyntheticStack")
    t1 = graph.tree_definition("TreeOneDef", short="PL-ONE")
    f1 = graph.feature(t1, "featA", (0, 1))
    graph.feature_model("ModelOne", projection={"package": "SyntheticSharedAssets", "owner": "SyntheticStack", "label": "s"},
                        tree_definition=t1)

    doc2 = "model-based-product-line-engineering/feature-models/separate_tree.sysml"
    graph.model_document(doc2, "TreeTwo")
    t2 = graph.tree_definition("TreeTwoDef", short="PL-TWO")
    f2 = graph.feature(t2, "featB", (0, 1))
    graph.feature_model("ModelTwo", projection={"package": "SyntheticSharedAssets", "owner": "SyntheticStack", "label": "s"},
                        tree_definition=t2)
    # Cross-tree xor to uncomposed separate tree t2 (t1 does NOT compose t2).
    graph.xor(f1, [f2], short="C-UNCOMPOSED-XOR")

    with pytest.raises(evaluator.PlemlShapeError, match="separate uncomposed tree"):
        graph.evaluate(model_sources=[MODEL, doc2])


def test_r15_optional_container_with_nested_variation_renders_valid_sysml(tmp_path, monkeypatch):
    """An optional [0..1] container owning a nested variation emits `part :>> subsystem[1] { ... }`
    when selected and `part :>> subsystem[0];` without nested block when deselected (verified with syside)."""
    monkeypatch.setattr(receipts, "model_contract", lambda root=ROOT: synthetic_contract())
    monkeypatch.setattr(receipts, "SCOPE_SOURCE", SCOPE)
    monkeypatch.setattr(receipts, "validate_scope_elements", _synthetic_scope_validator)
    monkeypatch.setattr(receipts, "pinned_library", lambda: dict(SYNTHETIC_LIBRARY))

    graph = PlemlGraph(model=MODEL, library=evaluator.LIBRARY_SOURCE)
    graph.governed_scope(GOVERNED_SETS)
    root_def = graph.shared_assets("OptContainerPkg", "OptVehicleRoot", document=ASSETS)
    arch_pkg = graph.asset_package
    sub_def = graph.own(arch_pkg, "OwningMembership", "PartDefinition",
                        member_name="OptSubsystem", declaredName="OptSubsystem")
    mode_variants = graph.variation("mode", ("fast", "safe"), owner=sub_def)
    sub_usage = graph.optional_element(root_def, "subsystem", kind="PartUsage")
    graph.typed(sub_usage, sub_def)

    tree = graph.tree_definition("OptFeatureTree", short="PL-OPT")
    # Optional [0..1] parent feature holding a mode group (also tests P9!).
    sub_feat = graph.feature(tree, "subsystemOpt", (0, 1), short="F-SUB-OPT")
    mode_grp = graph.feature(sub_feat, "modeGroup", (1, 1), short="F-MODE")
    fast_f = graph.feature(sub_feat, "fastMode", (0, 1), subsets=mode_grp, short="F-FAST")
    safe_f = graph.feature(sub_feat, "safeMode", (0, 1), subsets=mode_grp, short="F-SAFE")
    fm = graph.feature_model("OptFeatureModel",
                             projection={"package": "OptContainerPkg", "owner": "OptVehicleRoot", "label": "opt"},
                             tree_definition=tree)

    graph.binding(sub_usage, sub_feat, name="subsystemOptBinding")
    graph.binding(mode_variants["fast"], fast_f, name="modeFastBinding")
    graph.binding(mode_variants["safe"], safe_f, name="modeSafeBinding")

    # Config 1: subsystem enabled with fastMode.
    c1 = graph.configuration(fm, "optOn", tree, projection_name="OptOn")
    s1 = graph.setting(c1, sub_feat, (1, 1))
    graph.setting(s1, mode_grp, (1, 1), [fast_f])
    graph.setting(s1, fast_f, (1, 1))
    graph.setting(s1, safe_f, (0, 0))

    # Config 2: subsystem deselected.
    c2 = graph.configuration(fm, "optOff", tree, projection_name="OptOff")
    graph.setting(c2, sub_feat, (0, 0))

    root = tmp_path / "tree"
    monkeypatch.syspath_prepend(str(root))
    result = cli.write_receipts(_make_bundle(graph, root), tmp_path / "receipts",
                                serializer=SERIALIZER, source_root=root)
    assert result["failures"] == []
    (receipt_path,) = result["receipts"]

    r1, m1, cfg1, w1, a1 = configurator.load_receipt_configuration(receipt_path, "optOn", root=root)
    out_on = configurator.receipt_projection(receipt_path, r1, m1, cfg1, w1, a1, root=root, output_format="pleml")
    assert "part :>> subsystem[1] {" in out_on
    assert "part :>> mode = mode::fast;" in out_on
    assert "part :>> subsystem[1];" not in out_on

    r2, m2, cfg2, w2, a2 = configurator.load_receipt_configuration(receipt_path, "optOff", root=root)
    out_off = configurator.receipt_projection(receipt_path, r2, m2, cfg2, w2, a2, root=root, output_format="pleml")
    assert "part :>> subsystem[0];" in out_off
    assert "part :>> subsystem {" not in out_off

    for args, expected in (((r1, m1, cfg1, w1, a1), out_on), ((r2, m2, cfg2, w2, a2), out_off)):
        assert args[4] == ASSETS
        assert configurator.receipt_projection(receipt_path, *args, root=root) == expected
        with pytest.raises(ValueError, match="legacy projection.*--format pleml"):
            configurator.receipt_projection(receipt_path, *args, root=root, output_format="legacy")

    syside_bin = shutil.which("syside") or (
        str(Path.home() / ".local/bin/syside") if (Path.home() / ".local/bin/syside").is_file() else None
    )
    pleml_lib = ROOT / pleml_package.LIBRARY_PATH
    if syside_bin and pleml_lib.is_file():
        shared = tmp_path / "opt_shared.sysml"
        shared.write_text(
            "package OptContainerPkg {\n"
            "  part def OptSubsystem {\n"
            "    variation part mode {\n"
            "      variant part fast;\n"
            "      variant part safe;\n"
            "    }\n"
            "  }\n"
            "  part def OptVehicleRoot {\n"
            "    part subsystem[0..1] : OptSubsystem;\n"
            "  }\n"
            "}\n",
            encoding="utf-8",
        )
        p_on = tmp_path / "opt_on.sysml"
        p_off = tmp_path / "opt_off.sysml"
        p_on.write_text(out_on + "\n", encoding="utf-8")
        p_off.write_text(out_off + "\n", encoding="utf-8")
        check = subprocess.run(
            [syside_bin, "check", str(pleml_lib), str(shared), str(p_on), str(p_off)],
            capture_output=True, text=True, check=False, timeout=60,
        )
        assert check.returncode == 0, f"syside check failed:\n{check.stdout}\n{check.stderr}"


@pytest.mark.parametrize("typed", [False, True], ids=["inline", "typed"])
def test_optional_child_follows_its_projected_parent_without_deselecting_the_feature(typed):
    """The winter option still heats the cab when there is no sensor to heat."""
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Vehicle")
    package = graph.asset_package
    sensor = graph.optional_element(root, "sensor")
    owner = sensor
    if typed:
        owner = graph.own(package, "OwningMembership", "PartDefinition",
                          member_name="Sensor", declaredName="Sensor")
        graph.typed(sensor, owner)
    heater = graph.optional_element(owner, "heater")
    cab = graph.optional_element(root, "cabHeater")
    req = graph.own(package, "OwningMembership", "RequirementUsage", member_name="defrost",
                    declaredName="defrost", declaredShortName="REQ-DEFROST", isVariation=False)
    subject = graph.own(req, "SubjectMembership", "ReferenceUsage", member_name="unit", declaredName="unit")
    graph.subsets(subject, heater)
    case = graph.verification_case(package, "DefrostCheck", [req])
    usage = graph.own(package, "OwningMembership", "VerificationCaseUsage",
                      member_name="defrostCheck", declaredName="defrostCheck")
    graph.typed(usage, case)

    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    sensing = graph.feature(tree, "sensing", (0, 1))
    winter = graph.feature(tree, "winter", (0, 1))
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Vehicle", "label": "vehicle"})
    graph.binding(sensor, sensing)
    graph.binding(heater, winter)
    graph.binding(cab, winter)
    choices = {"both": (1, 1), "sensorOnly": (1, 0), "neither": (0, 0), "winterOnly": (0, 1)}
    for name, (present, cold) in choices.items():
        config = graph.configuration(model, name, tree)
        graph.setting(config, sensing, (present, present))
        graph.setting(config, winter, (cold, cold))

    result, = graph.evaluate()["feature_models"]
    assert result["integrity_errors"] == []
    rows = {row["configuration"]: row for row in result["configurations"]}
    assert rows.keys() == choices.keys()
    for name, (present, cold) in choices.items():
        row = rows[name]
        assert row["valid"] and ("winter" in row["selected"]) == bool(cold)
        heated = present and cold
        expected = {sensor: present, heater: heated, cab: cold}
        assert {e["element_id"] for e in row["active_elements"]} == {k for k, v in expected.items() if v}, name
        assert {e["element_id"] for e in row["inactive_elements"]} == {k for k, v in expected.items() if not v}
        assert {tuple(e["path"]): (e["active"], e["multiplicity"]) for e in row["optional_resolutions"]} == {
            ("sensor",): (bool(present), present), ("sensor", "heater"): (bool(heated), heated),
            ("cabHeater",): (bool(cold), cold),
        }
        assert {e["element_id"] for e in row["active_requirements"]} == ({req} if heated else set())
        assert {e["element_id"] for e in row["active_verification_cases"]} == ({case, usage} if heated else set())


def test_shared_subject_needs_one_complete_projected_path_not_every_path():
    graph = PlemlGraph(model=MODEL)
    vehicle = graph.shared_assets("Fleet", "Vehicle")
    package = graph.asset_package
    unit = graph.own(package, "OwningMembership", "PartDefinition", member_name="Unit", declaredName="Unit")
    rack = graph.optional_element(vehicle, "rack")
    left = graph.optional_element(rack, "left", typed_by=unit)
    right = graph.optional_element(vehicle, "right", typed_by=unit)
    req, case = _probe_obligation(graph, unit)

    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Vehicle", "label": "vehicle"})
    features = [graph.feature(tree, name, (0, 1)) for name in ("addRack", "addLeft", "addRight")]
    for slot, feature in zip((rack, left, right), features):
        graph.binding(slot, feature)
    choices = {"leftPath": (1, 1, 0), "rightPath": (0, 0, 1), "brokenPath": (0, 1, 0),
               "emptyRack": (1, 0, 0), "bothPaths": (1, 1, 1), "neither": (0, 0, 0)}
    for name, flags in choices.items():
        config = graph.configuration(model, name, tree)
        for feature, value in zip(features, flags):
            graph.setting(config, feature, (value, value))

    result, = graph.evaluate()["feature_models"]
    assert result["integrity_errors"] == []
    rows = {row["configuration"]: row for row in result["configurations"]}
    assert rows.keys() == choices.keys()
    for name, (has_rack, has_left, has_right) in choices.items():
        row = rows[name]
        assert row["valid"]
        present = (has_rack and has_left) or has_right
        assert [r["element_id"] for r in row["active_requirements"]] == ([req] if present else []), name
        assert [v["element_id"] for v in row["active_verification_cases"]] == ([case] if present else []), name


def _probe_obligation(graph, owner):
    probe = graph.own(owner, "FeatureMembership", "PartUsage", member_name="probe", declaredName="probe")
    req = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage", member_name="sense",
                    declaredName="sense", declaredShortName="REQ-SENSE", isVariation=False)
    subject = graph.own(req, "SubjectMembership", "ReferenceUsage", member_name="sensor", declaredName="sensor")
    graph.subsets(subject, probe)
    return req, graph.verification_case(graph.asset_package, "SenseCheck", [req])


def test_selected_variant_can_supply_a_shared_subject_but_not_through_an_absent_slot():
    _check_shared_subject("camera")


def test_variation_type_supplies_the_subject_through_either_selected_alternative():
    _check_shared_subject("@variation")


def test_independent_part_can_supply_a_subject_but_not_an_absent_slot():
    _check_shared_subject("camera", independent=True)


def _check_shared_subject(typed_member, *, independent=False):
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Vehicle")
    unit = graph.own(graph.asset_package, "OwningMembership", "PartDefinition", member_name="Unit", declaredName="Unit")
    spare = graph.optional_element(root, "spare", typed_by=unit)
    rack = graph.optional_element(root, "rack")
    variants = graph.variation("mode", ("camera", "other"), owner=rack)
    graph.typed(variants[typed_member], unit)
    req, case = _probe_obligation(graph, unit)
    shield = graph.optional_element(unit, "shield")
    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    add_spare = graph.feature(tree, "addSpare", (0, 1))
    add_rack = graph.feature(tree, "addRack", (0, 1))
    group = graph.feature(tree, "modeChoice", (1, 1))
    modes = [graph.feature(tree, name, (0, 1), subsets=group) for name in ("addCamera", "addOther")]
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Vehicle", "label": "vehicle"})
    graph.binding(spare, add_spare)
    graph.binding(rack, add_rack)
    graph.binding(shield, add_rack)
    graph.binding(variants["camera"], modes[0])
    graph.binding(variants["other"], modes[1])
    if independent:
        common = graph.own(graph.asset_package, "OwningMembership", "PartUsage", declaredName="common")
        graph.typed(common, unit)
        graph.binding(common, modes[1], name="commonBinding")
    choices = {"cameraOnly": (0, 1, 0), "otherOnly": (0, 1, 1), "both": (1, 1, 0),
               "missingRack": (0, 0, 0), "spareOnly": (1, 0, 1)}
    for name, (has_spare, has_rack, choice) in choices.items():
        config = graph.configuration(model, name, tree)
        graph.setting(config, add_spare, (has_spare, has_spare))
        graph.setting(config, add_rack, (has_rack, has_rack))
        graph.setting(config, group, (1, 1), [modes[choice]])
        for i, feature in enumerate(modes):
            value = int(i == choice)
            graph.setting(config, feature, (value, value))

    result, = graph.evaluate()["feature_models"]
    assert result["integrity_errors"] == []
    rows = {row["configuration"]: row for row in result["configurations"]}
    assert rows.keys() == choices.keys()
    for name, (has_spare, has_rack, choice) in choices.items():
        row = rows[name]
        assert row["valid"]
        variant = variants["other" if choice else "camera"]
        assert [v["variant_id"] for v in row["derived_variants"]] == [variant]
        present = has_spare or (has_rack and (typed_member == "@variation" or not choice))
        if independent and choice:
            present = True
        assert [r["element_id"] for r in row["active_requirements"]] == ([req] if present else []), name
        assert [v["element_id"] for v in row["active_verification_cases"]] == ([case] if present else []), name
        # A camera can supply the shield, but it cannot turn on spare.shield.
        active = {e["element_id"] for e in row["active_elements"]}
        assert (shield in active) == bool(present and has_rack), name
        shield_slot, = [o for o in row["optional_resolutions"] if o["element_id"] == shield]
        assert shield_slot["path"] == ["spare", "shield"]
        assert (shield_slot["active"], shield_slot["multiplicity"]) == (
            bool(has_spare and has_rack), has_spare and has_rack,
        ), name


@pytest.mark.parametrize("probe_first", [True, False])
def test_subject_and_its_typed_container_resolve_together_in_either_order(probe_first):
    _check_typed_subject(probe_first, bind_probe=True)


def test_typed_subject_does_not_count_its_own_requirement_as_a_condition():
    _check_typed_subject(False, bind_probe=False)


@pytest.mark.parametrize("bind_probe", [True, False])
def test_typed_subject_distinguishes_an_enclosing_condition_from_its_own(bind_probe):
    _check_typed_subject(False, bind_probe=bind_probe, bind_root=True)


def _check_typed_subject(probe_first, *, bind_probe, bind_root=False):
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Checks", owner_kind="RequirementDefinition")
    definition = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition",
                           member_name="Check", declaredName="Check")
    check = graph.optional_element(root, "check", kind="RequirementUsage", typed_by=definition)
    probe = graph.optional_element(definition, "probe")
    subject = graph.own(check, "SubjectMembership", "ReferenceUsage", member_name="sensor", declaredName="sensor")
    graph.subsets(subject, probe)
    case = graph.verification_case(graph.asset_package, "CheckVC", [check])
    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Checks", "label": "checks"})
    order = (probe, check) if probe_first else (check, probe)
    if not bind_probe:
        order = (check,)
    features = {part: graph.feature(tree, "add" + graph.by_id[part]["declaredName"], (0, 1)) for part in order}
    for part in order:
        graph.binding(part, features[part])
    if bind_root:
        include = graph.feature(tree, "includeChecks", (0, 1))
        graph.binding(root, include, name="includeChecksBinding")
    choices = {"checkOnly": (1, 0), "probeOnly": (0, 1), "both": (1, 1), "neither": (0, 0)}
    for name, flags in choices.items():
        config = graph.configuration(model, name, tree)
        if bind_root:
            graph.setting(config, include, (1, 1))
        for part, value in zip((check, probe), flags):
            if part in features:
                graph.setting(config, features[part], (value, value))

    result, = graph.evaluate()["feature_models"]
    assert result["integrity_errors"] == []
    rows = {row["configuration"]: row for row in result["configurations"]}
    assert rows.keys() == choices.keys()
    for name, flags in choices.items():
        row = rows[name]
        assert row["valid"]
        present = all(flags) if bind_probe else bool(flags[0])
        expected = {("check",): int(present)}
        if bind_probe:
            expected["check", "probe"] = int(present)
        assert {tuple(o["path"]): o["multiplicity"] for o in row["optional_resolutions"]} == expected, name
        assert [r["element_id"] for r in row["active_requirements"]] == ([check] if present else []), name
        assert [v["element_id"] for v in row["active_verification_cases"]] == ([case] if present else []), name
        if present:
            mode = "direct+container" if bind_root else "direct"
            assert row["active_requirements"][0]["binding_mode"] == ("direct+subject" if bind_probe else mode)


def test_a_disabled_spare_cannot_remove_a_selected_specialization_and_its_subject():
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Checks", owner_kind="RequirementDefinition")
    base = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="Check")
    detail = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="Detail")
    graph.relate(detail, "Subclassification", subclassifier=ref(detail), superclassifier=ref(base))
    check = graph.optional_element(root, "check", kind="RequirementUsage", typed_by=detail)
    probe = graph.optional_element(base, "probe")
    subject = graph.own(base, "SubjectMembership", "ReferenceUsage", declaredName="sensor")
    graph.subsets(subject, probe)
    case = graph.verification_case(graph.asset_package, "CheckVC", [check])
    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Checks", "label": "checks"})
    enable = graph.feature(tree, "enableCheck", (0, 1))
    graph.binding(check, enable, name="bindCheck")
    second = graph.tree_definition("OtherOptions", short="PL-OTHER")
    other = graph.feature_model("OtherModel", tree_definition=second,
                                projection={"package": "Fleet", "owner": "Check", "label": "other"})
    flag = graph.feature(second, "foreignEnable", (0, 1))
    graph.binding(base, flag, name="bindForeign")
    graph.setting(graph.configuration(other, "foreignCar", second), flag, (0, 0))
    choices = {"both": (1, 1), "checkOnly": (1, 0), "spareOnly": (0, 1), "neither": (0, 0)}
    configs = {name: graph.configuration(model, name, tree) for name in choices}
    for name, (selected, _) in choices.items():
        graph.setting(configs[name], enable, (selected, selected))

    def inventory():
        models = graph.evaluate()["feature_models"]
        assert all(not m["integrity_errors"] and all(r["valid"] for r in m["configurations"]) for m in models)
        local, = [m for m in models if m["feature_model"] == "FleetModel"]
        return {r["configuration"]: ([(tuple(o["path"]), o["multiplicity"]) for o in r["optional_resolutions"]],
                                     check in {req["element_id"] for req in r["active_requirements"]},
                                     [v["element_id"] for v in r["active_verification_cases"]])
                for r in local["configurations"]}

    expected = {name: ([(("check",), selected)], bool(selected), [case] if selected else [])
                for name, (selected, _) in choices.items()}
    assert inventory() == expected
    spare = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage", declaredName="spare")
    graph.typed(spare, base)
    support = graph.feature(tree, "support", (0, 1))
    graph.binding(spare, support, name="bindSpare")
    for name, (_, supplied) in choices.items():
        graph.setting(configs[name], support, (supplied, supplied))
    assert inventory() == expected


@pytest.mark.parametrize("typed", [False, True])
def test_disabled_require_reference_preserves_the_direct_owners_members(typed):
    _check_direct_owner(typed, projected=True)


@pytest.mark.parametrize("typed", [False, True])
def test_unprojected_reference_also_preserves_the_direct_owners_members(typed):
    _check_direct_owner(typed, projected=False)


def _check_direct_owner(typed, *, projected):
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Checks", owner_kind="RequirementDefinition")
    package = graph.asset_package
    extras = root if projected else graph.own(package, "OwningMembership", "RequirementDefinition", declaredName="Extras")
    slot = graph.optional_element(extras, "slot", kind="RequirementUsage")
    core = graph.own(package, "OwningMembership", "RequirementDefinition", member_name="Core", declaredName="Core")
    req = graph.own(core, "RequirementConstraintMembership", "RequirementUsage", member_name="basic",
                    declaredName="basic", declaredShortName="REQ-BASIC", isVariation=False)
    owner = req
    if typed:
        owner = graph.own(package, "OwningMembership", "RequirementDefinition", member_name="Basic", declaredName="Basic")
        graph.typed(req, owner)
    sense, case = _probe_obligation(graph, owner)
    shadow = graph.own(slot, "RequirementConstraintMembership", "ConstraintUsage", isVariation=False)
    graph.relate(shadow, "ReferenceSubsetting", general=ref(req), subsettedFeature=ref(req),
                 specific=ref(shadow), subsettingFeature=ref(shadow))
    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    feature = graph.feature(tree, "extra", (0, 1))
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Checks", "label": "checks"})
    graph.binding(slot, feature)
    config = graph.configuration(model, "basicOnly", tree)
    graph.setting(config, feature, (0, 0))

    result, = graph.evaluate()["feature_models"]
    assert result["integrity_errors"] == []
    row, = result["configurations"]
    assert row["valid"] and [e["element_id"] for e in row["inactive_elements"]] == [slot]
    assert [o["element_id"] for o in row["optional_resolutions"]] == ([slot] if projected else [])
    assert {r["element_id"] for r in row["active_requirements"]} == {req, sense}
    assert [v["element_id"] for v in row["active_verification_cases"]] == [case]


def _require_alert(graph, owner, alert, *, shadow_kind="ConstraintUsage"):
    shadow = graph.own(owner, "RequirementConstraintMembership", shadow_kind)
    graph.relate(shadow, "ReferenceSubsetting", general=ref(alert), subsettedFeature=ref(alert),
                 specific=ref(shadow), subsettingFeature=ref(shadow))


@pytest.mark.parametrize("route", ["independent-reference", "short-name", "shared-reference", "shared-leaf",
                                   "assumption", "nested-assumption", "foreign-leaf", "foreign-leaf-spare"])
def test_requirement_and_case_follow_their_active_routes_not_their_names(route):
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Checks", owner_kind="RequirementDefinition")
    variants = graph.variation("mode", ("camera", "other"), owner=root, kind="RequirementUsage")
    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Checks", "label": "checks"})
    group = graph.feature(tree, "modeChoice", (1, 1))
    modes = [graph.feature(tree, name, (0, 1), subsets=group) for name in ("camera", "other")]
    graph.binding(variants["camera"], modes[0])
    graph.binding(variants["other"], modes[1])
    independent = route == "independent-reference" or route.startswith("shared-")
    if independent:
        extra = graph.feature(tree, "extra", (0, 1))
        common_kind = "RequirementUsage" if route.startswith("shared-") else "RequirementDefinition"
        common = graph.own(graph.asset_package, "OwningMembership", common_kind, declaredName="common")
        graph.binding(common, extra)
    if route == "independent-reference":
        alert = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage", declaredName="alert")
        for owner in (variants["camera"], common):
            _require_alert(graph, owner, alert)
    else:
        checks = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="CameraChecks")
        graph.typed(variants["camera"], checks)
        if independent:
            graph.typed(common, checks)
        if route.endswith("assumption"):
            context = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition",
                                declaredName="Environment")
            assumed = graph.own(context, "RequirementConstraintMembership", "RequirementUsage",
                                declaredName="assumedChecks")
            graph.by_id[graph.by_id[assumed]["owningRelationship"]["@id"]]["kind"] = "assumption"
            if route == "nested-assumption":
                assumed = graph.own(assumed, "RequirementConstraintMembership", "RequirementUsage",
                                    declaredName="nestedChecks")
            graph.typed(assumed, checks)
        if route == "shared-reference":
            alert = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage", declaredName="alert")
            _require_alert(graph, checks, alert)
        else:
            alert = graph.own(checks, "RequirementConstraintMembership", "RequirementUsage", declaredShortName="REQ-CAMERA")
    if route.startswith("foreign-leaf"):
        if route.endswith("-spare"):
            spare = graph.own(root, "FeatureMembership", "RequirementUsage", declaredName="spare")
            graph.typed(spare, checks)
            graph.binding(spare, graph.feature(tree, "addSpare", (0, 1)), name="spareBinding")
        second = graph.tree_definition("OtherOptions", short="PL-OTHER")
        foreign = graph.feature_model("OtherModel", tree_definition=second,
                                      projection={"package": "Fleet", "owner": "CameraChecks", "label": "other"})
        enable = graph.feature(second, "enableAlert", (0, 1))
        graph.binding(alert, enable, name="otherAlertBinding")
        graph.setting(graph.configuration(foreign, "foreignCar", second), enable, (0, 0))
    case = graph.verification_case(graph.asset_package, "AlertCheck", [alert])
    choices = {"cameraOnly": (0, 0), "neither": (1, 0)}
    if independent:
        choices.update(commonOnly=(1, 1), both=(0, 1))
    for name, (choice, enabled) in choices.items():
        config = graph.configuration(model, name, tree)
        if independent:
            graph.setting(config, extra, (enabled, enabled))
        graph.setting(config, group, (1, 1), [modes[choice]])
        for i, feature in enumerate(modes):
            value = int(i == choice)
            graph.setting(config, feature, (value, value))

    models = graph.evaluate()["feature_models"]
    assert all(not m["integrity_errors"] and all(r["valid"] for r in m["configurations"]) for m in models)
    result, = [m for m in models if m["feature_model"] == "FleetModel"]
    rows = {row["configuration"]: row for row in result["configurations"]}
    assert rows.keys() == choices.keys()
    for name, row in rows.items():
        assert row["valid"] and not row["optional_resolutions"]
        present = name != "neither"
        assert (alert in {r["element_id"] for r in row["active_requirements"]}) == present, name
        assert [v["element_id"] for v in row["active_verification_cases"]] == ([case] if present else []), name


@pytest.mark.parametrize("typed", [False, True])
def test_another_trees_variant_cannot_supply_a_disabled_requirement(typed):
    _check_foreign_route("slot", "camera" if typed else "inline")


@pytest.mark.parametrize("local", ["core", "direct", "slot"])
@pytest.mark.parametrize("route", ["@variation", "camera", "inline", "foreign-slot", "derived-slot"])
def test_independent_routes_cannot_change_another_trees_obligations(local, route):
    _check_foreign_route(local, route)


@pytest.mark.parametrize("route", ["foreign-slot", "assumption-slot", "assembly-slot", "inherited-slot"])
def test_ineligible_typing_cannot_displace_a_bound_definition(route):
    _check_foreign_route("definition", route)


@pytest.mark.parametrize("route", ["assembly-slot", "inherited-slot", "variation-slot", "variant-slot"])
def test_foreign_part_typing_keeps_its_controlling_prefix(route):
    _check_foreign_route("slot", route)


@pytest.mark.parametrize("supplier", ["inline", "typed", "inherited"])
def test_a_foreign_slot_cannot_supply_a_local_subject_through_its_type(supplier):
    _check_foreign_route("definition", "foreign-slot", supplier=supplier)


@pytest.mark.parametrize("supplier", ["nested", "nested-bound", "direct", "direct-bound"])
def test_a_subject_does_not_supply_its_foreign_enclosing_slot(supplier):
    _check_foreign_route("slot", "foreign-slot", supplier=supplier)


@pytest.mark.parametrize("route", ["foreign-slot", "derived-slot", "assembly-slot", "inherited-slot"])
@pytest.mark.parametrize("source", ["shared", "unbound", "local-off", "local-on"])
def test_a_foreign_usage_cannot_displace_its_own_supplier(route, source):
    _check_foreign_route("definition", route, provenance=source)


@pytest.mark.parametrize("route", ["foreign-slot", "derived-slot"])
@pytest.mark.parametrize("selected", ["neither", "installed", "backup", "both"])
@pytest.mark.parametrize("reverse", [False, True])
def test_foreign_references_preserve_each_local_supplier_guard(route, selected, reverse):
    source = "local-on" if selected in {"installed", "both"} else "local-off"
    _check_foreign_route("definition", route, provenance=source,
                         backup_on=selected in {"backup", "both"}, reverse=reverse)


def _check_foreign_route(local, route, *, supplier=None, provenance=None, backup_on=None, reverse=False):
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Checks", owner_kind="RequirementDefinition")
    slot = graph.optional_element(root, "slot", kind="RequirementUsage")
    alert = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage", declaredName="alert")
    case = graph.verification_case(graph.asset_package, "AlertCheck", [alert])
    if route.endswith("-slot"):
        shared = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="SharedChecks")
        if local != "definition":
            graph.typed(slot, shared)
    if local in {"slot", "definition"}:
        _require_alert(graph, shared if route.endswith("-slot") else slot, alert)
    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Checks", "label": "checks"})
    feature = graph.feature(tree, "enableSlot", (0, 1))
    graph.binding(slot, graph.feature(tree, "addSlot", (0, 1)) if provenance else feature)
    signal = signal_feature = None
    if supplier and supplier.startswith(("nested", "direct")):
        signal = graph.own(root, "FeatureMembership", "PartUsage", declaredName="signal")
        if supplier.endswith("-bound"):
            signal_feature = graph.feature(tree, "enableSignal", (0, 1))
            graph.binding(signal, signal_feature)
    if local == "direct":
        graph.binding(alert, feature, name="enableAlert")
    if local == "definition":
        graph.binding(shared, feature, name="sharedChecksBinding")
    for name, value in (("on", 1), ("off", 0)):
        config = graph.configuration(model, name, tree)
        graph.setting(config, feature, (value, value))
        if signal_feature:
            graph.setting(config, signal_feature, (1, 1))

    def inventory(suppliers=None):
        models = graph.evaluate()["feature_models"]
        assert all(not m["integrity_errors"] for m in models)
        rows = [r for m in models for r in m["configurations"] if r["configuration"] in {"on", "off"}]
        assert len(rows) == 2 and all(r["valid"] for r in rows)
        if provenance:
            for row in rows:
                assert [(o["element_id"], o["multiplicity"]) for o in row["optional_resolutions"]] == [(slot, 0)]
                if suppliers is not None:
                    active = {e["element_id"] for e in row["active_elements"]}
                    expected = {key for key, enabled in suppliers.items() if enabled and row["configuration"] == "on"}
                    assert active.intersection(suppliers) == expected
        return {r["configuration"]: (alert in {a["element_id"] for a in r["active_requirements"]},
                                     [v["element_id"] for v in r["active_verification_cases"]]) for r in rows}

    baseline = inventory()
    assert baseline == {"on": (True, [case]), "off": (True, [case]) if local == "core" else (False, [])}
    if route == "assumption-slot":
        assumed = graph.own(root, "RequirementConstraintMembership", "RequirementUsage", declaredName="assumedChecks")
        graph.by_id[graph.by_id[assumed]["owningRelationship"]["@id"]]["kind"] = "assumption"
        graph.typed(assumed, shared)
        assert inventory() == baseline
        return
    other = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="OtherChecks")
    part_choice = route in {"variation-slot", "variant-slot"}
    modes = graph.variation("mode", ("camera", "other"), owner=other,
                            kind="PartUsage" if part_choice else "RequirementUsage")
    owner = modes["camera"]
    if route in {"camera", "@variation"}:
        owner = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="CameraChecks")
        graph.typed(modes[route], owner)
    if not route.endswith("-slot"):
        _require_alert(graph, owner, alert)
    second = graph.tree_definition("OtherOptions", short="PL-OTHER")
    foreign = graph.feature_model("OtherModel", tree_definition=second,
                                  projection={"package": "Fleet", "owner": "OtherChecks", "label": "other"})
    group = graph.feature(second, "modeChoice", (1, 1))
    config = graph.configuration(foreign, "foreignCar", second)
    if route == "derived-slot":
        platform = graph.feature(second, "platform", (1, 1))
        base = graph.feature(second, "base", (0, 1), subsets=platform)
        graph.setting(config, platform, (1, 1), [base])
        graph.setting(config, base, (1, 1))
        graph.derived_variation(modes["@variation"], [group, platform], name="deriveMode", short="D-MODE")
    for name, value in (("camera", 1), ("other", 0)):
        option = graph.feature(second, name, (0, 1), subsets=group)
        if route == "derived-slot":
            graph.rule(modes[name], [option, base], name=name + "Rule")
        else:
            graph.binding(modes[name], option)
        if value:
            graph.setting(config, group, (1, 1), [option])
        graph.setting(config, option, (value, value))
    if route.endswith("-slot"):
        if part_choice or route in {"assembly-slot", "inherited-slot"}:
            carrier = graph.own(graph.asset_package, "OwningMembership", "PartDefinition", declaredName="OtherAssembly")
            owner = carrier
            if route == "inherited-slot":
                owner = graph.own(graph.asset_package, "OwningMembership", "PartDefinition", declaredName="BaseAssembly")
                graph.relate(carrier, "Subclassification", subclassifier=ref(carrier), superclassifier=ref(owner))
            nested = graph.own(owner, "FeatureMembership", "RequirementUsage", declaredName="nestedChecks")
            graph.typed(nested, shared)
            if part_choice:
                graph.typed(modes["@variation" if route == "variation-slot" else "other"], carrier)
                assert inventory() == baseline
                return
            foreign_slot = graph.optional_element(other, "foreignSlot", typed_by=carrier)
        else:
            foreign_slot = graph.optional_element(other, "foreignSlot", kind="RequirementUsage",
                                                  typed_by=shared if backup_on is None else None)
        if route == "derived-slot" and provenance != "unbound":
            graph.derived_variant_binding(foreign_slot, modes["other"], name="bindForeignSlot")
        elif provenance != "unbound":
            foreign_feature = graph.feature(second, "enableForeignSlot", (0, 1))
            graph.binding(foreign_slot, foreign_feature)
            graph.setting(config, foreign_feature, (0, 0))
        if provenance:
            signals = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="Signals")
            observed = graph.own(signals, "FeatureMembership", "PartUsage", declaredName="signal")

            def inherit(child):
                graph.relate(child, "Subclassification", subclassifier=ref(child), superclassifier=ref(signals))

            inherit(other)
            watch = graph.own(other, "SubjectMembership", "ReferenceUsage", declaredName="watch")
            graph.subsets(watch, observed)
            assert inventory() == baseline
            if provenance.startswith("local-"):
                # A real local usage takes precedence even when disabled.
                installed = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage", declaredName="installed")
                graph.typed(installed, shared)
                install = graph.feature(tree, "install", (0, 1))
                graph.binding(installed, feature if provenance == "local-on" else install, name="bindInstalled")
                if provenance == "local-off":
                    baseline["on"] = (False, [])
                assert inventory() == baseline
            inherit(shared)
            if backup_on is not None:
                # The two usages are the only suppliers of the signal that
                # the other tree observes. Its references add no new source.
                backup = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage", declaredName="backup")
                graph.typed(backup, shared)
                if backup_on:
                    baseline["on"] = (True, [case])
                graph.binding(backup, feature if backup_on else install, name="bindBackup")
                suppliers = {installed: provenance == "local-on", backup: backup_on}
                assert inventory(suppliers) == baseline
                for usage in ((backup, installed) if reverse else (installed, backup)):
                    _require_alert(graph, foreign_slot, usage)
                    assert inventory(suppliers) == baseline
                return
        if local in {"core", "direct"}:
            _require_alert(graph, foreign_slot, alert)
        if supplier:
            remote = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition", declaredName="RemoteChecks")
            graph.binding(remote, foreign_feature, name="bindRemoteChecks")
            common = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage", declaredName="common")
            graph.typed(common, remote)
            _require_alert(graph, common, alert)
            subject = graph.own(common, "SubjectMembership", "ReferenceUsage", declaredName="sensor")
            if signal:
                device = foreign_slot
                if supplier.startswith("nested"):
                    device = graph.own(foreign_slot, "FeatureMembership", "RequirementUsage", declaredName="nested")
                probe = graph.own(device, "FeatureMembership", "PartUsage", declaredName="probe")
                graph.subsets(subject, probe)
                assert inventory() == baseline
                reader = graph.own(device, "SubjectMembership", "ReferenceUsage", declaredName="inputSignal")
                graph.subsets(reader, signal)
                assert inventory() == baseline
                return
            if supplier == "inline":
                device = foreign_slot
            else:
                device = graph.own(graph.asset_package, "OwningMembership", "PartDefinition", declaredName="Device")
            probe = graph.own(device, "FeatureMembership", "PartUsage", declaredName="probe")
            if supplier != "inline":
                graph.subsets(subject, probe)
                assert inventory() == baseline
                if supplier == "inherited":
                    subtype = graph.own(graph.asset_package, "OwningMembership", "PartDefinition", declaredName="Sensor")
                    graph.relate(subtype, "Subclassification", subclassifier=ref(subtype), superclassifier=ref(device))
                    device = subtype
                installed = graph.own(foreign_slot, "FeatureMembership", "PartUsage", declaredName="installed")
                graph.typed(installed, device)
            else:
                graph.subsets(subject, probe)
    assert inventory() == baseline


@pytest.mark.parametrize("change", [
    "foreign-type", "foreign-base", "foreign-member", "foreign-subclass",
    "inner-first", "outer-first", "reference-cycle", "independent-cycle",
    "bound-cycle", "single-cycle", "inherited-member", "inherited-type",
    "inline-type", "inline-base", "inline-subtype", "local-inline",
    "typed-cycle", "typed-single-cycle", "owned-inline", "supplied-inline", "base-inline",
    "container-Occurrence", "container-Port", "container-Item", "container-Action", "container-Part",
    "container-Occurrence-base", "container-Port-base", "container-Item-base",
    "required-inline", "required-shadow-inline", "required-typed-inline", "required-nested-inline",
    "inline-typed-subject", "inline-inherited-subject", "inline-owned-subject", "inline-subset-subject",
    "typed-assembly-inline", "specialized-assembly-inline", "nested-assembly-inline",
    "required-reference-inline", "supplied-reference-inline", "assembly-reference-inline",
    "required-short-inline", "supplied-short-inline", "specialized-owner-inline",
    "inline-second-reference-subject", "inline-second-short-subject", "inline-second-assembly-subject",
    "inline-second-direct-subject", "inline-second-independent-subject", "inline-second-alternative-subject",
    "inline-second-selected-subject", "inline-second-selected-reference-subject", "inline-second-selected-short-subject",
    "inline-independent-definition", "inline-independent-usage",
    "inline-second-signals-subject", "inline-second-signals-detail-subject",
    "inline-second-signals-control-subject", "inline-second-selected-signals-subject",
    "inline-second-selected-signals-detail-subject",
    "inline-second-supplied-signals-subject", "inline-second-supplied-signals-detail-subject",
    "inline-independent-inherited-definition", "inline-independent-inherited-usage",
    "inline-independent-inherited-alert-definition", "inline-independent-inherited-alert-usage",
    "inline-independent-inherited-ambient-definition", "inline-independent-inherited-ambient-usage",
    "inline-independent-inherited-alert-subset-definition", "inline-independent-inherited-alert-subset-usage",
    "inline-independent-inherited-alert-deep-subset-definition", "inline-independent-inherited-alert-deep-subset-usage",
    "inline-independent-inherited-alert-modes-definition", "inline-independent-inherited-alert-modes-usage",
    "inline-independent-inherited-alert-ambient-modes-definition",
    "inline-independent-inherited-alert-ambient-modes-usage",
    "inline-independent-inherited-alert-local-modes-definition",
    "inline-independent-inherited-alert-local-modes-usage",
    "inline-independent-inherited-alert-local-guarded-definition",
    "inline-independent-inherited-alert-local-guarded-usage",
    "owned-leaf-inline", "owned-guarded-leaf-inline",
    "inline-independent-inherited-alert-nested-subset-usage",
    "inline-independent-inherited-alert-nested-deep-subset-usage",
    "inline-independent-inherited-alert-nested-local-modes-usage",
    "inline-independent-inherited-alert-nested-local-guarded-usage",
    "inline-independent-inherited-alert-ambient-unit-modes-definition",
    "inline-independent-inherited-alert-ambient-unit-modes-usage",
    "inline-independent-inherited-alert-backup-definition",
    "inline-independent-inherited-alert-backup-usage",
    "inline-independent-inherited-alert-backup-specialized-definition",
    "inline-independent-inherited-alert-backup-specialized-usage",
    "inline-independent-inherited-alert-backup-guarded-definition",
    "inline-independent-inherited-alert-backup-guarded-usage",
    "inline-independent-inherited-alert-backup-component-modes-definition",
    "inline-independent-inherited-alert-backup-component-modes-usage",
    "inline-independent-inherited-alert-backup-component-guarded-definition",
    "inline-independent-inherited-alert-backup-component-guarded-usage",
    "inline-independent-inherited-alert-nested-subset-peer-modes-usage",
    "inline-independent-inherited-alert-nested-subset-peer-specialized-modes-usage",
    "inline-independent-inherited-alert-nested-subset-peer-short-modes-usage",
    "inline-independent-inherited-alert-nested-subset-peer-specialized-short-modes-usage",
    "inline-independent-inherited-alert-alias-modes-usage",
    "inline-independent-inherited-alert-alias-reverse-modes-usage",
    "inline-independent-inherited-alert-alias-guarded-usage",
    "inline-independent-inherited-alert-alias-reverse-guarded-usage",
])
def test_an_unrelated_path_cannot_change_an_existing_requirement_route(change):
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Checks", owner_kind="RequirementDefinition")

    def asset(name, kind="RequirementDefinition"):
        return graph.own(graph.asset_package, "OwningMembership", kind, declaredName=name)

    def feature_model(name, tree, owner):
        return graph.feature_model(name, tree_definition=tree,
                                   projection={"package": "Fleet", "owner": owner, "label": name})

    def specialize(child, parent):
        graph.relate(child, "Subclassification", subclassifier=ref(child), superclassifier=ref(parent))

    slot = graph.optional_element(root, "slot", kind="RequirementUsage")
    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    model = feature_model("FleetModel", tree, "Checks")
    enable = graph.feature(tree, "enableSlot", (0, 1))
    support = graph.feature(tree, "support", (0, 1))
    graph.binding(slot, enable, name="bindSlot")

    def own_subject(requirement):
        unit = graph.own(requirement, "FeatureMembership", "PartUsage", declaredName="unit")
        subject = graph.own(requirement, "SubjectMembership", "ReferenceUsage", declaredName="localUnit")
        graph.subsets(subject, unit)
        if "-guarded-" in change:
            kind = asset("Unit", "PartDefinition")
            graph.typed(unit, kind)
            graph.binding(kind, enable, name="bindUnit")

    def controlled_subject(owner):
        def watch(container):
            kind = "ReferenceUsage" if "-reference-" in change else "PartUsage"
            if "-short-" in change:
                probe = graph.own(container, "FeatureMembership", kind, declaredShortName="probe")
            else:
                probe = graph.own(container, "FeatureMembership", kind, declaredName="probe")
            subject = graph.own(owner, "SubjectMembership", "ReferenceUsage", declaredName="sensor")
            graph.subsets(subject, probe)

        if change.startswith("required-"):
            holder = asset("holder", "RequirementUsage")
            installed = asset("installed", "RequirementUsage")
            graph.binding(installed, support, name="bindInstalled")
            if change == "required-nested-inline":
                intermediate = asset("intermediate", "RequirementUsage")
                _require_alert(graph, installed, intermediate)
                installed = intermediate
            kind = "RequirementUsage" if change == "required-shadow-inline" else "ConstraintUsage"
            _require_alert(graph, installed, holder, shadow_kind=kind)
            container = holder
            if change == "required-typed-inline":
                container = asset("HolderChecks")
                graph.typed(holder, container)
            watch(container)
            return holder
        device = asset("Device", "PartDefinition")
        if change == "specialized-owner-inline":
            subtype = asset("Sensor", "PartDefinition")
            specialize(subtype, device)
            watch(subtype)
            graph.binding(device, support, name="bindDevice")
            return
        if "-assembly-" in change or change == "assembly-reference-inline":
            typing = device
            if change == "specialized-assembly-inline":
                typing = asset("Sensor", "PartDefinition")
                specialize(typing, device)
            if change == "nested-assembly-inline":
                assembly = asset("Assembly", "PartDefinition")
                installed = graph.own(assembly, "FeatureMembership", "PartUsage", declaredName="installed")
            else:
                installed = asset("installed", "PartUsage")
            graph.typed(installed, typing)
            watch(installed)
            graph.binding(device, support, name="bindDevice")
            return
        if change.startswith(("owned-", "supplied-")) or change == "base-inline":
            watch(device)
            if change == "base-inline":
                subtype = asset("Sensor", "PartDefinition")
                specialize(subtype, device)
                device = subtype
            if not change.startswith("owned-"):
                usage = asset("installed", "PartUsage")
                graph.typed(usage, device)
                device = usage
            graph.binding(device, support, name="bindDevice")
            return
        subject_type = device
        if change.startswith("inherited-") or change == "local-inline":
            subject_type = asset("Sensor", "PartDefinition")
            specialize(subject_type, device)
        graph.subject(owner, "device", subject_type)
        graph.binding(device, support, name="bindDevice")

    if change in {"foreign-member", "inherited-member", "inherited-type"}:
        core = asset("Core")
        common = asset("common", "RequirementUsage")
        graph.typed(common, core)
        controlled_subject(common)
        alert = graph.own(core, "RequirementConstraintMembership", "RequirementUsage", declaredName="alert")
    else:
        alert = asset("alert", "RequirementUsage")
    leaf = None
    if change.endswith("-inline"):
        common = asset("common", "RequirementUsage")
        required = controlled_subject(common)
        _require_alert(graph, common, alert)
        if change.endswith("-leaf-inline"):
            leaf = graph.own(common, "RequirementConstraintMembership", "RequirementUsage", declaredName="leaf")
            own_subject(leaf)
    case = graph.verification_case(graph.asset_package, "AlertCheck", [alert])

    if change.endswith("-cycle"):
        first = asset("first", "RequirementUsage")
        second = asset("second", "RequirementUsage")
        if change in {"bound-cycle", "single-cycle", "typed-cycle", "typed-single-cycle"}:
            graph.binding(first, enable, name="bindFirst")
            if change in {"bound-cycle", "typed-cycle"}:
                graph.binding(second, enable, name="bindSecond")
        else:
            _require_alert(graph, slot, first)
        _require_alert(graph, first, second)
        tail = second
        if change.startswith("typed-"):
            tail = asset("Shared")
            graph.binding(tail, support, name="bindShared")
            graph.typed(second, tail)
            _require_alert(graph, slot, alert)
        _require_alert(graph, tail, alert)
        if change == "independent-cycle":
            other_entry = asset("Extra")
            graph.binding(other_entry, support, name="bindExtra")
            _require_alert(graph, other_entry, second)
    else:
        _require_alert(graph, slot, alert)

    if change.endswith("-first"):
        if change == "inner-first":
            shared = asset("SharedChecks")
            carrier = asset("LocalAssembly", "PartDefinition")
        else:
            carrier = asset("LocalAssembly", "PartDefinition")
            shared = asset("SharedChecks")
        inner = graph.optional_element(carrier, "inner", kind="RequirementUsage", typed_by=shared)
        _require_alert(graph, shared, alert)
        graph.binding(shared, support, name="bindShared")
        graph.binding(carrier, support, name="bindAssembly")
        graph.binding(inner, enable, name="bindInner")
    if change == "foreign-subclass":
        core = asset("Core")
        controlled_subject(core)
        _require_alert(graph, core, alert)

    flags = {"both": (1, 1), "slotOnly": (1, 0), "supportOnly": (0, 1), "neither": (0, 0)}
    for name, (enabled, supported) in flags.items():
        config = graph.configuration(model, name, tree)
        graph.setting(config, enable, (enabled, enabled))
        graph.setting(config, support, (supported, supported))

    extra = None
    owned_component = None

    def inventory(*, common=False):
        models = graph.evaluate()["feature_models"]
        assert all(not m["integrity_errors"] and all(r["valid"] for r in m["configurations"]) for m in models)
        local, = [m for m in models if m["feature_model"] == "FleetModel"]
        result = {}
        for row in local["configurations"]:
            name = row["configuration"]
            assert [(o["element_id"], o["multiplicity"]) for o in row["optional_resolutions"]] == [(slot, flags[name][0])]
            result[name] = (alert in {r["element_id"] for r in row["active_requirements"]},
                            [v["element_id"] for v in row["active_verification_cases"]])
            if owned_component is not None:
                members = [r["element_id"] for r in row["active_requirements"]]
                assert members.count(owned_component) == int(result[name][0]), name
            if leaf is not None:
                # The leaf inherits its parent's condition. Only a separate
                # selection on the local unit adds a subject constraint.
                enabled, supported = flags[name]
                guarded = "-guarded-" in change
                active = supported and (enabled or not guarded)
                leaf_modes = [r["binding_mode"] for r in row["active_requirements"] if r["element_id"] == leaf]
                assert leaf_modes == (["subject" if guarded else "container"] if active else []), name
            if extra is not None:
                # The ambient probe alone cannot supply this unit. Even an
                # unconditional alert does not remove its separate guard.
                unit_modes = [r["binding_mode"] for r in row["active_requirements"] if r["element_id"] == extra]
                assert unit_modes == (["subject"] if any(flags[name]) else []), name
            if "-modes-" in change and result[name][0]:
                modes = {item["element_id"]: item["binding_mode"]
                         for key in ("active_requirements", "active_verification_cases") for item in row[key]}
                expected_modes = ("core", "core") if common else ("container", "verified-requirement")
                assert (modes[alert], modes[case]) == expected_modes, name
        return result

    independent = change.endswith("-inline") or change in {
        "foreign-member", "foreign-subclass", "independent-cycle", "inherited-member", "inherited-type",
    }
    expected = {name: (True, [case]) if enabled or (independent and supported) else (False, [])
                for name, (enabled, supported) in flags.items()}
    assert inventory() == expected

    if change.endswith("-cycle"):
        _require_alert(graph, tail, first)
    else:
        if change in {"foreign-member", "inherited-member"}:
            owner, target = "Core", alert
        else:
            owner = "OtherChecks"
            other = asset(owner)
            if change == "inherited-type":
                target = core
            elif change.startswith("required-"):
                target = required
            elif change.endswith("-inline"):
                target = asset("RemoteChecks")
                graph.typed(common, target)
            elif change.startswith("container-"):
                kind = change.split("-")[1]
                target = typing = asset("Remote", kind + "Definition")
                if change.endswith("-base"):
                    typing = asset("RemoteDetail", kind + "Definition")
                    specialize(typing, target)
                usage = graph.optional_element(other, "foreignSlot", kind=kind + "Usage", typed_by=typing)
                nested = graph.own(usage, "FeatureMembership", "RequirementUsage", declaredName="nested")
                _require_alert(graph, nested, alert)
            elif change.startswith("inline-"):
                target = asset("RemoteChecks")
                if change == "inline-base":
                    specialize(other, target)
                    _require_alert(graph, other, alert)
                elif change.startswith("inline-independent-"):
                    if change.endswith("-definition"):
                        entry = other
                        specialize(entry, target)
                    else:
                        entry = asset("standalone", "RequirementUsage")
                        graph.typed(entry, target)
                    _require_alert(graph, entry, alert)
                    supplier = target
                    if "-inherited-" in change:
                        # The signal is not itself a foreign member. Only the
                        # independent entry can enforce its own condition.
                        supplier = asset("Signals")
                        specialize(target, supplier)
                    if "-subset-" in change:
                        # The spare supplies the general, not the observed
                        # subset inside the alert that this observer requires.
                        signal = graph.optional_element(supplier, "signal")
                        general_signal = signal
                        if "-deep-" in change:
                            intermediate = graph.optional_element(alert, "intermediate")
                            graph.subsets(intermediate, signal)
                            signal = intermediate
                        probe_owner = alert
                        if "-peer-" in change:
                            probe_owner = asset("DetailedSignals")
                            specialize(probe_owner, supplier)
                        probe = graph.optional_element(probe_owner, "probe")
                        graph.subsets(probe, signal)
                    else:
                        probe = graph.optional_element(supplier, "probe")
                    graph.subsets(graph.own(entry, "SubjectMembership", "ReferenceUsage", declaredName="sensor"), probe)
                    # The alert itself can supply the signal that its observer
                    # needs. That is not independent support for the alert.
                    alert_type = target if "-backup-" in change else supplier
                    if "-peer-" in change:
                        alert_type = probe_owner
                    graph.typed(alert if "-alert-" in change else slot, alert_type)
                    if "-ambient-" in change:
                        graph.typed(asset("unboundProvider", "RequirementUsage"), supplier)
                else:
                    typing = target
                    if change == "inline-subtype" or change.endswith("-signals-detail-subject"):
                        typing = asset("RemoteDetail")
                        specialize(typing, target)
                    usage = graph.optional_element(other, "foreignSlot", kind="RequirementUsage", typed_by=typing)
                    _require_alert(graph, usage, alert)
            elif change in {"foreign-type", "foreign-base"}:
                target = asset("RemoteChecks")
                if change == "foreign-type":
                    graph.optional_element(other, "foreignSlot", kind="RequirementUsage", typed_by=target)
                else:
                    specialize(other, target)
                _require_alert(graph, target, alert)
            elif change.endswith("-first"):
                target = graph.optional_element(other, "foreignSlot", typed_by=carrier)
            else:
                specialize(other, core)
                target = other
        second_tree = graph.tree_definition("OtherOptions", short="PL-OTHER")
        foreign = feature_model("OtherModel", second_tree, owner)
        flag = graph.feature(second_tree, "foreignEnable", (0, 1))
        graph.binding(target, flag, name="bindForeign")
        graph.setting(graph.configuration(foreign, "foreignCar", second_tree), flag, (0, 0))
        if change.startswith("inline-independent-"):
            assert inventory() == expected
            spare = asset("spare", "RequirementUsage")
            graph.typed(spare, supplier)
            graph.binding(spare, support, name="bindSpare")
            if "-nested-" in change:
                # A spare can ground the outer observer without providing
                # the inner observer's more specific subject.
                outer = asset("outer", "RequirementUsage")
                graph.typed(outer, target)
                observed = graph.own(outer, "SubjectMembership", "ReferenceUsage", declaredName="observed")
                graph.subsets(observed, general_signal if "-subset-" in change else probe)
                _require_alert(graph, slot, entry)
                _require_alert(graph, outer, entry)
                if "-peer-" in change:
                    # The outer observer has the signal. The inner observer
                    # cannot obtain the subset by requiring another usage
                    # of the alert's type, even through an inherited member.
                    assert inventory() == expected
                    peer_type = probe_owner
                    if "-specialized-" in change:
                        peer_type = asset("PeerSignals")
                        specialize(peer_type, probe_owner)
                    if "-short-" in change:
                        peer = graph.own(graph.asset_package, "OwningMembership", "RequirementUsage",
                                         declaredShortName="peer")
                    else:
                        peer = asset("peer", "RequirementUsage")
                    graph.typed(peer, peer_type)
                    _require_alert(graph, entry, peer)
                    assert inventory() == expected
                    provider = asset("independentProbe", "RequirementUsage")
                    graph.typed(provider, probe_owner)
                    graph.binding(provider, support, name="bindIndependentProbe")
                    expected["supportOnly"] = (True, [case])
            if "-ambient-unit-" in change:
                base = asset("BaseUnit", "PartDefinition")
                remote = asset("RemoteUnit", "PartDefinition")
                specialize(remote, base)
                graph.binding(remote, flag, name="bindRemoteUnit")
                reading = graph.optional_element(base, "reading")
                extra = asset("extra", "RequirementUsage")
                graph.typed(extra, supplier)
                unit = graph.optional_element(extra, "unit", typed_by=remote)
                graph.subsets(unit, probe)
                observed = graph.own(extra, "SubjectMembership", "ReferenceUsage", declaredName="observed")
                graph.subsets(observed, reading)
            if "-local-" in change:
                # Once the spare supplies the observer, the alert supplies
                # its own unit. A separate guard on that unit still applies.
                own_subject(alert)
            if "-subset-" not in change and "-guarded-" not in change:
                expected["supportOnly"] = (True, [case])
            if "-alias-" in change:
                # The holder both owns and requires the same component.
                # Neither order can take away the owned path to its reading.
                unit = graph.own(alert, "FeatureMembership", "PartUsage", declaredName="unit")
                subject = graph.own(alert, "SubjectMembership", "ReferenceUsage", declaredName="localUnit")
                holder = graph.own(unit, "FeatureMembership", "RequirementUsage", declaredName="holder")
                owned_component = graph.own(holder, "FeatureMembership", "RequirementUsage", declaredName="component")
                graph.subsets(subject, graph.optional_element(owned_component, "reading"))
                if "-guarded-" in change:
                    kind = asset("Unit", "PartDefinition")
                    graph.typed(unit, kind)
                    graph.binding(kind, enable, name="bindUnit")
                assert inventory() == expected
                _require_alert(graph, holder, owned_component)
                if "-reverse-" in change:
                    graph.by_id[holder]["ownedRelationship"].reverse()
            if "-backup-" in change:
                # The alert can supply its own reading through a typed part.
                # Adding a second use of its type in the disabled slot cannot
                # take that route away or bypass a selection on the type.
                kind = asset("Unit", "PartDefinition")
                owner = kind
                if "-component-" in change:
                    # Owning a requirement usage is not a separate reference.
                    owner = graph.optional_element(kind, "component", kind="RequirementUsage")
                reading = graph.optional_element(owner, "reading")
                local_type = kind
                if "-specialized-" in change:
                    local_type = asset("LocalUnit", "PartDefinition")
                    specialize(local_type, kind)
                graph.optional_element(alert, "unit", typed_by=local_type)
                observed = graph.own(alert, "SubjectMembership", "ReferenceUsage", declaredName="observed")
                graph.subsets(observed, reading)
                if "-guarded-" in change:
                    graph.binding(local_type, enable, name="bindUnit")
                assert inventory() == expected
                graph.optional_element(slot, "backup", typed_by=kind)
        if change.endswith("-subject"):
            installed = asset("installed", "RequirementUsage")
            separate = change.startswith("inline-second-selected-")
            graph.binding(installed, support if separate else enable, name="bindInstalled")
            _require_alert(graph, installed, usage)
            if separate:
                expected["supportOnly"] = (True, [case])
            assert inventory() == expected
            if change.startswith("inline-second-"):
                if change.endswith("-short-subject"):
                    probe = graph.own(target, "FeatureMembership", "PartUsage", declaredShortName="probe")
                else:
                    kind = "ReferenceUsage" if change.endswith("-reference-subject") else "PartUsage"
                    probe = graph.own(target, "FeatureMembership", kind, declaredName="probe")
                sensor_owner = usage
                if change.endswith("-signals-detail-subject"):
                    sensor_owner = target
                    spare = graph.own(usage, "FeatureMembership", "RequirementUsage", declaredName="spare")
                    graph.typed(spare, target)
                subject = graph.own(sensor_owner, "SubjectMembership", "ReferenceUsage", declaredName="sensor")
                graph.subsets(subject, probe)
                assert inventory() == expected

                def supply(name, feature):
                    device = asset(name, "PartDefinition")
                    graph.binding(device, feature, name="bind" + name)
                    pack = asset(name + "Pack", "PartUsage")
                    graph.typed(pack, device)
                    nested = graph.own(pack, "FeatureMembership", "RequirementUsage", declaredName="nested")
                    graph.typed(nested, target)

                if "-signals-" in change:
                    # The other tree inherits a signal that our slot can also
                    # supply. A disabled slot must not select the other tree.
                    signals = asset("Signals")
                    signal = graph.own(signals, "FeatureMembership", "PartUsage", declaredName="signal")
                    specialize(other, signals)
                    watch = graph.own(other, "SubjectMembership", "ReferenceUsage", declaredName="watch")
                    graph.subsets(watch, signal)
                    assert inventory() == expected
                    graph.typed(slot, target if change.endswith("-control-subject") else signals)
                    if change.startswith("inline-second-supplied-"):
                        independent_signals = asset("independentSignals", "RequirementUsage")
                        graph.typed(independent_signals, signals)
                        graph.binding(independent_signals, support, name="bindIndependentSignals")
                        expected["supportOnly"] = (True, [case])
                elif change in {"inline-second-assembly-subject", "inline-second-alternative-subject"}:
                    supply("Device", enable)
                    assert inventory() == expected
                elif change != "inline-second-independent-subject":
                    graph.typed(slot, target)
                if change in {"inline-second-independent-subject", "inline-second-alternative-subject"}:
                    supply("Independent", support)
                    expected["supportOnly"] = (True, [case])
            elif change in {"inline-typed-subject", "inline-inherited-subject"}:
                owner = target if change == "inline-inherited-subject" else usage
                graph.subject(owner, "device", asset("Device", "PartDefinition"))
            else:
                probe = (graph.own(usage, "FeatureMembership", "PartUsage", declaredName="probe")
                         if change == "inline-owned-subject" else asset("probe", "PartUsage"))
                subject = graph.own(usage, "SubjectMembership", "ReferenceUsage", declaredName="sensor")
                graph.subsets(subject, probe)
    assert inventory() == expected
    if "-modes-" in change:
        # A genuinely independent route, unlike a signal alone, makes the
        # obligation and its verification unconditional.
        _require_alert(graph, asset("AlwaysChecks"), alert)
        if "-backup-" in change:
            # The alert itself has a foreign type here. The unbound
            # reference needs local support; the projection root has it.
            assert inventory() == expected
            _require_alert(graph, root, alert)
        assert inventory(common=True) == {name: (True, [case]) for name in flags}


def test_selected_requirement_variant_survives_a_disabled_require_reference():
    graph = PlemlGraph(model=MODEL)
    root = graph.shared_assets("Fleet", "Checks", owner_kind="RequirementDefinition")
    unit = graph.own(graph.asset_package, "OwningMembership", "RequirementDefinition",
                     member_name="Unit", declaredName="Unit")
    spare = graph.optional_element(root, "spare", kind="RequirementUsage", typed_by=unit)
    variants = graph.variation("mode", ("camera", "other"), owner=root, kind="RequirementUsage")
    camera = variants["camera"]
    graph.typed(camera, unit)
    shadow = graph.own(spare, "RequirementConstraintMembership", "ConstraintUsage", isVariation=False)
    graph.relate(shadow, "ReferenceSubsetting", general=ref(camera), subsettedFeature=ref(camera),
                 specific=ref(shadow), subsettingFeature=ref(shadow))
    sense, case = _probe_obligation(graph, unit)

    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Checks", "label": "checks"})
    extra = graph.feature(tree, "addSpare", (0, 1))
    graph.binding(spare, extra)
    group = graph.feature(tree, "modeChoice", (1, 1))
    modes = [graph.feature(tree, name, (0, 1), subsets=group) for name in ("addCamera", "addOther")]
    graph.binding(camera, modes[0])
    graph.binding(variants["other"], modes[1])
    choices = {"cameraOnly": (0, 0), "otherOnly": (0, 1), "spareOnly": (1, 1), "both": (1, 0)}
    for name, (present, choice) in choices.items():
        config = graph.configuration(model, name, tree)
        graph.setting(config, extra, (present, present))
        graph.setting(config, group, (1, 1), [modes[choice]])
        for i, feature in enumerate(modes):
            value = int(i == choice)
            graph.setting(config, feature, (value, value))

    result, = graph.evaluate()["feature_models"]
    assert result["integrity_errors"] == []
    rows = {r["configuration"]: r for r in result["configurations"]}
    assert rows.keys() == choices.keys()
    for name, (present, choice) in choices.items():
        row = rows[name]
        selected = variants["other"] if choice else camera
        assert row["valid"] and [v["variant_id"] for v in row["derived_variants"]] == [selected]
        available = present or not choice
        expected = {selected, sense} if available else {selected}
        assert {r["element_id"] for r in row["active_requirements"]} == expected, name
        assert [v["element_id"] for v in row["active_verification_cases"]] == ([case] if available else []), name


def test_mutual_part_references_need_a_live_entry_from_the_projection_root():
    graph = PlemlGraph(model=MODEL)
    vehicle = graph.shared_assets("Fleet", "Vehicle")
    package = graph.asset_package
    a, b = [graph.own(package, "OwningMembership", "PartDefinition", member_name=n, declaredName=n)
            for n in ("A", "B")]
    left = graph.optional_element(vehicle, "left", typed_by=a)
    right = graph.optional_element(vehicle, "right", typed_by=b)
    for owner, target, name in ((a, b, "b"), (b, a, "a")):
        part = graph.own(owner, "FeatureMembership", "PartUsage", member_name=name, declaredName=name,
                         isReference=True, isComposite=False)
        graph.typed(part, target)
    req = graph.own(a, "FeatureMembership", "RequirementUsage", member_name="check", declaredName="check",
                    declaredShortName="REQ-CHECK", isVariation=False)
    case = graph.verification_case(package, "CheckVC", [req])
    sense, sense_case = _probe_obligation(graph, b)

    tree = graph.tree_definition("Options", short="PL-OPTIONS")
    model = graph.feature_model("FleetModel", tree_definition=tree,
                                projection={"package": "Fleet", "owner": "Vehicle", "label": "vehicle"})
    features = [graph.feature(tree, n, (0, 1)) for n in ("addLeft", "addRight")]
    for part, feature in zip((left, right), features):
        graph.binding(part, feature)
    choices = {"leftOnly": (1, 0), "rightOnly": (0, 1), "both": (1, 1), "neither": (0, 0)}
    for name, flags in choices.items():
        config = graph.configuration(model, name, tree)
        for feature, value in zip(features, flags):
            graph.setting(config, feature, (value, value))

    result, = graph.evaluate()["feature_models"]
    assert result["integrity_errors"] == []
    rows = {r["configuration"]: r for r in result["configurations"]}
    assert rows.keys() == choices.keys()
    for name, flags in choices.items():
        row = rows[name]
        assert row["valid"]
        assert {o["element_id"]: o["multiplicity"] for o in row["optional_resolutions"]} == dict(zip((left, right), flags))
        assert {r["element_id"] for r in row["active_requirements"]} == ({req, sense} if any(flags) else set()), name
        expected = {case, sense_case} if any(flags) else set()
        assert {v["element_id"] for v in row["active_verification_cases"]} == expected, name


def test_r16_composed_subtree_usage_body_overrides_and_illegal_members_detected():
    """Overrides (:>> bindingTime via ReferenceUsage) and illegal members on composed sub-tree usages are inspected."""
    sub_doc = "model-based-product-line-engineering/feature-models/sub_tree.sysml"
    graph = PlemlGraph(model=sub_doc)
    graph.shared_assets("SyntheticSharedAssets", "SyntheticStack")
    sub_def = graph.tree_definition("SubTreeDef", short="PL-SUB")
    graph.feature(sub_def, "subFeat", (0, 1))

    graph.model_document(MODEL, "RootTreePkg")
    root_tree = graph.tree_definition("RootTreeDef", short="PL-ROOT")
    comp = graph.composed_subtree(root_tree, "sub", sub_def)
    graph.feature_model("RootFM",
                        projection={"package": "SyntheticSharedAssets", "owner": "SyntheticStack", "label": "root"},
                        tree_definition=root_tree)
    # Add an illegal PartUsage directly inside the composed sub-tree usage!
    graph.own(comp, "FeatureMembership", "PartUsage", member_name="illegalPart", declaredName="illegalPart")

    with pytest.raises(evaluator.PlemlShapeError, match="illegalPart"):
        graph.evaluate(model_sources=[MODEL, sub_doc])


def test_r17_projection_reachability_follows_subclassification_and_collects_leaf_files():
    """walk_root follows :> (Subclassification) to inherited variations and includes typing PartDefinition files."""
    graph = PlemlGraph(model=MODEL)
    base_doc = "textual-notation-of-model/packages/shared-assets/base_stack.sysml"
    leaf_doc = "textual-notation-of-model/packages/shared-assets/leaf_unit.sysml"

    base_def = graph.shared_assets("BaseStackPkg", "BaseStack", document=base_doc)
    variants = graph.variation("baseChoice", ("optA", "optB"), owner=base_def)

    leaf_def = graph.shared_assets("LeafUnitPkg", "LeafUnit", document=leaf_doc)
    leaf_pkg = graph.asset_package
    # Requirement on leaf_def in leaf_doc (must be picked up via projection_reachable_defs!).
    leaf_req = graph.own(leaf_pkg, "OwningMembership", "RequirementUsage",
                         member_name="reqLeaf", declaredName="reqLeaf", declaredShortName="REQ-LEAF-001",
                         isVariation=False)
    graph.subject(leaf_req, "unit", leaf_def)

    # Concrete stack in ASSETS specializes BaseStack and composes a part typed by LeafUnit.
    concrete_def = graph.shared_assets("ConcreteStackPkg", "ConcreteStack", document=ASSETS)
    graph.relate(concrete_def, "Subclassification", subclassifier=ref(concrete_def), superclassifier=ref(base_def))
    unit_part = graph.own(concrete_def, "FeatureMembership", "PartUsage", member_name="unit", declaredName="unit")
    graph.typed(unit_part, leaf_def)

    tree = graph.tree_definition("SubclsTree", short="PL-SUBCLS")
    grp = graph.feature(tree, "choice", (1, 1))
    fa = graph.feature(tree, "optA", (0, 1), subsets=grp)
    fb = graph.feature(tree, "optB", (0, 1), subsets=grp)
    fm = graph.feature_model("SubclsFM",
                             projection={"package": "ConcreteStackPkg", "owner": "ConcreteStack", "label": "subcls"},
                             tree_definition=tree)
    graph.binding(variants["optA"], fa, name="optABinding")
    graph.binding(variants["optB"], fb, name="optBBinding")
    graph.binding(leaf_def, fa, name="leafOptABinding")

    cfg = graph.configuration(fm, "subclsA", tree, projection_name="SubclsA")
    graph.setting(cfg, grp, (1, 1), [fa])
    graph.setting(cfg, fa, (1, 1))
    graph.setting(cfg, fb, (0, 0))

    res = graph.evaluate()["feature_models"][0]
    assert res["integrity_errors"] == []
    reqs = {r["short_name"]: r["binding_mode"] for r in res["configurations"][0]["active_requirements"]}
    assert reqs.get("REQ-LEAF-001") == "subject"


def test_p10_p15_verdict_changes_uses_qualified_variant_keys_and_safe_relative_blocks_traversal(tmp_path):
    """verdict_changes distinguishes duplicate leaf variation names across owners; _safe_relative blocks traversal."""
    base = {
        "evaluation": {
            "feature_models": [{
                "feature_model": "M",
                "configurations": [{
                    "configuration": "c1",
                    "valid": True,
                    "reasons": [],
                    "admission": {"admitted": False, "alternative": None},
                    "derived_variants": [
                        {"projection_owner": "OwnerA", "variation": "mode", "variation_path": ["a", "mode"],
                         "variant": "v1"},
                        {"projection_owner": "OwnerB", "variation": "mode", "variation_path": ["b", "mode"],
                         "variant": "v1"},
                    ],
                }],
            }],
        },
    }
    flipped = copy.deepcopy(base)
    flipped["evaluation"]["feature_models"][0]["configurations"][0]["derived_variants"][0]["variant"] = "v2"
    changes = receipts.verdict_changes(base, flipped)
    assert any("OwnerA::a.mode" in line for line in changes)

    with pytest.raises(receipts.StaleReceipt, match="escapes"):
        receipts._safe_relative(tmp_path, "../outside.json", "elements path")
    with pytest.raises(receipts.StaleReceipt, match="relative path"):
        receipts._safe_relative(tmp_path, "/etc/passwd", "source path")


def test_b1_verdict_changes_handles_asymmetric_extended_keys():
    """verdict_changes detects added/removed optional_resolutions and active_requirements in both directions."""
    old = {
        "evaluation": {
            "feature_models": [{
                "feature_model": "M",
                "configurations": [{
                    "configuration": "c1",
                    "valid": True,
                    "reasons": [],
                    "admission": {"admitted": False, "alternative": None},
                    "derived_variants": [],
                }],
            }],
        },
    }
    extended = copy.deepcopy(old)
    extended["evaluation"]["feature_models"][0]["configurations"][0]["optional_resolutions"] = [
        {"projection_owner": "Pkg::Root", "path": ["opt"], "multiplicity": 1}
    ]
    assert receipts.verdict_changes(old, extended), "must detect newly added optional_resolutions"
    assert receipts.verdict_changes(extended, old), "must handle removed optional_resolutions without KeyError"


def test_b2_b3_b6_unbound_shared_optional_allowed_ambiguous_bound_and_variation_def_refused_and_subcls_subject():
    """Unbound shared-def [0..1] used twice stays valid; bound cross-projection ambiguity and variation * def
    fail closed; PerformActionUsage and Subclassification subjects propagate cleanly."""
    # 1. Valid unbound [0..1] in a shared PartDefinition instantiated twice must NOT raise.
    g1 = PlemlGraph(model=MODEL)
    root_def = g1.shared_assets("SharedOptPkg", "Vehicle3")
    sensor_def = g1.own(g1.asset_package, "OwningMembership", "PartDefinition",
                        member_name="SensorUnit", declaredName="SensorUnit")
    g1.optional_element(sensor_def, "heater", kind="PartUsage")  # completely unbound!
    front = g1.own(root_def, "FeatureMembership", "PartUsage", member_name="frontSensor", declaredName="frontSensor")
    rear = g1.own(root_def, "FeatureMembership", "PartUsage", member_name="rearSensor", declaredName="rearSensor")
    g1.typed(front, sensor_def)
    g1.typed(rear, sensor_def)
    tree1 = g1.tree_definition("OptTree1", short="PL-OPT1")
    f1 = g1.feature(tree1, "featA", (0, 1))
    fm1 = g1.feature_model("OptFM1", projection={"package": "SharedOptPkg", "owner": "Vehicle3", "label": "v"},
                           tree_definition=tree1)
    c1 = g1.configuration(fm1, "cfg1", tree1, projection_name="Cfg1")
    g1.setting(c1, f1, (1, 1))
    assert g1.evaluate()["feature_models"][0]["integrity_errors"] == []

    # 2. Bound variation inside a PartDefinition shared across two projections fails closed.
    g2 = PlemlGraph(model=MODEL)
    root_a = g2.shared_assets("DualPkg", "RootA")
    root_b = g2.own(g2.asset_package, "OwningMembership", "PartDefinition", member_name="RootB", declaredName="RootB")
    sub_def = g2.own(g2.asset_package, "OwningMembership", "PartDefinition", member_name="SharedSub", declaredName="SharedSub")
    mode_vars = g2.variation("mode", ("fast", "safe"), owner=sub_def)
    sa = g2.own(root_a, "FeatureMembership", "PartUsage", member_name="subA", declaredName="subA")
    sb = g2.own(root_b, "FeatureMembership", "PartUsage", member_name="subB", declaredName="subB")
    g2.typed(sa, sub_def)
    g2.typed(sb, sub_def)
    tree2 = g2.tree_definition("DualTree", short="PL-DUAL")
    grp = g2.feature(tree2, "modeGrp", (1, 1))
    ff = g2.feature(tree2, "fast", (0, 1), subsets=grp)
    fs = g2.feature(tree2, "safe", (0, 1), subsets=grp)
    fm2 = g2.feature_model("DualFM", tree_definition=tree2)
    g2.kernel_record(fm2, "projection", {"packageName": "DualPkg", "ownerName": "RootA", "label": "a"})
    g2.kernel_record(fm2, "projection", {"packageName": "DualPkg", "ownerName": "RootB", "label": "b"})
    g2.binding(mode_vars["fast"], ff, name="fastBind")
    g2.binding(mode_vars["safe"], fs, name="safeBind")
    with pytest.raises(evaluator.PlemlShapeError, match="ambiguously reachable"):
        g2.evaluate()

    # 3. variation * def fails closed with PlemlShapeError.
    g3 = PlemlGraph(model=MODEL)
    r3 = g3.shared_assets("VarDefPkg", "Root3")
    vdef = g3.own(g3.asset_package, "OwningMembership", "PartDefinition",
                  member_name="ModeChoiceDef", declaredName="ModeChoiceDef", isVariation=True)
    vvar = g3.own(vdef, "VariantMembership", "PartUsage", member_name="v1", declaredName="v1")
    u3 = g3.own(r3, "FeatureMembership", "PartUsage", member_name="slot", declaredName="slot")
    g3.typed(u3, vdef)
    tree3 = g3.tree_definition("VarDefTree", short="PL-VDEF")
    grp3 = g3.feature(tree3, "g", (1, 1))
    fv = g3.feature(tree3, "v1f", (0, 1), subsets=grp3)
    g3.feature_model("VarDefFM", projection={"package": "VarDefPkg", "owner": "Root3", "label": "r"},
                     tree_definition=tree3)
    g3.binding(vvar, fv, name="v1Bind")
    with pytest.raises(evaluator.PlemlShapeError, match="variation definitions are not supported"):
        g3.evaluate()

    # 4. B6: RequirementUsage : SubReq :> BaseReq (with inactive subject) + PerformActionUsage typed by inactive ActionDef.
    ctx = _build_multi_layer_mbple_graph()
    graph = ctx["graph"]
    base_req_def = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementDefinition",
                             member_name="BasePedReqDef", declaredName="BasePedReqDef", isVariation=False)
    graph.subject(base_req_def, "detector", ctx["ped_sub_def"])
    sub_req_def = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementDefinition",
                            member_name="SubPedReqDef", declaredName="SubPedReqDef", isVariation=False)
    graph.relate(sub_req_def, "Subclassification", subclassifier=ref(sub_req_def), superclassifier=ref(base_req_def))
    sub_req_use = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementUsage",
                            member_name="reqSubPed", declaredName="reqSubPed",
                            declaredShortName="REQ-SUBCLS-SUBJ", isVariation=False)
    graph.typed(sub_req_use, sub_req_def)

    act_def = graph.own(ctx["veh_pkg"], "OwningMembership", "ActionDefinition",
                        member_name="PedActionDef", declaredName="PedActionDef")
    graph.binding(act_def, ctx["ped"], name="pedActDefBinding")
    perf = graph.own(ctx["veh_root"], "FeatureMembership", "PerformActionUsage",
                     member_name="doPedAction", declaredName="doPedAction")
    graph.typed(perf, act_def)
    perf_req = graph.own(perf, "OwningMembership", "RequirementUsage",
                         member_name="reqPerfNested", declaredName="reqPerfNested",
                         declaredShortName="REQ-PERF-NESTED", isVariation=False)
    assert perf_req
    ctx["configure"]("allOn", mw_feature=ctx["score"], ped_on=True)
    ctx["configure"]("allOff", mw_feature=ctx["no_mw"], ped_on=False)
    res = graph.evaluate()["feature_models"][0]
    by_cfg = {c["configuration"]: c for c in res["configurations"]}
    on_reqs = {r["short_name"] for r in by_cfg["allOn"]["active_requirements"] if r["short_name"]}
    off_reqs = {r["short_name"] for r in by_cfg["allOff"]["active_requirements"] if r["short_name"]}
    assert "REQ-SUBCLS-SUBJ" in on_reqs and "REQ-SUBCLS-SUBJ" not in off_reqs
    assert "REQ-PERF-NESTED" in on_reqs and "REQ-PERF-NESTED" not in off_reqs


def test_b4_colliding_projection_owner_names_use_package_imports_and_pass_syside(tmp_path):
    """Colliding owner names across packages (PkgA::Root, PkgB::Root) emit `private import PkgA;` + `PkgB;`
    and validate cleanly under live syside check without namespace-distinguishability errors."""
    rendered = configurator.render_pleml_product_model(
        name="CollideProd",
        configuration_name="collideCfg",
        feature_model_name="CollideFM",
        description="Colliding owner test.",
        source="model-based-product-line-engineering/feature-configurations/collide.sysml",
        projections=[
            {"package": "PkgA", "owner": "Root", "label": "reqs"},
            {"package": "PkgB", "owner": "Root", "label": "arch"},
        ],
        root_kinds={"PkgA::Root": "RequirementDefinition", "PkgB::Root": "PartDefinition"},
        variant_entries_by_owner={},
        optional_entries_by_owner={},
        derived_ids_by_variation={},
        active_requirements=[],
        active_verification_cases=[],
        capability_annotations=[],
        provenance=["synthetic provenance"],
        admission={"evaluated": True, "admitted": False, "alternative": None},
    )
    assert "  private import PkgA;" in rendered
    assert "  private import PkgB;" in rendered
    assert "private import PkgA::Root;" not in rendered
    assert "requirement def CollideProdRequirements :> PkgA::Root {" in rendered
    assert "part def CollideProd :> PkgB::Root {" in rendered

    syside_bin = shutil.which("syside") or (
        str(Path.home() / ".local/bin/syside") if (Path.home() / ".local/bin/syside").is_file() else None
    )
    pleml_lib = ROOT / pleml_package.LIBRARY_PATH
    if syside_bin and pleml_lib.is_file():
        shared = tmp_path / "collide_shared.sysml"
        shared.write_text(
            "package PkgA { requirement def Root {} }\n"
            "package PkgB { part def Root {} }\n",
            encoding="utf-8",
        )
        prod = tmp_path / "collide_prod.sysml"
        prod.write_text(rendered + "\n", encoding="utf-8")
        check = subprocess.run(
            [syside_bin, "check", str(pleml_lib), str(shared), str(prod)],
            capture_output=True, text=True, check=False, timeout=60,
        )
        assert check.returncode == 0, f"syside check failed:\n{check.stdout}\n{check.stderr}"



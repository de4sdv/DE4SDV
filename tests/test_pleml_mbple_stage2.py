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


def test_real_committed_receipt_renders_valid_pleml_fcfgb_product_model(tmp_path):
    """--format pleml on the live committed sdv_product_line receipt emits valid SysML v2 with @FCFGB."""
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
        from scripts import validate_sysml

        roots = [str(ROOT / path) for path in validate_sysml.MODEL_PATHS]
        check = subprocess.run(
            [syside_bin, "check", *roots, str(output)],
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



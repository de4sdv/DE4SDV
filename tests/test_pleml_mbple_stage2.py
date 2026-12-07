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
    CONFIGURATIONS,
    GOVERNED_SETS,
    MODEL,
    SCOPE,
    PlatformLine,
    PlemlGraph,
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
    core_req = graph.own(req_pkg, "OwningMembership", "RequirementDefinition",
                         member_name="CoreBrakingRequirement", declaredName="CoreBrakingRequirement",
                         declaredShortName="REQ-CORE-001", isVariation=False)
    graph.subject(core_req, "braking", core_sub_def)

    subject_bound_req = graph.own(req_pkg, "OwningMembership", "RequirementDefinition",
                                  member_name="PedestrianLatencyRequirement",
                                  declaredName="PedestrianLatencyRequirement",
                                  declaredShortName="REQ-PED-LAT-001", isVariation=False)
    graph.subject(subject_bound_req, "detector", ped_sub_def)

    pair_req = graph.own(req_pkg, "OwningMembership", "RequirementDefinition",
                         member_name="AutowareSCORELinkRequirement",
                         declaredName="AutowareSCORELinkRequirement",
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
        "req_pkg": req_pkg, "veh_pkg": veh_pkg,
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
    combo_req = graph.own(ctx["req_pkg"], "OwningMembership", "RequirementDefinition",
                          member_name="PedestrianOnSCORERequirement",
                          declaredName="PedestrianOnSCORERequirement",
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

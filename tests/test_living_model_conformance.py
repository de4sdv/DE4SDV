"""Deterministic tests for Stage 3 living shared-assets, PLEML checks, dual-mode Method Check, and MCP tools (ADR 0029)."""

from __future__ import annotations

import asyncio
import gzip
import inspect
import json
import lzma
import re
from pathlib import Path
from typing import Any

import pytest

from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic.export_evaluation import export_view, load_export_snapshot
from de4sdv.semantic.increment_scope import ModelView
from de4sdv.semantic.living_evaluation import (
    CHARTER_ONLY_CHECKS,
    RECEIPTS_DIR,
    check_feature_binding_integrity,
    check_product_model_fcfgb_parity,
    check_system2_isolation,
    evaluate_domain,
    evaluate_pleml_integrity,
    evaluate_product,
)
from de4sdv.semantic.living_scope import (
    BINDING_MODE_FCFGB,
    BINDING_MODE_LEGACY,
    BINDING_MODE_UNBOUND,
    FEATURE_CONFIGS_PREFIX,
    FEATURE_MODELS_PREFIX,
    PRODUCT_MODELS_PREFIX,
    SHARED_ASSETS_PREFIX,
    SYSTEM1_LAYER,
    SYSTEM2_FEATURE_MODEL,
    SYSTEM2_LAYER,
    DomainIdentifierError,
    ProductIdentifierError,
    discover_domains,
    discover_products,
    parse_domain_id,
    parse_product_id,
    resolve_domain,
    resolve_product,
)
from de4sdv.semantic.mcp_server import create_mcp_server
from de4sdv.semantic.method_checks import NAMED_CHECKS
from de4sdv.sysml_api.export_documents import ExportDocuments, documents_digest
from de4sdv.sysml_api.repository import SysMLRepository
from de4sdv.sysml_api.served_model import ServedModel, digest_of_element_digests, element_digests
from increment_model_fixtures import GENUINE_EXPORT, cut_method_builder, ref
from model_contract_fixtures import binding, model_service
from scripts import method_check
from sysml_shapes import MODEL_ROOT, braced_body, strip_comments
from test_revision_index import _traversal

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_FILE = MODEL_ROOT / "packages/methods/de4sdv/de4sdv_increment_workflow.sysml"
REVISION = me.RevisionIdentity("d" * 40, "project-living", "commit-living", "full-model")


class _StubRepository(SysMLRepository):
    def __init__(self, elements: list[dict[str, Any]]) -> None:
        super().__init__(client=None)  # type: ignore[arg-type]
        self.elements = elements

    def list_elements(self, project_id: str, commit_id: str) -> list[dict[str, Any]]:
        return self.elements


def _annotate(builder, owner: dict[str, Any], meta_def: dict[str, Any], *, attrs: dict[str, str] | None = None) -> dict[str, Any]:
    """Attach a MetadataUsage via SysML Annotation (matching real SysIDE #prefix / @block serialization)."""
    meta = builder.new("MetadataUsage", source=builder.sources[owner["@id"]])
    builder.typed(meta, meta_def)
    ann = builder.relationship(
        "Annotation",
        owner,
        annotatedElement=ref(owner),
        ownedRelatedElement=[ref(meta)],
    )
    meta["owningRelationship"] = ref(ann)
    for attr_name, val in (attrs or {}).items():
        builder.attribute(meta, attr_name, val)
    return meta


def _build_living_corpus(*, drop_derivation: bool = False, include_fcfgb: bool = True, include_legacy_pm: bool = False):
    """Build a synthetic corpus with living shared-assets/ domains, PLEML tree/config, and product models (no charter)."""
    b = cut_method_builder("living")
    ee_src = SHARED_ASSETS_PREFIX + "ee-vehicle-network/ee_vehicle_network.sysml"
    verif_src = SHARED_ASSETS_PREFIX + "verification/ee_verification.sysml"
    pleml_src = ".sysand/lib/mbse4u-pleml_1.1.1/PLEML.sysml"
    sys1_fm_src = FEATURE_MODELS_PREFIX + "sdv_product_line.sysml"
    sys2_fm_src = SYSTEM2_FEATURE_MODEL
    fc_src = FEATURE_CONFIGS_PREFIX + "ee_reference.sysml"
    pm_src = PRODUCT_MODELS_PREFIX + "ee_reference_product.sysml"
    legacy_pm_src = PRODUCT_MODELS_PREFIX + "legacy_reference_product.sysml"

    # PLEML library metadata definitions (real PLEML 1.1.1 declaredName + declaredShortName).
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

    # Living System 1 domain: ee-vehicle-network (no IncrementCharter, no EngineeringIncrement).
    ee_pkg = b.package("DE4SDV_EEVehicleNetwork", source=ee_src)
    stakeholder_def = b.definition(
        "PartDefinition", "EEArchitect", ee_pkg, specializes=[b.kernel_definition("Stakeholder")]
    )
    sys_def = b.definition("PartDefinition", "EEVehicleNetworkSystem", ee_pkg)
    sys_usage = b.usage("PartUsage", "eeVehicleNetwork", ee_pkg, typed_by=[sys_def])

    # Living concern framed by a living view.
    concern = b.usage("ConcernUsage", "eeTimingConcern", ee_pkg)
    b.stakeholder(concern, "eeArchitect", stakeholder_def)
    view_usage = b.usage("ViewUsage", "eeOverviewView", ee_pkg)
    vp_usage = b.usage("ViewpointUsage", "eeOverviewViewpoint", view_usage, membership="ViewRenderingMembership")
    b.frame(vp_usage, concern)
    b.relationship("MembershipExpose", view_usage, importedMembership=dict(sys_usage["owningRelationship"]))

    # Living assumption and open gap inside the domain.
    assumption = b.usage(
        "ItemUsage", "eeClockSyncAssumption", ee_pkg, typed_by=[b.kernel_definition("Assumption")]
    )
    enum_def = b.kernel_definition("LifecycleDisposition")
    disp_literals = b.enumeration("LifecycleDisposition", ("accepted", "deferred", "invalidated"))
    gap_def = b.kernel_definition("Gap")
    try:
        gap_disp = b.feature_of(gap_def, "disposition")
    except KeyError:
        gap_disp = b.usage("AttributeUsage", "disposition", gap_def, [enum_def], membership="FeatureMembership")
    gap = b.usage(
        "ItemUsage", "eeHardwareDelayGap", ee_pkg, typed_by=[gap_def]
    )
    b.attribute(gap, "disposition", disp_literals["deferred"], redefines=gap_disp)

    # Living need with statement, stakeholder, source, rationale, and validation scenario.
    need = b.usage("RequirementUsage", "needBoundedNetworkLatency", ee_pkg, typed_by=[b.kernel_definition("Need")])
    b.subject(need, sys_def)
    b.stakeholder(need, "eeArchitect", stakeholder_def)
    b.statement(need)
    b.attribute(need, "source", "ADR-0029", redefines=b.library_feature("source"))
    b.attribute(need, "rationale", "Predictable actuation timing across zonal Ethernet.", redefines=b.library_feature("rationale"))
    scenario = b.usage(
        "OccurrenceUsage", "valBoundedLatency", ee_pkg, typed_by=[b.kernel_definition("ValidationPlanningScenario")]
    )
    b.connection(
        "valPlanBoundedLatency",
        ee_pkg,
        b.kernel_definition("ValidationPlanningAssociation"),
        [("validatedNeed", need), ("validationScenario", scenario)],
    )

    # Living requirement deriving from need, with verification method & subject.
    req = b.usage(
        "RequirementUsage", "reqBoundedActuationLatency", ee_pkg, typed_by=[b.kernel_definition("Requirement")]
    )
    b.subject(req, sys_def)
    b.statement(req)
    b.attribute(req, "verificationMethod", "test", redefines=b.library_feature("verificationMethod"))
    b.attribute(req, "successCriteria", "p99 latency <= 5 ms")
    if not drop_derivation:
        b.connection(
            "deriveBoundedLatency",
            ee_pkg,
            b.kernel_definition("DerivesFromNeed"),
            [("need", need), ("derivedRequirement", req)],
        )

    # Living System 2 verification domain verifying the System 1 requirement across domains.
    verif_pkg = b.package("DE4SDV_EEVerification", source=verif_src)
    vc = b.usage("VerificationCaseUsage", "vcBoundedLatency", verif_pkg)
    b.objective(vc, "verifyBoundedLatency", [req])

    # System 1 PLEML feature model & System 2 isolated feature model (with real #feature & VariantMembership).
    fm1_pkg = b.package("DE4SDV_SDVProductLineFeatureModel", source=sys1_fm_src)
    tree1 = b.definition("PartDefinition", "SDVProductLineFeatureTree", fm1_pkg)
    _annotate(b, tree1, md_tree)
    feat_eth = b.usage("PartUsage", "zonalEthernet", tree1)
    _annotate(b, feat_eth, md_feat)

    # Valid #FeatureBinding from shared-asset system usage -> #feature in #featureTree.
    fb_dep = b.dependency("bindEEEthernet", fm1_pkg, sys_usage, feat_eth)
    _annotate(b, fb_dep, md_fb)

    # Valid #DerivedVariation + VariantMembership + #DerivedVariantBinding.
    var_part = b.usage("PartUsage", "adapterVariation", ee_pkg)
    var_part["isVariation"] = True
    var_choice = b.usage("PartUsage", "scoreAdapter", var_part, membership="VariantMembership")
    dv_dep = b.dependency("derivedAdapterVar", fm1_pkg, var_part, feat_eth)
    _annotate(b, dv_dep, b.kernel_definition("DerivedVariation"))
    dvb_dep = b.dependency("bindReqToAdapter", fm1_pkg, req, var_choice)
    _annotate(b, dvb_dep, b.kernel_definition("DerivedVariantBinding"))

    # System 2 isolated feature model.
    fm2_pkg = b.package("DE4SDV_EngineeringExecutionEnvironmentsFeatureModel", source=sys2_fm_src)
    tree2 = b.definition("PartDefinition", "EngineeringExecutionEnvironmentFeatureTree", fm2_pkg)
    _annotate(b, tree2, md_tree)
    feat_host = b.usage("PartUsage", "linuxHost", tree2)
    _annotate(b, feat_host, md_feat)

    # Feature configuration.
    fc_pkg = b.package("DE4SDV_EEReferenceConfig", source=fc_src)
    fc_occ = b.usage("OccurrenceUsage", "eeReferenceConfig", fc_pkg)
    _annotate(b, fc_occ, md_fc)
    _annotate(b, fc_occ, b.kernel_definition("ProductModelProjectionName"), attrs={"partDefinitionName": "EEReferenceProduct"})

    # Product model with @PLEML::FCFGB.
    pm_pkg = b.package("DE4SDV_EEReferenceProduct", source=pm_src)
    pm_pd = b.definition("PartDefinition", "EEReferenceProduct", pm_pkg, specializes=[sys_def])
    if include_fcfgb:
        _annotate(
            b,
            pm_pkg,
            md_fcfgb,
            attrs={"featureConfiguration": "eeReferenceConfig", "featureModel": "SDVProductLineFeatureModel"},
        )

    if include_legacy_pm:
        l_fc = b.usage("OccurrenceUsage", "legacyRefConfig", fc_pkg)
        _annotate(b, l_fc, md_fc)
        _annotate(b, l_fc, b.kernel_definition("ProductModelProjectionName"), attrs={"partDefinitionName": "LegacyRefProduct"})
        l_pd = b.new("PartDefinition", name="LegacyRefProduct", source=legacy_pm_src)
        b.specializes(l_pd, sys_def)

    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    return {
        "builder": b,
        "view": view,
        "ee_pkg": ee_pkg,
        "concern": concern,
        "verif_pkg": verif_pkg,
        "sys_usage": sys_usage,
        "assumption": assumption,
        "gap": gap,
        "need": need,
        "req": req,
        "vc": vc,
        "fm1_pkg": fm1_pkg,
        "fm2_pkg": fm2_pkg,
        "tree1": tree1,
        "feat_eth": feat_eth,
        "feat_host": feat_host,
        "md_fb": md_fb,
        "md_feat": md_feat,
        "var_part": var_part,
        "var_choice": var_choice,
        "sys_def": sys_def,
        "pm_pkg": pm_pkg,
        "pm_pd": pm_pd,
    }


def _write_synthetic_receipt(
    tmp_path: Path,
    *,
    valid: bool = True,
    admitted: bool = False,
    proj_name: str = "EEReferenceProduct",
    feature_model: str = "SDVProductLineFeatureModel",
    integrity_errors: list[str] | None = None,
    req_id: str | None = None,
    vc_id: str | None = None,
) -> Path:
    """Write a synthetic receipt using the real committed schema (evaluation.feature_models[*].configurations[*])."""
    rdir = tmp_path / "receipts"
    rdir.mkdir(parents=True, exist_ok=True)
    receipt = {
        "schema": "de4sdv.pleml-configuration-receipt/v1",
        "evaluation": {
            "feature_models": [
                {
                    "feature_model": feature_model,
                    "integrity_errors": list(integrity_errors or []),
                    "configurations": [
                        {
                            "configuration": "eeReferenceConfig",
                            "projection_name": proj_name,
                            "valid": valid,
                            "admission": {"evaluated": True, "admitted": admitted},
                            "active_requirements": ([{"element_id": req_id}] if req_id else []),
                            "active_verification_cases": ([{"element_id": vc_id}] if vc_id else []),
                        },
                        {
                            "configuration": "legacyRefConfig",
                            "projection_name": "LegacyRefProduct",
                            "valid": True,
                            "admission": {"evaluated": True, "admitted": True},
                            "active_requirements": [],
                            "active_verification_cases": [],
                        },
                    ],
                }
            ]
        },
    }
    (rdir / "sdv_product_line.receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return rdir


# ---------------------------------------------------------------------------
# 1. Model-resident living workflow & PLEML check declarations
# ---------------------------------------------------------------------------


def test_model_resident_living_workflow_and_pleml_checks_are_declared_and_registered() -> None:
    wf_code = strip_comments(WORKFLOW_FILE.read_text(encoding="utf-8"))
    val_body = braced_body(wf_code, "action def ValidateProductModel :> IncrementStep")
    checks = dict(re.findall(r'metadata\s+(\w+)\s*:\s*MethodCheck\s+about\s+\w+\s*\{[^}]*:>>\s*check\s*=\s*"(\w+)"', val_body))
    assert checks == {
        "featureBindingsResolve": "featureBindingIntegrity",
        "productModelsMatchFcfgb": "productModelFcfgbParity",
        "system2IsolatedFromSystem1": "system2Isolation",
        "sharedAssetsFreeOfFeatureModelImports": "sharedAssetsFreeOfFeatureModelImports",
    }
    for check_id in checks.values():
        assert check_id in NAMED_CHECKS

    pub_body = braced_body(wf_code, "action def PublishViews :> IncrementStep")
    pub_checks = dict(
        re.findall(r'metadata\s+(\w+)\s*:\s*MethodCheck\s+about\s+\w+\s*\{[^}]*:>>\s*check\s*=\s*"(\w+)"', pub_body)
    )
    assert pub_checks["livingOpenGapStatesDisposition"] == "livingOpenGapStatesDisposition"
    assert "livingOpenGapStatesDisposition" in NAMED_CHECKS

    living_body = braced_body(wf_code, "action def LivingModelWorkflow")
    assert "validateProductModel" in living_body
    assert "publishViews" in living_body
    assert "frameIncrement" not in living_body
    assert "decideBaseline" not in living_body

    assert "item def DomainEvaluationScope" in wf_code
    assert "item def ProductEvaluationScope" in wf_code


def test_identifier_parsers_validate_domain_and_product_forms() -> None:
    assert parse_domain_id("ee-vehicle-network") == "ee-vehicle-network"
    assert parse_domain_id("verification") == "verification"
    with pytest.raises(DomainIdentifierError):
        parse_domain_id("EE_Vehicle")
    with pytest.raises(DomainIdentifierError):
        parse_domain_id("../escape")

    assert parse_product_id("ee_reference_product") == "ee_reference_product"
    assert parse_product_id("EEReferenceProduct") == "EEReferenceProduct"
    with pytest.raises(ProductIdentifierError):
        parse_product_id("bad product/name")


# ---------------------------------------------------------------------------
# 2. Living shared-asset domain discovery & continuous evaluation
# ---------------------------------------------------------------------------


def test_living_domains_evaluate_without_charters_and_report_cross_domain_verification() -> None:
    corpus = _build_living_corpus()
    view = corpus["view"]
    domains = discover_domains(view)
    assert [d.domain_id for d in domains] == ["ee-vehicle-network", "verification"]
    assert domains[0].system_layer == SYSTEM1_LAYER
    assert domains[1].system_layer == SYSTEM2_LAYER

    ev = evaluate_domain(view, "ee-vehicle-network", revision=REVISION)
    status = ev.status()
    assert status["readiness"] == "READY"
    assert status["conformance_verdict"] == me.VERDICT_PASS
    assert status["counts"]["blocking"] == 0
    assert status["counts"]["assumptions"] == 1
    assert status["counts"]["open_gaps"] == 1
    assert status["verification_coverage"]["requirements_total"] == 1
    assert status["verification_coverage"]["requirements_verified"] == 1
    # Charter-only checks must never appear on living domain evaluations.
    evaluated_predicates = {g.predicate for g in ev.gates}
    assert evaluated_predicates.isdisjoint(CHARTER_ONLY_CHECKS)

    # Verification domain evaluates its VerificationCaseUsage cleanly.
    verif_ev = evaluate_domain(view, "verification", revision=REVISION)
    assert verif_ev.status()["readiness"] == "READY"
    assert ev.gaps()["blocking"] == []
    assert ev.next_obligation()["next"] is None
    assert len({status["evaluation_key"], ev.gaps()["evaluation_key"], ev.next_obligation()["evaluation_key"]}) == 1


def test_a_functional_requirement_activates_the_function_population_even_without_functions() -> None:
    from de4sdv.semantic.living_scope import resolve_functional_requirement_def

    corpus = _build_living_corpus()
    b = corpus["builder"]
    candidate = resolve_functional_requirement_def(corpus["view"])
    assert candidate is not None
    b.typed(corpus["req"], corpus["view"].element(candidate))
    ev = evaluate_domain(ModelView(b.elements, _traversal(b), sources=b.sources), "ee-vehicle-network", revision=REVISION)
    failures = {g["gate"] for g in ev.gaps()["blocking"]}
    assert "incrementHasFunction" in failures
    assert "functionalRequirementAllocatedToFunction" in failures


def test_empty_living_domain_reconciles_against_valid_living_workflow() -> None:
    from increment_model_fixtures import INFINITY, WorkflowCheck, WorkflowParameter, WorkflowStep, increment_workflow

    b = cut_method_builder()
    pkg = b.package("DE4SDV_CommonTypes", source="textual-notation-of-model/packages/shared-assets/common-types/types.sysml")
    b.definition("AttributeDefinition", "CustomTimestamp", pkg)
    wf = increment_workflow(b, [
        WorkflowStep(
            "frameConcerns",
            "phase1_concernFraming",
            (WorkflowParameter("concerns", None, kind="ConcernUsage", direction="out", bounds=(1, INFINITY)),),
            (WorkflowCheck("incrementHasNonBoundaryConcern", "nonBoundaryConcernPresent", "concerns"),),
        ),
    ], package_name="DE4SDV_LivingWorkflowFixture")
    from de4sdv.semantic.living_scope import WORKFLOW_SOURCE
    wf_def = wf["workflow"]
    wf_def["declaredName"] = wf_def["name"] = "LivingModelWorkflow"
    b.sources[wf_def["@id"]] = WORKFLOW_SOURCE
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    ev = evaluate_domain(view, "common-types", revision=REVISION)
    status = ev.status()
    assert status["readiness"] == "READY"
    assert status["workflow"]["state"] == "RECONCILED"
    assert status["method_side_blockers"] == []


def test_unbound_functional_requirement_candidate_blocks_phase6_even_without_functions() -> None:
    from de4sdv.semantic.living_scope import REQUIREMENTS_KERNEL_SOURCE

    corpus = _build_living_corpus()
    b = corpus["builder"]
    filtered = [
        e for e in b.elements
        if not (b.sources.get(e["@id"]) == REQUIREMENTS_KERNEL_SOURCE and e.get("declaredName") == "FunctionalRequirementCandidate")
    ]
    kept = {e["@id"] for e in filtered}
    sources = {k: v for k, v in b.sources.items() if k in kept}
    b_unb = type(b).__new__(type(b))
    b_unb.__dict__.update(b.__dict__)
    b_unb.elements = filtered
    b_unb.sources = sources
    from de4sdv.semantic.living_scope import resolve_functional_requirement_def

    view = ModelView(filtered, _traversal(b_unb), sources=sources)
    assert resolve_functional_requirement_def(view) is None
    ev = evaluate_domain(view, "ee-vehicle-network", revision=REVISION)
    status = ev.status("phase6_functionalArchitecture")
    assert status["readiness"] == "BLOCKED"
    assert status["evaluation_state"] == me.STATE_INDETERMINATE
    blockers = {g["gate"] for g in ev.gaps("phase6_functionalArchitecture")["method_side_blockers"]}
    assert "functionalRequirementAllocatedToFunction" in blockers
    assert "incrementHasFunction" in blockers


def test_invalid_workflow_blocks_even_empty_domain_and_filtered_phase() -> None:
    from de4sdv.semantic.living_scope import WORKFLOW_SOURCE

    b = cut_method_builder()
    b.package("DE4SDV_EmptyDomain", source="textual-notation-of-model/packages/shared-assets/empty-dom/empty.sysml")
    pkg = b.package("BrokenWorkflow", source=WORKFLOW_SOURCE)
    b.definition("ActionDefinition", "LivingModelWorkflow", pkg)
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    ev = evaluate_domain(view, "empty-dom", revision=REVISION)
    assert ev.status()["readiness"] == "BLOCKED"
    ph_status = ev.status("phase6_functionalArchitecture")
    assert ph_status["readiness"] == "BLOCKED"
    assert ph_status["phases"][0]["phase_exit"] == "BLOCKED"
    assert ph_status["phases"][0]["method_side_blockers"] == 1
    assert any(g["gate"] == "livingWorkflowContract" for g in ev.gaps("phase6_functionalArchitecture")["method_side_blockers"])


def test_workflow_presence_detection_normalizes_source_paths() -> None:
    from de4sdv.semantic.living_scope import WORKFLOW_SOURCE

    b = cut_method_builder()
    b.package("DE4SDV_EmptyDomain", source="textual-notation-of-model/packages/shared-assets/empty-dom/empty.sysml")
    pkg = b.package("BrokenWorkflow", source="./" + WORKFLOW_SOURCE)
    b.definition("ActionDefinition", "LivingModelWorkflow", pkg)
    b.definition("ActionDefinition", "LivingModelWorkflow", pkg)
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    ev = evaluate_domain(view, "empty-dom", revision=REVISION)
    status = ev.status()
    assert status["readiness"] == "BLOCKED"
    assert status["workflow"]["state"] == "INVALID"


def test_invalid_bound_workflow_cannot_report_complete_assessment() -> None:
    from de4sdv.semantic.living_scope import WORKFLOW_SOURCE

    corpus = _build_living_corpus()
    b = corpus["builder"]
    pkg = b.package("BrokenWorkflow", source=WORKFLOW_SOURCE)
    b.definition("ActionDefinition", "LivingModelWorkflow", pkg)
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    ev = evaluate_domain(view, "ee-vehicle-network", revision=REVISION)
    assert ev.status()["readiness"] == "BLOCKED"
    assert any(g["gate"] == "livingWorkflowContract" for g in ev.gaps()["method_side_blockers"])


def test_boundary_alone_does_not_frame_a_living_domain() -> None:
    corpus = _build_living_corpus()
    b = corpus["builder"]
    b.typed(corpus["concern"], b.kernel_definition("IncrementBoundaryConcern"))
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    ev = evaluate_domain(view, "ee-vehicle-network", revision=REVISION)
    assert [g["gate"] for g in ev.gaps()["blocking"]] == ["incrementHasNonBoundaryConcern"]
    assert ev.status()["readiness"] == "BLOCKED"


def test_living_requirement_with_only_a_case_has_no_architectural_carrier() -> None:
    corpus = _build_living_corpus()
    ev = evaluate_domain(corpus["view"], "ee-vehicle-network", revision=REVISION)
    notes = {g["gate"]: g for g in ev.gaps()["advisory"]}
    assert "requirementCarriedByArchitecture" in notes
    assert notes["requirementCarriedByArchitecture"]["subjects"][0]["element_id"] == corpus["req"]["@id"]
    assert ev.status()["readiness"] == "READY"


def test_failed_case_status_is_not_a_successful_execution_or_an_acceptance() -> None:
    corpus = _build_living_corpus()
    b = corpus["builder"]
    b.attribute(corpus["vc"], "verificationStatus", "Fail")
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    status = evaluate_domain(view, "ee-vehicle-network", revision=REVISION).status()
    coverage = status["verification_coverage"]
    assert coverage["requirements_linked_to_cases"] == 1
    assert coverage["evidence_availability"] == "EXTERNAL_NOT_ASSESSED"
    assert coverage["execution_revision"] is coverage["execution_verdict"] is coverage["acceptance"] is None
    assert "links only" in coverage["claim_boundary"]


def test_unknown_case_evidence_is_visible_but_not_blocking() -> None:
    corpus = _build_living_corpus()
    ev = evaluate_domain(corpus["view"], "verification", revision=REVISION)
    key = "verificationCaseHasEvidenceRecordOrStatus"
    phase = "phase10_vvEvidence"
    gaps = ev.gaps(phase)
    assert gaps["counts"]["input-problem"] == 1
    assert not gaps["method_side_blockers"]
    assert [x["gate"] for x in gaps["advisory"]] == [key]
    assert gaps["advisory"][0]["subjects"][0]["element_id"] == corpus["vc"]["@id"]
    assert gaps["advisory"][0]["reason_codes"] == [me.INPUT_UNAVAILABLE]
    status = ev.status(phase)
    assert status["phases"][0]["gates"][key] == me.STATE_INDETERMINATE
    assert status["counts"]["advisory_indeterminate"] == 1
    assert status["readiness"] == "READY"
    assert ev.next_obligation(phase)["next"] is None


def test_living_domain_surfaces_blocking_gap_and_next_obligation() -> None:
    corpus = _build_living_corpus(drop_derivation=True)
    ev = evaluate_domain(corpus["view"], "ee-vehicle-network", revision=REVISION)
    status = ev.status()
    assert status["readiness"] == "BLOCKED"
    assert status["conformance_verdict"] == me.VERDICT_FAIL
    gaps = ev.gaps()
    assert [g["gate"] for g in gaps["blocking"]] == ["requirementDerivesFromNeed"]
    nxt = ev.next_obligation()
    assert nxt["next"]["gate"] == "requirementDerivesFromNeed"
    assert nxt["next"]["stage"] == "phase5_requirements"
    assert nxt["evaluation_key"] == status["evaluation_key"] == gaps["evaluation_key"]


def test_missing_living_domain_reports_explicit_not_declared() -> None:
    corpus = _build_living_corpus()
    ev = evaluate_domain(corpus["view"], "nonexistent-domain", revision=REVISION)
    status = ev.status()
    assert status["domain"]["resolved"] is False
    assert status["domain"]["resolution"] == "not-declared"
    assert status["readiness"] == "BLOCKED"


# ---------------------------------------------------------------------------
# 3. Model-resident PLEML #MethodCheck rules (positive & adversarial)
# ---------------------------------------------------------------------------


def test_pleml_checks_pass_on_clean_fcfgb_and_legacy_models(tmp_path: Path) -> None:
    corpus = _build_living_corpus(include_fcfgb=True, include_legacy_pm=True)
    view = corpus["view"]
    rdir = _write_synthetic_receipt(
        tmp_path, valid=True, admitted=False, req_id=corpus["req"]["@id"], vc_id=corpus["vc"]["@id"]
    )

    products = discover_products(view)
    assert [p.product_id for p in products] == ["ee_reference_product", "legacy_reference_product"]
    by_id = {p.product_id: p for p in products}
    assert by_id["ee_reference_product"].binding_mode == BINDING_MODE_FCFGB
    assert by_id["legacy_reference_product"].binding_mode == BINDING_MODE_LEGACY

    assert check_feature_binding_integrity(view).status == "satisfied"
    assert check_system2_isolation(view).status == "satisfied"

    ev = evaluate_product(view, "ee_reference_product", revision=REVISION, receipts_dir=rdir)
    status = ev.status()
    assert status["readiness"] == "READY"
    assert status["product"]["binding_mode"] == BINDING_MODE_FCFGB
    assert status["product"]["configuration_valid"] is True
    # D1: candidate configurations still get READY unified product models with portfolio_admitted=False.
    assert status["product"]["portfolio_admitted"] is False
    assert status["verification_coverage"]["active_requirements_total"] == 1
    assert status["verification_coverage"]["active_requirements_verified"] == 1


def test_feature_binding_integrity_rejects_duplicate_one_link_and_non_feature_supplier() -> None:
    corpus = _build_living_corpus()
    b = corpus["builder"]
    # Add a second #FeatureBinding targeting the same sys_usage (ADR 0027 one-link violation).
    dup = b.new(
        "Dependency",
        name="duplicateBind",
        source=FEATURE_MODELS_PREFIX + "sdv_product_line.sysml",
        client=[ref(corpus["sys_usage"])],
        supplier=[ref(corpus["feat_eth"])],
    )
    b.own(corpus["fm1_pkg"], dup)
    _annotate(b, dup, corpus["md_fb"])
    view = ModelView(b.elements, _traversal(b), sources=b.sources)

    outcome = check_feature_binding_integrity(view)
    assert outcome.status == "violated"
    assert any("one-link violation" in d for d in outcome.diagnostics)


def test_product_model_fcfgb_parity_fails_on_unbound_or_invalid_receipt(tmp_path: Path) -> None:
    # Unbound product model (no @FCFGB and no matching projection name).
    corpus = _build_living_corpus(include_fcfgb=False)
    b = corpus["builder"]
    corpus["pm_pd"]["declaredName"] = "UnmatchedProductDef"
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    prod = resolve_product(view, "ee_reference_product")
    assert prod.binding_mode == BINDING_MODE_UNBOUND
    outcome = check_product_model_fcfgb_parity(view, prod)
    assert outcome.status == "violated"
    assert any("binds to no valid #featureConfiguration" in d for d in outcome.diagnostics)

    # Receipt says configuration is invalid.
    corpus2 = _build_living_corpus(include_fcfgb=True)
    rdir_bad = _write_synthetic_receipt(tmp_path, valid=False)
    ev_bad = evaluate_product(corpus2["view"], "ee_reference_product", revision=REVISION, receipts_dir=rdir_bad)
    assert ev_bad.status()["readiness"] == "BLOCKED"
    assert ev_bad.next_obligation()["next"]["gate"] == "productModelsMatchFcfgb"


def test_system2_isolation_rejects_cross_reference_between_sys2_and_sys1_feature_models() -> None:
    corpus = _build_living_corpus()
    b = corpus["builder"]
    # Inject an illegal NamespaceImport from System 2 feature model to System 1 feature model.
    b.relationship(
        "NamespaceImport",
        corpus["fm2_pkg"],
        importedNamespace=ref(corpus["fm1_pkg"]),
    )
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    outcome = check_system2_isolation(view)
    assert outcome.status == "violated"
    assert any("System 2 feature-model element" in d and "System 1" in d for d in outcome.diagnostics)


# ---------------------------------------------------------------------------
# 4. Continuous dual-mode scripts/method_check.py end-to-end
# ---------------------------------------------------------------------------


def test_method_check_evaluates_living_domains_and_products_continuously(tmp_path: Path) -> None:
    corpus = _build_living_corpus(include_fcfgb=True)
    b = corpus["builder"]
    export_path = tmp_path / "living-export.json"
    export_path.write_text(json.dumps(b.export(git_commit=REVISION.git_commit)), encoding="utf-8")
    rdir = _write_synthetic_receipt(tmp_path, valid=True, admitted=False, req_id=corpus["req"]["@id"])

    out_dir = tmp_path / "out"
    result = method_check.check(export_path, REVISION.git_commit, out_dir, receipts_dir=rdir)
    assert result["errors"] == []
    assert [d["id"] for d in result["domains"]] == ["ee-vehicle-network", "verification"]
    assert all(d["readiness"] == "READY" for d in result["domains"])
    assert [p["id"] for p in result["products"]] == ["ee_reference_product"]
    assert result["products"][0]["readiness"] == "READY"
    assert result["pleml_checks"]["blocking_failures"] == 0
    assert (out_dir / "domain-ee-vehicle-network.json").is_file()
    assert (out_dir / "product-ee_reference_product.json").is_file()

    summary = method_check.render_summary(result)
    assert "### Living shared-asset domains" in summary
    assert "eeHardwareDelayGap" in summary
    assert "Receipt reqs / cases" in summary
    assert "Requirements linked to cases" in summary
    assert "verificationCaseHasEvidenceRecordOrStatus" in summary
    assert "INDETERMINATE" in summary
    assert "`ee-vehicle-network`" in summary
    assert "### Product models" in summary
    assert "`ee_reference_product`" in summary
    assert "**PLEML integrity checks:**" in summary


# ---------------------------------------------------------------------------
# 5. Semantic MCP tools: domain_status, product_status, scoped method_gaps & next_obligation
# ---------------------------------------------------------------------------


def test_semantic_mcp_living_domain_and_product_tools_and_single_eval_reuse(tmp_path: Path) -> None:
    corpus = _build_living_corpus(include_fcfgb=True)
    b = corpus["builder"]
    digests = element_digests(b.elements)
    served = ServedModel(
        schema="de4sdv.served-model/v1",
        source_export_sha256="f" * 64,
        element_count=len(b.elements),
        content_sha256=digest_of_element_digests(digests),
    )
    doc_record = ExportDocuments(
        element_sources=dict(b.sources),
        external_references=(),
        source_export_sha256="f" * 64,
        content_sha256=documents_digest(b.sources, (), source_export_sha256="f" * 64),
    )
    rev_binding = binding(
        git_commit=REVISION.git_commit,
        kernel_bindings=b.bindings,
        served_model=served.to_dict(),
        export_documents=doc_record.to_dict(),
    )
    rdir = _write_synthetic_receipt(
        tmp_path, valid=True, admitted=False, req_id=corpus["req"]["@id"], vc_id=corpus["vc"]["@id"]
    )
    service = model_service(rev_binding, _StubRepository(b.elements))
    service.receipts_dir = rdir
    server = create_mcp_server(service)

    def call(tool: str, args: dict[str, Any]) -> dict[str, Any]:
        return json.loads(json.dumps(asyncio.run(server._tool_manager.call_tool(tool, args))))

    # List all living domains warms the single-evaluation cache for every discovered domain.
    all_doms = call("domain_status", {})
    assert all_doms["count"] == 2
    assert [d["id"] for d in all_doms["domains"]] == ["ee-vehicle-network", "verification"]
    after_list = service.method_evaluation_count
    assert after_list == 2

    # Single-domain projections reuse the cached canonical evaluation without recomputing.
    dom_status = call("domain_status", {"domain": "ee-vehicle-network"})
    dom_gaps = call("method_gaps", {"domain": "ee-vehicle-network"})
    dom_next = call("next_obligation", {"domain": "ee-vehicle-network"})
    assert service.method_evaluation_count == after_list
    assert dom_status["evaluation_key"] == dom_gaps["evaluation_key"] == dom_next["evaluation_key"]
    assert dom_status["readiness"] == "READY"
    assert dom_gaps["blocking"] == []
    assert dom_next["next"] is None

    # List all product models warms the cache; single-product projections reuse it and assert READY.
    all_prods = call("product_status", {})
    assert all_prods["count"] == 1
    assert all_prods["products"][0]["readiness"] == "READY"
    prod_after_list = service.method_evaluation_count
    prod_status = call("product_status", {"product": "ee_reference_product"})
    prod_gaps = call("method_gaps", {"product": "ee_reference_product"})
    prod_next = call("next_obligation", {"product": "ee_reference_product"})
    assert service.method_evaluation_count == prod_after_list
    assert prod_status["evaluation_key"] == prod_gaps["evaluation_key"] == prod_next["evaluation_key"]
    assert prod_status["readiness"] == "READY"
    assert prod_status["conformance_verdict"] == me.VERDICT_PASS
    assert prod_status["product"]["binding_mode"] == BINDING_MODE_FCFGB

    # Without revision-matched receipts_dir, SemanticQueryService fails closed (never leaks local checkout).
    unbound_service = model_service(rev_binding, _StubRepository(b.elements))
    assert unbound_service.receipts_dir is None
    unbound_prod = unbound_service.product_status(product="ee_reference_product")
    assert unbound_prod["readiness"] == "BLOCKED"
    assert unbound_prod["evaluation_state"] == me.STATE_INDETERMINATE
    assert unbound_prod["conformance_verdict"] is None
    assert len(unbound_prod["method_side_blockers"]) == 1

    # Refuses missing, conflicting, or invalid phase/scope combinations.
    with pytest.raises(ValueError, match="exactly one of increment, domain, or product"):
        service.method_gaps()
    with pytest.raises(ValueError, match="exactly one of increment, domain, or product"):
        service.next_obligation(domain="ee-vehicle-network", product="ee_reference_product")
    with pytest.raises(ValueError, match="not a living engineering MethodPhase"):
        service.domain_status(phase="phase99_bogus")
    with pytest.raises(ValueError, match="phase filtering does not apply"):
        service.method_gaps(phase="phase5_requirements", product="ee_reference_product")


def test_committed_pleml_receipts_index_real_configurations_and_admission() -> None:
    from de4sdv.semantic.living_evaluation import RECEIPTS_DIR, _load_receipts_index

    indexed = _load_receipts_index(RECEIPTS_DIR)
    aebs = indexed["aebsAutowareLinuxLidarCamera"]
    assert aebs["feature_model"] == "SDVProductLineFeatureModel"
    assert aebs["receipt_file"] == "sdv_product_line.receipt.json"
    assert aebs["configuration"]["valid"] is True
    assert aebs["configuration"]["admission"]["admitted"] is True
    assert indexed["AEBSAutowareLinuxLidarCamera"]["receipt_sha256"] == aebs["receipt_sha256"]

    mac = indexed["appleSiliconMacOSCandidate"]
    assert mac["feature_model"] == "EngineeringExecutionEnvironmentFeatureModel"
    assert mac["configuration"]["valid"] is True
    assert mac["configuration"]["admission"]["admitted"] is False

    zephyr = indexed["nxpZephyrVehicleTargetCandidate"]
    assert zephyr["feature_model"] == "VehicleTargetExecutionEnvironmentFeatureModel"
    assert zephyr["configuration"]["valid"] is True
    assert zephyr["configuration"]["admission"]["admitted"] is False


def test_adr_0029_governance_template_and_workflow_table_are_consistent() -> None:
    from de4sdv.semantic.living_scope import WORKFLOW_SOURCE

    template = (ROOT / ".github/ISSUE_TEMPLATE/engineering-increment.yml").read_text(encoding="utf-8")
    assert 'placeholder: "INC-<SUBJECT>-<SEQ>"' in template
    assert "INC-EE-003" not in template

    workflow = (ROOT / "methodologies/sysmod-sysmlv2/increment-workflow.md").read_text(encoding="utf-8")
    phases_section = workflow.split("## Workflow phases\n", 1)[1].split("### Views per phase\n", 1)[0]
    assert "| 0. Increment framing |" not in phases_section
    assert "| 11. Baseline |" not in phases_section
    assert "| Active work-package framing (`INC-*`) | GitHub Issues and Milestones" in phases_section
    assert "| Baseline closure (`BL-*`) | Configuration Management" in phases_section
    question = "Which views expose living model content to address the concerns their viewpoints frame?"
    assert f"| View publication | {question} |" in phases_section
    step = (ROOT / WORKFLOW_SOURCE).read_text(encoding="utf-8").split("action def PublishViews :>", 1)[1]
    assert question in step.split("*/", 1)[0]


# ---------------------------------------------------------------------------
# 6. Audit regression tests (R1-R11) & permanent guard rails
# ---------------------------------------------------------------------------


def test_r1_verification_case_def_objective_resolves_and_non_requirement_verify_rejected() -> None:
    """VerificationCaseUsage typed by a VerificationCaseDefinition with objective { verify req; } passes;
    a VC verifying only a non-Requirement element fails."""
    corpus = _build_living_corpus()
    b = corpus["builder"]
    verif_pkg = corpus["verif_pkg"]
    # Real SysIDE pattern: VerificationCaseDefinition owns objective { verify req; }, usage is typed by it.
    vc_def = b.definition("VerificationCaseDefinition", "BoundedLatencyCheckDef", verif_pkg)
    b.objective(vc_def, "verifyBoundedLatencyInDef", [corpus["req"]])
    vc_typed = b.usage("VerificationCaseUsage", "vcTypedByDef", verif_pkg, typed_by=[vc_def])
    assert vc_typed
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    ev = evaluate_domain(view, "verification", revision=REVISION)
    assert ev.status()["readiness"] == "READY"
    vc_gate = next(g for g in ev.gates if g.gate_id == "verificationCaseVerifiesRequirement")
    assert vc_gate.verdict == me.VERDICT_PASS
    assert vc_gate.predicate == "verifiesIncrementRequirement"

    # Add a VC that verifies a Need (not a Requirement): must fail verificationCaseVerifiesRequirement.
    vc_bad = b.usage("VerificationCaseUsage", "vcVerifiesNeedOnly", verif_pkg)
    b.objective(vc_bad, "verifyNeed", [corpus["need"]])
    view_bad = ModelView(b.elements, _traversal(b), sources=b.sources)
    ev_bad = evaluate_domain(view_bad, "verification", revision=REVISION)
    assert ev_bad.status()["readiness"] == "BLOCKED"
    assert any(g["gate"] == "verificationCaseVerifiesRequirement" for g in ev_bad.gaps()["blocking"])


def test_r4_evidence_contract_excluded_from_domain_requirements() -> None:
    """EvidenceContract (RequirementUsage subtype) is separated into domain.evidence_contracts, never requirements."""
    corpus = _build_living_corpus()
    b = corpus["builder"]
    ec = b.usage(
        "RequirementUsage",
        "evContractLatency",
        corpus["ee_pkg"],
        typed_by=[b.kernel_definition("EvidenceContract")],
    )
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    dom = resolve_domain(view, "ee-vehicle-network")
    assert ec["@id"] in dom.evidence_contracts
    assert ec["@id"] not in dom.requirements
    # Domain stays READY: EvidenceContract is not falsely evaluated as a Phase 5 requirement.
    ev = evaluate_domain(view, "ee-vehicle-network", revision=REVISION)
    assert ev.status()["readiness"] == "READY"
    assert ev.status()["verification_coverage"]["requirements_total"] == 1


def test_r3_system2_isolation_catches_membership_import_verif_ref_and_composed_eng_env() -> None:
    """System 2 isolation catches MembershipImport, System 1 -> verification/ refs, and composed EngineeringExecEnv."""
    # (a) MembershipImport from System 2 FM -> System 1 FM member.
    c1 = _build_living_corpus()
    b1 = c1["builder"]
    b1.relationship(
        "MembershipImport",
        c1["fm2_pkg"],
        importedMembership=dict(c1["tree1"]["owningRelationship"]),
    )
    v1 = ModelView(b1.elements, _traversal(b1), sources=b1.sources)
    out1 = check_system2_isolation(v1)
    assert out1.status == "violated"
    assert any("importedMembership" in d for d in out1.diagnostics)

    # (b) System 1 living domain importing from shared-assets/verification/.
    c2 = _build_living_corpus()
    b2 = c2["builder"]
    b2.relationship("NamespaceImport", c2["ee_pkg"], importedNamespace=ref(c2["verif_pkg"]))
    v2 = ModelView(b2.elements, _traversal(b2), sources=b2.sources)
    out2 = check_system2_isolation(v2)
    assert out2.status == "violated"
    assert any("System 1 domain ee-vehicle-network" in d for d in out2.diagnostics)

    # (c) System 1 #PhysicalSoftwareRealization root composing a System 2 EngineeringExecutionEnvironment.
    c3 = _build_living_corpus()
    b3 = c3["builder"]
    ee_env_pkg = b3.package(
        "DE4SDV_ExecutionEnvironments",
        source="textual-notation-of-model/packages/architecture/execution_environments.sysml",
    )
    eng_env_def = b3.definition("PartDefinition", "EngineeringExecutionEnvironment", ee_env_pkg)
    phys_root = b3.definition("PartDefinition", "EESoftwareStack", c3["ee_pkg"])
    _annotate(b3, phys_root, b3.kernel_definition("PhysicalSoftwareRealization"))
    b3.usage("PartUsage", "simHost", phys_root, typed_by=[eng_env_def])
    v3 = ModelView(b3.elements, _traversal(b3), sources=b3.sources)
    out3 = check_system2_isolation(v3)
    assert out3.status == "violated"
    assert any("composes System 2 EngineeringExecutionEnvironment" in d for d in out3.diagnostics)


def test_r6_feature_binding_integrity_enforces_feature_metadata_variant_membership_and_arity() -> None:
    """#FeatureBinding requires #feature supplier; #DerivedVariantBinding requires VariantMembership; arity == 1."""
    # (a) Non-#feature PartUsage inside #featureTree must fail #FeatureBinding.
    c1 = _build_living_corpus()
    b1 = c1["builder"]
    non_feat = b1.usage("PartUsage", "helperAttrPart", c1["tree1"])  # no #feature metadata
    other_part = b1.usage("PartUsage", "otherSysPart", c1["ee_pkg"])
    bad_fb = b1.dependency("bindToNonFeature", c1["fm1_pkg"], other_part, non_feat)
    _annotate(b1, bad_fb, c1["md_fb"])
    v1 = ModelView(b1.elements, _traversal(b1), sources=b1.sources)
    o1 = check_feature_binding_integrity(v1)
    assert o1.status == "violated"
    assert any("is not a #feature in a PLEML #featureTree" in d for d in o1.diagnostics)

    # (b) #DerivedVariantBinding pointing to an OwningMembership child (not VariantMembership) must fail.
    c2 = _build_living_corpus()
    b2 = c2["builder"]
    non_variant = b2.usage("PartUsage", "plainOwnedPart", c2["var_part"])
    extra_req = b2.usage("RequirementUsage", "reqExtra", c2["ee_pkg"], typed_by=[b2.kernel_definition("Requirement")])
    bad_dvb = b2.dependency("bindToNonVariant", c2["fm1_pkg"], extra_req, non_variant)
    _annotate(b2, bad_dvb, b2.kernel_definition("DerivedVariantBinding"))
    v2 = ModelView(b2.elements, _traversal(b2), sources=b2.sources)
    o2 = check_feature_binding_integrity(v2)
    assert o2.status == "violated"
    assert any("is not a derived variant" in d for d in o2.diagnostics)

    # (c) Multi-supplier #FeatureBinding dependency must fail.
    c3 = _build_living_corpus()
    b3 = c3["builder"]
    feat2 = b3.usage("PartUsage", "canBus", c3["tree1"])
    _annotate(b3, feat2, c3["md_feat"])
    extra_part = b3.usage("PartUsage", "extraPart", c3["ee_pkg"])
    multi_dep = b3.new(
        "Dependency",
        name="multiSupplierFB",
        source=FEATURE_MODELS_PREFIX + "sdv_product_line.sysml",
        client=[ref(extra_part)],
        supplier=[ref(c3["feat_eth"]), ref(feat2)],
    )
    b3.own(c3["fm1_pkg"], multi_dep)
    _annotate(b3, multi_dep, c3["md_fb"])
    v3 = ModelView(b3.elements, _traversal(b3), sources=b3.sources)
    o3 = check_feature_binding_integrity(v3)
    assert o3.status == "violated"
    assert any("suppliers=2" in d for d in o3.diagnostics)


def test_r7_r8_receipt_integrity_errors_feature_model_mismatch_remedies_and_phase9_contract(tmp_path: Path) -> None:
    """Product evaluation rejects receipt integrity_errors and featureModel mismatch; domain phase 9 returns
    CONTRACT_UNAVAILABLE; failing domain gates attach authoring remedies."""
    # (a) Receipt integrity_errors block product model.
    c1 = _build_living_corpus(include_fcfgb=True)
    rdir_err = _write_synthetic_receipt(tmp_path / "err", valid=True, integrity_errors=["dangling constraint"])
    ev_err = evaluate_product(c1["view"], "ee_reference_product", revision=REVISION, receipts_dir=rdir_err)
    assert ev_err.status()["readiness"] == "BLOCKED"
    assert any("integrity errors" in d for g in ev_err.gaps()["blocking"] for d in g["diagnostics"])

    # (b) Receipt feature_model mismatch blocks product model.
    rdir_fm = _write_synthetic_receipt(tmp_path / "fm", valid=True, feature_model="OtherFeatureModel")
    ev_fm = evaluate_product(c1["view"], "ee_reference_product", revision=REVISION, receipts_dir=rdir_fm)
    assert ev_fm.status()["readiness"] == "BLOCKED"
    assert any("featureModel" in d for g in ev_fm.gaps()["blocking"] for d in g["diagnostics"])

    # (c) Domain phase 9 returns CONTRACT_UNAVAILABLE with verdict None.
    ev_dom = evaluate_domain(c1["view"], "ee-vehicle-network", revision=REVISION)
    st_p9 = ev_dom.status("phase9_variabilityConfiguration")
    assert st_p9["readiness"] == "BLOCKED"
    assert st_p9["executable_contract_available"] is False
    assert st_p9["conformance_verdict"] is None
    assert st_p9["reason_codes"] == [me.CONTRACT_UNAVAILABLE]

    # (d) Failing domain gate attaches remedy (what_to_author + authoring + where).
    c_fail = _build_living_corpus(drop_derivation=True)
    ev_fail = evaluate_domain(c_fail["view"], "ee-vehicle-network", revision=REVISION)
    nxt = ev_fail.next_obligation()["next"]
    assert nxt is not None
    assert nxt["gate"] == "requirementDerivesFromNeed"
    assert nxt.get("what_to_author")
    assert nxt.get("authoring")
    assert nxt.get("where", "").endswith("ee_vehicle_network.sysml")


def test_real_export_shadow_living_domain_and_real_pleml_snapshot(tmp_path: Path) -> None:
    """Permanent real-export shadow guard: run living domain evaluation over genuine_export/inc-aebs-010.json.gz
    remapped into shared-assets/ and verify real pleml-feature-models.elements.json.xz integrity."""
    # 1. Shadow-remap committed genuine SysIDE export into packages/shared-assets/aebs/.
    unpacked = tmp_path / "inc-aebs-010.json"
    unpacked.write_bytes(gzip.decompress(GENUINE_EXPORT.read_bytes()))
    snap = load_export_snapshot(unpacked)
    raw_view = export_view(snap)
    remapped_sources = {
        eid: (
            SHARED_ASSETS_PREFIX + src.replace("\\", "/")[len("textual-notation-of-model/packages/features/"):]
            if src.replace("\\", "/").startswith("textual-notation-of-model/packages/features/")
            else src
        )
        for eid, src in raw_view.sources.items()
    }
    shadow_view = ModelView(
        raw_view.elements,
        raw_view.traversal,
        sources=remapped_sources,
        external_references=raw_view.external_references,
        library_bindings=raw_view.library_bindings,
    )
    domains = discover_domains(shadow_view)
    assert any(d.domain_id == "aebs" for d in domains)
    aebs_dom = resolve_domain(shadow_view, "aebs")
    assert len(aebs_dom.requirements) >= 20
    # EvidenceContracts (if present in the cut) must never bleed into domain.requirements.
    assert set(aebs_dom.requirements).isdisjoint(set(aebs_dom.evidence_contracts))
    ev = evaluate_domain(shadow_view, "aebs", revision=REVISION)
    st = ev.status()
    assert st["domain"]["resolved"] is True
    assert st["method_side_blockers"] == []
    assert st["conformance_verdict"] in {me.VERDICT_PASS, me.VERDICT_FAIL}
    assert ev.evaluation_key == ev.gaps()["evaluation_key"] == ev.next_obligation()["evaluation_key"]

    # 2. Real committed PLEML feature-model snapshot must satisfy featureBindingIntegrity & system2Isolation.
    pleml_xz = RECEIPTS_DIR / "pleml-feature-models.elements.json.xz"
    assert pleml_xz.is_file()
    pleml_doc = json.loads(lzma.decompress(pleml_xz.read_bytes()).decode("utf-8"))
    # Bind real DE4SDV_ProductLineDerivation kernel definitions present in the PLEML snapshot.
    from de4sdv.semantic.revision_index import RevisionIndex
    from de4sdv.sysml_api.errors import IdentityNotFoundError

    pleml_idx = RevisionIndex(pleml_doc["elements"])
    kernel_map: dict[str, str] = {}
    for elem in pleml_doc["elements"]:
        eid = str(elem.get("@id") or "")
        src = str(pleml_doc["element_sources"].get(eid, "")).replace("\\", "/")
        name = str(elem.get("declaredName") or "")
        if src.endswith("de4sdv_product_line_derivation.sysml") and name in {
            "DerivedVariation", "DerivedVariantBinding", "ProductModelProjectionName",
        }:
            kernel_map[name] = eid

    class _PlemlSnapshotTraversal:
        kernel_bindings = None

        def revision_index(self, elems: list[dict[str, Any]]) -> RevisionIndex:
            return pleml_idx

        def kernel_element(self, name: str) -> str:
            if name in kernel_map:
                return kernel_map[name]
            raise IdentityNotFoundError(name)

        def grounding(self, element: Mapping[str, Any], ontology_class: str, _elems: Any) -> str | None:
            target = kernel_map.get(ontology_class)
            if target is None:
                raise IdentityNotFoundError(ontology_class)
            eid = str(element.get("@id") or "")
            if eid == target or target in pleml_idx.generals(eid):
                return target
            for tid in pleml_idx.typed_by(eid):
                if tid == target or target in pleml_idx.generals(tid):
                    return target
            return None

    pleml_view = ModelView(
        pleml_doc["elements"],
        _PlemlSnapshotTraversal(),  # type: ignore[arg-type]
        sources=pleml_doc["element_sources"],
        external_references=tuple(pleml_doc.get("external_references") or ()),
    )
    assert check_feature_binding_integrity(pleml_view).status == "satisfied"
    # Feature-model System 1/System 2 isolation stays satisfied on the real PLEML snapshot.
    fm_sources = {
        eid: src
        for eid, src in pleml_doc["element_sources"].items()
        if not str(src).replace("\\", "/").startswith(SHARED_ASSETS_PREFIX)
    }
    pleml_fm_view = ModelView(
        pleml_doc["elements"],
        _PlemlSnapshotTraversal(),  # type: ignore[arg-type]
        sources=fm_sources,
        external_references=tuple(pleml_doc.get("external_references") or ()),
    )
    assert check_system2_isolation(pleml_fm_view).status == "satisfied"
    # Full PLEML snapshot (including shared-assets/) has zero System 1/System 2 leak failures;
    # only the physical realization metadata anchor check is indeterminate because
    # de4sdv_trace_vocabulary.sysml is outside the PLE-scoped snapshot.
    full_iso = check_system2_isolation(pleml_view)
    assert full_iso.status in {"satisfied", "indeterminate"}, full_iso
    if full_iso.status == "indeterminate":
        assert all("PhysicalEERealization" in d or "PhysicalSoftwareRealization" in d for d in full_iso.diagnostics), full_iso


def test_mcp_docs_match_registered_tool_surface_and_signatures() -> None:
    """Permanent MCP-docs parity guard: keep public MCP & method-tools guides aligned with mcp_server.py."""
    corpus = _build_living_corpus()
    b = corpus["builder"]
    digests = element_digests(b.elements)
    served = ServedModel(
        schema="de4sdv.served-model/v1",
        source_export_sha256="f" * 64,
        element_count=len(b.elements),
        content_sha256=digest_of_element_digests(digests),
    )
    rev_binding = binding(
        git_commit=REVISION.git_commit,
        kernel_bindings=b.bindings,
        served_model=served.to_dict(),
    )
    server = create_mcp_server(model_service(rev_binding, _StubRepository(b.elements)))
    registered_tools = {
        name: list(inspect.signature(tool.fn).parameters.keys())
        for name, tool in server._tool_manager._tools.items()
    }

    public_guide = (ROOT / "docs/guides/query-the-public-model-via-mcp.md").read_text(encoding="utf-8")
    method_guide = (ROOT / "docs/guides/drive-an-increment-with-the-method-tools.md").read_text(encoding="utf-8")

    # Every registered MCP tool must appear in the public MCP guide.
    for tool_name in registered_tools:
        assert f"`{tool_name}`" in public_guide, f"{tool_name} missing from query-the-public-model-via-mcp.md"

    # Parameter contract honesty: increment_status and phase_contract do NOT accept domain/product.
    assert "domain" not in registered_tools["increment_status"]
    assert "product" not in registered_tools["increment_status"]
    assert "domain" not in registered_tools["phase_contract"]
    assert "product" not in registered_tools["phase_contract"]
    assert "`next_obligation`, `method_gaps`, `increment_status`, `phase_contract`" not in public_guide

    # All six method tools and method-check living outputs must appear in the method-tools guide.
    for method_tool in ("domain_status", "product_status", "next_obligation", "method_gaps", "increment_status", "phase_contract"):
        assert f"`{method_tool}(" in method_guide, f"{method_tool} missing from drive-an-increment-with-the-method-tools.md"
    assert "13\n`MethodPhase` literals" not in method_guide
    assert "13 `MethodPhase` literals" not in method_guide
    assert "12\n`MethodPhase` literals" in method_guide or "12 `MethodPhase` literals" in method_guide
    for block_name in (
        "`domains`",
        "`products`",
        "`pleml_checks`",
        "`featureBindingsResolve`",
        "`productModelsMatchFcfgb`",
        "`system2IsolatedFromSystem1`",
        "`sharedAssetsFreeOfFeatureModelImports`",
    ):
        assert block_name in method_guide, f"{block_name} missing from drive-an-increment-with-the-method-tools.md"


def test_a1_a2_a3_a6_a7_a9_a10_a11_fresh_eyes_regressions(tmp_path: Path) -> None:
    """Targeted regression tests for A1-A3, A6-A7, A9-A11 (empty active VCs, unbound pins, shared-asset
    bindings, Phase 2 multi-context story consistency, NAMED_CHECKS adapter fail-closed, multi-part resolve)."""
    from de4sdv.semantic.living_evaluation import method_check_product_model_fcfgb_parity

    # A1: empty active_verification_cases=[] must yield 0 active_requirements_verified (never credit inactive VCs).
    c1 = _build_living_corpus(include_fcfgb=True)
    rdir_empty_vc = _write_synthetic_receipt(
        tmp_path / "a1", valid=True, admitted=False, req_id=c1["req"]["@id"], vc_id=None
    )
    ev_a1 = evaluate_product(c1["view"], "ee_reference_product", revision=REVISION, receipts_dir=rdir_empty_vc)
    assert ev_a1.status()["verification_coverage"] == {
        "active_requirements_total": 1,
        "active_requirements_verified": 0,
        "active_requirements_linked_to_cases": 0,
        "active_verification_cases_total": 0,
        "claim_boundary": "receipt inventory and case links only; not execution or acceptance",
    }

    # A2: check_system2_isolation fails closed (indeterminate) when System 1 physical root exists and EngExecEnv unbound.
    c2 = _build_living_corpus()
    b2 = c2["builder"]
    phys_root = b2.definition("PartDefinition", "EESoftwareStackNoPin", c2["ee_pkg"])
    _annotate(b2, phys_root, b2.kernel_definition("PhysicalSoftwareRealization"))
    v2 = ModelView(b2.elements, _traversal(b2), sources=b2.sources)
    out_a2 = check_system2_isolation(v2)
    assert out_a2.status == "indeterminate"
    assert any("EngineeringExecutionEnvironment is unbound" in d for d in out_a2.diagnostics)

    # A3: #FeatureBinding authored inside shared-assets/ (and crossing into System 2) must fail check_feature_binding_integrity.
    c3 = _build_living_corpus()
    b3 = c3["builder"]
    cross_part = b3.usage("PartUsage", "crossBoundPart", c3["ee_pkg"])
    bad_sa_fb = b3.dependency("illegalCrossInSharedAssets", c3["ee_pkg"], cross_part, c3["feat_host"])
    _annotate(b3, bad_sa_fb, c3["md_fb"])
    v3 = ModelView(b3.elements, _traversal(b3), sources=b3.sources)
    out_a3 = check_feature_binding_integrity(v3)
    assert out_a3.status == "violated"
    assert any("ADR 0027 / Rule 5 requires bindings" in d for d in out_a3.diagnostics)
    assert any("crosses System 1" in d for d in out_a3.diagnostics)

    # A7: NAMED_CHECKS adapter rejects unknown subject_id and fails closed without revision-matched receipts.
    out_a7_bad = method_check_product_model_fcfgb_parity(c1["view"], None, "non-existent-id")  # type: ignore[arg-type]
    assert out_a7_bad.status == "violated"
    out_a7_indet = method_check_product_model_fcfgb_parity(
        c1["view"], None, c1["pm_pkg"]["@id"]  # type: ignore[arg-type]
    )
    assert out_a7_indet.status == "indeterminate"

    # A6: Phase 6 unbound FunctionalRequirementCandidate fails closed when functions & requirements exist.
    c6 = _build_living_corpus()
    b6 = c6["builder"]
    _annotate(b6, c6["sys_def"], b6.kernel_definition("LogicalArchitecture"))
    act_fn = b6.usage("ActionUsage", "forwardSignal", c6["sys_def"], membership="FeatureMembership")
    assert act_fn
    # Strip the pinned source paths for FunctionalRequirementCandidate & workflow so the pin is unbound.
    stripped_sources = {
        eid: src for eid, src in b6.sources.items()
        if not src.endswith("de4sdv_requirements_kernel.sysml") and not src.endswith("de4sdv_increment_workflow.sysml")
    }
    ev_a6_p6 = evaluate_domain(ModelView(b6.elements, _traversal(b6), sources=stripped_sources), "ee-vehicle-network", revision=REVISION)
    p6_gates = {g.gate_id: g for g in ev_a6_p6.gates if g.phase == "phase6_functionalArchitecture"}
    assert "functionalRequirementAllocatedToFunction" in p6_gates
    assert p6_gates["functionalRequirementAllocatedToFunction"].state == me.STATE_INDETERMINATE
    assert p6_gates["functionalRequirementAllocatedToFunction"].verdict is None
    assert ev_a6_p6.status("phase6_functionalArchitecture")["readiness"] == "BLOCKED"

    # A9 & A10: Phase 2 operational context & multi-context story binding (same-context PASS, cross-context actor FAIL).
    from de4sdv.semantic.living_scope import resolve_system_context_def

    c9 = _build_living_corpus()
    b9 = c9["builder"]
    sys_ctx_id = resolve_system_context_def(c9["view"])
    assert sys_ctx_id is not None
    sys_ctx_def = c9["view"].element(sys_ctx_id)
    base_soi_id = c9["view"].index.feature(sys_ctx_id, "systemOfInterest")
    assert base_soi_id is not None
    base_soi = c9["view"].element(base_soi_id)

    def _redef(feat: dict[str, Any], target: dict[str, Any]) -> None:
        b9.relationship(
            "Redefinition", feat,
            general=ref(target), specific=ref(feat),
            subsettedFeature=ref(target), subsettingFeature=ref(feat),
            redefinedFeature=ref(target), redefiningFeature=ref(feat),
        )

    def _param(owner: dict[str, Any], membership: str, kind: str, name: str, target: dict[str, Any]) -> dict[str, Any]:
        p = b9.usage(kind, name, owner, membership=membership)
        b9.own(p, b9.value_expression(p, target), kind="FeatureValue")
        return p

    # Context A + Context B inside the same living domain (e.g. driving / ee multi-context domains).
    ctx_a = b9.usage("PartUsage", "ctxA", c9["ee_pkg"], typed_by=[sys_ctx_def])
    soi_a = b9.usage("PartUsage", "soiA", ctx_a, typed_by=[c9["sys_def"]], membership="FeatureMembership")
    _redef(soi_a, base_soi)
    act_a = b9.usage("PartUsage", "actorA", ctx_a, membership="FeatureMembership")

    ctx_b = b9.usage("PartUsage", "ctxB", c9["ee_pkg"], typed_by=[sys_ctx_def])
    soi_b = b9.usage("PartUsage", "soiB", ctx_b, typed_by=[c9["sys_def"]], membership="FeatureMembership")
    _redef(soi_b, base_soi)
    act_b = b9.usage("PartUsage", "actorB", ctx_b, membership="FeatureMembership")

    # Valid UC bound strictly to Context A.
    uc_ok = b9.usage("UseCaseUsage", "storyA", c9["ee_pkg"])
    _param(uc_ok, "SubjectMembership", "ReferenceUsage", "subjA", soi_a)
    _param(uc_ok, "ActorMembership", "PartUsage", "a1", act_a)

    # Valid UC bound strictly to Context B.
    uc_b_ok = b9.usage("UseCaseUsage", "storyB", c9["ee_pkg"])
    _param(uc_b_ok, "SubjectMembership", "ReferenceUsage", "subjB", soi_b)
    _param(uc_b_ok, "ActorMembership", "PartUsage", "b1", act_b)

    v9_ok = ModelView(b9.elements, _traversal(b9), sources=b9.sources)
    ev9_ok = evaluate_domain(v9_ok, "ee-vehicle-network", revision=REVISION)
    p2_gates = {g.gate_id: g.verdict for g in ev9_ok.gates if g.phase == "phase2_operationalContext"}
    assert p2_gates == {
        "incrementHasOperationalContext": me.VERDICT_PASS,
        "operationalContextHoldsSystemOfInterest": me.VERDICT_PASS,
        "storyBindsSubjectToSystemOfInterest": me.VERDICT_PASS,
        "storyBindsActorsToContextParts": me.VERDICT_PASS,
    }
    assert ev9_ok.status()["readiness"] == "READY"

    # Cross-context actor mixing: UC subject is soiA, but actor binds to act_b (Context B) -> MUST FAIL!
    uc_mix = b9.usage("UseCaseUsage", "storyCrossMix", c9["ee_pkg"])
    _param(uc_mix, "SubjectMembership", "ReferenceUsage", "subjMix", soi_a)
    _param(uc_mix, "ActorMembership", "PartUsage", "wrongActor", act_b)
    v9_mix = ModelView(b9.elements, _traversal(b9), sources=b9.sources)
    ev9_mix = evaluate_domain(v9_mix, "ee-vehicle-network", revision=REVISION)
    assert ev9_mix.status()["readiness"] == "BLOCKED"
    assert any(g["gate"] == "storyBindsActorsToContextParts" for g in ev9_mix.gaps()["blocking"])

    # A11: resolve_product matches secondary PartDefinition names in multi-projection @FCFGB files.
    c11 = _build_living_corpus(include_fcfgb=True)
    b11 = c11["builder"]
    b11.definition("PartDefinition", "EEReferenceProductArch", c11["pm_pkg"], specializes=[c11["sys_def"]])
    v11 = ModelView(b11.elements, _traversal(b11), sources=b11.sources)
    resolved_secondary = resolve_product(v11, "EEReferenceProductArch")
    assert resolved_secondary.resolved is True
    assert resolved_secondary.product_id == "ee_reference_product"


def test_method_docs_and_sysml_contain_no_internal_rollout_stage_jargon() -> None:
    """Permanent hygiene guard: contributor-facing method docs, guides, SysML method models, SVGs,
    issue templates, and living evaluators must never leak internal plan stage numbers (Stage 0..5)."""
    stage_re = re.compile(r"\bstage\s+[0-9][a-z]?\b", re.IGNORECASE)
    targets = [
        *sorted((ROOT / "methodologies/sysmod-sysmlv2").glob("*.md")),
        *sorted((ROOT / "docs/guides").glob("*.md")),
        *sorted((ROOT / "textual-notation-of-model/packages/methods/de4sdv").glob("*.sysml")),
        *sorted((ROOT / "textual-notation-of-model/packages/methods/de4sdv/diagrams").glob("*.svg")),
        ROOT / "de4sdv/semantic/living_scope.py",
        ROOT / "de4sdv/semantic/living_evaluation.py",
        *sorted((ROOT / ".github/ISSUE_TEMPLATE").glob("*.yml")),
    ]
    violations: list[str] = []
    for path in targets:
        if not path.is_file():
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            match = stage_re.search(line)
            if match:
                violations.append(f"{path.relative_to(ROOT)}:{lineno}: {match.group(0)!r}")
    assert violations == [], (
        "Internal rollout stage numbers belong in docs/plans/ or ADRs, not contributor docs or SysML models: "
        f"{violations}"
    )

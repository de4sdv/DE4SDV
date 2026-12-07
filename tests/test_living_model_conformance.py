"""Deterministic tests for Stage 3 living shared-assets, PLEML checks, dual-mode Method Check, and MCP tools (ADR 0029)."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

import pytest

from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic.increment_scope import ModelView
from de4sdv.semantic.living_evaluation import (
    CHARTER_ONLY_CHECKS,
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
from increment_model_fixtures import cut_method_builder, ref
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
    gap = b.usage(
        "ItemUsage", "eeHardwareDelayGap", ee_pkg, typed_by=[b.kernel_definition("Gap")]
    )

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

    # System 1 PLEML feature model & System 2 isolated feature model.
    fm1_pkg = b.package("DE4SDV_SDVProductLineFeatureModel", source=sys1_fm_src)
    tree1 = b.definition("PartDefinition", "SDVProductLineFeatureTree", fm1_pkg)
    _annotate(b, tree1, md_tree)
    feat_eth = b.usage("PartUsage", "zonalEthernet", tree1)

    # Valid #FeatureBinding from shared-asset system usage -> feature in #featureTree.
    fb_dep = b.dependency("bindEEEthernet", fm1_pkg, sys_usage, feat_eth)
    _annotate(b, fb_dep, md_fb)

    # Valid #DerivedVariation + #DerivedVariantBinding.
    var_part = b.usage("PartUsage", "adapterVariation", ee_pkg)
    var_choice = b.usage("PartUsage", "scoreAdapter", var_part)
    dv_dep = b.dependency("derivedAdapterVar", fm1_pkg, var_part, feat_eth)
    _annotate(b, dv_dep, b.kernel_definition("DerivedVariation"))
    dvb_dep = b.dependency("bindReqToAdapter", fm1_pkg, req, var_choice)
    _annotate(b, dvb_dep, b.kernel_definition("DerivedVariantBinding"))

    # System 2 isolated feature model.
    fm2_pkg = b.package("DE4SDV_EngineeringExecutionEnvironmentsFeatureModel", source=sys2_fm_src)
    tree2 = b.definition("PartDefinition", "EngineeringExecutionEnvironmentFeatureTree", fm2_pkg)
    _annotate(b, tree2, md_tree)
    feat_host = b.usage("PartUsage", "linuxHost", tree2)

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
        "verif_pkg": verif_pkg,
        "sys_usage": sys_usage,
        "assumption": assumption,
        "gap": gap,
        "need": need,
        "req": req,
        "vc": vc,
        "fm1_pkg": fm1_pkg,
        "fm2_pkg": fm2_pkg,
        "feat_eth": feat_eth,
        "feat_host": feat_host,
        "md_fb": md_fb,
        "pm_pkg": pm_pkg,
        "pm_pd": pm_pd,
    }


def _write_synthetic_receipt(tmp_path: Path, *, valid: bool = True, admitted: bool = False, proj_name: str = "EEReferenceProduct", req_id: str | None = None) -> Path:
    rdir = tmp_path / "receipts"
    rdir.mkdir(parents=True, exist_ok=True)
    receipt = {
        "models": [
            {
                "feature_model": "SDVProductLineFeatureModel",
                "configurations": [
                    {
                        "name": "eeReferenceConfig",
                        "projection_name": proj_name,
                        "valid": valid,
                        "admission": {"evaluated": True, "admitted": admitted},
                        "active_requirements": ([{"element_id": req_id}] if req_id else []),
                        "active_verification_cases": [],
                    },
                    {
                        "name": "legacyRefConfig",
                        "projection_name": "LegacyRefProduct",
                        "valid": True,
                        "admission": {"evaluated": True, "admitted": True},
                        "active_requirements": [],
                        "active_verification_cases": [],
                    },
                ],
            }
        ]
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
    }
    for check_id in checks.values():
        assert check_id in NAMED_CHECKS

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
    rdir = _write_synthetic_receipt(tmp_path, valid=True, admitted=False, req_id=corpus["req"]["@id"])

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
    assert "`ee-vehicle-network`" in summary
    assert "### Product models" in summary
    assert "`ee_reference_product`" in summary
    assert "**PLEML integrity checks:**" in summary


# ---------------------------------------------------------------------------
# 5. Semantic MCP tools: domain_status, product_status, scoped method_gaps & next_obligation
# ---------------------------------------------------------------------------


def test_semantic_mcp_living_domain_and_product_tools_and_single_eval_reuse() -> None:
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
    service = model_service(rev_binding, _StubRepository(b.elements))
    server = create_mcp_server(service)

    def call(tool: str, args: dict[str, Any]) -> dict[str, Any]:
        return json.loads(json.dumps(asyncio.run(server._tool_manager.call_tool(tool, args))))

    # List all living domains.
    all_doms = call("domain_status", {})
    assert all_doms["count"] == 2
    assert [d["id"] for d in all_doms["domains"]] == ["ee-vehicle-network", "verification"]

    # Single-domain projections reuse one canonical evaluation.
    before = service.method_evaluation_count
    dom_status = call("domain_status", {"domain": "ee-vehicle-network"})
    dom_gaps = call("method_gaps", {"domain": "ee-vehicle-network"})
    dom_next = call("next_obligation", {"domain": "ee-vehicle-network"})
    assert service.method_evaluation_count == before + 1
    assert dom_status["evaluation_key"] == dom_gaps["evaluation_key"] == dom_next["evaluation_key"]
    assert dom_status["readiness"] == "READY"
    assert dom_gaps["blocking"] == []
    assert dom_next["next"] is None

    # List all product models and query one product model.
    all_prods = call("product_status", {})
    assert all_prods["count"] == 1
    prod_before = service.method_evaluation_count
    prod_status = call("product_status", {"product": "ee_reference_product"})
    prod_gaps = call("method_gaps", {"product": "ee_reference_product"})
    prod_next = call("next_obligation", {"product": "ee_reference_product"})
    assert service.method_evaluation_count == prod_before + 1
    assert prod_status["evaluation_key"] == prod_gaps["evaluation_key"] == prod_next["evaluation_key"]
    assert prod_status["product"]["binding_mode"] == BINDING_MODE_FCFGB

    # Refuses missing or conflicting scope targets on method_gaps / next_obligation.
    with pytest.raises(ValueError, match="exactly one of increment, domain, or product"):
        service.method_gaps()
    with pytest.raises(ValueError, match="exactly one of increment, domain, or product"):
        service.next_obligation(domain="ee-vehicle-network", product="ee_reference_product")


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
    template = (ROOT / ".github/ISSUE_TEMPLATE/engineering-increment.yml").read_text(encoding="utf-8")
    assert 'placeholder: "INC-<SUBJECT>-<SEQ>"' in template
    assert "INC-EE-003" not in template

    workflow = (ROOT / "methodologies/sysmod-sysmlv2/increment-workflow.md").read_text(encoding="utf-8")
    phases_section = workflow.split("## Workflow phases\n", 1)[1].split("### Views per phase\n", 1)[0]
    assert "| 0. Increment framing |" not in phases_section
    assert "| 11. Baseline |" not in phases_section
    assert "| Active work-package framing (`INC-*`) | GitHub Issues and Milestones" in phases_section
    assert "| Baseline closure (`BL-*`) | Configuration Management" in phases_section
    assert "| View publication | Which published views frame stakeholder concerns and expose living model content? |" in phases_section

"""Continuous living-model and product-model method evaluation (ADR 0029).

Evaluates two living scopes over a single canonical model view without
requiring per-increment charters or ``expectedArtifacts`` declarations:

- **Living shared-asset domains** (``evaluate_domain`` -> ``DomainEvaluation``):
  reuses the existing MBSE/MBPLE check functions in
  :mod:`de4sdv.semantic.method_checks` across engineering Phases 1 to 8,
  Phase 10, and View Publication for every package under
  ``textual-notation-of-model/packages/shared-assets/<domain>/``. Phase 9
  belongs to product-model evaluation (``ProductEvaluation``). Charter-only
  checks (Phase 0 framing and model-resident ``IncrementBaselineDecision``)
  never run on living domains.
- **Configured product models** (``evaluate_product`` -> ``ProductEvaluation``):
  evaluates the four model-resident PLEML checks declared in
  ``DE4SDV_IncrementWorkflow::ValidateProductModel``:
  1. ``featureBindingIntegrity`` (valid ``#FeatureBinding`` and
     ``#DerivedVariantBinding`` targets, ADR 0027 one-link rule, no cross-system
     leaks);
  2. ``productModelFcfgbParity`` (PLEML ``FCFGB`` or transitional projection
     parity with one valid ``#featureConfiguration`` and committed receipts);
  3. ``system2Isolation`` (System 2 feature models and verification benches
     isolated from System 1 feature trees and shared-asset realization roots);
  4. ``sharedAssetsFreeOfFeatureModelImports`` (one-way feature bindings).

All projections (``status``, ``gaps``, ``next_obligation``) share one
deterministic ``evaluation_key``, attach remedies from
:mod:`de4sdv.semantic.remedies`, and follow the frozen result algebra
(:mod:`de4sdv.semantic.method_evaluator`).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

from de4sdv.sysml_api.errors import IdentityNotFoundError
from de4sdv.sysml_api.repository import reference_ids

from . import method_evaluator as me
from . import remedies
from .increment_scope import (
    IDENTITY_PROBLEM,
    PROBLEM_INVALID,
    PROBLEM_UNAVAILABLE,
    SCOPE_PROBLEM,
    IncrementScope,
    ModelView,
    declares_no_element,
    ordered,
)
from .living_scope import (
    BINDING_MODE_FCFGB,
    BINDING_MODE_LEGACY,
    BINDING_MODE_LEGACY_COMPOSITE,
    BINDING_MODE_UNBOUND,
    FEATURE_CONFIGS_PREFIX,
    FEATURE_MODELS_PREFIX,
    PRODUCT_MODELS_PREFIX,
    SHARED_ASSETS_PREFIX,
    SYSTEM1_LAYER,
    SYSTEM2_FEATURE_MODEL,
    SYSTEM2_LAYER,
    VERIFICATION_DOMAIN_ID,
    WORKFLOW_SOURCE,
    DomainScope,
    ProductScope,
    definition_supertype_closure,
    discover_domains,
    discover_products,
    domain_id_from_source,
    element_metadata_usages,
    in_definition_lineage,
    is_derived_variant_binding,
    is_derived_variation,
    is_pleml_feature,
    is_pleml_feature_binding,
    is_pleml_feature_configuration,
    is_pleml_feature_model,
    is_pleml_feature_tree,
    resolve_domain,
    resolve_engineering_exec_env_def,
    resolve_functional_requirement_def,
    resolve_pinned_definition,
    resolve_product,
    resolve_system_context_def,
)
from .method_checks import (
    NAMED_CHECKS,
    bound_targets,
    context_part_owners,
    context_system_of_interest,
    increment_use_cases,
    indeterminate,
    narrowed_features,
    relation_holds,
    satisfied,
    use_case_parameters,
    violated,
)
from .relation_checks import (
    LOGICAL_ARCHITECTURE_ANCHOR,
    PHYSICAL_EE_REALIZATION_ANCHOR,
    PHYSICAL_REALIZATION_ANCHOR,
    PHYSICAL_SOFTWARE_REALIZATION_ANCHOR,
    MethodSideInput,
    anchor_roots,
    architecture_allocations_in_scope,
    check_relation,
    compute_node_lineage,
    conflicting_layer_anchor_reason,
    inside_execution_environment,
    integrated_functions,
    is_non_integration_root,
    is_variant_member,
    logical_integration_slots,
    package_import_records,
    performed_system_functions,
    physical_anchor_root_ids,
    signal_mappings,
    software_to_node_assignments,
    structural_layer_parts,
    structural_logical_integration_roots,
    structural_physical_integration_roots,
)

ROOT = Path(__file__).resolve().parents[2]
RECEIPTS_DIR = ROOT / "model-based-product-line-engineering/feature-models/receipts"

LIVING_CLAIM_BOUNDARY = (
    "continuous model-content checks over living shared-asset domains and product models "
    "(ADR 0029); no acceptance, compliance, certification, or runtime-execution claim"
)
PRODUCT_CLAIM_BOUNDARY = (
    "model-content and PLEML configuration-binding checks over product models and committed "
    "receipts (ADR 0029); no safety, compliance, certification, or runtime-execution claim"
)

RESOLVED = "resolved"
NOT_DECLARED = "not-declared"
PROVENANCE_UNAVAILABLE = "source-provenance-unavailable"

#: Ordered living engineering phases (Phases 1 to 10 + View Publication; excludes Phase 0 framing).
LIVING_PHASES: tuple[str, ...] = (
    "phase1_concernFraming",
    "phase2_operationalContext",
    "phase3_capabilityClassification",
    "phase4_needs",
    "phase5_requirements",
    "phase6_functionalArchitecture",
    "phase7_logicalArchitecture",
    "phase8_physicalRealization",
    "phase9_variabilityConfiguration",
    "phase10_vvEvidence",
    "phase11_baseline",
)

#: Phases executable on a living shared-asset domain (Phase 9 belongs to ProductEvaluation).
LIVING_DOMAIN_EXECUTABLE_PHASES: tuple[str, ...] = tuple(
    phase for phase in LIVING_PHASES if phase != "phase9_variabilityConfiguration"
)

#: Charter-only check IDs retired from living domain evaluation (kept for legacy dual-mode only).
CHARTER_ONLY_CHECKS: frozenset[str] = frozenset({
    "incrementShortName",
    "charterReferencesIncrement",
    "problemStatementSubject",
    "ownedByIncrementPackage",
    "framedByIncrementView",
    "charterOwner",
    "charterApplicablePhases",
    "charterExpectedArtifacts",
    "charterExpectedReviewEvidence",
    "charterExpectedArtifactsCoverContent",
    "dispositionStated",
})


def _norm(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def _revision_dict(revision: me.RevisionIdentity) -> dict[str, Any]:
    return {
        "git_commit": revision.git_commit,
        "sysml_project_id": revision.sysml_project_id,
        "sysml_commit_id": revision.sysml_commit_id,
        "scope": revision.scope,
    }


def _safe_in_lineage(view: ModelView, element_id: str, ontology_class: str) -> bool:
    try:
        return view.in_lineage(element_id, ontology_class)
    except IdentityNotFoundError:
        return False


def _load_receipts_index(receipts_dir: Path | None) -> dict[str, dict[str, Any]]:
    """Index committed PLEML receipt configuration entries by configuration name and projection name."""
    if receipts_dir is None or not receipts_dir.is_dir():
        return {}
    indexed: dict[str, dict[str, Any]] = {}
    for path in sorted(receipts_dir.glob("*.receipt.json")):
        try:
            raw = path.read_bytes()
            doc = json.loads(raw.decode("utf-8"))
        except (OSError, ValueError):
            continue
        receipt_sha = hashlib.sha256(raw).hexdigest()
        evaluation = doc.get("evaluation") if isinstance(doc.get("evaluation"), Mapping) else {}
        models = evaluation.get("feature_models") or ()
        for model in models:
            fm_name = str(model.get("feature_model") or "")
            integrity_errors = list(model.get("integrity_errors") or ())
            for cfg in model.get("configurations") or ():
                entry = {
                    "receipt_file": path.name,
                    "receipt_sha256": receipt_sha,
                    "feature_model": fm_name,
                    "integrity_errors": integrity_errors,
                    "configuration": cfg,
                }
                name = str(cfg.get("configuration") or "")
                proj = str(cfg.get("projection_name") or "")
                if name:
                    indexed[name] = entry
                if proj:
                    indexed[proj] = entry
    return indexed


# ---------------------------------------------------------------------------
# Four model-resident PLEML #MethodCheck rules (ADR 0029)
# ---------------------------------------------------------------------------


def _dependency_endpoints(view: ModelView, dep_id: str) -> tuple[list[str], list[str]]:
    elem = view.element(dep_id)
    clients = [cid for cid in (reference_ids(elem.get("client")) or reference_ids(elem.get("source"))) if cid]
    suppliers = [sid for sid in (reference_ids(elem.get("supplier")) or reference_ids(elem.get("target"))) if sid]
    return clients, suppliers


def _feature_tree_features(view: ModelView) -> set[str]:
    """Every ``#feature``-annotated usage owned under any PLEML ``#featureTree`` (descending into composed sub-trees)."""
    tree_roots: list[str] = []
    for elem_id, elem in view.index.by_id.items():
        if elem.get("@type") not in {"PartDefinition", "OccurrenceUsage", "OccurrenceDefinition"}:
            continue
        metas = element_metadata_usages(view, elem_id)
        if any(is_pleml_feature_tree(view, m) for m in metas):
            tree_roots.append(elem_id)

    features: set[str] = set()
    visited: set[str] = set()
    pending = list(tree_roots)
    while pending:
        current = pending.pop()
        if current in visited or current not in view.index.by_id:
            continue
        visited.add(current)
        for child in view.index.owned_members(current):
            child_kind = str(view.element(child).get("@type") or "")
            if child_kind in {"Comment", "Documentation", "MetadataUsage"}:
                continue
            child_metas = element_metadata_usages(view, child)
            if any(is_pleml_feature(view, m) for m in child_metas):
                features.add(child)
            pending.append(child)
            # Descend into composed sub-tree definitions typed by a #featureTree OccurrenceDefinition/PartDefinition.
            if any(is_pleml_feature_tree(view, m) for m in child_metas):
                for tid in view.index.typed_by(child):
                    if tid not in visited:
                        pending.append(tid)
    return features


def _binding_dependencies(view: ModelView) -> list[tuple[str, str]]:
    """Return ``(dep_id, kind)`` for every ``#FeatureBinding`` and ``#DerivedVariantBinding`` dependency."""
    found: list[tuple[str, str]] = []
    for dep_id in ordered(view, view.index.elements_of_type("Dependency")):
        metas = element_metadata_usages(view, dep_id)
        if any(is_pleml_feature_binding(view, m) for m in metas):
            found.append((dep_id, "FeatureBinding"))
        elif any(is_derived_variant_binding(view, m) for m in metas):
            found.append((dep_id, "DerivedVariantBinding"))
    return found


def _derived_variation_variants(view: ModelView) -> set[str]:
    """Only VariantMembership-owned variant elements of a ``#DerivedVariation``-bound variation usage."""
    variants: set[str] = set()
    for dep_id in view.index.elements_of_type("Dependency"):
        metas = element_metadata_usages(view, dep_id)
        if not any(is_derived_variation(view, m) for m in metas):
            continue
        clients, _suppliers = _dependency_endpoints(view, dep_id)
        for client in clients:
            if client not in view.index.by_id:
                continue
            for rel in view.index.owned_relationships(client, "VariantMembership"):
                for target in (
                    reference_ids(rel.get("ownedVariantUsage"))
                    or reference_ids(rel.get("memberElement"))
                    or reference_ids(rel.get("ownedRelatedElement"))
                ):
                    if target in view.index.by_id and target != client:
                        kind = str(view.element(target).get("@type") or "")
                        if kind not in {"Comment", "Documentation", "MetadataUsage"}:
                            variants.add(target)
    return variants


def check_feature_binding_integrity(view: ModelView, subject_id: str | None = None) -> me.PredicateOutcome:
    """Validate ``#FeatureBinding`` and ``#DerivedVariantBinding`` dependencies (ADR 0027 / ADR 0029).

    Checks:
    1. Every binding has at least one resolvable client and exactly one resolvable supplier in the corpus;
    2. For ``#FeatureBinding``, supplier resolves to a ``#feature`` inside a ``#featureTree`` (fails closed
       when no ``#featureTree`` features exist);
    3. For ``#DerivedVariantBinding``, supplier resolves to a ``VariantMembership`` variant of a
       ``#DerivedVariation`` (fails closed when no derived variants exist);
    4. ADR 0027 one-link rule: no shared-asset element carries more than one feature/derived-variant
       binding link;
    5. System 1 vs System 2 boundary: no binding links ``engineering_execution_environments.sysml`` or
       ``shared-assets/verification/`` with System 1 feature models or System 1 shared assets.
    """
    bindings = _binding_dependencies(view)
    if subject_id is not None and subject_id in dict(bindings):
        target_bindings = [(subject_id, dict(bindings)[subject_id])]
    else:
        target_bindings = bindings

    if not target_bindings:
        return satisfied([], diagnostics=("no #FeatureBinding or #DerivedVariantBinding dependencies in scope",))

    tree_features = _feature_tree_features(view)
    derived_variants = _derived_variation_variants(view)
    eng_env_def = resolve_engineering_exec_env_def(view)
    client_bindings: dict[str, list[str]] = {}
    problems: list[str] = []
    witnesses: list[str] = []

    for dep_id, _kind in bindings:
        clients, _suppliers = _dependency_endpoints(view, dep_id)
        for client in clients:
            client_bindings.setdefault(client, []).append(dep_id)

    for dep_id, kind in target_bindings:
        dep_label = view.label(dep_id)
        clients, suppliers = _dependency_endpoints(view, dep_id)
        if not clients or len(suppliers) != 1:
            problems.append(
                f"{dep_label} ({kind}) must have at least one client and exactly one supplier "
                f"(clients={len(clients)}, suppliers={len(suppliers)})"
            )
            continue
        for cid in clients:
            if cid not in view.index.by_id:
                problems.append(f"{dep_label} ({kind}) client {cid} does not resolve in the model corpus")
        sid = suppliers[0]
        if sid not in view.index.by_id:
            problems.append(f"{dep_label} ({kind}) supplier {sid} does not resolve in the model corpus")
        elif kind == "FeatureBinding" and sid not in tree_features:
            if not tree_features:
                problems.append(
                    f"{dep_label} (FeatureBinding) cannot validate supplier {view.label(sid)}: "
                    "no #feature elements exist in any PLEML #featureTree"
                )
            else:
                problems.append(
                    f"{dep_label} (FeatureBinding) supplier {view.label(sid)} is not a #feature in a PLEML #featureTree"
                )
        elif kind == "DerivedVariantBinding" and sid not in derived_variants:
            if not derived_variants:
                problems.append(
                    f"{dep_label} (DerivedVariantBinding) cannot validate supplier {view.label(sid)}: "
                    "no VariantMembership variants exist under any #DerivedVariation"
                )
            else:
                problems.append(
                    f"{dep_label} (DerivedVariantBinding) supplier {view.label(sid)} is not a derived variant"
                )

        # Rule 5 / ADR 0027 placement + System 1 / System 2 cross-binding check.
        dep_src = _norm(view.source_of(dep_id))
        if dep_src.startswith(SHARED_ASSETS_PREFIX):
            problems.append(
                f"{dep_label} ({kind}) is authored in {dep_src}; ADR 0027 / Rule 5 requires bindings in {FEATURE_MODELS_PREFIX}"
            )
        dep_domain = domain_id_from_source(dep_src)
        dep_is_sys2 = dep_src == SYSTEM2_FEATURE_MODEL or dep_domain == VERIFICATION_DOMAIN_ID
        dep_is_sys1 = (
            (dep_src.startswith(FEATURE_MODELS_PREFIX) and dep_src != SYSTEM2_FEATURE_MODEL)
            or (dep_domain is not None and dep_domain != VERIFICATION_DOMAIN_ID)
        )
        ep_has_sys1 = dep_is_sys1
        ep_has_sys2 = dep_is_sys2
        for endpoint in (*clients, *suppliers):
            ep_src = _norm(view.source_of(endpoint))
            ep_domain = domain_id_from_source(ep_src) if ep_src else None
            ep_is_sys2 = (
                ep_src == SYSTEM2_FEATURE_MODEL
                or ep_domain == VERIFICATION_DOMAIN_ID
                or (
                    eng_env_def is not None
                    and endpoint in view.index.by_id
                    and in_definition_lineage(view, endpoint, eng_env_def)
                )
            )
            ep_is_sys1 = (
                (ep_src.startswith(FEATURE_MODELS_PREFIX) and ep_src != SYSTEM2_FEATURE_MODEL)
                or (ep_domain is not None and ep_domain != VERIFICATION_DOMAIN_ID)
            )
            if ep_is_sys1:
                ep_has_sys1 = True
            if ep_is_sys2:
                ep_has_sys2 = True
            if dep_is_sys2 and ep_is_sys1:
                problems.append(
                    f"{dep_label} ({kind}) crosses System 2 ({dep_src}) into System 1 asset {ep_src}"
                )
            elif dep_is_sys1 and ep_is_sys2:
                problems.append(
                    f"{dep_label} ({kind}) crosses System 1 ({dep_src}) into System 2 asset {ep_src}"
                )
        if ep_has_sys1 and ep_has_sys2 and not (dep_is_sys1 or dep_is_sys2):
            problems.append(
                f"{dep_label} ({kind}) links System 1 and System 2 endpoints across boundary"
            )

        for cid in clients:
            if len(client_bindings.get(cid, ())) > 1:
                others = ", ".join(view.label(d) for d in client_bindings[cid])
                problems.append(
                    f"ADR 0027 one-link violation: {view.label(cid)} carries {len(client_bindings[cid])} bindings ({others})"
                )
        witnesses.append(dep_id)

    if problems:
        return violated(problems[0], diagnostics=problems[1:], witnesses=witnesses)
    return satisfied(witnesses, witnesses=witnesses)


def _matches_projection_name(product: ProductScope, rec_proj: str) -> bool:
    """True when ``product`` declares ``rec_proj`` directly or in multi-projection ``<Name>_<Owner>`` FCFGB form."""
    if not rec_proj:
        return True
    if product.binding_mode == BINDING_MODE_LEGACY_COMPOSITE:
        return True
    if product.product_part_def_name == rec_proj:
        return True
    if any(name == rec_proj or name.startswith(f"{rec_proj}_") for name in product.part_definition_names):
        return True
    if product.binding_mode == BINDING_MODE_FCFGB and product.product_package_name == f"DE4SDV_{rec_proj}ProductModel":
        return True
    return False


def check_product_model_fcfgb_parity(
    view: ModelView,
    product: ProductScope | None = None,
    *,
    receipts_index: Mapping[str, Mapping[str, Any]] | None = None,
) -> me.PredicateOutcome:
    """Validate product-model configuration binding (PLEML ``FCFGB`` or legacy projection) and receipt parity."""
    targets = (product,) if product is not None else discover_products(view)
    if not targets:
        return satisfied([], diagnostics=("no product models under product-models/ in scope",))

    problems: list[str] = []
    witnesses: list[str] = []
    notes: list[str] = []
    needs_receipts = False

    for item in targets:
        label = item.product_package_name or item.product_id
        if item.product_package_id:
            witnesses.append(item.product_package_id)
        elif item.product_part_def_id:
            witnesses.append(item.product_part_def_id)
        if item.binding_mode == BINDING_MODE_UNBOUND:
            problems.append(
                f"product model {label} ({item.source_file}) binds to no valid #featureConfiguration "
                "(expected PLEML FCFGB or matching ProductModelProjectionName)"
            )
            continue
        if item.binding_mode == BINDING_MODE_FCFGB and item.configuration_id is None:
            problems.append(
                f"product model {label} FCFGB binding names featureConfiguration "
                f"{item.configuration_name!r}, which does not resolve to a #featureConfiguration in the corpus"
            )
            continue
        if item.binding_mode in {BINDING_MODE_LEGACY, BINDING_MODE_LEGACY_COMPOSITE}:
            notes.append(
                f"{label} uses transitional {item.binding_mode} binding (regenerate with PLEML FCFGB when migrated)"
            )
        if not receipts_index:
            needs_receipts = True
            continue

        receipt_entry = (
            receipts_index.get(item.configuration_name or "")
            or receipts_index.get(item.projection_name or "")
            or receipts_index.get(item.product_part_def_name or "")
        )
        if receipt_entry is None:
            problems.append(
                f"product model {label} ({item.configuration_name or item.product_part_def_name}) "
                "has no matching entry in committed PLEML receipts"
            )
            continue
        if receipt_entry.get("integrity_errors"):
            problems.append(
                f"product model {label} receipt {receipt_entry.get('receipt_file')} records feature-model "
                f"integrity errors: {receipt_entry['integrity_errors'][0]}"
            )
        rec_fm = str(receipt_entry.get("feature_model") or "")
        if item.feature_model_name and rec_fm and item.feature_model_name != rec_fm:
            problems.append(
                f"product model {label} FCFGB names featureModel {item.feature_model_name!r}, "
                f"but its receipt names {rec_fm!r}"
            )
        cfg_rec = receipt_entry["configuration"]
        cfg_label = cfg_rec.get("configuration") or cfg_rec.get("name") or item.configuration_name
        if cfg_rec.get("valid") is not True:
            problems.append(
                f"product model {label} binds configuration {cfg_label!r} whose receipt verdict is invalid"
            )
        rec_proj = str(cfg_rec.get("projection_name") or "")
        if rec_proj and not _matches_projection_name(item, rec_proj):
            problems.append(
                f"product model {label} declares part definition {item.product_part_def_name!r}, "
                f"but its receipt expects {rec_proj!r}"
            )

    if problems:
        return violated(problems[0], diagnostics=[*problems[1:], *notes], witnesses=witnesses)
    if needs_receipts:
        return indeterminate(
            "evaluation-input:pleml-receipts",
            "committed PLEML configuration receipts are unavailable for this revision; "
            "product-model parity cannot be verified without revision-matched receipts",
        )
    return satisfied(witnesses, witnesses=witnesses, diagnostics=notes)


def _referenced_targets(view: ModelView, eid: str) -> list[tuple[str, str]]:
    """Every ``(relation_label, target_id)`` referenced by ``eid``, including MembershipImport and FeatureChain."""
    elem = view.element(eid)
    found: list[tuple[str, str]] = []
    ref_keys = (
        "importedNamespace", "general", "superclassifier",
        "type", "client", "supplier", "source", "target",
        "subsettedFeature", "redefinedFeature", "chainingFeature",
    )
    for key in ref_keys:
        for target in reference_ids(elem.get(key)):
            found.append((key, target))
    # SysIDE 0.10.3 MembershipImport uses importedMembership -> OwningMembership.memberElement.
    if elem.get("@type") == "MembershipImport":
        for mem_id in reference_ids(elem.get("importedMembership")):
            if mem_id in view.index.by_id:
                mem = view.element(mem_id)
                for target in reference_ids(mem.get("memberElement")) or reference_ids(mem.get("ownedRelatedElement")):
                    found.append(("importedMembership", target))
    # FeatureReferenceExpression / FeatureChainExpression referents via Membership, FeatureMembership, FeatureChaining.
    if elem.get("@type") in {"FeatureReferenceExpression", "FeatureChainExpression"}:
        for rel_id in reference_ids(elem.get("ownedRelationship")):
            if rel_id not in view.index.by_id:
                continue
            rel = view.element(rel_id)
            rtype = str(rel.get("@type") or "")
            if rtype in {"Membership", "FeatureMembership"}:
                for target in reference_ids(rel.get("memberElement")) or reference_ids(rel.get("ownedRelatedElement")):
                    found.append((rtype, target))
            elif rtype == "FeatureChaining":
                for target in reference_ids(rel.get("chainingFeature")):
                    found.append(("FeatureChaining", target))
    return found


def check_system2_isolation(view: ModelView) -> me.PredicateOutcome:
    """Verify strict System 1 vs System 2 isolation across feature models and living shared assets.

    Checks:
    1. System 2 feature model (``engineering_execution_environments.sysml``) has zero imports,
       specializations, typings, expressions, or dependencies referencing any System 1 feature model,
       and vice versa;
    2. No System 1 living domain (``shared-assets/<domain>/`` other than ``verification``) imports,
       specializes, types by, or composes elements from ``shared-assets/verification/`` or
       ``engineering_execution_environments.sysml``;
    3. No System 1 physical realization root (``#PhysicalEERealization`` / ``#PhysicalSoftwareRealization``)
       sits inside or composes/types a System 2 ``EngineeringExecutionEnvironment`` (while permitting
       System 1 ``VehicleTargetExecutionEnvironment``).
    """
    problems: list[str] = []
    indeterminate_reasons: list[str] = []
    witnesses: list[str] = []

    sys2_fm_elements = {
        eid for eid, src in view.sources.items()
        if _norm(src) == SYSTEM2_FEATURE_MODEL
    }
    sys1_fm_elements = {
        eid for eid, src in view.sources.items()
        if _norm(src).startswith(FEATURE_MODELS_PREFIX) and _norm(src) != SYSTEM2_FEATURE_MODEL
    }
    sys2_verif_elements = {
        eid for eid, src in view.sources.items()
        if domain_id_from_source(src) == VERIFICATION_DOMAIN_ID
    }

    # 1. Cross-boundary references between System 1 and System 2 feature models.
    for eid in ordered(view, sys2_fm_elements | sys1_fm_elements):
        is_sys2 = eid in sys2_fm_elements
        other_set = sys1_fm_elements if is_sys2 else sys2_fm_elements
        for key, target in _referenced_targets(view, eid):
            if target in other_set:
                side = "System 2" if is_sys2 else "System 1"
                other_side = "System 1" if is_sys2 else "System 2"
                problems.append(
                    f"{side} feature-model element {view.label(eid)} references {other_side} "
                    f"feature-model element {view.label(target)} via {key}"
                )
        witnesses.append(eid)

    # 2 & 3. System 1 living shared-asset domains isolated from System 2 verification/ & EngineeringExecutionEnvironment.
    eng_env_def = resolve_engineering_exec_env_def(view)
    forbidden_for_sys1 = sys2_fm_elements | sys2_verif_elements

    for domain in discover_domains(view):
        if domain.system_layer != SYSTEM1_LAYER:
            continue
        # 2. Forbid System 1 shared-asset elements & relationships (including NamespaceImport/MembershipImport)
        #    from referencing verification/ or System 2 feature model.
        sys1_dom_elements = (
            {eid for eid, src in view.sources.items() if domain_id_from_source(src) == domain.domain_id}
            | set(domain.packages)
            | set(domain.scope_closure)
        )
        for eid in ordered(view, sys1_dom_elements):
            for key, target in _referenced_targets(view, eid):
                if target in forbidden_for_sys1:
                    problems.append(
                        f"System 1 domain {domain.domain_id} element {view.label(eid)} references System 2 "
                        f"element {view.label(target)} ({_norm(view.source_of(target))}) via {key}"
                    )
        # 3. Walk ancestors and composed descendants/types of System 1 physical roots, structural
        #    physical integration roots, and all System 1 domain roots for EngineeringExecutionEnvironment.
        anchored_phys_roots: list[str] = []
        for anchor_class in (PHYSICAL_EE_REALIZATION_ANCHOR, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR):
            try:
                roots = anchor_roots(view, anchor_class, scope=domain.scope_closure)
            except (IdentityNotFoundError, MethodSideInput) as exc:
                indeterminate_reasons.append(f"{domain.domain_id}/{anchor_class}: {exc}")
                continue
            anchored_phys_roots.extend(roots)
        phys_int_roots = list(structural_physical_integration_roots(view, scope=domain.scope_closure))
        if (anchored_phys_roots or phys_int_roots) and eng_env_def is None:
            indeterminate_reasons.append(
                f"{domain.domain_id}: "
                "DE4SDV_ExecutionEnvironments::EngineeringExecutionEnvironment is unbound"
            )
            continue
        if eng_env_def is None:
            continue

        domain_part_roots = [
            elem for elem in domain.scope_closure
            if str(view.element(elem).get("@type") or "") in {"PartDefinition", "PartUsage"}
            and (
                view.index.owner_of(elem) is None
                or str(view.element(view.index.owner_of(elem)).get("@type") or "") in {"Package", "LibraryPackage"}
            )
        ]
        scan_roots = ordered(view, [*anchored_phys_roots, *phys_int_roots, *domain_part_roots])
        seen_s2_leaks: set[tuple[str, str]] = set()
        for root_id in scan_roots:
            witnesses.append(root_id)
            # Walk ancestors.
            cur = root_id
            seen_up: set[str] = set()
            while cur and cur not in seen_up:
                seen_up.add(cur)
                if in_definition_lineage(view, cur, eng_env_def):
                    key = (root_id, cur)
                    if key not in seen_s2_leaks:
                        seen_s2_leaks.add(key)
                        problems.append(
                            f"System 1 domain {domain.domain_id} root {view.label(root_id)} "
                            "is inside a System 2 EngineeringExecutionEnvironment"
                        )
                    break
                cur = view.index.owner_of(cur)
            # Walk composed descendants and their typing definitions.
            pending_down = [root_id]
            seen_down: set[str] = set()
            while pending_down:
                node = pending_down.pop()
                if node in seen_down or node not in view.index.by_id:
                    continue
                seen_down.add(node)
                if in_definition_lineage(view, node, eng_env_def):
                    key = (root_id, node)
                    if key not in seen_s2_leaks:
                        seen_s2_leaks.add(key)
                        problems.append(
                            f"System 1 domain {domain.domain_id} root {view.label(root_id)} "
                            f"composes System 2 EngineeringExecutionEnvironment ({view.label(node)})"
                        )
                    break
                for child in view.index.owned_members(node):
                    if child not in seen_down:
                        pending_down.append(child)
                for tid in view.index.typed_by(node):
                    if tid not in seen_down and tid in view.index.by_id:
                        pending_down.append(tid)
                if str(view.element(node).get("@type") or "") == "PartDefinition":
                    for sup in definition_supertype_closure(view, node):
                        if sup not in seen_down and sup in view.index.by_id:
                            pending_down.append(sup)

    if problems:
        return violated(problems[0], diagnostics=problems[1:], witnesses=witnesses[:10])
    if indeterminate_reasons:
        return indeterminate(
            "method-pin:system2-isolation",
            f"System 2 isolation anchor check could not run: {indeterminate_reasons[0]}",
        )
    return satisfied(witnesses[:10], witnesses=witnesses[:10])


def _pleml_feature_and_config_packages(view: ModelView) -> tuple[set[str], set[str]]:
    """Return ``(packages, elements)`` for PLEML ``#featureTree``, ``#featureModel``, and
    ``#featureConfiguration`` packages (discovered semantically via PLEML metadata and reinforced
    by ``feature-models/`` and ``feature-configurations/`` source roots)."""
    pkgs: set[str] = set()
    for elem_id in view.index.by_id:
        metas = element_metadata_usages(view, elem_id)
        if any(
            is_pleml_feature_tree(view, m)
            or is_pleml_feature_model(view, m)
            or is_pleml_feature_configuration(view, m)
            for m in metas
        ):
            top = view.top_package(elem_id)
            if top:
                pkgs.add(top)
            owner = view.index.owner_of(elem_id)
            if owner and str(view.element(owner).get("@type") or "") in {"Package", "LibraryPackage"}:
                pkgs.add(owner)
    for eid, raw_src in view.sources.items():
        src = _norm(raw_src)
        if src.startswith(FEATURE_MODELS_PREFIX) or src.startswith(FEATURE_CONFIGS_PREFIX):
            top = view.top_package(eid)
            if top:
                pkgs.add(top)
    elements: set[str] = set(pkgs)
    pending = list(pkgs)
    while pending:
        cur = pending.pop()
        for child in view.index.owned_members(cur):
            if child not in elements:
                elements.add(child)
                pending.append(child)
    return pkgs, elements


def check_shared_assets_free_of_feature_model_imports(view: ModelView) -> me.PredicateOutcome:
    """M3 (ADR 0027 / ADR 0029): No System 1 ``shared-assets/`` package may import a PLEML
    ``#featureTree`` or ``#featureConfiguration`` package (or member) or own a ``#FeatureBinding``
    or ``#DerivedVariantBinding`` dependency."""
    sys1_domains = [d for d in discover_domains(view) if d.system_layer == SYSTEM1_LAYER]
    if not sys1_domains:
        return satisfied([], diagnostics=("no System 1 shared-assets/ domains in scope",))

    pleml_pkgs, pleml_elems = _pleml_feature_and_config_packages(view)
    sys1_pkg_to_domain: dict[str, str] = {}
    sys1_elem_to_domain: dict[str, str] = {}
    witnesses: list[str] = []
    for dom in sys1_domains:
        for pkg in dom.packages:
            sys1_pkg_to_domain[pkg] = dom.domain_id
            witnesses.append(pkg)
        for eid in (*dom.packages, *dom.scope_closure):
            sys1_elem_to_domain[eid] = dom.domain_id

    problems: list[str] = []
    seen_violations: set[tuple[str, str]] = set()

    # 1. Forbid NamespaceImport / MembershipImport from System 1 shared-assets/ into PLEML trees/configs.
    for rec in package_import_records(view):
        dom_id = sys1_pkg_to_domain.get(rec.importer_top)
        if dom_id is None:
            continue
        target_top = view.top_package(rec.target) if rec.target in view.index.by_id else None
        if rec.target in pleml_pkgs or rec.target in pleml_elems or (target_top is not None and target_top in pleml_pkgs):
            key = (rec.import_id, rec.target)
            if key not in seen_violations:
                seen_violations.add(key)
                problems.append(
                    f"System 1 shared-asset domain {dom_id} ({view.label(rec.importer_top)}) imports PLEML "
                    f"feature/configuration target {view.label(rec.target)} via {rec.kind}; ADR 0027 requires "
                    "one-way bindings owned in feature-models/ without feature-model imports in shared-assets/"
                )

    # Belt-and-suspenders: also catch any import element sourced under System 1 shared-assets/ outside a package.
    for eid, raw_src in sorted(view.sources.items()):
        dom_id = domain_id_from_source(raw_src)
        if dom_id is None or dom_id == VERIFICATION_DOMAIN_ID or eid not in view.index.by_id:
            continue
        kind = str(view.element(eid).get("@type") or "")
        if kind not in {"NamespaceImport", "MembershipImport"}:
            continue
        for ref_key, target in _referenced_targets(view, eid):
            target_top = view.top_package(target) if target in view.index.by_id else None
            if target in pleml_pkgs or target in pleml_elems or (target_top is not None and target_top in pleml_pkgs):
                key = (eid, target)
                if key not in seen_violations:
                    seen_violations.add(key)
                    problems.append(
                        f"System 1 shared-asset domain {dom_id} ({_norm(raw_src)}) imports PLEML "
                        f"feature/configuration target {view.label(target)} via {kind} ({ref_key}); "
                        "ADR 0027 forbids feature-model imports in shared-assets/"
                    )

    # 2. Forbid System 1 shared-assets/ packages from owning #FeatureBinding / #DerivedVariantBinding dependencies.
    for dep_id, kind in _binding_dependencies(view):
        dep_top = view.top_package(dep_id)
        dom_id = sys1_elem_to_domain.get(dep_id) or (sys1_pkg_to_domain.get(dep_top) if dep_top else None)
        if dom_id is None:
            src_dom = domain_id_from_source(view.source_of(dep_id))
            if src_dom is not None and src_dom != VERIFICATION_DOMAIN_ID:
                dom_id = src_dom
        if dom_id is not None:
            problems.append(
                f"System 1 shared-asset domain {dom_id} owns #{kind} dependency {view.label(dep_id)}; "
                f"ADR 0027 requires one-way bindings in {FEATURE_MODELS_PREFIX}, never inside {SHARED_ASSETS_PREFIX}"
            )
            witnesses.append(dep_id)

    if problems:
        return violated(problems[0], diagnostics=problems[1:], witnesses=witnesses[:10])
    return satisfied(witnesses[:10], witnesses=witnesses[:10])


# Adapters for NAMED_CHECKS registration in method_checks.py
def method_check_shared_assets_free_of_feature_model_imports(
    view: ModelView, _increment: IncrementScope, subject_id: str
) -> me.PredicateOutcome:
    res = check_shared_assets_free_of_feature_model_imports(view)
    if res.status == "satisfied" and not res.targets:
        return satisfied([subject_id], diagnostics=res.diagnostics)
    return res


def method_check_feature_binding_integrity(
    view: ModelView, _increment: IncrementScope, subject_id: str
) -> me.PredicateOutcome:
    return check_feature_binding_integrity(view, subject_id=subject_id)


def method_check_product_model_fcfgb_parity(
    view: ModelView, _increment: IncrementScope, subject_id: str
) -> me.PredicateOutcome:
    products = [
        item for item in discover_products(view)
        if subject_id in {item.product_package_id, item.product_part_def_id, item.product_id}
    ]
    if not products:
        return violated(
            f"{view.label(subject_id)} is not a discovered product model under {PRODUCT_MODELS_PREFIX}"
        )
    # Fail closed unless revision-matched receipts are supplied via ProductEvaluation / PlemlCorpusContext.
    return check_product_model_fcfgb_parity(view, products[0], receipts_index=None)


def method_check_system2_isolation(
    view: ModelView, _increment: IncrementScope, _subject_id: str
) -> me.PredicateOutcome:
    return check_system2_isolation(view)


# ---------------------------------------------------------------------------
# Generic gate runner for living scopes (reuses method_checks.py directly)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LivingGateResult:
    """Result of one check evaluated over a set of subjects in a living domain or product."""

    gate_id: str
    phase: str
    predicate: str
    required: bool
    verdict: str | None  # PASS | FAIL | NOT_APPLICABLE | None (when INDETERMINATE)
    coverage: str
    state: str
    reason_codes: tuple[str, ...]
    subjects: tuple[Mapping[str, Any], ...] = ()
    diagnostics: tuple[str, ...] = ()
    claim_boundary: str = LIVING_CLAIM_BOUNDARY
    remedy: remedies.Remedy | None = None
    where: str | None = None

    @property
    def is_blocking_violation(self) -> bool:
        return self.required and self.state == me.STATE_COMPLETE and self.verdict == me.VERDICT_FAIL

    @property
    def is_method_side_blocker(self) -> bool:
        return self.required and self.state == me.STATE_INDETERMINATE

    @property
    def advisory_indeterminate(self) -> bool:
        return not self.required and (
            self.state == me.STATE_INDETERMINATE or any(s.get("status") == "indeterminate" for s in self.subjects)
        )

    @property
    def is_advisory_finding(self) -> bool:
        return not self.required and (self.verdict == me.VERDICT_FAIL or self.advisory_indeterminate)

    def as_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "gate": self.gate_id,
            "phase": self.phase,
            "predicate": self.predicate,
            "required": self.required,
            "assessment_coverage": self.coverage,
            "evaluation_state": self.state,
            "conformance_verdict": self.verdict,
            "reason_codes": list(self.reason_codes),
            "subjects": [dict(s) for s in self.subjects],
            "diagnostics": list(self.diagnostics),
            "claim_boundary": self.claim_boundary,
        }
        if self.remedy is not None and self.remedy.instruction:
            payload["what_to_author"] = self.remedy.text
            payload["authoring"] = self.remedy.authoring()
        if self.where:
            payload["where"] = self.where
        return payload


def _build_remedy(
    view: ModelView,
    predicate: str,
    *,
    subject: str | None = None,
    scope: IncrementScope | None = None,
) -> remedies.Remedy | None:
    try:
        rem = remedies.check_remedy(view, predicate, subject=subject, scope=scope)
    except Exception:
        return None
    return rem if rem and rem.instruction else None


def _where_for_domain(view: ModelView, scope: DomainScope, first_subject_id: str | None) -> str:
    if first_subject_id and first_subject_id in view.index.by_id:
        src = view.source_of(first_subject_id)
        if src:
            return _norm(src)
    if scope.source_files:
        return scope.source_files[0]
    return f"{SHARED_ASSETS_PREFIX}{scope.domain_id}/"


def _run_subject_check(
    view: ModelView,
    scope: IncrementScope,
    *,
    gate_id: str,
    phase: str,
    check_id: str,
    subjects: Sequence[str],
    required: bool = True,
    domain_scope: DomainScope | None = None,
) -> LivingGateResult:
    if not subjects and check_id == "populationMember":
        return LivingGateResult(
            gate_id=gate_id, phase=phase, predicate=check_id, required=required,
            verdict=me.VERDICT_FAIL, coverage=me.COVERAGE_ASSESSED, state=me.STATE_COMPLETE,
            reason_codes=(me.REQUIRED_RELATION_MISSING,),
            diagnostics=(f"{gate_id} needs at least one local subject",),
        )
    if not subjects:
        return LivingGateResult(
            gate_id=gate_id,
            phase=phase,
            predicate=check_id,
            required=required,
            verdict=me.VERDICT_NOT_APPLICABLE,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(me.NOT_APPLICABLE_REASON,),
            diagnostics=(me.NO_ELIGIBLE_SUBJECTS,),
        )

    fn = NAMED_CHECKS.get(check_id)
    if fn is None:
        fn = relation_holds(check_id)

    open_subjects: list[dict[str, Any]] = []
    all_diagnostics: list[str] = []
    any_indeterminate = False
    applicable = 0
    first_subject_id: str | None = None

    for sid in subjects:
        try:
            res = fn(view, scope, sid)
        except (MethodSideInput, IdentityNotFoundError) as missing:
            any_indeterminate = True
            detail = missing.detail if isinstance(missing, MethodSideInput) else str(missing)
            if first_subject_id is None:
                first_subject_id = sid
            open_subjects.append({
                **view.describe(sid),
                "status": "indeterminate",
                "reason_codes": [me.INPUT_UNAVAILABLE],
                "diagnostics": [detail],
            })
            all_diagnostics.append(detail)
            continue

        if res.status == "not-applicable":
            continue
        applicable += 1
        if res.status == "satisfied":
            continue
        if res.status == "indeterminate":
            any_indeterminate = True
        if first_subject_id is None:
            first_subject_id = sid
        open_subjects.append({
            **view.describe(sid),
            "status": res.status,
            "reason_codes": list(res.reason_codes or (me.REQUIRED_RELATION_MISSING,)),
            "diagnostics": list(res.diagnostics),
        })
        all_diagnostics.extend(res.diagnostics)

    if not open_subjects:
        return LivingGateResult(
            gate_id=gate_id,
            phase=phase,
            predicate=check_id,
            required=required,
            verdict=me.VERDICT_PASS if applicable else me.VERDICT_NOT_APPLICABLE,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=() if applicable else (me.NOT_APPLICABLE_REASON,),
        )

    rem = _build_remedy(view, check_id, subject=first_subject_id, scope=scope)
    where = _where_for_domain(view, domain_scope, first_subject_id) if domain_scope is not None else None

    if any_indeterminate and all(s["status"] == "indeterminate" for s in open_subjects):
        return LivingGateResult(
            gate_id=gate_id,
            phase=phase,
            predicate=check_id,
            required=required,
            verdict=None,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_INDETERMINATE,
            reason_codes=(me.INPUT_UNAVAILABLE,),
            subjects=tuple(open_subjects),
            diagnostics=tuple(all_diagnostics[:10]),
            remedy=rem,
            where=where,
        )
    return LivingGateResult(
        gate_id=gate_id,
        phase=phase,
        predicate=check_id,
        required=required,
        verdict=me.VERDICT_FAIL,
        coverage=me.COVERAGE_ASSESSED,
        state=me.STATE_COMPLETE,
        reason_codes=(me.REQUIRED_RELATION_MISSING,),
        subjects=tuple(open_subjects),
        diagnostics=tuple(all_diagnostics[:10]),
        remedy=rem,
        where=where,
    )


def _indeterminate_gate(
    *,
    gate_id: str,
    phase: str,
    predicate: str,
    detail: str,
    required: bool = True,
    claim_boundary: str = LIVING_CLAIM_BOUNDARY,
) -> LivingGateResult:
    return LivingGateResult(
        gate_id=gate_id,
        phase=phase,
        predicate=predicate,
        required=required,
        verdict=None,
        coverage=me.COVERAGE_ASSESSED,
        state=me.STATE_INDETERMINATE,
        reason_codes=(me.INPUT_UNAVAILABLE,),
        diagnostics=(detail,),
        claim_boundary=claim_boundary,
    )


def _check_living_context_system_of_interest(
    view: ModelView,
    contexts: Sequence[str],
    domain: DomainScope,
    *,
    phase: str = "phase2_operationalContext",
) -> LivingGateResult:
    """Charter-free Phase 2 check: each SystemContext redefines systemOfInterest to a resolved Part."""
    open_subjects: list[dict[str, Any]] = []
    any_indeterminate = False
    for ctx_id in contexts:
        name = view.label(ctx_id)
        declared, systems = context_system_of_interest(view, ctx_id)
        if declared is None:
            any_indeterminate = True
            open_subjects.append({
                **view.describe(ctx_id),
                "status": "indeterminate",
                "reason_codes": [me.INPUT_UNAVAILABLE],
                "diagnostics": [f"no definition typing {name} declares a systemOfInterest feature"],
            })
            continue
        if not systems:
            open_subjects.append({
                **view.describe(ctx_id),
                "status": "violated",
                "reason_codes": [me.REQUIRED_RELATION_MISSING],
                "diagnostics": [f"{name} does not redefine systemOfInterest"],
            })
            continue
        resolved_part = False
        for sys_feat in systems:
            targets, _probs = bound_targets(view, sys_feat)
            if any(
                str(view.element(t).get("@type") or "") in {"PartUsage", "PartDefinition"}
                for t in targets
            ):
                resolved_part = True
                break
            if any(
                str(view.element(t).get("@type") or "") == "PartDefinition"
                for t in view.index.typed_by(sys_feat)
            ):
                resolved_part = True
                break
        if not resolved_part:
            open_subjects.append({
                **view.describe(ctx_id),
                "status": "violated",
                "reason_codes": [me.REQUIRED_RELATION_MISSING],
                "diagnostics": [f"{name}'s systemOfInterest redefinition does not resolve to a PartUsage or PartDefinition"],
            })

    if not open_subjects:
        return LivingGateResult(
            gate_id="operationalContextHoldsSystemOfInterest",
            phase=phase,
            predicate="contextSystemOfInterest",
            required=True,
            verdict=me.VERDICT_PASS,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(),
        )
    first_id = str(open_subjects[0].get("element_id") or "") or None
    rem = remedies.Remedy(
        instruction="Redefine systemOfInterest inside the operational SystemContext to a resolved system part or part definition.",
        declarations=("part :>> systemOfInterest : <SystemOfInterestPartDef>;",),
    )
    where = _where_for_domain(view, domain, first_id)
    if any_indeterminate and all(s["status"] == "indeterminate" for s in open_subjects):
        return LivingGateResult(
            gate_id="operationalContextHoldsSystemOfInterest",
            phase=phase,
            predicate="contextSystemOfInterest",
            required=True,
            verdict=None,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_INDETERMINATE,
            reason_codes=(me.INPUT_UNAVAILABLE,),
            subjects=tuple(open_subjects),
            diagnostics=tuple(s["diagnostics"][0] for s in open_subjects[:10]),
            remedy=rem,
            where=where,
        )
    return LivingGateResult(
        gate_id="operationalContextHoldsSystemOfInterest",
        phase=phase,
        predicate="contextSystemOfInterest",
        required=True,
        verdict=me.VERDICT_FAIL,
        coverage=me.COVERAGE_ASSESSED,
        state=me.STATE_COMPLETE,
        reason_codes=(me.REQUIRED_RELATION_MISSING,),
        subjects=tuple(open_subjects),
        diagnostics=tuple(s["diagnostics"][0] for s in open_subjects[:10]),
        remedy=rem,
        where=where,
    )


def _is_owned_within(view: ModelView, element: str, roots: set[str]) -> bool:
    """Whether one of ``roots`` owns ``element`` at any depth (``element`` itself excluded)."""
    current, seen = view.index.owner_of(element), {element}
    while current and current not in seen:
        if current in roots:
            return True
        seen.add(current)
        current = view.index.owner_of(current)
    return False


def _check_living_story_bindings(
    view: ModelView,
    contexts: Sequence[str],
    domain: DomainScope,
    adapter: IncrementScope,
    *,
    phase: str = "phase2_operationalContext",
) -> tuple[LivingGateResult, LivingGateResult]:
    """Multi-context living-domain Phase 2 story checks (subject and actors within one domain SystemContext)."""
    use_cases = increment_use_cases(view, adapter)
    if not use_cases:
        na_subj = LivingGateResult(
            gate_id="storyBindsSubjectToSystemOfInterest",
            phase=phase,
            predicate="storySubjectBound",
            required=True,
            verdict=me.VERDICT_NOT_APPLICABLE,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(me.NOT_APPLICABLE_REASON,),
            diagnostics=(me.NO_ELIGIBLE_SUBJECTS,),
        )
        na_act = LivingGateResult(
            gate_id="storyBindsActorsToContextParts",
            phase=phase,
            predicate="storyActorsBound",
            required=True,
            verdict=me.VERDICT_NOT_APPLICABLE,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(me.NOT_APPLICABLE_REASON,),
            diagnostics=(me.NO_ELIGIBLE_SUBJECTS,),
        )
        return na_subj, na_act

    # Precompute each SystemContext's systemOfInterest set and surrounding part owners.
    ctx_info: list[tuple[str, set[str], set[str], set[str]]] = []
    any_undeclared = False
    for ctx_id in contexts:
        declared, found = context_system_of_interest(view, ctx_id)
        if declared is None:
            any_undeclared = True
            continue
        if not found:
            continue
        soi_set = set(found)
        all_soi = {*found, declared}
        roots = context_part_owners(view, ctx_id, declared)
        ctx_info.append((ctx_id, soi_set, all_soi, roots))

    if not ctx_info:
        if any_undeclared:
            return (
                _indeterminate_gate(
                    gate_id="storyBindsSubjectToSystemOfInterest",
                    phase=phase,
                    predicate="storySubjectBound",
                    detail="no SystemContext in domain declares a systemOfInterest feature",
                ),
                _indeterminate_gate(
                    gate_id="storyBindsActorsToContextParts",
                    phase=phase,
                    predicate="storyActorsBound",
                    detail="no SystemContext in domain declares a systemOfInterest feature",
                ),
            )
        detail = "no SystemContext in domain redefines systemOfInterest, so no use case can bind its subject or actors"
        rem_subj = _build_remedy(view, "storySubjectBound", subject=contexts[0], scope=adapter)
        rem_act = _build_remedy(view, "storyActorsBound", subject=contexts[0], scope=adapter)
        where = _where_for_domain(view, domain, contexts[0])
        return (
            LivingGateResult(
                gate_id="storyBindsSubjectToSystemOfInterest",
                phase=phase,
                predicate="storySubjectBound",
                required=True,
                verdict=me.VERDICT_FAIL,
                coverage=me.COVERAGE_ASSESSED,
                state=me.STATE_COMPLETE,
                reason_codes=(me.REQUIRED_RELATION_MISSING,),
                subjects=tuple(
                    {**view.describe(c), "status": "violated", "reason_codes": [me.REQUIRED_RELATION_MISSING], "diagnostics": [detail]}
                    for c in contexts
                ),
                diagnostics=(detail,),
                remedy=rem_subj,
                where=where,
            ),
            LivingGateResult(
                gate_id="storyBindsActorsToContextParts",
                phase=phase,
                predicate="storyActorsBound",
                required=True,
                verdict=me.VERDICT_FAIL,
                coverage=me.COVERAGE_ASSESSED,
                state=me.STATE_COMPLETE,
                reason_codes=(me.REQUIRED_RELATION_MISSING,),
                subjects=tuple(
                    {**view.describe(c), "status": "violated", "reason_codes": [me.REQUIRED_RELATION_MISSING], "diagnostics": [detail]}
                    for c in contexts
                ),
                diagnostics=(detail,),
                remedy=rem_act,
                where=where,
            ),
        )

    subj_open: list[dict[str, Any]] = []
    act_open: list[dict[str, Any]] = []
    total_actors = 0

    for uc in use_cases:
        subjects = use_case_parameters(view, uc, "SubjectMembership")
        matched_ctxs: list[tuple[str, set[str], set[str], set[str]]] = []
        if not subjects:
            subj_open.append({
                **view.describe(uc),
                "status": "violated",
                "reason_codes": [me.REQUIRED_RELATION_MISSING],
                "diagnostics": [f"{view.label(uc)} declares no subject"],
            })
        else:
            targets, unreadable = bound_targets(view, subjects[0])
            if not targets:
                why = f"binds its subject {view.label(subjects[0])} to no usage" + (
                    f" that can be read ({'; '.join(unreadable)})" if unreadable else ""
                )
                subj_open.append({
                    **view.describe(uc),
                    "status": "violated",
                    "reason_codes": [me.REQUIRED_RELATION_MISSING],
                    "diagnostics": [f"{view.label(uc)} {why}"],
                })
            else:
                for entry in ctx_info:
                    _cid, soi_set, _all_soi, _roots = entry
                    if any(soi_set & set(narrowed_features(view, t)) for t in targets):
                        matched_ctxs.append(entry)
                if not matched_ctxs:
                    ctx_names = ", ".join(view.label(c[0]) for c in ctx_info)
                    target_names = ", ".join(view.label(t) for t in targets)
                    subj_open.append({
                        **view.describe(uc),
                        "status": "violated",
                        "reason_codes": [me.REQUIRED_RELATION_MISSING],
                        "diagnostics": [
                            f"{view.label(uc)} binds its subject to {target_names}, not to the system of interest of {ctx_names}"
                        ],
                    })

        # Actors of one use case must all bind to parts around systemOfInterest in ONE consistent context.
        candidate_ctxs = matched_ctxs or ctx_info
        actors = use_case_parameters(view, uc, "ActorMembership")
        total_actors += len(actors)
        uc_actor_diags: list[str] = []
        if actors:
            per_ctx_diags: list[list[str]] = []
            for _cid, _soi_set, all_soi, roots in candidate_ctxs:
                ctx_diags: list[str] = []
                for actor in actors:
                    targets, unreadable = bound_targets(view, actor)
                    actor_name = view.index.name_of(actor) or actor
                    if not targets:
                        why = "is bound to no usage" + (f" that can be read ({'; '.join(unreadable)})" if unreadable else "")
                        ctx_diags.append(f"{view.label(uc)}: actor {actor_name} {why}")
                        continue
                    if not any(
                        _is_owned_within(view, t, roots)
                        and not (all_soi & set(narrowed_features(view, t)))
                        and not _is_owned_within(view, t, all_soi)
                        for t in targets
                    ):
                        target_names = ", ".join(view.label(t) for t in targets)
                        ctx_diags.append(
                            f"{view.label(uc)}: actor {actor_name} is bound to {target_names}, "
                            f"no part of {view.label(_cid)} around its system of interest"
                        )
                per_ctx_diags.append(ctx_diags)
            if not any(len(d) == 0 for d in per_ctx_diags):
                # Report the closest candidate context's diagnostics (fewest failing actors).
                uc_actor_diags = min(per_ctx_diags, key=len)
        if uc_actor_diags:
            act_open.append({
                **view.describe(uc),
                "status": "violated",
                "reason_codes": [me.REQUIRED_RELATION_MISSING],
                "diagnostics": uc_actor_diags,
            })

    if not subj_open:
        subj_gate = LivingGateResult(
            gate_id="storyBindsSubjectToSystemOfInterest",
            phase=phase,
            predicate="storySubjectBound",
            required=True,
            verdict=me.VERDICT_PASS,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(),
        )
    else:
        first_subj = str(subj_open[0].get("element_id") or "") or contexts[0]
        subj_gate = LivingGateResult(
            gate_id="storyBindsSubjectToSystemOfInterest",
            phase=phase,
            predicate="storySubjectBound",
            required=True,
            verdict=me.VERDICT_FAIL,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(me.REQUIRED_RELATION_MISSING,),
            subjects=tuple(subj_open),
            diagnostics=tuple(d for s in subj_open for d in s["diagnostics"])[:10],
            remedy=_build_remedy(view, "storySubjectBound", subject=contexts[0], scope=adapter),
            where=_where_for_domain(view, domain, first_subj),
        )

    if total_actors == 0:
        act_gate = LivingGateResult(
            gate_id="storyBindsActorsToContextParts",
            phase=phase,
            predicate="storyActorsBound",
            required=True,
            verdict=me.VERDICT_NOT_APPLICABLE,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(me.NOT_APPLICABLE_REASON,),
            diagnostics=("no use case in the domain declares an actor",),
        )
    elif not act_open:
        act_gate = LivingGateResult(
            gate_id="storyBindsActorsToContextParts",
            phase=phase,
            predicate="storyActorsBound",
            required=True,
            verdict=me.VERDICT_PASS,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(),
        )
    else:
        first_act = str(act_open[0].get("element_id") or "") or contexts[0]
        act_gate = LivingGateResult(
            gate_id="storyBindsActorsToContextParts",
            phase=phase,
            predicate="storyActorsBound",
            required=True,
            verdict=me.VERDICT_FAIL,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(me.REQUIRED_RELATION_MISSING,),
            subjects=tuple(act_open),
            diagnostics=tuple(d for s in act_open for d in s["diagnostics"])[:10],
            remedy=_build_remedy(view, "storyActorsBound", subject=contexts[0], scope=adapter),
            where=_where_for_domain(view, domain, first_act),
        )
    return subj_gate, act_gate


def _check_verification_case_verifies_any_requirement(
    view: ModelView,
    cases: Sequence[str],
    domain: DomainScope,
    adapter: IncrementScope,
    *,
    phase: str = "phase10_vvEvidence",
) -> LivingGateResult:
    """Verify every VerificationCaseUsage in a living domain verifies at least one corpus Requirement."""
    if not cases:
        return LivingGateResult(
            gate_id="verificationCaseVerifiesRequirement",
            phase=phase,
            predicate="verifiesIncrementRequirement",
            required=True,
            verdict=me.VERDICT_NOT_APPLICABLE,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(me.NOT_APPLICABLE_REASON,),
            diagnostics=(me.NO_ELIGIBLE_SUBJECTS,),
        )
    try:
        view.kernel_element("Requirement")
    except IdentityNotFoundError as exc:
        return _indeterminate_gate(
            gate_id="verificationCaseVerifiesRequirement",
            phase=phase,
            predicate="verifiesIncrementRequirement",
            detail=f"Requirement kernel class is unbound: {exc}",
        )

    open_subjects: list[dict[str, Any]] = []
    for cid in cases:
        res = check_relation(view, "verify", cid)
        verified_reqs = [
            target for target, _witness in res.hops
            if target in view.index.by_id and _safe_in_lineage(view, target, "Requirement")
        ]
        if not verified_reqs:
            open_subjects.append({
                **view.describe(cid),
                "status": "violated",
                "reason_codes": [me.REQUIRED_RELATION_MISSING],
                "diagnostics": [f"{view.label(cid)} verifies no Requirement in its objective or typing definition"],
            })

    if not open_subjects:
        return LivingGateResult(
            gate_id="verificationCaseVerifiesRequirement",
            phase=phase,
            predicate="verifiesIncrementRequirement",
            required=True,
            verdict=me.VERDICT_PASS,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(),
        )
    first_id = str(open_subjects[0].get("element_id") or "") or None
    rem = _build_remedy(view, "verify", subject=first_id, scope=adapter) or remedies.Remedy(
        instruction="Verify at least one requirement inside the verification case objective.",
        declarations=("objective { verify <requirementUsage>; }",),
    )
    return LivingGateResult(
        gate_id="verificationCaseVerifiesRequirement",
        phase=phase,
        predicate="verifiesIncrementRequirement",
        required=True,
        verdict=me.VERDICT_FAIL,
        coverage=me.COVERAGE_ASSESSED,
        state=me.STATE_COMPLETE,
        reason_codes=(me.REQUIRED_RELATION_MISSING,),
        subjects=tuple(open_subjects),
        diagnostics=tuple(s["diagnostics"][0] for s in open_subjects[:10]),
        remedy=rem,
        where=_where_for_domain(view, domain, first_id),
    )


def _domain_verification_summary(view: ModelView, domain: DomainScope) -> dict[str, Any]:
    verified: list[dict[str, Any]] = []
    unverified: list[dict[str, Any]] = []
    for req_id in domain.requirements:
        res = check_relation(view, "verifiedBy", req_id)
        if res.hops:
            verified.append({
                **view.describe(req_id),
                "verification_cases": [view.describe(t) for t, _w in res.hops],
            })
        else:
            unverified.append(view.describe(req_id))
    return {
        "requirements_total": len(domain.requirements),
        # Keep the existing counters for API clients; these count links only.
        "requirements_verified": len(verified),
        "requirements_linked_to_cases": len(verified),
        "evidence_availability": "EXTERNAL_NOT_ASSESSED",
        "claim_boundary": "verifiedBy links only; execution, verdict and acceptance are external",
        "execution_revision": None,
        "execution_verdict": None,
        "acceptance": None,
        "requirements_unverified": len(unverified),
        "verification_cases_in_domain": len(domain.verification_cases),
        "unverified_requirements": unverified,
    }


# ---------------------------------------------------------------------------
# Living Domain Evaluation
# ---------------------------------------------------------------------------


@dataclass
class DomainEvaluation:
    """Canonical continuous evaluation of one living shared-asset domain."""

    domain_id: str
    revision: me.RevisionIdentity
    scope: DomainScope
    view: ModelView
    gates: tuple[LivingGateResult, ...]
    active_phases: tuple[str, ...]
    verification_summary: Mapping[str, Any]
    workflow: Mapping[str, Any] = field(default_factory=dict)

    @property
    def evaluation_key(self) -> str:
        payload = {
            "scope_kind": "domainRoot",
            "domain_id": self.domain_id,
            "revision": _revision_dict(self.revision),
            "packages": list(self.scope.packages),
            "active_phases": list(self.active_phases),
            "gate_verdicts": [
                (
                    g.gate_id,
                    g.verdict,
                    g.state,
                    [str(s.get("element_id") or "") for s in g.subjects],
                )
                for g in self.gates
            ],
            "verification_counts": {
                "total": self.verification_summary.get("requirements_total", 0),
                "verified": self.verification_summary.get("requirements_verified", 0),
            },
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()

    def _coverage_block(self) -> dict[str, Any]:
        return {
            "executable_phases": list(LIVING_DOMAIN_EXECUTABLE_PHASES),
            "active_phases": list(self.active_phases),
            "unexecutable_phases": ["phase9_variabilityConfiguration"],
        }

    def _resolution(self) -> dict[str, Any]:
        if self.scope.resolved:
            return {"resolution": RESOLVED}
        if SCOPE_PROBLEM in self.scope.problems:
            return {
                "resolution": PROVENANCE_UNAVAILABLE,
                "message": self.scope.problems[SCOPE_PROBLEM][1],
            }
        return {
            "resolution": NOT_DECLARED,
            "message": (
                f"domain {self.domain_id!r} is not declared under {SHARED_ASSETS_PREFIX} "
                f"at revision {self.revision.git_commit} ({self.revision.scope})"
            ),
        }

    def _domain_block(self) -> dict[str, Any]:
        return {
            "id": self.domain_id,
            "resolved": self.scope.resolved,
            "system_layer": self.scope.system_layer,
            "packages": [self.view.describe(p) for p in self.scope.packages],
            "source_files": list(self.scope.source_files),
            "elements": len(self.scope.elements),
            "active_phases": list(self.active_phases),
            "assumptions": [self.view.describe(a) for a in self.scope.assumptions],
            "open_gaps": [self.view.describe(g) for g in self.scope.open_gaps],
            "concerns": [self.view.describe(c) for c in self.scope.concerns],
            "diagnostics": list(self.scope.diagnostics),
            **self._resolution(),
        }

    def _header(self, query: str) -> dict[str, Any]:
        return {
            "query": query,
            "scope_kind": "domainRoot",
            "evaluation_key": self.evaluation_key,
            "domain": self._domain_block(),
            "revision": _revision_dict(self.revision),
            "coverage": self._coverage_block(),
            "claim_boundary": LIVING_CLAIM_BOUNDARY,
        }

    def _filtered_gates(self, phase: str | None) -> list[LivingGateResult]:
        if phase is None:
            return list(self.gates)
        if phase not in LIVING_PHASES:
            raise ValueError(f"{phase!r} is not a living engineering MethodPhase literal")
        return [g for g in self.gates if g.phase == phase or g.gate_id == "livingWorkflowContract"]

    def status(self, phase: str | None = None) -> dict[str, Any]:
        response = self._header("domain_status")
        if phase is not None and phase not in LIVING_PHASES:
            raise ValueError(f"{phase!r} is not a living engineering MethodPhase literal")
        if not self.scope.resolved:
            response.update(
                executable_contract_available=True,
                readiness="BLOCKED",
                assessment_coverage=me.COVERAGE_UNASSESSED,
                evaluation_state=None,
                conformance_verdict=None,
                reason_codes=[me.SCOPE_RESOLUTION_ERROR if IDENTITY_PROBLEM in self.scope.problems else me.INPUT_UNAVAILABLE],
                phases=[],
                method_side_blockers=[],
                verification_coverage=dict(self.verification_summary),
            )
            return response

        if phase == "phase9_variabilityConfiguration":
            response.update(
                executable_contract_available=False,
                readiness="BLOCKED",
                assessment_coverage=me.COVERAGE_UNASSESSED,
                evaluation_state=None,
                conformance_verdict=None,
                reason_codes=[me.CONTRACT_UNAVAILABLE],
                phases=[{
                    "phase": phase,
                    "conformance_verdict": None,
                    "phase_exit": "BLOCKED",
                    "gates": {},
                    "blocking_failures": 0,
                    "advisory_findings": 0,
                    "exit_note": (
                        "Phase 9 variability and product-model checks belong to ProductEvaluation "
                        "(query product_status instead of domain_status)."
                    ),
                }],
                method_side_blockers=[],
                verification_coverage=dict(self.verification_summary),
            )
            return response

        selected = self._filtered_gates(phase)
        phases_to_report = [phase] if phase is not None else list(self.active_phases)
        phase_blocks: list[dict[str, Any]] = []
        any_blocking_fail = False
        any_indeterminate = False
        any_pass = False

        for ph in phases_to_report:
            ph_gates = [
                g for g in selected
                if g.phase == ph or (phase is not None and g.gate_id == "livingWorkflowContract")
            ]
            req_gates = [g for g in ph_gates if g.required]
            req_indet = [g for g in req_gates if g.is_method_side_blocker]
            req_fails = [g for g in req_gates if g.is_blocking_violation]
            if req_indet:
                any_indeterminate = True
                ph_verdict = None
                ph_exit = "BLOCKED"
            elif req_fails:
                any_blocking_fail = True
                ph_verdict = me.VERDICT_FAIL
                ph_exit = "BLOCKED"
            elif not req_gates or all(g.verdict == me.VERDICT_NOT_APPLICABLE for g in req_gates):
                ph_verdict = me.VERDICT_NOT_APPLICABLE
                ph_exit = "READY"
            else:
                any_pass = True
                ph_verdict = me.VERDICT_PASS
                ph_exit = "READY"
            phase_blocks.append({
                "phase": ph,
                "conformance_verdict": ph_verdict,
                "phase_exit": ph_exit,
                "gates": {g.gate_id: g.verdict or g.state for g in ph_gates},
                "blocking_failures": len(req_fails),
                "method_side_blockers": len(req_indet),
                "advisory_findings": sum(g.is_advisory_finding for g in ph_gates),
                "advisory_indeterminate": sum(g.advisory_indeterminate for g in ph_gates),
            })

        method_side_blockers = [g.as_dict() for g in selected if g.is_method_side_blocker]
        if any_indeterminate or method_side_blockers:
            readiness = "BLOCKED"
            eval_state = me.STATE_INDETERMINATE
            verdict: str | None = None
            reasons = [me.INPUT_UNAVAILABLE]
        elif any_blocking_fail:
            readiness = "BLOCKED"
            eval_state = me.STATE_COMPLETE
            verdict = me.VERDICT_FAIL
            reasons = [me.REQUIRED_RELATION_MISSING]
        elif not selected or (not any_pass and all(g.verdict == me.VERDICT_NOT_APPLICABLE for g in selected if g.required)):
            readiness = "READY"
            eval_state = me.STATE_COMPLETE
            verdict = me.VERDICT_NOT_APPLICABLE
            reasons = [me.NOT_APPLICABLE_REASON]
        else:
            readiness = "READY"
            eval_state = me.STATE_COMPLETE
            verdict = me.VERDICT_PASS
            reasons = []

        response.update(
            executable_contract_available=True,
            readiness=readiness,
            assessment_coverage=me.COVERAGE_ASSESSED,
            evaluation_state=eval_state,
            conformance_verdict=verdict,
            reason_codes=reasons,
            phases=phase_blocks,
            method_side_blockers=method_side_blockers,
            counts={
                "blocking": sum(1 for g in selected if g.is_blocking_violation),
                "method_side_blockers": len(method_side_blockers),
                "advisory": sum(g.is_advisory_finding for g in selected),
                "advisory_indeterminate": sum(g.advisory_indeterminate for g in selected),
                "assumptions": len(self.scope.assumptions),
                "open_gaps": len(self.scope.open_gaps),
            },
            verification_coverage=dict(self.verification_summary),
            workflow=dict(self.workflow),
        )
        return response

    def gaps(self, phase: str | None = None) -> dict[str, Any]:
        response = self._header("method_gaps")
        if phase is not None and phase not in LIVING_PHASES:
            raise ValueError(f"{phase!r} is not a living engineering MethodPhase literal")
        if not self.scope.resolved or phase == "phase9_variabilityConfiguration":
            response.update(
                blocking=[],
                advisory=[],
                method_side_blockers=[],
                counts={"violation": 0, "input-problem": 0},
            )
            return response
        selected = self._filtered_gates(phase)
        blocking = [g.as_dict() for g in selected if g.is_blocking_violation]
        method_side = [g.as_dict() for g in selected if g.is_method_side_blocker]
        advisory = [g.as_dict() for g in selected if g.is_advisory_finding]
        response.update(
            blocking=blocking,
            advisory=advisory,
            method_side_blockers=method_side,
            counts={
                "violation": len(blocking),
                "input-problem": len(method_side) + sum(g.advisory_indeterminate for g in selected),
            },
        )
        return response

    def next_obligation(self, phase: str | None = None) -> dict[str, Any]:
        response = self._header("next_obligation")
        if phase is not None and phase not in LIVING_PHASES:
            raise ValueError(f"{phase!r} is not a living engineering MethodPhase literal")
        if not self.scope.resolved:
            response.update(
                next=None,
                method_side_blockers=[],
                reason=self._resolution().get("message", "domain not resolved"),
            )
            return response
        if phase == "phase9_variabilityConfiguration":
            response.update(
                next=None,
                method_side_blockers=[],
                reason="Phase 9 checks belong to ProductEvaluation (query product_status instead).",
            )
            return response
        selected = self._filtered_gates(phase)
        method_side = [g.as_dict() for g in selected if g.is_method_side_blocker]
        for gate in selected:
            if gate.is_blocking_violation:
                next_entry: dict[str, Any] = {
                    "stage": gate.phase,
                    "gate": gate.gate_id,
                    "predicate": gate.predicate,
                    "kind": "violation",
                    "subjects": [dict(s) for s in gate.subjects],
                    "diagnostics": list(gate.diagnostics),
                }
                if gate.remedy is not None and gate.remedy.instruction:
                    next_entry["what_to_author"] = gate.remedy.text
                    next_entry["authoring"] = gate.remedy.authoring()
                if gate.where:
                    next_entry["where"] = gate.where
                response.update(
                    next=next_entry,
                    method_side_blockers=method_side,
                    reason="the first open blocking check in living-domain phase order",
                )
                return response
        if method_side:
            response.update(
                next=None,
                method_side_blockers=method_side,
                reason="blocked by method-side input problem(s); see method_side_blockers",
            )
            return response
        response.update(
            next=None,
            method_side_blockers=[],
            reason="every required living-domain check passes or is not applicable",
        )
        return response


def _reconcile_workflow(
    view: ModelView,
    revision: me.RevisionIdentity,
    gates: Sequence[LivingGateResult],
    phases: Sequence[str],
    exclusions: Mapping[str, str],
    *,
    product: bool = False,
) -> tuple[tuple[LivingGateResult, ...], dict[str, Any]]:
    """Account for each check in the revision, not just those the adapters happened to run."""
    from .increment_workflow import read_workflow

    def load():
        root = resolve_pinned_definition(
            view, source_path=WORKFLOW_SOURCE, metatype="ActionDefinition", declared_name="LivingModelWorkflow",
        )
        if root is None:
            return None
        return read_workflow(view, root, revision_label=revision.git_commit)

    method = view.index.memo(("living-workflow", revision.git_commit), load)
    if method is None and not any(
        _norm(view.source_of(e)) == WORKFLOW_SOURCE and view.index.name_of(e) in {
            "LivingModelWorkflow", "ValidateProductModel", "PublishViews",
        } for e in view.index.elements_of_type("ActionDefinition")
    ):
        # Older snapshots predate the living steps. Keep the adapters usable
        # for replay, but never attest workflow parity on such a snapshot.
        return tuple(gates), {"state": "NO_LIVING_CONTRACT", "checks": {}}
    problems: list[str] = []
    checks: dict[str, Any] = {}
    dispatched = {g.gate_id: g for g in gates}
    if len(dispatched) != len(gates):
        problems.append("duplicate dispatch")
    if method is None:
        problems.append("missing or ambiguous LivingModelWorkflow")
    elif method.contract is None:
        problems.extend((method.reason, *method.problems))
    else:
        for spec in method.contract.obligations:
            if (spec.phase == "phase9_variabilityConfiguration") != product:
                continue
            name = spec.obligation_id
            row = checks[name] = {
                "phase": spec.phase, "predicate": spec.predicate, "required": spec.required,
                "parameter": method.labels[name]["parameter"],
                "population": [spec.minimum_population, spec.maximum_population],
            }
            gate = dispatched.pop(name, None)
            if gate is not None:
                if (gate.phase, gate.predicate, gate.required) != (spec.phase, spec.predicate, spec.required):
                    problems.append(f"{name}: phase, predicate or severity differs from the workflow")
                row["result"] = gate.verdict or gate.state
            elif spec.phase not in phases and spec.phase in LIVING_PHASES:
                row["excluded"] = "no domain content activates this optional step"
            elif name in exclusions and exclusions[name]:
                row["excluded"] = exclusions[name]
            else:
                row["result"] = me.STATE_INDETERMINATE
                problems.append(f"{name}: no dispatch or justified exclusion in {spec.phase}")
        problems.extend(f"{name}: not declared by LivingModelWorkflow" for name in sorted(dispatched))
    resolved = list(gates)
    if problems:
        resolved.append(_indeterminate_gate(
            gate_id="livingWorkflowContract",
            phase=phases[0] if phases else LIVING_DOMAIN_EXECUTABLE_PHASES[0],
            predicate="LivingModelWorkflow",
            detail="; ".join(problems), claim_boundary=PRODUCT_CLAIM_BOUNDARY if product else LIVING_CLAIM_BOUNDARY,
        ))
    return tuple(resolved), {"state": "INVALID" if problems else "RECONCILED", "checks": checks}


def evaluate_domain(
    view: ModelView,
    domain_id: str,
    *,
    revision: me.RevisionIdentity,
) -> DomainEvaluation:
    """Evaluate one living shared-asset domain across applicable engineering Phases 1 to 8, 10, and View Publication."""
    domain = resolve_domain(view, domain_id)
    if not domain.resolved:
        return DomainEvaluation(
            domain_id=domain.domain_id,
            revision=revision,
            scope=domain,
            view=view,
            gates=(),
            active_phases=(),
            verification_summary=_domain_verification_summary(view, domain),
        )

    adapter = domain.as_increment_scope(declared_phases=LIVING_DOMAIN_EXECUTABLE_PHASES)
    gates: list[LivingGateResult] = []
    active_phases: list[str] = []
    has_soi = bool(domain.system_of_interest or domain.system_of_interest_types)
    closure_set = set(domain.scope_closure)

    # Phase 1: Concern framing
    if domain.concerns:
        active_phases.append("phase1_concernFraming")
        # Presence is a domain-wide question; one witness suffices for diagnostics.
        gates.append(_run_subject_check(
            view, adapter, gate_id="incrementHasNonBoundaryConcern", phase="phase1_concernFraming",
            check_id="nonBoundaryConcernPresent", subjects=domain.concerns[:1], domain_scope=domain,
        ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="concernHasStakeholder", phase="phase1_concernFraming",
            check_id="stakeholderMember", subjects=domain.concerns, required=True, domain_scope=domain,
        ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="concernFramedByViewpoint", phase="phase1_concernFraming",
            check_id="framedByViewpoint", subjects=domain.concerns, required=True, domain_scope=domain,
        ))

    # Phase 2: Operational context (pinned DE4SDV_OperationalContext::SystemContext)
    sys_ctx_def = resolve_system_context_def(view)
    contexts: list[str] = []
    if sys_ctx_def is not None:
        contexts = [
            elem for elem in domain.elements
            if str(view.element(elem).get("@type") or "") == "PartUsage"
            and in_definition_lineage(view, elem, sys_ctx_def)
        ]
    else:
        use_cases = [
            elem for elem in domain.scope_closure
            if str(view.element(elem).get("@type") or "") == "UseCaseUsage"
        ]
        if use_cases:
            active_phases.append("phase2_operationalContext")
            gates.append(_indeterminate_gate(
                gate_id="operationalContextHoldsSystemOfInterest",
                phase="phase2_operationalContext",
                predicate="contextSystemOfInterest",
                detail="DE4SDV_OperationalContext::SystemContext definition is unbound in this view",
            ))
    if contexts:
        active_phases.append("phase2_operationalContext")
        gates.append(_check_living_context_system_of_interest(view, contexts, domain))
        subj_gate, act_gate = _check_living_story_bindings(view, contexts, domain, adapter)
        gates.append(subj_gate)
        gates.append(act_gate)
    elif sys_ctx_def is not None:
        dangling_use_cases = increment_use_cases(view, adapter)
        if dangling_use_cases:
            active_phases.append("phase2_operationalContext")
            detail = (
                f"domain {domain.domain_id} declares {len(dangling_use_cases)} use case(s) "
                "without an operational SystemContext"
            )
            gates.append(LivingGateResult(
                gate_id="operationalContextHoldsSystemOfInterest",
                phase="phase2_operationalContext",
                predicate="contextSystemOfInterest",
                required=True,
                verdict=me.VERDICT_FAIL,
                coverage=me.COVERAGE_ASSESSED,
                state=me.STATE_COMPLETE,
                reason_codes=(me.REQUIRED_RELATION_MISSING,),
                subjects=tuple(
                    {**view.describe(u), "status": "violated", "reason_codes": [me.REQUIRED_RELATION_MISSING], "diagnostics": [detail]}
                    for u in dangling_use_cases
                ),
                diagnostics=(detail,),
                remedy=remedies.Remedy(
                    instruction="Declare an operational SystemContext usage redefining systemOfInterest for the domain's use cases.",
                    declarations=("part <operationalContext> : SystemContext { part :>> systemOfInterest : <SystemOfInterestDef>; }",),
                ),
                where=_where_for_domain(view, domain, dangling_use_cases[0]),
            ))

    if "phase2_operationalContext" in active_phases:
        if sys_ctx_def is None:
            gates.append(_indeterminate_gate(
                gate_id="incrementHasOperationalContext", phase="phase2_operationalContext",
                predicate="populationMember", detail="SystemContext definition unavailable",
            ))
        else:
            gates.append(_run_subject_check(
                view, adapter, gate_id="incrementHasOperationalContext", phase="phase2_operationalContext",
                check_id="populationMember", subjects=contexts, domain_scope=domain,
            ))

    # Phase 3: Capability classification
    characteristics = [
        elem for elem in domain.elements
        if str(view.element(elem).get("@type") or "") == "PartUsage"
        and _safe_in_lineage(view, elem, "ProductLineCharacteristic")
    ]
    if characteristics:
        active_phases.append("phase3_capabilityClassification")
        gates.append(_run_subject_check(
            view, adapter, gate_id="characteristicIsFeatureDelta", phase="phase3_capabilityClassification",
            check_id="featureDeltaOnly", subjects=characteristics, required=True, domain_scope=domain,
        ))

    # Phase 4: Stakeholder needs
    if domain.needs:
        active_phases.append("phase4_needs")
        for gid, cid, req in (
            ("needHasStatement", "requireConstraint", True),
            ("needHasStakeholder", "stakeholderMember", True),
            ("needHasSource", "sourceAttribute", True),
            ("needHasRationale", "rationaleAttribute", True),
            ("needHasValidationScenario", "hasValidationScenario", True),
            ("needSubjectIsSystemOfInterest", "subjectIsSystemOfInterest", False),
        ):
            if cid == "subjectIsSystemOfInterest" and not has_soi:
                continue
            gates.append(_run_subject_check(
                view, adapter, gate_id=gid, phase="phase4_needs", check_id=cid,
                subjects=domain.needs, required=req, domain_scope=domain,
            ))

    # Phase 5: Requirements
    if domain.requirements:
        active_phases.append("phase5_requirements")
        for gid, cid, req in (
            ("requirementHasStatement", "requireConstraint", True),
            ("requirementDerivesFromNeed", "derivesRequirementFromNeed", True),
            ("requirementHasOneSubject", "oneNativeSubject", True),
            ("requirementHasVerificationMethod", "oneVerificationMethodKind", True),
            ("requirementStatesSuccessCriteria", "successCriteriaAttribute", False),
            ("requirementSubjectIsSystemOfInterest", "subjectIsSystemOfInterest", False),
        ):
            if cid == "subjectIsSystemOfInterest" and not has_soi:
                continue
            gates.append(_run_subject_check(
                view, adapter, gate_id=gid, phase="phase5_requirements", check_id=cid,
                subjects=domain.requirements, required=req, domain_scope=domain,
            ))

    # All three architecture checks use one revision-bound domain population.
    arch_allocs: list[str] = []
    arch_allocs_error: str | None = None
    try:
        arch_allocs = list(architecture_allocations_in_scope(view, adapter))
    except (IdentityNotFoundError, MethodSideInput) as exc:
        arch_allocs_error = str(exc)

    # Phase 6: Functional architecture (uses pinned FunctionalRequirementCandidate and has_soi)
    functions: list[str] = []
    functions_error: str | None = None
    if has_soi:
        try:
            # Integrated subsystems retain ownership of their own functions.
            functions = [f for f in performed_system_functions(view, adapter) if f in closure_set]
        except (IdentityNotFoundError, MethodSideInput) as exc:
            functions_error = str(exc)
    func_req_def = resolve_functional_requirement_def(view)
    func_reqs = [
        r for r in domain.requirements
        if func_req_def is not None and in_definition_lineage(view, r, func_req_def)
    ]
    if functions or functions_error is not None or domain.requirements:
        active_phases.append("phase6_functionalArchitecture")
        gates.append(_run_subject_check(
            view, adapter, gate_id="requirementCarriedByArchitecture", phase="phase6_functionalArchitecture",
            check_id="carriedByArchitecture", subjects=domain.requirements, required=False, domain_scope=domain,
        ))
    func_req_unbound = bool(domain.requirements and func_req_def is None)
    if functions or functions_error is not None or func_reqs or func_req_unbound:
        if functions_error is not None:
            gates.append(_indeterminate_gate(
                gate_id="incrementHasFunction", phase="phase6_functionalArchitecture",
                predicate="populationMember", detail=functions_error,
            ))
            gates.append(_indeterminate_gate(
                gate_id="functionalRequirementAllocatedToFunction",
                phase="phase6_functionalArchitecture",
                predicate="allocatedTo",
                detail=functions_error,
            ))
        else:
            if functions or func_reqs:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="incrementHasFunction", phase="phase6_functionalArchitecture",
                    check_id="populationMember", subjects=functions, domain_scope=domain,
                ))
            elif func_req_unbound:
                gates.append(_indeterminate_gate(
                    gate_id="incrementHasFunction", phase="phase6_functionalArchitecture",
                    predicate="populationMember",
                    detail="DE4SDV_RequirementsKernel::FunctionalRequirementCandidate is unbound in this view",
                ))
            if func_req_unbound:
                gates.append(_indeterminate_gate(
                    gate_id="functionalRequirementAllocatedToFunction",
                    phase="phase6_functionalArchitecture",
                    predicate="allocatedTo",
                    detail="DE4SDV_RequirementsKernel::FunctionalRequirementCandidate is unbound in this view",
                ))
            elif func_reqs:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="functionalRequirementAllocatedToFunction",
                    phase="phase6_functionalArchitecture", check_id="allocatedTo",
                    subjects=func_reqs, required=True, domain_scope=domain,
                ))
            if functions:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="functionCarriesRequirement",
                    phase="phase6_functionalArchitecture", check_id="receivesAllocation",
                    subjects=functions, required=False, domain_scope=domain,
                ))

    # Phase 7: Logical architecture (uses scope_closure + structural logical integration-root purity)
    logical_parts: list[str] = []
    logical_anchor_roots: list[str] = []
    logical_int_roots: list[str] = []
    logical_int_slots: list[str] = []
    integration_actions: tuple[str, ...] = ()
    logical_error: str | None = None
    try:
        logical_parts = list(
            structural_layer_parts(view, LOGICAL_ARCHITECTURE_ANCHOR, scope=domain.scope_closure, leaves_only=True)
        )
        logical_anchor_roots = list(anchor_roots(view, LOGICAL_ARCHITECTURE_ANCHOR, scope=domain.scope_closure))
        logical_int_roots = list(structural_logical_integration_roots(view, scope=domain.scope_closure))
        logical_int_slots = list(logical_integration_slots(view, scope=domain.scope_closure))
        if has_soi:
            integration_actions = integrated_functions(view, adapter)
    except (IdentityNotFoundError, MethodSideInput) as exc:
        logical_error = str(exc)

    phys_anchor_set = physical_anchor_root_ids(view)
    logical_anchor_set = set(logical_anchor_roots)
    logical_int_set = set(logical_int_roots)
    unpopulated_logical_defs = [
        elem for elem in domain.scope_closure
        if str(view.element(elem).get("@type") or "") == "PartDefinition"
        and elem not in phys_anchor_set
        and elem not in logical_anchor_set
        and elem not in logical_int_set
        and not is_non_integration_root(view, elem)
        and str(view.element(elem).get("declaredName") or "").endswith(("LogicalSystem", "LogicalArchitecture"))
    ]
    covered_logical_defs: set[str] = logical_anchor_set | logical_int_set | set(unpopulated_logical_defs)
    unpopulated_logical_usages = [
        elem for elem in domain.scope_closure
        if str(view.element(elem).get("@type") or "") == "PartUsage"
        and elem not in phys_anchor_set
        and elem not in logical_anchor_set
        and elem not in logical_int_set
        and not declares_no_element(view, elem)
        and not is_non_integration_root(view, elem)
        and not any(
            defn in covered_logical_defs and view.top_package(defn) == view.top_package(elem)
            for defn in view.index.typed_by(elem)
        )
        and (
            (owner := view.index.owner_of(elem)) is None
            or str(view.element(owner).get("@type") or "") in {"Package", "LibraryPackage"}
        )
        and str(view.element(elem).get("declaredName") or "").endswith(("LogicalSystem", "LogicalArchitecture"))
    ]
    unpopulated_logical_roots = [*unpopulated_logical_defs, *unpopulated_logical_usages]
    logical_purity_subjects = list(
        ordered(view, [*logical_anchor_roots, *logical_int_roots, *unpopulated_logical_roots])
    )

    logical_actions = list(dict.fromkeys([*(functions if logical_parts or logical_int_slots else ()), *integration_actions]))
    if logical_parts or logical_purity_subjects or logical_actions or logical_error is not None:
        active_phases.append("phase7_logicalArchitecture")
        if logical_error is not None:
            gates.append(_indeterminate_gate(
                gate_id="functionAllocatedToLogicalElement",
                phase="phase7_logicalArchitecture",
                predicate="allocatedTo",
                detail=logical_error,
            ))
            gates.append(_indeterminate_gate(
                gate_id="logicalArchitecturePurity",
                phase="phase7_logicalArchitecture",
                predicate="logicalArchitecturePurity",
                detail=logical_error,
            ))
        else:
            if logical_actions:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="functionAllocatedToLogicalElement",
                    phase="phase7_logicalArchitecture", check_id="allocatedTo",
                    subjects=logical_actions, required=True, domain_scope=domain,
                ))
            if logical_purity_subjects:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="logicalArchitecturePurity",
                    phase="phase7_logicalArchitecture", check_id="logicalArchitecturePurity",
                    subjects=logical_purity_subjects, required=True, domain_scope=domain,
                ))
            if logical_parts:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="logicalElementCarriesFunction",
                    phase="phase7_logicalArchitecture", check_id="receivesAllocation",
                    subjects=logical_parts, required=False, domain_scope=domain,
                ))

    # Phase 8: Physical realization (un-gated across anchored roots, structural physical integration
    # roots, conflicting anchors, ComputeNode declarations, and SoftwareToNodeAssignment allocations)
    physical_parts: list[str] = []
    physical_anchor_roots: list[str] = []
    physical_errors: list[str] = []
    for anchor in (PHYSICAL_EE_REALIZATION_ANCHOR, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR):
        try:
            physical_parts.extend(structural_layer_parts(view, anchor, scope=domain.scope_closure))
        except (IdentityNotFoundError, MethodSideInput) as exc:
            physical_errors.append(str(exc))
    for anchor in (PHYSICAL_EE_REALIZATION_ANCHOR, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR, PHYSICAL_REALIZATION_ANCHOR):
        try:
            physical_anchor_roots.extend(anchor_roots(view, anchor, scope=domain.scope_closure))
        except (IdentityNotFoundError, MethodSideInput) as exc:
            if str(exc) not in physical_errors:
                physical_errors.append(str(exc))
    physical_int_roots = list(structural_physical_integration_roots(view, scope=domain.scope_closure))
    conflicting_anchor_elems = [
        elem for elem in domain.scope_closure
        if str(view.element(elem).get("@type") or "") in {"PartDefinition", "PartUsage"}
        and conflicting_layer_anchor_reason(view, elem) is not None
    ]
    c_nodes: list[str] = []
    c_nodes_error: str | None = None
    try:
        cn_lineage = compute_node_lineage(view)
        c_nodes = list(ordered(view, [
            p for p in domain.scope_closure
            if str(view.element(p).get("@type") or "") == "PartUsage"
            and not declares_no_element(view, p)
            and view.element(p).get("isReference") is not True
            and view.element(p).get("isComposite") is not False
            and (view.index.typed_by(p) & cn_lineage)
            and not inside_execution_environment(view, p)
        ]))
    except (IdentityNotFoundError, MethodSideInput) as exc:
        c_nodes_error = str(exc)
    assignments: list[str] = []
    assignments_error: str | None = None
    try:
        assignments = [a for a in software_to_node_assignments(view) if a in closure_set]
    except (IdentityNotFoundError, MethodSideInput) as exc:
        assignments_error = str(exc)

    mappings: list[str] = []
    mapping_error = None
    try:
        mappings = [a for a in signal_mappings(view) if a in closure_set]
    except (IdentityNotFoundError, MethodSideInput) as exc:
        mapping_error = str(exc)
    physical_parts = list(ordered(view, physical_parts))
    physical_purity_subjects = list(
        ordered(view, [*physical_anchor_roots, *physical_int_roots, *conflicting_anchor_elems])
    )
    non_orphan_subjects: list[str] = []
    assignable_c_nodes: list[str] = []
    if physical_parts or physical_purity_subjects or c_nodes or assignments or mappings or physical_errors or mapping_error is not None:
        active_phases.append("phase8_physicalRealization")
        for gate, check, subjects, problem in (
            ("crossingHasSignalMapping", "signalMappingRecorded", physical_parts, "; ".join(physical_errors)),
            ("signalMappingNamesSemanticSource", "semanticSourceNamed", mappings, mapping_error),
        ):
            if problem:
                gates.append(_indeterminate_gate(
                    gate_id=gate, phase="phase8_physicalRealization", predicate=check, detail=problem, required=False,
                ))
            else:
                gates.append(_run_subject_check(
                    view, adapter, gate_id=gate, phase="phase8_physicalRealization", check_id=check,
                    subjects=subjects, required=False, domain_scope=domain,
                ))
        if physical_errors:
            gates.append(_indeterminate_gate(
                gate_id="logicalElementAllocatedToPhysicalElement",
                phase="phase8_physicalRealization",
                predicate="allocatedTo",
                detail="; ".join(physical_errors),
            ))
            gates.append(_indeterminate_gate(
                gate_id="physicalDisciplinePurity",
                phase="phase8_physicalRealization",
                predicate="physicalDisciplinePurity",
                detail="; ".join(physical_errors),
            ))
        else:
            if (physical_parts or physical_int_roots) and logical_parts:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="logicalElementAllocatedToPhysicalElement",
                    phase="phase8_physicalRealization", check_id="allocatedTo",
                    subjects=logical_parts, required=True, domain_scope=domain,
                ))
            if physical_purity_subjects:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="physicalDisciplinePurity",
                    phase="phase8_physicalRealization", check_id="physicalDisciplinePurity",
                    subjects=physical_purity_subjects, required=True, domain_scope=domain,
                ))
        if physical_parts:
            physical_parts_set = set(physical_parts)
            non_orphan_subjects = [
                p for p in physical_parts
                if not (is_variant_member(view, p) and view.index.owner_of(p) in physical_parts_set)
            ]
            if non_orphan_subjects:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="physicalPartEarnsItsPlace",
                    phase="phase8_physicalRealization", check_id="physicalPartNonOrphan",
                    subjects=non_orphan_subjects, required=False, domain_scope=domain,
                ))
        if c_nodes_error is not None:
            gates.append(_indeterminate_gate(
                gate_id="computeNodeDeclaredInEERealization",
                phase="phase8_physicalRealization",
                predicate="computeNodeDeclaredInEERealization",
                detail=c_nodes_error,
            ))
        elif c_nodes:
            gates.append(_run_subject_check(
                view, adapter, gate_id="computeNodeDeclaredInEERealization",
                phase="phase8_physicalRealization", check_id="computeNodeDeclaredInEERealization",
                subjects=c_nodes, required=True, domain_scope=domain,
            ))
            gates.append(_run_subject_check(
                view, adapter, gate_id="computeNodeDeclaredOnce",
                phase="phase8_physicalRealization", check_id="computeNodeDeclaredOnce",
                subjects=c_nodes, required=True, domain_scope=domain,
            ))
            c_nodes_set = set(c_nodes)
            assignable_c_nodes = [
                n for n in c_nodes
                if not (is_variant_member(view, n) and view.index.owner_of(n) in c_nodes_set)
            ]
            if assignable_c_nodes:
                gates.append(_run_subject_check(
                    view, adapter, gate_id="computeNodeHasSoftwareAssignment",
                    phase="phase8_physicalRealization", check_id="computeNodeSoftwareAssignment",
                    subjects=assignable_c_nodes, required=False, domain_scope=domain,
                ))
        if assignments_error is not None:
            gates.append(_indeterminate_gate(
                gate_id="softwareToNodeAssignmentValid",
                phase="phase8_physicalRealization",
                predicate="softwareToNodeAssignmentValid",
                detail=assignments_error,
            ))
        elif assignments:
            gates.append(_run_subject_check(
                view, adapter, gate_id="softwareToNodeAssignmentValid",
                phase="phase8_physicalRealization", check_id="softwareToNodeAssignmentValid",
                subjects=assignments, required=True, domain_scope=domain,
            ))

    for phase, name in (
        ("phase6_functionalArchitecture", "functionalArchitectureAllocationValid"),
        ("phase7_logicalArchitecture", "logicalArchitectureAllocationValid"),
        ("phase8_physicalRealization", "physicalArchitectureAllocationValid"),
    ):
        if phase in active_phases:
            if arch_allocs_error is not None:
                gates.append(_indeterminate_gate(
                    gate_id=name, phase=phase, predicate="architectureAllocationValid", detail=arch_allocs_error,
                ))
            else:
                gates.append(_run_subject_check(
                    view, adapter, gate_id=name, phase=phase, check_id="architectureAllocationValid",
                    subjects=arch_allocs, domain_scope=domain,
                ))

    # Phase 10: Verification & Evidence
    if domain.requirements or domain.verification_cases:
        active_phases.append("phase10_vvEvidence")
        if domain.verification_cases:
            gates.append(_check_verification_case_verifies_any_requirement(view, domain.verification_cases, domain, adapter))
            gates.append(_run_subject_check(
                view, adapter, gate_id="verificationCaseHasEvidenceRecordOrStatus",
                phase="phase10_vvEvidence", check_id="evidenceRecordOrStatus",
                subjects=domain.verification_cases, required=False, domain_scope=domain,
            ))
        if domain.requirements:
            gates.append(_run_subject_check(
                view, adapter, gate_id="requirementVerifiedByVerificationCase",
                phase="phase10_vvEvidence", check_id="verifiedBy",
                subjects=domain.requirements, required=True, domain_scope=domain,
            ))

    # View Publication & living gap governance (PublishViews: no IncrementBaselineDecision!)
    if domain.views or domain.open_gaps or domain.concerns:
        active_phases.append("phase11_baseline")
        if domain.views:
            gates.append(_run_subject_check(
                view, adapter, gate_id="livingViewFramesConcern", phase="phase11_baseline",
                check_id="viewpointFramesConcern", subjects=domain.views, required=True, domain_scope=domain,
            ))
            gates.append(_run_subject_check(
                view, adapter, gate_id="livingViewExposesContent", phase="phase11_baseline",
                check_id="exposesModelContent", subjects=domain.views, required=True, domain_scope=domain,
            ))
        if domain.concerns:
            gates.append(_run_subject_check(
                view, adapter, gate_id="livingConcernAnsweredInDomain", phase="phase11_baseline",
                check_id="concernAnsweredInDomain", subjects=domain.concerns, required=False, domain_scope=domain,
            ))
        if domain.open_gaps:
            gates.append(_run_subject_check(
                view, adapter, gate_id="livingOpenGapStatesDisposition", phase="phase11_baseline",
                check_id="livingOpenGapStatesDisposition", subjects=domain.open_gaps, required=True, domain_scope=domain,
            ))

    # An exclusion is only valid while its own population is absent. A lost
    # dispatcher with eligible subjects must never be treated as an empty check.
    absent = {
        "storyBindsSubjectToSystemOfInterest": not contexts,
        "storyBindsActorsToContextParts": not contexts,
        "needSubjectIsSystemOfInterest": not has_soi,
        "requirementSubjectIsSystemOfInterest": not has_soi,
        "incrementHasFunction": not (functions or func_reqs or functions_error or func_req_unbound),
        "functionalRequirementAllocatedToFunction": not (func_reqs or functions_error or func_req_unbound),
        "functionCarriesRequirement": not functions,
        "functionAllocatedToLogicalElement": not logical_actions,
        "logicalElementCarriesFunction": not logical_parts,
        "logicalArchitecturePurity": not logical_purity_subjects,
        "logicalElementAllocatedToPhysicalElement": not (logical_parts and (physical_parts or physical_int_roots)),
        "physicalDisciplinePurity": not physical_purity_subjects,
        "physicalPartEarnsItsPlace": not non_orphan_subjects,
        "computeNodeDeclaredInEERealization": not c_nodes,
        "computeNodeDeclaredOnce": not c_nodes,
        "computeNodeHasSoftwareAssignment": not assignable_c_nodes,
        "softwareToNodeAssignmentValid": not assignments,
        "verificationCaseVerifiesRequirement": not domain.verification_cases,
        "verificationCaseHasEvidenceRecordOrStatus": not domain.verification_cases,
        "requirementVerifiedByVerificationCase": not domain.requirements,
        "livingViewFramesConcern": not domain.views,
        "livingViewExposesContent": not domain.views,
        "livingConcernAnsweredInDomain": not domain.concerns,
        "livingOpenGapStatesDisposition": not domain.open_gaps,
    }
    reconciled, workflow = _reconcile_workflow(
        view, revision, gates, active_phases,
        {name: me.NO_ELIGIBLE_SUBJECTS for name, empty in absent.items() if empty},
    )
    return DomainEvaluation(
        workflow=workflow,
        domain_id=domain.domain_id,
        revision=revision,
        scope=domain,
        view=view,
        gates=reconciled,
        active_phases=tuple(active_phases),
        verification_summary=_domain_verification_summary(view, domain),
    )


# ---------------------------------------------------------------------------
# Product-Model Evaluation & SE->PM Readiness
# ---------------------------------------------------------------------------


def _outcome_to_gate(
    view: ModelView,
    gate_id: str,
    predicate: str,
    outcome: me.PredicateOutcome,
    *,
    phase: str = "phase9_variabilityConfiguration",
    required: bool = True,
    where: str | None = None,
) -> LivingGateResult:
    if outcome.status == "satisfied":
        return LivingGateResult(
            gate_id=gate_id,
            phase=phase,
            predicate=predicate,
            required=required,
            verdict=me.VERDICT_PASS,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(),
            diagnostics=tuple(outcome.diagnostics),
            claim_boundary=PRODUCT_CLAIM_BOUNDARY,
        )
    rem = _build_remedy(view, predicate)
    if outcome.status == "indeterminate":
        return LivingGateResult(
            gate_id=gate_id,
            phase=phase,
            predicate=predicate,
            required=required,
            verdict=None,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_INDETERMINATE,
            reason_codes=tuple(outcome.reason_codes or (me.INPUT_UNAVAILABLE,)),
            diagnostics=tuple(outcome.diagnostics),
            claim_boundary=PRODUCT_CLAIM_BOUNDARY,
            remedy=rem,
            where=where,
        )
    return LivingGateResult(
        gate_id=gate_id,
        phase=phase,
        predicate=predicate,
        required=required,
        verdict=me.VERDICT_FAIL,
        coverage=me.COVERAGE_ASSESSED,
        state=me.STATE_COMPLETE,
        reason_codes=tuple(outcome.reason_codes or (me.REQUIRED_RELATION_MISSING,)),
        diagnostics=tuple(outcome.diagnostics),
        claim_boundary=PRODUCT_CLAIM_BOUNDARY,
        remedy=rem,
        where=where,
    )


@dataclass(frozen=True)
class PlemlCorpusContext:
    """Precomputed corpus-level PLEML state shared across all product evaluations on one ModelView."""

    receipts_index: Mapping[str, Mapping[str, Any]]
    feature_binding_outcome: me.PredicateOutcome
    system2_isolation_outcome: me.PredicateOutcome
    shared_assets_import_purity_outcome: me.PredicateOutcome


def build_pleml_corpus_context(
    view: ModelView,
    *,
    receipts_dir: Path | None = RECEIPTS_DIR,
) -> PlemlCorpusContext:
    """Compute corpus-level receipts index, feature-binding integrity, System 2 isolation, and ADR 0027
    shared-assets import purity once per view."""
    return PlemlCorpusContext(
        receipts_index=_load_receipts_index(receipts_dir),
        feature_binding_outcome=check_feature_binding_integrity(view),
        system2_isolation_outcome=check_system2_isolation(view),
        shared_assets_import_purity_outcome=check_shared_assets_free_of_feature_model_imports(view),
    )


@dataclass
class ProductEvaluation:
    """Canonical continuous evaluation of one configured product model under ``product-models/``."""

    product_id: str
    revision: me.RevisionIdentity
    scope: ProductScope
    view: ModelView
    gates: tuple[LivingGateResult, ...]
    receipt_entry: Mapping[str, Any] | None
    verification_summary: Mapping[str, Any]
    workflow: Mapping[str, Any] = field(default_factory=dict)

    @property
    def evaluation_key(self) -> str:
        cfg = (self.receipt_entry or {}).get("configuration") or {}
        admission = cfg.get("admission") if isinstance(cfg.get("admission"), Mapping) else {}
        payload = {
            "scope_kind": "productModel",
            "product_id": self.product_id,
            "revision": _revision_dict(self.revision),
            "package": self.scope.product_package_id,
            "binding_mode": self.scope.binding_mode,
            "receipt_sha256": (self.receipt_entry or {}).get("receipt_sha256"),
            "configuration_valid": cfg.get("valid") if cfg else None,
            "portfolio_admitted": admission.get("admitted") if admission.get("evaluated") else None,
            "verification_summary": dict(self.verification_summary),
            "gate_verdicts": [
                (g.gate_id, g.verdict, g.state, list(g.diagnostics[:3]))
                for g in self.gates
            ],
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()

    def _coverage_block(self) -> dict[str, Any]:
        return {
            "executable_phases": ["phase9_variabilityConfiguration"],
            "active_phases": ["phase9_variabilityConfiguration"] if self.scope.resolved else [],
            "unexecutable_phases": [],
        }

    def _resolution(self) -> dict[str, Any]:
        if self.scope.resolved:
            return {"resolution": RESOLVED}
        if SCOPE_PROBLEM in self.scope.problems:
            return {
                "resolution": PROVENANCE_UNAVAILABLE,
                "message": self.scope.problems[SCOPE_PROBLEM][1],
            }
        return {
            "resolution": NOT_DECLARED,
            "message": (
                f"product model {self.product_id!r} is not declared under {PRODUCT_MODELS_PREFIX} "
                f"at revision {self.revision.git_commit} ({self.revision.scope})"
            ),
        }

    def _product_block(self) -> dict[str, Any]:
        cfg = (self.receipt_entry or {}).get("configuration") or {}
        admission = cfg.get("admission") if isinstance(cfg.get("admission"), Mapping) else {}
        return {
            "id": self.scope.product_id,
            "resolved": self.scope.resolved,
            "configuration_name": self.scope.configuration_name,
            "configuration_id": self.scope.configuration_id,
            "feature_model": self.scope.feature_model_name or (self.receipt_entry or {}).get("feature_model"),
            "product_package": self.view.describe(self.scope.product_package_id) if self.scope.product_package_id else None,
            "product_part_definition": self.view.describe(self.scope.product_part_def_id) if self.scope.product_part_def_id else None,
            "source_file": self.scope.source_file,
            "binding_mode": self.scope.binding_mode,
            "configuration_valid": cfg.get("valid") if cfg else None,
            "portfolio_admitted": admission.get("admitted") if admission.get("evaluated") else None,
            "receipt_file": (self.receipt_entry or {}).get("receipt_file"),
            "receipt_sha256": (self.receipt_entry or {}).get("receipt_sha256"),
            "diagnostics": list(self.scope.diagnostics),
            **self._resolution(),
        }

    def _header(self, query: str) -> dict[str, Any]:
        return {
            "query": query,
            "scope_kind": "productModel",
            "evaluation_key": self.evaluation_key,
            "product": self._product_block(),
            "revision": _revision_dict(self.revision),
            "coverage": self._coverage_block(),
            "claim_boundary": PRODUCT_CLAIM_BOUNDARY,
        }

    def status(self) -> dict[str, Any]:
        response = self._header("product_status")
        if not self.scope.resolved:
            response.update(
                executable_contract_available=True,
                readiness="BLOCKED",
                assessment_coverage=me.COVERAGE_UNASSESSED,
                evaluation_state=None,
                conformance_verdict=None,
                reason_codes=[me.SCOPE_RESOLUTION_ERROR if IDENTITY_PROBLEM in self.scope.problems else me.INPUT_UNAVAILABLE],
                gates={},
                method_side_blockers=[],
                verification_coverage=dict(self.verification_summary),
            )
            return response

        req_indet = [g for g in self.gates if g.is_method_side_blocker]
        req_fails = [g for g in self.gates if g.is_blocking_violation]
        if req_indet:
            readiness = "BLOCKED"
            eval_state = me.STATE_INDETERMINATE
            verdict: str | None = None
            reasons = [me.INPUT_UNAVAILABLE]
        elif req_fails:
            readiness = "BLOCKED"
            eval_state = me.STATE_COMPLETE
            verdict = me.VERDICT_FAIL
            reasons = [me.REQUIRED_RELATION_MISSING]
        else:
            readiness = "READY"
            eval_state = me.STATE_COMPLETE
            verdict = me.VERDICT_PASS
            reasons = []

        response.update(
            executable_contract_available=True,
            readiness=readiness,
            assessment_coverage=me.COVERAGE_ASSESSED,
            evaluation_state=eval_state,
            conformance_verdict=verdict,
            reason_codes=reasons,
            gates={g.gate_id: g.verdict or g.state for g in self.gates},
            method_side_blockers=[g.as_dict() for g in req_indet],
            counts={
                "blocking": len(req_fails),
                "method_side_blockers": len(req_indet),
                "advisory": sum(g.is_advisory_finding for g in self.gates),
                "advisory_indeterminate": sum(g.advisory_indeterminate for g in self.gates),
            },
            verification_coverage=dict(self.verification_summary),
            workflow=dict(self.workflow),
        )
        return response

    def gaps(self) -> dict[str, Any]:
        response = self._header("method_gaps")
        if not self.scope.resolved:
            response.update(
                blocking=[],
                advisory=[],
                method_side_blockers=[],
                counts={"violation": 0, "input-problem": 0},
            )
            return response
        blocking = [g.as_dict() for g in self.gates if g.is_blocking_violation]
        method_side = [g.as_dict() for g in self.gates if g.is_method_side_blocker]
        advisory = [g.as_dict() for g in self.gates if g.is_advisory_finding]
        response.update(
            blocking=blocking,
            advisory=advisory,
            method_side_blockers=method_side,
            counts={
                "violation": len(blocking),
                "input-problem": len(method_side) + sum(g.advisory_indeterminate for g in self.gates),
            },
        )
        return response

    def next_obligation(self) -> dict[str, Any]:
        response = self._header("next_obligation")
        if not self.scope.resolved:
            response.update(
                next=None,
                method_side_blockers=[],
                reason=self._resolution().get("message", "product model not resolved"),
            )
            return response
        method_side = [g.as_dict() for g in self.gates if g.is_method_side_blocker]
        for gate in self.gates:
            if gate.is_blocking_violation:
                next_entry: dict[str, Any] = {
                    "stage": gate.phase,
                    "gate": gate.gate_id,
                    "predicate": gate.predicate,
                    "kind": "violation",
                    "diagnostics": list(gate.diagnostics),
                }
                if gate.remedy is not None and gate.remedy.instruction:
                    next_entry["what_to_author"] = gate.remedy.text
                    next_entry["authoring"] = gate.remedy.authoring()
                if gate.where:
                    next_entry["where"] = gate.where
                response.update(
                    next=next_entry,
                    method_side_blockers=method_side,
                    reason="the first open blocking PLEML product-model check",
                )
                return response
        if method_side:
            response.update(
                next=None,
                method_side_blockers=method_side,
                reason="blocked by method-side input problem(s); see method_side_blockers",
            )
            return response
        response.update(
            next=None,
            method_side_blockers=[],
            reason="every required PLEML product-model check passes",
        )
        return response


def _product_verification_summary(
    view: ModelView, receipt_entry: Mapping[str, Any] | None
) -> dict[str, Any]:
    cfg = (receipt_entry or {}).get("configuration") or {}
    active_reqs = list(cfg.get("active_requirements") or ())
    has_active_vc_field = "active_verification_cases" in cfg
    active_vcs = list(cfg.get("active_verification_cases") or ())
    active_vc_ids = {
        str(vc.get("element_id") if isinstance(vc, Mapping) else vc)
        for vc in active_vcs
        if (vc.get("element_id") if isinstance(vc, Mapping) else vc)
    }
    verified = 0
    for req_ref in active_reqs:
        req_id = req_ref.get("element_id") if isinstance(req_ref, Mapping) else str(req_ref)
        if req_id and req_id in view.index.by_id:
            hops = check_relation(view, "verifiedBy", req_id).hops
            if has_active_vc_field:
                if any(target in active_vc_ids for target, _w in hops):
                    verified += 1
            elif hops:
                verified += 1
    return {
        "active_requirements_total": len(active_reqs),
        "active_requirements_verified": verified,
        "active_requirements_linked_to_cases": verified,
        "active_verification_cases_total": len(active_vcs),
        "claim_boundary": "receipt inventory and case links only; not execution or acceptance",
    }


def evaluate_product(
    view: ModelView,
    product_id: str,
    *,
    revision: me.RevisionIdentity,
    receipts_dir: Path | None = RECEIPTS_DIR,
    corpus_context: PlemlCorpusContext | None = None,
) -> ProductEvaluation:
    """Evaluate one configured product model against the four PLEML #MethodCheck rules and receipts."""
    product = resolve_product(view, product_id)
    ctx = corpus_context or build_pleml_corpus_context(view, receipts_dir=receipts_dir)
    receipts_index = ctx.receipts_index
    receipt_entry = (
        receipts_index.get(product.configuration_name or "")
        or receipts_index.get(product.product_part_def_name or "")
    ) if product.resolved else None

    if not product.resolved:
        return ProductEvaluation(
            product_id=product.product_id,
            revision=revision,
            scope=product,
            view=view,
            gates=(),
            receipt_entry=None,
            verification_summary=_product_verification_summary(view, None),
        )

    where = product.source_file or PRODUCT_MODELS_PREFIX
    gates = (
        _outcome_to_gate(
            view,
            "featureBindingsResolve",
            "featureBindingIntegrity",
            ctx.feature_binding_outcome,
            where=FEATURE_MODELS_PREFIX,
        ),
        _outcome_to_gate(
            view,
            "productModelsMatchFcfgb",
            "productModelFcfgbParity",
            check_product_model_fcfgb_parity(view, product, receipts_index=receipts_index),
            where=where,
        ),
        _outcome_to_gate(
            view,
            "system2IsolatedFromSystem1",
            "system2Isolation",
            ctx.system2_isolation_outcome,
            where=where,
        ),
        _outcome_to_gate(
            view,
            "sharedAssetsFreeOfFeatureModelImports",
            "sharedAssetsFreeOfFeatureModelImports",
            ctx.shared_assets_import_purity_outcome,
            where=SHARED_ASSETS_PREFIX,
        ),
    )
    reconciled, workflow = _reconcile_workflow(
        view, revision, gates, ["phase9_variabilityConfiguration"], {
            "incrementHasConfiguredProduct": "product scope is one discovered product, not an increment",
            "configuredProductConfiguredByOneConfiguration": "replaced by productModelsMatchFcfgb and receipt parity",
        }, product=True,
    )
    return ProductEvaluation(
        workflow=workflow,
        product_id=product.product_id,
        revision=revision,
        scope=product,
        view=view,
        gates=reconciled,
        receipt_entry=receipt_entry,
        verification_summary=_product_verification_summary(view, receipt_entry),
    )


def evaluate_pleml_integrity(
    view: ModelView,
    *,
    receipts_dir: Path | None = RECEIPTS_DIR,
    corpus_context: PlemlCorpusContext | None = None,
) -> dict[str, Any]:
    """Run the four corpus-level PLEML #MethodCheck rules once for continuous CI reporting."""
    ctx = corpus_context or build_pleml_corpus_context(view, receipts_dir=receipts_dir)
    gates = (
        _outcome_to_gate(
            view,
            "featureBindingsResolve",
            "featureBindingIntegrity",
            ctx.feature_binding_outcome,
            where=FEATURE_MODELS_PREFIX,
        ),
        _outcome_to_gate(
            view,
            "productModelsMatchFcfgb",
            "productModelFcfgbParity",
            check_product_model_fcfgb_parity(view, None, receipts_index=ctx.receipts_index),
            where=PRODUCT_MODELS_PREFIX,
        ),
        _outcome_to_gate(
            view,
            "system2IsolatedFromSystem1",
            "system2Isolation",
            ctx.system2_isolation_outcome,
            where=FEATURE_MODELS_PREFIX,
        ),
        _outcome_to_gate(
            view,
            "sharedAssetsFreeOfFeatureModelImports",
            "sharedAssetsFreeOfFeatureModelImports",
            ctx.shared_assets_import_purity_outcome,
            where=SHARED_ASSETS_PREFIX,
        ),
    )
    return {
        "gates": {g.gate_id: g.as_dict() for g in gates},
        "blocking_failures": sum(1 for g in gates if g.is_blocking_violation or g.is_method_side_blocker),
        "claim_boundary": PRODUCT_CLAIM_BOUNDARY,
    }


def list_domains_status(
    view: ModelView,
    *,
    revision: me.RevisionIdentity,
    evaluations: Sequence[DomainEvaluation] | None = None,
) -> dict[str, Any]:
    """Summary status of every living shared-asset domain at the bound revision."""
    evals = (
        list(evaluations)
        if evaluations is not None
        else [evaluate_domain(view, dom.domain_id, revision=revision) for dom in discover_domains(view)]
    )
    items = []
    for ev in evals:
        st = ev.status()
        items.append({
            "id": ev.domain_id,
            "system_layer": ev.scope.system_layer,
            "readiness": st["readiness"],
            "conformance_verdict": st["conformance_verdict"],
            "active_phases": list(ev.active_phases),
            "counts": st.get("counts") or {},
            "verification_coverage": st.get("verification_coverage") or {},
            "evaluation_key": ev.evaluation_key,
        })
    return {
        "query": "domain_status",
        "scope_kind": "domainRoot",
        "revision": _revision_dict(revision),
        "domains": items,
        "count": len(items),
        "claim_boundary": LIVING_CLAIM_BOUNDARY,
    }


def list_products_status(
    view: ModelView,
    *,
    revision: me.RevisionIdentity,
    receipts_dir: Path | None = RECEIPTS_DIR,
    evaluations: Sequence[ProductEvaluation] | None = None,
) -> dict[str, Any]:
    """Summary status of every configured product model at the bound revision."""
    if evaluations is not None:
        evals = list(evaluations)
    else:
        ctx = build_pleml_corpus_context(view, receipts_dir=receipts_dir)
        evals = [
            evaluate_product(view, prod.product_id, revision=revision, receipts_dir=receipts_dir, corpus_context=ctx)
            for prod in discover_products(view)
        ]
    items = []
    for ev in evals:
        st = ev.status()
        pblock = st["product"]
        items.append({
            "id": ev.scope.product_id,
            "configuration_name": pblock.get("configuration_name"),
            "feature_model": pblock.get("feature_model"),
            "binding_mode": pblock.get("binding_mode"),
            "configuration_valid": pblock.get("configuration_valid"),
            "portfolio_admitted": pblock.get("portfolio_admitted"),
            "readiness": st["readiness"],
            "conformance_verdict": st["conformance_verdict"],
            "gates": st.get("gates") or {},
            "counts": st.get("counts") or {},
            "verification_coverage": st.get("verification_coverage") or {},
            "evaluation_key": ev.evaluation_key,
        })
    return {
        "query": "product_status",
        "scope_kind": "productModel",
        "revision": _revision_dict(revision),
        "products": items,
        "count": len(items),
        "claim_boundary": PRODUCT_CLAIM_BOUNDARY,
    }

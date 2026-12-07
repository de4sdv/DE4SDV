"""Continuous living-model and product-model method evaluation (ADR 0029).

Evaluates two living scopes over a single canonical model view without
requiring per-increment charters or ``expectedArtifacts`` declarations:

- **Living shared-asset domains** (``evaluate_domain`` -> ``DomainEvaluation``):
  reuses the existing MBSE/MBPLE check functions in
  :mod:`de4sdv.semantic.method_checks` across engineering Phases 1 to 10 and
  View Publication for every package under
  ``textual-notation-of-model/packages/shared-assets/<domain>/``. Charter-only
  checks (Phase 0 framing and model-resident ``IncrementBaselineDecision``)
  never run on living domains.
- **Configured product models** (``evaluate_product`` -> ``ProductEvaluation``):
  evaluates the three model-resident PLEML checks declared in
  ``DE4SDV_IncrementWorkflow::ValidateProductModel``:
  1. ``featureBindingIntegrity`` (valid ``#FeatureBinding`` and
     ``#DerivedVariantBinding`` targets, ADR 0027 one-link rule, no cross-system
     leaks);
  2. ``productModelFcfgbParity`` (PLEML ``FCFGB`` or transitional projection
     parity with one valid ``#featureConfiguration`` and committed receipts);
  3. ``system2Isolation`` (System 2 feature models and verification benches
     isolated from System 1 feature trees and shared-asset realization roots).

All projections (``status``, ``gaps``, ``next_obligation``) share one
deterministic ``evaluation_key`` and emit explicit claim boundaries and
frozen result-algebra states (:mod:`de4sdv.semantic.method_evaluator`).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

from de4sdv.sysml_api.errors import IdentityNotFoundError
from de4sdv.sysml_api.repository import reference_ids

from . import method_evaluator as me
from .increment_scope import (
    IDENTITY_PROBLEM,
    PROBLEM_INVALID,
    PROBLEM_UNAVAILABLE,
    SCOPE_PROBLEM,
    IncrementScope,
    ModelView,
    ordered,
)
from .living_scope import (
    BINDING_MODE_FCFGB,
    BINDING_MODE_LEGACY,
    BINDING_MODE_LEGACY_COMPOSITE,
    BINDING_MODE_UNBOUND,
    FEATURE_MODELS_PREFIX,
    PRODUCT_MODELS_PREFIX,
    SHARED_ASSETS_PREFIX,
    SYSTEM1_LAYER,
    SYSTEM2_FEATURE_MODEL,
    SYSTEM2_LAYER,
    VERIFICATION_DOMAIN_ID,
    DomainScope,
    ProductScope,
    discover_domains,
    discover_products,
    element_metadata_usages,
    is_derived_variant_binding,
    is_derived_variation,
    is_pleml_feature_binding,
    is_pleml_feature_tree,
    resolve_domain,
    resolve_product,
)
from .method_checks import NAMED_CHECKS, relation_holds, satisfied, violated
from .relation_checks import (
    COMPUTE_NODE,
    LOGICAL_ARCHITECTURE_ANCHOR,
    PHYSICAL_EE_REALIZATION_ANCHOR,
    PHYSICAL_SOFTWARE_REALIZATION_ANCHOR,
    SIGNAL_MAPPING,
    SOFTWARE_TO_NODE_ASSIGNMENT,
    MethodSideInput,
    anchor_roots,
    architecture_allocations_in_scope,
    check_relation,
    compute_node_lineage,
    inside_execution_environment,
    performed_system_functions,
    software_to_node_assignments,
    structural_layer_parts,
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

#: Charter-only check IDs retired from living domain evaluation (kept for legacy Stage 4 dual-mode only).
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
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        receipt_sha = hashlib.sha256(path.read_bytes()).hexdigest()
        evaluation = doc.get("evaluation") if isinstance(doc.get("evaluation"), Mapping) else {}
        models = evaluation.get("feature_models") or doc.get("models") or ()
        for model in models:
            fm_name = str(model.get("feature_model") or "")
            for cfg in model.get("configurations") or ():
                entry = {
                    "receipt_file": path.name,
                    "receipt_sha256": receipt_sha,
                    "feature_model": fm_name,
                    "configuration": cfg,
                }
                name = str(cfg.get("configuration") or cfg.get("name") or "")
                proj = str(cfg.get("projection_name") or "")
                if name:
                    indexed[name] = entry
                if proj:
                    indexed[proj] = entry
    return indexed


# ---------------------------------------------------------------------------
# Three model-resident PLEML #MethodCheck rules (ADR 0029 Stage 3)
# ---------------------------------------------------------------------------


def _dependency_endpoints(view: ModelView, dep_id: str) -> tuple[list[str], list[str]]:
    elem = view.element(dep_id)
    clients = [cid for cid in reference_ids(elem.get("client")) if cid]
    suppliers = [sid for sid in reference_ids(elem.get("supplier")) if sid]
    return clients, suppliers


def _feature_tree_elements(view: ModelView) -> set[str]:
    """All elements owned under any PLEML #featureTree PartDefinition or OccurrenceUsage."""
    roots: list[str] = []
    for elem_id, elem in view.index.by_id.items():
        if elem.get("@type") not in {"PartDefinition", "OccurrenceUsage", "OccurrenceDefinition"}:
            continue
        metas = element_metadata_usages(view, elem_id)
        if any(is_pleml_feature_tree(view, m) for m in metas):
            roots.append(elem_id)
    members: set[str] = set(roots)
    pending = list(roots)
    while pending:
        current = pending.pop()
        for child in view.index.owned_members(current):
            if child not in members:
                members.add(child)
                pending.append(child)
    return members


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
    """Elements that are variants of a `#DerivedVariation`-bound variation usage."""
    variants: set[str] = set()
    for dep_id in view.index.elements_of_type("Dependency"):
        metas = element_metadata_usages(view, dep_id)
        if not any(is_derived_variation(view, m) for m in metas):
            continue
        clients, _suppliers = _dependency_endpoints(view, dep_id)
        for client in clients:
            variants.add(client)
            for child in view.index.owned_members(client):
                variants.add(child)
    return variants


def check_feature_binding_integrity(view: ModelView, subject_id: str | None = None) -> me.PredicateOutcome:
    """Validate `#FeatureBinding` and `#DerivedVariantBinding` dependencies (ADR 0027 / ADR 0029).

    Checks:
    1. Every binding has at least one resolvable client and supplier in the corpus;
    2. For `#FeatureBinding`, suppliers resolve to features inside a `#featureTree` (when feature trees
       are present in the corpus);
    3. ADR 0027 one-link rule: no shared-asset element carries more than one feature/derived-variant
       binding link;
    4. System 1 vs System 2 boundary: no binding links an element in `engineering_execution_environments.sysml`
       with a System 1 feature model or System 1 shared-asset element.
    """
    bindings = _binding_dependencies(view)
    if subject_id is not None and subject_id in dict(bindings):
        target_bindings = [(subject_id, dict(bindings)[subject_id])]
    else:
        target_bindings = bindings

    if not target_bindings:
        return satisfied([], diagnostics=("no #FeatureBinding or #DerivedVariantBinding dependencies in scope",))

    tree_elements = _feature_tree_elements(view)
    derived_variants = _derived_variation_variants(view)
    client_bindings: dict[str, list[str]] = {}
    problems: list[str] = []
    witnesses: list[str] = []

    # Build global client->bindings map for ADR 0027 one-link duplicate detection.
    for dep_id, _kind in bindings:
        clients, _suppliers = _dependency_endpoints(view, dep_id)
        for client in clients:
            client_bindings.setdefault(client, []).append(dep_id)

    for dep_id, kind in target_bindings:
        dep_label = view.label(dep_id)
        clients, suppliers = _dependency_endpoints(view, dep_id)
        if not clients or not suppliers:
            problems.append(
                f"{dep_label} ({kind}) is missing a client or supplier endpoint "
                f"(clients={len(clients)}, suppliers={len(suppliers)})"
            )
            continue
        for cid in clients:
            if cid not in view.index.by_id:
                problems.append(f"{dep_label} ({kind}) client {cid} does not resolve in the model corpus")
        for sid in suppliers:
            if sid not in view.index.by_id:
                problems.append(f"{dep_label} ({kind}) supplier {sid} does not resolve in the model corpus")
                continue
            if kind == "FeatureBinding" and tree_elements and sid not in tree_elements:
                problems.append(
                    f"{dep_label} (FeatureBinding) supplier {view.label(sid)} is not a feature in a PLEML #featureTree"
                )
            if kind == "DerivedVariantBinding" and derived_variants and sid not in derived_variants:
                problems.append(
                    f"{dep_label} (DerivedVariantBinding) supplier {view.label(sid)} is not a derived variant"
                )
        # System 1 / System 2 cross-binding check.
        dep_src = _norm(view.source_of(dep_id))
        dep_is_sys2 = dep_src == SYSTEM2_FEATURE_MODEL
        for endpoint in (*clients, *suppliers):
            ep_src = _norm(view.source_of(endpoint))
            if not ep_src:
                continue
            ep_is_sys2_fm = ep_src == SYSTEM2_FEATURE_MODEL
            ep_is_sys1_fm = ep_src.startswith(FEATURE_MODELS_PREFIX) and not ep_is_sys2_fm
            if dep_is_sys2 and ep_is_sys1_fm:
                problems.append(
                    f"{dep_label} ({kind}) crosses System 2 ({SYSTEM2_FEATURE_MODEL}) into System 1 feature model {ep_src}"
                )
            elif not dep_is_sys2 and dep_src.startswith(FEATURE_MODELS_PREFIX) and ep_is_sys2_fm:
                problems.append(
                    f"{dep_label} ({kind}) crosses System 1 ({dep_src}) into System 2 feature model {SYSTEM2_FEATURE_MODEL}"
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


def check_product_model_fcfgb_parity(
    view: ModelView,
    product: ProductScope | None = None,
    *,
    receipts_index: Mapping[str, Mapping[str, Any]] | None = None,
) -> me.PredicateOutcome:
    """Validate product-model configuration binding (PLEML `FCFGB` or Stage 4 legacy projection) and receipt parity."""
    targets = (product,) if product is not None else discover_products(view)
    if not targets:
        return satisfied([], diagnostics=("no product models under product-models/ in scope",))

    problems: list[str] = []
    witnesses: list[str] = []
    notes: list[str] = []

    for item in targets:
        label = item.product_package_name or item.product_id
        if item.product_package_id:
            witnesses.append(item.product_package_id)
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
                f"{label} uses Stage 4 transitional {item.binding_mode} binding (upgrade to PLEML FCFGB in Stage 5)"
            )

        # Receipt parity check when committed receipts are supplied.
        if receipts_index:
            receipt_entry = (
                receipts_index.get(item.configuration_name or "")
                or receipts_index.get(item.product_part_def_name or "")
            )
            if receipt_entry is None:
                problems.append(
                    f"product model {label} ({item.configuration_name or item.product_part_def_name}) "
                    "has no matching entry in committed PLEML receipts"
                )
                continue
            cfg_rec = receipt_entry["configuration"]
            if cfg_rec.get("valid") is not True:
                problems.append(
                    f"product model {label} binds configuration {cfg_rec.get('name')!r} whose receipt verdict is invalid"
                )
            rec_proj = str(cfg_rec.get("projection_name") or "")
            if (
                item.binding_mode != BINDING_MODE_LEGACY_COMPOSITE
                and rec_proj
                and item.product_part_def_name
                and item.product_part_def_name != rec_proj
            ):
                problems.append(
                    f"product model {label} declares part definition {item.product_part_def_name!r}, "
                    f"but its receipt expects {rec_proj!r}"
                )

    if problems:
        return violated(problems[0], diagnostics=[*problems[1:], *notes], witnesses=witnesses)
    return satisfied(witnesses, witnesses=witnesses, diagnostics=notes)


def check_system2_isolation(view: ModelView) -> me.PredicateOutcome:
    """Verify strict System 1 vs System 2 isolation across feature models and living shared assets.

    Checks:
    1. System 2 feature model (`engineering_execution_environments.sysml`) has zero imports,
       specializations, typings, or dependencies referencing any System 1 feature model, and vice versa;
    2. No System 1 living domain (`shared-assets/<domain>/` other than `verification`) composes an
       `ExecutionEnvironment`-owned host inside `#PhysicalEERealization` or `#PhysicalSoftwareRealization`.
    """
    problems: list[str] = []
    witnesses: list[str] = []

    sys2_fm_elements = {
        eid for eid, src in view.sources.items()
        if _norm(src) == SYSTEM2_FEATURE_MODEL
    }
    sys1_fm_elements = {
        eid for eid, src in view.sources.items()
        if _norm(src).startswith(FEATURE_MODELS_PREFIX) and _norm(src) != SYSTEM2_FEATURE_MODEL
    }

    # 1. Check imports and relationships crossing between System 1 and System 2 feature models.
    ref_keys = (
        "importedNamespace", "importedElement", "general", "superclassifier",
        "type", "client", "supplier", "subsettedFeature", "redefinedFeature",
    )
    for eid in ordered(view, sys2_fm_elements | sys1_fm_elements):
        elem = view.element(eid)
        is_sys2 = eid in sys2_fm_elements
        other_set = sys1_fm_elements if is_sys2 else sys2_fm_elements
        for key in ref_keys:
            for target in reference_ids(elem.get(key)):
                if target in other_set:
                    side = "System 2" if is_sys2 else "System 1"
                    other_side = "System 1" if is_sys2 else "System 2"
                    problems.append(
                        f"{side} feature-model element {view.label(eid)} references {other_side} "
                        f"feature-model element {view.label(target)} via {key}"
                    )
        # Also inspect FeatureReferenceExpression referent links.
        if elem.get("@type") == "FeatureReferenceExpression":
            for rel_id in reference_ids(elem.get("ownedRelationship")):
                rel = view.element(rel_id)
                if rel.get("@type") == "Membership":
                    for target in reference_ids(rel.get("memberElement")):
                        if target in other_set:
                            side = "System 2" if is_sys2 else "System 1"
                            other_side = "System 1" if is_sys2 else "System 2"
                            problems.append(
                                f"{side} feature-model expression in {view.source_of(eid)} references "
                                f"{other_side} element {view.label(target)}"
                            )
        witnesses.append(eid)

    # 2. Check System 1 living shared-asset domains do not pull System 2 ExecutionEnvironment hosts
    #    inside physical realization roots or reference verification-domain testbench parts as System 1 realizations.
    for domain in discover_domains(view):
        if domain.system_layer != SYSTEM1_LAYER:
            continue
        for anchor_class in (PHYSICAL_EE_REALIZATION_ANCHOR, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR):
            try:
                roots = anchor_roots(view, anchor_class, scope=domain.elements)
            except (IdentityNotFoundError, MethodSideInput):
                continue
            for root_id in roots:
                if inside_execution_environment(view, root_id):
                    problems.append(
                        f"System 1 domain {domain.domain_id} physical root {view.label(root_id)} "
                        "composes inside a System 2 ExecutionEnvironment"
                    )
                witnesses.append(root_id)

    if problems:
        return violated(problems[0], diagnostics=problems[1:], witnesses=witnesses[:10])
    return satisfied(witnesses[:10], witnesses=witnesses[:10])


# Adapters for NAMED_CHECKS registration in method_checks.py
def method_check_feature_binding_integrity(
    view: ModelView, _increment: IncrementScope, subject_id: str
) -> me.PredicateOutcome:
    return check_feature_binding_integrity(view, subject_id=subject_id)


def method_check_product_model_fcfgb_parity(
    view: ModelView, _increment: IncrementScope, subject_id: str
) -> me.PredicateOutcome:
    products = [
        item for item in discover_products(view)
        if subject_id in {item.product_package_id, item.product_part_def_id}
    ]
    return check_product_model_fcfgb_parity(view, products[0] if products else None)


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
    verdict: str  # PASS | FAIL | NOT_APPLICABLE
    coverage: str
    state: str
    reason_codes: tuple[str, ...]
    subjects: tuple[Mapping[str, Any], ...] = ()
    diagnostics: tuple[str, ...] = ()
    claim_boundary: str = LIVING_CLAIM_BOUNDARY

    def as_dict(self) -> dict[str, Any]:
        return {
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


def _run_subject_check(
    view: ModelView,
    scope: IncrementScope,
    *,
    gate_id: str,
    phase: str,
    check_id: str,
    subjects: Sequence[str],
    required: bool = True,
) -> LivingGateResult:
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

    for sid in subjects:
        try:
            res = fn(view, scope, sid)
        except MethodSideInput as missing:
            any_indeterminate = True
            open_subjects.append({
                **view.describe(sid),
                "status": "indeterminate",
                "reason_codes": [me.INPUT_UNAVAILABLE],
                "diagnostics": [missing.detail],
            })
            all_diagnostics.append(missing.detail)
            continue

        if res.status == "satisfied":
            continue
        if res.status == "indeterminate":
            any_indeterminate = True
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
            verdict=me.VERDICT_PASS,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(),
        )
    if any_indeterminate and all(s["status"] == "indeterminate" for s in open_subjects):
        return LivingGateResult(
            gate_id=gate_id,
            phase=phase,
            predicate=check_id,
            required=required,
            verdict=me.VERDICT_FAIL,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_INDETERMINATE,
            reason_codes=(me.INPUT_UNAVAILABLE,),
            subjects=tuple(open_subjects),
            diagnostics=tuple(all_diagnostics[:10]),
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
    )


def _check_verification_case_verifies_any_requirement(
    view: ModelView,
    cases: Sequence[str],
    *,
    phase: str = "phase10_vvEvidence",
) -> LivingGateResult:
    """Verify every VerificationCaseUsage in a living domain verifies at least one corpus Requirement."""
    if not cases:
        return LivingGateResult(
            gate_id="verificationCaseVerifiesRequirement",
            phase=phase,
            predicate="verifiesRequirement",
            required=True,
            verdict=me.VERDICT_NOT_APPLICABLE,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(me.NOT_APPLICABLE_REASON,),
            diagnostics=(me.NO_ELIGIBLE_SUBJECTS,),
        )
    # Collect every VerificationCaseUsage -> verified requirement via RequirementVerificationMembership.
    verified_by_case: dict[str, set[str]] = {}
    for mem_id in view.index.elements_of_type("RequirementVerificationMembership"):
        mem = view.element(mem_id)
        reqs = reference_ids(mem.get("verifiedRequirement")) or reference_ids(mem.get("memberElement"))
        # Walk up ownership from membership -> ObjectiveMembership/RequirementUsage -> VerificationCaseUsage.
        owners = reference_ids(mem.get("owningRelatedElement"))
        current = owners[0] if owners else view.index.owner_of(mem_id)
        seen: set[str] = set()
        while current and current not in seen:
            seen.add(current)
            if str(view.element(current).get("@type") or "") == "VerificationCaseUsage":
                verified_by_case.setdefault(current, set()).update(reqs)
                break
            current = view.index.owner_of(current)

    open_subjects: list[dict[str, Any]] = []
    for cid in cases:
        if not verified_by_case.get(cid):
            open_subjects.append({
                **view.describe(cid),
                "status": "violated",
                "reason_codes": [me.REQUIRED_RELATION_MISSING],
                "diagnostics": [f"{view.label(cid)} verifies no requirement in its objective"],
            })

    if not open_subjects:
        return LivingGateResult(
            gate_id="verificationCaseVerifiesRequirement",
            phase=phase,
            predicate="verifiesRequirement",
            required=True,
            verdict=me.VERDICT_PASS,
            coverage=me.COVERAGE_ASSESSED,
            state=me.STATE_COMPLETE,
            reason_codes=(),
        )
    return LivingGateResult(
        gate_id="verificationCaseVerifiesRequirement",
        phase=phase,
        predicate="verifiesRequirement",
        required=True,
        verdict=me.VERDICT_FAIL,
        coverage=me.COVERAGE_ASSESSED,
        state=me.STATE_COMPLETE,
        reason_codes=(me.REQUIRED_RELATION_MISSING,),
        subjects=tuple(open_subjects),
        diagnostics=tuple(s["diagnostics"][0] for s in open_subjects[:10]),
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
        "requirements_verified": len(verified),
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

    @property
    def evaluation_key(self) -> str:
        payload = {
            "scope_kind": "domainRoot",
            "domain_id": self.domain_id,
            "revision": _revision_dict(self.revision),
            "packages": list(self.scope.packages),
            "active_phases": list(self.active_phases),
            "gate_verdicts": [(g.gate_id, g.verdict, g.state) for g in self.gates],
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()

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
            "claim_boundary": LIVING_CLAIM_BOUNDARY,
        }

    def _filtered_gates(self, phase: str | None) -> list[LivingGateResult]:
        if phase is None:
            return list(self.gates)
        if phase not in LIVING_PHASES:
            raise ValueError(f"{phase!r} is not a living engineering MethodPhase literal")
        return [g for g in self.gates if g.phase == phase]

    def status(self, phase: str | None = None) -> dict[str, Any]:
        response = self._header("domain_status")
        if not self.scope.resolved:
            response.update(
                executable_contract_available=True,
                readiness="BLOCKED",
                assessment_coverage=me.COVERAGE_UNASSESSED,
                evaluation_state=None,
                conformance_verdict=None,
                reason_codes=[me.SCOPE_RESOLUTION_ERROR if IDENTITY_PROBLEM in self.scope.problems else me.INPUT_UNAVAILABLE],
                phases=[],
                verification_coverage=dict(self.verification_summary),
            )
            return response

        selected = self._filtered_gates(phase)
        phases_to_report = [phase] if phase is not None else list(self.active_phases)
        phase_blocks: list[dict[str, Any]] = []
        any_blocking_fail = False
        for ph in phases_to_report:
            ph_gates = [g for g in selected if g.phase == ph]
            req_gates = [g for g in ph_gates if g.required]
            req_fails = [g for g in req_gates if g.verdict == me.VERDICT_FAIL]
            if req_fails:
                any_blocking_fail = True
                ph_verdict = me.VERDICT_FAIL
                ph_exit = "BLOCKED"
            elif not req_gates or all(g.verdict == me.VERDICT_NOT_APPLICABLE for g in req_gates):
                ph_verdict = me.VERDICT_NOT_APPLICABLE
                ph_exit = "READY"
            else:
                ph_verdict = me.VERDICT_PASS
                ph_exit = "READY"
            phase_blocks.append({
                "phase": ph,
                "conformance_verdict": ph_verdict,
                "phase_exit": ph_exit,
                "gates": {g.gate_id: g.verdict for g in ph_gates},
                "blocking_failures": len(req_fails),
                "advisory_findings": sum(1 for g in ph_gates if not g.required and g.verdict == me.VERDICT_FAIL),
            })

        response.update(
            executable_contract_available=True,
            readiness="BLOCKED" if any_blocking_fail else "READY",
            assessment_coverage=me.COVERAGE_ASSESSED,
            evaluation_state=me.STATE_COMPLETE,
            conformance_verdict=me.VERDICT_FAIL if any_blocking_fail else me.VERDICT_PASS,
            reason_codes=[me.REQUIRED_RELATION_MISSING] if any_blocking_fail else [],
            phases=phase_blocks,
            counts={
                "blocking": sum(1 for g in selected if g.required and g.verdict == me.VERDICT_FAIL),
                "advisory": sum(1 for g in selected if not g.required and g.verdict == me.VERDICT_FAIL),
                "assumptions": len(self.scope.assumptions),
                "open_gaps": len(self.scope.open_gaps),
            },
            verification_coverage=dict(self.verification_summary),
        )
        return response

    def gaps(self, phase: str | None = None) -> dict[str, Any]:
        response = self._header("method_gaps")
        if not self.scope.resolved:
            response.update(blocking=[], advisory=[], counts={"violation": 0, "input-problem": 0})
            return response
        selected = self._filtered_gates(phase)
        blocking = [g.as_dict() for g in selected if g.required and g.verdict == me.VERDICT_FAIL]
        advisory = [g.as_dict() for g in selected if not g.required and g.verdict == me.VERDICT_FAIL]
        response.update(
            blocking=blocking,
            advisory=advisory,
            counts={
                "violation": sum(1 for g in blocking if g["evaluation_state"] == me.STATE_COMPLETE),
                "input-problem": sum(1 for g in blocking if g["evaluation_state"] != me.STATE_COMPLETE),
            },
        )
        return response

    def next_obligation(self, phase: str | None = None) -> dict[str, Any]:
        response = self._header("next_obligation")
        if not self.scope.resolved:
            response.update(next=None, reason=self._resolution().get("message", "domain not resolved"))
            return response
        selected = self._filtered_gates(phase)
        for gate in selected:
            if gate.required and gate.verdict == me.VERDICT_FAIL:
                response.update(
                    next={
                        "stage": gate.phase,
                        "gate": gate.gate_id,
                        "predicate": gate.predicate,
                        "kind": "violation" if gate.state == me.STATE_COMPLETE else "input-problem",
                        "subjects": [dict(s) for s in gate.subjects],
                        "diagnostics": list(gate.diagnostics),
                    },
                    reason="the first open blocking check in living-domain phase order",
                )
                return response
        response.update(next=None, reason="every required living-domain check passes or is not applicable")
        return response


def evaluate_domain(
    view: ModelView,
    domain_id: str,
    *,
    revision: me.RevisionIdentity,
) -> DomainEvaluation:
    """Evaluate one living shared-asset domain across applicable engineering Phases 1 to 10 and View Publication."""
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

    adapter = domain.as_increment_scope(declared_phases=LIVING_PHASES)
    gates: list[LivingGateResult] = []
    active_phases: list[str] = []

    # Phase 1: Concern framing
    if domain.concerns:
        active_phases.append("phase1_concernFraming")
        gates.append(_run_subject_check(
            view, adapter, gate_id="concernHasStakeholder", phase="phase1_concernFraming",
            check_id="stakeholderMember", subjects=domain.concerns, required=True,
        ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="concernFramedByViewpoint", phase="phase1_concernFraming",
            check_id="framedByViewpoint", subjects=domain.concerns, required=True,
        ))

    # Phase 2: Operational context
    contexts = [
        elem for elem in domain.elements
        if str(view.element(elem).get("@type") or "") == "PartUsage"
        and _safe_in_lineage(view, elem, "SystemContext")
    ]
    if contexts:
        active_phases.append("phase2_operationalContext")
        gates.append(_run_subject_check(
            view, adapter, gate_id="operationalContextHoldsSystemOfInterest", phase="phase2_operationalContext",
            check_id="contextSystemOfInterest", subjects=contexts, required=True,
        ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="storyBindsSubjectToSystemOfInterest", phase="phase2_operationalContext",
            check_id="storySubjectBound", subjects=contexts, required=True,
        ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="storyBindsActorsToContextParts", phase="phase2_operationalContext",
            check_id="storyActorsBound", subjects=contexts, required=True,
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
            check_id="featureDeltaOnly", subjects=characteristics, required=True,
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
            if cid == "subjectIsSystemOfInterest" and not domain.system_of_interest:
                continue
            gates.append(_run_subject_check(
                view, adapter, gate_id=gid, phase="phase4_needs", check_id=cid,
                subjects=domain.needs, required=req,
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
            if cid == "subjectIsSystemOfInterest" and not domain.system_of_interest:
                continue
            gates.append(_run_subject_check(
                view, adapter, gate_id=gid, phase="phase5_requirements", check_id=cid,
                subjects=domain.requirements, required=req,
            ))

    # Phase 6: Functional architecture (only when domain has performed/owned functions)
    try:
        functions = list(performed_system_functions(view, adapter)) if domain.system_of_interest else []
    except (IdentityNotFoundError, MethodSideInput):
        functions = []
    func_reqs = [
        r for r in domain.requirements
        if any(
            str(view.element(t).get("declaredName") or "") == "FunctionalRequirementCandidate"
            for t in view.index.typed_by(r)
        )
    ]
    try:
        arch_allocs = list(architecture_allocations_in_scope(view, adapter))
    except (IdentityNotFoundError, MethodSideInput):
        arch_allocs = []
    if functions:
        active_phases.append("phase6_functionalArchitecture")
        if func_reqs:
            gates.append(_run_subject_check(
                view, adapter, gate_id="functionalRequirementAllocatedToFunction",
                phase="phase6_functionalArchitecture", check_id="allocatedTo",
                subjects=func_reqs, required=True,
            ))
        if arch_allocs:
            gates.append(_run_subject_check(
                view, adapter, gate_id="functionalArchitectureAllocationValid",
                phase="phase6_functionalArchitecture", check_id="architectureAllocationValid",
                subjects=arch_allocs, required=True,
            ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="functionCarriesRequirement",
            phase="phase6_functionalArchitecture", check_id="receivesAllocation",
            subjects=functions, required=False,
        ))

    # Phase 7: Logical architecture
    try:
        logical_parts = list(
            structural_layer_parts(view, LOGICAL_ARCHITECTURE_ANCHOR, scope=domain.elements, leaves_only=True)
        )
    except (IdentityNotFoundError, MethodSideInput):
        logical_parts = []
    if logical_parts:
        active_phases.append("phase7_logicalArchitecture")
        if functions:
            gates.append(_run_subject_check(
                view, adapter, gate_id="functionAllocatedToLogicalElement",
                phase="phase7_logicalArchitecture", check_id="allocatedTo",
                subjects=functions, required=True,
            ))
        if arch_allocs:
            gates.append(_run_subject_check(
                view, adapter, gate_id="logicalArchitectureAllocationValid",
                phase="phase7_logicalArchitecture", check_id="architectureAllocationValid",
                subjects=arch_allocs, required=True,
            ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="logicalElementCarriesFunction",
            phase="phase7_logicalArchitecture", check_id="receivesAllocation",
            subjects=logical_parts, required=False,
        ))

    # Phase 8: Physical realization
    physical_parts: list[str] = []
    for anchor in (PHYSICAL_EE_REALIZATION_ANCHOR, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR):
        try:
            physical_parts.extend(structural_layer_parts(view, anchor, scope=domain.elements))
        except (IdentityNotFoundError, MethodSideInput):
            continue
    physical_parts = list(ordered(view, physical_parts))
    if physical_parts:
        active_phases.append("phase8_physicalRealization")
        if logical_parts:
            gates.append(_run_subject_check(
                view, adapter, gate_id="logicalElementAllocatedToPhysicalElement",
                phase="phase8_physicalRealization", check_id="allocatedTo",
                subjects=logical_parts, required=True,
            ))
        if arch_allocs:
            gates.append(_run_subject_check(
                view, adapter, gate_id="physicalArchitectureAllocationValid",
                phase="phase8_physicalRealization", check_id="architectureAllocationValid",
                subjects=arch_allocs, required=True,
            ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="physicalPartEarnsItsPlace",
            phase="phase8_physicalRealization", check_id="physicalPartNonOrphan",
            subjects=physical_parts, required=False,
        ))
        try:
            cn_lineage = compute_node_lineage(view)
            c_nodes = [p for p in physical_parts if view.index.typed_by(p) & cn_lineage]
        except (IdentityNotFoundError, MethodSideInput):
            c_nodes = []
        if c_nodes:
            gates.append(_run_subject_check(
                view, adapter, gate_id="computeNodeDeclaredInEERealization",
                phase="phase8_physicalRealization", check_id="computeNodeDeclaredInEERealization",
                subjects=c_nodes, required=True,
            ))
            gates.append(_run_subject_check(
                view, adapter, gate_id="computeNodeDeclaredOnce",
                phase="phase8_physicalRealization", check_id="computeNodeDeclaredOnce",
                subjects=c_nodes, required=True,
            ))
        try:
            domain_set = set(domain.elements)
            assignments = [a for a in software_to_node_assignments(view) if a in domain_set]
        except (IdentityNotFoundError, MethodSideInput):
            assignments = []
        if assignments:
            gates.append(_run_subject_check(
                view, adapter, gate_id="softwareToNodeAssignmentValid",
                phase="phase8_physicalRealization", check_id="softwareToNodeAssignmentValid",
                subjects=assignments, required=True,
            ))

    # Phase 10: Verification & Evidence
    if domain.requirements or domain.verification_cases:
        active_phases.append("phase10_vvEvidence")
        if domain.verification_cases:
            gates.append(_check_verification_case_verifies_any_requirement(view, domain.verification_cases))
            gates.append(_run_subject_check(
                view, adapter, gate_id="verificationCaseHasEvidenceRecordOrStatus",
                phase="phase10_vvEvidence", check_id="evidenceRecordOrStatus",
                subjects=domain.verification_cases, required=False,
            ))
        if domain.requirements:
            gates.append(_run_subject_check(
                view, adapter, gate_id="requirementVerifiedByVerificationCase",
                phase="phase10_vvEvidence", check_id="verifiedBy",
                subjects=domain.requirements, required=True,
            ))

    # View Publication (living PublishViews: no IncrementBaselineDecision!)
    if domain.views:
        active_phases.append("phase11_baseline")
        gates.append(_run_subject_check(
            view, adapter, gate_id="livingViewFramesConcern", phase="phase11_baseline",
            check_id="viewpointFramesConcern", subjects=domain.views, required=True,
        ))
        gates.append(_run_subject_check(
            view, adapter, gate_id="livingViewExposesContent", phase="phase11_baseline",
            check_id="exposesModelContent", subjects=domain.views, required=True,
        ))
        if domain.concerns:
            gates.append(_run_subject_check(
                view, adapter, gate_id="livingConcernAnsweredInDomain", phase="phase11_baseline",
                check_id="concernAnsweredInDomain", subjects=domain.concerns, required=False,
            ))

    return DomainEvaluation(
        domain_id=domain.domain_id,
        revision=revision,
        scope=domain,
        view=view,
        gates=tuple(gates),
        active_phases=tuple(active_phases),
        verification_summary=_domain_verification_summary(view, domain),
    )


# ---------------------------------------------------------------------------
# Product-Model Evaluation & SE->PM Readiness
# ---------------------------------------------------------------------------


def _outcome_to_gate(
    gate_id: str,
    predicate: str,
    outcome: me.PredicateOutcome,
    *,
    phase: str = "phase9_variabilityConfiguration",
    required: bool = True,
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
    return LivingGateResult(
        gate_id=gate_id,
        phase=phase,
        predicate=predicate,
        required=required,
        verdict=me.VERDICT_FAIL,
        coverage=me.COVERAGE_ASSESSED,
        state=me.STATE_COMPLETE if outcome.status == "violated" else me.STATE_INDETERMINATE,
        reason_codes=tuple(outcome.reason_codes or (me.REQUIRED_RELATION_MISSING,)),
        diagnostics=tuple(outcome.diagnostics),
        claim_boundary=PRODUCT_CLAIM_BOUNDARY,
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

    @property
    def evaluation_key(self) -> str:
        payload = {
            "scope_kind": "productModel",
            "product_id": self.product_id,
            "revision": _revision_dict(self.revision),
            "package": self.scope.product_package_id,
            "binding_mode": self.scope.binding_mode,
            "gate_verdicts": [(g.gate_id, g.verdict, g.state) for g in self.gates],
        }
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()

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
                verification_coverage=dict(self.verification_summary),
            )
            return response

        req_fails = [g for g in self.gates if g.required and g.verdict == me.VERDICT_FAIL]
        response.update(
            executable_contract_available=True,
            readiness="BLOCKED" if req_fails else "READY",
            assessment_coverage=me.COVERAGE_ASSESSED,
            evaluation_state=me.STATE_COMPLETE,
            conformance_verdict=me.VERDICT_FAIL if req_fails else me.VERDICT_PASS,
            reason_codes=[me.REQUIRED_RELATION_MISSING] if req_fails else [],
            gates={g.gate_id: g.verdict for g in self.gates},
            counts={
                "blocking": len(req_fails),
                "advisory": sum(1 for g in self.gates if not g.required and g.verdict == me.VERDICT_FAIL),
            },
            verification_coverage=dict(self.verification_summary),
        )
        return response

    def gaps(self) -> dict[str, Any]:
        response = self._header("method_gaps")
        if not self.scope.resolved:
            response.update(blocking=[], advisory=[], counts={"violation": 0, "input-problem": 0})
            return response
        blocking = [g.as_dict() for g in self.gates if g.required and g.verdict == me.VERDICT_FAIL]
        advisory = [g.as_dict() for g in self.gates if not g.required and g.verdict == me.VERDICT_FAIL]
        response.update(
            blocking=blocking,
            advisory=advisory,
            counts={
                "violation": sum(1 for g in blocking if g["evaluation_state"] == me.STATE_COMPLETE),
                "input-problem": sum(1 for g in blocking if g["evaluation_state"] != me.STATE_COMPLETE),
            },
        )
        return response

    def next_obligation(self) -> dict[str, Any]:
        response = self._header("next_obligation")
        if not self.scope.resolved:
            response.update(next=None, reason=self._resolution().get("message", "product model not resolved"))
            return response
        for gate in self.gates:
            if gate.required and gate.verdict == me.VERDICT_FAIL:
                response.update(
                    next={
                        "stage": gate.phase,
                        "gate": gate.gate_id,
                        "predicate": gate.predicate,
                        "kind": "violation" if gate.state == me.STATE_COMPLETE else "input-problem",
                        "diagnostics": list(gate.diagnostics),
                    },
                    reason="the first open blocking PLEML product-model check",
                )
                return response
        response.update(next=None, reason="every required PLEML product-model check passes")
        return response


def _product_verification_summary(
    view: ModelView, receipt_entry: Mapping[str, Any] | None
) -> dict[str, Any]:
    cfg = (receipt_entry or {}).get("configuration") or {}
    active_reqs = list(cfg.get("active_requirements") or ())
    active_vcs = list(cfg.get("active_verification_cases") or ())
    verified = 0
    for req_ref in active_reqs:
        req_id = req_ref.get("element_id") if isinstance(req_ref, Mapping) else str(req_ref)
        if req_id and req_id in view.index.by_id:
            if check_relation(view, "verifiedBy", req_id).hops:
                verified += 1
    return {
        "active_requirements_total": len(active_reqs),
        "active_requirements_verified": verified,
        "active_verification_cases_total": len(active_vcs),
    }


def evaluate_product(
    view: ModelView,
    product_id: str,
    *,
    revision: me.RevisionIdentity,
    receipts_dir: Path | None = RECEIPTS_DIR,
) -> ProductEvaluation:
    """Evaluate one configured product model against the three PLEML #MethodCheck rules and receipts."""
    product = resolve_product(view, product_id)
    receipts_index = _load_receipts_index(receipts_dir)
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

    gates = (
        _outcome_to_gate(
            "featureBindingsResolve",
            "featureBindingIntegrity",
            check_feature_binding_integrity(view),
        ),
        _outcome_to_gate(
            "productModelsMatchFcfgb",
            "productModelFcfgbParity",
            check_product_model_fcfgb_parity(view, product, receipts_index=receipts_index),
        ),
        _outcome_to_gate(
            "system2IsolatedFromSystem1",
            "system2Isolation",
            check_system2_isolation(view),
        ),
    )
    return ProductEvaluation(
        product_id=product.product_id,
        revision=revision,
        scope=product,
        view=view,
        gates=gates,
        receipt_entry=receipt_entry,
        verification_summary=_product_verification_summary(view, receipt_entry),
    )


def evaluate_pleml_integrity(
    view: ModelView,
    *,
    receipts_dir: Path | None = RECEIPTS_DIR,
) -> dict[str, Any]:
    """Run the three corpus-level PLEML #MethodCheck rules once for continuous CI reporting."""
    receipts_index = _load_receipts_index(receipts_dir)
    gates = (
        _outcome_to_gate(
            "featureBindingsResolve",
            "featureBindingIntegrity",
            check_feature_binding_integrity(view),
        ),
        _outcome_to_gate(
            "productModelsMatchFcfgb",
            "productModelFcfgbParity",
            check_product_model_fcfgb_parity(view, None, receipts_index=receipts_index),
        ),
        _outcome_to_gate(
            "system2IsolatedFromSystem1",
            "system2Isolation",
            check_system2_isolation(view),
        ),
    )
    return {
        "gates": {g.gate_id: g.as_dict() for g in gates},
        "blocking_failures": sum(1 for g in gates if g.required and g.verdict == me.VERDICT_FAIL),
        "claim_boundary": PRODUCT_CLAIM_BOUNDARY,
    }


def list_domains_status(
    view: ModelView, *, revision: me.RevisionIdentity
) -> dict[str, Any]:
    """Summary status of every living shared-asset domain at the bound revision."""
    domains = discover_domains(view)
    items = []
    for dom in domains:
        ev = evaluate_domain(view, dom.domain_id, revision=revision)
        st = ev.status()
        items.append({
            "id": dom.domain_id,
            "system_layer": dom.system_layer,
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
) -> dict[str, Any]:
    """Summary status of every configured product model at the bound revision."""
    products = discover_products(view)
    items = []
    for prod in products:
        ev = evaluate_product(view, prod.product_id, revision=revision, receipts_dir=receipts_dir)
        st = ev.status()
        pblock = st["product"]
        items.append({
            "id": prod.product_id,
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

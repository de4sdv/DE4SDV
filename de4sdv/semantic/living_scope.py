"""Living shared-asset domain and product-model scope discovery (ADR 0029).

Discovers and resolves the two living evaluation scopes introduced by ADR 0029
without requiring per-increment charters or ``expectedArtifacts`` lists:

- **Living shared-asset domains** (``DomainScope``): top-level packages whose
  source documents live under ``textual-notation-of-model/packages/shared-assets/<domain>/``.
  One domain scope owns every package under that ``lower-kebab-case`` folder
  and extracts its living assumptions, open gaps, concerns, needs,
  requirements (excluding ``EvidenceContract`` usages), verification cases,
  views, and structurally derived system of interest.
- **Configured product models** (``ProductScope``): documents under
  ``model-based-product-line-engineering/product-models/``. Each product scope
  binds to its PLEML ``#featureConfiguration`` via either PLEML ``FCFGB``
  metadata (unified product-model form) or its ``ProductModelProjectionName`` match
  (transitional legacy projection form).

All kernel and library lineage checks use ingestion-validated identity or
exact pinned ``(source, metatype, declaredName)`` identity (ADR 0011); source
paths come only from ``ModelView.sources``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

from de4sdv.sysml_api.errors import IdentityNotFoundError
from de4sdv.sysml_api.repository import reference_ids

from . import pleml_package
from .increment_scope import (
    IDENTITY_PROBLEM,
    PROBLEM_INVALID,
    PROBLEM_UNAVAILABLE,
    SCOPE_PROBLEM,
    IncrementScope,
    ModelView,
    ordered,
)
from .relation_checks import (
    LOGICAL_ARCHITECTURE_ANCHOR,
    PHYSICAL_EE_REALIZATION_ANCHOR,
    PHYSICAL_SOFTWARE_REALIZATION_ANCHOR,
    MethodSideInput,
    anchor_roots,
    is_non_integration_root,
    structural_logical_integration_roots,
    structural_physical_integration_roots,
)

#: Living shared-assets root under the textual model tree.
SHARED_ASSETS_PREFIX = "textual-notation-of-model/packages/shared-assets/"
#: Generated product-models root under MBPLE.
PRODUCT_MODELS_PREFIX = "model-based-product-line-engineering/product-models/"
#: PLEML feature-model and feature-configuration roots.
FEATURE_MODELS_PREFIX = "model-based-product-line-engineering/feature-models/"
FEATURE_CONFIGS_PREFIX = "model-based-product-line-engineering/feature-configurations/"
FEATURE_CONFIGS_FIXTURES_PREFIX = FEATURE_CONFIGS_PREFIX + "fixtures/"
#: System 2 engineering execution-environment feature model (isolated from System 1).
SYSTEM2_FEATURE_MODEL = "model-based-product-line-engineering/feature-models/engineering_execution_environments.sysml"
#: Domain holding reusable System 2 verification cases and testbench architectures.
VERIFICATION_DOMAIN_ID = "verification"

#: Exact pinned source files for kernel-internal / architecture definitions (ADR 0011).
PLEML_LIBRARY_PATH = pleml_package.LIBRARY_PATH.as_posix()
SYSTEM_CONTEXT_SOURCE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_operational_context.sysml"
REQUIREMENTS_KERNEL_SOURCE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_requirements_kernel.sysml"
EXECUTION_ENVIRONMENTS_SOURCE = "textual-notation-of-model/packages/architecture/execution_environments.sysml"
WORKFLOW_SOURCE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml"
#: Compatibility path constant for tests; integration roots are detected structurally (not by path or name).
VEHICLE_SYSTEM_SOURCE = "textual-notation-of-model/packages/shared-assets/vehicle/vehicle_system.sysml"

SYSTEM1_LAYER = "system1SDVProductLine"
SYSTEM2_LAYER = "system2EngineeringAndAssuranceSystem"

BINDING_MODE_FCFGB = "fcfgb"
BINDING_MODE_LEGACY = "legacy-projection"
BINDING_MODE_LEGACY_COMPOSITE = "legacy-composite"
BINDING_MODE_UNBOUND = "unbound"

_DOMAIN_ID = re.compile(r"\A[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z")
_PRODUCT_ID = re.compile(r"\A[A-Za-z][A-Za-z0-9_-]*\Z")
_PACKAGE_TYPES = ("Package", "LibraryPackage")

_ASSUMPTION_CLASS = "Assumption"
_GAP_CLASS = "Gap"
_NEED_CLASS = "Need"
_REQUIREMENT_CLASS = "Requirement"
_EVIDENCE_CONTRACT_CLASS = "EvidenceContract"
_PROBLEM_STATEMENT_CLASS = "ProblemStatement"
_PROJECTION_NAME_CLASS = "ProductModelProjectionName"
_DERIVED_VARIANT_BINDING_CLASS = "DerivedVariantBinding"
_DERIVED_VARIATION_CLASS = "DerivedVariation"


class DomainIdentifierError(ValueError):
    """The requested value is not a valid living shared-asset domain identifier."""


class ProductIdentifierError(ValueError):
    """The requested value is not a valid product-model or configuration identifier."""


def parse_domain_id(value: str) -> str:
    """Validate a ``lower-kebab-case`` living shared-asset domain identifier."""
    text = value.strip() if isinstance(value, str) else ""
    if not _DOMAIN_ID.fullmatch(text):
        raise DomainIdentifierError(
            f"{value!r} is not a domain identifier: expected lower-kebab-case "
            "(for example 'ee-vehicle-network', 'driving', or 'verification')"
        )
    return text


def parse_product_id(value: str) -> str:
    """Validate a product-model or feature-configuration identifier."""
    text = value.strip() if isinstance(value, str) else ""
    if not _PRODUCT_ID.fullmatch(text):
        raise ProductIdentifierError(
            f"{value!r} is not a product identifier: expected a product-model stem, "
            "part definition name, or feature-configuration name"
        )
    return text


def _normalize_source(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def domain_id_from_source(source: str) -> str | None:
    """Extract ``<domain>`` from ``textual-notation-of-model/packages/shared-assets/<domain>/...``."""
    norm = _normalize_source(source)
    if not norm.startswith(SHARED_ASSETS_PREFIX):
        return None
    rest = norm[len(SHARED_ASSETS_PREFIX):]
    parts = [part for part in rest.split("/") if part]
    if len(parts) < 2:
        return None
    candidate = parts[0]
    return candidate if _DOMAIN_ID.fullmatch(candidate) else None


def _package_contents(view: ModelView, package: str) -> list[str]:
    """Every element ``package`` owns through nested packages (same rule as increment_scope)."""
    found: list[str] = []
    seen: set[str] = set()
    pending = [package]
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        for member in view.index.owned_members(current):
            found.append(member)
            if str(view.element(member).get("@type")) in _PACKAGE_TYPES:
                pending.append(member)
    return found


def _package_descendants(view: ModelView, packages: Sequence[str]) -> tuple[str, ...]:
    """Every element owned at any depth under ``packages`` (full scope closure)."""
    found: list[str] = []
    seen: set[str] = set()
    pending = list(packages)
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        for member in view.index.owned_members(current):
            if member not in seen:
                found.append(member)
                pending.append(member)
    return ordered(view, found)


def _top_level_packages(view: ModelView) -> list[str]:
    """Every top-level Package/LibraryPackage in ``view`` (no owning package)."""
    found = []
    for kind in _PACKAGE_TYPES:
        for pkg in view.index.elements_of_type(kind):
            owner = view.index.owner_of(pkg)
            if owner is None or str(view.element(owner).get("@type")) not in _PACKAGE_TYPES:
                found.append(pkg)
    return list(ordered(view, found))


def _safe_in_lineage(view: ModelView, element_id: str, ontology_class: str) -> bool:
    try:
        return view.in_lineage(element_id, ontology_class)
    except IdentityNotFoundError:
        return False


# ---------------------------------------------------------------------------
# Pinned ADR 0011 identity helpers for kernel-internal / library definitions
# ---------------------------------------------------------------------------


def resolve_pinned_definition(
    view: ModelView,
    *,
    source_path: str,
    metatype: str,
    declared_name: str,
) -> str | None:
    """Resolve one exact definition by ``(source, @type, declaredName)`` (ADR 0011)."""
    target_src = _normalize_source(source_path)
    matches = [
        eid
        for eid in view.index.elements_of_type(metatype)
        if _normalize_source(view.source_of(eid)) == target_src
        and str(view.element(eid).get("declaredName") or view.element(eid).get("name") or "") == declared_name
    ]
    return matches[0] if len(matches) == 1 else None


def resolve_system_context_def(view: ModelView) -> str | None:
    """Resolve ``DE4SDV_OperationalContext::SystemContext`` by pinned source or workflow parameter typing."""
    pinned = resolve_pinned_definition(
        view,
        source_path=SYSTEM_CONTEXT_SOURCE,
        metatype="PartDefinition",
        declared_name="SystemContext",
    )
    if pinned is not None:
        return pinned
    # Fallback to SpecifyOperationalContext::operationalContext typing in the pinned workflow file.
    step = resolve_pinned_definition(
        view,
        source_path=WORKFLOW_SOURCE,
        metatype="ActionDefinition",
        declared_name="SpecifyOperationalContext",
    )
    if step is not None:
        param = view.index.feature(step, "operationalContext")
        if param is not None:
            typed = sorted(view.index.typed_by(param))
            if len(typed) == 1 and typed[0] in view.index.by_id:
                return typed[0]
    return None


def resolve_functional_requirement_def(view: ModelView) -> str | None:
    """Resolve ``DE4SDV_RequirementsKernel::FunctionalRequirementCandidate`` by pinned source or workflow typing."""
    pinned = resolve_pinned_definition(
        view,
        source_path=REQUIREMENTS_KERNEL_SOURCE,
        metatype="RequirementDefinition",
        declared_name="FunctionalRequirementCandidate",
    )
    if pinned is not None:
        return pinned
    # Fallback to DefineFunctionalArchitecture::functionalRequirements typing in the pinned workflow file.
    step = resolve_pinned_definition(
        view,
        source_path=WORKFLOW_SOURCE,
        metatype="ActionDefinition",
        declared_name="DefineFunctionalArchitecture",
    )
    if step is not None:
        param = view.index.feature(step, "functionalRequirements")
        if param is not None:
            typed = sorted(view.index.typed_by(param))
            if len(typed) == 1 and typed[0] in view.index.by_id:
                return typed[0]
    return None


def resolve_engineering_exec_env_def(view: ModelView) -> str | None:
    """Resolve ``DE4SDV_ExecutionEnvironments::EngineeringExecutionEnvironment`` by pinned source."""
    return resolve_pinned_definition(
        view,
        source_path=EXECUTION_ENVIRONMENTS_SOURCE,
        metatype="PartDefinition",
        declared_name="EngineeringExecutionEnvironment",
    )


def definition_supertype_closure(view: ModelView, definition_id: str) -> set[str]:
    """Transitive specialization/subclassification closure of a definition, including itself."""
    closure: set[str] = set()
    pending = [definition_id]
    while pending:
        current = pending.pop()
        if current in closure or current not in view.index.by_id:
            continue
        closure.add(current)
        for rel in view.index.owned_relationships(current, "Subclassification", "Specialization"):
            for key in ("general", "superclassifier"):
                for target in reference_ids(rel.get(key)):
                    if target not in closure:
                        pending.append(target)
    return closure


def in_definition_lineage(view: ModelView, element_id: str, target_def_id: str) -> bool:
    """True when ``element_id`` (a usage or definition) is typed by or specializes ``target_def_id``."""
    kind = str(view.element(element_id).get("@type") or "")
    if kind.endswith("Definition"):
        return target_def_id in definition_supertype_closure(view, element_id)
    for direct_type in view.index.typed_by(element_id):
        if target_def_id in definition_supertype_closure(view, direct_type):
            return True
    return False


def _context_system_of_interest(
    view: ModelView,
    elements: Sequence[str],
    closure: Sequence[str],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Derive system-of-interest usages and types structurally from SystemContext or layer-anchored roots."""
    from .method_checks import bound_targets, context_system_of_interest

    usages: list[str] = []
    types: list[str] = []
    seen_usages: set[str] = set()
    seen_types: set[str] = set()

    def record_usage(uid: str) -> None:
        if uid not in view.index.by_id:
            return
        kind = str(view.element(uid).get("@type") or "")
        if kind.endswith("Definition"):
            record_type(uid)
            return
        if uid not in seen_usages:
            seen_usages.add(uid)
            usages.append(uid)
        for tid in sorted(view.index.typed_by(uid)):
            record_type(tid)

    def record_type(tid: str) -> None:
        if tid in view.index.by_id and tid not in seen_types:
            seen_types.add(tid)
            types.append(tid)

    # 1. Pinned DE4SDV_OperationalContext::SystemContext lineage only (PartUsage and PartDefinition).
    sys_ctx_def = resolve_system_context_def(view)
    if sys_ctx_def is not None:
        for element in closure:
            kind = str(view.element(element).get("@type") or "")
            if kind not in {"PartUsage", "PartDefinition"}:
                continue
            if not in_definition_lineage(view, element, sys_ctx_def):
                continue
            _declared, systems = context_system_of_interest(view, element)
            for sys_feat in systems:
                record_usage(sys_feat)
                targets, _problems = bound_targets(view, sys_feat)
                for target in targets:
                    record_usage(target)

    # 2. Fallback when SystemContext is omitted lazily (ADR 0021): layer-anchored roots, structural
    #    logical/physical integration roots, and their in-domain specialized black-box <SoI>System
    #    supertypes (never external library bases or external actors). Only when no anchored or
    #    integration roots exist yet (functional-only domain) fall back to functional boundaries
    #    performing actions.
    if not usages and not types:
        closure_set = set(closure)
        fallback_roots: list[str] = []
        anchor_classes = (
            LOGICAL_ARCHITECTURE_ANCHOR,
            PHYSICAL_EE_REALIZATION_ANCHOR,
            PHYSICAL_SOFTWARE_REALIZATION_ANCHOR,
        )
        for anchor in anchor_classes:
            try:
                fallback_roots.extend(anchor_roots(view, anchor, scope=closure))
            except (IdentityNotFoundError, MethodSideInput):
                continue
        fallback_roots.extend(structural_logical_integration_roots(view, scope=closure))
        fallback_roots.extend(structural_physical_integration_roots(view, scope=closure))
        if not fallback_roots:
            perf_defs = [
                elem for elem in closure
                if str(view.element(elem).get("@type") or "") == "PartDefinition"
                and view.index.owned_members(elem, "PerformActionUsage")
                and not is_non_integration_root(view, elem)
                and not _safe_in_lineage(view, elem, "Stakeholder")
            ]
            specialized_perf_defs = [
                elem for elem in perf_defs
                if any(
                    sup != elem
                    and sup in closure_set
                    and str(view.element(sup).get("@type") or "") == "PartDefinition"
                    and not is_non_integration_root(view, sup)
                    and not _safe_in_lineage(view, sup, "Stakeholder")
                    for sup in definition_supertype_closure(view, elem)
                )
            ]
            fallback_roots.extend(specialized_perf_defs or perf_defs)

        def record_in_domain_supertypes(def_id: str) -> None:
            for sup_id in sorted(definition_supertype_closure(view, def_id)):
                if (
                    sup_id in closure_set
                    and str(view.element(sup_id).get("@type") or "") == "PartDefinition"
                    and not is_non_integration_root(view, sup_id)
                ):
                    record_type(sup_id)

        for root_id in ordered(view, fallback_roots):
            kind = str(view.element(root_id).get("@type") or "")
            if kind == "PartDefinition":
                record_type(root_id)
                record_in_domain_supertypes(root_id)
            elif kind == "PartUsage":
                record_usage(root_id)
                for tid in sorted(view.index.typed_by(root_id)):
                    record_in_domain_supertypes(tid)

    return tuple(usages), tuple(types)


@dataclass(frozen=True)
class DomainScope:
    """Resolved continuous-evaluation scope for one living shared-asset domain."""

    domain_id: str
    resolved: bool
    system_layer: str
    packages: tuple[str, ...] = ()
    source_files: tuple[str, ...] = ()
    elements: tuple[str, ...] = ()
    scope_closure: tuple[str, ...] = ()
    system_of_interest: tuple[str, ...] = ()
    system_of_interest_types: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    open_gaps: tuple[str, ...] = ()
    concerns: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    requirements: tuple[str, ...] = ()
    evidence_contracts: tuple[str, ...] = ()
    verification_cases: tuple[str, ...] = ()
    views: tuple[str, ...] = ()
    problems: Mapping[str, tuple[str, str]] = field(default_factory=dict)
    diagnostics: tuple[str, ...] = ()

    def as_increment_scope(self, *, declared_phases: tuple[str, ...] | None = None) -> IncrementScope:
        """Project this living domain onto an IncrementScope adapter for reusing method_checks."""
        return IncrementScope(
            increment_id=f"DOMAIN:{self.domain_id}",
            usage_id=None,
            definition_ids=(),
            package_id=self.packages[0] if self.packages else None,
            charters=(),
            declared_phases=declared_phases,
            scope_packages=self.packages,
            scope_elements=self.elements,
            own_elements=(),
            system_of_interest=self.system_of_interest,
            system_of_interest_types=self.system_of_interest_types,
            problems=dict(self.problems),
            diagnostics=self.diagnostics,
        )


def _build_domain_scope(view: ModelView, domain_id: str, packages: Sequence[str]) -> DomainScope:
    ordered_pkgs = ordered(view, packages)
    elements = ordered(view, [elem for pkg in ordered_pkgs for elem in _package_contents(view, pkg)])
    closure = _package_descendants(view, ordered_pkgs)
    sources = tuple(sorted({
        _normalize_source(view.source_of(item))
        for item in (*ordered_pkgs, *elements)
        if view.source_of(item)
    }))
    soi_usages, soi_types = _context_system_of_interest(view, elements, closure)

    assumptions: list[str] = []
    open_gaps: list[str] = []
    concerns: list[str] = []
    needs: list[str] = []
    requirements: list[str] = []
    evidence_contracts: list[str] = []
    verification_cases: list[str] = []
    views: list[str] = []

    pkg_set = set(ordered_pkgs)
    for elem in elements:
        kind = str(view.element(elem).get("@type") or "")
        if kind == "ItemUsage":
            if _safe_in_lineage(view, elem, _ASSUMPTION_CLASS):
                assumptions.append(elem)
            if _safe_in_lineage(view, elem, _GAP_CLASS):
                open_gaps.append(elem)
        elif kind == "ConcernUsage":
            concerns.append(elem)
        elif kind == "RequirementUsage":
            if _safe_in_lineage(view, elem, _NEED_CLASS):
                needs.append(elem)
            elif _safe_in_lineage(view, elem, _EVIDENCE_CONTRACT_CLASS):
                evidence_contracts.append(elem)
            elif (
                _safe_in_lineage(view, elem, _REQUIREMENT_CLASS)
                and not _safe_in_lineage(view, elem, _PROBLEM_STATEMENT_CLASS)
            ):
                requirements.append(elem)
        elif kind == "VerificationCaseUsage":
            verification_cases.append(elem)
        elif kind == "ViewUsage":
            owner = view.index.owner_of(elem)
            if owner in pkg_set or str(view.element(owner).get("@type")) in _PACKAGE_TYPES:
                views.append(elem)

    layer = SYSTEM2_LAYER if domain_id == VERIFICATION_DOMAIN_ID else SYSTEM1_LAYER
    return DomainScope(
        domain_id=domain_id,
        resolved=bool(ordered_pkgs),
        system_layer=layer,
        packages=ordered_pkgs,
        source_files=sources,
        elements=elements,
        scope_closure=closure,
        system_of_interest=soi_usages,
        system_of_interest_types=soi_types,
        assumptions=tuple(assumptions),
        open_gaps=tuple(open_gaps),
        concerns=tuple(concerns),
        needs=tuple(needs),
        requirements=tuple(requirements),
        evidence_contracts=tuple(evidence_contracts),
        verification_cases=tuple(verification_cases),
        views=tuple(views),
    )


def discover_domains(view: ModelView) -> tuple[DomainScope, ...]:
    """Discover every living shared-asset domain under ``packages/shared-assets/<domain>/``."""
    if not view.sources:
        return ()
    by_domain: dict[str, list[str]] = {}
    for pkg in _top_level_packages(view):
        domain_id = domain_id_from_source(view.source_of(pkg))
        if domain_id is not None:
            by_domain.setdefault(domain_id, []).append(pkg)
    return tuple(_build_domain_scope(view, did, by_domain[did]) for did in sorted(by_domain))


def resolve_domain(view: ModelView, domain_id: str) -> DomainScope:
    """Resolve one living shared-asset domain by its ``lower-kebab-case`` identifier."""
    identifier = parse_domain_id(domain_id)
    if not view.sources:
        detail = (
            "source provenance (export_documents) is unavailable in this evaluation view; "
            f"living shared-asset domain {identifier!r} cannot be resolved"
        )
        return DomainScope(
            domain_id=identifier,
            resolved=False,
            system_layer=SYSTEM2_LAYER if identifier == VERIFICATION_DOMAIN_ID else SYSTEM1_LAYER,
            problems={SCOPE_PROBLEM: (PROBLEM_UNAVAILABLE, detail)},
            diagnostics=(detail,),
        )
    packages = [
        pkg for pkg in _top_level_packages(view)
        if domain_id_from_source(view.source_of(pkg)) == identifier
    ]
    if not packages:
        detail = (
            f"no top-level package under {SHARED_ASSETS_PREFIX}{identifier}/ exists at this revision"
        )
        return DomainScope(
            domain_id=identifier,
            resolved=False,
            system_layer=SYSTEM2_LAYER if identifier == VERIFICATION_DOMAIN_ID else SYSTEM1_LAYER,
            problems={IDENTITY_PROBLEM: (PROBLEM_INVALID, detail)},
            diagnostics=(detail,),
        )
    return _build_domain_scope(view, identifier, packages)


# ---------------------------------------------------------------------------
# Product-model scopes (model-based-product-line-engineering/product-models/)
# ---------------------------------------------------------------------------


def _annotation_metadata_index(view: ModelView) -> dict[str, list[str]]:
    """Lazy reverse index of Annotation.annotatedElement -> attached MetadataUsage IDs."""
    cached = getattr(view, "_living_annotation_meta_index", None)
    if cached is not None:
        return cached
    index: dict[str, list[str]] = {}
    for ann_id in view.index.elements_of_type("Annotation"):
        ann = view.element(ann_id)
        targets = reference_ids(ann.get("annotatedElement"))
        if not targets:
            continue
        metas = [
            cid for cid in reference_ids(ann.get("ownedRelatedElement"))
            if str(view.element(cid).get("@type") or "") == "MetadataUsage"
        ]
        # Also handle MetadataUsage owning an Annotation (`about X` form).
        owner = view.index.owner_of(ann_id)
        if owner and str(view.element(owner).get("@type") or "") == "MetadataUsage":
            metas.append(owner)
        for target in targets:
            bucket = index.setdefault(target, [])
            for meta in metas:
                if meta not in bucket:
                    bucket.append(meta)
    setattr(view, "_living_annotation_meta_index", index)
    return index


def element_metadata_usages(view: ModelView, elem_id: str) -> list[str]:
    """Return all MetadataUsage IDs attached to ``elem_id`` via owned Annotation/OwningMembership or ``about``."""
    found: list[str] = []
    seen: set[str] = set()
    elem = view.element(elem_id)
    for rel_id in reference_ids(elem.get("ownedRelationship")):
        rel = view.element(rel_id)
        for child_id in reference_ids(rel.get("ownedRelatedElement")):
            if child_id in seen:
                continue
            if str(view.element(child_id).get("@type") or "") == "MetadataUsage":
                seen.add(child_id)
                found.append(child_id)
    for meta_id in _annotation_metadata_index(view).get(elem_id, ()):
        if meta_id not in seen:
            seen.add(meta_id)
            found.append(meta_id)
    return found


def _is_pleml_metadata(view: ModelView, meta_id: str, *accepted_names: str) -> bool:
    """True when ``meta_id`` is a MetadataUsage typed by one of ``accepted_names`` in the pinned PLEML library."""
    if str(view.element(meta_id).get("@type") or "") != "MetadataUsage":
        return False
    accepted = set(accepted_names)
    for tid in view.index.typed_by(meta_id):
        el = view.element(tid)
        names = {
            str(el.get(k))
            for k in ("declaredName", "name", "declaredShortName")
            if isinstance(el.get(k), str) and el.get(k)
        }
        if not (names & accepted):
            continue
        src = _normalize_source(view.source_of(tid))
        if not src or (src != PLEML_LIBRARY_PATH and not src.endswith("/PLEML.sysml")):
            continue
        owner = view.index.owner_of(tid)
        owner_el = view.element(owner) if owner else {}
        owner_names = {
            str(owner_el.get(k))
            for k in ("declaredShortName", "declaredName", "name")
            if isinstance(owner_el.get(k), str) and owner_el.get(k)
        }
        if owner_names & {"PLEML", "ProductLineEngineeringModelingLanguage"}:
            return True
    return False


def _feature_configurations(view: ModelView) -> dict[str, dict[str, Any]]:
    """Map configuration element_id -> metadata (declaredName, projection_name, source)."""
    found: dict[str, dict[str, Any]] = {}
    candidates = [
        *view.index.elements_of_type("OccurrenceUsage"),
        *view.index.elements_of_type("OccurrenceDefinition"),
    ]
    for elem_id in candidates:
        src = _normalize_source(view.source_of(elem_id))
        if not src.startswith(FEATURE_CONFIGS_PREFIX) or src.startswith(FEATURE_CONFIGS_FIXTURES_PREFIX):
            continue
        metas = element_metadata_usages(view, elem_id)
        if not any(is_pleml_feature_configuration(view, m) for m in metas):
            continue
        name = str(view.element(elem_id).get("declaredName") or view.element(elem_id).get("name") or "")
        proj_name = None
        for meta in metas:
            if _safe_in_lineage(view, meta, _PROJECTION_NAME_CLASS):
                vals = [
                    str(leaf.value)
                    for leaf in view.index.feature_values(meta, "partDefinitionName")
                    if leaf.kind == "string" and str(leaf.value or "").strip()
                ]
                if vals:
                    proj_name = vals[0]
        found[elem_id] = {
            "element_id": elem_id,
            "name": name,
            "projection_name": proj_name,
            "source": src,
        }
    return found


@dataclass(frozen=True)
class ProductScope:
    """Resolved continuous-evaluation scope for one product model under ``product-models/``."""

    product_id: str
    resolved: bool
    configuration_name: str | None = None
    configuration_id: str | None = None
    feature_model_name: str | None = None
    projection_name: str | None = None
    product_package_id: str | None = None
    product_package_name: str | None = None
    product_part_def_id: str | None = None
    product_part_def_name: str | None = None
    part_definition_names: tuple[str, ...] = ()
    source_file: str = ""
    binding_mode: str = BINDING_MODE_UNBOUND
    fcfgb_metadata_ids: tuple[str, ...] = ()
    elements: tuple[str, ...] = ()
    problems: Mapping[str, tuple[str, str]] = field(default_factory=dict)
    diagnostics: tuple[str, ...] = ()


def discover_products(view: ModelView) -> tuple[ProductScope, ...]:
    """Discover every product model under ``model-based-product-line-engineering/product-models/``."""
    if not view.sources:
        return ()

    configs = _feature_configurations(view)
    by_cfg_name = {info["name"]: info for info in configs.values() if info["name"]}
    by_proj_name = {
        info["projection_name"]: info for info in configs.values() if info["projection_name"]
    }

    by_source: dict[str, list[str]] = {}
    for eid, raw_src in view.sources.items():
        src = _normalize_source(raw_src)
        if src.startswith(PRODUCT_MODELS_PREFIX) and src.endswith(".sysml"):
            by_source.setdefault(src, []).append(eid)

    products: list[ProductScope] = []
    for src in sorted(by_source):
        doc_elements = ordered(view, by_source[src])
        stem = Path(src).stem
        root_namespaces = [
            e for e in doc_elements
            if str(view.element(e).get("@type") or "") == "Namespace"
            and view.index.owner_of(e) is None
        ]
        top_pkgs = [
            e for e in doc_elements
            if str(view.element(e).get("@type") or "") in _PACKAGE_TYPES
            and (
                view.index.owner_of(e) is None
                or str(view.element(view.index.owner_of(e)).get("@type") or "") not in _PACKAGE_TYPES
            )
        ]
        pkg = top_pkgs[0] if top_pkgs else None
        pkg_name = (
            str(view.element(pkg).get("declaredName") or view.element(pkg).get("name") or "")
            if pkg is not None
            else None
        )
        contents = ordered(view, _package_contents(view, pkg)) if pkg is not None else doc_elements

        # Check for PLEML FCFGB metadata on root namespace, package, or owned definitions.
        fcfgb_ids: list[str] = []
        fcfgb_cfg_name: str | None = None
        fcfgb_fm_name: str | None = None
        holders = [*root_namespaces, *([pkg] if pkg is not None else []), *contents]
        seen_fcfgb: set[str] = set()
        for holder in holders:
            for meta in element_metadata_usages(view, holder):
                if meta in seen_fcfgb:
                    continue
                if _is_pleml_metadata(view, meta, "FeatureConfigurationBinding", "FCFGB"):
                    seen_fcfgb.add(meta)
                    fcfgb_ids.append(meta)
                    cfg_vals = [
                        str(leaf.value)
                        for leaf in view.index.feature_values(meta, "featureConfiguration")
                        if leaf.kind == "string" and str(leaf.value or "").strip()
                    ]
                    fm_vals = [
                        str(leaf.value)
                        for leaf in view.index.feature_values(meta, "featureModel")
                        if leaf.kind == "string" and str(leaf.value or "").strip()
                    ]
                    if cfg_vals and fcfgb_cfg_name is None:
                        fcfgb_cfg_name = cfg_vals[0]
                    if fm_vals and fcfgb_fm_name is None:
                        fcfgb_fm_name = fm_vals[0]

        part_defs = [
            elem for elem in contents
            if str(view.element(elem).get("@type") or "") == "PartDefinition"
        ]
        if not pkg and not part_defs and not fcfgb_ids:
            continue

        all_pd_names = tuple(
            str(view.element(pd).get("declaredName") or view.element(pd).get("name") or "")
            for pd in part_defs
            if str(view.element(pd).get("declaredName") or view.element(pd).get("name") or "")
        )
        primary_pd = None
        for pd in part_defs:
            pd_name_cand = str(view.element(pd).get("declaredName") or view.element(pd).get("name") or "")
            if pd_name_cand in by_proj_name:
                primary_pd = pd
                break
        if primary_pd is None and part_defs:
            primary_pd = part_defs[0]
        pd_name = (
            str(view.element(primary_pd).get("declaredName") or view.element(primary_pd).get("name") or "")
            if primary_pd is not None
            else None
        )

        matched_cfg = None
        binding_mode = BINDING_MODE_UNBOUND
        if fcfgb_ids:
            binding_mode = BINDING_MODE_FCFGB
            if fcfgb_cfg_name and fcfgb_cfg_name in by_cfg_name:
                matched_cfg = by_cfg_name[fcfgb_cfg_name]
        elif pd_name and pd_name in by_proj_name:
            binding_mode = BINDING_MODE_LEGACY
            matched_cfg = by_proj_name[pd_name]
        elif primary_pd is not None:
            for member in view.index.owned_members(primary_pd):
                if str(view.element(member).get("@type") or "") != "PartUsage":
                    continue
                for tid in view.index.typed_by(member):
                    tname = str(view.element(tid).get("declaredName") or view.element(tid).get("name") or "")
                    if tname in by_proj_name:
                        binding_mode = BINDING_MODE_LEGACY_COMPOSITE
                        matched_cfg = by_proj_name[tname]
                        break
                if matched_cfg is not None:
                    break

        cfg_name = fcfgb_cfg_name or (matched_cfg["name"] if matched_cfg else None)
        cfg_id = matched_cfg["element_id"] if matched_cfg else None
        proj_name = matched_cfg["projection_name"] if matched_cfg and matched_cfg.get("projection_name") else None
        if proj_name is None and binding_mode == BINDING_MODE_FCFGB and pkg_name:
            if pkg_name.startswith("DE4SDV_") and pkg_name.endswith("ProductModel"):
                candidate = pkg_name[len("DE4SDV_") : -len("ProductModel")]
                if candidate and _PRODUCT_ID.fullmatch(candidate):
                    proj_name = candidate
        if proj_name is None and len(all_pd_names) == 1:
            proj_name = all_pd_names[0]

        products.append(
            ProductScope(
                product_id=stem,
                resolved=True,
                configuration_name=cfg_name,
                configuration_id=cfg_id,
                feature_model_name=fcfgb_fm_name,
                projection_name=proj_name,
                product_package_id=pkg,
                product_package_name=pkg_name,
                product_part_def_id=primary_pd,
                product_part_def_name=pd_name,
                part_definition_names=all_pd_names,
                source_file=src,
                binding_mode=binding_mode,
                fcfgb_metadata_ids=tuple(ordered(view, fcfgb_ids)),
                elements=contents,
            )
        )

    return tuple(sorted(products, key=lambda item: (item.product_id, item.source_file)))


def resolve_product(view: ModelView, product_id: str) -> ProductScope:
    """Resolve one product model by file stem, configuration name, projection name, part definition name, or package name."""
    identifier = parse_product_id(product_id)
    if not view.sources:
        detail = (
            "source provenance (export_documents) is unavailable in this evaluation view; "
            f"product model {identifier!r} cannot be resolved"
        )
        return ProductScope(
            product_id=identifier,
            resolved=False,
            problems={SCOPE_PROBLEM: (PROBLEM_UNAVAILABLE, detail)},
            diagnostics=(detail,),
        )
    all_products = discover_products(view)
    matches = [
        item for item in all_products
        if identifier in {
            item.product_id,
            item.configuration_name or "",
            item.projection_name or "",
            item.product_part_def_name or "",
            item.product_package_name or "",
            *item.part_definition_names,
        }
    ]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        non_composite = [item for item in matches if item.binding_mode != BINDING_MODE_LEGACY_COMPOSITE]
        if len(non_composite) == 1:
            return non_composite[0]
        names = ", ".join(item.product_id for item in matches)
        detail = f"ambiguous product identifier {identifier!r}: matches {names}"
        return ProductScope(
            product_id=identifier,
            resolved=False,
            problems={IDENTITY_PROBLEM: (PROBLEM_INVALID, detail)},
            diagnostics=(detail,),
        )
    detail = f"no product model matching {identifier!r} exists under {PRODUCT_MODELS_PREFIX} at this revision"
    return ProductScope(
        product_id=identifier,
        resolved=False,
        problems={IDENTITY_PROBLEM: (PROBLEM_INVALID, detail)},
        diagnostics=(detail,),
    )


def is_derived_variant_binding(view: ModelView, meta_id: str) -> bool:
    """True when ``meta_id`` is a validated DE4SDV ``DerivedVariantBinding`` metadata usage (ADR 0011)."""
    if str(view.element(meta_id).get("@type") or "") != "MetadataUsage":
        return False
    return _safe_in_lineage(view, meta_id, _DERIVED_VARIANT_BINDING_CLASS)


def is_derived_variation(view: ModelView, meta_id: str) -> bool:
    """True when ``meta_id`` is a validated DE4SDV ``DerivedVariation`` metadata usage (ADR 0011)."""
    if str(view.element(meta_id).get("@type") or "") != "MetadataUsage":
        return False
    return _safe_in_lineage(view, meta_id, _DERIVED_VARIATION_CLASS)


def is_pleml_feature(view: ModelView, meta_id: str) -> bool:
    """True when ``meta_id`` is a PLEML ``FeatureMetadata`` (short ``feature``) metadata usage."""
    return _is_pleml_metadata(view, meta_id, "FeatureMetadata", "feature")


def is_pleml_feature_binding(view: ModelView, meta_id: str) -> bool:
    """True when ``meta_id`` is a PLEML ``FeatureBinding`` (short ``FB``) metadata usage."""
    return _is_pleml_metadata(view, meta_id, "FeatureBinding", "FB")


def is_pleml_feature_tree(view: ModelView, meta_id: str) -> bool:
    """True when ``meta_id`` is a PLEML ``FeatureTreeMetadata`` (short ``featureTree``) metadata usage."""
    return _is_pleml_metadata(view, meta_id, "FeatureTreeMetadata", "featureTree")


def is_pleml_feature_model(view: ModelView, meta_id: str) -> bool:
    """True when ``meta_id`` is a PLEML ``FeatureModelMetadata`` (short ``featureModel``) metadata usage."""
    return _is_pleml_metadata(view, meta_id, "FeatureModelMetadata", "featureModel")


def is_pleml_feature_configuration(view: ModelView, meta_id: str) -> bool:
    """True when ``meta_id`` is a PLEML ``FeatureConfigurationMetadata`` (short ``featureConfiguration``) metadata usage."""
    return _is_pleml_metadata(view, meta_id, "FeatureConfigurationMetadata", "featureConfiguration")

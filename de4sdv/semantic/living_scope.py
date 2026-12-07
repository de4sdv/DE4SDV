"""Living shared-asset domain and product-model scope discovery (ADR 0029).

Discovers and resolves the two living evaluation scopes introduced by ADR 0029
without requiring per-increment charters or ``expectedArtifacts`` lists:

- **Living shared-asset domains** (``DomainScope``): top-level packages whose
  source documents live under ``textual-notation-of-model/packages/shared-assets/<domain>/``.
  One domain scope owns every package under that ``lower-kebab-case`` folder
  and extracts its living assumptions, open gaps, concerns, needs,
  requirements, verification cases, views, and structurally derived system of
  interest.
- **Configured product models** (``ProductScope``): top-level packages whose
  source documents live under ``model-based-product-line-engineering/product-models/``.
  Each product scope binds to its PLEML ``#featureConfiguration`` via either
  PLEML ``FCFGB`` metadata (unified Stage 5 form) or its
  ``ProductModelProjectionName`` match (dual-mode Stage 4 transition form).

All kernel lineage checks use ingestion-validated identity (ADR 0011); source
paths come only from ``ModelView.sources`` (populated by both full-model
exports and API revision bindings with ``export_documents``). When source
provenance is unavailable on a view, discovery records an explicit problem
rather than guessing from element names.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from de4sdv.sysml_api.errors import IdentityNotFoundError
from de4sdv.sysml_api.repository import reference_ids

from .increment_scope import (
    IDENTITY_PROBLEM,
    PROBLEM_INVALID,
    PROBLEM_UNAVAILABLE,
    SCOPE_PROBLEM,
    IncrementScope,
    ModelView,
    ordered,
)

#: Living shared-assets root under the textual model tree.
SHARED_ASSETS_PREFIX = "textual-notation-of-model/packages/shared-assets/"
#: Generated product-models root under MBPLE.
PRODUCT_MODELS_PREFIX = "model-based-product-line-engineering/product-models/"
#: PLEML feature-model and feature-configuration roots.
FEATURE_MODELS_PREFIX = "model-based-product-line-engineering/feature-models/"
FEATURE_CONFIGS_PREFIX = "model-based-product-line-engineering/feature-configurations/"
#: System 2 engineering execution-environment feature model (isolated from System 1).
SYSTEM2_FEATURE_MODEL = "model-based-product-line-engineering/feature-models/engineering_execution_environments.sysml"
#: Domain holding reusable System 2 verification cases and testbench architectures.
VERIFICATION_DOMAIN_ID = "verification"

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
_PROBLEM_STATEMENT_CLASS = "ProblemStatement"
_PROJECTION_NAME_CLASS = "ProductModelProjectionName"
_DERIVED_VARIANT_BINDING_CLASS = "DerivedVariantBinding"
_DERIVED_VARIATION_CLASS = "DerivedVariation"
_LOGICAL_ANCHOR = "LogicalArchitecture"
_PHYSICAL_EE_ANCHOR = "PhysicalEERealization"
_PHYSICAL_SW_ANCHOR = "PhysicalSoftwareRealization"
_CONTEXT_SYSTEM_OF_INTEREST = "systemOfInterest"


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


def _context_system_of_interest(view: ModelView, elements: Sequence[str]) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Derive system-of-interest usages and types structurally from SystemContext or layer-anchored roots."""
    usages: list[str] = []
    types: list[str] = []
    seen_usages: set[str] = set()
    seen_types: set[str] = set()

    def record_usage(uid: str) -> None:
        if uid not in seen_usages:
            seen_usages.add(uid)
            usages.append(uid)
        for tid in sorted(view.index.typed_by(uid)):
            if tid not in seen_types:
                seen_types.add(tid)
                types.append(tid)

    # 1. Any part redefining SystemContext::systemOfInterest in the domain.
    for element in elements:
        if str(view.element(element).get("@type")) != "PartUsage":
            continue
        for member in view.index.owned_members(element):
            if str(view.element(member).get("@type")) != "PartUsage":
                continue
            redefined = {
                str(target)
                for rel in view.index.owned_relationships(member, "Redefinition")
                for target in reference_ids(rel.get("redefinedFeature"))
            }
            redefined_names = {
                str(view.element(target).get("declaredName") or view.element(target).get("name") or "")
                for target in redefined
            }
            if _CONTEXT_SYSTEM_OF_INTEREST in redefined_names or (
                str(view.element(member).get("declaredName") or "") == _CONTEXT_SYSTEM_OF_INTEREST
            ):
                record_usage(member)
                for leaf in view.index.value_leaves(member):
                    if leaf.kind == "reference" and leaf.value:
                        record_usage(str(leaf.value))

    # 2. Fallback: layer-anchored root part usages (#LogicalArchitecture / #Physical*Realization).
    if not usages:
        anchor_classes = (_LOGICAL_ANCHOR, _PHYSICAL_EE_ANCHOR, _PHYSICAL_SW_ANCHOR)
        for element in elements:
            if str(view.element(element).get("@type")) != "PartUsage":
                continue
            metas = [
                m for m in view.index.owned_members(element)
                if str(view.element(m).get("@type")) == "MetadataUsage"
            ]
            if any(_safe_in_lineage(view, meta, anchor) for meta in metas for anchor in anchor_classes):
                record_usage(element)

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
    system_of_interest: tuple[str, ...] = ()
    system_of_interest_types: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    open_gaps: tuple[str, ...] = ()
    concerns: tuple[str, ...] = ()
    needs: tuple[str, ...] = ()
    requirements: tuple[str, ...] = ()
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
    sources = tuple(sorted({
        _normalize_source(view.source_of(item))
        for item in (*ordered_pkgs, *elements)
        if view.source_of(item)
    }))
    soi_usages, soi_types = _context_system_of_interest(view, elements)

    assumptions: list[str] = []
    open_gaps: list[str] = []
    concerns: list[str] = []
    needs: list[str] = []
    requirements: list[str] = []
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
        system_of_interest=soi_usages,
        system_of_interest_types=soi_types,
        assumptions=tuple(assumptions),
        open_gaps=tuple(open_gaps),
        concerns=tuple(concerns),
        needs=tuple(needs),
        requirements=tuple(requirements),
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


def element_metadata_usages(view: ModelView, elem_id: str) -> list[str]:
    """Return all MetadataUsage IDs attached to ``elem_id`` via Annotation or OwningMembership."""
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
    return found


def _metadata_type_names(view: ModelView, meta_id: str) -> set[str]:
    names: set[str] = set()
    for tid in view.index.typed_by(meta_id):
        el = view.element(tid)
        for key in ("declaredName", "name", "declaredShortName"):
            val = el.get(key)
            if isinstance(val, str) and val:
                names.add(val)
    return names


def _is_pleml_metadata(view: ModelView, meta_id: str, *accepted_names: str) -> bool:
    """True when ``meta_id`` is a MetadataUsage typed by one of ``accepted_names`` in the PLEML package."""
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
        owner = view.index.owner_of(tid)
        owner_name = (view.element(owner).get("declaredName") or view.element(owner).get("name")) if owner else ""
        src = _normalize_source(view.source_of(tid))
        if owner_name == "PLEML" or src.endswith("PLEML.sysml") or not src:
            return True
    return False


def _feature_configurations(view: ModelView) -> dict[str, dict[str, Any]]:
    """Map configuration element_id -> metadata (declaredName, projection_name, source)."""
    found: dict[str, dict[str, Any]] = {}
    proj_class_bound = True
    try:
        view.kernel_element(_PROJECTION_NAME_CLASS)
    except IdentityNotFoundError:
        proj_class_bound = False

    for elem_id in view.index.elements_of_type("OccurrenceUsage"):
        metas = element_metadata_usages(view, elem_id)
        is_cfg = any(is_pleml_feature_configuration(view, m) for m in metas)
        if not is_cfg:
            continue
        name = str(view.element(elem_id).get("declaredName") or view.element(elem_id).get("name") or "")
        proj_name = None
        for meta in metas:
            is_proj_meta = (
                (_safe_in_lineage(view, meta, _PROJECTION_NAME_CLASS) if proj_class_bound else False)
                or "ProductModelProjectionName" in _metadata_type_names(view, meta)
            )
            if is_proj_meta:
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
            "source": _normalize_source(view.source_of(elem_id)),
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
    product_package_id: str | None = None
    product_package_name: str | None = None
    product_part_def_id: str | None = None
    product_part_def_name: str | None = None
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

    # Group elements by product-model source document (supports both packaged FCFGB
    # product models and bare top-level PartDefinition legacy flat projections).
    by_source: dict[str, list[str]] = {}
    for eid, raw_src in view.sources.items():
        src = _normalize_source(raw_src)
        if src.startswith(PRODUCT_MODELS_PREFIX) and src.endswith(".sysml"):
            by_source.setdefault(src, []).append(eid)

    products: list[ProductScope] = []
    for src in sorted(by_source):
        doc_elements = ordered(view, by_source[src])
        stem = Path(src).stem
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

        # Check for PLEML FCFGB metadata on package, root namespace, or owned definitions.
        fcfgb_ids: list[str] = []
        fcfgb_cfg_name: str | None = None
        fcfgb_fm_name: str | None = None
        holders = ([pkg] if pkg is not None else []) + list(contents)
        for holder in holders:
            for meta in element_metadata_usages(view, holder):
                if _is_pleml_metadata(view, meta, "FeatureConfigurationBinding", "FCFGB"):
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
        if not pkg and not part_defs:
            continue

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
            # Transitional composite product model composing a generated projection part.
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

        products.append(
            ProductScope(
                product_id=stem,
                resolved=True,
                configuration_name=cfg_name,
                configuration_id=cfg_id,
                feature_model_name=fcfgb_fm_name,
                product_package_id=pkg,
                product_package_name=pkg_name,
                product_part_def_id=primary_pd,
                product_part_def_name=pd_name,
                source_file=src,
                binding_mode=binding_mode,
                fcfgb_metadata_ids=tuple(ordered(view, fcfgb_ids)),
                elements=contents,
            )
        )

    return tuple(sorted(products, key=lambda item: (item.product_id, item.source_file)))


def resolve_product(view: ModelView, product_id: str) -> ProductScope:
    """Resolve one product model by file stem, configuration name, part definition name, or package name."""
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
            item.product_part_def_name or "",
            item.product_package_name or "",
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
    """True when ``meta_id`` is a DE4SDV ``DerivedVariantBinding`` metadata usage."""
    if str(view.element(meta_id).get("@type") or "") != "MetadataUsage":
        return False
    if _safe_in_lineage(view, meta_id, _DERIVED_VARIANT_BINDING_CLASS):
        return True
    return _DERIVED_VARIANT_BINDING_CLASS in _metadata_type_names(view, meta_id)


def is_derived_variation(view: ModelView, meta_id: str) -> bool:
    """True when ``meta_id`` is a DE4SDV ``DerivedVariation`` metadata usage."""
    if str(view.element(meta_id).get("@type") or "") != "MetadataUsage":
        return False
    if _safe_in_lineage(view, meta_id, _DERIVED_VARIATION_CLASS):
        return True
    return _DERIVED_VARIATION_CLASS in _metadata_type_names(view, meta_id)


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

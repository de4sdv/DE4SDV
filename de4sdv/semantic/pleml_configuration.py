"""DE4SDV evaluation and derivation of PLEML feature configurations (ADR 0022).

PLEML defines feature models, feature configurations and constraints, but no
derivation, and the pinned serializer does not evaluate constraint bodies. This
module owns both semantics for DE4SDV. It reads serializer and API element
objects only (ADR 0011): no textual SysML is parsed, nothing is inferred from a
name alone, and anything outside the accepted shapes is refused.

Identity. A PLEML library element is recognised by its metatype, its declared
name and the serializer-recorded source document of the library; a kernel
definition by its metatype, declared name and the reviewed kernel document, or
by a validated binding. Never by a name alone or by a name in another document.
The production export's options and its element order change nothing: implied
relationships carry nothing authored, and document order comes from the ordered
ownership properties.

What one evaluation decides, per feature tree:

* the tree: every feature carries the ``#feature`` keyword and an explicit
  multiplicity; a feature that sibling features subset is a group whose
  multiplicity bounds the number of its selected members;
* every configuration: its settings (``[1]`` selected, ``[0]`` deselected),
  omitted optional features (deselected) and implied mandatory ones
  (selected); the bounds of every feature and group; that it owns only
  features; the Development binding time; the requires, XOR and implies
  constraints with the semantics the library documents;
* the feature bindings: one feature per shared-asset variant, every variant of
  a bound variation bound, one exactly-one group per variation, Development
  binding time, the projection owner, and no binding to a derived variant;
* the DE4SDV derivation rules: well-formedness, a total agreement of rules and
  pair exclusions over every source pair, and, for a valid configuration,
  exactly one matching rule per derived variation;
* with the governed scope, the admission authority (ADR 0014): whether each
  configuration is admitted, read from the correspondences of its features.
  Admission requires validity: an invalid configuration is never admitted.

Nested features. DE4SDV evaluates the documented semantics over every
feature of the tree; PLEML's expressions test direct suboccurrences only.
So the features-only rule, the binding time and the constraints apply at
any depth (docs/product-line-engineering/pleml-configuration-evaluation.md).

Nothing here executes a PLEML expression natively, qualifies anything or
grants authority: every report says ``native_expression_executed: false``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from itertools import product
from pathlib import PurePosixPath
from typing import Any, Iterable, Mapping, Sequence

from de4sdv.semantic import pleml_package
from de4sdv.sysml_api.product_line_scope import SCOPE_SOURCE
from de4sdv.sysml_api.repository import element_id, reference_ids

SCHEMA = "de4sdv.pleml-configuration-evaluation/v1"

# -- dependencies on the other steps (one place) ------------------------------------------
#
# The library is the pinned PLEML package of the production Sysand lock:
# ``pleml_package`` owns its path. The kernel metadata definitions come from step S2k: five
# plain metadata definitions of DE4SDV_ProductLineDerivation, each an
# ontology class of the same name that ``validate_ontology_bindings`` binds by
# metatype, declared name and the source file below. Only this block names
# them.

#: Serializer source label of the pinned PLEML library (Sysand ``=1.1.1``).
LIBRARY_SOURCE = pleml_package.LIBRARY_PATH.as_posix()
#: The reviewed kernel document declaring the derivation and projection metadata.
KERNEL_SOURCE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_product_line_derivation.sysml"
#: The reviewed kernel document declaring non-requirement RequirementDefinition classifiers (ADR 0011).
REQUIREMENTS_KERNEL_SOURCE = "textual-notation-of-model/packages/methods/de4sdv/de4sdv_requirements_kernel.sysml"
#: Kernel RequirementDefinition classifiers excluded from concrete leaf ``active_requirements``.
_EXCLUDED_REQUIREMENT_KERNEL_DEFS = frozenset({
    "StakeholderNeedCandidate",
    "ProblemStatement",
    "EvidenceContract",
    "AcceptanceCriterion",
})
#: Kernel ontology class aliases excluded from concrete leaf ``active_requirements``.
_EXCLUDED_REQUIREMENT_BINDING_KEYS = frozenset({
    "Need",
    "StakeholderNeedCandidate",
    "ProblemStatement",
    "EvidenceContract",
    "AcceptanceCriterion",
})
_NON_REQUIREMENT_SHORT_PREFIXES = ("NEED-", "N-")


@dataclass(frozen=True)
class KernelVocabulary:
    """The kernel metadata definitions the evaluator reads, by declared name, with their attributes.

    ``derived_variation``, ``derivation_rule`` and optional
    ``derived_variant_binding`` annotate dependencies (the client is the derived
    variation, the derived variant or a shared-asset element, the suppliers the
    source features, the premises or the derived variant); the others annotate a
    feature model, a configuration or a feature.
    """

    derived_variation: str
    derivation_rule: str
    projection: str
    projection_fields: tuple[tuple[str, str], ...]  # (kernel attribute, receipt key)
    projection_name: str
    projection_name_field: str
    unassigned_binding_time: str
    derived_variant_binding: str | None = None
    metatype: str = "MetadataDefinition"

    def definitions(self) -> dict[str, tuple[str, str, tuple[str, ...]]]:
        """Core roles -> (metatype, declared name, attribute names)."""
        return {
            "derived_variation": (self.metatype, self.derived_variation, ()),
            "derivation_rule": (self.metatype, self.derivation_rule, ()),
            "projection": (self.metatype, self.projection, tuple(field for field, _ in self.projection_fields)),
            "projection_name": (self.metatype, self.projection_name, (self.projection_name_field,)),
            "unassigned_binding_time": (self.metatype, self.unassigned_binding_time, ()),
        }

    def optional_definitions(self) -> dict[str, tuple[str, str, tuple[str, ...]]]:
        """Optional extension roles (ADR 0027) -> (metatype, declared name, attribute names)."""
        if not self.derived_variant_binding:
            return {}
        return {"derived_variant_binding": (self.metatype, self.derived_variant_binding, ())}

    def all_definitions(self) -> dict[str, tuple[str, str, tuple[str, ...]]]:
        """All recognised kernel roles (core + optional ADR 0027 extensions)."""
        return {**self.definitions(), **self.optional_definitions()}


KERNEL = KernelVocabulary(
    derived_variation="DerivedVariation",
    derivation_rule="DerivationRule",
    projection="ProductModelProjection",
    projection_fields=(("packageName", "package"), ("ownerName", "owner"), ("label", "label")),
    projection_name="ProductModelProjectionName",
    projection_name_field="partDefinitionName",
    unassigned_binding_time="UnassignedBindingTime",
    derived_variant_binding="DerivedVariantBinding",
)


def source_label_key(source: str) -> str:
    """Compare serializer labels only. File access still requires a checked relative path."""
    return PurePosixPath(source.replace("\\", "/")).as_posix()


def non_asset_source_keys(*configured: str | None) -> set[str]:
    """Configured labels supplement the pinned inputs; they never replace them."""
    labels = (LIBRARY_SOURCE, KERNEL_SOURCE, REQUIREMENTS_KERNEL_SOURCE, SCOPE_SOURCE, *configured)
    return {source_label_key(label) for label in labels if label is not None}


# -- reasons -----------------------------------------------------------------------------

#: Every rejection reason this module reports and its reason class, which a receipt records.
REASON_CLASSES: dict[str, str] = {
    "upper-bound": "upper-bound",
    "lower-bound": "lower-bound",
    "unknown-feature": "unknown-feature",
    "not-a-feature": "unknown-feature",
    "derived-variant-not-selectable": "derived-variant-not-selectable",
    "constraint": "constraint",
    "proxy-mismatch": "constraint",
    "pair-exclusion": "pair-exclusion",
    "derivation-no-rule": "derivation-no-rule",
    "derivation-ambiguous": "derivation-ambiguous",
    "binding-time": "binding-time",
    "orphan-selection": "selection-structure",
    "configuration-metadata": "configuration-metadata",
    "model-integrity": "model-integrity",
}

#: SysML v2 usage metatypes supported as variation points or optional [0..1] elements.
USAGE_KEYWORDS: dict[str, str] = {
    "PartUsage": "part",
    "RequirementUsage": "requirement",
    "ActionUsage": "action",
    "PerformActionUsage": "perform action",
    "OccurrenceUsage": "occurrence",
    "PortUsage": "port",
    "ItemUsage": "item",
    "AttributeUsage": "attribute",
}
_REQUIREMENT_KINDS = frozenset({"RequirementDefinition", "RequirementUsage"})
_REQUIREMENT_SHADOW_KINDS = frozenset({"RequirementUsage", "ConstraintUsage"})
_VERIFICATION_KINDS = frozenset({"VerificationCaseDefinition", "VerificationCaseUsage"})
_CONTAINER_DEF_KINDS = frozenset({"PartDefinition", "RequirementDefinition", "ActionDefinition",
                                  "OccurrenceDefinition", "ItemDefinition", "PortDefinition"})

LIFE_CYCLE = {"Development": 1, "Production": 2, "Operation": 3}
IDENTIFIER = re.compile(r"[A-Za-z_]\w*")

#: The governed-scope sets a correspondence may name, with the class each confers (ADR 0014). The
#: integration-mode alternatives confer ``admitted-alternative``. A derived realization corresponds to
#: its alternative, never to a feature.
SCOPE_SCHEMA = "de4sdv-aebs-product-line-scope-validation/v2"
SCOPE_CLASSES = (("common_core", "common"), ("reference_only", "reference-only"), ("deferred", "deferred"),
                 ("excluded_system2", "excluded"))
ADMISSIBLE = frozenset({"admitted-alternative", "common"})

_SPECIALIZATIONS = {"Subsetting", "Redefinition", "ReferenceSubsetting", "FeatureTyping",
                    "Subclassification", "Specialization"}
_SKIPPED = _SPECIALIZATIONS | {"Import", "NamespaceImport", "MembershipImport"}
_LITERALS = {"LiteralString": str, "LiteralBoolean": bool, "LiteralInteger": int}
_STRUCTURE = {"MultiplicityRange", "Documentation", "Comment"}


class PlemlShapeError(ValueError):
    """The element graph is missing, ambiguous or outside the accepted shapes (refused)."""


@dataclass(frozen=True)
class Multiplicity:
    lower: int
    upper: int | None

    def text(self) -> str:
        return f"[{self.lower}..{'*' if self.upper is None else self.upper}]"

    def to_dict(self) -> dict[str, Any]:
        return {"lower": self.lower, "upper": self.upper}


EXACTLY_ONE = Multiplicity(1, 1)
OPTIONAL = Multiplicity(0, 1)
NONE = Multiplicity(0, 0)


@dataclass(frozen=True)
class _Outside:
    """A referent outside the element set (pruned, or in the standard library)."""

    identifier: str


class _GovernedScope:
    """The governed product-line scope, the admission authority, as the production scope validator reads it."""

    def __init__(self, record: Mapping[str, Any], graph: "_Graph") -> None:
        if record.get("schema") != SCOPE_SCHEMA:
            raise PlemlShapeError("the governed scope is not a validated product-line scope record")
        self.source = str(record["scope_source"])
        self.classes: dict[str, tuple[str, str]] = {}
        sets = [("admitted-alternative", record["vehicle_platform_integration_mode"]["alternatives"])]
        sets += [(kind, record[key]) for key, kind in SCOPE_CLASSES]
        for kind, members in sets:
            for name, identifier in sorted(members.items()):
                if identifier in self.classes:
                    raise PlemlShapeError(f"the governed scope classifies {name} twice")
                if graph.sources.get(identifier) != self.source:
                    raise PlemlShapeError(f"governed-scope element {name} is not in {self.source}")
                self.classes[identifier] = (kind, name)
        self.derived = {identifier: name for name, identifier in record["derived_realization"].items()}
        self.common = dict(sorted(record["common_core"].items()))


# -- the element graph -------------------------------------------------------------------


class _Graph:
    """Indexes over one element set: identity, ownership, specializations and pruned references.

    Relationships the language implies (``isImplied``), other than memberships,
    stay out of the ownership and specialization indexes. They follow from the
    implicit specializations of KerML, carry nothing authored, and an export
    carries them or not depending on its options.

    Document order comes from the ordered ``ownedRelationship`` and
    ``ownedRelatedElement`` properties, never from the order of the element
    list: an API export lists elements in no document order.
    """

    def __init__(self, elements: Iterable[dict[str, Any]], sources: Mapping[str, str],
                 external_references: Iterable[Mapping[str, Any]] = ()) -> None:
        self.by_id: dict[str, dict[str, Any]] = {}
        listed: dict[str, int] = {}
        for index, element in enumerate(elements):
            identifier = element_id(element)
            if not identifier or not isinstance(element.get("@type"), str):
                raise PlemlShapeError("every element requires @id and @type")
            if identifier in self.by_id:
                raise PlemlShapeError(f"duplicate element identity {identifier}")
            self.by_id[identifier] = element
            listed[identifier] = index
        missing = sorted(identifier for identifier in self.by_id if identifier not in sources)
        if missing:
            raise PlemlShapeError(f"elements without a source document: {missing[:3]}")
        self.sources = {identifier: sources[identifier] for identifier in self.by_id}
        self.order = self._document_order(listed)
        self.external: dict[tuple[str, str], str] = {}
        for record in external_references:
            source, path, target = (record.get("source_element_id"), record.get("property_path"),
                                    record.get("target_id"))
            if isinstance(source, str) and isinstance(path, str) and isinstance(target, str):
                self.external[(source, path)] = target
        self.owned: dict[str, list[str]] = {}
        self.specializations: dict[str, list[str]] = {}
        for identifier, element in self.by_id.items():
            if element.get("isImplied") is True and not element["@type"].endswith("Membership"):
                continue
            owner = self.target(element, "owningRelatedElement")
            if owner is not None:
                self.owned.setdefault(owner, []).append(identifier)
            if element["@type"] in _SPECIALIZATIONS:
                specific = self.target(element, "specific") or self.target(element, "subclassifier") or owner
                if specific is not None:
                    self.specializations.setdefault(specific, []).append(identifier)
        for index in (self.owned, self.specializations):
            for items in index.values():
                items.sort(key=self.order.__getitem__)

    def _document_order(self, listed: Mapping[str, int]) -> dict[str, tuple[Any, ...]]:
        """Each element's position: its document and root, then its index under each owner.

        An element its owner does not list comes after the listed ones. The
        element list orders only the roots of a document.
        """
        index_of: dict[tuple[str, str], int] = {}
        for identifier, element in self.by_id.items():
            for key in ("ownedRelationship", "ownedRelatedElement"):
                value = element.get(key)
                for position, item in enumerate(reference_ids(value) if isinstance(value, list) else []):
                    index_of.setdefault((identifier, item), position)
        unlisted = len(self.by_id)
        order: dict[str, tuple[Any, ...]] = {}
        for start in self.by_id:
            chain: list[tuple[str, int]] = []
            current = start
            while current not in order:
                if any(item == current for item, _ in chain):
                    raise PlemlShapeError(f"the ownership of {current} is cyclic")
                element = self.by_id[current]
                container = element_id(element.get("owningRelationship"))
                if container not in self.by_id:
                    container = element_id(element.get("owningRelatedElement"))
                if container not in self.by_id:
                    order[current] = (self.sources[current], listed[current])
                    break
                chain.append((current, index_of.get((container, current), unlisted + listed[current])))
                current = container
            position = order[current]
            for item, index in reversed(chain):
                position = (*position, index)
                order[item] = position
        return order

    def kind(self, identifier: str) -> str:
        element = self.by_id.get(identifier)
        if element is None:
            raise PlemlShapeError(f"{identifier} is not in the element set")
        return str(element["@type"])

    def name(self, identifier: str | None) -> str | None:
        element = self.by_id.get(identifier or "") or {}
        value = element.get("declaredName") or element.get("name")
        return value if isinstance(value, str) else None

    def short_name(self, identifier: str) -> str | None:
        value = (self.by_id.get(identifier) or {}).get("declaredShortName")
        return value if isinstance(value, str) else None

    def label(self, identifier: str | None) -> str:
        return self.name(identifier) or str(identifier)

    def target(self, element: Mapping[str, Any], key: str) -> str | None:
        """The one referent of ``key``, in the set or recorded as pruned (``None`` when absent)."""
        value = element.get(key)
        if isinstance(value, list):
            ids = reference_ids(value)
            if len(ids) > 1:
                raise PlemlShapeError(f"{element.get('@id')}.{key} has {len(ids)} referents")
            return ids[0] if ids else self.external.get((str(element.get("@id")), f"{key}[0]"))
        if value is not None:
            return element_id(value)
        return self.external.get((str(element.get("@id")), key))

    def targets(self, element: Mapping[str, Any], key: str) -> list[str]:
        value = element.get(key)
        found = reference_ids(value) if isinstance(value, list) else (
            [element_id(value)] if isinstance(value, dict) and element_id(value) else [])
        prefix = f"{key}["
        found += [target for (source, path), target in self.external.items()
                  if source == element.get("@id") and (path == key or path.startswith(prefix))]
        return list(dict.fromkeys(item for item in found if item))

    def owner(self, identifier: str | None) -> str | None:
        relationship = element_id((self.by_id.get(identifier or "") or {}).get("owningRelationship"))
        if relationship is None or relationship not in self.by_id:
            return None
        return self.target(self.by_id[relationship], "owningRelatedElement")

    def owning_relationship_kind(self, identifier: str) -> str | None:
        relationship = element_id(self.by_id.get(identifier, {}).get("owningRelationship"))
        return self.by_id[relationship]["@type"] if relationship in self.by_id else None

    def obligation_context(self, identifier: str) -> bool:
        """An assumption, objective or verification reference cannot supply obligations."""
        seen: set[str] = set()
        current: str | None = identifier
        while current is not None and current in self.by_id and current not in seen:
            if self.kind(current) in {"Package", "LibraryPackage"}:
                break
            seen.add(current)
            relationship = element_id(self.by_id[current].get("owningRelationship"))
            if relationship in self.by_id:
                kind = self.kind(relationship)
                if kind in {"ObjectiveMembership", "RequirementVerificationMembership"}:
                    return False
                if kind == "RequirementConstraintMembership" and self.by_id[relationship].get("kind") == "assumption":
                    return False
            current = self.owner(current)
        return True

    def relationships(self, owner: str, *kinds: str) -> list[str]:
        """Relationships owned by ``owner`` in document order, optionally of the given metatypes."""
        return [item for item in self.owned.get(owner, []) if not kinds or self.by_id[item]["@type"] in kinds]

    def endpoints(self, dependency: str, primary: str, alias: str) -> list[str]:
        """One endpoint list of a dependency, whether the serializer emits it under one name or both."""
        element = self.by_id[dependency]
        first, second = self.targets(element, primary), self.targets(element, alias)
        if first and second and set(first) != set(second):
            raise PlemlShapeError(f"dependency {self.label(dependency)} has different {primary} and {alias} lists")
        return first or second

    def member_of(self, relationship: str) -> str | None:
        element = self.by_id[relationship]
        member = self.target(element, "memberElement")
        if member is None:
            owned = reference_ids(element.get("ownedRelatedElement"))
            member = owned[0] if len(owned) == 1 else None
        return member

    def members(self, owner: str, kind: str, *kinds: str, member_name: str | None = None) -> list[str]:
        """Members of ``owner`` through memberships of the given metatypes, in document order."""
        result = []
        for relationship in self.relationships(owner, kind, *kinds):
            if member_name is not None and self.by_id[relationship].get("memberName") != member_name:
                continue
            member = self.member_of(relationship)
            if member is None:
                raise PlemlShapeError(f"a membership of {self.label(owner)} has no member")
            result.append(member)
        return result

    def one_member(self, owner: str, kind: str, *, member_name: str | None = None, what: str) -> str:
        found = self.members(owner, kind, member_name=member_name)
        if len(found) != 1:
            raise PlemlShapeError(f"{what}: expected one, found {len(found)}")
        return found[0]

    def generals(self, specific: str, *kinds: str) -> list[str]:
        result = []
        for relationship in self.specializations.get(specific, []):
            element = self.by_id[relationship]
            if kinds and element["@type"] not in kinds:
                continue
            general = self.target(element, "general") or self.target(element, "superclassifier")
            if general is None:
                raise PlemlShapeError(f"{element['@type']} {relationship} of {self.label(specific)} has no general")
            result.append(general)
        return result

    def metadata_usages(self, annotated: str) -> list[str]:
        """Metadata usages owned by ``annotated`` (keyword form) or by an annotation of it."""
        found = [member for member in self.members(annotated, "OwningMembership")
                 if self.by_id.get(member, {}).get("@type") == "MetadataUsage"]
        for relationship in self.relationships(annotated, "Annotation"):
            found += [usage for usage in reference_ids(self.by_id[relationship].get("ownedRelatedElement"))
                      if self.by_id.get(usage, {}).get("@type") == "MetadataUsage"]
        return found

    # -- values ----------------------------------------------------------------------------

    def value_expression(self, owner: str) -> tuple[str, dict[str, Any]] | None:
        relationships = self.relationships(owner, "FeatureValue")
        if not relationships:
            return None
        if len(relationships) != 1:
            raise PlemlShapeError(f"{self.label(owner)} has {len(relationships)} feature values")
        expression = self.member_of(relationships[0])
        if expression is None or expression not in self.by_id:
            raise PlemlShapeError(f"the value of {self.label(owner)} has no expression in the set")
        return expression, self.by_id[relationships[0]]

    def referents(self, expression: str) -> list[str | _Outside]:
        """Referents of a reference, feature chain or ``(a, b, ...)`` sequence, in order."""
        kind = self.kind(expression)
        if kind == "FeatureReferenceExpression":
            memberships = self.relationships(expression, "Membership")
            if len(memberships) != 1:
                raise PlemlShapeError(f"reference expression {expression} has {len(memberships)} referents")
            target = self.target(self.by_id[memberships[0]], "memberElement")
            if target is None:
                raise PlemlShapeError(f"reference expression {expression} has no referent")
            return [target] if target in self.by_id else [_Outside(target)]
        if kind == "FeatureChainExpression":
            target = self.target(self.by_id[expression], "targetFeature")
            if target is None:
                memberships = self.relationships(expression, "Membership")
                if len(memberships) == 1:
                    target = self.target(self.by_id[memberships[0]], "memberElement")
            if target is None:
                chainings = self.relationships(expression, "FeatureChaining")
                if chainings:
                    target = self.target(self.by_id[chainings[-1]], "chainingFeature")
            if target is None:
                raise PlemlShapeError(f"feature chain expression {expression} has no target feature")
            return [target] if target in self.by_id else [_Outside(target)]
        if kind == "OperatorExpression" and self.by_id[expression].get("operator") == ",":
            result: list[str | _Outside] = []
            for parameter in self.members(expression, "ParameterMembership"):
                value = self.value_expression(parameter)
                if value is None:
                    raise PlemlShapeError(f"sequence parameter {parameter} has no value")
                result += self.referents(value[0])
            return result
        raise PlemlShapeError(f"unsupported value expression {kind} ({expression})")

    def enclosing_package(self, identifier: str) -> str | None:
        """The nearest owning Package or LibraryPackage of ``identifier``, or ``None``."""
        current = self.owner(identifier)
        seen: set[str] = set()
        while current is not None and current not in seen:
            seen.add(current)
            if self.by_id.get(current, {}).get("@type") in {"Package", "LibraryPackage"}:
                return current
            current = self.owner(current)
        return None

    def subject_targets(self, element: str) -> list[str]:
        """Subject element identities of a requirement or verification case (own or inherited).

        Reads ``SubjectMembership`` members on ``element``, its owning requirement
        chain, or its ``FeatureTyping`` definition, and resolves typed definitions,
        subsetted usages (plus their typed definitions), and ``FeatureValue``
        referents (plus their typed definitions) inside the element set.
        """
        found: list[str] = []

        def _expression_chain_referents(expression: str) -> list[str]:
            """Collect all in-set referents of a FeatureValue expression, including FeatureChainExpression prefixes."""
            refs: list[str] = []
            try:
                for item in self.referents(expression):
                    if isinstance(item, str) and item in self.by_id:
                        refs.append(item)
            except PlemlShapeError:
                pass
            if self.kind(expression) == "FeatureChainExpression":
                for parameter in self.members(expression, "ParameterMembership"):
                    val = self.value_expression(parameter)
                    if val is not None:
                        refs.extend(_expression_chain_referents(val[0]))
            return refs

        def _collect_from_subject_member(member: str) -> None:
            if member not in self.by_id:
                return
            found.append(member)
            candidates: list[str] = []
            for general in self.generals(member, "FeatureTyping", "Subsetting", "ReferenceSubsetting"):
                if general in self.by_id:
                    candidates.append(general)
            try:
                val = self.value_expression(member)
                if val is not None:
                    candidates.extend(_expression_chain_referents(val[0]))
            except PlemlShapeError:
                pass
            for target in candidates:
                found.append(target)
                # When a subject subsets or references a usage (e.g. ``subject s :> subUsage`` or
                # ``subject s = a.b``), also include that usage's typed definition so bindings on
                # the definition propagate cleanly to the requirement/verification case.
                for typing in self.generals(target, "FeatureTyping"):
                    if typing in self.by_id:
                        found.append(typing)

        current: str | None = element
        seen: set[str] = set()
        while current is not None and current not in seen:
            seen.add(current)
            members = self.members(current, "SubjectMembership")
            if members:
                for member in members:
                    _collect_from_subject_member(member)
                break
            # Inherit SubjectMembership transitively via FeatureTyping and Subclassification
            # (e.g. RequirementUsage : SubReqDef :> BaseReqDef).
            inherited_found = False
            lineage_queue = [
                g for g in self.generals(current, "FeatureTyping", "Subclassification")
                if g in self.by_id and g not in seen
            ]
            seen_lineage: set[str] = set()
            while lineage_queue:
                node = lineage_queue.pop(0)
                if node in seen_lineage or node not in self.by_id:
                    continue
                seen_lineage.add(node)
                t_members = self.members(node, "SubjectMembership")
                if t_members:
                    for member in t_members:
                        _collect_from_subject_member(member)
                    inherited_found = True
                    continue
                for sup in self.generals(node, "FeatureTyping", "Subclassification"):
                    if sup in self.by_id and sup not in seen_lineage:
                        lineage_queue.append(sup)
            if inherited_found:
                break
            parent = self.owner(current)
            if parent is None or self.by_id.get(parent, {}).get("@type") not in _REQUIREMENT_KINDS:
                break
            current = parent
        return list(dict.fromkeys(found))

    def _unwrap_feature_chain(self, feature_id: str) -> str:
        """Follow KerML ``FeatureChaining`` relationships to the last chaining feature, else ``feature_id``."""
        if feature_id not in self.by_id:
            return feature_id
        chainings = self.relationships(feature_id, "FeatureChaining")
        if not chainings:
            return feature_id
        chained: list[str] = []
        for rel_id in chainings:
            target = self.target(self.by_id[rel_id], "chainingFeature")
            if target is not None:
                chained.append(target)
        return chained[-1] if chained else feature_id

    def verified_requirements(self, verification_case: str) -> list[str]:
        """Requirements verified by ``verification_case`` (own or inherited via ``FeatureTyping``/``Subclassification``)."""
        targets: list[str] = []
        case_nodes: list[str] = []
        queue: list[str] = [verification_case]
        seen_cases: set[str] = set()
        while queue:
            node = queue.pop(0)
            if node in seen_cases or node not in self.by_id:
                continue
            seen_cases.add(node)
            case_nodes.append(node)
            for general in self.generals(node, "FeatureTyping", "Subclassification"):
                if general in self.by_id and general not in seen_cases:
                    queue.append(general)
        containers: list[str] = []
        for node in case_nodes:
            containers.append(node)
            containers.extend(self.members(node, "ObjectiveMembership"))
        for container in containers:
            for relationship in self.relationships(container, "RequirementVerificationMembership"):
                rel = self.by_id[relationship]
                candidate = self.target(rel, "verifiedRequirement") or self.member_of(relationship)
                if candidate is None or candidate not in self.by_id:
                    continue
                # Only the reference owned by `verify` wraps a target. A directly verified
                # usage keeps its own identity, even if it subsets another requirement.
                wrapper = (self.owning_relationship_kind(candidate) == "RequirementVerificationMembership"
                           or candidate in reference_ids(rel.get("ownedRelatedElement")))
                if self.kind(candidate) == "RequirementUsage" and not wrapper:
                    targets.append(candidate)
                    continue
                resolved: list[str] = []
                for general in self.generals(candidate, "ReferenceSubsetting", "Subsetting"):
                    target = self._unwrap_feature_chain(general)
                    if target in self.by_id and self.by_id[target].get("@type") in _REQUIREMENT_KINDS:
                        resolved.append(target)
                if resolved:
                    targets.extend(resolved)
                elif self.by_id[candidate].get("@type") in _REQUIREMENT_KINDS:
                    targets.append(candidate)
        return list(dict.fromkeys(targets))

    def value_referents(self, owner: str) -> list[str | _Outside]:
        value = self.value_expression(owner)
        return self.referents(value[0]) if value else []

    def literal(self, owner: str) -> Any:
        value = self.value_expression(owner)
        if value is None:
            raise PlemlShapeError(f"{self.label(owner)} has no value")
        element = self.by_id[value[0]]
        expected = _LITERALS.get(element["@type"])
        if expected is None or not isinstance(element.get("value"), expected):
            raise PlemlShapeError(f"{self.label(owner)} carries no literal value")
        return element["value"]

    def multiplicity(self, usage: str) -> Multiplicity | None:
        """The explicit ``[lower..upper]`` of a usage, order-independent over both serializer shapes."""
        ranges = [member for member in self.members(usage, "OwningMembership")
                  if self.by_id.get(member, {}).get("@type") == "MultiplicityRange"]
        if not ranges:
            return None
        if len(ranges) != 1:
            raise PlemlShapeError(f"{self.label(usage)} has {len(ranges)} multiplicity ranges")
        bounds: list[int | None] = []
        for bound in self.members(ranges[0], "OwningMembership"):
            if self.kind(bound) == "OperatorExpression" and self.by_id[bound].get("operator") == "..":
                for parameter in self.members(bound, "ParameterMembership"):
                    value = self.value_expression(parameter)
                    if value is None:
                        raise PlemlShapeError(f"a range bound of {self.label(usage)} has no value")
                    bounds.append(self._bound(value[0], usage))
            else:
                bounds.append(self._bound(bound, usage))
        integers = [bound for bound in bounds if bound is not None]
        infinities = len(bounds) - len(integers)
        if len(bounds) == 1:
            return Multiplicity(0, None) if infinities else Multiplicity(integers[0], integers[0])
        if len(bounds) == 2 and infinities == 1:
            return Multiplicity(integers[0], None)
        if len(bounds) == 2 and not infinities:
            return Multiplicity(min(integers), max(integers))
        raise PlemlShapeError(f"the multiplicity of {self.label(usage)} has an ambiguous bound set")

    def _bound(self, bound: str, usage: str) -> int | None:
        element = self.by_id.get(bound) or {}
        if element.get("@type") == "LiteralInfinity":
            return None
        if element.get("@type") == "LiteralInteger" and isinstance(element.get("value"), int) and element["value"] >= 0:
            return element["value"]
        raise PlemlShapeError(f"a multiplicity bound of {self.label(usage)} is no natural or infinity literal")


    def projection_roots(
        self, projections: Sequence[dict[str, Any]], excluded: set[str],
    ) -> list[tuple[str, dict[str, Any]]]:
        """Resolve each declared package and owner to exactly one shared definition."""
        wanted: dict[tuple[str, str], dict[str, Any]] = {}
        for projection in projections:
            package, owner = projection.get("package"), projection.get("owner")
            if not isinstance(package, str) or not package or not isinstance(owner, str) or not owner:
                raise PlemlShapeError("a projection root needs a package and an owner")
            if (package, owner) in wanted:
                raise PlemlShapeError(f"duplicate projection root {package}::{owner}")
            wanted[package, owner] = projection

        matches: dict[tuple[str, str], list[str]] = {key: [] for key in wanted}
        for eid, element in self.by_id.items():
            if element["@type"] not in _CONTAINER_DEF_KINDS or self.sources[eid] in excluded:
                continue
            parent = self.owner(eid)
            if parent is None or self.kind(parent) not in {"Package", "LibraryPackage"}:
                continue
            package, owner = self.name(parent), self.name(eid)
            if package and owner and self.sources[parent] not in excluded and (package, owner) in matches:
                matches[package, owner].append(eid)

        roots = []
        for (package, owner), ids in matches.items():
            if len(ids) != 1:
                raise PlemlShapeError(
                    f"projection root {package}::{owner} has {len(ids)} shared definitions; expected one"
                )
            roots.append((ids[0], wanted[package, owner]))
        return roots


def projection_root_metatypes(projections: Sequence[dict[str, Any]], payload: Mapping[str, Any],
                              *, scope_source: str | None = None) -> dict[str, str]:
    """Recover the writer's root keywords with the same identity check as evaluation."""
    graph = _Graph(payload["elements"], payload["element_sources"], payload.get("external_references") or ())
    protected = non_asset_source_keys(payload["library_source"], payload["kernel_source"], scope_source,
                                      *payload["model_sources"])
    excluded = {src for src in set(graph.sources.values()) if source_label_key(src) in protected}
    return {f"{proj['package']}::{proj['owner']}": graph.kind(eid)
            for eid, proj in graph.projection_roots(projections, excluded)}


# -- identity ----------------------------------------------------------------------------


class _Identity:
    """PLEML library and kernel elements by metatype, declared name and source document."""

    LIBRARY_DEFINITIONS = {
        "FeatureModelMetadata": "MetadataDefinition", "FeatureTreeMetadata": "MetadataDefinition",
        "FeatureMetadata": "MetadataDefinition", "FeatureConfigurationMetadata": "MetadataDefinition",
        "FeatureBinding": "MetadataDefinition", "FeatureConfigurationBinding": "MetadataDefinition",
        "FeatureModel": "OccurrenceDefinition", "FeatureConfiguration": "OccurrenceDefinition",
        "FeatureTree": "OccurrenceDefinition", "Feature": "OccurrenceDefinition",
        "FeatureOperand": "OccurrenceDefinition", "LifeCycleKind": "EnumerationDefinition",
        "RequiresConstraint": "ConstraintDefinition", "XORConstraint": "ConstraintDefinition",
        "ImpliesConstraint": "ConstraintDefinition",
    }
    CONSTRAINT_DEFINITIONS = {"requires": "RequiresConstraint", "xor": "XORConstraint", "implies": "ImpliesConstraint"}

    def __init__(self, graph: _Graph, library_source: str, kernel_source: str, vocabulary: KernelVocabulary,
                 kernel_bindings: Mapping[str, str] | None) -> None:
        self.graph = graph
        self.vocabulary = vocabulary
        self.library_source, self.kernel_source = library_source, kernel_source
        declared: dict[tuple[str, str], list[str]] = {}
        for identifier, element in graph.by_id.items():
            if graph.sources[identifier] == library_source and isinstance(element.get("declaredName"), str):
                declared.setdefault((element["@type"], element["declaredName"]), []).append(identifier)
        self.lib: dict[str, str] = {}
        for name, kind in self.LIBRARY_DEFINITIONS.items():
            found = declared.get((kind, name), [])
            if len(found) != 1:
                raise PlemlShapeError(f"the PLEML library ({library_source}) declares {len(found)} {kind} {name}")
            self.lib[name] = found[0]
        self.library_usages = {name: set(declared.get(("OccurrenceUsage", name), []))
                               for name in ("featureTrees", "featureConfigurations", "features", "featureModels")}
        self.binding_time = self._library_member("Feature", "bindingTime", "AttributeUsage")
        self.external_representation = self._optional_library_member("Feature", "externalRepresentation",
                                                                     "AttributeUsage")
        self.constraint_bases = {kind: self._library_member("Feature", f"{kind}Features", "AssertConstraintUsage")
                                 for kind in ("requires", "xor", "implies")}
        self.life_cycle = {literal: str(graph.name(literal))
                           for literal in graph.members(self.lib["LifeCycleKind"], "VariantMembership")
                           if graph.name(literal) in LIFE_CYCLE}
        if sorted(self.life_cycle.values()) != sorted(LIFE_CYCLE):
            raise PlemlShapeError("the library's LifeCycleKind literals are not Development, Production, Operation")
        constraints = graph.one_member(self.lib["FeatureConfiguration"], "FeatureMembership",
                                       member_name="featureConstraints",
                                       what="FeatureConfiguration::featureConstraints in the library")
        parameter = graph.one_member(constraints, "FeatureMembership", member_name="featureConfiguration",
                                     what="featureConstraints::featureConfiguration in the library")
        that = graph.value_referents(parameter)
        if len(that) != 1 or not isinstance(that[0], _Outside):
            raise PlemlShapeError("the library's own `featureConfiguration = that` is not one out-of-set referent")
        self.that = that[0].identifier
        self.metadata_names = {identifier: name for name, identifier in self.lib.items()}
        self.kernel: dict[str, str] = {}
        self.kernel_fields: dict[str, dict[str, str]] = {}
        for role, (kind, name, fields) in vocabulary.all_definitions().items():
            # Kernel identity is the validated binding only (ADR 0011): no name is matched here.
            identifier = (kernel_bindings or {}).get(name)
            if identifier is None:
                continue  # unbound: a model use of this definition is refused as a homonym
            if graph.kind(identifier) != kind:
                raise PlemlShapeError(f"the validated binding of {name} is a {graph.kind(identifier)}, not {kind}")
            self.kernel[role] = identifier
            self.metadata_names[identifier] = f"kernel:{role}"
            self.kernel_fields[role] = {}
            for field_name in fields:
                owned = [member for member in graph.members(identifier, "FeatureMembership")
                         if graph.name(member) == field_name]
                if len(owned) != 1:
                    raise PlemlShapeError(f"kernel definition {name} has {len(owned)} features named {field_name}")
                self.kernel_fields[role][field_name] = owned[0]
        self.excluded_requirement_defs: frozenset[str] = self._resolve_excluded_requirement_defs(kernel_bindings)

    def _resolve_excluded_requirement_defs(self, kernel_bindings: Mapping[str, str] | None) -> frozenset[str]:
        """RequirementDefinition specialization closure for Need, ProblemStatement, EvidenceContract,
        and AcceptanceCriterion via validated kernel bindings or pinned kernel source (ADR 0011)."""
        graph = self.graph
        roots: set[str] = set()
        if kernel_bindings:
            for key in _EXCLUDED_REQUIREMENT_BINDING_KEYS:
                bound_id = kernel_bindings.get(key)
                if bound_id and bound_id in graph.by_id and graph.kind(bound_id) == "RequirementDefinition":
                    roots.add(bound_id)
        for eid, elem in graph.by_id.items():
            if elem.get("@type") != "RequirementDefinition":
                continue
            src = source_label_key(graph.sources[eid])
            decl_name = elem.get("declaredName") or elem.get("name")
            if src == REQUIREMENTS_KERNEL_SOURCE and decl_name in _EXCLUDED_REQUIREMENT_KERNEL_DEFS:
                roots.add(eid)
            elif src.endswith("/SYSMOD.sysml") and decl_name == "ProblemStatement":
                roots.add(eid)
        if not roots:
            return frozenset()
        # Expand transitive specialization closure (subtypes of Need, ProblemStatement, EvidenceContract).
        closure: set[str] = set(roots)
        changed = True
        while changed:
            changed = False
            for eid, elem in graph.by_id.items():
                if eid in closure or elem.get("@type") != "RequirementDefinition":
                    continue
                if any(sup in closure for sup in graph.generals(eid, "Subclassification", "Specialization")):
                    closure.add(eid)
                    changed = True
        return frozenset(closure)

    def refuse_homonyms(self, model_sources: Sequence[str]) -> None:
        """A model usage typed by a same-named definition of another document is refused, never ignored."""
        graph = self.graph
        recognised = {name: identifier for name, identifier in self.lib.items() if name in self.LIBRARY_DEFINITIONS}
        definitions = self.vocabulary.all_definitions()
        for role, (_, name, _) in definitions.items():
            recognised.setdefault(name, self.kernel.get(role, ""))
        kernel_names = {name for _, name, _ in definitions.values()}
        for usage, element in graph.by_id.items():
            if graph.sources[usage] not in model_sources:
                continue
            for definition in graph.generals(usage, "FeatureTyping"):
                name = graph.name(definition)
                if name in recognised and definition != recognised[name]:
                    owner = "kernel" if name in kernel_names else "PLEML library"
                    raise PlemlShapeError(f"{graph.label(usage)} is typed by a homonym of the {owner} definition "
                                          f"{name} ({graph.sources.get(definition, 'outside the set')})")

    def refuse_about_metadata(self, model_sources: Sequence[str]) -> None:
        """Consumed metadata is read only where its annotated element owns it; ``about`` placement is refused."""
        graph = self.graph
        consumed = set(self.metadata_names)
        for usage, element in graph.by_id.items():
            if element["@type"] != "MetadataUsage" or graph.sources[usage] not in model_sources:
                continue
            definitions = [item for item in self.typings(usage) if item in consumed]
            if not definitions:
                continue
            name = graph.label(definitions[0])
            owner = graph.owner(usage)  # the element itself, or the annotated owner of a prefix annotation
            if owner is None:
                raise PlemlShapeError(f"{name} metadata usage {usage} has no owner among the evaluated elements")
            annotated = {graph.target(graph.by_id[relationship], "annotatedElement")
                         for relationship in graph.relationships(usage, "Annotation")}
            if annotated - {owner} or graph.kind(owner or "") in {"Package", "LibraryPackage", "Namespace"}:
                raise PlemlShapeError(f"{name} metadata is applied through an `about` annotation in "
                                      f"{graph.label(owner)}; apply it inside the body of the element it annotates")

    def _library_member(self, owner: str, name: str, kind: str) -> str:
        found = [member for member in self.graph.members(self.lib[owner], "FeatureMembership")
                 if self.graph.name(member) == name and self.graph.kind(member) == kind]
        if len(found) != 1:
            raise PlemlShapeError(f"the PLEML library declares {len(found)} {owner}::{name}")
        return found[0]

    def _optional_library_member(self, owner: str, name: str, kind: str) -> str | None:
        found = [member for member in self.graph.members(self.lib[owner], "FeatureMembership")
                 if self.graph.name(member) == name and self.graph.kind(member) == kind]
        if len(found) > 1:
            raise PlemlShapeError(f"the PLEML library declares {len(found)} {owner}::{name}")
        return found[0] if found else None

    def typings(self, usage: str) -> list[str]:
        return self.graph.generals(usage, "FeatureTyping")

    def metadata_kind(self, metadata: str) -> str:
        typings = self.typings(metadata)
        if len(typings) != 1:
            raise PlemlShapeError(f"metadata usage {metadata} has {len(typings)} types")
        return self.metadata_names.get(typings[0], f"other:{typings[0]}")

    def metadata_kinds(self, usage: str) -> list[str]:
        return [self.metadata_kind(metadata) for metadata in self.graph.metadata_usages(usage)]

    def is_typed(self, usage: str, role: str) -> bool:
        return self.kernel.get(role) is not None and self.kernel[role] in self.typings(usage)

    def record_fields(self, usage: str, role: str) -> tuple[dict[str, str], list[str]]:
        """(field name -> the usage's feature redefining it, the usage's other owned features)."""
        reverse = {feature: name for name, feature in self.kernel_fields.get(role, {}).items()}
        fields: dict[str, str] = {}
        others = []
        for member in self.graph.members(usage, "FeatureMembership"):
            redefined = [general for general in self.graph.generals(member, "Redefinition") if general in reverse]
            if len(redefined) > 1:
                raise PlemlShapeError(f"{self.graph.label(member)} redefines several kernel fields")
            if not redefined:
                others.append(member)
                continue
            name = reverse[redefined[0]]
            if name in fields:
                raise PlemlShapeError(f"{self.graph.label(usage)} sets {name} twice")
            fields[name] = member
        return fields, others


# -- the feature model -------------------------------------------------------------------


@dataclass
class _Feature:
    identifier: str
    name: str
    short_name: str | None
    owner: str  # the tree or an owning feature
    path: str
    multiplicity: Multiplicity
    order: tuple[Any, ...]
    group: str | None = None
    members: tuple[str, ...] = ()
    binding_time: str = "Development"
    binding_time_redefined: bool = False
    unassigned: bool = False
    external_representation: str | None = None
    is_authoritative: bool = True
    sub_tree_definition: str | None = None

    @property
    def is_group(self) -> bool:
        return bool(self.members)


@dataclass
class _Constraint:
    identifier: str
    kind: str  # requires | xor | implies
    short_name: str | None
    owner: str | None  # None when the tree root owns it
    operand_a: tuple[str, ...]
    operand_b: tuple[str, ...]
    pair_exclusion: bool = False


@dataclass
class _Derivation:
    identifier: str
    name: str | None
    short_name: str | None
    variation: str
    rules: list[dict[str, Any]] = field(default_factory=list)
    source_groups: list[str] = field(default_factory=list)

    @property
    def label(self) -> str:
        return self.short_name or self.name or self.identifier


class _FeatureModel:
    """One feature tree with its features, constraints, bindings, rules and integrity errors."""

    def __init__(self, identity: _Identity, model_sources: Sequence[str], tree: str, definition: str | None,
                 scope: _GovernedScope | None = None) -> None:
        self.identity = identity
        self.scope = scope
        self.graph = identity.graph
        self.model_sources = set(model_sources)
        # Retaining the requirements kernel for typing does not make its classifiers product assets.
        protected_keys = non_asset_source_keys(identity.library_source, identity.kernel_source,
                                               scope.source if scope is not None else None, *self.model_sources)
        self.non_asset_sources = {src for src in set(self.graph.sources.values())
                                  if source_label_key(src) in protected_keys}
        self.tree, self.definition = tree, definition
        self.features: dict[str, _Feature] = {}
        self.constraints: list[_Constraint] = []
        self.errors: list[str] = []
        self.consumed: set[str] = set()  # the dependencies this tree reads; evaluate() refuses any other
        # A definition has at most one usage in this tree, including nested compositions.
        self.family_usages: dict[str, str] = {}  # sub-tree definition -> local usage
        self.composed_tree_defs = self.family_usages.keys()
        self.declaring_tree: dict[str, str] = {}  # feature -> tree before composition
        self.sub_tree_sources: set[str] = set()
        self.connected_sources: set[str] = set()
        self.cross_tree_targets: set[str] = set()
        self.proxy_links: dict[str, tuple[str, str]] = {}  # proxy feature id -> (target tree id, target feature id)
        self.external_feature_paths: dict[str, str] = {}  # cross-tree feature id -> display path
        self.has_extended_features: bool = False
        for kind in identity.metadata_kinds(tree):
            if kind != "FeatureTreeMetadata":
                raise PlemlShapeError(f"unsupported metadata on the feature tree: {kind}")
        self._walk(tree, "", effective_owner=tree, order_prefix=())
        for feature in self.features.values():
            if feature.unassigned and feature.binding_time_redefined:
                raise PlemlShapeError(f"feature {feature.path} carries UnassignedBindingTime and redefines bindingTime")
        self._groups()
        self.projections = self._projections()
        self.projection = self.projections[0] if self.projections else None
        if len(self.projections) > 1:
            self.has_extended_features = True
        self.projection_root_ids: set[str] = set()
        self.projection_shadow_optional: set[str] = set()
        self.projection_reachable_defs: set[str] = set()
        self.ambiguous_projection_paths: dict[str, list[str]] = {}
        self.projection_ancestors: dict[str, tuple[str, ...]] = {}
        self.container_chains: dict[str, list[tuple[str, ...]]] = {}
        self.return_prefixes: dict[tuple[str, tuple[str, ...]], tuple[str, ...]] = {}
        self.entry_origins: set[str] = set()
        self.conditional_entries: set[str] = set()
        self.entry_witnesses: dict[tuple[str, tuple[str, ...]], set[str]] = {}
        dependencies = self._dependencies()
        local, foreign = self._activity_scope(dependencies)
        self.projection_reachability = self._build_projection_reachability(local, foreign)
        self.bindings, self.element_bindings = self._bindings(dependencies["binding"])
        self.derivations = self._derivations(dependencies["derived-variation"], dependencies["rule"])
        self.derived_variant_bindings = self._derived_variant_bindings(dependencies["derived-variant-binding"])
        self._classify_pair_exclusions()
        self.agreement = self._agreement()
        self._binding_integrity()
        self.correspondences = self._correspondences() if scope is not None else {}
        self.is_system2 = self._classify_system()

    def _classify_system(self) -> bool:
        """An excluded correspondence marks its declaring tree as System 2, not the whole composition."""
        engineering = {
            self.declaring_tree.get(client, client)
            for client, items in self.correspondences.items()
            if any(item["classification"] == "excluded" for item in items)
        }
        is_system2 = self.tree in engineering
        for definition, usage in self.family_usages.items():
            if (definition in engineering) != is_system2:
                raise PlemlShapeError(f"composed sub-tree {self.path(usage)} crosses the System 1 / System 2 boundary")
        return is_system2

    def path(self, feature: str | None) -> str | None:
        if feature in self.features:
            return self.features[feature].path
        if feature in self.external_feature_paths:
            return self.external_feature_paths[feature]
        return None

    def constraint_label(self, constraint: _Constraint) -> str:
        return constraint.short_name or self.graph.label(constraint.identifier)

    # -- tree ------------------------------------------------------------------------------

    def _walk(self, owner: str, prefix: str, *, effective_owner: str, order_prefix: tuple[Any, ...],
              active_defs: frozenset[str] = frozenset()) -> None:
        graph, identity = self.graph, self.identity
        is_root = owner == self.tree or owner in active_defs
        for relationship in graph.relationships(owner):
            kind = graph.kind(relationship)
            if kind in _SKIPPED:
                continue
            if kind == "Annotation":
                if not is_root:
                    for metadata in reference_ids(graph.by_id[relationship].get("ownedRelatedElement")):
                        self._feature_metadata(effective_owner, metadata)
                continue
            if not kind.endswith("Membership") and kind != "FeatureValue":
                raise PlemlShapeError(f"unsupported {kind} relationship of {graph.label(owner)} in the feature tree")
            member = graph.member_of(relationship)
            if member is None or member not in graph.by_id:
                raise PlemlShapeError(f"a membership of {graph.label(owner)} has no member in the set")
            member_kind = graph.kind(member)
            if member_kind in _STRUCTURE:
                continue
            if member_kind == "MetadataUsage":
                if not is_root:
                    self._feature_metadata(effective_owner, member)
                continue
            if kind == "FeatureValue":
                if is_root or not graph.by_id[relationship].get("isDefault") or member_kind != "NullExpression":
                    raise PlemlShapeError(f"{graph.label(owner)} has a value other than `default null`")
                continue
            if member_kind == "AssertConstraintUsage":
                constraint_owner = None if effective_owner == self.tree else effective_owner
                self.constraints.append(self._constraint(member, constraint_owner))
                continue
            if (member_kind in {"AttributeUsage", "ReferenceUsage"}
                    and identity.binding_time in graph.generals(member, "Redefinition")):
                if is_root:
                    raise PlemlShapeError("the feature tree redefines its binding time")
                self.features[effective_owner].binding_time = self._life_cycle(member)
                self.features[effective_owner].binding_time_redefined = True
                continue
            if (member_kind in {"AttributeUsage", "ReferenceUsage"} and identity.external_representation is not None
                    and identity.external_representation in graph.generals(member, "Redefinition")):
                if is_root:
                    raise PlemlShapeError("the feature tree redefines externalRepresentation")
                value = graph.literal(member)
                if not isinstance(value, str):
                    raise PlemlShapeError(f"externalRepresentation of {graph.label(owner)} must be a string literal")
                cleaned = value.strip()
                if cleaned:
                    self.features[effective_owner].external_representation = cleaned
                    self.features[effective_owner].is_authoritative = False
                    self.has_extended_features = True
                continue
            if kind != "FeatureMembership" or member_kind not in {"OccurrenceUsage", "PartUsage"}:
                raise PlemlShapeError(f"unsupported {member_kind} {graph.label(member)} in the feature tree")
            member_metadata = identity.metadata_kinds(member)
            is_composed_subtree = "FeatureTreeMetadata" in member_metadata
            if not is_composed_subtree and "FeatureMetadata" not in member_metadata:
                raise PlemlShapeError(f"tree occurrence {graph.label(member)} lacks the #feature keyword")
            name = graph.name(member)
            multiplicity = graph.multiplicity(member)
            if not name or multiplicity is None:
                raise PlemlShapeError(f"tree feature {graph.label(member)} needs a name and an explicit multiplicity")
            path = f"{prefix}.{name}" if prefix else name
            if any(item.path == path for item in self.features.values()):
                raise PlemlShapeError(f"duplicate feature path {path}")
            member_order = (*order_prefix, *graph.order[member])
            # The effective owner is a usage when we walk the body of a typed sub-tree.
            self.declaring_tree[member] = self.declaring_tree.get(owner, owner)
            if is_composed_subtree:
                allowed_lib = {identity.lib["Feature"], identity.lib["FeatureTree"]}
                non_lib = [typing for typing in identity.typings(member) if typing not in allowed_lib]
                sub_defs = [typing for typing in non_lib if "FeatureTreeMetadata" in identity.metadata_kinds(typing)
                            and graph.kind(typing).endswith("Definition")]
                if len(non_lib) != 1 or len(sub_defs) != 1:
                    raise PlemlShapeError(f"composed sub-tree {path} must be typed by one #featureTree definition")
                sub_def = sub_defs[0]
                if graph.sources[sub_def] not in self.model_sources:
                    raise PlemlShapeError(f"composed sub-tree {path} is outside the evaluated model documents")
                if sub_def == self.tree or sub_def in active_defs:
                    raise PlemlShapeError(f"composed sub-tree {path} forms a cycle with {graph.label(sub_def)}")
                if sub_def in self.composed_tree_defs:
                    raise PlemlShapeError(f"sub-tree definition {graph.label(sub_def)} is composed more than once "
                                          f"in {graph.label(self.tree)}")
                self.family_usages[sub_def] = member
                self.sub_tree_sources.add(graph.sources[sub_def])
                self.has_extended_features = True
                self.features[member] = _Feature(member, name, graph.short_name(member), effective_owner, path,
                                                 multiplicity, member_order, sub_tree_definition=sub_def)
                # Inspect relationships owned directly on the composed sub-tree usage (bindingTime,
                # constraints, unsupported members) before walking its typed definition body.
                self._walk(member, path, effective_owner=member, order_prefix=member_order, active_defs=active_defs)
                self._walk(sub_def, path, effective_owner=member, order_prefix=member_order,
                           active_defs=active_defs | {sub_def})
                continue
            for typing in identity.typings(member):
                if typing != identity.lib["Feature"]:
                    raise PlemlShapeError(f"tree feature {path} is typed by {graph.label(typing)}; a PLEML feature is "
                                          "typed by the library's Feature only, never by a product-line "
                                          "characteristic")
            self.features[member] = _Feature(member, name, graph.short_name(member), effective_owner, path,
                                             multiplicity, member_order)
            self._walk(member, path, effective_owner=member, order_prefix=order_prefix, active_defs=active_defs)

    def _feature_metadata(self, feature: str, metadata: str) -> None:
        kind = self.identity.metadata_kind(metadata)
        if kind == "kernel:unassigned_binding_time":
            self.features[feature].unassigned = True
        elif kind not in {"FeatureMetadata", "FeatureTreeMetadata"}:
            raise PlemlShapeError(f"unsupported metadata on feature {self.graph.label(feature)}: {kind}")

    def _life_cycle(self, attribute: str) -> str:
        referents = self.graph.value_referents(attribute)
        if len(referents) != 1 or referents[0] not in self.identity.life_cycle:
            raise PlemlShapeError(f"binding time {attribute} is not one LifeCycleKind literal of the library")
        return self.identity.life_cycle[referents[0]]  # type: ignore[index]

    def _groups(self) -> None:
        graph = self.graph
        library_bases = set().union(*self.identity.library_usages.values())
        for feature in self.features.values():
            for general in graph.generals(feature.identifier, "Subsetting"):
                if general in self.features:
                    if feature.group is not None:
                        raise PlemlShapeError(f"feature {feature.path} subsets more than one tree feature")
                    feature.group = general
                elif general not in library_bases:
                    raise PlemlShapeError(f"feature {feature.path} subsets {graph.label(general)}, outside its tree")
            if graph.generals(feature.identifier, "Redefinition", "ReferenceSubsetting"):
                raise PlemlShapeError(f"tree feature {feature.path} redefines a feature; only settings redefine")
        members: dict[str, list[str]] = {}
        for feature in self.features.values():
            if feature.group is None:
                continue
            parent = self.features[feature.group]
            if parent.owner != feature.owner:
                raise PlemlShapeError(f"group member {feature.path} is not a sibling of its group {parent.path}")
            if feature.multiplicity != OPTIONAL:
                raise PlemlShapeError(f"group member {feature.path} is {feature.multiplicity.text()}, not [0..1]")
            members.setdefault(parent.identifier, []).append(feature.identifier)
        for parent, items in members.items():
            self.features[parent].members = tuple(sorted(items, key=lambda item: self.features[item].order))
        for feature in self.features.values():
            if feature.group is not None and feature.is_group:
                raise PlemlShapeError(f"{feature.path} is a group member and a group (nested specialization)")

    def _constraint(self, usage: str, owner: str | None) -> _Constraint:
        graph, identity = self.graph, self.identity
        generals = graph.generals(usage, "Redefinition", "Subsetting")
        kinds = [kind for kind, base in identity.constraint_bases.items() if base in generals]
        if len(kinds) != 1 or len(generals) != 1:
            raise PlemlShapeError(f"constraint {graph.label(usage)} must subset or redefine exactly one of the "
                                  "requiresFeatures, xorFeatures and impliesFeatures bases")
        kind = kinds[0]
        allowed_types = {identity.lib[identity.CONSTRAINT_DEFINITIONS[kind]]}
        if not set(identity.typings(usage)) <= allowed_types:
            raise PlemlShapeError(f"constraint {graph.label(usage)} is typed other than by its library definition")
        parameter = graph.one_member(usage, "FeatureMembership", member_name="constrainedFeatures",
                                     what=f"constrainedFeatures of constraint {graph.label(usage)}")
        value = graph.value_expression(parameter)
        if value is None or graph.kind(value[0]) != "ConstructorExpression":
            raise PlemlShapeError(f"constraint {graph.label(usage)} does not construct a FeatureOperand")
        constructor = value[0]
        instantiated = [graph.target(graph.by_id[item], "memberElement")
                        for item in graph.relationships(constructor, "Membership")]
        if instantiated != [identity.lib["FeatureOperand"]]:
            raise PlemlShapeError(f"constraint {graph.label(usage)} does not instantiate the library's FeatureOperand")
        result = graph.one_member(constructor, "ReturnParameterMembership", what=f"result of {graph.label(usage)}")
        operands: dict[str, tuple[str, ...]] = {}
        for operand in ("operandA", "operandB"):
            argument = graph.one_member(result, "ParameterMembership", member_name=operand,
                                        what=f"{operand} of constraint {graph.label(usage)}")
            resolved = []
            for referent in graph.value_referents(argument):
                if isinstance(referent, _Outside):
                    if referent.identifier != identity.that or operand != "operandA" or owner is None:
                        raise PlemlShapeError(f"constraint {graph.label(usage)} references "
                                              f"{referent.identifier}, outside the set")
                    resolved.append(owner)
                else:
                    resolved.append(referent)
            operands[operand] = tuple(resolved)
        if kind in {"requires", "xor"}:
            if owner is None or operands["operandA"] != (owner,):
                raise PlemlShapeError(f"{kind} constraint {graph.label(usage)}: operand A must be its owner (that)")
            if not operands["operandB"]:
                raise PlemlShapeError(f"{kind} constraint {graph.label(usage)} names no feature in operand B")
        return _Constraint(usage, kind, graph.short_name(usage), owner, operands["operandA"], operands["operandB"])

    def resolve_cross_tree(self, all_models: Sequence["_FeatureModel"]) -> None:
        """Resolve cross-tree constraint operands and proxy features, enforcing isolation and co-evaluation."""
        graph = self.graph
        feature_owner: dict[str, tuple[_FeatureModel, _Feature]] = {}
        authoritative_index: dict[str, tuple[_FeatureModel, _Feature] | None] = {}

        def _index_key(key: str, entry: tuple[_FeatureModel, _Feature]) -> None:
            if key not in authoritative_index:
                authoritative_index[key] = entry
            elif authoritative_index[key] != entry:
                authoritative_index[key] = None  # ambiguous duplicate lookup key

        for other in all_models:
            tree_name = graph.name(other.tree)
            tree_short = graph.short_name(other.tree)
            sub_tree_prefixes = [
                (feat.path, graph.name(feat.sub_tree_definition), graph.short_name(feat.sub_tree_definition))
                for feat in other.features.values()
                if feat.sub_tree_definition is not None
            ]
            for fid, feat in other.features.items():
                feature_owner.setdefault(fid, (other, feat))
                if not feat.is_authoritative:
                    continue
                if feat.short_name:
                    _index_key(feat.short_name, (other, feat))
                if tree_short:
                    _index_key(f"{tree_short}::{feat.path}", (other, feat))
                if tree_name:
                    _index_key(f"{tree_name}::{feat.path}", (other, feat))
                for sub_path, sub_name, sub_short in sub_tree_prefixes:
                    if feat.path.startswith(f"{sub_path}."):
                        rel = feat.path[len(sub_path) + 1:]
                        if sub_short:
                            _index_key(f"{sub_short}::{rel}", (other, feat))
                        if sub_name:
                            _index_key(f"{sub_name}::{rel}", (other, feat))

        for constraint in self.constraints:
            for fid in (*constraint.operand_a, *constraint.operand_b):
                if fid in self.features:
                    continue
                found = feature_owner.get(fid)
                if found is None:
                    raise PlemlShapeError(f"constraint {self.constraint_label(constraint)} references "
                                          f"{graph.label(fid)}, which is no feature of its tree")
                other_model, other_feat = found
                if self.scope is not None and self.is_system2 != other_model.is_system2:
                    raise PlemlShapeError(f"cross-tree constraint {self.constraint_label(constraint)} crosses the "
                                          "System 1 / System 2 boundary")
                # Uncomposed separate trees cannot co-evaluate inside one #featureConfiguration;
                # compose participating System 1 sub-trees under one root #featureTree instead.
                raise PlemlShapeError(
                    f"cross-tree constraint {self.constraint_label(constraint)} targets feature "
                    f"{other_feat.path} in separate uncomposed tree {graph.label(other_model.tree)}; "
                    "compose System 1 sub-trees under one root #featureTree to co-evaluate constraints"
                )

        for feat in self.features.values():
            if feat.is_authoritative or not feat.external_representation:
                continue
            if feat.external_representation not in authoritative_index:
                continue
            target = authoritative_index[feat.external_representation]
            if target is None:
                raise PlemlShapeError(
                    f"proxy feature {feat.path} externalRepresentation {feat.external_representation!r} "
                    "is ambiguous across multiple authoritative features"
                )
            other_model, other_feat = target
            if self.scope is not None and self.is_system2 != other_model.is_system2:
                raise PlemlShapeError(f"proxy feature {feat.path} crosses the System 1 / System 2 boundary")
            if other_model is not self:
                raise PlemlShapeError(
                    f"proxy feature {feat.path} references authoritative feature {other_feat.path} in "
                    f"separate uncomposed tree {graph.label(other_model.tree)}; compose System 1 sub-trees "
                    "under one root #featureTree to enforce proxy consistency"
                )
            self.proxy_links[feat.identifier] = (other_model.tree, other_feat.identifier)

    # -- metadata, bindings, rules ---------------------------------------------------------

    def _kernel_records(self, owner: str, role: str) -> list[str]:
        identity = self.identity
        return [usage for usage in self.graph.metadata_usages(owner) if identity.is_typed(usage, role)]

    def _projections(self) -> list[dict[str, Any]]:
        if self.definition is None:
            return []
        records = self._kernel_records(self.definition, "projection")
        projections: list[dict[str, Any]] = []
        for record in records:
            fields, others = self.identity.record_fields(record, "projection")
            if others:
                raise PlemlShapeError("the projection metadata owns features outside its definition")
            projection = {}
            for attribute, key in self.identity.vocabulary.projection_fields:
                if attribute not in fields:
                    raise PlemlShapeError(f"the projection metadata lacks {attribute}")
                projection[key] = self.graph.literal(fields[attribute])
            projections.append(projection)
        return projections

    def _activity_scope(
        self, dependencies: dict[str, list[tuple[str, list[str], list[str]]]],
    ) -> tuple[set[str], set[str]]:
        """Partition controlled entries before constructing any applicability paths."""
        local: set[str] = set()
        controlled: set[str] = set()
        for role in ("binding", "derived-variation"):
            for _, clients, suppliers in dependencies[role]:
                entries = {self.variation_of(client) or client for client in clients}
                controlled.update(entries)
                if all(s in self.features for s in suppliers):
                    local.update(entries)
        for _, clients, suppliers in dependencies["derived-variant-binding"]:
            controlled.update(clients)
            if all(self.variation_of(s) in local for s in suppliers):
                local.update(clients)
        # An entry can also be controlled here through a composed tree.
        self.controlled_variations = {i for i in controlled if self.graph.by_id.get(i, {}).get("isVariation") is True}
        return local, controlled - local

    def _activity_generals(self, eid: str) -> Iterable[str]:
        """Use the same typing dependencies for applicability and for its provenance."""
        graph = self.graph
        kind = graph.kind(eid)
        if kind in USAGE_KEYWORDS or kind in {"VerificationCaseUsage", "ReferenceUsage"}:
            generals = graph.generals(eid, "FeatureTyping", "Subsetting", "ReferenceSubsetting")
        elif kind in _CONTAINER_DEF_KINDS or kind == "VerificationCaseDefinition":
            generals = graph.generals(eid, "Subclassification", "Specialization")
        else:
            return
        for general in generals:
            if general in graph.by_id and graph.sources[general] not in self.model_sources:
                yield general

    def _activity_dependents(self) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
        """Keep activity references separate from ownership, including variant membership."""
        graph = self.graph
        dependents: dict[str, set[str]] = {}
        owned: dict[str, set[str]] = {}
        for eid in graph.by_id:
            if graph.sources[eid] in self.non_asset_sources:
                continue
            kind = graph.kind(eid)
            if kind not in USAGE_KEYWORDS and kind not in _CONTAINER_DEF_KINDS and kind != "ReferenceUsage":
                continue
            if not graph.obligation_context(eid):
                continue
            for general in self._activity_generals(eid):
                dependents.setdefault(general, set()).add(eid)
            owner = graph.owner(eid)
            if owner in graph.by_id and graph.kind(owner) not in {"Package", "LibraryPackage"}:
                owned.setdefault(owner, set()).add(eid)
            if kind in _REQUIREMENT_KINDS:
                for subject in graph.subject_targets(eid):
                    dependents.setdefault(subject, set()).add(eid)
        return dependents, owned

    def _container_types(self, eid: str) -> Iterable[str]:
        """Definitions whose members this usage or definition can supply."""
        graph = self.graph
        kind = graph.kind(eid)
        if kind in USAGE_KEYWORDS:
            generals = graph.generals(eid, "FeatureTyping")
        elif kind in _CONTAINER_DEF_KINDS:
            generals = graph.generals(eid, "Subclassification", "Specialization")
        else:
            return
        for general in generals:
            if (general in graph.by_id and graph.sources[general] not in self.non_asset_sources
                    and graph.kind(general) in _CONTAINER_DEF_KINDS):
                yield general

    def _build_projection_reachability(
        self, local: set[str], foreign: set[str],
    ) -> dict[str, tuple[dict[str, Any], tuple[str, ...], str, tuple[str, ...]]]:
        """Map shared-asset element IDs reachable under declared projection roots to (projection, path, kind, kinds)."""
        graph = self.graph
        variations = self.controlled_variations & local
        reachable: dict[str, tuple[dict[str, Any], tuple[str, ...], str, tuple[str, ...]]] = {}
        dependents, owned = self._activity_dependents()

        def closure(seeds: set[str], *links: dict[str, set[str]], blocked: set[str]) -> set[str]:
            reached = set(seeds)
            pending = list(seeds)
            while pending:
                current = pending.pop()
                for index in links:
                    for dependent in index.get(current, ()):
                        if dependent not in reached and dependent not in blocked:
                            reached.add(dependent)
                            pending.append(dependent)
            return reached

        # A foreign binding excludes its whole body as a source of independent
        # entries. A local dependency cannot supply that body. Only a retained
        # walk through the enclosing slot can supply one of its members.
        foreign_body = closure(foreign, owned, blocked=local)
        origins = closure(local, dependents, blocked=foreign_body)
        foreign = closure(foreign, dependents, owned, blocked=local)
        foreign.difference_update(origins)
        supplied: list[str] = []
        routes: list[tuple[str, tuple[str, ...]]] = []

        def feedback_sources(chain: tuple[str, ...]) -> set[str]:
            """Find suppliers that a foreign section of this walk would feed back into."""
            required: set[str] = set()
            prefix: set[str] | None = None
            for entry in chain:
                if entry in origins:
                    # Any origin along the prefix can justify the next step.
                    # A local origin needs no supplier from another walk.
                    needs = origin_sources[entry]
                    prefix = needs.copy() if prefix is None else prefix & needs
                if entry in initially_foreign and prefix is not None:
                    required.update(prefix)
            return required

        def eligible(target: str, chain: tuple[str, ...]) -> bool:
            # A variant ends a writable path, not its local provenance.
            return target not in foreign or not origins.isdisjoint(chain)

        def record_supply(target: str, chain: tuple[str, ...], *, via_require: bool = False) -> None:
            # A return to a possible supplier cannot displace that supplier
            # or start a new walk. It can still offer an alternative path
            # when a different, active supplier grounds the observer.
            path = (*chain, target)
            if chain in supplementary:
                # On a return path, prove the caller before crossing each
                # `require`. The referenced usage can supply the caller's
                # subject through its type, even if the usage itself is not
                # a known supplier. Owned members and types stay in the body
                # that settles together under the same proof.
                # Ownership and a reference can give the same element path.
                # Its guards are prefixes of that path. Proving the longer
                # one also proves the shorter, so keep the shorter alternative
                # for this member and its descendants in either visit order.
                prefix = chain if via_require else supplementary[chain]
                supplementary[path] = min(prefix, supplementary.get(path, prefix), key=len)
            elif target in feedback_sources(path):
                supplementary[path] = chain
            else:
                supplied.append(target)

        def record_container_chain(target: str, chain: tuple[str, ...], *, via_require: bool = False) -> None:
            if chain:
                record_supply(target, chain, via_require=via_require)
                routes.append((target, chain))

        def walk_independent_entries() -> set[str]:
            # Discover entries, not individual leaves. The same forward walk
            # must supply a requirement and its descendants on every route,
            # including direct ownership outside the projection.
            incoming: dict[str, list[str]] = {}
            entries: set[str] = set()
            for eid in graph.by_id:
                if graph.sources[eid] in self.non_asset_sources:
                    continue
                kind = graph.kind(eid)
                if kind not in USAGE_KEYWORDS and kind not in _CONTAINER_DEF_KINDS:
                    continue
                for general in self._container_types(eid):
                    incoming.setdefault(general, []).append(eid)
                # A usage or specialization can add members that its locally
                # controlled type does not own. Keep its enclosing prefix.
                if (kind in _REQUIREMENT_KINDS or eid in origins) and graph.obligation_context(eid):
                    entries.add(eid)

            # A nested entry inherits its entire enclosing context, including
            # usages of a part type and specializations of its definition.
            # Stop at an earlier entry: it supplies this route by walking down.
            # Neither a cycle nor an excluded typing starts a new path.
            def prefixes(eid: str, seen: frozenset[str]) -> Iterable[tuple[str, ...]]:
                owner = graph.owner(eid)
                if owner is None or owner not in graph.by_id or graph.kind(owner) in {"Package", "LibraryPackage"}:
                    yield ()
                    return
                yield from through(owner, seen)

            def through(eid: str, seen: frozenset[str]) -> Iterable[tuple[str, ...]]:
                if (eid in seen or eid in entries or eid in foreign or eid in self.projection_root_ids
                        or graph.sources[eid] in self.non_asset_sources or not graph.obligation_context(eid)):
                    return
                if eid in incoming:
                    for source in incoming[eid]:
                        for prefix in through(source, seen | {eid}):
                            yield (*prefix, eid)
                else:
                    for prefix in prefixes(eid, seen | {eid}):
                        yield (*prefix, eid)

            # Collect possible starts before choosing any fallback. A local
            # definition may have only foreign or assumed usages. Conversely,
            # even a disabled local usage supplies its definition structurally.
            # Decide this from all eligible paths, never the first walk to it.
            projected = set(supplied)
            starts: set[str] = set()
            alternatives: dict[str, list[tuple[str, tuple[str, ...]]]] = {}
            reaches: dict[str, set[str]] = {}
            for entry in sorted(entries - foreign - self.projection_root_ids, key=graph.order.__getitem__):
                definition = graph.kind(entry) in _CONTAINER_DEF_KINDS
                if entry in incoming and entry not in origins:
                    continue
                for prefix in prefixes(entry, frozenset({entry})):
                    # A package declaration alone is not another entry into a
                    # require chain. An actual owning context is independent.
                    fallback = entry in incoming if definition else not prefix
                    if fallback and entry in projected:
                        continue
                    begin = len(routes)
                    start = len(supplied)
                    visited = frozenset((*prefix, entry))
                    if definition:
                        walk_root(entry, None, (), (), visited, (*prefix, entry))
                    else:
                        record_container_chain(entry, prefix)
                        walk_usage(entry, None, (), (), visited, prefix)
                    if fallback:
                        alternatives.setdefault(entry, []).extend(routes[begin:])
                        reaches.setdefault(entry, set()).update(supplied[start:])
                        del routes[begin:]
                        del supplied[start:]
                    else:
                        starts.add(entry)

            # Each walk already visits all reachable descendants. Mutually
            # reachable starts form one cycle, not evidence that the cycle
            # has an outside supplier. A usage still supplies its type even
            # if the type references the usage. Starting at the definition
            # would bypass the usage's guard. Keep equally strong alternatives.
            def priority(entry: str) -> tuple[bool, bool, bool]:
                return graph.kind(entry) in USAGE_KEYWORDS, entry in local, entry in origins

            candidates = alternatives.keys() - set(supplied)
            suppressed: set[str] = set()
            for source in candidates:
                for target in reaches[source] & candidates:
                    if source not in reaches[target] or priority(source) > priority(target):
                        suppressed.add(target)
            for entry in sorted(candidates - suppressed, key=graph.order.__getitem__):
                routes.extend(alternatives[entry])
                starts.add(entry)
            return starts

        roots = graph.projection_roots(self.projections, self.non_asset_sources) if self.projections else []
        self.projection_root_ids.update(eid for eid, _ in roots)
        origins.update(self.projection_root_ids)
        initially_foreign = foreign.copy()
        supplementary: dict[tuple[str, ...], tuple[str, ...]] = {}
        origin_sources: dict[str, set[str]] = {entry: set() for entry in origins}

        def record_reachable(
            target: str,
            proj: dict[str, Any],
            target_path: tuple[str, ...],
            target_kind: str,
            target_kinds: tuple[str, ...],
            containers: tuple[str, ...],
        ) -> None:
            if target in reachable:
                prev_proj, prev_path, _prev_kind, _prev_kinds = reachable[target]
                if prev_proj != proj or prev_path != target_path:
                    first_label = f"{prev_proj['package']}::{prev_proj['owner']}::{'.'.join(prev_path)}"
                    next_label = f"{proj['package']}::{proj['owner']}::{'.'.join(target_path)}"
                    bucket = self.ambiguous_projection_paths.setdefault(target, [first_label])
                    if next_label not in bucket:
                        bucket.append(next_label)
            else:
                reachable[target] = (proj, target_path, target_kind, target_kinds)
                # Preserve this exact route for the optional redefinition.
                # A variant can make the element active via a different route.
                self.projection_ancestors[target] = containers

        def walk_usage(
            usage: str,
            proj: dict[str, Any] | None,
            path: tuple[str, ...],
            path_kinds: tuple[str, ...],
            visited: frozenset[str],
            ancestors: tuple[str, ...],
        ) -> None:
            # Retain the whole route, not just the immediate parent. A cycle
            # of references cannot supply its own entry into the product.
            chain = (*ancestors, usage)
            if graph.by_id[usage].get("isVariation") is True:
                if usage in variations:
                    # The projection resolves the variation, not a second
                    # redefinition path through each of its variants. Follow
                    # the selected alternative and its members for activity.
                    for variant in graph.members(usage, "VariantMembership"):
                        if variant not in visited and variant in graph.by_id:
                            record_container_chain(variant, chain)
                            walk_usage(variant, None, (), (), visited | {variant}, chain)
                            # Variants subset the variation. Its explicit type
                            # supplies members through the selected variant too.
                            walk_types(usage, None, (), (), visited | {variant}, (*chain, variant))
                return
            walk_root(usage, proj, path, path_kinds, visited, chain)
            walk_types(usage, proj, path, path_kinds, visited, chain)

        def walk_types(
            usage: str,
            proj: dict[str, Any] | None,
            path: tuple[str, ...],
            path_kinds: tuple[str, ...],
            visited: frozenset[str],
            chain: tuple[str, ...],
        ) -> None:
            for typing in self._container_types(usage):
                if typing not in visited and eligible(typing, chain):
                    record_supply(typing, chain)
                    walk_root(typing, proj, path, path_kinds, visited | {typing}, (*chain, typing))

        def walk_root(
            container: str,
            proj: dict[str, Any] | None,
            path: tuple[str, ...],
            path_kinds: tuple[str, ...],
            visited: frozenset[str],
            container_chain: tuple[str, ...],
        ) -> None:
            if graph.kind(container) in _CONTAINER_DEF_KINDS:
                if proj is not None:
                    self.projection_reachable_defs.add(container)
                # Follow inherited variations/optionals via Subclassification / Specialization on container defs.
                for super_def in self._container_types(container):
                    if super_def not in visited and eligible(super_def, container_chain):
                        record_supply(super_def, container_chain)
                        walk_root(
                            super_def, proj, path, path_kinds, visited | {super_def}, (*container_chain, super_def)
                        )
            for relationship in graph.relationships(container):
                rel_kind = graph.kind(relationship)
                if rel_kind not in {"FeatureMembership", "OwningMembership", "RequirementConstraintMembership"}:
                    continue
                if rel_kind == "RequirementConstraintMembership" and graph.by_id[relationship].get("kind") == "assumption":
                    continue
                member = graph.member_of(relationship)
                if member is None or member not in graph.by_id or member in visited:
                    continue
                if not eligible(member, container_chain):
                    continue
                member_kind = graph.kind(member)
                # Cross-package require composition (`require reqFoo;` or `require reqFoo[0..1];`):
                # SysIDE emits an anonymous ConstraintUsage (or RequirementUsage) in a
                # RequirementConstraintMembership referencing the package-level RequirementUsage
                # via ReferenceSubsetting. Handle it before the USAGE_KEYWORDS filter so bare
                # ConstraintUsage shadows are traversed while regular `require constraint { ... }`
                # blocks stay excluded, preserving [0..1] optionality on either side.
                if (
                    rel_kind == "RequirementConstraintMembership"
                    and member_kind in _REQUIREMENT_SHADOW_KINDS
                    and not graph.by_id[member].get("declaredName")
                    and graph.generals(member, "ReferenceSubsetting")
                ):
                    shadow_optional = graph.multiplicity(member) == OPTIONAL
                    for general in graph.generals(member, "ReferenceSubsetting"):
                        ref_target = graph._unwrap_feature_chain(general)
                        if (
                            ref_target not in graph.by_id
                            or ref_target in visited
                            or graph.sources[ref_target] in self.non_asset_sources
                            or not eligible(ref_target, container_chain)
                        ):
                            continue
                        target_kind = graph.kind(ref_target)
                        if target_kind != "RequirementUsage":
                            continue
                        target_name = graph.name(ref_target)
                        if not target_name:
                            if graph.short_name(ref_target):
                                record_container_chain(ref_target, container_chain, via_require=True)
                                walk_usage(ref_target, None, (), (), visited | {member, ref_target}, container_chain)
                            continue
                        target_path = (*path, target_name)
                        target_kinds = (*path_kinds, target_kind)
                        if proj is not None:
                            record_reachable(ref_target, proj, target_path, target_kind, target_kinds, container_chain)
                            if shadow_optional:
                                self.projection_shadow_optional.add(ref_target)
                        record_container_chain(ref_target, container_chain, via_require=True)
                        walk_usage(ref_target, proj, target_path, target_kinds,
                                   visited | {member, ref_target}, container_chain)
                    continue
                # A reference can be a subject without offering a writable
                # slot or supplying a second copy of its referent's body.
                if member_kind == "ReferenceUsage":
                    record_container_chain(member, container_chain)
                    continue
                if member_kind not in USAGE_KEYWORDS:
                    continue
                member_name = graph.name(member)
                if not member_name:
                    # A short name identifies a member, not a writable path.
                    if graph.short_name(member):
                        record_container_chain(member, container_chain)
                        walk_usage(member, None, (), (), visited | {member}, container_chain)
                    continue
                member_path = (*path, member_name)
                member_kinds = (*path_kinds, member_kind)
                if proj is not None:
                    record_reachable(member, proj, member_path, member_kind, member_kinds, container_chain)
                # The owner of a member reached through FeatureTyping is its
                # definition, not the slot that can be absent in this product.
                record_container_chain(member, container_chain)
                walk_usage(member, proj, member_path, member_kinds, visited | {member}, container_chain)

        for root_id, proj in sorted(roots, key=lambda pair: graph.order[pair[0]]):
            walk_root(root_id, proj, (), (), frozenset({root_id}), (root_id,))
        # A subject can be supplied through a typed slot, an inherited member
        # or a composed `require`. Use only the routes the walk actually kept.
        # Supply controls the subject's dependents, not a fresh entry at the
        # target or its type. Reconsider independent entries as these become
        # local. Origins only grow; writable paths never change in this loop.
        projected_routes, projected_supplies = len(routes), len(supplied)
        self.entry_origins = origins.copy()
        considered: dict[tuple[str, tuple[str, ...]], set[str]] = {}
        while True:
            supplementary.clear()
            starts = walk_independent_entries()
            changed = False
            for target, chain in routes:
                if (*chain, target) in supplementary or origins.isdisjoint(chain):
                    continue
                # A subject supplied by a requirement cannot establish an
                # independent route back into that requirement. Check each
                # path separately: a second supplier may be independent.
                if (target, chain) not in considered:
                    linked = closure({target}, dependents, blocked=foreign_body.union(chain))
                    considered[target, chain] = linked - {target} - self.entry_origins
                if not considered[target, chain]:
                    continue
                # Preserve every alternative supplier of an origin. Two
                # guarded usages can share a type without either guard
                # appearing in the other usage's path.
                sources = feedback_sources((*chain, target)) | set(chain)
                sources.update(set.intersection(*(origin_sources[i] for i in chain if i in origins)))
                for entry in considered[target, chain]:
                    previous = origin_sources.get(entry)
                    if previous is None or not sources <= previous:
                        origin_sources[entry] = sources if previous is None else previous | sources
                        changed = True
            if not changed:
                break
            origins.update(origin_sources)
            foreign.difference_update(origins - self.entry_origins)
            del routes[projected_routes:]
            del supplied[projected_supplies:]
        # Discovery gives possible entries, not permission to start at one.
        # Keep only witnesses from the final walks, after fallback suppression.
        # A foreign member can be reached through a possible local prefix
        # without becoming an independent origin. Recheck that prefix for
        # every such member. A retained start needs its own witness, even
        # without a prefix. A subject parameter or a type alone is neither.
        members = {target for target, chain in routes if (*chain, target) not in supplementary}
        self.conditional_entries = initially_foreign & (members | starts)
        for target, chain in dict.fromkeys(routes):
            # Add an alternative only to an existing container condition.
            # Never turn an independent start into a conditional member or
            # count a return path as a witness, even from an earlier walk.
            if target not in members:
                continue
            self.container_chains.setdefault(target, []).append(chain)
            if (*chain, target) in supplementary:
                self.return_prefixes[target, chain] = supplementary[(*chain, target)]
            elif self.conditional_entries and considered.get((target, chain)):
                self.entry_witnesses[target, chain] = considered[target, chain]
        return reachable

    def variation_of(self, element: str) -> str | None:
        """The variation usage that owns ``element`` through a variant membership."""
        if self.graph.owning_relationship_kind(element) != "VariantMembership":
            return None
        owner = self.graph.owner(element)
        return owner if owner and self.graph.by_id.get(owner, {}).get("isVariation") is True else None

    _ROLES = {"FeatureBinding": "binding", "kernel:derived_variation": "derived-variation",
              "kernel:derivation_rule": "rule", "kernel:derived_variant_binding": "derived-variant-binding",
              "FeatureConfigurationBinding": "configuration-binding"}

    #: What each role names as its client and supplier, for the refusal of an empty endpoint list.
    _ENDPOINTS = {"binding": ("binding", "variant", "feature"),
                  "derived-variation": ("derived variation", "variation", "source feature"),
                  "rule": ("derivation rule", "resulting variant", "premise"),
                  "derived-variant-binding": ("derived variant binding", "shared-asset element", "derived variant")}

    def _endpoints(self, dependency: str, primary: str, alias: str) -> list[str]:
        return self.graph.endpoints(dependency, primary, alias)

    def _dependencies(self) -> dict[str, list[tuple[str, list[str], list[str]]]]:
        """The model's binding, derived-variation, rule and derived-variant-binding dependencies."""
        graph = self.graph
        found: dict[str, list[tuple[str, list[str], list[str]]]] = {role: [] for role in self._ROLES.values()}
        for dependency in sorted(graph.by_id, key=graph.order.__getitem__):
            if graph.kind(dependency) != "Dependency" or graph.sources[dependency] not in self.model_sources:
                continue
            kinds = self.identity.metadata_kinds(dependency)
            roles = [self._ROLES[kind] for kind in kinds if kind in self._ROLES]
            if not roles:
                continue  # a plain dependency, such as a correspondence, is not consumed here
            if len(kinds) != 1:
                raise PlemlShapeError(f"dependency {graph.label(dependency)} carries {kinds}; one role per dependency")
            if roles[0] == "configuration-binding":
                raise PlemlShapeError(f"FeatureConfigurationBinding {graph.label(dependency)} is not read: the "
                                      "projection name metadata names a configuration's product")
            clients = self._endpoints(dependency, "client", "source")
            suppliers = self._endpoints(dependency, "supplier", "target")
            what, client, supplier = self._ENDPOINTS[roles[0]]
            if not clients or not suppliers:
                raise PlemlShapeError(f"{what} {graph.label(dependency)} names no {client if not clients else supplier}")
            found[roles[0]].append((dependency, clients, suppliers))
        return found

    def _here(self, features: Sequence[str], what: str) -> bool:
        """Whether ``features`` belong to this tree; a mix of trees is refused."""
        inside = [item in self.features for item in features]
        if any(inside) and not all(inside):
            raise PlemlShapeError(f"{what} names features of this tree and elements outside it")
        return bool(inside) and all(inside)

    def _bindings(
        self, dependencies: list[tuple[str, list[str], list[str]]]
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Partition ``#FeatureBinding`` dependencies into variant bindings and ADR 0027 element bindings."""
        graph = self.graph
        variant_bindings: list[dict[str, Any]] = []
        element_bindings: list[dict[str, Any]] = []
        for dependency, clients, suppliers in dependencies:
            if len(clients) != 1 or len(suppliers) != 1:
                raise PlemlShapeError(f"binding {graph.label(dependency)} has {len(clients)} clients and "
                                      f"{len(suppliers)} suppliers; one asset and one feature per binding")
            client, supplier = clients[0], suppliers[0]
            if not self._here([supplier], f"binding {graph.label(dependency)}"):
                continue  # it binds a feature of another tree
            self.consumed.add(dependency)
            variation = self.variation_of(client)
            if variation is not None:
                variation_kind = graph.kind(variation)
                if variation_kind.endswith("Definition"):
                    raise PlemlShapeError(
                        f"binding {graph.label(dependency)} targets variant {graph.label(client)} of variation "
                        f"definition {graph.label(variation)} ({variation_kind}); variation definitions are not "
                        "supported—declare a variation usage instead"
                    )
                if variation in self.ambiguous_projection_paths:
                    paths = ", ".join(self.ambiguous_projection_paths[variation])
                    raise PlemlShapeError(
                        f"bound variation {graph.label(variation)} is ambiguously reachable via multiple "
                        f"projection paths: {paths}"
                    )
                entry: dict[str, Any] = {
                    "binding": graph.name(dependency), "element_id": dependency,
                    "variation": graph.name(variation), "variation_id": variation,
                    "variant": graph.name(client), "variant_id": client,
                    "feature": self.features[supplier].path, "feature_id": supplier,
                    "feature_short_name": self.features[supplier].short_name,
                }
                variant_bindings.append(entry)
                continue
            # ADR 0027 Decision 3: element-level #FeatureBinding for non-variant shared-asset elements
            if client not in graph.by_id:
                raise PlemlShapeError(f"binding {graph.label(dependency)} targets an element outside the set")
            if graph.sources[client] in self.non_asset_sources:
                raise PlemlShapeError(f"binding {graph.label(dependency)} binds {graph.label(client)}, which is not "
                                      "a living shared asset")
            if graph.kind(client) in {"Package", "LibraryPackage", "Documentation", "Comment"}:
                raise PlemlShapeError(f"binding {graph.label(dependency)} may not bind {graph.kind(client)} "
                                      f"{graph.label(client)}")
            if graph.by_id[client].get("isVariation") is True:
                raise PlemlShapeError(f"binding {graph.label(dependency)} binds variation {graph.label(client)} "
                                      "directly; bind its variants instead")
            if client in self.ambiguous_projection_paths:
                paths = ", ".join(self.ambiguous_projection_paths[client])
                raise PlemlShapeError(
                    f"bound element {graph.label(client)} is ambiguously reachable via multiple "
                    f"projection paths: {paths}"
                )
            self.has_extended_features = True
            reach = self.projection_reachability.get(client)
            multiplicity = graph.multiplicity(client) if graph.kind(client) in USAGE_KEYWORDS else None
            element_bindings.append({
                "binding": graph.name(dependency),
                "element_id": dependency,
                "target_id": client,
                "target_name": graph.name(client),
                "target_short_name": graph.short_name(client),
                "target_kind": graph.kind(client),
                "target_source": graph.sources[client],
                "feature": self.features[supplier].path,
                "feature_id": supplier,
                "feature_short_name": self.features[supplier].short_name,
                "is_optional": multiplicity == OPTIONAL or client in self.projection_shadow_optional,
                "projection_owner": f"{reach[0]['package']}::{reach[0]['owner']}" if reach else None,
                "relative_path": list(reach[1]) if reach else None,
                "relative_path_kinds": list(reach[3]) if reach else None,
            })
        variant_bindings.sort(key=lambda item: (self.features[item["feature_id"]].order, item["variation"],
                                                item["variation_id"]))
        element_bindings.sort(key=lambda item: (self.features[item["feature_id"]].order,
                                                item["target_name"] or item["target_id"], item["target_id"]))
        return variant_bindings, element_bindings

    def _derivations(self, derived: list[tuple[str, list[str], list[str]]],
                     rules: list[tuple[str, list[str], list[str]]]) -> list[_Derivation]:
        graph = self.graph
        derivations: dict[str, _Derivation] = {}
        for dependency, clients, suppliers in derived:
            if not self._here(suppliers, f"derived variation {graph.label(dependency)}"):
                continue
            self.consumed.add(dependency)
            if len(clients) != 1:
                raise PlemlShapeError(f"derived variation {graph.label(dependency)} must have exactly one client, "
                                      f"not {len(clients)}")
            if graph.by_id.get(clients[0], {}).get("isVariation") is not True:
                raise PlemlShapeError(f"derived variation {graph.label(dependency)} names no variation")
            if graph.kind(clients[0]).endswith("Definition"):
                raise PlemlShapeError(
                    f"derived variation {graph.label(dependency)} targets variation definition "
                    f"{graph.label(clients[0])}; variation definitions are not supported—declare a variation usage"
                )
            if clients[0] in self.ambiguous_projection_paths:
                paths = ", ".join(self.ambiguous_projection_paths[clients[0]])
                raise PlemlShapeError(
                    f"derived variation {graph.label(clients[0])} is ambiguously reachable via multiple "
                    f"projection paths: {paths}"
                )
            if clients[0] in derivations:
                raise PlemlShapeError(f"variation {graph.label(clients[0])} is declared derived more than once")
            derivations[clients[0]] = _Derivation(
                dependency, graph.name(dependency), graph.short_name(dependency), clients[0],
                source_groups=sorted(suppliers, key=lambda item: self.features[item].order))
        for dependency, clients, suppliers in rules:
            if not self._here(suppliers, f"derivation rule {graph.label(dependency)}"):
                continue
            self.consumed.add(dependency)
            if len(clients) != 1:
                raise PlemlShapeError(f"derivation rule {graph.label(dependency)} must have exactly one client, "
                                      f"not {len(clients)}")
            variation = self.variation_of(clients[0])
            if variation is None or variation not in derivations:
                raise PlemlShapeError(f"derivation rule {graph.label(dependency)} does not yield one variant of a "
                                      "derived variation")
            derivations[variation].rules.append({
                "rule": graph.name(dependency) or graph.short_name(dependency) or dependency,
                "element_id": dependency, "result": clients[0],
                "premises": tuple(sorted(suppliers, key=lambda item: self.features[item].order))})
        for derivation in derivations.values():
            for group in derivation.source_groups:
                if not self.features[group].is_group:
                    self.errors.append(f"{derivation.label}: source feature {self.path(group)} is no group")
            for rule in derivation.rules:
                for premise in rule["premises"]:
                    if self.features[premise].group not in derivation.source_groups:
                        self.errors.append(f"rule {rule['rule']}: premise {self.path(premise)} is no alternative of "
                                           f"a source feature of {derivation.label}")
                groups = [self.features[premise].group for premise in rule["premises"]]
                if len(set(groups)) != len(groups):
                    self.errors.append(f"rule {rule['rule']}: its premises are no sub-features of distinct source "
                                       f"features of {derivation.label}")
        return sorted(derivations.values(), key=lambda item: graph.order[item.identifier])

    def _derived_variant_bindings(
        self, dependencies: list[tuple[str, list[str], list[str]]]
    ) -> list[dict[str, Any]]:
        """ADR 0027 Decision 5: ``#DerivedVariantBinding`` from a shared-asset element to a derived variant."""
        graph = self.graph
        derived_variations = {derivation.variation: derivation for derivation in self.derivations}
        bindings: list[dict[str, Any]] = []
        for dependency, clients, suppliers in dependencies:
            if len(clients) != 1 or len(suppliers) != 1:
                raise PlemlShapeError(f"derived variant binding {graph.label(dependency)} has {len(clients)} clients "
                                      f"and {len(suppliers)} suppliers; one element and one derived variant per "
                                      "binding")
            client, supplier = clients[0], suppliers[0]
            variation = self.variation_of(supplier)
            if variation is None or variation not in derived_variations:
                continue  # belongs to another tree or refused as unread
            self.consumed.add(dependency)
            if client not in graph.by_id:
                raise PlemlShapeError(f"derived variant binding {graph.label(dependency)} targets an element outside "
                                      "the set")
            if graph.sources[client] in self.non_asset_sources:
                raise PlemlShapeError(f"derived variant binding {graph.label(dependency)} binds "
                                      f"{graph.label(client)}, which is not a living shared asset")
            if graph.kind(client) in {"Package", "LibraryPackage", "Documentation", "Comment"}:
                raise PlemlShapeError(f"derived variant binding {graph.label(dependency)} may not bind "
                                      f"{graph.kind(client)} {graph.label(client)}")
            if self.variation_of(client) is not None or graph.by_id[client].get("isVariation") is True:
                raise PlemlShapeError(f"derived variant binding {graph.label(dependency)} may not bind a variation "
                                      f"or variant ({graph.label(client)})")
            if client in self.ambiguous_projection_paths:
                paths = ", ".join(self.ambiguous_projection_paths[client])
                raise PlemlShapeError(
                    f"derived-variant bound element {graph.label(client)} is ambiguously reachable via multiple "
                    f"projection paths: {paths}"
                )
            self.has_extended_features = True
            reach = self.projection_reachability.get(client)
            multiplicity = graph.multiplicity(client) if graph.kind(client) in USAGE_KEYWORDS else None
            bindings.append({
                "binding": graph.name(dependency),
                "element_id": dependency,
                "target_id": client,
                "target_name": graph.name(client),
                "target_short_name": graph.short_name(client),
                "target_kind": graph.kind(client),
                "target_source": graph.sources[client],
                "derived_variation": graph.name(variation),
                "derived_variation_id": variation,
                "derived_variant": graph.name(supplier),
                "derived_variant_id": supplier,
                "is_optional": multiplicity == OPTIONAL or client in self.projection_shadow_optional,
                "projection_owner": f"{reach[0]['package']}::{reach[0]['owner']}" if reach else None,
                "relative_path": list(reach[1]) if reach else None,
                "relative_path_kinds": list(reach[3]) if reach else None,
            })
        bindings.sort(key=lambda item: (item["derived_variation"] or "", item["derived_variant"] or "",
                                        item["target_name"] or item["target_id"], item["target_id"]))
        return bindings

    def _classify_pair_exclusions(self) -> None:
        pairs = set()
        for derivation in self.derivations:
            if len(derivation.source_groups) == 2:
                left, right = derivation.source_groups
                pairs |= {(left, right), (right, left)}
        for constraint in self.constraints:
            if constraint.kind != "xor" or constraint.owner is None or constraint.owner not in self.features:
                continue
            if any(item not in self.features for item in constraint.operand_b):
                continue
            excluded_groups = {self.features[item].group for item in constraint.operand_b}
            owner_group = self.features[constraint.owner].group
            if len(excluded_groups) == 1 and (owner_group, next(iter(excluded_groups))) in pairs:
                constraint.pair_exclusion = True

    def _agreement(self) -> list[dict[str, Any]]:
        """Total over every source pair: exactly one rule or exactly one exclusion (R10)."""
        graph = self.graph
        results = []
        for derivation in self.derivations:
            groups = derivation.source_groups
            if len(groups) != 2:
                self.errors.append(f"{derivation.label}: the agreement check needs two source groups, found "
                                   f"{len(groups)}")
                continue
            for group in groups:
                if self.features[group].multiplicity != EXACTLY_ONE:
                    self.errors.append(f"{derivation.label}: source group {self.path(group)} is not exactly-one")
            seen: dict[frozenset[str], str] = {}
            for rule in derivation.rules:
                premise_groups = [self.features[item].group for item in rule["premises"]]
                if len(rule["premises"]) != 2 or set(premise_groups) != set(groups):
                    self.errors.append(f"rule {rule['rule']}: one premise from each source group is required")
                key = frozenset(rule["premises"])
                if key in seen:
                    self.errors.append(f"rule {rule['rule']} repeats the premises of rule {seen[key]}")
                seen.setdefault(key, rule["rule"])
            rows = []
            for left, right in product(self.features[groups[0]].members, self.features[groups[1]].members):
                rules = [rule["rule"] for rule in derivation.rules if set(rule["premises"]) == {left, right}]
                exclusions = [self.constraint_label(item) for item in self.constraints if item.kind == "xor" and (
                    (item.owner == left and right in item.operand_b) or (item.owner == right and left in item.operand_b))]
                pair = [self.path(left), self.path(right)]
                if len(rules) + len(exclusions) != 1:
                    self.errors.append(f"{derivation.label}: pair {pair[0]} x {pair[1]} has {len(rules)} rules and "
                                       f"{len(exclusions)} exclusions; exactly one of either is required")
                rows.append({"pair": pair, "rules": rules, "exclusions": exclusions})
            results.append({"derivation": derivation.label, "derived_variation": graph.name(derivation.variation),
                            "source_groups": [self.path(group) for group in groups], "pairs": len(rows),
                            "with_rule": sum(1 for row in rows if row["rules"]),
                            "with_exclusion": sum(1 for row in rows if row["exclusions"]), "rows": rows})
        return results

    def _binding_integrity(self) -> None:
        """Every variant bound, one feature per variant, one-to-many group-to-variation allowed, ADR 0027 checks."""
        graph = self.graph
        derived = {derivation.variation for derivation in self.derivations}
        seen_variants: dict[str, str] = {}
        by_variation: dict[str, list[dict[str, Any]]] = {}
        for binding in self.bindings:
            if binding["variation_id"] in derived:
                self.errors.append(f"binding {binding['binding']} binds a variant of the derived variation "
                                   f"{binding['variation']}: derived variants are not selectable")
                continue
            if binding["variant_id"] in seen_variants:
                self.errors.append(f"variant {binding['variation']}::{binding['variant']} is bound by "
                                   f"{seen_variants[binding['variant_id']]} and {binding['binding']}")
            seen_variants.setdefault(binding["variant_id"], binding["binding"])
            by_variation.setdefault(binding["variation_id"], []).append(binding)
        # Direct choices and rule results need the same identity and path
        # checks. A matching owner name cannot establish reachability.
        for variation in sorted(by_variation.keys() | derived, key=graph.order.__getitem__):
            reach = self.projection_reachability.get(variation)
            if self.projections and reach is None:
                owners = ", ".join(f"{proj['package']}::{proj['owner']}" for proj in self.projections)
                self.errors.append(f"variation {graph.name(variation)} is not owned by the projection owner {owners}")
            for element in (variation, *graph.members(variation, "VariantMembership")):
                if graph.sources[element] in self.non_asset_sources:
                    self.errors.append(f"variation {graph.name(variation)}: {graph.label(element)} "
                                       "is not a living shared asset")
            if graph.kind(variation) != "PartUsage" or (reach is not None and len(reach[1]) > 1):
                self.has_extended_features = True
        for variation, items in by_variation.items():
            name = graph.name(variation)
            variants = set(graph.members(variation, "VariantMembership"))
            unbound = sorted(graph.label(item) for item in variants - {item["variant_id"] for item in items})
            if unbound:
                self.errors.append(f"variation {name} has unbound variants: {unbound}")
            groups = {self.features[item["feature_id"]].group for item in items}
            if len(groups) != 1 or None in groups:
                self.errors.append(f"variation {name} is bound to features outside one group of alternatives")
                continue
            group = self.features[next(iter(groups))]  # type: ignore[index]
            if group.multiplicity != EXACTLY_ONE:
                self.errors.append(f"variation {name} is bound to {group.path}, which is not exactly-one")
            features = [item["feature_id"] for item in items]
            if len(features) != len(set(features)) or set(features) != set(group.members):
                self.errors.append(f"variation {name} and group {group.path} are not bound one variant per member")
            for feature in (group, *(self.features[item] for item in dict.fromkeys(features))):
                if feature.binding_time != "Development" or feature.unassigned:
                    self.errors.append(f"bound feature {feature.path} must stay at the Development binding time")
        for derivation in self.derivations:
            named = set(derivation.source_groups) | {item for rule in derivation.rules for item in rule["premises"]}
            for feature in sorted((self.features[item] for item in named), key=lambda item: item.order):
                if feature.binding_time != "Development" or feature.unassigned:
                    self.errors.append(f"{derivation.label} names {feature.path}, which must stay at the "
                                       "Development binding time")
        # ADR 0027 Decisions 3, 4, 5 & 6: element-level & derived-variant binding integrity
        for binding in self.bindings:
            feature = self.features[binding["feature_id"]]
            if not feature.is_authoritative:
                self.errors.append(f"binding {binding['binding']} targets non-authoritative proxy feature "
                                   f"{feature.path}; bind to the authoritative feature")
        element_binding_index: dict[str, tuple[str, str]] = {}  # target_id -> (kind: feature|derived-variant, key)
        seen_element_targets: dict[str, str] = {}
        for binding in self.element_bindings:
            feature = self.features[binding["feature_id"]]
            if not feature.is_authoritative:
                self.errors.append(f"element binding {binding['binding']} targets non-authoritative proxy feature "
                                   f"{feature.path}; bind to the authoritative feature")
            role = self.role(feature)
            if role in {"grouping", "group"}:
                self.errors.append(f"element binding {binding['binding']} targets {role} feature {feature.path}; "
                                   "bind to a selectable choice or leaf feature")
            if feature.binding_time != "Development" or feature.unassigned:
                self.errors.append(f"bound feature {feature.path} must stay at the Development binding time")
            target_id = binding["target_id"]
            if target_id in seen_element_targets:
                self.errors.append(f"element {graph.label(target_id)} carries more than one variability binding "
                                   f"({seen_element_targets[target_id]} and {binding['binding']}); ADR 0027 allows "
                                   "one link per element")
            else:
                seen_element_targets[target_id] = str(binding["binding"] or binding["element_id"])
                element_binding_index[target_id] = ("feature", binding["feature_id"])
        for binding in self.derived_variant_bindings:
            target_id = binding["target_id"]
            if target_id in seen_element_targets:
                self.errors.append(f"element {graph.label(target_id)} carries more than one variability binding "
                                   f"({seen_element_targets[target_id]} and {binding['binding']}); ADR 0027 allows "
                                   "one link per element")
            else:
                seen_element_targets[target_id] = str(binding["binding"] or binding["element_id"])
                element_binding_index[target_id] = ("derived-variant", binding["derived_variant_id"])
        # ADR 0027 Decision 4: flag a requirement whose direct binding duplicates its subject's binding
        # (including variant bindings, derived variants, and element bindings on the subject or its typed definition).
        subject_binding_index: dict[str, tuple[str, str]] = dict(element_binding_index)
        for binding in self.bindings:
            subject_binding_index.setdefault(binding["variant_id"], ("feature", binding["feature_id"]))
        for derivation in self.derivations:
            for rule in derivation.rules:
                subject_binding_index.setdefault(rule["result"], ("derived-variant", rule["result"]))
        for target_id, binding_spec in element_binding_index.items():
            if graph.kind(target_id) not in _REQUIREMENT_KINDS:
                continue
            for subject in graph.subject_targets(target_id):
                if subject_binding_index.get(subject) == binding_spec:
                    target_desc = (self.path(binding_spec[1]) if binding_spec[0] == "feature"
                                   else graph.label(binding_spec[1]))
                    self.errors.append(f"requirement {graph.label(target_id)} repeats its subject's binding to "
                                       f"{target_desc} (ADR 0027 decision 4)")
                    break
        if (self.bindings or self.derivations) and not self.projections:
            self.errors.append("the feature model resolves shared assets but carries no projection metadata")
        for projection in self.projections:
            for name in ("package", "owner"):
                value = projection[name]
                if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
                    self.errors.append(f"the projection {name} must be a valid unquoted SysML identifier")
            label = projection["label"]
            if not isinstance(label, str) or not label.strip():
                self.errors.append("the projection label must be a non-empty string")
        for constraint in self.constraints:
            if len(set(constraint.operand_b)) != len(constraint.operand_b):
                self.errors.append(f"constraint {self.constraint_label(constraint)} repeats a feature")
        short_names = [feature.short_name for feature in self.features.values() if feature.short_name]
        duplicates = sorted({name for name in short_names if short_names.count(name) > 1})
        if duplicates:
            self.errors.append(f"duplicate feature short names: {duplicates}")

    # -- admission (ADR 0014: the governed scope stays the admission authority) ---------------

    def role(self, feature: _Feature) -> str:
        """``group`` (a variation point), ``choice`` (a group member), ``grouping`` (mandatory parent) or ``leaf``."""
        if feature.is_group:
            return "group"
        if feature.group is not None:
            return "choice"
        if (feature.multiplicity.lower >= 1
                and any(item.owner == feature.identifier for item in self.features.values())):
            return "grouping"
        return "leaf"

    def _correspondences(self) -> dict[str, list[dict[str, Any]]]:
        """Feature, or the tree for the whole family, to its correspondences with the governed scope.

        A correspondence is a dependency of this tree that carries none of the
        consumed roles. Its one client is a feature or the tree, and each
        supplier is an element the governed scope classifies.
        """
        graph, scope = self.graph, self.scope
        assert scope is not None
        found: dict[str, list[dict[str, Any]]] = {}
        for dependency in sorted(graph.by_id, key=graph.order.__getitem__):
            if graph.kind(dependency) != "Dependency" or graph.sources[dependency] not in self.model_sources:
                continue
            if set(self._ROLES) & set(self.identity.metadata_kinds(dependency)):
                continue
            clients = self._endpoints(dependency, "client", "source")
            if not any(item == self.tree or item in self.features or item in self.composed_tree_defs
                       for item in clients):
                continue
            label = graph.label(dependency)
            if len(clients) != 1:
                raise PlemlShapeError(f"correspondence {label} has {len(clients)} clients; one feature per "
                                      "correspondence")
            client = clients[0]
            if client in self.features and self.role(self.features[client]) == "grouping":
                raise PlemlShapeError(f"correspondence {label}: the grouping feature {self.path(client)} carries no "
                                      "admission")
            suppliers = self._endpoints(dependency, "supplier", "target")
            if not suppliers:
                raise PlemlShapeError(f"correspondence {label} names no governed-scope element")
            for supplier in suppliers:
                if supplier in scope.derived:
                    raise PlemlShapeError(f"correspondence {label} names the derived realization "
                                          f"{scope.derived[supplier]}; a derived realization corresponds to its "
                                          "alternative")
                if supplier not in scope.classes:
                    raise PlemlShapeError(f"correspondence {label} names {graph.label(supplier)}, which the governed "
                                          "scope does not classify")
                kind, name = scope.classes[supplier]
                found.setdefault(client, []).append({"correspondence": graph.name(dependency), "element_id": dependency,
                                                     "governed": name, "governed_id": supplier,
                                                     "classification": kind})
            self.consumed.add(dependency)
        return found

    def _corresponds(self, feature: str, kind: str, governed: str) -> bool:
        return any(item["classification"] == kind and item["governed"] == governed
                   for item in self.correspondences.get(feature, []))

    def admission(self, selected: set[str]) -> dict[str, Any]:
        """Whether the governed scope admits a selection, by the correspondences of its features.

        A configuration is admitted only when it is also valid, which its
        decision adds. Grouping features carry no admission. A group feature's correspondence
        classifies its variation point and never blocks. Each selected choice
        or leaf blocks unless one of its correspondences is admissible, and
        one without a correspondence is not in the governed scope; a family
        correspondence applies to every configuration of the tree and to
        each parent configuration that selects the tree.

        Shared realizations are read by intersection (ADR 0023, decision 4):
        each considered item with an admitted-alternative correspondence
        contributes the set of its alternatives, and the selection realizes
        the one alternative all those sets have in common. A selection with
        no such set, or whose sets share no alternative or more than one, is
        not admitted; items without an alternative correspondence do not
        narrow the intersection. The reasons keep the texts of the union
        reading, which name every alternative an item corresponds to, and
        ``alternatives_realized`` keeps the paths per alternative. The
        selection must also select the derived realization of the realized
        alternative in every group that has one, and represent every common
        element that features correspond to.
        """
        if self.scope is None:
            return {"evaluated": False, "admitted": None, "reasons": ["no governed scope among the evaluated elements"]}

        def described(items: Sequence[Mapping[str, Any]]) -> str:
            return "; ".join(f"{item['classification']} {item['governed']}" for item in items)

        considered: list[tuple[str, list[dict[str, Any]]]] = []
        if self.tree in self.correspondences:
            considered.append(("the feature family", self.correspondences[self.tree]))
        notes: list[str] = []
        for feature in sorted(self.features.values(), key=lambda item: item.order):
            if feature.identifier not in selected:
                continue
            # Keep the definition's scope separate from the usage's own choices.
            # Combining the two lists would let an admitted usage mask a deferred family.
            family = feature.sub_tree_definition
            if family is not None and family in self.correspondences:
                considered.append((f"{feature.path} family", self.correspondences[family]))
            if self.role(feature) == "grouping":
                continue
            if feature.identifier in self.proxy_links:
                continue
            items = self.correspondences.get(feature.identifier, [])
            if self.role(feature) == "group":
                if items:
                    notes.append(f"{feature.path} is a variation point; governed: {described(items)}")
                continue
            considered.append((feature.path, items))
        blocking: list[str] = []
        realized: dict[str, list[str]] = {}
        shared: set[str] | None = None
        for label, items in considered:
            if not items:
                blocking.append(f"{label}: not in the governed scope")
                continue
            alternatives = set()
            for item in items:
                if item["classification"] == "admitted-alternative":
                    realized.setdefault(item["governed"], []).append(label)
                    alternatives.add(item["governed"])
            if alternatives:
                shared = alternatives if shared is None else shared & alternatives
            if not {item["classification"] for item in items} & ADMISSIBLE:
                blocking.append(f"{label}: {described(items)}")
        reasons = []
        if blocking:
            reasons.append("selects content the governed scope does not admit: " + " | ".join(blocking))
        alternative = next(iter(shared)) if shared is not None and len(shared) == 1 else None
        if not realized:
            reasons.append("realizes no admitted alternative")
        elif alternative is None:
            reasons.append("realizes more than one admitted alternative: " + ", ".join(sorted(realized)))
        else:
            missing = self._unrealized(alternative, selected)
            if missing:
                reasons.append(f"misses derived realizations of {alternative}: {', '.join(missing)}")
        common = self._common_content(alternative, selected)
        incomplete = [item for item in common if item["complete"] is False]
        if incomplete:
            reasons.append("does not represent the common content: " + "; ".join(
                f"{item['asset']} (missing {', '.join(item['missing'])})" for item in incomplete))
        return {"evaluated": True, "admitted": not reasons, "alternative": alternative,
                "alternatives_realized": {name: paths for name, paths in sorted(realized.items())},
                "reasons": reasons, "notes": notes, "common_content": common}

    def _unrealized(self, alternative: str, selected: set[str]) -> list[str]:
        """The derived realizations of ``alternative`` a selection leaves out, by group or leaf."""
        missing = []
        for feature in sorted(self.features.values(), key=lambda item: item.order):
            if feature.is_group:
                realizing = [item for item in feature.members if self._corresponds(item, "admitted-alternative",
                                                                                   alternative)]
                if realizing and not any(item in selected for item in realizing):
                    missing.append(f"{feature.path} = {' or '.join(str(self.path(item)) for item in realizing)}")
            elif (self.role(feature) == "leaf" and feature.identifier not in selected
                  and self._corresponds(feature.identifier, "admitted-alternative", alternative)):
                missing.append(feature.path)
        return missing

    def _common_content(self, alternative: str | None, selected: set[str]) -> list[dict[str, Any]]:
        """How a selection represents each common element of the governed scope.

        Every choice or leaf that corresponds to a common element must be
        selected. A choice is exempt where the realized alternative's derived
        realization selects another member of its group: the feature model has
        one slot there. A common element no feature corresponds to is common
        content outside the selection surface.
        """
        assert self.scope is not None
        result = []
        for name in self.scope.common:
            representing = [feature for feature in sorted(self.features.values(), key=lambda item: item.order)
                            if self.role(feature) in {"choice", "leaf"}
                            and self._corresponds(feature.identifier, "common", name)]
            missing, exempted = [], []
            for feature in representing:
                if feature.identifier in selected:
                    continue
                displaced = alternative is not None and feature.group is not None and any(
                    item in selected and self._corresponds(item, "admitted-alternative", alternative)
                    for item in self.features[feature.group].members)
                (exempted if displaced else missing).append(feature.path)
            result.append({"asset": name, "represented_by": [feature.path for feature in representing],
                           "missing": missing, "exempted": exempted,
                           "complete": (not missing) if representing else None})
        return result

    def derived_targets(self) -> set[str]:
        found = set()
        for derivation in self.derivations:
            found.add(derivation.variation)
            found.update(self.graph.members(derivation.variation, "VariantMembership"))
        return found

    def _shared_asset_sources(self) -> set[str]:
        """Shared-asset documents referenced by this feature model, including transitive requirement/verification docs."""
        graph = self.graph
        excluded = self.non_asset_sources
        sources: set[str] = set()
        for binding in self.bindings:
            sources.add(graph.sources[binding["variant_id"]])
        for derivation in self.derivations:
            sources.add(graph.sources[derivation.variation])
        for binding in (*self.element_bindings, *self.derived_variant_bindings):
            sources.add(binding["target_source"])
        for eid in self.projection_reachability:
            sources.add(graph.sources[eid])
        for def_id in self.projection_reachable_defs:
            sources.add(graph.sources[def_id])
        sources -= excluded
        # Transitive closure: requirements targeting subjects in ``sources``, and verification cases
        # verifying requirements or subjects in ``sources``.
        changed = True
        while changed:
            changed = False
            for eid in graph.by_id:
                src = graph.sources[eid]
                if src in excluded or src in sources:
                    continue
                elem_kind = graph.kind(eid)
                if elem_kind in _REQUIREMENT_KINDS:
                    if any(graph.sources[s] in sources for s in graph.subject_targets(eid)):
                        sources.add(src)
                        changed = True
                elif elem_kind in _VERIFICATION_KINDS:
                    verified = graph.verified_requirements(eid)
                    linked = [*graph.subject_targets(eid), *verified]
                    # A verified usage can reach a shared asset through its type or subset.
                    # These links discover documents, not alternative verification targets.
                    for req in verified:
                        if graph.sources[req] in excluded:
                            continue
                        for general in graph.generals(req, "FeatureTyping", "Subsetting", "ReferenceSubsetting"):
                            target = graph._unwrap_feature_chain(general)
                            if target in graph.by_id and graph.kind(target) in _REQUIREMENT_KINDS:
                                linked.append(target)
                    if any(graph.sources[t] in sources for t in linked):
                        sources.add(src)
                        changed = True
        return sources

    def resolve_member_assets(
        self, selected: set[str], derived_variants: Sequence[Mapping[str, Any]]
    ) -> dict[str, list[dict[str, Any]]]:
        """Compute active/inactive bound elements, requirements, verification cases, and [0..1] resolutions."""
        graph = self.graph
        selected_variant_ids = {item["variant_id"] for item in derived_variants}
        derived_only_ids = {item["variant_id"] for item in derived_variants if "derivation" in item}
        direct_binding: dict[str, tuple[str, str, str]] = {}
        for item in self.element_bindings:
            direct_binding[item["target_id"]] = ("feature", item["feature_id"], str(item["binding"] or ""))
        for item in self.derived_variant_bindings:
            direct_binding[item["target_id"]] = (
                "derived-variant", item["derived_variant_id"], str(item["binding"] or "")
            )

        live_origins = self.entry_origins.copy()
        core_origins = self.entry_origins.copy()
        # A missing key means the path has no independent support yet.
        # A present key records whether that support depends on a choice.
        return_guards: dict[tuple[str, ...], bool] = {}

        def recompute(
            eid: str, memo: dict[str, tuple[bool, str, bool]], dependents: dict[str, set[str]],
            pending: set[str], explaining: str | None,
        ) -> tuple[bool, str, bool]:
            def dependency(other: str) -> tuple[bool, str, bool]:
                if other == explaining:
                    return True, "core", False
                dependents.setdefault(other, set()).add(eid)
                if other not in memo:
                    pending.add(other)
                return memo.get(other, (True, "core", False))

            active = True
            direct_mode: str | None = None
            constrained = False

            variation = self.variation_of(eid)
            if variation is not None and variation in self.controlled_variations:
                constrained = True
                active = eid in selected_variant_ids
                direct_mode = "variant"
            elif eid in direct_binding:
                constrained = True
                kind, target, _name = direct_binding[eid]
                if kind == "feature":
                    active = target in selected
                    direct_mode = "direct"
                else:
                    active = target in derived_only_ids
                    direct_mode = "derived-variant"

            owner = graph.owner(eid)
            if owner is not None and owner in graph.by_id and graph.kind(owner) not in {"Package", "LibraryPackage"}:
                owner_active, _owner_mode, owner_constrained = dependency(owner)
                if owner_constrained:
                    constrained = True
                if not owner_active:
                    active = False

            # A projected member or a composed `require` target needs at least
            # one fully active path. Do not deactivate a shared definition
            # just because one usage of it is absent.
            needs_witness = eid in self.conditional_entries and eid not in core_origins
            chains = self.container_chains.get(eid)
            if eid in self.conditional_entries and eid not in live_origins:
                # The original enclosing route remains valid. A separate
                # entry needs a supplier outside the entry it would enable.
                chains = [chain for chain in chains or () if not live_origins.isdisjoint(chain)]
            container_constrained = needs_witness and chains is None
            if container_constrained:
                constrained = True
            if chains is not None:
                any_chain_active = False
                all_chains_constrained = True
                for chain in chains:
                    prefix = self.return_prefixes.get((eid, chain))
                    if prefix is not None:
                        if prefix not in return_guards:
                            continue
                        # The observer is grounded. Settle the requirement
                        # and its own members together, like any other body.
                        chain_constrained = return_guards[prefix]
                        if explaining is None or explaining not in prefix:
                            chain = chain[len(prefix):]
                    else:
                        chain_constrained = needs_witness and core_origins.isdisjoint(chain)
                    if explaining is not None and explaining in chain:
                        # Remove only the conditions supplied by the discarded
                        # prefix. A descendant can need a separate witness.
                        end = chain.index(explaining) + 1
                        if prefix is not None or not live_origins.isdisjoint(chain[:end]):
                            chain_constrained = False
                        chain = chain[end:]
                    chain_active = True
                    for cid in chain:
                        c_active, _c_mode, c_constrained = dependency(cid)
                        if c_constrained:
                            chain_constrained = True
                        if not c_active:
                            chain_active = False
                    if chain_active:
                        any_chain_active = True
                    if not chain_constrained:
                        all_chains_constrained = False
                if all_chains_constrained:
                    container_constrained = True
                    constrained = True
                if not any_chain_active:
                    active = False
                    container_constrained = True
                    constrained = True

            elem_kind = graph.kind(eid)
            # Propagate activity from FeatureTyping / Subsetting / Subclassification for usages and definitions
            # (e.g. VerificationCaseUsage : VerificationCaseDefinition, RequirementUsage : SubReq :> BaseReq,
            # PerformActionUsage : BoundActionDef, PartUsage : BoundPartDefinition).
            typed_constrained = False
            for general in self._activity_generals(eid):
                gen_active, _gen_mode, gen_constrained = dependency(general)
                if gen_constrained:
                    typed_constrained = True
                    constrained = True
                if not gen_active:
                    active = False

            subject_constrained = False
            if elem_kind in _REQUIREMENT_KINDS or elem_kind in _VERIFICATION_KINDS:
                for subject in graph.subject_targets(eid):
                    subj_active, _subj_mode, subj_constrained = dependency(subject)
                    if subj_constrained:
                        subject_constrained = True
                        constrained = True
                    if not subj_active:
                        active = False

            verified_constrained = False
            if elem_kind in _VERIFICATION_KINDS:
                for verified in graph.verified_requirements(eid):
                    req_active, _req_mode, req_constrained = dependency(verified)
                    if req_constrained:
                        verified_constrained = True
                        constrained = True
                    if not req_active:
                        active = False

            if direct_mode in {"direct", "derived-variant"}:
                mode = direct_mode
                if subject_constrained:
                    mode += "+subject"
                elif verified_constrained:
                    mode += "+verified-requirement"
                elif container_constrained:
                    mode += "+container"
            elif direct_mode is not None:
                mode = direct_mode
            elif subject_constrained and verified_constrained:
                mode = "subject+verified-requirement"
            elif subject_constrained:
                mode = "subject"
            elif verified_constrained:
                mode = "verified-requirement"
            elif typed_constrained:
                mode = "definition"
            elif container_constrained:
                mode = "container"
            else:
                mode = "core"
            return active, mode, constrained

        def settle(
            eid: str, memo: dict[str, tuple[bool, str, bool]], *, explaining: str | None = None,
        ) -> tuple[bool, str, bool]:
            # A requirement can depend on a subject that belongs to the
            # requirement itself. Start with all members present. Absence and
            # constraints only propagate, so even a cycle settles before we
            # emit its first record. A cycle alone does not remove a member.
            if eid in memo:
                return memo[eid]
            dependents: dict[str, set[str]] = {}
            pending = {eid}
            while pending:
                current = pending.pop()
                previous = memo.get(current, (True, "core", False))
                result = recompute(current, memo, dependents, pending, explaining)
                memo[current] = result
                if result != previous:
                    pending.update(dependents.get(current, ()))
            return memo[eid]

        resolved: dict[str, tuple[bool, str, bool]] = {}

        # A general can suggest a local entry but cannot prove that the
        # specific subject of that entry is available. Prove the observer's
        # path without using the body that this return would supply.
        # Both entries and returns can gain support and then gain a route
        # without a guard. Apply each round together, regardless of order.
        prefixes = set(self.return_prefixes.values())
        while self.conditional_entries - core_origins or prefixes:
            reached: set[str] = set()
            common: set[str] = set()
            for (target, chain), linked in self.entry_witnesses.items():
                if linked <= core_origins or live_origins.isdisjoint(chain):
                    continue
                states = [settle(cid, resolved) for cid in (*chain, target)]
                if all(active for active, _, _ in states):
                    reached.update(linked - live_origins)
                    if not core_origins.isdisjoint(chain) and not any(guard for _, _, guard in states):
                        common.update(linked - core_origins)
            supported: dict[tuple[str, ...], bool] = {}
            for path in prefixes:
                if return_guards.get(path) is False:
                    continue
                states = [settle(cid, resolved) for cid in path]
                if all(active for active, _, _ in states):
                    guarded = any(guard for _, _, guard in states)
                    if return_guards.get(path) != guarded:
                        supported[path] = guarded
            if not reached and not common and not supported:
                break
            live_origins.update(reached)
            core_origins.update(common)
            return_guards.update(supported)
            resolved.clear()

        def evaluate_element(eid: str) -> tuple[bool, str, bool]:
            active, mode, constrained = settle(eid, resolved)
            if "subject" in mode:
                # The parameter, its referent or a typed ancestor can inherit
                # the condition we are explaining. Cut feedback to this one
                # element in a private calculation of the explanation only.
                _, mode, _ = settle(eid, {}, explaining=eid)
            return active, mode, constrained

        active_elements: list[dict[str, Any]] = []
        inactive_elements: list[dict[str, Any]] = []
        optional_resolutions: list[dict[str, Any]] = []
        seen_targets: set[str] = set()
        for binding in (*self.element_bindings, *self.derived_variant_bindings):
            target_id = binding["target_id"]
            if target_id in seen_targets:
                continue
            seen_targets.add(target_id)
            is_on, mode, _ = evaluate_element(target_id)
            record = {
                "element_id": target_id,
                "name": binding["target_name"],
                "short_name": binding["target_short_name"],
                "kind": binding["target_kind"],
                "source": binding["target_source"],
                "binding": binding["binding"],
                "binding_mode": mode,
            }
            if is_on:
                active_elements.append(record)
            else:
                inactive_elements.append(record)
            if binding["is_optional"] and binding["relative_path"]:
                present = is_on and all(
                    evaluate_element(parent)[0] for parent in self.projection_ancestors[target_id]
                )
                optional_resolutions.append({
                    "element_id": target_id,
                    "name": binding["target_name"],
                    "kind": binding["target_kind"],
                    "path": list(binding["relative_path"]),
                    "path_kinds": list(binding.get("relative_path_kinds") or (binding["target_kind"],)),
                    "projection_owner": binding["projection_owner"],
                    "multiplicity": 1 if present else 0,
                    "active": present,
                    "binding": binding["binding"],
                })

        asset_sources = self._shared_asset_sources()
        excluded_req_defs = self.identity.excluded_requirement_defs
        child_req_cache: dict[str, bool] = {}

        def _owns_child_requirement(container_id: str) -> bool:
            if container_id in child_req_cache:
                return child_req_cache[container_id]
            for rel_id in graph.relationships(
                container_id, "RequirementConstraintMembership", "OwningMembership", "FeatureMembership"
            ):
                rel_kind = graph.kind(rel_id)
                if rel_kind == "RequirementConstraintMembership" and graph.by_id[rel_id].get("kind") == "assumption":
                    continue
                child = graph.member_of(rel_id)
                if child is None or child not in graph.by_id:
                    continue
                child_kind = graph.kind(child)
                if child_kind == "RequirementUsage":
                    child_req_cache[container_id] = True
                    return True
                if (
                    rel_kind == "RequirementConstraintMembership"
                    and child_kind == "ConstraintUsage"
                    and not graph.by_id[child].get("declaredName")
                ):
                    for general in graph.generals(child, "ReferenceSubsetting"):
                        ref_target = graph._unwrap_feature_chain(general)
                        if ref_target in graph.by_id and graph.kind(ref_target) == "RequirementUsage":
                            child_req_cache[container_id] = True
                            return True
            child_req_cache[container_id] = False
            return False

        def _is_concrete_leaf_requirement(eid: str) -> bool:
            if graph.kind(eid) != "RequirementUsage" or not graph.obligation_context(eid):
                return False
            elem = graph.by_id[eid]
            if elem.get("isVariation") is True:
                return False
            has_own_name = bool(elem.get("declaredName") or elem.get("declaredShortName"))
            if not has_own_name:
                # Exclude anonymous `require reqFoo;` ReferenceSubsetting shadows and unnamed usages.
                if not elem.get("name") or graph.generals(eid, "ReferenceSubsetting"):
                    return False
            if _owns_child_requirement(eid):
                return False
            # Walk typing RequirementDefinition lineage to exclude container/slot usages (such as
            # `adasRequirements : ADASRequirements`) and non-requirement kernel classifiers
            # (`StakeholderNeedCandidate` / `Need`, `ProblemStatement`, `EvidenceContract`).
            direct_types = graph.generals(eid, "FeatureTyping")
            seen_defs: set[str] = set()
            queue = list(direct_types)
            while queue:
                defn = queue.pop(0)
                if defn in seen_defs or defn not in graph.by_id:
                    continue
                seen_defs.add(defn)
                if defn in excluded_req_defs or defn in self.projection_root_ids:
                    return False
                if _owns_child_requirement(defn):
                    return False
                for sup in graph.generals(defn, "Subclassification", "Specialization"):
                    if sup not in seen_defs:
                        queue.append(sup)
            if not direct_types:
                short_name = graph.short_name(eid) or ""
                if short_name.startswith(_NON_REQUIREMENT_SHORT_PREFIXES):
                    return False
            return True

        active_requirements: list[dict[str, Any]] = []
        active_verification_cases: list[dict[str, Any]] = []
        for eid in sorted(graph.by_id, key=graph.order.__getitem__):
            if graph.sources[eid] not in asset_sources:
                continue
            elem_kind = graph.kind(eid)
            if elem_kind in _REQUIREMENT_KINDS:
                if not _is_concrete_leaf_requirement(eid):
                    continue
                is_on, mode, _ = evaluate_element(eid)
                if is_on:
                    active_requirements.append({
                        "element_id": eid,
                        "name": graph.name(eid),
                        "short_name": graph.short_name(eid),
                        "kind": elem_kind,
                        "source": graph.sources[eid],
                        "binding_mode": mode,
                    })
            elif elem_kind in _VERIFICATION_KINDS:
                is_on, mode, _ = evaluate_element(eid)
                if is_on:
                    verified = [graph.label(req) for req in graph.verified_requirements(eid)]
                    active_verification_cases.append({
                        "element_id": eid,
                        "name": graph.name(eid),
                        "short_name": graph.short_name(eid),
                        "kind": elem_kind,
                        "source": graph.sources[eid],
                        "binding_mode": mode,
                        "verified_requirements": verified,
                    })

        return {
            "active_elements": sorted(active_elements, key=lambda item: (item["source"], item["name"] or "",
                                                                         item["element_id"])),
            "inactive_elements": sorted(inactive_elements, key=lambda item: (item["source"], item["name"] or "",
                                                                             item["element_id"])),
            "active_requirements": active_requirements,
            "active_verification_cases": active_verification_cases,
            "optional_resolutions": sorted(optional_resolutions,
                                           key=lambda item: (item["projection_owner"] or "", tuple(item["path"]))),
        }

    # -- report ----------------------------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        graph = self.graph
        feature_rows = []
        for item in sorted(self.features.values(), key=lambda feature: feature.order):
            row: dict[str, Any] = {
                "path": item.path, "name": item.name, "short_name": item.short_name, "element_id": item.identifier,
                "owner": self.path(item.owner), "multiplicity": item.multiplicity.to_dict(),
                "group": self.path(item.group), "members": [self.path(member) for member in item.members],
                "binding_time": item.binding_time, "unassigned": item.unassigned,
            }
            if self.has_extended_features:
                row["is_authoritative"] = item.is_authoritative
                if item.external_representation is not None:
                    row["external_representation"] = item.external_representation
            feature_rows.append(row)
        report: dict[str, Any] = {
            "tree": {"name": graph.name(self.tree), "short_name": graph.short_name(self.tree),
                     "element_id": self.tree, "source": graph.sources[self.tree]},
            "projection": self.projection,
            "features": feature_rows,
            "constraints": [
                {"kind": item.kind, "short_name": item.short_name, "element_id": item.identifier,
                 "owner": self.path(item.owner), "operand_a": [self.path(feature) for feature in item.operand_a],
                 "operand_b": [self.path(feature) for feature in item.operand_b],
                 "pair_exclusion": item.pair_exclusion}
                for item in sorted(self.constraints, key=lambda constraint: graph.order[constraint.identifier])
            ],
            "bindings": self.bindings,
            "derivations": [
                {"derivation": item.name, "short_name": item.short_name, "element_id": item.identifier,
                 "derived_variation": graph.name(item.variation), "derived_variation_id": item.variation,
                 "source_groups": [self.path(group) for group in item.source_groups],
                 "rules": [{"rule": rule["rule"], "element_id": rule["element_id"],
                            "premises": [self.path(premise) for premise in rule["premises"]],
                            "result": graph.name(rule["result"]), "result_id": rule["result"]}
                           for rule in item.rules]}
                for item in self.derivations
            ],
            "agreement": self.agreement,
            "correspondences": [
                {"feature": self.path(client), **item,
                 **({"family_id": client, "family_path": self.path(self.family_usages[client])}
                    if client in self.family_usages else {})}
                for client in sorted(self.correspondences, key=graph.order.__getitem__)
                for item in self.correspondences[client]
            ],
            "integrity_errors": list(self.errors),
        }
        if self.has_extended_features:
            if len(self.projections) > 1:
                report["projections"] = list(self.projections)
            if self.element_bindings:
                report["element_bindings"] = list(self.element_bindings)
            if self.derived_variant_bindings:
                report["derived_variant_bindings"] = list(self.derived_variant_bindings)
            if self.sub_tree_sources:
                report["sub_tree_sources"] = sorted(self.sub_tree_sources)
            if self.connected_sources:
                report["connected_sources"] = sorted(self.connected_sources)
        return report


# -- configurations ----------------------------------------------------------------------


@dataclass
class _Setting:
    usage: str
    multiplicity: Multiplicity
    listed: list[str] | None  # the tree features a group setting lists as its value


class _Configuration:
    """One feature configuration of a tree, decided against its feature model."""

    def __init__(self, model: _FeatureModel, identifier: str) -> None:
        self.model, self.identifier = model, identifier
        self.graph, self.identity = model.graph, model.identity
        self.settings: dict[str, _Setting] = {}
        self.reasons: list[dict[str, Any]] = []
        self.description: str | None = None
        self.projection_name: str | None = None
        self.derived = model.derived_targets()
        self._read(identifier, None)

    def reason(self, code: str, detail: str, *, features: Iterable[str] = (), **extra: Any) -> None:
        """Record a rejection with the tree features it applies to (their paths), as data beside its prose."""
        self.reasons.append({"code": code, "class": REASON_CLASSES[code], "detail": detail,
                             "features": sorted(features), **extra})

    def _variations(self, elements: Iterable[str]) -> list[str]:
        """The derived variations that ``elements`` (derived variations or their variants) belong to, by name."""
        return sorted({str(self.graph.name(self.model.variation_of(item) or item)) for item in elements})

    def _read(self, owner: str, scope: str | None) -> None:
        """The members of the configuration (``scope`` None) or of the setting of tree feature ``scope``."""
        graph, identity, model = self.graph, self.identity, self.model
        top = scope is None
        for relationship in graph.relationships(owner):
            kind = graph.kind(relationship)
            if kind in _SKIPPED:
                continue
            if kind == "Annotation":
                for metadata in reference_ids(graph.by_id[relationship].get("ownedRelatedElement")):
                    self._metadata(metadata, top)
                continue
            if kind == "FeatureValue":
                if top:
                    raise PlemlShapeError(f"configuration {graph.label(owner)} carries a value")
                continue  # read with the setting
            member = graph.member_of(relationship)
            if member is None or member not in graph.by_id:
                raise PlemlShapeError(f"a membership of configuration {graph.label(self.identifier)} has no member")
            member_kind = graph.kind(member)
            if member_kind in {"MultiplicityRange", "Comment"}:
                continue
            if member_kind == "Documentation":
                if top:
                    if self.description is not None:
                        raise PlemlShapeError(f"configuration {graph.label(owner)} has more than one doc")
                    self.description = str(graph.by_id[member].get("body") or "")
                continue
            if member_kind == "MetadataUsage":
                self._metadata(member, top)
                continue
            if member_kind in {"AttributeUsage", "ReferenceUsage"} and identity.binding_time in graph.generals(member, "Redefinition"):
                if not top:
                    raise PlemlShapeError("a feature setting redefines the binding time")
                if model._life_cycle(member) != "Development":
                    raise PlemlShapeError(f"configuration {graph.label(owner)} binds later than Development; "
                                          "stage-aware evaluation is not supported")
                continue
            references = set(graph.generals(member))
            try:
                references |= {item for item in graph.value_referents(member) if isinstance(item, str)}
            except PlemlShapeError:
                pass
            member_metadata = set(identity.metadata_kinds(member))
            is_feature = (member_kind in {"OccurrenceUsage", "PartUsage"}
                          and bool({"FeatureMetadata", "FeatureTreeMetadata"} & member_metadata))
            if not is_feature:
                if references & self.derived:
                    self.reason("derived-variant-not-selectable", f"{graph.label(member)} chooses a derived variant; "
                                "derived variants are never configured",
                                variations=self._variations(references & self.derived))
                else:
                    self.reason("not-a-feature", f"{graph.label(member)} is no feature: a feature configuration owns "
                                "only features")
                continue
            allowed_typings = {identity.lib["Feature"], identity.lib["FeatureTree"], *model.composed_tree_defs}
            for typing in identity.typings(member):
                if typing not in allowed_typings:
                    raise PlemlShapeError(f"setting {graph.label(member)} is typed by {graph.label(typing)}; a PLEML "
                                          "feature is typed by the library's Feature only, never by a product-line "
                                          "characteristic")
            redefined = graph.generals(member, "Redefinition")
            if len(redefined) != 1:
                raise PlemlShapeError(f"setting {graph.label(member)} redefines {len(redefined)} features")
            feature = redefined[0]
            expected_owner = model.tree if top else scope
            if feature not in model.features or model.features[feature].owner != expected_owner:
                if feature in self.derived:
                    self.reason("derived-variant-not-selectable", f"{graph.label(member)} redefines a derived variant",
                                variations=self._variations([feature]))
                else:
                    self.reason("unknown-feature", f"{graph.label(member)} redefines {graph.label(feature)}, which is "
                                "no feature of the tree at this place")
                continue
            if feature in self.settings:
                raise PlemlShapeError(f"configuration {graph.label(self.identifier)} sets {model.path(feature)} twice")
            multiplicity = graph.multiplicity(member)
            if multiplicity is None:
                raise PlemlShapeError(f"the setting of {model.path(feature)} states no multiplicity")
            listed = None
            if graph.value_expression(member) is not None:
                listed = []
                for referent in graph.value_referents(member):
                    if isinstance(referent, _Outside):
                        raise PlemlShapeError(f"the setting of {model.path(feature)} lists an element outside the set")
                    mapped = [referent] if referent in model.features else graph.generals(referent, "Redefinition")
                    if len(mapped) != 1 or mapped[0] not in model.features:
                        raise PlemlShapeError(f"the setting of {model.path(feature)} lists no tree feature")
                    listed.append(mapped[0])
            self.settings[feature] = _Setting(member, multiplicity, listed)
            self._read(member, feature)

    def _metadata(self, metadata: str, top: bool) -> None:
        identity = self.identity
        kind = identity.metadata_kind(metadata)
        if ((kind == "FeatureConfigurationMetadata" and top)
                or (kind in {"FeatureMetadata", "FeatureTreeMetadata"} and not top)):
            return
        if kind == "kernel:projection_name" and top:
            if self.projection_name is not None:
                raise PlemlShapeError("the configuration carries more than one projection name")
            fields, others = identity.record_fields(metadata, "projection_name")
            name_field = fields.get(identity.vocabulary.projection_name_field)
            if others or name_field is None:
                raise PlemlShapeError("the configuration projection metadata is not one projection name")
            value = self.graph.literal(name_field)
            self.projection_name = value if isinstance(value, str) else str(value)
            if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
                self.reason("configuration-metadata", "the projection name must be a valid unquoted SysML identifier")
            return
        raise PlemlShapeError(f"unsupported metadata {kind} in configuration {self.graph.label(self.identifier)}")

    def decide(self) -> dict[str, Any]:
        model, graph = self.model, self.graph
        states: dict[str, str] = {}
        selected: set[str] = set()
        for feature in sorted(model.features.values(), key=lambda item: item.order):
            parent_on = feature.owner == model.tree or feature.owner in selected
            setting = self.settings.get(feature.identifier)
            if setting is not None:
                multiplicity = setting.multiplicity
                if feature.is_group and multiplicity != NONE and multiplicity.lower < 1:
                    raise PlemlShapeError(f"the group setting of {feature.path} must be [0] or have a lower bound of "
                                          "at least 1")
                if not feature.is_group and multiplicity not in (EXACTLY_ONE, NONE):
                    raise PlemlShapeError(f"the setting of {feature.path} is neither [0] nor [1]")
                on = multiplicity != NONE
                state = "enabled" if on else "disabled"
                if on and not parent_on:
                    self.reason("orphan-selection", f"{feature.path} is selected, its owner "
                                                    f"{model.path(feature.owner)} is not", features=[feature.path])
                elif not on and feature.multiplicity.lower >= 1 and parent_on:
                    self.reason("lower-bound", f"mandatory {feature.path} is deselected", features=[feature.path])
                if on and feature.multiplicity.upper == 0:
                    self.reason("upper-bound", f"{feature.path} admits no selection", features=[feature.path])
            elif not parent_on:
                on, state = False, "absent"
            elif feature.multiplicity.lower >= 1:
                on, state = True, "implied"
            else:
                on, state = False, "omitted"
            states[feature.path] = state
            if on:
                selected.add(feature.identifier)

        for feature in model.features.values():
            if not feature.is_group:
                continue
            members = [item for item in feature.members if item in selected]
            setting = self.settings.get(feature.identifier)
            if setting is not None and setting.listed is not None and set(setting.listed) != set(members):
                raise PlemlShapeError(f"group {feature.path} lists {sorted(str(model.path(item)) for item in setting.listed)}"
                                      f" but selects {sorted(str(model.path(item)) for item in members)}")
            if feature.identifier not in selected:
                if members:
                    self.reason("upper-bound", f"group {feature.path} is not selected but selects members",
                                features=[feature.path])
                continue
            for bound in [feature.multiplicity] + ([setting.multiplicity] if setting else []):
                if len(members) < bound.lower:
                    self.reason("lower-bound", f"group {feature.path} selects {len(members)} of {bound.text()}",
                                features=[feature.path])
                    break
                if bound.upper is not None and len(members) > bound.upper:
                    self.reason("upper-bound", f"group {feature.path} selects {len(members)} of {bound.text()}",
                                features=[feature.path])
                    break

        # PLEML's nodeFeaturesAreSet compares the binding time of each direct suboccurrence of the
        # configuration with the configuration's own (PLEML.sysml:95-104). DE4SDV applies it to every
        # selected feature, at any depth (the module docstring).
        for feature in model.features.values():
            if feature.identifier in selected and LIFE_CYCLE[feature.binding_time] > LIFE_CYCLE["Development"]:
                self.reason("binding-time", f"{feature.path} binds at {feature.binding_time}, later than the "
                                            "Development configuration", features=[feature.path])

        # Proxy-feature consistency within the evaluated tree (composed sub-trees)
        for proxy_id, (target_tree, target_id) in model.proxy_links.items():
            if target_tree == model.tree and target_id in model.features:
                if (proxy_id in selected) != (target_id in selected):
                    self.reason("proxy-mismatch", f"proxy {model.path(proxy_id)} disagrees with authoritative "
                                f"{model.path(target_id)}",
                                features=[str(model.path(proxy_id)), str(model.path(target_id))], kind="proxy")

        for constraint in model.constraints:
            label = {"constraint": constraint.short_name, "kind": constraint.kind}
            operand_b = set(constraint.operand_b)
            if constraint.kind == "requires" and constraint.owner in selected and not operand_b <= selected:
                self.reason("constraint", f"{model.path(constraint.owner)} requires "
                            f"{sorted(str(model.path(item)) for item in operand_b - selected)}",
                            features=[str(model.path(item)) for item in {constraint.owner} | (operand_b - selected)],
                            **label)
            elif constraint.kind == "xor" and constraint.owner in selected and operand_b & selected:
                code = "pair-exclusion" if constraint.pair_exclusion else "constraint"
                self.reason(code, f"{model.path(constraint.owner)} excludes "
                            f"{sorted(str(model.path(item)) for item in operand_b & selected)}",
                            features=[str(model.path(item)) for item in {constraint.owner} | (operand_b & selected)],
                            **label)
            elif (constraint.kind == "implies" and set(constraint.operand_a) <= selected
                  and not operand_b <= selected):
                self.reason("constraint", f"{sorted(str(model.path(item)) for item in constraint.operand_a)} implies "
                            f"{sorted(str(model.path(item)) for item in operand_b - selected)}",
                            features=[str(model.path(item))
                                      for item in set(constraint.operand_a) | (operand_b - selected)], **label)

        if model.errors:
            self.reason("model-integrity", f"the feature model fails {len(model.errors)} integrity checks")

        derived_variants: list[dict[str, Any]] = []
        if not self.reasons:
            for binding in model.bindings:
                if binding["feature_id"] in selected:
                    entry: dict[str, Any] = {
                        "variation": binding["variation"], "variant": binding["variant"],
                        "variant_id": binding["variant_id"], "binding": binding["binding"],
                    }
                    if model.has_extended_features:
                        var_id = binding["variation_id"]
                        reach = model.projection_reachability.get(var_id)
                        entry["variation_kind"] = graph.kind(var_id)
                        if reach is not None:
                            entry["variation_path"] = list(reach[1])
                            entry["variation_path_kinds"] = list(reach[3])
                            entry["projection_owner"] = f"{reach[0]['package']}::{reach[0]['owner']}"
                    derived_variants.append(entry)
            for derivation in model.derivations:
                matches = [rule for rule in derivation.rules if set(rule["premises"]) <= selected]
                if not matches:
                    self.reason("derivation-no-rule", f"{derivation.label} has no rule for the selected features",
                                derivation=derivation.label)
                elif len(matches) > 1:
                    self.reason("derivation-ambiguous", f"{derivation.label} has {len(matches)} matching rules: "
                                f"{sorted(rule['rule'] for rule in matches)}", derivation=derivation.label)
                else:
                    entry = {
                        "variation": graph.name(derivation.variation),
                        "variant": graph.name(matches[0]["result"]),
                        "variant_id": matches[0]["result"], "rule": matches[0]["rule"],
                        "derivation": derivation.label,
                    }
                    if model.has_extended_features:
                        reach = model.projection_reachability.get(derivation.variation)
                        entry["variation_kind"] = graph.kind(derivation.variation)
                        if reach is not None:
                            entry["variation_path"] = list(reach[1])
                            entry["variation_path_kinds"] = list(reach[3])
                            entry["projection_owner"] = f"{reach[0]['package']}::{reach[0]['owner']}"
                    derived_variants.append(entry)
            if self.reasons:
                derived_variants = []
        # Admission requires validity: the governed members are valid configurations, as a derivation applies
        # to a valid configuration only. An invalid one keeps the rest of its admission record.
        admission = model.admission(selected)
        if self.reasons:
            classes = ", ".join(sorted({reason["class"] for reason in self.reasons}))
            admission = {**admission, "admitted": False,
                         "reasons": [f"invalid configuration: {classes}", *admission["reasons"]]}
        derived_sorted = sorted(derived_variants, key=lambda item: (
            item["variation"], item.get("projection_owner") or "", tuple(item.get("variation_path") or ()),
            item["variant_id"],
        ))
        decision: dict[str, Any] = {
            "configuration": graph.name(self.identifier),
            "element_id": self.identifier,
            "source": graph.sources[self.identifier],
            "projection_name": self.projection_name,
            "description": self.description,
            "valid": not self.reasons,
            "reasons": sorted(self.reasons, key=lambda item: (item["class"], item.get("constraint") or "",
                                                              item["detail"])),
            "admission": admission,
            "selected": sorted(str(model.path(item)) for item in selected),
            "states": states,
            "derived_variants": derived_sorted,
        }
        if model.has_extended_features:
            resolved = model.resolve_member_assets(selected, derived_sorted) if not self.reasons else {
                "active_elements": [], "inactive_elements": [], "active_requirements": [],
                "active_verification_cases": [], "optional_resolutions": [],
            }
            decision.update(resolved)
        return decision


# -- entry point -------------------------------------------------------------------------


def _refuse_unread_dependencies(graph: _Graph, identity: _Identity, model_sources: Sequence[str],
                                models: Sequence[_FeatureModel], scope: _GovernedScope | None) -> None:
    """Every dependency of the model documents is read by at least one owning tree; none is ever skipped silently.

    A dependency owned by a sub-tree that is composed into a parent tree may be
    read by both that sub-tree and its composing parent tree; unrelated trees
    sharing a dependency remain refused.
    """
    readers: dict[str, list[_FeatureModel]] = {}
    for model in models:
        for dependency in model.consumed:
            readers.setdefault(dependency, []).append(model)
    derived = set().union(*(model.derived_targets() for model in models))
    roles = {"FeatureBinding": "binding", "kernel:derived_variation": "derived variation",
             "kernel:derivation_rule": "derivation rule",
             "kernel:derived_variant_binding": "derived variant binding"}
    for dependency in sorted(graph.by_id, key=graph.order.__getitem__):
        if graph.kind(dependency) != "Dependency" or graph.sources[dependency] not in model_sources:
            continue
        reading_models = readers.get(dependency, [])
        count = len(reading_models)
        if count == 1:
            continue
        label = graph.label(dependency)
        kinds = [roles[kind] for kind in identity.metadata_kinds(dependency) if kind in roles]
        what = kinds[0] if kinds else "correspondence"
        if count > 1:
            # Permitted only when every pair of reading trees participates in one composition hierarchy.
            composed_all = all(
                other.tree in model.composed_tree_defs or model.tree in other.composed_tree_defs
                or bool(model.composed_tree_defs & other.composed_tree_defs)
                for idx, model in enumerate(reading_models)
                for other in reading_models[idx + 1:]
            )
            if composed_all:
                continue
            raise PlemlShapeError(f"{what} {label} is read by {count} feature trees")
        if what == "correspondence" and scope is None:
            raise PlemlShapeError(f"correspondence {label} cannot be read: the governed scope is not among the "
                                  "evaluated elements, so admission cannot be decided")
        suppliers = graph.endpoints(dependency, "supplier", "target")
        if what == "binding" and set(suppliers) & derived:
            raise PlemlShapeError(f"binding {label} targets the derived variant "
                                  f"{', '.join(graph.label(item) for item in suppliers)}; derived variants are never "
                                  "bound")
        if what == "derived variant binding":
            raise PlemlShapeError(f"derived variant binding {label} targets "
                                  f"{', '.join(graph.label(item) for item in suppliers) or 'nothing'}, which is not "
                                  "a variant of a derived variation")
        ends = graph.endpoints(dependency, "client", "source") if what == "correspondence" else suppliers
        raise PlemlShapeError(f"{what} {label} names no feature of a feature tree: "
                              f"{', '.join(graph.label(item) for item in ends) or 'nothing'}")


def _trees_and_configurations(graph: _Graph, identity: _Identity,
                              model_sources: Sequence[str]) -> tuple[dict[str, str | None], dict[str, str]]:
    """The feature trees, each with the feature model that names it, and the tree of each configuration.

    A tree is a ``#featureTree`` definition, whose features the definition
    owns, or a tree usage with a body. A tree usage typed by a tree
    definition and without a body names that definition, and its owner is
    the tree's feature model (or a composing parent tree/feature). Pure
    composed sub-tree definitions without their own feature model or standalone
    configurations are evaluated inside their composing parent tree.
    """
    definitions, usages, configurations = [], [], []
    for identifier, element in graph.by_id.items():
        if graph.sources[identifier] not in model_sources:
            continue
        kind = element["@type"]
        if kind not in {"OccurrenceUsage", "PartUsage", "OccurrenceDefinition", "PartDefinition"}:
            continue
        kinds = identity.metadata_kinds(identifier)
        if kind.endswith("Definition"):
            if "FeatureTreeMetadata" in kinds:
                definitions.append(identifier)
            continue
        generals = set(graph.generals(identifier, "Subsetting"))
        if "FeatureConfigurationMetadata" in kinds or generals & identity.library_usages["featureConfigurations"]:
            configurations.append(identifier)
        elif "FeatureTreeMetadata" in kinds or generals & identity.library_usages["featureTrees"]:
            usages.append(identifier)
    roots: dict[str, str | None] = {definition: None for definition in definitions}
    usage_root: dict[str, str] = {}
    composed_sub_defs: set[str] = set()
    for usage in usages:
        owner = graph.owner(usage)
        owner_kind = graph.kind(owner) if owner is not None else None
        owner_meta = set(identity.metadata_kinds(owner)) if owner is not None else set()
        # A #featureTree usage nested inside a #featureTree or #feature is a composed sub-tree, not a top-level root.
        if owner is not None and bool({"FeatureTreeMetadata", "FeatureMetadata"} & owner_meta):
            for typing in identity.typings(usage):
                if typing in roots:
                    composed_sub_defs.add(typing)
            continue
        typed = [item for item in identity.typings(usage) if item in roots]
        body = [member for member in graph.members(usage, "FeatureMembership")
                if graph.kind(member) in {"OccurrenceUsage", "PartUsage", "AssertConstraintUsage"}]
        if typed and (len(typed) != 1 or body):
            raise PlemlShapeError(f"tree usage {graph.label(usage)} must be typed by one tree definition and have "
                                  "no body")
        root = typed[0] if typed else usage
        roots.setdefault(root, None)
        usage_root[usage] = root
        if owner is not None and owner_kind in {"OccurrenceDefinition", "OccurrenceUsage"}:
            if "FeatureModelMetadata" not in owner_meta:
                raise PlemlShapeError(f"{graph.label(owner)} owns a feature tree but is no #featureModel")
            if roots[root] not in (None, owner):
                raise PlemlShapeError(f"tree {graph.label(root)} is named by two feature models")
            roots[root] = owner
    if not roots:
        raise PlemlShapeError("the model documents declare no feature tree")
    tree_of = {}
    for configuration in configurations:
        candidates = {item for item in identity.typings(configuration) if item in definitions}
        candidates |= {usage_root[item] for item in graph.generals(configuration, "Subsetting") if item in usage_root}
        if len(candidates) != 1:
            raise PlemlShapeError(f"configuration {graph.label(configuration)} is typed by "
                                  f"{'no' if not candidates else len(candidates)} feature tree"
                                  f"{'s' if len(candidates) > 1 else ''}")
        tree_of[configuration] = candidates.pop()
    for configuration in configurations:
        if not set(identity.typings(configuration)) & set(definitions):
            continue  # the library's form, owned by its feature model
        document = graph.sources[configuration]
        sharing = [item for item in configurations if graph.sources[item] == document]
        if len(sharing) != 1 or any(graph.sources[root] == document for root in roots):
            raise PlemlShapeError(f"{document} holds {len(sharing)} configurations; a configuration typed by its tree "
                                  "definition has a file of its own")
    configured_trees = set(tree_of.values())
    for sub_def in list(composed_sub_defs):
        if roots.get(sub_def) is None and sub_def not in configured_trees:
            roots.pop(sub_def, None)
    ordered = dict(sorted(roots.items(), key=lambda item: graph.order[item[0]]))
    return ordered, tree_of


def kernel_bindings(contract: Any, elements: Iterable[dict[str, Any]], element_sources: Mapping[str, str], *,
                    vocabulary: KernelVocabulary = KERNEL) -> dict[str, str]:
    """The vocabulary's kernel classes as ingestion binds them (``validate_ontology_bindings``, ADR 0011).

    ``contract`` is the model-built kernel contract of the tree. A class that
    is not ``mapped`` stays unbound; an ambiguous one is refused.
    """
    from .validation import validate_ontology_bindings

    names = {name for _, name, _ in vocabulary.all_definitions().values()}
    report = validate_ontology_bindings(contract, list(elements), dict(element_sources))
    bindings = {}
    for entry in report.entries:
        if entry.ontology_class not in names:
            continue
        if entry.status == "ambiguous":
            raise PlemlShapeError(f"the kernel class {entry.ontology_class} binds {len(entry.element_ids)} elements")
        if entry.status == "mapped":
            bindings[entry.ontology_class] = entry.element_ids[0]
    return bindings


def evaluate(
    elements: Iterable[dict[str, Any]],
    element_sources: Mapping[str, str],
    *,
    model_sources: Sequence[str],
    library_source: str = LIBRARY_SOURCE,
    kernel_source: str = KERNEL_SOURCE,
    external_references: Iterable[Mapping[str, Any]] = (),
    kernel_bindings: Mapping[str, str] | None = None,
    kernel: KernelVocabulary = KERNEL,
    governed_scope: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate every feature tree and configuration declared in ``model_sources``.

    ``elements`` holds the model documents, the pinned library document and
    every document the models reference (the kernel and the shared assets).
    ``kernel_bindings`` maps the kernel classes to their validated element
    identities (see :func:`kernel_bindings`); an unbound kernel definition
    that a model uses is refused. ``governed_scope`` is the record of the
    production scope validator
    (:func:`de4sdv.sysml_api.product_line_scope.validate_scope_elements`);
    with it, every configuration is also decided for admission. Raises
    :class:`PlemlShapeError` on any shape it does not accept.
    """
    graph = _Graph(elements, element_sources, external_references)
    absent = sorted(set(model_sources) - set(graph.sources.values()))
    if absent:
        raise PlemlShapeError(f"model documents absent from the element set: {absent}")
    identity = _Identity(graph, library_source, kernel_source, kernel, kernel_bindings)
    identity.refuse_homonyms(model_sources)
    identity.refuse_about_metadata(model_sources)
    scope = _GovernedScope(governed_scope, graph) if governed_scope is not None else None
    roots, tree_of = _trees_and_configurations(graph, identity, model_sources)
    models = [_FeatureModel(identity, model_sources, root, owner, scope) for root, owner in roots.items()]
    for model in models:
        model.resolve_cross_tree(models)
    feature_models = []
    for model in models:
        decided = [_Configuration(model, item).decide()
                   for item in sorted((item for item, tree in tree_of.items() if tree == model.tree),
                                      key=graph.order.__getitem__)]
        feature_models.append({"feature_model": graph.name(model.definition), "element_id": model.definition,
                               **model.to_dict(), "configurations": decided})
    _refuse_unread_dependencies(graph, identity, model_sources, models, scope)
    return {
        "schema": SCHEMA,
        "library_source": library_source,
        "kernel_source": kernel_source,
        "kernel_bindings": {name: identity.kernel[role] for role, (_, name, _) in kernel.all_definitions().items()
                            if role in identity.kernel},
        "model_sources": sorted(model_sources),
        "admission_authority": scope.source if scope is not None else None,
        "feature_models": feature_models,
        "binding_time_scope": "Development-only",
        "native_expression_executed": False,
        "qualified": False,
    }

"""Relation checks: one implementation per relation, keyed by the relation's name.

A method check names the relation it checks, for example
``derivesRequirementFromNeed``. :func:`relation_checks` maps that name to the
implementation that finds, for one subject element of the bound model
revision, the elements the relation reaches and the witnesses that carry
it. An implementation reads only the model: the subject, the revision-scoped
index, the production traversal and the ingestion-validated kernel bindings
(ADR 0011). It takes no method-representation input (no selector, filter,
cardinality or phase), so any representation of the method that names
relations can use it. How many targets a check requires, and which targets
qualify for a method rule, stays with the method.

Two kinds of names:

- **Relations of the model-built semantic contract.** A relation with a
  SysML mapping is decided by the production traversal; its mechanics hold
  the relation to its declared domain and range, and a check never adds a
  second type contract. A successor relation whose carrier the successor
  profile pins as a connection definition is read from the ends of the
  connections typed by that carrier (the reviewed connection-end mechanics),
  so export-shaped connections stay readable; its targets are the ends in
  the relation's range lineage. A successor relation carried by native
  allocations (``allocatedTo``) is read from the ends of every
  ``AllocationUsage``, typed or not: an allocation counts for the one end
  pair of the relation its two ends ground in, and an end written as a
  feature chain (``a.b``) reads as its last chaining feature. Absence is not
  established while any allocation is unreadable: a subject without a
  counting allocation is then a model-witness problem, never a gap. Plain
  dependencies between the subject and an element of the class it must
  reach are near misses: reported, never witnesses. Non-kernel allocations
  in scope that ground in none of the end pairs are also named in the gap
  of an uncovered element and fail the declared allocation-validity check. A
  relation
  without a SysML mapping, or whose content is external at this revision, is
  method side: only a method or kernel change can supply it, so it is never
  reported as a model gap.
- **Native SysML v2 relations**, named by their keyword: ``frame`` (framed
  concerns), ``stakeholder``, ``subject`` and ``verify`` (requirements
  verified by the own or inherited objectives).

A result records a problem with a marker: ``kernel-binding:``,
``library-binding:``, ``governed-relation:`` or ``external-relation:`` for
method-side inputs, ``allocation-admission:`` for a check that the API
revision binding withholds while the admission of its relation has open
forward obligations, and ``model-witness:`` for engineering witnesses that
cannot be read, which the author can fix.

The module also reads the phase-8 signal-mapping control for the named checks
that judge it: the ports of an element that exchange an information item (a
directed feature of the port, of its definition or a conjugated definition's
original, of a feature it narrows, or of a port a connector connects it to),
the allocations typed by the kernel's ``SystemToSoftwareSignalMappingCandidate``
with their records and their ends' feature chains, and the VSS signals an
endpoint carries: the definitions that a metadata usage typed by COVESA_VSS's
``VssSignalMetadata`` annotates, the form of each signal in COVESA_VSS and
DE4SDV_VSS_Extensions. That metadata definition is a library pin, bound by
identity when an export is loaded (:data:`LIBRARY_PINS`); other metadata, or a
path in a doc or a string, is no VSS typing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping, TypeVar

_T = TypeVar("_T")

from de4sdv.sysml_api.errors import IdentityNotFoundError
from de4sdv.sysml_api.repository import reference_ids

from . import responsibility
from .increment_scope import (
    IncrementScope,
    ModelView,
    declares_no_element,
    ordered,
    scope_closure,
)
from .kernel_contract import KernelFileMapping

#: Problem marker of an input that the evaluation itself lacks, for example the source documents and the
#: external references of an export when the evaluation runs over the API. Only a change to the evaluation
#: supplies it, so it is method side.
EVALUATION_INPUT_PREFIX = "evaluation-input:"
#: Problem marker of a check that an API revision binding withholds because the kernel-vocabulary
#: admission of a relation it reads has open forward obligations. Distinct from
#: ``governed-relation:``, which marks a relation the method cannot read at all: only this marker is
#: the allocation-admission guard, so method parity excuses only the gates it names.
ALLOCATION_ADMISSION_PREFIX = "allocation-admission:"
#: Problem markers of inputs that only a method, kernel or evaluation change can supply.
METHOD_SIDE_PREFIXES = ("kernel-binding:", "library-binding:", "governed-relation:", "external-relation:",
                        ALLOCATION_ADMISSION_PREFIX, EVALUATION_INPUT_PREFIX)
#: Problem marker of engineering witnesses that exist but cannot be read.
MODEL_WITNESS_PREFIX = "model-witness:"


class MethodSideInput(Exception):
    """An input only the method or kernel can supply is missing."""

    def __init__(self, marker: str, detail: str) -> None:
        self.marker = marker
        self.detail = detail
        super().__init__(detail)


@dataclass(frozen=True)
class RelationResult:
    """What one relation reaches from one subject, and through which witnesses."""

    relation: str
    subject: str
    #: ``(target, witness)`` pairs in model order.
    hops: tuple[tuple[str, str], ...] = ()
    #: Empty, or a method-side / model-witness marker.
    problem: str = ""
    #: The problem in model terms.
    detail: str = ""
    #: The raw reason of a model-witness problem.
    reason: str = ""
    #: The statement, in model terms, that no target is reached.
    absent: str = ""
    #: Witnesses that exist but do not count, and why (only when no target).
    near_misses: tuple[str, ...] = ()

    @property
    def targets(self) -> list[str]:
        return list(dict.fromkeys(target for target, _witness in self.hops))

    @property
    def witnesses(self) -> list[str]:
        return list(dict.fromkeys(witness for _target, witness in self.hops))

    @property
    def method_side(self) -> bool:
        return self.problem.startswith(METHOD_SIDE_PREFIXES)


#: A relation check: the bound model view and one subject element.
RelationCheck = Callable[[ModelView, str], RelationResult]


# ---------------------------------------------------------------------------
# Model reading shared by the checks
# ---------------------------------------------------------------------------


def element_name(view: ModelView, element: str | None) -> str:
    """Qualified name of an element (its id when it has none); both resolve."""
    return view.label(element)


def membership_members(view: ModelView, owner: str, membership_type: str) -> list[str]:
    """Member elements of one membership kind owned by ``owner`` (model order)."""
    return [member for member, _relationship in _membership_hops(view, owner, membership_type)]


def _membership_hops(view: ModelView, owner: str, membership_type: str) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    for relationship in view.index.owned_relationships(owner, membership_type):
        for member in reference_ids(relationship.get("memberElement")):
            found.setdefault(member, str(relationship.get("@id")))
    return list(found.items())


def in_class(view: ModelView, element: str, ontology_class: str) -> bool:
    """Lineage membership through the validated kernel binding of a class."""
    try:
        return view.in_lineage(element, ontology_class)
    except IdentityNotFoundError as error:
        raise MethodSideInput(f"kernel-binding:{ontology_class}",
                              f"method side: no validated kernel binding for {ontology_class}: {error}")


def _declared_name(declaration: str) -> str:
    """``connection def X`` -> ``X``."""
    return str(declaration or "").rpartition(" ")[2]


def _connection_carrier(view: ModelView, relation: str) -> str | None:
    """Declared name of the connection definition the profile pins for a relation."""
    profile = getattr(view.contract, "profile", None) or {}
    pin = (profile.get("carriers") or {}).get(relation)
    declaration = str((pin or {}).get("declaration") or "")
    if not declaration.startswith("connection def "):
        return None
    return _declared_name(declaration)


def class_declaration(view: ModelView, ontology_class: str) -> str:
    """Declared name the profile pins for a class (the class name otherwise)."""
    profile = getattr(view.contract, "profile", None) or {}
    pin = (profile.get("classes") or {}).get(ontology_class)
    return _declared_name(pin["declaration"]) if pin and pin.get("declaration") else ontology_class


def _governed_hops(view: ModelView, relation: str, subject_id: str) -> tuple[list[Any], str]:
    """Traversal hops of one governed relation, or a model-witness problem.

    Raises :class:`MethodSideInput` when the relation has no SysML mapping,
    is external, or a class its strategy resolves has no kernel binding.
    """
    contract = view.contract
    try:
        mapping = contract.relationship_mapping(relation)
    except Exception as error:  # noqa: BLE001 - an unmapped relation is method side
        raise MethodSideInput(f"governed-relation:{relation}",
                              f"method side: governed relation {relation} has no SysML mapping ({error})")
    if mapping.strategy == "external":
        raise MethodSideInput(f"external-relation:{relation}",
                              f"method side: {relation} is external data; no native relation at this revision")
    config = mapping.configuration or {}
    # Classes the strategy itself resolves through kernel bindings; a
    # missing binding is method side, not a model gap.
    classes = [mapping.domain, config.get("connection_definition"),
               config.get("source_lineage_of"), config.get("target_lineage_of")]
    for ontology_class in [str(c) for c in classes if c]:
        try:
            file_mapped = isinstance(contract.mapping(ontology_class), KernelFileMapping)
        except Exception:  # noqa: BLE001 - not a class of this contract
            file_mapped = False
        if not file_mapped:
            continue
        try:
            view.traversal.class_lineage(ontology_class, view.elements)
        except IdentityNotFoundError as error:
            raise MethodSideInput(f"kernel-binding:{ontology_class}", f"method side: {error}")
    traversal = view.traversal
    # The traversal de-duplicates its accumulated unsupported records, so the
    # records of this one call are collected on a fresh list and merged back.
    accumulated = getattr(traversal, "unsupported", None)
    if accumulated is not None:
        traversal.unsupported = []
    try:
        hops = traversal.traverse(relation, view.element(subject_id), view.elements)
    except IdentityNotFoundError as error:
        return [], str(error)
    finally:
        if accumulated is not None:
            fresh = traversal.unsupported
            traversal.unsupported = accumulated + [r for r in fresh if r not in accumulated]
    added = [record for record in fresh if record.get("predicate") == relation] if accumulated is not None else []
    if added and not hops:
        return [], "; ".join(str(record.get("reason")) for record in added)
    return hops, ""


def _plural(ontology_class: str) -> str:
    return (ontology_class[:1].lower() + ontology_class[1:] + "s") if ontology_class else "targets"


def plain_dependency_near_misses(view: ModelView, relation: str, subject_id: str) -> tuple[str, ...]:
    """Plain dependencies that stand in for a derivation connection, which do not count.

    Applies to a derivation-connection relation read from its source side
    (for example ``derivesRequirementFromNeed``): a plain dependency from the
    subject to an element of the relation's target lineage is reported as a
    near miss, never as a witness.
    """
    try:
        mapping = view.contract.relationship_mapping(relation)
    except Exception:  # noqa: BLE001 - unmapped relations have no near misses
        return ()
    config = mapping.configuration or {}
    if mapping.strategy != "derivation-connection" or config.get("source_lineage_of") != mapping.domain:
        return ()
    target_class = str(config.get("target_lineage_of") or mapping.range or "")
    count = 0
    for dependency in view.index.elements_of_type("Dependency"):
        element = view.index.by_id[dependency]
        sources = reference_ids(element.get("client")) or reference_ids(element.get("source"))
        if subject_id not in sources:
            continue
        targets = reference_ids(element.get("supplier")) or reference_ids(element.get("target"))
        count += sum(1 for target in targets if view.in_lineage(target, target_class))
    if not count:
        return ()
    return (f"{count} plain dependency derivation(s) to {_plural(target_class)} do not count; only a "
            f"{config.get('connection_definition')} connection does",)


def connection_ends(view: ModelView) -> dict[str, tuple[tuple[str, ...], str]]:
    """Connection usage -> (connected usages in end order, problem), once per corpus."""

    def build() -> dict[str, tuple[tuple[str, ...], str]]:
        traversal = view.traversal
        index = view.index
        found: dict[str, tuple[tuple[str, ...], str]] = {}
        for connection in index.elements_of_type("ConnectionUsage"):
            element = index.by_id[connection]
            try:
                records = traversal._connection_end_records(element, index.by_id, index.graph)
                ends = tuple(
                    traversal._connected_usage_id(record["end_element_id"], index.graph, index.by_id)[0]
                    for record in records
                )
                found[connection] = (ends, "")
            except IdentityNotFoundError as error:
                found[connection] = ((), str(error))
        return found

    return view.index.memo("connection-ends", build)


#: The successor mechanism of a relation whose witnesses are native allocations.
NATIVE_ALLOCATION = "native-allocation"


def chained_feature(view: ModelView, feature: str) -> str:
    """A feature chain read as its last chaining feature; any other feature as itself.

    An end written ``a.b`` references a feature whose FeatureChaining
    relationships list the chained features in order (native KerML
    structure); the end names the feature the chain ends in. No name is read.
    Raises :class:`IdentityNotFoundError` when that feature is not in the bound
    revision.
    """
    chainings = view.index.owned_relationships(feature, "FeatureChaining")
    if not chainings:
        return feature
    last = reference_ids(chainings[-1].get("chainingFeature"))
    if not last or last[0] not in view.index.by_id:
        raise IdentityNotFoundError(f"feature chain {feature!r} ends in a feature that is not in the bound revision")
    return last[0]


def allocation_ends(view: ModelView) -> dict[str, tuple[tuple[str, ...], str]]:
    """Allocation usage -> (allocated features in end order, problem), once per corpus.

    The ends are read like connection ends (EndFeatureMembership -> authored
    ReferenceSubsetting); a feature-chain end reads as its last chaining feature.
    """

    def build() -> dict[str, tuple[tuple[str, ...], str]]:
        traversal = view.traversal
        index = view.index
        found: dict[str, tuple[tuple[str, ...], str]] = {}
        for allocation in index.elements_of_type("AllocationUsage"):
            element = index.by_id[allocation]
            try:
                records = traversal._connection_end_records(element, index.by_id, index.graph)
                ends = tuple(
                    chained_feature(view, traversal._connected_usage_id(
                        record["end_element_id"], index.graph, index.by_id)[0])
                    for record in records
                )
                found[allocation] = (ends, "")
            except IdentityNotFoundError as error:
                found[allocation] = ((), str(error))
        return found

    return view.index.memo("allocation-ends", build)


def native_allocation_rows(view: ModelView, relation: str | None = None) -> list[tuple[str, Mapping[str, Any]]]:
    """``(relation, end-pair row)`` of the served successor relations carried by native allocations."""
    profile = getattr(view.contract, "profile", None) or {}
    relations = profile.get("relations") or {}
    return [(name, row) for name in sorted(relations) if relation is None or name == relation
            for row in relations[name] or () if row.get("mechanism") == NATIVE_ALLOCATION]


def _end_classes(rows: list[tuple[str, Mapping[str, Any]]]) -> list[str]:
    """Every endpoint class of the end pairs, in row order."""
    return list(dict.fromkeys(str(row[key]) for _name, row in rows for key in ("sourceClass", "targetClass")))


def allocation_pairs(
    view: ModelView,
    relation: str,
    source: str,
    target: str,
    *,
    increment: IncrementScope | None = None,
    allocation_id: str | None = None,
) -> list[Mapping[str, Any]]:
    """The end pairs of ``relation`` an allocation from ``source`` to ``target`` grounds in (validated
    kernel lineage or structural layer anchors). When ``increment`` is given, ``Function`` endpoints
    must be performed or owned by that increment's ``systemOfInterest`` (or a composite part inside it).
    Raises :class:`MethodSideInput` when a class has no validated kernel binding."""
    context = responsibility.responsibilities(view, increment).get(allocation_id) if allocation_id else None
    if context and allocation_id is not None:
        if not context.paths or allocation_ends(view)[allocation_id][0] != (source, target):
            return []
    # A standalone application binds a subsystem root, not an extra leaf for phase 8.
    standalone = context and context.refined and any(
        p.source[-1] == source and p.target == (target,) for p in context.paths)
    return [row for _name, row in native_allocation_rows(view, relation)
            if endpoint_in_class(view, source, str(row["sourceClass"]), increment=increment)
            and (endpoint_in_class(view, target, str(row["targetClass"]), increment=increment)
                 or (standalone and row["sourceClass"] == "Function" and row["targetClass"] == "LogicalElement"))]


def allocation_hops(view: ModelView, relation: str, subject_id: str, *,
                    incoming: bool = False,
                    increment: IncrementScope | None = None) -> tuple[list[tuple[str, str]], list[str]]:
    """``(other end, witness)`` of the allocations of ``relation`` from (or, ``incoming``, to) the
    subject, and the allocations that cannot be read.

    An allocation counts when its two ends ground in one end pair of the relation (by validated
    kernel lineage or structural layer anchor). An allocation an end of which grounds in two
    endpoint classes of the relation (or sits under both LogicalArchitecture and
    PhysicalRealization anchors) counts for none and is reported as a problem. Every unreadable
    allocation of the revision is a problem, wherever it is: its ends are unknown, so it may be
    the one that reaches the subject (absence is not established while any allocation is unreadable).
    Raises :class:`MethodSideInput` when a class has no validated kernel binding.
    """
    rows = native_allocation_rows(view, relation)
    classes = _end_classes(rows)
    hops: list[tuple[str, str]] = []
    problems: list[str] = []
    contexts = responsibility.responsibilities(view, increment)
    for allocation, (ends, problem) in sorted(allocation_ends(view).items()):
        if problem:
            problems.append(f"{element_name(view, allocation)}: {problem}")
            continue
        if subject_id not in ends:
            continue
        if len(ends) != 2:
            problems.append(f"{element_name(view, allocation)}: {len(ends)} ends, a binary allocation has 2")
            continue
        source, target = ends
        if (target if incoming else source) != subject_id:
            continue
        context = contexts.get(allocation)
        if context and context.unreadable:
            detail = context.problem or "another application of this assignment cannot be read"
            problems.append(f"{element_name(view, allocation)}: {detail}")
        if context and not context.paths:
            continue

        overlap_anchors = [end for end in ends if has_overlapping_layer_anchors(view, end)]
        if overlap_anchors:
            problems.append(
                f"{element_name(view, allocation)}: {element_name(view, overlap_anchors[0])} sits under both "
                f"{LOGICAL_ARCHITECTURE_ANCHOR} and {PHYSICAL_REALIZATION_ANCHOR} anchors"
            )
            continue
        bad_phys = _unrecognized_physical_anchor_members(view)
        bad_phys_ends = [end for end in ends if end in bad_phys]
        if bad_phys_ends:
            problems.append(f"{element_name(view, allocation)}: {bad_phys[bad_phys_ends[0]]}")
            continue
        overlapping = [end for end in ends
                       if sum(1 for c in classes if endpoint_in_class(view, end, c, increment=increment)) > 1]
        if overlapping:
            problems.append(f"{element_name(view, allocation)}: {element_name(view, overlapping[0])} grounds in "
                            f"more than one of {', '.join(classes)}")
            continue
        other = source if incoming else target
        if (allocation_pairs(view, relation, source, target, increment=increment, allocation_id=allocation)
                and other not in (o for o, _a in hops)):
            hops.append((other, allocation))
    return hops, problems


def allocation_classes(
    view: ModelView,
    relation: str,
    subject_id: str,
    *,
    incoming: bool = False,
    increment: IncrementScope | None = None,
) -> list[str]:
    """The classes the subject's allocations of ``relation`` reach: the target classes of the end pairs
    whose source class the subject grounds in (or, ``incoming``, the source classes of the end pairs
    whose target class it grounds in)."""
    near, far = ("targetClass", "sourceClass") if incoming else ("sourceClass", "targetClass")
    return list(dict.fromkeys(str(row[far]) for _name, row in native_allocation_rows(view, relation)
                              if endpoint_in_class(view, subject_id, str(row[near]), increment=increment)))


def unreadable_allocations(problems: list[str]) -> str:
    """Why absence cannot be established: the allocations that cannot be read (the first three named)."""
    count = len(problems)
    return (f"{count} allocation{'' if count == 1 else 's'} cannot be read, so absence cannot be established: "
            + "; ".join(problems[:3]))


def ungrounded_allocations(
    view: ModelView,
    relation: str,
    subject_id: str,
    *,
    increment: IncrementScope | None = None,
) -> list[str]:
    """The other ends of the readable binary allocations between the subject and another element, in
    either direction, that ground in none of the end pairs of ``relation`` (model order)."""
    others: list[str] = []
    for allocation, (ends, problem) in sorted(allocation_ends(view).items()):
        if problem or len(ends) != 2 or subject_id not in ends or ends[0] == ends[1]:
            continue
        other = ends[1] if ends[0] == subject_id else ends[0]
        if not allocation_pairs(view, relation, *ends, increment=increment, allocation_id=allocation) and other not in others:
            others.append(other)
    return others


def allocation_near_misses(
    view: ModelView,
    relation: str,
    subject_id: str,
    classes: list[str],
    *,
    increment: IncrementScope | None = None,
) -> tuple[str, ...]:
    """What stands in for an allocation of ``relation`` from the subject and does not count: plain
    dependencies from the subject to an element of ``classes``, dependencies from such an element to the
    subject (the ``hasRelevantArchitecture`` shape), and allocations between the subject and another
    element that ground in none of the relation's end pairs."""
    outgoing = incoming = 0
    for dependency in view.index.elements_of_type("Dependency"):
        element = view.index.by_id[dependency]
        sources = reference_ids(element.get("client")) or reference_ids(element.get("source"))
        targets = reference_ids(element.get("supplier")) or reference_ids(element.get("target"))
        if subject_id in sources:
            outgoing += sum(1 for target in targets
                            if any(endpoint_in_class(view, target, c, increment=increment) for c in classes))
        if subject_id in targets:
            incoming += sum(1 for source in sources
                            if any(endpoint_in_class(view, source, c, increment=increment) for c in classes))
    named = " or ".join(_plural(class_declaration(view, c)) for c in classes)
    found = []
    if outgoing:
        found.append(f"{outgoing} plain dependency(ies) to {named} do not count; only an allocation does")
    if incoming:
        found.append(f"{incoming} dependency(ies) from {named} to it do not count; only an allocation does")
    others = [element_name(view, other)
              for other in ungrounded_allocations(view, relation, subject_id, increment=increment)]
    if others:
        found.append(f"{len(others)} allocation(s) between it and {', '.join(others[:3])} ground in no {relation} "
                     "end pair and do not count")
    return tuple(found)


# ---------------------------------------------------------------------------
# System-to-software signal mappings (the phase-8 control)
# ---------------------------------------------------------------------------

#: The kernel's non-claiming allocation from a logical signal responsibility to a software endpoint.
SIGNAL_MAPPING = "SystemToSoftwareSignalMappingCandidate"
#: The kernel's control record a signal mapping owns.
SIGNAL_MAPPING_RECORD = "LogicalToSoftwareSignalMappingRecord"
#: The kernel's disposition of a mapping record.
SIGNAL_MAPPING_DISPOSITION = "SignalMappingDisposition"
#: Root-only non-semantic architectural layer anchors (ADR 0011 validated kernel bindings).
ARCHITECTURE_LAYER_ANCHOR = "ArchitectureLayerAnchor"
LOGICAL_ARCHITECTURE_ANCHOR = "LogicalArchitecture"
PHYSICAL_REALIZATION_ANCHOR = "PhysicalRealization"
PHYSICAL_EE_REALIZATION_ANCHOR = "PhysicalEERealization"
PHYSICAL_SOFTWARE_REALIZATION_ANCHOR = "PhysicalSoftwareRealization"
#: Metatypes permitted to carry a root-only architectural layer anchor (never Package).
ANCHOR_ROOT_TYPES = frozenset({"PartDefinition", "PartUsage"})
#: Execution-environment domain library file and rigid infrastructure pins.
EXECUTION_ENVIRONMENTS_FILE = "textual-notation-of-model/packages/architecture/execution_environments.sysml"
COMPUTE_NODE = "DE4SDV_ExecutionEnvironments::ComputeNode"
OPERATING_SYSTEM = "DE4SDV_ExecutionEnvironments::OperatingSystem"
EXECUTION_RUNTIME = "DE4SDV_ExecutionEnvironments::ExecutionRuntime"
EXECUTION_ENVIRONMENT = "DE4SDV_ExecutionEnvironments::ExecutionEnvironment"
EXECUTION_INFRASTRUCTURE_PINS = (
    COMPUTE_NODE,
    OPERATING_SYSTEM,
    EXECUTION_RUNTIME,
)
#: The kernel's phase-8 typed allocation assigning a physical/software element to a compute node.
SOFTWARE_TO_NODE_ASSIGNMENT = "SoftwareToNodeAssignment"
#: The VSS signal metadata of COVESA_VSS, read by identity: the loader of an export binds it by ADR 0011's
#: file-mapped rule (metatype, declared name, serializer-recorded source document), never a check by name.
VSS_SIGNAL_METADATA = "COVESA_VSS::MetadataDefinitions::VssSignalMetadata"
#: The SAF reference catalogue: each of its concern and viewpoint definitions specializes the abstract
#: concern or viewpoint definition of its SAF domain, a row of the SAF grid (``<Domain>DomainConcern``,
#: ``<Domain>DomainViewpoint``); :func:`saf_domains` reads the domain through the library pins below.
SAF_CATALOGUE = "textual-notation-of-model/packages/methods/saf/SAF_Viewpoints.sysml"
#: The SAF domains, in the order of the grid's rows.
SAF_DOMAINS = ("ArchitectureManagement", "Operational", "Conceptual", "Physical", "SAFDevelopment")


def saf_domain_pin(domain: str, keyword: str) -> str:
    """The library pin of the abstract ``keyword`` (``concern`` or ``viewpoint``) definition of an SAF domain."""
    return f"SAF_Viewpoints::{domain}Domain{keyword.capitalize()}"


#: The library declarations the checks read by identity, by the name a result reports them under.
LIBRARY_PINS: Mapping[str, KernelFileMapping] = MappingProxyType({
    VSS_SIGNAL_METADATA: KernelFileMapping(
        file="textual-notation-of-model/libraries/covesa-vss-sysmlv2/COVESA_VSS.sysml",
        declaration="metadata def VssSignalMetadata"),
    COMPUTE_NODE: KernelFileMapping(
        file=EXECUTION_ENVIRONMENTS_FILE,
        declaration="part def ComputeNode"),
    OPERATING_SYSTEM: KernelFileMapping(
        file=EXECUTION_ENVIRONMENTS_FILE,
        declaration="part def OperatingSystem"),
    EXECUTION_RUNTIME: KernelFileMapping(
        file=EXECUTION_ENVIRONMENTS_FILE,
        declaration="part def ExecutionRuntime"),
    EXECUTION_ENVIRONMENT: KernelFileMapping(
        file=EXECUTION_ENVIRONMENTS_FILE,
        declaration="part def ExecutionEnvironment"),
    **{saf_domain_pin(domain, keyword): KernelFileMapping(
        file=SAF_CATALOGUE, declaration=f"{keyword} def {domain}Domain{keyword.capitalize()}")
       for domain in SAF_DOMAINS for keyword in ("concern", "viewpoint")},
})
#: The member of a VSS signal's metadata that names the signal (a feature of the bound definition).
VSS_PATH = "path"
_VSS_DEPTH = 4
#: The remedies' placeholders (de4sdv.semantic.remedies): a record member still holding one states nothing.
OWNER_PLACEHOLDER = "<owner>"
NEXT_ACTION_PLACEHOLDER = "<next action>"
SEMANTIC_SOURCE_PLACEHOLDER = "<what the item is, and why it is no VSS signal>"
REASON_PLACEHOLDER = "<why no information item crosses a software contract>"
REMEDY_PLACEHOLDERS = (OWNER_PLACEHOLDER, NEXT_ACTION_PLACEHOLDER, SEMANTIC_SOURCE_PLACEHOLDER, REASON_PLACEHOLDER)
#: A value that only marks the statement as still to come.
_TO_BE_DETERMINED = re.compile(r"(?:tbd|tbc|tba|todo|to do|fixme|to be (?:determined|defined|decided|confirmed)"
                               r"|\?+|\.{3}|\u2026|-+|\u2014)[.!]*", re.IGNORECASE)


def kernel_lineage(view: ModelView, ontology_class: str) -> frozenset[str]:
    """The validated kernel definition of a class and its specializations. Raises
    :class:`MethodSideInput` when the class has no validated kernel binding."""
    try:
        return view.index.specializations(view.kernel_element(ontology_class))
    except IdentityNotFoundError as error:
        raise MethodSideInput(f"kernel-binding:{ontology_class}",
                              f"method side: no validated kernel binding for {ontology_class}: {error}")


def library_lineage(view: ModelView, pin: str) -> frozenset[str]:
    """The bound library declaration of a pin and its specializations. Raises :class:`MethodSideInput`
    when the pin is unbound (no export bound it, or its file-mapped rule found no or several elements)."""
    try:
        return view.index.specializations(view.library_element(pin))
    except IdentityNotFoundError as error:
        raise MethodSideInput(f"library-binding:{pin}", f"method side: {error}")


# ---------------------------------------------------------------------------
# Structural layer discovery and domain infrastructure pins
# ---------------------------------------------------------------------------

_LAYER_LOGICAL = "logical"
_LAYER_PHYSICAL_EE = "physical-ee"
_LAYER_PHYSICAL_SW = "physical-sw"
_PHYSICAL_LAYERS = frozenset({_LAYER_PHYSICAL_EE, _LAYER_PHYSICAL_SW})
_NON_SYSTEM_ACTION_OWNERS = frozenset({
    "VerificationCaseDefinition",
    "VerificationCaseUsage",
    "UseCaseDefinition",
    "UseCaseUsage",
    "AnalysisCaseDefinition",
    "AnalysisCaseUsage",
})


def _optional_kernel_lineage(view: ModelView, ontology_class: str) -> frozenset[str]:
    """Kernel lineage when ``ontology_class`` is bound in ``view``, else empty (for synthetic fixtures
    predating the layer anchor bindings)."""
    try:
        return view.index.specializations(view.kernel_element(ontology_class))
    except IdentityNotFoundError:
        return frozenset()


def _norm_source(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def resolve_library_pin_lineage(view: ModelView, pin: str) -> frozenset[str]:
    """Lineage of a library pin via validated ``view.library_element`` binding, falling back to exact
    pinned ``(source, metatype, declaredName)`` identity (ADR 0011) for synthetic views without a
    populated library-binding table."""
    try:
        return view.index.specializations(view.library_element(pin))
    except IdentityNotFoundError:
        pass
    mapping = LIBRARY_PINS.get(pin)
    if mapping is None or not view.sources:
        return frozenset()
    decl = str(mapping.declaration or "").strip()
    if decl.startswith("part def "):
        metatype, name = "PartDefinition", decl[len("part def "):].strip()
    elif decl.startswith("metadata def "):
        metatype, name = "MetadataDefinition", decl[len("metadata def "):].strip()
    else:
        return frozenset()
    target_src = _norm_source(mapping.file)
    matches = [
        eid
        for eid in view.index.elements_of_type(metatype)
        if _norm_source(view.source_of(eid)) == target_src
        and str(view.element(eid).get("declaredName") or view.element(eid).get("name") or "") == name
    ]
    if len(matches) != 1:
        return frozenset()
    return view.index.specializations(matches[0])


def forbidden_logical_infrastructure_lineages(view: ModelView) -> dict[str, frozenset[str]]:
    """Named lineages forbidden inside ``#LogicalArchitecture`` roots and logical integration roots."""
    return {
        "ComputeNode": resolve_library_pin_lineage(view, COMPUTE_NODE),
        "OperatingSystem": resolve_library_pin_lineage(view, OPERATING_SYSTEM),
        "ExecutionRuntime": resolve_library_pin_lineage(view, EXECUTION_RUNTIME),
        "ExecutionEnvironment": resolve_library_pin_lineage(view, EXECUTION_ENVIRONMENT),
    }


def software_infrastructure_lineages(view: ModelView) -> dict[str, frozenset[str]]:
    """Software execution-infrastructure lineages forbidden inside ``#PhysicalEERealization`` roots."""
    return {
        "OperatingSystem": resolve_library_pin_lineage(view, OPERATING_SYSTEM),
        "ExecutionRuntime": resolve_library_pin_lineage(view, EXECUTION_RUNTIME),
    }


def compute_node_lineage(view: ModelView) -> frozenset[str]:
    """Hardware compute-node lineage from the bound
    ``DE4SDV_ExecutionEnvironments::ComputeNode`` library pin. Raises
    :class:`MethodSideInput` when unbound."""
    return library_lineage(view, COMPUTE_NODE)


def execution_infrastructure_lineage(view: ModelView) -> frozenset[str]:
    """Execution-infrastructure domain lineage (``ComputeNode``,
    ``OperatingSystem``, ``ExecutionRuntime``)."""
    found: set[str] = set()
    for pin in EXECUTION_INFRASTRUCTURE_PINS:
        found |= set(resolve_library_pin_lineage(view, pin))
    return frozenset(found)


def inside_execution_environment(view: ModelView, element_id: str) -> bool:
    """True when ``element_id`` is owned inside an ``ExecutionEnvironment`` definition or usage
    (for example ``EngineeringExecutionEnvironment`` System 2 hosts or PLE variation templates)."""
    env_lineage = resolve_library_pin_lineage(view, EXECUTION_ENVIRONMENT)
    if not env_lineage:
        return False
    cur = view.index.owner_of(element_id)
    seen: set[str] = set()
    while cur is not None and cur not in seen:
        seen.add(cur)
        if cur in env_lineage or (view.index.typed_by(cur) & env_lineage):
            return True
        cur = view.index.owner_of(cur)
    return False


def _direct_annotations(view: ModelView) -> Mapping[str, tuple[str, ...]]:
    """Annotated element id -> direct ``MetadataUsage`` ids (never inherited across ``:>``), once per corpus."""

    def build() -> Mapping[str, tuple[str, ...]]:
        index = view.index
        found: dict[str, list[str]] = {}
        for metadata in index.elements_of_type("MetadataUsage"):
            annotated = [
                target
                for relationship in index.owned_relationships(metadata, "Annotation")
                for target in reference_ids(relationship.get("annotatedElement"))
            ]
            owner = index.owner_of(metadata)
            targets = annotated or ([owner] if owner else [])
            for target in dict.fromkeys(targets):
                found.setdefault(target, []).append(metadata)
        return MappingProxyType({target: tuple(items) for target, items in found.items()})

    return view.index.memo("direct-metadata-annotations", build)


def annotated_with(view: ModelView, element_id: str, anchor_class: str) -> bool:
    """True iff ``element_id`` directly carries a ``MetadataUsage`` typed in ``anchor_class`` lineage.

    Per KerML non-inheritance of annotations, specialization (``:>``) of ``element_id`` is never walked.
    Raises :class:`MethodSideInput` when ``anchor_class`` has no validated kernel binding.
    """
    lineage = kernel_lineage(view, anchor_class)
    return any(view.index.typed_by(md) & lineage for md in _direct_annotations(view).get(element_id, ()))


def _annotated_with_lineage(view: ModelView, element_id: str, lineage: frozenset[str]) -> bool:
    if not lineage:
        return False
    return any(view.index.typed_by(md) & lineage for md in _direct_annotations(view).get(element_id, ()))


def anchor_roots(view: ModelView, anchor_class: str, *, scope: Iterable[str] | None = None) -> tuple[str, ...]:
    """All ``PartDefinition`` and ``PartUsage`` roots directly annotated with ``anchor_class`` (never
    ``Package``, preserving System 1 / System 2 isolation), optionally filtered to ``scope``."""
    lineage = kernel_lineage(view, anchor_class)
    return _anchor_roots_for_lineage(view, lineage, scope=scope)


def _anchor_roots_for_lineage(
    view: ModelView, lineage: frozenset[str], *, scope: Iterable[str] | None = None
) -> tuple[str, ...]:
    if not lineage:
        return ()
    scope_set = set(scope) if scope is not None else None
    found: list[str] = []
    for kind in ("PartDefinition", "PartUsage"):
        for candidate in view.index.elements_of_type(kind):
            if scope_set is not None and candidate not in scope_set:
                continue
            if _annotated_with_lineage(view, candidate, lineage):
                found.append(candidate)
    return tuple(ordered(view, found))


def is_variant_member(view: ModelView, element_id: str) -> bool:
    """True when ``element_id`` is owned through a SysML ``VariantMembership`` relationship."""
    element = view.index.by_id.get(element_id)
    if not element:
        return False
    for rel_id in reference_ids(element.get("owningRelationship")):
        rel = view.index.by_id.get(rel_id)
        if rel and str(rel.get("@type") or "") == "VariantMembership":
            return True
    return False


def _is_composite_part_usage(view: ModelView, element_id: str) -> bool:
    """Composite owned ``PartUsage``: excludes parameters, ends, ReferenceSubsetting refs, and ``ref part``."""
    element = view.element(element_id)
    if str(element.get("@type") or "") != "PartUsage":
        return False
    if declares_no_element(view, element_id):
        return False
    if element.get("isReference") is True or element.get("isComposite") is False:
        return False
    return True


def _is_composite_action_usage(view: ModelView, element_id: str) -> bool:
    """Composite owned ``ActionUsage``: excludes ``PerformActionUsage``, parameters, ends and references."""
    element = view.element(element_id)
    if str(element.get("@type") or "") != "ActionUsage":
        return False
    if declares_no_element(view, element_id):
        return False
    if element.get("isReference") is True or element.get("isComposite") is False:
        return False
    return True


def _same_package_types(view: ModelView, root_pkg: str | None, element_id: str) -> list[str]:
    """Typing definitions of ``element_id`` owned inside ``root_pkg`` (excluding cross-package
    shared definitions so layer discovery never stamps global layer tags onto reusable types)."""
    return [
        defn
        for defn in sorted(view.index.typed_by(element_id))
        if root_pkg is None or view.top_package(defn) == root_pkg
    ]


def _direct_composite_child_parts(
    view: ModelView, holder: str, *, same_package_only: bool = False
) -> list[str]:
    """Composite child ``PartUsage``s directly owned by ``holder`` or its typing ``PartDefinition``s.

    When ``same_package_only`` is true, only typing definitions in ``holder``'s top-level package
    are expanded, keeping leaf checks consistent with :func:`composite_descendant_parts`.
    """
    index = view.index
    holders = [holder]
    if str(view.element(holder).get("@type") or "") == "PartUsage":
        types = (
            _same_package_types(view, view.top_package(holder), holder)
            if same_package_only
            else sorted(index.typed_by(holder))
        )
        holders.extend(defn for defn in types if defn not in holders)
    found: list[str] = []
    for owner in holders:
        for child in index.owned_members(owner, "PartUsage"):
            if _is_composite_part_usage(view, child) and child not in found:
                found.append(child)
    return found


def composite_descendant_parts(
    view: ModelView, root_id: str, *, same_package_only: bool = False
) -> tuple[str, ...]:
    """All composite ``PartUsage``s visited top-down beneath ``root_id`` (excluding ``root_id`` itself).

    When ``same_package_only`` is true, traversal descends into a child's typing ``PartDefinition``
    only when that definition lives in the same top-level package as ``root_id``, preventing
    cross-package shared definitions from receiving global layer tags.
    """
    found: list[str] = []
    seen_parts: set[str] = set()
    seen_holders: set[str] = set()
    root_pkg = view.top_package(root_id) if same_package_only else None
    frontier: list[str] = [root_id]
    if str(view.element(root_id).get("@type") or "") == "PartUsage":
        frontier.extend(
            _same_package_types(view, root_pkg, root_id)
            if same_package_only
            else sorted(view.index.typed_by(root_id))
        )
    while frontier:
        holder = frontier.pop(0)
        if holder in seen_holders:
            continue
        seen_holders.add(holder)
        for child in view.index.owned_members(holder, "PartUsage"):
            if child == root_id or not _is_composite_part_usage(view, child):
                continue
            if child not in seen_parts:
                seen_parts.add(child)
                found.append(child)
                frontier.append(child)
                frontier.extend(
                    _same_package_types(view, root_pkg, child)
                    if same_package_only
                    else sorted(view.index.typed_by(child))
                )
    return tuple(found)


def _anchored_layer_members(view: ModelView, root: str) -> tuple[str, ...]:
    """Composite descendants beneath an anchored root, or ``(root,)`` itself when ``root`` is a
    leaf ``PartUsage`` with zero composite descendant parts. For an anchored ``PartDefinition``,
    also includes composite children declared directly on same-package ``PartUsage`` instances
    explicitly typed by ``root`` (e.g. ``part :>> ecu`` refinements), without crossing
    specialization (``:>``) or descending into cross-package shared definitions."""
    root_kind = str(view.element(root).get("@type") or "")
    descendants = list(composite_descendant_parts(view, root, same_package_only=True))
    if root_kind == "PartDefinition":
        root_pkg = view.top_package(root)
        for inst in view.index.typed_usages(root):
            if str(view.element(inst).get("@type") or "") != "PartUsage" or declares_no_element(view, inst):
                continue
            if view.top_package(inst) != root_pkg:
                continue
            for part in composite_descendant_parts(view, inst, same_package_only=True):
                if part not in descendants:
                    descendants.append(part)
    if descendants:
        return tuple(descendants)
    if root_kind == "PartUsage" and not declares_no_element(view, root):
        return (root,)
    return ()


_LOGICAL_ROOT_NAME_SUFFIXES = ("LogicalSystem", "LogicalArchitecture")
_OPERATIONAL_CONTEXT_SOURCE = (
    "textual-notation-of-model/packages/methods/de4sdv/de4sdv_operational_context.sysml"
)
_CONTEXT_CONTAINER_NAMES = frozenset({"SystemContext", "OperationalContext", "OperationalDomain"})
_PRODUCT_MODELS_PREFIX = "model-based-product-line-engineering/product-models/"


def _memo_view_context(view: ModelView, name: str | tuple, factory: Callable[[], _T]) -> _T:
    """Memoize a view-context-dependent value on ``view.index`` without cross-view poisoning.

    Views with empty ``sources`` (such as bare traversal views) use a plain memo slot, while
    views carrying ``sources`` bind to the exact ``sources`` and ``kernel_bindings`` objects
    via :meth:`RevisionIndex.memo_bound` so ephemeral-dict ``id()`` reuse cannot collide and
    bare/full view alternations never evict each other.
    """
    sources = view.sources
    lb = tuple(sorted(view.library_bindings.items()))
    if not sources:
        return view.index.memo((name, False, 0, lb), factory)
    return view.index.memo_bound(
        (name, True, len(sources), lb),
        (sources, view.traversal.kernel_bindings),
        factory,
    )


def _non_integration_root_lineages(view: ModelView) -> frozenset[str]:
    """Lineages of context containers (``SystemContext``, ``OperationalContext``,
    ``OperationalDomain``) and ``ExecutionEnvironment`` (including System 2
    ``EngineeringExecutionEnvironment`` benches), which compose domain parts without being
    System 1 architectural integration roots."""

    def build() -> frozenset[str]:
        found: set[str] = set(resolve_library_pin_lineage(view, EXECUTION_ENVIRONMENT))
        for eid in view.index.elements_of_type("PartDefinition"):
            src = view.source_of(eid).replace("\\", "/").lstrip("./")
            decl_name = str(view.element(eid).get("declaredName") or view.element(eid).get("name") or "")
            if src == _OPERATIONAL_CONTEXT_SOURCE and decl_name in _CONTEXT_CONTAINER_NAMES:
                found |= set(view.index.specializations(eid))
        return frozenset(found)

    return _memo_view_context(view, "non-integration-root-lineages", build)


def is_non_integration_root(view: ModelView, element_id: str) -> bool:
    """True when ``element_id`` is a context container, ``ExecutionEnvironment`` (System 1 target
    or System 2 bench), or generated product-model projection rather than a living System 1
    architectural integration root."""
    src = view.source_of(element_id).replace("\\", "/").lstrip("./")
    if src.startswith(_PRODUCT_MODELS_PREFIX):
        return True
    non_int = _non_integration_root_lineages(view)
    if not non_int:
        return False
    kind = str(view.element(element_id).get("@type") or "")
    if kind.endswith("Definition"):
        return bool(set(view.index.generals(element_id)) & non_int)
    return bool(set(type_lineage(view, element_id)) & non_int)


def _all_structural_logical_integration_roots(view: ModelView) -> tuple[str, ...]:
    """Corpus-wide unanchored ``PartDefinition`` and package-level ``PartUsage`` roots composing at
    least one composite part whose type lineage intersects a ``#LogicalArchitecture`` root (or is
    directly annotated with ``#LogicalArchitecture``). Zero new kernel anchors required."""

    def build() -> tuple[str, ...]:
        logical_lin = _optional_kernel_lineage(view, LOGICAL_ARCHITECTURE_ANCHOR)
        if not logical_lin:
            return ()
        log_roots = set(_anchor_roots_for_lineage(view, logical_lin))
        if not log_roots:
            return ()
        phys_roots = physical_anchor_root_ids(view)
        found_defs: set[str] = set()
        found: list[str] = []

        for elem in view.index.elements_of_type("PartDefinition"):
            if elem in log_roots or elem in phys_roots or is_non_integration_root(view, elem):
                continue
            children = _anchored_layer_members(view, elem)
            if any(child in log_roots or (set(type_lineage(view, child)) & log_roots) for child in children):
                found_defs.add(elem)
                found.append(elem)

        for elem in view.index.elements_of_type("PartUsage"):
            if (
                elem in log_roots
                or elem in phys_roots
                or declares_no_element(view, elem)
                or is_non_integration_root(view, elem)
            ):
                continue
            owner = view.index.owner_of(elem)
            if owner is not None and str(view.element(owner).get("@type") or "") not in {"Package", "LibraryPackage"}:
                continue
            elem_pkg = view.top_package(elem)
            if any(
                defn in (log_roots | found_defs) and view.top_package(defn) == elem_pkg
                for defn in view.index.typed_by(elem)
            ):
                continue
            children = composite_descendant_parts(view, elem, same_package_only=True)
            if any(child in log_roots or (set(type_lineage(view, child)) & log_roots) for child in children):
                found.append(elem)

        return tuple(ordered(view, found))

    return _memo_view_context(view, "structural-logical-integration-roots", build)


def structural_logical_integration_roots(
    view: ModelView, *, scope: Iterable[str] | None = None
) -> tuple[str, ...]:
    """Unanchored ``PartDefinition`` / ``PartUsage`` roots that structurally compose
    ``#LogicalArchitecture`` parts, optionally filtered to ``scope``."""
    roots = _all_structural_logical_integration_roots(view)
    if scope is None:
        return roots
    scope_set = set(scope)
    return tuple(root for root in roots if root in scope_set)


def _all_structural_physical_integration_roots(view: ModelView) -> tuple[str, ...]:
    """Corpus-wide unanchored ``PartDefinition`` and package-level ``PartUsage`` roots composing at
    least one composite part whose type lineage intersects ``#PhysicalEERealization`` or
    ``#PhysicalSoftwareRealization`` (excluding logical roots and logical integration roots)."""

    def build() -> tuple[str, ...]:
        concrete_phys_roots = ee_anchor_root_ids(view) | sw_anchor_root_ids(view)
        if not concrete_phys_roots:
            return ()
        all_phys_roots = physical_anchor_root_ids(view)
        log_roots = set(_anchor_roots_for_lineage(view, _optional_kernel_lineage(view, LOGICAL_ARCHITECTURE_ANCHOR)))
        log_int_roots = set(_all_structural_logical_integration_roots(view))
        excluded = all_phys_roots | log_roots | log_int_roots
        found_defs: set[str] = set()
        found: list[str] = []

        for elem in view.index.elements_of_type("PartDefinition"):
            if elem in excluded or is_non_integration_root(view, elem):
                continue
            decl_name = str(view.element(elem).get("declaredName") or "")
            if decl_name.endswith(_LOGICAL_ROOT_NAME_SUFFIXES):
                continue
            children = _anchored_layer_members(view, elem)
            if any(
                child in concrete_phys_roots or (set(type_lineage(view, child)) & concrete_phys_roots)
                for child in children
            ):
                found_defs.add(elem)
                found.append(elem)

        for elem in view.index.elements_of_type("PartUsage"):
            if (
                elem in excluded
                or declares_no_element(view, elem)
                or is_non_integration_root(view, elem)
            ):
                continue
            decl_name = str(view.element(elem).get("declaredName") or "")
            if decl_name.endswith(_LOGICAL_ROOT_NAME_SUFFIXES):
                continue
            owner = view.index.owner_of(elem)
            if owner is not None and str(view.element(owner).get("@type") or "") not in {"Package", "LibraryPackage"}:
                continue
            if view.index.typed_by(elem) & (excluded | found_defs):
                continue
            children = composite_descendant_parts(view, elem, same_package_only=True)
            if any(
                child in concrete_phys_roots or (set(type_lineage(view, child)) & concrete_phys_roots)
                for child in children
            ):
                found.append(elem)

        return tuple(ordered(view, found))

    return _memo_view_context(view, "structural-physical-integration-roots", build)


def structural_physical_integration_roots(
    view: ModelView, *, scope: Iterable[str] | None = None
) -> tuple[str, ...]:
    """Unanchored ``PartDefinition`` / ``PartUsage`` roots that structurally compose
    ``#PhysicalEERealization`` or ``#PhysicalSoftwareRealization`` parts, optionally filtered to
    ``scope``."""
    roots = _all_structural_physical_integration_roots(view)
    if scope is None:
        return roots
    scope_set = set(scope)
    return tuple(root for root in roots if root in scope_set)


def logical_integration_slots(
    view: ModelView, *, scope: Iterable[str] | None = None
) -> tuple[str, ...]:
    """Composed ``#LogicalArchitecture`` domain slots inside structural logical integration roots
    (for example ``ADASLogicalSystem::vehicleTargetAEBS``). A part typed only by
    another unanchored integration root is not itself an anchored slot."""
    logical_lin = _optional_kernel_lineage(view, LOGICAL_ARCHITECTURE_ANCHOR)
    if not logical_lin:
        return ()
    log_roots = set(_anchor_roots_for_lineage(view, logical_lin))
    if not log_roots:
        return ()
    found: list[str] = []
    for root in structural_logical_integration_roots(view, scope=scope):
        for part in _anchored_layer_members(view, root):
            if (part in log_roots or (set(type_lineage(view, part)) & log_roots)) and part not in found:
                found.append(part)
    return tuple(ordered(view, found))


def physical_integration_slots(
    view: ModelView, *, scope: Iterable[str] | None = None
) -> tuple[tuple[str, str], ...]:
    """``(slot_id, layer_label)`` for composed ``#PhysicalEERealization`` and
    ``#PhysicalSoftwareRealization`` domain slots inside structural physical integration roots
    (for example ``vehiclePhysicalSystem::directSensors`` or ``vehiclePhysicalSystem::adasSoftware``)."""
    ee_roots = ee_anchor_root_ids(view)
    sw_roots = sw_anchor_root_ids(view)
    if not ee_roots and not sw_roots:
        return ()
    found: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for root in structural_physical_integration_roots(view, scope=scope):
        for part in _anchored_layer_members(view, root):
            lineage = set(type_lineage(view, part))
            if part in ee_roots or (lineage & ee_roots):
                pair = (part, _LAYER_PHYSICAL_EE)
                if pair not in seen:
                    seen.add(pair)
                    found.append(pair)
            if part in sw_roots or (lineage & sw_roots):
                pair = (part, _LAYER_PHYSICAL_SW)
                if pair not in seen:
                    seen.add(pair)
                    found.append(pair)
    return tuple(found)


def is_logical_domain_composition_slot(view: ModelView, element_id: str) -> bool:
    """True when ``element_id`` is a composite ``PartUsage`` typed by a ``#LogicalArchitecture``
    root that decomposes into its own composite logical parts (an intermediate domain slot rather
    than a leaf logical element)."""
    if str(view.element(element_id).get("@type") or "") != "PartUsage":
        return False
    logical_lin = _optional_kernel_lineage(view, LOGICAL_ARCHITECTURE_ANCHOR)
    if not logical_lin:
        return False
    log_roots = set(_anchor_roots_for_lineage(view, logical_lin))
    for typed_root in set(type_lineage(view, element_id)) & log_roots:
        if composite_descendant_parts(view, typed_root, same_package_only=True):
            return True
    return False


def structural_layer_map(view: ModelView) -> Mapping[str, frozenset[str]]:
    """``PartUsage`` -> frozenset of structural layer labels (``logical``, ``physical-ee``,
    ``physical-sw``), walked top-down from concrete root-only architectural layer anchors once per
    corpus. Container roots are excluded; an anchored leaf ``PartUsage`` with no composite descendants
    maps to itself. Composed ``#LogicalArchitecture`` domain slots inside structural logical
    integration roots also carry ``logical`` so upper-level functional allocations target them
    cleanly without promoting them into unallocated leaf checks."""

    def build() -> Mapping[str, frozenset[str]]:
        logical_lin = _optional_kernel_lineage(view, LOGICAL_ARCHITECTURE_ANCHOR)
        ee_lin = _optional_kernel_lineage(view, PHYSICAL_EE_REALIZATION_ANCHOR)
        sw_lin = _optional_kernel_lineage(view, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR)

        layers: dict[str, set[str]] = {}
        for label, lineage in (
            (_LAYER_LOGICAL, logical_lin),
            (_LAYER_PHYSICAL_EE, ee_lin),
            (_LAYER_PHYSICAL_SW, sw_lin),
        ):
            for root in _anchor_roots_for_lineage(view, lineage):
                for part in _anchored_layer_members(view, root):
                    layers.setdefault(part, set()).add(label)
        for slot in logical_integration_slots(view):
            layers.setdefault(slot, set()).add(_LAYER_LOGICAL)
        for slot, label in physical_integration_slots(view):
            layers.setdefault(slot, set()).add(label)
        return MappingProxyType({part: frozenset(tags) for part, tags in layers.items()})

    return _memo_view_context(view, "structural-layer-map", build)


def unrecognized_physical_anchor_roots(
    view: ModelView, *, scope: Iterable[str] | None = None
) -> list[tuple[str, str]]:
    """``(root_id, detail)`` for every ``PartDefinition`` or ``PartUsage`` directly annotated with
    abstract ``PhysicalRealization`` or a slice-declared specialization of ``PhysicalRealization``
    outside ``PhysicalEERealization`` and ``PhysicalSoftwareRealization``. An unreferenced root
    leaves other checks unchanged; ``architectureAllocationValid`` reports it once an allocation
    names a part beneath it."""

    def build() -> tuple[tuple[str, str], ...]:
        phys_lin = _optional_kernel_lineage(view, PHYSICAL_REALIZATION_ANCHOR)
        if not phys_lin:
            return ()
        ee_lin = _optional_kernel_lineage(view, PHYSICAL_EE_REALIZATION_ANCHOR)
        sw_lin = _optional_kernel_lineage(view, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR)
        unrecognized_lin = phys_lin - ee_lin - sw_lin
        if not unrecognized_lin:
            return ()
        found: list[tuple[str, str]] = []
        for root in _anchor_roots_for_lineage(view, unrecognized_lin):
            bad_defs = sorted({
                defn
                for md in _direct_annotations(view).get(root, ())
                for defn in view.index.typed_by(md)
                if defn in unrecognized_lin
            })
            named = ", ".join(element_name(view, d) for d in bad_defs) or PHYSICAL_REALIZATION_ANCHOR
            found.append((
                root,
                f"{element_name(view, root)} is annotated with {named} outside "
                f"{PHYSICAL_EE_REALIZATION_ANCHOR} and {PHYSICAL_SOFTWARE_REALIZATION_ANCHOR}",
            ))
        return tuple(found)

    all_bad = view.index.memo("unrecognized-physical-anchor-roots", build)
    if scope is None:
        return list(all_bad)
    scope_set = set(scope)
    return [(root, detail) for root, detail in all_bad if root in scope_set]


def _unrecognized_physical_anchor_members(view: ModelView) -> Mapping[str, str]:
    """Member element id -> diagnostic detail for parts beneath an unrecognized
    ``PhysicalRealization`` specialization (or abstract ``PhysicalRealization``) root."""

    def build() -> Mapping[str, str]:
        found: dict[str, str] = {}
        for root, detail in unrecognized_physical_anchor_roots(view):
            found.setdefault(root, detail)
            for part in _anchored_layer_members(view, root):
                found.setdefault(part, detail)
        return MappingProxyType(found)

    return view.index.memo("unrecognized-physical-anchor-members", build)


def is_logical_element(view: ModelView, element_id: str) -> bool:
    """True iff ``element_id`` is a composite ``PartUsage`` beneath a ``#LogicalArchitecture`` root."""
    return _LAYER_LOGICAL in structural_layer_map(view).get(element_id, frozenset())


def is_physical_ee_element(view: ModelView, element_id: str) -> bool:
    """True iff ``element_id`` is a composite ``PartUsage`` beneath a ``#PhysicalEERealization`` root."""
    return _LAYER_PHYSICAL_EE in structural_layer_map(view).get(element_id, frozenset())


def is_physical_sw_element(view: ModelView, element_id: str) -> bool:
    """True iff ``element_id`` is a composite ``PartUsage`` beneath a ``#PhysicalSoftwareRealization`` root."""
    return _LAYER_PHYSICAL_SW in structural_layer_map(view).get(element_id, frozenset())


def is_physical_element(view: ModelView, element_id: str) -> bool:
    """True iff ``element_id`` is a composite ``PartUsage`` beneath a concrete
    ``#PhysicalEERealization`` or ``#PhysicalSoftwareRealization`` root."""
    return bool(structural_layer_map(view).get(element_id, frozenset()) & _PHYSICAL_LAYERS)


def has_overlapping_layer_anchors(view: ModelView, element_id: str) -> bool:
    """True iff ``element_id`` sits under both ``#LogicalArchitecture`` and a concrete
    ``PhysicalRealization`` anchor (``#PhysicalEERealization`` or ``#PhysicalSoftwareRealization``)."""
    tags = structural_layer_map(view).get(element_id, frozenset())
    return _LAYER_LOGICAL in tags and bool(tags & _PHYSICAL_LAYERS)


_DIRECT_PHYSICAL_KINDS = frozenset({_LAYER_PHYSICAL_EE, _LAYER_PHYSICAL_SW, "physical-other"})


def direct_layer_anchor_kinds(view: ModelView, element_id: str) -> frozenset[str]:
    """Direct architectural layer anchor kinds on ``element_id`` (never inherited across ``:>``)."""
    annotations = _direct_annotations(view).get(element_id, ())
    if not annotations:
        return frozenset()
    logical_lin = _optional_kernel_lineage(view, LOGICAL_ARCHITECTURE_ANCHOR)
    ee_lin = _optional_kernel_lineage(view, PHYSICAL_EE_REALIZATION_ANCHOR)
    sw_lin = _optional_kernel_lineage(view, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR)
    phys_lin = _optional_kernel_lineage(view, PHYSICAL_REALIZATION_ANCHOR)
    other_phys_lin = phys_lin - ee_lin - sw_lin
    kinds: set[str] = set()
    for md in annotations:
        typed = view.index.typed_by(md)
        if logical_lin and (typed & logical_lin):
            kinds.add(_LAYER_LOGICAL)
        if ee_lin and (typed & ee_lin):
            kinds.add(_LAYER_PHYSICAL_EE)
        if sw_lin and (typed & sw_lin):
            kinds.add(_LAYER_PHYSICAL_SW)
        if other_phys_lin and (typed & other_phys_lin):
            kinds.add("physical-other")
    return frozenset(kinds)


def conflicting_layer_anchor_reason(view: ModelView, element_id: str) -> str | None:
    """Return a diagnostic when ``element_id`` directly carries or structurally sits under conflicting
    architectural layer anchors (``#LogicalArchitecture`` + ``#Physical*Realization``, or
    ``#PhysicalEERealization`` + ``#PhysicalSoftwareRealization``), else ``None``."""
    direct = direct_layer_anchor_kinds(view, element_id)
    if _LAYER_LOGICAL in direct and (direct & _DIRECT_PHYSICAL_KINDS):
        return (
            f"{element_name(view, element_id)} carries conflicting layer anchors: "
            f"#{LOGICAL_ARCHITECTURE_ANCHOR} combined with a #{PHYSICAL_REALIZATION_ANCHOR} anchor"
        )
    if _LAYER_PHYSICAL_EE in direct and _LAYER_PHYSICAL_SW in direct:
        return (
            f"{element_name(view, element_id)} carries conflicting physical discipline anchors: "
            f"#{PHYSICAL_EE_REALIZATION_ANCHOR} and #{PHYSICAL_SOFTWARE_REALIZATION_ANCHOR}"
        )
    tags = structural_layer_map(view).get(element_id, frozenset())
    if _LAYER_LOGICAL in tags and (tags & _PHYSICAL_LAYERS):
        return (
            f"{element_name(view, element_id)} sits under conflicting layer anchors: "
            f"#{LOGICAL_ARCHITECTURE_ANCHOR} and #{PHYSICAL_REALIZATION_ANCHOR}"
        )
    if _LAYER_PHYSICAL_EE in tags and _LAYER_PHYSICAL_SW in tags:
        return (
            f"{element_name(view, element_id)} sits under conflicting physical discipline anchors: "
            f"#{PHYSICAL_EE_REALIZATION_ANCHOR} and #{PHYSICAL_SOFTWARE_REALIZATION_ANCHOR}"
        )
    return None


def physical_anchor_root_ids(view: ModelView) -> frozenset[str]:
    """Every ``PartDefinition`` and ``PartUsage`` directly annotated with any ``PhysicalRealization``
    anchor (``#PhysicalEERealization``, ``#PhysicalSoftwareRealization``, or ``#PhysicalRealization``)."""
    phys_lin = (
        _optional_kernel_lineage(view, PHYSICAL_REALIZATION_ANCHOR)
        | _optional_kernel_lineage(view, PHYSICAL_EE_REALIZATION_ANCHOR)
        | _optional_kernel_lineage(view, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR)
    )
    return frozenset(_anchor_roots_for_lineage(view, phys_lin))


def ee_anchor_root_ids(view: ModelView) -> frozenset[str]:
    """Every ``PartDefinition`` and ``PartUsage`` directly annotated with ``#PhysicalEERealization``."""
    return frozenset(_anchor_roots_for_lineage(view, _optional_kernel_lineage(view, PHYSICAL_EE_REALIZATION_ANCHOR)))


def sw_anchor_root_ids(view: ModelView) -> frozenset[str]:
    """Every ``PartDefinition`` and ``PartUsage`` directly annotated with ``#PhysicalSoftwareRealization``."""
    return frozenset(
        _anchor_roots_for_lineage(view, _optional_kernel_lineage(view, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR))
    )


def anchored_or_root_composite_members(view: ModelView, root_id: str) -> tuple[str, ...]:
    """Composite descendant ``PartUsage``s beneath ``root_id`` (``same_package_only=True``, ADR 0028 Decision 1),
    including same-package ``PartUsage`` instances typed by ``root_id`` when ``root_id`` is a ``PartDefinition``."""
    return _anchored_layer_members(view, root_id)


def structural_layer_parts(
    view: ModelView,
    anchor_class: str,
    *,
    scope: Iterable[str] | None = None,
    leaves_only: bool = False,
) -> tuple[str, ...]:
    """Composite ``PartUsage``s beneath roots anchored with ``anchor_class`` (optionally scoped to
    ``scope`` and/or restricted to leaf composite parts with zero nested composite child parts)."""
    if anchor_class == PHYSICAL_REALIZATION_ANCHOR:
        lineage = (
            _optional_kernel_lineage(view, PHYSICAL_EE_REALIZATION_ANCHOR)
            | _optional_kernel_lineage(view, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR)
        )
    else:
        lineage = _optional_kernel_lineage(view, anchor_class)
    roots = _anchor_roots_for_lineage(view, lineage, scope=scope)
    if not roots:
        return ()
    found: list[str] = []
    for root in roots:
        for part in _anchored_layer_members(view, root):
            if leaves_only and (
                _direct_composite_child_parts(view, part, same_package_only=True)
                or (
                    anchor_class == LOGICAL_ARCHITECTURE_ANCHOR
                    and is_logical_domain_composition_slot(view, part)
                )
            ):
                continue
            if part not in found:
                found.append(part)
    return tuple(ordered(view, found))


def perform_target_action(view: ModelView, perform_id: str) -> str | None:
    """The target ``ActionUsage`` referenced by a ``PerformActionUsage`` (following authored
    ``ReferenceSubsetting`` and ``FeatureChaining``), or ``perform_id`` itself for an inline
    ``perform action`` with no authored reference subsetting."""
    index = view.index
    refs = [
        target
        for rel in index.owned_relationships(perform_id, "ReferenceSubsetting")
        if not rel.get("isImplied")
        for target in reference_ids(rel.get("referencedFeature"))
    ]
    if not refs:
        return perform_id
    try:
        resolved = chained_feature(view, refs[0])
    except IdentityNotFoundError:
        return None
    if resolved not in index.by_id:
        return None
    return resolved


def leaf_actions_of(view: ModelView, action_id: str) -> tuple[str, ...]:
    """Leaf composite ``ActionUsage``s beneath ``action_id`` (or ``(action_id,)`` when it owns none)."""
    index = view.index

    def descend(current: str, seen: set[str]) -> list[str]:
        if current in seen:
            return []
        seen.add(current)
        children: list[str] = []
        for holder in (current, *type_lineage(view, current)):
            for child in index.owned_members(holder, "ActionUsage"):
                if child != current and _is_composite_action_usage(view, child) and child not in children:
                    children.append(child)
        if not children:
            return [current]
        leaves: list[str] = []
        for child in children:
            for leaf in descend(child, seen):
                if leaf not in leaves:
                    leaves.append(leaf)
        return leaves

    return tuple(descend(action_id, set()))


def _all_subactions_of(view: ModelView, action_id: str) -> list[str]:
    """``action_id`` and every composite ``ActionUsage`` nested beneath it (own or typing definition)."""
    index = view.index
    found: list[str] = []
    seen: set[str] = set()
    frontier = [action_id]
    while frontier:
        current = frontier.pop(0)
        if current in seen:
            continue
        seen.add(current)
        found.append(current)
        for holder in (current, *type_lineage(view, current)):
            for child in index.owned_members(holder, "ActionUsage"):
                if child != current and _is_composite_action_usage(view, child) and child not in seen:
                    frontier.append(child)
    return found


def _owned_in_non_system_case(view: ModelView, element_id: str) -> bool:
    """True when ``element_id`` is owned inside a verification, use, or analysis case."""
    current, seen = view.index.owner_of(element_id), {element_id}
    while current and current not in seen:
        seen.add(current)
        if str(view.element(current).get("@type") or "") in _NON_SYSTEM_ACTION_OWNERS:
            return True
        current = view.index.owner_of(current)
    return False


def _workflow_action_lineages(view: ModelView) -> frozenset[str]:
    """Definitions in ``IncrementWorkflow`` or ``IncrementStep`` lineage when present in the corpus."""
    found: set[str] = set()
    for candidate in ("IncrementWorkflow", "IncrementStep"):
        found |= set(_optional_kernel_lineage(view, candidate))
    return frozenset(found)


def system_action_usages(view: ModelView) -> frozenset[str]:
    """Every ``ActionUsage`` performed or owned by a ``PartDefinition`` or ``PartUsage`` (including
    nested composite sub-actions), excluding workflow steps and verification/use/analysis case actions.
    Memoized once per corpus."""

    def build() -> frozenset[str]:
        index = view.index
        excluded_defs = _workflow_action_lineages(view)
        found: set[str] = set()
        for kind in ("PartDefinition", "PartUsage"):
            for holder in index.elements_of_type(kind):
                for perf in index.owned_members(holder, "PerformActionUsage"):
                    target = perform_target_action(view, perf)
                    if target is not None and str(view.element(target).get("@type") or "") in ("ActionUsage", "PerformActionUsage"):
                        found.update(_all_subactions_of(view, target))
                for action in index.owned_members(holder, "ActionUsage"):
                    if _is_composite_action_usage(view, action):
                        found.update(_all_subactions_of(view, action))
        return frozenset(
            action for action in found
            if str(view.element(action).get("@type") or "") == "ActionUsage"
            and not _owned_in_non_system_case(view, action)
            and not (excluded_defs and (set(type_lineage(view, action)) & excluded_defs))
        )

    return view.index.memo("system-action-usages", build)


def _soi_action_holders(view: ModelView, increment: IncrementScope) -> tuple[str, ...]:
    """The increment's ``systemOfInterest`` part definitions/usages (including supertypes and
    in-scope specializations) and every composite descendant part inside them."""
    if not increment.system_of_interest and not increment.system_of_interest_types:
        return ()
    index = view.index
    closure = scope_closure(view, increment)
    soi_usages = set(increment.system_of_interest)
    soi_types: set[str] = set()
    for defn in increment.system_of_interest_types:
        soi_types |= set(index.specializations(defn))

    def is_soi_holder(element_id: str) -> bool:
        kind = str(view.element(element_id).get("@type") or "")
        if kind == "PartDefinition":
            return element_id in soi_types
        if kind == "PartUsage":
            narrowed = narrowed_features(view, element_id)
            if soi_usages & set(narrowed):
                return True
            return any(index.typed_by(feat) & soi_types for feat in narrowed)
        return False

    holders: list[str] = []
    seen: set[str] = set()

    def add_holder(holder_id: str) -> None:
        if holder_id not in seen:
            seen.add(holder_id)
            holders.append(holder_id)

    for element_id in (*closure, *increment.system_of_interest, *increment.system_of_interest_types):
        if not is_soi_holder(element_id):
            continue
        kind = str(view.element(element_id).get("@type") or "")
        roots = (
            tuple(index.generals(element_id))
            if kind == "PartDefinition"
            else (element_id, *type_lineage(view, element_id))
        )
        for holder in roots:
            add_holder(holder)
            for desc in composite_descendant_parts(view, holder):
                add_holder(desc)
                for defn in type_lineage(view, desc):
                    add_holder(defn)
    return tuple(holders)


def performed_system_actions(view: ModelView, increment: IncrementScope) -> frozenset[str]:
    """Every ``ActionUsage`` performed or owned by ``increment``'s ``systemOfInterest`` or a
    composite part inside it (including nested composite sub-actions), excluding workflow steps
    and verification/use/analysis case actions. Memoized per increment scope."""
    key = (
        "performed-system-actions",
        increment.increment_id,
        tuple(increment.scope_packages),
        tuple(increment.system_of_interest),
        tuple(increment.system_of_interest_types),
    )

    def build() -> frozenset[str]:
        index = view.index
        excluded_defs = _workflow_action_lineages(view)
        found: set[str] = set()
        for holder in _soi_action_holders(view, increment):
            for perf in index.owned_members(holder, "PerformActionUsage"):
                target = perform_target_action(view, perf)
                if target is not None and str(view.element(target).get("@type") or "") in ("ActionUsage", "PerformActionUsage"):
                    found.update(_all_subactions_of(view, target))
            for action in index.owned_members(holder, "ActionUsage"):
                if _is_composite_action_usage(view, action):
                    found.update(_all_subactions_of(view, action))
        return frozenset(
            action for action in found
            if str(view.element(action).get("@type") or "") == "ActionUsage"
            and not _owned_in_non_system_case(view, action)
            and not (excluded_defs and (set(type_lineage(view, action)) & excluded_defs))
        )

    return view.index.memo(key, build)


def performed_system_functions(view: ModelView, increment: IncrementScope) -> tuple[str, ...]:
    """Phase 6 structural function discovery: leaf composite ``ActionUsage``s performed or owned by
    the increment's ``systemOfInterest`` part definitions/usages (or composite parts inside them)."""
    index = view.index
    excluded_defs = _workflow_action_lineages(view)
    leaves: list[str] = []

    def accept(leaf: str) -> None:
        if (
            str(view.element(leaf).get("@type") or "") == "ActionUsage"
            and not _owned_in_non_system_case(view, leaf)
            and not (excluded_defs and (set(type_lineage(view, leaf)) & excluded_defs))
            and leaf not in leaves
        ):
            leaves.append(leaf)

    for holder in _soi_action_holders(view, increment):
        for perf in index.owned_members(holder, "PerformActionUsage"):
            target = perform_target_action(view, perf)
            if target is None or str(view.element(target).get("@type") or "") not in ("ActionUsage", "PerformActionUsage"):
                continue
            for leaf in leaf_actions_of(view, target):
                accept(leaf)
        for action in index.owned_members(holder, "ActionUsage"):
            if not _is_composite_action_usage(view, action):
                continue
            for leaf in leaf_actions_of(view, action):
                accept(leaf)
    return tuple(ordered(view, leaves))


def integrated_functions(view: ModelView, increment: IncrementScope) -> tuple[str, ...]:
    """Local performances that reuse an external or explicitly refined decomposition.

    Discover the obligation independently of any allocation. The composing architecture
    owes an assignment for the actual usage, not for the other domain's leaf declarations.
    """
    inside = set(scope_closure(view, increment))
    refined_types: set[str] = set()
    for definition in view.index.elements_of_type("AllocationDefinition"):
        if definition not in inside or not view.index.owned_members(definition, "AllocationUsage"):
            continue
        roles = [k for k in view.index.owned_members(definition) if view.element(k).get("isEnd")]
        if len(roles) == 2:
            refined_types.update(view.index.typed_by(roles[0]))
    return tuple(ordered(view, [
        action for action in performed_system_actions(view, increment) if action in inside
        and (not refined_types.isdisjoint(type_lineage(view, action))
             or any(leaf not in inside for leaf in leaf_actions_of(view, action)))
    ]))


def endpoint_in_class(
    view: ModelView,
    element_id: str,
    ontology_class: str,
    *,
    increment: IncrementScope | None = None,
) -> bool:
    """Whether ``element_id`` grounds in ``ontology_class`` through structural root-only layer
    anchors / system-performed actions (for ``Function``, ``LogicalElement``, ``PhysicalElement``)
    or validated kernel lineage (for ``Requirement`` and other pinned classes).

    When ``increment`` is supplied, ``Function`` requires an ``ActionUsage`` performed or owned by
    that increment's ``systemOfInterest`` or a composite part inside it. Without ``increment``,
    corpus-wide part-performed actions apply.
    """
    if ontology_class == "LogicalElement":
        kernel_lineage(view, LOGICAL_ARCHITECTURE_ANCHOR)
        return is_logical_element(view, element_id)
    if ontology_class == "PhysicalElement":
        kernel_lineage(view, PHYSICAL_REALIZATION_ANCHOR)
        return is_physical_element(view, element_id)
    if ontology_class == "Function":
        if str(view.element(element_id).get("@type") or "") != "ActionUsage":
            return False
        actions = (
            performed_system_actions(view, increment)
            if increment is not None
            else system_action_usages(view)
        )
        return element_id in actions
    return in_class(view, element_id, ontology_class)


#: Kernel allocation definitions exempt from ``allocatedTo`` end-pair validation (they carry
#: dedicated Phase 8 placement or signal-mapping semantics validated by their own checks).
KERNEL_EXEMPT_ALLOCATION_CLASSES = (
    SOFTWARE_TO_NODE_ASSIGNMENT,
    SIGNAL_MAPPING,
)


def _kernel_exempt_allocation_lineage(view: ModelView) -> frozenset[str]:
    """AllocationDefinition lineage of validated kernel allocation definitions exempt from
    ``allocatedTo`` end-pair checks."""
    found: set[str] = set()
    for cls in KERNEL_EXEMPT_ALLOCATION_CLASSES:
        found |= set(_optional_kernel_lineage(view, cls))
    return frozenset(found)


@dataclass(frozen=True)
class ArchitectureAllocationJudgment:
    """Result of judging one non-kernel ``AllocationUsage`` against ``allocatedTo`` end pairs."""

    status: str  # "satisfied", "violated", or "indeterminate"
    diagnostic: str = ""
    source: str | None = None
    target: str | None = None
    marker: str = ""


def architecture_allocations_in_scope(view: ModelView, increment: IncrementScope) -> tuple[str, ...]:
    """Every ``AllocationUsage`` inside ``scope_closure`` that no validated kernel-exempt
    allocation definition (``SoftwareToNodeAssignment``, ``SystemToSoftwareSignalMappingCandidate``)
    types, in deterministic order."""
    closure = scope_closure(view, increment)
    exempt = _kernel_exempt_allocation_lineage(view)
    found = [
        element
        for element in closure
        if str(view.element(element).get("@type") or "") == "AllocationUsage"
        and not (view.index.typed_by(element) & exempt)
    ]
    return tuple(ordered(view, found))


def validate_architecture_allocation(
    view: ModelView,
    increment: IncrementScope,
    allocation_id: str,
    relation: str = "allocatedTo",
) -> ArchitectureAllocationJudgment:
    """Judge one non-kernel ``AllocationUsage`` against ``relation`` end pairs.

    Unreadable or non-binary ends return ``indeterminate`` (a model-witness input problem on this
    allocation). Overlapping layer anchors, an unrecognized ``PhysicalRealization`` anchor, or ends
    that form no valid ``relation`` end pair return ``violated`` naming the allocation, both ends,
    and the cause."""
    name = element_name(view, allocation_id)
    ends, problem = allocation_ends(view).get(allocation_id, ((), "not an AllocationUsage"))
    if problem or len(ends) != 2:
        detail = f"unreadable ends: {problem}" if problem else f"{len(ends)} ends, a binary allocation has 2"
        return ArchitectureAllocationJudgment(
            status="indeterminate",
            diagnostic=f"the ends of {name} cannot be read: {detail}",
            marker=MODEL_WITNESS_PREFIX + relation,
        )
    source, target = ends
    source_name, target_name = element_name(view, source), element_name(view, target)
    context = responsibility.responsibilities(view, increment).get(allocation_id)
    if context and context.problem:
        return ArchitectureAllocationJudgment(
            status="indeterminate" if context.unreadable else "violated",
            diagnostic=f"{name} ({source_name} -> {target_name}): {context.problem}",
            marker=MODEL_WITNESS_PREFIX + relation if context.unreadable else "",
            source=source, target=target,
        )
    if has_overlapping_layer_anchors(view, source) or has_overlapping_layer_anchors(view, target):
        offending = source if has_overlapping_layer_anchors(view, source) else target
        return ArchitectureAllocationJudgment(
            status="violated",
            diagnostic=(
                f"{name} ({source_name} -> {target_name}): "
                f"{element_name(view, offending)} sits under overlapping layer anchors"
            ),
            source=source,
            target=target,
        )
    bad_phys = _unrecognized_physical_anchor_members(view)
    if source in bad_phys or target in bad_phys:
        offending = source if source in bad_phys else target
        return ArchitectureAllocationJudgment(
            status="violated",
            diagnostic=f"{name} ({source_name} -> {target_name}): {bad_phys[offending]}",
            source=source,
            target=target,
        )
    if not allocation_pairs(view, relation, source, target, increment=increment, allocation_id=allocation_id):
        typed = view.index.typed_by(allocation_id)
        kind_label = "typed allocation" if typed else "untyped allocation"
        return ArchitectureAllocationJudgment(
            status="violated",
            diagnostic=(
                f"{name} ({kind_label} {source_name} -> {target_name}) "
                f"grounds in no valid {relation} end pair"
            ),
            source=source,
            target=target,
        )
    return ArchitectureAllocationJudgment(status="satisfied", source=source, target=target)


def unrecognized_allocations_in_scope(
    view: ModelView, increment: IncrementScope, relation: str = "allocatedTo"
) -> list[tuple[str, str]]:
    """Every non-kernel ``AllocationUsage`` inside ``scope_closure`` whose judgment under
    :func:`validate_architecture_allocation` is not ``satisfied``."""
    found: list[tuple[str, str]] = []
    for allocation in architecture_allocations_in_scope(view, increment):
        judgment = validate_architecture_allocation(view, increment, allocation, relation=relation)
        if judgment.status != "satisfied":
            found.append((allocation, judgment.diagnostic))
    return found


def saf_domains(view: ModelView, definitions: Iterable[str], keyword: str) -> list[str]:
    """The SAF domains, in grid order, whose abstract ``keyword`` definition one of ``definitions`` is or
    specializes: the domain is native lineage from the bound catalogue roots, never a name. Raises
    :class:`MethodSideInput` when a domain root is unbound."""
    found = set(definitions)
    return [domain for domain in SAF_DOMAINS if found & library_lineage(view, saf_domain_pin(domain, keyword))]


def stated_texts(view: ModelView, owner: str, member: str) -> list[str]:
    """The String values of ``owner``'s member that state something: not empty, not a remedy placeholder
    left unfilled, and not only a to-be-determined marker (TBD, TBC, TODO). What a stated value says is
    not judged."""
    return [text for leaf in view.index.feature_values(owner, member)
            if leaf.kind == "string" and (text := str(leaf.value or "")).strip()
            and not any(placeholder in text for placeholder in REMEDY_PLACEHOLDERS)
            and not _TO_BE_DETERMINED.fullmatch(text.strip())]


#: Declared (never implied) relations from a feature to the features it narrows.
_NARROWING = (("Subsetting", "subsettedFeature"), ("Redefinition", "redefinedFeature"),
              ("ReferenceSubsetting", "referencedFeature"))


def narrowed_features(view: ModelView, feature: str) -> list[str]:
    """``feature`` and every feature it subsets, redefines or references, transitively (declared
    relationships only)."""
    found: list[str] = []
    frontier = [feature]
    while frontier:
        current = frontier.pop(0)
        if current in found:
            continue
        found.append(current)
        for relationship_type, key in _NARROWING:
            for relationship in view.index.owned_relationships(current, relationship_type):
                if relationship.get("isImplied"):
                    continue
                frontier.extend(reference_ids(relationship.get(key)))
    return found


def _conjugated_originals(view: ModelView, definition: str) -> list[str]:
    """The original port definition of a conjugated one (``~P``, its PortConjugation)."""
    return [original for relationship in view.index.owned_relationships(definition, "PortConjugation")
            for original in reference_ids(relationship.get("originalPortDefinition"))]


def type_lineage(view: ModelView, element: str) -> list[str]:
    """The definitions that type ``element`` and those they specialize, nearest first; a conjugated port
    definition brings its original's."""
    found: list[str] = []
    for definition in sorted(view.index.typed_by(element)):
        for typed in (definition, *_conjugated_originals(view, definition)):
            for general in view.index.generals(typed):
                if general not in found:
                    found.append(general)
    return found


def member_features(view: ModelView, element: str) -> list[str]:
    """What ``element`` owns and what its definitions own, then the same for each feature it narrows
    (redefines, subsets or references), in that order."""
    index = view.index
    found: list[str] = []
    for feature in narrowed_features(view, element):
        for holder in (feature, *type_lineage(view, feature)):
            found.extend(member for member in index.owned_members(holder) if member not in found)
    return found


#: The connectors whose ends exchange what their features carry.
_CONNECTORS = ("ConnectionUsage", "InterfaceUsage", "FlowUsage", "SuccessionFlowUsage", "FlowConnectionUsage",
               "SuccessionFlowConnectionUsage", "BindingConnectorAsUsage")


def connected_peers(view: ModelView) -> tuple[Mapping[str, tuple[str, ...]], tuple[str, ...]]:
    """(feature -> the features a connector connects it to, each end read as its last chaining feature;
    the connectors that cannot be read), once per corpus."""

    def build() -> tuple[Mapping[str, tuple[str, ...]], tuple[str, ...]]:
        traversal, index = view.traversal, view.index
        peers: dict[str, list[str]] = {}
        problems: list[str] = []
        for connector in index.elements_of_type(*_CONNECTORS):
            try:
                records = traversal._connection_end_records(index.by_id[connector], index.by_id, index.graph)
                ends = [chained_feature(view, traversal._connected_usage_id(
                    record["end_element_id"], index.graph, index.by_id)[0]) for record in records]
            except IdentityNotFoundError as error:
                problems.append(f"{element_name(view, connector)}: {error}")
                continue
            for end in ends:
                bucket = peers.setdefault(end, [])
                bucket.extend(other for other in ends if other != end and other not in bucket)
        return MappingProxyType({end: tuple(found) for end, found in peers.items()}), tuple(problems)

    return view.index.memo("connected-peers", build)


def port_reading(view: ModelView, element: str) -> tuple[list[str], list[str]]:
    """(the information ports of ``element``, why its other ports cannot be read). An information port
    is a port of ``element``, own or inherited, with a directed feature: of its own or of its definitions
    (a conjugated port definition's original included), of a feature it narrows, or of a port a connector
    connects it to (``in item speedSample : Payload;``). A port cannot be read when a definition typing it
    is not in the bound revision, or when it has no type, no feature, nothing it narrows and no connected
    port. While a connector of the revision cannot be read, the connected ports of a port without a
    directed feature of its own are not known, so such a port cannot be read either; an element without
    such a port is unaffected."""
    index = view.index
    peers, problems = connected_peers(view)
    information: list[str] = []
    unreadable: list[str] = []
    peer_dependent: list[str] = []
    for port in member_features(view, element):
        if str(index.element(port).get("@type")) != "PortUsage":
            continue
        narrowed = narrowed_features(view, port)
        connected = [peer for feature in narrowed for peer in peers.get(feature, ())]
        content = [*member_features(view, port), *(f for peer in connected for f in member_features(view, peer))]
        if any(index.element(feature).get("direction") for feature in content):
            information.append(port)
            continue
        peer_dependent.append(port)  # no directed feature of its own: its connected ports decide
        types = [definition for feature in narrowed for definition in type_lineage(view, feature)]
        missing = [definition for definition in types if definition not in index.by_id]
        if missing:
            unreadable.append(f"{element_name(view, port)} is typed by an element that is not in the bound revision")
        elif not (types or content or connected or len(narrowed) > 1):
            unreadable.append(f"{element_name(view, port)} has no type, no feature and no connected port")
    if not information and problems and peer_dependent:
        unreadable.append(f"the connected ports of {len(peer_dependent)} port(s) are unknown while "
                          f"{len(problems)} connector(s) cannot be read: {'; '.join(problems[:3])}")
    return information, unreadable


def information_ports(view: ModelView, element: str) -> list[str]:
    """The information ports of ``element`` (see :func:`port_reading`)."""
    return port_reading(view, element)[0]


def feature_chain(view: ModelView, feature: str) -> tuple[str, ...]:
    """The chaining features of a feature chain (``a.b``), in order; any other feature as itself. Raises
    :class:`IdentityNotFoundError` when a link cannot be read in the bound revision."""
    chainings = view.index.owned_relationships(feature, "FeatureChaining")
    if not chainings:
        return (feature,)
    links = [reference_ids(link.get("chainingFeature")) for link in chainings]
    if any(len(ids) != 1 or ids[0] not in view.index.by_id for ids in links):
        raise IdentityNotFoundError(f"feature chain {feature!r} has an unresolved link in the bound revision")
    return tuple(ids[0] for ids in links)


def allocation_end_chains(view: ModelView) -> Mapping[str, tuple[tuple[tuple[str, ...], ...], str]]:
    """Allocation usage -> (each end's chaining features, or its feature alone; problem), once per corpus.
    The last feature of each end is the end :func:`allocation_ends` reads."""

    def build() -> Mapping[str, tuple[tuple[tuple[str, ...], ...], str]]:
        traversal, index = view.traversal, view.index
        found: dict[str, tuple[tuple[tuple[str, ...], ...], str]] = {}
        for allocation in index.elements_of_type("AllocationUsage"):
            try:
                records = traversal._connection_end_records(index.by_id[allocation], index.by_id, index.graph)
                found[allocation] = (tuple(feature_chain(view, traversal._connected_usage_id(
                    record["end_element_id"], index.graph, index.by_id)[0]) for record in records), "")
            except IdentityNotFoundError as error:
                found[allocation] = ((), str(error))
        return MappingProxyType(found)

    return view.index.memo("allocation-end-chains", build)


def signal_mappings(view: ModelView) -> Mapping[str, tuple[tuple[str, ...], str]]:
    """Signal-mapping allocation -> (its ends, problem): every allocation typed in the lineage of the
    kernel's system-to-software signal mapping, read like any allocation (a chain end as its last
    feature), once per corpus. Raises :class:`MethodSideInput` when that class has no validated
    kernel binding."""
    lineage = kernel_lineage(view, SIGNAL_MAPPING)

    def build() -> Mapping[str, tuple[tuple[str, ...], str]]:
        return MappingProxyType({allocation: found for allocation, found in sorted(allocation_ends(view).items())
                                 if view.index.typed_by(allocation) & lineage})

    return view.index.memo(("signal-mappings", lineage), build)


def mapping_records(view: ModelView, mapping: str) -> list[str]:
    """The kernel mapping records a signal mapping owns, in model order."""
    lineage = kernel_lineage(view, SIGNAL_MAPPING_RECORD)
    return [member for member in view.index.owned_members(mapping) if view.index.typed_by(member) & lineage]


def software_to_node_assignments(view: ModelView) -> Mapping[str, tuple[tuple[str, ...], str]]:
    """Software-to-node assignment allocation -> (its ends, problem): every allocation typed in the
    lineage of the kernel's ``SoftwareToNodeAssignment``, read like any allocation (a chain end as
    its last feature), once per corpus. Raises :class:`MethodSideInput` when that class has no
    validated kernel binding."""
    lineage = kernel_lineage(view, SOFTWARE_TO_NODE_ASSIGNMENT)

    def build() -> Mapping[str, tuple[tuple[str, ...], str]]:
        return MappingProxyType({allocation: found for allocation, found in sorted(allocation_ends(view).items())
                                 if view.index.typed_by(allocation) & lineage})

    return view.index.memo(("software-to-node-assignments", lineage), build)


@dataclass(frozen=True)
class _ImportRecord:
    """Export-shaped KerML ``NamespaceImport`` or ``MembershipImport`` record."""

    owner_ns: str
    importer_top: str
    import_id: str
    kind: str
    target: str
    visibility: str
    is_recursive: bool
    is_import_all: bool
    target_membership_visibility: str


def _membership_visibility(view: ModelView, element_id_str: str) -> str:
    """KerML ``Membership.visibility`` of ``element_id_str``'s owning membership (default ``public``)."""
    element = view.index.by_id.get(element_id_str)
    if not element:
        return "public"
    owning_rel_ids = reference_ids(element.get("owningRelationship"))
    if not owning_rel_ids:
        return "public"
    membership = view.index.by_id.get(owning_rel_ids[0])
    if not membership:
        return "public"
    return str(membership.get("visibility") or "public")


def _import_records(view: ModelView) -> tuple[_ImportRecord, ...]:
    """Every ``NamespaceImport`` and ``MembershipImport`` in the corpus, with KerML visibility and
    ``isRecursive`` / ``isImportAll`` flags, once per corpus."""

    def build() -> tuple[_ImportRecord, ...]:
        index = view.index
        records: list[_ImportRecord] = []
        for imp_id in index.elements_of_type("NamespaceImport"):
            element = index.element(imp_id)
            importer = (reference_ids(element.get("owningRelatedElement"))
                        or reference_ids(element.get("importOwningNamespace"))
                        or reference_ids(element.get("owner")) or [None])[0]
            importer_top = view.top_package(importer) if importer else None
            if importer is None or importer_top is None:
                continue
            imp_vis = str(element.get("visibility") or "private")
            is_recursive = bool(element.get("isRecursive"))
            is_import_all = bool(element.get("isImportAll"))
            for target_ns in reference_ids(element.get("importedNamespace")):
                records.append(_ImportRecord(
                    owner_ns=importer, importer_top=importer_top, import_id=imp_id,
                    kind="NamespaceImport", target=target_ns, visibility=imp_vis,
                    is_recursive=is_recursive, is_import_all=is_import_all,
                    target_membership_visibility="public",
                ))
        for imp_id in index.elements_of_type("MembershipImport"):
            element = index.element(imp_id)
            importer = (reference_ids(element.get("owningRelatedElement"))
                        or reference_ids(element.get("importOwningNamespace"))
                        or reference_ids(element.get("owner")) or [None])[0]
            importer_top = view.top_package(importer) if importer else None
            if importer is None or importer_top is None:
                continue
            imp_vis = str(element.get("visibility") or "private")
            is_recursive = bool(element.get("isRecursive"))
            is_import_all = bool(element.get("isImportAll"))
            for membership_id in reference_ids(element.get("importedMembership")):
                membership = index.by_id.get(membership_id)
                if not membership:
                    continue
                target_vis = str(membership.get("visibility") or "public")
                for member in reference_ids(membership.get("memberElement")):
                    records.append(_ImportRecord(
                        owner_ns=importer, importer_top=importer_top, import_id=imp_id,
                        kind="MembershipImport", target=member, visibility=imp_vis,
                        is_recursive=is_recursive, is_import_all=is_import_all,
                        target_membership_visibility=target_vis,
                    ))
        return tuple(records)

    return view.index.memo("package-import-records", build)


def package_import_records(view: ModelView) -> tuple[_ImportRecord, ...]:
    """Public accessor for all KerML ``NamespaceImport`` and ``MembershipImport`` records in ``view``."""
    return _import_records(view)


def compute_node_imports(view: ModelView, node_id: str) -> list[tuple[str, str, str]]:
    """``(importing_top_package, import_element_id, import_kind)`` for imports from another top-level
    package that make ``node_id`` visible ("can refer to") per KerML ``Import`` semantics:
    a ``NamespaceImport`` of a namespace exposing ``node_id`` (directly or via transitive
    ``public import`` re-export), or a ``MembershipImport`` of ``node_id`` or an exposing namespace.
    Respects ``Membership.visibility`` (default ``public``), ``Import.visibility`` (default
    ``private``; only ``public`` re-exports transitively unless the outer import sets
    ``isImportAll``), and never treats importing a defining classifier as importing a usage.
    Visibility only; never software assignment."""
    node_top = view.top_package(node_id)
    node_public = _membership_visibility(view, node_id) == "public"
    public_exposed: set[str] = set()
    all_exposed: set[str] = set()
    chain_public = node_public
    current, seen = view.index.owner_of(node_id), {node_id}
    while current and current not in seen:
        all_exposed.add(current)
        if chain_public:
            public_exposed.add(current)
        seen.add(current)
        chain_public = chain_public and (_membership_visibility(view, current) == "public")
        current = view.index.owner_of(current)

    records = _import_records(view)
    found: list[tuple[str, str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()
    changed = True
    while changed:
        changed = False
        for rec in records:
            exposed = all_exposed if rec.is_import_all else public_exposed
            if rec.kind == "NamespaceImport":
                matched = rec.target in exposed
            else:
                target_vis_ok = rec.is_import_all or rec.target_membership_visibility == "public"
                matched = (
                    (rec.target == node_id and target_vis_ok and (rec.is_import_all or node_public))
                    or (rec.target in exposed and target_vis_ok)
                )
            if not matched:
                continue
            if rec.importer_top != node_top and (rec.importer_top, rec.import_id) not in seen_pairs:
                seen_pairs.add((rec.importer_top, rec.import_id))
                found.append((rec.importer_top, rec.import_id, rec.kind))
            if rec.owner_ns not in all_exposed:
                all_exposed.add(rec.owner_ns)
                changed = True
            if rec.visibility == "public" and rec.owner_ns not in public_exposed:
                public_exposed.add(rec.owner_ns)
                changed = True
    return sorted(found, key=lambda item: (element_name(view, item[0]), item[1]))


def compute_node_assignments(view: ModelView, node_id: str) -> tuple[list[tuple[str, str]], list[str]]:
    """``((source_physical_element, assignment_allocation), ...)`` of valid ``SoftwareToNodeAssignment``
    allocations targeting ``node_id`` ("is assigned to"), and unreadable assignment problems. Raises
    :class:`MethodSideInput` when a required kernel class has no validated binding."""
    assignments = software_to_node_assignments(view)
    hops: list[tuple[str, str]] = []
    problems: list[str] = []
    for allocation, (ends, problem) in sorted(assignments.items()):
        if problem:
            problems.append(f"{element_name(view, allocation)}: {problem}")
            continue
        if len(ends) != 2:
            if node_id in ends:
                problems.append(f"{element_name(view, allocation)}: {len(ends)} ends, a binary assignment has 2")
            continue
        source, target = ends
        if target != node_id or source == target:
            continue
        node_lineage = compute_node_lineage(view)
        if endpoint_in_class(view, source, "PhysicalElement") and bool(view.index.typed_by(target) & node_lineage):
            if source not in (s for s, _a in hops):
                hops.append((source, allocation))
    return hops, problems


def compute_node_near_misses(view: ModelView, node_id: str) -> tuple[str, ...]:
    """Allocations without ``SoftwareToNodeAssignment`` typing and plain dependencies between a
    ``PhysicalElement`` and ``node_id`` that do not count as software-to-node assignment."""
    typed_assignments = set(software_to_node_assignments(view))
    untyped_allocs = 0
    for allocation, (ends, problem) in sorted(allocation_ends(view).items()):
        if problem or len(ends) != 2 or allocation in typed_assignments:
            continue
        source, target = ends
        if target == node_id and source != target and endpoint_in_class(view, source, "PhysicalElement"):
            untyped_allocs += 1
    deps = 0
    for dependency in view.index.elements_of_type("Dependency"):
        element = view.index.by_id[dependency]
        sources = reference_ids(element.get("client")) or reference_ids(element.get("source"))
        targets = reference_ids(element.get("supplier")) or reference_ids(element.get("target"))
        if node_id in targets and any(s != node_id and endpoint_in_class(view, s, "PhysicalElement") for s in sources):
            deps += 1
        elif node_id in sources and any(t != node_id and endpoint_in_class(view, t, "PhysicalElement") for t in targets):
            deps += 1
    notes: list[str] = []
    if untyped_allocs:
        notes.append(f"{untyped_allocs} untyped or differently typed allocation(s) to it do not count; "
                     f"only a {SOFTWARE_TO_NODE_ASSIGNMENT} allocation does")
    if deps:
        notes.append(f"{deps} plain dependency(ies) with it do not count; "
                     f"only a {SOFTWARE_TO_NODE_ASSIGNMENT} allocation does")
    return tuple(notes)


def vss_signal_paths(view: ModelView) -> Mapping[str, tuple[str, ...]]:
    """Element -> the VSS paths its signal metadata names: every element that a metadata usage typed by
    the bound VSS signal metadata annotates, read from the usage's Annotation relationships, or, with
    none, its owner (KerML's annotated element; ``@VssSignalMetadata about Vehicle_Speed { path =
    "Vehicle.Speed"; }``, as COVESA_VSS and DE4SDV_VSS_Extensions declare each signal), once per corpus.
    Metadata of another definition, a ``path`` included, is no VSS typing. Raises
    :class:`MethodSideInput` when the VSS signal metadata is unbound."""
    lineage = library_lineage(view, VSS_SIGNAL_METADATA)

    def build() -> Mapping[str, tuple[str, ...]]:
        index = view.index
        found: dict[str, list[str]] = {}
        for metadata in index.elements_of_type("MetadataUsage"):
            if not index.typed_by(metadata) & lineage:
                continue
            paths = [str(leaf.value) for leaf in index.feature_values(metadata, VSS_PATH)
                     if leaf.kind == "string" and str(leaf.value or "").strip()]
            if not paths:
                continue
            annotated = [element for relationship in index.owned_relationships(metadata, "Annotation")
                         for element in reference_ids(relationship.get("annotatedElement"))]
            owner = index.owner_of(metadata)
            for element in dict.fromkeys(annotated or ([owner] if owner else [])):
                bucket = found.setdefault(element, [])
                bucket.extend(path for path in paths if path not in bucket)
        return MappingProxyType({element: tuple(paths) for element, paths in found.items()})

    return view.index.memo(("vss-signal-paths", lineage), build)


def carried_vss_paths(view: ModelView, element: str) -> list[str]:
    """The VSS paths of the signals ``element`` carries: of its definitions, and of the features it and
    they own (a port's items, an item's attributes), to a bounded depth. A path in a doc or a string is
    no VSS typing. Raises :class:`MethodSideInput` when the VSS signal metadata is unbound."""
    signals = vss_signal_paths(view)
    found: list[str] = []
    seen: set[str] = set()
    frontier = [(element, 0)]
    while frontier:
        current, depth = frontier.pop(0)
        if current in seen:
            continue
        seen.add(current)
        for definition in type_lineage(view, current):
            found.extend(path for path in signals.get(definition, ()) if path not in found)
        if depth < _VSS_DEPTH:
            frontier.extend((feature, depth + 1) for feature in member_features(view, current)
                            if str(view.index.element(feature).get("@type")) in SIGNAL_CARRIERS)
    return found


#: The usages through which an endpoint carries a signal (a port's items, an item's attributes); a signal
#: mapping's VSS typing is read only at a target of these kinds, never at an element.
SIGNAL_CARRIERS = frozenset({"PortUsage", "ItemUsage", "AttributeUsage", "ReferenceUsage"})


# ---------------------------------------------------------------------------
# Relation checks
# ---------------------------------------------------------------------------


def governed_relation_check(relation: str) -> RelationCheck:
    """A contract relation, decided by the production traversal."""

    def check(view: ModelView, subject_id: str) -> RelationResult:
        name = element_name(view, subject_id)
        try:
            hops, problem = _governed_hops(view, relation, subject_id)
        except MethodSideInput as missing:
            return RelationResult(relation, subject_id, problem=missing.marker, detail=missing.detail)
        if problem:
            return RelationResult(relation, subject_id, problem=MODEL_WITNESS_PREFIX + relation,
                                  detail=f"{relation} witnesses of {name} cannot be read: {problem}",
                                  reason=problem)
        pairs = tuple((str(hop.target.get("@id")), str(hop.api_object.get("@id"))) for hop in hops)
        return RelationResult(
            relation, subject_id, hops=pairs, absent=f"{name} has no {relation} target",
            near_misses=() if pairs else plain_dependency_near_misses(view, relation, subject_id),
        )

    check.__name__ = f"governed_{relation}"
    return check


def connection_carried_check(relation: str) -> RelationCheck:
    """A successor relation carried by the connection definition the profile pins."""

    def check(view: ModelView, subject_id: str) -> RelationResult:
        name = element_name(view, subject_id)
        carrier = _connection_carrier(view, relation) or relation
        try:
            mapping = view.contract.relationship_mapping(relation)
        except Exception as error:  # noqa: BLE001 - an unmapped relation is method side
            return RelationResult(relation, subject_id, problem=f"governed-relation:{relation}",
                                  detail=f"method side: governed relation {relation} has no SysML mapping ({error})")
        target_class = str(mapping.range or "")
        try:
            # Routing files the pinned carrier's validated binding under the
            # relation name, so the relation name resolves the carrier lineage.
            carriers = view.traversal.class_lineage(relation, view.elements)["explicit_lineage_ids"]
        except IdentityNotFoundError as error:
            return RelationResult(relation, subject_id, problem=f"kernel-binding:{relation}",
                                  detail=f"method side: {error}")
        hops: list[tuple[str, str]] = []
        problems: list[str] = []
        try:
            for connection, (ends, problem) in sorted(connection_ends(view).items()):
                if not view.index.typed_by(connection) & carriers:
                    continue
                if problem:
                    problems.append(f"{element_name(view, connection)}: {problem}")
                    continue
                if subject_id not in ends:
                    continue
                for end in ends:
                    if (end != subject_id and end not in (t for t, _w in hops)
                            and in_class(view, end, target_class)):
                        hops.append((end, connection))
        except MethodSideInput as missing:
            return RelationResult(relation, subject_id, problem=missing.marker, detail=missing.detail)
        if not hops and problems:
            reason = f"{carrier} connections cannot be read: {problems[:3]}"
            return RelationResult(relation, subject_id, problem=MODEL_WITNESS_PREFIX + carrier,
                                  detail=reason, reason=reason)
        return RelationResult(
            relation, subject_id, hops=tuple(hops),
            absent=f"{name} has no {carrier} connection to a {class_declaration(view, target_class)}",
        )

    check.__name__ = f"connection_{relation}"
    return check


def _check_allocation_relation(
    view: ModelView,
    relation: str,
    subject_id: str,
    *,
    increment: IncrementScope | None = None,
) -> RelationResult:
    name = element_name(view, subject_id)
    try:
        hops, problems = allocation_hops(view, relation, subject_id, increment=increment)
        classes = allocation_classes(view, relation, subject_id, increment=increment)
        near_misses = () if hops else allocation_near_misses(
            view, relation, subject_id, classes, increment=increment
        )
    except MethodSideInput as missing:
        return RelationResult(relation, subject_id, problem=missing.marker, detail=missing.detail)
    if not hops and problems:
        reason = unreadable_allocations(problems)
        return RelationResult(relation, subject_id, problem=MODEL_WITNESS_PREFIX + relation,
                              detail=reason, reason=reason)
    reached = " or ".join(class_declaration(view, c) for c in classes)
    return RelationResult(
        relation, subject_id, hops=tuple(hops),
        absent=(f"{name} is allocated to no {reached}" if reached
                else f"{name} grounds in no source class of the {relation} end pairs"),
        near_misses=near_misses,
    )


def allocation_carried_check(relation: str) -> RelationCheck:
    """A successor relation carried by native allocations: the subject is the source end of an
    allocation that grounds one of the relation's end pairs. Without one, an unreadable allocation
    anywhere makes the result a model-witness problem (absence is not established). Invalid
    non-kernel allocations in scope are judged on their own declared allocation-validity check
    without withdrawing verdicts of other subjects."""

    def check(view: ModelView, subject_id: str) -> RelationResult:
        return _check_allocation_relation(view, relation, subject_id)

    check.__name__ = f"allocation_{relation}"
    check._allocation_relation = relation  # type: ignore[attr-defined]
    return check


def _frame(view: ModelView, subject_id: str) -> RelationResult:
    hops: dict[str, str] = {}
    for relationship in view.index.owned_relationships(subject_id, "FramedConcernMembership"):
        for member in reference_ids(relationship.get("memberElement")):
            concern = view.index.declared_of(member)
            if str(view.element(concern).get("@type")) == "ConcernUsage":
                hops.setdefault(concern, str(relationship.get("@id")))
    return RelationResult("frame", subject_id, hops=tuple(hops.items()),
                          absent=f"{element_name(view, subject_id)} frames no concern")


def _stakeholder(view: ModelView, subject_id: str) -> RelationResult:
    return RelationResult("stakeholder", subject_id,
                          hops=tuple(_membership_hops(view, subject_id, "StakeholderMembership")),
                          absent=f"{element_name(view, subject_id)} declares no stakeholder")


def _subject(view: ModelView, subject_id: str) -> RelationResult:
    return RelationResult("subject", subject_id,
                          hops=tuple(_membership_hops(view, subject_id, "SubjectMembership")),
                          absent=f"{element_name(view, subject_id)} declares no subject")


def _verify(view: ModelView, subject_id: str) -> RelationResult:
    """Requirements verified by the subject's own or inherited objectives."""
    hops: dict[str, str] = {}
    for holder in (subject_id, *sorted(view.index.typed_by(subject_id))):
        for objective in membership_members(view, holder, "ObjectiveMembership"):
            for relationship in view.index.owned_relationships(objective, "RequirementVerificationMembership"):
                for member in reference_ids(relationship.get("memberElement")):
                    hops.setdefault(view.index.declared_of(member), str(relationship.get("@id")))
    return RelationResult("verify", subject_id, hops=tuple(hops.items()),
                          absent=f"{element_name(view, subject_id)} objective verifies no requirement "
                                 "(own or inherited)")


_NATIVE_CHECKS: dict[str, RelationCheck] = {
    "frame": _frame, "stakeholder": _stakeholder, "subject": _subject, "verify": _verify,
}


def relation_checks(view: ModelView) -> Mapping[str, RelationCheck]:
    """Relation name -> check: every relation of the view's model-built contract and the
    native SysML relations (read-only, built once per contract)."""

    def build() -> Mapping[str, RelationCheck]:
        contract = view.contract
        carriers = (getattr(contract, "profile", None) or {}).get("carriers") or {}
        allocated = {name for name, _row in native_allocation_rows(view)}
        table: dict[str, RelationCheck] = {}
        for relation in sorted(getattr(contract, "relationships", {}) or {}):
            try:
                strategy = contract.relationship_mapping(relation).strategy
            except Exception:  # noqa: BLE001 - unmapped: decided as method side
                strategy = ""
            pinned = str((carriers.get(relation) or {}).get("declaration") or "")
            if strategy == "successor" and pinned.startswith("connection def "):
                table[relation] = connection_carried_check(relation)
            elif strategy == "successor" and relation in allocated:
                table[relation] = allocation_carried_check(relation)
            else:
                table[relation] = governed_relation_check(relation)
        if set(table) & set(_NATIVE_CHECKS):
            raise ValueError(f"contract relations shadow native relations: {sorted(set(table) & set(_NATIVE_CHECKS))}")
        return MappingProxyType({**table, **_NATIVE_CHECKS})

    return view.index.memo_bound(("relation-checks",), (view.contract,), build)


def check_relation(
    view: ModelView,
    relation: str,
    subject_id: str,
    *,
    increment: IncrementScope | None = None,
) -> RelationResult:
    """What ``relation`` reaches from one subject element.

    When ``increment`` is given and ``relation`` is carried by native allocations, ``Function``
    endpoints require actions performed or owned by that increment's ``systemOfInterest`` (or a
    composite part inside it).
    """
    check = relation_checks(view)[relation]
    if increment is not None and getattr(check, "_allocation_relation", None) == relation:
        return _check_allocation_relation(view, relation, subject_id, increment=increment)
    return check(view, subject_id)

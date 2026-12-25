"""Read the method of an increment, its workflow, into a method contract.

This module is the only place that knows the representation of the method
(``DE4SDV_IncrementWorkflow``), so a change of that representation is a local
change here.

The workflow is reached from the increment's charter through native relations
only, starting at ingestion-validated identity (ADR 0011); no element is
looked up by name:

- the charter is the increment's IncrementTraceObligations-lineage declaration
  whose ``increment`` value references the increment (bound kernel lineage);
- charter -> its definition (or a definition it specializes) -> the
  ``workflow`` action feature -> that feature's type: the workflow definition;
- workflow definition -> its owned step actions -> their step definitions,
  ordered by the successions between the steps (successions to the standard
  ``start`` and ``done`` actions are not steps);
- step definition -> its ``phase`` (a MethodPhase literal, bound kernel
  enumeration), parameters (direction, multiplicity, usually a type) and
  metadata usages whose metadata definition declares or inherits ``check``:
  ``check`` (the check id), ``minimum`` (default 1), ``advisory`` (default
  false: blocking), ``about`` one parameter of the step. Members, phase and
  attribute values are own or inherited through the definitions' generals
  (nearest first); a redefinition replaces what it redefines, so a tailored
  step keeps the checks it does not redefine.

Element names never identify anything; member names (``workflow``,
``phase``, ``check``, ``minimum``, ``advisory``) select features of elements
reached through native relations from validated identity.

Contract, one obligation per check:

- subjects: the elements that conform to the parameter (typed by its type
  or a specialization of it, or, for an untyped parameter such as
  ``out verification cases[1..*]``, of its usage kind) in the framing step's
  scope, the increment's own package (the mandatory step: framing always
  applies), or in a later step's scope, the packages the charter names in
  ``expectedArtifacts``. A parameter typed by a class that an end pair of a
  native-allocation relation reaches (a function, logical or physical
  element) counts those packages at any depth, and the elements of that
  type that the allocations owned there name (one hop): the increment's
  architecture elements include what it reuses through its own
  allocations;
- population: within the parameter's multiplicity (no multiplicity: exactly
  one); a lower bound of 0 permits an empty population;
- cardinality: ``minimum`` distinct targets, bounded above where the check
  states a maximum;
- applicability: a mandatory step always applies; an optional step
  (``[0..1]``) applies when the charter declares its phase;
- every check is evaluated: the successions order the steps, which ranks
  ``next``, and never block a check.

An unknown check id, a check about anything but a parameter of its step, an
undecodable multiplicity or cyclic successions make the method invalid.
Without exactly one charter (a new or ambiguous increment) the method is the
one workflow the revision's charters declare, so the framing step still says
what to author.

Beside the contract, the method lists every step in method order, with or
without checks: its phase, its parameters (direction, kind, type,
multiplicity), its documentation and the obligations of its checks. A step
without checks has no obligation, so only this list says what it requires;
it never enters the contract or its digest.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping

from de4sdv.sysml_api.errors import IdentityNotFoundError
from de4sdv.sysml_api.repository import reference_ids

from . import method_evaluator as me
from .element_description import USAGE_KEYWORDS
from .increment_scope import (
    CHARTER_CLASS,
    IDENTITY_PROBLEM,
    PHASE_CLASS,
    PROBLEM_INVALID,
    SCOPE_PROBLEM,
    IncrementScope,
    ModelView,
    ordered,
    scope_closure,
)
from .method_checks import ALLOCATION_CHECKS, CHECK_MAXIMUM, COMPUTE_NODE_CHECKS, default_claim, method_checks
from .relation_checks import (
    ALLOCATION_ADMISSION_PREFIX,
    COMPUTE_NODE,
    LOGICAL_ARCHITECTURE_ANCHOR,
    PHYSICAL_REALIZATION_ANCHOR,
    SOFTWARE_TO_NODE_ASSIGNMENT,
    MethodSideInput,
    allocation_ends,
    allocation_pairs,
    architecture_allocations_in_scope,
    compute_node_lineage,
    endpoint_in_class,
    inside_execution_environment,
    integrated_functions,
    kernel_lineage,
    leaf_actions_of,
    native_allocation_rows,
    performed_system_functions,
    software_to_node_assignments,
    structural_layer_parts,
)
from .responsibility import responsibilities
from .revision_index import MultiplicityError

#: The governed ``MethodPhase`` literals of the method kernel, by phase number.
CANONICAL_PHASE_LITERALS = {
    0: "phase0_incrementFraming",
    1: "phase1_concernFraming",
    2: "phase2_operationalContext",
    3: "phase3_capabilityClassification",
    4: "phase4_needs",
    5: "phase5_requirements",
    6: "phase6_functionalArchitecture",
    7: "phase7_logicalArchitecture",
    8: "phase8_physicalRealization",
    9: "phase9_variabilityConfiguration",
    10: "phase10_vvEvidence",
    11: "phase11_baseline",
}
#: Upper cardinality bound standing for "unbounded" (``*``).
UNBOUNDED = 1_000_000
PHASE_ORDER = {literal: number for number, literal in CANONICAL_PHASE_LITERALS.items()}
METHOD_ID = "de4sdv.increment-workflow"
#: The charter's feature whose type is the increment workflow.
WORKFLOW_FEATURE = "workflow"
#: The metadata attribute that makes a metadata usage a method check.
CHECK_ATTRIBUTE = "check"
#: Selector kind of a check's subjects: the increment's elements conforming to a parameter.
PARAMETER_SELECTOR = "workflow-step-parameter"
#: Selector kind of a framing check's subjects: elements of the increment's own package.
OWN_PACKAGE_SELECTOR = "workflow-framing-parameter"
#: Subject selector of an untyped parameter: ``kind:<usage metaclass>``.
KIND_PREFIX = "kind:"
#: Structural selectors for untyped architecture/compute-node step parameters (derived from phase,
#: direction, usage metaclass and check id, never from parameter names).
STRUCTURAL_PREFIX = "structural:"
STRUCTURAL_FUNCTION = "structural:Function"
STRUCTURAL_LOGICAL = "structural:LogicalElement"
STRUCTURAL_PHYSICAL = "structural:PhysicalElement"
STRUCTURAL_COMPUTE_NODE = "structural:ComputeNode"
STRUCTURAL_ARCHITECTURE_ALLOCATION = "structural:ArchitectureAllocation"
STRUCTURAL_ARCHITECTURE_ROLES: Mapping[str, str] = MappingProxyType({
    STRUCTURAL_FUNCTION: "Function",
    STRUCTURAL_LOGICAL: "LogicalElement",
    STRUCTURAL_PHYSICAL: "PhysicalElement",
})
APPLICABILITY_ALWAYS = "unconditional"
APPLICABILITY_DECLARED = "increment declares the step phase"
#: Where the subjects of a later step's parameter come from.
SCOPE_LABEL = "packages named in the charter's expectedArtifacts"
#: ... and of a parameter typed by a class an allocation end pair reaches.
ARCHITECTURE_SCOPE_LABEL = ("packages named in the charter's expectedArtifacts, at any depth, and the elements "
                            "their allocations name")
#: ... and of the compute-node parameter in phase 8.
COMPUTE_NODE_SCOPE_LABEL = ("packages named in the charter's expectedArtifacts, at any depth, and the compute nodes "
                            "their SoftwareToNodeAssignment allocations name")
#: ... and of the node-assignment parameter in phase 8.
NODE_ASSIGNMENT_SCOPE_LABEL = "packages named in the charter's expectedArtifacts, at any depth"
#: ... and of the architecture-allocation parameter in phases 6 to 8.
ARCHITECTURE_ALLOCATION_SCOPE_LABEL = (
    "packages named in the charter's expectedArtifacts, at any depth, excluding kernel-typed allocations"
)
DEFAULT_MINIMUM = 1
_DIRECTIONS = {"in", "out", "inout"}
_SUCCESSION_TYPES = ("SuccessionAsUsage", "Succession")


@dataclass(frozen=True)
class IncrementMethod:
    """The method read for an increment: its contract and the checks it dispatches to."""

    method_identity: Mapping[str, Any]
    contract: me.MethodContract | None
    phases: tuple[str, ...] = ()
    problems: tuple[str, ...] = ()
    reason: str = ""
    #: Check id -> evaluator predicate.
    predicates: Mapping[str, me.Predicate] = field(default_factory=dict)
    #: Display labels per obligation (step, parameter, subject type, check id).
    labels: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)
    #: Every step of the workflow in method order, with or without checks: step, definition,
    #: phase, optional, applicability, documentation, inputs, outputs and the obligation ids
    #: of its checks (``checks``). Description only: no step enters the contract through it.
    steps: tuple[Mapping[str, Any], ...] = ()

    @property
    def available(self) -> bool:
        return self.contract is not None

    @property
    def parameter_ids(self) -> tuple[str, ...]:
        """Every step parameter the checks are about, once each, in check order."""
        return tuple(dict.fromkeys(str(label["parameter_element_id"]) for label in self.labels.values()
                                   if label.get("parameter_element_id")))


class _Invalid(ValueError):
    pass


# ---------------------------------------------------------------------------
# Subjects
# ---------------------------------------------------------------------------


def _scoped_subjects(spec: me.ObligationSpec, ctx: me.EvaluationContext, *,
                     own_package: bool) -> tuple[list[str], list[str]]:
    view = getattr(ctx, "model", None)
    increment = getattr(ctx, "increment", None)
    if view is None or increment is None:
        raise me.SubjectResolutionError(
            me.EVALUATOR_FAILURE, diagnostics=(f"selector {PARAMETER_SELECTOR!r} needs an increment evaluation context",))
    for key in (IDENTITY_PROBLEM,) if own_package else (IDENTITY_PROBLEM, SCOPE_PROBLEM):
        if key in increment.problems:
            kind, detail = increment.problems[key]
            raise me.SubjectResolutionError(
                me.SCOPE_RESOLUTION_ERROR if kind == PROBLEM_INVALID else me.INPUT_UNAVAILABLE,
                diagnostics=(detail,), missing=(detail,) if kind != PROBLEM_INVALID else ())
    elements = increment.own_elements if own_package else increment.scope_elements
    if spec.subject_selector.startswith(KIND_PREFIX):
        kind = spec.subject_selector[len(KIND_PREFIX):]
        return [element for element in elements if str(view.element(element).get("@type")) == kind], []
    types = view.index.specializations(spec.subject_selector)
    excluded = excluded_lineage(view, spec.subject_selector)
    return [element for element in elements
            if (typed := view.index.typed_by(element)) & types and not typed & excluded], []


#: Ontology class -> the classes whose lineage a parameter typed by it does not count. A baseline decision
#: (phase 11) specializes the lifecycle decision, but it is never the framing decision of phase 0 (owner
#: decision of 2026-10-29): the exclusion is structural, by typing, never by the package that holds it.
EXCLUDED_LINEAGES: Mapping[str, tuple[str, ...]] = MappingProxyType({
    "IncrementLifecycleDecision": ("IncrementBaselineDecision",),
})


def excluded_lineage(view: Any, selector: str) -> frozenset[str]:
    """The definitions whose usages a parameter typed by ``selector`` does not count: the lineage of each
    class that :data:`EXCLUDED_LINEAGES` excludes from the class of ``selector``, both resolved through
    the validated kernel bindings. An unbound class excludes nothing, so the count stays strict."""
    excluded: set[str] = set()
    for general, specifics in EXCLUDED_LINEAGES.items():
        try:
            if view.kernel_element(general) != selector:
                continue
        except IdentityNotFoundError:
            continue
        for specific in specifics:
            try:
                excluded |= view.index.specializations(view.kernel_element(specific))
            except IdentityNotFoundError:
                continue
    return frozenset(excluded)


def _structural_selector(phase: str, direction: str, kind: str, check_id: str) -> str | None:
    """Resolve a structural subject selector for an untyped architecture or compute-node parameter
    using only native SysML v2 phase literal, parameter direction, usage metaclass, and check id."""
    if kind == "ActionUsage" and phase in ("phase6_functionalArchitecture", "phase7_logicalArchitecture"):
        return STRUCTURAL_FUNCTION
    if kind == "AllocationUsage" and phase in (
        "phase6_functionalArchitecture",
        "phase7_logicalArchitecture",
        "phase8_physicalRealization",
    ) and check_id == "architectureAllocationValid":
        return STRUCTURAL_ARCHITECTURE_ALLOCATION
    if kind == "PartUsage":
        if (phase == "phase7_logicalArchitecture" and direction == "out") or (
            phase == "phase8_physicalRealization" and direction == "in"
        ):
            return STRUCTURAL_LOGICAL
        if phase == "phase8_physicalRealization" and direction == "out":
            return STRUCTURAL_COMPUTE_NODE if check_id in COMPUTE_NODE_CHECKS else STRUCTURAL_PHYSICAL
    return None


def _is_library_selector(view: ModelView, selector: str, pin: str) -> bool:
    """Whether ``selector`` is the bound library definition of ``pin``."""
    try:
        return view.library_element(pin) == selector
    except IdentityNotFoundError:
        return False


def _allocation_rows_for_role(view: ModelView, role: str) -> list[tuple[str, Mapping[str, Any]]]:
    """Native-allocation end pairs whose targetClass equals ``role``."""
    return [(relation, row) for relation, row in native_allocation_rows(view)
            if str(row.get("targetClass") or "") == role]


def allocation_rows_entering(view: ModelView, definition: str) -> list[tuple[str, Mapping[str, Any]]]:
    """The native-allocation end pairs whose target class lineage holds ``definition`` (validated kernel
    bindings) or whose structural selector matches ``definition``."""
    if definition in STRUCTURAL_ARCHITECTURE_ROLES:
        return _allocation_rows_for_role(view, STRUCTURAL_ARCHITECTURE_ROLES[definition])
    entering = []
    for relation, row in native_allocation_rows(view):
        try:
            kernel = view.kernel_element(str(row["targetClass"]))
        except IdentityNotFoundError:
            continue
        if definition in view.index.specializations(kernel):
            entering.append((relation, row))
    return entering


def _architecture_subjects_for_role(
    view: ModelView,
    increment: IncrementScope,
    role: str,
    rows: list[tuple[str, Mapping[str, Any]]] | None = None,
) -> list[str]:
    """The increment's elements for a structural architecture role (``Function``, ``LogicalElement``,
    ``PhysicalElement``): resolves via ``systemOfInterest`` ``perform`` leaf traversal or root-only
    layer anchors (``#LogicalArchitecture``, ``#PhysicalEERealization``, ``#PhysicalSoftwareRealization``),
    plus targets of in-scope
    allocations."""
    closure = scope_closure(view, increment)
    inside = set(closure)
    found: list[str] = []

    if role == "LogicalElement":
        kernel_lineage(view, LOGICAL_ARCHITECTURE_ANCHOR)
        found = list(structural_layer_parts(view, LOGICAL_ARCHITECTURE_ANCHOR, scope=closure, leaves_only=True))
    elif role == "PhysicalElement":
        kernel_lineage(view, PHYSICAL_REALIZATION_ANCHOR)
        found = list(structural_layer_parts(view, PHYSICAL_REALIZATION_ANCHOR, scope=closure, leaves_only=False))
    elif role == "Function":
        found = list(performed_system_functions(view, increment))

    active_rows = _allocation_rows_for_role(view, role) if rows is None else rows
    wanted = [row for _relation, row in active_rows]
    relations = sorted({relation for relation, _row in active_rows})
    target_classes = {str(row["targetClass"]) for row in wanted}
    for allocation, (ends, problem) in sorted(allocation_ends(view).items()):
        if problem or len(ends) != 2 or allocation not in inside:
            continue
        source, target = ends
        if target in found:
            continue
        context = responsibilities(view, increment).get(allocation)
        if context and (context.problem or (role == "LogicalElement" and context.refined)):
            continue  # An integration assignment does not create another physical obligation.
        if not any(endpoint_in_class(view, target, cls, increment=increment) for cls in target_classes):
            continue
        grounded = [row for relation in relations
                    for row in allocation_pairs(view, relation, source, target, increment=increment,
                                                allocation_id=allocation)]
        if any(row in wanted for row in grounded):
            found.append(target)
    return list(ordered(view, found))


def increment_architecture_elements(view: ModelView, increment: IncrementScope, ontology_class: str) -> list[str]:
    """The increment's elements of an architecture class (``Function``, ``LogicalElement``,
    ``PhysicalElement``): structurally discovered inside the charter's packages, plus what the
    increment's allocations name. Raises :class:`MethodSideInput` when a required anchor has no
    validated kernel binding."""
    rows = _allocation_rows_for_role(view, ontology_class)
    return _architecture_subjects_for_role(view, increment, ontology_class, rows) if rows else []


#: The revision scope of an export evaluated alone, such as a pull-request head (the Method Check).
EXPORT_SNAPSHOT_SCOPE = "export-snapshot"
ROOT = Path(__file__).resolve().parents[2]


#: The kernel-vocabulary admission: a governed contract input, deployed with the code (read, never generated).
ADMISSION_PATH = "de4sdv/semantic/contract-data/kernel-vocabulary-admission.yaml"


@functools.lru_cache(maxsize=None)
def open_forward_obligations(relation: str) -> tuple[str, ...]:
    """The forward obligations this checkout's kernel-vocabulary admission lists for ``relation``. An
    admission that cannot be read, or has no row for it, counts as one open obligation (fail closed)."""
    import yaml

    try:
        document = yaml.safe_load((ROOT / ADMISSION_PATH).read_text(encoding="utf-8"))
        rows = [row for row in document["admitted"] if row.get("identity") == relation]
    except Exception as error:  # noqa: BLE001 - an unreadable admission leaves the obligations open
        return (f"the kernel-vocabulary admission cannot be read: {error}",)
    if not rows:
        return (f"the kernel-vocabulary admission has no row for {relation}",)
    return tuple(str(item) for row in rows for item in row.get("forward_obligations") or ())


def allocations_withheld(ctx: me.EvaluationContext, view: ModelView) -> str:
    """Why the checks that read native allocations are withheld ('' when they are evaluated): on any
    revision but an export snapshot (an API revision binding), while a relation the allocations carry
    has open forward obligations. The guard lifts once the admission lists none."""
    if getattr(getattr(ctx, "revision", None), "scope", None) == EXPORT_SNAPSHOT_SCOPE:
        return ""
    found = [f"{relation}: {item}" for relation in sorted({name for name, _row in native_allocation_rows(view)})
             for item in open_forward_obligations(relation)]
    if not found:
        return ""
    return ("method side: an API revision binding withholds the checks that read native allocations while "
            f"forward obligations are open ({'; '.join(found)}); the pull-request Method Check evaluates them "
            "on the export")


def _is_kernel_selector(view: ModelView, selector: str, ontology_class: str) -> bool:
    """Whether ``selector`` is the validated kernel definition of ``ontology_class``."""
    try:
        return view.kernel_element(ontology_class) == selector
    except IdentityNotFoundError:
        return False


def _compute_node_subjects(view: ModelView, increment: IncrementScope) -> list[str]:
    """System 1 compute-node declarations of the increment: ``PartUsage``s in ``scope_closure``
    typed by ``ComputeNode`` lineage (excluding hosts owned inside an ``ExecutionEnvironment``
    definition or usage), uninstantiated ``PartDefinition``s in ``scope_closure`` specializing it
    (excluding library definitions in ``DE4SDV_ExecutionEnvironments``), plus target compute nodes
    of ``SoftwareToNodeAssignment`` allocations owned in ``scope_closure`` (one hop)."""
    lineage = compute_node_lineage(view)
    excluded_roots: set[str] = set()
    library_pkg: str | None = None
    try:
        root_id = view.library_element(COMPUTE_NODE)
        excluded_roots.add(root_id)
        library_pkg = view.top_package(root_id)
    except IdentityNotFoundError:
        pass
    closure = scope_closure(view, increment)
    inside = set(closure)
    usages = [element for element in closure
              if str(view.element(element).get("@type")) != "PartDefinition"
              and view.index.typed_by(element) & lineage
              and not inside_execution_environment(view, element)]
    instantiated_defs = {t for usage in usages for t in view.index.typed_by(usage)}
    uninstantiated_defs = [
        element for element in closure
        if str(view.element(element).get("@type")) == "PartDefinition"
        and element in lineage and element not in excluded_roots
        and (library_pkg is None or view.top_package(element) != library_pkg)
        and not inside_execution_environment(view, element)
        and element not in instantiated_defs
    ]
    found = [*usages, *uninstantiated_defs]
    for allocation, (ends, problem) in sorted(software_to_node_assignments(view).items()):
        if problem or len(ends) != 2 or allocation not in inside:
            continue
        target = ends[1]
        if (target not in found
                and view.index.typed_by(target) & lineage
                and not inside_execution_environment(view, target)):
            found.append(target)
    return list(ordered(view, found))


def _node_assignment_subjects(view: ModelView, increment: IncrementScope, definition: str) -> list[str]:
    """``SoftwareToNodeAssignment`` allocations owned at any depth by the charter's packages."""
    lineage = view.index.specializations(definition)
    closure = scope_closure(view, increment)
    return list(ordered(view, [element for element in closure
                               if str(view.element(element).get("@type")) == "AllocationUsage"
                               and view.index.typed_by(element) & lineage]))


def _parameter_subjects(spec: me.ObligationSpec, ctx: me.EvaluationContext) -> tuple[list[str], list[str]]:
    """Subjects of a later step's check: the charter-declared scope; for a structural architecture
    parameter, root-only anchor or ``systemOfInterest`` ``perform`` discovery plus what its
    allocations name (one hop). A check that reads native allocations, or counts such a parameter,
    is method side while :func:`allocations_withheld` holds."""
    view = getattr(ctx, "model", None)
    increment = getattr(ctx, "increment", None)
    if view is None or increment is None:
        raise me.SubjectResolutionError(
            me.EVALUATOR_FAILURE, diagnostics=(f"selector {PARAMETER_SELECTOR!r} needs an increment evaluation context",))
    for key in (IDENTITY_PROBLEM, SCOPE_PROBLEM):
        if key in increment.problems:
            kind_problem, detail = increment.problems[key]
            raise me.SubjectResolutionError(
                me.SCOPE_RESOLUTION_ERROR if kind_problem == PROBLEM_INVALID else me.INPUT_UNAVAILABLE,
                diagnostics=(detail,), missing=(detail,) if kind_problem != PROBLEM_INVALID else ())
    diagnostics: list[str] = []
    if spec.predicate in COMPUTE_NODE_CHECKS:
        try:
            view.library_element(COMPUTE_NODE)
        except IdentityNotFoundError as error:
            raise me.SubjectResolutionError(
                me.INPUT_UNAVAILABLE,
                diagnostics=(f"method side: no validated library binding for {COMPUTE_NODE}: {error}",),
                missing=(f"library-binding:{COMPUTE_NODE}",),
            )
        try:
            view.kernel_element(SOFTWARE_TO_NODE_ASSIGNMENT)
        except IdentityNotFoundError as error:
            raise me.SubjectResolutionError(
                me.INPUT_UNAVAILABLE,
                diagnostics=(f"method side: no validated kernel binding for {SOFTWARE_TO_NODE_ASSIGNMENT}: {error}",),
                missing=(f"kernel-binding:{SOFTWARE_TO_NODE_ASSIGNMENT}",),
            )
    selector = spec.subject_selector
    is_compute_node = selector == STRUCTURAL_COMPUTE_NODE or (
        not selector.startswith((KIND_PREFIX, STRUCTURAL_PREFIX))
        and _is_library_selector(view, selector, COMPUTE_NODE)
    )
    if is_compute_node:
        try:
            return _compute_node_subjects(view, increment), diagnostics
        except MethodSideInput as missing:
            raise me.SubjectResolutionError(me.INPUT_UNAVAILABLE, diagnostics=(missing.detail,),
                                            missing=(missing.marker,))
    if not selector.startswith((KIND_PREFIX, STRUCTURAL_PREFIX)) and _is_kernel_selector(
        view, selector, SOFTWARE_TO_NODE_ASSIGNMENT
    ):
        return _node_assignment_subjects(view, increment, selector), diagnostics
    role = STRUCTURAL_ARCHITECTURE_ROLES.get(selector)
    rows = _allocation_rows_for_role(view, role) if role else (
        [] if selector.startswith((KIND_PREFIX, STRUCTURAL_PREFIX)) else allocation_rows_entering(view, selector)
    )
    allocated = {name for name, _row in native_allocation_rows(view)}
    if role or rows or spec.predicate in allocated | ALLOCATION_CHECKS:
        withheld = allocations_withheld(ctx, view)
        if withheld:
            raise me.SubjectResolutionError(me.INPUT_UNAVAILABLE, diagnostics=(withheld,),
                                            missing=tuple(f"{ALLOCATION_ADMISSION_PREFIX}{name}"
                                                          for name in sorted(allocated)))
    if selector == STRUCTURAL_ARCHITECTURE_ALLOCATION:
        return list(architecture_allocations_in_scope(view, increment)), diagnostics
    if role:
        try:
            subjects = _architecture_subjects_for_role(view, increment, role, rows)
            if role == "Function" and spec.phase == CANONICAL_PHASE_LITERALS[7]:
                # The composing use owes the assignment, not a leaf declared by the supplier.
                integrated = integrated_functions(view, increment)
                if integrated:
                    outside = {leaf for action in integrated for leaf in leaf_actions_of(view, action)}
                    outside.difference_update(scope_closure(view, increment))
                    subjects = list(ordered(view, sorted(set(subjects).difference(outside).union(integrated))))
            return subjects, diagnostics
        except MethodSideInput as missing:
            raise me.SubjectResolutionError(me.INPUT_UNAVAILABLE, diagnostics=(missing.detail,),
                                            missing=(missing.marker,))
    subjects, diagnostics = _scoped_subjects(spec, ctx, own_package=False)
    if not rows:
        return subjects, diagnostics
    inferred_role = str(rows[0][1].get("targetClass") or "")
    try:
        return _architecture_subjects_for_role(view, increment, inferred_role, rows), diagnostics
    except MethodSideInput as missing:
        raise me.SubjectResolutionError(me.INPUT_UNAVAILABLE, diagnostics=(missing.detail,),
                                        missing=(missing.marker,))


def _framing_subjects(spec: me.ObligationSpec, ctx: me.EvaluationContext) -> tuple[list[str], list[str]]:
    """Subjects of a framing check: the increment's own package."""
    return _scoped_subjects(spec, ctx, own_package=True)


#: Directions of the step parameters that hold what a phase produces.
CONTENT_DIRECTIONS = frozenset({"out", "inout"})


def phase_contents(view: ModelView, increment: IncrementScope) -> tuple[Mapping[str, tuple[str, ...]], tuple[str, ...]]:
    """(applicable phase -> its content, the checks whose subjects cannot be read) for the workflow the
    increment's charter declares. A phase's content is the subjects of its checks about an ``out`` or
    ``inout`` parameter, resolved as the evaluation resolves them: framing in the increment's package, a
    later step in the charter-declared scope, and a parameter that an allocation end pair reaches with the
    elements its allocations name. The API guard that withholds allocation reading does not apply: the
    content is read, not judged. Framing always applies; a later phase applies when the charter declares it.
    Built once per corpus and increment."""
    key = ("phase-contents", increment.increment_id, tuple(increment.scope_packages), tuple(increment.charters),
           tuple(increment.declared_phases or ()))

    def build() -> tuple[Mapping[str, tuple[str, ...]], tuple[str, ...]]:
        method = read_increment_method(view, increment, revision_label="phase-contents")
        if method.contract is None:
            return MappingProxyType({}), (f"the increment workflow cannot be read: {method.reason}",)
        declared = set(increment.declared_phases or ())
        ctx = _ContentContext(model=view, increment=increment)
        contents: dict[str, list[str]] = {}
        unreadable: list[str] = []
        for spec in method.contract.obligations:
            label = method.labels.get(spec.obligation_id) or {}
            if label.get("direction") not in CONTENT_DIRECTIONS:
                continue
            if spec.applicability_kind != me.APPLICABILITY_UNCONDITIONAL and spec.phase not in declared:
                continue
            found = contents.setdefault(spec.phase, [])
            try:
                framing = spec.selector_kind == OWN_PACKAGE_SELECTOR
                selector = spec.subject_selector
                if not framing and (
                    selector == STRUCTURAL_COMPUTE_NODE
                    or (not selector.startswith((KIND_PREFIX, STRUCTURAL_PREFIX))
                        and _is_library_selector(view, selector, COMPUTE_NODE))
                ):
                    subjects = _compute_node_subjects(view, increment)
                elif not framing and selector == STRUCTURAL_ARCHITECTURE_ALLOCATION:
                    subjects = list(architecture_allocations_in_scope(view, increment))
                elif not framing and selector in STRUCTURAL_ARCHITECTURE_ROLES:
                    subjects = _architecture_subjects_for_role(
                        view, increment, STRUCTURAL_ARCHITECTURE_ROLES[selector]
                    )
                elif not framing and not selector.startswith((KIND_PREFIX, STRUCTURAL_PREFIX)) and _is_kernel_selector(
                    view, selector, SOFTWARE_TO_NODE_ASSIGNMENT
                ):
                    subjects = _node_assignment_subjects(view, increment, selector)
                else:
                    subjects, _diagnostics = _scoped_subjects(spec, ctx, own_package=framing)
                    direct = framing or selector.startswith((KIND_PREFIX, STRUCTURAL_PREFIX))
                    rows = [] if direct else allocation_rows_entering(view, selector)
                    if rows:
                        subjects = _architecture_subjects_for_role(
                            view, increment, str(rows[0][1].get("targetClass") or ""), rows
                        )
            except (me.SubjectResolutionError, MethodSideInput) as error:
                unreadable.append(f"{spec.obligation_id}: {getattr(error, 'detail', None) or error}")
                continue
            found.extend(subject for subject in subjects if subject not in found)
        return MappingProxyType({phase: tuple(found) for phase, found in contents.items()}), tuple(unreadable)

    return view.index.memo(key, build)


@dataclass(frozen=True)
class _ContentContext:
    """The two inputs subject resolution reads, for :func:`phase_contents`."""

    model: ModelView
    increment: IncrementScope


#: Selector kind -> subject resolution of the workflow's checks.
WORKFLOW_SELECTORS: Mapping[str, me.SubjectResolver] = {
    PARAMETER_SELECTOR: _parameter_subjects, OWN_PACKAGE_SELECTOR: _framing_subjects}


# ---------------------------------------------------------------------------
# Finding the workflow from a charter
# ---------------------------------------------------------------------------


def workflow_of(view: ModelView, charter: str) -> tuple[str | None, str]:
    """The workflow definition a charter declares, or why there is none."""
    index = view.index
    holders = [charter]
    for definition in sorted(index.typed_by(charter)):
        holders.extend(general for general in index.generals(definition) if general not in holders)
    for holder in holders:
        feature = index.feature(holder, WORKFLOW_FEATURE)
        if feature is None:
            continue
        types = sorted(index.typed_by(feature))
        if len(types) != 1 or str(index.element(types[0]).get("@type")) != "ActionDefinition":
            return None, (f"the charter's {WORKFLOW_FEATURE} feature is typed by {len(types)} definitions; "
                          "exactly one action definition is required")
        return types[0], ""
    return None, f"the charter declares no {WORKFLOW_FEATURE} feature (charter definition -> workflow)"


def _all_charters(view: ModelView) -> list[str]:
    """Every charter declaration of the revision: an IncrementTraceObligations-lineage item usage
    declared in a package (never, for example, a step's ``charter`` parameter)."""
    found: list[str] = []
    for candidate in view.index.elements_of_type("ItemUsage"):
        if str(view.element(view.index.owner_of(candidate)).get("@type")) not in ("Package", "LibraryPackage"):
            continue
        try:
            if view.in_lineage(candidate, CHARTER_CLASS):
                found.append(candidate)
        except IdentityNotFoundError:
            return []
    return sorted(found)


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------


def _unavailable(view: ModelView, identity: dict[str, Any], reason: str) -> IncrementMethod:
    return IncrementMethod(method_identity=identity, contract=None, reason=reason, predicates=method_checks(view))


def read_increment_method(view: ModelView, scope: IncrementScope, *, revision_label: str) -> IncrementMethod:
    """The method of one increment: the workflow its charter declares (else the revision's one workflow)."""
    if len(scope.charters) != 1:
        return read_revision_method(view, revision_label=revision_label)
    identity = {"method_id": METHOD_ID, "method_revision": revision_label}
    workflow, problem = workflow_of(view, scope.charters[0])
    if workflow is None:
        return _unavailable(view, identity, problem)
    return read_workflow(view, workflow, revision_label=revision_label)


def read_revision_method(view: ModelView, *, revision_label: str) -> IncrementMethod:
    """The method the revision's charters declare, when they declare exactly one workflow."""
    identity = {"method_id": METHOD_ID, "method_revision": revision_label}
    workflows = sorted({workflow for charter in _all_charters(view)
                        if (workflow := workflow_of(view, charter)[0]) is not None})
    if len(workflows) != 1:
        return _unavailable(view, identity, f"the revision's charters declare {len(workflows)} workflows; exactly "
                                            "one is read without a single charter of the increment")
    return read_workflow(view, workflows[0], revision_label=revision_label)


def read_workflow(view: ModelView, workflow: str, *, revision_label: str) -> IncrementMethod:
    """One workflow definition as a method contract."""
    checks = method_checks(view)
    identity = {"method_id": METHOD_ID, "method_revision": revision_label,
                "workflow": view.label(workflow)}
    common: dict[str, Any] = {"predicates": checks}
    try:
        phase_root = view.kernel_element(PHASE_CLASS)
    except IdentityNotFoundError as error:
        return IncrementMethod(method_identity=identity, contract=None,
                               reason=f"the increment workflow cannot be read: {error}", **common)
    index = view.index
    problems: list[str] = []
    steps = index.owned_members(workflow, "ActionUsage")
    order = _step_order(view, workflow, steps, problems)
    decoded: list[tuple[str, me.ObligationSpec, dict[str, Any]]] = []
    phases: list[str] = []
    described: list[tuple[str, dict[str, Any]]] = []
    for step in order:
        step_name = index.name_of(step) or step
        try:
            optional = _bounds(view, step)[0] == 0
            phase, step_checks = _step_checks(view, step, step_name, phase_root, checks, problems,
                                              optional=optional)
        except _Invalid as error:
            problems.append(f"step {step_name}: {error}")
            continue
        if step_checks and phase not in phases:
            phases.append(phase)
        decoded.extend((step, spec, label) for spec, label in step_checks)
        described.append((step, _describe_step(view, step, phase, optional=optional)))
    if not decoded and not problems:
        return IncrementMethod(method_identity=identity, contract=None, steps=_listed_steps(described, ()),
                               reason="the increment workflow declares no checks", **common)
    decoded = _unique_identifiers(view, decoded)
    common["steps"] = _listed_steps(described, decoded)
    specs = [spec for _step, spec, _label in decoded]
    labels = {spec.obligation_id: label for _step, spec, label in decoded}
    contract = me.MethodContract(method_id=METHOD_ID, contract_id=f"{METHOD_ID}@{revision_label}",
                                 phase=",".join(phases), obligations=tuple(specs))
    try:
        me.validate_contract(contract, checks, selector_kinds=WORKFLOW_SELECTORS)
    except me.ContractValidationError as error:
        problems.extend(error.violations)
    if problems:
        return IncrementMethod(method_identity=identity, contract=None, phases=tuple(phases),
                               labels=labels, problems=tuple(problems),
                               reason="the increment workflow is invalid", **common)
    return IncrementMethod(
        method_identity={**identity, "contract_id": contract.contract_id, "contract_digest": contract.digest()},
        contract=contract, phases=tuple(phases), labels=labels, **common,
    )


def _step_order(view: ModelView, workflow: str, steps: list[str], problems: list[str]) -> list[str]:
    """Steps in succession order (ties: declaration order)."""
    index = view.index
    predecessors: dict[str, list[str]] = {step: [] for step in steps}
    for succession in index.owned_members(workflow, *_SUCCESSION_TYPES):
        ends = _succession_ends(view, succession)
        if len(ends) != 2 or not set(ends) <= set(steps):
            continue  # for example the successions from start and to done
        first, then = ends
        if first not in predecessors[then]:
            predecessors[then].append(first)
    position = {step: number for number, step in enumerate(steps)}
    remaining = {step: set(predecessors[step]) for step in steps}
    order: list[str] = []
    while remaining:
        ready = sorted((step for step, before in remaining.items() if not before), key=position.__getitem__)
        if not ready:
            names = ", ".join(sorted(index.name_of(step) or step for step in remaining))
            problems.append(f"the successions form a cycle among the steps {names}")
            order.extend(sorted(remaining, key=position.__getitem__))
            break
        step = ready[0]
        order.append(step)
        del remaining[step]
        for before in remaining.values():
            before.discard(step)
    return order


def _succession_ends(view: ModelView, succession: str) -> list[str]:
    """The connected steps of a succession, first end first."""
    index = view.index
    ends: list[str] = []
    for relationship in index.owned_relationships(succession, "EndFeatureMembership"):
        for member in reference_ids(relationship.get("memberElement")):
            ends.append(index.declared_of(member))
    if not ends:
        element = index.element(succession)
        ends = reference_ids(element.get("source"))[:1] + reference_ids(element.get("target"))[:1]
    return ends


def _is_method_check(view: ModelView, metadata: str) -> bool:
    """A metadata usage whose metadata definition declares or inherits the ``check`` attribute."""
    return any(view.index.feature(general, CHECK_ATTRIBUTE) is not None
               for definition in view.index.typed_by(metadata) for general in view.index.generals(definition))


def _step_members(view: ModelView, step_definition: str) -> tuple[list[str], dict[str, str]]:
    """Own and inherited members of a step definition (nearest definition first), and
    redefined member -> the member that redefines it."""
    index = view.index
    members: list[str] = []
    replaced: dict[str, str] = {}
    for definition in index.generals(step_definition):
        for member in index.owned_members(definition):
            if member not in replaced and member not in members:
                members.append(member)
                replaced.update((target, member) for target in index.redefined(member))
    return [member for member in members if member not in replaced], replaced


def _step_checks(view: ModelView, step: str, step_name: str, phase_root: str, checks: Mapping[str, Any],
                 problems: list[str], *, optional: bool):
    index = view.index
    definitions = sorted(index.typed_by(step))
    if len(definitions) != 1:
        raise _Invalid(f"typed by {len(definitions)} definitions; one step action definition is required")
    step_definition = definitions[0]
    phase = _phase(view, step_definition, phase_root)
    members, replaced = _step_members(view, step_definition)
    parameters = {member: index.name_of(member) or member for member in members
                  if str(index.element(member).get("direction") or "") in _DIRECTIONS}
    found = []
    for metadata in members:
        if str(index.element(metadata).get("@type")) != "MetadataUsage" or not _is_method_check(view, metadata):
            continue
        try:
            found.append(_check(view, metadata, step_name, phase, parameters, replaced, checks, optional=optional))
        except _Invalid as error:
            problems.append(f"step {step_name}, check {index.name_of(metadata) or metadata}: {error}")
    return phase, found


def _phase(view: ModelView, step_definition: str, phase_root: str) -> str:
    index = view.index
    leaves = next((found for general in index.generals(step_definition)
                   if (found := index.feature_values(general, "phase"))), ())
    if len(leaves) != 1 or leaves[0].kind != "reference" or index.owner_of(leaves[0].value) != phase_root:
        raise _Invalid("the step definition's phase is not exactly one MethodPhase literal")
    name = index.name_of(leaves[0].value)
    if name not in PHASE_ORDER:
        raise _Invalid(f"phase {name!r} is not a MethodPhase literal")
    return name


def _check(view: ModelView, metadata: str, step_name: str, phase: str, parameters: dict[str, str],
           replaced: dict[str, str], checks: Mapping[str, Any], *,
           optional: bool) -> tuple[me.ObligationSpec, dict[str, Any]]:
    index = view.index
    about = _annotated(view, metadata)
    while len(about) == 1 and about[0] in replaced:  # a check about a redefined parameter
        about = [replaced[about[0]]]
    if len(about) != 1 or about[0] not in parameters:
        named = ", ".join(view.label(target) for target in about) or "nothing"
        raise _Invalid(f"the check is about {named}, which is not a parameter of the step")
    parameter = about[0]
    types = sorted(index.typed_by(parameter))
    if len(types) > 1:
        raise _Invalid(f"parameter {parameters[parameter]} is typed by {len(types)} definitions; at most one is allowed")
    kind = str(index.element(parameter).get("@type") or "")
    direction = str(index.element(parameter).get("direction") or "")
    check_id = _text(view, metadata, CHECK_ATTRIBUTE)
    structural = None if types else _structural_selector(phase, direction, kind, check_id)
    selector = types[0] if types else (structural or KIND_PREFIX + kind)
    minimum = _natural(view, metadata, "minimum", DEFAULT_MINIMUM)
    advisory = _boolean(view, metadata, "advisory", False)
    lower, upper = _bounds(view, parameter)
    maximum = CHECK_MAXIMUM.get(check_id, UNBOUNDED)
    claim = _documentation(view, metadata) or default_claim(check_id, view)
    spec = me.ObligationSpec(
        obligation_id=index.name_of(metadata) or check_id,
        phase=phase,
        subject_selector=selector,
        # The framing step (the mandatory step) reads the increment's own
        # package; the later, optional steps read the charter-declared scope.
        selector_kind=PARAMETER_SELECTOR if optional else OWN_PACKAGE_SELECTOR,
        applicability=APPLICABILITY_DECLARED if optional else APPLICABILITY_ALWAYS,
        applicability_kind=me.APPLICABILITY_DECLARED_PHASE if optional else me.APPLICABILITY_UNCONDITIONAL,
        minimum_population=lower,
        permitted_empty=lower == 0,
        permitted_empty_disposition=me.NO_ELIGIBLE_SUBJECTS if lower == 0 else None,
        predicate=check_id,
        target_filters=(),
        cardinality=(minimum, maximum),
        required=not advisory,
        evaluation_source=me.EVALUATION_SOURCE_MODEL,
        attestation_policy_ref="",
        claim_boundary=claim,
        maximum_population=upper,
    )
    keyword = USAGE_KEYWORDS.get(kind, "")
    architecture = optional and (
        selector in STRUCTURAL_ARCHITECTURE_ROLES
        or (bool(types) and bool(allocation_rows_entering(view, types[0])))
    )
    if not optional:
        scope = "increment package"
    elif architecture:
        scope = ARCHITECTURE_SCOPE_LABEL
    elif selector == STRUCTURAL_COMPUTE_NODE or (types and _is_library_selector(view, types[0], COMPUTE_NODE)):
        scope = COMPUTE_NODE_SCOPE_LABEL
    elif selector == STRUCTURAL_ARCHITECTURE_ALLOCATION:
        scope = ARCHITECTURE_ALLOCATION_SCOPE_LABEL
    elif types and _is_kernel_selector(view, types[0], SOFTWARE_TO_NODE_ASSIGNMENT):
        scope = NODE_ASSIGNMENT_SCOPE_LABEL
    else:
        scope = SCOPE_LABEL
    label = {"step": step_name, "parameter": parameters[parameter],
             "scope": scope,
             "direction": direction,
             "subject_type": view.label(types[0]) if types else kind, "check": check_id,
             "check_definition": view.label(sorted(index.typed_by(metadata))[0]),
             "parameter_element_id": parameter, "subject_keyword": keyword,
             "subject_type_kind": "definition" if types else "metaclass"}
    if not types:
        label["subject_type_note"] = (f"{kind} is the SysML metaclass of the untyped parameter (any {keyword} "
                                      "usage), not a model element; inspect_element does not resolve it")
    return spec, label


def _describe_step(view: ModelView, step: str, phase: str, *, optional: bool) -> dict[str, Any]:
    """What one step declares: its definition, phase, documentation and parameters (no checks yet)."""
    index = view.index
    (definition,) = sorted(index.typed_by(step))  # exactly one: _step_checks requires it
    members, _replaced = _step_members(view, definition)
    parameters = [_describe_parameter(view, member) for member in members
                  if str(index.element(member).get("direction") or "") in _DIRECTIONS]
    return {
        "step": index.name_of(step) or step,
        "definition": view.label(definition),
        "phase": phase,
        "optional": optional,
        "applicability": APPLICABILITY_DECLARED if optional else APPLICABILITY_ALWAYS,
        "documentation": " ".join(_documentation(view, definition).split()),
        "inputs": [parameter for parameter in parameters if parameter["direction"] == "in"],
        "outputs": [parameter for parameter in parameters if parameter["direction"] != "in"],
    }


def _describe_parameter(view: ModelView, parameter: str) -> dict[str, Any]:
    """One step parameter: direction, usage kind, type and multiplicity (none declared: exactly one)."""
    index = view.index
    element = index.element(parameter)
    types = sorted(index.typed_by(parameter))
    try:
        lower, upper = index.multiplicity(parameter) or (1, 1)
        multiplicity: list[Any] | None = [lower, "*" if upper is None else upper]
    except MultiplicityError:
        multiplicity = None  # a check about this parameter makes the method invalid; a description does not
    return {
        "parameter": index.name_of(parameter) or parameter,
        "direction": str(element.get("direction") or ""),
        "sysml_type": str(element.get("@type") or ""),
        "type": ", ".join(view.label(item) for item in types) or None,
        "multiplicity": multiplicity,
    }


def _listed_steps(described: list[tuple[str, dict[str, Any]]], decoded) -> tuple[dict[str, Any], ...]:
    """The described steps, each with the obligation ids of its checks (after unique naming)."""
    checks: dict[str, list[str]] = {}
    for step, spec, _label in decoded:
        checks.setdefault(step, []).append(spec.obligation_id)
    return tuple({**record, "checks": checks.get(step, [])} for step, record in described)


def _bounds(view: ModelView, feature: str) -> tuple[int, int | None]:
    """The feature's multiplicity (none declared: exactly one); undecodable is invalid."""
    try:
        return view.index.multiplicity(feature) or (1, 1)
    except MultiplicityError as error:
        raise _Invalid(f"{view.index.name_of(feature) or feature}: {error}") from None


def _unique_identifiers(view: ModelView, decoded):
    """Check names qualified by their step where two steps reuse one name."""
    counts: dict[str, int] = {}
    for _step, spec, _label in decoded:
        counts[spec.obligation_id] = counts.get(spec.obligation_id, 0) + 1
    unique = []
    for step, spec, label in decoded:
        if counts[spec.obligation_id] > 1:
            spec = replace(spec, obligation_id=f"{view.index.name_of(step) or step}.{spec.obligation_id}")
        unique.append((step, spec, label))
    return unique


def _annotated(view: ModelView, metadata: str) -> list[str]:
    found = list(reference_ids(view.index.element(metadata).get("annotatedElement")))
    for relationship in view.index.owned_relationships(metadata, "Annotation"):
        for target in reference_ids(relationship.get("annotatedElement")):
            if target not in found:
                found.append(target)
    return found


def _documentation(view: ModelView, metadata: str) -> str:
    texts = [str(view.index.element(doc).get("body") or "").strip()
             for doc in view.index.owned_members(metadata, "Documentation")]
    return " ".join(text for text in texts if text)


def _values(view: ModelView, metadata: str, name: str):
    """The check's value of ``name``, else the nearest value (a default) its definition lineage binds."""
    holders = [metadata, *(general for definition in sorted(view.index.typed_by(metadata))
                           for general in view.index.generals(definition))]
    return next((leaves for holder in holders if (leaves := view.index.feature_values(holder, name))), ())


def _text(view: ModelView, metadata: str, name: str) -> str:
    leaves = _values(view, metadata, name)
    if len(leaves) != 1 or leaves[0].kind != "string" or not str(leaves[0].value or "").strip():
        raise _Invalid(f"{name} is not exactly one non-empty String value")
    return str(leaves[0].value).strip()


def _natural(view: ModelView, metadata: str, name: str, default: int) -> int:
    leaves = _values(view, metadata, name)
    if not leaves:
        return default
    leaf = leaves[0]
    if len(leaves) != 1 or leaf.kind != "integer" or isinstance(leaf.value, bool) or int(leaf.value) < 0:
        raise _Invalid(f"{name} is not one Natural value")
    return int(leaf.value)


def _boolean(view: ModelView, metadata: str, name: str, default: bool) -> bool:
    leaves = _values(view, metadata, name)
    if not leaves:
        return default
    if len(leaves) != 1 or leaves[0].kind != "boolean":
        raise _Invalid(f"{name} is not one Boolean value")
    return bool(leaves[0].value)

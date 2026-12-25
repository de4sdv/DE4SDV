"""Bind functional responsibility refinements to actual uses in one exported revision.

This is a deliberately bounded profile: a reusable allocation definition owns
binary assignments relative to its two ends. A pass-through is a direct part
reference on the assignment, never an inference from missing responsibility.
No reference to a model name, package convention or external allocation list.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

from de4sdv.sysml_api.errors import IdentityNotFoundError
from de4sdv.sysml_api.repository import reference_ids

from . import relation_checks as rc
from .increment_scope import IncrementScope, ModelView, scope_closure

Chain = tuple[str, ...]


@dataclass(frozen=True)
class Path:
    source: Chain
    target: Chain
    allocations: Chain
    refined: bool
    # Length of the actual target prefix at the previous responsibility boundary.
    start: int

    def witness(self) -> dict[str, list[str]]:
        return {'source': list(self.source), 'target': list(self.target), 'allocations': list(self.allocations)}


@dataclass(frozen=True)
class Resolution:
    paths: tuple[Path, ...] = ()
    problem: str = ''
    unreadable: bool = False

    @property
    def refined(self) -> bool:
        return bool(self.paths and self.paths[0].refined)


class _Violation(ValueError):
    """The export is readable but the responsibility contract is not met."""


def _conflicts(applications: Mapping[str, list[Path]]) -> set[str]:
    """Compare actual paths, including paths contributed by different definitions.

    An assignment may refine its own responsible part. Only the prefixes
    *between* two boundaries were declared to be groupings for this work.
    """
    assigned: dict[Chain, list[Path]] = defaultdict(list)
    for paths in applications.values():
        for path in paths:
            assigned[path.target].append(path)
    conflicts = set()
    for paths in applications.values():
        for path in paths:
            for n in range(path.start + 1, len(path.target)):
                for other in assigned.get(path.target[:n], ()):
                    length = min(len(path.source), len(other.source))
                    if path.source[:length] == other.source[:length]:
                        conflicts.update((path.allocations[0], other.allocations[0]))
    return conflicts


def _resolve(view: ModelView, scope: IncrementScope | None) -> Mapping[str, Resolution]:
    index = view.index
    chains = rc.allocation_end_chains(view)
    definitions = set(index.elements_of_type('AllocationDefinition'))
    children = {d: index.owned_members(d, 'AllocationUsage') for d in definitions}
    nested = {k for d in children for k in children[d]} | {a for a in chains if index.owner_of(a) in definitions}
    recipes = {d for d in children if children[d]}
    inline = {a for a in chains if index.owner_of(a) in chains}
    integration_roots = set(rc.structural_logical_integration_roots(view))
    logical = rc._optional_kernel_lineage(view, rc.LOGICAL_ARCHITECTURE_ANCHOR)
    logical_roots = set(rc._anchor_roots_for_lineage(view, logical))
    inside = set(scope_closure(view, scope)) if scope else None
    performed = rc.performed_system_actions(view, scope) if scope else rc.system_action_usages(view)
    holders = set(rc._soi_action_holders(view, scope)) if scope else None
    roots: dict[str, tuple[Chain, Chain]] = {}
    result = {a: Resolution(problem='use a typed allocation definition for subordinate assignments')
              for a in inline}

    def kind(k: str) -> str:
        return str(view.element(k).get('@type', ''))

    def readable(seq: Chain) -> None:
        if not seq or any(k not in index.by_id for k in seq):
            raise IdentityNotFoundError('unresolved responsibility path')
        for k in seq:
            if view.element(k).get('owningRelationship') and index.owner_of(k) not in index.by_id:
                raise IdentityNotFoundError('unresolved responsibility owner')
            if not index.typed_by(k) <= index.by_id.keys():
                raise IdentityNotFoundError('unresolved responsibility typing')
            if any(r not in index.by_id for r in reference_ids(view.element(k).get('ownedRelationship'))):
                raise IdentityNotFoundError('unresolved owned relationship on responsibility path')

    def check_members(seq: Chain, keyword: str) -> None:
        readable(seq)
        for owner, member in zip(seq, seq[1:]):
            if kind(member) != keyword or member not in rc.member_features(view, owner):
                raise _Violation('path leaves its owning action or part')
            if keyword == 'PartUsage' and not rc._is_composite_part_usage(view, member):
                raise _Violation('path crosses a reference instead of composition')
            if keyword == 'ActionUsage' and not rc._is_composite_action_usage(view, member):
                raise _Violation('path crosses a reference instead of an owned subaction')

    def groups(a: str, target: Chain, start: int = 1) -> None:
        expected = [target[:n] for n in range(start + 1, len(target))]
        found = []
        for member in index.owned_members(a, 'PartUsage'):
            if index.owner_of(member) != a or view.element(member).get('isEnd'):
                continue
            readable((member,))
            if view.element(member).get('isComposite') or view.element(member).get('isReference') is False:
                raise _Violation('a grouping role must be a part reference')
            refs = [k for rel in index.owned_relationships(member, 'ReferenceSubsetting')
                    if not rel.get('isImplied') for k in reference_ids(rel.get('referencedFeature'))]
            if len(refs) != 1:
                raise _Violation('a grouping role must reference exactly one part path')
            readable(tuple(refs))
            chain = rc.feature_chain(view, refs[0])
            readable(chain)
            found.append(chain)
        if sorted(found) != sorted(expected):
            raise _Violation('reference each intermediate grouping path exactly once on this allocation')

    def expand(a: str, source: Chain, target: Chain, stack: Chain, start: int) -> list[Path]:
        if a in stack:
            raise _Violation('cyclic responsibility refinement')
        readable((a,))
        if index.owned_members(a, 'AllocationUsage'):
            raise _Violation('move inline assignments to a typed allocation definition')
        current, part = source[-1], target[-1]
        types = index.typed_by(a)
        applied = types & recipes
        path = Path(source, target, stack + (a,), bool(applied), start)
        if current not in rc.system_action_usages(view):
            raise _Violation('the assigned action is not performed or owned by a system')
        if rc.has_overlapping_layer_anchors(view, part) or part in rc._unrecognized_physical_anchor_members(view):
            raise _Violation('invalid layer anchors on the responsibility path')
        if not applied:
            if rc.leaf_actions_of(view, current) != (current,):
                raise _Violation('decomposed function requires a bound allocation definition')
            if not rc.is_logical_element(view, part):
                raise _Violation('terminal assignment does not reach a logical element')
            return [path]
        if len(types) != 1:
            raise _Violation('ambiguous allocation definition')
        definition, = applied
        readable((definition,))
        roles = [k for k in index.owned_members(definition) if view.element(k).get('isEnd')]
        if len(roles) != 2:
            raise _Violation('the allocation definition needs two ordered ends')
        readable(tuple(roles))
        for role, actual in zip(roles, (current, part), strict=True):
            required = index.typed_by(role)
            if len(required) != 1 or not required.issubset(rc.type_lineage(view, actual)):
                raise _Violation('allocation end does not match the actual usage type')
        if not rc.is_logical_domain_composition_slot(view, part):
            raise _Violation('a refined responsibility needs an anchored logical subsystem')
        coverage = set()
        paths = [path]
        for child in children[definition]:
            if index.owner_of(child) != definition:
                raise IdentityNotFoundError('unresolved subordinate allocation ownership')
            ends, problem = chains[child]
            if problem or len(ends) != 2:
                raise IdentityNotFoundError(problem or 'unreadable nested allocation ends')
            left, right = ends
            readable(left)
            readable(right)
            if left[0] != roles[0] or right[0] != roles[1] or min(len(left), len(right)) < 2:
                raise _Violation('nested assignments must start at their own ordered ends')
            check_members(left, 'ActionUsage')
            check_members(right, 'PartUsage')
            groups(child, right)
            branch = expand(child, source + left[1:], target + right[1:], path.allocations, len(target))
            paths.extend(branch)
            coverage.update(p.source for p in branch)
        for leaf in _leaf_paths(view, source):
            if leaf not in coverage:
                raise _Violation(f'unallocated subaction: {view.label(leaf[-1])}')
        return paths

    def mark_unreadable(a: str, reason: str) -> None:
        # A child is not a proven absence when its application cannot be read.
        error = Resolution(problem=reason, unreadable=True)
        result[a] = error
        todo = [a]
        seen: set[str] = set()
        while todo:
            parent = todo.pop()
            for d in sorted((index.typed_by(parent) & recipes) - seen):
                seen.add(d)
                todo.extend(children[d])
                for k in children[d]:
                    result[k] = error

    def shared_start(source: Chain, target: Chain) -> int:
        # An action owned by root.team and allocated to root.team.role is local to team.
        n = 0
        for left, right in zip(source, target):
            if left != right or kind(left) != 'PartUsage':
                break
            n += 1
        return max(1, n)

    for a, (ends, problem) in sorted(chains.items()):
        if a in nested or a in inline:
            continue
        applied = index.typed_by(a) & recipes
        if problem or len(ends) != 2:
            if (applied or problem) and (inside is None or a in inside):
                mark_unreadable(a, problem or 'unreadable responsibility ends')
            elif applied or problem:
                result[a] = Resolution(problem='assignment outside the selected scope')
            continue
        source, target = ends
        if kind(source[-1]) != 'ActionUsage' or kind(target[-1]) != 'PartUsage':
            if applied:
                result[a] = Resolution(problem='a responsibility definition requires an action and a part')
            continue
        # A local path may start at an anchored system, but may not silently
        # cross another anchored system. Inspect the entire path, not its leaf.
        owner = index.owner_of(target[0])
        actual_root = (kind(target[0]) == 'PartUsage' and owner in index.by_id
                       and kind(owner) in ('Package', 'Namespace'))
        integration = (owner in integration_roots or kind(source[0]) == 'PartUsage'
                       or (len(target) > 1 and not actual_root)
                       or any(k in logical_roots for part in target[1:-1]
                              for k in (part, *rc.type_lineage(view, part)))
                       or (len(target) > 1 and rc.is_logical_domain_composition_slot(view, target[-1]))
                       or any(k in integration_roots for prefix in target[:-1]
                              for k in (prefix, *rc.type_lineage(view, prefix))))
        if (integration or applied or index.owned_members(a, 'PartUsage', 'AllocationUsage')
                or rc.leaf_actions_of(view, source[-1]) != (source[-1],)):
            if inside is not None and a not in inside:
                result[a] = Resolution(problem='assignment outside the selected scope')
                continue
            roots[a] = (source, target)

    applications = {}
    for a, (source, target) in sorted(roots.items()):
        try:
            readable((a,))
            readable(source)
            first = next(n for n, k in enumerate(source) if kind(k) == 'ActionUsage')
            if first:
                if kind(source[0]) != 'PartUsage' or (holders is not None and holders.isdisjoint(source[:first])):
                    raise _Violation('the action path must include a system of interest usage')
                check_members(source[:first], 'PartUsage')
            check_members(source[max(0, first - 1):], 'ActionUsage')
            if source[first] not in performed:
                raise _Violation('the source action is not performed or owned by the selected system')
            check_members(target, 'PartUsage')
            owner = index.owner_of(target[0])
            if not owner or owner not in index.by_id:
                raise IdentityNotFoundError('unresolved logical root owner')
            if kind(target[0]) != 'PartUsage' or kind(owner) not in ('Package', 'Namespace'):
                raise _Violation('start at the actual logical root, not a definition or internal slot')
            start = shared_start(source, target)
            groups(a, target, start)
            applications[a] = expand(a, source, target, (), start)
        except IdentityNotFoundError as exc:
            mark_unreadable(a, str(exc))
        except _Violation as exc:
            result[a] = Resolution(problem=str(exc))
    conflicts = _conflicts(applications)
    valid: dict[str, list[Path]] = defaultdict(list)
    for a, paths in applications.items():
        if a in conflicts:
            result[a] = Resolution(problem='a separate assignment bypasses the responsible subsystem')
            continue
        for path in paths:
            valid[path.allocations[-1]].append(path)
    for a in nested:
        if a not in valid and a not in result:
            result[a] = Resolution(problem='no complete application of the owning allocation definition')
    for a, paths in valid.items():
        # A readable application supplies witnesses but cannot erase a sibling's input error.
        result[a] = Resolution(tuple(sorted(paths, key=lambda p: p.allocations)),
                               unreadable=a in result and result[a].unreadable)
    return MappingProxyType(result)


def _leaf_paths(view: ModelView, path: Chain):
    """Do not collapse different occurrences of a reused subaction definition."""
    children = [k for k in rc.member_features(view, path[-1]) if rc._is_composite_action_usage(view, k)]
    if not children:
        yield path
    for child in children:
        if child in path:
            raise _Violation('cyclic action decomposition')
        yield from _leaf_paths(view, path + (child,))


def responsibilities(view: ModelView, scope: IncrementScope | None = None) -> Mapping[str, Resolution]:
    """Index contextual assignments only. Ordinary direct pairs need no expansion."""
    key = None if scope is None else (scope.increment_id, scope.scope_packages, scope.system_of_interest,
                                      scope.system_of_interest_types)
    return rc._memo_view_context(view, ('responsibility-paths', key), lambda: _resolve(view, scope))

"""Responsibility is a path through allocation usages, not a match on leaf names."""

from __future__ import annotations

from dataclasses import replace

import pytest

from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic import relation_checks as rc
from de4sdv.semantic import successor_parity
from de4sdv.semantic.increment_scope import IncrementScope, ModelView
from de4sdv.semantic.living_evaluation import evaluate_domain
from de4sdv.semantic.living_scope import SHARED_ASSETS_PREFIX
from de4sdv.semantic.remedies import check_remedy
from increment_model_fixtures import cut_method_builder
from test_revision_index import _traversal


def _case(*, fault=None, copies=1):
    b = cut_method_builder('recursive')
    package = b.package('Assembly', source=SHARED_ASSETS_PREFIX + 'vehicle/assembly.sysml')
    domain = b.package('Subsystem', source=SHARED_ASSETS_PREFIX + 'hmi/subsystem.sysml')
    system = b.definition('PartDefinition', 'AssemblyRoot', package)
    grouping = b.definition('PartDefinition', 'Container', domain)
    component = b.definition('PartDefinition', 'Controller', domain)
    b.annotate(component, b.kernel_definition('LogicalArchitecture'))
    group = b.usage('PartUsage', 'group', system, [grouping], isComposite=True)
    slot = b.usage('PartUsage', 'slot', grouping, [component], isComposite=True)
    actuator = b.usage('PartUsage', 'output', component, isComposite=True)
    flow = b.definition('ActionDefinition', 'Process', domain)
    leaf = b.usage('ActionUsage', 'command', flow, isComposite=True)
    recipe = b.definition('AllocationDefinition', 'Distribution', domain)
    action = b.usage('ReferenceUsage', 'work', recipe, [flow], isEnd=True, membership='FeatureMembership')
    part = b.usage('ReferenceUsage', 'controller', recipe, [component], isEnd=True, membership='FeatureMembership')
    if fault == 'local':
        standalone = b.usage('PartUsage', 'standalone', domain, [component])
        task = b.usage('ActionUsage', 'task', domain, [flow])
        b.perform(system, task)
        b.allocation('local', domain, task, standalone, typed_by=recipe)
    if fault == 'uncovered':
        b.usage('ActionUsage', 'confirm', flow, isComposite=True)
    if fault == 'wrong member':
        other = b.definition('PartDefinition', 'Other', domain)
        b.annotate(other, b.kernel_definition('LogicalArchitecture'))
        actuator = b.usage('PartUsage', 'output', other, isComposite=True)
    detail = None
    if fault in ('recursive', 'lost level', 'nested conflict', 'split conflict', 'reverse conflict',
                 'short nested', 'nested definition', 'nested usage', 'direct anchor'):
        unit = b.definition('PartDefinition', 'Unit', domain)
        b.annotate(unit, b.kernel_definition('LogicalArchitecture'))
        b.typed(actuator, unit)
        sink = b.usage('PartUsage', 'sink', unit, isComposite=True)
        operation = b.definition('ActionDefinition', 'Operation', domain)
        b.typed(leaf, operation)
        step = b.usage('ActionUsage', 'emit', operation, isComposite=True)
        detail = b.definition('AllocationDefinition', 'Detail', domain)
        x = b.usage('ReferenceUsage', 'x', detail, [operation], isEnd=True)
        y = b.usage('ReferenceUsage', 'y', detail, [unit], isEnd=True)
        b.allocation('internal', detail, [x, step], [y, sink])
        if fault == 'nested conflict':
            bypass = b.allocation('jump', recipe, [action, leaf, step], [part, actuator, sink])
            group_ref = b.usage('PartUsage', 'groupRef', bypass, isReference=True, isComposite=False)
            b.chain_end(group_ref, [part, actuator])
    child = b.allocation('dispatch', recipe, [action, leaf], [part, actuator],
                         typed_by=None if fault == 'lost level' else detail)
    if fault == 'orphaned child':
        child.pop('owningRelationship')
    roots = []
    for number in range(copies):
        root = b.usage('PartUsage', f'unit{number}', package, [system])
        request = b.usage('ActionUsage', f'request{number}', package, [flow])
        source = request
        if fault == 'reverse conflict':
            outer_type = b.definition('ActionDefinition', 'Outer', domain)
            inner = b.usage('ActionUsage', 'inner', outer_type, [flow], isComposite=True)
            outer = b.usage('ActionUsage', 'outer', package, [outer_type])
            b.perform(system, outer)
            source = [outer, inner]
            shortcut = b.definition('AllocationDefinition', 'Shortcut', domain)
            work = b.usage('ReferenceUsage', 'work', shortcut, [outer_type], isEnd=True)
            unit_end = b.usage('ReferenceUsage', 'unit', shortcut, [unit], isEnd=True)
            b.allocation('jump', shortcut, [work, inner, leaf, step], [unit_end, sink])
            other = b.allocation('other', package, outer, [root, group, slot, actuator], typed_by=shortcut)
            for k, prefix in enumerate(([root, group], [root, group, slot])):
                b.chain_end(b.usage('PartUsage', f'via{k}', other, isReference=True), prefix)
        elif fault != 'disconnected' or number:
            b.perform(system, request)
        if fault == 'short nested':
            b.allocation('direct', package, [request, leaf, step], [actuator, sink])
        if fault in ('nested definition', 'nested usage'):
            start = component if fault == 'nested definition' else b.usage('PartUsage', 'local', package, [component])
            b.allocation('direct', package, [request, leaf, step], [start, actuator, sink])
        if fault == 'direct anchor':
            start = b.usage('PartUsage', 'local', domain, [component])
            aux = b.usage('PartUsage', 'aux', component, isComposite=True)
            b.annotate(aux, b.kernel_definition('LogicalArchitecture'))
            end = b.usage('PartUsage', 'auxSink', aux, isComposite=True)
            b.allocation('direct', package, [request, leaf, step], [start, aux, end])
        if fault == 'qualified local':
            task = b.usage('ActionUsage', 'task', system, [flow], isComposite=True)
            standalone = b.usage('PartUsage', 'standalone', domain, [component])
            b.allocation('local', domain, [root, task], standalone, typed_by=recipe)
        if fault == 'missing' and not number:
            continue
        target = [root, group, slot]
        if fault == 'truncated':
            target = slot
        if fault == 'flat composite':
            target = actuator
        if fault == 'definition root':
            root = system
            target = [root, group, slot]
        if fault == 'foreign' or (fault == 'foreign success' and number):
            holder = b.package('AnotherProduct')
        else:
            holder = package
        untyped = fault in ('untyped', 'flat composite') and not number
        parent = b.allocation(f'assignment{number}', holder, source, target,
                              typed_by=None if untyped else recipe)
        if fault == 'unreadable owner':
            parent['owningRelationship'] = {'@id': 'missing-membership'}
        if fault not in ('implicit', 'truncated', 'flat composite'):
            via = b.usage('PartUsage', 'via', parent, isReference=True, isComposite=False)
            through = slot if fault == 'wrong group' else group
            if fault == 'foreign success' and not number:
                through = {'@id': 'not-loaded'}
            b.chain_end(via, [root, through])
            if fault == 'duplicate':
                again = b.usage('PartUsage', 'again', parent, isReference=True, isComposite=False)
                b.chain_end(again, [root, group])
        if fault == 'inline':
            b.allocation('loose', parent, [request, leaf], [root, group, slot, actuator])
        if fault == 'type missing':
            b.typed(request, {'@id': 'unavailable-type'})
        if fault in ('bypass', 'foreign bypass'):
            owner = b.package('AnotherProduct') if fault == 'foreign bypass' else package
            extra = b.allocation('shortcut', owner, [request, leaf], [root, group, slot, actuator])
            for k, prefix in enumerate(([root, group], [root, group, slot])):
                via = b.usage('PartUsage', f'via{k}', extra, isReference=True, isComposite=False)
                b.chain_end(via, prefix)
        if fault == 'split conflict':
            second = b.definition('AllocationDefinition', 'Shortcut', domain)
            work = b.usage('ReferenceUsage', 'work', second, [flow], isEnd=True)
            unit_end = b.usage('ReferenceUsage', 'unit', second, [component], isEnd=True)
            jump = b.allocation('jump', second, [work, leaf, step], [unit_end, actuator, sink])
            b.chain_end(b.usage('PartUsage', 'via', jump, isReference=True), [unit_end, actuator])
            other = b.allocation('other', package, request, target, typed_by=second)
            b.chain_end(b.usage('PartUsage', 'via', other, isReference=True), [root, group])
        if fault in ('qualified', 'implicit qualified', 'short target', 'false locality'):
            probe = b.usage('ActionUsage', 'probe', system, isComposite=True)
            if fault == 'short target':
                b.allocation('direct', package, [request, leaf], [slot, actuator])
            elif fault == 'false locality':
                b.allocation('direct', package, [root, group, slot, probe], [root, group, slot, actuator])
            else:
                extra = b.allocation('direct', package, [root, probe], [root, group, slot, actuator])
                if fault == 'qualified':
                    for k, prefix in enumerate(([root, group], [root, group, slot])):
                        via = b.usage('PartUsage', f'via{k}', extra, isReference=True)
                        b.chain_end(via, prefix)
        roots.append((parent, request, root))
    if fault == 'dangling':
        edge = next(e for e in b.elements if e['@type'] == 'FeatureChaining'
                    and e['chainingFeature']['@id'] == group['@id'])
        edge['chainingFeature'] = {'@id': 'not-loaded'}
    if fault == 'missing prefix':
        edge = next(e for e in b.elements if e['@type'] == 'FeatureChaining'
                    and e['chainingFeature']['@id'] == group['@id'])
        edge.pop('chainingFeature')
    view = ModelView(b.elements, _traversal(b), sources=b.sources)
    scope = IncrementScope('INC-TEST-001', None, (), None, (), None,
                           scope_packages=(package['@id'], domain['@id']), system_of_interest_types=(system['@id'],))
    return view, scope, roots, child, leaf, group, slot, actuator


def _outbound(view, leaf):
    return list(view.traversal.traverse('allocatedTo', leaf, view.elements))


@pytest.mark.parametrize('fault', ['local', 'qualified local'])
def test_standalone_application_is_an_assignment_not_an_extra_physical_obligation(fault):
    view, scope, *_ = _case(fault=fault)
    for allocation in rc.architecture_allocations_in_scope(view, scope):
        judgment = rc.validate_architecture_allocation(view, scope, allocation)
        assert judgment.status == 'satisfied', judgment
        if view.index.name_of(allocation) == 'local':
            assert judgment.target and judgment.source
            assert not rc.is_logical_element(view, judgment.target)
            assert rc.allocation_hops(view, 'allocatedTo', judgment.source, increment=scope)[0] == [
                (judgment.target, allocation)]
            return
    pytest.fail('the local application was not checked')


def test_removing_the_parent_type_cannot_leave_a_braking_trace():
    view, scope, roots, child, leaf, *_ = _case(fault='untyped')
    assert rc.allocation_hops(view, 'allocatedTo', leaf['@id'], increment=scope)[0] == []
    assert not _outbound(view, leaf)
    for item in (roots[0][0], child):
        assert rc.validate_architecture_allocation(view, scope, item['@id']).status == 'violated'


@pytest.mark.parametrize('fault', ['implicit', 'wrong group', 'uncovered', 'wrong member', 'bypass', 'dangling',
                                   'duplicate', 'lost level', 'nested conflict', 'split conflict',
                                   'reverse conflict', 'definition root', 'inline', 'type missing'])
def test_parent_must_bind_the_right_group_and_complete_the_branch(fault):
    view, scope, roots, child, leaf, *_ = _case(fault=fault)
    result = rc.validate_architecture_allocation(view, scope, roots[0][0]['@id'])
    unreadable = fault in ('dangling', 'type missing')
    assert result.status == ('indeterminate' if unreadable else 'violated'), result
    hops, problems = rc.allocation_hops(view, 'allocatedTo', leaf['@id'], increment=scope)
    assert not hops
    assert bool(problems) == unreadable
    assert not _outbound(view, leaf)


def test_one_recipe_preserves_two_distinct_usage_paths_without_inventing_new_pairs():
    view, scope, roots, child, leaf, group, slot, actuator = _case(copies=2)
    for allocation in rc.architecture_allocations_in_scope(view, scope):
        judgment = rc.validate_architecture_allocation(view, scope, allocation)
        assert judgment.status == 'satisfied', judgment
    hop, = _outbound(view, leaf)
    assert hop.target['@id'] == actuator['@id']
    assert hop.api_object['@id'] == child['@id']
    assert hop.witness.get('responsibility_paths') == sorted([
        {'source': [request['@id'], leaf['@id']],
         'target': [root['@id'], group['@id'], slot['@id'], actuator['@id']],
         'allocations': [parent['@id'], child['@id']]}
        for parent, request, root in roots
    ], key=lambda path: path['allocations'])


@pytest.mark.parametrize('fault', ['qualified', 'implicit qualified', 'short target', 'short nested',
                                   'false locality', 'nested definition', 'nested usage', 'direct anchor'])
def test_part_prefix_neither_waives_grouping_nor_disqualifies_the_action(fault):
    view, scope, *_ = _case(fault=fault)
    direct, = (a for a in rc.architecture_allocations_in_scope(view, scope) if view.index.name_of(a) == 'direct')
    result = rc.validate_architecture_allocation(view, scope, direct)
    assert result.status == ('satisfied' if fault == 'qualified' else 'violated'), result
    assert result.source
    witnesses = {hop.api_object['@id'] for hop in _outbound(view, view.element(result.source))}
    assert (direct in witnesses) == (fault == 'qualified')


def test_only_selected_assignments_can_conflict_with_one_another():
    view, scope, roots, _, leaf, *_ = _case(fault='foreign bypass')
    bypass, = (a for a in view.index.elements_of_type('AllocationUsage') if view.index.name_of(a) == 'shortcut')
    selected = replace(scope, scope_packages=(*scope.scope_packages, view.index.owner_of(bypass)))
    for current, valid in ((scope, True), (selected, False), (scope, True)):
        result = rc.validate_architecture_allocation(view, current, roots[0][0]['@id'])
        assert result.status == ('satisfied' if valid else 'violated'), result
        assert bool(rc.allocation_hops(view, 'allocatedTo', leaf['@id'], increment=current)[0]) == valid


def test_foreign_success_does_not_hide_unreadable_local_group():
    view, scope, roots, child, leaf, *_ = _case(fault='foreign success', copies=2)
    hops, problems = rc.allocation_hops(view, 'allocatedTo', leaf['@id'], increment=scope)
    assert not hops and problems
    assert rc.validate_architecture_allocation(view, scope, child['@id']).status == 'indeterminate'
    hop, = _outbound(view, leaf)
    assert [p['allocations'][0] for p in hop.witness['responsibility_paths']] == [roots[1][0]['@id']]
    assert any(p['predicate'] == 'allocatedTo' for p in view.traversal.unsupported)


def test_a_valid_requirement_pair_cannot_borrow_a_responsibility_type():
    from de4sdv.semantic.increment_scope import resolve_increment
    from test_architecture_trace_checks import _architecture, _view

    a = _architecture()
    b = a.builder
    definition = b.definition('AllocationDefinition', 'Distribution', a.scenario.needs_package)
    work = b.usage('ReferenceUsage', 'work', definition, [a.function_def], isEnd=True)
    node = b.usage('ReferenceUsage', 'controller', definition, [a.system_def], isEnd=True)
    b.allocation('nested', definition, work, [node, a.logical_a])
    edge, = (e for e in b.elements if e.get('declaredName') == 'requirement0ToFnA')
    b.typed(edge, definition)
    view = _view(a)
    scope = resolve_increment(view, a.scenario.increment_id)
    result = rc.validate_architecture_allocation(view, scope, edge['@id'])
    assert result.status == 'violated', result
    assert not _outbound(view, a.scenario.requirements[0])


def test_another_valid_usage_does_not_rescue_the_untyped_parent():
    view, scope, roots, child, leaf, *_ = _case(fault='untyped', copies=2)
    broken, valid = (row[0]['@id'] for row in roots)
    assert rc.validate_architecture_allocation(view, scope, broken).status == 'violated'
    assert rc.validate_architecture_allocation(view, scope, valid).status == 'satisfied'
    hop, = _outbound(view, leaf)
    assert [path['allocations'] for path in hop.witness['responsibility_paths']] == [[valid, child['@id']]]


def test_unperformed_parent_cannot_borrow_its_siblings_action():
    view, scope, roots, child, leaf, *_ = _case(fault='disconnected', copies=2)
    hop, = _outbound(view, leaf)
    assert [p['allocations'] for p in hop.witness['responsibility_paths']] == [
        [roots[1][0]['@id'], child['@id']]]


def test_subsystem_can_delegate_again_without_losing_the_first_binding():
    view, scope, roots, child, leaf, *_ = _case(fault='recursive')
    for allocation in rc.architecture_allocations_in_scope(view, scope):
        result = rc.validate_architecture_allocation(view, scope, allocation)
        assert result.status == 'satisfied', result
    step, = view.index.owned_members(next(iter(view.index.typed_by(leaf['@id']))), 'ActionUsage')
    hop, = _outbound(view, view.element(step))
    path, = hop.witness['responsibility_paths']
    assert [view.index.name_of(k) for k in path['target']] == ['unit0', 'group', 'slot', 'output', 'sink']
    assert path['source'] == [roots[0][1]['@id'], leaf['@id'], step]
    assert path['allocations'] == [roots[0][0]['@id'], child['@id'], hop.api_object['@id']]


@pytest.mark.parametrize('fault', [None, 'missing', 'untyped', 'dangling'])
def test_living_integration_checks_every_performed_external_flow_even_after_removal(fault):
    view, *_ = _case(fault=fault, copies=2)
    revision = me.RevisionIdentity('d' * 40, 'project', 'commit', 'full-model')
    ev = evaluate_domain(view, 'vehicle', revision=revision)
    gates = {g.gate_id: g for g in ev.gates}
    assert 'functionAllocatedToLogicalElement' in gates
    gate = gates['functionAllocatedToLogicalElement']
    if fault == 'dangling':
        assert gate.state == me.STATE_INDETERMINATE
    elif fault:
        assert gate.is_blocking_violation
    else:
        assert gate.verdict == me.VERDICT_PASS
    assert 'logicalElementAllocatedToPhysicalElement' not in gates


def test_an_increment_requires_the_local_use_even_when_the_external_leaf_has_a_target():
    from test_architecture_trace_checks import _architecture, _evaluate, _subjects, G7

    a = _architecture()
    b = a.builder
    system, = (e for e in b.elements if e.get('declaredName') == 'FixtureSystemOfInterest')
    other = b.package('Reusable')
    process = b.definition('ActionDefinition', 'Process', other)
    command = b.usage('ActionUsage', 'command', process, isComposite=True)
    request = b.usage('ActionUsage', 'request', a.scenario.needs_package, [process])
    b.perform(system, request)
    b.allocation('otherAssignment', other, command, a.logical_a)
    verdicts = _subjects(_evaluate(a), G7)
    assert verdicts.get(request['@id']) == me.VERDICT_FAIL
    assert command['@id'] not in verdicts


@pytest.mark.parametrize('fault', ['truncated', 'flat composite', 'unreadable owner'])
def test_a_rooted_assignment_needs_the_entire_context(fault):
    view, scope, roots, _, leaf, *_ = _case(fault=fault)
    parent, request, _ = roots[0]
    result = rc.validate_architecture_allocation(view, scope, parent['@id'])
    assert result.status == ('indeterminate' if fault == 'unreadable owner' else 'violated'), result
    assert not _outbound(view, request)
    assert not _outbound(view, leaf)


def test_only_the_selected_scope_can_use_a_bound_child():
    view, scope, roots, child, leaf, _, _, actuator = _case(fault='foreign')
    package = view.index.owner_of(roots[0][0]['@id'])
    assert package
    selected = replace(scope, scope_packages=(*scope.scope_packages, package))
    for current, expected in ((scope, []), (selected, [(leaf['@id'], child['@id'])]), (scope, [])):
        assert rc.allocation_hops(view, 'allocatedTo', actuator['@id'], incoming=True, increment=current) == (expected, [])
    facts, problems = successor_parity.method_facts(view, 'allocatedTo')
    served, incomplete = successor_parity.traversal_facts(view.traversal, view, 'allocatedTo')
    assert not problems and not incomplete
    assert facts == served and len(facts) == 2


def test_grouping_remedy_identifies_the_assignment_instead_of_suggesting_removal():
    view, scope, roots, *_ = _case(fault='implicit')
    remedy = check_remedy(view, 'architectureAllocationValid', subject=roots[0][0]['@id'], scope=scope)
    assert remedy and 'assignment0' in remedy.text
    assert 'grouping' in remedy.text and 'ref part' in remedy.text
    assert 'remove it' not in remedy.text


@pytest.mark.parametrize('fault', ['orphaned child', 'missing prefix'])
def test_incomplete_ownership_or_chain_does_not_turn_into_absence_or_a_free_child(fault):
    view, scope, roots, _, leaf, *_ = _case(fault=fault)
    result = rc.validate_architecture_allocation(view, scope, roots[0][0]['@id'])
    assert result.status == 'indeterminate', result
    assert not _outbound(view, leaf)
    assert any(p['predicate'] == 'allocatedTo' for p in view.traversal.unsupported)


def test_two_uses_in_one_domain_cannot_share_one_responsibility_application():
    from test_architecture_trace_checks import _architecture, _evaluate, _subjects, G7

    a = _architecture()
    b = a.builder
    pkg = a.scenario.needs_package
    system, = (e for e in b.elements if e.get('declaredName') == 'FixtureSystemOfInterest')
    flow = b.definition('ActionDefinition', 'Process', pkg)
    command = b.usage('ActionUsage', 'command', flow, isComposite=True)
    distribution = b.definition('AllocationDefinition', 'Distribution', pkg)
    work = b.usage('ReferenceUsage', 'work', distribution, [flow], isEnd=True)
    controller = b.usage('ReferenceUsage', 'controller', distribution, [a.system_def], isEnd=True)
    b.allocation('dispatch', distribution, [work, command], [controller, a.logical_a])
    first = b.usage('ActionUsage', 'firstUse', pkg, [flow])
    second = b.usage('ActionUsage', 'secondUse', pkg, [flow])
    b.perform(system, first)
    b.perform(system, second)
    b.allocation('firstApplication', pkg, first, a.system, typed_by=distribution)
    verdicts = _subjects(_evaluate(a), G7)
    assert verdicts.get(second['@id']) == me.VERDICT_FAIL
    assert verdicts[first['@id']] == verdicts[command['@id']] == me.VERDICT_PASS

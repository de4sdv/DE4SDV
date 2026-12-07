"""The increment workflow, read from the increment's charter and evaluated.

The method is the workflow the increment's charter declares: charter ->
its definition -> ``action workflow : IncrementWorkflow`` -> the workflow
definition -> its step actions (ordered by successions from ``start`` to
``done``) -> their step definitions (``phase``, parameters) -> metadata usages
whose metadata definition declares ``check``. No kernel binding of the
workflow declarations is needed. Every check is evaluated; the step order only
ranks ``next``. Subjects come from the packages the charter declares.
Scenarios use the workflow of the frozen genuine-export cut; two lexical tests
read the checkout's live workflow file instead.
"""

from __future__ import annotations

import re
from pathlib import Path

from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic.increment_evaluation import evaluate_increment
from de4sdv.semantic.increment_scope import ModelView, resolve_increment
from de4sdv.semantic.increment_workflow import (
    UNBOUNDED,
    WORKFLOW_FEATURE,
    read_increment_method,
    read_revision_method,
)
from de4sdv.semantic.method_checks import method_checks
from increment_model_fixtures import (
    INFINITY,
    PHASE_LITERALS,
    WorkflowCheck,
    WorkflowParameter,
    WorkflowStep,
    attach_workflow,
    increment_scenario,
    increment_workflow,
    cut_method_builder,
    cut_workflow,
    ref,
    set_check,
    uncheck_step,
)
from test_revision_index import _traversal

WORKFLOW_FILE = (Path(__file__).resolve().parents[1]
                 / "textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml")
REVISION = me.RevisionIdentity("a" * 40, "project", "commit", "full-model")
P0, P4, P5, P10 = ("phase0_incrementFraming", "phase4_needs", "phase5_requirements", "phase10_vvEvidence")
P6, P7, P8 = ("phase6_functionalArchitecture", "phase7_logicalArchitecture", "phase8_physicalRealization")
P1, P2, P3, P11 = ("phase1_concernFraming", "phase2_operationalContext", "phase3_capabilityClassification",
                   "phase11_baseline")
P9 = "phase9_variabilityConfiguration"
P = WorkflowParameter
C = WorkflowCheck
ADVISORY = {"expectedArtifactsCoverIncrementContent", "needSubjectIsSystemOfInterest",
            "requirementSubjectIsSystemOfInterest", "requirementStatesSuccessCriteria",
            "requirementCarriedByArchitecture", "functionCarriesRequirement", "logicalElementCarriesFunction",
            "physicalPartEarnsItsPlace", "crossingHasSignalMapping", "signalMappingNamesSemanticSource",
            "computeNodeHasSoftwareAssignment",
            "verificationCaseHasEvidenceRecordOrStatus", "applicablePhaseContentPublished",
            "concernAnsweredInItsDomain"}
#: The checks of the architecture steps, which the fixture's charter does not declare applicable.
ARCHITECTURE = {"functionalRequirementAllocatedToFunction", "incrementHasFunction",
                "functionalArchitectureAllocationValid", "requirementCarriedByArchitecture",
                "functionCarriesRequirement", "functionAllocatedToLogicalElement",
                "logicalArchitectureAllocationValid", "logicalElementCarriesFunction",
                "logicalElementAllocatedToPhysicalElement", "physicalArchitectureAllocationValid",
                "physicalPartEarnsItsPlace",
                "crossingHasSignalMapping", "signalMappingNamesSemanticSource",
                "computeNodeDeclaredInEERealization", "computeNodeDeclaredOnce",
                "softwareToNodeAssignmentValid", "computeNodeHasSoftwareAssignment"}
#: The checks of the concern, context, classification, variability and baseline steps, which it does not
#: declare either.
CONTEXT_AND_PUBLICATION = {"concernHasStakeholder", "concernFramedByViewpoint", "incrementHasNonBoundaryConcern",
                           "incrementHasOperationalContext", "operationalContextHoldsSystemOfInterest",
                           "storyBindsSubjectToSystemOfInterest", "storyBindsActorsToContextParts",
                           "characteristicIsFeatureDelta", "incrementHasConfiguredProduct",
                           "configuredProductConfiguredByOneConfiguration", "publishedViewFramesConcern",
                           "publishedViewExposesContent", "incrementHasBaselineDecision",
                           "baselineDecisionStatesDisposition", "openGapStatesDisposition",
                           "applicablePhaseContentPublished", "concernAnsweredInItsDomain"}


def _named(scenario, name: str) -> dict:
    (element,) = [e for e in scenario.builder.elements if e.get("declaredName") == name]
    return element


def _view(scenario) -> ModelView:
    builder = scenario.builder
    return ModelView(builder.elements, _traversal(builder), sources=builder.sources)


def _method(scenario):
    view = _view(scenario)
    return read_increment_method(view, resolve_increment(view, scenario.increment_id),
                                 revision_label=REVISION.git_commit)


def _evaluate(scenario):
    return evaluate_increment(_view(scenario), scenario.increment_id, revision=REVISION)


def _scenario(applicable_phases=(P0, P4, P5, P10)):
    scenario = increment_scenario(cut_method_builder(), applicable_phases=applicable_phases)
    scenario.workflow = cut_workflow(scenario)
    return scenario


def _unit(evaluation, check):
    (unit,) = [u for u in evaluation.canonical.units if u.unit_id == check]
    return unit


def _children(evaluation, check):
    return [r for r in evaluation.canonical.results if r.unit_id == check and r.subject_id]


def _owner(builder, element) -> str | None:
    membership = next((m for m in builder.elements if m["@id"] == element["owningRelationship"]["@id"]), None)
    return membership["owningRelatedElement"]["@id"] if membership else None


def test_the_charter_declares_the_workflow_read_into_one_contract() -> None:
    scenario = _scenario()  # its charter definition specializes the cut's IncrementCharter
    method = _method(scenario)
    assert method.available, method.problems or method.reason
    assert not any(b["ontology_class"] in {"IncrementWorkflow", "MethodCheck"} for b in scenario.builder.bindings)
    obligations = method.contract.obligations
    assert len(obligations) == 64
    assert [o.obligation_id for o in obligations][:2] == ["incrementHasIdentifier", "incrementHasCharter"]
    by_id = {o.obligation_id: o for o in obligations}
    assert by_id["needHasValidationScenario"].predicate == "hasValidationScenario"
    assert {o.obligation_id for o in obligations if not o.required} == ADVISORY
    assert all(o.depends_on == () for o in obligations)  # successions rank, they never gate
    assert by_id["incrementHasCharter"].applicability_kind == me.APPLICABILITY_UNCONDITIONAL
    assert by_id["needHasValidationScenario"].applicability_kind == me.APPLICABILITY_DECLARED_PHASE
    assert (by_id["incrementHasCharter"].minimum_population, by_id["incrementHasCharter"].maximum_population) == (1, 1)
    assert by_id["needHasValidationScenario"].maximum_population is None
    assert by_id["requirementHasOneSubject"].cardinality == (1, 1)
    assert by_id["requirementHasVerificationMethod"].cardinality == (1, 1)
    assert by_id["needHasValidationScenario"].cardinality == (1, UNBOUNDED)
    assert by_id["requirementVerifiedByVerificationCase"].permitted_empty
    assert method.phases == (P0, P1, P2, P3, P4, P5, P6, P7, P8, P9, P10, P11)
    assert method.labels["needHasValidationScenario"]["check_definition"].endswith("MethodCheck")


def test_the_method_lists_every_step_with_its_parameters_whether_or_not_it_has_checks() -> None:
    """The frozen cut's workflow declares checks in each of its 12 steps; a step stripped of its checks is
    listed too."""
    assert [step["phase"] for step in _method(_scenario()).steps if step["checks"]] == list(PHASE_LITERALS)
    scenario = _scenario()
    uncheck_step(scenario, scenario.workflow, "defineVariabilityAndConfiguration")
    method = _method(scenario)
    steps = method.steps
    assert [step["phase"] for step in steps] == list(PHASE_LITERALS)
    assert [step["phase"] for step in steps if step["checks"]] == [P0, P1, P2, P3, P4, P5, P6, P7, P8, P10, P11]
    assert [step["step"] for step in steps if not step["checks"]] == ["defineVariabilityAndConfiguration"]
    assert steps[0]["checks"][:2] == ["incrementHasIdentifier", "incrementHasCharter"]
    assert len([check for step in steps for check in step["checks"]]) == len(method.contract.obligations)
    concerns = steps[1]
    assert (concerns["step"], concerns["definition"], concerns["optional"]) == (
        "frameConcerns", "DE4SDV_IncrementWorkflow::FrameConcerns", True)
    assert concerns["documentation"].startswith("Who cares and why? Rules: at least one concern of the increment "
                                                "is not typed by IncrementBoundaryConcern")
    assert concerns["checks"] == ["incrementHasNonBoundaryConcern", "concernHasStakeholder", "concernFramedByViewpoint"]
    assert [(p["parameter"], p["direction"], p["sysml_type"], p["type"], p["multiplicity"])
            for p in concerns["inputs"] + concerns["outputs"]] == [
        ("problemStatement", "in", "RequirementUsage", "DE4SDV_RequirementsKernel::ProblemStatement", [1, 1]),
        ("stakeholders", "out", "PartUsage", "DE4SDV_Stakeholders::Stakeholder", [1, "*"]),
        ("concerns", "out", "ConcernUsage", None, [1, "*"]),
    ]
    assert steps[0]["optional"] is False


def test_a_charter_without_a_workflow_has_no_executable_method() -> None:
    scenario = increment_scenario()
    increment_workflow(scenario.builder, [WorkflowStep("elaborateNeeds", P4, (
        P("needs", "Need", "RequirementUsage", bounds=(1, INFINITY)),), (
        C("needHasStatement", "requireConstraint", "needs"),))])
    method = _method(scenario)
    assert method.contract is None and "declares no workflow feature" in method.reason
    status = _evaluate(scenario).status()
    assert status["reason_codes"] == [me.CONTRACT_UNAVAILABLE]


def test_a_metadata_usage_without_a_check_attribute_is_not_a_check() -> None:
    scenario = _scenario()
    builder = scenario.builder
    note_definition = builder.definition("MetadataDefinition", "ReviewNote", scenario.framing)
    builder.own(note_definition, builder.new("AttributeUsage", name="text"), kind="FeatureMembership",
                member_name="text")
    note = builder.new("MetadataUsage", name="reviewNote")
    step_definition = next(e for e in builder.elements
                           if e["@id"] == _typing(builder, scenario.workflow["steps"]["elaborateNeeds"])["type"]["@id"])
    builder.own(step_definition, note, kind="FeatureMembership", member_name="reviewNote")
    builder.typed(note, note_definition)
    method = _method(scenario)
    assert method.available and "reviewNote" not in {o.obligation_id for o in method.contract.obligations}


def test_a_complete_increment_passes_every_blocking_check() -> None:
    evaluation = _evaluate(_scenario())
    for unit in evaluation.canonical.units:
        if unit.unit_id in ARCHITECTURE | CONTEXT_AND_PUBLICATION:  # the charter does not declare their phases
            assert unit.verdict == me.VERDICT_NOT_APPLICABLE, unit.unit_id
            continue
        if unit.unit_id in ADVISORY:
            continue
        assert (unit.coverage, unit.state, unit.verdict) == (
            me.COVERAGE_ASSESSED, me.STATE_COMPLETE, me.VERDICT_PASS), (unit.unit_id, unit.diagnostics)
    # Advisory failures never block: the fixture declares no system of interest
    # and states no success criteria.
    assert {u.unit_id for u in evaluation.canonical.units if u.verdict == me.VERDICT_FAIL} == {
        "needSubjectIsSystemOfInterest", "requirementSubjectIsSystemOfInterest", "requirementStatesSuccessCriteria"}
    assert _unit(evaluation, "verificationCaseHasEvidenceRecordOrStatus").state == me.STATE_INDETERMINATE
    status = evaluation.status()
    assert [(block["phase"], block["phase_exit"]) for block in status["phases"]] == [
        (P0, "READY"), (P1, "READY"), (P2, "READY"), (P3, "READY"), (P4, "READY"), (P5, "READY"), (P6, "READY"),
        (P7, "READY"), (P8, "READY"), (P9, "READY"), (P10, "READY"), (P11, "READY")]  # not declared: not applicable
    assert evaluation.next_obligation()["next"] is None
    assert evaluation.next_obligation()["method_side_blockers"] == []


def test_every_check_is_evaluated_and_next_follows_workflow_order() -> None:
    scenario = _scenario()
    builder = scenario.builder
    builder.remove(_named(scenario, "need0ValidationPlanning"))
    builder.remove(builder.feature_of(scenario.charter, "owner"))
    evaluation = _evaluate(scenario)
    assert _unit(evaluation, "needHasValidationScenario").verdict == me.VERDICT_FAIL
    assert _unit(evaluation, "incrementHasOwner").verdict == me.VERDICT_FAIL
    # Open framing and needs checks block nothing: later steps are evaluated.
    assert _unit(evaluation, "requirementDerivesFromNeed").verdict == me.VERDICT_PASS
    assert all(me.NOT_ATTEMPTED not in u.reason_codes for u in evaluation.canonical.units)
    assert evaluation.next_obligation()["next"]["gate"] == "incrementHasOwner"
    assert evaluation.next_obligation(phase=P4)["next"]["gate"] == "needHasValidationScenario"
    assert {entry["gate"] for entry in evaluation.gaps()["blocking"]} == {
        "incrementHasOwner", "needHasValidationScenario"}


def test_subjects_are_the_declared_scope_elements_of_the_parameter_type_or_kind() -> None:
    scenario = _scenario()
    builder = scenario.builder
    undeclared = builder.package("DE4SDV_FixtureOtherEvidence")
    builder.references(undeclared, scenario.usage)
    stray = builder.usage("VerificationCaseUsage", "strayVerification", undeclared,
                          [_named(scenario, "FixtureVerification")])
    evaluation = _evaluate(scenario)
    assert {r.subject_id for r in _children(evaluation, "needHasValidationScenario")} == {
        n["@id"] for n in scenario.needs}
    assert [r.subject_id for r in _children(evaluation, "incrementHasFramedConcern")] == [scenario.concern["@id"]]
    cases = [r.subject_id for r in _children(evaluation, "verificationCaseVerifiesRequirement")]
    assert cases == [scenario.cases[0]["@id"]] and stray["@id"] not in cases


def test_framing_always_applies_and_later_steps_need_their_phase_declared() -> None:
    evaluation = _evaluate(_scenario(applicable_phases=(P4,)))
    assert _unit(evaluation, "incrementHasCharter").verdict == me.VERDICT_PASS
    assert _unit(evaluation, "needHasValidationScenario").verdict == me.VERDICT_PASS
    assert _unit(evaluation, "requirementHasOneSubject").verdict == me.VERDICT_NOT_APPLICABLE


def test_a_population_above_the_parameter_multiplicity_fails() -> None:
    scenario = _scenario()
    builder = scenario.builder
    second = builder.usage("RequirementUsage", "secondProblemStatement", scenario.framing,
                           [scenario.vocabulary["ProblemStatement"]])
    builder.subject(second, scenario.definition, name="increment")
    unit = _unit(_evaluate(scenario), "incrementHasProblemStatement")
    assert (unit.verdict, unit.reason_codes) == (me.VERDICT_FAIL, (me.POPULATION_POLICY_VIOLATION,))
    assert "at most 1" in unit.diagnostics[0]


def test_the_parameter_multiplicity_sets_the_minimum_population() -> None:
    for bounds in ((0, INFINITY), (1, INFINITY)):
        scenario = increment_scenario()
        increment_workflow(scenario.builder, [WorkflowStep("planVerificationAndEvidence", P10, (
            P("verificationCases", None, "VerificationCaseUsage", bounds=bounds),), (
            C("verificationCaseVerifiesRequirement", "verifiesIncrementRequirement", "verificationCases"),))],
            charter=scenario.charter)
        scenario.builder.remove(scenario.cases[0])
        unit = _unit(_evaluate(scenario), "verificationCaseVerifiesRequirement")
        if bounds[0] == 0:
            assert (unit.state, unit.verdict) == (me.STATE_COMPLETE, me.VERDICT_NOT_APPLICABLE)
        else:
            assert (unit.verdict, unit.reason_codes) == (me.VERDICT_FAIL, (me.POPULATION_POLICY_VIOLATION,))


def test_an_unknown_check_id_fails_closed() -> None:
    scenario = increment_scenario()
    increment_workflow(scenario.builder, [WorkflowStep("elaborateNeeds", P4, (
        P("needs", "Need", "RequirementUsage", bounds=(1, INFINITY)),), (
        C("needSomething", "noSuchCheck", "needs"),))], charter=scenario.charter)
    method = _method(scenario)
    assert method.contract is None and any("noSuchCheck" in problem for problem in method.problems)
    assert _evaluate(scenario).phase_contract()["reason_codes"] == [me.INVALID_CONTRACT]


def test_a_check_about_something_other_than_a_step_parameter_is_invalid() -> None:
    scenario = _scenario()
    annotation = [e for e in scenario.builder.elements if e["@type"] == "Annotation"][0]
    annotation["annotatedElement"] = ref(scenario.needs[0])
    method = _method(scenario)
    assert method.contract is None and any("not a parameter of the step" in p for p in method.problems)


def test_cyclic_successions_are_invalid() -> None:
    scenario = increment_scenario()
    increment_workflow(scenario.builder, [
        WorkflowStep("elaborateNeeds", P4, (P("needs", "Need", "RequirementUsage", bounds=(1, INFINITY)),),
                     (C("needHasStatement", "requireConstraint", "needs"),)),
        WorkflowStep("specifyRequirements", P5, (
            P("requirements", "Requirement", "RequirementUsage", bounds=(1, INFINITY)),), (
            C("requirementHasOneSubject", "oneNativeSubject", "requirements"),)),
    ], charter=scenario.charter, successions=[("elaborateNeeds", "specifyRequirements"),
                                              ("specifyRequirements", "elaborateNeeds")])
    method = _method(scenario)
    assert method.contract is None and any("cycle" in problem for problem in method.problems)


def test_minimum_raises_the_number_of_targets_each_subject_needs() -> None:
    scenario = _scenario()
    set_check(scenario, scenario.workflow, "requirementDerivesFromNeed", minimum=2)
    evaluation = _evaluate(scenario)
    assert _unit(evaluation, "requirementDerivesFromNeed").verdict == me.VERDICT_FAIL


def test_one_native_subject_rejects_a_second_subject() -> None:
    scenario = _scenario()
    scenario.builder.subject(scenario.requirements[0], scenario.definition, name="secondSubject")
    verdicts = {r.subject_id: r.verdict for r in _children(_evaluate(scenario), "requirementHasOneSubject")}
    assert verdicts == {scenario.requirements[0]["@id"]: me.VERDICT_FAIL,
                        scenario.requirements[1]["@id"]: me.VERDICT_PASS}


def _set_verification_method(scenario, value) -> None:
    builder = scenario.builder
    feature = builder.library_feature("verificationMethod")
    holders = [e for e in builder.elements if e.get("name") == "verificationMethod" and e["@type"] == "AttributeUsage"]
    (first,) = [h for h in holders if _owner(builder, h) == scenario.requirements[0]["@id"]]
    builder.remove(first)
    builder.attribute(scenario.requirements[0], "verificationMethod", value, redefines=feature)


def test_one_verification_method_kind_requires_one_standard_kind() -> None:
    for value in ("review", ["test", "analyze"]):
        scenario = _scenario()
        _set_verification_method(scenario, value)
        verdicts = {r.subject_id: r.verdict
                    for r in _children(_evaluate(scenario), "requirementHasVerificationMethod")}
        assert verdicts[scenario.requirements[0]["@id"]] == me.VERDICT_FAIL, value
        assert verdicts[scenario.requirements[1]["@id"]] == me.VERDICT_PASS


def test_framing_checks_name_what_is_missing() -> None:
    scenario = _scenario()
    builder = scenario.builder
    builder.remove(builder.feature_of(scenario.charter, "owner"))
    stray = builder.usage("PartUsage", "strayAssumption", scenario.evidence_package,
                          [scenario.vocabulary["Assumption"]])
    evaluation = _evaluate(scenario)
    assert _unit(evaluation, "incrementHasOwner").verdict == me.VERDICT_FAIL
    # Framing reads the increment's own package: an assumption elsewhere is not counted.
    assert stray["@id"] not in {r.subject_id for r in _children(evaluation, "incrementHasAssumption")}
    assert _unit(evaluation, "incrementHasAssumption").verdict == me.VERDICT_PASS


def test_the_revision_method_is_the_one_workflow_its_charters_declare() -> None:
    scenario = _scenario()
    assert read_revision_method(_view(scenario), revision_label=REVISION.git_commit).available
    other = increment_workflow(scenario.builder, [WorkflowStep("elaborateNeeds", P4, (
        P("needs", "Need", "RequirementUsage", bounds=(1, INFINITY)),), (
        C("needHasStatement", "requireConstraint", "needs"),))], package_name="DE4SDV_OtherWorkflow")
    second_definition = scenario.builder.definition("ItemDefinition", "OtherCharter", scenario.framing,
                                                    [scenario.vocabulary["IncrementTraceObligations"]])
    second = scenario.builder.usage("ItemUsage", "otherCharter", scenario.framing, [second_definition])
    attach_workflow(scenario.builder, second, other["workflow"])
    method = read_revision_method(_view(scenario), revision_label=REVISION.git_commit)
    assert method.contract is None and "2 workflows" in method.reason


def test_the_contract_projection_names_step_parameter_and_subject_type() -> None:
    contract = _evaluate(_scenario()).phase_contract(P4)
    record = contract["gates"][-1]
    assert (record["obligation_id"], record["step"], record["parameter"], record["check"]) == (
        "needSubjectIsSystemOfInterest", "elaborateNeeds", "needs", "subjectIsSystemOfInterest")
    assert record["subject_type"].endswith("StakeholderNeedCandidate")
    assert record["what_satisfies"].startswith(
        "declare the system of interest in the increment's package, reference it from the charter")


def test_every_check_the_model_declares_is_supported() -> None:
    """Every check id in the checkout's (live) workflow file resolves in the engine."""
    text = re.sub(r"/\*.*?\*/", "", WORKFLOW_FILE.read_text(encoding="utf-8"), flags=re.S)
    used = set(re.findall(r':>>\s*check\s*=\s*"([^"]+)"', text))
    supported = set(method_checks(_view(_scenario())))
    assert used and used <= supported, used - supported


def test_a_population_failure_says_how_many_elements_of_which_type_to_keep() -> None:
    scenario = _scenario()
    builder = scenario.builder
    second = builder.usage("RequirementUsage", "secondProblemStatement", scenario.framing,
                           [scenario.vocabulary["ProblemStatement"]])
    builder.subject(second, scenario.definition, name="increment")
    evaluation = _evaluate(scenario)
    (entry,) = [g for g in evaluation.gaps()["blocking"] if g["gate"] == "incrementHasProblemStatement"]
    assert entry["kind"] == "violation"
    assert "exactly 1" in entry["what_to_author"] and "ProblemStatement" in entry["what_to_author"]
    assert "the population has 2 subjects" in entry["what_to_author"]


def test_the_model_charter_declares_the_workflow_feature_the_reader_follows() -> None:
    """The model's IncrementCharter owns the workflow feature the reader starts from."""
    text = re.sub(r"/\*.*?\*/", "", WORKFLOW_FILE.read_text(encoding="utf-8"), flags=re.S)
    charter = re.search(r"item def IncrementCharter\b[^{]*\{(.*?)\n  \}", text, re.S)
    assert charter is not None
    assert re.search(rf"\baction\s+{WORKFLOW_FEATURE}\s*:\s*IncrementWorkflow\b", charter.group(1))


def test_framing_counts_only_the_increments_own_package() -> None:
    """Framing checks read the package that owns the increment; later steps read the declared packages."""
    scenario = _scenario()
    builder = scenario.builder
    phase_decision = builder.usage("PartUsage", "phaseDecision", scenario.needs_package,
                                   [scenario.vocabulary["IncrementLifecycleDecision"]])
    evaluation = _evaluate(scenario)
    unit = _unit(evaluation, "incrementHasLifecycleDecision")
    assert unit.verdict == me.VERDICT_PASS, unit.diagnostics
    assert phase_decision["@id"] not in {r.subject_id for r in _children(evaluation, "incrementHasLifecycleDecision")}
    # A need in another declared package is still a subject of the needs step.
    assert {r.subject_id for r in _children(evaluation, "needHasStatement")} == {n["@id"] for n in scenario.needs}


def test_framed_concern_check_needs_one_framed_concern_of_the_own_package() -> None:
    scenario = _scenario()
    builder = scenario.builder
    unframed = builder.usage("ConcernUsage", "unframedConcern", scenario.framing)
    foreign = builder.usage("ConcernUsage", "foreignConcern", scenario.needs_package)
    evaluation = _evaluate(scenario)
    subjects = {r.subject_id for r in _children(evaluation, "incrementHasFramedConcern")}
    assert unframed["@id"] in subjects and foreign["@id"] not in subjects
    assert _unit(evaluation, "incrementHasFramedConcern").verdict == me.VERDICT_PASS
    viewpoint = _named(scenario, "selectedViewpoint")
    builder.remove(*[e for e in builder.elements if e.get("@type") == "FramedConcernMembership"
                     and e.get("owningRelatedElement", {}).get("@id") == viewpoint["@id"]])
    assert _unit(_evaluate(scenario), "incrementHasFramedConcern").verdict == me.VERDICT_FAIL


def test_a_step_multiplicity_that_cannot_be_decoded_makes_the_method_invalid() -> None:
    """A declared multiplicity is never read as a default: the method is invalid, not mandatory."""
    scenario = _scenario()
    index = _view(scenario).index
    (multiplicity,) = index.owned_members(scenario.workflow["steps"]["elaborateNeeds"]["@id"], "MultiplicityRange")
    (expression,) = index.owned_members(multiplicity)
    index.element(expression)["operator"] = "+"
    method = _method(scenario)
    assert method.contract is None
    assert any("elaborateNeeds" in problem and "multiplicity" in problem for problem in method.problems)


def _typing(builder, usage) -> dict:
    by_id = {e["@id"]: e for e in builder.elements}
    return next(by_id[r["@id"]] for r in usage["ownedRelationship"]
                if by_id[r["@id"]].get("@type") == "FeatureTyping" and not by_id[r["@id"]].get("isImplied"))


def _remove_need_statements(scenario) -> None:
    builder = scenario.builder
    builder.remove(*[e for e in builder.elements if e.get("@type") == "RequirementConstraintMembership"
                     and e.get("owningRelatedElement", {}).get("@id") in {n["@id"] for n in scenario.needs}])


def test_a_check_typed_by_a_method_check_specialization_is_a_check() -> None:
    scenario = _scenario()
    builder, workflow = scenario.builder, scenario.workflow
    package = next(e for e in builder.elements if e["@id"] == _owner(builder, workflow["check_definition"]))
    blocking = builder.definition("MetadataDefinition", "BlockingCheck", package, [workflow["check_definition"]])
    typing = _typing(builder, workflow["checks"]["needHasStatement"])
    typing["type"] = typing["general"] = ref(blocking)
    _remove_need_statements(scenario)
    assert _unit(_evaluate(scenario), "needHasStatement").verdict == me.VERDICT_FAIL


def test_a_tailored_step_definition_inherits_and_redefines_its_checks_and_parameters() -> None:
    scenario = _scenario()
    builder, workflow = scenario.builder, scenario.workflow
    typing = _typing(builder, workflow["steps"]["elaborateNeeds"])
    base = next(e for e in builder.elements if e["@id"] == typing["type"]["@id"])
    package = next(e for e in builder.elements if e["@id"] == _owner(builder, base))
    tailored = builder.definition("ActionDefinition", "TailoredElaborateNeeds", package, [base])
    typing["type"] = typing["general"] = ref(tailored)
    _remove_need_statements(scenario)
    evaluation = _evaluate(scenario)
    assert {o.obligation_id for o in evaluation.increment_method.contract.obligations if o.phase == P4} == {
        "needHasStatement", "needHasStakeholder", "needHasSource", "needHasRationale",
        "needHasValidationScenario", "needSubjectIsSystemOfInterest"}
    assert _unit(evaluation, "needHasStatement").verdict == me.VERDICT_FAIL
    # Redefining the parameter narrows every inherited check about it.
    needs = builder.new("RequirementUsage", name="needs", source=builder.sources[tailored["@id"]], direction="out")
    builder.own(tailored, needs, kind="FeatureMembership", member_name="needs")
    builder.relationship("Redefinition", needs, redefinedFeature=ref(workflow["parameters"][("elaborateNeeds", "needs")]),
                         redefiningFeature=ref(needs), general=ref(workflow["parameters"][("elaborateNeeds", "needs")]),
                         specific=ref(needs))
    builder.typed(needs, scenario.vocabulary["Need"])
    builder.multiplicity(needs, 3, INFINITY)
    unit = _unit(_evaluate(scenario), "needHasStakeholder")
    assert unit.reason_codes == (me.POPULATION_POLICY_VIOLATION,)


def test_an_ambiguous_increment_identity_is_an_error_of_the_framing_checks() -> None:
    scenario = _scenario()
    scenario.builder.usage("OccurrenceUsage", "incFixtureTwin", scenario.framing, [scenario.definition],
                           short=scenario.increment_id)
    evaluation = _evaluate(scenario)
    assert evaluation.status()["evaluation_state"] == me.STATE_ERROR
    assert _unit(evaluation, "incrementHasIdentifier").reason_codes == (me.SCOPE_RESOLUTION_ERROR,)
    step = evaluation.next_obligation()["next"]
    assert step["gate"] == "incrementHasIdentifier"
    assert step["what_to_author"].startswith("keep one occurrence usage with the declared short name INC-FIXTURE-001")


def test_a_charter_that_does_not_reference_the_increment_is_what_next_asks_to_author() -> None:
    scenario = _scenario()
    scenario.builder.remove(scenario.builder.feature_of(scenario.charter, "increment"))
    step = _evaluate(scenario).next_obligation()["next"]
    assert step["gate"] == "incrementHasCharter"
    assert step["what_to_author"].startswith("reference the increment from ")


def test_two_charters_fail_the_charter_check_of_the_framing_step() -> None:
    scenario = _scenario()
    builder = scenario.builder
    second = builder.usage("PartUsage", "secondCharter", scenario.framing, [_named(scenario, "FixtureCharter")])
    builder.attribute(second, "increment", scenario.usage, kind="PartUsage")
    step = _evaluate(scenario).next_obligation()["next"]
    assert step["gate"] == "incrementHasCharter"
    assert step["what_to_author"].startswith("keep exactly 1 IncrementCharter in the increment's package")

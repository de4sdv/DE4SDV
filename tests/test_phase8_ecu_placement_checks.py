"""Phase 8 E/E compute-node placement and software-to-node assignment checks (#554).

Tests all five acceptance criteria of issue #554 over synthetic export-shaped
models (and over both export-snapshot and API-revision-binding scopes):

1. An ECU declared in the E/E realization (*PhysicalEERealization) and referred
   to (or assigned software to) by the software realization
   (*PhysicalSoftwareRealization) passes.
2. An ECU declared in a software realization (*PhysicalSoftwareRealization) is
   detected (blocking).
3. An ECU declared a second time is detected (blocking).
4. "Can refer to" (import visibility) and "is assigned to"
   (SoftwareToNodeAssignment) are told apart; an import shows only the first.
5. A phase 8 package merged before the rule (no ComputeNodeAllocationElement /
   SoftwareToNodeAssignment typing) is not reported.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

import de4sdv.semantic.increment_workflow as workflow_reader
from de4sdv.semantic import method_evaluator as me
from de4sdv.semantic.increment_evaluation import evaluate_increment
from de4sdv.semantic.increment_scope import ModelView
from de4sdv.semantic.relation_checks import (
    ARCHITECTURE_LAYER_ANCHOR,
    COMPUTE_NODE,
    EXECUTION_ENVIRONMENT,
    EXECUTION_ENVIRONMENTS_FILE,
    LOGICAL_ARCHITECTURE_ANCHOR,
    PHYSICAL_EE_REALIZATION_ANCHOR,
    PHYSICAL_REALIZATION_ANCHOR,
    PHYSICAL_SOFTWARE_REALIZATION_ANCHOR,
    SOFTWARE_TO_NODE_ASSIGNMENT,
    compute_node_assignments,
    compute_node_imports,
)
from de4sdv.sysml_api.qualified_names import QualifiedNameIndex
from increment_model_fixtures import (
    INFINITY,
    ModelBuilder,
    WorkflowCheck,
    WorkflowParameter,
    WorkflowStep,
    increment_scenario,
    increment_workflow,
    ref,
)
from model_contract_fixtures import model_contract
from test_remedies import _problems, _remedied
from test_revision_index import _traversal

REPO_ROOT = Path(__file__).resolve().parents[1]
EXPORT_REVISION = me.RevisionIdentity("a" * 40, "", "", workflow_reader.EXPORT_SNAPSHOT_SCOPE)
API_REVISION = me.RevisionIdentity("a" * 40, "project", "commit", "full-model")
P0, P8 = "phase0_incrementFraming", "phase8_physicalRealization"
P, C = WorkflowParameter, WorkflowCheck

IN_EE = "computeNodeDeclaredInEERealization"
ONCE = "computeNodeDeclaredOnce"
VALID_ASSIGNMENT = "softwareToNodeAssignmentValid"
NODE_SOFTWARE = "computeNodeHasSoftwareAssignment"
CHECK_SOFTWARE = "computeNodeSoftwareAssignment"


@dataclass
class Phase8SplitScenario:
    """Synthetic Phase 8 increment with separate E/E and software realization packages."""

    scenario: Any
    logical_pkg: dict[str, Any]
    ee_pkg: dict[str, Any]
    sw_pkg: dict[str, Any]
    roots: dict[str, dict[str, Any]]
    anchors: dict[str, dict[str, Any]]
    lib_bindings: dict[str, str]
    logical_role: dict[str, Any]
    ee_system_def: dict[str, Any]
    sw_system_def: dict[str, Any]
    ecu_def: dict[str, Any]
    ecu: dict[str, Any]
    central_def: dict[str, Any]
    central: dict[str, Any]
    sw_def: dict[str, Any]
    sw_app: dict[str, Any]
    assignment: dict[str, Any] | None

    @property
    def builder(self) -> ModelBuilder:
        return self.scenario.builder


def _annotate(builder: ModelBuilder, target: dict[str, Any], metadata_def: dict[str, Any]) -> dict[str, Any]:
    md = builder.usage("MetadataUsage", None, target, [metadata_def])
    builder.relationship("Annotation", md, annotatedElement=ref(target), annotatingElement=ref(md))
    return md


def _bind_anchors(builder: ModelBuilder) -> dict[str, dict[str, Any]]:
    base = builder.kernel_definition(ARCHITECTURE_LAYER_ANCHOR)
    logical = builder.kernel_definition(LOGICAL_ARCHITECTURE_ANCHOR)
    physical = builder.kernel_definition(PHYSICAL_REALIZATION_ANCHOR)
    phys_ee = builder.kernel_definition(PHYSICAL_EE_REALIZATION_ANCHOR)
    phys_sw = builder.kernel_definition(PHYSICAL_SOFTWARE_REALIZATION_ANCHOR)
    builder.specializes(logical, base)
    builder.specializes(physical, base)
    builder.specializes(phys_ee, physical)
    builder.specializes(phys_sw, physical)
    return {"base": base, "logical": logical, "physical": physical, "ee": phys_ee, "sw": phys_sw}


def _attach_phase8_workflow(builder: ModelBuilder, charter: dict[str, Any]) -> None:
    increment_workflow(builder, [
        WorkflowStep("frameIncrement", P0, (P("increment", "EngineeringIncrement", "OccurrenceUsage"),)),
        WorkflowStep("definePhysicalRealization", P8, (
            P("logicalElements", None, "PartUsage", "in", (1, INFINITY)),
            P("physicalElements", None, "PartUsage", "out", (1, INFINITY)),
            P("computeNodes", None, "PartUsage", "out", (0, INFINITY)),
            P("nodeAssignments", SOFTWARE_TO_NODE_ASSIGNMENT, "AllocationUsage", "out", (0, INFINITY)),
        ), (
            C("logicalElementAllocatedToPhysicalElement", "allocatedTo", "logicalElements"),
            C(IN_EE, IN_EE, "computeNodes"),
            C(ONCE, ONCE, "computeNodes"),
            C(VALID_ASSIGNMENT, VALID_ASSIGNMENT, "nodeAssignments"),
            C(NODE_SOFTWARE, CHECK_SOFTWARE, "computeNodes", advisory=True),
        )),
    ], charter=charter)


def _split_scenario(
    *,
    label: str = "phase8-ee",
    import_kind: str = "namespace",
    with_assignment: bool = True,
    nested_ecu: bool = True,
    ee_in_expected_artifacts: bool = True,
) -> Phase8SplitScenario:
    b = ModelBuilder(label=label, kernel_packages=True)
    scenario = increment_scenario(b, applicable_phases=(P0, P8), name="Split")
    anchors = _bind_anchors(b)
    exec_pkg = b.package("DE4SDV_ExecutionEnvironments", source=EXECUTION_ENVIRONMENTS_FILE)
    vcn = b.definition("PartDefinition", "ComputeNode", exec_pkg)
    env_def = b.definition("PartDefinition", "ExecutionEnvironment", exec_pkg)
    lib_bindings = {COMPUTE_NODE: vcn["@id"], EXECUTION_ENVIRONMENT: env_def["@id"]}
    roots = {
        COMPUTE_NODE: vcn,
        EXECUTION_ENVIRONMENT: env_def,
        SOFTWARE_TO_NODE_ASSIGNMENT: b.kernel_definition(SOFTWARE_TO_NODE_ASSIGNMENT),
    }

    logical_pkg = b.package("DE4SDV_SplitLogicalArchitecture")
    ee_pkg = b.package("DE4SDV_SplitPhysicalEERealization")
    sw_pkg = b.package("DE4SDV_SplitPhysicalSoftwareRealization")

    artifacts = ["DE4SDV_SplitFraming", "DE4SDV_SplitLogicalArchitecture", "DE4SDV_SplitPhysicalSoftwareRealization"]
    if ee_in_expected_artifacts:
        artifacts.append("DE4SDV_SplitPhysicalEERealization")
    b.remove(b.feature_of(scenario.charter, "expectedArtifacts"))
    b.attribute(scenario.charter, "expectedArtifacts", artifacts)

    logical_root = b.definition("PartDefinition", "SplitLogicalSystem", logical_pkg)
    _annotate(b, logical_root, anchors["logical"])
    logical_def = b.definition("PartDefinition", "SplitLogicalRole", logical_pkg)
    logical_role = b.usage("PartUsage", "drivingCommandRole", logical_root, [logical_def],
                           membership="FeatureMembership")

    # E/E realization declares two distinct compute nodes under #PhysicalEERealization:
    ecu_def = b.definition("PartDefinition", "SplitActuationECU", ee_pkg, [vcn])
    central_def = b.definition("PartDefinition", "SplitCentralComputer", ee_pkg, [vcn])
    ee_system_def = b.definition("PartDefinition", "SplitVehicleNetworkPhysicalSystem", ee_pkg)
    _annotate(b, ee_system_def, anchors["ee"])
    if nested_ecu:
        ecu = b.usage("PartUsage", "actuationECU", ee_system_def, [ecu_def], membership="FeatureMembership")
        central = b.usage("PartUsage", "centralComputer", ee_system_def, [central_def], membership="FeatureMembership")
    else:
        ecu = b.usage("PartUsage", "actuationECU", ee_pkg, [ecu_def])
        _annotate(b, ecu, anchors["ee"])
        central = b.usage("PartUsage", "centralComputer", ee_pkg, [central_def])
        _annotate(b, central, anchors["ee"])

    # Software realization holds software under #PhysicalSoftwareRealization and imports E/E realization
    sw_system_def = b.definition("PartDefinition", "SplitSoftwareSystem", sw_pkg)
    _annotate(b, sw_system_def, anchors["sw"])
    sw_def = b.definition("PartDefinition", "SplitActuationApp", sw_pkg)
    sw_app = b.usage("PartUsage", "actuationApp", sw_system_def, [sw_def], membership="FeatureMembership")
    b.allocation("roleToApp", sw_pkg, logical_role, sw_app)

    if import_kind == "namespace":
        b.namespace_import(sw_pkg, ee_pkg)
    elif import_kind == "membership":
        b.membership_import(sw_pkg, ecu)
    elif import_kind == "none":
        pass
    else:
        raise ValueError(import_kind)

    assignment = None
    if with_assignment:
        assignment = b.allocation("appAssignedToActuationECU", sw_pkg, sw_app, ecu,
                                  typed_by=roots[SOFTWARE_TO_NODE_ASSIGNMENT])

    _attach_phase8_workflow(b, scenario.charter)
    return Phase8SplitScenario(
        scenario=scenario, logical_pkg=logical_pkg, ee_pkg=ee_pkg, sw_pkg=sw_pkg, roots=roots,
        anchors=anchors, lib_bindings=lib_bindings,
        logical_role=logical_role, ee_system_def=ee_system_def, sw_system_def=sw_system_def,
        ecu_def=ecu_def, ecu=ecu, central_def=central_def, central=central,
        sw_def=sw_def, sw_app=sw_app, assignment=assignment,
    )


def _view(b: ModelBuilder, lib_bindings: dict[str, str] | None = None) -> ModelView:
    return ModelView(b.elements, _traversal(b), sources=b.sources, library_bindings=lib_bindings)


def _evaluate(s: Phase8SplitScenario, *, revision: me.RevisionIdentity = EXPORT_REVISION):
    return evaluate_increment(_view(s.builder, s.lib_bindings), s.scenario.increment_id, revision=revision)


def _verdicts(evaluation, gate: str) -> dict[str, str | None]:
    return {evaluation.view.index.name_of(r.subject_id): r.verdict
            for r in evaluation.canonical.results if r.unit_id == gate and r.subject_id}


def _gate_results(evaluation, gate: str) -> dict[str, Any]:
    return {evaluation.view.index.name_of(r.subject_id): r
            for r in evaluation.canonical.results if r.unit_id == gate and r.subject_id}


def _phase8(evaluation) -> dict[str, Any]:
    return next(p for p in evaluation.status()["phases"] if p["phase"] == P8)


# ---------------------------------------------------------------------------
# Case 1: ECU declared in E/E realization and referred to by software passes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("import_kind", ("namespace", "membership"))
@pytest.mark.parametrize("nested_ecu", (True, False))
@pytest.mark.parametrize("revision", (EXPORT_REVISION, API_REVISION))
def test_case1_ecu_in_ee_realization_and_referred_from_software_passes(
    import_kind: str, nested_ecu: bool, revision: me.RevisionIdentity,
) -> None:
    s = _split_scenario(label=f"c1-{import_kind}-{nested_ecu}", import_kind=import_kind,
                        with_assignment=True, nested_ecu=nested_ecu)
    ev = _evaluate(s, revision=revision)
    assert ev.gaps()["blocking"] == []
    assert _phase8(ev)["phase_exit"] == "READY"
    assert _verdicts(ev, IN_EE) == {"actuationECU": me.VERDICT_PASS, "centralComputer": me.VERDICT_PASS}
    assert _verdicts(ev, ONCE) == {"actuationECU": me.VERDICT_PASS, "centralComputer": me.VERDICT_PASS}
    assert _verdicts(ev, VALID_ASSIGNMENT) == {"appAssignedToActuationECU": me.VERDICT_PASS}
    assert _verdicts(ev, NODE_SOFTWARE)["actuationECU"] == me.VERDICT_PASS
    assert _verdicts(ev, "logicalElementAllocatedToPhysicalElement") == {"drivingCommandRole": me.VERDICT_PASS}


def test_case1_reference_subsetting_in_software_realization_is_not_counted_as_redeclaration() -> None:
    """``ref part actuationECU = ee::actuationECU;`` (ReferenceSubsetting) refers to the E/E node; it
    declares no compute node of its own and passes both placement and uniqueness."""
    s = _split_scenario(label="c1-ref-subsetting")
    ref_usage = s.builder.usage("PartUsage", "actuationECU", s.sw_pkg, [s.ecu_def])
    s.builder.reference_subsetting(ref_usage, s.ecu)
    ev = _evaluate(s)
    assert ev.gaps()["blocking"] == []
    assert _verdicts(ev, IN_EE) == {"actuationECU": me.VERDICT_PASS, "centralComputer": me.VERDICT_PASS}
    assert _verdicts(ev, ONCE) == {"actuationECU": me.VERDICT_PASS, "centralComputer": me.VERDICT_PASS}


def test_case1_reused_ee_ecu_outside_expected_artifacts_enters_via_node_assignment_and_passes() -> None:
    """A software-only increment importing and assigning software to a baseline E/E realization package
    outside its expectedArtifacts passes all blocking checks."""
    s = _split_scenario(label="c1-reused-ee", ee_in_expected_artifacts=False, with_assignment=True)
    ev = _evaluate(s)
    assert ev.gaps()["blocking"] == []
    assert _verdicts(ev, IN_EE) == {"actuationECU": me.VERDICT_PASS}
    assert _verdicts(ev, ONCE) == {"actuationECU": me.VERDICT_PASS}
    assert _verdicts(ev, VALID_ASSIGNMENT) == {"appAssignedToActuationECU": me.VERDICT_PASS}
    assert _verdicts(ev, NODE_SOFTWARE) == {"actuationECU": me.VERDICT_PASS}


def test_case1_dual_typed_ecu_does_not_break_allocated_to() -> None:
    """An E/E ECU composed inside #PhysicalEERealization and specializing VehicleComputeNode
    receives a logical-to-physical allocatedTo cleanly without overlapping-class errors."""
    s = _split_scenario(label="c1-dual-typed")
    logical_root = next(e for e in s.builder.elements if e.get("declaredName") == "SplitLogicalSystem")
    logical_ee = s.builder.usage("PartUsage", "eeActuationRole", logical_root,
                                 [s.builder.definition("PartDefinition", "EERole", s.logical_pkg)],
                                 membership="FeatureMembership")
    s.builder.allocation("eeRoleToActuationECU", s.ee_pkg, logical_ee, s.ecu)
    ev = _evaluate(s)
    assert ev.gaps()["blocking"] == []
    assert _verdicts(ev, "logicalElementAllocatedToPhysicalElement") == {
        "drivingCommandRole": me.VERDICT_PASS,
        "eeActuationRole": me.VERDICT_PASS,
    }


def test_case1_two_distinct_zonal_ecus_of_same_part_definition_in_same_ee_package_pass() -> None:
    """KerML classifier vs. usage: two distinct zonal controllers typed by the same hardware
    ``PartDefinition`` inside one ``#PhysicalEERealization`` root are two instances, not a
    duplicate declaration."""
    s = _split_scenario(label="c1-zonal-shared-def")
    zone_def = s.builder.definition("PartDefinition", "ZonalControllerECU", s.ee_pkg, [s.roots[COMPUTE_NODE]])
    s.builder.usage("PartUsage", "frontZoneECU", s.ee_system_def, [zone_def], membership="FeatureMembership")
    s.builder.usage("PartUsage", "rearZoneECU", s.ee_system_def, [zone_def], membership="FeatureMembership")
    ev = _evaluate(s)
    assert ev.gaps()["blocking"] == []
    assert _verdicts(ev, ONCE)["frontZoneECU"] == me.VERDICT_PASS
    assert _verdicts(ev, ONCE)["rearZoneECU"] == me.VERDICT_PASS


def test_case1_shared_platform_base_ecu_definition_in_separate_ee_packages_passes() -> None:
    """A shared hardware classifier declared outside realization packages (e.g. a platform library
    base) may type distinct compute nodes in separate E/E realization packages."""
    s = _split_scenario(label="c1-platform-base")
    base_node = s.roots[COMPUTE_NODE]
    s.builder.usage("PartUsage", "frontZoneNode", s.ee_system_def, [base_node], membership="FeatureMembership")
    other_ee = s.builder.package("DE4SDV_OtherPhysicalEERealization")
    other_sys = s.builder.definition("PartDefinition", "OtherEEPhysicalSystem", other_ee)
    _annotate(s.builder, other_sys, s.anchors["ee"])
    s.builder.usage("PartUsage", "rearZoneNode", other_sys, [base_node], membership="FeatureMembership")
    ev = _evaluate(s)
    assert ev.gaps()["blocking"] == []
    assert _verdicts(ev, ONCE)["frontZoneNode"] == me.VERDICT_PASS


def test_case1_shared_board_in_engineering_execution_environment_excluded_from_system1_checks() -> None:
    """A rigid hardware ComputeNode specialization composed inside an ExecutionEnvironment
    (System 2 engineering host) is excluded from Phase 8 System 1 compute-node checks even when
    declared in a Phase 8 increment package, while the same hardware type composed inside
    #PhysicalEERealization passes."""
    s = _split_scenario(label="c1-shared-board-sys1-sys2", with_assignment=True)
    exec_pkg = next(e for e in s.builder.elements if e.get("declaredName") == "DE4SDV_ExecutionEnvironments")
    eng_env = s.builder.definition("PartDefinition", "EngineeringExecutionEnvironment", exec_pkg,
                                   [s.roots[EXECUTION_ENVIRONMENT]])
    shared_board = s.builder.definition("PartDefinition", "SharedOrinBoard", exec_pkg, [s.roots[COMPUTE_NODE]])
    # System 1 vehicle usage inside #PhysicalEERealization
    s.builder.usage("PartUsage", "vehicleOrinNode", s.ee_system_def, [shared_board], membership="FeatureMembership")
    # System 2 bench host usage inside EngineeringExecutionEnvironment in the same increment package
    bench_host = s.builder.usage("PartUsage", "benchOrinHost", s.sw_pkg, [eng_env])
    s.builder.usage("PartUsage", "benchOrinBoard", bench_host, [shared_board], membership="FeatureMembership")
    ev = _evaluate(s)
    assert ev.gaps()["blocking"] == []
    assert _phase8(ev)["phase_exit"] == "READY"
    in_ee = _verdicts(ev, IN_EE)
    assert in_ee["vehicleOrinNode"] == me.VERDICT_PASS
    assert "benchOrinBoard" not in in_ee


# ---------------------------------------------------------------------------
# Case 2: ECU declared in a software realization is detected (blocking)
# ---------------------------------------------------------------------------


def test_case2_ecu_usage_declared_in_software_realization_is_detected() -> None:
    s = _split_scenario(label="c2-sw-usage", with_assignment=False)
    rogue_def = s.builder.definition("PartDefinition", "RogueSoftwareECU", s.sw_pkg, [s.roots[COMPUTE_NODE]])
    s.builder.usage("PartUsage", "rogueECU", s.sw_system_def, [rogue_def], membership="FeatureMembership")
    ev = _evaluate(s)
    assert _phase8(ev)["phase_exit"] == "BLOCKED"
    assert _verdicts(ev, IN_EE)["rogueECU"] == me.VERDICT_FAIL
    assert _verdicts(ev, IN_EE)["actuationECU"] == me.VERDICT_PASS
    diag = " ".join(_gate_results(ev, IN_EE)["rogueECU"].diagnostics)
    assert "PhysicalSoftwareRealization" in diag and "PhysicalEERealization" in diag


def test_case2_nested_ecu_usage_inside_software_system_is_detected() -> None:
    s = _split_scenario(label="c2-sw-nested", with_assignment=False)
    rogue_def = s.builder.definition("PartDefinition", "EmbeddedSoftwareECU", s.sw_pkg, [s.roots[COMPUTE_NODE]])
    s.builder.usage("PartUsage", "embeddedECU", s.sw_system_def, [rogue_def], membership="FeatureMembership")
    ev = _evaluate(s)
    assert _phase8(ev)["phase_exit"] == "BLOCKED"
    assert _verdicts(ev, IN_EE)["embeddedECU"] == me.VERDICT_FAIL


def test_case2_uninstantiated_ecu_definition_in_software_realization_is_detected() -> None:
    s = _split_scenario(label="c2-sw-def-only", with_assignment=False)
    s.builder.definition("PartDefinition", "SoftwareDeclaredECUDef", s.sw_pkg, [s.roots[COMPUTE_NODE]])
    ev = _evaluate(s)
    assert _phase8(ev)["phase_exit"] == "BLOCKED"
    assert _verdicts(ev, IN_EE)["SoftwareDeclaredECUDef"] == me.VERDICT_FAIL


def test_case2_assignment_targeting_ecu_in_software_realization_fails_both_gates() -> None:
    s = _split_scenario(label="c2-sw-target", with_assignment=False)
    rogue_def = s.builder.definition("PartDefinition", "LocalSoftwareECU", s.sw_pkg, [s.roots[COMPUTE_NODE]])
    rogue = s.builder.usage("PartUsage", "localECU", s.sw_system_def, [rogue_def], membership="FeatureMembership")
    s.builder.allocation("badAssignment", s.sw_pkg, s.sw_app, rogue, typed_by=s.roots[SOFTWARE_TO_NODE_ASSIGNMENT])
    ev = _evaluate(s)
    assert _phase8(ev)["phase_exit"] == "BLOCKED"
    assert _verdicts(ev, IN_EE)["localECU"] == me.VERDICT_FAIL
    assert _verdicts(ev, VALID_ASSIGNMENT)["badAssignment"] == me.VERDICT_FAIL


def test_case2_ecu_declared_in_non_ee_package_is_detected() -> None:
    s = _split_scenario(label="c2-other-pkg", with_assignment=False)
    other_pkg = s.builder.package("DE4SDV_SplitOtherPhysical")
    s.builder.remove(s.builder.feature_of(s.scenario.charter, "expectedArtifacts"))
    s.builder.attribute(s.scenario.charter, "expectedArtifacts", [
        "DE4SDV_SplitFraming", "DE4SDV_SplitLogicalArchitecture",
        "DE4SDV_SplitPhysicalEERealization", "DE4SDV_SplitPhysicalSoftwareRealization",
        "DE4SDV_SplitOtherPhysical",
    ])
    other_def = s.builder.definition("PartDefinition", "MisplacedECU", other_pkg, [s.roots[COMPUTE_NODE]])
    s.builder.usage("PartUsage", "misplacedECU", other_pkg, [other_def])
    ev = _evaluate(s)
    assert _verdicts(ev, IN_EE)["misplacedECU"] == me.VERDICT_FAIL


# ---------------------------------------------------------------------------
# Case 3: An ECU declared a second time is detected (blocking)
# ---------------------------------------------------------------------------


def test_case3_same_ecu_definition_declared_again_in_software_realization_is_detected() -> None:
    s = _split_scenario(label="c3-dup-in-sw")
    s.builder.usage("PartUsage", "actuationECUCopy", s.sw_system_def, [s.ecu_def], membership="FeatureMembership")
    ev = _evaluate(s)
    assert _phase8(ev)["phase_exit"] == "BLOCKED"
    assert _verdicts(ev, IN_EE)["actuationECUCopy"] == me.VERDICT_FAIL
    assert _verdicts(ev, ONCE)["actuationECU"] == me.VERDICT_FAIL
    assert _verdicts(ev, ONCE)["actuationECUCopy"] == me.VERDICT_FAIL


def test_case3_same_ecu_declared_twice_within_ee_realization_is_detected() -> None:
    """Declaring a second usage with the same name inside the E/E realization without ``:>>``
    redefinition is blocked as a duplicate declaration."""
    s = _split_scenario(label="c3-dup-in-ee")
    s.builder.usage("PartUsage", "actuationECU", s.ee_pkg, [s.ecu_def])
    ev = _evaluate(s)
    assert _phase8(ev)["phase_exit"] == "BLOCKED"
    results = [r for r in ev.canonical.results if r.unit_id == ONCE and r.subject_id
               and ev.view.index.name_of(r.subject_id) == "actuationECU"]
    assert len(results) == 2 and all(r.verdict == me.VERDICT_FAIL for r in results)
    assert _verdicts(ev, ONCE)["centralComputer"] == me.VERDICT_PASS


def test_case3_same_ecu_declared_again_in_another_increment_package_is_detected() -> None:
    """Cross-increment duplicate: another E/E package outside expectedArtifacts instantiates the same
    ECU definition -> still detected."""
    s = _split_scenario(label="c3-cross-inc")
    other_ee = s.builder.package("DE4SDV_OtherPhysicalEERealization")
    s.builder.usage("PartUsage", "duplicateCentral", other_ee, [s.central_def])
    ev = _evaluate(s)
    assert _verdicts(ev, ONCE)["centralComputer"] == me.VERDICT_FAIL
    assert _verdicts(ev, ONCE)["actuationECU"] == me.VERDICT_PASS


def test_case3_same_short_name_on_two_ecus_is_detected() -> None:
    s = _split_scenario(label="c3-short-name")
    s.ecu["declaredShortName"] = "ECU-ACT-01"
    other_ee = s.builder.package("DE4SDV_OtherPhysicalEERealization")
    other_def = s.builder.definition("PartDefinition", "OtherActuationECU", other_ee, [s.roots[COMPUTE_NODE]])
    s.builder.usage("PartUsage", "otherActuationECU", other_ee, [other_def], short="ECU-ACT-01")
    ev = _evaluate(s)
    assert _verdicts(ev, ONCE)["actuationECU"] == me.VERDICT_FAIL


def test_case3_same_name_within_increment_scope_with_different_definitions_is_detected() -> None:
    s = _split_scenario(label="c3-same-name-in-scope")
    alt_def = s.builder.definition("PartDefinition", "SecondActuationECUDef", s.ee_pkg, [s.roots[COMPUTE_NODE]])
    s.builder.usage("PartUsage", "actuationECU", s.ee_pkg, [alt_def])
    ev = _evaluate(s)
    results = [r for r in ev.canonical.results if r.unit_id == ONCE and r.subject_id
               and ev.view.index.name_of(r.subject_id) == "actuationECU"]
    assert len(results) == 2
    assert all(r.verdict == me.VERDICT_FAIL for r in results)


def test_case3_authored_redefinition_in_same_ee_package_is_not_a_duplicate() -> None:
    """Refining an inherited ECU usage via ``part :>> actuationECU`` inside the same E/E package is
    not a second ECU declaration."""
    s = _split_scenario(label="c3-redef-ok", nested_ecu=True)
    net_usage = s.builder.usage("PartUsage", "vehicleNetwork", s.ee_pkg, [s.ee_system_def])
    refined = s.builder.usage("PartUsage", "actuationECU", net_usage, [s.ecu_def], membership="FeatureMembership")
    s.builder.relationship("Redefinition", refined, general=ref(s.ecu), specific=ref(refined),
                           subsettedFeature=ref(s.ecu), subsettingFeature=ref(refined),
                           redefinedFeature=ref(s.ecu), redefiningFeature=ref(refined))
    ev = _evaluate(s)
    assert ev.gaps()["blocking"] == []


# ---------------------------------------------------------------------------
# Case 4: "Can refer to" (import) vs "is assigned to" (SoftwareToNodeAssignment)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("import_kind", ("namespace", "membership"))
def test_case4_import_shows_only_can_refer_to_never_is_assigned_to(import_kind: str) -> None:
    """With only an import (namespace or membership) and no SoftwareToNodeAssignment:
    - compute_node_imports reports the software package's import ('can refer to');
    - compute_node_assignments is empty ('not assigned to');
    - blocking gates still pass (Phase 8 READY, Case 1);
    - advisory computeNodeHasSoftwareAssignment explicitly reports import-only visibility."""
    s = _split_scenario(label=f"c4-import-only-{import_kind}", import_kind=import_kind, with_assignment=False)
    view = _view(s.builder, s.lib_bindings)

    imports = compute_node_imports(view, s.ecu["@id"])
    assert any(pkg == s.sw_pkg["@id"] for pkg, _imp, _kind in imports), imports
    assignments, problems = compute_node_assignments(view, s.ecu["@id"])
    assert assignments == [] and problems == []

    ev = _evaluate(s)
    assert ev.gaps()["blocking"] == []
    assert _phase8(ev)["phase_exit"] == "READY"
    result = _gate_results(ev, NODE_SOFTWARE)["actuationECU"]
    assert result.verdict == me.VERDICT_FAIL
    diag = " ".join(result.diagnostics)
    assert "DE4SDV_SplitPhysicalSoftwareRealization" in diag
    assert "can refer to" in diag
    assert "SoftwareToNodeAssignment" in diag


def test_case4_assignment_flips_node_to_assigned_while_unassigned_peer_stays_import_only() -> None:
    s = _split_scenario(label="c4-assigned-vs-imported", import_kind="namespace", with_assignment=True)
    view = _view(s.builder, s.lib_bindings)

    ecu_assigned, _ = compute_node_assignments(view, s.ecu["@id"])
    central_assigned, _ = compute_node_assignments(view, s.central["@id"])
    assert ecu_assigned == [(s.sw_app["@id"], s.assignment["@id"])]
    assert central_assigned == []
    assert any(pkg == s.sw_pkg["@id"] for pkg, _imp, _kind in compute_node_imports(view, s.central["@id"]))

    ev = _evaluate(s)
    assert _verdicts(ev, NODE_SOFTWARE) == {
        "actuationECU": me.VERDICT_PASS,
        "centralComputer": me.VERDICT_FAIL,
    }


def test_case4_untyped_allocation_and_plain_dependency_do_not_count_as_assignment() -> None:
    """Near misses: an untyped allocation and a plain dependency between software and ECU do NOT
    satisfy SoftwareToNodeAssignment and are reported as near misses."""
    s = _split_scenario(label="c4-near-misses", import_kind="namespace", with_assignment=False)
    s.builder.allocation("untypedSwToEcu", s.sw_pkg, s.sw_app, s.ecu, typed_by=None)
    s.builder.dependency("depSwToEcu", s.sw_pkg, s.sw_app, s.ecu)

    ev = _evaluate(s)
    result = _gate_results(ev, NODE_SOFTWARE)["actuationECU"]
    assert result.verdict == me.VERDICT_FAIL
    diag = " ".join(result.diagnostics)
    assert "untyped" in diag.lower() or "SoftwareToNodeAssignment" in diag
    assert "dependency" in diag.lower()


def test_case4_invalid_software_to_node_assignment_ends_fail_blocking_gate() -> None:
    """Wrong source type (logical instead of physical) or self-assignment fails softwareToNodeAssignmentValid."""
    s = _split_scenario(label="c4-bad-ends", with_assignment=False)
    s.builder.allocation("logicalToEcu", s.sw_pkg, s.logical_role, s.ecu,
                         typed_by=s.roots[SOFTWARE_TO_NODE_ASSIGNMENT])
    s.builder.allocation("selfAssign", s.ee_pkg, s.ecu, s.ecu,
                         typed_by=s.roots[SOFTWARE_TO_NODE_ASSIGNMENT])
    ev = _evaluate(s)
    assert _phase8(ev)["phase_exit"] == "BLOCKED"
    assert _verdicts(ev, VALID_ASSIGNMENT) == {
        "logicalToEcu": me.VERDICT_FAIL,
        "selfAssign": me.VERDICT_FAIL,
    }


def test_case4_importing_only_ecu_part_definition_does_not_count_as_importing_ecu_usage() -> None:
    """Per KerML, a ``MembershipImport`` of ``SplitActuationECU`` (the classifier) makes the type
    visible, not the ``actuationECU`` ``PartUsage`` instance."""
    s = _split_scenario(label="c4-import-type-only", import_kind="none", with_assignment=False)
    s.builder.membership_import(s.sw_pkg, s.ecu_def)
    view = _view(s.builder, s.lib_bindings)
    assert compute_node_imports(view, s.ecu["@id"]) == []
    ev = _evaluate(s)
    diag = " ".join(_gate_results(ev, NODE_SOFTWARE)["actuationECU"].diagnostics)
    assert "neither imported" in diag


def test_case4_private_ecu_member_hidden_from_normal_import_visible_to_import_all() -> None:
    """Per KerML ``Membership.visibility`` / ``Import.isImportAll``: a private compute-node usage
    is not exposed by a normal import, and becomes visible only when ``isImportAll`` is true."""
    s = _split_scenario(label="c4-private-member", import_kind="none", with_assignment=False)
    priv_def = s.builder.definition("PartDefinition", "PrivateZoneECU", s.ee_pkg, [s.roots[COMPUTE_NODE]])
    priv_ecu = s.builder.usage("PartUsage", "privateZoneECU", s.ee_system_def, [priv_def],
                               membership="FeatureMembership", membership_visibility="private")
    s.builder.namespace_import(s.sw_pkg, s.ee_pkg)
    assert compute_node_imports(_view(s.builder, s.lib_bindings), priv_ecu["@id"]) == []

    all_pkg = s.builder.package("DE4SDV_AllPhysicalSoftwareRealization")
    s.builder.namespace_import(all_pkg, s.ee_pkg, import_all=True)
    found = compute_node_imports(_view(s.builder, s.lib_bindings), priv_ecu["@id"])
    assert [pkg for pkg, _imp, _kind in found] == [all_pkg["@id"]]


def test_case4_public_import_reexports_transitively_while_private_import_does_not() -> None:
    """Per KerML ``Import.visibility``: a ``public import`` re-exports visible memberships
    transitively (including cycle safety), while a default ``private import`` does not unless the
    downstream import sets ``isImportAll``."""
    s = _split_scenario(label="c4-transitive-import", import_kind="none", with_assignment=False)
    priv_bridge = s.builder.package("DE4SDV_PrivateBridge")
    pub_bridge = s.builder.package("DE4SDV_PublicBridge")
    sw_from_priv = s.builder.package("DE4SDV_FromPrivPhysicalSoftwareRealization")
    sw_from_priv_all = s.builder.package("DE4SDV_FromPrivAllPhysicalSoftwareRealization")

    # Private bridge imports EE privately (does not re-export to normal imports)
    s.builder.namespace_import(priv_bridge, s.ee_pkg)
    s.builder.namespace_import(sw_from_priv, priv_bridge)
    s.builder.namespace_import(sw_from_priv_all, priv_bridge, import_all=True)

    # Public bridge re-exports EE publicly; include a public cycle to verify termination
    s.builder.namespace_import(pub_bridge, s.ee_pkg, visibility="public")
    s.builder.namespace_import(s.sw_pkg, pub_bridge)
    s.builder.namespace_import(pub_bridge, s.sw_pkg, visibility="public")

    importer_pkgs = {pkg for pkg, _imp, _kind in compute_node_imports(_view(s.builder, s.lib_bindings), s.ecu["@id"])}
    assert priv_bridge["@id"] in importer_pkgs
    assert pub_bridge["@id"] in importer_pkgs
    assert s.sw_pkg["@id"] in importer_pkgs
    assert sw_from_priv_all["@id"] in importer_pkgs
    assert sw_from_priv["@id"] not in importer_pkgs


# ---------------------------------------------------------------------------
# Case 5: Pre-rule Phase 8 packages are not reported
# ---------------------------------------------------------------------------


def test_case5_pre_rule_phase8_packages_are_not_reported() -> None:
    """A pre-rule Phase 8 package holding an ECU-named part NOT typed by VehicleComputeNode has
    zero computeNodes and zero nodeAssignments -> all four checks are not applicable, 0 blocking
    gaps, 0 advisory notes."""
    b = ModelBuilder(label="c5-legacy", kernel_packages=True)
    scenario = increment_scenario(b, applicable_phases=(P0, P8), name="Legacy")
    anchors = _bind_anchors(b)
    exec_pkg = b.package("DE4SDV_ExecutionEnvironments", source=EXECUTION_ENVIRONMENTS_FILE)
    vcn = b.definition("PartDefinition", "ComputeNode", exec_pkg)
    lib_bindings = {COMPUTE_NODE: vcn["@id"]}
    b.kernel_definition(SOFTWARE_TO_NODE_ASSIGNMENT)

    logical_pkg = b.package("DE4SDV_LegacyLogicalArchitecture")
    legacy_sw = b.package("DE4SDV_LegacyPhysicalSoftwareRealization")
    legacy_sim = b.package("DE4SDV_LegacySimulationDeployment")
    b.remove(b.feature_of(scenario.charter, "expectedArtifacts"))
    b.attribute(scenario.charter, "expectedArtifacts", [
        "DE4SDV_LegacyFraming", "DE4SDV_LegacyLogicalArchitecture",
        "DE4SDV_LegacyPhysicalSoftwareRealization", "DE4SDV_LegacySimulationDeployment",
    ])

    logical_root = b.definition("PartDefinition", "LegacyLogicalRoot", logical_pkg)
    _annotate(b, logical_root, anchors["logical"])
    logical = b.usage("PartUsage", "brakeControl", logical_root, membership="FeatureMembership")
    sw_root = b.definition("PartDefinition", "LegacySoftwareRoot", legacy_sw)
    _annotate(b, sw_root, anchors["sw"])
    phys = b.usage("PartUsage", "aebNode", sw_root, membership="FeatureMembership")
    # Pre-rule ECU-like parts (not typed by VehicleComputeNode)
    brake_ecu_def = b.definition("PartDefinition", "RequiredBrakeECUAndActuatorBoundary", legacy_sw)
    b.usage("PartUsage", "brakeECU", legacy_sw, [brake_ecu_def])
    sim_ecu_def = b.definition("PartDefinition", "SimulatedCentralComputer", legacy_sim)
    b.usage("PartUsage", "centralComputer", legacy_sim, [sim_ecu_def])
    b.allocation("legacyAlloc", legacy_sw, logical, phys)

    _attach_phase8_workflow(b, scenario.charter)
    ev = evaluate_increment(_view(b, lib_bindings), scenario.increment_id, revision=EXPORT_REVISION)
    assert ev.gaps()["blocking"] == []
    assert ev.gaps()["advisory"] == []
    assert _phase8(ev)["phase_exit"] == "READY"
    for gate in (IN_EE, ONCE, VALID_ASSIGNMENT, NODE_SOFTWARE):
        unit = next(u for u in ev.canonical.units if u.unit_id == gate)
        assert unit.verdict == me.VERDICT_NOT_APPLICABLE, gate


# ---------------------------------------------------------------------------
# Fail-closed bindings, remedies, and model-contract invariants
# ---------------------------------------------------------------------------


def test_missing_library_binding_fails_closed_as_method_side() -> None:
    s = _split_scenario(label="missing-binding", with_assignment=True)
    ev = evaluate_increment(_view(s.builder, {}), s.scenario.increment_id, revision=EXPORT_REVISION)
    blockers = ev.next_obligation()["method_side_blockers"]
    assert any(COMPUTE_NODE in str(item) for item in blockers), blockers


def test_remedies_for_all_four_new_checks_are_authorable_sysml() -> None:
    s = _split_scenario(label="remedies-check", with_assignment=False)
    rogue_def = s.builder.definition("PartDefinition", "RogueECU", s.sw_pkg, [s.roots[COMPUTE_NODE]])
    rogue = s.builder.usage("PartUsage", "rogueECU", s.sw_system_def, [rogue_def], membership="FeatureMembership")
    s.builder.usage("PartUsage", "actuationECUDup", s.ee_pkg, [s.ecu_def])
    s.builder.allocation("badAssign", s.sw_pkg, s.logical_role, rogue,
                         typed_by=s.roots[SOFTWARE_TO_NODE_ASSIGNMENT])
    ev = _evaluate(s)
    names = QualifiedNameIndex(s.builder.elements)
    checked: set[str] = set()
    for answer in (ev.phase_contract(), ev.gaps()):
        for record in _remedied(answer):
            gate = record.get("gate") or record.get("obligation_id")
            if gate in {IN_EE, ONCE, VALID_ASSIGNMENT, NODE_SOFTWARE}:
                checked.add(gate)
                assert _problems(record, names, "DE4SDV_SplitFraming") == [], (gate, record)
    assert checked == {IN_EE, ONCE, VALID_ASSIGNMENT, NODE_SOFTWARE}


def test_kernel_contract_admits_anchors_and_assignment_without_marker_supertypes() -> None:
    contract = model_contract()
    for retired_marker in ("AllocatableFunction", "LogicalAllocationElement",
                           "PhysicalAllocationElement", "ComputeNodeAllocationElement"):
        assert retired_marker not in contract.classes
    assert contract.classes[SOFTWARE_TO_NODE_ASSIGNMENT]["kernel"] == {
        "file": "textual-notation-of-model/packages/methods/de4sdv/de4sdv_trace_vocabulary.sysml",
        "declaration": f"allocation def {SOFTWARE_TO_NODE_ASSIGNMENT}",
    }
    for anchor in (ARCHITECTURE_LAYER_ANCHOR, LOGICAL_ARCHITECTURE_ANCHOR, PHYSICAL_REALIZATION_ANCHOR,
                   PHYSICAL_EE_REALIZATION_ANCHOR, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR):
        assert contract.classes[anchor]["kernel"] == {
            "file": "textual-notation-of-model/packages/methods/de4sdv/de4sdv_trace_vocabulary.sysml",
            "declaration": f"metadata def {anchor}",
        }
    trace = json.loads((REPO_ROOT / "de4sdv/semantic/contract-data/trace-vocabulary-contract.json").read_text())
    assert "deployedTo" in trace["contract"]["retired"]
    assert set(trace["contract"]["relations"]) == {"allocatedTo", "hasValidationScenario", "hasRegulatorySource"}
    assert set(trace["contract"]["anchors"]) == {"LogicalElement", "PhysicalElement"}

"""Structural layer discovery, uniform native allocate, domain pins and C1-C5 invariants.

Verifies the structural discovery runtime over synthetic export-shaped payloads:
- C1: 2-level root-only non-semantic metadata anchor hierarchy restricted to PartDefinition/PartUsage
  (never Package), keeping co-located System 2 testbed hosts out of System 1.
- C2: Strict ADR 0021 physicalPartNonOrphan check grounded on DE4SDV_ExecutionEnvironments domain
  bases (VehicleComputeNode, VehicleOperatingSystem, VehicleExecutionRuntime), connections,
  allocations, SoftwareToNodeAssignment, and requirement dependencies — with zero sibling-in-composite
  escape hatch.
- C3: Uniform native SysML v2 AllocationUsage for Phase 7 Function -> LogicalElement across both
  Method Check and SuccessorTraversal (preserving SysIDE MVD::MatrixView compatibility).
- C5: KerML non-inheritance of metadata annotations, global system-action filtering excluding
  workflow/verification/standalone actions, overlapping-layer fail-closed errors, and fail-closed
  detection of unrecognized/reversed untyped allocations in scope.
"""

from __future__ import annotations

from types import SimpleNamespace

from de4sdv.semantic.increment_scope import ModelView, resolve_increment
from de4sdv.semantic.method_checks import NAMED_CHECKS
from de4sdv.semantic.relation_checks import (
    ARCHITECTURE_LAYER_ANCHOR,
    COMPUTE_NODE,
    EXECUTION_RUNTIME,
    LOGICAL_ARCHITECTURE_ANCHOR,
    OPERATING_SYSTEM,
    PHYSICAL_EE_REALIZATION_ANCHOR,
    PHYSICAL_REALIZATION_ANCHOR,
    PHYSICAL_SOFTWARE_REALIZATION_ANCHOR,
    SOFTWARE_TO_NODE_ASSIGNMENT,
    allocation_hops,
    anchor_roots,
    annotated_with,
    endpoint_in_class,
    has_overlapping_layer_anchors,
    is_logical_element,
    is_physical_ee_element,
    is_physical_element,
    is_physical_sw_element,
    performed_system_functions,
    structural_layer_map,
    structural_layer_parts,
    system_action_usages,
    unrecognized_allocations_in_scope,
    unrecognized_physical_anchor_roots,
)
from increment_model_fixtures import ModelBuilder, increment_scenario, ref
from test_revision_index import _traversal

P0 = "phase0_incrementFraming"
P6 = "phase6_functionalArchitecture"
P7 = "phase7_logicalArchitecture"
P8 = "phase8_physicalRealization"
EXEC_ENV_SOURCE = "textual-notation-of-model/packages/architecture/execution_environments.sysml"


def _bind_anchor_hierarchy(builder: ModelBuilder) -> dict[str, dict]:
    """Declare the 5 root-only architectural layer anchor metadata definitions with their hierarchy."""
    base = builder.kernel_definition(ARCHITECTURE_LAYER_ANCHOR)
    logical = builder.kernel_definition(LOGICAL_ARCHITECTURE_ANCHOR)
    physical = builder.kernel_definition(PHYSICAL_REALIZATION_ANCHOR)
    phys_ee = builder.kernel_definition(PHYSICAL_EE_REALIZATION_ANCHOR)
    phys_sw = builder.kernel_definition(PHYSICAL_SOFTWARE_REALIZATION_ANCHOR)
    builder.specializes(logical, base)
    builder.specializes(physical, base)
    builder.specializes(phys_ee, physical)
    builder.specializes(phys_sw, physical)
    return {
        "base": base,
        "logical": logical,
        "physical": physical,
        "ee": phys_ee,
        "sw": phys_sw,
    }


def _annotate(builder: ModelBuilder, target: dict, metadata_def: dict) -> dict:
    """Attach a direct MetadataUsage typed by ``metadata_def`` to ``target`` via Annotation."""
    md = builder.usage("MetadataUsage", None, target, [metadata_def])
    builder.relationship("Annotation", md, annotatedElement=ref(target), annotatingElement=ref(md))
    return md


def _perform(builder: ModelBuilder, owner: dict, target_action: dict) -> dict:
    """Attach a PerformActionUsage owned by ``owner`` referencing ``target_action``."""
    perf = builder.usage("PerformActionUsage", None, owner, membership="FeatureMembership")
    builder.reference_subsetting(perf, target_action)
    return perf


def _allocate(builder: ModelBuilder, owner: dict, source: dict, target: dict, *,
              name: str | None = None, typed_by: tuple[dict, ...] = ()) -> dict:
    """Create a binary AllocationUsage with EndFeatureMembership -> Feature -> ReferenceSubsetting."""
    alloc = builder.usage("AllocationUsage", name, owner, typed_by)
    for idx, end_target in enumerate((source, target)):
        end = builder.new("Feature", name=f"end{idx}", source=builder.sources[owner["@id"]], isEnd=True)
        builder.own(alloc, end, kind="EndFeatureMembership")
        builder.reference_subsetting(end, end_target)
    return alloc


def _connect(builder: ModelBuilder, owner: dict, left: dict, right: dict, *, name: str = "link") -> dict:
    """Create a binary ConnectionUsage linking ``left`` and ``right``."""
    conn = builder.usage("ConnectionUsage", name, owner)
    for idx, end_target in enumerate((left, right)):
        end = builder.new("Feature", name=f"end{idx}", source=builder.sources[owner["@id"]], isEnd=True)
        builder.own(conn, end, kind="EndFeatureMembership")
        builder.reference_subsetting(end, end_target)
    return conn


def _exec_env_pins(builder: ModelBuilder) -> tuple[dict[str, dict], dict[str, str]]:
    """Build synthetic DE4SDV_ExecutionEnvironments domain bases and return library_bindings."""
    pkg = builder.package("DE4SDV_ExecutionEnvironments", source=EXEC_ENV_SOURCE)
    node = builder.definition("PartDefinition", "ComputeNode", pkg)
    os_def = builder.definition("PartDefinition", "OperatingSystem", pkg)
    rt_def = builder.definition("PartDefinition", "ExecutionRuntime", pkg)
    bindings = {
        COMPUTE_NODE: node["@id"],
        OPERATING_SYSTEM: os_def["@id"],
        EXECUTION_RUNTIME: rt_def["@id"],
    }
    return {"node": node, "os": os_def, "runtime": rt_def}, bindings


def _setup_structural_slice(label: str = "structural"):
    """End-to-end synthetic increment using ZERO empty allocation-marker supertypes."""
    builder = ModelBuilder(label=label, kernel_packages=True)
    scenario = increment_scenario(builder, applicable_phases=(P0, P6, P7, P8))
    anchors = _bind_anchor_hierarchy(builder)
    exec_defs, lib_bindings = _exec_env_pins(builder)
    # Only Requirement and SoftwareToNodeAssignment need kernel bindings; zero marker supertypes!
    builder.kernel_definition("Requirement")
    sw_assign_def = builder.kernel_definition(SOFTWARE_TO_NODE_ASSIGNMENT)

    # Packages (intentionally using non-suffix names to prove anchors replace suffix heuristics!)
    pkg_func = builder.package("DemoFunctional")
    pkg_log = builder.package("DemoLogical")
    pkg_ee = builder.package("DemoHardwareTopology")
    pkg_sw = builder.package("DemoSoftwareStack")
    builder.remove(builder.feature_of(scenario.charter, "expectedArtifacts"))
    builder.attribute(
        scenario.charter,
        "expectedArtifacts",
        [p["declaredName"] for p in (scenario.framing, pkg_func, pkg_log, pkg_ee, pkg_sw)],
    )

    # System of interest on charter
    soi_def = builder.definition("PartDefinition", "VehicleNetworkSystem", scenario.framing)
    soi_usage = builder.usage("PartUsage", "vehicleNetworkSystem", scenario.framing, [soi_def])
    builder.attribute(scenario.charter, "systemOfInterest", soi_usage, kind="PartUsage")

    # Phase 5 requirement
    req = builder.usage("RequirementUsage", "reqCarryCommand", scenario.framing,
                        [builder.kernel_definition("Requirement")])

    # Phase 6 plain actions (ZERO AllocatableFunction!) performed by SOI + 1 external context action
    flow_def = builder.definition("ActionDefinition", "NetworkFunctionalFlow", pkg_func)
    act_take = builder.usage("ActionUsage", "takeCommand", flow_def, membership="FeatureMembership")
    act_carry = builder.usage("ActionUsage", "carryCommand", flow_def, membership="FeatureMembership")
    act_split = builder.usage("ActionUsage", "assessSplit", flow_def, membership="FeatureMembership")
    flow_usage = builder.usage("ActionUsage", "networkFunctionalFlow", pkg_func, [flow_def])
    boundary_def = builder.definition("PartDefinition", "NetworkFunctionalBoundary", pkg_func, [soi_def])
    _perform(builder, boundary_def, flow_usage)

    # External context actor performing an action (must NOT be picked up as a System 1 function)
    actor_def = builder.definition("PartDefinition", "ExternalCommandSource", pkg_func)
    act_ext = builder.usage("ActionUsage", "giveCommand", pkg_func)
    _perform(builder, actor_def, act_ext)

    # Standalone package action (not owned/performed by any Part -> excluded from system_action_usages)
    act_standalone = builder.usage("ActionUsage", "orphanPackageAction", pkg_func)

    # R -> F untyped allocation
    _allocate(builder, pkg_func, req, act_take, name="allocReqTake")

    # Phase 7 logical root with #LogicalArchitecture, nested composite + ref part, uniform native allocate F->L
    log_root = builder.definition("PartDefinition", "NetworkLogicalSystem", pkg_log, [boundary_def])
    _annotate(builder, log_root, anchors["logical"])
    carrier_def = builder.definition("PartDefinition", "CommandCarrier", pkg_log)
    part_carrier = builder.usage("PartUsage", "commandCarrier", log_root, [carrier_def],
                                 membership="FeatureMembership")
    _allocate(builder, pkg_log, act_take, part_carrier, name="allocTakeCarrier")
    _allocate(builder, pkg_log, act_carry, part_carrier, name="allocCarryCarrier")

    # Nested composite logical element (like VIS instrument) + external ref part
    group_def = builder.definition("PartDefinition", "DecisionGroup", pkg_log)
    part_sub_a = builder.usage("PartUsage", "subA", group_def, membership="FeatureMembership")
    part_sub_b = builder.usage("PartUsage", "subB", group_def, membership="FeatureMembership")
    part_group = builder.usage("PartUsage", "decisionGroup", log_root, [group_def],
                               membership="FeatureMembership")
    part_ref_ctx = builder.usage("PartUsage", "contextRef", log_root, [actor_def],
                                 membership="FeatureMembership", isReference=True, isComposite=False)
    # 1:N preliminary allocate split
    _allocate(builder, pkg_log, act_split, part_sub_a, name="allocSplitA")
    _allocate(builder, pkg_log, act_split, part_sub_b, name="allocSplitB")

    # Phase 8 E/E topology (package name does NOT end in PhysicalEERealization!)
    ee_root = builder.definition("PartDefinition", "NetworkHardwareRoot", pkg_ee)
    _annotate(builder, ee_root, anchors["ee"])
    ecu_central_def = builder.definition("PartDefinition", "CentralComputer", pkg_ee, [exec_defs["node"]])
    ecu_idle_def = builder.definition("PartDefinition", "IdleZoneECU", pkg_ee, [exec_defs["node"]])
    bus_def = builder.definition("PartDefinition", "EthernetBackbone", pkg_ee)
    ecu_port = builder.usage("PortUsage", "ethOut", ecu_central_def, membership="FeatureMembership")
    bus_port = builder.usage("PortUsage", "ethIn", bus_def, membership="FeatureMembership")
    part_ecu_central = builder.usage("PartUsage", "centralComputer", ee_root, [ecu_central_def],
                                     membership="FeatureMembership")
    part_ecu_idle = builder.usage("PartUsage", "idleZoneECU", ee_root, [ecu_idle_def],
                                  membership="FeatureMembership")
    part_bus = builder.usage("PartUsage", "ethernetBackbone", ee_root, [bus_def],
                             membership="FeatureMembership")
    _connect(builder, ee_root, ecu_port, bus_port, name="ecuToBackbone")

    # Phase 8 SW realization (co-located in same package as System 2 bench host!)
    sw_root = builder.definition("PartDefinition", "NetworkSoftwareRoot", pkg_sw)
    _annotate(builder, sw_root, anchors["sw"])
    stack_def = builder.definition("PartDefinition", "CentralSoftwareStack", pkg_sw)
    svc_def = builder.definition("PartDefinition", "GatewayService", pkg_sw)
    rt_def = builder.definition("PartDefinition", "EmbeddedRuntimeLayer", pkg_sw, [exec_defs["runtime"]])
    dead_def = builder.definition("PartDefinition", "ForgottenDeadService", pkg_sw)
    part_svc = builder.usage("PartUsage", "gatewayService", stack_def, [svc_def],
                             membership="FeatureMembership")
    part_rt = builder.usage("PartUsage", "embeddedRuntime", stack_def, [rt_def],
                            membership="FeatureMembership")
    part_dead = builder.usage("PartUsage", "forgottenDeadService", stack_def, [dead_def],
                              membership="FeatureMembership")
    part_stack = builder.usage("PartUsage", "centralStack", sw_root, [stack_def],
                               membership="FeatureMembership")

    # System 2 bench host sitting in pkg_sw OUTSIDE sw_root
    bench_def = builder.definition("PartDefinition", "CARLASimulationServer", pkg_sw)
    part_bench_node = builder.usage("PartUsage", "benchSimProcess", bench_def, membership="FeatureMembership")

    # L -> P untyped allocation + SoftwareToNodeAssignment
    _allocate(builder, pkg_sw, part_carrier, part_svc, name="allocCarrierToGateway")
    assign_gw = _allocate(builder, pkg_sw, part_svc, part_ecu_central, name="assignGatewayToCentral",
                          typed_by=(sw_assign_def,))

    view = ModelView(builder.elements, _traversal(builder), sources=builder.sources,
                     library_bindings=lib_bindings)
    scope = resolve_increment(view, scenario.increment_id)
    return SimpleNamespace(
        builder=builder, view=view, scope=scope, anchors=anchors, exec_defs=exec_defs,
        lib_bindings=lib_bindings, sw_assign_def=sw_assign_def,
        pkg_func=pkg_func, pkg_log=pkg_log, pkg_ee=pkg_ee, pkg_sw=pkg_sw,
        req=req, act_take=act_take, act_carry=act_carry, act_split=act_split,
        act_ext=act_ext, act_standalone=act_standalone,
        log_root=log_root, part_carrier=part_carrier, part_group=part_group,
        part_sub_a=part_sub_a, part_sub_b=part_sub_b, part_ref_ctx=part_ref_ctx,
        ee_root=ee_root, part_ecu_central=part_ecu_central, part_ecu_idle=part_ecu_idle, part_bus=part_bus,
        sw_root=sw_root, part_stack=part_stack, part_svc=part_svc, part_rt=part_rt,
        part_dead=part_dead, part_bench_node=part_bench_node, assign_gw=assign_gw,
    )


def test_c1_part_only_anchor_hierarchy_and_system2_isolation() -> None:
    s = _setup_structural_slice("c1")
    v = s.view
    # Parent anchor PhysicalRealization matches both EE and SW roots.
    assert set(anchor_roots(v, PHYSICAL_REALIZATION_ANCHOR)) == {s.ee_root["@id"], s.sw_root["@id"]}
    assert annotated_with(v, s.ee_root["@id"], PHYSICAL_REALIZATION_ANCHOR)
    assert annotated_with(v, s.sw_root["@id"], PHYSICAL_REALIZATION_ANCHOR)
    assert annotated_with(v, s.log_root["@id"], ARCHITECTURE_LAYER_ANCHOR)

    # Layer membership works on plain parts without marker supertypes.
    assert is_logical_element(v, s.part_carrier["@id"])
    assert is_logical_element(v, s.part_sub_a["@id"])
    assert not is_logical_element(v, s.part_ref_ctx["@id"])  # ref part excluded
    assert not is_logical_element(v, s.log_root["@id"])      # root itself excluded

    assert is_physical_ee_element(v, s.part_ecu_central["@id"])
    assert is_physical_ee_element(v, s.part_bus["@id"])
    assert is_physical_sw_element(v, s.part_svc["@id"])
    assert is_physical_element(v, s.part_ecu_central["@id"])
    assert is_physical_element(v, s.part_svc["@id"])

    # System 2 bench host in the same package stays completely outside System 1!
    assert not is_physical_element(v, s.part_bench_node["@id"])

    # Even if someone illegally annotates a Package, anchor_roots strictly ignores Packages (C1).
    _annotate(s.builder, s.pkg_sw, s.anchors["sw"])
    v2 = ModelView(s.builder.elements, _traversal(s.builder), sources=s.builder.sources,
                   library_bindings=s.lib_bindings)
    assert s.pkg_sw["@id"] not in anchor_roots(v2, PHYSICAL_SOFTWARE_REALIZATION_ANCHOR)
    assert not is_physical_element(v2, s.part_bench_node["@id"])


def test_c5_kerml_annotations_do_not_inherit_across_specialization() -> None:
    s = _setup_structural_slice("non_inherit")
    sub_root = s.builder.definition("PartDefinition", "DerivedUnanchoredSystem", s.pkg_log, [s.log_root])
    extra = s.builder.usage("PartUsage", "extraPart", sub_root, membership="FeatureMembership")
    v = ModelView(s.builder.elements, _traversal(s.builder), sources=s.builder.sources,
                  library_bindings=s.lib_bindings)
    assert annotated_with(v, s.log_root["@id"], LOGICAL_ARCHITECTURE_ANCHOR)
    assert not annotated_with(v, sub_root["@id"], LOGICAL_ARCHITECTURE_ANCHOR)
    assert not is_logical_element(v, extra["@id"])


def test_phase6_performed_system_functions_and_global_system_actions() -> None:
    s = _setup_structural_slice("p6")
    funcs = performed_system_functions(s.view, s.scope)
    assert set(funcs) == {s.act_take["@id"], s.act_carry["@id"], s.act_split["@id"]}
    assert s.act_ext["@id"] not in funcs
    assert s.act_standalone["@id"] not in funcs

    # Global system_action_usages excludes standalone package actions and verification/workflow actions.
    sys_actions = system_action_usages(s.view)
    assert s.act_take["@id"] in sys_actions
    assert s.act_standalone["@id"] not in sys_actions

    # R -> F untyped allocation grounds without AllocatableFunction.
    hops, problems = allocation_hops(s.view, "allocatedTo", s.req["@id"])
    assert not problems
    assert [target for target, _w in hops] == [s.act_take["@id"]]


def test_c3_native_allocate_f_to_l_and_nested_logical_leaves() -> None:
    s = _setup_structural_slice("c3")
    # Leaf-level logical discovery finds commandCarrier, subA, subB (skips composite decisionGroup and ref part).
    leaves = structural_layer_parts(s.view, LOGICAL_ARCHITECTURE_ANCHOR, leaves_only=True)
    assert set(leaves) == {s.part_carrier["@id"], s.part_sub_a["@id"], s.part_sub_b["@id"]}
    assert s.part_group["@id"] not in leaves
    assert s.part_ref_ctx["@id"] not in leaves

    # Native allocate F -> L works forward and incoming through allocation_hops and receivesAllocation.
    fwd_hops, fwd_problems = allocation_hops(s.view, "allocatedTo", s.act_carry["@id"])
    assert not fwd_problems
    assert [t for t, _w in fwd_hops] == [s.part_carrier["@id"]]

    in_outcome = NAMED_CHECKS["receivesAllocation"](s.view, s.scope, s.part_carrier["@id"])
    assert in_outcome.status == "satisfied"
    assert set(in_outcome.targets) == {s.act_take["@id"], s.act_carry["@id"]}

    # 1:N preliminary allocate split resolves cleanly through the same native AllocationUsage mechanism.
    split_hops, split_problems = allocation_hops(s.view, "allocatedTo", s.act_split["@id"])
    assert not split_problems
    assert set(t for t, _w in split_hops) == {s.part_sub_a["@id"], s.part_sub_b["@id"]}

    # Semantic traversal exposes native allocate hops as allocatedTo without marker bases.
    trav_hops = s.view.traversal.traverse("allocatedTo", s.act_carry, s.builder.elements)
    assert len(trav_hops) == 1
    assert trav_hops[0].strategy == "allocation"
    assert trav_hops[0].target["@id"] == s.part_carrier["@id"]


def test_c2_strict_physical_part_non_orphan_rejects_sibling_dead_service() -> None:
    s = _setup_structural_slice("c2")
    check = NAMED_CHECKS["physicalPartNonOrphan"]

    # Qualifying System 1 parts all pass:
    assert check(s.view, s.scope, s.part_svc["@id"]).status == "satisfied"          # logically allocated
    assert check(s.view, s.scope, s.part_ecu_central["@id"]).status == "satisfied"  # VehicleComputeNode
    assert check(s.view, s.scope, s.part_ecu_idle["@id"]).status == "satisfied"     # idle VehicleComputeNode
    assert check(s.view, s.scope, s.part_bus["@id"]).status == "satisfied"          # connected passive bus
    assert check(s.view, s.scope, s.part_rt["@id"]).status == "satisfied"           # VehicleExecutionRuntime
    assert check(s.view, s.scope, s.part_stack["@id"]).status == "satisfied"        # composes allocated service

    # C2 proof: forgottenDeadService sits inside CentralSoftwareStack beside allocated gatewayService,
    # yet MUST FAIL because there is NO sibling-in-composite escape hatch!
    dead_result = check(s.view, s.scope, s.part_dead["@id"])
    assert dead_result.status == "violated"


def test_phase8_anchor_based_compute_node_and_software_assignment_without_suffixes() -> None:
    s = _setup_structural_slice("p8_anchors")
    # Package name is DemoHardwareTopology (NO *PhysicalEERealization suffix!), yet passes via anchor!
    assert NAMED_CHECKS["computeNodeDeclaredInEERealization"](
        s.view, s.scope, s.part_ecu_central["@id"]
    ).status == "satisfied"
    assert NAMED_CHECKS["softwareToNodeAssignmentValid"](
        s.view, s.scope, s.assign_gw["@id"]
    ).status == "satisfied"
    assert NAMED_CHECKS["computeNodeSoftwareAssignment"](
        s.view, s.scope, s.part_ecu_central["@id"]
    ).status == "satisfied"

    # A compute node placed inside #PhysicalSoftwareRealization fails blocking placement check.
    bad_ecu_def = s.builder.definition("PartDefinition", "MisplacedECU", s.pkg_sw, [s.exec_defs["node"]])
    bad_ecu = s.builder.usage("PartUsage", "misplacedECU", s.sw_root, [bad_ecu_def],
                              membership="FeatureMembership")
    v = ModelView(s.builder.elements, _traversal(s.builder), sources=s.builder.sources,
                  library_bindings=s.lib_bindings)
    scope = resolve_increment(v, s.scope.increment_id)
    assert NAMED_CHECKS["computeNodeDeclaredInEERealization"](v, scope, bad_ecu["@id"]).status == "violated"


def test_c5_fail_closed_overlapping_anchors_and_reversed_untyped_allocations() -> None:
    s = _setup_structural_slice("c5_fail_closed")
    # Clean slice has 0 unrecognized untyped allocations (typed SoftwareToNodeAssignment ignored).
    assert unrecognized_allocations_in_scope(s.view, s.scope) == []

    # Reversed untyped allocation (Physical -> Logical), slice-typed reversed allocation, and R -> standalone action are caught!
    bad_rev = _allocate(s.builder, s.pkg_sw, s.part_svc, s.part_carrier, name="badReversed")
    slice_alloc_def = s.builder.definition("AllocationDefinition", "SliceLocalMapping", s.pkg_sw)
    bad_slice_typed = _allocate(s.builder, s.pkg_sw, s.part_svc, s.part_carrier, name="badSliceTyped",
                                typed_by=(slice_alloc_def,))
    good_slice_typed = _allocate(s.builder, s.pkg_sw, s.part_carrier, s.part_svc, name="goodSliceTyped",
                                 typed_by=(slice_alloc_def,))
    bad_act = _allocate(s.builder, s.pkg_func, s.req, s.act_standalone, name="badStandaloneReqAlloc")

    # Overlapping layer anchor: a root annotated with both #LogicalArchitecture and #PhysicalSW
    dual_root = s.builder.definition("PartDefinition", "DualAnchoredRoot", s.pkg_sw)
    _annotate(s.builder, dual_root, s.anchors["logical"])
    _annotate(s.builder, dual_root, s.anchors["sw"])
    shared_child = s.builder.usage("PartUsage", "overlapLeaf", dual_root, membership="FeatureMembership")
    bad_overlap = _allocate(s.builder, s.pkg_sw, s.part_carrier, shared_child, name="badOverlapAlloc")

    v = ModelView(s.builder.elements, _traversal(s.builder), sources=s.builder.sources,
                  library_bindings=s.lib_bindings)
    scope = resolve_increment(v, s.scope.increment_id)
    assert has_overlapping_layer_anchors(v, shared_child["@id"])
    assert endpoint_in_class(v, s.part_carrier["@id"], "LogicalElement")

    unrecognized = dict(unrecognized_allocations_in_scope(v, scope))
    assert bad_rev["@id"] in unrecognized
    assert bad_slice_typed["@id"] in unrecognized
    assert good_slice_typed["@id"] not in unrecognized
    assert bad_act["@id"] in unrecognized
    assert bad_overlap["@id"] in unrecognized

    # allocation_hops also reports overlapping layer anchor as a model-witness problem!
    _hops, problems = allocation_hops(v, "allocatedTo", s.part_carrier["@id"])
    assert any("LogicalArchitecture" in p and "PhysicalRealization" in p for p in problems)


def test_cross_package_shared_part_definition_does_not_leak_layer_tags() -> None:
    """Composing a cross-package shared library PartDefinition inside both #LogicalArchitecture
    and #PhysicalSoftwareRealization keeps each usage in its own layer and never stamps global
    layer tags onto the library definition's owned PartUsage."""
    s = _setup_structural_slice("shared_lib_guard")
    pkg_shared = s.builder.package("DE4SDV_SharedLibraryFixture")
    shared_def = s.builder.definition("PartDefinition", "SharedClockModule", pkg_shared)
    shared_inner = s.builder.usage("PartUsage", "oscillator", shared_def, membership="FeatureMembership")

    in_logical = s.builder.usage("PartUsage", "logicalClock", s.log_root, [shared_def],
                                 membership="FeatureMembership")
    in_physical = s.builder.usage("PartUsage", "physicalClock", s.sw_root, [shared_def],
                                  membership="FeatureMembership")
    _allocate(s.builder, s.pkg_sw, in_logical, in_physical, name="clockLogToPhys")

    v = ModelView(s.builder.elements, _traversal(s.builder), sources=s.builder.sources,
                  library_bindings=s.lib_bindings)
    lmap = structural_layer_map(v)
    assert shared_inner["@id"] not in lmap
    assert not has_overlapping_layer_anchors(v, shared_inner["@id"])
    assert is_logical_element(v, in_logical["@id"]) and not is_physical_element(v, in_logical["@id"])
    assert is_physical_sw_element(v, in_physical["@id"]) and not is_logical_element(v, in_physical["@id"])
    assert in_logical["@id"] in structural_layer_parts(v, LOGICAL_ARCHITECTURE_ANCHOR, leaves_only=True)

    hops, problems = allocation_hops(v, "allocatedTo", in_logical["@id"])
    assert not problems
    assert any(target == in_physical["@id"] for target, _w in hops)


def test_anchored_leaf_part_usage_maps_to_itself_for_logical_and_physical_layers() -> None:
    """Package-level leaf #LogicalArchitecture part (e.g. hmiFrameRelay) and leaf ref
    #PhysicalSoftwareRealization part (e.g. adapter) with 0 composite children resolve to
    themselves, while container anchored roots resolve only to their composite descendants."""
    s = _setup_structural_slice("leaf_anchor")
    leaf_log = s.builder.usage("PartUsage", "hmiFrameRelay", s.pkg_log)
    _annotate(s.builder, leaf_log, s.anchors["logical"])
    _allocate(s.builder, s.pkg_log, s.act_take, leaf_log, name="takeToRelay")

    leaf_sw = s.builder.usage("PartUsage", "adapterRef", s.sw_root, membership="FeatureMembership",
                              isReference=True, isComposite=False)
    _annotate(s.builder, leaf_sw, s.anchors["sw"])
    _allocate(s.builder, s.pkg_sw, leaf_log, leaf_sw, name="relayToAdapter")

    v = ModelView(s.builder.elements, _traversal(s.builder), sources=s.builder.sources,
                  library_bindings=s.lib_bindings)
    assert is_logical_element(v, leaf_log["@id"])
    assert is_physical_sw_element(v, leaf_sw["@id"])
    assert is_physical_element(v, leaf_sw["@id"])
    assert leaf_log["@id"] in structural_layer_parts(v, LOGICAL_ARCHITECTURE_ANCHOR, leaves_only=True)
    assert leaf_sw["@id"] in structural_layer_parts(v, PHYSICAL_REALIZATION_ANCHOR)

    # F -> L native allocation reaches anchored leaf logical PartUsage
    fl_hops, fl_problems = allocation_hops(v, "allocatedTo", s.act_take["@id"])
    assert not fl_problems
    assert any(target == leaf_log["@id"] for target, _w in fl_hops)

    # L -> P allocation reaches anchored leaf physical ref PartUsage
    alloc_hops, problems = allocation_hops(v, "allocatedTo", leaf_log["@id"])
    assert not problems
    assert any(target == leaf_sw["@id"] for target, _w in alloc_hops)


def test_r3_slice_declared_physical_realization_specialization_fails_closed() -> None:
    """R3: a slice-declared specialization of abstract PhysicalRealization outside
    PhysicalEERealization and PhysicalSoftwareRealization is reported, never silently dropped."""
    s = _setup_structural_slice("r3_custom_phys")
    custom_anchor = s.builder.definition("MetadataDefinition", "CustomPhysicalRealization", s.pkg_sw,
                                         [s.anchors["physical"]])
    custom_root = s.builder.definition("PartDefinition", "CustomHardwareRoot", s.pkg_sw)
    _annotate(s.builder, custom_root, custom_anchor)
    custom_part = s.builder.usage("PartUsage", "customBoard", custom_root, membership="FeatureMembership")
    alloc_to_custom = _allocate(s.builder, s.pkg_sw, s.part_carrier, custom_part, name="allocToCustomBoard")

    v = ModelView(s.builder.elements, _traversal(s.builder), sources=s.builder.sources,
                  library_bindings=s.lib_bindings)
    scope = resolve_increment(v, s.scope.increment_id)

    assert not is_physical_element(v, custom_part["@id"])
    assert custom_part["@id"] not in structural_layer_parts(v, PHYSICAL_REALIZATION_ANCHOR)

    bad_roots = dict(unrecognized_physical_anchor_roots(v))
    assert custom_root["@id"] in bad_roots
    assert "CustomPhysicalRealization" in bad_roots[custom_root["@id"]]

    _hops, problems = allocation_hops(v, "allocatedTo", s.part_carrier["@id"])
    assert any("CustomPhysicalRealization" in p for p in problems)

    unrecognized = dict(unrecognized_allocations_in_scope(v, scope))
    assert alloc_to_custom["@id"] in unrecognized
    assert "CustomPhysicalRealization" in unrecognized[alloc_to_custom["@id"]]

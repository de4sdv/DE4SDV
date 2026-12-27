# Drive an increment with the method tools

The DE4SDV method lives in the model. The steps of the increment workflow and
the method checks about their artifacts state what each phase of an increment
must contain. Six read-only method tools evaluate living `shared-assets/`
domains, configured `product-models/`, and legacy transition increments against
those checks. An agent or person runs the loop **next → author → gaps**: the
agent authors model content, and the deterministic evaluation judges it.

## Before you close an increment

Run the [upward architecture review](../../configuration-management/README.md#upward-architecture-review)
even when the domain reports `READY`. In the Method Check report, look for
one function assigned to several parts or one part serving several functions.
The JSON field `architecture_review` lists contextual paths and unresolved
inputs. Compare actual uses in each configuration. Do not treat a shared
name or a split assignment as a conflict.

For example, AEBS separates the braking decision from coordination.
If another function can also request braking, review who can arbitrate
both requests. Keep each local decision unless its authority changes.

Record the result before closure. When the checkout matches the export,
Method Check reads the committed records. It ignores local edits.
The repository check enforces the record format even on a records-only PR.
Neither check decides which part should own the result.

## Method representation

For a historical Phase 0 example that separates a candidate driving
function from its simulator and evidence bench, see
[Closed-loop driving increment](closed-loop-driving-increment.md). For a
framing that judges a candidate application against requirements the product
line already holds, see
[Driver-assistance increment](driver-assistance-increment.md). For a framing
that builds on another increment's configuration and bench, see
[HMI display increment](hmi-display-increment.md).

For a framing that carries a driving command across the vehicle network to an
actuation ECU, see [E/E architecture increment](ee-architecture-increment.md).
For the closed increment that bounded operating conditions and runtime
monitoring over a highway corridor, see
[Operational Design Domain monitoring increment](odd-monitoring-increment.md).

The method of an increment is the workflow its charter declares
([`DE4SDV_IncrementWorkflow`](../../textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml)).
The tools reach it through native relations from validated identity:

- the increment's charter (`IncrementTraceObligations` lineage) -> its
  definition's `workflow` feature -> the workflow definition;
- the workflow's step actions in succession order; and
- each step's `phase`, parameters, and `MethodCheck` metadata about a
  parameter (`check`, `minimum`, `advisory`).

Members, phase, and check values may be inherited from the definitions a step
or check specializes. A redefinition replaces what it redefines, so an
increment can tailor a step. No element is identified by its name. Member names
(`workflow`, `phase`, `check`, `increment`, `applicablePhases`,
`expectedArtifacts`, `systemOfInterest`) select features of elements reached
that way. `expectedArtifacts` names top-level packages by their declared names.

- **Scope.** A check's subjects are the elements that conform to the
  parameter (typed by its type, or of its usage kind when it is untyped).
  For the framing step, subjects come from the increment's own package (the
  package that owns the increment usage and its charter). For later steps,
  subjects come from the packages the charter declares in `expectedArtifacts`,
  with their nested packages. A value that names no single top-level package
  leaves the later steps' subjects unresolved, never narrower. That value also
  fails `incrementDeclaresExpectedArtifacts`. On framing subjects,
  `ownedByIncrementPackage` holds by construction; the population bounds carry
  that rule until a model change removes the redundancy. Content in a package
  the charter does not name is never evaluated;
  `charterExpectedArtifactsCoverContent` reports such a package (advisory).
  A parameter typed by a function, logical, or physical element class (as in
  the architecture steps of phases 6 to 8) also counts:
  - what those packages own at any depth, such as the actions of a
    functional-flow definition or the parts of a logical system's definition;
    and
  - the elements the increment's own allocations name. For a function, an
    allocation adds an action only when the increment's system of interest
    performs or owns it. The system can do so itself, through a composite part
    inside it, or through a definition it specializes. For example, `INC-MW-011`
    declares `perform middlewareIntegrationFunctionalFlow.forwardHealth;` inside
    its boundary so the reused baseline chain stays readable.

  A parameter, an end (`direction` set or `isEnd`), or a reference to another
  feature (such as a `perform` usage) declares no element of its own. Therefore
  it is not counted, and neither is anything it owns.
- **Subject.** Needs and requirements take the increment's system of interest
  as subject, never the increment. The charter declares that system of interest
  in `systemOfInterest` by reference to a usage or by type. A subject matches
  when it is, narrows, or is typed by that system of interest's definition or a
  specialization of it. This match is type-level, so another usage of the
  definition also passes. `subjectIsSystemOfInterest` reports a deviation
  (advisory).
- **Population.** The parameter's multiplicity bounds the number of subjects.
  `[1]` means exactly one, and `[0..*]` lets an empty population mean "does not
  apply". `phase_contract` gives it per check as `population`, for example
  `[1, "*"]` for "the increment package owns at least one assumption". Its
  `cardinality` is a different count: distinct targets each subject must reach
  through the check, such as one owning package per assumption (`[1, 1]`). A
  claim of "at least one" reads on whichever of the two it
  counts.
- **Applicability.** Framing always applies; a later, optional step applies
  when the charter declares its phase.
- **Every check is evaluated.** The step order only ranks `next`; an open check
  never blocks a later one.

Check ids resolve in `de4sdv/semantic/method_checks.py`; an unknown id makes the
method invalid. `de4sdv/semantic/increment_workflow.py` is the only module that
knows this representation.

## The method tools

Under [ADR 0029](../architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md),
`domain_status` and `product_status` evaluate living `shared-assets/` domains
and configured `product-models/`. `next_obligation` and `method_gaps` accept
exactly one target: `domain`, `product`, or a legacy transition `increment`.
`increment_status` requires a legacy transition `increment`, and
`phase_contract` takes an optional `increment`.

A legacy transition identifier is the registered `INC-<SUBJECT>-<SEQ>` short
name on the increment usage. An example in the pre-consolidation snapshot is
`occurrence <'INC-ODD-001'> oddMonitoringIncrement : ODDMonitoringIncrement`
(see [naming conventions](../naming/naming-conventions.md)). `phase` is an
optional `MethodPhase` literal, such as `phase4_needs`, that filters the answer.

| Tool | Answers |
| --- | --- |
| `domain_status(domain?, phase?)` | Continuous readiness, per-phase status, living assumptions, open gaps, and verification coverage for living `shared-assets/` domains. Omit `domain` to list every discovered domain |
| `product_status(product?)` | PLEML configuration validity, governed admission, `FCFGB` binding parity, and System 2 isolation for configured `product-models/`. Omit `product` to list every product model |
| `next_obligation(increment?, phase?, domain?, product?)` | The first actionable blocking check in workflow order for one `domain`, `product`, or legacy `increment`. It includes failing elements, what to author, and the package. `reason` states why it was chosen, or why none is open |
| `method_gaps(increment?, phase?, domain?, product?)` | Every unmet blocking check (with its subjects) and the advisory notes for one `domain`, `product`, or legacy `increment` |
| `increment_status(increment, phase?)` | Per phase for one legacy transition increment: the aggregate verdict and whether the phase exit is `READY` or `BLOCKED`. A declared phase without executable checks is listed as `CONTRACT_UNAVAILABLE` |
| `phase_contract(phase?, increment?)` | Every workflow step with its declared inputs and outputs (`steps`), executable checks (`gates`), and optional applicability for one legacy increment; never a verdict |

Evaluation answers for the same target project one evaluation, so their answers
carry the same `evaluation_key`. Each answer also says what it covers: see
coverage and revision below.

To learn a definition an answer names, pass its qualified name to
`inspect_element`. You can pass a check's `subject_type`, a step parameter's
`type`, or a step's `definition`, for example
`DE4SDV_IncrementWorkflow::IncrementCharter`. `inspect_element` lists the
definition's owned and inherited features with their keywords, types, and
multiplicities. For an enumeration, it lists the values, such as the 12
`MethodPhase` literals (see
[name an element, describe a definition](query-the-public-model-via-mcp.md#name-an-element-describe-a-definition)).
A `subject_type` without `::`, such as `ConcernUsage`, is the SysML metaclass
of an untyped parameter, not a model element (`subject_type_kind` is
`metaclass`). Declare such a subject by its `subject_keyword`, for example
`concern`.

## How the answers are built

- **Identity.** The increment is the occurrence usage in the `EngineeringIncrement`
  lineage whose declared short name is the identifier. Its charter
  declaration states the applicable phases; checks of undeclared optional
  steps are not applicable, which is reported as such, never as passed.
  Without exactly one charter (a new increment, or two charters), the
  increment is evaluated against the one workflow the revision's charters
  declare. In that case, framing says what to author first, and the later steps
  stay unresolved.
- **Blocking and advisory.** A check's `advisory` flag decides (default:
  blocking). Blocking checks hold the phase exit; advisory checks are reported
  as notes.
- **Ranking.** `next_obligation` returns the earliest open blocking check in
  workflow order (step order, then check order).
- **Vacuous phases.** A declared phase whose blocking checks are all not
  applicable has the exit `READY`, such as phase 3 with no feature-model delta.
  `increment_status` marks it `vacuous: true`, with `evaluated`: how many of
  its checks were evaluated (advisory ones only). `next_obligation` lists each
  such phase before `next` in `vacuous_phases`, with a review `prompt`, within
  the `phase` it is asked about. The list is advisory: it never blocks, never
  changes `next`, and needs no model record to clear. The Method Check summary
  names each such phase with its prompt under **Next**, as "Passed with nothing
  to evaluate". This prevents a reader from taking the next gate's phase for
  the first one with work left.
- **What to author.** `what_to_author` (and `what_satisfies` in
  `phase_contract`) is SysML built from the step parameter the check is about.
  It includes the keyword, the type's qualified name with the `private import`
  of that type's package, and the types the check admits. It also gives
  declaration order (such as a subject before stakeholder members). `authoring` gives the same as `declarations`, `imports`,
  `types`, and `notes`. For the applicable-phases check, `authoring` also gives
  `phases`: each `MethodPhase` literal and whether its phase has executable
  checks. A placeholder in angle brackets is a name or text you choose, never a
  type. Only an element that doesn't exist yet is declared, with its members in
  its block (such as the new charter's or the new need's). A line for an
  element that exists stands alone and is never a second declaration of it. For
  an existing element, the instruction either names that element or prefixes
  the line with:
  - `in the existing <qualified name>:` (add the line inside that element), or
  - `replace the subject of <qualified name> with:` (replace that element's
    subject, since SysML allows only one).

  A note says when an existing element is to be retyped. A population remedy
  (`keep …`) declares the element the check counts first and complete; the
  lines after `then:` are what its check needs besides it. In
  `phase_contract`, `parameter_element_id` is the element id of that step
  parameter.
- **Coverage.** Every step of the workflow carries checks; those of
  variability and configuration (phase 9) and of the baseline (phase 11)
  are in
  [rule 16](../../methodologies/sysmod-sysmlv2/increment-workflow.md#method-rules-and-the-increment-workflow-model).
  A charter can name another workflow, whose steps need not all carry
  checks. `phase_contract` lists every step in `steps` with its phase,
  documentation, inputs and outputs (name, kind, type, multiplicity), and
  checks.
  A step without checks has the coverage "no executable checks at this
  revision". In `increment_status`, every declared phase that no executable
  check judges is listed with that coverage and its step's declared outputs.
  When there is no step, `step` is null with no outputs; this also applies when
  the workflow cannot be read. Such a phase is never evaluated (`UNASSESSED`,
  reason `CONTRACT_UNAVAILABLE`), so its exit stays `BLOCKED` by the method,
  not by your model. It is never a gap, `method_gaps` and `next` never list it,
  and nothing you author opens it at this revision (its `exit_note` says so).
  Every evaluation answer carries `coverage`: the phases with executable checks,
  and the declared phases without them. Zero blocking gaps, or `next` none,
  says nothing about the latter, and `next_obligation`'s `reason` names them.
- **Revision.** An answer evaluates the bound revision, named in `revision`,
  and nothing else. The `increment` block's `resolution` says how the
  identifier resolved there:
  - `resolved` — one increment usage carries the identifier;
  - `ambiguous` — several increment usages carry it;
  - `lineage-unavailable` — the `EngineeringIncrement` lineage cannot be
    established; or
  - `not-declared` — no increment usage carries it.

  For `not-declared`, the block adds a `message` naming the revision. That
  message also says a usage without the identifier as its short name, such as a
  legacy increment, is not found either. `next_obligation` gives that message
  as its `reason`. Work on a branch is invisible to the deployed revision: the
  PR Method Check evaluates the head of a pull request. `next` still names the
  framing check that declares a new increment (for example `INC-EXAMPLE-001`).
  `resolution` is not a reason code of the result algebra, so it never appears
  in `reason_codes`.
- **Relations.** A check that names a relation is decided by the relation check
  of that name in `de4sdv/semantic/relation_checks.py`. That covers relations
  of the model-built contract through the production traversal:
  connection-carried relations from their pinned carrier's connections, and
  `allocatedTo` from every native allocation's ends. It also covers the native
  SysML relations `frame`, `stakeholder`, `subject`, and `verify` from their
  memberships. A relation check reads only the model, never method fields.
- **Allocations (phases 6 to 8).** Write a direct assignment as
  `allocation <name> allocate <source> to <target>;`. With or without a
  type, `allocatedTo` requires one valid end pair:
  - requirement to function (leaf composite `ActionUsage` performed or owned by
    the charter's `systemOfInterest`);
  - function to logical element (a leaf composite `PartUsage` beneath a
    `#LogicalArchitecture` root or a responsible subsystem as described below); or
  - logical element to physical element (composite `PartUsage` beneath a
    concrete `#PhysicalEERealization` or `#PhysicalSoftwareRealization` root).

  The last feature in `fixtureFlow.fnA` identifies the end. The path
  identifies the use. Near misses never block and appear with the gap without counting
  as the trace:
  - a plain dependency from the subject to an element of the target class; or
  - a dependency from such an element back to the subject.

  An allocation in scope outside valid end pairs also appears in
  uncovered-element gaps. It blocks phases 6 to 8 on
  `functionalArchitectureAllocationValid`,
  `logicalArchitectureAllocationValid`, and
  `physicalArchitectureAllocationValid` (`architectureAllocationValid`). That
  check fails on overlapping layer anchors, unrecognized `PhysicalRealization`
  anchors, or ends outside valid end pairs. Its remedy tells you to repair or
  remove the named allocation. When an end is an action outside the
  increment's `systemOfInterest`, the remedy names the `perform` statement
  that makes it a function.

  **Who owns the result?** Decide this in phase 7. Check the required result,
  who decides it and who coordinates it. Record the decision on the assignment:

  - Start at the actual logical root. Allocate to the nearest responsible part.
  - For each grouping on the way, add one `ref part` inside the allocation.
    Reference the full path to that grouping. Do not also allocate the same work to it.
  - If the function decomposes, type the assignment with a binary `allocation def`.
    Declare the action end first and the subsystem end second.
    Allocate subactions relative to those ends. Repeat until each leaf has an owner.

  For example, [the vehicle](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_logical_architecture.sysml)
  assigns `vehicleCollisionResponse` to `vehicleLogicalSystem.adas.vehicleTargetAEBS`.
  Its `groupedByAdas` reference stops at `vehicleLogicalSystem.adas`.
  [AEBS](../../textual-notation-of-model/packages/shared-assets/adas-ad/aebs_logical_architecture.sysml)
  defines `AEBSResponsibility` once. Both applications bind the same internal
  assignments. Removing the vehicle application leaves a gap even if the
  standalone application still works. Do not add a function to fill a level.

  **Compare the commands before assigning authority.** Start with the
  [vehicle functions](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_functional_architecture.sysml).
  The two driving configurations select different applications. Compare
  each candidate with common vehicle-target AEBS. Do not assume both run together.

  - For AutoE2E, follow `vehicleClosedLoopDriving` to `adas.closedLoopDriving`.
    Compare its motion command with the AEBS request. Retain the actuation
    gateway as the owner of the stop. [Check both lost commands and producer stalls](closed-loop-driving-increment.md).
    The ordered flow cannot start `applyCommands` while `commandVehicle` stalls.
    Defer independent timeout activation and timing to GAP-VEHICLE-001.
  - For VisionPilot, follow `vehicleDriverAssistance` to `adas.driverAssistance`.
    The candidate includes emergency braking in its single driving command.
    That command does not establish an independent emergency path.
    Retain both `requestWarning` assignments. The assistance warning state
    feeds its command. REQ-DRIVING-042 requires the request at least 1.0 s
    of simulation time before its own emergency braking. REQ-AEBS-002
    requires a warning to the driver, not just a request. Neither replaces
    the other. Defer coincident presentation to GAP-VEHICLE-002. Before
    VisionPilot admission, the vehicle team must check for duplicate or
    suppressed warnings at the driver interface. No shared display follows
    from these requests.
  - In the supervised highway case, follow `vehicleODDSupervision` to
    `adas.oddMonitoring`. The [ODD process](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_functional_architecture.sysml)
    sends engagement decisions to the assistance application. It sends
    status separately. [GAP-ODD-001](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_physical_software_realization.sysml)
    leaves integration of the gate consumer into VisionPilot open.
    [REQ-ODD-012](../../textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_needs_requirements.sysml)
    forbids monitor commands, gates and state overrides on the independent
    emergency braking path.

  The paths start at `vehicleLogicalSystem`. They do not prove which parts
  a product contains. Before either candidate enters the product line as a
  member, the vehicle team must resolve [GAP-VEHICLE-001](../../textual-notation-of-model/packages/shared-assets/vehicle/vehicle_system.sysml).
  Who can give a command priority, release it or accept a driver override?
  AEBS checks override in `evaluateOverride` before requesting braking.
  That local decision gives neither ADAS/AD nor the monitor command authority.
  The review stops at the vehicle and its driver interface. These assignments
  change neither the external interfaces nor the driver's duties.

  **Update queries for nested assignments.** Replace the old package prefix
  with the nested prefix below. Keep the leaf allocation name.

  | Old package prefix | New prefix |
  | --- | --- |
  | `DE4SDV_ClosedLoopDrivingLogicalArchitecture::` | `DE4SDV_ClosedLoopDrivingLogicalArchitecture::ClosedLoopDrivingResponsibility::` |
  | `DE4SDV_DriverAssistanceLogicalArchitecture::` | `DE4SDV_DriverAssistanceLogicalArchitecture::DriverAssistanceResponsibility::` |
  | `DE4SDV_ODDMonitoringLogicalArchitecture::` | `DE4SDV_ODDMonitoringLogicalArchitecture::ODDMonitoringResponsibility::` |

  A direct package query now returns the application, not its leaves.
  Start from the standalone or vehicle assignment. Follow its type and
  substitute the actual action and part for the two ordered ends. Preserve
  the full paths, including grouping parts. Match a review dependency by
  both the vehicle action and the inherited leaf, not the leaf ID alone.
  For example, REQ-DRIVING-028 reaches `applyCommands`. In the vehicle,
  `vehicleClosedLoopDriving.applyCommands` maps to
  `vehicleLogicalSystem.adas.closedLoopDriving.actuationGateway`.
  The standalone assignment instead reaches
  `closedLoopDrivingLogicalSystem.actuationGateway`.

  Absence is not established while any allocation is unreadable. In that case,
  the subject is reported as unreadable ("N allocations cannot be read, so
  absence cannot be established"). That is an input problem, not a gap. Phase
  6 also needs at least one function (`incrementHasFunction`). So, for the
  first open check of each phase:

  ```sysml
  private import DE4SDV_TraceVocabulary::LogicalArchitecture;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  action <function>; // performed or owned by the system of interest
  #LogicalArchitecture part def <LogicalSystem> {
    part <logicalElement>;
  }
  #PhysicalSoftwareRealization part def <PhysicalSystem> {
    part <physicalElement>;
  }
  allocation <name> allocate <functional requirement> to <function>;
  allocation <name> allocate <function> to <LogicalSystem>::<logicalElement>;
  allocation <name> allocate <LogicalSystem>::<logicalElement> to <PhysicalSystem>::<physicalElement>;
  ```

  The other end may be an existing element, of the increment or a baseline.
  A requirement that is not functional needs no function. It is carried either
  by an allocation to a function or by a dependency from a relevant part or
  action usage or definition (`hasRelevantArchitecture`). Such a requirement
  with neither gets an advisory note. The note says what else holds
  it: an allocation that does not count, its verification alone, or no
  verification case yet. Leaving it so is allowed. Leaving a function, logical
  element, or physical element without an allocation from the previous layer is
  also allowed. Advisory remedies name one line to author and give the
  alternative as a note; author nothing just to clear them. On an API revision
  binding, the method tools report these checks as method side
  (`method_side_blockers`) until `allocatedTo` admission obligations are
  discharged. The PR Method Check evaluates them on the export of the head.
- **Signal mappings and VSS (phase 8, advisory).** `signalMappingRecorded`
  reads crossings on physical elements of the increment. A crossing is a
  physical element that realizes a logical element and has a port with a
  directed feature. That feature may be the port's own, its definition's, a
  redefined feature's, or a connected port's. Each logical element that the
  crossing realizes needs an allocation typed
  `SystemToSoftwareSignalMappingCandidate` in a package of the increment. The
  allocation runs from that logical element to a physical element of the
  increment that realizes it (or to a port of one). Each `LogicalToSoftwareSignalMappingRecord` inside it
  records `disposition`, `owner`, and `nextAction`, and a `notApplicable`
  record also states `evidenceOrGap`. One mapping can cover the processes of a
  chain; whether every item has its record is for review. A physical element
  without such a port, or realizing nothing, is not applicable.
  `semanticSourceNamed` reads each signal mapping of the increment (the
  `signalMappings` parameter: allocations of that type owned by the named
  packages). Each record must state `semanticSource`, unless the item at the
  mapping's port is VSS-typed. An item is VSS-typed when its feature is typed
  by a definition annotated with COVESA_VSS's `@VssSignalMetadata` (the paths
  are reported). A value still holding a placeholder, or only TBD, states
  nothing. So, for a crossing:

  ```sysml
  private import DE4SDV_MethodProcess::*;
  allocation <name> : SystemToSoftwareSignalMappingCandidate
    allocate <logical element> to <physical element>.<port> {
    item <'MAP-<ID>'> <record> : LogicalToSoftwareSignalMappingRecord {
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "<owner>";
      attribute :>> nextAction = "<next action>";
      attribute :>> semanticSource = "<what the item is, and why it is no VSS signal>";
    }
  }
  ```

  The target is a chain through the physical element, so it names this
  element's port even when the port comes from its definition. A port owned by
  the element itself can also be named by its qualified name. Leave
  `semanticSource` out when the port's item is VSS-typed (for example,
  `private import COVESA_VSS::**;` and `attribute speed_kmh : Vehicle_Speed;`
  in the payload). VSS typing is read at a port, never at an element. Text
  naming a VSS path is not VSS typing.
- **Compute-node placement and software-to-node assignment (phase 8).**
  System 1 vehicle compute nodes (ECUs and controllers) specialize
  `ComputeNode` (`DE4SDV_ExecutionEnvironments`). They are counted at any depth
  in the charter's packages (excluding hosts composed inside an
  `ExecutionEnvironment`), plus targets of the increment's own
  `SoftwareToNodeAssignment` allocations. Parameters, ends, and
  `ReferenceSubsetting` references are excluded. Three blocking checks and one
  advisory check come from the owner decision of 2026-11-28. ADR 0028 changes
  only how the checks recognize E/E realization:
  - `computeNodeDeclaredInEERealization` (blocking): each compute node must
    compose inside a `#PhysicalEERealization` root, never inside a
    `#PhysicalSoftwareRealization` root.
  - `computeNodeDeclaredOnce` (blocking): refuses a second declaration of the
    same compute node.
  - `softwareToNodeAssignmentValid` (blocking): each `SoftwareToNodeAssignment`
    must assign a `#PhysicalSoftwareRealization` source part to a distinct
    `ComputeNode` target composed inside a `#PhysicalEERealization` root.
  - `computeNodeHasSoftwareAssignment` (`computeNodeSoftwareAssignment`,
    advisory): separates import visibility ("can refer to", `NamespaceImport` /
    `MembershipImport`) from explicit software assignment ("is assigned to",
    `SoftwareToNodeAssignment`). It reports untyped allocations and plain
    dependencies as near misses. An untyped allocation from software to a
    compute node also fails `architectureAllocationValid`;
    `SoftwareToNodeAssignment` is the admitted form.

  Phase 8 increments without an E/E topology declare no System 1 `ComputeNode`
  or `SoftwareToNodeAssignment`. Because the `[0..*]` parameters have zero
  subjects there, those increments are not reported. `deployedTo` stays
  retired. So:

  ```sysml
  private import DE4SDV_ExecutionEnvironments::ComputeNode;
  private import DE4SDV_TraceVocabulary::PhysicalEERealization;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_TraceVocabulary::SoftwareToNodeAssignment;
  // in the E/E realization package:
  part def <ComputeNode> :> ComputeNode;
  #PhysicalEERealization part def <EESystem> {
    part <computeNode> : <ComputeNode>;
  }
  // in the software realization package:
  private import DE4SDV_<Subject>PhysicalEERealization::*;
  #PhysicalSoftwareRealization part def <SoftwareSystem> {
    part <softwareElement>;
  }
  allocation <assignment> : SoftwareToNodeAssignment
    allocate <SoftwareSystem>::<softwareElement> to <EESystem>::<computeNode>;
  ```
- **Concerns (phase 1).** At least one concern owned by the increment's
  packages must not be typed by `IncrementBoundaryConcern` or a specialization
  of it. The registry check is `nonBoundaryConcernPresent` (reported as
  `incrementHasNonBoundaryConcern`): a boundary concern alone does not open the
  phase. Boundary concerns may remain. Each concern the increment's packages
  own has a native `stakeholder` member (`stakeholderMember`). A viewpoint of a
  view of the increment frames each concern (`framedByViewpoint`). That frame
  comes from the viewpoint itself or from the viewpoint definition it is typed
  by. All three checks block. A concern whose type or narrowed feature cannot
  be read is an input problem, not a pass. Its remedy says what to repair, and
  it stays the next obligation. These gates judge presence and native
  relationships only, never the completeness or adequacy of stakeholder,
  risk, or viewpoint coverage.
  The views of the increment are the views its packages own, the same views as
  in phase 11. A view that a part or another view owns is none of them.
  The stakeholders are those members, of the concerns, the problem statement,
  and the needs; no check counts stakeholder parts. A frame owned
  by a need, or by a viewpoint of another view, is reported and does not
  count. So, for a concern:

  ```sysml
  concern <concern> : <ConcernDefinition> { subject; stakeholder <role> : <StakeholderRole>; }
  view <view> {
    viewpoint <viewpoint> : <ViewpointDefinition> { frame <concern>; }
    expose <element>;
  }
  ```

- **Operational context and story (phase 2).** Choose the viewpoint by the
  concern, not the decomposition level. A `SystemContext` usage identifies
  participants. It does not select the SAF domain. One package can show both
  an operational story and a conceptual boundary. Check the
  [viewpoint and concern pairs](../../methodologies/sysmod-sysmlv2/saf-viewpoint-map.md#choosing-a-context-view)
  before adding a view. The increment has exactly
  one `SystemContext` usage (`incrementHasOperationalContext`). A part of it
  redefines its `systemOfInterest` and is the system of interest the charter
  declares (`contextSystemOfInterest`). That part is the declared usage, a
  usage that narrows or is bound to it, or a part typed by its definition.
  Each use case the increment's packages own at any depth, also one the
  context owns, binds its subject to that part (`storySubjectBound`). An
  `include use case` is no use case of its own. Each actor of a use case is
  bound to a part of the context around that part, not inside it
  (`storyActorsBound`). A part the context's own definition declares counts.
  The generic slots of the kernel's `SystemContext` (`actors`) do not. All
  four block. The checks are about the context,
  the parameter through which they reach it; the gaps name each use case and
  actor that does not bind. A use case has one subject, its own or its
  definition's. Its actors are its own and those of its definitions that no
  own actor redefines. A redefinition by the language rule counts too: the
  export records it. Without a use case at any depth, or without an actor,
  the story checks are not applicable, never passed. Whether a role is a System 1 role
  stays with review. So:

  ```sysml
  part <context> : SystemContext {
    part <system> : <SystemOfInterestDefinition> :>> systemOfInterest;
    part <host> : <HostDefinition> { part <provider> : <ProviderDefinition>; }
  }
  use case <story> {
    subject <subject> = <context>::<system>;
    actor <provider> = <context>::<host>::<provider>;
  }
  ```

- **Feature-model delta (phase 3).** The step's output is typed by the
  classification base `ProductLineCharacteristic`, so `featureDeltaOnly`
  (blocking) reads every product-line characteristic the increment's
  packages own. A feature candidate passes, and so does product-line scope
  the increment defers (`DeferredProductLineScope`, such as a gap). A
  `CommonProductLineCapability` record fails: core elements are common by
  default and get no record. An increment that adds no variability records
  nothing, and the check is not applicable.
- **Configured product (phase 9).** The increment declares at least one
  configured product (`incrementHasConfiguredProduct`), and exactly one
  feature configuration configures each (`configuredByOneConfiguration`). A
  configuration configures a product when one of the product's part usages is
  typed by the part definition of that configuration's product-model
  projection. A specialization of that part definition also counts. That part
  usage may be the product's own or inherited, provided it is not redefined. A redefining part without a type of its own keeps the type it
  redefines. A redefinition typed into another configuration's projection keeps
  both and fails. The derivation binds that part definition by validated
  identity, never by its name alone. A test article that specializes a
  configured member counts through the part it inherits and never becomes a
  member. The derivation reads the source documents and the external references
  of the export. Over the API they come from the revision binding: the
  ingestion importer records them there (`export_documents`), so the API gives
  the export's phase-9 result. A binding without them keeps the check method
  side (`evaluation-input:export-documents`): it is listed under
  `method_side_blockers`, never as `next`, and phase 9 stays `BLOCKED`. The
  Method Check of a pull request evaluates it on the export. So:

  ```sysml
  part def <ConfiguredProduct> :> ProductLineConfiguredProduct {
    part platformStack : <GeneratedProjection>;
  }
  part <configuredProduct> : <ConfiguredProduct>;
  ```

- **Baseline (phase 11).** The phase decides what the increment accepts,
  defers or invalidates, and publishes the views that show it. The increment
  publishes at least one view (`publishedViews[1..*]`), so a declared phase
  11 without a view fails on population. Each view the increment's packages
  own has a viewpoint, of its own or of its definition, that frames a
  concern (`viewpointFramesConcern`). The frame is the viewpoint's own or its
  viewpoint definition's. Each view, or a view it owns at any depth, exposes
  model content (`exposesModelContent`). A table or matrix view exposes
  through its row, column and cell views. Both block and judge the model
  only. The pull request, its review and the rendered diagrams are judged
  outside the model: CI checks the diagrams and each folder's `VIEWS.md`.
  The increment has exactly one baseline
  decision, typed by `IncrementBaselineDecision`, and it states its
  disposition (`baselineDecisionStatesDisposition`). Each open gap states
  the disposition that the baseline decision gives it
  (`openGapStatesDisposition`). A disposition is a literal of
  `LifecycleDisposition`: `accepted`, `deferred` or `invalidated`. Each
  record states its own, by a redefinition of `disposition` with one value;
  a value that only its definition sets does not count. The record of a
  resolved gap leaves the model, so every gap in scope is open.
  The phase-0 count of framing decisions leaves the baseline decision out.
  An advisory check, `applicablePhaseContentPublished`
  (`phaseContentPublished`), names each applicable phase with content where no
  element appears in a view of the increment. It compares what a step produces (from the
  subjects of its `out`-parameter checks) against what the views expose. It
  never blocks and is not review. A second advisory check,
  `concernAnsweredInItsDomain` (`concernAnsweredInDomain`), names each concern
  typed by an SAF concern definition that no viewpoint of its own SAF domain
  frames. That happens when no view answers the concern yet, or when its
  definition belongs to another domain than its question. The increment ends at
  this phase: rework iterates the same increment, and a new increment starts at
  phase 0 from a new engineering question. So:

  ```sysml
  item <baselineDecision> : IncrementBaselineDecision {
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  item <gap> : IncrementGap {
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  ```

- **Method side versus model.** Some inputs only a method or kernel change can
  supply. Examples are a declaration without a validated kernel identity or a
  relation without a SysML mapping. Those checks are listed under
  `method_side_blockers`, not offered as authoring work. A check with an
  authorable failure stays actionable; its method-side subjects are listed
  apart as `method_side_subjects`.
- **Library attributes.** `source`, `rationale`, and `verificationMethod` count
  only when they redefine a feature of the subject's own type lineage. In the
  model, those are the ODE4HERA `RequirementsManagement` attribute bases. The
  contract binds no library declaration, so this is a lineage rule.

Results describe model content against the declared checks only. They make no
acceptance, compliance, certification, or evidence-adequacy claim.

## Offline, over a model export

The offline increment evaluator needs a charter in the exported revision.
For the ODD monitor and both driving candidates, use the `adas-ad` and
`verification` domain queries on the current model. To reproduce the
historical ODD query below, use an export from before charter retirement
and a binding from that same revision.

```bash
python scripts/evaluate_increment.py \
  --export de4sdv-full-model-export.json \
  --binding de4sdv-full-model-binding.json \
  --increment INC-ODD-001 --query next
```

With the validated revision binding of the same commit, the evaluation key
equals the one the API service computes for that revision. A binding that
records export documents must record this export's, or the evaluation is
refused (exit 2). Without `--binding`, the export is evaluated as an export
snapshot. In that case, kernel identity is validated from the export as the
ingestion importer validates it, and the same failures refuse it (exit 2).
Without `--binding`, the revision identity carries the scope `export-snapshot`.
Element source files appear in a separate `presentation` block. The export
records them; over the API, the export documents of the binding do.

## Over the API and over the export

The API service builds its method view from the same inputs as the export
path:

- the served corpus is the validated export (the served-model check);
- the kernel identities are the ingestion-validated kernel bindings;
- the source documents and the external references are the export
  documents that the importer records in the revision binding;
- the library pins, such as the VSS signal metadata, are bound from those
  documents by the same file-mapped rule.

So the phase-9 checks give the export path's result over the API, and so
do the other checks, except in two cases:

- **A binding without export documents.** A binding that an earlier
  importer wrote has none. Over it, the checks that need them are method
  side (`evaluation-input:export-documents` for phase 9,
  `library-binding:` for a library pin), never `next` and never a pass.
  The next ingestion and deploy write a binding with them. A record that
  does not list the served corpus is never read: the deployed runtime
  refuses that corpus, and every answer with it.
- **The checks that read native allocations.** At this revision they are
  10 gates of phases 6 to 8 in each increment. An API revision binding
  withholds them while the admission of `allocatedTo` has open
  obligations (see the allocations above). They are method side there
  (`allocation-admission:allocatedTo`), and the Method Check evaluates them on
  the export. A relation the method cannot read is a different marker
  (`governed-relation:`) and never excuses a difference.

The release evidence of each privileged ingestion checks this on the
release export (method parity). For each declared increment, phase 9 and
`next` over the runtime service must equal the export path's. A `next`
that the allocation guard withholds over the API is not compared.

## On a pull request

The **Method Check** workflow
([`method-check.yml`](../../.github/workflows/method-check.yml)) runs on every
pull request that touches:

- the model;
- the check's own scripts and workflow; or
- a module or data file the evaluation reads (the `de4sdv` semantic and SysML
  API packages, and the trace-vocabulary contract data files in
  `model_contract.TRACE_CONTRACT_INPUTS`).

It exports the pull-request head with the licensed serializer and finds every
increment the model declares (through the charters and the increments' short
names). It then runs `scripts/evaluate_increment.py` for each increment over
that export. A run takes a few minutes; no ingestion is involved.

The check is advisory: gaps never fail it. It fails only on a technical error,
such as:

- a failed or refused export;
- a refusal of the evaluation entry point (exit code 2); or
- a workflow that cannot be read (`INVALID_CONTRACT`).

An increment whose method is unavailable, for example because its charter
declares no workflow, is reported, not failed. Pull
requests from forks get no licensed export; a maintainer can run the workflow
by hand with the reviewed ref.

The check also compares how the method and the semantic service read the
successor relations on that export (`successor_parity`). For `allocatedTo`
and `hasValidationScenario`, the facts the method's relation checks read must
equal the facts the semantic service returns, one per connector. Neither side
may report a problem or an `incomplete` answer, and every allocation must be
readable and have two ends. The privileged ingestion repeats this comparison
over the imported API revision, so the check runs it here first. A failure is a
technical error, and the summary names the elements. Typical causes:

- An allocation without its own ends. Author every allocation as
  `allocate <source> to <target>`; an allocation usage without ends of its own
  is not an accepted form. A behavior's directed parameter typed as an
  allocation without ends of its own is not an allocation between two elements
  and passes. An example is the workflow's `out allocation signalMappings`.
- A planning connection written scenario first. Write it need first.
- An untyped connection from a need to a validation scenario, when that need
  already has a typed planning connection. It could be a planning connection
  without its typing: type it, or connect other elements. The check finds an
  untyped connection only in that case. One from a need without a typed
  planning connection, or one written scenario first, is not flagged yet;
  closing that gap is method work.

Read the result for your head commit:

```bash
sha=$(git rev-parse HEAD)
run=$(gh api "repos/{owner}/{repo}/actions/workflows/method-check.yml/runs?head_sha=$sha" \
  --jq '.workflow_runs[0].id')
gh run view "$run"          # status; add --log to read the summary in the job log
gh run download "$run" -n "method-check-$sha"
jq '.increments[] | {id, outcome, next: .next.gate, counts}' method-check.json
```

`method-check.json` has one entry per increment in `increments`:

| Field | Holds |
| --- | --- |
| `id`, `outcome` | The increment identifier, for example `INC-ODD-001`; `evaluated`, `method-unavailable`, `method-invalid`, `refused` or `error` |
| `next` | The first check to act on: `gate`, `stage`, `kind`, `what_to_author`, `authoring`, `where`, `subjects`; `null` when none is open |
| `counts` | `blocking`, `blocking_by_kind`, `advisory`, `method_side_blockers` |
| `phase_exits`, `phase_checks` | Per phase with executable checks: `READY` or `BLOCKED`, and how many of its checks pass (`pass`, `total`, `not_applicable`). The exit of a phase the charter does not declare is `READY`, because all its checks are not applicable. The summary shows an undeclared phase as "not declared". A declared phase whose blocking checks are all not applicable is `READY` too. In that case, `evaluation.status` marks it `vacuous: true` with its `evaluated` count. When that vacuous phase comes before `next`, `evaluation.next.vacuous_phases` lists it with a review prompt. The summary shows a vacuous phase as "vacuous" in the phase exits and names it with its prompt under **Next**. It never blocks |
| `phases_without_checks` | The declared phases whose step has no executable checks: `phase`, `step` and its `outputs`; never evaluated, so the counts say nothing about them |
| `evaluation.gaps.blocking` | Every unmet blocking check with all its subjects; `evaluation.gaps.advisory` holds the advisory notes |
| `evaluation` | The full `scripts/evaluate_increment.py` report: `status`, `gaps`, `next`, `contract` |

The summary shows the next check's imports and declarations as a SysML block
to copy. The top-level `errors` lists technical errors, and `notes` lists what
could not be evaluated, such as a charter whose increment carries no
identifier. The top-level `successor_parity` holds the comparison: per relation
its `checks`, `facts`, and `details`, plus the export half of the
allocation-end closure. It also includes a note for any relation without facts
(the privileged run requires at least one). An increment without an identifier
is also listed in `not_evaluated` with its `usage`, `charters`, and `reason`
(outcome `not-evaluated`). The summary shows it as a "not evaluated" row: the
method finds an increment only by its identifier, so it never evaluates one
without it. The artifact also holds one `<increment id>.json` per increment and
the summary as `method-check.md`. Under ADR 0029, `method-check.json` also
records top-level `domains`, `products`, and `pleml_checks` blocks. `domains`
reports continuous per-phase readiness for every discovered `shared-assets/`
domain. `products` reports configuration validity, admission, binding parity,
and System 2 isolation for every configured product model. `pleml_checks`
reports PLEML structural checks (`featureBindingsResolve`,
`productModelsMatchFcfgb`, `system2IsolatedFromSystem1`, and
`sharedAssetsFreeOfFeatureModelImports`) whenever feature models exist.
A `READY` domain meets its applicable blocking model checks. Inspect the
advisories too. `INDETERMINATE` means the evaluator could not decide, for
example because `hasEvidence` needs an external source. A case link proves
neither a passing run nor acceptance. Product readiness concerns Phase 9
only. Compare the receipt inventory and portfolio admission separately.
An empty inventory does not establish that no requirement applies.
The export stays available for three days as
`method-check-export-<sha>`, so you can repeat the evaluation locally with
`--phase` or another `--query`.

## Fast restarts

The semantic MCP server keeps an identity-bound snapshot of the bound
revision's element corpus in `DE4SDV_SEMANTIC_SNAPSHOT_DIR` (default
`~/.cache/de4sdv/semantic-snapshots`). The first start on a machine loads
the corpus from the API; later starts load the snapshot. A snapshot is used
only for the exact revision, binding, semantic authority, and API endpoint it
was written for. Any doubt falls back to the API.

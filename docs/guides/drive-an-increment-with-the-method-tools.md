# Drive an increment with the method tools

The DE4SDV method lives in the model: the steps of the increment workflow and
the method checks about their artifacts state what each phase of an increment
must contain. Four read-only tools evaluate one increment against those checks,
so an agent (or a person) can run the loop **next → author → gaps**: the agent
authors model content, the deterministic evaluation judges it.

## Method representation

For an owner-requested Phase 0 example that separates a candidate driving
function from its simulator and evidence bench, see
[Closed-loop driving increment](closed-loop-driving-increment.md). For a
framing that judges a candidate application against requirements the product
line already holds, see
[Driver-assistance increment](driver-assistance-increment.md). For a framing
that builds on another increment's configuration and bench, see
[HMI display increment](hmi-display-increment.md).

For a framing that carries a driving command across the vehicle network to an
actuation ECU, see [E/E architecture increment](ee-architecture-increment.md).

The method of an increment is the workflow its charter declares
([`DE4SDV_IncrementWorkflow`](../../textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml)).
The tools reach it through native relations from validated identity: the
increment's charter (IncrementTraceObligations lineage) -> its definition's
`workflow` feature -> the workflow definition -> its step actions in
succession order -> each step's `phase`, parameters and `MethodCheck` metadata
about a parameter (`check`, `minimum`, `advisory`). Members, phase and check
values may be inherited from the definitions a step or check specializes; a
redefinition replaces what it redefines, so an increment can tailor a step.
No element is identified by its name. Member names (`workflow`, `phase`,
`check`, `increment`, `applicablePhases`, `expectedArtifacts`,
`systemOfInterest`) select features of elements reached that way, and
`expectedArtifacts` names top-level packages by their declared names.

- **Scope.** A check's subjects are the elements that conform to the
  parameter (typed by its type, or of its usage kind when it is untyped). For
  the framing step they come from the increment's own package, the package
  that owns the increment usage and its charter; for the later steps, from the
  packages the charter declares in `expectedArtifacts`, with their nested
  packages. A value that names no single top-level package leaves the later
  steps' subjects unresolved, never narrower, and fails
  `incrementDeclaresExpectedArtifacts`. On framing subjects
  `ownedByIncrementPackage` holds by construction; the population bounds carry
  that rule until a model change removes the redundancy. Content in a package
  the charter does not name is never evaluated;
  `charterExpectedArtifactsCoverContent` reports such a package (advisory).
  A parameter typed by a function, logical or physical element class (the
  architecture steps of phases 6 to 8) also counts what those packages own
  at any depth, such as the actions of a functional-flow definition or the
  parts of a logical system's definition, and the elements the increment's
  own allocations name: a reused baseline function enters through the
  increment's allocation, and its baseline chain is read where it is. A
  parameter, an end (`direction` set or `isEnd`) or a reference to another
  feature (a `perform` usage, say) declares no element of its own, so it is
  not counted, nor is anything it owns.
- **Subject.** Needs and requirements take the increment's system of interest
  as subject, the one the charter declares in `systemOfInterest` by
  reference to a usage or by type, never the increment. A subject matches
  when it is, narrows, or is typed by that system of interest's definition or
  a specialization of it (type-level: another usage of the definition also
  passes); `subjectIsSystemOfInterest` reports a deviation (advisory).
- **Population.** The parameter's multiplicity bounds the number of subjects:
  `[1]` means exactly one, `[0..*]` lets an empty population mean "does not
  apply". `phase_contract` gives it per check as `population`, for example
  `[1, "*"]` for "the increment package owns at least one assumption". Its
  `cardinality` is a different count: the distinct targets each subject must
  reach through the check, such as the one package that owns each assumption
  (`[1, 1]`). A claim of "at least one" reads on whichever of the two it
  counts.
- **Applicability.** Framing always applies; a later, optional step applies
  when the charter declares its phase.
- **Every check is evaluated.** The step order only ranks `next`; an open check
  never blocks a later one.

Check ids resolve in `de4sdv/semantic/method_checks.py`; an unknown id makes the
method invalid. `de4sdv/semantic/increment_workflow.py` is the only module that
knows this representation.

## The four tools

The three evaluation tools require the increment identifier, and
`phase_contract` takes it optionally: the registered `INC-<SUBJECT>-<SEQ>`
identity carried as the increment usage's declared short name, for example
`part <'INC-AEBS-010'> incAEBS010 : VisualizationIncrement`
(see [naming conventions](../naming/naming-conventions.md)). `phase` is an
optional `MethodPhase` literal, such as `phase4_needs`, that filters the answer.

| Tool | Answers |
| --- | --- |
| `next_obligation(increment, phase?)` | The first check the agent can act on, in workflow order, with the failing elements, what to author and in which package; `reason` always says why it was chosen, or why none is open |
| `method_gaps(increment, phase?)` | Every unmet blocking check (with its subjects) and the advisory notes |
| `increment_status(increment, phase?)` | Per phase: the aggregate verdict and whether the phase exit is `READY` or `BLOCKED`; a declared phase without executable checks is listed as such, its exit blocked by the method, never by a gap |
| `phase_contract(phase?, increment?)` | Every workflow step with what it declares (`steps`), the checks themselves (`gates`), and for an increment whether each applies; never a verdict |

The three evaluation tools project one evaluation of the increment, so their
answers carry the same `evaluation_key`. Each answer also says what it
covers: see coverage and revision below.

To learn a definition an answer names, pass its qualified name to
`inspect_element`: a check's `subject_type`, a step parameter's `type` or a
step's `definition`, for example `DE4SDV_IncrementWorkflow::IncrementCharter`.
It lists the definition's owned and inherited features with their keywords,
types and multiplicities, and an enumeration's values, such as the 13
`MethodPhase` literals (see
[name an element, describe a definition](query-the-public-model-via-mcp.md#name-an-element-describe-a-definition)).
A `subject_type` without `::`, such as `ConcernUsage`, is the SysML metaclass
of an untyped parameter, not a model element (`subject_type_kind` is
`metaclass`); you declare such a subject by its `subject_keyword`, for example
`concern`.

## How the answers are built

- **Identity.** The increment is the part usage in the `EngineeringIncrement`
  lineage whose declared short name is the identifier. Its charter
  declaration states the applicable phases; checks of undeclared optional
  steps are not applicable, which is reported as such, never as passed.
  Without exactly one charter (a new increment, or two charters) the
  increment is evaluated against the one workflow the revision's charters
  declare: framing says what to author first, the later steps stay unresolved.
- **Blocking and advisory.** A check's `advisory` flag decides (default:
  blocking). Blocking checks hold the phase exit; advisory checks are reported
  as notes.
- **Ranking.** `next_obligation` returns the earliest open blocking check in
  workflow order (step order, then check order).
- **Vacuous phases.** A declared phase whose blocking checks are all not
  applicable, such as phase 3 when the increment records no feature-model
  delta, has the exit `READY`. `increment_status` marks it `vacuous: true`,
  with `evaluated`: how many of its checks were evaluated (advisory ones
  only). `next_obligation` lists each such phase before `next` in
  `vacuous_phases`, with a review `prompt`, within the `phase` it is asked
  about. The list is advisory: it never blocks, never changes `next`, and
  needs no model record to clear. The Method Check summary names each such
  phase with its prompt under **Next**, as "Passed with nothing to evaluate",
  so a reader does not take the next gate's phase for the first one with work
  left.
- **What to author.** `what_to_author` (and `what_satisfies` in
  `phase_contract`) is SysML built from the step parameter the check is about:
  its keyword, its type's qualified name with the `private import` of that
  type's package, the types the check admits, and the order of declarations,
  such as a subject before stakeholder members. `authoring` gives the same as
  `declarations`, `imports`, `types` and `notes`, and for the applicable-phases
  check `phases`: each MethodPhase literal, and whether its phase has
  executable checks. A placeholder in angle brackets is a name or text you
  choose, never a type. Only an element that doesn't exist yet is declared,
  with its members in its block (the new charter's, the new need's). A line
  for an element that exists stands alone and is never a second declaration
  of it: the instruction names that element, or the text puts
  `in the existing <qualified name>:` before the line (add it there) or
  `replace the subject of <qualified name> with:` (it replaces that
  element's subject, since SysML allows one). A note says when an existing
  element is to be retyped. A population remedy
  (`keep …`) declares the element the check counts first and complete; the
  lines after `then:` are what its check needs besides it. In
  `phase_contract`, `parameter_element_id` is the element id of that step
  parameter.
- **Coverage.** Every step of the workflow carries checks; those of
  variability and configuration (phase 9) and of the baseline (phase 11)
  are in
  [rule 16](../../methodologies/sysmod-sysmlv2/increment-workflow.md#method-rules-and-the-increment-workflow-model).
  A charter can name another workflow, whose steps need not all carry
  checks. `phase_contract`
  lists every step in `steps`, with its phase, documentation, inputs and
  outputs (name, kind, type, multiplicity) and its checks; a step without
  checks has the coverage "no executable checks at this revision". In
  `increment_status`, every phase the charter declares that no executable
  check judges is listed with that coverage and its step's declared outputs
  (no step: `step` null, no outputs), also when the workflow cannot be read.
  It is never evaluated (`UNASSESSED`, reason `CONTRACT_UNAVAILABLE`), so its
  exit stays `BLOCKED` by the method, not by your model: it is never a gap,
  `method_gaps` and `next` never list it, and nothing you author opens it at
  this revision (its `exit_note` says so). Every evaluation answer carries
  `coverage`: the phases with executable checks, and the declared phases
  without them. Zero blocking gaps, or `next` none, says nothing about the
  latter, and `next_obligation`'s `reason` names them.
- **Revision.** An answer evaluates the bound revision, named in `revision`,
  and nothing else. The `increment` block's `resolution` says how the
  identifier resolved there: `resolved`, `ambiguous` (several increment
  usages carry it), `lineage-unavailable` (the `EngineeringIncrement`
  lineage cannot be established) or `not-declared` (no increment usage
  carries it). For `not-declared` the block adds a `message` that names the
  revision and says that a usage without the identifier as its short name,
  such as a legacy increment, is not found either; `next_obligation` gives
  it as its `reason`. Work on a branch is invisible to the deployed
  revision: the PR Method Check evaluates the head of a pull request. `next`
  still names the framing check that declares a new increment (for example
  `INC-EXAMPLE-001`). `resolution` is not a reason code of the result
  algebra, so it never appears in `reason_codes`.
- **Relations.** A check that names a relation is decided by the relation check
  of that name in `de4sdv/semantic/relation_checks.py`: a relation of the
  model-built contract through the production traversal (a connection-carried
  relation from the connections of its pinned carrier, and `allocatedTo` from
  the ends of every native allocation), and the native SysML relations
  `frame`, `stakeholder`, `subject` and `verify` from their memberships. A
  relation check reads only the model, never method fields.
- **Allocations (phases 6 to 8).** `allocatedTo` counts an
  `allocation <name> allocate <source> to <target>;`, typed or not, when its
  two ends ground in one end pair: requirement to function, function to
  logical element, logical element to physical element (the
  `AllocatableFunction`, `LogicalAllocationElement` and
  `PhysicalAllocationElement` lineages). An end written as a feature chain
  (`fixtureFlow.fnA`) counts as its last feature. Near misses are reported
  with the gap, never counted as the trace: a plain dependency from the
  subject to an element of the class it must reach, a dependency from such
  an element to the subject, and an allocation whose ends ground in no end
  pair (a requirement allocated to a logical element, say). Absence is not
  established while any allocation is unreadable: the subject is then
  reported as unreadable ("N allocations cannot be read, so absence cannot
  be established"), an input problem, not a gap. Phase 6 also needs at least
  one function (`incrementHasFunction`). So, for the first open check of
  each phase:

  ```sysml
  private import DE4SDV_TraceVocabulary::AllocatableFunction;
  action <function> : <a definition specializing AllocatableFunction>;
  allocation <name> allocate <functional requirement> to <function>;
  allocation <name> allocate <function> to <logical element>;
  allocation <name> allocate <logical element> to <physical element>;
  ```

  The other end may be an existing element, of the increment or a baseline.
  A requirement that is not functional needs no function: it is carried
  either by an allocation to a function or by a dependency from the part or
  action usage or definition that is relevant to it
  (`hasRelevantArchitecture`). One with neither is an advisory note, which
  says what else holds it: an allocation that does not count, its
  verification alone, or no verification case yet. Leaving it so, or leaving
  a function, logical or physical element without an allocation from the
  layer before it, is allowed; the advisory remedies name one line to
  author and give the alternative as a note, and nothing is authored just
  to clear them. On an API revision binding the method tools report these
  checks as method side (`method_side_blockers`) until the `allocatedTo`
  relation's admission obligations are discharged; the PR Method Check
  evaluates them on the export of the head.
- **Signal mappings and VSS (phase 8, advisory).** `signalMappingRecorded`
  reads the crossings: a physical element of the increment that realizes a
  logical element and has a port with a directed feature (its own, its
  definition's, a redefined feature's, or a connected port's). Each logical
  element it realizes needs an allocation typed
  `SystemToSoftwareSignalMappingCandidate` in a package of the increment, from
  it to a physical element of the increment that realizes it (or to a port of
  one), whose `LogicalToSoftwareSignalMappingRecord` records each state
  `disposition`, `owner` and `nextAction`, and a `notApplicable` record its
  `evidenceOrGap`. One mapping can cover the processes of a chain; whether
  every item has its record is for review. A physical element without such a
  port, or realizing nothing, is not applicable. `semanticSourceNamed` reads
  each signal mapping of the increment (the `signalMappings` parameter: the
  allocations of that type the named packages own): each record states the
  item's `semanticSource`, or the item at the mapping's port is VSS-typed (a
  feature typed by a definition that COVESA_VSS's `@VssSignalMetadata`
  annotates; the paths are reported). A value still holding a placeholder,
  or only TBD, states nothing. So, for a crossing:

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
  element's port even when the port comes from its definition; a port the
  element owns can also be named by its qualified name. Leave
  `semanticSource` out when the port's item is VSS-typed (a vehicle signal:
  `private import COVESA_VSS::**;` and, for example,
  `attribute speed_kmh : Vehicle_Speed;` in the payload); VSS typing is read
  at a port, never at an element, and text naming a VSS path is no VSS
  typing.
- **Compute-node placement and software-to-node assignment (phase 8).**
  Compute nodes (ECUs and controllers) are typed by
  `ComputeNodeAllocationElement` (`DE4SDV_TraceVocabulary`) and counted at any
  depth in the charter's packages (plus the targets of the increment's own
  `SoftwareToNodeAssignment` allocations); parameters, ends and
  `ReferenceSubsetting` references are excluded. Three blocking checks and one
  advisory check judge them (owner decision of 2026-11-28):
  `computeNodeDeclaredInEERealization` requires each compute node to be
  declared in a package whose name ends in `PhysicalEERealization` (never in
  `PhysicalSoftwareRealization`); `computeNodeDeclaredOnce` refuses a second
  declaration of the same compute node; `softwareToNodeAssignmentValid`
  requires each `SoftwareToNodeAssignment` allocation to assign a
  `PhysicalAllocationElement` source to a distinct
  `ComputeNodeAllocationElement` target declared in a `PhysicalEERealization`
  package; and advisory `computeNodeHasSoftwareAssignment`
  (`computeNodeSoftwareAssignment`) tells import visibility ("can refer to",
  `NamespaceImport` / `MembershipImport`) apart from explicit software
  assignment ("is assigned to", `SoftwareToNodeAssignment`), reporting untyped
  allocations and plain dependencies as near misses. Phase 8 packages merged
  before this rule declare no `ComputeNodeAllocationElement` or
  `SoftwareToNodeAssignment`, so the `[0..*]` parameters have zero subjects
  and those packages are not reported. `deployedTo` stays retired. So:

  ```sysml
  private import DE4SDV_TraceVocabulary::*;
  // in DE4SDV_<Subject>PhysicalEERealization:
  part def <ComputeNode> :> ComputeNodeAllocationElement;
  part <computeNode> : <ComputeNode>;
  // in DE4SDV_<Subject>PhysicalSoftwareRealization:
  private import DE4SDV_<Subject>PhysicalEERealization::*;
  allocation <assignment> : SoftwareToNodeAssignment
    allocate <physicalElement> to <computeNode>;
  ```
- **Concerns (phase 1).** At least one concern the increment's packages own
  is not typed by `IncrementBoundaryConcern` or a specialization of it
  (registry check `nonBoundaryConcernPresent`, reported as
  `incrementHasNonBoundaryConcern`): a boundary concern alone does not open
  the phase. Boundary concerns may remain. Each concern the increment's
  packages own has a native `stakeholder` member (`stakeholderMember`). A
  viewpoint of a view of the increment frames it (`framedByViewpoint`), by
  its own frame or by a frame of the viewpoint definition it is typed by.
  All three checks block. A concern whose type or narrowed feature cannot be
  read is an input problem, not a pass: its remedy says what to repair, and
  it stays the next obligation. These gates judge presence and native
  relationships only, never the completeness or adequacy of stakeholder,
  risk or viewpoint coverage.
  The views of the increment are the views its packages own, the same views as
  in phase 11. A view that a part or another view owns is none of them.
  The stakeholders are those members, of the concerns, the problem statement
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

- **Operational context and story (phase 2).** The increment has exactly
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
  feature configuration configures each
  (`configuredByOneConfiguration`). A configuration configures it when one
  of its part usages, its own or inherited and not redefined, is typed by
  the part definition of that configuration's product-model projection, or
  by a specialization of it. A redefining part without a type of its own
  keeps the type it redefines. A redefinition typed into another
  configuration's projection keeps both and fails. The derivation binds
  that part definition by validated identity, never by its name alone. A test article that
  specializes a configured member counts through the part it inherits and
  never becomes a member. The derivation reads the source documents and the
  external references of the export. Over the API they come from the
  revision binding: the ingestion importer records them there
  (`export_documents`), so the API gives the export's phase-9 result. A
  binding without them keeps the check method side
  (`evaluation-input:export-documents`): it is listed under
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
  An advisory check, `applicablePhaseContentPublished`, names each
  applicable phase with content of which no element is in a view of the
  increment (`phaseContentPublished`): what a step produces, read from the
  subjects of its checks about an `out` parameter, against what the views
  expose. It never blocks and is not review. A second advisory check,
  `concernAnsweredInItsDomain`, names each concern typed by an SAF concern
  definition that no viewpoint of its own SAF domain frames
  (`concernAnsweredInDomain`): no view answers it yet, or its definition
  belongs to another domain than its question. The increment ends at this
  phase: rework iterates the same increment, and a new increment starts at
  phase 0 from a new engineering question. So:

  ```sysml
  part <baselineDecision> : IncrementBaselineDecision {
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  part <gap> : IncrementGap {
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  ```

- **Method side versus model.** Some inputs only a method or kernel change can
  supply, for example a declaration without a validated kernel identity or a
  relation without a SysML mapping. Those checks are listed under
  `method_side_blockers`, not offered as authoring work. A check with an
  authorable failure stays actionable; its method-side subjects are listed
  apart as `method_side_subjects`.
- **Library attributes.** `source`, `rationale` and `verificationMethod` count
  only when they redefine a feature of the subject's own type lineage (in the
  model, the ODE4HERA `RequirementsManagement` attribute bases). The contract
  binds no library declaration, so this is a lineage rule.

Results describe model content against the declared checks only. They make no
acceptance, compliance, certification or evidence-adequacy claim.

## Offline, over a model export

The same evaluation runs without the API, over a full-model JSON export:

```bash
python scripts/evaluate_increment.py \
  --export de4sdv-full-model-export.json \
  --binding de4sdv-full-model-binding.json \
  --increment INC-AEBS-010 --query next
```

With the validated revision binding of the same commit, the evaluation key
equals the one the API service computes for that revision. A binding that
records export documents must record this export's, or the evaluation is
refused (exit 2). Without
`--binding`, the export is evaluated as an export snapshot: kernel identity
is validated from the export as the ingestion importer validates it, and the
same failures refuse it (exit 2); the revision identity carries the scope
`export-snapshot`. Element source files appear in
a separate `presentation` block. The export records them; over the API, the
export documents of the binding do.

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

Every pull request that touches the model, the check's own scripts and
workflow, or a module or data file the evaluation reads (the `de4sdv`
semantic and SysML API packages, and the data files of the trace-vocabulary
contract listed in `model_contract.TRACE_CONTRACT_INPUTS`) runs the
**Method Check** workflow
([`method-check.yml`](../../.github/workflows/method-check.yml)). It exports
the pull-request head with the licensed serializer, finds every increment the
model declares (through the charters and the increments' short names), and
runs `scripts/evaluate_increment.py` for each one over that export. A run
takes a few minutes; no ingestion is involved.

The check is advisory: gaps never fail it. It fails only on a technical
error, such as a failed or refused export, a refusal of the evaluation entry
point (exit code 2), or a workflow that cannot be read (`INVALID_CONTRACT`).
An increment whose method is unavailable, for example because its charter
declares no workflow, is reported, not failed. Pull
requests from forks get no licensed export; a maintainer can run the workflow
by hand with the reviewed ref.

The check also compares how the method and the semantic service read the
successor relations on that export (`successor_parity`). For `allocatedTo`
and `hasValidationScenario`, the facts the method's relation checks read must
equal the facts the semantic service returns, one per connector. Neither side
may report a problem or an `incomplete` answer, and every allocation must be
readable and have two ends. The privileged ingestion repeats the comparison
over the imported API revision, so the check runs it here first: a failure is
a technical error, and the summary names the elements. Typical causes:

- An allocation without its own ends. Author every allocation as
  `allocate <source> to <target>`; an allocation usage without ends of its own
  is not an accepted form. A behavior's directed parameter typed as an
  allocation and without ends of its own, such as the workflow's `out
  allocation signalMappings`, is not an allocation between two elements and
  passes.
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
| `id`, `outcome` | The increment identifier, for example `INC-AEBS-010`; `evaluated`, `method-unavailable`, `method-invalid`, `refused` or `error` |
| `next` | The first check to act on: `gate`, `stage`, `kind`, `what_to_author`, `authoring`, `where`, `subjects`; `null` when none is open |
| `counts` | `blocking`, `blocking_by_kind`, `advisory`, `method_side_blockers` |
| `phase_exits`, `phase_checks` | Per phase with executable checks: `READY` or `BLOCKED`, and how many of its checks pass (`pass`, `total`, `not_applicable`). The exit of a phase the charter does not declare is `READY`, because all its checks are not applicable; the summary shows such a phase as "not declared". A declared phase whose blocking checks are all not applicable is `READY` too: `evaluation.status` marks it `vacuous: true` with its `evaluated` count, `evaluation.next.vacuous_phases` lists it with a review prompt when it comes before `next`, and the summary shows it as "vacuous" in the phase exits and names it with its prompt under **Next**. It never blocks |
| `phases_without_checks` | The declared phases whose step has no executable checks: `phase`, `step` and its `outputs`; never evaluated, so the counts say nothing about them |
| `evaluation.gaps.blocking` | Every unmet blocking check with all its subjects; `evaluation.gaps.advisory` holds the advisory notes |
| `evaluation` | The full `scripts/evaluate_increment.py` report: `status`, `gaps`, `next`, `contract` |

The summary shows the next check's imports and declarations as a SysML block
to copy. The top-level `errors` lists technical errors, and `notes` lists what could
not be evaluated, such as a charter whose increment carries no identifier.
The top-level `successor_parity` holds the comparison: per relation its
`checks`, `facts` and `details`, the export half of the allocation-end
closure, and a note for a relation without facts (the privileged run requires
at least one).
Such an increment is also listed in `not_evaluated` with its `usage`,
`charters` and `reason` (outcome `not-evaluated`), and the summary shows it
as a "not evaluated" row: the method finds an increment only by its
identifier, so it never evaluates one without it.
The artifact also holds one `<increment id>.json` per increment and the
summary as `method-check.md`. The export stays available for three days as
`method-check-export-<sha>`, so you can repeat the evaluation locally with
`--phase` or another `--query`.

## Fast restarts

The semantic MCP server keeps an identity-bound snapshot of the bound
revision's element corpus in `DE4SDV_SEMANTIC_SNAPSHOT_DIR` (default
`~/.cache/de4sdv/semantic-snapshots`). The first start on a machine loads
the corpus from the API; later starts load the snapshot. A snapshot is only
used for the exact revision, binding, semantic authority and API endpoint
it was written for; any doubt falls back to the API.

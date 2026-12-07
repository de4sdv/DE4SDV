# Generic Increment Workflow

This workflow turns the SYSMOD/SysML v2 method reference into a repeatable DE4SDV contribution pattern. It is generic. It supports a project-level System 2 increment, a product-line feature such as AEBS, a toolchain integration, or an evidence/assurance increment.

## Purpose

Each increment should answer one engineering question and leave behind reviewable artifacts. The workflow deliberately separates method, semantics, architecture views, and publication:

```text
SAF viewpoints        -> what concerns/views must be addressed
SYSMOD method flow    -> how modeling proceeds from context to architecture
DE4SDV ontology       -> what concepts and trace links mean
SysML v2 / Markdown   -> reviewable expression of the model and rationale
GitHub PR             -> reviewed publication baseline
```

## Increment entry criteria

Before starting an increment, define:

- increment name and owner,
- decision or engineering question,
- system/product-line scope,
- stakeholder concerns,
- selected SAF viewpoints,
- expected artifacts,
- out-of-scope boundaries,
- validation/review evidence expected for the PR,
- lifecycle decision to be supported by the increment.

If these cannot be stated, the increment is not ready.

### Declaring an increment in the model

The entry criteria are model content. An increment is declared in SysML in
this shape, which the method checks read:

- **Identity:** the increment usage carries its registered `INC` identifier
  as its declared short name, for example
  `occurrence <'INC-AEBS-010'> incAEBS010 : VisualizationIncrement`. Its definition
  specializes `EngineeringIncrement`. A new increment's usage name is
  descriptive; existing usages such as `incAEBS010` keep theirs (naming
  conventions, §8).
  The repository check validates every short name against the identifier and
  subject registries of the
  [naming conventions](../../docs/naming/naming-conventions.md).
- **Charter declaration:** exactly one `IncrementCharter` usage references the
  increment. It declares the applicable phases and, as plain attributes, the
  owner, the expected artifacts and the expected review evidence.
- **Scope:** the checks evaluate the packages named in the charter's
  `expectedArtifacts`. Each value is the declared name of exactly one
  top-level package. Everything those packages own, through nested packages,
  is in scope. The framing checks read the package that owns the increment
  usage and its charter. Nothing else puts content in scope: a subject typed
  by the increment or a `references` to the increment usage does not. Content
  in an unnamed package is never evaluated. An advisory check reports any
  unnamed package that holds increment content. That covers the increment
  usage itself and elements connected by `DerivesFromNeed` to an in-scope
  element. It also covers verification cases verifying an in-scope requirement
  and requirements verified by an in-scope verification case. It further
  covers allocations from a named package and elements referencing the
  increment usage (references to other increment elements do not count). The
  architecture checks of phases 6 to 8 also count what those packages own at
  any depth and valid allocation targets (rule 12). For functions, an
  allocation adds only actions performed or owned by the system of interest.
- **System of interest:** the charter names it by reference to a usage:
  `ref part :>> systemOfInterest = <usage>;`. Examples of that usage include
  the test system or the product line the increment specifies. The charter can
  also name it by type: `ref part :>> systemOfInterest : <Definition>;`. Needs
  and requirements take that system of interest as their subject, never the
  increment. A requirement reads "the system shall ...", so its subject is the
  system it constrains. A subject matches when it is, narrows, or is typed by
  the declared system of interest's definition or a specialization of it.
  Because the match is type-level, another usage of that definition also
  passes. An advisory check reports a need or requirement whose subject is the
  increment or is not the declared system of interest.
- **Charter content:** the package that owns the increment usage owns all
  charter elements:
  - the problem statement, with its stakeholders and a native subject typed by
    the increment definition;
  - the engineering question and the lifecycle decision;
  - the assumptions, the scope, and the out-of-scope items;
  - the concerns framed by a viewpoint of a view.
- **Files:** place a new increment's model files under
  `textual-notation-of-model/packages/features/<area>/`, with one global
  package per file. Name each file by engineering concern according to the
  [naming conventions](../../docs/naming/naming-conventions.md) (file and
  directory naming, SysML naming, concern vocabulary). No registration is
  needed: the licensed export loads every `.sysml` file of the model project
  whether or not the sysand index (`.meta.json`) lists it. If a folder's files
  declare a view, publish that view. In that case, commit the folder's
  `VIEWS.md` (`python scripts/generate_view_index.py <folder>`) and the
  diagrams from the licensed validation's `syside-diagrams` artifact. CI checks
  both.

### Method rules and the increment workflow model

These method rules apply to every increment:

1. **Increment.** Declare every increment in the model with a short identifier
   and a charter. The charter states which phases apply and includes:
   - a problem statement, an engineering question, and a lifecycle decision;
   - at least one assumption, at least one stakeholder, and at least one
     concern framed by a viewpoint;
   - scope, out-of-scope items, and an owner.

   Owner, expected artifacts, and expected review evidence are plain attributes,
   not new kernel classes.
2. **Needs.** Each need owns a `require constraint` statement of its own. A
   constraint inherited from its definition does not count. Each need has at
   least one stakeholder and at least one planned validation scenario. It also
   carries an ODE4HERA source and rationale. A need's stakeholders are the
   parties whose interest it states. A role that only reviews, verifies, or
   approves the need does not hold it. Its subject is the system of interest
   the charter declares, never the increment (advisory).
3. **Needs and concerns.** Only viewpoints frame concerns. A need does not
   frame the concern it comes from. A requirement that frames a concern is
   satisfied only when the whole concern is addressed. In contrast, a need
   usually covers only part of a concern. A need traces to the concerns behind
   it through its stakeholder, source, and rationale (rule 2). No check or
   traversal reads a plain dependency from a need to a concern. Such a
   dependency only restates that provenance. A repository test checks that
   every `frame` in the model belongs to a viewpoint.
4. **Requirement to need.** Only the governed `DerivesFromNeed` connection
   counts. Plain dependencies don't.
5. **Requirement.** A requirement owns a `require constraint` statement of its
   own. A constraint inherited from its definition does not count. A
   requirement has exactly one native subject and exactly one primary
   verification method from the standard kinds. Its subject is the system of
   interest the charter declares, never the increment (advisory). Requirements
   are shared assets. A requirement varies with the features that bring its
   system of interest into a member product.
   - **Bindings.** By the owner's decision of 2026-11-14 (rule-5 option A),
     the shared assets are one superset. An element is in every member product
     unless one link binds it. The feature-model document owns the link, next
     to the platform-stack bindings. The element carries nothing: no attribute
     and no metadata (ADR 0009).
   - **One feature.** A PLEML `#FeatureBinding` dependency binds an element
     that one feature brings, with the element as client and the feature as
     supplier.
   - **Through the subject.** Bind the system of interest once; its
     requirements follow it. A requirement applies where its subject applies
     and where its own link applies. A requirement gets its own link only for
     what its subject does not bring. A link that repeats its subject's does
     not earn its place (rule 11).
   - **A pair.** An element that by itself needs an application and a
     middleware follows the adapter that the derivation rules derive for the
     pair. This is the owner's decision of 2026-11-15. One link of the DE4SDV
     derivation vocabulary names that derived variant, and the variant names
     every premise of the rule that derives it. The pair form serves only an
     element whose subject carries neither premise.
   - **One link.** An element carries at most one link, and two links on one
     element are not read as both. A combination that neither form covers
     goes to the owner before it is modeled.
   - **Core.** A requirement whose subject has no link, and that has none of
     its own, is core: common to every member product.
   - **Reader.** Once its change lands, the
     [PLEML configuration evaluator](../../docs/product-line-engineering/pleml-configuration-evaluation.md)
     reads both forms, and each configuration's receipt lists the
     requirements of its member product
     ([ADR 0027](../../docs/architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md)).
   - **Until then.** Today the evaluator refuses a binding whose client is no
     shared-asset variant, and the pair link has no kernel definition. Until
     both land and the existing links have moved, the dependency form
     governs, and no slice declares a link the evaluator refuses.
   - **Dependency form.** A dependency of the requirement or of its system of
     interest names a feature. Its target is the feature, a variant bound to
     or derived from that feature, or that variant's definition. Typing the
     system of interest by such a definition also names that feature. A
     definition names a feature only when it types no other bound or derived
     variant. A derived variant names every premise of the rule that derives
     it. Declare these dependencies with the requirement or its system of
     interest, outside the feature-model and configuration documents. Several
     of them name all their features. No check reads them.
6. **Verification.** Each verification case verifies at least one requirement
   of the increment. Every in-scope requirement is verified by at least one
   verification case.
7. **Advisory, not blocking.** These checks are advisory and never block:
   - a requirement's success criteria;
   - an evidence record or status;
   - needs and requirements taking the system of interest as subject;
   - expected artifacts naming every package that holds increment content;
   - the architecture traces that rule 12 marks advisory.
8. **Principle.** Structural checks block; judgment checks (wording,
   verifiability) are advisory.
9. **Operational context and story (phase 2).** A member product's
   operational context and story hold System 1 roles only. Those roles are the
   system of interest and the actors and entities it meets in operation.
   Bench, reviewer, and evidence roles belong to the engineering and assurance
   system (System 2) and stay out of them. An increment whose system of
   interest is a System 2 test system holds such roles in its own context. A
   use case's subject is the system of interest, and its actors are the
   context parts around it. Use standard SysML v2 subject and actor binding on
   each use case usage. Bind its subject to the system-of-interest usage
   (`subject s = <usage>;`). Bind each actor to a context part
   (`actor a = <part>;`). INC-AEBS-002's vehicle-target story
   (`aebs_operational_context.sysml`) shows the complete binding form,
   although two of its actors are System 2 roles. INC-MW-011's two-domain
   story (`middleware_score_operational_context.sysml`) binds every use case
   to the parts of its `SystemContext`.
   - **Checks (blocking).** The increment has exactly one `SystemContext`
     usage. A part of it redefines its `systemOfInterest`. That part is,
     narrows or is bound to the system of interest the charter declares, or
     is typed by its definition. Each use case the increment's packages own
     at any depth, also one the context or another part owns, binds its
     subject to that part. Each actor of each use case is bound to a part
     the context owns at any depth, around that part, not inside it. A part
     the context's own definition declares counts. The generic slots of the
     kernel's `SystemContext` (`actors`) do not: they are no part of the
     context. An `include use case` is no use case of its own. Without a
     use case at any depth, the story checks are not applicable.
   - **Use case parameters.** A use case has one subject: its own, else its
     definition's. Its actors are its own and those of its definitions
     that no own actor redefines, explicitly or by the language rule (the
     export records both). A bound value is the parameter's own
     `= <usage>`; a feature chain counts as its last feature.
   - **Left to review.** Whether a role is a System 1 or a System 2 role:
     the kernel classifies no role as either.
10. **Feature-model delta (phase 3).** Phase 3 records only what the
    increment adds to the feature model. Each recorded characteristic is a
    feature candidate (`ProductLineFeatureCandidate`) or deferred product-line
    scope (`DeferredProductLineScope`), such as a gap. Core elements are
    common by default and get no record, so phase 3 instantiates no
    `CommonProductLineCapability` for them. Constraints go to the requirements
    (phase 5) and evidence to V&V (phase 10). An increment that adds no
    variability records nothing in phase 3. The basis is ISO/IEC 26580: a
    feature differentiates member products, and the feature model covers
    variability only. The step's output is typed by the classification base
    `ProductLineCharacteristic`. So its check sees every product-line
    characteristic of the increment. One that is neither a feature candidate
    nor deferred scope blocks (`featureDeltaOnly`).
11. **Unconsumed elements (advisory).** Every element earns its place by
    the modeling rules in [AGENTS.md](../../AGENTS.md#model-elements-earn-their-place).
    An element earns its place when at least one of these holds:
    - a gate requires it;
    - something consumes it;
    - it carries a decision, assumption, or gap that a later phase acts on.

    An in-scope element that no gate requires and nothing consumes is reported
    as unconsumed. That means it is the subject of none of the increment's
    checks, and no other element references it as:
    - a type, or a specialized, redefined, or subsetted feature;
    - a relationship end or a feature value;
    - a framed concern, or an exposed or imported member.

    Ownership does not count as consumption. The report never blocks a phase.
    Whether an unconsumed element carries a decision, assumption, or gap stays
    the reviewer's judgment. The Method Check does not produce this report yet.
12. **Allocation chain (phases 6 to 8).** The increment has at least one
    function.
    Each functional requirement (`FunctionalRequirementCandidate`) allocates
    to at least one function.
    Each function allocates to at least one logical element.
    Each logical element allocates to at least one physical element.
    The trace uses `allocatedTo`: native `allocate <source> to <target>;`.
    A feature-chain end (`a.b`) resolves to its last feature.
    Plain dependencies do not count; checks report them as near misses.
    Non-kernel allocations in scope outside approved end pairs also appear
    in uncovered-element gaps and fail the blocking allocation check.
    If any allocation is unreadable, checks report unreadable rather than a
    missing trace.
    Phase 6 discovers functions structurally as leaf actions performed or
    owned by the system of interest.
    The system can perform or own them itself, through a composite part, or
    through a specialized definition.
    An allocation adds a function only within that same system-of-interest
    boundary.
    Phase 7 discovers logical elements as leaf composite parts under
    `#LogicalArchitecture` roots and allocation targets.
    Phase 8 discovers physical elements as composite parts under
    `#PhysicalEERealization` and `#PhysicalSoftwareRealization` roots and
    allocation targets.
    Reused baseline logical and physical elements enter through in-scope
    allocations so baseline chains stay readable.
    A reused baseline function also requires the increment's system of
    interest to perform or own it.
    A declared phase 6 or 7 without a function, or phase 8 without a logical
    element, blocks.
    Advisory: each requirement allocates to a function or carries a
    `hasRelevantArchitecture` dependency from a part or action.
    An uncarried requirement reports near-miss allocations, verification
    coverage (rule 6), or missing verification.
    Advisory: each function and logical element receives an upstream link,
    and each physical part earns its place (ADR 0028).
    Advisory findings inform review; authors never add noise just to clear
    them.
    Expected-artifact checks count an allocation inside the increment whose
    packages own its source end.
    Allocations assign responsibility only; they claim no satisfaction,
    realization, transitivity, deployment, or execution.
    Flows, states, exchanges, interfaces, and realization readiness stay
    with review; rule 13 governs signal mappings.
    Method tools report phases 6 to 8 as method side on API bindings until
    `allocatedTo` discharges all obligations.
    The pull-request Method Check evaluates phases 6 to 8 directly on the
    export.
13. **Signal mapping and VSS (phase 8, advisory).** Two advisory checks read
    the system-to-software signal-mapping control below. On an API revision
    binding they are method side while rule 12's are.
    - **Crossings.** A crossing is a physical element of the increment that
      realizes a logical element (`allocatedTo`) and has an information port.
      An information port has a directed feature from at least one of these
      sources:
      - the port itself, or its definition (a conjugated port `~P` reads `P`);
      - a feature that the port redefines or subsets;
      - a port that a connector connects it to.

      Any directed feature counts. The check reads structure, never names, so
      it cannot tell an information item from power or another physical flow.
      If a crossing carries power or another physical flow, give it a record
      with the `notApplicable` disposition. A physical element without an information port, or
      realizing no logical element, is no crossing and needs no record. A port
      cannot be read if its definition is missing from the revision. A port
      also cannot be read if it has no type, no feature, nothing it narrows,
      and no connected port. In either case, the result is indeterminate, not
      "no crossing". The result is also indeterminate if a port has no
      directed feature of its own while a revision connector cannot be read.
      In that case, its connected ports decide; an element without ports is
      unaffected.
    - **Mappings.** Each logical element that a crossing realizes has a
      system-to-software signal mapping. That mapping is an allocation typed
      `SystemToSoftwareSignalMappingCandidate`. It runs from the logical
      element to a realizing physical element of the increment, or to a port
      of that physical element. Write a port that the element has from its
      definition as a chain through the element (`<element>.<port>`). Because
      the definition's own port belongs to every usage, an allocation to it
      covers no crossing. A mapping counts only when a package of the
      increment owns it, as the `signalMappings` parameter counts it. A
      mapping in another package, or nested in a definition, is reported and
      does not count. Every `LogicalToSoftwareSignalMappingRecord` it owns
      states a disposition, an owner, and a next action. A `notApplicable`
      record also states why in `evidenceOrGap`.
    - **Unit.** The check counts one mapping per realized logical element. One
      mapping may cover the processes of that element's chain, and its
      contract fields name the further contracts. Whether each
      interface-bearing information item that enters a software contract has
      its record stays with review (see the review checklist).
    - **Semantic source.** Unless the item at the mapping's port is VSS-typed,
      each signal-mapping record states `semanticSource`. That field explains
      what the item is and why no VSS signal applies. An item at the port is
      VSS-typed when the port, or an item or attribute in it, is typed by a
      VSS signal. That signal comes from COVESA VSS or
      `DE4SDV_VSS_Extensions`, and its `@VssSignalMetadata` names its path.
      The check reads that metadata definition by identity, and no other
      metadata counts. The export loader binds it using the kernel-bindings
      file-mapped rule: metatype, declared name, and source document. VSS
      typing is read at a port, never at an element: a mapping to an element
      states the source in its records. It begins at phase 8: a phase 6 or
      phase 7 item stays technology-independent and is not typed with VSS
      (owner decision of 2026-11-04).
    - **Stated values.** A record member that still holds a remedy's
      placeholder (`<…>`), or only TBD, TBC or TODO, states nothing. Any
      other text counts as stated, and what it says is not judged.
    - **Left to review.** The checks have three limits:
      - If a logical element's mapping has a record for one item, the checks
        do not detect another item missing its own record.
      - The checks read an untyped port only through its connections.
      - The checks do not judge what a stated value says.

      A VSS path in a doc or a string is not VSS typing. If the pinned VSS
      snapshot lacks a signal, add that signal to `DE4SDV_VSS_Extensions` as a
      candidate. Whether an item is a vehicle signal stays the reviewer's
      judgment.
14. **Concerns (phase 1).** The increment has at least one concern not typed
    by `IncrementBoundaryConcern` or any specialization of it.
    **Owner-approved exit condition:** an increment-boundary concern alone is
    insufficient. It separates the work's phases, but it does not establish
    the concerns of the engineering scope. Boundary concerns may remain. A
    concern with no typing at all counts as non-boundary. Every concern,
    boundary or not, has a native stakeholder member. A viewpoint of an
    increment view frames each concern. That framing comes from the
    viewpoint's own frame or from a frame of its viewpoint definition. All
    three checks block. They establish only the presence and native
    relationships of declared concerns. They do not establish complete
    stakeholder or risk coverage, adequate viewpoint selection, or review
    acceptance. Shared artifacts may satisfy multiple phases; no separate
    Phase 1 package or completion flag is required. Type a concern by its SAF
    domain first, then by the question its SAF concern definition states. A
    question about a concrete platform, product, or component is a Physical
    Domain question. Words in a definition's name ("interface", "path") do not
    decide the domain. Rule 15's advisory domain check reads the result. The
    concerns are the concern usages the increment's packages own. The views of
    the increment are the view usages its packages own, nested packages
    included. These are the views of rule 15. A view that a part or another
    view owns is none of them. The concerns' stakeholders are the native
    `stakeholder` members of the concerns, the problem statement, and the
    needs. So no check counts stakeholder parts: such a part would only
    restate them (rule 11). A frame owned by a need or a requirement does not
    count (rule 3). Nor does a viewpoint of another view.
15. **Published views (phase 11, baseline).** The increment publishes at least
    one view (`publishedViews[1..*]`). A declared phase 11 without a view
    fails on population. Each view of the increment (rule 14) has a viewpoint
    of its own or of its definition. That viewpoint frames a concern through
    its own frame or a frame of its viewpoint definition. Each view, or a view
    it owns at any depth, exposes model content. A table or matrix view
    exposes through its row, column, and cell views. Both checks block and
    judge the model only. The pull request, its review, and the rendered
    diagrams are judged outside the model. CI checks the diagrams and each
    folder's `VIEWS.md`. CI also checks that each live increment view uses a
    viewpoint from the [views-per-phase list](#views-per-phase) for its phase.
    Review judges the rest.
    - **Visibility (advisory).** Each applicable phase with content has at
      least one of its elements in a view of the increment
      (`phaseContentPublished`). A phase's content consists of the subjects of
      checks about what the step produces (an `out` parameter). A phase
      without content, such as a phase 3 that records no feature-model delta,
      has nothing to show. A view shows itself, any member that a member
      expose names, and the members of a namespace that an expose names. When
      the expose is recursive, it shows those namespace members at any depth.
      Expose filters are not evaluated, and visibility is not review.
    - **Why advisory.** The owner decision of 2026-11-01 measures the rule
      against INC-AEBS-010 and INC-MW-011 before it blocks. Both have content
      that no view shows. INC-MW-011 fails it on phase 9: no view shows its
      configured product usage (its views expose the definition). INC-AEBS-010
      does not declare phase 11, so the check does not apply to it. Measured
      as if it did, no view shows any of its phase-0 framing records or its
      phase-10 verification cases. The rule stays advisory until the owner
      decides.
    - **Domain (advisory).** This check (`concernAnsweredInDomain`) applies to
      each concern typed by an SAF concern definition. A viewpoint of an
      increment view must frame that concern using an SAF viewpoint definition
      from the same SAF domain. Each definition in `SAF_Viewpoints`
      specializes the abstract definition of its domain, which is a row of the
      SAF grid. Examples are `PhysicalDomainConcern` and
      `PhysicalDomainViewpoint`, so the check reads the domain by identity.
      The check reports a concern framed only by a framing view or by
      viewpoints of other domains. In that case, either no view answers it
      yet, or it asks another domain's question under the wrong definition. A
      frame by a viewpoint of another domain beside an answering viewpoint is
      not refused. Framing, overview, and mapping views frame concerns that
      they do not answer. A concern typed by no SAF concern definition is
      outside the rule.
16. **Variability and the baseline decision (phases 9 and 11).** The
    kernel types what these steps declare (owner decisions of 2026-10-28
    and 2026-10-29), and all their checks block:
    - **Phase 9.** The increment declares at least one configured product
      (`configuredProducts[1..*]`, typed by `ProductLineConfiguredProduct`),
      and exactly one feature configuration configures each
      (`configuredByOneConfiguration`). The check applies the derivation rule
      of the ontology relationship `configuredBy`. A configuration configures
      a configured product through one of the product's effective part usages.
      That usage must be typed by the part definition of the configuration's
      product-model projection, or by a specialization of it. The effective
      usages are its own and the inherited ones that it does not redefine. A
      usage is typed by its own typing. A redefining usage without a type of
      its own keeps the type of the feature it redefines, transitively. This
      applies because the serializer writes no typing for it. A redefining
      usage whose own type falls in a projection lineage also keeps the
      projection type it redefines. A specialization is configured by the same
      configuration, so redefining into another configuration's projection
      counts both and fails. An own type outside every projection hides the
      projection it redefines. A general of a projection part definition, such
      as its owner, never counts. The configuration's
      `ProductModelProjectionName` annotation names that part definition. The
      derivation binds it by validated identity (metatype, name, generated
      document, and owner), never by name alone. No configuration, or more
      than one, fails. A configuration can configure more than one configured
      product.
    - **Phase 9, System 2.** A specialization that adds System 2
      instrumentation, such as INC-AEBS-010's test article, inherits the
      projection part. It counts for phase 9 of its own increment. It never
      becomes a member: membership is never inferred from specializing a
      member definition.
    - **Phase 9, boundaries.** The derivation reads the source documents
      and the external references of the export. An API listing carries
      neither. The ingestion importer records both in the revision binding
      (`export_documents`), from the export that its served-model record
      names. The API evaluation reads them from there, never from files at
      the server's checkout, and gives the export path's phase-9 result. A
      binding without them leaves the check `INDETERMINATE` with the
      method-side marker `evaluation-input:export-documents`. It is listed
      under `method_side_blockers`, never as `next` and never as authoring
      work, and the phase-9 exit stays `BLOCKED`. A record that does not
      list the served corpus is never read: the deployed runtime refuses
      that corpus, and every answer with it. The Method Check of a pull
      request evaluates the export of its head.
      `variationPoints[0..*]` and `physicalElements[0..*]` stay untyped and
      unchecked: a native variation point has no selector.
    - **Phase 11.** The increment has exactly one baseline decision, typed
      by `IncrementBaselineDecision`, and it states its disposition, a
      literal of `LifecycleDisposition` (`accepted`, `deferred`,
      `invalidated`). Each open gap (`IncrementGap`) states the
      disposition that the baseline decision gives it
      (`dispositionStated`). An increment without a gap has none to state.
      Each record states its own disposition through one feature redefining
      the kernel's `disposition` of a holder in its own type lineage. That
      feature carries exactly one value, a literal owned by
      `LifecycleDisposition` itself. A value that only a definition sets does
      not count, and neither does a literal of a specialization. The typing
      identifies the baseline decision, never a name: a `BL-` short name does
      not make one.
    - **Phase 11, resolved gaps.** The record of a resolved gap leaves the
      model, so every `IncrementGap` in scope is open. A disposition
      cannot say "resolved", and `invalidated` does not mean "fixed". A
      resolved gap whose record stays counts as open: without a
      disposition, it fails like any open gap. The baseline register and the status of an architecture
      decision record are repository text, which the evaluation does not
      read.
    - **Phase 0.** The baseline decision specializes the framing step's
      `IncrementLifecycleDecision`, but it is never the framing decision.
      The framing count leaves out its lineage by typing, through the
      validated kernel bindings, wherever it is declared.
    - **Left to review.** Whether the disposition is right, and how V&V
      evidence supports the baseline decision: the step declares no
      relationship to evidence.

[`DE4SDV_IncrementWorkflow`](../../textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml)
models this workflow in the style of the SYSMOD default process. The
`IncrementWorkflow` action has one step per phase in method order. Increment
framing always applies, and each later step is optional: it applies when the
increment charter lists the step's phase. Each step definition states its
phase question, its phase, and the artifacts it reads and produces as typed
parameters.

The checks of these rules are `MethodCheck` metadata inside the step
definitions, one check per rule clause, each about the step parameter it
constrains. The check identifier names the evaluation, an unknown identifier
fails closed, and `advisory = true` marks the advisory checks. Every step
carries checks; rule 16 gives those of phases 9 and 11. The physical-architecture
step also checks rule 13. The phase-2 checks of rule 9 are about the
operational context, the parameter through which they reach it. They read the
story's use cases from there. Rule 11 is a report over the whole scope, not a
check of one step. Declaring a check is not evaluating it, and no check
result is a conformance, acceptance, or certification claim.

## Workflow phases

| Phase | Question | SAF domain | Main outputs |
|---|---|---|---|
| 0. Increment framing | What are we changing or learning? | Architecture Management | increment charter, scope, assumptions |
| 1. Concern framing | Who cares and why? | Architecture Management / Operational | stakeholders, concerns, viewpoint selection |
| 2. Operational context | What happens in the world? | Operational | context, actors, scenarios, operational processes, operational states (when applicable) |
| 3. Capability / feature semantics | Which characteristics distinguish member products? | DE4SDV ontology | feature candidates: the feature-model delta |
| 4. Needs | What stakeholder needs exist and how will the needs be validated? | Operational | needs, sources, rationale, validation intent |
| 5. Requirements | What shall the system or product line do and how will those requirements be verified? | Conceptual | design input requirements, constraints, verification methods, success criteria, trace links |
| 6. Functional architecture | What functions, flows, states, and interfaces are needed? | Conceptual | functional breakdown, interfaces, behavior slices |
| 7. Logical architecture | What technology-independent logical elements realize the functions? | Conceptual | logical structure, exchanges, allocation/mapping |
| 8. Physical / software realization | What software, hardware, deployment, or tool elements realize the system design? | Physical | physical/software structure, interfaces, mappings, readiness probes when required |
| 9. Variability and configuration | How does this vary across member products or configurations? | DE4SDV product-line layer | variation points, feature configurations, configured products, applicability |
| 10. V&V and evidence | How will requirement satisfaction and stakeholder fitness-for-use be checked? | Architecture Management / Conceptual | verification cases, validation scenarios, evidence records, open gaps |
| 11. Baseline | What is accepted, deferred, or invalidated, and which published views show it? | Architecture Management | baseline decision and its disposition, open-gap dispositions, published views |

Items are typed with VSS only from phase 8 on (rule 13; owner decision of
2026-11-04). The functional and logical items of phases 6 and 7 stay
technology-independent. An item is typed with VSS where it enters a software
contract at a phase 8 port.

Phase 2 may also publish operational states when an increment specifies an
operating envelope such as an operational design domain (ODD). In GfSE SAF,
the Operational Domain is a domain (row) of the SAF grid covering the concept
phase. It covers mission, stakeholders and their needs, operational contexts,
capabilities, stories, states, and processes before a system solution is
chosen. In contrast, an ISO 34503 operational domain is the measurable
operating-environment and dynamic-element attribute space from which an ODD
selects the intended operating conditions. An increment may define
solution-independent operational states or operating-envelope transitions,
such as operation within the intended envelope, boundary exit, and assistance
unavailable. In that case, phase 2 may add an `OperationalStateViewpoint`
table alongside the context and story views. Internal system modes and
fail-closed monitor state machines belong to `SystemStateViewpoint` in phase
6. The existing phase 2 checks do not evaluate operational-state completeness
or ODD attribute coverage; review judges applicability and adequacy.
Increments that define no operational states keep the two phase 2 views
unchanged. The kernel's `SpecifyOperationalContext` states the same rule.

Phase 8 has two kinds of realization package.
Software realizations anchor roots of the increment's system of interest with `#PhysicalSoftwareRealization`.
E/E realizations anchor System 1 roots with `#PhysicalEERealization`.
Hosts that are not part of the increment's system of interest stay outside anchored roots.
In SAF, physical structure covers hardware, software, and mechanical elements within one physical domain.
Both kinds divide Phase 8 content within that domain and use the Phase 8 views below.
Each vehicle compute node specializes `ComputeNode` and composes inside an anchored `#PhysicalEERealization` root once.
Software realizations import the compute node to reference it and never declare it again.
Assigning software to a compute node uses `SoftwareToNodeAssignment` from a `#PhysicalSoftwareRealization` part to an E/E `ComputeNode`.
`SoftwareToNodeAssignment` records structural placement only and claims no deployment, execution, or runtime behavior (`deployedTo` stays retired).
Phase 8 allocation checks discover System 1 physical elements structurally from both anchor kinds and from in-scope allocation targets.
Compute-node checks require each System 1 `ComputeNode` to compose once inside `#PhysicalEERealization` (never `#PhysicalSoftwareRealization`) and validate each `SoftwareToNodeAssignment`.
Advisory checks report physical parts without allocation, infrastructure typing, assignment, System 1 connections, or requirement links, plus compute-node software assignments.
An increment without E/E topology declares only a `#PhysicalSoftwareRealization` root.
No kind exists for mechanical elements until an increment has them inside its boundary (owner decision of 2026-11-19).
The kernel's `DefinePhysicalRealization` states the same rule.

Every new or open phase 10 package publishes a
`VerificationCaseDefinitionViewpoint` table alongside
`ArgumentationAssuranceViewpoint` (owner decision of 2026-12-06). The table
uses `TVD::TableView` filtered to `SysML::VerificationCaseUsage` with seven
columns: `ID`, `Case`, `Verifies`, `Method`, `Scenarios`, `Criteria`, and
`Status`. `ID` and `Case` read `declaredShortName` and `declaredName`. The
five structured columns read `verifiedRequirement`, `verificationMethod`,
`verificationScenarios`, `verificationCriteria`, and `verificationStatus` via
`CT::attributeValue`. `verifiedRequirement` lists the comma-separated short
names of the requirements verified in the case's `objective`. Pre-existing
merged phase 10 baselines stay unchanged. The existing phase 10 model checks
do not evaluate table completeness; repository tests check table schema and
verify-target parity. The kernel's `PlanVerificationAndEvidence` states the
same rule.

### Views per phase

Each phase publishes one view per SAF question it answers, never two forms of
the same elements (owner decision of 2026-11-04). The views of an increment
are the ones this list names. Framing and the concerns live in one view. The
context, the boundary, and the story are drawn once, in phase 2, and
traceability is a matrix. The forms are the ones the licensed renderer has
drawn for a merged or validated view. Prove any new kind of diagram with one
render before it becomes the form of a view. A table or matrix stands in only
for a relation no proven form shows. A hand-drawn or proprietary-tool diagram
is not a deliverable: it cannot be regenerated and byte-compared in CI.

- **Phases 0 and 1** — one view, a tree: `IncrementFramingViewpoint`
  (DE4SDV), framing every concern of the increment.
- **Phase 2** — two trees, plus one table when the increment defines
  operational states or operating-envelope transitions.
  `OperationalContextDefinitionViewpoint` draws the boundary too, so there is
  no System Context Definition view. `OperationalStoryViewpoint` is the second
  tree. `OperationalStateViewpoint` is a table of operational states,
  permitted operational processes, and resulting states.
- **Phase 3** — one table, or none when the feature-model delta is empty:
  `ProductLineClassificationViewpoint` (DE4SDV).
- **Phase 4** — one table: `StakeholderRequirementDefinitionViewpoint`, the
  needs with their validation intent.
- **Phase 5** — one table: `SystemRequirementDefinitionViewpoint`, the
  requirements with their verification method and success criteria.
- **Phase 6** — five views. `SystemFunctionalBreakdownStructureViewpoint` is a
  tree. `SystemProcessViewpoint` is an action flow showing context parts as
  lanes of the functions they perform, with exchanges. It answers System
  Context Exchange. `SystemStateViewpoint` is a table of the modes and the
  functions that depend on them. `SystemInterfaceDefinitionViewpoint` is a
  tree of the boundary's port definitions with their items.
  `SystemRequirementTraceabilityViewpoint` is a matrix of requirement by
  function.
- **Phase 7** — two views, plus one when an exchange carries a requirement.
  `SystemStructureDefinitionViewpoint` is a tree.
  `SystemFunctionMappingViewpoint` is a matrix of function by logical element.
  `SystemInternalExchangeViewpoint` is an interconnection of the exchange a
  requirement constrains.
- **Phase 8** — two views, plus one when the platform path is the claim.
  `PhysicalStructureDefinitionViewpoint` is a tree.
  `PhysicalLogicalMappingViewpoint` is a matrix of logical element by physical
  element. `PhysicalInternalExchangeViewpoint` is an interconnection of the
  path the increment claims, as INC-MW-011 does.
- **Phase 9** — two trees: `ProductLineConfigurationViewpoint` (DE4SDV);
  `ProductModelAssemblyViewpoint` (DE4SDV).
- **Phase 10** — two views. `VerificationCaseDefinitionViewpoint` (DE4SDV) is
  a table of verification cases, verified requirements, methods, scenarios,
  criteria, and status. `ArgumentationAssuranceViewpoint` is a tree of claims,
  cases, evidence, and counterclaims.
- **Phase 11** — no view: the baseline decision and the dispositions are
  gated (rule 16), not drawn.

About eighteen views for an increment that walks every phase, each answering
a different question. Phase 6 carries five because functions, exchanges, modes
and interfaces all first appear there. A table split in two for column width
(needs and their planned reviews) is not a second question. The views that the
merged increments published before this list are left as they are: retyping
them would reopen accepted phases for a method tidy-up.
`tests/test_views_per_phase.py` reads this list and fails a live increment
view if its viewpoint is not listed for its phase. Earlier views remain pinned
as known deviations. It reads the viewpoint only: whether a view shows the
right content, and whether a phase published every view the list names, stays
with review.

An increment ends at its baseline decision. Rework iterates the same
increment; a new increment starts only from a new engineering question, at
phase 0. There is no "next slice" step and no loop from the baseline back to
framing (owner decision of 2026-11-01). The same decision retired the
publication phase: its view checks moved into the baseline phase, which is
phase 11, so the workflow has 12 phases. Records written before name the
publication phase 11 and the baseline phase 12, and their identifiers keep
that numbering (`BL-MW-010-P12`, `BL-MW-011-P12`).

`System architecture` is the umbrella for the architecture of the system and
its coordinated views; it is not the name of Phase 7. Phases 6 through 8
elaborate functional architecture, logical architecture, and physical/software
realization artifacts. SAF's current `System*` names are viewpoint names in the
Conceptual Domain, not a replacement name for the logical-architecture artifact.

## Cross-phase system-to-software signal mapping control

Whenever a logical or semantic information item crosses into a concrete
software, service, topic, API, or physical interface, create an explicit
system-to-software signal mapping. This is a recurring control applied at each
applicable boundary, variant, and contract revision. It is not a new lifecycle
phase, and it is not limited to VSS or VSIDL.

The mapping is required for interface-bearing information items, not for every
internal calculation, which needs no record. Rule 13 states which elements are
crossings. A crossing whose item crosses no software contract gets a record with
the `notApplicable` disposition, and its `evidenceOrGap` says why. If the
downstream contract is not pinned, record a candidate or deferred mapping and
its gap rather than treating the signal as unmapped.

A mapping is an allocation typed `SystemToSoftwareSignalMappingCandidate` from
the logical element to the port where its item enters the software contract,
owning one `LogicalToSoftwareSignalMappingRecord`. Together they identify:

- the stable mapping ID: the record's short name (`<'MAP-…'>`);
- the qualified logical or semantic source: the mapping's source end, and the
  VSS typing of the item at its target. A vehicle signal is typed with COVESA
  VSS or `DE4SDV_VSS_Extensions`. For an item that is no vehicle signal, the
  record's `semanticSource` states what it is.
- the software contract identity, in `softwareContractArtifact`,
  `softwareContractMessage` and `softwareContractField`: service, API or topic,
  message, field, and source artifact and revision, each marked exact or
  candidate;
- the physical or software adapter endpoints and direction: the mapping's
  target end, its typed ports, its directed items, and the connections. The
  contract fields list any further contracts of the same item.
- datatype, unit, timing and freshness, quality, availability, and state
  semantics that matter at the boundary (`dataTypeAndUnit`,
  `timingQualityAndState`);
- the pass-through, unit conversion, derivation, filtering, or state rule
  (`transformationRule`);
- the disposition, owner and next action (`disposition`, `owner`,
  `nextAction`), and the open gap and the verification or evidence record that
  can demonstrate the mapping (`evidenceOrGap`).

SysML owns the semantic endpoints, typed ports/items, and trace relationships.
A machine-readable control artifact may carry exact contract fields and
status. `.proto`, `.vsidl`, generated bindings, implementation code, tests,
and runtime observations remain authoritative in their respective external
artifacts. A mapping is not a runtime-interoperability claim.

The physical/software realization exit rule asks that every applicable crossing
has a `mapped`, `candidate`, `deferred`, or `notApplicable` disposition with an
owner and next action. A generic dependency, same-name element, or port
allocation cannot substitute for the mapping. The Method Check evaluates rule
13 as advisory and never closes or blocks a phase exit. It reports any
crossing without a mapping whose records are complete. It also reports any
mapping with a record that neither states its source nor maps a VSS-typed
item. It counts one mapping per realized logical element; whether every item
has its record, and whether the records are right, stays with the review.

## Realization-readiness control

Phase 8 uses a realization-readiness probe when the candidate
physical/software realization depends on an enabling system. Examples include
a build host, toolchain, hypervisor, runtime, simulator, or verification
environment. This is a cross-phase control, not an additional lifecycle phase.

Run the probe before expensive source synchronization, build, deployment, or
runtime evidence collection. Record:

- the realization question and candidate enabling system;
- the required resource, operating-system, toolchain, and runtime capabilities;
- the evidence status and retained observations;
- affected SysML constraints, assumptions, allocations, or gaps; and
- the disposition: proceed, re-scope, or defer.

A successful readiness probe establishes only that the enabling system passed
the stated gate. It does not prove target-runtime interoperability, product
acceptance, safety, certification, or production readiness.

## Increment sizes

Use the smallest size that produces useful evidence:

| Size | Meaning | Typical artifacts |
|---|---|---|
| XS | one correction or trace link | one file/snippet, short rationale |
| S | one feature/scenario/context slice | charter + one or two model/docs artifacts |
| M | cross-viewpoint increment | context + requirements + architecture + evidence links |
| L | end-to-end feature baseline | multiple views, model packages, evidence, generated artifacts |

Default to **S** until the method proves stable.

## Lifecycle decision framing

Every increment should state the lifecycle decision it supports. Examples:

- accept a stakeholder need as in scope,
- approve a requirement as a design input,
- select or defer a product-line feature,
- accept an architecture allocation,
- accept a verification result as evidence,
- baseline or reject a generated view/model artifact.

This keeps the method from producing decorative diagrams with no decision value.

## Required trace chain

Every substantial increment should try to establish this chain, even if some links are draft:

```text
Stakeholder concern
  -> Need (provenance: stakeholder, source, rationale; not framing or derivation)
  -> Requirement / constraint
  -> Feature, for a varying requirement only (a core requirement has none)
  -> Architecture element / function / interface
  -> System-to-software signal mapping (when a boundary is crossed)
  -> Physical/software realization or configuration
  -> Verification case and validation scenario
  -> Success criteria stated on the requirement
  -> Evidence artifact and evidence status
  -> Baseline or release decision
```

If a link is intentionally missing, record the gap instead of hiding it.

### Trace links live in SysML, not in pilot YAML

The increment model files express the trace chain as SysML `dependency`
usages. Each phase traces to the prior phase's accepted elements and to source
part definitions. Pilot YAML files carry framing metadata only — their
`trace_ids` list is an index of the SysML dependency usage names, never a
second trace artifact. Provenance for external sources (repository, revision,
path) lives in the source part definition's `doc` block in the model.

Consequences:

- A new increment phase adds its `dependency` usages in the corresponding
  `.sysml` file, not a `source_alignment` block in YAML.
- Renaming or deleting a dependency requires updating the referencing
  `trace_ids` index — the YAML must never describe a trace the model does not
  declare.
- Cross-increment baselines target the prior phase's accepted elements by
  qualified name, not by copying the prior artifact. For example, write
  `dependency requirementNeedsTrace from ...reqProvideMiddlewareSignalAccess
  to ...needMiddlewareIntegration`.

## Needs, requirements, verification, and validation

Do not collapse these into one list. DE4SDV increments must keep the distinctions explicit:

| Concept | DE4SDV meaning | Typical question |
|---|---|---|
| Need | stakeholder problem-space intent | Is this what the stakeholder needs in context? |
| Requirement | verifiable design-input obligation or constraint | Can the system/design satisfy this? |
| Verification case | planned or executed check of requirement satisfaction | Did we build/specify it right? |
| Validation scenario | check of stakeholder fitness-for-use in context | Did we address the real need? |
| Success criteria | observable conditions, stated on a requirement, under which verification shows it is met | What result shows the requirement is met? |
| Evidence artifact | reviewable result supporting a decision | What can reviewers inspect? |
| Gap | known missing link, uncertainty, or unproven claim | What must not be treated as complete yet? |

For early increments, a planned verification/validation record is acceptable. Hiding that it is only planned is not.

## Feature/common-capability rule

A characteristic is a DE4SDV **feature** only when it distinguishes at least one member product from another member product in the product line. What all member products have is common, not a feature.

Phase 3 records only the feature-model delta (rule 10): the feature candidates the increment adds. Core elements are common by default and get no record. For example, an AEBS increment would:

- record VRU detection support as a feature candidate if only selected variants provide it,
- record performance level or sensor package as feature candidates if they differ between member products; phase 9 turns them into variation points,
- record nothing for baseline forward collision risk mitigation, which every member product has.

## Evidence status vocabulary

Use explicit evidence status values:

| Status | Meaning |
|---|---|
| `draft` | proposed and not reviewed |
| `planned` | intended but not executed |
| `simulated` | produced by simulation under stated assumptions |
| `tested` | produced by an executed test under stated conditions |
| `inspected` | reviewed by inspection/checklist |
| `analyzed` | supported by analysis/model calculation |
| `accepted` | accepted for the stated baseline or decision |
| `rejected` | reviewed and not accepted |
| `gap` | deliberately recorded missing evidence or trace link |

Avoid `certified`, `compliant`, or `approved` unless the responsible authority and scope are explicit.

## Review questions

Each increment PR should answer:

- What engineering question does this increment answer?
- Which SAF viewpoints were selected and why?
- Which stakeholder concerns are addressed?
- What is explicitly out of scope?
- Are needs separated from requirements?
- Does phase 3 record only the feature candidates the increment adds?
- Does every element earn its place: a gate, a consumer, or a decision, assumption or gap that a later phase acts on?
- What trace links exist and what gaps remain?
- What verification method, success criteria, validation scenario, and evidence status are recorded?
- Are compliance/certification claims avoided or clearly marked as not yet established?

## Publication rule

Generated views, reports, and model snapshots are publication artifacts. They are not automatically evidence of correctness. Each artifact must have enough metadata to show:

- source model or source document,
- generation command or manual source,
- date or baseline reference,
- known limitations,
- reviewer expectations.

## Living shared assets, continuous checks, and SE-to-PM readiness (ADR 0029)

Follow-up engineering work evolves living 150% shared assets under
`textual-notation-of-model/packages/shared-assets/<domain>/` instead of cloning
frozen per-increment files. During Stage 4 consolidation, `scripts/method_check.py`
runs in controlled dual mode. It evaluates living `shared-assets/` domains,
product models, and remaining legacy `packages/features/` charters together.
Stage 5 retires legacy increment-charter mode once `packages/features/` is empty.

### Living-model and PLEML checks

Continuous conformance retains engineering Phases 1 to 10 and View Publication
(`DE4SDV_IncrementWorkflow::LivingModelWorkflow`). It drops charter-only Phase 0
framing checks and model-resident baseline decisions for living domains. Living
assumptions (`IncrementAssumption`), open gaps (`IncrementGap`), and stakeholder
concerns stay inside their owning `shared-assets/<domain>/` package.

`DE4SDV_IncrementWorkflow::ValidateProductModel` adds three model-resident
`#MethodCheck` rules:

- `featureBindingIntegrity`: every PLEML `#FeatureBinding` and DE4SDV
  `#DerivedVariantBinding` resolves to valid endpoints. Each shared-asset
  element carries at most one binding link ([ADR 0027](../../docs/architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md)).
- `productModelFcfgbParity`: every product model under
  `model-based-product-line-engineering/product-models/` binds to one valid
  `#featureConfiguration` via `@PLEML::FCFGB` (or Stage 4 transitional
  projection parity) and matches its committed receipt.
- `system2Isolation`: System 2 feature models
  (`engineering_execution_environments.sysml`) and verification assets stay
  isolated from System 1 feature trees and shared-asset realization roots.

### GitHub `INC-*` work-package template

Track active engineering increments in GitHub Issues and Milestones using
[engineering-increment.yml](../../.github/ISSUE_TEMPLATE/engineering-increment.yml).
Every `INC-*` work package states:

- **Increment ID and owner:** registered `INC-<SUBJECT>-<SEQ>` identifier and
  project-board fields (`Increment`, `Gate`, `Start date`, `Target date`).
- **Engineering question:** the single question or decision the increment
  answers.
- **In scope and out of scope:** explicit scope boundaries and deferred work.
- **Variability impact:** whether the work adds PLEML features, modifies
  variation points, or touches common core only.
- **Target `shared-assets/` paths:** exact living domain packages and test
  suites the increment updates.
- **Exit criteria:** required SysML checks, verification cases, diagrams, and
  review evidence.

### Baseline closure format

Record every closed engineering baseline outside live SysML roots under
[configuration-management/README.md](../../configuration-management/README.md)
(`configuration-management/baselines/`):

1. Cut an immutable annotated Git tag (`baseline/BL-*` or
   `baseline/<milestone>`) on the exact merged commit.
2. Add a concise Markdown record `configuration-management/baselines/BL-*.md`
   naming the tag, commit SHA, scope, retained evidence manifest paths, and open
   gaps.
3. Keep runtime verification verdicts permanently bound to their executed
   commit SHA. Refactored models record inspection-based refactor equivalence
   and make zero fresh runtime claims until re-verified.

### Product-centric SE-to-PM readiness contract

The Semantic MCP exposes read-only engineering readiness at the bound revision
without storing live PM status inside SysML:

- `domain_status(domain?, phase?)`: lists every living `shared-assets/` domain
  or reports one domain's per-phase readiness, living assumptions, open gaps,
  and verification coverage.
- `product_status(product?)`: lists every configured product model or reports
  one product's configuration validity, governed portfolio admission,
  `@PLEML::FCFGB` binding mode, PLEML check verdicts, and active verification
  coverage.
- `method_gaps(domain? | product? | increment?, phase?)` and
  `next_obligation(domain? | product? | increment?, phase?)`: report blocking
  gaps and the next actionable gate for a living domain, a product model, or a
  legacy transition increment.

Program-management tools read these read-only outputs alongside GitHub Issues
and Milestones. They never duplicate work-package state back into SysML.

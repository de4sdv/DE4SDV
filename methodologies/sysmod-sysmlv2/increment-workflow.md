# Generic Increment Workflow

This workflow turns the SYSMOD/SysML v2 method reference into a repeatable DE4SDV contribution pattern. Under [ADR 0029](../../docs/architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md), active work packages live in GitHub while living 150% shared assets evolve in place under `textual-notation-of-model/packages/shared-assets/`.

## Purpose

Each increment answers one engineering question and leaves behind reviewable artifacts. The workflow separates program management, architecture views, living shared assets, product-line variability, and configuration management:

```text
GitHub Issues / Milestones  -> active INC-* work package (framing, scope, exit criteria)
SAF viewpoints              -> what concerns and views must be addressed
SYSMOD / DE4SDV workflow    -> living shared-asset engineering (Phases 1 to 10 + View Publication)
PLEML feature models        -> variation in space, bindings, and unified product models
DE4SDV ontology             -> what concepts and trace links mean
SysML v2 / Markdown         -> reviewable expression of living shared assets and rationale
Configuration Management    -> closed baselines (configuration-management/baselines/ + Git tags)
```

## Increment entry criteria

Before starting an increment, define:

- increment identifier (`INC-<SUBJECT>-<SEQ>`) and owner,
- engineering question or lifecycle decision,
- in-scope and out-of-scope boundaries,
- PLEML variability impact (common core vs feature or product-model change),
- target living `shared-assets/` paths and benches,
- stakeholder concerns and selected SAF viewpoints,
- expected verification and review evidence for the PR.

If these cannot be stated, the increment is not ready.

### Starting an engineering increment (ADR 0029)

Active increment framing lives in GitHub, not in SysML boilerplate:

- **Active work package (GitHub, outside SysML):** Open a GitHub Issue using [engineering-increment.yml](../../.github/ISSUE_TEMPLATE/engineering-increment.yml). Record the registered `INC-<SUBJECT>-<SEQ>` identifier from [naming conventions](../../docs/naming/naming-conventions.md), engineering question, scope, out-of-scope items, variability impact, target paths, and exit criteria. Track schedule and gates on the GitHub project board (`Increment`, `Gate`, `Start date`, `Target date`). Do not author SysML `EngineeringIncrement`, `IncrementCharter`, `ProblemStatement`, `OutOfScopeItem`, or `IncrementBaselineDecision` records.
- **Living shared assets (`shared-assets/<domain>/`):** Evolve living 150% domain packages in place under `textual-notation-of-model/packages/shared-assets/<domain>/`, with one top-level package per file. Never clone a subsystem into a second prefixed increment package. Keep living assumptions (`IncrementAssumption`), open gaps (`IncrementGap`), and ISO/IEC/IEEE 42010 stakeholder concerns inside their owning domain package.
- **Continuous evaluation scope:** `scripts/method_check.py` and the Semantic MCP (`domain_status`, `product_status`, `method_gaps`, `next_obligation`) evaluate every `shared-assets/<domain>/` domain and every product model under `model-based-product-line-engineering/product-models/` continuously. No increment charter or `expectedArtifacts` list is required.
- **PLEML bindings:** Put `#FeatureBinding` and `#DerivedVariantBinding` links in `model-based-product-line-engineering/feature-models/`, never inside `shared-assets/`.
- **Published views:** The licensed export loads every `.sysml` file automatically. When a folder declares views, commit its `VIEWS.md` (`python scripts/generate_view_index.py <folder>`) and the rendered SVGs from the `syside-diagrams` CI artifact.

### Legacy charter-scoped slices (`packages/features/`, transitional)

Unmigrated slices under `textual-notation-of-model/packages/features/<area>/` remain evaluated in dual mode through their existing `EngineeringIncrement` short name, `IncrementCharter`, `expectedArtifacts`, and `systemOfInterest` references. New engineering work must not add charters or files under `packages/features/`. Once those slices move into `packages/shared-assets/`, legacy charter mode retires completely.

### Method rules and the increment workflow model

These method rules govern living shared-asset domains (`LivingModelWorkflow`) and product models (`ValidateProductModel`):

1. **Work package and living governance (ADR 0029).** Track active `INC-*` framing in GitHub Issues ([engineering-increment.yml](../../.github/ISSUE_TEMPLATE/engineering-increment.yml)), never as SysML charters. Keep `IncrementAssumption`, `IncrementGap`, and stakeholder concerns inside `shared-assets/<domain>/`. Unmigrated `packages/features/` slices keep legacy Phase 0 charters until migrated.
2. **Needs.** Each need owns a `require constraint` statement of its own. A
   constraint inherited from its definition does not count. Each need has at
   least one stakeholder and at least one planned validation scenario. It also
   carries an ODE4HERA source and rationale. A need's stakeholders are the
   parties whose interest it states. A role that only reviews, verifies, or
   approves the need does not hold it. Its subject is the domain or increment
   system of interest, never an increment usage (advisory).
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
   verification method from the standard kinds. Its subject is the domain or
   increment system of interest, never an increment usage (advisory). Requirements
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
     pair. This is the owner's decision of 2026-11-15. One `#DerivedVariantBinding`
     link of `DE4SDV_ProductLineDerivation` names that derived variant, and the
     variant names every premise of the rule that derives it. The pair form
     serves only an element whose subject carries neither premise.
   - **One link.** An element carries at most one link, and two links on one
     element are not read as both. A combination that neither form covers
     goes to the owner before it is modeled.
   - **Core.** A requirement whose subject has no link, and that has none of
     its own, is core: common to every member product. Until product-line
     bindings and receipts exist for a living domain, record deferred variant
     applicability as a deferred `IncrementGap`. Keep the `require` reference
     optional (`[0..1]`). This keeps the pending obligation visible without
     creating a second variability authority.
   - **Reader.** The
     [PLEML configuration evaluator](../../docs/product-line-engineering/pleml-configuration-evaluation.md)
     reads both `#FeatureBinding` and `#DerivedVariantBinding`, and each
     configuration's receipt lists active requirements and verification cases
     ([ADR 0027](../../docs/architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md)).
   - **Legacy transition.** For unmigrated legacy `packages/features/` slices
     whose existing links have not moved into `feature-models/` yet, the
     dependency form governs. New living `shared-assets/` work uses
     `#FeatureBinding` and `#DerivedVariantBinding` in `feature-models/`.
   - **Dependency form (legacy slices only).** A dependency of the requirement or of its system of
     interest names a feature. Its target is the feature, a variant bound to
     or derived from that feature, or that variant's definition. Typing the
     system of interest by such a definition also names that feature. A
     definition names a feature only when it types no other bound or derived
     variant. A derived variant names every premise of the rule that derives
     it. Declare these dependencies with the requirement or its system of
     interest, outside the feature-model and configuration documents. Several
     of them name all their features. No check reads them.
6. **Verification.** Each verification case verifies at least one requirement
   of the domain or increment. Every in-scope requirement is verified by at
   least one verification case.
7. **Advisory, not blocking.** These checks are advisory and never block:
   - a requirement's success criteria;
   - an evidence record or status;
   - needs and requirements taking the system of interest as subject;
   - legacy charter `expectedArtifacts` naming every package with increment content;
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
   (`actor a = <part>;`). The vehicle-target story in
   `shared-assets/adas-ad/aebs_operational_context.sysml` binds the vehicle
   and all three actors to one context. The visualization test system has
   its own reviewer and evidence baseline. INC-MW-011's two-domain
   story (consolidated into `shared-assets/platform-software/platform_software_operational_context.sysml`;
   historical slice at `baseline/pre-mbple-consolidation-2026-12`) binds every
   use case to the parts of its `SystemContext`.
   - **Checks (blocking).** A domain or increment has a `SystemContext`
     usage whose part redefines `systemOfInterest`. In living domains, that
     redefinition establishes the system of interest; in legacy increments, it
     matches the charter. Each use case owned at any depth binds its subject to
     that part. Each actor of each use case binds to a context part around that
     part, not inside it. A part the context's own definition declares counts.
     The generic slots of the kernel's `SystemContext` (`actors`) do not: they
     are no part of the context. An `include use case` is no use case of its
     own. Without a use case at any depth, the story checks are not applicable.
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
    The last feature of a chain (`a.b`) identifies the end. Keep the path
    to check the assignment in its actual context.
    Plain dependencies do not count; checks report them as near misses.
    Non-kernel allocations in scope outside approved end pairs also appear
    in uncovered-element gaps and fail the blocking allocation check.
    If any allocation is unreadable, checks report unreadable rather than a
    missing trace.
    Phase 6 discovers functions structurally as leaf actions
    performed or owned by the system of interest.
    The system can perform or own them itself, through a composite part, or
    through a specialized definition.
    An allocation adds a function only within that same system-of-interest
    boundary.
    Phase 7 discovers logical elements as leaf composite parts under
    `#LogicalArchitecture` roots and allocation targets.
    **Responsibility-driven recursive allocation.** During logical design,
    identify the part that owes the result. Review its interfaces, decisions
    and coordination duties. Containment alone does not assign responsibility.
    On each integration path, allocate to the nearest responsible part.
    For each intermediate grouping, put one `ref part` on that allocation.
    Reference the exact path from the root to the grouping. A grouping
    cannot take the same responsibility on that path.

    For a decomposed responsibility, apply a binary `allocation def` to
    the actual function and subsystem. Its nested allocations start at the
    ordered ends. Cover every leaf subaction. Repeat at each subordinate
    responsibility boundary. Do not copy functions to match a grouping.

    Check each local use of an external decomposition, not its supplier's
    leaves. Also check each local use of a flow that an in-scope allocation
    definition refines. Keep local leaf checks. A definition alone gives no
    coverage. An assignment for another usage or configuration does not count.
    A missing or conflicting assignment fails. An unresolved path gives
    `INDETERMINATE`. The subsystem assignment adds no physical obligation.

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
    Phase 1 package or completion flag is required. Start with the stakeholder's
    question. Select the SAF concern definition that expresses it. Its
    specialization identifies the domain. A component can have a specified
    boundary (Conceptual) and realized interfaces (Physical). Neither its name
    nor its position in a parts tree determines the domain. Rule 15's advisory
    domain check reads the result. The
    concerns are the concern usages the increment's packages own. The views of
    the increment are the view usages its packages own, nested packages
    included. These are the views of rule 15. A view that a part or another
    view owns is none of them. The concerns' stakeholders are the native
    `stakeholder` members of the concerns, the problem statement, and the
    needs. So no check counts stakeholder parts: such a part would only
    restate them (rule 11). A frame owned by a need or a requirement does not
    count (rule 3). Nor does a viewpoint of another view.
15. **Published views (`PublishViews`; legacy Phase 11).** Living domains
    publish views continuously without a model-resident baseline decision. Each view
    of the domain or increment (rule 14) has a viewpoint of its own or of its
    definition. That viewpoint frames a concern through its own frame or a frame of
    its viewpoint definition. Each view, or a view it owns at any depth, exposes
    model content. A table or matrix view exposes through its row, column, and cell
    views. Both checks block and judge the model only. The pull request, its review,
    and the rendered diagrams are judged outside the model. CI checks the diagrams
    and each folder's `VIEWS.md`. CI also checks that each view uses a viewpoint
    from the [views-per-phase list](#views-per-phase) for its phase. For the
    [context, story and state conventions](saf-viewpoint-map.md#choosing-a-context-view),
    CI checks the primary concern that the nested viewpoint frames directly.
    A domain match alone cannot distinguish a story from its context. Legacy
    `packages/features/` increments declaring Phase 11 still require
    `publishedViews[1..*]`. Review judges the rest.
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
      not refused. A framing, overview or mapping viewpoint can also frame
      a concern that another view answers. A concern typed by no SAF concern definition is
      outside the rule.
16. **Variability and legacy baseline decisions.**
    The kernel types these steps (owner decisions of 2026-10-28 and 2026-10-29).
    All checks here block. Living domains follow Rule 17 and close baselines in
    `configuration-management/baselines/` with Git tags. Legacy Phase 11
    bullets below apply only to unmigrated `packages/features/` slices:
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
    - **Legacy Phase 11 (`packages/features/` only).** Unmigrated legacy slices
      declare one `IncrementBaselineDecision` with a `LifecycleDisposition`
      (`accepted`, `deferred`, `invalidated`). Each open `IncrementGap` in that
      slice states its disposition (`dispositionStated`). Living
      `shared-assets/` domains close baselines in
      `configuration-management/baselines/` and Git tags instead.
    - **Legacy Phase 11, resolved gaps (`packages/features/` only).** The record
      of a resolved gap leaves the model, so every `IncrementGap` in scope is
      open. A disposition cannot say "resolved", and `invalidated` does not mean
      "fixed".
    - **Legacy Phase 0 (`packages/features/` only).** The baseline decision
      specializes `IncrementLifecycleDecision`, never the framing decision. The
      framing count excludes its lineage through validated kernel bindings.
    - **Left to review.** Whether the disposition is right, and how V&V
      evidence supports the baseline decision: the step declares no
      relationship to evidence.

17. **PLEML bindings, product models, and System 2 isolation.**
    Every `#FeatureBinding` and `#DerivedVariantBinding` resolves cleanly with
    at most one link per element (`featureBindingIntegrity`). Every product
    model in `product-models/` binds one valid `#featureConfiguration` and
    matches its committed receipt (`productModelFcfgbParity`). System 2 feature
    models and verification benches stay isolated from System 1 models
    (`system2Isolation`). Shared assets do not import feature models
    (`sharedAssetsFreeOfFeatureModelImports`).
18. **Upward architecture consolidation review.**
    Before closing each increment, review each affected path upwards
    until no further impact remains. The review is mandatory. Moving responsibility is not.
    Start at the changed responsibility. Compare its siblings at the next
    enclosing level. Repeat if a decision, interface or constraint reaches
    another boundary. Check which functions can coexist in each affected
    configuration. Include existing functions, not only the increment's changes.

    - Do functions repeat work or consume the same information? Consider
      a shared provider. Check timing, independence and failure isolation.
    - Can requests compete? Identify who can arbitrate them. Check the
      required result, interfaces and decision authority under rule 12.
    - Keep local decisions that still belong there. Assign only the common
      result to its responsible part. Containment alone gives no authority.

    Record the decision and rationale in the baseline record. State the
    scope, path and reason to stop. If nothing changes, explain why.
    If the choice remains open, name a deferred gap. If ownership changes,
    update the allocations, interfaces, traces and affected verification
    cases. Recheck the affected configurations. Keep past evidence on its
    original revision.

    The agent proposes candidates. The engineer decides. Method Check
    reports split functions and shared parts on resolved rule 12 paths.
    These prompts cover contextual assignments, not all direct pairs,
    shared inputs or competing requests. Review the latter even without
    a prompt. A split can be intentional: AEBS separates the braking
    decision from coordination. Neither task moves to ADAS by default.

[`DE4SDV_IncrementWorkflow`](../../textual-notation-of-model/packages/methods/de4sdv/de4sdv_increment_workflow.sysml)
models the living workflow (`LivingModelWorkflow`) across engineering Phases 1 to 10, PLEML product-model validation (`ValidateProductModel`), and View Publication (`PublishViews`). Legacy `IncrementWorkflow` remains alongside it in dual mode for unmigrated `packages/features/` slices only. Each step definition states its phase question, its phase, and the artifacts it reads and produces as typed parameters.

Model checks use `MethodCheck` metadata inside the step definitions. Each check names the step parameter it constrains. The check identifier names the evaluation, an unknown identifier fails closed, and `advisory = true` marks the advisory checks. Rule 18 also checks external closure records, not a phase parameter. Declaring a check is not evaluating it, and no check result is a conformance, acceptance, or certification claim.

## Workflow phases

Under [ADR 0029](../../docs/architecture-decisions/0029-adopt-living-shared-assets-and-full-pleml-mbple.md), work-package framing and baseline closure live outside SysML and outside SAF architecture domains:

| Activity | Home (ADR 0029) | Outputs |
|---|---|---|
| Active work-package framing (`INC-*`) | GitHub Issues and Milestones ([engineering-increment.yml](../../.github/ISSUE_TEMPLATE/engineering-increment.yml)) | increment ID, engineering question, scope, out-of-scope, variability impact, target `shared-assets/` paths, exit criteria |
| Baseline closure (`BL-*`) | Configuration Management ([configuration-management/README.md](../../configuration-management/README.md)) | `configuration-management/baselines/bl-*.md`, immutable Git tag `baseline/BL-*`, external evidence manifest pointers |

Review each statement before moving it to `shared-assets/`. **Would it
still describe the system or limit the evidence if the work package
disappeared?** Keep the system boundary, stakeholder
concerns, technical assumptions and open gaps. Put assumptions that apply
only to the test environment in `shared-assets/verification/` with their
probe results. Preserve the links from requirements, views and evidence.
Keep a pointer to the original baseline. Leave the sequence of approvals,
contact history and instructions for later phases in the work records.

The [naming check](../../docs/naming/naming-conventions.md#living-shared-assets-architecture-naming)
rejects `*_framing.sysml`, package names ending in `Framing` and reserved
charter terms in shared code. Reviewers check the prose and the owner of
each assumption. A reference to a baseline is not a new baseline decision.

Living shared assets and product models follow the phases of
`DE4SDV_IncrementWorkflow::LivingModelWorkflow`. The third column names the
relevant SAF domains or a DE4SDV activity outside the SAF grid. A phase is
not a decomposition level or a viewpoint.

| Phase | Question | SAF domain or DE4SDV activity | Main outputs |
|---|---|---|---|
| 1. Concern framing | Who cares and why? | Architecture Management / Operational | stakeholders, concerns, living assumptions, viewpoint selection |
| 2. Operational context | What happens in the world and where is the system boundary? | Operational / Conceptual | context, actors, scenarios, operational processes, operational states (when applicable) |
| 3. Capability / feature semantics | Which characteristics distinguish member products? | DE4SDV ontology | feature candidates: the feature-model delta |
| 4. Needs | What stakeholder needs exist and how will the needs be validated? | Operational | needs, sources, rationale, validation intent |
| 5. Requirements | What shall the system or product line do and how will those requirements be verified? | Conceptual | design input requirements, constraints, verification methods, success criteria, trace links |
| 6. Functional architecture | What functions, flows, states, and interfaces are needed? | Conceptual | functional breakdown, interfaces, behavior slices |
| 7. Logical architecture | What technology-independent logical elements realize the functions? | Conceptual | logical structure, exchanges, allocation/mapping |
| 8. Physical / software realization | What software, hardware, deployment, or tool elements realize the system design? | Physical | physical/software structure, interfaces, mappings, readiness probes when required |
| 9. Variability and configuration | How does this vary across member products or configurations? | DE4SDV product-line engineering | variation points, PLEML feature models and bindings, feature configurations, unified product models |
| 10. V&V and evidence | How will requirement satisfaction and stakeholder fitness-for-use be checked? | Architecture Management / Conceptual | verification cases, validation scenarios, evidence records, living open gaps |
| View publication | Which views expose living model content to address the concerns their viewpoints frame? | DE4SDV publication across SAF domains | published views, rendered SysIDE diagrams, `VIEWS.md` index |

Until migration completes, unmigrated `packages/features/` slices keep their legacy Phase 0 charters and Phase 11 `IncrementBaselineDecision` records.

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
Omit the state table when there are no operational states. The kernel's `SpecifyOperationalContext` states the same rule.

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
are the ones this list names. Draw each applicable context, boundary and
story once in phase 2. Show their correspondence through shared roles, and
traceability is a matrix. The forms are the ones the licensed renderer has
drawn for a merged or validated view. Prove any new kind of diagram with one
render before it becomes the form of a view. A table or matrix stands in only
for a relation no proven form shows. A hand-drawn or proprietary-tool diagram
is not a deliverable: it cannot be regenerated and byte-compared in CI.

- **Phase 1** — `IncrementFramingViewpoint` (DE4SDV) is the framing tree
  for legacy slices, including their Phase 0 scope. In a living domain,
  use the viewpoint of each view to frame the concerns it addresses. Expose relevant
  assumptions as items, not as framed concerns. Do not copy the work package
  into a separate framing tree.
- **Phase 2** — Choose the viewpoint by the
  concern, not the decomposition level. Use
  `OperationalContextDefinitionViewpoint` for the operating situation and
  its performers. Start with the vehicle. Reuse its context unless a distinct
  local situation matters. Link that situation to the parent scenario or
  responsibility. Use `SystemContextDefinitionViewpoint` for the selected
  system boundary and external partners. If both apply, show which context
  roles represent each operational participant through shared parts or
  explicit bindings. Add `OperationalStoryViewpoint` for a story and an
  `OperationalStateViewpoint` table for operational states and transitions.
  A domain with no context question need not publish these views.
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
- **View publication** — no separate view beyond the phase views above.
  Published views expose living model content (`PublishViews`). Baseline
  closure lives in `configuration-management/baselines/` and Git tags. Legacy
  baseline decisions have no view.

About eighteen views cover a domain across all engineering phases, each answering a different question. Phase 6 carries five because functions, exchanges, modes, and interfaces all first appear there. A table split in two for column width (needs and their planned reviews) is not a second question. Views published before this list stay as they are so we do not reopen accepted slices for tidy-up. `tests/test_views_per_phase.py` reads this list and verifies viewpoints against each phase. Review judges view content and completeness.

An active `INC-*` work package closes in Configuration Management (`configuration-management/baselines/bl-*.md`, immutable Git tag `baseline/BL-*`, and closing the GitHub Issue and Milestone). Follow-up increments evolve the same living `shared-assets/<domain>/` in place rather than cloning packages. Historical pre-ADR-0029 baseline identifiers keep their original numbering (`BL-MW-010-P12`, `BL-MW-011-P12`, `BL-DRIVING-001-P11`, `BL-DRIVING-002-P11`, `BL-EE-001-P11`, `BL-EE-002-P11`, `BL-ODD-001-P11`).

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

## Review a decision that uses trained models

After a file change, a process can still use the previous model. A network
can also run without contributing a measurement to a decision. Use the
existing realization and evidence records to check both questions. This
review adds no phase or automated Method Check.

**Phase 8: What should the build use?** For each role, link the software
realization to the candidate build and its configuration. Identify the
intended trained model by a digest of its contents. Include any separate
weights and the settings that affect inference. Name the runtime, execution
target and input and output contracts. Show how the software combines or
selects results, which component can issue a command and when state resets.

Keep product choices in the feature model and feature configurations.
A new revision of the weights alone is not a new feature. Two builds can
select the same application and still use different weights.

**Phase 10: What did the decision use?** For each claim that depends on a
trained model, compare the run with the intended build:

1. Match the contents the loader read to the intended digest for each role.
   A path or an earlier file check cannot establish that match.
2. Link each relevant call to the loaded model, its inputs and its output.
   Distinguish sessions across reloads, even when the file name stays the same.
3. Trace the decision back to the results the consumer accepted or rejected.
   If the consumer retains state, include earlier updates since the last reset.
4. Compare the observed runtime, target and settings with the build record.
   Record any mismatch. If a link is missing, record a gap for that claim.
   A matching output alone does not establish which model contributed to it.

**After a change**, use both searches below. A digest search alone misses
runs where no one recorded what the loader read.

1. Find the affected digests in build records and run records. Include
   builds that specify the model and sessions that loaded it, even if the
   build specified a different model.
2. List the roles and configurations that could use the changed model.
   Check their builds and runs even when neither record names the digest.
   If the evidence neither confirms nor rules out use, mark it as unknown.
   For example, a file check before launch cannot rule out a replacement
   at the same path.

For each configuration, distinguish intended use, observed use and gaps.
Follow possible effects through retained state until a confirmed reset.
Trace the consumers to the requirements and verification cases. State which
checks to repeat and why. If the records cannot establish the full set of
consumers, report that limit. Keep each earlier verdict with its original
configuration, build and run.

For example, a path estimator can run but supply no usable path. Another
network can still supply curvature. An unchanged warning request would hide
that difference. See the [evidence examples](../../docs/evidence-management.md#trained-models-in-driving-applications).

## Increment sizes

Use the smallest size that produces useful evidence:

| Size | Meaning | Typical artifacts |
|---|---|---|
| XS | one correction or trace link | one file/snippet, short rationale |
| S | one feature/scenario/context slice | GitHub `INC-*` issue + one or two living `shared-assets/` or docs updates |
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
  -> Baseline record and Git tag (configuration-management/baselines/)
```

If a link is intentionally missing, record the gap instead of hiding it.

### Trace links live in SysML, not in historical pilot YAML

Use native SysML relationships for the trace chain. Review the links in model views or query them through the API.
Do not maintain a second table of statements, parents or gaps. New increments under ADR 0029 do not create pilot YAML files.

Some files in `pilots/` supply executable inputs, external source identities or evidence references.
Check their consumers before removing a legacy index. Preserve original evidence at its recorded revision.
See [upstream sources](upstream.md) and the source element's `doc` block for provenance.

Consequences:

- A new increment phase adds its `dependency` usages in the corresponding
  `.sysml` file, not a `source_alignment` block in YAML.
- When editing an unmigrated legacy pilot YAML file, renaming or deleting a
  dependency requires updating its `trace_ids` index so YAML never names an
  absent trace. New living-model work under ADR 0029 creates no pilot YAML.
- Cross-domain traces target shared-asset elements by qualified name instead of
  copying them. For requirement-to-need derivation, use `DerivesFromNeed`
  connections (rule 4):
  `connection reqNeedsTrace : DerivesFromNeed connect (need => ...needMiddlewareIntegration, derivedRequirement => ...reqProvideMiddlewareSignalAccess);`.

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
- Which responsibilities did you review upwards? Where did you stop and why?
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
frozen per-increment files. While legacy slices migrate, `scripts/method_check.py`
runs in controlled dual mode. It evaluates living `shared-assets/` domains,
product models, and remaining legacy `packages/features/` charters together.
Legacy increment-charter mode retires once `packages/features/` is empty.

### Living-model and PLEML checks

Continuous conformance retains engineering Phases 1 to 10 and View Publication
(`DE4SDV_IncrementWorkflow::LivingModelWorkflow`). It drops charter-only Phase 0
framing checks and model-resident baseline decisions for living domains. Living
assumptions (`IncrementAssumption`), open gaps (`IncrementGap`), and stakeholder
concerns stay inside their owning `shared-assets/<domain>/` package.

`DE4SDV_IncrementWorkflow::ValidateProductModel` adds four model-resident
`#MethodCheck` rules:

- `featureBindingIntegrity`: every PLEML `#FeatureBinding` and DE4SDV
  `#DerivedVariantBinding` resolves to valid endpoints. Each shared-asset
  element carries at most one binding link ([ADR 0027](../../docs/architecture-decisions/0027-bind-varying-elements-in-the-feature-models.md)).
- `productModelFcfgbParity`: every product model under
  `model-based-product-line-engineering/product-models/` binds to one valid
  `#featureConfiguration` via `@PLEML::FCFGB` (or transitional legacy
  projection parity) and matches its committed receipt.
- `system2Isolation`: System 2 feature models
  (`engineering_execution_environments.sysml`) and verification assets stay
  isolated from System 1 feature trees and shared-asset realization roots.
- `sharedAssetsFreeOfFeatureModelImports`: feature models own the bindings.
  A shared asset must not import a feature model.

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
2. Record the tag, commit SHA, scope, evidence manifest paths, open gaps and
   [rule 18 decisions](../../configuration-management/README.md#upward-architecture-review) in `configuration-management/baselines/bl-*.md`.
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

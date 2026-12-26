/* DE4SDV increment workflow: method steps, their artifacts and their checks.
 * Source: methodologies/sysmod-sysmlv2/increment-workflow.md, which states the
 * method rules the checks below implement. */
package DE4SDV_IncrementWorkflow {
  doc /* The DE4SDV living and legacy workflows: method steps typed by step
       * definitions whose parameters are the artifacts each step reads and
       * produces. A MethodCheck usage inside a step definition states a rule
       * that deterministic evaluation checks. A check result is not a
       * conformance, acceptance, compliance or certification claim. */

  doc RequiredTraceChainOntologyDefinition /* The ordered trace chain every substantial increment should establish, even if some
   * links are draft: stakeholder concern, need, requirement, feature (for a varying
   * requirement only; a core requirement has none), architecture element,
   * logical-to-software signal mapping when a boundary is crossed,
   * physical/software realization, verification case, acceptance criterion, evidence
   * artifact, baseline decision. Intentionally missing links are recorded as gaps. */
  comment about RequiredTraceChainOntologyDefinition /* Historical vocabulary, kept for compatibility. It defines no
   * universal completion policy: each increment's charter and its native traces govern
   * instead. */

  doc TraceLinkOntologyDefinition /* A relationship connecting source, rationale, requirement, model, evidence, or baseline
   * artifacts. */
  comment about TraceLinkOntologyDefinition /* Historical vocabulary, kept as documentation only: not a
   * string-endpoint record and not a completion witness. */

  doc IncrementTraceabilityShellOntologyDefinition /* The traceability structure connecting an increment to its sources and downstream
   * artifacts. */
  comment about IncrementTraceabilityShellOntologyDefinition /* Historical vocabulary, kept as documentation only: no
   * string-shell record is reintroduced; IncrementTraceObligations and the native
   * relationships represent an increment's traces. */

  private import ScalarValues::*;
  private import DE4SDV_MethodProcess::*;
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_OperationalContext::SystemContext;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_ProductLine::ProductLineCharacteristic;
  private import DE4SDV_TraceVocabulary::SoftwareToNodeAssignment;
  private import DE4SDV_ProductLine::ProductLineConfiguredProduct;

  metadata def MethodCheck {
    doc /* A method rule about one parameter of a step definition. Its subjects are
         * the increment's elements that conform to that parameter's type and scope.
         * Their count must lie within the parameter's multiplicity; lower bound 0
         * with an empty population means the check does not apply. A function,
         * logical, or physical parameter counts structural elements in scope and
         * qualifying targets of the increment's allocations. A function endpoint
         * must be performed or owned by the increment's system of interest or a
         * composite part inside it. Principle:
         * structural checks block; judgment checks (wording, verifiability) are advisory. */
    :> annotatedElement : SysML::Usage;
    attribute check : String {
      doc /* Check identifier in the evaluation registry; an unknown identifier fails closed. */
    }
    attribute minimum : Natural default 1 {
      doc /* Minimum number of qualifying targets per subject. */
    }
    attribute advisory : Boolean default false {
      doc /* True: a failure is reported but never blocks the step. */
    }
  }

  item def IncrementTraceObligations {
    doc /* Scope declaration of an increment's trace obligations: the increment
         * and its applicable phases. Required traces derive from the checks
         * that the workflow steps of those phases declare, not from
         * candidate-selected easy checks. The traces themselves are the
         * increment's native model relationships, never parallel reference
         * slots in this declaration. Those relationships include owning
         * membership, typing, requirement subject and stakeholder membership,
         * and framed concerns. Populating this declaration is not completion
         * evidence.
         * Reuse prior artifacts, preserve R/F/L/P, and do not invent realization
         * or execution for early framing. Missing required traces block the
         * exit of their phase unless an authorized visible disposition permits
         * exit. An example is a step parameter whose multiplicity allows none.
         * Unsupported or unavailable evaluation stays UNASSESSED, never
         * synthetic PASS. */
    ref occurrence increment : EngineeringIncrement;
    attribute applicablePhases[*] : MethodPhase;
  }

  item def IncrementCharter :> IncrementTraceObligations {
    doc /* Charter declaration of one increment. It inherits the increment
         * reference and applicable phases, and adds the system of interest by
         * reference. It also carries the plain attributes owner, expected
         * artifacts, and expected review evidence. The expected artifacts name
         * the top-level packages the checks evaluate; content elsewhere is
         * never evaluated. The rest of the charter is native content of the
         * increment package. */
    attribute owner : String;
    attribute expectedArtifacts : String[1..*];
    attribute expectedReviewEvidence : String[1..*];
    ref part systemOfInterest[0..1] {
      doc /* The system of interest: the entity the increment's needs and requirements
           * take as subject, never the increment itself. An increment sets it by
           * reference to a usage (ref part :>> systemOfInterest = <usage>;) or by type
           * (ref part :>> systemOfInterest : <Definition>;). A subject matches it when
           * it is, narrows, or is typed by that usage's definition or a specialization
           * of it. Because the match is type-level, another usage of the definition
           * also matches. */
    }
    action workflow : IncrementWorkflow {
      doc /* The workflow this increment follows; an increment may tailor it later by redefinition. */
    }
  }

  abstract action def IncrementStep {
    doc /* One step of the increment workflow; phase is the method phase it performs. */
    attribute phase : MethodPhase;
  }

  action def IncrementWorkflow {
    doc /* The steps of one increment in method order. Framing always applies; a later
         * step applies when the charter lists its phase in the applicable phases. The
         * increment ends at its baseline decision: rework iterates the same increment,
         * and a new increment starts only from a new engineering question, at framing.
         * The pattern follows SYSMOD's SYSMODDefaultProcess without specializing it;
         * formal alignment with SYSMOD comes later. */
    first start;
    then action frameIncrement : FrameIncrement;
    then action frameConcerns[0..1] : FrameConcerns;
    then action specifyOperationalContext[0..1] : SpecifyOperationalContext;
    then action classifyCapabilities[0..1] : ClassifyCapabilities;
    then action elaborateNeeds[0..1] : ElaborateNeeds;
    then action specifyRequirements[0..1] : SpecifyRequirements;
    then action defineFunctionalArchitecture[0..1] : DefineFunctionalArchitecture;
    then action defineLogicalArchitecture[0..1] : DefineLogicalArchitecture;
    then action definePhysicalRealization[0..1] : DefinePhysicalRealization;
    then action defineVariabilityAndConfiguration[0..1] : DefineVariabilityAndConfiguration;
    then action planVerificationAndEvidence[0..1] : PlanVerificationAndEvidence;
    then action decideBaseline[0..1] : DecideBaseline;
    then done;

    flow from frameIncrement.problemStatement to elaborateNeeds.problemStatement;
    flow from frameConcerns.concerns to elaborateNeeds.concerns;
    flow from elaborateNeeds.needs to specifyRequirements.needs;
    flow from specifyRequirements.requirements to planVerificationAndEvidence.requirements;
  }

  action def FrameIncrement :> IncrementStep {
    doc /* What are we changing or learning? Rule: declare every increment with a
         * short identifier and a charter. The charter states which phases apply and
         * carries problem statement, engineering question, lifecycle decision, scope,
         * out-of-scope, and owner. It also carries at least one assumption,
         * stakeholder, and viewpoint-framed concern. Owner, expected artifacts, and
         * expected review evidence are plain attributes. The expected artifacts name
         * the packages the checks evaluate. Advisory: they name every package
         * holding increment content. */
    attribute :>> phase = MethodPhase::phase0_incrementFraming;
    out occurrence increment : EngineeringIncrement;
    out item charter : IncrementCharter;
    out requirement problemStatement : ProblemStatement;
    out item engineeringQuestion : IncrementEngineeringQuestion;
    out item lifecycleDecision : IncrementLifecycleDecision;
    out item assumptions[1..*] : IncrementAssumption;
    out item scope : IncrementScope;
    out item outOfScopeItems[1..*] : OutOfScopeItem;
    out concern framedConcerns[1..*];

    metadata incrementHasIdentifier : MethodCheck about increment {
      doc /* Exactly one increment usage carries the increment identifier as its short name; no registry claim. */
      :>> check = "incrementShortName";
    }
    metadata incrementHasCharter : MethodCheck about charter {
      doc /* Exactly one charter declaration references the increment; declaration only, not completion evidence. */
      :>> check = "charterReferencesIncrement";
    }
    metadata incrementHasProblemStatement : MethodCheck about problemStatement {
      doc /* Exactly one problem statement in the increment package has a native subject typed by the increment definition. */
      :>> check = "problemStatementSubject";
    }
    metadata incrementHasEngineeringQuestion : MethodCheck about engineeringQuestion {
      doc /* The increment package owns its engineering question; no claim that it is answered. */
      :>> check = "ownedByIncrementPackage";
    }
    metadata incrementHasLifecycleDecision : MethodCheck about lifecycleDecision {
      doc /* The increment package owns its lifecycle decision; a baseline decision of phase 11 does not count. No decision or acceptance claim. */
      :>> check = "ownedByIncrementPackage";
    }
    metadata incrementHasAssumption : MethodCheck about assumptions {
      doc /* The increment package owns at least one assumption; recorded, not validated. */
      :>> check = "ownedByIncrementPackage";
    }
    metadata incrementHasStakeholder : MethodCheck about problemStatement {
      doc /* The problem statement has a native stakeholder member; no assignment or authority claim. */
      :>> check = "stakeholderMember";
    }
    metadata incrementHasFramedConcern : MethodCheck about framedConcerns {
      doc /* A concern of the increment package is framed by a viewpoint of a view of that package. */
      :>> check = "framedByIncrementView";
    }
    metadata incrementHasScope : MethodCheck about scope {
      doc /* The increment package owns exactly one scope; no completeness claim. */
      :>> check = "ownedByIncrementPackage";
    }
    metadata incrementHasOutOfScopeItem : MethodCheck about outOfScopeItems {
      doc /* The increment package owns at least one out-of-scope item; no completeness claim. */
      :>> check = "ownedByIncrementPackage";
    }
    metadata incrementHasOwner : MethodCheck about charter {
      doc /* The charter carries one non-empty owner; no authority claim. */
      :>> check = "charterOwner";
    }
    metadata incrementDeclaresApplicablePhases : MethodCheck about charter {
      doc /* The charter declares at least one applicable MethodPhase; not a completion claim. */
      :>> check = "charterApplicablePhases";
    }
    metadata incrementDeclaresExpectedArtifacts : MethodCheck about charter {
      doc /* The charter lists at least one expected artifact; no existence claim. */
      :>> check = "charterExpectedArtifacts";
    }
    metadata incrementDeclaresExpectedReviewEvidence : MethodCheck about charter {
      doc /* The charter lists at least one expected review evidence item; no review outcome claim. */
      :>> check = "charterExpectedReviewEvidence";
    }
    metadata expectedArtifactsCoverIncrementContent : MethodCheck about charter {
      doc /* Advisory: the expected artifacts name every top-level package holding increment content.
           * That covers the increment usage, elements connected by DerivesFromNeed to an in-scope
           * element, and elements referencing the increment usage. It also covers verification cases
           * verifying an in-scope requirement, requirements verified by an in-scope verification case,
           * and allocations from an in-scope element. Content in a package they do not name is never
           * evaluated. No completeness claim. */
      :>> check = "charterExpectedArtifactsCoverContent";
      :>> advisory = true;
    }
  }

  action def FrameConcerns :> IncrementStep {
    doc /* Who cares and why? Rules: at least one concern of the increment or
         * living domain is not typed by IncrementBoundaryConcern or a
         * specialization of it. A boundary concern alone is insufficient. Each
         * concern has a native stakeholder member. A viewpoint of a domain or
         * increment view frames each concern. That framing uses its own frame
         * or a frame of the viewpoint definition it is typed by. A concern
         * names as its stakeholders the parties whose interest it states, not
         * only the reviewers who inspect views. The views are the views the
         * domain or increment packages own. Stakeholders are the native
         * stakeholder members of concerns, needs, and any legacy problem
         * statement; no check counts stakeholder parts. These are structural
         * gates, not a completeness or adequacy assessment of stakeholder
         * coverage or viewpoint selection. */
    attribute :>> phase = MethodPhase::phase1_concernFraming;
    in requirement problemStatement[0..1] : ProblemStatement;
    out part stakeholders[1..*] : Stakeholder;
    out concern concerns[1..*];

    metadata incrementHasNonBoundaryConcern : MethodCheck about concerns {
      doc /* At least one concern of the increment is not typed by IncrementBoundaryConcern or any
           * specialization of it. Boundary concerns may remain; no claim of complete stakeholder or
           * risk coverage, viewpoint-selection adequacy or review acceptance. */
      :>> check = "nonBoundaryConcernPresent";
    }
    metadata concernHasStakeholder : MethodCheck about concerns {
      doc /* Each concern of the increment has a native stakeholder member; no assignment or authority claim. */
      :>> check = "stakeholderMember";
    }
    metadata concernFramedByViewpoint : MethodCheck about concerns {
      doc /* Each concern of the increment is framed by a viewpoint of a view of the increment; no claim that the view addresses the concern. */
      :>> check = "framedByViewpoint";
    }
  }

  action def SpecifyOperationalContext :> IncrementStep {
    doc /* What happens in the world and where is the system boundary?
         * Rules: a member product's operational
         * context and story hold System 1 roles only; bench, reviewer and
         * evidence roles belong to the engineering and assurance system. Each
         * use case of the story binds its subject to the system of interest
         * and each actor to a context part around it. In living domains, the
         * context's own systemOfInterest establishes the system of interest; in
         * legacy increments, it matches the charter's systemOfInterest. The
         * story is every use case the packages own at any depth.
         * The checks read the context and the bindings of those use cases.
         * Review judges the roles: the kernel classifies no role as System 1 or
         * System 2.
         *
         * Phase 2 may also publish operational states when an increment
         * specifies an operating envelope such as an operational design domain
         * (ODD). An increment may define solution-independent operational
         * states or operating-envelope transitions, such as operation within
         * the intended envelope, boundary exit, and assistance unavailable. In
         * that case, phase 2 may add an OperationalStateViewpoint table
         * alongside the context and story views. Internal system modes and
         * fail-closed monitor state machines belong to SystemStateViewpoint in
         * phase 6. The existing phase 2 checks do not evaluate
         * operational-state completeness or ODD attribute coverage; review
         * judges applicability and adequacy. Choose the viewpoint by the
         * concern, not the decomposition level. Use Operational Context
         * Definition for the situation and its performers. Reuse the parent
         * context unless a distinct local situation matters. Use System
         * Context Definition for the selected black box and its partners.
         * When both apply, relate roles by shared parts or explicit bindings.
         * Add the story only when applicable.
         * Omit the state table when there are no operational states. */
    attribute :>> phase = MethodPhase::phase2_operationalContext;
    in requirement problemStatement[0..1] : ProblemStatement;
    out part operationalContext : SystemContext;

    metadata incrementHasOperationalContext : MethodCheck about operationalContext {
      doc /* The increment has exactly one operational context; the count is the rule, no completeness claim. */
      :>> check = "populationMember";
    }
    metadata operationalContextHoldsSystemOfInterest : MethodCheck about operationalContext {
      doc /* The operational context redefines its systemOfInterest with the system of interest the charter declares, by usage, narrowing, binding or type lineage; no completeness claim. */
      :>> check = "contextSystemOfInterest";
    }
    metadata storyBindsSubjectToSystemOfInterest : MethodCheck about operationalContext {
      doc /* Each use case of the increment binds its subject to the operational context's system of interest; no claim about what the story says. */
      :>> check = "storySubjectBound";
    }
    metadata storyBindsActorsToContextParts : MethodCheck about operationalContext {
      doc /* Each actor of each use case of the increment is bound to a part of the operational context around its system of interest. This makes no claim that a role is a System 1 role. */
      :>> check = "storyActorsBound";
    }
  }

  action def ClassifyCapabilities :> IncrementStep {
    doc /* Which characteristics distinguish member products? Rule: the step
         * records only the feature-model delta, the feature candidates the
         * increment adds, and product-line scope it defers, such as a gap. The
         * delta may be empty. Core elements are common by default and get no
         * record; constraints go to the requirements and evidence to V&V. */
    attribute :>> phase = MethodPhase::phase3_capabilityClassification;
    in part operationalContext : SystemContext;
    out part characteristics[0..*] : ProductLineCharacteristic;

    metadata characteristicIsFeatureDelta : MethodCheck about characteristics {
      doc /* Each product-line characteristic of the increment is a feature candidate or deferred product-line scope; a common-capability record is no feature-model delta. No claim that a candidate distinguishes member products. */
      :>> check = "featureDeltaOnly";
    }
  }

  action def ElaborateNeeds :> IncrementStep {
    doc /* What stakeholder needs exist and how will the needs be validated?
         * Rules: each need has a statement, at least one stakeholder, an
         * ODE4HERA source and rationale, and at least one planned validation
         * scenario. Needs are elaborated from the concerns that viewpoints
         * frame and trace to them through stakeholder, source and rationale. A
         * need's stakeholders are the parties whose interest it states, those
         * the system of interest serves. A role that only reviews, verifies or
         * approves the need does not hold it; that role belongs to the need's
         * planned validation. An engineering role holds a need when the system
         * of interest provides something the role uses in its own work. A need
         * does not frame a concern. If it did, it would be satisfied only when
         * the whole concern is addressed. In contrast, a need usually covers
         * only part of one. Advisory: a need takes the domain or increment
         * system of interest as subject, never an increment usage. */
    attribute :>> phase = MethodPhase::phase4_needs;
    in requirement problemStatement[0..1] : ProblemStatement;
    in concern concerns[0..*];
    out requirement needs[1..*] : StakeholderNeedCandidate;

    metadata needHasStatement : MethodCheck about needs {
      doc /* Each need owns a require constraint as its statement; no wording or verifiability claim. */
      :>> check = "requireConstraint";
    }
    metadata needHasStakeholder : MethodCheck about needs {
      doc /* Each need has a native stakeholder member; no assignment or authority claim. */
      :>> check = "stakeholderMember";
    }
    metadata needHasSource : MethodCheck about needs {
      doc /* Each need carries one non-empty ODE4HERA source; no source-correctness claim. */
      :>> check = "sourceAttribute";
    }
    metadata needHasRationale : MethodCheck about needs {
      doc /* Each need carries one non-empty ODE4HERA rationale; no soundness claim. */
      :>> check = "rationaleAttribute";
    }
    metadata needHasValidationScenario : MethodCheck about needs {
      doc /* Each need has a planned validation scenario association; planning only, no validation result. */
      :>> check = "hasValidationScenario";
    }
    metadata needSubjectIsSystemOfInterest : MethodCheck about needs {
      doc /* Advisory: each need's subject is the system of interest the charter declares (matched by its usage or its definition's lineage), never the increment. No satisfaction claim. */
      :>> check = "subjectIsSystemOfInterest";
      :>> advisory = true;
    }
  }

  action def SpecifyRequirements :> IncrementStep {
    doc /* What shall the system or product line do and how will those requirements be
         * verified? Rules: only DerivesFromNeed traces a requirement to a need; plain
         * dependencies do not count. A requirement has a statement, exactly one native
         * subject, and one primary verification method of the standard kinds. Advisory:
         * a requirement's subject is the system of interest the charter declares, never
         * the increment; a requirement states its success criteria. A requirement
         * varies with the features that bring its system of interest into a member
         * product. By the owner's decision of 2026-11-14 (rule-5 option A), the shared
         * assets are one superset. An element is in every member product unless one
         * link binds it. The feature-model document owns that link. The element carries
         * nothing.
         * A PLEML FeatureBinding binds an element that one feature brings, the element
         * as client. Bind the system of interest once; its requirements follow it. A
         * requirement gets its own link only for what its subject does not bring. A
         * link that repeats its subject's does not earn its place. An element that
         * by itself needs an application and a middleware follows the adapter that
         * the derivation rules derive for the pair. This is the owner's decision of
         * 2026-11-15: one link of the derivation vocabulary names the derived variant,
         * which names every premise of its rule. An element carries at most one link,
         * and a combination that neither form covers goes to the owner. A requirement
         * whose subject has no link, and that has none of its own, is core. The
         * configuration evaluator reads both FeatureBinding and DerivedVariantBinding
         * forms and lists active requirements per configuration. For unmigrated legacy
         * slices whose existing links have not moved yet, the dependency form governs. In
         * that form, a dependency of the requirement or its system of interest names
         * a feature. Its target is the feature, a variant bound to or derived from it,
         * or that variant's definition. Typing the system of interest by such a
         * definition also counts. Declare those dependencies outside the feature-model
         * and configuration documents. Several of them name all their features, and no
         * check reads them. */
    attribute :>> phase = MethodPhase::phase5_requirements;
    in requirement needs[0..*] : StakeholderNeedCandidate;
    out requirement requirements[1..*] : RequirementCandidate;

    metadata requirementHasStatement : MethodCheck about requirements {
      doc /* Each requirement owns a require constraint as its statement; no wording or verifiability claim. */
      :>> check = "requireConstraint";
    }
    metadata requirementDerivesFromNeed : MethodCheck about requirements {
      doc /* Each requirement derives from a need through DerivesFromNeed only; provenance, no satisfaction claim. */
      :>> check = "derivesRequirementFromNeed";
    }
    metadata requirementHasOneSubject : MethodCheck about requirements {
      doc /* Each requirement has exactly one native subject; no satisfaction claim. */
      :>> check = "oneNativeSubject";
    }
    metadata requirementSubjectIsSystemOfInterest : MethodCheck about requirements {
      doc /* Advisory: each requirement's subject is the system of interest the charter declares (matched by its usage or its definition's lineage), never the increment. No satisfaction claim. */
      :>> check = "subjectIsSystemOfInterest";
      :>> advisory = true;
    }
    metadata requirementHasVerificationMethod : MethodCheck about requirements {
      doc /* Each requirement records exactly one of inspect, demo, test or analyze; planning only, no result. */
      :>> check = "oneVerificationMethodKind";
    }
    metadata requirementStatesSuccessCriteria : MethodCheck about requirements {
      doc /* Advisory: each requirement states its success criteria; a test-verdict criterion, no verdict or acceptance claim. */
      :>> check = "successCriteriaAttribute";
      :>> advisory = true;
    }
  }

  action def DefineFunctionalArchitecture :> IncrementStep {
    doc /* What functions, flows, states, and interfaces are needed? The increment has
         * at least one function. Each functional requirement allocates to at least
         * one function by a native allocation (`allocatedTo`). Plain dependencies do
         * not count. Advisory: each requirement is allocated to a function or named
         * as relevant by an architecture element. Advisory: each function carries a
         * requirement. The increment's functions are the leaf actions performed or
         * owned by its system of interest or a composite part inside it.
         * Allocations in scope add only actions performed or owned by that same
         * boundary. An allocation assigns responsibility only. */
    attribute :>> phase = MethodPhase::phase6_functionalArchitecture;
    in requirement requirements[0..*] : RequirementCandidate;
    in requirement functionalRequirements[0..*] : FunctionalRequirementCandidate;
    out action functions[1..*];
    in allocation architectureAllocations[0..*];

    metadata functionalRequirementAllocatedToFunction : MethodCheck about functionalRequirements {
      doc /* Each functional requirement of the increment allocates to at least one function. Responsibility assignment only; no satisfaction, realization, or verification claim. */
      :>> check = "allocatedTo";
    }
    metadata incrementHasFunction : MethodCheck about functions {
      doc /* The increment has at least one function. The count is the rule; no completeness or necessity claim. */
      :>> check = "populationMember";
    }
    metadata functionalArchitectureAllocationValid : MethodCheck about architectureAllocations {
      doc /* Each non-kernel allocation in scope grounds in one valid allocatedTo end pair without overlapping or unrecognized layer anchors. Allocation structure only; no satisfaction claim. */
      :>> check = "architectureAllocationValid";
    }
    metadata requirementCarriedByArchitecture : MethodCheck about requirements {
      doc /* Advisory: each requirement allocates to a function or has a relevant architecture dependency. Uncarried requirements report what else holds them. No satisfaction claim. */
      :>> check = "carriedByArchitecture";
      :>> advisory = true;
    }
    metadata functionCarriesRequirement : MethodCheck about functions {
      doc /* Advisory: each function of the increment receives an allocation from a requirement. No necessity or completeness claim. */
      :>> check = "receivesAllocation";
      :>> advisory = true;
    }
  }

  action def DefineLogicalArchitecture :> IncrementStep {
    doc /* What technology-independent logical elements realize the functions? Each
         * function of the increment allocates to at least one logical element
         * through native `allocate`. Logical elements are the leaf composite
         * parts under a `#LogicalArchitecture` root and the targets of in-scope
         * allocations. Assign each integrated function to its nearest responsible part.
         * A subsystem assignment binds its internal allocations, not another physical obligation.
         * Advisory: each logical element carries a function. */
    attribute :>> phase = MethodPhase::phase7_logicalArchitecture;
    in action functions[1..*];
    out part logicalElements[1..*];
    in allocation architectureAllocations[0..*];

    metadata functionAllocatedToLogicalElement : MethodCheck about functions {
      doc /* Each function of the increment allocates to at least one logical element.
           * Check each local use of a flow whose leaves belong to another scope.
           * Also check each local use of the action type at the first end of an in-scope allocation definition with nested assignments.
           * Check the actual use even if its assignment is missing. Keep local leaf checks.
           * Responsibility assignment only; no realization or transitivity claim. */
      :>> check = "allocatedTo";
    }
    metadata logicalArchitectureAllocationValid : MethodCheck about architectureAllocations {
      doc /* Each non-kernel allocation in scope grounds in one valid allocatedTo end pair without overlapping or unrecognized layer anchors.
           * On each logical integration path, allocate to the nearest responsible part.
           * Declare each intermediate grouping by a direct ref part on that assignment. Reference the exact prefix of the target usage path.
           * A grouping cannot take the same responsibility. Bind a decomposed action to a binary allocation definition.
           * Its nested allocations start at the ordered ends and cover each leaf subaction on that usage path.
           * Apply this rule recursively. An unused definition gives no coverage.
           * Keep each usage and configuration separate. Missing or conflicting assignments fail. An unreadable path is indeterminate.
           * Allocation structure only; no satisfaction claim. */
      :>> check = "architectureAllocationValid";
    }
    metadata logicalArchitecturePurity : MethodCheck about logicalElements {
      doc /* No `#LogicalArchitecture` root or logical integration root composes execution infrastructure or physical realization parts. Layer purity only; no realization claim. */
      :>> check = "logicalArchitecturePurity";
    }
    metadata logicalElementCarriesFunction : MethodCheck about logicalElements {
      doc /* Advisory: each logical element of the increment receives an allocation from a function. No necessity or completeness claim. */
      :>> check = "receivesAllocation";
      :>> advisory = true;
    }
  }

  action def DefinePhysicalRealization :> IncrementStep {
    doc /* What software, hardware, deployment, or tool elements realize the system design?
         * Phase 8 has two kinds of realization package.
         * Software realizations anchor roots of the increment's system of interest with #PhysicalSoftwareRealization.
         * E/E realizations anchor System 1 roots with #PhysicalEERealization.
         * Hosts that are not part of the increment's system of interest stay outside anchored roots.
         * Each vehicle compute node specializes ComputeNode and composes inside an anchored #PhysicalEERealization root once.
         * Software realizations import the compute node to reference it and never declare it again.
         * Assigning software to a compute node uses SoftwareToNodeAssignment from a #PhysicalSoftwareRealization part to an E/E ComputeNode.
         * SoftwareToNodeAssignment records structural placement only and claims no deployment, execution, or runtime behavior (deployedTo stays retired).
         * Phase 8 allocation checks discover System 1 physical elements structurally from both anchor kinds and from in-scope allocation targets.
         * Compute-node checks require each System 1 ComputeNode to compose once inside #PhysicalEERealization (never #PhysicalSoftwareRealization) and validate each SoftwareToNodeAssignment.
         * Advisory checks report physical parts without allocation, infrastructure typing, assignment, System 1 connections, or requirement links, plus compute-node software assignments.
         * An increment without E/E topology declares only a #PhysicalSoftwareRealization root.
         * No kind exists for mechanical elements until an increment has them inside its boundary. */
    attribute :>> phase = MethodPhase::phase8_physicalRealization;
    in part logicalElements[1..*];
    out part physicalElements[1..*];
    out allocation signalMappings[0..*] : SystemToSoftwareSignalMappingCandidate;
    out part computeNodes[0..*];
    out allocation nodeAssignments[0..*] : SoftwareToNodeAssignment;
    in allocation architectureAllocations[0..*];

    metadata logicalElementAllocatedToPhysicalElement : MethodCheck about logicalElements {
      doc /* Each logical element allocates to at least one physical element. Responsibility assignment only; no deployment, execution, or runtime claim. */
      :>> check = "allocatedTo";
    }
    metadata physicalArchitectureAllocationValid : MethodCheck about architectureAllocations {
      doc /* Each non-kernel allocation in scope grounds in one valid allocatedTo end pair without overlapping or unrecognized layer anchors. Allocation structure only; no satisfaction claim. */
      :>> check = "architectureAllocationValid";
    }
    metadata physicalDisciplinePurity : MethodCheck about physicalElements {
      doc /* No `#PhysicalEERealization` root composes `OperatingSystem` or `ExecutionRuntime`, and no element carries conflicting layer anchors. Structural discipline purity only. */
      :>> check = "physicalDisciplinePurity";
    }
    metadata physicalPartEarnsItsPlace : MethodCheck about physicalElements {
      doc /* Advisory: each physical part of the system of interest receives allocation, specializes execution infrastructure, joins `SoftwareToNodeAssignment`, connects to peers, or traces to a requirement. */
      :>> check = "physicalPartNonOrphan";
      :>> advisory = true;
    }
    metadata crossingHasSignalMapping : MethodCheck about physicalElements {
      doc /* Advisory: each crossing has a system-to-software signal mapping with disposition, owner, and next action. Control record only; no runtime-interoperability claim. */
      :>> check = "signalMappingRecorded";
      :>> advisory = true;
    }
    metadata signalMappingNamesSemanticSource : MethodCheck about signalMappings {
      doc /* Advisory: each signal mapping states its semantic source or carries a VSS-typed signal at its port. No vehicle-signal claim. */
      :>> check = "semanticSourceNamed";
      :>> advisory = true;
    }
    metadata computeNodeDeclaredInEERealization : MethodCheck about computeNodes {
      doc /* Each compute node composes inside a `#PhysicalEERealization` root and never inside `#PhysicalSoftwareRealization`. Structural placement only; no deployment claim. */
      :>> check = "computeNodeDeclaredInEERealization";
    }
    metadata computeNodeDeclaredOnce : MethodCheck about computeNodes {
      doc /* Each compute node is declared once. A second declaration of the same node fails. Structural uniqueness only; no completeness claim. */
      :>> check = "computeNodeDeclaredOnce";
    }
    metadata softwareToNodeAssignmentValid : MethodCheck about nodeAssignments {
      doc /* Each `SoftwareToNodeAssignment` assigns a `#PhysicalSoftwareRealization` part to a `ComputeNode` inside `#PhysicalEERealization`. Placement structure only; no deployment claim. */
      :>> check = "softwareToNodeAssignmentValid";
    }
    metadata computeNodeHasSoftwareAssignment : MethodCheck about computeNodes {
      doc /* Advisory: each compute node reports whether `SoftwareToNodeAssignment` assigns software to it or whether software realizations only import it. */
      :>> check = "computeNodeSoftwareAssignment";
      :>> advisory = true;
    }
  }

  action def DefineVariabilityAndConfiguration :> IncrementStep {
    doc /* How does this vary across member products or configurations? Rules:
         * the increment declares at least one configured product, and exactly
         * one feature configuration configures each. A configuration configures
         * a configured product through one of its effective part usages (its own
         * or inherited and not redefined). That usage is typed by the part
         * definition of the configuration's product-model projection, or by a
         * specialization of it. The derivation binds that part definition by
         * validated identity. A redefining part without a type of its own keeps
         * the type it redefines. A specialization that adds System 2
         * instrumentation, such as a test article, is a configured product of
         * its own increment and never a member. No check reads the variation
         * points yet. */
    attribute :>> phase = MethodPhase::phase9_variabilityConfiguration;
    in part physicalElements[0..*];
    out part variationPoints[0..*];
    out part configuredProducts[1..*] : ProductLineConfiguredProduct;

    metadata incrementHasConfiguredProduct : MethodCheck about configuredProducts {
      doc /* The increment declares at least one configured product; no runtime or membership claim. */
      :>> check = "populationMember";
    }
    metadata configuredProductConfiguredByOneConfiguration : MethodCheck about configuredProducts {
      doc /* Exactly one feature configuration configures each configured product of the increment, by the derivation rule of configuredBy; no validity, admission or membership claim. */
      :>> check = "configuredByOneConfiguration";
    }
  }

  action def PlanVerificationAndEvidence :> IncrementStep {
    doc /* How will requirement satisfaction and stakeholder fitness-for-use be checked?
         * Rules: each verification case verifies a requirement of the increment, and
         * every in-scope requirement is verified by a verification case. Advisory: an
         * evidence record or status per case. Every new or open phase 10 package
         * publishes a VerificationCaseDefinitionViewpoint table alongside
         * ArgumentationAssuranceViewpoint. The table uses TVD::TableView filtered to
         * SysML::VerificationCaseUsage with seven columns: ID, Case, Verifies, Method,
         * Scenarios, Criteria, and Status. ID and Case read declaredShortName and
         * declaredName. The five structured columns read verifiedRequirement,
         * verificationMethod, verificationScenarios, verificationCriteria, and
         * verificationStatus via CT::attributeValue. verifiedRequirement lists the
         * comma-separated short names of the requirements verified in the case's
         * objective. Pre-existing merged phase 10 baselines stay unchanged. The
         * existing phase 10 model checks do not evaluate table completeness; repository
         * tests check table schema and verify-target parity. */
    attribute :>> phase = MethodPhase::phase10_vvEvidence;
    in requirement requirements[0..*] : RequirementCandidate;
    out verification verificationCases[1..*];

    metadata verificationCaseVerifiesRequirement : MethodCheck about verificationCases {
      doc /* Each verification case verifies a requirement of the increment; no result, evidence or acceptance claim. */
      :>> check = "verifiesIncrementRequirement";
    }
    metadata requirementVerifiedByVerificationCase : MethodCheck about requirements {
      doc /* Each in-scope requirement is verified by a verification case; no result, evidence or acceptance claim. */
      :>> check = "verifiedBy";
    }
    metadata verificationCaseHasEvidenceRecordOrStatus : MethodCheck about verificationCases {
      doc /* Advisory: each verification case has an evidence record or status; no adequacy or acceptance claim. */
      :>> check = "evidenceRecordOrStatus";
      :>> advisory = true;
    }
  }

  action def DecideBaseline :> IncrementStep {
    doc /* What is accepted, deferred, or invalidated, and which published views show
         * it? Rules: the increment publishes at least one view. Each view of the
         * increment has a viewpoint that frames a concern. Each view, or a view it
         * owns, exposes model content. The views of the increment are the views
         * its packages own, not views that a part or another view owns. The
         * increment has exactly one baseline decision, and it states its
         * disposition. Each open gap of the increment states the disposition that
         * the baseline decision gives it. Each record states its own disposition;
         * a value that only its definition sets does not count. The record of a
         * resolved gap leaves the model, so every gap of the increment is open.
         * The typing identifies the baseline decision, never a name, and no check
         * of this step reads the baseline register.
         * Before closing each increment, review each affected path upwards
         * until no further impact remains. Compare sibling functions at each
         * boundary for common work, shared inputs and competing requests.
         * Record the decision and rationale in the baseline record outside
         * the model. The review is mandatory. Moving responsibility is not.
         * Advisory: each applicable phase with
         * content has at least one of its elements in a view of the increment.
         * Also advisory: each concern typed by an SAF concern definition is framed
         * by a viewpoint of an increment view. That viewpoint's definition is an
         * SAF viewpoint definition of the concern's SAF domain. The checks judge
         * the model only. The pull request, its review and the
         * rendered diagrams are judged outside the model: CI checks the diagrams
         * and the view index, review the rest. */
    attribute :>> phase = MethodPhase::phase11_baseline;
    in item charter : IncrementCharter;
    in concern concerns[0..*];
    out view publishedViews[1..*];
    out item baselineDecision : IncrementBaselineDecision;
    out item openGaps[0..*] : IncrementGap;

    metadata publishedViewFramesConcern : MethodCheck about publishedViews {
      doc /* Each view of the increment has a viewpoint, of its own or of its definition, that frames a concern. This makes no claim that the view addresses the concern. */
      :>> check = "viewpointFramesConcern";
    }
    metadata publishedViewExposesContent : MethodCheck about publishedViews {
      doc /* Each view of the increment, or a view it owns at any depth, exposes model content; no rendering, publication or review claim. */
      :>> check = "exposesModelContent";
    }
    metadata incrementHasBaselineDecision : MethodCheck about baselineDecision {
      doc /* The increment has exactly one baseline decision; the count is the rule, no acceptance claim. */
      :>> check = "populationMember";
    }
    metadata baselineDecisionStatesDisposition : MethodCheck about baselineDecision {
      doc /* The baseline decision states its disposition (accepted, deferred or invalidated); no acceptance, evidence status or verdict claim. */
      :>> check = "dispositionStated";
    }
    metadata openGapStatesDisposition : MethodCheck about openGaps {
      doc /* Each open gap of the increment states the disposition that the baseline decision gives it; no claim that the gap is resolved. */
      :>> check = "dispositionStated";
    }
    metadata applicablePhaseContentPublished : MethodCheck about charter {
      doc /* Advisory: each applicable phase whose checks have subjects among its outputs has at least one of them in an
           * increment view. That element is exposed by the view, by a view it owns, or is the view itself. Exposure is
           * read from the expose relationships, without filters; no rendering, review or completeness claim. */
      :>> check = "phaseContentPublished";
      :>> advisory = true;
    }
    metadata concernAnsweredInItsDomain : MethodCheck about concerns {
      doc /* Advisory: a concern typed by an SAF concern definition is framed by a viewpoint of an increment view. That
           * viewpoint's definition is an SAF viewpoint definition of the same SAF domain. The domain is the
           * specialization of the abstract domain definitions of SAF_Viewpoints, read by identity. A frame by a
           * viewpoint of another domain or of none is not refused; no claim that a view answers its concern adequately. */
      :>> check = "concernAnsweredInDomain";
      :>> advisory = true;
    }
  }

  /* ─── Living shared-asset and product-model workflow (ADR 0029) ─── */

  item def DomainEvaluationScope {
    doc /* Continuous evaluation scope for one living shared-asset domain. It binds the domain identifier, root package prefix, and system layer without an increment charter. */
    attribute domainId : String;
    attribute rootPackagePrefix : String;
    attribute systemLayer : SystemLayer;
  }

  item def ProductEvaluationScope {
    doc /* Continuous evaluation scope for one configured product model. It binds the feature configuration name, optional product-model package, and PLEML receipt digest. */
    attribute configurationName : String;
    attribute productModelPackage[0..1] : String;
    attribute receiptSha256 : String;
  }

  action def ValidateProductModel :> IncrementStep {
    doc /* Do feature bindings, product models, and System 2 boundaries stay consistent?
         * This second Phase 9 step validates PLEML bindings, product-model
         * parity, and System 2 isolation alongside DefineVariabilityAndConfiguration.
         * Every PLEML FeatureBinding and DerivedVariantBinding resolves cleanly
         * without duplicate links on one element. Every product model under
         * product-models/ matches its feature configuration and committed
         * receipt. System 2 feature models and verification assets stay isolated
         * from System 1 product-line models. */
    attribute :>> phase = MethodPhase::phase9_variabilityConfiguration;
    in ref featureBindings[0..*];
    out ref productModels[0..*];
    in ref system2Boundaries[0..*];
    in ref sharedAssets[0..*];

    metadata featureBindingsResolve : MethodCheck about featureBindings {
      doc /* Each PLEML FeatureBinding and DerivedVariantBinding resolves to valid feature and asset targets with at most one binding per element. */
      :>> check = "featureBindingIntegrity";
    }
    metadata productModelsMatchFcfgb : MethodCheck about productModels {
      doc /* Each product model binds to one valid feature configuration via PLEML FCFGB or transitional projection parity and matches its committed receipt. */
      :>> check = "productModelFcfgbParity";
    }
    metadata system2IsolatedFromSystem1 : MethodCheck about system2Boundaries {
      doc /* System 2 feature models and verification benches stay isolated from System 1 feature trees and shared-asset realization roots. */
      :>> check = "system2Isolation";
    }
    metadata sharedAssetsFreeOfFeatureModelImports : MethodCheck about sharedAssets {
      doc /* No System 1 `shared-assets/` package imports a PLEML `#featureTree` or `#featureConfiguration` package or owns a `#FeatureBinding` or `#DerivedVariantBinding` dependency. */
      :>> check = "sharedAssetsFreeOfFeatureModelImports";
    }
  }

  action def PublishViews :> IncrementStep {
    doc /* Which views expose living model content to address the concerns their viewpoints frame?
         * PublishViews deliberately reuses MethodPhase::phase11_baseline for
         * continuous view-publication checks in living domains. Baseline closure
         * records live in configuration-management/baselines/ and Git tags
         * without requiring a model-resident IncrementBaselineDecision. */
    attribute :>> phase = MethodPhase::phase11_baseline;
    in concern concerns[0..*];
    out view publishedViews[0..*];
    out item openGaps[0..*] : IncrementGap;

    metadata livingViewFramesConcern : MethodCheck about publishedViews {
      doc /* Each published view of a living domain has a viewpoint that frames a concern. */
      :>> check = "viewpointFramesConcern";
    }
    metadata livingViewExposesContent : MethodCheck about publishedViews {
      doc /* Each published view of a living domain, or an owned sub-view, exposes model content. */
      :>> check = "exposesModelContent";
    }
    metadata livingOpenGapStatesDisposition : MethodCheck about openGaps {
      doc /* Each open `IncrementGap` in a living domain states an explicit `accepted` or `deferred` disposition and never remains `invalidated`. */
      :>> check = "livingOpenGapStatesDisposition";
    }
    metadata livingConcernAnsweredInDomain : MethodCheck about concerns {
      doc /* Advisory: each SAF-typed concern in a living domain is framed by a viewpoint of its SAF domain. */
      :>> check = "concernAnsweredInDomain";
      :>> advisory = true;
    }
  }

  action def LivingModelWorkflow {
    doc /* Continuous engineering workflow for living shared-asset domains and
         * product models (ADR 0029). It runs engineering Phases 1 to 10, PLEML
         * product-model validation, and View Publication without per-increment
         * framing charters or model-resident baseline decisions.
         * Viewpoints frame stakeholder concerns. Living views address those
         * concerns and may expose assumptions as items. They need no separate
         * increment framing tree.
         * Evaluate each context separately. A story needs a context but a
         * domain can have several. A functional requirement needs a function
         * in the domain. Do not count functions of an integrated subsystem.
         * Each active architecture step checks the same domain allocations.
         * A verification case can verify a requirement in another domain.
         * Product discovery and receipt parity replace the two legacy
         * configured-product population and configuration checks.
         * Before closing each increment, review each affected path upwards
         * until no further impact remains. Compare sibling functions at each
         * boundary for common work, shared inputs and competing requests.
         * Record the decision and rationale in the baseline record outside
         * the model. The review is mandatory. Moving responsibility is not.
         * Continuous domain checks do not decide whether to consolidate. */
    first start;
    then action frameConcerns[0..1] : FrameConcerns;
    then action specifyOperationalContext[0..1] : SpecifyOperationalContext;
    then action classifyCapabilities[0..1] : ClassifyCapabilities;
    then action elaborateNeeds[0..1] : ElaborateNeeds;
    then action specifyRequirements[0..1] : SpecifyRequirements;
    then action defineFunctionalArchitecture[0..1] : DefineFunctionalArchitecture;
    then action defineLogicalArchitecture[0..1] : DefineLogicalArchitecture;
    then action definePhysicalRealization[0..1] : DefinePhysicalRealization;
    then action defineVariabilityAndConfiguration[0..1] : DefineVariabilityAndConfiguration;
    then action validateProductModel[0..1] : ValidateProductModel;
    then action planVerificationAndEvidence[0..1] : PlanVerificationAndEvidence;
    then action publishViews[0..1] : PublishViews;
    then done;

    flow from frameConcerns.concerns to elaborateNeeds.concerns;
    flow from elaborateNeeds.needs to specifyRequirements.needs;
    flow from specifyRequirements.requirements to planVerificationAndEvidence.requirements;
    flow from frameConcerns.concerns to publishViews.concerns;
  }
}

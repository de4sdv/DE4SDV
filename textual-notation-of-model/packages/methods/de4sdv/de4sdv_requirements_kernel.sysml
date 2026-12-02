/*
 * DE4SDV requirements and problem-statement kernel.
 *
 * This package adapts the selected upstream problem-statement and
 * requirements-management seams for DE4SDV. It defines needs, design-input
 * requirement candidates, evidence contracts, and regulatory constraint
 * candidates without bundling increment governance or operational context.
 */

package DE4SDV_RequirementsKernel {
  doc hasRelevantArchitectureOntologyDefinition /* Reverse relevance: an incoming dependency from an architecture element (part, action,
   * or their definitions) that is derived from or traces to the requirement. Sources
   * grounded in the MemberProduct kernel lineage (resolved through the governed kernel
   * mapping, never by bare name) are excluded — configured-product traces are product-line
   * relationships, not architecture relevance. */
  comment about hasRelevantArchitectureOntologyDefinition /* The incoming-dependency mapping served from the frozen
   * records stays PartUsage/PartDefinition/ActionUsage/ActionDefinition with
   * MemberProduct-lineage exclusions. No Interface widening, stronger relation or consumer
   * rewiring. */


  doc specifiesFunctionOntologyDefinition /* Requirement-to-function relevance: a dependency from a draft requirement candidate to
   * the functional action or flow responsibility that addresses it. Relevance only — not
   * satisfaction, allocation, or verification. */
  comment about specifiesFunctionOntologyDefinition /* Existing requirement-to-function dependency/relevance signature and target filter
   * remain unchanged. No allocation, satisfaction or verification claim is introduced. */


  doc derivedRequirementsOfNeedOntologyDefinition /* Inverse navigation of derivesRequirementFromNeed over the SAME discriminator witness:
   * the need N is the design-input origin of the derived requirement R. This predicate
   * declares no new model fact; it reuses the identical DerivesFromNeed connection
   * traversed in the reverse direction, with the same lineage grounding and fail-closed
   * closure semantics. */
  comment about derivedRequirementsOfNeedOntologyDefinition /* The navigation served from the frozen records over the
   * identical DerivesFromNeed witness is unchanged; no additional model fact or executable
   * mapping. */


  doc derivesRequirementFromNeedOntologyDefinition /* Requirement R is derived from stakeholder need N. Design-input derivation; direction R
   * -> N. No satisfaction, allocation, verification, evidence, or acceptance claim.
   * Grounded in the DE4SDV application connection definition DerivesFromNeed: the Need
   * grounds the `need` end, the derived design requirement grounds the `derivedRequirement`
   * end. DE4SDV's Requirement -> Need query is inverse navigation over that native witness. */
  comment about derivesRequirementFromNeedOntologyDefinition /* The predicate signature served from the frozen records,
   * the native DerivesFromNeed witness and the inverse query direction are unchanged;
   * documentation only. */


  doc VerificationMethodOntologyDefinition /* A method used to check requirement satisfaction. Carried natively by VerificationMethod
   * metadata with the standard method-kind vocabulary (inspect, demo, test, analyze), per
   * the ADR 0009 amendment. */
  comment about VerificationMethodOntologyDefinition /* ODE4HERA requirements-management verificationMethod and standard VerificationMethodKind
   * remain the accepted external/library authority; no library copy or new method-kind
   * vocabulary. */
  comment about VerificationMethodOntologyDefinition /* Grounding record (native library adoption).
   * Two distinct representations, never merged: (1) metadata — the Systems Library
   * VerificationCases package declares metadata def VerificationMethod with
   * attribute kind : VerificationMethodKind[1..*] (inspect, analyze, demo, test);
   * models annotate verification-case steps with it, for example
   * @VerificationMethod{ kind = test; }; (2) attribute mapping — the ODE4HERA
   * requirements-management attribute verificationMethod set on requirement usages
   * records the planned method for a requirement. The metadata annotates how a
   * verification case checks; the attribute records requirement planning data. Neither
   * is a verification result, evidence status or acceptance. No library type is copied. */
  comment usesVerificationMethodVocabularyRole about VerificationMethodOntologyDefinition /* Vocabulary
   * role of the reviewed relationship usesVerificationMethod: domain VerificationCase,
   * range VerificationMethod. Native grounding: the normative SysML VerificationCases
   * library, where the VerificationMethod metadata annotating a verification case (or
   * its steps) carries the method kind. This comment records the model-resident home
   * only: no DE4SDV relationship definition, no sysml_mapping, no runtime traversal and
   * no change to the frozen VerificationCase or verifiedBy semantics. */


  doc VerificationCaseOntologyDefinition /* A planned or executed check that evaluates whether a requirement or model claim is
   * satisfied. */
  comment about VerificationCaseOntologyDefinition /* Native SysML VerificationCaseDefinition/VerificationCaseUsage (verification
   * def/verification) remain the representation. This documentation changes no traversal
   * signature served from the frozen records, and no objective, execution, result or
   * acceptance. */


  doc InterfaceOntologyDefinition /* A boundary or interaction point through which items, signals, services, or information
   * are exchanged. */
  comment about InterfaceOntologyDefinition /* Native SysML kinds remain PortDefinition/PortUsage and connection elements. This
   * documentation preserves the existing Interface meaning and does not widen
   * hasRelevantArchitecture. */


  doc PhysicalElementOntologyDefinition /* A physical, software, hardware, deployment, or platform element that realizes
   * conceptual elements or functions. */
  comment about PhysicalElementOntologyDefinition /* Native SysML kinds: PartDefinition/PartUsage in physical/software realization slices,
   * describing concrete software, hardware, deployment or platform roles. Phase 8 discovers
   * System 1 physical elements beneath #PhysicalEERealization, #PhysicalSoftwareRealization, or
   * #PhysicalRealization roots and resolves compute nodes through
   * DE4SDV_ExecutionEnvironments::ComputeNode; typing does not prove deployment or
   * execution. */


  doc LogicalElementOntologyDefinition /* A logical service, component, or responsibility grouping that realizes functions. */
  comment about LogicalElementOntologyDefinition /* Native SysML kinds: PartDefinition/PartUsage in logical-architecture slices, describing
   * technology-neutral service/component responsibilities. No additional LogicalElement
   * specialization taxonomy is introduced. */


  doc FunctionOntologyDefinition /* A behavior or transformation expected from the system or product-line architecture. */
  comment about FunctionOntologyDefinition /* Native SysML kinds: ActionDefinition/ActionUsage (action defs/usages), with
   * StateDefinition/StateUsage and behavior definitions where appropriate. No existing
   * functional element must specialize a new Function type; this is a documentation
   * umbrella. */


  doc ArchitectureElementOntologyDefinition /* Any model element used to describe system context, function, logical realization,
   * physical/software realization, interface, or behavior. */
  comment about ArchitectureElementOntologyDefinition /* Native SysML kinds: PartDefinition/PartUsage for structural constituents;
   * ActionDefinition/ActionUsage and StateDefinition/StateUsage for behavior;
   * PortDefinition/PortUsage and ConnectionDefinition/ConnectionUsage for interfaces. This
   * is a documentation umbrella, not a parallel type taxonomy. hasRelevantArchitecture
   * remains restricted to PartUsage, PartDefinition, ActionUsage and ActionDefinition;
   * Interface is not added to that executable filter. */


  private import DE4SDV_SYSMODAdapter::*;

  /* Re-exported so feature packages can assign `attribute :>> status =
   * ReqStatus::...` (ADR 0009) without importing the adapter directly. */
  public import ReqStatus;

  /* Re-exported so feature packages can assign `attribute :>>
   * verificationStatus = VVStatus::...` (ADR 0009 amendment) without
   * importing the adapter directly. */
  public import VVStatus;

  requirement def ProblemStatement {
    doc /* The problem that is to be solved by the system or increment, modeled as a requirement. */
  }

  requirement def StakeholderNeedCandidate :> RequirementsManagementAttributeBase {
    private doc ontologyDefinition /* Stakeholder-expressed problem-space intent, before conversion into design input
     * requirements. The kernel models needs as requirement usages of
     * StakeholderNeedCandidate specializations carrying the ADR 0009 attribute set. */
    doc /* Stakeholder-expressed problem-space intent, before conversion into design-input requirements. Inherits the NRM Chapter 15 attribute set adopted via ADR 0009. */
  }

  requirement def RequirementCandidate :> SYSMODRequirementBase, RequirementsManagementAttributeBase {
    private doc ontologyDefinition /* A verifiable design input obligation or constraint derived from needs, standards, or
     * architecture decisions. The kernel models requirement candidates on the SYSMOD
     * requirement seam with ADR 0009 attributes. */
    doc /* A verifiable design input obligation or constraint derived from needs, standards, or architecture decisions.
         * Generic base for design-input requirement candidates before acceptance.
         * Specializes the SYSMOD requirement seam, inheriting obligation,
         * stability, and motivation metadata for requirement candidates.
         * DE4SDV candidate lifecycle semantics remain local. */
    attribute successCriteria : ScalarValues::String[0..1] {
      doc /* System verification success criteria: the observable conditions under which verification shows
           * this requirement is met. A test-verdict criterion, not an acceptance decision. */
    }
  }

  requirement def FunctionalRequirementCandidate :> RequirementCandidate {
    doc /* Candidate requirement for functional behavior. */
  }

  comment hasAcceptanceCriterionVocabularyRole about AcceptanceCriterion /* The criterion
   * role in a native verification objective is distinguished by
   * AcceptanceCriterion typing/specialization, not a criterion name. This
   * is a test-verdict criterion, not acceptance under
   * de4sdv.acceptance.maintainer-decision.v1. No cardinality or executable
   * predicate mapping is introduced here. */

  requirement def AcceptanceCriterion {
    doc /* A condition used to decide whether a verification result, validation result, evidence artifact, or increment output is acceptable for its stated purpose. */
    /* Test-verdict criterion, not an authorized acceptance decision under
     * de4sdv.acceptance.maintainer-decision.v1. Typing supplies no result,
     * approval or acceptance; policy decisions remain separate records. */
    comment /* Kept only in the records of closed increments. New work declares no
             * AcceptanceCriterion elements: each requirement states its success criteria
             * in RequirementCandidate::successCriteria. */
  }

  requirement def EvidenceContract :> RequirementCandidate {
    doc /* A requirement usage that defines the bounded observations, acceptance
         * boundary, and retained-evidence obligations for a verification case. An
         * evidence contract is planning vocabulary, not proof that a product
         * requirement is verified. */
    /* Specialized by the eight AEBS evidence-contract definitions:
     * OverrideEvidenceContract, DegradedInputEvidenceContract,
     * BicycleEvidenceContract, NominalEvidenceContractRequirement,
     * RegulatoryCriterionEvidenceContract, NonActivationEvidenceContract,
     * PedestrianEvidenceContract and PartialInterventionEvidenceContract.
     * MiddlewareAcceptanceCriterion is an AcceptanceCriterion only, so
     * acceptance-criterion typing never makes a requirement an evidence
     * contract. This specialization closure is the evidence-contract
     * population that the hasRelevantEvidenceContract discriminator lists. A
     * new evidence contract joins that list in the kernel-vocabulary admission
     * and also updates the ADR 0020 population tests. The runtime requires the
     * served model to hold as many specializing definitions as the declared
     * closure; set equality is checked by the generator and the repository
     * test in CI, and by element id at release. The existing runtime
     * dependency mapping is unchanged. */
  }

  comment hasRelevantEvidenceContractVocabularyRole about EvidenceContract /* The
   * hasRelevantEvidenceContract range is discriminated by type lineage: a
   * target requirement usage is an evidence contract if and only if its
   * definition is in the specialization closure of this kernel
   * EvidenceContract, resolved through the governed kernel mapping, never by
   * a name, prefix or verification-membership heuristic. AcceptanceCriterion
   * typing, native verify memberships and EvidenceContractTraceability
   * candidates do not qualify. Relevance only: no verification, satisfaction,
   * evidence adequacy or acceptance. Vocabulary only at this revision; the
   * runtime predicate keeps its existing dependency mapping until a reviewed
   * consumer change adopts this discriminator. */

  requirement def RegulatoryConstraintCandidate :> RequirementsManagementAttributeBase {
    private doc ontologyDefinition /* A constraint or reference derived from a standard, regulation, or homologation-
     * relevant source, with controlled source identity and no compliance claim. */
    doc /* A constraint or reference derived from a standard, regulation, or homologation-relevant source, with controlled source identity and no compliance claim. Grounds the ontology RegulatoryConstraint class and R003 derivation targets. */
  }
}

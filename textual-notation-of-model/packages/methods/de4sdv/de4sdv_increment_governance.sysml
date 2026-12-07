/*
 * DE4SDV increment governance kernel.
 *
 * Reusable layer-framing, living-model decision/gap/assumption, and Stage 4
 * legacy increment-governance definitions (ADR 0029).
 */

package DE4SDV_IncrementGovernance {
  occurrence def EngineeringIncrement {
    doc /* A bounded DE4SDV work episode that changes, tests, or publishes engineering knowledge. */
  }

  enum def SystemLayer {
    doc /* Coarse ASELCM-style layer tag used to frame DE4SDV increments and their environments. */
    system1SDVProductLine {
      doc /* Configurable SDV product line and configured vehicle/software variants. */
    }
    system2EngineeringAndAssuranceSystem {
      doc /* DE4SDV model-based life-cycle engineering, assurance, simulation, and evidence system. */
    }
    system3OpenSourceGovernanceEcosystem {
      doc /* Open innovation ecosystem that governs, evolves, reviews, and improves DE4SDV. */
    }
  }

  part def System1SDVProductLine {
    doc /* Configurable SDV product line and configured vehicle/software variants. */
    attribute layer : SystemLayer = SystemLayer::system1SDVProductLine;
  }

  part def System2EngineeringAndAssuranceSystem {
    doc /* DE4SDV model-based life-cycle engineering, assurance, simulation, and evidence system. */
    attribute layer : SystemLayer = SystemLayer::system2EngineeringAndAssuranceSystem;
  }

  part def System3OpenSourceGovernanceEcosystem {
    doc /* Open innovation ecosystem that governs, evolves, reviews, and improves DE4SDV. */
    attribute layer : SystemLayer = SystemLayer::system3OpenSourceGovernanceEcosystem;
  }

  item def OperationalScopeBoundary {
    doc /* Boundary separating in-scope and out-of-scope content for an increment. */
  }

  item def InScopeItem {
    doc /* Scope item included in the current increment. */
  }

  item def OutOfScopeItem {
    doc /* Scope item explicitly deferred or excluded from the current increment. */
  }

  item def ArchitectureDecisionRecord {
    private doc ontologyDefinition /* A reviewed architecture or method decision recorded as an ADR in Git that can serve
     * as the semantic origin of a design-input requirement. */
    doc /* A reviewed architecture or method decision recorded as an ADR in Git that can serve as the semantic origin of a design-input requirement. Grounds the ontology ArchitectureDecisionRecord class and R003 derivation targets. */
  }

  comment ArchitectureDecisionRecordVocabularyRole about ArchitectureDecisionRecord /* External
   * boundary: ADR content is external (the Git documents under
   * docs/architecture-decisions/); the model has no authority over it and does
   * not mirror it. ArchitectureDecisionRecord is only the model-resident
   * reference identity and typing role for R003 derivation origins. Referencing
   * an ADR does not make its decision accepted or its status current. */

  /* Living shared-asset governance (ADR 0029): IncrementAssumption and
   * IncrementGap remain active inside textual-notation-of-model/packages/shared-assets/<domain>/.
   * Per-increment framing items (EngineeringIncrement, InScopeItem,
   * OutOfScopeItem, IncrementScope, IncrementEngineeringQuestion,
   * IncrementLifecycleDecision, IncrementBaselineDecision) remain in dual-mode
   * transition for packages/features/ until Stage 5 retires legacy charters. */

  item def IncrementAssumption {
    doc /* A stated condition treated as true for the purpose of an increment, model, scenario, analysis, or evidence record. */
  }

  item def IncrementGap {
    doc /* A known missing trace link, missing evidence item, unresolved uncertainty, or unproven claim that must not be hidden. */
    attribute disposition : LifecycleDisposition[0..1] {
      doc /* Legacy Stage 4 Phase 11 disposition while an unmigrated increment gap stays open. Living shared-asset gaps remain open without a model-resident baseline disposition. */
    }
  }

  item def IncrementScope {
    doc /* Scope boundary for an engineering increment. */
  }

  item def IncrementEngineeringQuestion {
    doc /* The engineering question that an increment answers. */
  }

  item def IncrementLifecycleDecision {
    doc /* A lifecycle decision that an increment supports (accepted, deferred, or invalidated). */
  }

  item def IncrementBaselineDecision :> IncrementLifecycleDecision {
    doc /* The lifecycle decision of phase 11: what the baseline of the increment accepts, defers or invalidates. It is not the framing decision of phase 0, which states the decision that the increment is to support. Its disposition states the decision. Its typing identifies it, never a name: a BL identifier in its short name names the record and does not make it a baseline decision. No check reads the baseline register, and the model does not mirror it. No acceptance under de4sdv.acceptance.maintainer-decision.v1, no compliance and no certification claim follows from it. */
    attribute disposition : LifecycleDisposition {
      doc /* What the baseline decision does with the result of the increment. */
    }
  }

  enum def LifecycleDisposition {
    doc /* The disposition that a baseline decision gives the result of an increment or an open gap (accepted, deferred, or invalidated). It is no evidence status, no verdict and no acceptance record. */
    accepted {
      doc /* The baseline accepts the item for its stated scope. An accepted open gap stays open: the baseline keeps it visible as a known limit. */
    }
    deferred {
      doc /* The baseline moves the item to a later slice or increment. */
    }
    invalidated {
      doc /* The item does not hold, and the baseline withdraws it. */
    }
  }

  item def MissingRealizationRecord {
    doc /* A record of a missing or blocked realization allocation for a conceptual element. */
  }

  item def BlockedRealizationBranchRecord {
    doc /* A record of a realization branch blocked by a source defect or gap. */
  }

  item def SourceContributionRecord {
    doc /* Record of an observable source contribution to a partial realization. */
  }

  item def DE4SDVEvidenceBaseline {
    private doc ontologyDefinition /* A reviewed and controlled state of model, evidence, configuration, or publication
     * artifacts. */
    doc /* A reviewed and controlled state of model, evidence, configuration, or publication artifacts, referenced without implying accepted evidence. */
  }

  comment BaselineVocabularyRole about DE4SDVEvidenceBaseline /* External
   * boundary: baseline content is external (Git revisions and the identified
   * baseline manifest); the model has no authority over it and keeps no second
   * mutable baseline list. DE4SDVEvidenceBaseline is only the model-resident
   * reference identity and its claim boundary: it describes what is referenced,
   * not who grants approval, and no rename is implied. */

  comment capturedInBaselineVocabularyRole about DE4SDVEvidenceBaseline /* External
   * boundary for capturedInBaseline (EvidenceArtifact to Baseline): membership
   * is exact inclusion of the artifact version identity in the identified
   * immutable manifest under de4sdv.baseline-manifest-reference/v1; content
   * external, no authority. A different revision of the same artifact is not
   * included, inclusion never approves evidence, and no traversal is
   * implemented. */
}

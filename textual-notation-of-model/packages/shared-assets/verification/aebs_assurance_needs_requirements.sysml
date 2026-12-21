// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// The split retains the statements and their status. No run or product verdict follows.
package DE4SDV_AEBSAssuranceNeedsRequirements {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_OperationalContext::SystemContext;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_TraceVocabulary::*;
  private import DE4SDV_AEBSFunctionalArchitecture::vehicleTargetAEBSFunctionalFlow;
  private import DE4SDV_MethodViewpoints::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  // Each statement governs engineering work, not the member or the visualization instrument.
  // EngineeringIncrement is the controlled subject type. No increment or charter is instantiated.

  requirement <'N-AEBS-002'> needExplicitOperationalBoundary : StakeholderNeedCandidate {
    doc /* N-AEBS-002 draft System 2 need. */
    subject increment : EngineeringIncrement;
    stakeholder systemsEngineer : SystemsEngineer;
    require constraint statement { language "English" /* Systems engineers need the DE4SDV AEBS increment to keep its operational boundary, assumptions, source constraints, and out-of-scope cases explicit while draft requirements are derived. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "DE4SDV method increment workflow";
    attribute :>> rationale = "Boundary and assumption visibility is a review precondition for derived requirements.";
  }
  requirement <'N-AEBS-003'> needProductLineClassification : StakeholderNeedCandidate {
    doc /* N-AEBS-003 draft System 2 need. */
    subject increment : EngineeringIncrement;
    stakeholder productLineEngineer : ProductLineEngineer;
    require constraint statement { language "English" /* Product-line engineers need the DE4SDV AEBS increment to keep AEBS classified as a common capability, with native SysML v2 variation and variant choices modeled separately without weakening the System 1 capability. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "DE4SDV method increment workflow; MBPLE feature-model conventions";
    attribute :>> rationale = "Common-capability vs variant classification must stay explicit for product-line derivation.";
  }
  requirement <'N-AEBS-004'> needVisibleRegulatoryAssumptions : StakeholderNeedCandidate {
    doc /* N-AEBS-004 draft System 2 need. */
    subject increment : EngineeringIncrement;
    stakeholder complianceEngineer : ComplianceEngineer;
    require constraint statement { language "English" /* Compliance engineers need the DE4SDV AEBS increment to keep regulatory assumptions, controlled source references, and open applicability and interpretation gaps visible without implying compliance or type approval. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "DE4SDV compliance workflow; SRC-UNECE-R152 controlled source identity";
    attribute :>> rationale = "Regulatory applicability must be visible and unresolved without implying compliance.";
  }
  requirement <'N-AEBS-005'> needRequirementVVPlanning : StakeholderNeedCandidate {
    doc /* N-AEBS-005 draft System 2 need. */
    subject increment : EngineeringIncrement;
    stakeholder verificationEngineer : VerificationEngineer;
    require constraint statement { language "English" /* Verification engineers need the DE4SDV AEBS increment to maintain a separate controlled V&V planning attachment for each draft AEBS requirement without changing the product obligation. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "DE4SDV verification and assurance workflow";
    attribute :>> rationale = "V&V planning attachments are kept separate from normative requirement text.";
  }
  requirement <'REQ-AEBS-006'> reqKeepProductLineClassificationExplicit : RequirementCandidate {
    doc /* REQ-AEBS-006 System 2 candidate. */
    doc verificationPlan /* REQ-AEBS-006: product-line model constraint. Criterion gap: none.
     * Use classificationInspection to review each behavior and scope element against
     * the scope and feature model. */
    subject increment : EngineeringIncrement;
    require constraint statement { language "English" /* The DE4SDV AEBS increment shall keep common-capability, feature, and native SysML v2 variation and variant classifications explicit for each AEBS behavior or scope element in its model baseline. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "Derived from N-AEBS-003";
    attribute :>> rationale = "Makes the classification need enforceable on the increment baseline.";
    attribute :>> successCriteria = "For every AEBS behavior and scope element, the baseline states how common capability, feature, variation and variant apply. No classification is missing or conflicts with the governed scope and feature model.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-007'> reqTraceRequirementVVAndGaps : RequirementCandidate {
    doc /* REQ-AEBS-007 System 2 candidate. */
    doc verificationPlan /* REQ-AEBS-007: assurance traceability constraint. Criterion gap: none.
     * Use requirementTraceInspection to check the register against the model at the
     * same revision. */
    subject increment : EngineeringIncrement;
    require constraint statement { language "English" /* The DE4SDV AEBS increment shall maintain separate trace links from each draft AEBS requirement to its source, stakeholder need, unresolved gaps, validation reference, and controlled V&V planning attachment. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "Derived from N-AEBS-004 and N-AEBS-005";
    attribute :>> rationale = "Traceability is the mechanism that keeps regulatory assumptions and V&V planning visible.";
    attribute :>> successCriteria = "For every draft AEBS requirement, separate links resolve to the correct source, stakeholder need, unresolved gaps, validation reference and controlled V&V planning attachment. No applicable link is missing or misdirected.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-S2-001'> reqTraceEvidenceContractsToControlledBoundary : RequirementCandidate {
    doc /* REQ-AEBS-S2-001 System 2 evidence-contract candidate derived only from N-AEBS-002. */
    doc verificationPlan /* REQ-AEBS-S2-001: evidence-contract traceability constraint. Criterion gap: none.
     * Use contractBoundaryInspection to check each contract against its own boundary,
     * including contracts without runs. */
    subject increment : EngineeringIncrement;
    require constraint statement { language "English" /* The DE4SDV AEBS increment shall maintain trace links from each AEBS evidence contract to its controlled operational boundary, assumptions, source constraints, and exclusions. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "Derived from N-AEBS-002";
    attribute :>> rationale = "Evidence contracts are only reviewable against their controlled operational boundary.";
    attribute :>> successCriteria = "For every AEBS evidence contract, links resolve to its controlled operational boundary, assumptions, source constraints and exclusions. No applicable target is missing or belongs to a different scope or revision.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  // Each connection runs from the parent need to the draft requirement.
  connection reqKeepProductLineClassificationExplicitDerivedFromProductLineClassification : DerivesFromNeed connect needProductLineClassification to reqKeepProductLineClassificationExplicit;
  connection reqTraceRequirementVVAndGapsDerivedFromVisibleRegulatoryAssumptions : DerivesFromNeed connect needVisibleRegulatoryAssumptions to reqTraceRequirementVVAndGaps;
  connection reqTraceRequirementVVAndGapsDerivedFromRequirementVVPlanning : DerivesFromNeed connect needRequirementVVPlanning to reqTraceRequirementVVAndGaps;
  connection reqTraceEvidenceContractsToControlledBoundaryDerivedFromExplicitOperationalBoundary : DerivesFromNeed connect needExplicitOperationalBoundary to reqTraceEvidenceContractsToControlledBoundary;

  // These candidate specification links do not assign responsibility.
  dependency reqTraceRequirementVVAndGapsTracedToRecordEvidenceCandidate
    from reqTraceRequirementVVAndGaps
    to vehicleTargetAEBSFunctionalFlow::recordEvidence;
  dependency reqKeepProductLineClassificationExplicitTracedToFunctionalSliceCandidate
    from reqKeepProductLineClassificationExplicit
    to vehicleTargetAEBSFunctionalFlow;

  action def MaintainAEBSRequirementTraces {
    doc /* Maintain the source, need, gap, validation and verification planning links
     * for each draft requirement. A vehicle event cannot establish these links. */
  }
  #LogicalArchitecture part def AEBSTraceStewardshipLogicalSystem {
    doc /* The team controls the trace register for one revision of the work under review.
     * It supplies that revision and register to reviewers without prescribing a tool or storage medium. */
    ref occurrence controlledWork : EngineeringIncrement;
    attribute baselineRevision : ScalarValues::String;
    attribute traceRegisterLocation : ScalarValues::String;
  }
  part def AEBSAssuranceTeam {
    action maintainTraces : MaintainAEBSRequirementTraces;
    part traceStewardship : AEBSTraceStewardshipLogicalSystem;
  }
  part assuranceContext : SystemContext {
    doc /* The engineering team maintains the increment baseline. Neither the
     * vehicle nor the visualization instrument owns this work. */
    part engineeringTeam : AEBSAssuranceTeam :>> systemOfInterest;
  }
  allocation reqEvidenceResponsibility
    allocate reqTraceRequirementVVAndGaps
    to assuranceContext.engineeringTeam.maintainTraces;
  allocation traceMaintenanceResponsibility
    allocate assuranceContext.engineeringTeam.maintainTraces
    to assuranceContext.engineeringTeam.traceStewardship;

  occurrence operationalBoundaryValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-002, N-AEBS-002: planned inspection.
     * Are assumptions and out-of-scope cases still visible after requirements are derived?
     * Output: planned boundary/assumption review checklist. No execution, result or acceptance. */
  }
  connection operationalBoundaryValidationPlanning : ValidationPlanningAssociation
    connect needExplicitOperationalBoundary to operationalBoundaryValidationPlan;
  occurrence productLineClassificationValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-003, N-AEBS-003: planned inspection.
     * Does the requirement set keep AEBS framed as product-line common capability while deferring variable
     * realization choices to native SysML v2 variation and variant modeling?
     * Output: planned product-line classification review note. No execution, result or acceptance. */
  }
  connection productLineClassificationValidationPlanning : ValidationPlanningAssociation
    connect needProductLineClassification to productLineClassificationValidationPlan;
  occurrence regulatoryAssumptionValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-004, N-AEBS-004: planned inspection.
     * Are regulatory assumptions traceable without compliance wording or copied source text?
     * Output: planned regulatory-assumption review note. No execution, result or acceptance. */
  }
  connection regulatoryAssumptionValidationPlanning : ValidationPlanningAssociation
    connect needVisibleRegulatoryAssumptions to regulatoryAssumptionValidationPlan;
  occurrence requirementVVPlanningValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-005, N-AEBS-005: planned inspection.
     * Does every requirement have a separate controlled V&V planning attachment and visible unresolved
     * criteria gaps?
     * Output: planned requirements V&V inspection record. No execution, result or acceptance. */
  }
  connection requirementVVPlanningValidationPlanning : ValidationPlanningAssociation
    connect needRequirementVVPlanning to requirementVVPlanningValidationPlan;

  concern productLineCapabilityClassificationConcern : ProductLineCapabilityClassificationConcern {
    doc /* Product-line engineers, systems engineers and open-source reviewers distinguish common behavior from deferred choices. */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern regulatoryScopeWithoutComplianceClaimConcern : RegulatoryScopeWithoutComplianceClaimConcern {
    doc /* Compliance engineers, verification engineers and open-source reviewers need the regulatory source and limits without a compliance claim. */
    subject;
    stakeholder complianceEngineer : ComplianceEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern aebsAssuranceStakeholderNeedsConcern : StakeholderNeedsConcern {
    subject increment : EngineeringIncrement;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }
  concern aebsAssuranceRequirementTraceConcern : RequirementTraceConcern {
    subject increment : EngineeringIncrement;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsProductLineClassificationView {
    viewpoint selected : ProductLineClassificationViewpoint {
      frame productLineCapabilityClassificationConcern;
    }
    expose DE4SDV_AEBSProductLineScope::initialCommonCoreEngineeringContent::vehicleTargetAEBS;
    expose DE4SDV_AEBSProductLineScope::deferredVariabilitySet::expandedAEBSCapabilityVariability;
    expose DE4SDV_AEBSNeedsRequirements::pedestrianTargetGap;
    expose DE4SDV_AEBSNeedsRequirements::bicycleTargetGap;
    render asTreeDiagram;
  }

  view aebsRegulatoryScopeView {
    viewpoint selected : RegulatoryScopeViewpoint {
      frame regulatoryScopeWithoutComplianceClaimConcern;
    }
    expose DE4SDV_AEBSNeedsRequirements::controlledR152Revision2Source;
    expose DE4SDV_AEBSNeedsRequirements::regulatoryApplicabilityGap;
    expose DE4SDV_AEBSNeedsRequirements::quantifiedThresholdGap;
    expose DE4SDV_AEBSNeedsRequirements::pedestrianTargetGap;
    expose DE4SDV_AEBSNeedsRequirements::bicycleTargetGap;
    render asTreeDiagram;
  }

  view aebsAssuranceStakeholderNeedsView : TVD::TableView {
    viewpoint selectedStakeholderNeedsViewpoint : StakeholderRequirementDefinitionViewpoint {
      frame aebsAssuranceStakeholderNeedsConcern;
      frame productLineCapabilityClassificationConcern;
      frame regulatoryScopeWithoutComplianceClaimConcern;
    }
    expose needExplicitOperationalBoundary;
    expose needProductLineClassification;
    expose needVisibleRegulatoryAssumptions;
    expose needRequirementVVPlanning;
    filter @ SysML::RequirementUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 400;
    view ID :> columnViews {
      attribute :>> featureToRender = CT::reqId;
    }
    view Need :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view Statement :> columnViews {
      attribute :>> featureToRender = CT::constraintLanguage {
        attribute constraintName = "statement";
        attribute constraintType = CL::ConT::required;
        attribute constraintLanguage = "English";
      }
    }
    view Source :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "source";
      }
    }
  }

  view aebsAssuranceRequirementsView : TVD::TableView {
    viewpoint selectedRequirementsViewpoint : SystemRequirementDefinitionViewpoint {
      frame aebsAssuranceRequirementTraceConcern;
    }
    expose reqKeepProductLineClassificationExplicit;
    expose reqTraceRequirementVVAndGaps;
    expose reqTraceEvidenceContractsToControlledBoundary;
    filter @ SysML::RequirementUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 500;
    view ID :> columnViews {
      attribute :>> featureToRender = CT::reqId;
    }
    view Requirement :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view Statement :> columnViews {
      attribute :>> featureToRender = CT::constraintLanguage {
        attribute constraintName = "statement";
        attribute constraintType = CL::ConT::required;
        attribute constraintLanguage = "English";
      }
    }
    view Source :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "source";
      }
    }
    view Rationale :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "rationale";
      }
    }
    view Method :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationMethod";
      }
    }
    view Status :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationStatus";
      }
    }
  }
}

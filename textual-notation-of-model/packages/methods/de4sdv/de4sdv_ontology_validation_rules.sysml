/* DE4SDV ontology validation rules (DE4SDV-ONT-R001 to DE4SDV-ONT-R010).
 * Each rule is a passive item record binding a rule identifier, statement,
 * and current enforcement status (workflow check identifier, "review", or
 * "none"). The repository gate verifies every cited rule identifier and
 * every named workflow check identifier. */

package DE4SDV_OntologyValidationRules {
  doc /* Model-resident validation rule records for DE4SDV. Each record states
       * one rule and its current enforcement target without claiming
       * conformance, compliance, or acceptance. */

  private import ScalarValues::*;

  item def OntologyValidationRule {
    doc /* Passive validation-rule record with identifier, statement, and
         * enforcement target (a workflow check identifier, "review", or
         * "none"). */
    attribute ruleId : String;
    attribute statement : String;
    attribute enforcedBy : String;
  }

  item <'DE4SDV-ONT-R001'> ontologyRuleR001 : OntologyValidationRule {
    doc /* Feature-catalogue review judges whether a candidate distinguishes
         * member products. Phase 3 featureDeltaOnly makes no variability
         * claim. */
    attribute :>> ruleId = "DE4SDV-ONT-R001";
    attribute :>> statement = "Every Feature shall distinguish at least one member product from another member product.";
    attribute :>> enforcedBy = "review";
  }

  item <'DE4SDV-ONT-R002'> ontologyRuleR002 : OntologyValidationRule {
    doc /* Kernel viewpoint selections no longer exist. Phase 1 framedByViewpoint
         * checks concern framing, while out-of-scope viewpoints remain in
         * framing review. */
    attribute :>> ruleId = "DE4SDV-ONT-R002";
    attribute :>> statement = "Every EngineeringIncrement shall identify selected SAF viewpoints and out-of-scope viewpoints.";
    attribute :>> enforcedBy = "review";
  }

  item <'DE4SDV-ONT-R003'> ontologyRuleR003 : OntologyValidationRule {
    doc /* Blocking phase 5 check enforces DerivesFromNeed to a need. Model
         * sync point 6 also checks regulatory-constraint and ADR origins. */
    attribute :>> ruleId = "DE4SDV-ONT-R003";
    attribute :>> statement = "Every Requirement in a feature increment shall trace to at least one Need, RegulatoryConstraint, or ArchitectureDecisionRecord.";
    attribute :>> enforcedBy = "derivesRequirementFromNeed";
  }

  item <'DE4SDV-ONT-R004'> ontologyRuleR004 : OntologyValidationRule {
    doc /* No workflow check inspects compliance-claim maturity. Evidence-register
         * review and slice-level claim tests enforce this rule. */
    attribute :>> ruleId = "DE4SDV-ONT-R004";
    attribute :>> statement = "Every compliance-oriented claim shall be marked as draft, planned, example, verified, or accepted.";
    attribute :>> enforcedBy = "review";
  }

  item <'DE4SDV-ONT-R005'> ontologyRuleR005 : OntologyValidationRule {
    doc /* Phase 3 featureDeltaOnly rejects CommonProductLineCapability records.
         * Product-line review judges whether a feature candidate is actually
         * common. */
    attribute :>> ruleId = "DE4SDV-ONT-R005";
    attribute :>> statement = "Common capabilities shall not be modeled as Features unless they distinguish member products.";
    attribute :>> enforcedBy = "review";
  }

  item <'DE4SDV-ONT-R006'> ontologyRuleR006 : OntologyValidationRule {
    doc /* Phase 5 oneVerificationMethodKind checks requirements, not
         * VerificationCase declarations. Slice verification tests and V&V
         * review check verification cases. */
    attribute :>> ruleId = "DE4SDV-ONT-R006";
    attribute :>> statement = "Every VerificationCase shall identify a verification method and at least one acceptance criterion or open gap.";
    attribute :>> enforcedBy = "review";
  }

  item <'DE4SDV-ONT-R007'> ontologyRuleR007 : OntologyValidationRule {
    doc /* Blocking phase 4 check hasValidationScenario covers the opposite
         * direction from each need to a scenario. Checking every validation
         * scenario for a linked need remains in V&V review. */
    attribute :>> ruleId = "DE4SDV-ONT-R007";
    attribute :>> statement = "Every ValidationScenario shall identify the Need or stakeholder concern whose fitness-for-use it evaluates.";
    attribute :>> enforcedBy = "review";
  }

  item <'DE4SDV-ONT-R008'> ontologyRuleR008 : OntologyValidationRule {
    doc /* No workflow check inspects status attributes on EvidenceArtifact
         * records. Advisory evidenceRecordOrStatus checks VerificationCase
         * through external hasEvidence. */
    attribute :>> ruleId = "DE4SDV-ONT-R008";
    attribute :>> statement = "Every EvidenceArtifact shall carry an explicit status value.";
    attribute :>> enforcedBy = "none";
  }

  item <'DE4SDV-ONT-R009'> ontologyRuleR009 : OntologyValidationRule {
    doc /* No executable workflow check evaluates AssuranceClaim evidence support
         * or open-gap coverage. */
    attribute :>> ruleId = "DE4SDV-ONT-R009";
    attribute :>> statement = "Every AssuranceClaim shall be supported by evidence or recorded as an open gap.";
    attribute :>> enforcedBy = "none";
  }

  item <'DE4SDV-ONT-R010'> ontologyRuleR010 : OntologyValidationRule {
    doc /* No executable workflow check reads variation-point declarations yet. */
    attribute :>> ruleId = "DE4SDV-ONT-R010";
    attribute :>> statement = "Product-line variation points represented in SysML v2 shall use native variation with owned variant usages; do not substitute a generic variation-point part taxonomy.";
    attribute :>> enforcedBy = "none";
  }
}

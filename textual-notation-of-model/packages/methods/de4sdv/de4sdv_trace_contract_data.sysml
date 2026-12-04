/*
 * DE4SDV trace-vocabulary contract data.
 *
 * Model-resident contract instances describing the active trace relations,
 * retired relation names, and contract schema version. Separating these
 * configuration records from DE4SDV_TraceVocabulary keeps vocabulary
 * definitions free of contract instances.
 */

package DE4SDV_TraceContractData {
  private import DE4SDV_TraceVocabulary::*;

  item version : TraceVocabularyVersionRecord {
    attribute :>> version = "de4sdv.relationship-successor/v2";
    attribute :>> supersedes = "Function-to-LogicalElement allocatedTo signature; historical provenance constrainedBy; stronger realizedBy/deployedTo active claims; marker-based allocation supertypes";
  }

  item requirementAllocation : TraceRelationRecord {
    attribute :>> predicate = "allocatedTo";
    attribute :>> carrier = "";
    attribute :>> mechanism = TraceRelationMechanism::nativeAllocation;
    attribute :>> strength = TraceRelationStrength::responsibilityAllocation;
    attribute :>> sourceClass = "Requirement";
    attribute :>> targetClass = "Function";
    attribute :>> sourceUsage = TraceEndpointUsageKind::RequirementUsage;
    attribute :>> targetUsage = TraceEndpointUsageKind::ActionUsage;
    attribute :>> inverse = "";
  }
  item functionAllocation : TraceRelationRecord {
    attribute :>> predicate = "allocatedTo";
    attribute :>> carrier = "";
    attribute :>> mechanism = TraceRelationMechanism::nativeAllocation;
    attribute :>> strength = TraceRelationStrength::responsibilityAllocation;
    attribute :>> sourceClass = "Function";
    attribute :>> targetClass = "LogicalElement";
    attribute :>> sourceUsage = TraceEndpointUsageKind::ActionUsage;
    attribute :>> targetUsage = TraceEndpointUsageKind::PartUsage;
    attribute :>> inverse = "";
  }
  item physicalAllocation : TraceRelationRecord {
    attribute :>> predicate = "allocatedTo";
    attribute :>> carrier = "";
    attribute :>> mechanism = TraceRelationMechanism::nativeAllocation;
    attribute :>> strength = TraceRelationStrength::responsibilityAllocation;
    attribute :>> sourceClass = "LogicalElement";
    attribute :>> targetClass = "PhysicalElement";
    attribute :>> sourceUsage = TraceEndpointUsageKind::PartUsage;
    attribute :>> targetUsage = TraceEndpointUsageKind::PartUsage;
    attribute :>> inverse = "";
  }
  item validationPlanning : TraceRelationRecord {
    attribute :>> predicate = "hasValidationScenario";
    attribute :>> carrier = "ValidationPlanningAssociation";
    attribute :>> mechanism = TraceRelationMechanism::typedConnection;
    attribute :>> strength = TraceRelationStrength::validationPlanning;
    attribute :>> sourceClass = "Need";
    attribute :>> targetClass = "ValidationScenario";
    attribute :>> sourceUsage = TraceEndpointUsageKind::RequirementUsage;
    attribute :>> targetUsage = TraceEndpointUsageKind::OccurrenceUsage;
    attribute :>> inverse = "validationScenarioFor";
  }
  item regulatoryProvenance : TraceRelationRecord {
    attribute :>> predicate = "hasRegulatorySource";
    attribute :>> carrier = "RegulatorySourceAssociation";
    attribute :>> mechanism = TraceRelationMechanism::typedConnection;
    attribute :>> strength = TraceRelationStrength::sourceProvenance;
    attribute :>> sourceClass = "Requirement";
    attribute :>> targetClass = "RegulatorySource";
    attribute :>> sourceUsage = TraceEndpointUsageKind::RequirementUsage;
    attribute :>> targetUsage = TraceEndpointUsageKind::ItemUsage;
    attribute :>> inverse = "";
  }

  item oldRealization : RetiredRelationRecord {
    attribute :>> predicate = "realizedBy";
    attribute :>> reason = "Retired stronger active claim; native responsibility assignments use allocatedTo without fulfillment.";
  }
  item oldDeployment : RetiredRelationRecord {
    attribute :>> predicate = "deployedTo";
    attribute :>> reason = "Retired stronger active claim; no deployment assertion is invented.";
  }
  item oldRegulatoryName : RetiredRelationRecord {
    attribute :>> predicate = "constrainedBy";
    attribute :>> reason = "Historical source provenance, not native required conditions; controlled-source successor is hasRegulatorySource, not an alias.";
  }
  item oldValidationForward : RetiredRelationRecord {
    attribute :>> predicate = "validatedBy";
    attribute :>> reason = "Planning successor is hasValidationScenario; no validation result implied.";
  }
  item oldValidationInverse : RetiredRelationRecord {
    attribute :>> predicate = "validatesFitnessForUse";
    attribute :>> reason = "Inverse planning navigation is validationScenarioFor over the same association; not a fitness-for-use verdict.";
  }
}

/*
 * DE4SDV trace vocabulary: the connection definitions and records that trace
 * engineering elements along the method chain.
 *
 * - DerivesFromNeed: a requirement derives from a stakeholder need.
 * - allocatedTo: a requirement, function or logical element is allocated to a
 *   function, logical element or physical element (native allocations).
 * - hasValidationScenario: a stakeholder need has a planned validation
 *   scenario.
 * - hasRegulatorySource: a requirement has a controlled regulatory source.
 * - SoftwareToNodeAssignment and architectural layer anchors: phase 7/8
 *   structural discovery and phase 8 compute-node software assignment
 *   vocabulary (structural placement only, not deployment or execution).
 *
 * The relation records declare each relationship's predicate, connection
 * definition, mechanism, strength, endpoint classes and inverse; the
 * retirement records name the retired relationship names and why they are
 * refused. The served trace contract is built from these records. Endpoint
 * class pins come from the generated projection layers, not from file paths in
 * this model, and every pin resolves through an ingestion-validated source file
 * and declaration, never by name. An allocation records a responsibility
 * assignment only: it asserts no satisfaction, transitivity, execution,
 * fulfillment, deployment or compliance.
 */
package DE4SDV_TraceVocabulary {
  private import ScalarValues::*;
  private import Parts::Part;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_OperationalContext::*;

  /* Requirement derivation discriminator: DE4SDV application connection
   * definition. A requirement usage connected as derivedRequirement
   * originates from the stakeholder need connected as need. The typed ends
   * carry the predicate's domain and range; the definition documentation
   * carries its native direction, claim strength, and claim boundary.
   * Design-input provenance only — no satisfaction, implication,
   * verification, evidence, or acceptance claim. */

  connection def DerivesFromNeed {
    private doc ontologyDefinition /* DE4SDV application connection definition for design-input derivation: the
     * derivedRequirement originates from the stakeholder need. Provenance/traceability
     * semantics only - neither satisfaction nor logical implication between the connected
     * usages is claimed. The typed connection ends (need : StakeholderNeedCandidate,
     * derivedRequirement : RequirementCandidate) carry the predicate's domain and range in
     * the model itself. The standard Requirement Derivation Domain Library remains pinned
     * but unadopted: its originalImpliesDerived semantics change the claim (upstream
     * adoption gate still applies; no floating upgrade, no upstream contact without
     * authorization). */
    end need : StakeholderNeedCandidate;
    end derivedRequirement : RequirementCandidate;
    doc /* Design-input provenance: the derivedRequirement originates from
         * the stakeholder need. Native direction: need -> derivedRequirement.
         * Claim strength: derivation (provenance only: neither satisfaction
         * nor logical implication between the connected usages; no
         * allocation, verification, evidence, or acceptance claim). */
  }

  abstract metadata def ArchitectureLayerAnchor {
    doc /* Marks an architectural layer root part definition or part usage of the increment's system of interest. Does not apply to packages or inherit across specialization. */
    :> annotatedElement : SysML::PartDefinition;
    :> annotatedElement : SysML::PartUsage;
  }
  metadata def LogicalArchitecture :> ArchitectureLayerAnchor {
    doc /* Marks a phase 7 technology-neutral logical architecture root part. Leaf composite parts under this root are the logical elements of the increment. */
  }
  abstract metadata def PhysicalRealization :> ArchitectureLayerAnchor {
    doc /* Marks a phase 8 physical realization root part of the increment's system of interest. Hosts that are not part of the system of interest stay outside this root. */
  }
  metadata def PhysicalEERealization :> PhysicalRealization {
    doc /* Marks a phase 8 System 1 physical E/E realization root part. Vehicle compute nodes compose inside an anchored E/E root. */
  }
  metadata def PhysicalSoftwareRealization :> PhysicalRealization {
    doc /* Marks a phase 8 physical software realization root part of the increment's system of interest. Software elements assigned to compute nodes live inside this root. */
  }

  allocation def SoftwareToNodeAssignment {
    end source : Part;
    end target : Part;
    doc /* Assigns a System 1 software part (source) to a ComputeNode (target) inside an E/E realization. Structural placement only; no deployment, execution, or compliance claim. */
  }
  occurrence def ValidationPlanningScenario :> Scenario {
    doc /* Stakeholder fitness-for-use validation planning only; not a native verification case, execution, result or acceptance. */
  }
  item def ControlledRegulatorySource {
    doc /* Controlled external origin reference that informed requirement engineering. Interpretation, applicability, obligations, required conditions, evidence and authorized compliance assessment are separate. */
    attribute sourceIdentifier : String;
    attribute sourceRevision : String;
    attribute sourceLocation : String;
  }

  connection def ValidationPlanningAssociation {
    end source : StakeholderNeedCandidate;
    end target : ValidationPlanningScenario;
    doc /* One validation planning association. Inverse navigation is the same fact, not execution or a fitness-for-use verdict. */
  }
  connection def RegulatorySourceAssociation {
    end source : RequirementCandidate;
    end target : ControlledRegulatorySource;
    doc /* Source provenance only. Does not add a required satisfaction condition or establish applicability, correct interpretation, fulfillment, certification or homologation. Historical constrainedBy was provenance, never a native required constraint. */
  }

  doc allocatedToOntologyDefinition /* Successor definition: one canonical
   * allocatedTo predicate. A native AllocationUsage assigns responsibility
   * for one governed end pair: requirement to function, function to logical
   * element, or logical element to physical element. Increment-scoped Method
   * Check gates require a function performed or owned by that increment's
   * system of interest or a composite part inside it. Corpus-wide MCP
   * traversal and parity checks accept any non-case, non-workflow
   * part-performed action. Logical and physical elements are plain composite
   * parts beneath validated architectural layer anchors, never read from
   * names. Allocation proves no satisfaction, execution, deployment,
   * fulfillment or transitivity; it is not a composed
   * requirement-to-architecture realization. The superseded names are
   * realizedBy and deployedTo, and the former Function-to-LogicalElement
   * signature is the second end pair of this version. */

  comment hasValidationScenarioVocabularyRole about ValidationPlanningAssociation /* Successor
   * definition: a stakeholder need has a planned validation scenario. One
   * typed ValidationPlanningAssociation records the planning fact;
   * validationScenarioFor is inverse navigation over the same fact. It
   * records planning only: no execution, result, fitness-for-use verdict,
   * completed validation or stakeholder acceptance. Supersedes validatedBy
   * and merges validatesFitnessForUse. */

  comment hasRegulatorySourceVocabularyRole about RegulatorySourceAssociation /* Successor
   * definition: a requirement has a controlled regulatory source, recorded
   * as requirement-source provenance only. Applicability, interpretation,
   * binding requirements or required conditions, fulfillment evidence and
   * authorized compliance assessment remain distinct; provenance neither
   * makes an applicable obligation optional nor proves compliance.
   * Supersedes constrainedBy. */

  enum def TraceRelationMechanism {
    doc /* Carrier mechanism of a governed trace relation (native allocation or typed connection). */
    nativeAllocation {
      doc /* Carried by a native SysML v2 AllocationUsage. */
    }
    typedConnection {
      doc /* Carried by a ConnectionUsage typed by a governed connection definition. */
    }
  }
  enum def TraceRelationStrength {
    doc /* Semantic claim boundary of a governed trace relation. */
    responsibilityAllocation {
      doc /* Responsibility assignment without satisfaction, execution, or deployment claim. */
    }
    validationPlanning {
      doc /* Planned stakeholder validation link without execution or verdict claim. */
    }
    sourceProvenance {
      doc /* Controlled external source provenance without compliance or satisfaction claim. */
    }
  }
  enum def TraceEndpointUsageKind {
    doc /* Expected SysML v2 usage metaclass for an endpoint of a governed trace relation. */
    RequirementUsage;
    ActionUsage;
    PartUsage;
    ItemUsage;
    OccurrenceUsage;
  }

  item def TraceRelationRecord {
    doc /* Contract-record schema for one active trace relation entry in DE4SDV_TraceContractData. */
    attribute predicate : String;
    attribute carrier : String;
    attribute mechanism : TraceRelationMechanism;
    attribute strength : TraceRelationStrength;
    attribute sourceClass : String;
    attribute targetClass : String;
    attribute sourceUsage : TraceEndpointUsageKind;
    attribute targetUsage : TraceEndpointUsageKind;
    attribute inverse : String;
  }
  item def RetiredRelationRecord {
    doc /* Contract-record schema for one retired trace relation name in DE4SDV_TraceContractData. */
    attribute predicate : String;
    attribute reason : String;
  }
  item def TraceVocabularyVersionRecord {
    doc /* Contract-record schema for the schema version and supersession note in DE4SDV_TraceContractData. */
    attribute version : String;
    attribute supersedes : String;
  }
}

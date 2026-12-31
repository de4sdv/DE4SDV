package DE4SDV_AEBSInputReviewOperationalContext {
  private import DE4SDV_IncrementGovernance::System2EngineeringAndAssuranceSystem;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;
  private import DE4SDV_OperationalContext::SystemContext;
  private import DE4SDV_Stakeholders::VerificationEngineer;
  private import DE4SDV_SYSMODAdapter::SYSMODSystemUseCaseBase;
  private import SAF_Viewpoints::OperationalContextConcern;
  private import SAF_Viewpoints::OperationalContextDefinitionViewpoint;
  private import SAF_Viewpoints::OperationalStoryConcern;
  private import SAF_Viewpoints::OperationalStoryViewpoint;
  private import Views::asTreeDiagram;

  part def InputReviewSystem :> System2EngineeringAndAssuranceSystem {
    doc /* The offline review system examines existing records. It cannot observe the lane,
         * select a target or send a command to the vehicle. */
  }

  item def EncounterRecords {
    doc /* Evidence offered for one encounter, its configuration and revision.
         * It may not establish a complete event order. */
  }

  part inputReviewContext : SystemContext {
    doc /* The verification engineer supplies records and receives a finding.
         * The road participants do not interact with this system. */
    part reviewSystem : InputReviewSystem :>> systemOfInterest;
    part engineer : VerificationEngineer[1] :> actors;
    item recordSet : EncounterRecords;
  }

  enum def InputAvailabilityFinding {
    doc /* Availability of one specified observation to one reader at the read under review.
         * A finding does not establish how the application used the observation. */
    availableAtRead;
    unavailableAtRead;
    indeterminate;
    noRead;
    invalidEvidence;
  }

  use case def ReviewInputAvailability :> SYSMODSystemUseCaseBase {
    subject reviewSystem : InputReviewSystem;
    actor engineer : VerificationEngineer;
    ref item records : EncounterRecords;
    attribute finding : InputAvailabilityFinding[1];
    attribute redefines ucMotivation = "The verification engineer needs to distinguish unavailable input from an incomplete account of the encounter.";
    attribute redefines ucTrigger = "The engineer asks which observation the application could access when it read its input.";
    attribute redefines ucResult = "The engineer receives a finding with its supporting records and limits.";
    objective {
      doc /* Let the engineer challenge a claim about input availability without inferring lane clearance. */
    }
  }

  use case inputReviewStory : ReviewInputAvailability {
    doc /* Check the record set first. Reject missing required records, extras, duplicates,
         * alterations, contradictions and recorder overflow as invalid evidence.
         * Distinguish evidence of no read from a missing record of a read.
         * A read does not prove a decision. A scheduled time does not establish a read.
         * Compare production, delivery and replacement with the actual read.
         * If the input was unavailable, distinguish nonproduction from loss in transit when the records permit it.
         * If valid records permit orders with different answers, report an indeterminate finding.
         * Do not infer the receiver's action, a held command or vehicle motion from the finding. */
    subject reviewSystem = inputReviewContext::reviewSystem;
    actor engineer = inputReviewContext::engineer;
    ref item :>> records = inputReviewContext::recordSet;
  }

  dependency encounterUnderReview from inputReviewStory to DE4SDV_VehicleFollowingOperationalContext::followingStory;

  item recordingDisturbanceGap : IncrementGap {
    doc /* Before a capture, the verification team must agree on limits for changes in timing and event order.
         * Compare equivalent runs with and without recording before treating a recording as representative.
         * A read-only observer can still change timing. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  concern inputReviewContextConcern : OperationalContextConcern {
    doc /* Who supplies the records and receives the finding after the encounter? */
    subject reviewSystem : InputReviewSystem;
    stakeholder engineer : VerificationEngineer;
  }

  view inputReviewContextView {
    viewpoint selectedReviewContext : OperationalContextDefinitionViewpoint {
      frame inputReviewContextConcern;
    }
    expose inputReviewContext;
    expose inputReviewContext::*;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  concern inputReviewStoryConcern : OperationalStoryConcern {
    doc /* What can the verification engineer establish about the input at the actual read? */
    subject reviewSystem : InputReviewSystem;
    stakeholder engineer : VerificationEngineer;
  }

  concern recordingDisturbanceConcern : OperationalStoryConcern {
    doc /* How can the verification engineer tell whether recording changed which input the reader could access? */
    subject reviewSystem : InputReviewSystem;
    stakeholder engineer : VerificationEngineer;
  }

  view inputReviewStoryView {
    viewpoint selectedReview : OperationalStoryViewpoint {
      frame inputReviewStoryConcern;
      frame recordingDisturbanceConcern;
    }
    expose inputReviewStory;
    expose inputReviewStory::*;
    expose InputAvailabilityFinding;
    expose InputAvailabilityFinding::*;
    expose encounterUnderReview;
    expose DE4SDV_VehicleFollowingOperationalContext::followingStory;
    expose recordingDisturbanceGap;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}

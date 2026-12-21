// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// Preserve the vehicle-target scenario and its control and data flows.
// The vehicle acts in traffic. Review and baseline handling stay on the bench.
package DE4SDV_AEBSOperationalContext {
  private import DE4SDV_OperationalContext::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_SYSMODAdapter::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  part def AEBSSubjectVehicle :> SubjectVehicle;

  part aebsOperationalContext : SystemContext {
    part subjectVehicle : AEBSSubjectVehicle :>> systemOfInterest;
    part driver : Driver;
    part vehicleTarget : VehicleTarget;
    part roadEnvironment : RoadEnvironment;
  }

  item def VehicleTargetObservation;
  item def ForwardCollisionRiskEstimate;
  item def DriverCollisionWarning;
  item def DriverOverrideDecision;
  item def EmergencyBrakingCommand;
  item def EvidenceExpectationRecord;
  item def FailureIndication;

  action def ObserveVehicleTarget {
    out observation : VehicleTargetObservation;
  }

  action def DetectImminentForwardCollisionRisk {
    in observation : VehicleTargetObservation;
    out riskEstimate : ForwardCollisionRiskEstimate;
  }

  action def WarnDriverWhenRequired {
    in riskEstimate : ForwardCollisionRiskEstimate;
    out warning : DriverCollisionWarning;
  }

  action def EvaluateDriverOverride {
    in warning : DriverCollisionWarning;
    out overrideDecision : DriverOverrideDecision;
  }

  action def CommandEmergencyBraking {
    in riskEstimate : ForwardCollisionRiskEstimate;
    in overrideDecision : DriverOverrideDecision;
    out brakingCommand : EmergencyBrakingCommand;
  }

  action def RecordOperationalEvidenceExpectation {
    in riskEstimate : ForwardCollisionRiskEstimate;
    in brakingCommand : EmergencyBrakingCommand;
    out evidenceExpectation : EvidenceExpectationRecord;
  }

  action def IndicateAEBSFailureConcern {
    out failureIndication : FailureIndication;
  }

  action def VehicleTargetForwardCollisionMitigationFlow {
    in item observation : VehicleTargetObservation;
    out item brakingCommand : EmergencyBrakingCommand;
    out item evidenceExpectation : EvidenceExpectationRecord;

    action observeVehicleTarget : ObserveVehicleTarget {
      out observation = VehicleTargetForwardCollisionMitigationFlow::observation;
    }

    action detectRisk : DetectImminentForwardCollisionRisk {
      in observation;
      out riskEstimate;
    }

    flow from observeVehicleTarget.observation to detectRisk.observation;
    first observeVehicleTarget then detectRisk;

    action warnDriver : WarnDriverWhenRequired {
      in riskEstimate;
      out warning;
    }

    flow from detectRisk.riskEstimate to warnDriver.riskEstimate;
    first detectRisk then warnDriver;

    action evaluateDriverOverride : EvaluateDriverOverride {
      in warning;
      out overrideDecision;
    }

    flow from warnDriver.warning to evaluateDriverOverride.warning;
    first warnDriver then evaluateDriverOverride;

    action commandEmergencyBraking : CommandEmergencyBraking {
      in riskEstimate;
      in overrideDecision;
      out brakingCommand = VehicleTargetForwardCollisionMitigationFlow::brakingCommand;
    }

    flow from detectRisk.riskEstimate to commandEmergencyBraking.riskEstimate;
    flow from evaluateDriverOverride.overrideDecision to commandEmergencyBraking.overrideDecision;
    first evaluateDriverOverride then commandEmergencyBraking;

    action recordEvidenceExpectation : RecordOperationalEvidenceExpectation {
      in riskEstimate;
      in brakingCommand;
      out evidenceExpectation = VehicleTargetForwardCollisionMitigationFlow::evidenceExpectation;
    }

    flow from detectRisk.riskEstimate to recordEvidenceExpectation.riskEstimate;
    flow from commandEmergencyBraking.brakingCommand to recordEvidenceExpectation.brakingCommand;
    first commandEmergencyBraking then recordEvidenceExpectation;
  }

  use case def MitigateVehicleTargetForwardCollisionRisk
    :> SYSMODSystemUseCaseBase {
    subject subjectVehicle : AEBSSubjectVehicle;
    actor driver : Driver;
    actor vehicleTarget : VehicleTarget;
    actor roadEnvironment : RoadEnvironment;

    attribute redefines ucMotivation = "Driver needs emergency braking assistance to avoid or mitigate a rear-end collision with a forward vehicle target.";
    attribute redefines ucTrigger = "The subject vehicle approaches a forward vehicle target with a collision risk that exceeds the intervention threshold.";
    attribute redefines ucResult = "The driver is warned and, absent a decisive override, emergency braking is commanded to mitigate the collision risk.";

    objective {
      doc /* Avoid or mitigate an in-lane rear-end collision with a vehicle ahead.
       * This story excludes pedestrian and bicycle targets. */
    }
  }

  use case vehicleTargetForwardCollisionStory : MitigateVehicleTargetForwardCollisionRisk {
    doc /*
     * STORY-AEBS-VEHICLE-TARGET-001 (draft): The subject vehicle follows a
     * passenger car in the same lane. This encounter excludes pedestrian and
     * bicycle targets and traffic that cuts in or out of the lane.
     * ALT-AEBS-NO-ACTIVATION: If the risk does not meet the activation conditions,
     * the nominal trigger is absent. Expect no emergency braking command, even
     * without an override. Explain action or non-action against the selected
     * assumptions. Keep the evidence needed for review and any gaps visible.
     * GAP-AEBS-OP-001: Speed, distance, road adhesion, weather and target
     * conditions remain open. This story does not model sensor physics,
     * infrastructure degradation or detailed false-reaction scenarios.
     * GAP-AEBS-OP-002: Activation, warning, braking, override and non-activation
     * criteria remain open. Conscious override is an operational assumption,
     * not a controller design. Failure handling is a safe-operation concern,
     * not a complete safety analysis. The engineering team manages evidence.
     */
    subject subjectVehicle = aebsOperationalContext::subjectVehicle;
    actor driver = aebsOperationalContext::driver;
    actor vehicleTarget = aebsOperationalContext::vehicleTarget;
    actor roadEnvironment = aebsOperationalContext::roadEnvironment;
  }

  action vehicleTargetForwardCollisionMitigationFlow : VehicleTargetForwardCollisionMitigationFlow;
  action detectedFailureConcern : IndicateAEBSFailureConcern;

  concern operationalContextConcern : OperationalContextConcern {
    doc /* Who interacts with the subject vehicle as it approaches another vehicle in its lane? */
    subject vehicle : AEBSSubjectVehicle;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsOperationalContextView {
    viewpoint selectedOperationalContextViewpoint : OperationalContextDefinitionViewpoint {
      frame operationalContextConcern;
    }
    expose aebsOperationalContext;
    expose aebsOperationalContext::*;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  concern aebsStoryConcern : OperationalStoryConcern {
    doc /* How do warning, driver override and braking relate to the forward collision risk? */
    subject vehicle : AEBSSubjectVehicle;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsOperationalStoryView {
    viewpoint selectedStoryViewpoint : OperationalStoryViewpoint {
      frame aebsStoryConcern;
    }
    expose vehicleTargetForwardCollisionStory;
    expose vehicleTargetForwardCollisionMitigationFlow;
    expose detectedFailureConcern;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}

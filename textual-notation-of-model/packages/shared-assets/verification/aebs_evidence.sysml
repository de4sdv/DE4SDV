// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// System 2 only. The cases retain their identities. No new run or verdict follows from this move.
/*
 * DE4SDV INC-AEBS-009B nominal moving-vehicle-target evidence slice.
 *
 * This model records the bounded verification composition and evidence obligations
 * of the executable bench. Current diagnostic outputs do not change the retained
 * run or its verdict. The native verification case verifies only
 * the measurable System 2 evidence contracts defined here. Relevance links to
 * draft System 1 product-requirement candidates are neither verification nor
 * satisfaction claims. The model does not claim complete conceptual realization,
 * physical brake performance, regulatory compliance, certification,
 * homologation, or type approval.
 */

package DE4SDV_AEBSNominalEvidence {
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import DE4SDV_RequirementsKernel::EvidenceContract;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;
  private import DE4SDV_AEBSNeedsRequirements::reqAllowDriverOverride;
  private import DE4SDV_AEBSNeedsRequirements::reqCommandEmergencyBraking;
  private import DE4SDV_AEBSNeedsRequirements::reqProvideCollisionWarning;
  private import SAF_Viewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import Views::*;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::BrakingRequestInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::EgoMotionInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::InterventionDiagnosticInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::InterventionDiagnosticOutput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::LifecycleStateInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::NominalAEBSCoordinatorRole;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::NominalCommandInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::ObstacleCloudInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::OverrideAuthorizationInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::OverrideEvaluationInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::OverrideSampleInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::RiskAssessmentInput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::RiskTelemetryOutput;
  private import DE4SDV_AEBSNominalPhysicalSoftwareRealization::WarningRequestInput;

  item def NominalGateCommand :> DE4SDV_AEBSPhysicalSoftwareRealization::ControlCommandMessage;
  item def MapPosePair;
  item def NominalObservationSet;
  item def NominalEvaluation;

  port def GateCommandOutput {
    out item gateCommand : NominalGateCommand;
  }
  port def GateCommandInput {
    in item gateCommand : NominalGateCommand;
  }
  port def MapPosePairOutput {
    out item mapPosePair : MapPosePair;
  }
  port def MapPosePairInput {
    in item mapPosePair : MapPosePair;
  }
  part def NativeAutowareAEBRole {
    doc /*
     * Uses the pinned Autoware AEB implementation for target processing, RSS
     * collision assessment, and the exact intervention diagnostic tuple only.
     */
    port riskTelemetryOut : RiskTelemetryOutput;
    port interventionDiagnosticOut : InterventionDiagnosticOutput;
  }

  part def NominalVehicleCommandGateRole {
    doc /*
     * Receives the coordinator-owned nominal control command with emergency
     * handling disabled. The bounded composition does not select an MRM path.
     */
    port controlCommandIn : NominalCommandInput;
    port gateCommandOut : GateCommandOutput;
  }

  part def IndependentScenarioEvidenceObserverRole {
    doc /*
     * Preserves collector-monotonic observations, source stamps, runtime graph
     * identity, and map poses. For the retained run, replay checks the exact
     * intervention tuple, reported override freshness, sole nominal publisher, and no MRM
     * publishers. For the same run, replay checks continuously fresh stop
     * evidence and oriented footprint separation.
     * The observer receives two coordinator reports. It does not observe the raw override sample.
     * The reports cannot independently establish that the driver input was false.
     */
    port interventionDiagnosticIn : InterventionDiagnosticInput;
    port egoMotionIn : EgoMotionInput;
    port gateCommandIn : GateCommandInput;
    port mapPosePairIn : MapPosePairInput;
    port controlCommandIn : NominalCommandInput;
    port warningRequestIn : WarningRequestInput;
    port brakingRequestIn : BrakingRequestInput;
    port lifecycleStateIn : LifecycleStateInput;
    port overrideAuthorizationIn : OverrideAuthorizationInput;
    port overrideEvaluationIn : OverrideEvaluationInput;
    port riskAssessmentIn : RiskAssessmentInput;
  }

  part def NominalMovingVehicleTargetBench {
    port obstacleCloudIn : ObstacleCloudInput;
    port nominalCommandIn : NominalCommandInput;
    port overrideSampleIn : OverrideSampleInput;
    port egoMotionIn : EgoMotionInput;
    port mapPosePairIn : MapPosePairInput;

    part nativeAEB : NativeAutowareAEBRole;
    part coordinator : NominalAEBSCoordinatorRole;
    part nominalGate : NominalVehicleCommandGateRole;
    part evidenceObserver : IndependentScenarioEvidenceObserverRole;

    bind overrideSampleIn = coordinator.overrideSampleIn;
    bind obstacleCloudIn = coordinator.obstacleCloudIn;
    bind nominalCommandIn = coordinator.nominalCommandIn;
    bind egoMotionIn = coordinator.egoMotionIn;
    bind egoMotionIn = evidenceObserver.egoMotionIn;
    bind mapPosePairIn = evidenceObserver.mapPosePairIn;

    flow from nativeAEB.riskTelemetryOut.riskTelemetry
      to coordinator.riskTelemetryIn.riskTelemetry;
    flow from nativeAEB.interventionDiagnosticOut.interventionDiagnostic
      to coordinator.interventionDiagnosticIn.interventionDiagnostic;
    flow from nativeAEB.interventionDiagnosticOut.interventionDiagnostic
      to evidenceObserver.interventionDiagnosticIn.interventionDiagnostic;
    // The gate receives the nominal control stream, not the braking evidence topic.
    flow from coordinator.controlCommandOut.command
      to nominalGate.controlCommandIn.command;
    flow from coordinator.controlCommandOut.command
      to evidenceObserver.controlCommandIn.command;
    flow from coordinator.warningRequestOut.warningRequest
      to evidenceObserver.warningRequestIn.warningRequest;
    flow from coordinator.brakingRequestOut.brakingRequest
      to evidenceObserver.brakingRequestIn.brakingRequest;
    flow from coordinator.lifecycleStateOut.lifecycleState
      to evidenceObserver.lifecycleStateIn.lifecycleState;
    flow from coordinator.overrideAuthorizationOut.authorization
      to evidenceObserver.overrideAuthorizationIn.authorization;
    flow from coordinator.overrideEvaluationOut.evaluation
      to evidenceObserver.overrideEvaluationIn.evaluation;
    flow from coordinator.riskAssessmentOut.assessment
      to evidenceObserver.riskAssessmentIn.assessment;
    flow from nominalGate.gateCommandOut.gateCommand
      to evidenceObserver.gateCommandIn.gateCommand;

    exhibit state brakingLifecycle {
      doc /*
       * The nominal case requires the exact native diagnostic and a fresh false override evaluation.
       * This case excludes degraded override inputs. brakingLatched enters
       * releasedAfterVerifiedStop only after speed <= 0.1 m/s is continuously
       * observed with gaps <= 0.2 s for >= 0.5 s. The release state is absorbing
       * for this one-shot scenario and does not depend on diagnostic clearing.
       */
      state armed;
      state brakingLatched;
      state releasedAfterVerifiedStop;
    }
  }

  requirement def NominalEvidenceContractRequirement :> EvidenceContract;

  requirement evidenceContractWarningLead : NominalEvidenceContractRequirement {
    doc /* EC-AEBS-009B-01; System 2 evidence contract; method: retained evaluator replay. */
    subject bench : NominalMovingVehicleTargetBench;
    require constraint {
      doc /* The replayed collector-monotonic warning request shall precede the exact native intervention diagnostic by at least 0.8 s. */
    }
  }

  requirement evidenceContractFreshOverrideClear : NominalEvidenceContractRequirement {
    doc /* EC-AEBS-009B-02; System 2 evidence contract; method: source-stamp and receipt-freshness analysis. */
    subject bench : NominalMovingVehicleTargetBench;
    require constraint {
      doc /* Nominal 009B intervention evidence shall include a source-stamped false override sample that remains within the 0.2 s freshness bound at intervention. Conscious true override behavior is deferred to INC-AEBS-009D. */
    }
  }

  requirement evidenceContractNominalBrakingPath : NominalEvidenceContractRequirement {
    doc /* EC-AEBS-009B-03; System 2 evidence contract; method: runtime-graph and command replay. */
    subject bench : NominalMovingVehicleTargetBench;
    require constraint {
      doc /* Runtime graph evidence shall periodically sample the coordinator as the sole nominal gate-input publisher and no MRM publishers from the accepted pre-intervention topology snapshot through verified-stop release, reject any contradictory sample, and reject any sampling gap above 1.0 s; the observed direct EmergencyBrakingRequest shall follow the paired exact native intervention diagnostic. */
    }
  }

  requirement evidenceContractVerifiedStopRelease : NominalEvidenceContractRequirement {
    doc /* EC-AEBS-009B-04; System 2 evidence contract; method: source-stamped odometry and lifecycle replay. */
    subject bench : NominalMovingVehicleTargetBench;
    require constraint {
      doc /* Braking shall remain latched until each ego-odometry source stamp is replayed against a collector stamp from the same ROS clock and remains within 0.2 s, speed stays at or below 0.1 m/s for at least 0.5 s, and no receipt gap exceeds 0.2 s; release shall be absorbing for the one-shot scenario and independent of diagnostic retention. */
    }
  }

  requirement evidenceContractIndependentNoncollision : NominalEvidenceContractRequirement {
    doc /* EC-AEBS-009B-05; System 2 evidence contract; method: retained map-pose oriented-footprint analysis. */
    subject bench : NominalMovingVehicleTargetBench;
    require constraint {
      doc /* For the retained run, replay shall compute the oriented footprint relation from preserved map poses, reject overlap or touching, require positive then opening separation, and require a fresh footprint relation covering release. */
    }
  }

  part bench : NominalMovingVehicleTargetBench;

  verification def NominalMovingVehicleTargetVerification {
    doc /*
     * Defines execution of the pinned Autoware software in a simulated moving-target
     * environment, collects observations independently, replays the evidence
     * contract, and returns a native verification verdict. The execution is a
     * combined test-and-analysis verification method; it is not product
     * validation, regulatory compliance evidence, or type-approval evidence.
     */
    subject verifiedBench : NominalMovingVehicleTargetBench;

    objective nominalEvidenceObjective {
      verify evidenceContractWarningLead;
      verify evidenceContractFreshOverrideClear;
      verify evidenceContractNominalBrakingPath;
      verify evidenceContractVerifiedStopRelease;
      verify evidenceContractIndependentNoncollision;
    }

    action collectData {
      @VerificationMethod{ kind = test; }
      doc /* The independent scenario observer collects typed runtime observations and provenance from the configured bench. */
      out item retainedObservations : NominalObservationSet;
    }

    action processData {
      @VerificationMethod{ kind = analyze; }
      doc /* The repository validator reconstructs typed observations and independently replays the evaluator against the controlled scenario contract. */
      in item retainedObservations : NominalObservationSet = collectData.retainedObservations;
      out item replayedEvaluation : NominalEvaluation;
    }

    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      doc /* The replayed outcome and evidence-contract results are mapped to the verification verdict without treating a stored success label as evidence. */
      in item replayedEvaluation : NominalEvaluation = processData.replayedEvaluation;
      out verdict : VerdictKind;
    }

    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification nominalMovingVehicleTargetVerification
    : NominalMovingVehicleTargetVerification {
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> bench;
  }

  part nominalVerificationSystem {
    perform nominalMovingVehicleTargetVerification;
  }

  /*
   * These dependencies record relevance to draft System 1 product-requirement
   * candidates only. They are neither verify nor satisfy relationships. The
   * product candidates remain too broad to claim complete verification from
   * this one bounded simulated scenario.
   */
  dependency warningEvidenceRelevantToWarningCandidate
    from evidenceContractWarningLead to reqProvideCollisionWarning;
  item overrideObservationGap : IncrementGap {
    doc /* A true sample could yield a false clearance in both coordinator reports.
     * For a new run, record the stamped driver input independently and compare it
     * with both reports at intervention. Do not infer the raw value for a retained run. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  dependency clearanceObservationLimit
    from evidenceContractFreshOverrideClear to overrideObservationGap;
  dependency overrideClearRelevantToBrakingCandidate
    from evidenceContractFreshOverrideClear to reqCommandEmergencyBraking;
  dependency overrideClearRelevantToOverrideCandidate
    from evidenceContractFreshOverrideClear to reqAllowDriverOverride;
  dependency brakingPathRelevantToBrakingCandidate
    from evidenceContractNominalBrakingPath to reqCommandEmergencyBraking;

  concern argumentationAssuranceConcern : ArgumentationAssuranceConcern {
    doc /* Which nominal observations come from the coordinator and which can the observer check independently? */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsNominalEvidenceAssuranceView {
    viewpoint selectedArgumentationAssuranceViewpoint : ArgumentationAssuranceViewpoint {
      frame argumentationAssuranceConcern;
    }

    expose DE4SDV_AEBSNominalEvidence::*;
    render asTreeDiagram;
  }
}

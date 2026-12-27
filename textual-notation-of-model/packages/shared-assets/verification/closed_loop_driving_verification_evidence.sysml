/*
 * Closed-loop driving verification and evidence for DRIVING-CONFIG-001.
 * System 2 refers to the configured driving software. Each of the 35 cases
 * checks one design-input requirement against its own success criteria.
 * Cases for the same scenario use the same run record. None validates a need.
 *
 * Refactor basis: baseline/pre-mbple-consolidation-2026-12, INC-DRIVING-001.
 * See configuration-management/baselines/bl-driving-001-p11.md.
 * BL-DRIVING-001-P11 accepts the model and bench as built, not runtime evidence.
 * Pre-merge runs produced draft verdicts. The merged bench did not run.
 * All cases and requirements retain NotStarted. This move changes neither
 * the case procedures nor their results. It makes no safety, compliance,
 * certification or product admission claim.
 *
 * The host topology and capture are fixed by the readiness probes:
 * three hosts with separate real-time recordings. GAP-DRIVING-009 concerns
 * the environment identity in the evidence record, not the host design.
 * The planned need reviews are SC-DRIVING-005 to SC-DRIVING-011.
 */
package DE4SDV_ClosedLoopDrivingVerificationEvidence {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_AssuranceVocabulary::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_ClosedLoopDrivingNeedsRequirements::*;
  private import DE4SDV_ClosedLoopDrivingSystem::timeDomainHonestyConcern;
  private import DE4SDV_ClosedLoopDrivingSystem::reproducibleClosedLoopEvidenceConcern;
  private import DE4SDV_ClosedLoopDrivingSystem::gapClosedLoopPerformance;
  private import DE4SDV_ClosedLoopDrivingSystem::asmEngineeringUse;
  private import DE4SDV_ClosedLoopDrivingSystem::gapProductLineAdmission;
  private import DE4SDV_ClosedLoopDrivingSystem::gapAdoptionAndRights;
  private import DE4SDV_ClosedLoopDrivingSystem::gapModelInputAndFeedback;
  private import DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization::asmSimulatedSensorsStandForTheVehicles;
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  enum def DrivingScenarioIdentity {
    doc /*
     * The scenario of a run, as the records and the evidence record name
     * it. closedLoopRoute is SC-DRIVING-001, where the system's own plans
     * drive the vehicle along the route. The same run shows SC-DRIVING-002
     * observation on the IVI display and its recording. degradedInputOrPlan
     * is SC-DRIVING-003 with the fault the case names. aaosUnavailable is
     * SC-DRIVING-004 on replayed inputs. checkpointRefusal is no scenario of
     * phase 2: a start of the driving system with an unpinned checkpoint, the
     * condition of REQ-DRIVING-035.
     */
    closedLoopRoute;
    degradedInputOrPlan;
    aaosUnavailable;
    checkpointRefusal;
  }

  enum def DrivingEvidenceOutcome {
    doc /*
     * The outcome of processing one run's record against one requirement's
     * success criteria, using the six literals of INC-MW-010's vocabulary. If
     * a record meets the criteria, it gives passBoundedVerification. If a
     * record shows them not met, it gives failObservedBehavior. A missing or
     * partial record gives inconclusiveMissingEvidence. A run the bench could
     * not perform gives blockedTargetRuntime. A record that cannot be read
     * gives errorEvidence. passBoundedValidation is the outcome of a
     * validation, which no case of this slice performs.
     */
    passBoundedVerification;
    passBoundedValidation;
    failObservedBehavior;
    inconclusiveMissingEvidence;
    blockedTargetRuntime;
    errorEvidence;
  }

  calc def MapDrivingEvidenceOutcomeToVerdict {
    in outcome : DrivingEvidenceOutcome;
    return verdict : VerdictKind =
      if outcome == DrivingEvidenceOutcome::passBoundedVerification? VerdictKind::pass
      else if outcome == DrivingEvidenceOutcome::passBoundedValidation? VerdictKind::pass
      else if outcome == DrivingEvidenceOutcome::failObservedBehavior? VerdictKind::fail
      else if outcome == DrivingEvidenceOutcome::errorEvidence? VerdictKind::error
      else VerdictKind::inconclusive;
  }

  item def RetainedDrivingRunEvidence {
    doc /*
     * The evidence record of one run; the cases of the run's scenario read
     * it. It binds DRIVING-CONFIG-001 as its configurationIdentity.
     * receiptSha256 is the SHA-256 of the receipt the run ran against, as
     * DRIVING-CONFIG-001 asks of the evidence that binds it. If it differs
     * from DRIVING-CONFIG-001's receiptSha256, the verdict holds for
     * DRIVING-CONFIG-001 only if the configuration's own receipt record did
     * not change. The pull request that rebinds the digest states that fact.
     * modelRevision is the Git commit of the DE4SDV model the run evaluated.
     * checkpointSha256, autoE2ESourceRevision and configurationSha256 are the
     * values of the run record of REQ-DRIVING-033, and runRecordIdentity names
     * that record. scoreFEORevision, scoreCommunicationVersion,
     * scoreLifecycleVersion and scoreSOMEIPGatewayCommit are the pins of the
     * S-CORE components the run built; simulatorBuild is the simulator
     * server's. scenario names the run's scenario. simulationClockSpan and
     * wallClockSpan are the two clocks of the run, kept apart.
     * executionEnvironmentIdentity names the hosts and, where the guests ran,
     * the builds of the SDV Core image and of the IVI image. contractIdentity
     * names the operational-state topic contract. rawObservationArtifact names
     * the retained records: the inputs, plans, commands, publications and
     * S-CORE communication records of the run.
     *
     * benchRecordingArtifact names the bench recordings: separate real-time
     * recordings, one per host, taken while the run runs. One is the
     * simulator's chase view of the vehicle, rendered and encoded by the
     * simulator host's hardware video encoder (NVENC) after one warm-up lap.
     * Another is the display of the IVI VM with the observer application,
     * recorded on the guest. The third is the terminal sessions of the bench,
     * recorded as terminal sessions. Each recording shows its clocks. A public
     * cut may place them side by side, aligned by the clocks the run record
     * names. Nothing is retimed and nothing is rendered after the run (owner
     * decision of 2026-11-09, which supersedes the single capture of
     * 2026-11-06). Therefore, the public cut of the increment comes from these
     * recordings and from nothing else.
     * independentObserverIdentity names the observer of the publications and
     * the engineer who re-derived the run identity. claimBoundary states what
     * the record proves and what it does not. A missing or partial record
     * gives inconclusive, never pass. The baseline accepts no run record.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute checkpointSha256 : ScalarValues::String;
    attribute autoE2ESourceRevision : ScalarValues::String;
    attribute configurationSha256 : ScalarValues::String;
    attribute runRecordIdentity : ScalarValues::String;
    attribute scoreFEORevision : ScalarValues::String;
    attribute scoreCommunicationVersion : ScalarValues::String;
    attribute scoreLifecycleVersion : ScalarValues::String;
    attribute scoreSOMEIPGatewayCommit : ScalarValues::String;
    attribute simulatorBuild : ScalarValues::String;
    attribute scenario : DrivingScenarioIdentity;
    attribute simulationClockSpan : ScalarValues::String;
    attribute wallClockSpan : ScalarValues::String;
    attribute executionEnvironmentIdentity : ScalarValues::String;
    attribute contractIdentity : ScalarValues::String;
    attribute rawObservationArtifact : ScalarValues::String;
    attribute benchRecordingArtifact : ScalarValues::String;
    attribute independentObserverIdentity : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  part def ClosedLoopDrivingVerificationBench {
    doc /*
     * The bench of the verification cases of INC-DRIVING-001. System 1 is
     * the configured product DRIVING-CONFIG-001, which the bench refers to
     * and does not own. drivingSoftware is its driving software, the
     * realization of the system of interest: the subject that each verified
     * requirement binds. The System 2 test environment is
     * closedLoopVerificationEnvironment. Three hosts carry the simulator
     * server, the three programs, and the guests (phase 8's amendment of
     * 2026-11-09). Each host records its own part of a run. The environment's
     * identity in the record is GAP-DRIVING-009. The bench is not a product
     * selection.
     */
    ref part system1ConfiguredProduct :> DE4SDV_ClosedLoopDrivingVariabilityConfiguration::configuredProduct;
    ref part drivingSoftware :> DE4SDV_ClosedLoopDrivingSystem::candidateDrivingSystem = system1ConfiguredProduct.drivingSoftware;
  }

  part closedLoopDrivingVerificationBench : ClosedLoopDrivingVerificationBench;

  item <'GAP-DRIVING-009'> gapDrivingVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * Open: the environment's identity in the evidence record. All of the
     * probes the owner authorized on 2026-11-06 were read from 2026-11-07 to
     * 2026-11-09. Phase 8's amendment of 2026-11-09 fixes the hosts, topology,
     * and capture across three hosts. The simulator host and S-CORE host
     * connect over the bench network. The guests on the guest host are reached
     * over the VXLAN segment. Capture uses separate real-time recordings per
     * host under the recording rule of RetainedDrivingRunEvidence. The three hosts
     * ran together on 2026-11-10 (GAP-DRIVING-007). Still open:
     * no accepted evidence record identifies the hosts, their images and the
     * clocks of the recordings. BL-DRIVING-001-P11 defers that identity.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  /* Each case collects the RetainedDrivingRunEvidence record of its run
   * (collectData). processData compares the record with the success
   * criteria of the verified requirement and gives a DrivingEvidenceOutcome.
   * evaluateData maps the outcome to a VerdictKind with
   * MapDrivingEvidenceOutcomeToVerdict. Each objective binds the subject
   * of its requirement to the driving software of DRIVING-CONFIG-001 on the
   * bench. A verify is a planned verification objective, not a verdict. */

  verification def PlanPerStepVerification {
    doc /*
     * Test of REQ-DRIVING-001. collectData records every plan of a run of
     * SC-DRIVING-001 with its step's simulation time. Recording spans from the
     * end of priming to the end of the run or the start of the stop response.
     * processData counts the plans in each 100 ms simulation-time step over
     * that span. In that span, a step with two plans, or two consecutive steps
     * without one, gives failObservedBehavior. Otherwise, including single
     * steps without a plan of their own, it gives passBoundedVerification.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective planPerStepObjective {
      verify reqPlanEachStep { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlanByCheckpointInferenceVerification {
    doc /*
     * Test of REQ-DRIVING-002. collectData records every plan of a run of
     * SC-DRIVING-001, its named checkpoint SHA-256, and its recorded inputs.
     * It also records an offline inference of the pinned checkpoint by its
     * Python reference on those inputs, on the same host and software.
     * processData checks that every plan names the pinned checkpoint's
     * SHA-256. It also compares every plan acceleration and curvature with the
     * offline inference, within 1 % of that signal's largest magnitude in the
     * plan.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective planByCheckpointInferenceObjective {
      verify reqPlansByCheckpointInference { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def CameraImagesInCheckpointFormVerification {
    doc /*
     * Test of REQ-DRIVING-003. collectData records the inputs recorded for
     * every plan of a run of SC-DRIVING-001. For each plan, processData checks
     * six current 512 by 512 pixel images in order: front, front left, front
     * right, rear left, rear, rear right. It also checks one current front
     * image of 1024 by 1024 pixels.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective cameraImagesInCheckpointFormObjective {
      verify reqCameraImagesInCheckpointForm { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def CameraHistoryVerification {
    doc /*
     * Test of REQ-DRIVING-004. collectData records the inputs recorded for
     * every plan of a run of SC-DRIVING-001 with the capture times of the
     * history images. For each plan and camera, processData checks seven
     * earlier images. Their capture times must lie 0.5 s to 3.5 s before the
     * step at 0.5 s intervals.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective cameraHistoryObjective {
      verify reqCameraHistory { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ProjectionOperatorsVerification {
    doc /*
     * Test of REQ-DRIVING-005. collectData records the projection operator of
     * every image of a run of SC-DRIVING-001. For each camera, it also records
     * the image position of a reference marker placed by the bench at a known
     * vehicle-frame position. processData maps the marker's vehicle-frame
     * position through each camera's operator and compares it with where the
     * marker appears in the image, within 2 pixels.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective projectionOperatorsObjective {
      verify reqProjectionOperators { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def MapContextRasterVerification {
    doc /*
     * Test of REQ-DRIVING-006. collectData records the map_context raster
     * given to the checkpoint for every plan of a run of SC-DRIVING-001. It
     * also records the raster's geometry tag and simulation render time.
     * processData checks 14 channels, 450 by 300 pixels, and the geometry
     * autoe2e-bev-450x300-0p4m-v1. It also checks that render time is no more
     * than 500 ms of simulation time before the step.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective mapContextRasterObjective {
      verify reqMapContextRaster { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def RouteMaskRasterVerification {
    doc /*
     * Test of REQ-DRIVING-007. collectData records the route_mask raster given
     * to the checkpoint for every plan of a run of SC-DRIVING-001, with its
     * geometry tag. It also records the route that the route provider gave for
     * the run. processData checks two channels, 450 by 300 pixels, the
     * geometry autoe2e-bev-450x300-0p4m-v1, and that the route corridor covers
     * the route of the run.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective routeMaskRasterObjective {
      verify reqRouteMaskRaster { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EgoMotionHistoryVerification {
    doc /*
     * Test of REQ-DRIVING-008. collectData records the ego-motion history
     * given to the checkpoint for every plan of a run of SC-DRIVING-001. It
     * also records the poses the simulator records for the commanded vehicle
     * at every step, and the origin of its camera rig. processData moves those
     * poses to that origin and computes speed and acceleration from the 66
     * poses ending at the plan's step the source's way. It compares the 64
     * samples, oldest first and newest 100 ms before the step, with them
     * within 0.05 m/s and 0.1 m/s². It also checks that yaw rate and curvature
     * are 0.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective egoMotionHistoryObjective {
      verify reqEgoMotionHistory { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def HoldUntilHistoriesCompleteVerification {
    doc /*
     * Test of REQ-DRIVING-009. collectData records the commands and the
     * capture records of a run of SC-DRIVING-001 that starts with the
     * vehicle at rest. processData checks that commands hold the vehicle at
     * standstill until eight images per camera, 0.5 s apart, and 64 motion
     * samples are recorded. It also checks that commands release the vehicle
     * afterwards.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective holdUntilHistoriesCompleteObjective {
      verify reqHoldUntilHistoriesComplete { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def HistoriesFromCapturedInputsVerification {
    doc /*
     * Test of REQ-DRIVING-010. collectData records the run's capture records
     * in a run of SC-DRIVING-001. It also records every image and sample given
     * to the checkpoint with the capture record each names. processData checks
     * that every history element names a capture record of the run and that no
     * capture record appears twice in one history.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective historiesFromCapturedInputsObjective {
      verify reqHistoriesFromCapturedInputs { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def CommandsFromNewestValidPlanVerification {
    doc /*
     * Test of REQ-DRIVING-011. collectData records every command reaching
     * actuation with the plan it names and the inference that plan names. It
     * also records the simulator's control log for the autopilot, the traffic
     * manager, and any scripted control. In addition, it records steering
     * commands around a test plan of opposite curvature sign that the bench
     * puts in place of one checkpoint plan. processData checks that every
     * command names its plan and that plan names its inference. It checks that
     * no autopilot, traffic-manager, recorded, replayed, or scripted control
     * reached actuation at any time. Finally, it checks that the steering sign
     * reversed within 100 ms of simulation time after the test plan.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective commandsFromNewestValidPlanObjective {
      verify reqCommandsFromNewestValidPlan { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def CommandsWithinActuationLimitsVerification {
    doc /*
     * Test of REQ-DRIVING-012. collectData records the limits named by the
     * configuration and every command of a run of SC-DRIVING-001. In that run,
     * the bench replaces checkpoint plans with test plans that exceed the
     * configuration's steering and acceleration limits. processData checks that
     * every command of the run stays within those limits.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective commandsWithinActuationLimitsObjective {
      verify reqCommandsWithinActuationLimits { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlanWithinPlanningPeriodVerification {
    doc /*
     * Test of REQ-DRIVING-013. collectData records timing over a 60 s
     * wall-clock window starting at the end of priming. For each plan, it
     * records when the newest camera image became available and the plan's
     * production time, both on the host's monotonic clock. It also records the
     * simulation's real-time factor. processData checks a real-time factor of
     * at least 0.95. It checks that at least 99 % of plans were produced
     * within 100 ms after their newest image became available, with no two
     * consecutive misses.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective planWithinPlanningPeriodObjective {
      verify reqPlanWithinPlanningPeriod { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlansAndCommandsOverSCOREVerification {
    doc /*
     * Test of REQ-DRIVING-014. collectData records the host's S-CORE
     * communication records and every command reaching actuation with its
     * named plan. It also records commands after the bench stops the driving
     * system's S-CORE communication in the run. processData matches every
     * actuation command to its plan in the S-CORE communication records. It
     * also checks that no command computed from a plan reached actuation after
     * the stop.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective plansAndCommandsOverSCOREObjective {
      verify reqPlansAndCommandsOverSCORE { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PublishPlansVerification {
    doc /*
     * Test of REQ-DRIVING-015. Over a 60 s window of a run of SC-DRIVING-001,
     * collectData records every plan in the run records. It also records every
     * plan publication received by the independent observer, with producer and
     * production time. processData checks that every plan was published once,
     * equal to its record, with its producer and production time. Each plan
     * must be published within 100 ms of wall-clock time after that production
     * time.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective publishPlansObjective {
      verify reqPublishPlans { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PublishVehicleStateVerification {
    doc /*
     * Test of REQ-DRIVING-016. Over a 60 s window of a run of SC-DRIVING-001,
     * collectData records each step's motion sample and when the driving
     * system received it. It also records every motion-sample publication that
     * the independent observer received. processData checks that each step's
     * sample was published once, equal to its record, with its producer and
     * sample time. Each sample must be published within 100 ms of wall-clock
     * time after the driving system received it.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective publishVehicleStateObjective {
      verify reqPublishVehicleState { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PublishHealthPeriodicallyVerification {
    doc /*
     * Test of REQ-DRIVING-017. collectData records a 60 s window of a run of
     * SC-DRIVING-001 that includes priming, driving, and a stop. In that
     * window, it records every health publication received by the independent
     * observer with its arrival time on the host's monotonic clock.
     * processData checks that no two consecutive health publications are more
     * than 200 ms apart. It also checks that each holds mode, stop cause while
     * stopped, newest valid plan age, producer, and production time.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective publishHealthPeriodicallyObjective {
      verify reqPublishHealthPeriodically { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlansIndependentOfObservationVerification {
    doc /*
     * Test of REQ-DRIVING-018. collectData records plans and commands from
     * four runs on the same recorded inputs. Two are reference runs with the
     * SDV Core VM receiving normally; one receives every publication 1 s late,
     * and one runs with it stopped. processData measures how far plans and
     * commands of the late and stopped runs differ from the first reference
     * run. It checks that neither differs more than the second reference run
     * does.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective plansIndependentOfObservationObjective {
      verify reqPlansIndependentOfObservation { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlanningTimeIndependentOfObservationVerification {
    doc /*
     * Test of REQ-DRIVING-019. collectData records the planning time of
     * REQ-DRIVING-013 for every plan of the four runs of VC-DRIVING-018.
     * processData computes the 99th percentile of planning time per run. It
     * checks that any two of the four runs differ by no more than 10 ms.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective planningTimeIndependentOfObservationObjective {
      verify reqPlanningTimeIndependentOfObservation { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StopResponseDecelerationVerification {
    doc /*
     * Test of REQ-DRIVING-020. collectData records acceleration commands from
     * two runs of SC-DRIVING-003 that enter the stop response at 10 m/s and at
     * 20 m/s. Recording spans from the start of the stop response to
     * standstill. processData checks a commanded deceleration of 4 m/s² within
     * 0.2 m/s² over that span in both runs.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stopResponseDecelerationObjective {
      verify reqStopResponseDeceleration { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StopResponseSteeringHeldVerification {
    doc /*
     * Test of REQ-DRIVING-021. collectData records steering commands from the
     * two runs of VC-DRIVING-020. It also records the last steering command
     * computed from a valid plan before the stop response began. processData
     * checks that the steering command stays at that last value from the start
     * of the stop response until standstill.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stopResponseSteeringHeldObjective {
      verify reqStopResponseSteeringHeld { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StandstillAfterStopVerification {
    doc /*
     * Test of REQ-DRIVING-022. collectData records the vehicle's motion and
     * commands from standstill to run end in the two runs of VC-DRIVING-020.
     * It also records each command's named plan and that plan's production
     * time. processData checks that the vehicle stays at standstill to the end
     * of the run. It also checks that no command was computed from a plan made
     * after the stop response began.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective standstillAfterStopObjective {
      verify reqStandstillAfterStop { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StopOnDegradedCameraImagesVerification {
    doc /*
     * Test of REQ-DRIVING-023. collectData records when the stop response
     * starts in two runs of SC-DRIVING-003 and one fault-free run of
     * SC-DRIVING-001. In the SC-DRIVING-003 runs, the bench withholds one
     * camera's images or delivers a corrupt image. processData checks that the
     * stop response began within 100 ms of simulation time after the 200 ms
     * limit passed or the corrupt image arrived. It also checks that the stop
     * response did not begin in the fault-free run.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stopOnDegradedCameraImagesObjective {
      verify reqStopOnDegradedCameraImages { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StopOnDegradedMotionVerification {
    doc /*
     * Test of REQ-DRIVING-024. collectData records when the stop response
     * starts in two runs of SC-DRIVING-003. In one run, the bench freezes
     * motion samples; in the other, it delivers a sample with a non-finite
     * value. processData checks that the stop response began within 100 ms of
     * simulation time after the 200 ms limit was passed or the invalid sample
     * arrived.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stopOnDegradedMotionObjective {
      verify reqStopOnDegradedMotion { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StopOnDegradedRouteVerification {
    doc /*
     * Test of REQ-DRIVING-025. collectData records when the stop response
     * starts in two runs of SC-DRIVING-003. In one run, the bench stops the
     * route; in the other, it delivers a route with an empty corridor.
     * processData checks that the stop response began within 100 ms of
     * simulation time after the 1 s limit passed or the empty route arrived.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stopOnDegradedRouteObjective {
      verify reqStopOnDegradedRoute { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StopOnStalePlanVerification {
    doc /*
     * Test of REQ-DRIVING-026. collectData records the newest valid plan's age
     * at each command and when the stop response starts in two runs of
     * SC-DRIVING-003. In one run, the bench stalls planning; in the other, it
     * drops plans. processData checks that the stop response began within 100
     * ms of simulation time after that age passed 300 ms.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stopOnStalePlanObjective {
      verify reqStopOnStalePlan { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StopOnInvalidPlanVerification {
    doc /*
     * Test of REQ-DRIVING-027. collectData records commands and when the stop
     * response starts in two runs of SC-DRIVING-003. In one run, the bench
     * injects a plan with a non-finite value; in the other, it injects a
     * 63-pair plan. processData checks that the stop response began within 100
     * ms of simulation time after the invalid plan arrived. It also checks
     * that no command was computed from that plan.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stopOnInvalidPlanObjective {
      verify reqStopOnInvalidPlan { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StopOnLostCommandsVerification {
    doc /*
     * Test of REQ-DRIVING-028. collectData records actuation commands from a
     * run of SC-DRIVING-001 where the bench stops the driving system's S-CORE
     * communication. It also records the simulation time of the last arriving
     * command. processData checks that actuation commands follow the stop
     * response from no later than 300 ms of simulation time after that last
     * command arrived.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stopOnLostCommandsObjective {
      verify reqStopOnLostCommands { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PublishStopVerification {
    doc /*
     * Test of REQ-DRIVING-029. In each run of VC-DRIVING-023 to VC-DRIVING-028,
     * collectData records when the stop response starts and the stop
     * publication with its cause. It also records every later health
     * publication, each with its arrival time on the host's monotonic clock.
     * processData checks that the stop publication with that run's cause
     * followed within 100 ms of wall-clock time after the stop response began.
     * It also checks that every later health publication shows the mode
     * stopped.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective publishStopObjective {
      verify reqPublishStop { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StampInputsVerification {
    doc /*
     * Test of REQ-DRIVING-030. collectData records every camera image and
     * motion sample in a run of SC-DRIVING-001, with its time stamp and named
     * clock. processData checks that each carries a capture time marked as
     * simulation time.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stampInputsObjective {
      verify reqStampInputs { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StampPlansVerification {
    doc /*
     * Test of REQ-DRIVING-031. collectData records every plan in the records
     * of a run of SC-DRIVING-001 with its two time stamps and the clock each
     * names. processData checks that each plan carries its newest camera
     * image's capture time marked as simulation time. It also checks for a
     * production time marked as the host's monotonic clock.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stampPlansObjective {
      verify reqStampPlans { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StampCommandsVerification {
    doc /*
     * Test of REQ-DRIVING-032. collectData records every command in the run
     * records of SC-DRIVING-001 with its named plan, issue time, actuation
     * time, and named clocks. From the records alone, processData computes
     * input age at actuation and planning interval in simulation time. From
     * the records alone, it also computes planning time and S-CORE transport
     * delay on the host's monotonic clock. If any quantity requires combining
     * times from two domains, it gives failObservedBehavior.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective stampCommandsObjective {
      verify reqStampCommands { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def RecordRunIdentityVerification {
    doc /*
     * Test of REQ-DRIVING-033. collectData records the run record of a run of
     * SC-DRIVING-001 with its write time and the first plan's time. It also
     * records the checkpoint SHA-256, configuration SHA-256, and source
     * revision that the independent observer derives from the named files and
     * checkout. processData checks that the record precedes the first plan and
     * that the derived values equal the recorded ones.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective recordRunIdentityObjective {
      verify reqRecordRunIdentity { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlansNameRunRecordVerification {
    doc /*
     * Test of REQ-DRIVING-034. collectData records every plan in the
     * records of a run of SC-DRIVING-001 with the run record it names.
     * processData checks that every plan names the run record of
     * REQ-DRIVING-033 of that run.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective plansNameRunRecordObjective {
      verify reqPlansNameRunRecord { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def RefuseUnpinnedCheckpointVerification {
    doc /*
     * Test of REQ-DRIVING-035. collectData records plans, vehicle motion, and
     * health publications across two starts. One start uses a checkpoint file
     * differing from the named one in a single byte; the other uses a
     * configuration naming no checkpoint SHA-256. In both starts, processData
     * checks that no plan was produced, the vehicle stayed at standstill, and
     * health names the mismatch.
     */
    subject verifiedBench : ClosedLoopDrivingVerificationBench;
    objective refuseUnpinnedCheckpointObjective {
      verify reqRefuseUnpinnedCheckpoint { subject drivingSystem = verifiedBench.drivingSoftware; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedDrivingRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedDrivingRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : DrivingEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : DrivingEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapDrivingEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification <'VC-DRIVING-001'> planPerStepVerification : PlanPerStepVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-002'> planByCheckpointInferenceVerification : PlanByCheckpointInferenceVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-003'> cameraImagesInCheckpointFormVerification : CameraImagesInCheckpointFormVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-004'> cameraHistoryVerification : CameraHistoryVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-005'> projectionOperatorsVerification : ProjectionOperatorsVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-006'> mapContextRasterVerification : MapContextRasterVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-007'> routeMaskRasterVerification : RouteMaskRasterVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-008'> egoMotionHistoryVerification : EgoMotionHistoryVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-009'> holdUntilHistoriesCompleteVerification : HoldUntilHistoriesCompleteVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-010'> historiesFromCapturedInputsVerification : HistoriesFromCapturedInputsVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-011'> commandsFromNewestValidPlanVerification : CommandsFromNewestValidPlanVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It adds the
     * simulator server with its simulated sensor rig, the route provider, and
     * plan injection on the plan topic, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-012'> commandsWithinActuationLimitsVerification : CommandsWithinActuationLimitsVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It adds the
     * simulator server with its simulated sensor rig, the route provider, and
     * plan injection on the plan topic, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-013'> planWithinPlanningPeriodVerification : PlanWithinPlanningPeriodVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-014'> plansAndCommandsOverSCOREVerification : PlansAndCommandsOverSCOREVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services, plus the
     * simulator server, simulated sensor rig, and route provider. It adds the
     * bench's stop of the S-CORE communication of the driving system during
     * the run, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-015'> publishPlansVerification : PublishPlansVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services, plus the
     * simulator server, simulated sensor rig, and route provider. It adds a
     * publication observer independent of the three programs, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-016'> publishVehicleStateVerification : PublishVehicleStateVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services, plus the
     * simulator server, simulated sensor rig, and route provider. It adds a
     * publication observer independent of the three programs, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-017'> publishHealthPeriodicallyVerification : PublishHealthPeriodicallyVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services, plus the
     * simulator server, simulated sensor rig, and route provider. It adds a
     * publication observer independent of the three programs, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-018'> plansIndependentOfObservationVerification : PlansIndependentOfObservationVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-004
     * (DrivingScenarioIdentity::aaosUnavailable). Bench: the Linux host with
     * the three programs, plus recorded inputs of one SC-DRIVING-001 run
     * replayed in place of the simulator. It includes the AAOS SDV guests
     * under KVM in four runs, two of them references. The SDV Core VM runs
     * receiving normally, receiving every publication 1 s late, and stopped.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-019'> planningTimeIndependentOfObservationVerification : PlanningTimeIndependentOfObservationVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-004
     * (DrivingScenarioIdentity::aaosUnavailable). Bench: the Linux host with
     * the three programs, plus recorded inputs of one SC-DRIVING-001 run
     * replayed in place of the simulator. It includes the AAOS SDV guests
     * under KVM in four runs, two of them references. The SDV Core VM runs
     * receiving normally, receiving every publication 1 s late, and stopped.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-020'> stopResponseDecelerationVerification : StopResponseDecelerationVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan). Bench: the Linux host
     * with the three programs under Launch Manager and S-CORE services, plus
     * the simulator server, simulated sensor rig, and route provider. It adds
     * the bench's input faults named in the case, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-021'> stopResponseSteeringHeldVerification : StopResponseSteeringHeldVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan). Bench: the Linux host
     * with the three programs under Launch Manager and S-CORE services, plus
     * the simulator server, simulated sensor rig, and route provider. It adds
     * the bench's input faults named in the case, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-022'> standstillAfterStopVerification : StandstillAfterStopVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan). Bench: the Linux host
     * with the three programs under Launch Manager and S-CORE services, plus
     * the simulator server, simulated sensor rig, and route provider. It adds
     * the bench's input faults named in the case, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-023'> stopOnDegradedCameraImagesVerification : StopOnDegradedCameraImagesVerification {
    doc /*
     * Not started. Scenarios: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan) for the two runs with
     * a camera fault and SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute) for the run without one.
     * Bench: the Linux host with the three programs under Launch Manager and
     * S-CORE services, plus the simulator server, simulated sensor rig, and
     * route provider. It adds the bench's input faults named in the case, with
     * no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-024'> stopOnDegradedMotionVerification : StopOnDegradedMotionVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan). Bench: the Linux host
     * with the three programs under Launch Manager and S-CORE services, plus
     * the simulator server, simulated sensor rig, and route provider. It adds
     * the bench's input faults named in the case, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-025'> stopOnDegradedRouteVerification : StopOnDegradedRouteVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan). Bench: the Linux host
     * with the three programs under Launch Manager and S-CORE services, plus
     * the simulator server, simulated sensor rig, and route provider. It adds
     * the bench's input faults named in the case, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-026'> stopOnStalePlanVerification : StopOnStalePlanVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan). Bench: the Linux host
     * with the three programs under Launch Manager and S-CORE services, plus
     * the simulator server, simulated sensor rig, and route provider. It adds
     * the bench's input faults named in the case, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-027'> stopOnInvalidPlanVerification : StopOnInvalidPlanVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan). Bench: the Linux host
     * with the three programs under Launch Manager and S-CORE services, plus
     * the simulator server, simulated sensor rig, and route provider. It adds
     * the bench's input faults named in the case, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-028'> stopOnLostCommandsVerification : StopOnLostCommandsVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services, plus the
     * simulator server, simulated sensor rig, and route provider. It adds the
     * bench's stop of the S-CORE communication of the driving system during
     * the run, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-029'> publishStopVerification : PublishStopVerification {
    doc /*
     * Not started. Scenarios: SC-DRIVING-003
     * (DrivingScenarioIdentity::degradedInputOrPlan) and SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute), as the runs of
     * VC-DRIVING-023 to VC-DRIVING-028 have them. Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services, plus the
     * simulator server, simulated sensor rig, and route provider. It adds the
     * bench's input faults and stop of S-CORE communication named in those
     * cases, with no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-030'> stampInputsVerification : StampInputsVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-031'> stampPlansVerification : StampPlansVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-032'> stampCommandsVerification : StampCommandsVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-033'> recordRunIdentityVerification : RecordRunIdentityVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-034'> plansNameRunRecordVerification : PlansNameRunRecordVerification {
    doc /*
     * Not started. Scenario: SC-DRIVING-001
     * (DrivingScenarioIdentity::closedLoopRoute). Bench: the Linux host with
     * the three programs under Launch Manager and S-CORE services. It also
     * includes the simulator server with the simulated sensor rig and route
     * provider, and no guest.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  verification <'VC-DRIVING-035'> refuseUnpinnedCheckpointVerification : RefuseUnpinnedCheckpointVerification {
    doc /*
     * Not started. Scenario: none (a start condition of REQ-DRIVING-035)
     * (DrivingScenarioIdentity::checkpointRefusal). Bench: the Linux host with
     * the three programs under Launch Manager and the simulator server for
     * standstill, with no guest. It uses a checkpoint file differing from the
     * named one in a single byte, and a configuration naming no checkpoint
     * SHA-256.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> closedLoopDrivingVerificationBench;
  }

  item gapBoundedCloudCampaign : IncrementGap {
    doc /*
     * A GPU and KVM host layout describes the bench, not a vehicle
     * deployment. Another run needs a capacity check, a storage and cost
     * bound, sufficient credit and authorization. The shutdown limit must
     * allow time to export the evidence. Quota and budget alerts do not
     * enforce that limit.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  part closedLoopVerificationEnvironment : System2EngineeringAndAssuranceSystem {
    doc /*
     * CARLA sensor rendering and vehicle dynamics, candidate cloud GPU and
     * KVM hosts, integration instrumentation and capture enable engineering
     * and verification. They are not vehicle features or contents of the
     * candidate System 1 driving-function boundary. AAOS observation uses
     * real software, without declaring a production driver-HMI capability.
     */
  }

  part closedLoopDrivingVerificationSystem {
    doc /*
     * The verification system performs the cases on the three-host bench.
     * GAP-DRIVING-009 tracks the environment identity in the evidence record.
     */
    perform planPerStepVerification;
    perform planByCheckpointInferenceVerification;
    perform cameraImagesInCheckpointFormVerification;
    perform cameraHistoryVerification;
    perform projectionOperatorsVerification;
    perform mapContextRasterVerification;
    perform routeMaskRasterVerification;
    perform egoMotionHistoryVerification;
    perform holdUntilHistoriesCompleteVerification;
    perform historiesFromCapturedInputsVerification;
    perform commandsFromNewestValidPlanVerification;
    perform commandsWithinActuationLimitsVerification;
    perform planWithinPlanningPeriodVerification;
    perform plansAndCommandsOverSCOREVerification;
    perform publishPlansVerification;
    perform publishVehicleStateVerification;
    perform publishHealthPeriodicallyVerification;
    perform plansIndependentOfObservationVerification;
    perform planningTimeIndependentOfObservationVerification;
    perform stopResponseDecelerationVerification;
    perform stopResponseSteeringHeldVerification;
    perform standstillAfterStopVerification;
    perform stopOnDegradedCameraImagesVerification;
    perform stopOnDegradedMotionVerification;
    perform stopOnDegradedRouteVerification;
    perform stopOnStalePlanVerification;
    perform stopOnInvalidPlanVerification;
    perform stopOnLostCommandsVerification;
    perform publishStopVerification;
    perform stampInputsVerification;
    perform stampPlansVerification;
    perform stampCommandsVerification;
    perform recordRunIdentityVerification;
    perform plansNameRunRecordVerification;
    perform refuseUnpinnedCheckpointVerification;
  }

  dependency verificationSystemIsTheClosedLoopVerificationEnvironment
    from closedLoopDrivingVerificationSystem to closedLoopVerificationEnvironment;
  dependency environmentGapOnVerificationSystem
    from gapDrivingVerificationEnvironmentOpen to closedLoopDrivingVerificationSystem;

  item def ClosedLoopDrivingClaim :> AssuranceClaim;

  item def ClosedLoopDrivingArgument :> AssuranceArgument;

  item def ClosedLoopDrivingCounterClaim :> AssuranceCounterClaim;

  item drivenAlongTheRouteClaim : ClosedLoopDrivingClaim {
    doc /*
     * Answers drivenAlongTheRouteConcern. In SC-DRIVING-001 for
     * DRIVING-CONFIG-001 on the bench, the vehicle follows the route
     * navigation gave from the pinned checkpoint's plans. The checkpoint
     * infers one plan per 100 ms of simulation time from each step's camera
     * images, ego-motion history, and route. Every command is computed from
     * the newest valid plan, after holding the vehicle until its histories are
     * complete.
     * This claim remains open. The baseline accepts no runtime evidence.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
    comment /*
       * The claim requires retained records of a run of SC-DRIVING-001
       * bound to DRIVING-CONFIG-001 and its receipt, with the checkpoint's
       * own plans; it excludes driving quality beyond following the route,
       * on-road behavior, and any claim about a vehicle's sensors.
       */
  }

  item checkpointCommandAuthorityClaim : ClosedLoopDrivingClaim {
    doc /*
     * Answers checkpointCommandAuthorityConcern. Every command at vehicle
     * actuation comes from a plan of the pinned checkpoint and from nothing
     * else. No autopilot, traffic manager, recording, replay, overlay, or
     * scripted control reaches actuation. Every command names its plan, and
     * every plan names its inference and its run record. Commands stay within
     * configured limits, and any checkpoint other than the pinned one produces
     * no plan.
     * This claim remains open. The baseline accepts no runtime evidence.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
    comment /*
       * The claim requires the command records, the simulator's control log
       * and the plan injections of the cases it cites; it excludes any
       * claim about the quality of the checkpoint's plans.
       */
  }

  item scoreCommandPathClaim : ClosedLoopDrivingClaim {
    doc /*
     * Answers scoreCommandPathConcern. Plans and commands computed from them
     * travel from planning to vehicle actuation only over Eclipse S-CORE
     * communication. Every actuation command matches its plan in the S-CORE
     * communication records. When S-CORE communication stops, no further
     * command from a plan reaches actuation. In that case, the stop response
     * applies at actuation within 300 ms of simulation time.
     * This claim remains open. The baseline accepts no runtime evidence.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
    comment /*
       * The claim requires the S-CORE communication records of the host and
       * the command records of the runs it cites; it excludes the hops
       * inside the agent, which the owner's reading of REQ-DRIVING-014
       * leaves to the framework's communication layer, and any claim about
       * S-CORE beyond the pinned components.
       */
  }

  item observationFidelityClaim : ClosedLoopDrivingClaim {
    doc /*
     * Answers aaosObservationFidelityConcern. AAOS SDV receives what the
     * driving system published. Publications cover each plan, each step's
     * motion sample, health at least every 200 ms of wall-clock time, and the
     * stop with its cause. Each publication carries its producer and its time.
     * Whether AAOS SDV receives publications on time, late, or never, plans
     * and commands stay within two reference runs' variation. Planning time
     * also stays within the variation of two reference runs.
     * This claim remains open. The baseline accepts no runtime evidence.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
    comment /*
       * The claim requires the publications an independent observer
       * received and the plans and commands of the four runs on replayed
       * inputs; it excludes the rendering and the latency of the IVI
       * display, which the increment observes and does not claim.
       */
  }

  item degradedInputBehaviorClaim : ClosedLoopDrivingClaim {
    doc /*
     * Answers degradedInputBehaviorConcern. This holds when camera images,
     * motion samples, route, or plans are missing, invalid, or stale, or when
     * no command reaches actuation. In those cases, the driving system starts
     * the stop response within the stated simulation-time limit. It then
     * decelerates at 4 m/s² with steering held until standstill and holds
     * standstill to the end of the run. It also publishes the stop with its
     * cause within 100 ms of wall-clock time.
     * This claim remains open. The baseline accepts no runtime evidence.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
    comment /*
       * The claim requires the runs of SC-DRIVING-003 with the faults the
       * cases name; it excludes any fault the cases do not inject and any
       * safety claim about the stop response.
       */
  }

  item timeDomainHonestyClaim : ClosedLoopDrivingClaim {
    doc /*
     * Answers timeDomainHonestyConcern. Every record carries its time in the
     * domain it was measured in. Simulation time stamps captures, steps, plan
     * age, and actuation; the host's monotonic clock stamps production, issue,
     * and transport. Every limit is met in its own domain, and no computation
     * combines the two. The 100 ms planning period holds in wall-clock time at
     * a real-time factor of at least 0.95 on the bench host.
     * This claim remains open. The baseline accepts no runtime evidence.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
    comment /*
       * The claim requires the stamped records of the runs it cites; it
       * excludes real-time operation on target hardware and any claim about
       * the simulation's real-time factor beyond the window measured.
       */
  }

  item reproducibleClosedLoopEvidenceClaim : ClosedLoopDrivingClaim {
    doc /*
     * Answers reproducibleClosedLoopEvidenceConcern. Before its first plan,
     * each run is identified by the checkpoint, source revision, and
     * configuration it ran, and each plan names that record. Another engineer
     * re-derives those identities from the named files and checkout. Offline
     * inference of the pinned checkpoint on recorded inputs reproduces each
     * plan within 1 %. The run's evidence record binds DRIVING-CONFIG-001, its
     * receipt, and the S-CORE component and simulator pins. The bench
     * recording shows the simulator's view and the IVI display together with
     * both clocks.
     * This claim remains open. The baseline accepts no runtime evidence.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
    comment /*
       * The claim requires the run records, the retained evidence records
       * and the bench recordings; it excludes the reproduction of a run's
       * trajectory, which the simulator's dynamics and the planning time do
       * not make deterministic.
       */
  }

  item drivenAlongTheRouteArgument : ClosedLoopDrivingArgument {
    doc /*
     * Argues the requirement success criteria verified by VC-DRIVING-001,
     * VC-DRIVING-002, VC-DRIVING-003, VC-DRIVING-004, VC-DRIVING-005,
     * VC-DRIVING-006, VC-DRIVING-007, and VC-DRIVING-008. It also cites
     * VC-DRIVING-009, VC-DRIVING-010, VC-DRIVING-011, VC-DRIVING-012,
     * VC-DRIVING-033, and VC-DRIVING-034, each from the retained record of its
     * run. The argument holds once every cited case has a pass verdict and
     * fails with any fail. An inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item checkpointCommandAuthorityArgument : ClosedLoopDrivingArgument {
    doc /*
     * Argues the requirement success criteria verified by VC-DRIVING-002,
     * VC-DRIVING-011, VC-DRIVING-012, VC-DRIVING-033, VC-DRIVING-034, and
     * VC-DRIVING-035, each from its run's retained record. The argument holds
     * once every cited case has a pass verdict and fails with any fail. An
     * inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item scoreCommandPathArgument : ClosedLoopDrivingArgument {
    doc /*
     * Argues the requirement success criteria verified by VC-DRIVING-014 and
     * VC-DRIVING-028, each from the retained record of its run. The argument
     * holds once every cited case has a pass verdict and fails with any fail.
     * An inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item observationFidelityArgument : ClosedLoopDrivingArgument {
    doc /*
     * Argues the requirement success criteria verified by VC-DRIVING-015,
     * VC-DRIVING-016, VC-DRIVING-017, VC-DRIVING-018, VC-DRIVING-019, and
     * VC-DRIVING-029, each from its run's retained record. The argument holds
     * once every cited case has a pass verdict and fails with any fail. An
     * inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item degradedInputBehaviorArgument : ClosedLoopDrivingArgument {
    doc /*
     * Argues the requirement success criteria verified by VC-DRIVING-009,
     * VC-DRIVING-020, VC-DRIVING-021, VC-DRIVING-022, VC-DRIVING-023, and
     * VC-DRIVING-024. It also cites VC-DRIVING-025, VC-DRIVING-026,
     * VC-DRIVING-027, VC-DRIVING-028, and VC-DRIVING-029, each from the
     * retained record of its run. The argument holds once every cited case has
     * a pass verdict and fails with any fail. An inconclusive or error verdict
     * leaves it open.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item timeDomainHonestyArgument : ClosedLoopDrivingArgument {
    doc /*
     * Argues the requirement success criteria verified by VC-DRIVING-001,
     * VC-DRIVING-013, VC-DRIVING-030, VC-DRIVING-031, and VC-DRIVING-032, each
     * from its run's retained record. The argument holds once every cited case
     * has a pass verdict and fails with any fail. An inconclusive or error
     * verdict leaves it open.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item reproducibleClosedLoopEvidenceArgument : ClosedLoopDrivingArgument {
    doc /*
     * Argues the requirement success criteria verified by VC-DRIVING-002,
     * VC-DRIVING-033, and VC-DRIVING-034, each from the retained record of its
     * run. The argument holds once every cited case has a pass verdict and
     * fails with any fail. An inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item counterClaimSimulatedSensorsAndDynamics : ClosedLoopDrivingCounterClaim {
    doc /*
     * The proof holds for images the simulator renders at the rig's geometry
     * and for the simulator's ground-truth vehicle state. It must not be read
     * as a statement about vehicle cameras, motion sensors, the checkpoint on
     * real images, or on-road behavior (ASM-DRIVING-004,
     * roadDeploymentOutOfScope).
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item counterClaimNoRealTimeOnTarget : ClosedLoopDrivingCounterClaim {
    doc /*
     * The planning period is met on the bench host at a real-time factor of at
     * least 0.95 in a measured window. It must not be read as 10 Hz real-time
     * operation on target hardware or as a performance promise
     * (gapClosedLoopPerformance).
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item counterClaimNoSafetyOrCertification : ClosedLoopDrivingCounterClaim {
    doc /*
     * No safety, cybersecurity, compliance, certification, or
     * production-readiness claim. The stop response is the bench behavior the
     * requirements state, not a safety concept. The existing AEBS emergency
     * path is neither changed nor reused as driving proof
     * (roadDeploymentOutOfScope, existingAEBSBehaviorOutOfScope).
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item counterClaimNoMembership : ClosedLoopDrivingCounterClaim {
    doc /*
     * DRIVING-CONFIG-001 is a valid, not admitted configuration. A passed case
     * makes no member product and amends no scope decision. The member
     * decision follows the evidence (gapProductLineAdmission).
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item counterClaimCheckpointRightsAndTransfer : ClosedLoopDrivingCounterClaim {
    doc /*
     * The checkpoint's terms and provenance are unresolved; nothing is
     * claimed about its commercial use, and nothing about upstream's
     * AlpaSim results transfers to this bench (gapAdoptionAndRights).
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item counterClaimBoundedFaults : ClosedLoopDrivingCounterClaim {
    doc /*
     * The degraded-input proof covers the faults the cases inject and no
     * other fault model; a fault the cases do not name is not covered
     * (gapModelInputAndFeedback).
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  item counterClaimEnvironmentOpenNoVerdict : ClosedLoopDrivingCounterClaim {
    doc /*
     * No accepted run record binds the hosts, their images and the clocks
     * of the recordings. The bench design does not establish a verdict.
     * GAP-DRIVING-009 tracks the environment identity in the evidence record.
     */
    ref part :>> claimSubject : ClosedLoopDrivingVerificationBench;
  }

  dependency claimSupportedByDrivenAlongTheRouteArgument
    from drivenAlongTheRouteArgument to drivenAlongTheRouteClaim;
  dependency claimSupportedByCheckpointCommandAuthorityArgument
    from checkpointCommandAuthorityArgument to checkpointCommandAuthorityClaim;
  dependency claimSupportedByScoreCommandPathArgument
    from scoreCommandPathArgument to scoreCommandPathClaim;
  dependency claimSupportedByObservationFidelityArgument
    from observationFidelityArgument to observationFidelityClaim;
  dependency claimSupportedByDegradedInputBehaviorArgument
    from degradedInputBehaviorArgument to degradedInputBehaviorClaim;
  dependency claimSupportedByTimeDomainHonestyArgument
    from timeDomainHonestyArgument to timeDomainHonestyClaim;
  dependency claimSupportedByReproducibleClosedLoopEvidenceArgument
    from reproducibleClosedLoopEvidenceArgument to reproducibleClosedLoopEvidenceClaim;
  dependency drivenAlongTheRouteArgumentCitesCases
    from drivenAlongTheRouteArgument
    to planPerStepVerification,
      planByCheckpointInferenceVerification,
      cameraImagesInCheckpointFormVerification,
      cameraHistoryVerification,
      projectionOperatorsVerification,
      mapContextRasterVerification,
      routeMaskRasterVerification,
      egoMotionHistoryVerification,
      holdUntilHistoriesCompleteVerification,
      historiesFromCapturedInputsVerification,
      commandsFromNewestValidPlanVerification,
      commandsWithinActuationLimitsVerification,
      recordRunIdentityVerification,
      plansNameRunRecordVerification;
  dependency checkpointCommandAuthorityArgumentCitesCases
    from checkpointCommandAuthorityArgument
    to planByCheckpointInferenceVerification,
      commandsFromNewestValidPlanVerification,
      commandsWithinActuationLimitsVerification,
      recordRunIdentityVerification,
      plansNameRunRecordVerification,
      refuseUnpinnedCheckpointVerification;
  dependency scoreCommandPathArgumentCitesCases
    from scoreCommandPathArgument
    to plansAndCommandsOverSCOREVerification,
      stopOnLostCommandsVerification;
  dependency observationFidelityArgumentCitesCases
    from observationFidelityArgument
    to publishPlansVerification,
      publishVehicleStateVerification,
      publishHealthPeriodicallyVerification,
      plansIndependentOfObservationVerification,
      planningTimeIndependentOfObservationVerification,
      publishStopVerification;
  dependency degradedInputBehaviorArgumentCitesCases
    from degradedInputBehaviorArgument
    to holdUntilHistoriesCompleteVerification,
      stopResponseDecelerationVerification,
      stopResponseSteeringHeldVerification,
      standstillAfterStopVerification,
      stopOnDegradedCameraImagesVerification,
      stopOnDegradedMotionVerification,
      stopOnDegradedRouteVerification,
      stopOnStalePlanVerification,
      stopOnInvalidPlanVerification,
      stopOnLostCommandsVerification,
      publishStopVerification;
  dependency timeDomainHonestyArgumentCitesCases
    from timeDomainHonestyArgument
    to planPerStepVerification,
      planWithinPlanningPeriodVerification,
      stampInputsVerification,
      stampPlansVerification,
      stampCommandsVerification;
  dependency reproducibleClosedLoopEvidenceArgumentCitesCases
    from reproducibleClosedLoopEvidenceArgument
    to planByCheckpointInferenceVerification,
      recordRunIdentityVerification,
      plansNameRunRecordVerification;
  dependency counterClaimSimulatedSensorsAndDynamicsBoundTo
    from counterClaimSimulatedSensorsAndDynamics to asmSimulatedSensorsStandForTheVehicles;
  dependency counterClaimNoRealTimeOnTargetBoundTo
    from counterClaimNoRealTimeOnTarget to gapClosedLoopPerformance;
  dependency counterClaimNoSafetyOrCertificationBoundTo
    from counterClaimNoSafetyOrCertification to asmEngineeringUse;
  dependency counterClaimNoMembershipBoundTo
    from counterClaimNoMembership to gapProductLineAdmission;
  dependency counterClaimCheckpointRightsAndTransferBoundTo
    from counterClaimCheckpointRightsAndTransfer to gapAdoptionAndRights;
  dependency counterClaimBoundedFaultsBoundTo
    from counterClaimBoundedFaults to gapModelInputAndFeedback;
  dependency counterClaimEnvironmentOpenNoVerdictBoundTo
    from counterClaimEnvironmentOpenNoVerdict to gapDrivingVerificationEnvironmentOpen;

  concern drivingArgumentationAssuranceConcern : ArgumentationAssuranceConcern {
    doc /*
     * Systems engineers, verification engineers and open-source reviewers need
     * to distinguish closed-loop driving from a trajectory preview.
     * They must distinguish the proposal from what was realized, tested or accepted.
     * They need the claims stated before any run. Each claim needs its
     * supporting argument, the cases that argument cites, the record each run
     * retains, and the limits disclosed by counter-claims. They judge the
     * evidence against those claims, not claims fitted to results.
     * The draft runs do not close any claim.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view closedLoopDrivingAssuranceView {
    viewpoint selectedAssuranceViewpoint : ArgumentationAssuranceViewpoint {
      frame drivingArgumentationAssuranceConcern;
      frame timeDomainHonestyConcern;
      frame reproducibleClosedLoopEvidenceConcern;
    }
    doc /*
     * Shows the assurance argument for DRIVING-CONFIG-001. It exposes the
     * seven claims, their supporting arguments, the thirty-five cited cases,
     * the run evidence record and the bench. It shows the performer, its
     * environment and the gap in the record. It also exposes the seven
     * counter-claims beside the records that keep them open.
     * It frames time-domain honesty and reproducible evidence alongside
     * the argumentation concern. The assumptions and open gaps limit the claims.
     * A trajectory preview does not demonstrate closed-loop driving.
     */
    expose drivenAlongTheRouteClaim;
    expose checkpointCommandAuthorityClaim;
    expose scoreCommandPathClaim;
    expose observationFidelityClaim;
    expose degradedInputBehaviorClaim;
    expose timeDomainHonestyClaim;
    expose reproducibleClosedLoopEvidenceClaim;
    expose drivenAlongTheRouteArgument;
    expose checkpointCommandAuthorityArgument;
    expose scoreCommandPathArgument;
    expose observationFidelityArgument;
    expose degradedInputBehaviorArgument;
    expose timeDomainHonestyArgument;
    expose reproducibleClosedLoopEvidenceArgument;
    expose counterClaimSimulatedSensorsAndDynamics;
    expose counterClaimNoRealTimeOnTarget;
    expose counterClaimNoSafetyOrCertification;
    expose counterClaimNoMembership;
    expose counterClaimCheckpointRightsAndTransfer;
    expose counterClaimBoundedFaults;
    expose counterClaimEnvironmentOpenNoVerdict;
    expose planPerStepVerification;
    expose planByCheckpointInferenceVerification;
    expose cameraImagesInCheckpointFormVerification;
    expose cameraHistoryVerification;
    expose projectionOperatorsVerification;
    expose mapContextRasterVerification;
    expose routeMaskRasterVerification;
    expose egoMotionHistoryVerification;
    expose holdUntilHistoriesCompleteVerification;
    expose historiesFromCapturedInputsVerification;
    expose commandsFromNewestValidPlanVerification;
    expose commandsWithinActuationLimitsVerification;
    expose planWithinPlanningPeriodVerification;
    expose plansAndCommandsOverSCOREVerification;
    expose publishPlansVerification;
    expose publishVehicleStateVerification;
    expose publishHealthPeriodicallyVerification;
    expose plansIndependentOfObservationVerification;
    expose planningTimeIndependentOfObservationVerification;
    expose stopResponseDecelerationVerification;
    expose stopResponseSteeringHeldVerification;
    expose standstillAfterStopVerification;
    expose stopOnDegradedCameraImagesVerification;
    expose stopOnDegradedMotionVerification;
    expose stopOnDegradedRouteVerification;
    expose stopOnStalePlanVerification;
    expose stopOnInvalidPlanVerification;
    expose stopOnLostCommandsVerification;
    expose publishStopVerification;
    expose stampInputsVerification;
    expose stampPlansVerification;
    expose stampCommandsVerification;
    expose recordRunIdentityVerification;
    expose plansNameRunRecordVerification;
    expose refuseUnpinnedCheckpointVerification;
    expose RetainedDrivingRunEvidence;
    expose ClosedLoopDrivingVerificationBench;
    expose closedLoopVerificationEnvironment;
    expose closedLoopDrivingVerificationSystem;
    expose verificationSystemIsTheClosedLoopVerificationEnvironment;
    expose environmentGapOnVerificationSystem;
    expose gapDrivingVerificationEnvironmentOpen;
    expose asmSimulatedSensorsStandForTheVehicles;
    expose gapClosedLoopPerformance;
    expose asmEngineeringUse;
    expose gapProductLineAdmission;
    expose gapAdoptionAndRights;
    expose gapModelInputAndFeedback;
    expose DE4SDV_ClosedLoopDrivingSystem::asmSourceAuthenticity;
    expose DE4SDV_ClosedLoopDrivingSystem::asmCandidateReuse;
    expose DE4SDV_ClosedLoopDrivingSystem::gapTransportAndControl;
    expose gapBoundedCloudCampaign;
    expose claimSupportedByDrivenAlongTheRouteArgument;
    expose claimSupportedByCheckpointCommandAuthorityArgument;
    expose claimSupportedByScoreCommandPathArgument;
    expose claimSupportedByObservationFidelityArgument;
    expose claimSupportedByDegradedInputBehaviorArgument;
    expose claimSupportedByTimeDomainHonestyArgument;
    expose claimSupportedByReproducibleClosedLoopEvidenceArgument;
    expose drivenAlongTheRouteArgumentCitesCases;
    expose checkpointCommandAuthorityArgumentCitesCases;
    expose scoreCommandPathArgumentCitesCases;
    expose observationFidelityArgumentCitesCases;
    expose degradedInputBehaviorArgumentCitesCases;
    expose timeDomainHonestyArgumentCitesCases;
    expose reproducibleClosedLoopEvidenceArgumentCitesCases;
    expose counterClaimSimulatedSensorsAndDynamicsBoundTo;
    expose counterClaimNoRealTimeOnTargetBoundTo;
    expose counterClaimNoSafetyOrCertificationBoundTo;
    expose counterClaimNoMembershipBoundTo;
    expose counterClaimCheckpointRightsAndTransferBoundTo;
    expose counterClaimBoundedFaultsBoundTo;
    expose counterClaimEnvironmentOpenNoVerdictBoundTo;
    attribute maxCompartmentEntries = 0;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}

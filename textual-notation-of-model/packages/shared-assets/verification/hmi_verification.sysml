/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12, features/hmi/.
 * See configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
 * INC-HMI-001, phase 10, first slice: the verification cases. Each case
 * verifies one requirement of DE4SDV_HmiDisplayNeedsRequirements, checks the
 * success criteria that the requirement states and adds no criterion of its
 * own, and binds the subject of its requirement to the realization of the HMI
 * display in the configured product HMI-CONFIG-001 (phase 9). One case per
 * requirement, ten cases, VC-HMI-001 to VC-HMI-010. Nine are tests that read
 * runs of the scenarios among SC-HMI-001 to SC-HMI-007 that their criteria
 * name; VC-HMI-009 is the inspection of the realization that phase 8 records,
 * which REQ-HMI-009 asks for, and reads no run.
 *
 * The five choices of this slice are the owner decision of 2026-11-26, as
 * INC-DRIVING-002 took them: one case per requirement; an outcome vocabulary
 * and a verdict map specific to the display, with the six literals of
 * INC-DRIVING-002; the claims, their arguments and the counter-claims now, the
 * counter-claims from the non-claims of the system; one evidence record per
 * run, read by every case of that run; and the test environment as a gap that
 * continues the gaps of phase 8 until the readiness probes fix its host and its
 * topology.
 *
 * No case has started. No evidence record exists, and each requirement keeps
 * the verification status NotStarted. The doc of each case usage states the
 * scenarios that the case reads. The System 2 test environment is the
 * verification package's hmiDisplayVerificationEnvironment; the readiness
 * questions that phase 8
 * leaves open continue as GAP-HMI-005 until the probes fix its host and its
 * topology. The validation of the needs stays planned in phase 4 (SC-HMI-008 to
 * SC-HMI-013). This slice adds no validation case.
 *
 * Where the requirements leave a reading to the cases, the cases read them so.
 * A run that is missing, or whose record is partial, gives
 * inconclusiveMissingEvidence, never pass. While the tolerance of a drawn
 * position is not set (GAP-HMI-003), VC-HMI-001 gives
 * inconclusiveMissingEvidence for evidence that meets every other clause of its
 * criterion. The display with one changed build, image, sound file,
 * configuration file or start setting that the criterion of REQ-HMI-010 names
 * records its display identity outside a run, so that no criterion over each
 * run reads it. The scene that the cases read is the one that the context
 * stand-in of phase 8 publishes, since the candidate gives no scene at its
 * boundary (gapHmiSceneOutput).
 *
 * The outcome vocabulary and the verdict map are specific to the display, with the
 * six literals that INC-DRIVING-002 uses. The evidence record is one record per
 * run, read by every case of that run: it binds HMI-CONFIG-001 and the receipt
 * digest, the model revision, the run and its scenario, the display identity
 * record of REQ-HMI-010 and the engineer who hashes the named files again, the
 * candidate identity record of the driver-assistance increment, the two clock
 * spans, and the observations that phase 5 asks of System 2. The inspection of
 * REQ-HMI-009 keeps a record of its own. The claims are stated before
 * evidence, one for each phase 1 concern whose question the cases answer,
 * eight in
 * all, each with an argument that cites the planned cases that answer it. The
 * counter-claims restate the non-claims of the system and of the open gaps,
 * each tied to the record that keeps it open. A claim stated before its
 * evidence is a claim to be proven, not a result. This slice makes no result,
 * evidence, acceptance, safety, compliance or certification claim.
 */
package DE4SDV_HmiDisplayVerificationEvidence {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_AssuranceVocabulary::*;
  private import DE4SDV_HmiDisplayNeedsRequirements::*;
  private import DE4SDV_HmiDisplaySystem::asmHmiDrivingBenchReuse;
  private import DE4SDV_HmiDisplaySystem::gapHmiSceneOutput;
  private import DE4SDV_HmiDisplaySystem::gapHmiSceneContent;
  private import DE4SDV_HmiDisplaySystem::hmiDisplayInputsConcern;
  private import DE4SDV_HmiDisplaySystem::gapHmiRendererCollisionWarning;
  private import DE4SDV_HmiDisplaySystem::gapHmiRendererIntegration;
  private import DE4SDV_HmiDisplaySystem::gapHmiWarningPresentation;
  private import DE4SDV_HmiDisplaySystem::gapHmiWarningAvailability;
  private import DE4SDV_HmiDisplaySystem::gapHmiMemberGuestLayout;
  private import DE4SDV_HmiDisplaySystem::gapHmiStandaloneLinuxDisplay;
  private import DE4SDV_HmiDisplaySystem::gapHmiAAOSIntegratedGuestDisplay;
  private import DE4SDV_HmiDisplaySystem::gapHmiDisplayInProductLine;
  private import DE4SDV_HmiDisplaySystem::gapHmiUpstreamContact;
  private import DE4SDV_HmiDisplaySystem::hmiDisplayVerdictConcern;
  private import DE4SDV_HmiDisplayPhysicalSoftwareRealization::gapHmiBenchSpeedFeed;
  private import DE4SDV_HmiDisplayPhysicalSoftwareRealization::gapHmiDrawingToleranceUnset;
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  part hmiDisplayVerificationEnvironment : System2EngineeringAndAssuranceSystem {
    doc /*
     * CARLA renders the camera image and moves the vehicle and the targets, as
     * on the bench of the driver-assistance increment. The following System 2
     * elements enable engineering and verification:
     * - Cloud hosts and the scenario runner.
     * - The means that make Android in the IVI VM hang, end and restart.
     * - The record of what the candidate gives, the capture of the display and
     *   of the sound, the evaluators, and the recordings.
     *
     * They are not vehicle features and not contents of the System 1 boundary.
     * The capture observes the AAOS SDV and is no part of it.
     */
  }

  item asmHmiRendererWithoutGraphicsCard : IncrementAssumption {
    doc /*
     * A readiness probe on the target host must confirm this assumption
     * before architecture or verification relies on it. The high availability
     * renderer must draw without a graphics card while the SDV Core, IVI and
     * SDV Media VMs run together. Probe D6 does not establish this
     * for the target bench. If the assumption does not hold, the owner
     * decides how to proceed.
     */
  }
  item asmHmiSimulationStandsIn : IncrementAssumption {
    doc /*
     * The simulated road, vehicle and targets, and the vehicle speed that the
     * simulator gives, stand in for the road, the vehicle and its speed
     * signal. A verdict holds for that simulated configuration only.
     */
  }

  comment phase8RendererReadinessOpen about asmHmiRendererWithoutGraphicsCard
    /*
     * Bounded host-processor readiness probe D6 (2026-11-28) ran unmodified
     * HAR at the pinned revision (951af0fd) in the SDV Media VM beside the SDV
     * Core and IVI VMs on cloud host processors (g2-standard-16,
     * gfxstream_guest_angle_host_swiftshader, SELinux enforcing): in W1 harry
     * kept one PID with zero restarts over 719 s and 2,105 page flips across a
     * 600-sample speed ramp (593 processed in window, 7 superseded samples
     * each reaching a successor within 260.2 ms, presentation latency median
     * 25.43 ms, p99 52.81 ms, max 53.82 ms, zero over 100 ms, non-black share
     * 0.9822); in W2 20 of 20 samples on vehicle-speed (4 of 4 visual reads
     * matching the sent digits under mph, GAP-HMI-006) and 10 of 10 on w2b
     * were processed with the negative control holding, while
     * vehicle-speed-ext from the SDV Core VM stays untested for lack of a
     * publisher; in W3 5 of 5 IVI heartbeat cycles switched the center area
     * within about 2 s between black (heartbeat on) and an opaque dark-grey
     * bordered panel (heartbeat off, about 53 percent frame share, no
     * placeholder tiles or dashes) and back on restart while keeping vehicle
     * speed 123 on screen throughout; in W4 20 of 20 latency tuples gave
     * receive-to-frame t3 - t1 median 73.35 ms and max 94.11 ms (within 100
     * ms) and send-to-frame t3 - t0 median 127.0 ms and max 163.41 ms; and W6
     * found no assets/common/adas folder, zero AdasVizRenderer or ego-car
     * strings in harry, and empty external_scenes. Scope boundary: observed on
     * cloud host processors with unmodified HAR only, not on bench hardware
     * without a graphics card, not with two-plane composition or a producer in
     * the SDV Core VM, and not with DE4SDV's collision warning, scene-time
     * heartbeat or km/h changes (GAP-HMI-001, GAP-HMI-005, GAP-HMI-006); this
     * probe is not verification evidence for any VC-HMI case.
     */

  enum def HmiDisplayScenarioIdentity {
    doc /*
     * The scenario of a run, by its phase 2 identity, as the evidence record
     * names it:
     * - warningScenarios is SC-HMI-001: the warning scenarios of the
     *   driver-assistance increment on the display.
     * - noReactionScenarios is SC-HMI-002: its no-reaction scenarios on the
     *   display.
     * - sceneAppOut is SC-HMI-003: the app that draws the scene is out.
     * - androidBoots is SC-HMI-004: Android in the IVI VM boots.
     * - androidHangs is SC-HMI-005: Android in the IVI VM hangs.
     * - androidRestarts is SC-HMI-006: Android in the IVI VM restarts.
     * - warningRequestStops is SC-HMI-007: the warning request stops reaching
     *   the display.
     */
    warningScenarios;
    noReactionScenarios;
    sceneAppOut;
    androidBoots;
    androidHangs;
    androidRestarts;
    warningRequestStops;
  }

  enum def HmiDisplayEvidenceOutcome {
    doc /*
     * The outcome of processing a case's evidence against its requirement's
     * success criteria, using the six literals of INC-DRIVING-002:
     * - Evidence meeting the criteria gives passBoundedVerification.
     * - Evidence showing them not met gives failObservedBehavior.
     * - Missing or partial evidence gives inconclusiveMissingEvidence.
     * - A run that the test environment could not perform gives
     *   blockedTargetRuntime.
     * - Evidence that cannot be read gives errorEvidence.
     * - passBoundedValidation is a validation outcome, which no case of this
     *   slice performs.
     */
    passBoundedVerification;
    passBoundedValidation;
    failObservedBehavior;
    inconclusiveMissingEvidence;
    blockedTargetRuntime;
    errorEvidence;
  }

  calc def MapHmiDisplayEvidenceOutcomeToVerdict {
    in outcome : HmiDisplayEvidenceOutcome;
    return verdict : VerdictKind =
      if outcome == HmiDisplayEvidenceOutcome::passBoundedVerification? VerdictKind::pass
      else if outcome == HmiDisplayEvidenceOutcome::passBoundedValidation? VerdictKind::pass
      else if outcome == HmiDisplayEvidenceOutcome::failObservedBehavior? VerdictKind::fail
      else if outcome == HmiDisplayEvidenceOutcome::errorEvidence? VerdictKind::error
      else VerdictKind::inconclusive;
  }

  item def RetainedHmiDisplayRunEvidence {
    doc /*
     * The evidence record of one run; every case that reads the run reads this
     * record. It binds HMI-CONFIG-001 as its configurationIdentity.
     * receiptSha256 is the SHA-256 of the receipt the run ran against, as
     * HMI-CONFIG-001 asks of evidence that binds it. If it differs from the
     * receiptSha256 of HMI-CONFIG-001, the verdict holds for HMI-CONFIG-001
     * only if the configuration's own receipt record did not change. The pull
     * request that rebinds the digest states that fact. modelRevision is the
     * Git commit of the DE4SDV model the run evaluated.
     *
     * runIdentity names the run, one execution of the HMI display on one
     * scenario from its start to its end, and scenario names that scenario.
     * displayIdentityRecord names the display identity record made by the
     * identity recording service before the first frame on the display
     * (REQ-HMI-010). independentEngineerIdentity names the engineer who hashes
     * the named files again. candidateRecordIdentity names the candidate
     * identity record that the driver-assistance system records in the run
     * (REQ-DRIVING-044). simulationClockSpan and wallClockSpan are the two
     * clocks of the run, kept apart.
     *
     * retainedObservations names the records that phase 5 asks of System 2
     * (hmiTestbedObligationsOfPhase5):
     * - Each input value as its source gives it, with its simulation time, and
     *   where it reaches the display, with its arrival wall-clock time.
     * - Each frame on the display and the start of each sound, with their
     *   wall-clock times.
     * - The files and the settings that the display identity names.
     * - The times of the IVI VM outage and Eclipse S-CORE path stop made by
     *   fault injection, which REQ-HMI-001 and REQ-HMI-006 to REQ-HMI-008
     *   read.
     *
     * claimBoundary states what the record proves and what it does not. A
     * missing or partial record gives inconclusive, never pass. No record
     * exists.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute runIdentity : ScalarValues::String;
    attribute scenario : HmiDisplayScenarioIdentity;
    attribute displayIdentityRecord : ScalarValues::String;
    attribute independentEngineerIdentity : ScalarValues::String;
    attribute candidateRecordIdentity : ScalarValues::String;
    attribute simulationClockSpan : ScalarValues::String;
    attribute wallClockSpan : ScalarValues::String;
    attribute retainedObservations : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  item def RetainedHmiDisplayRealizationInspection {
    doc /*
     * The evidence record of the inspection of REQ-HMI-009, which reads the
     * realization and no run. It binds HMI-CONFIG-001 and its receipt as the
     * run record does. modelRevision is the Git commit of the DE4SDV model
     * whose phase 8 realization the inspection read. inspectedRealization
     * names what it read: HmiDisplaySoftwareRealization with its parts and
     * connections, phase 8 allocations, and the comment
     * phase8WarningPresentationSettled. That comment states that the IVI VM
     * runs no other warning presentation in the display's runs.
     * inspectorIdentity names who made the inspection. claimBoundary states
     * what the inspection proves and what it does not. A missing or partial
     * record gives inconclusive, never pass. No record exists.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute inspectedRealization : ScalarValues::String;
    attribute inspectorIdentity : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  part def HmiDisplayVerificationBench {
    doc /*
     * The bench of the verification cases of INC-HMI-001. System 1 is the
     * configured product HMI-CONFIG-001, which the bench refers to and does not
     * own. displayRealization is its realization of the HMI display, the system
     * of interest: the subject that each verified requirement binds. The System
     * 2 test environment is the verification package's
     * hmiDisplayVerificationEnvironment,
     * whose readiness stays open as GAP-HMI-005. The bench is not a product
     * selection.
     */
    ref part system1ConfiguredProduct :> DE4SDV_HmiDisplayVariabilityConfiguration::configuredProduct;
    ref part displayRealization :> DE4SDV_HmiDisplaySystem::hmiDisplaySystem
      = system1ConfiguredProduct.displayRealization;
  }

  part hmiDisplayVerificationBench : HmiDisplayVerificationBench;

  item <'GAP-HMI-005'> gapHmiVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * Open: the System 2 test environment is not shown to run the cases. It
     * continues the readiness questions phase 8 leaves open until probes fix
     * its host and topology.
     *
     * Readiness probe D6 (2026-11-28) ran unmodified HAR at 951af0fd in the
     * SDV Media VM beside the SDV Core and IVI VMs. It ran on cloud host
     * processors (g2-standard-16, gfxstream_guest_angle_host_swiftshader,
     * SELinux enforcing) and observed:
     * - W1: 2,105 page flips, 600-sample speed ramp, presentation max 53.82
     *   ms, and 7 superseded samples within 260.2 ms.
     * - W2: 20 of 20 samples on vehicle-speed under mph (GAP-HMI-006);
     *   vehicle-speed-ext from the SDV Core VM stays untested.
     * - W3: 5 of 5 IVI heartbeat cycles switching an opaque dark-grey bordered
     *   panel while keeping speed, with no placeholder tiles or dashes.
     * - W4: receive-to-frame t3 - t1 max 94.11 ms, and send-to-frame t3 - t0
     *   max 163.41 ms.
     * - W6: no built-in ADAS scene in harry-prebuilt.
     *
     * Still open:
     * - Non-cloud bench hardware without a graphics card
     *   (asmHmiRendererWithoutGraphicsCard).
     * - Which transport carries renderer topics from an SDV Core VM producer
     *   and whether the bench composes the two planes
     *   (gapHmiRendererIntegration).
     * - Which IVI image runs the app with scene-time heartbeats and how the
     *   sound is captured (gapHmiRendererIntegration).
     * - Which bench element feeds the simulator's speed into the vehicle data
     *   of the SDV Core VM (GAP-HMI-002).
     * - What stands in for the scene source, and how, decided with the scene's
     *   way out of the candidate (gapHmiSceneOutput).
     * - HAR code and design changes for collision warning, scene currency, and
     *   km/h speed display (GAP-HMI-006).
     *
     * The records, the faults and the lengths of the runs that the criteria
     * ask of System 2 are those that phase 5 states
     * (hmiTestbedObligationsOfPhase5). Readiness probe D6 is not verification
     * evidence for any case, and the target bench remains unverified. No
     * verification case has started and no evidence record exists.
     * The test environment remains open until the bench can run the cases.
     * Each further bench probe requires separate authorization from the
     * owner.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  /* Each case collects the evidence record of its runs, or of its inspection
   * (collectData). processData compares the record with the success criteria of
   * the verified requirement and gives a HmiDisplayEvidenceOutcome.
   * evaluateData maps the outcome to a VerdictKind with
   * MapHmiDisplayEvidenceOutcomeToVerdict. Each objective binds the subject of
   * its requirement to the realization of the HMI display in HMI-CONFIG-001. A
   * verify is a planned verification objective, not a verdict.
   */

  verification def ShowTheSceneAsGivenVerification {
    doc /*
     * Test of REQ-HMI-001. collectData retains the record of each run of
     * SC-HMI-001 to SC-HMI-007:
     * - Each scene with its source time and the wall-clock time when it
     *   reaches the HMI display.
     * - The outages in the IVI VM, and each display frame with its wall-clock
     *   time.
     *
     * processData checks these clauses:
     * - Each of SC-HMI-001 to SC-HMI-007 has at least one run.
     * - Each run of SC-HMI-004 and SC-HMI-006 ends its IVI VM outage before
     *   the run ends.
     * - In each run, every scene arriving outside an IVI VM outage, or a newer
     *   scene, appears on the display. That frame appears less than 0.1 s of
     *   wall-clock time after the scene arrives.
     * - That drawn scene includes its lane points, its path, and each object
     *   with its level.
     * - It shows as many objects as the scene gives, at its given positions
     *   within the phase 8 drawing tolerance.
     * - No display frame shows a lane, path, or object absent from run scenes,
     *   whether from the simulator's scene record or a display estimate.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass. While the tolerance of a
     * drawn position is not set (GAP-HMI-003), evidence that meets every other
     * clause gives inconclusiveMissingEvidence, never pass.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective showTheSceneAsGivenObjective {
      verify reqShowTheSceneAsGiven { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def MarkTheObjectTheSystemActsOnVerification {
    doc /*
     * Test of REQ-HMI-002. collectData retains the record of each run of
     * SC-HMI-001 to SC-HMI-007:
     * - Each scene with the object that the system acts on, its distance, and
     *   the speed of the closest object, as its source gives them.
     * - Each frame on the display with its wall-clock time.
     *
     * processData checks these clauses:
     * - Each of SC-HMI-001 and SC-HMI-002 has at least one run whose scenes
     *   give an object that the system acts on.
     * - In each run of SC-HMI-001 to SC-HMI-007, check each frame showing a
     *   scene. When the scene has an object that the system acts on, the frame
     *   shows it as its own element.
     * - When that scene has no such object, including at the fixed 150 m
     *   distance, the frame shows no such element.
     * - Each frame marks none of the marks that the criterion of REQ-HMI-002
     *   excludes as that object.
     * - When a shown scene has that object, the frame shows its distance as
     *   the scene's distance rounded to the whole metre.
     * - When a shown scene has that object, the frame also shows its speed.
     *   That speed equals the scene's closest-object speed times 3.6, rounded
     *   to the whole km/h, with its sign.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective markTheObjectTheSystemActsOnObjective {
      verify reqMarkTheObjectTheSystemActsOn { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ShowTheVehicleSpeedVerification {
    doc /*
     * Test of REQ-HMI-003. collectData retains the record of each run of
     * SC-HMI-001, SC-HMI-002 and SC-HMI-007:
     * - Each vehicle speed with its source sample time and the wall-clock time
     *   when it reaches the HMI display.
     * - Each frame on the display with its wall-clock time.
     *
     * processData checks these clauses across SC-HMI-001, SC-HMI-002 and
     * SC-HMI-007:
     * - Each scenario has at least one run.
     * - In each run, every shown speed equals a vehicle speed of the run that
     *   has reached the HMI display, rounded to the whole km/h.
     * - Each arriving vehicle speed, or a newer one, appears on the display
     *   less than 0.1 s of wall-clock time after arrival.
     * - No frame shows a speed from another source or a fixed value of the
     *   display's own.
     * - No frame shows a speed before the run's first vehicle speed reaches
     *   the HMI display.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective showTheVehicleSpeedObjective {
      verify reqShowTheVehicleSpeed { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def CollisionWarningWhileRequestedVerification {
    doc /*
     * Test of REQ-HMI-004. collectData retains the record of each run of
     * SC-HMI-001, SC-HMI-002 and SC-HMI-007:
     * - Each warning-request event with its source issue time and the
     *   wall-clock time when it reaches the HMI display.
     * - Each frame on the display and the start and end of each sound, with
     *   their wall-clock times.
     *
     * processData checks these clauses:
     * - Each run of SC-HMI-001 has at least one start of a request reaching
     *   the HMI display.
     * - In each run of SC-HMI-001, SC-HMI-002 and SC-HMI-007, each warning
     *   mode turns on after each request start reaches the HMI display. It
     *   turns on in less than 0.1 s of wall-clock time.
     * - In those runs, each mode stays on until less than 0.1 s of wall-clock
     *   time after the warning request ends its asking. It is on at no other
     *   time.
     * - No recording or overlay stands in place of either mode.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective collisionWarningWhileRequestedObjective {
      verify reqCollisionWarningWhileRequested { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StartEachWarningModeWithinLimitVerification {
    doc /*
     * Test of REQ-HMI-005. collectData retains the record of each run of
     * SC-HMI-001 and SC-HMI-002:
     * - Each warning-request event with its source issue time and the
     *   wall-clock time when it reaches the HMI display.
     * - Each frame on the display and the start of each sound, with their
     *   wall-clock times.
     *
     * processData checks these clauses:
     * - Each run of SC-HMI-001 has at least one start of a request reaching
     *   the HMI display.
     * - In SC-HMI-001 and SC-HMI-002, check each start of a request reaching
     *   the HMI display. The first warning frame and the sound start each come
     *   less than 0.1 s of wall-clock time after it arrives.
     * - No recording or overlay stands in place of either mode.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective startEachWarningModeWithinLimitObjective {
      verify reqStartEachWarningModeWithinLimit { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ShowOutdatedElementsAsOutdatedVerification {
    doc /*
     * Test of REQ-HMI-006. collectData retains the record of each run of
     * SC-HMI-001 to SC-HMI-007:
     * - Each input value with its source time and the wall-clock time when it
     *   reaches the HMI display.
     * - The IVI VM outages, the stop of the Eclipse S-CORE path, and each
     *   display frame with its wall-clock time.
     *
     * processData checks these clauses:
     * - Each of SC-HMI-001 to SC-HMI-007 has at least one run.
     * - Each run of SC-HMI-003 to SC-HMI-006 has its IVI VM outage, and each
     *   run of SC-HMI-007 has the Eclipse S-CORE path stop.
     * - In each run, each element is outdated from run start until a first
     *   current value of its input reaches the HMI display.
     * - Once an element turns outdated, display frames show it as outdated (in
     *   its phase 8 form) in less than 0.1 s of wall-clock time.
     * - Display frames keep showing it as outdated until less than 0.1 s of
     *   wall-clock time after it turns current again. They show it as current
     *   at every other time.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective showOutdatedElementsAsOutdatedObjective {
      verify reqShowOutdatedElementsAsOutdated { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ShowWarningUnavailableWhileRequestOutdatedVerification {
    doc /*
     * Test of REQ-HMI-007. collectData retains the record of each run of
     * SC-HMI-001 to SC-HMI-007:
     * - Each warning-request event with its source issue time and the
     *   wall-clock time when it reaches the HMI display.
     * - The stop of the Eclipse S-CORE path, the end of the run, and each
     *   display frame with its wall-clock time.
     *
     * processData checks these clauses:
     * - Each of SC-HMI-001 to SC-HMI-007 has at least one run.
     * - Each run of SC-HMI-007 has the Eclipse S-CORE path stop at least 0.3 s
     *   of wall-clock time before its end.
     * - In each run, once the warning request turns outdated, the display
     *   shows warning unavailability in less than 0.1 s of wall-clock time.
     * - The display keeps showing the collision warning as unavailable until
     *   less than 0.1 s of wall-clock time after the request turns current
     *   again. It shows that state at no other time.
     * - The warning therefore shows as available again only once a
     *   warning-request event is current.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective showWarningUnavailableWhileRequestOutdatedObjective {
      verify reqShowWarningUnavailableWhileRequestOutdated { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def SpeedAndWarningThroughOutagesVerification {
    doc /*
     * Test of REQ-HMI-008. collectData retains the record of each run of
     * SC-HMI-003 to SC-HMI-006:
     * - Each vehicle speed and warning-request event with its source time and
     *   the wall-clock time when it reaches the HMI display.
     * - The IVI VM outage, each display frame, and the start and end of each
     *   sound, with their wall-clock times.
     *
     * processData checks these clauses:
     * - Each of SC-HMI-003 to SC-HMI-006 has at least one run.
     * - Each run has its IVI VM outage, with at least one start of a request
     *   reaching the HMI display during that outage.
     * - Throughout each run's outage, every display frame and collision
     *   warning mode meets the criteria of REQ-HMI-003, REQ-HMI-004,
     *   REQ-HMI-005 and REQ-HMI-007.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective speedAndWarningThroughOutagesObjective {
      verify reqSpeedAndWarningThroughOutages { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def RendererSplitAndInputPathsVerification {
    doc /*
     * Inspection of REQ-HMI-009. collectData retains the
     * RetainedHmiDisplayRealizationInspection record: the realization that
     * phase 8 records, at the model revision that the record names.
     *
     * processData checks the phase 8 realization inspection for these items,
     * all inside the HMI display boundary:
     * - Vehicle speed, display collision warning, and warning sound in the
     *   high availability renderer in an SDV Media VM.
     * - The scene in an app in the IVI VM.
     * - For each input, the elements carrying it from the SDV Core VM to the
     *   renderer or app.
     * - No other element drawing the vehicle speed or the collision warning.
     *
     * Finding all of these gives passBoundedVerification. Finding a missing
     * element or path, one outside the display boundary, or another element
     * drawing speed or warning gives failObservedBehavior. A record that is
     * missing or partial gives inconclusiveMissingEvidence, never pass. The
     * case reads no run.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective rendererSplitAndInputPathsObjective {
      verify reqRendererSplitAndInputPaths { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : RetainedHmiDisplayRealizationInspection;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRealizationInspection = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def RecordDisplayIdentityVerification {
    doc /*
     * Test of REQ-HMI-010. collectData retains these records:
     * - For each run of SC-HMI-001 to SC-HMI-007, the display identity record
     *   with its wall-clock time and the first display frame's wall-clock
     *   time.
     * - The hash values obtained by another engineer hashing the named files.
     * - Outside the runs, the identity recording service's record after
     *   changing one build, image, sound file, configuration file, or start
     *   setting.
     *
     * processData checks these clauses:
     * - Every run of SC-HMI-001 to SC-HMI-007 records its display identity
     *   before its first frame on the display.
     * - Another engineer hashing the named files obtains the recorded values.
     * - A display with one changed build, image, sound file, configuration
     *   file, or start setting records a different display identity.
     *
     * Every clause met gives passBoundedVerification; a clause not met gives
     * failObservedBehavior. A run that is missing, or whose record is partial,
     * gives inconclusiveMissingEvidence, never pass. The display identity is
     * the one that the term of the requirements names since the identity-term
     * amendment of phase 10.
     */
    subject verifiedBench : HmiDisplayVerificationBench;
    objective recordDisplayIdentityObjective {
      verify reqRecordDisplayIdentity { subject hmiDisplay = verifiedBench.displayRealization; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedHmiDisplayRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedHmiDisplayRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : HmiDisplayEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : HmiDisplayEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapHmiDisplayEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification <'VC-HMI-001'> showTheSceneAsGivenVerification : ShowTheSceneAsGivenVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-001
     * (HmiDisplayScenarioIdentity::warningScenarios), SC-HMI-002
     * (HmiDisplayScenarioIdentity::noReactionScenarios), SC-HMI-003
     * (HmiDisplayScenarioIdentity::sceneAppOut), SC-HMI-004
     * (HmiDisplayScenarioIdentity::androidBoots), SC-HMI-005
     * (HmiDisplayScenarioIdentity::androidHangs), SC-HMI-006
     * (HmiDisplayScenarioIdentity::androidRestarts) and SC-HMI-007
     * (HmiDisplayScenarioIdentity::warningRequestStops). Runs: the runs of
     * these scenarios that the criterion of its requirement names; the next
     * slice plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-002'> markTheObjectTheSystemActsOnVerification : MarkTheObjectTheSystemActsOnVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-001
     * (HmiDisplayScenarioIdentity::warningScenarios), SC-HMI-002
     * (HmiDisplayScenarioIdentity::noReactionScenarios), SC-HMI-003
     * (HmiDisplayScenarioIdentity::sceneAppOut), SC-HMI-004
     * (HmiDisplayScenarioIdentity::androidBoots), SC-HMI-005
     * (HmiDisplayScenarioIdentity::androidHangs), SC-HMI-006
     * (HmiDisplayScenarioIdentity::androidRestarts) and SC-HMI-007
     * (HmiDisplayScenarioIdentity::warningRequestStops). Runs: the runs of
     * these scenarios that the criterion of its requirement names; the next
     * slice plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-003'> showTheVehicleSpeedVerification : ShowTheVehicleSpeedVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-001
     * (HmiDisplayScenarioIdentity::warningScenarios), SC-HMI-002
     * (HmiDisplayScenarioIdentity::noReactionScenarios) and SC-HMI-007
     * (HmiDisplayScenarioIdentity::warningRequestStops). Runs: the runs of
     * these scenarios that the criterion of its requirement names; the next
     * slice plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-004'> collisionWarningWhileRequestedVerification : CollisionWarningWhileRequestedVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-001
     * (HmiDisplayScenarioIdentity::warningScenarios), SC-HMI-002
     * (HmiDisplayScenarioIdentity::noReactionScenarios) and SC-HMI-007
     * (HmiDisplayScenarioIdentity::warningRequestStops). Runs: the runs of
     * these scenarios that the criterion of its requirement names; the next
     * slice plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-005'> startEachWarningModeWithinLimitVerification
    : StartEachWarningModeWithinLimitVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-001
     * (HmiDisplayScenarioIdentity::warningScenarios) and SC-HMI-002
     * (HmiDisplayScenarioIdentity::noReactionScenarios). Runs: the runs of
     * these scenarios that the criterion of its requirement names; the next
     * slice plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-006'> showOutdatedElementsAsOutdatedVerification : ShowOutdatedElementsAsOutdatedVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-001
     * (HmiDisplayScenarioIdentity::warningScenarios), SC-HMI-002
     * (HmiDisplayScenarioIdentity::noReactionScenarios), SC-HMI-003
     * (HmiDisplayScenarioIdentity::sceneAppOut), SC-HMI-004
     * (HmiDisplayScenarioIdentity::androidBoots), SC-HMI-005
     * (HmiDisplayScenarioIdentity::androidHangs), SC-HMI-006
     * (HmiDisplayScenarioIdentity::androidRestarts) and SC-HMI-007
     * (HmiDisplayScenarioIdentity::warningRequestStops). Runs: the runs of
     * these scenarios that the criterion of its requirement names; the next
     * slice plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-007'> showWarningUnavailableWhileRequestOutdatedVerification
    : ShowWarningUnavailableWhileRequestOutdatedVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-001
     * (HmiDisplayScenarioIdentity::warningScenarios), SC-HMI-002
     * (HmiDisplayScenarioIdentity::noReactionScenarios), SC-HMI-003
     * (HmiDisplayScenarioIdentity::sceneAppOut), SC-HMI-004
     * (HmiDisplayScenarioIdentity::androidBoots), SC-HMI-005
     * (HmiDisplayScenarioIdentity::androidHangs), SC-HMI-006
     * (HmiDisplayScenarioIdentity::androidRestarts) and SC-HMI-007
     * (HmiDisplayScenarioIdentity::warningRequestStops). Runs: the runs of
     * these scenarios that the criterion of its requirement names; the next
     * slice plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-008'> speedAndWarningThroughOutagesVerification : SpeedAndWarningThroughOutagesVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-003
     * (HmiDisplayScenarioIdentity::sceneAppOut), SC-HMI-004
     * (HmiDisplayScenarioIdentity::androidBoots), SC-HMI-005
     * (HmiDisplayScenarioIdentity::androidHangs) and SC-HMI-006
     * (HmiDisplayScenarioIdentity::androidRestarts). Runs: the runs of these
     * scenarios that the criterion of its requirement names; the next slice
     * plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-009'> rendererSplitAndInputPathsVerification : RendererSplitAndInputPathsVerification {
    doc /*
     * Not started. Scenarios: none; the case reads the realization that phase 8
     * records, at the model revision that its record names, and no run.
     */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  verification <'VC-HMI-010'> recordDisplayIdentityVerification : RecordDisplayIdentityVerification {
    doc /*
     * Not started. Scenarios: SC-HMI-001
     * (HmiDisplayScenarioIdentity::warningScenarios), SC-HMI-002
     * (HmiDisplayScenarioIdentity::noReactionScenarios), SC-HMI-003
     * (HmiDisplayScenarioIdentity::sceneAppOut), SC-HMI-004
     * (HmiDisplayScenarioIdentity::androidBoots), SC-HMI-005
     * (HmiDisplayScenarioIdentity::androidHangs), SC-HMI-006
     * (HmiDisplayScenarioIdentity::androidRestarts) and SC-HMI-007
     * (HmiDisplayScenarioIdentity::warningRequestStops). Runs: the runs of
     * these scenarios that the criterion of its requirement names; the next
     * slice plans them. Test environment: open (GAP-HMI-005).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> hmiDisplayVerificationBench;
  }

  part hmiDisplayVerificationSystem {
    doc /*
     * The verification system performs the cases: the System 2 performer,
     * the verification package's hmiDisplayVerificationEnvironment, whose
     * readiness GAP-HMI-005
     * leaves open.
     */
    perform showTheSceneAsGivenVerification;
    perform markTheObjectTheSystemActsOnVerification;
    perform showTheVehicleSpeedVerification;
    perform collisionWarningWhileRequestedVerification;
    perform startEachWarningModeWithinLimitVerification;
    perform showOutdatedElementsAsOutdatedVerification;
    perform showWarningUnavailableWhileRequestOutdatedVerification;
    perform speedAndWarningThroughOutagesVerification;
    perform rendererSplitAndInputPathsVerification;
    perform recordDisplayIdentityVerification;
  }

  dependency hmiVerificationSystemIsTheVerificationEnvironment
    from hmiDisplayVerificationSystem to hmiDisplayVerificationEnvironment;
  dependency hmiEnvironmentGapOnVerificationSystem
    from gapHmiVerificationEnvironmentOpen to hmiDisplayVerificationSystem;
  dependency hmiEnvironmentGapContinuesRendererIntegration
    from gapHmiVerificationEnvironmentOpen to gapHmiRendererIntegration;
  dependency hmiEnvironmentGapContinuesRendererAssumption
    from gapHmiVerificationEnvironmentOpen to asmHmiRendererWithoutGraphicsCard;
  dependency hmiEnvironmentGapContinuesBenchSpeedFeed
    from gapHmiVerificationEnvironmentOpen to gapHmiBenchSpeedFeed;

  item def HmiDisplayClaim :> AssuranceClaim;

  item def HmiDisplayArgument :> AssuranceArgument;

  item def HmiDisplayCounterClaim :> AssuranceCounterClaim;

  item hmiDisplayInputsClaim : HmiDisplayClaim {
    doc /*
     * Answers hmiDisplayInputsConcern. For HMI-CONFIG-001 in the simulated
     * configuration, this covers the SC-HMI-001 to SC-HMI-007 runs named by
     * REQ-HMI-001. Outside an IVI VM outage, the HMI display shows each
     * arriving scene (or a newer one) as its source gives it. That scene
     * includes its lane points, its path, and each object with its level. The
     * display shows no lane, path, or object that no scene of the run gives. A
     * claim to be proven: no case has started.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
    comment /*
       * The claim requires the retained records of the runs that its argument
       * cites, bound to HMI-CONFIG-001 and its receipt; it excludes the
       * simulator's own record of the scene and an estimate of the display's
       * own as a source of the scene, and how well the candidate perceives.
       */
  }

  item hmiContentVarianceClaim : HmiDisplayClaim {
    doc /*
     * Answers hmiContentVarianceConcern. For HMI-CONFIG-001, in the runs named
     * by REQ-HMI-001, the HMI display shows the scene from that
     * configuration's one scene source, as given. It shows no scene of another
     * driving application. While the candidate gives no scene, that source is
     * the context stand-in of phase 8 (gapHmiSceneOutput). A claim to be
     * proven: no case has started.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
    comment /*
       * The claim requires the retained records of the runs that its argument
       * cites, bound to HMI-CONFIG-001 and its receipt; it excludes scenes
       * from other driving applications and does not decide which content is
       * common. That question belongs to product-line classification under
       * the change control of ADR 0014.
       */
  }

  item hmiWarningSequenceClaim : HmiDisplayClaim {
    doc /*
     * Answers hmiWarningSequenceConcern. This holds for HMI-CONFIG-001 in the
     * simulated configuration, in the runs named by the criteria of
     * REQ-HMI-004 and REQ-HMI-005. Each collision warning mode turns on less
     * than 0.1 s of wall-clock time after each start of a request reaches the
     * HMI display. It stays on until less than 0.1 s of wall-clock time after
     * asking ends, and at no other time. The first warning frame and the sound
     * start each come less than 0.1 s of wall-clock time after each request
     * start arrives. A claim to be proven: no case has started.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
    comment /*
       * The claim requires the retained records of the runs that its argument
       * cites, bound to HMI-CONFIG-001 and its receipt; it excludes the time
       * that the driver-assistance increment takes to its warning request, and
       * whether a driver perceives the warning.
       */
  }

  item hmiContentCurrencyClaim : HmiDisplayClaim {
    doc /*
     * Answers hmiContentCurrencyConcern. This holds for HMI-CONFIG-001 in the
     * simulated configuration, in the SC-HMI-001 to SC-HMI-007 runs named by
     * REQ-HMI-006 and REQ-HMI-007. While an element is outdated, the HMI
     * display shows it as outdated in its phase 8 form; otherwise it shows it
     * as current. While the warning request is outdated, the display shows the
     * collision warning as unavailable, and at no other time. Each change
     * appears within 0.1 s of wall-clock time. A claim to be proven: no case
     * has started.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
    comment /*
       * The claim requires the retained records of the runs that its argument
       * cites, bound to HMI-CONFIG-001 and its receipt; it excludes the visual
       * design of an outdated element (HmiDisplaySystem).
       */
  }

  item hmiAndroidOutageClaim : HmiDisplayClaim {
    doc /*
     * Answers hmiAndroidOutageConcern. This holds for HMI-CONFIG-001 in the
     * simulated configuration, throughout the IVI VM outage of each SC-HMI-003
     * to SC-HMI-006 run named by REQ-HMI-008. During each outage, every
     * display frame and collision warning mode meets the criteria of
     * REQ-HMI-003, REQ-HMI-004, REQ-HMI-005 and REQ-HMI-007. A claim to be
     * proven: no case has started.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
    comment /*
       * The claim requires the retained records of the runs that its argument
       * cites, bound to HMI-CONFIG-001 and its receipt; it excludes any safety
       * argument.
       */
  }

  item hmiRendererAllocationClaim : HmiDisplayClaim {
    doc /*
     * Answers hmiRendererAllocationConcern. This holds for the phase 8
     * realization at the model revision named by the inspection record, as
     * REQ-HMI-009 asks. The high availability renderer in an SDV Media VM
     * draws vehicle speed, the display collision warning, and its sound. An
     * app in the IVI VM draws the scene. No other element draws the vehicle
     * speed or the collision warning. A claim to be proven: no case has
     * started.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
    comment /*
       * The claim requires the record of the inspection that its argument
       * cites, bound to HMI-CONFIG-001 and its receipt; it excludes a run, and
       * any safety approval of an element that the renderer draws.
       */
  }

  item hmiRendererPathClaim : HmiDisplayClaim {
    doc /*
     * Answers hmiRendererPathConcern. This holds for the phase 8 realization
     * at the model revision named by the inspection record, as REQ-HMI-009
     * asks. For each HMI display input, it places the elements carrying that
     * input from the SDV Core VM to the renderer or app. All those elements
     * stay inside the boundary of the HMI display. A claim to be proven: no
     * case has started.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
    comment /*
       * The claim requires the record of the inspection that its argument
       * cites, bound to HMI-CONFIG-001 and its receipt; it excludes an
       * observation of the renderer's path on the bench
       * (gapHmiRendererIntegration).
       */
  }

  item hmiDisplayVerdictClaim : HmiDisplayClaim {
    doc /*
     * Answers hmiDisplayVerdictConcern. For HMI-CONFIG-001 in the simulated
     * configuration, the HMI display meets REQ-HMI-001 to REQ-HMI-008 and
     * REQ-HMI-010 in their named SC-HMI-001 to SC-HMI-007 runs. The phase 8
     * realization meets the success criteria of REQ-HMI-009. The aim is a
     * pass or a fail for each applicable requirement and scenario. An
     * inconclusive or error verdict leaves the argument open. Run verdicts
     * bind the candidate revision, display identity and HMI-CONFIG-001 with
     * its receipt. Presentation checks compare what the display shows with
     * what its sources give and when. VC-HMI-010 checks the identity record
     * before the first frame, independent hashes of the named files and a
     * different identity after one part changes. While the candidate gives no
     * scene, the scene source is the phase 8 context stand-in
     * (gapHmiSceneOutput). A fail stays a recorded result.
     * A claim to be proven: no case has started.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
    comment /*
       * The claim requires the retained records of the runs and the record of
       * the inspection that its argument cites, bound to HMI-CONFIG-001 and its
       * receipt; it excludes a recording of a display that looks right, the
       * vehicle and the road that the simulation stands in for, and the results
       * of the bench of the driver-assistance increment.
       */
  }

  item hmiDisplayInputsArgument : HmiDisplayArgument {
    doc /*
     * Argues the success criteria of the requirement that VC-HMI-001 verifies,
     * from the retained record of its runs. The argument holds once every
     * cited case has a pass verdict and fails with any fail. An inconclusive
     * or error verdict leaves it open.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiContentVarianceArgument : HmiDisplayArgument {
    doc /*
     * Argues the success criteria of the requirement that VC-HMI-001 verifies,
     * from the retained record of its runs. The argument holds once every
     * cited case has a pass verdict and fails with any fail. An inconclusive
     * or error verdict leaves it open.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiWarningSequenceArgument : HmiDisplayArgument {
    doc /*
     * Argues the success criteria of the requirements that VC-HMI-004 and
     * VC-HMI-005 verify, each from the retained records of its runs. The
     * argument holds once every cited case has a pass verdict and fails with
     * any fail. An inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiContentCurrencyArgument : HmiDisplayArgument {
    doc /*
     * Argues the success criteria of the requirements that VC-HMI-006 and
     * VC-HMI-007 verify, each from the retained records of its runs. The
     * argument holds once every cited case has a pass verdict and fails with
     * any fail. An inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiAndroidOutageArgument : HmiDisplayArgument {
    doc /*
     * Argues the success criteria of the requirement that VC-HMI-008 verifies,
     * from the retained record of its runs. The argument holds once every
     * cited case has a pass verdict and fails with any fail. An inconclusive
     * or error verdict leaves it open.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiRendererAllocationArgument : HmiDisplayArgument {
    doc /*
     * Argues the success criteria of the requirement that VC-HMI-009 verifies,
     * from the retained record of its inspection. The argument holds once
     * every cited case has a pass verdict and fails with any fail. An
     * inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiRendererPathArgument : HmiDisplayArgument {
    doc /*
     * Argues the success criteria of the requirement that VC-HMI-009 verifies,
     * from the retained record of its inspection. The argument holds once
     * every cited case has a pass verdict and fails with any fail. An
     * inconclusive or error verdict leaves it open.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiDisplayVerdictArgument : HmiDisplayArgument {
    doc /*
     * Argues the success criteria of the requirements that VC-HMI-001 to
     * VC-HMI-010 verify, each from the retained records of its runs or
     * inspection. The argument holds once every cited case has a pass verdict
     * and fails with any fail. An inconclusive or error verdict leaves it
     * open.
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimRecordingIsNoVerdict : HmiDisplayCounterClaim {
    doc /*
     * A recording of a display that looks right is no verdict. For run-based
     * checks of display behavior, compare the picture, the sound and their
     * timing with the applicable inputs in the retained run records.
     * The records do not replace the inspection in VC-HMI-009 or the check
     * with a changed display part in VC-HMI-010 (hmiDisplayVerdictConcern).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimSimulatedConfigurationOnly : HmiDisplayCounterClaim {
    doc /*
     * The simulated road, vehicle and targets, and the simulator's vehicle
     * speed stand in for the road, the vehicle and its speed signal. A verdict
     * holds for that simulated configuration only (asmHmiSimulationStandsIn).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimDrivingBenchResultsNoEvidence : HmiDisplayCounterClaim {
    doc /*
     * The bench of the driver-assistance increment, its candidate build and
     * its path into the AAOS SDV are reuse candidates. Their results for that
     * increment are no evidence for this one. Each case reads only the records
     * of its own runs (asmHmiDrivingBenchReuse).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimSceneFromAStandIn : HmiDisplayCounterClaim {
    doc /*
     * The candidate gives no scene at its boundary, so cases read the scene
     * published by a context stand-in (phase8SceneOutputHeld). A verdict of
     * REQ-HMI-001 or REQ-HMI-002 holds for that stand-in's scenes, not for an
     * output of the candidate (gapHmiSceneOutput).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimPerceptionNotJudged : HmiDisplayCounterClaim {
    doc /*
     * The display shows what the candidate gives, right or wrong. No case
     * judges how well the candidate perceives. A pass says nothing of how far
     * its positions and its distances are from the simulator's
     * (hmiDisplayInputsConcern).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimNoComplianceOrApproval : HmiDisplayCounterClaim {
    doc /*
     * No on-road, production-readiness, safety-approval, compliance,
     * type-approval or certification claim, for the display or for the
     * renderer's monitor (hmiDisplayVerdictConcern).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimNoMemberProduct : HmiDisplayCounterClaim {
    doc /*
     * HMI-CONFIG-001 is no member product. A case with a pass verdict makes no
     * member product and changes no scope decision. What the display shows in
     * each member stays open (gapHmiDisplayInProductLine).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimNoUpstreamEndorsement : HmiDisplayCounterClaim {
    doc /*
     * No upstream contact, endorsement or rights clearance is asserted. The
     * changes to the projects of the renderer and of the candidate stay gaps.
     * A result about a project is shown to its maintainers before it is
     * published (gapHmiUpstreamContact).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimDrawingToleranceUnset : HmiDisplayCounterClaim {
    doc /*
     * The tolerance of a drawn position is not set, so VC-HMI-001 gives no pass
     * while the gap is open, whatever its frames show (GAP-HMI-003).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  item hmiCounterClaimEnvironmentOpenNoVerdict : HmiDisplayCounterClaim {
    doc /*
     * No case has started and no evidence record exists. The test environment
     * is open. Every claim of this slice is a claim to be proven
     * (GAP-HMI-005).
     */
    ref part :>> claimSubject : HmiDisplayVerificationBench;
  }

  dependency claimSupportedByHmiDisplayInputsArgument
    from hmiDisplayInputsArgument to hmiDisplayInputsClaim;
  dependency claimSupportedByHmiContentVarianceArgument
    from hmiContentVarianceArgument to hmiContentVarianceClaim;
  dependency claimSupportedByHmiWarningSequenceArgument
    from hmiWarningSequenceArgument to hmiWarningSequenceClaim;
  dependency claimSupportedByHmiContentCurrencyArgument
    from hmiContentCurrencyArgument to hmiContentCurrencyClaim;
  dependency claimSupportedByHmiAndroidOutageArgument
    from hmiAndroidOutageArgument to hmiAndroidOutageClaim;
  dependency claimSupportedByHmiRendererAllocationArgument
    from hmiRendererAllocationArgument to hmiRendererAllocationClaim;
  dependency claimSupportedByHmiRendererPathArgument
    from hmiRendererPathArgument to hmiRendererPathClaim;
  dependency claimSupportedByHmiDisplayVerdictArgument
    from hmiDisplayVerdictArgument to hmiDisplayVerdictClaim;
  dependency hmiDisplayInputsArgumentCitesCases
    from hmiDisplayInputsArgument
    to showTheSceneAsGivenVerification;
  dependency hmiContentVarianceArgumentCitesCases
    from hmiContentVarianceArgument
    to showTheSceneAsGivenVerification;
  dependency hmiWarningSequenceArgumentCitesCases
    from hmiWarningSequenceArgument
    to collisionWarningWhileRequestedVerification,
      startEachWarningModeWithinLimitVerification;
  dependency hmiContentCurrencyArgumentCitesCases
    from hmiContentCurrencyArgument
    to showOutdatedElementsAsOutdatedVerification,
      showWarningUnavailableWhileRequestOutdatedVerification;
  dependency hmiAndroidOutageArgumentCitesCases
    from hmiAndroidOutageArgument
    to speedAndWarningThroughOutagesVerification;
  dependency hmiRendererAllocationArgumentCitesCases
    from hmiRendererAllocationArgument
    to rendererSplitAndInputPathsVerification;
  dependency hmiRendererPathArgumentCitesCases
    from hmiRendererPathArgument
    to rendererSplitAndInputPathsVerification;
  dependency hmiDisplayVerdictArgumentCitesCases
    from hmiDisplayVerdictArgument
    to showTheSceneAsGivenVerification,
      markTheObjectTheSystemActsOnVerification,
      showTheVehicleSpeedVerification,
      collisionWarningWhileRequestedVerification,
      startEachWarningModeWithinLimitVerification,
      showOutdatedElementsAsOutdatedVerification,
      showWarningUnavailableWhileRequestOutdatedVerification,
      speedAndWarningThroughOutagesVerification,
      rendererSplitAndInputPathsVerification,
      recordDisplayIdentityVerification;
  dependency hmiCounterClaimRecordingIsNoVerdictBoundTo
    from hmiCounterClaimRecordingIsNoVerdict to hmiDisplayVerdictConcern;
  dependency hmiCounterClaimSimulatedConfigurationOnlyBoundTo
    from hmiCounterClaimSimulatedConfigurationOnly to asmHmiSimulationStandsIn;
  dependency hmiCounterClaimDrivingBenchResultsNoEvidenceBoundTo
    from hmiCounterClaimDrivingBenchResultsNoEvidence to asmHmiDrivingBenchReuse;
  dependency hmiCounterClaimSceneFromAStandInBoundTo
    from hmiCounterClaimSceneFromAStandIn to gapHmiSceneOutput;
  dependency hmiCounterClaimPerceptionNotJudgedBoundTo
    from hmiCounterClaimPerceptionNotJudged to hmiDisplayInputsConcern;
  dependency hmiCounterClaimNoComplianceOrApprovalBoundTo
    from hmiCounterClaimNoComplianceOrApproval to hmiDisplayVerdictConcern;
  dependency hmiCounterClaimNoMemberProductBoundTo
    from hmiCounterClaimNoMemberProduct to gapHmiDisplayInProductLine;
  dependency hmiCounterClaimNoUpstreamEndorsementBoundTo
    from hmiCounterClaimNoUpstreamEndorsement to gapHmiUpstreamContact;
  dependency hmiCounterClaimDrawingToleranceUnsetBoundTo
    from hmiCounterClaimDrawingToleranceUnset to gapHmiDrawingToleranceUnset;
  dependency hmiCounterClaimEnvironmentOpenNoVerdictBoundTo
    from hmiCounterClaimEnvironmentOpenNoVerdict to gapHmiVerificationEnvironmentOpen;

  view hmiDisplayAssuranceView {
    viewpoint selectedAssuranceViewpoint : ArgumentationAssuranceViewpoint {
      frame hmiDisplayVerdictConcern;
    }
    doc /*
     * The display assurance structure before any run:
     * - The eight claims, their supporting arguments, and the ten cited cases.
     * - The run evidence record, the inspection record, the bench, and the
     *   environment gap.
     * - The ten counter-claims with the records keeping them open exposed
     *   beside them.
     *
     * It frames the phase 1 concern hmiDisplayVerdictConcern, so that it is
     * answered in its domain.
     */
    expose hmiDisplayInputsClaim;
    expose hmiContentVarianceClaim;
    expose hmiWarningSequenceClaim;
    expose hmiContentCurrencyClaim;
    expose hmiAndroidOutageClaim;
    expose hmiRendererAllocationClaim;
    expose hmiRendererPathClaim;
    expose hmiDisplayVerdictClaim;
    expose hmiDisplayInputsArgument;
    expose hmiContentVarianceArgument;
    expose hmiWarningSequenceArgument;
    expose hmiContentCurrencyArgument;
    expose hmiAndroidOutageArgument;
    expose hmiRendererAllocationArgument;
    expose hmiRendererPathArgument;
    expose hmiDisplayVerdictArgument;
    expose hmiCounterClaimRecordingIsNoVerdict;
    expose hmiCounterClaimSimulatedConfigurationOnly;
    expose hmiCounterClaimDrivingBenchResultsNoEvidence;
    expose hmiCounterClaimSceneFromAStandIn;
    expose hmiCounterClaimPerceptionNotJudged;
    expose hmiCounterClaimNoComplianceOrApproval;
    expose hmiCounterClaimNoMemberProduct;
    expose hmiCounterClaimNoUpstreamEndorsement;
    expose hmiCounterClaimDrawingToleranceUnset;
    expose hmiCounterClaimEnvironmentOpenNoVerdict;
    expose showTheSceneAsGivenVerification;
    expose markTheObjectTheSystemActsOnVerification;
    expose showTheVehicleSpeedVerification;
    expose collisionWarningWhileRequestedVerification;
    expose startEachWarningModeWithinLimitVerification;
    expose showOutdatedElementsAsOutdatedVerification;
    expose showWarningUnavailableWhileRequestOutdatedVerification;
    expose speedAndWarningThroughOutagesVerification;
    expose rendererSplitAndInputPathsVerification;
    expose recordDisplayIdentityVerification;
    expose RetainedHmiDisplayRunEvidence;
    expose RetainedHmiDisplayRealizationInspection;
    expose HmiDisplayVerificationBench;
    expose gapHmiVerificationEnvironmentOpen;
    expose hmiDisplayVerdictConcern;
    expose hmiDisplayVerificationEnvironment;
    expose asmHmiRendererWithoutGraphicsCard;
    expose asmHmiSimulationStandsIn;
    expose asmHmiDrivingBenchReuse;
    expose gapHmiSceneOutput;
    expose gapHmiSceneContent;
    expose hmiDisplayInputsConcern;
    expose gapHmiRendererCollisionWarning;
    expose gapHmiRendererIntegration;
    expose gapHmiWarningPresentation;
    expose gapHmiWarningAvailability;
    expose gapHmiMemberGuestLayout;
    expose gapHmiStandaloneLinuxDisplay;
    expose gapHmiAAOSIntegratedGuestDisplay;
    expose gapHmiDisplayInProductLine;
    expose gapHmiUpstreamContact;
    expose gapHmiDrawingToleranceUnset;
    expose claimSupportedByHmiDisplayInputsArgument;
    expose claimSupportedByHmiContentVarianceArgument;
    expose claimSupportedByHmiWarningSequenceArgument;
    expose claimSupportedByHmiContentCurrencyArgument;
    expose claimSupportedByHmiAndroidOutageArgument;
    expose claimSupportedByHmiRendererAllocationArgument;
    expose claimSupportedByHmiRendererPathArgument;
    expose claimSupportedByHmiDisplayVerdictArgument;
    expose hmiDisplayInputsArgumentCitesCases;
    expose hmiContentVarianceArgumentCitesCases;
    expose hmiWarningSequenceArgumentCitesCases;
    expose hmiContentCurrencyArgumentCitesCases;
    expose hmiAndroidOutageArgumentCitesCases;
    expose hmiRendererAllocationArgumentCitesCases;
    expose hmiRendererPathArgumentCitesCases;
    expose hmiDisplayVerdictArgumentCitesCases;
    expose hmiCounterClaimRecordingIsNoVerdictBoundTo;
    expose hmiCounterClaimSimulatedConfigurationOnlyBoundTo;
    expose hmiCounterClaimDrivingBenchResultsNoEvidenceBoundTo;
    expose hmiCounterClaimSceneFromAStandInBoundTo;
    expose hmiCounterClaimPerceptionNotJudgedBoundTo;
    expose hmiCounterClaimNoComplianceOrApprovalBoundTo;
    expose hmiCounterClaimNoMemberProductBoundTo;
    expose hmiCounterClaimNoUpstreamEndorsementBoundTo;
    expose hmiCounterClaimDrawingToleranceUnsetBoundTo;
    expose hmiCounterClaimEnvironmentOpenNoVerdictBoundTo;
    attribute maxCompartmentEntries = 0;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}

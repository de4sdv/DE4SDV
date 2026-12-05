/*
 * DE4SDV E/E vehicle-network timing verification and evidence model slice.
 *
 * INC-EE-002, phase 10, first slice (slice 10a): the thirteen planned
 * verification cases and assurance structure. Each case verifies one
 * requirement of DE4SDV_EENetworkTimingNeedsRequirements. Each checks the
 * success criteria stated in phase 5 and adds no criterion of its own. Each
 * binds its requirement subject to the timed vehicle network realization
 * inside configured product EE-CONFIG-002 (phase 9). Thirteen cases cover the
 * thirteen requirements one-to-one, VC-EE-011 to VC-EE-023:
 *
 * - VC-EE-011 (inspect): inspects the phase 8 E/E and software realizations
 *   and each run's timed network configuration for REQ-EE-011.
 * - VC-EE-012 to VC-EE-019 and VC-EE-021 to VC-EE-023 (test): eleven test
 *   cases reading retained run records across SC-EE-008 to SC-EE-012. They
 *   cover both routes (through the actuation zone controller and over the
 *   direct CAN FD link).
 * - VC-EE-020 (analyze): analyzes both the phase 8 realizations and the
 *   retained records of SC-EE-010 to SC-EE-012 on both routes for REQ-EE-020.
 *
 * No case has started. No retained evidence instance exists, and every
 * requirement keeps verification status VVStatus::NotStarted. Each case doc
 * names the exact scenarios, routes and conditions it reads. The System 2
 * test environment is the framing's eeNetworkTimingVerificationEnvironment.
 * The host readiness probe of 2026-12-05 confirmed kernel feasibility on
 * the Linux testbed and gives no verification verdict. System 2 bench
 * realization, runnable software, concrete configurations and campaign
 * execution stay open in gapEETimingVerificationEnvironmentOpen.
 * Validation of the four stakeholder needs stays planned in phase 4
 * (SC-EE-013 to SC-EE-016); this slice adds no validation case.
 *
 * A run is unjudged when it holds fewer than 200 driving commands or when the
 * Eclipse S-CORE boundary exceeds 50 ms after issue time. A run is also
 * unjudged when simulation time departs from 1:1 wall-clock time, central
 * clock anchoring breaks or the background load profile diverges. Unpaired
 * SC-EE-008 and SC-EE-010 runs differing in commit, source diff or
 * non-shaping digests leave the run set unjudged. Missing, partial or
 * unjudged records give inconclusiveMissingEvidence, never pass. A fail stays
 * a recorded result and never relaxes a scenario or criterion.
 *
 * The outcome vocabulary and total verdict map belong to this increment. Six
 * outcome literals map onto native VerdictKind (pass, fail, inconclusive,
 * error). Two retained evidence schemas define run records and realization
 * inspection records, both binding EE-CONFIG-002 and its receipt SHA-256.
 * Five claims and five arguments cover the increment's engineering and
 * verdict concerns, paired with nine counter-claims bound to framing
 * non-claims and open gaps. Every claim before execution is a claim to prove,
 * not a result. This slice makes no result, evidence, hardware timing,
 * safety, freedom-from-interference, compliance, certification or
 * member-product admission claim.
 */
package DE4SDV_EENetworkTimingVerificationEvidence {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_AssuranceVocabulary::*;
  private import DE4SDV_EENetworkTimingNeedsRequirements::*;
  private import DE4SDV_EENetworkTimingFraming::asmEETimingControlledLoadComparison;
  private import DE4SDV_EENetworkTimingFraming::asmEETimingSoftwareTestbedBounds;
  private import DE4SDV_EENetworkTimingFraming::eeNetworkTimingQuestion;
  private import DE4SDV_EENetworkTimingFraming::eeNetworkTimingVerificationEnvironment;
  private import DE4SDV_EENetworkTimingFraming::eeTimingClosedLoopOutOfScope;
  private import DE4SDV_EENetworkTimingFraming::eeTimingHardwareCalibrationOutOfScope;
  private import DE4SDV_EENetworkTimingFraming::eeTimingSafetyFFIOutOfScope;
  private import DE4SDV_EENetworkTimingFraming::eeTimingSensorFeedbackOutOfScope;
  private import DE4SDV_EENetworkTimingFraming::eeTimingVerdictConcern;
  private import DE4SDV_EENetworkTimingFraming::gapEETimingHostJitterAndPreemptRt;
  private import DE4SDV_EENetworkTimingFraming::gapEETimingReferenceAdmissionOpen;
  private import DE4SDV_EENetworkTimingFraming::gapEETimingTestbedOrchestrationOpen;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::gapEETimedConfigurationNamedByRole;
  private import DE4SDV_EENetworkTimingPhysicalSoftwareRealization::gapEETimedSwImplementationOpen;
  private import DE4SDV_EENetworkTimingPhysicalSoftwareRealization::gapEETimedSwRuntimeNotSelected;
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  enum def EETimedVehicleNetworkScenarioIdentity {
    doc /*
     * Operational scenario of a run by its phase 2 identity.
     * zoneRouteShapedLoad is SC-EE-008: driving command on the zone route
     * under shaped competing background load. directRouteBackboneLoad is
     * SC-EE-009: driving command on the direct CAN FD link under concurrent
     * Ethernet backbone load. zoneRouteUnshapedControl is SC-EE-010: paired
     * unshaped control on the zone route under identical load.
     * clockSyncAndOffsetUnderLoad is SC-EE-011: synchronized drift and
     * beyond-tolerance clock-offset injection on either route.
     * faultOrUntimelyUnderLoad is SC-EE-012: single-link fault or link loss
     * under competing load on either route.
     */
    zoneRouteShapedLoad;
    directRouteBackboneLoad;
    zoneRouteUnshapedControl;
    clockSyncAndOffsetUnderLoad;
    faultOrUntimelyUnderLoad;
  }

  enum def EETimedVehicleNetworkRouteIdentity {
    doc /*
     * Active route of a run inside the four-node zonal topology.
     * zoneControllerRoute runs through the central computer network side,
     * Ethernet backbone, actuation zone controller and actuation zone CAN FD
     * bus to the actuation ECU. directLinkRoute runs from the central
     * computer network side over the direct CAN FD link to the actuation ECU.
     */
    zoneControllerRoute;
    directLinkRoute;
  }

  enum def EETimedTrafficShapingMode {
    doc /*
     * Ethernet backbone traffic-shaping mode of a run. shapedStrictPriority
     * activates IEEE 802.1Q VLAN PCP strict-priority shaping on the backbone
     * and node egress interfaces. unshapedBaseline disables shaping on the
     * Ethernet backbone for the paired SC-EE-010 control run.
     */
    shapedStrictPriority;
    unshapedBaseline;
  }

  enum def EETimedClockTestCondition {
    doc /*
     * Clock test condition of a run across the four compute nodes.
     * synchronizedBoundedDrift runs IEEE 802.1AS and CanTSyn synchronization
     * with no injected offset. offsetInjectedPlus150Ms and
     * offsetInjectedMinus150Ms hold a +150 ms or -150 ms offset on the
     * actuation ECU clock for the remainder of the run in SC-EE-011.
     */
    synchronizedBoundedDrift;
    offsetInjectedPlus150Ms;
    offsetInjectedMinus150Ms;
  }

  enum def EETimedVehicleNetworkEvidenceOutcome {
    doc /*
     * Outcome of evaluating retained evidence against an INC-EE-002
     * requirement's success criteria. Evidence meeting every clause gives
     * passBoundedVerification, and evidence violating any clause gives
     * failObservedBehavior. Missing, partial or unjudged run evidence gives
     * inconclusiveMissingEvidence. A run the testbed cannot execute gives
     * blockedTargetRuntime, and malformed or unreadable evidence gives
     * errorEvidence. passBoundedValidation is reserved for validation, which
     * no case here performs.
     */
    passBoundedVerification;
    passBoundedValidation;
    failObservedBehavior;
    inconclusiveMissingEvidence;
    blockedTargetRuntime;
    errorEvidence;
  }

  calc def MapEETimedVehicleNetworkEvidenceOutcomeToVerdict {
    in outcome : EETimedVehicleNetworkEvidenceOutcome;
    return verdict : VerdictKind =
      if outcome == EETimedVehicleNetworkEvidenceOutcome::passBoundedVerification? VerdictKind::pass
      else if outcome == EETimedVehicleNetworkEvidenceOutcome::passBoundedValidation? VerdictKind::pass
      else if outcome == EETimedVehicleNetworkEvidenceOutcome::failObservedBehavior? VerdictKind::fail
      else if outcome == EETimedVehicleNetworkEvidenceOutcome::errorEvidence? VerdictKind::error
      else VerdictKind::inconclusive;
  }

  item def RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * Retained evidence record schema for one run of the timed vehicle
     * network testbed. Every test or analysis case inspecting a run reads
     * this record. It binds EE-CONFIG-002 as configurationIdentity, records
     * receiptSha256 matching EE-CONFIG-002 and records modelRevision (the
     * evaluated DE4SDV Git commit).
     *
     * runIdentity identifies the run, while route, scenario, shapingMode and
     * clockCondition classify its execution mode. pairedControlRunIdentity
     * pairs SC-EE-008 with its SC-EE-010 control run (or names none).
     * competingLoadProfile names the bulk-burst and steady background load
     * flows, and faultSpecification names either none or the injected link
     * fault. timedNetworkIdentityRecord binds the startup identity record,
     * hashed phase 8 configuration files and runtime settings (REQ-EE-023).
     * independentEngineerIdentity names the independent commit checkout and
     * digest reproduction. recordedCommandStreamIdentity binds the driving
     * command stream revision. clockAndTimestampSpan records the 1:1
     * simulation-time span, monotonic wall-clock span, kernel timestamps,
     * central-node anchor and judged-run checks. retainedObservations records
     * boundary take, transit hops, actuation arrival, carriage delays,
     * background byte ratios, node clock offsets and stop-response onset.
     * claimBoundary states scope and exclusions. No retained instance exists
     * in slice 10a.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute runIdentity : ScalarValues::String;
    attribute route : EETimedVehicleNetworkRouteIdentity;
    attribute scenario : EETimedVehicleNetworkScenarioIdentity;
    attribute shapingMode : EETimedTrafficShapingMode;
    attribute clockCondition : EETimedClockTestCondition;
    attribute pairedControlRunIdentity : ScalarValues::String;
    attribute competingLoadProfile : ScalarValues::String;
    attribute faultSpecification : ScalarValues::String;
    attribute timedNetworkIdentityRecord : ScalarValues::String;
    attribute independentEngineerIdentity : ScalarValues::String;
    attribute recordedCommandStreamIdentity : ScalarValues::String;
    attribute clockAndTimestampSpan : ScalarValues::String;
    attribute retainedObservations : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  item def RetainedEETimedVehicleNetworkRealizationInspection {
    doc /*
     * Retained evidence record schema for model, realization and
     * configuration inspection or analysis. VC-EE-011 uses it for REQ-EE-011
     * topology, shaping and clock-sync inspection across phase 8 realizations
     * and run-set configurations. VC-EE-020 uses it for REQ-EE-020 analysis
     * of phase 8 realizations and transit code beside SC-EE-010 to SC-EE-012
     * records. It binds EE-CONFIG-002, receiptSha256, modelRevision,
     * inspectedRealization, inspectorIdentity and claimBoundary. Missing or
     * partial records give inconclusive, never pass. No retained instance
     * exists in slice 10a.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute inspectedRealization : ScalarValues::String;
    attribute inspectorIdentity : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  part def EETimedVehicleNetworkVerificationBench {
    doc /*
     * Verification bench context for INC-EE-002. System 1 is the configured
     * product EE-CONFIG-002, referenced rather than owned.
     * eeTimedVerifiedNetwork binds the subject of REQ-EE-011 to REQ-EE-023 to
     * the configured product's software realization. That realization
     * specializes EETimedVehicleNetworkSystem and pairs with the phase 8 E/E
     * topology inside EE-CONFIG-002. The System 2 test environment is
     * eeNetworkTimingVerificationEnvironment, whose probing and selection
     * remain open in gapEETimingVerificationEnvironmentOpen. The bench makes
     * no product-line selection.
     */
    ref part eeTimedSystem1ConfiguredProduct :> DE4SDV_EENetworkTimingVariabilityConfiguration::configuredProduct;
    ref part eeTimedVerifiedNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem
      = eeTimedSystem1ConfiguredProduct.eeTimedSoftwareRealization;
  }

  part eeTimedVehicleNetworkVerificationBench : EETimedVehicleNetworkVerificationBench;

  item gapEETimingVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * Open: the System 2 software testbed for INC-EE-002 is neither realized
     * nor executed. It continues framing gaps
     * gapEETimingTestbedOrchestrationOpen and
     * gapEETimingHostJitterAndPreemptRt, assumptions
     * asmEETimingSoftwareTestbedBounds and
     * asmEETimingControlledLoadComparison, and phase 8 gaps
     * gapEETimedConfigurationNamedByRole, gapEETimedSwRuntimeNotSelected and
     * gapEETimedSwImplementationOpen. The host readiness probe of 2026-12-05
     * confirmed kernel feasibility on the non-PREEMPT_RT Linux testbed,
     * establishing no Phase 10 verdict. Before any campaign verdict, slice
     * 10b must close four steps. First, model the System 2 virtual E/E timed
     * bench realization and orchestration path. Second, build the runnable
     * node software, shaping, competing load, software clock servos, fault
     * injectors and evaluators. Third, supply the concrete phase 8
     * configuration files and independent checkout digests. Fourth, execute
     * the full paired run set on EE-CONFIG-002 under owner authorization. No
     * case has started and no retained evidence exists in slice 10a.
     */
  }

  /* ─── Thirteen verification case definitions (one per requirement REQ-EE-011..023) ─── */

  verification def EETimedTopologyExtendsZonalRoutesVerification {
    doc /*
     * Inspection of REQ-EE-011. collectData retains the inspection record of
     * the phase 8 E/E and software realizations and each run's timed network
     * configuration (files and parameter settings). processData checks one
     * four-node zonal topology holding both routes and Ethernet
     * traffic-shaping elements on the backbone and node egress interfaces. It
     * also checks node clock-synchronization elements across all four compute
     * nodes, separate from System 2 testbed clock controls. Every clause met
     * gives passBoundedVerification; any mismatch gives failObservedBehavior;
     * missing or partial records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedTopologyExtendsZonalRoutesObjective {
      verify reqTimedTopologyExtendsZonalRoutes { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRealizationInspection;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRealizationInspection = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedTakeCommandsOnlyFromSCOREPathVerification {
    doc /*
     * Test of REQ-EE-012. collectData retains run records across the full run
     * set (SC-EE-008 to SC-EE-012) on both routes. Records capture commands
     * taken at the command boundary interface and commands observed on every
     * network element. processData checks that the run set is judged and that
     * every observed driving command enters from the Eclipse S-CORE path at
     * the command boundary interface. Every clause met gives
     * passBoundedVerification; any foreign command gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedTakeCommandsOnlyFromSCOREPathObjective {
      verify reqTakeCommandsOnlyFromSCOREPath { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedIsolateActiveRouteAndBackgroundPathVerification {
    doc /*
     * Test of REQ-EE-013. collectData retains hop-by-hop command and
     * background-packet records across the full run set (SC-EE-008 to
     * SC-EE-012) on both routes. processData checks that the run set is
     * judged and that driving commands traverse only active-route elements.
     * Zero driving commands appear on inactive-route elements or in the
     * non-actuation zone. Competing background packets enter at the
     * competing-load boundary and traverse only the background path. Zero
     * background packets appear on actuation-zone elements, the direct CAN FD
     * link or the actuation ECU. Every clause met gives
     * passBoundedVerification; any off-path crossing gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedIsolateActiveRouteAndBackgroundPathObjective {
      verify reqIsolateActiveRouteAndBackgroundPath { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedCarryUnaffectedCommandsUnchangedVerification {
    doc /*
     * Test of REQ-EE-014. collectData retains boundary-take and
     * actuation-arrival command streams for every run with traffic shaping
     * active or the direct route selected (SC-EE-008, SC-EE-009, SC-EE-011
     * and SC-EE-012). processData confirms a judged run set. It checks that
     * unaffected driving commands reach the actuation ECU once, in order and
     * with all five parts unchanged. Every clause met gives
     * passBoundedVerification; any loss, reordering, duplication or mutation
     * of an unaffected command gives failObservedBehavior; missing, partial
     * or unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedCarryUnaffectedCommandsUnchangedObjective {
      verify reqCarryUnaffectedCommandsUnchanged { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedCarryCompetingBackgroundTrafficVerification {
    doc /*
     * Test of REQ-EE-015. collectData retains offered and received competing
     * background byte counts for every run without Ethernet backbone link
     * loss. Those runs cover SC-EE-008, SC-EE-009, SC-EE-010, SC-EE-011 and
     * non-backbone-loss runs of SC-EE-012. processData confirms a judged run
     * set. It checks that at least 80% of offered background bytes cross the
     * Ethernet backbone to the non-actuation boundary interface. Every clause
     * met gives passBoundedVerification; any ratio below 80% gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedCarryCompetingBackgroundTrafficObjective {
      verify reqCarryCompetingBackgroundTrafficAcrossBackbone {
        subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork;
      }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedCarryCommandWithin20MsUnderShapedLoadVerification {
    doc /*
     * Test of REQ-EE-016. collectData retains wall-clock carriage delay
     * timestamps (take through actuation check and output commit when
     * applied) where shaping is active or the direct route runs. Scope
     * excludes 300 ms delay faults, covering SC-EE-008, SC-EE-009, SC-EE-011
     * and loss, repetition, corruption and link-loss runs of SC-EE-012.
     * processData confirms a judged run set. It checks that every unaffected
     * driving command has wall-clock carriage delay at most 20 ms. Every
     * clause met gives passBoundedVerification; any unaffected command
     * exceeding 20 ms gives failObservedBehavior; missing, partial or
     * unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedCarryCommandWithin20MsUnderShapedLoadObjective {
      verify reqCarryCommandWithin20MsUnderShapedLoad { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedBoundDelaySpreadWithin5MsVerification {
    doc /*
     * Test of REQ-EE-017. collectData retains wall-clock carriage delays for
     * every fault-free run where traffic shaping is active or the direct
     * route runs (SC-EE-008, SC-EE-009 and SC-EE-011). processData confirms a
     * judged run set where every taken command reaches the actuation ECU. It
     * checks that nearest-rank 99th-minus-50th-percentile carriage delay
     * stays at most 5 ms wall-clock time across all commands (at least 200).
     * Every clause met gives passBoundedVerification; any missing command or
     * spread above 5 ms gives failObservedBehavior; missing, partial or
     * unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedBoundDelaySpreadWithin5MsObjective {
      verify reqBoundDelaySpreadWithin5Ms { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedKeepNodeClockOffsetWithin5MsVerification {
    doc /*
     * Test of REQ-EE-018. collectData retains per-node local clock offset
     * traces where shaping is active or the direct route runs, excluding link
     * loss, 300 ms delay and offset injection. Those runs cover SC-EE-008,
     * SC-EE-009, synchronized SC-EE-011 runs, and loss, repetition and
     * corruption runs of SC-EE-012. processData confirms a judged run set. It
     * checks that each other compute node keeps clock-offset magnitude within
     * 5 ms wall-clock time relative to the central computer network node.
     * Every clause met gives passBoundedVerification; any offset magnitude
     * above 5 ms gives failObservedBehavior; missing, partial or unjudged
     * records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedKeepNodeClockOffsetWithin5MsObjective {
      verify reqKeepNodeClockOffsetWithin5Ms { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedApplyValidCommandsUnderClockOffsetAndLoadVerification {
    doc /*
     * Test of REQ-EE-019. collectData retains arrival and application records
     * for the full run set (SC-EE-008 to SC-EE-012) on both routes.
     * processData confirms a judged run set. Validity requires a holding
     * check value, sequence equal to reference count plus one, and age in
     * [-5 ms, +100 ms] of actuation local clock. A valid command qualifies
     * only when it arrives before stop-response start and within 200 ms of
     * simulation time after prior valid arrival or run start. processData
     * checks that actuation applies every qualifying valid command upon
     * arrival check without queued delay. Every clause met gives
     * passBoundedVerification; any missed or delayed qualifying command gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedApplyValidCommandsUnderClockOffsetAndLoadObjective {
      verify reqApplyValidCommandsUnderClockOffsetAndLoad { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedPassDetectionPartsUnchangedUnderLoadVerification {
    doc /*
     * Analysis of REQ-EE-020. collectData retains both the realization and
     * transit-code analysis record and the retained records of SC-EE-010 to
     * SC-EE-012 on both routes. Testing alone cannot tell a recomputed check
     * value over unchanged fields from the original check value. processData
     * confirms a judged run set. It checks that every route element,
     * including shaping and clock-sync modules, hands on issue time, sequence
     * count and check value unchanged without recomputing any. Every clause
     * met gives passBoundedVerification; any recomputation or mutation gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedPassDetectionPartsUnchangedUnderLoadObjective {
      verify reqPassDetectionPartsUnchangedUnderLoad { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = analyze; }
      out item retainedInspection : RetainedEETimedVehicleNetworkRealizationInspection;
      out item retainedRunEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedInspection : RetainedEETimedVehicleNetworkRealizationInspection = collectData.retainedInspection;
      in item retainedRunEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedRunEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedGiveOnlyLastValidCommandUnderLoadVerification {
    doc /*
     * Test of REQ-EE-021. collectData retains arrival command records and
     * actuation output traces across the full run set (SC-EE-008 to
     * SC-EE-012) on both routes. processData confirms a judged run set.
     * Validity requires holding check value, sequence equal to reference
     * count plus one, and age in [-5 ms, +100 ms] of actuation local clock.
     * Before stop-response start, actuation output must match only the last
     * valid applied steering angle and acceleration, with nothing before the
     * first. Invalid, future-dated, stale, out-of-order or uncommanded values
     * never enter the output. Every clause met gives passBoundedVerification;
     * any unauthorized actuation output gives failObservedBehavior; missing,
     * partial or unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedGiveOnlyLastValidCommandUnderLoadObjective {
      verify reqGiveOnlyLastValidCommandUnderLoad { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedStartStopResponseAfter200MsUnderLoadVerification {
    doc /*
     * Test of REQ-EE-022. collectData retains arrival and actuation output
     * traces across the full run set (SC-EE-008 to SC-EE-012) on both routes.
     * processData confirms a judged run set. Whenever over 200 ms of
     * simulation time elapse with no valid arrival, actuation starts the
     * 4 m/s^2 deceleration (REQ-DRIVING-020 tolerance, held steering or
     * 0 deg). Onset must fall later than 200 ms and at most 300 ms of
     * simulation time after last valid arrival or run start. That stop
     * response holds until run end, applies no command arriving after those
     * 200 ms, and starts at no other time. Every clause met gives
     * passBoundedVerification; any timing breach, premature trigger, late
     * application or release gives failObservedBehavior; missing, partial or
     * unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedStartStopResponseAfter200MsUnderLoadObjective {
      verify reqStartStopResponseAfter200MsUnderLoad { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EETimedRecordTimedNetworkIdentityVerification {
    doc /*
     * Test of REQ-EE-023. collectData retains startup identity records,
     * active-route traces, runtime settings and independent checkout
     * reproductions across the full run set (SC-EE-008 to SC-EE-012).
     * processData checks that each run records its timed network identity
     * before taking its first command and matches its traversed route and
     * phase 8 files. It checks that commit checkout plus recorded diff
     * reproduces every SHA-256 digest and that runtime settings match
     * verbatim. These identity records also supply the judged-run-set pairing
     * check across SC-EE-008 and SC-EE-010 without adding a failure clause to
     * REQ-EE-023. Every clause met gives passBoundedVerification; any
     * mismatch or late record gives failObservedBehavior; missing or partial
     * records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EETimedVehicleNetworkVerificationBench;
    objective eeTimedRecordTimedNetworkIdentityObjective {
      verify reqRecordTimedNetworkIdentity { subject timedVehicleNetwork = verifiedBench.eeTimedVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEETimedVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EETimedVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEETimedVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  /* ─── Thirteen planned verification case usages (all NotStarted) ─── */

  verification <'VC-EE-011'> eeTimedTopologyExtendsZonalRoutesVerification : EETimedTopologyExtendsZonalRoutesVerification {
    doc /*
     * Not started. Method: inspection of phase 8 E/E and software
     * realizations and every run-set configuration file. Test environment and
     * concrete configuration files stay open
     * (gapEETimingVerificationEnvironmentOpen,
     * gapEETimedConfigurationNamedByRole).
     */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-012'> eeTimedTakeCommandsOnlyFromSCOREPathVerification : EETimedTakeCommandsOnlyFromSCOREPathVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008 to SC-EE-012 across
     * zoneControllerRoute and directLinkRoute. Test environment stays open
     * (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-013'> eeTimedIsolateActiveRouteAndBackgroundPathVerification : EETimedIsolateActiveRouteAndBackgroundPathVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008 to SC-EE-012 across
     * zoneControllerRoute and directLinkRoute. Test environment stays open
     * (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-014'> eeTimedCarryUnaffectedCommandsUnchangedVerification : EETimedCarryUnaffectedCommandsUnchangedVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008, SC-EE-009, SC-EE-011 and SC-EE-012
     * (runs with traffic shaping active or directLinkRoute selected). Test
     * environment stays open (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-015'> eeTimedCarryCompetingBackgroundTrafficVerification : EETimedCarryCompetingBackgroundTrafficVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008, SC-EE-009, SC-EE-010, SC-EE-011 and
     * every SC-EE-012 run other than Ethernet backbone link loss. Test
     * environment stays open (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-016'> eeTimedCarryCommandWithin20MsUnderShapedLoadVerification : EETimedCarryCommandWithin20MsUnderShapedLoadVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008, SC-EE-009, SC-EE-011 and loss,
     * repetition, corruption and link-loss runs of SC-EE-012. Scope covers
     * runs without a 300 ms delay fault where shaping is active or
     * directLinkRoute runs. Test environment stays open
     * (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-017'> eeTimedBoundDelaySpreadWithin5MsVerification : EETimedBoundDelaySpreadWithin5MsVerification {
    doc /*
     * Not started. Scenarios: fault-free runs SC-EE-008, SC-EE-009 and
     * SC-EE-011 where shaping is active or directLinkRoute runs. Test
     * environment stays open (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-018'> eeTimedKeepNodeClockOffsetWithin5MsVerification : EETimedKeepNodeClockOffsetWithin5MsVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008, SC-EE-009, synchronized-clock runs
     * of SC-EE-011, and loss, repetition and corruption runs of SC-EE-012.
     * Test environment stays open (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-019'> eeTimedApplyValidCommandsUnderClockOffsetAndLoadVerification : EETimedApplyValidCommandsUnderClockOffsetAndLoadVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008 to SC-EE-012 across
     * zoneControllerRoute and directLinkRoute. Test environment stays open
     * (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-020'> eeTimedPassDetectionPartsUnchangedUnderLoadVerification : EETimedPassDetectionPartsUnchangedUnderLoadVerification {
    doc /*
     * Not started. Method: analysis of phase 8 realizations, transit code and
     * retained SC-EE-010 to SC-EE-012 records on both routes. Test
     * environment stays open (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = analyze; }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-021'> eeTimedGiveOnlyLastValidCommandUnderLoadVerification : EETimedGiveOnlyLastValidCommandUnderLoadVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008 to SC-EE-012 across
     * zoneControllerRoute and directLinkRoute. Test environment stays open
     * (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-022'> eeTimedStartStopResponseAfter200MsUnderLoadVerification : EETimedStartStopResponseAfter200MsUnderLoadVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008 to SC-EE-012 across
     * zoneControllerRoute and directLinkRoute. Test environment stays open
     * (gapEETimingVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-023'> eeTimedRecordTimedNetworkIdentityVerification : EETimedRecordTimedNetworkIdentityVerification {
    doc /*
     * Not started. Scenarios: SC-EE-008 to SC-EE-012 across
     * zoneControllerRoute and directLinkRoute, with independent commit
     * checkout and digest reproduction per run. Test environment and concrete
     * configuration files stay open (gapEETimingVerificationEnvironmentOpen,
     * gapEETimedConfigurationNamedByRole).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  /* ─── System 2 verification performer and environment gap links ─── */

  part eeTimedVehicleNetworkVerificationSystem {
    doc /*
     * System 2 verification performer for INC-EE-002, corresponding to
     * eeNetworkTimingVerificationEnvironment. System 2 bench realization and
     * campaign execution stay open in gapEETimingVerificationEnvironmentOpen.
     */
    perform eeTimedTopologyExtendsZonalRoutesVerification;
    perform eeTimedTakeCommandsOnlyFromSCOREPathVerification;
    perform eeTimedIsolateActiveRouteAndBackgroundPathVerification;
    perform eeTimedCarryUnaffectedCommandsUnchangedVerification;
    perform eeTimedCarryCompetingBackgroundTrafficVerification;
    perform eeTimedCarryCommandWithin20MsUnderShapedLoadVerification;
    perform eeTimedBoundDelaySpreadWithin5MsVerification;
    perform eeTimedKeepNodeClockOffsetWithin5MsVerification;
    perform eeTimedApplyValidCommandsUnderClockOffsetAndLoadVerification;
    perform eeTimedPassDetectionPartsUnchangedUnderLoadVerification;
    perform eeTimedGiveOnlyLastValidCommandUnderLoadVerification;
    perform eeTimedStartStopResponseAfter200MsUnderLoadVerification;
    perform eeTimedRecordTimedNetworkIdentityVerification;
  }

  dependency eeTimedVerificationSystemIsVerificationEnvironment
    from eeTimedVehicleNetworkVerificationSystem to eeNetworkTimingVerificationEnvironment;
  dependency eeTimedEnvironmentGapOnVerificationSystem
    from gapEETimingVerificationEnvironmentOpen to eeTimedVehicleNetworkVerificationSystem;
  dependency eeTimedEnvironmentGapContinuesTestbedOrchestration
    from gapEETimingVerificationEnvironmentOpen to gapEETimingTestbedOrchestrationOpen;
  dependency eeTimedEnvironmentGapContinuesHostJitter
    from gapEETimingVerificationEnvironmentOpen to gapEETimingHostJitterAndPreemptRt;
  dependency eeTimedEnvironmentGapContinuesTestbedBounds
    from gapEETimingVerificationEnvironmentOpen to asmEETimingSoftwareTestbedBounds;
  dependency eeTimedEnvironmentGapContinuesControlledLoad
    from gapEETimingVerificationEnvironmentOpen to asmEETimingControlledLoadComparison;
  dependency eeTimedEnvironmentGapContinuesConfigByRole
    from gapEETimingVerificationEnvironmentOpen to gapEETimedConfigurationNamedByRole;
  dependency eeTimedEnvironmentGapContinuesSwRuntime
    from gapEETimingVerificationEnvironmentOpen to gapEETimedSwRuntimeNotSelected;
  dependency eeTimedEnvironmentGapContinuesSwImplementation
    from gapEETimingVerificationEnvironmentOpen to gapEETimedSwImplementationOpen;

  /* ─── Assurance claims, arguments and counter-claims (before execution) ─── */

  item def EENetworkTimingClaim :> AssuranceClaim;

  item def EENetworkTimingArgument :> AssuranceArgument;

  item def EENetworkTimingCounterClaim :> AssuranceCounterClaim;

  item eeTimedTopologyStructureClaim : EENetworkTimingClaim {
    doc /*
     * Answers eeTimedTopologyStructureConcern for EE-CONFIG-002. Both routes,
     * Ethernet traffic-shaping elements and node clock-synchronization
     * elements coexist in one four-node zonal topology separate from System 2
     * clock controls (REQ-EE-011). Claim to prove: no case has started.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
    comment /*
       * Requires the retained inspection record cited by its argument, bound
       * to EE-CONFIG-002 and its receipt; excludes E/E variability and
       * hardware PHY or MCU timing effects.
       */
  }

  item eeTrafficShapingAndIsolationClaim : EENetworkTimingClaim {
    doc /*
     * Answers eeTrafficShapingPathConcern and
     * eeCompetingLoadExchangeConcern for EE-CONFIG-002 on the software
     * testbed. Across judged runs, commands enter only from Eclipse S-CORE
     * (REQ-EE-012) and isolate from background traffic (REQ-EE-013).
     * Excluding Ethernet backbone link loss, competing load reaches at least
     * 80% byte carriage (REQ-EE-015). Under shaping or direct-route runs,
     * unaffected commands arrive unchanged (REQ-EE-014) and stay within 20 ms
     * delay outside 300 ms faults (REQ-EE-016). In fault-free shaped or
     * direct-route runs, 99th-minus-50th-percentile spread stays within 5 ms
     * (REQ-EE-017). Claim to prove: no case has started.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
    comment /*
       * Requires retained judged run records including paired SC-EE-008 and
       * SC-EE-010 controls bound to EE-CONFIG-002. Holds for the software
       * testbed host kernel only, with no freedom-from-interference or
       * hardware timing claim.
       */
  }

  item eeNodeClockSyncClaim : EENetworkTimingClaim {
    doc /*
     * Answers eeClockSyncAllocationConcern for EE-CONFIG-002 on the software
     * testbed. Scope covers judged shaped or direct-route synchronized-clock
     * runs without link loss, 300 ms delay or offset injection. Across those
     * runs, per-node clock-offset magnitude stays within 5 ms wall-clock time
     * (REQ-EE-018). Claim to prove: no case has started.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
    comment /*
       * Requires retained judged run records cited by its argument, bound to
       * EE-CONFIG-002; excludes hardware PTP clocks and real MCU oscillators.
       */
  }

  item eeTimedCommandProtectionAndStopClaim : EENetworkTimingClaim {
    doc /*
     * Answers eeTimingClockBehaviorConcern for EE-CONFIG-002 on the software
     * testbed. Route elements hand on detection parts unchanged (REQ-EE-020).
     * Actuation applies only valid timely commands (REQ-EE-019, REQ-EE-021)
     * and latches the 4 m/s^2 stop response after 200 ms without a valid
     * arrival (REQ-EE-022). Claim to prove: no case has started.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
    comment /*
       * Requires retained analysis and judged run records across SC-EE-008 to
       * SC-EE-012 bound to EE-CONFIG-002; excludes safety, compliance and
       * cryptographic link security claims.
       */
  }

  item eeTimingVerdictClaim : EENetworkTimingClaim {
    doc /*
     * Answers eeTimingVerdictConcern for EE-CONFIG-002 on the software
     * testbed. Every requirement REQ-EE-011 to REQ-EE-023 receives an
     * explicit pass or fail verdict across the judged paired run set. Each
     * verdict binds its startup timed network identity, configuration file
     * digests and independent commit reproduction (REQ-EE-023). Claim to
     * prove: no case has started.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
    comment /*
       * Requires all thirteen cases to yield passBoundedVerification on a
       * judged paired run set bound to EE-CONFIG-002; excludes member-product
       * admission and operational validation.
       */
  }

  item eeTimedTopologyStructureArgument : EENetworkTimingArgument {
    doc /*
     * Argues REQ-EE-011 from VC-EE-011's realization and configuration
     * inspection record. Holds once VC-EE-011 yields pass, fails on fail, and
     * stays open on inconclusive or error.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTrafficShapingAndIsolationArgument : EENetworkTimingArgument {
    doc /*
     * Argues REQ-EE-012 to REQ-EE-017 from VC-EE-012 to VC-EE-017's retained
     * judged run records across both routes and paired shaping runs. Holds
     * once all six cases yield pass, fails on any fail, and stays open on
     * inconclusive or error.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeNodeClockSyncArgument : EENetworkTimingArgument {
    doc /*
     * Argues REQ-EE-018 from VC-EE-018's retained per-node clock-offset
     * traces across judged shaped or direct-route synchronized-clock runs
     * (excluding unshaped SC-EE-010). Holds once VC-EE-018 yields pass, fails
     * on fail, and stays open on inconclusive or error.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCommandProtectionAndStopArgument : EENetworkTimingArgument {
    doc /*
     * Argues REQ-EE-019 to REQ-EE-022 from VC-EE-019 to VC-EE-022's retained
     * analysis and judged run records across both routes. Holds once all four
     * cases yield pass, fails on any fail, and stays open on inconclusive or
     * error.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimingVerdictArgument : EENetworkTimingArgument {
    doc /*
     * Argues REQ-EE-011 to REQ-EE-023 from VC-EE-011 to VC-EE-023's retained
     * inspection, analysis and judged paired run records. Holds once all
     * thirteen cases yield pass, fails on any fail, and stays open on
     * inconclusive or error.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimUnpairedOrArrivingRunIsNoVerdict : EENetworkTimingCounterClaim {
    doc /*
     * A run where commands arrive, or a shaped run without its paired
     * unshaped control, is not an answer. Every requirement needs an explicit
     * pass or fail verdict against pre-agreed criteria
     * (eeNetworkTimingQuestion).
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimSoftwareTestbedOnly : EENetworkTimingCounterClaim {
    doc /*
     * Every measured wall-clock delay, delay spread and clock-offset figure
     * holds for the Linux software testbed on its host kernel only. It never
     * stands in for hardware NIC, PHY, PTP or MCU timing
     * (asmEETimingSoftwareTestbedBounds).
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimHostJitterWithoutPreemptRt : EENetworkTimingCounterClaim {
    doc /*
     * Cloud VM kernels without PREEMPT_RT add host scheduling jitter that can
     * obscure sub-millisecond shaping effects. The host readiness probe of
     * 2026-12-05 checked kernel feasibility only; paired campaign telemetry
     * must confirm host-noise bounds in slice 10b
     * (gapEETimingHostJitterAndPreemptRt).
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimNoHardwareCalibration : EENetworkTimingCounterClaim {
    doc /*
     * No Ethernet PHY, hardware NIC offload, physical CAN bit timing, real
     * MCU RTOS execution or hardware-in-the-loop calibration claim follows
     * from any case (eeTimingHardwareCalibrationOutOfScope).
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimNoSafetyFFIOrCompliance : EENetworkTimingCounterClaim {
    doc /*
     * No safety argument, ASIL allocation, freedom-from-interference proof,
     * compliance, type approval or certification claim follows from any case
     * (eeTimingSafetyFFIOutOfScope).
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimNoClosedLoopDriving : EENetworkTimingCounterClaim {
    doc /*
     * INC-EE-002 runs no closed-loop vehicle simulator such as CARLA through
     * the timed vehicle network (eeTimingClosedLoopOutOfScope).
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimNoSensorFeedback : EENetworkTimingCounterClaim {
    doc /*
     * INC-EE-002 carries no upstream CAN sensor feedback, such as vehicle
     * speed or perception streams, from ECUs to the central computer
     * (eeTimingSensorFeedbackOutOfScope).
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimNoMemberProductOrAdmission : EENetworkTimingCounterClaim {
    doc /*
     * EE-CONFIG-002 is no member product. Passing software-testbed verdicts
     * grant no product-line scope admission without an owner decision beyond
     * this increment (gapEETimingReferenceAdmissionOpen).
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  item eeTimedCounterClaimEnvironmentOpenNoVerdict : EENetworkTimingCounterClaim {
    doc /*
     * No verification case has started and no retained evidence record exists
     * in slice 10a. System 2 bench realization, runnable software and campaign
     * execution remain open in gapEETimingVerificationEnvironmentOpen.
     */
    ref part :>> claimSubject : EETimedVehicleNetworkVerificationBench;
  }

  dependency eeTimedClaimSupportedByTopologyArgument
    from eeTimedTopologyStructureArgument to eeTimedTopologyStructureClaim;
  dependency eeTimedClaimSupportedByShapingIsolationArgument
    from eeTrafficShapingAndIsolationArgument to eeTrafficShapingAndIsolationClaim;
  dependency eeTimedClaimSupportedByClockSyncArgument
    from eeNodeClockSyncArgument to eeNodeClockSyncClaim;
  dependency eeTimedClaimSupportedByCommandProtectionArgument
    from eeTimedCommandProtectionAndStopArgument to eeTimedCommandProtectionAndStopClaim;
  dependency eeTimedClaimSupportedByTimingVerdictArgument
    from eeTimingVerdictArgument to eeTimingVerdictClaim;

  dependency eeTimedTopologyArgumentCitesCases
    from eeTimedTopologyStructureArgument
    to eeTimedTopologyExtendsZonalRoutesVerification;
  dependency eeTrafficShapingAndIsolationArgumentCitesCases
    from eeTrafficShapingAndIsolationArgument
    to eeTimedTakeCommandsOnlyFromSCOREPathVerification,
       eeTimedIsolateActiveRouteAndBackgroundPathVerification,
       eeTimedCarryUnaffectedCommandsUnchangedVerification,
       eeTimedCarryCompetingBackgroundTrafficVerification,
       eeTimedCarryCommandWithin20MsUnderShapedLoadVerification,
       eeTimedBoundDelaySpreadWithin5MsVerification;
  dependency eeNodeClockSyncArgumentCitesCases
    from eeNodeClockSyncArgument
    to eeTimedKeepNodeClockOffsetWithin5MsVerification;
  dependency eeTimedCommandProtectionAndStopArgumentCitesCases
    from eeTimedCommandProtectionAndStopArgument
    to eeTimedApplyValidCommandsUnderClockOffsetAndLoadVerification,
       eeTimedPassDetectionPartsUnchangedUnderLoadVerification,
       eeTimedGiveOnlyLastValidCommandUnderLoadVerification,
       eeTimedStartStopResponseAfter200MsUnderLoadVerification;
  dependency eeTimingVerdictArgumentCitesCases
    from eeTimingVerdictArgument
    to eeTimedTopologyExtendsZonalRoutesVerification,
       eeTimedTakeCommandsOnlyFromSCOREPathVerification,
       eeTimedIsolateActiveRouteAndBackgroundPathVerification,
       eeTimedCarryUnaffectedCommandsUnchangedVerification,
       eeTimedCarryCompetingBackgroundTrafficVerification,
       eeTimedCarryCommandWithin20MsUnderShapedLoadVerification,
       eeTimedBoundDelaySpreadWithin5MsVerification,
       eeTimedKeepNodeClockOffsetWithin5MsVerification,
       eeTimedApplyValidCommandsUnderClockOffsetAndLoadVerification,
       eeTimedPassDetectionPartsUnchangedUnderLoadVerification,
       eeTimedGiveOnlyLastValidCommandUnderLoadVerification,
       eeTimedStartStopResponseAfter200MsUnderLoadVerification,
       eeTimedRecordTimedNetworkIdentityVerification;

  dependency eeTimedCounterClaimUnpairedOrArrivingRunIsNoVerdictBoundTo
    from eeTimedCounterClaimUnpairedOrArrivingRunIsNoVerdict to eeNetworkTimingQuestion;
  dependency eeTimedCounterClaimSoftwareTestbedOnlyBoundTo
    from eeTimedCounterClaimSoftwareTestbedOnly to asmEETimingSoftwareTestbedBounds;
  dependency eeTimedCounterClaimHostJitterWithoutPreemptRtBoundTo
    from eeTimedCounterClaimHostJitterWithoutPreemptRt to gapEETimingHostJitterAndPreemptRt;
  dependency eeTimedCounterClaimNoHardwareCalibrationBoundTo
    from eeTimedCounterClaimNoHardwareCalibration to eeTimingHardwareCalibrationOutOfScope;
  dependency eeTimedCounterClaimNoSafetyFFIOrComplianceBoundTo
    from eeTimedCounterClaimNoSafetyFFIOrCompliance to eeTimingSafetyFFIOutOfScope;
  dependency eeTimedCounterClaimNoClosedLoopDrivingBoundTo
    from eeTimedCounterClaimNoClosedLoopDriving to eeTimingClosedLoopOutOfScope;
  dependency eeTimedCounterClaimNoSensorFeedbackBoundTo
    from eeTimedCounterClaimNoSensorFeedback to eeTimingSensorFeedbackOutOfScope;
  dependency eeTimedCounterClaimNoMemberProductOrAdmissionBoundTo
    from eeTimedCounterClaimNoMemberProductOrAdmission to gapEETimingReferenceAdmissionOpen;
  dependency eeTimedCounterClaimEnvironmentOpenNoVerdictBoundTo
    from eeTimedCounterClaimEnvironmentOpenNoVerdict to gapEETimingVerificationEnvironmentOpen;

  /* ─── Phase 10 argumentation assurance view ─── */

  view eeNetworkTimingAssuranceView {
    viewpoint eeNetworkTimingAssuranceViewpoint : ArgumentationAssuranceViewpoint {
      frame eeTimingVerdictConcern;
    }
    doc /*
     * Planned assurance structure of INC-EE-002 (slice 10a, before
     * execution). Shows five claims, five supporting arguments citing
     * VC-EE-011 to VC-EE-023, both retained evidence schemas, the
     * verification bench and the open verification-environment gap. Nine
     * counter-claims bind to framing non-claims and open gaps. Frames
     * eeTimingVerdictConcern in its own SAF domain.
     */
    expose eeTimedTopologyStructureClaim;
    expose eeTrafficShapingAndIsolationClaim;
    expose eeNodeClockSyncClaim;
    expose eeTimedCommandProtectionAndStopClaim;
    expose eeTimingVerdictClaim;
    expose eeTimedTopologyStructureArgument;
    expose eeTrafficShapingAndIsolationArgument;
    expose eeNodeClockSyncArgument;
    expose eeTimedCommandProtectionAndStopArgument;
    expose eeTimingVerdictArgument;
    expose eeTimedCounterClaimUnpairedOrArrivingRunIsNoVerdict;
    expose eeTimedCounterClaimSoftwareTestbedOnly;
    expose eeTimedCounterClaimHostJitterWithoutPreemptRt;
    expose eeTimedCounterClaimNoHardwareCalibration;
    expose eeTimedCounterClaimNoSafetyFFIOrCompliance;
    expose eeTimedCounterClaimNoClosedLoopDriving;
    expose eeTimedCounterClaimNoSensorFeedback;
    expose eeTimedCounterClaimNoMemberProductOrAdmission;
    expose eeTimedCounterClaimEnvironmentOpenNoVerdict;
    expose eeTimedTopologyExtendsZonalRoutesVerification;
    expose eeTimedTakeCommandsOnlyFromSCOREPathVerification;
    expose eeTimedIsolateActiveRouteAndBackgroundPathVerification;
    expose eeTimedCarryUnaffectedCommandsUnchangedVerification;
    expose eeTimedCarryCompetingBackgroundTrafficVerification;
    expose eeTimedCarryCommandWithin20MsUnderShapedLoadVerification;
    expose eeTimedBoundDelaySpreadWithin5MsVerification;
    expose eeTimedKeepNodeClockOffsetWithin5MsVerification;
    expose eeTimedApplyValidCommandsUnderClockOffsetAndLoadVerification;
    expose eeTimedPassDetectionPartsUnchangedUnderLoadVerification;
    expose eeTimedGiveOnlyLastValidCommandUnderLoadVerification;
    expose eeTimedStartStopResponseAfter200MsUnderLoadVerification;
    expose eeTimedRecordTimedNetworkIdentityVerification;
    expose RetainedEETimedVehicleNetworkRunEvidence;
    expose RetainedEETimedVehicleNetworkRealizationInspection;
    expose EETimedVehicleNetworkVerificationBench;
    expose gapEETimingVerificationEnvironmentOpen;
    expose eeNetworkTimingQuestion;
    expose asmEETimingSoftwareTestbedBounds;
    expose gapEETimingHostJitterAndPreemptRt;
    expose eeTimingHardwareCalibrationOutOfScope;
    expose eeTimingSafetyFFIOutOfScope;
    expose eeTimingClosedLoopOutOfScope;
    expose eeTimingSensorFeedbackOutOfScope;
    expose gapEETimingReferenceAdmissionOpen;
    expose eeTimedClaimSupportedByTopologyArgument;
    expose eeTimedClaimSupportedByShapingIsolationArgument;
    expose eeTimedClaimSupportedByClockSyncArgument;
    expose eeTimedClaimSupportedByCommandProtectionArgument;
    expose eeTimedClaimSupportedByTimingVerdictArgument;
    expose eeTimedTopologyArgumentCitesCases;
    expose eeTrafficShapingAndIsolationArgumentCitesCases;
    expose eeNodeClockSyncArgumentCitesCases;
    expose eeTimedCommandProtectionAndStopArgumentCitesCases;
    expose eeTimingVerdictArgumentCitesCases;
    expose eeTimedCounterClaimUnpairedOrArrivingRunIsNoVerdictBoundTo;
    expose eeTimedCounterClaimSoftwareTestbedOnlyBoundTo;
    expose eeTimedCounterClaimHostJitterWithoutPreemptRtBoundTo;
    expose eeTimedCounterClaimNoHardwareCalibrationBoundTo;
    expose eeTimedCounterClaimNoSafetyFFIOrComplianceBoundTo;
    expose eeTimedCounterClaimNoClosedLoopDrivingBoundTo;
    expose eeTimedCounterClaimNoSensorFeedbackBoundTo;
    expose eeTimedCounterClaimNoMemberProductOrAdmissionBoundTo;
    expose eeTimedCounterClaimEnvironmentOpenNoVerdictBoundTo;
    attribute maxCompartmentEntries = 0;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}

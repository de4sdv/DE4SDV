/*
 * DE4SDV E/E vehicle-network timing verification and evidence model slice.
 *
 * INC-EE-002, phase 10 (slices 10a and 10b): the thirteen verification cases
 * (VC-EE-011 to VC-EE-023), the verification-case table, the System 2 virtual
 * E/E timed bench deployment model (eeTimedBenchRuntimeTopology), the
 * twenty-six retained evidence records of judged campaign
 * ee-timed-c2-20261206 (EVID-EE-020 to EVID-EE-045) at merged commit
 * eb23f669, and the bounded assurance structure for EE-CONFIG-002 (phase 9).
 *
 * - VC-EE-011 (inspect): inspects the phase 8 E/E and software realizations
 *   and all twenty-four run configurations for REQ-EE-011 (EVID-EE-044).
 * - VC-EE-012 to VC-EE-019 and VC-EE-021 to VC-EE-023 (test): eleven test
 *   cases reading the twenty-four retained run records across SC-EE-008 to
 *   SC-EE-012 on both routes (EVID-EE-020 to EVID-EE-043).
 * - VC-EE-020 (analyze): analyzes the phase 8 realizations, C++20 transit
 *   sources and twenty-two retained SC-EE-010 to SC-EE-012 run records
 *   (EVID-EE-045 and the SC-EE-010 to SC-EE-012 run records).
 *
 * All thirteen verification cases yield passBoundedVerification (verdict pass)
 * under the unmodified eb23f669 evaluators with require_full_run_set=true.
 * An independent verification auditor checked raw logs, transit code and clean
 * checkout hash reproduction. All thirteen requirements in
 * DE4SDV_EENetworkTimingNeedsRequirements carry VVStatus::Completed. That
 * status is process status only and grants no compliance or admission claim.
 * Validation of the four stakeholder needs stays planned in phase 4
 * (SC-EE-013 to SC-EE-016); this slice adds no validation case. Disposition
 * of all open gaps and any product-line admission decision stay in phase 11.
 *
 * The outcome vocabulary and total verdict map belong to this increment. Six
 * outcome literals map onto native VerdictKind (pass, fail, inconclusive,
 * error). Two retained evidence schemas define run records and realization
 * inspection records, both binding EE-CONFIG-002 and its receipt SHA-256.
 * Five claims and five arguments cover the increment's engineering and
 * verdict concerns, paired with nine counter-claims bound to framing
 * non-claims and open gaps. This slice makes no hardware timing, safety,
 * freedom-from-interference, compliance, certification, operational validation
 * or member-product admission claim.
 */
package DE4SDV_EENetworkTimingVerificationEvidence {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_AssuranceVocabulary::*;
  private import DE4SDV_MethodViewpoints::VerificationCaseDefinitionConcern;
  private import DE4SDV_MethodViewpoints::VerificationCaseDefinitionViewpoint;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::VerificationEngineer;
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
  private import DE4SDV_EENetworkTimingPhysicalEERealization::eeTimedVehicleNetworkPhysicalSystem;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::gapEETimedConfigurationNamedByRole;
  private import DE4SDV_EENetworkTimingPhysicalSoftwareRealization::gapEETimedSwImplementationOpen;
  private import DE4SDV_EENetworkTimingPhysicalSoftwareRealization::gapEETimedSwRuntimeNotSelected;
  private import DE4SDV_DriverAssistanceVerificationEvidence::slowerAt30FirstRunEvidence;
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::*;
  private import SysideViews::TableViewDefinitions::*;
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
     * claimBoundary states scope and exclusions. Campaign
     * ee-timed-c2-20261206 retains twenty-four instances
     * (EVID-EE-020 to EVID-EE-043).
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
     * partial records give inconclusive, never pass. Campaign
     * ee-timed-c2-20261206 retains two instances (EVID-EE-044 and
     * EVID-EE-045).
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
     * eeNetworkTimingVerificationEnvironment, realized by
     * eeTimedBenchRuntimeTopology for campaign ee-timed-c2-20261206.
     * Residual testbed limits stay in gapEETimingVerificationEnvironmentOpen
     * for phase 11 disposition. The bench makes no product-line selection.
     */
    ref part eeTimedSystem1ConfiguredProduct :> DE4SDV_EENetworkTimingVariabilityConfiguration::configuredProduct;
    ref part eeTimedVerifiedNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem
      = eeTimedSystem1ConfiguredProduct.eeTimedSoftwareRealization;
  }

  part eeTimedVehicleNetworkVerificationBench : EETimedVehicleNetworkVerificationBench;

  item gapEETimingVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * Bounded residual limits recorded after judged campaign
     * ee-timed-c2-20261206 at commit eb23f669 (EVID-EE-020 to
     * EVID-EE-045, 13/13 pass). It continues framing gaps
     * gapEETimingTestbedOrchestrationOpen and
     * gapEETimingHostJitterAndPreemptRt, assumptions
     * asmEETimingSoftwareTestbedBounds and
     * asmEETimingControlledLoadComparison, and phase 8 gaps
     * gapEETimedConfigurationNamedByRole, gapEETimedSwRuntimeNotSelected and
     * gapEETimedSwImplementationOpen. Three residual System 2 limits remain
     * for phase 11 disposition. First, vxedge 0.35.1 validated the projected
     * manifests offline while execution used isolated Linux ip netns
     * namespaces rather than vxedge vehicle up containers. Second, the host
     * ran non-PREEMPT_RT kernel 7.0.0-1017-gcp with software clock servos and
     * a CLI-gated SC-EE-011 offset-injection hook. Third, replay covered the
     * first 200 commands open-loop, and phase 4 stakeholder validation
     * (SC-EE-013 to SC-EE-016) stays open.
     *
     * At the baseline decision: deferred to a later increment. Residual
     * System 2 bench limits cover vxedge vehicle up containers, CLI-gated
     * SC-EE-011 offset injection and open-loop 200-command replay. They also
     * include planned phase 4 stakeholder validation (SC-EE-013 to SC-EE-016).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-011";
    attribute verificationMethod : ScalarValues::String = "inspect, analyze";
    attribute verificationScenarios : ScalarValues::String = "Phase 8 realizations and all 24 run configurations";
    attribute verificationCriteria : ScalarValues::String = "Pass if one four-node zonal topology holds both routes, shaping and clock-sync elements separate from System 2 controls; fail on mismatch; inconclusive if missing.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-012";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008 to SC-EE-012 (both routes)";
    attribute verificationCriteria : ScalarValues::String = "Pass if every observed driving command in judged runs enters only from the Eclipse S-CORE path; fail on any foreign command; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-013";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008 to SC-EE-012 (both routes)";
    attribute verificationCriteria : ScalarValues::String = "Pass if commands stay on active-route elements and background traffic stays on the background path in judged runs; fail on any off-path crossing; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-014";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008, SC-EE-009, SC-EE-011, SC-EE-012 (shaped or direct)";
    attribute verificationCriteria : ScalarValues::String = "Pass if unaffected commands arrive once, in order and unchanged at actuation in judged runs; fail on loss, reorder, duplication or mutation; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-015";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008 to SC-EE-012 (non-backbone-loss runs)";
    attribute verificationCriteria : ScalarValues::String = "Pass if at least 80% of offered competing background bytes cross the Ethernet backbone to non-actuation boundary in judged runs; fail below 80%; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-016";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008, SC-EE-009, SC-EE-011, SC-EE-012 (no 300 ms delay; shaped or direct)";
    attribute verificationCriteria : ScalarValues::String = "Pass if every unaffected command has wall-clock carriage delay <= 20 ms in judged runs; fail above 20 ms; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-017";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008, SC-EE-009, SC-EE-011 (fault-free; shaped or direct)";
    attribute verificationCriteria : ScalarValues::String = "Pass if all commands arrive and nearest-rank p99 minus p50 wall-clock delay spread is <= 5 ms over >= 200 commands; fail on miss or > 5 ms; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-018";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008, SC-EE-009, sync SC-EE-011, loss/rep/corrupt SC-EE-012";
    attribute verificationCriteria : ScalarValues::String = "Pass if every remote node keeps clock-offset magnitude <= 5 ms wall-clock time relative to central node in judged runs; fail above 5 ms; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-019";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008 to SC-EE-012 (both routes)";
    attribute verificationCriteria : ScalarValues::String = "Pass if actuation applies every qualifying valid command (check, seq+1, age in [-5, +100] ms sim time vs actuation local clock, before stop and <= 200 ms sim time) without queued delay; fail on miss/delay; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-020";
    attribute verificationMethod : ScalarValues::String = "analyze";
    attribute verificationScenarios : ScalarValues::String = "Phase 8 realizations, transit code and SC-EE-010 to SC-EE-012 (both routes)";
    attribute verificationCriteria : ScalarValues::String = "Pass if every route element passes issueTime, sequenceCount and checkValue unchanged without recomputation in judged runs; fail on mutation or recomputation; inconclusive if missing or unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-021";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008 to SC-EE-012 (both routes)";
    attribute verificationCriteria : ScalarValues::String = "Pass if pre-stop actuation output matches only the last valid applied command (none before first); fail on any invalid/uncommanded output; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-022";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008 to SC-EE-012 (both routes)";
    attribute verificationCriteria : ScalarValues::String = "Pass if absence > 200 ms sim time starts 4 m/s^2 stop in (200, 300] ms, holds to run end, applies no late command and never misfires; fail on breach; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verifiedRequirement : ScalarValues::String = "REQ-EE-023";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-EE-008 to SC-EE-012 (both routes, independent checkout per run)";
    attribute verificationCriteria : ScalarValues::String = "Pass if each run records timed network identity before first command and checkout plus diff reproduces every file SHA-256 and setting; fail on mismatch/late record; inconclusive if missing.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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

  /* ─── Thirteen verification case usages (13/13 pass in ee-timed-c2-20261206) ─── */

  verification <'VC-EE-011'> eeTimedTopologyExtendsZonalRoutesVerification : EETimedTopologyExtendsZonalRoutesVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across phase 8
     * realizations, VM manifests and all 24 run configurations. One four-node
     * zonal topology holds both routes, IEEE 802.1Q shaping and four-node
     * clock sync separate from System 2 controls. Reads
     * eeTimedTopologyAndConfigInspectionEvidence (EVID-EE-044) and EVID-
     * EE-020 to EVID-EE-043. Bounded verification only.
     */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-012'> eeTimedTakeCommandsOnlyFromSCOREPathVerification : EETimedTakeCommandsOnlyFromSCOREPathVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 24 judged
     * runs (4,800 commands). Every observed driving command entered solely
     * from the Eclipse S-CORE boundary interface with zero foreign commands.
     * Reads all 24 retained run records (EVID-EE-020 to EVID-EE-043). Bounded
     * verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-013'> eeTimedIsolateActiveRouteAndBackgroundPathVerification : EETimedIsolateActiveRouteAndBackgroundPathVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 24 judged
     * runs. Active isolation monitors proved zero off-path driving commands
     * and zero background packets on actuation elements or the direct CAN FD
     * link. Reads all 24 retained run records (EVID-EE-020 to EVID-EE-043).
     * Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-014'> eeTimedCarryUnaffectedCommandsUnchangedVerification : EETimedCarryUnaffectedCommandsUnchangedVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 23 shaped or
     * direct judged runs. Every unaffected driving command arrived once, in
     * order and with all five parts unchanged. Reads 23 shaped or direct run
     * records (EVID-EE-020 and EVID-EE-022 to EVID-EE-043). Bounded
     * verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-015'> eeTimedCarryCompetingBackgroundTrafficVerification : EETimedCarryCompetingBackgroundTrafficVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 23 non-
     * backbone-loss judged runs. Competing background carriage reached 100.0%
     * (limit >= 80%) across all 23 runs and 19.4% during backbone link loss.
     * Reads 23 non-backbone-loss run records (EVID-EE-020 to EVID-EE-032 and
     * EVID-EE-034 to EVID-EE-043). Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-016'> eeTimedCarryCommandWithin20MsUnderShapedLoadVerification : EETimedCarryCommandWithin20MsUnderShapedLoadVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 20 non-delay
     * shaped or direct runs (3,508 unaffected commands). Worst-case wall-
     * clock carriage delay was 2.004 ms (limit <= 20.0 ms). Paired unshaped
     * control SC-EE-010 reached 51.456 ms max (51 commands > 20 ms). Reads 20
     * run records (EVID-EE-020, EVID-EE-022 to EVID-EE-029, EVID-EE-031 to
     * EVID-EE-034, EVID-EE-036 to EVID-EE-039 and EVID-EE-041 to EVID-
     * EE-043). Bounded software-testbed verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-017'> eeTimedBoundDelaySpreadWithin5MsVerification : EETimedBoundDelaySpreadWithin5MsVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 8 fault-free
     * shaped or direct runs. Nearest-rank p99 minus p50 carriage delay spread
     * ranged from 0.333 to 0.696 ms (limit <= 5.0 ms). Paired unshaped
     * control SC-EE-010 reached 50.429 ms spread (92x wider than SC-EE-008 at
     * 0.548 ms). Reads 8 fault-free run records (EVID-EE-020 and EVID-EE-022
     * to EVID-EE-028). Bounded software-testbed verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-018'> eeTimedKeepNodeClockOffsetWithin5MsVerification : EETimedKeepNodeClockOffsetWithin5MsVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 13
     * synchronized shaped or direct runs. Per-run max remote-node clock-offset
     * magnitude ranged from 0.867 to 1.667 ms across all three remote nodes
     * (limit <= 5.0 ms).
     * Reads 13 synchronized run records (EVID-EE-020, EVID-EE-022, EVID-
     * EE-023, EVID-EE-026, EVID-EE-029, EVID-EE-031, EVID-EE-032, EVID-
     * EE-034, EVID-EE-036, EVID-EE-037, EVID-EE-039, EVID-EE-041 and EVID-
     * EE-042). Software clock servos only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-019'> eeTimedApplyValidCommandsUnderClockOffsetAndLoadVerification : EETimedApplyValidCommandsUnderClockOffsetAndLoadVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 24 judged
     * runs. Actuation applied every qualifying valid command upon arrival
     * check without queued delay across both routes and all load conditions.
     * Reads all 24 retained run records (EVID-EE-020 to EVID-EE-043). Bounded
     * verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-020'> eeTimedPassDetectionPartsUnchangedUnderLoadVerification : EETimedPassDetectionPartsUnchangedUnderLoadVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across phase 8
     * realizations, C++20 transit sources and 22 SC-EE-010 to SC-EE-012 runs.
     * Audit checked 4,239 transit traces with zero altered records. Backbone
     * corruption seq=40 traversed eeTimedActuationZoneController verbatim
     * with bad check value. Reads
     * eeTimedTransitDetectionPartsAnalysisEvidence (EVID-EE-045) and EVID-
     * EE-021 plus EVID-EE-023 to EVID-EE-043. Bounded verification only.
     */
    @VerificationMethod{ kind = analyze; }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-021'> eeTimedGiveOnlyLastValidCommandUnderLoadVerification : EETimedGiveOnlyLastValidCommandUnderLoadVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 24 judged
     * runs. Zero outputs preceded the first valid command, and every pre-stop
     * output matched only the last valid command. Reads all 24 retained run
     * records (EVID-EE-020 to EVID-EE-043). Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-022'> eeTimedStartStopResponseAfter200MsUnderLoadVerification : EETimedStartStopResponseAfter200MsUnderLoadVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 24 judged
     * runs. All 16 stop-triggering runs latched -4.00 m/s^2 and held prior
     * steering in 200.019 to 200.568 ms, inside (200, 300] ms. Zero late
     * commands entered after latch, and all 8 non-stop runs had zero within-
     * run misfires. Reads all 24 retained run records (EVID-EE-020 to EVID-
     * EE-043). Bounded software-testbed verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-023'> eeTimedRecordTimedNetworkIdentityVerification : EETimedRecordTimedNetworkIdentityVerification {
    doc /*
     * Completed in campaign ee-timed-c2-20261206 at commit eb23f669.
     * Outcome: passBoundedVerification (verdict pass) across all 24 judged
     * runs. Startup readback across all three remote nodes preceded seq=1 in
     * every run. Independent clean checkout of eb23f669 reproduced 11/11
     * configDigests and 6/6 generatedRuntimeDigests byte-for-byte with empty
     * gitDiffSha256. Reads all 24 retained run records (EVID-EE-020 to EVID-
     * EE-043). Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeTimedVehicleNetworkVerificationBench;
  }

  /* ─── Twenty-six retained evidence records (campaign ee-timed-c2-20261206) ─── */

  item eeTimedZoneShapedRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-020. Retained run evidence record for sc008_zone_shaped (SC-
     * EE-008, zoneControllerRoute, shapedStrictPriority,
     * synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc008_zone_shaped";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::zoneRouteShapedLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "sc010_zone_unshaped_control";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.957276 firstTakeSimS=1515.939481 leadMs=1982.205 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000010 scoreShareMinMedMaxMs=-0.351/-0.126/0.228 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=200 totalOut=200 unaffectedDelayMinP50P99MaxMs=0.333/0.820/1.368/1.458 spreadMs=0.548 bgRatio=1.0000 (16231600/16231600 B) maxAbsClkOffsetMs=1.314 stopLatched=false misfires=0 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc008_zone_shaped (SC-EE-008 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneUnshapedControlRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-021. Retained run evidence record for
     * sc010_zone_unshaped_control (SC-EE-010, zoneControllerRoute,
     * unshapedBaseline, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc010_zone_unshaped_control";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::zoneRouteUnshapedControl;
    attribute :>> shapingMode = EETimedTrafficShapingMode::unshapedBaseline;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "sc008_zone_shaped";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=unshapedBaseline qdisc=tc_tbf_10mbps_fifo recordedSimS=1513.961854 firstTakeSimS=1515.939481 leadMs=1977.627 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999989 scoreShareMinMedMaxMs=0.000/0.280/1.308 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=200 totalOut=200 unaffectedDelayMinP50P99MaxMs=0.275/0.966/51.395/51.456 spreadMs=50.429 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.498 stopLatched=false misfires=0 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc010_zone_unshaped_control (SC-EE-010 on zoneControllerRoute, unshapedBaseline, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectBackboneLoadRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-022. Retained run evidence record for
     * sc009_direct_backbone_load (SC-EE-009, directLinkRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc009_direct_backbone_load";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::directRouteBackboneLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.962015 firstTakeSimS=1515.939481 leadMs=1977.466 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999993 scoreShareMinMedMaxMs=-0.135/0.060/0.459 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=200 totalOut=200 unaffectedDelayMinP50P99MaxMs=0.184/0.539/1.031/2.004 spreadMs=0.493 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.157 stopLatched=false misfires=0 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc009_direct_backbone_load (SC-EE-009 on directLinkRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneSyncRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-023. Retained run evidence record for sc011_zone_sync (SC-
     * EE-011, zoneControllerRoute, shapedStrictPriority,
     * synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc011_zone_sync";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::clockSyncAndOffsetUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.959809 firstTakeSimS=1515.939481 leadMs=1979.672 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000013 scoreShareMinMedMaxMs=-0.307/-0.060/0.218 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=200 totalOut=200 unaffectedDelayMinP50P99MaxMs=0.259/0.805/1.500/1.585 spreadMs=0.696 bgRatio=1.0000 (16231600/16231600 B) maxAbsClkOffsetMs=1.337 stopLatched=false misfires=0 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc011_zone_sync (SC-EE-011 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZonePositiveOffsetRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-024. Retained run evidence record for sc011_zone_plus150ms (SC-
     * EE-011, zoneControllerRoute, shapedStrictPriority,
     * offsetInjectedPlus150Ms) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc011_zone_plus150ms";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::clockSyncAndOffsetUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::offsetInjectedPlus150Ms;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.962871 firstTakeSimS=1515.939481 leadMs=1976.610 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000004 scoreShareMinMedMaxMs=-0.149/0.037/0.326 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=40 totalOut=41 unaffectedDelayMinP50P99MaxMs=0.275/0.808/1.296/1.404 spreadMs=0.489 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.203 stopLatched=true onsetMs=200.547 accel=-4.00 heldSteer=-0.009107 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc011_zone_plus150ms (SC-EE-011 on zoneControllerRoute, shapedStrictPriority, offsetInjectedPlus150Ms) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneNegativeOffsetRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-025. Retained run evidence record for sc011_zone_minus150ms
     * (SC-EE-011, zoneControllerRoute, shapedStrictPriority,
     * offsetInjectedMinus150Ms) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc011_zone_minus150ms";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::clockSyncAndOffsetUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::offsetInjectedMinus150Ms;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.962769 firstTakeSimS=1515.939481 leadMs=1976.712 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999990 scoreShareMinMedMaxMs=0.000/0.230/1.413 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=40 totalOut=41 unaffectedDelayMinP50P99MaxMs=0.275/0.821/1.287/1.359 spreadMs=0.466 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.230 stopLatched=true onsetMs=200.022 accel=-4.00 heldSteer=-0.009107 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc011_zone_minus150ms (SC-EE-011 on zoneControllerRoute, shapedStrictPriority, offsetInjectedMinus150Ms) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectSyncRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-026. Retained run evidence record for sc011_direct_sync (SC-
     * EE-011, directLinkRoute, shapedStrictPriority,
     * synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc011_direct_sync";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::clockSyncAndOffsetUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.960234 firstTakeSimS=1515.939481 leadMs=1979.247 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999998 scoreShareMinMedMaxMs=-0.123/0.047/0.391 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=200 totalOut=200 unaffectedDelayMinP50P99MaxMs=0.189/0.496/0.987/1.060 spreadMs=0.491 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.256 stopLatched=false misfires=0 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc011_direct_sync (SC-EE-011 on directLinkRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectPositiveOffsetRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-027. Retained run evidence record for sc011_direct_plus150ms
     * (SC-EE-011, directLinkRoute, shapedStrictPriority,
     * offsetInjectedPlus150Ms) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc011_direct_plus150ms";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::clockSyncAndOffsetUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::offsetInjectedPlus150Ms;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.958928 firstTakeSimS=1515.939481 leadMs=1980.553 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999992 scoreShareMinMedMaxMs=-0.115/0.105/1.243 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=40 totalOut=41 unaffectedDelayMinP50P99MaxMs=0.169/0.548/0.881/0.916 spreadMs=0.333 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.058 stopLatched=true onsetMs=200.019 accel=-4.00 heldSteer=-0.009107 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc011_direct_plus150ms (SC-EE-011 on directLinkRoute, shapedStrictPriority, offsetInjectedPlus150Ms) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectNegativeOffsetRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-028. Retained run evidence record for sc011_direct_minus150ms
     * (SC-EE-011, directLinkRoute, shapedStrictPriority,
     * offsetInjectedMinus150Ms) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc011_direct_minus150ms";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::clockSyncAndOffsetUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::offsetInjectedMinus150Ms;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "none";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.961470 firstTakeSimS=1515.939481 leadMs=1978.011 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000004 scoreShareMinMedMaxMs=-0.085/0.066/1.133 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=40 totalOut=41 unaffectedDelayMinP50P99MaxMs=0.165/0.497/0.894/0.936 spreadMs=0.397 bgRatio=1.0000 (16231600/16231600 B) maxAbsClkOffsetMs=0.847 stopLatched=true onsetMs=200.568 accel=-4.00 heldSteer=-0.009107 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc011_direct_minus150ms (SC-EE-011 on directLinkRoute, shapedStrictPriority, offsetInjectedMinus150Ms) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneBackboneLossRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-029. Retained run evidence record for sc012_zone_backbone_loss
     * (SC-EE-012, zoneControllerRoute, shapedStrictPriority,
     * synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_backbone_loss";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "loss on eeTimedEthernetBackbone affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.962846 firstTakeSimS=1515.939481 leadMs=1976.635 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999986 scoreShareMinMedMaxMs=0.000/0.243/1.113 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=199 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.529/1.069/1.565/1.600 spreadMs=0.496 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.461 stopLatched=true onsetMs=200.391 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_backbone_loss (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneBackboneDelayRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-030. Retained run evidence record for
     * sc012_zone_backbone_delay_300ms (SC-EE-012, zoneControllerRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_backbone_delay_300ms";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "delay_300ms on eeTimedEthernetBackbone affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.961056 firstTakeSimS=1515.939481 leadMs=1978.425 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000000 scoreShareMinMedMaxMs=-0.231/0.000/0.427 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.498/1.148/102.962/202.412 spreadMs=101.814 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.707 stopLatched=true onsetMs=200.087 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_backbone_delay_300ms (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneBackboneRepetitionRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-031. Retained run evidence record for
     * sc012_zone_backbone_repetition (SC-EE-012, zoneControllerRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_backbone_repetition";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "repetition on eeTimedEthernetBackbone affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.963078 firstTakeSimS=1515.939481 leadMs=1976.403 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999987 scoreShareMinMedMaxMs=-0.028/0.177/1.329 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=201 validOut=200 totalOut=200 unaffectedDelayMinP50P99MaxMs=0.525/1.072/1.666/1.721 spreadMs=0.594 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.667 stopLatched=false misfires=0 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_backbone_repetition (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneBackboneCorruptionRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-032. Retained run evidence record for
     * sc012_zone_backbone_corruption (SC-EE-012, zoneControllerRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_backbone_corruption";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "corruption on eeTimedEthernetBackbone affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.961326 firstTakeSimS=1515.939481 leadMs=1978.155 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999984 scoreShareMinMedMaxMs=0.000/0.313/1.125 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.515/1.049/1.562/1.598 spreadMs=0.513 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.435 stopLatched=true onsetMs=200.450 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_backbone_corruption (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneBackboneLinkDownRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-033. Retained run evidence record for
     * sc012_zone_backbone_link_down (SC-EE-012, zoneControllerRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_backbone_link_down";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "link_down on eeTimedEthernetBackbone affecting seqs [40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.961802 firstTakeSimS=1515.939481 leadMs=1977.679 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999982 scoreShareMinMedMaxMs=0.000/0.301/0.925 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=39 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.560/0.981/1.453/1.453 spreadMs=0.472 bgRatio=0.1942 (3152800/16233000 B) maxAbsClkOffsetMs=1.369 stopLatched=true onsetMs=200.335 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_backbone_link_down (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneCanLossRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-034. Retained run evidence record for sc012_zone_zone_can_loss
     * (SC-EE-012, zoneControllerRoute, shapedStrictPriority,
     * synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_zone_can_loss";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "loss on eeTimedActuationZoneCANFDBus affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.960751 firstTakeSimS=1515.939481 leadMs=1978.730 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999989 scoreShareMinMedMaxMs=-0.030/0.198/0.498 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=199 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.239/0.733/1.244/1.266 spreadMs=0.510 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.101 stopLatched=true onsetMs=200.128 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_zone_can_loss (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneCanDelayRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-035. Retained run evidence record for
     * sc012_zone_zone_can_delay_300ms (SC-EE-012, zoneControllerRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_zone_can_delay_300ms";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "delay_300ms on eeTimedActuationZoneCANFDBus affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.959833 firstTakeSimS=1515.939481 leadMs=1979.648 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000009 scoreShareMinMedMaxMs=-0.241/-0.064/0.224 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.274/0.735/102.534/201.914 spreadMs=101.799 bgRatio=1.0000 (16231600/16231600 B) maxAbsClkOffsetMs=1.159 stopLatched=true onsetMs=200.400 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_zone_can_delay_300ms (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneCanRepetitionRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-036. Retained run evidence record for
     * sc012_zone_zone_can_repetition (SC-EE-012, zoneControllerRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_zone_can_repetition";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "repetition on eeTimedActuationZoneCANFDBus affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.959943 firstTakeSimS=1515.939481 leadMs=1979.538 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000006 scoreShareMinMedMaxMs=-0.202/0.070/0.251 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=201 validOut=200 totalOut=200 unaffectedDelayMinP50P99MaxMs=0.243/0.707/1.171/1.191 spreadMs=0.465 bgRatio=1.0000 (16231600/16231600 B) maxAbsClkOffsetMs=1.153 stopLatched=false misfires=0 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_zone_can_repetition (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneCanCorruptionRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-037. Retained run evidence record for
     * sc012_zone_zone_can_corruption (SC-EE-012, zoneControllerRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_zone_can_corruption";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "corruption on eeTimedActuationZoneCANFDBus affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.959715 firstTakeSimS=1515.939481 leadMs=1979.766 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999988 scoreShareMinMedMaxMs=-0.096/0.076/0.308 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.253/0.695/1.110/1.119 spreadMs=0.415 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.076 stopLatched=true onsetMs=200.148 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_zone_can_corruption (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedZoneCanLinkDownRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-038. Retained run evidence record for
     * sc012_zone_zone_can_link_down (SC-EE-012, zoneControllerRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_zone_zone_can_link_down";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "link_down on eeTimedActuationZoneCANFDBus affecting seqs [40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.962035 firstTakeSimS=1515.939481 leadMs=1977.446 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999989 scoreShareMinMedMaxMs=0.000/0.223/0.809 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=39 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.342/0.758/1.140/1.140 spreadMs=0.382 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.144 stopLatched=true onsetMs=200.166 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_zone_zone_can_link_down (SC-EE-012 on zoneControllerRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectCanLossRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-039. Retained run evidence record for
     * sc012_direct_direct_can_loss (SC-EE-012, directLinkRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_direct_direct_can_loss";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "loss on eeTimedDirectCANFDLink affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.960868 firstTakeSimS=1515.939481 leadMs=1978.613 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999990 scoreShareMinMedMaxMs=-0.125/0.006/0.260 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=199 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.145/0.434/0.823/0.842 spreadMs=0.388 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=0.876 stopLatched=true onsetMs=200.565 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_direct_direct_can_loss (SC-EE-012 on directLinkRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectCanDelayRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-040. Retained run evidence record for
     * sc012_direct_direct_can_delay_300ms (SC-EE-012, directLinkRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_direct_direct_can_delay_300ms";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "delay_300ms on eeTimedDirectCANFDLink affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.960599 firstTakeSimS=1515.939481 leadMs=1978.882 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000007 scoreShareMinMedMaxMs=-0.257/-0.098/0.156 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.151/0.460/102.349/201.738 spreadMs=101.889 bgRatio=1.0000 (16231600/16231600 B) maxAbsClkOffsetMs=0.863 stopLatched=true onsetMs=200.109 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_direct_direct_can_delay_300ms (SC-EE-012 on directLinkRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectCanRepetitionRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-041. Retained run evidence record for
     * sc012_direct_direct_can_repetition (SC-EE-012, directLinkRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_direct_direct_can_repetition";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "repetition on eeTimedDirectCANFDLink affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.961610 firstTakeSimS=1515.939481 leadMs=1977.871 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=1.000008 scoreShareMinMedMaxMs=-0.234/-0.033/0.184 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=201 validOut=200 totalOut=200 unaffectedDelayMinP50P99MaxMs=0.168/0.508/0.805/0.831 spreadMs=0.297 bgRatio=1.0000 (16231600/16231600 B) maxAbsClkOffsetMs=0.867 stopLatched=false misfires=0 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_direct_direct_can_repetition (SC-EE-012 on directLinkRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectCanCorruptionRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-042. Retained run evidence record for
     * sc012_direct_direct_can_corruption (SC-EE-012, directLinkRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_direct_direct_can_corruption";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "corruption on eeTimedDirectCANFDLink affecting seqs [40]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.960591 firstTakeSimS=1515.939481 leadMs=1978.890 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999984 scoreShareMinMedMaxMs=0.000/0.271/0.913 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=200 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.144/0.449/0.813/0.959 spreadMs=0.364 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=1.515 stopLatched=true onsetMs=200.262 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_direct_direct_can_corruption (SC-EE-012 on directLinkRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedDirectCanLinkDownRunEvidence : RetainedEETimedVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-043. Retained run evidence record for
     * sc012_direct_direct_can_link_down (SC-EE-012, directLinkRoute,
     * shapedStrictPriority, synchronizedBoundedDrift) from judged campaign
     * ee-timed-c2-20261206 at commit eb23f669. Raw archive SHA-256
     * digests sit in implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> runIdentity = "sc012_direct_direct_can_link_down";
    attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EETimedVehicleNetworkScenarioIdentity::faultOrUntimelyUnderLoad;
    attribute :>> shapingMode = EETimedTrafficShapingMode::shapedStrictPriority;
    attribute :>> clockCondition = EETimedClockTestCondition::synchronizedBoundedDrift;
    attribute :>> pairedControlRunIdentity = "none";
    attribute :>> competingLoadProfile = "steady 1400 B every 2500 us plus 46-packet 1400 B burst every 250 ms over shared 10 Mbps Ethernet backbone to other zone";
    attribute :>> faultSpecification = "link_down on eeTimedDirectCANFDLink affecting seqs [40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200]";
    attribute :>> timedNetworkIdentityRecord = "commit=eb23f669672b1368b3714834c5b963a593ba7075 tree=b5376a378901ad32f059eb63bccb4fe6ee1f50ee diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute shaping=shapedStrictPriority qdisc=tc_htb_shared_10mbps_strict_priority recordedSimS=1513.961767 firstTakeSimS=1515.939481 leadMs=1977.714 readbackNodes=3 11/11 configDigests 6/6 generatedRuntimeDigests 5/5 binaryDigests in implementation/ee-network-timing-bench/evidence/ee-timed-c2-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z); clean checkout of eb23f669672b1368b3714834c5b963a593ba7075 reproduced 11/11 configDigests, 6/6 generatedRuntimeDigests and 109/109 tracked files byte-for-byte";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 200 contiguous commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> clockAndTimestampSpan = "runStartSimS=1515.939481 runEndSimS=1535.939482 simToWallRatio=0.999996 scoreShareMinMedMaxMs=0.000/0.222/0.956 judged=true hostKernel=7.0.0-1017-gcp non-PREEMPT_RT";
    attribute :>> retainedObservations = "scoreIn=200 actIn=39 validOut=39 totalOut=40 unaffectedDelayMinP50P99MaxMs=0.190/0.498/0.816/0.816 spreadMs=0.318 bgRatio=1.0000 (16233000/16233000 B) maxAbsClkOffsetMs=0.833 stopLatched=true onsetMs=200.336 accel=-4.00 heldSteer=-0.090512 allDaemonRc=0";
    attribute :>> claimBoundary = "Run sc012_direct_direct_can_link_down (SC-EE-012 on directLinkRoute, shapedStrictPriority, synchronizedBoundedDrift) of campaign ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075. Supports bounded software-virtual verification of EE-CONFIG-002 on the 200-command open-loop S1 slice only. Excludes operational validation, vxedge vehicle-up containers, hardware NIC/PHY/TSN/PTP/MCU timing, PREEMPT_RT, closed-loop driving, sensor feedback, safety, freedom from interference, compliance, certification and member admission.";
  }

  item eeTimedTopologyAndConfigInspectionEvidence : RetainedEETimedVehicleNetworkRealizationInspection {
    doc /*
     * EVID-EE-044. Retained realization and configuration inspection record
     * for VC-EE-011 (REQ-EE-011) from campaign ee-timed-c2-20261206
     * at commit eb23f669. Full record sits in implementation/ee-network-
     * timing-bench/evidence/ee-
     * timed-c2-20261206/inspection_and_reproduction.json.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> inspectedRealization = "DE4SDV_EENetworkTimingPhysicalEERealization, DE4SDV_EENetworkTimingPhysicalSoftwareRealization, DE4SDV_EENetworkTimingVariabilityConfiguration (EE-CONFIG-002), DE4SDV_EENetworkTimingFraming, DE4SDV_EENetworkTimingVerificationEvidence, VM-generated manifests (topology.json, vxedge/parts.yaml, vxedge/vehicle.yaml, mw_com_config_central_net.json, mw_com_config_replayer.json), and all 24 run records of ee-timed-c2-20261206 at commit eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> inspectorIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z)";
    attribute :>> claimBoundary = "Bounded realization and configuration inspection of EE-CONFIG-002 at commit eb23f669672b1368b3714834c5b963a593ba7075. Confirms one four-node zonal topology, both routes, IEEE 802.1Q strict-priority shaping, four-node clock-sync elements separate from System 2 controls, and 24/24 run configDigests parity. Excludes hardware timing, safety, compliance, operational validation, and product-line admission.";
  }

  item eeTimedTransitDetectionPartsAnalysisEvidence : RetainedEETimedVehicleNetworkRealizationInspection {
    doc /*
     * EVID-EE-045. Retained transit-code, phase 8 realization and SC-EE-010
     * to SC-EE-012 wire-parity analysis record for VC-EE-020 (REQ-EE-020) at
     * commit eb23f669. Audit checked 4,239 transit traces with zero
     * alterations and live bad-CRC passthrough on
     * sc012_zone_backbone_corruption seq=40. Full record sits in
     * implementation/ee-network-timing-bench/evidence/ee-
     * timed-c2-20261206/inspection_and_reproduction.json.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-002";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> inspectedRealization = "implementation/ee-network-timing-bench/{contracts,nodes,runner}, implementation/ee-architecture-bench/contracts/include/de4sdv/ee_bench/{driving_command.h,ieee1722_acf_can.h}, DE4SDV_EENetworkTimingPhysicalEERealization, and DE4SDV_EENetworkTimingPhysicalSoftwareRealization at commit eb23f669672b1368b3714834c5b963a593ba7075";
    attribute :>> inspectorIdentity = "independent-vv-auditor (read-only fresh-eyes audit, 2026-12-06T03:30:11Z)";
    attribute :>> claimBoundary = "Bounded transit-code, Phase 8 realization, and SC-EE-010..012 wire-parity analysis of EE-CONFIG-002 at commit eb23f669672b1368b3714834c5b963a593ba7075. Confirms zero recomputation or alteration of issueTime, sequenceCount, or checkValue across all five transit elements, including verbatim bad-CRC passthrough at eeTimedActuationZoneController.";
  }

  /* ─── System 2 verification performer and environment gap links ─── */

  part eeTimedVehicleNetworkVerificationSystem {
    doc /*
     * System 2 verification performer for INC-EE-002, corresponding to
     * eeNetworkTimingVerificationEnvironment. eeTimedBenchRuntimeTopology
     * specifies the System 2 bench deployment executed in campaign
     * ee-timed-c2-20261206 at commit eb23f669. Residual testbed
     * limits stay in gapEETimingVerificationEnvironmentOpen.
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

  /* ─── System 2 virtual E/E timed bench deployment specification ─── */

  part def EETimedBenchNodeDeployment {
    doc /*
     * System 2 virtual-vehicle container deployment binding for one System 1
     * timed vehicle compute node. Each concrete usage references its System 1
     * compute node via ReferenceSubsetting rather than declaring a new node.
     * Runtime manifests projected on demand therefore stay synchronized with
     * the model.
     */
    attribute deviceId : ScalarValues::String;
    attribute nodeRole : ScalarValues::String;
    attribute vxedgeRole : ScalarValues::String;
    attribute vxedgeZone : ScalarValues::String;
    attribute vxedgeFunctionId : ScalarValues::String;
    attribute backend : ScalarValues::String;
    attribute networkSlice : ScalarValues::String;
    attribute ethernetPort : ScalarValues::String;
    attribute backboneIpCidr : ScalarValues::String;
    attribute backbonePort : ScalarValues::Integer;
    attribute identityPort : ScalarValues::Integer;
    attribute clockSyncPort : ScalarValues::Integer;
    attribute backgroundPort : ScalarValues::Integer;
    attribute canInterfaces : ScalarValues::String[0..*] ordered;
    attribute clockRole : ScalarValues::String;
    attribute containerPartId : ScalarValues::String;
    attribute containerImageRef : ScalarValues::String;
    attribute containerCapabilities : ScalarValues::String[0..*] ordered;
  }

  part def EETimedBenchLinkDeployment {
    doc /*
     * System 2 virtual-vehicle link deployment binding for one System 1 timed
     * vehicle network link. Each concrete usage references its System 1 link
     * part via ReferenceSubsetting.
     */
    attribute linkKind : ScalarValues::String;
    attribute protocol : ScalarValues::String;
    attribute mtu : ScalarValues::Integer;
    attribute payloadBytes : ScalarValues::Integer;
    attribute rateLimitMbps : ScalarValues::Integer;
    attribute endpoints : ScalarValues::String[1..*] ordered;
  }

  part def EETimedBenchRouteSpec {
    doc /*
     * Ordered System 1 hop sequence traversed on one command route or the
     * competing background path inside the single four-node virtual-vehicle
     * topology.
     */
    attribute pathKind : ScalarValues::String;
    attribute route : EETimedVehicleNetworkRouteIdentity[0..1];
    attribute hopElements : ScalarValues::String[1..*] ordered;
  }

  part def EETimedBenchShapingProfile {
    doc /*
     * System 2 Ethernet traffic-shaping parameters realizing IEEE 802.1Q
     * strict-priority VLAN PCP queuing on one shared 10 Mbps Linux tc htb
     * root. Paired SC-EE-008 and SC-EE-010 runs share the same 10 Mbps wire
     * ceiling and differ solely in whether Ethernet shaping is active.
     */
    attribute shapingDiscipline : ScalarValues::String;
    attribute linuxQdisc : ScalarValues::String;
    attribute unshapedControlQdisc : ScalarValues::String;
    attribute sharedBackboneRateMbps : ScalarValues::Integer;
    attribute vlanId : ScalarValues::Integer;
    attribute highPriorityPcp : ScalarValues::Integer;
    attribute highPriorityClass : ScalarValues::String;
    attribute backgroundPcp : ScalarValues::Integer;
    attribute backgroundClass : ScalarValues::String;
    attribute timestampingMode : ScalarValues::String;
    attribute pairedControlSoleDifference : ScalarValues::String;
  }

  part def EETimedBenchCompetingLoadProfile {
    doc /*
     * Deterministic competing background Ethernet load profile replayed by
     * System 2 across paired runs. Both SC-EE-008 and SC-EE-010 offer the
     * exact same steady and bulk-burst packet stream.
     */
    attribute commandCountPerRun : ScalarValues::Integer;
    attribute commandCadenceMs : ScalarValues::Integer;
    attribute backgroundPacketBytes : ScalarValues::Integer;
    attribute steadyIntervalUs : ScalarValues::Integer;
    attribute burstPeriodMs : ScalarValues::Integer;
    attribute burstPacketCount : ScalarValues::Integer;
    attribute minimumBackgroundCarriagePercent : ScalarValues::Integer;
    attribute sourceEndpoint : ScalarValues::String;
    attribute destinationEndpoint : ScalarValues::String;
  }

  part def EETimedBenchClockSyncProfile {
    doc /*
     * System 2 software clock-synchronization parameters for IEEE 802.1AS
     * Ethernet sync and CanTSyn CAN FD sync across all four compute nodes.
     * It also pins the System 2 offset-injection and actuation timing bounds
     * used across SC-EE-011 and SC-EE-012.
     */
    attribute ethernetSyncProtocol : ScalarValues::String;
    attribute canSyncProtocol : ScalarValues::String;
    attribute syncRateHz : ScalarValues::Integer;
    attribute canSyncFrameId : ScalarValues::Integer;
    attribute canFollowUpFrameId : ScalarValues::Integer;
    attribute commandCanFrameId : ScalarValues::Integer;
    attribute clockOffsetToleranceMs : ScalarValues::Integer;
    attribute injectedOffsetMagnitudeMs : ScalarValues::Integer;
    attribute nominalServoDriftPpm : ScalarValues::Integer;
    attribute commandAgeMinMs : ScalarValues::Integer;
    attribute commandAgeMaxMs : ScalarValues::Integer;
    attribute stopAbsenceThresholdMs : ScalarValues::Integer;
    attribute stopOnsetCeilingMs : ScalarValues::Integer;
  }

  part def EETimedBenchCampaignSchedule {
    doc /*
     * Complete Phase 5 paired test campaign schedule for INC-EE-002. It
     * enumerates all twenty-four judged runs across SC-EE-008 to SC-EE-012
     * and records the System 2 orchestration boundary.
     */
    attribute totalJudgedRuns : ScalarValues::Integer;
    attribute shapedZoneRuns : ScalarValues::Integer;
    attribute unshapedControlRuns : ScalarValues::Integer;
    attribute directRouteRuns : ScalarValues::Integer;
    attribute clockSyncAndOffsetRuns : ScalarValues::Integer;
    attribute faultRuns : ScalarValues::Integer;
    attribute delayFaultMs : ScalarValues::Integer;
    attribute orchestrationMode : ScalarValues::String;
  }

  part def EETimedBenchScoreApplicationBinding {
    doc /*
     * System 2 Eclipse S-CORE mw::com application binding on the central
     * computer for the INC-DRIVING-002 driving-command service interface.
     * libraryAsilLiteral carries only the token required by the Eclipse
     * S-CORE LoLa schema and makes no safety claim (eeTimingSafetyFFIOutOfScope).
     */
    attribute configRole : ScalarValues::String;
    attribute outputFilename : ScalarValues::String;
    attribute applicationId : ScalarValues::Integer;
    attribute serviceTypeName : ScalarValues::String;
    attribute versionMajor : ScalarValues::Integer;
    attribute versionMinor : ScalarValues::Integer;
    attribute transportBinding : ScalarValues::String;
    attribute serviceId : ScalarValues::Integer;
    attribute eventName : ScalarValues::String;
    attribute eventId : ScalarValues::Integer;
    attribute instanceSpecifier : ScalarValues::String;
    attribute instanceId : ScalarValues::Integer;
    attribute libraryAsilLiteral : ScalarValues::String;
    attribute numberOfSampleSlots : ScalarValues::Integer;
    attribute maxSubscribers : ScalarValues::Integer;
    attribute scoreCommunicationVersion : ScalarValues::String;
    attribute scoreBaselibsVersion : ScalarValues::String;
  }

  part def EETimedBenchRecordedStreamBinding {
    doc /*
     * System 2 recorded driving-command stream binding for INC-EE-002 runs.
     * It pins the retained INC-DRIVING-002 run record
     * (slowerAt30FirstRunEvidence), its SHA-256 digest and its command frame
     * shape.
     */
    attribute sourceIncrement : ScalarValues::String;
    attribute sourceRunIdentity : ScalarValues::String;
    attribute sourceArtifactPath : ScalarValues::String;
    attribute streamSha256 : ScalarValues::String;
    attribute acceptedCommandCount : ScalarValues::Integer;
    attribute replayedCommandCountPerRun : ScalarValues::Integer;
    attribute commandPayloadBytes : ScalarValues::Integer;
    attribute checkAlgorithm : ScalarValues::String;
  }

  part def EETimedBenchConfigurationRoleBinding {
    doc /*
     * Concrete repository path fulfilling one REQ-EE-023 timed network
     * configuration file role inside the virtual E/E timed bench. It links
     * gapEETimedConfigurationNamedByRole to authoritative SysML, contract and
     * projection inputs.
     */
    attribute roleName : ScalarValues::String;
    attribute repoPath : ScalarValues::String;
  }

  part def EETimedBenchRuntimeTopology {
    doc /*
     * System 2 virtual E/E timed bench deployment specification for
     * INC-EE-002. It binds all four System 1 compute nodes, all four network
     * links, traffic shaping, competing load and clock synchronization. It
     * also binds Eclipse S-CORE ingress and the twenty-four-run paired
     * schedule. It serves as the single SysML source for on-demand manifest
     * projection with zero committed YAML or JSON copies. Verdicts follow
     * solely from retained campaign evidence, never from this deployment
     * specification alone.
     */
    attribute vxedgeApiVersion : ScalarValues::String;
    attribute vxedgeVersion : ScalarValues::String;
    attribute vehicleName : ScalarValues::String;
    attribute vehicleClass : ScalarValues::String;
    attribute vehicleSubtype : ScalarValues::String;
    attribute baselineId : ScalarValues::String;
    attribute vehicleDescription : ScalarValues::String;
    attribute ethernetBridge : ScalarValues::String;
    attribute ethernetSubnet : ScalarValues::String;
    attribute ethernetSliceId : ScalarValues::String;
    attribute ethernetSliceDescription : ScalarValues::String;
    part centralNodeDeployment : EETimedBenchNodeDeployment;
    part actuationZoneNodeDeployment : EETimedBenchNodeDeployment;
    part otherZoneNodeDeployment : EETimedBenchNodeDeployment;
    part actuationEcuNodeDeployment : EETimedBenchNodeDeployment;
    part ethernetBackboneDeployment : EETimedBenchLinkDeployment;
    part actuationZoneCanDeployment : EETimedBenchLinkDeployment;
    part otherZoneCanDeployment : EETimedBenchLinkDeployment;
    part directCanDeployment : EETimedBenchLinkDeployment;
    part zoneRouteSpec : EETimedBenchRouteSpec;
    part directRouteSpec : EETimedBenchRouteSpec;
    part backgroundPathSpec : EETimedBenchRouteSpec;
    part shapingProfile : EETimedBenchShapingProfile;
    part competingLoadProfile : EETimedBenchCompetingLoadProfile;
    part clockSyncProfile : EETimedBenchClockSyncProfile;
    part campaignSchedule : EETimedBenchCampaignSchedule;
    part scoreReplayerBinding : EETimedBenchScoreApplicationBinding;
    part scoreCentralNetBinding : EETimedBenchScoreApplicationBinding;
    part recordedCommandStreamBinding : EETimedBenchRecordedStreamBinding;
    part payloadLayoutConfigRole : EETimedBenchConfigurationRoleBinding;
    part shapingProfileConfigRole : EETimedBenchConfigurationRoleBinding;
    part clockSyncConfigRole : EETimedBenchConfigurationRoleBinding;
    part routingConfigRole : EETimedBenchConfigurationRoleBinding;
    part deploymentModelConfigRole : EETimedBenchConfigurationRoleBinding;
    part physicalEERealizationConfigRole : EETimedBenchConfigurationRoleBinding;
    part physicalSoftwareRealizationConfigRole : EETimedBenchConfigurationRoleBinding;
    part variabilityConfigRole : EETimedBenchConfigurationRoleBinding;
    part requirementsModelConfigRole : EETimedBenchConfigurationRoleBinding;
    part framingModelConfigRole : EETimedBenchConfigurationRoleBinding;
    part projectionSerializerConfigRole : EETimedBenchConfigurationRoleBinding;
  }

  part eeTimedBenchRuntimeTopology : EETimedBenchRuntimeTopology {
    doc /*
     * Concrete System 2 deployment model of the INC-EE-002 virtual E/E timed
     * bench for EE-CONFIG-002. Every System 1 compute node and link is
     * referenced from DE4SDV_EENetworkTimingPhysicalEERealization via
     * ReferenceSubsetting. Projected vehicle manifests target vxedge 0.35.1
     * schema validation. CAN-only actuation-ECU links, tc htb shaping and
     * software clock servos belong to DE4SDV's isolated container harness.
     * Runtime manifests project on demand from this element with zero
     * committed YAML or JSON copies. Executed at merged commit eb23f669 in
     * campaign ee-timed-c2-20261206 (EVID-EE-020 to EVID-EE-045).
     */
    attribute :>> vxedgeApiVersion = "vxedge.io/v1";
    attribute :>> vxedgeVersion = "0.35.1";
    attribute :>> vehicleName = "de4sdv-ee-inc-002";
    attribute :>> vehicleClass = "road";
    attribute :>> vehicleSubtype = "car";
    attribute :>> baselineId = "bl-de4sdv-ee-inc-002";
    attribute :>> vehicleDescription = "INC-EE-002 timed four-node dual-route zonal E/E verification vehicle with IEEE 802.1Q strict-priority shaping, competing background load and IEEE 802.1AS plus CanTSyn clock sync.";
    attribute :>> ethernetBridge = "vxbr1";
    attribute :>> ethernetSubnet = "10.78.0.0/24";
    attribute :>> ethernetSliceId = "timed-actuation-backbone";
    attribute :>> ethernetSliceDescription = "Shared 10 Mbps Ethernet backbone slice carrying high-priority IEEE 1722 commands, IEEE 802.1AS clock sync and lower-priority competing background load.";

    part :>> centralNodeDeployment {
      ref part realizedNode references eeTimedVehicleNetworkPhysicalSystem.eeTimedCentralComputer;
      attribute :>> deviceId = "central-hpc";
      attribute :>> nodeRole = "central_computer";
      attribute :>> vxedgeRole = "hpc";
      attribute :>> vxedgeZone = "central";
      attribute :>> vxedgeFunctionId = "fn-timed-central-hpc";
      attribute :>> backend = "container";
      attribute :>> networkSlice = "timed-actuation-backbone";
      attribute :>> ethernetPort = "eth0";
      attribute :>> backboneIpCidr = "10.78.0.10/24";
      attribute :>> backbonePort = 17221;
      attribute :>> identityPort = 17222;
      attribute :>> clockSyncPort = 17319;
      attribute :>> backgroundPort = 17400;
      attribute :>> canInterfaces = ("canfd_direct");
      attribute :>> clockRole = "gptp_grandmaster_and_direct_cantsyn_master";
      attribute :>> containerPartId = "ee-timed-central-node";
      attribute :>> containerImageRef = "localhost/de4sdv/ee-timed-central-node:inc-ee-002";
      attribute :>> containerCapabilities = ("NET_ADMIN");
    }

    part :>> actuationZoneNodeDeployment {
      ref part realizedNode references eeTimedVehicleNetworkPhysicalSystem.eeTimedActuationZoneController;
      attribute :>> deviceId = "zone-actuation";
      attribute :>> nodeRole = "actuation_zone_controller";
      attribute :>> vxedgeRole = "zone-controller";
      attribute :>> vxedgeZone = "front-left";
      attribute :>> vxedgeFunctionId = "fn-timed-zone-actuation";
      attribute :>> backend = "container";
      attribute :>> networkSlice = "timed-actuation-backbone";
      attribute :>> ethernetPort = "eth0";
      attribute :>> backboneIpCidr = "10.78.0.20/24";
      attribute :>> backbonePort = 17220;
      attribute :>> identityPort = 17222;
      attribute :>> clockSyncPort = 17319;
      attribute :>> backgroundPort = 0;
      attribute :>> canInterfaces = ("canfd_zone");
      attribute :>> clockRole = "gptp_follower_and_zone_cantsyn_master";
      attribute :>> containerPartId = "ee-timed-zone-node";
      attribute :>> containerImageRef = "localhost/de4sdv/ee-timed-zone-node:inc-ee-002";
      attribute :>> containerCapabilities = ("NET_ADMIN");
    }

    part :>> otherZoneNodeDeployment {
      ref part realizedNode references eeTimedVehicleNetworkPhysicalSystem.eeTimedOtherZoneController;
      attribute :>> deviceId = "zone-other";
      attribute :>> nodeRole = "other_zone_controller";
      attribute :>> vxedgeRole = "zone-controller";
      attribute :>> vxedgeZone = "rear-left";
      attribute :>> vxedgeFunctionId = "fn-timed-zone-other";
      attribute :>> backend = "container";
      attribute :>> networkSlice = "timed-actuation-backbone";
      attribute :>> ethernetPort = "eth0";
      attribute :>> backboneIpCidr = "10.78.0.30/24";
      attribute :>> backbonePort = 17220;
      attribute :>> identityPort = 17222;
      attribute :>> clockSyncPort = 17319;
      attribute :>> backgroundPort = 17400;
      attribute :>> canInterfaces = ("canfd_other");
      attribute :>> clockRole = "gptp_follower";
      attribute :>> containerPartId = "ee-timed-zone-node";
      attribute :>> containerImageRef = "localhost/de4sdv/ee-timed-zone-node:inc-ee-002";
      attribute :>> containerCapabilities = ("NET_ADMIN");
    }

    part :>> actuationEcuNodeDeployment {
      ref part realizedNode references eeTimedVehicleNetworkPhysicalSystem.eeTimedActuationECU;
      attribute :>> deviceId = "actuation-ecu";
      attribute :>> nodeRole = "actuation_ecu";
      attribute :>> vxedgeRole = "ecu";
      attribute :>> vxedgeZone = "front-right";
      attribute :>> vxedgeFunctionId = "fn-timed-actuation-ecu";
      attribute :>> backend = "container";
      attribute :>> networkSlice = "none";
      attribute :>> ethernetPort = "";
      attribute :>> backboneIpCidr = "";
      attribute :>> backbonePort = 0;
      attribute :>> identityPort = 0;
      attribute :>> clockSyncPort = 0;
      attribute :>> backgroundPort = 0;
      attribute :>> canInterfaces = ("canfd_zone", "canfd_direct");
      attribute :>> clockRole = "cantsyn_follower";
      attribute :>> containerPartId = "ee-timed-actuation-node";
      attribute :>> containerImageRef = "localhost/de4sdv/ee-timed-actuation-node:inc-ee-002";
      attribute :>> containerCapabilities = ("NET_ADMIN");
    }

    part :>> ethernetBackboneDeployment {
      ref part realizedLink references eeTimedVehicleNetworkPhysicalSystem.eeTimedEthernetBackbone;
      attribute :>> linkKind = "ethernet_bridge_vlan_htb";
      attribute :>> protocol = "ieee1722_ntscf_acf_can_ieee8021q_ieee8021as";
      attribute :>> mtu = 1500;
      attribute :>> payloadBytes = 44;
      attribute :>> rateLimitMbps = 10;
      attribute :>> endpoints = ("eeTimedCentralComputer", "eeTimedActuationZoneController", "eeTimedOtherZoneController");
    }

    part :>> actuationZoneCanDeployment {
      ref part realizedLink references eeTimedVehicleNetworkPhysicalSystem.eeTimedActuationZoneCANFDBus;
      attribute :>> linkKind = "vxcan_fd";
      attribute :>> protocol = "can_fd_and_cantsyn";
      attribute :>> mtu = 72;
      attribute :>> payloadBytes = 24;
      attribute :>> rateLimitMbps = 0;
      attribute :>> endpoints = ("eeTimedActuationZoneController", "eeTimedActuationECU");
    }

    part :>> otherZoneCanDeployment {
      ref part realizedLink references eeTimedVehicleNetworkPhysicalSystem.eeTimedOtherZoneCANFDBus;
      attribute :>> linkKind = "vcan_fd";
      attribute :>> protocol = "can_fd";
      attribute :>> mtu = 72;
      attribute :>> payloadBytes = 24;
      attribute :>> rateLimitMbps = 0;
      attribute :>> endpoints = ("eeTimedOtherZoneController");
    }

    part :>> directCanDeployment {
      ref part realizedLink references eeTimedVehicleNetworkPhysicalSystem.eeTimedDirectCANFDLink;
      attribute :>> linkKind = "vxcan_fd";
      attribute :>> protocol = "can_fd_and_cantsyn";
      attribute :>> mtu = 72;
      attribute :>> payloadBytes = 24;
      attribute :>> rateLimitMbps = 0;
      attribute :>> endpoints = ("eeTimedCentralComputer", "eeTimedActuationECU");
    }

    part :>> zoneRouteSpec {
      attribute :>> pathKind = "command_route";
      attribute :>> route = EETimedVehicleNetworkRouteIdentity::zoneControllerRoute;
      attribute :>> hopElements = ("eeTimedCentralComputer", "eeTimedEthernetBackbone", "eeTimedActuationZoneController", "eeTimedActuationZoneCANFDBus", "eeTimedActuationECU");
    }

    part :>> directRouteSpec {
      attribute :>> pathKind = "command_route";
      attribute :>> route = EETimedVehicleNetworkRouteIdentity::directLinkRoute;
      attribute :>> hopElements = ("eeTimedCentralComputer", "eeTimedDirectCANFDLink", "eeTimedActuationECU");
    }

    part :>> backgroundPathSpec {
      attribute :>> pathKind = "background_path";
      attribute :>> hopElements = ("eeTimedCentralComputer", "eeTimedEthernetBackbone", "eeTimedOtherZoneController");
    }

    part :>> shapingProfile {
      attribute :>> shapingDiscipline = "ieee_8021q_strict_priority_vlan_pcp";
      attribute :>> linuxQdisc = "tc_htb_shared_10mbps_strict_priority";
      attribute :>> unshapedControlQdisc = "tc_tbf_10mbps_fifo";
      attribute :>> sharedBackboneRateMbps = 10;
      attribute :>> vlanId = 100;
      attribute :>> highPriorityPcp = 6;
      attribute :>> highPriorityClass = "1:10";
      attribute :>> backgroundPcp = 0;
      attribute :>> backgroundClass = "1:20";
      attribute :>> timestampingMode = "SO_TIMESTAMPING_SOFTWARE";
      attribute :>> pairedControlSoleDifference = "ethernet_shaping_active";
    }

    part :>> competingLoadProfile {
      attribute :>> commandCountPerRun = 200;
      attribute :>> commandCadenceMs = 100;
      attribute :>> backgroundPacketBytes = 1400;
      attribute :>> steadyIntervalUs = 2500;
      attribute :>> burstPeriodMs = 250;
      attribute :>> burstPacketCount = 46;
      attribute :>> minimumBackgroundCarriagePercent = 80;
      attribute :>> sourceEndpoint = "eeTimedCentralComputer";
      attribute :>> destinationEndpoint = "eeTimedOtherZoneController";
    }

    part :>> clockSyncProfile {
      attribute :>> ethernetSyncProtocol = "ieee_8021as_gptp_software_servo";
      attribute :>> canSyncProtocol = "autosar_cantsyn_sync_followup_software_servo";
      attribute :>> syncRateHz = 8;
      attribute :>> canSyncFrameId = 128;
      attribute :>> canFollowUpFrameId = 129;
      attribute :>> commandCanFrameId = 291;
      attribute :>> clockOffsetToleranceMs = 5;
      attribute :>> injectedOffsetMagnitudeMs = 150;
      attribute :>> nominalServoDriftPpm = 250;
      attribute :>> commandAgeMinMs = -5;
      attribute :>> commandAgeMaxMs = 100;
      attribute :>> stopAbsenceThresholdMs = 200;
      attribute :>> stopOnsetCeilingMs = 300;
    }

    part :>> campaignSchedule {
      attribute :>> totalJudgedRuns = 24;
      attribute :>> shapedZoneRuns = 1;
      attribute :>> unshapedControlRuns = 1;
      attribute :>> directRouteRuns = 1;
      attribute :>> clockSyncAndOffsetRuns = 6;
      attribute :>> faultRuns = 15;
      attribute :>> delayFaultMs = 300;
      attribute :>> orchestrationMode = "isolated_linux_netns_and_containers_with_vxedge_manifest_projection";
    }

    part :>> scoreReplayerBinding {
      attribute :>> configRole = "replayer_publisher";
      attribute :>> outputFilename = "mw_com_config_replayer.json";
      attribute :>> applicationId = 3512;
      attribute :>> serviceTypeName = "/de4sdv/driver_assistance/DrivingCommand";
      attribute :>> versionMajor = 1;
      attribute :>> versionMinor = 0;
      attribute :>> transportBinding = "SHM";
      attribute :>> serviceId = 7411;
      attribute :>> eventName = "driving_command";
      attribute :>> eventId = 1;
      attribute :>> instanceSpecifier = "de4sdv/driver_assistance/driving_command";
      attribute :>> instanceId = 1;
      attribute :>> libraryAsilLiteral = "B";
      attribute :>> numberOfSampleSlots = 25;
      attribute :>> maxSubscribers = 1;
      attribute :>> scoreCommunicationVersion = "0.6.0";
      attribute :>> scoreBaselibsVersion = "0.2.17";
    }

    part :>> scoreCentralNetBinding {
      attribute :>> configRole = "central_network_subscriber";
      attribute :>> outputFilename = "mw_com_config_central_net.json";
      attribute :>> applicationId = 3513;
      attribute :>> serviceTypeName = "/de4sdv/driver_assistance/DrivingCommand";
      attribute :>> versionMajor = 1;
      attribute :>> versionMinor = 0;
      attribute :>> transportBinding = "SHM";
      attribute :>> serviceId = 7411;
      attribute :>> eventName = "driving_command";
      attribute :>> eventId = 1;
      attribute :>> instanceSpecifier = "de4sdv/driver_assistance/driving_command";
      attribute :>> instanceId = 1;
      attribute :>> libraryAsilLiteral = "B";
      attribute :>> numberOfSampleSlots = 25;
      attribute :>> maxSubscribers = 1;
      attribute :>> scoreCommunicationVersion = "0.6.0";
      attribute :>> scoreBaselibsVersion = "0.2.17";
    }

    part :>> recordedCommandStreamBinding {
      attribute :>> sourceIncrement = "INC-DRIVING-002";
      attribute :>> sourceRunIdentity = "SC-DRIVING-013@30/r1";
      attribute :>> sourceArtifactPath = "score/out/score_013_30_r1/score_side/run/score/actuationAdapter.jsonl";
      attribute :>> streamSha256 = "19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6";
      attribute :>> acceptedCommandCount = 562;
      attribute :>> replayedCommandCountPerRun = 200;
      attribute :>> commandPayloadBytes = 24;
      attribute :>> checkAlgorithm = "IEEE 802.3 CRC32";
    }

    part :>> payloadLayoutConfigRole {
      attribute :>> roleName = "frame_layout";
      attribute :>> repoPath = "implementation/ee-architecture-bench/contracts/include/de4sdv/ee_bench/driving_command.h";
    }

    part :>> shapingProfileConfigRole {
      attribute :>> roleName = "shaping_and_traffic_classes";
      attribute :>> repoPath = "implementation/ee-network-timing-bench/runner/shaping_control.py";
    }

    part :>> clockSyncConfigRole {
      attribute :>> roleName = "clock_sync_parameters";
      attribute :>> repoPath = "implementation/ee-network-timing-bench/contracts/include/de4sdv/ee_timed_bench/clock_sync_protocol.h";
    }

    part :>> routingConfigRole {
      attribute :>> roleName = "zone_routing_and_active_route";
      attribute :>> repoPath = "implementation/ee-network-timing-bench/runner/campaign_schedule.py";
    }

    part :>> deploymentModelConfigRole {
      attribute :>> roleName = "sysml_bench_deployment_model";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_network_timing_verification_evidence.sysml";
    }

    part :>> physicalEERealizationConfigRole {
      attribute :>> roleName = "sysml_physical_ee_realization";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_network_timing_physical_ee_realization.sysml";
    }

    part :>> physicalSoftwareRealizationConfigRole {
      attribute :>> roleName = "sysml_physical_software_realization";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_network_timing_physical_software_realization.sysml";
    }

    part :>> variabilityConfigRole {
      attribute :>> roleName = "sysml_variability_configuration";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_network_timing_variability_configuration.sysml";
    }

    part :>> requirementsModelConfigRole {
      attribute :>> roleName = "sysml_needs_and_requirements";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_network_timing_needs_requirements.sysml";
    }

    part :>> framingModelConfigRole {
      attribute :>> roleName = "sysml_framing";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_network_timing_framing.sysml";
    }

    part :>> projectionSerializerConfigRole {
      attribute :>> roleName = "runtime_projection_serializer";
      attribute :>> repoPath = "scripts/generate_ee_timed_bench_artifacts.py";
    }
  }

  dependency eeTimedBenchTopologyRealizesVerificationSystem
    from eeTimedBenchRuntimeTopology to eeTimedVehicleNetworkVerificationSystem;
  dependency eeTimedBenchTopologyBindsConfiguredProduct
    from eeTimedBenchRuntimeTopology to DE4SDV_EENetworkTimingVariabilityConfiguration::configuredProduct;
  dependency eeTimedBenchStreamFromDrivingEvidence
    from eeTimedBenchRuntimeTopology to slowerAt30FirstRunEvidence;

  /* ─── Assurance claims, arguments and counter-claims (Phase 10b retained evidence) ─── */

  item def EENetworkTimingClaim :> AssuranceClaim;

  item def EENetworkTimingArgument :> AssuranceArgument;

  item def EENetworkTimingCounterClaim :> AssuranceCounterClaim;

  item eeTimedTopologyStructureClaim : EENetworkTimingClaim {
    doc /*
     * Answers eeTimedTopologyStructureConcern for EE-CONFIG-002. Both routes,
     * Ethernet traffic-shaping elements and node clock-synchronization
     * elements coexist in one four-node zonal topology separate from System 2
     * clock controls (REQ-EE-011). Supported as bounded verification by
     * VC-EE-011 (pass) and EVID-EE-044 from ee-timed-c2-20261206.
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
     * (REQ-EE-017). Supported as bounded verification by VC-EE-012 to
     * VC-EE-017 (6/6 pass) from ee-timed-c2-20261206.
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
     * (REQ-EE-018). Supported as bounded verification by VC-EE-018 (pass,
     * per-run max 0.867 to 1.667 ms) from ee-timed-c2-20261206.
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
     * arrival (REQ-EE-022). Supported as bounded verification by VC-EE-019 to
     * VC-EE-022 (4/4 pass) from ee-timed-c2-20261206.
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
     * digests and independent commit reproduction (REQ-EE-023). Supported as
     * bounded verification by VC-EE-011 to VC-EE-023 (13/13 pass) from
     * ee-timed-c2-20261206.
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
     * Cloud VM kernels without PREEMPT_RT add host scheduling jitter.
     * Campaign ee-timed-c2-20261206 separated shaped (0.548 ms
     * spread, 1.458 ms max) from unshaped (50.429 ms spread, 51.456 ms max)
     * on kernel 7.0.0-1017-gcp. Those figures stay bound to that host kernel
     * with no PREEMPT_RT determinism claim (gapEETimingHostJitterAndPreemptRt).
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
     * Campaign ee-timed-c2-20261206 at commit eb23f669 produced
     * bounded pass verdicts for VC-EE-011 to VC-EE-023 (EVID-EE-020 to
     * EVID-EE-045). Residual testbed limits stay in
     * gapEETimingVerificationEnvironmentOpen. Those limits cover isolated
     * ip netns execution, the non-PREEMPT_RT kernel, the CLI-gated SC-EE-011
     * offset hook and open phase 4 validation. Formal gap disposition stays
     * in phase 11.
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
     * Assurance structure of INC-EE-002 with Phase 10b retained evidence.
     * Shows five claims, five supporting arguments citing VC-EE-011 to
     * VC-EE-023, both evidence schemas and the 26 retained records
     * (EVID-EE-020 to EVID-EE-045). Also shows the verification bench, the
     * recorded verification-environment gap and nine counter-claims bound to
     * framing non-claims and open gaps. Frames eeTimingVerdictConcern in its
     * own SAF domain.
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
    expose eeTimedZoneShapedRunEvidence;
    expose eeTimedZoneUnshapedControlRunEvidence;
    expose eeTimedDirectBackboneLoadRunEvidence;
    expose eeTimedZoneSyncRunEvidence;
    expose eeTimedZonePositiveOffsetRunEvidence;
    expose eeTimedZoneNegativeOffsetRunEvidence;
    expose eeTimedDirectSyncRunEvidence;
    expose eeTimedDirectPositiveOffsetRunEvidence;
    expose eeTimedDirectNegativeOffsetRunEvidence;
    expose eeTimedZoneBackboneLossRunEvidence;
    expose eeTimedZoneBackboneDelayRunEvidence;
    expose eeTimedZoneBackboneRepetitionRunEvidence;
    expose eeTimedZoneBackboneCorruptionRunEvidence;
    expose eeTimedZoneBackboneLinkDownRunEvidence;
    expose eeTimedZoneCanLossRunEvidence;
    expose eeTimedZoneCanDelayRunEvidence;
    expose eeTimedZoneCanRepetitionRunEvidence;
    expose eeTimedZoneCanCorruptionRunEvidence;
    expose eeTimedZoneCanLinkDownRunEvidence;
    expose eeTimedDirectCanLossRunEvidence;
    expose eeTimedDirectCanDelayRunEvidence;
    expose eeTimedDirectCanRepetitionRunEvidence;
    expose eeTimedDirectCanCorruptionRunEvidence;
    expose eeTimedDirectCanLinkDownRunEvidence;
    expose eeTimedTopologyAndConfigInspectionEvidence;
    expose eeTimedTransitDetectionPartsAnalysisEvidence;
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

  /* ─── Phase 10 verification-case definition table view ─── */

  concern eeNetworkTimingVerificationCasesConcern : VerificationCaseDefinitionConcern {
    doc /*
     * Verification engineers, systems engineers and open-source reviewers
     * need all thirteen INC-EE-002 verification cases (VC-EE-011 to
     * VC-EE-023) in one reviewable table. Each row binds to a SysML
     * verification case usage and shows its identifier, verified
     * requirement, method, scenarios, criteria and status.
     */
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view eeNetworkTimingVerificationCasesView : TVD::TableView {
    viewpoint eeNetworkTimingVerificationCasesViewpoint : VerificationCaseDefinitionViewpoint {
      frame eeNetworkTimingVerificationCasesConcern;
    }
    doc /*
     * Review table of all thirteen INC-EE-002 verification cases (VC-EE-011
     * to VC-EE-023) verifying REQ-EE-011 to REQ-EE-023 one-to-one. Each row
     * binds to a verification case usage and shows its identifier, case
     * name, verified requirement, method, scenarios, criteria and status.
     */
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
    filter @ SysML::VerificationCaseUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 300;
    view ID :> columnViews {
      attribute :>> featureToRender = CT::declaredShortName;
    }
    view Case :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view Verifies :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verifiedRequirement";
      }
    }
    view Method :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationMethod";
      }
    }
    view Scenarios :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationScenarios";
      }
    }
    view Criteria :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationCriteria";
      }
      attribute :>> columnWidth = 360;
    }
    view Status :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationStatus";
      }
    }
  }
}

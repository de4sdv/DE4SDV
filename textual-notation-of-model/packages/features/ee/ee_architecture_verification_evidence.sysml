/*
 * DE4SDV E/E architecture verification and evidence model slice.
 *
 * INC-EE-001, phase 10, first slice (slice 10a): the verification cases and
 * planned assurance structure. Each case verifies one requirement of
 * DE4SDV_EEArchitectureNeedsRequirements, checks the success criteria that
 * the requirement states and adds no criterion of its own, and binds the
 * subject of its requirement to the vehicle network realization inside the
 * configured product EE-CONFIG-001 (phase 9). One case per requirement, ten
 * cases, VC-EE-001 to VC-EE-010:
 *
 * - VC-EE-001 (inspect): inspects the phase 8 E/E and software realizations
 *   and the run-set configuration files for REQ-EE-001.
 * - VC-EE-002 to VC-EE-006 and VC-EE-008 to VC-EE-010 (test): eight test
 *   cases reading retained run records of the scenarios among SC-EE-001 to
 *   SC-EE-004 on both routes (through a zone controller and over the direct
 *   link).
 * - VC-EE-007 (analyze): analyzes both the phase 8 realizations and the
 *   retained records of SC-EE-003 fault runs on both routes for REQ-EE-007.
 *
 * No case has started. No evidence record exists, and every requirement keeps
 * the verification status NotStarted. The doc of each verification usage
 * states the scenarios and routes that the case reads. The System 2 test
 * environment is the framing's eeVerificationEnvironment; readiness
 * questions and testbed selection stay open in
 * gapEEVerificationEnvironmentOpen until the owner authorizes a readiness
 * probe and chooses the software testbed. Validation of the three stakeholder
 * needs stays planned in phase 4 (SC-EE-005 to SC-EE-007); this slice adds no
 * validation case.
 *
 * Where the requirements leave a reading to the cases, the cases read them
 * so. A run whose Eclipse S-CORE path fails to deliver every command to the
 * boundary interface within 50 ms of simulation time after its issue time is
 * not a judged run: it is reported with what it missed and yields no verdict.
 * A run that is missing, or whose retained record is partial, gives
 * inconclusiveMissingEvidence, never pass. A fail stays a recorded result
 * and is no reason to relax a scenario or criterion.
 *
 * The outcome vocabulary and total verdict map are this increment's own, with
 * six outcome literals mapped onto native VerdictKind {pass, fail,
 * inconclusive, error}. One evidence record schema captures a run (read by
 * every test/analysis case covering that run), binding EE-CONFIG-001, the
 * receipt SHA-256, model revision, route, scenario, fault specification,
 * startup network identity record, independent reproduction identity,
 * recorded command stream identity, virtual-vehicle clock span and retained
 * observations. A second record schema captures the model/configuration
 * inspection and analysis artifacts of REQ-EE-001 and REQ-EE-007. Five claims
 * and five arguments cover the increment's engineering and verdict concerns,
 * paired with eight counter-claims bound to the framing non-claims and open
 * gaps. Every claim stated before execution is a claim to be proven, not a
 * result. This slice makes no result, evidence, timing-budget, acceptance,
 * safety, freedom-from-interference, compliance or certification claim.
 */
package DE4SDV_EEArchitectureVerificationEvidence {
  private import DE4SDV_MethodContext::*;
  private import DE4SDV_EEArchitectureNeedsRequirements::*;
  private import DE4SDV_EEArchitectureFraming::asmEEScoreCommandSource;
  private import DE4SDV_EEArchitectureFraming::asmEESoftwareTestbedStandsIn;
  private import DE4SDV_EEArchitectureFraming::eeArchitectureQuestion;
  private import DE4SDV_EEArchitectureFraming::eeRouteVerdictConcern;
  private import DE4SDV_EEArchitectureFraming::eeSafetyClaimOutOfScope;
  private import DE4SDV_EEArchitectureFraming::eeSensorDataOutOfScope;
  private import DE4SDV_EEArchitectureFraming::eeTimingOutOfScope;
  private import DE4SDV_EEArchitectureFraming::eeVerificationEnvironment;
  private import DE4SDV_EEArchitectureFraming::gapEEBenchPlatform;
  private import DE4SDV_EEArchitectureFraming::gapEENetworkInProductLine;
  private import DE4SDV_EEArchitectureFraming::gapEERecordedCommandStream;
  private import DE4SDV_EEArchitecturePhysicalEERealization::gapEEConfigurationNamedByRole;
  private import DE4SDV_EEArchitecturePhysicalSoftwareRealization::gapEESwImplementationOpen;
  private import DE4SDV_EEArchitecturePhysicalSoftwareRealization::gapEESwRuntimeNotSelected;
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  enum def EEVehicleNetworkScenarioIdentity {
    doc /*
     * The operational scenario of a run, by its phase 2 identity, as the
     * retained evidence record names it: zoneRouteNominal is SC-EE-001
     * (driving command through the Ethernet backbone, actuation zone
     * controller and zone CAN FD bus, without a fault); directRouteNominal is
     * SC-EE-002 (driving command over the direct CAN FD link, without a
     * fault); commandFaultOnRoute is SC-EE-003 (one driving command lost,
     * delayed by 300 ms, repeated or corrupted on one link of the active
     * route); linkDownOnRoute is SC-EE-004 (one link of the active route goes
     * down for the rest of the run).
     */
    zoneRouteNominal;
    directRouteNominal;
    commandFaultOnRoute;
    linkDownOnRoute;
  }

  enum def EEVehicleNetworkRouteIdentity {
    doc /*
     * The active route of a run inside the one vehicle-network topology:
     * zoneControllerRoute (central computer network side -> Ethernet backbone
     * -> actuation zone controller -> zone CAN FD bus -> actuation ECU) or
     * directLinkRoute (central computer network side -> direct CAN FD link ->
     * actuation ECU).
     */
    zoneControllerRoute;
    directLinkRoute;
  }

  enum def EEVehicleNetworkEvidenceOutcome {
    doc /*
     * The outcome of evaluating retained evidence against the success
     * criteria of a requirement of INC-EE-001: evidence meeting every clause
     * gives passBoundedVerification; evidence failing a clause gives
     * failObservedBehavior; missing, partial or unjudged run evidence gives
     * inconclusiveMissingEvidence; a run the testbed could not execute gives
     * blockedTargetRuntime; malformed or unreadable evidence gives
     * errorEvidence. passBoundedValidation is reserved for validation, which
     * no case of this slice performs.
     */
    passBoundedVerification;
    passBoundedValidation;
    failObservedBehavior;
    inconclusiveMissingEvidence;
    blockedTargetRuntime;
    errorEvidence;
  }

  calc def MapEEVehicleNetworkEvidenceOutcomeToVerdict {
    in outcome : EEVehicleNetworkEvidenceOutcome;
    return verdict : VerdictKind =
      if outcome == EEVehicleNetworkEvidenceOutcome::passBoundedVerification? VerdictKind::pass
      else if outcome == EEVehicleNetworkEvidenceOutcome::passBoundedValidation? VerdictKind::pass
      else if outcome == EEVehicleNetworkEvidenceOutcome::failObservedBehavior? VerdictKind::fail
      else if outcome == EEVehicleNetworkEvidenceOutcome::errorEvidence? VerdictKind::error
      else VerdictKind::inconclusive;
  }

  item def RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * The retained evidence record schema for one run of the virtual vehicle;
     * every test or analysis case that inspects a run reads this record. It
     * binds EE-CONFIG-001 as configurationIdentity and records receiptSha256
     * matching EE-CONFIG-001's receipt digest, plus modelRevision (the Git
     * commit of DE4SDV evaluated).
     *
     * runIdentity identifies the run; route and scenario name its active
     * route and phase 2 scenario; faultSpecification names either no fault or
     * the single injected fault (loss, 300 ms delay, repetition, corruption
     * or link down), its target link and its simulation-time injection point
     * (after the first valid command and at least 500 ms before run end).
     * networkIdentityRecord binds the startup identity record written before
     * the first command (REQ-EE-010, the startup identity readback decision
     * of 2026-11-29), and independentEngineerIdentity records who checked out
     * the commit, applied the recorded diff and recomputed the configuration
     * SHA-256 digests. recordedCommandStreamIdentity binds the recorded
     * INC-DRIVING-002 driving-command stream to the revision that generated
     * it (gapEERecordedCommandStream). simulationClockSpan records the single
     * virtual-vehicle clock, its step size and whether the Eclipse S-CORE
     * path gives every command to the boundary interface within 50 ms of
     * its issue time (judged-run check). retainedObservations captures every
     * command at boundary take, every route element and actuation arrival
     * indexed by sequence count, plus what the actuation ECU outputs to the
     * vehicle model. claimBoundary states what the record proves and what it
     * excludes. Missing or partial records yield inconclusive, never pass. No
     * record exists yet.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute runIdentity : ScalarValues::String;
    attribute route : EEVehicleNetworkRouteIdentity;
    attribute scenario : EEVehicleNetworkScenarioIdentity;
    attribute faultSpecification : ScalarValues::String;
    attribute networkIdentityRecord : ScalarValues::String;
    attribute independentEngineerIdentity : ScalarValues::String;
    attribute recordedCommandStreamIdentity : ScalarValues::String;
    attribute simulationClockSpan : ScalarValues::String;
    attribute retainedObservations : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  item def RetainedEEVehicleNetworkRealizationInspection {
    doc /*
     * The retained evidence record schema for model, realization and
     * configuration inspection or analysis: used by VC-EE-001 (REQ-EE-001
     * topology inspection of phase 8 realizations and run-set configuration
     * files) and by VC-EE-007 (REQ-EE-007 analysis of phase 8 realizations
     * and software/HAL contracts beside SC-EE-003 fault records). Binds
     * EE-CONFIG-001, receiptSha256, modelRevision, inspectedRealization,
     * inspectorIdentity and claimBoundary. Missing or partial records yield
     * inconclusive, never pass. No record exists yet.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute inspectedRealization : ScalarValues::String;
    attribute inspectorIdentity : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  part def EEVehicleNetworkVerificationBench {
    doc /*
     * The verification bench context for INC-EE-001. System 1 is the
     * configured product EE-CONFIG-001, referenced rather than owned.
     * eeVerifiedNetwork binds the subject of REQ-EE-001 to REQ-EE-010 to the
     * configured product's vehicle-network software realization (which
     * specializes EEVehicleNetworkSystem and pairs with the E/E topology in
     * EE-CONFIG-001). The System 2 test environment is the framing's
     * eeVerificationEnvironment, whose selection and readiness remain open in
     * gapEEVerificationEnvironmentOpen. The bench is not a product selection.
     */
    ref part eeSystem1ConfiguredProduct :> DE4SDV_EEArchitectureVariabilityConfiguration::configuredProduct;
    ref part eeVerifiedNetwork :> DE4SDV_EEArchitectureFraming::eeVehicleNetworkSystem
      = eeSystem1ConfiguredProduct.eeSoftwareRealization;
  }

  part eeVehicleNetworkVerificationBench : EEVehicleNetworkVerificationBench;

  part gapEEVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * Open: the System 2 software testbed for INC-EE-001 is neither chosen
     * nor probed. Continues framing gaps gapEEBenchPlatform and
     * gapEERecordedCommandStream, assumptions asmEESoftwareTestbedStandsIn
     * and asmEEScoreCommandSource, and phase 8 gaps
     * gapEEConfigurationNamedByRole, gapEESwRuntimeNotSelected and
     * gapEESwImplementationOpen. Before any verification run, a readiness
     * probe authorized by the owner must confirm: (1) the chosen virtual E/E
     * testbed host and cost bounds; (2) that the Eclipse S-CORE command path
     * hands DrivingCommandEventPayload into EENetworkGatewayService within
     * 50 ms of issue time; (3) CAN FD and IEEE 1722 transport with single-link
     * fault injection (loss, 300 ms delay, repetition, corruption, link down)
     * on one virtual-vehicle clock; and (4) the concrete recorded command
     * stream and configuration files. No verification case has started and no
     * evidence record exists; slice 10b follows the readiness probe.
     */
  }

  /* ─── Ten verification case definitions (one per requirement REQ-EE-001..010) ─── */

  verification def EEBothRoutesInOneTopologyVerification {
    doc /*
     * Inspection of REQ-EE-001. collectData retains the inspection record of
     * the phase 8 E/E and software realizations and of the configuration
     * files of every run in the run set. processData checks that both routes
     * (through the Ethernet backbone and actuation zone controller, and over
     * the direct CAN FD link) coexist in one topology holding one central
     * computer, two zone controllers, one Ethernet backbone, a CAN bus in
     * each zone and a direct link passing no zone controller. Every clause
     * met gives passBoundedVerification; any discrepancy gives
     * failObservedBehavior; missing or partial records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeBothRoutesInOneTopologyObjective {
      verify reqBothRoutesInOneTopology { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : RetainedEEVehicleNetworkRealizationInspection;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRealizationInspection = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EECommandsOnlyFromSCOREPathVerification {
    doc /*
     * Test of REQ-EE-002. collectData retains the run records of the full run
     * set on both routes (SC-EE-001 to SC-EE-004): commands taken at the
     * boundary interface from the Eclipse S-CORE path and commands arriving
     * at the actuation ECU. processData checks that the run set is judged and
     * that, in every run, every driving command reaching the actuation ECU
     * matches a command taken from the Eclipse S-CORE path at the boundary
     * interface, with none injected directly onto a bus or link. Every clause
     * met gives passBoundedVerification; any foreign command gives
     * failObservedBehavior; missing, partial or unjudged run records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeCommandsOnlyFromSCOREPathObjective {
      verify reqCommandsOnlyFromSCOREPath { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EECommandsOnlyOnTheirRouteVerification {
    doc /*
     * Test of REQ-EE-003. collectData retains the hop-by-hop command records
     * of the full run set on both routes (SC-EE-001 to SC-EE-004).
     * processData checks that the run set is judged and that every driving
     * command in each run traverses only the elements of its configured
     * route: central computer network side, Ethernet backbone, actuation zone
     * controller and actuation zone CAN FD bus on zoneControllerRoute;
     * central computer network side and direct CAN FD link on
     * directLinkRoute; never crossing the inactive route or
     * eeOtherZoneController. Every clause met gives passBoundedVerification;
     * any off-route observation gives failObservedBehavior; missing, partial
     * or unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeCommandsOnlyOnTheirRouteObjective {
      verify reqCommandsOnlyOnTheirRoute { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EEDeliverCommandStreamUnchangedVerification {
    doc /*
     * Test of REQ-EE-004. collectData retains the boundary-take and
     * actuation-arrival command streams for the full run set on both routes
     * (SC-EE-001 to SC-EE-004). processData checks that the run set is judged
     * and that, in every run, the commands arriving at the actuation ECU
     * outside those affected by the injected fault equal the boundary-take
     * stream without the fault-affected commands, each arriving once, in
     * order and with all five parts unchanged. Every clause met gives
     * passBoundedVerification; any loss, duplication, reordering or mutation
     * of an unaffected command gives failObservedBehavior; missing, partial
     * or unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeDeliverCommandStreamUnchangedObjective {
      verify reqDeliverCommandStreamUnchanged { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EECarryEachCommandWithin50MsVerification {
    doc /*
     * Test of REQ-EE-005. collectData retains the fault-free run records on
     * both routes (SC-EE-001 on zoneControllerRoute and SC-EE-002 on
     * directLinkRoute) with simulation timestamps at boundary take and
     * actuation ECU arrival on the virtual-vehicle clock. processData checks
     * that the run set is judged and that every driving command in both
     * fault-free runs reaches the actuation ECU no more than 50 ms of
     * simulation time after boundary take. Every clause met gives
     * passBoundedVerification; any command exceeding 50 ms gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence. Counts on the virtual-vehicle clock only
     * and makes no hardware timing claim.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeCarryEachCommandWithin50MsObjective {
      verify reqCarryEachCommandWithin50Ms { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EEApplyEachValidCommandVerification {
    doc /*
     * Test of REQ-EE-006. collectData retains the arrival command records and
     * actuation output records for the full run set on both routes (SC-EE-001
     * to SC-EE-004). processData checks that the run set is judged and that,
     * in every run, the actuation ECU applies each valid driving command
     * arriving before the stop response starts and no more than 200 ms of
     * simulation time after the preceding valid command (or run start for the
     * first valid command), at its arrival simulation time. Every clause met
     * gives passBoundedVerification; any missed valid command gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeApplyEachValidCommandObjective {
      verify reqApplyEachValidCommand { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EEPassDetectionPartsOnAsTakenVerification {
    doc /*
     * Analysis of REQ-EE-007. collectData retains both the realization and
     * implementation analysis record (RetainedEEVehicleNetworkRealizationInspection)
     * and the retained SC-EE-003 fault-run records on both routes
     * (RetainedEEVehicleNetworkRunEvidence), because testing alone cannot
     * distinguish a recomputed check value over unchanged bytes from the
     * original check value. processData checks that the run set is judged and
     * that every element on both routes (gateway service, zone gateway
     * firmware and local HALs) passes issueTime, sequenceCount and checkValue
     * unchanged as received and computes none anew. Every clause met gives
     * passBoundedVerification; any recomputation or mutation gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eePassDetectionPartsOnAsTakenObjective {
      verify reqPassDetectionPartsOnAsTaken { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = analyze; }
      out item retainedInspection : RetainedEEVehicleNetworkRealizationInspection;
      out item retainedRunEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedInspection : RetainedEEVehicleNetworkRealizationInspection = collectData.retainedInspection;
      in item retainedRunEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedRunEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EEGiveOnlyLastValidCommandVerification {
    doc /*
     * Test of REQ-EE-008. collectData retains the arrival command records and
     * actuation output records for the full run set on both routes (SC-EE-001
     * to SC-EE-004, exercising loss, 300 ms delay, repetition and corruption
     * in SC-EE-003). processData checks that the run set is judged and that,
     * before the stop response starts in every run, the actuation ECU outputs
     * only the steering angle and acceleration of the last valid driving
     * command applied and outputs nothing before the first valid command
     * (never applying an invalid command, a neutral fallback or an invented
     * value). Every clause met gives passBoundedVerification; any unauthorized
     * actuation output gives failObservedBehavior; missing, partial or
     * unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeGiveOnlyLastValidCommandObjective {
      verify reqGiveOnlyLastValidCommand { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EEStopResponseAfter200MsVerification {
    doc /*
     * Test of REQ-EE-009. collectData retains the arrival command records and
     * actuation output records for the full run set on both routes (SC-EE-001
     * to SC-EE-004, including fault runs in SC-EE-003 and link-down runs in
     * SC-EE-004). processData checks that the run set is judged; that in
     * every run where more than 200 ms of simulation time pass with no valid
     * driving command reaching the actuation ECU, the actuation ECU gives the
     * stop response (4 m/s² deceleration within REQ-DRIVING-020 tolerance and
     * last applied steering angle, or 0° when none was applied) starting
     * later than 200 ms and no later than 300 ms after the last valid command
     * (or run start) until run end, applying no command arriving after those
     * 200 ms; and that no run starts the stop response at any other time.
     * Every clause met gives passBoundedVerification; any missed, early, late
     * or unlatched stop response gives failObservedBehavior; missing, partial
     * or unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeStopResponseAfter200MsObjective {
      verify reqStopResponseAfter200Ms { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def EERecordNetworkIdentityVerification {
    doc /*
     * Test of REQ-EE-010. collectData retains the run records and startup
     * network identity records for the full run set on both routes (SC-EE-001
     * to SC-EE-004), together with the independent engineer's checkout, diff
     * application and configuration SHA-256 recomputation. processData checks
     * that every run records its network identity before taking its first
     * driving command (via startup identity readback and local readiness
     * gating); that the recorded route matches the route observed in the run;
     * that the named files match the configuration roles of phase 8; and that
     * independent checkout and hashing reproduce every recorded digest. Every
     * clause met gives passBoundedVerification; any mismatch or late record
     * gives failObservedBehavior; missing or partial records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : EEVehicleNetworkVerificationBench;
    objective eeRecordNetworkIdentityObjective {
      verify reqRecordNetworkIdentity { subject vehicleNetwork = verifiedBench.eeVerifiedNetwork; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedEEVehicleNetworkRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedEEVehicleNetworkRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : EEVehicleNetworkEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : EEVehicleNetworkEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEEVehicleNetworkEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  /* ─── Ten planned verification case usages (all NotStarted) ─── */

  verification <'VC-EE-001'> eeBothRoutesInOneTopologyVerification : EEBothRoutesInOneTopologyVerification {
    doc /*
     * Not started. Method: inspection of phase 8 E/E and software
     * realizations and the configuration files of every run in the run set.
     * Test environment and concrete configuration files: open
     * (gapEEVerificationEnvironmentOpen, gapEEConfigurationNamedByRole).
     */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-002'> eeCommandsOnlyFromSCOREPathVerification : EECommandsOnlyFromSCOREPathVerification {
    doc /*
     * Not started. Scenarios: SC-EE-001 (zoneRouteNominal), SC-EE-002
     * (directRouteNominal), SC-EE-003 (commandFaultOnRoute) and SC-EE-004
     * (linkDownOnRoute) across zoneControllerRoute and directLinkRoute. Test
     * environment: open (gapEEVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-003'> eeCommandsOnlyOnTheirRouteVerification : EECommandsOnlyOnTheirRouteVerification {
    doc /*
     * Not started. Scenarios: SC-EE-001 (zoneRouteNominal), SC-EE-002
     * (directRouteNominal), SC-EE-003 (commandFaultOnRoute) and SC-EE-004
     * (linkDownOnRoute) across zoneControllerRoute and directLinkRoute. Test
     * environment: open (gapEEVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-004'> eeDeliverCommandStreamUnchangedVerification : EEDeliverCommandStreamUnchangedVerification {
    doc /*
     * Not started. Scenarios: SC-EE-001 (zoneRouteNominal), SC-EE-002
     * (directRouteNominal), SC-EE-003 (commandFaultOnRoute) and SC-EE-004
     * (linkDownOnRoute) across zoneControllerRoute and directLinkRoute. Test
     * environment: open (gapEEVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-005'> eeCarryEachCommandWithin50MsVerification : EECarryEachCommandWithin50MsVerification {
    doc /*
     * Not started. Scenarios: SC-EE-001 (zoneRouteNominal on
     * zoneControllerRoute) and SC-EE-002 (directRouteNominal on
     * directLinkRoute), fault-free runs only. Test environment: open
     * (gapEEVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-006'> eeApplyEachValidCommandVerification : EEApplyEachValidCommandVerification {
    doc /*
     * Not started. Scenarios: SC-EE-001 (zoneRouteNominal), SC-EE-002
     * (directRouteNominal), SC-EE-003 (commandFaultOnRoute) and SC-EE-004
     * (linkDownOnRoute) across zoneControllerRoute and directLinkRoute. Test
     * environment: open (gapEEVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-007'> eePassDetectionPartsOnAsTakenVerification : EEPassDetectionPartsOnAsTakenVerification {
    doc /*
     * Not started. Method: analysis of phase 8 E/E and software realizations
     * together with retained SC-EE-003 (commandFaultOnRoute) run records
     * across zoneControllerRoute and directLinkRoute. Test environment and
     * runnable code: open (gapEEVerificationEnvironmentOpen,
     * gapEESwImplementationOpen).
     */
    @VerificationMethod{ kind = analyze; }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-008'> eeGiveOnlyLastValidCommandVerification : EEGiveOnlyLastValidCommandVerification {
    doc /*
     * Not started. Scenarios: SC-EE-001 (zoneRouteNominal), SC-EE-002
     * (directRouteNominal), SC-EE-003 (commandFaultOnRoute) and SC-EE-004
     * (linkDownOnRoute) across zoneControllerRoute and directLinkRoute. Test
     * environment: open (gapEEVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-009'> eeStopResponseAfter200MsVerification : EEStopResponseAfter200MsVerification {
    doc /*
     * Not started. Scenarios: SC-EE-001 (zoneRouteNominal), SC-EE-002
     * (directRouteNominal), SC-EE-003 (commandFaultOnRoute) and SC-EE-004
     * (linkDownOnRoute) across zoneControllerRoute and directLinkRoute. Test
     * environment: open (gapEEVerificationEnvironmentOpen).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-010'> eeRecordNetworkIdentityVerification : EERecordNetworkIdentityVerification {
    doc /*
     * Not started. Scenarios: SC-EE-001 (zoneRouteNominal), SC-EE-002
     * (directRouteNominal), SC-EE-003 (commandFaultOnRoute) and SC-EE-004
     * (linkDownOnRoute) across zoneControllerRoute and directLinkRoute. Test
     * environment and configuration files: open
     * (gapEEVerificationEnvironmentOpen, gapEEConfigurationNamedByRole).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  /* ─── System 2 verification performer and environment gap links ─── */

  part eeVehicleNetworkVerificationSystem {
    doc /*
     * The System 2 verification performer for INC-EE-001, corresponding to
     * the framing's eeVerificationEnvironment, whose testbed selection and
     * readiness remain open in gapEEVerificationEnvironmentOpen.
     */
    perform eeBothRoutesInOneTopologyVerification;
    perform eeCommandsOnlyFromSCOREPathVerification;
    perform eeCommandsOnlyOnTheirRouteVerification;
    perform eeDeliverCommandStreamUnchangedVerification;
    perform eeCarryEachCommandWithin50MsVerification;
    perform eeApplyEachValidCommandVerification;
    perform eePassDetectionPartsOnAsTakenVerification;
    perform eeGiveOnlyLastValidCommandVerification;
    perform eeStopResponseAfter200MsVerification;
    perform eeRecordNetworkIdentityVerification;
  }

  dependency eeVerificationSystemIsVerificationEnvironment
    from eeVehicleNetworkVerificationSystem to eeVerificationEnvironment;
  dependency eeEnvironmentGapOnVerificationSystem
    from gapEEVerificationEnvironmentOpen to eeVehicleNetworkVerificationSystem;
  dependency eeEnvironmentGapContinuesBenchPlatform
    from gapEEVerificationEnvironmentOpen to gapEEBenchPlatform;
  dependency eeEnvironmentGapContinuesRecordedStream
    from gapEEVerificationEnvironmentOpen to gapEERecordedCommandStream;
  dependency eeEnvironmentGapContinuesTestbedAssumption
    from gapEEVerificationEnvironmentOpen to asmEESoftwareTestbedStandsIn;
  dependency eeEnvironmentGapContinuesScoreSourceAssumption
    from gapEEVerificationEnvironmentOpen to asmEEScoreCommandSource;
  dependency eeEnvironmentGapContinuesConfigByRole
    from gapEEVerificationEnvironmentOpen to gapEEConfigurationNamedByRole;
  dependency eeEnvironmentGapContinuesSwRuntime
    from gapEEVerificationEnvironmentOpen to gapEESwRuntimeNotSelected;
  dependency eeEnvironmentGapContinuesSwImplementation
    from gapEEVerificationEnvironmentOpen to gapEESwImplementationOpen;

  /* ─── Assurance claims, arguments and counter-claims (before execution) ─── */

  requirement def EEArchitectureClaim :> AssuranceClaim;

  requirement def EEArchitectureArgument :> AssuranceArgument;

  requirement def EEArchitectureCounterClaim :> AssuranceCounterClaim;

  requirement eeTopologyStructureClaim : EEArchitectureClaim {
    doc /*
     * Answers eeTopologyStructureConcern for EE-CONFIG-001. Both routes
     * (through the Ethernet backbone and actuation zone controller, and over
     * the direct CAN FD link) coexist in one topology holding one central
     * computer, two zone controllers, one Ethernet backbone, a CAN bus in
     * each zone and a direct link passing no zone controller, across the
     * phase 8 realizations and every run configuration (REQ-EE-001). A claim
     * to be proven: no case has started.
     */
    subject claimSubject : EEVehicleNetworkVerificationBench;
    require constraint {
      doc /*
       * Requires the retained inspection record cited by its argument, bound
       * to EE-CONFIG-001 and its receipt; excludes a second topology, E/E
       * variability across members and hardware wiring effects.
       */
    }
  }

  requirement eeCommandRouteExchangeClaim : EEArchitectureClaim {
    doc /*
     * Answers eeCommandRouteExchangeConcern for EE-CONFIG-001 on the virtual
     * vehicle. Across every judged run of the run set on both routes, driving
     * commands enter only from the Eclipse S-CORE path (REQ-EE-002), traverse
     * only the elements of the active route (REQ-EE-003), arrive once, in
     * order and unchanged when unaffected by faults (REQ-EE-004), and arrive
     * within 50 ms of virtual-vehicle simulation time in fault-free runs
     * (REQ-EE-005). A claim to be proven: no case has started.
     */
    subject claimSubject : EEVehicleNetworkVerificationBench;
    require constraint {
      doc /*
       * Requires the retained judged run records cited by its argument, bound
       * to EE-CONFIG-001 and its receipt; excludes hardware timing budgets,
       * competing network load and traffic shaping.
       */
    }
  }

  requirement eeCommandItemClaim : EEArchitectureClaim {
    doc /*
     * Answers eeCommandItemConcern for EE-CONFIG-001. Every element on both
     * routes passes issueTime, sequenceCount and checkValue unchanged as
     * received and computes no detection part anew (REQ-EE-007). A claim to
     * be proven: no case has started.
     */
    subject claimSubject : EEVehicleNetworkVerificationBench;
    require constraint {
      doc /*
       * Requires both the realization/code analysis record and the retained
       * SC-EE-003 fault-run records cited by its argument, bound to
       * EE-CONFIG-001 and its receipt; excludes cryptographic link protection
       * and freedom-from-interference claims.
       */
    }
  }

  requirement eeNetworkFaultResponseClaim : EEArchitectureClaim {
    doc /*
     * Answers eeNetworkFaultResponseConcern for EE-CONFIG-001 on the virtual
     * vehicle. Across every judged run of the run set on both routes, the
     * actuation ECU applies each valid driving command before the stop
     * response starts (REQ-EE-006), outputs only the last applied valid
     * command and never an invalid command before the stop response
     * (REQ-EE-008), and latches the 4 m/s² stop response within (200 ms,
     * 300 ms] of virtual-vehicle simulation time once more than 200 ms pass
     * without a valid command (REQ-EE-009). A claim to be proven: no case has
     * started.
     */
    subject claimSubject : EEVehicleNetworkVerificationBench;
    require constraint {
      doc /*
       * Requires the retained judged run records cited by its argument, bound
       * to EE-CONFIG-001 and its receipt; excludes closed-loop driving
       * simulation, sensor feedback from CAN and any safety argument.
       */
    }
  }

  requirement eeRouteVerdictClaim : EEArchitectureClaim {
    doc /*
     * Answers eeRouteVerdictConcern for EE-CONFIG-001 on the virtual vehicle.
     * Each of REQ-EE-001 to REQ-EE-010 yields an explicit pass or fail
     * verdict on each route, bound to the route, topology, startup network
     * identity (REQ-EE-010), recorded command stream revision, model revision
     * and EE-CONFIG-001 with its receipt, supporting the lifecycle admission
     * decision. A fail stays a recorded result. A claim to be proven: no case
     * has started.
     */
    subject claimSubject : EEVehicleNetworkVerificationBench;
    require constraint {
      doc /*
       * Requires the retained run and inspection records cited by its
       * argument, bound to EE-CONFIG-001 and its receipt; excludes a run in
       * which commands merely arrive without criterion verdicts, hardware
       * timing claims and product-line member admission.
       */
    }
  }

  requirement eeTopologyStructureArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-001 from VC-EE-001's retained realization and
     * configuration inspection record; holds once VC-EE-001 yields pass,
     * fails on fail, and stays open on inconclusive or error.
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCommandRouteExchangeArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-002 to REQ-EE-005 from VC-EE-002 to VC-EE-005's retained
     * judged run records across both routes; holds once all four cases yield
     * pass, fails on any fail, and stays open on inconclusive or error.
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCommandItemArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-007 from VC-EE-007's realization analysis and retained
     * SC-EE-003 fault-run records across both routes; holds once VC-EE-007
     * yields pass, fails on fail, and stays open on inconclusive or error.
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeNetworkFaultResponseArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-006, REQ-EE-008 and REQ-EE-009 from VC-EE-006, VC-EE-008
     * and VC-EE-009's retained judged run records across both routes; holds
     * once all three cases yield pass, fails on any fail, and stays open on
     * inconclusive or error.
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeRouteVerdictArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-001 to REQ-EE-010 from VC-EE-001 to VC-EE-010's retained
     * inspection, analysis and judged run records across both routes; holds
     * once every cited case yields pass, fails on any fail, and stays open on
     * inconclusive or error.
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCounterClaimRunThatArrivesIsNoVerdict : EEArchitectureCounterClaim {
    doc /*
     * A run in which commands arrive is not an answer: every requirement of
     * INC-EE-001 requires an explicit pass or fail verdict on each route
     * against its pre-agreed criteria (eeArchitectureQuestion).
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCounterClaimSoftwareTestbedOnlyNoTiming : EEArchitectureCounterClaim {
    doc /*
     * A software testbed stands in for the vehicle network in function only;
     * every measured interval counts on the virtual-vehicle clock and holds
     * for that testbed alone (asmEESoftwareTestbedStandsIn).
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCounterClaimNoHardwareEffectsOrTimingBudget : EEArchitectureCounterClaim {
    doc /*
     * No hardware timing budget, latency or jitter guarantee, clock
     * synchronization, physical-layer CAN bit timing or microcontroller
     * timing claim follows from any case (eeTimingOutOfScope).
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCounterClaimNoSafetyOrCompliance : EEArchitectureCounterClaim {
    doc /*
     * No safety argument, freedom-from-interference claim, compliance claim,
     * type-approval claim or certification claim follows from any case
     * (eeSafetyClaimOutOfScope).
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCounterClaimNoSensorDataOrClosedLoop : EEArchitectureCounterClaim {
    doc /*
     * No CAN sensor feedback (such as vehicle speed) to the central computer
     * and no closed-loop simulator feedback through the vehicle network are
     * tested in INC-EE-001 (eeSensorDataOutOfScope).
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCounterClaimNoMemberProductOrAdmission : EEArchitectureCounterClaim {
    doc /*
     * EE-CONFIG-001 is no member product; even passing verdicts do not admit
     * the reference vehicle network into the governed product-line scope
     * without the phase 11 lifecycle decision (gapEENetworkInProductLine).
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCounterClaimRecordedStreamUnbound : EEArchitectureCounterClaim {
    doc /*
     * No recorded command stream recording or revision binding is selected
     * yet, so no run set can be judged until this gap is resolved
     * (gapEERecordedCommandStream).
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  requirement eeCounterClaimEnvironmentOpenNoVerdict : EEArchitectureCounterClaim {
    doc /*
     * No case has started, no evidence record exists, and the System 2
     * software testbed has not been selected or probed; every claim in this
     * slice remains to be proven (gapEEVerificationEnvironmentOpen).
     */
    subject bench : EEVehicleNetworkVerificationBench;
  }

  dependency eeClaimSupportedByTopologyStructureArgument
    from eeTopologyStructureArgument to eeTopologyStructureClaim;
  dependency eeClaimSupportedByCommandRouteExchangeArgument
    from eeCommandRouteExchangeArgument to eeCommandRouteExchangeClaim;
  dependency eeClaimSupportedByCommandItemArgument
    from eeCommandItemArgument to eeCommandItemClaim;
  dependency eeClaimSupportedByNetworkFaultResponseArgument
    from eeNetworkFaultResponseArgument to eeNetworkFaultResponseClaim;
  dependency eeClaimSupportedByRouteVerdictArgument
    from eeRouteVerdictArgument to eeRouteVerdictClaim;

  dependency eeTopologyStructureArgumentCitesCases
    from eeTopologyStructureArgument
    to eeBothRoutesInOneTopologyVerification;
  dependency eeCommandRouteExchangeArgumentCitesCases
    from eeCommandRouteExchangeArgument
    to eeCommandsOnlyFromSCOREPathVerification,
      eeCommandsOnlyOnTheirRouteVerification,
      eeDeliverCommandStreamUnchangedVerification,
      eeCarryEachCommandWithin50MsVerification;
  dependency eeCommandItemArgumentCitesCases
    from eeCommandItemArgument
    to eePassDetectionPartsOnAsTakenVerification;
  dependency eeNetworkFaultResponseArgumentCitesCases
    from eeNetworkFaultResponseArgument
    to eeApplyEachValidCommandVerification,
      eeGiveOnlyLastValidCommandVerification,
      eeStopResponseAfter200MsVerification;
  dependency eeRouteVerdictArgumentCitesCases
    from eeRouteVerdictArgument
    to eeBothRoutesInOneTopologyVerification,
      eeCommandsOnlyFromSCOREPathVerification,
      eeCommandsOnlyOnTheirRouteVerification,
      eeDeliverCommandStreamUnchangedVerification,
      eeCarryEachCommandWithin50MsVerification,
      eeApplyEachValidCommandVerification,
      eePassDetectionPartsOnAsTakenVerification,
      eeGiveOnlyLastValidCommandVerification,
      eeStopResponseAfter200MsVerification,
      eeRecordNetworkIdentityVerification;

  dependency eeCounterClaimRunThatArrivesIsNoVerdictBoundTo
    from eeCounterClaimRunThatArrivesIsNoVerdict to eeArchitectureQuestion;
  dependency eeCounterClaimSoftwareTestbedOnlyNoTimingBoundTo
    from eeCounterClaimSoftwareTestbedOnlyNoTiming to asmEESoftwareTestbedStandsIn;
  dependency eeCounterClaimNoHardwareEffectsOrTimingBudgetBoundTo
    from eeCounterClaimNoHardwareEffectsOrTimingBudget to eeTimingOutOfScope;
  dependency eeCounterClaimNoSafetyOrComplianceBoundTo
    from eeCounterClaimNoSafetyOrCompliance to eeSafetyClaimOutOfScope;
  dependency eeCounterClaimNoSensorDataOrClosedLoopBoundTo
    from eeCounterClaimNoSensorDataOrClosedLoop to eeSensorDataOutOfScope;
  dependency eeCounterClaimNoMemberProductOrAdmissionBoundTo
    from eeCounterClaimNoMemberProductOrAdmission to gapEENetworkInProductLine;
  dependency eeCounterClaimRecordedStreamUnboundBoundTo
    from eeCounterClaimRecordedStreamUnbound to gapEERecordedCommandStream;
  dependency eeCounterClaimEnvironmentOpenNoVerdictBoundTo
    from eeCounterClaimEnvironmentOpenNoVerdict to gapEEVerificationEnvironmentOpen;

  /* ─── Phase 10 argumentation assurance view ─── */

  view eeArchitectureAssuranceView {
    viewpoint eeArchitectureAssuranceViewpoint : ArgumentationAssuranceViewpoint {
      frame eeRouteVerdictConcern;
    }
    doc /*
     * The assurance structure of INC-EE-001 before execution: five claims,
     * five supporting arguments citing the ten planned verification cases
     * (VC-EE-001 to VC-EE-010), both evidence record schemas, the
     * verification bench, the open verification-environment gap, and eight
     * counter-claims bound to the framing non-claims and open gaps. Frames
     * the phase 1 concern eeRouteVerdictConcern in its own domain.
     */
    expose eeTopologyStructureClaim;
    expose eeCommandRouteExchangeClaim;
    expose eeCommandItemClaim;
    expose eeNetworkFaultResponseClaim;
    expose eeRouteVerdictClaim;
    expose eeTopologyStructureArgument;
    expose eeCommandRouteExchangeArgument;
    expose eeCommandItemArgument;
    expose eeNetworkFaultResponseArgument;
    expose eeRouteVerdictArgument;
    expose eeCounterClaimRunThatArrivesIsNoVerdict;
    expose eeCounterClaimSoftwareTestbedOnlyNoTiming;
    expose eeCounterClaimNoHardwareEffectsOrTimingBudget;
    expose eeCounterClaimNoSafetyOrCompliance;
    expose eeCounterClaimNoSensorDataOrClosedLoop;
    expose eeCounterClaimNoMemberProductOrAdmission;
    expose eeCounterClaimRecordedStreamUnbound;
    expose eeCounterClaimEnvironmentOpenNoVerdict;
    expose eeBothRoutesInOneTopologyVerification;
    expose eeCommandsOnlyFromSCOREPathVerification;
    expose eeCommandsOnlyOnTheirRouteVerification;
    expose eeDeliverCommandStreamUnchangedVerification;
    expose eeCarryEachCommandWithin50MsVerification;
    expose eeApplyEachValidCommandVerification;
    expose eePassDetectionPartsOnAsTakenVerification;
    expose eeGiveOnlyLastValidCommandVerification;
    expose eeStopResponseAfter200MsVerification;
    expose eeRecordNetworkIdentityVerification;
    expose RetainedEEVehicleNetworkRunEvidence;
    expose RetainedEEVehicleNetworkRealizationInspection;
    expose EEVehicleNetworkVerificationBench;
    expose gapEEVerificationEnvironmentOpen;
    expose eeArchitectureQuestion;
    expose asmEESoftwareTestbedStandsIn;
    expose eeTimingOutOfScope;
    expose eeSafetyClaimOutOfScope;
    expose eeSensorDataOutOfScope;
    expose gapEENetworkInProductLine;
    expose gapEERecordedCommandStream;
    expose eeClaimSupportedByTopologyStructureArgument;
    expose eeClaimSupportedByCommandRouteExchangeArgument;
    expose eeClaimSupportedByCommandItemArgument;
    expose eeClaimSupportedByNetworkFaultResponseArgument;
    expose eeClaimSupportedByRouteVerdictArgument;
    expose eeTopologyStructureArgumentCitesCases;
    expose eeCommandRouteExchangeArgumentCitesCases;
    expose eeCommandItemArgumentCitesCases;
    expose eeNetworkFaultResponseArgumentCitesCases;
    expose eeRouteVerdictArgumentCitesCases;
    expose eeCounterClaimRunThatArrivesIsNoVerdictBoundTo;
    expose eeCounterClaimSoftwareTestbedOnlyNoTimingBoundTo;
    expose eeCounterClaimNoHardwareEffectsOrTimingBudgetBoundTo;
    expose eeCounterClaimNoSafetyOrComplianceBoundTo;
    expose eeCounterClaimNoSensorDataOrClosedLoopBoundTo;
    expose eeCounterClaimNoMemberProductOrAdmissionBoundTo;
    expose eeCounterClaimRecordedStreamUnboundBoundTo;
    expose eeCounterClaimEnvironmentOpenNoVerdictBoundTo;
    attribute maxCompartmentEntries = 0;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}

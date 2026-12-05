/*
 * DE4SDV E/E architecture verification and evidence model slice.
 *
 * INC-EE-001, phase 10 (slices 10a and 10b): the ten verification cases
 * (VC-EE-001 to VC-EE-010), the System 2 virtual-vehicle deployment topology
 * (eeBenchRuntimeTopology), the nineteen retained evidence records of judged
 * campaign EE-S2-20261129 (EVID-EE-001 to EVID-EE-019) at merged commit
 * 95d63671, and the bounded assurance structure for EE-CONFIG-001 (phase 9).
 *
 * - VC-EE-001 (inspect): inspects the phase 8 E/E and software realizations
 *   and the run-set configuration files for REQ-EE-001 (EVID-EE-018).
 * - VC-EE-002 to VC-EE-006 and VC-EE-008 to VC-EE-010 (test): eight test
 *   cases reading the 17 retained run records of SC-EE-001 to SC-EE-004 across
 *   all active links of both routes (EVID-EE-001 to EVID-EE-017).
 * - VC-EE-007 (analyze): analyzes the phase 8 realizations, C++20 transit
 *   sources and the 12 retained SC-EE-003 fault runs on both routes
 *   (EVID-EE-019 and the SC-EE-003 run records).
 *
 * All ten verification cases yield passBoundedVerification (verdict pass)
 * under the unmodified 95d63671 evaluators with require_full_run_set=true,
 * after an independent verification audit of raw logs, transit code and clean
 * checkout hash reproduction; all ten requirements of
 * DE4SDV_EEArchitectureNeedsRequirements carry VVStatus::Completed (process
 * status, never compliance or admission). Validation of the three stakeholder
 * needs stays planned in phase 4 (SC-EE-005 to SC-EE-007); this slice adds no
 * validation case. Disposition of all open gaps and any product-line admission
 * decision stay in phase 11.
 *
 * This slice makes bounded virtual-vehicle verification claims for
 * EE-CONFIG-001 on the 50-command INC-DRIVING-002 S1 slice only. It makes no
 * operational validation, vxedge vehicle-up launch, hardware timing-budget,
 * clock-synchronization, closed-loop driving, CAN sensor feedback, safety,
 * freedom-from-interference, compliance, certification or member-product
 * admission claim.
 */
package DE4SDV_EEArchitectureVerificationEvidence {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_AssuranceVocabulary::*;
  private import DE4SDV_EEArchitectureNeedsRequirements::*;
  private import DE4SDV_DriverAssistanceVerificationEvidence::slowerAt30FirstRunEvidence;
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
  private import DE4SDV_EEArchitecturePhysicalEERealization::eeVehicleNetworkPhysicalSystem;
  private import DE4SDV_EEArchitecturePhysicalEERealization::gapEEConfigurationNamedByRole;
  private import DE4SDV_EEArchitecturePhysicalSoftwareRealization::gapEESwImplementationOpen;
  private import DE4SDV_EEArchitecturePhysicalSoftwareRealization::gapEESwRuntimeNotSelected;
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  enum def EEVehicleNetworkScenarioIdentity {
    doc /*
     * The operational scenario of a run, by its phase 2 identity, as named in
     * the retained evidence record. zoneRouteNominal is SC-EE-001: driving
     * command through the Ethernet backbone, actuation zone controller and
     * zone CAN FD bus, without a fault. directRouteNominal is SC-EE-002:
     * driving command over the direct CAN FD link, without a fault.
     * commandFaultOnRoute is SC-EE-003: one driving command lost, delayed by
     * 300 ms, repeated or corrupted on one active-route link. linkDownOnRoute
     * is SC-EE-004: one link of the active route goes down for the rest of
     * the run.
     */
    zoneRouteNominal;
    directRouteNominal;
    commandFaultOnRoute;
    linkDownOnRoute;
  }

  enum def EEVehicleNetworkRouteIdentity {
    doc /*
     * The active route of a run inside the one vehicle-network topology.
     * zoneControllerRoute: central computer network side -> Ethernet backbone
     * -> actuation zone controller -> zone CAN FD bus -> actuation ECU.
     * directLinkRoute: central computer network side -> direct CAN FD link ->
     * actuation ECU.
     */
    zoneControllerRoute;
    directLinkRoute;
  }

  enum def EEVehicleNetworkEvidenceOutcome {
    doc /*
     * The outcome of evaluating retained evidence against the success
     * criteria of an INC-EE-001 requirement. Evidence meeting every clause
     * gives passBoundedVerification, and evidence failing a clause gives
     * failObservedBehavior. Missing, partial or unjudged run evidence gives
     * inconclusiveMissingEvidence. A run the testbed could not execute gives
     * blockedTargetRuntime, and malformed or unreadable evidence gives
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
     * route and phase 2 scenario. faultSpecification names either no fault or
     * the single injected fault (loss, 300 ms delay, repetition, corruption
     * or link down). For an injected fault, it names the target link and
     * simulation-time injection point. That injection point lies after the
     * first valid command and at least 500 ms before run end.
     * networkIdentityRecord binds the startup identity record written before
     * the first command (REQ-EE-010, startup identity readback decision of
     * 2026-11-29). independentEngineerIdentity records who checked out the
     * commit, applied the recorded diff and recomputed the configuration
     * SHA-256 digests. recordedCommandStreamIdentity binds the recorded
     * INC-DRIVING-002 driving-command stream to the revision that generated
     * it (gapEERecordedCommandStream). simulationClockSpan records the single
     * virtual-vehicle clock and its step size. It also records the judged-run
     * check: whether the Eclipse S-CORE path gives every command to the
     * boundary interface within 50 ms of issue time. retainedObservations
     * captures every command at boundary take, every route element and
     * actuation arrival, indexed by sequence count. It also captures what the
     * actuation ECU outputs to the vehicle model. claimBoundary states what
     * the record proves and what it excludes. Missing or partial records
     * yield inconclusive, never pass. No Retained instances EVID-EE-001 to
     * EVID-EE-017 record campaign EE-S2-20261129.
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
     * configuration inspection or analysis. VC-EE-001 uses it for REQ-EE-001
     * topology inspection of phase 8 realizations and run-set configuration
     * files. VC-EE-007 uses it for REQ-EE-007 analysis of phase 8
     * realizations and software/HAL contracts beside SC-EE-003 fault records.
     * Binds EE-CONFIG-001, receiptSha256, modelRevision, inspectedRealization,
     * inspectorIdentity and claimBoundary. Missing or partial records yield
     * inconclusive, never pass. Retained instances EVID-EE-018 and EVID-EE-019
     * record the independent inspection and analysis for campaign EE-S2-20261129.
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
     * configured product's vehicle-network software realization. That
     * realization specializes EEVehicleNetworkSystem and pairs with the E/E
     * topology in EE-CONFIG-001. The System 2 test environment is the
     * framing's eeVerificationEnvironment, realized by eeBenchRuntimeTopology
     * and executed in campaign EE-S2-20261129. Residual launch and
     * branch-coverage notes remain in gapEEVerificationEnvironmentOpen for
     * phase 11 disposition. The bench is not a product selection.
     */
    ref part eeSystem1ConfiguredProduct :> DE4SDV_EEArchitectureVariabilityConfiguration::configuredProduct;
    ref part eeVerifiedNetwork :> DE4SDV_EEArchitectureFraming::eeVehicleNetworkSystem
      = eeSystem1ConfiguredProduct.eeSoftwareRealization;
  }

  part eeVehicleNetworkVerificationBench : EEVehicleNetworkVerificationBench;

  item gapEEVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * Recorded after campaign EE-S2-20261129 at merged commit 95d63671. The
     * System 2 virtual-vehicle bench realized eeBenchRuntimeTopology and
     * passed generate_ee_bench_artifacts.py --verify with zero committed
     * YAML/JSON copies. It passed vxedge 0.30.0 manifest validate (exit 0)
     * and built and tested all four C++20 S-CORE node binaries under -c opt.
     * It executed all 17 runs of the complete Phase 5 run set across all
     * three active links. Under independent V&V audit, VC-EE-001 to VC-EE-010
     * yielded passBoundedVerification (pass), retained as EVID-EE-001 to
     * EVID-EE-019.
     *
     * Four residual bounded-verification limits stay open for phase 11
     * disposition. First, live execution launched the four containers
     * directly via rootless podman run with host veth/vxcan wire-taps rather
     * than vxedge vehicle up. Second, CommandDropReason::kDelay and the 0-deg
     * fallback with zero prior valid commands are verified by C++20 unit
     * tests rather than live traffic. Third, virtual-vehicle simulation time
     * relies on the single host monotonic clock. Fourth, only the 50-command
     * S1 slice ran. Continues framing gaps gapEEBenchPlatform and
     * gapEERecordedCommandStream, assumptions asmEESoftwareTestbedStandsIn
     * and asmEEScoreCommandSource, and phase 8 gaps
     * gapEEConfigurationNamedByRole, gapEESwRuntimeNotSelected and
     * gapEESwImplementationOpen until phase 11 records formal dispositions.
     *
     * At the baseline decision: deferred to a later increment. Residual
     * System 2 bench limits belong to a follow-up productive E/E simulation
     * increment. They include vxedge vehicle up orchestration, live kDelay
     * and zero-prior-command fallback coverage, Ethernet timing/jitter/TSN,
     * competing-load simulation, and multi-slice or closed-loop driving.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  /* ─── Retained Phase 10b evidence records (campaign EE-S2-20261129) ─── */

  item eeZoneNominalRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-001. Retained run evidence record for zone_nominal_sc001
     * (SC-EE-001, zoneControllerRoute, fault none on none) from judged campaign
     * EE-S2-20261129 at merged commit 95d63671. Complete record; raw archive
     * SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_nominal_sc001";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::zoneRouteNominal;
    attribute :>> faultSpecification = "none (fault-free nominal run)";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2001 recordedSimS=1515.802865 firstTakeSimS=1515.947786 leadMs=144.921 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 7.996/8.426/9.123 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=50 accepted=50 rejected=0 dropReasons={\"none\": 50} fifoOrder=true netCarriageMinMedMaxMs=1.068/1.894/2.431 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/50,zcan:50/50,dcan:0/0 stopLatched=false";
    attribute :>> claimBoundary = "Run zone_nominal_sc001 (SC-EE-001 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeDirectNominalRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-002. Retained run evidence record for direct_nominal_sc002
     * (SC-EE-002, directLinkRoute, fault none on none) from judged campaign
     * EE-S2-20261129 at merged commit 95d63671. Complete record; raw archive
     * SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "direct_nominal_sc002";
    attribute :>> route = EEVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::directRouteNominal;
    attribute :>> faultSpecification = "none (fault-free nominal run)";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute nonce=2002 recordedSimS=1515.803865 firstTakeSimS=1515.94778 leadMs=143.915 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 8.278/8.772/9.42 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=50 accepted=50 rejected=0 dropReasons={\"none\": 50} fifoOrder=true netCarriageMinMedMaxMs=0.472/1.098/1.549 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:0/0,zcan:0/0,dcan:50/50 stopLatched=false";
    attribute :>> claimBoundary = "Run direct_nominal_sc002 (SC-EE-002 on directLinkRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneBackboneLossRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-003. Retained run evidence record for
     * zone_backbone_fault_loss_sc003 (SC-EE-003, zoneControllerRoute, fault
     * loss on eeEthernetBackbone) from judged campaign EE-S2-20261129 at merged
     * commit 95d63671. Complete record; raw archive SHA-256 checksums are
     * retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_backbone_fault_loss_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "loss on eeEthernetBackbone injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2003 recordedSimS=1515.803118 firstTakeSimS=1515.948178 leadMs=145.06 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 7.679/8.278/8.954 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=49 accepted=10 rejected=39 dropReasons={\"after_stop_response\": 38, \"loss\": 1, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.911/1.713/2.794 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/49,zcan:49/49,dcan:0/0 stopLatched=true at +200.974 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run zone_backbone_fault_loss_sc003 (SC-EE-003 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneBackboneDelayRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-004. Retained run evidence record for
     * zone_backbone_fault_delay_300ms_sc003 (SC-EE-003, zoneControllerRoute,
     * fault delay_300ms on eeEthernetBackbone) from judged campaign
     * EE-S2-20261129 at merged commit 95d63671. Complete record; raw archive
     * SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_backbone_fault_delay_300ms_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "delay_300ms on eeEthernetBackbone injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2004 recordedSimS=1515.802894 firstTakeSimS=1515.948134 leadMs=145.24 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 8.576/9.07/9.665 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=50 accepted=10 rejected=40 dropReasons={\"after_stop_response\": 40, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=1.155/2.208/301.843 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/50,zcan:50/50,dcan:0/0 stopLatched=true at +200.889 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run zone_backbone_fault_delay_300ms_sc003 (SC-EE-003 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneBackboneRepetitionRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-005. Retained run evidence record for
     * zone_backbone_fault_repetition_sc003 (SC-EE-003, zoneControllerRoute,
     * fault repetition on eeEthernetBackbone) from judged campaign
     * EE-S2-20261129 at merged commit 95d63671. Complete record; raw archive
     * SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_backbone_fault_repetition_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "repetition on eeEthernetBackbone injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2005 recordedSimS=1515.803459 firstTakeSimS=1515.947219 leadMs=143.76 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 7.678/8.245/8.737 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=51 accepted=50 rejected=1 dropReasons={\"none\": 50, \"repetition\": 1} fifoOrder=true netCarriageMinMedMaxMs=0.753/1.642/7.43 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/51,zcan:51/51,dcan:0/0 stopLatched=false";
    attribute :>> claimBoundary = "Run zone_backbone_fault_repetition_sc003 (SC-EE-003 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneBackboneCorruptionRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-006. Retained run evidence record for
     * zone_backbone_fault_corruption_sc003 (SC-EE-003, zoneControllerRoute,
     * fault corruption on eeEthernetBackbone) from judged campaign
     * EE-S2-20261129 at merged commit 95d63671. Complete record; raw archive
     * SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_backbone_fault_corruption_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "corruption on eeEthernetBackbone injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2006 recordedSimS=1515.802986 firstTakeSimS=1515.948804 leadMs=145.818 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 8.654/9.219/9.908 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=50 accepted=10 rejected=40 dropReasons={\"after_stop_response\": 39, \"corruption\": 1, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.85/1.908/2.825 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/50,zcan:50/50,dcan:0/0 stopLatched=true at +200.108 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run zone_backbone_fault_corruption_sc003 (SC-EE-003 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneBackboneLinkDownRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-007. Retained run evidence record for
     * zone_backbone_link_down_sc004 (SC-EE-004, zoneControllerRoute, fault
     * link_down on eeEthernetBackbone) from judged campaign EE-S2-20261129 at
     * merged commit 95d63671. Complete record; raw archive SHA-256 checksums
     * are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_backbone_link_down_sc004";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::linkDownOnRoute;
    attribute :>> faultSpecification = "link_down on eeEthernetBackbone injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2007 recordedSimS=1515.803925 firstTakeSimS=1515.949073 leadMs=145.148 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 8.639/9.137/9.802 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=10 accepted=10 rejected=0 dropReasons={\"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=1.157/2.24/2.785 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/10,zcan:10/10,dcan:0/0 stopLatched=true at +200.134 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run zone_backbone_link_down_sc004 (SC-EE-004 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneCanLossRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-008. Retained run evidence record for zone_can_fault_loss_sc003
     * (SC-EE-003, zoneControllerRoute, fault loss on eeActuationZoneCANFDBus)
     * from judged campaign EE-S2-20261129 at merged commit 95d63671. Complete
     * record; raw archive SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_can_fault_loss_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "loss on eeActuationZoneCANFDBus injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2008 recordedSimS=1515.80348 firstTakeSimS=1515.949232 leadMs=145.752 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 9.05/9.546/10.167 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=49 accepted=10 rejected=39 dropReasons={\"after_stop_response\": 38, \"loss\": 1, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=1.173/1.705/2.729 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/50,zcan:50/49,dcan:0/0 stopLatched=true at +201.007 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run zone_can_fault_loss_sc003 (SC-EE-003 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneCanDelayRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-009. Retained run evidence record for
     * zone_can_fault_delay_300ms_sc003 (SC-EE-003, zoneControllerRoute, fault
     * delay_300ms on eeActuationZoneCANFDBus) from judged campaign
     * EE-S2-20261129 at merged commit 95d63671. Complete record; raw archive
     * SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_can_fault_delay_300ms_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "delay_300ms on eeActuationZoneCANFDBus injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2009 recordedSimS=1515.802792 firstTakeSimS=1515.949481 leadMs=146.689 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 9.268/9.643/10.351 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=50 accepted=10 rejected=40 dropReasons={\"after_stop_response\": 40, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.843/1.742/302.118 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/50,zcan:50/50,dcan:0/0 stopLatched=true at +201.012 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run zone_can_fault_delay_300ms_sc003 (SC-EE-003 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneCanRepetitionRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-010. Retained run evidence record for
     * zone_can_fault_repetition_sc003 (SC-EE-003, zoneControllerRoute, fault
     * repetition on eeActuationZoneCANFDBus) from judged campaign
     * EE-S2-20261129 at merged commit 95d63671. Complete record; raw archive
     * SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_can_fault_repetition_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "repetition on eeActuationZoneCANFDBus injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2010 recordedSimS=1515.80323 firstTakeSimS=1515.948074 leadMs=144.844 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 7.819/8.411/8.963 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=51 accepted=50 rejected=1 dropReasons={\"none\": 50, \"repetition\": 1} fifoOrder=true netCarriageMinMedMaxMs=1.378/2.019/6.975 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/50,zcan:50/51,dcan:0/0 stopLatched=false";
    attribute :>> claimBoundary = "Run zone_can_fault_repetition_sc003 (SC-EE-003 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneCanCorruptionRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-011. Retained run evidence record for
     * zone_can_fault_corruption_sc003 (SC-EE-003, zoneControllerRoute, fault
     * corruption on eeActuationZoneCANFDBus) from judged campaign
     * EE-S2-20261129 at merged commit 95d63671. Complete record; raw archive
     * SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_can_fault_corruption_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "corruption on eeActuationZoneCANFDBus injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2011 recordedSimS=1515.803386 firstTakeSimS=1515.948916 leadMs=145.53 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 8.803/9.407/9.848 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=50 accepted=10 rejected=40 dropReasons={\"after_stop_response\": 38, \"corruption\": 1, \"loss\": 1, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.817/2.059/2.838 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/50,zcan:50/50,dcan:0/0 stopLatched=true at +200.36 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run zone_can_fault_corruption_sc003 (SC-EE-003 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeZoneCanLinkDownRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-012. Retained run evidence record for zone_can_link_down_sc004
     * (SC-EE-004, zoneControllerRoute, fault link_down on
     * eeActuationZoneCANFDBus) from judged campaign EE-S2-20261129 at merged
     * commit 95d63671. Complete record; raw archive SHA-256 checksums are
     * retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "zone_can_link_down_sc004";
    attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::linkDownOnRoute;
    attribute :>> faultSpecification = "link_down on eeActuationZoneCANFDBus injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=zoneControllerRoute nonce=2012 recordedSimS=1515.802833 firstTakeSimS=1515.948679 leadMs=145.846 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 9.198/9.791/10.262 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=10 accepted=10 rejected=0 dropReasons={\"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.904/1.613/2.508 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:50/50,zcan:50/10,dcan:0/0 stopLatched=true at +200.744 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run zone_can_link_down_sc004 (SC-EE-004 on zoneControllerRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeDirectLossRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-013. Retained run evidence record for direct_fault_loss_sc003
     * (SC-EE-003, directLinkRoute, fault loss on eeDirectCANFDLink) from judged
     * campaign EE-S2-20261129 at merged commit 95d63671. Complete record; raw
     * archive SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "direct_fault_loss_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "loss on eeDirectCANFDLink injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute nonce=2013 recordedSimS=1515.803533 firstTakeSimS=1515.948222 leadMs=144.689 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 7.863/8.435/8.986 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=49 accepted=10 rejected=39 dropReasons={\"after_stop_response\": 39, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.146/0.576/1.201 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:0/0,zcan:0/0,dcan:50/49 stopLatched=true at +200.483 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run direct_fault_loss_sc003 (SC-EE-003 on directLinkRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeDirectDelayRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-014. Retained run evidence record for
     * direct_fault_delay_300ms_sc003 (SC-EE-003, directLinkRoute, fault
     * delay_300ms on eeDirectCANFDLink) from judged campaign EE-S2-20261129 at
     * merged commit 95d63671. Complete record; raw archive SHA-256 checksums
     * are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "direct_fault_delay_300ms_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "delay_300ms on eeDirectCANFDLink injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute nonce=2014 recordedSimS=1515.803865 firstTakeSimS=1515.947601 leadMs=143.736 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 7.956/8.469/9.073 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=50 accepted=10 rejected=40 dropReasons={\"after_stop_response\": 40, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.383/1.089/300.804 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:0/0,zcan:0/0,dcan:50/50 stopLatched=true at +200.81 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run direct_fault_delay_300ms_sc003 (SC-EE-003 on directLinkRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeDirectRepetitionRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-015. Retained run evidence record for
     * direct_fault_repetition_sc003 (SC-EE-003, directLinkRoute, fault
     * repetition on eeDirectCANFDLink) from judged campaign EE-S2-20261129 at
     * merged commit 95d63671. Complete record; raw archive SHA-256 checksums
     * are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "direct_fault_repetition_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "repetition on eeDirectCANFDLink injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute nonce=2015 recordedSimS=1515.803704 firstTakeSimS=1515.948938 leadMs=145.234 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 9.276/9.805/10.329 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=51 accepted=50 rejected=1 dropReasons={\"none\": 50, \"repetition\": 1} fifoOrder=true netCarriageMinMedMaxMs=0.208/0.818/5.911 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:0/0,zcan:0/0,dcan:50/51 stopLatched=false";
    attribute :>> claimBoundary = "Run direct_fault_repetition_sc003 (SC-EE-003 on directLinkRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeDirectCorruptionRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-016. Retained run evidence record for
     * direct_fault_corruption_sc003 (SC-EE-003, directLinkRoute, fault
     * corruption on eeDirectCANFDLink) from judged campaign EE-S2-20261129 at
     * merged commit 95d63671. Complete record; raw archive SHA-256 checksums
     * are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "direct_fault_corruption_sc003";
    attribute :>> route = EEVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::commandFaultOnRoute;
    attribute :>> faultSpecification = "corruption on eeDirectCANFDLink injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute nonce=2016 recordedSimS=1515.802702 firstTakeSimS=1515.947342 leadMs=144.64 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 7.269/7.855/8.294 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=50 accepted=10 rejected=40 dropReasons={\"after_stop_response\": 38, \"corruption\": 1, \"loss\": 1, \"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.507/0.985/1.576 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:0/0,zcan:0/0,dcan:50/50 stopLatched=true at +200.775 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run direct_fault_corruption_sc003 (SC-EE-003 on directLinkRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeDirectLinkDownRunEvidence : RetainedEEVehicleNetworkRunEvidence {
    doc /*
     * EVID-EE-017. Retained run evidence record for direct_link_down_sc004
     * (SC-EE-004, directLinkRoute, fault link_down on eeDirectCANFDLink) from
     * judged campaign EE-S2-20261129 at merged commit 95d63671. Complete
     * record; raw archive SHA-256 checksums are retained in
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/SHA256SUMS.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> runIdentity = "direct_link_down_sc004";
    attribute :>> route = EEVehicleNetworkRouteIdentity::directLinkRoute;
    attribute :>> scenario = EEVehicleNetworkScenarioIdentity::linkDownOnRoute;
    attribute :>> faultSpecification = "link_down on eeDirectCANFDLink injected after seq=10";
    attribute :>> networkIdentityRecord = "commit=95d636710f674e2fee3f401469e5d07ee0bc4793 tree=3cac72dd7946591c93d5984c0f9e89a571af3970 diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 route=directLinkRoute nonce=2017 recordedSimS=1515.80366 firstTakeSimS=1515.947688 leadMs=144.028 zoneBuild=59ac1281956de6ba actuationBuild=aa37477e688bf414 configPrefix=96b145d0550f86a6 7/7 configDigests and 6/6 generatedRuntimeDigests in implementation/ee-architecture-bench/evidence/ee-s2-20261129/session_summary.json";
    attribute :>> independentEngineerIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> recordedCommandStreamIdentity = "INC-DRIVING-002 SC-DRIVING-013@30/r1 actuationAdapter.jsonl sha256:19b9b6e8f82f480cf621687d7b51a6e7c41190495c52a54ffb7f0f7b300ac1a6 (first 50 commands, binary sha256:16208c807e1ad092b0d14511eaf15663a0f44f93eb70166abb1e60af157bc3ff)";
    attribute :>> simulationClockSpan = "single virtual-vehicle monotonic clock 1515.939481 s to 1520.939481 s (50 commands at 100 ms period); judged=true, S-CORE path share min/med/max 8.031/8.561/9.133 ms (<= 50 ms)";
    attribute :>> retainedObservations = "scoreIn=50 actRx=10 accepted=10 rejected=0 dropReasons={\"none\": 10} fifoOrder=true netCarriageMinMedMaxMs=0.642/1.224/1.587 otherZoneLiveness=1 otherZoneActuationFrames=0 wireInOut=bb:0/0,zcan:0/0,dcan:50/10 stopLatched=true at +201.121 ms (-4.0 m/s^2, held steering -0.069531 deg)";
    attribute :>> claimBoundary = "Run direct_link_down_sc004 (SC-EE-004 on directLinkRoute) of campaign EE-S2-20261129 at commit 95d636710f674e2fee3f401469e5d07ee0bc4793. Supports bounded virtual-vehicle verification of EE-CONFIG-001 on the 50-command S1 slice only; excludes operational validation, vxedge vehicle-up container launch, hardware timing budgets, multi-ECU clock synchronization, CAN sensor feedback, safety, freedom from interference, compliance, certification and product-line member admission.";
  }

  item eeTopologyAndConfigInspectionEvidence : RetainedEEVehicleNetworkRealizationInspection {
    doc /*
     * EVID-EE-018. Retained realization and run-set configuration inspection
     * record for VC-EE-001 (REQ-EE-001) at merged commit 95d63671, from
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/inspection_and_reproduction.json.
     * Complete record.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> inspectedRealization = "DE4SDV_EEArchitecturePhysicalEERealization, DE4SDV_EEArchitecturePhysicalSoftwareRealization, DE4SDV_EEArchitectureVariabilityConfiguration (EE-CONFIG-001), DE4SDV_EEArchitectureVerificationEvidence (eeBenchRuntimeTopology), ephemeral SysML-projected manifests (topology.json, vxedge/vehicle.yaml, vxedge/parts.yaml, mw_com_config_replayer.json, mw_com_config_central_net.json, ee_case_catalogue.json), and C++20 transit sources (driving_command.h, identity_protocol.h, ieee1722_acf_can.h, central_network_core.cpp, zone_gateway_core.cpp, ee_central_net_main.cpp, ee_zone_gw_main.cpp, linux_socket_hals.h); vxedge 0.30.0 manifest validate exited 0; identical 7/7 configDigests, 6/6 generatedRuntimeDigests and 4/4 binaryDigests across all 17 runs";
    attribute :>> inspectorIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> claimBoundary = "Bounded virtual-vehicle verification of EE-CONFIG-001 at merged commit 95d636710f674e2fee3f401469e5d07ee0bc4793 (tree 3cac72dd7946591c93d5984c0f9e89a571af3970) across the complete 17-run Phase 5 Run set in campaign EE-S2-20261129. Proves functional and virtual-clock behavior of the C++20 bench realization inside 4 isolated rootless Podman containers over real Eclipse S-CORE LoLa SHM, L2 Ethernet backbone switch, and Linux SocketCAN FD (vxcan/vcan mtu 72) under the executed 50-command INC-DRIVING-002 S1 slice. Makes no vxedge vehicle-up launch claim, no hardware timing budget, clock synchronization, closed-loop driving, CAN sensor feedback, safety, freedom-from-interference, certification, validation, or product-line member admission claim.";
  }

  item eeTransitDetectionPartsAnalysisEvidence : RetainedEEVehicleNetworkRealizationInspection {
    doc /*
     * EVID-EE-019. Retained Phase 8 realization, C++20 transit source and
     * SC-EE-003 fault-run analysis record for VC-EE-007 (REQ-EE-007) at merged
     * commit 95d63671, from
     * implementation/ee-architecture-bench/evidence/ee-s2-20261129/inspection_and_reproduction.json.
     * Complete record.
     */
    attribute :>> configurationIdentity = "EE-CONFIG-001";
    attribute :>> receiptSha256 = "ef8c84d63b93419982888ef0e5c69df1e75458fb0745131868ecb68d64c0d9a7";
    attribute :>> modelRevision = "95d636710f674e2fee3f401469e5d07ee0bc4793";
    attribute :>> inspectedRealization = "Phase 8 E/E and software realizations plus C++20 transit files (driving_command.h, ieee1722_acf_can.h, central_network_core.cpp, zone_gateway_core.cpp, ee_central_net_main.cpp, ee_zone_gw_main.cpp, linux_socket_hals.h) at 95d636710f674e2fee3f401469e5d07ee0bc4793: zero detection-part recomputation in transit; 1000/1000 SC-EE-003 transit traces unaltered; live zone_backbone_fault_corruption_sc003 seq=11 (checkValue=2871317789) traversed eeActuationZoneController with crcOk=false in/out and actuation rejection reason=corruption";
    attribute :>> inspectorIdentity = "independent verification agent session (independent-de4sdv-verification-engineer, 2026-11-29T23:25:21Z, no access to session notes); clean git archive 95d63671 reproduced 7/7 configDigests and 6/6 generatedRuntimeDigests";
    attribute :>> claimBoundary = "Bounded virtual-vehicle verification of EE-CONFIG-001 at merged commit 95d636710f674e2fee3f401469e5d07ee0bc4793 (tree 3cac72dd7946591c93d5984c0f9e89a571af3970) across the complete 17-run Phase 5 Run set in campaign EE-S2-20261129. Proves functional and virtual-clock behavior of the C++20 bench realization inside 4 isolated rootless Podman containers over real Eclipse S-CORE LoLa SHM, L2 Ethernet backbone switch, and Linux SocketCAN FD (vxcan/vcan mtu 72) under the executed 50-command INC-DRIVING-002 S1 slice. Makes no vxedge vehicle-up launch claim, no hardware timing budget, clock synchronization, closed-loop driving, CAN sensor feedback, safety, freedom-from-interference, certification, validation, or product-line member admission claim.";
  }

  /* ─── Ten verification case definitions (one per requirement REQ-EE-001..010) ─── */

  verification def EEBothRoutesInOneTopologyVerification {
    doc /*
     * Inspection of REQ-EE-001. collectData retains the inspection record of
     * the phase 8 E/E and software realizations and of the configuration
     * files of every run in the run set. processData checks that both routes
     * coexist in one topology: through the Ethernet backbone and actuation
     * zone controller, and over the direct CAN FD link. That topology must
     * hold one central computer, two zone controllers, one Ethernet backbone
     * and a CAN bus in each zone. It must also hold a direct link passing no
     * zone controller. Every clause met gives passBoundedVerification; any
     * discrepancy gives failObservedBehavior; missing or partial records give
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
     * set on both routes (SC-EE-001 to SC-EE-004). These records capture
     * commands taken from the Eclipse S-CORE path at the boundary interface
     * and commands arriving at the actuation ECU. processData checks that the
     * run set is judged. In every run, each driving command reaching the
     * actuation ECU must match one taken from the Eclipse S-CORE path at the
     * boundary interface. No command may be injected directly onto a bus or
     * link. Every clause met gives passBoundedVerification; any foreign
     * command gives failObservedBehavior; missing, partial or unjudged run
     * records give inconclusiveMissingEvidence.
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
     * command traverses only its configured route. On zoneControllerRoute,
     * commands traverse only the central computer network side, Ethernet
     * backbone, actuation zone controller and actuation zone CAN FD bus. On
     * directLinkRoute, commands traverse only the central computer network
     * side and direct CAN FD link. No command may cross the inactive route or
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
     * (SC-EE-001 to SC-EE-004). processData checks that the run set is
     * judged. In every run, unaffected commands arriving at the actuation ECU
     * must match the boundary-take stream excluding fault-affected commands.
     * Each unaffected command must arrive once, in order and with all five
     * parts unchanged. Every clause met gives passBoundedVerification; any
     * loss, duplication, reordering or mutation of an unaffected command
     * gives failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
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
     * directLinkRoute). Each record includes simulation timestamps at
     * boundary take and actuation ECU arrival on the virtual-vehicle clock.
     * processData checks that the run set is judged. In both fault-free runs,
     * every driving command must reach the actuation ECU within 50 ms of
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
     * to SC-EE-004). processData checks that the run set is judged. In every
     * run, it checks that the actuation ECU applies each qualifying valid
     * driving command at its arrival simulation time. A valid driving command
     * qualifies only when both arrival conditions hold. First, it arrives
     * before the stop response starts. Second, it arrives no more than 200 ms
     * of simulation time after the preceding valid command (or run start for
     * the first valid command). Every clause met gives
     * passBoundedVerification; any missed valid command gives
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
     * Analysis of REQ-EE-007. collectData retains the realization and
     * implementation analysis record (RetainedEEVehicleNetworkRealizationInspection)
     * and the SC-EE-003 fault-run records on both routes
     * (RetainedEEVehicleNetworkRunEvidence). Analysis is required because
     * testing alone cannot distinguish a recomputed check value over
     * unchanged bytes from the original check value. processData checks that
     * the run set is judged. Every element on both routes (gateway service,
     * zone gateway firmware and local HALs) must pass issueTime,
     * sequenceCount and checkValue unchanged as received. None of those
     * elements may compute a detection part anew. Every clause met gives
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
     * Test of REQ-EE-008. collectData retains arrival command records and
     * actuation output records for the full run set on both routes (SC-EE-001
     * to SC-EE-004). SC-EE-003 exercises loss, 300 ms delay, repetition and
     * corruption. processData checks that the run set is judged. Before the
     * stop response starts in every run, the actuation ECU outputs only the
     * last applied valid command's steering angle and acceleration. It must
     * output nothing before the first valid command and never apply an
     * invalid command, neutral fallback or invented value. Every clause met
     * gives passBoundedVerification; any unauthorized actuation output gives
     * failObservedBehavior; missing, partial or unjudged records give
     * inconclusiveMissingEvidence.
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
     * Test of REQ-EE-009. collectData retains arrival command records and
     * actuation output records for the full run set on both routes (SC-EE-001
     * to SC-EE-004). This includes fault runs in SC-EE-003 and link-down runs
     * in SC-EE-004. processData checks that the run set is judged. If more
     * than 200 ms of simulation time pass without a valid driving command
     * reaching the actuation ECU, it must give the stop response. In that
     * case, the stop response starts later than 200 ms and no later than 300
     * ms after the last valid command or run start. It continues until run
     * end, and the actuation ECU applies no command arriving after those 200
     * ms. The stop response uses 4 m/s² deceleration within REQ-DRIVING-020
     * tolerance and the last applied steering angle, or 0° when none was
     * applied. No run may start the stop response at any other time. Every
     * clause met gives passBoundedVerification; any missed, early, late or
     * unlatched stop response gives failObservedBehavior; missing, partial or
     * unjudged records give inconclusiveMissingEvidence.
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
     * to SC-EE-004). It also retains the independent engineer's checkout,
     * diff application and configuration SHA-256 recomputation. processData
     * checks that every run records its network identity before taking its
     * first driving command, via startup identity readback and local
     * readiness gating. It checks that the recorded route matches the
     * observed run route and that the named files match phase 8 configuration
     * roles. It also checks that independent checkout and hashing reproduce
     * every recorded digest. Every clause met gives passBoundedVerification;
     * any mismatch or late record gives failObservedBehavior; missing or
     * partial records give inconclusiveMissingEvidence.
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

  /* ─── Ten verification case usages (Phase 10b judged verdicts) ─── */

  verification <'VC-EE-001'> eeBothRoutesInOneTopologyVerification : EEBothRoutesInOneTopologyVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass (1/1 inspection record, unmodified
     * 95d63671 evaluator with require_full_run_set=true). Reads
     * eeTopologyAndConfigInspectionEvidence (EVID-EE-018) across Phase 8 E/E
     * and software realizations, EE-CONFIG-001, eeBenchRuntimeTopology and
     * vxedge 0.30.0 manifest validate (exit 0). It also verifies identical
     * 7/7 source and 6/6 projected runtime digests across all 17 runs (11
     * zone, 6 direct). Bounded verification only.
     */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-002'> eeCommandsOnlyFromSCOREPathVerification : EECommandsOnlyFromSCOREPathVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across all 17 judged runs. All
     * 850/850 driving commands originated on Eclipse S-CORE mw::com service
     * 7411, with 0 foreign commands. Reads nominal evidence
     * eeZoneNominalRunEvidence (EVID-EE-001) and eeDirectNominalRunEvidence
     * (EVID-EE-002). Reads zone-backbone fault evidence
     * eeZoneBackboneLossRunEvidence (EVID-EE-003),
     * eeZoneBackboneDelayRunEvidence (EVID-EE-004),
     * eeZoneBackboneRepetitionRunEvidence (EVID-EE-005),
     * eeZoneBackboneCorruptionRunEvidence (EVID-EE-006) and
     * eeZoneBackboneLinkDownRunEvidence (EVID-EE-007). Reads zone-CAN fault
     * evidence eeZoneCanLossRunEvidence (EVID-EE-008),
     * eeZoneCanDelayRunEvidence (EVID-EE-009), eeZoneCanRepetitionRunEvidence
     * (EVID-EE-010), eeZoneCanCorruptionRunEvidence (EVID-EE-011) and
     * eeZoneCanLinkDownRunEvidence (EVID-EE-012). Reads direct-link fault
     * evidence eeDirectLossRunEvidence (EVID-EE-013), eeDirectDelayRunEvidence
     * (EVID-EE-014), eeDirectRepetitionRunEvidence (EVID-EE-015),
     * eeDirectCorruptionRunEvidence (EVID-EE-016) and
     * eeDirectLinkDownRunEvidence (EVID-EE-017). Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-003'> eeCommandsOnlyOnTheirRouteVerification : EECommandsOnlyOnTheirRouteVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across all 17 judged runs. Strict
     * active-route exclusivity held with 0 cross-route frames;
     * eeOtherZoneController monitor showed livenessSeen=1 and
     * actuationFrames=0 in 17/17 runs. Reads nominal evidence
     * eeZoneNominalRunEvidence (EVID-EE-001) and eeDirectNominalRunEvidence
     * (EVID-EE-002). Reads zone-backbone fault evidence
     * eeZoneBackboneLossRunEvidence (EVID-EE-003),
     * eeZoneBackboneDelayRunEvidence (EVID-EE-004),
     * eeZoneBackboneRepetitionRunEvidence (EVID-EE-005),
     * eeZoneBackboneCorruptionRunEvidence (EVID-EE-006) and
     * eeZoneBackboneLinkDownRunEvidence (EVID-EE-007). Reads zone-CAN fault
     * evidence eeZoneCanLossRunEvidence (EVID-EE-008),
     * eeZoneCanDelayRunEvidence (EVID-EE-009), eeZoneCanRepetitionRunEvidence
     * (EVID-EE-010), eeZoneCanCorruptionRunEvidence (EVID-EE-011) and
     * eeZoneCanLinkDownRunEvidence (EVID-EE-012). Reads direct-link fault
     * evidence eeDirectLossRunEvidence (EVID-EE-013), eeDirectDelayRunEvidence
     * (EVID-EE-014), eeDirectRepetitionRunEvidence (EVID-EE-015),
     * eeDirectCorruptionRunEvidence (EVID-EE-016) and
     * eeDirectLinkDownRunEvidence (EVID-EE-017). Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-004'> eeDeliverCommandStreamUnchangedVerification : EEDeliverCommandStreamUnchangedVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across all 17 judged runs.
     * Unaffected command streams arrived once, in order and unchanged; strict
     * FIFO 1..50 arrival order held in all 3 delay_300ms runs. Reads nominal
     * evidence eeZoneNominalRunEvidence (EVID-EE-001) and
     * eeDirectNominalRunEvidence (EVID-EE-002). Reads zone-backbone fault
     * evidence eeZoneBackboneLossRunEvidence (EVID-EE-003),
     * eeZoneBackboneDelayRunEvidence (EVID-EE-004),
     * eeZoneBackboneRepetitionRunEvidence (EVID-EE-005),
     * eeZoneBackboneCorruptionRunEvidence (EVID-EE-006) and
     * eeZoneBackboneLinkDownRunEvidence (EVID-EE-007). Reads zone-CAN fault
     * evidence eeZoneCanLossRunEvidence (EVID-EE-008),
     * eeZoneCanDelayRunEvidence (EVID-EE-009), eeZoneCanRepetitionRunEvidence
     * (EVID-EE-010), eeZoneCanCorruptionRunEvidence (EVID-EE-011) and
     * eeZoneCanLinkDownRunEvidence (EVID-EE-012). Reads direct-link fault
     * evidence eeDirectLossRunEvidence (EVID-EE-013), eeDirectDelayRunEvidence
     * (EVID-EE-014), eeDirectRepetitionRunEvidence (EVID-EE-015),
     * eeDirectCorruptionRunEvidence (EVID-EE-016) and
     * eeDirectLinkDownRunEvidence (EVID-EE-017). Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-005'> eeCarryEachCommandWithin50MsVerification : EECarryEachCommandWithin50MsVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across both fault-free nominal
     * runs. eeZoneNominalRunEvidence (EVID-EE-001, SC-EE-001): network
     * carriage min/med/max 1.068/1.894/2.431 ms <= 50 ms, S-CORE share
     * 7.996/8.426/9.123 ms. eeDirectNominalRunEvidence (EVID-EE-002,
     * SC-EE-002): network carriage 0.472/1.098/1.549 ms <= 50 ms, S-CORE
     * share 8.278/8.772/9.420 ms. Virtual-vehicle clock only; no hardware
     * timing budget claim.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-006'> eeApplyEachValidCommandVerification : EEApplyEachValidCommandVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across all 17 judged runs. All
     * 50/50 valid commands applied on the 2 nominal and 3 repetition runs.
     * All 10/10 pre-stop valid commands applied on all 12 stop-triggering
     * fault and link-down runs. Reads nominal evidence
     * eeZoneNominalRunEvidence (EVID-EE-001) and eeDirectNominalRunEvidence
     * (EVID-EE-002). Reads zone-backbone fault evidence
     * eeZoneBackboneLossRunEvidence (EVID-EE-003),
     * eeZoneBackboneDelayRunEvidence (EVID-EE-004),
     * eeZoneBackboneRepetitionRunEvidence (EVID-EE-005),
     * eeZoneBackboneCorruptionRunEvidence (EVID-EE-006) and
     * eeZoneBackboneLinkDownRunEvidence (EVID-EE-007). Reads zone-CAN fault
     * evidence eeZoneCanLossRunEvidence (EVID-EE-008),
     * eeZoneCanDelayRunEvidence (EVID-EE-009), eeZoneCanRepetitionRunEvidence
     * (EVID-EE-010), eeZoneCanCorruptionRunEvidence (EVID-EE-011) and
     * eeZoneCanLinkDownRunEvidence (EVID-EE-012). Reads direct-link fault
     * evidence eeDirectLossRunEvidence (EVID-EE-013), eeDirectDelayRunEvidence
     * (EVID-EE-014), eeDirectRepetitionRunEvidence (EVID-EE-015),
     * eeDirectCorruptionRunEvidence (EVID-EE-016) and
     * eeDirectLinkDownRunEvidence (EVID-EE-017). Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-007'> eePassDetectionPartsOnAsTakenVerification : EEPassDetectionPartsOnAsTakenVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across realization/C++20 transit
     * code analysis and all 12 SC-EE-003 fault runs. Analysis found 0 transit
     * recomputation sites and 1,000/1,000 transit detection-part traces
     * unaltered. Live eeZoneBackboneCorruptionRunEvidence seq=11 traversed
     * eeActuationZoneController with crcOk=false in/out and actuation
     * rejection reason corruption. Reads analysis evidence
     * eeTransitDetectionPartsAnalysisEvidence (EVID-EE-019). Reads
     * zone-backbone fault evidence eeZoneBackboneLossRunEvidence
     * (EVID-EE-003), eeZoneBackboneDelayRunEvidence (EVID-EE-004),
     * eeZoneBackboneRepetitionRunEvidence (EVID-EE-005) and
     * eeZoneBackboneCorruptionRunEvidence (EVID-EE-006). Reads zone-CAN fault
     * evidence eeZoneCanLossRunEvidence (EVID-EE-008),
     * eeZoneCanDelayRunEvidence (EVID-EE-009), eeZoneCanRepetitionRunEvidence
     * (EVID-EE-010) and eeZoneCanCorruptionRunEvidence (EVID-EE-011). Reads
     * direct-link fault evidence eeDirectLossRunEvidence (EVID-EE-013),
     * eeDirectDelayRunEvidence (EVID-EE-014), eeDirectRepetitionRunEvidence
     * (EVID-EE-015) and eeDirectCorruptionRunEvidence (EVID-EE-016). Bounded
     * verification only.
     */
    @VerificationMethod{ kind = analyze; }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-008'> eeGiveOnlyLastValidCommandVerification : EEGiveOnlyLastValidCommandVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across all 17 judged runs.
     * Pre-stop outputs matched only the last applied valid command, with 0
     * pre-first-valid outputs. All 3 repetition runs rejected duplicate
     * seq=11 without false stop. Reads nominal evidence
     * eeZoneNominalRunEvidence (EVID-EE-001) and eeDirectNominalRunEvidence
     * (EVID-EE-002). Reads zone-backbone fault evidence
     * eeZoneBackboneLossRunEvidence (EVID-EE-003),
     * eeZoneBackboneDelayRunEvidence (EVID-EE-004),
     * eeZoneBackboneRepetitionRunEvidence (EVID-EE-005),
     * eeZoneBackboneCorruptionRunEvidence (EVID-EE-006) and
     * eeZoneBackboneLinkDownRunEvidence (EVID-EE-007). Reads zone-CAN fault
     * evidence eeZoneCanLossRunEvidence (EVID-EE-008),
     * eeZoneCanDelayRunEvidence (EVID-EE-009), eeZoneCanRepetitionRunEvidence
     * (EVID-EE-010), eeZoneCanCorruptionRunEvidence (EVID-EE-011) and
     * eeZoneCanLinkDownRunEvidence (EVID-EE-012). Reads direct-link fault
     * evidence eeDirectLossRunEvidence (EVID-EE-013), eeDirectDelayRunEvidence
     * (EVID-EE-014), eeDirectRepetitionRunEvidence (EVID-EE-015),
     * eeDirectCorruptionRunEvidence (EVID-EE-016) and
     * eeDirectLinkDownRunEvidence (EVID-EE-017). Bounded verification only.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-009'> eeStopResponseAfter200MsVerification : EEStopResponseAfter200MsVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across all 17 judged runs. All 12
     * stop-triggering runs latched -4.0 m/s^2 and held seq=10 steering
     * -0.069531 deg within +200.108 to +201.121 ms, inside (200, 300] ms.
     * Those 12 runs had 0 post-stop command applications, and all 5 nominal
     * and repetition runs did not latch stop. Reads nominal evidence
     * eeZoneNominalRunEvidence (EVID-EE-001) and eeDirectNominalRunEvidence
     * (EVID-EE-002). Reads zone-backbone fault evidence
     * eeZoneBackboneLossRunEvidence (EVID-EE-003),
     * eeZoneBackboneDelayRunEvidence (EVID-EE-004),
     * eeZoneBackboneRepetitionRunEvidence (EVID-EE-005),
     * eeZoneBackboneCorruptionRunEvidence (EVID-EE-006) and
     * eeZoneBackboneLinkDownRunEvidence (EVID-EE-007). Reads zone-CAN fault
     * evidence eeZoneCanLossRunEvidence (EVID-EE-008),
     * eeZoneCanDelayRunEvidence (EVID-EE-009), eeZoneCanRepetitionRunEvidence
     * (EVID-EE-010), eeZoneCanCorruptionRunEvidence (EVID-EE-011) and
     * eeZoneCanLinkDownRunEvidence (EVID-EE-012). Reads direct-link fault
     * evidence eeDirectLossRunEvidence (EVID-EE-013), eeDirectDelayRunEvidence
     * (EVID-EE-014), eeDirectRepetitionRunEvidence (EVID-EE-015),
     * eeDirectCorruptionRunEvidence (EVID-EE-016) and
     * eeDirectLinkDownRunEvidence (EVID-EE-017). Virtual-vehicle clock only;
     * kDelay and 0-deg fallback are covered by C++20 unit tests.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> eeVehicleNetworkVerificationBench;
  }

  verification <'VC-EE-010'> eeRecordNetworkIdentityVerification : EERecordNetworkIdentityVerification {
    doc /*
     * Completed in campaign EE-S2-20261129 at commit 95d63671: outcome
     * passBoundedVerification, verdict pass across all 17 judged runs.
     * Startup readback from eeActuationZoneController and eeActuationECU
     * completed 143.736 to 146.689 ms strictly before the first command. A
     * clean checkout of 95d63671 independently reproduced 7/7 authoritative
     * configDigests and 6/6 generatedRuntimeDigests byte-for-byte with empty
     * gitDiffSha256. Reads nominal evidence eeZoneNominalRunEvidence
     * (EVID-EE-001) and eeDirectNominalRunEvidence (EVID-EE-002). Reads
     * zone-backbone fault evidence eeZoneBackboneLossRunEvidence
     * (EVID-EE-003), eeZoneBackboneDelayRunEvidence (EVID-EE-004),
     * eeZoneBackboneRepetitionRunEvidence (EVID-EE-005),
     * eeZoneBackboneCorruptionRunEvidence (EVID-EE-006) and
     * eeZoneBackboneLinkDownRunEvidence (EVID-EE-007). Reads zone-CAN fault
     * evidence eeZoneCanLossRunEvidence (EVID-EE-008),
     * eeZoneCanDelayRunEvidence (EVID-EE-009), eeZoneCanRepetitionRunEvidence
     * (EVID-EE-010), eeZoneCanCorruptionRunEvidence (EVID-EE-011) and
     * eeZoneCanLinkDownRunEvidence (EVID-EE-012). Reads direct-link fault
     * evidence eeDirectLossRunEvidence (EVID-EE-013), eeDirectDelayRunEvidence
     * (EVID-EE-014), eeDirectRepetitionRunEvidence (EVID-EE-015),
     * eeDirectCorruptionRunEvidence (EVID-EE-016) and
     * eeDirectLinkDownRunEvidence (EVID-EE-017). Bounded verification only.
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

  /* ─── System 2 virtual E/E bench deployment specification ─── */

  part def EEBenchNodeDeployment {
    doc /*
     * System 2 virtual-vehicle container deployment binding for one System 1
     * vehicle compute node. Each concrete usage references its System 1 node
     * in DE4SDV_EEArchitecturePhysicalEERealization via ReferenceSubsetting
     * (references) rather than declaring a new compute node. Runtime
     * manifests projected on demand therefore stay synchronized with the
     * model.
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
    attribute canInterfaces : ScalarValues::String[0..*] ordered;
    attribute containerPartId : ScalarValues::String;
    attribute containerImageRef : ScalarValues::String;
    attribute containerCapabilities : ScalarValues::String[0..*] ordered;
  }

  part def EEBenchLinkDeployment {
    doc /*
     * System 2 virtual-vehicle link deployment binding for one System 1
     * vehicle network link (Ethernet bridge or virtual CAN FD bus/link).
     * Each concrete usage references its System 1 link part in
     * DE4SDV_EEArchitecturePhysicalEERealization via ReferenceSubsetting.
     */
    attribute linkKind : ScalarValues::String;
    attribute protocol : ScalarValues::String;
    attribute mtu : ScalarValues::Integer;
    attribute payloadBytes : ScalarValues::Integer;
    attribute endpoints : ScalarValues::String[1..*] ordered;
  }

  part def EEBenchRouteSpec {
    doc /*
     * Ordered System 1 hop sequence (nodes and links) traversed on one active
     * route of EE-CONFIG-001 inside the single dual-route virtual-vehicle
     * topology.
     */
    attribute route : EEVehicleNetworkRouteIdentity;
    attribute hopElements : ScalarValues::String[1..*] ordered;
  }

  part def EEBenchScoreApplicationBinding {
    doc /*
     * System 2 Eclipse S-CORE mw::com application binding on the central
     * computer (command replayer publisher or central network subscriber) for
     * the INC-DRIVING-002 driving-command service interface. libraryAsilLiteral
     * carries only the configuration token required by the Eclipse S-CORE LoLa
     * library schema and makes no safety or ASIL claim (eeSafetyClaimOutOfScope).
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

  part def EEBenchRecordedStreamBinding {
    doc /*
     * System 2 recorded driving-command stream binding for INC-EE-001
     * verification runs. It pins the retained INC-DRIVING-002 run record
     * (slowerAt30FirstRunEvidence, EVID-DRIVING-007), its SHA-256 digest and
     * its accepted command stream shape.
     */
    attribute sourceIncrement : ScalarValues::String;
    attribute sourceRunIdentity : ScalarValues::String;
    attribute sourceArtifactPath : ScalarValues::String;
    attribute streamSha256 : ScalarValues::String;
    attribute acceptedCommandCount : ScalarValues::Integer;
    attribute commandPayloadBytes : ScalarValues::Integer;
    attribute checkAlgorithm : ScalarValues::String;
  }

  part def EEBenchConfigurationRoleBinding {
    doc /*
     * Concrete repository path fulfilling one REQ-EE-010 configuration file
     * role inside the virtual E/E bench (linking gapEEConfigurationNamedByRole
     * to authoritative SysML model, wire-contract, and runtime-projection
     * inputs).
     */
    attribute roleName : ScalarValues::String;
    attribute repoPath : ScalarValues::String;
  }

  part def EEBenchRuntimeTopology {
    doc /*
     * System 2 virtual E/E bench deployment specification: all-container
     * vxedge vehicle, Linux virtual CAN FD links and Eclipse S-CORE mw::com
     * ingress. It serves as the single SysML source for on-demand projection
     * at build, test and run time, with no hand-authored or committed
     * YAML/JSON copy. From it, the bench serializer projects vxedge
     * vehicle.yaml, vxedge parts.yaml, topology JSON, S-CORE mw::com JSON
     * and the case catalogue. It declares the System 2 deployment structure
     * executed in campaign EE-S2-20261129. Verdicts follow solely from the
     * retained evidence records EVID-EE-001 to EVID-EE-019, never from this
     * declaration alone.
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
    part centralNodeDeployment : EEBenchNodeDeployment;
    part actuationZoneNodeDeployment : EEBenchNodeDeployment;
    part otherZoneNodeDeployment : EEBenchNodeDeployment;
    part actuationEcuNodeDeployment : EEBenchNodeDeployment;
    part ethernetBackboneDeployment : EEBenchLinkDeployment;
    part actuationZoneCanDeployment : EEBenchLinkDeployment;
    part otherZoneCanDeployment : EEBenchLinkDeployment;
    part directCanDeployment : EEBenchLinkDeployment;
    part zoneRouteSpec : EEBenchRouteSpec;
    part directRouteSpec : EEBenchRouteSpec;
    part scoreReplayerBinding : EEBenchScoreApplicationBinding;
    part scoreCentralNetBinding : EEBenchScoreApplicationBinding;
    part recordedCommandStreamBinding : EEBenchRecordedStreamBinding;
    part payloadLayoutConfigRole : EEBenchConfigurationRoleBinding;
    part deploymentModelConfigRole : EEBenchConfigurationRoleBinding;
    part physicalRealizationConfigRole : EEBenchConfigurationRoleBinding;
    part variabilityConfigRole : EEBenchConfigurationRoleBinding;
    part requirementsModelConfigRole : EEBenchConfigurationRoleBinding;
    part framingModelConfigRole : EEBenchConfigurationRoleBinding;
    part projectionSerializerConfigRole : EEBenchConfigurationRoleBinding;
  }

  part eeBenchRuntimeTopology : EEBenchRuntimeTopology {
    doc /*
     * Concrete System 2 deployment model of the INC-EE-001 virtual E/E bench
     * for EE-CONFIG-001. Every System 1 compute node and link is referenced
     * from DE4SDV_EEArchitecturePhysicalEERealization. Runtime vxedge YAML
     * and S-CORE JSON files are projected on demand from this element rather
     * than committed separately to the repository. Executed at merged commit
     * 95d63671 in campaign EE-S2-20261129 (EVID-EE-001 to EVID-EE-019).
     */
    attribute :>> vxedgeApiVersion = "vxedge.io/v1";
    attribute :>> vxedgeVersion = "0.30.0";
    attribute :>> vehicleName = "de4sdv-ee-inc-001";
    attribute :>> vehicleClass = "road";
    attribute :>> vehicleSubtype = "car";
    attribute :>> baselineId = "bl-de4sdv-ee-inc-001";
    attribute :>> vehicleDescription = "INC-EE-001 single-topology dual-route zonal E/E verification vehicle (central computer, two zone controllers, actuation ECU, Ethernet backbone, per-zone CAN FD buses, direct CAN FD link).";
    attribute :>> ethernetBridge = "vxbr0";
    attribute :>> ethernetSubnet = "10.77.0.0/24";
    attribute :>> ethernetSliceId = "actuation-backbone";
    attribute :>> ethernetSliceDescription = "Ethernet backbone slice carrying IEEE 1722 ACF_CAN between central computer and zone controllers.";

    part :>> centralNodeDeployment {
      ref part realizedNode references eeVehicleNetworkPhysicalSystem.eeCentralComputer;
      attribute :>> deviceId = "central-hpc";
      attribute :>> nodeRole = "central_computer";
      attribute :>> vxedgeRole = "hpc";
      attribute :>> vxedgeZone = "central";
      attribute :>> vxedgeFunctionId = "fn-central-hpc";
      attribute :>> backend = "container";
      attribute :>> networkSlice = "actuation-backbone";
      attribute :>> ethernetPort = "eth0";
      attribute :>> backboneIpCidr = "10.77.0.10/24";
      attribute :>> backbonePort = 17221;
      attribute :>> canInterfaces = ("canfd_direct");
      attribute :>> containerPartId = "ee-central-node";
      attribute :>> containerImageRef = "localhost/de4sdv/ee-central-node:inc-ee-001";
      attribute :>> containerCapabilities = ("NET_ADMIN");
    }

    part :>> actuationZoneNodeDeployment {
      ref part realizedNode references eeVehicleNetworkPhysicalSystem.eeActuationZoneController;
      attribute :>> deviceId = "zone-actuation";
      attribute :>> nodeRole = "actuation_zone_controller";
      attribute :>> vxedgeRole = "zone-controller";
      attribute :>> vxedgeZone = "front-left";
      attribute :>> vxedgeFunctionId = "fn-zone-actuation";
      attribute :>> backend = "container";
      attribute :>> networkSlice = "actuation-backbone";
      attribute :>> ethernetPort = "eth0";
      attribute :>> backboneIpCidr = "10.77.0.20/24";
      attribute :>> backbonePort = 17220;
      attribute :>> canInterfaces = ("canfd_zone");
      attribute :>> containerPartId = "ee-zone-node";
      attribute :>> containerImageRef = "localhost/de4sdv/ee-zone-node:inc-ee-001";
      attribute :>> containerCapabilities = ("NET_ADMIN");
    }

    part :>> otherZoneNodeDeployment {
      ref part realizedNode references eeVehicleNetworkPhysicalSystem.eeOtherZoneController;
      attribute :>> deviceId = "zone-other";
      attribute :>> nodeRole = "other_zone_controller";
      attribute :>> vxedgeRole = "zone-controller";
      attribute :>> vxedgeZone = "rear-left";
      attribute :>> vxedgeFunctionId = "fn-zone-other";
      attribute :>> backend = "container";
      attribute :>> networkSlice = "actuation-backbone";
      attribute :>> ethernetPort = "eth0";
      attribute :>> backboneIpCidr = "10.77.0.30/24";
      attribute :>> backbonePort = 17220;
      attribute :>> canInterfaces = ("canfd_other");
      attribute :>> containerPartId = "ee-zone-node";
      attribute :>> containerImageRef = "localhost/de4sdv/ee-zone-node:inc-ee-001";
      attribute :>> containerCapabilities = ("NET_ADMIN");
    }

    part :>> actuationEcuNodeDeployment {
      ref part realizedNode references eeVehicleNetworkPhysicalSystem.eeActuationECU;
      attribute :>> deviceId = "actuation-ecu";
      attribute :>> nodeRole = "actuation_ecu";
      attribute :>> vxedgeRole = "ecu";
      attribute :>> vxedgeZone = "front-right";
      attribute :>> vxedgeFunctionId = "fn-actuation-ecu";
      attribute :>> backend = "container";
      attribute :>> networkSlice = "none";
      attribute :>> ethernetPort = "";
      attribute :>> backboneIpCidr = "";
      attribute :>> backbonePort = 0;
      attribute :>> canInterfaces = ("canfd_zone", "canfd_direct");
      attribute :>> containerPartId = "ee-actuation-node";
      attribute :>> containerImageRef = "localhost/de4sdv/ee-actuation-node:inc-ee-001";
      attribute :>> containerCapabilities = ("NET_ADMIN");
    }

    part :>> ethernetBackboneDeployment {
      ref part realizedLink references eeVehicleNetworkPhysicalSystem.eeEthernetBackbone;
      attribute :>> linkKind = "ethernet_bridge";
      attribute :>> protocol = "ieee1722_ntscf_acf_can";
      attribute :>> mtu = 1500;
      attribute :>> payloadBytes = 44;
      attribute :>> endpoints = ("eeCentralComputer", "eeActuationZoneController", "eeOtherZoneController");
    }

    part :>> actuationZoneCanDeployment {
      ref part realizedLink references eeVehicleNetworkPhysicalSystem.eeActuationZoneCANFDBus;
      attribute :>> linkKind = "vxcan_fd";
      attribute :>> protocol = "can_fd";
      attribute :>> mtu = 72;
      attribute :>> payloadBytes = 24;
      attribute :>> endpoints = ("eeActuationZoneController", "eeActuationECU");
    }

    part :>> otherZoneCanDeployment {
      ref part realizedLink references eeVehicleNetworkPhysicalSystem.eeOtherZoneCANFDBus;
      attribute :>> linkKind = "vcan_fd";
      attribute :>> protocol = "can_fd";
      attribute :>> mtu = 72;
      attribute :>> payloadBytes = 24;
      attribute :>> endpoints = ("eeOtherZoneController");
    }

    part :>> directCanDeployment {
      ref part realizedLink references eeVehicleNetworkPhysicalSystem.eeDirectCANFDLink;
      attribute :>> linkKind = "vxcan_fd";
      attribute :>> protocol = "can_fd";
      attribute :>> mtu = 72;
      attribute :>> payloadBytes = 24;
      attribute :>> endpoints = ("eeCentralComputer", "eeActuationECU");
    }

    part :>> zoneRouteSpec {
      attribute :>> route = EEVehicleNetworkRouteIdentity::zoneControllerRoute;
      attribute :>> hopElements = ("eeCentralComputer", "eeEthernetBackbone", "eeActuationZoneController", "eeActuationZoneCANFDBus", "eeActuationECU");
    }

    part :>> directRouteSpec {
      attribute :>> route = EEVehicleNetworkRouteIdentity::directLinkRoute;
      attribute :>> hopElements = ("eeCentralComputer", "eeDirectCANFDLink", "eeActuationECU");
    }

    part :>> scoreReplayerBinding {
      attribute :>> configRole = "replayer_publisher";
      attribute :>> outputFilename = "mw_com_config_replayer.json";
      attribute :>> applicationId = 3412;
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
      attribute :>> applicationId = 3413;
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
      attribute :>> commandPayloadBytes = 24;
      attribute :>> checkAlgorithm = "IEEE 802.3 CRC32";
    }

    part :>> payloadLayoutConfigRole {
      attribute :>> roleName = "frame_layout";
      attribute :>> repoPath = "implementation/ee-architecture-bench/contracts/include/de4sdv/ee_bench/driving_command.h";
    }

    part :>> deploymentModelConfigRole {
      attribute :>> roleName = "sysml_bench_deployment_model";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_architecture_verification_evidence.sysml";
    }

    part :>> physicalRealizationConfigRole {
      attribute :>> roleName = "sysml_physical_ee_realization";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_architecture_physical_ee_realization.sysml";
    }

    part :>> variabilityConfigRole {
      attribute :>> roleName = "sysml_variability_configuration";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_architecture_variability_configuration.sysml";
    }

    part :>> requirementsModelConfigRole {
      attribute :>> roleName = "sysml_needs_and_requirements";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_architecture_needs_requirements.sysml";
    }

    part :>> framingModelConfigRole {
      attribute :>> roleName = "sysml_framing";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/ee/ee_architecture_framing.sysml";
    }

    part :>> projectionSerializerConfigRole {
      attribute :>> roleName = "runtime_projection_serializer";
      attribute :>> repoPath = "scripts/generate_ee_bench_artifacts.py";
    }
  }

  dependency eeBenchTopologyRealizesVerificationSystem
    from eeBenchRuntimeTopology to eeVehicleNetworkVerificationSystem;
  dependency eeBenchTopologyBindsConfiguredProduct
    from eeBenchRuntimeTopology to DE4SDV_EEArchitectureVariabilityConfiguration::configuredProduct;
  dependency eeBenchStreamFromDrivingEvidence
    from eeBenchRuntimeTopology to slowerAt30FirstRunEvidence;

  /* ─── Assurance claims, arguments and counter-claims (Phase 10b bounded results) ─── */

  item def EEArchitectureClaim :> AssuranceClaim;

  item def EEArchitectureArgument :> AssuranceArgument;

  item def EEArchitectureCounterClaim :> AssuranceCounterClaim;

  item eeTopologyStructureClaim : EEArchitectureClaim {
    doc /*
     * Answers eeTopologyStructureConcern for EE-CONFIG-001. Both routes
     * coexist in one topology across the phase 8 realizations and every run
     * configuration (REQ-EE-001). The routes go through the Ethernet backbone
     * and actuation zone controller, and over the direct CAN FD link. The
     * topology holds one central computer, two zone controllers, one Ethernet
     * backbone and a CAN bus in each zone. It also holds a direct link
     * passing no zone controller. Supported as bounded virtual-vehicle
     * verification by EVID-EE-018 (campaign EE-S2-20261129 at commit
     * 95d63671).
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
    comment /*
       * Requires the retained inspection record cited by its argument, bound
       * to EE-CONFIG-001 and its receipt; excludes a second topology, E/E
       * variability across members and hardware wiring effects.
       */
  }

  item eeCommandRouteExchangeClaim : EEArchitectureClaim {
    doc /*
     * Answers eeCommandRouteExchangeConcern for EE-CONFIG-001 on the virtual
     * vehicle. Across every judged run on both routes, driving commands enter
     * only from the Eclipse S-CORE path (REQ-EE-002). In every judged run,
     * they traverse only the active route's elements (REQ-EE-003). Commands
     * unaffected by faults arrive once, in order and unchanged (REQ-EE-004).
     * In fault-free runs, every command arrives within 50 ms of
     * virtual-vehicle simulation time (REQ-EE-005). Supported as bounded
     * virtual-vehicle verification by EVID-EE-001 to EVID-EE-017 (campaign
     * EE-S2-20261129 at commit 95d63671).
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
    comment /*
       * Requires the retained judged run records cited by its argument, bound
       * to EE-CONFIG-001 and its receipt; excludes hardware timing budgets,
       * competing network load and traffic shaping.
       */
  }

  item eeCommandItemClaim : EEArchitectureClaim {
    doc /*
     * Answers eeCommandItemConcern for EE-CONFIG-001. Every element on both
     * routes passes issueTime, sequenceCount and checkValue unchanged as
     * received and computes no detection part anew (REQ-EE-007). Supported as
     * bounded verification by EVID-EE-019 and the 12 SC-EE-003 run records.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
    comment /*
       * Requires both the realization/code analysis record and the retained
       * SC-EE-003 fault-run records cited by its argument, bound to
       * EE-CONFIG-001 and its receipt; excludes cryptographic link protection
       * and freedom-from-interference claims.
       */
  }

  item eeNetworkFaultResponseClaim : EEArchitectureClaim {
    doc /*
     * Answers eeNetworkFaultResponseConcern for EE-CONFIG-001 on the virtual
     * vehicle. Across every judged run on both routes, the actuation ECU
     * applies each valid driving command before the stop response starts
     * (REQ-EE-006). Before the stop response, it outputs only the last
     * applied valid command and never an invalid command (REQ-EE-008). Once
     * more than 200 ms of virtual-vehicle simulation time pass without a
     * valid command, it latches the 4 m/s² stop response (REQ-EE-009). That
     * latch occurs within (200 ms, 300 ms] of virtual-vehicle simulation
     * time. Supported as bounded verification by EVID-EE-001 to EVID-EE-017
     * (campaign EE-S2-20261129 at commit 95d63671).
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
    comment /*
       * Requires the retained judged run records cited by its argument, bound
       * to EE-CONFIG-001 and its receipt; excludes closed-loop driving
       * simulation, sensor feedback from CAN and any safety argument.
       */
  }

  item eeRouteVerdictClaim : EEArchitectureClaim {
    doc /*
     * Answers eeRouteVerdictConcern for EE-CONFIG-001 on the virtual vehicle.
     * Each of REQ-EE-001 to REQ-EE-010 yields an explicit pass or fail
     * verdict on each route, supporting the lifecycle admission decision.
     * Each verdict binds the route, topology, startup network identity
     * (REQ-EE-010), recorded command stream revision, model revision and
     * EE-CONFIG-001 with its receipt. A fail stays a recorded result.
     * Supported as bounded verification by VC-EE-001 to VC-EE-010 (10/10
     * pass) from EE-S2-20261129.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
    comment /*
       * Requires the retained run and inspection records cited by its
       * argument, bound to EE-CONFIG-001 and its receipt; excludes a run in
       * which commands merely arrive without criterion verdicts, hardware
       * timing claims and product-line member admission.
       */
  }

  item eeTopologyStructureArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-001 from VC-EE-001's retained realization and
     * configuration inspection record; holds once VC-EE-001 yields pass,
     * fails on fail, and stays open on inconclusive or error.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCommandRouteExchangeArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-002 to REQ-EE-005 from VC-EE-002 to VC-EE-005's retained
     * judged run records across both routes. It holds once all four cases
     * yield pass, fails on any fail, and stays open on inconclusive or error.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCommandItemArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-007 from VC-EE-007's realization analysis and retained
     * SC-EE-003 fault-run records across both routes. It holds once VC-EE-007
     * yields pass, fails on fail, and stays open on inconclusive or error.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeNetworkFaultResponseArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-006, REQ-EE-008 and REQ-EE-009 from VC-EE-006, VC-EE-008
     * and VC-EE-009's retained judged run records across both routes. It
     * holds once all three cases yield pass, fails on any fail, and stays
     * open on inconclusive or error.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeRouteVerdictArgument : EEArchitectureArgument {
    doc /*
     * Argues REQ-EE-001 to REQ-EE-010 from VC-EE-001 to VC-EE-010's retained
     * inspection, analysis and judged run records across both routes. It
     * holds once every cited case yields pass, fails on any fail, and stays
     * open on inconclusive or error.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCounterClaimRunThatArrivesIsNoVerdict : EEArchitectureCounterClaim {
    doc /*
     * A run in which commands arrive is not an answer. Every INC-EE-001
     * requirement needs an explicit pass or fail verdict on each route
     * against its pre-agreed criteria (eeArchitectureQuestion).
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCounterClaimSoftwareTestbedOnlyNoTiming : EEArchitectureCounterClaim {
    doc /*
     * A software testbed stands in for the vehicle network in function only.
     * Every measured interval counts on the virtual-vehicle clock and holds
     * for that testbed alone (asmEESoftwareTestbedStandsIn).
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCounterClaimNoHardwareEffectsOrTimingBudget : EEArchitectureCounterClaim {
    doc /*
     * No hardware timing budget, latency or jitter guarantee, clock
     * synchronization, physical-layer CAN bit timing or microcontroller
     * timing claim follows from any case (eeTimingOutOfScope).
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCounterClaimNoSafetyOrCompliance : EEArchitectureCounterClaim {
    doc /*
     * No safety argument, freedom-from-interference claim, compliance claim,
     * type-approval claim or certification claim follows from any case
     * (eeSafetyClaimOutOfScope).
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCounterClaimNoSensorDataOrClosedLoop : EEArchitectureCounterClaim {
    doc /*
     * INC-EE-001 tests no CAN sensor feedback (such as vehicle speed) to the
     * central computer (eeSensorDataOutOfScope). It also tests no closed-loop
     * simulator feedback through the vehicle network.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCounterClaimNoMemberProductOrAdmission : EEArchitectureCounterClaim {
    doc /*
     * EE-CONFIG-001 is no member product. Even passing verdicts do not admit
     * the reference vehicle network into the governed product-line scope
     * without the phase 11 lifecycle decision (gapEENetworkInProductLine).
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCounterClaimRecordedStreamUnbound : EEArchitectureCounterClaim {
    doc /*
     * Campaign EE-S2-20261129 executed the first 50 accepted commands of the
     * retained INC-DRIVING-002 S1 stream (slowerAt30FirstRunEvidence,
     * EVID-DRIVING-007, sha256 verified) across all 17 runs. Execution of the
     * remaining 512 commands and formal closure of gapEERecordedCommandStream
     * stay bounded to this 50-command slice until phase 11 disposition.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
  }

  item eeCounterClaimEnvironmentOpenNoVerdict : EEArchitectureCounterClaim {
    doc /*
     * Campaign EE-S2-20261129 at commit 95d63671 produced bounded pass
     * verdicts for VC-EE-001 to VC-EE-010 (EVID-EE-001 to EVID-EE-019).
     * However, residual testbed limits remain recorded in
     * gapEEVerificationEnvironmentOpen, and formal gap disposition stays in
     * phase 11. Those limits include rootless podman run launch rather than
     * vxedge vehicle up, and C++20 unit-test coverage of kDelay and 0-deg
     * fallback. They also include the single host monotonic clock and no
     * phase 4 operational validation.
     */
    ref part :>> claimSubject : EEVehicleNetworkVerificationBench;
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
     * The assurance structure of INC-EE-001 with Phase 10b retained evidence.
     * It shows five claims, five supporting arguments citing VC-EE-001 to
     * VC-EE-010, and both evidence record schemas. It also shows the 19
     * retained records of campaign EE-S2-20261129 (EVID-EE-001 to
     * EVID-EE-019), the verification bench and the verification-environment
     * gap. Eight counter-claims bind to the framing non-claims and open gaps.
     * Frames the phase 1 concern eeRouteVerdictConcern in its own domain.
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
    expose eeZoneNominalRunEvidence;
    expose eeDirectNominalRunEvidence;
    expose eeZoneBackboneLossRunEvidence;
    expose eeZoneBackboneDelayRunEvidence;
    expose eeZoneBackboneRepetitionRunEvidence;
    expose eeZoneBackboneCorruptionRunEvidence;
    expose eeZoneBackboneLinkDownRunEvidence;
    expose eeZoneCanLossRunEvidence;
    expose eeZoneCanDelayRunEvidence;
    expose eeZoneCanRepetitionRunEvidence;
    expose eeZoneCanCorruptionRunEvidence;
    expose eeZoneCanLinkDownRunEvidence;
    expose eeDirectLossRunEvidence;
    expose eeDirectDelayRunEvidence;
    expose eeDirectRepetitionRunEvidence;
    expose eeDirectCorruptionRunEvidence;
    expose eeDirectLinkDownRunEvidence;
    expose eeTopologyAndConfigInspectionEvidence;
    expose eeTransitDetectionPartsAnalysisEvidence;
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

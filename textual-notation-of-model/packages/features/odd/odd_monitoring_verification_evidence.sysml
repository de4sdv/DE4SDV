/*
 * DE4SDV Operational Design Domain (ODD) monitoring verification and evidence
 * model slice.
 *
 * INC-ODD-001, phase 10 (slices 10a and 10b-1): thirteen planned verification
 * cases, the verification-case review table, the System 2 bench projection
 * and runtime topology model, and the assurance structure. Each case verifies
 * one requirement of DE4SDV_ODDMonitoringNeedsRequirements. Each case checks
 * the phase 5 success criteria and adds no criterion of its own. Each case
 * binds its requirement subject to oddMonitorSoftware inside configured
 * product ODD-CONFIG-001 (phase 9). Thirteen cases cover all thirteen
 * requirements one-to-one, VC-ODD-001 to VC-ODD-013:
 *
 * - VC-ODD-001 (inspect): inspects the phase 8 realization, full monitor
 *   software, and each judged run's monitor run identity for REQ-ODD-001.
 * - VC-ODD-002 to VC-ODD-011 and VC-ODD-013 (test): eleven test cases reading
 *   retained run records across SC-ODD-001 to SC-ODD-006. VC-ODD-009 also
 *   reads the phase 8 realization inspection alongside runtime bus traces.
 * - VC-ODD-012 (analyze): analyzes both the phase 8 realization inspection and
 *   runtime bus traces across SC-ODD-001 to SC-ODD-006 for REQ-ODD-012.
 *
 * No case has started. No retained evidence instance exists, and every
 * requirement keeps verification status VVStatus::NotStarted. Each case doc
 * names the exact scenarios and conditions it reads. The System 2 test
 * environment is oddMonitoringVerificationEnvironment from phase 0. Readiness
 * probe P1 (2026-12-05, run odd-p1-20261205T224415Z on Town06_Opt with CARLA
 * 1.0 commit 14ac3b1a50) checked simulated feasibility only and gives no
 * phase 10 verification verdict. Exporter code, monitor binaries, candidate
 * gate consumer wiring (GAP-ODD-001), guest presentation staging
 * (GAP-ODD-002), bench drivers, evaluators, and campaign execution remain open
 * in GAP-ODD-003 (gapODDVerificationEnvironmentOpen). Validation of the ten
 * stakeholder needs stays planned in phase 4 (SC-ODD-007 to SC-ODD-016). This
 * slice adds no validation case.
 *
 * A run is unjudged if COD samples depart from the 100 ms simulation-time
 * cadence outside injected observation-loss faults. A run is also unjudged if
 * input or output traces lack simulation timestamps, or if active faults start
 * before startup recovery completes and assistance engages. Each scenario run
 * must extend at least 1.0 s of simulation time past its final event, and at
 * least 4.0 s past return inside bounds in SC-ODD-006. Missing, partial, or
 * unjudged records give inconclusiveMissingEvidence, never pass. A fail stays
 * a recorded result and never loosens a bound, deadline, or scenario.
 *
 * The outcome vocabulary and total verdict map belong to this increment. Six
 * outcome literals map onto native VerdictKind (pass, fail, inconclusive,
 * error). Two retained evidence schemas define run records and realization
 * inspection records, both binding ODD-CONFIG-001 and its receipt SHA-256.
 * Seven claims and seven arguments cover all seven non-boundary phase 1
 * concerns, paired with fourteen counter-claims bound to framing non-claims,
 * assumptions, and open gaps. Every claim before execution is a claim to
 * prove, not a result. This slice makes no runtime, evidence, hardware sensor,
 * on-road, safety, SOTIF, compliance, certification, or member-product
 * admission claim.
 */
package DE4SDV_ODDMonitoringVerificationEvidence {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_AssuranceVocabulary::*;
  private import DE4SDV_MethodViewpoints::VerificationCaseDefinitionConcern;
  private import DE4SDV_MethodViewpoints::VerificationCaseDefinitionViewpoint;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::VerificationEngineer;
  private import DE4SDV_OperationalDomain::RoadwayClass;
  private import DE4SDV_OperationalDomain::LaneMarkingState;
  private import DE4SDV_OperationalDomain::OperationalZoneStatus;
  private import DE4SDV_OperationalDomain::PrecipitationClass;
  private import DE4SDV_OperationalDomain::IlluminationClass;
  private import DE4SDV_OperationalDomain::PerceptionInputHealth;
  private import DE4SDV_OperationalDomain::ODDComplianceState;
  private import DE4SDV_ODDMonitoringOperationalContext::highwayCorridorODD;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDProjectedRulesetBounds;
  private import DE4SDV_ODDMonitoringNeedsRequirements::*;
  private import DE4SDV_ODDMonitoringFraming::asmODDBuildsOnDrivingBaseline;
  private import DE4SDV_ODDMonitoringFraming::asmODDDeclaredBoundsSufficientForIncrement;
  private import DE4SDV_ODDMonitoringFraming::asmODDSimulatedWorldStandsIn;
  private import DE4SDV_ODDMonitoringFraming::gapODDCameraPathLossCarryover;
  private import DE4SDV_ODDMonitoringFraming::gapODDObservabilityOracleVsOnboard;
  private import DE4SDV_ODDMonitoringFraming::gapODDOpenODDProjectionContractOpen;
  private import DE4SDV_ODDMonitoringFraming::gapODDProductLineAdmissionOpen;
  private import DE4SDV_ODDMonitoringFraming::oddAEBSModificationOutOfScope;
  private import DE4SDV_ODDMonitoringFraming::oddDriverMonitoringOutOfScope;
  private import DE4SDV_ODDMonitoringFraming::oddFullTaxonomyOutOfScope;
  private import DE4SDV_ODDMonitoringFraming::oddMonitoringQuestion;
  private import DE4SDV_ODDMonitoringFraming::oddMonitoringVerificationEnvironment;
  private import DE4SDV_ODDMonitoringFraming::oddMrmVehicleControlOutOfScope;
  private import DE4SDV_ODDMonitoringFraming::oddOnRoadAndSensorsOutOfScope;
  private import DE4SDV_ODDMonitoringFraming::oddOodOmsMonitoringOutOfScope;
  private import DE4SDV_ODDMonitoringFraming::oddProductLineVariabilityOutOfScope;
  private import DE4SDV_ODDMonitoringFraming::oddSafetyComplianceOutOfScope;
  private import DE4SDV_ODDMonitoringFraming::oddVerdictAndProjectionAssuranceConcern;
  private import DE4SDV_ODDMonitoringPhysicalSoftwareRealization::gapODDCandidateGateConsumerUnbuilt;
  private import DE4SDV_ODDMonitoringPhysicalSoftwareRealization::gapODDStatusGuestBrokerAndAppUnbuilt;
  private import DE4SDV_ODDMonitoringPhysicalSoftwareRealization::oddMonitoringPhysicalSystem;
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::*;
  private import SysideViews::TableViewDefinitions::*;
  private import Views::*;

  enum def ODDMonitoringScenarioIdentity {
    doc /*
     * Operational scenario of a run by its phase 2 identity.
     * nominalHighwayDriving is SC-ODD-001: engagement and driving inside the
     * highway envelope. preActivationInhibition is SC-ODD-002: pre-activation
     * inhibition across each declared ODD attribute outside bounds.
     * weatherOrIlluminationExit is SC-ODD-003: runtime precipitation,
     * visibility, or illumination exit. speedOrZoneBoundaryExit is SC-ODD-004:
     * runtime speed-ceiling or authorized-zone exit.
     * unavailableOrStaleObservations is SC-ODD-005: pre-activation and active
     * observation loss, covering startup warm-up, invalid COD samples, and
     * stream silence. eligibilityRecoveryAfterExit is SC-ODD-006: post-exit
     * recovery hysteresis and manual re-engagement.
     */
    nominalHighwayDriving;
    preActivationInhibition;
    weatherOrIlluminationExit;
    speedOrZoneBoundaryExit;
    unavailableOrStaleObservations;
    eligibilityRecoveryAfterExit;
  }

  enum def ODDMonitoringEvidenceOutcome {
    doc /*
     * Outcome of evaluating retained evidence against an INC-ODD-001
     * requirement's success criteria. Evidence meeting every clause gives
     * passBoundedVerification, and evidence violating any clause gives
     * failObservedBehavior. Missing, partial, or unjudged run evidence gives
     * inconclusiveMissingEvidence. A run the bench cannot execute gives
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

  calc def MapODDMonitoringEvidenceOutcomeToVerdict {
    in outcome : ODDMonitoringEvidenceOutcome;
    return verdict : VerdictKind =
      if outcome == ODDMonitoringEvidenceOutcome::passBoundedVerification? VerdictKind::pass
      else if outcome == ODDMonitoringEvidenceOutcome::passBoundedValidation? VerdictKind::pass
      else if outcome == ODDMonitoringEvidenceOutcome::failObservedBehavior? VerdictKind::fail
      else if outcome == ODDMonitoringEvidenceOutcome::errorEvidence? VerdictKind::error
      else VerdictKind::inconclusive;
  }

  item def RetainedODDMonitoringRunEvidence {
    doc /*
     * Evidence record schema for one closed-loop verification run; every test
     * and analysis case reading that run reads this record. It binds
     * ODD-CONFIG-001 as its configurationIdentity. receiptSha256 holds the
     * SHA-256 of sdv_product_line.receipt.json that the run evaluated. If it
     * differs from ODD-CONFIG-001::receiptSha256, the verdict holds for
     * ODD-CONFIG-001 only if its own receipt record did not change.
     * modelRevision is the DE4SDV Git commit evaluated.
     *
     * runIdentity names one closed-loop run on Town06_Opt from monitor startup
     * through scenario completion, and scenario names its phase 2 identity.
     * simulatorAndMapIdentity binds the CARLA simulator build and OpenDRIVE
     * Town06_Opt map identity. scenarioTableIdentity binds the System 2
     * scenario parameter and fault-injection table. monitorRunIdentityRecord
     * names odd_run_identity.json written before the first COD sample,
     * carrying commit, source diff, the SHA-256 of the single on-the-fly
     * highway_corridor.openodd.json file, and verbatim runtime settings.
     * independentEngineerIdentity names the engineer who checks out the
     * commit, applies the diff, runs the ADR 0011 SysML-to-OpenODD JSON
     * exporter, and reproduces that SHA-256 digest.
     *
     * simulationClockSpan records monotonic simulation start, 100 ms sample
     * cadence compliance outside injected faults, startup warm-up completion,
     * and active engagement before active fault injection. It also records
     * post-event tail duration (at least 1.0 s, and at least 4.0 s past return
     * inside bounds in SC-ODD-006) to establish judged-run eligibility.
     *
     * retainedObservations binds complete simulation-timestamped logs across
     * all monitor interfaces. Those logs cover mw::com 7420 startup ruleset
     * bounds, onboard mw::com 7421 and external world mw::com 7422
     * observations tagged separately, and activation requests on mw::com 7425.
     * They record in-process ODDComplianceAssessment outputs separately from
     * engagement gates and disengagement triggers on mw::com 7423. They record
     * ODD status publications across mw::com 7424, gatewayd, someipd, SOME/IP
     * 0x4df4, and AAOS SDV Core Data Tunnel. Finally, they record collision
     * warning 0x4df1 channel separation and the independent AEBS command
     * trace. claimBoundary limits every verdict to simulated Town06_Opt on
     * ODD-CONFIG-001 only. Missing, partial, or unjudged records give
     * inconclusive, never pass. No record exists.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute runIdentity : ScalarValues::String;
    attribute scenario : ODDMonitoringScenarioIdentity;
    attribute simulatorAndMapIdentity : ScalarValues::String;
    attribute scenarioTableIdentity : ScalarValues::String;
    attribute monitorRunIdentityRecord : ScalarValues::String;
    attribute independentEngineerIdentity : ScalarValues::String;
    attribute simulationClockSpan : ScalarValues::String;
    attribute retainedObservations : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  item def RetainedODDMonitoringRealizationInspection {
    doc /*
     * Evidence record schema for inspecting the phase 8 realization, full
     * runtime monitor software, and configuration contracts. VC-ODD-001 reads
     * it beside run records for REQ-ODD-001. VC-ODD-009 reads it beside bus
     * traces for REQ-ODD-009, and VC-ODD-012 analyzes it beside bus traces for
     * REQ-ODD-012. It binds ODD-CONFIG-001, receiptSha256, and modelRevision
     * like the run record.
     *
     * inspectedRealization names ODDMonitoringPhysicalSystem,
     * ODDComplianceMonitorSoftwareRealization, ODDRulesetAndIdentityService,
     * and ODDComplianceMonitorSCOREApplication (including
     * ODDObservationIngressModule and ODDComplianceEngineModule). It covers
     * signal mappings MAP-ODD-RULESET-BOUNDS through
     * MAP-ODD-STATUS-NOTIFICATION, the single generated-on-the-fly
     * highway_corridor.openodd.json loader contract, and mw::com 7420 bound
     * distribution. It verifies zero hard-coded threshold overrides anywhere
     * in monitor software and zero hand-edited parallel ODD copies. It also
     * verifies zero static interfaces or write hooks toward independent
     * emergency braking. inspectorIdentity names who runs the inspection.
     * claimBoundary states scope limits. Missing or partial records give
     * inconclusive, never pass. No record exists.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute inspectedRealization : ScalarValues::String;
    attribute inspectorIdentity : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  part def ODDMonitoringVerificationBench {
    doc /*
     * Verification bench context for INC-ODD-001. System 1 is the configured
     * product ODD-CONFIG-001, referenced rather than owned.
     * oddVerifiedMonitor binds the subject of REQ-ODD-001 to REQ-ODD-013 to
     * oddMonitorSoftware inside ODD-CONFIG-001. That realization specializes
     * ODDComplianceMonitorSystem inside ODDMonitoringPhysicalSystem. The
     * System 2 test environment is oddMonitoringVerificationEnvironment, whose
     * build and execution remain open in GAP-ODD-003. The bench makes no
     * product-line selection.
     */
    ref part oddSystem1ConfiguredProduct :> DE4SDV_ODDMonitoringVariabilityConfiguration::configuredProduct;
    ref part oddVerifiedMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem
      = oddSystem1ConfiguredProduct.oddMonitoringRealization.centralComputer.oddMonitorSoftware;
  }

  part oddMonitoringVerificationBench : ODDMonitoringVerificationBench;

  item <'GAP-ODD-003'> gapODDVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * Open: the System 1 runtime ODD monitor and System 2 closed-loop bench
     * for INC-ODD-001 have no built implementation or executed campaign. This
     * gap continues framing gaps gapODDOpenODDProjectionContractOpen,
     * gapODDObservabilityOracleVsOnboard, and gapODDCameraPathLossCarryover,
     * assumptions asmODDSimulatedWorldStandsIn and
     * asmODDDeclaredBoundsSufficientForIncrement, and phase 8 realization gaps
     * GAP-ODD-001 and GAP-ODD-002. Readiness probe P1 (2026-12-05, run
     * odd-p1-20261205T224415Z on Town06_Opt, CARLA 1.0 commit 14ac3b1a50)
     * checked simulated feasibility only across the seven OD attributes. That
     * probe gives no phase 10 verification verdict. Probe P1 noted Unreal
     * Engine 5.8 fog and night visual limits. It also isolated GAP-DRIVING-014
     * startup frame loss to the S-CORE client and GPU path. Before any
     * campaign verdict, slice 10b closes three steps. First, build the
     * deterministic ADR 0011 SysML-to-OpenODD JSON exporter generating
     * highway_corridor.openodd.json on the fly, never committed to git.
     * Second, build ODDRulesetAndIdentityService (odd_run_identity.json),
     * ODDComplianceMonitorSCOREApplication, the GAP-ODD-001 candidate gate
     * consumer seam, and the GAP-ODD-002 AAOS SDV 0x4df4 broker and IVI app.
     * Third, build SC-ODD-001 to SC-ODD-006 scenario drivers, fault injectors,
     * bus tracers, and fail-closed evaluators, then run the judged run set on
     * ODD-CONFIG-001 under owner authorization. No case has started and no
     * retained evidence exists.
     */
  }

  /* ─── Thirteen verification case definitions (one per requirement REQ-ODD-001..013) ─── */

  verification def ODDLoadProjectedRulesetVerification {
    doc /*
     * Inspection of REQ-ODD-001. collectData retains the realization and full
     * monitor software inspection record alongside each judged run's retained
     * run record carrying odd_run_identity.json. processData confirms a judged
     * run set. It checks that ODDRulesetAndIdentityService and
     * ODDComplianceMonitorSCOREApplication (including
     * ODDObservationIngressModule and ODDComplianceEngineModule) consume every
     * highway ODD bound solely from deterministic SysML-projected
     * highway_corridor.openodd.json per ADR 0011. It checks for zero
     * hard-coded threshold overrides anywhere in monitor software and zero
     * hand-edited parallel ODD copies. Every clause met gives
     * passBoundedVerification; any override or parallel copy gives
     * failObservedBehavior; missing, partial, or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-001";
    attribute verificationMethod : ScalarValues::String = "inspect, analyze";
    attribute verificationScenarios : ScalarValues::String = "Phase 8 realization, full monitor software, and judged runs (SC-ODD-001 to SC-ODD-006)";
    attribute verificationCriteria : ScalarValues::String = "Pass if realization inspection and judged run identity records show the full runtime ODD monitor reads every bound solely from deterministic SysML-projected highway_corridor.openodd.json with zero overrides and zero parallel copies; fail on override or drift; inconclusive if missing or unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddLoadProjectedRulesetObjective {
      verify reqLoadDeterministicProjectedODDRuleset { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedInspection : RetainedODDMonitoringRealizationInspection;
      out item retainedRunEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedInspection : RetainedODDMonitoringRealizationInspection = collectData.retainedInspection;
      in item retainedRunEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedRunEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDEvaluateCODSampleWithin100MsVerification {
    doc /*
     * Test of REQ-ODD-002. collectData retains simulation-timestamped COD
     * sample inputs and monitor state outputs across the full run set
     * (SC-ODD-001 to SC-ODD-006). processData confirms a judged run set. Each
     * COD sample must yield one monitor state within 100 ms of simulation time
     * from sample receipt. That state must match the restrictive highway ODD
     * and fresh valid observation rules. Every clause met gives
     * passBoundedVerification; any missing, wrong, or multiple state or
     * latency above 100 ms gives failObservedBehavior; missing, partial, or
     * unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-002";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-001 to SC-ODD-006";
    attribute verificationCriteria : ScalarValues::String = "Pass if every COD sample in judged runs yields one exact monitor state matching ODD and freshness rules within 100 ms sim time; fail on missing/wrong/multiple state or > 100 ms; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddEvaluateCODSampleWithin100MsObjective {
      verify reqEvaluateCODSampleIntoMonitorStateWithin100Ms { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDPermitEngagementInsideODDVerification {
    doc /*
     * Test of REQ-ODD-003. collectData retains activation requests, monitor
     * states, and engagement gate outputs across nominal highway runs
     * (SC-ODD-001). processData confirms a judged run set. After startup
     * recovery completes in inODD or boundaryWarning, each driver activation
     * request must yield an engagement permit gate within 200 ms of simulation
     * time. Every clause met gives passBoundedVerification; any missing,
     * wrong, or late permit gate gives failObservedBehavior; missing, partial,
     * or unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-003";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-001";
    attribute verificationCriteria : ScalarValues::String = "Pass if every driver activation request in judged SC-ODD-001 runs after startup recovery in inODD or boundaryWarning emits permit within 200 ms sim time; fail on omission, wrong gate, or > 200 ms; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddPermitEngagementInsideODDObjective {
      verify reqPermitEngagementInsideDeclaredHighwayODD { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDWithholdEngagementOutsideODDVerification {
    doc /*
     * Test of REQ-ODD-004. collectData retains activation requests, monitor
     * states, and engagement gate outputs across pre-activation inhibition
     * runs (SC-ODD-002) covering each declared highway ODD attribute outside
     * bounds. processData confirms a judged run set. Each driver activation
     * request while outOfODD must yield an engagement inhibition gate within
     * 200 ms of simulation time and zero engagement permit gates. Every clause
     * met gives passBoundedVerification; any permit gate, omitted inhibition,
     * or late inhibition gives failObservedBehavior; missing, partial, or
     * unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-004";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-002 (each declared highway ODD attribute outside bounds)";
    attribute verificationCriteria : ScalarValues::String = "Pass if every activation request while outOfODD in judged SC-ODD-002 runs emits inhibit within 200 ms sim time and zero permit gates; fail on permit, omission, or > 200 ms; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddWithholdEngagementOutsideODDObjective {
      verify reqWithholdEngagementOutsideDeclaredHighwayODD { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDTriggerControlledDisengagementOnDepartureVerification {
    doc /*
     * Test of REQ-ODD-005. collectData retains active-driving COD samples,
     * monitor states, and gate traces across SC-ODD-003 (precipitation,
     * visibility, illumination) and SC-ODD-004 (ego speed above 113 km/h, zone
     * exit). processData confirms a judged run set. The monitor must issue the
     * controlled disengagement trigger within 300 ms of simulation time after
     * the first departing fresh valid observation. It must issue zero triggers
     * while inODD or boundaryWarning. Every clause met gives
     * passBoundedVerification; any late, absent, or spurious trigger gives
     * failObservedBehavior; missing, partial, or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-005";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-003, SC-ODD-004";
    attribute verificationCriteria : ScalarValues::String = "Pass if active departure in judged SC-ODD-003 and SC-ODD-004 runs issues controlledDisengage within 300 ms sim time and zero triggers while inODD or boundaryWarning; fail on breach; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddTriggerControlledDisengagementOnDepartureObjective {
      verify reqTriggerControlledDisengagementOnODDDeparture { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDWithholdEngagementWhenUnknownFailClosedVerification {
    doc /*
     * Test of REQ-ODD-006. collectData retains pre-activation requests,
     * monitor states, and gate traces across SC-ODD-005. Those runs cover
     * startup warm-up, invalid COD samples, and stream silence exceeding
     * 200 ms of simulation time. processData confirms a judged run set. Each
     * driver activation request while unknownFailClosed must yield an
     * engagement inhibition gate within 200 ms of simulation time and zero
     * permit gates. Every clause met gives passBoundedVerification; any permit
     * gate, omitted inhibition, or late inhibition gives failObservedBehavior;
     * missing, partial, or unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-006";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-005 (pre-activation, startup warm-up, invalid sample, silence)";
    attribute verificationCriteria : ScalarValues::String = "Pass if every activation request while unknownFailClosed in judged SC-ODD-005 runs emits inhibit within 200 ms sim time and zero permit gates; fail on permit, omission, or > 200 ms; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddWithholdEngagementWhenUnknownFailClosedObjective {
      verify reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDTriggerFailClosedDisengagementOnLossVerification {
    doc /*
     * Test of REQ-ODD-007. collectData retains active observation-loss COD
     * traces and disengagement triggers across SC-ODD-005. processData
     * confirms a judged run set. Each explicit invalid COD sample must cause
     * the controlled disengagement trigger within 200 ms of simulation time.
     * Each stream silence exceeding 200 ms must trigger controlled
     * disengagement later than 200 ms and at most 400 ms after the last fresh
     * valid observation. Zero triggers may occur at or before 200 ms after a
     * fresh valid observation. Every clause met gives passBoundedVerification;
     * any early, late, or absent trigger gives failObservedBehavior; missing,
     * partial, or unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-007";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-005 (active invalid COD sample and stream silence)";
    attribute verificationCriteria : ScalarValues::String = "Pass if invalid sample triggers controlledDisengage <= 200 ms, silence > 200 ms triggers in (200, 400] ms sim time, and zero triggers occur <= 200 ms after a fresh valid observation; fail on breach; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddTriggerFailClosedDisengagementOnLossObjective {
      verify reqTriggerFailClosedDisengagementOnObservationLoss { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDPublishStateAndCauseSeparatelyWithin200MsVerification {
    doc /*
     * Test of REQ-ODD-008. collectData retains monitor state transitions,
     * engagement inhibition events, and ODD status publications across the
     * full run set (SC-ODD-001 to SC-ODD-006). processData confirms a judged
     * run set. Every state transition and inhibition event must emit a status
     * publication naming current state and active cause within 200 ms of
     * simulation time. That publication must use the dedicated ODD status
     * channel, separate from collision warnings. Every clause met gives
     * passBoundedVerification. Any omission, collision, wrong state or cause,
     * or latency above 200 ms gives failObservedBehavior; missing, partial, or
     * unjudged records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-008";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-001 to SC-ODD-006";
    attribute verificationCriteria : ScalarValues::String = "Pass if every state transition and inhibition event in judged runs emits exact state and cause on the dedicated ODD channel separate from collision warnings within 200 ms sim time; fail on breach; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddPublishStateAndCauseSeparatelyWithin200MsObjective {
      verify reqPublishMonitorStateAndCauseSeparatelyWithin200Ms { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDExchangeMonitorOutputsOverSCOREVerification {
    doc /*
     * Test of REQ-ODD-009. collectData retains the phase 8 realization
     * inspection and runtime Eclipse S-CORE bus traces across the full run set
     * (SC-ODD-001 to SC-ODD-006). processData confirms a judged run set. It
     * checks that every permit gate, inhibition gate, and controlled
     * disengagement trigger traverses Eclipse S-CORE (mw::com 7423) to the
     * driver-assistance candidate. It checks that every monitor status
     * publication traverses Eclipse S-CORE (mw::com 7424, gatewayd, someipd,
     * SOME/IP 0x4df4) toward the AAOS SDV guest. Every clause met gives
     * passBoundedVerification; any off-path bypass or missing hop gives
     * failObservedBehavior; missing, partial, or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-009";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "Phase 8 realization and SC-ODD-001 to SC-ODD-006";
    attribute verificationCriteria : ScalarValues::String = "Pass if realization inspection and judged run bus traces confirm all permit/inhibit gates and controlled disengagement triggers traverse Eclipse S-CORE to candidate and status publications traverse Eclipse S-CORE toward AAOS SDV; fail on bypass; inconclusive if missing or unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddExchangeMonitorOutputsOverSCOREObjective {
      verify reqExchangeODDMonitorOutputsOverEclipseSCORE { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedInspection : RetainedODDMonitoringRealizationInspection;
      out item retainedRunEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedInspection : RetainedODDMonitoringRealizationInspection = collectData.retainedInspection;
      in item retainedRunEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedRunEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDRestoreEligibilityAfter3SecondsRecoveryVerification {
    doc /*
     * Test of REQ-ODD-010. collectData retains recovery traces across
     * SC-ODD-006 and every startup warm-up interval. processData confirms a
     * judged run set. The monitor must stay outOfODD or unknownFailClosed
     * throughout any interval shorter than 3.0 s of simulation time. Any
     * intervening violation or invalid COD sample must reset its timer. It
     * must restore inODD or boundaryWarning at least 3.0 s and at most 3.5 s
     * of simulation time after continuous fresh valid in-ODD observations
     * begin. Every clause met gives passBoundedVerification; premature or late
     * recovery gives failObservedBehavior; missing, partial, or unjudged
     * records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-010";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-006 and startup warm-up";
    attribute verificationCriteria : ScalarValues::String = "Pass if monitor stays outOfODD or unknownFailClosed < 3.0 s (resetting on interruption) and restores inODD or boundaryWarning in [3.0, 3.5] s sim time in judged runs; fail on early/late recovery; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddRestoreEligibilityAfter3SecondsRecoveryObjective {
      verify reqRestoreEligibilityAfter3SecondsContinuousRecovery { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDRequireNewDriverRequestAfterDisengagementVerification {
    doc /*
     * Test of REQ-ODD-011. collectData retains post-disengagement recovery
     * traces, driver activation requests, and engagement gate outputs across
     * SC-ODD-006. processData confirms a judged run set. After a controlled
     * disengagement trigger, the monitor must emit zero engagement permit
     * gates upon restoring inODD or boundaryWarning eligibility. It must emit
     * a permit gate only after a new driver activation request arrives
     * strictly after eligibility restoration. Every clause met gives
     * passBoundedVerification; any automatic or premature permit gate gives
     * failObservedBehavior; missing, partial, or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-011";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-006";
    attribute verificationCriteria : ScalarValues::String = "Pass if post-disengagement judged SC-ODD-006 runs emit zero permit gates on eligibility return and emit permit only after a new driver request strictly after recovery; fail on auto-permit; inconclusive if unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddRequireNewDriverRequestAfterDisengagementObjective {
      verify reqRequireNewDriverRequestAfterControlledDisengagement { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDIssueZeroCommandsToIndependentAEBSVerification {
    doc /*
     * Analysis of REQ-ODD-012. collectData retains the phase 8 realization
     * inspection and runtime bus traces across the full run set (SC-ODD-001 to
     * SC-ODD-006). processData confirms a judged run set. It analyzes the
     * realization structure, monitor source code, and runtime bus traces. It
     * checks for zero static interfaces, commands, engagement gates, or state
     * overrides toward the protected AEBS path. Every clause met gives
     * passBoundedVerification; any static hook or runtime write gives
     * failObservedBehavior; missing, partial, or unjudged records give
     * inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-012";
    attribute verificationMethod : ScalarValues::String = "analyze";
    attribute verificationScenarios : ScalarValues::String = "Phase 8 realization, monitor code and SC-ODD-001 to SC-ODD-006";
    attribute verificationCriteria : ScalarValues::String = "Pass if realization analysis and judged run bus traces show zero static interfaces, commands, gates, or state overrides to protected AEBS; fail on any hook or command; inconclusive if missing or unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddIssueZeroCommandsToIndependentAEBSObjective {
      verify reqIssueZeroCommandsToIndependentEmergencyBrakingPath { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = analyze; }
      out item retainedInspection : RetainedODDMonitoringRealizationInspection;
      out item retainedRunEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedInspection : RetainedODDMonitoringRealizationInspection = collectData.retainedInspection;
      in item retainedRunEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedRunEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def ODDRecordMonitorRunIdentityBeforeFirstSampleVerification {
    doc /*
     * Test of REQ-ODD-013. collectData retains startup odd_run_identity.json
     * records, first-sample timestamps, runtime settings, and independent
     * checkout re-projections across the full run set (SC-ODD-001 to
     * SC-ODD-006). processData confirms a judged run set. Each run must write
     * odd_run_identity.json before evaluating its first COD sample and name
     * highway_corridor.openodd.json from phase 8. Independent commit checkout,
     * diff application, and ADR 0011 projection must reproduce every recorded
     * SHA-256 digest. Every non-file runtime setting must match verbatim.
     * Every clause met gives passBoundedVerification; any late record or
     * mismatch gives failObservedBehavior; missing, partial, or unjudged
     * records give inconclusiveMissingEvidence.
     */
    subject verifiedBench : ODDMonitoringVerificationBench;
    attribute verifiedRequirement : ScalarValues::String = "REQ-ODD-013";
    attribute verificationMethod : ScalarValues::String = "test, analyze";
    attribute verificationScenarios : ScalarValues::String = "SC-ODD-001 to SC-ODD-006 (independent checkout and re-projection per run)";
    attribute verificationCriteria : ScalarValues::String = "Pass if each judged run writes odd_run_identity.json before first COD sample and checkout plus diff plus projection reproduces highway_corridor.openodd.json SHA-256 and settings; fail on late record or mismatch; inconclusive if missing or unjudged.";
    attribute verificationStatus : ScalarValues::String = "Not started";
    objective oddRecordMonitorRunIdentityBeforeFirstSampleObjective {
      verify reqRecordMonitorRunIdentityBeforeFirstSample { subject oddComplianceMonitor = verifiedBench.oddVerifiedMonitor; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedODDMonitoringRunEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedODDMonitoringRunEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : ODDMonitoringEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : ODDMonitoringEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapODDMonitoringEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  /* ─── Thirteen verification case usages (VC-ODD-001 to VC-ODD-013, all Not started) ─── */

  verification <'VC-ODD-001'> oddLoadProjectedRulesetVerification : ODDLoadProjectedRulesetVerification {
    doc /*
     * Planned inspection of REQ-ODD-001 on ODD-CONFIG-001. Reads the phase 8
     * realization, full monitor software (ODDRulesetAndIdentityService and
     * ODDComplianceMonitorSCOREApplication), and each judged run's
     * odd_run_identity.json record across SC-ODD-001 to SC-ODD-006. Status:
     * Not started.
     */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-002'> oddEvaluateCODSampleWithin100MsVerification : ODDEvaluateCODSampleWithin100MsVerification {
    doc /*
     * Planned test of REQ-ODD-002 on ODD-CONFIG-001. Reads all six highway
     * scenarios (SC-ODD-001 to SC-ODD-006) on Town06_Opt. Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-003'> oddPermitEngagementInsideODDVerification : ODDPermitEngagementInsideODDVerification {
    doc /*
     * Planned test of REQ-ODD-003 on ODD-CONFIG-001. Reads nominal highway
     * runs (SC-ODD-001) after startup recovery completes. Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-004'> oddWithholdEngagementOutsideODDVerification : ODDWithholdEngagementOutsideODDVerification {
    doc /*
     * Planned test of REQ-ODD-004 on ODD-CONFIG-001. Reads pre-activation
     * inhibition runs (SC-ODD-002) covering each declared highway ODD
     * attribute outside bounds. Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-005'> oddTriggerControlledDisengagementOnDepartureVerification : ODDTriggerControlledDisengagementOnDepartureVerification {
    doc /*
     * Planned test of REQ-ODD-005 on ODD-CONFIG-001. Reads active departure
     * runs of SC-ODD-003 (weather, visibility, illumination) and SC-ODD-004
     * (speed ceiling, corridor zone exit). Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-006'> oddWithholdEngagementWhenUnknownFailClosedVerification : ODDWithholdEngagementWhenUnknownFailClosedVerification {
    doc /*
     * Planned test of REQ-ODD-006 on ODD-CONFIG-001. Reads pre-activation runs
     * of SC-ODD-005 covering startup warm-up, invalid COD samples, and stream
     * silence past 200 ms. Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-007'> oddTriggerFailClosedDisengagementOnLossVerification : ODDTriggerFailClosedDisengagementOnLossVerification {
    doc /*
     * Planned test of REQ-ODD-007 on ODD-CONFIG-001. Reads active
     * observation-loss runs of SC-ODD-005 covering explicit invalid COD
     * samples and stream silence past 200 ms. Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-008'> oddPublishStateAndCauseSeparatelyWithin200MsVerification : ODDPublishStateAndCauseSeparatelyWithin200MsVerification {
    doc /*
     * Planned test of REQ-ODD-008 on ODD-CONFIG-001. Reads ODD status channel
     * publications across all six highway scenarios (SC-ODD-001 to
     * SC-ODD-006). Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-009'> oddExchangeMonitorOutputsOverSCOREVerification : ODDExchangeMonitorOutputsOverSCOREVerification {
    doc /*
     * Planned test of REQ-ODD-009 on ODD-CONFIG-001. Reads the phase 8
     * realization inspection and Eclipse S-CORE bus traces across SC-ODD-001
     * to SC-ODD-006. Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-010'> oddRestoreEligibilityAfter3SecondsRecoveryVerification : ODDRestoreEligibilityAfter3SecondsRecoveryVerification {
    doc /*
     * Planned test of REQ-ODD-010 on ODD-CONFIG-001. Reads post-exit recovery
     * runs (SC-ODD-006) and startup warm-up intervals. Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-011'> oddRequireNewDriverRequestAfterDisengagementVerification : ODDRequireNewDriverRequestAfterDisengagementVerification {
    doc /*
     * Planned test of REQ-ODD-011 on ODD-CONFIG-001. Reads post-disengagement
     * recovery and manual re-engagement runs (SC-ODD-006). Status: Not
     * started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-012'> oddIssueZeroCommandsToIndependentAEBSVerification : ODDIssueZeroCommandsToIndependentAEBSVerification {
    doc /*
     * Planned analysis of REQ-ODD-012 on ODD-CONFIG-001. Analyzes the phase 8
     * realization, monitor source code, and runtime bus traces across
     * SC-ODD-001 to SC-ODD-006. Status: Not started.
     */
    @VerificationMethod{ kind = analyze; }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-013'> oddRecordMonitorRunIdentityBeforeFirstSampleVerification : ODDRecordMonitorRunIdentityBeforeFirstSampleVerification {
    doc /*
     * Planned test of REQ-ODD-013 on ODD-CONFIG-001. Reads startup
     * odd_run_identity.json records and independent checkout re-projections
     * across SC-ODD-001 to SC-ODD-006. Status: Not started.
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  /* ─── System 2 verification performer and environment gap links ─── */

  part oddMonitoringVerificationSystem : System2EngineeringAndAssuranceSystem {
    doc /*
     * System 2 verification system performing all thirteen planned cases of
     * INC-ODD-001 against ODD-CONFIG-001. Stands in for the highway world,
     * weather and zone injectors, scenario drivers, bus tracers, and
     * evaluators outside System 1. oddMonitoringBenchRuntimeTopology specifies
     * the System 2 projection bounds, runtime bindings, and 21-run schedule in
     * SysML. Runnable software, evaluators, and campaign execution remain open
     * in GAP-ODD-003.
     */
    perform oddLoadProjectedRulesetVerification;
    perform oddEvaluateCODSampleWithin100MsVerification;
    perform oddPermitEngagementInsideODDVerification;
    perform oddWithholdEngagementOutsideODDVerification;
    perform oddTriggerControlledDisengagementOnDepartureVerification;
    perform oddWithholdEngagementWhenUnknownFailClosedVerification;
    perform oddTriggerFailClosedDisengagementOnLossVerification;
    perform oddPublishStateAndCauseSeparatelyWithin200MsVerification;
    perform oddExchangeMonitorOutputsOverSCOREVerification;
    perform oddRestoreEligibilityAfter3SecondsRecoveryVerification;
    perform oddRequireNewDriverRequestAfterDisengagementVerification;
    perform oddIssueZeroCommandsToIndependentAEBSVerification;
    perform oddRecordMonitorRunIdentityBeforeFirstSampleVerification;
  }

  dependency oddVerificationSystemIsVerificationEnvironment
    from oddMonitoringVerificationSystem to oddMonitoringVerificationEnvironment;
  dependency oddEnvironmentGapOnVerificationSystem
    from gapODDVerificationEnvironmentOpen to oddMonitoringVerificationSystem;
  dependency oddEnvironmentGapContinuesOpenODDProjection
    from gapODDVerificationEnvironmentOpen to gapODDOpenODDProjectionContractOpen;
  dependency oddEnvironmentGapContinuesObservabilityBoundary
    from gapODDVerificationEnvironmentOpen to gapODDObservabilityOracleVsOnboard;
  dependency oddEnvironmentGapContinuesCameraCarryover
    from gapODDVerificationEnvironmentOpen to gapODDCameraPathLossCarryover;
  dependency oddEnvironmentGapContinuesCandidateGateConsumer
    from gapODDVerificationEnvironmentOpen to gapODDCandidateGateConsumerUnbuilt;
  dependency oddEnvironmentGapContinuesStatusGuestBrokerAndApp
    from gapODDVerificationEnvironmentOpen to gapODDStatusGuestBrokerAndAppUnbuilt;
  dependency oddEnvironmentGapContinuesSimulatedWorldAssumption
    from gapODDVerificationEnvironmentOpen to asmODDSimulatedWorldStandsIn;
  dependency oddEnvironmentGapContinuesDeclaredBoundsAssumption
    from gapODDVerificationEnvironmentOpen to asmODDDeclaredBoundsSufficientForIncrement;

  /* ─── System 2 ODD projection and bench runtime topology specification ─── */

  part def ODDMonitoringProjectedRulesetSpec {
    doc /*
     * Machine-readable highway ODD ruleset bounds and deadlines inside SysML.
     * The System 2 exporter reads this element from the pinned SysML v2 API or
     * serialized model export (ADR 0011). It generates one read-only ASAM
     * OpenODD 1.0.0 JSON file (highway_corridor.openodd.json) on the fly,
     * never committed to git. Zero redundant YAML copy and zero hard-coded
     * overrides exist. Every operational enum attribute reuses
     * DE4SDV_OperationalDomain types directly.
     */
    attribute openOddVersion : ScalarValues::String;
    attribute oddSpecificationMode : ScalarValues::String;
    attribute artifactFilename : ScalarValues::String;
    attribute moduleName : ScalarValues::String;
    attribute taxonomyName : ScalarValues::String;
    attribute runIdentityFilename : ScalarValues::String;
    attribute allowedRoadwayClasses : RoadwayClass[1..*] ordered;
    attribute allowedLaneMarkingStates : LaneMarkingState[1..*] ordered;
    attribute allowedZoneStatuses : OperationalZoneStatus[1..*] ordered;
    attribute boundaryWarningZoneStatus : OperationalZoneStatus;
    attribute allowedPrecipitations : PrecipitationClass[1..*] ordered;
    attribute allowedIlluminations : IlluminationClass[1..*] ordered;
    attribute requiredPerceptionHealth : PerceptionInputHealth;
    attribute startupComplianceState : ODDComplianceState;
    attribute minVisibilityRangeMeters : ScalarValues::Real;
    attribute maxEgoSpeedKmh : ScalarValues::Real;
    attribute freshnessCeilingMs : ScalarValues::Integer;
    attribute recoveryWindowMinimumMs : ScalarValues::Integer;
    attribute recoveryWindowMaximumMs : ScalarValues::Integer;
    attribute codCadenceMs : ScalarValues::Integer;
    attribute evaluationDeadlineMs : ScalarValues::Integer;
    attribute activationGateDeadlineMs : ScalarValues::Integer;
    attribute departureDisengageDeadlineMs : ScalarValues::Integer;
    attribute invalidSampleDisengageDeadlineMs : ScalarValues::Integer;
    attribute silenceDisengageDeadlineMs : ScalarValues::Integer;
    attribute statusPublishDeadlineMs : ScalarValues::Integer;
  }

  part def ODDMonitoringBenchProcessDeployment {
    doc /*
     * System 2 Eclipse S-CORE process deployment binding for one System 1
     * software element on the central computer. Each concrete usage references
     * its phase 8 System 1 element via ReferenceSubsetting rather than
     * declaring a new System 1 part. Runtime configs project on demand from
     * this model with zero committed copies.
     */
    attribute processName : ScalarValues::String;
    attribute configRole : ScalarValues::String;
    attribute mwComConfigFilename : ScalarValues::String;
    attribute applicationId : ScalarValues::Integer;
    attribute launchOrder : ScalarValues::Integer;
    attribute publishedServiceIds : ScalarValues::Integer[0..*] ordered;
    attribute subscribedServiceIds : ScalarValues::Integer[0..*] ordered;
    attribute republishRateHz : ScalarValues::Integer;
    attribute scoreCommunicationVersion : ScalarValues::String;
    attribute scoreBaselibsVersion : ScalarValues::String;
  }

  part def ODDMonitoringBenchScoreEventBinding {
    doc /*
     * System 2 Eclipse S-CORE mw::com event contract binding for one
     * INC-ODD-001 interface (service IDs 7420 to 7425). Each usage mirrors one
     * phase 8 signal mapping record (MAP-ODD-RULESET-BOUNDS to
     * MAP-ODD-STATUS-NOTIFICATION). libraryAsilLiteral carries only the token
     * required by the Eclipse S-CORE LoLa schema and makes no safety claim
     * (oddSafetyComplianceOutOfScope).
     */
    attribute mappingId : ScalarValues::String;
    attribute payloadRole : ScalarValues::String;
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
    attribute samplePayloadBytes : ScalarValues::Integer;
    attribute vssTypedField : ScalarValues::String;
  }

  part def ODDMonitoringBenchGuestNotificationBinding {
    doc /*
     * System 2 SOME/IP 0x4df4 and AAOS SDV guest notification path binding.
     * Concrete usages reference the phase 8 SDV Core guest and IVI
     * presentation app via ReferenceSubsetting. Every service identifier,
     * TCP port, and Data Tunnel unit stays strictly separate from collision
     * warning 0x4df1 (TCP 30511) and kept bench services.
     */
    attribute someIpServiceIdHex : ScalarValues::String;
    attribute someIpServiceIdDecimal : ScalarValues::Integer;
    attribute someIpInstanceIdHex : ScalarValues::String;
    attribute someIpEventIdHex : ScalarValues::String;
    attribute someIpEventIdDecimal : ScalarValues::Integer;
    attribute someIpEventGroupIdHex : ScalarValues::String;
    attribute someIpTransport : ScalarValues::String;
    attribute someIpTcpPort : ScalarValues::Integer;
    attribute someIpPayloadBytes : ScalarValues::Integer;
    attribute someIpByteOrder : ScalarValues::String;
    attribute someIpUnicastAddress : ScalarValues::String;
    attribute someIpNetmask : ScalarValues::String;
    attribute someIpNetworkName : ScalarValues::String;
    attribute gatewayServiceTypeName : ScalarValues::String;
    attribute dataTunnelTopic : ScalarValues::String;
    attribute dataTunnelServiceUnit : ScalarValues::String;
    attribute sdvCoreCatalogDir : ScalarValues::String;
    attribute iviPackageName : ScalarValues::String;
    attribute iviBundleName : ScalarValues::String;
    attribute collisionWarningServiceIdHex : ScalarValues::String;
    attribute collisionWarningServiceUnit : ScalarValues::String;
    attribute keptDisjointSomeIpServices : ScalarValues::String[1..*] ordered;
  }

  part def ODDMonitoringBenchHarnessBinding {
    doc /*
     * System 2 auxiliary Eclipse S-CORE harness application IDs and explicit
     * forbidden write targets for REQ-ODD-008, REQ-ODD-009, and REQ-ODD-012.
     * The monitor software must never publish to AEBS signal-frame, driving
     * command, candidate record, or collision warning channels. The protected
     * Autoware AEBS emergency braking command stays off mw::com entirely
     * (REQ-MW-017).
     */
    attribute candidateGateConsumerAppId : ScalarValues::Integer;
    attribute reusedCandidateAppId : ScalarValues::Integer;
    attribute worldPublisherAppId : ScalarValues::Integer;
    attribute busObserverAppId : ScalarValues::Integer;
    attribute forbiddenMonitorWriteServiceIds : ScalarValues::Integer[1..*] ordered;
    attribute forbiddenMonitorWriteSomeIpHex : ScalarValues::String[1..*] ordered;
  }

  part def ODDMonitoringBenchCorridorGeometryProfile {
    doc /*
     * System 2 Town06_Opt highway corridor geometry and speed targets grounded
     * in readiness probe P1 (odd-p1-20261205T224415Z). Road 40 lane -5 holds
     * the authorized highway corridor with clear markings and approaching-zone
     * warning from 420.0 m. Road 71 holds zone exit and road 29 lane -6 holds
     * missing lane markings.
     */
    attribute corridorRoadId : ScalarValues::Integer;
    attribute corridorLaneId : ScalarValues::Integer;
    attribute corridorLengthMeters : ScalarValues::Real;
    attribute nominalSpawnSMeters : ScalarValues::Real;
    attribute approachingZoneStartSMeters : ScalarValues::Real;
    attribute zoneExitSpawnSMeters : ScalarValues::Real;
    attribute exitRoadId : ScalarValues::Integer;
    attribute missingMarkingRoadId : ScalarValues::Integer;
    attribute missingMarkingLaneId : ScalarValues::Integer;
    attribute missingMarkingSMeters : ScalarValues::Real;
    attribute clearMarkingSMeters : ScalarValues::Real;
    attribute nominalCruiseSpeedKmh : ScalarValues::Real;
    attribute overspeedTargetKmh : ScalarValues::Real;
    attribute zoneExitCruiseSpeedKmh : ScalarValues::Real;
    attribute maxAbsLaneOffsetMeters : ScalarValues::Real;
  }

  part def ODDMonitoringBenchWeatherPreset {
    doc /*
     * One System 2 CARLA 1.0 WeatherParameters preset on Town06_Opt paired
     * with its external world telemetry mapping. Presets come from readiness
     * probe P1 (odd-p1-20261205T224415Z). They supply external world
     * telemetry only and make no onboard camera sensing claim.
     */
    attribute presetName : ScalarValues::String;
    attribute cloudiness : ScalarValues::Real;
    attribute precipitationPercent : ScalarValues::Real;
    attribute fogDensity : ScalarValues::Real;
    attribute fogDistanceMeters : ScalarValues::Real;
    attribute fogFalloff : ScalarValues::Real;
    attribute sunAltitudeDegrees : ScalarValues::Real;
    attribute mappedPrecipitation : PrecipitationClass;
    attribute mappedVisibilityMeters : ScalarValues::Real;
    attribute mappedIllumination : IlluminationClass;
    attribute expectedInOdd : ScalarValues::Boolean;
  }

  part def ODDMonitoringBenchCampaignSchedule {
    doc /*
     * Complete Phase 10 closed-loop judged campaign schedule for INC-ODD-001
     * across SC-ODD-001 to SC-ODD-006. Twenty-one judged runs cover nominal
     * engagement and all seven pre-activation ODD attribute inhibitions. They
     * also cover weather, speed, and zone exits, all five observation-loss
     * sub-cases, and recovery hysteresis with manual re-engagement.
     */
    attribute totalJudgedRuns : ScalarValues::Integer;
    attribute nominalHighwayRuns : ScalarValues::Integer;
    attribute preActivationInhibitionRuns : ScalarValues::Integer;
    attribute weatherOrIlluminationExitRuns : ScalarValues::Integer;
    attribute speedOrZoneBoundaryExitRuns : ScalarValues::Integer;
    attribute unavailableOrStaleObservationRuns : ScalarValues::Integer;
    attribute eligibilityRecoveryRuns : ScalarValues::Integer;
    attribute judgedRunKeys : ScalarValues::String[1..*] ordered;
    attribute orchestrationMode : ScalarValues::String;
  }

  part def ODDMonitoringBenchConfigurationRoleBinding {
    doc /*
     * Concrete repository path fulfilling one REQ-ODD-013 configuration role
     * for INC-ODD-001. Each role binds an authoritative SysML package, the
     * ADR 0011 OpenODD exporter, or the wire contract header entering run
     * identity reproduction.
     */
    attribute roleName : ScalarValues::String;
    attribute repoPath : ScalarValues::String;
  }

  part def ODDMonitoringBenchRuntimeTopology {
    doc /*
     * System 2 projection and bench runtime topology specification for
     * INC-ODD-001 on ODD-CONFIG-001. It holds the machine-readable highway ODD
     * bounds, Eclipse S-CORE process bindings, and mw::com 7420 to 7425
     * contracts. It also binds SOME/IP 0x4df4, AAOS SDV guest paths,
     * Town06_Opt geometry, weather presets, the 21-run schedule, and
     * REQ-ODD-013 roles. It serves as the single SysML source for on-demand
     * ADR 0011 projection with zero committed YAML or JSON copies. Verdicts
     * follow solely from retained campaign evidence, never from this
     * specification alone.
     */
    attribute incrementId : ScalarValues::String;
    attribute configurationId : ScalarValues::String;
    attribute benchId : ScalarValues::String;
    attribute simulatorMap : ScalarValues::String;
    attribute simulatorVersionPin : ScalarValues::String;
    attribute vehicleBlueprint : ScalarValues::String;
    attribute fixedDeltaSeconds : ScalarValues::Real;
    attribute codStrideTicks : ScalarValues::Integer;
    attribute minPostEventTailSeconds : ScalarValues::Real;
    attribute minRecoveryTailSeconds : ScalarValues::Real;
    attribute candidateBaselineRef : ScalarValues::String;
    attribute candidateCommitPin : ScalarValues::String;
    part projectedRulesetSpec : ODDMonitoringProjectedRulesetSpec;
    part rulesetIdentityServiceDeployment : ODDMonitoringBenchProcessDeployment;
    part complianceMonitorAppDeployment : ODDMonitoringBenchProcessDeployment;
    part gatewaydDeployment : ODDMonitoringBenchProcessDeployment;
    part someipdDeployment : ODDMonitoringBenchProcessDeployment;
    part rulesetBoundsEventBinding : ODDMonitoringBenchScoreEventBinding;
    part onboardObservationEventBinding : ODDMonitoringBenchScoreEventBinding;
    part externalWorldObservationEventBinding : ODDMonitoringBenchScoreEventBinding;
    part engagementGateEventBinding : ODDMonitoringBenchScoreEventBinding;
    part statusNotificationEventBinding : ODDMonitoringBenchScoreEventBinding;
    part activationRequestEventBinding : ODDMonitoringBenchScoreEventBinding;
    part someIpAndGuestNotificationBinding : ODDMonitoringBenchGuestNotificationBinding;
    part benchHarnessBinding : ODDMonitoringBenchHarnessBinding;
    part corridorGeometryProfile : ODDMonitoringBenchCorridorGeometryProfile;
    part clearDayPreset : ODDMonitoringBenchWeatherPreset;
    part lightRainPreset : ODDMonitoringBenchWeatherPreset;
    part heavyRainPreset : ODDMonitoringBenchWeatherPreset;
    part denseFogPreset : ODDMonitoringBenchWeatherPreset;
    part nightDarkPreset : ODDMonitoringBenchWeatherPreset;
    part campaignSchedule : ODDMonitoringBenchCampaignSchedule;
    part framingModelConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part operationalDomainModelConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part operationalContextModelConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part needsRequirementsModelConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part functionalArchitectureModelConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part logicalArchitectureModelConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part physicalSoftwareModelConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part variabilityConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part verificationEvidenceModelConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part openOddExporterConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
    part benchContractsConfigRole : ODDMonitoringBenchConfigurationRoleBinding;
  }

  part oddMonitoringBenchRuntimeTopology : ODDMonitoringBenchRuntimeTopology {
    doc /*
     * Concrete System 2 projection and bench runtime model for INC-ODD-001 on
     * ODD-CONFIG-001. Every System 1 software element and AAOS SDV guest part
     * references DE4SDV_ODDMonitoringPhysicalSoftwareRealization via
     * ReferenceSubsetting. On-demand ADR 0011 projection reads this model from
     * the pinned SysML v2 API or serialized export. It emits
     * highway_corridor.openodd.json and runtime S-CORE configs with zero
     * committed YAML or JSON copies. No campaign run has started.
     */
    attribute :>> incrementId = "INC-ODD-001";
    attribute :>> configurationId = "ODD-CONFIG-001";
    attribute :>> benchId = "de4sdv-odd-inc-001";
    attribute :>> simulatorMap = "Town06_Opt";
    attribute :>> simulatorVersionPin = "carla-1.0-14ac3b1a50";
    attribute :>> vehicleBlueprint = "vehicle.lincoln.mkz";
    attribute :>> fixedDeltaSeconds = 0.05;
    attribute :>> codStrideTicks = 2;
    attribute :>> minPostEventTailSeconds = 1.0;
    attribute :>> minRecoveryTailSeconds = 4.0;
    attribute :>> candidateBaselineRef = "BL-DRIVING-002-P11";
    attribute :>> candidateCommitPin = "014e0e7a";

    part :>> projectedRulesetSpec {
      attribute :>> openOddVersion = "1.0.0";
      attribute :>> oddSpecificationMode = "restrictive";
      attribute :>> artifactFilename = "highway_corridor.openodd.json";
      attribute :>> moduleName = "european_divided_highway_corridor_odd";
      attribute :>> taxonomyName = "de4sdv_operational_domain_highway_v1";
      attribute :>> runIdentityFilename = "odd_run_identity.json";
      attribute :>> allowedRoadwayClasses = (RoadwayClass::motorway, RoadwayClass::dividedHighway);
      attribute :>> allowedLaneMarkingStates = LaneMarkingState::clear;
      attribute :>> allowedZoneStatuses = (OperationalZoneStatus::insideAuthorizedZone, OperationalZoneStatus::approachingZoneBoundary);
      attribute :>> boundaryWarningZoneStatus = OperationalZoneStatus::approachingZoneBoundary;
      attribute :>> allowedPrecipitations = (PrecipitationClass::none, PrecipitationClass::lightRain);
      attribute :>> allowedIlluminations = IlluminationClass::daylight;
      attribute :>> requiredPerceptionHealth = PerceptionInputHealth::valid;
      attribute :>> startupComplianceState = ODDComplianceState::unknownFailClosed;
      attribute :>> minVisibilityRangeMeters = 150.0;
      attribute :>> maxEgoSpeedKmh = 113.0;
      attribute :>> freshnessCeilingMs = 200;
      attribute :>> recoveryWindowMinimumMs = 3000;
      attribute :>> recoveryWindowMaximumMs = 3500;
      attribute :>> codCadenceMs = 100;
      attribute :>> evaluationDeadlineMs = 100;
      attribute :>> activationGateDeadlineMs = 200;
      attribute :>> departureDisengageDeadlineMs = 300;
      attribute :>> invalidSampleDisengageDeadlineMs = 200;
      attribute :>> silenceDisengageDeadlineMs = 400;
      attribute :>> statusPublishDeadlineMs = 200;
    }

    part :>> rulesetIdentityServiceDeployment {
      ref part realizedElement references oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddRulesetAndIdentityService;
      attribute :>> processName = "odd_ruleset_and_identity_service";
      attribute :>> configRole = "ruleset_and_identity_publisher";
      attribute :>> mwComConfigFilename = "mw_com_config_odd_ruleset_identity.json";
      attribute :>> applicationId = 3620;
      attribute :>> launchOrder = 1;
      attribute :>> publishedServiceIds = 7420;
      attribute :>> republishRateHz = 1;
      attribute :>> scoreCommunicationVersion = "0.6.0";
      attribute :>> scoreBaselibsVersion = "0.2.17";
    }

    part :>> complianceMonitorAppDeployment {
      ref part realizedElement references oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication;
      attribute :>> processName = "odd_compliance_monitor";
      attribute :>> configRole = "compliance_monitor_application";
      attribute :>> mwComConfigFilename = "mw_com_config_odd_monitor.json";
      attribute :>> applicationId = 3621;
      attribute :>> launchOrder = 4;
      attribute :>> publishedServiceIds = (7423, 7424);
      attribute :>> subscribedServiceIds = (7420, 7421, 7422, 7425);
      attribute :>> republishRateHz = 0;
      attribute :>> scoreCommunicationVersion = "0.6.0";
      attribute :>> scoreBaselibsVersion = "0.2.17";
    }

    part :>> gatewaydDeployment {
      ref part realizedElement references oddMonitoringPhysicalSystem.centralComputer.scoreServices.gatewayd;
      attribute :>> processName = "odd_gatewayd";
      attribute :>> configRole = "someip_gateway_daemon";
      attribute :>> mwComConfigFilename = "mw_com_config_odd_gatewayd.json";
      attribute :>> applicationId = 3622;
      attribute :>> launchOrder = 3;
      attribute :>> subscribedServiceIds = (7424, 6400);
      attribute :>> republishRateHz = 0;
      attribute :>> scoreCommunicationVersion = "0.6.0";
      attribute :>> scoreBaselibsVersion = "0.2.17";
    }

    part :>> someipdDeployment {
      ref part realizedElement references oddMonitoringPhysicalSystem.centralComputer.scoreServices.someipd;
      attribute :>> processName = "odd_someipd";
      attribute :>> configRole = "someip_daemon";
      attribute :>> mwComConfigFilename = "mw_com_config_odd_someipd.json";
      attribute :>> applicationId = 3623;
      attribute :>> launchOrder = 2;
      attribute :>> publishedServiceIds = 6400;
      attribute :>> republishRateHz = 0;
      attribute :>> scoreCommunicationVersion = "0.6.0";
      attribute :>> scoreBaselibsVersion = "0.2.17";
    }

    part :>> rulesetBoundsEventBinding {
      attribute :>> mappingId = "MAP-ODD-RULESET-BOUNDS";
      attribute :>> payloadRole = "startup_ruleset_bounds";
      attribute :>> serviceTypeName = "/de4sdv/odd_monitor/RulesetBounds";
      attribute :>> versionMajor = 1;
      attribute :>> versionMinor = 0;
      attribute :>> transportBinding = "SHM";
      attribute :>> serviceId = 7420;
      attribute :>> eventName = "ruleset_bounds";
      attribute :>> eventId = 1;
      attribute :>> instanceSpecifier = "de4sdv/odd_monitor/ruleset_bounds";
      attribute :>> instanceId = 1;
      attribute :>> libraryAsilLiteral = "QM";
      attribute :>> numberOfSampleSlots = 20;
      attribute :>> maxSubscribers = 2;
      attribute :>> samplePayloadBytes = 256;
      attribute :>> vssTypedField = "";
    }

    part :>> onboardObservationEventBinding {
      attribute :>> mappingId = "MAP-ODD-ONBOARD-OBSERVATION";
      attribute :>> payloadRole = "onboard_vss_speed_and_perception";
      attribute :>> serviceTypeName = "/de4sdv/odd_monitor/OnboardObservation";
      attribute :>> versionMajor = 1;
      attribute :>> versionMinor = 0;
      attribute :>> transportBinding = "SHM";
      attribute :>> serviceId = 7421;
      attribute :>> eventName = "onboard_observation";
      attribute :>> eventId = 1;
      attribute :>> instanceSpecifier = "de4sdv/odd_monitor/onboard_observation";
      attribute :>> instanceId = 1;
      attribute :>> libraryAsilLiteral = "QM";
      attribute :>> numberOfSampleSlots = 25;
      attribute :>> maxSubscribers = 2;
      attribute :>> samplePayloadBytes = 32;
      attribute :>> vssTypedField = "egoSpeed:Vehicle_Speed";
    }

    part :>> externalWorldObservationEventBinding {
      attribute :>> mappingId = "MAP-ODD-EXTERNAL-WORLD-OBSERVATION";
      attribute :>> payloadRole = "external_world_and_map_zone";
      attribute :>> serviceTypeName = "/de4sdv/odd_monitor/ExternalWorldObservation";
      attribute :>> versionMajor = 1;
      attribute :>> versionMinor = 0;
      attribute :>> transportBinding = "SHM";
      attribute :>> serviceId = 7422;
      attribute :>> eventName = "external_world_observation";
      attribute :>> eventId = 1;
      attribute :>> instanceSpecifier = "de4sdv/odd_monitor/external_world_observation";
      attribute :>> instanceId = 1;
      attribute :>> libraryAsilLiteral = "QM";
      attribute :>> numberOfSampleSlots = 25;
      attribute :>> maxSubscribers = 2;
      attribute :>> samplePayloadBytes = 40;
      attribute :>> vssTypedField = "";
    }

    part :>> engagementGateEventBinding {
      attribute :>> mappingId = "MAP-ODD-ENGAGEMENT-GATE";
      attribute :>> payloadRole = "engagement_gate_to_candidate_only";
      attribute :>> serviceTypeName = "/de4sdv/odd_monitor/EngagementGate";
      attribute :>> versionMajor = 1;
      attribute :>> versionMinor = 0;
      attribute :>> transportBinding = "SHM";
      attribute :>> serviceId = 7423;
      attribute :>> eventName = "engagement_gate";
      attribute :>> eventId = 1;
      attribute :>> instanceSpecifier = "de4sdv/odd_monitor/engagement_gate";
      attribute :>> instanceId = 1;
      attribute :>> libraryAsilLiteral = "QM";
      attribute :>> numberOfSampleSlots = 25;
      attribute :>> maxSubscribers = 2;
      attribute :>> samplePayloadBytes = 24;
      attribute :>> vssTypedField = "";
    }

    part :>> statusNotificationEventBinding {
      attribute :>> mappingId = "MAP-ODD-STATUS-NOTIFICATION";
      attribute :>> payloadRole = "status_notification_one_way_to_gateway";
      attribute :>> serviceTypeName = "/de4sdv/odd_monitor/StatusNotification";
      attribute :>> versionMajor = 1;
      attribute :>> versionMinor = 0;
      attribute :>> transportBinding = "SHM";
      attribute :>> serviceId = 7424;
      attribute :>> eventName = "status_notification";
      attribute :>> eventId = 1;
      attribute :>> instanceSpecifier = "de4sdv/odd_monitor/status_notification";
      attribute :>> instanceId = 1;
      attribute :>> libraryAsilLiteral = "QM";
      attribute :>> numberOfSampleSlots = 25;
      attribute :>> maxSubscribers = 2;
      attribute :>> samplePayloadBytes = 2048;
      attribute :>> vssTypedField = "";
    }

    part :>> activationRequestEventBinding {
      attribute :>> mappingId = "MAP-ODD-ACTIVATION-REQUEST";
      attribute :>> payloadRole = "driver_activation_request";
      attribute :>> serviceTypeName = "/de4sdv/odd_monitor/ActivationRequest";
      attribute :>> versionMajor = 1;
      attribute :>> versionMinor = 0;
      attribute :>> transportBinding = "SHM";
      attribute :>> serviceId = 7425;
      attribute :>> eventName = "activation_request";
      attribute :>> eventId = 1;
      attribute :>> instanceSpecifier = "de4sdv/odd_monitor/activation_request";
      attribute :>> instanceId = 1;
      attribute :>> libraryAsilLiteral = "QM";
      attribute :>> numberOfSampleSlots = 20;
      attribute :>> maxSubscribers = 2;
      attribute :>> samplePayloadBytes = 16;
      attribute :>> vssTypedField = "";
    }

    part :>> someIpAndGuestNotificationBinding {
      ref part realizedSDVCoreGuest references oddMonitoringPhysicalSystem.oddSDVCoreGuest;
      ref part realizedIVIPresentation references oddMonitoringPhysicalSystem.oddIVIGuest.oddStatusPresentation;
      attribute :>> someIpServiceIdHex = "0x4df4";
      attribute :>> someIpServiceIdDecimal = 19956;
      attribute :>> someIpInstanceIdHex = "0x0001";
      attribute :>> someIpEventIdHex = "0x8001";
      attribute :>> someIpEventIdDecimal = 32769;
      attribute :>> someIpEventGroupIdHex = "0x0001";
      attribute :>> someIpTransport = "TCP";
      attribute :>> someIpTcpPort = 30514;
      attribute :>> someIpPayloadBytes = 16;
      attribute :>> someIpByteOrder = "big-endian";
      attribute :>> someIpUnicastAddress = "192.168.98.1";
      attribute :>> someIpNetmask = "255.255.255.0";
      attribute :>> someIpNetworkName = "de4sdvodd";
      attribute :>> gatewayServiceTypeName = "de4sdv_odd_monitor_status_notification";
      attribute :>> dataTunnelTopic = "de4sdv.odd.v1.MonitorStatusNotification";
      attribute :>> dataTunnelServiceUnit = "de4sdv-odd-monitor-status";
      attribute :>> sdvCoreCatalogDir = "de4sdv_odd_monitor";
      attribute :>> iviPackageName = "org.de4sdv.oddstatus";
      attribute :>> iviBundleName = "ODDStatusPresentation";
      attribute :>> collisionWarningServiceIdHex = "0x4df1";
      attribute :>> collisionWarningServiceUnit = "de4sdv-driving-warning-request";
      attribute :>> keptDisjointSomeIpServices = ("0x4dee:30509", "0x4df0:30510", "0x4df1:30511", "0x4df2:30512", "0x4df3:30513");
    }

    part :>> benchHarnessBinding {
      attribute :>> candidateGateConsumerAppId = 3624;
      attribute :>> reusedCandidateAppId = 3412;
      attribute :>> worldPublisherAppId = 3625;
      attribute :>> busObserverAppId = 3626;
      attribute :>> forbiddenMonitorWriteServiceIds = (7310, 7404, 7411, 7412, 7413);
      attribute :>> forbiddenMonitorWriteSomeIpHex = ("0x4dee", "0x4df0", "0x4df1", "0x4df2", "0x4df3");
    }

    part :>> corridorGeometryProfile {
      attribute :>> corridorRoadId = 40;
      attribute :>> corridorLaneId = -5;
      attribute :>> corridorLengthMeters = 470.6;
      attribute :>> nominalSpawnSMeters = 10.0;
      attribute :>> approachingZoneStartSMeters = 420.0;
      attribute :>> zoneExitSpawnSMeters = 360.0;
      attribute :>> exitRoadId = 71;
      attribute :>> missingMarkingRoadId = 29;
      attribute :>> missingMarkingLaneId = -6;
      attribute :>> missingMarkingSMeters = 50.0;
      attribute :>> clearMarkingSMeters = 100.0;
      attribute :>> nominalCruiseSpeedKmh = 90.0;
      attribute :>> overspeedTargetKmh = 122.4;
      attribute :>> zoneExitCruiseSpeedKmh = 43.2;
      attribute :>> maxAbsLaneOffsetMeters = 1.2;
    }

    part :>> clearDayPreset {
      attribute :>> presetName = "clear_day";
      attribute :>> cloudiness = 10.0;
      attribute :>> precipitationPercent = 0.0;
      attribute :>> fogDensity = 0.0;
      attribute :>> fogDistanceMeters = 1000.0;
      attribute :>> fogFalloff = 0.2;
      attribute :>> sunAltitudeDegrees = 45.0;
      attribute :>> mappedPrecipitation = PrecipitationClass::none;
      attribute :>> mappedVisibilityMeters = 1000.0;
      attribute :>> mappedIllumination = IlluminationClass::daylight;
      attribute :>> expectedInOdd = true;
    }

    part :>> lightRainPreset {
      attribute :>> presetName = "light_rain";
      attribute :>> cloudiness = 60.0;
      attribute :>> precipitationPercent = 20.0;
      attribute :>> fogDensity = 5.0;
      attribute :>> fogDistanceMeters = 300.0;
      attribute :>> fogFalloff = 0.5;
      attribute :>> sunAltitudeDegrees = 45.0;
      attribute :>> mappedPrecipitation = PrecipitationClass::lightRain;
      attribute :>> mappedVisibilityMeters = 300.0;
      attribute :>> mappedIllumination = IlluminationClass::daylight;
      attribute :>> expectedInOdd = true;
    }

    part :>> heavyRainPreset {
      attribute :>> presetName = "heavy_rain";
      attribute :>> cloudiness = 85.0;
      attribute :>> precipitationPercent = 80.0;
      attribute :>> fogDensity = 10.0;
      attribute :>> fogDistanceMeters = 200.0;
      attribute :>> fogFalloff = 0.5;
      attribute :>> sunAltitudeDegrees = 45.0;
      attribute :>> mappedPrecipitation = PrecipitationClass::heavyRain;
      attribute :>> mappedVisibilityMeters = 200.0;
      attribute :>> mappedIllumination = IlluminationClass::daylight;
      attribute :>> expectedInOdd = false;
    }

    part :>> denseFogPreset {
      attribute :>> presetName = "dense_fog";
      attribute :>> cloudiness = 10.0;
      attribute :>> precipitationPercent = 0.0;
      attribute :>> fogDensity = 80.0;
      attribute :>> fogDistanceMeters = 30.0;
      attribute :>> fogFalloff = 2.0;
      attribute :>> sunAltitudeDegrees = 45.0;
      attribute :>> mappedPrecipitation = PrecipitationClass::none;
      attribute :>> mappedVisibilityMeters = 30.0;
      attribute :>> mappedIllumination = IlluminationClass::daylight;
      attribute :>> expectedInOdd = false;
    }

    part :>> nightDarkPreset {
      attribute :>> presetName = "night_dark";
      attribute :>> cloudiness = 10.0;
      attribute :>> precipitationPercent = 0.0;
      attribute :>> fogDensity = 0.0;
      attribute :>> fogDistanceMeters = 1000.0;
      attribute :>> fogFalloff = 0.2;
      attribute :>> sunAltitudeDegrees = -15.0;
      attribute :>> mappedPrecipitation = PrecipitationClass::none;
      attribute :>> mappedVisibilityMeters = 1000.0;
      attribute :>> mappedIllumination = IlluminationClass::night;
      attribute :>> expectedInOdd = false;
    }

    part :>> campaignSchedule {
      attribute :>> totalJudgedRuns = 21;
      attribute :>> nominalHighwayRuns = 2;
      attribute :>> preActivationInhibitionRuns = 7;
      attribute :>> weatherOrIlluminationExitRuns = 3;
      attribute :>> speedOrZoneBoundaryExitRuns = 2;
      attribute :>> unavailableOrStaleObservationRuns = 5;
      attribute :>> eligibilityRecoveryRuns = 2;
      attribute :>> judgedRunKeys = (
        "sc_odd_001_nominal_clear_day",
        "sc_odd_001_light_rain_boundary_warning",
        "sc_odd_002_roadway_class",
        "sc_odd_002_lane_markings",
        "sc_odd_002_authorized_zone",
        "sc_odd_002_precipitation",
        "sc_odd_002_visibility",
        "sc_odd_002_illumination",
        "sc_odd_002_ego_speed",
        "sc_odd_003_heavy_rain_exit",
        "sc_odd_003_dense_fog_exit",
        "sc_odd_003_night_exit",
        "sc_odd_004_overspeed_exit",
        "sc_odd_004_zone_boundary_exit",
        "sc_odd_005_preact_startup_warmup",
        "sc_odd_005_preact_invalid_sample",
        "sc_odd_005_preact_stream_silence",
        "sc_odd_005_active_invalid_sample",
        "sc_odd_005_active_stream_silence",
        "sc_odd_006_clean_recovery_and_manual_reengage",
        "sc_odd_006_interrupted_recovery_timer_reset"
      );
      attribute :>> orchestrationMode = "two_host_carla_score_and_aaos_sdv_bench_with_adr0011_openodd_projection";
    }

    part :>> framingModelConfigRole {
      attribute :>> roleName = "sysml_framing";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_framing.sysml";
    }

    part :>> operationalDomainModelConfigRole {
      attribute :>> roleName = "sysml_operational_domain_types";
      attribute :>> repoPath = "textual-notation-of-model/packages/architecture/operational_domain.sysml";
    }

    part :>> operationalContextModelConfigRole {
      attribute :>> roleName = "sysml_operational_context";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_operational_context.sysml";
    }

    part :>> needsRequirementsModelConfigRole {
      attribute :>> roleName = "sysml_needs_and_requirements";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_needs_requirements.sysml";
    }

    part :>> functionalArchitectureModelConfigRole {
      attribute :>> roleName = "sysml_functional_architecture";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_functional_architecture.sysml";
    }

    part :>> logicalArchitectureModelConfigRole {
      attribute :>> roleName = "sysml_logical_architecture";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_logical_architecture.sysml";
    }

    part :>> physicalSoftwareModelConfigRole {
      attribute :>> roleName = "sysml_physical_software_realization";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_physical_software_realization.sysml";
    }

    part :>> variabilityConfigRole {
      attribute :>> roleName = "sysml_variability_configuration";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_variability_configuration.sysml";
    }

    part :>> verificationEvidenceModelConfigRole {
      attribute :>> roleName = "sysml_verification_and_bench_topology";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_verification_evidence.sysml";
    }

    part :>> openOddExporterConfigRole {
      attribute :>> roleName = "adr0011_openodd_json_exporter";
      attribute :>> repoPath = "scripts/export_odd_openodd_json.py";
    }

    part :>> benchContractsConfigRole {
      attribute :>> roleName = "wire_payload_contracts";
      attribute :>> repoPath = "implementation/odd-monitoring-bench/contracts/include/de4sdv/odd_bench/payloads.hpp";
    }
  }

  dependency oddBenchTopologyRealizesVerificationSystem
    from oddMonitoringBenchRuntimeTopology to oddMonitoringVerificationSystem;
  dependency oddBenchTopologyBindsConfiguredProduct
    from oddMonitoringBenchRuntimeTopology to DE4SDV_ODDMonitoringVariabilityConfiguration::configuredProduct;
  dependency oddBenchTopologyProjectsHighwayODD
    from oddMonitoringBenchRuntimeTopology to highwayCorridorODD;
  dependency oddBenchTopologyBindsRulesetBoundsType
    from oddMonitoringBenchRuntimeTopology to ODDProjectedRulesetBounds;

  /* ─── Assurance claims, arguments and counter-claims (before execution) ─── */

  item def ODDMonitoringClaim :> AssuranceClaim;

  item def ODDMonitoringArgument :> AssuranceArgument;

  item def ODDMonitoringCounterClaim :> AssuranceCounterClaim;

  item oddHighwayAvailabilityClaim : ODDMonitoringClaim {
    doc /*
     * Answers oddHighwayAvailabilityConcern for ODD-CONFIG-001 in simulated
     * Town06_Opt highway runs. After startup recovery completes inside the
     * declared highway ODD, the monitor permits activation within 200 ms of
     * simulation time (REQ-ODD-003). Outside bounds, it inhibits activation
     * within 200 ms of simulation time (REQ-ODD-004). On active departure, it
     * triggers controlled disengagement within 300 ms of simulation time
     * (REQ-ODD-005) and requires a new driver request after recovery
     * (REQ-ODD-011). Claim to prove: no case has started.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
    comment /*
       * Requires retained judged run records across SC-ODD-001 to SC-ODD-004
       * and SC-ODD-006 bound to ODD-CONFIG-001. Excludes on-road operation,
       * driver monitoring, and lateral Minimal Risk Maneuver claims.
       */
  }

  item oddOperationalStateClassificationClaim : ODDMonitoringClaim {
    doc /*
     * Answers oddOperationalStateConcern for ODD-CONFIG-001 in simulated
     * Town06_Opt highway runs. Across all six scenarios, every COD sample maps
     * within 100 ms of simulation time into one monitor state (REQ-ODD-002).
     * That state matches the restrictive highway ODD and freshness rules.
     * Claim to prove: no case has started.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
    comment /*
       * Requires retained judged run records across SC-ODD-001 to SC-ODD-006
       * bound to ODD-CONFIG-001. Excludes onboard weather or lux sensing and
       * safety claims.
       */
  }

  item oddFailClosedMonitorStateClaim : ODDMonitoringClaim {
    doc /*
     * Answers oddFailClosedMonitorStateConcern for ODD-CONFIG-001 in simulated
     * Town06_Opt runs. Under stale, invalid, or unavailable observations, the
     * monitor inhibits activation within 200 ms of simulation time
     * (REQ-ODD-006). During active loss, it triggers fail-closed disengagement
     * within 200 ms or in (200 ms, 400 ms] of simulation time (REQ-ODD-007).
     * It restores eligibility only after 3.0 s to 3.5 s of simulation time of
     * continuous fresh valid in-ODD samples (REQ-ODD-010). Claim to prove: no
     * case has started.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
    comment /*
       * Requires retained judged run records across SC-ODD-005, SC-ODD-006,
       * and startup warm-up bound to ODD-CONFIG-001. Excludes hardware sensor
       * fault models and safety or SOTIF claims.
       */
  }

  item oddBoundaryNotificationExchangeClaim : ODDMonitoringClaim {
    doc /*
     * Answers oddBoundaryObservationExchangeConcern for ODD-CONFIG-001 in
     * simulated Town06_Opt runs. Across all six scenarios, every monitor state
     * transition and inhibition event emits a dedicated ODD status publication
     * within 200 ms of simulation time (REQ-ODD-008). Each publication names
     * state and cause separately from collision warnings. Claim to prove: no
     * case has started.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
    comment /*
       * Requires retained judged run records across SC-ODD-001 to SC-ODD-006
       * bound to ODD-CONFIG-001. Keeps onboard and external telemetry distinct
       * without claiming onboard weather perception.
       */
  }

  item oddMonitorRealizationStructureClaim : ODDMonitoringClaim {
    doc /*
     * Answers oddMonitorRealizationStructureConcern for ODD-CONFIG-001. The
     * full realized monitor loads every bound solely from one deterministic
     * SysML-projected highway_corridor.openodd.json file with zero overrides
     * and zero parallel copies (REQ-ODD-001). Claim to prove: no case has
     * started.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
    comment /*
       * Requires the retained realization inspection and judged run identity
       * records bound to ODD-CONFIG-001. Excludes multi-member ODD variability
       * and ADR 0014 scope admission.
       */
  }

  item oddScoreMonitorAndAEBSIsolationClaim : ODDMonitoringClaim {
    doc /*
     * Answers oddScoreMonitorAndNotificationPathConcern for ODD-CONFIG-001.
     * Every gate and disengagement trigger traverses Eclipse S-CORE to the
     * candidate, and every ODD status publication traverses Eclipse S-CORE
     * toward AAOS SDV (REQ-ODD-009). The monitor issues zero commands, gates,
     * or overrides to independent emergency braking (REQ-ODD-012). Claim to
     * prove: no case has started.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
    comment /*
       * Requires retained realization inspection and judged run bus traces
       * across SC-ODD-001 to SC-ODD-006 bound to ODD-CONFIG-001. Makes no
       * freedom-from-interference or safety claim.
       */
  }

  item oddVerdictAndProjectionAssuranceClaim : ODDMonitoringClaim {
    doc /*
     * Answers oddVerdictAndProjectionAssuranceConcern for ODD-CONFIG-001 on
     * Town06_Opt. Every requirement REQ-ODD-001 to REQ-ODD-013 meets its
     * pre-agreed verification criteria across the judged run set with explicit
     * pass verdicts. Each run binds odd_run_identity.json before its first COD
     * sample with independently reproducible highway_corridor.openodd.json
     * SHA-256 digests (REQ-ODD-013). Claim to prove: no case has started.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
    comment /*
       * Holds only when all thirteen cases yield passBoundedVerification on a
       * judged run set bound to ODD-CONFIG-001; any fail falsifies this claim.
       * Excludes product-line admission, operational validation, and
       * compliance claims.
       */
  }

  item oddHighwayAvailabilityArgument : ODDMonitoringArgument {
    doc /*
     * Argues REQ-ODD-003, REQ-ODD-004, REQ-ODD-005, and REQ-ODD-011 from
     * VC-ODD-003, VC-ODD-004, VC-ODD-005, and VC-ODD-011 retained judged run
     * records. Holds once all four cases yield pass, fails on any fail, and
     * stays open on inconclusive or error.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddOperationalStateClassificationArgument : ODDMonitoringArgument {
    doc /*
     * Argues REQ-ODD-002 from VC-ODD-002's retained COD classification traces
     * across SC-ODD-001 to SC-ODD-006. Holds once VC-ODD-002 yields pass,
     * fails on fail, and stays open on inconclusive or error.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddFailClosedMonitorStateArgument : ODDMonitoringArgument {
    doc /*
     * Argues REQ-ODD-006, REQ-ODD-007, and REQ-ODD-010 from VC-ODD-006,
     * VC-ODD-007, and VC-ODD-010 retained judged run records across
     * SC-ODD-005, SC-ODD-006, and startup warm-up. Holds once all three cases
     * yield pass, fails on any fail, and stays open on inconclusive or error.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddBoundaryNotificationExchangeArgument : ODDMonitoringArgument {
    doc /*
     * Argues REQ-ODD-008 from VC-ODD-008's retained ODD status publication
     * traces across SC-ODD-001 to SC-ODD-006. Holds once VC-ODD-008 yields
     * pass, fails on fail, and stays open on inconclusive or error.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddMonitorRealizationStructureArgument : ODDMonitoringArgument {
    doc /*
     * Argues REQ-ODD-001 from VC-ODD-001's retained realization inspection and
     * judged run identity records. Holds once VC-ODD-001 yields pass, fails on
     * fail, and stays open on inconclusive or error.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddScoreMonitorAndAEBSIsolationArgument : ODDMonitoringArgument {
    doc /*
     * Argues REQ-ODD-009 and REQ-ODD-012 from VC-ODD-009 and VC-ODD-012
     * retained realization inspections and bus traces across SC-ODD-001 to
     * SC-ODD-006. Holds once both cases yield pass, fails on any fail, and
     * stays open on inconclusive or error.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddVerdictAndProjectionAssuranceArgument : ODDMonitoringArgument {
    doc /*
     * Argues REQ-ODD-001 to REQ-ODD-013 from VC-ODD-001 to VC-ODD-013 retained
     * inspection, analysis, and judged run records. Holds once all thirteen
     * cases yield pass, fails on any fail, and stays open on inconclusive or
     * error.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimProseOrSunnyDayIsNoVerdict : ODDMonitoringCounterClaim {
    doc /*
     * A prose operating-conditions note or an informal sunny-day run is not an
     * answer. Every requirement needs an explicit pass or fail verdict across
     * all six highway scenarios (oddMonitoringQuestion).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimSimulatedTown06WorldOnly : ODDMonitoringCounterClaim {
    doc /*
     * Every measured latency, classification, and exit verdict holds for
     * closed-loop CARLA simulation on Town06_Opt and ODD-CONFIG-001 only. It
     * gives no physical weather, real sensor, real GNSS, or on-road evidence
     * (asmODDSimulatedWorldStandsIn).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimExternalWorldOracleNotOnboardSensing : ODDMonitoringCounterClaim {
    doc /*
     * Roadway class, zone, precipitation, visibility, and illumination arrive
     * from external world telemetry (mw::com 7422), not onboard camera
     * estimation. Probe P1 recorded Unreal Engine 5.8 fog and night visual
     * limits, barring onboard meteorological claims
     * (gapODDObservabilityOracleVsOnboard).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimDrivingBaselineIsNoODDEvidence : ODDMonitoringCounterClaim {
    doc /*
     * Baselined INC-DRIVING-002 (BL-DRIVING-002-P11) records provide no
     * verification evidence for any REQ-ODD requirement and stay unchanged.
     * INC-ODD-001 requires its own judged run set
     * (asmODDBuildsOnDrivingBaseline).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoFullTaxonomyCoverage : ODDMonitoringCounterClaim {
    doc /*
     * Exhaustive ISO 34503 or ASAM OpenODD 1.0.0 attribute modeling beyond the
     * seven declared highway OD attributes and perception health stays outside
     * this increment (oddFullTaxonomyOutOfScope).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoOODOMSOrVisionLanguageMonitoring : ODDMonitoringCounterClaim {
    doc /*
     * Machine-learning out-of-distribution (OOD) monitoring,
     * out-of-model-scope (OMS) monitoring, and onboard vision-language ODD
     * perception stay outside this increment (oddOodOmsMonitoringOutOfScope).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoDriverAttentionMonitoring : ODDMonitoringCounterClaim {
    doc /*
     * Driver attention monitoring, hands-on-wheel supervision, takeover
     * readiness scoring, and driver override ergonomics stay outside this
     * increment (oddDriverMonitoringOutOfScope).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoLateralMRMControl : ODDMonitoringCounterClaim {
    doc /*
     * Full Minimal Risk Maneuver (MRM) lateral lane-change planning to a
     * highway shoulder beyond controlled disengagement triggering stays
     * outside this increment (oddMrmVehicleControlOutOfScope).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoProtectedAEBSModification : ODDMonitoringCounterClaim {
    doc /*
     * Passing ODD monitor verification cases neither alter nor re-verify the
     * protected Autoware AEBS application, its independent command path, or
     * its verification criteria (oddAEBSModificationOutOfScope).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoMultiMemberODDVariability : ODDMonitoringCounterClaim {
    doc /*
     * Multi-member ODD product-line comparison (such as camera-only versus
     * LiDAR-plus-camera envelopes) stays outside this single-configuration
     * increment (oddProductLineVariabilityOutOfScope).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoOnRoadOrSensorCalibration : ODDMonitoringCounterClaim {
    doc /*
     * No on-road vehicle operation, physical meteorological or perception
     * sensor calibration, or hardware-in-the-loop timing claim follows from
     * any case (oddOnRoadAndSensorsOutOfScope).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoSafetySOTIFOrCompliance : ODDMonitoringCounterClaim {
    doc /*
     * No safety case, ASIL allocation, SOTIF release argument,
     * freedom-from-interference proof, compliance, homologation, type
     * approval, or certification claim follows from any case
     * (oddSafetyComplianceOutOfScope).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoMemberProductOrScopeAdmission : ODDMonitoringCounterClaim {
    doc /*
     * ODD-CONFIG-001 is no member product. Passing simulation verdicts grant
     * no ADR 0014 governed product-line scope admission without a separate
     * owner decision (gapODDProductLineAdmissionOpen).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimEnvironmentOpenNoVerdict : ODDMonitoringCounterClaim {
    doc /*
     * No verification case has started and no retained evidence exists. The
     * exporter, monitor binaries, candidate gate seam (GAP-ODD-001), and AAOS
     * SDV broker and IVI app (GAP-ODD-002) stay open. Startup camera warm-up
     * checks and campaign runs also stay open in GAP-ODD-003
     * (gapODDVerificationEnvironmentOpen).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  dependency oddClaimSupportedByHighwayAvailabilityArgument
    from oddHighwayAvailabilityArgument to oddHighwayAvailabilityClaim;
  dependency oddClaimSupportedByOperationalStateArgument
    from oddOperationalStateClassificationArgument to oddOperationalStateClassificationClaim;
  dependency oddClaimSupportedByFailClosedStateArgument
    from oddFailClosedMonitorStateArgument to oddFailClosedMonitorStateClaim;
  dependency oddClaimSupportedByBoundaryNotificationArgument
    from oddBoundaryNotificationExchangeArgument to oddBoundaryNotificationExchangeClaim;
  dependency oddClaimSupportedByRealizationStructureArgument
    from oddMonitorRealizationStructureArgument to oddMonitorRealizationStructureClaim;
  dependency oddClaimSupportedByScoreAndAEBSIsolationArgument
    from oddScoreMonitorAndAEBSIsolationArgument to oddScoreMonitorAndAEBSIsolationClaim;
  dependency oddClaimSupportedByVerdictAssuranceArgument
    from oddVerdictAndProjectionAssuranceArgument to oddVerdictAndProjectionAssuranceClaim;

  dependency oddHighwayAvailabilityArgumentCitesCases
    from oddHighwayAvailabilityArgument
    to oddPermitEngagementInsideODDVerification,
       oddWithholdEngagementOutsideODDVerification,
       oddTriggerControlledDisengagementOnDepartureVerification,
       oddRequireNewDriverRequestAfterDisengagementVerification;
  dependency oddOperationalStateArgumentCitesCases
    from oddOperationalStateClassificationArgument
    to oddEvaluateCODSampleWithin100MsVerification;
  dependency oddFailClosedStateArgumentCitesCases
    from oddFailClosedMonitorStateArgument
    to oddWithholdEngagementWhenUnknownFailClosedVerification,
       oddTriggerFailClosedDisengagementOnLossVerification,
       oddRestoreEligibilityAfter3SecondsRecoveryVerification;
  dependency oddBoundaryNotificationArgumentCitesCases
    from oddBoundaryNotificationExchangeArgument
    to oddPublishStateAndCauseSeparatelyWithin200MsVerification;
  dependency oddRealizationStructureArgumentCitesCases
    from oddMonitorRealizationStructureArgument
    to oddLoadProjectedRulesetVerification;
  dependency oddScoreAndAEBSIsolationArgumentCitesCases
    from oddScoreMonitorAndAEBSIsolationArgument
    to oddExchangeMonitorOutputsOverSCOREVerification,
       oddIssueZeroCommandsToIndependentAEBSVerification;
  dependency oddVerdictAssuranceArgumentCitesCases
    from oddVerdictAndProjectionAssuranceArgument
    to oddLoadProjectedRulesetVerification,
       oddEvaluateCODSampleWithin100MsVerification,
       oddPermitEngagementInsideODDVerification,
       oddWithholdEngagementOutsideODDVerification,
       oddTriggerControlledDisengagementOnDepartureVerification,
       oddWithholdEngagementWhenUnknownFailClosedVerification,
       oddTriggerFailClosedDisengagementOnLossVerification,
       oddPublishStateAndCauseSeparatelyWithin200MsVerification,
       oddExchangeMonitorOutputsOverSCOREVerification,
       oddRestoreEligibilityAfter3SecondsRecoveryVerification,
       oddRequireNewDriverRequestAfterDisengagementVerification,
       oddIssueZeroCommandsToIndependentAEBSVerification,
       oddRecordMonitorRunIdentityBeforeFirstSampleVerification;

  dependency oddCounterClaimProseOrSunnyDayIsNoVerdictBoundTo
    from oddCounterClaimProseOrSunnyDayIsNoVerdict to oddMonitoringQuestion;
  dependency oddCounterClaimSimulatedTown06WorldOnlyBoundTo
    from oddCounterClaimSimulatedTown06WorldOnly to asmODDSimulatedWorldStandsIn;
  dependency oddCounterClaimExternalWorldOracleNotOnboardSensingBoundTo
    from oddCounterClaimExternalWorldOracleNotOnboardSensing to gapODDObservabilityOracleVsOnboard;
  dependency oddCounterClaimDrivingBaselineIsNoODDEvidenceBoundTo
    from oddCounterClaimDrivingBaselineIsNoODDEvidence to asmODDBuildsOnDrivingBaseline;
  dependency oddCounterClaimNoFullTaxonomyCoverageBoundTo
    from oddCounterClaimNoFullTaxonomyCoverage to oddFullTaxonomyOutOfScope;
  dependency oddCounterClaimNoOODOMSOrVisionLanguageMonitoringBoundTo
    from oddCounterClaimNoOODOMSOrVisionLanguageMonitoring to oddOodOmsMonitoringOutOfScope;
  dependency oddCounterClaimNoDriverAttentionMonitoringBoundTo
    from oddCounterClaimNoDriverAttentionMonitoring to oddDriverMonitoringOutOfScope;
  dependency oddCounterClaimNoLateralMRMControlBoundTo
    from oddCounterClaimNoLateralMRMControl to oddMrmVehicleControlOutOfScope;
  dependency oddCounterClaimNoProtectedAEBSModificationBoundTo
    from oddCounterClaimNoProtectedAEBSModification to oddAEBSModificationOutOfScope;
  dependency oddCounterClaimNoMultiMemberODDVariabilityBoundTo
    from oddCounterClaimNoMultiMemberODDVariability to oddProductLineVariabilityOutOfScope;
  dependency oddCounterClaimNoOnRoadOrSensorCalibrationBoundTo
    from oddCounterClaimNoOnRoadOrSensorCalibration to oddOnRoadAndSensorsOutOfScope;
  dependency oddCounterClaimNoSafetySOTIFOrComplianceBoundTo
    from oddCounterClaimNoSafetySOTIFOrCompliance to oddSafetyComplianceOutOfScope;
  dependency oddCounterClaimNoMemberProductOrScopeAdmissionBoundTo
    from oddCounterClaimNoMemberProductOrScopeAdmission to gapODDProductLineAdmissionOpen;
  dependency oddCounterClaimEnvironmentOpenNoVerdictBoundTo
    from oddCounterClaimEnvironmentOpenNoVerdict to gapODDVerificationEnvironmentOpen;

  /* ─── Phase 10 argumentation assurance view ─── */

  view oddMonitoringAssuranceView {
    viewpoint oddMonitoringAssuranceViewpoint : ArgumentationAssuranceViewpoint {
      frame oddVerdictAndProjectionAssuranceConcern;
    }
    doc /*
     * Planned assurance structure of INC-ODD-001 (slice 10a, before
     * execution). Shows seven claims, seven supporting arguments citing
     * VC-ODD-001 to VC-ODD-013, both retained evidence schemas, the
     * verification bench, and open gap GAP-ODD-003. Fourteen counter-claims
     * bind to framing non-claims, assumptions, and open gaps. Frames
     * oddVerdictAndProjectionAssuranceConcern in its own SAF domain.
     */
    expose oddHighwayAvailabilityClaim;
    expose oddOperationalStateClassificationClaim;
    expose oddFailClosedMonitorStateClaim;
    expose oddBoundaryNotificationExchangeClaim;
    expose oddMonitorRealizationStructureClaim;
    expose oddScoreMonitorAndAEBSIsolationClaim;
    expose oddVerdictAndProjectionAssuranceClaim;
    expose oddHighwayAvailabilityArgument;
    expose oddOperationalStateClassificationArgument;
    expose oddFailClosedMonitorStateArgument;
    expose oddBoundaryNotificationExchangeArgument;
    expose oddMonitorRealizationStructureArgument;
    expose oddScoreMonitorAndAEBSIsolationArgument;
    expose oddVerdictAndProjectionAssuranceArgument;
    expose oddCounterClaimProseOrSunnyDayIsNoVerdict;
    expose oddCounterClaimSimulatedTown06WorldOnly;
    expose oddCounterClaimExternalWorldOracleNotOnboardSensing;
    expose oddCounterClaimDrivingBaselineIsNoODDEvidence;
    expose oddCounterClaimNoFullTaxonomyCoverage;
    expose oddCounterClaimNoOODOMSOrVisionLanguageMonitoring;
    expose oddCounterClaimNoDriverAttentionMonitoring;
    expose oddCounterClaimNoLateralMRMControl;
    expose oddCounterClaimNoProtectedAEBSModification;
    expose oddCounterClaimNoMultiMemberODDVariability;
    expose oddCounterClaimNoOnRoadOrSensorCalibration;
    expose oddCounterClaimNoSafetySOTIFOrCompliance;
    expose oddCounterClaimNoMemberProductOrScopeAdmission;
    expose oddCounterClaimEnvironmentOpenNoVerdict;
    expose oddLoadProjectedRulesetVerification;
    expose oddEvaluateCODSampleWithin100MsVerification;
    expose oddPermitEngagementInsideODDVerification;
    expose oddWithholdEngagementOutsideODDVerification;
    expose oddTriggerControlledDisengagementOnDepartureVerification;
    expose oddWithholdEngagementWhenUnknownFailClosedVerification;
    expose oddTriggerFailClosedDisengagementOnLossVerification;
    expose oddPublishStateAndCauseSeparatelyWithin200MsVerification;
    expose oddExchangeMonitorOutputsOverSCOREVerification;
    expose oddRestoreEligibilityAfter3SecondsRecoveryVerification;
    expose oddRequireNewDriverRequestAfterDisengagementVerification;
    expose oddIssueZeroCommandsToIndependentAEBSVerification;
    expose oddRecordMonitorRunIdentityBeforeFirstSampleVerification;
    expose RetainedODDMonitoringRunEvidence;
    expose RetainedODDMonitoringRealizationInspection;
    expose ODDMonitoringVerificationBench;
    expose gapODDVerificationEnvironmentOpen;
    expose oddMonitoringQuestion;
    expose asmODDSimulatedWorldStandsIn;
    expose gapODDObservabilityOracleVsOnboard;
    expose asmODDBuildsOnDrivingBaseline;
    expose oddFullTaxonomyOutOfScope;
    expose oddOodOmsMonitoringOutOfScope;
    expose oddDriverMonitoringOutOfScope;
    expose oddMrmVehicleControlOutOfScope;
    expose oddAEBSModificationOutOfScope;
    expose oddProductLineVariabilityOutOfScope;
    expose oddOnRoadAndSensorsOutOfScope;
    expose oddSafetyComplianceOutOfScope;
    expose gapODDProductLineAdmissionOpen;
    expose oddClaimSupportedByHighwayAvailabilityArgument;
    expose oddClaimSupportedByOperationalStateArgument;
    expose oddClaimSupportedByFailClosedStateArgument;
    expose oddClaimSupportedByBoundaryNotificationArgument;
    expose oddClaimSupportedByRealizationStructureArgument;
    expose oddClaimSupportedByScoreAndAEBSIsolationArgument;
    expose oddClaimSupportedByVerdictAssuranceArgument;
    expose oddHighwayAvailabilityArgumentCitesCases;
    expose oddOperationalStateArgumentCitesCases;
    expose oddFailClosedStateArgumentCitesCases;
    expose oddBoundaryNotificationArgumentCitesCases;
    expose oddRealizationStructureArgumentCitesCases;
    expose oddScoreAndAEBSIsolationArgumentCitesCases;
    expose oddVerdictAssuranceArgumentCitesCases;
    expose oddCounterClaimProseOrSunnyDayIsNoVerdictBoundTo;
    expose oddCounterClaimSimulatedTown06WorldOnlyBoundTo;
    expose oddCounterClaimExternalWorldOracleNotOnboardSensingBoundTo;
    expose oddCounterClaimDrivingBaselineIsNoODDEvidenceBoundTo;
    expose oddCounterClaimNoFullTaxonomyCoverageBoundTo;
    expose oddCounterClaimNoOODOMSOrVisionLanguageMonitoringBoundTo;
    expose oddCounterClaimNoDriverAttentionMonitoringBoundTo;
    expose oddCounterClaimNoLateralMRMControlBoundTo;
    expose oddCounterClaimNoProtectedAEBSModificationBoundTo;
    expose oddCounterClaimNoMultiMemberODDVariabilityBoundTo;
    expose oddCounterClaimNoOnRoadOrSensorCalibrationBoundTo;
    expose oddCounterClaimNoSafetySOTIFOrComplianceBoundTo;
    expose oddCounterClaimNoMemberProductOrScopeAdmissionBoundTo;
    expose oddCounterClaimEnvironmentOpenNoVerdictBoundTo;
    attribute maxCompartmentEntries = 0;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  /* ─── Phase 10 verification-case definition table view ─── */

  concern oddMonitoringVerificationCasesConcern : VerificationCaseDefinitionConcern {
    doc /*
     * Verification engineers, systems engineers, and open-source reviewers
     * need all thirteen INC-ODD-001 verification cases (VC-ODD-001 to
     * VC-ODD-013) in one reviewable table. Each row binds to a SysML
     * verification case usage and shows its identifier, case name, verified
     * requirement, method, scenarios, criteria, and status.
     */
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view oddMonitoringVerificationCasesView : TVD::TableView {
    viewpoint oddMonitoringVerificationCasesViewpoint : VerificationCaseDefinitionViewpoint {
      frame oddMonitoringVerificationCasesConcern;
    }
    doc /*
     * Review table of all thirteen INC-ODD-001 verification cases (VC-ODD-001
     * to VC-ODD-013) verifying REQ-ODD-001 to REQ-ODD-013 one-to-one. Each row
     * binds to a verification case usage and shows its identifier, case name,
     * verified requirement, method, scenarios, criteria, and status.
     */
    expose oddLoadProjectedRulesetVerification;
    expose oddEvaluateCODSampleWithin100MsVerification;
    expose oddPermitEngagementInsideODDVerification;
    expose oddWithholdEngagementOutsideODDVerification;
    expose oddTriggerControlledDisengagementOnDepartureVerification;
    expose oddWithholdEngagementWhenUnknownFailClosedVerification;
    expose oddTriggerFailClosedDisengagementOnLossVerification;
    expose oddPublishStateAndCauseSeparatelyWithin200MsVerification;
    expose oddExchangeMonitorOutputsOverSCOREVerification;
    expose oddRestoreEligibilityAfter3SecondsRecoveryVerification;
    expose oddRequireNewDriverRequestAfterDisengagementVerification;
    expose oddIssueZeroCommandsToIndependentAEBSVerification;
    expose oddRecordMonitorRunIdentityBeforeFirstSampleVerification;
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

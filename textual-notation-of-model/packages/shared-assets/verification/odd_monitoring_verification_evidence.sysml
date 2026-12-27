/*
 * Highway ODD monitoring verification and evidence for ODD-CONFIG-001.
 * The retained verdicts apply only to campaign odd-live-20261206 at 7ecb7ac8.
 * The live configuration paths identify projection inputs, not a new run.
 *
 * Each case checks one requirement of DE4SDV_ODDMonitoringNeedsRequirements
 * against its success criteria and adds no criterion of its own. Each case
 * binds the requirement subject to oddMonitorSoftware inside ODD-CONFIG-001.
 * Thirteen cases cover all thirteen requirements one-to-one:
 *
 * - VC-ODD-001 (inspect): inspects the realization, full monitor
 *   software, and each judged run's monitor run identity for REQ-ODD-001.
 * - VC-ODD-002 to VC-ODD-011 and VC-ODD-013 (test): eleven test cases reading
 *   retained run records across SC-ODD-001 to SC-ODD-006. VC-ODD-009 also reads
 *   the realization inspection alongside runtime bus traces.
 * - VC-ODD-012 (analyze): analyzes both the realization inspection and
 *   runtime bus traces across SC-ODD-001 to SC-ODD-006 for REQ-ODD-012.
 *
 * Judged closed-loop campaign odd-live-20261206 ran on Town06_Opt at commit
 * 7ecb7ac8 (tested feature commit 595eb71e, tree e5735996). That campaign ran
 * CARLA 1.0-14ac3b1a5, Eclipse S-CORE mw::com 0.6.0, and Enforcing AAOS SDV
 * guests. All thirteen cases yield Pass (bounded) (passBoundedVerification)
 * across twenty-one judged runs (EVID-ODD-001 to EVID-ODD-021) and one static
 * inspection (EVID-ODD-022). All thirteen requirements (REQ-ODD-001 to
 * REQ-ODD-013) record VVStatus::Completed. Stakeholder validation of
 * NEED-ODD-001 to NEED-ODD-010 stays planned (SC-ODD-007 to SC-ODD-016).
 * GAP-ODD-003 records the deferred System 2 limits.
 *
 * A run is unjudged if COD samples depart from the 100 ms simulation-time
 * cadence outside injected observation-loss faults. A run is also unjudged if
 * input or output traces lack simulation timestamps, or if active faults start
 * before startup recovery completes and assistance engages. Each scenario run
 * extends at least 1.0 s of simulation time past its final event, and at least
 * 4.0 s past return inside bounds in SC-ODD-006. Missing, partial, or unjudged
 * records give inconclusiveMissingEvidence, never pass. A fail stays a recorded
 * result and never loosens a bound, deadline, or scenario.
 *
 * Six outcomes map onto native VerdictKind (pass, fail, inconclusive, error).
 * Two schemas define run records and realization inspection records. Both
 * bind ODD-CONFIG-001 and its receipt SHA-256. Seven claims and their
 * arguments address the seven stakeholder concerns. Fourteen counter-claims
 * identify the limits of these claims, the assumptions and the gaps.
 * This verification makes no hardware sensor, on-road,
 * safety, SOTIF, compliance, certification, or member-product admission claim.
 */
package DE4SDV_ODDMonitoringVerificationEvidence {
  private import DE4SDV_IncrementGovernance::IncrementAssumption;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;
  private import DE4SDV_IncrementGovernance::System2EngineeringAndAssuranceSystem;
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
  private import DE4SDV_ODDMonitoringSystem::asmODDBuildsOnDrivingBaseline;
  private import DE4SDV_ODDMonitoringSystem::asmODDDeclaredBoundsSufficient;
  private import DE4SDV_ODDMonitoringSystem::gapODDObservabilityOracleVsOnboard;
  private import DE4SDV_ODDMonitoringSystem::gapODDProductLineAdmissionOpen;
  private import DE4SDV_ODDMonitoringSystem::oddHighwayAvailabilityConcern;
  private import DE4SDV_ODDMonitoringSystem::oddOperationalStateConcern;
  private import DE4SDV_ODDMonitoringSystem::oddFailClosedMonitorStateConcern;
  private import DE4SDV_ODDMonitoringSystem::oddBoundaryObservationExchangeConcern;
  private import DE4SDV_ODDMonitoringSystem::oddMonitorRealizationStructureConcern;
  private import DE4SDV_ODDMonitoringSystem::oddScoreMonitorAndNotificationPathConcern;
  private import DE4SDV_ODDMonitoringSystem::oddVerdictAndProjectionAssuranceConcern;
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
     * Operational scenario of a judged run.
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
     * Outcome of evaluating retained evidence against an ODD monitor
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
     * through scenario completion, and scenario names its identity.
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
     * inconclusive, never pass. Twenty-one retained run records
     * (EVID-ODD-001 to EVID-ODD-021) exist from campaign odd-live-20261206.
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
     * Evidence record schema for inspecting the realization, full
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
     * inconclusive, never pass. One retained static realization inspection
     * record (EVID-ODD-022) exists from campaign odd-live-20261206.
     */
    attribute configurationIdentity : ScalarValues::String;
    attribute receiptSha256 : ScalarValues::String;
    attribute modelRevision : ScalarValues::String;
    attribute inspectedRealization : ScalarValues::String;
    attribute inspectorIdentity : ScalarValues::String;
    attribute claimBoundary : ScalarValues::String;
  }

  part oddMonitoringVerificationEnvironment : System2EngineeringAndAssuranceSystem {
    doc /*
     * A closed-loop CARLA bench uses the OpenDRIVE-pinned Town06_Opt map
     * to represent the European divided highway corridor. It reuses the
     * driving bench map for its highway straights, gentle bends and off-ramp
     * exits. System 2 must deterministically project the ASAM OpenODD 1.0.0
     * JSON artifact, monitor ruleset configuration and scenario tables from
     * SysML v2. No one maintains a second ODD specification by hand.
     * Scenarios cover in-ODD driving,
     * pre-activation inhibition, weather and illumination ramps, speed or zone
     * exits and perception-loss faults.
     *
     * The projection scripts, scenarios, CARLA server, cloud hosts, weather
     * and zone injectors, AAOS SDV capture, recordings and fail-closed
     * evaluators stay outside System 1. None is a vehicle feature. Readiness
     * probe P1 checked weather, visibility and zone observability on
     * Town06_Opt. It provides feasibility data, not a verification verdict.
     */
  }

  item asmODDSimulatedWorldStandsIn : IncrementAssumption {
    doc /*
     * Closed-loop CARLA simulation on Town06_Opt with repeatable weather,
     * illumination, zone and sensor-fault injection stands in for the European
     * highway corridor at the bench level. It gives no physical weather, real
     * sensor, real GNSS map-matching or on-road evidence. Every measured
     * verdict belongs to that simulated environment and configuration only.
     */
  }

  part def ODDMonitoringVerificationBench {
    doc /*
     * Verification bench context. System 1 is the configured
     * product ODD-CONFIG-001, referenced rather than owned.
     * oddVerifiedMonitor binds the subject of REQ-ODD-001 to REQ-ODD-013 to
     * oddMonitorSoftware inside ODD-CONFIG-001. That realization specializes
     * ODDComplianceMonitorSystem inside ODDMonitoringPhysicalSystem. The
     * System 2 test environment is oddMonitoringVerificationEnvironment. It
     * ran judged campaign odd-live-20261206 while keeping explicit residual
     * bounds in GAP-ODD-003. The bench makes no product-line selection.
     */
    ref part oddSystem1ConfiguredProduct :> DE4SDV_ODDMonitoringVariabilityConfiguration::configuredProduct;
    ref part oddVerifiedMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem
      = oddSystem1ConfiguredProduct.oddMonitoringRealization.centralComputer.oddMonitorSoftware;
  }

  part oddMonitoringVerificationBench : ODDMonitoringVerificationBench;

  item <'GAP-ODD-003'> gapODDVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * Bounded residual: the System 1 monitor and System 2 bench executed judged
     * campaign odd-live-20261206 on Town06_Opt at commit 7ecb7ac8 (tree
     * e5735996). All thirteen cases (VC-ODD-001 to VC-ODD-013) yield Pass
     * (bounded) across twenty-one judged runs (EVID-ODD-001 to EVID-ODD-021)
     * and one static inspection (EVID-ODD-022). Inspection and runtime traces
     * showed zero overrides, zero parallel copies, and zero AEBS writes.
     *
     * The accepted input limit is gapODDObservabilityOracleVsOnboard.
     * Roadway, zone, precipitation, visibility and illumination arrive from
     * CARLA telemetry on mw::com 7422, not onboard cameras. The evidence
     * assumes asmODDSimulatedWorldStandsIn and asmODDDeclaredBoundsSufficient.
     *
     * The following bench limits remain deferred:
     * - The standalone odd_candidate_gate_consumer received mw::com 7423
     *   with 0/21 mismatches. VisionPilot internal wiring remains outside
     *   this test (GAP-ODD-001).
     * - Enforcing sdv_core_cf accepted live 0x4df4 subscriptions across all
     *   twenty-one runs. The IVI APK compiled cleanly (e6dbfa53...), but did
     *   not install on sdv_ivi_cf (GAP-ODD-002).
     * - sdv_someip_broker_agent emits no per-frame INFO logs on reflection
     *   forwarding.
     * Stakeholder validation of NEED-ODD-001 to NEED-ODD-010 remains separate
     * and planned (SC-ODD-007 to SC-ODD-016).
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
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
    attribute verificationScenarios : ScalarValues::String = "Physical and software realization, full monitor software, and judged runs (SC-ODD-001 to SC-ODD-006)";
    attribute verificationCriteria : ScalarValues::String = "Pass if realization inspection and judged run identity records show the full runtime ODD monitor reads every bound solely from deterministic SysML-projected highway_corridor.openodd.json with zero overrides and zero parallel copies; fail on override or drift; inconclusive if missing or unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
     * Test of REQ-ODD-009. collectData retains the realization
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
    attribute verificationScenarios : ScalarValues::String = "Physical and software realization and SC-ODD-001 to SC-ODD-006";
    attribute verificationCriteria : ScalarValues::String = "Pass if realization inspection and judged run bus traces confirm all permit/inhibit gates and controlled disengagement triggers traverse Eclipse S-CORE to candidate and status publications traverse Eclipse S-CORE toward AAOS SDV; fail on bypass; inconclusive if missing or unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
     * Analysis of REQ-ODD-012. collectData retains the realization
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
    attribute verificationScenarios : ScalarValues::String = "Physical and software realization, monitor code and SC-ODD-001 to SC-ODD-006";
    attribute verificationCriteria : ScalarValues::String = "Pass if realization analysis and judged run bus traces show zero static interfaces, commands, gates, or state overrides to protected AEBS; fail on any hook or command; inconclusive if missing or unjudged.";
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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
     * the projected highway_corridor.openodd.json. Independent commit checkout,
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
    attribute verificationStatus : ScalarValues::String = "Pass (bounded)";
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

  /* ─── Thirteen verification case usages (VC-ODD-001 to VC-ODD-013, all Pass (bounded)) ─── */

  verification <'VC-ODD-001'> oddLoadProjectedRulesetVerification : ODDLoadProjectedRulesetVerification {
    doc /*
     * Bounded inspection of REQ-ODD-001 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-022 and EVID-ODD-001 to EVID-ODD-021). Ten
     * C++20 monitor and contract files show zero hard-coded overrides and zero
     * parallel copies. All twenty-one judged runs match
     * highway_corridor.openodd.json SHA-256 acc96cee.... Status: Pass
     * (bounded).
     */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-002'> oddEvaluateCODSampleWithin100MsVerification : ODDEvaluateCODSampleWithin100MsVerification {
    doc /*
     * Bounded test of REQ-ODD-002 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-001 to EVID-ODD-021). All 1,372 COD samples
     * across twenty-one Town06_Opt runs matched the reference oracle
     * one-to-one. Worst evaluation latency measured 10.179 ms against the 100
     * ms limit. Status: Pass (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-003'> oddPermitEngagementInsideODDVerification : ODDPermitEngagementInsideODDVerification {
    doc /*
     * Bounded test of REQ-ODD-003 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-001 and EVID-ODD-002). Both nominal
     * SC-ODD-001 runs permitted activation after startup recovery in inODD and
     * boundaryWarning within 200 ms with zero inhibitions. Status: Pass
     * (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-004'> oddWithholdEngagementOutsideODDVerification : ODDWithholdEngagementOutsideODDVerification {
    doc /*
     * Bounded test of REQ-ODD-004 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-003 to EVID-ODD-009). All seven SC-ODD-002
     * single-attribute out-of-ODD runs inhibited activation within 200 ms with
     * zero engagement permit gates. Status: Pass (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-005'> oddTriggerControlledDisengagementOnDepartureVerification : ODDTriggerControlledDisengagementOnDepartureVerification {
    doc /*
     * Bounded test of REQ-ODD-005 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-010 to EVID-ODD-014). All five SC-ODD-003 and
     * SC-ODD-004 active departure runs issued controlledDisengage within 300 ms
     * with zero spurious triggers. Status: Pass (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-006'> oddWithholdEngagementWhenUnknownFailClosedVerification : ODDWithholdEngagementWhenUnknownFailClosedVerification {
    doc /*
     * Bounded test of REQ-ODD-006 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-015 to EVID-ODD-017). All three
     * pre-activation SC-ODD-005 unknownFailClosed runs inhibited activation
     * with exact cause within 200 ms and emitted zero permits. Status: Pass
     * (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-007'> oddTriggerFailClosedDisengagementOnLossVerification : ODDTriggerFailClosedDisengagementOnLossVerification {
    doc /*
     * Bounded test of REQ-ODD-007 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-018 and EVID-ODD-019). Active invalid COD
     * sample disengaged within 200 ms. Active stream silence disengaged at +300
     * ms inside (200 ms, 400 ms] with zero early triggers. Status: Pass
     * (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-008'> oddPublishStateAndCauseSeparatelyWithin200MsVerification : ODDPublishStateAndCauseSeparatelyWithin200MsVerification {
    doc /*
     * Bounded test of REQ-ODD-008 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-001 to EVID-ODD-021). All sixty state
     * transitions, inhibitions, and disengagements published exact state and
     * cause on channel 7424 / 0x4df4 within 200 ms. Collision warning 0x4df1
     * stayed separate. Status: Pass (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-009'> oddExchangeMonitorOutputsOverSCOREVerification : ODDExchangeMonitorOutputsOverSCOREVerification {
    doc /*
     * Bounded test of REQ-ODD-009 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-022 and EVID-ODD-001 to EVID-ODD-021). All
     * six mw::com services (7420 to 7425) and standalone
     * odd_candidate_gate_consumer (0/21 mismatches) ran cleanly. Enforcing
     * sdv_core_cf accepted live 0x4df4 TCP subscriptions across 21/21 runs.
     * Status: Pass (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-010'> oddRestoreEligibilityAfter3SecondsRecoveryVerification : ODDRestoreEligibilityAfter3SecondsRecoveryVerification {
    doc /*
     * Bounded test of REQ-ODD-010 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-001 to EVID-ODD-021). All twelve startup
     * warm-ups and both SC-ODD-006 recoveries held fail-closed under 3.0 s.
     * Interruption reset the timer, and eligibility restored inside [3.0 s, 3.5
     * s]. Status: Pass (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-011'> oddRequireNewDriverRequestAfterDisengagementVerification : ODDRequireNewDriverRequestAfterDisengagementVerification {
    doc /*
     * Bounded test of REQ-ODD-011 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-020 and EVID-ODD-021). Post-disengagement
     * latch emitted zero automatic permits and inhibited one premature request.
     * Manual re-engagement succeeded strictly after recovery within 200 ms.
     * Status: Pass (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-012'> oddIssueZeroCommandsToIndependentAEBSVerification : ODDIssueZeroCommandsToIndependentAEBSVerification {
    doc /*
     * Bounded analysis of REQ-ODD-012 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-022 and EVID-ODD-001 to EVID-ODD-021). Static
     * inspection and runtime bus traces confirmed zero static interfaces and
     * zero runtime writes to independent AEBS or forbidden channels. Status:
     * Pass (bounded).
     */
    @VerificationMethod{ kind = analyze; }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  verification <'VC-ODD-013'> oddRecordMonitorRunIdentityBeforeFirstSampleVerification : ODDRecordMonitorRunIdentityBeforeFirstSampleVerification {
    doc /*
     * Bounded test of REQ-ODD-013 on ODD-CONFIG-001 from campaign
     * odd-live-20261206 (EVID-ODD-001 to EVID-ODD-022). All twenty-one runs
     * wrote odd_run_identity.json before the first COD sample. Clean-checkout
     * re-projection at commit 7ecb7ac8 reproduced OpenODD SHA-256 acc96cee...
     * with zero mismatches. Status: Pass (bounded).
     */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> oddMonitoringVerificationBench;
  }

  /* ─── System 2 verification performer and environment gap links ─── */

  part oddMonitoringVerificationSystem : System2EngineeringAndAssuranceSystem {
    doc /*
     * System 2 performs all thirteen cases against ODD-CONFIG-001.
     * It represents the highway world, weather and zone injectors, scenario
     * drivers, bus tracers, and evaluators outside System 1. The topology
     * oddMonitoringBenchRuntimeTopology specifies the projection bounds,
     * runtime bindings, and 21-run schedule in SysML. System 2 ran campaign
     * odd-live-20261206 (EVID-ODD-001 to EVID-ODD-022). GAP-ODD-003 records
     * the residual limits.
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
  dependency oddEnvironmentGapContinuesObservabilityBoundary
    from gapODDVerificationEnvironmentOpen to gapODDObservabilityOracleVsOnboard;
  dependency oddEnvironmentGapContinuesCandidateGateConsumer
    from gapODDVerificationEnvironmentOpen to gapODDCandidateGateConsumerUnbuilt;
  dependency oddEnvironmentGapContinuesStatusGuestBrokerAndApp
    from gapODDVerificationEnvironmentOpen to gapODDStatusGuestBrokerAndAppUnbuilt;
  dependency oddEnvironmentGapContinuesSimulatedWorldAssumption
    from gapODDVerificationEnvironmentOpen to asmODDSimulatedWorldStandsIn;
  dependency oddEnvironmentGapContinuesDeclaredBoundsAssumption
    from gapODDVerificationEnvironmentOpen to asmODDDeclaredBoundsSufficient;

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
     * its System 1 element via ReferenceSubsetting rather than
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
     * monitor interface (service IDs 7420 to 7425). Each usage mirrors one
     * signal mapping record (MAP-ODD-RULESET-BOUNDS to
     * MAP-ODD-STATUS-NOTIFICATION). libraryAsilLiteral carries only the token
     * required by the Eclipse S-CORE LoLa schema and makes no safety claim.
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
     * Concrete usages reference the SDV Core guest and IVI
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
     * Closed-loop judged campaign schedule for ODD-CONFIG-001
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
     * for ODD-CONFIG-001. Each role binds an authoritative SysML package, the
     * ADR 0011 OpenODD exporter, or the wire contract header entering run
     * identity reproduction.
     */
    attribute roleName : ScalarValues::String;
    attribute repoPath : ScalarValues::String;
  }

  part def ODDMonitoringBenchRuntimeTopology {
    doc /*
     * System 2 projection and bench runtime topology specification for
     * ODD-CONFIG-001. It holds the machine-readable highway ODD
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
     * Concrete System 2 projection and bench runtime model for
     * ODD-CONFIG-001. Every System 1 software element and AAOS SDV guest part
     * references DE4SDV_ODDMonitoringPhysicalSoftwareRealization via
     * ReferenceSubsetting. On-demand ADR 0011 projection reads this model from
     * the pinned SysML v2 API or serialized export. It emits
     * highway_corridor.openodd.json and runtime S-CORE configs with zero
     * committed YAML or JSON copies. The retained verdicts apply only to
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996).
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
      attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_system.sysml";
    }

    part :>> operationalDomainModelConfigRole {
      attribute :>> roleName = "sysml_operational_domain_types";
      attribute :>> repoPath = "textual-notation-of-model/packages/architecture/operational_domain.sysml";
    }

    part :>> operationalContextModelConfigRole {
      attribute :>> roleName = "sysml_operational_context";
      attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_operational_context.sysml";
    }

    part :>> needsRequirementsModelConfigRole {
      attribute :>> roleName = "sysml_needs_and_requirements";
      attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_needs_requirements.sysml";
    }

    part :>> functionalArchitectureModelConfigRole {
      attribute :>> roleName = "sysml_functional_architecture";
      attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_functional_architecture.sysml";
    }

    part :>> logicalArchitectureModelConfigRole {
      attribute :>> roleName = "sysml_logical_architecture";
      attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_logical_architecture.sysml";
    }

    part :>> physicalSoftwareModelConfigRole {
      attribute :>> roleName = "sysml_physical_software_realization";
      attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/adas-ad/odd_monitoring_physical_software_realization.sysml";
    }

    part :>> variabilityConfigRole {
      attribute :>> roleName = "sysml_variability_configuration";
      attribute :>> repoPath = "textual-notation-of-model/packages/features/odd/odd_monitoring_variability_configuration.sysml";
    }

    part :>> verificationEvidenceModelConfigRole {
      attribute :>> roleName = "sysml_verification_and_bench_topology";
      attribute :>> repoPath = "textual-notation-of-model/packages/shared-assets/verification/odd_monitoring_verification_evidence.sysml";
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

  /* ─── Twenty-two retained evidence records (campaign odd-live-20261206) ─── */

  item oddRun01NominalClearDayEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-001. Retained run evidence record for
     * sc_odd_001_nominal_clear_day (SC-ODD-001, nominalHighwayDriving) from
     * judged campaign odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw
     * archive SHA-256 digests sit in evidence/odd-live-20261206/ (file
     * SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_001_nominal_clear_day";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::nominalHighwayDriving;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=a607ddf12585925fc8ebdaeb3577b528b60b27f362a2bb59fc1de171af63655e modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:40:41Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.5 durationSimS=5.5 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=2.0 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=15 onboard7421=56 external7422=56 assessments=56 maxEvalLatencyMs=0.05 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:4336 gates=[permit@3.5s(nominalInsideEnvelope)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope)]";
    attribute :>> claimBoundary = "Run sc_odd_001_nominal_clear_day (SC-ODD-001, nominalHighwayDriving) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun02LightRainBoundaryWarningEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-002. Retained run evidence record for
     * sc_odd_001_light_rain_boundary_warning (SC-ODD-001,
     * nominalHighwayDriving) from judged campaign odd-live-20261206 at commit
     * 7ecb7ac8 (tree e5735996). Raw archive SHA-256 digests sit in
     * evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_001_light_rain_boundary_warning";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::nominalHighwayDriving;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=86d8c56c33736bde25a1c45898f16def19434add9a029e591bb01416a9eda718 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:40:56Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.5 durationSimS=5.5 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=2.0 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0005 maxWeatherErr=0.0 ruleset7420=10 onboard7421=56 external7422=56 assessments=56 maxEvalLatencyMs=0.029 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:5374 gates=[permit@3.5s(approachingZoneBoundary)] statuses=[unknownFailClosed@0.0s(startupWarmup),boundaryWarning@3.0s(approachingZoneBoundary)]";
    attribute :>> claimBoundary = "Run sc_odd_001_light_rain_boundary_warning (SC-ODD-001, nominalHighwayDriving) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun03RoadwayClassInhibitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-003. Retained run evidence record for sc_odd_002_roadway_class
     * (SC-ODD-002, preActivationInhibition) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_002_roadway_class";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::preActivationInhibition;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=596a15ab29598cd6b063f6adece85281b3643132476f283d470c37c556f6a27d modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:41:07Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.0 durationSimS=5.0 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=10 onboard7421=51 external7422=51 assessments=51 maxEvalLatencyMs=0.045 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:4644 gates=[inhibit@3.5s(outsideRoadwayClass)] statuses=[outOfODD@0.0s(outsideRoadwayClass),outOfODD@3.5s(outsideRoadwayClass)]";
    attribute :>> claimBoundary = "Run sc_odd_002_roadway_class (SC-ODD-002, preActivationInhibition) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun04LaneMarkingsInhibitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-004. Retained run evidence record for sc_odd_002_lane_markings
     * (SC-ODD-002, preActivationInhibition) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_002_lane_markings";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::preActivationInhibition;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=f27651402b0e4ee82ce0c4a18e0c7ca5611a2b5901322634b2dbb0c7807df180 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:41:18Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.0 durationSimS=5.0 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0005 maxWeatherErr=0.0 ruleset7420=10 onboard7421=51 external7422=51 assessments=51 maxEvalLatencyMs=0.031 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:4476 gates=[inhibit@3.5s(outsideLaneMarkings)] statuses=[outOfODD@0.0s(outsideLaneMarkings),outOfODD@3.5s(outsideLaneMarkings)]";
    attribute :>> claimBoundary = "Run sc_odd_002_lane_markings (SC-ODD-002, preActivationInhibition) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun05AuthorizedZoneInhibitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-005. Retained run evidence record for sc_odd_002_authorized_zone
     * (SC-ODD-002, preActivationInhibition) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_002_authorized_zone";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::preActivationInhibition;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=73b441f1886c88b6d9a461675df547126c42a017bdd51ec40c9877b757862fab modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:41:29Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.0 durationSimS=5.0 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.1766 maxWeatherErr=0.0 ruleset7420=10 onboard7421=51 external7422=51 assessments=51 maxEvalLatencyMs=0.046 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:5326 gates=[inhibit@3.5s(outsideAuthorizedZone)] statuses=[outOfODD@0.0s(outsideAuthorizedZone),outOfODD@3.5s(outsideAuthorizedZone)]";
    attribute :>> claimBoundary = "Run sc_odd_002_authorized_zone (SC-ODD-002, preActivationInhibition) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun06PrecipitationInhibitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-006. Retained run evidence record for sc_odd_002_precipitation
     * (SC-ODD-002, preActivationInhibition) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_002_precipitation";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::preActivationInhibition;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=4786bdda9e66f779a3355a360559dce581a3a3969d72180a23e1a3496598c885 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:41:39Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.0 durationSimS=5.0 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=10 onboard7421=51 external7422=51 assessments=51 maxEvalLatencyMs=0.047 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:4350 gates=[inhibit@3.5s(outsidePrecipitation)] statuses=[outOfODD@0.0s(outsidePrecipitation),outOfODD@3.5s(outsidePrecipitation)]";
    attribute :>> claimBoundary = "Run sc_odd_002_precipitation (SC-ODD-002, preActivationInhibition) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun07VisibilityInhibitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-007. Retained run evidence record for sc_odd_002_visibility
     * (SC-ODD-002, preActivationInhibition) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_002_visibility";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::preActivationInhibition;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=c1152c6c55f2e45c6a3e43a28d07ea83b06e0687fae48aeaeb008b767c3275ef modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:41:50Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.0 durationSimS=5.0 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=10 onboard7421=51 external7422=51 assessments=51 maxEvalLatencyMs=0.039 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:4638 gates=[inhibit@3.5s(outsideVisibility)] statuses=[outOfODD@0.0s(outsideVisibility),outOfODD@3.5s(outsideVisibility)]";
    attribute :>> claimBoundary = "Run sc_odd_002_visibility (SC-ODD-002, preActivationInhibition) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun08IlluminationInhibitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-008. Retained run evidence record for sc_odd_002_illumination
     * (SC-ODD-002, preActivationInhibition) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_002_illumination";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::preActivationInhibition;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=977a681618b8953ed354dd6c280ac40a46462280d48dcf54ecc74054f1a2bc5f modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:42:00Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.0 durationSimS=5.0 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=10 onboard7421=51 external7422=51 assessments=51 maxEvalLatencyMs=10.154 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:5798 gates=[inhibit@3.5s(outsideIllumination)] statuses=[outOfODD@0.0s(outsideIllumination),outOfODD@3.5s(outsideIllumination)]";
    attribute :>> claimBoundary = "Run sc_odd_002_illumination (SC-ODD-002, preActivationInhibition) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun09EgoSpeedInhibitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-009. Retained run evidence record for sc_odd_002_ego_speed
     * (SC-ODD-002, preActivationInhibition) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_002_ego_speed";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::preActivationInhibition;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=809c0ebbd31085d67bce44d685d1604f738968ebe208e91de6763d7e08f59439 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:42:11Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.0 durationSimS=5.0 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0003 maxWeatherErr=0.0 ruleset7420=10 onboard7421=51 external7422=51 assessments=51 maxEvalLatencyMs=0.044 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:4166 gates=[inhibit@3.5s(outsideEgoSpeed)] statuses=[outOfODD@0.0s(outsideEgoSpeed),outOfODD@3.5s(outsideEgoSpeed)]";
    attribute :>> claimBoundary = "Run sc_odd_002_ego_speed (SC-ODD-002, preActivationInhibition) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun10HeavyRainExitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-010. Retained run evidence record for sc_odd_003_heavy_rain_exit
     * (SC-ODD-003, weatherOrIlluminationExit) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_003_heavy_rain_exit";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::weatherOrIlluminationExit;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=edead15a5dd94a77fecb6eb736b39ea8aeed2bbcde7763468f75e62d584b5efd modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:42:21Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=6.5 durationSimS=6.5 cadenceMs=100 faultStartSimS=5.0 lastEventSimS=5.0 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=11 onboard7421=66 external7422=66 assessments=66 maxEvalLatencyMs=0.038 act7425=1 gate7423=2 candidateGateMatches=2/2 status7424=3 someip0x4df4=3 someipSubscribeAccepted=true client=192.168.98.3:4270 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@5.0s(outsidePrecipitation)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),outOfODD@5.0s(outsidePrecipitation)]";
    attribute :>> claimBoundary = "Run sc_odd_003_heavy_rain_exit (SC-ODD-003, weatherOrIlluminationExit) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun11DenseFogExitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-011. Retained run evidence record for sc_odd_003_dense_fog_exit
     * (SC-ODD-003, weatherOrIlluminationExit) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_003_dense_fog_exit";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::weatherOrIlluminationExit;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=ca443312823cff09f5d033302cfd3a56530902ecdeae2b3296f299f9ed1cf1a4 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:42:33Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=6.5 durationSimS=6.5 cadenceMs=100 faultStartSimS=5.0 lastEventSimS=5.0 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=11 onboard7421=66 external7422=66 assessments=66 maxEvalLatencyMs=10.179 act7425=1 gate7423=2 candidateGateMatches=2/2 status7424=3 someip0x4df4=3 someipSubscribeAccepted=true client=192.168.98.3:4484 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@5.0s(outsideVisibility)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),outOfODD@5.0s(outsideVisibility)]";
    attribute :>> claimBoundary = "Run sc_odd_003_dense_fog_exit (SC-ODD-003, weatherOrIlluminationExit) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun12NightExitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-012. Retained run evidence record for sc_odd_003_night_exit
     * (SC-ODD-003, weatherOrIlluminationExit) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_003_night_exit";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::weatherOrIlluminationExit;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=b9c904fc2b3be0da85ef172efa2da3adc1f5b4492ccb510d070787dded7e8abc modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:42:45Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=6.5 durationSimS=6.5 cadenceMs=100 faultStartSimS=5.0 lastEventSimS=5.0 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=11 onboard7421=66 external7422=66 assessments=66 maxEvalLatencyMs=0.033 act7425=1 gate7423=2 candidateGateMatches=2/2 status7424=3 someip0x4df4=3 someipSubscribeAccepted=true client=192.168.98.3:4408 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@5.0s(outsideIllumination)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),outOfODD@5.0s(outsideIllumination)]";
    attribute :>> claimBoundary = "Run sc_odd_003_night_exit (SC-ODD-003, weatherOrIlluminationExit) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun13OverspeedExitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-013. Retained run evidence record for sc_odd_004_overspeed_exit
     * (SC-ODD-004, speedOrZoneBoundaryExit) from judged campaign
     * odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256
     * digests sit in evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_004_overspeed_exit";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::speedOrZoneBoundaryExit;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=90f0494cf94796eee70c4749096b8bac9835f0338da437d36af634e27db0fa5e modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:42:57Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=8.0 durationSimS=8.0 cadenceMs=100 faultStartSimS=6.5 lastEventSimS=6.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=13 onboard7421=81 external7422=81 assessments=81 maxEvalLatencyMs=0.044 act7425=1 gate7423=2 candidateGateMatches=2/2 status7424=3 someip0x4df4=3 someipSubscribeAccepted=true client=192.168.98.3:4900 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@6.5s(outsideEgoSpeed)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),outOfODD@6.5s(outsideEgoSpeed)]";
    attribute :>> claimBoundary = "Run sc_odd_004_overspeed_exit (SC-ODD-004, speedOrZoneBoundaryExit) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun14ZoneBoundaryExitEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-014. Retained run evidence record for
     * sc_odd_004_zone_boundary_exit (SC-ODD-004, speedOrZoneBoundaryExit) from
     * judged campaign odd-live-20261206 at commit 7ecb7ac8 (tree e5735996). Raw
     * archive SHA-256 digests sit in evidence/odd-live-20261206/ (file
     * SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_004_zone_boundary_exit";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::speedOrZoneBoundaryExit;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=57bab2c9f0489974f9f27fd67bf561b741af447f3ce794eef6da3403057690bb modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:43:11Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=10.5 durationSimS=10.5 cadenceMs=100 faultStartSimS=9.0 lastEventSimS=9.0 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.13 maxWeatherErr=0.0 ruleset7420=15 onboard7421=106 external7422=106 assessments=106 maxEvalLatencyMs=0.043 act7425=1 gate7423=2 candidateGateMatches=2/2 status7424=4 someip0x4df4=4 someipSubscribeAccepted=true client=192.168.98.3:5406 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@9.0s(outsideAuthorizedZone)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),boundaryWarning@4.9s(approachingZoneBoundary),outOfODD@9.0s(outsideAuthorizedZone)]";
    attribute :>> claimBoundary = "Run sc_odd_004_zone_boundary_exit (SC-ODD-004, speedOrZoneBoundaryExit) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun15PreactStartupWarmupEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-015. Retained run evidence record for
     * sc_odd_005_preact_startup_warmup (SC-ODD-005,
     * unavailableOrStaleObservations) from judged campaign odd-live-20261206 at
     * commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256 digests sit in
     * evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_005_preact_startup_warmup";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::unavailableOrStaleObservations;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=09a8019616f09d937fd993e1a8d733d10a461caec072b6a4615e6370fdb13300 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:43:27Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=4.5 durationSimS=4.5 cadenceMs=100 faultStartSimS=none lastEventSimS=1.5 returnInsideBoundsSimS=none postEventTailSimS=3.0 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=9 onboard7421=46 external7422=46 assessments=46 maxEvalLatencyMs=0.025 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=3 someip0x4df4=3 someipSubscribeAccepted=true client=192.168.98.3:5438 gates=[inhibit@1.5s(startupWarmup)] statuses=[unknownFailClosed@0.0s(startupWarmup),unknownFailClosed@1.5s(startupWarmup),inODD@3.0s(nominalInsideEnvelope)]";
    attribute :>> claimBoundary = "Run sc_odd_005_preact_startup_warmup (SC-ODD-005, unavailableOrStaleObservations) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun16PreactInvalidSampleEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-016. Retained run evidence record for
     * sc_odd_005_preact_invalid_sample (SC-ODD-005,
     * unavailableOrStaleObservations) from judged campaign odd-live-20261206 at
     * commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256 digests sit in
     * evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_005_preact_invalid_sample";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::unavailableOrStaleObservations;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=29674ad002545b872a07106cd3e8fefb68cf4ab4b2725d999e3bf3be63a20752 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:43:37Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=5.0 durationSimS=5.0 cadenceMs=100 faultStartSimS=none lastEventSimS=3.5 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=10 onboard7421=51 external7422=51 assessments=51 maxEvalLatencyMs=10.174 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=2 someip0x4df4=2 someipSubscribeAccepted=true client=192.168.98.3:4342 gates=[inhibit@3.5s(observationInvalid)] statuses=[unknownFailClosed@0.0s(observationInvalid),unknownFailClosed@3.5s(observationInvalid)]";
    attribute :>> claimBoundary = "Run sc_odd_005_preact_invalid_sample (SC-ODD-005, unavailableOrStaleObservations) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun17PreactStreamSilenceEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-017. Retained run evidence record for
     * sc_odd_005_preact_stream_silence (SC-ODD-005,
     * unavailableOrStaleObservations) from judged campaign odd-live-20261206 at
     * commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256 digests sit in
     * evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_005_preact_stream_silence";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::unavailableOrStaleObservations;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=a3b2445f90833e3a77bf3e52d8af32eea8773f6a75a54887ee27e37905092549 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:43:47Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=3.5 durationSimS=3.5 cadenceMs=100 faultStartSimS=1.0 lastEventSimS=2.0 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0003 maxWeatherErr=0.0 ruleset7420=8 onboard7421=11 external7422=11 assessments=36 maxEvalLatencyMs=0.089 act7425=1 gate7423=1 candidateGateMatches=1/1 status7424=3 someip0x4df4=3 someipSubscribeAccepted=true client=192.168.98.3:4326 gates=[inhibit@2.0s(observationStale)] statuses=[unknownFailClosed@0.0s(startupWarmup),unknownFailClosed@1.3s(observationStale),unknownFailClosed@2.0s(observationStale)]";
    attribute :>> claimBoundary = "Run sc_odd_005_preact_stream_silence (SC-ODD-005, unavailableOrStaleObservations) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun18ActiveInvalidSampleEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-018. Retained run evidence record for
     * sc_odd_005_active_invalid_sample (SC-ODD-005,
     * unavailableOrStaleObservations) from judged campaign odd-live-20261206 at
     * commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256 digests sit in
     * evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_005_active_invalid_sample";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::unavailableOrStaleObservations;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=5088e387a61106372381fdecab4eb1e1d38fd3a3940ca69a58147b0c7bda368c modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:43:57Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=6.5 durationSimS=6.5 cadenceMs=100 faultStartSimS=5.0 lastEventSimS=5.0 returnInsideBoundsSimS=none postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=11 onboard7421=66 external7422=66 assessments=66 maxEvalLatencyMs=0.028 act7425=1 gate7423=2 candidateGateMatches=2/2 status7424=3 someip0x4df4=3 someipSubscribeAccepted=true client=192.168.98.3:4342 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@5.0s(observationInvalid)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),unknownFailClosed@5.0s(observationInvalid)]";
    attribute :>> claimBoundary = "Run sc_odd_005_active_invalid_sample (SC-ODD-005, unavailableOrStaleObservations) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun19ActiveStreamSilenceEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-019. Retained run evidence record for
     * sc_odd_005_active_stream_silence (SC-ODD-005,
     * unavailableOrStaleObservations) from judged campaign odd-live-20261206 at
     * commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256 digests sit in
     * evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_005_active_stream_silence";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::unavailableOrStaleObservations;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=5840e5300c4c85f60c2e7c08c1fbf58ca6b77fa1876ef80c35868de5b28bdf20 modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:44:09Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=6.6 durationSimS=6.6 cadenceMs=100 faultStartSimS=5.0 lastEventSimS=5.3 returnInsideBoundsSimS=none postEventTailSimS=1.3 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=11 onboard7421=51 external7422=51 assessments=67 maxEvalLatencyMs=10.176 act7425=1 gate7423=2 candidateGateMatches=2/2 status7424=3 someip0x4df4=3 someipSubscribeAccepted=true client=192.168.98.3:4324 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@5.3s(observationStale)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),unknownFailClosed@5.3s(observationStale)]";
    attribute :>> claimBoundary = "Run sc_odd_005_active_stream_silence (SC-ODD-005, unavailableOrStaleObservations) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun20CleanRecoveryManualReengageEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-020. Retained run evidence record for
     * sc_odd_006_clean_recovery_and_manual_reengage (SC-ODD-006,
     * eligibilityRecoveryAfterExit) from judged campaign odd-live-20261206 at
     * commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256 digests sit in
     * evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_006_clean_recovery_and_manual_reengage";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::eligibilityRecoveryAfterExit;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=8dbd6cb6154de6c2eaacf7a09043ce0c212e72cb445f7b91e63d537b4860e6cb modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:44:21Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=11.5 durationSimS=11.5 cadenceMs=100 faultStartSimS=5.0 lastEventSimS=10.0 returnInsideBoundsSimS=6.0 postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=16 onboard7421=116 external7422=116 assessments=116 maxEvalLatencyMs=10.164 act7425=2 gate7423=3 candidateGateMatches=3/3 status7424=5 someip0x4df4=5 someipSubscribeAccepted=true client=192.168.98.3:5422 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@5.0s(outsidePrecipitation),permit@10.0s(nominalInsideEnvelope)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),outOfODD@5.0s(outsidePrecipitation),inODD@9.0s(awaitingDriverRequest),inODD@10.0s(nominalInsideEnvelope)]";
    attribute :>> claimBoundary = "Run sc_odd_006_clean_recovery_and_manual_reengage (SC-ODD-006, eligibilityRecoveryAfterExit) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddRun21InterruptedRecoveryTimerResetEvidence : RetainedODDMonitoringRunEvidence {
    doc /*
     * EVID-ODD-021. Retained run evidence record for
     * sc_odd_006_interrupted_recovery_timer_reset (SC-ODD-006,
     * eligibilityRecoveryAfterExit) from judged campaign odd-live-20261206 at
     * commit 7ecb7ac8 (tree e5735996). Raw archive SHA-256 digests sit in
     * evidence/odd-live-20261206/ (file SHA256SUMS).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> runIdentity = "live-sc_odd_006_interrupted_recovery_timer_reset";
    attribute :>> scenario = ODDMonitoringScenarioIdentity::eligibilityRecoveryAfterExit;
    attribute :>> simulatorAndMapIdentity = "CARLA 1.0-14ac3b1a5 / Carla/Maps/Town06_Opt (fixedDeltaS=0.05, codStrideTicks=2, blueprint=vehicle.lincoln.mkz)";
    attribute :>> scenarioTableIdentity = "oddMonitoringBenchRuntimeTopology.campaignSchedule (21 runs, SC-ODD-001 to SC-ODD-006, campaign odd-live-20261206)";
    attribute :>> monitorRunIdentityRecord = "odd_run_identity.json sha256=b57d998c2750b4dea75e81e87429cca58cabff2d51ed04fb3256432b7b52d79f modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4 buildGitCommit=595eb71eb3e09ba37c4decafb36b2c98a389bef1 mergedCommit=7ecb7ac87ea42de84780268bd1ffff71c26f5338 tree=e5735996ce6bef73af2841767673917750e841ae diffSha256=e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 openoddSha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f recordedBeforeFirstCodSample=true writtenWallUtc=2026-12-06T16:44:38Z in implementation/odd-monitoring-bench/evidence/odd-live-20261206/session_summary.json";
    attribute :>> independentEngineerIdentity = "clean-checkout-reproducer (2026-12-06); checkout of 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae) + export bundle 93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7 reproduced highway_corridor.openodd.json sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f and 11/11 projected runtime configs with 0 mismatches";
    attribute :>> simulationClockSpan = "simStartS=0.0 simEndS=13.5 durationSimS=13.5 cadenceMs=100 faultStartSimS=5.0 lastEventSimS=12.0 returnInsideBoundsSimS=8.1 postEventTailSimS=1.5 judged=true";
    attribute :>> retainedObservations = "collisions=0 maxAbsLaneOffsetM=0.0004 maxWeatherErr=0.0 ruleset7420=18 onboard7421=136 external7422=136 assessments=136 maxEvalLatencyMs=0.029 act7425=3 gate7423=4 candidateGateMatches=4/4 status7424=7 someip0x4df4=7 someipSubscribeAccepted=true client=192.168.98.3:4384 gates=[permit@3.5s(nominalInsideEnvelope),controlledDisengage@5.0s(outsideVisibility),inhibit@10.0s(observationInvalid),permit@12.0s(nominalInsideEnvelope)] statuses=[unknownFailClosed@0.0s(startupWarmup),inODD@3.0s(nominalInsideEnvelope),outOfODD@5.0s(outsideVisibility),unknownFailClosed@8.0s(observationInvalid),unknownFailClosed@10.0s(observationInvalid),inODD@11.1s(awaitingDriverRequest),inODD@12.0s(nominalInsideEnvelope)]";
    attribute :>> claimBoundary = "Run sc_odd_006_interrupted_recovery_timer_reset (SC-ODD-006, eligibilityRecoveryAfterExit) of campaign odd-live-20261206 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tested feature commit 595eb71eb3e09ba37c4decafb36b2c98a389bef1, tree e5735996ce6bef73af2841767673917750e841ae). Supports bounded closed-loop verification of ODD-CONFIG-001 on simulated Town06_Opt only. External weather, zone, and roadway inputs use mw::com 7422 telemetry, mw::com 7423 ran standalone odd_candidate_gate_consumer (GAP-ODD-001), sdv_core_cf accepted 0x4df4 under Enforcing while IVI APK stayed uninstalled on sdv_ivi_cf (GAP-ODD-002). Excludes operational validation, onboard weather sensing, hardware sensors, on-road, safety, SOTIF, compliance, certification, and member-product admission.";
  }

  item oddMonitorRealizationAndStaticInspectionEvidence : RetainedODDMonitoringRealizationInspection {
    doc /*
     * EVID-ODD-022. Retained static realization inspection and clean-checkout
     * OpenODD reproduction record for INC-ODD-001 (ODD-CONFIG-001) at commit
     * 7ecb7ac8 (tree e5735996). Raw static_inspection.json records
     * modelRevision=7d619309 with zero ODD SysML diff to merged commit
     * 7ecb7ac8. Details sit in evidence/odd-live-20261206/ (file
     * inspection_and_reproduction.json).
     */
    attribute :>> configurationIdentity = "ODD-CONFIG-001";
    attribute :>> receiptSha256 = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
    attribute :>> modelRevision = "7ecb7ac87ea42de84780268bd1ffff71c26f5338";
    attribute :>> inspectedRealization = "ODDMonitoringPhysicalSystem, ODDComplianceMonitorSoftwareRealization, ODDRulesetAndIdentityService, ODDComplianceMonitorSCOREApplication, ODDObservationIngressModule, ODDComplianceEngineModule, ODDEngagementGateModule, ODDStatusPublisherModule, ODDEngagementGateConsumer; 10 C++20 files scanned; zeroHardcodedThresholdOverrides=true (0 hits); zeroParallelOddCopies=true (0 hits); zeroAebsStaticInterfaces=true (0 hits); scorePathRealized=true (0 missing); cleanCheckoutOpenOddReproduction=0_mismatches (sha256=acc96cee77574cf3df12712d1741b7bdf69932e6746abb299ba1c5b5c14c196f, 11/11 runtime configs, exportBundleSha256=93fd053cd40fbfa928bcdaf7f7ccb7ecd382c34e434d7a48debaeacf2c112fd7, modelGitCommit=7d619309124f8b4da2de9f2aa1684ad7ffc3bec4)";
    attribute :>> inspectorIdentity = "de4sdv-static-realization-inspector (campaign odd-live-20261206, 2026-12-06)";
    attribute :>> claimBoundary = "Static realization inspection and clean-checkout ADR 0011 OpenODD reproduction for ODD-CONFIG-001 at commit 7ecb7ac87ea42de84780268bd1ffff71c26f5338 (tree e5735996ce6bef73af2841767673917750e841ae). Verifies zero hard-coded overrides, zero parallel ODD copies, S-CORE path wiring, and zero static AEBS interfaces. Makes no safety, freedom-from-interference, SOTIF, compliance, or product-line admission claim.";
  }

  /* ─── Assurance claims, arguments and counter-claims (bounded verification) ─── */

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
     * (REQ-ODD-011). Supported for ODD-CONFIG-001 by VC-ODD-003, VC-ODD-004,
     * VC-ODD-005, and VC-ODD-011 (EVID-ODD-001 to EVID-ODD-014, EVID-ODD-020,
     * and EVID-ODD-021) in campaign odd-live-20261206.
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
     * Supported for ODD-CONFIG-001 by VC-ODD-002 (1,372/1,372 samples,
     * worst latency 10.179 ms, EVID-ODD-001 to EVID-ODD-021).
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
     * continuous fresh valid in-ODD samples (REQ-ODD-010). Supported for
     * ODD-CONFIG-001 by VC-ODD-006, VC-ODD-007, and VC-ODD-010 (EVID-ODD-001
     * to EVID-ODD-021) in campaign odd-live-20261206.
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
     * state and cause separately from collision warnings. Supported for
     * ODD-CONFIG-001 by VC-ODD-008 (60/60 status frames on 7424 / 0x4df4,
     * EVID-ODD-001 to EVID-ODD-021) in campaign odd-live-20261206.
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
     * and zero parallel copies (REQ-ODD-001). Supported for ODD-CONFIG-001
     * by VC-ODD-001 (EVID-ODD-022 and EVID-ODD-001 to EVID-ODD-021).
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
     * or overrides to independent emergency braking (REQ-ODD-012). Supported
     * for ODD-CONFIG-001 by VC-ODD-009 and VC-ODD-012 (EVID-ODD-022 and
     * EVID-ODD-001 to EVID-ODD-021) in campaign odd-live-20261206.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
    comment /*
       * Requires retained realization inspection and judged run bus traces
       * across SC-ODD-001 to SC-ODD-006 bound to ODD-CONFIG-001. mw::com 7423
       * ran standalone odd_candidate_gate_consumer with VisionPilot internal
       * wiring deferred (GAP-ODD-001). Live 0x4df4 proof stops at Enforcing
       * sdv_core_cf subscription intake with the IVI APK uninstalled on
       * sdv_ivi_cf (GAP-ODD-002). Makes no freedom-from-interference or
       * safety claim.
       */
  }

  item oddVerdictAndProjectionAssuranceClaim : ODDMonitoringClaim {
    doc /*
     * Answers oddVerdictAndProjectionAssuranceConcern for ODD-CONFIG-001 on
     * Town06_Opt. Every requirement REQ-ODD-001 to REQ-ODD-013 meets its
     * pre-agreed verification criteria across the judged run set with explicit
     * pass verdicts. Each run binds odd_run_identity.json before its first COD
     * sample with independently reproducible highway_corridor.openodd.json
     * SHA-256 digests (REQ-ODD-013). Supported for ODD-CONFIG-001 by
     * VC-ODD-001 to VC-ODD-013 (13/13 Pass (bounded), EVID-ODD-001 to
     * EVID-ODD-022) in campaign odd-live-20261206.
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
     * all six highway scenarios.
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
     * BL-DRIVING-002-P11 records provide no verification evidence for any
     * REQ-ODD requirement and stay unchanged. The ODD monitor requires its
     * own judged run set. The driving baseline supplies integration context
     * (asmODDBuildsOnDrivingBaseline).
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoFullTaxonomyCoverage : ODDMonitoringCounterClaim {
    doc /*
     * Exhaustive ISO 34503 or ASAM OpenODD 1.0.0 attribute modeling is not
     * verified. The cases cover only the seven declared highway OD attributes
     * and perception health.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoOODOMSOrVisionLanguageMonitoring : ODDMonitoringCounterClaim {
    doc /*
     * Classification does not cover machine-learning out-of-distribution
     * (OOD) monitoring, out-of-model-scope (OMS) monitoring, or onboard
     * vision-language ODD perception.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoDriverAttentionMonitoring : ODDMonitoringCounterClaim {
    doc /*
     * Driver attention monitoring, hands-on-wheel supervision, takeover
     * readiness scoring, and driver override ergonomics are not verified.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoLateralMRMControl : ODDMonitoringCounterClaim {
    doc /*
     * Full Minimal Risk Maneuver (MRM) lateral lane-change planning to a
     * highway shoulder beyond controlled disengagement triggering is not
     * verified.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoProtectedAEBSModification : ODDMonitoringCounterClaim {
    doc /*
     * Passing ODD monitor verification cases neither alter nor re-verify the
     * protected Autoware AEBS application, its independent command path, or
     * its verification criteria.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoMultiMemberODDVariability : ODDMonitoringCounterClaim {
    doc /*
     * Multi-member ODD product-line comparison is not verified. For example,
     * the cases do not compare camera-only versus LiDAR-plus-camera envelopes.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoOnRoadOrSensorCalibration : ODDMonitoringCounterClaim {
    doc /*
     * No on-road vehicle operation, physical meteorological or perception
     * sensor calibration, or hardware-in-the-loop timing claim follows from
     * any case.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  item oddCounterClaimNoSafetySOTIFOrCompliance : ODDMonitoringCounterClaim {
    doc /*
     * No safety case, ASIL allocation, SOTIF release argument,
     * freedom-from-interference proof, compliance, homologation, type
     * approval, or certification claim follows from any case.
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
     * Bounded residual scope: campaign odd-live-20261206 yields Pass (bounded)
     * on all thirteen cases. The evidence covers twenty-one judged runs
     * (EVID-ODD-001 to EVID-ODD-021) and one inspection (EVID-ODD-022).
     * GAP-ODD-003 defers the residual bench limits.
     * External CARLA telemetry drives mw::com 7422
     * (gapODDObservabilityOracleVsOnboard). Standalone
     * odd_candidate_gate_consumer leaves VisionPilot internal wiring deferred
     * (GAP-ODD-001). Compiled IVI APK stayed uninstalled on sdv_ivi_cf
     * (GAP-ODD-002), and sdv_someip_broker_agent logs no per-frame INFO lines.
     */
    ref part :>> claimSubject : ODDMonitoringVerificationBench;
  }

  dependency oddHighwayAvailabilityClaimAnswersConcern
    from oddHighwayAvailabilityClaim to oddHighwayAvailabilityConcern;
  dependency oddOperationalStateClassificationClaimAnswersConcern
    from oddOperationalStateClassificationClaim to oddOperationalStateConcern;
  dependency oddFailClosedMonitorStateClaimAnswersConcern
    from oddFailClosedMonitorStateClaim to oddFailClosedMonitorStateConcern;
  dependency oddBoundaryNotificationExchangeClaimAnswersConcern
    from oddBoundaryNotificationExchangeClaim to oddBoundaryObservationExchangeConcern;
  dependency oddMonitorRealizationStructureClaimAnswersConcern
    from oddMonitorRealizationStructureClaim to oddMonitorRealizationStructureConcern;
  dependency oddScoreMonitorAndAEBSIsolationClaimAnswersConcern
    from oddScoreMonitorAndAEBSIsolationClaim to oddScoreMonitorAndNotificationPathConcern;
  dependency oddVerdictAndProjectionAssuranceClaimAnswersConcern
    from oddVerdictAndProjectionAssuranceClaim to oddVerdictAndProjectionAssuranceConcern;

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
    from oddCounterClaimProseOrSunnyDayIsNoVerdict to oddVerdictAndProjectionAssuranceClaim;
  dependency oddCounterClaimSimulatedTown06WorldOnlyBoundTo
    from oddCounterClaimSimulatedTown06WorldOnly to asmODDSimulatedWorldStandsIn;
  dependency oddCounterClaimExternalWorldOracleNotOnboardSensingBoundTo
    from oddCounterClaimExternalWorldOracleNotOnboardSensing to gapODDObservabilityOracleVsOnboard;
  dependency oddCounterClaimDrivingBaselineIsNoODDEvidenceBoundTo
    from oddCounterClaimDrivingBaselineIsNoODDEvidence to asmODDBuildsOnDrivingBaseline;
  dependency oddCounterClaimNoFullTaxonomyCoverageBoundTo
    from oddCounterClaimNoFullTaxonomyCoverage to asmODDDeclaredBoundsSufficient;
  dependency oddCounterClaimNoOODOMSOrVisionLanguageMonitoringBoundTo
    from oddCounterClaimNoOODOMSOrVisionLanguageMonitoring to oddOperationalStateClassificationClaim;
  dependency oddCounterClaimNoDriverAttentionMonitoringBoundTo
    from oddCounterClaimNoDriverAttentionMonitoring to oddHighwayAvailabilityClaim;
  dependency oddCounterClaimNoLateralMRMControlBoundTo
    from oddCounterClaimNoLateralMRMControl to oddHighwayAvailabilityClaim;
  dependency oddCounterClaimNoProtectedAEBSModificationBoundTo
    from oddCounterClaimNoProtectedAEBSModification to oddScoreMonitorAndAEBSIsolationClaim;
  dependency oddCounterClaimNoMultiMemberODDVariabilityBoundTo
    from oddCounterClaimNoMultiMemberODDVariability to gapODDProductLineAdmissionOpen;
  dependency oddCounterClaimNoOnRoadOrSensorCalibrationBoundTo
    from oddCounterClaimNoOnRoadOrSensorCalibration to asmODDSimulatedWorldStandsIn;
  dependency oddCounterClaimNoSafetySOTIFOrComplianceBoundTo
    from oddCounterClaimNoSafetySOTIFOrCompliance to oddVerdictAndProjectionAssuranceClaim;
  dependency oddCounterClaimNoMemberProductOrScopeAdmissionBoundTo
    from oddCounterClaimNoMemberProductOrScopeAdmission to gapODDProductLineAdmissionOpen;
  dependency oddCounterClaimEnvironmentOpenNoVerdictBoundTo
    from oddCounterClaimEnvironmentOpenNoVerdict to gapODDVerificationEnvironmentOpen;

  /* ─── Argumentation assurance view ─── */

  view oddMonitoringAssuranceView {
    viewpoint oddMonitoringAssuranceViewpoint : ArgumentationAssuranceViewpoint {
      frame oddVerdictAndProjectionAssuranceConcern;
    }
    doc /*
     * Seven claims address seven stakeholder concerns for ODD-CONFIG-001.
     * Their arguments cite VC-ODD-001 to VC-ODD-013. Fourteen counter-claims
     * show the limits of the claims, assumptions and gaps. The view shows
     * both evidence schemas, the bench and GAP-ODD-003. The retained records
     * (EVID-ODD-001 to EVID-ODD-022) apply only to campaign odd-live-20261206.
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
    expose oddRun01NominalClearDayEvidence;
    expose oddRun02LightRainBoundaryWarningEvidence;
    expose oddRun03RoadwayClassInhibitEvidence;
    expose oddRun04LaneMarkingsInhibitEvidence;
    expose oddRun05AuthorizedZoneInhibitEvidence;
    expose oddRun06PrecipitationInhibitEvidence;
    expose oddRun07VisibilityInhibitEvidence;
    expose oddRun08IlluminationInhibitEvidence;
    expose oddRun09EgoSpeedInhibitEvidence;
    expose oddRun10HeavyRainExitEvidence;
    expose oddRun11DenseFogExitEvidence;
    expose oddRun12NightExitEvidence;
    expose oddRun13OverspeedExitEvidence;
    expose oddRun14ZoneBoundaryExitEvidence;
    expose oddRun15PreactStartupWarmupEvidence;
    expose oddRun16PreactInvalidSampleEvidence;
    expose oddRun17PreactStreamSilenceEvidence;
    expose oddRun18ActiveInvalidSampleEvidence;
    expose oddRun19ActiveStreamSilenceEvidence;
    expose oddRun20CleanRecoveryManualReengageEvidence;
    expose oddRun21InterruptedRecoveryTimerResetEvidence;
    expose oddMonitorRealizationAndStaticInspectionEvidence;
    expose ODDMonitoringVerificationBench;
    expose gapODDVerificationEnvironmentOpen;
    expose asmODDSimulatedWorldStandsIn;
    expose gapODDObservabilityOracleVsOnboard;
    expose asmODDBuildsOnDrivingBaseline;
    expose asmODDDeclaredBoundsSufficient;
    expose gapODDProductLineAdmissionOpen;
    expose oddHighwayAvailabilityConcern;
    expose oddOperationalStateConcern;
    expose oddFailClosedMonitorStateConcern;
    expose oddBoundaryObservationExchangeConcern;
    expose oddMonitorRealizationStructureConcern;
    expose oddScoreMonitorAndNotificationPathConcern;
    expose oddVerdictAndProjectionAssuranceConcern;
    expose oddHighwayAvailabilityClaimAnswersConcern;
    expose oddOperationalStateClassificationClaimAnswersConcern;
    expose oddFailClosedMonitorStateClaimAnswersConcern;
    expose oddBoundaryNotificationExchangeClaimAnswersConcern;
    expose oddMonitorRealizationStructureClaimAnswersConcern;
    expose oddScoreMonitorAndAEBSIsolationClaimAnswersConcern;
    expose oddVerdictAndProjectionAssuranceClaimAnswersConcern;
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

  /* ─── Verification-case definition table view ─── */

  concern oddMonitoringVerificationCasesConcern : VerificationCaseDefinitionConcern {
    doc /*
     * Verification engineers, systems engineers, and open-source reviewers
     * need all thirteen ODD monitor verification cases (VC-ODD-001 to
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
     * Review table of all thirteen ODD monitor verification cases (VC-ODD-001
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

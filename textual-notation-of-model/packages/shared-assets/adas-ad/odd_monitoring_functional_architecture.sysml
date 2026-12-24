/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/odd/. Baseline record:
 * configuration-management/baselines/bl-odd-001-p11.md.
 * The package body is unchanged. No new run or verdict.
 *
 * DE4SDV Operational Design Domain (ODD) monitoring functional architecture.
 *
 * INC-ODD-001, phase 6: the functions of the runtime ODD monitor and the
 * requirements of phase 5 each carries. Seven functions load the projected ODD
 * ruleset, record monitor run identity, supervise Current Operational Domain
 * (COD) observations, and evaluate compliance with recovery hysteresis. They
 * also compute exit-condition triggers, gate highway engagement, and publish
 * monitor status separately from collision warnings. Eleven requirements
 * allocate across eighteen untyped allocations to those seven functions. Two
 * design constraints stay unallocated here: REQ-ODD-009 places monitor outputs
 * over Eclipse S-CORE toward the driver-assistance candidate and AAOS SDV
 * guest. REQ-ODD-012 forbids commands, gates, or state overrides to the
 * independent emergency braking path. Phase 7 allocates the seven functions to
 * technology-independent logical elements. Phase 8 carries REQ-ODD-009 and
 * REQ-ODD-012 by dependency from the realizing elements. An allocation assigns
 * responsibility only (allocatedTo); it asserts no satisfaction. No logical
 * element, software process, transport protocol, or platform technology is
 * chosen here. No hardware sensor, on-road, safety, SOTIF, compliance, or
 * product-line admission claim is made.
 *
 * Startup loads the projected ruleset first and records monitor run identity
 * before supervising the first COD sample, with zero backward dataflow from
 * downstream functions. Onboard vehicle observations and external world
 * observations enter through separate inputs so onboard sensing stays distinct
 * from external world feeds (gapODDObservabilityOracleVsOnboard).
 * ODDTriggerControlledDisengagement computes the exit-condition trigger order
 * from compliance evaluation and hands it to ODDGateHighwayEngagement.
 * ODDGateHighwayEngagement tracks active highway assistance from its gate
 * history and driver requests, emits controlled disengagement only when
 * assistance is active, and holds the post-disengagement latch until a fresh
 * driver request arrives after recovery. ODDPublishMonitorStatus feeds no
 * upstream control function. Zero ports and zero flows connect to
 * protectedAEBSPath.
 *
 * The runtime ODD monitor in operation is a process, not a second
 * architecture. Subject-vehicle sensing supplies onboard observations, and the
 * external environmental source supplies world conditions. The driver requests
 * highway assistance and receives driver ODD notifications. The runtime ODD
 * monitor performs its one functional flow usage as a single action. The
 * Eclipse S-CORE path carries gates to the driver-assistance candidate and
 * status requests to ODD status presentation. Those external actions lie
 * outside the monitor scope. ODDMonitoringSystemProcess runs the monitor
 * between those seven phase 2 context parts, bound by reference.
 * ODDMonitorComplianceStates defines the four fail-closed monitor states and
 * twelve transitions. ODDComplianceMonitorFunctionalBoundary defines the five
 * conceptual boundary ports. No vehicle signal specification is imported or
 * used anywhere in this package. Interface quantities use ISQ values or
 * DE4SDV_OperationalDomain enumerations, and signal typing starts in phase 8.
 */

package DE4SDV_ODDMonitoringFunctionalArchitecture {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_OperationalDomain::IlluminationClass;
  private import DE4SDV_OperationalDomain::LaneMarkingState;
  private import DE4SDV_OperationalDomain::ODDComplianceState;
  private import DE4SDV_OperationalDomain::OperationalDomainSample;
  private import DE4SDV_OperationalDomain::OperationalZoneStatus;
  private import DE4SDV_OperationalDomain::PerceptionInputHealth;
  private import DE4SDV_OperationalDomain::PrecipitationClass;
  private import DE4SDV_OperationalDomain::RoadwayClass;
  private import DE4SDV_ODDMonitoringFraming::ODDComplianceMonitorSystem;
  private import DE4SDV_ODDMonitoringFraming::asmODDDeclaredBoundsSufficientForIncrement;
  private import DE4SDV_ODDMonitoringFraming::gapODDObservabilityOracleVsOnboard;
  private import DE4SDV_ODDMonitoringFraming::oddBoundaryObservationExchangeConcern;
  private import DE4SDV_ODDMonitoringFraming::oddFailClosedMonitorStateConcern;
  private import DE4SDV_ODDMonitoringOperationalContext::AssistanceActivationRequest;
  private import DE4SDV_ODDMonitoringOperationalContext::DriverODDNotification;
  private import DE4SDV_ODDMonitoringOperationalContext::EngagementGateCommand;
  private import DE4SDV_ODDMonitoringOperationalContext::EnvironmentalConditionSource;
  private import DE4SDV_ODDMonitoringOperationalContext::ExternalWorldObservation;
  private import DE4SDV_ODDMonitoringOperationalContext::ODDStatusNotificationRequest;
  private import DE4SDV_ODDMonitoringOperationalContext::ODDStatusPresentation;
  private import DE4SDV_ODDMonitoringOperationalContext::OnboardOperatingObservation;
  private import DE4SDV_ODDMonitoringOperationalContext::oddMonitoringOperationalContext;
  private import DE4SDV_DriverAssistanceFraming::DriverAssistanceSystem;
  private import DE4SDV_DriverAssistanceOperationalContext::SCORECommandAndWarningPath;
  private import DE4SDV_OperationalContext::Driver;
  private import DE4SDV_OperationalContext::SubjectVehicle;
  private import DE4SDV_ODDMonitoringNeedsRequirements::*;
  private import ScalarValues::Boolean;
  private import SAF_Viewpoints::*;
  private import StandardViewDefinitions::*;
  private import SysideViews::**;
  private import Views::*;

  /* Conceptual enumerations for monitor outputs */

  enum def ODDEngagementGateKind {
    doc /*
     * Conceptual engagement gate and bounded exit command kind emitted by the
     * runtime ODD monitor toward the driver-assistance candidate.
     */
    permit;
    inhibit;
    controlledDisengage;
  }

  enum def ODDStatusCause {
    doc /*
     * Conceptual reason code carried by monitor status publications to explain
     * availability, pre-activation inhibition, or runtime exit distinctly from
     * collision warnings.
     */
    nominalInsideEnvelope;
    approachingZoneBoundary;
    outsideRoadwayClass;
    outsideLaneMarkings;
    outsideAuthorizedZone;
    outsidePrecipitation;
    outsideVisibility;
    outsideIllumination;
    outsideEgoSpeed;
    observationInvalid;
    observationStale;
    startupWarmup;
    awaitingDriverRequest;
  }

  /* The items the functions exchange inside the runtime ODD monitor */

  item def ODDProjectedRulesetBounds {
    doc /*
     * All highway operational bounds loaded exclusively from the deterministic
     * SysML-projected ODD ruleset at startup. Covers all seven OD attributes,
     * perception health, freshness ceiling, and recovery hysteresis interval
     * with zero hard-coded overrides.
     */
    attribute allowedRoadwayClasses : RoadwayClass[1..*];
    attribute allowedLaneMarkingStates : LaneMarkingState[1..*];
    attribute allowedZoneStatuses : OperationalZoneStatus[1..*];
    attribute allowedPrecipitations : PrecipitationClass[1..*];
    attribute allowedIlluminations : IlluminationClass[1..*];
    attribute requiredPerceptionHealth : PerceptionInputHealth;
    attribute minVisibilityRange : ISQ::LengthValue;
    attribute maxEgoSpeed : ISQ::SpeedValue;
    attribute freshnessCeiling : ISQ::DurationValue;
    attribute recoveryWindowMinimum : ISQ::DurationValue;
    attribute recoveryWindowMaximum : ISQ::DurationValue;
  }

  item def ODDElementIdentityReport {
    doc /*
     * Startup identity report emitted by oddLoadProjectedODDRuleset to
     * oddRecordMonitorRunIdentity before the first COD sample. Carries
     * projected ASAM OpenODD and ruleset SHA-256 digests and ruleset metadata.
     */
  }

  item def ODDMonitorRunIdentityRecord {
    doc /*
     * The monitor run identity record of one run, by the phase 5 term monitor
     * run identity. Recorded before evaluating the first COD sample of the
     * run.
     */
  }

  item def ODDSupervisedCODSample {
    doc /*
     * Timestamped Current Operational Domain (COD) sample assembled from
     * separate onboard and external inputs together with validity, freshness
     * age, and stream-silence flags.
     */
    item codSample : OperationalDomainSample;
    attribute freshValid : Boolean;
    attribute observationAge : ISQ::DurationValue;
    attribute invalidSample : Boolean;
    attribute streamSilent : Boolean;
  }

  item def ODDComplianceAssessment {
    doc /*
     * Fail-closed evaluation result for one simulation tick: current monitor
     * state, active inhibition or exit cause, evaluation simulation time, and
     * startup recovery completion flag.
     */
    attribute complianceState : ODDComplianceState;
    attribute cause : ODDStatusCause;
    attribute evaluationTime : ISQ::DurationValue;
    attribute startupRecoveryComplete : Boolean;
  }

  item def ODDDisengagementOrder {
    doc /*
     * Bounded exit-condition trigger candidate from
     * oddTriggerControlledDisengagement when compliance evaluation enters
     * outOfODD or unknownFailClosed. oddGateHighwayEngagement emits
     * controlledDisengage only while assistance is active.
     */
    attribute exitConditionTriggered : Boolean;
    attribute cause : ODDStatusCause;
    attribute triggerTime : ISQ::DurationValue;
  }

  item def ODDGateDecisionEvent {
    doc /*
     * Engagement gate or disengagement outcome emitted by
     * oddGateHighwayEngagement to oddPublishMonitorStatus so every inhibition
     * or exit event triggers a status publication within 200 ms.
     */
    attribute gateKind : ODDEngagementGateKind;
    attribute cause : ODDStatusCause;
    attribute eventTime : ISQ::DurationValue;
  }

  /* The functions of the context elements of phase 2 */

  action def ODDMonitoringContextFunction {
    doc /*
     * A behavior of a phase 2 context element while the runtime ODD monitor
     * operates. It lies outside the monitor scope: the monitor does not
     * provide it and no phase 5 requirement allocates to it.
     */
  }

  action def ODDSenseVehicleAndPerception :> ODDMonitoringContextFunction {
    doc /*
     * Subject vehicle: senses ego speed, lane-marking state, and perception
     * input health with freshness metadata at the onboard observation
     * boundary.
     */
    out onboardObservation : OnboardOperatingObservation;
  }

  action def ODDObserveExternalConditions :> ODDMonitoringContextFunction {
    doc /*
     * External environmental condition source: supplies roadway class,
     * authorized zone status, precipitation, visibility range, and ambient
     * illumination at the external world boundary.
     */
    out worldObservation : ExternalWorldObservation;
  }

  action def ODDRequestHighwayAssistance :> ODDMonitoringContextFunction {
    doc /*
     * Driver: requests engagement of highway driving assistance on the
     * corridor.
     */
    out activationRequest : AssistanceActivationRequest;
  }

  action def ODDCarryExchangesOverSCORE :> ODDMonitoringContextFunction {
    doc /*
     * Eclipse S-CORE path: carries engagement gates and disengagement triggers
     * to the driver-assistance candidate and status requests to ODD status
     * presentation.
     */
    in gateCommand : EngagementGateCommand;
    in statusRequest : ODDStatusNotificationRequest;
    out carriedGateCommand : EngagementGateCommand;
    out carriedStatusRequest : ODDStatusNotificationRequest;
  }

  action def ODDGateDriverAssistance :> ODDMonitoringContextFunction {
    doc /*
     * Driver-assistance application: engages only when an engagement permit
     * gate arrives and executes controlled disengagement when commanded. Sends
     * nothing back to the monitor.
     */
    in gateCommand : EngagementGateCommand;
  }

  action def ODDPresentODDStatus :> ODDMonitoringContextFunction {
    doc /*
     * ODD status presentation inside AAOS SDV: presents ODD availability,
     * inhibition reason, and exit cause to the driver, distinct from the AEBS
     * collision warning.
     */
    in statusRequest : ODDStatusNotificationRequest;
    out driverNotification : DriverODDNotification;
  }

  action def ODDReceiveODDNotification :> ODDMonitoringContextFunction {
    doc /*
     * Driver: receives ODD status, inhibition reason, and exit cause. Sends no
     * driver-monitoring feedback back to the monitor.
     */
    in driverNotification : DriverODDNotification;
  }

  /* Functions */

  action def ODDLoadProjectedODDRuleset {
    doc /*
     * Loads all highway operational bounds exclusively from the deterministic
     * SysML-projected ODD ruleset at startup with zero hard-coded overrides.
     * Supplies active bounds to observation supervision and compliance
     * evaluation. Sends projected artifact SHA-256 digests to
     * oddRecordMonitorRunIdentity before the first COD sample. Concrete schema
     * layout and software loader belong to phase 8.
     */
    out rulesetBounds : ODDProjectedRulesetBounds;
    out rulesetIdentityReport : ODDElementIdentityReport;
  }

  action def ODDRecordMonitorRunIdentity {
    doc /*
     * Records the monitor run identity of each run before supervising or
     * evaluating the first COD sample. Takes the projected artifact digest
     * report from oddLoadProjectedODDRuleset and combines it with build
     * commit, source diff, and verbatim runtime settings.
     */
    in rulesetIdentityReport : ODDElementIdentityReport;
    out runIdentityRecord : ODDMonitorRunIdentityRecord;
  }

  action def ODDSuperviseCODObservations {
    doc /*
     * Receives onboard vehicle observations and external world observations on
     * separate inputs so onboard sensing stays distinct from external world
     * feeds. Assembles one timestamped COD sample and checks sample validity,
     * required perception health, and known OD attribute values. Checks 0 ms
     * to 200 ms simulation-time freshness from the loaded ruleset. Flags any
     * explicit invalid sample and any stream silence past 200 ms of simulation
     * time.
     */
    in onboardObservation : OnboardOperatingObservation;
    in worldObservation : ExternalWorldObservation;
    in rulesetBounds : ODDProjectedRulesetBounds;
    out supervisedSample : ODDSupervisedCODSample;
  }

  action def ODDEvaluateCODCompliance {
    doc /*
     * Evaluates each supervised COD sample against all loaded restrictive
     * highway ODD bounds into one fail-closed monitor state within 100 ms of
     * simulation time. Starts each run in unknownFailClosed through startup
     * warm-up. Enters outOfODD when a fresh valid sample violates any bound
     * and enters unknownFailClosed on any invalid sample or stream silence
     * past 200 ms. Restores inODD or boundaryWarning only after continuous
     * fresh valid in-ODD observations hold for 3.0 s to 3.5 s of simulation
     * time, resetting on any interruption.
     */
    in supervisedSample : ODDSupervisedCODSample;
    in rulesetBounds : ODDProjectedRulesetBounds;
    out complianceAssessment : ODDComplianceAssessment;
  }

  action def ODDTriggerControlledDisengagement {
    doc /*
     * Computes the bounded exit-condition trigger candidate whenever
     * compliance evaluation enters outOfODD or unknownFailClosed. Meets the
     * 300 ms simulation-time exit deadline on ODD departure and 200 ms after
     * an explicit invalid COD sample. During stream silence, asserts the exit
     * condition later than 200 ms and at most 400 ms after the last fresh
     * valid sample. Asserts zero triggers while the monitor state stays inODD
     * or boundaryWarning, and hands each order to oddGateHighwayEngagement.
     */
    in complianceAssessment : ODDComplianceAssessment;
    out disengagementOrder : ODDDisengagementOrder;
  }

  action def ODDGateHighwayEngagement {
    doc /*
     * Tracks active highway assistance from its issued gate history and driver
     * activation requests, driving the single gate output toward the
     * candidate. Emits a controlled disengagement trigger and latches
     * inhibition only when highway assistance is active and
     * oddTriggerControlledDisengagement asserts an exit condition. Maintains
     * inhibition until a new driver activation request arrives strictly after
     * inODD or boundaryWarning eligibility returns. Outputs an engagement
     * permit gate within 200 ms of simulation time upon request when inODD or
     * boundaryWarning after startup recovery. Outputs an engagement inhibition
     * gate within 200 ms when outOfODD, unknownFailClosed, or latched during
     * pre-activation. Emits each gate decision event to
     * oddPublishMonitorStatus.
     */
    in complianceAssessment : ODDComplianceAssessment;
    in disengagementOrder : ODDDisengagementOrder;
    in activationRequest : AssistanceActivationRequest;
    out gateCommand : EngagementGateCommand;
    out gateEvent : ODDGateDecisionEvent;
  }

  action def ODDPublishMonitorStatus {
    doc /*
     * Emits a separate monitor status publication within 200 ms of simulation
     * time upon every monitor state transition or engagement inhibition event.
     * Identifies the current monitor state, simulation timestamp, and active
     * inhibition or exit cause. Keeps the status channel distinct from
     * collision warnings and feeds no upstream evaluation or gating function.
     */
    in complianceAssessment : ODDComplianceAssessment;
    in gateEvent : ODDGateDecisionEvent;
    out statusRequest : ODDStatusNotificationRequest;
  }

  /* The functional breakdown of the runtime ODD monitor */

  action def ODDMonitoringFunctionalFlow {
    doc /*
     * The runtime ODD monitor broken into seven functions and their internal
     * items. Startup loads the projected ODD ruleset and records monitor run
     * identity strictly before supervising the first COD sample. Onboard and
     * external observations enter oddSuperviseCODObservations separately, feed
     * oddEvaluateCODCompliance, and drive exit triggering, engagement gating,
     * and separate status publication in one acyclic graph. Neither
     * run-identity recording nor status publication feeds back into upstream
     * control functions, and zero flow touches protectedAEBSPath.
     */
    in item onboardObservation : OnboardOperatingObservation;
    in item worldObservation : ExternalWorldObservation;
    in item activationRequest : AssistanceActivationRequest;
    out item gateCommand : EngagementGateCommand;
    out item statusRequest : ODDStatusNotificationRequest;

    action oddLoadProjectedODDRuleset : ODDLoadProjectedODDRuleset {
      out rulesetBounds;
      out rulesetIdentityReport;
    }

    action oddRecordMonitorRunIdentity : ODDRecordMonitorRunIdentity {
      in rulesetIdentityReport;
      out runIdentityRecord;
    }
    first oddLoadProjectedODDRuleset then oddRecordMonitorRunIdentity;
    flow from oddLoadProjectedODDRuleset.rulesetIdentityReport to oddRecordMonitorRunIdentity.rulesetIdentityReport;

    action oddSuperviseCODObservations : ODDSuperviseCODObservations {
      in onboardObservation = ODDMonitoringFunctionalFlow::onboardObservation;
      in worldObservation = ODDMonitoringFunctionalFlow::worldObservation;
      in rulesetBounds;
      out supervisedSample;
    }
    first oddRecordMonitorRunIdentity then oddSuperviseCODObservations;
    flow from oddLoadProjectedODDRuleset.rulesetBounds to oddSuperviseCODObservations.rulesetBounds;

    action oddEvaluateCODCompliance : ODDEvaluateCODCompliance {
      in supervisedSample;
      in rulesetBounds;
      out complianceAssessment;
    }
    flow from oddSuperviseCODObservations.supervisedSample to oddEvaluateCODCompliance.supervisedSample;
    flow from oddLoadProjectedODDRuleset.rulesetBounds to oddEvaluateCODCompliance.rulesetBounds;

    action oddTriggerControlledDisengagement : ODDTriggerControlledDisengagement {
      in complianceAssessment;
      out disengagementOrder;
    }
    flow from oddEvaluateCODCompliance.complianceAssessment to oddTriggerControlledDisengagement.complianceAssessment;

    action oddGateHighwayEngagement : ODDGateHighwayEngagement {
      in complianceAssessment;
      in disengagementOrder;
      in activationRequest = ODDMonitoringFunctionalFlow::activationRequest;
      out gateCommand = ODDMonitoringFunctionalFlow::gateCommand;
      out gateEvent;
    }
    flow from oddEvaluateCODCompliance.complianceAssessment to oddGateHighwayEngagement.complianceAssessment;
    flow from oddTriggerControlledDisengagement.disengagementOrder to oddGateHighwayEngagement.disengagementOrder;

    action oddPublishMonitorStatus : ODDPublishMonitorStatus {
      in complianceAssessment;
      in gateEvent;
      out statusRequest = ODDMonitoringFunctionalFlow::statusRequest;
    }
    flow from oddEvaluateCODCompliance.complianceAssessment to oddPublishMonitorStatus.complianceAssessment;
    flow from oddGateHighwayEngagement.gateEvent to oddPublishMonitorStatus.gateEvent;
  }

  action oddMonitoringFunctionalFlow : ODDMonitoringFunctionalFlow;

  /* The system process: the runtime ODD monitor between the context elements */

  action def ODDMonitoringSystemProcess {
    doc /*
     * One run of the runtime ODD monitor in operation, as a process. Its seven
     * participants bind by reference to the parts of the phase 2 operational
     * context, keeping one context. Subject-vehicle sensing supplies onboard
     * observations, and the external environmental source supplies world
     * conditions separately. The driver requests highway assistance and
     * receives ODD notifications without sending driver-monitoring feedback.
     * The runtime ODD monitor performs oddMonitoringFunctionalFlow as one
     * action. The Eclipse S-CORE path carries gates to the driver-assistance
     * candidate and status requests to ODD status presentation, separate from
     * collision warnings. Neither highwayCorridor nor protectedAEBSPath joins
     * a boundary flow; protectedAEBSPath receives zero commands, gates, or
     * state overrides.
     *
     * Temporal sequence in simulation time: at startup, the monitor loads the
     * projected ruleset and records monitor run identity before the first COD
     * sample. During startup warm-up, the monitor holds unknownFailClosed and
     * inhibits engagement. Outside injected faults, COD samples arrive at the
     * 100 ms cadence, and classification finishes within 100 ms. Highway
     * bounds require 150 m minimum visibility, 113 km/h maximum speed,
     * daylight, clear lane markings, none or light rain, and an authorized
     * corridor. Freshness expires strictly after 200 ms. Pre-activation permit
     * or inhibition gates and status publications complete within 200 ms. On
     * active ODD departure, controlled disengagement triggers within 300 ms.
     * On active observation loss, controlled disengagement triggers within 200
     * ms after an invalid sample or in (200 ms, 400 ms] during stream silence.
     * Eligibility returns after 3.0 s to 3.5 s of continuous fresh valid
     * in-ODD observations, and re-engagement waits for a new driver activation
     * request. No logical element, software component, or signal catalogue is
     * fixed here.
     */
    ref part subjectVehicle : SubjectVehicle = oddMonitoringOperationalContext::subjectVehicle {
      doc /*
       * Phase 2 subject vehicle: senses ego speed, lane-marking state, and
       * perception input health at the 100 ms simulation-time cadence.
       */
      perform action oddSenseVehicleAndPerception : ODDSenseVehicleAndPerception;
    }

    ref part environmentalConditionSource : EnvironmentalConditionSource = oddMonitoringOperationalContext::environmentalConditionSource {
      doc /*
       * Phase 2 external environmental condition source: supplies roadway
       * class, authorized zone, precipitation, visibility range, and
       * illumination separately from onboard sensing.
       */
      perform action oddObserveExternalConditions : ODDObserveExternalConditions;
    }

    ref part driver : Driver = oddMonitoringOperationalContext::driver {
      doc /*
       * Phase 2 driver: sends highway assistance activation requests and
       * receives ODD notifications with zero feedback to the monitor.
       */
      perform action oddRequestHighwayAssistance : ODDRequestHighwayAssistance;
      perform action oddReceiveODDNotification : ODDReceiveODDNotification;
    }

    ref part oddComplianceMonitor : ODDComplianceMonitorSystem = oddMonitoringOperationalContext::oddComplianceMonitor {
      doc /*
       * Phase 2 system of interest: performs oddMonitoringFunctionalFlow in
       * simulation time. Loads the projected ruleset and records run identity
       * first, then classifies each COD sample within 100 ms. Gates activation
       * and publishes status within 200 ms. On active departure, triggers
       * disengagement within 300 ms. On active observation loss, triggers
       * disengagement within 200 ms after an invalid sample. During active
       * stream silence, triggers disengagement later than 200 ms and at most
       * 400 ms after the last fresh sample. Enforces 3.0 s to 3.5 s recovery
       * hysteresis, requires a new driver request after disengagement, and
       * touches no emergency braking path.
       */
      perform oddMonitoringFunctionalFlow;
    }

    ref part scorePath : SCORECommandAndWarningPath = oddMonitoringOperationalContext::scorePath {
      doc /*
       * Phase 2 Eclipse S-CORE path: carries engagement gates and
       * disengagement triggers to the driver-assistance candidate and status
       * requests to ODD status presentation.
       */
      perform action oddCarryExchangesOverSCORE : ODDCarryExchangesOverSCORE;
    }

    ref part driverAssistanceApplication : DriverAssistanceSystem = oddMonitoringOperationalContext::driverAssistanceApplication {
      doc /*
       * Phase 2 driver-assistance candidate: engages only on a permit gate and
       * executes controlled disengagement when commanded. Sends nothing back.
       */
      perform action oddGateDriverAssistance : ODDGateDriverAssistance;
    }

    ref part oddStatusPresentation : ODDStatusPresentation = oddMonitoringOperationalContext::aaosSDVGuest::oddStatusPresentation {
      doc /*
       * Phase 2 ODD status presentation: presents ODD state, inhibition
       * reason, and exit cause to the driver distinctly from collision
       * warnings. Sends nothing back to the monitor.
       */
      perform action oddPresentODDStatus : ODDPresentODDStatus;
    }

    flow from subjectVehicle.oddSenseVehicleAndPerception.onboardObservation to oddComplianceMonitor.oddMonitoringFunctionalFlow.onboardObservation;
    flow from environmentalConditionSource.oddObserveExternalConditions.worldObservation to oddComplianceMonitor.oddMonitoringFunctionalFlow.worldObservation;
    flow from driver.oddRequestHighwayAssistance.activationRequest to oddComplianceMonitor.oddMonitoringFunctionalFlow.activationRequest;
    flow from oddComplianceMonitor.oddMonitoringFunctionalFlow.gateCommand to scorePath.oddCarryExchangesOverSCORE.gateCommand;
    flow from oddComplianceMonitor.oddMonitoringFunctionalFlow.statusRequest to scorePath.oddCarryExchangesOverSCORE.statusRequest;
    flow from scorePath.oddCarryExchangesOverSCORE.carriedGateCommand to driverAssistanceApplication.oddGateDriverAssistance.gateCommand;
    flow from scorePath.oddCarryExchangesOverSCORE.carriedStatusRequest to oddStatusPresentation.oddPresentODDStatus.statusRequest;
    flow from oddStatusPresentation.oddPresentODDStatus.driverNotification to driver.oddReceiveODDNotification.driverNotification;
  }

  action oddMonitoringSystemProcess : ODDMonitoringSystemProcess;

  /* Fail-closed monitor states */

  state def ODDMonitorComplianceStates {
    doc /*
     * Platform-independent fail-closed compliance states of the runtime ODD
     * monitor. Every run starts in unknownFailClosed through startup warm-up.
     * Entering inODD or boundaryWarning from outOfODD or unknownFailClosed
     * requires 3.0 s to 3.5 s of continuous fresh valid in-ODD observations.
     * Entering outOfODD or unknownFailClosed occurs immediately on violation,
     * invalid sample, or stream silence past 200 ms of simulation time.
     */
    state oddUnknownFailClosed {
      doc /*
       * Monitor state unknownFailClosed (initial state including startup
       * warm-up). Entered when no fresh valid COD sample exists (invalid
       * sample, unknown attribute, non-valid perception health, or age past
       * 200 ms). oddGateHighwayEngagement outputs an inhibition gate within
       * 200 ms during pre-activation (REQ-ODD-006). When assistance is active,
       * oddTriggerControlledDisengagement and oddGateHighwayEngagement issue
       * controlled disengagement within 200 ms after an invalid sample
       * (REQ-ODD-007). During active stream silence, they trigger
       * disengagement in (200 ms, 400 ms] after the last fresh sample
       * (REQ-ODD-007). oddEvaluateCODCompliance runs the 3.0 s to 3.5 s continuous recovery
       * timer (REQ-ODD-010). oddPublishMonitorStatus publishes state and cause
       * within 200 ms (REQ-ODD-008).
       */
    }
    state oddInODD {
      doc /*
       * Monitor state inODD. Entered directly from boundaryWarning when a fresh
       * valid sample satisfies highway bounds with insideAuthorizedZone
       * (REQ-ODD-002). Entered from outOfODD or unknownFailClosed after 3.0 s
       * to 3.5 s of continuous fresh valid in-ODD observations (REQ-ODD-010).
       * oddGateHighwayEngagement permits activation upon a driver request
       * within 200 ms, subject to a fresh request after any disengagement
       * (REQ-ODD-003, REQ-ODD-011). oddTriggerControlledDisengagement issues
       * zero triggers while observations stay fresh (REQ-ODD-005,
       * REQ-ODD-007). oddPublishMonitorStatus publishes availability within
       * 200 ms (REQ-ODD-008).
       */
    }
    state oddBoundaryWarning {
      doc /*
       * Monitor state boundaryWarning. Entered from inODD when a fresh valid
       * sample satisfies highway bounds with approachingZoneBoundary
       * (REQ-ODD-002). Entered from outOfODD or unknownFailClosed after 3.0 s
       * to 3.5 s of continuous recovery (REQ-ODD-010).
       * oddGateHighwayEngagement permits activation upon request within 200
       * ms, subject to post-disengagement manual re-engagement (REQ-ODD-003,
       * REQ-ODD-011). oddTriggerControlledDisengagement issues zero triggers
       * while observations stay fresh (REQ-ODD-005, REQ-ODD-007).
       * oddPublishMonitorStatus publishes boundary warning cause within 200 ms
       * (REQ-ODD-008).
       */
    }
    state oddOutOfODD {
      doc /*
       * Monitor state outOfODD. Entered within 100 ms when a fresh valid COD
       * sample violates at least one bound of the restrictive highway ODD
       * (REQ-ODD-002). oddGateHighwayEngagement outputs an inhibition gate
       * within 200 ms during pre-activation (REQ-ODD-004). When assistance is
       * active, oddTriggerControlledDisengagement and oddGateHighwayEngagement
       * issue controlled disengagement within 300 ms of the departing sample
       * (REQ-ODD-005). oddEvaluateCODCompliance runs the 3.0 s to 3.5 s
       * continuous recovery timer once in-ODD observations resume
       * (REQ-ODD-010). oddPublishMonitorStatus publishes exit or inhibition
       * cause within 200 ms (REQ-ODD-008).
       */
    }
    transition first oddUnknownFailClosed then oddInODD;        // continuous fresh valid in-ODD observations for 3.0 s to 3.5 s, ending with insideAuthorizedZone
    transition first oddUnknownFailClosed then oddBoundaryWarning; // continuous fresh valid in-ODD observations for 3.0 s to 3.5 s, ending with approachingZoneBoundary
    transition first oddUnknownFailClosed then oddOutOfODD;     // fresh valid COD sample violates at least one bound of the restrictive highway ODD
    transition first oddInODD then oddBoundaryWarning;          // fresh valid COD sample satisfies highway ODD with zoneStatus approachingZoneBoundary
    transition first oddInODD then oddOutOfODD;                 // fresh valid COD sample violates at least one bound of the restrictive highway ODD
    transition first oddInODD then oddUnknownFailClosed;        // invalid COD sample arrives or stream silence exceeds 200 ms of simulation time
    transition first oddBoundaryWarning then oddInODD;          // fresh valid COD sample satisfies highway ODD with zoneStatus insideAuthorizedZone
    transition first oddBoundaryWarning then oddOutOfODD;       // fresh valid COD sample violates at least one bound of the restrictive highway ODD
    transition first oddBoundaryWarning then oddUnknownFailClosed; // invalid COD sample arrives or stream silence exceeds 200 ms of simulation time
    transition first oddOutOfODD then oddInODD;                 // continuous fresh valid in-ODD observations for 3.0 s to 3.5 s, ending with insideAuthorizedZone
    transition first oddOutOfODD then oddBoundaryWarning;       // continuous fresh valid in-ODD observations for 3.0 s to 3.5 s, ending with approachingZoneBoundary
    transition first oddOutOfODD then oddUnknownFailClosed;     // invalid COD sample arrives or stream silence exceeds 200 ms of simulation time
  }

  /* Functions whose behavior differs by monitor state depend on those states */

  dependency oddEvaluateDependsOnUnknownFailClosedState
    from ODDMonitoringFunctionalFlow::oddEvaluateCODCompliance
    to ODDMonitorComplianceStates::oddUnknownFailClosed;
  dependency oddEvaluateDependsOnOutOfODDState
    from ODDMonitoringFunctionalFlow::oddEvaluateCODCompliance
    to ODDMonitorComplianceStates::oddOutOfODD;
  dependency oddGateDependsOnUnknownFailClosedState
    from ODDMonitoringFunctionalFlow::oddGateHighwayEngagement
    to ODDMonitorComplianceStates::oddUnknownFailClosed;
  dependency oddGateDependsOnInODDState
    from ODDMonitoringFunctionalFlow::oddGateHighwayEngagement
    to ODDMonitorComplianceStates::oddInODD;
  dependency oddGateDependsOnBoundaryWarningState
    from ODDMonitoringFunctionalFlow::oddGateHighwayEngagement
    to ODDMonitorComplianceStates::oddBoundaryWarning;
  dependency oddGateDependsOnOutOfODDState
    from ODDMonitoringFunctionalFlow::oddGateHighwayEngagement
    to ODDMonitorComplianceStates::oddOutOfODD;
  dependency oddDisengageDependsOnUnknownFailClosedState
    from ODDMonitoringFunctionalFlow::oddTriggerControlledDisengagement
    to ODDMonitorComplianceStates::oddUnknownFailClosed;
  dependency oddDisengageDependsOnInODDState
    from ODDMonitoringFunctionalFlow::oddTriggerControlledDisengagement
    to ODDMonitorComplianceStates::oddInODD;
  dependency oddDisengageDependsOnBoundaryWarningState
    from ODDMonitoringFunctionalFlow::oddTriggerControlledDisengagement
    to ODDMonitorComplianceStates::oddBoundaryWarning;
  dependency oddDisengageDependsOnOutOfODDState
    from ODDMonitoringFunctionalFlow::oddTriggerControlledDisengagement
    to ODDMonitorComplianceStates::oddOutOfODD;
  dependency oddPublishDependsOnUnknownFailClosedState
    from ODDMonitoringFunctionalFlow::oddPublishMonitorStatus
    to ODDMonitorComplianceStates::oddUnknownFailClosed;
  dependency oddPublishDependsOnInODDState
    from ODDMonitoringFunctionalFlow::oddPublishMonitorStatus
    to ODDMonitorComplianceStates::oddInODD;
  dependency oddPublishDependsOnBoundaryWarningState
    from ODDMonitoringFunctionalFlow::oddPublishMonitorStatus
    to ODDMonitorComplianceStates::oddBoundaryWarning;
  dependency oddPublishDependsOnOutOfODDState
    from ODDMonitoringFunctionalFlow::oddPublishMonitorStatus
    to ODDMonitorComplianceStates::oddOutOfODD;

  /* The conceptual interfaces of the runtime ODD monitor */

  item def ODDOnboardObservationInput :> OnboardOperatingObservation {
    doc /*
     * Conceptual onboard vehicle observation entering the runtime ODD monitor
     * from subject-vehicle sensing. Uses ISQ quantities and
     * DE4SDV_OperationalDomain types with no signal-catalogue coupling.
     */
    attribute egoSpeed : ISQ::SpeedValue;
    attribute laneMarkingState : LaneMarkingState;
    attribute perceptionHealth : PerceptionInputHealth;
    attribute sampleTime : ISQ::DurationValue;
    attribute sampleValid : Boolean;
  }

  item def ODDExternalWorldObservationInput :> ExternalWorldObservation {
    doc /*
     * Conceptual external world-condition observation entering the runtime ODD
     * monitor separately from onboard sensing. Uses ISQ quantities and
     * DE4SDV_OperationalDomain types with no signal-catalogue coupling.
     */
    attribute roadwayClass : RoadwayClass;
    attribute zoneStatus : OperationalZoneStatus;
    attribute precipitation : PrecipitationClass;
    attribute visibilityRange : ISQ::LengthValue;
    attribute illumination : IlluminationClass;
    attribute sampleTime : ISQ::DurationValue;
    attribute sampleValid : Boolean;
  }

  item def ODDAssistanceActivationRequestInput :> AssistanceActivationRequest {
    doc /*
     * Conceptual driver activation request entering the runtime ODD monitor
     * with its simulation-time stamp.
     */
    attribute activationRequested : Boolean;
    attribute requestTime : ISQ::DurationValue;
  }

  item def ODDEngagementGateOutput :> EngagementGateCommand {
    doc /*
     * Conceptual engagement permit gate, engagement inhibition gate, or
     * controlled disengagement trigger leaving the runtime ODD monitor toward
     * the driver-assistance candidate.
     */
    attribute gateKind : ODDEngagementGateKind;
    attribute commandTime : ISQ::DurationValue;
  }

  item def ODDStatusPublicationOutput :> ODDStatusNotificationRequest {
    doc /*
     * Conceptual monitor status publication leaving the runtime ODD monitor on
     * a channel separate from collision warnings. Carries compliance state,
     * inhibition or exit cause, and publication simulation time.
     */
    attribute complianceState : ODDComplianceState;
    attribute cause : ODDStatusCause;
    attribute publicationTime : ISQ::DurationValue;
  }

  port def ODDOnboardObservationInbound {
    doc /*
     * Input port for onboard subject-vehicle observations (ego speed, lane
     * markings, perception health, and freshness metadata).
     */
    in item onboardObservation : ODDOnboardObservationInput;
  }

  port def ODDExternalWorldObservationInbound {
    doc /*
     * Input port for external world and corridor observations (roadway class,
     * zone status, precipitation, visibility range, and illumination), kept
     * separate from onboard sensing.
     */
    in item worldObservation : ODDExternalWorldObservationInput;
  }

  port def ODDAssistanceActivationRequestInbound {
    doc /*
     * Input port for driver requests to engage highway driving assistance.
     */
    in item activationRequest : ODDAssistanceActivationRequestInput;
  }

  port def ODDEngagementGateOutbound {
    doc /*
     * Output port for engagement permit gates, engagement inhibition gates,
     * and controlled disengagement triggers toward the driver-assistance
     * candidate.
     */
    out item gateCommand : ODDEngagementGateOutput;
  }

  port def ODDStatusPublicationOutbound {
    doc /*
     * Output port for monitor status publications carrying ODD state and cause
     * toward ODD status presentation, separate from collision warnings.
     */
    out item statusRequest : ODDStatusPublicationOutput;
  }

  part def ODDComplianceMonitorFunctionalBoundary :> ODDComplianceMonitorSystem {
    doc /*
     * The runtime ODD monitor as a conceptual functional boundary. Declares
     * three input ports and two output ports matching the five phase 2
     * boundary exchanges with zero port to protectedAEBSPath. Each item
     * specializes its phase 2 item with ISQ quantities and
     * DE4SDV_OperationalDomain types without signal-catalogue coupling.
     * Performs the one functional flow usage of the runtime ODD monitor.
     */
    port onboardObservationIn : ODDOnboardObservationInbound;
    port externalWorldObservationIn : ODDExternalWorldObservationInbound;
    port activationRequestIn : ODDAssistanceActivationRequestInbound;
    port engagementGateOut : ODDEngagementGateOutbound;
    port statusPublicationOut : ODDStatusPublicationOutbound;

    perform oddMonitoringFunctionalFlow : ODDMonitoringFunctionalFlow {
      in item onboardObservation = onboardObservationIn.onboardObservation;
      in item worldObservation = externalWorldObservationIn.worldObservation;
      in item activationRequest = activationRequestIn.activationRequest;
      out item gateCommand = engagementGateOut.gateCommand;
      out item statusRequest = statusPublicationOut.statusRequest;
    }
  }

  /* Requirement-to-function allocations (allocatedTo) */

  comment oddRulesetAndIdentityAllocations
    /*
     * oddLoadProjectedODDRuleset carries REQ-ODD-001 (load operational bounds
     * exclusively from the deterministic SysML-projected ODD ruleset).
     * oddRecordMonitorRunIdentity carries REQ-ODD-013 (record monitor run
     * identity before the first COD sample).
     */
  allocation oddLoadProjectedRulesetResponsibility
    allocate reqLoadDeterministicProjectedODDRuleset to ODDMonitoringFunctionalFlow::oddLoadProjectedODDRuleset;
  allocation oddRecordMonitorRunIdentityResponsibility
    allocate reqRecordMonitorRunIdentityBeforeFirstSample to ODDMonitoringFunctionalFlow::oddRecordMonitorRunIdentity;

  comment oddObservationSupervisionAllocations
    /*
     * oddSuperviseCODObservations shares REQ-ODD-002, REQ-ODD-005, and
     * REQ-ODD-007 because sample assembly, validity checks, and 200 ms
     * freshness supervision establish fresh valid samples, invalid samples,
     * and stream silence across classification and both active exit budgets.
     */
  allocation oddSuperviseSampleForEvaluationResponsibility
    allocate reqEvaluateCODSampleIntoMonitorStateWithin100Ms to ODDMonitoringFunctionalFlow::oddSuperviseCODObservations;
  allocation oddSuperviseDepartureSampleResponsibility
    allocate reqTriggerControlledDisengagementOnODDDeparture to ODDMonitoringFunctionalFlow::oddSuperviseCODObservations;
  allocation oddSuperviseObservationLossExitResponsibility
    allocate reqTriggerFailClosedDisengagementOnObservationLoss to ODDMonitoringFunctionalFlow::oddSuperviseCODObservations;

  comment oddComplianceEvaluationAllocations
    /*
     * oddEvaluateCODCompliance carries REQ-ODD-002 (100 ms monitor-state
     * classification) and REQ-ODD-010 (3.0 s to 3.5 s continuous recovery
     * hysteresis). It also shares REQ-ODD-005 and REQ-ODD-007 because its
     * state transitions enter outOfODD and unknownFailClosed within the active
     * disengagement timing budgets.
     */
  allocation oddEvaluateCODSampleWithin100MsResponsibility
    allocate reqEvaluateCODSampleIntoMonitorStateWithin100Ms to ODDMonitoringFunctionalFlow::oddEvaluateCODCompliance;
  allocation oddEvaluateDepartureForDisengagementResponsibility
    allocate reqTriggerControlledDisengagementOnODDDeparture to ODDMonitoringFunctionalFlow::oddEvaluateCODCompliance;
  allocation oddEvaluateObservationLossStateResponsibility
    allocate reqTriggerFailClosedDisengagementOnObservationLoss to ODDMonitoringFunctionalFlow::oddEvaluateCODCompliance;
  allocation oddEvaluateRecoveryHysteresisResponsibility
    allocate reqRestoreEligibilityAfter3SecondsContinuousRecovery to ODDMonitoringFunctionalFlow::oddEvaluateCODCompliance;

  comment oddDisengagementTriggerAllocations
    /*
     * oddTriggerControlledDisengagement carries the exit-condition trigger
     * computation of REQ-ODD-005 (300 ms on ODD departure) and REQ-ODD-007
     * (200 ms on invalid sample, or later than 200 ms and at most 400 ms on
     * stream silence).
     */
  allocation oddTriggerDepartureDisengagementResponsibility
    allocate reqTriggerControlledDisengagementOnODDDeparture to ODDMonitoringFunctionalFlow::oddTriggerControlledDisengagement;
  allocation oddTriggerObservationLossDisengagementResponsibility
    allocate reqTriggerFailClosedDisengagementOnObservationLoss to ODDMonitoringFunctionalFlow::oddTriggerControlledDisengagement;

  comment oddEngagementGatingAllocations
    /*
     * oddGateHighwayEngagement carries all three pre-activation gating
     * requirements (REQ-ODD-003 permit inside ODD, REQ-ODD-004 inhibit outside
     * ODD, REQ-ODD-006 inhibit when unknownFailClosed) and REQ-ODD-011
     * (require a new driver request after disengagement). It shares
     * REQ-ODD-005 and REQ-ODD-007 because it tracks active assistance and
     * emits the controlled disengagement trigger on the single gate output.
     */
  allocation oddGatePermitInsideODDResponsibility
    allocate reqPermitEngagementInsideDeclaredHighwayODD to ODDMonitoringFunctionalFlow::oddGateHighwayEngagement;
  allocation oddGateInhibitOutsideODDResponsibility
    allocate reqWithholdEngagementOutsideDeclaredHighwayODD to ODDMonitoringFunctionalFlow::oddGateHighwayEngagement;
  allocation oddGateInhibitUnknownFailClosedResponsibility
    allocate reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed to ODDMonitoringFunctionalFlow::oddGateHighwayEngagement;
  allocation oddGateEmitDepartureDisengagementResponsibility
    allocate reqTriggerControlledDisengagementOnODDDeparture to ODDMonitoringFunctionalFlow::oddGateHighwayEngagement;
  allocation oddGateEmitObservationLossDisengagementResponsibility
    allocate reqTriggerFailClosedDisengagementOnObservationLoss to ODDMonitoringFunctionalFlow::oddGateHighwayEngagement;
  allocation oddGateRequireNewDriverRequestResponsibility
    allocate reqRequireNewDriverRequestAfterControlledDisengagement to ODDMonitoringFunctionalFlow::oddGateHighwayEngagement;

  comment oddStatusPublicationAllocations
    /*
     * oddPublishMonitorStatus carries REQ-ODD-008: emit a separate monitor
     * status publication naming current state and active cause within 200 ms
     * of simulation time upon every state transition or inhibition event.
     */
  allocation oddPublishMonitorStatusResponsibility
    allocate reqPublishMonitorStateAndCauseSeparatelyWithin200Ms to ODDMonitoringFunctionalFlow::oddPublishMonitorStatus;

  /* Phase 6 probe-sequencing and gap-deferral records */

  comment oddReadinessProbeDeferredToPhase8 about asmODDDeclaredBoundsSufficientForIncrement
    /*
     * Owner decision of 2026-12-05: build technology-independent Phase 6
     * functional architecture first and run the Town06_Opt readiness probe
     * before Phase 8 physical realization, matching increment-workflow.md.
     * Offline inspection of the committed Town06_Opt OpenDRIVE map confirms
     * multi-lane divided straights up to 470.6 m, 23 junctions, and solid,
     * broken, and none road marks, while all non-junction roads carry type
     * town so roadwayClass relies on corridor map-zone metadata. Live weather,
     * fog visibility, speed above 113 km/h, lane-marking degradation, and
     * Eclipse S-CORE hook observability wait for the Phase 8 readiness probe.
     */

  comment oddPhase6GapDeferrals about gapODDObservabilityOracleVsOnboard
    /*
     * Phase 6 separates onboard vehicle observations from external world feeds
     * across two boundary ports, keeps ODD status publications distinct from
     * collision warnings, and leaves zero port or flow to protectedAEBSPath.
     * Phase 7 allocates the seven functions to technology-independent logical
     * elements. Phase 8 owns the Town06_Opt readiness probe, concrete software
     * realization, Eclipse S-CORE transport (REQ-ODD-009) and zero-AEBS
     * interface (REQ-ODD-012) architecture dependencies, AAOS SDV display
     * separation (gapODDHmiPresentationBoundaryOpen), ASAM OpenODD 1.0.0
     * projection schema layout (gapODDOpenODDProjectionContractOpen), and
     * signal mappings. Phase 10 owns static analysis and bus-trace
     * verification of REQ-ODD-012 and measured verdicts across SC-ODD-001 to
     * SC-ODD-006.
     */

  /* Views */

  concern oddMonitoringFunctionsConcern : FunctionalBehaviorConcern {
    doc /*
     * System architects and verification engineers need the functions of the
     * runtime ODD monitor and each phase 5 requirement mapped to its carrying
     * functions. Phase 7 assigns those functions to logical elements, and
     * phase 10 verifies each requirement on them.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view oddMonitoringFunctionBreakdownView {
    viewpoint oddFunctionBreakdownViewpoint : SystemFunctionalBreakdownStructureViewpoint {
      frame oddMonitoringFunctionsConcern;
    }
    expose oddMonitoringFunctionalFlow;
    render asTreeDiagram;
  }

  view oddMonitoringRequirementFunctionMatrixView : MVD::MatrixView {
    viewpoint oddRequirementFunctionViewpoint : SystemRequirementTraceabilityViewpoint {
      frame oddMonitoringFunctionsConcern;
    }
    view :>> rowView {
      expose reqLoadDeterministicProjectedODDRuleset;
      expose reqEvaluateCODSampleIntoMonitorStateWithin100Ms;
      expose reqPermitEngagementInsideDeclaredHighwayODD;
      expose reqWithholdEngagementOutsideDeclaredHighwayODD;
      expose reqTriggerControlledDisengagementOnODDDeparture;
      expose reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed;
      expose reqTriggerFailClosedDisengagementOnObservationLoss;
      expose reqPublishMonitorStateAndCauseSeparatelyWithin200Ms;
      expose reqExchangeODDMonitorOutputsOverEclipseSCORE;
      expose reqRestoreEligibilityAfter3SecondsContinuousRecovery;
      expose reqRequireNewDriverRequestAfterControlledDisengagement;
      expose reqIssueZeroCommandsToIndependentEmergencyBrakingPath;
      expose reqRecordMonitorRunIdentityBeforeFirstSample;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose oddMonitoringFunctionalFlow::oddLoadProjectedODDRuleset;
      expose oddMonitoringFunctionalFlow::oddRecordMonitorRunIdentity;
      expose oddMonitoringFunctionalFlow::oddSuperviseCODObservations;
      expose oddMonitoringFunctionalFlow::oddEvaluateCODCompliance;
      expose oddMonitoringFunctionalFlow::oddTriggerControlledDisengagement;
      expose oddMonitoringFunctionalFlow::oddGateHighwayEngagement;
      expose oddMonitoringFunctionalFlow::oddPublishMonitorStatus;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_ODDMonitoringFunctionalArchitecture::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  view oddMonitoringSystemProcessView : ActionFlowView {
    viewpoint oddSystemProcessViewpoint : SystemProcessViewpoint {
      frame oddBoundaryObservationExchangeConcern;
    }
    expose ODDMonitoringSystemProcess::*;
    expose ODDMonitoringSystemProcess::subjectVehicle::*;
    expose ODDMonitoringSystemProcess::environmentalConditionSource::*;
    expose ODDMonitoringSystemProcess::driver::*;
    expose ODDMonitoringSystemProcess::oddComplianceMonitor::*;
    expose ODDMonitoringSystemProcess::scorePath::*;
    expose ODDMonitoringSystemProcess::driverAssistanceApplication::*;
    expose ODDMonitoringSystemProcess::oddStatusPresentation::*;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
  }

  view oddMonitoringStateTableView : TVD::TableView {
    viewpoint oddStateTableViewpoint : SystemStateViewpoint {
      frame oddFailClosedMonitorStateConcern;
    }
    expose ODDMonitorComplianceStates::oddUnknownFailClosed;
    expose ODDMonitorComplianceStates::oddInODD;
    expose ODDMonitorComplianceStates::oddBoundaryWarning;
    expose ODDMonitorComplianceStates::oddOutOfODD;
    filter @ SysML::StateUsage;
    attribute :>> maxRowHeight = 300;
    view State :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view DependentFunctions :> columnViews {
      attribute :>> featureToRender = CT::documentation;
      attribute :>> columnWidth = 360;
    }
  }

  concern oddMonitoringInterfaceConcern : FunctionalInterfaceConcern {
    doc /*
     * Systems engineers and software developers need the conceptual interfaces
     * of the runtime ODD monitor before phase 7 allocates functions and phase
     * 8 places software. Each boundary port states its item, direction, and
     * specialized phase 2 item; signal typing starts in phase 8.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view oddMonitoringFunctionalInterfaceView {
    viewpoint oddFunctionalInterfaceViewpoint : SystemInterfaceDefinitionViewpoint {
      frame oddMonitoringInterfaceConcern;
    }
    expose ODDAssistanceActivationRequestInbound;
    expose ODDEngagementGateOutbound;
    expose ODDExternalWorldObservationInbound;
    expose ODDOnboardObservationInbound;
    expose ODDStatusPublicationOutbound;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }
}

/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/odd/. Baseline record:
 * configuration-management/baselines/bl-odd-001-p11.md.
 * The package body is unchanged. No new run or verdict.
 *
 * DE4SDV Operational Design Domain (ODD) monitoring physical and software
 * realization.
 *
 * INC-ODD-001, phase 8: the System 1 software and platform realization of the
 * runtime ODD monitor on the vehicle's central computer beside the
 * INC-DRIVING-002 driver-assistance candidate. Which software elements realize
 * the five phase 7 logical elements, and on which Eclipse S-CORE and AAOS SDV
 * paths do engagement gates and ODD notifications travel?
 *
 * ODDComplianceMonitorSoftwareRealization specializes
 * ODDComplianceMonitorSystem under the PhysicalSoftwareRealization anchor. It
 * keeps the phase 0 System 1 boundary intact: only the runtime ODD monitor
 * sits inside it. The Eclipse S-CORE services, the AAOS SDV guests, the
 * INC-DRIVING-002 candidate, and the independent protected emergency braking
 * path stay outside it as System 1 context. No System 2 simulator host, cloud
 * host, weather injector, projection script, or bench guest host is modeled as
 * a System 1 part. This increment has no E/E topology inside its boundary, so
 * it declares no E/E realization package and no compute-node assignment.
 *
 * Placement on the vehicle's central computer:
 * - ODDRulesetAndIdentityService is a standalone Eclipse S-CORE C++ startup
 *   application started first by the Launch Manager. A deterministic System 2
 *   exporter reads the pinned SysML v2 API or serialized model export
 *   (ADR 0011). It generates one ASAM OpenODD 1.0.0 JSON file
 *   (highway_corridor.openodd.json) on the fly, never committed to git.
 *   ODDRulesetAndIdentityService loads all highway ODD bounds exclusively from
 *   that single offline JSON file with zero redundant YAML copy. It writes
 *   odd_run_identity.json with the SHA-256 digest, build commit, source diff,
 *   and launch settings, then publishes active bounds over mw::com (7420). It
 *   carries oddRulesetAuthority (REQ-ODD-001, REQ-ODD-013).
 * - ODDComplianceMonitorSCOREApplication is one deterministic Eclipse S-CORE
 *   C++ process linking mw::com with no ROS 2 dependency. It owns four modules
 *   mapping one-to-one to the four runtime logical elements of phase 7:
 *   ODDObservationIngressModule carries oddObservationSupervisor,
 *   ODDComplianceEngineModule carries oddComplianceEvaluator,
 *   ODDEngagementGateModule carries oddEngagementGate, and
 *   ODDStatusPublisherModule carries oddStatusPublisher.
 *
 * Separation boundaries enforced in this realization:
 * - Onboard vehicle observations (mw::com 7421, with egoSpeed typed at the
 *   port by COVESA VSS Vehicle_Speed) stay separate from external world and
 *   map-zone observations (mw::com 7422, telemetry-bound, non-VSS).
 * - Engagement gates and controlled disengagement triggers leave on mw::com
 *   7423 toward the INC-DRIVING-002 candidate only (REQ-ODD-009). Zero port,
 *   connection, or command touches the independent emergency braking path
 *   (REQ-ODD-012).
 * - ODD status notifications leave strictly one-way on mw::com 7424 through
 *   gatewayd and someipd onto SOME/IP service 0x4df4 (TCP 30514) to the AAOS
 *   SDV Core VM, Data Tunnel topic de4sdv.odd.v1.MonitorStatusNotification
 *   (service unit de4sdv-odd-monitor-status), and SDV Gateway to
 *   ODDStatusPresentationApplication in the IVI VM. That path stays separate
 *   from collision warning 0x4df1 (TCP 30511) and HMI services 0x4df2 and
 *   0x4df3 (TCP 30512 and 30513).
 *
 * Readiness probe P1 (2026-12-05, run odd-p1-20261205T224415Z on Town06_Opt
 * with CARLA 1.0 commit 14ac3b1a50) checked simulated observability before this
 * phase. Its empirical outcomes inform the observability comments below and
 * carry no phase 10 verification verdict.
 *
 * An allocation assigns responsibility only; it asserts no deployment,
 * execution, or satisfaction claim. A signal mapping is a control record, not
 * a runtime-interoperability claim. No hardware sensor, on-road, safety,
 * SOTIF, or product-line admission claim follows.
 */

package DE4SDV_ODDMonitoringPhysicalSoftwareRealization {
  private import ScalarValues::*;
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_SDVPlatformStack::OSPlatformLayer;
  private import DE4SDV_SDVPlatformStack::HypervisorLayer;
  private import DE4SDV_SDVPlatformStack::EclipseSCORE;
  private import DE4SDV_SDVPlatformStack::AndroidHLOS;
  private import DE4SDV_SDVPlatformStack::AndroidSDVMiddleware;
  private import DE4SDV_SDVPlatformStack::OSHypervisorInterface;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::SDVCoreBoundary;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::SDVGatewayOnIVIBoundary;
  private import DE4SDV_OperationalDomain::RoadwayClass;
  private import DE4SDV_OperationalDomain::LaneMarkingState;
  private import DE4SDV_OperationalDomain::OperationalZoneStatus;
  private import DE4SDV_OperationalDomain::PrecipitationClass;
  private import DE4SDV_OperationalDomain::IlluminationClass;
  private import DE4SDV_OperationalDomain::PerceptionInputHealth;
  private import DE4SDV_OperationalDomain::ODDComplianceState;
  private import DE4SDV_ODDMonitoringFraming::ODDComplianceMonitorSystem;
  private import DE4SDV_ODDMonitoringFraming::oddMonitorRealizationStructureConcern;
  private import DE4SDV_ODDMonitoringFraming::oddScoreMonitorAndNotificationPathConcern;
  private import DE4SDV_ODDMonitoringFraming::asmODDDeclaredBoundsSufficientForIncrement;
  private import DE4SDV_ODDMonitoringFraming::gapODDObservabilityOracleVsOnboard;
  private import DE4SDV_ODDMonitoringFraming::gapODDFallbackMechanismOpen;
  private import DE4SDV_ODDMonitoringFraming::gapODDOpenODDProjectionContractOpen;
  private import DE4SDV_ODDMonitoringFraming::gapODDCameraPathLossCarryover;
  private import DE4SDV_ODDMonitoringFraming::gapODDHmiPresentationBoundaryOpen;
  private import DE4SDV_ODDMonitoringFraming::gapODDProductLineAdmissionOpen;
  private import DE4SDV_ODDMonitoringOperationalContext::OnboardOperatingObservation;
  private import DE4SDV_ODDMonitoringOperationalContext::ExternalWorldObservation;
  private import DE4SDV_ODDMonitoringOperationalContext::AssistanceActivationRequest;
  private import DE4SDV_ODDMonitoringOperationalContext::EngagementGateCommand;
  private import DE4SDV_ODDMonitoringOperationalContext::ODDStatusNotificationRequest;
  private import DE4SDV_ODDMonitoringOperationalContext::ODDStatusPresentation;
  private import DE4SDV_ODDMonitoringNeedsRequirements::reqExchangeODDMonitorOutputsOverEclipseSCORE;
  private import DE4SDV_ODDMonitoringNeedsRequirements::reqIssueZeroCommandsToIndependentEmergencyBrakingPath;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDEngagementGateKind;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDStatusCause;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDProjectedRulesetBounds;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDSupervisedCODSample;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDComplianceAssessment;
  private import DE4SDV_ODDMonitoringFunctionalArchitecture::ODDGateDecisionEvent;
  private import DE4SDV_ODDMonitoringLogicalArchitecture::ODDComplianceMonitorLogicalSystem;
  private import COVESA_VSS::SignalDefinitions::Vehicle_Speed;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ───────────── Software contract item definitions ───────────── */

  item def ODDRulesetBoundsPayload :> ODDProjectedRulesetBounds {
    doc /*
     * Concrete startup ruleset payload published over mw::com 7420 by
     * ODDRulesetAndIdentityService. It carries the loaded highway ODD bounds
     * plus the filename and SHA-256 digest of highway_corridor.openodd.json.
     * No hard-coded override exists (MAP-ODD-RULESET-BOUNDS).
     */
    attribute openOddArtifactName : String;
    attribute openOddSha256 : String;
  }

  item def ODDOnboardObservationEventPayload :> OnboardOperatingObservation {
    doc /*
     * Concrete onboard observation payload arriving over mw::com 7421.
     * COVESA VSS Vehicle_Speed (Vehicle.Speed, km/h) types egoSpeed at the
     * port. Lane-marking state, perception health, simulation sample time, and
     * validity flag are non-VSS contract fields (MAP-ODD-ONBOARD-OBSERVATION).
     */
    attribute egoSpeed : Vehicle_Speed;
    attribute laneMarkingState : LaneMarkingState;
    attribute perceptionHealth : PerceptionInputHealth;
    attribute sampleTime : Real;
    attribute sampleValid : Boolean;
  }

  item def ODDExternalWorldObservationEventPayload :> ExternalWorldObservation {
    doc /*
     * Concrete external world and map-zone telemetry payload arriving over
     * mw::com 7422. It carries roadway class, authorized zone status,
     * precipitation class, forward visibility in meters, illumination class,
     * simulation sample time, and validity flag. None of these fields is an
     * onboard vehicle signal (gapODDObservabilityOracleVsOnboard,
     * MAP-ODD-EXTERNAL-WORLD-OBSERVATION).
     */
    attribute roadwayClass : RoadwayClass;
    attribute zoneStatus : OperationalZoneStatus;
    attribute precipitation : PrecipitationClass;
    attribute visibilityRangeMeters : Real;
    attribute illumination : IlluminationClass;
    attribute sampleTime : Real;
    attribute sampleValid : Boolean;
  }

  item def ODDActivationRequestEventPayload :> AssistanceActivationRequest {
    doc /*
     * Concrete driver highway assistance activation request arriving over
     * mw::com 7425. It carries a boolean request flag and simulation request
     * time in seconds (MAP-ODD-ACTIVATION-REQUEST).
     */
    attribute requested : Boolean;
    attribute requestTime : Real;
  }

  item def ODDEngagementGateEventPayload :> EngagementGateCommand {
    doc /*
     * Concrete engagement gate and controlled disengagement payload leaving
     * over mw::com 7423 toward the INC-DRIVING-002 candidate (REQ-ODD-009). It
     * carries gate kind, active cause, simulation issue time, and monotonic
     * sequence count. Zero copy targets independent emergency braking
     * (REQ-ODD-012, MAP-ODD-ENGAGEMENT-GATE).
     */
    attribute gateKind : ODDEngagementGateKind;
    attribute cause : ODDStatusCause;
    attribute issueTime : Real;
    attribute sequenceCount : Natural;
  }

  item def ODDStatusNotificationEventPayload :> ODDStatusNotificationRequest {
    doc /*
     * Concrete ODD status notification payload leaving over mw::com 7424
     * toward gatewayd, someipd (SOME/IP 0x4df4, TCP 30514), AAOS SDV Core Data
     * Tunnel (de4sdv.odd.v1.MonitorStatusNotification), and IVI presentation.
     * It carries compliance state, active cause, simulation issue time, and
     * monotonic sequence count (REQ-ODD-009, MAP-ODD-STATUS-NOTIFICATION).
     */
    attribute complianceState : ODDComplianceState;
    attribute cause : ODDStatusCause;
    attribute issueTime : Real;
    attribute sequenceCount : Natural;
  }

  /* ───────────── One-direction software ports ───────────── */

  port def ODDRulesetBoundsEventOut {
    doc /* Output port publishing loaded projected ODD ruleset bounds over mw::com 7420. */
    out item rulesetBounds : ODDRulesetBoundsPayload;
  }
  port def ODDRulesetBoundsEventIn {
    doc /* Input port receiving loaded projected ODD ruleset bounds over mw::com 7420. */
    in item rulesetBounds : ODDRulesetBoundsPayload;
  }
  port def ODDOnboardObservationEventOut {
    doc /* Output port supplying onboard observation payloads over mw::com 7421. */
    out item onboardObservation : ODDOnboardObservationEventPayload;
  }
  port def ODDOnboardObservationEventIn {
    doc /* Input port receiving onboard observation payloads over mw::com 7421. */
    in item onboardObservation : ODDOnboardObservationEventPayload;
  }
  port def ODDExternalWorldObservationEventOut {
    doc /* Output port supplying external world and map-zone payloads over mw::com 7422. */
    out item worldObservation : ODDExternalWorldObservationEventPayload;
  }
  port def ODDExternalWorldObservationEventIn {
    doc /* Input port receiving external world and map-zone payloads over mw::com 7422. */
    in item worldObservation : ODDExternalWorldObservationEventPayload;
  }
  port def ODDSupervisedSampleOut {
    doc /* In-process output port handing supervised COD samples from ingress to compliance engine. */
    out item supervisedSample : ODDSupervisedCODSample;
  }
  port def ODDSupervisedSampleIn {
    doc /* In-process input port receiving supervised COD samples into the compliance engine. */
    in item supervisedSample : ODDSupervisedCODSample;
  }
  port def ODDComplianceAssessmentEventOut {
    doc /* In-process output port handing compliance assessments to gate and status modules. */
    out item complianceAssessment : ODDComplianceAssessment;
  }
  port def ODDComplianceAssessmentEventIn {
    doc /* In-process input port receiving compliance assessments from the compliance engine. */
    in item complianceAssessment : ODDComplianceAssessment;
  }
  port def ODDActivationRequestEventOut {
    doc /* Output port supplying driver highway assistance activation requests over mw::com 7425. */
    out item activationRequest : ODDActivationRequestEventPayload;
  }
  port def ODDActivationRequestEventIn {
    doc /* Input port receiving driver highway assistance activation requests over mw::com 7425. */
    in item activationRequest : ODDActivationRequestEventPayload;
  }
  port def ODDEngagementGateEventOut {
    doc /* Output port publishing engagement gates and disengagement triggers over mw::com 7423. */
    out item engagementGate : ODDEngagementGateEventPayload;
  }
  port def ODDEngagementGateEventIn {
    doc /* Input port receiving engagement gates and disengagement triggers over mw::com 7423. */
    in item engagementGate : ODDEngagementGateEventPayload;
  }
  port def ODDGateEventOut {
    doc /* In-process output port handing gate decision events to the status publisher module. */
    out item gateEvent : ODDGateDecisionEvent;
  }
  port def ODDGateEventIn {
    doc /* In-process input port receiving gate decision events inside the status publisher module. */
    in item gateEvent : ODDGateDecisionEvent;
  }
  port def ODDStatusNotificationEventOut {
    doc /* Output port publishing ODD status notifications over mw::com 7424, gatewayd, and SOME/IP 0x4df4. */
    out item statusNotification : ODDStatusNotificationEventPayload;
  }
  port def ODDStatusNotificationEventIn {
    doc /* Input port receiving ODD status notifications along the Eclipse S-CORE and AAOS SDV path. */
    in item statusNotification : ODDStatusNotificationEventPayload;
  }

  /* ───────────── Five plain SysML v2 software elements carrying phase 7 logical elements ───────────── */

  part def ODDRulesetAndIdentityService {
    doc /*
     * Carries oddRulesetAuthority of phase 7 (REQ-ODD-001, REQ-ODD-013). This
     * standalone Eclipse S-CORE C++ startup service starts first under the
     * Launch Manager before the monitor process launches. It loads all highway
     * ODD bounds offline and exclusively from one generated-on-the-fly ASAM
     * OpenODD 1.0.0 JSON file (highway_corridor.openodd.json). A System 2
     * exporter generates that file from the pinned SysML v2 API or serialized
     * model export (ADR 0011), never committed to git. This service embeds
     * zero hard-coded bound overrides and needs no YAML parser. First, it
     * computes the SHA-256 digest of highway_corridor.openodd.json and writes
     * odd_run_identity.json with commit, diff, and launch settings. Then it
     * publishes active bounds on mw::com 7420 and re-publishes them at 1 Hz
     * for late subscribers. It takes zero downstream input.
     */
    port rulesetBoundsOut : ODDRulesetBoundsEventOut;
  }

  part def ODDObservationIngressModule {
    doc /*
     * Carries oddObservationSupervisor of phase 7 (REQ-ODD-002, REQ-ODD-005,
     * REQ-ODD-007). This C++ module inside the monitor process subscribes to
     * two distinct mw::com ingress events. Onboard vehicle observations arrive
     * on mw::com 7421 with egoSpeed typed by COVESA VSS Vehicle_Speed. External
     * world and map-zone telemetry arrives separately on mw::com 7422 (non-VSS).
     * Keeping two separate ports preserves the observability boundary between
     * onboard sensing and external feeds (gapODDObservabilityOracleVsOnboard).
     * It reads the freshness limit from mw::com 7420 and checks validity,
     * perception health, known values, and 0 ms to 200 ms freshness. It then
     * hands supervised samples to ODDComplianceEngineModule.
     */
    port onboardObservationIn : ODDOnboardObservationEventIn;
    port externalWorldObservationIn : ODDExternalWorldObservationEventIn;
    port rulesetBoundsIn : ODDRulesetBoundsEventIn;
    port supervisedSampleOut : ODDSupervisedSampleOut;
  }

  part def ODDComplianceEngineModule {
    doc /*
     * Carries oddComplianceEvaluator of phase 7 (REQ-ODD-002, REQ-ODD-005,
     * REQ-ODD-007, REQ-ODD-010). This C++ module inside the monitor process
     * starts every run in unknownFailClosed through startup warm-up. It
     * evaluates each supervised sample against all loaded restrictive bounds
     * within 100 ms of simulation time. It enters outOfODD on any bound
     * violation and unknownFailClosed on any invalid sample or stream silence
     * past 200 ms of simulation time. It restores inODD or boundaryWarning
     * only after 3.0 s to 3.5 s of continuous fresh valid in-ODD samples,
     * resetting on any interruption. It outputs assessments only to the gate
     * and status publisher modules.
     */
    port rulesetBoundsIn : ODDRulesetBoundsEventIn;
    port supervisedSampleIn : ODDSupervisedSampleIn;
    port complianceAssessmentOut : ODDComplianceAssessmentEventOut;
  }

  part def ODDEngagementGateModule {
    doc /*
     * Carries oddEngagementGate of phase 7 (REQ-ODD-003 to REQ-ODD-007,
     * REQ-ODD-011) and participates in REQ-ODD-009. This C++ module subscribes
     * to driver activation requests on mw::com 7425 and takes compliance
     * assessments in-process. It tracks active highway assistance state and
     * holds the post-disengagement latch requiring a new driver request
     * strictly after eligibility returns. It publishes permit, inhibit, and
     * controlledDisengage gates exclusively on mw::com 7423 toward the
     * INC-DRIVING-002 candidate. It sends gate decision events in-process to
     * ODDStatusPublisherModule and feeds zero upstream module. Zero port or
     * command reaches independent emergency braking (REQ-ODD-012).
     */
    port activationRequestIn : ODDActivationRequestEventIn;
    port complianceAssessmentIn : ODDComplianceAssessmentEventIn;
    port engagementGateOut : ODDEngagementGateEventOut;
    port gateEventOut : ODDGateEventOut;
  }

  part def ODDStatusPublisherModule {
    doc /*
     * Carries oddStatusPublisher of phase 7 (REQ-ODD-008) and participates in
     * REQ-ODD-009. This C++ module takes compliance assessments and gate
     * decision events in-process and feeds zero upstream module. After any
     * compliance state change or inhibition event, it publishes state, cause,
     * issue time, and sequence count on mw::com 7424 within 200 ms. That
     * dedicated channel runs through gatewayd and someipd onto SOME/IP 0x4df4
     * (TCP 30514) toward AAOS SDV, separate from collision warning 0x4df1 (TCP
     * 30511) (gapODDHmiPresentationBoundaryOpen).
     */
    port complianceAssessmentIn : ODDComplianceAssessmentEventIn;
    port gateEventIn : ODDGateEventIn;
    port statusNotificationOut : ODDStatusNotificationEventOut;
  }

  /* ───────────── Monitor process and System 1 realization root (ADR 0028) ───────────── */

  part def ODDComplianceMonitorSCOREApplication {
    doc /*
     * Single deterministic Eclipse S-CORE C++ monitor process running on the
     * central computer main-side OS beside the INC-DRIVING-002 candidate. It
     * links Eclipse S-CORE mw::com with zero ROS 2 dependency and zero edits
     * to VisionPilot internal logic. Launch Manager starts it strictly after
     * ODDRulesetAndIdentityService records odd_run_identity.json and begins
     * 1 Hz publication on mw::com 7420. Inside, four modules execute in one
     * acyclic one-way chain from observation ingress through compliance
     * evaluation to engagement gating and status publication.
     */
    port rulesetBoundsIn : ODDRulesetBoundsEventIn;
    port onboardObservationIn : ODDOnboardObservationEventIn;
    port externalWorldObservationIn : ODDExternalWorldObservationEventIn;
    port activationRequestIn : ODDActivationRequestEventIn;
    port engagementGateOut : ODDEngagementGateEventOut;
    port statusNotificationOut : ODDStatusNotificationEventOut;

    part oddObservationIngress : ODDObservationIngressModule;
    part oddComplianceEngine : ODDComplianceEngineModule;
    part oddEngagementGateModule : ODDEngagementGateModule;
    part oddStatusPublisherModule : ODDStatusPublisherModule;

    bind onboardObservationIn = oddObservationIngress.onboardObservationIn;
    bind externalWorldObservationIn = oddObservationIngress.externalWorldObservationIn;
    bind activationRequestIn = oddEngagementGateModule.activationRequestIn;
    bind engagementGateOut = oddEngagementGateModule.engagementGateOut;
    bind statusNotificationOut = oddStatusPublisherModule.statusNotificationOut;

    connection rulesetBoundsToIngress
      connect rulesetBoundsIn to oddObservationIngress.rulesetBoundsIn;
    connection rulesetBoundsToEngine
      connect rulesetBoundsIn to oddComplianceEngine.rulesetBoundsIn;
    connection supervisedSampleHandOff
      connect oddObservationIngress.supervisedSampleOut to oddComplianceEngine.supervisedSampleIn;
    connection complianceAssessmentToGateHandOff
      connect oddComplianceEngine.complianceAssessmentOut to oddEngagementGateModule.complianceAssessmentIn;
    connection complianceAssessmentToStatusHandOff
      connect oddComplianceEngine.complianceAssessmentOut to oddStatusPublisherModule.complianceAssessmentIn;
    connection gateEventToStatusHandOff
      connect oddEngagementGateModule.gateEventOut to oddStatusPublisherModule.gateEventIn;
  }

  #PhysicalSoftwareRealization part def ODDComplianceMonitorSoftwareRealization :> ODDComplianceMonitorSystem {
    doc /*
     * System 1 software realization of the runtime ODD monitor, anchored under
     * PhysicalSoftwareRealization (ADR 0028). It keeps the phase 0 system
     * boundary unchanged: only ODDRulesetAndIdentityService and
     * ODDComplianceMonitorSCOREApplication sit inside. Onboard observations
     * (7421), external world observations (7422), and activation requests
     * (7425) enter on separate mw::com events. Engagement gates leave on
     * mw::com 7423 toward the INC-DRIVING-002 candidate, and status
     * notifications leave on mw::com 7424 toward gatewayd. Zero port or
     * connection touches the independent emergency braking path (REQ-ODD-012).
     */
    port onboardObservationIn : ODDOnboardObservationEventIn;
    port externalWorldObservationIn : ODDExternalWorldObservationEventIn;
    port activationRequestIn : ODDActivationRequestEventIn;
    port engagementGateOut : ODDEngagementGateEventOut;
    port statusNotificationOut : ODDStatusNotificationEventOut;

    part oddRulesetAndIdentityService : ODDRulesetAndIdentityService;
    part oddComplianceMonitorApplication : ODDComplianceMonitorSCOREApplication;

    bind onboardObservationIn = oddComplianceMonitorApplication.onboardObservationIn;
    bind externalWorldObservationIn = oddComplianceMonitorApplication.externalWorldObservationIn;
    bind activationRequestIn = oddComplianceMonitorApplication.activationRequestIn;
    bind engagementGateOut = oddComplianceMonitorApplication.engagementGateOut;
    bind statusNotificationOut = oddComplianceMonitorApplication.statusNotificationOut;

    connection rulesetBoundsOverSCORECommunication
      connect oddRulesetAndIdentityService.rulesetBoundsOut to oddComplianceMonitorApplication.rulesetBoundsIn;
  }

  /* ───────────── System 1 vehicle platform and AAOS SDV context around the monitor ───────────── */

  part def ODDMonitoringCentralComputer {
    doc /*
     * Vehicle central computer hosting the runtime ODD monitor on its main
     * side beside the reused INC-DRIVING-002 Eclipse S-CORE services and under
     * its hypervisor. Its operating system and hypervisor reference the
     * generic platform-stack layers so phase 9 binds Linux and KVM cleanly. On
     * the verification bench, System 2 simulation infrastructure stands in for
     * the external vehicle and highway world feeds, and no bench host is
     * modeled here.
     */
    port onboardObservationIn : ODDOnboardObservationEventIn;
    port externalWorldObservationIn : ODDExternalWorldObservationEventIn;
    port activationRequestIn : ODDActivationRequestEventIn;
    port engagementGateOut : ODDEngagementGateEventOut;
    port statusNotificationSomeIpOut : ODDStatusNotificationEventOut;

    ref part os : OSPlatformLayer;
    ref part hypervisor : HypervisorLayer;
    part oddMonitorSoftware : ODDComplianceMonitorSoftwareRealization;
    part scoreServices : EclipseSCORE {
      doc /*
       * Reused Eclipse S-CORE runtime services sitting outside the monitor
       * boundary. Launch Manager starts ODDRulesetAndIdentityService before
       * ODDComplianceMonitorSCOREApplication. gatewayd and someipd bridge
       * mw::com 7424 to SOME/IP service 0x4df4 on TCP 30514, separate from
       * collision warning 0x4df1 on TCP 30511. They carry no logical element.
       */
      part launchManager {
        doc /*
         * Eclipse S-CORE Lifecycle Launch Manager starting the ruleset and
         * identity service first so odd_run_identity.json exists before the
         * monitor process subscribes to observation inputs.
         */
      }
      part gatewayd {
        doc /*
         * Eclipse S-CORE SOME/IP gateway daemon subscribing to mw::com 7424
         * (de4sdv/odd_monitor/status_notification) and sending serialized
         * status payloads to someipd over gateway IPC.
         */
        port statusNotificationIn : ODDStatusNotificationEventIn;
        port statusNotificationOut : ODDStatusNotificationEventOut;
      }
      part someipd {
        doc /*
         * Eclipse S-CORE SOME/IP daemon offering service 0x4df4 (instance
         * 0x0001, event 0x8001, eventgroup 0x0001, TCP 30514) to SDV Core VM.
         * It stays separate from collision warning 0x4df1 (TCP 30511).
         */
        port statusNotificationIn : ODDStatusNotificationEventIn;
        port statusNotificationOut : ODDStatusNotificationEventOut;
      }
    }

    bind onboardObservationIn = oddMonitorSoftware.onboardObservationIn;
    bind externalWorldObservationIn = oddMonitorSoftware.externalWorldObservationIn;
    bind activationRequestIn = oddMonitorSoftware.activationRequestIn;
    bind engagementGateOut = oddMonitorSoftware.engagementGateOut;
    bind statusNotificationSomeIpOut = scoreServices.someipd.statusNotificationOut;

    connection oddStatusOverSCORECommunication
      connect oddMonitorSoftware.statusNotificationOut to scoreServices.gatewayd.statusNotificationIn;
    connection oddStatusOverGatewayIPC
      connect scoreServices.gatewayd.statusNotificationOut to scoreServices.someipd.statusNotificationIn;
  }

  part def ODDMonitoringSDVCoreGuest {
    doc /*
     * System 1 AAOS SDV Core VM running under the central computer's
     * hypervisor outside the monitor boundary. Its SOME/IP interop receives
     * service 0x4df4 (TCP 30514) from someipd and maps each event onto the
     * dedicated Data Tunnel topic de4sdv.odd.v1.MonitorStatusNotification
     * (service unit de4sdv-odd-monitor-status). That topic stays distinct from
     * collision warning service 0x4df1 and de4sdv-driving-warning-request. The
     * SDV Core boundary is referenced and bound to AndroidSDVMiddleware.
     */
    port statusSomeIpIn : ODDStatusNotificationEventIn;
    port statusTopicOut : ODDStatusNotificationEventOut;
    part os : AndroidHLOS;
    part sdvMiddleware : AndroidSDVMiddleware;
    ref part sdvCore : SDVCoreBoundary;

    bind sdvCore = sdvMiddleware;
    bind statusSomeIpIn = sdvCore.someIp.someIpPort;
    connection oddStatusTopicPublishedByBroker
      connect sdvCore.someIp.topicPublishOut to sdvCore.dataTunnel.topicPublishPort;
    bind statusTopicOut = sdvCore.dataTunnel.topicSubscribePort;
  }

  part def ODDStatusPresentationApplication :> ODDStatusPresentation {
    doc /*
     * System 1 Android IVI presentation application outside the monitor
     * boundary. It subscribes through SDV Gateway to
     * de4sdv.odd.v1.MonitorStatusNotification (de4sdv-odd-monitor-status) and
     * displays ODD availability, pre-activation inhibition reason, and runtime
     * exit cause to the driver. It stays separate from the independent AEBS
     * collision warning UI and sends zero feedback back to the monitor
     * (gapODDHmiPresentationBoundaryOpen, GAP-ODD-002).
     */
    port statusNotificationIn : ODDStatusNotificationEventIn;
  }

  part def ODDMonitoringIVIGuest {
    doc /*
     * System 1 AAOS SDV IVI VM running under the central computer's hypervisor
     * outside the monitor boundary. Its SDV Gateway receives the ODD status
     * Data Tunnel topic from the SDV Core VM and supplies it one-way to
     * ODDStatusPresentationApplication. It sends nothing back to the monitor
     * or to the driver-assistance candidate.
     */
    port statusTopicIn : ODDStatusNotificationEventIn;
    part os : AndroidHLOS;
    part sdvGateway : SDVGatewayOnIVIBoundary;
    part oddStatusPresentation : ODDStatusPresentationApplication;

    bind statusTopicIn = sdvGateway.dataTunnelPort;
    connection oddStatusThroughSDVGateway
      connect sdvGateway.clientPort to oddStatusPresentation.statusNotificationIn;
  }

  part def ODDMonitoringPhysicalSystem {
    doc /*
     * System 1 physical realization context on the vehicle central computer
     * and its two AAOS SDV guests (SDV Core VM and IVI VM). It hosts
     * ODDComplianceMonitorSoftwareRealization on the main side beside Eclipse
     * S-CORE services. It carries ODD status notifications strictly one-way
     * across SOME/IP 0x4df4 and Data Tunnel to IVI presentation. Zero port or
     * connection touches independent emergency braking. System 2 simulation
     * hosts, weather injectors, and evaluators stay outside this definition.
     */
    part centralComputer : ODDMonitoringCentralComputer;
    part oddSDVCoreGuest : ODDMonitoringSDVCoreGuest;
    part oddIVIGuest : ODDMonitoringIVIGuest;

    interface oddSDVCoreGuestUnderHypervisor : OSHypervisorInterface
      connect oddSDVCoreGuest.os.hypervisorPort to centralComputer.hypervisor.guestPort;
    interface oddIVIGuestUnderHypervisor : OSHypervisorInterface
      connect oddIVIGuest.os.hypervisorPort to centralComputer.hypervisor.guestPort;

    connection oddStatusOverSOMEIPAcrossHypervisor
      connect centralComputer.statusNotificationSomeIpOut to oddSDVCoreGuest.statusSomeIpIn {
      doc /* ODD status notifications crossing from someipd to SDV Core VM on SOME/IP 0x4df4 (TCP 30514). */
    }
    connection oddStatusTopicOverDataTunnelAcrossVMs
      connect oddSDVCoreGuest.statusTopicOut to oddIVIGuest.statusTopicIn {
      doc /* Dedicated Data Tunnel topic de4sdv.odd.v1.MonitorStatusNotification crossing from SDV Core VM to IVI VM. */
    }
  }

  part oddMonitoringPhysicalSystem : ODDMonitoringPhysicalSystem {
    doc /*
     * The physical realization context as phase 8 views draw it: one usage of
     * ODDMonitoringPhysicalSystem, bound to nothing.
     */
  }

  /* ───────────── Logical-to-physical allocations (allocatedTo) ───────────── */

  allocation rulesetAuthorityToRulesetService
    allocate ODDComplianceMonitorLogicalSystem::oddRulesetAuthority
    to oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddRulesetAndIdentityService;
  allocation observationSupervisorToIngressModule
    allocate ODDComplianceMonitorLogicalSystem::oddObservationSupervisor
    to oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddObservationIngress;
  allocation complianceEvaluatorToEngineModule
    allocate ODDComplianceMonitorLogicalSystem::oddComplianceEvaluator
    to oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddComplianceEngine;
  allocation engagementGateToGateModule
    allocate ODDComplianceMonitorLogicalSystem::oddEngagementGate
    to oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddEngagementGateModule;
  allocation statusPublisherToPublisherModule
    allocate ODDComplianceMonitorLogicalSystem::oddStatusPublisher
    to oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddStatusPublisherModule;

  /* ───────────── Phase 5 path and isolation requirements carried by Phase 8 ───────────── */

  dependency engagementGateCarriesSCOREPath
    from ODDEngagementGateModule to reqExchangeODDMonitorOutputsOverEclipseSCORE;
  dependency statusPublisherCarriesSCOREPath
    from ODDStatusPublisherModule to reqExchangeODDMonitorOutputsOverEclipseSCORE;
  dependency monitorRealizationCarriesAEBSIndependence
    from ODDComplianceMonitorSoftwareRealization to reqIssueZeroCommandsToIndependentEmergencyBrakingPath;

  /* ───────────── System-to-software signal mappings (phase 8 exit rule) ───────────── */

  allocation oddRulesetBoundsMapping : SystemToSoftwareSignalMappingCandidate
    allocate ODDComplianceMonitorLogicalSystem::oddRulesetAuthority
    to oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddRulesetAndIdentityService.rulesetBoundsOut {
    item <'MAP-ODD-RULESET-BOUNDS'> oddRulesetBoundsMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Startup projected ODD ruleset bounds and artifact digest published on
       * mw::com 7420 by ODDRulesetAndIdentityService before the first COD
       * sample. Configuration and digest metadata, not a vehicle signal.
       */
      attribute :>> semanticSource = "deterministic SysML-projected highway ODD bounds and SHA-256 digest of the single ASAM OpenODD 1.0.0 JSON file highway_corridor.openodd.json recorded in odd_run_identity.json; configuration metadata, no vehicle signal";
      attribute :>> softwareContractArtifact = "in: single generated-on-the-fly ASAM OpenODD 1.0.0 JSON file highway_corridor.openodd.json (never committed to git); out: mw::com event de4sdv/odd_monitor/ruleset_bounds (service ID 7420) and startup identity record file odd_run_identity.json, candidate";
      attribute :>> softwareContractMessage = "ODDRulesetBoundsPayload, published at startup and re-published at 1 Hz while active so late-subscribing monitor processes receive bounds deterministically, candidate";
      attribute :>> softwareContractField = "allowedRoadwayClasses, allowedLaneMarkingStates, allowedZoneStatuses, allowedPrecipitations, allowedIlluminations, requiredPerceptionHealth, minVisibilityRange, maxEgoSpeed, freshnessCeiling, recoveryWindowMinimum, recoveryWindowMaximum, openOddArtifactName, openOddSha256";
      attribute :>> dataTypeAndUnit = "enumerated sets matching DE4SDV_OperationalDomain; visibility in m; ego speed ceiling in km/h; durations in ms; artifact name and hexadecimal SHA-256 string";
      attribute :>> timingQualityAndState = "published at startup before first COD sample and re-published at 1 Hz while active (mw::com has no transient-local durability); Launch Manager starts ODDRulesetAndIdentityService first; monitor stays in unknownFailClosed until valid bounds arrive";
      attribute :>> transformationRule = "direct deterministic projection from the pinned SysML v2 API or serialized model export (ADR 0011) to one ASAM OpenODD 1.0.0 JSON file (highway_corridor.openodd.json) generated at build or run time, never committed to git, with zero redundant YAML and zero hard-coded overrides";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "build the deterministic SysML-to-OpenODD JSON exporter (reading the pinned SysML v2 API or serialized model export per ADR 0011) plus offline startup loader, then verify REQ-ODD-001 and REQ-ODD-013 in phase 10";
      attribute :>> evidenceOrGap = "no runtime evidence of record; framing gap gapODDOpenODDProjectionContractOpen";
    }
  }

  allocation oddOnboardObservationMapping : SystemToSoftwareSignalMappingCandidate
    allocate ODDComplianceMonitorLogicalSystem::oddObservationSupervisor
    to oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddObservationIngress.onboardObservationIn {
    item <'MAP-ODD-ONBOARD-OBSERVATION'> oddOnboardObservationMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Onboard operating observations entering ODDObservationIngressModule on
       * mw::com 7421. COVESA VSS Vehicle_Speed types egoSpeed at the port;
       * lane-marking perception state, perception health, and freshness
       * metadata are non-VSS fields.
       */
      attribute :>> semanticSource = "onboard subject-vehicle operating observation: egoSpeed typed at the port by COVESA VSS Vehicle_Speed (Vehicle.Speed, km/h), paired with onboard laneMarkingState, perceptionHealth, simulation sampleTime, and sampleValid (perception and freshness metadata, no vehicle signal)";
      attribute :>> softwareContractArtifact = "in: mw::com event de4sdv/odd_monitor/onboard_observation (service ID 7421) subscribed by ODDObservationIngressModule, candidate";
      attribute :>> softwareContractMessage = "ODDOnboardObservationEventPayload, one sample per simulation camera or sensing tick, candidate";
      attribute :>> softwareContractField = "egoSpeed (Vehicle_Speed), laneMarkingState, perceptionHealth, sampleTime, sampleValid";
      attribute :>> dataTypeAndUnit = "egoSpeed : Vehicle_Speed [km/h]; laneMarkingState : LaneMarkingState; perceptionHealth : PerceptionInputHealth; sampleTime in simulation seconds; sampleValid boolean";
      attribute :>> timingQualityAndState = "nominal 10 Hz (0.10 s sample period, every second 0.05 s simulation step); freshness window 0 ms to 200 ms of simulation time from sampleTime; silence past 200 ms flags streamSilent";
      attribute :>> transformationRule = "bench simulator velocity converts m/s to km/h by multiplying by 3.6; laneMarkingState and perceptionHealth preserve source classifications unchanged; invalid or non-finite values set sampleValid false";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement onboard observation publisher seam and ingress subscriber, then verify REQ-ODD-002, REQ-ODD-005, and REQ-ODD-007 in phase 10";
      attribute :>> evidenceOrGap = "no runtime evidence of record; probe P1 (odd-p1-20261205T224415Z) confirmed 10 Hz server camera cadence and silence expiry; framing gaps gapODDObservabilityOracleVsOnboard and gapODDCameraPathLossCarryover";
    }
  }

  allocation oddExternalWorldObservationMapping : SystemToSoftwareSignalMappingCandidate
    allocate ODDComplianceMonitorLogicalSystem::oddObservationSupervisor
    to oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddObservationIngress.externalWorldObservationIn {
    item <'MAP-ODD-EXTERNAL-WORLD-OBSERVATION'> oddExternalWorldObservationMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * External world and map-zone telemetry entering
       * ODDObservationIngressModule on mw::com 7422, kept separate from
       * onboard observations. External environmental and geofence telemetry,
       * not an onboard vehicle signal.
       */
      attribute :>> semanticSource = "external environmental and geofenced map-zone telemetry supplying roadwayClass, zoneStatus, precipitation, visibilityRangeMeters, illumination, simulation sampleTime, and sampleValid; external world/map-zone feed (oracle-bound on bench), no onboard vehicle signal";
      attribute :>> softwareContractArtifact = "in: mw::com event de4sdv/odd_monitor/external_world_observation (service ID 7422) subscribed by ODDObservationIngressModule, candidate";
      attribute :>> softwareContractMessage = "ODDExternalWorldObservationEventPayload, one sample per simulation telemetry tick, candidate";
      attribute :>> softwareContractField = "roadwayClass, zoneStatus, precipitation, visibilityRangeMeters, illumination, sampleTime, sampleValid";
      attribute :>> dataTypeAndUnit = "DE4SDV_OperationalDomain enumerations; visibilityRangeMeters in m; sampleTime in simulation seconds; sampleValid boolean";
      attribute :>> timingQualityAndState = "nominal 10 Hz (0.10 s sample period, every second 0.05 s simulation step); freshness window 0 ms to 200 ms of simulation time; any unknown class or silence past 200 ms forces unknownFailClosed";
      attribute :>> transformationRule = "maps external corridor geometry and simulator weather state into coarse DE4SDV_OperationalDomain classes without claiming onboard camera weather estimation";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement external world telemetry adapter for Town06_Opt scenarios and verify REQ-ODD-002 to REQ-ODD-007 in phase 10";
      attribute :>> evidenceOrGap = "no runtime evidence of record; probe P1 (odd-p1-20261205T224415Z) confirmed WeatherParameters readback and monotone zone transition on Town06_Opt; framing gap gapODDObservabilityOracleVsOnboard";
    }
  }

  allocation oddComplianceAssessmentMapping : SystemToSoftwareSignalMappingCandidate
    allocate ODDComplianceMonitorLogicalSystem::oddComplianceEvaluator
    to oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddComplianceEngine.complianceAssessmentOut {
    item <'MAP-ODD-COMPLIANCE-ASSESSMENT'> oddComplianceAssessmentMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * In-process compliance assessment handed from ODDComplianceEngineModule
       * to ODDEngagementGateModule and ODDStatusPublisherModule. Internal
       * monitor state, not a vehicle signal.
       */
      attribute :>> semanticSource = "internal fail-closed compliance assessment produced by ODDComplianceEngineModule: complianceState, active cause, evaluationTime, and startupRecoveryComplete; internal monitor state, no vehicle signal";
      attribute :>> softwareContractArtifact = "in-process C++ struct hand-off inside ODDComplianceMonitorSCOREApplication from ODDComplianceEngineModule to ODDEngagementGateModule and ODDStatusPublisherModule, candidate";
      attribute :>> softwareContractMessage = "ODDComplianceAssessment, one assessment per evaluation tick, candidate";
      attribute :>> softwareContractField = "complianceState, cause, evaluationTime, startupRecoveryComplete";
      attribute :>> dataTypeAndUnit = "complianceState : ODDComplianceState; cause : ODDStatusCause; evaluationTime in simulation seconds; startupRecoveryComplete boolean";
      attribute :>> timingQualityAndState = "computed within 100 ms of simulation time per supervised COD sample; recovery to inODD or boundaryWarning requires 3.0 s to 3.5 s continuous fresh valid in-ODD samples";
      attribute :>> transformationRule = "evaluates all loaded restrictive bounds conjunctively; any violation outputs outOfODD; any invalid sample, unknown value, or silence past 200 ms outputs unknownFailClosed";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "implement deterministic compliance evaluator state machine and verify REQ-ODD-002, REQ-ODD-005, REQ-ODD-007, and REQ-ODD-010 in phase 10";
      attribute :>> evidenceOrGap = "no runtime evidence of record; framing gaps gapODDCameraPathLossCarryover and gapODDFallbackMechanismOpen";
    }
  }

  allocation oddActivationRequestMapping : SystemToSoftwareSignalMappingCandidate
    allocate ODDComplianceMonitorLogicalSystem::oddEngagementGate
    to oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddEngagementGateModule.activationRequestIn {
    item <'MAP-ODD-ACTIVATION-REQUEST'> oddActivationRequestMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Driver highway assistance activation request entering
       * ODDEngagementGateModule on mw::com 7425. Driver input event, not a
       * vehicle signal.
       */
      attribute :>> semanticSource = "driver request to engage highway driving assistance on the INC-DRIVING-002 candidate with simulation request timestamp; driver input event, no vehicle signal";
      attribute :>> softwareContractArtifact = "in: mw::com event de4sdv/odd_monitor/activation_request (service ID 7425) subscribed by ODDEngagementGateModule, candidate";
      attribute :>> softwareContractMessage = "ODDActivationRequestEventPayload, event-driven on driver engagement request, candidate";
      attribute :>> softwareContractField = "requested, requestTime";
      attribute :>> dataTypeAndUnit = "requested boolean; requestTime in simulation seconds";
      attribute :>> timingQualityAndState = "triggers a permit or inhibit engagement gate within 200 ms of simulation time; post-disengagement latch requires a new request strictly after eligibility returns";
      attribute :>> transformationRule = "none on the path: request flag and simulation timestamp reach ODDEngagementGateModule unchanged";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "wire scenario activation request publisher over mw::com 7425 and verify REQ-ODD-003, REQ-ODD-004, REQ-ODD-006, and REQ-ODD-011 in phase 10";
      attribute :>> evidenceOrGap = "no runtime evidence of record; framing gap gapODDFallbackMechanismOpen";
    }
  }

  allocation oddEngagementGateMapping : SystemToSoftwareSignalMappingCandidate
    allocate ODDComplianceMonitorLogicalSystem::oddEngagementGate
    to oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddEngagementGateModule.engagementGateOut {
    item <'MAP-ODD-ENGAGEMENT-GATE'> oddEngagementGateMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Engagement permit, inhibition, and controlled disengagement command
       * leaving ODDEngagementGateModule over mw::com 7423 toward the
       * INC-DRIVING-002 candidate (REQ-ODD-009). Monitor control output, not a
       * vehicle signal.
       */
      attribute :>> semanticSource = "monitor engagement gate and controlled disengagement trigger (permit, inhibit, or controlledDisengage) with active cause, simulation issue time, and sequence count; monitor control command, no vehicle signal";
      attribute :>> softwareContractArtifact = "out: mw::com event de4sdv/odd_monitor/engagement_gate (service ID 7423) published by ODDEngagementGateModule toward the INC-DRIVING-002 driver-assistance candidate, candidate";
      attribute :>> softwareContractMessage = "ODDEngagementGateEventPayload, emitted on every activation request response and every active-run exit or observation-loss trigger, candidate";
      attribute :>> softwareContractField = "gateKind, cause, issueTime, sequenceCount";
      attribute :>> dataTypeAndUnit = "gateKind : ODDEngagementGateKind; cause : ODDStatusCause; issueTime in simulation seconds; sequenceCount unsigned integer from 1";
      attribute :>> timingQualityAndState = "pre-activation permit or inhibit within 200 ms; active-run ODD departure exit within 300 ms; invalid sample exit within 200 ms; stream silence exit in (200 ms, 400 ms] of simulation time";
      attribute :>> transformationRule = "maps compliance state, active assistance history, and post-disengagement latch into a single gate output; emits zero command toward independent emergency braking";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "add bounded mw::com 7423 gate consumer seam to the INC-DRIVING-002 candidate and verify REQ-ODD-003 to REQ-ODD-007, REQ-ODD-009, REQ-ODD-011, and REQ-ODD-012 in phase 10";
      attribute :>> evidenceOrGap = "no runtime evidence of record; framing gap gapODDFallbackMechanismOpen and realization gap GAP-ODD-001";
    }
  }

  allocation oddStatusNotificationMapping : SystemToSoftwareSignalMappingCandidate
    allocate ODDComplianceMonitorLogicalSystem::oddStatusPublisher
    to oddMonitoringPhysicalSystem.centralComputer.oddMonitorSoftware.oddComplianceMonitorApplication.oddStatusPublisherModule.statusNotificationOut {
    item <'MAP-ODD-STATUS-NOTIFICATION'> oddStatusNotificationMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * One-way ODD status notification leaving ODDStatusPublisherModule on
       * mw::com 7424 through gatewayd and someipd (SOME/IP 0x4df4, TCP 30514).
       * AAOS SDV Core Data Tunnel (de4sdv-odd-monitor-status) and IVI SDV
       * Gateway carry it to ODDStatusPresentationApplication. It stays
       * separate from collision warning 0x4df1 (TCP 30511). Monitor status
       * message, not a vehicle signal.
       */
      attribute :>> semanticSource = "driver-facing ODD compliance state and active inhibition or exit cause with simulation issue time and sequence count; monitor status notification distinct from AEBS collision warning, no vehicle signal";
      attribute :>> softwareContractArtifact = "hop 1: mw::com event de4sdv/odd_monitor/status_notification (service ID 7424) to gatewayd; hop 2: gatewayd to someipd IPC; hop 3: SOME/IP service 0x4df4 (instance 0x0001, event 0x8001, eventgroup 0x0001, TCP 30514) to SDV Core VM; hop 4: Data Tunnel topic de4sdv.odd.v1.MonitorStatusNotification (service unit de4sdv-odd-monitor-status) through SDV Gateway to ODDStatusPresentationApplication on IVI VM, candidate";
      attribute :>> softwareContractMessage = "ODDStatusNotificationEventPayload, emitted one-way on every compliance state transition or engagement inhibition event, candidate";
      attribute :>> softwareContractField = "complianceState, cause, issueTime, sequenceCount";
      attribute :>> dataTypeAndUnit = "complianceState : ODDComplianceState; cause : ODDStatusCause; issueTime in simulation seconds; sequenceCount unsigned integer from 1";
      attribute :>> timingQualityAndState = "published within 200 ms of simulation time after any compliance state transition or engagement inhibition event; strictly one-way with zero return path";
      attribute :>> transformationRule = "serializes compliance state, active cause, simulation timestamp, and sequence count unchanged across mw::com 7424, SOME/IP 0x4df4, and Data Tunnel without sharing collision warning channel 0x4df1";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "stage SOME/IP 0x4df4 broker catalog, Data Tunnel topic, and IVI ODDStatusPresentationApplication separately from 0x4df1, then verify REQ-ODD-008 and REQ-ODD-009 in phase 10";
      attribute :>> evidenceOrGap = "no runtime evidence of record; framing gap gapODDHmiPresentationBoundaryOpen and realization gap GAP-ODD-002";
    }
  }

  /* ───────────── What phase 8 places on the framing gaps and assumptions ───────────── */

  comment phase8ObservabilityBoundaryPlaced about gapODDObservabilityOracleVsOnboard
    /*
     * Placed, partially probed, open for phase 10. System 1 keeps onboard
     * vehicle observations (mw::com 7421, with egoSpeed typed by COVESA VSS
     * Vehicle_Speed) separate from external world and map-zone telemetry
     * (mw::com 7422, non-VSS). Readiness probe P1 (2026-12-05, run
     * odd-p1-20261205T224415Z on Town06_Opt with CARLA 1.0 commit 14ac3b1a50)
     * confirmed exact 0.0 WeatherParameters readback across five presets
     * (P1.b) and clean OpenDRIVE lane-marking plus monotone zone transitions
     * (P1.c). Visual review of P1.b camera stills showed that Unreal Engine
     * 5.8 dense fog leaves near-field asphalt visible and night retains bright
     * clouds. Environmental ODD inputs therefore stay explicitly bound to
     * external world and map-zone telemetry, never claimed as camera-based
     * weather or lux sensing. Bench feeds stay System 2 stand-ins with no
     * physical sensor or on-road claim.
     */

  comment phase8FallbackMechanismPlaced about gapODDFallbackMechanismOpen
    /*
     * Placed for System 1, open for phase 10 implementation and verification.
     * Pre-activation out-of-ODD or unknownFailClosed states emit an inhibit
     * gate on mw::com 7423. Active-run ODD departure or observation loss emits
     * a controlledDisengage trigger on mw::com 7423 with a post-disengagement
     * latch requiring a new driver request after eligibility returns. The
     * protected emergency braking path stays untouched (REQ-ODD-012) and full
     * lateral Minimal Risk Maneuver control stays out of scope. Consumer
     * wiring inside the INC-DRIVING-002 candidate remains open (GAP-ODD-001).
     */

  comment phase8OpenODDProjectionContractPlaced about gapODDOpenODDProjectionContractOpen
    /*
     * Placed for phase 8 artifact contract, open for phase 10 exporter and
     * verification. SysML v2 stays the single source of truth. At build or run
     * time, a deterministic System 2 exporter reads the pinned SysML v2 API or
     * serialized model export (ADR 0011). It generates one read-only ASAM
     * OpenODD 1.0.0 JSON file (highway_corridor.openodd.json), never committed
     * to git. That single JSON file serves as both the projected ASAM OpenODD
     * artifact and the runtime monitor ruleset (REQ-ODD-001, REQ-ODD-013).
     * Eclipse S-CORE needs no YAML parser and keeps zero redundant YAML copy.
     * ODDRulesetAndIdentityService loads highway_corridor.openodd.json offline
     * with zero hard-coded overrides and records its SHA-256 digest in
     * odd_run_identity.json before the first COD sample. Exporter code and
     * schema tests belong to phase 10.
     */

  comment phase8CameraPathLossCarryoverNoted about gapODDCameraPathLossCarryover
    /*
     * Informed by readiness probe P1 (2026-12-05, run odd-p1-20261205T224415Z,
     * P1.d), open for phase 10 verification. On Town06_Opt with CARLA 1.0
     * commit 14ac3b1a50, server-side 10 Hz front-camera capture produced 60 of
     * 60 clean frames with zero first-5 s loss, one deterministic initial
     * 0.15 s step then 58 of 58 exact 0.10 s steps, and silence expiry at
     * 0.250 s. That isolates GAP-DRIVING-014 startup frame loss to the S-CORE
     * client and GPU consumer side rather than server rendering. Startup
     * unknownFailClosed warm-up and fail-closed observation loss on the full
     * S-CORE stack stay open for phase 10 verification.
     */

  comment phase8HmiPresentationBoundaryPlaced about gapODDHmiPresentationBoundaryOpen
    /*
     * Placed for phase 8 path isolation, open for phase 10 guest build
     * (GAP-ODD-002). ODD status notifications travel strictly one-way over
     * mw::com 7424, gatewayd, someipd, SOME/IP service 0x4df4 (TCP 30514),
     * AAOS SDV Core Data Tunnel topic de4sdv.odd.v1.MonitorStatusNotification
     * (de4sdv-odd-monitor-status), and IVI SDV Gateway to
     * ODDStatusPresentationApplication. Every hop keeps a distinct identifier
     * from collision warning (0x4df1, TCP 30511,
     * de4sdv-driving-warning-request) and kept HMI services (0x4df2 and
     * 0x4df3, TCP 30512 and 30513).
     */

  comment phase8DeclaredBoundsProbed about asmODDDeclaredBoundsSufficientForIncrement
    /*
     * Probed on Town06_Opt by readiness probe P1 (2026-12-05, run
     * odd-p1-20261205T224415Z, CARLA 1.0 commit 14ac3b1a50 on NVIDIA RTX PRO
     * 6000). All four sub-probes completed cleanly: pure-pursuit ego control
     * tracked road 40 lane -5 within 0.8 mm cruise and 1.7 cm overspeed up to
     * 42.79 m/s with zero collisions (P1.a); mid-run WeatherParameters
     * transitions had 0.0 readback error with UE 5.8 visual limits noted
     * (P1.b); road 40 versus road 29 markings and monotone corridor zone
     * transitions read cleanly (P1.c); 10 Hz camera cadence and 0.250 s
     * silence expiry held cleanly (P1.d). Scope boundary: simulated Town06_Opt
     * feasibility only, not phase 10 verification evidence for any REQ-ODD
     * requirement.
     */

  comment phase8ProductLineAdmissionUntouched about gapODDProductLineAdmissionOpen
    /*
     * Untouched in phase 8. This realization targets one camera-only highway
     * configuration beside the INC-DRIVING-002 candidate and admits no member
     * product to the governed product-line scope under ADR 0014.
     */

  /* ───────────── Phase 8 realization gaps ───────────── */

  item <'GAP-ODD-001'> gapODDCandidateGateConsumerUnbuilt : IncrementGap {
    doc /*
     * The pinned INC-DRIVING-002 driver-assistance candidate (VisionPilot at
     * 014e0e7a with the DE4SDV S-CORE interface) does not subscribe to
     * de4sdv/odd_monitor/engagement_gate (mw::com 7423). Adding that consumer
     * seam to enforce pre-activation inhibition and controlled disengagement
     * stays open for phase 10. That seam must leave VisionPilot decision
     * modules and independent emergency braking unaltered.
     *
     * At the baseline decision: deferred to a later increment. Phase 10 ran
     * mw::com 7423 live with standalone odd_candidate_gate_consumer (0/21
     * mismatches against monitor gates). Integrating that consumer inside the
     * VisionPilot score_interface stays deferred.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-ODD-002'> gapODDStatusGuestBrokerAndAppUnbuilt : IncrementGap {
    doc /*
     * The AAOS SDV Core SOME/IP broker catalog entry for service 0x4df4 (TCP
     * 30514) and Data Tunnel topic de4sdv.odd.v1.MonitorStatusNotification
     * (de4sdv-odd-monitor-status) are unbuilt. The IVI Android application
     * ODDStatusPresentationApplication is also unbuilt and unstaged in the
     * guest images. Staging both separately from collision warning 0x4df1
     * remains open for phase 10.
     *
     * At the baseline decision: deferred to a later increment. Phase 10
     * staged 0x4df4 and de4sdv-odd-monitor-status on Enforcing sdv_core_cf
     * (21/21 accepted live subscriptions, 0x4dee to 0x4df3 unchanged) and
     * built the ODDStatusPresentationApplication APK (e6dbfa53...).
     * Installing and running the APK on sdv_ivi_cf stays deferred.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  /* ───────────── Concerns and views of phase 8 ───────────── */

  view oddMonitoringPhysicalStructureView {
    viewpoint oddPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame oddMonitorRealizationStructureConcern;
    }
    expose oddMonitoringPhysicalSystem;
    expose oddMonitoringPhysicalSystem::centralComputer;
    expose oddMonitoringPhysicalSystem::centralComputer::os;
    expose oddMonitoringPhysicalSystem::centralComputer::hypervisor;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddRulesetAndIdentityService;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddObservationIngress;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddComplianceEngine;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddEngagementGateModule;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddStatusPublisherModule;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices::launchManager;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices::gatewayd;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices::someipd;
    expose oddMonitoringPhysicalSystem::oddSDVCoreGuest;
    expose oddMonitoringPhysicalSystem::oddSDVCoreGuest::os;
    expose oddMonitoringPhysicalSystem::oddSDVCoreGuest::sdvMiddleware;
    expose oddMonitoringPhysicalSystem::oddSDVCoreGuest::sdvCore;
    expose oddMonitoringPhysicalSystem::oddIVIGuest;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::os;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::sdvGateway;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::oddStatusPresentation;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }

  concern oddMonitoringPhysicalLogicalMappingConcern : PhysicalLogicalMappingConcern {
    doc /*
     * System architects and verification engineers need each phase 7 logical
     * element allocated to the System 1 software element that carries it. They
     * need to see the startup ruleset and identity service beside the four
     * modules of the Eclipse S-CORE monitor process. An allocation assigns
     * responsibility only and makes no deployment or runtime claim.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view oddMonitoringPhysicalLogicalMappingView : MVD::MatrixView {
    viewpoint oddPhysicalLogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame oddMonitoringPhysicalLogicalMappingConcern;
    }
    view :>> rowView {
      expose ODDComplianceMonitorLogicalSystem::oddRulesetAuthority;
      expose ODDComplianceMonitorLogicalSystem::oddObservationSupervisor;
      expose ODDComplianceMonitorLogicalSystem::oddComplianceEvaluator;
      expose ODDComplianceMonitorLogicalSystem::oddEngagementGate;
      expose ODDComplianceMonitorLogicalSystem::oddStatusPublisher;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddRulesetAndIdentityService;
      expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddObservationIngress;
      expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddComplianceEngine;
      expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddEngagementGateModule;
      expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::oddComplianceMonitorApplication::oddStatusPublisherModule;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_ODDMonitoringPhysicalSoftwareRealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  view oddMonitoringPhysicalInternalExchangeView {
    doc /*
     * Physical interconnection view answering
     * oddScoreMonitorAndNotificationPathConcern:
     * - Separate onboard (mw::com 7421) and external world (mw::com 7422)
     *   observations enter ODDObservationIngressModule.
     * - ODDRulesetAndIdentityService supplies projected ruleset bounds over
     *   mw::com 7420 before the first COD sample.
     * - ODDEngagementGateModule receives driver activation requests (mw::com
     *   7425) and emits engagement gates on mw::com 7423 toward the
     *   INC-DRIVING-002 candidate with zero port toward independent emergency
     *   braking.
     * - ODDStatusPublisherModule publishes ODD status one-way on mw::com 7424
     *   through gatewayd, someipd (SOME/IP 0x4df4), SDV Core VM Data Tunnel
     *   (de4sdv-odd-monitor-status), and IVI SDV Gateway to
     *   ODDStatusPresentationApplication.
     */
    viewpoint oddPhysicalInternalExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame oddScoreMonitorAndNotificationPathConcern;
    }
    expose oddMonitoringPhysicalSystem;
    expose oddMonitoringPhysicalSystem::centralComputer;
    expose oddMonitoringPhysicalSystem::centralComputer::onboardObservationIn;
    expose oddMonitoringPhysicalSystem::centralComputer::externalWorldObservationIn;
    expose oddMonitoringPhysicalSystem::centralComputer::activationRequestIn;
    expose oddMonitoringPhysicalSystem::centralComputer::engagementGateOut;
    expose oddMonitoringPhysicalSystem::centralComputer::statusNotificationSomeIpOut;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware;
    expose oddMonitoringPhysicalSystem::centralComputer::oddMonitorSoftware::**;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices::gatewayd;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices::gatewayd::**;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices::someipd;
    expose oddMonitoringPhysicalSystem::centralComputer::scoreServices::someipd::**;
    expose oddMonitoringPhysicalSystem::centralComputer::oddStatusOverSCORECommunication;
    expose oddMonitoringPhysicalSystem::centralComputer::oddStatusOverGatewayIPC;
    expose oddMonitoringPhysicalSystem::oddSDVCoreGuest;
    expose oddMonitoringPhysicalSystem::oddSDVCoreGuest::statusSomeIpIn;
    expose oddMonitoringPhysicalSystem::oddSDVCoreGuest::statusTopicOut;
    expose oddMonitoringPhysicalSystem::oddIVIGuest;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::statusTopicIn;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::sdvGateway;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::sdvGateway::**;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::oddStatusPresentation;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::oddStatusPresentation::**;
    expose oddMonitoringPhysicalSystem::oddIVIGuest::oddStatusThroughSDVGateway;
    expose oddMonitoringPhysicalSystem::oddStatusOverSOMEIPAcrossHypervisor;
    expose oddMonitoringPhysicalSystem::oddStatusTopicOverDataTunnelAcrossVMs;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::InterfaceUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}

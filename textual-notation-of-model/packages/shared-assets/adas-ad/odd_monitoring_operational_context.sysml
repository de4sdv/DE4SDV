/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/odd/. Baseline record:
 * configuration-management/baselines/bl-odd-001-p11.md.
 * Named imports keep the framing questions in the shared view index.
 * No new run or verdict.
 *
 * DE4SDV Operational Design Domain (ODD) monitoring: Phase 2 operational
 * context, operational story and operational states.
 *
 * INC-ODD-001, phase 2: what happens in the world of the runtime ODD monitor
 * on a European divided multi-lane highway corridor. Vehicle sensing supplies
 * onboard operating observations and perception health. An external
 * environmental condition source supplies roadway, zone, weather, visibility
 * and illumination observations. The driver requests highway assistance. The
 * runtime ODD monitor evaluates those observations against the declared
 * highway corridor ODD, gates the INC-DRIVING-002 candidate over Eclipse
 * S-CORE, triggers bounded exit on envelope departure or missing observations,
 * and sends ODD status and exit cause to AAOS SDV for the driver. The
 * protected AEBS path stays outside and unaltered. CARLA, Town06_Opt, cloud
 * hosts, weather injectors, projection scripts, capture tools, recordings and
 * evaluators are System 2 and stay outside this context. No hardware sensor,
 * on-road, safety, SOTIF, compliance or product-line admission claim is made.
 */

package DE4SDV_ODDMonitoringOperationalContext {
  private import DE4SDV_OperationalContext::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_SYSMODAdapter::*;
  private import DE4SDV_ODDMonitoringFraming::ODDComplianceMonitorSystem;
  private import DE4SDV_ODDMonitoringFraming::oddHighwayAvailabilityConcern;
  private import DE4SDV_ODDMonitoringFraming::oddOperationalStateConcern;
  private import DE4SDV_DriverAssistanceFraming::DriverAssistanceSystem;
  private import DE4SDV_DriverAssistanceOperationalContext::SCORECommandAndWarningPath;
  private import DE4SDV_PlatformSoftwareOperationalContext::AAOSSDVGuestExecutionDomain;
  private import SAF_Viewpoints::*;
  private import StandardViewDefinitions::*;
  private import SysideViews::**;
  private import Views::*;

  /* ───────────────────── Phase 2: what happens in the world ───────────────────── */

  part def HighwayCorridorEnvironment :> RoadEnvironment {
    doc /*
     * European divided multi-lane highway corridor where the vehicle drives.
     * That corridor has right-hand traffic, at least two lanes per direction,
     * clear lane markings, no junctions, no vulnerable road users and a
     * geofenced authorized zone.
     */
  }

  part def EnvironmentalConditionSource {
    doc /*
     * External System 1 operational role supplying roadway class, authorized
     * zone status, precipitation, visibility range and ambient illumination
     * observations beyond onboard vehicle sensing. How onboard sensing stays
     * separate from external world feeds stays open for phases 6 to 8
     * (gapODDObservabilityOracleVsOnboard). In verification a System 2 enabler
     * stands in for it (oddMonitoringVerificationEnvironment).
     */
  }

  part def ODDStatusPresentation {
    doc /*
     * Presentation role inside the AAOS SDV guest that informs the driver of
     * ODD availability, inhibition reason and exit cause. It stays distinct
     * from the independent AEBS collision warning
     * (gapODDHmiPresentationBoundaryOpen) and sends nothing back to the
     * monitor.
     */
  }

  part def ProtectedAEBSPath {
    doc /*
     * Independent protected emergency braking application and emergency
     * command path sitting outside the ODD monitor boundary. The ODD monitor
     * neither alters nor intercepts this path
     * (oddAEBSModificationOutOfScope).
     */
  }

  /* Declarative highway ODD specification and runtime COD anchor (kernel types). */

  item def HighwayCorridorODD :> OperationalDesignDomain {
    doc /*
     * Restrictive highway Operational Design Domain (ODD) specification for
     * the INC-DRIVING-002 candidate in INC-ODD-001. Each bound covers one
     * measurable operating condition or perception-health precondition with
     * its observability source and exit strategy. Concrete numeric thresholds,
     * deadlines and recovery hysteresis rules wait for phase 5
     * (gapODDNumericBoundsAndDeadlinesOpen).
     */
    item roadwayClassBound : ODDAttributeConstraint {
      doc /*
       * Scenery roadway class bound: divided multi-lane motorway or highway
       * corridor with no junctions or off-ramps. Observability: external
       * roadway-class feed (gapODDObservabilityOracleVsOnboard). Exit
       * strategy: inhibit engagement before activation or trigger bounded
       * exit on corridor departure.
       */
    }
    item laneMarkingBound : ODDAttributeConstraint {
      doc /*
       * Scenery lane-marking bound: clear lane markings present on the active
       * lane. Observability: onboard vehicle perception stream. Exit strategy:
       * inhibit engagement or trigger bounded exit when markings degrade or
       * disappear.
       */
    }
    item authorizedZoneBound : ODDAttributeConstraint {
      doc /*
       * Scenery spatial-zone bound: vehicle operates inside the geofenced
       * authorized highway corridor. Observability: localization and map-zone
       * feed (gapODDObservabilityOracleVsOnboard). Exit strategy: warn on
       * boundary approach and inhibit or trigger bounded exit outside the
       * zone.
       */
    }
    item precipitationBound : ODDAttributeConstraint {
      doc /*
       * Environmental precipitation bound: dry or light fair-weather
       * conditions without heavy rain, snow or sleet. Observability: external
       * weather condition feed (gapODDObservabilityOracleVsOnboard). Exit
       * strategy: inhibit engagement or trigger bounded exit when
       * precipitation exceeds fair-weather bounds.
       */
    }
    item visibilityBound : ODDAttributeConstraint {
      doc /*
       * Environmental visibility bound: clear forward visibility range along
       * the highway corridor. Concrete range threshold waits for phase 5
       * (gapODDNumericBoundsAndDeadlinesOpen). Observability: external
       * environmental feed (gapODDObservabilityOracleVsOnboard). Exit
       * strategy: inhibit engagement or trigger bounded exit on low
       * visibility.
       */
    }
    item illuminationBound : ODDAttributeConstraint {
      doc /*
       * Environmental illumination bound: daylight conditions without night or
       * severe low-sun glare. Observability: external illumination condition
       * feed (gapODDObservabilityOracleVsOnboard). Exit strategy: inhibit
       * engagement or trigger bounded exit when daylight ends or glare
       * degrades vision.
       */
    }
    item egoSpeedBound : ODDAttributeConstraint {
      doc /*
       * Dynamic subject-vehicle speed bound: ego speed stays within the
       * declared highway speed ceiling. Concrete speed threshold waits for
       * phase 5 (gapODDNumericBoundsAndDeadlinesOpen). Observability: onboard
       * vehicle speed measurement. Exit strategy: inhibit engagement or
       * trigger bounded exit above the speed ceiling.
       */
    }
    item perceptionHealthPrecondition : ODDAttributeConstraint {
      doc /*
       * Internal observability precondition (not an external OD attribute):
       * perception input stream must remain valid and fresh. Startup warm-up
       * separation waits for phase 5 (gapODDCameraPathLossCarryover).
       * Observability: onboard perception health and freshness metadata. Exit
       * strategy: fail-closed inhibition or bounded exit when stale or
       * unavailable.
       */
    }
  }

  item highwayCorridorODD : HighwayCorridorODD;

  item highwayCurrentOperationalDomain : CurrentOperationalDomain {
    doc /*
     * Runtime Current Operational Domain (COD) observed along the European
     * divided highway corridor for evaluation against highwayCorridorODD.
     * Concrete ISQ-typed attributes enter in phase 6 and signal typing starts
     * in phase 8.
     */
  }

  /* Phase 2 operational boundary items (untyped; ISQ starts in phase 6, VSS in phase 8). */

  item def OnboardOperatingObservation {
    doc /*
     * Onboard operating observation from the subject vehicle covering ego
     * speed, lane-marking perception state and perception input health with
     * freshness metadata. Kept untyped in phase 2.
     */
  }

  item def ExternalWorldObservation {
    doc /*
     * External operating-condition observation covering roadway class,
     * authorized zone status, precipitation, visibility range and ambient
     * illumination (gapODDObservabilityOracleVsOnboard). Kept untyped in
     * phase 2.
     */
  }

  item def AssistanceActivationRequest {
    doc /*
     * Driver request to engage highway driving assistance on the candidate
     * application. Kept untyped in phase 2.
     */
  }

  item def EngagementGateCommand {
    doc /*
     * Engagement enable or inhibition gate and bounded runtime exit or
     * disengagement trigger from the ODD monitor to the driver-assistance
     * candidate (gapODDFallbackMechanismOpen). Kept untyped in phase 2.
     */
  }

  item def ODDStatusNotificationRequest {
    doc /*
     * ODD availability state, activation inhibition reason and runtime exit
     * cause sent toward the AAOS SDV guest
     * (gapODDHmiPresentationBoundaryOpen). Kept untyped in phase 2.
     */
  }

  item def DriverODDNotification {
    doc /*
     * Driver-facing ODD availability, inhibition reason and exit cause
     * presented by the AAOS SDV guest, distinct from the independent AEBS
     * collision warning. Kept untyped in phase 2.
     */
  }

  part oddMonitoringOperationalContext : SystemContext {
    doc /*
     * Operational context of the candidate runtime ODD compliance monitor.
     * Inside the system of interest sit COD evaluation, freshness supervision
     * and fail-closed state tracking. Engagement gating, fallback triggering
     * and exit-cause reporting also sit inside. The monitor stays a black box
     * until the architecture phases. Outside sit System 1 roles only: the
     * highway corridor, external environmental source, subject vehicle and
     * INC-DRIVING-002 driver-assistance application. The Eclipse S-CORE path,
     * AAOS SDV guest with ODD status presentation, independent protected AEBS
     * path and driver also sit outside. System 2 enablers stay in
     * oddMonitoringVerificationEnvironment. This is the operational
     * environment, not a deployment decomposition.
     */
    part oddComplianceMonitor : ODDComplianceMonitorSystem :>> systemOfInterest;
    part highwayCorridor : HighwayCorridorEnvironment {
      doc /*
       * Physical highway corridor where the vehicle drives and where scenery,
       * weather, visibility and illumination conditions evolve.
       */
    }
    part environmentalConditionSource : EnvironmentalConditionSource {
      doc /*
       * External operational role supplying roadway class, authorized zone,
       * precipitation, visibility and illumination observations beyond onboard
       * sensing.
       */
    }
    part subjectVehicle : SubjectVehicle {
      doc /*
       * Vehicle carrying the driver-assistance candidate and ODD monitor: its
       * sensing supplies ego speed, lane-marking state and perception health,
       * and its actuation follows gated driving behavior.
       */
    }
    part driverAssistanceApplication : DriverAssistanceSystem {
      doc /*
       * INC-DRIVING-002 camera-only driver-assistance candidate whose
       * engagement is gated by the ODD monitor and which responds to bounded
       * exit triggers (asmODDBuildsOnDrivingBaseline).
       */
    }
    part scorePath : SCORECommandAndWarningPath {
      doc /*
       * Eclipse S-CORE path carrying engagement gates, bounded exit triggers
       * and ODD status notification requests beside the candidate application.
       */
    }
    part aaosSDVGuest : AAOSSDVGuestExecutionDomain {
      doc /*
       * AAOS SDV guest hosting ODD status presentation to the driver, kept
       * distinct from the independent AEBS collision warning.
       */
      part oddStatusPresentation : ODDStatusPresentation;
    }
    part protectedAEBSPath : ProtectedAEBSPath {
      doc /*
       * Independent protected AEBS emergency braking path outside the ODD
       * monitor boundary; receives no command from the ODD monitor.
       */
    }
    part driver : Driver {
      doc /*
       * Human driver who requests highway assistance engagement and receives
       * ODD availability, inhibition reason and exit cause notifications.
       * Driver attention monitoring and override ergonomics stay out of scope.
       */
    }
  }

  /* Operational behavior: boundary observations and activation requests enter; gates and ODD notifications leave; protected AEBS stays untouched. */
  action def ODDMonitoringOperation {
    doc /*
     * Operational cycle on the highway corridor. Subject-vehicle sensing
     * supplies onboard observations while the external environmental source
     * supplies world conditions and the driver requests highway assistance.
     * The ODD monitor evaluates those inputs fail-closed and sends engagement
     * gates or bounded exit triggers over Eclipse S-CORE. It also sends ODD
     * status and exit cause over Eclipse S-CORE to AAOS SDV for the driver. No
     * flow enters or alters the protected AEBS path.
     */
    action senseVehicleAndPerception {
      doc /*
       * Subject vehicle: senses ego speed, lane-marking state and perception
       * input health with freshness metadata.
       */
      out onboardObservation : OnboardOperatingObservation;
    }

    action observeExternalConditions {
      doc /*
       * External environmental condition source: supplies roadway class,
       * authorized zone status, precipitation, visibility range and ambient
       * illumination.
       */
      out worldObservation : ExternalWorldObservation;
    }

    action requestHighwayAssistance {
      doc /*
       * Driver: requests engagement of highway driving assistance on the
       * corridor.
       */
      out activationRequest : AssistanceActivationRequest;
    }

    action evaluateOperatingEnvelope {
      doc /*
       * Runtime ODD monitor: evaluates onboard and external observations
       * fail-closed against the highway ODD. It outputs engagement gates or
       * bounded exit triggers and requests driver ODD notifications.
       */
      in onboardObservation : OnboardOperatingObservation;
      in worldObservation : ExternalWorldObservation;
      in activationRequest : AssistanceActivationRequest;
      out gateCommand : EngagementGateCommand;
      out statusRequest : ODDStatusNotificationRequest;
    }

    flow from senseVehicleAndPerception.onboardObservation to evaluateOperatingEnvelope.onboardObservation;
    flow from observeExternalConditions.worldObservation to evaluateOperatingEnvelope.worldObservation;
    flow from requestHighwayAssistance.activationRequest to evaluateOperatingEnvelope.activationRequest;

    action carryODDExchangesOverSCORE {
      doc /*
       * Eclipse S-CORE path: carries the engagement gate or exit trigger to
       * the driver-assistance candidate and the status request to AAOS SDV.
       */
      in gateCommand : EngagementGateCommand;
      in statusRequest : ODDStatusNotificationRequest;
      out carriedGateCommand : EngagementGateCommand;
      out carriedStatusRequest : ODDStatusNotificationRequest;
    }

    flow from evaluateOperatingEnvelope.gateCommand to carryODDExchangesOverSCORE.gateCommand;
    flow from evaluateOperatingEnvelope.statusRequest to carryODDExchangesOverSCORE.statusRequest;
    first evaluateOperatingEnvelope then carryODDExchangesOverSCORE;

    action gateDriverAssistance {
      doc /*
       * Driver-assistance application: engages only when enabled and executes
       * bounded exit or disengagement when commanded. The protected AEBS path
       * stays independent and unaltered.
       */
      in gateCommand : EngagementGateCommand;
    }

    flow from carryODDExchangesOverSCORE.carriedGateCommand to gateDriverAssistance.gateCommand;
    first carryODDExchangesOverSCORE then gateDriverAssistance;

    action presentODDStatus {
      doc /*
       * AAOS SDV guest: presents ODD availability, inhibition reason and exit
       * cause to the driver, distinct from the AEBS collision warning.
       */
      in statusRequest : ODDStatusNotificationRequest;
      out driverNotification : DriverODDNotification;
    }

    flow from carryODDExchangesOverSCORE.carriedStatusRequest to presentODDStatus.statusRequest;
    first carryODDExchangesOverSCORE then presentODDStatus;

    action receiveODDNotification {
      doc /*
       * Driver: receives ODD status, inhibition reason and exit cause; no
       * driver-monitoring feedback flows back to the ODD monitor.
       */
      in driverNotification : DriverODDNotification;
    }

    flow from presentODDStatus.driverNotification to receiveODDNotification.driverNotification;
    first presentODDStatus then receiveODDNotification;
  }

  action oddMonitoringOperation : ODDMonitoringOperation;

  /* Solution-independent highway operational states (SAF Operational Domain). */
  state def HighwayOperationalStates {
    doc /*
     * Solution-independent operational states of highway driving assistance
     * relative to the declared highway corridor envelope. Each state defines
     * which operational processes highway operation permits and which
     * operational states can follow an operating-condition change. Internal
     * system modes and fail-closed monitor state machines belong to phase 6.
     */
    state insideDeclaredEnvelope {
      doc /*
       * All declared highway corridor and operating conditions hold and
       * observations are valid. Permitted processes: pre-activation
       * engagement, nominal highway assistance. Resulting states: stays
       * insideDeclaredEnvelope, or enters approachingEnvelopeBoundary,
       * outsideDeclaredEnvelope or operatingConditionsUnobserved.
       */
    }
    state approachingEnvelopeBoundary {
      doc /*
       * Highway operating conditions hold while roadway, zone, weather,
       * visibility, illumination or speed approaches a declared limit.
       * Permitted processes: highway assistance with boundary awareness,
       * planned driver disengagement. Resulting states: returns to
       * insideDeclaredEnvelope, or enters outsideDeclaredEnvelope or
       * operatingConditionsUnobserved.
       */
    }
    state outsideDeclaredEnvelope {
      doc /*
       * One or more declared highway corridor or operating conditions do not
       * hold. Permitted processes: engagement inhibition, bounded exit
       * transition with driver notification when active, manual driving.
       * Resulting states: stays outsideDeclaredEnvelope, enters
       * operatingConditionsUnobserved, or returns to insideDeclaredEnvelope
       * after stable recovery.
       */
    }
    state operatingConditionsUnobserved {
      doc /*
       * Required operating-condition or perception-health observations are
       * stale or unavailable, so envelope satisfaction cannot be established.
       * Permitted processes: engagement inhibition, bounded fail-closed exit
       * with driver notification when active, manual driving. Resulting
       * states: enters insideDeclaredEnvelope or outsideDeclaredEnvelope once
       * valid observations resume.
       */
    }
    transition first insideDeclaredEnvelope then approachingEnvelopeBoundary;   // operating condition nears a declared corridor or environmental limit
    transition first insideDeclaredEnvelope then outsideDeclaredEnvelope;       // one or more declared highway conditions leave the envelope
    transition first insideDeclaredEnvelope then operatingConditionsUnobserved; // required condition or perception observations become stale or unavailable
    transition first approachingEnvelopeBoundary then insideDeclaredEnvelope;   // approaching condition returns inside nominal bounds
    transition first approachingEnvelopeBoundary then outsideDeclaredEnvelope;  // approaching condition crosses a declared limit
    transition first approachingEnvelopeBoundary then operatingConditionsUnobserved; // observations become stale or unavailable near the boundary
    transition first outsideDeclaredEnvelope then insideDeclaredEnvelope;       // all declared highway conditions return inside the envelope stably
    transition first outsideDeclaredEnvelope then operatingConditionsUnobserved; // observations become stale or unavailable while outside the envelope
    transition first operatingConditionsUnobserved then insideDeclaredEnvelope; // valid observations resume and confirm all declared conditions hold
    transition first operatingConditionsUnobserved then outsideDeclaredEnvelope; // valid observations resume and show conditions outside the envelope
  }

  /* Operational story on the SYSMOD seam. */
  use case def SuperviseHighwayOperatingEnvelope :> SYSMODSystemUseCaseBase {
    doc /*
     * Runtime ODD monitor in highway operation. It enables highway assistance
     * inside the declared corridor envelope and inhibits engagement outside
     * it. It triggers bounded exit on departure or missing observations,
     * supports stable recovery and informs the driver why.
     */
    attribute redefines ucMotivation = "Vehicle occupants and road users need automated highway driving assistance to engage only inside its declared highway corridor and operating conditions, withdraw predictably when conditions leave that envelope or observations stop, and inform the occupant why.";
    attribute redefines ucTrigger = "The vehicle operates on or near a European divided highway corridor while onboard sensing and external condition sources supply observations and the driver requests or uses highway assistance.";
    attribute redefines ucResult = "Assistance engages only inside the declared envelope, stays inhibited outside it, transitions through bounded exit with driver notification on departure or observation loss, recovers eligibility stably on return, and leaves the protected AEBS path unaltered.";

    objective {
      doc /*
       * Frame nominal in-envelope driving, pre-activation inhibition, runtime
       * weather or illumination exit, speed or zone exit, fail-closed
       * observation loss and recovery. Concrete thresholds and realization
       * architecture stay unselected. Numeric bounds and deadlines belong to
       * phase 5 and architecture to phases 6 to 8. No hardware sensor,
       * on-road, safety, SOTIF, compliance or product-line admission claim is
       * made.
       */
    }
  }

  use case oddMonitoringStory : SuperviseHighwayOperatingEnvelope {
    subject oddComplianceMonitor : ODDComplianceMonitorSystem = oddMonitoringOperationalContext::oddComplianceMonitor;
    actor highwayCorridor : HighwayCorridorEnvironment = oddMonitoringOperationalContext::highwayCorridor;
    actor environmentalConditionSource : EnvironmentalConditionSource = oddMonitoringOperationalContext::environmentalConditionSource;
    actor subjectVehicle : SubjectVehicle = oddMonitoringOperationalContext::subjectVehicle;
    actor driverAssistanceApplication : DriverAssistanceSystem = oddMonitoringOperationalContext::driverAssistanceApplication;
    actor scorePath : SCORECommandAndWarningPath = oddMonitoringOperationalContext::scorePath;
    actor oddStatusPresentation : ODDStatusPresentation = oddMonitoringOperationalContext::aaosSDVGuest::oddStatusPresentation;
    actor protectedAEBSPath : ProtectedAEBSPath = oddMonitoringOperationalContext::protectedAEBSPath;
    actor driver : Driver = oddMonitoringOperationalContext::driver;

    objective {
      doc /*
       * Operate the runtime ODD monitor across nominal, inhibition, exit,
       * observation-loss and recovery scenarios without selecting concrete
       * thresholds, projection layouts or software components. No hardware
       * sensor, on-road, safety, SOTIF, compliance or product-line admission
       * claim is made.
       */
    }

    first start;
    then include driveWithinDeclaredHighwayEnvelope;
    then include inhibitEngagementOutsideHighwayEnvelope;
    then include exitEnvelopeOnWeatherOrIlluminationChange;
    then include exitEnvelopeOnSpeedOrZoneBoundary;
    then include failClosedOnUnavailableOrStaleObservations;
    then include recoverEligibilityAfterReturnInsideEnvelope;
    then done;
  }

  use case driveWithinDeclaredHighwayEnvelope {
    subject oddComplianceMonitor : ODDComplianceMonitorSystem = oddMonitoringOperationalContext::oddComplianceMonitor;
    actor highwayCorridor : HighwayCorridorEnvironment = oddMonitoringOperationalContext::highwayCorridor;
    actor environmentalConditionSource : EnvironmentalConditionSource = oddMonitoringOperationalContext::environmentalConditionSource;
    actor subjectVehicle : SubjectVehicle = oddMonitoringOperationalContext::subjectVehicle;
    actor driverAssistanceApplication : DriverAssistanceSystem = oddMonitoringOperationalContext::driverAssistanceApplication;
    actor scorePath : SCORECommandAndWarningPath = oddMonitoringOperationalContext::scorePath;
    actor oddStatusPresentation : ODDStatusPresentation = oddMonitoringOperationalContext::aaosSDVGuest::oddStatusPresentation;
    actor protectedAEBSPath : ProtectedAEBSPath = oddMonitoringOperationalContext::protectedAEBSPath;
    actor driver : Driver = oddMonitoringOperationalContext::driver;

    objective {
      doc /*
       * SC-ODD-001 (nominal highway drive inside declared envelope). The
       * vehicle operates on the European divided highway corridor with clear
       * lane markings, fair weather and daylight. Visibility stays clear,
       * perception inputs stay valid and ego speed stays inside bounds. The
       * driver requests assistance. The ODD monitor enables engagement over
       * Eclipse S-CORE, reports in-envelope availability to AAOS SDV and
       * leaves the protected AEBS path unaltered. Concrete thresholds wait for
       * phase 5. No hardware sensor, on-road, safety, SOTIF, compliance or
       * product-line admission claim is made.
       */
    }

    first start;
    then done;
  }

  use case inhibitEngagementOutsideHighwayEnvelope {
    subject oddComplianceMonitor : ODDComplianceMonitorSystem = oddMonitoringOperationalContext::oddComplianceMonitor;
    actor highwayCorridor : HighwayCorridorEnvironment = oddMonitoringOperationalContext::highwayCorridor;
    actor environmentalConditionSource : EnvironmentalConditionSource = oddMonitoringOperationalContext::environmentalConditionSource;
    actor subjectVehicle : SubjectVehicle = oddMonitoringOperationalContext::subjectVehicle;
    actor driverAssistanceApplication : DriverAssistanceSystem = oddMonitoringOperationalContext::driverAssistanceApplication;
    actor scorePath : SCORECommandAndWarningPath = oddMonitoringOperationalContext::scorePath;
    actor oddStatusPresentation : ODDStatusPresentation = oddMonitoringOperationalContext::aaosSDVGuest::oddStatusPresentation;
    actor protectedAEBSPath : ProtectedAEBSPath = oddMonitoringOperationalContext::protectedAEBSPath;
    actor driver : Driver = oddMonitoringOperationalContext::driver;

    objective {
      doc /*
       * SC-ODD-002 (pre-activation inhibition outside declared envelope). The
       * driver requests highway assistance while one or more declared
       * conditions lie outside the envelope. Examples include night
       * illumination, heavy precipitation, degraded lane markings or driving
       * outside the authorized zone. The ODD monitor inhibits engagement over
       * Eclipse S-CORE and reports the inhibition reason to AAOS SDV without
       * altering the protected AEBS path. Concrete thresholds wait for phase
       * 5. No hardware sensor, on-road, safety, SOTIF, compliance or
       * product-line admission claim is made.
       */
    }

    first start;
    then done;
  }

  use case exitEnvelopeOnWeatherOrIlluminationChange {
    subject oddComplianceMonitor : ODDComplianceMonitorSystem = oddMonitoringOperationalContext::oddComplianceMonitor;
    actor highwayCorridor : HighwayCorridorEnvironment = oddMonitoringOperationalContext::highwayCorridor;
    actor environmentalConditionSource : EnvironmentalConditionSource = oddMonitoringOperationalContext::environmentalConditionSource;
    actor subjectVehicle : SubjectVehicle = oddMonitoringOperationalContext::subjectVehicle;
    actor driverAssistanceApplication : DriverAssistanceSystem = oddMonitoringOperationalContext::driverAssistanceApplication;
    actor scorePath : SCORECommandAndWarningPath = oddMonitoringOperationalContext::scorePath;
    actor oddStatusPresentation : ODDStatusPresentation = oddMonitoringOperationalContext::aaosSDVGuest::oddStatusPresentation;
    actor protectedAEBSPath : ProtectedAEBSPath = oddMonitoringOperationalContext::protectedAEBSPath;
    actor driver : Driver = oddMonitoringOperationalContext::driver;

    objective {
      doc /*
       * SC-ODD-003 (runtime weather, visibility or illumination exit): highway
       * assistance operates inside the declared envelope when precipitation
       * intensifies, visibility degrades or illumination leaves daylight
       * bounds. The ODD monitor identifies envelope exit, triggers bounded
       * fallback over Eclipse S-CORE and reports the environmental exit cause
       * to AAOS SDV. The protected AEBS path stays unaltered. Concrete exit
       * bounds and fallback mechanism wait for phases 5 to 8. No hardware
       * sensor, on-road, safety, SOTIF, compliance or product-line admission
       * claim is made.
       */
    }

    first start;
    then done;
  }

  use case exitEnvelopeOnSpeedOrZoneBoundary {
    subject oddComplianceMonitor : ODDComplianceMonitorSystem = oddMonitoringOperationalContext::oddComplianceMonitor;
    actor highwayCorridor : HighwayCorridorEnvironment = oddMonitoringOperationalContext::highwayCorridor;
    actor environmentalConditionSource : EnvironmentalConditionSource = oddMonitoringOperationalContext::environmentalConditionSource;
    actor subjectVehicle : SubjectVehicle = oddMonitoringOperationalContext::subjectVehicle;
    actor driverAssistanceApplication : DriverAssistanceSystem = oddMonitoringOperationalContext::driverAssistanceApplication;
    actor scorePath : SCORECommandAndWarningPath = oddMonitoringOperationalContext::scorePath;
    actor oddStatusPresentation : ODDStatusPresentation = oddMonitoringOperationalContext::aaosSDVGuest::oddStatusPresentation;
    actor protectedAEBSPath : ProtectedAEBSPath = oddMonitoringOperationalContext::protectedAEBSPath;
    actor driver : Driver = oddMonitoringOperationalContext::driver;

    objective {
      doc /*
       * SC-ODD-004 (runtime speed ceiling or corridor-zone exit). Highway
       * assistance operates inside the envelope when ego speed rises past the
       * declared ceiling. In a sibling case, the vehicle approaches and exits
       * the authorized highway corridor onto an off-ramp or junction. The ODD
       * monitor signals boundary approach, triggers bounded exit on departure
       * over Eclipse S-CORE and reports the exit cause to AAOS SDV. The
       * protected AEBS path stays unaltered. Concrete thresholds wait for
       * phase 5. No hardware sensor, on-road, safety, SOTIF, compliance or
       * product-line admission claim is made.
       */
    }

    first start;
    then done;
  }

  use case failClosedOnUnavailableOrStaleObservations {
    subject oddComplianceMonitor : ODDComplianceMonitorSystem = oddMonitoringOperationalContext::oddComplianceMonitor;
    actor highwayCorridor : HighwayCorridorEnvironment = oddMonitoringOperationalContext::highwayCorridor;
    actor environmentalConditionSource : EnvironmentalConditionSource = oddMonitoringOperationalContext::environmentalConditionSource;
    actor subjectVehicle : SubjectVehicle = oddMonitoringOperationalContext::subjectVehicle;
    actor driverAssistanceApplication : DriverAssistanceSystem = oddMonitoringOperationalContext::driverAssistanceApplication;
    actor scorePath : SCORECommandAndWarningPath = oddMonitoringOperationalContext::scorePath;
    actor oddStatusPresentation : ODDStatusPresentation = oddMonitoringOperationalContext::aaosSDVGuest::oddStatusPresentation;
    actor protectedAEBSPath : ProtectedAEBSPath = oddMonitoringOperationalContext::protectedAEBSPath;
    actor driver : Driver = oddMonitoringOperationalContext::driver;

    objective {
      doc /*
       * SC-ODD-005 (fail-closed handling on stale or unavailable
       * observations): required operating-condition or perception-health
       * observations turn stale or unavailable during requested or active
       * highway assistance. The ODD monitor refuses to assume envelope
       * satisfaction, inhibits engagement or triggers bounded fail-closed exit
       * over Eclipse S-CORE, and reports observation loss to AAOS SDV. Startup
       * warm-up separation and freshness limits wait for phase 5
       * (gapODDCameraPathLossCarryover). No hardware sensor, on-road, safety,
       * SOTIF, compliance or product-line admission claim is made.
       */
    }

    first start;
    then done;
  }

  use case recoverEligibilityAfterReturnInsideEnvelope {
    subject oddComplianceMonitor : ODDComplianceMonitorSystem = oddMonitoringOperationalContext::oddComplianceMonitor;
    actor highwayCorridor : HighwayCorridorEnvironment = oddMonitoringOperationalContext::highwayCorridor;
    actor environmentalConditionSource : EnvironmentalConditionSource = oddMonitoringOperationalContext::environmentalConditionSource;
    actor subjectVehicle : SubjectVehicle = oddMonitoringOperationalContext::subjectVehicle;
    actor driverAssistanceApplication : DriverAssistanceSystem = oddMonitoringOperationalContext::driverAssistanceApplication;
    actor scorePath : SCORECommandAndWarningPath = oddMonitoringOperationalContext::scorePath;
    actor oddStatusPresentation : ODDStatusPresentation = oddMonitoringOperationalContext::aaosSDVGuest::oddStatusPresentation;
    actor protectedAEBSPath : ProtectedAEBSPath = oddMonitoringOperationalContext::protectedAEBSPath;
    actor driver : Driver = oddMonitoringOperationalContext::driver;

    objective {
      doc /*
       * SC-ODD-006 (stable eligibility recovery after return inside envelope).
       * Following an envelope exit or observation-loss event, highway
       * conditions return inside all bounds and valid observations resume
       * stably. The ODD monitor restores assistance eligibility without rapid
       * oscillation, updates AAOS SDV availability and enables highway
       * assistance only upon driver request. Recovery hysteresis rules wait
       * for phase 5 (gapODDNumericBoundsAndDeadlinesOpen). No hardware sensor,
       * on-road, safety, SOTIF, compliance or product-line admission claim is
       * made.
       */
    }

    first start;
    then done;
  }

  /* Traces to the Phase 0 records this context implements. */
  dependency oddStoryAnswersProblem
    from oddMonitoringStory
    to DE4SDV_ODDMonitoringFraming::oddMonitoringProblem;
  dependency oddCorridorSpecificationFromScope
    from highwayCorridorODD
    to DE4SDV_ODDMonitoringFraming::oddSpecificationInScope;
  dependency oddCandidateApplicationOnDrivingBaseline
    from oddMonitoringOperationalContext::driverAssistanceApplication
    to DE4SDV_ODDMonitoringFraming::asmODDBuildsOnDrivingBaseline;
  dependency oddScorePathOnDrivingBaseline
    from oddMonitoringOperationalContext::scorePath
    to DE4SDV_ODDMonitoringFraming::asmODDBuildsOnDrivingBaseline;
  dependency environmentalSourceOnObservabilityGap
    from EnvironmentalConditionSource
    to DE4SDV_ODDMonitoringFraming::gapODDObservabilityOracleVsOnboard;
  dependency externalWorldItemOnObservabilityGap
    from ExternalWorldObservation
    to DE4SDV_ODDMonitoringFraming::gapODDObservabilityOracleVsOnboard;
  dependency engagementGateOnFallbackGap
    from EngagementGateCommand
    to DE4SDV_ODDMonitoringFraming::gapODDFallbackMechanismOpen;
  dependency statusPresentationOnHmiGap
    from ODDStatusPresentation
    to DE4SDV_ODDMonitoringFraming::gapODDHmiPresentationBoundaryOpen;
  dependency oddStoryOnNumericBoundsGap
    from oddMonitoringStory
    to DE4SDV_ODDMonitoringFraming::gapODDNumericBoundsAndDeadlinesOpen;
  dependency observationLossOnCameraCarryoverGap
    from failClosedOnUnavailableOrStaleObservations
    to DE4SDV_ODDMonitoringFraming::gapODDCameraPathLossCarryover;

  comment oddProtectedAEBSIndependenceComment about DE4SDV_ODDMonitoringFraming::oddAEBSModificationOutOfScope
  /*
   * Phase 2 draws no operational flow from the runtime ODD monitor into or out
   * of protectedAEBSPath. Altering or gating the protected AEBS emergency
   * command path stays outside INC-ODD-001.
   */

  comment oddObservabilitySourceBoundaryComment about DE4SDV_ODDMonitoringFraming::gapODDObservabilityOracleVsOnboard
  /*
   * EnvironmentalConditionSource separates external roadway, zone, weather,
   * visibility and illumination feeds from onboard subject-vehicle sensing.
   * Phases 6 to 8 and the readiness probe bound how simulated world feeds
   * stand in without claiming onboard meteorological perception.
   */

  concern oddMonitoringContextConcern : OperationalContextConcern {
    doc /*
     * System architects, systems engineers and open-source reviewers need to
     * see what sits inside the runtime ODD monitor and what sits around it.
     * Surrounding roles include the highway corridor, environmental condition
     * source, subject vehicle, driver-assistance application, Eclipse S-CORE
     * path, AAOS SDV guest, protected AEBS path and driver. They also need to
     * see which items cross the boundary while leaving the protected AEBS path
     * untouched.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view oddMonitoringOperationalContextView {
    viewpoint oddMonitoringContextViewpoint : OperationalContextDefinitionViewpoint {
      frame oddMonitoringContextConcern;
    }

    expose oddMonitoringOperationalContext;
    expose oddMonitoringOperationalContext::*;
    expose highwayCorridorODD;
    expose highwayCorridorODD::*;
    expose highwayCurrentOperationalDomain;
    expose oddMonitoringOperation;
    attribute depth = 2;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  concern oddMonitoringStoryConcern : OperationalStoryConcern {
    doc /*
     * Systems engineers, verification engineers and open-source reviewers need
     * highway ODD supervision told in stakeholder language. That story covers
     * nominal in-envelope driving, pre-activation inhibition, environmental
     * exit, speed or zone exit, fail-closed observation loss and stable
     * eligibility recovery.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view oddMonitoringOperationalStoryView {
    viewpoint oddMonitoringStoryViewpoint : OperationalStoryViewpoint {
      frame oddMonitoringStoryConcern;
      frame oddHighwayAvailabilityConcern;
    }

    expose oddMonitoringStory;
    expose oddMonitoringStory::*;
    attribute depth = 1;
    attribute showAnnotationRows = false;
    render asTreeDiagram;
  }

  concern oddMonitoringOperationalStateConcern : OperationalStateConcern {
    doc /*
     * Systems engineers, safety experts and open-source reviewers need to see
     * the solution-independent operational states of highway operation beside
     * the context and story. The table shows which operational processes each
     * state permits and which operational states follow an operating-condition
     * change, before phase 6 defines internal monitor modes.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view oddOperationalStateTableView : TVD::TableView {
    viewpoint oddOperationalStateViewpoint : OperationalStateViewpoint {
      frame oddMonitoringOperationalStateConcern;
      frame oddOperationalStateConcern;
    }
    expose HighwayOperationalStates::insideDeclaredEnvelope;
    expose HighwayOperationalStates::approachingEnvelopeBoundary;
    expose HighwayOperationalStates::outsideDeclaredEnvelope;
    expose HighwayOperationalStates::operatingConditionsUnobserved;
    filter @ SysML::StateUsage;
    attribute :>> maxRowHeight = 300;
    view OperationalState :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view PermittedProcessesAndResultingStates :> columnViews {
      attribute :>> featureToRender = CT::documentation;
      attribute :>> columnWidth = 360;
    }
  }
}

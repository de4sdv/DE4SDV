/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/odd/. Baseline record:
 * configuration-management/baselines/bl-odd-001-p11.md.
 * The package body is unchanged. No new run or verdict.
 *
 * DE4SDV Operational Design Domain (ODD) monitoring stakeholder needs and
 * requirements.
 *
 * INC-ODD-001, phase 4: ten strictly singular stakeholder needs
 * (NEED-ODD-001 to NEED-ODD-010) of the runtime ODD compliance monitor, the
 * system of interest the charter declares. Each need follows the approved
 * stakeholder-need pattern, states one expectation with zero purpose clauses
 * and zero bare acronyms, is held by the parties the monitor serves and leads
 * its source with the phase 1 concern it derives from. Each need carries one
 * planned stakeholder review (SC-ODD-007 to SC-ODD-016) on the phase 2
 * scenarios it covers, carried out by the roles that check the answer.
 *
 * Five phase 1 concerns stay reviewer questions: a need's source names each
 * concern, its planned review asks that concern's question and its rationale
 * records phase 5 derivation. oddOperationalStateConcern (systems engineers
 * and safety experts) and oddMonitorRealizationStructureConcern (system
 * architects and product-line engineers) attach to NEED-ODD-001 (SC-ODD-007).
 * oddScoreMonitorAndNotificationPathConcern (system architects and systems
 * engineers) attaches to NEED-ODD-003 (SC-ODD-009) for S-CORE exchanges and
 * AAOS SDV delivery and to NEED-ODD-009 (SC-ODD-015) for keeping the
 * protected AEBS path unaltered. oddFailClosedMonitorStateConcern (safety
 * experts and systems engineers) attaches to NEED-ODD-004 (SC-ODD-010) for
 * pre-activation fail-closed gating, to NEED-ODD-005 (SC-ODD-011) for active
 * freshness supervision and exit triggering, and to NEED-ODD-007 (SC-ODD-013)
 * for recovery hysteresis. oddBoundaryObservationExchangeConcern (systems
 * engineers and safety experts) attaches to NEED-ODD-006 (SC-ODD-012).
 *
 * Phase 5: thirteen requirements (REQ-ODD-001 to REQ-ODD-013) derived from the
 * ten Phase 4 needs within the framing scope cap of at most thirteen
 * requirements (owner decision of 2026-12-01 raising the proposal cap from ten
 * so every obligation stays singular with clean Rule 5 isolation). Each
 * requirement has one subject, the runtime ODD monitor, one DerivesFromNeed
 * link, one verification method and explicit success criteria. Concrete
 * candidate bounds and simulation-time limits set here: restrictive highway
 * ODD bounds (motorway or divided highway, clear lane markings, inside or
 * approaching authorized zone, none or light rain, visibility at least 150 m,
 * daylight, ego speed at most 113 km/h), 100 ms evaluation latency, 200 ms
 * freshness ceiling and pre-activation or status latency, controlled
 * disengagement with driver handover notification within 300 ms on ODD
 * departure and within 200 ms after an invalid sample or later than 200 ms and
 * at most 400 ms during stream silence, and 3.0 s to 3.5 s continuous recovery
 * hysteresis with explicit manual re-engagement. Only REQ-ODD-009 names
 * Eclipse S-CORE and AAOS SDV so Phase 9 links only REQ-ODD-009 to
 * eclipseSCORE and guestAndroidSDV; the other twelve requirements stay
 * platform-neutral.
 *
 * No hardware sensor, on-road, safety, SOTIF, compliance or product-line
 * admission claim is made.
 */

package DE4SDV_ODDMonitoringNeedsRequirements {
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_TraceVocabulary::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ───────────────────── Phase 4: stakeholder needs ───────────────────── */

  requirement <'NEED-ODD-001'> needEngagementPermittedInsideDeclaredEnvelope : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to permit highway driving assistance engagement upon a driver request when each declared highway corridor condition, operating condition and observation-validity precondition holds. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddOperationalStateConcern, oddMonitorRealizationStructureConcern, scope items oddSpecificationInScope and oddRuntimeMonitorInScope, assumptions asmODDBuildsOnDrivingBaseline and asmODDDeclaredBoundsSufficientForIncrement, gaps gapODDNumericBoundsAndDeadlinesOpen, gapODDOpenODDProjectionContractOpen and gapODDProductLineAdmissionOpen, scenario SC-ODD-001";
    attribute :>> rationale = "Permitting engagement of the INC-DRIVING-002 driver-assistance candidate (asmODDBuildsOnDrivingBaseline) inside the declared highway Operational Design Domain (ODD) prevents a trivially blocked monitor while tying activation to roadway class, lane markings, authorized zone, precipitation, visibility, illumination, ego speed and perception health (asmODDDeclaredBoundsSufficientForIncrement). Concrete numeric thresholds wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen), and the projection schema waits for Phases 6 to 8 (gapODDOpenODDProjectionContractOpen). This need states what vehicle occupants and road users expect, not how well the monitor meets it. It carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim (gapODDProductLineAdmissionOpen). Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on highway operational states and on the physical and software elements realizing the monitor and loading the projected ruleset: its source names oddOperationalStateConcern and oddMonitorRealizationStructureConcern, and SC-ODD-007 asks their questions.";
  }

  requirement <'NEED-ODD-002'> needEngagementWithheldOutsideDeclaredEnvelope : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to withhold highway driving assistance engagement upon a driver request when a declared highway corridor condition or operating condition lies outside the declared envelope. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, scope items oddSpecificationInScope and oddRuntimeMonitorInScope, assumptions asmODDBuildsOnDrivingBaseline and asmODDDeclaredBoundsSufficientForIncrement, gap gapODDNumericBoundsAndDeadlinesOpen, scenario SC-ODD-002";
    attribute :>> rationale = "NEED-ODD-001 permits engagement when declared highway conditions hold; this need adds pre-activation withholding whenever a declared highway corridor or operating condition lies outside the Operational Design Domain (ODD) envelope (asmODDBuildsOnDrivingBaseline, asmODDDeclaredBoundsSufficientForIncrement). Keeping pre-activation withholding separate from in-envelope permission gives Phase 5 an independent obligation for out-of-envelope rejection. Concrete numeric thresholds wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements and their limits.";
  }

  requirement <'NEED-ODD-003'> needBoundedExitOnOperatingEnvelopeDeparture : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to initiate a bounded exit transition of active highway driving assistance when a declared highway corridor condition or operating condition leaves the declared envelope. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddScoreMonitorAndNotificationPathConcern, scope items oddSpecificationInScope and oddRuntimeMonitorInScope, assumption asmODDBuildsOnDrivingBaseline, gaps gapODDNumericBoundsAndDeadlinesOpen and gapODDFallbackMechanismOpen, scenarios SC-ODD-003 and SC-ODD-004";
    attribute :>> rationale = "NEED-ODD-001 and NEED-ODD-002 govern pre-activation gating; this need adds bounded exit initiation once highway driving assistance is active and an environmental, speed or zone condition departs the Operational Design Domain (ODD) envelope (asmODDBuildsOnDrivingBaseline). Independent emergency braking non-interference is separated into NEED-ODD-009 so exit initiation stays singular. Concrete exit-detection deadlines wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen), and bounded fallback selection waits for Phases 5 to 8 (gapODDFallbackMechanismOpen). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on Eclipse S-CORE exchanges of Current Operational Domain (COD) observations, engagement gates, fallback triggers and AAOS SDV notifications: its source names oddScoreMonitorAndNotificationPathConcern, and SC-ODD-009 asks its question.";
  }

  requirement <'NEED-ODD-004'> needEngagementWithheldOnUnobservedConditions : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to withhold highway driving assistance engagement upon a driver request when a required operating-condition observation or perception-health observation is stale or unavailable. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddFailClosedMonitorStateConcern, scope item oddRuntimeMonitorInScope, assumption asmODDDeclaredBoundsSufficientForIncrement, gaps gapODDNumericBoundsAndDeadlinesOpen and gapODDCameraPathLossCarryover, scenario SC-ODD-005";
    attribute :>> rationale = "NEED-ODD-002 withholds engagement when observed conditions lie outside the Operational Design Domain (ODD) envelope; this need adds pre-activation fail-closed withholding when required observations are stale or unavailable so envelope satisfaction is never assumed without fresh evidence (asmODDDeclaredBoundsSufficientForIncrement). Freshness limits and startup warm-up separation from runtime perception loss wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen, gapODDCameraPathLossCarryover). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on pre-activation gating within the platform-independent unknown fail-closed monitor state: its source names oddFailClosedMonitorStateConcern, and SC-ODD-010 asks its question.";
  }

  requirement <'NEED-ODD-005'> needBoundedFailClosedExitOnUnobservedConditions : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to initiate a bounded fail-closed exit transition of active highway driving assistance when a required operating-condition observation or perception-health observation becomes stale or unavailable. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddFailClosedMonitorStateConcern, scope item oddRuntimeMonitorInScope, assumption asmODDDeclaredBoundsSufficientForIncrement, gaps gapODDNumericBoundsAndDeadlinesOpen, gapODDFallbackMechanismOpen and gapODDCameraPathLossCarryover, scenario SC-ODD-005";
    attribute :>> rationale = "NEED-ODD-004 withholds initial engagement under observation loss; this need adds active-driving fail-closed exit initiation when required Operational Design Domain (ODD) or perception-health observations become stale or unavailable (asmODDDeclaredBoundsSufficientForIncrement). Freshness limits, exit deadlines and startup warm-up separation wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen, gapODDCameraPathLossCarryover), and bounded fallback selection waits for Phases 5 to 8 (gapODDFallbackMechanismOpen). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on platform-independent fail-closed monitor states across freshness supervision and exit triggering: its source names oddFailClosedMonitorStateConcern, and SC-ODD-011 asks its question.";
  }

  requirement <'NEED-ODD-006'> needOccupantNotificationOfEnvelopeStateAndCause : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    require constraint statement { language "English" /* The vehicle occupants need the runtime Operational Design Domain monitor to publish declared envelope availability, engagement inhibition cause and runtime exit cause distinctly from collision warnings. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddBoundaryObservationExchangeConcern, scope items oddRuntimeMonitorInScope and oddDriverNotificationInScope, gaps gapODDObservabilityOracleVsOnboard, gapODDFallbackMechanismOpen and gapODDHmiPresentationBoundaryOpen, scenarios SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "Publishing declared Operational Design Domain (ODD) availability, engagement inhibition cause and runtime exit cause lets the vehicle occupant understand why highway driving assistance is available, withheld or exiting without confusing ODD notices with independent collision warnings. Separating onboard observable inputs from external world-state feeds waits for Phases 6 to 8 and the readiness probe (gapODDObservabilityOracleVsOnboard), bounded fallback wording waits for Phases 5 to 8 (gapODDFallbackMechanismOpen), and AAOS SDV presentation separation waits for Phases 6 to 8 (gapODDHmiPresentationBoundaryOpen). Driver attention monitoring and override ergonomics stay outside this increment (oddDriverMonitoringOutOfScope). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements. Phase 5 also derives from this need the requirements on boundary exchanges of observations, health metadata, activation requests, fallback triggers and separate driver notifications: its source names oddBoundaryObservationExchangeConcern, and SC-ODD-012 asks its question.";
  }

  requirement <'NEED-ODD-007'> needStableEligibilityRecoveryAfterEnvelopeReturn : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to restore highway driving assistance eligibility after an envelope departure or observation loss only after each declared highway corridor condition, operating condition and observation-validity precondition holds continuously across a bounded recovery interval. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddFailClosedMonitorStateConcern, scope items oddSpecificationInScope and oddRuntimeMonitorInScope, assumption asmODDDeclaredBoundsSufficientForIncrement, gap gapODDNumericBoundsAndDeadlinesOpen, scenario SC-ODD-006";
    attribute :>> rationale = "NEED-ODD-003 and NEED-ODD-005 govern departure from the Operational Design Domain (ODD) envelope and observation loss; this need adds bounded recovery hysteresis before restoring eligibility once declared highway conditions hold with valid observations again (asmODDDeclaredBoundsSufficientForIncrement). Requiring continuous satisfaction across a bounded recovery interval avoids oscillation near boundary limits; explicit driver re-engagement stays separate in NEED-ODD-008. Concrete recovery hysteresis durations wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on recovery hysteresis within the platform-independent fail-closed monitor state machine: its source names oddFailClosedMonitorStateConcern, and SC-ODD-013 asks its question.";
  }

  requirement <'NEED-ODD-008'> needExplicitDriverRequestForReEngagementAfterExit : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to require a new driver activation request before permitting highway driving assistance re-engagement after an envelope departure or observation loss. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, scope item oddRuntimeMonitorInScope, assumption asmODDBuildsOnDrivingBaseline, gap gapODDNumericBoundsAndDeadlinesOpen, scenario SC-ODD-006";
    attribute :>> rationale = "NEED-ODD-007 governs when Operational Design Domain (ODD) eligibility returns after exit or observation loss; this need adds that restored eligibility never causes uncommanded re-engagement without a fresh driver activation request (asmODDBuildsOnDrivingBaseline). Separating manual re-engagement from recovery hysteresis gives Phase 5 two independently verifiable obligations. Concrete timing criteria wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements.";
  }

  requirement <'NEED-ODD-009'> needIndependentEmergencyBrakingUnaltered : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to leave independent emergency braking unaltered across highway operation. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddScoreMonitorAndNotificationPathConcern, scope item oddRuntimeMonitorInScope, out-of-scope item oddAEBSModificationOutOfScope, assumption asmODDBuildsOnDrivingBaseline, gap gapODDFallbackMechanismOpen, scenarios SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "Keeping the protected Autoware AEBS application and its independent emergency command path unaltered applies across every Operational Design Domain (ODD) monitor state, not only during runtime exit (asmODDBuildsOnDrivingBaseline, oddAEBSModificationOutOfScope). Modeling non-interference as a standalone cross-cutting need prevents bundling emergency-braking independence into exit behavior and gives Phase 5 a clean non-interference obligation across pre-activation, active assistance, exit, observation loss and recovery (gapODDFallbackMechanismOpen). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements. Phase 5 also derives from this need the requirements on keeping the protected AEBS path unaltered beside the Eclipse S-CORE monitoring and notification path: its source names oddScoreMonitorAndNotificationPathConcern, and SC-ODD-015 asks its question.";
  }

  requirement <'NEED-ODD-010'> needMonitorIdentifiesProjectedODDAndConfigurationPerRun : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    require constraint statement { language "English" /* The product-line engineers and verification engineers need the runtime Operational Design Domain monitor to identify on each run the active projected Operational Design Domain specification, monitor ruleset configuration and revision. */ }
    attribute :>> source = "INC-ODD-001 oddVerdictAndProjectionAssuranceConcern, scope items oddProjectionInScope and oddVerdictEvidenceInScope, assumptions asmODDSimulatedWorldStandsIn and asmODDDeclaredBoundsSufficientForIncrement, gaps gapODDOpenODDProjectionContractOpen, gapODDCameraPathLossCarryover and gapODDProductLineAdmissionOpen, scenarios SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "The lifecycle decision rests on measured pass or fail verdicts for each requirement across highway simulation scenarios on Town06_Opt for one configuration only (asmODDSimulatedWorldStandsIn, asmODDDeclaredBoundsSufficientForIncrement). Identifying the active SysML-projected Operational Design Domain (ODD) specification, monitor ruleset configuration and revision on each run binds each verdict to what actually ran. Projection schema layout waits for Phases 6 to 8 and Phase 10 (gapODDOpenODDProjectionContractOpen), and startup camera-path handling waits for Phase 5, the readiness probe and Phase 10 (gapODDCameraPathLossCarryover). Simulation hosts, weather injectors, projection scripts and evaluators belong to System 2, so this need covers only what the runtime ODD monitor identifies. Every verdict holds for the simulated configuration only and carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim (gapODDProductLineAdmissionOpen). Phase 5 derives its requirements.";
  }

  /* ───────────────── Phase 4: planned stakeholder reviews ───────────────── */

  occurrence <'SC-ODD-007'> engagementPermissionValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-001, a planned stakeholder review. While nominal highway
     * driving runs (SC-ODD-001), can verification engineers and systems
     * engineers confirm engagement permission? Does the monitor permit highway
     * assistance engagement upon a driver request when each declared corridor,
     * operating and observation-validity condition holds? Can systems
     * engineers and safety experts confirm which operational states govern
     * highway operation across roadway, lane markings, zone, weather,
     * visibility, illumination and speed? Can systems engineers and safety
     * experts confirm which operational processes each state permits and which
     * operational states follow an operating-condition change? Can system
     * architects and product-line engineers identify which physical and
     * software elements realize the monitor on the reused INC-DRIVING-002
     * configuration? Can system architects and product-line engineers confirm
     * which element loads the projected ruleset separately from System 2 tools
     * (gapODDOpenODDProjectionContractOpen, gapODDProductLineAdmissionOpen)?
     */
  }
  connection engagementPermissionValidationPlanning : ValidationPlanningAssociation
    connect needEngagementPermittedInsideDeclaredEnvelope to engagementPermissionValidationPlan;
  dependency engagementPermissionValidationFromNominalDrive
    from engagementPermissionValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::driveWithinDeclaredHighwayEnvelope;

  occurrence <'SC-ODD-008'> engagementWithholdingValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-002, a planned stakeholder review. While pre-activation
     * inhibition runs (SC-ODD-002), can verification engineers and systems
     * engineers confirm engagement withholding? Does the monitor withhold
     * highway assistance engagement upon a driver request when a declared
     * highway corridor or operating condition lies outside the declared
     * envelope?
     */
  }
  connection engagementWithholdingValidationPlanning : ValidationPlanningAssociation
    connect needEngagementWithheldOutsideDeclaredEnvelope to engagementWithholdingValidationPlan;
  dependency engagementWithholdingValidationFromPreActivationInhibition
    from engagementWithholdingValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::inhibitEngagementOutsideHighwayEnvelope;

  occurrence <'SC-ODD-009'> envelopeExitValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-003, a planned stakeholder review. While environmental exit
     * and speed or zone boundary exit run (SC-ODD-003 and SC-ODD-004), can
     * verification engineers and safety experts confirm bounded exit? Does the
     * monitor initiate a bounded exit transition when a declared highway
     * corridor or operating condition leaves the declared envelope? Can system
     * architects and systems engineers identify which physical roles exchange
     * COD observations, engagement gates and fallback triggers over Eclipse
     * S-CORE? Can system architects and systems engineers confirm how ODD
     * state, inhibition cause and exit cause reach AAOS SDV beside the
     * INC-DRIVING-002 candidate (gapODDFallbackMechanismOpen)?
     */
  }
  connection envelopeExitValidationPlanning : ValidationPlanningAssociation
    connect needBoundedExitOnOperatingEnvelopeDeparture to envelopeExitValidationPlan;
  dependency envelopeExitValidationFromWeatherOrIlluminationExit
    from envelopeExitValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::exitEnvelopeOnWeatherOrIlluminationChange;
  dependency envelopeExitValidationFromSpeedOrZoneExit
    from envelopeExitValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::exitEnvelopeOnSpeedOrZoneBoundary;

  occurrence <'SC-ODD-010'> failClosedWithholdingValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-004, a planned stakeholder review. While stale or
     * unavailable observations run during pre-activation (SC-ODD-005), can
     * verification engineers and safety experts confirm fail-closed
     * withholding? Does the monitor refuse to assume envelope satisfaction and
     * withhold requested engagement when a required observation is stale or
     * unavailable? Can safety experts and systems engineers confirm how
     * pre-activation gating depends on the platform-independent unknown
     * fail-closed monitor state (gapODDCameraPathLossCarryover)?
     */
  }
  connection failClosedWithholdingValidationPlanning : ValidationPlanningAssociation
    connect needEngagementWithheldOnUnobservedConditions to failClosedWithholdingValidationPlan;
  dependency failClosedWithholdingValidationFromStaleObservations
    from failClosedWithholdingValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::failClosedOnUnavailableOrStaleObservations;

  occurrence <'SC-ODD-011'> failClosedExitValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-005, a planned stakeholder review. While stale or
     * unavailable observations run during active assistance (SC-ODD-005), can
     * verification engineers and safety experts confirm fail-closed exit? Does
     * the monitor initiate a bounded fail-closed exit transition when a
     * required operating-condition or perception-health observation becomes
     * stale or unavailable? Can safety experts and systems engineers inspect
     * the platform-independent fail-closed monitor states across freshness
     * supervision and exit triggering (gapODDCameraPathLossCarryover,
     * gapODDFallbackMechanismOpen)?
     */
  }
  connection failClosedExitValidationPlanning : ValidationPlanningAssociation
    connect needBoundedFailClosedExitOnUnobservedConditions to failClosedExitValidationPlan;
  dependency failClosedExitValidationFromStaleObservations
    from failClosedExitValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::failClosedOnUnavailableOrStaleObservations;

  occurrence <'SC-ODD-012'> occupantNotificationValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-006, a planned stakeholder review. While the six highway
     * ODD scenarios run (SC-ODD-001 to SC-ODD-006), can verification engineers
     * and systems engineers confirm occupant ODD publication? Does the monitor
     * publish envelope availability, engagement inhibition cause and runtime
     * exit cause distinctly from collision warnings? Can systems engineers and
     * safety experts identify which external entities exchange observations,
     * health metadata, activation requests, fallback triggers and driver
     * notifications? Can systems engineers and safety experts confirm that
     * onboard observable inputs stay distinct from external world-state feeds
     * (gapODDObservabilityOracleVsOnboard)? Can systems engineers and safety
     * experts confirm that driver ODD notifications stay distinct from
     * collision warnings (gapODDHmiPresentationBoundaryOpen)?
     */
  }
  connection occupantNotificationValidationPlanning : ValidationPlanningAssociation
    connect needOccupantNotificationOfEnvelopeStateAndCause to occupantNotificationValidationPlan;
  dependency occupantNotificationValidationFromNominalDrive
    from occupantNotificationValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::driveWithinDeclaredHighwayEnvelope;
  dependency occupantNotificationValidationFromPreActivationInhibition
    from occupantNotificationValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::inhibitEngagementOutsideHighwayEnvelope;
  dependency occupantNotificationValidationFromWeatherOrIlluminationExit
    from occupantNotificationValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::exitEnvelopeOnWeatherOrIlluminationChange;
  dependency occupantNotificationValidationFromSpeedOrZoneExit
    from occupantNotificationValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::exitEnvelopeOnSpeedOrZoneBoundary;
  dependency occupantNotificationValidationFromStaleObservations
    from occupantNotificationValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::failClosedOnUnavailableOrStaleObservations;
  dependency occupantNotificationValidationFromRecovery
    from occupantNotificationValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::recoverEligibilityAfterReturnInsideEnvelope;

  occurrence <'SC-ODD-013'> eligibilityRecoveryValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-007, a planned stakeholder review. While eligibility
     * recovery runs after exit or observation loss (SC-ODD-006), can
     * verification engineers and safety experts confirm bounded recovery? Does
     * the monitor restore eligibility only after each declared corridor,
     * operating and observation-validity condition holds continuously across
     * the recovery interval? Can safety experts and systems engineers confirm
     * how recovery hysteresis fits into the platform-independent fail-closed
     * monitor state machine (gapODDNumericBoundsAndDeadlinesOpen)?
     */
  }
  connection eligibilityRecoveryValidationPlanning : ValidationPlanningAssociation
    connect needStableEligibilityRecoveryAfterEnvelopeReturn to eligibilityRecoveryValidationPlan;
  dependency eligibilityRecoveryValidationFromRecovery
    from eligibilityRecoveryValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::recoverEligibilityAfterReturnInsideEnvelope;

  occurrence <'SC-ODD-014'> manualReEngagementValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-008, a planned stakeholder review. While eligibility
     * recovery runs after exit or observation loss (SC-ODD-006), can
     * verification engineers and safety experts confirm manual re-engagement?
     * Does the monitor require a new driver activation request before
     * permitting highway driving assistance re-engagement rather than
     * re-engaging automatically?
     */
  }
  connection manualReEngagementValidationPlanning : ValidationPlanningAssociation
    connect needExplicitDriverRequestForReEngagementAfterExit to manualReEngagementValidationPlan;
  dependency manualReEngagementValidationFromRecovery
    from manualReEngagementValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::recoverEligibilityAfterReturnInsideEnvelope;

  occurrence <'SC-ODD-015'> emergencyBrakingIndependenceValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-009, a planned stakeholder review. While the six highway
     * ODD scenarios run (SC-ODD-001 to SC-ODD-006), can verification engineers
     * and safety experts confirm independent emergency braking? Does the
     * monitor leave independent emergency braking unaltered across
     * pre-activation, active assistance, exit, observation loss and recovery?
     * Can system architects and systems engineers confirm that the Eclipse
     * S-CORE monitoring and notification path leaves the protected AEBS path
     * unaltered (oddAEBSModificationOutOfScope, gapODDFallbackMechanismOpen)?
     */
  }
  connection emergencyBrakingIndependenceValidationPlanning : ValidationPlanningAssociation
    connect needIndependentEmergencyBrakingUnaltered to emergencyBrakingIndependenceValidationPlan;
  dependency emergencyBrakingIndependenceValidationFromNominalDrive
    from emergencyBrakingIndependenceValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::driveWithinDeclaredHighwayEnvelope;
  dependency emergencyBrakingIndependenceValidationFromPreActivationInhibition
    from emergencyBrakingIndependenceValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::inhibitEngagementOutsideHighwayEnvelope;
  dependency emergencyBrakingIndependenceValidationFromWeatherOrIlluminationExit
    from emergencyBrakingIndependenceValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::exitEnvelopeOnWeatherOrIlluminationChange;
  dependency emergencyBrakingIndependenceValidationFromSpeedOrZoneExit
    from emergencyBrakingIndependenceValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::exitEnvelopeOnSpeedOrZoneBoundary;
  dependency emergencyBrakingIndependenceValidationFromStaleObservations
    from emergencyBrakingIndependenceValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::failClosedOnUnavailableOrStaleObservations;
  dependency emergencyBrakingIndependenceValidationFromRecovery
    from emergencyBrakingIndependenceValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::recoverEligibilityAfterReturnInsideEnvelope;

  occurrence <'SC-ODD-016'> oddRunIdentityValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-010, a planned stakeholder review. While the six highway
     * ODD scenarios run (SC-ODD-001 to SC-ODD-006), can product-line engineers
     * and verification engineers trace each run identity? Does the monitor
     * identify on each run the active SysML-projected ASAM OpenODD artifact,
     * monitor ruleset configuration and revision without a hand-edited
     * parallel ODD copy? Does each verdict bind to the scenario table,
     * simulator build and Town06_Opt single-configuration limits
     * (asmODDSimulatedWorldStandsIn, gapODDOpenODDProjectionContractOpen,
     * gapODDCameraPathLossCarryover)? Does every pass or fail verdict remain
     * an honest outcome with no hardware sensor, on-road, safety, SOTIF or
     * product-line admission claim (gapODDProductLineAdmissionOpen)?
     */
  }
  connection oddRunIdentityValidationPlanning : ValidationPlanningAssociation
    connect needMonitorIdentifiesProjectedODDAndConfigurationPerRun to oddRunIdentityValidationPlan;
  dependency oddRunIdentityValidationFromNominalDrive
    from oddRunIdentityValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::driveWithinDeclaredHighwayEnvelope;
  dependency oddRunIdentityValidationFromPreActivationInhibition
    from oddRunIdentityValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::inhibitEngagementOutsideHighwayEnvelope;
  dependency oddRunIdentityValidationFromWeatherOrIlluminationExit
    from oddRunIdentityValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::exitEnvelopeOnWeatherOrIlluminationChange;
  dependency oddRunIdentityValidationFromSpeedOrZoneExit
    from oddRunIdentityValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::exitEnvelopeOnSpeedOrZoneBoundary;
  dependency oddRunIdentityValidationFromStaleObservations
    from oddRunIdentityValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::failClosedOnUnavailableOrStaleObservations;
  dependency oddRunIdentityValidationFromRecovery
    from oddRunIdentityValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::recoverEligibilityAfterReturnInsideEnvelope;

  /* ───────────────────────── Phase 5: requirements ───────────────────────── */

  comment termsOfTheODDMonitoringRequirements
    /*
     * Terms of the requirements of the runtime ODD monitor below, which the
     * needs above use in the same sense.
     * - Runtime ODD monitor: the system of interest that the charter declares:
     *   the onboard Operational Design Domain (ODD) monitor evaluating Current
     *   Operational Domain (COD) samples against the projected ODD ruleset,
     *   gating highway driving assistance engagement, issuing the controlled
     *   disengagement trigger on departure or observation loss, and emitting
     *   monitor status publications.
     * - COD sample: one timestamped Current Operational Domain (COD)
     *   observation record carrying seven measurable Operational Domain (OD)
     *   attributes (roadway class, lane-marking state, operational zone
     *   status, precipitation class, visibility range, ambient illumination
     *   and ego speed) together with perception input health, sample validity
     *   flag and sample time in seconds of simulation time.
     * - Restrictive highway ODD: the closed-world highway operating envelope
     *   for the European divided highway corridor where roadway class is
     *   motorway or divided highway, lane-marking state is clear, operational
     *   zone status is inside the authorized zone or approaching the zone
     *   boundary, precipitation class is none or light rain, visibility range
     *   is at least 150 m, ambient illumination is daylight, and ego speed is
     *   at most 113 km/h.
     * - Fresh valid observation: a COD sample whose sample validity flag is
     *   true, whose perception input health is valid, whose seven OD
     *   attributes each carry a known value (zero unknown values), and whose
     *   sample time lies between 0 ms and 200 ms of simulation time behind the
     *   evaluation simulation-time tick.
     * - Monitor state: one of the four fail-closed evaluation states of the
     *   runtime ODD monitor: inODD when a fresh valid observation satisfies
     *   the restrictive highway ODD with operational zone status inside the
     *   authorized zone; boundaryWarning when a fresh valid observation
     *   satisfies the restrictive highway ODD with operational zone status
     *   approaching the zone boundary; outOfODD when a fresh valid observation
     *   violates at least one bound of the restrictive highway ODD; and
     *   unknownFailClosed when no fresh valid observation is present
     *   (including initial startup warm-up, unknown attribute value, false
     *   sample validity flag, non-valid perception input health, or sample age
     *   exceeding 200 ms of simulation time).
     * - Invalid COD sample: a COD sample arriving with a false sample validity
     *   flag, a non-valid perception input health value, an unknown OD
     *   attribute value, or a sample time outside the 0 ms to 200 ms
     *   simulation-time freshness window.
     * - Engagement permit gate: the monitor output signal that permits the
     *   driver-assistance candidate to engage active highway driving
     *   assistance upon a driver activation request.
     * - Engagement inhibition gate: the monitor output signal that withholds
     *   engagement of highway driving assistance while the monitor state
     *   forbids activation or before a new driver activation request arrives
     *   after disengagement.
     * - Controlled disengagement trigger: the bounded runtime fallback output
     *   that commands the driver-assistance candidate to cease active highway
     *   driving assistance and triggers a driver handover notification with
     *   exit cause, issuing zero commands to independent emergency braking.
     * - Projected ODD ruleset: the machine-readable monitor ruleset
     *   configuration generated deterministically from the SysML highway ODD
     *   specification alongside the projected ASAM OpenODD artifact, with zero
     *   manual edits after projection.
     * - Monitor status publication: an output message from the runtime ODD
     *   monitor carrying the current monitor state, simulation timestamp and
     *   active engagement inhibition cause or runtime exit cause, emitted on a
     *   status channel separate from collision warnings.
     * - Simulation time: the virtual-vehicle clock in seconds or milliseconds
     *   advancing monotonically during each judged run; every sample time,
     *   freshness limit, classification latency, exit deadline and recovery
     *   interval counts in simulation time.
     * - Run: one closed-loop execution of the runtime ODD monitor on one
     *   highway scenario (SC-ODD-001 to SC-ODD-006) on the pinned simulation
     *   map from monitor startup through scenario completion, ending at least
     *   1.0 s of simulation time after the final departure, observation-loss
     *   or recovery event.
     * - Judged run: a run in which the simulation bench supplies timestamped
     *   COD samples at the 100 ms simulation-time cadence outside injected
     *   observation-loss faults, logs complete monitor input and output traces
     *   with simulation timestamps, and starts active departure or
     *   observation-loss injection only after startup warm-up completes and
     *   active highway driving assistance is engaged where the scenario tests
     *   active driving.
     * - Run set: the reproducible closed-loop verification campaign covering
     *   nominal highway driving (SC-ODD-001), pre-activation inhibition across
     *   each declared ODD attribute (SC-ODD-002), runtime weather, visibility
     *   and illumination exit (SC-ODD-003), runtime speed-ceiling and
     *   zone-boundary exit (SC-ODD-004), pre-activation and active observation
     *   loss covering both invalid samples and stream silence (SC-ODD-005),
     *   and post-exit recovery hysteresis and manual re-engagement
     *   (SC-ODD-006). The run set is judged when every scenario run in the run
     *   set is a judged run.
     * - Monitor run identity: the DE4SDV repository commit and source diff
     *   from which the runtime ODD monitor software and projected ODD ruleset
     *   were built; the Secure Hash Algorithm 256-bit (SHA-256) digest of the
     *   projected ASAM OpenODD artifact file and each projected ODD ruleset
     *   configuration file read by the monitor; and every non-file runtime
     *   setting read by the monitor verbatim.
     */

  requirement <'REQ-ODD-001'> reqLoadDeterministicProjectedODDRuleset : RequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* The runtime ODD monitor shall load operational bounds exclusively from the projected ODD ruleset generated deterministically from the SysML highway ODD specification. */ }
    attribute :>> source = "NEED-ODD-001; oddMonitorRealizationStructureConcern; scope items oddSpecificationInScope, oddProjectionInScope; gap gapODDOpenODDProjectionContractOpen";
    attribute :>> rationale = "This is a design constraint on single-source Operational Design Domain (ODD) configuration provenance. Loading operational bounds exclusively from the deterministic SysML-projected ruleset prevents drift between the modeled highway corridor ODD and runtime monitor evaluation, ensuring no hand-edited parallel ODD copy exists (gapODDOpenODDProjectionContractOpen). Phases 6 to 8 define the projection schema and ruleset loader component (oddMonitorRealizationStructureConcern). This requirement stays platform-neutral and makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when inspection of the Phase 8 realization and the monitor run identity of each judged run of the run set shows that the runtime ODD monitor reads every highway ODD bound solely from the projected ODD ruleset generated deterministically from the SysML highway ODD specification, with zero hard-coded threshold overrides and zero hand-edited parallel ODD copies.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-002'> reqEvaluateCODSampleIntoMonitorStateWithin100Ms : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Upon receiving each COD sample in each run, the runtime ODD monitor shall evaluate the COD sample against the restrictive highway ODD into one monitor state within 100 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-001; oddOperationalStateConcern; scope items oddSpecificationInScope, oddRuntimeMonitorInScope; gap gapODDNumericBoundsAndDeadlinesOpen; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "At the 100 ms simulation-time tick cadence inherited from INC-DRIVING-002 (asmODDBuildsOnDrivingBaseline), evaluating each incoming Current Operational Domain (COD) sample within 100 ms of simulation time keeps monitor state classification synchronized to one simulation tick across roadway class, lane markings, authorized zone, precipitation, visibility range (at least 150 m), daylight illumination, ego speed (at most 113 km/h from gapDeclaredOperatingConditions) and perception health (gapODDNumericBoundsAndDeadlinesOpen). Every evaluation result holds for the simulated environment and configuration only and makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each judged run of the run set, every COD sample received by the runtime ODD monitor yields exactly one monitor state matching the restrictive highway ODD and fresh valid observation rules within 100 ms of simulation time from sample receipt.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-003'> reqPermitEngagementInsideDeclaredHighwayODD : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* When the monitor state is inODD or boundaryWarning and a driver activation request arrives after startup recovery completes, the runtime ODD monitor shall output an engagement permit gate within 200 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-001; oddHighwayAvailabilityConcern; scope item oddRuntimeMonitorInScope; gap gapODDNumericBoundsAndDeadlinesOpen; scenario SC-ODD-001";
    attribute :>> rationale = "Prevents a trivially blocked Operational Design Domain (ODD) monitor from passing inhibition requirements by refusing every activation request. Allowing 200 ms of simulation time covers one 100 ms evaluation tick (REQ-ODD-002) plus one 100 ms gating output tick after startup warm-up completes (gapODDNumericBoundsAndDeadlinesOpen, gapODDCameraPathLossCarryover). Every verdict holds for the simulated configuration only and makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each nominal judged run (SC-ODD-001) once startup recovery completes and the monitor state is inODD or boundaryWarning, each driver activation request produces an engagement permit gate within 200 ms of simulation time.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-004'> reqWithholdEngagementOutsideDeclaredHighwayODD : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* When the monitor state is outOfODD and a driver activation request arrives, the runtime ODD monitor shall output an engagement inhibition gate within 200 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-002; oddHighwayAvailabilityConcern; scope items oddSpecificationInScope, oddRuntimeMonitorInScope; gap gapODDNumericBoundsAndDeadlinesOpen; scenario SC-ODD-002";
    attribute :>> rationale = "Enforces pre-activation Operational Design Domain (ODD) gating across every declared highway attribute (roadway class, lane markings, authorized zone, precipitation, visibility range, ambient illumination and ego speed) whenever a driver requests highway driving assistance outside the restrictive highway ODD (gapODDNumericBoundsAndDeadlinesOpen). The 200 ms of simulation time bound aligns with one 100 ms evaluation tick plus one 100 ms gating tick, with zero engagement permit gates emitted while outOfODD. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each pre-activation inhibition judged run of SC-ODD-002 covering each declared highway ODD attribute outside bounds, each driver activation request while outOfODD produces an engagement inhibition gate within 200 ms of simulation time and zero engagement permit gates.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-005'> reqTriggerControlledDisengagementOnODDDeparture : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* While highway driving assistance is active and a fresh valid observation violates the restrictive highway ODD, the runtime ODD monitor shall issue the controlled disengagement trigger within 300 ms of simulation time after that departing COD sample. */ }
    attribute :>> source = "NEED-ODD-003; oddHighwayAvailabilityConcern; scope item oddRuntimeMonitorInScope; gaps gapODDNumericBoundsAndDeadlinesOpen, gapODDFallbackMechanismOpen; SC-ODD-003, SC-ODD-004";
    attribute :>> rationale = "Resolves the bounded System 1 fallback choice (gapODDFallbackMechanismOpen) as controlled disengagement with driver handover notification, matching Level 2 highway assistance while keeping Minimal Risk Maneuver lateral control out of scope (oddMrmVehicleControlOutOfScope). The ceiling of 300 ms of simulation time covers up to 100 ms for Current Operational Domain (COD) evaluation (REQ-ODD-002) plus 200 ms for disengagement trigger assertion across weather, visibility, illumination, speed-ceiling and zone-boundary departures (gapODDNumericBoundsAndDeadlinesOpen). Every verdict holds for the simulated configuration only and makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each active departure judged run of SC-ODD-003 (precipitation, visibility, illumination) and SC-ODD-004 (ego speed above 113 km/h, zone exit), the runtime ODD monitor issues the controlled disengagement trigger within 300 ms of simulation time after the first fresh valid observation violating the restrictive highway ODD, and issues zero controlled disengagement triggers while the monitor state remains inODD or boundaryWarning.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-006'> reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* When the monitor state is unknownFailClosed and a driver activation request arrives, the runtime ODD monitor shall output an engagement inhibition gate within 200 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-004; oddFailClosedMonitorStateConcern; scope item oddRuntimeMonitorInScope; gaps gapODDNumericBoundsAndDeadlinesOpen, gapODDCameraPathLossCarryover; scenario SC-ODD-005";
    attribute :>> rationale = "Enforces pre-activation fail-closed behavior whenever required Operational Design Domain (ODD) or perception-health observations are stale (age above 200 ms of simulation time), invalid, unknown or unavailable, including during initial startup warm-up when the S-CORE GPU host drops camera images in the first 5 s (GAP-DRIVING-014, gapODDCameraPathLossCarryover). Withholding engagement until startup recovery completes (REQ-ODD-010) prevents ungrounded activation and prevents startup-induced inconclusive verdicts. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each pre-activation judged run of SC-ODD-005 (including startup warm-up, invalid COD samples and stream silence exceeding 200 ms of simulation time), each driver activation request while unknownFailClosed produces an engagement inhibition gate within 200 ms of simulation time and zero engagement permit gates.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-007'> reqTriggerFailClosedDisengagementOnObservationLoss : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* While highway driving assistance is active and observation loss enters unknownFailClosed, the runtime ODD monitor shall issue the controlled disengagement trigger within 200 ms of simulation time after an invalid COD sample or later than 200 ms and at most 400 ms of simulation time after the last fresh valid observation during stream silence. */ }
    attribute :>> source = "NEED-ODD-005; oddFailClosedMonitorStateConcern; scope item oddRuntimeMonitorInScope; gaps gapODDNumericBoundsAndDeadlinesOpen, gapODDFallbackMechanismOpen, gapODDCameraPathLossCarryover; SC-ODD-005";
    attribute :>> rationale = "Derives the 200 ms of simulation time freshness limit from two 100 ms input periods so a single late sample does not trigger a false exit while sustained stream silence expires strictly after 200 ms (gapODDNumericBoundsAndDeadlinesOpen). During stream silence, expiration detection on the next 100 ms evaluation tick (at most 300 ms after the last fresh valid observation) plus trigger assertion within 100 ms yields the (200 ms, 400 ms] window of simulation time; an explicit invalid Current Operational Domain (COD) sample (unknown attribute, false validity flag or non-valid perception health) enters unknownFailClosed within 100 ms and triggers controlled disengagement within 200 ms. Startup warm-up stays separate because System 2 injects SC-ODD-005 active faults only after startup recovery completes and assistance is engaged (gapODDCameraPathLossCarryover). Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each active observation-loss judged run of SC-ODD-005, each explicit invalid COD sample causes the controlled disengagement trigger within 200 ms of simulation time, each stream silence exceeding 200 ms of simulation time causes the controlled disengagement trigger later than 200 ms and at most 400 ms of simulation time after the last fresh valid observation, and zero controlled disengagement triggers occur at or before 200 ms of simulation time after a fresh valid observation.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-008'> reqPublishMonitorStateAndCauseSeparatelyWithin200Ms : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Upon each monitor state transition or engagement inhibition event in each run, the runtime ODD monitor shall emit a monitor status publication identifying the current monitor state and cause within 200 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-006; oddBoundaryObservationExchangeConcern; scope item oddDriverNotificationInScope; gaps gapODDObservabilityOracleVsOnboard, gapODDHmiPresentationBoundaryOpen; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "Informs the occupant of Operational Design Domain (ODD) availability, pre-activation inhibition reason and runtime exit cause within 200 ms of simulation time on a dedicated status channel kept distinct from collision warnings (gapODDHmiPresentationBoundaryOpen). Leaves downstream display rendering on the guest platform outside this monitor boundary while verifying the monitor's own publication contract across every state transition and inhibition event. Separating onboard observable inputs from external world feeds stays open for Phases 6 to 8 and the readiness probe (gapODDObservabilityOracleVsOnboard). Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each judged run of SC-ODD-001 to SC-ODD-006, every monitor state transition and every engagement inhibition event produces a monitor status publication on the dedicated ODD status channel (separate from collision warnings) naming the current monitor state and active cause code within 200 ms of simulation time.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-009'> reqExchangeODDMonitorOutputsOverEclipseSCORE : RequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* The runtime ODD monitor shall exchange engagement permit gates, engagement inhibition gates, controlled disengagement triggers and monitor status publications over the Eclipse S-CORE path toward the driver-assistance candidate and AAOS SDV guest. */ }
    attribute :>> source = "NEED-ODD-003; NEED-ODD-006; scope items oddRuntimeMonitorInScope, oddDriverNotificationInScope; gap gapODDHmiPresentationBoundaryOpen; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "This is a design constraint on the runtime integration boundary over Eclipse S-CORE toward the INC-DRIVING-002 driver-assistance candidate and the Android Automotive Operating System (AAOS) Software-Defined Vehicle (SDV) guest (asmODDBuildsOnDrivingBaseline, Eclipse S-CORE monitoring path concern of NEED-ODD-003). Isolating Eclipse S-CORE and AAOS SDV into REQ-ODD-009 follows Rule 5 so Phase 9 links only REQ-ODD-009 to the features eclipseSCORE and guestAndroidSDV while the remaining twelve requirements stay platform-neutral. AAOS SDV presentation separation from collision warnings waits for Phases 6 to 8 (gapODDHmiPresentationBoundaryOpen). Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each judged run of SC-ODD-001 to SC-ODD-006, inspection of the Phase 8 realization and runtime bus traces confirms that every engagement permit gate, engagement inhibition gate and controlled disengagement trigger traverses Eclipse S-CORE to the driver-assistance candidate and every monitor status publication traverses Eclipse S-CORE toward the AAOS SDV guest.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-010'> reqRestoreEligibilityAfter3SecondsContinuousRecovery : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Following an outOfODD or unknownFailClosed monitor state, the runtime ODD monitor shall restore inODD or boundaryWarning eligibility after fresh valid observations satisfy the restrictive highway ODD continuously for at least 3.0 s and at most 3.5 s of simulation time. */ }
    attribute :>> source = "NEED-ODD-007; oddFailClosedMonitorStateConcern; scope items oddSpecificationInScope, oddRuntimeMonitorInScope; gap gapODDNumericBoundsAndDeadlinesOpen; scenario SC-ODD-006";
    attribute :>> rationale = "Prevents rapid oscillation at highway Operational Design Domain (ODD) boundaries by requiring 3.0 s of simulation time of continuous fresh valid observations inside the restrictive highway ODD before leaving outOfODD or unknownFailClosed (gapODDNumericBoundsAndDeadlinesOpen). Adding the 3.5 s of simulation time upper bound (five 100 ms ticks past 3.0 s) prevents a stuck monitor that never recovers from passing vacuously while keeping recovery hysteresis deterministic for startup warm-up and post-exit recovery in SC-ODD-006. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each recovery judged run of SC-ODD-006 and each startup warm-up, the monitor state stays outOfODD or unknownFailClosed throughout any interval shorter than 3.0 s of simulation time (resetting its timer on any intervening violation or invalid COD sample) and transitions to inODD or boundaryWarning at least 3.0 s and at most 3.5 s of simulation time after continuous fresh valid in-ODD observations begin.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-011'> reqRequireNewDriverRequestAfterControlledDisengagement : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Following each controlled disengagement trigger, the runtime ODD monitor shall maintain engagement inhibition after inODD or boundaryWarning eligibility returns until a new driver activation request arrives after eligibility restoration. */ }
    attribute :>> source = "NEED-ODD-008; oddHighwayAvailabilityConcern; scope item oddRuntimeMonitorInScope; gap gapODDNumericBoundsAndDeadlinesOpen; scenario SC-ODD-006";
    attribute :>> rationale = "Prevents uncommanded automatic re-engagement of highway driving assistance after an Operational Design Domain (ODD) exit or observation-loss disengagement once highway conditions return inside bounds. Separating explicit manual re-engagement from the 3.0 s to 3.5 s recovery hysteresis interval (REQ-ODD-010) makes each post-exit engagement-gating transition independently verifiable in SC-ODD-006. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each recovery judged run of SC-ODD-006 following a controlled disengagement trigger, the runtime ODD monitor outputs zero engagement permit gates upon restoring inODD or boundaryWarning eligibility and outputs an engagement permit gate only after a new driver activation request arrives strictly after eligibility restoration.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-012'> reqIssueZeroCommandsToIndependentEmergencyBrakingPath : RequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Across each monitor state in each run, the runtime ODD monitor shall issue zero commands, gates or state overrides to the independent emergency braking path. */ }
    attribute :>> source = "NEED-ODD-009; out-of-scope item oddAEBSModificationOutOfScope; gap gapODDFallbackMechanismOpen; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "This is a design constraint preserving the protected Autoware Automatic Emergency Braking System (AEBS) application and its independent emergency command path across every Operational Design Domain (ODD) monitor state (oddAEBSModificationOutOfScope, Eclipse S-CORE monitoring path concern of NEED-ODD-009). Because runtime testing alone cannot prove the absence of hidden control paths or dormant write hooks to the protected AEBS path, verification combines static analysis of the Phase 8 realization with bus-trace inspection across SC-ODD-001 to SC-ODD-006. Makes no freedom-from-interference claim and no safety claim.";
    attribute :>> verificationMethod = "analyze";
    attribute :>> successCriteria = "Met when the run set is judged and analysis of the Phase 8 realization together with runtime bus traces across each judged run of SC-ODD-001 to SC-ODD-006 shows zero static interfaces, zero commands, zero engagement gates and zero state overrides from the runtime ODD monitor to the protected AEBS application or emergency command path.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-013'> reqRecordMonitorRunIdentityBeforeFirstSample : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Before evaluating the first COD sample of each run, the runtime ODD monitor shall record the monitor run identity of that run. */ }
    attribute :>> source = "NEED-ODD-010; oddVerdictAndProjectionAssuranceConcern; scope items oddProjectionInScope, oddVerdictEvidenceInScope; gap gapODDOpenODDProjectionContractOpen; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "Binds every pass or fail verdict across SC-ODD-001 to SC-ODD-006 reproducibly to the exact SysML-projected ASAM OpenODD artifact, projected Operational Design Domain (ODD) ruleset files, DE4SDV commit, source diff and verbatim non-file runtime settings that ran, answering oddVerdictAndProjectionAssuranceConcern. Checking out the named commit, applying the source diff and running deterministic projection reproduces every recorded SHA-256 file digest with zero hand-edited parallel ODD copies (gapODDOpenODDProjectionContractOpen). Simulator builds, scenario tables, weather injectors and evaluators belong to System 2 and are bound there (asmODDSimulatedWorldStandsIn). Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when each judged run of the run set records its monitor run identity before the runtime ODD monitor evaluates its first COD sample; when the hashed files match the projected ASAM OpenODD artifact and projected ODD ruleset files named in Phase 8; when checking out the named commit, applying the recorded source diff and running deterministic projection reproduces every recorded SHA-256 digest; and when every recorded non-file runtime setting matches the verbatim setting applied to the run.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  connection loadDeterministicProjectedODDRulesetDerivation : DerivesFromNeed
    connect needEngagementPermittedInsideDeclaredEnvelope to reqLoadDeterministicProjectedODDRuleset;
  connection evaluateCODSampleIntoMonitorStateWithin100MsDerivation : DerivesFromNeed
    connect needEngagementPermittedInsideDeclaredEnvelope to reqEvaluateCODSampleIntoMonitorStateWithin100Ms;
  connection permitEngagementInsideDeclaredHighwayODDDerivation : DerivesFromNeed
    connect needEngagementPermittedInsideDeclaredEnvelope to reqPermitEngagementInsideDeclaredHighwayODD;
  connection withholdEngagementOutsideDeclaredHighwayODDDerivation : DerivesFromNeed
    connect needEngagementWithheldOutsideDeclaredEnvelope to reqWithholdEngagementOutsideDeclaredHighwayODD;
  connection triggerControlledDisengagementOnODDDepartureDerivation : DerivesFromNeed
    connect needBoundedExitOnOperatingEnvelopeDeparture to reqTriggerControlledDisengagementOnODDDeparture;
  connection withholdEngagementWhenMonitorStateIsUnknownFailClosedDerivation : DerivesFromNeed
    connect needEngagementWithheldOnUnobservedConditions to reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed;
  connection triggerFailClosedDisengagementOnObservationLossDerivation : DerivesFromNeed
    connect needBoundedFailClosedExitOnUnobservedConditions to reqTriggerFailClosedDisengagementOnObservationLoss;
  connection publishMonitorStateAndCauseSeparatelyWithin200MsDerivation : DerivesFromNeed
    connect needOccupantNotificationOfEnvelopeStateAndCause to reqPublishMonitorStateAndCauseSeparatelyWithin200Ms;
  connection exchangeODDMonitorOutputsOverEclipseSCOREDerivation : DerivesFromNeed
    connect needBoundedExitOnOperatingEnvelopeDeparture to reqExchangeODDMonitorOutputsOverEclipseSCORE;
  connection restoreEligibilityAfter3SecondsContinuousRecoveryDerivation : DerivesFromNeed
    connect needStableEligibilityRecoveryAfterEnvelopeReturn to reqRestoreEligibilityAfter3SecondsContinuousRecovery;
  connection requireNewDriverRequestAfterControlledDisengagementDerivation : DerivesFromNeed
    connect needExplicitDriverRequestForReEngagementAfterExit to reqRequireNewDriverRequestAfterControlledDisengagement;
  connection issueZeroCommandsToIndependentEmergencyBrakingPathDerivation : DerivesFromNeed
    connect needIndependentEmergencyBrakingUnaltered to reqIssueZeroCommandsToIndependentEmergencyBrakingPath;
  connection recordMonitorRunIdentityBeforeFirstSampleDerivation : DerivesFromNeed
    connect needMonitorIdentifiesProjectedODDAndConfigurationPerRun to reqRecordMonitorRunIdentityBeforeFirstSample;

  /* Rule 5 of the increment workflow (dependency form, phase 9, owner
   * decision of 2026-12-06): oddComplianceMonitorSystem brings visionPilot
   * from the framing. Only REQ-ODD-009 names Eclipse S-CORE and the AAOS SDV
   * guest, so it carries two dependencies on eclipseSCORE and
   * guestAndroidSDV. The remaining twelve requirements carry zero feature
   * links of their own. Under the future single-link binding form of ADR
   * 0027, that two-feature pair returns to the owner for migration. */
  dependency reqExchangeODDMonitorOutputsOverEclipseSCOREOnEclipseSCORE
    from reqExchangeODDMonitorOutputsOverEclipseSCORE
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::eclipseSCORE;
  dependency reqExchangeODDMonitorOutputsOverEclipseSCOREOnGuestAndroidSDV
    from reqExchangeODDMonitorOutputsOverEclipseSCORE
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::guestAndroidSDV;

  comment oddBoundsAndFallbackFixedInPhase5 about DE4SDV_ODDMonitoringFraming::gapODDNumericBoundsAndDeadlinesOpen
    /*
     * What phase 5 fixes of gapODDNumericBoundsAndDeadlinesOpen,
     * gapODDFallbackMechanismOpen and gapODDCameraPathLossCarryover, and what
     * stays open. Fixed in Phase 5: restrictive highway ODD bounds (motorway
     * or divided highway, clear lane markings, inside or approaching
     * authorized zone, none or light rain, visibility at least 150 m,
     * daylight, ego speed at most 113 km/h), 100 ms simulation-time evaluation
     * latency (REQ-ODD-002), 200 ms simulation-time freshness ceiling and
     * pre-activation or status latency (REQ-ODD-003, REQ-ODD-004, REQ-ODD-006,
     * REQ-ODD-008), controlled disengagement with driver handover notification
     * within 300 ms on ODD departure (REQ-ODD-005) and within 200 ms after an
     * invalid sample or later than 200 ms and at most 400 ms during stream
     * silence (REQ-ODD-007), 3.0 s to 3.5 s continuous recovery hysteresis
     * (REQ-ODD-010) with mandatory new driver request (REQ-ODD-011), and
     * startup warm-up separation by holding unknownFailClosed until initial
     * recovery completes. Open: Town06_Opt attribute observability and
     * empirical feasibility via readiness probe (owner and verification
     * engineer), concrete Phase 6 to 8 functional and physical architecture
     * allocation (system architect), and ASAM OpenODD projection schema layout
     * (gapODDOpenODDProjectionContractOpen).
     */

  comment oddSystem2ObligationsOfPhase5 about DE4SDV_ODDMonitoringFraming::gapODDObservabilityOracleVsOnboard
    /*
     * System 2 obligations for gapODDObservabilityOracleVsOnboard,
     * gapODDOpenODDProjectionContractOpen and gapODDCameraPathLossCarryover.
     * The simulation bench (oddMonitoringVerificationEnvironment) supplies
     * timestamped COD samples at 100 ms simulation-time cadence outside
     * injected faults, tags external world-state injection separately from
     * onboard sensing so no onboard meteorological perception claim is made,
     * injects SC-ODD-005 active faults only after startup warm-up completes
     * and active assistance is engaged, runs each scenario at least 1.0 s past
     * its final departure or fault event (and at least 4.0 s past return
     * inside bounds in SC-ODD-006), records complete input and output traces
     * with simulation timestamps, and binds simulator build and scenario
     * tables alongside the System 1 monitor run identity. Owner: verification
     * engineer and System 2 bench builder.
     */

  /* ─────────────────────────────── Views ─────────────────────────────── */

  concern oddMonitoringNeedsConcern : StakeholderNeedsConcern {
    doc /*
     * Systems engineers and product-line engineers need the stakeholder needs
     * of the runtime ODD monitor with their statements and sources. They also
     * need the planned stakeholder review of each to judge whether the needs
     * cover the concerns of phase 1.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  view oddMonitoringNeedsView : TVD::TableView {
    viewpoint selectedODDNeedsViewpoint : StakeholderRequirementDefinitionViewpoint {
      frame oddMonitoringNeedsConcern;
    }

    expose needEngagementPermittedInsideDeclaredEnvelope;
    expose needEngagementWithheldOutsideDeclaredEnvelope;
    expose needBoundedExitOnOperatingEnvelopeDeparture;
    expose needEngagementWithheldOnUnobservedConditions;
    expose needBoundedFailClosedExitOnUnobservedConditions;
    expose needOccupantNotificationOfEnvelopeStateAndCause;
    expose needStableEligibilityRecoveryAfterEnvelopeReturn;
    expose needExplicitDriverRequestForReEngagementAfterExit;
    expose needIndependentEmergencyBrakingUnaltered;
    expose needMonitorIdentifiesProjectedODDAndConfigurationPerRun;
    filter @ SysML::RequirementUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 300;
    view ID :> columnViews {
      attribute :>> featureToRender = CT::reqId;
    }
    view Need :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view Statement :> columnViews {
      attribute :>> featureToRender = CT::constraintLanguage {
        attribute constraintName = "statement";
        attribute constraintType = CL::ConT::required;
        attribute constraintLanguage = "English";
      }
    }
    view Source :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "source";
      }
    }
  }

  view oddMonitoringNeedValidationView : TVD::TableView {
    viewpoint selectedODDNeedValidationViewpoint : StakeholderRequirementDefinitionViewpoint {
      frame oddMonitoringNeedsConcern;
    }

    expose engagementPermissionValidationPlan;
    expose engagementWithholdingValidationPlan;
    expose envelopeExitValidationPlan;
    expose failClosedWithholdingValidationPlan;
    expose failClosedExitValidationPlan;
    expose occupantNotificationValidationPlan;
    expose eligibilityRecoveryValidationPlan;
    expose manualReEngagementValidationPlan;
    expose emergencyBrakingIndependenceValidationPlan;
    expose oddRunIdentityValidationPlan;
    filter @ SysML::OccurrenceUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 300;
    view Plan :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view Review :> columnViews {
      attribute :>> featureToRender = CT::documentation;
    }
  }

  concern oddMonitoringRequirementTraceConcern : RequirementTraceConcern {
    doc /*
     * Verification engineers and open-source reviewers need each requirement
     * of the runtime ODD monitor traced to the need it derives from. Each
     * entry shows source, rationale, verification method and success criteria
     * to judge Phase 4 need coverage and verifiability. No framing concern
     * names this table, while oddVerdictAndProjectionAssuranceConcern asks for
     * a measured pass or fail verdict for each requirement here.
     */
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view oddMonitoringRequirementsView : TVD::TableView {
    viewpoint selectedODDRequirementDefinitionViewpoint : SystemRequirementDefinitionViewpoint {
      frame oddMonitoringRequirementTraceConcern;
    }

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
    filter @ SysML::RequirementUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 500;
    view ID :> columnViews {
      attribute :>> featureToRender = CT::reqId;
    }
    view Requirement :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view Statement :> columnViews {
      attribute :>> featureToRender = CT::constraintLanguage {
        attribute constraintName = "statement";
        attribute constraintType = CL::ConT::required;
        attribute constraintLanguage = "English";
      }
    }
    view Source :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "source";
      }
    }
    view Rationale :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "rationale";
      }
    }
    view Method :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationMethod";
      }
    }
    view Criteria :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "successCriteria";
      }
    }
  }
}

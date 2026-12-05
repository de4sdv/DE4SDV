/*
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
}

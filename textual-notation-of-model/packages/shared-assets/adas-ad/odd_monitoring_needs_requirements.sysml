/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/odd/. Baseline record:
 * configuration-management/baselines/bl-odd-001-p11.md.
 * No change to need or requirement statements or success criteria. No new
 * run or verdict.
 *
 * DE4SDV Operational Design Domain (ODD) monitoring stakeholder needs and
 * requirements.
 *
 * The runtime ODD compliance monitor serves ten stakeholder needs
 * (NEED-ODD-001 to NEED-ODD-010). Each states one expectation of the
 * parties the monitor serves, without purpose clauses or bare acronyms.
 * Each source starts with the concern from which the need derives. Each
 * planned stakeholder review (SC-ODD-007 to SC-ODD-016) covers the
 * operational scenarios of one need.
 *
 * Five concerns raise reviewer questions. The need names each concern in
 * its source and rationale. The planned review asks its question.
 * - SC-ODD-007 covers operational states and monitor realization.
 * - SC-ODD-009 and SC-ODD-015 cover the Eclipse S-CORE exchanges, AAOS SDV
 *   delivery and independence of the protected AEBS path.
 * - SC-ODD-010, SC-ODD-011 and SC-ODD-013 cover pre-activation gating,
 *   freshness supervision, exit triggering and recovery hysteresis.
 * - SC-ODD-012 covers boundary exchanges.
 *
 * Thirteen requirements (REQ-ODD-001 to REQ-ODD-013) derive from those
 * ten needs. Each has one subject, the runtime ODD monitor, one
 * DerivesFromNeed link, one verification method and explicit success
 * criteria. The terms and requirements below specify the candidate highway
 * bounds and simulation-time limits. Only REQ-ODD-009 names Eclipse S-CORE
 * and AAOS SDV. The other twelve requirements stay platform-neutral.
 *
 * No hardware sensor, on-road, safety, SOTIF, compliance or product-line
 * admission claim is made.
 */

package DE4SDV_ODDMonitoringNeedsRequirements {
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_TraceVocabulary::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_ODDMonitoringSystem::oddVerdictAndProjectionAssuranceConcern;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* Stakeholder needs. */

  requirement <'NEED-ODD-001'> needEngagementPermittedInsideDeclaredEnvelope : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to permit highway driving assistance engagement upon a driver request when each declared highway corridor condition, operating condition and observation-validity precondition holds. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, oddOperationalStateConcern, oddMonitorRealizationStructureConcern, highwayCorridorODD, assumptions asmODDBuildsOnDrivingBaseline and asmODDDeclaredBoundsSufficient, gap gapODDProductLineAdmissionOpen, scenario SC-ODD-001";
    attribute :>> rationale = "Permitting engagement of the INC-DRIVING-002 driver-assistance candidate inside the declared highway Operational Design Domain (ODD) prevents a trivially blocked monitor (asmODDBuildsOnDrivingBaseline). Activation depends on roadway class, lane markings, authorized zone, precipitation, visibility, illumination, ego speed and perception health (asmODDDeclaredBoundsSufficient). The requirements specify numeric thresholds and deterministic loading of the projected ruleset. SC-ODD-007 examines highway operational states (oddOperationalStateConcern) and the physical and software elements that realize the monitor and load the ruleset (oddMonitorRealizationStructureConcern). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim (gapODDProductLineAdmissionOpen).";
  }

  requirement <'NEED-ODD-002'> needEngagementWithheldOutsideDeclaredEnvelope : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to withhold highway driving assistance engagement upon a driver request when a declared highway corridor condition or operating condition lies outside the declared envelope. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, highwayCorridorODD, assumptions asmODDBuildsOnDrivingBaseline and asmODDDeclaredBoundsSufficient, scenario SC-ODD-002";
    attribute :>> rationale = "NEED-ODD-001 permits engagement when declared highway conditions hold. This need adds pre-activation withholding whenever a declared corridor or operating condition lies outside the Operational Design Domain (ODD) envelope (asmODDBuildsOnDrivingBaseline, asmODDDeclaredBoundsSufficient). Separating withholding from in-envelope permission makes out-of-envelope rejection independently verifiable. This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim.";
  }

  requirement <'NEED-ODD-003'> needBoundedExitOnOperatingEnvelopeDeparture : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to initiate a bounded exit transition of active highway driving assistance when a declared highway corridor condition or operating condition leaves the declared envelope. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, oddScoreMonitorAndNotificationPathConcern, highwayCorridorODD, assumption asmODDBuildsOnDrivingBaseline, scenarios SC-ODD-003 and SC-ODD-004";
    attribute :>> rationale = "NEED-ODD-001 and NEED-ODD-002 govern pre-activation gating. During active assistance, an environmental, speed or zone departure from the Operational Design Domain (ODD) envelope calls for bounded exit initiation (asmODDBuildsOnDrivingBaseline). The requirements specify the exit deadline and controlled disengagement. NEED-ODD-009 separately protects independent emergency braking. SC-ODD-009 examines Eclipse S-CORE exchanges of Current Operational Domain (COD) observations, engagement gates, fallback triggers and AAOS SDV notifications (oddScoreMonitorAndNotificationPathConcern). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim.";
  }

  requirement <'NEED-ODD-004'> needEngagementWithheldOnUnobservedConditions : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to withhold highway driving assistance engagement upon a driver request when a required operating-condition observation or perception-health observation is stale or unavailable. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, oddFailClosedMonitorStateConcern, assumption asmODDDeclaredBoundsSufficient, scenario SC-ODD-005";
    attribute :>> rationale = "NEED-ODD-002 withholds engagement when observed conditions lie outside the Operational Design Domain (ODD) envelope. This need also withholds engagement when required observations are stale or unavailable (asmODDDeclaredBoundsSufficient). The monitor cannot assume envelope satisfaction without fresh evidence. Startup warm-up differs from runtime perception loss. SC-ODD-010 examines pre-activation gating in the platform-independent unknown fail-closed monitor state (oddFailClosedMonitorStateConcern). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim.";
  }

  requirement <'NEED-ODD-005'> needBoundedFailClosedExitOnUnobservedConditions : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to initiate a bounded fail-closed exit transition of active highway driving assistance when a required operating-condition observation or perception-health observation becomes stale or unavailable. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, oddFailClosedMonitorStateConcern, assumption asmODDDeclaredBoundsSufficient, scenario SC-ODD-005";
    attribute :>> rationale = "NEED-ODD-004 withholds initial engagement under observation loss. During active driving, stale or unavailable Operational Design Domain (ODD) or perception-health observations require fail-closed exit initiation (asmODDDeclaredBoundsSufficient). Freshness and controlled disengagement deadlines distinguish active observation loss from startup warm-up. SC-ODD-011 examines platform-independent fail-closed monitor states across freshness supervision and exit triggering (oddFailClosedMonitorStateConcern). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim.";
  }

  requirement <'NEED-ODD-006'> needOccupantNotificationOfEnvelopeStateAndCause : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    require constraint statement { language "English" /* The vehicle occupants need the runtime Operational Design Domain monitor to publish declared envelope availability, engagement inhibition cause and runtime exit cause distinctly from collision warnings. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, oddBoundaryObservationExchangeConcern, ODDStatusPresentation, gap gapODDObservabilityOracleVsOnboard, scenarios SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "Vehicle occupants need to distinguish Operational Design Domain (ODD) availability, engagement inhibition and runtime exit causes from independent collision warnings. The monitor sends status for separate presentation on the AAOS SDV guest. External world-state feeds are distinct from onboard observations (gapODDObservabilityOracleVsOnboard). Driver attention monitoring and override ergonomics remain outside the monitor boundary. SC-ODD-012 examines exchanges of observations, health metadata, activation requests, fallback triggers and separate driver notifications (oddBoundaryObservationExchangeConcern). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim.";
  }

  requirement <'NEED-ODD-007'> needStableEligibilityRecoveryAfterEnvelopeReturn : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to restore highway driving assistance eligibility after an envelope departure or observation loss only after each declared highway corridor condition, operating condition and observation-validity precondition holds continuously across a bounded recovery interval. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, oddFailClosedMonitorStateConcern, highwayCorridorODD, assumption asmODDDeclaredBoundsSufficient, scenario SC-ODD-006";
    attribute :>> rationale = "NEED-ODD-003 and NEED-ODD-005 govern departure from the Operational Design Domain (ODD) envelope and observation loss. Restoring eligibility requires continuous satisfaction of the declared highway conditions with valid observations throughout a bounded recovery interval (asmODDDeclaredBoundsSufficient). This hysteresis avoids oscillation near boundary limits. SC-ODD-013 examines recovery hysteresis in the platform-independent fail-closed monitor state machine (oddFailClosedMonitorStateConcern). NEED-ODD-008 separately requires explicit driver re-engagement. This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim.";
  }

  requirement <'NEED-ODD-008'> needExplicitDriverRequestForReEngagementAfterExit : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to require a new driver activation request before permitting highway driving assistance re-engagement after an envelope departure or observation loss. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, assumption asmODDBuildsOnDrivingBaseline, scenario SC-ODD-006";
    attribute :>> rationale = "NEED-ODD-007 governs when Operational Design Domain (ODD) eligibility returns after exit or observation loss. Restored eligibility must not cause uncommanded re-engagement without a fresh driver activation request (asmODDBuildsOnDrivingBaseline). Separating manual re-engagement from recovery hysteresis makes each obligation independently verifiable. This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim.";
  }

  requirement <'NEED-ODD-009'> needIndependentEmergencyBrakingUnaltered : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* The vehicle occupants and road users need the runtime Operational Design Domain monitor to leave independent emergency braking unaltered across highway operation. */ }
    attribute :>> source = "oddHighwayAvailabilityConcern, oddScoreMonitorAndNotificationPathConcern, protectedAEBSPath, assumption asmODDBuildsOnDrivingBaseline, scenarios SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "The protected Autoware AEBS application and its independent emergency command path must remain unaltered in every Operational Design Domain (ODD) monitor state (asmODDBuildsOnDrivingBaseline). A separate non-interference obligation covers pre-activation, active assistance, exit, observation loss and recovery, rather than exit alone. SC-ODD-015 examines independence of the protected AEBS path from the Eclipse S-CORE monitoring and notification path (oddScoreMonitorAndNotificationPathConcern). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim.";
  }

  requirement <'NEED-ODD-010'> needMonitorIdentifiesProjectedODDAndConfigurationPerRun : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    require constraint statement { language "English" /* The product-line engineers and verification engineers need the runtime Operational Design Domain monitor to identify on each run the active projected Operational Design Domain specification, monitor ruleset configuration and revision. */ }
    attribute :>> source = "oddVerdictAndProjectionAssuranceConcern, assumption asmODDDeclaredBoundsSufficient, gap gapODDProductLineAdmissionOpen, scenarios SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "System 2 limits the measured verdicts to highway simulation on Town06_Opt for one configuration. Each requirement has a pass or fail verdict. The declared inputs suffice only with health and freshness checks and fail-closed handling (asmODDDeclaredBoundsSufficient). Identifying the active SysML-projected Operational Design Domain (ODD) specification, monitor ruleset configuration and revision on each run binds the verdict to what ran. Startup camera loss is distinct from active faults. Simulation hosts, weather injectors, projection scripts and evaluators belong to System 2. This need covers only what the runtime ODD monitor identifies. Every verdict holds for the simulated configuration only and carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim (gapODDProductLineAdmissionOpen).";
  }

  /* Planned stakeholder reviews. */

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
     * (gapODDProductLineAdmissionOpen)?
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
     * INC-DRIVING-002 candidate?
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
     * fail-closed monitor state?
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
     * supervision and exit triggering?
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
     * collision warnings?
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
     * monitor state machine?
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
     * unaltered?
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
     * simulator build and Town06_Opt single-configuration limits? Does every
     * pass or fail verdict remain an honest outcome with no hardware
     * sensor, on-road, safety, SOTIF or product-line admission claim
     * (gapODDProductLineAdmissionOpen)?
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

  /* Requirements. */

  comment termsOfTheODDMonitoringRequirements
    /*
     * Terms of the requirements of the runtime ODD monitor below, which the
     * needs above use in the same sense.
     * - Runtime ODD monitor: the system of interest, namely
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
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* The runtime ODD monitor shall load operational bounds exclusively from the projected ODD ruleset generated deterministically from the SysML highway ODD specification. */ }
    attribute :>> source = "NEED-ODD-001; oddMonitorRealizationStructureConcern; highwayCorridorODD";
    attribute :>> rationale = "This is a design constraint on single-source Operational Design Domain (ODD) configuration provenance. Loading operational bounds exclusively from the deterministic SysML-projected ruleset prevents drift between the modeled highway corridor ODD and runtime monitor evaluation, ensuring no hand-edited parallel ODD copy exists. The architecture specifies the projection schema and ruleset loader component (oddMonitorRealizationStructureConcern). This requirement stays platform-neutral and makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when inspection of the Phase 8 realization and the monitor run identity of each judged run of the run set shows that the runtime ODD monitor reads every highway ODD bound solely from the projected ODD ruleset generated deterministically from the SysML highway ODD specification, with zero hard-coded threshold overrides and zero hand-edited parallel ODD copies.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-002'> reqEvaluateCODSampleIntoMonitorStateWithin100Ms : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Upon receiving each COD sample in each run, the runtime ODD monitor shall evaluate the COD sample against the restrictive highway ODD into one monitor state within 100 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-001; oddOperationalStateConcern; highwayCorridorODD; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "At the 100 ms simulation-time tick cadence inherited from INC-DRIVING-002 (asmODDBuildsOnDrivingBaseline), evaluating each incoming Current Operational Domain (COD) sample within 100 ms of simulation time keeps monitor state classification synchronized to one simulation tick across roadway class, lane markings, authorized zone, precipitation, visibility range (at least 150 m), daylight illumination, ego speed (at most 113 km/h from gapDeclaredOperatingConditions) and perception health. Every evaluation result holds for the simulated environment and configuration only and makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each judged run of the run set, every COD sample received by the runtime ODD monitor yields exactly one monitor state matching the restrictive highway ODD and fresh valid observation rules within 100 ms of simulation time from sample receipt.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-003'> reqPermitEngagementInsideDeclaredHighwayODD : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* When the monitor state is inODD or boundaryWarning and a driver activation request arrives after startup recovery completes, the runtime ODD monitor shall output an engagement permit gate within 200 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-001; oddHighwayAvailabilityConcern; scenario SC-ODD-001";
    attribute :>> rationale = "Prevents a trivially blocked Operational Design Domain (ODD) monitor from passing inhibition requirements by refusing every activation request. Allowing 200 ms of simulation time covers one 100 ms evaluation tick (REQ-ODD-002) plus one 100 ms gating output tick after startup warm-up completes. Every verdict holds for the simulated configuration only and makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each nominal judged run (SC-ODD-001) once startup recovery completes and the monitor state is inODD or boundaryWarning, each driver activation request produces an engagement permit gate within 200 ms of simulation time.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-004'> reqWithholdEngagementOutsideDeclaredHighwayODD : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* When the monitor state is outOfODD and a driver activation request arrives, the runtime ODD monitor shall output an engagement inhibition gate within 200 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-002; oddHighwayAvailabilityConcern; highwayCorridorODD; scenario SC-ODD-002";
    attribute :>> rationale = "Enforces pre-activation Operational Design Domain (ODD) gating across every declared highway attribute (roadway class, lane markings, authorized zone, precipitation, visibility range, ambient illumination and ego speed) whenever a driver requests highway driving assistance outside the restrictive highway ODD. The 200 ms of simulation time bound aligns with one 100 ms evaluation tick plus one 100 ms gating tick, with zero engagement permit gates emitted while outOfODD. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each pre-activation inhibition judged run of SC-ODD-002 covering each declared highway ODD attribute outside bounds, each driver activation request while outOfODD produces an engagement inhibition gate within 200 ms of simulation time and zero engagement permit gates.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-005'> reqTriggerControlledDisengagementOnODDDeparture : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* While highway driving assistance is active and a fresh valid observation violates the restrictive highway ODD, the runtime ODD monitor shall issue the controlled disengagement trigger within 300 ms of simulation time after that departing COD sample. */ }
    attribute :>> source = "NEED-ODD-003; oddHighwayAvailabilityConcern; SC-ODD-003, SC-ODD-004";
    attribute :>> rationale = "The bounded System 1 fallback uses controlled disengagement with driver handover notification, matching Level 2 highway assistance while keeping Minimal Risk Maneuver lateral control out of scope. The ceiling of 300 ms of simulation time covers up to 100 ms for Current Operational Domain (COD) evaluation (REQ-ODD-002) plus 200 ms for disengagement trigger assertion across weather, visibility, illumination, speed-ceiling and zone-boundary departures. Every verdict holds for the simulated configuration only and makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each active departure judged run of SC-ODD-003 (precipitation, visibility, illumination) and SC-ODD-004 (ego speed above 113 km/h, zone exit), the runtime ODD monitor issues the controlled disengagement trigger within 300 ms of simulation time after the first fresh valid observation violating the restrictive highway ODD, and issues zero controlled disengagement triggers while the monitor state remains inODD or boundaryWarning.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-006'> reqWithholdEngagementWhenMonitorStateIsUnknownFailClosed : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* When the monitor state is unknownFailClosed and a driver activation request arrives, the runtime ODD monitor shall output an engagement inhibition gate within 200 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-004; oddFailClosedMonitorStateConcern; scenario SC-ODD-005";
    attribute :>> rationale = "Enforces pre-activation fail-closed behavior whenever required Operational Design Domain (ODD) or perception-health observations are stale (age above 200 ms of simulation time), invalid, unknown or unavailable, including during initial startup warm-up when the S-CORE GPU host drops camera images in the first 5 s (GAP-DRIVING-014). Withholding engagement until startup recovery completes (REQ-ODD-010) prevents ungrounded activation and prevents startup-induced inconclusive verdicts. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each pre-activation judged run of SC-ODD-005 (including startup warm-up, invalid COD samples and stream silence exceeding 200 ms of simulation time), each driver activation request while unknownFailClosed produces an engagement inhibition gate within 200 ms of simulation time and zero engagement permit gates.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-007'> reqTriggerFailClosedDisengagementOnObservationLoss : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* While highway driving assistance is active and observation loss enters unknownFailClosed, the runtime ODD monitor shall issue the controlled disengagement trigger within 200 ms of simulation time after an invalid COD sample or later than 200 ms and at most 400 ms of simulation time after the last fresh valid observation during stream silence. */ }
    attribute :>> source = "NEED-ODD-005; oddFailClosedMonitorStateConcern; SC-ODD-005";
    attribute :>> rationale = "Derives the 200 ms of simulation time freshness limit from two 100 ms input periods so a single late sample does not trigger a false exit while sustained stream silence expires strictly after 200 ms. During stream silence, expiration detection on the next 100 ms evaluation tick (at most 300 ms after the last fresh valid observation) plus trigger assertion within 100 ms yields the (200 ms, 400 ms] window of simulation time; an explicit invalid Current Operational Domain (COD) sample (unknown attribute, false validity flag or non-valid perception health) enters unknownFailClosed within 100 ms and triggers controlled disengagement within 200 ms. Startup warm-up stays separate because System 2 injects SC-ODD-005 active faults only after startup recovery completes and assistance is engaged. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each active observation-loss judged run of SC-ODD-005, each explicit invalid COD sample causes the controlled disengagement trigger within 200 ms of simulation time, each stream silence exceeding 200 ms of simulation time causes the controlled disengagement trigger later than 200 ms and at most 400 ms of simulation time after the last fresh valid observation, and zero controlled disengagement triggers occur at or before 200 ms of simulation time after a fresh valid observation.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-008'> reqPublishMonitorStateAndCauseSeparatelyWithin200Ms : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Upon each monitor state transition or engagement inhibition event in each run, the runtime ODD monitor shall emit a monitor status publication identifying the current monitor state and cause within 200 ms of simulation time. */ }
    attribute :>> source = "NEED-ODD-006; oddBoundaryObservationExchangeConcern; ODDStatusPresentation; gap gapODDObservabilityOracleVsOnboard; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "Informs the occupant of Operational Design Domain (ODD) availability, pre-activation inhibition reason and runtime exit cause within 200 ms of simulation time on a dedicated status channel kept distinct from collision warnings. Leaves downstream display rendering on the guest platform outside this monitor boundary while verifying the monitor's own publication contract across every state transition and inhibition event. External world feeds remain distinct from onboard observable inputs (gapODDObservabilityOracleVsOnboard). Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each judged run of SC-ODD-001 to SC-ODD-006, every monitor state transition and every engagement inhibition event produces a monitor status publication on the dedicated ODD status channel (separate from collision warnings) naming the current monitor state and active cause code within 200 ms of simulation time.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-009'> reqExchangeODDMonitorOutputsOverEclipseSCORE : RequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* The runtime ODD monitor shall exchange engagement permit gates, engagement inhibition gates, controlled disengagement triggers and monitor status publications over the Eclipse S-CORE path toward the driver-assistance candidate and AAOS SDV guest. */ }
    attribute :>> source = "NEED-ODD-003; NEED-ODD-006; ODDStatusPresentation; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "This is a design constraint on the runtime integration boundary over Eclipse S-CORE toward the INC-DRIVING-002 driver-assistance candidate and the Android Automotive Operating System (AAOS) Software-Defined Vehicle (SDV) guest (asmODDBuildsOnDrivingBaseline, Eclipse S-CORE monitoring path concern of NEED-ODD-003). Isolating Eclipse S-CORE and AAOS SDV into REQ-ODD-009 follows Rule 5 so only REQ-ODD-009 links directly to the features eclipseSCORE and guestAndroidSDV while the remaining twelve requirements stay platform-neutral. The AAOS SDV presentation role keeps monitor status distinct from collision warnings. This requirement covers transport, not display rendering. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each judged run of SC-ODD-001 to SC-ODD-006, inspection of the Phase 8 realization and runtime bus traces confirms that every engagement permit gate, engagement inhibition gate and controlled disengagement trigger traverses Eclipse S-CORE to the driver-assistance candidate and every monitor status publication traverses Eclipse S-CORE toward the AAOS SDV guest.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-010'> reqRestoreEligibilityAfter3SecondsContinuousRecovery : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Following an outOfODD or unknownFailClosed monitor state, the runtime ODD monitor shall restore inODD or boundaryWarning eligibility after fresh valid observations satisfy the restrictive highway ODD continuously for at least 3.0 s and at most 3.5 s of simulation time. */ }
    attribute :>> source = "NEED-ODD-007; oddFailClosedMonitorStateConcern; highwayCorridorODD; scenario SC-ODD-006";
    attribute :>> rationale = "Prevents rapid oscillation at highway Operational Design Domain (ODD) boundaries by requiring 3.0 s of simulation time of continuous fresh valid observations inside the restrictive highway ODD before leaving outOfODD or unknownFailClosed. Adding the 3.5 s of simulation time upper bound (five 100 ms ticks past 3.0 s) prevents a stuck monitor that never recovers from passing vacuously while keeping recovery hysteresis deterministic for startup warm-up and post-exit recovery in SC-ODD-006. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each recovery judged run of SC-ODD-006 and each startup warm-up, the monitor state stays outOfODD or unknownFailClosed throughout any interval shorter than 3.0 s of simulation time (resetting its timer on any intervening violation or invalid COD sample) and transitions to inODD or boundaryWarning at least 3.0 s and at most 3.5 s of simulation time after continuous fresh valid in-ODD observations begin.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-011'> reqRequireNewDriverRequestAfterControlledDisengagement : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Following each controlled disengagement trigger, the runtime ODD monitor shall maintain engagement inhibition after inODD or boundaryWarning eligibility returns until a new driver activation request arrives after eligibility restoration. */ }
    attribute :>> source = "NEED-ODD-008; oddHighwayAvailabilityConcern; scenario SC-ODD-006";
    attribute :>> rationale = "Prevents uncommanded automatic re-engagement of highway driving assistance after an Operational Design Domain (ODD) exit or observation-loss disengagement once highway conditions return inside bounds. Separating explicit manual re-engagement from the 3.0 s to 3.5 s recovery hysteresis interval (REQ-ODD-010) makes each post-exit engagement-gating transition independently verifiable in SC-ODD-006. Makes no hardware sensor claim and no safety claim.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each recovery judged run of SC-ODD-006 following a controlled disengagement trigger, the runtime ODD monitor outputs zero engagement permit gates upon restoring inODD or boundaryWarning eligibility and outputs an engagement permit gate only after a new driver activation request arrives strictly after eligibility restoration.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-012'> reqIssueZeroCommandsToIndependentEmergencyBrakingPath : RequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Across each monitor state in each run, the runtime ODD monitor shall issue zero commands, gates or state overrides to the independent emergency braking path. */ }
    attribute :>> source = "NEED-ODD-009; protectedAEBSPath; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "This is a design constraint preserving the protected Autoware Automatic Emergency Braking System (AEBS) application and its independent emergency command path across every Operational Design Domain (ODD) monitor state (Eclipse S-CORE monitoring path concern of NEED-ODD-009). Because runtime testing alone cannot prove the absence of hidden control paths or dormant write hooks to the protected AEBS path, verification combines static analysis of the physical and software realization with bus-trace inspection across SC-ODD-001 to SC-ODD-006. Makes no freedom-from-interference claim and no safety claim.";
    attribute :>> verificationMethod = "analyze";
    attribute :>> successCriteria = "Met when the run set is judged and analysis of the Phase 8 realization together with runtime bus traces across each judged run of SC-ODD-001 to SC-ODD-006 shows zero static interfaces, zero commands, zero engagement gates and zero state overrides from the runtime ODD monitor to the protected AEBS application or emergency command path.";
    attribute :>> verificationStatus = VVStatus::Completed;
  }

  requirement <'REQ-ODD-013'> reqRecordMonitorRunIdentityBeforeFirstSample : FunctionalRequirementCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem;
    require constraint statement { language "English" /* Before evaluating the first COD sample of each run, the runtime ODD monitor shall record the monitor run identity of that run. */ }
    attribute :>> source = "NEED-ODD-010; oddVerdictAndProjectionAssuranceConcern; SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "Binds every pass or fail verdict across SC-ODD-001 to SC-ODD-006 reproducibly to the exact SysML-projected ASAM OpenODD artifact, projected Operational Design Domain (ODD) ruleset files, DE4SDV commit, source diff and verbatim non-file runtime settings that ran, answering oddVerdictAndProjectionAssuranceConcern. Checking out the named commit, applying the source diff and running deterministic projection reproduces every recorded SHA-256 file digest with zero hand-edited parallel ODD copies. Simulator builds, scenario tables, weather injectors and evaluators belong to System 2 and are bound there. Makes no hardware sensor claim and no safety claim.";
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

  /* Rule 5: oddComplianceMonitorSystem depends on visionPilot. Only
   * REQ-ODD-009 names Eclipse S-CORE and the AAOS SDV guest, so only that
   * requirement depends directly on eclipseSCORE and guestAndroidSDV.
   * The two dependencies do not constitute a single ADR 0027 binding. */
  dependency reqExchangeODDMonitorOutputsOverEclipseSCOREOnEclipseSCORE
    from reqExchangeODDMonitorOutputsOverEclipseSCORE
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::eclipseSCORE;
  dependency reqExchangeODDMonitorOutputsOverEclipseSCOREOnGuestAndroidSDV
    from reqExchangeODDMonitorOutputsOverEclipseSCORE
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::guestAndroidSDV;

  comment oddBoundsAndFallback about DE4SDV_ODDMonitoringOperationalContext::highwayCorridorODD
    /*
     * The restrictive highway ODD requires these conditions:
     * - A motorway or divided highway with clear lane markings.
     * - A position inside the authorized zone or approaching its boundary.
     * - No precipitation or light rain, visibility of at least 150 m and daylight.
     * - Ego speed of at most 113 km/h.
     * The following limits use simulation time:
     * - Evaluation latency: 100 ms (REQ-ODD-002).
     * - Freshness ceiling and pre-activation or status latency: 200 ms
     *   (REQ-ODD-003, REQ-ODD-004, REQ-ODD-006, REQ-ODD-008).
     * - Controlled disengagement with driver handover notification: within
     *   300 ms on ODD departure (REQ-ODD-005).
     * - On observation loss, the same fallback applies within 200 ms after
     *   an invalid sample. During stream silence it applies later than 200 ms
     *   and at most 400 ms after the last fresh valid observation (REQ-ODD-007).
     * - Continuous recovery hysteresis: 3.0 s to 3.5 s (REQ-ODD-010).
     *   Re-engagement requires a new driver request (REQ-ODD-011).
     * Startup warm-up holds unknownFailClosed until initial recovery completes.
     */

  comment oddSimulationInputObligations about DE4SDV_ODDMonitoringSystem::gapODDObservabilityOracleVsOnboard
    /*
     * The verification engineer and System 2 bench builder must distinguish
     * external world-state injection from onboard sensing. External weather
     * inputs do not establish onboard meteorological perception.
     * The simulation bench must:
     * - supply timestamped COD samples every 100 ms of simulation time
     *   outside injected faults;
     * - tag external inputs separately from onboard observations;
     * - inject SC-ODD-005 active faults only after startup warm-up completes
     *   and active assistance is engaged;
     * - run each scenario at least 1.0 s past its final departure or fault
     *   event and SC-ODD-006 at least 4.0 s past return inside bounds;
     * - record complete input and output traces with simulation timestamps;
     * - bind simulator build and scenario tables alongside the System 1
     *   monitor run identity.
     */

  /* ─────────────────────────────── Views ─────────────────────────────── */

  concern oddMonitoringNeedsConcern : StakeholderNeedsConcern {
    doc /*
     * Systems engineers and product-line engineers need the stakeholder needs
     * of the runtime ODD monitor with their statements and sources. They also
     * need the planned stakeholder review of each to judge whether the needs
     * cover the concerns of the monitor system.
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
     * to judge need coverage and verifiability.
     * oddVerdictAndProjectionAssuranceConcern asks for a measured pass or
     * fail verdict for each requirement here.
     */
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view oddMonitoringRequirementsView : TVD::TableView {
    viewpoint selectedODDRequirementDefinitionViewpoint : SystemRequirementDefinitionViewpoint {
      frame oddMonitoringRequirementTraceConcern;
      frame oddVerdictAndProjectionAssuranceConcern;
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

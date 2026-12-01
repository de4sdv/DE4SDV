/*
 * DE4SDV Operational Design Domain (ODD) monitoring stakeholder needs and
 * requirements.
 *
 * INC-ODD-001, phase 4: stakeholder needs of the runtime ODD compliance
 * monitor, the system of interest the charter declares. Each need is held by
 * the parties the runtime ODD monitor serves and leads its source with the
 * phase 1 concern it derives from. Each need has one planned stakeholder
 * review on the phase 2 scenarios it covers, carried out by the roles that
 * check the answer.
 *
 * Five phase 1 concerns are reviewer questions: a need's source names each
 * concern, its planned review asks that concern's question and its rationale
 * records phase 5 derivation. oddOperationalStateConcern (systems engineers
 * and safety experts) and oddMonitorRealizationStructureConcern (system
 * architects and product-line engineers) attach to NEED-ODD-001 and
 * SC-ODD-007. oddScoreMonitorAndNotificationPathConcern (system architects and
 * systems engineers) attaches to NEED-ODD-002 and SC-ODD-008.
 * oddFailClosedMonitorStateConcern (safety experts and systems engineers)
 * attaches to NEED-ODD-003 (SC-ODD-009) for fail-closed gating, freshness
 * handling and exit triggering and to NEED-ODD-005 (SC-ODD-011) for recovery
 * hysteresis. oddBoundaryObservationExchangeConcern (systems engineers and
 * safety experts) attaches to NEED-ODD-004 and SC-ODD-010.
 *
 * No hardware sensor, on-road, safety, SOTIF, compliance or product-line
 * admission claim is made.
 */

package DE4SDV_ODDMonitoringNeedsRequirements {
  private import DE4SDV_MethodContext::*;
  private import DE4SDV_TraceVocabulary::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ───────────────────── Phase 4: stakeholder needs ───────────────────── */

  requirement <'NEED-ODD-001'> needEngagementGatedToDeclaredHighwayEnvelope : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* Vehicle occupants and road users need the runtime ODD monitor to permit highway driving assistance engagement upon driver request when each declared highway corridor and operating condition holds with valid observations, and to withhold engagement outside that envelope. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddOperationalStateConcern, oddMonitorRealizationStructureConcern, scope items oddSpecificationInScope and oddRuntimeMonitorInScope, assumptions asmODDBuildsOnDrivingBaseline and asmODDDeclaredBoundsSufficientForIncrement, gaps gapODDNumericBoundsAndDeadlinesOpen, gapODDOpenODDProjectionContractOpen and gapODDProductLineAdmissionOpen, scenarios SC-ODD-001 and SC-ODD-002";
    attribute :>> rationale = "Pre-activation gating ties engagement of the INC-DRIVING-002 driver-assistance candidate (asmODDBuildsOnDrivingBaseline) to the declared highway Operational Design Domain (ODD) across roadway class, lane markings, authorized zone, precipitation, visibility, illumination, ego speed and perception health (asmODDDeclaredBoundsSufficientForIncrement). Concrete numeric thresholds wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen), and the projection schema waits for Phases 6 to 8 (gapODDOpenODDProjectionContractOpen). This need states what vehicle occupants and road users expect, not how well the monitor meets it. It carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim (gapODDProductLineAdmissionOpen). Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on highway operational states and on the physical and software elements realizing the monitor and loading the projected ruleset: its source names oddOperationalStateConcern and oddMonitorRealizationStructureConcern, and SC-ODD-007 asks their questions.";
  }

  requirement <'NEED-ODD-002'> needBoundedExitOnOperatingEnvelopeDeparture : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* Vehicle occupants and road users need the runtime ODD monitor to initiate a bounded exit transition of active highway driving assistance whenever a declared highway corridor or operating condition leaves the declared envelope, without altering independent emergency braking. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddScoreMonitorAndNotificationPathConcern, scope items oddSpecificationInScope, oddRuntimeMonitorInScope and oddDriverNotificationInScope, assumption asmODDBuildsOnDrivingBaseline, gaps gapODDNumericBoundsAndDeadlinesOpen, gapODDFallbackMechanismOpen and gapODDHmiPresentationBoundaryOpen, scenarios SC-ODD-003 and SC-ODD-004";
    attribute :>> rationale = "NEED-ODD-001 gates initial activation before engagement; this need adds bounded exit handling once highway driving assistance is active and a declared environmental, speed or zone condition leaves the Operational Design Domain (ODD) envelope (asmODDBuildsOnDrivingBaseline). Keeping the protected AEBS path unaltered stays mandatory across every exit transition (oddAEBSModificationOutOfScope). Concrete exit-detection deadlines wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen), bounded fallback selection waits for Phases 5 to 8 (gapODDFallbackMechanismOpen), and driver notification separation waits for Phases 6 to 8 (gapODDHmiPresentationBoundaryOpen). This need states what vehicle occupants and road users expect and carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on Eclipse S-CORE exchanges of Current Operational Domain (COD) observations, engagement gates, fallback triggers and AAOS SDV notifications keeping the protected AEBS path unaltered: its source names oddScoreMonitorAndNotificationPathConcern, and SC-ODD-008 asks its question.";
  }

  requirement <'NEED-ODD-003'> needFailClosedHandlingOnUnobservedConditions : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* Vehicle occupants and road users need the runtime ODD monitor to withhold requested engagement and initiate a bounded fail-closed exit of active highway driving assistance whenever required operating-condition or perception-health observations become stale or unavailable. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddFailClosedMonitorStateConcern, scope item oddRuntimeMonitorInScope, assumption asmODDDeclaredBoundsSufficientForIncrement, gaps gapODDNumericBoundsAndDeadlinesOpen, gapODDFallbackMechanismOpen and gapODDCameraPathLossCarryover, scenario SC-ODD-005";
    attribute :>> rationale = "NEED-ODD-001 and NEED-ODD-002 evaluate declared operating conditions when observations are present; this need adds fail-closed behavior whenever required Operational Design Domain (ODD) or perception-health observations turn stale or unavailable (asmODDDeclaredBoundsSufficientForIncrement). Refusing to assume envelope satisfaction prevents ungrounded engagement or continued active assistance during observation loss. Freshness limits, exit deadlines and startup warm-up separation from runtime perception loss wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen, gapODDCameraPathLossCarryover), and bounded fallback selection waits for Phases 5 to 8 (gapODDFallbackMechanismOpen). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on the platform-independent fail-closed monitor states and state-dependent gating, freshness supervision and fallback triggering: its source names oddFailClosedMonitorStateConcern, and SC-ODD-009 asks its question.";
  }

  requirement <'NEED-ODD-004'> needOccupantNotificationOfEnvelopeStateAndCause : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    require constraint statement { language "English" /* Vehicle occupants need the runtime ODD monitor to report declared envelope availability, engagement inhibition cause and runtime exit cause for driver presentation separately from collision warnings. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddBoundaryObservationExchangeConcern, scope items oddRuntimeMonitorInScope and oddDriverNotificationInScope, gaps gapODDObservabilityOracleVsOnboard, gapODDFallbackMechanismOpen and gapODDHmiPresentationBoundaryOpen, scenarios SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "Reporting declared Operational Design Domain (ODD) availability, engagement inhibition cause and runtime exit cause lets the vehicle occupant understand why highway driving assistance is available, withheld or exiting without confusing ODD notices with independent collision warnings. Separating onboard observable inputs from external world-state feeds waits for Phases 6 to 8 and the readiness probe (gapODDObservabilityOracleVsOnboard), bounded fallback wording waits for Phases 5 to 8 (gapODDFallbackMechanismOpen), and AAOS SDV presentation separation waits for Phases 6 to 8 (gapODDHmiPresentationBoundaryOpen). Driver attention monitoring and override ergonomics stay outside this increment (oddDriverMonitoringOutOfScope). This need carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements. Phase 5 also derives from this need the requirements on boundary exchanges of observations, health metadata, activation requests, fallback triggers and separate driver notifications: its source names oddBoundaryObservationExchangeConcern, and SC-ODD-010 asks its question.";
  }

  requirement <'NEED-ODD-005'> needStableEligibilityRecoveryAfterEnvelopeReturn : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* Vehicle occupants and road users need the runtime ODD monitor to restore highway driving assistance eligibility after an envelope exit or observation loss only once declared highway corridor and operating conditions stay inside the envelope with valid observations across a stable recovery window, requiring a driver request before re-engagement. */ }
    attribute :>> source = "INC-ODD-001 oddHighwayAvailabilityConcern, oddFailClosedMonitorStateConcern, scope items oddSpecificationInScope and oddRuntimeMonitorInScope, assumption asmODDDeclaredBoundsSufficientForIncrement, gap gapODDNumericBoundsAndDeadlinesOpen, scenario SC-ODD-006";
    attribute :>> rationale = "NEED-ODD-002 and NEED-ODD-003 govern departure from the Operational Design Domain (ODD) envelope and observation loss; this need adds stable eligibility recovery after declared highway conditions hold with valid observations again (asmODDDeclaredBoundsSufficientForIncrement). Requiring a stable recovery window and a new driver request avoids oscillation near boundary limits and avoids uncommanded re-engagement. Concrete recovery hysteresis durations wait for Phase 5 (gapODDNumericBoundsAndDeadlinesOpen). This need states what vehicle occupants and road users expect and carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim. Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on recovery hysteresis within the platform-independent fail-closed monitor state machine: its source names oddFailClosedMonitorStateConcern, and SC-ODD-011 asks its question.";
  }

  requirement <'NEED-ODD-006'> needRunsIdentifyProjectedODDAndMonitorConfiguration : StakeholderNeedCandidate {
    subject oddComplianceMonitor :> DE4SDV_ODDMonitoringFraming::oddComplianceMonitorSystem;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    require constraint statement { language "English" /* Product-line engineers and verification engineers need each run of the runtime ODD monitor to identify the projected ODD specification, monitor ruleset configuration and revision that ran, so that each verdict binds to the active monitor configuration. */ }
    attribute :>> source = "INC-ODD-001 oddVerdictAndProjectionAssuranceConcern, scope items oddProjectionInScope and oddVerdictEvidenceInScope, assumptions asmODDSimulatedWorldStandsIn and asmODDDeclaredBoundsSufficientForIncrement, gaps gapODDOpenODDProjectionContractOpen, gapODDCameraPathLossCarryover and gapODDProductLineAdmissionOpen, scenarios SC-ODD-001 to SC-ODD-006";
    attribute :>> rationale = "The lifecycle decision rests on measured pass or fail verdicts for each requirement across highway simulation scenarios on Town06_Opt for one configuration only (asmODDSimulatedWorldStandsIn, asmODDDeclaredBoundsSufficientForIncrement). A verdict holds only for the SysML-projected Operational Design Domain (ODD) specification, monitor ruleset configuration and revision that actually ran. Projection schema layout waits for Phases 6 to 8 and Phase 10 (gapODDOpenODDProjectionContractOpen), and startup camera-path handling waits for Phase 5, the readiness probe and Phase 10 (gapODDCameraPathLossCarryover). Simulation hosts, weather injectors, projection scripts and evaluators belong to System 2, so this need covers only what the runtime ODD monitor run itself identifies. Every verdict holds for the simulated configuration only and carries no hardware sensor, on-road, safety, SOTIF or product-line admission claim (gapODDProductLineAdmissionOpen). Phase 5 derives its requirements.";
  }

  /* ───────────────── Phase 4: planned stakeholder reviews ───────────────── */

  part <'SC-ODD-007'> engagementGatingValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-001, a planned stakeholder review. While nominal highway
     * driving and pre-activation inhibition run (SC-ODD-001 and SC-ODD-002),
     * can verification engineers and systems engineers confirm engagement
     * gating? Does the monitor permit engagement when declared conditions hold
     * with valid observations, and withhold engagement outside that envelope?
     * Can systems engineers and safety experts confirm which operational
     * states govern highway operation across roadway, lane markings, zone,
     * weather, visibility, illumination and speed? Can systems engineers and
     * safety experts confirm which operational processes each state permits
     * and which operational states follow an operating-condition change? Can
     * system architects and product-line engineers identify which physical and
     * software elements realize the monitor on the reused INC-DRIVING-002
     * configuration? Can system architects and product-line engineers confirm
     * which element loads the projected ruleset separately from System 2 tools
     * (gapODDOpenODDProjectionContractOpen, gapODDProductLineAdmissionOpen)?
     */
  }
  connection engagementGatingValidationPlanning : ValidationPlanningAssociation
    connect needEngagementGatedToDeclaredHighwayEnvelope to engagementGatingValidationPlan;
  dependency engagementGatingValidationFromNominalDrive
    from engagementGatingValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::driveWithinDeclaredHighwayEnvelope;
  dependency engagementGatingValidationFromPreActivationInhibition
    from engagementGatingValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::inhibitEngagementOutsideHighwayEnvelope;

  part <'SC-ODD-008'> envelopeExitValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-002, a planned stakeholder review. While environmental exit
     * and speed or zone boundary exit run (SC-ODD-003 and SC-ODD-004), can
     * verification engineers and safety experts confirm bounded exit? Does the
     * monitor initiate a bounded exit transition when a declared highway
     * condition leaves the envelope without altering independent emergency
     * braking? Can system architects and systems engineers identify which
     * physical roles exchange COD observations, engagement gates and fallback
     * triggers over Eclipse S-CORE? Can system architects and systems
     * engineers confirm how ODD state, inhibition reason and exit cause reach
     * AAOS SDV beside the INC-DRIVING-002 candidate? Does that path keep ODD
     * notifications separate from the AEBS collision warning and leave the
     * protected AEBS path unaltered (gapODDHmiPresentationBoundaryOpen,
     * gapODDFallbackMechanismOpen)?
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

  part <'SC-ODD-009'> failClosedObservationLossValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-003, a planned stakeholder review. While stale or
     * unavailable observations run (SC-ODD-005), can verification engineers
     * and safety experts confirm fail-closed gating and bounded exit? Does the
     * monitor refuse to assume envelope satisfaction, withhold engagement and
     * initiate bounded exit when required observations turn stale or
     * unavailable? Can safety experts and systems engineers inspect the
     * fail-closed monitor states independent of the realizing platform? Can
     * safety experts and systems engineers confirm which monitor functions
     * depend on each state across gating, freshness handling and exit
     * triggering (gapODDCameraPathLossCarryover, gapODDFallbackMechanismOpen)?
     */
  }
  connection failClosedObservationLossValidationPlanning : ValidationPlanningAssociation
    connect needFailClosedHandlingOnUnobservedConditions to failClosedObservationLossValidationPlan;
  dependency failClosedObservationLossValidationFromStaleObservations
    from failClosedObservationLossValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::failClosedOnUnavailableOrStaleObservations;

  part <'SC-ODD-010'> occupantNotificationValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-004, a planned stakeholder review. While the six highway
     * ODD scenarios run (SC-ODD-001 to SC-ODD-006), can verification engineers
     * and systems engineers confirm occupant ODD reporting? Does the monitor
     * report envelope availability, engagement inhibition cause and runtime
     * exit cause for driver presentation separately from collision warnings?
     * Can systems engineers and safety experts identify which external
     * entities exchange observations, health metadata, activation requests,
     * fallback triggers and driver notifications? Can systems engineers and
     * safety experts confirm that onboard observable inputs stay distinct from
     * external world-state feeds (gapODDObservabilityOracleVsOnboard)? Can
     * systems engineers and safety experts confirm that driver ODD
     * notifications stay distinct from collision warnings
     * (gapODDHmiPresentationBoundaryOpen)?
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

  part <'SC-ODD-011'> eligibilityRecoveryValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-005, a planned stakeholder review. While eligibility
     * recovery runs after exit or observation loss (SC-ODD-006), can
     * verification engineers and safety experts confirm stable recovery? Does
     * the monitor restore assistance eligibility only after declared
     * conditions hold with valid observations across the recovery window
     * without oscillation? Does highway driving assistance wait for a new
     * driver request before re-engagement rather than re-engaging
     * automatically? Can safety experts and systems engineers confirm how
     * recovery hysteresis fits into the platform-independent fail-closed
     * monitor state machine (gapODDNumericBoundsAndDeadlinesOpen)?
     */
  }
  connection eligibilityRecoveryValidationPlanning : ValidationPlanningAssociation
    connect needStableEligibilityRecoveryAfterEnvelopeReturn to eligibilityRecoveryValidationPlan;
  dependency eligibilityRecoveryValidationFromRecovery
    from eligibilityRecoveryValidationPlan
    to DE4SDV_ODDMonitoringOperationalContext::recoverEligibilityAfterReturnInsideEnvelope;

  part <'SC-ODD-012'> oddRunIdentityValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-ODD-006, a planned stakeholder review. While the six highway
     * ODD scenarios run (SC-ODD-001 to SC-ODD-006), can product-line engineers
     * and verification engineers trace each run identity? Does each run
     * identify the SysML-projected ASAM OpenODD artifact, monitor ruleset
     * configuration and revision without a hand-edited parallel ODD copy? Does
     * each verdict bind to the scenario table, simulator build and Town06_Opt
     * single-configuration limits (asmODDSimulatedWorldStandsIn,
     * gapODDOpenODDProjectionContractOpen, gapODDCameraPathLossCarryover)?
     * Does every pass or fail verdict remain an honest outcome with no
     * hardware sensor, on-road, safety, SOTIF or product-line admission claim
     * (gapODDProductLineAdmissionOpen)?
     */
  }
  connection oddRunIdentityValidationPlanning : ValidationPlanningAssociation
    connect needRunsIdentifyProjectedODDAndMonitorConfiguration to oddRunIdentityValidationPlan;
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

    expose needEngagementGatedToDeclaredHighwayEnvelope;
    expose needBoundedExitOnOperatingEnvelopeDeparture;
    expose needFailClosedHandlingOnUnobservedConditions;
    expose needOccupantNotificationOfEnvelopeStateAndCause;
    expose needStableEligibilityRecoveryAfterEnvelopeReturn;
    expose needRunsIdentifyProjectedODDAndMonitorConfiguration;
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

    expose engagementGatingValidationPlan;
    expose envelopeExitValidationPlan;
    expose failClosedObservationLossValidationPlan;
    expose occupantNotificationValidationPlan;
    expose eligibilityRecoveryValidationPlan;
    expose oddRunIdentityValidationPlan;
    filter @ SysML::PartUsage;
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

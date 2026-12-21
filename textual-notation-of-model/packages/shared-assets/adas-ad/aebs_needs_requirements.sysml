// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// The split retains the statements and their status. No run or product verdict follows.
package DE4SDV_AEBSNeedsRequirements {
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_TraceVocabulary::*;
  private import DE4SDV_ProductLine::*;
  private import DE4SDV_AEBSFunctionalArchitecture::vehicleTargetAEBSFunctionalFlow;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  // The vehicle-target capability is common. Pedestrian and bicycle coverage remains a proposal.
  // The product-line scope, not the presence of a candidate here, decides admission.

  requirement def PedestrianCollisionRiskNeed :> StakeholderNeedCandidate;
  requirement def BicycleCollisionRiskNeed :> StakeholderNeedCandidate;

  requirement <'N-AEBS-001'> needCommonAEBSCapability : StakeholderNeedCandidate {
    doc /* N-AEBS-001 draft System 1 need. */
    subject productLine : SDVProductLine;
    stakeholder roadUser : RoadUser;
    stakeholder occupant : VehicleOccupant;
    require constraint statement { language "English" /* Road users and vehicle occupants need the SDV product line to define AEBS as a common capability required across member products to reduce forward rear-end in-lane collision risk with a vehicle target under defined operating conditions. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "INC-AEBS-001 framing and INC-AEBS-002 operational context";
    attribute :>> rationale = "Road-user and occupant collision-risk expectation established in the operational slice; AEBS is a common capability required across member products.";
  }
  requirement <'N-AEBS-006'> needPedestrianCollisionRiskReduction : PedestrianCollisionRiskNeed {
    doc /* N-AEBS-006 draft System 1 need; source identity is controlled and applicability remains open. */
    subject productLine : SDVProductLine;
    stakeholder pedestrian : RoadUser;
    require constraint statement { language "English" /* Pedestrians need the SDV product line to provide a common AEBS capability that reduces forward collision risk with a pedestrian target under defined applicable operating conditions. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "INC-AEBS-002 operational context; controlled public-safe source metadata E/ECE/TRANS/505/Rev.3/Add.151/Rev.2 (SRC-UNECE-R152)";
    attribute :>> rationale = "Pedestrian forward-collision risk is a distinct stakeholder concern; applicability remains open per GAP-AEBS-REQ-013 and GAP-AEBS-REQ-015.";
  }
  requirement <'N-AEBS-007'> needBicycleCollisionRiskReduction : BicycleCollisionRiskNeed {
    doc /* N-AEBS-007 draft System 1 need; source identity is controlled and applicability remains open. */
    subject productLine : SDVProductLine;
    stakeholder cyclist : RoadUser;
    require constraint statement { language "English" /* Cyclists need the SDV product line to provide a common AEBS capability that reduces forward collision risk with a bicycle target under defined applicable operating conditions. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "INC-AEBS-002 operational context; controlled public-safe source metadata E/ECE/TRANS/505/Rev.3/Add.151/Rev.2 (SRC-UNECE-R152)";
    attribute :>> rationale = "Cyclist forward-collision risk is a distinct stakeholder concern; applicability remains open per GAP-AEBS-REQ-013 and GAP-AEBS-REQ-016.";
  }
  requirement <'N-AEBS-008'> needBoundedDegradationAndAvailability : StakeholderNeedCandidate {
    doc /* N-AEBS-008 draft System 1 safety and availability need. */
    subject memberProduct : ProductLineMemberProduct;
    stakeholder roadUser : RoadUser;
    stakeholder occupant : VehicleOccupant;
    require constraint statement { language "English" /* Road users and vehicle occupants need each SDV product-line member product to manage AEBS degradation so that behavior remains bounded and AEBS availability is apparent when required inputs or AEBS functions are not healthy. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "INC-AEBS-002 operational context degraded-mode scenarios";
    attribute :>> rationale = "Unavailable or unhealthy AEBS inputs must not present misleading availability to the driver.";
  }
  requirement <'N-AEBS-014'> needTrustworthyInterventionDecisions : StakeholderNeedCandidate {
    doc /* N-AEBS-014 draft System 1 need; non-activation and false-reaction parent derived from N-AEBS-008 review findings. */
    subject memberProduct : ProductLineMemberProduct;
    stakeholder roadUser : RoadUser;
    stakeholder occupant : VehicleOccupant;
    require constraint statement { language "English" /* Road users and vehicle occupants need each SDV product-line member product to keep AEBS intervention decisions trustworthy so that neither a collision warning nor emergency braking occurs when AEBS controlled non-activation criteria determine that imminent collision risk is absent under defined operating conditions. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Requirements QA gate review of the INC-AEBS-003 baseline";
    attribute :>> rationale = "Non-activation silence constraints need a System 1 parent whose intent they preserve; nuisance warning/braking erodes driver trust in AEBS.";
  }

  requirement <'REQ-AEBS-001'> reqDetectForwardCollisionRisk : FunctionalRequirementCandidate {
    doc /* REQ-AEBS-001 candidate. */
    doc verificationPlan /* REQ-AEBS-001: functional. Criterion gap: open.
     * Assess detection against the vehicle target and operating conditions, not a
     * downstream warning. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* Each SDV product-line member product shall realize the common AEBS capability by detecting imminent forward collision risk with a vehicle target under defined operating conditions. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "Derived from N-AEBS-001";
    attribute :>> rationale = "Detection is the enabling behavior for every downstream AEBS intervention.";
    attribute :>> verificationMethod = "analyze";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-002'> reqProvideCollisionWarning : FunctionalRequirementCandidate {
    doc /* REQ-AEBS-002 candidate. */
    doc verificationPlan /* REQ-AEBS-002: functional. Criterion gap: open.
     * Check when and how the driver can observe the warning. A coordinator request
     * alone is insufficient. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* Each SDV product-line member product shall realize the common AEBS capability by providing a collision warning to the driver when defined warning conditions are met. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "Derived from N-AEBS-001";
    attribute :>> rationale = "Driver warning precedes autonomous braking and is required before intervention.";
    attribute :>> verificationMethod = "demo";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-003'> reqCommandEmergencyBraking : FunctionalRequirementCandidate {
    doc /* REQ-AEBS-003 candidate. */
    doc verificationPlan /* REQ-AEBS-003: functional. Criterion gap: open.
     * Compare the braking command with the activation conditions and override
     * exclusions. Keep nominal and emergency paths separate. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* Each SDV product-line member product shall realize the common AEBS capability by commanding emergency braking when defined activation conditions are met and no overriding condition prevents intervention. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "Derived from N-AEBS-001";
    attribute :>> rationale = "Collision-risk reduction ultimately requires braking intervention when warning is insufficient.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-004'> reqAllowDriverOverride : FunctionalRequirementCandidate {
    doc /* REQ-AEBS-004 draft; controlled override-response mapping remains a blocker. */
    doc verificationPlan /* REQ-AEBS-004: functional. Criterion gap: open.
     * Observe the driver input and the mapped response separately. Do not select a
     * response from a replay. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* When a valid, fresh, and unambiguous driver input is classified as a conscious override under controlled override criteria during AEBS intervention, each SDV product-line member product shall apply the intervention response selected by the controlled override-response mapping. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-001";
    attribute :>> rationale = "Driver authority over intervention is expected behavior; the controlled override-response mapping is unresolved.";
    attribute :>> verificationMethod = "demo";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-005'> reqDetectAEBSFailureCondition : RequirementCandidate {
    doc /* REQ-AEBS-005 failure-detection draft derived from N-AEBS-008; carries the bounded-behavior envelope of N-AEBS-008 pending safe-operation criteria, see GAP-AEBS-REQ-007. */
    doc verificationPlan /* REQ-AEBS-005: safety constraint. Criterion gap: open.
     * Inspect failure detection against the defined modes. Review indication and safe
     * operation separately. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* Under controlled failure-detection criteria, each SDV product-line member product shall detect AEBS-related failure conditions. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-008; carries the bounded-behavior envelope pending safe-operation criteria (GAP-AEBS-REQ-007)";
    attribute :>> rationale = "Degradation management presupposes failure detection.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-008'> reqResistFalseReaction : RequirementCandidate {
    doc /* REQ-AEBS-008 warning-silence draft derived from N-AEBS-014; criteria, window, and tolerances remain gaps. */
    doc verificationPlan /* REQ-AEBS-008: safety constraint. Criterion gap: open.
     * Observe the absence of a warning over the controlled window. Evaluate unwanted
     * braking separately. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* When controlled non-activation criteria determine that imminent forward collision risk is absent under defined operating conditions, each SDV product-line member product shall not issue an AEBS collision warning. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-014";
    attribute :>> rationale = "Prevents nuisance warnings when controlled non-activation criteria rule out imminent risk.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-009'> reqHandleDegradedUnavailableInputs : RequirementCandidate {
    doc /* REQ-AEBS-009 state-transition draft; state mapping, ownership, and timing remain gaps. */
    doc verificationPlan /* REQ-AEBS-009: safety constraint. Criterion gap: open.
     * Observe the transition into the controlled state after input degradation. An
     * indication alone cannot show the transition. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* When a required AEBS input is stale, missing, malformed, inconsistent, or unavailable under controlled input-health criteria, each SDV product-line member product shall enter the AEBS state selected by the controlled degraded-state mapping. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-008";
    attribute :>> rationale = "Unhealthy inputs must drive a controlled degraded state rather than silent misbehavior.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-010'> reqPedestrianTargetResponse : FunctionalRequirementCandidate {
    doc /* REQ-AEBS-010 pedestrian detection draft; stable usage name retained for imports. */
    doc verificationPlan /* REQ-AEBS-010: functional. Criterion gap: open.
     * Assess detection for the pedestrian target under its own applicable conditions.
     * Record uncertainty separately from response. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* Each SDV product-line member product shall detect imminent forward collision risk with a pedestrian target under defined applicable pedestrian-target operating conditions. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-006";
    attribute :>> rationale = "Pedestrian targets require distinct detection behavior from vehicle targets; criteria open per GAP-AEBS-REQ-015.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-011'> reqBicycleTargetResponse : FunctionalRequirementCandidate {
    doc /* REQ-AEBS-011 bicycle detection draft; stable usage name retained for imports. */
    doc verificationPlan /* REQ-AEBS-011: functional. Criterion gap: open.
     * Assess detection for the bicycle target under its own applicable conditions.
     * Record uncertainty separately from response. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* Each SDV product-line member product shall detect imminent forward collision risk with a bicycle target under defined applicable bicycle-target operating conditions. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-007";
    attribute :>> rationale = "Bicycle targets require distinct detection behavior from vehicle targets; criteria open per GAP-AEBS-REQ-016.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-012'> reqResistFalseBrakingCommand : RequirementCandidate {
    doc /* REQ-AEBS-012 braking-silence draft derived from N-AEBS-014. */
    doc verificationPlan /* REQ-AEBS-012: safety constraint. Criterion gap: open.
     * Observe the absence of a braking command over the controlled window. A silent
     * warning channel is insufficient. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* When controlled non-activation criteria determine that imminent forward collision risk is absent under defined operating conditions, each SDV product-line member product shall not command AEBS emergency braking. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-014";
    attribute :>> rationale = "Prevents nuisance braking when controlled non-activation criteria rule out imminent risk.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-013'> reqIndicateDegradedUnavailableStatus : RequirementCandidate {
    doc /* REQ-AEBS-013 status-indication draft. */
    doc verificationPlan /* REQ-AEBS-013: safety constraint. Criterion gap: open.
     * Observe how the member indicates degraded or unavailable status, separately
     * from the state transition. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* When a required AEBS input is stale, missing, malformed, inconsistent, or unavailable under controlled input-health criteria, each SDV product-line member product shall provide the status indication selected by the controlled degraded-state indication mapping. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-008";
    attribute :>> rationale = "Availability must be apparent to the driver when AEBS inputs or functions are not healthy.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-014'> reqPedestrianTargetControlledResponse : FunctionalRequirementCandidate {
    doc /* REQ-AEBS-014 pedestrian response draft; specializes the braking-command response family of REQ-AEBS-003 for classified pedestrian-target risk. */
    doc verificationPlan /* REQ-AEBS-014: functional. Criterion gap: open.
     * Check the selected response for the classified pedestrian encounter. Do not
     * assume every encounter requires braking. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* Under defined applicable pedestrian-target operating conditions, each SDV product-line member product shall apply the controlled AEBS response to classified pedestrian-target collision risk. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-006";
    attribute :>> rationale = "Classified pedestrian-target risk needs a defined response; specializes the REQ-AEBS-003 response family.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }
  requirement <'REQ-AEBS-015'> reqBicycleTargetControlledResponse : FunctionalRequirementCandidate {
    doc /* REQ-AEBS-015 bicycle response draft; specializes the braking-command response family of REQ-AEBS-003 for classified bicycle-target risk. */
    doc verificationPlan /* REQ-AEBS-015: functional. Criterion gap: open.
     * Check the selected response for the classified bicycle encounter. Do not assume
     * every encounter requires braking. */
    subject memberProduct : ProductLineMemberProduct;
    require constraint statement { language "English" /* Under defined applicable bicycle-target operating conditions, each SDV product-line member product shall apply the controlled AEBS response to classified bicycle-target collision risk. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "Derived from N-AEBS-007";
    attribute :>> rationale = "Classified bicycle-target risk needs a defined response; specializes the REQ-AEBS-003 response family.";
    attribute :>> verificationMethod = "test";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  // Each connection runs from the parent need to the draft requirement.
  connection reqDetectForwardCollisionRiskDerivedFromCommonAEBSCapability : DerivesFromNeed connect needCommonAEBSCapability to reqDetectForwardCollisionRisk;
  connection reqProvideCollisionWarningDerivedFromCommonAEBSCapability : DerivesFromNeed connect needCommonAEBSCapability to reqProvideCollisionWarning;
  connection reqCommandEmergencyBrakingDerivedFromCommonAEBSCapability : DerivesFromNeed connect needCommonAEBSCapability to reqCommandEmergencyBraking;
  connection reqAllowDriverOverrideDerivedFromCommonAEBSCapability : DerivesFromNeed connect needCommonAEBSCapability to reqAllowDriverOverride;
  connection reqDetectAEBSFailureConditionDerivedFromBoundedDegradationAndAvailability : DerivesFromNeed connect needBoundedDegradationAndAvailability to reqDetectAEBSFailureCondition;
  connection reqDerivedFromNeedBoundedDegradation : DerivesFromNeed connect needBoundedDegradationAndAvailability to reqHandleDegradedUnavailableInputs;
  connection reqIndicateDegradedUnavailableStatusDerivedFromBoundedDegradationAndAvailability : DerivesFromNeed connect needBoundedDegradationAndAvailability to reqIndicateDegradedUnavailableStatus;
  connection reqResistFalseReactionDerivedFromTrustworthyInterventionDecisions : DerivesFromNeed connect needTrustworthyInterventionDecisions to reqResistFalseReaction;
  connection reqResistFalseBrakingCommandDerivedFromTrustworthyInterventionDecisions : DerivesFromNeed connect needTrustworthyInterventionDecisions to reqResistFalseBrakingCommand;
  connection reqPedestrianTargetResponseDerivedFromPedestrianCollisionRiskReduction : DerivesFromNeed connect needPedestrianCollisionRiskReduction to reqPedestrianTargetResponse;
  connection reqPedestrianTargetControlledResponseDerivedFromPedestrianCollisionRiskReduction : DerivesFromNeed connect needPedestrianCollisionRiskReduction to reqPedestrianTargetControlledResponse;
  connection reqBicycleTargetResponseDerivedFromBicycleCollisionRiskReduction : DerivesFromNeed connect needBicycleCollisionRiskReduction to reqBicycleTargetResponse;
  connection reqBicycleTargetControlledResponseDerivedFromBicycleCollisionRiskReduction : DerivesFromNeed connect needBicycleCollisionRiskReduction to reqBicycleTargetControlledResponse;

  // These candidate specification links do not assign responsibility.
  dependency reqDetectForwardCollisionRiskTracedToAcquireStateCandidate
    from reqDetectForwardCollisionRisk
    to vehicleTargetAEBSFunctionalFlow::acquireState;
  dependency reqDetectForwardCollisionRiskTracedToAssessRiskCandidate
    from reqDetectForwardCollisionRisk
    to vehicleTargetAEBSFunctionalFlow::assessRisk;
  dependency reqProvideCollisionWarningTracedToRequestWarningCandidate
    from reqProvideCollisionWarning
    to vehicleTargetAEBSFunctionalFlow::requestWarning;
  dependency reqCommandEmergencyBrakingTracedToRequestBrakingCandidate
    from reqCommandEmergencyBraking
    to vehicleTargetAEBSFunctionalFlow::requestBraking;
  dependency reqAllowDriverOverrideTracedToEvaluateOverrideCandidate
    from reqAllowDriverOverride
    to vehicleTargetAEBSFunctionalFlow::evaluateOverride;
  dependency reqDetectAEBSFailureConditionTracedToMonitorFailureCandidate
    from reqDetectAEBSFailureCondition
    to vehicleTargetAEBSFunctionalFlow::monitorFailure;

  // The allocations assign responsibility on the performed flow. They do not assert satisfaction.
  allocation reqDetectRiskAcquireResponsibility
    allocate reqDetectForwardCollisionRisk
    to DE4SDV_AEBSFunctionalArchitecture::vehicleTargetAEBSFunctionalFlow.acquireState;
  allocation reqDetectRiskAssessResponsibility
    allocate reqDetectForwardCollisionRisk
    to DE4SDV_AEBSFunctionalArchitecture::vehicleTargetAEBSFunctionalFlow.assessRisk;
  allocation reqWarningResponsibility
    allocate reqProvideCollisionWarning
    to DE4SDV_AEBSFunctionalArchitecture::vehicleTargetAEBSFunctionalFlow.requestWarning;
  allocation reqBrakingResponsibility
    allocate reqCommandEmergencyBraking
    to DE4SDV_AEBSFunctionalArchitecture::vehicleTargetAEBSFunctionalFlow.requestBraking;
  allocation reqOverrideResponsibility
    allocate reqAllowDriverOverride
    to DE4SDV_AEBSFunctionalArchitecture::vehicleTargetAEBSFunctionalFlow.evaluateOverride;
  allocation reqFailureResponsibility
    allocate reqDetectAEBSFailureCondition
    to DE4SDV_AEBSFunctionalArchitecture::vehicleTargetAEBSFunctionalFlow.monitorFailure;

  occurrence commonCapabilityValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-001, N-AEBS-001: planned stakeholder scenario review.
     * Do the draft requirements preserve the stakeholder-visible vehicle-target collision-risk mitigation
     * intent without exceeding the operational slice?
     * Output: planned requirements review record. No execution, result or acceptance. */
  }
  connection commonCapabilityValidationPlanning : ValidationPlanningAssociation
    connect needCommonAEBSCapability to commonCapabilityValidationPlan;
  occurrence pedestrianCandidateValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-006, N-AEBS-006: planned pedestrian stakeholder and applicability review.
     * Does the pedestrian-target candidate preserve distinct stakeholder intent without importing
     * vehicle-target criteria or implying regulatory acceptance?
     * Output: planned pedestrian candidate review record. No execution, result or acceptance. */
  }
  connection pedestrianCandidateValidationPlanning : ValidationPlanningAssociation
    connect needPedestrianCollisionRiskReduction to pedestrianCandidateValidationPlan;
  occurrence bicycleCandidateValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-007, N-AEBS-007: planned cyclist stakeholder and applicability review.
     * Does the bicycle-target candidate preserve distinct stakeholder intent without importing
     * vehicle-target criteria or implying regulatory acceptance?
     * Output: planned bicycle candidate review record. No execution, result or acceptance. */
  }
  connection bicycleCandidateValidationPlanning : ValidationPlanningAssociation
    connect needBicycleCollisionRiskReduction to bicycleCandidateValidationPlan;
  occurrence degradedStateValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-008, N-AEBS-008: planned road-user and vehicle-occupant safety/availability review.
     * Do the degraded-state and status-indication candidates preserve the System 1 safety and availability
     * intent without importing System 2 evidence-governance concerns?
     * Output: planned degraded-state stakeholder review record. No execution, result or acceptance. */
  }
  connection degradedStateValidationPlanning : ValidationPlanningAssociation
    connect needBoundedDegradationAndAvailability to degradedStateValidationPlan;
  occurrence falseReactionValidationPlan : ValidationPlanningScenario {
    doc /* VAL-AEBS-014, N-AEBS-014: planned road-user and vehicle-occupant false-reaction review.
     * Do the non-activation silence candidates preserve the trustworthy-intervention intent without
     * weakening the collision-risk mitigation obligation of N-AEBS-001?
     * Output: planned false-reaction stakeholder review record. No execution, result or acceptance. */
  }
  connection falseReactionValidationPlanning : ValidationPlanningAssociation
    connect needTrustworthyInterventionDecisions to falseReactionValidationPlan;

  item controlledR152Revision2Source : ControlledRegulatorySource {
    doc /* Public-safe identity from aebs-regulatory-source.yaml. Applicability and interpretation remain open; this is provenance, not a required condition or compliance evidence. */
    attribute :>> sourceIdentifier = "E/ECE/TRANS/505/Rev.3/Add.151/Rev.2";
    attribute :>> sourceRevision = "02 series of amendments; 2023-06-15";
    attribute :>> sourceLocation = "https://unece.org/sites/default/files/2023-07/R152r2e.pdf";
  }
  connection pedestrianResponseSourceProvenance : RegulatorySourceAssociation
    connect reqPedestrianTargetResponse to controlledR152Revision2Source;
  connection bicycleResponseSourceProvenance : RegulatorySourceAssociation
    connect reqBicycleTargetResponse to controlledR152Revision2Source;

  item operatingConditionsGap : IncrementGap {
    doc /* GAP-AEBS-REQ-001: The operating conditions for the vehicle target and the applicable conditions for
     * each proposed target remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item detectionCriteriaGap : IncrementGap {
    doc /* GAP-AEBS-REQ-002: The vehicle target conditions and the criteria for detecting imminent collision
     * risk remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item warningCriteriaGap : IncrementGap {
    doc /* GAP-AEBS-REQ-003: The warning conditions, timing, modality and criteria for what the driver can
     * observe remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item brakingActivationGap : IncrementGap {
    doc /* GAP-AEBS-REQ-004: The activation conditions, braking command, demand profile and override
     * exclusions remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item nonActivationGap : IncrementGap {
    doc /* GAP-AEBS-REQ-005: Non-activation and false-reaction constraints remain undefined. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item overrideCriteriaGap : IncrementGap {
    doc /* GAP-AEBS-REQ-006: The allowed driver inputs and the mapping from a conscious override to an
     * intervention response remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item failureDetectionGap : IncrementGap {
    doc /* GAP-AEBS-REQ-007: Failure modes, detection criteria, warning behavior,
     * failure indication and criteria for safe operation remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item variationModelingGap : IncrementGap {
    doc /* GAP-AEBS-REQ-008: Expanded target choices stay deferred. The product-line scope governs common vehicle-target content. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item vssSignalGap : IncrementGap {
    doc /* GAP-AEBS-REQ-009: Candidate signals exist. The production mapping and interface agreement remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item satisfactionGap : IncrementGap {
    doc /* GAP-AEBS-REQ-010: Allocations assign responsibility. No product satisfaction follows from the bench records. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item nonActivationScenarioGap : IncrementGap {
    doc /* GAP-AEBS-REQ-011: Complete non-activation scenarios, observation windows, classification rules, and false-reaction tolerances remain undefined. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item degradedStateOwnershipGap : IncrementGap {
    doc /* GAP-AEBS-REQ-012: Input health criteria, state ownership, transition timing, indication and the
     * response for safe operation remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item regulatoryApplicabilityGap : IncrementGap {
    doc /* GAP-AEBS-REQ-013: Source identity is controlled, but amendment-selection rationale, vehicle-category applicability, and authority interpretation remain unresolved. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item quantifiedThresholdGap : IncrementGap {
    doc /* GAP-AEBS-REQ-014: Quantitative product thresholds remain deferred. The treatment of tolerances,
     * measurement uncertainty and repeated trials is incomplete. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item pedestrianTargetGap : IncrementGap {
    doc /* GAP-AEBS-REQ-015: The pedestrian target definition, applicability, operating conditions, detection
     * and response criteria, tolerances and measurement uncertainty remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item bicycleTargetGap : IncrementGap {
    doc /* GAP-AEBS-REQ-016: The bicycle target definition, applicability, operating conditions, detection and
     * response criteria, tolerances and measurement uncertainty remain open. */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  // The target needs share the conditions question, not the vehicle response.
  dependency pedestrianNeedRequiresOperatingConditions
    from needPedestrianCollisionRiskReduction to operatingConditionsGap;
  dependency bicycleNeedRequiresOperatingConditions
    from needBicycleCollisionRiskReduction to operatingConditionsGap;

  // Review these gaps before deriving quantitative obligations from the source.
  dependency sourceReviewRequiresApplicability
    from controlledR152Revision2Source to regulatoryApplicabilityGap;
  dependency sourceReviewRequiresThresholdBasis
    from controlledR152Revision2Source to quantifiedThresholdGap;

  // Open criteria limit the product verification plan. These links do not select a
  // response, establish applicability or turn a bench observation into a product result.
  dependency detectForwardCollisionRiskNeedsOperatingConditions
    from reqDetectForwardCollisionRisk to operatingConditionsGap;
  dependency detectForwardCollisionRiskNeedsDetectionCriteria
    from reqDetectForwardCollisionRisk to detectionCriteriaGap;
  dependency provideCollisionWarningNeedsOperatingConditions
    from reqProvideCollisionWarning to operatingConditionsGap;
  dependency provideCollisionWarningNeedsWarningCriteria
    from reqProvideCollisionWarning to warningCriteriaGap;
  dependency commandEmergencyBrakingNeedsOperatingConditions
    from reqCommandEmergencyBraking to operatingConditionsGap;
  dependency commandEmergencyBrakingNeedsBrakingActivation
    from reqCommandEmergencyBraking to brakingActivationGap;
  dependency commandEmergencyBrakingNeedsOverrideCriteria
    from reqCommandEmergencyBraking to overrideCriteriaGap;
  dependency allowDriverOverrideNeedsOverrideCriteria
    from reqAllowDriverOverride to overrideCriteriaGap;
  dependency detectAEBSFailureConditionNeedsFailureDetection
    from reqDetectAEBSFailureCondition to failureDetectionGap;
  dependency resistFalseReactionNeedsOperatingConditions
    from reqResistFalseReaction to operatingConditionsGap;
  dependency resistFalseReactionNeedsNonActivation
    from reqResistFalseReaction to nonActivationGap;
  dependency resistFalseReactionNeedsNonActivationScenario
    from reqResistFalseReaction to nonActivationScenarioGap;
  dependency handleDegradedUnavailableInputsNeedsDegradedStateOwnership
    from reqHandleDegradedUnavailableInputs to degradedStateOwnershipGap;
  dependency pedestrianTargetResponseNeedsOperatingConditions
    from reqPedestrianTargetResponse to operatingConditionsGap;
  dependency pedestrianTargetResponseNeedsRegulatoryApplicability
    from reqPedestrianTargetResponse to regulatoryApplicabilityGap;
  dependency pedestrianTargetResponseNeedsPedestrianTarget
    from reqPedestrianTargetResponse to pedestrianTargetGap;
  dependency bicycleTargetResponseNeedsOperatingConditions
    from reqBicycleTargetResponse to operatingConditionsGap;
  dependency bicycleTargetResponseNeedsRegulatoryApplicability
    from reqBicycleTargetResponse to regulatoryApplicabilityGap;
  dependency bicycleTargetResponseNeedsBicycleTarget
    from reqBicycleTargetResponse to bicycleTargetGap;
  dependency resistFalseBrakingCommandNeedsOperatingConditions
    from reqResistFalseBrakingCommand to operatingConditionsGap;
  dependency resistFalseBrakingCommandNeedsNonActivation
    from reqResistFalseBrakingCommand to nonActivationGap;
  dependency resistFalseBrakingCommandNeedsNonActivationScenario
    from reqResistFalseBrakingCommand to nonActivationScenarioGap;
  dependency indicateDegradedUnavailableStatusNeedsDegradedStateOwnership
    from reqIndicateDegradedUnavailableStatus to degradedStateOwnershipGap;
  dependency pedestrianTargetControlledResponseNeedsOperatingConditions
    from reqPedestrianTargetControlledResponse to operatingConditionsGap;
  dependency pedestrianTargetControlledResponseNeedsRegulatoryApplicability
    from reqPedestrianTargetControlledResponse to regulatoryApplicabilityGap;
  dependency pedestrianTargetControlledResponseNeedsPedestrianTarget
    from reqPedestrianTargetControlledResponse to pedestrianTargetGap;
  dependency bicycleTargetControlledResponseNeedsOperatingConditions
    from reqBicycleTargetControlledResponse to operatingConditionsGap;
  dependency bicycleTargetControlledResponseNeedsRegulatoryApplicability
    from reqBicycleTargetControlledResponse to regulatoryApplicabilityGap;
  dependency bicycleTargetControlledResponseNeedsBicycleTarget
    from reqBicycleTargetControlledResponse to bicycleTargetGap;

  concern aebsStakeholderNeedsConcern : StakeholderNeedsConcern {
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }
  concern aebsRequirementTraceConcern : RequirementTraceConcern {
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsStakeholderNeedsView : TVD::TableView {
    viewpoint selectedStakeholderNeedsViewpoint : StakeholderRequirementDefinitionViewpoint {
      frame aebsStakeholderNeedsConcern;
    }
    expose needCommonAEBSCapability;
    expose needPedestrianCollisionRiskReduction;
    expose needBicycleCollisionRiskReduction;
    expose needBoundedDegradationAndAvailability;
    expose needTrustworthyInterventionDecisions;
    filter @ SysML::RequirementUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 400;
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

  view aebsRequirementsView : TVD::TableView {
    viewpoint selectedRequirementsViewpoint : SystemRequirementDefinitionViewpoint {
      frame aebsRequirementTraceConcern;
    }
    expose reqDetectForwardCollisionRisk;
    expose reqProvideCollisionWarning;
    expose reqCommandEmergencyBraking;
    expose reqAllowDriverOverride;
    expose reqDetectAEBSFailureCondition;
    expose reqResistFalseReaction;
    expose reqHandleDegradedUnavailableInputs;
    expose reqPedestrianTargetResponse;
    expose reqBicycleTargetResponse;
    expose reqResistFalseBrakingCommand;
    expose reqIndicateDegradedUnavailableStatus;
    expose reqPedestrianTargetControlledResponse;
    expose reqBicycleTargetControlledResponse;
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
    view Status :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationStatus";
      }
    }
  }
}

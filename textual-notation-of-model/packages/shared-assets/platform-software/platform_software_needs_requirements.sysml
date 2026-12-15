// Living Level 2 vehicle platform-software needs and requirements (ADR 0029, ADR 0030).
// Refactor-equivalence provenance: consolidated from INC-MW-004/005 (BL-MW-010-P12)
// and INC-MW-011 (BL-MW-011-P12) anchored at baseline/pre-mbple-consolidation-2026-12.
// Domain requirements keep zero feature-model imports (ADR 0027, ADR 0029).

package DE4SDV_PlatformSoftwareNeedsRequirements {
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_VehicleBaseServicesSystem::VehicleBaseServicesSystem;
  private import DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
  private import DE4SDV_PlatformSoftwareOperationalContext::*;
  private import DE4SDV_TraceVocabulary::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  // Phase 4: Living System 1 stakeholder needs (NEED-MW-001 to NEED-MW-009).

  requirement <'NEED-MW-001'> needReferenceVehicleSpeedForAutoware : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
    require constraint statement { language "English" /* Software developers, system architects and product-line engineers need the middleware integration layer to give the non-braking velocity consumers of Autoware the reference vehicle speed (VSS Vehicle.Speed) over Eclipse S-CORE communication, with its meaning and unit intact and with its loss visible, like for like with the AAOS SDV realization of the same signal. */ }
    attribute :>> source = "BL-MW-011-P12 realization coverage, SC-MW-001 and SC-MW-003; refines NEED-MW-005 for the S-CORE member";
    attribute :>> rationale = "The S-CORE variant is comparable with the AAOS SDV realization only over the same reference signal, the same Autoware consumer and the same behavior on provider loss, and Autoware must not take a lost speed for a current one.";
  }

  requirement <'NEED-MW-002'> needOneWayAEBSSignalPathToHMI : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder safetyExpert : SafetyExpert;
    require constraint statement { language "English" /* Vehicle occupants, system architects and safety experts need the middleware integration layer to carry the AEBS signals of the Autoware-based AEBS stack one way, from the Linux host to the HMI in the AAOS SDV guest, in source order and with the provenance of each field preserved, so that the HMI shows what the AEBS stack produced. */ }
    attribute :>> source = "BL-MW-011-P12 HMI boundary concern, SC-MW-002, SC-MW-004, ASM-MW-024";
    attribute :>> rationale = "The HMI is an informational display: it must show what the AEBS stack produced, each field attributed to its source kind (native Autoware AEB output, DE4SDV coordinator output or display-derived), and the guest must not be able to influence the AEBS stack or the middleware on the host.";
  }

  requirement <'NEED-MW-003'> needEmergencyPathWithoutMiddleware : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemArchitect : SystemArchitect;
    require constraint statement { language "English" /* Safety experts and system architects need the middleware integration layer to stay out of the AEBS emergency intervention path on the Linux host, from the velocity input of the AEB node to its command to the vehicle command gate. */ }
    attribute :>> source = "BL-MW-011-P12 emergency path concern, ASM-MW-028, SC-MW-002; refines NEED-MW-008 for the direct command path";
    attribute :>> rationale = "The emergency intervention command path is the safety-relevant asset of the member; keeping S-CORE communication and the guest out of it keeps the direct brake command path and keeps the velocity input of the braking decision free of the middleware integration layer. The isolation criteria stay open (REQ-MW-006, GAP-MW-029).";
  }

  requirement <'NEED-MW-004'> needWithinSCOREAssumptionsOfUse : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
    require constraint statement { language "English" /* Software developers, system architects and product-line engineers need the middleware integration layer to use Eclipse S-CORE v0.9.0 within the assumptions of use that S-CORE v0.9.0 states for the applications using S-CORE. */ }
    attribute :>> source = "ASM-MW-021; Eclipse S-CORE SW-platform assumptions (eclipse-score/score v0.7.2, commit 6d65a262)";
    attribute :>> rationale = "S-CORE states what the applications using its SW-platform must assume; an integration outside those assumptions is not the S-CORE integration evaluated here. Integrator-side assumptions are recorded in GAP-MW-034.";
  }

  requirement <'NEED-MW-005'> needMiddlewareIntegration : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder platformEngineer : SystemsEngineer;
    require constraint statement { language "English" /* Platform engineers need the SDV product line to provide middleware integration connecting the ADAS application with a vehicle-level platform middleware for signal access, diagnostic access, lifecycle coordination, health monitoring, and update coordination. */ }
    attribute :>> source = "BL-MW-010-P12 (N-MW-001); SC-MW-001 and SC-MW-005";
    attribute :>> rationale = "ADAS application capability depends on signal, diagnostic, lifecycle, health, and update access through platform middleware.";
  }

  requirement <'NEED-MW-006'> needPlatformDecoupling : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder platformEngineer : SystemsEngineer;
    require constraint statement { language "English" /* Platform engineers need the SDV product line to ensure the ADAS application is not coupled to a specific middleware implementation so that middleware selection remains a product-line feature choice. */ }
    attribute :>> source = "BL-MW-010-P12 (N-MW-002); ASM-MW-005 and SC-MW-005";
    attribute :>> rationale = "Middleware selection must remain a product-line feature choice, not an application property.";
  }

  requirement <'NEED-MW-007'> needMiddlewareAsFeature : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder productLineEngineer : ProductLineEngineer;
    require constraint statement { language "English" /* Product-line engineers need the SDV product line to treat middleware platform selection as a feature that distinguishes member products, with the adapter layer as a common capability derived from the application-middleware feature pair. */ }
    attribute :>> source = "BL-MW-010-P12 (N-MW-003); ADR 0022 and ADR 0027";
    attribute :>> rationale = "Adapter-layer commonality derives from the application-middleware feature pair.";
  }

  requirement <'NEED-MW-008'> needSafetyPathIsolation : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder safetyExpert : SafetyExpert;
    require constraint statement { language "English" /* Safety experts need each SDV product-line member product to ensure that the emergency intervention path is isolated from middleware failures, whether routed through a safety-certified middleware partition or via a direct vehicle-command path. */ }
    attribute :>> source = "BL-MW-010-P12 (N-MW-004); SC-MW-002 and GAP-MW-029";
    attribute :>> rationale = "Emergency intervention must survive middleware failure regardless of selected architecture; criteria open per GAP-MW-029.";
  }

  requirement <'NEED-MW-009'> needSecurityTrustBoundary : StakeholderNeedCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    stakeholder securityExpert : SecurityExpert;
    require constraint statement { language "English" /* Security experts need the DE4SDV platform-software subsystem to define the trust boundary that middleware service bindings must authenticate across before the ADAS application accepts service data or commands. */ }
    attribute :>> source = "BL-MW-010-P12 (N-MW-009); SC-MW-005 and GAP-MW-012";
    attribute :>> rationale = "Service-binding authentication needs a defined trust boundary to authenticate across; details deferred per GAP-MW-012.";
  }

  // Planned stakeholder validation scenarios (SC-MW-006 to SC-MW-014).

  occurrence <'SC-MW-006'> referenceVehicleSpeedValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-001 across SC-MW-001 and
     * SC-MW-003. Confirm unit-intact speed delivery, stale loss indication,
     * and comparability with the AAOS SDV realization.
     */
  }
  connection referenceVehicleSpeedValidationPlanning : ValidationPlanningAssociation
    connect needReferenceVehicleSpeedForAutoware to referenceVehicleSpeedValidationPlan;

  occurrence <'SC-MW-007'> aebsSignalPathToHMIValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-002 across SC-MW-002 and
     * SC-MW-004. Confirm ordered HMI frame delivery, preserved provenance,
     * and zero application data returning from the guest.
     */
  }
  connection aebsSignalPathToHMIValidationPlanning : ValidationPlanningAssociation
    connect needOneWayAEBSSignalPathToHMI to aebsSignalPathToHMIValidationPlan;

  occurrence <'SC-MW-008'> emergencyPathValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-003 in SC-MW-002. Confirm the
     * AEB velocity source and emergency command stay off middleware and
     * off the AAOS SDV guest.
     */
  }
  connection emergencyPathValidationPlanning : ValidationPlanningAssociation
    connect needEmergencyPathWithoutMiddleware to emergencyPathValidationPlan;

  occurrence <'SC-MW-009'> scoreAssumptionsOfUseValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-004 in SC-MW-005. Confirm
     * alignment with S-CORE v0.9.0 assumptions and visibility of open
     * items under GAP-MW-034.
     */
  }
  connection scoreAssumptionsOfUseValidationPlanning : ValidationPlanningAssociation
    connect needWithinSCOREAssumptionsOfUse to scoreAssumptionsOfUseValidationPlan;

  occurrence <'SC-MW-010'> middlewareIntegrationValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-005 across SC-MW-001 and
     * SC-MW-005. Confirm signal, diagnostic, lifecycle, health, and update
     * coverage across the platform boundary.
     */
  }
  connection middlewareIntegrationValidationPlanning : ValidationPlanningAssociation
    connect needMiddlewareIntegration to middlewareIntegrationValidationPlan;

  occurrence <'SC-MW-011'> platformDecouplingValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-006 in SC-MW-005. Confirm the
     * ADAS application stays decoupled from concrete middleware stacks.
     */
  }
  connection platformDecouplingValidationPlanning : ValidationPlanningAssociation
    connect needPlatformDecoupling to platformDecouplingValidationPlan;

  occurrence <'SC-MW-012'> middlewareAsFeatureValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-007. Confirm middleware choice
     * remains a PLEML feature while the adapter derives from each valid pair.
     */
  }
  connection middlewareAsFeatureValidationPlanning : ValidationPlanningAssociation
    connect needMiddlewareAsFeature to middlewareAsFeatureValidationPlan;

  occurrence <'SC-MW-013'> safetyPathIsolationValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-008 in SC-MW-002. Confirm
     * emergency-path isolation boundaries and track open criteria in
     * GAP-MW-029.
     */
  }
  connection safetyPathIsolationValidationPlanning : ValidationPlanningAssociation
    connect needSafetyPathIsolation to safetyPathIsolationValidationPlan;

  occurrence <'SC-MW-014'> securityTrustBoundaryValidationPlan : ValidationPlanningScenario {
    doc /*
     * Planned stakeholder review for NEED-MW-009 in SC-MW-005. Confirm
     * trust-boundary scope and track deferred authentication rules in
     * GAP-MW-012.
     */
  }
  connection securityTrustBoundaryValidationPlanning : ValidationPlanningAssociation
    connect needSecurityTrustBoundary to securityTrustBoundaryValidationPlan;

  // Trace links from validation plans to operational scenarios and open gaps.

  dependency referenceVehicleSpeedValidationFromSpeedPathScenario
    from referenceVehicleSpeedValidationPlan
    to DE4SDV_PlatformSoftwareOperationalContext::operatePlatformSoftwareServices::carryReferenceVehicleSpeedIntoAutoware;
  dependency referenceVehicleSpeedValidationFromProviderLossScenario
    from referenceVehicleSpeedValidationPlan
    to DE4SDV_PlatformSoftwareOperationalContext::operatePlatformSoftwareServices::degradeOnSpeedProviderLoss;
  dependency aebsSignalPathValidationFromAEBSEventScenario
    from aebsSignalPathToHMIValidationPlan
    to DE4SDV_PlatformSoftwareOperationalContext::operatePlatformSoftwareServices::showAEBSEventOnHMI;
  dependency aebsSignalPathValidationFromHMIGuestLossScenario
    from aebsSignalPathToHMIValidationPlan
    to DE4SDV_PlatformSoftwareOperationalContext::operatePlatformSoftwareServices::tolerateUnavailableOrStaleHMIGuest;
  dependency emergencyPathValidationFromAEBSEventScenario
    from emergencyPathValidationPlan
    to DE4SDV_PlatformSoftwareOperationalContext::operatePlatformSoftwareServices::showAEBSEventOnHMI;
  dependency scoreAssumptionsOfUseValidationFromServiceLifecycleScenario
    from scoreAssumptionsOfUseValidationPlan
    to DE4SDV_PlatformSoftwareOperationalContext::operatePlatformSoftwareServices::startAndManagePlatformServices;
  dependency speedTopicGapOnNoAEBVelocityRequirement
    from DE4SDV_VehicleBaseServicesSystem::gapSCORESpeedTopicOwnershipOpen
    to reqNoSpeedSampleToAEBVelocityInput;

  // Phase 5: Living System 1 requirements (REQ-MW-001..008 and REQ-MW-010..020).

  requirement <'REQ-MW-001'> reqProvideMiddlewareSignalAccess : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* Each SDV product-line member product shall provide the ADAS application access to the vehicle signals required by its selected operational use cases through the selected middleware integration boundary. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "NEED-MW-005 (N-MW-001); SC-MW-001; BL-MW-010-P12";
    attribute :>> rationale = "Signal access is the core middleware integration service for the ADAS application.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when an independent observer confirms required vehicle signal values reach the ADAS application across the selected middleware boundary with semantics intact.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-002'> reqProvideMiddlewareDiagnosticAccess : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* Each SDV product-line member product shall provide the ADAS application access to middleware and vehicle diagnostic status from which the health of the selected integration boundary can be determined. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "NEED-MW-005 (N-MW-001); SC-MW-005";
    attribute :>> rationale = "Boundary health determinations require diagnostic visibility.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when diagnostic status interfaces and observable health reports expose the state of the selected middleware boundary.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-003'> reqCoordinateMiddlewareLifecycle : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* Each SDV product-line member product shall coordinate middleware integration lifecycle state with the ADAS application so that startup, readiness, degraded operation, and shutdown transitions are observable at the integration boundary. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "NEED-MW-005 (N-MW-001); SC-MW-005; GAP-MW-028";
    attribute :>> rationale = "Lifecycle transitions must be observable at the integration boundary.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when startup, readiness, degradation, and shutdown transitions produce observable lifecycle states at the integration boundary.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-004'> reqMonitorMiddlewareHealth : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* Each SDV product-line member product shall monitor the health of the selected middleware integration boundary and provide an observable indication when a required integration service is stale, missing, inconsistent, or unavailable. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "NEED-MW-005 (N-MW-001); SC-MW-003; BL-MW-010-P12";
    attribute :>> rationale = "Degraded integration services must be detected and indicated.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when stopping or degrading a required provider produces an observable stale or unavailable health indication within the realization-defined staleness bound (specialized for S-CORE by REQ-MW-012).";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-005'> reqCoordinateMiddlewareUpdates : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* Each SDV product-line member product shall coordinate middleware integration updates with the ADAS application lifecycle so that an update does not silently invalidate required signal, diagnostic, lifecycle, or health interfaces. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "NEED-MW-005 (N-MW-001); SC-MW-005; GAP-MW-028";
    attribute :>> rationale = "Updates must not silently invalidate required interfaces.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when update coordination contracts preserve or visibly gate signal, diagnostic, lifecycle, and health interfaces during updates.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-006'> reqIsolateSafetyPath : RequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* Each SDV product-line member product shall prevent a failure of the non-safety middleware integration path from causing an uncontrolled emergency intervention command, whether the selected realization uses a safety-certified middleware partition or a direct vehicle-command path. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "NEED-MW-008 (N-MW-004); SC-MW-002; GAP-MW-029";
    attribute :>> rationale = "Middleware failure must not cause uncontrolled emergency intervention; containment criteria open per GAP-MW-029.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when architecture inspection confirms non-safety middleware elements neither issue nor intercept AEBS emergency braking commands (detailed failure-containment criteria remain open under GAP-MW-029).";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-007'> reqProvideServiceDiscovery : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* Each SDV product-line member product shall discover and bind the middleware services required by the selected ADAS application integration configuration before those services are used. */ }
    attribute :>> status = ReqStatus::ReadyForReview;
    attribute :>> source = "NEED-MW-006 (N-MW-002); SC-MW-005";
    attribute :>> rationale = "Services must be bound before use for decoupled integration.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when required middleware services complete discovery and binding before application data exchange begins.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-008'> reqAuthenticateServiceBinding : RequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* Each SDV product-line member product shall authenticate a middleware service binding before accepting service data or commands across a trust boundary defined for the selected integration configuration. */ }
    attribute :>> status = ReqStatus::InDevelopment;
    attribute :>> source = "NEED-MW-009 (N-MW-009); SC-MW-005; GAP-MW-012";
    attribute :>> rationale = "Service data and commands across a trust boundary must be authenticated; boundary details deferred per GAP-MW-012.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when trust-boundary authentication checks verify peer identity before accepting cross-boundary service data or commands.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-010'> reqDeliverReferenceVehicleSpeed : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* The middleware integration layer shall deliver each finite reference vehicle speed sample (VSS Vehicle.Speed, in km/h) from the vehicle-speed provider over Eclipse S-CORE communication to the velocity input of the Autoware vehicle velocity converter, as a longitudinal velocity in m/s equal to the sample divided by 3.6. */ }
    attribute :>> source = "NEED-MW-001; SC-MW-001; like for like with E-MW-013 of BL-MW-010-P12";
    attribute :>> rationale = "The same reference signal, conversion and consumer as in the AAOS SDV realization make the S-CORE realization comparable with it. Speed does not travel on /vehicle/status/velocity_status, keeping the AEB velocity input separate (GAP-MW-033).";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when an observer independent of the middleware integration layer sees provider samples of 36 km/h and 72 km/h, carried over Eclipse S-CORE communication, arrive at the velocity input of the Autoware vehicle velocity converter as longitudinal velocities of 10 m/s and 20 m/s.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-011'> reqWithholdNonFiniteSpeedSample : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* If a reference vehicle speed sample is not a finite number, then the middleware integration layer shall withhold it from Autoware. */ }
    attribute :>> source = "NEED-MW-001; SC-MW-001; like for like with BL-MW-010-P12 non-finite handling";
    attribute :>> rationale = "A non-finite value would otherwise reach the velocity consumers of Autoware as if it were a measured speed.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when NaN, positive-infinity and negative-infinity samples published by the vehicle-speed provider produce no message at the velocity input of the Autoware vehicle velocity converter, while the finite samples published before and after them arrive.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-012'> reqIndicateStaleReferenceVehicleSpeed : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* If the last finite reference vehicle speed sample from the vehicle-speed provider is older than 5 s, then the middleware integration layer shall publish a stale indication of the reference vehicle speed on the health topic that accompanies the speed topic of REQ-MW-010 no later than 6 s after that sample, and a restored indication on the same topic no later than 2 s after the next finite sample. */ }
    attribute :>> source = "NEED-MW-001; SC-MW-003; like for like with E-MW-014 of BL-MW-010-P12";
    attribute :>> rationale = "The Autoware side must tell when the reference vehicle speed is stale or current again. The 5 s bound, 1 s tolerance, and 2 s restoration bound match the AAOS SDV comparison baseline.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when, after the vehicle-speed provider stops publishing, a stale indication of the reference vehicle speed appears on the health topic that accompanies the speed topic of REQ-MW-010 no later than 6 s after the last finite sample, and, after the provider resumes publishing, a restored indication appears on the same topic no later than 2 s after the next finite sample.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-013'> reqDeliverSpeedSampleAtMostOnce : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* The middleware integration layer shall deliver each reference vehicle speed sample to the velocity input of the Autoware vehicle velocity converter at most once. */ }
    attribute :>> source = "NEED-MW-001; SC-MW-003";
    attribute :>> rationale = "A last sample repeated after the provider stopped would reach Autoware as a frozen current speed.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when, after the vehicle-speed provider stops publishing, no further message appears at the velocity input of the Autoware vehicle velocity converter until the provider publishes again, and each delivered message corresponds to one distinct provider sample.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-014'> reqDeliverAEBSSignalsInSourceOrder : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* While the HMI application in the AAOS SDV guest is subscribed, the middleware integration layer shall deliver each AEBS signal frame of the Autoware-based AEBS stack to the HMI application, in the order in which the AEBS stack produced the frames and with inter-arrival gaps below 500 ms. */ }
    attribute :>> source = "NEED-MW-002; SC-MW-002; HMI display common in ADR 0026";
    attribute :>> rationale = "The HMI presents AEBS state in source order only when frames arrive in producer order with gaps below half the 1 s staleness threshold.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when, over an AEBS event that runs MONITORING, WARNING, INTERVENTION and RELEASED with the HMI application subscribed, the HMI application receives every frame the AEBS stack produced on the Linux host, in the same order, without a sequence gap, and with inter-arrival gaps below 500 ms.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-015'> reqPreserveAEBSSignalProvenance : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* The middleware integration layer shall keep each AEBS signal frame delivered to the AAOS SDV guest unchanged, field by field, including the source kind each field carries (native Autoware AEB output, DE4SDV coordinator output or display-derived). */ }
    attribute :>> source = "NEED-MW-002; SC-MW-002; per-field provenance contract";
    attribute :>> rationale = "Coordinator output and display-derived values must never reach the HMI relabeled as native Autoware output, and no carried value may change on the way.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when every frame received in the AAOS SDV guest over an AEBS event equals, field by field and with the source kind each field carries, the frame the AEBS stack produced on the Linux host, so that no field that carries DE4SDV coordinator output or a display-derived value arrives marked as native Autoware AEB output.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-016'> reqNoApplicationDataFromHMIGuest : RequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* The middleware integration layer shall carry no application data from the AAOS SDV guest to the Linux host. */ }
    attribute :>> source = "NEED-MW-002; SC-MW-004; ASM-MW-031; GAP-MW-046";
    attribute :>> rationale = "With no application data flowing back, a running, stalled, or failed guest cannot influence the host AEBS stack or middleware; host DDS ports must remain unreachable from the guest.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when two findings hold. First, the interface definition of the HMI path and the configuration of each element of the layer declare no endpoint on the Linux host for application data from any guest domain of the layer. Second, no DDS port on the Linux host of an element of the layer, nor, while ASM-MW-031 holds, of any other ROS 2 process on the Linux host, is reachable from any guest domain of the layer. A reachable port of an element of the layer fails the criteria. A verification that finds ASM-MW-031 not holding shows nothing about the other processes, and for them its outcome is inconclusive.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-017'> reqNoEmergencyCommandOnMiddleware : RequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* The middleware integration layer shall carry no AEBS emergency intervention command. */ }
    attribute :>> source = "NEED-MW-003; ASM-MW-028; refines REQ-MW-006 direct path";
    attribute :>> rationale = "The emergency command keeps its direct path from the AEB node to the vehicle command gate on the Linux host; GAP-MW-029 remains open.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when inspection finds no element in the S-CORE configuration, adapter, gatewayd, someipd, guest elements, or HMI interface carrying the AEBS emergency intervention command.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-018'> reqTerminateAdapterOnException : RequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* The middleware integration layer shall abort the adapter process on every exception thrown in the adapter process. */ }
    attribute :>> source = "NEED-MW-004; S-CORE aou_req__platform__no_exceptions (v0.7.2); ASM-MW-022";
    attribute :>> rationale = "Eclipse S-CORE assumes applications using it do not handle exceptions and abort on any thrown exception; open risks stay in GAP-MW-034.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when an exception thrown in the adapter process, including one thrown inside a library the adapter links, aborts that process.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-019'> reqDiscardFramesWhileHMIUnsubscribed : FunctionalRequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* While the HMI application in the AAOS SDV guest is not subscribed, the middleware integration layer shall discard the AEBS signal frames of the Autoware-based AEBS stack instead of holding them for later delivery. */ }
    attribute :>> source = "NEED-MW-002; SC-MW-004; ASM-MW-030; GAP-MW-045";
    attribute :>> rationale = "An absent or stalled guest must not create a host frame backlog or display stale frames upon resubscription, within the measured clock bound of ASM-MW-030.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when, while ASM-MW-030 holds, the HMI application receives no frame that the AEBS stack produced more than the ASM-MW-030 clock-offset margin (20 ms) before the start of its current subscription. A run in which ASM-MW-030 does not hold does not show the criteria met, and its outcome is inconclusive.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-020'> reqNoSpeedSampleToAEBVelocityInput : RequirementCandidate {
    subject platformSoftware :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem;
    require constraint statement { language "English" /* The middleware integration layer shall deliver no reference vehicle speed sample to the velocity input of the Autoware AEB node. */ }
    attribute :>> source = "NEED-MW-003; GAP-MW-033";
    attribute :>> rationale = "The braking velocity input stays isolated from the middleware integration layer; its member-product publisher remains open under GAP-MW-033.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when inspection of the topic wiring of the member shows that no publisher of the velocity input of the Autoware AEB node belongs to the middleware integration layer.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  // Need-to-requirement derivation links (DerivesFromNeed).

  connection reqProvideMiddlewareSignalAccessDerivedFromNeed : DerivesFromNeed
    connect needMiddlewareIntegration to reqProvideMiddlewareSignalAccess;
  connection reqProvideMiddlewareDiagnosticAccessDerivedFromNeed : DerivesFromNeed
    connect needMiddlewareIntegration to reqProvideMiddlewareDiagnosticAccess;
  connection reqCoordinateMiddlewareLifecycleDerivedFromNeed : DerivesFromNeed
    connect needMiddlewareIntegration to reqCoordinateMiddlewareLifecycle;
  connection reqMonitorMiddlewareHealthDerivedFromNeed : DerivesFromNeed
    connect needMiddlewareIntegration to reqMonitorMiddlewareHealth;
  connection reqCoordinateMiddlewareUpdatesDerivedFromNeed : DerivesFromNeed
    connect needMiddlewareIntegration to reqCoordinateMiddlewareUpdates;
  connection reqIsolateSafetyPathDerivedFromNeed : DerivesFromNeed
    connect needSafetyPathIsolation to reqIsolateSafetyPath;
  connection reqProvideServiceDiscoveryDerivedFromNeed : DerivesFromNeed
    connect needPlatformDecoupling to reqProvideServiceDiscovery;
  connection reqAuthenticateServiceBindingDerivedFromNeed : DerivesFromNeed
    connect needSecurityTrustBoundary to reqAuthenticateServiceBinding;

  connection reqDeliverReferenceVehicleSpeedDerivedFromNeed : DerivesFromNeed
    connect needReferenceVehicleSpeedForAutoware to reqDeliverReferenceVehicleSpeed;
  connection reqWithholdNonFiniteSpeedSampleDerivedFromNeed : DerivesFromNeed
    connect needReferenceVehicleSpeedForAutoware to reqWithholdNonFiniteSpeedSample;
  connection reqIndicateStaleReferenceVehicleSpeedDerivedFromNeed : DerivesFromNeed
    connect needReferenceVehicleSpeedForAutoware to reqIndicateStaleReferenceVehicleSpeed;
  connection reqDeliverSpeedSampleAtMostOnceDerivedFromNeed : DerivesFromNeed
    connect needReferenceVehicleSpeedForAutoware to reqDeliverSpeedSampleAtMostOnce;
  connection reqDeliverAEBSSignalsInSourceOrderDerivedFromNeed : DerivesFromNeed
    connect needOneWayAEBSSignalPathToHMI to reqDeliverAEBSSignalsInSourceOrder;
  connection reqPreserveAEBSSignalProvenanceDerivedFromNeed : DerivesFromNeed
    connect needOneWayAEBSSignalPathToHMI to reqPreserveAEBSSignalProvenance;
  connection reqNoApplicationDataFromHMIGuestDerivedFromNeed : DerivesFromNeed
    connect needOneWayAEBSSignalPathToHMI to reqNoApplicationDataFromHMIGuest;
  connection reqNoEmergencyCommandOnMiddlewareDerivedFromNeed : DerivesFromNeed
    connect needEmergencyPathWithoutMiddleware to reqNoEmergencyCommandOnMiddleware;
  connection reqTerminateAdapterOnExceptionDerivedFromNeed : DerivesFromNeed
    connect needWithinSCOREAssumptionsOfUse to reqTerminateAdapterOnException;
  connection reqDiscardFramesWhileHMIUnsubscribedDerivedFromNeed : DerivesFromNeed
    connect needOneWayAEBSSignalPathToHMI to reqDiscardFramesWhileHMIUnsubscribed;
  connection reqNoSpeedSampleToAEBVelocityInputDerivedFromNeed : DerivesFromNeed
    connect needEmergencyPathWithoutMiddleware to reqNoSpeedSampleToAEBVelocityInput;

  // Level 2 requirement specification container (ADR 0030 package-level require composition).

  requirement def PlatformSoftwareRequirements {
    doc /*
     * Level 2 requirement container for vehicle platform software and base
     * services. Variant-specific S-CORE and two-domain requirements stay
     * optional until PLEML feature bindings wire them.
     */
    subject platformSoftware : VehicleBaseServicesSystem;
    require reqProvideMiddlewareSignalAccess;
    require reqProvideMiddlewareDiagnosticAccess;
    require reqCoordinateMiddlewareLifecycle;
    require reqMonitorMiddlewareHealth;
    require reqCoordinateMiddlewareUpdates;
    require reqIsolateSafetyPath;
    require reqProvideServiceDiscovery;
    require reqAuthenticateServiceBinding;
    require reqDeliverReferenceVehicleSpeed[0..1];
    require reqWithholdNonFiniteSpeedSample[0..1];
    require reqIndicateStaleReferenceVehicleSpeed[0..1];
    require reqDeliverSpeedSampleAtMostOnce[0..1];
    require reqDeliverAEBSSignalsInSourceOrder[0..1];
    require reqPreserveAEBSSignalProvenance[0..1];
    require reqNoApplicationDataFromHMIGuest[0..1];
    require reqNoEmergencyCommandOnMiddleware[0..1];
    require reqTerminateAdapterOnException[0..1];
    require reqDiscardFramesWhileHMIUnsubscribed[0..1];
    require reqNoSpeedSampleToAEBVelocityInput[0..1];
  }

  // Views and concerns.

  concern platformSoftwareNeedsConcern : StakeholderNeedsConcern {
    doc /*
     * Which stakeholder needs and planned validation reviews govern vehicle
     * platform software and middleware integration?
     */
    subject platformSoftware : VehicleBaseServicesSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder vehicleOccupant : VehicleOccupant;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformSoftwareNeedsView : TVD::TableView {
    viewpoint selectedNeedsViewpoint : StakeholderRequirementDefinitionViewpoint {
      frame platformSoftwareNeedsConcern;
    }
    expose needReferenceVehicleSpeedForAutoware;
    expose needOneWayAEBSSignalPathToHMI;
    expose needEmergencyPathWithoutMiddleware;
    expose needWithinSCOREAssumptionsOfUse;
    expose needMiddlewareIntegration;
    expose needPlatformDecoupling;
    expose needMiddlewareAsFeature;
    expose needSafetyPathIsolation;
    expose needSecurityTrustBoundary;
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

  concern platformSoftwareRequirementsConcern : RequirementTraceConcern {
    doc /*
     * Which design-input requirements, sources, verification methods, and
     * success criteria govern vehicle platform software?
     */
    subject platformSoftware : VehicleBaseServicesSystem;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformSoftwareRequirementsView : TVD::TableView {
    viewpoint selectedRequirementsViewpoint : SystemRequirementDefinitionViewpoint {
      frame platformSoftwareRequirementsConcern;
    }
    expose reqProvideMiddlewareSignalAccess;
    expose reqProvideMiddlewareDiagnosticAccess;
    expose reqCoordinateMiddlewareLifecycle;
    expose reqMonitorMiddlewareHealth;
    expose reqCoordinateMiddlewareUpdates;
    expose reqIsolateSafetyPath;
    expose reqProvideServiceDiscovery;
    expose reqAuthenticateServiceBinding;
    expose reqDeliverReferenceVehicleSpeed;
    expose reqWithholdNonFiniteSpeedSample;
    expose reqIndicateStaleReferenceVehicleSpeed;
    expose reqDeliverSpeedSampleAtMostOnce;
    expose reqDeliverAEBSSignalsInSourceOrder;
    expose reqPreserveAEBSSignalProvenance;
    expose reqNoApplicationDataFromHMIGuest;
    expose reqNoEmergencyCommandOnMiddleware;
    expose reqTerminateAdapterOnException;
    expose reqDiscardFramesWhileHMIUnsubscribed;
    expose reqNoSpeedSampleToAEBVelocityInput;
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

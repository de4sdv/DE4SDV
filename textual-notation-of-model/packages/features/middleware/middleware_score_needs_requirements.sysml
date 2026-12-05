/*
 * DE4SDV middleware stakeholder needs and design-input requirements for the
 * Eclipse S-CORE realization.
 *
 * INC-MW-011, phases 4 and 5: the needs of the middleware integration layer
 * of the two-domain member product, the system of interest the charter
 * declares, and the requirements derived from them. The needs come from the
 * concerns of phases 0 and 1, the scope items of the framing and the
 * scenarios SC-MW-001 to SC-MW-005; each need traces to them through its
 * stakeholders, source and rationale and has a planned validation scenario.
 * Each requirement derives from a need through DerivesFromNeed, takes the
 * system of interest as subject, and records one verification method and
 * its success criteria. The requirements vary with the features that bring
 * their system of interest into a member product (rule 5 of the increment
 * workflow). The system of interest depends on EclipseSCORE and on
 * AutowareToSCOREAdapter, the definitions of the eclipseSCORE variant and of
 * the derived autowareToSCORE variant (DE4SDV_MiddlewareSCOREFraming). So
 * each requirement applies to a member product that selects Autoware and
 * Eclipse S-CORE. The HMI-path requirements REQ-MW-014, REQ-MW-015,
 * REQ-MW-016 and REQ-MW-019 also depend on the HMI display (hmiDisplay). So
 * they apply only to a member product that also selects the display. Phase
 * 9 added these four dependencies (owner decision of 2026-10-22).
 *
 * The needs of INC-MW-004 and the requirements of INC-MW-005 hold for the
 * S-CORE member (ASM-MW-023); this slice adds only what the two-domain
 * member needs beyond them and edits no closed slice. No transport is
 * selected (GAP-MW-031). No safety, cybersecurity, compliance or
 * upstream-engagement claim is made; the S-CORE assumptions of use are
 * cited by identifier and pinned revision.
 */

package DE4SDV_MiddlewareSCORENeedsRequirements {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_TraceVocabulary::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  requirement <'NEED-MW-001'> needReferenceVehicleSpeedForAutoware : StakeholderNeedCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
    require constraint statement { language "English" /* Software developers, system architects and product-line engineers need the middleware integration layer to give the non-braking velocity consumers of Autoware the reference vehicle speed (VSS Vehicle.Speed) over Eclipse S-CORE communication, with its meaning and unit intact and with its loss visible, like for like with the AAOS SDV realization of the same signal. */ }
    attribute :>> source = "INC-MW-011 scoreRealizationCoverageConcern (like-for-like comparison with the AAOS SDV realization of INC-MW-008), scope item referenceVehicleSpeedPathInScope, scenarios SC-MW-001 and SC-MW-003; refines N-MW-001 for the S-CORE member";
    attribute :>> rationale = "The S-CORE variant is comparable with the AAOS SDV realization only over the same reference signal, the same Autoware consumer and the same behavior on provider loss, and Autoware must not take a lost speed for a current one.";
  }

  requirement <'NEED-MW-002'> needOneWayAEBSSignalPathToHMI : StakeholderNeedCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    stakeholder occupant : VehicleOccupant;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder safetyExpert : SafetyExpert;
    require constraint statement { language "English" /* Vehicle occupants, system architects and safety experts need the middleware integration layer to carry the AEBS signals of the Autoware-based AEBS stack one way, from the Linux host to the HMI in the AAOS SDV guest, in source order and with the provenance of each field preserved, so that the HMI shows what the AEBS stack produced. */ }
    attribute :>> source = "INC-MW-011 hmiDomainBoundaryConcern, scope item hmiPathInScope (per-field provenance), scenarios SC-MW-002 and SC-MW-004, ASM-MW-024";
    attribute :>> rationale = "The HMI is an informational display: it must show what the AEBS stack produced, each field attributed to its source kind (native Autoware AEB output, DE4SDV coordinator output or display-derived), and the guest must not be able to influence the AEBS stack or the middleware on the host.";
  }

  requirement <'NEED-MW-003'> needEmergencyPathWithoutMiddleware : StakeholderNeedCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemArchitect : SystemArchitect;
    require constraint statement { language "English" /* Safety experts and system architects need the middleware integration layer to stay out of the AEBS emergency intervention path on the Linux host, from the velocity input of the AEB node to its command to the vehicle command gate. */ }
    attribute :>> source = "INC-MW-011 emergencyPathConcern, ASM-MW-028, scenario SC-MW-002; owner decision 2026-10-18 (the AEB node keeps a speed source that does not pass through the middleware integration layer); refines N-MW-004 for the S-CORE member, which takes the direct vehicle-command path";
    attribute :>> rationale = "The emergency intervention command path is the safety-relevant asset of the member; keeping S-CORE communication and the guest out of it keeps the direct brake command path of the middleware baseline (ASM-MW-003) and keeps the velocity input of the braking decision free of the middleware integration layer. The isolation criteria stay open (REQ-MW-006, GAP-MW-029).";
  }

  requirement <'NEED-MW-004'> needWithinSCOREAssumptionsOfUse : StakeholderNeedCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    stakeholder softwareDeveloper : SoftwareDeveloper;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
    require constraint statement { language "English" /* Software developers, system architects and product-line engineers need the middleware integration layer to use Eclipse S-CORE v0.9.0 within the assumptions of use that S-CORE v0.9.0 states for the applications using S-CORE. */ }
    attribute :>> source = "INC-MW-011 assumptionsOfUseConcern, ASM-MW-021; Eclipse S-CORE SW-platform assumptions (doc__platform_assumptions, version 1) in eclipse-score/score v0.7.2 (commit 6d65a262c2329328cb9cbdd276bb143b417c54a4), the score_platform version that reference_integration v0.9.0 (commit 71b00dda29e73433064f0b2536e916099ffe75a9) pins in known_good.json; Apache-2.0";
    attribute :>> rationale = "S-CORE states what the applications using its SW-platform must assume; an integration outside those assumptions is not the S-CORE integration the increment evaluates. The assumptions addressed to the system integrator, such as the operating system, are recorded in GAP-MW-034.";
  }

  occurrence <'SC-MW-006'> referenceVehicleSpeedValidationPlan : ValidationPlanningScenario {
    doc /* For NEED-MW-001, a planned stakeholder review. The member runs the
         * speed-path scenario (SC-MW-001) and the provider-loss scenario
         * (SC-MW-003). During those runs, can software developers, system
         * architects and product-line engineers confirm three outcomes?
         * - The non-braking velocity consumers of Autoware receive the
         *   reference vehicle speed with its meaning and unit intact.
         * - Speed loss shows as stale rather than as a frozen value.
         * - The result compares like for like with the AAOS SDV realization of
         *   the same signal. */
  }
  connection referenceVehicleSpeedValidationPlanning : ValidationPlanningAssociation
    connect needReferenceVehicleSpeedForAutoware to referenceVehicleSpeedValidationPlan;
  dependency referenceVehicleSpeedValidationFromSpeedPathScenario
    from referenceVehicleSpeedValidationPlan
    to DE4SDV_MiddlewareSCOREOperationalContext::carryReferenceVehicleSpeedIntoAutoware;
  dependency referenceVehicleSpeedValidationFromProviderLossScenario
    from referenceVehicleSpeedValidationPlan
    to DE4SDV_MiddlewareSCOREOperationalContext::degradeOnSpeedProviderLoss;

  occurrence <'SC-MW-007'> aebsSignalPathToHMIValidationPlan : ValidationPlanningScenario {
    doc /* For NEED-MW-002, a planned stakeholder review. The member runs the
         * AEBS-event scenario (SC-MW-002) and the HMI-guest loss scenario
         * (SC-MW-004). During those runs, can system architects, safety
         * experts and verification engineers confirm two outcomes?
         * - The HMI receives the AEBS signals in source order with each field
         *   attributed to its source.
         * - Nothing from the guest reaches the AEBS stack or the middleware,
         *   whether the guest runs, stalls or is down. */
  }
  connection aebsSignalPathToHMIValidationPlanning : ValidationPlanningAssociation
    connect needOneWayAEBSSignalPathToHMI to aebsSignalPathToHMIValidationPlan;
  dependency aebsSignalPathValidationFromAEBSEventScenario
    from aebsSignalPathToHMIValidationPlan
    to DE4SDV_MiddlewareSCOREOperationalContext::showAEBSEventOnHMI;
  dependency aebsSignalPathValidationFromHMIGuestLossScenario
    from aebsSignalPathToHMIValidationPlan
    to DE4SDV_MiddlewareSCOREOperationalContext::tolerateUnavailableOrStaleHMIGuest;

  occurrence <'SC-MW-008'> emergencyPathValidationPlan : ValidationPlanningScenario {
    doc /* For NEED-MW-003, a planned stakeholder review. In the AEBS-event
         * scenario (SC-MW-002), can safety experts and system architects
         * confirm two outcomes?
         * - The AEB node takes its velocity from a source that does not pass
         *   through the middleware integration layer.
         * - Its emergency intervention command goes to the vehicle command
         *   gate on the Linux host. That command does not pass through the
         *   middleware integration layer or the AAOS SDV guest.
         * No freedom-from-interference claim. */
  }
  connection emergencyPathValidationPlanning : ValidationPlanningAssociation
    connect needEmergencyPathWithoutMiddleware to emergencyPathValidationPlan;
  dependency emergencyPathValidationFromAEBSEventScenario
    from emergencyPathValidationPlan
    to DE4SDV_MiddlewareSCOREOperationalContext::showAEBSEventOnHMI;

  occurrence <'SC-MW-009'> scoreAssumptionsOfUseValidationPlan : ValidationPlanningScenario {
    doc /* For NEED-MW-004, a planned stakeholder review. In SC-MW-005, the
         * S-CORE services are started and the adapter is bound on the Linux
         * host. Against the S-CORE v0.9.0 assumptions of use, can software
         * developers, system architects and product-line engineers confirm two
         * points?
         * - The integration stays within the assumptions that apply to it.
         * - The assumptions that stay open are visible (GAP-MW-034).
         * No conformance claim. */
  }
  connection scoreAssumptionsOfUseValidationPlanning : ValidationPlanningAssociation
    connect needWithinSCOREAssumptionsOfUse to scoreAssumptionsOfUseValidationPlan;
  dependency scoreAssumptionsOfUseValidationFromServiceLifecycleScenario
    from scoreAssumptionsOfUseValidationPlan
    to DE4SDV_MiddlewareSCOREOperationalContext::startAndManageSCOREServices;

  requirement <'REQ-MW-010'> reqDeliverReferenceVehicleSpeed : FunctionalRequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* The middleware integration layer shall deliver each finite reference vehicle speed sample (VSS Vehicle.Speed, in km/h) from the vehicle-speed provider over Eclipse S-CORE communication to the velocity input of the Autoware vehicle velocity converter, as a longitudinal velocity in m/s equal to the sample divided by 3.6. */ }
    attribute :>> source = "NEED-MW-001; scenario SC-MW-001; like for like with AC-MW-010-01 and E-MW-013 of INC-MW-010 (the same signal, conversion and consumer, autoware_vehicle_velocity_converter); owner decision 2026-10-18";
    attribute :>> rationale = "The same reference signal, conversion and consumer as in the AAOS SDV realization make the S-CORE realization comparable with it. One deliberate deviation from that wiring: the speed does not travel on /vehicle/status/velocity_status, the velocity input of the AEB node, which by owner decision keeps a source that does not pass through the middleware integration layer, following the safety-path isolation intent of N-MW-004 and REQ-MW-006. The owner of the topic that reaches the converter is proposed in phase 7 (speedTranslationAllocation), and phase 8 chooses the topic names (GAP-MW-033; owner decision of 2026-10-18).";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when an observer independent of the middleware integration layer sees provider samples of 36 km/h and 72 km/h, carried over Eclipse S-CORE communication, arrive at the velocity input of the Autoware vehicle velocity converter as longitudinal velocities of 10 m/s and 20 m/s.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-011'> reqWithholdNonFiniteSpeedSample : FunctionalRequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* If a reference vehicle speed sample is not a finite number, then the middleware integration layer shall withhold it from Autoware. */ }
    attribute :>> source = "NEED-MW-001; scenario SC-MW-001; like for like with the non-finite case of AC-MW-010-01 of INC-MW-010";
    attribute :>> rationale = "A non-finite value would otherwise reach the velocity consumers of Autoware as if it were a measured speed.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when NaN, positive-infinity and negative-infinity samples published by the vehicle-speed provider produce no message at the velocity input of the Autoware vehicle velocity converter, while the finite samples published before and after them arrive.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-012'> reqIndicateStaleReferenceVehicleSpeed : FunctionalRequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* If the last finite reference vehicle speed sample from the vehicle-speed provider is older than 5 s, then the middleware integration layer shall publish a stale indication of the reference vehicle speed on the health topic that accompanies the speed topic of REQ-MW-010 no later than 6 s after that sample, and a restored indication on the same topic no later than 2 s after the next finite sample. */ }
    attribute :>> source = "NEED-MW-001; scenario SC-MW-003; like for like with E-MW-014 of INC-MW-010 (health topic /vehicle/status/velocity_status_health, max_age 5 s, a 1 s watchdog period, stale observed 5.8 s after the provider stopped, restored=healthy observed 2 s after the provider restarted)";
    attribute :>> rationale = "The Autoware side must be able to tell that the reference vehicle speed is no longer current, and that it is current again. The 5 s bound and the 1 s tolerance are those of the AAOS SDV realization, whose health topic accompanied its speed topic in the same way, so the two realizations compare like for like; the health topic is named with the speed topic (GAP-MW-033). The 2 s restoration bound is the one E-MW-014 observed. That realization only logged its restoration (restored=healthy) and did not publish it on its health topic; here the restoration goes on the health topic, because SC-MW-003 has the disposition restore on the ROS 2 side. The baseline health states (REQ-MW-004) carry the further step to unavailable.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when, after the vehicle-speed provider stops publishing, a stale indication of the reference vehicle speed appears on the health topic that accompanies the speed topic of REQ-MW-010 no later than 6 s after the last finite sample, and, after the provider resumes publishing, a restored indication appears on the same topic no later than 2 s after the next finite sample.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-013'> reqDeliverSpeedSampleAtMostOnce : FunctionalRequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* The middleware integration layer shall deliver each reference vehicle speed sample to the velocity input of the Autoware vehicle velocity converter at most once. */ }
    attribute :>> source = "NEED-MW-001; scenario SC-MW-003 (a stale, then unavailable, disposition instead of a frozen value)";
    attribute :>> rationale = "A last sample repeated after the provider stopped would reach Autoware as a frozen current speed.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when, after the vehicle-speed provider stops publishing, no further message appears at the velocity input of the Autoware vehicle velocity converter until the provider publishes again, and each delivered message corresponds to one distinct provider sample.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-014'> reqDeliverAEBSSignalsInSourceOrder : FunctionalRequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* While the HMI application in the AAOS SDV guest is subscribed, the middleware integration layer shall deliver each AEBS signal frame of the Autoware-based AEBS stack to the HMI application, in the order in which the AEBS stack produced the frames and with inter-arrival gaps below 500 ms. */ }
    attribute :>> source = "NEED-MW-002; scope item hmiPathInScope; scenario SC-MW-002; the reused HMI of INC-AEBS-010 shows a stale disposition after a 1 s receipt gap, and its frame source publishes every 100 ms";
    attribute :>> rationale = "The HMI can present the AEBS state in source order only if every frame reaches the guest in the order the AEBS stack produced it; gaps below half the 1 s staleness threshold of the HMI keep a running path from showing as stale.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when, over an AEBS event that runs MONITORING, WARNING, INTERVENTION and RELEASED with the HMI application subscribed, the HMI application receives every frame the AEBS stack produced on the Linux host, in the same order, without a sequence gap, and with inter-arrival gaps below 500 ms.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-015'> reqPreserveAEBSSignalProvenance : FunctionalRequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* The middleware integration layer shall keep each AEBS signal frame delivered to the AAOS SDV guest unchanged, field by field, including the source kind each field carries (native Autoware AEB output, DE4SDV coordinator output or display-derived; hmiPathInScope). */ }
    attribute :>> source = "NEED-MW-002; scope item hmiPathInScope (the per-field provenance INC-AEBS-010 assigns, with three source kinds); scenario SC-MW-002; owner decision 2026-10-18 (the requirement names no System 2 type)";
    attribute :>> rationale = "Coordinator output and display-derived values must never reach the HMI relabeled as native Autoware output, and no carried value may change on the way.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when every frame received in the AAOS SDV guest over an AEBS event equals, field by field and with the source kind each field carries, the frame the AEBS stack produced on the Linux host, so that no field that carries DE4SDV coordinator output or a display-derived value arrives marked as native Autoware AEB output.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-016'> reqNoApplicationDataFromHMIGuest : RequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* The middleware integration layer shall carry no application data from the AAOS SDV guest to the Linux host. */ }
    attribute :>> source = "NEED-MW-002; scope item hmiPathInScope (the one-way path); scenario SC-MW-004; ASM-MW-031; owner decision 2026-10-28 (the ROS 2 (DDS) criteria)";
    attribute :>> rationale = "With no application data flowing back, a running, stalled or failed guest cannot influence the AEBS stack or the middleware on the host; transport control, such as acknowledgements, is not application data. The criteria also cover ROS 2 (DDS) on the Linux host. A host process whose DDS port a guest domain can reach could take data from the guest outside the elements of the layer. So the criteria ask for ports that no guest domain reaches: a property, not a configuration. DDS on the loopback interface alone does not give it. CycloneDDS 0.10.5 binds its receive sockets to INADDR_ANY (ddsi_udp.c:453-456, 479-480), and the guests share the host's untagged network segment. The DDS finding names the elements of the layer. It extends to the other ROS 2 processes on the Linux host only while ASM-MW-031 holds, and the verification checks that assumption on the member.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when two findings hold. A guest domain of the layer is a domain under the hypervisor that the HMI path enters. First, the interface definition of the HMI path and the configuration of each element of the layer declare no endpoint on the Linux host for application data from a guest domain of the layer. Second, no DDS port on the Linux host of an element of the layer, nor, while ASM-MW-031 holds, of any other ROS 2 process on the Linux host, is reachable from any guest domain of the layer. A reachable port of an element of the layer fails the criteria. A verification that finds ASM-MW-031 not holding shows nothing about the other processes, and for them its outcome is inconclusive.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-019'> reqDiscardFramesWhileHMIUnsubscribed : FunctionalRequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* While the HMI application in the AAOS SDV guest is not subscribed, the middleware integration layer shall discard the AEBS signal frames of the Autoware-based AEBS stack instead of holding them for later delivery. */ }
    attribute :>> source = "NEED-MW-002; scenario SC-MW-004 (the guest or the HMI application down); ASM-MW-030; owner decision 2026-10-28 (the margin at the start of a subscription)";
    attribute :>> rationale = "A guest that is down or stalled must not make the host hold a growing backlog of frames. Such a backlog could influence the AEBS stack or the middleware on the host. The HMI also must not show old frames as current when it subscribes again. The clock that stamps a frame is not the clock that times the start of the HMI application's subscription. So a discard that compares the two clocks needs a margin before the start of the subscription. Without the margin, the discard could drop a frame produced after that start, which would break REQ-MW-014. GAP-MW-045 records the band that the margin leaves.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when, while ASM-MW-030 holds, the HMI application receives no frame that the AEBS stack produced more than a margin before the start of its current subscription. The production time comes from the clock of the frame's producer. The start of the subscription comes from the clock that times the start of the HMI application's subscription. The margin is the bound of ASM-MW-030 on the offset between these two clocks. A run in which ASM-MW-030 does not hold does not show the criteria met, and its outcome is inconclusive.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  /* Rule 5 of the increment workflow. The four HMI-path requirements above
   * apply only to a member product that also selects the HMI display. Owner
   * decision of 2026-10-22, INC-MW-011 phase 9. */
  dependency reqDeliverAEBSSignalsInSourceOrderOnHMIDisplay
    from reqDeliverAEBSSignalsInSourceOrder
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::capabilities::hmiDisplay;
  dependency reqPreserveAEBSSignalProvenanceOnHMIDisplay
    from reqPreserveAEBSSignalProvenance
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::capabilities::hmiDisplay;
  dependency reqNoApplicationDataFromHMIGuestOnHMIDisplay
    from reqNoApplicationDataFromHMIGuest
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::capabilities::hmiDisplay;
  dependency reqDiscardFramesWhileHMIUnsubscribedOnHMIDisplay
    from reqDiscardFramesWhileHMIUnsubscribed
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::capabilities::hmiDisplay;

  requirement <'REQ-MW-017'> reqNoEmergencyCommandOnMiddleware : RequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* The middleware integration layer shall carry no AEBS emergency intervention command. */ }
    attribute :>> source = "NEED-MW-003; ASM-MW-028; refines the direct vehicle-command path option of REQ-MW-006 (reqIsolateSafetyPath) for the S-CORE member";
    attribute :>> rationale = "The command keeps its direct path from the AEB node to the vehicle command gate on the Linux host. This does not define the failure-containment criteria of REQ-MW-006, so GAP-MW-029 stays open; REQ-MW-020 keeps the reference vehicle speed carried over S-CORE off the velocity input of the AEB node.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when inspection finds no element that carries the AEBS emergency intervention command. The inspection covers the S-CORE service configuration, the adapter interfaces, gatewayd, someipd, each element of the layer in a guest domain and the interface definition of the HMI path. The path of that command from the AEB node to the vehicle command gate on the Linux host contains no element of the middleware integration layer.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-020'> reqNoSpeedSampleToAEBVelocityInput : RequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* The middleware integration layer shall deliver no reference vehicle speed sample to the velocity input of the Autoware AEB node. */ }
    attribute :>> source = "NEED-MW-003; owner decision 2026-10-18 (the AEB node keeps a speed source that does not pass through the middleware integration layer)";
    attribute :>> rationale = "The velocity input of the braking decision stays free of the middleware integration layer, following the safety-path isolation intent of N-MW-004 and REQ-MW-006. Phase 7 proposes that no element of the integration layer publishes that input (speedTopicOwnershipProposal); its publisher in the member product stays open under GAP-MW-033. No freedom-from-interference claim is made.";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when inspection of the topic wiring of the member shows that no publisher of the velocity input of the Autoware AEB node belongs to the middleware integration layer.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-MW-018'> reqTerminateAdapterOnException : RequirementCandidate {
    subject integrationLayer :> DE4SDV_MiddlewareSCOREFraming::scoreMiddlewareIntegrationLayer;
    require constraint statement { language "English" /* The middleware integration layer shall abort the adapter process on every exception thrown in the adapter process. */ }
    attribute :>> source = "NEED-MW-004; Eclipse S-CORE aou_req__platform__no_exceptions (doc__platform_assumptions, version 1, eclipse-score/score v0.7.2), which applies to every application using the S-CORE SW-platform; ASM-MW-022";
    attribute :>> rationale = "S-CORE assumes that the applications using it do not handle exceptions and supports this with an abort on any thrown exception, which acts on the whole process. Within the integration layer the adapter is such an application, the S-CORE services being the platform itself, and the Autoware-based AEBS stack does not use S-CORE directly (ASM-MW-022). The feasibility risk for phase 8 is recorded in GAP-MW-034.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when an exception thrown in the adapter process, including one thrown inside a library the adapter links, aborts that process.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  connection reqDeliverReferenceVehicleSpeedDerivedFromReferenceVehicleSpeedForAutoware : DerivesFromNeed
    connect needReferenceVehicleSpeedForAutoware to reqDeliverReferenceVehicleSpeed;
  connection reqWithholdNonFiniteSpeedSampleDerivedFromReferenceVehicleSpeedForAutoware : DerivesFromNeed
    connect needReferenceVehicleSpeedForAutoware to reqWithholdNonFiniteSpeedSample;
  connection reqIndicateStaleReferenceVehicleSpeedDerivedFromReferenceVehicleSpeedForAutoware : DerivesFromNeed
    connect needReferenceVehicleSpeedForAutoware to reqIndicateStaleReferenceVehicleSpeed;
  connection reqDeliverSpeedSampleAtMostOnceDerivedFromReferenceVehicleSpeedForAutoware : DerivesFromNeed
    connect needReferenceVehicleSpeedForAutoware to reqDeliverSpeedSampleAtMostOnce;
  connection reqDeliverAEBSSignalsInSourceOrderDerivedFromOneWayAEBSSignalPathToHMI : DerivesFromNeed
    connect needOneWayAEBSSignalPathToHMI to reqDeliverAEBSSignalsInSourceOrder;
  connection reqPreserveAEBSSignalProvenanceDerivedFromOneWayAEBSSignalPathToHMI : DerivesFromNeed
    connect needOneWayAEBSSignalPathToHMI to reqPreserveAEBSSignalProvenance;
  connection reqNoApplicationDataFromHMIGuestDerivedFromOneWayAEBSSignalPathToHMI : DerivesFromNeed
    connect needOneWayAEBSSignalPathToHMI to reqNoApplicationDataFromHMIGuest;
  connection reqDiscardFramesWhileHMIUnsubscribedDerivedFromOneWayAEBSSignalPathToHMI : DerivesFromNeed
    connect needOneWayAEBSSignalPathToHMI to reqDiscardFramesWhileHMIUnsubscribed;
  connection reqNoEmergencyCommandOnMiddlewareDerivedFromEmergencyPathWithoutMiddleware : DerivesFromNeed
    connect needEmergencyPathWithoutMiddleware to reqNoEmergencyCommandOnMiddleware;
  connection reqNoSpeedSampleToAEBVelocityInputDerivedFromEmergencyPathWithoutMiddleware : DerivesFromNeed
    connect needEmergencyPathWithoutMiddleware to reqNoSpeedSampleToAEBVelocityInput;
  connection reqTerminateAdapterOnExceptionDerivedFromWithinSCOREAssumptionsOfUse : DerivesFromNeed
    connect needWithinSCOREAssumptionsOfUse to reqTerminateAdapterOnException;

  item <'GAP-MW-033'> gapSCORESpeedTopicOwnershipOpen : IncrementGap {
    doc /*
     * By owner decision (2026-10-18), the Autoware AEB node's velocity input
     * keeps a speed source that does not pass through the middleware
     * integration layer. Under that decision, the reference vehicle speed
     * carried over S-CORE goes to the non-braking consumers of Autoware
     * (REQ-MW-010, REQ-MW-020). Open items:
     * - the name and ownership of the topic that carries the S-CORE speed to
     *   the vehicle velocity converter, with its health topic (REQ-MW-012);
     * - the publishers of /vehicle/status/velocity_status, the velocity input
     *   of the AEB node, where the INC-AEBS-009B bench simulator is a second
     *   publisher.
     * Phase 7 proposes the owners of the speed and health topics
     * (speedTopicOwnershipProposal in
     * DE4SDV_MiddlewareSCORELogicalArchitecture). It also proposes that no
     * element of the integration layer publishes
     * /vehicle/status/velocity_status. The topic names and the member
     * product's publisher of that input stay open. By owner decision of
     * 2026-10-18, phase 8 settles the topic names, and the safety expert's
     * review is held until after phase 8. That review is due before this gap
     * closes, together with the assumptions-of-use split of GAP-MW-034. For
     * that review, note an indirect path in a full Autoware stack. There, the
     * S-CORE speed would still reach the vehicle command gate and the MRM
     * handler. It travels from the vehicle velocity converter through the EKF
     * localizer to /localization/kinematic_state. In INC-AEBS-009B,
     * aebs_009b_bench.launch.py maps that topic to the kinematics input of
     * the gate. The INC-AEBS-008 simulation deployment binds that topic to
     * the kinematic-state input of the MRM handler. That route is absent on
     * the INC-AEBS-009B bench, where the simulator publishes the kinematic
     * state and the predicted-trajectory input of the AEB node is blocked.
     * No safety or freedom-from-interference claim is made.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }
  dependency speedTopicGapOnAEBVelocityInput
    from gapSCORESpeedTopicOwnershipOpen
    to DE4SDV_AEBSPhysicalSoftwareRealization::AutowareAutonomousEmergencyBrakingNode::velocityIn;

  item <'GAP-MW-034'> gapSCOREAssumptionsOfUseOpen : IncrementGap {
    doc /*
     * The requirements of this increment leave two groups of items open.
     * First are the Eclipse S-CORE assumptions of use
     * (doc__platform_assumptions, version 1, eclipse-score/score v0.7.2) that
     * no requirement discharges. Second are the middleware baseline items
     * listed last.
     * aou_req__platform__no_heap_alloc_after_init is a
     * recommendation for applications; phase 8 records whether the adapter
     * allocates heap memory after initialization. aou_req__platform__testing
     * asks the integrator to run the S-CORE tests of the selected modules on
     * the selected operating system, hypervisor and hardware. Alternatively,
     * the integrator may argue equivalence. Phase 10 runs those tests or
     * argues equivalence for the Linux host.
     * aou_req__platform__bug_report asks the integrator to report
     * integration bugs to the supplier and to S-CORE. It is not met yet,
     * because the integration happens in phase 10. On 2026-10-22, DE4SDV
     * reported upstream the defects that its gateway feasibility run found
     * (GAP-MW-036).
     * aou_req__platform__posix_operating_system holds only as far as the
     * Linux host of ASM-MW-026 runs a configuration that S-CORE v0.9.0
     * supports. Its conformance to IEEE Std 1003.1 is not established. The
     * assumptions for systems with safety goals (the certifiable level, the
     * safety applications and the safety system) are not applied. No safety
     * goal is allocated to the integration layer, and no safety claim is
     * made. A safety expert reviews this split before GAP-MW-033 closes.
     * The supplier assumptions address the suppliers of the external software
     * elements S-CORE uses, such as the operating system of the Linux host.
     * This increment does not assess them. The vehicle-speed provider, a
     * context part outside the system of interest, also uses S-CORE
     * communication. The assumptions on applications apply to it too and are
     * not discharged here.
     * Feasibility risk for phase 8: REQ-MW-018 aborts the adapter process on
     * every thrown exception. This includes exceptions thrown inside the ROS
     * 2 client library and the Autoware interface helpers the adapter links.
     * Every such error stops the adapter. Therefore, the unavailable
     * indication of REQ-MW-004 must come from outside the adapter.
     * Middleware baseline items that face this member without being acted
     * on here: N-MW-005 (engagement with upstream maintainers) holds.
     * Outside this slice, its only action for S-CORE is the defect reports
     * of 2026-10-22 (GAP-MW-036). Deeper engagement stays out of scope
     * (scoreUpstreamEngagementOutOfScope). REQ-MW-008 and N-MW-009 cover
     * authenticated service binding across a trust boundary (GAP-MW-012).
     * They now face the hypervisor boundary between the Linux host and the
     * AAOS SDV guest. That trust boundary stays undefined. No security claim
     * is made.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  concern scoreMiddlewareRequirementTraceConcern : RequirementTraceConcern {
    doc /* Verification engineers and open-source reviewers need each middleware integration layer requirement traced to its need, with validation plans, verification status, criteria, and open gaps. This includes the planned validation of each need, each requirement's verification method, success criteria and verification status, and the gaps that stay open. */
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view scoreMiddlewareRequirementTraceView {
    viewpoint selectedRequirementTraceViewpoint : SystemRequirementTraceabilityViewpoint {
      frame scoreMiddlewareRequirementTraceConcern;
    }

    expose needReferenceVehicleSpeedForAutoware;
    expose needOneWayAEBSSignalPathToHMI;
    expose needEmergencyPathWithoutMiddleware;
    expose needWithinSCOREAssumptionsOfUse;
    expose referenceVehicleSpeedValidationPlan;
    expose aebsSignalPathToHMIValidationPlan;
    expose emergencyPathValidationPlan;
    expose scoreAssumptionsOfUseValidationPlan;
    expose reqDeliverReferenceVehicleSpeed;
    expose reqWithholdNonFiniteSpeedSample;
    expose reqIndicateStaleReferenceVehicleSpeed;
    expose reqDeliverSpeedSampleAtMostOnce;
    expose reqDeliverAEBSSignalsInSourceOrder;
    expose reqPreserveAEBSSignalProvenance;
    expose reqNoApplicationDataFromHMIGuest;
    expose reqDiscardFramesWhileHMIUnsubscribed;
    expose reqNoEmergencyCommandOnMiddleware;
    expose reqNoSpeedSampleToAEBVelocityInput;
    expose reqTerminateAdapterOnException;
    expose gapSCORESpeedTopicOwnershipOpen;
    expose gapSCOREAssumptionsOfUseOpen;
    render asTreeDiagram;
  }
}

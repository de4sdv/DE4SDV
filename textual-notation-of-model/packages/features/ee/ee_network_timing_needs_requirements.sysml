/*
 * DE4SDV E/E vehicle-network timing stakeholder needs and requirements.
 *
 * INC-EE-002, phase 4: the stakeholder needs of the timed zonal vehicle
 * network, the system of interest the charter declares. Each need is held by
 * the parties the timed vehicle network serves and leads its source with the
 * phase 1 concern it derives from. Each has one planned stakeholder review on
 * the scenarios of phase 2 it covers, carried out by the roles that check the
 * answer. Five concerns are reviewer questions: a need's source names them
 * and its review checks them.
 *
 * Each of these five concerns asks to see the answer that the view of a later
 * phase gives, and the timed vehicle network gives its roles nothing that
 * they use in their own work: eeCompetingLoadExchangeConcern, held by systems
 * engineers and safety experts, eeTrafficShapingPathConcern, held by system
 * architects and systems engineers, and eeTimedTopologyStructureConcern, held
 * by system architects and product-line engineers, ask about the competing
 * background flows across the boundary, the internal traffic-shaping path and
 * the extended zonal topology, and NEED-EE-004 names them;
 * eeClockSyncAllocationConcern, held by system architects and systems
 * engineers, asks which elements across the four compute nodes realize node
 * clock synchronization separately from System 2 controls, and NEED-EE-005
 * names it; eeTimingClockBehaviorConcern, held by safety experts and systems
 * engineers, asks about the temporal sequence from command issue through
 * transit under competing load and clock offset to arrival check, actuation
 * and stop response, and NEED-EE-006 names it. The stakeholder needs of
 * INC-DRIVING-002, INC-EE-001 and INC-HMI-001 keep such concerns as reviewer
 * questions in the same way.
 *
 * No hardware timing, safety, freedom-from-interference, compliance or
 * product-line admission claim is made, and no member product is claimed.
 */

package DE4SDV_EENetworkTimingNeedsRequirements {
  private import DE4SDV_MethodContext::*;
  private import DE4SDV_TraceVocabulary::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  /* ───────────────────── Phase 4: stakeholder needs ───────────────────── */

  requirement <'NEED-EE-004'> needBoundedCommandCarriageUnderCompetingLoad : StakeholderNeedCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* Vehicle occupants and road users need the timed vehicle network to carry each driving command that the central computer gives to the actuation ECU on each route of the command within bounded end-to-end delay and variation while competing background traffic shares the network, so that the actuation ECU applies that command to the vehicle. */ }
    attribute :>> source = "INC-EE-002 eeTimedVehicleCommandConcern, eeCompetingLoadExchangeConcern, eeTrafficShapingPathConcern, eeTimedTopologyStructureConcern, scope items eeTimingTopologyReuseInScope, eeTimingCompetingLoadInScope and eeTimingTrafficShapingInScope, assumptions asmEETimingBuildsOnINC001Baseline and asmEETimingControlledLoadComparison, gaps gapEETimingBudgetsNotSet, gapEETimingShapingMechanismOpen, gapEETimingClockSyncModelOpen and gapEETimingReferenceAdmissionOpen, scenarios SC-EE-008, SC-EE-009 and SC-EE-010";
    attribute :>> rationale = "Keeping end-to-end delay and variation bounded on each route of the reused INC-EE-001 topology (asmEETimingBuildsOnINC001Baseline) lets the actuation ECU receive and apply each driving command while competing background traffic shares the network; paired unshaped and shaped competing-load comparison belongs to the increment's verification framing (asmEETimingControlledLoadComparison). The form of the driving command comes from the INC-DRIVING-002 baseline as reused in INC-EE-001; concrete delay and variation limits wait for Phase 5 (gapEETimingBudgetsNotSet), and the traffic-shaping discipline, background traffic classes and node clock-synchronization mechanism wait for Phases 6 to 8 (gapEETimingShapingMechanismOpen, gapEETimingClockSyncModelOpen). The need states what vehicle occupants and road users expect, not how well the network meets it, and carries no timing claim for hardware, no safety claim and no claim of freedom from interference; reference vehicle-network scope status stays open beyond this increment (gapEETimingReferenceAdmissionOpen). Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on competing background traffic exchanges across the boundary, on the internal traffic-shaping and priority-separation path and on the elements extending the reused topology: its source names their concerns, and SC-EE-013 asks their questions.";
  }

  requirement <'NEED-EE-005'> needValidCommandAppliedUnderNodeClockOffset : StakeholderNeedCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* Vehicle occupants and road users need the timed vehicle network to apply to the vehicle each valid driving command that the central computer gives on each route of the command under bounded node clock offset and drift while competing background traffic shares the network. */ }
    attribute :>> source = "INC-EE-002 eeTimedVehicleCommandConcern, eeClockSyncAllocationConcern, scope items eeTimingClockSyncInScope and eeTimingCompetingLoadInScope, assumption asmEETimingSoftwareTestbedBounds, gaps gapEETimingBudgetsNotSet and gapEETimingClockSyncModelOpen, scenario SC-EE-011";
    attribute :>> rationale = "NEED-EE-004 asks for bounded end-to-end delay and variation under competing background traffic; this need adds that bounded clock offset and drift across the compute nodes do not prevent the actuation ECU from applying valid driving commands on each route. Concrete clock-offset limits and time-domain bindings wait for Phase 5 (gapEETimingBudgetsNotSet), and the System 1 node clock-synchronization mechanism waits for Phases 6 to 8 (gapEETimingClockSyncModelOpen), kept distinct from System 2 software testbed clock controls (asmEETimingSoftwareTestbedBounds). The need states what vehicle occupants and road users expect, not how synchronization is realized, and carries no timing claim for hardware, no safety claim and no claim of freedom from interference. Phase 5 derives its requirements and their limits. Phase 5 also derives from this need the requirements on allocating System 1 node clock-synchronization and clock-offset-handling roles across the compute nodes separately from System 2 controls: its source names eeClockSyncAllocationConcern, and SC-EE-014 asks its question.";
  }

  requirement <'NEED-EE-006'> needNoInvalidOrExpiredCommandAppliedUnderLoad : StakeholderNeedCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
    require constraint statement { language "English" /* Vehicle occupants and road users need the timed vehicle network to apply to the vehicle no driving command that a fault of the network, competing background traffic or node clock offset beyond its bound has made invalid or older than its age bound, on each route of the command. */ }
    attribute :>> source = "INC-EE-002 eeTimedVehicleCommandConcern, eeTimingClockBehaviorConcern, scope items eeTimingCompetingLoadInScope, eeTimingClockSyncInScope and eeTimingVerdictEvidenceInScope, assumption asmEETimingBuildsOnINC001Baseline, gaps gapEETimingBudgetsNotSet and gapEETimingClockSyncModelOpen, scenarios SC-EE-010, SC-EE-011 and SC-EE-012";
    attribute :>> rationale = "A driving command that a network fault, competing background traffic, link loss or node clock offset beyond its bound makes invalid or older than its age bound no longer stands for what the central computer gave, so the vehicle is not to act on it. This preserves the command-detection, invalid-command rejection and stop-response behavior of INC-EE-001 (REQ-EE-007 to REQ-EE-009, after REQ-MW-006, REQ-DRIVING-028 of INC-DRIVING-001 and REQ-DRIVING-039 of INC-DRIVING-002; asmEETimingBuildsOnINC001Baseline) under competing background traffic and node clock offset. NEED-EE-005 asks that valid commands stay applied within bounded clock offset and drift; this need adds that no command made invalid or older than its age bound by a network fault, competing background traffic or node clock offset beyond its bound is applied. Concrete age, clock-offset and delay limits wait for Phase 5 (gapEETimingBudgetsNotSet), and the node clock-synchronization mechanism waits for Phases 6 to 8 (gapEETimingClockSyncModelOpen). The need carries no timing claim for hardware, no safety claim and no claim of freedom from interference. Phase 5 derives its requirements and their limits, including the stop response when no valid command reaches actuation within its bound. Phase 5 also derives from this need the requirements on the temporal ordering and sequence from command issue through transit under competing load and clock offset to arrival check, actuation and stop response: its source names eeTimingClockBehaviorConcern, and SC-EE-015 asks its question.";
  }

  requirement <'NEED-EE-007'> needRunsIdentifyTimedNetworkConfiguration : StakeholderNeedCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder productLineEngineer : ProductLineEngineer;
    require constraint statement { language "English" /* Verification engineers and product-line engineers need each run of the timed vehicle network to identify the route that carried the driving command and the topology, traffic-shaping configuration, clock configuration and revision of the network that ran, so that each verdict is bound to what ran. */ }
    attribute :>> source = "INC-EE-002 eeTimingVerdictConcern, scope items eeTimingVerdictEvidenceInScope, eeTimingTopologyReuseInScope and eeTimingTrafficShapingInScope, assumptions asmEETimingSoftwareTestbedBounds and asmEETimingControlledLoadComparison, gaps gapEETimingTestbedOrchestrationOpen, gapEETimingHostJitterAndPreemptRt and gapEETimingReferenceAdmissionOpen, scenarios SC-EE-008 to SC-EE-012";
    attribute :>> rationale = "The lifecycle decision rests on a measured pass or fail verdict for each requirement on each route under paired unshaped and shaped competing load and clock-offset conditions (asmEETimingControlledLoadComparison), and a verdict holds only for the route, topology, traffic-shaping configuration, clock configuration and revision that ran. The driving-command stream, competing background load profile, host kernel timestamp probes, testbed orchestration (gapEETimingTestbedOrchestrationOpen), host scheduling-noise separation (gapEETimingHostJitterAndPreemptRt) and evaluators belong to System 2 and are bound there (asmEETimingSoftwareTestbedBounds), so this need covers only what the timed vehicle network itself runs. Every verdict holds for the software testbed on its host kernel only and is no timing claim for hardware, no safety claim and no claim of freedom from interference; reference vehicle-network scope status stays open beyond this increment (gapEETimingReferenceAdmissionOpen). Phase 5 derives its requirements.";
  }

  /* ───────────────── Phase 4: planned stakeholder reviews ───────────────── */

  part <'SC-EE-013'> boundedCommandCarriageValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-EE-004, a planned stakeholder review. While the
     * zone-controller route under shaped competing load, the direct link
     * under concurrent backbone load and the zone-controller route under
     * unshaped competing load run (SC-EE-008, SC-EE-009 and SC-EE-010), can
     * systems engineers and verification engineers confirm whether the
     * driving command that the actuation ECU applies on each route is the
     * command that the central computer gave within bounded end-to-end delay
     * and variation while competing background traffic shares the network?
     * Can systems engineers and safety experts tell which external
     * vehicle-domain applications exchange competing background traffic
     * across the system boundary alongside the driving command, and which
     * conceptual bulk-burst and steady background traffic flows enter the
     * timed vehicle network and leave toward their non-actuation destination
     * separately from the actuation output to the vehicle? Can system
     * architects and systems engineers tell which internal physical roles
     * exchange the driving command (entering across the Eclipse S-CORE
     * boundary interface onto the zone-controller route across the shared
     * Ethernet backbone or over the direct CAN FD link that bypasses the
     * backbone and zone controllers under concurrent backbone load)
     * alongside competing background flows (entering across the
     * competing-load boundary interface and leaving across the non-actuation
     * boundary interface via the Ethernet backbone and non-actuation zone),
     * where Ethernet traffic shaping and priority separation govern backbone
     * and node egress queuing, and whether they keep actuation routes
     * isolated from competing traffic and the non-actuation zone free of
     * actuation commands? And can system architects and product-line
     * engineers tell which physical and software elements extend the reused
     * INC-EE-001 four-node zonal vehicle-network topology to provide
     * Ethernet traffic shaping, priority queuing and node clock
     * synchronization, in which internal role each element is used, and
     * whether reference vehicle-network admission stays open beyond this
     * increment (gapEETimingReferenceAdmissionOpen)?
     */
  }
  connection boundedCommandCarriageValidationPlanning : ValidationPlanningAssociation
    connect needBoundedCommandCarriageUnderCompetingLoad to boundedCommandCarriageValidationPlan;
  dependency boundedCommandCarriageValidationFromShapedZoneRoute
    from boundedCommandCarriageValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandOnZoneRouteUnderShapedLoad;
  dependency boundedCommandCarriageValidationFromDirectLinkUnderLoad
    from boundedCommandCarriageValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandOnDirectLinkUnderBackboneLoad;
  dependency boundedCommandCarriageValidationFromUnshapedZoneRoute
    from boundedCommandCarriageValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandUnderUnshapedCompetingLoad;

  part <'SC-EE-014'> nodeClockOffsetValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-EE-005, a planned stakeholder review. While node clock
     * synchronization, clock offset and drift run under competing background
     * traffic on either route (SC-EE-011), can verification engineers and
     * systems engineers confirm whether the actuation ECU applies each valid
     * driving command that the central computer gave when node clock offset
     * and drift remain within their bound? And can system architects and
     * systems engineers tell which physical and software element roles
     * across the four compute nodes (the network side of the central
     * computer, the two zone controllers on the Ethernet backbone and the
     * actuation ECU on CAN FD) realize the conceptual node
     * clock-synchronization and clock-offset-handling roles
     * (gapEETimingClockSyncModelOpen), and whether System 1 synchronization
     * roles stay distinct from System 2 software testbed clock controls
     * (asmEETimingSoftwareTestbedBounds)?
     */
  }
  connection nodeClockOffsetValidationPlanning : ValidationPlanningAssociation
    connect needValidCommandAppliedUnderNodeClockOffset to nodeClockOffsetValidationPlan;
  dependency nodeClockOffsetValidationFromClockOffsetScenario
    from nodeClockOffsetValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandUnderNodeClockOffset;

  part <'SC-EE-015'> faultAndUntimelyCommandValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-EE-006, a planned stakeholder review. While unshaped
     * competing load on the zone-controller route, node clock offset beyond
     * tolerance, and a command fault, untimely command or link loss under
     * competing background traffic run (SC-EE-010, SC-EE-011 and SC-EE-012),
     * can verification engineers and safety experts confirm whether the
     * actuation ECU applied any driving command made invalid or older than
     * its age bound, and whether the stop response followed when no valid
     * command reached actuation within its bound, and when? And can safety
     * experts and systems engineers follow the temporal ordering and
     * sequence from driving-command issue through transit under competing
     * load to arrival check and actuation response, including the effect of
     * clock offset and drift on command age validity, end-to-end delay and
     * variation bounds, and preservation of the command-detection and
     * stop-response behavior of INC-EE-001, independent of the elements and
     * protocols that realize synchronization?
     */
  }
  connection faultAndUntimelyCommandValidationPlanning : ValidationPlanningAssociation
    connect needNoInvalidOrExpiredCommandAppliedUnderLoad to faultAndUntimelyCommandValidationPlan;
  dependency faultAndUntimelyCommandValidationFromUnshapedZoneRoute
    from faultAndUntimelyCommandValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandUnderUnshapedCompetingLoad;
  dependency faultAndUntimelyCommandValidationFromClockOffsetScenario
    from faultAndUntimelyCommandValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandUnderNodeClockOffset;
  dependency faultAndUntimelyCommandValidationFromFaultUnderLoad
    from faultAndUntimelyCommandValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::respondToFaultOrUntimelyCommandUnderLoad;

  part <'SC-EE-016'> timedRunIdentityValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-EE-007, a planned stakeholder review. While shaped competing
     * load on the zone-controller route, concurrent backbone load on the
     * direct link, unshaped competing load, node clock offset or drift, and
     * command faults or link loss under load run (SC-EE-008 to SC-EE-012),
     * can verification engineers and product-line engineers tell from each
     * run which route carried the driving command and which topology,
     * traffic-shaping configuration, clock configuration and revision of the
     * timed vehicle network ran, and whether each paired unshaped and shaped
     * verdict is bound to them (alongside the System 2 load profile, testbed
     * orchestration and host kernel)?
     */
  }
  connection timedRunIdentityValidationPlanning : ValidationPlanningAssociation
    connect needRunsIdentifyTimedNetworkConfiguration to timedRunIdentityValidationPlan;
  dependency timedRunIdentityValidationFromShapedZoneRoute
    from timedRunIdentityValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandOnZoneRouteUnderShapedLoad;
  dependency timedRunIdentityValidationFromDirectLinkUnderLoad
    from timedRunIdentityValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandOnDirectLinkUnderBackboneLoad;
  dependency timedRunIdentityValidationFromUnshapedZoneRoute
    from timedRunIdentityValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandUnderUnshapedCompetingLoad;
  dependency timedRunIdentityValidationFromClockOffsetScenario
    from timedRunIdentityValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandUnderNodeClockOffset;
  dependency timedRunIdentityValidationFromFaultUnderLoad
    from timedRunIdentityValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::respondToFaultOrUntimelyCommandUnderLoad;

  /* ─────────────────────────────── Views ─────────────────────────────── */

  concern eeNetworkTimingNeedsConcern : StakeholderNeedsConcern {
    doc /*
     * Systems engineers and product-line engineers need the stakeholder
     * needs of the timed zonal vehicle network with their statements and
     * sources, and the planned stakeholder review of each, to judge whether
     * the needs cover the concerns of phase 1.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  view eeNetworkTimingNeedsView : TVD::TableView {
    viewpoint selectedNeedsViewpoint : StakeholderRequirementDefinitionViewpoint {
      frame eeNetworkTimingNeedsConcern;
    }

    expose needBoundedCommandCarriageUnderCompetingLoad;
    expose needValidCommandAppliedUnderNodeClockOffset;
    expose needNoInvalidOrExpiredCommandAppliedUnderLoad;
    expose needRunsIdentifyTimedNetworkConfiguration;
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

  view eeNetworkTimingNeedValidationView : TVD::TableView {
    viewpoint selectedNeedValidationViewpoint : StakeholderRequirementDefinitionViewpoint {
      frame eeNetworkTimingNeedsConcern;
    }

    expose boundedCommandCarriageValidationPlan;
    expose nodeClockOffsetValidationPlan;
    expose faultAndUntimelyCommandValidationPlan;
    expose timedRunIdentityValidationPlan;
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

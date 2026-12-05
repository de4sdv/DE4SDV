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
 * Phase 5: thirteen requirements (REQ-EE-011 to REQ-EE-023) derived from the
 * four Phase 4 needs and preserving INC-EE-001 command-path properties
 * (REQ-EE-001 to REQ-EE-010, after REQ-MW-006, REQ-DRIVING-028 and
 * REQ-DRIVING-039) within the framing scope cap of at most thirteen
 * requirements (owner decision of 2026-12-01 raising the proposal cap from ten
 * so every obligation stays singular with clean Rule 5 isolation and separate
 * verdicts). Each requirement has one subject, the timed vehicle network, one
 * DerivesFromNeed link, one verification method and explicit success criteria.
 * Concrete timing budgets and stream floors set here with explicit time
 * domains: at least 80% competing background traffic byte carriage
 * across the Ethernet backbone (REQ-EE-015), 20 ms wall-clock carriage delay
 * ceiling including actuation check (REQ-EE-016), 5 ms wall-clock nearest-rank
 * 99th-minus-50th-percentile carriage-delay spread over at least 200 driving
 * commands (REQ-EE-017), 5 ms wall-clock node clock-offset magnitude bound
 * across the four compute nodes with the central computer local node clock
 * anchored to simulation time (REQ-EE-018), distributed local-clock
 * command-age validity window [-5 ms, +100 ms] of simulation time (REQ-EE-019
 * and REQ-EE-021), beyond-tolerance clock-offset-injection test points holding
 * +150 ms or -150 ms for the remainder of the run (SC-EE-011), and preserved
 * > 200 ms to <= 300 ms simulation-time stop-response onset (REQ-EE-022). The
 * comment on gapEETimingBudgetsNotSet records what Phase 5 fixes and what stays
 * open, and the comment on gapEETimingHostJitterAndPreemptRt and
 * gapEETimingTestbedOrchestrationOpen records System 2 obligations. Rule 5 of
 * the increment workflow makes a requirement core when its subject has no link
 * and it has none. Phase 3 records no feature candidate for the timed vehicle
 * network and leaves scope admission open. Phase 9 therefore leaves
 * eeTimedVehicleNetworkSystem unlinked as common-candidate content and claims
 * no member. Only REQ-EE-012 names the Eclipse S-CORE path, so Phase 9 links
 * it to eclipseSCORE in Rule 5's dependency form. The other twelve
 * requirements stay source-neutral and carry no feature link of their own.
 *
 * No hardware timing, safety, freedom-from-interference, compliance or
 * product-line admission claim is made, and no member product is claimed.
 */

package DE4SDV_EENetworkTimingNeedsRequirements {
  private import DE4SDV_RequirementsKernel::*;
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

  occurrence <'SC-EE-013'> boundedCommandCarriageValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-EE-004, a planned stakeholder review. This review runs across
     * SC-EE-008, SC-EE-009 and SC-EE-010. Those cover the zone-controller
     * route under shaped competing load, the direct link under concurrent
     * backbone load and the zone-controller route under unshaped competing
     * load. On each route, can systems engineers and verification engineers
     * confirm whether the actuation ECU applies the driving command that the
     * central computer gave? Can they confirm whether it does so within
     * bounded end-to-end delay and variation while competing background
     * traffic shares the network? Can systems engineers and safety experts
     * tell which external vehicle-domain applications exchange competing
     * background traffic across the system boundary alongside the driving
     * command? Can they tell which conceptual bulk-burst and steady
     * background traffic flows enter the timed vehicle network? Can they tell
     * which flows leave toward their non-actuation destination separately
     * from the actuation output to the vehicle? Can system architects and
     * systems engineers tell which internal physical roles exchange the
     * driving command alongside competing background flows? The driving
     * command enters across the Eclipse S-CORE boundary interface. It goes
     * onto the zone-controller route across the shared Ethernet backbone or
     * over the direct CAN FD link. That direct link bypasses the backbone
     * and zone controllers under concurrent backbone load. Competing
     * background flows enter across the competing-load boundary interface
     * and leave across the non-actuation boundary interface via the Ethernet
     * backbone and non-actuation zone. Can they tell where Ethernet traffic
     * shaping and priority separation govern backbone and node egress
     * queuing? Can they tell whether they keep actuation routes isolated
     * from competing traffic and the non-actuation zone free of actuation
     * commands? Can system architects and product-line engineers tell which
     * physical and software elements extend the reused INC-EE-001 four-node
     * zonal vehicle-network topology? Those extensions provide Ethernet
     * traffic shaping, priority queuing and node clock synchronization. Can
     * they tell in which internal role each element is used? Can they also
     * tell whether reference vehicle-network admission stays open beyond
     * this increment (gapEETimingReferenceAdmissionOpen)?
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

  occurrence <'SC-EE-014'> nodeClockOffsetValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-EE-005, a planned stakeholder review. This review runs during
     * node clock synchronization, clock offset and drift under competing
     * background traffic on either route (SC-EE-011). When node clock offset
     * and drift remain within their bound, can verification engineers and
     * systems engineers confirm the actuation ECU's response? Specifically,
     * can they confirm whether it applies each valid driving command that the
     * central computer gave? Can system architects and systems engineers tell
     * which physical and software element roles across the four compute nodes
     * realize the conceptual roles? Those conceptual roles are node
     * clock-synchronization and clock-offset-handling roles
     * (gapEETimingClockSyncModelOpen). Those four compute nodes are the
     * central computer network side, two zone controllers on the Ethernet
     * backbone, and the actuation ECU on CAN FD. Can they also tell whether
     * System 1 synchronization roles stay distinct from System 2 software
     * testbed clock controls (asmEETimingSoftwareTestbedBounds)?
     */
  }
  connection nodeClockOffsetValidationPlanning : ValidationPlanningAssociation
    connect needValidCommandAppliedUnderNodeClockOffset to nodeClockOffsetValidationPlan;
  dependency nodeClockOffsetValidationFromClockOffsetScenario
    from nodeClockOffsetValidationPlan
    to DE4SDV_EENetworkTimingOperationalContext::carryCommandUnderNodeClockOffset;

  occurrence <'SC-EE-015'> faultAndUntimelyCommandValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-EE-006, a planned stakeholder review. This review runs across
     * SC-EE-010, SC-EE-011 and SC-EE-012. Those cover unshaped competing load
     * on the zone-controller route and node clock offset beyond tolerance.
     * They also cover a command fault, untimely command or link loss under
     * competing background traffic. Can verification engineers and safety
     * experts confirm whether the actuation ECU applied any driving command
     * made invalid or older than its age bound? When no valid command reached
     * actuation within its bound, can they confirm whether the stop response
     * followed, and when? Can safety experts and systems engineers follow the
     * temporal ordering and sequence from driving-command issue through
     * transit under competing load? That sequence continues to arrival check
     * and actuation response, independent of the elements and protocols that
     * realize synchronization. It includes the effect of clock offset and
     * drift on command age validity, end-to-end delay and variation bounds.
     * It also includes preservation of the command-detection and
     * stop-response behavior of INC-EE-001.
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

  occurrence <'SC-EE-016'> timedRunIdentityValidationPlan : ValidationPlanningScenario {
    doc /*
     * For NEED-EE-007, a planned stakeholder review. This review runs across
     * SC-EE-008 to SC-EE-012. Those cover shaped competing load on the
     * zone-controller route, concurrent backbone load on the direct link and
     * unshaped competing load. They also cover node clock offset or drift,
     * and command faults or link loss under load. From each run, can
     * verification engineers and product-line engineers tell which route
     * carried the driving command? Can they tell which topology,
     * traffic-shaping configuration, clock configuration and revision of the
     * timed vehicle network ran? Can they also tell whether each paired
     * unshaped and shaped verdict is bound to them? That binding sits
     * alongside the System 2 load profile, testbed orchestration and host
     * kernel.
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

  /* ───────────────────── Phase 5: requirements ───────────────────── */

  comment termsOfTheTimedVehicleNetworkRequirements
    /*
     * Terms of the requirements of the timed vehicle network below, which the
     * needs above use in the same sense.
     * - Timed vehicle network: the system of interest that the charter
     *   declares: the reused INC-EE-001 four-node zonal vehicle-network
     *   topology (network side of the central computer, Ethernet backbone, two
     *   zone controllers, CAN FD bus of each zone, direct CAN FD link and
     *   actuation ECU) extended with Ethernet traffic shaping, priority queuing
     *   and node clock synchronization across the four compute nodes.
     * - Compute node: one of the four nodes of the timed vehicle network: the
     *   network side of the central computer, either zone controller or the
     *   actuation ECU.
     * - Element: a compute node or a link of the timed vehicle network: the
     *   network side of the central computer, a zone controller or the
     *   actuation ECU, or the Ethernet backbone, a CAN FD bus or the direct CAN
     *   FD link.
     * - Four-node zonal topology: the reused INC-EE-001 arrangement of
     *   elements: one central computer network node, two zone controllers
     *   acting as gateways between the Ethernet backbone and Controller Area
     *   Network Flexible Data-Rate (CAN FD), one Ethernet backbone between the
     *   central computer and the zone controllers, one CAN FD bus in each zone,
     *   and one direct CAN FD link from the central computer to the actuation
     *   ECU bypassing both zone controllers.
     * - Route: the way of a driving command from the command boundary interface
     *   to the actuation ECU: the zone-controller route passes the central
     *   computer network node, the Ethernet backbone, the actuation-zone
     *   controller and the actuation-zone CAN FD bus; the direct route passes
     *   the central computer network node and the direct CAN FD link. The
     *   elements of a route are those it passes and the actuation ECU.
     * - Active route: the route selected for a run, either the zone-controller
     *   route or the direct route.
     * - Command boundary interface: the interface on the central computer at
     *   which the timed vehicle network takes each driving command from the
     *   path that carries it there.
     * - Competing-load boundary interface: the interface on the central
     *   computer network side at which the timed vehicle network receives
     *   competing background traffic from external vehicle-domain applications.
     * - Non-actuation boundary interface: the interface at which competing
     *   background traffic leaves the timed vehicle network toward its
     *   non-actuation destination via the Ethernet backbone and non-actuation
     *   zone, separate from the actuation output to the vehicle.
     * - Background path: the path of competing background traffic from the
     *   competing-load boundary interface across the central computer network
     *   node, the Ethernet backbone and the non-actuation zone to the
     *   non-actuation boundary interface, excluding the actuation-zone
     *   controller, the actuation-zone CAN FD bus, the direct CAN FD link and
     *   the actuation ECU.
     * - Take: receive a driving command at the command boundary interface at
     *   the simulation time and wall-clock time at which the path that carries
     *   it there gives it.
     * - Carry: deliver a driving command from the command boundary interface to
     *   the actuation ECU once, in its order and with all five parts unchanged.
     * - Actuation ECU: the Electronic Control Unit (ECU) compute node on the
     *   actuation-zone CAN FD bus, at the end of both routes, that checks and
     *   applies driving commands to the vehicle.
     * - Vehicle: the subject vehicle that the actuation ECU drives, modeled by
     *   the virtual vehicle of the software testbed.
     * - Driving command: a steering and acceleration command in the 24-byte
     *   baseline form of INC-DRIVING-002 and INC-EE-001 with five parts: a
     *   steering angle in degrees, positive to the left; an acceleration in
     *   m/s², negative when it decelerates; an issue time in seconds of
     *   simulation time; a sequence count, an unsigned 32-bit count starting at
     *   1 in each run; and a check value, the 32-bit Cyclic Redundancy Check
     *   (CRC-32) over the other parts. The check value holds when it equals the
     *   CRC-32 over the other parts as they reach the actuation ECU.
     * - Detection parts: the issue time, the sequence count and the check value
     *   of a driving command, which reveal a delay, a loss or a repetition, and
     *   a corruption.
     * - Competing background traffic: bulk-burst and steady non-actuation
     *   Ethernet traffic flows offered at the competing-load boundary interface
     *   and carried across the background path alongside the driving command
     *   stream.
     * - Carriage delay: the elapsed wall-clock time from the instant the timed
     *   vehicle network takes a driving command at the command boundary
     *   interface to the instant the actuation ECU finishes receiving and
     *   checking that command, including committing it to the vehicle output
     *   when applied.
     * - Ninety-ninth-percentile minus fiftieth-percentile carriage delay: the
     *   difference between the nearest-rank 99th-percentile and nearest-rank
     *   50th-percentile carriage delay computed across all driving commands
     *   taken in a fault-free run, measuring queuing-delay spread while
     *   discounting isolated single-packet host outliers; the metric requires
     *   every driving command taken in that run to reach the actuation ECU.
     * - Local node clock: the clock read by a compute node on the
     *   simulation-time epoch; in every judged run, the central computer
     *   network node's local node clock equals simulation time, while the other
     *   three compute nodes track it through node clock synchronization except
     *   during clock-offset injection.
     * - Clock offset: the signed difference between the local node clock of a
     *   compute node and the local node clock of the central computer network
     *   node at the same wall-clock instant.
     * - Clock-offset injection: a System 2 disturbance that offsets the local
     *   node clock of the actuation ECU relative to the central computer
     *   network node by +150 ms or -150 ms and holds that offset for the
     *   remainder of the run during a beyond-tolerance run of SC-EE-011.
     * - Simulation time: the time of the virtual vehicle in seconds, advancing
     *   at 1:1 with host wall-clock time during each judged run; the issue time
     *   of each driving command counts on it.
     * - Wall-clock time: elapsed time measured on the host testbed's monotonic
     *   clock and kernel packet timestamps in seconds or milliseconds; every
     *   carriage-delay, delay-variation and clock-offset figure holds for the
     *   software testbed on its host kernel only.
     * - Run: one execution of the timed vehicle network on one active route of
     *   one scenario, from the first driving command given at the command
     *   boundary interface until 100 ms of simulation time after the last
     *   driving command given there.
     * - Fault: a disturbance injected from outside the timed vehicle network on
     *   one link of the active route that causes a driving command loss, a
     *   300 ms in-order delay on that link, a repetition, a part corruption or
     *   a link loss for the remainder of the run. A fault affects only the
     *   lost, repeated, corrupted or delayed command, each command on the link
     *   when link loss occurs and each command given to the link while it is
     *   down; a command that waits behind a delayed command is unaffected by
     *   the fault even though its carriage delay increases. A defect of an
     *   element is no fault.
     * - Judged run: a run of at least 200 driving commands (at least 20 s of
     *   simulation time at 100 ms cadence) in which the path to the command
     *   boundary interface gives each driving command there at most 50 ms of
     *   simulation time after its issue time, simulation time advances at 1:1
     *   with wall-clock time, the central computer network node's local node
     *   clock equals simulation time, and the competing background traffic
     *   profile runs as configured.
     * - Run set: the paired test campaign across SC-EE-008 to SC-EE-012: on the
     *   zone-controller route, a shaped competing-load run (SC-EE-008) paired
     *   on the same host, build, topology and competing-load profile with an
     *   unshaped control run (SC-EE-010) differing only in whether Ethernet
     *   traffic shaping is active; on the direct route, a
     *   concurrent-backbone-load run (SC-EE-009); on each route under shaped
     *   competing load (zone-controller route) or concurrent backbone load
     *   (direct route), a synchronized-clock run under bounded node clock drift
     *   without clock-offset injection and beyond-tolerance
     *   clock-offset-injection runs holding +150 ms and -150 ms for the
     *   remainder of the run (SC-EE-011); and on each route under shaped
     *   competing load (zone-controller route) or concurrent backbone load
     *   (direct route), a run for each of loss, 300 ms delay, repetition,
     *   corruption and link loss on each link of the active route (SC-EE-012).
     *   The run set is judged when every run in it is a judged run and the
     *   recorded timed network identities of the paired SC-EE-008 and
     *   SC-EE-010 runs match in commit, source diff and non-shaping
     *   configuration digests.
     * - Reference count: the highest sequence count among driving commands that
     *   reached the actuation ECU earlier in the run with a check value that
     *   holds; it is 0 at the start of each run.
     * - Valid driving command: a driving command that reaches the actuation ECU
     *   with a check value that holds, a sequence count one more than the
     *   reference count, and an issue time that is a finite number neither more
     *   than 100 ms of simulation time before nor more than 5 ms of simulation
     *   time after the actuation ECU's local node clock at arrival. A
     *   corruption that leaves the check value holding is judged by its
     *   sequence count and issue time alone: the bound of the check value.
     * - Apply: commit a valid driving command's steering angle and acceleration
     *   to the vehicle output at the actuation ECU upon arrival check without
     *   queued delay (within its carriage delay), and hold them as the output
     *   of the actuation ECU until it gives others.
     * - Stop response: from its start until the run ends, the actuation ECU
     *   gives the vehicle a deceleration of 4 m/s², within the tolerance of
     *   REQ-DRIVING-020, and the steering angle of the last valid driving
     *   command it applied, or 0° when it applied none (after REQ-DRIVING-020
     *   to REQ-DRIVING-022 and REQ-EE-009).
     * - Timed network configuration: every file and parameter setting that
     *   defines the four-node zonal topology, active route, traffic-shaping
     *   configuration, clock configuration and software of each element of the
     *   timed vehicle network.
     * - Timed network identity: the active route of the run; the DE4SDV
     *   repository commit and source diff from which the timed vehicle network
     *   software and timed network configuration were built; the Secure Hash
     *   Algorithm 256-bit (SHA-256) digest of each file of the timed network
     *   configuration; and every runtime setting read from outside a file,
     *   including traffic-shaping and clock configuration, verbatim.
     */

  requirement <'REQ-EE-011'> reqTimedTopologyExtendsZonalRoutes : RequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* The timed vehicle network shall hold the zone-controller route, the direct route, Ethernet traffic-shaping elements on the Ethernet backbone and compute-node egress interfaces, and node clock-synchronization elements on each of the four compute nodes in one four-node zonal topology. */ }
    attribute :>> source = "NEED-EE-004; eeTimedTopologyStructureConcern; scope item eeTimingTopologyReuseInScope; assumption asmEETimingBuildsOnINC001Baseline";
    attribute :>> rationale = "This is a design constraint on the structure of the timed vehicle network. Paired verdicts across the zone-controller route and the direct route under competing background traffic and node clock synchronization judge one candidate topology reused from INC-EE-001 (asmEETimingBuildsOnINC001Baseline) rather than separate networks. Keeping Ethernet traffic-shaping elements on the backbone and compute-node egress interfaces and node clock-synchronization elements explicit across all four compute nodes separates the network's own synchronization elements from System 2 software testbed clock controls (asmEETimingSoftwareTestbedBounds), matching eeClockSyncAllocationConcern under NEED-EE-005 (REQ-EE-018). Phases 6 to 8 decide the concrete traffic-shaping discipline (gapEETimingShapingMechanismOpen) and clock-synchronization mechanism (gapEETimingClockSyncModelOpen); reference vehicle-network admission stays open beyond this increment (gapEETimingReferenceAdmissionOpen).";
    attribute :>> verificationMethod = "inspect";
    attribute :>> successCriteria = "Met when inspection of the Phase 8 realization and the timed network configuration of each run of the run set shows one four-node zonal topology holding both routes, the Ethernet traffic-shaping elements on the Ethernet backbone and compute-node egress interfaces, and the node clock-synchronization elements of the timed vehicle network across all four compute nodes, separate from the clock controls of the software testbed.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-012'> reqTakeCommandsOnlyFromSCOREPath : RequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* The timed vehicle network shall take driving commands only from the Eclipse S-CORE path. */ }
    attribute :>> source = "NEED-EE-004; eeTrafficShapingPathConcern; scope item eeTimingTopologyReuseInScope; REQ-EE-002; scenarios SC-EE-008 to SC-EE-012";
    attribute :>> rationale = "This is a design constraint on the driving-command input boundary of the timed vehicle network, preserving INC-EE-001 REQ-EE-002. A command injected onto an internal link or CAN FD bus outside the command boundary interface would bypass the active route and traffic-shaping discipline. Keeping Eclipse S-CORE ingress in its own requirement isolates the product-line link under Rule 5 so Phase 9 links only REQ-EE-012 to the feature eclipseSCORE while path isolation (REQ-EE-013) remains source-neutral. No freedom-from-interference claim follows from ingress confinement.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each of its runs, every driving command observed on any element of the timed vehicle network was taken from the Eclipse S-CORE path at the command boundary interface.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-013'> reqIsolateActiveRouteAndBackgroundPath : RequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* In each run, the timed vehicle network shall confine driving commands to the elements of the active route and competing background traffic to the background path. */ }
    attribute :>> source = "NEED-EE-004; eeCompetingLoadExchangeConcern; eeTrafficShapingPathConcern; scope item eeTimingCompetingLoadInScope; REQ-EE-003; scenarios SC-EE-008 to SC-EE-012";
    attribute :>> rationale = "This is a design constraint on internal path isolation across the timed vehicle network, extending INC-EE-001 REQ-EE-003 to competing background traffic. A verdict holds for the active route only if every driving command observed on any element traverses only the active route and never enters inactive-route elements or the non-actuation zone, while competing background traffic enters only at the competing-load boundary interface, traverses only the background path, and never reaches the actuation-zone controller, the actuation-zone CAN FD bus, the direct CAN FD link or the actuation ECU. This statement is source-neutral and carries no feature link of its own. No freedom-from-interference claim follows from path isolation.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each of its runs, every driving command observed on any element of the timed vehicle network traverses only the elements of the active route with zero driving commands observed on inactive-route elements or in the non-actuation zone, and every competing background traffic packet enters at the competing-load boundary interface and traverses only the background path with zero competing background traffic packets observed on the actuation-zone controller, the actuation-zone CAN FD bus, the direct CAN FD link or the actuation ECU.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-014'> reqCarryUnaffectedCommandsUnchanged : FunctionalRequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* In each run in which traffic shaping is active or the direct route is selected, the timed vehicle network shall carry each driving command that no fault affects from the command boundary interface to the actuation ECU. */ }
    attribute :>> source = "NEED-EE-004; eeTimedVehicleCommandConcern; eeTrafficShapingPathConcern; scope item eeTimingTopologyReuseInScope; REQ-EE-004; scenarios SC-EE-008, SC-EE-009, SC-EE-011 and SC-EE-012";
    attribute :>> rationale = "Preserves INC-EE-001 REQ-EE-004 across shaped competing load (SC-EE-008), direct-route concurrent backbone load (SC-EE-009), clock-offset runs (SC-EE-011) and link-fault runs (SC-EE-012). Because the actuation ECU accepts a command only when its check value holds and its sequence count equals one more than the reference count, any loss, duplication, reordering or part alteration by a shaping queue or gateway invalidates the command and breaks downstream actuation. Requiring unaffected commands to be carried in SC-EE-012 ensures the network continues carrying the command stream around a fault (including after a repetition fault) rather than going silent; unshaped control runs (SC-EE-010) are excluded so backbone FIFO congestion can manifest without violating this requirement, while REQ-EE-023 confirms identical forwarding software across paired SC-EE-008 and SC-EE-010 runs.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each run in which traffic shaping is active or the direct route is selected (SC-EE-008, SC-EE-009, SC-EE-011 and SC-EE-012), the driving commands reaching the actuation ECU, apart from those affected by a fault, are every driving command taken at the command boundary interface without those, each once, in its order and with all five parts unchanged.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-015'> reqCarryCompetingBackgroundTrafficAcrossBackbone : FunctionalRequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* In each run without Ethernet backbone link loss, the timed vehicle network shall deliver at least 80% of the offered competing background traffic bytes from the competing-load boundary interface across the background path to the non-actuation boundary interface. */ }
    attribute :>> source = "NEED-EE-004; eeCompetingLoadExchangeConcern; eeTrafficShapingPathConcern; scope items eeTimingCompetingLoadInScope and eeTimingTrafficShapingInScope; scenarios SC-EE-008 to SC-EE-012";
    attribute :>> rationale = "Prevents trivial satisfaction of the driving-command carriage-delay and delay-spread bounds (REQ-EE-016 and REQ-EE-017) by discarding competing background traffic at ingress before the Ethernet backbone. Because the 10 Hz 24-byte driving command stream consumes less than 0.1% of Ethernet backbone capacity, a real traffic shaper protecting actuation frames leaves nearly all backbone bandwidth available for competing background traffic while allowing bounded burst tail-drop up to 20%. Excluding only the SC-EE-012 Ethernet backbone link-loss run matches the physical severance of the backbone in that run. No freedom-from-interference claim and no timing claim for hardware follow from background traffic carriage.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each run without Ethernet backbone link loss (SC-EE-008, SC-EE-009, SC-EE-010, SC-EE-011 and every run of SC-EE-012 other than Ethernet backbone link loss), at least 80% of the competing background traffic bytes offered at the competing-load boundary interface traverse the Ethernet backbone across the background path and reach the non-actuation boundary interface.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-016'> reqCarryCommandWithin20MsUnderShapedLoad : RequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* In each run that has no 300 ms delay fault and in which traffic shaping is active or the direct route is selected, the timed vehicle network shall hold the carriage delay of each driving command that no fault affects within 20 ms of wall-clock time. */ }
    attribute :>> source = "NEED-EE-004; eeTimedVehicleCommandConcern; eeTrafficShapingPathConcern; gap gapEETimingBudgetsNotSet; scenarios SC-EE-008, SC-EE-009, SC-EE-011 and SC-EE-012";
    attribute :>> rationale = "This is a performance requirement on end-to-end carriage delay under competing background traffic (gapEETimingBudgetsNotSet). INC-EE-001 REQ-EE-005 gave the unloaded network 50 ms of simulation time out of the 100 ms command age limit, leaving 50 ms to the path before the command boundary interface in a judged run. Tightening the timed network share to 20 ms of wall-clock time (including actuation-ECU receipt, check and output commit when applied, with simulation time advancing at 1:1 with wall-clock time) leaves 30 ms of age headroom for bounded node clock offset (+5 ms under REQ-EE-018) and margin on a standard Linux host kernel without PREEMPT_RT. Covering unaffected commands in SC-EE-012 loss, repetition, corruption and link-loss runs guarantees at least 230 ms between valid commands across a single loss or corruption (deterministic stop-response onset under REQ-EE-022) and at most 170 ms across a repetition (no false stop response). Unshaped control runs (SC-EE-010) and 300 ms link-delay fault runs (SC-EE-012, where commands queue behind the held frame) are outside this bound; clock-offset injection in SC-EE-011 alters local node clocks, not wall-clock carriage delay, so all runs of SC-EE-011 stay within it. Every figure holds for the software testbed on its host kernel only and makes no timing claim for hardware (asmEETimingSoftwareTestbedBounds).";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each run without a 300 ms delay fault in which traffic shaping is active or the direct route is selected (SC-EE-008, SC-EE-009, SC-EE-011 and loss, repetition, corruption and link-loss runs of SC-EE-012), every driving command taken at the command boundary interface that no fault affects reaches the actuation ECU with a carriage delay of at most 20 ms of wall-clock time.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-017'> reqBoundDelaySpreadWithin5Ms : RequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* In each fault-free run in which traffic shaping is active or the direct route is selected, the timed vehicle network shall hold the ninety-ninth-percentile minus fiftieth-percentile carriage delay of the driving commands within 5 ms of wall-clock time. */ }
    attribute :>> source = "NEED-EE-004; eeTimedVehicleCommandConcern; eeTrafficShapingPathConcern; gaps gapEETimingBudgetsNotSet and gapEETimingHostJitterAndPreemptRt; scenarios SC-EE-008, SC-EE-009 and SC-EE-011";
    attribute :>> rationale = "This is a performance requirement on carriage-delay spread under competing background traffic (gapEETimingBudgetsNotSet). Bounding the nearest-rank 99th-percentile minus 50th-percentile carriage delay to 5 ms of wall-clock time over a judged run of at least 200 driving commands verifies that Ethernet traffic shaping or the direct route keeps queuing delay tight under bulk-burst and steady background flows while genuinely discounting up to two isolated single-packet host scheduling outliers on a non-PREEMPT_RT cloud VM kernel (gapEETimingHostJitterAndPreemptRt), while REQ-EE-016 caps every individual command at 20 ms and any unarrived command fails the metric. Comparing SC-EE-008 against the paired unshaped control run SC-EE-010 on the same host, build and competing-load profile confirms that the shaping discipline drives the separation (asmEETimingControlledLoadComparison). Unshaped control runs (SC-EE-010) and fault runs (SC-EE-012) are outside this bound; clock-offset injection in SC-EE-011 does not alter wall-clock carriage delay, so all runs of SC-EE-011 stay within it. Every figure holds for the software testbed on its host kernel only and makes no timing claim for hardware (asmEETimingSoftwareTestbedBounds).";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each fault-free run in which traffic shaping is active or the direct route is selected (SC-EE-008, SC-EE-009 and SC-EE-011), every driving command taken at the command boundary interface reaches the actuation ECU and the nearest-rank ninety-ninth-percentile minus fiftieth-percentile carriage delay across all driving commands of the run is at most 5 ms of wall-clock time.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-018'> reqKeepNodeClockOffsetWithin5Ms : RequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* In each run that has no link loss or 300 ms delay fault or clock-offset injection and in which traffic shaping is active or the direct route is selected, the timed vehicle network shall hold the clock offset between each other compute node and the central computer network node within 5 ms in magnitude of wall-clock time. */ }
    attribute :>> source = "NEED-EE-005; eeClockSyncAllocationConcern; scope item eeTimingClockSyncInScope; gaps gapEETimingBudgetsNotSet and gapEETimingClockSyncModelOpen; scenarios SC-EE-008, SC-EE-009, SC-EE-011 and SC-EE-012";
    attribute :>> rationale = "This is a performance requirement on node clock synchronization across the four compute nodes (gapEETimingBudgetsNotSet, eeClockSyncAllocationConcern). With the central computer network node's local node clock anchored to simulation time in every judged run, holding absolute clock offset within 5 ms of wall-clock time throughout the run bounds cumulative node clock drift across the run and ensures that worst-case observed command age under maximum path share (50 ms), maximum shaped carriage delay (20 ms) and +5 ms positive actuation-clock offset stays at 75 ms (25 ms below the 100 ms validity bound), while worst-case -5 ms negative actuation-clock offset stays inside the -5 ms lower validity bound and worst-case consecutive command spacing stays at 170 ms of wall-clock time (180 ms even across a full 10 ms offset swing, below the 200 ms stop-response onset). Covering SC-EE-012 loss, repetition and corruption runs ensures clock drift cannot cause a false stop response after a repetition fault. Unshaped control runs (SC-EE-010), beyond-tolerance clock-offset-injection runs of SC-EE-011, link-loss runs and 300 ms link-delay runs of SC-EE-012 (where a severed or delayed link can perturb synchronization) are outside this bound. Phases 6 to 8 choose the System 1 synchronization mechanism across the four compute nodes separately from System 2 controls (gapEETimingClockSyncModelOpen). Every figure holds for the software testbed on its host kernel only and makes no timing claim for hardware (asmEETimingSoftwareTestbedBounds).";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each run without link loss, a 300 ms delay fault or clock-offset injection in which traffic shaping is active or the direct route is selected (SC-EE-008, SC-EE-009, synchronized-clock runs of SC-EE-011 and loss, repetition and corruption runs of SC-EE-012), the magnitude of the clock offset between each other compute node and the central computer network node remains at most 5 ms of wall-clock time throughout the run.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-019'> reqApplyValidCommandsUnderClockOffsetAndLoad : FunctionalRequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* Until more than 200 ms of simulation time pass with no valid driving command reaching the actuation ECU or the stop response starts, the timed vehicle network shall apply each valid driving command at the actuation ECU. */ }
    attribute :>> source = "NEED-EE-005; eeTimedVehicleCommandConcern; eeTimingClockBehaviorConcern; gap gapEETimingBudgetsNotSet; scenarios SC-EE-008 to SC-EE-012";
    attribute :>> rationale = "Preserves INC-EE-001 REQ-EE-006 under competing background traffic and distributed node clocks with bounded offset and clock drift. Under the valid driving command term, the actuation ECU evaluates command age against its own local node clock across [-5 ms, +100 ms] of simulation time so that bounded negative clock offset up to -5 ms does not cause false exclusion of a valid command while bounded positive offset up to +5 ms leaves 25 ms margin below 100 ms at maximum path share (50 ms) and maximum shaped carriage delay (20 ms). Applying commits each valid command upon arrival check without queued delay inside its carriage delay, keeping the check feasible on continuous 1:1 Linux wall-clock time. After a repetition fault in SC-EE-012, REQ-EE-014, REQ-EE-016 and REQ-EE-018 keep the next unaffected valid command within 170 ms and within bounded clock offset, so it is applied without entering the stop response. Once more than 200 ms of simulation time pass without a valid driving command reaching actuation, the stop response is due (REQ-EE-022) and no later command is applied; stating that 200 ms boundary directly in the statement aligns it with the criteria even while onset lies inside its (200 ms, 300 ms] tolerance. Every figure holds for the software testbed on its host kernel only and makes no timing claim for hardware and no safety claim (asmEETimingSoftwareTestbedBounds).";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each of its runs, the actuation ECU applies each valid driving command that reaches it before the stop response starts and at most 200 ms of simulation time after the preceding valid driving command reached it, or after the run started when it is the first, upon arrival check without queued delay.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-020'> reqPassDetectionPartsUnchangedUnderLoad : RequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* At each element, the timed vehicle network shall pass the detection parts of each driving command on to the actuation ECU as the element received the detection parts, without computing a detection part anew. */ }
    attribute :>> source = "NEED-EE-006; eeTimingClockBehaviorConcern; REQ-EE-007; REQ-DRIVING-039; scenarios SC-EE-010 to SC-EE-012";
    attribute :>> rationale = "This is a design constraint preserving INC-EE-001 REQ-EE-007 and REQ-DRIVING-039 across the extended traffic-shaping and clock-synchronization elements. A shaping queue, zone-controller gateway or clock-handling module that re-stamps the command issue time, rewrites its sequence count or recomputes its check value would hide transit delay, competing-load aging, clock-offset violation or corruption from the actuation ECU. Because no test can distinguish a recomputed check value over unchanged fields from the original one, verification is by analysis of the Phase 8 realization and the records of SC-EE-010 to SC-EE-012. Makes no freedom-from-interference claim.";
    attribute :>> verificationMethod = "analyze";
    attribute :>> successCriteria = "Met when the run set is judged and analysis of the Phase 8 realization and the records of SC-EE-010 to SC-EE-012 shows, for every element of each route including traffic-shaping and clock-synchronization modules, that the element passes on the issue time, sequence count and check value of each driving command as received and computes none of them anew.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-021'> reqGiveOnlyLastValidCommandUnderLoad : FunctionalRequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* Until the stop response starts, the timed vehicle network shall give the vehicle at the actuation ECU only the steering angle and the acceleration of the last valid driving command applied by the actuation ECU. */ }
    attribute :>> source = "NEED-EE-006; eeTimingClockBehaviorConcern; REQ-EE-008; REQ-MW-006; REQ-DRIVING-039; scenarios SC-EE-010 to SC-EE-012";
    attribute :>> rationale = "Preserves INC-EE-001 REQ-EE-008 and the actuation share of REQ-MW-006 under unshaped competing load (SC-EE-010), beyond-tolerance clock-offset injection (SC-EE-011 holding +150 ms or -150 ms for the remainder of the run) and injected link faults (SC-EE-012). Any command whose check value does not hold, whose sequence count is not one more than the reference count, or whose issue time lies more than 100 ms before or more than 5 ms after the actuation ECU's local node clock at arrival is invalid and is never applied; the actuation ECU holds the steering angle and acceleration of the last valid command it applied, and gives nothing before applying the first. Applying an invalid command, a neutral control or an uncommanded value violates this requirement. No safety claim and no freedom-from-interference claim are made.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each of its runs, what the actuation ECU gives the vehicle before the stop response starts is solely the steering angle and acceleration of the last valid driving command it applied, and nothing before it applies the first.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-022'> reqStartStopResponseAfter200MsUnderLoad : FunctionalRequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* When more than 200 ms of simulation time pass with no valid driving command reaching the actuation ECU, the timed vehicle network shall start the stop response at the actuation ECU later than 200 ms and at most 300 ms of simulation time after the last valid driving command arrived or after run start. */ }
    attribute :>> source = "NEED-EE-006; eeTimingClockBehaviorConcern; REQ-EE-009; REQ-DRIVING-028; scenarios SC-EE-010 to SC-EE-012";
    attribute :>> rationale = "Preserves INC-EE-001 REQ-EE-009 and the vehicle-network share of REQ-DRIVING-028 under competing background traffic, node clock offset and link faults. At the inherited 100 ms command cadence, a command arriving at exactly 200 ms counts as within bound; under maximum shaped budgets (50 ms path share, 20 ms carriage delay under REQ-EE-016 and +-5 ms clock offset under REQ-EE-018), consecutive valid commands arrive at most 170 ms of wall-clock time apart (180 ms even across a 10 ms offset swing), so no fault-free shaped, direct-route, synchronized-clock or repetition-fault run triggers the stop response. Conversely, because REQ-EE-016 bounds unaffected commands at 20 ms in SC-EE-012 loss and corruption runs, a single loss or corruption leaves at least 230 ms between valid commands (30 ms past 200 ms), guaranteeing stop-response onset. The elapsed-absence timer at the actuation ECU counts elapsed local time since the last valid driving command arrived, independent of synchronized clock-offset steps, so a clock-offset step causes the stop response only after more than 200 ms pass without a valid driving command. Under beyond-tolerance clock-offset injection (SC-EE-011 holding +150 ms or -150 ms for the remainder of the run, leaving observed command age at least 50 ms past +100 ms or at least 75 ms below -5 ms even at maximum 70 ms transit delay), 300 ms link delay, loss, corruption or link loss (SC-EE-012), or sustained unshaped backbone congestion preventing any valid command from reaching actuation for more than 200 ms (SC-EE-010), the stop response starts from later than 200 ms to at most 300 ms of simulation time and holds until run end. Every figure holds for the software testbed on its host kernel only and makes no timing claim for hardware and no safety claim (asmEETimingSoftwareTestbedBounds).";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when the run set is judged and, in each of its runs in which more than 200 ms of simulation time pass with no valid driving command reaching the actuation ECU, the actuation ECU gives the vehicle the stop response from later than 200 ms and at most 300 ms of simulation time after the last valid driving command reached it, or after run start when none did, until run end, and applies no driving command reaching it after those 200 ms; and when no run of the run set starts the stop response at another time.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  requirement <'REQ-EE-023'> reqRecordTimedNetworkIdentity : FunctionalRequirementCandidate {
    subject timedVehicleNetwork :> DE4SDV_EENetworkTimingFraming::eeTimedVehicleNetworkSystem;
    require constraint statement { language "English" /* The timed vehicle network shall record the timed network identity of each run before taking the first driving command of the run. */ }
    attribute :>> source = "NEED-EE-007; eeTimingVerdictConcern; scope item eeTimingVerdictEvidenceInScope; scenarios SC-EE-008 to SC-EE-012";
    attribute :>> rationale = "Extends INC-EE-001 REQ-EE-010 so every paired unshaped and shaped verdict across SC-EE-008 to SC-EE-012 is bound reproducibly to the active route, topology, traffic-shaping configuration, clock configuration and build revision that ran. Recording the repository commit, source diff and SHA-256 digest of every timed network configuration file lets an independent engineer reproduce every file digest from source control, while recording external runtime settings verbatim binds settings supplied outside files and lets the judged run set confirm that paired SC-EE-008 and SC-EE-010 runs share the identical network build, topology and non-shaping configuration (asmEETimingControlledLoadComparison). The driving-command recording, competing-load profile, host kernel metadata, timestamp probes and evaluators belong to System 2 and are bound there (asmEETimingSoftwareTestbedBounds, gapEETimingTestbedOrchestrationOpen). Phase 8 names the timed network configuration files.";
    attribute :>> verificationMethod = "test";
    attribute :>> successCriteria = "Met when each run of the run set records its timed network identity before the timed vehicle network takes its first driving command; when the recorded active route matches the route traversed by the run's commands; when the hashed files match the timed network configuration files named in Phase 8; when checking out the named commit, applying the recorded source diff and hashing those files reproduces every recorded file digest; and when every recorded external runtime setting matches the verbatim runtime setting applied to the run.";
    attribute :>> verificationStatus = VVStatus::NotStarted;
  }

  connection timedTopologyExtendsZonalRoutesDerivation : DerivesFromNeed
    connect needBoundedCommandCarriageUnderCompetingLoad to reqTimedTopologyExtendsZonalRoutes;
  connection takeCommandsOnlyFromSCOREPathDerivation : DerivesFromNeed
    connect needBoundedCommandCarriageUnderCompetingLoad to reqTakeCommandsOnlyFromSCOREPath;
  connection isolateActiveRouteAndBackgroundPathDerivation : DerivesFromNeed
    connect needBoundedCommandCarriageUnderCompetingLoad to reqIsolateActiveRouteAndBackgroundPath;
  connection carryUnaffectedCommandsUnchangedDerivation : DerivesFromNeed
    connect needBoundedCommandCarriageUnderCompetingLoad to reqCarryUnaffectedCommandsUnchanged;
  connection carryCompetingBackgroundTrafficAcrossBackboneDerivation : DerivesFromNeed
    connect needBoundedCommandCarriageUnderCompetingLoad to reqCarryCompetingBackgroundTrafficAcrossBackbone;
  connection carryCommandWithin20MsUnderShapedLoadDerivation : DerivesFromNeed
    connect needBoundedCommandCarriageUnderCompetingLoad to reqCarryCommandWithin20MsUnderShapedLoad;
  connection boundDelaySpreadWithin5MsDerivation : DerivesFromNeed
    connect needBoundedCommandCarriageUnderCompetingLoad to reqBoundDelaySpreadWithin5Ms;
  connection keepNodeClockOffsetWithin5MsDerivation : DerivesFromNeed
    connect needValidCommandAppliedUnderNodeClockOffset to reqKeepNodeClockOffsetWithin5Ms;
  connection applyValidCommandsUnderClockOffsetAndLoadDerivation : DerivesFromNeed
    connect needValidCommandAppliedUnderNodeClockOffset to reqApplyValidCommandsUnderClockOffsetAndLoad;
  connection passDetectionPartsUnchangedUnderLoadDerivation : DerivesFromNeed
    connect needNoInvalidOrExpiredCommandAppliedUnderLoad to reqPassDetectionPartsUnchangedUnderLoad;
  connection giveOnlyLastValidCommandUnderLoadDerivation : DerivesFromNeed
    connect needNoInvalidOrExpiredCommandAppliedUnderLoad to reqGiveOnlyLastValidCommandUnderLoad;
  connection startStopResponseAfter200MsUnderLoadDerivation : DerivesFromNeed
    connect needNoInvalidOrExpiredCommandAppliedUnderLoad to reqStartStopResponseAfter200MsUnderLoad;
  connection recordTimedNetworkIdentityDerivation : DerivesFromNeed
    connect needRunsIdentifyTimedNetworkConfiguration to reqRecordTimedNetworkIdentity;

  /* Rule 5 of the increment workflow (dependency form, phase 9). Phase 3
   * classes the timed vehicle network as common-candidate content with no
   * feature. eeTimedVehicleNetworkSystem therefore carries no feature link.
   * Only REQ-EE-012 names the Eclipse S-CORE path, so it depends on
   * eclipseSCORE. The other twelve requirements carry no feature link. */
  dependency reqTakeCommandsOnlyFromSCOREPathOnEclipseSCORE
    from reqTakeCommandsOnlyFromSCOREPath
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::eclipseSCORE;

  comment timingBudgetsFixedInPhase5 about DE4SDV_EENetworkTimingFraming::gapEETimingBudgetsNotSet
    /*
     * What phase 5 fixes of this gap, and what stays open. Fixed: at least 80%
     * competing background traffic byte carriage across the Ethernet backbone (REQ-EE-015), 20 ms wall-clock carriage delay ceiling including
     * actuation check (REQ-EE-016), 5 ms wall-clock nearest-rank
     * 99th-percentile minus 50th-percentile carriage-delay spread over at least
     * 200 driving commands (REQ-EE-017), 5 ms wall-clock absolute node
     * clock-offset magnitude bound across the four compute nodes with
     * central-computer local node clock anchored to simulation time
     * (REQ-EE-018), distributed local-clock command-age validity window
     * [-5 ms, +100 ms] of simulation time (REQ-EE-019 and REQ-EE-021),
     * beyond-tolerance clock-offset-injection test points holding +150 ms or
     * -150 ms for the remainder of the run (SC-EE-011), and preserved > 200 ms
     * to <= 300 ms simulation-time stop-response onset (REQ-EE-022) at the
     * inherited 100 ms command cadence. Open, for phases 6 to 8 and the host
     * readiness probe: concrete System 1 traffic-shaping discipline and
     * background traffic classes (gapEETimingShapingMechanismOpen), System 1
     * node clock-synchronization mechanism (gapEETimingClockSyncModelOpen),
     * exact judged stream slice length of at least 200 commands confirmed in
     * Phase 10, and readiness-probe verification on the target non-PREEMPT_RT
     * kernel before Phase 10; any budget revision after the readiness probe
     * requires an explicit owner decision.
     */

  comment timedTestbedObligationsOfPhase5 about DE4SDV_EENetworkTimingFraming::gapEETimingHostJitterAndPreemptRt, DE4SDV_EENetworkTimingFraming::gapEETimingTestbedOrchestrationOpen
    /*
     * What the criteria of phase 5 ask of System 2, whose testbed is not
     * chosen: each is an obligation of the verification environment and none a
     * criterion of the timed vehicle network. The testbed advances simulation
     * time at 1:1 with host wall-clock time during each judged run and anchors
     * the central computer network node's local node clock to simulation time
     * so wall-clock queuing delays and simulation-time command ages share one
     * epoch and scale. Command-stream replay feeds at least 200 driving
     * commands (at least 20 s of simulation time at 100 ms cadence, up to the
     * full 562-command SHA-256-bound INC-DRIVING-002 recording, exact slice
     * confirmed in Phase 10) from sequence count 1 into the Eclipse S-CORE
     * path; a run where the path misses its 50 ms share to the command boundary
     * interface is reported with what it missed, gets no verdict and is re-run,
     * with both runs reported. The competing background traffic generator
     * offers identical bulk-burst and steady non-actuation Ethernet flows at
     * the competing-load boundary interface across paired shaped (SC-EE-008)
     * and unshaped (SC-EE-010) runs on the same host kernel
     * (asmEETimingControlledLoadComparison), sized with a run-average offered
     * rate within Ethernet backbone link capacity so at least 80% byte
     * carriage stays physically feasible in both runs while transient bulk
     * bursts induce measurable unshaped queuing degradation over the shaped
     * run rather than a vacuous light-load pass, with sustained unshaped
     * congestion bursts timed at least 500 ms before run end when
     * stop-response onset is judged. System 2
     * captures kernel or software packet timestamps (such as SO_TIMESTAMPING)
     * and host scheduling-noise telemetry beside the paired comparison to
     * separate host outliers from queuing-discipline delay
     * (gapEETimingHostJitterAndPreemptRt), and applies bounded node clock drift
     * during the synchronized-clock run of SC-EE-011 without injecting a clock
     * offset. Fault injection (SC-EE-012) and beyond-tolerance clock-offset
     * injection (holding +150 ms or -150 ms for the remainder of the run in
     * SC-EE-011) act after the first valid driving command and at least 500 ms
     * of simulation time before run end, holding delayed commands for 300 ms in
     * order. Open: testbed orchestration choice
     * (gapEETimingTestbedOrchestrationOpen), host readiness probe, and
     * non-PREEMPT_RT kernel separability (gapEETimingHostJitterAndPreemptRt).
     */

  /* ─────────────────────────────── Views ─────────────────────────────── */

  concern eeNetworkTimingNeedsConcern : StakeholderNeedsConcern {
    doc /*
     * Systems engineers and product-line engineers need the stakeholder
     * needs of the timed zonal vehicle network, with their statements,
     * sources and planned stakeholder reviews. They use this information to
     * judge whether the needs cover the concerns of phase 1.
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

  concern eeNetworkTimingRequirementTraceConcern : RequirementTraceConcern {
    doc /*
     * Verification engineers and open-source reviewers need each requirement
     * of the timed zonal vehicle network traced to the need it derives from.
     * Each entry shows source, rationale, verification method and success
     * criteria to judge Phase 4 need coverage and verifiability. No concern of
     * the framing names this table. eeTimingVerdictConcern asks for a measured
     * pass or fail verdict for each requirement on both routes. Those verdicts
     * cover paired competing-load and clock-offset conditions, and this table
     * gives those requirements.
     */
    subject;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view eeNetworkTimingRequirementsView : TVD::TableView {
    viewpoint selectedRequirementDefinitionViewpoint : SystemRequirementDefinitionViewpoint {
      frame eeNetworkTimingRequirementTraceConcern;
    }

    expose reqTimedTopologyExtendsZonalRoutes;
    expose reqTakeCommandsOnlyFromSCOREPath;
    expose reqIsolateActiveRouteAndBackgroundPath;
    expose reqCarryUnaffectedCommandsUnchanged;
    expose reqCarryCompetingBackgroundTrafficAcrossBackbone;
    expose reqCarryCommandWithin20MsUnderShapedLoad;
    expose reqBoundDelaySpreadWithin5Ms;
    expose reqKeepNodeClockOffsetWithin5Ms;
    expose reqApplyValidCommandsUnderClockOffsetAndLoad;
    expose reqPassDetectionPartsUnchangedUnderLoad;
    expose reqGiveOnlyLastValidCommandUnderLoad;
    expose reqStartStopResponseAfter200MsUnderLoad;
    expose reqRecordTimedNetworkIdentity;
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

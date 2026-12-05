/*
 * DE4SDV E/E vehicle-network timing capability classification model slice.
 *
 * INC-EE-002, phase 3, adds no characteristic that distinguishes member
 * products, so it records no feature candidate and no deferred scope.
 * Core elements are common by default and get no record. The reused
 * four-node zonal vehicle-network topology gets none: the increment judges
 * one topology for one configuration, its framing puts multiple E/E
 * topologies and governed product-line variability admission out of scope
 * (eeTimingVariabilityOutOfScope), and no member, configuration or product
 * model of the product line holds a vehicle network. The two routes of the
 * driving command (the zone-controller route and the direct CAN FD link) get
 * none: they are a design alternative inside that one topology reused from
 * INC-EE-001, and no member differs by its route. Ethernet traffic shaping
 * and priority separation on the backbone get none: they are design behavior
 * of that one timed vehicle-network candidate (mechanism open for phases 6
 * to 8, gapEETimingShapingMechanismOpen), not a feature distinguishing
 * member products. Competing non-safety background traffic
 * (CompetingBackgroundTraffic), VehicleDomainBackgroundTrafficSource and
 * NonActuationTrafficDestination get none: they are operational context
 * roles and boundary traffic flows around the one timed vehicle network, not
 * selectable member features. Node clock synchronization and clock-offset
 * handling across the four compute nodes get none: they are internal timing
 * behavior of that one candidate network (mechanism open for phases 6 to 8,
 * gapEETimingClockSyncModelOpen), not a feature distinguishing member
 * products. The driving command (DrivingCommand) and DrivingCommandSource
 * get none: the driving command comes from the driver-assistance increment
 * (INC-DRIVING-002), whose driving stack is classified there, and this
 * increment changes no feature. The Eclipse S-CORE path
 * (SCORECommandAndWarningPath) gets none: Eclipse S-CORE is a feature of the
 * feature model (eclipseSCORE), and this increment changes no feature. The
 * subject vehicle (SubjectVehicle) gets none: this increment varies nothing
 * of it. End-to-end timing and clock-offset budgets (gapEETimingBudgetsNotSet)
 * and command faults, untimely commands, link loss and the stop response
 * (SC-EE-012) get none: phase 5 states them as requirements and constraints
 * and phase 10 judges them. Measured pass or fail verdicts and the software
 * testbed (eeNetworkTimingVerificationEnvironment) get none: they are phase 10
 * evidence and System 2 enablers, which the governed scope keeps out of
 * System 1 product variability. The vehicle-target compute family gets none:
 * this increment selects no concrete OS, RTOS, NIC, PHY or MCU compute
 * target, and that family is deferred vehicle runtime variability of the
 * governed scope. Vehicle-Target AEBS, the independence of the protected
 * emergency command path and the HMI display get none: they stay common to
 * the three governed planned reference members under ADR 0014, ADR 0023 and
 * ADR 0026, and this increment carries neither the AEBS emergency command
 * nor HMI content. The items that phase 0 puts out of scope get none: they
 * are out-of-scope items of the framing.
 */

package DE4SDV_EENetworkTimingCapabilityClassification {
  comment eeTimingNetworkScopeDecisions about DE4SDV_EENetworkTimingFraming::gapEETimingReferenceAdmissionOpen
  /*
   * Phase 3 classifies the timed zonal vehicle network against the governed
   * product-line scope as it stands (ADR 0014, ADR 0023 and ADR 0026) and
   * names the scope decisions that stay open beyond this increment. This
   * increment admits nothing; any scope change follows the change control of
   * ADR 0014.
   * - Reference vehicle-network admission: no member differs by Ethernet
   *   traffic shaping or node clock synchronization in this increment, so
   *   neither is a feature candidate. Whether a future scope decision takes
   *   the timed zonal vehicle network as common content of every member
   *   after INC-EE-002 and the remaining closed-loop, sensor feedback,
   *   hardware calibration and safety-path increments is open.
   * - Governed common content: Vehicle-Target AEBS, the independence of the
   *   protected emergency command path and the HMI display stay common to
   *   the three governed planned reference members (ADR 0014, ADR 0023 and
   *   ADR 0026). What a common timed vehicle network means for the protected
   *   emergency path (gapEESafetyPathArchitecture) and the brake ECU
   *   hand-off (gapEEBrakeHandoff) stays open for later increments.
   * - Later E/E and timing variability: multiple E/E topologies, optional
   *   traffic-shaping profiles or per-member timing tiers would be product
   *   variability that the governed scope does not hold; Vehicle Platform
   *   Integration Mode is the only product variability that the governed
   *   scope admits (standalone, aaosIntegrated, scoreIntegrated). Whether
   *   E/E topology or timing variability enters the scope as deferred
   *   variability is open.
   * - Feature-model configuration: no feature of the feature model expresses
   *   the vehicle network, Ethernet traffic shaping or node clock
   *   synchronization, so a phase 9 configuration selects none for them and
   *   leaves the feature model unchanged.
   */
}

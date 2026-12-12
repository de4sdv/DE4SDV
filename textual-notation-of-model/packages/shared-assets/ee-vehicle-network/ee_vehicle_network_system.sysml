/*
 * E/E vehicle-network system root, assumptions, open gaps, and shared
 * stakeholder concerns (ADR 0029, ADR 0030).
 *
 * Refactor-equivalence provenance (ADR 0029): consolidated by inspection from
 * INC-EE-001 (BL-EE-001-P11, commit 95d63671) and INC-EE-002 (BL-EE-002-P11,
 * commit eb23f669) anchored at tag baseline/pre-mbple-consolidation-2026-12
 * (commit 1ff71fdc) and configuration-management/baselines/bl-ee-001-p11.md
 * and bl-ee-002-p11.md. Retained verdicts stay bound to their executed
 * pre-refactor commits; no fresh runtime execution is claimed here.
 *
 * System 2 verification environments, testbed assumptions, and bench gaps stay
 * isolated in textual-notation-of-model/packages/shared-assets/verification/.
 */

package DE4SDV_VehicleNetworkSystem {
  private import DE4SDV_IncrementGovernance::IncrementAssumption;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;
  private import DE4SDV_Stakeholders::ProductLineEngineer;
  private import DE4SDV_Stakeholders::RoadUser;
  private import DE4SDV_Stakeholders::SafetyExpert;
  private import DE4SDV_Stakeholders::SystemArchitect;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::VehicleOccupant;
  private import SAF_Viewpoints::OperationalCapabilityConcern;
  private import SAF_Viewpoints::PhysicalInternalExchangeConcern;
  private import SAF_Viewpoints::PhysicalLogicalMappingConcern;
  private import SAF_Viewpoints::PhysicalStructureConcern;
  private import SAF_Viewpoints::SystemContextExchangeConcern;
  private import SAF_Viewpoints::SystemProcessConcern;

  part def VehicleNetworkSystem {
    doc /*
     * System 1 four-node zonal vehicle network with Ethernet traffic shaping
     * and node clock synchronization. Carries driving commands across both the
     * zone-controller route and the direct CAN FD link while isolating
     * competing background traffic.
     */
  }

  part vehicleNetworkSystem : VehicleNetworkSystem {
    doc /*
     * Concrete System 1 vehicle-network root usage for operational context and
     * structural traceability.
     */
  }

  /* ─── Living System 1 assumptions ─── */

  item asmEECommandFromDrivingBaseline : IncrementAssumption {
    doc /*
     * Driving commands follow the five-part layout established by the
     * driver-assistance baseline (BL-DRIVING-002-P11). That baseline fixes the
     * command payload layout rather than a production vehicle cadence.
     */
  }

  item asmEEScoreCommandSource : IncrementAssumption {
    doc /*
     * In this candidate, driving commands enter from the Eclipse S-CORE path
     * on the central computer. Upstream middleware transport stays outside the
     * vehicle-network boundary.
     */
  }

  /* ─── Living System 1 open gaps (accepted known limits and deferred scope) ─── */

  item gapEEZoneRouteInVehicles : IncrementGap {
    doc /*
     * Public automotive sources describe zone controllers as I/O gateways and
     * do not confirm brake-command routing through a zone controller. Both the
     * zone-controller route and the direct CAN FD link stay modeled, with no
     * production-vehicle routing claim.
     */
    attribute :>> disposition = LifecycleDisposition::accepted;
  }

  item gapEESafetyPathArchitecture : IncrementGap {
    doc /*
     * The safety-path architecture choice and freedom-from-interference
     * containment criteria of GAP-MW-029 stay open. The routes modeled here
     * follow the Eclipse S-CORE path and make no freedom-from-interference or
     * safety-certification claim.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item gapEEBrakeHandoff : IncrementGap {
    doc /*
     * The AEBS realization keeps the brake ECU and actuator hand-off open.
     * This vehicle network carries driver-assistance motion commands rather
     * than AEBS emergency-intervention commands, so AEBS brake hand-off stays
     * deferred.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item gapEECommandSourceApplicability : IncrementGap {
    doc /*
     * The product-line engineer must bind REQ-EE-012 and the S-CORE ingress
     * to platformStack.eclipseSCORE in the feature model at consolidation.
     * For an included network, show that the receipt and generated product
     * select the ingress, obligation and VC-EE-012 together for S-CORE and
     * omit them for AAOS. Keep REQ-EE-013 in both. Omit the network checks
     * when the network is outside the product scope. No alternative ingress
     * or product evidence is established by the current candidate.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item gapEEReferenceAdmissionOpen : IncrementGap {
    doc /*
     * Admitting this four-node zonal topology as a governed reference vehicle
     * network under ADR 0014 stays deferred. Closed-loop driving, CAN sensor
     * feedback, hardware-in-the-loop calibration, and safety-path containment
     * remain open before product-line admission.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  /* ─── Shared ISO/IEC/IEEE 42010 System 1 stakeholder concerns ─── */

  concern eeVehicleCommandConcern : OperationalCapabilityConcern {
    doc /*
     * Vehicle occupants and road users need timely actuation on central-computer
     * driving commands across every route under competing background traffic.
     * Untimely or invalid commands must not be applied. Answered by the
     * operational story view.
     */
    subject;
    stakeholder occupant : VehicleOccupant;
    stakeholder roadUser : RoadUser;
  }

  concern eeCompetingLoadExchangeConcern : SystemContextExchangeConcern {
    doc /*
     * Systems engineers and safety experts need visibility of external
     * vehicle-domain background traffic entering alongside the driving command.
     * Competing flows leave separately toward a non-actuation destination with
     * no freedom-from-interference claim. Answered by the system process view.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern eeClockBehaviorConcern : SystemProcessConcern {
    doc /*
     * Safety experts and systems engineers need the temporal sequence from
     * command issue through loaded transit, arrival checks, and actuation
     * response. It covers clock offset, delay bounds, detection preservation,
     * and stop behavior without claiming hardware timing. Answered by the
     * system process view.
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern eeTopologyStructureConcern : PhysicalStructureConcern {
    doc /*
     * System architects and product-line engineers need the four-node zonal
     * vehicle-network topology, its links, and each node's shaping and
     * clock-synchronization role. Product-line reference admission stays open
     * in gapEEReferenceAdmissionOpen. Answered by the physical structure view.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern eeTrafficShapingPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * System architects and systems engineers need to inspect internal physical
     * exchanges for commands, competing background flows, clock sync, and
     * startup identity. IEEE 802.1Q strict-priority queuing isolates commands
     * from background flows without claiming hardware NIC or MCU timing.
     * Answered by the traffic-shaping exchange view.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern eeClockSyncAllocationConcern : PhysicalLogicalMappingConcern {
    doc /*
     * System architects and systems engineers need to inspect how logical
     * clock-synchronization and transport roles allocate across the four
     * physical compute nodes. System 1 synchronization roles stay distinct from
     * System 2 testbed controls. Answered by the physical-logical mapping view.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
  }
}

/*
 * Level 1 black-box vehicle system-of-interest root (ADR 0029, ADR 0030).
 *
 * Declares the whole-vehicle black-box system boundary (VehicleSystem) plus
 * whole-vehicle assumptions and open gaps. White-box Level 1 logical and
 * physical decompositions specialize VehicleSystem in separate files
 * (vehicle_logical_architecture.sysml and vehicle_physical_architecture.sysml).
 */

package DE4SDV_VehicleSystem {
  private import DE4SDV_IncrementGovernance::IncrementAssumption;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;

  part def VehicleSystem {
    doc /*
     * Level 1 black-box vehicle system-of-interest root (ADR 0030).
     * Whole-vehicle requirements target this boundary while white-box Level 1
     * logical and physical vehicle architectures specialize it in their
     * separate packages.
     */
     }

  part vehicleSystem : VehicleSystem {
    doc /*
     * Reference usage of VehicleSystem for whole-vehicle traceability.
     */
  }

  item vehicleLogicalPhysicalSeparationAssumption : IncrementAssumption {
    doc /*
     * VehicleLogicalSystem owns hardware-agnostic System 1 domains only.
     * VehiclePhysicalSystem owns physical E/E and software-platform
     * realizations, linked via explicit allocation rather than mixed
     * composition.
     */
  }

  item vehicleLogicalDomainsConsolidationGap : IncrementGap {
    doc /*
     * The product-line team must bind the optional ADAS/AD parts and
     * check their presence and absence in the generated products.
     * The vehicle team must still define the logical sensing interfaces
     * and integrate HMI/Cockpit. The candidate display depends on both
     * VisionPilot and the Android SDV guest. It cannot represent every
     * member's display.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-VEHICLE-001'> vehicleCommandCoordinationGap : IncrementGap {
    doc /*
     * Before admitting either driving candidate, the vehicle team must
     * decide who resolves competing requests and how that authority works.
     * Compare the common AEBS request with the closed-loop motion command,
     * including its stop response. For driver assistance, compare it with
     * the single driving command, including emergency braking. Resolve
     * priority, release and driver override for each case. Check that loss
     * of assistance or its ODD gate cannot block the independent request.
     * ADAS/AD groups the parts. That does not give it command authority.
     *
     * For closed-loop driving, distinguish a lost command after production
     * from a producer that never finishes. The ordered flow waits for the
     * producer. Before admission, the vehicle team must establish how the
     * gateway detects silence and starts the stop independently in both cases.
     * Check timing against REQ-DRIVING-028, including startup without a first
     * command. Separate logical owners alone do not establish this behavior.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item <'GAP-VEHICLE-002'> vehicleWarningPresentationGap : IncrementGap {
    doc /*
     * Retain the separate AEBS and driver-assistance warning requests.
     * AEBS owes the driver a warning under REQ-AEBS-002. REQ-DRIVING-042
     * orders the assistance request before its own emergency braking.
     * Neither request proves delivery or discharges the other obligation.
     * Before admitting VisionPilot, the vehicle team must decide how to
     * present coincident requests without hiding a warning or confusing
     * the driver with duplicates. Keep ODD status distinct. Check both
     * timing obligations before considering any shared presentation.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item vehiclePlatformStackConsolidationGap : IncrementGap {
    doc /*
     * The vehicle assigns the central OS and middleware, three embedded
     * runtimes and ten platform services to compute nodes. S-CORE binds
     * the ingress of the reference network only. MW-CONFIG-002 binds its
     * stack to the central computer and maps its main OS and middleware
     * to the corresponding roles. The platform team must still map the
     * other products and resolve the board, driver and zonal runtime choices.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item vehicleSensingIntegrationGap : IncrementGap {
    doc /*
     * The product-line team must bind the optional hardware to sensing
     * selections and check the resulting parts for each configuration.
     * The ADAS team must resolve image versus detection interfaces,
     * sensor drivers, signal mappings and pipeline placement before deployment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
}

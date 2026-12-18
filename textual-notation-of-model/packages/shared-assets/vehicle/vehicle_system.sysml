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
     * ADAS/AD and HMI/Cockpit logical subsystems are still migrating from
     * legacy feature slices into VehicleLogicalSystem alongside the vehicle
     * network.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item vehiclePlatformStackConsolidationGap : IncrementGap {
    doc /*
     * The vehicle assigns the central OS and middleware, three embedded
     * runtimes and ten platform services to compute nodes. S-CORE binds
     * the ingress of the reference network only. MW-CONFIG-002 binds its
     * stack to the central computer and maps its main OS and middleware
     * to the corresponding platform roles. The platform team must still
     * map the remaining software for each product and resolve the board,
     * driver and zonal runtime choices.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item vehicleTransitionalMixedAssetsSplitGap : IncrementGap {
    doc /*
     * VehicleSensingAssembly still combines sensors and perception software.
     * Separate these in the ADAS/AD decomposition. The vehicle no longer
     * composes SDVPlatformStack or VehicleTargetExecutionEnvironment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
}

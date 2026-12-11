/*
 * Living 150% Level 1 black-box vehicle system-of-interest root (ADR 0029, ADR 0030).
 *
 * Declares the whole-vehicle black-box system boundary (VehicleSystem) plus
 * living whole-vehicle assumptions and open gaps. White-box Level 1 logical
 * and physical decompositions specialize VehicleSystem in their own layer
 * files (vehicle_logical_architecture.sysml and vehicle_physical_architecture.sysml).
 */

package DE4SDV_VehicleSystem {
  private import DE4SDV_IncrementGovernance::IncrementAssumption;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;

  part def VehicleSystem {
    doc /*
     * Living 150% Level 1 black-box vehicle system-of-interest root (ADR 0030).
     * Whole-vehicle requirements target this boundary while white-box Level 1
     * logical and physical vehicle architectures specialize it in their
     * dedicated layer packages.
     */
  }

  part vehicleSystem : VehicleSystem {
    doc /*
     * Canonical living 150% black-box vehicle instance.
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
     * ADAS/AD and HMI/Cockpit logical domain subsystems are still migrating
     * from legacy feature slices into VehicleLogicalSystem alongside the
     * vehicle network.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item vehiclePlatformStackConsolidationGap : IncrementGap {
    doc /*
     * Software-platform middleware, OS, hypervisor, and adapter stacks are
     * still migrating into shared-assets/platform-software/ and will link to
     * vehicle compute nodes through explicit SoftwareToNodeAssignment.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item vehicleTransitionalMixedAssetsSplitGap : IncrementGap {
    doc /*
     * SDVPlatformStack, VehicleSensingAssembly, and
     * VehicleTargetExecutionEnvironment still combine hardware and software
     * concerns. They remain transitional mixed-layer assets composed directly
     * inside VehiclePhysicalSystem until split into pure
     * #PhysicalEERealization and #PhysicalSoftwareRealization assets.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
}

/*
 * Level 1 vehicle requirements root (ADR 0029, ADR 0030).
 *
 * Holds whole-vehicle cross-domain requirements targeting black-box
 * VehicleSystem. The integration specialization composes subsystem groups
 * where it can identify the corresponding parts of that same vehicle.
 */

package DE4SDV_VehicleRequirements {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_VehicleLogicalArchitecture::VehicleLogicalSystem;
  private import DE4SDV_VehicleNetworkNeedsRequirements::VehicleNetworkRequirements;
  private import DE4SDV_PlatformSoftwareNeedsRequirements::PlatformSoftwareRequirements;

  requirement def VehicleRequirements {
    doc /* Whole-vehicle obligations do not prescribe a decomposition. */
    subject vehicle : VehicleSystem;
  }

  requirement def VehicleIntegrationRequirements :> VehicleRequirements {
    doc /* Apply the inherited obligations and each subsystem group to one
         * logical vehicle. The network is a part of that vehicle. */
    subject vehicle : VehicleLogicalSystem;
    requirement vehicleNetworkRequirements : VehicleNetworkRequirements {
      subject vehicleNetwork = vehicle.vehicleNetwork;
    }
    requirement platformSoftwareRequirements : PlatformSoftwareRequirements {
      subject platformSoftware = vehicle.vehicleBaseServices;
    }
  }
}

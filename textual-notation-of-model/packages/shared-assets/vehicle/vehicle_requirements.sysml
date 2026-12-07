/*
 * Living 150% top-level vehicle requirements root (ADR 0029, ADR 0030).
 *
 * Holds whole-vehicle cross-domain requirements typed to
 * VehicleLogicalSystem and composes Level 2 subsystem requirement
 * specifications as domains consolidate. Each domain keeps owning its own
 * needs and requirements in its own shared-assets folder.
 */

package DE4SDV_VehicleRequirements {
  private import DE4SDV_VehicleSystem::VehicleLogicalSystem;
  private import DE4SDV_EEVehicleNetworkNeedsRequirements::EEVehicleNetworkRequirements;

  requirement def VehicleRequirements {
    doc /*
     * Living 150% Level 1 requirement root for the SDV product line.
     * Holds whole-vehicle requirements and composes Level 2 subsystem
     * requirement specifications as domains consolidate.
     */
    subject vehicle : VehicleLogicalSystem;
    requirement eeVehicleNetworkRequirements : EEVehicleNetworkRequirements;
  }
}

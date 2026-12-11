/*
 * Living 150% Level 1 vehicle requirements root (ADR 0029, ADR 0030).
 *
 * Holds whole-vehicle cross-domain requirements targeting black-box
 * VehicleSystem and composes Level 2 subsystem requirement specifications
 * while each domain owns its needs and requirements in its own folder.
 */

package DE4SDV_VehicleRequirements {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_VehicleNetworkNeedsRequirements::VehicleNetworkRequirements;

  requirement def VehicleRequirements {
    doc /*
     * Living 150% Level 1 whole-vehicle requirement specification root.
     * Composes Level 2 subsystem requirement specifications as domains
     * consolidate into shared-assets/.
     */
    subject vehicle : VehicleSystem;
    requirement vehicleNetworkRequirements : VehicleNetworkRequirements;
  }
}

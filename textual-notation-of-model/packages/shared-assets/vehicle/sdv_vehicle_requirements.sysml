/*
 * Living 150% top-level SDV vehicle requirements root (ADR 0029, ADR 0030).
 *
 * Holds whole-vehicle cross-domain requirements typed to
 * SDVVehicleLogicalSystem and composes Level 2 subsystem requirement
 * specifications as domains consolidate. Each domain keeps owning its own
 * needs and requirements in its own shared-assets folder.
 */

package DE4SDV_SDVVehicleRequirements {
  private import DE4SDV_SDVVehicleSystem::SDVVehicleLogicalSystem;

  requirement def SDVVehicleRequirements {
    doc /*
     * Living 150% Level 1 requirement root for the SDV vehicle product line.
     * Holds whole-vehicle requirements and composes Level 2 subsystem
     * requirement specifications as domains consolidate.
     */
    subject vehicle : SDVVehicleLogicalSystem;
  }
}

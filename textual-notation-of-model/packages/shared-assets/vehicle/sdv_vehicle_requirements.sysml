/*
 * Living 150% top-level SDV vehicle requirements root (ADR 0029).
 *
 * Provides the shared vehicle-level requirement specification root typed to
 * SDVVehicleSystem. Domain requirement sets connect to this root as living
 * shared-asset domains consolidate.
 */

package DE4SDV_SDVVehicleRequirements {
  private import DE4SDV_SDVVehicleSystem::SDVVehicleSystem;

  requirement def SDVVehicleRequirements {
    doc /*
     * Living 150% top-level requirement specification root for the SDV
     * vehicle product line. Domain requirement packages trace to this root
     * as shared assets consolidate.
     */
    subject vehicle : SDVVehicleSystem;
  }
}

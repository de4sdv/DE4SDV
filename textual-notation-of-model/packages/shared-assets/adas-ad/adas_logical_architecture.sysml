/*
 * Logical composition for the vehicle reference architecture (ADR 0030).
 * The four component packages retain their allocations and baseline records.
 * This composition adds no evidence about a configured vehicle.
 */
package DE4SDV_ADASLogicalArchitecture {
  private import DE4SDV_AEBSLogicalArchitecture::VehicleTargetAEBSLogicalSystem;
  private import DE4SDV_ClosedLoopDrivingLogicalArchitecture::ClosedLoopDrivingLogicalSystem;
  private import DE4SDV_DriverAssistanceLogicalArchitecture::DriverAssistanceLogicalSystem;
  private import DE4SDV_ODDMonitoringLogicalArchitecture::ODDComplianceMonitorLogicalSystem;

  part def ADASLogicalSystem {
    doc /*
     * Vehicle-target AEBS is common regardless of the application selection.
     * The ODD monitor must not gate the independent emergency braking path.
     * The optional parts show candidate responsibilities, not a selection.
     * The feature model governs application choices. This structure alone
     * cannot determine which parts a configured vehicle contains.
     */
    part vehicleTargetAEBS : VehicleTargetAEBSLogicalSystem;
    part closedLoopDriving : ClosedLoopDrivingLogicalSystem[0..1];
    part driverAssistance : DriverAssistanceLogicalSystem[0..1];
    part oddMonitoring : ODDComplianceMonitorLogicalSystem[0..1];
  }
}

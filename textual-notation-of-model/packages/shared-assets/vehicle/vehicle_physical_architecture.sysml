/*
 * Level 1 SAF Physical Domain vehicle root (ADR 0029, ADR 0030).
 *
 * Integrates E/E hardware with platform, perception, network and actuation software.
 */

package DE4SDV_VehiclePhysicalArchitecture {
  private import DE4SDV_VehicleSystem::VehicleSystem;
  private import DE4SDV_PlatformPhysicalSoftwareRealization::PlatformSoftwareRealization;
  private import DE4SDV_PlatformPhysicalSoftwareRealization::NodeClock;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;
  private import DE4SDV_VehicleSensingBoundary::MotionSensorsEERealization;
  private import DE4SDV_VehicleSensingBoundary::PerceptionSensorsEERealization;
  private import DE4SDV_VehicleSensingBoundary::PerceptionSoftwareRealization;
  private import DE4SDV_VehicleSensingBoundary::MotionObservationAccess;
  private import DE4SDV_VehicleSensingBoundary::PerceptionObservationAccess;
  private import DE4SDV_ExecutionEnvironments::ComputeNode;
  private import DE4SDV_SDVPlatformStack::CentralComputeHardware;
  private import DE4SDV_TraceVocabulary::PhysicalEERealization;
  private import DE4SDV_TraceVocabulary::SoftwareToNodeAssignment;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::CentralComputerNetworkEERealization;
  private import DE4SDV_VehicleNetworkPhysicalEERealization::VehicleNetworkEERealization;
  private import DE4SDV_VehicleNetworkPhysicalSoftwareRealization::ActuationECUSoftwareRealization;
  private import DE4SDV_VehicleNetworkPhysicalSoftwareRealization::VehicleNetworkSoftwareRealization;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import SAF_Viewpoints::PhysicalStructureConcern;
  private import SAF_Viewpoints::PhysicalStructureDefinitionViewpoint;
  private import Views::asTreeDiagram;

  // One computer supplies both the network ports and the stack's hardware boundary.
  part def VehicleCentralComputer :> ComputeNode, CentralComputerNetworkEERealization, CentralComputeHardware;

  #PhysicalEERealization part def VehicleEERealization {
    part centralComputer : VehicleCentralComputer;
    part motionSensors : MotionSensorsEERealization;
    part perceptionSensors : PerceptionSensorsEERealization[0..1];
    part vehicleNetworkEERealization : VehicleNetworkEERealization;
    bind vehicleNetworkEERealization.eeCentralComputer = centralComputer;
  }

  part def VehiclePhysicalSystem :> VehicleSystem {
    doc /*
     * The vehicle owns the actuation application separately from network
     * transport. Both use the same runtime on the actuation ECU. The zone
     * gateway runs on a different controller. This network candidate uses
     * the central middleware as its S-CORE ingress. The platform owns it.
     */
    part platformSoftware : PlatformSoftwareRealization;
    part perceptionSoftware : PerceptionSoftwareRealization;
    part vehicleEERealization : VehicleEERealization;
    part vehicleNetworkSoftwareRealization : VehicleNetworkSoftwareRealization;
    part actuationSoftware : ActuationECUSoftwareRealization;

    // Access to observations at the boundary, not a driver binding or node assignment.
    connection motionAccess : MotionObservationAccess
      connect vehicleEERealization.motionSensors to perceptionSoftware.perceptionPipeline;
    connection perceptionAccess : PerceptionObservationAccess[0..1]
      connect vehicleEERealization.perceptionSensors to perceptionSoftware.perceptionPipeline;

    bind vehicleNetworkSoftwareRealization.eeActuationSoftware = actuationSoftware;
    bind actuationSoftware.applicationRuntime = platformSoftware.actuationRuntime;

    bind vehicleNetworkSoftwareRealization.eeCentralSoftware.eeSwCentralOS
      = platformSoftware.centralOS;
    bind vehicleNetworkSoftwareRealization.eeCentralSoftware.eeSwCentralSCORE
      = platformSoftware.centralMiddleware;
    bind vehicleNetworkSoftwareRealization.eeActuationZoneSoftware.eeSwActZoneRuntime
      = platformSoftware.actuationZoneRuntime;
    bind vehicleNetworkSoftwareRealization.eeNonActuationZoneSoftware.eeSwNonActuationZoneRuntime
      = platformSoftware.nonActuationZoneRuntime;
    bind vehicleNetworkSoftwareRealization.eeActuationNetworkSoftware.eeSwActRuntime
      = platformSoftware.actuationRuntime;

    // The local service ports expose the platform snapshots, not a second clock.
    bind vehicleNetworkSoftwareRealization.eeCentralSoftware.eeCentralClockSyncService.eeSwCentralClkLocalOut.eeSwLocalClockReading
      = platformSoftware.centralClock.reading;
    bind vehicleNetworkSoftwareRealization.eeActuationNetworkSoftware.canTimeClient.eeSwActClockReadingOut.eeSwLocalClockReading
      = platformSoftware.actuationClock.reading;
  }

  part vehiclePhysicalSystem : VehiclePhysicalSystem {
    doc /*
     * Reference usage of VehiclePhysicalSystem for structural view exposure.
     */
  }

  connection def EthernetTimeDistribution {
    end grandmaster : NodeClock;
    end follower : NodeClock;
  }

  connection def CanTimeDistribution {
    end timeMaster : NodeClock;
    end follower : NodeClock;
  }

  part zonalTimeCandidate {
    doc /*
     * The actuation zone starts before the central computer. It supplies
     * gPTP to the Ethernet followers and CanTSyn to the actuation ECU.
     * This alternative uses the standalone platform roles. It does not
     * add a second master to the central-led timing experiment.
     */
    ref part clocks references DE4SDV_PlatformPhysicalSoftwareRealization::platformSoftware;
    connection centralTimeFeed : EthernetTimeDistribution
      connect clocks.actuationZoneClock to clocks.centralClock;
    connection peerTimeFeed : EthernetTimeDistribution
      connect clocks.actuationZoneClock to clocks.nonActuationZoneClock;
    connection actuationTimeFeed : CanTimeDistribution
      connect clocks.actuationZoneClock to clocks.actuationClock;
  }

  item vehicleTimeDeploymentGap : IncrementGap {
    doc /*
     * Before deployment, replace the central master ports and services
     * with the zonal source and central follower. Verify startup order,
     * loss and recovery, domain identity and the end-to-end error bound
     * on target clocks. The direct link is a bench comparison only.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  dependency vehicleTimeDeploymentNeedsZonalSource
    from vehicleTimeDeploymentGap to zonalTimeCandidate;

  // Cross-domain placement belongs to the vehicle, not to the network or the bench.
  allocation assignCentralOSToCentralComputer : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.centralOS
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation assignCentralMiddlewareToCentralComputer : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.centralMiddleware
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation assignActuationZoneRuntimeToController : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationZoneRuntime
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationZoneController;
  allocation assignNonActuationZoneRuntimeToController : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.nonActuationZoneRuntime
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeNonActuationZoneController;
  allocation assignActuationRuntimeToECU : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationRuntime
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;

  allocation assignCentralNetworkAccess : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.centralNetworkAccess
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation assignActuationZoneNetworkAccess : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationZoneNetworkAccess
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationZoneController;
  allocation assignNonActuationZoneNetworkAccess : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.nonActuationZoneNetworkAccess
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeNonActuationZoneController;
  allocation assignActuationNetworkAccess : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationNetworkAccess
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;
  allocation assignCentralClock : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.centralClock
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation assignActuationZoneClock : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationZoneClock
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationZoneController;
  allocation assignNonActuationZoneClock : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.nonActuationZoneClock
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeNonActuationZoneController;
  allocation assignActuationClock : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationClock
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;
  allocation assignActuationAbsenceTimer : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuationAbsenceTimer
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;
  allocation assignActuatorOutputAccess : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.platformSoftware.actuatorOutputAccess
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;

  // Clients depend on platform capabilities, not on a specific OS API.
  dependency gatewayUsesCentralMiddleware
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeCentralSoftware::eeNetworkGatewayService
    to vehiclePhysicalSystem::platformSoftware::centralMiddleware;
  dependency centralNetworkAdapterUsesCentralNetworkAccess
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeCentralSoftware::centralNetworkAdapter
    to vehiclePhysicalSystem::platformSoftware::centralNetworkAccess;
  dependency actuationZoneNetworkAdapterUsesActuationZoneNetworkAccess
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::actuationZoneNetworkAdapter
    to vehiclePhysicalSystem::platformSoftware::actuationZoneNetworkAccess;
  dependency nonActuationZoneNetworkAdapterUsesNonActuationZoneNetworkAccess
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::nonActuationZoneNetworkAdapter
    to vehiclePhysicalSystem::platformSoftware::nonActuationZoneNetworkAccess;
  dependency actuationNetworkAdapterUsesActuationNetworkAccess
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::actuationNetworkAdapter
    to vehiclePhysicalSystem::platformSoftware::actuationNetworkAccess;
  dependency eeCentralClockSyncServiceUsesCentralClock
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeCentralSoftware::eeCentralClockSyncService
    to vehiclePhysicalSystem::platformSoftware::centralClock;
  dependency ethernetToCanTimeGatewayUsesActuationZoneClock
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeActuationZoneSoftware::ethernetToCanTimeGateway
    to vehiclePhysicalSystem::platformSoftware::actuationZoneClock;
  dependency ethernetTimeClientUsesNonActuationZoneClock
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeNonActuationZoneSoftware::ethernetTimeClient
    to vehiclePhysicalSystem::platformSoftware::nonActuationZoneClock;
  dependency canTimeClientUsesActuationClock
    from vehiclePhysicalSystem::vehicleNetworkSoftwareRealization::eeActuationNetworkSoftware::canTimeClient
    to vehiclePhysicalSystem::platformSoftware::actuationClock;
  dependency actuationCommandSupervisorUsesActuationAbsenceTimer
    from vehiclePhysicalSystem::actuationSoftware::actuationCommandSupervisor
    to vehiclePhysicalSystem::platformSoftware::actuationAbsenceTimer;
  dependency actuatorOutputAdapterUsesActuatorOutputAccess
    from vehiclePhysicalSystem::actuationSoftware::actuatorOutputAdapter
    to vehiclePhysicalSystem::platformSoftware::actuatorOutputAccess;

  allocation eeAssignActControlToActECU : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.actuationSoftware.actuationCommandSupervisor
    to vehiclePhysicalSystem.vehicleEERealization.vehicleNetworkEERealization.eeActuationECU;

  allocation eeAssignIdentityServiceToCentral : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.eeNetworkIdentityRecorderService
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation eeAssignGatewayServiceToCentral : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.eeNetworkGatewayService
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation eeAssignBackgroundServiceToCentral : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.eeBackgroundTrafficService
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;
  allocation eeAssignClockSyncServiceToCentral : SoftwareToNodeAssignment
    allocate vehiclePhysicalSystem.vehicleNetworkSoftwareRealization.eeCentralSoftware.eeCentralClockSyncService
    to vehiclePhysicalSystem.vehicleEERealization.centralComputer;

  concern vehiclePhysicalStructureConcern : PhysicalStructureConcern {
    doc /*
     * Which assembly owns the central computer, sensors and network?
     * Where do platform, perception, network and actuation software sit relative to it?
     */
    subject vehicle : VehiclePhysicalSystem;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view vehiclePhysicalStructureView {
    viewpoint selectedPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame vehiclePhysicalStructureConcern;
    }

    expose vehiclePhysicalSystem;
    expose vehiclePhysicalSystem::platformSoftware;
    expose vehiclePhysicalSystem::actuationSoftware;
    expose vehiclePhysicalSystem::perceptionSoftware;
    expose vehiclePhysicalSystem::vehicleEERealization;
    expose vehiclePhysicalSystem::vehicleEERealization::centralComputer;
    expose vehiclePhysicalSystem::vehicleEERealization::motionSensors;
    expose vehiclePhysicalSystem::vehicleEERealization::perceptionSensors;
    expose vehiclePhysicalSystem::vehicleEERealization::vehicleNetworkEERealization;
    expose vehiclePhysicalSystem::vehicleNetworkSoftwareRealization;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::ConnectionUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }
}

// Platform software for the reference vehicle network (ADR 0030).
// Refactor-equivalence provenance: baseline/pre-mbple-consolidation-2026-12,
// configuration-management/baselines/bl-ee-001-p11.md and
// configuration-management/baselines/bl-ee-002-p11.md. The roles retain the
// node boundaries. The ownership and placements below are model changes,
// not new execution evidence.

package DE4SDV_PlatformPhysicalSoftwareRealization {
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_SDVPlatformStack::OSPlatformLayer;
  private import DE4SDV_SDVPlatformStack::MiddlewareLayer;
  private import DE4SDV_SDVPlatformStack::MiddlewareOSInterface;
  private import DE4SDV_ExecutionEnvironments::ExecutionRuntime;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_IncrementGovernance::LifecycleDisposition;
  private import DE4SDV_Stakeholders::SystemArchitect;
  private import DE4SDV_Stakeholders::SoftwareDeveloper;
  private import SAF_Viewpoints::PhysicalStructureConcern;
  private import SAF_Viewpoints::PhysicalStructureDefinitionViewpoint;
  private import Views::asTreeDiagram;

  part def EmbeddedExecutionRuntime :> ExecutionRuntime {
    doc /*
     * Abstract microcontroller embedded runtime role owned by the platform
     * for a zone controller or actuation ECU. It is distinct from host or
     * virtualized runtimes and selects no RTOS or hardware board.
     */
  }

  part def EthernetAccess {
    doc /*
     * Provides frame I/O and Ethernet timestamps through the node platform.
     * No particular driver, API or custom hardware layer is required.
     */
  }

  part def CanAccess {
    doc /*
     * Provides CAN FD frame I/O on the links attached to this node.
     */
  }

  part def EthernetAndCanAccess :> EthernetAccess, CanAccess {
    doc /*
     * Provides both network interfaces on the same node.
     */
  }

  item def EESwLocalClockReading {
    doc /*
     * The platform samples both clocks at the same event. The source and
     * domain checks refer to the configured vehicle time base. The error
     * bound includes the path to the command issuer, not just one link.
     * The provider sets a finite expiry on the local monotonic clock.
     * Unknown quality means invalid. A command cannot qualify its own time.
     * The consumer matches sampleMonoS to the event before it checks age.
     */
    attribute synchronizedTimeS : ScalarValues::Real;
    attribute sampleMonoS : ScalarValues::Real;
    attribute validUntilMonoS : ScalarValues::Real;
    attribute errorBoundMs : ScalarValues::Real;
    attribute synchronizedToSource : ScalarValues::Boolean;
    attribute expectedDomain : ScalarValues::Boolean;
    attribute integrityValid : ScalarValues::Boolean;
    attribute qualifiedAtSample : ScalarValues::Boolean =
      synchronizedToSource and expectedDomain and integrityValid
      and sampleMonoS < validUntilMonoS and errorBoundMs >= 0 and errorBoundMs <= 5;
  }

  part def NodeClock {
    doc /*
     * Provides local clock reads and clock adjustment. The network service
     * implements the time protocol. A clock adjustment can change apparent age.
     */
    item reading : EESwLocalClockReading;
  }

  part def MonotonicTimer {
    doc /*
     * Measures elapsed time without following synchronization corrections.
     * Use this for command absence, not for comparing remote timestamps.
     */
  }

  part def ActuatorDeviceAccess {
    doc /*
     * Provides device I/O to the actuator output adapter. It neither validates
     * driving commands nor selects a response to a missing command.
     */
  }

  #PhysicalSoftwareRealization part def PlatformSoftwareRealization {
    doc /*
     * The platform supplies execution, time and device access. This
     * reference topology uses separate runtimes and clocks on each node.
     * The non-actuation zone has an idle CAN FD attachment. Its software
     * needs only Ethernet access. Other products can require different roles.
     * The vehicle places these capabilities and identifies their clients.
     */
    part centralOS : OSPlatformLayer;
    part centralMiddleware : MiddlewareLayer;
    interface centralMiddlewareOS : MiddlewareOSInterface
      connect centralMiddleware.osPort to centralOS.middlewarePort;
    part actuationZoneRuntime : EmbeddedExecutionRuntime;
    part nonActuationZoneRuntime : EmbeddedExecutionRuntime;
    part actuationRuntime : EmbeddedExecutionRuntime;

    part centralNetworkAccess : EthernetAndCanAccess;
    part actuationZoneNetworkAccess : EthernetAndCanAccess;
    part nonActuationZoneNetworkAccess : EthernetAccess;
    part actuationNetworkAccess : CanAccess;
    part centralClock : NodeClock;
    part actuationZoneClock : NodeClock;
    part nonActuationZoneClock : NodeClock;
    part actuationClock : NodeClock;
    part actuationAbsenceTimer : MonotonicTimer;
    part actuatorOutputAccess : ActuatorDeviceAccess;
  }

  part platformSoftware : PlatformSoftwareRealization;

  item gapPlatformExecutionChoices : IncrementGap {
    doc /*
     * The product-line engineer must separate central and zonal compute
     * choices before deriving these roles for a member. Show that a central
     * host can coexist with a zonal runtime in one configuration. Do not
     * infer a board, OS distribution or RTOS from placement alone.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  concern platformSoftwareStructureConcern : PhysicalStructureConcern {
    doc /*
     * Which execution, clock and device services does the platform supply
     * for the central computer, both zone controllers and the actuation ECU?
     */
    subject platform : PlatformSoftwareRealization;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder softwareDeveloper : SoftwareDeveloper;
  }

  view platformSoftwareStructureView {
    viewpoint platformStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame platformSoftwareStructureConcern;
    }
    expose platformSoftware;
    expose platformSoftware::centralOS;
    expose platformSoftware::centralMiddleware;
    expose platformSoftware::actuationZoneRuntime;
    expose platformSoftware::nonActuationZoneRuntime;
    expose platformSoftware::actuationRuntime;
    expose platformSoftware::centralNetworkAccess;
    expose platformSoftware::actuationZoneNetworkAccess;
    expose platformSoftware::nonActuationZoneNetworkAccess;
    expose platformSoftware::actuationNetworkAccess;
    expose platformSoftware::centralClock;
    expose platformSoftware::actuationZoneClock;
    expose platformSoftware::nonActuationZoneClock;
    expose platformSoftware::actuationClock;
    expose platformSoftware::actuationAbsenceTimer;
    expose platformSoftware::actuatorOutputAccess;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }
}

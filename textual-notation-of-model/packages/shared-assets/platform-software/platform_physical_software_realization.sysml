/*
 * Platform software for the reference vehicle network (ADR 0030).
 * Refactor-equivalence provenance: baseline/pre-mbple-consolidation-2026-12,
 * configuration-management/baselines/bl-ee-001-p11.md and
 * configuration-management/baselines/bl-ee-002-p11.md. The roles retain the
 * node boundaries. The ownership and placements below are model changes,
 * not new execution evidence.
 */

package DE4SDV_PlatformPhysicalSoftwareRealization {
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_SDVPlatformStack::OSPlatformLayer;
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

  #PhysicalSoftwareRealization part def PlatformSoftwareRealization {
    doc /*
     * The central computer has one main operating system role. Each zone
     * controller and the actuation ECU has its own embedded runtime role.
     * The vehicle assigns each role to its node. Sharing a runtime type
     * does not make the controllers share an executing runtime.
     */
    part centralOS : OSPlatformLayer;
    part actuationZoneRuntime : EmbeddedExecutionRuntime;
    part otherZoneRuntime : EmbeddedExecutionRuntime;
    part actuationRuntime : EmbeddedExecutionRuntime;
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
     * Which execution layers does the platform own separately for the
     * central computer, the two zone controllers and the actuation ECU?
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
    expose platformSoftware::actuationZoneRuntime;
    expose platformSoftware::otherZoneRuntime;
    expose platformSoftware::actuationRuntime;
    filter not (@ SysML::AllocationUsage);
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }
}

/*
 * Living 150% top-level vehicle system roots (ADR 0029, ADR 0030).
 *
 * Separates the hardware-agnostic logical vehicle root
 * (VehicleLogicalSystem) from the physical vehicle realization root
 * (VehiclePhysicalSystem). Domain models join these roots as they
 * consolidate into textual-notation-of-model/packages/shared-assets/.
 *
 * System 2 engineering, simulation, and verification environments stay outside
 * this package.
 */

package DE4SDV_VehicleSystem {
  private import DE4SDV_SDVPlatformStack::SDVPlatformStack;
  private import DE4SDV_VehicleSensingBoundary::VehicleSensingAssembly;
  private import DE4SDV_ExecutionEnvironments::VehicleTargetExecutionEnvironment;
  private import DE4SDV_EEVehicleNetworkLogicalArchitecture::EEVehicleNetworkLogicalSystem;
  private import DE4SDV_EEVehicleNetworkPhysicalEERealization::EEVehicleNetworkPhysicalSystem;
  private import DE4SDV_EEVehicleNetworkPhysicalSoftwareRealization::EEVehicleNetworkSoftwareSystem;
  private import DE4SDV_IncrementGovernance::IncrementAssumption;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import SAF_Viewpoints::ConceptualStructureConcern;
  private import SAF_Viewpoints::PhysicalStructureConcern;
  private import SAF_Viewpoints::PhysicalStructureDefinitionViewpoint;
  private import SAF_Viewpoints::SystemStructureDefinitionViewpoint;
  private import Views::asTreeDiagram;

  /* ──────────────────────────────────────────
   * Level 1 Logical Vehicle Root (SAF Conceptual Domain)
   * ────────────────────────────────────────── */

  part def VehicleLogicalSystem {
    doc /*
     * Living 150% Level 1 logical vehicle root. Composes hardware-agnostic
     * Level 2 System 1 vehicle subsystems only, with no operating systems,
     * hypervisors, middleware, or hardware nodes.
     */
    part vehicleNetworkLogical : EEVehicleNetworkLogicalSystem;
  }

  part vehicleLogicalSystem : VehicleLogicalSystem {
    doc /*
     * Concrete Level 1 logical vehicle root usage for structural inspection
     * of the hardware-agnostic vehicle decomposition.
     */
  }

  /* ──────────────────────────────────────────
   * Level 1 Physical Vehicle Root (SAF Physical Domain)
   * ────────────────────────────────────────── */

  part def VehiclePhysicalSystem {
    doc /*
     * Living 150% Level 1 physical vehicle realization root. Composes the
     * physical platform stack, vehicle sensing assembly, target compute
     * environment, and zonal E/E vehicle network without System 2 hosts.
     */
    part platformStack : SDVPlatformStack;
    part sensingAssembly : VehicleSensingAssembly;
    part vehicleComputeTarget : VehicleTargetExecutionEnvironment;
    part vehicleNetworkPhysical : EEVehicleNetworkPhysicalSystem;
    part vehicleNetworkSoftware : EEVehicleNetworkSoftwareSystem;
  }

  part vehiclePhysicalSystem : VehiclePhysicalSystem {
    doc /*
     * Concrete Level 1 physical vehicle root usage for structural inspection
     * of the shared platform, sensing, target compute, and E/E realization.
     */
  }

  /* ──────────────────────────────────────────
   * Living assumptions and open gaps (ADR 0029, ADR 0030)
   * ────────────────────────────────────────── */

  item vehicleLogicalPhysicalSeparationAssumption : IncrementAssumption {
    doc /*
     * VehicleLogicalSystem owns hardware-agnostic System 1 domains only,
     * while VehiclePhysicalSystem owns physical E/E and software-platform
     * realizations. System 2 verification environments remain isolated.
     */
  }

  item vehicleLogicalDomainsConsolidationGap : IncrementGap {
    doc /*
     * ADAS/AD and HMI/Cockpit logical subsystems remain under
     * packages/features/ until consolidated into shared-assets/ and composed
     * into VehicleLogicalSystem alongside the E/E vehicle network.
     */
  }

  item vehiclePlatformStackConsolidationGap : IncrementGap {
    doc /*
     * sdv_platform_stack.sysml and execution_environments.sysml remain under
     * packages/architecture/ until feature-model bindings migrate to
     * shared-assets/ and configuration receipts regenerate together.
     */
  }

  /* ──────────────────────────────────────────
   * SAF conceptual and physical structure concerns and views
   * ────────────────────────────────────────── */

  concern vehicleLogicalStructureConcern : ConceptualStructureConcern {
    doc /*
     * Reviewers need to inspect the hardware-agnostic Level 1 logical vehicle
     * root and its Level 2 subsystem composition boundary.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view vehicleLogicalStructureView {
    viewpoint selectedLogicalStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame vehicleLogicalStructureConcern;
    }

    expose vehicleLogicalSystem;
    expose vehicleLogicalSystem::vehicleNetworkLogical;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }

  concern vehiclePhysicalStructureConcern : PhysicalStructureConcern {
    doc /*
     * Reviewers need to inspect how VehiclePhysicalSystem composes the
     * shared platform stack, vehicle sensing assembly, target compute
     * environment, and E/E vehicle-network realization.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view vehiclePhysicalStructureView {
    viewpoint selectedPhysicalStructureViewpoint : PhysicalStructureDefinitionViewpoint {
      frame vehiclePhysicalStructureConcern;
    }

    expose vehiclePhysicalSystem;
    expose vehiclePhysicalSystem::platformStack;
    expose vehiclePhysicalSystem::sensingAssembly;
    expose vehiclePhysicalSystem::vehicleComputeTarget;
    expose vehiclePhysicalSystem::vehicleNetworkPhysical;
    expose vehiclePhysicalSystem::vehicleNetworkSoftware;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }
}

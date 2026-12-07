/*
 * Living 150% top-level SDV vehicle system shared asset (ADR 0029).
 *
 * Composes the System 1 vehicle shared-asset domains into one product-line
 * superset root. Subsystem domains join this root as they consolidate into
 * textual-notation-of-model/packages/shared-assets/.
 *
 * System 2 engineering, simulation, and verification environments stay outside
 * this package.
 */

package DE4SDV_SDVVehicleSystem {
  private import DE4SDV_SDVPlatformStack::SDVPlatformStack;
  private import DE4SDV_VehicleSensingBoundary::VehicleSensingAssembly;
  private import DE4SDV_ExecutionEnvironments::VehicleTargetExecutionEnvironment;
  private import DE4SDV_IncrementGovernance::IncrementAssumption;
  private import DE4SDV_IncrementGovernance::IncrementGap;
  private import DE4SDV_Stakeholders::OpenSourceReviewer;
  private import DE4SDV_Stakeholders::SystemsEngineer;
  private import SAF_Viewpoints::ConceptualStructureConcern;
  private import SAF_Viewpoints::SystemStructureDefinitionViewpoint;
  private import Views::asTreeDiagram;

  part def SDVVehicleSystem {
    doc /*
     * Living 150% top-level SDV vehicle product-line root. Composes shared
     * System 1 vehicle domains without coupling to System 2 engineering or
     * verification environments.
     */
    part platformStack : SDVPlatformStack;
    part sensingAssembly : VehicleSensingAssembly;
    part vehicleComputeTarget : VehicleTargetExecutionEnvironment;
  }

  part sdvVehicleSystem : SDVVehicleSystem {
    doc /*
     * Concrete superset root usage for structural inspection of the shared
     * SDV vehicle product line.
     */
  }

  /* ──────────────────────────────────────────
   * Living assumptions and open gaps (ADR 0029)
   * ────────────────────────────────────────── */

  item vehicleRootSharedAssetAssumption : IncrementAssumption {
    doc /*
     * SDVVehicleSystem owns System 1 vehicle shared assets only. System 2
     * verification cases and engineering execution environments remain isolated
     * from this package.
     */
  }

  item vehicleDomainCompositionGap : IncrementGap {
    doc /*
     * Subsystem domains (E/E vehicle network, middleware, driving, HMI, and
     * ODD) remain under packages/features/ until consolidated into
     * shared-assets/ and composed into SDVVehicleSystem.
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
   * SAF conceptual structure concern and view
   * ────────────────────────────────────────── */

  concern vehicleProductLineStructureConcern : ConceptualStructureConcern {
    doc /*
     * Reviewers need to inspect how SDVVehicleSystem composes the shared
     * platform stack, vehicle sensing assembly, and target compute
     * environment.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view sdvVehicleSystemStructureView {
    viewpoint selectedSystemStructureViewpoint : SystemStructureDefinitionViewpoint {
      frame vehicleProductLineStructureConcern;
    }

    expose sdvVehicleSystem;
    expose sdvVehicleSystem::platformStack;
    expose sdvVehicleSystem::sensingAssembly;
    expose sdvVehicleSystem::vehicleComputeTarget;
    filter not (@ SysML::AllocationUsage);
    render asTreeDiagram;
  }
}

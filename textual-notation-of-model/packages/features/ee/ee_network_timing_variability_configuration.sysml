/*
 * DE4SDV E/E vehicle-network timing variability and configuration model slice.
 *
 * INC-EE-002, phase 9: the configured product of the timed zonal vehicle
 * network, with configuration identity EE-CONFIG-002. It composes three parts.
 * The first is the platform-stack projection generated from the receipt of
 * feature configuration driver_assistance_visionpilot_score_reference.sysml.
 * The second is the phase 8 E/E realization of the timed zonal vehicle
 * network. The third is the phase 8 software realization across all four
 * active compute nodes.
 *
 * Phase 3 records no feature-model delta for the timed zonal vehicle network.
 * It leaves open whether the governed scope takes that network as common
 * content. This phase therefore reuses the existing VisionPilot S-CORE
 * reference configuration without changing any feature, constraint, shared
 * asset, feature configuration, receipt or projection. The configured product
 * types its platform stack by DriverAssistanceVisionPilotSCOREReference. That
 * same configuration configures DRIVING-CONFIG-002, HMI-CONFIG-001 and
 * EE-CONFIG-001. The feature configuration and generated projection own the
 * variant selections, and no element here restates them.
 *
 * Rule 5 of the increment workflow (dependency form) sits beside its client.
 * eeTimedVehicleNetworkSystem carries no feature link because phase 3 classes
 * the timed vehicle network as common-candidate content with no feature in the
 * feature model. Only REQ-EE-012 names the Eclipse S-CORE path, so
 * DE4SDV_EENetworkTimingNeedsRequirements declares its dependency on
 * eclipseSCORE. The other twelve requirements carry no feature link. This
 * package holds no rule-5 link of its own.
 *
 * The receipt records the configuration as valid, and the governed scope does
 * not take it as a member product. The configured product therefore
 * specializes ProductLineConfiguredProduct and no member-product type. This
 * slice is configuration evidence only. It proves no runtime behavior, no
 * timing or jitter budget, no clock synchronization and no requirement
 * satisfaction.
 */

package DE4SDV_EENetworkTimingVariabilityConfiguration {
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_EENetworkTimingPhysicalEERealization::EETimedVehicleNetworkPhysicalSystem;
  private import DE4SDV_EENetworkTimingPhysicalSoftwareRealization::EETimedVehicleNetworkSoftwareSystem;
  private import DE4SDV_ProductLine::ProductLineConfiguredProduct;
  private import Views::*;

  part def EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct :> ProductLineConfiguredProduct {
    doc /*
     * Configured product of the timed zonal vehicle network in the VisionPilot
     * S-CORE reference configuration. It pairs the generated platform-stack
     * projection with both phase 8 realizations of INC-EE-002. The E/E
     * topology covers four active compute nodes, four links, IEEE 802.1Q
     * strict-priority VLAN PCP shaping and IEEE 802.1AS plus CanTSyn clock
     * synchronization. The software realization covers four node software
     * stacks, ten software elements and five local node-level HAL boundaries.
     * Local parts compose the projection and phase 8 realizations without
     * selecting any variant.
     *
     * Two bindings connect the central computer's referenced main-side
     * platform layers to the selected stack. eeTimedSwCentralOS binds to the
     * selected operating system, Linux (osPlatform). eeTimedSwCentralSCORE
     * binds to the selected middleware, Eclipse S-CORE (middleware).
     *
     * All three microcontroller embedded runtime layers remain unbound:
     * eeTimedSwActZoneRuntime, eeTimedSwOtherZoneRuntime and
     * eeTimedSwActRuntime. SDVPlatformStack models one central SoC and holds
     * no microcontroller RTOS or board layer (gapEETimedSwRuntimeNotSelected).
     * The reused configuration also selects VisionPilot, the derived
     * VisionPilot-to-S-CORE adapter, KVM, Android and AAOS SDV guest
     * middleware. It also selects adaptive cruise control, lane-keep assist
     * and the HMI display. INC-EE-002 does not vary or judge those layers. It
     * consumes only the driving command from the main-side Eclipse S-CORE
     * path.
     *
     * This definition specializes no member-product type because the governed
     * scope does not take the reused configuration as a member product.
     * INC-EE-002 takes no member before phase 10 and phase 11. It specializes
     * ProductLineConfiguredProduct.
     */
    part eeTimedPlatformStack : DriverAssistanceVisionPilotSCOREReference;
    part eeTimedPhysicalTopology : EETimedVehicleNetworkPhysicalSystem;
    part eeTimedSoftwareRealization : EETimedVehicleNetworkSoftwareSystem;
    binding eeTimedCentralOSBoundToSelectedOperatingSystem
      bind eeTimedSoftwareRealization.eeTimedCentralSoftware.eeTimedSwCentralOS = eeTimedPlatformStack.osPlatform;
    binding eeTimedCentralSCOREBoundToSelectedMiddleware
      bind eeTimedSoftwareRealization.eeTimedCentralSoftware.eeTimedSwCentralSCORE = eeTimedPlatformStack.middleware;
  }

  part <'EE-CONFIG-002'> configuredProduct : EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct {
    doc /*
     * EE-CONFIG-002: the configuration identity that phase 10 evidence of
     * INC-EE-002 binds, matching DRIVING-CONFIG-002, HMI-CONFIG-001 and
     * EE-CONFIG-001. It binds to the exact receipt from which the configurator
     * generated the platform-stack projection. receiptSha256 is the SHA-256 of
     * model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json.
     * That receipt records evaluation of feature configuration
     * driverAssistanceVisionPilotSCOREReference. A receipt re-cut keeps this
     * identity and rebinds receiptSha256 here. Evidence binding EE-CONFIG-002
     * also records the receipt SHA-256 it ran against.
     *
     * The product inherits three open product-side gaps of phase 8. They are
     * configuration files named by role (gapEETimedConfigurationNamedByRole),
     * concrete OS/RTOS/board selection (gapEETimedSwRuntimeNotSelected) and
     * runnable software implementation (gapEETimedSwImplementationOpen). The
     * System 2 testbed gaps (gapEETimingTestbedOrchestrationOpen and
     * gapEETimingHostJitterAndPreemptRt) belong to the verification
     * environment rather than System 1. This configured product therefore does
     * not inherit them.
     *
     * Configuration evidence only. This usage proves no vehicle-network,
     * shaping, clock-synchronization, software, HAL or platform behavior and
     * no requirement satisfaction.
     */
    attribute receiptSha256 : ScalarValues::String = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
  }

  dependency eeTimedConfiguredPhysicalTopologyTrace
    from configuredProduct::eeTimedPhysicalTopology
    to DE4SDV_EENetworkTimingPhysicalEERealization::eeTimedVehicleNetworkPhysicalSystem;
  dependency eeTimedConfiguredSoftwareRealizationTrace
    from configuredProduct::eeTimedSoftwareRealization
    to DE4SDV_EENetworkTimingPhysicalSoftwareRealization::eeTimedVehicleNetworkSoftwareSystem;
  dependency eeTimedConfiguredProductConfigNamedByRoleGap
    from configuredProduct
    to DE4SDV_EENetworkTimingPhysicalEERealization::gapEETimedConfigurationNamedByRole;
  dependency eeTimedConfiguredProductSwRuntimeGap
    from configuredProduct
    to DE4SDV_EENetworkTimingPhysicalSoftwareRealization::gapEETimedSwRuntimeNotSelected;
  dependency eeTimedConfiguredProductSwImplementationGap
    from configuredProduct
    to DE4SDV_EENetworkTimingPhysicalSoftwareRealization::gapEETimedSwImplementationOpen;

  concern eeTimedProductLineConfigurationConcern : ProductLineConfigurationConcern {
    doc /*
     * Product-line engineers, system architects and open-source reviewers need
     * the variant selections of EE-CONFIG-002 in its receipt-generated
     * platform-stack projection. That projection represents the VisionPilot
     * S-CORE reference configuration. The main side selects VisionPilot,
     * Eclipse S-CORE and Linux, and the hypervisor is KVM. The guest side
     * selects Android with AAOS SDV middleware, and the derived adapter is
     * VisionPilot-to-S-CORE. This concern covers variant choices, not
     * assembly.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern eeTimedProductModelAssemblyConcern : ProductModelAssemblyConcern {
    doc /*
     * System architects, verification engineers and open-source reviewers need
     * the assembly of EE-CONFIG-002. It pairs the platform-stack projection
     * with the phase 8 E/E topology and software realization across all four
     * compute nodes. Two bindings link the central computer's referenced
     * main-side OS and Eclipse S-CORE layers to Linux and Eclipse S-CORE. All
     * three microcontroller embedded runtime layers remain unbound. Phase 10
     * then verifies one configured product. This concern covers assembled
     * assets, not the variation space.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  alias eeTimedSelectedVehicleApplication
    for DriverAssistanceVisionPilotSCOREReference::vehicleApplication;
  alias eeTimedSelectedMiddleware
    for DriverAssistanceVisionPilotSCOREReference::middleware;
  alias eeTimedSelectedOperatingSystem
    for DriverAssistanceVisionPilotSCOREReference::osPlatform;
  alias eeTimedSelectedHypervisor
    for DriverAssistanceVisionPilotSCOREReference::hypervisor;
  alias eeTimedSelectedGuestOperatingSystem
    for DriverAssistanceVisionPilotSCOREReference::guestOSPlatform;
  alias eeTimedSelectedGuestMiddleware
    for DriverAssistanceVisionPilotSCOREReference::guestMiddleware;
  alias eeTimedSelectedApplicationMiddlewareAdapter
    for DriverAssistanceVisionPilotSCOREReference::applicationMiddlewareAdapter;

  view eeTimedProductLineConfigurationView {
    viewpoint eeTimedProductLineConfigurationViewpoint : ProductLineConfigurationViewpoint {
      frame eeTimedProductLineConfigurationConcern;
    }
    doc /*
     * Generated projection of the reused VisionPilot S-CORE reference
     * configuration and its seven selected platform-stack layers. Six layers
     * come from the feature configuration, plus the derived adapter.
     */
    expose DriverAssistanceVisionPilotSCOREReference;
    expose eeTimedSelectedVehicleApplication;
    expose eeTimedSelectedMiddleware;
    expose eeTimedSelectedOperatingSystem;
    expose eeTimedSelectedHypervisor;
    expose eeTimedSelectedGuestOperatingSystem;
    expose eeTimedSelectedGuestMiddleware;
    expose eeTimedSelectedApplicationMiddlewareAdapter;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }

  view eeTimedProductModelAssemblyView {
    viewpoint eeTimedProductModelAssemblyViewpoint : ProductModelAssemblyViewpoint {
      frame eeTimedProductModelAssemblyConcern;
    }
    doc /*
     * Configured product of INC-EE-002. Its definition holds the
     * platform-stack projection, the phase 8 E/E topology, the phase 8
     * software realization and two central-computer layer bindings. The view
     * also exposes the configured product usage EE-CONFIG-002 that phase 10
     * evidence binds. Phase 8 allocations are filtered out because they target
     * standalone phase 8 usages rather than this assembled product.
     */
    expose EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct;
    expose EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct::eeTimedPlatformStack;
    expose EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct::eeTimedPhysicalTopology;
    expose EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct::eeTimedSoftwareRealization;
    expose EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct::eeTimedCentralOSBoundToSelectedOperatingSystem;
    expose EETimedVehicleNetworkVisionPilotSCOREConfiguredProduct::eeTimedCentralSCOREBoundToSelectedMiddleware;
    expose configuredProduct;
    filter not (@ SysML::AllocationUsage);
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }
}

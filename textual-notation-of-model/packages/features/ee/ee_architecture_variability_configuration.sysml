/*
 * DE4SDV E/E architecture variability and configuration model slice.
 *
 * INC-EE-001, phase 9: the configured product of the vehicle network, with
 * the configuration identity EE-CONFIG-001. It composes three parts. The
 * first is the platform-stack projection that the configurator generates
 * from the receipt of the feature configuration
 * driver_assistance_visionpilot_score_reference.sysml. The second is the
 * phase 8 E/E realization of the vehicle network (nodes, links and CAN FD /
 * IEEE 1722 carriers). The third is the phase 8 software realization of the
 * vehicle network (software elements, execution layers and local node-level
 * HAL boundaries).
 *
 * Phase 3 records no feature-model delta for the vehicle network and leaves
 * open whether the governed scope admits the reference vehicle network as
 * common content. This phase therefore reuses the existing VisionPilot
 * S-CORE reference configuration of the driver-assistance increment without
 * changing any feature, constraint, shared asset, feature configuration,
 * receipt or projection: the configured product types its platform stack by
 * the generated projection DriverAssistanceVisionPilotSCOREReference. The
 * same configuration configures DRIVING-CONFIG-002 and HMI-CONFIG-001; by
 * the kernel, one configuration can configure more than one configured
 * product. The feature configuration and the generated projection own the
 * variant selections. No element of this package restates them. Its docs
 * name the selected layers, and a guard test keeps those names equal to the
 * committed receipt.
 *
 * Rule 5 of the increment workflow (dependency form) is applied beside its
 * client: eeVehicleNetworkSystem carries no feature link because phase 3
 * classes the vehicle network as common-candidate content with no feature in
 * the feature model; only REQ-EE-002 names the Eclipse S-CORE path, so
 * DE4SDV_EEArchitectureNeedsRequirements declares its dependency on the
 * feature eclipseSCORE, and the other nine requirements carry no feature
 * link. This package holds no rule-5 link of its own.
 *
 * The receipt records the configuration as valid, and the governed scope
 * does not admit it; the phase 9 package of the driver-assistance increment
 * states why. So the configured product specializes ProductLineConfiguredProduct
 * and no member-product type. This slice is configuration evidence only: it
 * proves no runtime behavior, no timing budget and no requirement
 * satisfaction.
 */

package DE4SDV_EEArchitectureVariabilityConfiguration {
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_EEArchitecturePhysicalEERealization::EEVehicleNetworkPhysicalSystem;
  private import DE4SDV_EEArchitecturePhysicalSoftwareRealization::EEVehicleNetworkSoftwareSystem;
  private import DE4SDV_ProductLine::ProductLineConfiguredProduct;
  private import Views::*;

  part def EEVehicleNetworkVisionPilotSCOREConfiguredProduct :> ProductLineConfiguredProduct {
    doc /*
     * The configured product of the vehicle network in the VisionPilot
     * S-CORE reference configuration. It pairs the generated platform-stack
     * projection with both phase 8 realizations of INC-EE-001. The E/E
     * topology covers the central computer, two zone controllers, Ethernet
     * backbone, CAN FD buses, direct link and actuation ECU. The software
     * realization covers three node software stacks, four software elements
     * and local node-level HAL boundaries. The local parts compose the
     * projection and the phase 8 realizations; they select no variant.
     *
     * Two bindings connect the central computer's referenced main-side
     * platform layers to the selected stack. eeSwCentralOS binds to the
     * selected operating system, Linux (osPlatform). eeSwCentralSCORE binds
     * to the selected middleware, Eclipse S-CORE (middleware).
     *
     * The microcontroller embedded runtime layers on the actuation zone
     * controller (eeSwZoneRuntime) and the actuation ECU (eeSwActRuntime)
     * remain unbound. SDVPlatformStack models one central SoC and has no
     * microcontroller RTOS or board layer (gapEESwRuntimeNotSelected). The
     * configuration also selects VisionPilot, the derived
     * VisionPilot-to-S-CORE adapter, KVM, Android, and AAOS SDV guest
     * middleware. It also selects adaptive cruise control, lane-keep assist
     * and the HMI display. INC-EE-001 does not vary or judge those layers. It
     * consumes only the driving command emerging from the main-side Eclipse
     * S-CORE path.
     *
     * The definition specializes no member-product type because the governed
     * scope does not admit the reused configuration. Also, INC-EE-001 admits
     * no member before phase 10 and phase 11. It specializes the kernel's
     * ProductLineConfiguredProduct.
     */
    part eePlatformStack : DriverAssistanceVisionPilotSCOREReference;
    part eePhysicalTopology : EEVehicleNetworkPhysicalSystem;
    part eeSoftwareRealization : EEVehicleNetworkSoftwareSystem;
    binding eeCentralOSBoundToSelectedOperatingSystem
      bind eeSoftwareRealization.eeCentralSoftware.eeSwCentralOS = eePlatformStack.osPlatform;
    binding eeCentralSCOREBoundToSelectedMiddleware
      bind eeSoftwareRealization.eeCentralSoftware.eeSwCentralSCORE = eePlatformStack.middleware;
  }

  part <'EE-CONFIG-001'> configuredProduct : EEVehicleNetworkVisionPilotSCOREConfiguredProduct {
    doc /*
     * EE-CONFIG-001: the configuration identity that phase 10 evidence of
     * INC-EE-001 binds, as DRIVING-CONFIG-002 and HMI-CONFIG-001 bind their
     * evidence. The identity is bound to the exact receipt from which the
     * configurator generated the platform-stack projection. receiptSha256 is
     * the SHA-256 of
     * model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json,
     * the receipt recording the evaluation of the feature configuration
     * driverAssistanceVisionPilotSCOREReference. A receipt re-cut keeps this
     * identity and rebinds receiptSha256 here. The pull request that rebinds
     * it states whether the configuration's own receipt record changed.
     * Evidence that binds EE-CONFIG-001 also records the receipt SHA-256 it
     * ran against.
     *
     * The product inherits four open gaps of phase 8. They are the central
     * computer handover between increments (gapEECentralComputerHandover) and
     * configuration files named by role only (gapEEConfigurationNamedByRole).
     * They also include concrete OS/RTOS/board selection
     * (gapEESwRuntimeNotSelected) and runnable software implementation
     * (gapEESwImplementationOpen). The System 2 testbed choice
     * (gapEEBenchPlatform) and the recorded command stream binding
     * (gapEERecordedCommandStream) belong to the verification environment
     * rather than System 1. This configured product therefore does not
     * inherit them.
     *
     * Configuration evidence only. This usage proves no vehicle-network,
     * software, HAL or platform behavior and no requirement satisfaction.
     */
    attribute receiptSha256 : ScalarValues::String = "328e5d633846a935888a5c7fbc870e6f766f30df8903621287838b6a2407675a";
  }

  dependency eeConfiguredPhysicalTopologyTrace
    from configuredProduct::eePhysicalTopology
    to DE4SDV_EEArchitecturePhysicalEERealization::eeVehicleNetworkPhysicalSystem;
  dependency eeConfiguredSoftwareRealizationTrace
    from configuredProduct::eeSoftwareRealization
    to DE4SDV_EEArchitecturePhysicalSoftwareRealization::eeVehicleNetworkSoftwareSystem;
  dependency eeConfiguredProductCentralComputerHandoverGap
    from configuredProduct
    to DE4SDV_EEArchitecturePhysicalEERealization::gapEECentralComputerHandover;
  dependency eeConfiguredProductConfigNamedByRoleGap
    from configuredProduct
    to DE4SDV_EEArchitecturePhysicalEERealization::gapEEConfigurationNamedByRole;
  dependency eeConfiguredProductSwRuntimeGap
    from configuredProduct
    to DE4SDV_EEArchitecturePhysicalSoftwareRealization::gapEESwRuntimeNotSelected;
  dependency eeConfiguredProductSwImplementationGap
    from configuredProduct
    to DE4SDV_EEArchitecturePhysicalSoftwareRealization::gapEESwImplementationOpen;

  concern eeProductLineConfigurationConcern : ProductLineConfigurationConcern {
    doc /*
     * Product-line engineers, system architects and open-source reviewers
     * need the variant selections of EE-CONFIG-001 in its receipt-generated
     * platform-stack projection. That projection represents the VisionPilot
     * S-CORE reference configuration. The main side selects VisionPilot,
     * Eclipse S-CORE and Linux, and the hypervisor is KVM. The guest side
     * selects Android with the AAOS SDV middleware, and the derived adapter
     * is the VisionPilot-to-S-CORE adapter. This concern is about variant
     * choices, not assembly.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern eeProductModelAssemblyConcern : ProductModelAssemblyConcern {
    doc /*
     * System architects, verification engineers and open-source reviewers
     * need the assembly of EE-CONFIG-001. It pairs the platform-stack
     * projection with the phase 8 E/E topology and software realization. Two
     * bindings link the central computer's referenced main-side OS and
     * Eclipse S-CORE layers to the selected Linux and Eclipse S-CORE
     * variants. Microcontroller embedded runtime layers stay unbound. Phase
     * 10 then verifies one configured product. This concern is about
     * assembled assets, not the variation space.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  alias eeSelectedVehicleApplication
    for DriverAssistanceVisionPilotSCOREReference::vehicleApplication;
  alias eeSelectedMiddleware
    for DriverAssistanceVisionPilotSCOREReference::middleware;
  alias eeSelectedOperatingSystem
    for DriverAssistanceVisionPilotSCOREReference::osPlatform;
  alias eeSelectedHypervisor
    for DriverAssistanceVisionPilotSCOREReference::hypervisor;
  alias eeSelectedGuestOperatingSystem
    for DriverAssistanceVisionPilotSCOREReference::guestOSPlatform;
  alias eeSelectedGuestMiddleware
    for DriverAssistanceVisionPilotSCOREReference::guestMiddleware;
  alias eeSelectedApplicationMiddlewareAdapter
    for DriverAssistanceVisionPilotSCOREReference::applicationMiddlewareAdapter;

  view eeProductLineConfigurationView {
    viewpoint eeProductLineConfigurationViewpoint : ProductLineConfigurationViewpoint {
      frame eeProductLineConfigurationConcern;
    }
    doc /*
     * The generated projection of the reused VisionPilot S-CORE reference
     * configuration and its seven selected platform-stack layers. Six layers
     * come from the feature configuration, plus the derived adapter.
     */
    expose DriverAssistanceVisionPilotSCOREReference;
    expose eeSelectedVehicleApplication;
    expose eeSelectedMiddleware;
    expose eeSelectedOperatingSystem;
    expose eeSelectedHypervisor;
    expose eeSelectedGuestOperatingSystem;
    expose eeSelectedGuestMiddleware;
    expose eeSelectedApplicationMiddlewareAdapter;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }

  view eeProductModelAssemblyView {
    viewpoint eeProductModelAssemblyViewpoint : ProductModelAssemblyViewpoint {
      frame eeProductModelAssemblyConcern;
    }
    doc /*
     * The configured product of INC-EE-001. Its definition holds the
     * platform-stack projection, the phase 8 E/E topology, the phase 8
     * software realization and the two central-computer layer bindings. The
     * view also includes the configured product usage EE-CONFIG-001 that
     * phase 10 evidence binds. Phase 8 allocations are filtered out because
     * they target the standalone phase 8 usages rather than this assembled
     * product.
     */
    expose EEVehicleNetworkVisionPilotSCOREConfiguredProduct;
    expose EEVehicleNetworkVisionPilotSCOREConfiguredProduct::eePlatformStack;
    expose EEVehicleNetworkVisionPilotSCOREConfiguredProduct::eePhysicalTopology;
    expose EEVehicleNetworkVisionPilotSCOREConfiguredProduct::eeSoftwareRealization;
    expose EEVehicleNetworkVisionPilotSCOREConfiguredProduct::eeCentralOSBoundToSelectedOperatingSystem;
    expose EEVehicleNetworkVisionPilotSCOREConfiguredProduct::eeCentralSCOREBoundToSelectedMiddleware;
    expose configuredProduct;
    filter not (@ SysML::AllocationUsage);
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }
}

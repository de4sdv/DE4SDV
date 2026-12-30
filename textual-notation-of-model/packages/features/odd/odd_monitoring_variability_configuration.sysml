/*
 * DE4SDV Operational Design Domain (ODD) monitoring variability and
 * configuration model slice.
 *
 * ODD-CONFIG-001 composes the platform-stack projection and the physical
 * and software realization of the monitor (ODDMonitoringPhysicalSystem).
 * Neither the highway ODD specification nor the monitor adds a feature.
 * The configurator generates DriverAssistanceVisionPilotSCOREReference from
 * the receipt for driver_assistance_visionpilot_score_reference.sysml.
 * The same configuration serves DRIVING-CONFIG-002, HMI-CONFIG-001,
 * EE-CONFIG-001 and EE-CONFIG-002. Each product has a separate identity.
 * The feature configuration and generated projection own the selections.
 * This package names selected layers but does not select variants.
 *
 * The SDV feature model binds the highway monitor to VisionPilot. Only
 * REQ-ODD-009 also requires delivery over S-CORE to the AAOS SDV guest.
 * The other twelve requirements follow the monitor. This package holds
 * no rule-5 link.
 *
 * The receipt records the configuration as valid, and the governed scope does
 * not admit it. The configured product specializes ProductLineConfiguredProduct
 * and no member-product type. This slice provides configuration evidence only:
 * it proves no runtime behavior and satisfies no requirement.
 */

package DE4SDV_ODDMonitoringVariabilityConfiguration {
  private import DE4SDV_DriverAssistanceVisionPilotSCOREReferenceProductModel::DriverAssistanceVisionPilotSCOREReference;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_ODDMonitoringPhysicalSoftwareRealization::ODDMonitoringPhysicalSystem;
  private import DE4SDV_ProductLine::ProductLineConfiguredProduct;
  private import Views::*;

  part def ODDMonitoringVisionPilotSCOREConfiguredProduct :> ProductLineConfiguredProduct {
    doc /*
     * Configured product of the runtime ODD monitor in the VisionPilot S-CORE
     * reference configuration. It composes the generated platform-stack
     * projection beside ODDMonitoringPhysicalSystem. That
     * realization covers the central computer hosting
     * ODDComplianceMonitorSoftwareRealization and Eclipse S-CORE services,
     * plus the SDV Core and IVI AAOS SDV guests. Local parts compose the
     * projection and realization; they select no variant.
     *
     * Two bindings connect the central computer's referenced main-side layers
     * to the selected stack. The first binding equates centralComputer.os to
     * the selected operating system, Linux (osPlatform). The second binding
     * equates centralComputer.hypervisor to the selected hypervisor, KVM
     * (hypervisor). KVM runs inside the Linux kernel on the main side.
     *
     * Main-side middleware services and guest VM layers depart from one
     * instance and one owner per layer. On the main side, ODDMonitoringCentralComputer owns
     * scoreServices (EclipseSCORE) carrying Launch Manager, gatewayd, and
     * someipd outside the monitor boundary. On the guest side, the stack
     * models one guest operating system and one guest middleware for one or
     * more VMs (ADR 0025). ODDMonitoringSDVCoreGuest owns AndroidHLOS and
     * AndroidSDVMiddleware, and ODDMonitoringIVIGuest owns AndroidHLOS. Those
     * parts remain owned and unbound beside oddPlatformStack. Therefore, the
     * platform stack is not their sole owner. A guard test verifies that their
     * types match the selected variants: EclipseSCORE, AndroidHLOS, and
     * AndroidSDVMiddleware.
     *
     * The reused configuration also selects camera sensing, the HMI display,
     * adaptive cruise control, and lane-keep assist. The projection lists
     * those selections outside the stack bindings. This product makes no
     * claim about adaptive cruise control or lane-keep assist.
     *
     * This definition specializes ProductLineConfiguredProduct and no
     * member-product type because the governed scope does not admit the reused
     * configuration.
     */
    part oddPlatformStack : DriverAssistanceVisionPilotSCOREReference;
    part oddMonitoringRealization : ODDMonitoringPhysicalSystem;
    binding oddCentralComputerOSBoundToSelectedOperatingSystem
      bind oddMonitoringRealization.centralComputer.os = oddPlatformStack.osPlatform;
    binding oddCentralComputerHypervisorBoundToSelectedHypervisor
      bind oddMonitoringRealization.centralComputer.hypervisor = oddPlatformStack.hypervisor;
  }

  part <'ODD-CONFIG-001'> configuredProduct : ODDMonitoringVisionPilotSCOREConfiguredProduct {
    doc /*
     * ODD-CONFIG-001 identifies the monitored configuration. The attribute
     * receiptSha256 binds the receipt for driverAssistanceVisionPilotSCOREReference:
     * model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json.
     * A receipt refresh preserves the identity and updates the digest here.
     * Each pull request that updates the digest reports whether this
     * configuration's record changed. The retained evidence keeps the
     * receipt digest from its run.
     *
     * Two realization gaps remain. GAP-ODD-001 covers gate consumer
     * wiring inside VisionPilot, not the standalone consumer on mw::com
     * 7423. GAP-ODD-002 covers IVI installation and execution of the
     * presentation app, not the broker entry for 0x4df4. The admission
     * decision under ADR 0014 remains open (gapODDProductLineAdmissionOpen).
     * System 2 supplies the simulated highway, weather and vehicle feeds.
     *
     * Configuration evidence only. This usage proves no ODD monitor, candidate
     * gate, gateway, presentation, or platform behavior and no requirement
     * satisfaction.
     */
    attribute receiptSha256 : ScalarValues::String = "9fb53c996b6dd5963197ac48dbf6c12a7cb29f0d88ff2e7e103324e2e7b00a9d";
  }

  dependency oddConfiguredRealizationTrace
    from configuredProduct::oddMonitoringRealization
    to DE4SDV_ODDMonitoringPhysicalSoftwareRealization::oddMonitoringPhysicalSystem;
  dependency oddConfiguredProductCandidateGateConsumerGap
    from configuredProduct
    to DE4SDV_ODDMonitoringPhysicalSoftwareRealization::gapODDCandidateGateConsumerUnbuilt;
  dependency oddConfiguredProductStatusGuestBrokerAndAppGap
    from configuredProduct
    to DE4SDV_ODDMonitoringPhysicalSoftwareRealization::gapODDStatusGuestBrokerAndAppUnbuilt;
  dependency oddConfiguredProductAdmissionGap
    from configuredProduct
    to DE4SDV_ODDMonitoringSystem::gapODDProductLineAdmissionOpen;

  concern oddProductLineConfigurationConcern : ProductLineConfigurationConcern {
    doc /*
     * Product-line engineers, system architects and open-source reviewers need
     * the variant selections of ODD-CONFIG-001 in its receipt-generated
     * platform-stack projection. That projection represents the VisionPilot
     * S-CORE reference configuration. The main side selects VisionPilot,
     * Eclipse S-CORE, Linux, and KVM. The guest side selects Android with the
     * AAOS SDV middleware. The derived adapter is the VisionPilot-to-S-CORE
     * adapter. This concern addresses variant choices, not assembly.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern oddProductModelAssemblyConcern : ProductModelAssemblyConcern {
    doc /*
     * System architects, verification engineers and open-source reviewers need
     * the assembly of ODD-CONFIG-001. It pairs the platform-stack projection
     * with ODDMonitoringPhysicalSystem. Two bindings connect the
     * central computer's referenced OS and hypervisor to the selected Linux
     * and KVM variants. Owned S-CORE services and guest VM layers remain
     * unbound beside the stack. The cases target one configured product.
     * This concern addresses assembled assets, not the variation space.
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  alias oddSelectedVehicleApplication
    for DriverAssistanceVisionPilotSCOREReference::vehicleApplication;
  alias oddSelectedMiddleware
    for DriverAssistanceVisionPilotSCOREReference::middleware;
  alias oddSelectedOperatingSystem
    for DriverAssistanceVisionPilotSCOREReference::osPlatform;
  alias oddSelectedHypervisor
    for DriverAssistanceVisionPilotSCOREReference::hypervisor;
  alias oddSelectedGuestOperatingSystem
    for DriverAssistanceVisionPilotSCOREReference::guestOSPlatform;
  alias oddSelectedGuestMiddleware
    for DriverAssistanceVisionPilotSCOREReference::guestMiddleware;
  alias oddSelectedApplicationMiddlewareAdapter
    for DriverAssistanceVisionPilotSCOREReference::applicationMiddlewareAdapter;

  view oddProductLineConfigurationView {
    viewpoint oddProductLineConfigurationViewpoint : ProductLineConfigurationViewpoint {
      frame oddProductLineConfigurationConcern;
    }
    doc /*
     * Generated projection of the reused VisionPilot S-CORE reference
     * configuration and its seven selected platform-stack layers. Six layers
     * come from the feature configuration, plus the derived adapter.
     */
    expose DriverAssistanceVisionPilotSCOREReference;
    expose oddSelectedVehicleApplication;
    expose oddSelectedMiddleware;
    expose oddSelectedOperatingSystem;
    expose oddSelectedHypervisor;
    expose oddSelectedGuestOperatingSystem;
    expose oddSelectedGuestMiddleware;
    expose oddSelectedApplicationMiddlewareAdapter;
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }

  view oddProductModelAssemblyView {
    viewpoint oddProductModelAssemblyViewpoint : ProductModelAssemblyViewpoint {
      frame oddProductModelAssemblyConcern;
    }
    doc /*
     * Configured product for the highway ODD monitor. Its definition holds the
     * platform-stack projection, ODDMonitoringPhysicalSystem, and two
     * central-computer bindings. The view also exposes the configuredProduct
     * usage ODD-CONFIG-001 that the evidence identifies. It filters out
     * allocations that target standalone physical usages.
     */
    expose ODDMonitoringVisionPilotSCOREConfiguredProduct;
    expose ODDMonitoringVisionPilotSCOREConfiguredProduct::oddPlatformStack;
    expose ODDMonitoringVisionPilotSCOREConfiguredProduct::oddMonitoringRealization;
    expose ODDMonitoringVisionPilotSCOREConfiguredProduct::oddCentralComputerOSBoundToSelectedOperatingSystem;
    expose ODDMonitoringVisionPilotSCOREConfiguredProduct::oddCentralComputerHypervisorBoundToSelectedHypervisor;
    expose configuredProduct;
    filter not (@ SysML::AllocationUsage);
    attribute showAnnotationRows = false;
    attribute maxCompartmentEntries = 0;
    render asTreeDiagram;
  }
}

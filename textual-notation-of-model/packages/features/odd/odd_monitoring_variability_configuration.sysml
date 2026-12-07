/*
 * DE4SDV Operational Design Domain (ODD) monitoring variability and
 * configuration model slice.
 *
 * INC-ODD-001, phase 9: the configured product of the runtime ODD monitor,
 * carrying configuration identity ODD-CONFIG-001. It composes two parts. The
 * first part is the platform-stack projection that the configurator generates
 * from the receipt of driver_assistance_visionpilot_score_reference.sysml. The
 * second part is the phase 8 physical and software realization of the runtime
 * ODD monitor (ODDMonitoringPhysicalSystem).
 *
 * Phase 3 records no feature-model delta for highway ODD specification or
 * runtime ODD monitoring. Therefore, this phase reuses the VisionPilot S-CORE
 * reference configuration of INC-DRIVING-002. It changes no feature, no
 * constraint, no shared asset, no configuration, no receipt, and no
 * projection. The configured product types its platform stack by the generated
 * projection DriverAssistanceVisionPilotSCOREReference. That same
 * configuration configures DRIVING-CONFIG-002, HMI-CONFIG-001,
 * EE-CONFIG-001, and EE-CONFIG-002; by the kernel, one configuration can
 * configure multiple configured products. The feature configuration and generated projection own
 * every variant selection. No element here restates them. Its docs name
 * selected layers, and a guard test keeps those names equal to the receipt.
 *
 * Rule 5 of the increment workflow (dependency form, owner decision of
 * 2026-12-06) sits beside its clients. In the framing package,
 * oddComplianceMonitorSystem depends on visionPilot because INC-ODD-001 scopes
 * one highway ODD monitor for the INC-DRIVING-002 candidate. In the needs and
 * requirements package, only REQ-ODD-009 depends on eclipseSCORE and
 * guestAndroidSDV. The remaining twelve requirements carry zero feature links
 * of their own. This package holds no rule-5 link.
 *
 * The receipt records the configuration as valid, and the governed scope does
 * not admit it. The configured product specializes ProductLineConfiguredProduct
 * and no member-product type. This slice provides configuration evidence only:
 * it proves no runtime behavior and satisfies no requirement.
 */

package DE4SDV_ODDMonitoringVariabilityConfiguration {
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_ODDMonitoringPhysicalSoftwareRealization::ODDMonitoringPhysicalSystem;
  private import DE4SDV_ProductLine::ProductLineConfiguredProduct;
  private import Views::*;

  part def ODDMonitoringVisionPilotSCOREConfiguredProduct :> ProductLineConfiguredProduct {
    doc /*
     * Configured product of the runtime ODD monitor in the VisionPilot S-CORE
     * reference configuration. It composes the generated platform-stack
     * projection beside ODDMonitoringPhysicalSystem from phase 8. That
     * realization covers the central computer hosting
     * ODDComplianceMonitorSoftwareRealization and Eclipse S-CORE services,
     * plus the SDV Core and IVI AAOS SDV guests. Local parts compose the
     * projection and phase 8 realization; they select no variant.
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
     * adaptive cruise control, and lane-keep assist. No shared asset resolves
     * those selections in SysML, so the projection lists them outside the
     * stack bindings. This increment claims nothing of adaptive cruise control
     * or lane-keep assist.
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
     * ODD-CONFIG-001: configuration identity that phase 10 evidence of
     * INC-ODD-001 binds, matching DRIVING-CONFIG-002, HMI-CONFIG-001,
     * EE-CONFIG-001, and EE-CONFIG-002. This identity binds the exact receipt from which the
     * configurator generated DriverAssistanceVisionPilotSCOREReference.
     * receiptSha256 holds the SHA-256 of
     * model-based-product-line-engineering/feature-models/receipts/sdv_product_line.receipt.json,
     * which evaluates driverAssistanceVisionPilotSCOREReference. A future
     * receipt re-cut preserves this identity and rebinds receiptSha256 here.
     * Any pull request that rebinds it states whether the configuration's own
     * receipt record changed. Phase 10 evidence binding ODD-CONFIG-001 also
     * records the receipt SHA-256 it ran against.
     *
     * This product inherits two open phase 8 realization gaps and the phase 0
     * admission gap. GAP-ODD-001 covers the unbuilt mw::com 7423 engagement
     * gate consumer seam inside the INC-DRIVING-002 candidate. GAP-ODD-002
     * covers the unbuilt AAOS SDV Core 0x4df4 broker catalog, Data Tunnel
     * topic, and IVI presentation app. gapODDProductLineAdmissionOpen keeps
     * ADR 0014 scope admission outside this increment. On the verification
     * bench, System 2 simulation infrastructure stands in for the highway world,
     * weather injection, and vehicle feeds outside System 1.
     *
     * Configuration evidence only. This usage proves no ODD monitor, candidate
     * gate, gateway, presentation, or platform behavior and no requirement
     * satisfaction.
     */
    attribute receiptSha256 : ScalarValues::String = "f1d102dcc9a0682d1b7eb284a9046f5f979105db8e01ef86633122ecd6cfe774";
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
    to DE4SDV_ODDMonitoringFraming::gapODDProductLineAdmissionOpen;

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
     * with ODDMonitoringPhysicalSystem from phase 8. Two bindings connect the
     * central computer's referenced OS and hypervisor to the selected Linux
     * and KVM variants. Owned S-CORE services and guest VM layers remain
     * unbound beside the stack. Phase 10 then verifies one configured product.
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
     * Configured product of INC-ODD-001. Its definition holds the
     * platform-stack projection, ODDMonitoringPhysicalSystem, and two
     * central-computer bindings. The view also exposes the configuredProduct
     * usage ODD-CONFIG-001 that phase 10 evidence binds. It filters out
     * phase 8 allocations because they target standalone phase 8 usages.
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

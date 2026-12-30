// Transitional governed-member composite for SCOREIntegratedAutowareAEBSReferenceMember (ADR 0022, ADR 0023, ADR 0029).
// Ties the receipt-generated platform-stack projection (MiddlewareAutowareSCOREReference)
// to the living Eclipse S-CORE integration software realization until unified PLEML FCFGB
// product models replace legacy composites. No deployment, safety, or compliance claim.

package DE4SDV_MiddlewareAutowareSCOREConfiguredProduct {
  private import DE4SDV_MiddlewareAutowareSCOREReferenceProductModel::MiddlewareAutowareSCOREReference;
  private import DE4SDV_ProductLine::ProductLineConfiguredProduct;
  private import DE4SDV_SDVPlatformStack::OSPlatformLayer;
  private import DE4SDV_SDVPlatformStack::MiddlewareLayer;
  private import DE4SDV_VehiclePhysicalArchitecture::vehiclePhysicalSystem;
  private import DE4SDV_VehicleBaseServicesSystem::gapSOMEIPStackOnAAOSGuestUntested;
  private import DE4SDV_PlatformSCOREPhysicalSoftwareRealization::SCOREIntegrationSoftwareRealization;
  private import DE4SDV_PlatformSCOREPhysicalSoftwareRealization::scoreTwoDomainPhysicalSystem;

  part def MiddlewareAutowareSCOREConfiguredProduct
      :> DE4SDV_AEBSProductLineScope::SCOREIntegratedAutowareAEBSReferenceMember, ProductLineConfiguredProduct {
    doc /*
     * Transitional composite product for the governed S-CORE-integrated AEBS
     * reference member (MW-CONFIG-002). The platform stack owns S-CORE, the
     * derived adapter, the guest middleware, and the guest OS. Bindings link
     * the integration-layer references to those owned layers.
     */
    part platformStack : MiddlewareAutowareSCOREReference;
    part integrationLayer : SCOREIntegrationSoftwareRealization;
    binding scoreServicesBoundToSelectedMiddleware
      bind integrationLayer.scoreServices = platformStack.middleware;
    binding adapterBoundToDerivedAdapter
      bind integrationLayer.adapter = platformStack.applicationMiddlewareAdapter;
    binding sdvCoreBoundToGuestMiddleware
      bind integrationLayer.sdvCore = platformStack.guestMiddleware;
    binding platformSoftwareBoundToGuestOperatingSystem
      bind integrationLayer.sdvCore.platformSoftware = platformStack.guestOSPlatform;
  }

  // The stack owns the selected layers. The vehicle platform owns the roles.
  // A mapping relates these parts without equating their values.
  connection def CentralOSMapping {
    end selectedLayer : OSPlatformLayer;
    end executionRole : OSPlatformLayer;
  }

  connection def CentralMiddlewareMapping {
    end selectedLayer : MiddlewareLayer;
    end executionRole : MiddlewareLayer;
  }

  part <'MW-CONFIG-002'> configuredProduct : MiddlewareAutowareSCOREConfiguredProduct {
    doc /*
     * Reference usage for MW-CONFIG-002 bound to the receipt-generated
     * projection MiddlewareAutowareSCOREReference and receipt SHA-256 below.
     * Only this usage binds the stack to the reference vehicle's central
     * computer. It maps the selected main OS and middleware to the roles
     * that the vehicle assigns to that computer. The guest stays separate.
     * It selects neither a board nor software for the zone controllers.
     * Configuration evidence only; no runtime or compliance claim.
     */
    binding hardwareBoundToCentralComputer
      bind platformStack.hardware = vehiclePhysicalSystem.vehicleEERealization.centralComputer;
    connection mapMainOS : CentralOSMapping
      connect platformStack.osPlatform to vehiclePhysicalSystem.platformSoftware.centralOS;
    connection mapMainMiddleware : CentralMiddlewareMapping
      connect platformStack.middleware to vehiclePhysicalSystem.platformSoftware.centralMiddleware;
    attribute receiptSha256 : ScalarValues::String = "9fb53c996b6dd5963197ac48dbf6c12a7cb29f0d88ff2e7e103324e2e7b00a9d";
  }

  dependency configuredIntegrationLayerTrace
    from configuredProduct::integrationLayer
    to scoreTwoDomainPhysicalSystem::integrationLayer;
  dependency configuredProductGuestImageGap
    from configuredProduct
    to gapSOMEIPStackOnAAOSGuestUntested;
}

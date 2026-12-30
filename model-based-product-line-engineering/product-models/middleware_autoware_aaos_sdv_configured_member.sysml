// Transitional governed-member composite for AAOSIntegratedAutowareAEBSReferenceMember (ADR 0014, ADR 0022, ADR 0029).
// Ties the receipt-generated platform-stack projection (MiddlewareAutowareAAOSSDVReference)
// to the living AAOS SDV software realization until unified PLEML FCFGB product models
// replace legacy composites. No deployment, interoperability, or compliance claim.

package DE4SDV_MiddlewareAutowareAAOSSDVConfiguredMember {
  private import DE4SDV_MiddlewareAutowareAAOSSDVReferenceProductModel::MiddlewareAutowareAAOSSDVReference;
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_ProductLine::*;
  private import DE4SDV_SDVPlatformStack::*;
  private import DE4SDV_VehicleBaseServicesSystem::*;
  private import DE4SDV_PlatformSoftwareNeedsRequirements::*;
  private import DE4SDV_PlatformAAOSSDVPhysicalSoftwareRealization::*;

  part def MiddlewareAutowareAAOSSDVConfiguredMember
      :> DE4SDV_AEBSProductLineScope::AAOSIntegratedAutowareAEBSReferenceMember, ProductLineConfiguredProduct {
    doc /*
     * Transitional composite product for the governed AAOS-integrated AEBS
     * reference member (MW-CONFIG-001). The platform stack owns the derived
     * adapter, guest middleware, and guest operating system. Bindings link
     * the software realization references to those owned layers.
     */
    part platformStack : MiddlewareAutowareAAOSSDVReference;
    part middlewareBoundary : AAOSSDVIntegrationSoftwareRealization;
    binding adapterBoundToDerivedAdapter
      bind middlewareBoundary.adapter = platformStack.applicationMiddlewareAdapter;
    binding aaosSdvBoundaryBoundToGuestMiddleware
      bind middlewareBoundary.aaosSdvBoundary = platformStack.guestMiddleware;
    binding platformSoftwareBoundToGuestOperatingSystem
      bind middlewareBoundary.aaosSdvBoundary.platformSoftware = platformStack.guestOSPlatform;
  }

  part <'MW-CONFIG-001'> configuredMember : MiddlewareAutowareAAOSSDVConfiguredMember {
    doc /*
     * Reference usage for MW-CONFIG-001 bound to the receipt-generated
     * projection MiddlewareAutowareAAOSSDVReference. Headless SDV Core guest
     * services (gapHmiAAOSIntegratedGuestDisplay of INC-HMI-001) and direct
     * VSIDL-to-ROS 2 realization remain planned only.
     */
  }

  item directVSIDLToROS2Realization : MissingRealizationRecord {
    doc /*
     * Records that direct production VSIDL-to-ROS 2 adapter bindings remain
     * unimplemented beyond the bounded reference rehearsal (GAP-MW-025).
     */
  }

  dependency configuredPhysicalBoundaryTrace
    from configuredMember::middlewareBoundary
    to DE4SDV_PlatformAAOSSDVPhysicalSoftwareRealization::aaosSdvIntegrationSoftware;
  dependency selectedDirectRealizationTrace
    from configuredMember
    to directVSIDLToROS2Realization;
  dependency configuredSignalAccessRequirementTrace
    from configuredMember
    to DE4SDV_PlatformSoftwareNeedsRequirements::reqProvideMiddlewareSignalAccess;
  dependency configuredSafetyPathRequirementTrace
    from configuredMember
    to DE4SDV_PlatformSoftwareNeedsRequirements::reqIsolateSafetyPath;
  dependency configuredDiscoveryRequirementTrace
    from configuredMember
    to DE4SDV_PlatformSoftwareNeedsRequirements::reqProvideServiceDiscovery;
  dependency configuredAuthenticationRequirementTrace
    from configuredMember
    to DE4SDV_PlatformSoftwareNeedsRequirements::reqAuthenticateServiceBinding;
}

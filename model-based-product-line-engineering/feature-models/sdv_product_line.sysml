/*
 * PLEML feature model of the DE4SDV SDV product line.
 *
 * It holds the full product-line catalogue, reference-only options included,
 * with the exact-pinned PLEML library, under the decision of ADR 0022. It
 * restates the YAML catalogue sdv_product_line.yaml, which retired at step
 * S7. Its configurations are in ../feature-configurations/; the invalid
 * fixture and the probes lie outside the authority roots. The DE4SDV
 * derivation rules, the projection metadata and the unassigned binding times
 * use the kernel definitions of DE4SDV_ProductLineDerivation.
 *
 * Authority since the switch of ADR 0022:
 *   - this model, its configurations and their bindings are the
 *     configuration-validity authority of the product line; they are
 *     exported, served and validated with the other model roots;
 *   - the DE4SDV evaluation decides validity and derives the variants that
 *     no configuration selects, and its receipts are the record that the
 *     configurator generates the product-model projections from;
 *   - the governed product-line scope remains the admission authority: a
 *     configuration can be valid without being admitted;
 *   - no native evaluation of a PLEML constraint body is claimed, and no
 *     adoption-evidence, qualification or compliance claim is made.
 *
 * Identity: each F- and PL- ID is the SysML short name of its feature or
 * feature tree, and each constraint ID that of its constraint; the IDs of the
 * restated nodes are the ones the retired YAML catalogue gave them. Common
 * capabilities have no feature and no element here (ADR 0022, decision 2),
 * and their C- node IDs retired with the catalogue.
 *
 * INC-MW-011 phase 9 (owner decisions of 2026-10-21 and 2026-10-22) added
 * the guest side of the platform (the guestOperatingSystem and
 * guestMiddleware groups), the optional HMI display capability, and the
 * requires constraints C007 to C011, with the IDs of the next free
 * constraint numbers. The scope revision of ADR 0023 and ADR 0026 (owner
 * decisions of 2026-11-13) made the HMI display common content of every
 * member and removed C010.
 */

package DE4SDV_SDVProductLineFeatureModel {
    private import PLEML::*;
    private import DE4SDV_ProductLineDerivation::*;
    private import DE4SDV_PlatformStackFeatureModel::PlatformStackFeatureTree;
    private import DE4SDV_VehicleSensingFeatureModel::VehicleSensingFeatureTree;
    private import DE4SDV_VehicleCapabilitiesFeatureModel::VehicleCapabilitiesFeatureTree;

    #featureTree occurrence def <'PL-DE4SDV'> SDVProductLineFeatureTree {
        doc /* The software-defined vehicle product line, the root feature. It
             * composes the connected System 1 feature sub-trees for platform
             * stack, vehicle sensing, and stakeholder capabilities (ADR 0029).
             * Common content has no feature. */

        #featureTree occurrence <'F-PLATFORM-STACK'> platformStack[1] : PlatformStackFeatureTree {
            doc /* The layered computing platform of one SoC: a mandatory
                 * grouping feature that holds one alternative group per
                 * layer and side. The main side is the execution domain that
                 * runs the vehicle application. The guest side is a second
                 * execution domain under the hypervisor, or none. It is a
                 * guest partition of one or more VMs, and the VM layout is
                 * realization content (ADR 0025). Exactly one realization per
                 * group, subject to the constraints. */
        }

        #featureTree occurrence <'F-SENSING'> sensingBoundary[1] : VehicleSensingFeatureTree {
            doc /* The vehicle sensing boundary: a mandatory grouping feature.
                 * The motion sensors are common content, not a feature. */
        }

        #featureTree occurrence <'F-CAPABILITIES'> capabilities[1] : VehicleCapabilitiesFeatureTree {
            doc /* Vehicle-domain capabilities: a mandatory grouping feature
                 * that holds the optional capability features. Pedestrian and
                 * bicycle detection sit here directly: the common
                 * forward-collision-mitigation capability, which the retired
                 * YAML catalogue placed above them, and the common
                 * vehicle-target AEBS have no feature. */
        }
    }

    #featureModel occurrence def SDVProductLineFeatureModel {
        doc /* The SDV product-line feature model: the feature tree, and the
             * product-model projection that its configurations generate. Each
             * configuration specializes the tree in its own file, so the
             * invalid fixture and the probes can stay outside the authority
             * roots. */
        @ProductModelProjection {
            packageName = "DE4SDV_SDVPlatformStack";
            ownerName = "SDVPlatformStack";
            label = "platform-stack";
        }
        #featureTree occurrence sdvProductLineFeatureTree : SDVProductLineFeatureTree :> featureTrees;
    }

    /*
     * Each directly selectable variant binds to one feature. The adapter
     * and both guest endpoints derive from pairs of features instead.
     * Bindings for subjects and requirements follow the derivation rules.
     */
    #FeatureBinding dependency vehicleApplicationAutowareBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::vehicleApplication::autoware
        to SDVProductLineFeatureTree::platformStack::autoware;
    #FeatureBinding dependency vehicleApplicationOpenpilotBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::vehicleApplication::openpilot
        to SDVProductLineFeatureTree::platformStack::openpilot;
    #FeatureBinding dependency vehicleApplicationApolloBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::vehicleApplication::apollo
        to SDVProductLineFeatureTree::platformStack::apollo;
    #FeatureBinding dependency vehicleApplicationAutoE2EBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::vehicleApplication::autoE2E
        to SDVProductLineFeatureTree::platformStack::autoE2E;
    #FeatureBinding dependency vehicleApplicationVisionPilotBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::vehicleApplication::visionPilot
        to SDVProductLineFeatureTree::platformStack::visionPilot;

    #FeatureBinding dependency middlewareEclipseSCOREBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::middleware::eclipseSCORE
        to SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #FeatureBinding dependency middlewareAndroidSDVBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::middleware::androidSDV
        to SDVProductLineFeatureTree::platformStack::androidSDV;
    #FeatureBinding dependency middlewareAUTOSARAdaptiveBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::middleware::autosarAdaptive
        to SDVProductLineFeatureTree::platformStack::autosarAdaptive;
    #FeatureBinding dependency middlewareNoneBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::middleware::none
        to SDVProductLineFeatureTree::platformStack::noMiddleware;

    #FeatureBinding dependency osPlatformLinuxBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::osPlatform::linux
        to SDVProductLineFeatureTree::platformStack::linux;
    #FeatureBinding dependency osPlatformAndroidBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::osPlatform::android
        to SDVProductLineFeatureTree::platformStack::android;
    #FeatureBinding dependency osPlatformQNXBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::osPlatform::qnx
        to SDVProductLineFeatureTree::platformStack::qnx;

    #FeatureBinding dependency hypervisorQVMBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::hypervisor::qvm
        to SDVProductLineFeatureTree::platformStack::qvm;
    #FeatureBinding dependency hypervisorACRNBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::hypervisor::acrn
        to SDVProductLineFeatureTree::platformStack::acrn;
    #FeatureBinding dependency hypervisorKVMBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::hypervisor::kvm
        to SDVProductLineFeatureTree::platformStack::kvm;
    #FeatureBinding dependency hypervisorNoneBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::hypervisor::none
        to SDVProductLineFeatureTree::platformStack::noHypervisor;

    #FeatureBinding dependency guestOSPlatformAndroidBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestOSPlatform::android
        to SDVProductLineFeatureTree::platformStack::guestAndroid;
    #FeatureBinding dependency guestOSPlatformNoneBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestOSPlatform::none
        to SDVProductLineFeatureTree::platformStack::noGuestOperatingSystem;

    #FeatureBinding dependency guestMiddlewareAndroidSDVBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestMiddleware::androidSDV
        to SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #FeatureBinding dependency guestMiddlewareNoneBinding
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestMiddleware::none
        to SDVProductLineFeatureTree::platformStack::noGuestMiddleware;

    /*
     * The application-middleware adapter is a derived variation. No
     * configuration selects its variant: exactly one rule must match a valid
     * configuration, and a configuration that matches none or several is
     * rejected. Each rule's premises are one alternative of each source
     * feature. The ten rules and the exclusions of Openpilot, Apollo,
     * AutoE2E and VisionPilot cover all twenty application-middleware pairs,
     * each exactly once.
     */
    #DerivedVariation dependency <'D-ASSET-APPLICATION-MIDDLEWARE-ADAPTER'> applicationMiddlewareAdapterDerivation
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter
        to SDVProductLineFeatureTree::platformStack::vehicleApplication,
           SDVProductLineFeatureTree::platformStack::middleware;

    #DerivationRule dependency autowareEclipseSCORERule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::autowareToSCORE
        to SDVProductLineFeatureTree::platformStack::autoware,
           SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #DerivationRule dependency autowareAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::autowareToAAOSSDV
        to SDVProductLineFeatureTree::platformStack::autoware,
           SDVProductLineFeatureTree::platformStack::androidSDV;
    #DerivationRule dependency autowareAUTOSARAdaptiveRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::autowareToAUTOSAR
        to SDVProductLineFeatureTree::platformStack::autoware,
           SDVProductLineFeatureTree::platformStack::autosarAdaptive;
    #DerivationRule dependency openpilotEclipseSCORERule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::openpilotToSCORE
        to SDVProductLineFeatureTree::platformStack::openpilot,
           SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #DerivationRule dependency apolloEclipseSCORERule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::apolloToSCORE
        to SDVProductLineFeatureTree::platformStack::apollo,
           SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #DerivationRule dependency autoE2EEclipseSCORERule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::autoE2EToSCORE
        to SDVProductLineFeatureTree::platformStack::autoE2E,
           SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #DerivationRule dependency visionPilotEclipseSCORERule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::visionPilotToSCORE
        to SDVProductLineFeatureTree::platformStack::visionPilot,
           SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #DerivationRule dependency autowareNoMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::none
        to SDVProductLineFeatureTree::platformStack::autoware,
           SDVProductLineFeatureTree::platformStack::noMiddleware;
    #DerivationRule dependency openpilotNoMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::none
        to SDVProductLineFeatureTree::platformStack::openpilot,
           SDVProductLineFeatureTree::platformStack::noMiddleware;
    #DerivationRule dependency apolloNoMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::none
        to SDVProductLineFeatureTree::platformStack::apollo,
           SDVProductLineFeatureTree::platformStack::noMiddleware;

    // The cockpit is specific to VisionPilot on AAOS SDV. A general display
    // selection or an Android guest OS alone does not supply this endpoint.
    #DerivedVariation dependency <'D-ASSET-COCKPIT-DISPLAY-ENDPOINT'> cockpitDisplayEndpointDerivation
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint
        to SDVProductLineFeatureTree::platformStack::vehicleApplication,
           SDVProductLineFeatureTree::platformStack::guestMiddleware;
    #DerivationRule dependency autowareGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::autoware,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency autowareNoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::autoware,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;
    #DerivationRule dependency openpilotGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::openpilot,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency openpilotNoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::openpilot,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;
    #DerivationRule dependency apolloGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::apollo,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency apolloNoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::apollo,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;
    #DerivationRule dependency autoE2EGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::autoE2E,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency autoE2ENoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::autoE2E,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;
    #DerivationRule dependency visionPilotGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::visionPilotAAOS
        to SDVProductLineFeatureTree::platformStack::visionPilot,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency visionPilotNoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::none
        to SDVProductLineFeatureTree::platformStack::visionPilot,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;

    // Delivery to the guest needs S-CORE and AAOS SDV. The subject of a
    // requirement determines which application owes that delivery.
    #DerivedVariation dependency <'D-ASSET-GUEST-DELIVERY-ENDPOINT'> guestDeliveryEndpointDerivation
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint
        to SDVProductLineFeatureTree::platformStack::middleware,
           SDVProductLineFeatureTree::platformStack::guestMiddleware;
    #DerivationRule dependency eclipseSCOREGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::scoreToAAOS
        to SDVProductLineFeatureTree::platformStack::eclipseSCORE,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency eclipseSCORENoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::none
        to SDVProductLineFeatureTree::platformStack::eclipseSCORE,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;
    #DerivationRule dependency androidSDVGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::none
        to SDVProductLineFeatureTree::platformStack::androidSDV,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency androidSDVNoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::none
        to SDVProductLineFeatureTree::platformStack::androidSDV,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;
    #DerivationRule dependency autosarAdaptiveGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::none
        to SDVProductLineFeatureTree::platformStack::autosarAdaptive,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency autosarAdaptiveNoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::none
        to SDVProductLineFeatureTree::platformStack::autosarAdaptive,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;
    #DerivationRule dependency noMiddlewareGuestAndroidSDVRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::none
        to SDVProductLineFeatureTree::platformStack::noMiddleware,
           SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivationRule dependency noMiddlewareNoGuestMiddlewareRule
        from DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::none
        to SDVProductLineFeatureTree::platformStack::noMiddleware,
           SDVProductLineFeatureTree::platformStack::noGuestMiddleware;

    // A requirement inherits its subject's selection. An extra link adds
    // only the transport or guest that the subject does not supply.
    #FeatureBinding dependency closedLoopDrivingSubjectBinding
        from DE4SDV_ClosedLoopDrivingSystem::candidateDrivingSystem
        to SDVProductLineFeatureTree::platformStack::autoE2E;
    #FeatureBinding dependency closedLoopTransportBinding
        from DE4SDV_ClosedLoopDrivingNeedsRequirements::reqPlansAndCommandsOverSCORE
        to SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #DerivedVariantBinding dependency closedLoopSoftwareBinding
        from DE4SDV_ClosedLoopDrivingPhysicalSoftwareRealization::ClosedLoopDrivingSoftwareRealization
        to DE4SDV_SDVPlatformStack::SDVPlatformStack::applicationMiddlewareAdapter::autoE2EToSCORE;
    #FeatureBinding dependency driverAssistanceSubjectBinding
        from DE4SDV_DriverAssistanceSystem::candidateDriverAssistanceSystem
        to SDVProductLineFeatureTree::platformStack::visionPilot;
    #FeatureBinding dependency oddMonitoringSubjectBinding
        from DE4SDV_ODDMonitoringSystem::oddComplianceMonitorSystem
        to SDVProductLineFeatureTree::platformStack::visionPilot;
    /* The VisionPilot display uses the AAOS SDV guest middleware. Its ten
     * requirements follow the display. The general HMI capability remains
     * common. */
    #DerivedVariantBinding dependency cockpitDisplaySubjectBinding
        from DE4SDV_HmiDisplaySystem::hmiDisplaySystem
        to DE4SDV_SDVPlatformStack::SDVPlatformStack::cockpitDisplayEndpoint::visionPilotAAOS;
    #FeatureBinding dependency drivingCommandTransportBinding
        from DE4SDV_DriverAssistanceNeedsRequirements::reqDrivingCommandOverSCORE
        to SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #FeatureBinding dependency drivingCommandDetectionBinding
        from DE4SDV_DriverAssistanceNeedsRequirements::reqDetectableDrivingCommand
        to SDVProductLineFeatureTree::platformStack::eclipseSCORE;
    #DerivedVariantBinding dependency warningDeadlineBinding
        from DE4SDV_DriverAssistanceNeedsRequirements::reqWarningRequestBeforeEmergencyBraking
        to DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::scoreToAAOS;
    #DerivedVariantBinding dependency warningTransportBinding
        from DE4SDV_DriverAssistanceNeedsRequirements::reqWarningRequestOverSCORE
        to DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::scoreToAAOS;
    #FeatureBinding dependency warningRequestBinding
        from DE4SDV_DriverAssistanceNeedsRequirements::reqWithholdWarningRequest
        to SDVProductLineFeatureTree::platformStack::guestAndroidSDV;
    #DerivedVariantBinding dependency oddTransportBinding
        from DE4SDV_ODDMonitoringNeedsRequirements::reqExchangeODDMonitorOutputsOverEclipseSCORE
        to DE4SDV_SDVPlatformStack::SDVPlatformStack::guestDeliveryEndpoint::scoreToAAOS;

    /*
     * Correspondences to the governed product-line scope, the admission
     * authority, each naming a governed element a feature restates. They
     * replace the PLE-S catalogue correspondence, feature by feature; a
     * feature without one has no governed-scope element of its own. The
     * classification (admitted alternative, common, reference-only, deferred,
     * excluded) is read from the governed scope, never from these
     * dependencies. A derived realization of an admitted alternative
     * corresponds to that alternative.
     *
     * Admission reads them as the PLE-S record did, the reading that
     * reproduced its retained verdicts. A valid configuration is admitted
     * when all of these hold:
     *   - Every selected choice and leaf corresponds to an admitted
     *     alternative or to common content. One that corresponds only to
     *     reference-only, deferred or excluded content, or to nothing,
     *     blocks.
     *   - A grouping feature carries no admission. The correspondence of a
     *     group feature (vehicleApplication, perceptionSensors) classifies
     *     its variation point: it is a note and never blocks.
     *   - The selections realize exactly one admitted alternative and select
     *     every derived realization of it. A choice that corresponds to two
     *     alternatives is read by intersection (ADR 0023, decision 4): the
     *     selections realize the one alternative that all their choices with
     *     an alternative correspondence have in common.
     *   - Every common asset that features represent is represented by all
     *     of them. A choice is exempt only where the realized alternative
     *     selects another member of its group. No member needs that
     *     exemption: all three run Autoware on Linux on the main side and
     *     select the HMI display. Common content without a feature
     *     (decision 2) is part of every member.
     * So the three governed members, standalone and AAOS-integrated
     * (ADR 0014) and S-CORE-integrated (ADR 0023), are admitted, and the
     * reference examples are not.
     */
    dependency vehicleApplicationCorrespondsToDrivingStackVariability
        from SDVProductLineFeatureTree::platformStack::vehicleApplication
        to DE4SDV_AEBSProductLineScope::DeferredVariabilitySet::drivingStackVariability;
    dependency autowareCorrespondsToCommonAutowareApplication
        from SDVProductLineFeatureTree::platformStack::autoware
        to DE4SDV_AEBSProductLineScope::InitialCommonCoreEngineeringContent::autowareApplication;
    dependency openpilotCorrespondsToReferenceOnlyOpenpilot
        from SDVProductLineFeatureTree::platformStack::openpilot
        to DE4SDV_AEBSProductLineScope::ReferenceOnlyAlternativeSet::openpilot;
    dependency autoE2ECorrespondsToDrivingStackVariability
        from SDVProductLineFeatureTree::platformStack::autoE2E
        to DE4SDV_AEBSProductLineScope::DeferredVariabilitySet::drivingStackVariability;
    dependency visionPilotCorrespondsToDrivingStackVariability
        from SDVProductLineFeatureTree::platformStack::visionPilot
        to DE4SDV_AEBSProductLineScope::DeferredVariabilitySet::drivingStackVariability;
    dependency apolloCorrespondsToReferenceOnlyApollo
        from SDVProductLineFeatureTree::platformStack::apollo
        to DE4SDV_AEBSProductLineScope::ReferenceOnlyAlternativeSet::apollo;

    dependency eclipseSCORECorrespondsToSCOREIntegrated
        from SDVProductLineFeatureTree::platformStack::eclipseSCORE
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::scoreIntegrated;
    dependency androidSDVCorrespondsToAAOSIntegrated
        from SDVProductLineFeatureTree::platformStack::androidSDV
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::aaosIntegrated;
    dependency autosarAdaptiveCorrespondsToReferenceOnlyAUTOSARAdaptive
        from SDVProductLineFeatureTree::platformStack::autosarAdaptive
        to DE4SDV_AEBSProductLineScope::ReferenceOnlyAlternativeSet::autosarAdaptive;
    dependency noMiddlewareCorrespondsToStandalone
        from SDVProductLineFeatureTree::platformStack::noMiddleware
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::standalone;

    /*
     * Linux corresponds to the common Linux/ROS 2 Autoware runtime only:
     * every governed member runs Autoware on Linux on the main side, so
     * Linux is no derived realization of an alternative. KVM and the guest
     * side carry the split execution-domain topology that both integrated
     * alternatives share (ADR 0023, decision 3): kvm, guestAndroid and
     * guestAndroidSDV correspond to AAOS Integrated and to S-CORE
     * Integrated, one dependency per alternative, and noHypervisor,
     * noGuestOperatingSystem and noGuestMiddleware to standalone. The
     * middleware tells the integrated alternatives apart: androidSDV
     * corresponds to AAOS Integrated, eclipseSCORE to S-CORE Integrated.
     */
    dependency linuxCorrespondsToCommonAutowareRuntime
        from SDVProductLineFeatureTree::platformStack::linux
        to DE4SDV_AEBSProductLineScope::InitialCommonCoreEngineeringContent::linuxROS2AutowareRuntime;
    dependency qnxCorrespondsToReferenceOnlyQNXQVM
        from SDVProductLineFeatureTree::platformStack::qnx
        to DE4SDV_AEBSProductLineScope::ReferenceOnlyAlternativeSet::qnxQVM;

    dependency qvmCorrespondsToReferenceOnlyQNXQVM
        from SDVProductLineFeatureTree::platformStack::qvm
        to DE4SDV_AEBSProductLineScope::ReferenceOnlyAlternativeSet::qnxQVM;
    dependency acrnCorrespondsToReferenceOnlyACRN
        from SDVProductLineFeatureTree::platformStack::acrn
        to DE4SDV_AEBSProductLineScope::ReferenceOnlyAlternativeSet::acrn;
    dependency kvmCorrespondsToAAOSIntegrated
        from SDVProductLineFeatureTree::platformStack::kvm
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::aaosIntegrated;
    dependency kvmCorrespondsToSCOREIntegrated
        from SDVProductLineFeatureTree::platformStack::kvm
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::scoreIntegrated;
    dependency noHypervisorCorrespondsToStandalone
        from SDVProductLineFeatureTree::platformStack::noHypervisor
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::standalone;

    dependency guestAndroidCorrespondsToAAOSIntegrated
        from SDVProductLineFeatureTree::platformStack::guestAndroid
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::aaosIntegrated;
    dependency guestAndroidCorrespondsToSCOREIntegrated
        from SDVProductLineFeatureTree::platformStack::guestAndroid
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::scoreIntegrated;
    dependency noGuestOperatingSystemCorrespondsToStandalone
        from SDVProductLineFeatureTree::platformStack::noGuestOperatingSystem
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::standalone;
    dependency guestAndroidSDVCorrespondsToAAOSIntegrated
        from SDVProductLineFeatureTree::platformStack::guestAndroidSDV
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::aaosIntegrated;
    dependency guestAndroidSDVCorrespondsToSCOREIntegrated
        from SDVProductLineFeatureTree::platformStack::guestAndroidSDV
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::scoreIntegrated;
    dependency noGuestMiddlewareCorrespondsToStandalone
        from SDVProductLineFeatureTree::platformStack::noGuestMiddleware
        to DE4SDV_AEBSProductLineScope::vehiclePlatformIntegrationMode::standalone;

    dependency perceptionSensorsCorrespondToSensingVariability
        from SDVProductLineFeatureTree::sensingBoundary::perceptionSensors
        to DE4SDV_AEBSProductLineScope::DeferredVariabilitySet::sensingVariability;
    dependency lidarCorrespondsToCommonSensingBaseline
        from SDVProductLineFeatureTree::sensingBoundary::lidar
        to DE4SDV_AEBSProductLineScope::InitialCommonCoreEngineeringContent::currentSensingBaseline;
    dependency radarCorrespondsToSensingVariability
        from SDVProductLineFeatureTree::sensingBoundary::radar
        to DE4SDV_AEBSProductLineScope::DeferredVariabilitySet::sensingVariability;
    dependency cameraCorrespondsToCommonSensingBaseline
        from SDVProductLineFeatureTree::sensingBoundary::camera
        to DE4SDV_AEBSProductLineScope::InitialCommonCoreEngineeringContent::currentSensingBaseline;

    dependency pedestrianDetectionCorrespondsToExpandedAEBSCapabilityVariability
        from SDVProductLineFeatureTree::capabilities::pedestrianDetection
        to DE4SDV_AEBSProductLineScope::DeferredVariabilitySet::expandedAEBSCapabilityVariability;
    dependency bicycleDetectionCorrespondsToExpandedAEBSCapabilityVariability
        from SDVProductLineFeatureTree::capabilities::bicycleDetection
        to DE4SDV_AEBSProductLineScope::DeferredVariabilitySet::expandedAEBSCapabilityVariability;
    dependency hmiDisplayCorrespondsToCommonDriverHMIDisplay
        from SDVProductLineFeatureTree::capabilities::hmiDisplay
        to DE4SDV_AEBSProductLineScope::InitialCommonCoreEngineeringContent::driverHMIDisplay;

    comment about SDVProductLineFeatureTree::capabilities::adaptiveCruiseControl,
                  SDVProductLineFeatureTree::capabilities::laneKeepAssist
        /* Adaptive cruise control and lane-keep assist have no governed-scope
         * element: they are catalogue feature candidates that no SysML v2 model
         * restates yet. They get no correspondence, so admission reports them
         * as not in the governed scope. */

    comment about SDVProductLineFeatureTree::platformStack::android
        /* Android HLOS on the main side has no governed-scope element: no
         * governed member runs its vehicle application on Android, because
         * the AAOS-integrated alternative runs Android in the guest
         * (guestAndroid). It gets no correspondence, so admission reports it
         * as not in the governed scope. */

    comment about SDVProductLineFeatureTree::capabilities::hmiDisplay
        /* The HMI display is common content of every member since ADR 0026
         * (2026-11-13). Every member configuration selects it, and it
         * corresponds to the common content driverHMIDisplay, so a
         * configuration without it is not admitted. It stays an optional
         * feature so that configurations which are not members can leave it
         * out (decision 6), and it binds during Development (decision 4).
         * Its place derives from the integration mode: the AAOS SDV guest of
         * an integrated member, and a Linux-side display on the standalone
         * member, which does not exist yet.
         * The VisionPilot display does not resolve the common selection.
         * Its binding depends on the application and guest middleware.
         * A standalone member still needs its own display realization.
         * Removed rule C010: the display required the AAOS SDV guest
         * (guestAndroidSDV). ADR 0026 removed it (decision 3), because the
         * standalone member has its display on the Linux side and no guest;
         * its ID is not re-used. */

    /*
     * Dropped rules. Their rationale stays here; C002's allowed list stays
     * under the complement check with C001 and C003.
     */
    comment about SDVProductLineFeatureTree::platformStack::androidSDV
        /* Dropped rule C002: the AAOS SDV partner of the vehicle application
         * runs in the guest (C009), on the Android of the guest (C008), so it
         * puts no condition on the operating system of the main side.
         * Allowed operating systems: linux, android, qnx.
         * The list covers every main-side operating-system option, so the
         * rule never fires in any structurally valid selection, and Android
         * SDV owns no exclusion of an operating system. The complement check
         * reads this list, so a new main-side operating-system option fails
         * CI until C002 is re-assessed. */

    comment about SDVProductLineFeatureTree::capabilities::pedestrianDetection
        /* Dropped rule C006: pedestrian detection requires the vehicle-target
         * AEBS. Its target is common content, which every member has and which
         * is no feature, so the rule never fires in any structurally valid
         * selection. */
}

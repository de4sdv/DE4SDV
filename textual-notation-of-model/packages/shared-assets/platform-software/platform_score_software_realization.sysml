// Living Level 2 Eclipse S-CORE two-domain physical software realization (ADR 0025, ADR 0029, ADR 0030).
// Refactor-equivalence provenance: consolidated from INC-MW-011 (BL-MW-011-P12,
// PR #462) anchored at baseline/pre-mbple-consolidation-2026-12 and
// configuration-management/baselines/bl-mw-011-p12.md. Retained verdicts stay
// bound to executed pre-refactor commits; no fresh runtime execution is claimed.

package DE4SDV_PlatformSCOREPhysicalSoftwareRealization {
  private import DE4SDV_MethodProcess::SystemToSoftwareSignalMappingCandidate;
  private import DE4SDV_MethodProcess::LogicalToSoftwareSignalMappingRecord;
  private import DE4SDV_MethodProcess::SignalMappingDisposition;
  private import DE4SDV_TraceVocabulary::PhysicalSoftwareRealization;
  private import DE4SDV_SDVPlatformStack::*;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::SDVCoreBoundary;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::SDVGatewayOnIVIBoundary;
  private import DE4SDV_AAOSSDVMiddlewareBoundary::DataTunnelPort;
  private import DE4SDV_VehicleBaseServicesSystem::*;
  private import DE4SDV_PlatformSoftwareOperationalContext::AEBSSignalFrame;
  private import DE4SDV_PlatformSoftwareNeedsRequirements::*;
  private import DE4SDV_PlatformSoftwareLogicalArchitecture::*;
  private import DE4SDV_PlatformAAOSSDVPhysicalSoftwareRealization::VelocityReportPublication;
  private import DE4SDV_PlatformAAOSSDVPhysicalSoftwareRealization::DE4SDVReferenceVehicleSpeedPayload;
  private import DE4SDV_PlatformAAOSSDVPhysicalSoftwareRealization::COVESAVehicleSpeedSemanticSource;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::VelocityReportSubscription;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::DiagnosticPublication;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::VehicleTargetAEBSPhysicalSoftwareBoundary;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::PartialLogicalToPhysicalSoftwareRealization;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  port def ReferenceVehicleSpeedEventOut {
    doc /* Offers finite reference vehicle speed samples over S-CORE mw::com. */
    out item speedSample : DE4SDVReferenceVehicleSpeedPayload;
  }

  port def ReferenceVehicleSpeedEventIn {
    doc /* Receives reference vehicle speed samples over S-CORE mw::com. */
    in item speedSample : DE4SDVReferenceVehicleSpeedPayload;
  }

  port def AEBSSignalFrameOut {
    doc /* Sends opaque AEBS signal frames unchanged along the one-way HMI path. */
    out item aebsSignalFrame : AEBSSignalFrame;
  }

  port def AEBSSignalFrameIn {
    doc /* Receives opaque AEBS signal frames unchanged along the one-way HMI path. */
    in item aebsSignalFrame : AEBSSignalFrame;
  }

  #PhysicalSoftwareRealization part def SCOREIntegrationSoftwareRealization :> VehicleBaseServicesSystem {
    doc /*
     * Eclipse S-CORE two-domain middleware integration software realization.
     * S-CORE mw::com runs on the Linux host while SOME/IP crosses to the SDV
     * Core VM and Data Tunnel reaches the IVI frame relay (ADR 0025).
     * Shared stack layers are referenced and bound by the enclosing product.
     */

    ref #PhysicalSoftwareRealization part adapter : AutowareToSCOREAdapter {
      doc /*
       * Host adapter process translating finite VSS Vehicle.Speed to Autoware
       * VelocityReport and bridging AEBS signal frames to S-CORE mw::com.
       * Links aborts_upon_exception per REQ-MW-018 and discards pre-subscribe
       * LoLa samples per REQ-MW-013 and GAP-MW-039. Stamps VelocityReport
       * from RCL_SYSTEM_TIME and starts without ROS 2 parameter services or
       * /rosout. Fault-injection interface for REQ-MW-018: SIGRTMIN+1 throws
       * inside librclcpp.so via get_parameter with an undeclared name,
       * SIGRTMIN+2 throws in adapter code, and SIGRTMIN+3 throws
       * std::vector::at inside libstdc++.
       */
      port referenceSpeedIn : ReferenceVehicleSpeedEventIn {
        doc /* S-CORE mw::com proxy port for reference vehicle speed. */
      }
      port middlewareVelocityStatusOut : VelocityReportPublication {
        doc /* ROS 2 VelocityReport publication on /de4sdv/middleware/velocity_status. */
      }
      port aebsSignalFrameIn : AEBSSignalFrameIn {
        doc /* Host loopback stream receiving AEBS frames from the frame assembler. */
      }
      port aebsSignalFrameOut : AEBSSignalFrameOut {
        doc /* S-CORE mw::com event offering opaque PreSerializedData frames. */
      }
    }

    part healthProxyNode {
      doc /*
       * Host ROS 2 health observer publishing STALE after 5 s of silence and
       * OK on the next finite sample on /de4sdv/middleware/velocity_status_health.
       */
      port middlewareVelocityStatusIn : VelocityReportSubscription {
        doc /* Subscribes to /de4sdv/middleware/velocity_status. */
      }
      port middlewareVelocityStatusHealthOut : DiagnosticPublication {
        doc /* Publishes DiagnosticArray health status for the speed path. */
      }
    }

    part iviFrameRelay {
      doc /*
       * IVI VM native init service (de4sdv_ivi_frame_relay.rc) subscribing to
       * the Data Tunnel frame topic through SDV Gateway on IVI and serving
       * local ingress loopback 127.0.0.1:4731. Sets frame-server host
       * 127.0.0.1 and triggers oneshot ingress startup via property 0 then 1
       * until its first client connects. Discards frames produced before the
       * active subscription phase per relaySubscriptionPhaseDiscardRule.
       */
      port frameTopicIn : DataTunnelPort {
        doc /* Data Tunnel subscription port carrying wrapped AEBS frames. */
      }
      port aebsSignalFrameOut : AEBSSignalFrameOut {
        doc /* IVI loopback stream serving the unchanged visualization ingress. */
      }
    }

    ref #PhysicalSoftwareRealization part scoreServices : EclipseSCORE {
      doc /*
       * Host Eclipse S-CORE service group: Launch Manager supervising host
       * processes plus the gatewayd and someipd SOME/IP bridge pair.
       */
      part launchManager {
        doc /* S-CORE Launch Manager supervising adapter, gatewayd, and someipd. */
      }
      part gatewayd {
        doc /* Bridges host S-CORE mw::com frame events to someipd over IPC. */
        port aebsSignalFrameIn : AEBSSignalFrameIn {
          doc /* Subscribes to the adapter S-CORE frame event. */
        }
        port aebsSignalFrameOut : AEBSSignalFrameOut {
          doc /* Forwards length-delimited frames to someipd over gateway IPC. */
        }
      }
      part someipd {
        doc /*
         * Offers one-way reliable SOME/IP frame events across the hypervisor
         * to the SDV Core VM with no inbound guest application endpoint.
         */
        port aebsSignalFrameIn : AEBSSignalFrameIn {
          doc /* Receives bridged frames from gatewayd over gateway IPC. */
        }
        port aebsSignalFrameOut : AEBSSignalFrameOut {
          doc /* Sends reliable SOME/IP frame events to the SDV Core VM. */
        }
      }
    }

    ref part sdvCore : SDVCoreBoundary {
      doc /*
       * Referenced SDV Core guest boundary terminating SOME/IP in its broker
       * and publishing wrapped frames onto Data Tunnel (ADR 0025).
       */
    }

    ref part sdvGateway : SDVGatewayOnIVIBoundary {
      doc /* Referenced SDV Gateway on IVI delivering Data Tunnel frames to the relay. */
    }

    connection speedTopicToHealthProxy
      connect adapter.middlewareVelocityStatusOut to healthProxyNode.middlewareVelocityStatusIn;
    connection frameEventOverSCORECommunication
      connect adapter.aebsSignalFrameOut to scoreServices.gatewayd.aebsSignalFrameIn;
    connection frameEventOverGatewayIPC
      connect scoreServices.gatewayd.aebsSignalFrameOut to scoreServices.someipd.aebsSignalFrameIn;
    connection frameEventOverSOMEIPAcrossHypervisor
      connect scoreServices.someipd.aebsSignalFrameOut to sdvCore.someIp.someIpPort;
    connection frameTopicPublishedByBroker
      connect sdvCore.someIp.topicPublishOut to sdvCore.dataTunnel.topicPublishPort;
    connection frameTopicOverDataTunnelAcrossVMs
      connect sdvCore.dataTunnel.topicSubscribePort to sdvGateway.dataTunnelPort;
    connection frameTopicThroughSDVGatewayToRelay
      connect sdvGateway.clientPort to iviFrameRelay.frameTopicIn;
  }

  part def SCORETwoDomainPhysicalSystem {
    doc /*
     * Two-domain physical software context combining the Linux host, the SDV
     * Core VM, the IVI VM, and the S-CORE integration software realization.
     * Bindings ensure one owner per shared platform layer.
     */

    part linuxHost {
      doc /*
       * Linux host domain with KVM hypervisor, Eclipse S-CORE services, the
       * adapter, speed provider, frame assembler, and isolated AEBS stack.
       */
      part os : LinuxPlatform;
      part hypervisor : KVMHypervisor;
      part scoreServices : EclipseSCORE {
        doc /* Owned Eclipse S-CORE middleware role on the Linux host. */
      }
      part adapter : AutowareToSCOREAdapter {
        doc /* Owned Autoware-to-S-CORE adapter role on the Linux host. */
      }

      part vehicleSpeedProvider {
        doc /* External S-CORE speed provider outside the integration layer. */
        ref part vssVehicleSpeedSource : COVESAVehicleSpeedSemanticSource;
        port referenceSpeedOut : ReferenceVehicleSpeedEventOut;
      }
      part aebsSignalFrameAssembler {
        doc /* Host frame assembler serving AEBS signal frames on loopback port 4721. */
        port aebsSignalFrameOut : AEBSSignalFrameOut;
      }
      part velocityConverter {
        doc /* Autoware vehicle velocity converter consuming /de4sdv/middleware/velocity_status. */
        port velocityIn : VelocityReportSubscription;
      }
      part aebsStack : VehicleTargetAEBSPhysicalSoftwareBoundary {
        doc /*
         * Autoware-based AEBS stack on the host. Its AEB velocity input stays
         * separate from the middleware speed path (REQ-MW-020, GAP-MW-033).
         */
      }
    }

    part sdvCoreGuest {
      doc /* Headless SDV Core VM under KVM hosting the AAOS SDV SOME/IP broker. */
      part os : AndroidHLOS;
      part sdvMiddleware : AndroidSDVMiddleware;
    }

    part hmiGuest {
      doc /* Display-capable IVI VM under KVM hosting SDV Gateway and HMI ingress. */
      part os : AndroidHLOS;
      part sdvMiddleware : AndroidSDVMiddleware;
      part sdvGateway : SDVGatewayOnIVIBoundary {
        doc /* Owned SDV Gateway on IVI inside the display guest VM. */
      }

      part hmiApplication {
        doc /* Read-only HMI display consuming frames from local IVI relay loopback. */
        port aebsSignalFrameIn : AEBSSignalFrameIn {
          doc /* Visualization ingress listening on IVI loopback port 4731. */
        }
      }
    }

    part integrationLayer : SCOREIntegrationSoftwareRealization;
    binding scoreServicesBoundToLinuxHost
      bind integrationLayer.scoreServices = linuxHost.scoreServices;
    binding adapterBoundToLinuxHost
      bind integrationLayer.adapter = linuxHost.adapter;
    binding sdvCoreBoundToSDVCoreVM
      bind integrationLayer.sdvCore = sdvCoreGuest.sdvMiddleware;
    binding platformSoftwareBoundToSDVCoreVM
      bind integrationLayer.sdvCore.platformSoftware = sdvCoreGuest.os;
    binding sdvGatewayBoundToIVIVM
      bind integrationLayer.sdvGateway = hmiGuest.sdvGateway;

    interface sdvCoreGuestUnderKVM : OSHypervisorInterface
      connect sdvCoreGuest.os.hypervisorPort to linuxHost.hypervisor.guestPort;
    interface hmiGuestUnderKVM : OSHypervisorInterface
      connect hmiGuest.os.hypervisorPort to linuxHost.hypervisor.guestPort;

    connection referenceSpeedOverSCORECommunication
      connect linuxHost.vehicleSpeedProvider.referenceSpeedOut to integrationLayer.adapter.referenceSpeedIn;
    connection framesFromAssemblerOverHostLoopback
      connect linuxHost.aebsSignalFrameAssembler.aebsSignalFrameOut to integrationLayer.adapter.aebsSignalFrameIn;
    connection speedTopicToVelocityConverter
      connect integrationLayer.adapter.middlewareVelocityStatusOut to linuxHost.velocityConverter.velocityIn;
    connection framesToHMIOverGuestLoopback
      connect integrationLayer.iviFrameRelay.aebsSignalFrameOut to hmiGuest.hmiApplication.aebsSignalFrameIn;
  }

  part scoreTwoDomainPhysicalSystem : SCORETwoDomainPhysicalSystem {
    doc /* Reference usage of SCORETwoDomainPhysicalSystem for views and traces. */
  }

  // Logical-to-physical allocations from VehicleBaseServicesLogicalSystem.

  allocation signalTranslatorToAdapter
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::signalTranslator
    to scoreTwoDomainPhysicalSystem::integrationLayer::adapter;
  allocation healthProxyToHealthProxyNode : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::healthProxy
    to scoreTwoDomainPhysicalSystem::integrationLayer::healthProxyNode;
  allocation lifecycleBridgeToLaunchManager : PartialLogicalToPhysicalSoftwareRealization
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::lifecycleBridge
    to scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::launchManager;
  allocation hmiFrameRelayToAdapter
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::hmiFrameRelay
    to scoreTwoDomainPhysicalSystem::integrationLayer::adapter;
  allocation hmiFrameRelayToGatewayd
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::hmiFrameRelay
    to scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::gatewayd;
  allocation hmiFrameRelayToSomeipd
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::hmiFrameRelay
    to scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::someipd;
  allocation hmiFrameRelayToIviFrameRelay
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::hmiFrameRelay
    to scoreTwoDomainPhysicalSystem::integrationLayer::iviFrameRelay;

  // System-to-software signal mappings (REQ-MW-010, REQ-MW-012, REQ-MW-014..016, REQ-MW-019).

  allocation vehicleSpeedSignalMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::signalTranslator
    to scoreTwoDomainPhysicalSystem::integrationLayer::adapter::referenceSpeedIn {
    item <'MAP-MW-SCORE-VEHICLE-SPEED'> vehicleSpeedMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Maps VSS Vehicle.Speed from S-CORE mw::com through the adapter to
       * Autoware VelocityReport on /de4sdv/middleware/velocity_status.
       */
      attribute :>> semanticSource = "COVESA VSS Vehicle.Speed (km/h); speed_kmh : Vehicle_Speed";
      attribute :>> softwareContractArtifact = "in: S-CORE mw::com configuration; out: ROS 2 topic /de4sdv/middleware/velocity_status";
      attribute :>> softwareContractMessage = "in: reference vehicle-speed mw::com event; out: autoware_vehicle_msgs/msg/VelocityReport";
      attribute :>> softwareContractField = "in: speed_kmh; out: longitudinal_velocity";
      attribute :>> dataTypeAndUnit = "in: speed_kmh : Vehicle_Speed, km/h; out: longitudinal_velocity, float32, m/s";
      attribute :>> timingQualityAndState = "one VelocityReport per finite sample; non-finite and out-of-range withheld (REQ-MW-011); at-most-once delivery with pre-subscribe discard (REQ-MW-013, GAP-MW-039)";
      attribute :>> transformationRule = "longitudinal_velocity = speed_kmh / 3.6 as float32 (REQ-MW-010)";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "re-verify REQ-MW-010, REQ-MW-011, and REQ-MW-013 on target ROS 2 host environment";
      attribute :>> evidenceOrGap = "no runtime evidence of record yet; open GAP-MW-033, GAP-MW-039, GAP-MW-043, GAP-MW-044";
    }
  }

  allocation velocityStatusHealthSignalMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::healthProxy
    to scoreTwoDomainPhysicalSystem::integrationLayer::healthProxyNode::middlewareVelocityStatusHealthOut {
    item <'MAP-MW-SCORE-VELOCITY-STATUS-HEALTH'> velocityStatusHealthMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Maps speed freshness monitoring from the health proxy node to ROS 2
       * DiagnosticArray messages on /de4sdv/middleware/velocity_status_health.
       */
      attribute :>> semanticSource = "forwarded speed-path health diagnostic (DiagnosticArray STALE or OK); diagnostic status, not a VSS vehicle signal";
      attribute :>> softwareContractArtifact = "ROS 2 topic /de4sdv/middleware/velocity_status_health";
      attribute :>> softwareContractMessage = "diagnostic_msgs/msg/DiagnosticArray";
      attribute :>> softwareContractField = "status[].level (exact); status name and hardware_id (candidate)";
      attribute :>> dataTypeAndUnit = "byte level: STALE or OK; no unit";
      attribute :>> timingQualityAndState = "1 s watchdog; STALE after 5 s without finite sample, OK on next finite sample (REQ-MW-012)";
      attribute :>> transformationRule = "sample age > 5 s emits STALE; next finite sample emits OK";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "pin status name and hardware_id and re-verify REQ-MW-012";
      attribute :>> evidenceOrGap = "no runtime evidence of record yet; open GAP-MW-034, GAP-MW-044";
    }
  }

  allocation aebsSignalFrameSignalMapping : SystemToSoftwareSignalMappingCandidate
    allocate DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::hmiFrameRelay
    to scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::someipd::aebsSignalFrameOut {
    item <'MAP-MW-SCORE-AEBS-SIGNAL-FRAME'> aebsSignalFrameMappingRecord : LogicalToSoftwareSignalMappingRecord {
      doc /*
       * Maps opaque AEBS signal frames hop by hop from host loopback through
       * S-CORE mw::com, SOME/IP, Data Tunnel, and the IVI relay to HMI ingress.
       */
      attribute :>> semanticSource = "opaque DE4SDV AEBSSignalFrame payload; carries no VSS vehicle signal";
      attribute :>> softwareContractArtifact = "host loopback 127.0.0.1:4721 -> S-CORE mw::com -> gatewayd/someipd SOME/IP -> AAOS SDV broker Data Tunnel -> IVI loopback 127.0.0.1:4731";
      attribute :>> softwareContractMessage = "length-delimited frame <= 2048 bytes; mw::com PreSerializedData<2048>; reliable SOME/IP event; Data Tunnel protobuf bytes wrapper";
      attribute :>> softwareContractField = "opaque frame payload; relay inspects sequence and frame_timestamp_ns only for discard rule";
      attribute :>> dataTypeAndUnit = "length-prefixed opaque frame <= 2048 bytes; no unit";
      attribute :>> timingQualityAndState = "source order (REQ-MW-014, GAP-MW-037); unsubscribed frames discarded within ASM-MW-030 clock bound (REQ-MW-019, GAP-MW-045)";
      attribute :>> transformationRule = "byte-identical pass-through (REQ-MW-015); broker wraps and relay unwraps Data Tunnel bytes container";
      attribute :>> disposition = SignalMappingDisposition::candidate;
      attribute :>> owner = "DE4SDV maintainers";
      attribute :>> nextAction = "close deferred SOME/IP guest evidence, firewall policy, and vsomeip renewal checks (GAP-MW-038, GAP-MW-046, GAP-MW-047)";
      attribute :>> evidenceOrGap = "retained bounded baseline BL-MW-011-P12 (PR #462); open GAP-MW-036..GAP-MW-043, GAP-MW-045..GAP-MW-048";
    }
  }

  dependency adapterProcessTracesToAbortRequirement
    from scoreTwoDomainPhysicalSystem::integrationLayer::adapter
    to DE4SDV_PlatformSoftwareNeedsRequirements::reqTerminateAdapterOnException;

  dependency scoreLayerEnforcesNoEmergencyCommand
    from scoreTwoDomainPhysicalSystem::integrationLayer
    to DE4SDV_PlatformSoftwareNeedsRequirements::reqNoEmergencyCommandOnMiddleware;

  dependency frameAssemblerReusedOnLinuxHost
    from DE4SDV_VehicleBaseServicesSystem::asmFrameAssemblerAndIngressReusedUnchanged
    to scoreTwoDomainPhysicalSystem::linuxHost::aebsSignalFrameAssembler;

  dependency ros2EnvironmentAssumedForAEBSStack
    from DE4SDV_VehicleBaseServicesSystem::asmOneROS2EnvironmentOnHost
    to scoreTwoDomainPhysicalSystem::linuxHost::aebsStack;

  dependency ros2EnvironmentAssumedForVelocityConverter
    from DE4SDV_VehicleBaseServicesSystem::asmOneROS2EnvironmentOnHost
    to scoreTwoDomainPhysicalSystem::linuxHost::velocityConverter;

  dependency ros2EnvironmentAssumedForFrameAssembler
    from DE4SDV_VehicleBaseServicesSystem::asmOneROS2EnvironmentOnHost
    to scoreTwoDomainPhysicalSystem::linuxHost::aebsSignalFrameAssembler;

  dependency aaosSdvPathAssumedForSDVCore
    from DE4SDV_VehicleBaseServicesSystem::asmAAOSSDVPathKeepsOrderAndBytes
    to scoreTwoDomainPhysicalSystem::integrationLayer::sdvCore;

  dependency aaosSdvPathAssumedForSDVGateway
    from DE4SDV_VehicleBaseServicesSystem::asmAAOSSDVPathKeepsOrderAndBytes
    to scoreTwoDomainPhysicalSystem::integrationLayer::sdvGateway;

  dependency hostPortIsolationGapOnLinuxHost
    from DE4SDV_VehicleBaseServicesSystem::gapHostPortIsolationNotAuthored
    to scoreTwoDomainPhysicalSystem::linuxHost;

  dependency referenceStackSkewGapOnSDVCoreVM
    from DE4SDV_VehicleBaseServicesSystem::gapReferenceStackVsomeipSkewUntested
    to scoreTwoDomainPhysicalSystem::sdvCoreGuest;

  dependency brokerRestartGapOnSDVCoreVM
    from DE4SDV_VehicleBaseServicesSystem::gapSOMEIPBrokerAndStackNotRestarted
    to scoreTwoDomainPhysicalSystem::sdvCoreGuest;

  // Operational guard-rail notes attached to the living realization elements.

  comment gatewayStartOrderGuardRail
    about scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::launchManager,
      DE4SDV_PlatformSoftwareNeedsRequirements::reqDiscardFramesWhileHMIUnsubscribed,
      DE4SDV_VehicleBaseServicesSystem::gapLoLaReturnsStoredSamplesOnSubscription,
      DE4SDV_VehicleBaseServicesSystem::gapGatewayFailureStopsAdapterWithNoRestart
  /*
   * Start gatewayd and someipd together before offering host frames; a
   * gateway failure stops the adapter without autonomous restart.
   */

  comment guestStaleFrameDropGuardRail
    about scoreTwoDomainPhysicalSystem::integrationLayer::iviFrameRelay,
      DE4SDV_VehicleBaseServicesSystem::asmFrameAssemblerAndIngressReusedUnchanged,
      DE4SDV_PlatformSoftwareNeedsRequirements::reqDiscardFramesWhileHMIUnsubscribed,
      DE4SDV_VehicleBaseServicesSystem::gapLoLaReturnsStoredSamplesOnSubscription,
      DE4SDV_VehicleBaseServicesSystem::asmHostAndGuestClocksAgree
  /*
   * Guest-side drop guard rail: the IVI relay drops pre-subscription frames
   * using the 20 ms ASM-MW-030 margin and duplicates of served frames, while
   * the reused HMI ingress drops out-of-order frames and frames older than 1 s.
   */

  comment gatewayPairRestartGuardRail
    about scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::launchManager,
      DE4SDV_PlatformSoftwareNeedsRequirements::reqPreserveAEBSSignalProvenance,
      DE4SDV_PlatformSoftwareNeedsRequirements::reqDeliverAEBSSignalsInSourceOrder,
      DE4SDV_VehicleBaseServicesSystem::gapGatewaydOnlyRestartCorruptsPayloads,
      DE4SDV_VehicleBaseServicesSystem::gapSomeipdKeepsLocalOffers
  /*
   * Always restart gatewayd and someipd as a pair so gatewayd-only restart
   * cannot corrupt bridged payloads or leave stale local SOME/IP offers.
   */

  comment relaySubscriptionPhaseDiscardRule
    about scoreTwoDomainPhysicalSystem::integrationLayer::iviFrameRelay,
      DE4SDV_PlatformSoftwareNeedsRequirements::reqDiscardFramesWhileHMIUnsubscribed,
      DE4SDV_PlatformSoftwareNeedsRequirements::reqDeliverAEBSSignalsInSourceOrder,
      DE4SDV_PlatformSoftwareNeedsRequirements::reqPreserveAEBSSignalProvenance,
      DE4SDV_VehicleBaseServicesSystem::gapLoLaReturnsStoredSamplesOnSubscription,
      DE4SDV_VehicleBaseServicesSystem::asmHostAndGuestClocksAgree,
      DE4SDV_VehicleBaseServicesSystem::gapPhaseStartDiscardBand
  /*
   * Discard rule for REQ-MW-019 at the IVI frame relay (ADR 0025). A
   * subscription phase runs while the relay holds a Data Tunnel subscription
   * and the ingress connects to loopback 127.0.0.1:4731. The phase ends on
   * PublicationDestroyed, Disconnected, or a 3 s silence timeout. Outside a
   * phase, the relay drops every frame. Inside a phase, it forwards a frame
   * unchanged only if two checks pass. First, frame_timestamp_ns is not
   * earlier than the IVI VM phase start minus the fixed 20 ms margin of
   * ASM-MW-030. Second, the frame is no copy of the last 40 frames served
   * in this phase, cleared at each phase start. That 40-frame copy window
   * equals 20 adapter frame slots plus 20 gatewayd slots. The relay inspects
   * sequence and frame_timestamp_ns without modifying bytes (REQ-MW-015).
   */

  comment gatewayAbortOnStopAcceptedGuardRail
    about scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::gatewayd,
      scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::launchManager,
      DE4SDV_VehicleBaseServicesSystem::gapLoLaAbortOnSubscribedProxyDestruction
  /*
   * Teardown aborts on active LoLa proxy destruction remain a known upstream
   * constraint until the gateway fix releases.
   */

  comment adapterAbortConditions
    about scoreTwoDomainPhysicalSystem::integrationLayer::adapter,
      scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::launchManager,
      DE4SDV_PlatformSoftwareNeedsRequirements::reqTerminateAdapterOnException,
      DE4SDV_VehicleBaseServicesSystem::asmOneROS2EnvironmentOnHost
  /*
   * Conditions of the one-process adapter (REQ-MW-018). Every host ROS 2
   * process runs in one ROS 2 Humble environment with
   * RMW_IMPLEMENTATION=rmw_cyclonedds_cpp, one ROS_DOMAIN_ID, one
   * CYCLONEDDS_URI, MaxAutoParticipantIndex set to at least 120, and
   * ROS_LOCALHOST_ONLY unset. The adapter starts without ROS 2 parameter
   * services (start_parameter_services set to false) so peers cannot trigger
   * ParameterNotDeclaredException. The REQ-MW-018 test triggers throws via
   * the adapter fault-injection signals (SIGRTMIN+1, SIGRTMIN+2, SIGRTMIN+3).
   */

  // Views and concerns (SAF Physical Domain).

  concern platformSCORELogicalMappingConcern : PhysicalLogicalMappingConcern {
    doc /*
     * Which Eclipse S-CORE host and guest software processes realize the
     * logical platform base-service components?
     */
    subject realization : SCOREIntegrationSoftwareRealization;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformSCORELogicalMappingView : MVD::MatrixView {
    viewpoint selectedSCORELogicalMappingViewpoint : PhysicalLogicalMappingViewpoint {
      frame platformSCORELogicalMappingConcern;
    }
    view :>> rowView {
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::signalTranslator;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::diagnosticProxy;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::lifecycleBridge;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::healthProxy;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::updateCoordinator;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::serviceBindingManager;
      expose DE4SDV_PlatformSoftwareLogicalArchitecture::vehicleBaseServicesLogicalSystem::hmiFrameRelay;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> columnView {
      expose scoreTwoDomainPhysicalSystem::integrationLayer::adapter;
      expose scoreTwoDomainPhysicalSystem::integrationLayer::healthProxyNode;
      expose scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::gatewayd;
      expose scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::someipd;
      expose scoreTwoDomainPhysicalSystem::integrationLayer::iviFrameRelay;
      expose scoreTwoDomainPhysicalSystem::integrationLayer::scoreServices::launchManager;
      attribute :>> includeReferenceElements = true;
      attribute :>> representation = Rep::name;
    }
    view :>> cellView {
      expose DE4SDV_PlatformSCOREPhysicalSoftwareRealization::*;
      attribute :>> direction = SysideViews::MatrixTraceabilityDirection::row2col;
    }
  }

  concern platformSCORELayerExchangeConcern : PhysicalInternalExchangeConcern {
    doc /*
     * Which internal connections link the S-CORE adapter, health proxy,
     * SOME/IP gateway, SDV Core broker, Data Tunnel, and IVI frame relay?
     */
    subject layer : SCOREIntegrationSoftwareRealization;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  view platformSCORELayerExchangeView {
    viewpoint selectedLayerExchangeViewpoint : PhysicalInternalExchangeViewpoint {
      frame platformSCORELayerExchangeConcern;
    }
    expose scoreTwoDomainPhysicalSystem::integrationLayer;
    expose scoreTwoDomainPhysicalSystem::integrationLayer::**;
    filter not (@ SysML::AllocationUsage);
    attribute depth = -1;
    attribute showAnnotationRows = false;
    render asInterconnectionDiagram;
  }
}

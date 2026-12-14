// Living System 2 platform-software and middleware verification cases (VC-MW-001..008,
// VC-MW-011..021), System 2 bench deployments, and retained BL-MW-010-P12 / BL-MW-011-P12
// assurance provenance (ADR 0004, ADR 0029).
// Refactor-equivalence provenance: consolidated from INC-MW-008/010 (BL-MW-010-P12,
// commit b8170f69) and INC-MW-011 (BL-MW-011-P12, PR #462) anchored at tag
// baseline/pre-mbple-consolidation-2026-12 (commit 1ff71fdc) and
// configuration-management/baselines/bl-mw-010-p12.md and bl-mw-011-p12.md.
// Retained verdicts stay bound to executed pre-refactor commits; no fresh execution claimed.
// Strictly isolated in shared-assets/verification/ (System 2): imports System 1 one-way only.

package DE4SDV_PlatformSoftwareVerification {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_AssuranceVocabulary::*;
  private import DE4SDV_ExecutionEnvironments::*;
  private import DE4SDV_MethodViewpoints::VerificationCaseDefinitionConcern;
  private import DE4SDV_MethodViewpoints::VerificationCaseDefinitionViewpoint;
  private import DE4SDV_VehicleBaseServicesSystem::*;
  private import DE4SDV_PlatformSoftwareNeedsRequirements::*;
  private import DE4SDV_PlatformAAOSSDVPhysicalSoftwareRealization::*;
  private import DE4SDV_PlatformSCOREPhysicalSoftwareRealization::*;
  private import DE4SDV_MiddlewareAutowareAAOSSDVConfiguredMember::*;
  private import DE4SDV_MiddlewareAutowareSCOREConfiguredProduct::*;
  private import DE4SDV_AEBSPhysicalSoftwareRealization::VelocityReportSubscription;
  private import DE4SDV_Stakeholders::*;
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import ScalarValues::*;
  private import SAF_Viewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  // Shared System 2 verification vocabulary and verdict mapping.

  enum def MiddlewareScenarioIdentity {
    signalTranslation;
    lifecycleCoordination;
    healthForwarding;
    vehicleStartup;
    updateCoordination;
    faultDetection;
  }

  enum def MiddlewareEvidenceOutcome {
    passBoundedVerification;
    passBoundedValidation;
    failObservedBehavior;
    inconclusiveMissingEvidence;
    blockedTargetRuntime;
    errorEvidence;
  }

  enum def MiddlewareEvidenceDisposition {
    planned;
    observedBounded;
    partial;
    blocked;
    accepted;
    rejected;
  }

  item def RetainedMiddlewareEvidence {
    doc /*
     * Retained evidence metadata binding configuration, environment, contract,
     * raw observation artifact, observer identity, and claim boundary.
     */
    attribute configurationIdentity : String;
    attribute executionEnvironmentIdentity : String;
    attribute contractIdentity : String;
    attribute rawObservationArtifact : String;
    attribute independentObserverIdentity : String;
    attribute disposition : MiddlewareEvidenceDisposition;
    attribute claimBoundary : String;
  }

  item def ReceiptBoundMiddlewareEvidence :> RetainedMiddlewareEvidence {
    doc /*
     * Receipt-bound evidence record adding receipt SHA-256, model revision,
     * and pinned Eclipse S-CORE reference and gateway commits.
     */
    attribute receiptSha256 : String;
    attribute modelRevision : String;
    attribute scoreReferenceIntegrationCommit : String;
    attribute scoreSOMEIPGatewayCommit : String;
  }

  calc def MapEvidenceOutcomeToVerdict {
    in outcome : MiddlewareEvidenceOutcome;
    return verdict : VerdictKind =
      if outcome == MiddlewareEvidenceOutcome::passBoundedVerification? VerdictKind::pass
      else if outcome == MiddlewareEvidenceOutcome::passBoundedValidation? VerdictKind::pass
      else if outcome == MiddlewareEvidenceOutcome::failObservedBehavior? VerdictKind::fail
      else if outcome == MiddlewareEvidenceOutcome::errorEvidence? VerdictKind::error
      else VerdictKind::inconclusive;
  }

  requirement def MiddlewareAcceptanceCriterion :> AcceptanceCriterion {
    doc /* Specialized kernel acceptance-criterion type for platform middleware evidence. */
  }

  item def MiddlewareClaim :> AssuranceClaim {
    doc /* Bounded assurance claim for platform middleware evidence records. */
  }

  item def MiddlewareAssuranceArgument :> AssuranceArgument {
    doc /* Bounded assurance argument linking platform evidence to criteria. */
  }

  item def MiddlewareCounterClaim :> AssuranceCounterClaim {
    doc /* Open counter-claim bounding retained platform middleware evidence. */
  }

  // System 2 AAOS SDV Vehicle.Speed campaign deployment (moved from System 1 per ADR 0004).

  enum def VehicleSpeedCampaignQuality {
    valid;
    invalid;
    stale;
    unavailable;
  }

  item def VehicleSpeedProviderMessage :> DE4SDVReferenceVehicleSpeedPayload {
    doc /* Bounded campaign speed sample carrying quality metadata. */
    attribute quality : VehicleSpeedCampaignQuality;
  }

  port def VehicleSpeedProviderPublication {
    out item speedMessage : VehicleSpeedProviderMessage;
  }

  port def VehicleSpeedProviderSubscription {
    in item speedMessage : VehicleSpeedProviderMessage;
  }

  item def VehicleSpeedCampaignWireEnvelope :> VehicleSpeedProviderMessage {
    doc /* Wire envelope forwarded over private TCP between campaign hosts. */
  }

  port def VehicleSpeedCampaignWirePublication {
    out item envelope : VehicleSpeedCampaignWireEnvelope;
  }

  port def VehicleSpeedCampaignWireSubscription {
    in item envelope : VehicleSpeedCampaignWireEnvelope;
  }

  part def AAOSVehicleSpeedProvider {
    doc /* System 2 Cuttlefish provider stand-in publishing reference speed samples. */
    port speedOut : VehicleSpeedProviderPublication;
  }

  part def AAOSVehicleSpeedObserver {
    doc /* System 2 Cuttlefish observer logging received reference speed samples. */
    port speedIn : VehicleSpeedProviderSubscription;
    port structuredLogcatOut : VehicleSpeedCampaignWirePublication;
  }

  part def AAOSVehicleSpeedServiceBundle {
    doc /* Cuttlefish guest bundle linking provider and observer stand-ins. */
    part provider : AAOSVehicleSpeedProvider;
    part observer : AAOSVehicleSpeedObserver;
    port structuredLogcatOut : VehicleSpeedCampaignWirePublication;
    connection providerToObserver
      connect provider.speedOut to observer.speedIn;
  }

  part def AAOSHostLogcatForwarder {
    doc /* Host forwarder reading structured logcat from Cuttlefish onto TCP. */
    port structuredLogcatIn : VehicleSpeedCampaignWireSubscription;
    port privateTcpOut : VehicleSpeedCampaignWirePublication;
  }

  part def VehicleSpeedPrivateTcpTransport {
    doc /* Private TCP bridge connecting the AAOS VM and the ROS 2 VM. */
    port vmAIn : VehicleSpeedCampaignWireSubscription;
    port vmBOut : VehicleSpeedCampaignWirePublication;
  }

  part def ROS2VehicleSpeedTcpIngress {
    doc /* ROS 2 ingress converting wire envelopes into VelocityReport messages. */
    port privateTcpIn : VehicleSpeedCampaignWireSubscription;
    port velocityReportOut : VelocityReportPublication;
  }

  part def ROS2VelocityReportIndependentObserver {
    doc /* Independent ROS 2 observer recording VelocityReport samples. */
    port velocityReportIn : VelocityReportSubscription;
  }

  part def AutowareVehicleVelocityConsumer {
    doc /* Target Autoware velocity converter observed on the ROS 2 bench VM. */
    port velocityReportIn : VelocityReportSubscription;
  }

  part def AAOSVehicleSpeedCampaignHostVm :> AOSPAAOSBuildRuntimeEnvironment {
    doc /* System 2 AAOS Cuttlefish host VM for the BL-MW-010-P12 campaign. */
    part cuttlefishGuest : AAOSVehicleSpeedServiceBundle;
    part hostForwarder : AAOSHostLogcatForwarder;
  }

  part def ROS2VehicleSpeedCampaignHostVm :> EngineeringExecutionEnvironment {
    doc /* System 2 ROS 2 host VM for the BL-MW-010-P12 campaign. */
    part ros2Ingress : ROS2VehicleSpeedTcpIngress;
    part independentObserver : ROS2VelocityReportIndependentObserver;
    part autowareConsumer : AutowareVehicleVelocityConsumer;
  }

  part def VehicleSpeedCampaignCommunicationDeployment {
    doc /* Two-VM System 2 evidence transport used in BL-MW-010-P12. */
    part vmA : AAOSVehicleSpeedCampaignHostVm;
    part vmB : ROS2VehicleSpeedCampaignHostVm;
    part privateTcpBoundary : VehicleSpeedPrivateTcpTransport;

    connection guestToHostForwarder
      connect vmA.cuttlefishGuest.structuredLogcatOut
      to vmA.hostForwarder.structuredLogcatIn;
    connection hostForwarderToPrivateTcp
      connect vmA.hostForwarder.privateTcpOut to privateTcpBoundary.vmAIn;
    connection privateTcpToRos2Ingress
      connect privateTcpBoundary.vmBOut to vmB.ros2Ingress.privateTcpIn;
    connection ros2IngressToObserver
      connect vmB.ros2Ingress.velocityReportOut
      to vmB.independentObserver.velocityReportIn;
    connection ros2IngressToAutowareConsumer
      connect vmB.ros2Ingress.velocityReportOut
      to vmB.autowareConsumer.velocityReportIn;

    flow guestToHostForwarderPayload
      from vmA.cuttlefishGuest.structuredLogcatOut.envelope
      to vmA.hostForwarder.structuredLogcatIn.envelope;
    flow hostForwarderToPrivateTcpPayload
      from vmA.hostForwarder.privateTcpOut.envelope
      to privateTcpBoundary.vmAIn.envelope;
    flow privateTcpToRos2IngressPayload
      from privateTcpBoundary.vmBOut.envelope
      to vmB.ros2Ingress.privateTcpIn.envelope;
    flow ros2IngressToObserverPayload
      from vmB.ros2Ingress.velocityReportOut.velocityReport
      to vmB.independentObserver.velocityReportIn.velocityReport;
    flow ros2IngressToAutowareConsumerPayload
      from vmB.ros2Ingress.velocityReportOut.velocityReport
      to vmB.autowareConsumer.velocityReportIn.velocityReport;
  }

  part vehicleSpeedCampaignDeployment : VehicleSpeedCampaignCommunicationDeployment {
    doc /* Reference System 2 campaign deployment for BL-MW-010-P12 provenance. */
  }

  // System 2 verification benches and retained BL-MW-010-P12 / BL-MW-011-P12 records.

  part def MiddlewareIntegrationVandVBench {
    doc /*
     * System 2 V&V bench referencing MW-CONFIG-001 and its AAOS SDV software
     * realization alongside the System 2 build and campaign environment.
     */
    ref part system1MemberProduct :> DE4SDV_MiddlewareAutowareAAOSSDVConfiguredMember::configuredMember;
    ref part middlewareBoundary :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem = system1MemberProduct.middlewareBoundary;
    part system2TestEnvironment : AOSPAAOSBuildRuntimeEnvironment;
    attribute scenario : MiddlewareScenarioIdentity;
  }

  part middlewareIntegrationBench : MiddlewareIntegrationVandVBench {
    doc /* Reference System 2 bench for base platform middleware verification. */
    attribute :>> scenario = MiddlewareScenarioIdentity::signalTranslation;
  }

  part def SCOREMiddlewareVerificationBench {
    doc /*
     * System 2 verification bench referencing MW-CONFIG-002 and its Eclipse
     * S-CORE integration layer. Test host identity stays open in GAP-MW-044.
     */
    ref part system1ConfiguredProduct :> DE4SDV_MiddlewareAutowareSCOREConfiguredProduct::configuredProduct;
    ref part integrationLayer :> DE4SDV_VehicleBaseServicesSystem::vehicleBaseServicesSystem = system1ConfiguredProduct.integrationLayer;
  }

  part scoreMiddlewareVerificationBench : SCOREMiddlewareVerificationBench {
    doc /* Reference System 2 bench for Eclipse S-CORE verification cases. */
  }

  item <'GAP-MW-044'> gapSCOREVerificationEnvironmentOpen : IncrementGap {
    doc /*
     * System 2 GCP host identity and per-case bench assignment for Eclipse
     * S-CORE verification remain deferred. Retained BL-MW-011-P12 evidence
     * stays bound to its executed pre-refactor runs.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  item runtimeCampaignEvidence011 : RetainedMiddlewareEvidence {
    doc /* Retained E-MW-011 runtime campaign record (BL-MW-010-P12, commit b8170f69). */
    attribute :>> configurationIdentity = "MW-CONFIG-001";
    attribute :>> executionEnvironmentIdentity = "BL-MW-010-P12 bounded two-VM bench";
    attribute :>> contractIdentity = "de4sdv.reference.vehicle_speed";
    attribute :>> rawObservationArtifact = "implementation/aaos-sdv-reference-interop-bench/evidence/e-mw-011-runtime-campaign.yaml";
    attribute :>> independentObserverIdentity = "ROS2VelocityReportIndependentObserver";
    attribute :>> disposition = MiddlewareEvidenceDisposition::observedBounded;
    attribute :>> claimBoundary = "bounded bench only; bound to commit b8170f69; no production or safety claim";
  }

  item runtimeAdapterPathEvidence012 : RetainedMiddlewareEvidence {
    doc /* Retained E-MW-012 adapter path record (BL-MW-010-P12, commit b8170f69). */
    attribute :>> configurationIdentity = "MW-CONFIG-001";
    attribute :>> executionEnvironmentIdentity = "BL-MW-010-P12 bounded two-VM bench";
    attribute :>> contractIdentity = "de4sdv.reference.vehicle_speed";
    attribute :>> rawObservationArtifact = "implementation/aaos-sdv-reference-interop-bench/evidence/e-mw-012-adapter-path-campaign.yaml";
    attribute :>> independentObserverIdentity = "ROS2VelocityReportIndependentObserver";
    attribute :>> disposition = MiddlewareEvidenceDisposition::observedBounded;
    attribute :>> claimBoundary = "bounded bench only; bound to commit b8170f69; no production or safety claim";
  }

  item runtimeAutowareConsumerEvidence013 : RetainedMiddlewareEvidence {
    doc /* Retained E-MW-013 Autoware consumer record (BL-MW-010-P12, commit b8170f69). */
    attribute :>> configurationIdentity = "MW-CONFIG-001";
    attribute :>> executionEnvironmentIdentity = "BL-MW-010-P12 bounded two-VM bench";
    attribute :>> contractIdentity = "autoware_vehicle_msgs/msg/VelocityReport";
    attribute :>> rawObservationArtifact = "implementation/aaos-sdv-reference-interop-bench/evidence/e-mw-013-autoware-consumer.yaml";
    attribute :>> independentObserverIdentity = "autoware_vehicle_velocity_converter";
    attribute :>> disposition = MiddlewareEvidenceDisposition::observedBounded;
    attribute :>> claimBoundary = "bounded bench only; bound to commit b8170f69; no full-stack or safety claim";
  }

  item runtimeHealthDispositionEvidence014 : RetainedMiddlewareEvidence {
    doc /* Retained E-MW-014 health disposition record (BL-MW-010-P12, commit b8170f69). */
    attribute :>> configurationIdentity = "MW-CONFIG-001";
    attribute :>> executionEnvironmentIdentity = "BL-MW-010-P12 bounded two-VM bench";
    attribute :>> contractIdentity = "/vehicle/status/velocity_status_health";
    attribute :>> rawObservationArtifact = "implementation/aaos-sdv-reference-interop-bench/evidence/e-mw-014-health-disposition.yaml";
    attribute :>> independentObserverIdentity = "ROS2VelocityReportIndependentObserver";
    attribute :>> disposition = MiddlewareEvidenceDisposition::observedBounded;
    attribute :>> claimBoundary = "bounded bench only; bound to commit b8170f69; no safety claim";
  }

  // Retained successor mandate referenced by INC-AEBS-010 visualization until visualization consolidates.
  item successorIncrementDecision010 : IncrementLifecycleDecision {
    doc /*
     * Retained BL-MW-010-P12 successor mandate authorizing read-only AEBS
     * visualization bench work without retroactively altering E-MW-011..014.
     */
  }

  // Verification case definitions: Base platform middleware (VC-MW-001 to VC-MW-008).

  verification def PlatformSignalAccessVerification {
    doc /* Verifies REQ-MW-001 vehicle signal delivery across the middleware boundary. */
    attribute verifiedRequirement : String = "REQ-MW-001";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-001";
    attribute verificationCriteria : String = "Independent observer confirms required vehicle signal semantics and unit conversion.";
    attribute verificationStatus : String = "Retained bounded (BL-MW-010-P12 E-MW-011..013)";
    subject verifiedBench : MiddlewareIntegrationVandVBench;
    objective signalAccessObjective {
      verify reqProvideMiddlewareSignalAccess { subject platformSoftware = verifiedBench.middlewareBoundary; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlatformDiagnosticAccessVerification {
    doc /* Verifies REQ-MW-002 diagnostic status visibility across the platform boundary. */
    attribute verifiedRequirement : String = "REQ-MW-002";
    attribute verificationMethod : String = "inspect";
    attribute verificationScenarios : String = "SC-MW-005";
    attribute verificationCriteria : String = "Diagnostic status interfaces expose observable boundary health state.";
    attribute verificationStatus : String = "Planned (GAP-MW-025)";
    subject verifiedBench : MiddlewareIntegrationVandVBench;
    objective diagnosticAccessObjective {
      verify reqProvideMiddlewareDiagnosticAccess { subject platformSoftware = verifiedBench.middlewareBoundary; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : RetainedMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlatformLifecycleCoordinationVerification {
    doc /* Verifies REQ-MW-003 observable lifecycle transitions at the platform boundary. */
    attribute verifiedRequirement : String = "REQ-MW-003";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-005";
    attribute verificationCriteria : String = "Startup, readiness, degradation, and shutdown transitions are observable.";
    attribute verificationStatus : String = "Deferred beyond BL-MW-010-P12 (GAP-MW-028)";
    subject verifiedBench : MiddlewareIntegrationVandVBench;
    objective lifecycleCoordinationObjective {
      verify reqCoordinateMiddlewareLifecycle { subject platformSoftware = verifiedBench.middlewareBoundary; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlatformHealthMonitoringVerification {
    doc /* Verifies REQ-MW-004 stale and unavailable health reporting on provider loss. */
    attribute verifiedRequirement : String = "REQ-MW-004";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-003";
    attribute verificationCriteria : String = "Missing or stale provider emits observable degraded health indication.";
    attribute verificationStatus : String = "Retained bounded (BL-MW-010-P12 E-MW-014)";
    subject verifiedBench : MiddlewareIntegrationVandVBench;
    objective healthMonitoringObjective {
      verify reqMonitorMiddlewareHealth { subject platformSoftware = verifiedBench.middlewareBoundary; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : RetainedMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlatformUpdateCoordinationVerification {
    doc /* Verifies REQ-MW-005 update coordination without silent interface invalidation. */
    attribute verifiedRequirement : String = "REQ-MW-005";
    attribute verificationMethod : String = "inspect";
    attribute verificationScenarios : String = "SC-MW-005";
    attribute verificationCriteria : String = "Update contracts gate or preserve signal, diagnostic, lifecycle, and health paths.";
    attribute verificationStatus : String = "Deferred beyond BL-MW-010-P12 (GAP-MW-028)";
    subject verifiedBench : MiddlewareIntegrationVandVBench;
    objective updateCoordinationObjective {
      verify reqCoordinateMiddlewareUpdates { subject platformSoftware = verifiedBench.middlewareBoundary; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : RetainedMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlatformSafetyPathIsolationVerification {
    doc /* Verifies REQ-MW-006 containment of non-safety middleware failures. */
    attribute verifiedRequirement : String = "REQ-MW-006";
    attribute verificationMethod : String = "inspect";
    attribute verificationScenarios : String = "SC-MW-002";
    attribute verificationCriteria : String = "Inspection confirms non-safety middleware failures cannot trigger emergency commands.";
    attribute verificationStatus : String = "Open criteria (GAP-MW-029)";
    subject verifiedBench : MiddlewareIntegrationVandVBench;
    objective safetyPathIsolationObjective {
      verify reqIsolateSafetyPath { subject platformSoftware = verifiedBench.middlewareBoundary; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : RetainedMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlatformServiceDiscoveryVerification {
    doc /* Verifies REQ-MW-007 service discovery and binding before data exchange. */
    attribute verifiedRequirement : String = "REQ-MW-007";
    attribute verificationMethod : String = "inspect";
    attribute verificationScenarios : String = "SC-MW-005";
    attribute verificationCriteria : String = "Required services complete discovery and binding before application use.";
    attribute verificationStatus : String = "Planned (GAP-MW-025)";
    subject verifiedBench : MiddlewareIntegrationVandVBench;
    objective serviceDiscoveryObjective {
      verify reqProvideServiceDiscovery { subject platformSoftware = verifiedBench.middlewareBoundary; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : RetainedMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def PlatformServiceAuthenticationVerification {
    doc /* Verifies REQ-MW-008 authentication across the defined trust boundary. */
    attribute verifiedRequirement : String = "REQ-MW-008";
    attribute verificationMethod : String = "inspect";
    attribute verificationScenarios : String = "SC-MW-005";
    attribute verificationCriteria : String = "Service bindings authenticate peers before accepting cross-boundary data.";
    attribute verificationStatus : String = "Deferred (GAP-MW-012)";
    subject verifiedBench : MiddlewareIntegrationVandVBench;
    objective serviceAuthenticationObjective {
      verify reqAuthenticateServiceBinding { subject platformSoftware = verifiedBench.middlewareBoundary; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : RetainedMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : RetainedMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  // Verification case definitions: Eclipse S-CORE two-domain path (VC-MW-011 to VC-MW-021).

  verification def ReferenceVehicleSpeedDeliveryVerification {
    doc /* Verifies REQ-MW-010 finite speed delivery (36/72 km/h -> 10/20 m/s). */
    attribute verifiedRequirement : String = "REQ-MW-010";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-001";
    attribute verificationCriteria : String = "Independent observer records 10 and 20 m/s for 36 and 72 km/h S-CORE samples.";
    attribute verificationStatus : String = "Not started (GAP-MW-044)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective referenceVehicleSpeedDeliveryObjective {
      verify reqDeliverReferenceVehicleSpeed { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def NonFiniteSpeedSampleWithholdingVerification {
    doc /* Verifies REQ-MW-011 withholding of NaN and infinite speed samples. */
    attribute verifiedRequirement : String = "REQ-MW-011";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-001";
    attribute verificationCriteria : String = "NaN and +/-Inf samples emit no VelocityReport while neighboring finite samples arrive.";
    attribute verificationStatus : String = "Not started (GAP-MW-044)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective nonFiniteSpeedSampleWithholdingObjective {
      verify reqWithholdNonFiniteSpeedSample { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def StaleReferenceVehicleSpeedIndicationVerification {
    doc /* Verifies REQ-MW-012 stale (<= 6 s) and restored (<= 2 s) health status. */
    attribute verifiedRequirement : String = "REQ-MW-012";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-003";
    attribute verificationCriteria : String = "STALE appears within 6 s of provider stop and OK within 2 s of resume.";
    attribute verificationStatus : String = "Not started (GAP-MW-044)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective staleReferenceVehicleSpeedIndicationObjective {
      verify reqIndicateStaleReferenceVehicleSpeed { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def AtMostOnceSpeedSampleDeliveryVerification {
    doc /* Verifies REQ-MW-013 at-most-once speed sample delivery across restarts. */
    attribute verifiedRequirement : String = "REQ-MW-013";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-003";
    attribute verificationCriteria : String = "No repeated sample arrives after provider stop or adapter restart.";
    attribute verificationStatus : String = "Not started (GAP-MW-039, GAP-MW-044)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective atMostOnceSpeedSampleDeliveryObjective {
      verify reqDeliverSpeedSampleAtMostOnce { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def AEBSSignalSourceOrderVerification {
    doc /* Verifies REQ-MW-014 ordered AEBS frame delivery with < 500 ms gaps. */
    attribute verifiedRequirement : String = "REQ-MW-014";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-002";
    attribute verificationCriteria : String = "Subscribed HMI receives every AEBS frame in order with gaps under 500 ms.";
    attribute verificationStatus : String = "Bounded HMI frame-path retained (BL-MW-011-P12; GAP-MW-038)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective aebsSignalSourceOrderObjective {
      verify reqDeliverAEBSSignalsInSourceOrder { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def AEBSSignalProvenanceVerification {
    doc /* Verifies REQ-MW-015 byte-identical frame and provenance preservation. */
    attribute verifiedRequirement : String = "REQ-MW-015";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-002";
    attribute verificationCriteria : String = "Guest HMI receives each frame field-by-field identical with source kinds intact.";
    attribute verificationStatus : String = "Bounded HMI frame-path retained (BL-MW-011-P12; GAP-MW-038)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective aebsSignalProvenanceObjective {
      verify reqPreserveAEBSSignalProvenance { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def NoApplicationDataFromHMIGuestVerification {
    doc /* Verifies REQ-MW-016 one-way guest isolation and host DDS port blocking. */
    attribute verifiedRequirement : String = "REQ-MW-016";
    attribute verificationMethod : String = "inspect";
    attribute verificationScenarios : String = "SC-MW-004";
    attribute verificationCriteria : String = "No inbound guest endpoint exists and host DDS ports stay unreachable from guests.";
    attribute verificationStatus : String = "Not started (GAP-MW-044, GAP-MW-046)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective noApplicationDataFromHMIGuestObjective {
      verify reqNoApplicationDataFromHMIGuest { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def NoEmergencyCommandOnMiddlewareVerification {
    doc /* Verifies REQ-MW-017 absence of emergency braking commands in middleware. */
    attribute verifiedRequirement : String = "REQ-MW-017";
    attribute verificationMethod : String = "inspect";
    attribute verificationScenarios : String = "SC-MW-002";
    attribute verificationCriteria : String = "Inspection confirms no S-CORE, gateway, or guest interface carries brake commands.";
    attribute verificationStatus : String = "Not started (GAP-MW-044)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective noEmergencyCommandOnMiddlewareObjective {
      verify reqNoEmergencyCommandOnMiddleware { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def AdapterAbortOnExceptionVerification {
    doc /* Verifies REQ-MW-018 adapter process abort on every thrown exception. */
    attribute verifiedRequirement : String = "REQ-MW-018";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-005";
    attribute verificationCriteria : String = "Exceptions thrown in adapter, rclcpp, or libstdc++ abort the adapter process.";
    attribute verificationStatus : String = "Not started (bench rehearsal only; GAP-MW-044)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective adapterAbortOnExceptionObjective {
      verify reqTerminateAdapterOnException { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def UnsubscribedFrameDiscardVerification {
    doc /* Verifies REQ-MW-019 discard of unsubscribed frames within clock margin. */
    attribute verifiedRequirement : String = "REQ-MW-019";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-004";
    attribute verificationCriteria : String = "HMI receives no frame stamped before subscription start minus ASM-MW-030 margin.";
    attribute verificationStatus : String = "Not started (GAP-MW-044, GAP-MW-045)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective unsubscribedFrameDiscardObjective {
      verify reqDiscardFramesWhileHMIUnsubscribed { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = test; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  verification def NoSpeedSampleToAEBVelocityInputVerification {
    doc /* Verifies REQ-MW-020 separation of S-CORE speed from the AEB velocity topic. */
    attribute verifiedRequirement : String = "REQ-MW-020";
    attribute verificationMethod : String = "inspect";
    attribute verificationScenarios : String = "SC-MW-002";
    attribute verificationCriteria : String = "No element of the middleware integration layer publishes the AEB velocity input.";
    attribute verificationStatus : String = "Not started (GAP-MW-033, GAP-MW-044)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective noSpeedSampleToAEBVelocityInputObjective {
      verify reqNoSpeedSampleToAEBVelocityInput { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = inspect; }
      out item retainedEvidence : ReceiptBoundMiddlewareEvidence;
    }
    action processData {
      @VerificationMethod{ kind = analyze; }
      in item retainedEvidence : ReceiptBoundMiddlewareEvidence = collectData.retainedEvidence;
      out evaluatedOutcome : MiddlewareEvidenceOutcome;
    }
    action evaluateData {
      @VerificationMethod{ kind = analyze; }
      in evaluatedOutcome : MiddlewareEvidenceOutcome = processData.evaluatedOutcome;
      out verdict : VerdictKind = MapEvidenceOutcomeToVerdict(evaluatedOutcome);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }

  // Living verification case usages (19/19 covering REQ-MW-001..008 and REQ-MW-010..020).

  verification <'VC-MW-001'> platformSignalAccessVerification : PlatformSignalAccessVerification {
    doc /* Retained bounded evidence in BL-MW-010-P12 (E-MW-011..013); production provider open. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> middlewareIntegrationBench;
  }

  verification <'VC-MW-002'> platformDiagnosticAccessVerification : PlatformDiagnosticAccessVerification {
    doc /* Planned diagnostic boundary inspection; production contract open in GAP-MW-025. */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> middlewareIntegrationBench;
  }

  verification <'VC-MW-003'> platformLifecycleCoordinationVerification : PlatformLifecycleCoordinationVerification {
    doc /* Deferred full lifecycle transition ordering beyond BL-MW-010-P12 (GAP-MW-028). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> middlewareIntegrationBench;
  }

  verification <'VC-MW-004'> platformHealthMonitoringVerification : PlatformHealthMonitoringVerification {
    doc /* Retained bounded evidence in BL-MW-010-P12 (E-MW-014) for stale and restored health. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> middlewareIntegrationBench;
  }

  verification <'VC-MW-005'> platformUpdateCoordinationVerification : PlatformUpdateCoordinationVerification {
    doc /* Deferred update and OTA contract coordination beyond BL-MW-010-P12 (GAP-MW-028). */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> middlewareIntegrationBench;
  }

  verification <'VC-MW-006'> platformSafetyPathIsolationVerification : PlatformSafetyPathIsolationVerification {
    doc /* Planned inspection; safety-path isolation criteria remain open in GAP-MW-029. */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> middlewareIntegrationBench;
  }

  verification <'VC-MW-007'> platformServiceDiscoveryVerification : PlatformServiceDiscoveryVerification {
    doc /* Planned discovery and binding inspection; production VSIDL open in GAP-MW-025. */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> middlewareIntegrationBench;
  }

  verification <'VC-MW-008'> platformServiceAuthenticationVerification : PlatformServiceAuthenticationVerification {
    doc /* Deferred cross-boundary authentication inspection; trust boundary open in GAP-MW-012. */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> middlewareIntegrationBench;
  }

  verification <'VC-MW-011'> referenceVehicleSpeedDeliveryVerification : ReferenceVehicleSpeedDeliveryVerification {
    doc /* Not started; no runtime evidence of record yet; host bench identity tracked in GAP-MW-044. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-012'> nonFiniteSpeedSampleWithholdingVerification : NonFiniteSpeedSampleWithholdingVerification {
    doc /* Not started; no runtime evidence of record yet; host bench identity tracked in GAP-MW-044. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-013'> staleReferenceVehicleSpeedIndicationVerification : StaleReferenceVehicleSpeedIndicationVerification {
    doc /* Not started; no runtime evidence of record yet; host bench identity tracked in GAP-MW-044. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-014'> atMostOnceSpeedSampleDeliveryVerification : AtMostOnceSpeedSampleDeliveryVerification {
    doc /* Not started; no runtime evidence of record yet; includes adapter restart and GAP-MW-039 check (GAP-MW-044). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-015'> aebsSignalSourceOrderVerification : AEBSSignalSourceOrderVerification {
    doc /* Bounded HMI frame-path demonstration retained in BL-MW-011-P12; formal SOME/IP guest proof open in GAP-MW-038. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-016'> aebsSignalProvenanceVerification : AEBSSignalProvenanceVerification {
    doc /* Bounded HMI frame-path demonstration retained in BL-MW-011-P12; formal SOME/IP guest proof open in GAP-MW-038. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-017'> noApplicationDataFromHMIGuestVerification : NoApplicationDataFromHMIGuestVerification {
    doc /* Not started; requires host firewall and two-VM reachability probes tracked in GAP-MW-046 and GAP-MW-044. */
    @VerificationMethod{ kind = (inspect, test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-018'> noEmergencyCommandOnMiddlewareVerification : NoEmergencyCommandOnMiddlewareVerification {
    doc /* Not started; inspection over S-CORE, gateway, relay, and AEBS wiring stays open in GAP-MW-044. */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-019'> adapterAbortOnExceptionVerification : AdapterAbortOnExceptionVerification {
    doc /* Not started; abort matrix is a bench rehearsal only, not evidence of record (GAP-MW-044). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-020'> unsubscribedFrameDiscardVerification : UnsubscribedFrameDiscardVerification {
    doc /* Not started; no runtime evidence of record yet; subscription-start band open in GAP-MW-045 (GAP-MW-044). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-021'> noSpeedSampleToAEBVelocityInputVerification : NoSpeedSampleToAEBVelocityInputVerification {
    doc /* Not started; member publisher of AEB velocity stays open in GAP-MW-033 (GAP-MW-044). */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  // System 2 verification performer executing all nineteen living verification cases.

  part platformSoftwareVerificationSystem {
    doc /* System 2 performer executing all platform-software verification cases. */
    perform platformSignalAccessVerification;
    perform platformDiagnosticAccessVerification;
    perform platformLifecycleCoordinationVerification;
    perform platformHealthMonitoringVerification;
    perform platformUpdateCoordinationVerification;
    perform platformSafetyPathIsolationVerification;
    perform platformServiceDiscoveryVerification;
    perform platformServiceAuthenticationVerification;
    perform referenceVehicleSpeedDeliveryVerification;
    perform nonFiniteSpeedSampleWithholdingVerification;
    perform staleReferenceVehicleSpeedIndicationVerification;
    perform atMostOnceSpeedSampleDeliveryVerification;
    perform aebsSignalSourceOrderVerification;
    perform aebsSignalProvenanceVerification;
    perform noApplicationDataFromHMIGuestVerification;
    perform noEmergencyCommandOnMiddlewareVerification;
    perform adapterAbortOnExceptionVerification;
    perform unsubscribedFrameDiscardVerification;
    perform noSpeedSampleToAEBVelocityInputVerification;
  }

  dependency environmentGapOnVerificationSystem
    from gapSCOREVerificationEnvironmentOpen to platformSoftwareVerificationSystem;

  // Retained evidence dependencies binding observed verification cases to their artifacts.

  dependency signalAccessEvidenceLink011
    from platformSignalAccessVerification to runtimeCampaignEvidence011;
  dependency signalAccessEvidenceLink012
    from platformSignalAccessVerification to runtimeAdapterPathEvidence012;
  dependency signalAccessEvidenceLink013
    from platformSignalAccessVerification to runtimeAutowareConsumerEvidence013;
  dependency healthMonitoringEvidenceLink014
    from platformHealthMonitoringVerification to runtimeHealthDispositionEvidence014;

  // Verification views and concerns.

  concern platformSoftwareVerificationCasesConcern : VerificationCaseDefinitionConcern {
    doc /*
     * Which System 2 verification cases, methods, criteria, and retained
     * baseline statuses cover the nineteen platform-software requirements?
     */
    subject verifiedSystem : VehicleBaseServicesSystem;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view platformSoftwareVerificationCasesView : TVD::TableView {
    viewpoint selectedVerificationCasesViewpoint : VerificationCaseDefinitionViewpoint {
      frame platformSoftwareVerificationCasesConcern;
    }
    expose platformSignalAccessVerification;
    expose platformDiagnosticAccessVerification;
    expose platformLifecycleCoordinationVerification;
    expose platformHealthMonitoringVerification;
    expose platformUpdateCoordinationVerification;
    expose platformSafetyPathIsolationVerification;
    expose platformServiceDiscoveryVerification;
    expose platformServiceAuthenticationVerification;
    expose referenceVehicleSpeedDeliveryVerification;
    expose nonFiniteSpeedSampleWithholdingVerification;
    expose staleReferenceVehicleSpeedIndicationVerification;
    expose atMostOnceSpeedSampleDeliveryVerification;
    expose aebsSignalSourceOrderVerification;
    expose aebsSignalProvenanceVerification;
    expose noApplicationDataFromHMIGuestVerification;
    expose noEmergencyCommandOnMiddlewareVerification;
    expose adapterAbortOnExceptionVerification;
    expose unsubscribedFrameDiscardVerification;
    expose noSpeedSampleToAEBVelocityInputVerification;
    filter @ SysML::VerificationCaseUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 300;
    view ID :> columnViews {
      attribute :>> featureToRender = CT::declaredShortName;
    }
    view Case :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view Verifies :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verifiedRequirement";
      }
    }
    view Method :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationMethod";
      }
    }
    view Scenarios :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationScenarios";
      }
    }
    view Criteria :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationCriteria";
      }
      attribute :>> columnWidth = 360;
    }
    view Status :> columnViews {
      attribute :>> featureToRender = CT::attributeValue {
        attribute attributeName = "verificationStatus";
      }
    }
  }
}

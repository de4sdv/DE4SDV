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
     * and pinned Eclipse S-CORE reference and gateway commits. Guest runs
     * record both SDV Core and IVI image builds, their shared
     * android17-release revision, and matching boot mode (ADR 0025 decision
     * 8). An UNLOCKED run declares cleartext HTTP/2 in claimBoundary
     * (GAP-MW-038). A missing or partial record yields inconclusive, never
     * pass.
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
    doc /*
     * Test of REQ-MW-010. The vehicle-speed provider publishes finite samples
     * over Eclipse S-CORE communication. An observer independent of the layer
     * subscribes to /de4sdv/middleware/velocity_status at the Autoware vehicle
     * velocity converter. collectData records each provider sample and each
     * message that the observer receives, with the observer identity.
     * processData pairs each sample with its message and compares longitudinal
     * velocity with the criteria values (36 and 72 km/h -> 10 and 20 m/s).
     */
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
    doc /*
     * Test of REQ-MW-011. The vehicle-speed provider publishes finite samples,
     * then NaN, positive-infinity, and negative-infinity samples, then finite
     * samples again. An observer subscribes to the velocity input of the
     * Autoware vehicle velocity converter. collectData records each provider
     * sample and each message at that input. processData checks that no
     * message comes from a non-finite sample and each finite sample arrives.
     */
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
    doc /*
     * Test of REQ-MW-012. The vehicle-speed provider publishes, stops, and
     * publishes again. An observer subscribes to the speed topic and to
     * /de4sdv/middleware/velocity_status_health. collectData records all times
     * on the Linux host clock, including publish time, receipt time, first
     * stale indication, and first restored indication. Each delay starts when
     * the provider publishes its sample. The 5 s threshold and 1 s watchdog of
     * healthProxyNode already reach the stale bound. processData compares both
     * delays with the 6 s stale and 2 s restored criteria bounds.
     */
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
    doc /*
     * Test of REQ-MW-013. It checks both clauses of the success criteria and
     * adds no criterion. The provider publishes distinct samples, stops, and
     * publishes again. While the provider publishes, the run restarts the
     * adapter to expose stored LoLa samples (GAP-MW-039). The run declares an
     * in-flight bound before it starts and measures one-way path latency.
     * collectData records each sample, provider stop and restart, adapter
     * restart, and each delivered message. processData fails the second clause
     * if a message has no prior distinct sample or duplicates one. After stop
     * until resume, only an undelivered sample arriving within the in-flight
     * bound avoids failing the first clause.
     */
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
    doc /*
     * Test of REQ-MW-014. The Autoware-based AEBS stack runs the AEBS event
     * (SC-MW-002) while the HMI application in the IVI VM is subscribed. The
     * event runs near the end of a long session sized by ASM-MW-030 so many
     * SD offer and renewal cycles occur first (GAP-MW-047). Before and after
     * the event, host ss checks on port 4721 verify the adapter is the sole
     * loopback client of the frame assembler (ASM-MW-029). collectData records
     * host produced frames and IVI loopback frames captured on 127.0.0.1:4731
     * independently of relay and ingress logs. It also records relay phase
     * starts and ends, VLAN 2 Data Tunnel and loopback corroboration, relay
     * DATA_LOSS counts, SD captures, and ASM-MW-030 clock controls. Where
     * captures differ from the relay log, processData uses capture times.
     * processData decodes produced frames with the INC-AEBS-010 contract;
     * missing any of MONITORING, WARNING, INTERVENTION, or RELEASED yields
     * inconclusiveMissingEvidence. processData compares completeness, order,
     * sequence gaps, DATA_LOSS, and the 500 ms inter-arrival bound. A
     * layer-caused phase end (timeout, PublicationDestroyed, Disconnected, or
     * relay exit/close) during the event yields failObservedBehavior. A
     * clock-independent delivery failure (layer phase end, DATA_LOSS, or order
     * change) fails the run whatever else holds. Otherwise an ingress
     * disconnect, a second port 4721 client, or failed ASM-MW-030 yields
     * inconclusiveMissingEvidence. A second port 4721 client also records a
     * bench discrepancy before counting any failure against the layer.
     */
    attribute verifiedRequirement : String = "REQ-MW-014";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-002";
    attribute verificationCriteria : String = "Subscribed HMI receives every AEBS frame in order with gaps under 500 ms.";
    attribute verificationStatus : String = "Not started (BL-MW-011-P12 bounded demo retained; GAP-MW-038)";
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
    doc /*
     * Test of REQ-MW-015. The Autoware-based AEBS stack runs an AEBS event
     * (SC-MW-002) while the IVI VM HMI application is subscribed. collectData
     * records produced frames on the Linux host and received frames captured
     * on 127.0.0.1:4731 of the IVI VM independently of relay and ingress logs.
     * processData decodes both lists with the INC-AEBS-010 contract and
     * compares every field and source kind, checking ASM-MW-032 bytes end to
     * end. The case inspects the SDV Core stack configuration for a remote
     * endpoint pinned to 192.168.98.1 or an SD filter to that address. If
     * either exists, the run sends a rogue SD offer of the frame service from
     * the IVI VM during the event. Redirecting the stack off 192.168.98.1 or
     * stopping frames for 500 ms or more yields failObservedBehavior. If
     * neither pin nor filter exists, the record logs the residual under
     * GAP-MW-012. GAP-MW-046 SOME/IP hardening is a design measure only and no
     * pass condition of this case.
     */
    attribute verifiedRequirement : String = "REQ-MW-015";
    attribute verificationMethod : String = "test";
    attribute verificationScenarios : String = "SC-MW-002";
    attribute verificationCriteria : String = "Guest HMI receives each frame field-by-field identical with source kinds intact.";
    attribute verificationStatus : String = "Not started (BL-MW-011-P12 bounded demo retained; GAP-MW-038)";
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
    doc /*
     * Inspection of REQ-MW-016 with a runtime probe for its second finding.
     * First, it inspects the HMI interface definition, S-CORE services,
     * adapter, gatewayd, someipd, healthProxyNode, iviFrameRelay, and DE4SDV
     * guest artifacts (SOME/IP mapping, stack config, and authorization
     * entries). The mapping must map only the frame event, and the guest stack
     * must offer no SOME/IP service. Second, it inspects host ROS 2
     * environments, DDS configurations, and GAP-MW-046 host firewall rules.
     * Those rules drop UDP 30150-30151, UDP 30160-30401, and TCP 4721 outside
     * lo (ROS_DOMAIN_ID 91, MaxAutoParticipantIndex 120). While the layer
     * runs, collectData probes host DDS sockets and TCP listeners (including
     * port 4721) from both the SDV Core VM and IVI VM. Probes run over eth1,
     * buried_eth0, VLANs, and wlan, alongside a positive control socket. It
     * also records
     * GAP-MW-046 SOME/IP hardening (UDP 30490, TCP 30509) as a design measure
     * only, not a pass condition (GAP-MW-012). A reachable layer DDS port
     * yields failObservedBehavior regardless of control or ASM-MW-031. If the
     * positive control fails, an unreachable result shows nothing and yields
     * inconclusiveMissingEvidence. If ASM-MW-031 does not hold, the case shows
     * nothing about non-layer processes. Even when no layer port is reachable,
     * violated ASM-MW-031 yields inconclusiveMissingEvidence. A reachable port
     * 4721 is a finding against ASM-MW-029.
     */
    attribute verifiedRequirement : String = "REQ-MW-016";
    attribute verificationMethod : String = "inspect, test";
    attribute verificationScenarios : String = "SC-MW-004";
    attribute verificationCriteria : String = "No inbound guest endpoint exists and host DDS ports stay unreachable from guests.";
    attribute verificationStatus : String = "Not started (GAP-MW-044, GAP-MW-046)";
    subject verifiedBench : SCOREMiddlewareVerificationBench;
    objective noApplicationDataFromHMIGuestObjective {
      verify reqNoApplicationDataFromHMIGuest { subject platformSoftware = verifiedBench.integrationLayer; }
    }
    action collectData {
      @VerificationMethod{ kind = (inspect, test); }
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
    doc /*
     * Inspection of REQ-MW-017. It inspects the S-CORE service configuration,
     * adapter interfaces, gatewayd, someipd, iviFrameRelay, DE4SDV guest
     * configurations (SOME/IP mapping, stack config, authorization), and the
     * HMI interface definition. It also traces the AEBS emergency intervention
     * command from the AEB node to the vehicle command gate on the Linux host.
     * collectData records each artifact revision, any element carrying the
     * command, and every element on that path. processData compares findings
     * with the criteria.
     */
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
    doc /*
     * Test of REQ-MW-018. The adapter process runs on the Linux host in the
     * ROS 2 environment of adapterAbortConditions without ROS 2 parameter
     * services. The case triggers throws through the adapter fault-injection
     * interface using real-time signals on the member binary and start config.
     * Triggers cover adapter code, librclcpp.so via get_parameter with an
     * undeclared name, and libstdc++. collectData records each trigger and
     * process exit. processData checks that every thrown exception aborts the
     * adapter process.
     */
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
    doc /*
     * Test of REQ-MW-019. It runs four conditions while the AEBS stack emits
     * frames: HMI down, IVI VM reboot, SDV Core death, and gatewayd/someipd
     * pair restart. SDV Core death kills the broker or stack with manual VM
     * reboot (GAP-MW-048); pair restart exercises GAP-MW-039. collectData
     * records produced host frames, stop and new
     * subscription times, ASM-MW-030 clock controls, and IVI loopback frames
     * on 127.0.0.1:4731 independently of relay and ingress logs. It records
     * SDV Core death detection ("Critical agent has died", VmHealth), stale
     * duration, and PublicationDestroyed latency as context with no criterion.
     * When start and end offsets exist without a logged clock step,
     * processData first applies a wider limit. That limit equals 20 ms plus
     * the larger absolute offset plus its uncertainty. A frame stamped earlier
     * than that limit
     * before the new subscription is a clock-independent violation that yields
     * failObservedBehavior whatever else holds. Otherwise, if ASM-MW-030 does
     * not hold, the outcome is inconclusiveMissingEvidence. For IVI reboot,
     * the bench resets the clock and restarts ingress before judging the new
     * phase (GAP-MW-045). collectData still records the first post-reboot
     * phase as data, and claimBoundary marks it outside the judged scope.
     * processData takes the later of relay phase_start and loopback ingress
     * accept, making the check stricter. It runs the same check with VLAN 2
     * Data Tunnel subscription time. If that second check fails while the
     * first check passes, the outcome is inconclusiveMissingEvidence. A pass
     * covers these four conditions only
     * and does not close REQ-MW-019 while GAP-MW-039 remains open.
     */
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
    doc /*
     * Inspection of REQ-MW-020. It inspects the member launch configuration
     * and topic remappings on the Linux host for all publishers of
     * /vehicle/status/velocity_status. collectData records artifact revisions
     * and every publisher with its owner. processData verifies no publisher
     * belongs to the middleware integration layer. The external publisher of
     * that topic stays open under GAP-MW-033.
     */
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
    doc /* Not started. Bench: Linux host only with speed provider, layer host processes, Autoware velocity converter, and an independent observer (GAP-MW-044). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-012'> nonFiniteSpeedSampleWithholdingVerification : NonFiniteSpeedSampleWithholdingVerification {
    doc /* Not started. Bench: Linux host only, as VC-MW-011, with a provider publishing NaN and infinite samples (GAP-MW-044). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-013'> staleReferenceVehicleSpeedIndicationVerification : StaleReferenceVehicleSpeedIndicationVerification {
    doc /* Not started. Bench: Linux host only, as VC-MW-011, with healthProxyNode and a health topic observer (GAP-MW-044). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-014'> atMostOnceSpeedSampleDeliveryVerification : AtMostOnceSpeedSampleDeliveryVerification {
    doc /* Not started. Bench: Linux host only, as VC-MW-011, with adapter restart support for GAP-MW-039 (GAP-MW-044). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-015'> aebsSignalSourceOrderVerification : AEBSSignalSourceOrderVerification {
    doc /* Not started for formal ReceiptBoundMiddlewareEvidence (GAP-MW-038, GAP-MW-044); bounded HMI frame-path demonstration retained in BL-MW-011-P12. Bench: Linux host and AAOS SDV guest under KVM capturing SOME/IP, SD, IVI loopback, and VLAN 2 Data Tunnel. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-016'> aebsSignalProvenanceVerification : AEBSSignalProvenanceVerification {
    doc /* Not started for formal ReceiptBoundMiddlewareEvidence (GAP-MW-038, GAP-MW-044); bounded HMI frame-path demonstration retained in BL-MW-011-P12. Bench: as VC-MW-015 plus rogue SD offer injection from the IVI VM. */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-017'> noApplicationDataFromHMIGuestVerification : NoApplicationDataFromHMIGuestVerification {
    doc /* Not started. Bench: Linux host with the layer running, SDV Core VM and IVI VM probes, and a positive control socket. Needs GAP-MW-046 firewall plus HMI, mw::com, gateway, vsomeip, relay, guest, and ROS 2/DDS configurations (GAP-MW-044). */
    @VerificationMethod{ kind = (inspect, test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-018'> noEmergencyCommandOnMiddlewareVerification : NoEmergencyCommandOnMiddlewareVerification {
    doc /* Not started. Bench: no run. Requires the HMI interface and mw::com, gateway, vsomeip, relay, and DE4SDV guest configurations of VC-MW-017 plus host AEBS wiring (GAP-MW-044). */
    @VerificationMethod{ kind = (inspect, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-019'> adapterAbortOnExceptionVerification : AdapterAbortOnExceptionVerification {
    doc /* Not started; abort matrix is a bench rehearsal only, not evidence of record. Bench: Linux host with adapter in the adapterAbortConditions ROS 2 environment and fault-injection signals (GAP-MW-044). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-020'> unsubscribedFrameDiscardVerification : UnsubscribedFrameDiscardVerification {
    doc /* Not started. Bench: Linux host and AAOS SDV guest as VC-MW-015, supporting HMI stop/start and IVI VM reboot. Also supports SDV Core broker/stack kill with reboot (GAP-MW-048) and gatewayd/someipd pair restart (GAP-MW-044, GAP-MW-045). */
    @VerificationMethod{ kind = (test, analyze); }
    subject verifiedBench :> scoreMiddlewareVerificationBench;
  }

  verification <'VC-MW-021'> noSpeedSampleToAEBVelocityInputVerification : NoSpeedSampleToAEBVelocityInputVerification {
    doc /* Not started. Bench: no run. Requires Linux host launch configuration and remappings; external AEB velocity publisher stays open in GAP-MW-033 (GAP-MW-044). */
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

/*
 * DE4SDV AEBS visualization increment framing model slice.
 *
 * INC-AEBS-010 frames a bounded, stakeholder-visible AEBS threat and
 * intervention visualization on an AAOS SDV display. This slice is a
 * System 2 engineering-and-evidence increment: it consumes System 1 AEBS
 * behavior but is not a product feature, not a production driver-HMI claim,
 * and not an INC-MW-010 add-on.
 *
 * Predecessor relationship: this increment is the separate capability
 * increment mandated by DE4SDV_MiddlewareVerificationEvidence::
 * successorIncrementDecision010. It does not reopen, extend, or retroactively
 * satisfy INC-MW-010 gate 8 or its retained evidence set E-MW-011..E-MW-014.
 */

package DE4SDV_AEBSVisualizationFraming {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_RequirementsKernel::*;
  private import DE4SDV_IncrementWorkflow::IncrementCharter;
  private import DE4SDV_MethodProcess::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_ProductLine::*;
  private import DE4SDV_MiddlewareVerificationEvidence::*;
  private import SAF_Viewpoints::*;
  private import Views::*;

  occurrence def VisualizationIncrement :> EngineeringIncrement;

  occurrence <'INC-AEBS-010'> incAEBS010 : VisualizationIncrement {
    doc /*
     * INC-AEBS-010: AEBS visualization on AAOS SDV. One increment identity
     * spans phases 0 to 10, from framing through verification evidence. This
     * framing slice and the operational context, needs and requirements,
     * architecture, configuration, and verification-evidence slices all belong
     * to this increment.
     */
  }

  requirement visualizationProblemStatement : ProblemStatement {
    doc /*
     * How can DE4SDV demonstrate a bounded, stakeholder-visible AEBS threat
     * and intervention visualization on a real AAOS SDV display? The
     * visualization must consume live native Autoware AEB output and existing
     * DE4SDV AEBS coordination state. It must include explicit source
     * provenance, freshness, invalid-input, and provider-loss behavior. The
     * demonstration must make no production driver-HMI, safety, or compliance
     * claims, and must not alter the closed INC-MW-010 baseline.
     */
    subject increment : VisualizationIncrement;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder maintainer : Maintainer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  item visualizationEngineeringQuestion : IncrementEngineeringQuestion {
    doc /*
     * Can a real pinned Autoware AEBS execution and the existing DE4SDV AEBS
     * coordination state be presented on a display-capable AAOS SDV member?
     * The presentation must be a bounded center-display threat and
     * intervention visualization with honest source provenance and fail-closed
     * degradation behavior.
     */
  }

  item visualizationLifecycleDecision : IncrementLifecycleDecision {
    doc /*
     * Decide whether the visualization increment is framed tightly enough to
     * derive System 2 needs and requirements. The framing must keep
     * architecture, configuration, implementation, and evidence claims out of
     * this slice.
     */
  }

  item visualizationScope : IncrementScope {
    doc /*
     * Scope: increment framing, stakeholder concerns, operational scenarios,
     * product-line classification, stakeholder needs, and System 2
     * requirement candidates for the AEBS visualization test system.
     */
  }

  item visualizationTraceObligations : IncrementCharter {
    doc /*
     * Charter declaration of the increment; traces are the native
     * relationships of this package. The applicable phases cover the
     * increment's framing, operational context, needs and requirements,
     * architecture, configuration, and verification evidence slices. Each
     * later slice belongs to this increment and is not a second increment
     * identity. Owner, expected artifacts and expected review evidence are
     * declarations, not completion or review evidence. The system of interest
     * is the visualization test system: the needs and requirements take it as
     * their subject, the problem statement keeps the increment.
     */
    attribute :>> applicablePhases = (MethodPhase::phase0_incrementFraming, MethodPhase::phase1_concernFraming, MethodPhase::phase2_operationalContext, MethodPhase::phase3_capabilityClassification, MethodPhase::phase4_needs, MethodPhase::phase5_requirements, MethodPhase::phase6_functionalArchitecture, MethodPhase::phase7_logicalArchitecture, MethodPhase::phase8_physicalRealization, MethodPhase::phase9_variabilityConfiguration, MethodPhase::phase10_vvEvidence);
    ref occurrence :>> increment = DE4SDV_AEBSVisualizationFraming::incAEBS010;
    ref part :>> systemOfInterest = DE4SDV_AEBSVisualizationFraming::system2VisualizationInstrument;
    attribute :>> owner = "DE4SDV maintainers";
    attribute :>> expectedArtifacts = ("DE4SDV_AEBSVisualizationFraming", "DE4SDV_AEBSVisualizationOperationalContext", "DE4SDV_AEBSVisualizationNeedsRequirements", "DE4SDV_AEBSVisualizationFunctionalArchitecture", "DE4SDV_AEBSVisualizationLogicalArchitecture", "DE4SDV_AEBSVisualizationPhysicalSoftwareRealization", "DE4SDV_AEBSVisualizationVariabilityConfiguration", "DE4SDV_AEBSVisualizationVerificationEvidence");
    attribute :>> expectedReviewEvidence = ("exact-head licensed SysML validation of the increment model slices", "repository gates check_repo and smoke_test at the reviewed head", "retained verification evidence records of the increment verification cases");
  }

  /* Dependency to the mandated predecessor decision (qualified reference,
   * no restatement of predecessor content). */
  dependency successorMandate
    from incAEBS010 to successorIncrementDecision010;

  dependency framingToProblemStatement
    from visualizationEngineeringQuestion to visualizationProblemStatement;
  dependency scopeToTraceObligations
    from visualizationScope to visualizationTraceObligations;

  part system1ConfiguredAEBSSDVMember : System1SDVProductLine {
    doc /*
     * The configured member product whose live AEBS behavior (native Autoware
     * AEB execution plus DE4SDV AEBS coordination) is observed by the
     * visualization. No member-product behavior is changed by this increment.
     */
  }
  part def AEBSVisualizationTestSystem :> System2EngineeringAndAssuranceSystem {
    doc /*
     * The INC-AEBS-010 system of interest: the System 2 visualization test
     * system that observes System 1 AEBS behavior read-only. The needs
     * N-AEBS-009..013 and the design-input requirements REQ-AEBS-S2-002..021
     * take it as their subject, and the charter references it. Its logical and
     * physical realizations specialize it and contain no System 1 part, so a
     * verification on a configured article counts through that typing.
     */
  }
  part system2VisualizationInstrument : AEBSVisualizationTestSystem {
    doc /*
     * The visualization test system: source observation, reverse transport,
     * AAOS rendering, health supervision, and evidence recording.
     */
  }
  part system3ReviewEcosystem : System3OpenSourceGovernanceEcosystem;

  item visualizationBoundary : OperationalScopeBoundary;
  item visualizationTestSystemInScope : InScopeItem {
    doc /* Bounded visualization test system observing System 1 AEBS behavior. */
  }
  item sourceProvenancePresentationInScope : InScopeItem {
    doc /* Per-field provenance: native Autoware, DE4SDV AEBS, display-derived. */
  }
  item failureBehaviorInScope : InScopeItem {
    doc /* Stale, unavailable, invalid, and restored display dispositions. */
  }
  item productionDriverHMIOutOfScope : OutOfScopeItem {
    doc /*
     * Production driver-HMI suitability, warning timing/modality, distraction,
     * and human-factors validation remain out of scope.
     */
  }
  item clusterDisplaySafetyOutOfScope : OutOfScopeItem {
    doc /* DriverUI, cluster, HAR, Display Safety, and tell-tale rendering. */
  }
  item mw010RetroactiveClosureOutOfScope : OutOfScopeItem {
    doc /*
     * Any retroactive satisfaction of INC-MW-010 gate 8 or extension of its
     * retained evidence set E-MW-011..E-MW-014.
     */
  }
  item fullAutowareStackOutOfScope : OutOfScopeItem;
  item safetyComplianceClaimOutOfScope : OutOfScopeItem {
    doc /* Safety, ASIL, compliance, certification, homologation claims. */
  }
  item visualizationAsProductFeatureOutOfScope : OutOfScopeItem {
    doc /*
     * The AEBS visualization as a product feature or a common capability. It
     * is System 2 engineering and evidence instrumentation and must not enter
     * any System 1 feature configuration or bill of features.
     */
  }

  item asmSystem1Unchanged : IncrementAssumption {
    doc /*
     * ASM-AEBS-010-001: The visualization consumes System 1 AEBS behavior and
     * changes no AEBS detection, warning, intervention, or release behavior.
     */
  }
  item asmRealSourcesRequired : IncrementAssumption {
    doc /*
     * ASM-AEBS-010-002: Displayed threat state must originate from the pinned
     * native Autoware AEB component and the existing DE4SDV AEBS coordinator.
     * AAOS-originated or display-generated AEBS state is not evidence.
     */
  }
  item asmBoundedBenchClaim : IncrementAssumption {
    doc /*
     * ASM-AEBS-010-003: Accepted claims remain limited to a deterministic
     * bench environment; no on-road, production, or fleet behavior is claimed.
     */
  }

  item gapRealizationUnselected : IncrementGap {
    doc /*
     * GAP-AEBS-010-001: No architecture, target, transport, or application
     * realization is selected in this framing slice; deferred to the
     * architecture increment in the same chain.
     */
  }
  item gapThresholdsUnpinned : IncrementGap {
    doc /*
     * GAP-AEBS-010-002: Freshness timeouts, restoration counts, frame rates,
     * and transport parameters are named as planning targets only. They remain
     * unpinned until the Phase 8/9 configuration work in the chain.
     */
  }
  item gapEvidenceUnplanned : IncrementGap {
    doc /*
     * GAP-AEBS-010-003: No verification case or evidence artifact exists yet;
     * V&V planning is deferred to the evidence increment in the same chain.
     */
  }

  concern visualizationProvenanceConcern : ProductLineCapabilityClassificationConcern {
    doc /*
     * Product-line engineers, systems engineers and open-source reviewers
     * need the visualization classified as System 2 engineering and evidence
     * instrumentation, not a product feature or production HMI.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern visualizationBoundaryConcern : IncrementBoundaryConcern {
    doc /*
     * Systems engineers, verification engineers and open-source reviewers
     * need the framing slice to stay separate from architecture,
     * configuration, implementation, and evidence slices in the same chain.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  concern predecessorIndependenceConcern : ArgumentationAssuranceConcern {
    doc /*
     * Systems engineers, maintainers and open-source reviewers need visible
     * assurance that this increment neither reopens INC-MW-010 nor claims its
     * gate 8 reverse path retroactively.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder maintainer : Maintainer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsVisualizationFramingView {
    viewpoint selectedFramingViewpoint : IncrementFramingViewpoint {
      frame visualizationProvenanceConcern;
      frame visualizationBoundaryConcern;
      frame predecessorIndependenceConcern;
    }

    expose VisualizationIncrement::*;
    render asTreeDiagram;
  }
}

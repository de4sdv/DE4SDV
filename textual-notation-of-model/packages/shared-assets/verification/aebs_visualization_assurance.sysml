// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// System 2 observes the vehicle. The move adds no execution, verdict or product feature.
package DE4SDV_AEBSVisualizationAssurance {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_PlatformSoftwareVerification::successorIncrementDecision010;
  private import SAF_Viewpoints::*;
  private import Views::*;

  part def AEBSVisualizationTestSystem :> System2EngineeringAndAssuranceSystem {
    doc /*
     * The read-only visualization instrument observes native AEB output and
     * the coordinator. It does not change warning, braking or release decisions.
     * It is not a product feature and stays outside the bill of features.
     * The test article adds the instrument, not a production driver HMI.
     */
  }
  part system2VisualizationInstrument : AEBSVisualizationTestSystem {
    doc /*
     * Source observation, reverse transport, AAOS center-display presentation,
     * health supervision and evidence recording. This is not a demonstration
     * of the full Autoware stack, cluster display safety or human factors.
     * It supports no safety, compliance or certification claim.
     */
  }
  dependency successorMandate
    from system2VisualizationInstrument to successorIncrementDecision010;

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

  concern visualizationProvenanceConcern : ArgumentationAssuranceConcern {
    doc /* Product-line engineers, systems engineers and open-source reviewers
     * need to distinguish the test instrument from a product feature.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }
  concern visualizationBoundaryConcern : ArgumentationAssuranceConcern {
    doc /* Systems engineers, verification engineers and open-source reviewers
     * need to know which sources the instrument observes without commanding them.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }
  concern predecessorIndependenceConcern : ArgumentationAssuranceConcern {
    doc /* Systems engineers, maintainers and open-source reviewers need to keep
     * INC-MW-010 closed. This work neither satisfies its gate 8 retroactively
     * nor extends E-MW-011..E-MW-014.
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder maintainer : Maintainer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsVisualizationBoundaryAssuranceView {
    viewpoint selectedBoundaryViewpoint : ArgumentationAssuranceViewpoint {
      frame visualizationProvenanceConcern;
      frame visualizationBoundaryConcern;
      frame predecessorIndependenceConcern;
    }
    expose system2VisualizationInstrument;
    expose asmSystem1Unchanged;
    expose asmRealSourcesRequired;
    expose asmBoundedBenchClaim;
    expose successorIncrementDecision010;
    expose successorMandate;
    render asTreeDiagram;
  }
}

package DE4SDV_AEBSAssuranceInspections {
  private import VerificationCases::*;
  private import VerificationMethodKind::*;
  private import ScalarValues::*;
  private import DE4SDV_IncrementGovernance::EngineeringIncrement;
  private import DE4SDV_AEBSAssuranceNeedsRequirements::AEBSTraceStewardshipLogicalSystem;
  private import DE4SDV_AEBSAssuranceNeedsRequirements::assuranceContext;
  private import DE4SDV_AEBSAssuranceNeedsRequirements::reqKeepProductLineClassificationExplicit;
  private import DE4SDV_AEBSAssuranceNeedsRequirements::reqTraceRequirementVVAndGaps;
  private import DE4SDV_AEBSAssuranceNeedsRequirements::reqTraceEvidenceContractsToControlledBoundary;

  part def AEBSAssuranceReview {
    doc /* The review concerns engineering work at one revision. The reviewers inspect
     * its records, not the behavior of a vehicle or the results of a bench run. */
    ref part stewardship : AEBSTraceStewardshipLogicalSystem;
    ref occurrence workUnderReview : EngineeringIncrement = stewardship.controlledWork;
  }
  part assuranceReview : AEBSAssuranceReview {
    ref part :>> stewardship = assuranceContext.engineeringTeam.traceStewardship;
  }

  item def AEBSInspectionRecord {
    doc /* At baseline review, record the case, reviewer and revision. Build the expected
     * list from the controlled sources independently of the register. Retain the list
     * and each observed entry with its source location, including missing entries. */
    attribute caseId : String;
    attribute reviewer : String;
    attribute revision : String;
    attribute expectedIds : String[*];
    attribute observations : String[*];
  }
  item def AEBSInspectionFindings {
    doc /* Confirm the work, revision and complete source inventory before judging it.
     * Count distinct expected identities and count each only once after checking all fields.
     * A missing required entry in a confirmed baseline is a violation. If access prevents
     * a check, leave that identity unchecked. A corrupt inspection record or a counting
     * error invalidates the procedure. Retain discrepancies by identity with the review
     * record and return them to the trace owner for correction and fresh inspection. */
    attribute baselineConfirmed : Boolean;
    attribute expectedCount : Natural;
    attribute checkedCount : Natural;
    attribute violationFound : Boolean;
    attribute procedureError : Boolean;
    attribute discrepancies : String[*];
  }
  calc def AEBSInspectionVerdict {
    in findings : AEBSInspectionFindings;
    return verdict : VerdictKind =
      if findings.procedureError? VerdictKind::error
      else if not findings.baselineConfirmed? VerdictKind::inconclusive
      else if findings.violationFound? VerdictKind::fail
      else if findings.expectedCount > 0 and findings.checkedCount == findings.expectedCount? VerdictKind::pass
      else VerdictKind::inconclusive;
  }

  verification def ClassificationInspection {
    subject verifiedBench : AEBSAssuranceReview;
    objective classificationObjective {
      verify reqKeepProductLineClassificationExplicit { subject increment = verifiedBench.workUnderReview; }
    }
    action collectData {
      doc /* List all AEBS behaviors and scope elements from the model at this revision.
       * Retrieve their classification decisions and the corresponding scope and feature declarations. */
      @VerificationMethod{ kind = inspect; }
      in baselineRevision : String = verifiedBench.stewardship.baselineRevision;
      in traceRegisterLocation : String = verifiedBench.stewardship.traceRegisterLocation;
      out item records : AEBSInspectionRecord;
    }
    action processData {
      doc /* Compare the classifications with the governed scope and feature model.
       * Check common capability and feature status separately from native variation and variant roles.
       * Require explicit treatment even where a role does not apply. Flag omissions, contradictions
       * and any deferred option described as a current member choice. */
      @VerificationMethod{ kind = inspect; }
      in item records : AEBSInspectionRecord = collectData.records;
      out item findings : AEBSInspectionFindings;
    }
    action evaluateData {
      @VerificationMethod{ kind = inspect; }
      in item findings : AEBSInspectionFindings = processData.findings;
      out verdict : VerdictKind = AEBSInspectionVerdict(findings);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }
  verification <'VC-AEBS-S2-011'> classificationInspection : ClassificationInspection {
    @VerificationMethod{ kind = inspect; }
    subject verifiedBench :> assuranceReview;
  }

  verification def RequirementTraceInspection {
    subject verifiedBench : AEBSAssuranceReview;
    objective requirementTraceObjective {
      verify reqTraceRequirementVVAndGaps { subject increment = verifiedBench.workUnderReview; }
    }
    action collectData {
      doc /* Enumerate draft AEBS requirements from the product and assurance baselines.
       * Derive the controlled trace matrix from the reviewed model at the same revision,
       * independently of the register. For each requirement ID, collect the source,
       * DerivesFromNeed endpoints, each need's ValidationPlanningAssociation, gap
       * dependencies and owned verificationPlan. Record the method, status and any
       * success criteria. Retrieve the team's trace register separately. */
      @VerificationMethod{ kind = inspect; }
      in baselineRevision : String = verifiedBench.stewardship.baselineRevision;
      in traceRegisterLocation : String = verifiedBench.stewardship.traceRegisterLocation;
      out item records : AEBSInspectionRecord;
    }
    action processData {
      doc /* Compare both endpoints of each link with the controlled trace matrix.
       * Resolve the source, each parent need and its validation reference separately.
       * Match all unresolved gaps and the controlled V&V planning attachment by requirement ID.
       * Resolve verificationPlan on its requirement. Accept an empty criterion gap set only
       * when the plan explicitly records no criterion gap and the success criteria are present.
       * Check other open gaps separately. Flag missing, merged or misdirected links.
       * A vehicle event is not a planning reference. */
      @VerificationMethod{ kind = inspect; }
      in item records : AEBSInspectionRecord = collectData.records;
      out item findings : AEBSInspectionFindings;
    }
    action evaluateData {
      @VerificationMethod{ kind = inspect; }
      in item findings : AEBSInspectionFindings = processData.findings;
      out verdict : VerdictKind = AEBSInspectionVerdict(findings);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }
  verification <'VC-AEBS-S2-012'> requirementTraceInspection : RequirementTraceInspection {
    @VerificationMethod{ kind = inspect; }
    subject verifiedBench :> assuranceReview;
  }

  verification def ContractBoundaryInspection {
    subject verifiedBench : AEBSAssuranceReview;
    objective contractBoundaryObjective {
      verify reqTraceEvidenceContractsToControlledBoundary { subject increment = verifiedBench.workUnderReview; }
    }
    action collectData {
      doc /* Enumerate AEBS evidence contracts from their declarations, including contracts
       * without runs. Retrieve the operational scope, assumptions, source constraints,
       * exclusions and contract links for the same revision. */
      @VerificationMethod{ kind = inspect; }
      in baselineRevision : String = verifiedBench.stewardship.baselineRevision;
      in traceRegisterLocation : String = verifiedBench.stewardship.traceRegisterLocation;
      out item records : AEBSInspectionRecord;
    }
    action processData {
      doc /* Resolve each contract link against its own controlled boundary.
       * Match the operational conditions and each assumption, source constraint and exclusion
       * by identity and revision. Check empty sets against the scope record. Flag omissions,
       * stale links and links to another scenario. A past verdict cannot supply a missing link. */
      @VerificationMethod{ kind = inspect; }
      in item records : AEBSInspectionRecord = collectData.records;
      out item findings : AEBSInspectionFindings;
    }
    action evaluateData {
      @VerificationMethod{ kind = inspect; }
      in item findings : AEBSInspectionFindings = processData.findings;
      out verdict : VerdictKind = AEBSInspectionVerdict(findings);
    }
    return verdict : VerdictKind = evaluateData.verdict;
  }
  verification <'VC-AEBS-S2-013'> contractBoundaryInspection : ContractBoundaryInspection {
    @VerificationMethod{ kind = inspect; }
    subject verifiedBench :> assuranceReview;
  }

  part assuranceInspectionTeam {
    doc /* Verification engineers inspect the records before baseline release and after changes.
     * These assignments plan the work. They record no execution or acceptance. */
    perform classificationInspection;
    perform requirementTraceInspection;
    perform contractBoundaryInspection;
  }
}

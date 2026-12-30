// Source: baseline/pre-mbple-consolidation-2026-12, packages/features/aebs/.
// Record: configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
// The host snapshot supplements, but cannot re-identify, the retained execution.
package DE4SDV_AEBSExecutionEnvironment {
  private import SAF_Viewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import Views::*;


  private import DE4SDV_AEBSSimulationDeployment::*;
  private import DE4SDV_ExecutionEnvironments::*;
  private import DE4SDV_INCAEBS009AJetsonExecutionEnvironmentProductModel::INCAEBS009AJetsonExecutionEnvironment;

  part def AEBMaintainedJetsonEnvironmentContext
    :> AEBTwoSystemSimulationDeployment {
    doc /*
     * Exact maintained System 2 environment context associated with
     * INC-AEBS-009A.
     *
     * The current maintained host is an NVIDIA Jetson Orin Nano Engineering
     * Reference Developer Kit Super (8 GiB class). It runs Ubuntu 22.04 with
     * Tegra kernel integration and native linux/arm64 OCI execution.
     *
     * Historical 009A runtime artifacts identify only a Jetson 8 GiB host. They
     * do not identify the exact SKU or prove identity continuity to this
     * post-merge snapshot. The two dependency sets preserve that boundary.
     * INC-AEBS-009C has merged bounded partial evidence. INC-AEBS-009B has
     * executed scenario evidence pending review and retains its own environment
     * and execution-identity trace; neither increment changes the 009A claim
     * boundary.
     */

    part executionEnvironment : INCAEBS009AJetsonExecutionEnvironment;
    bind candidateVehicleSystem1.host = executionEnvironment;

    item runtimeLockEvidence : ExecutionEnvironmentEvidenceArtifact {
      doc /*
       * implementation/aebs-autoware-executable-bench/runtime-lock.yaml
       */
      attribute :>> maturity = ExecutionEnvironmentEvidenceMaturity::recorded;
      attribute :>> method = ExecutionEnvironmentEvidenceMethod::tested;
    }

    item containerIdentityEvidence : ExecutionEnvironmentEvidenceArtifact {
      doc /*
       * implementation/aebs-autoware-executable-bench/evidence/container-identity.json
       */
      attribute :>> maturity = ExecutionEnvironmentEvidenceMaturity::recorded;
      attribute :>> method = ExecutionEnvironmentEvidenceMethod::tested;
    }

    item readinessEvidence : ExecutionEnvironmentEvidenceArtifact {
      doc /*
       * implementation/aebs-autoware-executable-bench/evidence/readiness.json
       */
      attribute :>> maturity = ExecutionEnvironmentEvidenceMaturity::recorded;
      attribute :>> method = ExecutionEnvironmentEvidenceMethod::tested;
    }

    item environmentIdentityEvidence : ExecutionEnvironmentEvidenceArtifact {
      doc /*
       * implementation/aebs-autoware-executable-bench/evidence/execution-environment-snapshot.json
       * Post-merge host identity supplement; it does not rewrite historical
       * 009A runtime evidence.
       */
      attribute :>> maturity = ExecutionEnvironmentEvidenceMaturity::recorded;
      attribute :>> method = ExecutionEnvironmentEvidenceMethod::inspected;
    }

    dependency historicalRuntimeEvidence
      from runtimeLockEvidence,
           containerIdentityEvidence,
           readinessEvidence
      to candidateVehicleSystem1;

    dependency maintainedHostIdentity
      from environmentIdentityEvidence
      to executionEnvironment;
  }

  concern argumentationAssuranceConcern : ArgumentationAssuranceConcern {
    doc /* Which records identify the historical run and which identify only the later host? */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder reviewer : OpenSourceReviewer;
  }

  view aebsExecutionEnvironmentAssuranceView {
    viewpoint selectedArgumentationAssuranceViewpoint : ArgumentationAssuranceViewpoint {
      frame argumentationAssuranceConcern;
    }

    expose AEBMaintainedJetsonEnvironmentContext::executionEnvironment;
    expose AEBMaintainedJetsonEnvironmentContext::runtimeLockEvidence;
    expose AEBMaintainedJetsonEnvironmentContext::containerIdentityEvidence;
    expose AEBMaintainedJetsonEnvironmentContext::readinessEvidence;
    expose AEBMaintainedJetsonEnvironmentContext::environmentIdentityEvidence;
    expose AEBMaintainedJetsonEnvironmentContext::historicalRuntimeEvidence;
    expose AEBMaintainedJetsonEnvironmentContext::maintainedHostIdentity;
    filter not (@ SysML::BindingConnectorAsUsage);
    render asTreeDiagram;
  }
}

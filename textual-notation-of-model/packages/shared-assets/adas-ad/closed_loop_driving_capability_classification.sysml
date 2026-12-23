/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/driving/. Baseline record:
 * configuration-management/baselines/bl-driving-001-p11.md.
 * The candidate and its two traces are unchanged. No new run or verdict.
 *
 * AutoE2E as the driving stack is the only feature candidate here. Core
 * elements are common by default. LiDAR adds no record: the feature model
 * already makes it optional.
 */

package DE4SDV_ClosedLoopDrivingCapabilityClassification {
  private import DE4SDV_ProductLine::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_MethodViewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  part autoE2EDrivingStack : ProductLineFeatureCandidate {
    doc /*
     * AutoE2E as the vehicle application distinguishes this candidate from the
     * Autoware members. It plans from camera images and its ego-motion history
     * (speed, acceleration, yaw rate and curvature). It takes no LiDAR input.
     * The feature model requires the camera feature and leaves LiDAR selectable.
     * Ego motion needs no constraint: the motion sensors are common content
     * and have no feature. AutoE2E requires Linux on the main side.
     * The feature model derives the adapter for AutoE2E and Eclipse S-CORE.
     * The reference configuration is valid but not admitted.
     * The scope defers the driving stack choice. The configuration omits
     * the required Autoware and LiDAR.
     */
  }
  dependency autoE2ECandidateOfDeferredDrivingStackVariability
    from autoE2EDrivingStack
    to DE4SDV_AEBSProductLineScope::deferredVariabilitySet::drivingStackVariability;
  dependency autoE2ECandidateAnswersProductLineAdmissionGap
    from autoE2EDrivingStack
    to DE4SDV_ClosedLoopDrivingFraming::gapProductLineAdmission;

  comment memberDecisionScopeInputs about DE4SDV_ClosedLoopDrivingFraming::gapProductLineAdmission
    /*
     * ADR 0023 added S-CORE Integrated for Autoware. That decision did not
     * admit AutoE2E. The reference configuration uses Eclipse S-CORE and
     * realizes S-CORE Integrated. It omits Autoware and LiDAR, which the
     * current portfolio requires. Driving-stack variability remains deferred.
     * The proposal of 2026-11-02 would amend ADR 0014 for a new planned member:
     * - Autoware as the driving application and LiDAR would cease to be common.
     *   Driving-stack and sensing variability would leave deferral. LiDAR
     *   would become a mid- and premium-tier option.
     * - Vehicle-Target AEBS and the independence of the protected emergency
     *   command path stay common. The member decision must address how the
     *   candidate provides both and whether it can share the integration mode.
     *   The application choice does not rule out Autoware and ROS 2 for
     *   emergency braking.
     */

  concern closedLoopDrivingClassificationConcern : ProductLineCapabilityClassificationConcern {
    doc /*
     * Product-line engineers and systems engineers need to know what sets
     * AutoE2E apart, which sensors it requires and why admission is still open.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  view closedLoopDrivingClassificationView : TVD::TableView {
    viewpoint selectedProductLineClassificationViewpoint : ProductLineClassificationViewpoint {
      frame closedLoopDrivingClassificationConcern;
    }

    expose autoE2EDrivingStack;
    filter @ SysML::PartUsage;
    attribute :>> includeReferenceElements = true;
    attribute :>> maxRowHeight = 300;
    view ID :> columnViews {
      attribute :>> featureToRender = CT::declaredName;
    }
    view Classification :> columnViews {
      attribute :>> featureToRender = CT::heritage;
    }
    view Rationale :> columnViews {
      attribute :>> featureToRender = CT::documentation;
      attribute :>> columnWidth = 360;
    }
  }
}

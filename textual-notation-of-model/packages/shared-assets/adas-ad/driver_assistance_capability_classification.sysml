/*
 * Refactor equivalence: baseline/pre-mbple-consolidation-2026-12,
 * packages/features/driving/. Baseline record:
 * configuration-management/baselines/bl-driving-002-p11.md.
 * The candidate and its two traces are unchanged. No new run or verdict.
 *
 * VisionPilot as the vehicle application is the only feature candidate here.
 * Core elements are common by default and get no record.
 * Camera-only sensing adds no record: the feature model already makes LiDAR
 * optional. The speed-following and lane-keeping functions get none: the
 * feature model already holds them as the optional features
 * adaptiveCruiseControl and laneKeepAssist, which the governed scope does not
 * hold. The lane-departure warning and avoidance, the intelligent speed
 * assistance and the hands-free mode get none: they come with the application,
 * and no driver-assistance case judges them. The display and the sound get
 * no candidate. The comment on the HMI gap gives the reasons.
 * Eclipse S-CORE gets none: the feature model already holds it as a
 * middleware alternative. The middleware adapter gets none: it is a derived
 * realization.
 */

package DE4SDV_DriverAssistanceCapabilityClassification {
  private import DE4SDV_ProductLine::*;
  private import DE4SDV_Stakeholders::*;
  private import DE4SDV_MethodViewpoints::*;
  private import SysideViews::**;
  private import Views::*;

  part visionPilotDrivingStack : ProductLineFeatureCandidate {
    doc /*
     * VisionPilot distinguishes the camera-only driver-assistance candidate
     * from the Autoware members and from the AutoE2E candidate. VisionPilot
     * reads one front-camera image and the vehicle speed. At the pinned
     * upstream revision, the ROS 2 build writes steering and acceleration.
     * The DE4SDV build adds an S-CORE interface.
     * The feature model requires the camera and leaves LiDAR and radar selectable.
     * The feature model also requires Linux on the main side: its live camera
     * source uses V4L2, a Linux interface. ROS 2 is a build option, which its
     * upstream simulator path uses. The feature model derives the adapter for
     * VisionPilot and Eclipse S-CORE. VisionPilot runs a speed-following and
     * a lane-keeping function. The reference configuration selects adaptive
     * cruise control and lane-keep assist. Both lie outside the governed scope.
     * The driver-assistance cases judge neither function. VisionPilot raises
     * lane-departure warnings as well, which no case judges either.
     * Its documentation also describes a lane-departure
     * avoidance, an intelligent speed assistance, and a hands-free highway mode.
     * All three come with the application, and no case judges them either.
     * The reference configuration is valid but not admitted.
     * The scope defers the driving stack choice. The configuration omits
     * the required Autoware and LiDAR.
     * Acceptance waits for the member decision.
     */
  }
  dependency visionPilotCandidateOfDeferredDrivingStackVariability
    from visionPilotDrivingStack
    to DE4SDV_AEBSProductLineScope::deferredVariabilitySet::drivingStackVariability;
  dependency visionPilotCandidateAnswersCandidateAdmissionGap
    from visionPilotDrivingStack
    to DE4SDV_DriverAssistanceFraming::gapCandidateAdmission;

  comment memberDecisionScopeInputs about DE4SDV_DriverAssistanceFraming::gapCandidateAdmission
    /*
     * This classification admits nothing. The proposed amendment to ADR 0014
     * would make the candidate a new planned member.
     * - Autoware as the driving application and LiDAR would cease to be common
     *   if driving-stack and sensing variability leave deferral. As for
     *   AutoE2E, the application choice does not decide how to provide AEBS.
     * - Vehicle-Target AEBS and the independence of the protected emergency
     *   command path stay common. ADR 0023 decision 5 keeps them common to the
     *   three members it accepts. The candidate sends braking in its one
     *   driving command. The candidate has no independent protected emergency
     *   command path. How a member would meet both obligations remains open
     *   (gapNoSeparateEmergencyFunction).
     * - The Linux and ROS 2 runtime of Autoware: the candidate runs on Linux
     *   and does not use the Autoware runtime. ROS 2 is a build option of the
     *   candidate, which its upstream simulator path uses. At the pinned
     *   revision only that build carries steering and acceleration to a
     *   vehicle: its CAN interface is a placeholder. Linux remains necessary.
     *   The scope decision must retain, narrow or reclassify the common
     *   Autoware runtime. The configuration check represents it only by Linux.
     *   Whether the vehicle needs Autoware and ROS 2 for emergency braking
     *   is open.
     * - The integration mode: ADR 0023 added S-CORE Integrated for Autoware.
     *   The VisionPilot reference configuration is valid but not admitted.
     *   Its selections include Eclipse S-CORE and the AAOS SDV guest. They
     *   realize that alternative, read by intersection (ADR 0023 decision 4).
     *   The driving stack remains deferred. The selected functions adaptive
     *   cruise control and lane-keep assist lie outside the governed scope.
     *   The configuration omits Autoware and LiDAR, which remain common.
     *   Each integration-mode alternative characterizes exactly one planned
     *   member (ADR 0023 decision 2). Whether the candidate shares that mode
     *   under an amended decision or needs an alternative of its own is open.
     */

  comment driverHmiClassification about DE4SDV_DriverAssistanceFraming::gapDriverHmiInProductLine
    /*
     * The display and sound have different scope decisions.
     * - The display: no feature candidate. ADR 0026, accepted, gives every
     *   member a display, so it tells no member apart. The feature model
     *   already holds it as hmiDisplay, optional only so that configurations
     *   which are not members can leave it out (ADR 0026 decision 6). The
     *   governed scope includes driverHMIDisplay as common content.
     *   The application's own visualization is not the member's display.
     * - The sound: neither the feature model nor the governed scope holds a
     *   warning mode, and no member differs by one, so the sound is no
     *   feature candidate. Whether the acoustic warning becomes common
     *   content of the driver warning is open for the member decision.
     */

  concern driverAssistanceClassificationConcern : ProductLineCapabilityClassificationConcern {
    doc /*
     * Product-line engineers and systems engineers need to know what sets
     * VisionPilot apart, which sensors and runtime it requires and why
     * admission is still open.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  view driverAssistanceClassificationView : TVD::TableView {
    viewpoint selectedProductLineClassificationViewpoint : ProductLineClassificationViewpoint {
      frame driverAssistanceClassificationConcern;
    }

    expose visionPilotDrivingStack;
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

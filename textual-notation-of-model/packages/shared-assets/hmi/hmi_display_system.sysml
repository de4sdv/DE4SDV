/*
 * HMI display for the VisionPilot reference configuration.
 * Historical work record: INC-HMI-001 at baseline/pre-mbple-consolidation-2026-12.
 * See configuration-management/baselines/pre-mbple-aebs-and-hmi-snapshot.md.
 * The snapshot is not a baseline decision or verification evidence.
 */
package DE4SDV_HmiDisplaySystem {
  private import DE4SDV_IncrementGovernance::*;
  private import DE4SDV_MethodViewpoints::*;
  private import DE4SDV_Stakeholders::*;
  private import SAF_Viewpoints::*;

  part def HmiDisplaySystem {
    doc /*
     * Candidate System 1 boundary. In: the scene and the warning request that
     * the candidate application gives, and the vehicle speed.
     *
     * Inside the boundary:
     * - What the display shows and where.
     * - An app in the IVI VM that draws the scene.
     * - The high availability renderer in an SDV Media VM. It draws the speed
     *   and gives the collision warning on the display and as a sound.
     * - The paths from the SDV Core VM to both.
     *
     * The display uses the newest warning request event received at the SDV
     * Core VM. It shows and sounds the collision warning while, and only
     * while, that event is current and requests a warning. Each mode starts
     * less than 0.1 s of wall-clock time after the request start reaches the
     * display. Each mode ends less than 0.1 s of wall-clock time after the
     * request stops asking. Both limits include internal transport
     * (REQ-HMI-004 and REQ-HMI-005).
     *
     * A current negative request ends the warning without indicating
     * unavailability. An outdated request stops asking even if the candidate
     * still requests a warning upstream. The display indicates unavailability
     * only while the request is outdated, including before the first current
     * event. It follows each change in availability in less than 0.1 s of
     * wall-clock time. REQ-HMI-007 uses request age. Request age cannot
     * detect a separate renderer or sound output failure
     * (gapHmiWarningAvailability).
     *
     * Out: the picture on the display and the sound. Two parts of System 1 are
     * outside this boundary, and neither is an enabling system:
     * - The candidate application, which perceives, plans and requests the
     *   warning.
     * - The Eclipse S-CORE path that carries its outputs to the SDV Core VM.
     *
     * The display shows what the candidate gives, right or wrong. It does
     * not judge perception, substitute simulator truth or change the candidate.
     * It supports no driver interaction or additional content here. Other
     * applications, Linux displays, visual styling and human factors are
     * outside this design. No member, road, safety or compliance claim follows.
     */
  }
  part hmiDisplaySystem : HmiDisplaySystem;

  /* Rule 5 of the increment workflow, in its dependency form. The display
   * of the VisionPilot configuration (decision of 2026-11-17) requires
   * visionPilot and guestAndroidSDV. The requirements follow the subject
   * without separate links (rule 11, decision of 2026-11-26). The warning
   * request in REQ-HMI-004, REQ-HMI-005 and REQ-HMI-007 needs both
   * features. ADR 0026 makes a display common, not this realization. One
   * binding cannot express the pair. */
  dependency hmiDisplaySystemOnVisionPilotFeature
    from hmiDisplaySystem
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::visionPilot;
  dependency hmiDisplaySystemOnGuestAndroidSDVFeature
    from hmiDisplaySystem
    to DE4SDV_SDVProductLineFeatureModel::SDVProductLineFeatureTree::platformStack::guestAndroidSDV;

  item asmHmiDrivingBenchReuse : IncrementAssumption {
    doc /*
     * We assume that the driver-assistance reference bench, its candidate
     * build and its path for warning requests into AAOS SDV can support
     * the VisionPilot display. Driving results are not display evidence.
     */
  }

  item gapHmiSceneOutput : IncrementGap {
    doc /*
     * At the inspected revision, the candidate builds a top-down scene of its
     * lane, its path and its detections only inside its own visualization. It
     * does so only when that visualization is built with it, which upstream's
     * build does not do by default. The configuration that the
     * driver-assistance increment realizes for the candidate keeps the
     * visualization in the candidate's loop off. That increment's
     * visualization recorder is an observer of System 2 in the candidate's
     * process. It draws upstream's visualization into the bench's recording
     * only, from a copy that a second hand-off in the loop gives it. With the
     * recorder the candidate gives its command a few milliseconds later
     * (phase8VisualizationRecorderPlaced). None of the outputs that the
     * driver-assistance increment realizes for the candidate, its driving
     * command and its warning request among them, carries the scene. Whether
     * the scene can leave the candidate's process without a change to what it
     * perceives and plans is open. A build of the candidate that adds such an
     * output differs from the build that the driver-assistance increment
     * judges.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiSceneContent : IncrementGap {
    doc /*
     * The candidate's detections carry a level for their place relative to its
     * path, such as in its lane or in the next. That level is not a type of
     * object. The closest object in its path carries a distance and a speed
     * from the candidate's fusion. The candidate places the other detections on
     * the road through its camera geometry. That geometry has to match the
     * simulated camera (gapCameraImageAndGeometry of the driver-assistance
     * increment). The candidate's panel also makes estimates that its
     * perception does not give:
     * - It takes a detection for a truck from its projected width.
     * - It gives each box a fixed size.
     * - It labels the closest object with its projected position instead of
     *   the fused distance.
     *
     * The display must not substitute those estimates for the candidate's
     * outputs. The scene content and camera geometry limit what REQ-HMI-001
     * and REQ-HMI-002 can ask the display to show.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiRendererCollisionWarning : IncrementGap {
    doc /*
     * The vehicle data of the high availability renderer holds the vehicle
     * speed but no collision warning. Its reference code draws a
     * front-collision mark only in a scripted demonstration of a
     * driver-assistance scene, whose state it computes from the time alone.
     * Its reference app has no sound for a collision warning. How a collision
     * warning and an indication that the warning is unavailable reach the
     * renderer is open. How their symbols and their sound are designed and
     * reviewed is also open.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiRendererIntegration : IncrementGap {
    doc /*
     * The reference renderer alone does not establish integration. The
     * following items are not observed together on the target bench:
     * - Its path from the SDV Core VM to the SDV Media VM.
     * - Its drawing over the display of the IVI VM in the bench's launch form.
     * - The app in the IVI VM that tells it that Android is alive.
     * - Its sound output and the capture of that sound.
     * - The IVI image that this takes.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiWarningPresentation : IncrementGap {
    doc /*
     * The driver-assistance increment realizes the collision warning with an
     * app in the IVI VM, a build item of its bench. It allots 0.2 s from the
     * warning request to each mode. Of that 0.2 s, 0.1 s goes to the path to
     * that app and 0.1 s goes to the app. Its realization records the high
     * availability renderer for that warning as an alternative that the owner
     * did not select for it on 2026-11-17 (ALT-DRIVING-HARWARNING-001).
     * The HMI design assigns the warning to the high availability renderer
     * (phase8WarningPresentationSettled). REQ-HMI-005 limits the whole
     * display path. Timing starts when the request start reaches the display
     * at the SDV Core VM. The first warning frame and the sound must each
     * start less than 0.1 s of wall-clock time later.
     * The display allocates 0.05 s to internal
     * transport to the renderer and 0.05 s to drawing and starting the sound.
     * Neither share has been measured. The complete path still needs timing
     * evidence. This does not change the driver-assistance realization or its
     * verdicts.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiWarningAvailability : IncrementGap {
    doc /*
     * At the inspected revision, the candidate gives no indication that its
     * warning is unavailable. The driver-assistance increment leaves the
     * failure and unavailability signals of the warning out of its scope. The
     * product line asks that the availability of the AEBS be apparent when its
     * inputs or its functions are not healthy. REQ-HMI-007 uses the age of
     * the warning request here. A silent fault in an output such as the
     * speaker can escape that rule. A separate availability signal remains
     * open.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiMemberGuestLayout : IncrementGap {
    doc /*
     * ADR 0025 gives the S-CORE-integrated member of ADR 0023 a guest
     * partition of two VMs. Those VMs are an SDV Core VM and an IVI VM that
     * runs the HMI application. The Eclipse S-CORE middleware increment
     * assumes that this HMI application is an informational display, not the
     * AEBS driver warning (ASM-MW-024). A renderer in an SDV Media VM adds a
     * third VM to the guest. The effect on that layout and on ASM-MW-024
     * remains open.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiStandaloneLinuxDisplay : IncrementGap {
    doc /*
     * The standalone member selects the HMI display, common content of every
     * member product (ADR 0026). It has no AAOS SDV guest, so its display is a
     * Linux-side display, and no such display exists. No shared asset
     * implements one, and the standalone member selects a display that has no
     * realization. That the display is common is a scope classification, not
     * evidence about the display. A Linux-side design remains open outside
     * this guest realization.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiAAOSIntegratedGuestDisplay : IncrementGap {
    doc /*
     * The AAOS-integrated member, MW-CONFIG-001, selects the HMI display,
     * which it holds in its AAOS SDV guest (ADR 0026). Its configured member
     * models a headless guest: its guest middleware is a headless SDV Core
     * boundary, and its retained evidence names the headless sdv_core_cf
     * image. Its guest now needs a display. Which VM of the guest holds the
     * display is realization content, as ADR 0025 says for the S-CORE
     * member, and it is open. The records of INC-MW-010 stay retained
     * against the earlier content and are not edited.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  item gapHmiDisplayInProductLine : IncrementGap {
    doc /*
     * The owner decided on 2026-11-13 that every member product has an HMI
     * display (ADR 0026). The governed scope holds the HMI display as common
     * content of every planned member, bound during Development. Every member
     * configuration selects the feature hmiDisplay, which corresponds to that
     * common content. Where the display runs follows the integration mode. It
     * runs in the AAOS SDV guest of the two integrated members, and on the
     * Linux side of the standalone member. Common selection does not supply a
     * member realization. Product-line classification leaves the common
     * content and the choice of renderer for that content open
     * (hmiDisplayContentScopeDecisions). Scope changes follow ADR 0014. The
     * visual warning and its unavailable indication depend on AEBS
     * requirements and architecture. The scope of the acoustic warning also
     * remains open.
     *
     * The standalone Linux display (gapHmiStandaloneLinuxDisplay) and the
     * AAOS guest display (gapHmiAAOSIntegratedGuestDisplay) are separate
     * member realization questions (recorded 2026-11-21). The VisionPilot
     * configuration settles neither scope nor member realization.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }
  comment about gapHmiDisplayInProductLine
  /*
   * Owner direction of 2026-11-26: the display of every member is to show the
   * vehicle speed, the collision warning, the outdated marks and the scene,
   * and the HMI display is to stay independent of the driving application
   * that feeds it. It is to take each input in a form that does not depend on
   * that application, and each application that feeds it is to give its
   * inputs in that form through a translation of its own. The vehicle speed
   * has such a form, as COVESA VSS types it, and the warning request has the
   * form that the driver-assistance increment gives it. The scene has the
   * form of the scene of the panel of VisionPilot
   * (termsHmiDisplayRequirements), and the scene-form amendment types its
   * message in a form of the display's own (DisplaySceneMessage). Here
   * VisionPilot is the source of the scene, which it does not
   * give at its boundary yet (gapHmiSceneOutput), and of the warning request.
   * It is a direction for the scope decisions that
   * hmiDisplayContentScopeDecisions lists, for the AEBS requirements on the
   * warning and for the message type of the scene; it changes no member here.
   */
  item gapHmiUpstreamContact : IncrementGap {
    doc /*
     * The maintainers of the display safety of AAOS SDV and of the candidate
     * application are not yet involved. A collision warning in the renderer's
     * vehicle data and app, and a scene output of the candidate, are changes
     * to their projects. Involve them before deep adoption or vendoring, and
     * show them a result about their project before it is published. No
     * upstream contact, endorsement or rights clearance is asserted.
     */
    attribute :>> disposition = LifecycleDisposition::deferred;
  }

  concern hmiDriverSupervisionConcern : OperationalCapabilityConcern {
    doc /*
     * The driver, a vehicle occupant, needs the HMI display to show
     * what the driving application perceives beside the vehicle speed. That
     * perceived scene covers the
     * application's lane, the path it fits to that lane, and the objects it
     * detects. The driver also needs a warning of an imminent collision on the
     * display and as a sound. The driver also needs to see the speed and the
     * warning, or the fact that the warning is unavailable. That holds also
     * while Android in the IVI VM hangs, boots or restarts. It states what
     * the driver expects to see, not how a driver
     * reads it: no human-factors, safety or on-road claim follows from it.
     *
     */
    subject;
    stakeholder occupant : VehicleOccupant;
  }

  concern hmiDisplayInputsConcern : SystemContextExchangeConcern {
    doc /*
     * Systems
     * engineers and safety experts need to see which items cross into the HMI
     * display from outside its boundary:
     * - The candidate application's lane and the path it fits to that lane.
     * - The objects it detects, with their level relative to its path.
     * - The closest object in its path, with the distance and speed that its
     *   fusion gives.
     * - The vehicle speed that the candidate is given, and the candidate's
     *   warning request.
     *
     * Each item reaches the display as its source gives it. The display takes
     * no object that the candidate does not give. It takes neither the
     * simulator's own record of the scene nor an estimate of its own. The
     * display shows what the candidate gives, right or wrong. Display
     * verification does not judge the accuracy of the candidate's perception.
     * Whether the scene can leave the candidate's process is open
     * (gapHmiSceneOutput). What the scene carries bounds what the display can
     * show of it (gapHmiSceneContent).
     */
    subject;
    stakeholder systemsEngineer : SystemsEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern hmiContentVarianceConcern : ProductLineCapabilityClassificationConcern {
    doc /*
     * Product-line engineers need to see which content of
     * the HMI display is common to the member products and which derives from
     * a member's driving application. The scene is what one driving
     * application perceives, and the scenes of the other driving applications
     * of the product line are outside this design. The classification
     * records no distinguishing characteristic
     * (gapHmiDisplayInProductLine). Which content is common remains open.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
  }

  concern hmiWarningSequenceConcern : SystemProcessConcern {
    doc /*
     * Safety experts and systems engineers need
     * the sequence from the candidate's warning request to the collision
     * warning on the display and its sound. They also need the time of each
     * step within the time the driver-assistance increment allots from the
     * request to each mode. That view stays independent of the elements that
     * realize it. REQ-HMI-005 allocates the display time. The complete path
     * to the SDV Media VM needs evidence (gapHmiWarningPresentation).
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern hmiContentCurrencyConcern : SystemStateConcern {
    doc /*
     * Safety experts and verification engineers need
     * to see each state an element of the HMI display can enter: current, late
     * or missing. They also need to see what the display shows in each state.
     * No element is shown as current when it is not: late data is never shown
     * as live. The warning can also be unavailable. REQ-HMI-006 defines
     * currency. REQ-HMI-007 uses request age, which does not establish that
     * the renderer can give the warning (gapHmiWarningAvailability).
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder verificationEngineer : VerificationEngineer;
  }

  concern hmiAndroidOutageConcern : SystemProcessConcern {
    doc /*
     * Safety experts and systems engineers need the
     * sequence from each outage of scene drawing or its hosting environment to
     * detection and display output. Those outages are the drawing hanging or
     * ending and its host hanging, booting or restarting. Then the display
     * shows the speed and the warning, or the fact that the warning is
     * unavailable. That sequence stays independent of the elements that
     * realize it. The display treats each outage as an event inside
     * the boundary of the HMI display. It rests on the product line's need
     * that AEBS availability be apparent when its inputs or functions are not
     * healthy (N-AEBS-008). It also rests on the status indication of
     * REQ-AEBS-013. No safety argument follows from it.
     */
    subject;
    stakeholder safetyExpert : SafetyExpert;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern hmiRendererAllocationConcern : PhysicalFunctionalMappingConcern {
    doc /*
     * Product-line engineers and safety
     * experts need to see which renderer realizes the drawing of each HMI
     * display element. As the owner decided on 2026-11-17, the high
     * availability renderer in an SDV Media VM draws the speed, the collision
     * warning, and its sound. An app in the IVI VM draws the scene. The split
     * rests on what the driver sees while Android in the IVI VM hangs, boots
     * or restarts (N-AEBS-008, REQ-AEBS-013). It does not rest on an end of
     * the app that draws the scene. The renderer's vehicle data holds no
     * collision warning (gapHmiRendererCollisionWarning), and drawing an
     * element with it is no safety approval of that element. Where a member
     * has an AAOS SDV guest, the choice between the renderer and an IVI VM
     * app for common content remains open.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder safetyExpert : SafetyExpert;
  }

  concern hmiRendererPathConcern : PhysicalInternalExchangeConcern {
    doc /*
     * System architects and systems
     * engineers need to see the elements that exchange each HMI display input
     * from the SDV Core VM. Those paths go to the high availability renderer
     * in the SDV Media VM and to the scene-drawing app in the IVI VM. They
     * also need the exchange by which that app tells the renderer that Android
     * is alive. They also need the boundary interface by which each input
     * enters the display. A renderer in an SDV Media VM adds a third VM to the
     * guest (gapHmiMemberGuestLayout). The renderer's path from the SDV Core
     * VM is not observed (gapHmiRendererIntegration).
     */
    subject;
    stakeholder systemArchitect : SystemArchitect;
    stakeholder systemsEngineer : SystemsEngineer;
  }

  concern hmiDisplayVerdictConcern : ArgumentationAssuranceConcern {
    doc /*
     * Product-line engineers and verification engineers seek a pass or a fail
     * for each applicable requirement and scenario when the evidence supports
     * it. Missing or partial evidence is inconclusive. Unreadable evidence
     * gives an error. A fail stays a recorded result.
     *
     * Run verdicts bind the candidate revision, the display build and the
     * configuration that ran. Presentation checks compare what the display
     * shows with what its sources give and when. A recording of a display
     * that looks right is no verdict. A run verdict holds for the simulated
     * configuration only (asmHmiSimulationStandsIn). VC-HMI-009 inspects the
     * realization without a run. VC-HMI-010 checks the identity record before
     * the first frame and independent hashes of the named files. VC-HMI-010
     * also checks a change to one part of the display outside the runs. No
     * verdict establishes road use, production readiness, safety approval,
     * compliance, type approval or certification for the display or the
     * renderer's monitor.
     */
    subject;
    stakeholder productLineEngineer : ProductLineEngineer;
    stakeholder verificationEngineer : VerificationEngineer;
  }
}
